"""Write one HyperFrames composition per beat from template/beat.html.
usage: uv run tools/hfbeat.py working/beats.json working/hf"""
import html, json, re, sys
beats = json.load(open(sys.argv[1])); hf = sys.argv[2]
cfg = {"name": "Speaker Name", "kicker": "Your <b>key</b> message", "headline": "Your headline"}
# Example caption highlights. Adapt the list to the recording.
KEY = set("plan focus practice progress learn change support help grow growth choose start finish step".split())
tpl = open("template/beat.html").read()
for b in beats:
    dur = b["frames"] / 24
    ws, tw = [], []
    spans = []          # (start, end, text) per caption; words shorter than 0.12 s ride with the next word so none flashes by
    carry = ""
    for i, w in enumerate(b["words"]):
        t0 = 0.0 if i == 0 else max(0.0, w["s"] - b["src"][0])
        t1 = dur if i == len(b["words"]) - 1 else max(0.0, b["words"][i+1]["s"] - b["src"][0])
        if t1 - t0 < 0.05 and not carry and i < len(b["words"]) - 1: carry = w["w"].strip(); continue
        txt = (carry + " " + w["w"].strip()).strip(); carry = ""
        if t1 - t0 < 0.12 and spans: spans[-1] = (spans[-1][0], t1, spans[-1][2]); continue
        spans.append((t0, t1, txt))
    merged = []
    for t0, t1, txt in spans:
        if merged and t1 - t0 < 0.12: merged[-1] = (merged[-1][0], t1, merged[-1][2]); continue
        merged.append((t0, t1, txt))
    for i, (t0, t1, txt) in enumerate(merged):
        bare = [re.sub(r"[^a-z']", "", x.lower()) for x in txt.split()]
        cls = "w key" if any(x in KEY for x in bare) else "w"
        wid = f"w{i}"
        size = min(150, int(960 / (0.74 * max(len(txt), 1))))
        ws.append(f'    <div id="{wid}" class="clip {cls}" style="font-size:{size}px" data-start="{t0:.3f}" data-duration="{t1-t0:.3f}" data-track-index="2">{html.escape(txt)}</div>')
        tw.append(f'  tl.fromTo("#{wid}", {{ scale: .86, y: 10 }}, {{ scale: 1, y: 0, duration: .09, ease: "back.out(2.2)" }}, {t0:.3f});')
    if b["kind"] == "cutaway":
        tw.append(f'  tl.fromTo("#band", {{ scale: 1 }}, {{ scale: 1.07, duration: {dur:.3f}, ease: "none" }}, 0);')
    out = (tpl.replace("@@DUR@@", f"{dur:.4f}").replace("@@ID@@", b["id"]).replace("@@NAME@@", html.escape(cfg["name"]))
              .replace("@@KICKER@@", cfg["kicker"]).replace("@@HEADLINE@@", html.escape(cfg["headline"]))
              .replace("@@WORDS@@", "\n".join(ws)).replace("@@TWEENS@@", "\n".join(tw)))
    open(f"{hf}/{b['id']}.html", "w").write(out)
print(len(beats), "compositions")
