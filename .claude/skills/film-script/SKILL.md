---
name: film-script
description: Plan and write the narration for an explainer film. It covers the fact sheet, the word budget, the story spine, a storyboard for every line, narration in a university professor's voice, and a lint pass for Claudisms. Use it whenever you write, plan, revise, shorten or tighten a voice-over, a beat sheet or a storyboard for any video in this workspace: a one-minute explainer, an X cut, a trailer or a long documentary. It applies even when the user only says "make a film about X", "write the script" or "cut it to a minute".
---

# Film script: planning and narration

The narration is the spine of these films. They are published on YouTube and X and are often shown to the paper's authors, so one rule comes before all others: **narrate like a university professor**. That means no "Claudisms", such as short punchy sentences, fragments used for drama, or narration full of figures. A good script sounds like a patient lecturer explaining something they love to a bright student. It never sounds like an advert or a LinkedIn post.

Work through the steps below in order. Each one produces a file, so the next session (or a subagent) can pick the work up.

## 1. Fact sheet: `FACTS.md`

Collect every claim the film could make before you write any prose.
- Give each fact its source: a file path with a line or key, a commit hash, or a URL.
- Mark each fact as **measured**, **model or fit**, or **textbook**.
- Record the caveats the source itself states, for example "total field includes the bias magnet" or "canonical representative of 48 symmetry-equivalent vectors". A caveat changes what the narration may claim, even when the caveat stays off screen.
- Mark anything confidential (such as proposals or unreleased specs) as **off screen**.

This matters because the narration will be simplified. You can only simplify honestly when you know the exact statement you are simplifying. For example, "proportional to the field along the axis" is the first-order form of an exact Hamiltonian fit.

## 2. Word budget

Speech time = runtime − lead-in − end card − the pauses between lines. Words = speech time × the narrator's rate.

| Narrator (ElevenLabs) | Measured rate |
| --- | --- |
| James, Eleven v4 (`qxTFXDYbGcR8GaHSjczg`) | ≈ 138 wpm (Diamond, 2,855 words) |
| other voices | measure the rate on a test line first |

So a one-minute film holds about **120–135 words**. A professor's sentences are long, so a one-minute film usually has five to seven sentences, not fifteen. When the budget is tight, cut **ideas**, not connectives. Clipping the "because" and "which means" out of the sentences produces exactly the staccato voice this skill exists to prevent.

## 3. Story spine

Write the film's single question in one sentence at the top of the storyboard, for example "why does this diamond's glow dip at eight frequencies, and what do the dips tell us?". Then order the ideas as a chain in which each idea is needed by the next. Leave out any idea that nothing later depends on.

For films under about three minutes, this shape works reliably:
1. **Open on the concrete thing.** Show the real object, the real data or the real puzzle. Do not open on a definition.
2. **Build the smallest mechanism that explains it**, one idea per sentence.
3. **Return to the opening image, now understood.** This callback is where the viewer feels the payoff.
4. **Close by naming what they have just understood.**

## 4. Storyboard: `STORYBOARD.md` and `script.json`

Every narration line gets a row in the storyboard:

| id | narration | what is on screen | cue words → animation | est. s |
| --- | --- | --- | --- | --- |

- Something on screen changes when the idea changes. No line plays over a static or empty frame, because dead air is the most common complaint about past films.
- Cue words are the spoken words that trigger each animation. The renderers time animations from word timestamps, so cue on words that actually occur in the line.
- Use one colour per concept, and keep it for the whole film.
- Keep a bottom band free for burned-in captions.

`script.json` is the machine-readable form that the voice step reads:

```json
{ "title": "…", "voice": { "id": "qxTFXDYbGcR8GaHSjczg", "name": "James", "model": "eleven_v4",
    "settings": { "stability": 0.55, "similarity_boost": 0.8 } },
  "wpm": 138,
  "segments": [ { "id": "L1", "act": "open", "text": "What the viewer hears…", "say": "optional pronunciation spelling", "pause": 0.3 } ] }
```

## 5. The professor's voice

