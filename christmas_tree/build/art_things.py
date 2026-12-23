"""Sprite pictures: ornaments, toys and badniks.  Each function returns a Block."""

import numpy as np

from . import art_toys as toys
from . import art_tree as tree
from .paint import *
from .sprites import Block

WHITES = [SHADE, T | 6]
DARKS = [T | 1, T | 1, S | 9]
WOOD = [T | 11, T | 10, T | 10]
GOLD3 = [T | 14, T | 13, T | 12]
RED3 = [T | 2, T | 3, T | 4]
ICE = [G | 7, G | 8, G | 9]


class Fig:
    """A little drawing board: shaded shapes with a one-pixel outline."""

    def __init__(self, w, h):
        self.a = canvas(w, h)
        self.h, self.w = h, w

    def fill(self, m, colour, ink=TINK):
        self.a[m] = colour[m] if isinstance(colour, np.ndarray) else colour
        if ink:
            self.a[inner_edge(m)] = ink
        return self

    def ell(self, cx, cy, rx, ry, ramp, ink=TINK, dither=0.0, clip=None):
        y, x = np.mgrid[: self.h, : self.w] + 0.5
        nx, ny = (x - cx) / rx, (y - cy) / ry
        m = nx**2 + ny**2 <= 1
        if clip is not None:
            m &= clip(x, y)
        nz = np.sqrt(np.clip(1 - nx**2 - ny**2, 0, 1))
        v = 0.10 + 0.85 * np.clip(-0.5 * nx - 0.6 * ny + 0.6 * nz, 0, 1)
        return self.fill(m, bands(v, ramp, dither), ink)

    def poly(self, pts, ramp, ink=TINK, light=(-0.8, -0.6)):
        m = polygon(self.w, self.h, pts)
        if not m.any():
            return self
        y, x = np.mgrid[: self.h, : self.w]
        d = x * light[0] + y * light[1]
        lo, hi = d[m].min(), d[m].max()
        v = (d - lo) / max(hi - lo, 1e-6)
        ramp = ramp if isinstance(ramp, (list, tuple)) else [ramp]
        return self.fill(m, bands(v, ramp), ink)

    def bar(self, x0, y0, x1, y1, ramp, ink=TINK, across="x"):
        """A cylinder: light a third of the way across."""
        y, x = np.mgrid[: self.h, : self.w] + 0.5
        m = (x > x0) & (x < x1) & (y > y0) & (y < y1)
        f = (x - x0) / (x1 - x0) if across == "x" else (y - y0) / (y1 - y0)
        v = 1 - np.abs(f - 0.32) * 1.45
        return self.fill(m, bands(np.clip(v, 0, 1), ramp), ink)

    def line(self, pts, width, colour, ink=None):
        im = Image.new("L", (self.w * 4, self.h * 4))
        d = ImageDraw.Draw(im)
        q = [(x * 4, y * 4) for x, y in pts]
        d.line(q, fill=255, width=int(width * 4), joint="curve")
        a = np.asarray(im, np.uint16).reshape(self.h, 4, self.w, 4).sum((1, 3))
        m = a > 255 * 8
        if ink:
            self.a[spread(m) & ~m] = ink
        self.a[m] = colour
        return self

    def dots(self, colour, *points):
        for x, y in points:
            self.a[y, x] = colour
        return self

    def text(self, x, y, rows, colours):
        paste(self.a, from_text(rows, colours), x, y)
        return self

    def on(self, art, x, y, flip=False):
        paste(self.a, art, x, y, flip=flip)
        return self


def rim(art, ink=TINK):
    """Outline a finished picture on the outside where there is room."""
    m = art > 0
    out = art.copy()
    out[spread(m) & ~m] = ink
    return out


def thread_piece():
    """16 pixels of the gold thread that World.thread paints."""
    a = canvas(8, 16)
    a[:, 0] = tree.thread(np.arange(16))
    a[:, 1] = INK
    return a


# --- ornaments ----------------------------------------------------------------
def bauble():
    b = Block("Bauble")
    body = toys.ball(48, "red", cap=False)
    cap = Fig(16, 8).bar(3, 1, 13, 8, GOLD3).a
    cap[0, 6:10] = TINK
    y, x = np.mgrid[:48, :48] + 0.5
    nx, ny = (x - 24) / 23.5, (y - 24) / 23.5
    r2 = nx**2 + ny**2
    nz = np.sqrt(np.clip(1 - r2, 0, 1))
    lat, lon = np.arcsin(np.clip(ny, -1, 1)), np.arctan2(nx, np.maximum(nz, 1e-3))
    v = 0.15 + 0.85 * np.clip(-0.5 * nx - 0.35 * ny + 0.75 * nz, 0, 1)
    wave = 0.20 * (np.abs(((lon * 1.9) % 1) - 0.5) * 4 - 1)
    belt = canvas(48, 48)
    zig = (np.abs(lat - wave) < 0.12) & (r2 < 0.97)
    edge = (np.abs(np.abs(lat) - 0.42) < 0.055) & (r2 < 0.97)
    belt[zig | edge] = bands(v, GOLD3 + [T | 6])[zig | edge]
    under = spread(zig) & ~zig & (r2 < 0.95) & (lat > wave)
    belt[under] = TINK
    belt = belt[8:40]
    link = Fig(16, 16).ell(8, 8, 6.5, 6.5, GOLD3 + [T | 6]).a
    y, x = np.mgrid[:16, :16] + 0.5
    hole = np.hypot(x - 8, y - 8)
    link[hole < 3.6] = TINK
    link[hole < 2.6] = 0
    for name, line in (("red", 0x10), ("blue", 0x00), ("green", 0x20)):
        art = np.where(body > 0, body & 15 | line, 0).astype(np.uint8)
        b.frame(name, (cap, -8, -30), (belt, -24, -16), (art, -24, -24))
    b.frame("link", (link, -8, -8))
    b.frame("thread", (thread_piece(), 0, 0))
    return b


