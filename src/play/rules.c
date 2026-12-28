/* The rules of a fight. Names in capitals are the original's tables. */
#include "play/rules.h"
#include "play/cost.h"

#define S(a) ((uint16_t)((a) - shift))  /* a table that moves between the parts */

static uint8_t leave;                   /* TO_MENU, NEXT_FIGHT */

/* --- the original's blocks --------------------------------------------------*/

/* WORKAROUND(z88dk bank-array-integer-range): the plain form is the array itself, without the
 * pointer. z80asm warns when code takes the high byte of the address of an array in a bank. */
static uint8_t mirrored_body[(COST_MEN + COST_THINGS + 7) >> 3];
static uint8_t *const mirrored = mirrored_body;     /* the way that the original has a block now */
static const uint8_t bits_body[8] = { 1, 2, 4, 8, 16, 32, 64, 128 };
static const uint8_t *const bits = bits_body;

/* --- acts ------------------------------------------------------------------*/

static uint8_t flags_of(uint8_t act)
{
    return TB(T_FLAGS + act);
}

static void act_force(man_t *m, uint8_t act)
{
    m->dir |= flags_of(m->act = act) & 0x80;
    m->anim = TW(T_ACTS + ((uint16_t)act << 1));
    m->pose = TB(m->anim);
}

static void act_set(man_t *m, uint8_t act)
{
    if (m->act != act)
        act_force(m, act);
}

/* The next step of the act then shows its first pose. */
static void act_react(man_t *m, uint8_t act)
{
    act_set(m, act);
    --m->anim;
}

static void creature_set(uint8_t act)
{
    act_set(CREATURE, act);
    CREATURE->ctl = 0xFF;
}

/* The goblin comes for the loser, when no head is in the air. */
static void goblin_enter(void)
{
    if (CREATURE->ctl == 0xFF || (head.state != 0xFF && head.state))
        return;
    creature_set(0x1E);
    CREATURE->x = 0;
    CREATURE->dir = 0;
    finale = 0;
}

/* The next pose of an act. After its last one: 0xFD again from the start,
 * 0xFE stays, 0xFF goes to another act. */
static void anim_step(man_t *m)
{
    uint8_t n;

    if (TB(m->anim) == 0x14)
        goblin_enter();
    ++m->anim;
    n = m->pose = TB(m->anim);
    if (n == 0x21)
        goblin_enter();
    if (n == 0x57)
        sound(SND_SWISH);
    if (TB(m->anim + 1) >= 0xFD)
        m->dir &= 0x7F;
    if (n < 0xFD)
        return;
    if (n == 0xFD) {
        act_force(m, m->act);
    } else if (n == 0xFF) {
        act_set(m, TB(m->anim + 1));
    } else {
        --m->anim;
        m->pose = TB(m->anim);
    }
    m->dir &= 0x7F;
}

/* --- energy ----------------------------------------------------------------*/

/* One less. The snake of the player moves. With none left the player dies. */
static void energy_lose(man_t *m)
{
    uint8_t e;

    if (m == P1 && !p1_hurt)
        return;
    e = (m->energy & 0x0F) - 1;
    if (e == 0xFF) {
        act_set(m, 0x1B);
        act_set(m == P1 ? P2 : P1, 0x24);
        e = 0x10;
    }
    m->energy = e | 0x10;
    balls_show(m == P1 ? 0 : 1, TB(S(T_BALLS) + ((e & 0x0F) >> 1)));
}

static void snake_step(uint8_t who)
{
    man_t *m = man + who;
    uint8_t n = m->energy >> 4;

    if (!n)
        return;
    if (++n == 14)
        n = 0;
    m->energy = (m->energy & 0x0F) | (uint8_t)(n << 4);
    snake[who] = n;
    cost += who ? COST_SNAKE : COST_SNAKE + COST_SNAKE_FLIP;
}

/* --- the start of a fight ---------------------------------------------------*/

static void man_ready(man_t *m, uint8_t x)
{
    m->x = x;
    act_set(m, 0x1C);
    m->energy = 13;
    energy_lose(m);
}

static void p1_ready(void)
{
    man_ready(P1, 0);
    P1->dir &= 0xFE;
}

