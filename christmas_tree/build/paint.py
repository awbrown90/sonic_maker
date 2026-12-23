"""Pixel-art helpers.  Everything draws palette codes (line << 4 | colour)."""

import numpy as np
from PIL import Image, ImageDraw

from .tiles import genesis_rgb

# --- palettes (0BGR words, 0-E per channel) ---------------------------------
SONIC = [0x000, 0x000, 0x822, 0xA44, 0xC66, 0xE88, 0xEEE, 0xAAA, 0x888, 0x444, 0x8AE, 0x46A, 0x00E, 0x008, 0x004, 0x0EE]
# Toys: outline, reds, white, paper shade, greens, gingerbread, golds (6 and 12-14 are the
# ring's), and the red the score display flashes with.  Reds sit at 2-5 like Sonic's blues
# and the tree's greens, so one drawing of a sphere works in any of the lines.
TOYS = [0x000, 0x000, 0x006, 0x00A, 0x24E, 0x88E, 0xEEE, 0xCAA, 0x062, 0x2C4, 0x48C, 0x248, 0x2EE, 0x08C, 0x046, 0x00E]
# Tree: outline, five greens, snow shade/light/white, three barks, three lights
TREE = [0x000, 0x220, 0x240, 0x262, 0x2A2, 0x2C6, 0x6EA, 0xE86, 0xECA, 0xEEE, 0x024, 0x248, 0x48C, 0x24E, 0x2CE, 0xE84]
SKY = [0x400, 0x200, 0x420, 0x622, 0x844, 0xA66, 0xC8A, 0xEAC, 0xEEE, 0xACE, 0xEA8, 0xA64, 0x422, 0x4CE, 0x28E, 0xCE4]
PALETTES = [SONIC, TOYS, TREE, SKY]

S, T, G, K = 0x00, 0x10, 0x20, 0x30  # palette lines: Sonic, Toys, Green tree, sKy
GREENS = [G | n for n in (2, 3, 4, 5, 6)]
SNOW = [G | n for n in (7, 8, 9)]
BARK = [G | n for n in (10, 11, 12)]
REDS = [T | n for n in (2, 3, 4, 5)]
GOLDS = [T | n for n in (14, 13, 12, 6)]
LEAFS = [T | n for n in (8, 9)]
SHADE = T | 7  # white in shadow
BLUES = [S | n for n in (2, 3, 4, 5)]
SILVER = [S | n for n in (9, 8, 7, 6)]
GINGER = [T | n for n in (11, 10)]
INK, TINK, SINK = G | 1, T | 1, S | 1  # outlines in each line


def rgb(image, palettes=PALETTES, sky=(24, 24, 80)):
    """Palette codes -> an RGB picture."""
    table = np.array([genesis_rgb(c) for line in palettes for c in line], np.uint8)
    out = table[image]
    out[image == 0] = sky
    return Image.fromarray(out)


def canvas(w, h):
    return np.zeros((h, w), np.uint8)


def polygon(w, h, points, scale=4):
    """Boolean mask of a polygon, antialiased internally for clean edges."""
    im = Image.new("L", (w * scale, h * scale))
    ImageDraw.Draw(im).polygon([(x * scale, y * scale) for x, y in points], fill=255)
    a = np.asarray(im, np.uint16).reshape(h, scale, w, scale).sum((1, 3))
    return a > 255 * scale * scale // 2


def disc(w, h, cx, cy, rx, ry=None):
    y, x = np.mgrid[:h, :w] + 0.5
    ry = rx if ry is None else ry
    return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1


def spread(mask, diagonal=False):
    """The mask grown by one pixel."""
    out = mask.copy()
    out[1:] |= mask[:-1]
    out[:-1] |= mask[1:]
    out[:, 1:] |= mask[:, :-1]
    out[:, :-1] |= mask[:, 1:]
    if diagonal:
        out[1:, 1:] |= mask[:-1, :-1]
        out[:-1, :-1] |= mask[1:, 1:]
        out[1:, :-1] |= mask[:-1, 1:]
        out[:-1, 1:] |= mask[1:, :-1]
    return out


def inner_edge(mask):
    """Pixels of the mask that touch its outside."""
    pad = np.pad(mask, 1)
    all_in = pad[1:-1, 1:-1] & pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
    return mask & ~all_in


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32


def bands(value, ramp, dither=0.0, origin=(0, 0)):
    """Map 0..1 to a colour ramp in flat bands, optionally dithered between them."""
    h, w = value.shape
    oy, ox = origin
    pattern = BAYER[np.ix_((np.arange(h) + oy) % 4, (np.arange(w) + ox) % 4)]
    v = np.clip(value, 0, 0.9999) * len(ramp) + (pattern - 0.5) * dither
    return np.array(ramp, np.uint8)[np.clip(v.astype(int), 0, len(ramp) - 1)]


def paste(dst, src, x, y, mask=None, flip=False):
    """Draw a sprite (0 = see-through) with its top left corner at (x, y)."""
    if flip:
        src = src[:, ::-1]
        mask = mask[:, ::-1] if mask is not None else None
    h, w = src.shape
    H, W = dst.shape
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x0 >= x1 or y0 >= y1:
        return
    part = src[y0 - y : y1 - y, x0 - x : x1 - x]
    m = part > 0 if mask is None else mask[y0 - y : y1 - y, x0 - x : x1 - x]
    dst[y0:y1, x0:x1][m] = part[m]


def recolour(sprite, table):
    """Swap palette codes: {old: new}."""
    lut = np.arange(256, dtype=np.uint8)
    for a, b in table.items():
        lut[a] = b
    return lut[sprite]


def from_text(rows, colours):
    """A sprite from text art, one character per pixel."""
    w = max(map(len, rows))
    out = canvas(w, len(rows))
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c not in " .":
                out[y, x] = colours[c]
    return out
