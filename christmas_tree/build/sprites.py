"""Pack sprite pictures into tile blocks and stock-format sprite mappings.

A *block* is art that is loaded together.  Its frames are lists of layers
(picture, x, y) relative to the object's position, front layer first; each
layer uses one palette line.
"""

import struct

import numpy as np

from .tiles import pack


class Block:
    def __init__(self, name):
        self.name = name
        self.tiles = []
        self.known = {}
        self.frames = []
        self.names = {}

    def frame(self, name, *layers, priority=False):
        """Add a frame; layers are (picture, x, y) or a picture to centre."""
        pieces = []
        for layer in layers:
            if isinstance(layer, np.ndarray):
                layer = (layer, -(layer.shape[1] // 2), -(layer.shape[0] // 2))
            pieces += self._cut(*layer, priority)
        self.names[name] = len(self.frames)
        self.frames.append(pieces)
        return self

    def _cut(self, art, x, y, priority):
        h, w = art.shape
        art = np.pad(art, ((0, -h % 8), (0, -w % 8)))
        used = art.reshape(art.shape[0] // 8, 8, art.shape[1] // 8, 8).any((1, 3))
        out = []
        rows, cols = used.shape
        for r0 in range(0, rows, 4):
            for c0 in range(0, cols, 4):
                part = used[r0 : r0 + 4, c0 : c0 + 4]
                if not part.any():
                    continue
                rr, cc = np.flatnonzero(part.any(1)), np.flatnonzero(part.any(0))
                r1, r2, c1, c2 = r0 + rr[0], r0 + rr[-1] + 1, c0 + cc[0], c0 + cc[-1] + 1
                pic = art[r1 * 8 : r2 * 8, c1 * 8 : c2 * 8]
                lines = np.bincount(pic[pic > 0] >> 4, minlength=4)
                tile, flip = self._store(pic & 15)
                word = tile | flip | (int(lines.argmax()) << 13) | (0x8000 if priority else 0)
                size = (c2 - c1 - 1) << 2 | (r2 - r1 - 1)
                out.append(struct.pack(">bBHb", y + r1 * 8, size, word, x + c1 * 8))
        return out

    def _store(self, pic):
        for flip, view in ((0, pic), (0x0800, pic[:, ::-1]), (0x1000, pic[::-1]), (0x1800, pic[::-1, ::-1])):
            key = view.shape, view.tobytes()
            if key in self.known:
                return self.known[key], flip
        at = len(self.tiles)
        h, w = pic.shape
        for c in range(0, w, 8):
            for r in range(0, h, 8):
                self.tiles.append(pic[r : r + 8, c : c + 8])
        self.known[pic.shape, pic.tobytes()] = at
        return at, 0

    @property
    def size(self):
        return len(self.tiles)

    def art(self):
        return pack(np.array(self.tiles)).tobytes()

    def mapping(self):
        table, body, at = b"", b"", 2 * len(self.frames)
        for pieces in self.frames:
            table += struct.pack(">H", at + len(body))
            body += bytes([len(pieces)]) + b"".join(pieces)
            body += b"\0" * (len(body) % 2)
        return table + body


def allocate(items, sizes, tiles, reach):
    """Give every placed object's art a VRAM address.

    items: [(block name, [(x, y), ...])] in route order.  Objects within *reach*
    of each other can be loaded together, so their art must not overlap unless
    it is the same block at the same address.  Returns (first tile per item,
    list of (block, first tile) instances, most tiles in use around any item).
    """
    points = [np.array(p) for _, p in items]
    boxes = np.array([[*p.min(0), *p.max(0)] for p in points])
    near = []
    for i, b in enumerate(boxes):
        gap_x = np.maximum(boxes[:, 0] - b[2], b[0] - boxes[:, 2])
        gap_y = np.maximum(boxes[:, 1] - b[3], b[1] - boxes[:, 3])
        close = []
        for j in np.flatnonzero((gap_x <= reach[0]) & (gap_y <= reach[1])):
            d = np.abs(points[i][:, None] - points[j][None])
            if j != i and ((d[..., 0] <= reach[0]) & (d[..., 1] <= reach[1])).any():
                close.append(int(j))
        near.append(close)
    names = [name for name, _ in items]
    crowd = [sum(sizes[n] for n in {names[j] for j in near[i]} | {names[i]}) for i in range(len(items))]
    best = None
    for seed in range(12):
        at, waiting = arrange(names, sizes, tiles, near, crowd, np.random.default_rng(seed))
        instances = sorted({(names[i], at[i]) for i in at})
        if best is None or (len(waiting), len(instances)) < (len(best[1]), len(best[2])):
            best = at, waiting, instances
    at, waiting, instances = best
    if waiting:
        i = waiting[0]
        rivals = sorted({names[j] for j in near[i]} | {names[i]}, key=lambda n: -sizes[n])
        raise SystemExit(
            f"{len(waiting)} objects without video memory; first {names[i]} at {items[i][1][0]}: "
            + ", ".join(f"{n} {sizes[n]}" for n in rivals) + f" = {crowd[i]} of {len(tiles)}"
        )
    return [at[i] for i in range(len(items))], instances, max(crowd)


def arrange(names, sizes, tiles, near, crowd, rng):
    """One try -> {item: first tile}, the items that found no room."""
    lo, hi = tiles.start, tiles.stop

    def spans(i):
        """What the neighbours of item i use: {(first, end, name): [items]}"""
        out = {}
        for j in near[i]:
            if j in at:
                out.setdefault((at[j], at[j] + sizes[names[j]], names[j]), []).append(j)
        return out

    def places(name, size, rivals):
        known = sorted({at[j] for j in at if names[j] == name})
        edges = [b for _, b, _ in rivals] + [a - size for a, _, _ in rivals]
        return [p for p in dict.fromkeys([*known, lo, hi - size, *edges]) if lo <= p <= hi - size]

    # the big and the crowded ones first ...
    at, waiting = {}, []
    for i in sorted(range(len(names)), key=lambda i: -(sizes[names[i]] + 0.25 * crowd[i])):
        name, rivals = names[i], spans(i)
        size = sizes[name]
        for pos in places(name, size, rivals):
            if all(pos + size <= a or b <= pos or (n == name and a == pos) for a, b, n in rivals):
                at[i] = pos
                break
        else:
            waiting.append(i)
    # ... then whoever found no room takes the cheapest place and moves others out
    worth = np.ones(len(names))
    for _ in range(3000):
        if not waiting:
            break
        i = waiting.pop(int(rng.integers(len(waiting))))
        name, rivals = names[i], spans(i)
        size, offers = sizes[name], []
        for pos in places(name, size, rivals):
            out = [j for (a, b, n), js in rivals.items() if pos < b and a < pos + size and not (n == name and a == pos) for j in js]
            offers.append((sum(worth[j] for j in out) + rng.random() * 0.5, pos, out))
        _, at[i], out = min(offers)
        for j in out:
            del at[j]
            worth[j] += 1
        waiting += out
    return at, waiting
