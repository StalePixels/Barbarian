# Barbarian

A NEX program for the ZX Spectrum Next, written in C for z88dk with zsdcc. It uses
the framework at `lib/gitinit2gameshit` (the `sp_` functions).

## Where to read

- The framework's `README.md`, then `docs/tools.md` and `docs/getting-started.md`.
- One doc per library folder in the framework's `docs/`. Read a folder's doc
  before you call its functions: it gives each function's arguments, the MMU
  slots and registers it changes, the library functions it calls, and where it
  may be linked.

## How this project is built

- `Makefile` is the hand-written build. It includes `banks.mk`.
- `banks.mk` belongs to `sp.py`. Do not edit it; run `sp.py` to change it.
- `src/main.lst` lists the files compiled into main memory. Each bank has
  `src/<bank>/<bank>.lst`. Paths in a `.lst` are relative to the `.lst`.
  A line `@path.lst` takes in another list; `sp.py lib add` writes one for a
  library function with a list of its own (the framework's docs/tools.md).
- `make` builds `build/debug/Barbarian.nex`. `make release` builds `build/release/Barbarian.nex`,
  with zsdcc's slower, deeper register allocator search. Each type builds only
  what changed in its own folder: change type without `make clean`.

## Use sp.py, not hand edits

`sp.py` is `lib/gitinit2gameshit/tools/sp.py`. Run it from this directory.

- `sp.py bank add NAME NUMBER` makes a 16K bank and adds it to `banks.mk`.
  `sp.py bank add NAME PAGE --page` makes an 8K page instead.
- `sp.py bank list` shows main memory and the banks, with their files.
- `sp.py lib add FUNCTION BANK` adds a library function, and every library
  function it calls, to a list. `BANK` is a bank name, a bank number, a page
  name, or `main`. Read its warnings: they quote the doc rules about where the
  function may be linked.
- `sp.py core set VERSION` states the core version the project requires, for
  example 3.03.03. A framework folder that needs a newer core stops the build.
- `sp.py check` compiles every framework file.
- `sp.py size` lists the bytes that each bank and page uses and has free, after
  a build. With a bank or page name, or `main`, it lists what is in it.
- `sp.py trk compile SONG.spm --out FILE` compiles a song for the music player,
  the framework's `tracker` folder (`docs/tracker.md`).

Your own `.c` files go in the `.lst` of the bank, or of main memory, where they
belong. Code in a bank runs at 0xC000; call it from main memory with `sp_far16`
or `sp_far16_ptr`. Code in a page runs at 0xC000 too; call it with `sp_far8` or
`sp_far8_ptr` (see the framework's `docs/mem.md`).

## The original game

The program reads its graphics and data from the original files on the SD card.

**Nothing of the original goes into git, the NEX or a release zip**: no code, no
data, no picture made from it. `.gitignore` covers the original files and the
finished PNGs. Masks and palettes are tracked.

- `game.cfg` has the original files, their size and CRC32, the server, the
  start-up screen's text and colours, and the place of the loading screen.
  `tools/config.py` checks it and writes `src/config.h`.
- A `.z80` file is unpacked to RAM at start-up, from its `page` in `game.cfg` on.
  A place in it is a place in the unpacked memory, in every table, tool and call.
  `tools/originals.py` gives the tools those bytes.
- `src/spooge.h` has the memory plan, the results and the start-up.
- `src/disk/disk.h` is the interface for the game: load a group of pictures and
  its data, load a palette, find a picture, read any bytes of an original file.
- `gfx/pictures.json` has the tables of the pictures and the data.
  `tools/pack.py` writes `src/disk/pics.h` and `src/disk/regions.h` from it.
  `gfx/README.md` describes the tables, the masks and `tools/masks.py`.
- `gfx/own/` has data of our own, for `own_load`. `make` writes the numbers of its files in
  `src/disk/own.h`.
- `spooge.py lib add` of SPO/OGE adds library functions: the original's memory, `own_load`,
  file calls without the ROM, the original's time, a menu before the game and a text reader. SPO/OGE's `docs/library.md` describes
  them, and the tools `dis.py`, `z80.h` and `leaks.py`.
- `spooge.mk` has the build rules for all of these. The `Makefile` includes it.

Do not edit `src/config.h`, `src/disk/pics.h`, `src/disk/regions.h` or `src/disk/own.h`:
`make` writes them. A change to the tables can change the numbers in them.

The pages `boot` (40) and `disk` (41) run at 0xC000. Main memory calls them with
`sp_far8` and `sp_far8_ptr`, and a request or a file name for them is in main
memory. The start-up runs with interrupts off. `src/boot/net.lst` has the
network functions, and `make` leaves it out when no file has an `nbn_path`.

RAM from page 48 up is the game's. `gfx/pictures.json` gives out the pages that
the original's data and pictures use, and `game.cfg` those of a `.z80`.
`src/spooge.h` has the ones below.

## How the game works

`docs/map.md` has the original's data and rules. Read it before you change `src/play/`.

### Files

| Path | What it is |
|---|---|
| `src/main.c`, `src/game/load.c` | start-up, and what comes from the card: figures once, then the frame and two arenas for each choice of a part |
| `src/game/machine.c`, `sound.asm`, `tune.asm` | main memory: clock, interrupts, keys, speaker, tune, and `view()`, the way to the drawing |
| `src/game/shared.c` | the state of the rules, in main memory |
| `src/play/` | bank 16. `rules.c` is a fight, `flow.c` the choice of the part, the menus and the main loop. `cost.h` has the times of the original's drawing |
| `src/view/` | bank 17. `view.c` is Layer 2 and the sprites, `tiles.asm` the sprite ports. `ramps.h` is written by `tools/art/palette.py` |
| `src/game/pages.h` | the page plan of the game |

### The two parts

One program plays both. `part` is 1 or 2, and `shift` is what the tables of part 2 are lower by: the macro `S()` in `rules.c` takes it off. What differs in the rules asks for `part`. Only the part that is played is in RAM, and its 8K of tables from 0xA000 is at 0x6000 during the game. `TB`, `TW` and `TABLE` take the original's addresses.

### Time

A pass of the rules takes the frames that the original needs. The rules add up `cost`, the drawing time of the original, in units of 64 T-states, and `flow.c` rounds it up to whole frames together with the time of the sounds. `time_frames` lets them go by and calls `V_MOVE` in each. At 60 Hz every fifth frame counts twice.

### Drawing

The rules never draw. `pass_draw` fills `scene`, in the order of the original, and `V_SCENE` shows it at the start of a frame. Each block of 24 x 21 is up to four sprite tiles of 16 x 16 with 16 colours. All tiles are made once, at the start (`V_CUT`), and a new scene sends the tiles that it needs to pattern RAM. The last thing in the scene has the lowest sprite numbers and is on top. Sprite 0 is the star.

The rules move figures by whole columns, in every second pass. The view lets a figure slide to its new column in the time until the next step. In the walking poses the body keeps its place in the column, so this is smooth. A change of direction or a long jump is not a slide.

### Sound

The rules ask for a sound by its number. `sound_tone` puts the waits in a ring, and an interrupt of CTC channel 0 changes the speaker after each. Waits that are too short for an interrupt are counted inside of it. The tune runs in a loop at 3.5 MHz with the interrupts off, as in the original, and stops for a key.

### Random numbers

`rnd32` takes the place of the original's R register. `rnd_start` sets it from the time that the player took in the menu.

### Not in the original

- The choice of the part, and SPACE in the menu, which goes back to it.
- The windows of the balcony get the sky when the wizard comes down.
- Limbs have no rectangle of background colour round them.

### Rules for a change

- Change the rules only to be closer to the original. `test/rules/rules.py` must stay equal in every pass.
- An array in a bank has a pointer with its name, and code uses the pointer. The comments say why.
- A text for `V_TEXT` is in main memory or in the tables, because the drawing cannot see bank 16.
- `tools/map/pictures.py` writes `gfx/pictures.json` and `tools/map/items.py` writes `map.json`: change the programs, not the files.
