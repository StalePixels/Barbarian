/* The state of the rules, in main memory: the drawing reads it, and so do the tests.
 * play/rules.h describes it. */
#include "play/rules.h"

uint16_t shift;
uint8_t part;
man_t man[3];
flyer_t head;
uint8_t dist, half, cross, level, timer, ticks, arena;
uint8_t finale, bolt_low, whine, p1_hurt;
uint8_t hit_event;
man_t *hit_by;
uint16_t score[2];
uint8_t star_on;
uint16_t star_at;
item_t scene[ITEMS];
uint8_t scene_n;
uint8_t snake[2];
uint16_t cost;
uint8_t late_blocks[LATE_SIZE];
