"""Convert the finished world (images, solidity, lists) to the engine's formats."""

import struct
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.ndimage import gaussian_filter

from . import tiles
from .overlay import GEN

CELL = 128  # object/ring lookup cells
FG_WINDOW, BG_WINDOW = (44, 31), (64, 31)


def collision(solid_a, solid_b, angles=None):
    """Pixel solidity (0 open, 1 stand on top, 2 solid) -> map words and shapes.

    Returns the block map, the height and width tables and one surface angle
    per block (0 flat, positive descending to the right, 256 to the circle).
    """
    h, w = solid_a.shape
    rows, cols = h // 16, w // 16
    solid = (solid_a > 0) | (solid_b > 0)

    def split(a):
        return a.reshape(rows, 16, cols, 16).transpose(0, 2, 1, 3).reshape(-1, 16, 16)

    m = split(solid)
    ids = np.flatnonzero(m.any((1, 2)))
    m = m[ids]
    n = len(ids)
    hard = (split(solid_a)[ids] == 2).any((1, 2)) | (split(solid_b)[ids] == 2).any((1, 2))

    def profile(v):
        """Signed run lengths along the last axis, measured from its far end."""
        far = np.where(v.all(-1), 16, np.argmin(v[..., ::-1], -1))
        near = np.where(v.all(-1), 16, np.argmin(v, -1))
        floating = np.where(v.any(-1), 16 - np.argmax(v, -1), 0)
        return np.where(v[..., -1], far, np.where(v[..., 0], -near, floating))

    heights = profile(m.transpose(0, 2, 1))
    widths = np.where(hard[:, None], profile(m), 0)

    soft = gaussian_filter(solid.astype(np.float32), 5.0, truncate=2.5)
    gy = np.zeros_like(soft)
    gy[1:-1] = soft[2:] - soft[:-2]
    gx = np.zeros_like(soft)
    gx[:, 1:-1] = soft[:, 2:] - soft[:, :-2]
    edges = [np.zeros_like(solid) for _ in range(3)]
    edges[0][1:] = solid[1:] & ~solid[:-1]
    edges[1][:, 1:] = solid[:, 1:] & ~solid[:, :-1]
    edges[1][:, :-1] |= solid[:, :-1] & ~solid[:, 1:]
    edges[2][:-1] = solid[:-1] & ~solid[1:]
    gxs, gys = split(gx)[ids], split(gy)[ids]
    angle = np.full(n, 0xFF)
    todo = np.ones(n, bool)
    for edge, need in zip(edges, (4, 3, 3)):
        e = split(edge)[ids]
        use = todo & (e.sum((1, 2)) >= need)
        nx, ny = -(gxs * e).sum((1, 2)), -(gys * e).sum((1, 2))
        a = np.arctan2(nx, -ny) / (2 * np.pi) * 256
        angle[use] = (np.round(a[use] / 2).astype(int) * 2) & 0xFF
        todo &= ~use
    angle[(heights == 16).all(1) & (angle == 0)] = 0xFF
    if angles is not None:
        given = angles.ravel()[ids]
        angle = np.where(given >= 0, given, angle)

    table = np.concatenate([heights, widths], 1).astype(np.int8)
    shapes, inverse = np.unique(np.concatenate([np.zeros((1, 32), np.int8), table]), axis=0, return_inverse=True)
    inverse = inverse.ravel()
    zero = inverse[0]
    order = np.arange(len(shapes))
    order[[0, zero]] = order[[zero, 0]]  # shape 0 is open air
    index = order[inverse[1:]]
    shapes = shapes[order]
    if len(shapes) > 2047:
        raise SystemExit(f"{len(shapes)} collision shapes; the limit is 2047")
    words = index.astype(np.uint16)
    for layer, bit in ((solid_a, 13), (solid_b, 11)):
        kind = split(layer)[ids].max((1, 2))
        words |= np.where(kind > 0, 1 << bit, 0).astype(np.uint16)
        words |= np.where(kind == 2, 2 << bit, 0).astype(np.uint16)
    grid = np.zeros(rows * cols, np.uint16)
    grid[ids] = words
    turn = np.zeros(rows * cols, np.uint8)
    turn[ids] = angle
    return grid.astype(">u2").tobytes(), shapes[:, :16].tobytes(), shapes[:, 16:].tobytes(), turn.tobytes(), len(shapes)


