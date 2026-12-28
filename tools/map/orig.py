#!/usr/bin/env python3
"""Memory as each part of the original has it after loading.

PARTS[0] and PARTS[1] are the two tapes. Each has MEM, 64K, and SRC, the file
offset of each byte, or -1 for a byte that the file does not have.
"""
import os
import struct
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'build', 'map')
NAMES = ['Barbarian Part1.TAP', 'Barbarian Part2.TAP']

# file offset, length, address: the loading screen, the game
SCREEN = (330, 6912, 0x4000)
GAME = (7246, 0xC000, 0x4000)
START = 0x89A8


class Part:
    def __init__(self, n):
        self.n = n
        self.TAP = open(os.path.join(ROOT, 'original', NAMES[n]), 'rb').read()
        self.MEM = bytearray(65536)
        self.SRC = [-1] * 65536
        offset, length, address = GAME
        self.MEM[address:address + length] = self.TAP[offset:offset + length]
        self.SRC[address:address + length] = range(offset, offset + length)

    def word(self, a):
        return self.MEM[a] | self.MEM[a + 1] << 8


PARTS = [Part(0), Part(1)]


def png(path, rows, scale=1):
    """Writes rows of (r, g, b) pixels."""
    raw = b''
    for row in rows:
        raw += (b'\0' + b''.join(bytes(p) * scale for p in row)) * scale

    def chunk(kind, body):
        return struct.pack('>I', len(body)) + kind + body + struct.pack('>I', zlib.crc32(kind + body))
    head = struct.pack('>IIBBBBB', len(rows[0]) * scale, len(rows) * scale, 8, 2, 0, 0, 0)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', head) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))


def colour(attr, ink):
    c = attr & 7 if ink else attr >> 3 & 7
    level = 255 if attr & 64 else 205
    return tuple(level if c & bit else 0 for bit in (2, 4, 1))


def screen_rows(screen):
    return [[colour(screen[6144 + (y >> 3) * 32 + (x >> 3)],
                    screen[(y & 192) << 5 | (y & 7) << 8 | (y & 56) << 2 | x >> 3] >> (7 - (x & 7)) & 1)
             for x in range(256)] for y in range(192)]
