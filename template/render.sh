#!/usr/bin/env bash
# Render one act at 1080p60, or a quick 480p15 preview:   ./render.sh A    |    ./render.sh A -q
# Each act renders into its own media dir (a shared one causes TeX cache collisions between parallel renders).
set -u
cd "$(dirname "$0")"
PY=""; d=$PWD
while [ "$d" != "/" ]; do [ -x "$d/.venv/bin/manim" ] && PY="$d/.venv/bin" && break; d=$(dirname "$d"); done
[ -n "$PY" ] || { echo "no .venv with manim above this folder: run scripts/setup.sh at the repo root"; exit 1; }
for t in "$HOME"/Library/TinyTeX/bin/* "$HOME"/.TinyTeX/bin/* /Library/TeX/texbin /usr/local/texlive/*/bin/*; do
  [ -d "$t" ] && PATH="$PATH:$t"
done
export PATH
act=${1:?usage: ./render.sh <act letter> [-q]}
q=(-qh --fps 60); out="act$act"
[ "${2:-}" = "-q" ] && q=(-ql --fps 15) && out="act${act}_preview"
mkdir -p build
"$PY/manim" "${q[@]}" --disable_caching --media_dir "build/media_$act" -o "$out" "acts/act$act.py" "Act$act" 2>&1 \
  | tee "build/act${act}_render.log" | grep -E "late cue|Error|error|Traceback|File ready" | tail -40
f=$(ls -t build/media_$act/videos/act$act/*/$out.mp4 2>/dev/null | head -1)
if [ -n "$f" ]; then cp "$f" "build/$out.mp4" && echo "→ build/$out.mp4"; else echo "render failed: see build/act${act}_render.log"; exit 1; fi
