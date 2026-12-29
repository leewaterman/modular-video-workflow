"""Extract the frames a fresh reviewer checks for each rendered beat (rule 3): first, middle, last, and one frame
inside each caption chunk, with EXPECTED.txt describing what each frame should show.
usage: uv run tools/reviewframes.py working/hf/timing.json working/beats working/review-frames [beat-id ...]"""
import json, os, subprocess, sys
tp, beats_dir, root = sys.argv[1:4]; only = set(sys.argv[4:])
FRAME = 1001 / 30000
for b in json.load(open(tp))["beats"]:
    if only and b["id"] not in only: continue
    od = f"{root}/{b['id']}"; os.makedirs(od, exist_ok=True)
    for f in os.listdir(od): os.remove(f"{od}/{f}")
    dur = b["dur"]; shots = [("first", 0.0), ("middle", dur / 2), ("last", (b["frames"] - 1) * FRAME)]
    if not b.get("title"):          # inside each chunk: after the 0.14 s pop has settled, never past its midpoint
        shots += [(f"cap{i:02d}", c["t0"] + min(0.17, (c["t1"] - c["t0"]) / 2)) for i, c in enumerate(b["captions"])]
    at = lambda t: next((c for c in b["captions"] if c["t0"] <= t < c["t1"]), None)
    lines = [f"Beat {b['id']} ({dur:.2f} s). Spoken words: {b['words']}", f"Planned on screen: {b['screen']}"]
    if b.get("title"):
        lines.append("Title card text (white rounded box, black heavy text, centred low over the chest): "
                     + " / ".join(b["title"]["lines"]) + ". It is on screen from the first frame. No word captions in this beat.")
    if b.get("tag"):
        lines.append(f"Reference tag '{b['tag']['text']}' in a small white rounded box, centred just above the captions, "
                     "on screen in every frame of this beat" + (" (it pops in by scale at the start)." if b["tag"].get("in") else "."))
    if b.get("graphic"):
        g = b["graphic"]
        lines.append(f"Full-screen navy graphic: small grey '{g['from']}' at top, gold down arrow, big glowing '{g['to']}' "
                     "(glow is intended). Word captions still run over it.")
    for name, t in sorted(shots, key=lambda s: s[1]):
        fn = f"{od}/{name}-t{t:.3f}.png"
        n = min(int(t / FRAME + 1e-6), b["frames"] - 1)   # the frame on screen at t, picked by number (an -ss seek
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{beats_dir}/{b['id']}.mp4", "-vf",   # near the end can
                        f"select=eq(n\\,{n}),scale=720:1280", "-frames:v", "1", "-fps_mode", "passthrough", fn],  # write nothing)
                       check=True)
        if not os.path.exists(fn): sys.exit(f"frame {n} of {b['id']} was not extracted")
        c = at(t)
        if b.get("title"): e = "title card only, no caption"
        elif c:
            e = f"caption '{c['text'].upper()}'" + (f", with '{(c.get('key') or c['text']).upper()}' in {c['color']}"
                                                   if c["color"] != "white" else ", all white")
        else: e = "no caption"
        lines.append(f"{os.path.basename(fn)}: expect {e}")
    open(f"{od}/EXPECTED.txt", "w").write("\n".join(lines) + "\n")
    print(b["id"], end=" ")
print()