static void p2_ready(void)
{
    if ((uint8_t)(level + 1) == 8 && part == 1) {
        /* the wizard himself */
        P2->ctl = 0;
        P2->x = 0x14;
        if (CREATURE->ctl == 0xFF)
            return;
        creature_set(0x1A);
        CREATURE->x = 0x14;
        bolt_low = 0;
        finale = 1;
        CREATURE->dir = 1;
        windows_dark();
        return;
    }
    if ((uint8_t)(level + 1) != 8)
        ++level;
    man_ready(P2, 0x17);
    P2->dir |= 1;
}

/* The bonus: ten points for each unit of time that is left. */
static void time_bonus(uint8_t who)
{
    do {
        score[who] += 10;
        --timer;
        sound(SND_BONUS);
        bonus_show();
    } while (timer);
    wait_long();
    wait_long();
    leave = TO_MENU;
}

/* The loser is out of the picture. */
static void fight_won(void)
{
    if (P1->act == 0x13) {
        if (part == 1 || timer == 0xFF)
            leave = NEXT_FIGHT;
        else
            time_bonus(0);
        return;
    }
    if (timer == 0xFF) {
        leave = TO_MENU;
        return;
    }
    if (part == 2) {
        time_bonus(1);
        return;
    }
    /* the demonstration goes on with a new player 1 */
    P2->energy = 13;
    energy_lose(P2);
    act_set(P2, 0x23);
    if (!(P2->dir & 1)) {
        P2->dir ^= 1;
        if ((uint8_t)(P2->x - 4) < 0x18)
            P2->x -= 4;
    }
    p1_ready();
}

/* On the tape some blocks of the second set look to the left. */
#define BLOCK_THINGS 0x9D00

void rules_reset(void)
{
    uint8_t *p = (uint8_t *)man, n;
    uint16_t k;

    for (n = 0; n != sizeof mirrored_body; ++n)
        mirrored[n] = 0;
    for (n = 0; n != COST_THINGS; ++n) {
        /* the first 12 are not in the tables' 8K: 0 and 3 look to the left */
        if (n < 12 ? n == 0 || n == 3 : (TB(BLOCK_THINGS + ((uint16_t)n << 6)) & 0x40) != 0) {
            k = COST_MEN + (uint16_t)n;
            mirrored[(uint8_t)(k >> 3)] |= bits[(uint8_t)k & 7];
        }
    }

    for (n = sizeof man; n; --n)
        *p++ = 0;
    P1->ctl = P2->ctl = 0x80;
    /* as on the tape: the players stand in act 1 before the first fight */
    P1->act = P2->act = 1;
    P1->anim = P2->anim = 0xADD5;
    CREATURE->anim = 0xADEA;
    CREATURE->act = 1;
    P2->dir = 1;
    P1->x = 4;
    P2->x = 0x11;
    P1->energy = P2->energy = 6;
    P1->pose = P2->pose = 0;
    head.state = head.dir = 0;
    dist = 10;
    half = cross = finale = bolt_low = whine = p1_hurt = 0;
    hit_event = star_on = arena = ticks = 0;
    hit_by = P1;
    timer = 0;
    level = 0;
    snake[0] = snake[1] = 0;
}

void fight_start(void)
{
    ticks = 0;
    head.state = 0;
    CREATURE->ctl = 0;
    p1_ready();
    p2_ready();
}

void game_over(void)
{
    P1->energy = P2->energy = 0x10;
    snake_step(0);
    snake_step(1);
    finale = 0;
    arena = 0;
    if (part == 1)
        P2->ctl = 0x80;
}

uint8_t next_fight(void)
{
    uint8_t flip = (uint8_t)(level + 1) != 8;

    if (flip)
        arena ^= 1;
    if (!timer) {
        level = 0;
        timer = 0x5A;
    }
    return flip;
}

void clock_tick(void)
{
    if (++ticks != 9)
        return;
    ticks = 0;
    if (timer != 0xFF && timer && CREATURE->ctl != 0xFF)
        --timer;
}

/* --- drawing ---------------------------------------------------------------*/


