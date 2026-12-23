"""Bench: run the built act from Python - warp, press buttons, take pictures.

Used while developing and by the tests; not needed to play.
"""

import numpy as np
from PIL import Image

from .. import machine, rom
from . import overlay


class Bench(machine.Machine):
    def __init__(self, path=None, extra=()):
        super().__init__(rom.build(path, extra=extra))
        self.sym = overlay.own_symbols() if (overlay.GEN / "symbols.json").exists() else {}
        self.start()
        self.home = self.save()
        self.lag = 0
        self.peak = 0

    def step(self, buttons=(), frames=1):
        if self.opening is not None:
            self.opening += [tuple(buttons)] * frames
        super().step(buttons, frames)

    opening = None  # while a list: every button pressed since power-on

    def start(self, title_frames=90):
        """From power-on through the title to the moment Sonic can move."""
        self.opening = []
        for _ in range(300):
            self.step()
            if self.u8(0xF600) == 4:
                break
        self.step(frames=title_frames)
        self.title = self.picture()
        self.step(["START"], 3)
        for _ in range(400):
            self.step()
            if self.u8(0xF600) == 0x0C:
                break
        self.step(frames=40)
        self.card = self.picture()
        self.step(frames=200)  # the title card's art makes way for explosions and animals
        self.opening, self.before = None, self.opening

    def var(self, name):
        return self.u16(self.sym[name] & 0xFFFF)

    def warp(self, x, y, settle=6):
        self.poke16(self.sym["xv_warpx"], x)
        self.poke16(self.sym["xv_warpy"], y)
        self.poke16(self.sym["xv_warp"], 1)
        self.step(frames=settle)

    def look(self, x, y):
        """Park the camera with its top left corner at (x, y), Sonic held still."""
        self.poke8(0xF7C8, 0x81)  # f_playerctrl: Sonic's own code off, nothing touches him
        self.poke16(self.sym["xv_camlock"], 1)
        self.poke16(self.sym["xv_warpx"], x + 160)
        self.poke16(self.sym["xv_warpy"], y + 96)
        self.poke16(self.sym["xv_warp"], 1)
        self.step(frames=6)

    def play(self, script, watch=None):
        """script: [(buttons, frames), ...]; tracks missed frames and CPU load."""
        for buttons, frames in script:
            for _ in range(frames):
                before = self.u16(0xFE04)
                self.step(buttons)
                if self.u16(0xFE04) == before:
                    self.lag += 1
                line = self.var("xv_load") >> 8
                self.peak = max(self.peak, line if line < 224 else 0)
                if watch:
                    watch(self)

    def picture(self, scale=1):
        im = Image.fromarray(np.asarray(self.screen))
        return im.resize((im.width * scale, im.height * scale), 0) if scale > 1 else im


def sheet(pictures, columns=3):
    w, h = pictures[0].size
    rows = -(-len(pictures) // columns)
    out = Image.new("RGB", (w * columns + 4 * (columns - 1), h * rows + 4 * (rows - 1)), (60, 60, 60))
    for i, im in enumerate(pictures):
        out.paste(im, ((i % columns) * (w + 4), (i // columns) * (h + 4)))
    return out
