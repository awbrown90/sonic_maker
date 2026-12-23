"""Christmas Tree Zone: a single-act Sonic 1 level that climbs a giant tree.

The act runs inside the original engine.  ``overlay.bin`` holds new 68000
code, art, maps and music; :mod:`christmas_tree.rom` lays it over the player's
own copy of the cartridge at launch.
"""

from pathlib import Path

HERE = Path(__file__).resolve().parent
TITLE = "Sonic - Christmas Tree Zone"
