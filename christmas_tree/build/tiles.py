"""Turn painted scenery into Genesis tiles.

An image is an array of palette codes: 0 is transparent, otherwise
``line << 4 | colour`` with colour 1-15.  :func:`compile_plane` cuts it into
8x8 cells, gives each cell one palette line, removes duplicate tiles (also
flipped ones) and assigns every tile a VRAM slot such that two tiles share a
slot only if no camera position shows both.
"""

import numpy as np

HF, VF = 0x4000, 0x8000  # flip bits in a map cell


def genesis_rgb(word):
    """Genesis colour word 0000BBB0GGG0RRR0 -> 8-bit RGB as the emulator shows it."""
    return tuple(((word >> s) & 14) * 255 // 14 for s in (0, 4, 8))


def one_line_per_cell(image, palettes):
    """Force every 8x8 cell to a single palette line, remapping the rest."""
    h, w = image.shape
    cells = image.reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3).reshape(-1, 64)
    line = cells >> 4
    solid = cells > 0
    counts = np.stack([((line == n) & solid).sum(1) for n in range(4)], 1)
    mixed = np.flatnonzero((counts > 0).sum(1) > 1)
    if len(mixed) == 0:
        return image, 0
    rgb = np.array([[genesis_rgb(c) for c in row] for row in palettes], float)
    weight = np.array([0.30, 0.59, 0.11]) ** 0.5
    # cost[a][i][b] = distance from colour i of line a to its best match in line b
    flat = (rgb * weight).reshape(4, 16, 1, 1, 3)
    dist = ((flat - (rgb * weight)[None, None, :, 1:, :]) ** 2).sum(-1)
    best, cost = dist.argmin(-1) + 1, dist.min(-1)
    out = cells.copy()
    sub = cells[mixed]
    l, c, s = sub >> 4, sub & 15, sub > 0
    total = np.stack([(cost[l, c, n] * s).sum(1) for n in range(4)], 1)
    total[counts[mixed] == 0] = np.inf  # only lines already present
    pick = total.argmin(1)
    new = best[l, c, pick[:, None]] | (pick[:, None] << 4)
    keep = l == pick[:, None]
    out[mixed] = np.where(s, np.where(keep, sub, new), 0)
    back = out.reshape(h // 8, w // 8, 8, 8).transpose(0, 2, 1, 3).reshape(h, w)
    return back.astype(np.uint8), len(mixed)


def pack(tiles):
    """(n, 8, 8) colour indices -> (n, 32) bytes of 4bpp art."""
    t = tiles.reshape(len(tiles), 32, 2).astype(np.uint8)
    return (t[:, :, 0] << 4) | t[:, :, 1]


def dedupe(image, priority):
    """-> map (cells of id | flips), tile pixels, palette/priority word per tile."""
    h, w = image.shape
    cells = image.reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3).reshape(-1, 64)
    used = np.flatnonzero(cells.any(1))
    pix = (cells[used] & 15).astype(np.uint64)
    line = (cells[used].max(1) >> 4).astype(np.uint64)
    prio = priority.reshape(-1)[used].astype(np.uint64)
    rng = np.random.default_rng(1225)
    salt = rng.integers(1, 2**63, 64, dtype=np.uint64) | np.uint64(1)
    index = np.arange(64).reshape(8, 8)
    orders = [index, index[:, ::-1], index[::-1], index[::-1, ::-1]]
    tag = (line * np.uint64(4) + prio + np.uint64(1)) * np.uint64(0x9E3779B97F4A7C15)
    hashes = np.stack([(pix @ salt[o.ravel()]) ^ tag for o in orders], 1)
    flip = hashes.argmin(1)
    key = hashes[np.arange(len(used)), flip]
    uniq, first, inverse = np.unique(key, return_index=True, return_inverse=True)
    grid = np.zeros(len(cells), np.uint16)
    bits = np.array([0, HF, VF, HF | VF], np.uint16)
    grid[used] = (inverse + 1).astype(np.uint16) | bits[flip]
    # the stored tile is the first example turned to its canonical orientation:
    # hash k used salt[order_k], so pixel p of the canonical tile is at order_k^-1
    src = cells[used[first]] & 15
    art = np.zeros((len(uniq) + 1, 64), np.uint8)
    for k, o in enumerate(orders):
        sel = np.flatnonzero(flip[first] == k)
        art[sel + 1] = src[sel][:, np.argsort(o.ravel())]
    attr = np.zeros(len(uniq) + 1, np.uint16)
    attr[1:] = (line[first] << np.uint64(13)) | (prio[first] << np.uint64(15))
    return grid.reshape(h // 8, w // 8), art.reshape(-1, 8, 8), attr


def assign_slots(grid, count, slots, window, step=2):
    """Colour tiles so that no window of cells needs two tiles in one slot.

    *slots* lists the VRAM tile numbers available.  Returns slot per tile and
    the number of slots used.  Raises if they do not fit, naming the worst spot.
    """
    rows, cols = grid.shape
    wide, high = window
    gx, gy = -(-cols // step), -(-rows // step)
    reach_x = (step - 1 + wide - 1) // step
    reach_y = (step - 1 + high - 1) // step
    ids = grid & 0x3FFF
    ys, xs = np.nonzero(ids)
    key = np.unique(ids[ys, xs].astype(np.int64) * (gx * gy) + (ys // step) * gx + xs // step)
    tile, pos = key // (gx * gy), key % (gx * gy)
    starts = np.searchsorted(tile, np.arange(count + 1))
    py, px = pos // gx, pos % gx
    words = (gx + 63) // 64
    masks = [None] * count
    area = np.zeros(count, np.int64)
    load = np.zeros((gy, gx), np.int32)
    for n in range(1, count):
        a, b = starts[n], starts[n + 1]
        y, x = py[a:b], px[a:b]
        lo, hi = max(y.min() - reach_y, 0), y.max() + 1
        m = np.zeros((hi - lo, gx), bool)
        if b - a < 60:
            for yy, xx in zip(y.tolist(), x.tolist()):
                m[max(yy - reach_y, 0) - lo : yy + 1 - lo, max(xx - reach_x, 0) : xx + 1] = True
        else:
            d = np.zeros((hi - lo + 1, gx + 1), np.int32)
            y0, x0 = np.maximum(y - reach_y, 0) - lo, np.maximum(x - reach_x, 0)
            np.add.at(d, (y0, x0), 1)
            np.add.at(d, (y + 1 - lo, x0), -1)
            np.add.at(d, (y0, x + 1), -1)
            np.add.at(d, (y + 1 - lo, x + 1), 1)
            m = d.cumsum(0).cumsum(1)[:-1, :gx] > 0
        area[n] = m.sum()
        load[lo:hi] += m
        packed = np.packbits(m, axis=1, bitorder="little")
        packed = np.pad(packed, ((0, 0), (0, words * 8 - packed.shape[1])))
        masks[n] = lo, hi, np.ascontiguousarray(packed).view(np.uint64)
    peak = np.unravel_index(load.argmax(), load.shape)
    where = (int(peak[1]) * step * 8, int(peak[0]) * step * 8)
    slots = np.asarray(slots)
    centre = np.array([(m[0] + m[1]) / 2 if m else 0 for m in masks])
    wide = area > gx * gy / 24
    orders = [
        np.argsort(-area, kind="stable"),
        np.lexsort((centre, np.where(wide, -area, 0), ~wide)),  # far-flung tiles first, then bottom up
        np.lexsort((-centre, np.where(wide, -area, 0), ~wide)),
    ]
    best = None
    for order in orders:
        used = np.zeros((len(slots) + 1, gy, words), np.uint64)
        out = np.zeros(count, np.uint16)
        top = 0
        for n in order:
            if n == 0:
                continue
            lo, hi, m = masks[n]
            columns = np.flatnonzero(m.any(0))
            c0, c1 = columns[0], columns[-1] + 1
            part = m[:, c0:c1]
            free = np.flatnonzero(~(used[: min(top + 1, len(slots)), lo:hi, c0:c1] & part).any((1, 2)))
            if len(free) == 0:
                top = len(slots) + 1
                break
            s = free[0]
            used[s, lo:hi, c0:c1] |= part
            out[n] = slots[s]
            top = max(top, s + 1)
        if best is None or top < best[1]:
            best = out, top
        if top <= load.max() + 8:
            break
    out, top = best
    if top > len(slots):
        raise SystemExit(
            f"Scenery needs more than {len(slots)} tiles at once (peak {int(load.max())} around x={where[0]} y={where[1]})"
        )
    return out, int(top), int(load.max()), where


def compile_plane(image, priority, palettes, slots, window, step=2):
    image, mixed = one_line_per_cell(image, palettes)
    grid, tiles, attr = dedupe(image, priority)
    if len(tiles) > 0x4000:
        raise SystemExit(f"{len(tiles)} different tiles; the limit is 16384")
    slot, used, peak, where = assign_slots(grid, len(tiles), slots, window, step)
    info = dict(tiles=len(tiles), slots=used, peak=peak, where=where, mixed=mixed)
    return dict(
        map=grid.astype(">u2").tobytes(),
        tiles=(attr | slot).astype(">u2").tobytes(),
        art=pack(tiles).tobytes(),
        info=info,
        image=image,
    )
