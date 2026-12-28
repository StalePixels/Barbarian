/* Start-up, then the game. Interrupts are off until machine_on. */
#include <stdint.h>
#include <arch/zxn.h>
#include <intrinsic.h>

#include "mem/mem.h"
#include "spooge.h"
#include "view/view.h"
#include "play/flow.h"
#include "game/pages.h"
#include "game/machine.h"

int main(void)
{
    intrinsic_di();
    ZXN_NEXTREG(REG_TURBO_MODE, 0x03);      /* 28 MHz */
    sp_far8(boot_run, SPO_PAGE_BOOT);
    game_load();
    sp_far16(game_run, SP_BANK16(BANK_PLAY));
    for (;;)
        ;
}
