#!/usr/bin/env python3
"""Step 3: build plan.json (what engine.html draws) from prep.py's outputs.

usage:
  python3 -I autoplan.py WORKDIR --title "SPONSORING" \
      [--quote 21.4-23.1] [--band 9.0-11.4:/path/img.jpg] [--band 30-32.5::chart:الإعلانات|الممولة] \
      [--full 40-42.5:/path/img.jpg] [--key LOGO,سبونسور] [--accent gold|yellow] [--logo mascot.png] [--end 2.6]

Times are seconds on the CUT timeline (after silence removal).
--band / --full value: START-END[:image][:icon:line1|line2]  (no image -> navy brand card with a gold icon)
Without --quote the first question (؟ / واش / علاش / كيفاش...) in the middle of the video is used.
Edit plan.json by hand afterwards if needed (caption text, positions, zooms), then render.
"""
import argparse
import json
import os
import re
import statistics as st

ZOOMS = [1.0, 1.24, 1.08, 1.34, 1.0, 1.18, 1.12, 1.3]
QWORDS = ("واش", "وش", "علاش", "كيفاش", "شكون", "وقتاش", "قداش", "وين", "؟", "?")
PUNCT = re.compile(r"[.!,،:;\"«»…]+")


def load(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p) as f:
        return json.load(f)


def parse_span(v):
    parts = v.split(":")
    a, b = (float(x) for x in parts[0].split("-"))
    img = parts[1] if len(parts) > 1 and parts[1] else None
    card = None
    if len(parts) > 2:
        card = {"icon": parts[2] or "chart",
                "lines": [x for x in (parts[3].split("|") if len(parts) > 3 else []) if x]}
    return {"t0": a, "t1": b, "img": os.path.abspath(img) if img else None, "card": card}


