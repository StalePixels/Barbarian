/* Main memory: the clock, the keys, the sound, and the ways to the other banks. */
#ifndef MACHINE_H
#define MACHINE_H

#include <stdint.h>

/* --- time ------------------------------------------------------------------
 *
 * The unit is 64 T-states of a 3.5 MHz Spectrum. */
extern volatile uint8_t frames; /* counts in the interrupt */
void rnd_start(void);
extern uint8_t sixty;           /* the video runs at 60 Hz */
void machine_on(void);
void time_wait(uint16_t t);     /* lets the original's time go by */
void time_frames(uint8_t n);    /* n frames of 1/50 s, and then the next picture is due */
extern uint16_t sound_time;     /* of the sounds since the last picture */

/* What a test reads. */
extern uint16_t shown, passes;

/* --- keys ------------------------------------------------------------------*/

/* A key is a number of the original: 8 * (4 - bit) + 7 - row, row 0 is 0xFEFE. */
uint8_t key_down(uint8_t key);
uint8_t key_scan(void);         /* the key that is down, or KEY_NONE */
#define KEY_NONE    0xFF
#define KEY_SPACE   0x20
extern uint8_t keys[22];        /* as on the tape: 5 for each of 4 controls, with two between */
#define KEYS_PAUSE  5           /* places in keys */
#define KEYS_QUIT   6

/* --- the drawing: view/view.h ----------------------------------------------*/

void view(uint8_t what, uint16_t n);

/* --- the start -------------------------------------------------------------*/

void game_load(void);           /* what stays in RAM */
void part_load(uint8_t n);      /* 1 or 2 */
extern uint16_t load_frames;    /* what game_load took, for a test */

#endif
