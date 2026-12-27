#!/usr/bin/env python3
"""The Oracle: birthday + one wish + photo = a printed 2027 reading.

On the Pi:         python3 oracle.py
Test on a computer: python3 oracle.py --fake --windowed
Quit:              Esc or Q
Settings: config.toml. Texts: texts.toml.
Birthdays are only kept in memory for the current reading, never saved.
"""

import argparse
import fcntl
import logging
import math
import random
import sys
import threading
import time
import tomllib
from datetime import datetime
from pathlib import Path

import pygame
from PIL import Image

from camera import FakeCamera, PiCamera
from fortune import DAYS, load_texts, make_reading
from printer import FakePrinter, PrinterError, ThermalPrinter
from receipt import MONTHS, display_font_path, is_pixel_font, make_receipt

HERE = Path(__file__).resolve().parent
log = logging.getLogger("oracle")

WHITE = (244, 243, 255)
MUTED = (150, 155, 196)
LINE = (62, 68, 112)
PANEL = (24, 28, 58)


def mono(size, weight="Bold"):
    return pygame.font.Font(str(HERE / "assets" / "fonts" / f"JetBrainsMono-{weight}.ttf"), int(size))


def display(size):
    size = max(50, round(size / 50) * 50) if is_pixel_font() else int(size)
    return pygame.font.Font(str(display_font_path()), size)


