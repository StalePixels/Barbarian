/* Layer 2 has the frame, the arena and the texts. All that moves is on sprites.
 *
 * The screen is written through MMU2, and what is drawn is read through MMU3. The
 * interrupts need neither. */
#include <stdint.h>
#include <string.h>
#include <arch/zxn.h>
#include <z80.h>

#include "mem/mem.h"
#include "sprite/sprite.h"
#include "spooge.h"
#include "play/rules.h"
#include "game/machine.h"
#include "game/pages.h"
#include "ramps.h"
#include "view.h"

#define TO ((uint8_t *)0x4000)
#define FROM ((uint8_t *)0x6000)
#define RAMP_NUMBERS (RAMP_TEXT + 32)    /* the ink of the numbers, 5 */

/* Room for the functions here. Each uses it only until it returns.
 * WORKAROUND(z88dk bank-array-integer-range): the plain form is a static array in each
 * function. z80asm warns when code takes the high byte of the address of an array in a bank. */
static uint8_t room_body[24 * 21 + 128];
static uint8_t *const room = room_body;

/* --- Layer 2 ---------------------------------------------------------------*/

/* Line y of the screen, in MMU2. */
static uint8_t *line(uint8_t y)
{
    ZXN_WRITE_MMU2(SPO_PAGE_L2 + (y >> 5));
    return TO + ((uint16_t)(y & 31) << 8);
}

/* The place of a picture, in MMU3. */
static uint8_t *picture(uint16_t n)
{
    const pic_t *p = (const pic_t *)FROM + n;
    uint8_t *at;

    ZXN_WRITE_MMU3(SPO_PAGE_PICS);
    at = FROM + p->off;
    ZXN_WRITE_MMU3(p->page);
    return at;
}

/* The frame. The left snake has another colour in part 2. */
static void frame_draw(uint8_t n)
{
    uint8_t p, v, more = n == 2 ? RAMP_SNAKE3 - RAMP_SNAKE1 : 0;
    uint16_t k;
    const uint8_t *from;
    uint8_t *to;

    for (p = 0; p != 6; ++p) {
        ZXN_WRITE_MMU2(SPO_PAGE_L2 + p);
        ZXN_WRITE_MMU3(PAGE_BLOCKS + p);
        from = FROM;
        to = TO;
        for (k = 0x2000; k; --k) {
            v = *from++;
            if ((v & 0xF8) == RAMP_SNAKE1)
                v += more;
            *to++ = v;
        }
    }
    ZXN_NEXTREG(0x69, 0x80);    /* part_load has turned it off */
}

/* In a column at the side, only the snake stays. */
static void side_wipe(uint8_t *p)
{
    uint8_t k, v;

    for (k = 8; k; --k, ++p) {
        v = *p & 0xF8;
        if (v != RAMP_SNAKE1 && v != RAMP_SNAKE2 && v != RAMP_SNAKE3)
            *p = 0;
    }
}

static void nothing(void);

/* A row of characters black, and what the figures have there. The snakes bend into the
 * columns at the sides in some rows. */
static void row_wipe(uint8_t row)
{
    uint8_t y = row << 3, k, x = 16, w = 224, bend = row < 9 || (row > 10 && row < 14);
    uint8_t *to;

    if (row == 21)
        nothing();
    else if (row > 11 && row < 21)
        sp_spr_clip_set(16, 239, y + 8, 175);
    if (bend || row == 22)
        x = 24, w = 208;
    else if (row == 23)
        x = 40, w = 176;
    for (k = 8; k; --k, ++y) {
        to = line(y);
        memset(to + x, 0, w);
        if (bend) {
            side_wipe(to + 16);
            side_wipe(to + 232);
        }
    }
}

/* WORKAROUND(z88dk bank-array-integer-range): the plain form is the array itself, without the
 * pointer. z80asm warns when code takes the high byte of the address of an array in a bank. */
static const uint16_t arena_pics_body[4] = { PIC_THRONE_ROWS0, PIC_DUNGEON_ROWS0, PIC_DESERT_ROWS0, PIC_FOREST_ROWS0 };
static const uint16_t *const arena_pics = arena_pics_body;

