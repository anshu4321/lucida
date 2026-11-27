#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["mlx-whisper", "pillow", "numpy"]
# ///
"""Word-timed captions for a finished video, from ASR on its own soundtrack.

    uv run captions.py FILM.mp4 --script script.json --out captions/            # SRT + VTT + words.json + cards.json
    uv run captions.py FILM.mp4 --script script.json --out captions/ --burn "FILM (captioned).mp4" [--highlight]
    uv run captions.py FILM.mp4 --asr scribe …                                    # ElevenLabs Scribe instead of local Whisper

--script is optional but recommended: the ASR supplies *when* each word is spoken, and the script supplies *how it is spelled*
(technical terms, capitals, punctuation). Every difference between what was scripted and what was heard is printed,
because a difference is usually a narration fault worth hearing (a misread or dropped word), not a caption fault.
--script accepts script.json ({"segments":[{"text"}]}), or a .txt/.md file.
Cards follow broadcast rules: at most 2 lines of at most 42 characters, breaking at sentence ends and natural pauses,
1.2–7 s on screen, never overlapping. When burning in, each card goes at the bottom unless the picture already has
content there during that card, in which case it moves to the top (and if both are busy it stays at the bottom on a darker box).
"""
import argparse, json, re, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import asr as ASR

MAX_LINE, MAX_LINES, MIN_DUR, MAX_DUR, HOLD, PAUSE = 42, 2, 1.2, 7.0, 0.25, 0.32
WEAK_END = {"a", "an", "the", "of", "to", "in", "on", "at", "by", "for", "and", "or", "with", "from", "its", "their", "our", "that", "as", "is",
            "so", "such", "when", "whenever", "because", "which", "where", "than", "are", "was", "we", "it", "they", "both", "all", "each"}
FONTS = ["/System/Library/Fonts/Avenir Next.ttc", "/System/Library/Fonts/HelveticaNeue.ttc", "/System/Library/Fonts/Helvetica.ttc",
         "/Library/Fonts/Arial Unicode.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]


def load_script(p):
    p = Path(p)
    if p.suffix == ".json":
        j = json.loads(p.read_text()); return " ".join(s["text"] for s in j["segments"])
    return re.sub(r"[#*_>`]", " ", p.read_text())


SENT_END = re.compile(r"[.!?][\"”’)]?$")
KEEP = set()                     # word pairs never split across cards, e.g. {("quantum", "sensor")}, from --keep


def card_cost(ws, nxt):
    """Cost of one card: it must fit two lines of ≤ 42 characters; it should end where a listener pauses (a sentence end,
    then a comma, then a real pause), never straddle a sentence, and not be a tiny flash or a 7-second wall."""
    text = " ".join(w["w"] for w in ws); n = len(text)
    if n > MAX_LINE * MAX_LINES: return None
    lines = split_lines(ws)
    if any(len(" ".join(l)) > MAX_LINE for l in lines) or len(lines) > MAX_LINES: return None
    last = ws[-1]["w"]; gap = (nxt["t0"] - ws[-1]["t1"]) if nxt else 9
    if SENT_END.search(last) or nxt is None: c = 0
    elif re.search(r"[,;:]$", last): c = 6
    elif gap > PAUSE: c = 7
    else: c = 34 - 22 * min(gap / PAUSE, 1)                                # the longer the breath, the better the break
    if re.sub(r"\W", "", last.lower()) in WEAK_END: c += 30
    if nxt is not None and (re.sub(r"\W", "", last.lower()), re.sub(r"\W", "", nxt["w"].lower())) in KEEP: c += 60
    if any(SENT_END.search(w["w"]) for w in ws[:-1]): c += 45          # a sentence ends inside the card
    if n < max(8, 0.21 * MAX_LINE * MAX_LINES): c += 22
    dur = ws[-1]["t1"] - ws[0]["t0"]
    if dur > MAX_DUR: c += 40
    if dur < 0.9: c += 15
    c += ((n - 0.69 * MAX_LINE * MAX_LINES) / (0.29 * MAX_LINE)) ** 2      # gently prefer well-filled cards
    return c


def make_cards(words):
    N = len(words); best = [0.0] + [float("inf")] * N; back = [0] * (N + 1)
    for j in range(1, N + 1):                                              # best[j]: cheapest way to caption words[:j]
        for i in range(max(0, j - 24), j):
            if best[i] == float("inf"): continue
            c = card_cost(words[i:j], words[j] if j < N else None)
            if c is not None and best[i] + c < best[j]: best[j], back[j] = best[i] + c, i
    cards, j = [], N
    while j > 0: cards.append(words[back[j]:j]); j = back[j]
    cards.reverse()
    out = []
    for k, c in enumerate(cards):
        t0 = c[0]["t0"]; t1 = max(c[-1]["t1"] + HOLD, t0 + MIN_DUR)
        if k + 1 < len(cards): t1 = min(t1, cards[k + 1][0]["t0"])
        out.append({"t0": round(t0, 3), "t1": round(t1, 3), "words": c, "lines": split_lines(c)})
    # butt cards together across small gaps: even a 20 ms blank shows as a one-frame flicker when burned in
    for a, b in zip(out, out[1:]):
        if 0 <= b["t0"] - a["t1"] < 0.35: a["t1"] = b["t0"]
    return out


def split_lines(ws):
    toks = [w["w"] for w in ws]; full = " ".join(toks)
    if len(full) <= MAX_LINE: return [toks]
    best, bi = None, 1
    for i in range(1, len(toks)):
        a, b = " ".join(toks[:i]), " ".join(toks[i:])
        if len(a) > MAX_LINE or len(b) > MAX_LINE: continue
        cost = abs(len(a) - len(b)) * 0.6
        if re.search(r"[,;:.]$", toks[i - 1]): cost -= 12            # break after punctuation
        if re.sub(r"\W", "", toks[i - 1].lower()) in WEAK_END: cost += 14   # don't strand "the" at a line end
        if (re.sub(r"\W", "", toks[i - 1].lower()), re.sub(r"\W", "", toks[i].lower())) in KEEP: cost += 30   # --keep terms stay on one line too
        if len(b) > len(a) + 8: cost += 4                              # prefer a pyramid (shorter top line reads as heavier)
        if best is None or cost < best: best, bi = cost, i
    return [toks[:bi], toks[bi:]]


def ts(t, sep=","):
    h, r = divmod(max(t, 0), 3600); m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d}{sep}{int(round((s % 1) * 1000)) % 1000:03d}"


