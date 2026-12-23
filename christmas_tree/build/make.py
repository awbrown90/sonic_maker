"""Build the overlay: python3 -m christmas_tree.build.make"""

import json
import time

import numpy as np
from PIL import Image

from .. import HERE
from . import art_card, art_sky, art_toys, level, objects, overlay, world_format
from .paint import SONIC, TOYS, TREE, rgb
from .world import H

FG_SLOTS = [*range(1, 0x2C0)]
BG_SLOTS = [*range(0x2C0, 0x388)]


def light_steps():
    """Sixteen steps of the fairy lights: six colours each (tree 13-15, sky 13-15)."""
    dim, lit = (0x004, 0x044, 0x420), (0x44E, 0x4EE, 0xEA4)
    mid = (0x00C, 0x0AC, 0xC62)
    twinkle = (0x6EE, 0x4AE, 0xCEA)
    out = []
    for step in range(16):
        row = []
        for k in range(3):
            phase = (step + k * 5) % 16
            row.append(lit[k] if phase < 6 else mid[k] if phase < 9 or phase > 13 else dim[k])
        for k in range(3):
            phase = (step + k * 6) % 16
            row.append(twinkle[k] if phase < 11 else art_sky.mix(twinkle[k], 0x622, 0.45))
        out.append(row)
    return out


def palettes():
    """Four palette lines per 32-pixel band, top of the world first."""
    out = []
    for band in range(H // 32):
        t = 1 - band * 32 / (H - 224)
        night = np.clip((t - 0.25) / 0.5, 0, 1) * 0.16
        toys = [art_sky.mix(c, 0x822, night) if i in (2, 7, 11) else c for i, c in enumerate(TOYS)]
        tree = [art_sky.mix(c, 0x820, night) if 2 <= i <= 12 and i != 9 else c for i, c in enumerate(TREE)]
        out.append([SONIC, toys, tree, art_sky.sky_palette(float(np.clip(t, 0, 1)))])
    return out


def describe(w):
    bg, rows = art_sky.paint_background()
    return dict(
        fg=w.fg, bg=bg, priority=w.prio, solid=w.solid, solid_b=w.solid_b,
        angles=w.angles, palettes=palettes(), lights=light_steps(), objects=w.objects, rings=w.rings,
        start=level.START, layers=art_sky.LAYERS, bg_layers=list(rows), fg_slots=FG_SLOTS, bg_slots=BG_SLOTS,
        extra=w.tables(), constants=dict(XM_STAR_X=level.STAR[0], XM_STAR_Y=level.STAR[1], XM_CHARGE_MAX=level.CHARGE, XM_TRACK=w.track_length,
                       XM_CARD_X=art_card.X, XM_CARD_Y=art_card.Y, XM_CARD_SONIC_X=art_card.X + art_card.SONIC[0], XM_CARD_SONIC_Y=art_card.Y + art_card.SONIC[1],
                       XM_CARD_SIGN_X=art_card.SIGN[0], XM_CARD_SIGN_Y=art_card.SIGN[1]),
    )


def launcher_files(w, own):
    """What play_christmas_tree.py needs besides the overlay."""
    lamps = sorted((sub, x, y) for x, y, kind, sub, *_ in w.objects if kind == objects.LAMP)
    places = dict(bottom=own["XM_LIMIT_BOTTOM"] & 0xFFFF, lamps=[[x, y] for _, x, y in lamps])
    (HERE / "data" / "lamps.json").write_text(json.dumps(places) + "\n")
    star = np.zeros((32, 32), np.uint8)
    art = art_toys.star(30)
    star[1 : 1 + art.shape[0], 1 : 1 + art.shape[1]] = art
    icon = np.dstack([np.array(rgb(star)), np.where(star, 255, 0).astype(np.uint8)])
    Image.fromarray(icon).resize((64, 64), Image.NEAREST).save(HERE / "data" / "icon.png", optimize=True)


def main():
    t = time.time()
    overlay.GEN.mkdir(exist_ok=True)
    w = level.build()
    sprites = objects.compile_art(w)
    report = world_format.write(describe(w))
    report["sprites"] = sprites
    for key, value in report.items():
        print(f"{key}: {value}")
    own = overlay.build()
    launcher_files(w, own)
    size = (overlay.romfile.OVERLAY.stat().st_size + 1023) // 1024
    print(f"code {own['XM_CodeEnd'] - 0x80000} bytes, ROM ends at {own['XM_End']:#x}, overlay {size} KB, {time.time() - t:.1f} s")


if __name__ == "__main__":
    main()
