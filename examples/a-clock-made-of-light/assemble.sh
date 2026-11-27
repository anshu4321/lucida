#!/usr/bin/env bash
# Assemble the film from the act renders:  ./assemble.sh
#   1 concat acts -> build/video.mp4      2 mix voice + score (voice only if audio/music.wav is absent)
#   3 captions from the final audio (Scribe ASR, spelled from script.json) + a burned-in, word-highlighted version
#   4 the clean master with a selectable English subtitle track
set -eo pipefail
cd "$(dirname "$0")"
PY=.venv/bin/python
SK=$($PY -c "from pathlib import Path; r=Path('.').resolve(); print(next(p/'.claude/skills' for p in [r,*r.parents] if (p/'.claude/skills/film-music').exists()))")
TITLE=$($PY -c "import json; print(json.load(open('script.json'))['title'])")
KEEP=$($PY -c "import json; print(','.join(json.load(open('script.json')).get('keep', [])))")
ASR=${ASR:-scribe}                      # ASR=whisper ./assemble.sh  uses local mlx-whisper instead (Apple Silicon)
KEEPARGS=(--asr "$ASR"); [ -n "$KEEP" ] && KEEPARGS+=(--keep "$KEEP")
MUSIC=(); [ -f audio/music.wav ] && MUSIC=(--music audio/music.wav) || echo "no audio/music.wav: mixing narration only"
ACTS=($($PY -c "import json; t=json.load(open('timeline.json')); g=[]; [g.append(l['act']) for l in t['lines'] if not g or g[-1]!=l['act']]; print(' '.join(chr(65+i) for i in range(len(g))))"))
for a in "${ACTS[@]}"; do [ -f "build/act$a.mp4" ] || { echo "missing build/act$a.mp4 (./render.sh $a)"; exit 1; }; done
printf "file 'act%s.mp4'\n" "${ACTS[@]}" > build/concat.txt
ffmpeg -y -v error -f concat -safe 0 -i build/concat.txt -c copy build/video.mp4
echo "video: $(ffprobe -v error -show_entries format=duration -of csv=p=0 build/video.mp4) s"
$PY "$SK/film-music/scripts/mix.py" --voice voice/narration.wav "${MUSIC[@]}" --out audio/mix.wav \
    --video build/video.mp4 --final build/film_nosubs.mp4 --title "$TITLE"
$PY "$SK/film-captions/scripts/captions.py" build/film_nosubs.mp4 --script script.json --out captions \
    --stem "$TITLE" --burn "$TITLE (captioned).mp4" --highlight "${KEEPARGS[@]}"
$PY "$SK/film-music/scripts/mix.py" --voice voice/narration.wav "${MUSIC[@]}" --out audio/mix.wav \
    --video build/video.mp4 --srt "captions/$TITLE.srt" --final "$TITLE.mp4" --title "$TITLE"
# AAC can overshoot the true-peak ceiling slightly: limit with headroom, re-mux both deliverables
ffmpeg -y -v error -i audio/mix.wav -af "alimiter=limit=0.75:level=false:attack=1:release=60,aresample=48000" -c:a pcm_s24le audio/mix_lim.wav
ffmpeg -y -v error -i audio/mix_lim.wav -c:a aac -b:a 320k build/mix_lim.m4a
ffmpeg -y -v error -i "$TITLE (captioned).mp4" -i build/mix_lim.m4a -map 0:v -map 1:a -c copy -movflags +faststart build/cap_tmp.mp4 && mv build/cap_tmp.mp4 "$TITLE (captioned).mp4"
ffmpeg -y -v error -i "$TITLE.mp4" -i build/mix_lim.m4a -map 0:v -map 1:a -map "0:s?" -c copy -metadata:s:s:0 language=eng -movflags +faststart build/clean_tmp.mp4 && mv build/clean_tmp.mp4 "$TITLE.mp4"
cp "captions/$TITLE.srt" "captions/$TITLE.vtt" .
$PY -c "import json; p=json.load(open('captions/placement.json')); b=[q for q in p if q['where']!='bottom' or q['busy_bottom']>0.02]; print(len(p),'caption cards;', 'conflicts:' if b else 'no conflicts', b if b else '')"
echo "done: $TITLE.mp4, $TITLE (captioned).mp4"
