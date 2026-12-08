# KABLI MS — Style D montage ("Captions look")

**بالدارجة:** هاد الدوسي يخدم المونطاج بنفس الستيل تاع الفيديو `Captions_EF7802.mp4` اللي بعثو Mustapha
(8 ديسمبر 2026): الكلام يتكتب كلمة بكلمة والكلمة اللي راك تقولها تولي ذهبية، عنوان كبير فوق، زوم في كل قطعة،
شريط ذهبي مايل مع صورة تحتو، كادر "اقتباس" للسؤال القوي، والنهاية بالواتساب. اللون الافتراضي هو الذهبي تاع
KABLI MS (`--accent gold`)، والأصفر كيما الفيديو الأصلي موجود (`--accent yellow`).

## The look (measured on the reference, 1080×1920, 30 fps)

| Element | Reference | Here |
|---|---|---|
| Intro | vertical black blinds (≈10 px period) + grain over the first 0.75 s | same, plus the one intro zoom (1.12 → 1) |
| Title | topic word top-centre: white heavy italic copy stacked over a 3D gold/yellow copy, 0.35–4.6 s | Montserrat Black Italic (Alexandria Black if Arabic), extruded metallic gold, shine sweep |
| Captions | 1–4 words, appear word by word in place, the word being said is yellow + glow, Latin words uppercase heavy italic, under the chin (≈70 %) | Cairo Black 80 px / Montserrat Black Italic, Blanc Ivoire + metallic gold active word, auto-placed under the chin from a face track |
| Zoom cuts | hard cuts between framings (1.0 / ~1.3 / closer) | zoom cycle 1.0, 1.24, 1.08, 1.34 … per shot (shots = silence cuts, split to 1.8–4.5 s) + 2 % push inside a shot |
| Band b-roll | diagonal yellow band (rising to the right) with an image under it, face pushed up and zoomed, slides up 0.3 s / down 0.24 s | gold band Champagne → Royal with sheen, image or navy brand card with gold icon |
| Full b-roll | full-screen image, blinds transition in, captions at 50 % | same, Ken Burns 1.04 → 1.12 |
| Quote card | iris circle opens on a dark pinstripe card with a big quote mark, yellow shards burst, rhetorical question stacked line by line; iris closes back with a second burst; quote mark stays over the footage ≈1.6 s | Bleu Minuit pinstripe card (near-black in yellow mode), metallic gold “ and gold shards |
| End | none in the reference | brand rule: 2.6 s WhatsApp end card (mascot ring, KABLI MS, ابعثلي درك, 0550 20 54 64, اتصال 0799 85 89 48, @kabli_ms) |
| Sound | voice only, a shimmer on the title and whooshes on the quote transitions | same + whooshes on band / b-roll, impact + chime on the end card, −14 LUFS |

## Pipeline

Needs: ffmpeg, Python 3 with numpy, `opencv-python-headless<5`, `faster-whisper`; Node with Playwright (pre-installed here).
All Python runs with `-I`. Times given to `autoplan.py` are on the **cut** timeline.

```bash
# 0) words with timings: Whisper large-v3 (needs huggingface.co + us.aws.cdn.hf.co), or Mustapha's own text
python3 -I montage/transcribe.py RAW.mov work/words.json
python3 -I montage/transcribe.py RAW.mov work/words.json --script script.txt
# -> proofread work/words.txt (Darija spelling), fix words.json if needed

# 1) normalize 1080x1920/30fps, cut pauses > 0.35 s, frames + voice + face track
python3 -I montage/prep.py RAW.mov work --words work/words.json

# 2) plan: title, b-roll moments, quote (auto = first question in the middle), key words
python3 -I montage/autoplan.py work --title "SPONSORING" \
    --band "12.0-14.5:/path/broll.jpg" --band "30-32.5::chart:الإعلانات|الممولة" \
    --full "40-42.5:/path/photo.jpg" --key "سبونسور" [--quote 21.4-23.1] [--logo mascot.png] [--accent yellow]

# 3) check ~10 frames, then render everything (≈1.5 min for 60 s)
python3 -I montage/make_video.py work --preview 1.5,4,13,22,23.5,41,61
python3 -I montage/make_video.py work --out final.mp4
```

`plan.json` can be edited by hand before rendering: caption text/timing (`captions[].words`), positions (`y`),
zooms (`shots[].z`), band geometry (`yL`, `yR`, `thick`, `z`, `face_y`), quote timing (`t0`, `t1`, `tail`).

Files: `engine.html` (canvas, pure `render(t)`), `render.js` (Playwright, parallel workers), `sfx.py` (synthesized SFX + mix + loudnorm),
`fonts/` (Cairo, Montserrat, Alexandria, Krona One — SIL OFL).