/* Row 0 to 14 of the arena, 15 and 16 its front edge. */
static void arena_row(uint8_t row)
{
    uint16_t pic = arena_pics[(part - 1) * 2 + arena];
    uint8_t y = row << 3, k, strip, v;
    const uint8_t *from;
    uint8_t *to;

    if (row > 14) {
        from = picture(pic + 4) + ((uint16_t)(row - 15) << 11);
        for (k = 8; k; --k, ++y, from += 256) {
            to = line(56 + y) + 24;
            /* what is black here is the snakes' or black already */
            for (v = 0; v != 208; ++v, ++to)
                if (from[v + 24])
                    *to = from[v + 24];
        }
        return;
    }
    strip = 0xFF;
    from = 0;
    for (k = 8; k; --k, ++y) {
        v = y / 30;
        if (v != strip) {
            strip = v;
            from = picture(pic + v) + 224u * (uint8_t)(y - 30 * v);
        }
        memcpy(line(56 + y) + 16, from, 224);
        from += 224;
    }
}

/* A character of the original, row by row in a ramp of 8 colours, on `back`. */
static void glyph(uint8_t c, uint8_t col, uint8_t row, uint8_t ramp, uint8_t back)
{
    const uint8_t *from = picture(PIC_FONT_CHARS) + ((uint16_t)(uint8_t)(c - '0') << 6);
    uint8_t y = row << 3, n, k, v;
    uint8_t *to;

    for (n = 8; n; --n, ++y, ++ramp) {
        to = line(y) + (col << 3);
        for (k = 8; k; --k) {
            v = *from++;
            *to++ = v == PIC_TRANSPARENT ? back : ramp;
        }
    }
}

static void text_draw(void)
{
    char *const text = (char *)room;
    uint8_t n, col = view_text.col, ramp = RAMP_TEXT + ((view_text.ink - 1) << 3);
    char c;

    /* the text can be in the tables */
    for (n = 0; (text[n] = view_text.text[n]) != 0; ++n)
        ;
    for (n = 0; (c = text[n]) != 0; ++n, ++col)
        glyph(c == ' ' || !view_text.ink ? ':' : c, col, view_text.row, ramp, 0);
}

static char numbers_body[13];
static char *const numbers = numbers_body;        /* what the board shows */

static void number(uint8_t col, uint16_t v, uint8_t digits)
{
    static const uint16_t tens_body[5] = { 10000, 1000, 100, 10, 1 };
    static const uint16_t *const tens = tens_body;  /* WORKAROUND(z88dk bank-array-integer-range): the array itself */
    const uint16_t *t = tens + 5 - digits;
    uint8_t n = col - 9;
    char c;

    for (; digits; --digits, ++t, ++col, ++n) {
        for (c = '0'; v >= *t; v -= *t)
            ++c;
        if (numbers[n] != c) {
            numbers[n] = c;
            glyph(c, col, 5, (uint8_t)RAMP_NUMBERS, PLAQUE);
        }
    }
}

static void numbers_draw(void)
{
    number(9, score[0], 5);
    number(15, timer != 0xFF ? timer : level != 0xFF ? level : 0, 2);
    number(18, score[1], 5);
}

static void balls_draw(uint8_t who, uint8_t balls)
{
    uint8_t n, x = who ? 232 : 0, y, v;
    const uint8_t *from;

    for (n = 3; n; --n, x += 8, balls >>= 2) {
        v = balls & 3;
        from = picture(PIC_BALL_BALLS) + (v == 2 ? 64 : 0);
        for (y = 0; y != 8; ++y, from += 8)
            if (v)
                memcpy(line(y) + x, from, 8);
            else
                memset(line(y) + x, 0, 8);
    }
}

/* The steps of the snakes' heads: the table has the address of a picture for each. */
static uint8_t snake_shown_body[2];
static uint8_t *const snake_shown = snake_shown_body;

static void snakes_draw(void)
{
    uint8_t who, n, y, k, v, more;
    const uint8_t *from;
    uint8_t *to;

    for (who = 0; who != 2; ++who) {
        ZXN_WRITE_MMU3(PAGE_TABLES);
        n = (uint8_t)((TW(T_SNAKE - shift + (snake[who] << 1)) - 0x82C0) / 91);
        if (n == snake_shown[who])
            continue;
        snake_shown[who] = n;
        from = picture(PIC_SNAKE_HEAD0 + n);
        more = (part == 1 ? RAMP_SNAKE1 : RAMP_SNAKE3) - RAMP_SNAKE2;
        for (y = 8; y != 38; ++y) {
            to = line(y);
            if (who) {
                memcpy(to + 232, from, 24);
                from += 24;
                continue;
            }
            to += 24;
            for (k = 24; k; --k) {
                v = *from++;
                *--to = v ? v + more : 0;
            }
        }
    }
}

