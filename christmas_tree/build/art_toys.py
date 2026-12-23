"""Brushes for presents, sweets and ornaments (scenery and sprites share them)."""

from functools import lru_cache

import numpy as np

from .paint import *

# paper: (dark, mid, light, highlight, outline); ribbon: (dark, mid, light)
RED = (T | 2, T | 3, T | 4, T | 5, TINK)
GREEN = (T | 8, T | 8, T | 9, T | 6, TINK)
GOLD = (T | 14, T | 13, T | 12, T | 6, TINK)
WHITE = (SHADE, T | 6, T | 6, T | 6, TINK)
BROWN = (T | 11, T | 10, T | 10, T | 6, TINK)
BLUE = (S | 2, S | 3, S | 4, S | 5, SINK)
STEEL = (S | 9, S | 8, S | 7, S | 6, SINK)
BLUE_RIBBON = (S | 11, S | 15, S | 15, S | 6, SINK)  # yellow, for blue paper
WHITE_S = (S | 7, S | 6, S | 6, S | 6, SINK)

STAR16 = ["......xx........", "......xx........", ".....xxxx.......", ".xxxxxxxxxxxx...", "..xxxxxxxxxx....", "...xxxxxxxx.....", "...xxx..xxx.....", "..xx......xx...."]
FLAKE16 = ["......xx........", "...x..xx..x.....", "....x.xx.x......", ".....xxxx.......", ".xxxxxxxxxxx....", ".....xxxx.......", "....x.xx.x......", "...x..xx..x.....", "......xx........"]


