#!/usr/bin/env python3
"""Step 0: words with timings (source time) -> words.json for prep.py / autoplan.py.

Two ways:
  A) Whisper (best):   python3 -I transcribe.py RAW_VIDEO words.json [--model large-v3] [--model-dir DIR]
     needs faster-whisper and the model from huggingface.co (hosts: huggingface.co, us.aws.cdn.hf.co).
  B) Mustapha's text:  python3 -I transcribe.py RAW_VIDEO words.json --script script.txt
     no model: the words of script.txt are spread over the speech found by silencedetect,
     in proportion to their length (good enough for 1-4 word captions; check the result).
Also writes words.txt (one caption line per pause) to proofread the Darija spelling.
"""
import argparse
import json
import re
import subprocess

PROMPT = ("سلام خاوتي، اليوم نهدرو على الإعلانات الممولة، السبونسور، الفيسبوك والانستغرام، "
          "الطلبيات، الصفحة، الكليان، اللوغو، الموقع. Meta Ads, Facebook, Instagram, Shopify, LOGO, WhatsApp.")


def speech_regions(path, noise_db=-35, min_d=0.2):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", f"silencedetect=n={noise_db}dB:d={min_d}",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                "-of", "default=nw=1:nk=1", path], capture_output=True, text=True).stdout)
    st = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", err)]
    en = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", err)]
    regs, cur = [], 0.0
    for s, e in zip(st, en + [dur] * (len(st) - len(en))):
        if s - cur > 0.08:
            regs.append([cur, s])
        cur = e
    if dur - cur > 0.08:
        regs.append([cur, dur])
    return regs


def align_script(path, text):
    words = text.split()
    regs = speech_regions(path)
    total = sum(b - a for a, b in regs)
    weights = [len(w) + 1.5 for w in words]
    per = total / sum(weights)
    out, ri, t = [], 0, regs[0][0]
    for w, wt in zip(words, weights):
        d = wt * per
        while ri < len(regs) - 1 and t + d * 0.5 > regs[ri][1]:
            ri += 1
            t = max(t, regs[ri][0])
        out.append({"w": w, "s": round(t, 3), "e": round(min(t + d, regs[ri][1]), 3), "p": 0.5})
        t += d
    return out


def whisper(path, model, model_dir, lang):
    from faster_whisper import WhisperModel
    m = WhisperModel(model_dir or model, device="cpu", compute_type="int8", cpu_threads=4)
    segs, _ = m.transcribe(path, language=lang, word_timestamps=True, beam_size=5, vad_filter=True,
                           initial_prompt=PROMPT, condition_on_previous_text=False)
    out = []
    for s in segs:
        for w in s.words or []:
            if w.word.strip():
                out.append({"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3),
                            "p": round(w.probability, 3)})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("out")
    ap.add_argument("--script")
    ap.add_argument("--model", default="large-v3")
    ap.add_argument("--model-dir")
    ap.add_argument("--lang", default="ar")
    a = ap.parse_args()
    if a.script:
        with open(a.script, encoding="utf-8") as f:
            words = align_script(a.video, f.read())
    else:
        words = whisper(a.video, a.model, a.model_dir, a.lang)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"words": words}, f, ensure_ascii=False, indent=1)
    lines, cur = [], []
    for i, w in enumerate(words):
        cur.append(w["w"])
        if i + 1 == len(words) or words[i + 1]["s"] - w["e"] > 0.3:
            lines.append(f'{w["e"]:7.2f}  ' + " ".join(cur))
            cur = []
    with open(a.out.rsplit(".", 1)[0] + ".txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"{len(words)} words -> {a.out}")


if __name__ == "__main__":
    main()
