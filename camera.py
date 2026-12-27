"""Pi camera and a fake one for testing. read() returns (rgb_bytes, (w, h))."""

import logging
import math
import time

import pygame

log = logging.getLogger("oracle")


class PiCamera:
    def __init__(self, width, height):
        from picamera2 import Picamera2  # only available on the Pi

        self.size = (width, height)
        self.cam = Picamera2()
        kwargs = {"main": {"size": self.size, "format": "BGR888"}, "buffer_count": 4}
        raw = self._full_view_mode()
        if raw:
            kwargs["raw"] = {"size": raw}
        self.cam.configure(self.cam.create_preview_configuration(**kwargs))
        self.cam.start()
        time.sleep(1)  # let auto exposure settle
        log.info("Camera started: %s, sensor mode %s", self.size, raw)

    def _full_view_mode(self):
        """Pick the smallest sensor mode that still sees the whole image (no crop)."""
        try:
            full_w = self.cam.sensor_resolution[0]
            modes = [m for m in self.cam.sensor_modes if m["crop_limits"][2] >= full_w * 0.95]
            best = min(modes, key=lambda m: m["size"][0] * m["size"][1])
            return best["size"]
        except Exception as exc:  # not critical
            log.warning("Could not choose sensor mode: %s", exc)
            return None

    def read(self):
        import numpy as np

        # "BGR888" in picamera2 means the bytes come out as R, G, B.
        arr = np.ascontiguousarray(self.cam.capture_array("main"))
        return arr.tobytes(), (arr.shape[1], arr.shape[0])

    def close(self):
        self.cam.stop()
        self.cam.close()


class FakeCamera:
    """Moving test picture, for trying the app without a Pi camera."""

    def __init__(self, width, height):
        self.size = (width, height)
        self.surface = pygame.Surface(self.size)
        self.t0 = time.time()
        self.font = pygame.font.Font(None, 60)

    def read(self):
        time.sleep(1 / 30)
        t = time.time() - self.t0
        w, h = self.size
        s = self.surface
        for i in range(0, h, 8):
            c = int(120 + 80 * math.sin(i / 60 + t))
            pygame.draw.rect(s, (c // 2, c // 3 + 40, c), (0, i, w, 8))
        x = w / 2 + math.sin(t) * w / 4
        pygame.draw.circle(s, (240, 200, 160), (int(x), h // 2), 110)  # a "face"
        pygame.draw.circle(s, (40, 40, 40), (int(x) - 38, h // 2 - 25), 14)
        pygame.draw.circle(s, (40, 40, 40), (int(x) + 38, h // 2 - 25), 14)
        pygame.draw.arc(s, (40, 40, 40), (int(x) - 55, h // 2 - 20, 110, 80), math.pi, 2 * math.pi, 6)
        s.blit(self.font.render("FAKE CAMERA", True, (255, 255, 255)), (20, 20))
        return pygame.image.tobytes(s, "RGB"), self.size

    def close(self):
        pass
