/* The choice of a part, its menus, and the turn of the main loop. */
#include <stdint.h>

#include "play/rules.h"
#include "play/flow.h"
#include "view/view.h"
#include "game/machine.h"

/* --- texts -----------------------------------------------------------------*/

/* The texts of the original are a table of addresses, and lists of numbers that end
 * with 0xFF. */
#define T_TEXTS     (part == 1 ? 0xBE8F : 0xBE61)
#define TEXT_START  25          /* what the first line of the menu says after a choice */
#define TEXT_DEMO   28
#define TEXT_VERSION 19
#define TEXT_NUMBER1 1          /* "1:", and "2:" is the next */

/* A menu is lists of texts on the tape, one for each line, one after the other. */
#define L_MAIN      (part == 1 ? 0xBEC9 : 0xBE9B)
#define L_ONE       (part == 1 ? 0xBED3 : 0xBEA9)
#define L_KEYS      (part == 1 ? 0xBEDE : 0xBEB4)
#define L_TWO       0xBED6          /* part 2 only */
#define END 0xFF

typedef struct {
    uint8_t row, col, ink;
} menu_line_t;

/* Where the lines of every menu are. A menu without a title starts at the second. */
static const menu_line_t places_body[] = {
    { 10, 5, 7 }, { 12, 6, 6 }, { 13, 6, 5 }, { 14, 6, 4 }, { 15, 6, 3 }, { 16, 6, 4 }, { 17, 6, 5 }, { 18, 6, 6 }
};
/* WORKAROUND(z88dk bank-array-integer-range): the plain form is the array itself */
static const menu_line_t *const places = places_body;

static uint8_t started, player_n, asks_keys;

/* The words of a list, one after the other. */
static void list_draw(uint8_t row, uint8_t col, uint8_t ink, const uint8_t *list)
{
    uint8_t n;
    const uint8_t *s;

    view_text.row = row;
    view_text.col = col;
    view_text.ink = ink;
    for (; (n = *list) != END; ++list) {
        if (n == TEXT_DEMO && started)
            n = TEXT_START;
        else if (n == TEXT_NUMBER1 && asks_keys)
            n += player_n;
        s = TABLE(TW(T_TEXTS + (n << 1)));
        view_text.text = (const char *)s;
        view(V_TEXT, 0);
        while (*s++)
            ++view_text.col;
    }
}

#define LINES 8
/* WORKAROUND(z88dk bank-array-integer-range): the plain form is the array itself, without the
 * pointer. z80asm warns when code takes the high byte of the address of an array in a bank. */
static uint8_t lines_body[LINES][3];
static uint8_t (*const lines)[3] = lines_body;         /* row, column, ink: what is on the screen */
static const uint8_t *lists_body[LINES];
static const uint8_t **const lists = lists_body;
static uint8_t line_count;

static void menu_step(uint8_t n)
{
    uint8_t k, ink;

    for (k = 0; k != line_count; ++k) {
        ink = lines[k][2];
        if (!ink)
            continue;
        list_draw(lines[k][0], lines[k][1], ink < n ? ink : n, lists[k]);
    }
}

/* A menu comes: each line goes through the colours of the Spectrum up to its own. */
static void menu_show(uint16_t list, uint8_t first, uint8_t count)
{
    const menu_line_t *m = places + first;
    const uint8_t *p = TABLE(list);
    uint8_t n;

    line_count = count;
    asks_keys = count == LINES;
    for (n = 0; n != count; ++n, ++m) {
        lines[n][0] = m->row;
        lines[n][1] = m->col;
        lines[n][2] = m->ink;
        lists[n] = p;
        while (*p++ != END)
            ;
    }
    if (asks_keys) {
        /* the keys for a pause and to stop are asked once */
        if (keys[KEYS_PAUSE])
            lines[6][2] = 0;
        if (keys[KEYS_QUIT])
            lines[7][2] = 0;
    }
}

