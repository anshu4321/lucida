#!/usr/bin/env python3
"""ASR the recorded narration (ElevenLabs Scribe) and diff it against the script: .venv/bin/python asr_check.py
A word the ASR mishears is often one listeners will mishear too: change the word in the script, not the caption."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
SK = next(p / ".claude/skills" for p in [ROOT, *ROOT.parents] if (p / ".claude/skills/film-captions").exists())
sys.path.insert(0, str(SK / "film-captions/scripts"))
import asr
S = json.loads((ROOT / "script.json").read_text())
text = " ".join(s["text"] for s in S["segments"])
(ROOT / "build").mkdir(exist_ok=True)
wav = asr.extract_wav(str(ROOT / "voice/narration.wav"), ROOT / "build/narr16k.wav")
words = asr.transcribe(wav, "scribe", prompt=text, cache=str(ROOT / "build/narr_scribe.json"), key_dir=ROOT)
sw = asr.script_words(text)
out, ops = asr.align(sw, words)
print("WER", round(asr.wer(sw, words), 4))
for o in ops: print(o)
