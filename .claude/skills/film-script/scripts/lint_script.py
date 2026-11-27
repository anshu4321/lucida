#!/usr/bin/env python3
"""Lint narration for Claudisms: punchy fragments, spoken number dumps, stock phrases, drumroll punctuation, and sloppy
repetition (the same word twice in a sentence, the same phrase in neighbouring sentences, one word in three sentences running).

    python3 lint_script.py script.json [--wpm 138] [--target 60]
    python3 lint_script.py narration.md

script.json: {"segments": [{"id", "text", "pause"?}, ...], "wpm"?: 138}. Text files are linted as one block.
Exit status is 1 when anything FAILs, so the lint can gate a pipeline.
"""
import json, re, sys, argparse
from pathlib import Path

BANNED = [
    "here's the thing", "here is the thing", "let that sink in", "enter:", "the result?", "the answer?", "game-changer",
    "game changer", "delve", "tapestry", "testament to", "quietly", "truly remarkable", "in a world where", "buckle up",
    "spoiler", "plot twist", "mind-blowing", "mind blowing", "it turns out", "the secret?", "simple.", "elegant.",
    "and that changes everything", "changes everything", "unlock", "unleash", "harness the power", "revolutionary",
    "at the end of the day", "the magic", "magic happens", "journey", "landscape", "seamless", "cutting-edge",
    "cutting edge", "state-of-the-art", "not just", "not only", "more than just", "welcome to", "imagine a world",
]
UNITS = r"(?:ghz|mhz|khz|hz|hertz|gigahertz|megahertz|kilohertz|nt|mt|µt|ut|tesla|nanotesla|millitesla|microtesla|gauss|" \
        r"kelvin|nm|nanometres?|nanometers?|mw|milliwatts?|watts?|percent|%|db|volts?|mv|ppm|seconds?|ms|milliseconds?)"
BIG = r"(?:hundred|thousand|million|billion|trillion|dozens?)"
WORDNUM = r"(?:eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|" \
          r"sixty|seventy|eighty|ninety)"


STOP = set("""the a an and or but so of to in on at by for with from into onto as is are was were be been being it its this that these
those there their they them we our us ours you your he she his her which who whom what when where while than then also only just very
more most much many such each every both either any all some no not can could may might will would shall should do does did have has
had here how why about over under between within without across through upon beneath inside outside same other one two three four
five six seven eight nine ten""".split())


def stem(w):
    w = re.sub(r"[^a-z'-]", "", w.lower()).replace("'s", "")
    if len(w) > 4 and w.endswith("ies"): return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"): return w[:-1]
    return w


def content(s):
    return [stem(w) for w in re.findall(r"[A-Za-z][A-Za-z'\-]*", s) if len(w) >= 4 and w.lower() not in STOP]


def repetition(sents, allow):
    """→ {sentence index: [messages]}. Words in `allow` (the film's subject, e.g. "field") are exempt from the 3-in-a-row rule."""
    from collections import Counter
    out = {}
    cw = [content(s) for s in sents]
    grams = [set(zip(c, c[1:])) for c in cw]
    for i, c in enumerate(cw):
        for w, n in Counter(c).items():
            if n > 1: out.setdefault(i, []).append(("WARN", f'"{w}" {n}× in one sentence: vary the word or restructure'))
        if i:
            for g in grams[i] & grams[i - 1]:
                out.setdefault(i, []).append(("WARN", f'repeats the phrase "{" ".join(g)}" from the previous sentence'))
        if i >= 2:
            for w in set(c) & set(cw[i - 1]) & set(cw[i - 2]):
                if w not in allow: out.setdefault(i, []).append(("WARN", f'"{w}" in three sentences running'))
    return out


def sentences(text):
    t = re.sub(r"\s+", " ", text.strip())
    t = re.sub(r"(\d)\.(\d)", r"\1<DOT>\2", t)                       # decimals
    t = re.sub(r"\b(e\.g|i\.e|etc|vs|Dr|Mr|Ms|Prof|approx)\.", lambda m: m.group(1) + "<DOT>", t)
    parts = re.split(r"(?<=[.!?])[\"”’)]?\s+(?=[A-Z0-9“\"(])", t)
    return [p.replace("<DOT>", ".").strip() for p in parts if p.strip()]


def words(s):
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9'’\-\.]*", s)


def figures(s):
    low = s.lower()
    hits = re.findall(r"(?<![a-z])\d[\d,\.]*\s*%?(?![a-z])|\b" + BIG + r"\b|\b" + WORDNUM + r"\b", low)   # digits inside names (3Blue1Brown) don't count
    units = re.findall(r"(?<![a-z])" + UNITS + r"(?![a-z])", low)
    return len(hits) + (len(units) if not hits else 0), hits + units


