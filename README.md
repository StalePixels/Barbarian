# Barbarian Enhancer

An enhancer for the ZX Spectrum Next of Barbarian: The Ultimate Warrior, the sword fighting game by Palace Software, 1987. The rules, the speed, the controls and the sounds are those of the Spectrum game. The pictures have 256 colours, the fighters are hardware sprites, and they move at the full frame rate. Both sides of the tape are in one program.

Its start-up is that of [SPO/OGE](https://github.com/StalePixels/SPOOGE).

<img src="docs/screenshots/title.png" width="256" height="192" alt="The title screen"> <img src="docs/screenshots/desert.png" width="256" height="192" alt="Two swords meet in the desert"> <img src="docs/screenshots/beheading.png" width="256" height="192" alt="A head flies through the dungeon">

The program has nothing of the original in it. It reads the game's data from the two original tape files, which must be yours to use.

## Get the game

The game is on SPUN, the Next's package manager: [Barbarian Enhancer](https://spun.nextbestnetwork.com/catalogue/y621zj). On a Next with SPUN:

```
.spun get y621zj
```

Or download the [zip](https://spun.nextbestnetwork.com/catalogue/y621zj/download) and copy its files to a folder on the SD card. The game's page is [www.stalepixels.com/dev/spooge/barbarian](https://www.stalepixels.com/dev/spooge/barbarian/).

## Play

Put the NEX in a folder on the SD card and open it in the NextZXOS Browser. It needs these files in the same folder. When one is not there and the Next has WiFi, the program downloads it from the NextBestNetwork server.

| File | Size | CRC32 |
|---|---|---|
| `Barbarian Part1.TAP` | 56407 | A99A7BAF |
| `Barbarian Part2.TAP` | 56407 | 18DD79C2 |

First choose a part:

- **Part one**, for one player: opponent after opponent, and then the wizard who holds the princess.
- **Part two**, for one or two players, with a clock when two play.

In the menu of a part, 0 starts, 1 is for one player and 2, in part two, for two. SPACE goes back to the choice of the part. Until you choose a number of players, 0 shows a demonstration.

The controls are a Sinclair joystick, a Kempston joystick, or keys that you choose. In the fight:

| | Without fire | With fire |
|---|---|---|
| forward | walk | stab |
| back | walk back | turn, with a blow at the neck |
| up | jump | blow from above |
| down | crouch | low stab, when you are down |
| up and forward | guard your head | head butt |
| up and back | guard your body | swing the sword in circles |
| down and forward | roll forward | kick |
| down and back | roll back | blow at the legs |

With a joystick, SYMBOL SHIFT is the pause and SPACE stops the game. With keys of your own you choose these two as well. The balls at the top are your energy. The turn with a blow at the neck takes a head off, at the right distance.

## Build

You need Docker, git, make and Python 3.9 or later. After a clone, get the framework:

```
git submodule update --init
```

```
make            build/debug/Barbarian.nex
make release    build/release/Barbarian.nex
```

The build does not need the original files. The tools for the pictures and the tests do, in `original/`.

- [AGENTS.md](AGENTS.md): how the program works.
- [docs/map.md](docs/map.md): where everything is in the original, and its rules.
- [gfx/README.md](gfx/README.md): the pictures and their masks. [tools/art/README.md](tools/art/README.md): the programs that paint them.
- [test/README.md](test/README.md): the tests.

## Licence

The framework in the program, Git Init to Games Hit, is Copyright (c) 2026 Xalior/Stale Pixels, under the [MIT licence](https://github.com/StalePixels/gitinit2gameshit/blob/main/LICENSE).
