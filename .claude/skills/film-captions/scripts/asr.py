"""Word-level ASR and script alignment, shared by captions.py and the film-critic skill.

Engines:
  whisper  local Whisper large-v3-turbo on Apple silicon (mlx-whisper), word timestamps via cross-attention DTW (default)
  scribe   ElevenLabs Scribe (scribe_v1) with word timestamps; needs a key (.elevenlabs_key or $ELEVENLABS_API_KEY)
"""
import json, os, re, subprocess, sys, uuid, difflib, urllib.request
from pathlib import Path

WHISPER_MODEL = "mlx-community/whisper-large-v3-turbo"
NUMS = {"zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8",
        "nine": "9", "ten": "10", "eleven": "11", "twelve": "12", "twenty": "20", "hundred": "100", "thousand": "1000"}


def extract_wav(src, dst, sr=16000):
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-vn", "-ac", "1", "-ar", str(sr), "-c:a", "pcm_s16le", str(dst)],
                       capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stderr[-1500:])
    return dst


def find_key(start: Path):
    if os.environ.get("ELEVENLABS_API_KEY"): return os.environ["ELEVENLABS_API_KEY"].strip()
    for d in [start.resolve(), *start.resolve().parents]:
        if (d / ".elevenlabs_key").exists(): return (d / ".elevenlabs_key").read_text().strip()
    raise SystemExit("no ElevenLabs key for Scribe (set ELEVENLABS_API_KEY or add .elevenlabs_key)")


def vocabulary(text, n=40):
    """The script's distinctive words (names, terms, long words) as a short comma list: enough to fix spellings, too
    little for Whisper to parrot."""
    if not text: return None
    seen, out = set(), []
    for t in re.findall(r"[A-Za-z][A-Za-z'\-]+", text):
        k = t.lower()
        if k in seen or (len(t) < 7 and not t[0].isupper() and not t.isupper()): continue
        seen.add(k); out.append(t)
    return ", ".join(out[:n]) + "."


def transcribe(wav, engine="whisper", prompt=None, cache=None, key_dir=Path.cwd()):
    """→ [{'w': 'word', 't0': s, 't1': s, 'p': confidence 0–1}] in speaking order."""
    if cache and Path(cache).exists() and Path(cache).stat().st_mtime > Path(wav).stat().st_mtime:
        return json.loads(Path(cache).read_text())
    if engine == "whisper":
        import mlx_whisper
        # Conditioning on previous text plus a long prompt makes Whisper loop ("and the glow of a diamond, and the glow…"),
        # so each window is decoded independently, primed only with the script's vocabulary, with temperature fallback on.
        r = mlx_whisper.transcribe(str(wav), path_or_hf_repo=WHISPER_MODEL, word_timestamps=True, language="en",
                                   initial_prompt=vocabulary(prompt), condition_on_previous_text=False,
                                   temperature=(0.0, 0.2, 0.4, 0.6, 0.8), compression_ratio_threshold=2.2,
                                   hallucination_silence_threshold=1.5, verbose=None)
        words = [{"w": x["word"].strip(), "t0": round(x["start"], 3), "t1": round(x["end"], 3), "p": round(x.get("probability", 1), 3)}
                 for s in r["segments"] for x in s.get("words", []) if x["word"].strip()]
    elif engine == "scribe":
        key = find_key(Path(key_dir)); b = uuid.uuid4().hex
        body = b"".join([f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode() for k, v in
                         [("model_id", "scribe_v1"), ("timestamps_granularity", "word"), ("language_code", "en"), ("tag_audio_events", "false")]])
        body += f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"a.wav\"\r\nContent-Type: audio/wav\r\n\r\n".encode() + \
                Path(wav).read_bytes() + f"\r\n--{b}--\r\n".encode()
        req = urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-text", data=body, method="POST",
                                     headers={"xi-api-key": key, "Content-Type": f"multipart/form-data; boundary={b}"})
        with urllib.request.urlopen(req, timeout=600) as resp: j = json.loads(resp.read())
        import math
        words = [{"w": x["text"].strip(), "t0": round(x["start"], 3), "t1": round(x["end"], 3),
                  "p": round(math.exp(x.get("logprob", 0) or 0), 3)} for x in j["words"] if x.get("type") == "word" and x["text"].strip()]
    else:
        raise SystemExit(f"unknown ASR engine {engine}")
    words = refine_onsets(words, wav)
    if cache: Path(cache).write_text(json.dumps(words))
    return words


