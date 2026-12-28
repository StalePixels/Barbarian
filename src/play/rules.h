/* The rules of the game. They set the state and never draw: what the original
 * draws in a pass goes into `scene`, in its order. docs/map.md has the rules. */
#ifndef RULES_H
#define RULES_H

#include <stdint.h>

/* --- the original's tables -------------------------------------------------
 *
 * The 8K from 0xA000 of the part that is played. On the Next that page is at
 * 0x6000 during the game. From 0xB69B on, the addresses of part 2 are lower by
 * `shift`. The names here are the addresses in part 1. */
#ifdef HOST
extern uint8_t tables[0x2000];
#define TABLE(a) (tables + ((a) - 0xA000))
#else
#define TABLE(a) ((const uint8_t *)((a) - 0x4000))
#endif
#define TB(a) (*TABLE(a))
#define TW(a) (*(const uint16_t *)TABLE(a))

#define T_POSES     0xAC9D      /* for each pose the address of its blocks */
#define T_LAYOUTS   0xAA00      /* 12 bytes: the block for each of 3 x 4 places */
#define T_ACTS      0xAD85      /* for each act the address of its poses */
#define T_FLAGS     0xAED3      /* for each act */
#define T_MOVES     0xAEFB      /* for each act the address of what the stick does */
#define T_BLOWS     0xAF33      /* the same with fire */
#define T_HITS      0xAFD7      /* pose of the attacker: a list of poses that it hits */
#define T_HIT       0xB4E4      /* 3 bytes: distances, act of the victim, event and loss */
#define T_DX        0xBF96      /* for each pose: cells to move */
#define T_STAR      0xB6D1      /* pose: where the star is */
#define T_POINTS    0xB6ED      /* pose: points */
#define T_BALLS     0xB721      /* energy / 2: three balls of 2 bits */
#define T_HEAD_P1   0xB729      /* blocks of the head that comes off */
#define T_HEAD_P2   0xB73B
#define T_BOLT      0xB74D      /* blocks of the wizard's bolt */
#define T_FALL      0xB7DF      /* ways: the falling head, the kicked head, the bolts */
#define T_KICKED    0xB823
#define T_BOLT_HIGH 0xB835
#define T_BOLT_LOW  0xB865
#define T_FACE      0xB8A9      /* pose of player 2: the block of the own head */
#define T_FACE_AT   0xB917
#define T_SNAKE     0xB9DE      /* step: picture of the snake */
#define T_STICK     0xB998      /* direction bits: number of the direction */
#define T_NEAR      0xBA10      /* distance: class for the computer */
#define T_PLANS     0xBA38      /* pose of the other: plans for the computer */
#define T_SKILL     0xB9FD      /* level: 32 choices */
#define T_THINK     0xBB9C      /* 8 inputs for each plan */

extern uint16_t shift;          /* 0 in part 1, 0x36 in part 2 */
extern uint8_t part;            /* 1 or 2 */
#define LATE_BLOCKS 0xC200      /* six blocks of the tape that the computer reads by a fault */
#define LATE_SIZE   384
extern uint8_t late_blocks[LATE_SIZE];

/* --- the state -------------------------------------------------------------*/

typedef struct {
    uint8_t ctl;                /* 0 none, 1 to 5 controls, 0x80 the computer */
    uint8_t in;                 /* fire, up, down, left, right: bits 4 to 0 */
    uint8_t dir;                /* bit 0 looks left, bit 7 busy */
    uint8_t x;                  /* cells */
    uint16_t anim;
    uint8_t act;
    uint8_t energy;             /* low four bits. The high ones move the snake */
    uint8_t pose;
} man_t;

#define P1 man
#define P2 (man + 1)
#define CREATURE (man + 2)      /* the goblin, or the wizard of the last fight */
extern man_t man[3];

/* What flies: a head or a bolt. */
typedef struct {
    uint8_t dir;                /* 1 left */
    uint8_t state;              /* 0 none, 1 flies, 0xFF lies */
    uint16_t blocks;            /* its block now */
    uint16_t way;               /* its next step */
    uint16_t at;                /* 32 * line + cell */
} flyer_t;
extern flyer_t head;

extern uint8_t dist, half, cross, level, timer, ticks, arena;
extern uint8_t finale, bolt_low, whine, p1_hurt;
extern uint8_t hit_event;
extern man_t *hit_by;
extern uint16_t score[2];
extern uint8_t star_on;
extern uint16_t star_at;        /* 32 * row + column of the screen */

/* --- what a pass draws ------------------------------------------------------*/

#define S_POSE1     0           /* n is a pose: of player 1, of player 2, of the creature */
#define S_POSE2     1
#define S_POSE3     2
#define S_BLOCK     3           /* n is a block of the second set */
#define S_FACE      4           /* the same, of player 2 */

typedef struct {
    uint8_t kind, n, dir, x;
    uint8_t y;                  /* lines from the top of the figures */
} item_t;

#define ITEMS 8
extern item_t scene[ITEMS];
extern uint8_t scene_n;
extern uint8_t snake[2];        /* 0 to 3 */

/* The drawing time of the original in this pass, in units of 64 T-states. */
extern uint16_t cost;

/* --- why a fight ends -------------------------------------------------------*/

#define GO_ON       0
#define TO_MENU     1           /* the game is over */
#define NEXT_FIGHT  2           /* player 1 has won, or the time is over */

void rules_reset(void);         /* once for each part that is loaded */
void fight_start(void);
uint8_t pass_draw(void);        /* until the picture of a pass */
void pass_after(void);          /* what the picture leads to: hits and points */
uint8_t next_fight(void);       /* flips the arena: 1 when it did */
void game_over(void);
void clock_tick(void);          /* once a pass */

/* --- what the rules ask for -------------------------------------------------*/

enum { SND_SWISH = 1, SND_CLASH, SND_BLOCK, SND_BODY, SND_CUT, SND_THUD, SND_BONUS };
void sound(uint8_t n);
void sound_tone(uint8_t n);     /* one period of the bolt's end */
uint8_t rnd32(void);            /* 0 to 31 */
uint8_t controls(uint8_t kind);
void wait_long(void);           /* the original's delay loop */
void tune(void);                /* until a key is down */
void balls_show(uint8_t who, uint8_t balls);
void bonus_show(void);          /* score and timer after one step of the bonus */
void windows_dark(void);        /* the wizard and the princess leave the balcony */

#endif
