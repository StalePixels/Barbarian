# The painting programs

They read the original's pixels from `original/` and paint them. The finished pictures are in `art/`, which git ignores because they have the original's shapes. They need Pillow and NumPy.

    PYTHON=python3 tools/art/all.sh    everything: header, table, pictures, palettes, masks, sheets

| Program | What it paints |
|---|---|
| `palette.py` | the palettes, as named ramps. It writes `src/view/ramps.h` |
| `figures.py` | nothing: it takes the blocks and poses from the tape, with what is transparent in them |
| `men.py` | the figures |
| `paint.py` | nothing: light, stones and shapes for the two below |
| `arenas.py` | the four arenas |
| `screens.py` | the title screen, the frame, the snakes' heads, characters, balls and the star |
| `sheet.py` | sheets of whole poses in `build/art/` |

## Figures

A figure is painted as a whole pose and cut into blocks after that. Several poses share a block, and the first pose that has it decides its colours.

`PARTS` in `men.py` has regions for each pose, in pixels of the pose: hair, cloth, boots, steel. All else is skin. The original's dark and light pixels give the tone. A dark pixel at the outside is the outline.

The original draws rectangles in the colour of the background round some limbs. `outside` in `figures.py` finds them, and they are transparent. It goes through light pixels from the edge, two by two, so that a gap of one pixel in an outline is closed.

Blocks of the second set that look to the left on the tape are painted that way. The program turns them.

## Palettes

`sprites` has slices of 16 colours with the same materials in the same places, one for each kind of figure. The program adds 16 to the blocks of the first slice for player 2. Index 3 of each slice is transparent.

`common` is for Layer 2: ramps of 8 colours, dark to light, and one ramp for each ink of the Spectrum for texts, a colour for each row of a letter. The left snake has the ramp `snake1` in part 1 and `snake3` in part 2. `loading` is only for the title screen.

The characters are painted in index 28, which has the opposite bits of 227. So their mask is one byte again and again, and shows no letter.