def group_words(words):
    out, cur = [], []
    for w in words:
        if cur:
            gap = w["s"] - cur[-1]["e"]
            chars = sum(len(x["w"]) for x in cur) + len(w["w"])
            if len(cur) >= 4 or chars > 20 or gap > 0.3 or re.search(r"[.!?؟،,]$", cur[-1]["raw"]):
                out.append(cur)
                cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("--title")
    ap.add_argument("--title-end", type=float, default=4.6)
    ap.add_argument("--quote")
    ap.add_argument("--no-quote", action="store_true")
    ap.add_argument("--band", action="append", default=[])
    ap.add_argument("--full", action="append", default=[])
    ap.add_argument("--key", default="")
    ap.add_argument("--accent", default="gold", choices=["gold", "yellow"])
    ap.add_argument("--logo")
    ap.add_argument("--end", type=float, default=2.6)
    ap.add_argument("--words", help="words file (default WORKDIR/words_out.json)")
    ap.add_argument("--out", help="plan path (default WORKDIR/plan.json)")
    args = ap.parse_args()

    work = os.path.abspath(args.work)
    tl = load(os.path.join(work, "timeline.json"))
    faces = load(os.path.join(work, "faces.json"), [])
    words = (load(args.words or os.path.join(work, "words_out.json"), {"words": []}) or {"words": []})["words"]
    W, H, fps, n = tl["W"], tl["H"], tl["fps"], tl["n_frames"]
    dur = n / fps

    for w in words:
        w["raw"] = w["w"]
        w["w"] = PUNCT.sub("", w["w"]).strip()
    words = [w for w in words if w["w"]]
    keys = {k.strip().lower() for k in args.key.split(",") if k.strip()}

    # ---- face (global + per shot) ----
    def face_stats(fs):
        if not fs:
            return None
        return {"fx": st.median([f["x"] + f["w"] / 2 for f in fs]), "fy": st.median([f["y"] + f["h"] / 2 for f in fs]),
                "top": st.median([f["y"] for f in fs]), "bottom": st.median([f["y"] + f["h"] for f in fs]),
                "h": st.median([f["h"] for f in fs])}
    g_face = face_stats(faces) or {"fx": W / 2, "fy": H * 0.42, "top": H * 0.3, "bottom": H * 0.54, "h": H * 0.24}

    # ---- caption groups ----
    groups = group_words(words)
    caps = []
    for gi, g in enumerate(groups):
        t0 = g[0]["s"] - 0.04
        nxt = groups[gi + 1][0]["s"] - 0.04 if gi + 1 < len(groups) else dur
        t1 = min(nxt, g[-1]["e"] + 0.45)
        caps.append({"t0": round(t0, 3), "t1": round(t1, 3), "layout": "line",
                     "words": [{"w": w["w"] + "؟" if w["raw"].strip()[-1:] == "?" else w["w"],
                                "s": w["s"], "e": w["e"], "key": w["w"].lower() in keys} for w in g]})

    # ---- shots: cut points + splits at caption boundaries (1.8 .. 4.5 s) ----
    bounds = sorted({0.0, dur} | {round(s["out0"], 3) for s in tl["segments"]})
    cap_starts = [c["t0"] for c in caps]
    shots_b, changed = bounds[:], True
    while changed:
        changed = False
        for a, b in zip(shots_b, shots_b[1:]):
            if b - a > 4.5:
                mid = (a + b) / 2
                cands = [x for x in cap_starts if a + 1.8 <= x <= b - 1.8]
                cut = min(cands, key=lambda x: abs(x - mid)) if cands else mid
                shots_b = sorted(set(shots_b) | {round(cut, 3)})
                changed = True
                break
    shots = []
    for k, (a, b) in enumerate(zip(shots_b, shots_b[1:])):
        fs = face_stats([f for f in faces if a <= f["t"] < b]) or g_face
        shots.append({"t0": a, "t1": b, "z": ZOOMS[k % len(ZOOMS)], "fx": round(fs["fx"]), "fy": round(fs["fy"]),
                      "top": fs["top"], "bottom": fs["bottom"], "h": fs["h"]})

    def shot_at(t):
        for s in shots:
            if s["t0"] <= t < s["t1"]:
                return s
        return shots[-1]

    for c in caps:
        s = shot_at((c["t0"] + c["t1"]) / 2)
        z = s["z"]
        chin = s["fy"] + (s["bottom"] - s["fy"]) * z
        y = chin + 0.3 * s["h"] * z
        if chin + 60 > 0.79 * H:           # no room under the chin: go above the head
            y = max(0.12 * H, s["fy"] - (s["fy"] - s["top"]) * z - 130)
        c["y"] = round(min(max(y, 0.6 * H), 0.79 * H) if chin + 60 <= 0.79 * H else y)

    # ---- quote card ----
    quote = None
    if not args.no_quote:
        qc = None
        if args.quote:
            a, b = (float(x) for x in args.quote.split("-"))
            quote = {"t0": a, "t1": b}
        else:
            for c in caps:
                if 0.2 * dur < c["t0"] < 0.8 * dur and any(any(q in w["w"] for q in QWORDS) for w in c["words"]):
                    qc = c
                    break
            if qc:
                t0 = qc["t0"] - 0.08
                quote = {"t0": round(t0, 3), "t1": round(max(qc["words"][-1]["e"] + 0.35, t0 + 1.5), 3)}
        if quote:
            quote["tail"] = round(quote["t1"] + 1.6, 3)
            quote["mark_y"] = 0.29
            for c in caps:
                if c["t0"] < quote["t1"] - 0.2 and c["t1"] > quote["t0"] + 0.1:
                    c["layout"], c["y"] = "stack", round(0.48 * H)
                    c["t1"] = round(min(c["t1"], quote["t1"] - 0.15), 3)  # gone before the face is back

    # ---- b-roll ----
    bands = [parse_span(v) for v in args.band]
    fulls = [parse_span(v) for v in args.full]

    def snap_to_captions(o):
        # start/end the b-roll exactly on caption groups so no caption jumps mid-way
        if caps:
            o["t0"] = min((c["t0"] for c in caps), key=lambda x: abs(x - o["t0"]))
            ends = [c["t1"] for c in caps if c["t1"] > o["t0"] + 1.2]
            if ends:
                o["t1"] = min(ends, key=lambda x: abs(x - o["t1"]))
        return o

    def captions_in(o):
        return [c for c in caps if c["t0"] < o["t1"] - 0.05 and c["t1"] > o["t0"] + 0.05]

    for b in bands:
        snap_to_captions(b)
        b.update({"yL": 0.67, "yR": 0.52, "thick": 116, "z": 1.3, "face_y": round(0.27 * H)})
        for c in captions_in(b):
            c["y"], c["layout"] = round(0.52 * H - 70), "line"
    for f in fulls:
        snap_to_captions(f)
        for c in captions_in(f):
            c["y"], c["layout"] = round((0.5 if f["img"] else 0.66) * H), "line"

    plan = {"W": W, "H": H, "fps": fps, "n_frames": n, "duration": round(dur, 3),
            "frames_dir": os.path.join(work, "frames"), "accent": args.accent,
            "intro": {"t1": 0.75}, "shots": shots, "captions": caps,
            "bands": bands, "fulls": fulls, "quote": quote}
    if args.title:
        plan["title"] = {"text": args.title, "t0": 0.35, "t1": args.title_end}
    if args.logo:
        plan["logo"] = os.path.abspath(args.logo)
    if args.end > 0:
        plan["end"] = {"t0": round(dur, 3), "t1": round(dur + args.end, 3)}
        plan["total_frames"] = n + round(args.end * fps)
    with open(args.out or os.path.join(work, "plan.json"), "w") as f:
        json.dump(plan, f, ensure_ascii=False, indent=1)
    print(f"plan: {len(caps)} caption groups, {len(shots)} shots, quote={quote}, "
          f"{len(bands)} bands, {len(fulls)} full b-roll, total {plan.get('total_frames', n)} frames")


if __name__ == "__main__":
    main()