static void menu_in(void)
{
    uint8_t n;

    for (n = 1; n != 8; ++n) {
        wait_long();
        menu_step(n);
    }
}

/* It goes again, and the screen is black at once. */
static void menu_out(void)
{
    uint8_t n, k, ink;

    for (n = 7; n; --n) {
        for (k = 0; k != line_count; ++k) {
            ink = lines[k][2];
            if (ink) {
                --lines[k][2];
                list_draw(lines[k][0], lines[k][1], lines[k][2], lists[k]);
            }
        }
        wait_long();
    }
    for (n = 7; n != 22; ++n)
        view(V_WIPE, n);
    line_count = 0;
}

static void screen_wipe(void)
{
    uint8_t n;

    for (n = 7; n != 24; ++n) {
        view(V_WIPE, n);
        wait_long();
    }
}

/* Waits for one of the first `count` keys 1, 2, 3, 4. */
static uint8_t number_key(uint8_t count)
{
    uint8_t n;

    for (;;) {
        for (n = 0; n != count; ++n)
            if (key_down(0x24 - (n << 3)))
                return n + 1;
        time_wait(1092);
    }
}

/* --- the menus of a part ---------------------------------------------------*/

static void key_ask(uint8_t row, uint8_t ink, uint8_t *key)
{
    char *const c = text_room;
    uint8_t k;

    view_text.row = row;
    view_text.col = 22;
    view_text.ink = ink;
    view_text.text = c;
    c[0] = '?';
    c[1] = 0;
    view(V_TEXT, 0);
    do {
        wait_long();
        k = key_scan();
    } while (k == KEY_NONE);
    *key = k;
    c[0] = TB(0xB9AA - shift + k);
    view(V_TEXT, 0);
    sound(SND_BODY);
    time_wait(sound_time);
    sound_time = 0;
    wait_long();
    wait_long();
}

/* Asks for the keys of player 1 or 2. */
static void keys_ask(uint8_t player, uint8_t out)
{
    uint8_t *k = keys + (player == 1 ? 0 : 7), n;

    if (player == 1) {
        keys[KEYS_PAUSE] = keys[KEYS_QUIT] = 0;
        P1->ctl = 1;
    } else {
        P2->ctl = 2;
    }
    player_n = player - 1;
    menu_out();
    menu_show(L_KEYS, 0, LINES);
    menu_in();
    for (n = 0; n != 5; ++n)
        key_ask(12 + n, places[n + 1].ink, k + n);
    for (n = 0; n != 2; ++n)
        if (!keys[KEYS_PAUSE + n])
            key_ask(17 + n, 5 + n, keys + KEYS_PAUSE + n);
    for (n = 14; n; --n)
        wait_long();
    if (out)
        menu_out();
}

static void one_player(void)
{
    started = 1;
    p1_hurt = 1;
    timer = 0xFF;
    P1->ctl &= 0x7F;
    P2->ctl |= 0x80;
    menu_out();
    menu_show(L_ONE, 1, 3);
    menu_in();
    switch (number_key(3)) {
    case 1:
        P1->ctl = 3;
        menu_out();
        break;
    case 2:
        P1->ctl = 5;
        menu_out();
        break;
    default:
        P2->ctl |= 0x80;
        keys_ask(1, 1);
    }
}

static void two_players(void)
{
    uint8_t n;

    started = 1;
    p1_hurt = 1;
    timer = 0x5A;
    P1->ctl &= 0x7F;
    P2->ctl &= 0x7F;
    menu_out();
    menu_show(L_TWO, 0, 5);
    menu_in();
    n = number_key(4);
    if (n == 1) {
        P1->ctl = 3;
        P2->ctl = 4;
        menu_out();
        return;
    }
    keys[KEYS_PAUSE] = keys[KEYS_QUIT] = 0;
    if (n == 2)
        P1->ctl = 3;
    else if (n == 3)
        P1->ctl = 5;
    else
        keys_ask(1, 0);
    keys_ask(2, 1);
}

