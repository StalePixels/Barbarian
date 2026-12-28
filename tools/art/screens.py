#!/usr/bin/env python3
"""Paints the title screen, the frame that stays round the arena, the heads of the
snakes, and the characters."""
import os

import numpy as np
from PIL import Image

from arenas import PARTS, ROOT, save, screen_bit
from palette import CLEAR, FIRST, FIRST_LOADING
from paint import BLACK, BLUE, CYAN, GREEN, MAGENTA, RED, WHITE, YELLOW, Scene, around, depth, mean, pieces, round_light, shift, stones

M = PARTS[0].MEM


def screen(ramps, palette):
    attrs = [[M[0x5800 + 32 * r + c] for c in range(32)] for r in range(24)]
    return Scene([[screen_bit(M, x, y) for x in range(256)] for y in range(192)], attrs, ramps, palette)


def sides(s, loading):
    """The snakes on their poles."""
    x = s.x
    side = (x < 24) | (x >= 232)
    for m, ramp in (((s.ink == MAGENTA) & (x < 48) & ((x < 24) | (s.y > 172)), 'snake1'), ((s.ink == GREEN) & (x > 200), 'snake2')):
        s.put(m, ramp, round_light(m, 5, 2.2, 6.3))
        s.put((s.ink == BLACK) & side & (around(m) >= 6), ramp, 1)
    pole = (s.ink == CYAN) & side & (s.y > 36)
    left = np.where(x < 128, x - 8, x - 240)
    s.put(pole, 'stone', 5.8 - 1.0 * np.abs(left - 2.4))
    s.put((s.ink == BLACK) & side & (around(pole) >= 5), 'stone', 1)


def plaque(s, first, second, back, words=None):
    """The board with the name."""
    top = (s.y < 56) & (s.x > 24) & (s.x < 232)
    board = top & (s.ink == BLUE)
    light = shift(top & (s.ink != BLACK), 0, 1) & shift(top & (s.ink != BLACK), 1, 0)
    s.put(board, back, 3 - s.y / 40 + 1.6 * (~light) + .7 * (np.sin(s.x / 3.1 + s.y * 1.3) + np.sin(s.x / 7.7 - s.y / 2.3) > 1.2))
    for colour, ramp, lift in ((YELLOW, first, 0), (RED, second, 0)):
        m = top & (s.ink == colour)
        whole = top & ((s.ink == YELLOW) | (s.ink == RED))
        edge = ~shift(whole, 0, 1) * 1.6 + ~shift(whole, 1, 0) * 1.2 - ~shift(whole, 0, -1) * 1.6 - ~shift(whole, -1, 0) * 1.4
        s.put(m, ramp, 4.6 + edge - (s.y - 8) / 26 * (colour == YELLOW) + (34 - s.y) / 14 * (colour == RED))
    m = top & (s.ink == CYAN)
    if words:
        s.put(m, words, 7 - (s.y - 40) / 2.2)
    else:
        s.put(top & s.box(64, 40, 192, 48), back, 2)


def frame():
    s = screen(FIRST, 'common')
    sides(s, False)
    plaque(s, 'gold', 'brick', 'blue')
    s.out[s.box(16, 56, 240, 176) & (s.ink != MAGENTA) & (s.ink != GREEN) | s.box(24, 56, 232, 176)] = 0
    s.out[s.box(24, 176, 232, 192) & (s.ink != MAGENTA) & (s.ink != GREEN)] = 0
    return s


