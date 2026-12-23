"""Pilot: finishes the act through the controller.

It only presses buttons.  It decides when by looking at Sonic and the objects
around him in the console's memory, the way a player looks at the screen.  The
tests use it to prove the act can be completed; its button log is the demo.
"""

import math

from .objects import IDS, LAMP, MONITOR

R, L, U, D, A = "RIGHT", "LEFT", "UP", "DOWN", "B"
GRAVITY, AIR = 0x38 / 256, 0x18 / 256
NAMES = dict(IDS, TV=MONITOR, Lamp=LAMP)


class Stuck(Exception):
    pass


class Thing:
    def __init__(self, pilot, slot):
        self.p, self.slot = pilot, slot
        self.id = pilot.b.u8(slot)

    x = property(lambda s: s.p.b.u16(s.slot + 8))
    y = property(lambda s: s.p.b.s16(s.slot + 12))
    sub = property(lambda s: s.p.b.u8(s.slot + 0x28))
    carries = property(lambda s: bool(s.p.b.u8(s.slot + 0x25)))
    here = property(lambda s: s.p.b.u8(s.slot) == s.id)

    def word(self, at):
        return self.p.b.u16(self.slot + at)


class Pilot:
    def __init__(self, bench, every=0):
        self.b = bench
        self.log = []
        self.every, self.film = every, []
        self.trace = []
        self.deadline = None  # frame at which the current idea is given up

    # --- eyes -----------------------------------------------------------------
    x = property(lambda s: s.b.u16(0xD008) + s.b.u8(0xD00A) / 256)
    y = property(lambda s: s.b.s16(0xD00C) + s.b.u8(0xD00E) / 256)
    vx = property(lambda s: s.b.s16(0xD010) / 256)
    vy = property(lambda s: s.b.s16(0xD012) / 256)
    speed = property(lambda s: s.b.s16(0xD014) / 256)
    status = property(lambda s: s.b.u8(0xD022))
    air = property(lambda s: bool(s.status & 2))
    feet = property(lambda s: s.y + s.b.u8(0xD016))
    rings = property(lambda s: s.b.u16(0xFE20))
    held = property(lambda s: bool(s.b.u8(0xF7C8)))
    hurt = property(lambda s: s.b.u8(0xD024) == 4)
    dead = property(lambda s: s.b.u8(0xD024) >= 6)

    def near(self, name, x, y=None, reach=400):
        """The loaded object of that kind whose place is closest to (x, y)."""
        best = None
        for slot in range(0xD800, 0xF000, 0x40):
            if self.b.u8(slot) == NAMES[name]:
                t = Thing(self, slot)
                d = abs(t.x - x) + (abs(t.y - y) if y is not None else 0)
                if d <= reach and (best is None or d < best[0]):
                    best = d, t
        if best is None:
            raise Stuck(f"no {name} near {x},{y}")
        return best[1]

    # --- hands ----------------------------------------------------------------
    def press(self, *keys, n=1):
        for _ in range(n):
            if self.deadline is not None and len(self.log) >= self.deadline:
                raise Stuck("out of time")
            before = self.b.u16(0xFE04)
            self.b.step(keys)
            if self.b.u16(0xFE04) == before:
                self.b.lag += 1
            self.log.append(keys)
            if self.every and len(self.log) % self.every == 0:
                self.film.append(self.b.picture())
            if self.dead:
                raise Stuck(f"died at {self.x:.0f},{self.y:.0f}")

    def wait(self, test, limit=600, keys=()):
        for _ in range(limit):
            if test():
                return
            self.press(*keys)
        raise Stuck(f"waited too long at {self.x:.0f},{self.y:.0f}")

    def rest(self, n):
        self.press(n=n)

    def run(self, x, limit=900):
        """Run flat out until passing x, opening any TV in the way."""
        way = R if x > self.x else L
        sign = 1 if way == R else -1
        for n in range(limit):
            if (self.x - x) * sign >= 0:
                return
            if n % 24 == 0:
                if n and abs(self.x - was) < 3:  # a TV that fell out of its glass bauble?  open it
                    self.jump(self.near("TV", self.x + 28 * sign, self.y, 48).x)
                was = self.x
            self.press(way)
        raise Stuck(f"could not run to {x}, at {self.x:.0f},{self.y:.0f}")

    def goto(self, x, close=4, limit=900):
        """Go to x and stand still there."""
        for _ in range(limit):
            gap, v = x - self.x, self.speed
            if abs(gap) <= close and abs(v) < 0.3:
                return
            stop = v * abs(v) / (2 * 0.5) * 1.15 + v * 2
            if abs(gap) <= close:
                keys = (L,) if v > 0.5 else (R,) if v < -0.5 else ()
            elif gap > 0:
                keys = (L,) if stop > gap else (R,) if v < max(0.6, gap / 14) else ()
            else:
                keys = (R,) if stop < gap else (L,) if v > min(-0.6, gap / 14) else ()
            self.press(*keys)
        raise Stuck(f"could not reach {x}, at {self.x:.0f},{self.y:.0f}")

    def steer(self, tx, ty):
        """Which way to press in the air to come down on (tx, ty)."""
        drop = ty - self.feet
        vy = self.vy
        root = vy * vy + 2 * GRAVITY * drop
        t = (-vy + math.sqrt(root)) / GRAVITY if root > 0 else max(-vy / GRAVITY, 1)
        want = (tx - self.x) / max(t, 1)
        if self.vx < want - 0.15:
            return (R,)
        if self.vx > want + 0.15:
            return (L,)
        return ()

    def jump(self, x, y=None, hold=24, limit=300, thing=None, dx=0, until=None, clear=None):
        """Jump and come down at x (or on a moving *thing*, dx from its middle).

        *clear*: get past that x as quickly as possible, then aim.
        """
        way = 0 if clear is None else 1 if clear > self.x else -1
        def aim():
            if thing is not None:
                return thing.x + dx, thing.y - 24
            return x, (y if y is not None else self.feet)

        ty = y if y is not None else self.feet
        for n in range(limit):
            tx, yy = aim() if thing is not None else (x, ty)
            keys = self.steer(tx, yy)
            if way and (clear - self.x) * way > 0:
                keys = (R,) if way > 0 else (L,)
            if n < hold:
                keys = keys + (A,)
            self.press(*keys)
            if until and until():
                return
            if n > 3 and not self.air:
                return
            if self.vy > 0 and self.feet > max(yy, ty) + 160:
                break  # missed: no point in watching the fall
        raise Stuck(f"never landed, at {self.x:.0f},{self.y:.0f}")

    def fly(self, x, y=None, limit=600, until=None, thing=None, dx=0):
        """Already in the air: steer to x until something catches him."""
        for n in range(limit):
            tx, ty = (thing.x + dx, thing.y - 24) if thing is not None else (x, y if y is not None else self.feet + 40)
            self.press(*self.steer(tx, ty))
            if (until and until()) or (n > 1 and not self.air):
                return
        raise Stuck(f"still flying at {self.x:.0f},{self.y:.0f}")

    # --- judgement ------------------------------------------------------------
    def attempt(self, tries, good, why, budget=420):
        """Think ahead: play each idea from here, keep the first that works.

        An idea that takes more than *budget* frames is dropped.
        """
        start, mark, shots, lag = self.b.save(), len(self.log), len(self.film), self.b.lag
        outer = self.deadline
        for idea in tries:
            self.deadline = min(mark + budget, outer or mark + budget)
            try:
                idea()
                if good():
                    self.deadline = outer
                    return
            except Stuck:
                pass
            self.b.load(start)
            del self.log[mark:], self.film[shots:]
            self.b.lag = lag
        self.deadline = outer
        raise Stuck(f"no way {why} from {self.x:.0f},{self.y:.0f}")

    def past(self, name, x, way, y=None, beyond=60, reach=500):
        """Get past an enemy without being hurt, over it or through it."""
        sign = 1 if way == R else -1
        if (x - self.x) * sign > 240:
            self.run(x - 240 * sign)
        foe, rings = self.near(name, x, y, reach), self.rings

        def idea(gap, hold, land):
            def go():
                self.wait(lambda: not foe.here or (foe.x - self.x) * sign < gap, 400, (way,))
                if foe.here:
                    self.jump(foe.x + (0 if land else 90 * sign), self.feet - (20 if land else 0), hold=hold)
                self.wait(lambda: not foe.here or (self.x - foe.x) * sign > beyond, 200, (way,))
                self.wait(lambda: not self.air, 200, (way,))
            return go

        ideas = [idea(g, h, land) for land in (True, False) for g in (70, 55, 90, 40, 110, 130) for h in (24, 12, 5)]
        self.attempt(ideas, lambda: self.rings >= rings and not self.hurt and not self.b.u16(0xD030), f"past {name}")

    def say(self, text):
        self.trace.append((len(self.log), text, round(self.x), round(self.y), self.rings))