def glass():
    b = Block("Glass")
    d = 56
    y, x = np.mgrid[:d, :d] + 0.5
    r = np.hypot(x - 28, y - 28)
    a = np.rad2deg(np.arctan2(y - 28, x - 28))  # 0 right, 90 down
    out = canvas(d, d)
    out[(r <= 27.5) & (r > 26.3)] = TINK
    out[(r <= 26.3) & (r > 24.6)] = SHADE
    lit = (np.abs((a + 135 + 180) % 360 - 180) < 60) & (r <= 26.3) & (r > 24)
    out[lit] = T | 6
    gloss = (np.abs((a + 135 + 180) % 360 - 180) < 26) & (r <= 22) & (r > 18.5)
    out[gloss] = T | 6
    low = (np.abs((a - 45 + 180) % 360 - 180) < 30) & (r <= 23) & (r > 21.5)
    out[low] = SHADE
    cap = Fig(16, 8).bar(2, 1, 14, 8, GOLD3).a
    b.frame("ball", (cap, -8, -34), (out, -28, -28))
    for n, pts in enumerate(([(1, 13), (7, 0), (15, 9)], [(0, 3), (14, 1), (9, 14)], [(3, 1), (13, 6), (5, 15)])):
        s = Fig(16, 16).poly(pts, [SHADE, T | 6, T | 6]).a
        b.frame(f"bit{n}", s)
    return b


def bulbs():
    b = Block("Bulbs")

    def one(ramp, hot):
        f = Fig(16, 16)
        f.ell(8, 8.5, 7.5, 7.5, ramp)
        if hot is not None:
            y, x = np.mgrid[:16, :16] + 0.5
            m = np.hypot(x - 7, y - 7.5) < 3.4
            f.a[m] = hot
        else:
            f.a[4:6, 4:7] = ramp[-1]
        f.a[7:10, 0] = f.a[7:10, 15] = TINK
        return f.a

    b.frame("dark", one([T | 2, T | 2, T | 3, T | 3, T | 4], None))
    b.frame("dark_lit", one([T | 3, T | 4, T | 5, T | 5], T | 6))
    b.frame("gold", one([T | 14, T | 14, T | 14, T | 13], None))
    b.frame("gold_lit", one([T | 13, T | 12, T | 12, T | 12], T | 6))
    return b


def bumper():
    b = Block("Bumper")
    body = toys.ball(40, "red", cap=False)
    cap = Fig(16, 8).bar(3, 1, 13, 8, GOLD3).a
    gold = toys.star(28)
    lit = toys.star(28, [T | 12, T | 6, T | 6, T | 6])
    b.frame("rest", (gold, -14, -14), (cap, -8, -26), (body, -20, -20))
    b.frame("lit", (lit, -14, -14), (cap, -8, -26), (body, -20, -20))
    b.frame("thread", (thread_piece(), 0, 0))
    return b


