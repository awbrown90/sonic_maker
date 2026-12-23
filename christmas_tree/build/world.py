"""The painted, solid world: terrain brushes that draw and collide together."""

from contextlib import contextmanager

import numpy as np

from . import art_decor as decor
from . import art_toys as toys
from . import art_tree as tree
from .paint import *

from .objects import IDS as KINDS

W, H = 4096, 6144
SINK_IN = 2  # Sonic's feet settle this far into the snow


def path_points(x, y, path):
    """(length, slope in eighths) pairs -> xs and tops, left to right."""
    tops, at = [], float(y)
    for length, slope in path:
        tops.append(at + slope / 8 * (np.arange(length) + 0.5))
        at += slope / 8 * length
    tops = np.floor(np.concatenate(tops))
    return np.arange(x, x + len(tops)), tops


class World:
    def __init__(self):
        self.fg = canvas(W, H)
        self.solid = np.zeros((H, W), np.uint8)
        self.solid_b = None
        self.prio = np.zeros((H // 8, W // 8), bool)
        self.surfaces = []
        self.slopes = []  # the surfaces of branches and ground, whose steepness is known
        self.objects = []
        self.rings = []
        self.angles = -np.ones((H // 16, W // 16), int)
        self.path_a = np.zeros((H, W), np.uint8)  # solid only on one side of a loop
        self.path_b = np.zeros((H, W), np.uint8)
        self.travels = {}  # art block -> places its object moves through
        self.zips, self.helices, self.boughs = [], [], []
        self.bedded = []  # stretches of ground with something standing in the snow
        self.leaf = np.zeros((H, W), np.uint8)  # 1: a branch's needles, 2: pinned to its front
        self.ties = []
        self.track_length = 0

    # --- queries ----------------------------------------------------------
    def top(self, x, near):
        """The walking surface at x closest to height *near*."""
        best = None
        for x0, tops in self.surfaces:
            i = int(x) - x0
            if 0 <= i < len(tops):
                y = tops[i]
                if best is None or abs(y - near) < abs(best - near):
                    best = y
        if best is None:
            raise ValueError(f"no surface at x={x} near y={near}")
        return int(best)

    # --- objects ----------------------------------------------------------
    def put(self, kind, x, y, sub=0, flip=0, flags=0):
        self.objects.append((int(x), int(y), kind, sub & 255, flip, flags))

    def ring(self, x, y):
        self.rings.append((int(x), int(y)))

    def ring_row(self, x, near, n, gap=24, lift=24):
        """Rings floating over whatever surface is below them."""
        for i in range(n):
            xx = x + i * gap
            self.ring(xx, self.top(xx, near) - lift)

    def ring_arc(self, x, y, w, h, n):
        for i in range(n):
            t = i / (n - 1)
            self.ring(x + w * t, y - h * 4 * t * (1 - t))

    # --- terrain ----------------------------------------------------------
    def _solid_under(self, xs, tops, depth, kind, both=True):
        for x, y in zip(xs, tops):
            if 0 <= x < W:
                a = int(y) + SINK_IN
                col = self.solid[a : a + depth, x]
                np.maximum(col, kind, out=col)

    def bough(self, x, y, path, thick=64, snow=7, ends=(True, True), solid=True, shades=None, tips=24):
        """A snow-topped branch.  *thick* is its depth in the middle."""
        xs, tops = path_points(x, y, path)
        n = len(xs)
        e = np.ones(n)
        run = min(180, n // 2)
        ramp = np.sin(np.linspace(0, np.pi / 2, run))
        if ends[0]:
            e[:run] = np.minimum(e[:run], ramp)
        if ends[1]:
            e[-run:] = np.minimum(e[-run:], ramp[::-1])
        depth = tips + (thick - tips) * e
        # painted on a sheet of its own first (in step with the needles' grid), to
        # know where its needles are
        ox, oy = (x - 48) // 32 * 32, int(tops.min() - 48) // 24 * 24
        sheet = canvas(n + 128, int((tops + depth).max()) + 64 - oy)
        tree.bough(sheet, xs - ox, tops - oy, depth, snow, ends, shades or (tree.BRIGHT, tree.MIDDLE, tree.DEEP))
        paste(self.fg, sheet, ox, oy)
        part = self.leaf[oy : oy + sheet.shape[0], ox : ox + sheet.shape[1]]
        part[sheet[: part.shape[0], : part.shape[1]] > 0] = 1
        self.boughs.append((xs, tops, depth))
        if solid:
            self._solid_under(xs, tops, 34, 1)
            self.surfaces.append((x, tops + SINK_IN))
            self.slopes.append((x, tops + SINK_IN))
        return xs, tops

    def ground(self, x, y, path, floor=H):
        """Snow over checkered soil, solid all the way down."""
        xs, tops = path_points(x, y, path)
        yy = np.arange(H)
        for x_, t in zip(xs, tops):
            if not 0 <= x_ < W:
                continue
            a = int(t)
            col = self.fg[a:floor, x_]
            k = yy[a:floor]
            check = ((k // 16) + (x_ // 16)) & 1
            soil = np.where(check, BARK[1], BARK[2])
            sub = (k % 16, x_ % 16)
            edge = (sub[0] == 15) | (sub[1] == 15)
            soil = np.where(edge, np.where(check, BARK[0], BARK[1]), soil)
            deep = k - a
            soil = np.where(deep > 72, np.where(check, BARK[0], BARK[1]), soil)
            soil = np.where(deep > 120, np.where(check, INK, BARK[0]), soil)
            soil = np.where(deep > 168, INK, soil)
            col[:] = soil
            self.solid[a + SINK_IN : floor, x_] = 2
        # a deep snow cap with long drips
        for x_, t in zip(xs, tops):
            if 0 <= x_ < W:
                a = int(t)
                d = 13 + int(round(5 * abs(np.sin(x_ * np.pi / 32)) ** 1.5 + 3 * abs(np.sin(x_ * np.pi / 16 + 0.7))))
                self.fg[a : a + d, x_] = SNOW[2]
                self.fg[a + d - 5 : a + d, x_] = SNOW[1]
                self.fg[a + d - 2 : a + d, x_] = SNOW[0]
                self.fg[a + d : a + d + 2, x_] = INK
                if x_ % 32 in (6, 7, 8, 9):
                    self.fg[a + 4, x_] = SNOW[1]
                if x_ % 32 in (20, 21, 22):
                    self.fg[a + 7, x_] = SNOW[1]
        self.surfaces.append((x, tops + SINK_IN))
        self.slopes.append((x, tops + SINK_IN))
        self.earth = xs, tops.astype(int), self.fg[int(tops.min()) :].copy()

    def bed(self, x0, x1, door=(0, 0)):
        """Whatever has been painted on the ground from x0 to x1 stands in the snow,
        not on it: the ground comes in front of its foot again, and a little snow
        has drifted against it.  *door*: columns that stay clear."""
        xs, tops, earth = self.earth
        self.bedded.append((x0, x1))
        for x in range(x0 - 9, x1 + 9):
            if door[0] <= x < door[1]:
                continue
            line = tops[x - xs[0]]
            near = min(x - x0, x1 - 1 - x)  # to its nearer corner; negative: outside
            if near < 0:
                drift = 4.4 * (1 + near / 9.5) ** 1.4
            else:
                drift = 1.6 + 2.8 * np.exp(-((near / 6) ** 2)) + 0.9 * np.sin(x * 0.52)
            drift = max(int(round(drift)), 0)
            self.fg[line:, x] = earth[line - tops.min() :, x]
            self.fg[line - drift : line, x] = SNOW[2]
            if drift:
                self.fg[line - drift, x] = SNOW[1]

    def low(self, x0, x1):
        """The lowest point of the ground between x0 and x1: nothing that stands
        there may end above it."""
        xs, tops, _ = self.earth
        return int(tops[x0 - xs[0] : x1 - xs[0]].max()) + SINK_IN

    def shelf(self, x, near, half):
        """Level the snow of a slope under a thing with a flat foot."""
        base = self.top(x, near) - SINK_IN
        for d in range(-half - 5, half + 5):
            line = self.top(x + d, near) - SINK_IN
            over = max(abs(d + 0.5) - half, 0)
            edge = base + int(round(over**2 / 5))
            if edge < line:
                self.fg[edge:line, x + d] = SNOW[2]
                self.fg[edge, x + d] = SNOW[1] if over else SNOW[2]

    def gift(self, x, w, h, paper=toys.RED, ribbon=toys.GOLD, pattern="dots", topped=True):
        """A present on the ground; its lid can be stood on."""
        base = self.low(x, x + w)
        art, bow_h = toys.gift(w, h, paper, ribbon, pattern, topped=topped)
        paste(self.fg, art, x, base - h - bow_h)
        self.solid[base - h + 1 : base + 4, x + 2 : x + w - 2] = 2
        self.surfaces.append((x + 2, np.full(w - 4, base - h + 1)))
        self.bed(x + 4, x + w - 4)

    def tunnel_gift(self, x, w, h, door=72, paper=toys.RED, ribbon=toys.GOLD, pattern="stars"):
        """A present big enough to run through."""
        art, bow_h = toys.gift(w, h, paper, ribbon, pattern, lid=16, bands=(0.5,))
        base = self.low(x, x + w)
        top = base - h
        paste(self.fg, art, x, top - bow_h)
        # cut the front away: dark inside, a patterned back wall, side posts
        a, b = x + 4, x + w - 4
        inside = self.fg[base - door : base, a:b]
        y, xx = np.mgrid[: door, : b - a]
        dk, md = paper[0], paper[4]
        wall = np.where(((xx // 16 + y // 16) & 1) == 0, dk, md)
        inside[:] = wall
        inside[:3] = md
        arc = np.round(6 * np.abs(np.sin(xx[0] * np.pi / 24))).astype(int)
        for i in range(b - a):
            inside[: 8 + arc[i], i] = paper[2]
            inside[6 + arc[i] : 8 + arc[i], i] = md
        self.solid[top + 1 : base - door, x + 2 : x + w - 2] = 2  # from the lid down to the door
        self.surfaces.append((x + 2, np.full(w - 4, top + 1)))
        # the side posts stand in front of Sonic
        for px in (x // 8 * 8, (x + w) // 8 * 8 - 16):
            post = toys.candy(16, door)
            paste(self.fg, post, px, base - door)
            self.prio[(base - door) // 8 : base // 8, px // 8 : px // 8 + 2] = True
        self.bed(x, x + w, door=(x // 8 * 8 + 16, (x + w) // 8 * 8 - 16))

    # --- decoration ---------------------------------------------------------
    def art(self, art, x, y, solid=0, prio=False):
        """Paint a picture; solid=1 makes its upper outline a platform, 2 a block."""
        x, y = int(x), int(y)
        paste(self.fg, art, x, y)
        m = art > 0
        if solid == 2:
            part = self.solid[y : y + art.shape[0], x : x + art.shape[1]]
            part[m] = 2
            ys = np.flatnonzero(m.any(1))
            self.surfaces.append((x, np.full(art.shape[1], y + ys[0])))
        elif solid == 1:
            cols = np.flatnonzero(m.any(0))
            tops = np.array([np.argmax(m[:, c]) for c in cols])
            keep = np.abs(np.gradient(np.convolve(np.pad(tops, 2, "edge"), np.ones(5) / 5, "valid"))) < 0.95
            for c, t in zip(cols[keep], tops[keep]):
                self.solid[y + t + 1 : y + t + 17, x + c] = 1
            self.surfaces.append((x + cols[0], y + tops + 1))
        if prio:
            self.prio[y // 8 : -(-(y + art.shape[0]) // 8), x // 8 : -(-(x + art.shape[1]) // 8)] = True

    @contextmanager
    def pinned(self, x0, y0, x1, y1):
        """What gets painted in this box hangs in front of the threads."""
        box = np.s_[int(y0) : int(y1), int(x0) : int(x1)]
        before = self.fg[box].copy()
        yield
        self.leaf[box][self.fg[box] != before] = 2

    def tie(self, x, y):
        """A gold thread down to (x, y) from the branch above, whichever that is."""
        x, y = int(x), int(y)
        reach = self.leaf[max(y - 520, 0) : y, x]
        needles = np.flatnonzero(reach == 1)
        if not len(needles):
            raise SystemExit(f"a thread at x = {x} has no branch above y = {y} to hang from")
        rows = np.arange(y - len(reach) + needles[-1] + 1, y)
        for column, colours in ((x, tree.thread(rows)), (x + 1, np.full(len(rows), INK))):
            free = self.leaf[rows, column] == 0
            self.fg[rows[free], column] = colours[free]

    def hang(self, art, x, y, grip, at=None, flat=None):
        """An ornament to stand on whose top middle is at (x, y), on a thread.

        *grip*: half the width on which Sonic finds a foothold.  *at*: columns of
        the picture its threads are tied to.  *flat*: the row on which he stands
        if it is not to be the outline."""
        left = x - art.shape[1] // 2
        for column in at or (art.shape[1] // 2,):
            self.tie(left + column, y + np.argmax(art[:, column] > 0) + 1)
        self.art(art, left, y, 0 if flat else 1)
        if flat:
            self.foothold(np.arange(x - grip, x + grip), np.full(2 * grip, y + flat))
        self.put(KINDS["Grip"], x, self.top(x, y), grip)

    def foothold(self, xs, ys):
        """A surface that only holds what comes from above."""
        for x, y in zip(xs, ys):
            self.solid[y + 1 : y + 17, x] = 1
        self.surfaces.append((xs[0], ys + 1))

    def ball(self, x, y, d, colour, pattern):
        """A big painted bauble, gently rounded for his feet."""
        art = toys.ball(d, colour, pattern)
        self.tie(x, y + 1)
        self.art(art, x - d // 2, y)
        top = y + art.shape[0] - d
        across = np.arange(-(d // 2) + 4, d // 2 - 4)
        drop = np.minimum(d / 2 - np.sqrt((d / 2) ** 2 - across**2), np.abs(across) * 0.22).astype(int)
        self.foothold(x + across, top + drop)
        self.put(KINDS["Grip"], x, top + 1, d // 2 - 4)

    def hung(self, kind, x, y, sub=0, cap=28, rise=0):
        """A thing that moves on its thread.  The thread is painted as far down as
        the cap on top of the thing can rise; the rest is drawn along with it."""
        tie = (y - rise - cap) // 8 * 8
        self.tie(x, tie)
        self.ties.append((x, y, tie))
        self.put(KINDS[kind], x, y, sub)

    def glass(self, x, y, inside):
        """A glass bauble with a monitor in it.  The cap stays when it breaks."""
        self.clasp(x, y - 34)
        self.put(KINDS["GlassBauble"], x, y, inside)

    def clasp(self, x, y):
        """A thread with a gold cap at its end, for what may leave it."""
        cap = decor.cap()
        self.tie(x, y + 2)
        paste(self.fg, cap, x - cap.shape[1] // 2, y)

    def pole(self, x, y, near):
        """A candy stick with a golden knob at (x, y) to tie a line to."""
        self.art(toys.candy(10, self.top(x, near) - y + 3), x - 5, y)
        knob = decor.knob()
        self.art(knob, x - knob.shape[1] // 2, y - knob.shape[0] // 2)

    def wire(self, x0, x1, y, near):
        """A gold wire between two sticks."""
        xs = np.arange(x0, x1)
        self.fg[y, x0:x1] = np.where(xs % 8 < 6, BARK[2], BARK[1])
        self.fg[y + 1, x0:x1] = BARK[1]
        self.fg[y + 2, x0:x1] = INK
        for x in (x0, x1):
            self.pole(x, y, near)

    def ribbon(self, x, y0, y1):
        """A red ribbon that hangs straight down, on the tile grid."""
        x = x // 8 * 8
        self.fg[y0:y1, x + 1 : x + 7] = [T | 1, T | 4, T | 5, T | 4, T | 3, T | 1]
        self.fg[-(-y0 // 8) * 8 : y1 : 8, x + 2 : x + 6] = T | 3

    def stand(self, art, x, near, solid=0, sink=2):
        y = self.top(x, near)
        self.art(art, int(x) - art.shape[1] // 2, y - art.shape[0] + sink, solid)

    def front(self, x0, y0, x1, y1):
        """Scenery cells drawn in front of sprites."""
        self.prio[int(y0) // 8 : -(-int(y1) // 8), int(x0) // 8 : -(-int(x1) // 8)] = True

    def peg(self, x, near):
        """Height of the branch at x: garlands are pinned to nothing else."""
        found = []
        for xs, tops, _ in self.boughs:
            i = min(max(int(x) - xs[0], 0), len(xs) - 1)
            if abs(xs[i] - x) <= 8:
                found.append((abs(tops[i] - near), tops[i]))
        return min(found)[1]

    def swag(self, x0, x1, near, drop=20, sag=22, kind="lights", **kw):
        """A garland pinned to the front of a bough."""
        xs, ys = tree.swag(x0, self.peg(x0, near) + drop, x1, self.peg(x1, near) + drop, sag)
        with self.pinned(x0 - 8, ys.min() - 8, x1 + 8, ys.max() + 16):
            if kind == "lights":
                tree.lights(self.fg, xs, ys, **kw)
            else:
                tree.tinsel(self.fg, xs, ys, kind, 4)

    def garland(self, x0, x1, near, step=128, **kw):
        n = max(1, round((x1 - x0) / step))
        for i in range(n):
            a = x0 + (x1 - x0) * i // n
            b = x0 + (x1 - x0) * (i + 1) // n
            self.swag(a, b, near, **kw)

    def dress(self, x0, x1, near, step=96, start=0, kinds=None):
        """Small ornaments under a bough, on the tile grid so they repeat."""
        kinds = kinds or (SMALL["red"], SMALL["cane"], SMALL["gold"], SMALL["star"], SMALL["blue"], SMALL["ginger"])
        n = start
        for x in range(x0 // 8 * 8, x1, step):
            for xs, tops, depth in self.boughs:
                i = x + 8 - xs[0]
                if 0 <= i < len(xs) and abs(tops[i] - near) < 90:
                    y = int(tops[i] + depth[i] - 14 + (n % 3) * 8) // 8 * 8
                    pic = kinds[n % len(kinds)]
                    self.tie(x + 7, y + 2)
                    with self.pinned(x - 24, y, x + 40, y + pic.shape[0]):
                        paste(self.fg, pic, x + 8 - pic.shape[1] // 2, y)
                    n += 1
                    break

    def fairy(self, points, sag=26, **kw):
        """Fairy lights strung between points on the dark foliage."""
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            xs, ys = tree.swag(x0, y0, x1, y1, sag)
            held = self.fg[ys.astype(int), xs] > 0  # not where it would hang in the sky
            tree.lights(self.fg, xs[held], ys[held], **kw)

    # --- set pieces -----------------------------------------------------------
    def holly(self, x, near, n):
        """n clumps of prickly holly, 32 pixels each."""
        art = decor.holly(n)
        y = self.top(x + 16 * n, near)
        paste(self.fg, art, int(x), y - 22)
        for k in range(n):
            self.put(KINDS["Holly"], x + 32 * k + 16, y - 10, 3)

    def loop(self, cx, base, r=104):
        """A giant wreath to run round."""
        cy = base - r
        thick = 34
        y, x = np.mgrid[: 2 * (r + thick) + 32, : 2 * (r + thick) + 32]
        oy, ox = cy - r - thick - 16, cx - r - thick - 16
        d = np.hypot(x + ox + 0.5 - cx, y + oy + 0.5 - cy)
        ring = (d >= r) & (d < r + 26) & (y + oy < base)
        for part, side in ((self.path_a, x + ox >= cx), (self.path_b, x + ox < cx)):
            m = (ring | ((d >= r) & (y + oy > cy) & (np.abs(x + ox - cx) < r) & (y + oy < base + 16))) & side
            part[oy : oy + y.shape[0], ox : ox + x.shape[1]][m] = 2
        # foliage, ribbon, berries
        art = canvas(*x.shape[::-1])
        for q, ramp, off in ((r + 15, tree.MIDDLE, 0.0), (r + 9, tree.BRIGHT, 0.5)):
            n = 44
            for k in range(n):
                a = 2 * np.pi * (k + off) / n
                px, py = cx - ox + np.cos(a) * q, cy - oy + np.sin(a) * q
                lean = int(np.rad2deg(np.arctan2(np.cos(a), np.sin(a)))) // 15 * 15
                tree.put_frond(art, px, py, ramp=tuple(ramp), length=17, half=64, lean=lean, shadow=2)
        art[(d < r)] = 0
        band = (d >= r) & (d < r + 6)
        turn = ((np.arctan2(y + oy - cy, x + ox - cx) / (2 * np.pi) * 48) % 1) < 0.5
        art[band] = np.where(turn, G | 9, G | 13)[band]
        art[(d >= r + 6) & (d < r + 7.2)] = INK
        art[(d >= r) & (d < r + 1.2)] = INK
        for k in range(12):
            a = 2 * np.pi * (k + 0.5) / 12
            px, py = cx - ox + np.cos(a) * (r + 18), cy - oy + np.sin(a) * (r + 18)
            m = (x - px) ** 2 + (y - py) ** 2 < 18
            art[spread(m)] = INK
            art[m] = G | (13 + k % 3)
        art[y + oy >= base] = 0
        paste(self.fg, art, ox, oy)
        b = toys.bow(40, toys.RED)
        paste(self.fg, b, cx - b.shape[1] // 2, cy - r - 44)
        # one slope angle per block, straight from the circle
        for by in range((cy - r - 40) // 16, (base + 15) // 16):
            for bx in range((cx - r - 40) // 16, (cx + r + 40) // 16 + 1):
                mx, my = bx * 16 + 8 - cx, by * 16 + 8 - cy
                if r - 14 < np.hypot(mx, my) < r + 40 and my < r - 2:
                    phi = np.arctan2(mx, my)
                    self.angles[by, bx] = int(round(-phi / (2 * np.pi) * 256 / 2) * 2) & 255
        swap = KINDS["PathSwap"]
        self.put(swap, cx - r - 48, base - 24, 0x10)
        self.put(swap, cx, cy - r + 20, 2)
        self.put(swap, cx + r + 48, base - 24, 0x11)
        self.put(swap, cx, base - 24, 0x20)
        # lights in the snow chase each other towards it
        for k in range(6):
            sign = decor.chevron(2 - k % 3)
            x = cx - r - 88 + 16 * k
            paste(self.fg, sign, x, self.top(x, base) + 1)

    def helix(self, cx, r, near0, near1, passes, way, half):
        """A golden ribbon round the trunk.  *half*(y) is the trunk's half width."""
        start = cx - way * r
        y0 = self.top(start, near0)
        climb = 208  # per turn: 13 tiles for each pass
        y1 = y0 - passes * climb // 2
        assert abs(y1 - self.top(start if passes % 2 == 0 else cx + way * r, near1)) < 20
        # straight pieces on the tile grid, close to the true curve
        steep = (climb // 2 - r // 2) * 2
        rise = np.concatenate([np.full(steep, 0.5), np.full(2 * r - 2 * steep, 0.25), np.full(steep, 0.5)])
        ys = np.floor(np.cumsum(rise) - rise / 2)
        for k in sorted(range(passes), key=lambda k: k % 2 == 0):  # the back first
            front = k % 2 == 0
            right = (way > 0) == front
            ramp = GOLDS if front else [T | 14, T | 14, T | 13, T | 13]
            base = y0 - climb // 2 * k
            for i in range(2 * r):
                x = cx - r + i if right else cx + r - 1 - i
                if not front and abs(x - cx) < half(base) - 8:
                    continue
                y = int(base - ys[i]) - 1
                code = np.array([ramp[min(int((1 - (j + 0.5) / 13) * 4), 3)] for j in range(13)])
                if front:
                    j = np.arange(13)
                    code[(x + j) % 16 < 2] = ramp[1]
                    code[-3:] = np.where((x % 8) < 5, T | 4, T | 3)
                self.fg[y : y + 13, x] = code
                self.fg[y - 1, x] = self.fg[y + 13, x] = TINK
        # the trunk hides him where the ribbon goes round the back, nowhere else
        for k in range(1, passes, 2):
            low = y0 - climb // 2 * k
            for y in range(int(low) - climb // 2 - 8, int(low) + 8, 8):
                h = half(y)
                self.front(cx - h + 4, y, cx + h - 4, y + 8)
        self.put(KINDS["Helix"], start, y0 - 19, len(self.helices))
        self.helices.append((cx, y0 - 19, r, climb, passes, way))
        for k in range(0, passes, 2):  # rings along the front
            for u in (0.25, 0.4, 0.55, 0.7):
                self.ring(cx - way * r * np.cos(np.pi * u), y0 - climb * (k + u) / 2 - 22)
        return y1

    def zipline(self, x0, y0, x1, y1, kind="gold"):
        """A garland between two sticks to slide down on a candy cane."""
        xs = np.arange(min(x0, x1) - 12, max(x0, x1) + 13)
        ys = y0 + (xs - x0) * (y1 - y0) / (x1 - x0)
        tree.tinsel(self.fg, xs, ys, kind, 3)
        for end in (0, -1):
            self.pole(xs[end], int(ys[end]), int(ys[end]) + 72)
        self.put(KINDS["Hook"], x0, y0, len(self.zips))
        self.travels.setdefault("Hook", []).extend((x, y0 + (x - x0) * (y1 - y0) // (x1 - x0)) for x in range(min(x0, x1), max(x0, x1), 200))
        self.zips.append((x1 - x0, y1 - y0, abs(x1 - x0)))

    def track(self, x0, x1, near, cars=2):
        """Rails, the train at their left end and a buffer at their right."""
        y = self.top(x0, near)
        for x in range(x0, x1):
            k = x % 16
            self.fg[y - 1 : y + 7, x] = T | 11 if k < 9 else SHADE
            self.fg[y - 1 : y + 7, x][-1] = TINK
            if k in (0, 8):
                self.fg[y - 1 : y + 7, x] = TINK
            self.fg[y - 4 : y, x] = [TINK, T | 12, T | 13, TINK]
        for x in (x0 - 8, x1):
            self.art(toys.gift(24, 28, toys.RED, toys.WHITE, "none", lid=8, topped=False)[0], x - 8, y - 28)
            self.bed(x - 4, x + 12, door=(x0, x1))
        train = KINDS["Train"]
        head = x0 + 74 * cars + 60
        self.track_length = x1 - 64 - head
        self.put(train, head, y - 39, 0)
        for n in range(cars):
            self.put(train, head - 86 - 74 * n, y - 27, n + 1)
        for x in range(head, x1, 160):
            self.travels.setdefault("Engine", []).append((x, y))
            self.travels.setdefault("Wagon", []).append((x, y))

    def finish(self):
        # the corner at the tip of a branch or at the foot of a present does not make
        # the snow there any steeper: whoever lands on it stays where he is
        for x0, tops in self.slopes:
            for bx in range(x0 // 16, (x0 + len(tops) - 1) // 16 + 1):
                part = tops[max(bx * 16 - x0, 0) : bx * 16 + 16 - x0]
                rise = np.polyfit(np.arange(len(part)), part, 1)[0] if len(part) > 3 else 0
                for by in {int(part.min()) // 16, int(part.max()) // 16}:
                    if self.angles[by, bx] < 0:
                        self.angles[by, bx] = int(round(np.arctan(rise) / np.pi * 64)) * 2 & 255
        self.solid_b = np.maximum(self.solid, self.path_b)
        self.solid = np.maximum(self.solid, self.path_a)
        return self

    def tables(self):
        """Assembler data for the set pieces."""
        import struct

        zips = b"".join(struct.pack(">hhhh", *z, 0) for z in self.zips) or bytes(8)
        turns = b"".join(struct.pack(">8h", *h, 0, 0) for h in self.helices) or bytes(16)
        ties = b"".join(struct.pack(">3h", *t) for t in self.ties) + struct.pack(">3h", -1, 0, 0x7000)
        return dict(XM_Zips=zips, XM_Helices=turns, XM_Ties=ties)


def _small():
    cane = toys.cane(32, 7, 6)
    man = canvas(16, 24)
    man[:] = 0
    from .art_things import Fig, WOOD

    f = Fig(16, 24)
    for x in (4, 12):
        f.ell(x, 20, 3, 3.5, WOOD)
        f.ell(x + (-1.5 if x < 8 else 1.5), 12, 2.6, 2.6, WOOD)
    f.ell(8, 14, 5, 6, WOOD).ell(8, 6, 5.5, 5.5, WOOD)
    f.dots(TINK, (6, 5), (10, 5)).dots(T | 6, (6, 8), (7, 9), (8, 9), (9, 9), (10, 8)).dots(T | 15, (8, 13), (8, 16))
    return {
        "red": toys.ball(20, "red"), "gold": toys.ball(16, "gold"), "blue": toys.ball(20, "blue", "band"), "green": toys.ball(16, "green"),
        "cane": cane, "star": toys.star(22), "ginger": f.a, "silver": toys.ball(16, "silver"), "zig": toys.ball(24, "red", "zigzag"),
    }


SMALL = _small()
