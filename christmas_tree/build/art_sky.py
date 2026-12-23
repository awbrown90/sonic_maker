"""The background: village and pines at the bottom, stars and aurora at the top.

One plane wide (512 pixels, repeating) and BG_H tall.  Colours come from the sky
palette, whose meaning drifts with height: each 32-pixel band of the climb has
its own version, so the same tiles go from dusk to midnight.
"""

import numpy as np

from .paint import *

BG_H = 1024
LAYERS = [  # (speed / 65536 of the camera, drift)
    (0x0500, 0),  # 0 stars, moon
    (0x0A00, 1),  # 1 high cloud
    (0x1000, 2),  # 2 low cloud
    (0x1400, 0),  # 3 far mountains
    (0x2000, 0),  # 4 near mountains
    (0x3000, 0),  # 5 hills and village
    (0x4800, 0),  # 6 front pines
]
NIGHT = [K | n for n in (1, 2, 3, 4, 5, 6, 7)]  # sky ramp, dark to light


def mountains(bg, peaks, lit, mid, dark, foot, mist):
    """Snowy 45-degree peaks on an 8-pixel grid, so their faces repeat.  Their
    feet dissolve into a flat *mist*, which hides the seam between two layers
    that scroll at different speeds."""
    H, W = bg.shape
    x = np.arange(W)
    line = np.full(W, foot, float)
    face = np.zeros(W, int)
    for px, py in peaks:
        for wrap in (-W, 0, W):
            left = (x >= px + wrap - (foot - py)) & (x < px + wrap)
            right = (x >= px + wrap) & (x < px + wrap + (foot - py))
            for part, y, f in ((left, py + (px + wrap - 1 - x), 1), (right, py + (x - px - wrap), 2)):
                better = part & (y < line)
                line[better] = y[better]
                face[better] = f
    for i in np.flatnonzero(face):
        a = int(line[i])
        k = np.arange(foot - a)
        snow = 18 + np.array([0, 3, 7, 10, 12, 9, 4, 1])[(i // 2) % 8]
        bright, dull = (lit, mid) if face[i] == 1 else (mid, dark)
        bg[a:foot, i] = np.where(k < snow, bright, dull)
        bg[a, i] = K | 8 if face[i] == 1 else lit
    for n, level in enumerate((0.3, 0.7)):
        rows = slice(foot - 24 + n * 8, foot - 16 + n * 8)
        bg[rows][np.tile(BAYER < level, (2, W // 4))] = mist
    bg[foot - 8 :] = mist


def ground_line(steps):
    """Heights from (length, eighths of slope) pairs; repeats on the grid."""
    out, y = [], 0.0
    for length, slope in steps:
        out.extend(y + slope / 8 * (np.arange(length) + 0.5))
        y += slope / 8 * length
    return np.array(out)


def pine(h, snow=True, body=K | 1, tip=K | 12):
    """A little silhouetted pine with snow on its left side."""
    w = int(h * 0.62) | 1
    out = canvas(w, h)
    c = w // 2
    tiers = max(3, h // 12)
    for y in range(h - 3):
        f = y / (h - 3)
        t = (f * tiers) % 1
        half = (0.10 + 0.90 * (np.floor(f * tiers) + t) / tiers) * (0.62 + 0.38 * t) * w / 2
        a, b = int(c - half), int(c + half) + 1
        out[y, max(a, 0) : b] = body
        if snow and t > 0.42:
            out[y, max(a, 0) : max(a, 0) + max(1, int(half * 0.55))] = tip
    out[h - 3 :, c - 1 : c + 2] = body
    return out


def cottage(w=40, h=26, roof=K | 8, wall=K | 11, window=K | 13):
    out = canvas(w, h + 10)
    ink = K | 1
    body = np.s_[h - 6 : h + 10, 4 : w - 4]
    out[body] = wall
    out[h - 6 : h + 10, 4] = ink
    out[h - 6 : h + 10, w - 5] = ink
    out[0:12, w - 14 : w - 9] = wall  # the chimney, behind the roof
    out[0:2, w - 15 : w - 8] = roof
    for y in range(h - 4):
        half = 3 + y * (w / 2 - 3) / (h - 5)
        a, b = int(w / 2 - half), int(w / 2 + half)
        out[y + 2, a:b] = roof
        out[y + 2, a] = out[y + 2, b - 1] = ink
    out[h - 3, 1 : w - 1] = K | 10
    out[h - 2, 1 : w - 1] = ink
    for x in (9, w - 17):
        out[h : h + 7, x : x + 8] = window
        out[h : h + 7, x + 4] = ink
        out[h + 3, x : x + 8] = ink
    return out


def cloud(cells, top=K | 7, mid=K | 6, low=K | 5):
    """A long cloud: two mirrored ends and a repeating middle."""
    h, w = 32, 48
    y, x = np.mgrid[:h, :w] + 0.5
    puffs = ((9, 24, 7), (20, 18, 10), (33, 13, 12), (48, 15, 12), (28, 22, 9), (42, 22, 9), (14, 26, 6))
    end = canvas(w, h)
    for cx, cy, r in puffs:
        d = np.hypot(x - cx, (y - cy) * 1.15) / r
        v = 0.55 - 0.45 * (y - cy) / r - 0.15 * (x - cx) / r
        hit = (d < 1) & (y < 29)
        end[hit] = bands(v, [low, mid, mid, top, top])[hit]
    middle = np.concatenate([end[:, 32:48], end[:, 32:48][:, ::-1]], 1)
    return np.concatenate([end] + [middle] * cells + [end[:, ::-1]], 1)


STEPS = [(0, 1), (296, 2), (520, 3), (600, 4), (672, 5), (728, 6), (776, 7)]  # sky colour from y


def paint_background():
    """-> (picture, layer number per 8-pixel row)."""
    W, H = 512, BG_H
    bg = canvas(W, H)
    for (y0, c), nxt in zip(STEPS, STEPS[1:] + [(H, 7)]):
        bg[y0 : nxt[0]] = K | c
        if c > 1:  # three dithered rows lead into each new colour
            for k, level in enumerate((0.75, 0.5, 0.25)):
                yy = y0 - 24 + k * 8
                bg[yy : yy + 8][np.tile(BAYER > level, (2, W // 4))] = K | c
    rng = np.random.default_rng(25)

    def flat(r, c):
        cell = bg[r * 8 : r * 8 + 8, c * 8 : c * 8 + 8]
        return cell.min() == cell.max()

    # stars sit in single cells: a few dots and one twinkling cross per colour
    for r in range(1, 66):
        for c in range(64):
            if not flat(r, c) or rng.random() > 0.085 * (1.25 - r / 66):
                continue
            kind = rng.integers(0, 9)
            cell = bg[r * 8 : r * 8 + 8, c * 8 : c * 8 + 8]
            if kind < 6:
                yy, xx = ((2, 5), (5, 1), (6, 6))[kind % 3]
                cell[yy, xx] = K | (8 if kind < 3 else 9)
            else:
                cell[1:6, 3] = cell[3, 1:6] = K | 8
                cell[3, 3] = K | (13 + kind - 6)

    # aurora: curtains of vertical rays, one cell wide each
    for base, code, seed in ((17, K | 15, 0.0), (27, K | 10, 0.37)):
        drop = np.round(3.2 * np.sin(2 * np.pi * (np.arange(64) / 64 + seed)) + 1.4 * np.sin(2 * np.pi * (np.arange(64) / 21.33 + seed))).astype(int)
        for c in range(64):
            foot = (base + drop[c]) * 8
            step = int(np.clip(drop[(c + 1) % 64] - drop[c], -2, 2))
            reach = 5 + (c * 5 + int(seed * 10)) % 3
            for xx in range(8):
                hem = foot + int(np.floor(step * (xx + 0.5)))
                for yy in range(foot - 8 * reach, hem):
                    k = max((foot - 1 - yy) // 8, 0)
                    level = (0.92, 0.62, 0.45, 0.30, 0.18, 0.10, 0.06)[k + 7 - reach if k else 0]
                    if yy >= hem - 3 or BAYER[yy % 4, xx % 4] < level:
                        bg[yy, c * 8 + xx] = code

    # moon
    y, x = np.mgrid[:H, :W]
    mx, my, mr = 376, 400, 32
    m = disc(W, H, mx, my, mr)
    d = np.hypot(x - mx + 12, y - my + 10) / mr
    bg[m] = bands(1.25 - d * 0.55, [K | 9, K | 8, K | 8], 0.6)[m]
    for cx, cy, r in ((-10, 4, 7), (9, -12, 5), (12, 12, 8), (-6, 19, 4), (-18, -9, 4)):
        bg[disc(W, H, mx + cx, my + cy, r, r * 0.9) & m] = K | 9
        bg[disc(W, H, mx + cx + 1, my + cy + 1.4, r * 0.7, r * 0.6) & m] = K | 8

    for cx, cy, n in ((24, 456, 1), (264, 480, 3), (128, 560, 3), (376, 568, 1), (-40, 616, 0), (272, 624, 1)):
        art = cloud(n)
        for wrap in (0, W):
            paste(bg, art, cx + wrap, cy)

    mountains(bg, [(40, 704), (136, 664), (232, 696), (344, 672), (440, 696)], K | 10, K | 6, K | 5, 752, K | 7)
    mountains(bg, [(72, 752), (192, 768), (312, 752), (432, 768)], K | 8, K | 10, K | 11, 832, K | 7)

    # rolling hills with a village
    line = 848 + ground_line([(64, 1), (64, 0), (64, -1), (64, 0)] * 2)
    for xx in range(W):
        a = int(line[xx])
        bg[a:, xx] = K | 10
        bg[a : a + 3, xx] = K | 8
    small, house = pine(29), cottage()
    small = np.pad(small, ((3, 0), (3, 4)))[:, :24]
    house = np.pad(house, ((4, 0), (0, 0)))
    for px in (0, 24, 72, 120, 176, 200, 256, 288, 328, 384, 408, 480):
        paste(bg, small, px, int(line[px + 8]) // 8 * 8 - 24)
    for hx in (40, 144, 224, 344, 440):
        paste(bg, house, hx, int(line[hx + 20]) // 8 * 8 - 16)
    # church
    paste(bg, house, 296, 840)  # all of it above row 880, where the next layer starts
    tower = canvas(16, 56)
    for yy in range(56):
        half = 1 + yy * 6 // 24 if yy < 24 else 7
        tower[yy, 8 - half : 8 + half] = K | (8 if yy < 24 else 11)
        tower[yy, 8 - half] = tower[yy, 7 + half] = K | 1
    tower[32:38, 6:10] = K | 13
    paste(bg, tower, 312, 824)

    # front row of dark pines on a snowbank
    bank = 936 + ground_line([(32, 1), (32, 0), (32, -1), (32, 0)] * 4)
    tall = pine(69, tip=K | 10)
    tall = np.pad(tall, ((3, 0), (2, 3)))[:, :48]
    for i, px in enumerate(range(0, W, 32)):
        paste(bg, tall, px - 8, 880 + (0, 16, 8, 24, 0, 8, 24, 16)[i % 8])
    paste(bg, tall, W - 8, 880)
    for xx in range(W):
        a = int(bank[xx])
        bg[a:, xx] = K | 10
        bg[a : a + 4, xx] = K | 8
        bg[a + 26 :, xx] = K | 11

    rows = np.zeros(H // 8, int)
    for r in range(H // 8):
        yy = r * 8
        rows[r] = 0 if yy < 440 else 1 if yy < 536 else 2 if yy < 656 else 3 if yy < 744 else 4 if yy < 824 else 5 if yy < 880 else 6
    return bg, rows


def sky_palette(t):
    """The sky line for climb progress t (0 on the ground, 1 at the star)."""
    #        0      1      2      3      4      5      6      7      8      9     10     11     12     13     14     15
    dusk = [0x402, 0x402, 0x604, 0x826, 0xA48, 0xA6A, 0x88C, 0x8AE, 0xEEE, 0xCCE, 0xEAA, 0xA66, 0xC88, 0x4CE, 0x28E, 0x6CE]
    blue = [0x400, 0x200, 0x400, 0x622, 0x844, 0xA66, 0xC88, 0xEAA, 0xEEE, 0xACE, 0xEC8, 0xA64, 0xC86, 0x6EE, 0xEEE, 0xCEA]
    deep = [0x200, 0x200, 0x200, 0x400, 0x622, 0x844, 0xA66, 0xC88, 0xEEE, 0xACE, 0xA82, 0x842, 0xA64, 0xCEE, 0xEEE, 0x8C4]
    stops = [(0.0, dusk), (0.10, dusk), (0.38, blue), (0.72, deep), (1.0, deep)]
    for (a, pa), (b, pb) in zip(stops, stops[1:]):
        if t <= b:
            f = (t - a) / (b - a)
            return [mix(p, q, f) for p, q in zip(pa, pb)]
    return list(deep)


def mix(a, b, f):
    out = 0
    for s in (0, 4, 8):
        u, v = a >> s & 14, b >> s & 14
        out |= (int(round((u + (v - u) * f) / 2)) * 2) << s
    return out
