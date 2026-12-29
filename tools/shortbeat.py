"""Write one HyperFrames composition per beat for the vertical Short, in the caption style of
references/caption-style.md: full-frame speaker, 1-2 word pop captions (white heavy caps, black outline, key word in
colour), an optional opening title card, an optional reference tag and an optional full-screen arrow graphic.
usage: uv run tools/shortbeat.py working/hf [beat-id ...]      (reads working/hf/timing.json from tools/shortprep.py)"""
import html, json, os, shutil, sys
from PIL import ImageFont

hf = sys.argv[1]; only = set(sys.argv[2:])
T = json.load(open(f"{hf}/timing.json"))
os.makedirs(f"{hf}/assets/fonts", exist_ok=True)
for f in ("LuckiestGuy-Regular.ttf", "Montserrat-Variable.ttf"):
    shutil.copy(f"template/fonts/{f}", f"{hf}/assets/fonts/{f}")
shutil.copy("node_modules/gsap/dist/gsap.min.js", f"{hf}/assets/gsap.min.js")

CAP_SIZE, CAP_MAX_W, STROKE = 112, 980, 12
MEASURE = ImageFont.truetype("template/fonts/LuckiestGuy-Regular.ttf", CAP_SIZE)
COLORS = {"white": "#FFFFFF", "cyan": "#02E7F4", "red": "#FC013D"}


def cap_size(text):
    """Largest size up to CAP_SIZE at which the outlined chunk fits CAP_MAX_W."""
    w = MEASURE.getlength(text.upper()) + 2 * STROKE
    return CAP_SIZE if w <= CAP_MAX_W else int(CAP_SIZE * CAP_MAX_W / w)


def cap_html(c, size):
    """SVG text so the outline has round joins like the reference (CSS text-stroke only does sharp miters)."""
    words = c["text"].upper().split(); key = (c.get("key") or "").upper()
    col = COLORS[c.get("color", "white")]
    spans = " ".join(f'<tspan fill="{col}">{html.escape(w)}</tspan>' if c.get("all") or w == key else html.escape(w)
                     for w in words)
    return (f'<svg width="1080" height="240" viewBox="0 0 1080 240"><text x="540" y="120" text-anchor="middle" '
            f'dominant-baseline="central" font-size="{size}" fill="#fff" stroke="#000" stroke-width="{2 * STROKE}" '
            f'stroke-linejoin="round" paint-order="stroke fill">{spans}</text></svg>')


CSS = """
  @font-face { font-family:'Luckiest Guy'; src:url('assets/fonts/LuckiestGuy-Regular.ttf'); }
  @font-face { font-family:'Montserrat'; src:url('assets/fonts/Montserrat-Variable.ttf'); font-weight:100 900; }
  * { margin:0; padding:0; box-sizing:border-box; }
  html, body { width:1080px; height:1920px; overflow:hidden; background:#000; }
  #root { position:relative; width:1080px; height:1920px; overflow:hidden; }
  #bg { position:absolute; inset:0; width:1080px; height:1920px; object-fit:cover; }
  .cap { position:absolute; left:0; top:1560px; width:1080px; height:0; font-family:'Luckiest Guy'; }
  .cap .in { position:absolute; left:0; top:-120px; width:1080px; height:240px; transform-origin:50% 50%; }
  .cap svg { display:block; overflow:visible; filter:drop-shadow(0 8px 10px rgba(0,0,0,.55)); }
  .cap text { font-family:'Luckiest Guy'; letter-spacing:.01em; }
  #title { position:absolute; left:50%; top:1520px; background:#fff; border-radius:22px;
           padding:38px 46px; text-align:center; font-family:'Montserrat'; font-weight:900; font-size:70px; line-height:1.14;
           color:#000; white-space:nowrap; box-shadow:0 10px 30px rgba(0,0,0,.35); }
  #tag { position:absolute; left:50%; top:1380px; background:#fff; border-radius:18px; padding:16px 30px;
         font-family:'Montserrat'; font-weight:800; font-size:46px; line-height:1; color:#000; white-space:nowrap;
         box-shadow:0 8px 24px rgba(0,0,0,.35); }
  #gfx { position:absolute; inset:0; background:radial-gradient(ellipse 620px 420px at 50% 900px, #3b2a0a 0%, #05102a 60%, #040a22 100%); }
  #gfx .from { position:absolute; top:600px; width:1080px; text-align:center; font-family:'Montserrat'; font-weight:700;
               font-size:64px; line-height:1; color:#788cb0; letter-spacing:.02em; margin-top:-32px; }
  #gfx .arrow { position:absolute; left:537px; top:655px; width:6px; height:135px; background:#f0b43c; transform-origin:50% 0; }
  #gfx .head { position:absolute; left:522px; top:786px; width:0; height:0; border-left:18px solid transparent;
               border-right:18px solid transparent; border-top:28px solid #f0b43c; }
  #gfx .to { position:absolute; top:900px; width:1080px; text-align:center; font-family:'Montserrat'; font-weight:900;
             font-size:130px; line-height:1; color:#ffeeb4; margin-top:-65px; white-space:nowrap;
             text-shadow:0 0 18px rgba(255,170,40,.95), 0 0 46px rgba(255,170,40,.6), 0 0 90px rgba(255,150,20,.35); }
"""

