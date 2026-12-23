"""The Christmas card shown at the end: the whole tree in miniature.

It is painted into a far corner of the sky that the act never shows, so the
ending only has to point the camera at it.
"""

import numpy as np

from . import art_toys as toys
from . import art_tree as tree
from .art_sky import cottage, pine
from .paint import *

X, Y = 3712, 56  # its top left corner in the world
GROUND = 184  # where the snow begins
TREE_X = 250
SONIC = (110, GROUND - 19)
SIGN = (112, 52)


def little_tree(h=176, spread_at_base=66, tiers=7):
    """A pine with its lights on; the middle of its foot is the bottom centre."""
    w = 2 * spread_at_base + 24
    out = canvas(w, h + 8)
    c = w // 2
    for y in range(h - 18, h):  # trunk
        half = 7 + (y - h + 18) // 6
        for x in range(c - half, c + half):
            f = (x - c + half) / (2 * half)
            out[y, x] = BARK[2] if f < 0.3 else BARK[1] if f < 0.7 else BARK[0]
        out[y, c - half] = out[y, c + half - 1] = INK
    step = (h - 34) / tiers
    for k in range(tiers - 1, -1, -1):
        foot = 26 + (k + 1) * step
        half = tier_half(k, tiers, spread_at_base)
        for row in range(3):  # bottom row first, the next ones overlap it
            wide = half * (1 - row * 0.24)
            n = max(2, int(round(wide / 8)))
            places = [wide * i / n * 0.92 + (3 if row % 2 else 0) for i in range(-n, n + 1)]
            if k == 0:  # the tip comes to a point
                places = [(-9, 0, 9), (-5, 5), (0,)][row]
            for x in places:
                y = foot - 11 - row * (step * 0.42) + 5 * (abs(x) / half) ** 2
                side = x / half
                ramp = tree.BRIGHT if side < -0.25 - row * 0.1 else tree.MIDDLE if side < 0.35 else tree.DEEP
                if row == 0 and side >= -0.25:
                    ramp = tree.DEEP if side >= 0.35 else tree.MIDDLE
                tree.put_frond(out, c + x, y, ramp=tuple(ramp), length=12, fingers=5, half=54, shadow=1, lean=int(round(side * 2)) * 15)
        # snow lying on the outer needles
        for i in range(-3, 4) if k else (-1, 1):
            x = half * i / 3 * 0.86
            y = foot - 13 + 5 * (abs(x) / half) ** 2
            for dx in range(-5, 6):
                deep = int(3.4 - abs(dx) * 0.55)
                if deep > 0:
                    a = int(y - deep + abs(dx) * 0.25)
                    out[a : a + deep, int(c + x + dx)] = SNOW[2]
                    out[a + deep, int(c + x + dx)] = SNOW[0]
    # strings of lights, and glass balls between them
    for k in range(tiers):
        foot = 26 + (k + 1) * step
        half = tier_half(k, tiers, spread_at_base) * 0.80
        for n, x in enumerate(np.arange(-half, half + 1, 9)):
            y = foot - 17 + 5 * (1 - (x / half) ** 2) + (k % 2) * 2
            put_light(out, int(c + x), int(y), (n + k) % 3)
        if k:
            for n, u in enumerate((-0.62, 0.05, 0.66) if k > 2 else (-0.4, 0.45)):
                put_ball(out, int(c + half * u), int(foot - 5), (n * 2 + k) % 3)
    return out


def tier_half(k, tiers, widest):
    return 12 + (widest - 12) * (k / (tiers - 1)) ** 0.95


def put_light(dst, x, y, colour):
    lit = G | (13 + colour)
    dst[y - 2 : y + 2, x - 1 : x + 2] = INK
    dst[y - 1 : y + 2, x - 1 : x + 2] = lit
    dst[y + 2, x] = lit
    dst[y - 1, x - 1] = SNOW[2]


