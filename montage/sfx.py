#!/usr/bin/env python3
"""Step 5: sound. Synthesizes the style-D effects (shimmer on the title, whooshes on
the band / b-roll / quote transitions, impact + chime on the end card) at the plan's
times, mixes them under the cut voice and loudness-normalizes to -14 LUFS.

usage: python3 -I sfx.py plan.json voice.wav out.wav
"""
import json
import subprocess
import sys
import wave

import numpy as np

SR = 48000
rng = np.random.default_rng(3)


def env(n, attack, release_pow=1.6):
    a = max(1, int(n * attack))
    e = np.ones(n)
    e[:a] = np.linspace(0, 1, a) ** 2
    e[a:] = np.linspace(1, 0, n - a) ** release_pow
    return e


def sweep_noise(dur, f0, f1, q=2.5):
    """white noise through a resonant band-pass whose centre glides f0 -> f1 -> f0*0.7"""
    n = int(dur * SR)
    x = rng.standard_normal(n)
    t = np.linspace(0, 1, n)
    fc = np.where(t < 0.62, f0 + (f1 - f0) * (t / 0.62) ** 1.5, f1 + (f0 * 0.7 - f1) * ((t - 0.62) / 0.38))
    y = np.zeros(n)
    z1 = z2 = 0.0
    for i in range(n):          # state-variable filter, time-varying
        f = 2 * np.sin(np.pi * fc[i] / SR)
        hp = x[i] - z1 / q - z2
        bp = f * hp + z1
        lp = f * bp + z2
        z1, z2 = bp, lp
        y[i] = bp
    return y / (np.abs(y).max() + 1e-9)


def whoosh(dur=0.45, f0=300, f1=3800, peak=0.62):
    n = int(dur * SR)
    y = sweep_noise(dur, f0, f1) * env(n, peak, 2.0)
    pan = np.linspace(-0.6, 0.6, n)
    return np.stack([y * (1 - pan) / 1.6, y * (1 + pan) / 1.6], 1)


def impact(dur=0.7):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 95 * np.exp(-t * 7) + 42
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6.5)
    click = rng.standard_normal(n) * np.exp(-t * 60) * 0.35
    y = body + click
    return np.stack([y, y], 1) * 0.9


def shimmer(dur=0.9):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for k in range(14):
        f = rng.uniform(2200, 7500)
        y += np.sin(2 * np.pi * f * t + rng.uniform(0, 6.3)) * np.exp(-t * rng.uniform(4, 9)) * rng.uniform(0.3, 1)
    y = y / np.abs(y).max() * env(n, 0.04, 1.2)
    w = whoosh(dur * 0.7, 900, 6000, 0.45)
    out = np.stack([y * 0.55, y * 0.55], 1)
    out[:len(w)] += w * 0.8
    return out


def chime(dur=1.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for f0, start in ((1318.5, 0.0), (1975.5, 0.13)):
        tt = np.clip(t - start, 0, None)
        on = (t >= start).astype(float)
        for h, a in ((1, 1.0), (2.01, 0.35), (3.02, 0.12)):
            y += on * a * np.sin(2 * np.pi * f0 * h * tt) * np.exp(-tt * 5.5)
    y /= np.abs(y).max()
    return np.stack([y, y], 1) * 0.5


def pop(dur=0.07):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 900 * np.exp(-t * 30) + 280
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 55)
    return np.stack([y, y], 1) * 0.5


def read_wav(path):
    with wave.open(path) as w:
        ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        data = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float64) / 32768
    data = data.reshape(-1, ch)
    if ch == 1:
        data = np.repeat(data, 2, 1)
    assert sr == SR, f"voice must be {SR} Hz"
    return data


def write_wav(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def main():
    plan_p, voice_p, out_p = sys.argv[1:4]
    with open(plan_p) as f:
        P = json.load(f)
    total = P.get("total_frames", P["n_frames"]) / P["fps"]
    voice = read_wav(voice_p)
    mix = np.zeros((int(total * SR) + SR, 2))
    mix[:len(voice)] += voice[:len(mix)]

    def add(sound, at, gain_db):
        i = int(max(0, at) * SR)
        g = 10 ** (gain_db / 20)
        seg = sound[: max(0, len(mix) - i)]
        mix[i:i + len(seg)] += seg * g

    if P.get("title"):
        add(shimmer(), P["title"]["t0"] - 0.05, -17)
    for b in P.get("bands", []):
        add(whoosh(0.42), b["t0"] - 0.12, -15)
        add(whoosh(0.3, 500, 2600), b["t1"] - 0.3, -19)
    for f in P.get("fulls", []):
        add(whoosh(0.4, 400, 4200), f["t0"] - 0.12, -16)
    q = P.get("quote")
    if q:
        add(whoosh(0.55, 250, 5000), q["t0"] - 0.1, -13)
        add(impact(), q["t0"] + 0.3, -20)
        add(whoosh(0.5, 300, 4500), q["t1"] - 0.55, -15)
    for c in P.get("captions", []):
        for w in c["words"]:
            if w.get("key"):
                add(pop(), w["s"] - 0.02, -24)
    e = P.get("end")
    if e:
        add(whoosh(0.5, 250, 4000), e["t0"] - 0.15, -14)
        add(impact(), e["t0"] + 0.1, -20)
        add(chime(), e["t0"] + 0.75, -19)

    tmp = out_p + ".raw.wav"
    write_wav(tmp, mix[: int(total * SR)])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af",
                    "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), out_p], check=True)
    print("audio ->", out_p, f"{total:.2f} s")


if __name__ == "__main__":
    main()
