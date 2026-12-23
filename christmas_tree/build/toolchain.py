"""Drive the AS macro assembler and read symbols from the stock disassembly.

Only needed to rebuild the overlay.  Both the assembler and the stock symbol
table come from a checkout of github.com/sonicretro/s1disasm (set S1DISASM if
it is not at ~/workspace/refs/s1disasm).  The stock source is assembled in a
cache folder and checked against the retail ROM's hash, so every address the
overlay refers to is known to be right.
"""

import hashlib
import json
import os
import platform
import re
import shutil
import struct
import subprocess
from pathlib import Path

DISASM = Path(os.environ.get("S1DISASM", Path.home() / "workspace/refs/s1disasm"))
CACHE = Path.home() / ".cache/christmas_tree"
STOCK_SHA1 = "69e102855d4389c3fd1a8f3dc7d193f8eee5fe5b"
AS_FLAGS = ["-xx", "-n", "-q", "-A", "-L", "-U", "-E", "-i", "."]


def tools():
    name = {"Linux": "Linux", "Darwin": "Mac"}[platform.system()]
    arch = {"x86_64": "x86_64", "aarch64": "aarch64", "arm64": "arm"}[platform.machine()]
    folder = DISASM / "build_tools" / f"{name}-{arch}"
    if not (folder / "asl").exists():
        raise SystemExit(f"No assembler at {folder}. Check out s1disasm and set S1DISASM.")
    return folder / "asl", folder / "p2bin"


def assemble(folder, source, extra=()):
    """Assemble *source* inside *folder* and return its object file."""
    asl, _ = tools()
    stem = Path(source).stem
    for ext in (".p", ".log", ".lst"):
        (folder / (stem + ext)).unlink(missing_ok=True)
    run = subprocess.run([asl, *AS_FLAGS, *extra, source], cwd=folder, capture_output=True, text=True)
    log = folder / (stem + ".log")
    text = log.read_text(errors="replace") if log.exists() else ""
    if not (folder / (stem + ".p")).exists() or "error" in text.lower():
        raise SystemExit((run.stdout + run.stderr + text)[-6000:] or "assembler failed")
    return folder / (stem + ".p"), text


def object_bytes(path):
    """Return {address: bytes} for the code records in an AS object file."""
    data = path.read_bytes()
    assert data[:2] == b"\x89\x14"
    i, out = 2, []
    while i < len(data):
        kind = data[i]
        i += 1
        if kind == 0:  # creator string, end of file
            break
        if kind == 0x80:  # entry point
            i += 4
            continue
        if kind == 0x81:  # explicit cpu, segment, granularity
            i += 3
        start, size = struct.unpack_from("<IH", data, i)
        i += 6
        out.append((start, data[i : i + size]))
        i += size
    return out


def _wav(path):
    b = path.read_bytes()
    i, rate, data = 12, 0, b""
    while i < len(b):
        size = struct.unpack_from("<I", b, i + 4)[0]
        if b[i : i + 4] == b"fmt ":
            rate = struct.unpack_from("<I", b, i + 12)[0]
        elif b[i : i + 4] == b"data":
            data = b[i + 8 : i + 8 + size]
        i += 8 + size
    return rate, data


def _dpcm(samples, deltas):
    previous, accumulator, out = 0x80, 0, bytearray()
    for n, sample in enumerate(samples):
        errors = [abs(sample - ((previous + d) & 255)) for d in deltas]
        index = errors.index(min(errors))
        previous += deltas[index]
        accumulator = (accumulator & 15) << 4 | index
        if n & 1:
            out.append(accumulator)
    return bytes(out)


def stock_symbols():
    """{name: address} for the retail ROM, built once and cached."""
    cached = CACHE / "stock_symbols.json"
    if cached.exists():
        return json.loads(cached.read_text())
    work = CACHE / "stock"
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(DISASM, work, ignore=shutil.ignore_patterns(".git"))
    for kind in ("pcm", "dpcm"):
        folder = work / "sound/dac" / kind
        (folder / "generated").mkdir(exist_ok=True)
        for wav in folder.glob("*.wav"):
            rate, data = _wav(wav)
            if kind == "dpcm":
                data = _dpcm(data, (folder / "deltas.bin").read_bytes())
            name = f"sound/dac/{kind}/generated/{wav.stem}.{kind}"
            (work / name).write_bytes(data)
            (folder / "generated" / f"{wav.stem}.inc").write_text(
                f'.sample_rate = {rate}\n.size = {len(data)}\n\tbinclude "{name}"\n'
            )
    assemble(work, "sonic.asm")
    _, p2bin = tools()
    subprocess.run(
        [p2bin, "-p=FF", "-z=0,kosinski,Size_of_DAC_driver_guess,after", "sonic.p", "built.bin"],
        cwd=work,
        check=True,
    )
    rom = bytearray((work / "built.bin").read_bytes())
    rom[0x1A4:0x1A8] = struct.pack(">I", len(rom) - 1)
    words = struct.unpack(f">{(len(rom) - 0x200) // 2}H", rom[0x200:])
    rom[0x18E:0x190] = struct.pack(">H", sum(words) & 0xFFFF)
    if hashlib.sha1(rom).hexdigest() != STOCK_SHA1:
        raise SystemExit("The disassembly did not rebuild the retail ROM; refusing its addresses.")
    symbols = read_symbols(work / "sonic.lst")
    cached.write_text(json.dumps(symbols))
    shutil.rmtree(work)
    return symbols


def read_symbols(listing):
    text = listing.read_text(errors="replace")
    text = text[text.index("Symbol Table (* = unused):") :]
    found = {}
    for name, value in re.findall(r"[ *]([A-Za-z_][\w.]*) :\s+(-?[0-9A-F]+) [C\-]", text):
        found[name] = int(value, 16) & 0xFFFFFFFF
    return found
