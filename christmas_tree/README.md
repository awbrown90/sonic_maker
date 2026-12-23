# Christmas Tree Zone

[![Sixteen moments of the climb](../media/christmas_tree_zone.png)](../media/christmas_tree_zone_map.png)

A custom level for the original *Sonic the Hedgehog* (Mega Drive / Genesis). One long act: Sonic starts among the presents on the ground and climbs a giant Christmas tree, branch by branch, to light the star at the top.

It runs in the real Sonic 1 engine, so rings scatter when you are hit, and lampposts, TVs, shields, lives and the score tally all work the way you remember. The terrain, decorations, enemies, puzzles and music are new. Claude Opus 5.6 made them with the level-building tools in this folder.

**You need your own copy of the game.** This repository contains no ROM and no cartridge data.

[See the whole tree](../media/christmas_tree_zone_map.png) (contains spoilers)

## Play it with your own ROM

You need Python 3.12.

**1. Get the code and the three packages it uses.**

```sh
git clone https://github.com/awbrown90/sonic_maker.git
cd sonic_maker
python3 -m venv .venv && . .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**2. Find your ROM.** The level is built for one release of *Sonic the Hedgehog*, REV01: 524,288 bytes, SHA-1 `69e102855d4389c3fd1a8f3dc7d193f8eee5fe5b`. The main readme explains [where to get a copy, where to find the file and how to check it](../README.md#getting-the-rom).

**3. Plug it in, once.** Point the importer at the folder your ROM file is in. The file name does not matter.

```sh
python3 -m retro.import "/path/to/folder with the ROM"
```

It should answer `Imported 1 games`, or more if the folder holds a whole collection.

**4. Play.**

```sh
python3 play_christmas_tree.py
```

The level is laid over a copy of your ROM each time it starts. Your own file is never changed.

## Controls

| Input | Action |
| --- | --- |
| Left / Right, or A / D | Run, brake or steer in the air |
| Space, Up, Z or X | Jump. Hold for height |
| Down, or S | Roll while running, look down while standing |
| W | Look up |
| Enter, P or Tab | Start, pause |
| R | Go back to the last lamppost |
| M / F / Esc | Sound, full screen, quit |

A controller works too: D-pad or stick, any face button to jump, Start to pause. The game pauses when its window loses focus.

## The climb

The way up zigzags from one side of the tree to the other. A lamppost waits at the station and at the start of every numbered tier.

| Tier | Way | What to expect |
| --- | --- | --- |
| Ground | Right | Climb over the presents or run through the big red one. The candy-cane bars stay up only while something holds the red button down, so **lean into the blue present** until it sits on the button. The train leaves as soon as you hop on. Run round the wreath, then jump on the jack-in-the-box. |
| 1 | Left | A bridge of fairy lights, nutcrackers, and two swinging baubles over a gap. The springy twig at the end throws you up. |
| 2 | Right | **Run into the silver bauble** until it swings hard enough to smash the gingerbread wall. Jump at the candy-cane hook to ride down the golden garland. Every bounce on the drum in a row goes higher. |
| 3 | Left | Star baubles knock you about. Cross the gap on the sliding bauble and run up the ribbon around the trunk. |
| 4 | Left | Only step on a candle that is not burning. One of them flickers, so wait for your moment. **Stand on the tall one at the end and it grows.** |
| 5 | Right | **Run on the reel of ribbon** to charge the string of lights, then cross before it goes dark. Land on the raised end of the seesaw and wait for the golden ball. |
| 6 | Left | Snowmen, falling icicles and plates of ice turning around snowflakes. |
| 7 | Right | **Every bell swaps the red and green parcels.** Only one colour is solid at a time. |
| 8 | Left | Gingerbread crumbles under your feet. The last reel winds itself up while you run on it. |
| 9 | Right | A sprint to the springy twig. |
| Crown | Up | Five small boughs, and the star. |

**Glass baubles** hold a TV. Jump into one to break the glass, then break the TV.

**Falling** is rarely the end. You usually land a tier or two lower. The green present with a red bow that stands on each of the lower tiers is a closed star box. It opens once you have passed a lamppost further up, and flies you straight back to the last one you touched.

**Badniks:** nutcrackers spit walnuts, gingerbread men wait and then dash, bell bats swoop from their threads, snowmen lob snowballs, reindeer bugs stop overhead and fire, and grumpy baubles guard themselves with four spikes. Roll or jump into them. The holly along the railway cannot be fought, so stay on the train.

<details>
<summary>Extra lives and a secret</summary>

- Run past the jack-in-the-box instead of jumping on it. Someone has parked a sleigh among the last presents.
- On the third tier, go left past the ribbon instead of up it. The glass bauble at the far end holds another, and the sleigh on the way makes you invincible.
- On the fourth tier, walk to the tip of the right-hand branch before you turn left to the candles.
- Behind the very last present on the ground, somebody has built a snowman of a certain doctor. Roll into him. The jack-in-the-box beside him throws you back out.

</details>

## Practice and replay

```sh
python3 play_christmas_tree.py --lamp 7    # start from a lamppost, 1 to 10
python3 play_christmas_tree.py --demo      # watch the complete run
```

`--scale 1` to `6` sets the window size and `--mute` starts without sound.

The demo is a recording of button presses from an automated player that knows the route: 2:57 on the clock, 219 rings and no hits. Expect a first climb to take a good deal longer.

## How it works

`christmas_tree/data/overlay.bin` holds the new 68000 code, artwork, maps and music. At launch it is laid over your own copy of the cartridge, and the result is kept in `~/.cache/christmas_tree/`. The repository contains no cartridge data. The few instrument settings the music borrows are read from your copy.

The world is 4096 × 6144 pixels, three times as tall as the original level format allows, so the act brings its own scenery streaming, collision lookup, object loader and ring handling. Sonic's movement is the original code, with three helping hands. Ornaments and other small platforms hold him for a moment when he lands, and he drifts to the middle if you let go of the direction. The foot of the wreath gives slow runners enough speed to get round. And however fast he falls, he lands on the snow and not in it.

The music is arranged for the console's own sound chips from traditional carols: *Deck the Halls*, *Jingle Bells*, *God Rest Ye Merry, Gentlemen* and *O Christmas Tree* during the climb, and *We Wish You a Merry Christmas* at the end.

## Changing it

Everything is made by code in `christmas_tree/build/` and `christmas_tree/engine/`. Start with `build/level.py`, which says where everything is.

```sh
python3 -m christmas_tree.build.make       # build the overlay, about 5 seconds
python3 -m christmas_tree.build.record     # let the automated player record a new demo
python3 -m pytest tests/test_christmas_tree.py
python3 scripts/christmas_tree_media.py --video
```

Building also needs Pillow, SciPy and a checkout of [s1disasm](https://github.com/sonicretro/s1disasm) for its assembler and symbol names. Set `S1DISASM` if it is not in `~/workspace/refs/s1disasm`. The video needs FFmpeg.

The automated player follows `build/route.py`. If you move platforms, adjust the route as well, since the demo, the tests and the video depend on it.

Whatever hangs has to hang from something. `hung`, `hang` and `glass` in `build/world.py` look for the branch above and run the thread up to it, and the build stops if there is none. Whatever stands has to stand in the snow: `bed` draws the snow in front of its foot on the ground, and `shelf` levels a branch under it.
