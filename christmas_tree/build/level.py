"""The act: where everything is.  Coordinates are world pixels, y down.

The route snakes up the tree: along the ground to the right, then tier by tier
from one side to the other, with the trunk at x = 2048 and the star on top.
"""

import numpy as np

from . import art_card as card
from . import art_decor as decor
from . import art_toys as toys
from . import art_tree as tree
from .objects import IDS, LAMP, MONITOR
from .paint import *
from .world import H, SMALL, W, World

TRUNK = 2048
START = (160, 5738)
STAR = (TRUNK, 296)
CHARGE = 330  # frames the light bridges last

# monitor contents
ONE_UP, SHOES, SHIELD, INVINCIBLE, RINGS = 2, 3, 4, 5, 6
RED_, BLUE_, GREEN_ = 0, 1, 2
STILL, SWING, UPDOWN, SIDEWAYS, SNAP = (n << 4 for n in range(5))

# tier: (height at the trunk, height at the tips, left end, right end)
TIERS = [
    (5120, 5216, 768, 3328), (4624, 4730, 880, 3216), (4136, 4240, 1000, 3096), (3640, 3750, 1112, 2984), (3160, 3264, 1224, 2872),
    (2672, 2768, 1336, 2760), (2184, 2272, 1448, 2648), (1696, 1776, 1568, 2528), (1232, 1304, 1680, 2416), (808, 860, 1800, 2296),
]


def trunk_half(y):
    return max(6, min(46 + max(0, y - 420) * 0.0225, 6 + (y - 340) * 0.11))


def lamp(w, x, near, n):
    w.put(LAMP, x, w.top(x, near) - 19, n)


def monitor(w, x, near, kind):
    w.put(MONITOR, x, w.top(x, near) - 15, kind)


def on(w, name, x, near, lift, sub=0, **kw):
    """Put an object so that its middle is *lift* above the surface."""
    w.put(IDS[name], x, w.top(x, near) - lift, sub, **kw)


def at(w, name, x, y, sub=0, **kw):
    w.put(IDS[name], x, y, sub, **kw)


def way_back(w, x, near, lamp_number):
    """A closed star box: opens once that lamppost has been passed and then
    sends Sonic back up to his last one."""
    on(w, "Spring", x, near, 16, 0x50 | (lamp_number & 7) << 1 | (lamp_number & 8) << 4)
    w.shelf(x, near, 20)


def bell(w, x, y):
    w.tie(x, y - 20)
    at(w, "Bell", x, y)


def lifting_cane(w, x, base, over, floor):
    """A great candy cane on a branch at (x, base).  From its hook hang a bar and
    two ribbons, *over* the reel that climbs up them from the *floor*."""
    r = (x - over) // 2
    art = toys.cane(150, r, 12, left=True)
    top = base - art.shape[0]
    w.art(art, x + 7 - art.shape[1], top)
    bar = top + r + 10
    for side in (-32, 24):
        w.ribbon(over + side, bar, floor + 3)
    w.art(decor.rod(80, 10), over - 40, bar)


def candle(w, x, near, sub):
    y = w.top(x, near)
    at(w, "Candle", x, y, sub)
    w.front(x - 16, y + 4, x + 16, y + 72)


def wheel(w, x, y, size, reverse=False):
    """Four icy plates round a snowflake; size 0-3."""
    at(w, "Flake", x, y, 4)
    for n in range(4):
        at(w, "Flake", x, y, n | size << 4 | (64 if reverse else 0))


