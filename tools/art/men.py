#!/usr/bin/env python3
"""Paints the figures: 305 blocks of 24 x 21, from whole poses.

A pixel of the original is dark or light. Its material is that of the last region
in PARTS that has it, and skin outside of them. The regions are in pixels of the
pose. A block that several poses share is painted from the first one that has it.
"""
import os
import sys

from PIL import Image

from figures import CREATURES, H, MEN, POSES, ROOT, THINGS, W, column, outside, pose, pose_pixels, seen
from palette import (BOOT, CLEAR, CLOTH, FIRE, GOBLIN, HAIR, LADY, LINE, MAN1, MAN2, SKIN, STEEL, WIZARD, rgb)

FEET = [(BOOT, [(0, 69), (71, 69), (71, 84), (0, 84)])]


def box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def bar(x0, y0, x1, y1, r=2.6):
    """A thick line, for a sword."""
    d = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** .5
    ux, uy = (x1 - x0) / d * r, (y1 - y0) / d * r
    return [(x0 - ux - uy, y0 - uy + ux), (x1 + ux - uy, y1 + uy + ux), (x1 + ux + uy, y1 + uy - ux), (x0 - ux + uy, y0 - uy - ux)]


def head(x, y, back=6, w=14, h=12):
    """A head that looks right: hair on top and behind, `back` pixels of it."""
    return [(HAIR, box(x, y, x + w, y + 3.5)), (HAIR, box(x - 1, y + 3, x + back, y + h)), (CLOTH, box(x + 2, y + 2.6, x + w - 2, y + 3.6))]


def front(x, y, w=10):
    """A head from the front."""
    return [(HAIR, box(x, y, x + w, y + 3.5)), (HAIR, box(x - 1, y, x + 2, y + 10)), (HAIR, box(x + w - 2, y, x + w + 1, y + 10))]


def hips(x0, y0, x1, y1, drop=0):
    """The cloth, narrower at the bottom."""
    m = (x1 - x0) / 3
    return [(CLOTH, [(x0, y0), (x1, y0), (x1, y0 + 3), (x1 - m, y1), (x0 + m, y1), (x0, y0 + 3)])]


def steel(*points):
    return [(STEEL, points[0] if len(points) == 1 else bar(*points))]


