---
description: Turn a scientific paper into a finished explainer film (5, 10 or 15 minutes, chosen from its complexity)
argument-hint: <arXiv link | DOI | journal page | local PDF | films/<slug>> [notes, e.g. "10 minutes", "for the authors"]
---
Make a finished explainer film of: $ARGUMENTS

Use the `paper-film` skill and follow its runbook from intake to delivery, with CLAUDE.md as the quality bar.
- **Create the film** with `scripts/new_film.sh <slug> <link>`, choosing a short slug from the paper's subject.
  If the argument is an existing film folder (for example one made by `./lucida new`), don't create anything: read
  its `BRIEF.md`, run `./lucida status <slug>`, and continue from the first stage that is not done.
- **Choose the length.** The `paper-reader` agent reads the whole paper and chooses 5, 10 or 15 minutes, unless my
  notes give a length.
- **Report as you go:** say in one line what you are doing at each stage, and tell me the tier and why as soon as it is
  chosen.
- **Show finished work only,** not test images.

Deliver:
- the captioned film
- the clean master with subtitles
- the critic verdict
- what is real data and what is illustration
- the accuracy corrections
- the paper's soft spots