/* Sky where the two were. */
static void windows_draw(void)
{
    uint8_t y, tone;

    for (y = 72; y != 96; ++y) {
        tone = SKY + ((uint16_t)(y - 56) * 10 + 91) / 130;
        memset(line(y) + 80, tone, 32);
        memset(line(y) + 144, tone, 32);
    }
}

/* --- the figures -----------------------------------------------------------*/

/* A block of 24 x 21 is four tiles of 16 x 16 with 4 bits a pixel, less those that
 * are empty. Entry 4 * block + part in PAGE_INDEX. */
typedef struct {
    uint16_t tile;              /* NO_TILE, or its number from PAGE_TILES on */
    uint8_t slice;              /* of the palette */
    uint8_t left;               /* the block looks to the left on the tape */
} tile_t;
#define NO_TILE 0xFFFF
#define BLOCKS_MEN 253
#define BLOCKS 305

uint16_t tile_count;

/* The first byte of a block says whether it looks to the left on the tape. */
static uint8_t looks_left(uint16_t n)
{
    uint16_t at = (n < BLOCKS_MEN ? 0xC000 - 0x4000 + (n << 6) : 0x9D00 - 0x4000 + ((n - BLOCKS_MEN) << 6));

    ZXN_WRITE_MMU3(PAGE_ORIGINAL + (uint8_t)(at >> 13));
    return (FROM[at & 0x1FFF] & 0x40) != 0;
}

static void cut(void)
{
    uint8_t *const block = room, *const tile = room + 24 * 21;
    uint16_t n, count = 0;
    uint8_t part_, x, y, v, w, slice, used, *t;
    tile_t entry;
    const uint8_t *from;

    for (n = 0; n != BLOCKS; ++n) {
        memcpy(block, picture(PIC_MEN_B000 + n), 24 * 21);
        entry.left = looks_left(n);
        for (part_ = 0; part_ != 4; ++part_) {
            used = slice = 0;
            t = tile;
            for (y = 0; y != 16; ++y) {
                v = part_ & 2 ? y + 16 : y;
                from = block + 24u * v + (part_ & 1 ? 16 : 0);
                for (x = 0; x != 16; ++x) {
                    w = v > 20 || (part_ & 1 && x > 7) ? PIC_TRANSPARENT : *from++;
                    if (w != PIC_TRANSPARENT) {
                        used = 1;
                        slice = w & 0xF0;
                    }
                    if (x & 1)
                        *t++ |= w & 15;
                    else
                        *t = w << 4;
                }
            }
            entry.tile = NO_TILE;
            entry.slice = slice;
            if (used && count < TILE_PAGES * 64) {
                ZXN_WRITE_MMU3(PAGE_TILES + (uint8_t)(count >> 6));
                memcpy(FROM + ((uint16_t)((uint8_t)count & 63) << 7), tile, 128);
                entry.tile = count++;
            }
            ZXN_WRITE_MMU3(PAGE_INDEX);
            ((tile_t *)FROM)[(n << 2) + part_] = entry;
        }
    }
    tile_count = count;
}

void pattern_send(const uint8_t *tile) __z88dk_fastcall;
void sprites_send(uint16_t n);

#define MOST 127
#define STAR_PATTERN 127
uint8_t sprites_body[128 * 5];  /* what goes to the sprite port. Sprite 0 is the star */
static uint8_t *const sprites = sprites_body;
typedef struct {
    int16_t x;                  /* from its thing */
    uint8_t thing;
} place_t;
static place_t place_body[MOST + 1];
static place_t *const place = place_body;
static uint8_t made, had;       /* sprites, with the star */

/* What slides: the three figures, and the head or bolt with its shadow. */
#define THINGS 4
typedef struct {
    int16_t x, to_x;            /* pixels */
    int16_t y, to_y;
    uint8_t left;               /* frames until it is there */
    uint8_t dir, here, was_here;
} thing_t;
thing_t things_body[THINGS];    /* a test reads it */
static thing_t *const things = things_body;
static uint8_t between;         /* frames since the last scene */
static uint8_t last_gap;