class Oracle:
    def __init__(self, cfg, fake=False, windowed=False):
        self.cfg, sc, pc = cfg, cfg["screen"], cfg["print"]
        self.texts = load_texts()
        pygame.init()
        full = sc["fullscreen"] and not windowed
        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN) if full \
            else pygame.display.set_mode((sc["width"], sc["height"]))
        pygame.display.set_caption(sc["name"])
        pygame.mouse.set_visible(not full)
        self.W, self.H = self.screen.get_size()
        self.bg = pygame.Color(sc["background"])
        H = self.H
        self.f_head, self.f_btn = mono(H * 0.055), mono(H * 0.052)
        self.f_text, self.f_small = mono(H * 0.042, "Regular"), mono(H * 0.034, "Regular")
        self.f_count = display(H * 0.42)
        rnd = random.Random(7)
        self.stars = [(rnd.randrange(self.W), rnd.randrange(H), rnd.choice((1, 1, 1, 2, 2, 7)),
                       rnd.uniform(0.4, 1.6), rnd.uniform(0, 6.3)) for _ in range(75)]
        self.buttons = []       # [(rect, action)] of the screen drawn last
        self.press_block = 0.0
        self.reset()
        self.draw_message("Waking up...")
        self.camera = (FakeCamera if fake else PiCamera)(cfg["camera"]["width"], cfg["camera"]["height"])
        self.printer = FakePrinter(HERE / "test_prints") if fake else ThermalPrinter(
            pc["device"], pc["baudrate"], pc["width_px"], pc["chunk_rows"], pc["chunk_delay"], pc["feed_lines"])
        self.print_done, self.print_error = True, None
        self.running = True
        self.clock = pygame.time.Clock()

    # ---- state ---------------------------------------------------------------

    def reset(self):
        """Forget the person completely."""
        self.month = self.day = self.wish = None
        self.reading = self.photo = self.frame = None
        self.go("start")

    def go(self, state):
        self.state, self.since, self.buttons = state, time.time(), []

    def elapsed(self):
        return time.time() - self.since

    # ---- drawing helpers -------------------------------------------------------

    def background(self):
        self.screen.fill(self.bg)
        t = time.time()
        for x, y, size, speed, phase in self.stars:
            glow = 0.55 + 0.45 * math.sin(t * speed + phase)
            c = [int(b + (w - b) * glow * 0.8) for b, w in zip(self.bg[:3], WHITE)]
            if size < 5:
                pygame.draw.circle(self.screen, c, (x, y), size)
            else:
                self.sparkle(x, y, size * (0.7 + 0.3 * glow), c)

    def sparkle(self, x, y, r, color):
        pts = []
        for k in range(8):
            rr, a = (r if k % 2 == 0 else r * 0.25), k * math.pi / 4
            pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
        pygame.draw.polygon(self.screen, color, pts)

    def label(self, text, font, y, color=WHITE, x=None):
        s = font.render(text, True, color)
        self.screen.blit(s, s.get_rect(center=(x or self.W // 2, y)))

    def title(self, text, size, y, max_w=None):
        max_w, f = max_w or self.W * 0.9, display(size)
        while f.size(text)[0] > max_w:
            size *= 0.94
            f = display(size)
        self.label(text, f, y)

    def button(self, rect, text, action, primary=False, font=None, sub=None):
        rect = pygame.Rect(rect)
        radius = min(rect.h // 2, 22)
        pygame.draw.rect(self.screen, WHITE if primary else PANEL, rect, border_radius=radius)
        if not primary:
            pygame.draw.rect(self.screen, LINE, rect, width=2, border_radius=radius)
        fg, cy = (self.bg if primary else WHITE), rect.centery - (self.H * 0.03 if sub else 0)
        self.label(text, font or self.f_btn, cy, fg, rect.centerx)
        if sub:
            self.label(sub, self.f_small, rect.centery + self.H * 0.04, MUTED, rect.centerx)
        self.buttons.append((rect, action))

    def top_bar(self, text, back):
        self.label(text, self.f_head, self.H * 0.09)
        self.button((14, 12, self.W * 0.12, self.H * 0.12), "Back", back, font=self.f_small)

    def draw_message(self, text):
        self.background()
        self.label(text, self.f_head, self.H // 2)
        pygame.display.flip()

    # ---- screens ----------------------------------------------------------------

    def draw_start(self):
        sc, W, H = self.cfg["screen"], self.W, self.H
        self.background()
        self.title(sc["name"], H * 0.31, H * 0.3)
        self.label(sc["tagline"], self.f_text, H * 0.54, MUTED)
        w, h = W * 0.52, H * 0.17
        self.button(((W - w) / 2, H * 0.66, w, h), sc["start_button"], self.begin, primary=True)
        if self.cfg["print"]["enabled"] and not self.printer.is_connected():
            self.label("Printer not connected", self.f_small, H * 0.93)
        else:
            self.label("Your birthday is never saved.", self.f_small, H * 0.93, MUTED)

    def begin(self):
        self.go("month")

    def draw_month(self):
        W, H = self.W, self.H
        self.background()
        self.top_bar("Your birthday month?", self.reset)
        gap, x0, y0 = 14, 30, H * 0.2
        w, h = (W - 2 * x0 - 3 * gap) / 4, (H - y0 - 24 - 2 * gap) / 3
        for i, name in enumerate(MONTHS):
            self.button((x0 + i % 4 * (w + gap), y0 + i // 4 * (h + gap), w, h), name[:3],
                        lambda m=i + 1: self.pick_month(m))

    def pick_month(self, m):
        self.month = m
        self.go("day")

    def draw_day(self):
        W, H = self.W, self.H
        self.background()
        self.top_bar(f"Which day in {MONTHS[self.month - 1]}?", self.begin)
        gap, x0, y0 = 10, 24, H * 0.18
        w, h = (W - 2 * x0 - 6 * gap) / 7, (H - y0 - 16 - 4 * gap) / 5
        for i in range(DAYS[self.month - 1]):
            self.button((x0 + i % 7 * (w + gap), y0 + i // 7 * (h + gap), w, h), str(i + 1),
                        lambda d=i + 1: self.pick_day(d))

    def pick_day(self, d):
        self.day = d
        self.go("wish")

    def draw_wish(self):
        W, H = self.W, self.H
        self.background()
        self.top_bar("2027 should bring me more...", lambda: self.go("day"))
        gap, x0, y0 = 18, 40, H * 0.22
        w, h = (W - 2 * x0 - gap) / 2, (H - y0 - 34 - gap) / 2
        for i, wish in enumerate(self.texts["wishes"]):
            self.button((x0 + i % 2 * (w + gap), y0 + i // 2 * (h + gap), w, h), wish["name"],
                        lambda n=i: self.pick_wish(n), sub=wish["sub"], font=self.f_head)

    def pick_wish(self, n):
        self.wish = n
        self.go("pose")

    def draw_camera(self):
        rgb, size = self.frame = self.camera.read()
        surf = pygame.image.frombuffer(rgb, size, "RGB")
        scale = max(self.W / size[0], self.H / size[1])
        if abs(scale - 1) > 0.01:
            surf = pygame.transform.scale(surf, (round(size[0] * scale), round(size[1] * scale)))
        surf = pygame.transform.flip(surf, True, False)  # like a mirror
        self.screen.blit(surf, surf.get_rect(center=(self.W // 2, self.H // 2)))

    def draw_pose(self):
        W, H = self.W, self.H
        self.draw_camera()
        pygame.draw.rect(self.screen, self.bg, (0, 0, W, H * 0.17))
        self.top_bar("Strike your 2027 pose", lambda: self.go("wish"))
        w, h = W * 0.42, H * 0.16
        self.button(((W - w) / 2, H - h - 22, w, h), "I'M READY", lambda: self.go("countdown"), primary=True)

    def draw_countdown(self):
        left = self.cfg["camera"]["countdown_seconds"] - self.elapsed()
        self.draw_camera()
        if left <= 0:
            self.take_photo()
            return
        r = int(self.H * 0.27)
        disc = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
        pygame.draw.circle(disc, (*self.bg[:3], 205), (r, r), r)
        self.screen.blit(disc, disc.get_rect(center=(self.W // 2, self.H // 2)))
        num = self.f_count.render(str(math.ceil(left)), True, WHITE)
        ink = num.get_bounding_rect()  # centre the visible digit, whatever the font
        self.screen.blit(num, (self.W // 2 - ink.centerx, self.H // 2 - ink.centery))

    def draw_flash(self):
        self.screen.fill((255, 255, 255))
        if self.elapsed() > 0.2:
            self.go("result")

    def draw_result(self):
        H, r = self.H, self.reading
        self.background()
        self.label("The stars recognise you:", self.f_text, H * 0.08, MUTED)
        self.title(r["sign"], H * 0.31, H * 0.33)
        self.label(r["title"], self.f_head, H * 0.57)
        self.label(f"2027: your year of {r['theme']}", self.f_text, H * 0.67)
        if self.print_error:
            self.label(self.print_error, self.f_small, H * 0.82)
        elif not self.print_done:
            self.label("Your future is printing" + "." * (int(self.elapsed() * 2) % 4), self.f_text, H * 0.82, MUTED)
        else:
            self.label("Take your future with you.", self.f_btn, H * 0.82)
        if self.print_done:
            self.buttons = [(self.screen.get_rect(), self.reset)]  # tap anywhere = next person
            self.done_at = self.done_at or time.time()
            if time.time() - self.done_at > self.cfg["screen"]["result_seconds"]:
                self.reset()

    # ---- photo and print -----------------------------------------------------------

    def next_number(self):
        path = HERE / "reading_counter.txt"
        try:
            n = int(path.read_text()) + 1
        except (OSError, ValueError):
            n = 1
        try:
            path.write_text(str(n))
        except OSError as exc:
            log.error("Could not save counter: %s", exc)
        return n

    def take_photo(self):
        rgb, size = self.frame
        photo = Image.frombytes("RGB", size, rgb)
        if self.cfg["storage"]["save_photos"]:
            try:
                (HERE / "photos").mkdir(exist_ok=True)
                photo.save(HERE / "photos" / datetime.now().strftime("oracle_%Y%m%d_%H%M%S.jpg"), quality=92)
            except OSError as exc:
                log.error("Could not save photo: %s", exc)
        self.reading = make_reading(self.texts, self.day, self.month, self.wish)
        self.done_at, self.print_error = None, None
        self.print_done = not self.cfg["print"]["enabled"]
        if not self.print_done:
            threading.Thread(target=self._print, args=(photo, self.reading, self.next_number()), daemon=True).start()
        self.go("flash")

    def _print(self, photo, reading, number):
        try:
            self.printer.print_image(make_receipt(photo, reading, self.cfg["print"], number))
            log.info("Printed reading %d", number)
        except PrinterError as exc:
            self.print_error = str(exc)
            log.error("Print error: %s", exc)
        except Exception as exc:
            self.print_error = "Printer problem, please try again."
            log.exception("Unexpected print error: %s", exc)
        finally:
            self.print_done = True

    # ---- main loop -------------------------------------------------------------------

    def tap(self, pos):
        # A finger can arrive as touch AND mouse event: ignore the echo, so one
        # tap never presses a button on the next screen too.
        if time.time() < self.press_block:
            return
        for rect, action in self.buttons:
            if rect.collidepoint(pos):
                self.press_block = time.time() + 0.35
                action()
                return

    def step(self):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_q)):
                self.running = False
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                self.tap(ev.pos)
            elif ev.type == pygame.FINGERDOWN:
                self.tap((ev.x * self.W, ev.y * self.H))
        if self.state in ("month", "day", "wish", "pose") and self.elapsed() > self.cfg["screen"]["idle_seconds"]:
            self.reset()
        self.buttons = []
        getattr(self, "draw_" + self.state)()
        pygame.display.flip()
        self.clock.tick(30)

    def run(self):
        try:
            while self.running:
                self.step()
        finally:
            self.camera.close()
            pygame.quit()


def main():
    ap = argparse.ArgumentParser(description="The Oracle")
    ap.add_argument("--fake", action="store_true", help="test camera and printer")
    ap.add_argument("--windowed", action="store_true")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(), logging.FileHandler(HERE / "oracle.log")])
    lock = open(HERE / ".oracle.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("The Oracle is already running.")
        return
    with open(HERE / "config.toml", "rb") as f:
        cfg = tomllib.load(f)
    try:
        app = Oracle(cfg, args.fake, args.windowed)
    except Exception:
        log.exception("Could not start")
        sys.exit(1)  # run.sh tries again
    app.run()


if __name__ == "__main__":
    main()