def put_ball(dst, x, y, colour):
    m = disc(9, 9, 4.5, 4.5, 3.6)
    part = dst[y - 4 : y + 5, x - 4 : x + 5]
    part[spread(m)] = INK
    part[m] = G | (13 + colour)
    part[2:4, 2:4] = SNOW[2]
    dst[y - 6 : y - 4, x] = BARK[2]


def snow_bank(dst, xs, tops, bottom):
    for x, t in zip(xs, tops):
        t = int(t)
        dst[t:bottom, x] = SNOW[2]
        for k, code in ((9, SNOW[1]), (24, SNOW[0])):
            a = t + k + int(2.5 * np.sin(x * np.pi / 16))
            dst[a:bottom, x] = code
            for j in range(2):  # a dithered seam
                if (x + j) % 2 == 0:
                    dst[a - 2 + j, x] = code


def picture():
    a = canvas(320, 224)
    xs = np.arange(320)
    # far away: hills with a village, windows lit
    for level, phase, high, body, cap in ((142, 0.3, 9, K | 4, K | 5), (156, 1.7, 7, K | 5, K | 7)):
        line = level + high * np.sin(xs / 320 * 2 * np.pi * 1.5 + phase)
        for x in xs:
            t = int(line[x])
            a[t:, x] = body
            a[t : t + 2, x] = cap
        if level == 142:
            for x, h in ((6, 26), (26, 30), (92, 28), (150, 24), (170, 30), (300, 28)):
                p = pine(h, body=K | 3, tip=K | 6)
                paste(a, p, x - p.shape[1] // 2, int(line[min(x, 319)]) - h + 4)
        else:
            for x in (44, 122, 196):
                hut = cottage()
                paste(a, hut, x - 20, int(line[x]) - 27)
            for x, h in ((12, 34), (78, 30), (88, 38), (160, 32)):
                p = pine(h, body=K | 2, tip=K | 7)
                paste(a, p, x - p.shape[1] // 2, int(line[x]) - h + 6)
    top = GROUND + 3 * np.sin(xs / 320 * 2 * np.pi + 2.2) * (np.abs(xs - SONIC[0]) > 60) - 2
    top[np.abs(xs - SONIC[0]) <= 60] = GROUND - 2
    snow_bank(a, xs, top, 224)
    pine_tree = little_tree()
    h, w = pine_tree.shape
    foot = GROUND + 12
    # a soft shadow under it
    shade = disc(320, 224, TREE_X + 6, foot - 2, 60, 7)
    a[shade & (a == SNOW[2])] = SNOW[1]
    paste(a, pine_tree, TREE_X - w // 2, foot - h + 6)
    st = toys.star(30)
    paste(a, st, TREE_X - st.shape[1] // 2, foot - h - 2)
    # presents around the foot
    for x, y, bw, bh, paper, ribbon, kind in (
        (TREE_X - 64, foot + 6, 26, 18, toys.GREEN, toys.GOLD, "none"), (TREE_X + 34, foot + 4, 28, 22, toys.RED, toys.GOLD, "none"),
        (TREE_X - 38, foot + 13, 30, 22, toys.RED, toys.GOLD, "dots"), (TREE_X + 2, foot + 15, 34, 16, toys.GREEN, toys.WHITE, "none"),
    ):
        art, bow_h = toys.gift(bw, bh, paper, ribbon, kind, lid=6)
        paste(a, art, x, y - bh - bow_h)
    cane = toys.cane(44, 9, 7)
    paste(a, cane, 172, GROUND - 36)
    return a


def paint(w):
    """Put the card into the world, with a floor for Sonic."""
    a = picture()
    w.fg[Y : Y + 224, X : X + 320] = a
    w.fg[Y + 224 : Y + 240, X : X + 320] = SNOW[0]
    xs = np.arange(X + 40, X + 190)
    w._solid_under(xs, np.full(len(xs), Y + GROUND - 2), 24, 1)


if __name__ == "__main__":
    import sys

    im = rgb(picture(), sky=(0, 0, 32))
    im.resize((960, 672), Image.NEAREST).save(sys.argv[1])
