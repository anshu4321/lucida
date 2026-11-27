#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["mlx-whisper", "pillow", "numpy"]
# ///
"""Independent QA of a rendered film: the numbers, plus screenshots paired with what is being said, for a visual review.

    uv run critic.py FILM.mp4 --script script.json --out critic/
        [--every 3] [--asr whisper|scribe] [--lufs -16] [--voice-stem audio/_mix/voice_in_mix.wav --music-stem audio/_mix/music_in_mix.wav]
        [--facts FACTS.md]

Writes critic/report.md (read it), critic/report.json, and critic/sheet_NN.jpg contact sheets. Each frame on a sheet is labelled
with its timestamp and the words being spoken around that moment, so picture–narration agreement can be judged by eye.
Automatic checks: format, loudness, true peak, clipping, mid-film silences, narration vs script (ASR word error rate and
every difference), low-confidence words, voice-over-music ratio during speech (with stems), black frames, near-empty frames
while the narrator talks (dead air), long frozen holds, and flashes.
"""
import argparse, json, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "film-captions" / "scripts"))
import asr as ASR  # noqa: E402


def run(args, binary=False):
    r = subprocess.run(args, capture_output=True, text=not binary)
    return r


def probe(v):
    j = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(v)]).stdout)
    vs = next(s for s in j["streams"] if s["codec_type"] == "video")
    au = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    sub = [s for s in j["streams"] if s["codec_type"] == "subtitle"]
    n, d = vs["r_frame_rate"].split("/")
    return {"width": int(vs["width"]), "height": int(vs["height"]), "fps": round(float(n) / float(d), 3), "vcodec": vs["codec_name"],
            "pix_fmt": vs.get("pix_fmt"), "duration": float(j["format"]["duration"]), "bitrate_mbps": round(int(j["format"].get("bit_rate", 0)) / 1e6, 2),
            "acodec": au and au["codec_name"], "sample_rate": au and int(au["sample_rate"]), "channels": au and au["channels"],
            "subtitle_tracks": len(sub), "video_duration": float(vs.get("duration", j["format"]["duration"])),
            "audio_duration": float(au.get("duration", 0)) if au else 0}


def ebur128(v):
    e = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(v), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    s = e[e.rfind("Summary:"):]
    g = lambda k: float(re.search(k + r":\s+(-?[\d.]+|-inf)", s).group(1).replace("-inf", "-120"))
    return {"integrated_lufs": g("I"), "lra_lu": g("LRA"), "true_peak_dbtp": g("Peak")}


def pcm(v, sr=48000, ch=2):
    import numpy as np
    r = run(["ffmpeg", "-v", "error", "-i", str(v), "-vn", "-ac", str(ch), "-ar", str(sr), "-f", "f32le", "-"], binary=True)
    return np.frombuffer(r.stdout, dtype=np.float32).reshape(-1, ch)


def rms_db(x):
    import numpy as np
    return float(20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-12))


def frames_metrics(v, fps=5, w=320, h=180):
    import numpy as np
    r = run(["ffmpeg", "-v", "error", "-i", str(v), "-vf", f"fps={fps},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"], binary=True)
    a = np.frombuffer(r.stdout, dtype=np.uint8)
    n = len(a) // (w * h); a = a[: n * w * h].reshape(n, h, w).astype(np.float32)
    out, prev = [], None
    for i, f in enumerate(a):
        bg = np.median(f)
        detail = float((np.abs(f - bg) > 22).mean())
        motion = float(np.abs(f - prev).mean()) if prev is not None else 0.0
        out.append({"t": i / fps, "luma": float(f.mean()), "detail": detail, "motion": motion}); prev = f
    return out


def spans(ts, cond, min_len, step):
    res, start = [], None
    for t, c in zip(ts, cond):
        if c and start is None: start = t
        if not c and start is not None:
            if t - start >= min_len: res.append((round(start, 2), round(t, 2)))
            start = None
    if start is not None and ts and ts[-1] + step - start >= min_len: res.append((round(start, 2), round(ts[-1] + step, 2)))
    return res


def speech_intervals(words, gap=0.6):
    iv = []
    for w in words:
        if iv and w["t0"] - iv[-1][1] < gap: iv[-1][1] = w["t1"]
        else: iv.append([w["t0"], w["t1"]])
    return iv


