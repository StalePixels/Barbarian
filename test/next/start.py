#!/usr/bin/env python3
"""The start-up of the release, from NextZXOS.

usage: start.py [missing] [download]

missing   without the original files and without a network: the error that the player sees
download  without the original files: the program gets them from the server, at real
          speed, and the game starts. The files on the card must then be the originals
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import look

NAMES = ['Barbarian Part%d.TAP' % n for n in (1, 2)]


def run(case):
    out = os.path.join(look.OUT, 'b-%s.scn' % case)
    lines = ['put %s/Barbarian.nex /barb/Barbarian.nex' % look.BUILD, 'autostart .cd "/barb"', 'autostart .nexload Barbarian.nex']
    if case == 'missing':
        lines += ['no-network', 'mame -nothrottle -rs232_esp ""', 'seconds 30', 'timeout 55', 'snap 28']
    else:
        lines += ['live cdn.nextbestnetwork.com', 'seconds 45', 'timeout 80', 'snap 12 16 20 30 44']
    with open(out, 'w') as f:
        f.write('\n'.join(lines) + '\n')
    env = dict(os.environ, PINESY_HARNESS_RUNS=look.OUT)
    with open(os.path.join(look.OUT, 'b-%s.out' % case), 'w') as f:
        subprocess.run([sys.executable, os.path.join(look.HARNESS, 'run.py'), out, '--keep-image'], env=env, stdout=f, stderr=subprocess.STDOUT)
    latest = os.path.realpath(os.path.join(look.OUT, 'b-' + case, 'latest'))
    image = os.path.realpath(os.path.join(latest, 'sd.img'))
    same = []
    if case == 'download':
        with open(image, 'rb') as f:
            f.seek(446 + 8)
            start = int.from_bytes(f.read(4), 'little') * 512
        for name in NAMES:
            got = subprocess.run(['mtype', '-i', '%s@@%d' % (image, start), '::/barb/' + name], capture_output=True).stdout
            with open(os.path.join(look.ROOT, 'original', name), 'rb') as f:
                same.append(got == f.read())
    if os.path.exists(image):
        os.remove(image)
    return '%s: %s %s' % (case, latest, same)


if __name__ == '__main__':
    with ThreadPoolExecutor(2) as pool:
        for line in pool.map(run, sys.argv[1:] or ['missing', 'download']):
            print(line, flush=True)
