#!/usr/bin/env python3
"""Check the paper-reader's reading and the script against the film's tier (5, 10 or 15 minutes).

    python3 tools/tiers.py reading.json            validate reading.json, recompute the tier from its ladder, print the budget
    python3 tools/tiers.py reading.json --apply    ... and write the tier into script.json ("tier")
    python3 tools/tiers.py script.json             how the narration compares with its tier's budget (words, lines, acts)

The budgets live in tiers.json at the repo root (the single source). The rule: a film needs about
`seconds_per_rung` of screen time for every rung of the concept ladder (one idea a viewer must hold before the result
lands), plus `overhead_seconds` for the opening, the team, the close and the end card. The tier is the shortest one
whose ladder capacity (rungs_max) holds the ladder. The reader may choose one tier longer when the maths is unusually
deep (math_depth 3), with a reason; anything else is flagged. Exit code 1 on any error, so agents can loop until clean.
"""
import json, re, sys
from pathlib import Path

KINDS = {"prerequisite", "core", "result", "caveat"}


def find_tiers(start):
    for d in [start, *start.parents]:
        if (d / "tiers.json").exists(): return json.loads((d / "tiers.json").read_text())
    sys.exit("tiers.json not found above this folder (it lives at the repo root)")


def rule_tier(n, T):
    for k in sorted(T["tiers"], key=int):
        if n <= T["tiers"][k]["rungs_max"]: return int(k)
    return max(map(int, T["tiers"]))


def check_reading(path, T, apply=False):
    R = json.loads(path.read_text())
    err, warn = [], []
    for k in ("paper", "claim", "question", "audience_start", "ladder", "aha", "signature_visuals", "must_not_say",
              "complexity", "tier", "tier_reason", "acts", "left_out"):
        if k not in R: err.append(f"missing key: {k}")
    lad = R.get("ladder", [])
    ids = [r.get("id") for r in lad]
    if len(set(ids)) != len(ids): err.append("ladder ids are not unique")
    for r in lad:
        for k in ("id", "kind", "concept", "why_needed", "picture", "source"):
            if not r.get(k): err.append(f"ladder {r.get('id', '?')}: missing {k}")
        if r.get("kind") not in KINDS: err.append(f"ladder {r.get('id', '?')}: kind must be one of {sorted(KINDS)}")
    if lad and not any(r.get("kind") == "result" for r in lad): err.append("the ladder has no 'result' rung: where does it lead?")
    covered = {x for a in R.get("acts", []) for x in a.get("rungs", [])}
    missing = [i for i in ids if i not in covered]
    if missing: err.append(f"rungs not placed in any act: {', '.join(missing)}")
    unknown = sorted(covered - set(ids))
    if unknown: err.append(f"acts name rungs that are not on the ladder: {', '.join(unknown)}")
    n = len(lad)
    rt = rule_tier(n, T)
    tier = R.get("tier")
    if str(tier) not in T["tiers"]: err.append(f"tier must be one of {sorted(map(int, T['tiers']))}, not {tier!r}")
    else:
        tier = int(tier)
        depth = (R.get("complexity") or {}).get("math_depth", 0)
        if tier < rt: err.append(f"tier {tier} cannot hold {n} rungs (max {T['tiers'][str(tier)]['rungs_max']}): choose {rt}, or cut rungs into left_out")
        nxt = next((int(k) for k in sorted(T["tiers"], key=int) if int(k) > rt), None)
        longer_ok = tier == rt or (tier == nxt and depth >= 3)
        if tier > rt and not longer_ok:
            warn.append(f"tier {tier} is longer than the ladder needs ({n} rungs -> {rt}); keep it only if tier_reason says why")
        if n > T["tiers"][max(T["tiers"], key=int)]["rungs_max"]:
            err.append(f"{n} rungs is more than the longest film holds: move the least load-bearing rungs to left_out")
        B = T["tiers"][str(tier)]
        na = len(R.get("acts", []))
        if not (B["acts"][0] <= na <= B["acts"][1] + 1): warn.append(f"{na} acts planned; a {tier}-minute film usually has {B['acts'][0]}-{B['acts'][1]}")
    for e in err: print("ERROR", e)
    for w in warn: print("WARN ", w)
    est = T["overhead_seconds"] + n * T["seconds_per_rung"]
    counts = ", ".join(f"{k} {sum(1 for r in lad if r.get('kind') == k)}" for k in sorted(KINDS))
    print(f"ladder: {n} rungs ({counts}) "
          f"-> about {est // 60}:{est % 60:02d} of film -> rule tier {rt}; reader chose {tier}")
    if str(tier) in T["tiers"]:
        B = T["tiers"][str(tier)]
        print(f"budget for the {B['label']} film: {B['words'][0]}-{B['words'][1]} words, {B['lines'][0]}-{B['lines'][1]} lines, "
              f"{B['acts'][0]}-{B['acts'][1]} acts, {B['music_cues'][0]}-{B['music_cues'][1]} music cues, ~{B['tts_characters']:,} TTS characters; "
              f"QA: {B['comprehension_gate_rounds_min']}+ gate rounds, {B['referee_passes_min']}+ referee passes, {B['sync_reviewers']} sync reviewer(s)")
        if apply and not err:
            sp = path.parent / "script.json"
            if sp.exists():
                S = json.loads(sp.read_text()); S["tier"] = tier
                sp.write_text(json.dumps(S, indent=1, ensure_ascii=False)); print(f"script.json: tier = {tier}")
    return 1 if err else 0


def check_script(path, T):
    S = json.loads(path.read_text())
    tier = str(S.get("tier", 5)); B = T["tiers"][tier]
    segs = S["segments"]
    words = sum(len(re.findall(r"[\w'’.-]+", s["text"])) for s in segs)
    acts = list(dict.fromkeys(s["act"] for s in segs))
    out = []
    for name, v, (lo, hi) in (("words", words, B["words"]), ("lines", len(segs), B["lines"]), ("acts", len(acts), B["acts"])):
        flag = "ok" if lo <= v <= hi else ("SHORT" if v < lo else "LONG")
        out.append(f"{name} {v} ({lo}-{hi}) {flag}")
    print(f"{B['label']} tier: " + " · ".join(out))
    print(f"lint target: python3 <skills>/film-script/scripts/lint_script.py script.json --wpm 138 --target {B['runtime_s'][0]}")
    return 0


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    p = Path(sys.argv[1]).resolve()
    T = find_tiers(p.parent)
    data = json.loads(p.read_text())
    sys.exit(check_script(p, T) if "segments" in data else check_reading(p, T, "--apply" in sys.argv))


if __name__ == "__main__":
    main()
