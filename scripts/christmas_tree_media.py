"""Pictures and video of Christmas Tree Zone, all taken from the running game.

    python3 scripts/christmas_tree_media.py          the contact sheet and the map
    python3 scripts/christmas_tree_media.py --video  and the complete run with sound
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
from PIL import Image

from christmas_tree import machine as md
from christmas_tree import rom

MEDIA = Path(__file__).resolve().parents[1] / "media"
NAME = "christmas_tree_zone"
SCREEN_W, SCREEN_H = 320, 224
# One picture per entry of the contact sheet: so many frames into a scene, or the
# moment the run first comes close to a place.
SHOTS = [
    ("title", 110), (465, 5628), (905, 5726), (2444, 5701),
    (3163, 5625), (2259, 5030), (1420, 4662), (2266, 4608),
    (1936, 4055), (1590, 3628), (1646, 3113), (1997, 3185),
    (2223, 2748), (2547, 1947), (2046, 332), ("ending", 1500),
]
COLUMNS = 4


# --- the complete run -------------------------------------------------------------
def run(video):
    """Replay the recorded buttons -> pictures for the sheet; encode the video."""
    from play_christmas_tree import replay

    m = md.Machine(rom.build())
    shots, sound, since, scene, encoder = {}, [], 0, None, None
    with tempfile.TemporaryDirectory() as folder:
        silent, wav = Path(folder) / "picture.mp4", Path(folder) / "sound.wav"
        for held in replay():
            m.step(held)
            now = {0x04: "title", 0x0C: "act", 0x18: "ending"}.get(m.u8(md.GAME_MODE) & 0x7F)
            since = since + 1 if now == scene else 0
            scene = now
            if scene is None:
                continue  # the logo before the title
            for k, (a, b) in enumerate(SHOTS):
                if isinstance(a, str):
                    here = a == scene and since == b
                else:
                    here = scene == "act" and np.hypot(m.sonic[0] - a, m.sonic[1] - b) < 14
                if here and k not in shots:
                    shots[k] = np.array(m.screen)
            if video:
                encoder = encoder or encode(silent)
                encoder.stdin.write(m.screen.tobytes())
                sound.append(np.array(m.audio))
        if video:
            encoder.stdin.close()
            assert encoder.wait() == 0
            join(silent, wav, np.concatenate(sound), len(sound), m.audio_rate)
    missing = [SHOTS[k] for k in range(len(SHOTS)) if k not in shots]
    assert not missing, f"the run never came to {missing}"
    w, h = SCREEN_W + 4, SCREEN_H + 4
    sheet = Image.new("RGB", (COLUMNS * w + 4, len(SHOTS) // COLUMNS * h + 4), "#12112d")
    for k, shot in shots.items():
        sheet.paste(Image.fromarray(shot), (4 + k % COLUMNS * w, 4 + k // COLUMNS * h))
    sheet.save(MEDIA / f"{NAME}.png", optimize=True)
    return f"{NAME}.png"


def encode(path):
    command = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24"]
    command += ["-s", f"{SCREEN_W}x{SCREEN_H}", "-r", "60", "-i", "-", "-vf", "scale=640:448:flags=neighbor"]
    command += ["-c:v", "libx264", "-threads", "8", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p", str(path)]
    return subprocess.Popen(command, stdin=subprocess.PIPE)


def join(silent, wav, sound, frames, rate):
    """Picture and sound together, at the speed the console really runs."""
    with wave.open(str(wav), "wb") as f:
        f.setparams((2, 2, int(rate), 0, "NONE", ""))
        f.writeframes(sound.astype("<i2").tobytes())
    stretch = 60 * len(sound) / rate / frames
    command = ["ffmpeg", "-loglevel", "error", "-y", "-itsscale", f"{stretch:.8f}", "-i", str(silent), "-i", str(wav)]
    command += ["-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(MEDIA / f"{NAME}.mp4")]
    subprocess.run(command, check=True)


# --- the map ------------------------------------------------------------------------
LEFT, RIGHT, BOTTOM = 8, 4064, 5904  # what the camera can see of the world
OVERLAP_X, OVERLAP_Y = 80, 64
OPEN = 1, 1, 1  # stands for the sky: a colour the console does not have


def tree_map():
    """The whole world, screen by screen, in front of one tall evening sky."""
    from christmas_tree.build import art_sky, bench, overlay

    # a copy of the game without its background and falling snow, in which Sonic
    # leaves the rings alone and is always too far away to wake anybody up
    symbols = overlay.own_symbols()
    changes = [(symbols["XM_BgMap"], bytes(art_sky.BG_H // 8 * 128))]
    changes += [(symbols[name], b"\x4E\x75") for name in ("XM_DrawSnow", "XM_CollectRings")]  # rts
    changes += [(symbols["XM_Where"], b"\x30\x3C\x70\x00\x32\x00\x74\x00\x4E\x75")]  # d0, d1 = $7000, d2 = 0
    with tempfile.TemporaryDirectory() as folder:
        b = bench.Bench(Path(folder) / "plain.md", extra=changes)

        def shot(left, top):
            """-> the screen there, with OPEN where one sees the sky."""
            b.load(b.home)
            b.look(left, top)
            b.poke8(0xD040, 0)  # no score display
            b.poke16(md.PLAYER + 8, left + 1000)
            b.step(frames=24)  # until all the art has arrived ...
            while b.u8(0xFEC3):  # ... and the rings face the front
                b.step()
            picture = np.array(b.screen)
            picture[(picture == colour(b.u16(0xFB60))).all(2)] = OPEN
            return picture

        rows = None
        for top in places(0, BOTTOM, SCREEN_H, OVERLAP_Y):
            row = None
            for left in places(LEFT, RIGHT, SCREEN_W, OVERLAP_X):
                row = attach(row, shot(left, top), left - LEFT)
            rows = attach(rows, row.transpose(1, 0, 2), top)
    out = rows.transpose(1, 0, 2)
    out[:420, 3500:] = OPEN  # the little scene for the title and the ending
    behind = (out == OPEN).all(2)
    out[behind] = sky(*behind.shape)[behind]
    Image.fromarray(out).quantize(256, dither=Image.Dither.NONE).save(MEDIA / f"{NAME}_map.png", optimize=True)
    return f"{NAME}_map.png"


def places(start, end, size, overlap):
    return [*range(start, end - size, size - overlap), end - size]


def attach(done, new, at):
    """Join *new* to the right of *done* along the seam where the two differ
    least, so that whoever is on the move is not cut in half."""
    if done is None:
        return new
    over = done.shape[1] - at
    cost = np.abs(done[:, at:].astype(int) - new[:, :over]).sum(2)
    for y in range(1, len(cost)):
        before = np.pad(cost[y - 1], 1, constant_values=1 << 30)
        cost[y] += np.minimum(np.minimum(before[:-2], before[2:]) + 1, before[1:-1])
    seam = np.zeros(len(cost), int)
    seam[-1] = cost[-1].argmin()
    for y in range(len(cost) - 2, -1, -1):
        x0 = max(seam[y + 1] - 1, 0)
        seam[y] = x0 + cost[y, x0 : seam[y + 1] + 2].argmin()
    keep = np.arange(over) < seam[:, None]
    middle = np.where(keep[..., None], done[:, at:], new[:, :over])
    return np.concatenate((done[:, :at], middle, new[:, over:]), 1)


def colour(word):
    """A console colour as the emulator shows it."""
    red, green, blue = (word >> shift & 7 for shift in (1, 5, 9))
    return np.array([STEPS[red], STEPS[green], STEPS[blue]])


STEPS = (0, 32, 64, 96, 136, 168, 200, 232)


def sky(h, w):
    """The game's own background life-size behind the ground, a night above it."""
    from christmas_tree.build import art_sky, paint

    rng = np.random.default_rng(12)
    y, x = np.mgrid[:h, :w]
    grain = np.tile(paint.BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
    # dusk above the mountains, midnight at the star
    stops = [0, 1800, 3600, 4900, 5330, h]
    tones = np.array([(0, 0, 1.0), (0, 0, 1.6), (0, 0.15, 2.4), (1.2, 0, 2.6), (2, 0, 3), (2, 0, 3)])
    fine = np.stack([np.interp(np.arange(h), stops, tones[:, k]) for k in range(3)], 1)[:, None]
    out = np.array(STEPS)[(fine + grain[..., None]).astype(int)]
    # northern lights
    column = np.arange(w // 8 + 1)
    for base, height, phase, tone in ((1850, 62, 0.0, (1, 3, 5)), (1250, 74, 1.9, (1, 5, 4))):
        foot = base + 230 * np.sin(column / 61 + phase) + 90 * np.sin(column / 23 + phase * 2)
        reach = height + (column * 5 % 7) * 3
        up = (foot[x // 8] - y) / 8
        level = np.where(up < 1, 0.8, 0.5 * np.clip(1 - up / reach[x // 8], 0, 1) ** 1.6)
        out[(up > 0) & (grain < level)] = np.array(STEPS)[list(tone)]
    # stars, a moon
    for _ in range(3400):
        sy, sx = int(rng.integers(8, 5200) * rng.random() ** 0.3), int(rng.integers(8, w - 8))
        out[sy, sx] = 232
        if rng.random() < 0.2:
            out[sy - 2 : sy + 3, sx] = out[sy, sx - 2 : sx + 3] = 232
    mx, my, mr = 560, 900, 150
    away = np.hypot(x - mx, y - my)
    shade = np.hypot(x - mx + 56, y - my + 47) / mr
    out[away < mr] = (232, 236, 232)
    for cx, cy, r in ((-47, 19, 33), (42, -56, 24), (56, 56, 38), (-28, 89, 19), (-84, -42, 19), (10, 8, 14)):
        crater = (np.hypot(x - mx - cx, (y - my - cy) * 1.1) < r) & (away < mr)
        out[crater] = (232, 204, 168)
    out[(away < mr) & (shade - 0.75 > grain)] = (232, 204, 168)
    # the background as the player sees it from the ground
    art, _ = art_sky.paint_background()
    first, meet = 536, 5760 - 877  # those rows meet when Sonic stands on the ground
    line = np.array([colour(c) for c in art_sky.sky_palette(0)])
    part = line[np.tile(art[first : h - meet] & 15, (1, w // 512 + 1))[:, :w]]
    top = first + meet
    fade = np.clip((np.arange(len(part)) - 8) / 56, 0, 1)[:, None]
    solid = (fade > grain[: len(part)]) | (fade == 1)
    out[top:][solid] = part[solid]
    return out.astype(np.uint8)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--video", action="store_true")
    args = parser.parse_args()
    MEDIA.mkdir(exist_ok=True)
    # the emulator allows one console per process
    with ProcessPoolExecutor(2, multiprocessing.get_context("spawn")) as pool:
        for job in (pool.submit(run, args.video), pool.submit(tree_map)):
            print(MEDIA / job.result())


if __name__ == "__main__":
    main()
