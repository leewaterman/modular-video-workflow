"""Join rendered beats with the speaker's voice, a version at a time.
usage: uv run tools/assemble.py working [version ...]   writes working/<version>/edit.mp4, voice.wav, beats.json"""
import json, os, subprocess, sys
wd = sys.argv[1]
beats = {b["id"]: b for b in json.load(open(f"{wd}/beats.json"))}
cl = json.load(open(f"{wd}/rough/cutlists.json"))
vers = sys.argv[2:] or list(cl["versions"])
source = os.environ.get("VIDEO_SOURCE", "raw/source.mp4")
def run(a): subprocess.run(["ffmpeg", "-v", "error", "-y"] + a, check=True)
os.makedirs(f"{wd}/voice", exist_ok=True)
for b in beats.values():       # exact-length voice per beat, slowed 0.1% to match the 23.976 picture
    f = f"{wd}/voice/{b['id']}.wav"
    if os.path.exists(f): continue
    n = b["frames"] / 24; first = b["src"][0] == cl["pieces"][b["piece"]]["segs"][b["seg"]][0] or True
    fx = []
    segs = cl["pieces"][b["piece"]]["segs"]; a0 = segs[b["seg"]][0]
    if abs(b["src"][0] - a0) < 1e-3: fx.append("afade=t=in:d=0.006")
    if b is None: pass
    run(["-ss", f"{b['src'][0]:.4f}", "-t", f"{n:.4f}", "-i", source, "-vn", "-ac", "2", "-ar", "48000",
         "-af", ",".join(fx + ["asetrate=48000/1.001,aresample=48000"]) or "anull", "-c:a", "pcm_s24le", f])
# fade out at the end of each segment (its last beat)
for pid, p in cl["pieces"].items():
    for si in range(len(p["segs"])):
        last = [b for b in beats.values() if b["piece"] == pid and b["seg"] == si][-1]
        f = f"{wd}/voice/{last['id']}.wav"; tmp = f + ".tmp.wav"
        if os.path.exists(f + ".faded"): continue
        d = last["frames"] * 1.001 / 24
        run(["-i", f, "-af", f"afade=t=out:st={d-0.006:.4f}:d=0.006", "-c:a", "pcm_s24le", tmp]); os.replace(tmp, f); open(f + ".faded", "w").close()
for v in vers:
    order = [b["id"] for pid in cl["versions"][v] for b in beats.values() if b["piece"] == pid]
    d = f"{wd}/{v}"; os.makedirs(d, exist_ok=True)
    open(f"{d}/video.txt", "w").write("".join(f"file '{os.path.abspath(wd)}/beats/{i}.mp4'\n" for i in order) + f"file '{os.path.abspath(wd)}/endcard.mp4'\n")
    open(f"{d}/voice.txt", "w").write("".join(f"file '{os.path.abspath(wd)}/voice/{i}.wav'\n" for i in order) + f"file '{os.path.abspath(wd)}/voice/end.wav'\n")
    run(["-f", "concat", "-safe", "0", "-i", f"{d}/voice.txt", "-c", "copy", f"{d}/voice.wav"])
    run(["-f", "concat", "-safe", "0", "-i", f"{d}/video.txt", "-i", f"{d}/voice.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", f"{d}/edit.mp4"])
    t, out = 0.0, []
    for i in order:
        b = beats[i]; dur = b["frames"] * 1.001 / 24
        out.append({"id": i, "start": round(t, 3), "end": round(t + dur, 3), "words": f"{b['kind'].upper()}"
                    + (f" {b['zoom']}x punch-in" if b["kind"] == "speaker" else f": {b['topic']}") + " | " + b["text"]}); t += dur
    out.append({'id': 'end', 'start': round(t, 3), 'end': round(t + 3.003, 3), 'words': 'END CARD'})
    json.dump(out, open(f"{d}/beats.json", "w"), indent=1); print(v, round(t, 2), "s")
