"""Build tightened, audio-snapped cut lists with optional alternate openers.
usage: uv run tools/cutlist.py <cut-list.txt> <words.json> <source.mp4> <outdir> [opening-piece ...]"""
import json, re, subprocess, sys
import numpy as np
cl, wj, raw, out = sys.argv[1:5]
GAP = 0.30           # rule 7: dead air between words capped at 0.30 s
KEEP = 0.14          # silence kept each side of a removed gap -> 0.24 s pause
SIL_DB = -40.0       # dBFS RMS per 10 ms frame; below this counts as dead air in the audio pass
SIL_KEEP = 0.12      # silence kept each side of a pause the audio pass shortens -> 0.24 s
def t(s):
    m, r = s.split(":"); return int(m) * 60 + float(r)
pieces = []
for line in open(cl):
    m = re.match(r"(\w+)\s+src (\d+:\d+\.\d)-(\d+:\d+\.\d)", line)
    if m: pieces.append((m[1], t(m[2]), t(m[3])))
    elif line.strip(): sys.exit(f"Cannot parse cut-list line (want '<id> src m:ss.s-m:ss.s ...', id letters/digits/_): {line.strip()}")
if not pieces:
    sys.exit(f"No pieces found in {cl}")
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
    # outer edges: the speech edge is where 0.15 s of real silence begins (after the last word) or ends
    # (before the first). Quietest-frame snapping alone can land in a stop closure, e.g. between the
    # "t" and "s" of "minutes", and clip the release. Fall back to the quietest frame if none is found.
    HOLD = 15
    def silent(i): return bool((db[i:i + HOLD] < SIL_DB).all())
    k0 = T(segs[0][0]); hit = [i for i in range(k0 + 2, k0 - 60, -1) if i >= HOLD and silent(i - HOLD)]
    if hit: segs[0][0] = (hit[0] - 4) / 100 + base       # keep 40 ms of the silence as lead-in
    else: r = db[k0-25:k0+2]; segs[0][0] = (k0 - 25 + int(np.argmin(r))) / 100 + base
    k1 = T(segs[-1][1]); hit = [i for i in range(k1 - 2, k1 + 60) if silent(i)]
    if hit: segs[-1][1] = (hit[0] + 6) / 100 + base      # keep 60 ms of the silence as tail
    else: r = db[k1-2:k1+30]; segs[-1][1] = (k1 - 2 + int(np.argmin(r))) / 100 + base + 0.03
    # second pass on the audio itself: word timestamps often stretch a word over the pause next to it,
    # so any silent run (below SIL_DB) longer than GAP in the kept audio is cut down to 2 x SIL_KEEP
    # silence is measured on the kept frames as they will play, so a pause split across a join counts whole
    edge0 = {T(x): x for x, _ in segs}; edge1 = {T(y): y for _, y in segs}   # exact edges to keep
    kept = np.concatenate([np.arange(T(x), T(y)) for x, y in segs])
    quiet = db[kept] < SIL_DB; drop = np.zeros(len(kept), bool); k, n = 0, int(SIL_KEEP * 100)
    while k < len(quiet):
        if not quiet[k]: k += 1; continue
        j = k
        while j < len(quiet) and quiet[j]: j += 1
        if (j - k) / 100 > GAP and k > 0 and j < len(quiet):        # interior pauses only; edges were set above
            drop[k + n:j - n] = True
        k = j
    keep = kept[~drop]; segs = []
    for f in keep:                                                  # regroup kept frames into source ranges
        if segs and f == segs[-1][1]: segs[-1][1] = f + 1
        else: segs.append([f, f + 1])
    segs = [[edge0.get(a, a / 100 + base), edge1.get(b, b / 100 + base)] for a, b in segs]
    res[pid] = {"segs": [[round(x, 3), round(y, 3)] for x, y in segs],
                "words": [{"w": w["w"].strip(), "s": w["s"], "e": w["e"]} for w in ws]}
versions = {"main": order}
for first in openers:
    versions[f"open-{first}"] = [first] + [p for p in order if p != first]
json.dump({"pieces": res, "versions": versions}, open(f"{out}/cutlists.json", "w"), indent=1)
for v, o in versions.items():
    print(v, round(sum(g[1]-g[0] for p in o for g in res[p]["segs"]), 1), "s speech")
