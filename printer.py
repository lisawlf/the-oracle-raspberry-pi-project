"""Sends images to a 58 mm ESC/POS thermal printer."""

import os
import time
from datetime import datetime
from pathlib import Path

from PIL import Image

ESC = b"\x1b"
GS = b"\x1d"

# Where the printer usually shows up on the Pi, in the order we try them.
#   /dev/usb/lp0   USB printer (most likely for the NetumScan)
#   /dev/ttyACM0   USB "serial" printer
#   /dev/ttyUSB0   USB serial adapter (CH340 etc.)
#   /dev/rfcomm0   Bluetooth (after `rfcomm bind`, see README.md)
CANDIDATE_DEVICES = [
    "/dev/usb/lp0",
    "/dev/usb/lp1",
    "/dev/ttyACM0",
    "/dev/ttyUSB0",
    "/dev/rfcomm0",
]

_INVERT = bytes(255 - i for i in range(256))


class PrinterError(Exception):
    pass


def find_printer(device="auto"):
    """Return the printer device path, or None if nothing is connected."""
    if device and device != "auto":
        return device if os.path.exists(device) else None
    for path in CANDIDATE_DEVICES:
        if os.path.exists(path):
            return path
    return None


class ThermalPrinter:
    """Sends images to an ESC/POS thermal printer using the raster command GS v 0."""

    def __init__(self, device="auto", baudrate=9600, width_px=384,
                 chunk_rows=24, chunk_delay=0.03, feed_lines=4):
        self.device = device
        self.baudrate = int(baudrate)
        self.width_px = int(width_px)
        self.chunk_rows = int(chunk_rows)
        self.chunk_delay = float(chunk_delay)
        self.feed_lines = int(feed_lines)

    def is_connected(self):
        return find_printer(self.device) is not None

    def _open(self):
        path = find_printer(self.device)
        if path is None:
            raise PrinterError("Printer not found - is it switched on and plugged in?")
        try:
            fd = os.open(path, os.O_WRONLY | os.O_NOCTTY)
        except PermissionError:
            raise PrinterError(f"No permission for {path} - run install.sh and restart.")
        except OSError as exc:
            raise PrinterError(f"Cannot open {path}: {exc.strerror}")
        if os.isatty(fd):  # serial / Bluetooth: set raw mode and speed
            import termios
            import tty
            tty.setraw(fd)
            attrs = termios.tcgetattr(fd)
            speed = getattr(termios, f"B{self.baudrate}", termios.B9600)
            attrs[4] = attrs[5] = speed
            termios.tcsetattr(fd, termios.TCSANOW, attrs)
        return path, fd

    @staticmethod
    def _write(fd, data):
        view = memoryview(data)
        while view:
            written = os.write(fd, view)
            view = view[written:]

    def print_image(self, img):
        if img.mode != "1":
            img = img.convert("1")
        if img.width > self.width_px:
            img = img.resize((self.width_px, round(img.height * self.width_px / img.width)))
        if img.width % 8:  # raster rows must be whole bytes: pad with white
            padded = Image.new("1", (img.width + 8 - img.width % 8, img.height), 1)
            padded.paste(img, (0, 0))
            img = padded

        row_bytes = img.width // 8
        # PIL: bit 1 = white. ESC/POS: bit 1 = black. So invert.
        data = img.tobytes().translate(_INVERT)

        path, fd = self._open()
        try:
            self._write(fd, ESC + b"@")  # reset
            for y in range(0, img.height, self.chunk_rows):
                rows = min(self.chunk_rows, img.height - y)
                header = GS + b"v0" + bytes([0, row_bytes & 0xFF, row_bytes >> 8,
                                             rows & 0xFF, rows >> 8])
                self._write(fd, header + data[y * row_bytes:(y + rows) * row_bytes])
                time.sleep(self.chunk_delay)
            self._write(fd, ESC + b"d" + bytes([self.feed_lines]))  # feed paper out
            if os.isatty(fd):
                import termios
                termios.tcdrain(fd)
        except OSError as exc:
            raise PrinterError(f"Printing failed on {path}: {exc.strerror}")
        finally:
            os.close(fd)

    def print_text(self, text):
        path, fd = self._open()
        try:
            self._write(fd, ESC + b"@" + text.encode("ascii", "replace") + b"\n")
            self._write(fd, ESC + b"d" + bytes([self.feed_lines]))
        finally:
            os.close(fd)


class FakePrinter:
    """Saves each print as a PNG instead of printing (for testing)."""

    def __init__(self, out_dir, delay=2.0):
        self.out_dir = Path(out_dir)
        self.delay = delay

    def is_connected(self):
        return True

    def print_image(self, img):
        self.out_dir.mkdir(parents=True, exist_ok=True)
        time.sleep(self.delay)
        name = datetime.now().strftime("print_%Y%m%d_%H%M%S.png")
        img.save(self.out_dir / name)

    def print_text(self, text):
        print(f"[fake printer] {text}")