What it sounds like:
- **Complete sentences that carry reasoning.** Sentences are usually 15–35 words long. They are joined by *because, so, which means, notice that, in other words, it follows that, and yet*. The logic lives in the grammar.
- **One idea per sentence, fully stated.** The sentence names the thing, what it does and why that matters.
- **Signposting**, as a lecturer does: "What you are looking at is…", "The reason is…", "It is worth pausing on…", "Notice that…".
- **Concrete pictures before abstractions.** Say "a nitrogen atom sits beside a missing carbon" before saying "nitrogen-vacancy centre".
- **Honest approximations.** Say "roughly", "to a good approximation", "in essence" wherever the physics is simplified. Never overclaim, for example calling a model estimate a measurement.
- **Respect for the listener.** Explain; do not dazzle.

Avoid these Claudisms. The lint catches most of them.

| Pattern | Example of what not to write | What to write instead |
| --- | --- | --- |
| Short punchy sentences and fragments | "One diamond. Eight dips. A whole magnetic field." | "A single diamond gives us eight dips, and together they describe the whole magnetic field." |
| Staccato question and answer | "The answer? Light." | "The answer, remarkably, is carried by light." |
| "Not X, but Y" or "It's not just X, it's Y" | "It's not just a sensor — it's a compass." | Say what it is, directly. |
| Rule-of-three rhythm | "Faster, smaller, and more precise." | Name the one property that matters here. |
| Drumroll colons and em dashes | "And then — everything changed." | Plain clause structure. |
| Stock phrases | "Here's the thing", "Let that sink in", "Enter:", "The result?", "game-changer", "delve", "tapestry", "testament to", "quietly", "truly remarkable", "in a world where" | Say the content. |
| Stacked rhetorical questions | "What is it? Why does it glow? How do we read it?" | At most one question, and then answer it. |
| Numbers read aloud | "At 2.87 gigahertz, with 28 hertz per nanotesla and 3.35 millitesla…" | Put the figures **on screen** and speak the idea ("the gap between its energy levels"). Keep to about one spoken figure per 30 s. Counts such as "four directions" are fine. |
| Sloppy repetition | "…a map that quantum sensors can read. Ours is called a quantum sensor…" or "the glow… the glow… the glow" in one sentence | Introduce a term once, then refer back ("ours", "it", "such spins"). Vary the verb. Repeat only the film's subject noun (e.g. "field") when a pronoun would be ambiguous, and list it under `lint_allow`. |
| Slogan endings | "Quantum. Precise. Ours." | A closing sentence that restates the mechanism. It may be elegant, but it must say something. |

Worked example: the ODMR one-minute film.
- Written staccato: "Green light in. Red light out. Add microwaves at 2.87 GHz, and the glow drops by 30%. That's ODMR."
- Written as a professor: "Microwaves can tip that spin only when their frequency matches the gap between its energy levels, so the glow dips at that one frequency."

## 6. Lint

```sh
python3 .claude/skills/film-script/scripts/lint_script.py path/to/script.json   # or a .md/.txt file
python3 .claude/skills/film-script/scripts/lint_script.py script.json --wpm 138 --target 60
```

The lint reports:
- sentences under 12 words, and fragments
- spoken numbers and figures per minute
- banned phrases, em dashes and drumroll colons
- rhetorical questions, "not X but Y" patterns and triads
- repetition: a content word twice in one sentence, a phrase repeated from the previous sentence, one word in three sentences running (subject words in `"lint_allow": [...]` are exempt from the last rule)
- the average sentence length
- the estimated duration against the target

Fix every **FAIL**. A **WARN** can stand if you can say why, for example a deliberate one-line close. Run the lint again after every revision, including revisions the user asks for.

## 7. Accuracy pass

Read the script against `FACTS.md` one sentence at a time. For each sentence, write in the storyboard which fact supports it, or rewrite it until one does. On-screen numbers must match the sources to the digits shown. Round them sensibly, for example 3.35 mT, not 3.3495668 mT.

## 8. After the voice is recorded

Run ASR on the narration before building anything: `film-captions/scripts/asr.py` is the quickest way, or `film-critic` later. A word the ASR mishears is often one that listeners will mishear too. With James's non-rhotic British accent, for example, "flaws" and "floors" sound identical, so "defects" replaced "flaws". Change the word, not the caption.

Once the narration exists, re-time the storyboard from the real word timestamps, not from estimates. If a line runs long, tighten its idea. Do not ask the voice to speed up, because a hurried professor is no longer a professor.