/* Returns 0 when the player wants the other part. */
static uint8_t menu(void)
{
    static const uint8_t version[2] = { TEXT_VERSION, END };

    screen_wipe();
    for (;;) {
        menu_show(L_MAIN, 0, part == 1 ? 3 : 4);
        menu_in();
        for (;;) {
            tune();
            if (key_down(0x23)) {
                menu_out();
                return 1;
            }
            if (key_down(0x24)) {
                one_player();
                break;
            }
            if (part == 2 && key_down(0x1C)) {
                two_players();
                break;
            }
            if (part == 2 && key_down(0x14))
                list_draw(10, 5, 7, version);
            if (key_down(KEY_SPACE)) {
                menu_out();
                return 0;
            }
        }
    }
}

/* --- the game --------------------------------------------------------------*/

static void arena_draw(void)
{
    uint8_t n;

    for (n = 0; n != 17; ++n) {
        view(V_ARENA, n);
        wait_long();
    }
}

/* From the menu to the end of the game. */
static void game(void)
{
    uint8_t why;
    uint16_t t;

    rnd_start();
    score[0] = score[1] = 0;
    view(V_NUMBERS, 0);
    if (timer != 0xFF)
        timer = 0x65;
    for (;;) {
        view(V_NOTHING, 0);
        arena_draw();
        fight_start();
        sound_time = 0;
        do {
            why = pass_draw();
            if (why == TO_MENU) {
                time_wait(sound_time);
                sound_time = 0;
                game_over();
                view(V_SNAKES, 0);
                return;
            }
            if (why == NEXT_FIGHT)
                break;
            /* the original waits for the next frame after its work */
            t = cost + sound_time;
            sound_time = 0;
            for (why = 1; t > 1092; t -= 1092)
                ++why;
            view(V_SNAKES, 0);
            time_frames(why);
            view(V_SCENE, 0);
            clock_tick();
            ++passes;           /* here a test reads the state */
            pass_after();
            if (star_on)
                view(V_STAR, 0);
            view(V_NUMBERS, 0);
            if (key_down(keys[KEYS_QUIT])) {
                game_over();
                view(V_SNAKES, 0);
                return;
            }
            if (key_down(keys[KEYS_PAUSE])) {
                sound(SND_BODY);
                time_wait(sound_time);
                sound_time = 0;
                wait_long();
                while (!key_down(keys[KEYS_PAUSE]))
                    time_wait(1092);
            }
        } while (timer);
        next_fight();
    }
}

/* --- the two parts ---------------------------------------------------------*/

static void line_text(uint8_t row, uint8_t col, uint8_t ink, const char *text)
{
    char *p = text_room;        /* the drawing cannot see this bank */

    while ((*p++ = *text++) != 0)
        ;
    view_text.row = row;
    view_text.col = col;
    view_text.ink = ink;
    view_text.text = text_room;
    view(V_TEXT, 0);
}

static uint8_t part_ask(void)
{
    uint8_t n;

    for (n = 1; n != 8; ++n) {
        wait_long();
        line_text(10, 5, n, "SELECT PART");
        if (n < 7)
            line_text(12, 6, n, "1 PART ONE");
        if (n < 6)
            line_text(13, 6, n, "2 PART TWO");
        if (n < 5)
            line_text(16, 6, n, "SPACE IN THE MENU");
        if (n < 5)
            line_text(17, 6, n, "RETURNS HERE");
    }
    n = number_key(2);
    while (key_scan() != KEY_NONE)
        time_wait(1092);
    screen_wipe();
    return n;
}

void *game_run(void)
{
    uint8_t n;

    part_load(1);
    machine_on();
    for (;;) {
        n = part_ask();
        part_load(n);
        rules_reset();
        started = 0;
        while (menu()) {
            level = 0xFF;
            game();
        }
    }
}
