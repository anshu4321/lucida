#!/usr/bin/env bash
# Assemble the film from the four act renders:  ./assemble.sh
#   1 concat acts -> build/video.mp4      2 mix voice + score -> build/film_nosubs.mp4
#   3 captions from the final audio (Scribe ASR, aligned to script.json) + burned-in, word-highlighted version
#   4 clean master with a selectable English subtitle track
set -euo pipefail
cd "$(dirname "$0")"
PY=""; d=$PWD
while [ "$d" != "/" ]; do [ -x "$d/.venv/bin/python" ] && PY="$d/.venv/bin/python" && break; d=$(dirname "$d"); done
[ -n "$PY" ] || { echo "no .venv above this folder: run scripts/setup.sh at the repo root"; exit 1; }
SK=../../.claude/skills; TITLE="Learning Waves by Reuse"
for a in A B C D; do [ -f "build/act$a.mp4" ] || { echo "missing build/act$a.mp4: run ./render.sh $a"; exit 1; }; done
printf "file 'act%s.mp4'\n" A B C D > build/concat.txt
ffmpeg -y -v error -f concat -safe 0 -i build/concat.txt -c copy build/video.mp4
"$PY" $SK/film-music/scripts/mix.py --voice voice/narration.wav --music audio/music.wav --out audio/mix.wav \
    --video build/video.mp4 --final build/film_nosubs.mp4 --title "$TITLE"
"$PY" $SK/film-captions/scripts/captions.py build/film_nosubs.mp4 --script script.json --out captions --asr scribe \
    --stem "$TITLE" --burn "$TITLE (captioned).mp4" --highlight \
    --keep "Helmholtz equation,evolved kernel,neural network,absorbing boundary condition,spectral bias,line source"
"$PY" $SK/film-music/scripts/mix.py --voice voice/narration.wav --music audio/music.wav --out audio/mix.wav \
    --video build/video.mp4 --srt "captions/$TITLE.srt" --final "$TITLE.mp4" --title "$TITLE"
# AAC can overshoot the true-peak ceiling slightly: limit with headroom, re-mux both deliverables
ffmpeg -y -v error -i audio/mix.wav -af "alimiter=limit=0.75:level=false:attack=1:release=60,aresample=48000" -c:a pcm_s24le audio/mix_lim.wav
ffmpeg -y -v error -i audio/mix_lim.wav -c:a aac -b:a 320k build/mix_lim.m4a
ffmpeg -y -v error -i "$TITLE (captioned).mp4" -i build/mix_lim.m4a -map 0:v -map 1:a -c copy -movflags +faststart build/cap_tmp.mp4 && mv build/cap_tmp.mp4 "$TITLE (captioned).mp4"
ffmpeg -y -v error -i "$TITLE.mp4" -i build/mix_lim.m4a -map 0:v -map 1:a -map "0:s?" -c copy -metadata:s:s:0 language=eng -movflags +faststart build/clean_tmp.mp4 && mv build/clean_tmp.mp4 "$TITLE.mp4"
cp "captions/$TITLE.srt" "captions/$TITLE.vtt" .
echo "done: $TITLE.mp4, $TITLE (captioned).mp4"
