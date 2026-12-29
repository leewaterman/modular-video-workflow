"""Mix the Short's voice with a music bed and a few sound effects, from working/shorts/<short>/mix.json.
Levels are set from the measured voice loudness: music and each effect sit "under" LU below it (rule 4: effects 18-26).
Each effect starts in a pause and is faded to silence by "until" (the next word's start), so it never covers a word.
The picture is copied from the edit.
usage: uv run tools/shortmix.py working/shorts/<short>/mix.json
mix.json: {"video": "working/edit.mp4", "voice": "working/hf/voice.wav", "out": "working/mixed.mp4",
           "music": {"file", "start", "under", "fade_in", "fade_out"},
           "effects": [{"file", "at", "until", "under", "why"}]}"""
import json, re, subprocess, sys

cfg = json.load(open(sys.argv[1]))


def lufs(path, extra=()):
    r = subprocess.run(["ffmpeg", "-nostats", *extra, "-i", path, "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])


def dur(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                                capture_output=True, text=True).stdout)


D = dur(cfg["video"]); V = lufs(cfg["voice"])
m = cfg["music"]
M = lufs(m["file"], ["-ss", str(m["start"]), "-t", f"{D:.3f}"])
ins = ["-i", cfg["video"], "-i", cfg["voice"], "-ss", str(m["start"]), "-t", f"{D + 0.5:.3f}", "-i", m["file"]]
fc = ["[1:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[vo][vsc]",
      f"[2:a]aresample=48000,aformat=channel_layouts=stereo,volume={V - m['under'] - M:.2f}dB,"
      f"afade=t=in:d={m['fade_in']},afade=t=out:st={D - m['fade_out']:.3f}:d={m['fade_out']},atrim=0:{D:.3f}[m0]",
      # duck the bed a little more while he speaks, so words stay clear
      "[m0][vsc]sidechaincompress=threshold=0.03:ratio=2.5:attack=20:release=300[m]"]
labels = ["[vo]", "[m]"]
report = [f"voice {V:.1f} LUFS; music {m['file'].split('/')[-1]} from {m['start']} s at {V - m['under']:.1f} LUFS ({m['under']} LU under)"]
for k, e in enumerate(cfg["effects"]):
    assert 18 <= e["under"] <= 26, f"rule 4: effect {e['file']} must sit 18-26 LU under the voice"
    E = lufs(e["file"]); length = e["until"] - e["at"]
    fade = min(0.12, length / 2)
    fc.append(f"[{k + 3}:a]aresample=48000,aformat=channel_layouts=stereo,volume={V - e['under'] - E:.2f}dB,"
              f"atrim=0:{length:.3f},afade=t=out:st={length - fade:.3f}:d={fade:.3f},adelay={int(round(e['at'] * 1000))}:all=1[s{k}]")
    ins += ["-i", e["file"]]; labels.append(f"[s{k}]")
    report.append(f"{e['at']:.2f}-{e['until']:.2f} s {e['file'].split('/')[-1]} at {e['under']} LU under ({e.get('why', '')})")
fc.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=first,atrim=0:{D:.3f}[mx]")
stem = cfg["out"].rsplit(".", 1)[0] + "-premaster.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[mx]",
                "-c:a", "pcm_s24le", "-ar", "48000", stem], check=True)
# master: one gain to the target loudness, then a true-peak limiter (the mix is measured, not guessed)
TARGET = cfg.get("master_lufs", -14.0); g = TARGET - lufs(stem)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", cfg["video"], "-i", stem, "-filter_complex",
                f"[1:a]volume={g:.2f}dB,aresample=192000,alimiter=limit=0.84:attack=1:release=60:level=disabled,aresample=48000[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                "-movflags", "+faststart", cfg["out"]], check=True)
report.append(f"master: +{g:.1f} dB to {TARGET} LUFS, limiter at -1.5 dBFS (4x oversampled)")
print("\n".join(report)); print(cfg["out"], f"{D:.3f} s")
