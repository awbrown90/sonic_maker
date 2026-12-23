"""The way up, as a player who knows the tree would take it."""

from .pilot import L, R


def presents(p):
    """Over the first presents and through the big red one."""
    p.run(300)
    p.jump(396, 5720)
    p.jump(484, 5688)
    p.run(500)
    p.jump(600, 5648)
    p.jump(736, 5700, until=lambda: not p.air)
    p.run(870)


def shove(p):
    """Push the present onto the button."""
    man = p.near("Gingerman", 984)
    p.wait(lambda: not man.here or abs(man.x - p.x) < 76, 300, (R,))
    if man.here:
        p.jump(man.x, man.y - 10, hold=8)
    p.run(1200)
    gate, present = p.near("Gate", 1464), p.near("PushGift", 1250)
    p.wait(lambda: present.x == 1392, 500, (R,))
    p.goto(1340)
    p.jump(1392, 5729)
    p.wait(lambda: gate.y < 5760 - 48 - 60, 200)
    p.run(1600)


def train(p):
    """Climb aboard and ride through the trunk, off into the wreath."""
    p.jump(1722, 5718)
    p.goto(1722)
    p.wait(lambda: p.air, 600)
    p.fly(3000)
    p.wait(lambda: p.x > 3200 and not p.air, 300, (R,))


def jack(p):
    """The jack-in-the-box throws him to the first branch."""
    box = p.near("Spring", 3296)
    p.goto(3240)
    p.jump(box.x, box.y - 16, until=lambda: p.vy < -9)
    p.fly(3200, 5168)


def lights(p):
    """Along the first branch and over the bridge of lights."""
    p.goto(3075)
    p.past("Gingerman", 2960, L)
    p.run(2580)
    p.past("Nutcracker", 2360, L)
    p.run(1970)


def hop_on(p, name, x, y=None, dx=0, reach=300):
    """Jump on something that moves, whenever it can be done."""
    thing = p.near(name, x, y, reach)

    def after(n):
        def go():
            p.rest(n)
            p.jump(0, thing=thing, dx=dx)
            balance(p, thing)
        return go

    p.attempt([after(n) for n in range(0, 260, 6)], lambda: thing.carries, f"on to {name} at {x}")
    return thing


def balance(p, thing, limit=40):
    """Stop in the middle of what he stands on."""
    for _ in range(limit):
        gap, v = thing.x - p.x, p.speed
        if p.air or abs(v) < 0.2 and abs(gap) < 14:
            return
        p.press(*((L,) if v > 0.3 else (R,) if v < -0.3 else (R,) if gap > 0 else (L,)))


def swings(p):
    """Two swinging baubles across the gap."""
    p.past("Nutcracker", 1880, L, beyond=30)
    p.goto(1778)
    hop_on(p, "Bauble", 1668)
    p.rest(4)
    hop_on(p, "Bauble", 1520)
    p.rest(4)
    p.attempt([lambda n=n: (p.rest(n), p.jump(1370, 5160)) for n in range(0, 260, 6)], lambda: p.x < 1405 and p.y < 5170, "off the bauble")
    p.run(1320)


def twig(p):
    p.past("Gingerman", 1180, L)
    p.run(840)
    p.wait(lambda: p.vy < -9, 200, (L,))
    p.fly(960, 4740)


def wreck(p):
    """Set the great bauble swinging at the gingerbread wall."""
    p.run(1330)
    ball, wall = p.near("Wreck", 1470), p.near("Wall", 1584)
    for _ in range(4):
        p.wait(lambda: abs(ball.x - p.x) < 50, 300, (R,))
        for _ in range(100):
            if not wall.here:
                break
            p.press()
        if not wall.here:
            break
        p.goto(1330)
        p.wait(lambda: abs(ball.x - 1470) < 20, 300)
    p.wait(lambda: abs(ball.x - 1470) < 40 or ball.x > 1500, 300)
    p.attempt([lambda n=n, h=h: (p.rest(n), p.run(1400), p.jump(1600, 4680, hold=h), p.run(1650)) for n in range(0, 200, 8) for h in (24, 6)],
              lambda: p.x > 1640, "past the wrecking bauble")


def zipline(p):
    """Down the garland on a candy cane."""
    p.goto(1690)
    p.jump(1690, 4680)
    p.past("Nutcracker", 1860, R)
    hook = p.near("Hook", 2104, None, 500)
    p.attempt([lambda x=x, h=h: (p.goto(x), p.jump(hook.x, 4600, hold=h, until=lambda: p.held)) for x in (2070, 2084, 2056, 2040) for h in (24, 16, 10)],
              lambda: p.held, "on to the hook")
    p.wait(lambda: not p.held, 400)
    p.fly(2760, 4690)


