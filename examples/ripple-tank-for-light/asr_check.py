import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / ".claude/skills/film-captions/scripts"))
import asr
S = json.loads(Path("script.json").read_text())
text = " ".join(s["text"] for s in S["segments"])
wav = asr.extract_wav("voice/narration.wav", Path("build/narr16k.wav"))
words = asr.transcribe(wav, "scribe", prompt=text, cache="build/narr_scribe.json", key_dir=Path("."))
sw = asr.script_words(text)
out, ops = asr.align(sw, words)
print("WER", round(asr.wer(sw, words), 4))
for o in ops: print(o)