/* The two passes from one step of the figures to the next, or the one of a head. */
static void thing_to(uint8_t n, int16_t x, int16_t y, uint8_t dir, uint8_t gap)
{
    int16_t d;

    things[n].here = 1;
    if (things[n].to_x == x && things[n].to_y == y && things[n].was_here && things[n].dir == dir)
        return;
    d = x - things[n].to_x;
    things[n].to_x = x;
    things[n].to_y = y;
    if (!things[n].was_here || things[n].dir != dir || d > 40 || d < -40) {
        things[n].x = x;
        things[n].y = y;
        things[n].left = 0;
    } else {
        things[n].left = gap;
    }
    things[n].dir = dir;
}

static uint8_t next_pattern;

/* A block: its tiles get the next sprites. x and y are from its thing. */
static void block_make(uint16_t n, uint8_t thing, int16_t x, uint8_t y, uint8_t dir, uint8_t second)
{
    tile_t *const four = (tile_t *)(room + 64);
    uint8_t k, *s;
    int16_t ax;

    ZXN_WRITE_MMU3(PAGE_INDEX);
    memcpy(four, FROM + (n << 4), 4 * sizeof(tile_t));
    dir ^= four[0].left;        /* turned round, or as it is */
    for (k = 0; k != 4; ++k) {
        if (four[k].tile == NO_TILE)
            continue;
        if (made > MOST) {
            ++lost;
            continue;
        }
        ZXN_WRITE_MMU3(PAGE_TILES + (uint8_t)(four[k].tile >> 6));
        pattern_send(FROM + ((uint16_t)((uint8_t)four[k].tile & 63) << 7));
        s = sprites + made * 5u;
        ax = k & 1 ? 16 : 0;
        if (dir)
            ax = 8 - ax;
        place[made].x = x + ax;
        place[made].thing = thing;
        s[1] = 32 + 92 + y + (k & 2 ? 16 : 0);
        s[2] = (four[k].slice + (second && !four[k].slice ? 0x10 : 0)) | (dir ? 0x08 : 0);
        s[3] = 0xC0 | (next_pattern >> 1);
        s[4] = 0x80 | (next_pattern & 1 ? 0x40 : 0);
        ++next_pattern;
        ++made;
    }
}

static void pose_make(uint8_t pose, uint8_t who, uint8_t dir)
{
    uint8_t *const blocks = room;
    const uint8_t *p, *layout;
    uint8_t n, c;

    ZXN_WRITE_MMU3(PAGE_TABLES);
    p = TABLE(TW(T_POSES + ((uint16_t)pose << 1)));
    layout = TABLE(T_LAYOUTS + *p++);
    for (n = 0; n != 12; ++n, ++layout)
        blocks[n] = *layout == 0xFF ? 0 : p[*layout] + 1;
    for (n = 0; n != 12; ++n) {
        if (!blocks[n])
            continue;
        c = n % 3;
        block_make((who == 2 ? BLOCKS_MEN : 0) + (uint16_t)(uint8_t)(blocks[n] - 1), who, (dir ? 2 - c : c) * 24, n / 3 * 21, dir, who == 1);
    }
}

static void put_all(void)
{
    uint8_t n, *s = sprites + 5, t;
    int16_t x;

    for (n = 1; n != made; ++n, s += 5) {
        t = place[n].thing;
        x = things[t].x + place[n].x + 32;
        s[0] = (uint8_t)x;
        s[2] = (s[2] & 0xFE) | ((uint8_t)(x >> 8) & 1);
        s[3] = x < 0 || x > 320 ? s[3] & 0x7F : s[3] | 0x80;
    }
    /* sprites that the last picture had */
    for (; n < had; ++n, s += 5)
        s[3] = 0x40;
    sprites_send(made > had ? made : had);
    had = made;
}

