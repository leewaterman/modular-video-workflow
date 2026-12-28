"""Mix voice + music bed + a few sound effects into working/<version>/mixed.mp4 (picture copied from edit.mp4).
usage: uv run tools/mix.py working <version> <music.mp3> [out.mp4]"""
import json, subprocess, sys
wd, v, music = sys.argv[1:4]; out = sys.argv[4] if len(sys.argv) > 4 else f"{wd}/{v}/mixed.mp4"
VOICE_LUFS, MUSIC_UNDER = -15.0, 18.0  # Use your measured voice loudness in place of this example value.
beats = {b["id"]: b for b in json.load(open(f"{wd}/beats.json"))}
plan = json.load(open(f"{wd}/{v}/beats.json"))
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"{wd}/{v}/edit.mp4"], capture_output=True, text=True).stdout)
# word windows on the output timeline: an effect may not overlap speech
speech = []
for p in plan:
    if p["id"] == "end": continue
    b = beats[p["id"]]
    for w in b["words"]: speech.append(((p["start"] + max(0, w["s"] - b["src"][0]) * 1.001), p["start"] + (w["e"] - b["src"][0]) * 1.001))
def free(t0, t1): return not any(s < t1 and e > t0 for s, e in speech)
fx = []   # (time, file, gain_dB)
SW = 0.17                                          # the effect is trimmed to this length so it fits a gap between words
for p in plan:
    if p["id"] == "end" or beats[p["id"]]["kind"] != "cutaway": continue
    for off in (-0.40, -0.35, -0.30, -0.25, -0.20, -0.15, -0.10, -0.05, 0.0):               # slide the whoosh back until it sits in a gap
        t = p["start"] + off
        if t > 0 and free(t, t + SW): fx.append((t, "working/sfx/swipe-hand.wav", -19.5)); break
end = [p for p in plan if p["id"] == "end"][0]
fx.append((end["start"] + 0.45, "working/sfx/success-done.wav", -17.5))      # a soft chime as the subscribe button lands
print(len(fx), "effects;", sum(1 for t, *_ in fx if t < 30), "in the first 30 s")
ins = ["-i", f"{wd}/{v}/edit.mp4", "-stream_loop", "-1", "-i", music]
for t, f, g in fx: ins += ["-i", f]
fc = [f"[0:a]asplit=2[vo][vsc]",
      f"[1:a]atrim=0:{dur+3:.2f},asetpts=PTS-STARTPTS,aresample=48000,loudnorm=I={VOICE_LUFS-MUSIC_UNDER}:TP=-6:LRA=7,afade=t=in:d=0.5,afade=t=out:st={dur-2.5:.2f}:d=2.5,atrim=0:{dur:.3f}[m0]",
      "[m0][vsc]sidechaincompress=threshold=0.04:ratio=3:attack=15:release=350[m]"]
labels = ["[vo]", "[m]"]
for k, (t, f, g) in enumerate(fx):
    fc.append(f"[{k+2}:a]aresample=48000,aformat=channel_layouts=stereo,volume={g}dB,atrim=0:{(0.17 if "swipe" in f else 9):.2f},afade=t=out:st={(0.12 if "swipe" in f else 8):.2f}:d=0.05,adelay={int(t*1000)}:all=1[s{k}]"); labels.append(f"[s{k}]")
fc.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=first,alimiter=limit=0.84:level=disabled[mx]")
subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[mx]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-t", f"{dur:.3f}", "-movflags", "+faststart", out], check=True)
print(out)
