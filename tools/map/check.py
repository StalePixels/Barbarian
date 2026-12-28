#!/usr/bin/env python3
"""Decodes every item of map.json to build/map/, and lists what no item has.

It stops at an item outside its file, at a pointer that leads to no item, and at a
block, pose, act or note that does not exist.
"""
import json
import os
import sys

from orig import NAMES, OUT, PARTS, colour, png

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, 'map.json')) as f:
    ITEMS = json.load(f)
errors = []


def check(ok, *what):
    if not ok:
        errors.append(' '.join(str(x) for x in what))


def bitmap(d, width, rows):
    return [[(235, 235, 235) if d[width * y + x // 8] >> (7 - x % 8) & 1 else (0, 0, 0) for x in range(8 * width)] for y in range(rows)]


for p in PARTS:
    mine = {i['id'].split('/')[1]: i for i in ITEMS if i['id'].startswith('part%d/' % (p.n + 1))}
    at = {int(i['address'], 16): i for i in mine.values() if 'address' in i}
    out = os.path.join(OUT, 'part%d' % (p.n + 1))
    m, w = p.MEM, p.word
    texts = []
    in_acts = {v for i in mine.values() if i['kind'] == 'poses' for v in p.TAP[i['pieces'][0]['offset']:][:i['pieces'][0]['length']]}
    owner = [None] * len(p.TAP)
    for name, i in mine.items():
        o, n = i['pieces'][0]['offset'], i['pieces'][0]['length']
        check(0 <= o and o + n <= len(p.TAP), name, 'is outside the file')
        for k in range(o, min(o + n, len(p.TAP))):
            owner[k] = name
        d = p.TAP[o:o + n]
        if i['kind'] == 'screen':
            png(os.path.join(out, name + '.png'), [[colour(d[6144 + (y >> 3) * 32 + (x >> 3)], d[(y & 192) << 5 | (y & 7) << 8 | (y & 56) << 2 | x >> 3] >> (7 - (x & 7)) & 1)
                                                    for x in range(256)] for y in range(192)])
        elif i['kind'] in ('bitmap', 'block'):
            png(os.path.join(out, name + '.png'), bitmap(d[1 if i['kind'] == 'block' else i.get('skip', 0):], i['width_bytes'], i['height']))
        elif i['kind'] == 'font':
            png(os.path.join(out, name + '.png'), bitmap(d, 1, 8 * i['count']))
        elif i['kind'] == 'text':
            texts.append('%s: %s' % (name, bytes(d[:-1]).decode('ascii')))
        elif i['kind'] == 'pose':
            for b in d[1:]:
                kind = 'things-b%02d' if int(name[5:], 16) in (0x15, 0x5F, 0x6E, 0x6F, 0x70, 0x71, 0x72, 0x73) else 'men-b%03d'
                # no act has the poses 0x27 and 0x2A, and their blocks are under another table
                check(kind % b in mine or int(name[5:], 16) not in in_acts, name, 'has block', b)
        elif i['kind'] == 'poses':
            for v in d:
                if v >= 0xFD:
                    break
                check(v < 116, name, 'has pose', v)
        elif i['kind'] == 'notes':
            for v in d[1:-1]:
                check(v + 12 < 54 or v >= 0xF4, name, 'has note', v)
        elif i['kind'] == 'choices':
            for v in d:
                check(v == 0xFF or v < 40, name, 'has act', v)
        elif i['kind'] == 'edges':
            # one list is a row short: the original leaves out the last row of its blocks
            check(sum(v & 31 for v in d) in (20, 21), name, 'has', sum(v & 31 for v in d), 'rows')
    # the tables of addresses lead to items
    moved = 0x36 * p.n
    for table, count in (('poses', 116), ('acts', 40), ('moves', 28), ('blows', 28), ('skills', 8), ('plans', 0x5A), ('texts', 29)):
        a = int(mine[table]['address'], 16)
        for k in range(count):
            check(w(a + 2 * k) in at, table, k, 'leads to %04x' % w(a + 2 * k))
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'texts.txt'), 'w') as f:
        f.write('\n'.join(texts) + '\n')
    print('%s: %d items' % (NAMES[p.n], len(mine)))
    k = 0
    while k < len(owner):
        if owner[k]:
            k += 1
            continue
        e = k
        while e < len(owner) and not owner[e]:
            e += 1
        d = p.TAP[k:e]
        print('  in no item: %d to %d, 0x%04X, %d bytes, %s' % (k, e - 1, k - 7246 + 0x4000, e - k, 'zeros' if not any(d) else 'with data'))
        k = e
for e in errors:
    print('ERROR', e)
sys.exit(bool(errors))
