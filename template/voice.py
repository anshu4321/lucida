#!/usr/bin/env python3
"""Narrate script.json with ElevenLabs (character timestamps), lay the lines on one timeline, and write timeline.json
(every word's time, which the Manim acts use for their cues) and voice/narration.wav.

    .venv/bin/python voice.py               # record missing lines, rebuild the timeline
    .venv/bin/python voice.py --redo L3     # re-record lines (comma-separated)
    .venv/bin/python voice.py --estimate    # NO API calls: estimate word times at script["wpm"] (draft storyboards, tests)

The key comes from $ELEVENLABS_API_KEY or the nearest .elevenlabs_key file up from this folder; it is never printed.
"""
import base64, json, os, re, subprocess, sys, time, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent
S = json.loads((ROOT / "script.json").read_text()); V = S["voice"]
DIR = ROOT / "voice" / V["name"]; DIR.mkdir(parents=True, exist_ok=True)
redo = set(sys.argv[sys.argv.index("--redo") + 1].split(",")) if "--redo" in sys.argv else set()
ESTIMATE = "--estimate" in sys.argv
LEAD, HOLD, TAIL = 1.2, 0.7, float(S.get("tail", 9.0))       # lead-in, gap between lines, end card after the last line
lines = S["segments"]
say = lambda l: (l.get("say") or l["text"]).replace("“", '"').replace("”", '"').replace("’", "'")


def key():
    if os.environ.get("ELEVENLABS_API_KEY"): return os.environ["ELEVENLABS_API_KEY"].strip()
    for d in [ROOT, *ROOT.parents]:
        if (d / ".elevenlabs_key").exists(): return (d / ".elevenlabs_key").read_text().strip()
    raise SystemExit("no ElevenLabs key: set ELEVENLABS_API_KEY or put a .elevenlabs_key (chmod 600) in the repo root")


def tts(line, prev, nxt):
    body = {"text": say(line), "model_id": V["model"], "voice_settings": V["settings"]}
    if prev: body["previous_text"] = say(prev)
    if nxt: body["next_text"] = say(nxt)
    for attempt in range(4):
        req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{V['id']}/with-timestamps?output_format=mp3_44100_128",
                                     data=json.dumps(body).encode(), method="POST", headers={"xi-api-key": key(), "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=300) as r: j = json.loads(r.read())
            (DIR / f"{line['id']}.mp3").write_bytes(base64.b64decode(j["audio_base64"]))
            (DIR / f"{line['id']}.align.json").write_text(json.dumps(j["alignment"]))
            return
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:200]
            print(f"  retry {line['id']}: HTTP {e.code} {msg}")
            if e.code in (401, 402) or "quota" in msg.lower(): raise SystemExit("ElevenLabs refused (auth or credits)")
        time.sleep(3 * (attempt + 1))
    raise SystemExit(f"failed {line['id']}")


def dur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout)


def estimated_alignment(text, wpm):
    """Fake character timings at a steady speaking rate (words get time in proportion to their length, plus commas)."""
    chars, starts, ends, t = [], [], [], 0.0
    sec_per_char = 60.0 / (wpm * 5.6)
    for c in text:
        d = sec_per_char * (6 if c in ",;:" else 9 if c in ".?!" else 1)
        chars.append(c); starts.append(t); ends.append(t + d); t += d
    return {"characters": chars, "character_start_times_seconds": starts, "character_end_times_seconds": ends}


if not ESTIMATE:
    for i, l in enumerate(lines):
        if l["id"] in redo or not (DIR / f"{l['id']}.mp3").exists():
            tts(l, lines[i - 1] if i else None, lines[i + 1] if i + 1 < len(lines) else None)
            print(f"narrated {l['id']}: {dur(DIR / (l['id'] + '.mp3')):.2f} s")

t, out = LEAD, []
for l in lines:
    al = estimated_alignment(say(l), S.get("wpm", 138)) if ESTIMATE else json.loads((DIR / f"{l['id']}.align.json").read_text())
    ch, cs, ce = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    f = 0
    while f < len(ch) - 1 and re.match(r"[\s\"'\[\]]", ch[f]): f += 1
    e = len(ch) - 1
    while e > 0 and ch[e].isspace(): e -= 1
    start = t - cs[f]
    words, cur = [], None
    for k, c in enumerate(ch):
        if c.isspace():
            if cur: words.append(cur); cur = None
            continue
        if not cur: cur = {"w": "", "t0": start + cs[k], "t1": start + ce[k]}
        cur["w"] += c; cur["t1"] = start + ce[k]
    if cur: words.append(cur)
    for w in words:
        w["key"] = re.sub(r"[^a-z0-9'-]", "", w["w"].lower()); w["t0"] = round(w["t0"], 3); w["t1"] = round(w["t1"], 3)
    s0, s1 = start + cs[f], start + ce[e]
    out.append({"id": l["id"], "act": l["act"], "start": round(start, 3), "speech": [round(s0, 3), round(s1, 3)], "text": l["text"], "words": words})
    t = s1 + HOLD + float(l.get("pause", 0))
D = round(out[-1]["speech"][1] + TAIL, 3)
(ROOT / "timeline.json").write_text(json.dumps({"duration": D, "voice": V["name"], "estimated": ESTIMATE, "lines": out}, indent=1))
for o in out: print(f"{o['id']}  {o['speech'][0]:6.2f} – {o['speech'][1]:6.2f}  ({o['speech'][1] - o['speech'][0]:.1f} s)")
print(f"duration {D:.2f} s" + ("  (ESTIMATED: no audio; re-run without --estimate to record)" if ESTIMATE else ""))
if ESTIMATE: sys.exit(0)

args = ["ffmpeg", "-y", "-v", "error"]
for o in out: args += ["-i", str(DIR / f"{o['id']}.mp3")]
fc = ";".join(f"[{i}:a]aresample=48000,afade=t=out:st={max(0, dur(DIR / (o['id'] + '.mp3')) - 0.08):.3f}:d=0.08,"
              f"adelay=delays={round(o['start'] * 48000)}S:all=1[a{i}]" for i, o in enumerate(out))
fc += ";" + "".join(f"[a{i}]" for i in range(len(out))) + f"amix=inputs={len(out)}:normalize=0,apad=whole_dur={D}[m]"
r = subprocess.run(args + ["-filter_complex", fc, "-map", "[m]", "-ac", "2", "-t", str(D), str(ROOT / "voice" / "narration.wav")], capture_output=True, text=True)
if r.returncode: raise SystemExit(r.stderr[-2000:])
print("wrote voice/narration.wav, timeline.json")
