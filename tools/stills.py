"""Render one 1080x1920 mock still per storyboard beat: the vertical crop, the planned graphic or title card,
and one caption chunk in the reference caption style (references/caption-style.md).
usage: uv run tools/stills.py working/storyboard.json working/rough.mp4 working/stills

Beat fields used: id, start, end, shot {"crop": [x, y, w, h]} in source pixels of the video, captions
[{"text", "key", "color"}] (key: the one word drawn in colour; "all": true colours the whole chunk), optional "still_caption" (index into captions), "title" {"lines": [...]} and
"graphic" {"kind": "arrow", "from", "to"}. Writes <outdir>/<id>.jpg and sets each beat's "still"."""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sb_path, video, outdir = sys.argv[1:4]
W, H = 1080, 1920
CAP_FONT = ImageFont.truetype("template/fonts/LuckiestGuy-Regular.ttf", 96)
TITLE_FONT = ImageFont.truetype("template/fonts/Montserrat-Variable.ttf", 70)
TITLE_FONT.set_variation_by_name("Black")
COLORS = {"white": (255, 255, 255), "cyan": (2, 231, 244), "red": (252, 1, 61)}
CAP_Y = 1560            # caption centre, 81% down as in the reference
OUTLINE = 11


def frame(t, crop):
    x, y, w, h = crop
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1",
                          "-vf", f"crop={w}:{h}:{x}:{y},scale={W}:{H}:flags=lanczos", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return Image.frombytes("RGB", (W, H), raw)


def caption(img, chunk):
    """One caption chunk: heavy caps, thick black outline, soft dark shadow; the key word (if any) in its colour."""
    words = chunk["text"].upper().split()
    key, kc = (chunk.get("key") or "").upper(), COLORS[chunk.get("color", "white")]
    d = ImageDraw.Draw(img)
    text = " ".join(words)
    l, t, r, b = d.textbbox((0, 0), text, font=CAP_FONT, stroke_width=OUTLINE)
    x, y = (W - (r - l)) / 2 - l, CAP_Y - (b - t) / 2 - t
    shadow = Image.new("L", img.size, 0)
    ImageDraw.Draw(shadow).text((x, y + 8), text, font=CAP_FONT, fill=170, stroke_width=OUTLINE + 6, stroke_fill=170)
    img.paste((0, 0, 0), mask=shadow.filter(ImageFilter.GaussianBlur(12)))
    d.text((x, y), text, font=CAP_FONT, fill=kc if chunk.get("all") else COLORS["white"],
           stroke_width=OUTLINE, stroke_fill=(0, 0, 0))
    for i, w in enumerate(words):       # overdraw the key word in its colour at the same advance position
        if w.strip(".,!?") == key:
            wx = x + d.textlength(" ".join(words[:i]) + (" " if i else ""), font=CAP_FONT)
            d.text((wx, y), w, font=CAP_FONT, fill=kc, stroke_width=OUTLINE, stroke_fill=(0, 0, 0))


def title_card(img, lines):
    """White rounded box with heavy black centred lines, over the chest like the reference's opener."""
    d = ImageDraw.Draw(img)
    gap = 10
    sizes = [d.textbbox((0, 0), s, font=TITLE_FONT) for s in lines]
    tw = max(r - l for l, _, r, _ in sizes); lh = max(b - t for _, t, _, b in sizes)
    bw, bh = tw + 90, len(lines) * lh + (len(lines) - 1) * gap + 80
    x0, y0 = (W - bw) / 2, CAP_Y - bh / 2 - 40
    d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=22, fill=(255, 255, 255))
    y = y0 + 40
    for s, (l, t, r, b) in zip(lines, sizes):
        d.text(((W - (r - l)) / 2 - l, y - t), s, font=TITLE_FONT, fill=(0, 0, 0)); y += lh + gap


def arrow_graphic(g):
    """Full-screen navy graphic, stacked for 9:16: small grey 'from', a down arrow, then 'to' in gold with a soft
    glow behind it, after the reference's '2026 -> 2027' graphic."""
    img = Image.new("RGB", (W, H), (4, 10, 34))
    d = ImageDraw.Draw(img)
    small = ImageFont.truetype("template/fonts/Montserrat-Variable.ttf", 64); small.set_variation_by_name("Bold")
    big = ImageFont.truetype("template/fonts/Montserrat-Variable.ttf", 130); big.set_variation_by_name("Black")
    cx, y_from, y_to = W / 2, 600, 900
    halo = Image.new("L", (W, H), 0)
    ImageDraw.Draw(halo).ellipse((cx - 330, y_to - 170, cx + 330, y_to + 170), fill=150)
    img.paste((150, 95, 15), mask=halo.filter(ImageFilter.GaussianBlur(110)))
    d.text((cx, y_from), g["from"], font=small, fill=(120, 140, 175), anchor="mm")
    d.line((cx, y_from + 55, cx, y_to - 110), fill=(240, 180, 60), width=6)
    d.polygon([(cx - 18, y_to - 112), (cx + 18, y_to - 112), (cx, y_to - 84)], fill=(240, 180, 60))
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).text((cx, y_to), g["to"], font=big, fill=255, anchor="mm", stroke_width=10, stroke_fill=255)
    img.paste((255, 170, 40), mask=glow.filter(ImageFilter.GaussianBlur(22)))
    d.text((cx, y_to), g["to"], font=big, fill=(255, 238, 180), anchor="mm")
    return img


beats = json.load(open(sb_path))
os.makedirs(outdir, exist_ok=True)
for b in beats:
    t = (b["start"] + b["end"]) / 2
    img = arrow_graphic(b["graphic"]) if b.get("graphic") else frame(t, b["shot"]["crop"])
    if b.get("title"):
        title_card(img, b["title"]["lines"])
    elif b.get("captions"):
        caption(img, b["captions"][b.get("still_caption", 0)])
    path = f"{outdir}/{b['id']}.jpg"
    img.save(path, quality=88)
    b["still"] = path
json.dump(beats, open(sb_path, "w"), indent=1)
print(len(beats), "stills in", outdir)
