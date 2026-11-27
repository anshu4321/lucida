#!/usr/bin/env python3
"""Final mix: narration on top, the score ducking smoothly beneath it, loudness-normalised; optionally mux with a video.

    python3 mix.py --voice voice/narration.wav --music audio/music.wav --out audio/mix.wav
    python3 mix.py --voice … --music … --out audio/mix.wav --video build/video.mp4 --final "Film.mp4" [--srt Film.srt] [--title "Film"]
    python3 mix.py --voice … --out … (no --music: a narration-only mix, e.g. when the user supplies their own track as --music)

Targets (the web/YouTube defaults the earlier films used): voice −16 LUFS, music −23 LUFS before ducking,
final −16 LUFS integrated, −1.5 dBTP. The --lufs option sets the final target; X and Instagram are fine at −14.
"""
import json, argparse, subprocess
from pathlib import Path


def ff(*args):
    r = subprocess.run(["ffmpeg", "-hide_banner", *args], capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stderr[-3000:])
    return r.stderr


def loud(f, pre=""):
    m = ff("-i", str(f), "-af", (pre + "," if pre else "") + "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-")
    return json.loads(m[m.rindex("{"): m.rindex("}") + 1])


def level(src, dst, I, pre="", lra=20, tp=-1.0):
    j = loud(src, pre)
    ff("-y", "-v", "error", "-i", str(src), "-af", (pre + "," if pre else "") +
       f"loudnorm=I={I}:TP={tp}:LRA={lra}:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
       f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true", "-ar", "48000", "-c:a", "pcm_f32le", str(dst))
    return float(j["input_i"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", required=True); ap.add_argument("--music"); ap.add_argument("--out", required=True)
    ap.add_argument("--voice-lufs", type=float, default=-16); ap.add_argument("--music-lufs", type=float, default=-23)
    ap.add_argument("--lufs", type=float, default=-16); ap.add_argument("--video"); ap.add_argument("--final")
    ap.add_argument("--srt"); ap.add_argument("--title", default="")
    a = ap.parse_args()
    out = Path(a.out); tmp = out.parent / "_mix"; tmp.mkdir(parents=True, exist_ok=True)
    vi = level(a.voice, tmp / "voice.wav", a.voice_lufs)
    voice = ("[0:a]highpass=f=70,acompressor=threshold=-22dB:ratio=2:attack=12:release=220:knee=6:makeup=1.4,"
             "equalizer=f=180:t=q:w=1:g=1,equalizer=f=3200:t=q:w=1.4:g=1,treble=g=2:f=9000,deesser=i=0.3")
    if a.music:
        mi = level(a.music, tmp / "music.wav", a.music_lufs, "acompressor=threshold=-28dB:ratio=1.5:attack=400:release=3000:knee=8")
        print(f"stems: voice {vi:.1f} → {a.voice_lufs} LUFS, music {mi:.1f} → {a.music_lufs} LUFS")
        fc = ";".join([voice + ",asplit=3[vo][k1][vs]",
                       "[k1]highpass=f=150,lowpass=f=4500,volume=1.8[key]",
                       # the score leaves the presence band to the voice and dips under it slowly, so it never pumps
                       "[1:a]equalizer=f=2500:t=q:w=1.4:g=-2.5,treble=g=1:f=8000[m0]",
                       "[m0][key]sidechaincompress=threshold=0.03:ratio=2.5:attack=250:release=1800:knee=8:makeup=1,asplit=2[md][ms]",
                       "[vo][md]amix=inputs=2:normalize=0:weights=1 0.95,highpass=f=28,alimiter=limit=0.97:level=false[a]",
                       "[ms]volume=0.95[ms2]"])
        # the processed voice and the ducked score are written too, so the critic can measure voice-over-music during speech
        ff("-y", "-v", "error", "-i", str(tmp / "voice.wav"), "-i", str(tmp / "music.wav"), "-filter_complex", fc,
           "-map", "[a]", "-c:a", "pcm_f32le", str(tmp / "raw.wav"),
           "-map", "[vs]", "-c:a", "pcm_f32le", str(tmp / "voice_in_mix.wav"),
           "-map", "[ms2]", "-c:a", "pcm_f32le", str(tmp / "music_in_mix.wav"))
    else:
        ff("-y", "-v", "error", "-i", str(tmp / "voice.wav"), "-filter_complex", voice + ",alimiter=limit=0.97:level=false[a]", "-map", "[a]",
           "-c:a", "pcm_f32le", str(tmp / "raw.wav"))
    j = loud(tmp / "raw.wav")
    ff("-y", "-v", "error", "-i", str(tmp / "raw.wav"), "-af",
       f"loudnorm=I={a.lufs}:TP=-1.5:LRA=14:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
       f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(out))
    k = loud(out)
    print(f"mix: {float(k['input_i']):.1f} LUFS, true peak {float(k['input_tp']):.1f} dBTP, LRA {float(k['input_lra']):.1f} → {out}")
    if a.video and a.final:
        vd = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.video], capture_output=True, text=True).stdout.strip()
        args = ["-y", "-v", "error", "-i", a.video, "-i", str(out)]
        if a.srt: args += ["-i", a.srt]
        args += ["-map", "0:v", "-map", "1:a"]
        if a.srt: args += ["-map", "2:s", "-c:s", "mov_text", "-metadata:s:s:0", "language=eng"]
        # -t keeps a subtitle track from shortening or lengthening the film
        args += ["-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-t", vd, "-movflags", "+faststart"]
        if a.title: args += ["-metadata", f"title={a.title}"]
        ff(*args, a.final); print("wrote", a.final)


if __name__ == "__main__":
    main()