/* The time for block n of both sets, and for turning it round. */
static void block_cost(uint16_t n, uint8_t dir)
{
    uint8_t *p = mirrored + (uint8_t)(n >> 3), bit = bits[(uint8_t)n & 7];

    if (((*p & bit) != 0) != dir) {
        *p ^= bit;
        cost += COST_FLIP;
    }
    cost += block_time[n];
}

static void item_add(uint8_t kind, uint8_t n, uint8_t dir, uint8_t x, uint8_t y)
{
    item_t *s = scene + scene_n++;

    s->kind = kind;
    s->n = n;
    s->dir = dir;
    s->x = x;
    s->y = y;
}

/* A head comes off: the other one has won. */
static void head_off(man_t *m)
{
    uint8_t left = m->dir & 1;

    act_set(m == P1 ? P2 : P1, 0x25);
    if (head.state == 1)
        return;
    head.dir = left;
    head.at = 0x1E0 + m->x + (left ? 6 : 0);
    head.state = 1;
    head.way = S(T_FALL);
    head.blocks = m == P1 ? S(T_HEAD_P1) : S(T_HEAD_P2);
}

static void man_draw(man_t *m, uint8_t kind)
{
    const uint8_t *place, *p;
    uint8_t n, first, dir = m->dir & 1;

    if (!m->ctl)
        return;
    if (TB(m->anim) == 0x11)
        head_off(m);
    n = m->pose = TB(m->anim);
    item_add(kind, n, dir, m->x, 0);
    p = TABLE(TW(T_POSES + ((uint16_t)n << 1)));
    place = TABLE(T_LAYOUTS + *p++);
    first = kind == S_POSE3 ? COST_MEN : 0;
    cost += COST_POSE;
    for (n = 12; n; --n, ++place)
        if (*place != 0xFF)
            block_cost((uint16_t)first + p[*place], dir);
}

static void thing_draw(uint8_t kind, uint8_t n, uint8_t dir, uint16_t at)
{
    item_add(kind, n, dir, (uint8_t)at & 31, (uint8_t)(at >> 5));
    block_cost((uint16_t)COST_MEN + n, dir);
}

/* Player 2 has a face of its own over the common picture. */
static void face_draw(void)
{
    uint8_t v, x, n;

    if (!P2->ctl)
        return;
    n = TB(S(T_FACE) + P2->pose);
    if (n == 0xFF)
        return;
    v = TB(S(T_FACE_AT) + P2->pose);
    x = v >> 6;
    if (P2->dir & 1)
        x = 6 - x;
    thing_draw(S_FACE, n, P2->dir & 1, P2->x + x + ((uint16_t)(v & 0x3F) << 5));
}

/* --- the wizard and the goblin ----------------------------------------------*/

static void flyer_start(uint16_t blocks, uint16_t way)
{
    head.state = 1;
    head.way = way;
    head.blocks = blocks;
}

static void bolt_fire(void)
{
    if (head.state == 1 || P1->act == 0x1C)
        return;
    act_force(CREATURE, 0x1A);
    sound(SND_BODY);
    bolt_low ^= 1;
    head.dir = 1;
    head.at = 0x372;
    flyer_start(S(T_BOLT), bolt_low ? S(T_BOLT_LOW) : S(T_BOLT_HIGH));
}

static uint8_t bolt_hits(void)
{
    uint8_t d = ((uint8_t)head.at & 31) - (P1->x & 31) - 1, n = P1->pose;

    if (d > 2 || P1->act == 0x1C)
        return 0;
    if (bolt_low)
        return n != 9 && n != 8 && n != 0x38;
    return n != 0x3A && n != 0x39 && !(n >= 0x24 && n <= 0x26) && !(n >= 0x2B && n <= 0x2D);
}

static void wizard_draw(void)
{
    if (half)
        anim_step(CREATURE);
    man_draw(CREATURE, S_POSE3);
}

