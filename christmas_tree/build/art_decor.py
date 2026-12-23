"""Larger painted ornaments: scenery, and many of them something to stand on."""

from functools import lru_cache

import numpy as np

from . import art_toys as toys
from . import art_tree as tree
from .art_things import GOLD3, RED3, WOOD, Fig
from .paint import *

FUR = [SHADE, T | 6, T | 6]
GREEN3 = [T | 8, T | 8, T | 9]


@lru_cache(None)
def stocking(flip=False):
    f = Fig(56, 80)
    f.poly([(14, 16), (42, 16), (42, 44), (50, 56), (54, 68), (46, 78), (24, 78), (14, 62)], RED3, TINK, (-1, -0.2))
    f.poly([(14, 58), (24, 66), (24, 78), (18, 74)], GREEN3)
    f.poly([(42, 60), (54, 64), (54, 70), (46, 78), (38, 78)], GREEN3)
    for x, y in ((22, 30), (34, 38), (24, 48), (36, 56)):
        f.ell(x, y, 3, 3, [T | 6, T | 6], None)
    f.poly([(9, 4), (47, 4), (49, 10), (47, 19), (9, 19), (7, 10)], FUR, TINK, (0, -1))
    for x in range(11, 46, 7):
        f.a[8:10, x : x + 3] = SHADE
        f.a[13:15, x + 3 : x + 6] = SHADE
    return f.a[:, ::-1] if flip else f.a


@lru_cache(None)
def lantern():
    f = Fig(48, 72)
    f.poly([(6, 18), (12, 9), (36, 9), (42, 18)], GOLD3 + [T | 6], TINK, (0, -1))
    f.bar(18, 2, 30, 10, GOLD3 + [T | 6])
    f.poly([(10, 18), (38, 18), (38, 58), (10, 58)], [T | 13, T | 12, T | 12], TINK)
    f.ell(24, 42, 8, 11, [T | 12, T | 6, T | 6], None)
    f.poly([(24, 25), (29, 38), (24, 44), (19, 38)], [T | 13, T | 12, T | 6], T | 4)
    f.bar(20, 43, 28, 56, FUR)
    for x in (10, 34):
        f.bar(x, 18, x + 4, 58, [T | 2, T | 3, T | 4])
    f.poly([(5, 57), (43, 57), (40, 68), (8, 68)], GOLD3 + [T | 6], TINK, (0, -1))
    return f.a


@lru_cache(None)
def moon():
    f = Fig(80, 72)
    y, x = np.mgrid[:72, :80] + 0.5
    m = (np.hypot(x - 40, y - 34) < 34) & (np.hypot(x - 40, (y - 14) * 1.05) > 26) & (y > 12)
    v = 0.35 + 0.65 * np.clip(-(x - 40) / 60 + (y - 36) / 50, 0, 1)
    img = bands(v, [T | 14, T | 13, T | 12, T | 12, T | 6], 0.8)
    f.fill(m, img)
    f.a[52:55, 27:32] = TINK
    f.line([(40, 58), (45, 60), (50, 58)], 1.4, TINK)
    f.a[52:54, 45:50] = TINK
    return f.a


