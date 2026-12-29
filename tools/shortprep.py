"""Prepare the vertical Short's beats from the approved storyboard and cut list.
For each beat: a silent 1080x1920 speaker layer cut from the source (working/hf/assets/<id>.mp4, exact frame
count), and caption chunk timings. For the whole cut: one continuous voice track (working/hf/voice.wav), so beat
joins never touch the audio. Writes working/hf/timing.json for tools/shortbeat.py and tools/shortjoin.py.
usage: VIDEO_SOURCE=raw/<video>.mp4 uv run tools/shortprep.py working/storyboard.json working/rough/cutlists.json working/hf [beat-id ...]"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction

sb_path, cl_path, hf = sys.argv[1:4]; only = set(sys.argv[4:])
source = os.environ["VIDEO_SOURCE"]
FPS = Fraction(30000, 1001)
LEAD = 0.05                      # a caption appears this much before its first word starts
MIN_SHOW = 0.18                  # shortest time a caption chunk stays on screen
beats = json.load(open(sb_path)); cl = json.load(open(cl_path))
os.makedirs(f"{hf}/assets", exist_ok=True)

# the cut as a list of (out_start, src_start, src_end), and a source -> output time map for words
segs, t = [], 0.0
for pid in cl["versions"]["main"]:
    for a, b in cl["pieces"][pid]["segs"]:
        segs.append((t, a, b)); t += b - a
total = t
def out_time(s):
    for o, a, b in segs:
        if a - 1e-6 <= s < b: return o + s - a
    best = min(segs, key=lambda g: min(abs(s - g[1]), abs(s - g[2])))   # word start fell in a removed pause
    return best[0] if s < best[1] else best[0] + best[2] - best[1]
words = [dict(w, o=out_time(w["s"])) for pid in cl["versions"]["main"] for w in cl["pieces"][pid]["words"]]

# frame-quantised beat edges on the output timeline
edges = [round(b["start"] * FPS) for b in beats] + [round(total * FPS)]
edges[0] = 0
timing, wi = [], 0
for k, b in enumerate(beats):
    f0, f1 = edges[k], edges[k + 1]; t0, dur = float(f0 / FPS), float((f1 - f0) / FPS)
    n = len(b["words"].split()); bw = words[wi:wi + n]; wi += n
    assert [w["w"] for w in bw] == b["words"].split(), (b["id"], [w["w"] for w in bw])
    caps, j = [], 0
    for c in b.get("captions", []):
        m = len(c["text"].split())
        caps.append(dict(c, t0=0.0 if j == 0 else max(0.0, bw[j]["o"] - t0 - LEAD))); j += m
    assert j == n, (b["id"], j, n)
    for i, c in enumerate(caps):
        c["t1"] = caps[i + 1]["t0"] if i + 1 < len(caps) else dur
    merged = []                  # a chunk shown under MIN_SHOW s would only flash: it joins the next chunk
    for c in caps:
        if merged and merged[-1]["t1"] - merged[-1]["t0"] < MIN_SHOW:
            p = merged.pop(); key = p.get("key") or c.get("key")
            c = dict(c, text=p["text"] + " " + c["text"], t0=p["t0"], key=key,
                     color=c["color"] if c.get("key") or c.get("all") else p["color"], all=c.get("all") and p.get("all"))
        merged.append(c)
    if len(merged) > 1 and merged[-1]["t1"] - merged[-1]["t0"] < MIN_SHOW:
        p = merged.pop(-2); c = merged.pop()
        merged.append(dict(c, text=p["text"] + " " + c["text"], t0=p["t0"], key=p.get("key") or c.get("key")))
    caps = merged
    timing.append({"id": b["id"], "start": t0, "frames": f1 - f0, "dur": dur, "words": b["words"],
                   "crop": b["shot"]["crop"], "captions": caps, "title": b.get("title"), "graphic": b.get("graphic"), "tag": b.get("tag"),
                   "screen": b.get("screen", "")})
assert wi == len(words)
json.dump({"fps": "30000/1001", "total_frames": edges[-1], "beats": timing}, open(f"{hf}/timing.json", "w"), indent=1)

def speaker(b):
    """Concatenate the source ranges under this beat, resample to 29.97 on the output timeline, crop, scale."""
    if only and b["id"] not in only: return
    t0, t1 = b["start"], b["start"] + b["dur"]
    parts = [(max(a, a + t0 - o), min(bb, a + t1 - o)) for o, a, bb in segs if o < t1 and o + bb - a > t0]
    args, chains = [], []
    for i, (a, bb) in enumerate(parts):
        args += ["-ss", f"{a:.4f}", "-t", f"{bb - a + 0.1:.4f}", "-i", source]
        chains.append(f"[{i}:v]trim=duration={bb - a:.4f},setpts=PTS-STARTPTS[v{i}]")
    x, y, w, h = b["crop"]
    fc = ";".join(chains) + ";" + "".join(f"[v{i}]" for i in range(len(parts))) + \
         f"concat=n={len(parts)}:v=1:a=0,fps=30000/1001,crop={w}:{h}:{x}:{y},scale=1080:1920:flags=lanczos," \
         f"setsar=1,tpad=stop_mode=clone:stop_duration=1,trim=end_frame={b['frames']}[out]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args, "-filter_complex", fc, "-map", "[out]", "-an",
                    "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-g", "30", "-pix_fmt", "yuv420p", "-r", "30000/1001",
                    f"{hf}/assets/{b['id']}.mp4"], check=True)
    print(b["id"], end=" ", flush=True)

with ThreadPoolExecutor(4) as ex: list(ex.map(speaker, timing))
print()

# one voice track for the whole cut: each source range with 6 ms fades, joined, padded/trimmed to the picture
args, chains = [], []
for i, (o, a, b) in enumerate(segs):
    n = b - a
    args += ["-ss", f"{a:.4f}", "-t", f"{n + 0.1:.4f}", "-i", source]
    chains.append(f"[{i}:a]atrim=duration={n:.4f},asetpts=PTS-STARTPTS,aresample=48000,"
                  f"afade=t=in:d=0.006,afade=t=out:st={n - 0.006:.4f}:d=0.006[a{i}]")
fc = ";".join(chains) + ";" + "".join(f"[a{i}]" for i in range(len(segs))) + \
     f"concat=n={len(segs)}:v=0:a=1,apad,atrim=duration={float(edges[-1] / FPS):.6f}[out]"
subprocess.run(["ffmpeg", "-v", "error", "-y", *args, "-filter_complex", fc, "-map", "[out]", "-ac", "2",
                "-ar", "48000", "-c:a", "pcm_s24le", f"{hf}/voice.wav"], check=True)
print(len(timing), "beats,", edges[-1], "frames,", round(float(edges[-1] / FPS), 3), "s")
