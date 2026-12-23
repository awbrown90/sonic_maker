"""Play the whole act and keep the buttons: python3 -m christmas_tree.build.record

The pilot starts at the title screen and lights the star; the console is then
left alone until the ending is over and the title is back.
"""

import itertools
import json

from .. import HERE
from . import bench, pilot, route

OUT = HERE / "data" / "demo.json"
SHORT = {"LEFT": "L", "RIGHT": "R", "UP": "U", "DOWN": "D", "B": "B", "START": "S"}


def pack(buttons):
    """[(names), ...] one per frame -> [[frames, letters], ...]"""
    letters = ("".join(sorted(SHORT[b] for b in keys)) for keys in buttons)
    return [[len(list(group)), keys] for keys, group in itertools.groupby(letters)]


def main():
    b = bench.Bench()
    p = pilot.Pilot(b)
    for name, section, _ in route.SECTIONS:
        p.say(name)
        section(p)
    played, rest = len(p.log), 0
    while b.u8(0xF600) != 4:  # results, ending, card
        b.step()
        rest += 1
        if rest > 9000:
            raise SystemExit("the ending never came back to the title")
    everything = b.before + p.log + [()] * (rest + 60)
    OUT.write_text(json.dumps(pack(everything), separators=(",", ":")) + "\n")
    print(f"{played / 60:.0f} s of play, {len(everything) / 60:.0f} s in all, {p.rings} rings, {b.lag} slow frames")


if __name__ == "__main__":
    main()
