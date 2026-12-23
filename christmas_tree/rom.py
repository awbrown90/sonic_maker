"""Lay the Christmas Tree Zone over the player's own Sonic 1 cartridge image."""

import hashlib
import json
import os
import struct
import zlib
from pathlib import Path

import numpy as np

from . import HERE

REV01 = "69e102855d4389c3fd1a8f3dc7d193f8eee5fe5b"
CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "christmas_tree"
OVERLAY = HERE / "data" / "overlay.bin"


def find_rom():
    """The REV01 image installed for stable-retro."""
    import stable_retro as retro

    folder = Path(retro.data.path()) / "stable" / "SonicTheHedgehog-Genesis-v0"
    path = folder / "rom.md"
    if not path.exists():
        raise SystemExit(
            "Sonic The Hedgehog (Genesis) is not installed for stable-retro.\n"
            "Import your own copy with: python3 -m stable_retro.import <folder with your ROM>"
        )
    data = path.read_bytes()
    if hashlib.sha1(data).hexdigest() != REV01:
        raise SystemExit(f"{path} is not the REV01 release this act is built for.")
    return data


def read_overlay(path=OVERLAY):
    """-> list of (address, bytes) and (address, ("copy", source, length)).

    Copies take a few of the cartridge's own bytes (pointers, instruments) from
    the player's ROM, so none of them are stored here.
    """
    blob = zlib.decompress(path.read_bytes())
    size = struct.unpack(">I", blob[:4])[0]
    records, at, out = json.loads(blob[4 : 4 + size]), 4 + size, []
    for address, length, *source in records:
        if source:
            out.append((address, ("copy", source[0], length)))
        else:
            out.append((address, blob[at : at + length]))
            at += length
    return out


def write_overlay(patches, path=OVERLAY):
    head, body = [], []
    for address, data in patches:
        if isinstance(data, tuple):
            head.append([address, data[2], data[1]])
        else:
            head.append([address, len(data)])
            body.append(data)
    head = json.dumps(head).encode()
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(zlib.compress(struct.pack(">I", len(head)) + head + b"".join(body), 9))


def apply(stock, patches):
    patches = [(a, stock[d[1] : d[1] + d[2]] if isinstance(d, tuple) else d) for a, d in patches]
    patches.sort(key=lambda p: p[0] < len(stock))  # later edits to the stock part win
    end = max([len(stock)] + [a + len(b) for a, b in patches])
    size = -(-end // 0x20000) * 0x20000
    rom = bytearray(stock) + bytearray(b"\xff" * (size - len(stock)))
    for address, data in patches:
        rom[address : address + len(data)] = data
    rom[0x1A4:0x1A8] = struct.pack(">I", len(rom) - 1)
    words = np.frombuffer(bytes(rom[0x200:]), ">u2")
    rom[0x18E:0x190] = struct.pack(">H", int(words.sum(dtype=np.uint64)) & 0xFFFF)
    return bytes(rom)


def build(path=None, overlay=OVERLAY, extra=()):
    """Write the playable image to the cache folder and return its path."""
    data = apply(find_rom(), [*read_overlay(overlay), *extra])
    out = Path(path) if path else CACHE / "christmas_tree_zone.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.exists() or out.read_bytes() != data:
        tmp = out.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_bytes(data)
        tmp.replace(out)
    return out
