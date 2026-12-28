"""The original's blocks and poses, with what is transparent in them.

A block is 24 x 21. Its first byte says how the plotter treats its edges: the
set bits from the edge of the block to the first clear bit show what is behind.
Blocks 0 to 252 are the men's, `253 + n` is block n of the other set: the
creatures, heads and shadows. docs/map.md has the format.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(1, os.path.join(ROOT, 'tools', 'map'))
from orig import PARTS  # noqa: E402

P = PARTS[0]
M = P.MEM
MEN, THINGS = 253, 52
W, H = 24, 21


def address(n):
    return 0xC000 + 64 * n if n < MEN else 0x9D00 + 64 * (n - MEN)


def bits(n):
    """Rows of True for a set bit."""
    a = address(n) + 1
    return [[bool(M[a + 3 * y + x // 8] >> (7 - x % 8) & 1) for x in range(W)] for y in range(H)]


def left(n):
    """The block is on the tape as it looks to the left. The others look to the right."""
    return bool(M[address(n)] & 0x40)


def edges(n):
    """For each row the edges that are open: '', 'L', 'R' or 'LR'. The first byte has
    them for a block that looks to the right."""
    flag = M[address(n)]
    if not flag & 0x80:
        out = [('', 'R', 'L', 'LR')[flag & 3]] * H
    else:
        out, at = [], P.word(0xBD5F + 2 * (flag & 0x3F))
        while True:
            v = M[at]
            out += [('', 'L', 'R', 'LR')[v >> 6]] * (v & 0x1F)
            at += 1
            if M[at] & 0x20:
                break
        out = (out + [''] * H)[:H]
    if left(n):
        out = [{'L': 'R', 'R': 'L'}.get(e, e) for e in out]
    return out


def seen(n):
    """Rows of None for what is behind, else the bit."""
    b = bits(n)
    out = [list(r) for r in b]
    for y, e in enumerate(edges(n)):
        if 'L' in e:
            for x in range(W):
                if not b[y][x]:
                    break
                out[y][x] = None
        if 'R' in e:
            for x in reversed(range(W)):
                if not b[y][x]:
                    break
                out[y][x] = None
    return out


def pose(n):
    """(column, row, block) of each place that has one."""
    a = P.word(0xAC9D + 2 * n)
    places, first = 0xAA00 + M[a], MEN if n in CREATURES else 0
    return [(i % 3, i // 3, first + M[a + 1 + M[places + i]]) for i in range(12) if M[places + i] != 0xFF]


# The poses of the acts 0x1A, 0x1E and 0x26: the wizard, the goblin, the princess.
CREATURES = {0x15, 0x5F, 0x6E, 0x6F, 0x70, 0x71, 0x72, 0x73}
FACE_LEFT = CREATURES - {0x6E, 0x6F}
POSES = 116


def column(n, c):
    """Where column c of a pose is, as its blocks are on the tape."""
    return 2 - c if n in FACE_LEFT else c


def pose_pixels(n):
    out = [[None] * 72 for _ in range(84)]
    for c, r, b in pose(n):
        c = column(n, c)
        for y, row in enumerate(seen(b)):
            for x, v in enumerate(row):
                out[21 * r + y][24 * c + x] = v
    return out


def outside(p):
    """What is not the figure: reached from the edge of the picture through set
    bits, 2 x 2 pixels at a time, so that a gap of one pixel in a line is closed."""
    h, w = len(p), len(p[0])
    free = lambda x, y: not (0 <= x < w and 0 <= y < h) or p[y][x] is not False
    out = [[p[y][x] is None for x in range(w)] for y in range(h)]
    todo, done = [(-2, -2)], {(-2, -2)}
    while todo:
        x, y = todo.pop()
        for c in ((x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)):
            if 0 <= c[0] < w and 0 <= c[1] < h:
                out[c[1]][c[0]] = True
        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if -2 <= a <= w and -2 <= b <= h and (a, b) not in done and free(a, b) and free(a + 1, b) and free(a, b + 1) and free(a + 1, b + 1):
                done.add((a, b))
                todo.append((a, b))
    return out
