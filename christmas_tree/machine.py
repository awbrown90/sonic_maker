"""The emulated console: stable-retro's Genesis core running the patched ROM."""

import numpy as np

BUTTONS = ("B", "A", "MODE", "START", "UP", "DOWN", "LEFT", "RIGHT", "C", "Y", "X", "Z")

# RAM the front end and the tests look at (original engine and overlay).
GAME_MODE, PLAYER = 0xF600, 0xD000
CAMERA_X, CAMERA_Y = 0xF700, 0xF704
RINGS, LIVES, TIME, SCORE = 0xFE20, 0xFE12, 0xFE22, 0xFE26


class Machine:
    """One console.  The core allows a single instance per process."""

    def __init__(self, rom_path):
        import stable_retro as retro
        from stable_retro.data import GameData

        self.core = retro.RetroEmulator(str(rom_path))
        folder = retro.data.path() + "/stable/SonicTheHedgehog-Genesis-v0/"
        self.data = GameData()
        self.data.load(folder + "data.json", folder + "scenario.json")
        self.core.configure_data(self.data)
        self.frame = 0
        self.keys = np.zeros(12, np.uint8)

    def step(self, buttons=(), frames=1):
        self.keys[:] = 0
        for name in buttons:
            self.keys[BUTTONS.index(name)] = 1
        for _ in range(frames):
            self.core.set_button_mask(self.keys, 0)
            self.core.step()
            self.frame += 1

    @property
    def screen(self):
        return self.core.get_screen()

    @property
    def audio(self):
        return self.core.get_audio()

    @property
    def audio_rate(self):
        return self.core.get_audio_rate()

    @property
    def ram(self):
        """64 KB of work RAM in address order (a copy)."""
        block = np.frombuffer(self.data.memory.blocks[0xFF0000], np.uint8)
        return block.reshape(-1, 2)[:, ::-1].ravel()

    def u8(self, address):
        return int(self.data.memory.extract(0xFF0000 | address & 0xFFFF, "|u1"))

    def u16(self, address):
        return int(self.data.memory.extract(0xFF0000 | address & 0xFFFF, ">u2"))

    def s16(self, address):
        value = self.u16(address)
        return value - 0x10000 if value & 0x8000 else value

    def poke8(self, address, value):
        self.data.memory.assign(0xFF0000 | address & 0xFFFF, "|u1", int(value) & 0xFF)

    def poke16(self, address, value):
        self.data.memory.assign(0xFF0000 | address & 0xFFFF, ">u2", int(value) & 0xFFFF)

    def save(self):
        return self.core.get_state()

    def load(self, state):
        self.core.set_state(state)

    @property
    def sonic(self):
        """(x, y, x speed, y speed, status, routine)"""
        p = PLAYER
        return (
            self.u16(p + 8), self.s16(p + 12), self.s16(p + 0x10), self.s16(p + 0x12),
            self.u8(p + 0x22), self.u8(p + 0x24),
        )


class Video:
    """VRAM, palette and registers read out of a save state (for tests)."""

    def __init__(self, machine):
        self.blob = machine.save()
        colours = [machine.u16(0xFB00 + i * 2) for i in range(64)]
        packed = b"".join(
            int((c >> 1 & 7) | (c >> 5 & 7) << 3 | (c >> 9 & 7) << 6).to_bytes(2, "little")
            for c in colours
        )
        at = self.blob.find(packed)
        self.found = at >= 0x10000
        if self.found:
            v = np.frombuffer(self.blob[at - 0x10000 : at], np.uint8)
            self.vram = v.reshape(-1, 2)[:, ::-1].ravel()
            self.cram = np.array(colours)
