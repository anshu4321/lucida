---
name: film-captions
description: Word-level timed subtitles for a finished video, made by running ASR on the final soundtrack. It uses local Whisper large-v3-turbo through mlx-whisper, or ElevenLabs Scribe, and corrects the spelling against the script. The words become broadcast-style two-line cards, exported as SRT, as VTT with word timing, and as JSON. Captions can also be burned in, with the spoken word highlighted and the cards moved automatically so they never cover on-screen text. Use it whenever a video needs captions, subtitles, an SRT or VTT, burned-in text for X, Instagram or LinkedIn (which autoplay muted), karaoke-style word highlighting, or a check that the captions match what is actually said.
---

# Film captions from ASR

Captions are made **from the final video's own audio**, after the mix. That way they match what the viewer actually hears, including any re-recorded line, trim or timeline shift. Script-derived timings drift the moment anything changes.

## Run it

```sh
uv run .claude/skills/film-captions/scripts/captions.py "Film.mp4" --script script.json --out captions/
uv run .claude/skills/film-captions/scripts/captions.py "Film.mp4" --script script.json --out captions/ \
    --burn "Film (captioned).mp4" --highlight          # the X / social cut
```

`uv run` installs the dependencies (mlx-whisper, pillow, numpy) on first use. The Whisper model is cached in `~/.cache/huggingface`. A project `.venv` that already has these packages works too: `.venv/bin/python …/captions.py`.

## What it does, and why

1. **ASR with word timestamps.** Whisper large-v3-turbo runs locally with the script as its initial prompt, which primes the vocabulary. `--asr scribe` uses ElevenLabs Scribe instead. Scribe is a useful independent second opinion when Whisper struggles, for example with a name.
2. **Alignment to the script.** The ASR decides *when* each word was said, and the script decides *how it is spelled*: "nitrogen-vacancy", "ODMR", "Schwarzschild", capitals and punctuation. Every difference is printed with its timestamp. A difference is usually a **narration** fault, such as a misread, dropped or slurred word, so hear it out and consider re-recording the line rather than fixing the caption.
3. **Broadcast cards.** A card has at most two lines of at most 42 characters. Cards break at sentence ends and at pauses over 0.32 s, and they balance their two lines without leaving "the" or "of" dangling at a line end. Each card stays up for 1.2–7 s, and cards never overlap. The user's quality bar is broadcast captions, not a word soup scrolling past.
4. **Outputs:**
   - `<stem>.srt`: for YouTube's selectable track; mux it with `film-music/scripts/mix.py --srt`
   - `<stem>.vtt`: with inline word timestamps, for players that support karaoke cues
   - `words.json`: every word with `t0`, `t1`, confidence and source (`asr`, `asr~` for a respelling, `interp` for a word the ASR missed)
   - `cards.json`
5. **Burn-in (`--burn`)** renders each card, or each word state with `--highlight`, as a transparent PNG and overlays them in a single ffmpeg pass. This ffmpeg build has no libass or drawtext, which is why PNGs are used.
   - **Placement:** the frames under the caption box are sampled for each card. If the picture has content there, such as an axis label, an equation or a plot, the card moves to the top. If both places are busy, it stays at the bottom on a darker box. `placement.json` records each decision.
   - **Style:** 46 px at 1080p in Avenir Next Medium, white on a translucent rounded box. With `--highlight`, the spoken word is warm yellow.

## Reels, Shorts and TikTok (`--reel`)

For vertical social video, `--reel` switches to one bold line per phrase:
- at most 26 characters, in 65 px Avenir Next Demi Bold, with the spoken word highlighted;
- the box bottom sits at 75 % of the frame height, above the app's caption, username and buttons, which cover the bottom quarter.

Keep the picture out of the band from 1250 to 1450 px so the cards never need to move. Pass `--keep "quantum sensor,magnetic field,…"` to list terms that must never be split across cards. The segmenter already prefers to break where the narrator breathes, and it never ends a card on "the", "so", "such" and the like. Cards butt together, because even a 20 ms blank between them shows as a one-frame flicker.

## X and LinkedIn (`--x`)

For a 16:9 feed video, `--x` uses the same phrase-by-phrase style as `--reel`:
- one bold line of at most 36 characters, in 54 px Demi Bold at 1080p, with the spoken word highlighted;
- placed at the bottom.

Keep the picture above about y = 930 px, so the cards never need to move.

Star fields, snow and other fine textures can read as "busy" to the placement check and push a card to the top for a few seconds. When the band is genuinely clear, pass `--place bottom` to keep every card at the bottom.

## Afterwards

- Look at `placement.json` and at a few frames from the burned video. The `film-critic` skill does this. In particular, check any card that ended up at the top on a darker box, because both positions were busy there. The better fix is usually to leave a clean band in the picture, not to move the caption.
- For a film with a selectable subtitle track (YouTube), do **not** burn captions in. Mux the SRT instead.
- If the user asks for captions in another language, translate the cards, not the words, and keep the timings.