PARTS = {
    0x00: FEET + head(14, 21) + hips(12, 49, 28, 59) + steel(bar(12, 21, 17, 37, 2.2)),
    0x01: FEET + head(14, 21) + hips(12, 49, 28, 58) + steel(bar(12, 21, 17, 37, 2.2)),
    0x02: FEET + head(14, 21) + hips(12, 49, 29, 57) + steel(bar(12, 21, 17, 37, 2.2)),
    0x03: FEET + head(14, 21) + hips(12, 49, 28, 58) + steel(bar(12, 21, 17, 37, 2.2)),
    0x04: FEET + head(11, 21) + hips(11, 47, 24, 56) + steel(25, 25, 38, 38, 2.6),
    0x05: FEET + head(9, 21) + hips(11, 49, 24, 57) + steel(32, 39, 42, 49, 2.6),
    0x06: FEET + head(9, 21) + hips(11, 48, 24, 56) + steel(21, 24, 34, 37, 2.6),
    0x07: FEET + head(11, 21) + hips(13, 49, 25, 57) + steel(41, 37, 54, 51, 2.6),
    0x08: [(BOOT, box(10, 57, 26, 70))] + head(17, 12, 6, 12, 10) + hips(14, 40, 26, 48) + steel(21, 34, 33, 18, 2.2),
    0x09: [(BOOT, box(9, 42, 27, 53))] + head(18, 3, 5, 10, 10) + hips(12, 30, 24, 36) + steel(23, 19, 36, 5, 2.2),
    0x0A: [(BOOT, box(2, 73, 13, 84)), (BOOT, box(26, 75, 40, 84)), (HAIR, box(11, 43, 20, 53))] + hips(12, 63, 25, 71) + steel(box(22, 42, 44, 47)),
    0x0B: [(BOOT, box(2, 73, 13, 84)), (BOOT, box(26, 75, 40, 84))] + head(13, 42, 5, 11, 10) + hips(12, 63, 25, 71) + steel(box(-1, 50, 11, 58)),
    0x0C: [(BOOT, box(2, 73, 13, 84)), (BOOT, box(26, 75, 40, 84))] + head(18, 42, 6, 12, 11) + hips(13, 65, 25, 72) + steel(box(38, 60, 66, 64)),
    0x0D: FEET + head(15, 27) + hips(14, 53, 28, 62) + steel(bar(8, 26, 13, 40, 2.4)),
    0x0E: [(BOOT, box(2, 68, 14, 84)), (BOOT, box(14, 73, 30, 84)), (HAIR, box(16, 21, 24, 31))] + hips(15, 46, 27, 53) + steel(box(-1, 14, 16, 21)),
    0x0F: [(BOOT, box(4, 67, 18, 81)), (BOOT, box(32, 65, 43, 80)), (HAIR, box(19, 21, 31, 31))] + hips(19, 45, 32, 60),
    0x10: [(BOOT, box(34, 68, 47, 84)), (BOOT, box(16, 73, 34, 84)), (HAIR, box(24, 21, 32, 32))] + hips(20, 45, 32, 53) + steel(box(32, 14, 49, 21)),
    0x11: FEET + hips(6, 47, 19, 55),
    0x12: [(BOOT, box(9, 70, 23, 84))] + hips(26, 64, 36, 72) + steel(35, 75, 47, 81, 2.4),
    0x13: [(BOOT, box(9, 70, 25, 84))] + hips(29, 70, 38, 80) + steel(45, 77, 62, 82, 2.4),
    0x14: [(BOOT, box(9, 70, 19, 84))] + hips(28, 72, 37, 81),
    0x16: [(BOOT, box(-1, 72, 16, 84)), (BOOT, box(26, 74, 41, 84))] + head(12, 25, 6, 12, 11) + hips(11, 54, 25, 60) + steel(box(-1, 49, 24, 54)),
    0x17: FEET + head(13, 23, 5, 11, 12) + hips(13, 51, 26, 58) + steel(box(33, 48, 62, 52)),
    0x18: FEET + [(HAIR, box(14, 23, 26, 33))] + hips(10, 48, 25, 57) + steel(box(33, 40, 39, 53)),
    0x19: FEET + head(14, 21, 6, 11, 11) + hips(12, 49, 27, 60) + steel(29, 24, 37, 32, 2.6),
    0x1A: FEET + head(19, 21, 6, 12, 11) + hips(15, 49, 29, 60) + steel(box(43, 31, 70, 35)),
    0x1B: [(BOOT, box(3, 70, 15, 84)), (BOOT, [(33, 46), (45, 46), (45, 61), (30, 56)])] + head(1, 21, 6, 12, 11) + hips(6, 45, 21, 54) + steel(19, 22, 25, 38, 2.4),
    0x1C: [(BOOT, box(3, 70, 15, 84)), (BOOT, box(36, 43, 49, 56))] + head(1, 21, 6, 12, 11) + hips(6, 45, 22, 54) + steel(19, 22, 26, 38, 2.4),
    0x1D: FEET + head(4, 24, 5, 12, 10) + hips(14, 48, 26, 55) + steel(10, 53, 26, 68, 2.2),
    0x1E: FEET + head(24, 21, 6, 12, 10) + hips(24, 49, 36, 56) + steel(box(38, 51, 49, 57)),
    0x1F: FEET + head(20, 21, 5, 11, 11) + hips(14, 49, 29, 60) + steel(29, 5, 38, 24, 2.6),
    0x20: FEET + head(20, 21, 5, 12, 11) + hips(14, 49, 29, 60) + steel(49, 36, 60, 22, 2.6),
    0x21: [(BOOT, box(55, 72, 70, 84)), (HAIR, box(9, 74, 19, 84))] + hips(28, 76, 38, 82),
    0x22: FEET + [(HAIR, box(39, 21, 48, 26)), (HAIR, box(44, 24, 48, 32))] + hips(21, 47, 39, 57) + steel(box(34, 24, 40, 39)),
    0x23: [(BOOT, box(2, 70, 16, 84))] + hips(20, 54, 32, 62),
    0x24: [(BOOT, box(2, 78, 16, 84))],
    0x26: [(BOOT, box(33, 78, 46, 84))],
    0x28: [(BOOT, box(33, 70, 46, 84))] + hips(17, 54, 29, 62),
    0x2F: FEET + front(17, 21) + hips(12, 48, 31, 60) + steel(35, 52, 38, 76, 2.4),
    0x30: FEET + front(16, 21) + hips(12, 48, 30, 60) + steel(28, 22, 41, 28, 2.4),
    0x31: FEET + front(16, 21) + hips(13, 48, 29, 60) + steel(box(1, 10, 28, 17)),
    0x32: FEET + head(17, 21) + hips(17, 48, 32, 60) + steel(bar(16, 21, 21, 37, 2.2)),
    0x3F: FEET + [(HAIR, box(12, 23, 18, 38))] + hips(11, 49, 26, 60) + steel(box(23, 25, 44, 30)),
    0x4C: [(BOOT, [(30, 68), (40, 65), (46, 68), (46, 81), (30, 78)])] + head(4, 24, 6, 13, 10) + hips(14, 46, 26, 54) + steel(10, 54, 28, 74, 2.2),
    0x4D: [(BOOT, box(46, 70, 61, 84)), (HAIR, box(3, 62, 10, 81))] + hips(24, 71, 34, 82),
    0x4F: [(BOOT, box(50, 74, 66, 84))] + head(15, 43, 6, 13, 11) + hips(28, 66, 38, 78),
    0x52: FEET + front(16, 21, 12) + hips(12, 48, 29, 60) + steel(bar(12, 21, 17, 37, 2.2)),
    0x53: FEET + front(17, 21, 10) + hips(14, 48, 29, 60) + steel(box(1, 32, 7, 48)),
    0x54: FEET + front(16, 21, 10) + hips(14, 48, 29, 60) + steel(box(1, 32, 7, 48)),
    0x55: FEET + head(11, 25, 6, 13, 11) + hips(11, 51, 26, 63) + steel(bar(14, 21, 7, 38, 2.2)),
    0x56: [(BOOT, box(4, 74, 20, 84)), (HAIR, box(36, 59, 46, 73))],
    0x57: [(BOOT, box(-1, 59, 9, 84)), (HAIR, box(35, 71, 48, 84))] + steel(box(-1, 67, 20, 73)),
    0x58: FEET + [(HAIR, box(14, 21, 22, 34))] + hips(11, 49, 26, 62) + steel(1, 40, 13, 28, 2.4),
}
FILL = {0x01: [(26, 71), (30, 71), (30, 78), (34, 83), (26, 83)]}     # a foot that is open below
LYING = {0x12, 0x13, 0x14, 0x21, 0x24, 0x25, 0x26, 0x4D, 0x4E, 0x4F, 0x56, 0x57, 0x59, 0x5A} | set(range(0x64, 0x6E))
LADY_X = 48
LADY_PARTS = [(HAIR, box(53, 28, 57, 42)), (HAIR, box(53, 28, 68, 32)), (HAIR, box(62, 28, 69, 43)), (CLOTH, box(48, 42, 59, 48)), (CLOTH, box(50, 54, 63, 60))]
FOOT = [(HAIR, box(23, 78, 33, 84))]
CREATURE_PARTS = {
    0x15: LADY_PARTS + FOOT + [(HAIR, box(28, 23, 40, 35)), (HAIR, box(23, 43, 33, 50)), (HAIR, box(6, 30, 18, 38))],
    0x5F: LADY_PARTS + FOOT + [(HAIR, box(29, 23, 41, 36)), (HAIR, box(23, 41, 34, 47)), (HAIR, box(30, 51, 37, 56))],
    0x6E: [(BOOT, box(0, 77, 22, 84))],
    0x6F: [(BOOT, box(0, 77, 22, 84))],
    0x70: LADY_PARTS + FOOT + [(HAIR, box(23, 48, 35, 63))],
    0x71: LADY_PARTS,
    0x72: LADY_PARTS,
    0x73: [(HAIR, box(29, 53, 38, 70)), (HAIR, box(29, 53, 44, 57)), (CLOTH, box(38, 68, 48, 74))],
}
GOLD = lambda *b: [(STEEL, box(*b))]
CAP = lambda *p: [(HAIR, list(p))]
# The other blocks by themselves: the slice, and regions.
SINGLE = {
    1: (MAN1, CAP((12, 5), (22, 5), (22, 16), (20, 15), (12, 8))),
    2: (MAN1, CAP((20, 10), (22, 20), (11, 21), (13, 18), (18, 12))),
    4: (MAN1, CAP((2, 12), (4, 12), (12, 21), (2, 21))),
    5: (MAN1, CAP((3, 4), (10, 4), (9, 8), (5, 13), (3, 13))),
    7: (MAN2, GOLD(2, 13, 9, 21)), 21: (MAN2, GOLD(6, 16, 16, 21)), 24: (MAN2, GOLD(7, 14, 16, 21)), 29: (MAN2, GOLD(5, 14, 10, 20)),
    33: (MAN2, GOLD(12, 13, 20, 21)), 35: (MAN2, GOLD(9, 12, 18, 21)), 36: (MAN2, GOLD(16, 4, 24, 11)), 37: (MAN2, GOLD(3, 13, 12, 21)),
    14: (MAN2, CAP((0, 0), (24, 0), (24, 21), (0, 21))), 15: (MAN2, CAP((0, 0), (24, 0), (24, 21), (0, 21))),
    18: (FIRE, []), 22: (FIRE, []), 6: (MAN1, []),
}


