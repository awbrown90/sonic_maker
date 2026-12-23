#!/usr/bin/env python3
"""Play Christmas Tree Zone: one long climb up a giant tree, in the original Sonic engine."""

import argparse
import ctypes
import json
import os
import threading
import time

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame as pg
from christmas_tree import HERE, TITLE, rom
from christmas_tree import machine as md

KEYS = {
    "LEFT": (pg.K_LEFT, pg.K_a),
    "RIGHT": (pg.K_RIGHT, pg.K_d),
    "DOWN": (pg.K_DOWN, pg.K_s),
    "UP": (pg.K_w,),
    "B": (pg.K_SPACE, pg.K_UP, pg.K_z, pg.K_x),
}
LETTERS = dict(L="LEFT", R="RIGHT", U="UP", D="DOWN", B="B", S="START")
RATE = 59.92  # the console's frames per second
TITLE_SCREEN, LEVEL, LOADING, CARD = 0x04, 0x0C, 0x8C, 0x18
LAMP, LAMP_X, LAMP_Y, LAMP_TIME, LAMP_BOTTOM = 0xFE30, 0xFE32, 0xFE34, 0xFE38, 0xFE3E
RESTART, PAUSED = 0xFE02, 0xF63A


def replay():
    """The buttons of a complete run, from power-on to the Christmas card."""
    for n, letters in json.loads((HERE / "data" / "demo.json").read_text()):
        held = {LETTERS[c] for c in letters}
        for _ in range(n):
            yield held


class Window:
    """Whole-number scaling in a window, as large as fits in full screen."""

    def __init__(self, scale):
        self.scale, self.fullscreen = scale, False
        pg.display.set_caption(TITLE)
        pg.display.set_icon(pg.image.load(str(HERE / "data" / "icon.png")))
        pg.mouse.set_visible(False)
        self.open()

    def open(self):
        size = (0, 0) if self.fullscreen else (320 * self.scale, 224 * self.scale)
        self.surface = pg.display.set_mode(size, pg.FULLSCREEN if self.fullscreen else 0)
        w, h = self.surface.get_size()
        zoom = min(w / 320, h / 224)
        self.area = pg.Rect(0, 0, round(320 * zoom), round(224 * zoom))
        self.area.center = w // 2, h // 2
        self.surface.fill("black")

    def draw(self, screen):
        h, w = screen.shape[:2]
        picture = pg.image.frombuffer(screen.tobytes(), (w, h), "RGB").convert()
        pg.transform.scale(picture, self.area.size, self.surface.subsurface(self.area))
        pg.display.flip()


def default_output(names):
    """pygame opens sound devices by name only; SDL knows which one is in use."""
    try:
        with open("/proc/self/maps") as maps:
            library = next(line.split(None, 5)[5].strip() for line in maps if "libSDL2-2" in line)
        name, spec = ctypes.c_char_p(), ctypes.create_string_buffer(256)
        failed = ctypes.CDLL(library).SDL_GetDefaultAudioInfo(ctypes.byref(name), spec, 0)
        if not failed and name.value.decode() in names:
            return name.value.decode()
    except (OSError, StopIteration, AttributeError):  # another system, or an older SDL
        pass
    return names[0]


class Speaker:
    """Streams the console's sound and tells the clock when it runs dry or over."""

    WANT = 0.06  # seconds of sound kept in hand

    def __init__(self, rate, muted):
        self.rate, self.muted = rate, muted
        self.waiting, self.lock = bytearray(int(self.WANT * rate) * 4), threading.Lock()
        self.device = None
        try:
            from pygame._sdl2.audio import AUDIO_S16, AudioDevice, get_audio_device_names
            from pygame._sdl2.sdl2 import INIT_AUDIO, init_subsystem

            init_subsystem(INIT_AUDIO)
            names = get_audio_device_names(False)
            if not names:
                raise RuntimeError("no output found")
            self.device = AudioDevice(default_output(names), False, int(rate), AUDIO_S16, 2, 512, 0, self.fill)
            self.device.pause(0)
        except Exception as problem:  # no sound card: play on in silence
            print("Playing without sound:", problem)

    def fill(self, _, out):
        with self.lock:
            n = min(len(out), len(self.waiting))
            out[:n] = bytes(n) if self.muted else bytes(self.waiting[:n])
            del self.waiting[:n]
        out[n:] = bytes(len(out) - n)

    def feed(self, samples):
        """-> how far the stock of sound is from where it should be, -1 to 1."""
        if self.device is None:
            return 0
        with self.lock:
            self.waiting += samples.tobytes()
            stock = len(self.waiting) / 4 / self.rate
            if stock > 0.25:  # after a hold-up: drop what is too late
                del self.waiting[: int((stock - self.WANT) * self.rate) * 4]
        return max(-1, min(1, (stock - self.WANT) / self.WANT))

    def close(self):
        if self.device is not None:
            self.device.close()


