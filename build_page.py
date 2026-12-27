#!/usr/bin/env python3
"""Builds the results page (docs/) from texts.toml. Run after changing texts.

The page is static: it reads the code behind the # in the QR link and shows the
matching reading. No server, no database. Titles are saved as small images.
"""
import base64
import io
import json
import shutil
import tomllib

from PIL import Image, ImageDraw

from fortune import HERE, MATCH_STEPS, NEW_MOONS, RETROGRADES, load_texts
from receipt import FONT_DIR, display, is_pixel_font

OUT = HERE / "docs"  # GitHub Pages can publish this folder directly


def title_image(text):
    """[png as data URL, width, height]"""
    pixel = is_pixel_font()
    k = 1 if pixel else 3                       # smooth fonts get 3x resolution
    font = display(50 if pixel else 50 * k)
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    l, t, r, b = probe.textbbox((0, 0), text, font=font)
    mask = Image.new("L", (r - l, b - t), 0)
    ImageDraw.Draw(mask).text((-l, -t), text, font=font, fill=255)
    if pixel:
        mask = mask.point(lambda v: 255 if v > 127 else 0)
    im = Image.new("LA", mask.size, (245, 0))
    im.putalpha(mask)
    out = io.BytesIO()
    im.save(out, "PNG", optimize=True)
    return ["data:image/png;base64," + base64.b64encode(out.getvalue()).decode(), im.width / k, im.height / k]


if __name__ == "__main__":
    data = load_texts()
    names = ["The Oracle", "Stay nerdy", "Stay curious"] + [x["name"] for x in data["signs"] + data["themes"]]
    data |= {"img": {n: title_image(n) for n in names}, "smooth": not is_pixel_font(),
             "page": tomllib.loads((HERE / "config.toml").read_text(encoding="utf-8"))["page"],
             "steps": MATCH_STEPS, "by": NEW_MOONS, "retro": [r.replace(" - ", " to ") for r in RETROGRADES]}
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = (HERE / "page_template.html").read_text(encoding="utf-8").replace("/*DATA*/", blob)
    (OUT / "fonts").mkdir(parents=True, exist_ok=True)
    for name in ("JetBrainsMono-Regular.ttf", "JetBrainsMono-Medium.ttf", "OFL-JetBrainsMono.txt"):
        shutil.copy(FONT_DIR / name, OUT / "fonts" / name)
    (OUT / ".nojekyll").touch()
    (OUT / "index.html").write_text(page, encoding="utf-8")
    print("Built docs/index.html,", len(page) // 1024, "KB")
