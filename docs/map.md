# Map of the original

Barbarian: The Ultimate Warrior, by Palace Software, 1987, for the 48K Spectrum. It is one game on two tapes. `tools/map/map.json` has the place of every known byte, `tools/map/items.py` writes it by following the original's tables, and `tools/map/check.py` decodes all of it to `build/map/`. `tools/map/dis.py` lists the code of each part. Addresses here are those of the running game, in part 1.

## The tapes

| Block | Offset | In memory |
|---|---|---|
| BASIC loader | 24 | runs from line 20 |
| the loading screen, 6912 bytes | 330 | 0x4000 |
| the game, 49160 bytes without a header | 7246 | 0x4000 to 0xFFFF. The last 8 bytes go to the ROM and are lost |

The game loads over the stack, and the return address in the data starts it at 0x89A8. Nothing is packed. `offset in the file = 7246 + address - 0x4000`.

## The two parts

| | Part 1 | Part 2 |
|---|---|---|
| Menu | demonstration, one player | demonstration, one player, two players |
| Arenas | throne room, dungeon | desert, forest |
| After a win | the next opponent, and after the eighth level the wizard | with a clock, the time left as points and then the menu. Without one, the next opponent |
| Left snake | magenta | red |

The code, the figures, the acts and the tune are the same. From 0xB69B on, the tables of part 2 are 0x36 lower, up to the inputs of the computer at 0xBB9C. The edge lists and texts are 0x2E lower, and each sound has its own address.

## Pictures

- **Blocks.** A figure is made of blocks of 24 x 21 pixels: one byte of flags, then 3 bytes for each row. The men have blocks 0 to 252 at 0xC000 and the other set 0 to 51 at 0x9D00: goblin, wizard, princess, heads, bolts, a shadow. The table of steps at 0xF080 lies over blocks 194 and 195, which only two poses have that no act uses.
- **Flags.** Bits 0 and 1: the right and the left edge are open, so set bits from that edge to the first clear bit show what is behind. 0 is a block with no open edge. With bit 7, bits 0 to 5 are the number of a list at 0xBD5F with the edges for runs of rows: bits 7 and 6 of an entry are the edges, bits 0 to 4 the rows. One list is a row short. Bit 6 says that the block looks to the left. The original turns a block round where it is when it needs the other direction, and that takes time.
- **Poses.** 116, from the table at 0xAC9D. The first byte is a layout at 0xAA00: 12 places, 3 across and 4 down, each with the number of the block in the list that follows, or 0xFF. A pose that looks to the left has its columns the other way round.
- **Place.** A figure is 72 x 84. Its left edge is on a character column, its top is line 92. The arena shows from line 96 to 175 and from column 2 to 29.
- **Arenas.** 28 bytes by 120 lines at 0x6880 and 0x75A0, and colours as runs for 17 rows. The last two rows are the front edge, with the pixels of the title screen.
- **Snakes' heads.** 4 pictures of 3 x 30 bytes at 0x82C0, each after one byte that has no use.
- **Characters.** 43 from the code of 0, at 0x6600. `:` is empty, `;` half a ball, `<` a ball, `=` a star, `>` and `?` names of keys.

## A pass

The main loop is at 0x89F1. One turn of it is a pass:

1. The arena, 84 rows, goes to a picture in memory.
2. Player 2 and then player 1: input, act, step.
3. The figures go into the picture, then the wizard or the goblin, then the head or the bolt.
4. The snakes' heads go to the screen.
5. The program waits for the interrupt, and the picture goes to the screen.
6. Hits, the star, points and clock.

Inputs are read in every pass. Acts, steps and hits happen in every second pass. **A pass ends with the interrupt, so it takes a whole number of frames, from 3 to 5, and more with a sound.** The time depends on what is drawn. `src/play/cost.h` has the time of each block, and `test/rules/rules.py` compares the result with the original.

