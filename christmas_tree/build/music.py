"""The act's music and its own sound effects.

The tunes are old carols (all long in the public domain) in new arrangements:

  the act   Deck the Halls, Jingle Bells, God Rest Ye Merry Gentlemen,
            O Christmas Tree - one swinging medley that loops
  title     O Christmas Tree on a musical box
  ending    We Wish You a Merry Christmas

Melodies are written as "note:length" with lengths in sixteenths, chords as
"name:length".  Bass lines, chord voicings, echoes and percussion are worked
out from those by the helpers below.
"""

import struct

from .. import rom
from . import smps, toolchain
from .smps import note

# instruments: (song in the cartridge, number, volume at which it sits right in the mix)
VOICES = {
    "brass": ("81", 7, 25), "trumpet": ("8E", 4, 23), "lead": ("8B", 0, 26), "flute": ("81", 2, 22),
    "slap": ("85", 1, 8), "round": ("81", 0, 6), "pluck": ("89", 2, 0),
    "piano": ("90", 3, 21), "organ": ("90", 1, 25), "strings": ("85", 0, 30), "horns": ("86", 4, 27),
    "glass": ("85", 3, 33), "box": ("84", 2, 22), "bell": ("93", 0, 22), "church": ("85", 4, 28), "chime": ("84", 5, 22),
}
QUALITY = {
    "": (0, 4, 7), "m": (0, 3, 7), "6": (0, 4, 7, 9), "m6": (0, 3, 7, 9), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10),
    "maj7": (0, 4, 7, 11), "9": (0, 4, 10, 14), "m9": (0, 3, 10, 14), "maj9": (0, 4, 11, 14), "sus": (0, 5, 7, 10),
    "m7b5": (0, 3, 6, 10), "add9": (0, 4, 7, 14),
}
SWING = (0, 8, 16, 20)  # where the sixteenths of a beat fall, in 24ths
STRAIGHT = (0, 6, 12, 18)


# --- reading the score ----------------------------------------------------------
def tune(text, shift=0):
    """-> [(start, length, midi number or None)] in sixteenths."""
    out, at, length = [], 0, 4
    for token in text.replace("|", " ").split():
        name, _, size = token.partition(":")
        length = int(size) if size else length
        out.append((at, length, None if name == "-" else note(name) + shift))
        at += length
    return out


def harmony(text, shift=0):
    """-> [(start, length, bass pitch class, root pitch class, pitch classes)]"""
    out, at = [], 0
    for token in text.replace("|", " ").split():
        name, _, size = token.partition(":")
        name, _, low = name.partition("/")
        cut = 2 if name[1:2] in ("#", "b") else 1
        root = (note(name[:cut].lower() + "0") + shift) % 12
        bass = (note(low.lower() + "0") + shift) % 12 if low else root
        length = int(size) if size else 8
        out.append((at, length, bass, root, [(root + q) % 12 for q in QUALITY[name[cut:]]]))
        at += length
    return out


def length_of(events):
    return max((e[0] + e[1] for e in events), default=0)


def chord_at(chords, at):
    for c in chords:
        if c[0] <= at < c[0] + c[1]:
            return c
    return chords[-1]


# --- writing one part -----------------------------------------------------------
class Pen:
    """Puts timed notes into a part, turning sixteenths into driver ticks."""

    def __init__(self, part, beat=24, feel=SWING):
        self.part, self.beat, self.feel = part, beat, feel
        self.base = 0  # start of the current section in sixteenths
        self.at = 0  # ticks written so far

    def tick(self, sixteenth):
        whole, rest = divmod(self.base + sixteenth, 4)
        return whole * self.beat + int(self.feel[int(rest)] * self.beat / 24 + 0.5)

    def write(self, events, gate=0.9, level=None):
        """events: (start, length, number[, level]) in order."""
        for start, length, number, *own in events:
            a, b = self.tick(start), self.tick(start + length)
            if number is None or b <= self.at:
                continue
            a = max(a, self.at)
            self.part.rest(a - self.at)
            want = own[0] if own else level
            if want is not None:
                self.part.set_level(want)
            self.part.play(number, b - a, None if gate >= 1 else round((b - a) * gate))
            self.at = b
        return self

    def close(self, sixteenths):
        """Rest until the end of a section of that length and start the next."""
        end = self.tick(sixteenths)
        self.part.rest(end - self.at)
        self.at = end
        self.base += sixteenths


# --- arranging ------------------------------------------------------------------
def rubs(a, b):
    """Do two notes sit a semitone (or a minor ninth) apart?"""
    return abs(a - b) in (1, 13, 25)


