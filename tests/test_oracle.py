#!/usr/bin/env python3
"""Checks readings, receipts, the touchscreen flow and the printer data. No Pi needed.

python3 tests/test_oracle.py
"""
import os
import random
import sys
import tempfile
import time
import tomllib
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pygame
from PIL import Image

import fortune
import oracle
import printer
import receipt

cfg = tomllib.loads((oracle.HERE / "config.toml").read_text(encoding="utf-8"))
texts = fortune.load_texts()
tmp = Path(tempfile.mkdtemp())

# first and last days of the signs
for d, m, sign in [(20, 3, "Pisces"), (21, 3, "Aries"), (19, 1, "Capricorn"), (20, 1, "Aquarius"), (31, 12, "Capricorn"),
                   (21, 12, "Sagittarius"), (29, 2, "Pisces"), (22, 7, "Cancer"), (23, 7, "Leo")]:
    assert texts["signs"][fortune.sign_index(d, m)]["name"] == sign, (d, m)

# every birthday and wish, and one receipt for every sign + theme
photo, seen, heights, n = Image.new("RGB", (800, 600), "gray"), set(), [], 0
with_qr = cfg["print"] | {"page_url": "https://example.com/oracle/"}
for m in range(1, 13):
    for d in range(1, fortune.DAYS[m - 1] + 1):
        for w in range(4):
            n += 1
            r = fortune.make_reading(texts, d, m, w, random.Random(n))
            if (r["sign"], r["theme"]) not in seen:
                seen.add((r["sign"], r["theme"]))
                im = receipt.make_receipt(photo, r, with_qr, n)
                assert im.mode == "1" and im.width == 384
                heights.append(im.height)
print(f"{n} readings ok, {len(seen)} receipts ok, {min(heights) / 80:.0f} to {max(heights) / 80:.0f} cm long")

# touchscreen: 2 April, courage. A finger may arrive as touch AND mouse event.
app = oracle.Oracle(cfg, fake=True, windowed=True)
app.next_number = lambda: 1
app.printer.out_dir, app.printer.delay = tmp, 0.5


def run(seconds):
    end = time.time() + seconds
    while time.time() < end:
        app.step()


def tap(i):
    x, y = app.buttons[i][0].center
    pygame.event.post(pygame.event.Event(pygame.FINGERDOWN, x=x / app.W, y=y / app.H, finger_id=0, touch_id=0, dx=0, dy=0))
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(x, y), button=1))
    run(0.5)


run(0.3); tap(0); assert app.state == "month"
tap(4); assert (app.state, app.month) == ("day", 4)
tap(2); assert (app.state, app.day) == ("wish", 2)
tap(2); assert (app.state, app.wish) == ("pose", 1)
tap(1); assert app.state == "countdown"
run(cfg["camera"]["countdown_seconds"] + 2); assert app.state == "result" and app.print_done and not app.print_error
tap(0); assert app.state == "start" and app.day is None
tap(0); app.since -= cfg["screen"]["idle_seconds"] + 5; run(0.1); assert app.state == "start"
print("touchscreen flow ok, idle reset ok")

# what reaches the printer is exactly the picture
device = tmp / "lp"
device.write_bytes(b"")
im = Image.open(next(tmp.glob("*.png")))
printer.ThermalPrinter(str(device), chunk_rows=16, chunk_delay=0, feed_lines=8).print_image(im)
b, i, raw = device.read_bytes(), 2, b""
while b[i:i + 3] == b"\x1dv0":
    h = b[i + 6] + 256 * b[i + 7]
    raw += b[i + 8:i + 8 + 48 * h]
    i += 8 + 48 * h
assert bytes(255 - c for c in raw) == im.tobytes() and b[i:] == b"\x1bd\x08"
print("printer data ok")
