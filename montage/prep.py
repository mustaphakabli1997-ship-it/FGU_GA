#!/usr/bin/env python3
"""Step 1 of the KABLI MS "style D" edit (Captions-app look).

Normalizes a raw talking-head video to 1080x1920 / 30 fps, cuts the silences,
exports the frames of the cut timeline as JPEGs, the cut voice as WAV, and a
face track used for zoom centres and caption placement.

usage:
  python3 -I prep.py RAW_VIDEO WORKDIR [--words words.json] [--gap 0.35] [--pad 0.07]

With --words (output of transcribe.py, source-time words) the cuts follow the
words; without it they follow ffmpeg silencedetect (-35 dB).
Outputs in WORKDIR: norm.mp4, base.mp4, voice.wav, frames/00001.jpg..,
timeline.json, faces.json and, with --words, words_out.json.
"""
import argparse
import json
import os
import re
import subprocess
import sys

FPS = 30
W, H = 1080, 1920


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def probe_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", path],
        check=True, capture_output=True, text=True).stdout.strip()
    return float(out)


def normalize(raw, out):
    # cover-crop to 9:16, lanczos upscale, light sharpening for low-res phones
    vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
          f"crop={W}:{H},unsharp=5:5:0.55:5:5:0.0,fps={FPS},format=yuv420p")
    run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-vf", vf,
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
         "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", out])


def silences(path, noise_db=-35, min_d=0.3):
    err = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", path, "-af",
         f"silencedetect=n={noise_db}dB:d={min_d}", "-f", "null", "-"],
        capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", err)]
    return list(zip(starts, ends + [None] * (len(starts) - len(ends))))


def speech_from_silence(dur, sil, pad):
    segs, cur = [], 0.0
    for s, e in sil:
        if s - cur > 0.05:
            segs.append([max(0.0, cur - pad), min(dur, s + pad)])
        cur = e if e is not None else dur
    if dur - cur > 0.05:
        segs.append([max(0.0, cur - pad), dur])
    return segs


def speech_from_words(dur, words, gap, pad):
    segs = []
    for w in words:
        a, b = w["s"] - pad, w["e"] + pad
        if segs and a - segs[-1][1] <= gap - 2 * pad:
            segs[-1][1] = max(segs[-1][1], b)
        else:
            segs.append([a, b])
    return [[max(0.0, a), min(dur, b)] for a, b in segs]


def snap(segs):
    """Align cut points to the 30 fps grid so audio and video stay in sync."""
    out = []
    for a, b in segs:
        fa, fb = round(a * FPS), round(b * FPS)
        if fb - fa >= 3:
            if out and fa <= out[-1][1]:
                out[-1][1] = max(out[-1][1], fb)
            else:
                out.append([fa, fb])
    return out  # frame indices


def cut(norm, frame_segs, base_mp4, voice_wav):
    parts, labels = [], []
    for i, (fa, fb) in enumerate(frame_segs):
        a, b = fa / FPS, fb / FPS
        d = b - a
        parts.append(f"[0:v]trim=start_frame={fa}:end_frame={fb},setpts=PTS-STARTPTS[v{i}]")
        parts.append(f"[0:a]atrim=start={a:.6f}:end={b:.6f},asetpts=PTS-STARTPTS,"
                     f"afade=t=in:d=0.012,afade=t=out:st={max(0.0, d - 0.012):.6f}:d=0.012[a{i}]")
        labels.append(f"[v{i}][a{i}]")
    fc = ";".join(parts) + ";" + "".join(labels) + f"concat=n={len(frame_segs)}:v=1:a=1[v][a]"
    script = base_mp4 + ".filter.txt"
    with open(script, "w") as f:
        f.write(fc)
    run(["ffmpeg", "-v", "error", "-y", "-i", norm, "-filter_complex_script", script,
         "-map", "[v]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", base_mp4,
         "-map", "[a]", "-c:a", "pcm_s16le", "-ar", "48000", voice_wav])


