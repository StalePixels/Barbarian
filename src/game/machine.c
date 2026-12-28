/* Main memory: the clock, the keys, the sound, and the ways to the other banks. */
#include <stdint.h>
#include <arch/zxn.h>
#include <intrinsic.h>
#include <z80.h>

#include "irq/irq.h"
#include "mem/mem.h"
#include "play/rules.h"
#include "view/view.h"
#include "game/pages.h"
#include "game/machine.h"

/* --- the interrupts --------------------------------------------------------*/

static uint8_t vectors[63];     /* 32 of them, on a multiple of 32 */
void frame_isr(void);
void wait_isr(void);
extern uint8_t wait_room[767], wait_page;       /* sound.asm */

volatile uint8_t frames;
uint8_t sixty;
uint16_t shown, passes;

void machine_on(void)
{
    uint8_t *v = (uint8_t *)(((uint16_t)vectors + 31) & 0xFFE0);

    wait_page = (uint8_t)(((uint16_t)wait_room + 255) >> 8);
    sp_irq_im2_on(v, 0);
    intrinsic_di();
    *(uint16_t *)(v + 22) = (uint16_t)frame_isr;
    *(uint16_t *)(v + 6) = (uint16_t)wait_isr;  /* CTC channel 0 */
    ZXN_NEXTREG(REG_INTERRUPT_ENABLE_1, 0x01);
    sixty = sp_video_is_60hz();
    intrinsic_ei();
}

/* --- time ------------------------------------------------------------------*/

#define FRAME 1092              /* 312 lines of 224 T-states / 64 */

static uint8_t seen, sixths;
static uint16_t clock;
uint16_t sound_time;

/* The next frame of the screen, with the figures on their way. */
static void frame_wait(void)
{
    ++seen;
    if ((int8_t)(frames - seen) > 0) {
        /* late: no time is lost, but a long delay is forgotten */
        if ((uint8_t)(frames - seen) > 8)
            seen = frames;
        return;
    }
    while ((int8_t)(frames - seen) < 0)
        ;
    view(V_MOVE, 0);
    ++shown;
}

/* A frame of 1/50 s. At 60 Hz every fifth of them is two frames of the screen. */
static void frame_50(void)
{
    frame_wait();
    if (sixty && ++sixths == 5) {
        sixths = 0;
        frame_wait();
    }
}

void time_frames(uint8_t n)
{
    while (--n)
        frame_50();
    /* the last one is for the caller's picture */
    if (sixty && ++sixths == 5) {
        sixths = 0;
        frame_wait();
    }
    ++seen;
    if ((uint8_t)(frames - seen) < 0x80 && (uint8_t)(frames - seen) > 8)
        seen = frames;
    while ((int8_t)(frames - seen) < 0)
        ;
    ++shown;
}

void time_wait(uint16_t t)
{
    clock += t;
    while (clock >= FRAME) {
        clock -= FRAME;
        frame_50();
    }
}

void wait_long(void)
{
    time_wait(6127);
}

/* --- sound -----------------------------------------------------------------*/

/* The ring of sound.asm: waits of 2 T-states of 3.5 MHz, and after each one the
 * speaker changes. */
extern volatile uint8_t wait_in, wait_out, wait_busy;
void wait_start(void);

static void wait_add(uint16_t t)
{
    uint8_t *p = (uint8_t *)((uint16_t)wait_page << 8 | wait_in);

    p[0] = (uint8_t)t;
    p[256] = (uint8_t)(t >> 8);
    ++wait_in;
}

/* The speaker is on and off for the time of a loop that counts to n. */
void sound_tone(uint8_t n)
{
    uint16_t t = 25 * (uint16_t)n >> 1;

    while ((uint8_t)(wait_in - wait_out) > 250)
        if (!wait_busy)
            wait_start();
    wait_add(t + 49);
    wait_add(t + 14);
    sound_time += ((25 * (uint16_t)n + 82) >> 5);
    if (!wait_busy)
        wait_start();
}

/* The lists of the sounds, in the tables: part 1, part 2. */
static const uint16_t lists[2][8] = {
    { 0, 0xBC6A, 0xBC7E, 0xBC88, 0xBC54, 0xBCA7, 0xBCB1, 0 },
    { 0, 0xBC48, 0xBC34, 0xBC52, 0xBC1E, 0xBC71, 0xBC7B, 0xBC85 }
};

void sound(uint8_t n)
{
    const uint8_t *p = TABLE(lists[part - 1][n]);

    for (; *p; ++p)
        sound_tone(*p);
}

