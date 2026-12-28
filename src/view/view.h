/* Bank view: Layer 2 and the sprites. Call view(what, n) of main memory. */
#ifndef VIEW_H
#define VIEW_H

#include <stdint.h>

enum {
    V_CUT,          /* the blocks of the figures into tiles. Once */
    V_START,        /* the sprites and the layers. Once, after the characters are loaded */
    V_FRAME,        /* the frame of a part, from its pages */
    V_WIPE,         /* row n of the screen black, 7 to 23, between the snakes */
    V_ARENA,        /* row n of the arena, 0 to 16 */
    V_TEXT,         /* the text in view_text */
    V_BALLS,        /* n: player, and 256 times three balls of 2 bits */
    V_SNAKES,       /* the heads */
    V_NUMBERS,      /* points, and time or level */
    V_WINDOWS,      /* the wizard and the princess leave their windows */
    V_SCENE,        /* the scene of the rules */
    V_STAR,
    V_MOVE,         /* the next step between two scenes */
    V_NOTHING       /* no sprites */
};

typedef struct {
    const char *text;           /* in main memory or in the tables at 0x6000 */
    uint8_t col, row, ink;      /* ink 0 is black */
} view_text_t;
extern view_text_t view_text;
extern char text_room[27];      /* for a text of the game's own */

typedef struct {
    uint8_t what;
    uint16_t n;
} view_t;
extern uint8_t lost;            /* tiles that found no sprite: for a test */
void *view_entry(void *p);

#endif
