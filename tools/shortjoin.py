"""Join the rendered beats with the continuous voice track into working/edit.mp4 and write its beat map.
usage: uv run tools/shortjoin.py working/hf working/beats working/edit.mp4 working/edit-beats.json"""
import json, os, subprocess, sys
hf, beats_dir, out, map_path = sys.argv[1:5]
T = json.load(open(f"{hf}/timing.json"))
lst = f"{hf}/join.txt"
open(lst, "w").write("".join(f"file '{os.path.abspath(beats_dir)}/{b['id']}.mp4'\n" for b in T["beats"]))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", f"{hf}/voice.wav",
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                "-movflags", "+faststart", out], check=True)
rows, f = [], 0
for b in T["beats"]:          # beat edges from frame counts, so the map matches the joined picture exactly
    s, e = f * 1001 / 30000, (f + b["frames"]) * 1001 / 30000; f += b["frames"]
    rows.append({"id": b["id"], "start": round(s, 3), "end": round(e, 3), "words": b["words"], "screen": b["screen"]})
json.dump(rows, open(map_path, "w"), indent=1)
print(out, f, "frames,", round(f * 1001 / 30000, 3), "s")
