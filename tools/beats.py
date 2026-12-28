"""Split the cut pieces into beats (about 3 s, at phrase edges) and plan what is on screen.
usage: uv run tools/beats.py working/rough working/beats.json"""
import json, re, sys
d, out = sys.argv[1:3]
cl = json.load(open(f"{d}/cutlists.json"))
FPS = 24
# Example keyword -> stock topic (first match wins). Adapt the list to the recording.
TOPICS = [("plan", "compass-map"), ("support", "helping-hands"), ("growth", "sapling-growing"),
          ("challenge", "storm-clouds"), ("achievement", "trophy-podium")]
def topic(text):
    t = text.lower()
    for k, v in TOPICS:
        if re.search(rf"\b{re.escape(k)}\b", t): return v
    return None
beats = []
for pid, p in cl["pieces"].items():
    ws = p["words"]
    for si, (a, b) in enumerate(p["segs"]):
        sw = [w for w in ws if a - 0.2 <= w["s"] < b - 0.02]
        # split a span at phrase edges: >= 2.4 s and the word ends a phrase, or >= 3.8 s anywhere (largest gap)
        chunks, cur = [], []
        for i, w in enumerate(sw):
            cur.append(w); dur = w["e"] - cur[0]["s"]
            nxt = sw[i + 1]["s"] - w["e"] if i + 1 < len(sw) else 9
            if i + 1 == len(sw): chunks.append(cur); break
            if (dur >= 2.4 and (re.search(r"[,.?!]$", w["w"]) or nxt > 0.18)) or dur >= 3.8: chunks.append(cur); cur = []
        if len(chunks) > 1 and chunks[-1][-1]["e"] - chunks[-1][0]["s"] < 1.0:    # no orphan under 1 s
            last = chunks.pop(); chunks[-1] += last
        # every beat is a whole number of frames long and starts on the frame grid of its segment, so
        # beats tile the segment exactly and the voice cut from them stays in step with the picture
        edges = [0] + [round((ch[0]["s"] - 0.03 - a) * FPS) for ch in chunks[1:]] + [round((b - a) * FPS)]
        for ci, ch in enumerate(chunks):
            fr = edges[ci + 1] - edges[ci]
            beats.append({"piece": pid, "seg": si, "src": [round(a + edges[ci] / FPS, 4), round(a + edges[ci + 1] / FPS, 4)],
                          "frames": fr, "words": [dict(w, w=w["w"]) for w in ch]})
t = 0.0
for i, b in enumerate(beats):
    b.update(id=f"b{i+1:02d}", start=round(t, 4)); t += b["frames"] / FPS
    b["text"] = " ".join(w["w"] for w in b["words"])
# visuals: cutaway on beats with a topic, never the first beat of a part (the face opens each part), not two in a row, ~1 in 3
n_cut = 0
for i, b in enumerate(beats):
    b["topic"] = topic(b["text"]); b["kind"] = "speaker"; b["zoom"] = 1.5 if i % 2 == 0 else 2.0
    first = i == 0 or beats[i-1]["piece"] != b["piece"]
    prev_cut = i > 0 and beats[i-1]["kind"] == "cutaway"
    if b["topic"] and not first and not prev_cut and b["frames"] / FPS >= 1.8 and (i % 3 != 0):
        b["kind"] = "cutaway"; n_cut += 1
STOCK = json.load(open("tools/stock.json")); used = {}
FILL = ["light-rays", "mountain-sunrise", "sapling-growing"]; since = 0; fi = 0
for i, b in enumerate(beats):          # a calm filler cutaway when four speaker beats ran in a row
    since = 0 if b["kind"] == "cutaway" else since + 1
    first = i == 0 or beats[i-1]["piece"] != b["piece"]
    if b["kind"] == "speaker" and since >= 4 and not first and b["frames"] / FPS >= 2.0 and i < len(beats) - 1:
        b["kind"] = "cutaway"; b["topic"] = FILL[fi % len(FILL)]; fi += 1; since = 0
for b in beats:
    if b["kind"] == "cutaway":
        lst = STOCK[b["topic"]]; n = used.get(b["topic"], 0); used[b["topic"]] = n + 1
        b["clip"] = lst[n % len(lst)]
json.dump(beats, open(out, "w"), indent=1)
print(len(beats), "beats,", n_cut, "cutaways, total", round(t, 2), "s; mean beat", round(t / len(beats), 2))
from collections import Counter; print(Counter(b['topic'] for b in beats if b['kind'] == 'cutaway'), sum(b['kind']=='cutaway' for b in beats), 'cutaways')
