#!/usr/bin/env python3
"""Writes tools/map/map.json: every known item of both tapes, with its place.

The addresses of lists and tables are read by following the tables, so an item that
is not where a table says stops this program. docs/map.md describes the formats.
"""
import json
import os

from orig import GAME, PARTS, SCREEN

HERE = os.path.dirname(os.path.abspath(__file__))
MEN, THINGS, POSES, ACTS = 253, 52, 116, 40
MOVES = 28                      # acts that a man can leave


def items(p):
    n, m, w = p.n + 1, p.MEM, p.word
    moved = 0x36 * p.n          # tables from 0xB69B on are lower in part 2
    out = []

    def add(id_, kind, a, length, **more):
        out.append(dict({'id': 'part%d/%s' % (n, id_), 'kind': kind, 'pieces': [{'file': n, 'offset': GAME[0] + a - 0x4000, 'length': length}],
                         'address': '0x%04X' % a}, **more))

    def tape(id_, kind, offset, length, **more):
        out.append(dict({'id': 'part%d/%s' % (n, id_), 'kind': kind, 'pieces': [{'file': n, 'offset': offset, 'length': length}]}, **more))
    tape('tape-basic-header', 'tape', 0, 21)
    tape('tape-basic', 'basic', 21, 285)
    tape('tape-screen-header', 'tape', 306, 21)
    tape('tape-screen-start', 'tape', 327, 3)
    tape('loading-screen', 'screen', SCREEN[0], SCREEN[1])
    tape('tape-screen-end', 'tape', 7242, 1)
    tape('tape-game-start', 'tape', 7243, 3)
    tape('tape-game-end', 'tape', GAME[0] + GAME[1], 9)       # 8 bytes that go to the ROM, and the checksum
    add('screen', 'screen', 0x4000, 6912, used_by='the frame round the arena, and its front edge')
    add('workspace', 'work', 0x5B00, 0xB00, used_by='the flip table, the line table and the picture that is made; what is in the file is left over')
    add('font', 'font', 0x6600, 43 * 8, count=43)
    for k in range(2):
        add('arena%d' % k, 'bitmap', w(0xB577 + 2 * k), 28 * 120, width_bytes=28, height=120)
        a = b = w(0xB57F + 2 * k)
        for _ in range(17):
            while m[b] != 0xFF:
                b += 2
            b += 1
        add('arena%d-colours' % k, 'runs', a, b - a, rows=17)
    for k in range(4):
        add('snake%d' % k, 'bitmap', 0x82C0 + 91 * k, 91, width_bytes=3, height=30, skip=1)
    add('tune-code', 'code', 0x8430, 0x18)
    add('tune-state', 'work', 0x8448, 5)
    add('tune-loop1', 'table', 0x844D, 2)
    add('tune-state2', 'work', 0x844F, 2)
    add('tune-loop2', 'table', 0x8451, 2)
    add('tune-length', 'table', 0x8453, 1)
    add('tune-code2', 'code', 0x8454, 0xB0)
    add('tune-halves', 'table', 0x8504, 54 - 1)
    for k, (a, end) in enumerate(((0x8539, 0x876F), (0x876F, 0x89A8))):
        b = a + 1
        while m[b] != 0x40:
            b += 1
        add('tune-voice%d' % k, 'notes', a, b + 1 - a)
    add('code', 'code', 0x89A8, (0x9CF6, 0x9CAB)[p.n] - 0x89A8)
    for k in range(THINGS):
        add('things-b%02d' % k, 'block', 0x9D00 + 64 * k, 64, width_bytes=3, height=21)
    for k in range(MEN):
        if k in (194, 195):
            continue
        add('men-b%03d' % k, 'block', 0xC000 + 64 * k, 64, width_bytes=3, height=21)
    add('layouts', 'table', 0xAA00, 252, width=12)
    for k in range(POSES):
        a = w(0xAC9D + 2 * k)
        used = [v for v in m[0xAA00 + m[a]:0xAA00 + m[a] + 12] if v != 0xFF]
        add('pose-%02x' % k, 'pose', a, 2 + max(used))
    add('poses', 'table', 0xAC9D, 2 * POSES)
    add('acts', 'table', 0xAD85, 2 * ACTS)
    for k in range(ACTS):
        a = b = w(0xAD85 + 2 * k)
        while m[b] < 0xFD:
            b += 1
        add('act-%02x' % k, 'poses', a, b + 1 - a + (m[b] == 0xFF))
    add('flags', 'table', 0xAED3, ACTS)
    for name, a in (('moves', 0xAEFB), ('blows', 0xAF33)):
        add(name, 'table', a, 2 * MOVES)
        for r in sorted({w(a + 2 * k) for k in range(MOVES)}):
            add('%s-%04x' % (name, r), 'choices', r, 9)
    a = 0xAFD7
    lists = set()
    while m[a] < 0x80:
        lists.add(w(a + 1))
        a += 3
    add('hits', 'table', 0xAFD7, a + 1 - 0xAFD7)
    records = 0
    for r in sorted(lists):
        b = r
        while m[b] != 0xFF:
            records = max(records, m[b + 1])
            b += 2
        add('hits-%04x' % r, 'pairs', r, b + 1 - r)
    add('hit-records', 'table', 0xB4E4, 3 * (records + 1), width=3)
    add('state', 'work', 0xB559, 0x1E)
    add('arena-tables', 'table', 0xB577, 0x0C)
    for name, a in (('star-places', 0xB6D1), ('points', 0xB6ED)):
        b = a - moved
        while m[b] < 0x80:
            b += 3
        add(name, 'table', a - moved, b + 1 - (a - moved))
    add('state-fight', 'work', 0xB709 - moved, 24)
    add('balls', 'table', 0xB721 - moved, 7)
    add('state-distance', 'work', 0xB728 - moved, 1)
    for name, a, b in (('head1', 0xB729, 0xB73B), ('head2', 0xB73B, 0xB74D), ('bolt', 0xB74D, 0xB75D)):
        add(name + '-blocks', 'table', a - moved, b - a)
    add('state-bolt', 'work', 0xB75D - moved, 2)
    for k in range(8):
        a = w(0xB9FD - moved + 2 * k)
        add('skill-%d' % k, 'table', a, 32)
    for name, a, b in (('fall', 0xB7DF, 0xB803), ('kicked', 0xB823, 0xB835), ('bolt-high', 0xB835, 0xB845), ('bolt-low', 0xB865, 0xB86D)):
        add(name, 'steps', a - moved, b - a)
    add('faces', 'table', 0xB8A9 - moved, 110)
    add('face-places', 'table', 0xB917 - moved, 100)
    add('scores', 'work', 0xB97B - moved, 4)
    add('keys', 'table', 0xB97F - moved, 22)
    add('state-behind', 'work', 0xB995 - moved, 3)
    add('stick', 'table', 0xB998 - moved, 16)
    add('state-clock', 'work', 0xB9A8 - moved, 2)
    add('key-names', 'table', 0xB9AA - moved, 40)
    add('tens', 'table', 0xB9D2 - moved, 12)
    add('snake-steps', 'table', 0xB9DE - moved, 30)
    add('state-level', 'work', 0xB9FC - moved, 1)
    add('skills', 'table', 0xB9FD - moved, 16)
    add('state-end', 'work', 0xBA0D - moved, 3)
    add('near', 'table', 0xBA10 - moved, 40)
    add('plans', 'table', 0xBA38 - moved, 180)
    for r in sorted({w(0xBA38 - moved + 2 * k) for k in range(0x5A)}):
        add('plan-%04x' % r, 'table', r, 8)
    add('inputs', 'table', 0xBB9C - moved, 8 * 23)
    sounds = ({'body': 0xBC54, 'swish': 0xBC6A, 'clash': 0xBC7E, 'block': 0xBC88, 'cut': 0xBCA7, 'thud': 0xBCB1},
              {'body': 0xBC1E, 'clash': 0xBC34, 'swish': 0xBC48, 'block': 0xBC52, 'cut': 0xBC71, 'thud': 0xBC7B, 'bonus': 0xBC85})[p.n]
    for name, a in sounds.items():
        add('sound-' + name, 'sound', a, m.index(0, a) + 1 - a)
    base = 0xBD5F - 0x2E * p.n
    add('edges', 'table', base, 128)
    for r in sorted({w(base + 2 * k) for k in range(64)}):
        b = r + 1
        while not m[b] & 0x20 and b < r + 21:
            b += 1
        if 0xBC00 < r < base:
            add('edges-%04x' % r, 'edges', r, b - r)
    base, count = 0xBE8F - 0x2E * p.n, 29
    for k in range(count):
        a = w(base + 2 * k)
        add('text-%02d' % k, 'text', a, m.index(0, a) + 1 - a)
    add('texts', 'table', base, 2 * count)
    a = base + 2 * count
    add('menus', 'lists', a, 0xBF00 - a)
    add('start-code', 'code', 0xBF00, 0x96)
    add('dx', 'table', 0xBF96, 100)
    return out


ITEMS = [i for p in PARTS for i in items(p)]

if __name__ == '__main__':
    with open(os.path.join(HERE, 'map.json'), 'w') as f:
        f.write('[\n' + ',\n'.join(' ' + json.dumps(i) for i in ITEMS) + '\n]\n')
    print(len(ITEMS), 'items')