def bell():
    b = Block("Bell")

    def draw(tilt):
        big = 4
        f = Fig(48 * big, 48 * big)
        pts = []
        for t in np.linspace(0, 1, 40):  # right profile, crown to lip
            r = 5 + 9 * np.sin(min(t * 2.4, 1) * np.pi / 2) + 6.5 * max(0, t - 0.55) ** 1.6 * 4.2
            pts.append((r, -16 + 32 * t))
        prof = pts + [(-x, y) for x, y in pts[::-1]]
        c, s = np.cos(np.deg2rad(tilt)), np.sin(np.deg2rad(tilt))
        turn = lambda p: ((24 + p[0] * c - p[1] * s) * big, (24 + p[0] * s + p[1] * c) * big)
        m = polygon(f.w, f.h, [turn(p) for p in prof], 1)
        y, x = np.mgrid[: f.h, : f.w] / big - 24
        u, v = x * c + y * s, -x * s + y * c
        width = np.interp(v, [p[1] for p in pts], [p[0] for p in pts])
        k = np.clip(1 - np.abs(u / width + 0.34) * 0.95, 0, 0.999)
        img = bands(k, [T | 14, T | 14, T | 13, T | 12, T | 6])
        img[(v > 9) & (v < 10.2)] = T | 14
        img[(v > 10.2) & (v < 11.6)] = T | 12
        f.a[m] = img[m]
        a = f.a.reshape(48, big, 48, big)[:, 1, :, 1].copy()
        body = a > 0
        a[inner_edge(body)] = TINK
        return a

    for name, tilt in (("mid", 0), ("tilt", 24)):
        k = np.deg2rad(tilt)
        clap = toys.ball(14, "red", cap=False)
        cx, cy = int(-np.sin(k * 0.5) * 22), int(np.cos(k * 0.5) * 18)
        bow = toys.bow(18, toys.RED)
        bx, by = int(np.sin(k) * 17), int(-np.cos(k) * 17)
        b.frame(name, (bow, bx - bow.shape[1] // 2, by - 8), (draw(tilt), -24, -24), (clap, cx - 7, cy - 7))
    return b


def candle():
    b = Block("Candle")
    y, x = np.mgrid[:32, :24]
    f = (x + 0.5) / 24
    stripe = ((y + x // 2 + np.round(2 * np.sin(np.pi * f))) % 16) < 7
    wax = np.where(stripe, T | 3, T | 6)
    wax = np.where(f > 0.70, np.where(stripe, T | 2, SHADE), wax)
    wax = np.where((f > 0.14) & (f < 0.30), np.where(stripe, T | 5, T | 6), wax).astype(np.uint8)
    wax[:, 0] = wax[:, -1] = TINK
    top = canvas(32, 16)
    drip = [9, 11, 12, 11, 8, 6, 5, 5, 7, 10, 13, 14, 14, 13, 10, 7, 5, 4, 5, 7, 9, 10, 9, 7, 5, 5, 7, 9]
    for i, d in enumerate(drip):
        top[2:d, i + 2] = T | 6
        top[max(d - 2, 3) : d, i + 2] = SHADE
    top[inner_edge(top > 0)] = TINK
    for name, tip, w in (("a", 0, 5.0), ("b", 2, 4.4), ("small", 9, 3.0)):
        fl = Fig(16, 24)
        lean = {"a": 1.0, "b": -1.4, "small": 0}[name]
        pts = [(8 + lean, 1 + tip)] + [(8 + w * np.sin(t) + lean * (1 - t / np.pi), 15 - 6 * np.cos(t) * (1 if t > 1.6 else 1.2)) for t in np.linspace(0.5, np.pi, 8)]
        pts += [(16 - px + 2 * lean * 0, py) for px, py in pts[:0:-1]]
        m = polygon(16, 24, pts)
        yy, xx = np.mgrid[:24, :16] + 0.5
        d = np.hypot((xx - 8) / (w * 0.62), (yy - 17) / 5.5)
        fl.fill(m, np.where(d < 0.6, T | 6, np.where(d < 1.15, T | 12, T | 13)).astype(np.uint8), T | 4)
        fl.a[21:24, 7:9] = TINK
        b.frame("flame_" + name, (fl.a, -8, -24))
    b.frame("top", (top, -16, 0))
    b.frame("wax", (wax, -12, 0))
    wick = canvas(8, 8)
    wick[3:8, 3:5] = TINK
    wick[2:4, 3:5] = T | 11
    b.frame("wick", (wick, -4, -6))
    return b


def flake():
    b = Block("Flake")
    f = Fig(48, 24)
    f.poly([(0, 6), (3, 2), (45, 2), (48, 6), (44, 13), (4, 13)], ICE, INK, (0, -1))
    f.a[3:6, 4:44] = G | 9
    for i, (x, h) in enumerate(((6, 6), (13, 9), (21, 7), (28, 10), (36, 7), (42, 5))):
        f.poly([(x - 3, 11), (x + 3, 11), (x, 13 + h)], ICE, INK)
    f.a[9:12, 6:43] = np.where((np.arange(37) // 3) % 2, G | 8, G | 7)
    b.frame("plate", (f.a, -24, -4))
    hub = canvas(48, 48)
    y, x = np.mgrid[:48, :48] - 23.5
    for k in range(6):
        a = np.deg2rad(60 * k + 30)
        u, v = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a)
        arm = (np.abs(v) < 1.6) & (u > 0) & (u < 22)
        for at, ln in ((11, 6), (17, 4.5)):
            w = np.abs(v)
            arm |= (np.abs(u - at - w * 0.6) < 1.3) & (w < ln)
        hub[arm] = G | 9
        hub[arm & (v > 0.3)] = G | 8
    hub[np.hypot(x, y) < 5] = G | 8
    hub[np.hypot(x, y) < 2.6] = G | 9
    b.frame("hub", rim(hub, INK))
    dot = Fig(8, 8).ell(4, 4, 3, 3, ICE, INK).a
    b.frame("dot", dot)
    return b


def cookie():
    """Gingerbread slab that breaks into four."""
    b = Block("Cookie")
    f = Fig(64, 24)
    f.poly([(2, 3), (62, 3), (63, 8), (60, 19), (4, 19), (1, 8)], WOOD, TINK, (0, -1))
    xs = np.arange(4, 60)
    for k, c in ((0, T | 6), (1, T | 6), (2, SHADE)):
        ys = 6 + np.round(1.6 * np.sin(xs * np.pi / 8)).astype(int) + k
        f.a[ys, xs] = c
    for x, c in ((12, T | 15), (25, T | 9), (38, T | 12), (51, T | 15)):
        f.ell(x, 14, 2.6, 2.6, [c, c])
    whole = f.a
    parts = [whole[:, i * 16 : i * 16 + 16] for i in range(4)]
    for n in range(4):  # whole, then what is left while it crumbles from the left
        b.frame(f"left{n}", *[(parts[i], -32 + i * 16, -4) for i in range(n, 4)])
    for i, p in enumerate(parts):
        b.frame(f"part{i}", (p, -8, -4))
    return b


def toggle():
    """Parcels that are only there while their colour is lit."""
    b = Block("Toggle")
    f = Fig(32, 32)
    f.poly([(0, 0), (32, 0), (32, 32), (0, 32)], [T | 3, T | 3, T | 4], TINK)
    f.a[1:9, 1:31] = T | 4
    f.a[1:3, 1:31] = T | 5
    f.a[9] = TINK
    f.a[10:12, 1:31] = T | 2
    f.a[10:31, 26:31] = T | 2
    f.a[1:31, 12:20] = T | 6
    f.a[1:31, 11] = f.a[1:31, 20] = TINK
    f.a[1:31, 18:20] = T | 5
    f.a[9, 12:20] = TINK
    ghost = canvas(32, 32)
    k = np.arange(32) % 8 < 5
    ghost[0, k] = ghost[31, k[::-1]] = ghost[k, 0] = ghost[k[::-1], 31] = T | 4
    ghost[1, k] = ghost[k, 1] = T | 3
    ghost[14:18, 14:18] = T | 3
    for name, line in (("red", 0x10), ("green", 0x20)):
        turn = lambda a: np.where(a > 0, a & 15 | line, 0).astype(np.uint8)
        b.frame(name, turn(f.a))
        b.frame(name + "_off", turn(ghost))
    return b


def seesaw():
    b = Block("Seesaw")
    y, x = np.mgrid[:32, :112] + 0.5
    for name, rise in (("tilt", 20), ("flat", 0)):
        mid = 16 + (x - 56) / 112 * rise
        d = y - mid
        m = (np.abs(d) < 5) & (x > 1) & (x < 111)
        red = ((x + d * 0.8) % 16) < 8
        c = np.where(red, np.where(d < -2, T | 4, np.where(d > 2, T | 2, T | 3)), np.where(d > 2, SHADE, T | 6)).astype(np.uint8)
        a = np.where(m, c, 0).astype(np.uint8)
        a[inner_edge(m)] = TINK
        b.frame(name, (a, -56, -16))
    g = Fig(32, 24)
    g.poly([(3, 24), (5, 10), (11, 2), (21, 2), (27, 10), (29, 24)], [T | 8, T | 8, T | 9, T | 9], TINK)
    for px, py in ((10, 8), (16, 5), (21, 11), (12, 15), (19, 18), (8, 19), (24, 18)):
        g.a[py, px] = T | 6
    b.frame("gum", (g.a, -16, 0))
    w = toys.ball(24, "gold", None, cap=False)
    b.frame("weight", w)
    return b


def jack():
    b = Block("Jack")
    box = Fig(40, 32)
    box.poly([(2, 0), (38, 0), (38, 32), (2, 32)], [T | 3, T | 3, T | 4])
    box.a[1:31, 32:37] = T | 2
    box.a[1:3, 3:37] = T | 2
    box.on(toys.star(20), 10, 7)
    lid = Fig(40, 8).bar(0, 0, 40, 8, GOLD3, across="y").a
    bow = toys.bow(16, toys.RED)
    head = Fig(24, 32)
    head.poly([(12, 0), (4, 13), (20, 13)], [T | 8, T | 9, T | 9])  # hat
    head.ell(12, 2.5, 2.6, 2.6, [T | 12, T | 6])
    head.ell(12, 18, 9.5, 8, [T | 7, T | 6, T | 6])
    head.ell(3.5, 17, 3.4, 4, [T | 3, T | 4])
    head.ell(20.5, 17, 3.4, 4, [T | 3, T | 4])
    head.a[14:18, 8:10] = head.a[14:18, 14:16] = TINK
    head.ell(12, 19.5, 2.8, 2.4, [T | 15, T | 5])
    head.line([(7, 22), (12, 24), (17, 22)], 1.2, T | 3)
    ruff = Fig(24, 8)
    for i in range(4):
        ruff.ell(3 + i * 6, 4, 3.4, 3.6, [T | 13, T | 12])
    coil = canvas(16, 16)
    for k in range(0, 16, 5):
        for i in range(14):
            yy = k + int(2.0 * i / 14)
            if yy + 1 < 16:
                coil[yy, i + 1] = T | 6 if 3 < i < 8 else SHADE
                coil[yy + 1, i + 1] = TINK
    lidup = Fig(16, 40).bar(4, 0, 12, 40, GOLD3).a
    snow = snow_foot(24)[:6]
    foot = (snow, -24, 12), (snow[:, ::-1], 0, 12)
    b.frame("rest", *foot, (bow, -bow.shape[1] // 2, -31), (lid, -20, -20), (box.a, -20, -16))
    b.frame("up", *foot, (lidup, 14, -54), (head.a, -12, -84), (ruff.a, -12, -58), (coil, -8, -51), (coil, -8, -36), (coil, -8, -21), (box.a, -20, -16))
    b.frame("half", *foot, (lidup, 14, -54), (head.a, -12, -66), (ruff.a, -12, -40), (coil, -8, -33), (coil, -8, -21), (box.a, -20, -16))
    shut, _ = toys.gift(40, 36, toys.GREEN, toys.GOLD, "none", lid=9, topped=False)
    b.frame("shut", *foot, (bow, -bow.shape[1] // 2, -31), (shut, -20, -20))
    return b


def twig():
    b = Block("Twig")
    for name, sag in (("rest", 0), ("bent", 9), ("whip", -7)):
        a = canvas(72, 48)
        xs = np.arange(0, 60)
        ys = 16 + np.round(sag * (xs / 59) ** 1.6).astype(int)
        for k, at in enumerate((14, 34, 52)):
            tree.put_frond(a, at, ys[at] + 1, ramp=tuple(tree.BRIGHT), length=18, half=52, lean=(k - 1) * -10)
        tree.put_frond(a, 57, ys[-1] + 3, ramp=tuple(tree.BRIGHT), length=15, lean=62)
        tree.snow_line(a, xs, ys, 5, (False, True))
        b.frame(name, (a, -36, -20))
    return b


def drum():
    b = Block("Drum")
    f = Fig(64, 40)
    y, x = np.mgrid[:40, :64] + 0.5
    nx = (x - 32) / 31
    bow_ = 4 * np.sqrt(np.clip(1 - nx**2, 0, 1))
    side = (np.abs(nx) < 1) & (y > 6) & (y < 33 + bow_)
    v = np.clip(1 - np.abs(nx + 0.35) * 0.85, 0, 1)
    f.fill(side, bands(v, [T | 2, T | 3, T | 4, T | 4]))
    zig = np.abs((x - 0.5) % 16 - 8) * 1.9 + 12
    for off in (0, 1):
        m = side & (np.abs(y - zig - bow_ * 0.8 - off) < 0.9)
        f.a[m] = T | 12 if off == 0 else T | 14
    for lo, hi in ((29, 34), (7, 12)):
        m = (np.abs(nx) < 1) & (y > lo + bow_ - 1) & (y < hi + bow_)
        f.fill(m, bands(v, GOLD3 + [T | 6]))
    top = f.a.copy()
    skin = Fig(64, 16)
    skin.ell(32, 7, 31.5, 5.5, [SHADE, T | 6, T | 6], TINK)
    skin2 = Fig(64, 16)
    skin2.ell(32, 7, 31.5, 5.5, [SHADE, SHADE, T | 6], TINK)
    skin2.ell(32, 8, 18, 3, [T | 12, T | 6], None)
    b.frame("rest", (skin.a, -32, -20), (top, -32, -16))
    b.frame("hit", (skin2.a, -32, -20), (top, -32, -16))
    return b


def hook():
    b = Block("Hook")
    c = toys.cane(40, 9, 7)
    c = c[::-1]
    wheel = Fig(16, 16).ell(8, 8, 7.5, 7.5, GOLD3 + [T | 6]).ell(8, 8, 2.5, 2.5, RED3).a
    b.frame("hook", (wheel, -8, -8), (c, -4, 2))
    return b


def push_gift():
    b = Block("PushGift")
    art, up = toys.gift(40, 34, toys.BLUE, toys.WHITE_S, "stars", lid=9)
    gift = (art, -20, -15 - up)  # it stands a little way into the snow, like all the others
    b.frame("gift", (snow_foot(24), -24, 14), (snow_foot(24)[:, ::-1], 0, 14), gift)
    b.frame("half", (snow_foot(24), -24, 14), gift)  # its right side is on the button's plate
    b.frame("set", gift)
    return b


def snow_foot(w):
    """Half of the snow that lies against something's foot: high at the outside."""
    a = canvas(w, 8)
    for x in range(w):
        t = int(round(3.2 - 3.6 * np.exp(-((x - 4) / 5.0) ** 2) + 0.9 * np.sin(x * 0.9)))
        t = max(t, 0) + (max(0, 3 - x) if x < 3 else 0)
        a[t:, x] = SNOW[2]
        a[t, x] = SNOW[1]
    return a


def button():
    b = Block("Button")
    base = Fig(48, 8).bar(0, 0, 48, 8, GOLD3, across="y").a  # wider than the present
    cap = Fig(24, 8)
    cap.poly([(1, 8), (1, 4), (4, 0), (20, 0), (23, 4), (23, 8)], [T | 3, T | 4, T | 5], TINK, (0, -1))
    low = Fig(24, 8).poly([(1, 8), (2, 4), (22, 4), (23, 8)], [T | 2, T | 3], TINK, (0, -1)).a
    b.frame("up", (cap.a, -12, -6), (base, -24, 2))
    b.frame("down", (low, -12, -6), (base, -24, 2))
    return b


def gate():
    b = Block("Gate")
    pole = toys.candy(16, 32)
    knob = Fig(16, 8).bar(0, 0, 16, 8, GOLD3, across="y").a
    layers = []
    for x in (-16, 0):
        layers += [(knob, x, -48), (knob, x, 40), (pole, x, -40), (pole, x, -8), (pole[:16], x, 24)]
    b.frame("bars", *layers)
    return b


def wreck():
    b = Block("Wreck")
    d = 64
    art = toys.ball(d, "silver", None, cap=False)
    y, x = np.mgrid[:d, :d] + 0.5
    nx, ny = (x - 32) / 31.5, (y - 32) / 31.5
    r2 = nx**2 + ny**2
    nz = np.sqrt(np.clip(1 - r2, 0, 1))
    lat = np.arcsin(np.clip(ny, -1, 1))
    v = 0.15 + 0.85 * np.clip(-0.5 * nx - 0.4 * ny + 0.7 * nz, 0, 1)
    m = (np.abs(lat) < 0.28) & (r2 < 0.97)
    art[m] = bands(v, [S | 2, S | 3, S | 4, S | 5])[m]
    e = (np.abs(np.abs(lat) - 0.31) < 0.045) & (r2 < 0.97)
    art[e] = SINK
    for k in range(-2, 3):
        cx = 32 + 31.5 * np.sin(k * 0.55)
        w = 3.0 * np.cos(k * 0.55)
        m = ((x - cx) / w) ** 2 + ((y - 32) / 3.0) ** 2 < 1
        art[m] = S | 15
        art[inner_edge(m)] = SINK
    b.frame("ball", art)
    ring = Fig(8, 8).ell(4, 4, 3.8, 3.8, [S | 9, S | 8, S | 6], SINK).a
    ring[3:5, 3:5] = 0
    b.frame("link", ring)
    return b


def wall():
    b = Block("Wall")
    f = Fig(32, 32)
    y, x = np.mgrid[:32, :32]
    row = y // 16
    xx = (x + row * 8) % 16
    f.a[:] = np.where((xx < 3) | (y % 16 < 3), T | 10, T | 10)
    f.a[(xx >= 13) | (y % 16 >= 13)] = T | 11
    ice = (xx == 15) | (xx == 0) | (y % 16 == 15) | (y % 16 == 0)
    f.a[ice] = T | 6
    f.a[(xx == 1) | (y % 16 == 1)] = np.where(ice, T | 6, SHADE)[(xx == 1) | (y % 16 == 1)]
    for cx, cy, c in ((8, 8, T | 15), (24, 8, T | 9), (16, 24, T | 12), (0, 24, T | 9), (32, 24, T | 9)):
        f.ell(cx, cy, 2.6, 2.6, [c, c, T | 6])
    a = f.a
    a[:, 0] = a[:, 31] = TINK
    b.frame("block", a)
    b.frame("chunk", a[:16, :16])
    return b


def spool():
    b = Block("Spool")
    rimv = Fig(8, 56).bar(0, 0, 8, 56, GOLD3 + [T | 6], across="y").a
    for name, shift in (("a", 0), ("b", 3)):
        w = canvas(48, 48)
        y, x = np.mgrid[:48, :48] + 0.5
        f = y / 48
        v = np.clip(1 - np.abs(f - 0.30) * 1.35, 0, 0.999)
        w[:] = bands(v, [T | 2, T | 3, T | 4, T | 5])
        a = np.arccos(np.clip(1 - 2 * f, -1, 1)) / np.pi * 8  # turn of the surface
        edge = ((a + shift / 6 + (x // 12) * 0.5) % 1) < 0.16
        w[edge] = T | 2
        w[(x.astype(int) % 12) == 0] = TINK
        w[0] = w[-1] = TINK
        b.frame(name, (rimv, -32, -28), (rimv, 24, -28), (w, -24, -24))
    return b


def engine():
    b = Block("Engine")
    f = Fig(96, 72)
    G4 = [T | 8, T | 8, T | 9]
    f.poly([(78, 56), (95, 66), (95, 69), (76, 69)], GOLD3)  # cow catcher
    f.bar(30, 26, 80, 52, [T | 2, T | 3, T | 4, T | 5, T | 4], across="y")  # boiler
    for bx in (42, 58, 72):
        f.bar(bx, 26, bx + 5, 52, GOLD3 + [T | 6], across="y")
    f.ell(80, 39, 6, 13, GOLD3 + [T | 6])  # front plate
    f.ell(82, 39, 3, 5, [T | 6, T | 12])
    f.poly([(62, 26), (64, 14), (60, 4), (78, 4), (74, 14), (76, 26)], [T | 1, S | 9, S | 9], TINK)
    f.a[14:26, 65:73] = T | 2
    f.a[14:26, 66:69] = T | 4
    f.bar(58, 2, 80, 8, GOLD3, across="y")
    f.ell(50, 24, 6, 7, GOLD3 + [T | 6])  # dome
    f.poly([(6, 10), (34, 10), (34, 56), (6, 56)], [T | 3, T | 3, T | 4])  # cab
    f.a[18:34, 12:28] = TINK
    f.a[19:33, 13:27] = T | 12
    f.a[19:33, 19:21] = TINK
    f.a[19:23, 13:19] = T | 6
    f.a[44:47, 7:33] = T | 12
    f.bar(2, 4, 38, 12, G4 + [T | 6], across="y")  # roof
    f.poly([(4, 52), (82, 52), (82, 60), (4, 60)], [T | 14, T | 13, T | 12], TINK, (0, -1))
    wheel = Fig(24, 24)
    wheel.ell(12, 12, 11.5, 11.5, [T | 2, T | 3, T | 4]).ell(12, 12, 8, 8, [T | 6, T | 6]).ell(12, 12, 3, 3, GOLD3)
    small = Fig(16, 16).ell(8, 8, 7.5, 7.5, [T | 2, T | 3, T | 4]).ell(8, 8, 4.5, 4.5, [T | 6, T | 6]).ell(8, 8, 2, 2, GOLD3)
    spoke = [Fig(24, 24), Fig(24, 24)]
    a0 = wheel.a.copy()
    a1 = wheel.a.copy()
    for a, turn in ((a0, 0), (a1, 45)):
        y, x = np.mgrid[:24, :24] + 0.5
        for k in (0, 90):
            t = np.deg2rad(k + turn)
            d = np.abs((x - 12) * np.sin(t) - (y - 12) * np.cos(t))
            r = np.hypot(x - 12, y - 12)
            a[(d < 1.1) & (r < 8) & (r > 3)] = T | 3
    for name, w in (("a", a0), ("b", a1)):
        b.frame(name, (w, -40, 12), (w, -14, 12), (small.a, 14, 20), (f.a, -48, -36))
    return b


def wagon():
    b = Block("Wagon")
    f = Fig(72, 32)
    f.poly([(2, 4), (70, 4), (66, 24), (6, 24)], [T | 8, T | 8, T | 9], TINK, (-0.3, -1))
    for i in range(3):
        cx = 17 + i * 19
        f.a[10:20, cx - 6 : cx + 6] = 0
        f.poly([(cx - 7, 9), (cx + 7, 9), (cx + 6, 20), (cx - 6, 20)], [T | 3, T | 4], TINK)
        f.on(toys.star(10), cx - 5, 9)
    f.bar(0, 1, 72, 7, GOLD3 + [T | 6], across="y")
    f.bar(4, 22, 68, 27, GOLD3, across="y")
    wheels = []
    for turn in (0, 45):
        w = Fig(16, 16).ell(8, 8, 7.5, 7.5, [T | 2, T | 3, T | 4]).ell(8, 8, 5, 5, [T | 6, T | 6])
        y, x = np.mgrid[:16, :16] + 0.5
        for k in (0, 90):
            t = np.deg2rad(k + turn)
            d = np.abs((x - 8) * np.sin(t) - (y - 8) * np.cos(t))
            w.a[(d < 0.9) & (np.hypot(x - 8, y - 8) < 5)] = T | 3
        w.ell(8, 8, 2, 2, GOLD3)
        wheels.append(w.a)
    for name, w in zip("ab", wheels):
        b.frame(name, (w, -28, 8), (w, 12, 8), (f.a, -36, -16))
    return b


def icicle():
    b = Block("Icicle")
    f = Fig(16, 32).poly([(1, 0), (15, 0), (13, 10), (10, 20), (8, 31), (6, 20), (3, 10)], ICE, INK, (-1, 0))
    f.a[2:18, 5] = G | 9
    b.frame("whole", f.a)
    c = Fig(8, 8).poly([(1, 1), (7, 2), (3, 7)], ICE, INK).a
    b.frame("bit", c)
    return b


def goal_star():
    b = Block("Star")
    big = toys.star(72, [T | 14, T | 13, T | 12, T | 6])
    b.frame("star", big)
    return b


def effects():
    b = Block("Effects")
    sizes = (2, 5, 7, 4)
    for n, r in enumerate(sizes):
        a = canvas(16, 16)
        a[8 - r : 8 + r, 7:9] = T | 6
        a[7:9, 8 - r : 8 + r] = T | 6
        if r > 4:
            a[6:10, 6:10] = T | 6
            for t in ((8 - r, 7), (7 + r, 7), (7, 8 - r), (7, 7 + r)):
                a[t[0] : t[0] + (2 if t[0] == 7 else 1), t[1] : t[1] + (2 if t[1] == 7 else 1)] = T | 12
        b.frame(f"spark{n}", a)
    for n, r in enumerate((4, 6, 7.5, 7)):
        f = Fig(16, 16).ell(8, 8, r, r, [SHADE, T | 6, T | 6])
        if n == 3:
            f.a[::2, ::2] = 0
            f.a[1::2, 1::2] = 0
        b.frame(f"puff{n}", f.a)
    rng = np.random.default_rng(4)
    for n in range(4):
        a = canvas(16, 16)
        for k in range(9):
            t = k * 2 * np.pi / 9 + 0.2
            q = 2 + n * 1.7 + rng.random()
            s = (3, 3, 2, 1)[n]
            cx, cy = int(8 + np.cos(t) * q), int(8 + np.sin(t) * q)
            a[max(cy - s // 2, 0) : cy - s // 2 + s, max(cx - s // 2, 0) : cx - s // 2 + s] = G | 9 if k % 3 else G | 8
        b.frame(f"poof{n}", a)
    note = from_text(["...kkk..", "...kwwk.", "...kwkwk", "...kwkk.", ".kkkwk..", "kwwwwk..", "kwwwwk..", ".kkkk..."], {"k": TINK, "w": T | 12})
    b.frame("note0", note)
    b.frame("note1", recolour(note, {T | 12: T | 6}))
    big = from_text(["...w....", ".w.w.w..", "..www...", "wwwwwww.", "..www...", ".w.w.w..", "...w....", "........"], {"w": G | 9})
    dot = canvas(8, 8)
    dot[3:5, 3:5] = G | 9
    dot2 = canvas(8, 8)
    dot2[2:5, 3:6] = G | 9
    dot2[4, 3:6] = G | 8
    b.frame("snow0", dot)
    b.frame("snow1", dot2)
    b.frame("snow2", big)
    return b


# --- badniks ------------------------------------------------------------------
def nutcracker():
    b = Block("Nutcracker")
    f = Fig(32, 40)
    f.poly([(8, 1), (24, 1), (25, 13), (7, 13)], [T | 1, T | 1, S | 9])  # hat
    f.a[2:12, 10:12] = T | 11
    f.bar(6, 11, 26, 15, GOLD3, across="y")
    f.ell(16, 7, 3.4, 3.4, GOLD3 + [T | 6])
    f.poly([(8, 14), (24, 14), (24, 25), (8, 25)], [T | 10, T | 10, T | 10])  # face
    f.a[16:19, 11:14] = f.a[16:19, 18:21] = T | 6
    f.a[17:19, 12:14] = f.a[17:19, 18:20] = TINK
    f.a[15, 10:14] = f.a[15, 18:22] = TINK
    f.a[18:21, 15:17] = T | 4
    f.poly([(6, 17), (9, 15), (9, 25), (5, 26)], [SHADE, T | 6])  # hair
    f.poly([(23, 15), (26, 17), (27, 26), (23, 25)], [SHADE, T | 6])
    f.poly([(6, 26), (26, 26), (28, 40), (4, 40)], RED3)  # coat
    f.a[27:39, 15:17] = T | 12
    for yy in (29, 33, 37):
        f.a[yy, 11:21] = T | 13
    f.ell(5, 28, 4, 3, GOLD3)
    f.ell(27, 28, 4, 3, GOLD3)
    f.bar(2, 29, 7, 39, RED3)
    f.bar(25, 29, 30, 39, RED3)
    jaw = Fig(16, 8)
    jaw.poly([(1, 0), (15, 0), (13, 7), (3, 7)], [T | 6, T | 6])
    jaw.a[0:2, 3:13] = T | 6
    jaw.a[1, 3:13:2] = TINK
    gape = Fig(16, 8)
    gape.a[0:3, 3:13] = T | 2
    gape.poly([(1, 2), (15, 2), (13, 8), (3, 8)], [T | 6, T | 6])
    gape.a[2, 3:13:2] = TINK
    legs = []
    for lift in ((0, 3), (0, 0), (3, 0)):
        l = Fig(32, 16)
        for x, up in zip((7, 17), lift):
            l.bar(x, 0, x + 8, 9 - up, [SHADE, T | 6])
            l.poly([(x - 1, 8 - up), (x + 8, 8 - up), (x + 11, 14 - up), (x - 1, 14 - up)], [T | 1, S | 9])
            l.a[9 - up, x : x + 7] = T | 11
        legs.append(l.a)
    for n, l in enumerate(legs):
        b.frame(f"walk{n}", (jaw.a, -8, -2), (f.a, -16, -24), (l, -16, 16))
    b.frame("spit", (gape.a, -8, -1), (f.a, -16, -24), (legs[1], -16, 16))
    nut = Fig(16, 16).ell(8, 8, 5.5, 6, [T | 11, T | 10, T | 6])
    nut.a[4:12, 8] = T | 11
    b.frame("nut", nut.a)
    return b


def bellbat():
    b = Block("Bellbat")
    f = Fig(24, 24)
    f.poly([(12, 1), (17, 3), (19, 9), (20, 15), (23, 19), (1, 19), (4, 15), (5, 9), (7, 3)], GOLD3 + [T | 6], TINK, (-1, -0.1))
    f.bar(1, 16, 23, 20, GOLD3 + [T | 6])
    f.ell(12, 20.5, 3, 3, RED3)
    f.poly([(6, 8), (11, 11), (10, 14), (6, 13)], [T | 15, T | 15])
    f.poly([(18, 8), (13, 11), (14, 14), (18, 13)], [T | 15, T | 15])
    f.dots(T | 6, (9, 11), (14, 11))
    f.poly([(6, 5), (4, 0), (9, 2)], [T | 13, T | 12])
    f.poly([(18, 5), (20, 0), (15, 2)], [T | 13, T | 12])
    up = Fig(24, 24).poly([(24, 15), (17, 3), (1, 0), (4, 6), (3, 9), (9, 11), (9, 15), (16, 15), (17, 19), (24, 18)], RED3).a
    down = Fig(24, 24).poly([(24, 5), (13, 6), (1, 15), (6, 15), (6, 20), (12, 16), (14, 21), (19, 14), (24, 12)], RED3).a
    b.frame("hang", f.a)
    b.frame("up", f.a, (up, -31, -16), (up[:, ::-1], 7, -16))
    b.frame("down", f.a, (down, -31, -8), (down[:, ::-1], 7, -8))
    return b


def snowman():
    b = Block("Snowman")
    W3 = [SHADE, T | 6, T | 6]

    def body(throw):
        f = Fig(48, 48)
        f.ell(24, 37, 13.5, 11, W3)
        f.ell(24, 21, 9.5, 9, W3)
        f.poly([(14, 25), (34, 25), (34, 30), (14, 30)], RED3, TINK, (0, -1))
        f.poly([(29, 28), (34, 28), (35, 39), (30, 39)], RED3)
        f.a[37:39, 31:34] = T | 6
        f.bar(12, 12, 36, 15, [T | 1, S | 9], across="y")
        f.poly([(16, 2), (32, 2), (31, 13), (17, 13)], [T | 1, T | 1, S | 9])
        f.a[9:12, 17:31] = T | 9
        f.a[18:21, 18:20] = f.a[18:21, 25:27] = TINK
        f.poly([(20, 21), (22, 23), (11, 25)], [T | 10, T | 10, T | 6])
        for yy in (34, 39):
            f.ell(20, yy, 1.8, 1.8, [T | 1, T | 1])
        if throw:
            f.line([(34, 33), (41, 22), (45, 21)], 1.6, T | 11, TINK)
            f.line([(41, 22), (42, 17)], 1.4, T | 11, TINK)
        else:
            f.line([(34, 34), (43, 38), (46, 42)], 1.6, T | 11, TINK)
        f.line([(14, 34), (6, 30), (3, 26)] if not throw else [(14, 34), (6, 38), (3, 42)], 1.6, T | 11, TINK)
        return f.a

    b.frame("rest", body(False))
    b.frame("throw", body(True))
    b.frame("ball", Fig(16, 16).ell(8, 8, 6, 6, W3).a)
    return b


def snow_egg():
    """Somebody has built a certain doctor out of snow."""
    b = Block("SnowEgg")
    W3 = [SHADE, SHADE, T | 6, T | 6, T | 6]
    f = Fig(72, 48)  # twig arms, a snowball and his coat; its middle at (36, 20)
    for side in (-1, 1):
        f.line([(36 + side * 22, 18), (36 + side * 30, 11), (36 + side * 34, 3)], 1.8, T | 11, TINK)
        f.line([(36 + side * 30, 11), (36 + side * 35, 11)], 1.4, T | 11, TINK)
    f.ell(36, 24, 26, 22, W3)
    snow = f.a.copy()
    f.ell(36, 24, 26, 22, [T | 2, T | 3, T | 3, T | 4, T | 4])
    y, x = np.mgrid[:48, :72] + 0.5
    gap = 3 + np.maximum(y - 6, 0) * 0.42  # the coat falls open towards the hem
    open_, hem = np.abs(x - 36) < gap, y > 35 - (np.abs(x - 36) - 14) * 0.25
    bare = (open_ | hem) & (snow > 0)
    f.a[bare] = snow[bare]
    coat = (f.a > 0) & ~bare & (snow > 0) & (y > 3)
    f.a[coat & spread(bare) & (f.a != TINK)] = T | 12
    for yy in (20, 29):
        f.ell(36, yy, 2.4, 2.4, [T | 1, T | 1])
    body = f.a
    f = Fig(40, 40)  # a bald head with goggles pushed up
    f.ell(20, 21, 17.5, 18, W3)
    f.poly([(4, 13), (36, 13), (35, 9), (5, 9)], [T | 11, T | 11, T | 10], TINK, (0, -1))
    for xx in (12, 28):
        f.ell(xx, 10, 6, 5.5, GOLD3).ell(xx, 10, 3.8, 3.4, [SHADE, T | 6, T | 6])
    head = f.a
    f = Fig(72, 32)  # a moustache like that has only one owner
    for side in (-1, 1):
        pts = [(0, 9), (5, 4), (13, 2), (22, 5), (34, 0), (28, 9), (35, 11), (26, 14), (31, 20), (20, 18), (20, 25), (12, 20), (8, 25), (3, 19), (0, 20)]
        f.poly([(36 + side * x, y) for x, y in pts], [T | 11, T | 10, T | 10, T | 10], TINK, (-0.1, -1))
        for bend in (0, 5, 10):
            f.line([(36 + side * 7, 10 + bend), (36 + side * 15, 9 + bend), (36 + side * (25 - bend), 11 + bend * 0.8)], 1, T | 11)
    f.ell(36, 9, 6.5, 6, [T | 3, T | 4, T | 5, T | 5])
    tache = f.a
    f = Fig(32, 16)  # and so have the glasses
    for xx in (8, 24):
        f.ell(xx, 8, 7, 6.2, [T | 1, T | 1])
        f.a[4:6, xx - 4 : xx] = f.a[6:8, xx - 5 : xx - 3] = T | 6
        f.a[10:11, xx + 1 : xx + 4] = T | 11
    f.line([(14, 7), (18, 7)], 1.4, T | 1)
    specs = f.a
    clod = Fig(16, 16).ell(8, 8, 7, 6.5, W3).a
    for name, d in (("a", 0), ("b", 2)):
        b.frame(name, (tache, -36, -21 + d), (specs, -16, -28 + d), (head, -20, -40 + d), (body, -36, -10))
    b.frame("tache", tache)
    b.frame("specs", specs)
    b.frame("clod", clod)
    return b


def gingerman():
    b = Block("Gingerman")

    def draw(pose):
        f = Fig(32, 40)
        legs = {0: ((11, 36), (21, 36)), 1: ((5, 34), (25, 37)), 2: ((12, 38), (20, 31))}[pose]
        arms = {0: ((5, 25), (27, 25)), 1: ((6, 28), (28, 18)), 2: ((4, 19), (27, 29))}[pose]
        for (x, y), sx in zip(legs, (13, 19)):
            f.line([(sx, 28), (x, y)], 7, T | 10, TINK)
        for (x, y), sx in zip(arms, (12, 20)):
            f.line([(sx, 21), (x, y)], 6, T | 10, TINK)
        f.ell(16, 24, 7, 8, WOOD)
        f.ell(16, 11, 9.5, 9, WOOD)
        for (x, y), sx in zip(legs, (13, 19)):
            f.line([(sx, 28), (x, y)], 5, T | 10)
            f.line([(x - 2, y - 2), (x + 2, y - 2)], 1.2, T | 6)
        for (x, y), sx in zip(arms, (12, 20)):
            f.line([(sx, 21), (x, y)], 4, T | 10)
        for (x, y) in arms:
            f.dots(T | 6, (x, y - 1), (x, y), (x, y + 1))
        f.a[8:11, 11:14] = f.a[8:11, 18:21] = T | 6
        f.a[9:11, 12:14] = f.a[9:11, 19:21] = TINK
        f.a[6:8, 10:14] = f.a[6:8, 18:22] = TINK
        f.line([(11, 14), (16, 16), (21, 14)], 1.4, T | 6)
        f.ell(16, 21, 1.8, 1.8, [T | 15, T | 15], None)
        f.ell(16, 26, 1.8, 1.8, [T | 9, T | 9], None)
        return f.a

    for n in range(3):
        b.frame(f"run{n}", (draw(n), -16, -20))
    return b


def reinbuzz():
    b = Block("Reinbuzz")

    def draw(lit, flame):
        f = Fig(56, 40)
        for pts in ([(16, 12), (12, 5), (6, 2)], [(12, 6), (14, 1)], [(19, 11), (22, 4), (28, 2)], [(22, 5), (19, 0)]):
            f.line(pts, 1.8, T | 11, TINK)
        f.poly([(20, 16), (44, 14), (50, 20), (44, 27), (22, 28)], GOLD3 + [T | 6], TINK, (0, -1))
        for x in (30, 38):
            f.bar(x, 14, x + 4, 28, RED3, across="y")
        f.poly([(26, 27), (38, 27), (34, 34), (28, 34)], [T | 11, T | 10])
        f.ell(16, 18, 9, 8, WOOD)
        f.ell(10, 21, 6, 5, [T | 10, T | 10])
        f.ell(5, 20, 4, 4, [T | 15, T | 5, T | 6] if lit else [T | 2, T | 3, T | 4])
        f.a[14:18, 13:16] = T | 6
        f.a[15:18, 13:15] = TINK
        f.poly([(20, 12), (26, 9), (24, 15)], [T | 11, T | 10])
        f.poly([(49, 16), (55 if flame else 52, 20), (49, 24)], [T | 13, T | 12, T | 6], T | 4)
        f.poly([(30, 14), (42, 2), (47, 3), (40, 14)], [SHADE, T | 6])
        return f.a

    b.frame("fly0", (draw(False, False), -28, -20))
    b.frame("fly1", (draw(False, True), -28, -20))
    b.frame("aim", (draw(True, True), -28, -20))
    b.frame("shot0", Fig(16, 16).ell(8, 8, 5, 5, [T | 15, T | 5, T | 6], T | 3).a)
    b.frame("shot1", Fig(16, 16).ell(8, 8, 3.5, 3.5, [T | 12, T | 6], T | 13).a)
    return b


def orbauble():
    b = Block("Orbauble")
    body = toys.ball(28, "blue", None, cap=False).copy()
    f = Fig(28, 28)
    f.a[:] = body
    f.poly([(4, 9), (12, 13), (11, 17), (5, 16)], [S | 15, S | 15], SINK)
    f.poly([(24, 9), (16, 13), (17, 17), (23, 16)], [S | 15, S | 15], SINK)
    f.dots(S | 12, (9, 14), (9, 15), (18, 14), (18, 15))
    cap = Fig(8, 8).bar(0, 1, 8, 8, GOLD3).a
    b.frame("body", (cap, -4, -20), (f.a, -14, -14))
    ball = canvas(16, 16)
    y, x = np.mgrid[:16, :16] - 7.5
    r, a = np.hypot(x, y), np.arctan2(y, x)
    m = r < 4.6 + 2.8 * np.abs(np.cos(a * 4)) ** 2.2
    ball[m] = S | 8
    ball[m & (x + y < -2)] = S | 7
    ball[inner_edge(m)] = SINK
    ball[5:7, 5:7] = S | 6
    b.frame("spike", ball)
    return b


from .lettering import logo, merry  # noqa: E402

ALL = [
    logo, merry,
    bauble, glass, bulbs, bumper, bell, candle, flake, cookie, toggle, seesaw, jack, twig, drum, hook, push_gift, button,
    gate, wreck, wall, spool, engine, wagon, icicle, goal_star, effects, nutcracker, bellbat, snowman, snow_egg, gingerman, reinbuzz,
    orbauble,
]