def voicings(chords, centre, tune=()):
    """Three upper notes for every chord, moving as little as possible and
    keeping out of the tune's way (a major seventh turns into a sixth under
    the root)."""
    out, before = [], None
    for start, length, bass, root, notes in chords:
        sets = [[n for n in notes if n != root] if len(notes) > 3 else list(notes)]
        if (root + 11) % 12 in notes:
            sets.append([(root + 9) % 12 if n == (root + 11) % 12 else n for n in sets[0]])
        sung = [n for at, size, n, *_ in tune if n is not None and size >= 3 and at < start + length and at + size > start]
        best = None
        for which, upper in enumerate(sets):
            for turn in range(3):
                order = upper[turn:] + upper[:turn]
                for low in range(centre - 11, centre + 3):
                    if low % 12 != order[0]:
                        continue
                    stack = [low]
                    for n in order[1:3]:
                        stack.append(stack[-1] + ((n - stack[-1]) % 12 or 12))
                    cost = abs(sum(stack) / 3 - centre) * 0.6 + which
                    cost += 4 * sum(rubs(a, b) for a, b in zip(stack, stack[1:]))
                    cost += 9 * sum(rubs(a, b) for a in stack for b in sung)
                    if before:
                        cost += sum(abs(a - b) for a, b in zip(stack, before))
                    if best is None or cost < best[0]:
                        best = (cost, stack)
        before = best[1]
        out.append(before)
    return out


def comp(chords, pattern, centre, voice, tune=()):
    """One of the three chord notes in a rhythm: x short, o held to the next mark."""
    stacks, end, out = voicings(chords, centre, tune), length_of(chords), []
    starts = {c[0] for c in chords} if "x" not in pattern else set()  # held chords also move with the harmony
    marks = [i for i in range(end) if pattern[i % len(pattern)] in "xo" or i in starts]
    for k, at in enumerate(marks):
        until = marks[k + 1] if k + 1 < len(marks) else end
        stack = stacks[chords.index(chord_at(chords, at))]
        long = pattern[at % len(pattern)] != "x"
        out.append((at, until - at if long else min(2, until - at), stack[voice]))
    return out


def bass(chords, pattern, low=28):
    """pattern: tokens like 'R:3 -:1 O:2 A:2' repeated through each chord.
    R bass note, O its octave, F fifth, T third, A step towards the next one."""
    def place(pc):
        return low + (pc - low) % 12

    out = []
    for k, (start, length, foot, root, notes) in enumerate(chords):
        after = place(chords[(k + 1) % len(chords)][2])
        here = place(foot)
        at = 0
        tokens = pattern.split()
        i = 0
        while at < length:
            name, size = tokens[i % len(tokens)].split(":")
            size = min(int(size), length - at)
            i += 1
            fifth = here + 7 if (foot + 7) % 12 in notes or foot == root else here + 12
            third = here + min((n - foot) % 12 for n in notes if (n - foot) % 12 not in (0, 1, 2))
            if name == "A":
                near = after if abs(after - here) <= 6 else after + (12 if after < here else -12)
                step = near + (1 if near < here else -1) if near != here else here + 7
                number = step if step >= low - 3 else step + 12
            else:
                number = {"R": here, "O": here + 12, "F": fifth, "T": third, "-": None}[name]
            out.append((start + at, size, number))
            at += size
    return out


