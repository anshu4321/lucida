---
name: film-music
description: Score a film with the ElevenLabs Music API. The composition plans are timed to the narration's spoken words, and the music is composed in the background while the visuals are built or rendered. The skill then levels the score, ducks it under the voice and produces the final loudness-normalised mix and MP4. Use it whenever a film, explainer, trailer or X cut needs background music, a score, a soundtrack bed or a final audio mix. If the user has supplied their own track, skip composing and mix their track with the narration only.
---

# Film music with ElevenLabs, in the background

## First, check whether the user gave you a track

If the user has handed over a music file for this film, the soundtrack is **the narration plus that track, and nothing else**. Skip composition entirely and go straight to the mix step, passing their file as `--music`. On a past film the user was angry when time went into sourcing extra audio after they had supplied a track. Do not generate music, and do not hold delivery for sound effects. Offer sound design in one line at most, after delivery.

## Why compose in the background

A score cue takes one to three minutes to come back, and the visuals take much longer to build. Start composing **as soon as the narration timeline exists**, because the section boundaries depend on the word timestamps. Run the job in the background, keep working on the picture, and collect the result when the task notification arrives. Never sit idle waiting for music, and never let music block the picture.

```sh
# Bash tool with run_in_background: true
python3 .claude/skills/film-music/scripts/compose.py music_plan.json
```

## Writing the plan (`music_plan.json`)

The docstring at the top of `scripts/compose.py` has the full format. In practice:
- **One musical identity for the whole film.** Set the instrumentation, key, tempo and mood in `global`, and let only the sections change. For these explainers, "soft felt piano, warm analog pads, light glassy celesta, calm and curious, sparse and spacious under a narrator" has worked well. Change it only if the film's tone calls for something else.
- **Put section boundaries on spoken words.** Take the times from the voice timeline (the start of a line, or the timestamp of a key word) rather than typing seconds by hand. Then re-voicing a line and composing again re-times the score.
- **Sections last 3–120 s.** For a film under two minutes, use one cue with four to six sections. For long films, use one cue per act; neighbouring cues crossfade over about 1.4 s.
- **Always put these in `negative`:** vocals, lyrics, singing, spoken word, drums or heavy percussion, epic trailer hits, distortion. A narrator is talking over this.
- **Put the emotional peak where the story's payoff is spoken,** such as the reveal or the callback, not at the start.
- **End with a resolving section** that runs about half a second past the end card, so the film does not cut off mid-note.

Limits on this account: two concurrent music requests (the script handles this), `music_v1`, and `mp3_44100_128` output. The key comes from `.elevenlabs_key` (mode 600) in the project or a parent folder, or from `$ELEVENLABS_API_KEY`. Never print it.

## The mix

```sh
python3 .claude/skills/film-music/scripts/mix.py --voice voice/narration.wav --music audio/music.wav --out audio/mix.wav \
    --video build/video.mp4 --final "Film Title.mp4" --srt "Film Title.srt" --title "Film Title"
```

What the mix does:
- levels the voice to −16 LUFS and the score to −23 LUFS
- gently compresses and EQs the voice, and carves a little room at 2.5 kHz out of the score
- ducks the score with a slow sidechain (250 ms attack, 1.8 s release), so it breathes rather than pumps
- normalises the whole mix to −16 LUFS integrated with a −1.5 dBTP ceiling (use `--lufs -14` for a social-only cut)
- muxes the video with the video stream copied, AAC at 320 kbps, faststart, and an optional selectable subtitle track

## Check it

You cannot listen to the mix, so check it with numbers and say so. The `film-critic` skill does this. It reports:
- integrated loudness and true peak
- clipping
- how far the voice sits above the music during speech (from the stems)
- any silence longer than expected

A good bed sits roughly 10–18 dB under the voice while the narrator is speaking.
