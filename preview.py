#!/usr/bin/env python3
"""Make a sample receipt without camera or printer.

python3 preview.py [day month wish(0-3)] [photo.jpg]   ->  preview.png
"""
import random
import sys
import tomllib

from PIL import Image, ImageDraw

from fortune import HERE, load_texts, make_reading
from receipt import make_receipt


def stand_in():
    """Drawn placeholder person."""
    im = Image.new("RGB", (800, 600))
    d = ImageDraw.Draw(im)
    for y in range(600):
        d.line((0, y, 800, y), fill=(150 + y // 9,) * 3)
    d.ellipse((190, 430, 610, 900), fill=(45, 45, 50))
    d.rectangle((360, 370, 440, 460), fill=(190, 160, 140))
    d.ellipse((270, 90, 530, 330), fill=(50, 40, 40))
    d.ellipse((300, 130, 500, 400), fill=(215, 185, 165))
    d.pieslice((290, 105, 510, 300), 180, 360, fill=(50, 40, 40))
    for x in (350, 450):
        d.ellipse((x - 38, 222, x + 38, 298), outline=(20, 20, 20), width=7)
        d.ellipse((x - 7, 253, x + 7, 267), fill=(20, 20, 20))
    d.line((388, 258, 412, 258), fill=(20, 20, 20), width=7)
    d.arc((355, 290, 445, 360), 20, 160, fill=(90, 30, 30), width=7)
    return im


if __name__ == "__main__":
    args = sys.argv[1:]
    photo = Image.open(args.pop()).convert("RGB") if args and not args[-1].isdigit() else stand_in()
    day, month, wish = (int(a) for a in (args or ["2", "4", "1"]))
    cfg = tomllib.loads((HERE / "config.toml").read_text())["print"]
    make_receipt(photo, make_reading(load_texts(), day, month, wish, random.Random(27)), cfg, 27).save(HERE / "preview.png")
    print("Saved", HERE / "preview.png")
