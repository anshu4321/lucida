#!/usr/bin/env python3
"""Writes music_plan.json from timeline.json + script.json["music"], so the score's sections turn on the narration's
lines (re-voice -> re-run). Then compose in the BACKGROUND:
    .venv/bin/python make_music_plan.py && python3 <skills>/film-music/scripts/compose.py music_plan.json
After composing, run this script again (it measures each cue's near-silent opening -> "head") and
`compose.py music_plan.json --layout-only`.

script.json["music"] (all optional):
  "global":   positive styles for the whole score (one musical identity)
  "negative": what must never appear
  "sections": {"A1": ["styles for the music under line A1", ...], ...}  -- give the key lines their own mood
  "peak":     line id where the story's payoff is spoken (the emotional high point)
Cues: consecutive acts are grouped into cues of <= ~150 s. Each cue is composed ~10 s past the next cue's first line
(TAIL) because ElevenLabs cues decay early, and the next cue enters ~3 s before its first line. The last section runs
8 s past the end so the end card is never silent. Always scan the result for drop-outs (see film-music)."""
import json, subprocess
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent
T = json.loads((ROOT / "timeline.json").read_text())
S = json.loads((ROOT / "script.json").read_text())
MU = S.get("music", {})
L = {l["id"]: l for l in T["lines"]}
S0 = lambda i: round(L[i]["speech"][0] - 0.3, 2)
D = T["duration"]

GLOBAL = MU.get("global", [
    "gentle, luminous ambient score for a long-form science explainer film",
    "soft felt piano and warm analog pads, glassy celesta and soft mallets, occasional soft sustained strings",
    "calm, curious and full of quiet wonder", "around 72 bpm",
    "sparse and spacious so a narrator can speak clearly over it", "instrumental, continuous, high production value"])
NEG = MU.get("negative", ["vocals", "lyrics", "singing", "spoken word", "choir", "drums", "heavy percussion",
                          "epic trailer hits", "distortion", "lo-fi hip hop beat", "dubstep", "aggressive",
                          "brass fanfare", "glitch", "harsh synth leads", "long silence", "breakdown"])
SEC = MU.get("sections", {})
PEAK = MU.get("peak")


def lead_quiet(cue_id, margin=9.0, cap=11.0):
    """Seconds before an already composed cue reaches working level: the first moment its 1-s loudness comes within
    `margin` dB of the cue's own median (ElevenLabs cues often open with a quiet intro of 5-10 s)."""
    f = ROOT / "audio" / "cues" / f"{cue_id}.mp3"
    if not f.exists(): return 0.0
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", "8000", "-f", "f32le", "-"],
                                     capture_output=True).stdout, np.float32)
    db = 20 * np.log10(np.sqrt(np.convolve(x ** 2, np.ones(8000) / 8000, "same")) + 1e-9)
    med = np.median(db[8000 * 15:max(8000 * 16, len(db) - 8000 * 20)])
    return float(min(cap, np.argmax(db > med - margin) / 8000))


# acts in order, then cues of <= ~150 s
acts = []
for l in T["lines"]:
    if not acts or acts[-1][0] != l["act"]: acts.append([l["act"], [l["id"]]])
    else: acts[-1][1].append(l["id"])
groups, cur = [], []
for a in acts:
    span = lambda ids: L[ids[-1]]["speech"][1] - L[ids[0]]["speech"][0]
    ids = [i for g in cur for i in g[1]] + a[1]
    if cur and span(ids) > 150: groups.append(cur); cur = [a]
    else: cur.append(a)
groups.append(cur)


def default_styles(lid, k, n_lines, gi, n_groups):
    if lid == PEAK: return ["the emotional high point: shimmering arpeggios bloom over soft strings", "graceful wonder, still gentle"]
    if gi == 0 and k == 0: return ["a simple, warm opening motif on felt piano over a soft pad, unhurried", "curious, inviting"]
    if gi == n_groups - 1 and k == n_lines - 1:
        return ["the opening motif returns, full and warm with soft strings, rising gently to a warm resolution",
                "resolving to a final chord that rings out and fades slowly"]
    moods = [["steady, clear piano arpeggios over a soft pad", "attentive, methodical"],
             ["two soft melodic lines that meet and move together", "clarity, gentle discovery"],
             ["light celesta figures over warm pads", "inquisitive, light"],
             ["sparse, thoughtful felt piano over a low pad", "considered, calm"]]
    return moods[(gi + k) % len(moods)]


cues = []
for gi, g in enumerate(groups):
    ids = [i for a in g for i in a[1]]
    nxt = groups[gi + 1][0][1][0] if gi + 1 < len(groups) else None
    t0 = 0.0 if gi == 0 else round(L[ids[0]]["speech"][0] - 3.0, 2)
    secs = []
    for k, lid in enumerate(ids):
        until = S0(ids[k + 1]) if k + 1 < len(ids) else (round(S0(nxt) + 22.0, 2) if nxt else round(D + 8.0, 2))
        if secs and until - (secs[-1]["until"]) < 6 and k + 1 < len(ids):      # merge very short lines into the next
            continue
        secs.append({"name": lid, "until": until, "styles": SEC.get(lid) or default_styles(lid, k, len(ids), gi, len(groups))})
    cid = f"m{gi + 1}_" + "_".join(a[0] for a in g)[:24]
    # every cue after the first starts in full flow (its quiet intro would leave a hole under the narration), and every
    # cue but the last keeps going past the hand-over (it is composed 22 s past the next cue's first line)
    if gi: secs[0]["styles"] = list(secs[0]["styles"]) + ["begins immediately in full flow at full presence, no intro, no fade in"]
    if nxt: secs[-1]["styles"] = list(secs[-1]["styles"]) + ["keeps playing at full presence to the very end, no ending, no fade out"]
    cue = {"id": cid, "t0": t0, "fade_in": 0.02 if gi == 0 else 4.0, "fade_out": 3.0 if not nxt else 5.0, "sections": secs}
    if nxt: cue["crossfade"] = 5.0                       # seconds this cue runs past the next cue's t0
    if gi: cue["head"] = round(max(0.0, lead_quiet(cid) - 0.3), 2)
    cues.append(cue)

plan = {"duration": D, "out": "audio", "level_lufs": -19, "global": GLOBAL, "negative": NEG, "cues": cues}
(ROOT / "music_plan.json").write_text(json.dumps(plan, indent=1))
for c in cues: print(c["id"], c["t0"], [(s["name"], s["until"]) for s in c["sections"]])