def refine_onsets(words, wav):
    """Whisper stretches a word that follows silence back to the start of the silence (the first word of a file often
    'starts' at 0.0). For any word longer than 0.6 s, move its start to where the audio actually rises out of silence."""
    import wave, numpy as np
    with wave.open(str(wav)) as f:
        sr = f.getframerate(); x = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        if f.getnchannels() > 1: x = x.reshape(-1, f.getnchannels()).mean(axis=1)
    hop = int(sr * 0.01); env = np.sqrt(np.convolve(x ** 2, np.ones(hop * 2) / (hop * 2), mode="same"))[::hop]
    floor = max(np.percentile(env, 10) * 4, np.max(env) * 10 ** (-38 / 20))
    for i, w in enumerate(words):
        after_silence = i == 0 or w["t0"] - words[i - 1]["t1"] > 0.25
        if w["t1"] - w["t0"] <= 0.6 and not after_silence: continue
        a, b = int(w["t0"] * 100), int(w["t1"] * 100)
        loud = np.nonzero(env[a:b] > floor)[0]
        if len(loud): w["t0"] = round(max(w["t0"], (a + loud[0]) / 100 - 0.04), 3)
    return words


def norm(w):
    w = w.lower().replace("’", "'").replace("–", "-").replace("—", "-")
    w = re.sub(r"[^a-z0-9'\-.]", "", w).strip(".-'")
    return NUMS.get(w, w)


def script_words(text):
    return [t for t in re.findall(r"\S+", text) if norm(t)]


def align(script, asr):
    """Map script words (display form, with punctuation) onto ASR timings. Returns (words, ops) where ops lists the
    differences as ('sub'|'del'|'ins', script_text, asr_text, t). 'del' = in the script but not heard; 'ins' = heard, not scripted."""
    S, A = [norm(w) for w in script], [norm(x["w"]) for x in asr]
    sm = difflib.SequenceMatcher(a=S, b=A, autojunk=False)
    out, ops = [None] * len(script), []
    for tag, i0, i1, j0, j1 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i1 - i0): out[i0 + k] = dict(asr[j0 + k], w=script[i0 + k], src="asr")
        elif tag == "replace":
            t0, t1 = asr[j0]["t0"], asr[j1 - 1]["t1"]; n = i1 - i0
            # compounds such as "nitrogen-vacancy" vs "nitrogen vacancy" are formatting, not errors
            if "".join(S[i0:i1]).replace("-", "") != "".join(A[j0:j1]).replace("-", ""):
                ops.append(("sub", " ".join(script[i0:i1]), " ".join(x["w"] for x in asr[j0:j1]), round(t0, 2)))
            for k in range(n):
                out[i0 + k] = {"w": script[i0 + k], "t0": round(t0 + (t1 - t0) * k / n, 3), "t1": round(t0 + (t1 - t0) * (k + 1) / n, 3),
                               "p": min(x["p"] for x in asr[j0:j1]), "src": "asr~"}
        elif tag == "delete":
            ops.append(("del", " ".join(script[i0:i1]), "", i0))          # index → time once interpolated below
        elif tag == "insert":
            ops.append(("ins", "", " ".join(x["w"] for x in asr[j0:j1]), round(asr[j0]["t0"], 2)))
    # words the ASR missed: interpolate between their neighbours so every scripted word still gets a time
    for i, w in enumerate(out):
        if w is None:
            gap = [i]
            while gap[-1] + 1 < len(out) and out[gap[-1] + 1] is None: gap.append(gap[-1] + 1)
            prev = out[i - 1]["t1"] if i else 0.0
            nxt = out[gap[-1] + 1]["t0"] if gap[-1] + 1 < len(out) else prev + 0.3 * len(gap)
            m = len(gap); step = max(nxt - prev, 0.05 * m) / m
            for q, k in enumerate(gap): out[k] = {"w": script[k], "t0": round(prev + q * step, 3), "t1": round(prev + (q + 1) * step, 3), "p": 0.0, "src": "interp"}
    ops = [(o[0], o[1], o[2], round(out[o[3]]["t0"], 2)) if o[0] == "del" else o for o in ops]
    return out, ops


def wer(script, asr):
    S, A = [norm(w) for w in script], [norm(x["w"]) for x in asr]
    sm = difflib.SequenceMatcher(a=S, b=A, autojunk=False); e = 0
    for tag, i0, i1, j0, j1 in sm.get_opcodes():
        if tag == "replace":
            if "".join(S[i0:i1]).replace("-", "") != "".join(A[j0:j1]).replace("-", ""): e += max(i1 - i0, j1 - j0)
        elif tag == "delete": e += i1 - i0
        elif tag == "insert": e += j1 - j0
    return e / max(len(S), 1)


if __name__ == "__main__":
    wav = extract_wav(sys.argv[1], Path(sys.argv[1]).with_suffix(".asr.wav"))
    print(json.dumps(transcribe(wav, sys.argv[2] if len(sys.argv) > 2 else "whisper"), indent=1))
