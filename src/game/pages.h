/* The game's 8K pages and 16K banks. src/spooge.h has those of the start-up, and
 * gfx/pictures.json those of the original and its pictures. What is in neither is free.
 *
 * 48 to 53   the part that is played: 0x4000 to 0xFFFF of its tape
 * 54 to 73   the blocks of the figures, only at the start. Then 54 to 59 have the
 *            frame while a part is chosen, 60 the characters, balls, star and snakes,
 *            61 to 69 the two arenas of the part
 */
#ifndef PAGES_H
#define PAGES_H

#define BANK_PLAY       16      /* pages 32, 33: the rules, the menus */
#define BANK_VIEW       17      /* pages 34, 35: the drawing */

#define PAGE_BLOCKS     54
#define PAGE_TILES      74      /* to 89: tiles of 16 x 16 for the sprites, 128 bytes each */
#define TILE_PAGES      16
#define PAGE_INDEX      31      /* the tiles of each block */
#define PAGE_MUSIC      30      /* 0x8000 to 0x9FFF of part 1: the tune's tables */

#define PAGE_ORIGINAL   48
#define PAGE_TABLES     51      /* 0xA000. It is at 0x6000 during the game */
#define PAGE_LATE       52      /* 0xC000 */

#endif