def inside(polygon, x, y):
    x, y, odd = x + .5, y + .5, False
    for (x0, y0), (x1, y1) in zip(polygon, polygon[1:] + polygon[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            odd = not odd
    return odd


def paint(p, out, parts, slice_at, ground=84):
    """Indexes for the pixels p, where `out` says what is not the figure. From line
    `ground` on, what is not a boot is the shadow."""
    h, w = len(p), len(p[0])
    away = lambda x, y: not (0 <= x < w and 0 <= y < h) or out[y][x]
    dark = lambda x, y: 0 <= x < w and 0 <= y < h and not out[y][x] and p[y][x] is False
    around = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
    result = [[CLEAR] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if out[y][x]:
                continue
            m = SKIN
            for material, polygon in parts:
                if inside(polygon, x, y):
                    m = material
            edge = any(away(x + a, y + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if m is SKIN and y >= ground:
                v = LINE
            elif p[y][x] is False:
                if m is STEEL and away(x, y - 1) and away(x, y + 1):
                    v = STEEL[1]            # a blade of one pixel
                elif edge:
                    v = LINE
                elif m is SKIN:
                    v = SKIN[0] if all(dark(x + a, y + b) for a, b in around) else SKIN[1]
                else:
                    v = m[0]
            elif m is SKIN:
                v = SKIN[2] if dark(x + 1, y) or dark(x, y + 1) else SKIN[3]
                if v == SKIN[3] and (dark(x - 1, y) or dark(x, y - 1)):
                    v = SKIN[4]
            elif m is STEEL:
                v = STEEL[1] if dark(x, y - 1) and dark(x, y + 1) or (x + y) % 5 else STEEL[2]
            else:
                v = m[1]
            result[y][x] = 16 * slice_at(x, y) + v
    return result


def blocks():
    done = {}

    def take(n, result):
        for c, r, b in pose(n):
            if b not in done:
                k = column(n, c)
                done[b] = [row[24 * k:24 * k + 24] for row in result[21 * r:21 * r + 21]]

    for n in list(PARTS) + [n for n in range(POSES) if n not in PARTS and n not in CREATURES]:
        p = pose_pixels(n)
        out = outside(p)
        parts = PARTS.get(n, FEET)
        for material, polygon in parts:         # a gap in a line does not empty a head or a boot
            for y in range(84):
                for x in range(72):
                    if p[y][x] is not False and material in (HAIR, BOOT, CLOTH) and y < 81 and inside(polygon, x, y) \
                            and closed(p, x, y, material is not BOOT):
                        out[y][x] = False
        for x, y in ((x, y) for x in range(72) for y in range(84) if n in FILL and inside(FILL[n], x, y)):
            out[y][x] = False
        take(n, paint(p, out, parts, lambda x, y: MAN1, 84 if n in LYING else 79))
    for n, parts in CREATURE_PARTS.items():
        p = pose_pixels(n)
        out = outside(p)
        robe = closed_robe(p, n in (0x70, 0x71)) if n in (0x15, 0x5F, 0x70, 0x71) else ()
        for x, y in robe:
            out[y][x] = False
        for material, polygon in parts:
            for x, y in ((x, y) for x in range(72) for y in range(81)):
                if n == 0x73 and material is CLOTH and inside(polygon, x, y) and closed(p, x, y, True):
                    out[y][x] = False
        who = GOBLIN if n in (0x6E, 0x6F) else None
        take(n, paint(p, out, parts, lambda x, y: who if who is not None else LADY if x >= LADY_X or n == 0x73 else WIZARD))
    for k in range(THINGS):
        b = MEN + k
        if b in done:
            continue
        who, parts = SINGLE.get(k, (MAN2, []))
        p = seen(b)
        out = [[v is None for v in row] for row in p]
        done[b] = paint(p, out, parts, lambda x, y: who, 0 if k == 6 else 84)      # 6 is a shadow
    return done


def closed(p, x, y, through):
    """There is a dark pixel near to the left and to the right. Without `through`,
    nothing between them is behind the figure."""
    row = p[y]
    for side in (row[max(0, x - 18):x][::-1], row[x + 1:x + 19]):
        for v in side:
            if v is None and not through:
                return False
            if v is False:
                break
        else:
            return False
    return True


def closed_robe(p, through):
    """The wizard's robe: his outline has gaps. Each row from its first to its last dark
    pixel, or as the row above when it has none. With `through`, also what shows what is
    behind him in the original."""
    out, first, last = [], 0, 0
    for y in range(20, 84):
        xs = [x for x in range(24, 48) if p[y][x] is False]
        if xs:
            a, b = min(xs), max(xs)
            # a row that has only one side of him
            first, last = (a, b) if not last or b - a > (last - first) * .7 else (min(a, first), max(b, last))
        if last:
            out += [(x, y) for x in range(first, last) if through or p[y][x] is not None]
    if p[31][11] is False:      # an arm is stretched out
        for x in range(16, 32):
            ys = [y for y in range(30, 43) if p[y][x] is False]
            out += [(x, y) for y in range(min(ys), max(ys))]
    return out


def save(path, rows):
    im = Image.new('P', (len(rows[0]), len(rows)))
    im.putpalette(rgb('sprites'))
    im.putdata([v for r in rows for v in r])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path)


def name(b):
    return 'men/b%03d' % b if b < MEN else 'things/b%02d' % (b - MEN)


if __name__ == '__main__':
    done = blocks()
    empty = [[CLEAR] * W for _ in range(H)]
    for b in range(MEN + THINGS):
        save(os.path.join(ROOT, 'art', name(b) + '.png'), done.get(b, empty))
    print(len(done), 'blocks,', 'not used:', *[b for b in range(MEN + THINGS) if b not in done])