def write_outputs(cards, words, out: Path, stem):
    out.mkdir(parents=True, exist_ok=True)
    srt = "\n".join(f"{i + 1}\n{ts(c['t0'])} --> {ts(c['t1'])}\n" + "\n".join(" ".join(l) for l in c["lines"]) + "\n" for i, c in enumerate(cards))
    (out / f"{stem}.srt").write_text(srt)
    vtt = ["WEBVTT", ""]
    for c in cards:                                                     # word-level karaoke timestamps inside each cue
        body, k = [], 0
        for li, line in enumerate(c["lines"]):
            parts = []
            for tok in line:
                w = c["words"][k]; k += 1
                parts.append((f"<{ts(w['t0'], '.')}>" if k > 1 else "") + f"<c>{tok}</c>")
            body.append(" ".join(parts))
        vtt += [f"{ts(c['t0'], '.')} --> {ts(c['t1'], '.')}", *body, ""]
    (out / f"{stem}.vtt").write_text("\n".join(vtt))
    (out / "words.json").write_text(json.dumps(words, indent=0))
    (out / "cards.json").write_text(json.dumps([{k: v for k, v in c.items()} for c in cards], indent=1))


def probe(video):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration",
                                   "-of", "json", str(video)], capture_output=True, text=True).stdout)
    s = j["streams"][0]; n, d = s["r_frame_rate"].split("/")
    return int(s["width"]), int(s["height"]), float(n) / float(d), float(j["format"]["duration"])


def grab(video, t, w=480, h=270):
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", "-vf", f"scale={w}:{h}", "-f", "rawvideo",
                        "-pix_fmt", "gray", "-"], capture_output=True)
    return np.frombuffer(r.stdout, dtype=np.uint8).reshape(h, w).astype(float) if len(r.stdout) == w * h else None


