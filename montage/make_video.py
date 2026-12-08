#!/usr/bin/env python3
"""Step 4+6: render the frames of plan.json, make the sound, encode the final MP4.

usage: python3 -I make_video.py WORKDIR [--plan plan.json] [--out final.mp4] [--workers 3]
       python3 -I make_video.py WORKDIR --preview 0.5,9.2,16.0   (contact sheet only)
"""
import argparse
import json
import os
import shutil
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("--plan")
    ap.add_argument("--out")
    ap.add_argument("--workers", default="3")
    ap.add_argument("--preview", help="comma-separated seconds: render only these frames + contact sheet")
    args = ap.parse_args()

    work = os.path.abspath(args.work)
    plan_p = os.path.abspath(args.plan or os.path.join(work, "plan.json"))
    with open(plan_p) as f:
        plan = json.load(f)
    fps = plan["fps"]
    node = ["node", os.path.join(HERE, "render.js"), plan_p]

    if args.preview:
        out = os.path.join(work, "preview")
        shutil.rmtree(out, ignore_errors=True)
        idx = [min(plan.get("total_frames", plan["n_frames"]) - 1, round(float(s) * fps)) for s in args.preview.split(",")]
        subprocess.run(node + [out, "--only", ",".join(map(str, idx)), "--workers", args.workers], check=True)
        files = sorted(os.listdir(out))
        cols = min(7, len(files))
        rows = (len(files) + cols - 1) // cols
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-pattern_type", "glob", "-i", os.path.join(out, "*.jpg"),
                        "-vf", f"scale=360:640,tile={cols}x{rows}:padding=4:color=white", "-frames:v", "1",
                        os.path.join(work, "preview_sheet.jpg")], check=True)
        print("preview ->", os.path.join(work, "preview_sheet.jpg"))
        return

    frames = os.path.join(work, "render")
    shutil.rmtree(frames, ignore_errors=True)
    subprocess.run(node + [frames, "--workers", args.workers], check=True)
    audio = os.path.join(work, "final_audio.wav")
    subprocess.run(["python3", "-I", os.path.join(HERE, "sfx.py"), plan_p, os.path.join(work, "voice.wav"), audio],
                   check=True)
    out = os.path.abspath(args.out or os.path.join(work, "final.mp4"))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", os.path.join(frames, "%05d.jpg"),
                    "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                    "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", out], check=True)
    print("video ->", out)


if __name__ == "__main__":
    main()
