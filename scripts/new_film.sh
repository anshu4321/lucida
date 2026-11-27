#!/usr/bin/env bash
# Start a film:   scripts/new_film.sh <slug> [arXiv link | arXiv id | DOI link | journal page | local.pdf]
#   → films/<slug>/ from template/ (kit, lumen, pipeline scripts, tools), linked to the shared .venv,
#     the paper fetched into sources/, and a draft (estimated) timeline so the demo acts render at once.
set -e
cd "$(dirname "$0")/.."
slug=${1:?usage: scripts/new_film.sh <slug> [paper link | arXiv id | local.pdf]}; src=${2:-}
case "$slug" in *[!a-z0-9-]*|"") echo "slug: lower-case letters, digits and hyphens only"; exit 1;; esac
dir=films/$slug
[ -e "$dir" ] && { echo "$dir already exists"; exit 1; }
[ -x .venv/bin/python ] || { echo "run scripts/setup.sh first (no .venv)"; exit 1; }
mkdir -p "$dir"
cp -R template/. "$dir/"
mkdir -p "$dir"/{sources,data,build,audio,voice,captions,critic}
ln -s ../../.venv "$dir/.venv"
chmod +x "$dir/render.sh" "$dir/assemble.sh"
(cd "$dir" && .venv/bin/python voice.py --estimate >/dev/null && echo "draft timeline written (estimated; voice.py replaces it)")
echo "created $dir"
if [ -n "$src" ]; then
  if [ -f "$src" ]; then src=$(cd "$(dirname "$src")" && pwd)/$(basename "$src"); fi
  (cd "$dir" && .venv/bin/python -I tools/fetch_paper.py "$src")
fi
[ -n "${LUCIDA_CLI:-}" ] || echo "next: in Claude Code, /lucida $dir   ·   progress: ./lucida status $slug"