static void wizard_pass(void)
{
    if (CREATURE->pose == 0x73) {
        tune();
        leave = TO_MENU;
        return;
    }
    if (CREATURE->pose == 0x72) {
        act_set(P1, 0x27);
        wizard_draw();
        CREATURE->x = 10;
        P1->x = 13;
        while (++whine) {
            sound_tone(whine);
            sound_tone(whine);
        }
        return;
    }
    if (P1->x >= 0x12) {
        act_set(CREATURE, 0x26);
        head.state = 0;
        act_set(P1, 0x25);
    } else {
        if (P1->pose == 0x4F) {
            wait_long();
            wait_long();
            wait_long();
            leave = TO_MENU;
            return;
        }
        bolt_fire();
        if (bolt_hits())
            act_set(P1, 0x19);
    }
    wizard_draw();
}

/* The goblin drags the loser out, and kicks the head on its way. */
static void goblin_pass(void)
{
    man_t *m = P1;
    uint8_t dead, x;

    if (half) {
        man_draw(CREATURE, S_POSE3);
        return;
    }
    CREATURE->x = (CREATURE->x + 1) & 31;
    anim_step(CREATURE);
    man_draw(CREATURE, S_POSE3);
    if (P1->act == 8 || P1->act == 0x1B) {
        act_set(P2, 0x13);
    } else {
        act_set(P1, 0x13);
        m = P2;
    }
    x = CREATURE->x;
    if ((uint8_t)(m->x + 7) == x)
        ++m->x;
    if (((((uint8_t)head.at & 31) - 1) & 31) == x && head.state) {
        sound(SND_SWISH);
        flyer_start(head.blocks - 16, S(T_KICKED));
        head.dir = 0;
    }
    if (x != 0x1D)
        return;
    CREATURE->ctl = 0;
    dead = m->act == 0x1B;
    if (m->dir & 1)
        act_set(m, dead ? 0x20 : 0x1D);
    else
        act_set(m, dead ? 0x21 : 0x1F);
}

/* --- a player --------------------------------------------------------------*/

/* Left and right change places for a man who looks left. */
static uint8_t turned(const man_t *m, uint8_t in)
{
    return in & 3 && m->dir & 1 ? in ^ 3 : in;
}

/* The table of plans ends before pose 0x5A. A fault of the original: against
 * some later poses the computer takes its inputs from other places in memory,
 * one for each class of distance. These are a crouched stab, 0x60, and in the
 * demonstration the dead men that lie outside the last fight. The other late
 * poses are never read by a man who can act. FILLED is a part that the start of
 * the original fills with 0xF0. */
#define FILLED  0
static const uint8_t late_poses_body[2][5] = { { 0x60, 0x68, 0x66, 0x6B, 0x6D }, { 0x60 } };
static const uint16_t late_from_body[2][5] = { { 0, 0, 8, 16, 24 }, { 32 } };
/* WORKAROUND(z88dk bank-array-integer-range): the plain form is the array itself, without the
 * pointer. z80asm warns when code takes the high byte of the address of an array in a bank. */
static const uint16_t late_body[40] = {
    FILLED, 0xBEC4, FILLED, 0xBEC4, FILLED, 0xC33C, 0xBDE4, FILLED,
    0xC2F4, 0xBCB4, 0xBCAC, FILLED, 0xBE7C, 0xBCF4, 0xBBA4, 0xBD9C,
    FILLED, 0xBEA4, FILLED, 0xBEC4, FILLED, 0xBEC4, FILLED, 0xC33C,
    0xBBC4, 0xC25C, 0xC214, 0xBC6C, 0xC284, 0xBE8C, 0xBBF4, 0xC284,
    FILLED, 0xBE8E, 0xBECE, 0xBE8E, 0xBED6, 0xC306, 0xBDAE, 0xBED6
};
static const uint16_t *const late = late_body;
static const uint8_t (*const late_poses)[5] = late_poses_body;
static const uint16_t (*const late_from)[5] = late_from_body;

/* A byte of a block, which the original turns round where it is. */
static uint8_t late_block(uint16_t at)
{
    uint8_t n = (uint8_t)((at - 0xC000) >> 6), o = (uint8_t)at & 63, v, r, k;

    at -= LATE_BLOCKS;
    if (!(mirrored[n >> 3] & bits[n & 7]))
        return late_blocks[at];
    if (!o)
        return late_blocks[at] ^ 0x40;
    k = (uint8_t)(o - 1) % 3;
    v = late_blocks[at + 2 - (k << 1)];
    for (r = 0, k = 8; k; --k, v >>= 1)
        r = (uint8_t)(r << 1) | (v & 1);
    return r;
}