def speaking(t, iv):
    return any(a <= t <= b for a, b in iv)


def said_near(words, t, before=1.6, after=1.2):
    return " ".join(w["w"] for w in words if t - before <= w["t0"] <= t + after)


def contact_sheets(v, times, words, out, cols=3, rows=3, tw=640, aspect=16 / 9):
    """Frames keep the video's own aspect ratio: 3×3 for landscape, 5×2 of portrait frames for a reel."""
    from PIL import Image, ImageDraw, ImageFont
    if aspect < 1: cols, rows, tw = 5, 2, 384
    th = int(round(tw / aspect)); bar = 74
    fp = next((f for f in ["/System/Library/Fonts/HelveticaNeue.ttc", "/System/Library/Fonts/Helvetica.ttc", "/Library/Fonts/Arial Unicode.ttf"] if Path(f).exists()), None)
    font = ImageFont.truetype(fp, 19) if fp else ImageFont.load_default()
    fdir = out / "frames"; fdir.mkdir(parents=True, exist_ok=True)
    sheets, per = [], cols * rows
    for s in range(0, len(times), per):
        sheet = Image.new("RGB", (cols * tw, rows * (th + bar)), (24, 24, 24)); d = ImageDraw.Draw(sheet)
        for k, t in enumerate(times[s: s + per]):
            f = fdir / f"t{t:07.2f}.jpg"
            if not f.exists():
                run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", str(v), "-frames:v", "1", "-q:v", "2", str(f)])
            try: im = Image.open(f).convert("RGB").resize((tw, th))
            except Exception: continue
            x, y = (k % cols) * tw, (k // cols) * (th + bar)
            sheet.paste(im, (x, y))
            txt = f"{t:6.2f}s  “{said_near(words, t, 1.2, 0.8)}”"
            lines, cur = [], ""
            for wd in txt.split():
                if font.getlength(cur + " " + wd) > tw - 16: lines.append(cur); cur = wd
                else: cur = (cur + " " + wd).strip()
            lines.append(cur)
            for li, ln in enumerate(lines[:3]): d.text((x + 8, y + th + 4 + li * 22), ln, font=font, fill=(235, 235, 200))
        p = out / f"sheet_{len(sheets) + 1:02d}.jpg"; sheet.save(p, quality=88); sheets.append(p)
    return sheets


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--script"); ap.add_argument("--out", default="critic")
    ap.add_argument("--every", type=float, default=3.0); ap.add_argument("--asr", default="whisper", choices=["whisper", "scribe"])
    ap.add_argument("--lufs", type=float, default=-16); ap.add_argument("--tp", type=float, default=-1.0)
    ap.add_argument("--voice-stem"); ap.add_argument("--music-stem"); ap.add_argument("--facts")
    a = ap.parse_args()
    v, out = Path(a.video), Path(a.out); out.mkdir(parents=True, exist_ok=True)
    R, issues = {"video": str(v)}, []
    add = lambda sev, area, msg: issues.append({"severity": sev, "area": area, "msg": msg})

    # ---- format
    P = probe(v); R["format"] = P
    if abs(P["video_duration"] - P["audio_duration"]) > 0.25 and P["audio_duration"]:
        add("FAIL", "format", f"video {P['video_duration']:.2f} s vs audio {P['audio_duration']:.2f} s: streams differ in length")
    if min(P["height"], P["width"]) < 1080: add("WARN", "format", f"{P['width']}x{P['height']}: below 1080p")
    if P["pix_fmt"] != "yuv420p": add("WARN", "format", f"pix_fmt {P['pix_fmt']}: some players need yuv420p")
    if not P["acodec"]: add("FAIL", "format", "no audio stream")

    # ---- audio numbers
    L = ebur128(v); R["loudness"] = L
    if abs(L["integrated_lufs"] - a.lufs) > 1.0: add("FAIL", "audio", f"integrated {L['integrated_lufs']:.1f} LUFS, target {a.lufs}")
    if L["true_peak_dbtp"] > a.tp: add("FAIL", "audio", f"true peak {L['true_peak_dbtp']:.1f} dBTP > {a.tp}")
    import numpy as np
    x = pcm(v); mono = x.mean(axis=1)
    clip = int((np.abs(x) >= 0.999).sum()); R["clipped_samples"] = clip
    if clip: add("FAIL", "audio", f"{clip} clipped samples")
    win = 4800; nwin = len(mono) // win
    env = [rms_db(mono[i * win:(i + 1) * win]) for i in range(nwin)]
    quiet = spans([i * 0.1 for i in range(nwin)], [e < -50 for e in env], 1.0, 0.1)
    mid = [s for s in quiet if s[0] > 0.8 and s[1] < P["duration"] - 1.5]
    R["silences"] = mid
    for s in mid: add("WARN", "audio", f"near-silence {s[0]:.1f}–{s[1]:.1f} s (below −50 dBFS)")

    # ---- narration vs script
    wav = ASR.extract_wav(v, out / "_asr.wav")
    stext = None
    if a.script:
        sp = Path(a.script)
        stext = " ".join(s["text"] for s in json.loads(sp.read_text())["segments"]) if sp.suffix == ".json" else sp.read_text()
    heard = ASR.transcribe(wav, a.asr, prompt=(stext or "")[:800] or None, cache=out / f"asr_{a.asr}.json", key_dir=v.parent)
    R["asr_words"] = len(heard)
    words = heard
    if stext:
        sw = ASR.script_words(stext); words, ops = ASR.align(sw, heard); W = ASR.wer(sw, heard)
        R["wer"] = round(W, 4); R["differences"] = ops
        if W > 0.05: add("FAIL", "narration", f"WER {W * 100:.1f}% against the script")
        elif ops: add("WARN", "narration", f"WER {W * 100:.1f}%: {len(ops)} difference(s), listed below; listen to each")
    low = [w for w in heard if w["p"] < 0.4]
    R["low_confidence"] = low
    if len(low) > max(2, len(heard) * 0.03): add("WARN", "narration", f"{len(low)} low-confidence words (possible slurs or mispronunciations)")
    iv = speech_intervals(words); R["speech"] = [[round(p, 2), round(q, 2)] for p, q in iv]
    if iv:
        R["lead_in_s"] = round(iv[0][0], 2); R["tail_s"] = round(P["duration"] - iv[-1][1], 2)

    # ---- voice vs music during speech (from the mix stems)
    if a.voice_stem and a.music_stem:
        vs, ms = pcm(a.voice_stem).mean(axis=1), pcm(a.music_stem).mean(axis=1)
        ratios = []
        for p, q in iv:
            i0, i1 = int(p * 48000), int(q * 48000)
            if i1 - i0 > 4800: ratios.append(rms_db(vs[i0:i1]) - rms_db(ms[i0:i1]))
        if ratios:
            R["voice_over_music_db"] = {"min": round(min(ratios), 1), "median": round(float(np.median(ratios)), 1)}
            if min(ratios) < 8: add("WARN", "audio", f"music within {min(ratios):.1f} dB of the voice during a line (aim ≥ 10 dB)")
            if np.median(ratios) > 24: add("WARN", "audio", f"music barely audible under speech (median {np.median(ratios):.1f} dB below)")

    # ---- picture
    F = frames_metrics(v); ts = [f["t"] for f in F]
    med = float(np.median([f["detail"] for f in F])) or 1e-6
    R["picture"] = {"median_detail": round(med, 4)}
    black = spans(ts, [f["luma"] < 2 and f["detail"] < 0.001 for f in F], 0.4, 0.2)
    black = [s for s in black if s[0] > 0.5 and s[1] < P["duration"] - 0.5]
    for s in black: add("FAIL", "picture", f"black frames {s[0]:.1f}–{s[1]:.1f} s")
    dead = spans(ts, [f["detail"] < 0.2 * med and speaking(f["t"], iv) for f in F], 1.0, 0.2)
    for s in dead: add("FAIL", "picture", f"near-empty picture while the narrator speaks, {s[0]:.1f}–{s[1]:.1f} s (dead air)")
    frozen = spans(ts, [f["motion"] < 0.03 and speaking(f["t"], iv) for f in F], 4.0, 0.2)
    for s in frozen: add("WARN", "picture", f"picture frozen {s[0]:.1f}–{s[1]:.1f} s while the narrator speaks")
    flashes = [round(F[i]["t"], 2) for i in range(1, len(F)) if abs(F[i]["luma"] - F[i - 1]["luma"]) > 60]
    for t in flashes: add("WARN", "picture", f"sudden brightness jump at {t:.2f} s")
    R["picture"].update({"black": black, "dead_air": dead, "frozen": frozen, "flashes": flashes})

    # ---- screenshots for the visual review: a regular grid, plus the middle of every sentence
    times = set(round(t, 2) for t in np.arange(min(1.0, P["duration"] / 2), P["duration"] - 0.2, a.every))
    if stext:
        k = 0
        for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", stext.strip())):
            n = len(ASR.script_words(s))
            if n and k + n <= len(words): times.add(round((words[k]["t0"] + words[k + n - 1]["t1"]) / 2, 2))
            k += n
    times.add(round(P["duration"] - 0.5, 2))
    times = sorted(times)
    sheets = contact_sheets(v, times, words, out, aspect=P["width"] / P["height"])
    R["sheets"] = [str(s) for s in sheets]; R["issues"] = issues
    fails = [i for i in issues if i["severity"] == "FAIL"]
    R["auto_verdict"] = "FIX" if fails else "REVIEW"
    (out / "report.json").write_text(json.dumps(R, indent=1, default=str))

    md = [f"# Critic report: {v.name}", "",
          f"**Automatic verdict: {R['auto_verdict']}** ({len(fails)} fail, {len(issues) - len(fails)} warn). "
          "The visual review below still has to be done by looking at the sheets.", "",
          "## Format", f"{P['width']}×{P['height']} @ {P['fps']} fps, {P['vcodec']}/{P['pix_fmt']}, {P['duration']:.2f} s, "
          f"{P['bitrate_mbps']} Mb/s; audio {P['acodec']} {P['sample_rate']} Hz ×{P['channels']}; subtitle tracks {P['subtitle_tracks']}", "",
          "## Audio", f"- integrated {L['integrated_lufs']:.1f} LUFS (target {a.lufs}), LRA {L['lra_lu']:.1f} LU, true peak {L['true_peak_dbtp']:.1f} dBTP",
          f"- clipped samples: {clip}; mid-film near-silences: {mid or 'none'}"]
    if "voice_over_music_db" in R: md.append(f"- voice over music during speech: median {R['voice_over_music_db']['median']} dB, worst {R['voice_over_music_db']['min']} dB")
    md += ["", "## Narration vs script", f"- ASR ({a.asr}) heard {len(heard)} words" + (f"; WER {R['wer'] * 100:.1f}%" if "wer" in R else "")]
    for kind, s, h, t in R.get("differences", []): md.append(f"  - {kind} @ {t}s: script “{s}” / heard “{h}”")
    if low: md.append("- low-confidence words: " + ", ".join(f"“{w['w']}” @{w['t0']:.1f}s ({w['p']:.2f})" for w in low[:20]))
    if iv: md.append(f"- first word at {R['lead_in_s']} s, last word ends {R['tail_s']} s before the end")
    md += ["", "## Picture", f"- black: {black or 'none'}; dead air while speaking: {dead or 'none'}; frozen > 4 s while speaking: {frozen or 'none'}; flashes: {flashes or 'none'}",
           "", "## Issues found automatically"] + ([f"- **{i['severity']}** [{i['area']}] {i['msg']}" for i in issues] or ["- none"])
    md += ["", "## Contact sheets for the visual review (open every one)"] + [f"- {s}" for s in R["sheets"]]
    md += ["", "## Visual review (to be filled in by the reviewer)",
           "For each sheet: does the picture show what is being said at that moment · is every piece of text legible (≥ 30 px at 1080p), inside the frame and "
           "unobstructed · anything empty, cluttered, overlapping or cut off · are labels, numbers and equations correct against the facts · is colour used "
           "consistently · do burned captions cover anything · is the end card right."]
    (out / "report.md").write_text("\n".join(md) + "\n")
    print("\n".join(md[: md.index("## Contact sheets for the visual review (open every one)")]))
    print(f"\n{len(sheets)} contact sheets in {out}/ — review them next.")


if __name__ == "__main__":
    main()