def busy(frames, box):
    """How much picture is inside box (x0,y0,x1,y1 in 0–1): the fraction of its pixels that stand out from the box's own
    background, plus edge energy. A flat backdrop (black, or a uniform ground or sky) scores 0; text, lines and plots do not."""
    import numpy as np
    score = 0
    for f in frames:
        if f is None: continue
        h, w = f.shape; x0, y0, x1, y1 = int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)
        r = f[y0:y1, x0:x1]; bg = np.median(r)
        edge = np.abs(np.diff(r, axis=1)).mean() + np.abs(np.diff(r, axis=0)).mean()
        score = max(score, float((np.abs(r - bg) > 28).mean()) + edge / 60)
    return score


def burn(video, cards, dst, highlight, font_path=None, size_frac=0.043, bottom_frac=0.055, top_frac=0.055, weight="Medium", place="auto"):
    from PIL import Image, ImageDraw, ImageFont
    W, H, fps, D = probe(video)
    fp = font_path or next(f for f in FONTS if Path(f).exists())
    size = int(round(min(H, W * 16 / 9) * size_frac))                  # 46 px at 1080p landscape; 65 px on a 1080×1920 reel
    font = ImageFont.truetype(fp, size, index=0)
    try: font = ImageFont.truetype(fp, size, index=[i for i in range(12) if ImageFont.truetype(fp, size, index=i).getname()[1] == weight][0])
    except Exception: pass
    lh = int(size * 1.28); pad_x, pad_y = int(size * 0.55), int(size * 0.28)
    tmp = Path(tempfile.mkdtemp(prefix="caps_")); lst = []
    blank = tmp / "blank.png"; Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(blank)
    margin, tmargin = int(H * bottom_frac), int(H * top_frac)
    positions = []
    for ci, c in enumerate(cards):
        lines = [" ".join(l) for l in c["lines"]]
        tw = max(font.getlength(l) for l in lines); bh = lh * len(lines) + 2 * pad_y; bw = tw + 2 * pad_x
        bottom = ((W - bw) / 2 / W, (H - margin - bh) / H, (W + bw) / 2 / W, (H - margin) / H)
        top = (bottom[0], tmargin / H, bottom[2], (tmargin + bh) / H)
        ts_ = [c["t0"] + (c["t1"] - c["t0"]) * q for q in (0.1, 0.5, 0.9)]
        frames = [grab(video, t) for t in ts_]
        b_bot, b_top = busy(frames, bottom), busy(frames, top)
        where, alpha = ("bottom", 150) if b_bot < 0.06 else ("top", 150) if b_top < 0.06 else ("bottom", 205)
        if place == "bottom": where, alpha = "bottom", (150 if b_bot < 0.06 else 185)   # starfields read as "busy"; keep cards put
        positions.append({"card": ci, "where": where, "busy_bottom": round(b_bot, 3), "busy_top": round(b_top, 3)})
        y0 = int((bottom if where == "bottom" else top)[1] * H); x0 = int((W - bw) / 2)
        states = [(c["t0"], None)] if not highlight else [(w["t0"] if k else c["t0"], k) for k, w in enumerate(c["words"])]
        for si, (t_start, hi) in enumerate(states):
            t_end = states[si + 1][0] if si + 1 < len(states) else c["t1"]
            img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
            d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=int(size * 0.3), fill=(0, 0, 0, alpha))
            k = 0
            for li, line in enumerate(c["lines"]):
                lw = font.getlength(" ".join(line)); x = (W - lw) / 2; y = y0 + pad_y + li * lh + (lh - size) * 0.35
                for tok in line:
                    col = (255, 221, 85, 255) if hi is not None and k == hi else (255, 255, 255, 255) if hi is None or k < hi else (225, 225, 225, 255)
                    d.text((x, y), tok, font=font, fill=col); x += font.getlength(tok + " "); k += 1
            f = tmp / f"c{ci:03d}_{si:02d}.png"; img.save(f); lst.append((f, t_start, t_end))
    # concat list: blank between cards, each state for exactly its duration
    seq, t = [], 0.0
    for f, a, b in lst:
        if a - t > 0.001: seq.append((blank, a - t))
        seq.append((f, b - a)); t = b
    seq.append((blank, max(D - t, 0.05)))
    txt = "".join(f"file '{f}'\nduration {d:.4f}\n" for f, d in seq) + f"file '{blank}'\n"
    (tmp / "list.txt").write_text(txt)
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"),
                        "-filter_complex", f"[1:v]fps={fps:g},format=rgba[c];[0:v][c]overlay=0:0:eof_action=pass:format=auto,format=yuv420p[v]",
                        "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-tune", "animation",
                        "-c:a", "copy", "-movflags", "+faststart", str(dst)], capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stderr[-2500:])
    return positions


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--script"); ap.add_argument("--out", default="captions")
    ap.add_argument("--asr", default="whisper", choices=["whisper", "scribe"]); ap.add_argument("--stem")
    ap.add_argument("--burn"); ap.add_argument("--highlight", action="store_true"); ap.add_argument("--font")
    ap.add_argument("--reel", action="store_true", help="vertical social preset: one line of ≤ 26 characters per card, 65 px Demi Bold, "
                    "word highlight, sitting above the Reels/Shorts/TikTok bottom overlay (box bottom at 75%% of the height)")
    ap.add_argument("--x", action="store_true", help="landscape social preset (X, LinkedIn): one bold line of ≤ 36 characters per card, "
                    "54 px Demi Bold at 1080p, word highlight, at the bottom")
    ap.add_argument("--keep", default="", help='comma-separated terms never split across cards, e.g. "quantum sensor,magnetic field"')
    ap.add_argument("--place", choices=["auto", "bottom"], help="auto (default): move a card to the top when the picture is busy under it; bottom: always bottom (for star fields and textures that only look busy)"); ap.add_argument("--max-line", type=int); ap.add_argument("--bottom", type=float, help="caption box bottom margin, fraction of height")
    a = ap.parse_args()
    global MAX_LINE, MAX_LINES
    for term in filter(None, (t.strip().lower() for t in a.keep.split(","))):
        ws = [re.sub(r"\W", "", w) for w in term.split()]; KEEP.update(zip(ws, ws[1:]))   # same normalisation as the lookup
    burn_kw = {}
    if a.reel:                  # one bold line per phrase, the spoken word lit, clear of the app's bottom overlay
        MAX_LINE, MAX_LINES = 26, 1; a.highlight = True
        burn_kw = dict(size_frac=0.034, bottom_frac=0.25, top_frac=0.15, weight="Demi Bold")
    if a.x:                     # the reel's phrase-by-phrase style, widened for a 16:9 feed video that autoplays muted
        MAX_LINE, MAX_LINES = 36, 1; a.highlight = True
        burn_kw = dict(size_frac=0.05, bottom_frac=0.055, top_frac=0.06, weight="Demi Bold")
    if a.max_line: MAX_LINE = a.max_line
    if a.bottom is not None: burn_kw["bottom_frac"] = a.bottom
    if a.place: burn_kw["place"] = a.place
    video, out = Path(a.video), Path(a.out); out.mkdir(parents=True, exist_ok=True)
    stem = a.stem or video.stem
    wav = ASR.extract_wav(video, out / "_asr.wav")
    script_text = load_script(a.script) if a.script else None
    heard = ASR.transcribe(wav, a.asr, prompt=script_text[:800] if script_text else None, cache=out / f"asr_{a.asr}.json", key_dir=video.parent)
    print(f"ASR ({a.asr}): {len(heard)} words")
    if script_text:
        sw = ASR.script_words(script_text)
        words, ops = ASR.align(sw, heard)
        print(f"script alignment: WER {ASR.wer(sw, heard) * 100:.1f}% ({len(sw)} scripted words)")
        for kind, s, h, t in ops:
            print(f"  {kind:>3} @ {t if t is not None else '?':>6}  script: {s!r:<34} heard: {h!r}")
    else:
        words = [dict(w, src="asr") for w in heard]
    cards = make_cards(words)
    write_outputs(cards, words, out, stem)
    print(f"{len(cards)} cards → {out / (stem + '.srt')}, .vtt (word timing), words.json, cards.json")
    for c in cards:
        print(f"  {ts(c['t0'])}–{ts(c['t1'])[3:]}  " + " / ".join(" ".join(l) for l in c["lines"]))
    if a.burn:
        pos = burn(video, cards, a.burn, a.highlight, a.font, **burn_kw)
        (out / "placement.json").write_text(json.dumps(pos, indent=0))
        moved = [p["card"] + 1 for p in pos if p["where"] == "top"]
        print(f"burned → {a.burn}" + (f"; cards moved to the top to clear on-screen content: {moved}" if moved else ""))


if __name__ == "__main__":
    main()
