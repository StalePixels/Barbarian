"""Tools to paint a scene: the original's pixels with their colours, shapes, and light.

A scene has `ink`, the Spectrum colour 0 to 7 of each pixel, and `out`, the index
of `common` that it gets. The light comes from the upper left.
"""
import os

import numpy as np
from PIL import Image

from palette import CLEAR, FIRST, SETS

BLACK, BLUE, RED, MAGENTA, GREEN, CYAN, YELLOW, WHITE = range(8)


class Scene:
    def __init__(self, bits, attrs, ramps=FIRST, palette='common'):
        """Rows of bits, and rows of attributes for cells of 8 x 8."""
        bits = np.array(bits, dtype=bool)
        self.h, self.w = bits.shape
        a = np.array(attrs, dtype=int).repeat(8, 0).repeat(8, 1)[:self.h, :self.w]
        self.ink = np.where(bits, a & 7, a >> 3 & 7)
        self.lit = self.ink != BLACK
        self.out = np.zeros((self.h, self.w), dtype=int)
        self.ramps, self.palette = ramps, palette
        self.y, self.x = np.mgrid[0:self.h, 0:self.w]

    def put(self, where, ramp, tone):
        """Paints with a ramp. The tone is 0 to 7, and is made whole."""
        t = np.clip(np.floor(np.broadcast_to(tone, self.lit.shape) + .5), 0, 7).astype(int)
        self.out[where] = self.ramps[ramp] + t[where]

    def box(self, x0, y0, x1, y1):
        return (self.x >= x0) & (self.x < x1) & (self.y >= y0) & (self.y < y1)

    def polygon(self, *points):
        from PIL import ImageDraw
        im = Image.new('1', (self.w, self.h))
        ImageDraw.Draw(im).polygon(points, fill=1)
        return np.array(im)

    def rgb(self):
        table = np.array([[round(v * 255 / 7) for v in c] for c in SETS[self.palette]], dtype=np.uint8)
        return Image.fromarray(table[self.out])


def shift(m, dx, dy, fill=False):
    """m moved, so that shift(m, 1, 0)[y, x] is m[y, x - 1]."""
    out = np.full_like(m, fill)
    h, w = m.shape
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = m[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return out


def around(m):
    """How many of the 8 neighbours are set."""
    return sum(shift(m, a, b).astype(int) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b)


def mean(m, r, inside=None):
    """The mean over a square, of the pixels inside."""
    inside = np.ones(m.shape) if inside is None else inside.astype(float)

    def total(v):
        c = np.pad(np.pad(v, r + 1, constant_values=0).cumsum(0).cumsum(1), ((0, 0), (0, 0)))
        k = 2 * r + 1
        return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k])[:v.shape[0], :v.shape[1]]
    n = total(inside)
    return np.where(n > 0, total(m * inside) / np.maximum(n, 1), 0)


def depth(m, most=9):
    """How many pixels each one is from the edge of m."""
    out, now = np.zeros(m.shape, dtype=int), m.copy()
    for _ in range(most):
        out += now
        now = now & shift(now, 1, 0) & shift(now, -1, 0) & shift(now, 0, 1) & shift(now, 0, -1)
    return out


def round_light(m, most=7, low=1.5, high=6.5):
    """The tone of a thing with the shape m, as if it were round."""
    d = mean(np.minimum(depth(m, most), most) ** .7, 1, m)
    gx = shift(d, -1, 0) - shift(d, 1, 0)
    gy = shift(d, 0, -1) - shift(d, 0, 1)
    slope = gx * .7 + gy * .8
    return np.clip((low + high) / 2 + 1.1 * slope + .25 * d, low, high)


def pieces(m):
    """A number for each connected part of m, and 0 outside."""
    out, n = np.zeros(m.shape, dtype=int), 0
    h, w = m.shape
    for y, x in zip(*np.nonzero(m)):
        if out[y, x]:
            continue
        n += 1
        todo = [(y, x)]
        out[y, x] = n
        while todo:
            b, a = todo.pop()
            for q, p in ((b + 1, a), (b - 1, a), (b, a + 1), (b, a - 1)):
                if 0 <= q < h and 0 <= p < w and m[q, p] and not out[q, p]:
                    out[q, p] = n
                    todo.append((q, p))
    return out


def stones(lit, base=4.0, vary=.8):
    """Tones for masonry: each stone a little different, light on its upper left edge,
    dark lines, and a middle tone where the original mixes light and dark pixels."""
    near = around(lit)
    mixed = ~lit & (near >= 5)
    solid = lit | mixed
    n = pieces(lit & (around(lit) >= 4))
    own = ((n * 7919) % 97) / 96 - .5
    grown = own * (n > 0)
    for _ in range(2):
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            grown = np.where(grown == 0, shift(grown, a, b, 0.0), grown)
    t = base + 2 * vary * grown
    t = t + 1.0 * (~shift(solid, 0, 1, True) | ~shift(solid, 1, 0, True))
    t = t - 1.1 * (~shift(solid, 0, -1, True) | ~shift(solid, -1, 0, True))
    t = np.where(mixed, t - 1.6, t)
    return np.where(solid, t, np.where(near >= 3, 1.2, .4))
