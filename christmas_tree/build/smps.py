"""A small music compiler for the game's own sound driver (SMPS 68k).

A song is a set of parts written as text and turned into the driver's bytes.
Instruments are not stored: each is a pointer to 25 bytes of the cartridge,
copied when the ROM is patched.
"""

import re
import struct

NAMES = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
VOICE = 25
DRUMS = {"k": 0x81, "s": 0x82, "t": 0x83, "h": 0x88, "m": 0x89, "l": 0x8A, "v": 0x8B}
FLAGS = dict(pan=0xE0, detune=0xE1, volume=0xE6, hold=0xE7, transpose=0xE9, psg_volume=0xEC, voice=0xEF, vibrato=0xF0,
             vibrato_on=0xF1, stop=0xF2, noise=0xF3, vibrato_off=0xF4, tone=0xF5, jump=0xF6, loop=0xF7)


def note(name):
    """'c#5' -> MIDI number (c4 = 60)."""
    m = re.fullmatch(r"([a-g])([#b]?)(-?\d)", name)
    if not m:
        raise ValueError(f"not a note: {name}")
    return 12 * (int(m[3]) + 1) + NAMES[m[1]] + {"": 0, "#": 1, "b": -1}[m[2]]


class Part:
    """One channel's data.  Lengths are in ticks of the driver."""

    def __init__(self, kind):
        self.kind = kind  # "fm", "psg" or "dac"
        self.data = bytearray()
        self.ticks = 0
        self.start = None
        self.level = 0
        self.played = []  # (first tick, last tick, number) for the tests

    def code(self, note_number):
        if self.kind == "dac":
            return note_number
        value = 0x81 + note_number - (12 if self.kind == "fm" else 48)
        if not 0x81 <= value <= 0xDF:
            raise ValueError(f"note {note_number} is out of reach on {self.kind}")
        return value

    def _length(self, first, ticks):
        ticks = int(ticks)
        if ticks <= 0:
            raise ValueError("a note without length")
        part = min(ticks, 0x7F)
        self.data += bytes([first, part])
        left = ticks - part
        while left:
            part = min(left, 0x7F)
            self.data += bytes([FLAGS["hold"], part] if first != 0x80 else [0x80, part])
            left -= part
        self.ticks += ticks

    def play(self, number, ticks, gate=None):
        """gate: ticks it sounds; the rest is silence."""
        sound = ticks if gate is None else max(1, min(int(gate), ticks))
        self.played.append((self.ticks, self.ticks + sound, number))
        self._length(self.code(number), sound)
        if ticks > sound:
            self._length(0x80, ticks - sound)

    def slur(self, number, ticks):
        """Change pitch without striking again."""
        self.data.append(FLAGS["hold"])
        self._length(self.code(number), ticks)

    def rest(self, ticks):
        if ticks:
            self._length(0x80, ticks)

    def flag(self, name, *values):
        self.data += bytes([FLAGS[name], *[v & 0xFF for v in values]])
        return self

    def voice(self, n):
        return self.flag("voice", n)

    def set_level(self, level):
        """Attenuation relative to the part's header volume."""
        if level != self.level:
            self.flag("volume" if self.kind == "fm" else "psg_volume", level - self.level)
            self.level = level
        return self

    def mark(self):
        """The place the part comes back to when it ends."""
        self.start, self.mark_level = len(self.data), self.level
        return self

    def finish(self):
        """Back to the mark for ever, or stop."""
        if self.start is None:
            self.data.append(FLAGS["stop"])
        else:
            self.set_level(self.mark_level)
            at = len(self.data) + 1
            self.data += bytes([FLAGS["jump"]]) + struct.pack(">h", self.start - at - 1)
        return self


class Song:
    def __init__(self, tempo, divider=1):
        self.tempo, self.divider = tempo, divider
        self.fm, self.psg = [], []  # (part, pitch, volume[, tone])
        self.dac = Part("dac")
        self.voices = []

    def add_fm(self, volume=0, pitch=0):
        part = Part("fm")
        self.fm.append((part, pitch, volume))
        return part

    def add_psg(self, volume=0, tone=0, pitch=0):
        part = Part("psg")
        self.psg.append((part, pitch, volume, tone))
        return part

    def instrument(self, address):
        """Number of the voice whose bytes are at that cartridge address."""
        if address not in self.voices:
            self.voices.append(address)
        return self.voices.index(address)

    def compile(self):
        """-> (bytes, [(offset, cartridge address)] for the instruments)."""
        parts = [(self.dac, 0, 0)] + self.fm
        head = 6 + 4 * len(parts) + 6 * len(self.psg)
        at, body, places = head, b"", []
        for part, *_ in parts + self.psg:
            places.append(at)
            body += bytes(part.data)
            at += len(part.data)
        if at & 1:
            body += b"\0"
            at += 1
        out = struct.pack(">HBBBB", at, len(parts), len(self.psg), self.divider, self.tempo)
        for place, (part, pitch, volume) in zip(places, parts):
            out += struct.pack(">Hbb", place, pitch, volume)
        for place, (part, pitch, volume, tone) in zip(places[len(parts):], self.psg):
            out += struct.pack(">HbbBB", place, pitch, volume, 0, tone)
        data = out + body
        assert len(data) == at and at < 0x10000
        return data + bytes(VOICE * len(self.voices)), [(at + VOICE * i, a) for i, a in enumerate(self.voices)]
