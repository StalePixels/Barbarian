#!/usr/bin/env python3
"""The palettes. A colour is three digits, the levels 0 to 7 of red, green and blue.

`sprites` is for the figures, which are hardware sprites of 16 colours. Each kind
of figure has a slice of 16 indexes with the same materials in the same places.
`common` is for Layer 2. Run as a program, it writes src/view/ramps.h.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CLEAR = 227

# In a slice: the outline, five steps of skin (1, 2, 4, 5, 6), then dark and light
# of hair, cloth and boots, and three steps of steel. 3 is transparent.
LINE, SKIN, HAIR, CLOTH, BOOT, STEEL = 0, (1, 2, 4, 5, 6), (7, 8), (9, 10), (11, 12), (13, 14, 15)
MAN1, MAN2, GOBLIN, WIZARD, LADY, FIRE = range(6)
SLICES = [
    # line  skin                 -   hair     cloth    boots    steel
    ('000', '310 420 643 754 776', '100 311', '320 652', '210 431', '124 467 777'),
    ('000', '211 422 633 744 766', '300 620', '300 710', '112 334', '124 467 777'),
    ('000', '010 120 241 352 575', '110 230', '210 430', '100 210', '222 444 666'),
    ('000', '102 203 405 516 737', '210 763', '011 033', '200 520', '330 650 775'),
    ('000', '411 522 643 754 776', '420 751', '300 712', '310 530', '330 650 775'),
    ('000', '300 500 710 740 773', '200 410', '400 720', '300 610', '520 750 777'),
]


def sprites():
    out = [(0, 0, 0)] * 256
    for n, (line, skin, *rest) in enumerate(SLICES):
        c = [colour(x) for x in [line] + skin.split()[:2] + ['707'] + skin.split()[2:] + ' '.join(rest).split()]
        out[16 * n:16 * n + 16] = c
    out[CLEAR] = (7, 0, 7)
    return out


def colour(text):
    return tuple(int(d) for d in text)


# Layer 2: named ramps, each from dark to light.
COMMON = [
    ('grey', '000 111 222 333 444 555 666 777'),
    ('stone', '011 112 122 233 244 355 466 577'),
    ('sand', '110 210 321 431 542 653 764 775'),
    ('brick', '100 200 300 411 521 632 743 754'),
    ('robe', '101 202 303 414 505 616 727 757'),
    ('blue', '001 002 013 024 035 146 257 467'),
    ('snake1', '101 202 303 404 515 616 737 767'),
    ('snake2', '010 020 030 141 251 362 473 675'),
    ('snake3', '100 200 300 400 510 621 732 754'),
    ('dusk', '200 300 410 520 630 740 751 773'),
    ('dune', '101 112 202 213 324 435 546 657'),
    ('ridge', '001 002 102 113 213 224 325 436'),
    ('leaf', '010 020 120 130 240 351 462 574'),
    ('bark', '110 100 210 310 320 431 542 653'),
    ('grass', '110 210 220 320 430 540 651 763'),
    ('sky', '024 035 146 257 367 467 577 777'),
    ('skin', '200 310 421 532 643 754 765 776'),
    ('gold', '210 320 430 540 650 760 763 776'),
]
# Text: one colour for each row of a letter, from the top. The name is the ink of the original.
TEXT = [
    ('BLUE', '447 337 337 227 226 116 115 004'),
    ('RED', '754 743 732 721 710 610 500 400'),
    ('MAGENTA', '767 757 747 737 627 516 405 304'),
    ('GREEN', '676 575 474 363 262 151 040 030'),
    ('CYAN', '777 677 577 377 267 157 056 045'),
    ('YELLOW', '777 776 775 763 752 741 630 520'),
    ('WHITE', '777 777 777 667 667 556 445 334'),
]
TEXT_FIRST = 8 * len(COMMON)


def common():
    out, first = [(0, 0, 0)] * 256, {}
    for n, (name, steps) in enumerate(COMMON + TEXT):
        first[name] = 8 * n
        for i, c in enumerate(steps.split()):
            out[8 * n + i] = colour(c)
    if 8 * len(first) > CLEAR:
        raise SystemExit('too many ramps')
    out[CLEAR] = (7, 0, 7)
    for i, c in enumerate(out):
        if i != CLEAR and c[0] == 7 and c[1] == 0 and c[2] > 5:
            raise SystemExit('%d has the colour that Layer 2 hides' % i)
    return out, first


# The title screen has a palette of its own.
LOADING = [
    ('letter', '320 430 540 650 750 760 772 776'),
    ('letter2', '200 300 400 500 610 620 732 754'),
    ('plaque', '001 002 003 013 014 125 236 347'),
    ('words', '024 035 146 257 367 477 577 777'),
    ('snake1', '101 202 303 404 515 616 737 767'),
    ('snake2', '010 020 030 141 251 362 473 675'),
    ('stone', '011 112 122 233 244 355 466 577'),
    ('skin', '210 310 420 531 642 653 764 775'),
    ('hair', '000 100 101 111 211 212 323 434'),
    ('steel', '112 223 334 445 556 667 677 777'),
    ('fur', '100 110 210 320 321 432 543 654'),
    ('dusk', '100 200 300 410 510 620 730 751'),
    ('cloud', '201 301 402 413 514 625 726 747'),
    ('bird', '000 000 100 100 101 101 211 211'),
]


def ramps(table, limit=CLEAR):
    out, first = [(0, 0, 0)] * 256, {}
    for n, (name, steps) in enumerate(table):
        first[name] = 8 * n
        for i, c in enumerate(steps.split()):
            out[8 * n + i] = colour(c)
    out[CLEAR] = (7, 0, 7)
    return out, first


SETS = {'sprites': sprites()}
SETS['common'], FIRST = common()
SETS['loading'], FIRST_LOADING = ramps(LOADING)


def rgb(name):
    """The palette of a set as 768 bytes for a PNG."""
    return bytes(round(v * 255 / 7) for c in SETS[name] for v in c)


if __name__ == '__main__':
    os.makedirs(os.path.join(ROOT, 'src', 'view'), exist_ok=True)
    with open(os.path.join(ROOT, 'src', 'view', 'ramps.h'), 'w') as f:
        f.write('/* Indexes of the palettes. tools/art/palette.py writes this file. A ramp has 8\n'
                ' * indexes in a row. Those of the text are in the order of the Spectrum\'s inks. */\n'
                '#ifndef RAMPS_H\n#define RAMPS_H\n\n')
        f.write('#define RAMP_TEXT %d             /* ink 1, then 8 for each more */\n' % TEXT_FIRST)
        for name in ('snake1', 'snake2', 'snake3', 'grey'):
            f.write('#define RAMP_%s %d\n' % (name.upper(), FIRST[name]))
        f.write('#define PLAQUE %d              /* behind the numbers */\n' % (FIRST['blue'] + 2))
        f.write('#define SKY %d                 /* behind the windows */\n' % FIRST['sky'])
        f.write('\n#endif\n')
