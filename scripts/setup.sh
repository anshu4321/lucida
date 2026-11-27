#!/usr/bin/env bash
# One-time setup: checks the system tools, builds the shared Python environment (.venv at the repo root, used by every
# film and example) and checks that the GPU light renderer and your ElevenLabs key work.
#     scripts/setup.sh            (macOS, Apple Silicon recommended; Linux: see README "Linux")
set -u
cd "$(dirname "$0")/.."
G=$'\033[32m'; R=$'\033[31m'; Y=$'\033[33m'; N=$'\033[0m'; MISSING=0
ok()  { echo "${G}✓${N} $1"; }
bad() { echo "${R}✗${N} $1"; MISSING=1; }
OS=$(uname -s)
if [ "$OS" = Darwin ]; then HINT_FF="brew install ffmpeg poppler pkg-config cairo pango"; else HINT_FF="sudo apt install ffmpeg poppler-utils pkg-config libcairo2-dev libpango1.0-dev"; fi

# --- system tools
for t in ffmpeg ffprobe pdftotext pdfimages pdftoppm pkg-config; do
  command -v "$t" >/dev/null && ok "$t" || bad "$t  →  $HINT_FF"
done
command -v uv >/dev/null && ok "uv" || bad "uv  →  curl -LsSf https://astral.sh/uv/install.sh | sh"
pkg-config --exists cairo pangocairo 2>/dev/null && ok "cairo + pango" || bad "cairo/pango  →  $HINT_FF"
TEX=""
for d in "$HOME"/Library/TinyTeX/bin/* "$HOME"/.TinyTeX/bin/* /Library/TeX/texbin /usr/local/texlive/*/bin/*; do
  [ -x "$d/latex" ] && TEX=$d && break
done
if [ -n "$TEX" ] || command -v latex >/dev/null; then ok "LaTeX ${TEX:-on PATH}"; else
  bad "LaTeX  →  TinyTeX (small):  curl -sL https://yihui.org/tinytex/install-bin-unix.sh | sh
         then:  tlmgr install standalone preview doublestroke ms everysel setspace rsfs relsize ragged2e fundus-calligra \\
                microtype wasysym physics dvisvgm jknapltx wasy cm-super babel-english gnu-freefont mathastext cbfonts-fd"
fi

# --- Python env
if command -v uv >/dev/null; then
  export PKG_CONFIG_PATH="${PKG_CONFIG_PATH:-}:/opt/homebrew/lib/pkgconfig:/usr/local/lib/pkgconfig"
  [ -d .venv ] || uv venv --python 3.12 .venv
  if uv pip install --python .venv/bin/python -q -r requirements.txt; then ok "Python env .venv (requirements.txt)"; else bad "pip install failed (see above)"; fi
  [ "$(uname -m)" = arm64 ] && [ "$OS" = Darwin ] && echo "  optional: uv pip install --python .venv/bin/python -r requirements-optional.txt   (local Whisper ASR, standalone reader)"
fi

# --- examples share the root environment
for e in examples/*/; do [ -e "$e.venv" ] || ln -s ../../.venv "$e.venv"; done

# --- the GPU light renderer: render one tiny frame
if [ -x .venv/bin/python ]; then
  ERR=$(mktemp)
  if .venv/bin/python -c "
import sys; sys.path.insert(0, 'template'); import numpy as np, lumen
st = lumen.Stage(320, 140); st.begin(lumen.Camera(eye=(0, -6, 2), target=(0, 0, 0), aspect=320 / 140))
st.strands(np.array([[-1, 0, 0], [1, 0, 0]], float), '#FFC94A', width=0.05, intensity=3, world=True)
img = st.render(); assert img.shape == (140, 320, 4) and img[..., :3].max() > 100
" 2>"$ERR"; then ok "lumen (GPU light renderer): OpenGL 4.1 context and a test frame"
  else bad "lumen could not render: $(tail -1 "$ERR")  (Linux without a display: export LUMEN_BACKEND=egl)"; fi
fi

# --- ElevenLabs (narration, music, Scribe captions)
KEY="${ELEVENLABS_API_KEY:-}"; [ -z "$KEY" ] && [ -f .elevenlabs_key ] && KEY=$(tr -d '[:space:]' < .elevenlabs_key)
if [ -z "$KEY" ]; then
  bad "ElevenLabs key  →  printf '%s' 'YOUR_KEY' > .elevenlabs_key && chmod 600 .elevenlabs_key   (gitignored)  or  export ELEVENLABS_API_KEY=…"
else
  code=$(curl -s -o /dev/null -w "%{http_code}" -H "xi-api-key: $KEY" https://api.elevenlabs.io/v1/user/subscription)
  if [ "$code" = 200 ]; then ok "ElevenLabs key works"
    vcode=$(curl -s -o /dev/null -w "%{http_code}" -H "xi-api-key: $KEY" https://api.elevenlabs.io/v1/voices/qxTFXDYbGcR8GaHSjczg)
    [ "$vcode" = 200 ] && ok "default narrator voice (James) is in your account" \
      || echo "  ${Y}!${N} the default narrator 'James – Calm, clear and comforting' is not in your account: add it from the ElevenLabs Voice Library, or set another voice id in script.json"
  else bad "ElevenLabs key rejected (HTTP $code)"; fi
fi
unset KEY

if [ $MISSING = 0 ]; then echo "${G}Ready.${N}  In Claude Code:  /lucida <paper link>    or step by step:  ./lucida new <paper link>"
else echo "${Y}Fix the ✗ items above, then run ./lucida setup again.${N}"; fi
