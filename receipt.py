"""Draws the long Oracle receipt as a black/white image for the printer."""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

import segno

HERE = Path(__file__).resolve().parent
FONT_DIR = HERE / "assets" / "fonts"
M = 8  # side margin in dots


def display_font_path():
    """Script font for the big titles: Seratonin if you own it, otherwise Great Vibes."""
    for p in sorted(FONT_DIR.glob("*")):
        if p.suffix.lower() in (".otf", ".ttf") and p.name.lower().startswith(("seratonin", "serotonin")):
            return p
    return FONT_DIR / "GreatVibes-Regular.ttf"


def is_pixel_font():
    """Seratonin is drawn on a pixel grid of 50, so only multiples of 50 are sharp."""
    return not display_font_path().name.startswith("GreatVibes")


def mono(size, weight="Regular"):
    return ImageFont.truetype(str(FONT_DIR / f"JetBrainsMono-{weight}.ttf"), size)


def display(size):
    return ImageFont.truetype(str(display_font_path()), size)


def wrap(text, font, max_w):
    lines, line = [], ""
    for word in text.split():
        test = f"{line} {word}".strip()
        if line and font.getlength(test) > max_w:
            lines.append(line)
            line = word
        else:
            line = test
    return lines + [line] if line else lines


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


def date_key(text):
    """Sort key for "7 April" or "24 December 2026"."""
    parts = text.split()
    return (int(parts[2]) if len(parts) > 2 else 2027, MONTHS.index(parts[1]), int(parts[0]))


def star(d, x, y, r, fill=0):
    """Four-pointed sparkle."""
    pts = []
    for k in range(8):
        rr = r if k % 2 == 0 else r * 0.28
        a = k * math.pi / 4 - math.pi / 2
        pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
    d.polygon(pts, fill=fill)


class Paper:
    """A strip of paper that is written from top to bottom."""

    def __init__(self, width):
        self.w = width
        self.img = Image.new("L", (width, 6000), 255)
        self.d = ImageDraw.Draw(self.img)
        self.y = 0

    def gap(self, n):
        self.y += n

    def text(self, text, font, align="left", indent=0, lead=1.35):
        for line in wrap(text, font, self.w - 2 * M - indent):
            x = M + indent
            if align == "center":
                x = (self.w - font.getlength(line)) / 2
            self.d.text((x, self.y), line, font=font, fill=0)
            self.y += round(font.size * lead)

    def big(self, text, size, max_w=None):
        """Centred display line, shrunk to fit, placed by its real ink height."""
        max_w = max_w or self.w - 2 * M
        f = display(size)
        while f.getlength(text) > max_w and size > 14:
            size -= 2
            f = display(size)
        l, t, r, b = self.d.textbbox((0, 0), text, font=f)
        self.d.text(((self.w - (r - l)) / 2 - l, self.y - t), text, font=f, fill=0)
        self.y += b - t

    def dashes(self):
        self.gap(16)
        for x in range(M, self.w - M, 11):
            self.d.line((x, self.y, min(x + 6, self.w - M), self.y), fill=0, width=2)
        self.gap(16)

    def heading(self, text):
        """White on black label."""
        f = mono(20, "ExtraBold")
        self.d.rectangle((0, self.y, self.w, self.y + 34), fill=0)
        self.d.text(((self.w - f.getlength(text)) / 2, self.y + 4), text, font=f, fill=255)
        self.gap(48)

    def moons(self):
        """Row of moon phases: new, crescent, half, full, half, crescent, new."""
        self.gap(16)
        r, cy = 11, self.y + 12
        for i, phase in enumerate((-0.98, -0.55, 0.0, 1.0, 0.0, -0.55, -0.98)):
            cx = self.w / 2 + (i - 3) * 42
            self.d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=0, width=2)
            side = 1 if i <= 3 else -1  # waxing = right side lit
            for yy in range(-r, r + 1):
                half = math.sqrt(r * r - yy * yy)
                a, b = sorted((side * half, -side * half * phase))
                if b - a > 1:
                    self.d.line((cx + a, cy + yy, cx + b, cy + yy), fill=0)
        self.gap(42)

    def sky(self, height, seed, keep_clear=0):
        """Scattered stars. keep_clear = half width of an empty middle."""
        rnd, spots = random.Random(seed), []
        for _ in range(500):
            if len(spots) >= height * self.w // 3600:
                break
            x, y = rnd.randint(12, self.w - 12), self.y + rnd.randint(12, max(13, height - 12))
            if abs(x - self.w / 2) < keep_clear or any((x - a) ** 2 + (y - b) ** 2 < 900 for a, b in spots):
                continue
            spots.append((x, y))
            size = rnd.choice((2, 2, 6, 9, 13))
            if size == 2:
                self.d.ellipse((x - 1.5, y - 1.5, x + 1.5, y + 1.5), fill=0)
            else:
                star(self.d, x, y, size)

    def finish(self):
        # hard threshold = crisp text, no dithering
        return self.img.crop((0, 0, self.w, self.y)).point(lambda v: 255 if v > 140 else 0).convert("1")