/* --- the tune --------------------------------------------------------------*/

#define MUSIC(a) ((const uint8_t *)((a) - 0x2000))      /* PAGE_MUSIC at 0x6000 */
#define NOTES MUSIC(0x8504)     /* half periods */
#define REST 1

extern uint16_t tune_halves;
extern uint8_t tune_length;
void tune_voices(void);
void tune_still(void);

static uint16_t voice[2], voice_loop[2];

/* The next note of a voice. 0x40 ends it, and it starts again. */
static uint8_t voice_next(uint8_t n)
{
    uint16_t at = voice[n] + 1;

    while (*MUSIC(at) == 0x40)
        at = voice_loop[n];
    voice[n] = at;
    return NOTES[(uint8_t)(*MUSIC(at) + 12)];
}

/* The music of the menu and of the end, until a key is down. The original does
 * nothing else in that time. */
void tune(void)
{
    uint8_t old = sp_mmu_slot_get(3), a, b;

    while (wait_busy)
        ;
    sp_mmu_slot_map(3, PAGE_MUSIC);
    voice[0] = 0x8539;
    voice[1] = 0x876F;
    voice_loop[0] = *(const uint16_t *)MUSIC(0x844D);
    voice_loop[1] = *(const uint16_t *)MUSIC(0x8451);
    tune_length = *MUSIC(0x8453);
    intrinsic_di();
    ZXN_NEXTREG(REG_TURBO_MODE, 0x00);
    do {
        a = voice_next(0);
        b = voice_next(1);
        tune_halves = (uint16_t)b << 8 | a;
        if (a == REST && b == REST)
            tune_still();
        else
            tune_voices();
    } while (key_scan() == KEY_NONE);
    ZXN_NEXTREG(REG_TURBO_MODE, 0x03);
    z80_outp(0xFE, 0);
    sp_mmu_slot_map(3, old);
    intrinsic_ei();
    seen = frames;
}

/* --- keys ------------------------------------------------------------------*/

#define row_read(high) ((uint8_t)~z80_inp((uint16_t)(high) << 8 | 0xFE) & 0x1F)

uint8_t keys[22];
static const uint8_t bit_of[5] = { 0x10, 0x08, 0x04, 0x02, 0x01 };
static const uint8_t row_of[8] = { 0x7F, 0xBF, 0xDF, 0xEF, 0xF7, 0xFB, 0xFD, 0xFE };

uint8_t key_down(uint8_t key)
{
    return row_read(row_of[key & 7]) & bit_of[key >> 3];
}

/* With more than one key it is 0, the key B, as in the original. */
uint8_t key_scan(void)
{
    uint8_t r, b, v, found = KEY_NONE;

    for (r = 0; r != 8; ++r) {
        v = row_read(row_of[r]);
        if (!v)
            continue;
        if (found != KEY_NONE)
            return 0;
        for (b = 0; b != 5; ++b)
            if (v == bit_of[b])
                break;
        if (b == 5)
            return 0;
        found = b << 3 | r;
    }
    return found;
}

/* 1 to 4 are keys, 5 is a Kempston joystick. */
uint8_t controls(uint8_t kind)
{
    static const uint8_t first[4] = { 0, 7, 12, 17 };
    const uint8_t *k;
    uint8_t n, v = 0;

    if (kind == 5)
        return z80_inp(0x001F) & 0x1F;
    k = keys + first[kind - 1];
    for (n = 5; n; --n)
        v = v << 1 | (key_down(*k++) != 0);
    return v;
}

uint16_t seed;

/* From the time that the player took in the menu. */
void rnd_start(void)
{
    seed = (seed << 3 ^ frames) | 1;
}

uint8_t rnd32(void)
{
    seed ^= seed << 7;
    seed ^= seed >> 9;
    seed ^= seed << 8;
    return (uint8_t)seed & 31;
}

/* --- the drawing -----------------------------------------------------------*/

view_text_t view_text;
char text_room[27];
uint8_t lost;

void view(uint8_t what, uint16_t n)
{
    static view_t v;

    v.what = what;
    v.n = n;
    sp_far16_ptr(view_entry, &v, SP_BANK16(BANK_VIEW));
}

void balls_show(uint8_t who, uint8_t balls)
{
    view(V_BALLS, who | (uint16_t)balls << 8);
}

void bonus_show(void)
{
    view(V_NUMBERS, 0);
    time_wait(sound_time);
    sound_time = 0;
}

/* Only the second arena has them. The demonstration can come here in the first one. */
void windows_dark(void)
{
    if (arena)
        view(V_WINDOWS, 0);
}
