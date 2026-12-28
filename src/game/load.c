/* Main memory: what comes from the card. */
#include <stdint.h>
#include <string.h>
#include <arch/zxn.h>

#include "mem/mem.h"
#include "spooge.h"
#include "play/rules.h"
#include "view/view.h"
#include "game/pages.h"
#include "game/machine.h"

/* A card that fails after the start-up. The game cannot go on. */
static void load(uint8_t group)
{
    while (load_group(group) != SPO_OK)
        ;
}

static void page_copy(uint8_t from, uint8_t to)
{
    uint8_t old2 = sp_mmu_slot_get(2), old3 = sp_mmu_slot_get(3);

    sp_mmu_slot_map(2, from);
    sp_mmu_slot_map(3, to);
    memcpy((void *)0x6000, (const void *)0x4000, 0x2000);
    sp_mmu_slot_map(3, old3);
    sp_mmu_slot_map(2, old2);
}

void game_load(void)
{
    load(GROUP_BLOCKS);
    page_copy(PAGE_ORIGINAL + 2, PAGE_MUSIC);
    view(V_CUT, 0);
    load(GROUP_SMALL);
    view(V_START, 0);
}

void part_load(uint8_t n)
{
    static uint8_t loaded;
    uint8_t old;

    part = n;
    shift = n == 2 ? 0x36 : 0;
    view(V_NOTHING, 0);
    if (loaded == n)
        return;
    loaded = n;
    /* the frame comes with part 1 */
    load(GROUP_FRAME);
    ZXN_NEXTREG(0x69, 0x00);                /* Layer 2 off, until the frame is there */
    load_palette(SET_COMMON, RPC_SELECT_LAYER_2_PALETTE_0);
    load_palette(SET_SPRITES, RPC_SELECT_SPRITES_PALETTE_0);
    view(V_FRAME, n);
    load(n == 1 ? GROUP_ARENAS1 : GROUP_ARENAS2);
    old = sp_mmu_slot_get(2);
    sp_mmu_slot_map(2, PAGE_LATE);
    memcpy(late_blocks, (const void *)(0x4000 + LATE_BLOCKS - 0xC000), LATE_SIZE);
    sp_mmu_slot_map(2, old);
    sp_mmu_slot_map(3, PAGE_TABLES);
    memcpy(keys, TABLE(n == 2 ? 0xB949 : 0xB97F), sizeof keys);
}