def face_track(frames_dir, n_frames, step=10):
    try:
        import cv2
    except ImportError:
        print("opencv not installed: no face track (pip install opencv-python-headless)")
        return []
    casc = [cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, n))
            for n in ("haarcascade_frontalface_default.xml", "haarcascade_frontalface_alt2.xml")]
    track = []
    for i in range(1, n_frames + 1, step):
        img = cv2.imread(os.path.join(frames_dir, f"{i:05d}.jpg"))
        if img is None:
            continue
        small = cv2.resize(img, (W // 3, H // 3))
        gray = cv2.equalizeHist(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY))
        best = None
        for c in casc:
            for (x, y, w, h) in c.detectMultiScale(gray, 1.1, 5, minSize=(40, 40)):
                if best is None or w * h > best[2] * best[3]:
                    best = (x, y, w, h)
            if best is not None:
                break
        if best is not None:
            x, y, w, h = (int(v * 3) for v in best)
            track.append({"t": round((i - 1) / FPS, 3), "x": x, "y": y, "w": w, "h": h})
    return track


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw")
    ap.add_argument("work")
    ap.add_argument("--words", help="words.json from transcribe.py (source time)")
    ap.add_argument("--gap", type=float, default=0.35, help="cut pauses longer than this")
    ap.add_argument("--pad", type=float, default=0.07, help="breath kept around speech")
    ap.add_argument("--no-cut", action="store_true")
    args = ap.parse_args()

    os.makedirs(args.work, exist_ok=True)
    norm = os.path.join(args.work, "norm.mp4")
    print("normalize ->", norm)
    normalize(args.raw, norm)
    dur = probe_duration(norm)

    words = None
    if args.words:
        with open(args.words) as f:
            words = json.load(f)["words"]
    if args.no_cut:
        segs = [[0.0, dur]]
    elif words:
        segs = speech_from_words(dur, words, args.gap, args.pad)
    else:
        segs = speech_from_silence(dur, silences(norm, -35, args.gap), args.pad)
    fsegs = snap(segs)

    base = os.path.join(args.work, "base.mp4")
    voice = os.path.join(args.work, "voice.wav")
    print(f"cut {len(fsegs)} segments ->", base)
    cut(norm, fsegs, base, voice)

    frames = os.path.join(args.work, "frames")
    os.makedirs(frames, exist_ok=True)
    for old in os.listdir(frames):
        os.remove(os.path.join(frames, old))
    run(["ffmpeg", "-v", "error", "-y", "-i", base, "-q:v", "2",
         os.path.join(frames, "%05d.jpg")])
    n_frames = len([n for n in os.listdir(frames) if n.endswith(".jpg")])

    tl, out = [], 0
    for fa, fb in fsegs:
        tl.append({"src0": fa / FPS, "src1": fb / FPS, "out0": out / FPS, "out1": (out + fb - fa) / FPS})
        out += fb - fa
    timeline = {"fps": FPS, "W": W, "H": H, "n_frames": n_frames,
                "duration": n_frames / FPS, "segments": tl}
    with open(os.path.join(args.work, "timeline.json"), "w") as f:
        json.dump(timeline, f, indent=1)

    if words:
        mapped = []
        for w in words:
            for s in tl:
                if s["src0"] - 0.02 <= w["s"] <= s["src1"]:
                    off = s["out0"] - s["src0"]
                    mapped.append({**w, "s": round(max(s["out0"], w["s"] + off), 3),
                                   "e": round(min(s["out1"], w["e"] + off), 3)})
                    break
        with open(os.path.join(args.work, "words_out.json"), "w") as f:
            json.dump({"words": mapped}, f, ensure_ascii=False, indent=1)

    faces = face_track(frames, n_frames)
    with open(os.path.join(args.work, "faces.json"), "w") as f:
        json.dump(faces, f)
    print(f"done: {n_frames} frames, {n_frames / FPS:.2f} s (was {dur:.2f} s), "
          f"{len(faces)} face samples")


if __name__ == "__main__":
    sys.exit(main())
