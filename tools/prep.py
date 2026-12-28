"""Prepare each beat's picture layers with ffmpeg: a 1080x608 band (the speaker punched in 1.5x-2x and tracked,
or a stock cutaway) and a 1080x1920 blurred, darkened fill of the same shot.
usage: uv run tools/prep.py working/beats.json working/track.json working/hf/assets/beats [beat-id ...]"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
beats = json.load(open(sys.argv[1])); trk = json.load(open(sys.argv[2])); out = sys.argv[3]; only = sys.argv[4:]
os.makedirs(out, exist_ok=True)
source = os.environ.get("VIDEO_SOURCE", "raw/source.mp4")
FPS = "24"; BW, BH = 1080, 608
def clip_path(cid):
    import glob
    return glob.glob(f"working/stock/clips/{cid}.mp4")[0]
def lerp_expr(pts):          # piecewise-linear in t, flat before the first and after the last point
    e = f"{pts[-1][1]:.1f}"
    for (t0, v0), (t1, v1) in reversed(list(zip(pts, pts[1:]))):
        e = f"if(lt(t,{t1:.2f}),{v0:.1f}+({v1-v0:.1f})*(t-{t0:.2f})/{max(t1-t0,.01):.2f},{e})"
    return e
def run(b):
    bid = b["id"]; dur = b["frames"] / 24; a = b["src"][0]
    if only and bid not in only: return
    band, fill = f"{out}/{bid}-band.mp4", f"{out}/{bid}-fill.mp4"
    enc = ["-an", "-r", FPS, "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p"]
    dark = "gblur=sigma=5,eq=brightness=-0.28:saturation=0.7,scale=1080:1920:flags=bilinear"
    if b["kind"] == "speaker":
        z = b["zoom"]; W = 3840 / z; H = W * BH / BW
        p = trk[bid]; step = [q for q in p if q[0] % 0.5 == 0] or p
        if step[-1][0] < p[-1][0]: step.append(p[-1])
        xs = [(q[0], min(max(q[1] - W / 2, 0), 3840 - W)) for q in step]
        ys = [(q[0], min(max(q[2] - 0.20 * H, 0), 2160 - H)) for q in step]
        cx = sum(q[1] for q in p) / len(p); fx = min(max(cx - 607.5, 0), 3840 - 1215)
        fc = (f"[0:v]fps=24,split=2[a][b];[a]crop={W:.0f}:{H:.0f}:'{lerp_expr(xs)}':'{lerp_expr(ys)}',scale={BW}:{BH}:flags=lanczos[band];"
              f"[b]crop=1215:2160:{fx:.0f}:0,scale=270:480,{dark}[fill]")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.4f}", "-t", f"{dur:.4f}", "-i", source, "-filter_complex", fc,
                        "-map", "[band]", *enc, band, "-map", "[fill]", *enc, fill], check=True)
    else:
        n = b.get("n", 0); ss = 0.3 + 3.5 * n
        fc = (f"[0:v]fps=24,split=2[a][b];[a]scale={BW}:{BH}:force_original_aspect_ratio=increase,crop={BW}:{BH}[band];"
              f"[b]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,{dark}[fill]")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-ss", f"{ss:.2f}", "-t", f"{dur:.4f}", "-i", clip_path(b["clip"]),
                        "-filter_complex", fc, "-map", "[band]", *enc, band, "-map", "[fill]", *enc, fill], check=True)
    print(bid, end=" ", flush=True)
cnt = {}
for b in beats:
    if b["kind"] == "cutaway": b["n"] = cnt.get(b["clip"], 0); cnt[b["clip"]] = b["n"] + 1
with ThreadPoolExecutor(4) as ex: list(ex.map(run, beats))
print()
