#!/usr/bin/env python3
"""Writes gfx/pictures.json. Change the tables here, not there.

Only one part of the game is in RAM at a time, so both parts have the same pages.
src/game/pages.h has the plan.
"""
import json
import os

from orig import GAME, ROOT

MEN, THINGS = 253, 52
pictures, groups = [], []


def picture(id_, region, address, width, height, palette='common', kind='bitmap'):
    pictures.append({'id': id_, 'region': region, 'address': '0x%04X' % address, 'kind': kind,
                     'width_bytes': width, 'height': height, 'sets': [palette]})


def group(name, region, page, pages, *first):
    groups.append({'name': name, 'region': region, 'page': page, 'pages': pages, 'pictures': list(first)})


# The blocks of the figures. The program cuts them into tiles for the sprites at the start.
group('blocks', 'part1', 54, 20, 'men', 'things')
for n in range(MEN):
    picture('men/b%03d' % n, 'part1', 0xC001 + 64 * n, 3, 21, 'sprites')
for n in range(THINGS):
    picture('things/b%02d' % n, 'part1', 0x9D01 + 64 * n, 3, 21, 'sprites')
# The frame, when a part is chosen.
group('frame', 'part1', 54, 6, 'frame')
picture('frame/screen', 'part1', 0x4000, 32, 192, kind='screen')
group('small', 'part1', 60, 1, 'font', 'ball', 'star', 'snake')
picture('font/chars', 'part1', 0x6600, 1, 344)
picture('ball/balls', 'part1', 0x6658, 1, 16)
picture('star/star', 'part1', 0x6668, 1, 8, 'sprites')
for n in range(4):
    picture('snake/head%d' % n, 'part1', 0x82C1 + 91 * n, 3, 30)
for part, names in ((1, ('throne', 'dungeon')), (2, ('desert', 'forest'))):
    group('arenas%d' % part, 'part%d' % part, 61, 9, *names)
    for n, name in enumerate(names):
        for k in range(4):
            picture('%s/rows%d' % (name, k), 'part%d' % part, 0x6880 + 0xD20 * n + 28 * 30 * k, 28, 30)
        picture('%s/edge' % name, 'part%d' % part, 0x50C0, 32, 16, kind='screen')

offset, length, first = GAME
tables = {
    'regions': [{'name': 'part%d' % n, 'page': 48, 'first': '0x%04X' % first,
                 'pieces': [{'file': n, 'offset': offset, 'length': length}]} for n in (1, 2)],
    'groups': groups,
    'sets': [{'name': 'common', 'first': 0, 'count': 256}, {'name': 'sprites', 'first': 0, 'count': 256}],
    'pictures': pictures,
    'data': [{'id': 'tables%d' % n, 'region': 'part%d' % n, 'address': '0xA000', 'length': 0x2000} for n in (1, 2)]}
if __name__ == '__main__':
    with open(os.path.join(ROOT, 'gfx', 'pictures.json'), 'w') as f:
        f.write('{\n' + ',\n'.join(' "%s": [\n%s\n ]' % (k, ',\n'.join('  ' + json.dumps(x) for x in v))
                                  for k, v in tables.items()) + '\n}\n')
