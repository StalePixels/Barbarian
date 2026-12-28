#!/usr/bin/env python3
"""Runs the game on the Next in Pinesy, from NextZXOS on the SD card.

usage: look.py NAME SECONDS [KEYS [SNAPS [POKES]]]    see look.lua. SECONDS are from the start of the game's loop

It prints the folder with the log and the pictures. BARBARIAN_BUILD=debug takes the
debug build, BARBARIAN_HZ=60 sets 60 Hz, BARBARIAN_NET=1 leaves the originals out, so
the game downloads them, at real speed.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
HARNESS = os.environ.get('PINESY_HARNESS') or sys.exit('PINESY_HARNESS: the folder of pinesy-harness')
IMAGES = os.environ.get('PINESY_HARNESS_IMAGES') or sys.exit('PINESY_HARNESS_IMAGES: a folder for the copies of the SD card')
BUILD = os.path.join(ROOT, 'build', os.environ.get('BARBARIAN_BUILD', 'release'))
OUT = os.path.join(ROOT, 'build', 'test')
PROBE = 'look.lua'
START = 16      # seconds until the game's loop runs


def run(name, seconds, keys='', snaps='', pokes='', more={}):
    os.makedirs(OUT, exist_ok=True)
    net = os.environ.get('BARBARIAN_NET')
    lines = ['put %s/Barbarian.nex /barb/Barbarian.nex' % BUILD]
    auto = ['.cd "/barb"']
    if os.environ.get('BARBARIAN_HZ') == '60':
        auto.append('OUT 9275,5: OUT 9531,5')
    for n in (1, 2):
        if not net:         # the harness puts no file with a space in its name
            copy = os.path.join(OUT, 'p%d.tap' % n)
            with open(os.path.join(ROOT, 'original', 'Barbarian Part%d.TAP' % n), 'rb') as f, open('%s.%s' % (copy, name), 'wb') as g:
                g.write(f.read())
            os.replace('%s.%s' % (copy, name), copy)
            lines.append('put %s /barb/p%d.tap' % (copy, n))
            auto.append('MOVE "p%d.tap" TO "Barbarian Part%d.TAP"' % (n, n))
    lines += ['autostart ' + a for a in auto + ['.nexload Barbarian.nex']]
    lines += ['seconds %g' % (START + seconds + (60 if net else 0)), 'timeout %d' % (200 if net else 58)]
    if not net:
        lines += ['no-network', 'mame -nothrottle']
    scn = os.path.join(OUT, 'n-%s.scn' % name)
    with open(scn, 'w') as f:
        f.write('\n'.join(lines) + '\n')
    log = os.path.join(OUT, 'n-%s.log' % name)
    env = dict(os.environ, BARBARIAN_MAP=os.path.join(BUILD, 'tmp', 'Barbarian.map'), BARBARIAN_KEYS=keys, BARBARIAN_SNAPS=snaps, BARBARIAN_POKES=pokes,
               BARBARIAN_LOG=log, PINESY_HARNESS_PROBE=os.path.join(HERE, PROBE), PINESY_HARNESS_RUNS=OUT, **more)
    with open(os.path.join(OUT, 'n-%s.out' % name), 'w') as f:
        subprocess.run([sys.executable, os.path.join(HARNESS, 'run.py'), scn], env=env, stdout=f, stderr=subprocess.STDOUT)
    latest = os.path.join(OUT, 'n-' + name, 'latest')
    image = os.path.join(latest, 'sd.img')
    if os.path.exists(image):
        os.remove(os.path.realpath(image))
    return os.path.realpath(latest), log


if __name__ == '__main__':
    print(*run(sys.argv[1], float(sys.argv[2]), *sys.argv[3:]), sep='\n')