static uint8_t think_late(uint8_t pose, uint8_t near, uint8_t r)
{
    uint8_t p;
    uint16_t at;

    for (p = 0; late_poses[part - 1][p] != pose; )
        if (++p == 5)
            return 0;
    at = late[late_from[part - 1][p] + near];
    if (at == FILLED)
        return 0xF0;
    at += r;
    return at < 0xC000 ? TB(at) : late_block(at);
}

static uint8_t think(const man_t *m, const man_t *other)
{
    uint8_t n, r;

    r = TB(TW(S(T_SKILL) + ((uint16_t)level << 1)) + rnd32());
    n = TB(S(T_NEAR) + dist);
    if (other->pose >= 0x5A) {
        n = think_late(other->pose, n & 7, r & 7);
    } else {
        n = TB(TW(S(T_PLANS) + ((uint16_t)other->pose << 1)) + n);
        n = TB(S(T_THINK) + ((uint16_t)n << 3) + r);
    }
    return turned(m, n);
}

static void man_input(man_t *m)
{
    if (m->ctl & 0x80)
        m->in = think(m, m == P1 ? P2 : P1);
    else if (m->ctl)
        m->in = controls(m->ctl);
}

static void man_decide(man_t *m)
{
    uint8_t n;

    if (flags_of(m->act) & 0x40 || cross || m->dir & 0x80)
        return;
    n = TB(S(T_STICK) + (turned(m, m->in) & 0x0F));
    n = TB(TW((m->in & 0x10 ? T_BLOWS : T_MOVES) + ((uint16_t)m->act << 1)) + n);
    if (n != 0xFF && n != m->act)
        act_react(m, n);
}

static void dist_set(void)
{
    dist = P1->dir & 1 ? P1->x - P2->x : P2->x - P1->x;
}

/* Acts in which a man can be passed. */
static uint8_t passable(uint8_t act)
{
    return act == 8 || act == 0x1B || act == 0x1F || act == 0x1D || act == 0x21 || act == 0x20;
}

#define in_air(m) ((m)->pose == 8 || (m)->pose == 9)

static void man_move(man_t *m)
{
    uint8_t x = m->x, to, before = dist;

    if (m->act == 0x1F || m->act == 0x1D || m->act == 0x20 || m->act == 0x21) {
        if (++m->x == 0x1E) {
            fight_won();
            if (leave)
                return;
        }
    } else {
        to = TB(T_DX + m->pose);
        to = m->dir & 1 ? x - to : x + to;
        if (to < 0x18)
            m->x = to;
    }
    dist_set();
    if (cross || !(dist & 0x80) || passable(P1->act) || passable(P2->act))
        return;
    /* they would pass: only a roll under a jump may */
    cross = 1;
    if (P1->act == 0x11 ? in_air(P2) : P2->act == 0x11 && in_air(P1))
        return;
    cross = 0;
    dist = before;
    m->x = x;
}

static void man_pass(man_t *m)
{
    man_input(m);
    if (!m->ctl || half)
        return;
    man_decide(m);
    anim_step(m);
    man_move(m);
}

/* After a roll under a jump both turn round. */
static void turn_round(man_t *m)
{
    act_set(m, 0);
    m->dir ^= 1;
    m->x += m->dir & 1 ? (uint8_t)-2 : 2;
}

static void cross_pass(void)
{
    if (half || !cross)
        return;
    if (cross == 2) {
        if (P1->pose != 0x10)
            return;
        cross = 0;
        turn_round(P1);
        turn_round(P2);
    } else if (P1->pose == 0x26 || P2->pose == 0x26) {
        act_set(P1, 0x22);
        act_set(P2, 0x22);
        cross = 2;
    }
}

/* --- the head --------------------------------------------------------------*/