The clock counts one unit in 9 passes. It stops while the goblin is there.

## A man

Nine bytes for each: controls, input, direction, column, address in the act, act, energy, pose.

- **Acts.** 40, from the table at 0xAD85. An act is a list of poses, one for each second pass. It ends with 0xFD: again from the start, 0xFE: stay in the last pose, or 0xFF and the next act. The table at 0xAED3 has flags: bit 7, the act runs to its end, bit 6, the player has no say in it, and bit 0, player 1 is drawn in front.
- **Choice.** The directions make a number from 0 to 8 at 0xB998. The table at 0xAEFB has the next act for each act and number, 0xAF33 the same with fire. For a man who looks left, left and right change places.
- **Steps.** Each pose has a number of columns at 0xBF96. A step that leaves columns 0 to 23 is not made.
- **Passing.** Two men cannot pass, but for a roll under a jump. After it both turn round.

| | Without fire | With fire |
|---|---|---|
| forward | walk | stab at the body |
| back | walk back | turn with a blow at the neck |
| up | jump | blow from above |
| down | crouch | when down: low stab |
| up and forward | guard the head | head butt |
| up and back | guard the body | swing the sword in circles |
| down and forward | roll forward | kick |
| down and back | roll back | blow at the legs |

## Hits

The table at 0xAFD7 has a list for each pose that can hit. An entry has a pose of the other man and a record at 0xB4E4:

- four distances of 2 bits. One of them must be the distance in columns
- the act of the one who is hit, or 0xFF when the blow is stopped
- the event in the high four bits, and in the low ones whether it costs energy

The events 1 to 4 show a star at a place for the pose of the attacker (0xB6D1) and give points (0xB6ED). 5 and 6 are only sounds. The star stays for one pass.

A fight starts with 12 units of energy. Two units are half a ball. With none left the man falls. The turn with a blow at the neck takes the head off at the right distance: act 8. In the demonstration player 1 loses no energy.

The head flies along a list of steps, one for each pass, and lies still at its end. The goblin comes when a head lies still, or none is there. It goes one column in two passes, kicks the head along, and pulls the loser out from column `goblin - 7` on.

## The computer

Its input is `inputs[plan[class]][choice]`:

- `class` is a class of the distance, 0xBA10
- `plan` is a list for the pose of the other man, 0xBA38
- `choice` is one of 32 numbers for the level, 0xB9FD, taken with the low bits of the R register

The list of plans ends at pose 0x59. Against a later pose the original reads an address out of the plans, reads the ROM there, and uses that as a plan. This decides something in two cases: against a crouched stab, pose 0x60, and in the demonstration against the dead man of the last fight. `think_late` in `src/play/rules.c` has the places that it comes to.

## The last fight

The wizard does not walk. When no bolt flies he throws one, high and low in turn. A high one goes over a man who crouches or rolls, a low one under a jump. A hit ends the game. When player 1 is at column 18 or more, the wizard melts, and the princess is at the hero's feet while the tune plays.

## Time in the menus

A loop at 0x9BF7 makes the pauses: 392100 T-states. Texts come and go through the inks 1 to 7 with a pause at each. The arena comes row by row, with a pause at each.

## Sound

All of it is on the speaker, and the original stops while it sounds.

- **Effects** are lists that end with 0. For each number n the speaker is off and then on for about 25 n T-states.
- **The tune** has two voices of notes from 0x8539 and 0x876F. A note plus 12 is a place in the table of half periods at 0x8504, and 1 there is a rest. 0x40 ends a voice, and it starts again at its loop address. The loop changes between the voices so fast that both sound. A key stops it.

## Not known, or not used

- 0x6758 to 0x687F, 0x842C and 0xFF40 to 0xFFFF: data that no code reads.
- 0x5B00 to 0x65FF: memory that the game makes itself. In the file there are remains of the loader and of the game.
- 24 bytes of plans that no pose has.
