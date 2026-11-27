#!/usr/bin/env python3
"""Compose a film score with the ElevenLabs Music API, then level it and lay it on the film's timeline.

    python3 compose.py plan.json                 # compose missing cues → <out>/cues/*.mp3, then <out>/music.wav
    python3 compose.py plan.json --redo m1,m3    # re-compose some cues
    python3 compose.py plan.json --layout-only   # re-level and re-lay the existing cues

plan.json:
{
  "duration": 64.0,                                   # film length in s; music.wav is exactly this long
  "out": "audio",                                     # output folder, relative to the plan
  "level_lufs": -19,                                  # each cue is levelled to this before layout
  "global": ["gentle contemplative score …"],         # positive_global_styles
  "negative": ["vocals", "drums"],                    # negative_global_styles
  "cues": [ { "id": "m1", "t0": 0.0, "fade_in": 0.02, "fade_out": 2.5,
              "sections": [ { "name": "open", "until": 9.5, "styles": ["soft, shimmering"] }, … ] } ]
}
A cue may also set "head": seconds to skip at the start of its file (cues sometimes open near-silent; skipping keeps the
crossfade from leaving a hole), and "crossfade" (default 1.4 s).
"until" is film time in s, taken from the narration's word timestamps so the music turns on spoken words.
The API key is read from $ELEVENLABS_API_KEY or the nearest .elevenlabs_key file up from the plan. It is never printed.
This plan allows at most 2 concurrent music requests, so cues are composed two at a time.
"""
import json, os, sys, time, argparse, subprocess, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def find_key(start: Path):
    if os.environ.get("ELEVENLABS_API_KEY"): return os.environ["ELEVENLABS_API_KEY"].strip()
    for d in [start, *start.parents]:
        if (d / ".elevenlabs_key").exists(): return (d / ".elevenlabs_key").read_text().strip()
    sys.exit("no ElevenLabs key: set ELEVENLABS_API_KEY or put a .elevenlabs_key (mode 600) in the project")


def ff(*args):
    r = subprocess.run(["ffmpeg", "-hide_banner", *args], capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr[-2000:])
    return r.stderr


def dur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                                capture_output=True, text=True).stdout.strip())


def compose(cue, plan, key, cues_dir):
    secs, t = [], cue["t0"]
    for s in cue["sections"]:
        d = int(round((s["until"] - t) * 1000)); t = s["until"]
        secs.append({"section_name": s["name"], "positive_local_styles": s.get("styles", []),
                     "negative_local_styles": s.get("avoid", []), "duration_ms": max(3000, min(120000, d)), "lines": []})
    body = {"model_id": plan.get("model", "music_v1"), "composition_plan": {
        "positive_global_styles": plan["global"], "negative_global_styles": plan.get("negative", []), "sections": secs}}
    for attempt in range(4):
        req = urllib.request.Request("https://api.elevenlabs.io/v1/music?output_format=mp3_44100_128", data=json.dumps(body).encode(),
                                     headers={"xi-api-key": key, "Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                (cues_dir / f"{cue['id']}.mp3").write_bytes(r.read())
                (cues_dir / f"{cue['id']}.plan.json").write_text(json.dumps(body, indent=1))
                print(f"  composed {cue['id']}: {dur(cues_dir / (cue['id'] + '.mp3')):.2f} s", flush=True)
                return
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:300]
            print(f"  {cue['id']}: HTTP {e.code} {msg}", flush=True)
            if e.code in (401, 402) or "quota" in msg.lower(): raise SystemExit("ElevenLabs refused (auth or credits)")
        except Exception as e:
            print(f"  {cue['id']}: {e}", flush=True)
        time.sleep(5 * (attempt + 1))
    raise SystemExit(f"failed to compose {cue['id']}")


def loudnorm_json(src, I, pre=""):
    m = ff("-i", str(src), "-af", (pre + "," if pre else "") + f"loudnorm=I={I}:TP=-1.5:LRA=20:print_format=json", "-f", "null", "-")
    return json.loads(m[m.rindex("{"): m.rindex("}") + 1])


def level(src, dst, I):
    j = loudnorm_json(src, I)
    ff("-y", "-v", "error", "-i", str(src), "-af",
       f"loudnorm=I={I}:TP=-1.5:LRA=20:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
       f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true", "-ar", "48000", "-ac", "2", "-c:a", "pcm_f32le", str(dst))
    print(f"  levelled {src.stem}: {float(j['input_i']):.1f} → {I} LUFS")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan"); ap.add_argument("--redo", default=""); ap.add_argument("--layout-only", action="store_true")
    a = ap.parse_args()
    plan_path = Path(a.plan).resolve(); plan = json.loads(plan_path.read_text())
    out = (plan_path.parent / plan.get("out", "audio")); cues_dir = out / "cues"; cues_dir.mkdir(parents=True, exist_ok=True)
    redo = set(filter(None, a.redo.split(",")))
    todo = [c for c in plan["cues"] if c["id"] in redo or not (cues_dir / f"{c['id']}.mp3").exists()]
    if todo and not a.layout_only:
        key = find_key(plan_path.parent)
        print(f"composing {len(todo)} cue(s), two at a time…", flush=True)
        with ThreadPoolExecutor(2) as ex: list(ex.map(lambda c: compose(c, plan, key, cues_dir), todo))

    I, D, cues = plan.get("level_lufs", -19), float(plan["duration"]), plan["cues"]
    lv = cues_dir / "levelled"; lv.mkdir(exist_ok=True)
    args, parts = ["-y", "-v", "error"], []
    for i, c in enumerate(cues):
        src, dst = cues_dir / f"{c['id']}.mp3", lv / f"{c['id']}.wav"
        if c["id"] in redo or not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime: level(src, dst, I)
        args += ["-i", str(dst)]
        nxt = cues[i + 1] if i + 1 < len(cues) else None
        xf = c.get("crossfade", 1.4)
        head = float(c.get("head", 0.0))     # seconds to skip at the cue's start (ElevenLabs cues can open near-silent)
        want = (nxt["t0"] + xf if nxt else D) - c["t0"]
        L = min(dur(dst) - head, want + 0.5)
        fi = c.get("fade_in", 0.02 if i == 0 else xf); fo = c.get("fade_out", 1.6 if nxt else 2.5)
        parts.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=start={head:.3f}:duration={L:.3f},asetpts=PTS-STARTPTS,afade=t=in:d={fi},"
                     f"afade=t=out:st={max(0, L - fo):.3f}:d={fo},adelay=delays={round(c['t0'] * 48000)}S:all=1[c{i}]")
        if dur(dst) - head < want - 0.5: print(f"  note: {c['id']} is {dur(dst):.1f} s but the timeline wants {want:.1f} s; it will end early")
    fc = ";".join(parts) + ";" + "".join(f"[c{i}]" for i in range(len(cues))) + \
         f"amix=inputs={len(cues)}:normalize=0,apad=whole_dur={D},atrim=duration={D}[m]"
    (out / "music_filter.txt").write_text(fc)
    ff(*args, "-/filter_complex", str(out / "music_filter.txt"), "-map", "[m]", "-c:a", "pcm_f32le", str(out / "music.wav"))
    print(f"wrote {out / 'music.wav'} ({D:.2f} s)")


if __name__ == "__main__":
    main()
