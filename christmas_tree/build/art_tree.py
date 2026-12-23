"""Scenery brushes for the tree itself: fronds, boughs, snow, bark, garlands."""

from functools import lru_cache

import numpy as np

from .paint import *

PX, PY = 32, 12  # frond spacing; the pattern repeats every 32x24 pixels

BRIGHT = [G | n for n in (2, 3, 4, 5, 6)]
MIDDLE = [G | n for n in (2, 3, 3, 4, 5)]
DEEP = [G | n for n in (2, 2, 3, 3, 4)]
BACK = [G | n for n in (1, 2, 2, 2, 3)]
FAR = [G | n for n in (1, 1, 2, 2, 2)]


@lru_cache(None)
def frond(ramp=tuple(BRIGHT), fingers=7, half=60, length=24, valley=0.62, lean=0, shadow=3, ink=INK, squash=1.0):
    """A fan of pine needles hanging from the middle of its top edge."""
    L = length
    reach = int(L * 1.08) + 3
    w, h = 2 * reach, reach + shadow + 3
    up = 0
    if abs(lean) > 20:  # leaning fronds also reach above their anchor
        up = int(L * max(0, np.sin(np.deg2rad(abs(lean) + half - 90)))) + 3
        h += up
    cx, top = w / 2, 2.0 + up
    ang = np.linspace(-half, half, fingers)
    size = L * (1 - 0.30 * (ang / half) ** 2)

    def at(a, r):
        a = np.deg2rad(a + lean)
        return cx + np.sin(a) * r, top + np.cos(a) * r * squash

    pts = [at(-half - 14, L * 0.42)]
    for i, a in enumerate(ang):
        pts.append(at(a, size[i]))
        if i < fingers - 1:
            pts.append(at((a + ang[i + 1]) / 2, L * valley))
    pts.append(at(half + 14, L * 0.42))
    pts = [at(-90, 4)] + pts + [at(90, 4)]
    m = polygon(w, h, pts)
    out = canvas(w, h)
    under = spread(m)
    for d in range(1, shadow + 1):
        under[d:] |= m[:-d]
    out[under] = ink
    y, x = np.mgrid[:h, :w] + 0.5
    dx, dy = x - cx, (y - top) / squash
    theta = np.rad2deg(np.arctan2(dx, dy)) - lean
    r = np.hypot(dx, dy)
    step = ang[1] - ang[0]
    rel = ((theta - ang[0]) / step + 0.5) % 1 - 0.5
    idx = np.clip(np.round((theta - ang[0]) / step), 0, fingers - 1)
    v = np.where(rel < -0.12, 0.72, np.where(rel > 0.18, 0.32, 0.52))
    v = v - 0.10 * (idx - (fingers - 1) / 2) / ((fingers - 1) / 2)
    v = np.where(r < L * 0.38, 0.36, v)
    out[m] = bands(v, list(ramp))[m]
    edge = m & ~np.roll(m, 1, 1)
    out[edge & (rel < 0.05) & (r > L * 0.42)] = ramp[4]
    gap = np.abs(np.abs(rel) - 0.5) * step * np.pi / 180 * r
    out[m & (gap < 0.75) & (r > L * 0.22) & (r < L * (valley + 0.12))] = ink
    return out, w // 2, int(top)


def put_frond(dst, x, y, **kw):
    art, ax, ay = frond(**kw)
    paste(dst, art, int(x) - ax, int(y) - ay)


