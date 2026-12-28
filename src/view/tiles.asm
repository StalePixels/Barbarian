; The sprite ports.
;
; void pattern_send(const uint8_t *tile) __z88dk_fastcall;
;   Sends a tile of 128 bytes to the pattern port, by DMA. The port goes on to the
;   next pattern by itself. Changes AF, BC, HL.
; void sprites_send(uint16_t n);       n sprites from `sprites_body`, from sprite 0 on

SECTION BANK_17

PUBLIC _pattern_send
PUBLIC _sprites_send
EXTERN _sprites_body

defc DMA = 0x6B

_pattern_send:
    ld (tile),hl
    ld hl,program
    ld bc,program_end - program << 8 | DMA
    di
    otir
    ei
    ret

program:
    defb 0x83                   ; disable
    defb 0x7D                   ; WR0: A to B, address and length follow
tile:
    defw 0
    defw 128
    defb 0x54,0x02              ; WR1: port A is memory, counts up, 2 T-states
    defb 0x68,0x02              ; WR2: port B is I/O, fixed, 2 T-states
    defb 0xAD                   ; WR4: continuous, port B follows
    defw 0x005B
    defb 0x82                   ; WR5
    defb 0xCF                   ; load
    defb 0x87                   ; enable
program_end:

_sprites_send:                  ; hl = how many
    pop de
    pop bc
    push bc
    push de
    ld a,c
    or a
    ret z
    ld bc,0x303B
    ld d,a
    xor a
    out (c),a
    ld hl,_sprites_body
    ld c,0x57
send:
    outi
    outi
    outi
    outi
    outi
    dec d
    jr nz,send
    ret