def photo_block(photo, cfg, width):
    w, h = photo.size
    aspect, zoom = 4 / 3, max(1.0, float(cfg["zoom"]))
    cw, ch = (h * aspect, h) if w / h > aspect else (w, w / aspect)
    cw, ch = cw / zoom, ch / zoom
    img = photo.crop((round((w - cw) / 2), round((h - ch) / 2), round((w + cw) / 2), round((h + ch) / 2)))
    img = img.convert("L").resize((width, round(width / aspect)), Image.LANCZOS)
    img = ImageOps.autocontrast(img, cutoff=1)
    img = ImageEnhance.Brightness(img).enhance(float(cfg["brightness"]))
    img = ImageEnhance.Contrast(img).enhance(float(cfg["contrast"]))
    return img.filter(ImageFilter.UnsharpMask(radius=1.5, percent=120, threshold=2)).convert("1")


def make_receipt(photo, r, cfg, number=1):
    """photo: PIL RGB image, r: dict from fortune.make_reading, cfg: [print] settings."""
    W = int(cfg["width_px"])
    body, bold, small = mono(20), mono(20, "Bold"), mono(16)

    # ---- head
    p = Paper(W)
    p.sky(262, number, keep_clear=140)
    p.gap(22)
    for word in cfg["name"].split():
        p.big(word, 100)
        p.gap(4)
    p.gap(12)
    p.text("YOUR 2027, ITEMISED", bold, "center")
    p.text(f"Reading No. {number:03d}", small, "center")
    p.gap(12)
    top = p.finish()
    pic = photo_block(photo, cfg, W)

    # ---- who you are
    p = Paper(W)
    p.gap(22)
    p.big(r["sign"], 100)
    p.gap(12)
    p.text(r["title"], mono(24, "ExtraBold"), "center")
    p.gap(10)
    p.text(r["reading"], body)
    p.gap(14)
    for t in r["traits"]:
        star(p.d, M + 9, p.y + 14, 9)
        p.text(t, bold, indent=26)
        p.gap(2)
    p.moons()

    p.text("2027 is your year of", body, "center")
    p.gap(8)
    p.big(r["theme"], 100)
    p.gap(16)
    p.text(r["theme_line"], body)
    p.gap(18)

    # ---- dates
    p.heading("SAVE THESE DATES")
    dates = [(r["new_moon"], f"New moon in {r['sign']}", r["start"]),
             (r["full_moon"], f"Full moon in {r['sign']}", r["harvest"])]
    for when, what, line in sorted(dates, key=lambda x: date_key(x[0])):
        p.text(when, mono(24, "ExtraBold"))
        p.text(what, small)
        p.gap(4)
        p.text(line, body)
        p.gap(12)
    p.gap(4)

    # ---- three things
    p.heading("3 THINGS TO TAKE WITH YOU")
    p.text(r["wish_line"], body)
    p.gap(10)
    for a in r["actions"]:
        p.d.rectangle((M, p.y + 4, M + 19, p.y + 23), outline=0, width=2)
        p.text(a, body, indent=34)
        p.gap(8)
    p.gap(8)

    # ---- match
    article = "an" if r["match_sign"][0] in "AEIOU" else "a"
    p.heading("COSMIC MATCH")
    p.text(f"Have a coffee with {article} {r['match_sign']} before {r['match_by']}. {r['match_why']}", body)
    p.gap(6)
    p.text(f"Ask: \"{r['match_question']}\"", bold)

    # ---- QR code to the full reading
    if cfg.get("page_url"):
        p.gap(16)
        p.heading("THERE IS MORE ABOUT YOU")
        qr = segno.make(f"{cfg['page_url']}#{r['code']}{number}", error="m", micro=False)
        rows = [list(row) for row in qr.matrix]
        dot = 6
        x0, y0 = (W - len(rows) * dot) // 2, p.y + 8
        for y, row in enumerate(rows):
            for x, on in enumerate(row):
                if on:
                    p.d.rectangle((x0 + x * dot, y0 + y * dot, x0 + x * dot + dot - 1, y0 + y * dot + dot - 1), fill=0)
        p.gap(len(rows) * dot + 26)
        p.text("What others see in you, what you hide, where your luck is.", body, "center")
    p.dashes()

    # ---- wish ritual
    p.text("YOUR NUMBER ONE WISH", mono(24, "ExtraBold"), "center")
    p.gap(6)
    p.text("Write it on the back, with a pen. Fold the paper and keep it with you all year.", body)
    p.gap(8)
    p.text("This print will slowly fade: the words leave the paper and move into your year. "
           "Your wish stays.", body)
    p.moons()

    # ---- goodbye
    p.sky(250, number + 77, keep_clear=158)
    p.gap(12)
    p.text("Happy holidays,", body, "center")
    p.text("happy New Year", body, "center")
    p.text("and all the best!", body, "center")
    p.gap(10)
    p.big("Stay nerdy", 75, W - 90)
    p.gap(10)
    p.big("Stay curious", 75, W - 90)
    p.gap(16)
    rest = p.finish()

    out = Image.new("1", (W, top.height + pic.height + rest.height), 1)
    y = 0
    for part in (top, pic, rest):
        out.paste(part, (0, y))
        y += part.height
    return out
