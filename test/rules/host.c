/* The rules of src/play on this computer, for rules.py.
 *
 *   host TAPE PART PASSES SETUP [KEYS [POKES]]
 *
 * The arguments are as in original.lua, and so is a line of the output. The time
 * is a number of frames of 1/50 s. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "play/rules.h"

uint8_t tables[0x2000];
static unsigned seed;
static const char *keys = "", *pokes = "";
static unsigned down[2];
static unsigned long sound_time;        /* in T-states */

static void begin(long p)
{
    long at;
    unsigned a, b;
    int n;
    const char *s;

    for (s = keys; sscanf(s, " %ld:%x,%x%n", &at, &a, &b, &n) == 3; s += n)
        if (at == p)
            down[0] = a, down[1] = b;
    for (s = pokes; sscanf(s, " %ld:%x=%x%n", &at, &a, &b, &n) == 3; s += n)
        if (at == p) {
            if (a >= 0xB559 && a < 0xB574) {
                man_t *m = man + (a - 0xB559) / 9;
                switch ((a - 0xB559) % 9) {
                case 0: m->ctl = b; break;
                case 3: m->x = b; break;
                case 7: m->energy = b; break;
                default: exit(9);
                }
            } else if (a == 0xB70E) {
                timer = b;
            } else {
                exit(9);
            }
        }
}

uint8_t rnd32(void)
{
    if (getenv("BARBARIAN_NEXT")) {     /* as src/game/machine.c */
        uint16_t n = seed;
        n ^= n << 7;
        n ^= n >> 9;
        n ^= n << 8;
        return (seed = n) & 31;
    }
    seed = (seed * 75u + 74) % 65537;
    return seed & 31;
}

uint8_t controls(uint8_t kind) { return down[kind == 5 ? 0 : 1]; }

static uint16_t list_at(uint8_t n)
{
    static const uint16_t at[2][8] = {
        { 0, 0xBC6A, 0xBC7E, 0xBC88, 0xBC54, 0xBCA7, 0xBCB1, 0 },
        { 0, 0xBC48, 0xBC34, 0xBC52, 0xBC1E, 0xBC71, 0xBC7B, 0xBC85 } };
    return at[part - 1][n];
}

void sound(uint8_t n)
{
    const uint8_t *p = TABLE(list_at(n));
    if (part == 1 && n == SND_CLASH) p = TABLE(0xBC7E);
    for (; *p; ++p)
        sound_time += 165 + 50 * *p;
}

void sound_tone(uint8_t n) { sound_time += 180 + 50 * n; }
void wait_long(void) { sound_time += 392100; }
void tune(void) {}
void balls_show(uint8_t who, uint8_t balls) { (void)who; (void)balls; }
void bonus_show(void) {}
void windows_dark(void) {}

static void hex(const void *p, int n)
{
    const uint8_t *b = p;
    while (n--)
        printf("%02x", *b++);
}

int main(int argc, char **argv)
{
    FILE *f = fopen(argv[1], "rb");
    unsigned s[5];
    long pass, passes;
    int i, r;

    if (argc < 5 || !f || fseek(f, 7246 + 0x6000, SEEK_SET) || fread(tables, 1, 0x2000, f) != 0x2000)
        return 1;
    part = atoi(argv[2]);
    shift = part == 2 ? 0x36 : 0;
    if (fseek(f, 7246 + LATE_BLOCKS - 0x4000, SEEK_SET) || fread(late_blocks, 1, LATE_SIZE, f) != LATE_SIZE)
        return 1;
    passes = atol(argv[3]);
    if (sscanf(argv[4], "%x %x %x %x %x", s, s + 1, s + 2, s + 3, s + 4) != 5)
        return 1;
    if (argc > 5) keys = argv[5];
    if (argc > 6) pokes = argv[6];
    rules_reset();
    P1->ctl = s[0], P2->ctl = s[1], timer = s[2], level = s[3], seed = s[4];
    p1_hurt = s[0] != 0x80;
    score[0] = score[1] = 0;
    begin(0);
    fight_start();
    for (pass = 0;; ) {
        unsigned long t;

        while ((r = pass_draw()) != GO_ON) {
            if (r == TO_MENU) {
                puts("MENU");
                return 0;
            }
            next_fight();
            fight_start();
            sound_time = 0;
        }
        clock_tick();
        t = cost * 64ul + sound_time;
        printf("%ld %lu %lu ", pass, t, sound_time);
        sound_time = 0;
        for (i = 0; i < 3; ++i) {
            hex(man + i, 4);
            printf("%02x%02x", man[i].anim & 255, man[i].anim >> 8);
            hex(&man[i].act, 3);
        }
        printf(" %02x%02x%04x%04x%04x ", head.dir, head.state, head.blocks, head.way, head.at);
        printf("%02x%02x%02x%02x%02x%02x%02x%02x ", dist, cross, level, timer, ticks, arena, finale, bolt_low);
        printf("%02x%02x%02x%02x\n", score[0] & 255, score[0] >> 8, score[1] & 255, score[1] >> 8);
        if (++pass > passes) {
            puts("END");
            return 0;
        }
        begin(pass);
        pass_after();
        if (!timer) {
            next_fight();
            fight_start();
            /* the original's clock interrupt cannot come here */
        }
    }
}
