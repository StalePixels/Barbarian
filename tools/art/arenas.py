#!/usr/bin/env python3
"""Paints the four arenas, 256 x 136 from line 56 of the screen, and writes them as
strips of 224 x 30 and an edge of 256 x 16. The edge is from the title screen."""
import os
import sys

import numpy as np
from PIL import Image

from figures import ROOT
from palette import FIRST, rgb
from paint import (BLACK, BLUE, CYAN, GREEN, MAGENTA, RED, WHITE, YELLOW, Scene, around, depth, mean, pieces, round_light, shift, stones)

sys.path.insert(1, os.path.join(ROOT, 'tools', 'map'))
from orig import PARTS  # noqa: E402


def screen_bit(m, x, y):
    return m[0x4000 | (y & 0xC0) << 5 | (y & 7) << 8 | (y & 0x38) << 2 | x >> 3] >> (7 - (x & 7)) & 1


def arena(part, n):
    p = PARTS[part]
    pixels, at = p.word(0xB577 + 2 * n), p.word(0xB57F + 2 * n)
    attrs = [[0] * 32 for _ in range(17)]
    for row, col in [(r, 2) for r in range(15)] + [(15, 2), (16, 5)]:
        while p.MEM[at] != 0xFF:
            for _ in range(p.MEM[at]):
                if col < 32:
                    attrs[row][col] = p.MEM[at + 1]
                col += 1
            at += 2
        at += 1
    bits = [[0] * 256 for _ in range(136)]
    for y in range(136):
        for x in range(256):
            if y >= 120:
                bits[y][x] = screen_bit(p.MEM, x, 56 + y)
            elif 16 <= x < 240:
                bits[y][x] = p.MEM[pixels + 28 * y + (x - 16) // 8] >> (7 - x % 8) & 1
    return Scene(bits, attrs)


def snakes(s, left):
    """The bends of the two snakes at the sides. They have the same shape in all arenas,
    and in the first one no other colour is like theirs."""
    first = arena(0, 0)
    for m, ramp in ((first.box(16, 0, 24, 60) & (first.ink == MAGENTA), left), (first.box(232, 0, 240, 60) & (first.ink == GREEN), 'snake2')):
        s.put(m, ramp, round_light(m, 5, 2.5, 6))


def edge_fade(s, base):
    """Darker to the front and to the sides."""
    return base - .9 * np.clip((s.y - 108) / 28, 0, 1) - 1.2 * np.clip((np.abs(s.x - 128) - 84) / 34, 0, 1)


def throne():
    s = arena(0, 0)
    ink, lit = s.ink, s.lit
    floor = s.y >= 101
    cyan = (ink == CYAN) | (ink == BLACK)
    # everything dark is a deep blue shadow first
    s.put(np.ones_like(lit) & s.box(16, 0, 240, 120), 'blue', np.where(s.y < 16, .6, 0))
    s.put(ink == BLUE, 'blue', 2.6 - s.y / 22 + (s.y < 14) * (1 - np.abs(s.x - 128) / 90))
    s.put(s.box(16, 0, 240, 40) & (ink == RED), 'brick', stones(ink == RED, 3.6, .3))
    t = stones(lit & (ink == CYAN), 3.7, .7)
    up = (s.y >= 26) & (s.y < 101) & cyan & ((ink == CYAN) | (around(ink == CYAN) >= 2))
    s.put(up, 'stone', t + .5 - np.abs(s.x - 128) / 130)
    # the pillars are round
    for x0, x1 in ((27, 39), (217, 229), (17, 24), (232, 239), (49, 60), (196, 207)):
        m = s.box(x0, 34, x1, 88) & (ink == CYAN)
        s.put(m, 'stone', 5.4 - 9 * (((s.x - x0) / (x1 - x0)) - .35) ** 2)
    s.put(floor & cyan & (lit | (s.y < 134)) & (lit | (around(lit) >= 2)), 'grey', edge_fade(s, stones(lit, 3.6, .5)))
    robe = (ink == MAGENTA) & s.box(108, 14, 148, 50)
    s.put(robe, 'robe', stones(robe, 4.2, 0) + .8 * (s.x < 126))
    skin = (ink == YELLOW) & s.box(100, 6, 156, 34)
    s.put(skin, 'gold', stones(skin, 5, 0))
    s.put((ink == YELLOW) & s.box(120, 6, 134, 17) & (s.x > 127), 'gold', 3.6)
    snakes(s, 'snake1')
    return s


def dungeon():
    s = arena(0, 1)
    ink, lit = s.ink, s.lit
    s.put(s.box(16, 0, 240, 41) & ((ink == RED) | (ink == BLACK)), 'brick', stones(ink == RED, 3.2, .3))
    sky = ink == CYAN
    s.put(sky | (s.box(80, 10, 184, 40) & (ink == BLACK) & (around(sky) > 0)), 'sky', .2 + s.y / 13)
    # the two that watch: from the first to the last dark pixel of a row
    for x0, x1, dark, light in ((82, 114, 'robe', 'gold'), (149, 172, 'gold', 'skin')):
        b = s.box(x0, 16, x1, 40) & (ink == BLACK)
        for y in range(16, 40):
            xs = np.nonzero(b[y])[0]
            if len(xs):
                m = s.box(xs[0], y, xs[-1] + 1, y + 1)
                s.put(m & lit, light, 5 - (s.x - x0) / (x1 - x0) * 1.5)
                s.put(m & ~lit, dark, 1.4)
    s.put(s.box(149, 16, 172, 27) & (ink == BLACK), 'gold', 2.5)
    s.put(s.box(152, 29, 169, 37) & (ink == BLACK) & (around(~lit) >= 4), 'brick', 3)
    wall = (ink == YELLOW) | (ink == BLACK)
    t = stones(lit & (ink == YELLOW), 3.8, .8)
    back = s.box(55, 40, 201, 102) & wall
    s.put(back, 'grey', t - .2 - 1.3 * np.clip((s.y - 44) / 60, 0, 1) + .6 * (s.y < 44))
    sides = wall & (s.y < 125) & ((s.x < 55) | (s.x >= 201)) & (lit | (around(lit & (ink == YELLOW)) >= 2))
    s.put(sides & s.box(16, 8, 240, 118), 'sand', t - .4 - np.where(s.x < 128, (s.x - 16) / 40, (240 - s.x) / 40) * .8)
    floor = (s.y >= 102) & (s.y > 102 + np.maximum(0, np.maximum(55 - s.x, s.x - 201)) * .55)
    s.put(floor & wall & (lit | (around(lit) >= 2)), 'sand', edge_fade(s, stones(lit, 2.6, .6)))
    for x in (32, 224):
        fire = s.box(x - 9, 22, x + 10, 34) & (ink == RED)
        s.put(fire, 'dusk', 7 - around(~fire) / 2.5)
        d = np.hypot(s.x - x, (s.y - 27) * 1.2)
        glow = sides & (d < 15) & lit & (ink == YELLOW)
        s.put(glow, 'gold', 5 - d / 5)
    snakes(s, 'snake1')
    return s


def desert():
    s = arena(1, 0)
    ink, lit = s.ink, s.lit
    top = (s.y < 48) & ((ink == RED) | (ink == YELLOW))
    d = np.hypot((s.x - 136) * .75, (s.y - 48) * 1.25)
    t = 1.2 + 4.2 * mean(ink == YELLOW, 4, top) + 1.8 * np.clip(1 - d / 62, 0, 1)
    # the low hills cover a part of the sky's colours in the original
    land = (ink == BLUE) | (ink == MAGENTA)
    top &= mean(land, 2) < .72
    s.put(s.y < 58, 'dusk', t)
    hills = (s.y < 58) & ~top & (ink != WHITE) & (mean(land, 1) > .3)
    t = 1.3 + 4.2 * mean(ink == MAGENTA, 2, land) + (s.x < 90) * .3
    s.put(hills, 'ridge', t)
    sun = s.box(125, 38, 148, 48) & (ink == WHITE)
    s.put(sun, 'dusk', 7)
    ground = (s.y >= 48) & ((ink == MAGENTA) | (ink == BLACK)) & ~hills & s.box(16, 0, 240, 136)
    dark = mean(~lit, 2, ground)
    crest = mean(~lit, 1, ground)
    t = 3.0 + np.clip((s.y - 48) / 50, 0, 1) * 1.2 - 5.5 * dark - 2.0 * crest + 4.5 * np.clip(shift(dark, 0, -4, 0.0) - dark, 0, 1)
    keep = (s.y < 120) | (mean(lit, 1) > .35)
    s.put(ground & keep, 'dune', np.clip(edge_fade(s, t), .3, 6.6))
    snakes(s, 'snake3')
    return s


def forest():
    s = arena(1, 1)
    ink, lit = s.ink, s.lit
    s.put(ink == CYAN, 'sky', 1.4 + s.y / 8)
    cloud = ink == WHITE
    s.put(cloud, 'sky', np.where(shift(cloud, 0, -1, True) & shift(cloud, 0, -2, True), 7, 5.6))
    green = (s.y < 58) & ((ink == GREEN) | (ink == BLACK))
    dens = mean(lit, 2, green)
    clump = np.sin(s.x / 5.1 + np.sin(s.y / 3.7) * 1.7) + np.sin(s.y / 3.1 + s.x / 11.3)
    t = -.6 + 5.2 * dens + .55 * clump - s.y / 40
    t += 1.3 * (shift(ink, 0, 2, 0) == WHITE) + 1.0 * (shift(ink, 0, 2, 0) == CYAN)
    s.put(green, 'leaf', np.clip(t, 0, 6.6))
    earth = (s.y >= 38) & ((ink == YELLOW) | ((ink == BLACK) & (s.y > 52)))
    dens = mean(lit, 1, earth)
    side = 1.4 * (~shift(lit, 1, 0, True)) - 1.0 * (~shift(lit, -1, 0, True))
    grass = 1.2 + 3.1 * mean(lit, 2, earth) + .6 * np.clip((s.y - 80) / 30, 0, 1)
    s.put(earth, 'grass', np.where(lit | (dens > .55), grass, .5 + dens))
    # the trunks: light, and dark on the right
    trunks = [((16, 50), (40, 46), (32, 64), (36, 88), (50, 108), (44, 109), (17, 103)), ((36, 64), (50, 48), (46, 62), (42, 74), (54, 92), (40, 84)),
              ((48, 42), (72, 40), (62, 52), (64, 66), (72, 80), (56, 74), (44, 78), (50, 60)), ((82, 47), (96, 47), (93, 62), (92, 76), (104, 90), (86, 86), (70, 90), (80, 74)),
              ((107, 54), (120, 55), (119, 68), (126, 78), (114, 74), (100, 78)), ((144, 47), (152, 47), (154, 66), (161, 84), (142, 80)),
              ((166, 50), (173, 50), (178, 68), (188, 90), (178, 86), (160, 88), (167, 72)), ((192, 52), (212, 64), (212, 84), (192, 104), (204, 82), (200, 62)),
              ((200, 46), (238, 56), (239, 100), (212, 112), (224, 96), (225, 66))]
    for p in trunks:
        m = s.polygon(*p) & earth & (s.y >= 40)
        s.put(m, 'bark', np.where(lit, 4.6 + side - 1.2 * (dens < .8), np.where(dens > .55, 2.4, .6)))
    front = (s.y >= 88) & earth & (lit | (mean(lit, 1) > .4))
    inside = np.zeros_like(front)
    for p in trunks:
        inside |= s.polygon(*p)
    s.put(front & ~inside, 'grass', edge_fade(s, 3.9 + (~lit) * -1.4 + .35 * clump * (s.y > 96)))
    s.put(earth & (s.y >= 120) & ~front, 'grass', 0)
    s.out[(s.y >= 118) & ~lit & (mean(lit, 1) < .4)] = 0
    s.out[:, :16] = np.where(s.y[:, :16] < 120, 0, s.out[:, :16])
    s.out[:, 240:] = np.where(s.y[:, 240:] < 120, 0, s.out[:, 240:])
    snakes(s, 'snake3')
    return s


ARENAS = (('throne', throne), ('dungeon', dungeon), ('desert', desert), ('forest', forest))


def save(path, out, palette='common'):
    im = Image.new('P', (out.shape[1], out.shape[0]))
    im.putdata([int(v) for v in out.flat])
    im.putpalette(rgb(palette))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path)


if __name__ == '__main__':
    sheets = []
    for name, paint in ARENAS:
        s = paint()
        s.out[:120, :16] = s.out[:120, 240:] = 0
        for k in range(4):
            save(os.path.join(ROOT, 'art', name, 'rows%d.png' % k), s.out[30 * k:30 * k + 30, 16:240])
        save(os.path.join(ROOT, 'art', name, 'edge.png'), s.out[120:])
        sheets.append(s.rgb().resize((1024, 544), Image.NEAREST))
    out = Image.new('RGB', (2048 + 8, 1088 + 8))
    for k, im in enumerate(sheets):
        out.paste(im, (k % 2 * 1032, k // 2 * 552))
    os.makedirs(os.path.join(ROOT, 'build', 'art'), exist_ok=True)
    out.save(os.path.join(ROOT, 'build', 'art', 'arenas.png'))
