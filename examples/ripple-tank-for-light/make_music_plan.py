#!/usr/bin/env python3
"""Writes music_plan.json from timeline.json, so the score's sections turn on the narration's lines (re-voice → re-run).
Three cues (A–B, C–D, E–F); each is composed ~10 s past the next cue's first line (TAIL) so it never decays to silence
early, and the next cue enters ~3 s before its first line under the previous cue's tail. After composing, re-run this
script (it measures each cue's near-silent opening → "head") and then compose.py --layout-only."""
import json, subprocess
from pathlib import Path
import numpy as np
T = json.loads(Path(__file__).with_name("timeline.json").read_text())
L = {l["id"]: l for l in T["lines"]}
S0 = lambda i: round(L[i]["speech"][0] - 0.3, 2)


def lead_quiet(cue_id, thresh=-32.0):
    """Seconds before an already composed cue becomes audible (ElevenLabs cues sometimes open near-silent)."""
    f = Path(__file__).with_name("audio") / "cues" / f"{cue_id}.mp3"
    if not f.exists(): return 0.0
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", "8000", "-f", "f32le", "-"],
                                     capture_output=True).stdout, np.float32)
    db = 20 * np.log10(np.sqrt(np.convolve(x ** 2, np.ones(800) / 800, "same")) + 1e-9)
    return float(np.argmax(db > thresh) / 8000)


ENTER = lambda i: round(L[i]["speech"][0] - 3.0, 2)
HEAD = lambda cue: round(max(0.0, lead_quiet(cue) - 0.4), 2)
TAIL = lambda i: round(S0(i) + 10.0, 2)
D = T["duration"]
plan = {
  "duration": D, "out": "audio", "level_lufs": -19,
  "global": ["gentle, luminous ambient score for an explainer film about light waves, ripples and the microscope",
             "soft felt piano and warm analog pads, glassy celesta and soft mallets playing gently rippling arpeggios, occasional soft sustained strings",
             "calm, curious and full of quiet wonder", "in D major, around 72 bpm",
             "sparse and spacious so a narrator can speak clearly over it", "instrumental, continuous, high production value"],
  "negative": ["vocals", "lyrics", "singing", "spoken word", "choir", "drums", "heavy percussion", "epic trailer hits",
               "distortion", "lo-fi hip hop beat", "dubstep", "aggressive", "brass fanfare", "glitch", "harsh synth leads",
               "long silence", "breakdown"],
  "cues": [
    {"id": "m1_waves", "t0": 0.0, "fade_in": 0.02, "fade_out": 2.0, "sections": [
      {"name": "ripple tank", "until": S0("A2"), "styles": ["a gently rolling arpeggio on glassy mallets and felt piano, like ripples spreading across water", "warm, curious, unhurried"]},
      {"name": "too fast to see", "until": S0("A3"), "styles": ["a soft, fast shimmering tremolo of high celesta notes over the warm pad, a sense of something far too quick to follow", "bright, delicate"]},
      {"name": "the average", "until": S0("A4"), "styles": ["the shimmer dissolves into one soft sustained chord, still and blurred", "a little wistful"]},
      {"name": "calculated", "until": S0("A5"), "styles": ["sparse thoughtful felt piano notes over a low pad", "contemplative"]},
      {"name": "title", "until": S0("B1"), "styles": ["the rippling arpeggio returns and blooms with soft strings, warm and open, then settles into a calm pad", "a title card, quietly hopeful"]},
      {"name": "interference", "until": S0("B4"), "styles": ["two interlocking soft piano lines that meet and part, clear and gently playful", "inquisitive, clear"]},
      {"name": "the instrument", "until": S0("B6"), "styles": ["a steady, precise pulse of light arpeggios with soft mallets, like an instrument being assembled piece by piece", "methodical, focused"]},
      {"name": "locked together", "until": TAIL("C1"), "styles": ["calm, steady warm chords that settle and resolve", "reassuring"]}]},
    {"id": "m2_flake", "t0": ENTER("C1"), "fade_in": 0.9, "fade_out": 1.6, "sections": [
      {"name": "dark shape", "until": S0("C2"), "styles": ["a low, mysterious warm pad with a single sustained piano note", "hushed anticipation"]},
      {"name": "the field moves", "until": S0("C3"), "styles": ["shimmering arpeggios bloom over soft strings, the wave finally seen", "the emotional high point, graceful wonder, still gentle"]},
      {"name": "phase", "until": S0("D1"), "styles": ["crisp, clear celesta outlines over the pad, precise and bright", "clarity"]},
      {"name": "ripples", "until": S0("D2"), "styles": ["soft rippling piano figures spreading outward, light and airy", "delicate"]},
      {"name": "standing waves", "until": S0("D3"), "styles": ["a calm repeating symmetric figure that stays in place, gently rocking", "still, balanced"]},
      {"name": "late arrival", "until": TAIL("E1"), "styles": ["patient notes entering one after another, a slow gentle build that arrives late", "anticipation"]}]},
    {"id": "m3_surprise", "t0": ENTER("E1"), "fade_in": 0.9, "fade_out": 3.0, "sections": [
      {"name": "the surprise", "until": S0("E2"), "styles": ["an unexpected soft harmonic shift to a suspended chord, glassy and intriguing, never ominous", "puzzled curiosity"]},
      {"name": "ruling out", "until": S0("E3"), "styles": ["careful, thoughtful sparse piano over a low pad", "considered"]},
      {"name": "open question", "until": S0("F1"), "styles": ["open, unresolved celesta phrases over soft strings, inquisitive", "an honest open question"]},
      {"name": "field lines", "until": S0("F2"), "styles": ["flowing legato lines on strings and piano, gently moving", "warm, flowing"]},
      {"name": "a ripple tank of light", "until": round(D + 8.0, 2), "styles": ["the opening rippling arpeggio returns, full and warm with soft strings, rising gently to a warm resolution",
                                                                              "resolving to a final chord that rings out and fades slowly"]}]},
  ]}
for c in plan["cues"][1:]: c["head"] = HEAD(c["id"])
Path(__file__).with_name("music_plan.json").write_text(json.dumps(plan, indent=1))
for c in plan["cues"]: print(c["id"], c["t0"], [(s["name"], s["until"]) for s in c["sections"]])
