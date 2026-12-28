; Two voices on the speaker, at 3.5 MHz, with the times of the original's loop.
;
; tune_voices plays a note of tune_halves, the half periods of the two voices in
; turns of the loop, for 256 - tune_length times 256 turns. tune_still is the same
; time without a sound. Interrupts are off.

SECTION code_user

PUBLIC _tune_voices
PUBLIC _tune_still
PUBLIC _tune_halves
PUBLIC _tune_length

_tune_voices:
    push ix
    ld hl,(_tune_halves)
    ld a,l
    ld ixh,a                    ; the first voice's half period. h has the second one's
    ld de,0x1001                ; d: the speaker's bit, e: turns left
    ld l,1
    ld a,(_tune_length)
    ld c,a
    ld b,0
    xor a
    ex af,af'
    xor a
turn:
    nop
    nop
again:
    ex af,af'
    dec e
    out (0xFE),a
    jr nz,first_goes_on
    ld e,ixh
    xor d
    ex af,af'
    dec l
    jp nz,second_goes_on
second_ends:
    out (0xFE),a
    ld l,h
    xor d
    djnz turn
    inc c
    jp nz,again
    pop ix
    ret

first_goes_on:
    jr z,first_goes_on          ; never: only its time
    ex af,af'
    dec l
    jp z,second_ends
second_goes_on:
    out (0xFE),a
    nop
    nop
    djnz turn
    inc c
    jp nz,again
    pop ix
    ret

_tune_still:
    ld a,(_tune_length)
    cpl
    ld c,a
    ld b,0
still:                          ; 93 T-states
    ex (sp),hl
    ex (sp),hl
    ex (sp),hl
    ex (sp),hl
    nop
    djnz still
    dec c
    jp nz,still
    ret

SECTION bss_user

_tune_halves: defs 2            ; low: the first voice's, high: the second one's
_tune_length: defs 1