for b in T["beats"]:
    if only and b["id"] not in only: continue
    dur = b["dur"]; parts, tweens = [], []
    parts.append(f'  <video id="bg" class="clip" data-start="0" data-duration="{dur:.4f}" data-track-index="0" '
                 f'src="assets/{b["id"]}.mp4" muted playsinline></video>')
    if b.get("graphic"):
        g = b["graphic"]
        parts.append(f'  <div id="gfx" class="clip" data-start="0" data-duration="{dur:.4f}" data-track-index="1">'
                     f'<div class="from">{html.escape(g["from"])}</div><div class="arrow"></div><div class="head"></div>'
                     f'<div class="to">{html.escape(g["to"])}</div></div>')
        hit = next((c["t0"] for c in b["captions"] if c.get("all") or c.get("key")), 0.6)
        tweens += ['  tl.fromTo("#gfx .from", { opacity:0, y:20 }, { opacity:1, y:0, duration:.25, ease:"power2.out" }, 0);',
                   '  tl.fromTo("#gfx .arrow", { scaleY:0 }, { scaleY:1, duration:.3, ease:"power2.out" }, .2);',
                   '  tl.fromTo("#gfx .head", { opacity:0 }, { opacity:1, duration:.1 }, .45);',
                   f'  tl.fromTo("#gfx .to", {{ opacity:0, scale:.7 }}, {{ opacity:1, scale:1, duration:.3, ease:"back.out(2.4)" }}, {hit:.3f});']
    if b.get("tag"):
        # a reference tag (e.g. a scripture reference) that runs across consecutive beats: it pops in only on the
        # beat with "in": true and holds still on the others, so the beat joins do not show
        t = b["tag"]
        parts.append(f'  <div id="tag" class="clip" data-start="0" data-duration="{dur:.4f}" data-track-index="2">{html.escape(t["text"])}</div>')
        tweens.append('  tl.fromTo("#tag", { xPercent:-50, yPercent:-50, scale:' + ('.85' if t.get("in") else '1') +
                      ' }, { xPercent:-50, yPercent:-50, scale:1, duration:.22, ease:"back.out(2.2)" }, 0);')
    if b.get("title"):
        lines = "<br>".join(html.escape(l) for l in b["title"]["lines"])
        parts.append(f'  <div id="title" class="clip" data-start="0" data-duration="{dur:.4f}" data-track-index="2">{lines}</div>')
        # the title is on screen from the first frame (it is the Short's thumbnail frame); only its scale pops
        tweens.append('  tl.fromTo("#title", { xPercent:-50, yPercent:-50, scale:.9 }, { xPercent:-50, yPercent:-50, scale:1, duration:.22, ease:"back.out(2.2)" }, 0);')
    else:
        for i, c in enumerate(b["captions"]):
            cid = f"c{i}"
            parts.append(f'  <div id="{cid}" class="cap clip" data-start="{c["t0"]:.3f}" data-duration="{c["t1"] - c["t0"]:.3f}" '
                         f'data-track-index="3"><div class="in">{cap_html(c, cap_size(c["text"]))}</div></div>')
            tweens.append(f'  tl.fromTo("#{cid} .in", {{ scale:.85 }}, {{ scale:1, duration:.14, ease:"back.out(3)" }}, {c["t0"]:.3f});')
    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<script src="assets/gsap.min.js"></script>
<style>{CSS}</style>
</head>
<body>
<div id="root" data-composition-id="{b["id"]}" data-start="0" data-duration="{dur:.4f}" data-width="1080" data-height="1920" data-fps="30000/1001">
{chr(10).join(parts)}
</div>
<script>
  window.__timelines = window.__timelines || {{}};
  const tl = gsap.timeline({{ paused: true }});
{chr(10).join(tweens)}
  window.__timelines["{b["id"]}"] = tl;
  tl.seek(0);
</script>
</body>
</html>
"""
    open(f"{hf}/{b['id']}.html", "w").write(doc)
print("compositions written to", hf)