def lint(segs, wpm, target, allow=()):
    out, fails, warns = [], 0, 0
    allsents = [s for seg in segs for s in sentences(seg["text"])]
    reps = repetition(allsents, {stem(a) for a in allow}); si = -1
    total_words, total_pause, total_figs, qs = 0, 0.0, 0, 0
    lens, prev_short = [], False
    for seg in segs:
        total_pause += float(seg.get("pause", 0) or 0)
        for s in sentences(seg["text"]):
            w = words(s); n = len(w); lens.append(n); total_words += n; si += 1
            issues = list(reps.get(si, []))
            if n < 8: issues.append(("FAIL", f"punchy sentence ({n} words)"))
            elif n < 12: issues.append(("WARN", f"short sentence ({n} words)"))
            if n < 12 and prev_short: issues.append(("FAIL", "staccato run: two short sentences in a row"))
            prev_short = n < 12
            if n > 42: issues.append(("WARN", f"very long sentence ({n} words): hard to follow aloud"))
            k, which = figures(s); total_figs += k
            if k >= 2: issues.append(("FAIL", f"{k} spoken figures in one sentence {which}: move them on screen"))
            elif k == 1: issues.append(("WARN", f"spoken figure {which}"))
            low = s.lower()
            for b in BANNED:
                if b in low: issues.append(("FAIL" if b not in ("journey", "landscape", "it turns out") else "WARN", f'stock phrase "{b}"'))
            if re.search(r"\b(it'?s|this is|that'?s|is)\s+not\s+(just|only|merely|simply)\b", low) or re.search(r"\bnot\s+\w+(\s\w+){0,4}\s*[,;—–-]\s*but\b", low):
                issues.append(("FAIL", '"not X, but Y" construction'))
            if "—" in s or " – " in s or " - " in s: issues.append(("WARN", "dash used as a dramatic break"))
            m = re.search(r":\s*([^:]*)$", s)
            if m and len(words(m.group(1))) <= 4: issues.append(("FAIL", "drumroll colon (short payoff after a colon)"))
            if s.endswith("?"):
                qs += 1
                if n < 10: issues.append(("FAIL", "short rhetorical question"))
            if re.search(r"\b(\w+(?: \w+)?), (\w+(?: \w+)?),? and (\w+(?: \w+)?)[.!]?$", s) and n < 20:
                issues.append(("WARN", "rule-of-three ending"))
            if s.endswith("!"): issues.append(("WARN", "exclamation: professors rarely need one"))
            for sev, _ in issues:
                fails += sev == "FAIL"; warns += sev == "WARN"
            out.append((seg.get("id", "-"), n, s, issues))
    speech = total_words / wpm * 60
    return out, dict(words=total_words, speech_s=speech, pauses_s=total_pause, figures=total_figs,
                     figures_per_min=total_figs / max(speech / 60, 1e-9), questions=qs,
                     mean_len=sum(lens) / max(len(lens), 1), sentences=len(lens), fails=fails, warns=warns, target=target)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path"); ap.add_argument("--wpm", type=float); ap.add_argument("--target", type=float, help="target runtime of the narration, s")
    ap.add_argument("--allow", default="", help="comma-separated subject words exempt from the three-in-a-row repetition rule")
    a = ap.parse_args()
    p = Path(a.path)
    if p.suffix == ".json":
        j = json.loads(p.read_text()); segs = j["segments"]; wpm = a.wpm or j.get("wpm", 138)
        a.allow = a.allow or ",".join(j.get("lint_allow", []))
    else:
        segs = [{"id": "text", "text": p.read_text()}]; wpm = a.wpm or 138
    rows, S = lint(segs, wpm, a.target, [x.strip() for x in a.allow.split(",") if x.strip()])
    for sid, n, s, issues in rows:
        flag = "FAIL" if any(i[0] == "FAIL" for i in issues) else "WARN" if issues else " ok "
        print(f"[{flag}] {sid:>5} {n:>3}w  {s}")
        for sev, msg in issues: print(f"             {sev}: {msg}")
    print("\n--- summary")
    print(f"sentences {S['sentences']}, words {S['words']}, mean sentence length {S['mean_len']:.1f} words "
          f"(professor range ≈ 15–32)")
    print(f"estimated speech {S['speech_s']:.1f} s at {wpm:g} wpm, plus {S['pauses_s']:.1f} s of written pauses")
    if S["target"]:
        d = S["speech_s"] + S["pauses_s"] - S["target"]
        print(f"target {S['target']:.0f} s → {'over' if d > 0 else 'under'} by {abs(d):.1f} s ({abs(d) * wpm / 60:.0f} words)")
    print(f"spoken figures {S['figures']} ({S['figures_per_min']:.1f}/min; aim ≤ 2/min), questions {S['questions']}")
    if S["mean_len"] < 15: print("WARN: mean sentence length is short, which reads as punchy rather than professorial"); S["warns"] += 1
    if S["figures_per_min"] > 4: print("FAIL: too many spoken figures; put them on screen"); S["fails"] += 1
    if S["questions"] > 1: print("WARN: more than one question; a lecturer asks one and then answers it"); S["warns"] += 1
    print(f"{S['fails']} FAIL, {S['warns']} WARN")
    sys.exit(1 if S["fails"] else 0)


if __name__ == "__main__":
    main()