def title():
    s = screen(FIRST_LOADING, 'loading')
    s.out[:] = FIRST_LOADING['hair']        # black
    ink, x, y = s.ink, s.x, s.y
    picture = s.box(20, 56, 236, 176)
    # the evening sky, with its clouds, behind everything
    back = picture & ((ink == RED) | (ink == MAGENTA))
    cloud = mean(ink == MAGENTA, 2, back)
    wave = np.sin(x / 13 + np.sin(y / 5) * .8) * .5
    t = 1.5 + (y - 56) / 22 - ((x - 128) / 110) ** 2 * 1.3 + wave
    s.put(back, 'dusk', t)
    s.put(back & (cloud > .22), 'cloud', 1.6 + 5 * cloud + wave - (y - 56) / 80)
    # rough edges
    s.put(picture & (ink == BLACK) & (mean(back, 1) > .4) & ~s.box(84, 56, 175, 176), 'dusk', 1)
    for m in (s.box(38, 56, 82, 84), s.box(180, 70, 222, 122)):
        m = m & (ink == BLACK)
        s.put(m & (mean(ink == BLACK, 1) > .5), 'bird', 1 + 5 * (~shift(m, 1, 1)))
    # the man
    skin = picture & (ink == YELLOW)
    d = np.minimum(depth(skin, 12), 12)
    h = mean(d ** .75, 2, skin)
    gx, gy = shift(h, -1, 0) - shift(h, 1, 0), shift(h, 0, -1) - shift(h, 0, 1)
    t = 4.3 + 1.2 * (.75 * gx + .65 * gy) + .12 * d - np.clip((x - 128) / 60, -.6, 1.4) - np.clip((y - 130) / 60, 0, 1)
    s.put(skin, 'skin', np.clip(t, 1.4, 7))
    lines = picture & (ink == BLACK) & s.box(60, 56, 178, 176)
    s.put(lines & (mean(skin, 1) > .3), 'skin', 0)
    hair = lines & s.box(118, 56, 162, 122) & (mean(skin, 1) <= .3) & (mean(back, 1) < .5)
    s.put(hair, 'hair', 2.2 + 2.2 * (np.sin(x * 1.25 + y / 9) > .55) - (x > 150) * .8 + 1.5 * (y < 64))
    steel = picture & (ink == WHITE)
    s.put(steel, 'steel', 5.5 + 1.5 * (~shift(steel, 0, 1)) - 2.0 * (~shift(steel, 0, -1)) + .8 * np.sin((x + y) / 6))
    sides(s, True)
    plaque(s, 'letter', 'letter2', 'plaque', 'words')
    return s


def snake_heads():
    """Four steps of a snake's head, 24 x 30, as the right snake has them."""
    for n in range(4):
        a = 0x82C1 + 91 * n
        bits = [[M[a + 3 * y + x // 8] >> (7 - x % 8) & 1 for x in range(24)] for y in range(30)]
        s = Scene([r + [0] * 0 for r in bits], [[4] * 3] * 4)
        m = s.ink == GREEN
        t = round_light(m, 5, 2.2, 6.3)
        s.put(m, 'snake2', t)
        s.put(~m & (around(m) >= 6), 'snake2', 1)
        save(os.path.join(ROOT, 'art', 'snake', 'head%d.png' % n), s.out)


FONT, CHARS = 0x6600, 43
PLAIN = 28          # the opposite bits of 227: the mask of a letter is one byte again and again


def font():
    """Letters are in PLAIN, and the program gives each row its colour. The last ones are
    the balls of the energy and the star."""
    out = np.full((8 * CHARS, 8), CLEAR)
    for n in range(CHARS):
        bits = np.array([[M[FONT + 8 * n + y] >> (7 - x) & 1 for x in range(8)] for y in range(8)], dtype=bool)
        cell = np.where(bits, PLAIN, CLEAR)
        out[8 * n:8 * n + 8] = cell
    return out


def balls():
    """Half a ball and a whole one."""
    out = np.zeros((16, 8), dtype=int)
    for k, n in enumerate((11, 12)):
        for y in range(8):
            for x in range(8):
                if M[FONT + 8 * n + y] >> (7 - x) & 1:
                    d = ((x - 2.2) ** 2 + (y - 2.4) ** 2) ** .5
                    out[8 * k + y, x] = FIRST['brick'] + (7 if d < 1 else max(2, 6 - int(d)))
    return out


def star():
    out = np.full((8, 8), CLEAR)
    for y in range(8):
        for x in range(8):
            if M[FONT + 8 * 13 + y] >> (7 - x) & 1:
                d = abs(x - 3.5) + abs(y - 3.5)
                out[y, x] = 5 * 16 + (15 if d < 2.5 else 6 if d < 4.5 else 5)
    return out


if __name__ == '__main__':
    s, t = frame(), title()
    save(os.path.join(ROOT, 'art', 'frame', 'screen.png'), s.out)
    save(os.path.join(ROOT, 'art', 'loading', 'screen.png'), t.out, 'loading')
    snake_heads()
    save(os.path.join(ROOT, 'art', 'font', 'chars.png'), font())
    save(os.path.join(ROOT, 'art', 'ball', 'balls.png'), balls())
    save(os.path.join(ROOT, 'art', 'star', 'star.png'), star(), 'sprites')
    out = Image.new('RGB', (1544, 576))
    for k, im in enumerate((s.rgb(), t.rgb())):
        out.paste(im.resize((768, 576), Image.NEAREST), (k * 776, 0))
    out.save(os.path.join(ROOT, 'build', 'art', 'screens.png'))