def fronds_in(dst, inside, box, shade, back=False):
    """Shingle fronds over a region.

    inside(x, y) says whether a frond may hang from that point, shade(x, y)
    returns its ramp.  The grid is fixed to the world so tiles repeat.
    """
    x0, y0, x1, y1 = box
    for r in range(y1 // PY + 1, y0 // PY - 1, -1):
        shift = (r % 2) * PX // 2
        for c in range((x0 - shift) // PX, (x1 - shift) // PX + 1):
            x, y = c * PX + shift, r * PY
            if inside(x, y):
                put_frond(dst, x, y, ramp=tuple(shade(x, y)))


# --- snow ---------------------------------------------------------------------
SCALLOP = np.round(3.2 * np.abs(np.sin(np.arange(32) * np.pi / 16)) + 1.8 * np.abs(np.sin(np.arange(32) * np.pi / 32 + 0.6))).astype(int)


def snow_line(dst, xs, tops, depth=7, end=(True, True)):
    """A snow cap following a surface; its lower edge hangs in soft scallops."""
    n = len(xs)
    H, W = dst.shape
    for i, (x, y) in enumerate(zip(xs, tops)):
        if not 0 <= x < W:
            continue
        d = depth + SCALLOP[x % 32]
        # round off the ends
        e = min(i if end[0] else 99, n - 1 - i if end[1] else 99)
        if e < 8:
            d = min(d, 2 + e)
        y = int(y)
        col = dst[:, x]
        a, b = max(y, 0), min(y + d, H)
        if a >= b:
            continue
        col[a:b] = SNOW[2]
        col[max(b - 3, a) : b] = SNOW[1]
        col[max(b - 1, a) : b] = SNOW[0]
        if b < H:
            col[b : min(b + 2, H)] = INK
        # glints and hollows, on a world grid so they repeat
        if (x % 32) in (9, 10, 11) and b - a > 6:
            col[a + 3] = SNOW[1]
        if (x % 32) in (22, 23) and b - a > 7:
            col[a + 4] = SNOW[1]


# --- boughs -------------------------------------------------------------------
def bough(dst, xs, tops, thick, snow=7, ends=(True, True), shades=(BRIGHT, MIDDLE, DEEP)):
    """A foliage mass whose upper surface is (xs, tops)."""
    x0, x1 = xs[0], xs[-1]
    tops = np.asarray(tops, float)
    thick = np.broadcast_to(np.asarray(thick, float), tops.shape)
    lo, hi = int(tops.min()), int((tops + thick).max())

    def depth(x, y):
        if not x0 <= x <= x1:
            return None
        i = x - x0
        return (y - tops[i]) / 1.0, thick[i]

    def inside(x, y):
        d = depth(x, y)
        return d is not None and 2 <= d[0] <= d[1] - 14

    def shade(x, y):
        d, t = depth(x, y)
        return shades[0] if d < 20 else shades[1] if d < 40 else shades[2]

    # fronds fanning out of the two ends
    for side, x, i in ((-1, x0, 0), (1, x1, len(xs) - 1)):
        if ends[0 if side < 0 else 1]:
            for k, lean in ((26, 38), (14, 58), (5, 80)):
                put_frond(dst, x - side * 8, tops[i] + k, ramp=tuple(shades[1] if k > 20 else shades[0]), lean=side * lean, length=22)
    # dark core so no sky shows between fronds
    for x in range(max(x0, 0), min(x1 + 1, dst.shape[1])):
        i = x - x0
        t = thick[i] - 10
        if t > 2:
            a, b = int(tops[i]) + 2, int(tops[i] + t)
            dst[max(a, 0) : max(b, 0), x] = INK
    fronds_in(dst, inside, (x0, lo, x1, hi), shade)
    if snow:
        snow_line(dst, xs, tops, snow, ends)


def foliage(dst, inside, box, ramp):
    """Background foliage: one flat ramp, no snow."""
    fronds_in(dst, inside, box, lambda x, y: ramp)


# --- trunk --------------------------------------------------------------------
@lru_cache(None)
def bark_tile(w=32, h=64):
    """A repeating bark pattern: long plates split by dark, wavy cracks."""
    y, x = np.mgrid[:h, :w]
    out = np.full((h, w), BARK[1], np.uint8)
    for k in range(2):
        cx = k * 16 + 3 * np.sin((y / h + k * 0.31) * 2 * np.pi) + 1.5 * np.sin((y / h * 2 + k * 0.7) * 2 * np.pi)
        d = (x - cx) % w
        out[d < 1.6] = INK
        out[(d >= 1.6) & (d < 4)] = BARK[2]
        out[(d >= 12.5) & (d < 16)] = BARK[0]
    for kx, ky in ((8, 10), (24, 42)):
        cut = (np.abs((y - ky + h // 2) % h - h // 2) < 1) & (np.abs(x - kx) < 6)
        out[cut] = INK
        low = (np.abs((y - ky - 1 + h // 2) % h - h // 2) < 1) & (np.abs(x - kx) < 5) & ~cut
        out[low] = BARK[2]
    return out


def trunk(dst, x0, x1, y0, y1):
    """Trunk between two heights; x0/x1 are functions of y.  Its edges move in
    whole tiles so the bark repeats."""
    tile = bark_tile()
    H, W = dst.shape
    dull = {BARK[2]: BARK[1], BARK[1]: BARK[0]}
    for y in range(max(y0, 0), min(y1, H)):
        level = y // 64 * 64
        a, b = int(x0(level)) // 8 * 8, int(x1(level)) // 8 * 8
        xs = np.arange(max(a, 0), min(b, W))
        row = tile[y % 64, xs % 32].copy()
        right = xs >= b - (b - a) // 4 // 8 * 8  # round it: darker to the right
        row = np.where(right, recolour(row, dull), row)
        row = np.where((xs < a + 24) & (row == BARK[1]), BARK[2], row)
        row[(xs - a < 2) | (b - 1 - xs < 2)] = INK
        dst[y, xs] = row


# --- garlands -----------------------------------------------------------------
TINSEL = {
    "gold": (TINK, *GOLDS[:3], GOLDS[3]),
    "red": (TINK, *REDS),
    "snow": (INK, SNOW[0], SNOW[1], SNOW[2], SNOW[2]),
}


def swag(x0, y0, x1, y1, sag):
    """Points of a hanging curve between two pegs."""
    xs = np.arange(int(x0), int(x1) + 1)
    t = (xs - x0) / max(x1 - x0, 1)
    return xs, y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)


def thread(rows):
    """The colours of a gold thread at the given heights."""
    return np.where(rows % 8 < 6, BARK[2], BARK[1]).astype(np.uint8)


def tinsel(dst, xs, ys, kind="gold", size=5):
    """A fuzzy garland along a curve."""
    ink, a, b, c, d = TINSEL[kind]
    H, W = dst.shape
    for x, y in zip(xs, ys):
        if not 0 <= x < W:
            continue
        s = size + (1 if x % 4 < 2 else -1)
        y0 = int(round(y)) - s
        for k in range(-1, 2 * s + 2):
            yy = y0 + k
            if not 0 <= yy < H:
                continue
            f = k / (2 * s)
            wave = (x + (k // 2)) % 4
            if k < 0 or k > 2 * s:
                code = ink
            elif f < 0.3:
                code = d if wave == 0 else c
            elif f < 0.65:
                code = c if wave < 2 else b
            else:
                code = b if wave == 0 else a
            dst[yy, x] = code


@lru_cache(None)
def bulb(colour, size=0):
    """A fairy light, hanging tip down.  colour 0-2 = the three cycling entries."""
    lit = G | (13 + colour)
    rows = [
        "  kkkk  ",
        "  kbbk  ",
        " kkkkkk ",
        "kcwccc'k",
        "kwwcccck",
        "kcwccc'k",
        "kccccc'k",
        " kccc'k ",
        "  kc'k  ",
        "   kk   ",
    ]
    return from_text(rows, {"k": INK, "b": BARK[2], "c": lit, "w": SNOW[2], "'": lit})


def lights(dst, xs, ys, spacing=28, start=0):
    """A cable with bulbs along a curve (drawn in the tree's own palette)."""
    H, W = dst.shape
    for x, y in zip(xs, ys):
        if 0 <= x < W and 1 <= int(y) < H - 1:
            dst[int(y) : int(y) + 2, x] = INK
    n = 0
    for i, (x, y) in enumerate(zip(xs, ys)):
        if (x + start) % spacing == 0:
            paste(dst, bulb((x // spacing) % 3), x - 4, int(y) + 1)
            n += 1