static void head_pass(void)
{
    uint8_t c, n;
    uint16_t at = head.at;

    if (!head.state)
        return;
    if (head.state == 0xFF) {
        thing_draw(S_BLOCK, TB(head.blocks), head.dir, at);
        return;
    }
    if (P2->ctl) {
        item_add(S_BLOCK, 6, 0, (uint8_t)at & 31, 63);
        cost += block_time[COST_MEN + 6u];
    }
    thing_draw(S_BLOCK, TB(head.blocks), head.dir, at);
    c = TB(head.way);
    n = TB(head.way + 1);
    if (c & 1)
        at -= (uint16_t)n << 5;
    if (c & 2)
        at += (uint16_t)n << 5;
    at += head.dir == 1 ? 0xFFFF : 1;
    head.at = at;
    c = (uint8_t)at & 31;
    if (!c || c == 1 || c == 0x1D) {
        head.state = 0;
    } else if (TB(head.blocks + 1) == 0xFF) {
        head.state = 0xFF;
    } else {
        ++head.blocks;
        head.way += 2;
    }
}

/* --- a pass ----------------------------------------------------------------*/

uint8_t pass_draw(void)
{
    scene_n = 0;
    leave = GO_ON;
    cost = COST_PASS;
    dist_set();
    man_pass(P2);
    if (leave)
        return leave;
    man_pass(P1);
    if (leave)
        return leave;
    if (flags_of(P1->act) & 1) {
        man_draw(P2, S_POSE2);
        face_draw();
        man_draw(P1, S_POSE1);
    } else {
        man_draw(P1, S_POSE1);
        man_draw(P2, S_POSE2);
        face_draw();
    }
    if (CREATURE->ctl) {
        if (finale)
            wizard_pass();
        else
            goblin_pass();
        if (leave)
            return leave;
    }
    head_pass();
    snake_step(0);
    snake_step(1);
    cross_pass();
    return GO_ON;
}

/* Entries of 3 bytes: a pose, then a word. Bit 7 of the pose ends the list. */
static const uint8_t *list_find(uint16_t list, uint8_t pose)
{
    const uint8_t *p = TABLE(list);

    for (; !(*p & 0x80); p += 3)
        if (*p == pose)
            return p + 1;
    return 0;
}

static void hits(man_t *m, man_t *other)
{
    const uint8_t *p = list_find(T_HITS, m->pose), *h;
    uint8_t d;

    if (!p)
        return;
    for (p = TABLE(*(const uint16_t *)p); *p != 0xFF; p += 2) {
        if (*p != other->pose)
            continue;
        h = TABLE(T_HIT + p[1] * 3u);
        d = *h;
        if ((d & 3) != dist && (d >> 2 & 3) != dist && (d >> 4 & 3) != dist && d >> 6 != dist)
            continue;
        if (h[1] != 0xFF)
            act_react(other, h[1]);
        if (h[2] >> 4) {
            hit_event = h[2] >> 4;
            hit_by = m;
        }
        if (h[2] & 0x0F)
            energy_lose(other);
    }
}

/* A star where the blow lands, and the points for it. */
static void hit_show(void)
{
    static const uint8_t effects_body[7] = { 0, SND_CLASH, SND_SWISH, SND_BLOCK, SND_BODY, SND_CUT, SND_THUD };
    static const uint8_t *const effects = effects_body;     /* WORKAROUND(z88dk bank-array-integer-range): as above */
    const uint8_t *p;
    uint8_t n = hit_event, c;

    if (!n)
        return;
    if (n != 5 && n != 6) {
        p = list_find(S(T_STAR), hit_by->pose);
        if (p) {
            star_at = 0x140 + hit_by->x + ((uint16_t)p[1] << 5);
            star_at += hit_by->dir & 1 ? 8 - p[0] : p[0];
            c = (uint8_t)star_at & 31;
            if (c > 1 && c < 0x1E) {
                star_on = 1;
                cost += COST_STAR;
            }
        }
        p = list_find(S(T_POINTS), hit_by->pose);
        if (p)
            score[hit_by == P1 ? 0 : 1] += *(const uint16_t *)p;
    }
    hit_event = 0;
    if (n < 7)
        sound(effects[n]);
}

void pass_after(void)
{
    star_on = 0;
    half ^= 1;
    if (!half) {
        hits(P1, P2);
        hits(P2, P1);
    }
    hit_show();
}
