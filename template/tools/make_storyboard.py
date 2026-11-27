#!/usr/bin/env python3
"""Generate STORYBOARD.md (with the exact global time of every cue word) from STORYBOARD.src.md and timeline.json.

    .venv/bin/python tools/make_storyboard.py

Write the directions once, without times, in STORYBOARD.src.md:

    # STORYBOARD — "Title"            <- everything before the first "## Act" heading is copied as the head
    ...colour table, rules, the look...

    ## Act A                          <- notes for the whole act: the camera, the signature shot, what it must achieve
    One 3D plate for the whole act...

    ### A1                            <- one section per narration line (ids from script.json)
    A flash on a dark floor at «flashes»; its ring spreads into a BLUE cone by «spreading»; ...

«word» marks a spoken cue word in that line; it is printed with its exact start time (first occurrence; «word#2» is the
second occurrence). Re-run after every re-voice: the times follow the new timeline. Missing lines and cue words that
are not in the line are reported, so builders never get a cue that cannot happen.
"""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import kit  # noqa: E402  (ACTS, ACT_INFO, LINES, SCRIPT, DURATION)

src = (ROOT / "STORYBOARD.src.md").read_text()
head, sep, body = src.partition("\n## Act ")
body = "## Act " + body if sep else ""
acts, lines = {}, {}
for block in re.split(r"(?m)^(?=#{2,3} )", body):
    m = re.match(r"## Act ([A-Z])\b[^\n]*\n(.*)", block, re.S)
    if m: acts[m.group(1)] = m.group(2).strip(); continue
    m = re.match(r"### ([A-Z]\d+)\b[^\n]*\n(.*)", block, re.S)
    if m: lines[m.group(1)] = m.group(2).strip()


def cue_times(lid, text):
    out = []
    for m in re.finditer(r"«([^»#]+)(?:#(\d+))?»", text):
        key = re.sub(r"[^a-z0-9'-]", "", m.group(1).lower().replace("’", "'"))
        n = int(m.group(2)) - 1 if m.group(2) else 0
        ws = [w for w in kit.LINES[lid]["words"] if w["key"] == key]
        out.append(f"{m.group(1)}@{ws[n]['t0']:.2f}" if len(ws) > n else f"{m.group(1)}@?? (not in {lid})")
    return out


script = {s["id"]: s for s in kit.SCRIPT["segments"]}
est = " (ESTIMATED timeline: re-run after voicing)" if kit.TL.get("estimated") else ""
out = [head.rstrip(), "",
       f"## Timing\nTotal {kit.DURATION:.2f} s{est}. Act windows (global seconds): "
       + " · ".join(f"**{k}** {a:.2f}–{b:.2f} ({kit.ACT_INFO[k]['name']})" for k, (a, b) in kit.ACTS.items()), ""]
problems = []
for letter, (t0, t1) in kit.ACTS.items():
    info = kit.ACT_INFO[letter]
    if letter not in acts: problems.append(f"no '## Act {letter}' notes")
    out += [f"## Act {letter} — {info['name']} ({t0:.2f} – {t1:.2f} s, {t1 - t0:.1f} s)", "", acts.get(letter, "_(no notes)_"), "",
            "| line (speech window) | narration | picture and cues (global s) |", "|---|---|---|"]
    for lid in info["lines"]:
        l = kit.LINES[lid]
        d = lines.get(lid)
        if d is None: problems.append(f"{lid}: no direction"); d = "_(no direction)_"
        cues = cue_times(lid, d)
        problems += [f"{lid}: cue {c}" for c in cues if "@??" in c]
        out.append(f"| **{lid}** {l['speech'][0]:.2f}–{l['speech'][1]:.2f} | {script[lid]['text']} | {' '.join(d.split())}"
                   + (f"<br>**cues:** {', '.join(cues)}" if cues else "") + " |")
    out.append("")
(ROOT / "STORYBOARD.md").write_text("\n".join(out))
print(f"STORYBOARD.md written: {len(lines)} lines directed;", ("problems: " + "; ".join(problems)) if problems else "no problems")
sys.exit(1 if problems else 0)