def by_cell(items, width, height):
    """Sort (x, y, ...) items into cells -> (items, start index per cell)."""
    cols, rows = width // CELL, height // CELL
    items = sorted(items, key=lambda i: ((i[1] // CELL) * cols + i[0] // CELL, i[0], i[1]))
    starts, at = [], 0
    for cell in range(cols * rows + 1):
        while at < len(items) and (items[at][1] // CELL) * cols + items[at][0] // CELL < cell:
            at += 1
        starts.append(at)
    starts += [at] * cols  # the lookups may run over the right edge of the last row
    return items, struct.pack(f">{len(starts)}H", *starts)


def slot_commands():
    out = bytearray()
    for slot in range(0x600):
        a = slot * 32
        out += struct.pack(">HH", 0x4000 | a & 0x3FFF, 0x80 | a >> 14)
    return bytes(out)


def write(world):
    """Write every generated include and binary for the assembler."""
    fg, bg = world["fg"], world["bg"]
    height, width = fg.shape
    palettes = world["palettes"]  # per 32-pixel band: four lines of 16 words
    report = {}
    files = {}

    middle = palettes[len(palettes) // 2]
    with ProcessPoolExecutor(3) as pool:
        front = pool.submit(tiles.compile_plane, fg, world["priority"], middle, world["fg_slots"], FG_WINDOW)
        blank = np.zeros((bg.shape[0] // 8, 64), bool)
        back = pool.submit(tiles.compile_plane, bg, blank, middle, world["bg_slots"], BG_WINDOW)
        solid = world["solid"]
        shape = pool.submit(collision, solid, world.get("solid_b", solid), world.get("angles"))
        front, back, shape = front.result(), back.result(), shape.result()
    report["foreground"], report["background"] = front["info"], back["info"]
    files.update(XM_FgMap=front["map"], XM_FgTiles=front["tiles"], XM_FgArt=front["art"])
    files.update(XM_BgMap=back["map"], XM_BgTiles=back["tiles"], XM_BgArt=back["art"])
    files.update(XM_ColMap=shape[0], XM_ColHeights=shape[1], XM_ColWidths=shape[2], XM_ColAngle=shape[3])
    report["collision shapes"] = shape[4]

    objects, cells = by_cell(world["objects"], width, height)
    files["XM_Objects"] = b"".join(struct.pack(">HHBBBB", *o) for o in objects)
    files["XM_ObjCells"] = cells
    rings, cells = by_cell(world["rings"], width, height)
    high = world["priority"]  # per cell; rings there have to be drawn in front
    hidden = [bool(high[int(y) // 8 - 1 : int(y) // 8 + 2, int(x) // 8 - 1 : int(x) // 8 + 2].any()) for x, y in rings]
    files["XM_Rings"] = b"".join(struct.pack(">HH", x, y | h << 15) for (x, y), h in zip(rings, hidden))
    files["XM_RingCells"] = cells
    if len(rings) > 1024 or len(objects) > 2048:
        raise SystemExit("too many rings or objects")
    report["rings"], report["objects"] = len(rings), len(objects)

    files["XM_Palettes"] = b"".join(
        struct.pack(">48H", *[c for line in band[1:] for c in line]) for band in palettes
    )
    files["XM_LightCycle"] = struct.pack(">96H", *[c for step in world["lights"] for c in step])
    files["XM_LayerSpeed"] = b"".join(struct.pack(">Hh", *l) for l in world["layers"])
    files["XM_BgLayers"] = bytes(2 * n for n in world["bg_layers"]) + bytes(8)
    files["XM_SlotCmd"] = slot_commands()
    files.update(world.get("extra", {}))

    include = []
    for name, data in files.items():
        (GEN / f"{name}.bin").write_bytes(data)
        body = f'\t\tbinclude "gen/{name}.bin"\n'
        if name in ("XM_ObjCells", "XM_RingCells"):  # a label where the last row ends
            cut = 2 * (width // CELL) * (height // CELL)
            body = f'\t\tbinclude "gen/{name}.bin",0,{cut}\n{name}End:\n\t\tbinclude "gen/{name}.bin",{cut}\n'
        include.append(f"\t\teven\n{name}:\n{body}")
    (GEN / "data.inc").write_text("".join(include))
    x, y = world["start"]
    span = bg.shape[0] - 240
    constants = dict(
        XM_WORLD_H=height,
        XM_CELLS_X=width // CELL,
        # the camera keeps the cells drawn just outside the screen inside the world
        XM_LIMIT_LEFT=8,
        XM_LIMIT_RIGHT=8 << 16 | width - 320 - 32,
        XM_LIMIT_BOTTOM=height - 224 - 16,
        XM_START_X=x,
        XM_START_Y=y,
        XM_BG_RATIO=span * 65536 // (height - 224),
        XM_LAYERS=len(world["layers"]),
        **world.get("constants", {}),
    )
    (GEN / "world.inc").write_text("".join(f"{k}\tequ {v}\n" for k, v in constants.items()))
    return report
