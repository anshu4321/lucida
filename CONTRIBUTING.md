# Contributing

Lucida gets better one film at a time. Most of what is in `CLAUDE.md` was learned the hard way, by a film that went
wrong. The most useful contributions are of the same kind.

- **A lesson from a film.** A Manim or lumen gotcha, an ElevenLabs quirk, or a QA check that would have caught a
  problem. Add it to the "Hard-won gotchas" in `CLAUDE.md`, in one or two sentences, with the symptom and the fix. If a
  tool can catch it, add the check to the tool too, as `tools/scan_white.py` does for NaN floods.
- **A kit helper** that more than one film would use goes in `template/kit.py`, with a docstring that says what it
  draws, and with its motion a pure function of time.
- **Budgets.** If your films consistently land outside a tier's budget, send the measured numbers (words, lines, acts,
  runtime) with a change to `tiers.json`.
- **An example film.** The complete source (script, timeline, storyboard, facts, acts, critic report) of a film you
  are proud of, from a paper whose licence allows it. Never commit the paper itself, media, or keys.

Before opening a pull request:
- run `scripts/setup.sh`
- render the template demo acts (`scripts/new_film.sh demo && cd films/demo && ./render.sh A -q && ./render.sh B -q`)
- check that `git status` shows no media, downloads or keys
