# ElevenLabs: voice, score and captions

Lucida uses three ElevenLabs APIs. One key covers all three:
- `ELEVENLABS_API_KEY`, or
- a `.elevenlabs_key` file (chmod 600) at the repo root

Both are gitignored. `scripts/setup.sh` checks that the key works and that the default voice is in your account.

## Narration: Text to Speech with timestamps
`voice.py` sends each line of `script.json` to `/v1/text-to-speech/{voice}/with-timestamps`, with the neighbouring
lines as context (`previous_text` / `next_text`), so the intonation flows across lines. It then:
- lays the lines on one timeline, with a 1.2 s lead-in, 0.7 s between lines and the `pause` values from the script
- writes `voice/narration.wav` and `timeline.json`

`timeline.json` holds every word's global start and end time. Every animation in the film is cued from it
(`W("C5", "clock")`), so labels land on the spoken word.

```sh
.venv/bin/python voice.py --estimate     # free: estimated word times, for planning and storyboards
.venv/bin/python voice.py                # record every missing line
.venv/bin/python voice.py --redo B3,C1   # re-record lines after an edit
.venv/bin/python asr_check.py            # Scribe transcribes the narration; words it mishears, listeners will too
```

- **Voice.** The default is "James – Calm, clear and comforting" (`qxTFXDYbGcR8GaHSjczg`, model `eleven_v4`), a public
  Voice Library voice: add it to your account once. Any voice works: set `voice.id`, `voice.name` and `wpm` in
  `script.json`, and measure the voice's rate on a test line first.
- **Pronunciation.** Use a line's `say` field to spell names and acronyms the way they should sound, for example
  "E.T.H." or "Gorroff and Sanyotti". If the ASR mishears a word, change the word, not the caption.
- **Quota.** About 4k characters of narration for 5 minutes, 7.5k for 10 and 11k for 15, plus ~20 % for re-voiced lines.
  Check `/v1/user/subscription` before voicing.
- **Output format.** Use `mp3_44100_128`; some plans reject higher bitrates.

## Score: the Music API
`make_music_plan.py` turns `script.json["music"]` into cue plans timed to the narration:
- a section per act
- a peak line
- optional styles for key lines

`compose.py` (the film-music skill) then composes the cues in the background while the visuals are built, and lays
them under the narration. `mix.py` ducks the score under the voice with a side-chain and loudness-normalises the result
to −16 LUFS.

What we learned the hard way:
- **Cues open quietly and decay early.** Compose each cue ~22 s past the next cue's first line, and ask its first
  section to "begin immediately in full flow".
- **Measure and crossfade.** Measure each cue's quiet opening (`head`) against its own median, and crossfade 5–11 s.
- **Scan the laid score** in 2 s windows for dips of more than 10 dB, and recompose a cue with `--redo <id>` if needed.
- **Your own track.** If you supply a track, skip composing: the mix uses your track and the narration only.

## Captions: Scribe
`assemble.sh` transcribes the **final** mix with Scribe (`--asr scribe`). Captions come from what was actually said,
not from the script, and are spelled from the script.
- **Cards.** Words become broadcast-style two-line cards, exported as `.srt` and as `.vtt` with word timing.
- **Burned-in version.** It highlights the spoken word and moves a card to the top when the picture underneath is busy,
  so captions never cover on-screen text. `assemble.sh` prints the number of conflicts, which must be zero.
- **Local alternative.** On Apple Silicon, `ASR=whisper ./assemble.sh` uses local Whisper (`mlx-whisper`).

The critic transcribes the final film again and diffs it against the script (word error rate). Each difference is
listed with its timestamp, so you can listen to that moment.