# --- painting -----------------------------------------------------------------
def skirts(w):
    """Dark foliage behind each tier: the tree's body seen between the boughs."""
    tops = [t[0] for t in TIERS] + [STAR[1] + 34]
    for n, (mid, tip, left, right) in enumerate(TIERS):
        above, base = tops[n + 1] + 30, mid + 40
        lh, rh = (TRUNK - left) * 0.80, (right - TRUNK) * 0.80
        bare = n == 2  # the ribbon needs to see the trunk
        slim = 70
        if n == len(TIERS) - 1:  # the very tip, right under the star
            above, slim = STAR[1] + 26, 9

        def inside(x, y):
            if not above <= y <= base:
                return False
            f = ((y - above) / (base - above)) ** 1.25
            half = slim + ((lh if x < TRUNK else rh) - slim) * f
            d = abs(x - TRUNK)
            return d <= half and not (bare and d < trunk_half(y) + 6 and y > above + 60)

        def grown(x, y):  # no tuft without another one above it to grow from
            return inside(x, y) and (y - tree.PY < above or inside(x + (16 if x < TRUNK else -16), y - tree.PY))

        tree.foliage(w.fg, grown, (left, above, right, base), tree.FAR)
        # strings of fairy lights across the dark part
        for row, f in enumerate((0.42, 0.80)):
            y = int(above + (base - above) * f)
            for side, wide in ((-1, lh), (1, rh)):
                reach = (70 + (wide - 70) * f**1.25) - 24
                inner = trunk_half(y) + 20 if bare else 0
                if reach - inner < 90:
                    continue
                count = max(1, round((reach - inner) / 170))
                xs = np.linspace(inner, reach, count + 1)
                pts = sorted((int(TRUNK + side * x) // 8 * 8, y + int(k % 2) * 16) for k, x in enumerate(xs))
                w.fairy(pts, 24, start=row * 12)
    tree.foliage(w.fg, lambda x, y: 5140 <= y <= 5236 - abs(x - TRUNK) * 0.02 and abs(x - TRUNK) < 1050, (980, 5130, 3110, 5250), tree.FAR)


def hollow(w, x0, x1, base, height):
    """The way through the trunk."""
    c, half = (x0 + x1) / 2, (x1 - x0) / 2
    for x in range(x0 - 6, x1 + 6):
        u = (x + 0.5 - c) / half
        t = base - height * max(0.0, 1 - min(abs(u), 1) ** 4) ** 0.5 if abs(u) < 1 else base
        t = int(t)
        for y in range(max(t - 6, 0), base):
            if y < t or abs(u) >= 1:
                w.fg[y, x] = BARK[2] if (y + x) % 5 else BARK[1]
            else:
                deep = min((y - t) / 26, 1) * min((1 - abs(u)) * half / 26, 1)
                ring = int(np.hypot(x - c, (y - base) * 1.3)) // 9 % 2
                w.fg[y, x] = INK if deep < 0.5 or ring else BARK[0]
        if abs(u) < 1:
            w.fg[t : t + 2, x] = INK


def standing_cane(w, x, near, height, left=False, prio=False):
    a = toys.cane(height, 20, 12, left)
    y = w.top(x, near)
    w.art(a, x // 8 * 8, (y - height) // 8 * 8 + 8, prio=prio)
    foot = x // 8 * 8 + (a.shape[1] - 13 if left else 1)
    w.bed(foot, foot + 12)


# --- the ground ---------------------------------------------------------------
def ground(w):
    w.ground(0, 5760, [(704, 0), (128, -1), (304, 0), (64, 2), (2200, 0), (128, 2), (296, 0), (128, -1), (144, 0)])
    hollow(w, TRUNK - 150, TRUNK + 150, 5762, 136)
    y = 5762
    standing_cane(w, 40, y, 104)
    standing_cane(w, 250, y, 80, left=True)
    w.stand(decor.house(), 1290, y, sink=0)
    w.bed(1222, 1358)
    w.gift(352, 72, 40, toys.GREEN, toys.GOLD, "none")
    w.gift(440, 88, 72, toys.RED, toys.GOLD, "stars", topped=False)
    w.gift(544, 104, 112, toys.BLUE, toys.BLUE_RIBBON, "flakes")
    for k, (letter, colour) in enumerate((("C", "red"), ("A", "green"))):
        x = 672 + k * 48
        w.art(decor.block(letter, colour), x, w.low(x, x + 48) - 48, 2)
    w.bed(672, 768)
    w.ring_row(320, y, 1)
    w.ring_arc(396, 5640, 88, 20, 4)
    w.ring_row(560, 5650, 4, 24, 40)
    w.glass(736, 5590, RINGS)
    # a present to run through, or over
    base = w.top(900, 5744)
    w.tunnel_gift(848, 280, 128, 80, toys.RED, toys.GOLD, "stars")
    w.ring_row(900, base, 7, 26, 22)
    on(w, "Gingerman", 984, base, 19)
    monitor(w, 988, base - 128, SHIELD)
    w.ring_row(890, base - 128, 3, 24, 22)
    w.ring_row(1030, base - 128, 3, 24, 22)
    # the gate stays up for as long as the button is down: push the present on to it
    w.tunnel_gift(1448, 136, 224, 96, toys.GREEN, toys.GOLD, "none")
    on(w, "PushGift", 1250, y, 17, (1392 - 1250) // 2)
    on(w, "Button", 1392, y, 2, 1)
    at(w, "Gate", 1464, y - 48, 1)
    w.ring_arc(1130, y - 60, 90, 24, 4)
    # all aboard
    lamp(w, 1610, y, 1)
    way_back(w, 1540, y, 3)
    w.track(1648, 2744, y)
    for x, n in ((2264, 3), (2424, 4), (2616, 4)):
        w.holly(x, y, n)
    for x in (1760, 2230, 2420, 2610):
        w.ring_arc(x, y - 70, 100, 34, 5)
    for x in (2330, 2528):
        at(w, "Bellbat", x, 5590)
        w.clasp(x, 5576)
    w.ring_arc(2736, 5676, 150, 22, 5)
    # round the wreath
    w.loop(3088, y, 104)
    for a in np.linspace(-1.0, 1.0, 7):
        w.ring(3088 + 80 * np.sin(a * 2.4), y - 104 + 80 * np.cos(a * 2.4))
    on(w, "Spring", 3296, y, 16, 0x10)
    for k in range(4):
        w.ring(3296, 5640 - k * 56)
    # behind the last present: somebody's sleigh
    s = w.top(3660, 5792)
    w.gift(3400, 56, 72, toys.BLUE, toys.BLUE_RIBBON, "stars", topped=False)
    w.stand(decor.sleigh(), 3640, s, 1)
    monitor(w, 3640, s - 40, ONE_UP)
    w.gift(3760, 96, 88, toys.RED, toys.GOLD, "check")
    w.gift(3856, 72, 144, toys.GREEN, toys.GOLD, "none")
    monitor(w, 3808, s - 88, RINGS)
    w.ring_row(3470, s, 5)
    # and whoever climbs even that one finds what somebody built there
    on(w, "SnowEgg", 3976, 5776, 32, SHOES)
    on(w, "Spring", 4032, 5776, 16)


# --- the tiers ----------------------------------------------------------------
def tier1(w):
    """Right to left: an easy first branch, a bridge of lights, swinging baubles."""
    b = w.bough
    b(2816, 5168, [(96, 1), (96, 2), (128, 0), (96, 1), (96, -2)], 72)
    b(1760, 5152, [(128, -1), (128, -1), (160, 0), (128, 1), (128, 0), (128, 2)], 84)
    b(1384, 5296, [(184, 1), (184, -1)], 50)
    b(704, 5168, [(152, 2), (160, 0), (128, -1), (128, -2), (128, 0)], 72)
    n = 5180
    lamp(w, 3120, n, 2)
    on(w, "Gingerman", 2960, n, 19)
    w.ring_row(2990, n, 4)
    w.ring(3044, 5105)
    w.ball(3150, 5096, 56, "gold", "zigzag")
    w.glass(3040, 5040, RINGS)
    at(w, "LightBridge", 2688, 5176, 16)
    for k in range(9):
        w.ring(2584 + 26 * k, 5142)
    way_back(w, 2520, n, 3)
    on(w, "Nutcracker", 2360, n, 30, 30)
    w.ring_row(2080, 5120, 6)
    # up here: a shortcut for good jumpers
    w.hang(decor.lantern(), 2290, 5040, 20, flat=8)
    w.ball(2348, 4968, 64, "red", "zigzag")
    w.hung("Bauble", 2244, 4920, BLUE_ | UPDOWN, rise=44)
    w.ring_arc(2186, 5000, 116, 30, 5)
    b(2000, 4992, [(56, 1), (56, -1)], 36)
    on(w, "Nutcracker", 1880, 5130, 30, 30)
    # swings over the gap, on a twig
    b(1456, 4964, [(64, 1), (128, 0), (64, 1)], 34)
    for x, up in ((1668, 5008), (1520, 4998)):
        at(w, "Bauble", x, up, (RED_ if x > 1600 else GREEN_) | SWING)
    w.ring_row(1456, 5296, 3)
    w.ring_row(1616, 5296, 2)
    w.ring_arc(1470, 5090, 210, 20, 6)
    on(w, "Spring", 1560, 5296, 14, 1)
    w.glass(1330, 5060, SHOES)
    on(w, "Gingerman", 1180, 5180, 19)
    w.ring_row(960, 5200, 6)
    w.hang(decor.stocking(), 1080, 5090, 22)
    w.hang(decor.moon(), 930, 5070, 26)
    monitor(w, 930, 5110, RINGS)
    on(w, "Spring", 800, 5190, 14, 0x31)
    for k in range(4):
        w.ring(860 + k * 34, 5040 - k * 70)
    w.garland(2816, 3320, n, 126)
    w.garland(1760, 2560, n, 133)
    w.garland(712, 1400, n, 125)
    w.dress(2860, 3300, n, 104, 0)
    w.dress(1800, 2540, n, 104, 2)
    w.dress(696, 1380, n, 104, 3)


def tier2(w):
    """Left to right: the wrecking bauble, then a slide down the garland."""
    b = w.bough
    b(880, 4720, [(80, 2), (144, 0), (160, -1), (160, -2), (256, 0), (160, -2), (160, -1), (128, 0)], 84)
    b(2232, 4784, [(80, 1), (80, -1)], 40)
    b(2472, 4752, [(72, 1), (72, -1)], 40)
    b(2704, 4688, [(128, 0), (128, 1), (128, 2), (128, -1)], 72)
    n = 4690
    lamp(w, 1240, n, 3)
    way_back(w, 1330, n, 4)
    w.ring_row(990, 4740, 5)
    w.ball(1136, 4650, 56, "gold", "band")
    b(1414, 4488, [(56, 1), (56, -1)], 34)
    at(w, "Wreck", 1470, 4519, 32)
    at(w, "Wall", 1584, w.top(1584, n) - 64, 4)
    w.glass(1752, 4590, INVINCIBLE)
    w.ring_row(1640, 4680, 4)
    on(w, "Nutcracker", 1860, n, 30, 34)
    w.ring_row(1920, 4640, 5)
    w.zipline(2104, 4532, 2700, 4632)
    for k in range(9):
        w.ring(2190 + k * 56, 4532 + (86 + k * 56) * 100 / 596 + 50)
    at(w, "Cookie", 2424, 4772)
    on(w, "Orbauble", 2980, 4720, 46)
    w.ring_row(2824, n, 5)
    w.hang(decor.lantern(), 2790, 4600, 20, flat=8)
    w.ball(2890, 4540, 64, "blue", "zigzag")
    monitor(w, 2890, 4550, RINGS)
    on(w, "Drum", 3150, 4730, 20)
    w.shelf(3150, 4730, 30)
    for k in range(6):
        w.ring(3150, 4620 - k * 60)
    w.garland(888, 2120, n, 136)
    w.garland(2704, 3208, n, 126)
    w.dress(920, 2100, n, 104, 1)
    w.dress(2740, 3200, n, 104, 3)


def tier3(w):
    """Right to left: star bumpers, then up the ribbon round the trunk."""
    b = w.bough
    b(2424, 4176, [(128, 0), (128, 1), (192, 2), (128, 0), (96, -2)], 76)
    b(1728, 4152, [(160, -1), (160, 0), (224, 1)], 76)
    b(1104, 4216, [(88, 2), (136, 0), (160, -2), (160, -1)], 64)
    n = 4180
    lamp(w, 3010, 4230, 4)
    for x, y, moving in ((2880, 4120, 0), (2780, 4070, 1), (2680, 4110, 0)):
        w.hung("Bumper", x, y, moving, cap=24, rise=40 * moving)
    w.ring_arc(2690, 4030, 180, 30, 6)
    w.ring_row(2760, 4200, 5)
    on(w, "Nutcracker", 2620, n, 30, 40)
    w.wire(2256, 2440, 4100, 4170)
    at(w, "Bauble", 2348, 4168, RED_ | SIDEWAYS)
    w.ties.append((2348, 4168, 4102))
    w.helix(TRUNK, 152, 4150, 3650, 5, -1, trunk_half)
    # past the ribbon: a quiet corner
    on(w, "Gingerman", 1820, 4150, 19)
    way_back(w, 1560, 4200, 5)
    at(w, "Cookie", 1688, 4168)
    w.ring_row(1436, 4190, 4)
    w.ring(1604, w.top(1604, 4190) - 24)
    w.hang(decor.sleigh(), 1400, 4110, 30, at=(12, 104))
    monitor(w, 1400, 4130, INVINCIBLE)
    on(w, "Snowman", 1290, 4230, 23)
    w.glass(1180, 4130, ONE_UP)
    w.ring_row(1120, 4230, 4)
    w.garland(2432, 3088, n, 131)
    w.garland(1736, 2264, n, 132)
    w.garland(1112, 1640, n, 132)
    w.dress(2460, 3080, n, 104, 0)
    w.dress(1760, 2260, n, 104, 5)
    w.dress(1130, 1640, n, 104, 2)


def tier4(w):
    """Leftwards by candlelight."""
    b = w.bough
    b(1728, 3656, [(128, -1), (304, 0), (240, 1), (160, 1), (160, 2), (136, 2), (80, -2)], 80)
    b(1588, 3792, [(64, 1), (64, -1)], 60)
    b(1112, 3728, [(80, 2), (128, 0), (128, -2), (128, -2)], 78)
    n = 3700
    lamp(w, 1790, 3650, 5)
    way_back(w, 2000, 3650, 6)
    w.ring_row(2220, 3660, 6)
    w.glass(2330, 3570, RINGS)
    candle(w, 1652, 3796, 1 | 1 << 2)
    w.ring_arc(1620, 3600, 64, 20, 3)
    candle(w, 1504, 3700, 0 | 0x20)
    candle(w, 1408, 3710, 0 | 0x10)
    candle(w, 1312, 3730, 0 | 0x20)
    w.ring_arc(1480, 3610, 48, 16, 3)
    w.ring_arc(1288, 3640, 48, 16, 3)
    at(w, "Bellbat", 1424, 3560)
    b(1376, 3500, [(48, 1), (48, -1)], 34)
    # up the tall candle
    candle(w, 1184, 3748, 2 | 3 << 2)
    w.hung("Bauble", 1148, 3462, RED_ | STILL)
    w.hung("Bauble", 1224, 3380, GREEN_ | UPDOWN, rise=44)
    for k in range(4):
        w.ring(1184, 3660 - k * 44)
    # out to the right there is nothing but the view, and something for coming here
    w.ring_row(2470, 3680, 5, 36)
    on(w, "Gingerman", 2700, 3720, 19)
    monitor(w, 2890, 3750, ONE_UP)
    w.garland(1736, 2928, n, 132)
    w.garland(1120, 1568, n, 149)
    w.dress(1760, 2900, n, 104, 1)
    w.dress(1130, 1570, n, 104, 3)


def tier5(w):
    """Left to right: run on the reel to light the bridge."""
    b = w.bough
    b(1136, 3226, [(88, 2), (80, 1), (112, 0), (168, -2), (64, 0), (88, -2), (64, -2)], 76)
    b(2112, 3172, [(192, 1), (192, 2), (160, 0), (128, 2), (88, -2)], 76)
    n = 3210
    lamp(w, 1300, 3258, 6)
    w.ring_row(1350, 3250, 4)
    way_back(w, 1480, 3250, 7)
    on(w, "Spool", 1610, 3210, 28, 0x80)
    at(w, "LightBridge", 1956, 3182, 19 | 0x80)
    for k in range(8):
        w.ring(1844 + 32 * k, 3146)
    w.hang(decor.moon(), 1750, 3080, 26)
    monitor(w, 1750, 3110, RINGS)
    on(w, "Gingerman", 2290, 3190, 19)
    on(w, "Gingerman", 2520, 3240, 19)
    at(w, "Reinbuzz", 2420, 3110, 30)
    w.ring_row(2180, 3180, 6)
    w.ring_row(2440, 3240, 5)
    w.hang(decor.stocking(), 2352, 3070, 22)
    w.ball(2560, 3120, 56, "red", "band")
    on(w, "Seesaw", 2744, 3250, 26, 1)
    for k in range(5):
        w.ring(2700, 3120 - k * 56)
    w.garland(1144, 1792, n, 130)
    w.garland(2120, 2864, n, 124)
    w.dress(1160, 1790, n, 104, 5)
    w.dress(2140, 2860, n, 104, 2)


def tier6(w):
    """Right to left through the frost."""
    b = w.bough
    b(2336, 2704, [(128, 1), (128, 2), (96, 0), (72, -1)], 70, 11)
    b(1720, 2680, [(128, -1), (208, 0)], 66, 11)
    b(1336, 2752, [(64, 2), (96, 0), (112, -2)], 60, 11)
    n = 2710
    lamp(w, 2680, 2745, 7)
    way_back(w, 2732, 2745, 8)
    on(w, "Snowman", 2450, 2720, 23)
    b(2520, 2584, [(48, 1), (48, -1)], 34, 9)
    b(1880, 2520, [(56, 1), (56, -1)], 34, 9)
    for x, y in ((2544, 2634), (2592, 2634), (1912, 2572), (1960, 2572)):
        at(w, "Icicle", x, y + 8)
    wheel(w, 2196, 2700, 1)
    for a in range(4):
        w.ring(2196 + 40 * np.cos(a * np.pi / 2), 2700 + 40 * np.sin(a * np.pi / 2))
    on(w, "Snowman", 1850, 2675, 23)
    w.ring_row(1860, 2665, 6)
    w.glass(1800, 2580, SHIELD)
    w.ring_row(1370, 2768, 6)
    wheel(w, 1424, 2604, 2, True)
    wheel(w, 1372, 2404, 2)
    for a in range(6):
        w.ring(1372 + 44 * np.cos(a * np.pi / 3), 2404 + 44 * np.sin(a * np.pi / 3))
    w.garland(2344, 2752, n, 136)
    w.garland(1728, 2048, n, 160)
    w.garland(1344, 1600, 2750, 128)
    kinds = (SMALL["silver"], SMALL["blue"], SMALL["star"])
    w.dress(2350, 2750, n, 104, 0, kinds)
    w.dress(1730, 2050, n, 104, 1, kinds)


def tier7(w):
    """Left to right: bells decide which parcels are really there."""
    b = w.bough
    b(1448, 2256, [(72, 1), (112, 0), (160, -2), (224, -1), (128, 0)], 72)
    b(2224, 2184, [(96, 2), (160, 4), (96, 0), (72, -2)], 66)
    n = 2230
    lamp(w, 1530, 2265, 8)
    w.ring_row(1570, 2265, 3)
    way_back(w, 1660, 2265, 9)
    bell(w, 1730, 2130)
    for x, y, c in ((1836, 2148, 1), (1900, 2080, 1), (1964, 2080, 1), (2028, 2016, 1)):
        at(w, "Toggle", x, y, c)
    monitor_y = 1960
    w.ball(2072, monitor_y, 64, "gold", "band")
    monitor(w, 2072, monitor_y + 6, SHIELD)
    on(w, "Nutcracker", 1960, 2200, 30, 40)
    at(w, "Reinbuzz", 2260, 2070, 26)
    w.ring_row(2070, 2200, 3)
    w.ring_row(2290, 2230, 6)
    # the parcel stairs: up the red ones to a bell, which brings out the green
    # ones, up those to another bell and on to the last red one
    bell(w, 2410, 2188)
    for x, y, c in ((2546, 2222, 0), (2624, 2150, 0), (2520, 2078, 0), (2592, 2000, 1), (2488, 1928, 1), (2560, 1850, 0)):
        at(w, "Toggle", x, y, c)
    bell(w, 2520, 1974)
    bell(w, 2488, 1826)
    for x, y in ((2614, 2110), (2634, 2110), (2582, 1960), (2602, 1960)):
        w.ring(x, y)
    w.garland(1456, 2136, n, 136)
    w.garland(2232, 2640, 2240, 136)
    w.dress(1470, 2140, n, 104, 0)
    w.dress(2240, 2640, 2240, 104, 3)


def tier8(w):
    """Right to left, then up on the reel."""
    b = w.bough
    b(2184, 1712, [(128, 1), (128, 2), (88, -1)], 62)
    b(1840, 1696, [(240, 0)], 58)
    b(1568, 1760, [(64, 1), (128, -2)], 54)
    n = 1730
    lamp(w, 2470, 1755, 9)
    on(w, "Orbauble", 2330, n, 48)
    w.ring_row(2210, 1720, 5)
    at(w, "Cookie", 2132, 1708)
    on(w, "Gingerman", 1960, 1698, 19)
    w.ring_row(1870, 1698, 6)
    b(1960, 1560, [(48, 1), (48, -1)], 34)
    at(w, "Bellbat", 2008, 1612)
    w.glass(1880, 1590, RINGS)
    w.hung("Bauble", 1800, 1740, GREEN_ | SNAP, rise=16)
    # the reel climbs up two ribbons that hang from the next branch
    on(w, "Spool", 1640, 1765, 28, 56)
    lifting_cane(w, 1696, 1298, 1640, w.top(1640, 1765))
    for k in range(7):
        w.ring(1640 + (k % 2 * 2 - 1) * 18, 1660 - k * 54)
    at(w, "Bellbat", 1730, 1360)
    w.garland(2192, 2520, n, 164)
    w.garland(1848, 2056, n, 104)
    w.garland(1576, 1752, n, 88)
    w.dress(2200, 2520, n, 104, 0)
    w.dress(1850, 2060, n, 104, 2)


def tier9(w):
    """Left to right as fast as you can."""
    b = w.bough
    b(1680, 1296, [(96, 0), (160, -3), (160, 0), (160, 2), (160, 1)], 66)
    n = 1270
    lamp(w, 1740, n, 10)
    w.glass(1850, 1160, SHOES)
    w.ring_row(1800, n, 14, 34)
    on(w, "Gingerman", 2060, 1236, 19)
    on(w, "Gingerman", 2240, 1270, 19)
    at(w, "Reinbuzz", 2140, 1140, 30)
    on(w, "Spring", 2392, 1296, 14, 0x31, flip=1)
    # for whoever jumps clean over it
    b(2440, 1392, [(56, 1), (56, -1)], 36)
    on(w, "Spring", 2496, 1392, 14, 0x11)
    w.garland(1688, 2408, n, 144)
    w.dress(1700, 2410, n, 104, 1)


def crown(w):
    b = w.bough
    b(1800, 848, [(96, -1), (128, -2), (96, 0), (96, 2), (80, 1)], 60)
    n = 830
    on(w, "Orbauble", 1880, n, 48)
    w.ring_row(1840, n, 8, 30)
    b(1928, 728, [(44, 1), (44, -1)], 36)
    b(2072, 656, [(40, 1), (40, -1)], 34)
    b(1944, 584, [(36, 1), (36, -1)], 32)
    b(2072, 516, [(32, 1), (32, -1)], 30)
    b(1996, 440, [(52, 0), (52, 0)], 28)
    w.ring_arc(1940, 700, 64, 8, 3)
    w.ring_arc(2080, 628, 60, 8, 3)
    w.ring_arc(1950, 556, 60, 8, 3)
    at(w, "Star", *STAR)
    w.garland(1808, 2288, n, 120)
    w.dress(1820, 2280, n, 104, 0)


def build():
    w = World()
    tree.trunk(w.fg, lambda y: TRUNK - trunk_half(y), lambda y: TRUNK + trunk_half(y), 380, 5790)
    skirts(w)
    # upper tiers first: ornaments hang in front of what is behind them
    for part in (crown, tier9, tier8, tier7, tier6, tier5, tier4, tier3, tier2, tier1, ground):
        part(w)
    card.paint(w)
    return w.finish()


if __name__ == "__main__":
    import sys
    from PIL import ImageDraw

    w = build()
    im = rgb(w.fg)
    d = ImageDraw.Draw(im)
    names = {v: k for k, v in IDS.items()} | {LAMP: "Lamp", MONITOR: "TV"}
    for x, y in w.rings:
        d.ellipse((x - 7, y - 7, x + 7, y + 7), outline=(255, 230, 0), width=3)
    for x, y, kind, sub, *_ in w.objects:
        d.rectangle((x - 12, y - 12, x + 12, y + 12), outline=(255, 90, 255), width=2)
        d.text((x - 10, y - 6), names.get(kind, "?")[:5], fill=(255, 255, 255))
    box = list(map(int, sys.argv[2:6])) if len(sys.argv) > 5 else [0, 0, W, H]
    k = float(sys.argv[6]) if len(sys.argv) > 6 else 0.25
    im = im.crop(box)
    im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS).save(sys.argv[1])
    print(len(w.rings), "rings", len(w.objects), "objects")