class Clock:
    """Steady frames at the console's own rate, nudged to stay with the sound."""

    def __init__(self):
        self.next = time.perf_counter()

    def tick(self, drift):
        self.next += (1 + 0.01 * drift) / RATE
        left = self.next - time.perf_counter()
        if left > 0:
            time.sleep(left)
        elif left < -0.1:
            self.next = time.perf_counter()


def pad_buttons(pad):
    if not pad or not pad.get_init():
        return set()
    h, v = pad.get_hat(0) if pad.get_numhats() else (0, 0)
    if pad.get_numaxes() >= 2:
        h += pad.get_axis(0)
        v -= pad.get_axis(1)
    held = {n for n, x in (("RIGHT", h), ("LEFT", -h), ("UP", v), ("DOWN", -v)) if x > 0.5}
    if any(pad.get_button(i) for i in range(min(4, pad.get_numbuttons()))):
        held.add("B")
    return held


def begin_at(m, number):
    """Make the act start from a lamppost."""
    places = json.loads((HERE / "data" / "lamps.json").read_text())
    x, y = places["lamps"][number - 1]
    m.poke8(LAMP, number)
    m.poke8(LAMP + 1, number)
    for address, value in ((LAMP_X, x), (LAMP_Y, y), (LAMP_TIME, 0), (LAMP_TIME + 2, 0x100), (LAMP_BOTTOM, places["bottom"])):
        m.poke16(address, value)


def run(args, frames=None):
    m = md.Machine(rom.build())
    window = Window(args.scale)
    speaker = Speaker(m.audio_rate, args.mute)
    clock = Clock()
    pg.joystick.init()
    pad = pg.joystick.Joystick(0) if pg.joystick.get_count() else None
    demo = replay() if args.demo else None
    start = 0  # frames for which Start is still held down
    lamp = args.lamp
    count = 0
    try:
        while frames is None or count < frames:
            mode = m.u8(md.GAME_MODE)
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    return m
                if event.type == pg.WINDOWFOCUSLOST and mode == LEVEL and not (demo or m.u16(PAUSED)):
                    start = 3  # the game's own pause
                elif event.type == pg.JOYBUTTONDOWN and event.button >= 4:
                    start = 3
                elif event.type == pg.JOYDEVICEADDED:
                    pad = pg.joystick.Joystick(event.device_index)
                elif event.type == pg.KEYDOWN:
                    if event.key == pg.K_ESCAPE:
                        return m
                    if event.key in (pg.K_RETURN, pg.K_KP_ENTER, pg.K_p, pg.K_TAB):
                        start = 3
                    elif event.key == pg.K_SPACE and mode in (TITLE_SCREEN, CARD):
                        start = 3
                    elif event.key in (pg.K_f, pg.K_F11):
                        window.fullscreen = not window.fullscreen
                        window.open()
                    elif event.key == pg.K_m:
                        speaker.muted = not speaker.muted
                    elif event.key == pg.K_r and mode == LEVEL and not (demo or m.u16(PAUSED)):
                        m.poke16(RESTART, 1)  # back to the last lamppost
            if demo:
                held = next(demo, None)
                if held is None:  # the show is over: the player's turn
                    demo, held = None, set()
            else:
                pressed = pg.key.get_pressed()
                held = {name for name, keys in KEYS.items() if any(pressed[k] for k in keys)} | pad_buttons(pad)
                if start:
                    held, start = held | {"START"}, start - 1
            if lamp and mode == LOADING:
                begin_at(m, lamp)
                lamp = None
            m.step(held)
            count += 1
            drift = speaker.feed(m.audio)
            window.draw(m.screen)
            clock.tick(drift)
        return m
    finally:
        speaker.close()


def main():
    p = argparse.ArgumentParser(
        description=__doc__,
        epilog="Arrows or WASD move, Space or Up jumps, W looks up, Enter or P pauses, "
        "R returns to the last lamppost, M mutes, F is full screen, Esc quits.",
    )
    p.add_argument("--scale", type=int, choices=range(1, 7), default=4)
    p.add_argument("--mute", action="store_true", help="start with the sound off")
    how = p.add_mutually_exclusive_group()
    how.add_argument("--lamp", type=int, choices=range(1, 11), metavar="1-10", help="practise from a lamppost")
    how.add_argument("--demo", action="store_true", help="watch a complete run (a controller replay)")
    args = p.parse_args()
    pg.display.init()
    try:
        run(args)
    finally:
        pg.quit()


if __name__ == "__main__":
    main()
