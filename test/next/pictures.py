#!/usr/bin/env python3
"""The arena on the Next, pixel by pixel, beside a picture made here from art/ and the
state of the game: every block of every figure at its place, in its colours, in the
right order. Needs Pillow, and art/ from tools/art/all.sh.
"""
import glob
import os
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

import look

sys.path.insert(0, os.path.join(look.ROOT, 'tools', 'art'))
from figures import MEN, left as looks_left, pose  # noqa: E402
from men import name  # noqa: E402
from palette import CLEAR, SETS  # noqa: E402

ARENAS = {1: ('throne', 'dungeon'), 2: ('desert', 'forest')}
BOX = (16, 96, 240, 176)        # where figures can be
CASES = {
    'demo1': (1, '7-7.4:23', '', [10 + .37 * k for k in range(60)]),
    'demo2': (2, '7-7.4:23', '', [10 + .37 * k for k in range(60)]),
    'head1': (1, '7-7.4:23', '11.6:man+0d=0e 11.6:man+0e=ae 11.6:man+0f=8 11.6:man+11=11', [11.7 + .17 * k for k in range(55)]),
    'head2': (2, '7-7.4:23', '11.6:man+4=0e 11.6:man+5=ae 11.6:man+6=8 11.6:man+8=11', [11.7 + .17 * k for k in range(55)]),
    'wizard': (1, '7-7.4:24 10-10.4:1c 14-14.4:23', '15.5:level+0=7', [17 + .13 * k for k in range(40)]),
}
RGB = {s: [tuple(round(v * 255 / 7) for v in c) for c in SETS[s]] for s in SETS}


def art(path, cache={}):
    if path not in cache:
        im = Image.open(os.path.join(look.ROOT, 'art', path + '.png'))
        im.load()
        cache[path] = im
    return cache[path]


def paint(part, line):
    arena, count, scene, things, star, star_at = line.split()
    scene, things = bytes.fromhex(scene), bytes.fromhex(things)
    im = Image.new('RGB', (256, 192))
    for k in range(4):
        im.paste(art('%s/rows%d' % (ARENAS[part][int(arena)], k)).convert('RGB'), (16, 56 + 30 * k))
    xs = [int.from_bytes(things[12 * k:12 * k + 2], 'little', signed=True) for k in range(4)]
    items = [scene[5 * k:5 * k + 5] for k in range(int(count))]
    second = next((x for x in items if x[0] == 1), None)

    def block(b, x, y, left, more):
        p = art(name(b))
        left = left != looks_left(b)
        for v in range(21):
            for u in range(24):
                c = p.getpixel((23 - u if left else u, v))
                if c != CLEAR and 0 <= x + u < 256 and y + v < 192:
                    im.putpixel((x + u, y + v), RGB['sprites'][c + 16 if more and c < 16 else c])
    for kind, n, left, x, y in items:
        if kind < 3:
            for col, row, b in pose(n):
                block(b, xs[kind] + 24 * (2 - col if left else col), 92 + 21 * row, left, kind == 1)
        elif kind == 4:
            block(MEN + n, xs[1] + 8 * ((x - second[3]) & 31), 92 + y, left, False)
        else:
            block(MEN + n, xs[3], 92 + y, left, False)
    if int(star):
        for v in range(8):
            for u in range(8):
                c = art('star/star').getpixel((u, v))
                if c != CLEAR:
                    im.putpixel((8 * (int(star_at) & 31) + u, 8 * (int(star_at) >> 5) + v), RGB['sprites'][c])
    return im


def run(case):
    part, keys, pokes, times = CASES[case]
    scenes = os.path.join(look.OUT, 'q-%s.scenes' % case)
    os.environ.pop('BARBARIAN_SCENES', None)
    out, _ = look.run('q-' + case, max(times) + 1, '1.5-1.8:%s ' % ('24' if part == 1 else '1c') + keys, ' '.join('%.2f' % t for t in times), pokes,
                      {'BARBARIAN_SCENES': scenes})
    shots = sorted(glob.glob(os.path.join(out, 'snap', '**', '0*.png'), recursive=True))
    with open(scenes) as f:
        lines = f.read().splitlines()
    good, bad = 0, []
    for n, (shot, line) in enumerate(zip(shots, lines)):
        if line.count(' ') < 5:
            continue            # before the first scene
        im = Image.open(shot).convert('RGB')
        # 720 x 288 with the border: a pixel of Layer 2 is two wide
        im = im.resize((im.width // 2, im.height), Image.NEAREST)
        x0, y0 = 48, 48
        want = paint(part, line)
        off = 0
        for y in range(BOX[1], BOX[3]):
            for x in range(BOX[0], BOX[2]):
                a, b = im.getpixel((x0 + x, y0 + y)), want.getpixel((x, y))
                off += max(abs(p - q) for p, q in zip(a, b)) > 20
        if off:
            bad.append((n, off))
            if len(bad) < 3:
                both = Image.new('RGB', (512, 192))
                both.paste(im.crop((x0, y0, x0 + 256, y0 + 192)), (0, 0))
                both.paste(want, (256, 0))
                both.resize((1536, 576), Image.NEAREST).save(os.path.join(look.OUT, 'q-%s-%d.png' % (case, n)))
        else:
            good += 1
    return case, good, bad


if __name__ == '__main__':
    failed = 0
    with ThreadPoolExecutor(5) as pool:
        for case, good, bad in pool.map(run, sys.argv[1:] or CASES):
            print('%-8s %d pictures equal, %d not %s' % (case, good, len(bad), bad[:8]), flush=True)
            failed += bool(bad) or not good
    sys.exit(failed > 0)