def drum(p):
    """Three bounces, each higher."""
    p.past("Orbauble", 2980, R, beyond=30)
    drum = p.near("Drum", 3150)
    p.goto(3090)
    p.jump(drum.x, drum.y - 20, until=lambda: p.vy < -9)
    for power in (12, 15.5):
        p.fly(drum.x, drum.y - 20, until=lambda: p.vy < -power)
    p.fly(3040, 4230)


def ribbon(p):
    """Under the bumpers, over the gap and up the ribbon round the trunk."""
    p.past("Nutcracker", 2620, L)
    p.run(2450)
    p.attempt([lambda n=n, h=h: (p.run(2450 - n), p.jump(2244, 4160, hold=h)) for n in (0, 8, 16) for h in (24, 12)],
              lambda: p.held or p.y < 4180 and p.x < 2262, "over the gap")
    p.wait(lambda: p.held, 200, (L,))
    p.wait(lambda: not p.held, 600)
    p.wait(lambda: not p.air, 100, (L,))


def candles(p):
    """Leftwards over the candles to the tall one, which lifts him."""
    p.goto(1770)
    hop_on(p, "Candle", 1652)
    p.rest(2)
    p.attempt([lambda n=n, h=h, x=x: (p.rest(n), p.jump(x, 3680, hold=h)) for n in range(0, 300, 10) for x in (1570, 1550) for h in (24, 10)],
              lambda: not p.hurt and p.y < 3720, "off the rising candle")
    for x in (1504, 1408, 1312):
        rings = p.rings
        p.attempt([lambda n=n, g=g: (p.goto(x + g, 6), p.rest(n), p.jump(x - 48, 3740, clear=x - 16)) for n in range(0, 200, 16) for g in (40, 48, 34)],
                  lambda: not p.hurt and p.rings >= rings and p.x < x - 20, f"over the candle at {x}")
    lift = p.near("Candle", 1184)
    p.goto(1240)
    hop_on(p, "Candle", 1184)
    p.wait(lambda: lift.word(0x30) >= 190, 400)
    hop_on(p, "Bauble", 1148)
    hop_on(p, "Bauble", 1224, 3380)
    p.attempt([lambda n=n: (p.rest(n), p.jump(1256, 3250)) for n in range(0, 260, 8)], lambda: p.y < 3250 and p.x > 1150, "on to tier five")


def reel(p):
    """Run on the reel of ribbon: it lights the bridge."""
    p.goto(1560)
    p.jump(1610, 3150)
    p.wait(lambda: p.b.var("xv_charge") > 300, 400, (R,))
    p.jump(1690, 3190)
    p.run(2120)


def seesaw(p):
    """Past the gingerbread men, then the golden ball throws him up."""
    p.past("Gingerman", 2290, R)
    p.past("Gingerman", 2520, R)
    p.goto(2660)
    saw = p.near("Seesaw", 2744)
    p.jump(2708, 3230)
    p.goto(2700, 8)
    p.wait(lambda: p.vy < -9, 300)
    p.fly(2700, 2740)


def frost(p):
    """Snowmen, icicles and plates of ice turning round snowflakes."""
    p.past("Snowman", 2450, L)
    p.goto(2352)
    wheel = [t for t in things(p, "Flake") if not t.sub & 4 and t.sub >> 4 & 3 == 1]
    board(p, wheel)
    leave(p, 2030, 2690, lambda: p.x < 2050 and p.y < 2700, "off the wheel")
    p.past("Snowman", 1850, L)
    p.run(1746)
    p.jump(1570, 2740)
    p.goto(1380)


def things(p, name):
    from .pilot import NAMES, Thing
    return [Thing(p, s) for s in range(0xD800, 0xF000, 0x40) if p.b.u8(s) == NAMES[name]]


def board(p, plates, limit=140):
    """Jump on whichever plate of a turning wheel comes by first."""
    def plan(n, t, h):
        return lambda: (p.rest(n), p.jump(0, thing=t, hold=h), balance(p, t))

    p.attempt([plan(n, t, h) for n in range(0, limit, 8) for t in plates for h in (24, 12)],
              lambda: any(t.carries for t in plates), "on to a turning plate")


def leave(p, x, y, good, why, limit=260):
    """Stay on what is moving until a jump to (x, y) works."""
    p.attempt([lambda n=n, h=h: (p.rest(n), p.jump(x, y, hold=h)) for n in range(2, limit, 8) for h in (24, 12)], good, why)


def wheels(p):
    """Up two wheels to the next tier."""
    low = [t for t in things(p, "Flake") if not t.sub & 4 and t.sub & 64]
    board(p, low)
    p.wait(lambda: p.y < 2530, 500)
    high = [t for t in things(p, "Flake") if not t.sub & 4 and not t.sub & 64]
    board(p, high, 260)
    p.wait(lambda: p.y < 2400, 400)
    leave(p, 1490, 2256, lambda: p.y < 2262 and p.x > 1450, "on to tier seven")


