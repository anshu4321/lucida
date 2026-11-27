#!/usr/bin/env python3
"""Print every spoken word with its global start time, for cueing:  python3 words.py [LINE_ID ...]"""
import json, sys
from pathlib import Path
T = json.loads((Path(__file__).resolve().parent / "timeline.json").read_text())
want = set(sys.argv[1:])
for l in T["lines"]:
    if want and l["id"] not in want: continue
    print(f"{l['id']} [{l['speech'][0]:.2f}–{l['speech'][1]:.2f}]  " + "  ".join(f"{w['key']}@{w['t0']:.2f}" for w in l["words"]))
