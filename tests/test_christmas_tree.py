"""Christmas Tree Zone: the overlay, a complete run, mishaps, music and launcher.

The emulator allows one console per process, so everything that plays runs in
a process of its own.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import multiprocessing
import os
import random

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pytest

from christmas_tree import machine as md
from christmas_tree import rom

CRASHED, LAMP = 0xFC44, 0xFE30
needs_build = pytest.mark.skipif(
    not (rom.HERE / "engine/gen/symbols.json").exists(), reason="run python3 -m christmas_tree.build.make first"
)


def apart(job, *args):
    with ProcessPoolExecutor(1, multiprocessing.get_context("spawn")) as pool:
        return pool.submit(job, *args).result(timeout=120)


def mode(m):
    return m.u8(md.GAME_MODE) & 0x7F


# --- the overlay ------------------------------------------------------------------
def test_overlay_contains_nothing_of_the_cartridge():
    stock, size = rom.find_rom(), 48  # shorter ones are everyday 68000 idioms
    seen = {stock[i : i + size] for i in range(len(stock) - size)}
    for address, data in rom.read_overlay():
        if isinstance(data, tuple):  # a few bytes to take from the player's own copy
            assert data[0] == "copy" and data[2] <= 32
            continue
        for i in range(0, len(data) - size):
            window = data[i : i + size]
            if window in seen:
                assert len(set(window)) < 6, f"cartridge data at {address + i:#x}"


def test_patched_image_is_sound():
    image = rom.apply(rom.find_rom(), rom.read_overlay())
    assert image[0x100:0x104] == b"SEGA"
    assert int.from_bytes(image[0x1A4:0x1A8], "big") == len(image) - 1
    total = sum(int.from_bytes(image[i : i + 2], "big") for i in range(0x200, len(image), 2)) & 0xFFFF
    assert int.from_bytes(image[0x18E:0x190], "big") == total


# --- playing ----------------------------------------------------------------------
def complete_run():
    from play_christmas_tree import replay

    m = md.Machine(rom.build())
    out = dict(top=9999, rings=0, scenes=[], slow=0)
    for held in replay():
        before = m.u16(0xFE04)
        m.step(held)
        scene = mode(m)
        if not out["scenes"] or out["scenes"][-1] != scene:
            out["scenes"].append(scene)
        if m.u8(md.GAME_MODE) == 0x0C:
            out["slow"] += m.u16(0xFE04) == before
            out["top"] = min(out["top"], m.sonic[1])
            out["rings"] = max(out["rings"], m.u16(md.RINGS))
        assert not m.u8(CRASHED)
    return out


def test_complete_run_on_the_controller():
    out = apart(complete_run)
    assert out["scenes"][-4:] == [0x04, 0x0C, 0x18, 0x04]  # title, act, ending, title
    assert out["top"] < 340  # he stood at the star
    assert out["rings"] > 200
    assert out["slow"] <= 2


def mishaps():
    """Lose a life after a lamppost; lose the last one; start afresh."""
    from play_christmas_tree import begin_at

    m = md.Machine(rom.build())

    def until(wanted, limit=1500, keys=()):
        for _ in range(limit):
            m.step(keys)
            if m.u8(md.GAME_MODE) == wanted:
                return
        raise AssertionError(f"never reached mode {wanted:#x}")

    def die():
        m.poke8(md.PLAYER + 0x24, 6)
        m.poke16(md.PLAYER + 0x12, 0xF900)

    out = []
    until(0x04)
    m.step((), 60)
    until(0x8C, 60, ("START",))
    begin_at(m, 3)
    until(0x0C)
    m.step((), 60)
    out.append((m.sonic[:2], m.u8(md.LIVES), m.u8(LAMP)))
    die()
    until(0x8C)
    until(0x0C)
    m.step((), 60)
    out.append((m.sonic[:2], m.u8(md.LIVES), m.u8(LAMP)))
    m.poke8(md.LIVES, 1)
    die()
    until(0x04)
    m.step((), 60)
    until(0x8C, 60, ("START",))
    until(0x0C)
    m.step((), 60)
    out.append((m.sonic[:2], m.u8(md.LIVES), m.u8(LAMP)))
    return out


def test_lamppost_game_over_and_new_game():
    first, again, fresh = apart(mishaps)
    assert first[1:] == (3, 3) and again[1:] == (2, 3)
    assert abs(first[0][0] - 1240) < 4 and abs(again[0][0] - 1240) < 4
    assert fresh[1:] == (3, 0) and fresh[0][0] == 160


def star_boxes():
    """A star box opens once its lamppost has been passed and then sends Sonic
    up to the last one he touched."""
    from christmas_tree.build import bench, level
    from christmas_tree.build.objects import IDS

    lamps = json.loads((rom.OVERLAY.parent / "lamps.json").read_text())["lamps"]
    b, out = bench.Bench(), []
    for x, y, kind, sub, *_ in level.build().objects:
        if kind != IDS["Spring"] or not sub & 0x40:
            continue
        opens = (sub >> 1 & 7) + (8 if sub & 0x80 else 0)
        for passed in (opens - 1, opens, len(lamps)):
            goal = lamps[passed - 1]
            b.load(b.home)
            b.poke8(LAMP, passed)
            b.poke16(LAMP + 2, goal[0])
            b.poke16(LAMP + 4, goal[1])
            b.warp(x, y - 40, 2)
            b.step((), 90)
            for _ in range(400):
                if not b.sonic[4] & 2:  # he has landed
                    break
                b.step()
            out.append((passed >= opens, (x, y), goal, b.sonic[:2]))
    return out


@needs_build
def test_star_boxes_lead_back_to_the_last_lamppost():
    out = apart(star_boxes)
    assert len(out) == 8 * 3
    for opened, box, goal, (x, y) in out:
        wanted = goal if opened else (box[0], box[1] - 34)  # a shut one is a step to stand on
        assert abs(x - wanted[0]) < 24 and abs(y - wanted[1]) < 24, (opened, box, goal, x, y)


def edges():
    from christmas_tree.build import bench

    b, out = bench.Bench(), []
    for x, way in ((200, "LEFT"), (3960, "RIGHT")):
        b.load(b.home)
        b.warp(x, 5700, 8)
        frame = b.u16(0xFE04)
        b.step((way,), 100)
        b.step((way, "B"), 40)
        b.step((way,), 60)
        out.append((b.sonic[:2], (b.u16(0xFE04) - frame) & 0xFFFF))
    return out


@needs_build
def test_sonic_stops_at_the_edges_of_the_world():
    (left, frames_left), (right, frames_right) = apart(edges)
    assert 16 <= left[0] < 40 and 4000 < right[0] <= 4064
    assert left[1] < 5800 and right[1] < 5800
    assert frames_left >= 199 and frames_right >= 199  # and nothing slows down there


def out_of_the_corner():
    """Behind the last present on the far right: jump on the box, then hold left."""
    from christmas_tree.build import bench

    b, out = bench.Bench(), []
    for x in range(3945, 4060, 15):
        b.load(b.home)
        b.warp(x, 5730, 20)
        thrown = False
        for n in range(300):
            thrown = thrown or b.sonic[3] < -0x800
            b.step(("LEFT",) if thrown else ("RIGHT", "B") if n % 40 < 20 else ("RIGHT",))
            if b.sonic[0] < 3850:
                break
        out.append((x, b.sonic[0]))
    return out


@needs_build
def test_way_out_of_the_far_right_corner():
    assert all(x < 3850 for _, x in apart(out_of_the_corner))


def loops(way):
    """Into the wreath from a standing start, holding on or letting go somewhere."""
    from christmas_tree.build import bench

    b, out, toward = bench.Bench(), [], "RIGHT" if way > 0 else "LEFT"
    for start in (170, 230, 330) if way > 0 else (165, 180):
        for let_go in (999, -140, -40, 0, 20, 50, 80):
            b.load(b.home)
            b.warp(3088 - way * start, 5730, 20)
            top, gone = 9999, False
            for _ in range(500):
                x, y, *_ = b.sonic
                top, gone = min(top, y), gone or (x - 3088) * way >= let_go
                if (x - 3088) * way > 150:
                    break
                b.step(() if gone else (toward,))
            out.append((start, let_go, (x - 3088) * way, top))
    return out


@needs_build
@pytest.mark.parametrize("way", (1, -1))
def test_whoever_runs_into_the_loop_gets_round(way):
    for start, let_go, end, top in apart(loops, way):
        assert end > 150 and top < 5600, (start, let_go, end, top)


def landings():
    """Come down on every bauble at different speeds without pressing anything."""
    from christmas_tree.build import bench, level, pilot
    from christmas_tree.build.objects import IDS

    b, out = bench.Bench(), []
    for x, y, kind, *_ in level.build().objects:
        if kind != IDS["Bauble"]:
            continue
        for speed in (-3, -1.2, 0, 1.2, 3):
            for aside in (-8, 8):
                b.load(b.home)
                b.warp(x, y - 150, 9)
                ball = pilot.Pilot(b).near("Bauble", x, y, 200)
                b.poke16(md.PLAYER + 8, int(ball.x + aside - speed * 5))
                b.poke16(md.PLAYER + 12, ball.y - 58)
                b.poke16(md.PLAYER + 16, int(speed * 256) & 0xFFFF)
                b.poke16(md.PLAYER + 18, 0x200)
                stood = 0
                for _ in range(100):
                    b.step()
                    stood += ball.carries
                    if stood and not ball.carries:
                        break
                if stood:
                    out.append(stood >= 60)
    return out


@needs_build
def test_baubles_are_easy_to_stand_on():
    stayed = apart(landings)
    assert len(stayed) > 40 and sum(stayed) > 0.9 * len(stayed)


@needs_build
def test_everything_that_hangs_hangs_from_a_branch():
    from christmas_tree.build import level
    from christmas_tree.build.objects import IDS
    from christmas_tree.build.paint import BARK

    w = level.build()  # stops by itself if a thread finds no branch
    ties = {(x, y): tie for x, y, tie in w.ties}
    count = 0
    for x, y, kind, sub, *_ in w.objects:
        if kind == IDS["Bauble"] and sub & 0x70 == level.SWING:
            assert 1 in w.leaf[y - 12 : y + 4, x - 3 : x + 4], (x, y)  # its chain begins among the needles
            continue
        above = {IDS["GlassBauble"]: 34, IDS["Bell"]: 20}.get(kind)
        if kind in (IDS["Bauble"], IDS["Bumper"]):
            above = y - ties[x, y]
        if above is None or sub & 0x70 == level.SIDEWAYS and kind == IDS["Bauble"]:
            continue
        at = y - above - 1
        while w.leaf[at, x] != 1:  # up along the thread
            assert w.fg[at, x] in BARK or w.leaf[at, x] == 2, (x, y, at)
            at -= 1
        count += 1
    assert count >= 20


def random_play(seed, frames):
    """Any buttons at all, from every lamppost."""
    from christmas_tree.build import bench

    rnd, b = random.Random(seed), bench.Bench()
    lamps = [[160, 5738]] + json.loads((rom.OVERLAY.parent / "lamps.json").read_text())["lamps"]
    count = 0
    while count < frames:
        number = rnd.randrange(len(lamps))
        x, y = lamps[number]
        b.load(b.home)
        b.poke8(LAMP, number)
        b.poke16(LAMP + 2, x)
        b.poke16(LAMP + 4, y)
        b.poke16(md.RINGS, rnd.choice((0, 30)))
        b.warp(x, y - 8, 8)
        way = "RIGHT"
        for _ in range(60):
            way = rnd.choice((way, way, way, "LEFT", "RIGHT"))
            held = rnd.choice(((way,), (way,), (way, "B"), (way, "B"), ("B",), ("DOWN",), ()))
            for _ in range(rnd.randint(4, 50)):
                b.step(held)
                count += 1
            x, y, _, _, _, routine = b.sonic
            assert not b.u8(CRASHED), (seed, count)
            if routine >= 6 or mode(b) != 0x0C:
                break  # lost a life, or reached the star
            assert 0 <= x < 4096 and -200 < y < 6144, (seed, count, x, y)
    return count


@needs_build
@pytest.mark.parametrize("seed", (1, 2))
def test_random_play(seed):
    assert apart(random_play, seed, 20000) >= 20000


# --- the music --------------------------------------------------------------------
def test_songs_keep_together():
    from christmas_tree.build import music, smps, toolchain

    try:
        toolchain.stock_symbols()
    except (OSError, SystemExit):
        pytest.skip("the disassembly used for building is not here")
    kept = []

    class Song(smps.Song):
        def compile(self):
            kept.append(self)
            return super().compile()

    real, smps.Song = smps.Song, Song
    try:
        for make in music.SONGS.values():
            data, voices = make()
            assert len(data) < 0x8000 and voices
    finally:
        smps.Song = real
    for song in kept:
        parts = [song.dac] + [p for p, *_ in song.fm + song.psg]
        lengths = {p.ticks for p in parts if p.start is not None}
        assert len(lengths) <= 1, "parts of a loop must be equally long"
        assert len(parts) == 9


# --- the launcher -----------------------------------------------------------------
def launch():
    import pygame as pg
    import play_christmas_tree as game

    keys = {70: pg.K_SPACE, 520: pg.K_p, 560: pg.K_p, 580: pg.K_m, 590: pg.K_f, 600: pg.K_f, 620: pg.K_r}
    seen, step = [], md.Machine.step

    def watch(m, buttons=(), frames=1):
        step(m, buttons, frames)
        n = len(seen)
        seen.append((m.u8(md.GAME_MODE), m.u16(game.PAUSED), m.sonic[0], m.u8(LAMP)))
        if n in keys:
            pg.event.post(pg.event.Event(pg.KEYDOWN, key=keys[n]))
        if n == 1100:
            pg.event.post(pg.event.Event(pg.KEYDOWN, key=pg.K_ESCAPE))

    md.Machine.step = watch
    game.RATE = 1e6  # no waiting
    pg.display.init()
    game.run(argparse.Namespace(scale=2, mute=True, demo=False, lamp=5), frames=1300)
    pg.quit()
    return seen


def test_launcher_keys_and_lamp():
    seen = apart(launch)
    assert 1100 < len(seen) < 1110  # Esc ends it
    assert seen[69][0] == 0x04 and seen[500][0] == 0x0C
    assert abs(seen[500][2] - 1790) < 4 and seen[500][3] == 5
    assert seen[540][1] and not seen[575][1]  # P pauses and goes on
    assert any(s[0] == 0x8C for s in seen[620:640])  # R goes back to the lamppost
    assert seen[-1][0] == 0x0C and abs(seen[-1][2] - 1790) < 4
