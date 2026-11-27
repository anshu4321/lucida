#!/usr/bin/env python3
"""Writes music_plan.json from timeline.json, so the score's sections turn on the narration's lines (re-voice → re-run)."""
import json
from pathlib import Path
T = json.loads(Path(__file__).with_name("timeline.json").read_text())
L = {l["id"]: l for l in T["lines"]}
S0 = lambda i: round(L[i]["speech"][0] - 0.3, 2)
def lead_quiet(cue_id):
    """Seconds of near-silence at the start of an already composed cue (ElevenLabs cues sometimes open silently)."""
    import subprocess, numpy as np
    f = Path(__file__).with_name("audio") / "cues" / f"{cue_id}.mp3"
    if not f.exists(): return 0.0
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", "8000", "-f", "f32le", "-"],
                                     capture_output=True).stdout, np.float32)
    db = 20 * np.log10(np.sqrt(np.convolve(x ** 2, np.ones(800) / 800, "same")) + 1e-9)
    return float(np.argmax(db > -45) / 8000)
# a cue enters ~3 s before its act's first line (plus any silence it opens with), under the previous cue's decaying tail
ENTER = lambda i, cue: round(L[i]["speech"][0] - 3.0 - lead_quiet(cue), 2)
E1 = lambda i: round(L[i]["speech"][1], 2)
D = T["duration"]
plan = {
  "duration": D, "out": "audio", "level_lufs": -19,
  "global": ["gentle, contemplative ambient score for a long-form mathematical explainer film about waves and neural networks",
             "soft felt piano with warm analog pads, light glassy celesta and occasional soft sustained strings",
             "calm, curious and patient, full of quiet wonder", "in F major, around 70 bpm",
             "sparse and spacious so a narrator can speak clearly over it", "instrumental, high production value"],
  "negative": ["vocals", "lyrics", "singing", "spoken word", "choir", "drums", "heavy percussion", "epic trailer hits",
               "distortion", "lo-fi hip hop beat", "dubstep", "aggressive", "brass fanfare"],
  "cues": [
    {"id": "m1_open", "t0": 0.0, "fade_in": 0.02, "fade_out": 2.0, "sections": [
      {"name": "ripples", "until": S0("O2"), "styles": ["very soft shimmering celesta figures over a low warm pad", "like watching ripples spread across still water"]},
      {"name": "the paper", "until": E1("O3"), "styles": ["a gentle felt piano motif enters, a simple rising four-note idea", "curious"]},
      {"name": "title", "until": S0("O4"), "styles": ["the motif blooms with soft strings for a moment, warm and open", "a title card"]},
      {"name": "invitation", "until": S0("W1"), "styles": ["settles back to a quiet pad and single piano notes", "inviting, thoughtful"]}]},
    {"id": "m2_waves", "t0": round(ENTER("W1", "m2_waves") - 2.0, 2), "fade_in": 0.9, "fade_out": 1.6, "sections": [
      {"name": "oscillation", "until": S0("W5"), "styles": ["a slow gently pulsing celesta arpeggio, steady like a turning wheel", "light and clear"]},
      {"name": "the equation", "until": S0("W10"), "styles": ["warm pads with patient felt piano chords", "thoughtful, like working at a blackboard"]},
      {"name": "the edge", "until": S0("P1"), "styles": ["airy and open, a soft high sustained tone fading outward", "spacious"]}]},
    {"id": "m3_pinn", "t0": ENTER("P1", "m3_pinn"), "fade_in": 0.9, "fade_out": 1.6, "sections": [
      {"name": "the network", "until": S0("P6"), "styles": ["soft repeating piano pattern, methodical and gently mechanical", "curious"]},
      {"name": "spectral bias", "until": S0("P9"), "styles": ["the pattern slows and thins, a little uncertain", "gentle unresolved harmony"]},
      {"name": "failure", "until": S0("E1"), "styles": ["low soft pad with a quiet unresolved suspension", "a sense of a problem, still calm, never dramatic"]}]},
    {"id": "m4_kernel", "t0": ENTER("E1", "m4_kernel"), "fade_in": 0.9, "fade_out": 1.6, "sections": [
      {"name": "insight", "until": S0("E5"), "styles": ["warmer, a clear felt piano melody returns, the harmony resolves", "a sense of understanding"]},
      {"name": "success", "until": S0("B1"), "styles": ["gentle forward motion, soft celesta sparkles", "quietly satisfying"]},
      {"name": "bottleneck", "until": S0("K1"), "styles": ["the texture thickens slowly with layered soft repeating notes", "a growing weight, patient tension, still soft"]}]},
    {"id": "m5_evolve", "t0": ENTER("K1", "m5_evolve"), "fade_in": 0.9, "fade_out": 1.6, "sections": [
      {"name": "the idea", "until": S0("K5"), "styles": ["the opening four-note piano motif returns, clear and hopeful", "light and transparent"]},
      {"name": "symmetry and reuse", "until": S0("K11"), "styles": ["the motif repeats in gentle canon, each repetition one step higher", "building calmly"]},
      {"name": "the cascade", "until": S0("C1"), "styles": ["warm soft strings join the piano and celesta", "the emotional high point of the film, expansive yet gentle"]}]},
    {"id": "m6_results", "t0": ENTER("C1", "m6_results"), "fade_in": 0.9, "fade_out": 1.6, "sections": [
      {"name": "counting", "until": S0("R1"), "styles": ["steady, clear piano arpeggios, orderly and confident", "light"]},
      {"name": "results", "until": S0("R7"), "styles": ["warm pads with a calm, assured piano melody", "measured satisfaction"]},
      {"name": "subtlety", "until": S0("X1"), "styles": ["thinner and more reflective, a single celesta line", "thoughtful"]}]},
    {"id": "m7_close", "t0": ENTER("X1", "m7_close"), "fade_in": 0.9, "fade_out": 3.0, "sections": [
      {"name": "honest limits", "until": S0("Z1"), "styles": ["quiet reflective pads with sparse felt piano", "candid and calm"]},
      {"name": "return", "until": round(D + 0.6, 2), "styles": ["the opening shimmering celesta ripples and the four-note motif return together",
                                                          "resolving softly to a warm final chord that rings out and fades"]}]},
  ]}
Path(__file__).with_name("music_plan.json").write_text(json.dumps(plan, indent=1))
for c in plan["cues"]: print(c["id"], c["t0"], [(s["name"], s["until"]) for s in c["sections"]])