def ring(p, x, y, good, why):
    """Jump into a bell and come down somewhere good."""
    p.attempt([lambda n=n, h=h, d=d: (p.rest(n), p.jump(x + d, y + 30, hold=h, until=lambda: p.vy < -6 and p.feet < y + 10 or p.b.u8(p.b.sym["xm_flags"] + 62 & 0xFFFF) != was))
               for n in (0, 6) for h in (24, 16, 10) for d in (0, -8, 8) for was in [p.b.u8(p.b.sym["xm_flags"] + 62 & 0xFFFF)]], good, why)


def bells(p):
    """Bells decide which parcels are really there."""
    colour = lambda: p.b.u8(p.b.sym["xm_flags"] + 62 & 0xFFFF)
    p.past("Nutcracker", 1960, R)
    p.run(2110)
    p.jump(2270, 2200)
    p.goto(2455)
    if colour():
        ring(p, 2410, 2188, lambda: not colour(), "to the first bell")
        p.wait(lambda: not p.air)
    climb(p, 2546, 2206)
    p.goto(2550, 6)
    climb(p, 2620, 2134)
    p.goto(2606, 6)
    climb(p, 2520, 2062)
    # straight up into the bell, then over to the parcel it brought out
    into_bell(p, 2522, 1, 2590, 1984, "by the second bell")
    p.goto(2580, 6)
    climb(p, 2490, 1912)
    into_bell(p, 2490, 0, 2558, 1834, "by the third bell")
    p.goto(2550, 6)
    climb(p, 2500, 1752)


def into_bell(p, start, want, to, top, why):
    colour = lambda: p.b.u8(p.b.sym["xm_flags"] + 62 & 0xFFFF)

    def plan(h, s, d):
        def go():
            p.goto(start + s, 4)
            p.jump(to + d, top, hold=h)
            balance(p, type("Spot", (), {"x": to}))
        return go

    p.attempt([plan(h, s, d) for h in (24, 18) for s in (0, -8, 6) for d in (0, -8, 8)],
              lambda: colour() == want and abs(p.feet - top) < 12, why, 200)


def climb(p, x, y):
    p.attempt([lambda n=n, h=h, d=d: (p.rest(n), p.jump(x + d, y, hold=h), p.goto(x + d, 8, 60)) for n in (0, 8, 20) for h in (24, 16) for d in (0, -6, 6)],
              lambda: abs(p.feet - y) < 12, f"up to {x},{y}", 160)


def crumbs(p):
    """Leftwards over the cookie and up the last reel."""
    p.past("Orbauble", 2330, L)
    p.run(2210)
    p.attempt([lambda n=n: (p.run(2210 - n), p.jump(2030, 1690)) for n in (0, 6, 12)], lambda: p.y < 1690 and p.x < 2060, "over the cookie")
    p.past("Gingerman", 1960, L)
    p.run(1866)
    p.attempt([lambda n=n: (p.run(1866 - n), p.jump(1720, 1750)) for n in (0, 6, 12)], lambda: p.y < 1760 and p.x < 1765, "over the gap")
    reel = p.near("Spool", 1640)
    p.goto(1700)
    p.jump(1640, reel.y - 25)
    p.wait(lambda: reel.y < 1310, 900, (R,))
    p.attempt([lambda n=n: (p.press(R, n=n), p.jump(1716, 1296)) for n in (0, 10, 20, 30)], lambda: p.y < 1290 and p.x > 1685, "on to tier nine")


def sprint(p):
    p.past("Gingerman", 2060, R)
    p.past("Gingerman", 2240, R)
    p.wait(lambda: p.vy < -9, 300, (R,))
    p.fly(2200, 850)


def crown(p):
    """The last little boughs, and the star."""
    p.goto(2030)
    climb(p, 1985, 733)
    for start, x, y in ((2002, 2098, 661), (2086, 1994, 588), (2004, 2092, 520), (2084, 2050, 440)):
        p.goto(start, 6)
        climb(p, x, y)
    p.goto(2048)
    p.jump(2048, 440, until=lambda: p.b.var("xv_finale") != 0)


SECTIONS = [
    ("presents", presents, (160, 5738)),
    ("shove", shove, (900, 5720)),
    ("train", train, (1600, 5738)),
    ("jack", jack, (3210, 5738)),
    ("lights", lights, (3190, 5160)),
    ("swings", swings, (1960, 5110)),
    ("twig", twig, (1370, 5150)),
    ("wreck", wreck, (960, 4710)),
    ("zipline", zipline, (1650, 4660)),
    ("drum", drum, (2740, 4660)),
    ("ribbon", ribbon, (3000, 4200)),
    ("candles", candles, (1880, 3630)),
    ("reel", reel, (1260, 3220)),
    ("seesaw", seesaw, (2130, 3140)),
    ("frost", frost, (2690, 2720)),
    ("wheels", wheels, (1380, 2740)),
    ("bells", bells, (1500, 2230)),
    ("crumbs", crumbs, (2470, 1730)),
    ("sprint", sprint, (1700, 1270)),
    ("crown", crown, (2230, 820)),
]