def arpeggio(chords, order, centre, step=2, tune=()):
    """Chord notes one after another; order is a string of digits, '-' rests."""
    out, stacks = [], voicings(chords, centre, tune)
    for at in range(0, length_of(chords), step):
        key = order[(at // step) % len(order)]
        if key == "-":
            continue
        stack = stacks[chords.index(chord_at(chords, at))]
        n = int(key)
        number = stack[n % 3] + 12 * (n // 3)
        out.append((at, step, number))
    return out


def below(melody, chords, least=3):
    """A second voice: the next chord note under the tune."""
    out = []
    for at, length, number in melody:
        if number is None:
            out.append((at, length, None))
            continue
        _, _, _, root, notes = chord_at(chords, at)
        if (root + 11) % 12 in notes:
            notes = [q for q in notes if q != root]  # it would rub against the seventh
        n = number - least
        while n % 12 not in notes:
            n -= 1
        out.append((at, length, n))
    return out


def echo(melody, delay, end):
    return [(at + delay, min(length, end - at - delay), n) for at, length, n in melody if at + delay < end and n is not None]


def beat(pattern, bars):
    """Drum names on a sixteenth grid; the last of several patterns can be a fill."""
    rows = pattern if isinstance(pattern, list) else [pattern]
    text = "".join(rows[i % len(rows)] for i in range(bars))
    hits = [i for i, c in enumerate(text) if c != "."]
    return [(i, (hits + [len(text)])[k + 1] - i, smps.DRUMS[text[i]]) for k, i in enumerate(hits)]


SHAKER = {"X": (3, 0), "x": (2, 2), "o": (3, 3), "i": (2, 4)}  # tone and level of the sleigh bells


def bells(pen, pattern, bars):
    """Sleigh bells: bright noise on the third square-wave channel."""
    text = "".join((pattern if isinstance(pattern, list) else [pattern])[i % (len(pattern) if isinstance(pattern, list) else 1)] for i in range(bars))
    hits = [i for i, c in enumerate(text) if c != "."]
    tone = None
    for k, i in enumerate(hits):
        a, b = pen.tick(i), pen.tick((hits + [len(text)])[k + 1])
        pen.part.rest(a - pen.at)
        want, level = SHAKER[text[i]]
        if want != tone:
            pen.part.flag("tone", want)
            tone = want
        pen.part.set_level(level)
        pen.part._length(0xC6, b - a)
        pen.at = b
    pen.close(len(text))


class Band:
    """The ten channels of one song."""

    def __init__(self, tempo, beat=24, feel=SWING, volumes=(0,) * 5, psg=(4, 6, 5)):
        self.song = smps.Song(tempo)
        self.fm = [Pen(self.song.add_fm(volume=v), beat, feel) for v in volumes]
        self.psg = [Pen(self.song.add_psg(volume=v, tone=0), beat, feel) for v in psg]
        self.drums = Pen(self.song.dac, beat, feel)
        self.voice = {}

    def play(self, channel, name, level=0, pan=None, vibrato=None):
        """Give an FM channel an instrument for the coming section."""
        part = self.fm[channel].part
        part.voice(self.song.instrument(instrument(name)))
        part.set_level(VOICES[name][2] + level)
        part.flag("pan", {None: 0xC0, "l": 0x80, "r": 0x40}[pan])
        if vibrato:
            part.flag("vibrato", *vibrato)
        else:
            part.flag("vibrato_off")
        return self.fm[channel]

    def square(self, channel, tone, level=0, vibrato=None):
        part = self.psg[channel].part
        part.flag("tone", tone)
        part.set_level(level)
        part.flag(*(("vibrato", *vibrato) if vibrato else ("vibrato_off",)))
        return self.psg[channel]

    def pens(self):
        return self.fm + self.psg + [self.drums]

    def close(self, sixteenths):
        for pen in self.pens():
            pen.close(self.base + sixteenths - pen.base)  # the bells are there already
        self.base += sixteenths

    base = 0

    def mark(self):
        for pen in self.pens():
            pen.part.mark()

    def finish(self):
        for pen in self.pens():
            pen.part.finish()
        return self.song.compile()


_stock = None


def instrument(name):
    """Cartridge address of an instrument."""
    global _stock
    if _stock is None:
        _stock = rom.find_rom(), toolchain.stock_symbols()
    data, names = _stock
    song, number, _ = VOICES[name]
    at = names["Music" + song]
    return at + struct.unpack(">H", data[at : at + 2])[0] + smps.VOICE * number


# --- the act --------------------------------------------------------------------
LEAN = (12, 1, 5, 4)  # vibrato that comes in on held notes

HALLS = """g5:6 f5:2 e5:4 d5 | c5 d5 e5 c5 | d5:2 e5 f5 d5 e5:6 d5:2 | c5:4 b4 c5:8
           g5:6 f5:2 e5:4 d5:2 c5:4 d5:4 e5:6 c5:4 | d5:2 e5 f5 d5 e5:6 d5:2 | c5:4 b4:2 c5:10
           d5:6 e5:2 f5:4 d5 | e5:6 f5:2 g5:4 d5 | e5:2 f#5 g5:4 a5:2 b5 c6:4 | b5:4 a5 g5:8
           g5:6 f5:2 e5:4 d5 | c5 d5 e5 c5 | a5:2 a5 a5 a5 g5:6 f5:2 | e5:4 d5 c5:8"""
HALLS_CHORDS = """Cmaj7 G/B | Am7 C7/G | Fmaj7 Em7 | Dm7:4 G7:4 C6:8
                  Am7 E7/G# | Gm7 C9 | Fmaj7 Bb9 | Dm7:4 G7:4 C6:8
                  Dm7 G7 | Cmaj7 Em7/B | Am7 D9 | Gmaj7 G7
                  Cmaj7 G/B | Am7 C7/G | Fmaj7 C/E | Dm7:4 G7:4 C6:4 C9:4"""
HALLS_BELLS = """-:56 g6:2 e6 c6 g6 | -:48 -:8 c6:2 d6 e6 g6
                 -:48 g6:2 d6 b5 d6 g5 b5 d6 g6 | -:48 -:8 g6:2 a6 g6 c7"""

JINGLE = """e5:4 e5 e5:8 | e5:4 e5 e5:8 | e5:4 g5 c5:6 d5:2 | e5:16
            f5:4 f5 f5:6 f5:2 | f5:4 e5 e5 e5:2 e5 | e5:4 d5 d5 e5 | d5:8 g5:8
            e5:4 e5:2 e5:10 | e5:4 e5:2 e5:10 | e5:4 g5 c5:6 d5:2 | e5:14 -:2
            f5:4 f5 f5:6 f5:2 | f5:4 e5 e5 e5:2 e5 | g5:4 g5 f5 d5 | c5:10 -:6"""
JINGLE_CHORDS = """Cmaj7:16 | Em7/B:16 | Am7 D7 | Gm7 C7 | Fmaj7:16 | Em7 A7 | D9:16 | Dm7 G7
                   Cmaj7:16 | E7/B E7/G# | Am7 D7 | Gm7 C7 | Fmaj7 Bb9 | Em7 A7 | Dm7 G7 | C6:8 E7:8"""
JINGLE_BELLS = """-:8 g6:2 e6 g6 c7 | -:8 g6:2 b6 g6 e6 | -:16 | g6:2 bb6 d7 bb6 c7 g6 e6 c6
                  -:32 -:32
                  -:8 c7:2 g6 e6 g6 | -:8 b6:2 g#6 e6 g#6 | -:16 | bb6:2 g6 d6 g6 c6 e6 g6 bb6
                  -:32 -:16 -:16"""

MERRY = """e5:4 b5 b5 a5 | g5 f#5 e5 d5 | e5 f#5 g5 a5 | b5:12 e5:4
           e5:4 b5 b5 a5 | g5 f#5 e5 d5 | e5 f#5 g5 a5 | b5:12 b5:4
           c6:4 a5 b5 c6 | d6 e6 b5 a5 | g5 e5 f#5 g5 | a5:8 g5:4 a5
           b5:8 c6:4 b5 | b5 a5 g5 f#5 | e5:8 g5:2 f#5 e5:4 | a5:8 g5:4 a5
           b5:4 c6 d6 e6 | b5 a5 g5 f#5 | e5:14 -:2 | -:16"""
MERRY_CHORDS = """Em9:16 | Cmaj7 D | Cmaj7 Am7 | B7:12 Em7/B:4 | Em7 Em7/D | Cmaj7 D6 | Am7 F#m7b5 | Bsus B7
                  Am7:16 | G Em7 | Cmaj7 D:4 G/B:4 | Am7 Dsus:4 D7:4 | G Am7/E:4 E7/G#:4 | Am7 Em/B:4 B7:4 | Cmaj7 Em7/B | Am7 Dsus:4 D7:4
                  Em7:4 D7/F#:4 G:4 C:4 | Am7 Em/B:4 B7:4 | Em7:16 | Dsus D7"""

TREE = """f5:6 f5:2 f5:4 g5 | a5:6 a5:2 a5:6 a5:2 | g5:4 a5 bb5 e5 | g5:4 f5:8 c5:4
          f5:6 f5:2 f5:4 g5 | a5:6 a5:2 a5:6 a5:2 | g5:4 a5 bb5 e5 | g5:4 f5:8 c6:4
          c6:2 a5 d6:8 c6:4 | c6:2 bb5 bb5:8 bb5:4 | bb5:2 g5 c6:8 bb5:4 | bb5:2 a5 a5:8 c5:4
          f5:6 f5:2 f5:4 g5 | a5:6 a5:2 a5:6 a5:2 | g5:4 a5 bb5 e5 | g5:4 f5:8 -:4"""
TREE_CHORDS = """Fmaj7:16 | Am7 D7 | Gm7 C7 | F Dm7 | Bbmaj7:16 | F/A D7 | Gm7 C7 | F:8 Cm7:4 F7:4
                 Bbmaj7:16 | Gm7:16 | C9:16 | Fmaj7 Dm7 | Dbmaj7:12 Eb7:4 | F/C D7 | Gm7 C7 | F Gsus"""

GROOVE = ["k...s...k.k.s...", "k.k.s..k..k.s..k", "k...s...k.k.s...", "k.k.s..k..k.s.ss"]
GROOVE_FILL = GROOVE[:3] + ["k...s.k.s.s.hhml"]
SLEIGH = "X.x.o.x.X.x.o.x."


def act():
    band = Band(4, beat=20, volumes=(0, 0, 0, 0, 0), psg=(3, 4, 3))
    bar = 16
    lead, low, one, two, three = range(5)
    band.psg[2].part.flag("noise", 0xE7)

    # four bars to set the scene: bells high up, then everybody in
    chords = harmony("Cmaj9:16 | Am7:16 | Fmaj7:16 | Gsus G7", -2)
    band.play(lead, "box", -1).write(arpeggio(chords, "5432453254324532", 58, 2), gate=1)
    band.play(low, "slap", 0).write([(at, n, p) for at, n, p in bass(chords, "R:6 -:2 R:4 O:4") if at >= 32], gate=0.8)
    for k in range(3):
        band.play(one + k, "strings", 2, (None, "l", "r")[k]).write(comp(chords, "o" + "." * 15, 65, k), gate=1)
    band.square(0, 5, 1).write([(at + 3, 1 + n % 1, p + 12) for at, n, p in arpeggio(chords, "5432453254324532", 58, 2) if at + 4 <= 4 * bar], gate=1)
    bells(band.psg[2], SLEIGH, 4)
    band.drums.write(beat(["k.......k.......", "k.......k.......", "k...k...k...k.k.", "k.k.k.k.vlmhmhss"], 4), gate=1)
    band.close(4 * bar)
    band.mark()

    # Deck the Halls
    chords, melody = harmony(HALLS_CHORDS, -2), tune(HALLS, -2)
    band.play(lead, "brass", 0, vibrato=LEAN).write(melody, gate=0.88)
    band.play(low, "slap", 0).write(bass(chords, "R:3 -:1 O:2 A:2"), gate=0.85)
    for k in range(3):
        band.play(one + k, "piano", 0, (None, "l", "r")[k]).write(comp(chords, "..x...x.x..x..x.", 65, k, melody), gate=0.8)
    band.square(0, 5, 1).write(tune(HALLS_BELLS, -2), gate=1)
    second = [e for e in below(melody, chords) if e[0] >= 128]
    band.square(1, 0, 2).write([e for e in echo(melody, 3, 124)], gate=0.7).write(second, gate=0.88, level=1)
    bells(band.psg[2], SLEIGH, 16)
    band.drums.write(beat(GROOVE + GROOVE_FILL + GROOVE + GROOVE_FILL, 16), gate=1)
    band.close(16 * bar)

    # Jingle Bells, with horns answering
    chords, melody = harmony(JINGLE_CHORDS, 3), tune(JINGLE, 3)
    band.play(lead, "trumpet", 0, vibrato=LEAN).write(melody, gate=0.82)
    band.play(low, "slap", 0).write(bass(chords, "R:4 T:4 F:4 A:4"), gate=0.8)
    for k in range(3):
        band.play(one + k, "horns", 1, (None, "l", "r")[k]).write(comp(chords, "......x...x.....x..x..x.....x...", 67, k, melody), gate=0.75)
    band.square(0, 5, 0).write(tune(JINGLE_BELLS, -9), gate=1)
    band.square(1, 0, 1).write(below(melody, chords), gate=0.82)
    bells(band.psg[2], ["X.x.X.x.X.x.X.x.", "X.x.X.x.X.xxX.x."], 16)
    band.drums.write(beat(["k...s...k...s..k", "k.k.s...k.k.s...", "k...s...k...s..k", "k.k.s...k.s.s.s.",
                           "k...s...k...s..k", "k.k.s...k.k.s...", "k...s..kk..ks...", "s.s.s.s.hhmmllvv"], 16), gate=1)
    band.fm[lead].close(16 * bar - 4)  # the next tune starts with an upbeat
    band.play(lead, "lead", 0, vibrato=LEAN).write(tune("e5:4", -4), gate=0.9)
    band.close(16 * bar)

    # God Rest Ye Merry Gentlemen: the minor one, with a driving bass
    chords, melody = harmony(MERRY_CHORDS, -4), tune(MERRY, -4)
    band.fm[lead].write(melody, gate=0.92)
    band.play(low, "round", 0).write(bass(chords, "R:2 R:2 O:2 R:2 R:2 O:2 F:2 A:2"), gate=0.75)
    for k in range(3):
        band.play(one + k, "strings", 0, (None, "l", "r")[k]).write(comp(chords, "o.......", 64, k, melody), gate=0.96)
    band.square(0, 2, 2).write(arpeggio(chords, "0123432", 76, 2, melody), gate=1)
    band.square(1, 0, 2).write([e for e in echo(melody, 3, 128)], gate=0.7).write([e for e in below(melody, chords) if e[0] >= 132], gate=0.9, level=1)
    bells(band.psg[2], "X.x.o.x.X.x.o.xi", 20)
    band.drums.write(beat(["k...s.k.k...s...", "k...s.k.k.k.s...", "k...s.k.k...s...", "k...s.k.k.k.s.ss"] * 4
                          + ["k...s...k...s...", "k.k.s...k.k.s...", "k...s...k...s...", "vvllmmhhs.s.ssss"], 20), gate=1)
    band.fm[lead].close(20 * bar - 4)
    band.play(lead, "flute", 0, vibrato=LEAN).write(tune("c5:4", -2), gate=0.95)
    band.close(20 * bar)

    # O Christmas Tree, broad and shining
    chords, melody = harmony(TREE_CHORDS, -2), tune(TREE, -2)
    band.fm[lead].write(melody, gate=0.95)
    band.play(low, "round", 0).write(bass(chords, "R:6 F:2 O:4 A:4"), gate=0.9)
    band.play(one, "glass", 0).write([(at, n, p - 12) for at, n, p in melody if p], gate=1)
    for k in range(2):
        band.play(two + k, "strings", 0, "lr"[k]).write(comp(chords, "o.......", 63, k, melody), gate=0.97)
    band.square(0, 5, 2).write(arpeggio(chords, "012343212345432", 74, 2, melody), gate=1)
    band.square(1, 0, 2, LEAN).write(below(melody, chords), gate=0.95)
    bells(band.psg[2], "X...x.x.X...x.x.", 16)
    band.drums.write(beat(["k.......s.....k.", "k.k.....s.......", "k.......s.....k.", "k.k.....s...s.ss"] * 3
                          + ["k.......s.....k.", "k.k.....s.......", "k...k...s...k...", "k.k.s.s.hhmmllss"], 16), gate=1)
    band.close(16 * bar)
    return band.finish()


# --- the title: a musical box ----------------------------------------------------
TREE_WALTZ = """c5:4 | f5:3 f5:1 f5:4 g5 | a5:3 a5:1 a5:6 a5:2 | g5:2 a5 bb5:4 e5 | g5 f5 c5
                f5:3 f5:1 f5:4 g5 | a5:3 a5:1 a5:6 a5:2 | g5:2 a5 bb5:4 e5 | g5 f5 c6
                c6:2 a5 d6:6 c6:2 | c6:2 bb5 bb5:4 bb5 | bb5:2 g5 c6:6 bb5:2 | bb5:2 a5 a5:4 c5
                f5:3 f5:1 f5:4 g5 | a5:3 a5:1 a5:6 a5:2 | g5:2 a5 bb5:4 e5 | g5 f5"""
WALTZ_CHORDS = """Fmaj7:12 | Dm7:12 | Gm7:4 C7:8 | F:12 | Bbmaj7:12 | Dm7:12 | Gm7:4 C7:8 | F:8 F7:4
                  Bbmaj7:12 | Gm7:12 | C9:12 | F:8 Dm7:4 | Dbmaj7:12 | F/C:8 D7:4 | Gm7:4 C7:8 | F:12"""


def title():
    band = Band(14, beat=30, feel=STRAIGHT, volumes=(0, 0, 0, 0, 0), psg=(5, 6, 6))
    chords, melody = harmony(WALTZ_CHORDS), tune(TREE_WALTZ)
    end = 16 * 12
    rest = [(at - 4, n, p) for at, n, p in melody if at >= 4]
    for turn in range(2):
        if not turn:
            band.play(0, "box", 0).write([(8, 4, melody[0][2])], gate=1)
            band.close(12)
            band.mark()
        full = turn == 1
        band.play(0, "box" if not full else "flute", 0, vibrato=LEAN if full else None).write(rest, gate=1)
        band.play(1, "round", 2).write(bass(chords, "R:4 -:8" if not full else "R:4 F:4 O:4"), gate=0.9)
        band.play(2, "bell", 0, "l").write(arpeggio(chords, "-12-32", 72, 2, rest), gate=1)
        band.play(3, "strings", 5 if not full else 0, "r").write(comp(chords, "o...........", 62, 0, rest), gate=0.98)
        band.play(4, "strings", 5 if not full else 0).write(comp(chords, "o...........", 62, 2, rest), gate=0.98)
        band.square(0, 5, 0).write(echo(rest, 2, end), gate=1)
        square = band.square(1, 5, 0)
        if full:
            square.write(below(rest, chords), gate=1)
            bells(band.psg[2], "X...x...x...", 16)
        band.fm[0].close(end - 4)
        band.play(0, "box" if full else "flute", 0).write([(0, 4, melody[0][2])], gate=1)
        band.close(end)
    return band.finish()


# --- the ending -----------------------------------------------------------------
WISH = """f5:4 f5:2 g5 f5 e5 | d5:4 d5 d5 | g5:4 g5:2 a5 g5 f5 | e5:4 c5 c5 | a5:4 a5:2 bb5 a5 g5 | f5:4 d5 c5:2 c5 | d5:4 g5 e5 | f5:8 c5:4"""
TIDINGS = """f5:4 f5 f5 | e5:8 e5:4 | f5 e5 d5 | c5:8 g5:4 | a5 g5 f5 | c6 c5 c5:2 c5 | d5:4 g5 e5 | f5:8 c5:4"""
WISH_CHORDS = """F:12 | Bb6:12 | G7/B:12 | C7:12 | A7/C#:12 | Dm7:8 C7:4 | Bb6:4 C7:8 | F:12"""
TIDINGS_CHORDS = """F:12 | C/E:12 | Dm7:4 G7:8 | C7:12 | F/A:12 | F7:12 | Bb6:4 C7:8 | F:8 C7:4"""


def ending():
    band = Band(20, beat=21, feel=(0, 6, 12, 18), volumes=(0, 0, 0, 0, 0), psg=(4, 5, 4))
    band.psg[2].part.flag("noise", 0xE7)
    bar = 12
    # bells run down as the camera falls away from the star
    chords = harmony("C7:36")
    band.play(0, "bell", -6).write(tune("c7:2 bb6 g6 e6 c6 bb5 | g6 e6 c6 bb5 g5 e5 | c6 bb5 g5 e5 c5:4"), gate=1)
    band.play(1, "round", 0).write(tune("c2:12 c2:12 c3:8 -:4"), gate=0.9)
    for k in range(3):
        band.play(2 + k, "strings", 0, (None, "l", "r")[k]).write(comp(chords, "o" + "." * 35, 63, k), gate=1)
    bells(band.psg[2], "X...x.x.x.x.", 3)
    band.drums.write(beat(["t...........", "t.....v.v.v.", "v.v.l.l.m.h."], 3), gate=1)
    band.close(3 * bar)
    for part, (words, harmonies, leader, support) in enumerate([
        (WISH, WISH_CHORDS, "trumpet", "piano"), (TIDINGS, TIDINGS_CHORDS, "flute", "strings"), (WISH, WISH_CHORDS, "brass", "horns"),
    ]):
        chords, melody = harmony(harmonies), tune(words)
        band.play(0, leader, 0, vibrato=LEAN).write(melody, gate=0.86)
        band.play(1, "round", 0).write(bass(chords, "R:4 F:4 O:4"), gate=0.8)
        for k in range(3):
            pattern = "o..........." if support == "strings" else "....x...x..."
            band.play(2 + k, support, 0, (None, "l", "r")[k]).write(comp(chords, pattern, 64, k, melody), gate=0.95)
        band.square(0, 5, 1).write(arpeggio(chords, "012345" if part != 1 else "024024", 72, 2, melody), gate=1)
        band.square(1, 0, 1).write(below(melody, chords) if part else echo(melody, 2, 8 * bar - 4), gate=0.8)
        bells(band.psg[2], "X.x.x.x.x.x.", 8)
        waltz = ["k...s...s...", "k...s...s.s."] if part != 1 else ["k.......s...", "k..........."]
        band.drums.write(beat(waltz * 3 + [waltz[0], "k...s...hhml"], 8), gate=1)
        band.close(8 * bar)
    # and a broad last line with a chord to end on
    chords = harmony("Bb6:12 | C7:12 | F:36 F:12")
    band.play(0, "brass", 0, vibrato=LEAN).write(tune("d5:12 g5:6 e5:6 f5:36"), gate=0.97)
    band.play(1, "round", 0).write(tune("bb1:12 c2:12 f1:36"), gate=0.97)
    for k in range(3):
        band.play(2 + k, "horns", 0, (None, "l", "r")[k]).write(comp(chords, "o...........", 65, k, melody)[:2] + [(24, 36, (65, 69, 72)[k])], gate=1)
    band.square(0, 5, 0).write(tune("-:24 f6:2 a6 c7 f7 c7 a6 f6 a6 c7 f7 c7 a6 f6:12"), gate=1)
    band.square(1, 5, 0).write(tune("-:26 f6:2 a6 c7 f7 c7 a6 f6 a6 c7 f7 c7 f6:12"), gate=1)
    bells(band.psg[2], ["X.x.x.x.x.x.", "XxxxXxxxXxxx", "X.x.x.x.X.x.", "X...x...X...", "X..........."], 6)
    band.drums.write(beat(["k...........", "s.s.s.s.hmlv", "t...........", "............", "............", "t..........."], 6), gate=1)
    return band.finish()


# --- sound effects ---------------------------------------------------------------
FM3, FM4, FM5, PSG1, PSG2, PSG3 = 2, 4, 5, 0x80, 0xA0, 0xC0


def effect(tracks):
    """tracks: (channel, part, pitch, volume) -> (bytes, instruments)"""
    voices = []
    head = 4 + 6 * len(tracks)
    at, body, out = head, b"", b""
    for channel, part, pitch, volume in tracks:
        for name in part.names:
            address = instrument(name)
            if address not in voices:
                voices.append(address)
    for channel, part, pitch, volume in tracks:
        data = bytearray(part.data)
        for where, name in part.places:
            data[where] = voices.index(instrument(name))
        out += struct.pack(">BBHbb", 0x80, channel, at, pitch, volume)
        body += bytes(data)
        at += len(data)
    if at & 1:
        body, at = body + b"\0", at + 1
    head = struct.pack(">HBB", at, 1, len(tracks))
    return head + out + body + bytes(smps.VOICE * len(voices)), [(at + smps.VOICE * i, a) for i, a in enumerate(voices)]


class Cue(smps.Part):
    def __init__(self, kind="fm"):
        super().__init__(kind)
        self.names, self.places = [], []

    def instrument(self, name):
        self.names.append(name)
        self.data += bytes([smps.FLAGS["voice"], 0])
        self.places.append((len(self.data) - 1, name))
        return self

    def notes(self, *pairs):
        for name, ticks in pairs:
            self.rest(ticks) if name == "-" else self.play(note(name), ticks)
        return self


def effects():
    out = {}
    # a struck bell with a fifth above it
    a = Cue().instrument("church").notes(("c5", 70)).finish()
    b = Cue().instrument("bell").notes(("-", 1), ("g5", 60)).finish()
    out[0xA2] = effect([(FM5, a, 0, 16), (FM4, b, 0, 20)])
    # toot, tooot
    def pipe(name):
        cue = Cue().instrument("organ").flag("vibrato", 6, 1, 3, 4)
        return cue.notes((name, 8), ("-", 5), (name, 30)).finish()
    out[0xA5] = effect([(FM5, pipe("a4"), 0, 15), (FM4, pipe("c5"), 0, 17), (FM3, pipe("f#4"), 0, 17)])
    # one puff of steam
    puff = Cue("psg").flag("noise", 0xE7).flag("tone", 2)
    puff._length(0xBC, 3)
    puff._length(0xC0, 7)
    out[0xAB] = effect([(PSG3, puff.finish(), 0, 0)])
    # the star: a run up, then everything rings
    run = ["c5", "e5", "g5", "b5", "c6", "e6", "g6", "b6"]
    a = Cue().instrument("bell").notes(*[(n, 4) for n in run], ("c7", 90)).finish()
    b = Cue().instrument("glass").notes(("-", 2), *[(n, 4) for n in run[2:]], ("e6", 8), ("g5", 90)).finish()
    c = Cue("psg").flag("tone", 5).notes(("-", 6), *[(n, 4) for n in run], ("e7", 60)).finish()
    out[0xB8] = effect([(FM5, a, 0, 10), (FM4, b, 0, 16), (PSG1, c, 0, 4)])
    return out


SONGS = {0x85: act, 0x8A: title, 0x8B: ending}


def patches(at):
    """-> (patches for the cartridge, first free address)"""
    names = toolchain.stock_symbols()
    out = []

    def put(data, voices, entry):
        nonlocal at
        out.append((at, data))
        out.extend((at + offset, ("copy", address, smps.VOICE)) for offset, address in voices)
        out.append((entry, struct.pack(">I", at)))
        at += len(data) + (len(data) & 1)

    for number, make in SONGS.items():
        put(*make(), names["MusicIndex"] + 4 * (number - 0x81))
    out.append((names["SpeedUpIndex"] + 0x85 - 0x81, b"\xff"))  # the act's tempo with speed shoes on
    for number, (data, voices) in effects().items():
        put(data, voices, names["SoundIndex"] + 4 * (number - 0xA0))
    return out, at
