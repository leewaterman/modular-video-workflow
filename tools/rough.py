"""Render rough-cut segments once and join them for each hook version.
usage: uv run tools/rough.py working/rough"""
import json, os, subprocess, sys
d = sys.argv[1]; raw = os.environ.get("VIDEO_SOURCE", "raw/source.mp4")
cl = json.load(open(f"{d}/cutlists.json")); os.makedirs(f"{d}/seg", exist_ok=True)
def run(a): subprocess.run(["ffmpeg", "-v", "error", "-y"] + a, check=True)
segfiles = {}
for pid, p in cl["pieces"].items():
    segfiles[pid] = []
    for i, (a, b) in enumerate(p["segs"]):
        f = f"{d}/seg/{pid}-{i}.mp4"; segfiles[pid].append(f)
        if os.path.exists(f): continue
        n = b - a
        run(["-ss", str(a), "-t", f"{n:.3f}", "-i", raw, "-vf", "scale=1280:720,fps=24000/1001,format=yuv420p",
             "-af", f"afade=t=in:d=0.006,afade=t=out:st={n-0.006:.3f}:d=0.006", "-c:v", "libx264", "-crf", "20",
             "-preset", "fast", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-video_track_timescale", "24000", f])
for v, order in cl["versions"].items():
    lst = f"{d}/{v}.txt"
    open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for p in order for f in segfiles[p]))
    run(["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", f"{d}/rough-{v}.mp4"])
    # beat map for the storyboard: one entry per piece, output times
    t, beats = 0, []
    for p in order:
        L = sum(b - a for a, b in cl["pieces"][p]["segs"])
        beats.append({"id": p, "start": round(t, 2), "end": round(t + L, 2),
                      "words": " ".join(w["w"] for w in cl["pieces"][p]["words"])}); t += L
    json.dump(beats, open(f"{d}/pieces-{v}.json", "w"), indent=1)
    print(v, round(t, 1))
