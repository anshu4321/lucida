---
name: film-critic
description: Independent quality check on a rendered film before anyone sees it. It takes screenshots through the film and pairs each one with what the narrator is saying at that moment, so picture and words can be checked against each other. It transcribes the final audio with ASR and diffs it against the script. It measures loudness, true peak, clipping, silences, voice-over-music balance, dead air, black and frozen frames, and format. Then Claude reviews every contact sheet against a rubric and writes a verdict. Use it before delivering, posting or calling any video done, after every re-render, and whenever the user asks to check, review, critique, validate, QA or proof a video's audio or picture.
---

# Film critic

You are the film's first audience and its harshest one. These films are published under their makers' names and are often shown to the paper's authors. Their standard is Kurzgesagt, Veritasium and 3Blue1Brown, and past films were sent back for dead air, rushed pacing and text that was too small. The critic exists to find those problems **before** the user does. It must also say plainly what it could not check.

## 1. Run the measurements

```sh
uv run .claude/skills/film-critic/scripts/critic.py "Film.mp4" --script script.json --out critic/ \
    --voice-stem audio/_mix/voice_in_mix.wav --music-stem audio/_mix/music_in_mix.wav      # the stems come from film-music's mix.py
```

Options:
- `--every 3`: grid spacing in seconds. Use 2 for a one-minute film and 6–10 for a twenty-minute film. Vertical videos get portrait sheets of 5×2 frames.
- `--asr scribe`: use ElevenLabs Scribe as the ASR.
- `--lufs -16 --tp -1.0`: the loudness targets.

It writes `critic/report.md`, `report.json` and `sheet_NN.jpg`.

Automatic checks:
- **Format:** resolution, frame rate, pixel format, audio present, audio and video the same length, subtitle track.
- **Audio:** integrated loudness against the target, true peak, clipped samples, near-silences in mid-film. With stems, it also measures how far the voice sits above the ducked music during every line.
- **Narration:** the ASR transcript of the *final* file is aligned to the script. The report gives the WER and every substitution, dropped word and extra word, with timestamps, plus words the ASR was unsure of. Those are often slurred or mispronounced words.
- **Picture:** black frames; near-empty frames while the narrator speaks (dead air, judged against the film's own median detail); holds frozen for more than 4 s during speech; sudden flashes.

## 2. Do the visual review (the part the script cannot do)

**Open every contact sheet with the Read tool.** Each thumbnail is labelled with its time and the words being spoken around it. For each frame, check:
1. **Sync:** the picture shows what the words describe. For example, when the narrator says "splits in two", the dip is splitting on screen, not two seconds later.
2. **Legibility:** text is at least 30 px tall at 1080p, inside the safe area (5 % margins), not clipped, not overlapping other text or lines, and has contrast against the background.
3. **Nothing empty and nothing crowded.** Every moment of narration has a picture, and no frame holds more than about three new things for the eye to parse.
4. **Accuracy:** every label, number, unit, equation and axis matches `FACTS.md` and the sources. Check that measured data is labelled as measured and that model curves are not passed off as data.
5. **Consistency:** each colour means one thing for the whole film, and styles match between acts.
6. **Captions**, if burned in, never cover on-screen text. Check `captions/placement.json` against the frames. For a reel, also check the platform safe zones: nothing important in the top ~12 % (the app bar), the bottom ~25 % (the caption, username and audio) or the right-hand ~10 % of the lower half (the buttons). Also check that no caption flickers off between cards.
7. **Opening and ending:** the first second is not blank or black unless that is intended, and the end card, title, names and dates are right.

When a thumbnail is ambiguous, pull the full frame from `critic/frames/` and look closer. When a problem sits between two thumbnails, grab more frames around it:

```sh
ffmpeg -ss T -i Film.mp4 -frames:v 1 f.jpg
```

## 2b. Sync pass (half-second frames)

The main contact sheets, at 2–4 s, miss labels that land a second late. Before giving a verdict, step through the whole film at **0.5 s** with the project's `sheet.py` (or `ffmpeg -ss`), with the spoken words under each frame. For every label, number and key visual, check:
- it arrives within about 0.3 s of the word that names it, not on a later word;
- nothing slides over or through other text during a move or transition;
- the key physical moment of each line is large and unmistakable, not a few pixels in a corner.

List each miss with its time, the word and its timestamp from timeline.json, and the fix. Builders need word times, not just cue words.

## 3. Write the verdict

Add a **Review** section at the end of `critic/report.md`, then report to the user in this form:

```
Verdict: SHIP | FIX
FIX items, most serious first. Each has a timestamp, what is wrong, why it matters, and the fix.
Checked and fine: one line each for sync, legibility, accuracy, audio levels and narration.
Not verifiable by me: e.g. the timbre of the voice and music, emotional pacing, how it plays on a phone speaker.
```

Treat any of these as **FIX**:
- an automatic FAIL
- a sync error of more than about 0.5 s on a key idea
- illegible or overlapping text
- a factual error on screen
- a misread or dropped word in the narration
- dead air

A WARN you accept needs a written reason. Do not soften the verdict because the film took a long time to make. The user would rather hear about a problem from you than from their audience.

## 4. After fixes

Re-render, then run the critic again on the new file. Earlier numbers are stale once anything changes. Only the latest report counts as evidence that the film is ready.