@lru_cache(None)
def wreath(d=88, bow=True):
    """A pine ring with berries and a bow."""
    f = Fig(d + 8, d + 16)
    c = d / 2 + 4
    n = max(12, d // 6)
    for ring, r in ((0, d / 2 - 12), (1, d / 2 - 6)):
        for k in range(n):
            a = 2 * np.pi * (k + ring * 0.5) / n
            x, y = c + np.cos(a) * r, c + np.sin(a) * r
            ramp = tree.BRIGHT if y < c else tree.MIDDLE
            tree.put_frond(f.a, x, y - 4, ramp=tuple(ramp), length=13, half=66, lean=int(np.rad2deg(np.arctan2(np.cos(a), np.sin(a)))) // 15 * 15, shadow=2)
    for k in range(9):
        a = 2 * np.pi * k / 9 + 0.35
        x, y = c + np.cos(a) * (d / 2 - 9), c + np.sin(a) * (d / 2 - 9)
        f.ell(x, y, 3.4, 3.4, [G | 13, G | 13] if k % 3 == 0 else [G | 14, G | 14] if k % 3 == 1 else [G | 15, G | 15], INK)
    if bow:
        b = toys.bow(26, toys.RED)
        f.on(b, int(c) - b.shape[1] // 2, 0)
    return f.a


@lru_cache(None)
def sleigh():
    f = Fig(120, 64)
    f.poly([(4, 8), (16, 4), (22, 22), (84, 24), (98, 10), (112, 12), (104, 34), (92, 46), (16, 46), (6, 28)], RED3, TINK, (-0.2, -1))
    f.line([(8, 11), (16, 8), (20, 24), (84, 26), (99, 14), (109, 15)], 2.4, T | 12, TINK)
    for x in (34, 56, 78):
        f.on(toys.star(12), x - 6, 30)
    f.line([(10, 58), (96, 58), (110, 50), (114, 40)], 3.4, T | 12, TINK)
    for x in (26, 80):
        f.line([(x, 46), (x, 57)], 3, T | 13, TINK)
    return f.a


@lru_cache(None)
def block(letter="A", colour="red", d=48):
    """A wooden letter cube."""
    from .lettering import GLYPHS, scale3

    face = {"red": [T | 3, T | 4], "green": GREEN3[1:], "gold": [T | 13, T | 12]}[colour]
    f = Fig(d, d)
    f.poly([(0, 0), (d, 0), (d, d), (0, d)], WOOD, TINK)
    f.a[1:3, 1 : d - 1] = T | 12
    f.a[1 : d - 1, 1:3] = T | 12
    f.a[5 : d - 5, 5 : d - 5] = TINK
    f.a[6 : d - 6, 6 : d - 6] = T | 6
    f.a[6 : d - 6, 6 : d - 6][-3:] = SHADE
    g = np.array([[c == "#" for c in row] for row in GLYPHS[letter].split()])
    g = scale3(g)
    y, x = (d - g.shape[0]) // 2, (d - g.shape[1]) // 2 + 1
    part = f.a[y : y + g.shape[0], x : x + g.shape[1]]
    edge = np.pad(g, 1)
    rim = spread(edge) & ~edge
    big = f.a[y - 1 : y + g.shape[0] + 1, x - 1 : x + g.shape[1] + 1]
    big[rim] = TINK
    part[g] = face[1]
    part[g & (np.arange(g.shape[0])[:, None] > g.shape[0] * 0.55)] = face[0]
    return f.a


@lru_cache(None)
def house():
    """A gingerbread house."""
    W_, H_ = 176, 144
    f = Fig(W_, H_)
    f.poly([(20, 66), (156, 66), (156, 144), (20, 144)], [T | 11, T | 10, T | 10, T | 10], TINK)
    y, x = np.mgrid[:H_, :W_]
    f.a[(f.a == (T | 10)) & (((x // 2 * 7 + y // 2 * 13) % 31) == 0)] = T | 11
    f.poly([(88, 2), (174, 74), (166, 84), (88, 20), (10, 84), (2, 74)], FUR, TINK, (0, -1))
    f.poly([(88, 21), (150, 72), (26, 72)], WOOD, TINK)
    for k in range(9):  # sweets along the roof
        t = (k + 0.5) / 9
        xx = 8 + t * 160
        yy = 14 + abs(t - 0.5) * 2 * 60
        f.ell(xx, yy + 1, 4, 4, [RED3, GREEN3, GOLD3][k % 3])
    f.ell(88, 48, 11, 11, [T | 13, T | 12, T | 12]).line([(88, 37), (88, 59)], 2, T | 6).line([(77, 48), (99, 48)], 2, T | 6)
    f.poly([(72, 144), (72, 104), (80, 94), (96, 94), (104, 104), (104, 144)], [T | 2, T | 3, T | 4], TINK)
    f.line([(72, 144), (72, 104), (80, 94), (96, 94), (104, 104), (104, 144)], 3, T | 6)
    f.ell(97, 122, 2.5, 2.5, GOLD3)
    for wx in (34, 116):
        f.poly([(wx, 92), (wx + 26, 92), (wx + 26, 118), (wx, 118)], [T | 13, T | 12, T | 12], TINK)
        f.a[92:118, wx + 12 : wx + 14] = T | 6
        f.a[104:106, wx : wx + 26] = T | 6
        for i in range(wx - 3, wx + 29):
            d = 4 + int(2 * abs(np.sin(i * 0.8)))
            f.a[118 : 118 + d, i] = T | 6
            f.a[118 + d, i] = TINK
    for i in range(22, 154):
        d = 4 + int(round(3 * abs(np.sin(i * np.pi / 14))))
        row = f.a[72 : 72 + d, i]
        row[:] = T | 6
        f.a[72 + d, i] = SHADE
    return f.a


@lru_cache(None)
def holly(n=2):
    """Prickly leaves in a row, 32 pixels each."""
    f = Fig(32 * n, 24)
    for k in range(n):
        x = 32 * k
        for pts in (
            [(1, 23), (0, 14), (4, 15), (5, 8), (9, 11), (13, 5), (14, 12), (18, 13), (15, 23)],
            [(16, 23), (13, 14), (18, 13), (19, 5), (23, 10), (27, 7), (27, 14), (32, 14), (31, 23)],
        ):
            f.poly([(x + a, b) for a, b in pts], GREEN3, TINK, (-0.6, -1))
        f.line([(x + 8, 22), (x + 9, 12)], 1, T | 8)
        f.line([(x + 23, 22), (x + 23, 11)], 1, T | 8)
        f.ell(x + 16, 19, 4, 4, RED3 + [T | 5])
    return f.a


@lru_cache(None)
def cap():
    """The gold cap that a glass bauble hangs by."""
    return Fig(12, 9).bar(1, 1, 11, 9, GOLD3).a


@lru_cache(None)
def knob():
    return Fig(16, 16).ell(8, 8, 6.5, 6.5, GOLD3 + [T | 6]).a


@lru_cache(None)
def chevron(light):
    """An arrow head pointing right in one of the three twinkling colours."""
    f = Fig(12, 10)
    f.poly([(0, 0), (6, 0), (11, 5), (6, 10), (0, 10), (5, 5)], [G | (13 + light)], None)
    return f.a


@lru_cache(None)
def rod(w, h=16):
    """A candy stick lying down."""
    a = toys.candy(h, w).T.copy()
    a[:, 0] = a[:, -1] = TINK
    return a
