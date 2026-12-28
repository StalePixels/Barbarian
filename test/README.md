# Tests

They need Python 3 and Pinesy, and the original files in `original/`. Those of `next/` test the build in `build/release`, or in `build/debug` with `BARBARIAN_BUILD=debug`.

| Variable | What it is |
|---|---|
| `BARBARIAN_ROMS` | the folder that has MAME's `spectrum` ROM set |
| `PINESY_HARNESS` | the folder of pinesy-harness |
| `PINESY_HARNESS_IMAGES` | a folder for the copies of the SD card |
| `PINESY` | the emulator, when it is not in `/Applications` |

| Test | What it does |
|---|---|
| `rules/rules.py` | runs the rules of `src/play` on this computer beside the original in MAME's Spectrum, with the same controls and random numbers. The whole state must be the same in every pass, and the time close |
| `next/next.py` | runs the program on the Next beside the same rules: the state in every pass, the frames that each pass takes, and new pictures for each frame |
| `next/pictures.py` | compares the arena on the screen, pixel by pixel, with a picture made here from `art/` and the state. Needs Pillow, and `art/` from `tools/art/all.sh` |
| `next/sounds.py` | compares each change of the speaker with the original's: the tune and the sounds of a fight |
| `next/start.py` | the start-up without the original files: the error with no WiFi module, and a real download |
| `next/look.py` | no test: runs the game with keys, pokes and snapshots, to look at something |

Each takes the names of cases, or runs all of them. `BARBARIAN_HZ=60` runs `next.py` at 60 Hz.

A new table of times in `src/play/cost.h` needs `rules.py`. A change in `src/view` needs `pictures.py`, and one in `src/game/sound.asm` or `tune.asm` needs `sounds.py`.