/* The scene of the rules. The last thing is on top, so it gets the first sprites. */
static void scene_make(void)
{
    uint8_t n, k, thing, gap = between + last_gap;
    item_t *s;

    if (between > 12 || gap > 24 || !gap)
        gap = 9;
    last_gap = between;
    for (n = 0; n != THINGS; ++n) {
        things[n].was_here = things[n].here;
        things[n].here = 0;
    }
    for (n = 0, s = scene; n != scene_n; ++n, ++s) {
        if (s->kind <= S_POSE3)
            thing_to(s->kind, (int16_t)s->x << 3, 0, s->dir, gap);
        else if (s->kind == S_BLOCK && s->y != 63)
            thing_to(3, (int16_t)s->x << 3, s->y, 0, last_gap ? last_gap : 4);
    }
    between = 0;
    z80_outp(0x303B, 0);        /* the first pattern */
    next_pattern = 0;
    made = 1;
    for (n = scene_n; n; --n) {
        s = scene + n - 1;
        if (s->kind <= S_POSE3) {
            pose_make(s->n, s->kind, s->dir);
        } else if (s->kind == S_FACE) {
            k = (s->x - P2->x) & 31;
            block_make(BLOCKS_MEN + (uint16_t)s->n, 1, (int16_t)k << 3, s->y, s->dir, 0);
        } else {
            thing = 3;
            block_make(BLOCKS_MEN + (uint16_t)s->n, thing, 0, s->y, s->dir, P2->pose == 0x11);
        }
    }
    /* a flying thing goes up and down in steps with its picture */
    sprites[3] = 0x40;          /* no star */
    put_all();
}

static void move(void)
{
    uint8_t n, any = 0;
    int16_t d;

    if (between != 0xFF)
        ++between;
    for (n = 0; n != THINGS; ++n) {
        if (!things[n].left)
            continue;
        any = 1;
        d = things[n].to_x - things[n].x;
        if (d < 0)
            things[n].x -= (uint8_t)(-d) / things[n].left;
        else
            things[n].x += (uint8_t)d / things[n].left;
        if (!--things[n].left)
            things[n].x = things[n].to_x;
    }
    if (any)
        put_all();
}

/* Where a blow lands, until the next picture. */
static void star_show(void)
{
    uint8_t row = (uint8_t)(star_at >> 5), col = (uint8_t)star_at & 31;

    sprites[0] = 32 + (col << 3);
    sprites[1] = 32 + (row << 3);
    sprites[2] = 0x50 | (col > 27 ? 1 : 0);
    sprites[3] = 0xC0 | (STAR_PATTERN >> 1);
    sprites[4] = 0xC0;
    sprites_send(1);
}

static void start(void)
{
    uint8_t *const tile = room;
    const uint8_t *from = picture(PIC_STAR_STAR);
    uint8_t x, y;

    memset(tile, 0x33, 128);
    for (y = 0; y != 8; ++y)
        for (x = 0; x != 8; x += 2, from += 2)
            tile[(y << 3) + (x >> 1)] = from[0] << 4 | (from[1] & 15);
    z80_outp(0x303B, 0x80 | (STAR_PATTERN >> 1));
    pattern_send(tile);
    sp_spr_hide_all(0, 0);
    sp_spr_transparency_set(PIC_TRANSPARENT);
    sp_spr_clip_set(16, 239, 96, 175);
    sp_spr_layers_set(RSLS_SPRITES_VISIBLE | RSLS_LAYER_PRIORITY_SLU | 0x40);
}

static void nothing(void)
{
    uint8_t n;

    for (n = 0; n != THINGS; ++n)
        things[n].here = things[n].left = 0;
    made = 1;
    sprites[3] = 0x40;
    put_all();
    sp_spr_clip_set(16, 239, 96, 175);
}

void *view_entry(void *p)
{
    view_t *v = p;
    uint8_t n = (uint8_t)v->n, old2 = ZXN_READ_MMU2(), old3 = ZXN_READ_MMU3();

    switch (v->what) {
    case V_CUT:
        cut();
        break;
    case V_START:
        start();
        break;
    case V_FRAME:
        frame_draw(n);
        for (n = 0; n != sizeof numbers_body; ++n)
            numbers[n] = 0;
        snake_shown[0] = snake_shown[1] = 0;
        break;
    case V_WIPE:
        row_wipe(n);
        break;
    case V_ARENA:
        arena_row(n);
        break;
    case V_TEXT:
        text_draw();
        break;
    case V_BALLS:
        balls_draw(n, (uint8_t)(v->n >> 8));
        break;
    case V_SNAKES:
        snakes_draw();
        break;
    case V_NUMBERS:
        numbers_draw();
        break;
    case V_WINDOWS:
        windows_draw();
        break;
    case V_SCENE:
        scene_make();
        break;
    case V_STAR:
        star_show();
        break;
    case V_MOVE:
        move();
        break;
    case V_NOTHING:
        nothing();
        break;
    }
    ZXN_WRITE_MMU2(old2);
    ZXN_WRITE_MMU3(old3);
    return 0;
}
