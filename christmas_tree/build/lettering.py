"""Title lettering, drawn from a small bold alphabet."""

import numpy as np

from .paint import *
from .sprites import Block

GLYPHS = {
    "A": "..###.. .#####. .##.##. ##...## ####### ####### ##...## ##...##",
    "C": ".#####. ####### ##...## ##..... ##..... ##...## ####### .#####.",
    "E": "####### ####### ##..... ######. ######. ##..... ####### #######",
    "H": "##...## ##...## ##...## ####### ####### ##...## ##...## ##...##",
    "I": "### ### ### ### ### ### ### ###",
    "M": "##....## ###..### ######## ######## ##.##.## ##....## ##....## ##....##",
    "N": "##...## ###..## ####.## ####### ##.#### ##..### ##...## ##...##",
    "O": ".#####. ####### ##...## ##...## ##...## ##...## ####### .#####.",
    "P": "######. ####### ##...## ##...## ####### ######. ##..... ##.....",
    "R": "######. ####### ##...## ##..### ######. ##.###. ##..### ##...##",
    "S": ".#####. ####### ##..... ######. .###### .....## ####### .#####.",
    "T": "####### ####### ..###.. ..###.. ..###.. ..###.. ..###.. ..###..",
    "Y": "##...## ##...## ####### .#####. ..###.. ..###.. ..###.. ..###..",
    "Z": "####### ####### ....### ...###. ..###.. .###... ####### #######",
    " ": "... ... ... ... ... ... ... ...",
}


def scale3(m):
    """Scale3x: triples a bitmap and rounds its corners."""
    p = np.pad(m, 1)
    a, b, c = p[:-2, :-2], p[:-2, 1:-1], p[:-2, 2:]
    d, e, f = p[1:-1, :-2], p[1:-1, 1:-1], p[1:-1, 2:]
    g, h, i = p[2:, :-2], p[2:, 1:-1], p[2:, 2:]
    out = np.zeros((m.shape[0] * 3, m.shape[1] * 3), bool)
    k = (b != h) & (d != f)
    cells = [
        np.where(k & (d == b), d, e), np.where(k & (((d == b) & (e != c)) | ((b == f) & (e != a))), b, e), np.where(k & (b == f), f, e),
        np.where(k & (((d == b) & (e != g)) | ((d == h) & (e != a))), d, e), e, np.where(k & (((b == f) & (e != i)) | ((h == f) & (e != c))), f, e),
        np.where(k & (d == h), d, e), np.where(k & (((d == h) & (e != i)) | ((h == f) & (e != g))), h, e), np.where(k & (h == f), f, e),
    ]
    for n, cell in enumerate(cells):
        out[n // 3 :: 3, n % 3 :: 3] = cell
    return out


def word(text, big=True):
    letters = []
    for ch in text:
        g = np.array([[c == "#" for c in row] for row in GLYPHS[ch].split()])
        g = scale3(g) if big else g
        letters.append(np.pad(g, ((0, 0), (0, 3 if big else 2))))
    return np.concatenate(letters, 1)


def banner(text, ramp, snow=True):
    m = np.pad(word(text), ((8, 5), (3, 3)))
    m = np.pad(m, ((0, -m.shape[0] % 8), (0, -m.shape[1] % 8)))
    h, w = m.shape
    y = np.arange(h)[:, None] * np.ones(w)
    img = bands(np.clip(1 - (y - 8) / 25, 0, 0.999), ramp, 0.7)
    out = canvas(w, h)
    halo = spread(spread(m), True)
    low = np.zeros_like(m)
    low[2:, 1:] = halo[:-2, :-1]
    out[low] = TINK
    out[spread(halo)] = TINK
    out[spread(m, True)] = T | 6
    out[m] = img[m]
    lit = m & ~np.roll(m, 1, 1)
    out[lit] = ramp[-1]
    shade = m & ~np.roll(m, -1, 1)
    out[shade] = ramp[0]
    if snow:
        for x in range(w):
            col = np.flatnonzero(m[:, x])
            if len(col) == 0:
                continue
            top = col[0]
            if top > 14:
                continue
            bump = int(round(2 + 1.6 * abs(np.sin(x * np.pi / 9)) + 0.8 * np.sin(x * 0.9)))
            out[top - 2 : top + bump, x] = T | 6
            out[top + bump : top + bump + 1, x] = SHADE
            out[top - 3, x] = TINK
    return out


def small(text, colour=T | 12):
    m = np.pad(word(text, False), 2)
    m = np.pad(m, ((0, -m.shape[0] % 8), (0, -m.shape[1] % 8)))
    out = canvas(m.shape[1], m.shape[0])
    out[spread(m, True)] = TINK
    out[m] = colour
    out[m & ~np.roll(m, 1, 0)] = T | 6
    return out


def _mid(a):
    return -(a.shape[1] // 16) * 8


REDS_, GOLDS_ = [T | 2, T | 3, T | 4, T | 5], [T | 14, T | 13, T | 12, T | 6]


def logo():
    b = Block("Logo")
    top, low, press = banner("CHRISTMAS", REDS_), banner("TREE ZONE", GOLDS_, snow=False), small("PRESS START")
    b.frame("title", (top, _mid(top), -40), (low, _mid(low), -8))
    b.frame("press", (press, _mid(press), -8))
    return b


def merry():
    b = Block("Merry")
    top, low = banner("MERRY", GOLDS_), banner("CHRISTMAS", REDS_)
    b.frame("text", (top, _mid(top), -40), (low, _mid(low), -8))
    return b
