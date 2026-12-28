#!/usr/bin/env python3
"""Sheets of the figures in build/art/, whole poses on a colour of the arenas."""
import os
import sys

from PIL import Image

from figures import CREATURES, MEN, POSES, ROOT, column, pose
from men import name
from palette import CLEAR, SETS

OUT = os.path.join(ROOT, 'build', 'art')
RGB = [tuple(round(v * 255 / 7) for v in c) for c in SETS['sprites']]


def figure(n, second=False, back=(110, 90, 60)):
    im = Image.new('RGB', (72, 84), back)
    for c, r, b in pose(n):
        c = column(n, c)
        block = Image.open(os.path.join(ROOT, 'art', name(b) + '.png'))
        for y in range(21):
            for x in range(24):
                v = block.getpixel((x, y))
                if v != CLEAR:
                    im.putpixel((24 * c + x, 21 * r + y), RGB[v + 16 if second and v < 16 else v])
    return im


def sheet(path, poses, columns=9, scale=3, second=False):
    w, h = 72 * scale + 3, 84 * scale + 3
    out = Image.new('RGB', (columns * w, -(-len(poses) // columns) * h))
    for k, n in enumerate(poses):
        out.paste(figure(n, second).resize((72 * scale, 84 * scale), Image.NEAREST), (k % columns * w, k // columns * h))
    os.makedirs(OUT, exist_ok=True)
    out.save(os.path.join(OUT, path))


if __name__ == '__main__':
    men = [n for n in range(POSES) if n not in CREATURES and n not in (39, 42, 46, 71)]
    sheet('men1.png', men[:36])
    sheet('men2.png', men[36:72])
    sheet('men3.png', men[72:])
    sheet('creatures.png', sorted(CREATURES), 4, 5)
