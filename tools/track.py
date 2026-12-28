"""Follow the speaker: per beat, sample a locked-off 4K camera 4x a second to estimate head position.
Writes x/y keyframes (source pixels, 3840x2160) of the head top into working/track.json.
usage: uv run tools/track.py working/beats.json working/track.json"""
import json, os, subprocess, sys
import numpy as np
beats = json.load(open(sys.argv[1])); W, H = 480, 270
source = os.environ.get("VIDEO_SOURCE", "raw/source.mp4")
res = {}
for b in beats:
    a, e = b["src"]; n = e - a
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a), "-t", f"{n:.3f}", "-i", source, "-an",
        "-vf", f"fps=4,scale={W}:{H},format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)
    pts = []
    for f in fr:
        reg = f[int(.04*H):int(.62*H), int(.24*W):int(.90*W)] > 80          # example search region and brightness threshold
        rows = reg.sum(1); ys = np.where(rows >= 5)[0]
        if len(ys) == 0: pts.append(pts[-1] if pts else (0.55*W, 0.2*H)); continue
        y0 = ys[0]; band = reg[y0:y0 + 30]; xs = np.where(band)[1]
        pts.append((float(xs.mean() + .24*W), float(y0 + .04*H)))
    p = np.array(pts)
    k = min(len(p), 5)                                                       # median then moving average = steady follow
    from numpy.lib.stride_tricks import sliding_window_view as sw
    if len(p) >= 3:
        pad = np.pad(p, ((1, 1), (0, 0)), mode="edge"); p = np.median(sw(pad, 3, axis=0), axis=-1)
        pad = np.pad(p, ((1, 1), (0, 0)), mode="edge"); p = sw(pad, 3, axis=0).mean(-1)
    res[b["id"]] = [[round(i / 4, 2), round(float(x) * 3840 / W), round(float(y) * 2160 / H)] for i, (x, y) in enumerate(p)]
json.dump(res, open(sys.argv[2], "w"))
print(len(res), "beats tracked")
