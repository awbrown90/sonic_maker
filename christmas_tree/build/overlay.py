"""Assemble the engine, collect the generated data and write data/overlay.bin."""

import json
import re
import struct

from .. import HERE
from .. import rom as romfile
from . import music, toolchain

ENGINE = HERE / "engine"
GEN = ENGINE / "gen"
# names the assembler defines itself
SKIP = set(
    "MOMCPU PI TRUE FALSE CONSTPI BIGENDIAN VERSION CASESENSITIVE FULLPMMU HAS64 HASFPU HASPMMU "
    "INSUPMODE INTWIDTH MACEXP NESTMAX PADDING RELAXED".split()
)


def equates():
    """engine/gen/s1.inc: the original game's symbols that the engine mentions."""
    words = set()
    for path in [*ENGINE.glob("*.asm"), *ENGINE.glob("*.inc")]:
        words.update(re.findall(r"[A-Za-z_]\w*", re.sub(r";.*", "", path.read_text())))
    out = ["; Generated from the stock disassembly by build/overlay.py"]
    for name, value in toolchain.stock_symbols().items():
        if name in words and name.upper() not in SKIP:
            out.append(f"{name}\tequ ${value:X}")
    (GEN / "s1.inc").write_text("\n".join(out) + "\n")


def jump(target):
    return b"\x4e\xf9" + struct.pack(">I", target)


def hooks(stock, own):
    """(address, bytes) edits to the original code."""
    s, o = stock, own
    edits = [
        (s["GM_Level"], jump(o["XM_Level"])),
        (s["GM_Sega"], jump(o["XM_Boot"])),
        (s["GM_Title"], jump(o["XM_Title"])),
        (s["VBlank_Levels"], jump(o["XM_VBlank"])),
        (s["FindFloor"], jump(o["XM_FindFloor"])),
        (s["FindWall"], jump(o["XM_FindWall"])),
        # The boot checksum loop takes seconds on a ROM this size.
        (s["CheckSumCheck"], b"\x60\x00" + struct.pack(">h", s["CheckSumOk"] - s["CheckSumCheck"] - 2)),
        # Death: judge "fell off the screen" by the camera, not the level's
        # bottom, which here can be thousands of pixels away.
        (s["Sonic_HandleDeath"] + 2, struct.pack(">H", s["v_screenposy"] & 0xFFFF)),
    ]
    # Landing: not from deep inside a branch, and never stuck in its snow.
    for at, call, old in (
        ("Sonic_FloorLeft.noceiling", "XM_FindLandingAside", "4a68 0012 6b26 6100"),
        ("Sonic_FloorRight.noceiling", "XM_FindLandingAside", "4a68 0012 6b26 6100"),
        ("Sonic_FloorDown.norightgraze", "XM_FindLanding", "6100"),
    ):
        skip = len(bytes.fromhex(old)) - 2
        edits.append((s[at] + skip, b"\x4e\xb9" + struct.pack(">I", o[call]) + b"\x4e\x71" * (skip == 0)))
    edits.append((s["Sonic_BelowFloor"], jump(o["XM_BelowFloor"])))
    # Sonic stays on the screen at the right end of the world.
    edits.append((s["Sonic_LevelBound.screenlocked"] - 2, b"\0\0"))
    # The clock stops at 9:59 instead of ending the climb.
    at = s["HUD_Update.chktime"]
    at += 22  # the beq.s TimeOver
    edits.append((at, b"\x67" + struct.pack("b", s["HUD_Update.chklives"] - at - 2)))
    edits.append((s["M_Card_SYZ"], title("CHRISTMAS TREE", -0x6C)))
    # penguins and seals come out of the badniks
    edits.append((s["Anml_VarIndex"] + 8, ANIMALS))
    cues = s["ArtLoadCues"]
    at = cues + 2 * s["plcid_SYZAnimals"]
    edits.append((at, ("copy", cues + 2 * s["plcid_LZAnimals"], 2)))
    from . import objects

    edits += objects.index_edits(s, o)
    return edits


ANIMALS = bytes([2, 3])  # penguin, seal
LETTERS = dict(zip("ABCDEGHILMNOPRSTYZ", b"\x00\x04\x08\x0c\x10\x18\x1c\x20\x26\x2a\x2e\x32\x36\x3a\x3e\x42\x4a\x4e"))


def title(text, x):
    """A title-card sprite mapping spelled with the cartridge's own letters."""
    pieces = []
    for char in text:
        wide = 1 if char == "I" else 2
        if char != " ":
            pieces.append(struct.pack(">bBHb", -8, (wide - 1) << 2 | 1, LETTERS[char], x))
        x += wide * 8
    return bytes([len(pieces)]) + b"".join(pieces)


def results():
    """The words of the results card: SONIC LIT / THE TREE, and an empty frame."""
    frames = [title("SONIC LIT", -0x44), title("THE TREE", -0x38), b"\0"]
    out, at = b"", 2 * len(frames)
    for frame in frames:
        out += struct.pack(">H", at)
        at += len(frame)
    return out + b"".join(frames)


def symbols(listing):
    return toolchain.read_symbols(listing)


def assemble():
    equates()
    (GEN / "results.bin").write_bytes(results())
    obj, _ = toolchain.assemble(ENGINE, "main.asm")
    own = symbols(ENGINE / "main.lst")
    code = [(a, d) for a, d in toolchain.object_bytes(obj) if 0x80000 <= a < 0x400000]
    code.sort()
    merged = []
    for a, d in code:
        if merged and merged[-1][0] + len(merged[-1][1]) == a:
            merged[-1][1].extend(d)
        else:
            merged.append([a, bytearray(d)])
    for ext in (".p", ".lst", ".log"):
        path = ENGINE / ("main" + ext)
        if path.exists() and ext != ".log":
            path.unlink()
    (GEN / "symbols.json").write_text(json.dumps(own))
    return [(a, bytes(d)) for a, d in merged], own


def build(extra=()):
    parts, own = assemble()
    stock = toolchain.stock_symbols()
    tunes, own["XM_End"] = music.patches(own["XM_End"] + 255 & ~255)
    patches = hooks(stock, own) + list(extra) + tunes + parts
    romfile.write_overlay(patches)
    return own


def own_symbols():
    return json.loads((GEN / "symbols.json").read_text())
