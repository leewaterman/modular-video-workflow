"""Build tightened, audio-snapped cut lists with optional alternate openers.
usage: uv run tools/cutlist.py <cut-list.txt> <words.json> <source.mp4> <outdir> [opening-piece ...]"""
import json, re, subprocess, sys
import numpy as np
cl, wj, raw, out = sys.argv[1:5]
GAP = 0.30           # rule 7: dead air between words capped at 0.30 s
KEEP = 0.14          # silence kept each side of a removed gap -> 0.24 s pause
def t(s):
    m, r = s.split(":"); return int(m) * 60 + float(r)
pieces = []
for line in open(cl):
    m = re.match(r"(\w+)\s+src (\d+:\d+\.\d)-(\d+:\d+\.\d)", line)
    if m: pieces.append((m[1], t(m[2]), t(m[3])))
order = [p for p, _, _ in pieces]
openers = sys.argv[5:]
for first in openers:
    if first not in order:
        sys.exit(f"Unknown opening piece: {first}")
words = [w for s in json.load(open(wj))["segments"] for w in s["words"]]
# audio energy (mono 16 kHz) for snapping cut points to quiet frames
def energy(a, b):
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a), "-t", str(b - a), "-i", raw, "-vn", "-ac", "1",
                        "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(p, dtype="<f4")
def snap(x, lo, hi):
    """move cut point x to the quietest 10 ms frame in [lo, hi]"""
    a = energy(lo, hi); n = len(a) // 160
    if n < 2: return x
    r = np.sqrt((a[:n*160].reshape(n, 160) ** 2).mean(1))
    return lo + (int(np.argmin(r)) + .5) * 0.01
res = {}
def db_frames(a, b):
    x = energy(a, b); n = len(x) // 160
    return 20 * np.log10(np.sqrt((x[:n*160].reshape(n, 160) ** 2).mean(1)) + 1e-9)
QUIET = -42.0        # dB; below this a 10 ms frame counts as silence
for pid, a, b in pieces:
    base = a - 1.0
    db = db_frames(base, b + 1.0)
    QUIET = float(np.percentile(db, 5)) + 7.0     # adaptive: room noise floor + 7 dB
    T = lambda x: int(round((x - base) * 100))      # time -> frame index
    ws = [w for w in words if w["s"] >= a - 0.08 and w["e"] <= b + 0.08]
    segs, cur = [], [ws[0]["s"], ws[0]["e"]]
    for p, q in zip(ws, ws[1:]):
        g = q["s"] - p["e"]
        if g > GAP:
            # remove the middle of the gap, leaving ~0.28 s; each cut lands on the quietest frame within 40 ms
            def pick(c):                      # quietest frame within 40 ms; if still loud, within 150 ms
                for w in (4, 15):
                    k = c - w + int(np.argmin(db[c-w:c+w+1]))
                    if db[k] < -30: return k
                return k
            c0, c1 = pick(T(p["e"] + KEEP)), pick(T(q["s"] - KEEP))
            if c1 > c0:
                cur[1] = c0 / 100 + base; segs.append(cur); cur = [c1 / 100 + base, q["e"]]; continue
        cur[1] = q["e"]
    segs.append(cur)
    # outer edges: the quietest 10 ms frame just before the first word and just after the last
    k0 = T(segs[0][0]); r = db[k0-25:k0+2]; segs[0][0] = (k0 - 25 + int(np.argmin(r))) / 100 + base
    k1 = T(segs[-1][1]); r = db[k1-2:k1+30]; segs[-1][1] = (k1 - 2 + int(np.argmin(r))) / 100 + base + 0.03
    res[pid] = {"segs": [[round(x, 3), round(y, 3)] for x, y in segs],
                "words": [{"w": w["w"].strip(), "s": w["s"], "e": w["e"]} for w in ws]}
versions = {"main": order}
for first in openers:
    versions[f"open-{first}"] = [first] + [p for p in order if p != first]
json.dump({"pieces": res, "versions": versions}, open(f"{out}/cutlists.json", "w"), indent=1)
for v, o in versions.items():
    print(v, round(sum(g[1]-g[0] for p in o for g in res[p]["segs"]), 1), "s speech")