def motif(w, h, kind):
    """0/1/2 pattern field for wrapping paper, on a 32-pixel repeat."""
    y, x = np.mgrid[:h, :w]
    out = np.zeros((h, w), np.uint8)
    if kind == "dots":
        for ox, oy in ((8, 8), (24, 24)):
            out[((x - ox + 16) % 32 - 16) ** 2 + ((y - oy + 16) % 32 - 16) ** 2 < 14] = 1
    elif kind == "stripes":
        out[(x + y) % 16 < 7] = 1
    elif kind == "check":
        out[((x // 16 + y // 16) & 1) == 0] = 1
    elif kind == "zigzag":
        z = (y + np.abs((x % 16) - 8)) % 16
        out[z < 4] = 1
    elif kind in ("stars", "flakes"):
        rows = STAR16 if kind == "stars" else FLAKE16
        stamp = np.array([[c == "x" for c in r.ljust(16, ".")] for r in rows])
        for ox, oy in ((1, 4), (17, 20)):
            for yy in range(oy - 32, h, 32):
                for xx in range(ox - 32, w, 32):
                    y0, x0 = max(yy, 0), max(xx, 0)
                    y1, x1 = min(yy + stamp.shape[0], h), min(xx + 16, w)
                    if y0 < y1 and x0 < x1:
                        out[y0:y1, x0:x1][stamp[y0 - yy : y1 - yy, x0 - xx : x1 - xx]] = 1
    return out


def bow(size=28, ribbon=RED):
    """A gift bow seen from the front; its knot sits at the bottom middle."""
    w, h = int(size * 1.5) | 1, size * 3 // 4
    dk, md, lt, hi, ink = ribbon
    out = canvas(w, h)
    cx = w / 2
    for side in (-1, 1):
        loop = polygon(w, h, [(cx, h - 3), (cx + side * w * 0.20, h * 0.12), (cx + side * w * 0.40, h * 0.06), (cx + side * w * 0.47, h * 0.42), (cx + side * w * 0.34, h * 0.80)])
        hole = polygon(w, h, [(cx + side * w * 0.12, h * 0.62), (cx + side * w * 0.24, h * 0.32), (cx + side * w * 0.36, h * 0.30), (cx + side * w * 0.36, h * 0.52)])
        out[spread(loop) & (out == 0)] = ink
        out[loop] = md if side < 0 else dk
        rim = loop & ~np.roll(loop, 1, 0)
        out[rim | (loop & np.roll(rim, 1, 0))] = lt if side < 0 else md
        out[hole] = dk if side < 0 else ink
    k = max(size // 7, 3)
    y0, y1 = h - 2 * k, h
    x0, x1 = int(cx - k), int(cx + k) + 1
    out[y0 - 1 : y1, x0 - 1 : x1 + 1] = ink
    out[y0:y1, x0:x1] = md
    out[y0 : y0 + 2, x0:x1] = lt
    out[y0 + 1 : y1 - 1, x0 + 1 : x0 + 3] = hi
    return out


def gift(w, h, paper=RED, ribbon=GOLD, pattern="dots", lid=12, bands=(0.5,), snow=False, topped=True):
    """A wrapped box.  Returns (picture, height of the bow above the lid)."""
    dk, md, lt, hi, ink = paper
    rd, rm, rl, rh, _ = ribbon
    over = 4
    box = canvas(w, h)
    m = motif(w, h, pattern)
    if paper is WHITE:
        box[:] = md
        box[m == 1] = T | 4
    else:
        box[:] = md
        box[m == 1] = lt
    # body shading: light left edge, dark right side, shadow under the lid
    box[:, over + 1 : over + 3] = np.where(m[:, over + 1 : over + 3] == 1, hi, lt)
    right = np.s_[:, w - over - 8 : w - over]
    box[right] = np.where(m[right] == 1, md, dk)
    for b in bands:
        c = int(w * b)
        r = max(4, min(w // 12, 9))
        box[:, c - r - 1 : c + r + 1] = ink
        box[:, c - r : c + r] = rm
        box[:, c - r + 1 : c - r + 3] = rh
        box[:, c - r + 3 : c - r + 3 + r // 2] = rl
        box[:, c + r - 2 : c + r] = rd
    box[lid : lid + 3] = np.where(box[lid : lid + 3] == ink, ink, dk)
    box[lid + 3 : lid + 4] = ink
    box[:, :over] = 0
    box[:, w - over :] = 0
    box[lid:, over] = ink
    box[lid:, w - over - 1] = ink
    box[h - 1, over : w - over] = ink
    # lid
    top = box[:lid].copy()
    top[:] = lt if paper is not WHITE else md
    pm = motif(w, lid, pattern if pattern in ("stripes", "check") else "none")
    top[pm == 1] = hi if paper is not WHITE else (T | 4)
    top[:2] = hi
    top[lid - 3 : lid - 1] = np.where(top[lid - 3 : lid - 1] == ink, ink, md)
    for b in bands:
        c = int(w * b)
        r = max(4, min(w // 12, 9)) + 1
        top[:, c - r - 1 : c + r + 1] = ink
        top[:, c - r : c + r] = rl
        top[:, c - r + 1 : c - r + 3] = rh
        top[:, c + r - 2 : c + r] = rm
    top[0] = ink
    top[lid - 1] = ink
    top[:, 0] = ink
    top[:, w - 1] = ink
    top[0, 0] = top[0, -1] = 0
    box[:lid] = top
    if not topped:
        return box, 0
    k = bow(max(18, min(w // 3, 40)), ribbon)
    out = canvas(w, h + k.shape[0] - 2)
    paste(out, box, 0, k.shape[0] - 2)
    for b in bands[:1]:
        paste(out, k, int(w * b) - k.shape[1] // 2, 0)
    return out, k.shape[0] - 2


def candy(w, h, slant=1, phase=0, period=16, colour=RED):
    """A straight candy-cane rod, striped and rounded (vertical)."""
    y, x = np.mgrid[:h, :w]
    dk, md, lt, hi, ink = colour
    bend = np.round(3 * np.sin(np.pi * (x + 0.5) / w)).astype(int)
    red = (y + slant * x + bend + phase) % period < period // 2
    out = np.where(red, md, T | 6).astype(np.uint8)
    f = (x + 0.5) / w
    out[(f < 0.3) & red] = lt
    out[(f > 0.72) & red] = dk
    out[(f > 0.72) & ~red] = SHADE
    if w >= 10:
        out[(f > 0.18) & (f < 0.30) & red] = hi
    out[:, 0] = out[:, -1] = ink
    return out


def cane(height, r=20, w=12, left=False):
    """A whole candy cane with its hook (hook to the right unless *left*)."""
    W = 2 * r + w + 2
    out = canvas(W, height)
    cx, cy = r + w / 2 + 1, r + w / 2 + 1
    y, x = np.mgrid[:height, :W] + 0.5
    d = np.hypot(x - cx, y - cy)
    ring = (np.abs(d - r) <= w / 2) & (y < cy + 5)
    a = np.arctan2(cy - y, cx - x) * r  # arc length from the pole side
    stripe = (a + 200) % 16 < 8
    f = (d - r) / w + 0.5
    col = np.where(stripe, T | 3, T | 6)
    col = np.where(stripe & (f > 0.7), T | 4, col)
    col = np.where(stripe & (f < 0.25), T | 2, col)
    col = np.where(~stripe & (f < 0.25), SHADE, col)
    out[ring] = col[ring]
    pole = candy(w, height - int(cy))
    out[int(cy) :, 1 : w + 1] = pole
    rim = spread(out > 0) & (out == 0)
    edge = inner_edge(out > 0)
    out[edge & (out != TINK)] = TINK
    del rim
    return out[:, ::-1] if left else out


@lru_cache(None)
def ball(d, colour="red", pattern=None, cap=True):
    """A bauble: banded sphere, gloss, optional pattern, gold cap on top."""
    ramps = {
        "red": [T | 2, T | 3, T | 4, T | 5], "gold": [T | 14, T | 13, T | 12, T | 6],
        "green": [T | 8, T | 8, T | 9, T | 9, T | 6], "blue": [S | 2, S | 3, S | 4, S | 5],
        "silver": [S | 9, S | 8, S | 7, S | 6], "white": [SHADE, SHADE, T | 6, T | 6],
    }
    ramp = ramps[colour]
    ink = SINK if colour in ("blue", "silver") else TINK
    neck = max(4, d // 7) if cap else 0
    out = canvas(d, d + neck)
    y, x = np.mgrid[:d, :d] + 0.5
    r = d / 2
    nx, ny = (x - r) / (r - 0.5), (y - r) / (r - 0.5)
    m = nx**2 + ny**2 <= 1
    nz = np.sqrt(np.clip(1 - nx**2 - ny**2, 0, 1))
    light = np.clip(-0.55 * nx - 0.60 * ny + 0.58 * nz, 0, 1)
    v = 0.12 + 0.80 * light
    v = np.where((nx**2 + ny**2 > 0.80) & (nx + ny > 0.3), v + 0.22, v)  # bounce light
    body = bands(v, ramp, 0.9 if d >= 24 else 0)
    sph = out[neck:]
    sph[m] = body[m]
    if pattern:
        lat = np.arcsin(np.clip(ny, -1, 1))
        lon = np.arctan2(nx, np.maximum(nz, 1e-3))
        if pattern == "band":
            p = np.abs(lat) < 0.30
            q = np.abs(np.abs(lat) - 0.34) < 0.06
        elif pattern == "zigzag":
            wave = 0.22 * (np.abs(((lon * 2.2) % 1) - 0.5) * 4 - 1)
            p = np.abs(lat - wave) < 0.13
            q = np.zeros_like(p)
        elif pattern == "stripes":
            p = ((lon * 1.6) % 1) < 0.42
            q = np.zeros_like(p)
        elif pattern == "dots":
            p = (((lon * 1.5) % 1 - 0.5) ** 2 + ((lat * 1.5 + 0.5) % 1 - 0.5) ** 2) < 0.07
            q = np.zeros_like(p)
        alt = {"red": GOLDS, "gold": REDS, "green": [SHADE, SHADE, T | 6, T | 6], "blue": [S | 8, S | 7, S | 6, S | 6], "silver": BLUES, "white": REDS}[colour]
        pc = bands(v, list(alt))
        sph[m & p] = pc[m & p]
        sph[m & q] = ink
    gloss = ((nx + 0.38) / 0.20) ** 2 + ((ny + 0.42) / 0.14) ** 2 < 1
    white = (S | 6) if ink == SINK else (T | 6)
    sph[gloss & m] = white
    sph[inner_edge(m)] = ink
    if cap:
        g = (S | 7, S | 6, S | 8) if ink == SINK else (T | 13, T | 12, T | 14)
        c, k = d // 2, max(2, d // 9)
        out[1 : neck + 2, c - k - 1 : c + k + 1] = ink
        out[2 : neck + 1, c - k : c + k] = g[0]
        out[2 : neck + 1, c - k : c - k + max(1, k // 2)] = g[1]
        out[2 : neck + 1, c + k - 1 : c + k] = g[2]
        out[0, c - 2 : c + 2] = ink
    return out


def star(d, ramp=None, ink=TINK, points=5, inner=0.46, turn=0.0):
    """A bevelled star."""
    ramp = ramp or [T | 14, T | 13, T | 12, T | 6]
    r = d / 2
    pts = []
    for i in range(points * 2):
        a = -np.pi / 2 + turn + i * np.pi / points
        q = r - 1 if i % 2 == 0 else r * inner
        pts.append((r + np.cos(a) * q, r + np.sin(a) * q))
    m = polygon(d, d, pts)
    y, x = np.mgrid[:d, :d] + 0.5
    a = (np.arctan2(y - r, x - r) + np.pi / 2 - turn) / (np.pi / points)
    facet = np.floor(a).astype(int) % 2
    tip = np.round(a / 2).astype(int) % points
    face = np.where(facet == 0, 2, 1)
    lightside = np.cos((tip * 2 * np.pi / points) - np.pi / 2 + turn - np.deg2rad(225))
    shade = face + (lightside > 0.3) - (lightside < -0.5)
    out = canvas(d, d)
    out[m] = np.array(ramp, np.uint8)[np.clip(shade, 0, 3)][m]
    out[spread(m) & ~m] = ink
    return out


def gingerbread(w, h, icing=True):
    """A slab of gingerbread with a piped white edge."""
    out = np.full((h, w), T | 10, np.uint8)
    y, x = np.mgrid[:h, :w]
    out[((x * 7 + y * 13) % 29) == 0] = T | 11
    out[-3:] = T | 11
    out[:, -3:] = T | 11
    if icing:
        wave = np.round(1.5 * np.sin(x[0] * 2 * np.pi / 8)).astype(int)
        for i in range(w):
            out[2 + wave[i] : 5 + wave[i], i] = T | 6
    out[0] = out[-1] = TINK
    out[:, 0] = out[:, -1] = TINK
    return out
