#!/usr/bin/env python3
"""The rules in C beside the original, pass by pass.

usage: rules.py [CASE ...]     all cases when there is no name

Both start a fight with the same random numbers, controls and pokes. The three
figures, the head, the clock, the level and the score must be the same in every
pass, and the time close. The original runs in MAME's Spectrum: BARBARIAN_ROMS is
the folder with its ROM sets.
"""
import os
import random
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, 'build', 'test')
FRAME = 69888


def tape(part):
    return os.path.join(ROOT, 'original', 'Barbarian Part%d.TAP' % part)


def play(seed, passes, fire=4, both=False):
    """Random directions and blows, held for some passes."""
    r, p, out = random.Random(seed), 0, []
    one = lambda: r.choice([0, 1, 2, 4, 8, 5, 6, 9, 10, 1, 2]) | (16 if r.randrange(10) < fire else 0)
    while p < passes:
        out.append('%d:%x,%x' % (p, one(), one() if both else 0))
        p += r.randrange(2, 12)
    return ' '.join(out)


# part, passes, setup (controls, timer, level, seed), keys, pokes
CASES = {
    'demo1': (1, 3000, '80 80 65 ff 1234', '', ''),
    'demo1b': (1, 3000, '80 80 65 3 77', '', ''),
    'demo2': (2, 3000, '80 80 65 ff 4321', '', ''),
    'demo2b': (2, 3000, '80 80 65 5 99', '', ''),
    'demo1c': (1, 4000, '80 80 65 6 501', '', ''),
    'demo1d': (1, 4000, '80 80 65 1 502', '', ''),
    'demo2c': (2, 4000, '80 80 65 6 503', '', ''),
    'demo2d': (2, 4000, '80 80 65 2 504', '', ''),
    'one1': (1, 2500, '5 80 ff ff 11', play(1, 2500), ''),
    'one1b': (1, 2500, '5 80 ff 3 12', play(2, 2500, 6), ' '.join('%d:b560=0d' % p for p in range(50, 2500, 50))),
    'one2': (2, 2500, '5 80 ff ff 13', play(3, 2500), ''),
    'one2b': (2, 2500, '5 80 ff 6 14', play(4, 2500, 7), ' '.join('%d:b560=0d' % p for p in range(50, 2500, 50))),
    'two': (2, 2500, '5 2 5a ff 15', play(5, 2500, 5, True), ''),
    'two-b': (2, 2500, '5 2 5a ff 16', play(6, 2500, 7, True), ''),
    'two-c': (2, 2500, '5 2 5a ff 17', play(7, 2500, 8, True), ''),
    'time': (2, 900, '5 2 3 ff 18', play(8, 900, 0, True), ''),
    'wizard': (1, 600, '5 80 ff 7 19', '0:1,0', ''),
    'wizard-duck': (1, 900, '5 80 ff 7 20', play(9, 900, 0), ''),
    'wizard-jump': (1, 900, '5 80 ff 7 21', play(10, 900, 0), ''),
    'wizard-win': (1, 600, '5 80 ff 7 22', '0:1,0', '20:b55c=11'),
}


def run(name):
    part, passes, setup, keys, pokes = CASES[name]
    log = os.path.join(OUT, name + '.log')
    if os.path.exists(log):
        os.remove(log)
    env = dict(os.environ, BARBARIAN_TAP=tape(part), BARBARIAN_LOG=log, BARBARIAN_PART=str(part), BARBARIAN_PASSES=str(passes),
               BARBARIAN_SETUP=setup, BARBARIAN_KEYS=keys, BARBARIAN_POKES=pokes)
    said = subprocess.run([os.path.join(HERE, 'original.sh')], env=env, capture_output=True, text=True)
    if not os.path.exists(log):
        return name, 'NO LOG ' + said.stdout + said.stderr
    with open(log) as f:
        theirs = f.read().splitlines()
    ours = subprocess.run([os.path.join(OUT, 'host'), tape(part), str(part), str(passes), setup, keys, pokes],
                          capture_output=True, text=True).stdout.splitlines()
    with open(os.path.join(OUT, name + '.host'), 'w') as f:
        f.write('\n'.join(ours))
    text, before = [], bytes(27)
    for i, (a, b) in enumerate(zip(theirs, ours)):
        d = differ(a, b, before)
        if d:
            text.append('PASS %d: %s' % (i, d))
            break
        if len(a.split()) > 4:
            before = bytes.fromhex(a.split()[2])
    else:
        i = min(len(theirs), len(ours))
        if len(theirs) != len(ours):
            text.append('LENGTH %d and %d' % (len(theirs), len(ours)))
    text.append('%d passes, ends with %s' % (i, theirs[-1].split()[0]))
    text.append(times(theirs[:i], ours[:i]))
    return name, '; '.join(text)


NAMES = [('p%d.%s' % (m, f)) for m in (1, 2, 3) for f in ('ctl', 'in', 'dir', 'x', 'anim', 'anim', 'act', 'energy', 'pose')]


def differ(a, b, before):
    a, b = a.split(), b.split()
    if len(a) < 5 or len(b) < 5:
        return '' if a[0] == b[0] else '%s and %s' % (a[0], b[0])
    out = []
    x, y = bytes.fromhex(a[2]), bytes.fromhex(b[3])
    for i, other in ((1, 17), (10, 8)):
        # what the computer wants against a late pose. Most of these reads are never used, and an
        # input that is used shows in the act
        if x[i - 1] & 0x80 and max(x[other], before[other]) >= 0x5A:
            x, y = x[:i] + b'\0' + x[i + 1:], y[:i] + b'\0' + y[i + 1:]
    out += ['%s %02x, ours %02x' % (NAMES[i], x[i], y[i]) for i in range(27) if x[i] != y[i]]
    h = bytes.fromhex(a[3])
    head = '%02x%02x' % (h[0], h[1])
    if h[1]:
        head += ''.join('%02x%02x' % (h[i + 1], h[i]) for i in (2, 4)) + '%04x' % ((h[6] | h[7] << 8) - 0x5E00)
        if head != b[4]:
            out.append('head %s, ours %s' % (head, b[4]))
    elif b[4][2:4] != '00':
        out.append('head %s, ours %s' % (head, b[4]))
    if a[4] != b[5]:
        out.append('dist cross level timer ticks arena finale low %s, ours %s' % (a[4], b[5]))
    if a[5] != b[6]:
        out.append('score %s, ours %s' % (a[5], b[6]))
    return ', '.join(out[:6])


def times(a, b):
    a, b = [x.split() for x in a], [x.split() for x in b]
    a = [x for x in a if len(x) > 4]
    b = [x for x in b if len(x) > 4]
    if len(a) < 3:
        return 'too short for a time'
    same = near = n = theirs = ours = 0
    for i in range(1, min(len(a), len(b))):
        t = round((float(a[i][1]) - float(a[i - 1][1])) * 3.5e6 / FRAME)
        if t > 60 or a[i][4][4:6] != a[i - 1][4][4:6]:
            continue            # a new fight
        o = -(-int(b[i][1]) // FRAME)
        n += 1
        same += t == o
        near += abs(t - o) < 2
        theirs += t
        ours += o
    return 'frames equal in %d%% of the passes, within 1 in %d%%, whole time %+.1f%%' % (100 * same // n, 100 * near // n, 100 * (ours / theirs - 1))


def build():
    os.makedirs(OUT, exist_ok=True)
    own = '.%d' % os.getpid()               # two tests can build at the same time
    src = os.path.join(ROOT, 'src')
    subprocess.run(['cc', '-O1', '-Wall', '-Wextra', '-DHOST', '-I' + src, '-o', os.path.join(OUT, 'host' + own), os.path.join(HERE, 'host.c'),
                    os.path.join(src, 'play', 'rules.c'), os.path.join(src, 'game', 'shared.c')], check=True)
    os.replace(os.path.join(OUT, 'host' + own), os.path.join(OUT, 'host'))


if __name__ == '__main__':
    os.environ.get('BARBARIAN_ROMS') or sys.exit('BARBARIAN_ROMS: the folder that has the spectrum ROM set of MAME')
    build()
    bad = 0
    with ThreadPoolExecutor(8) as pool:
        for name, text in pool.map(run, sys.argv[1:] or CASES):
            print('%-12s %s' % (name, text), flush=True)
            bad += any(w in text for w in ('PASS ', 'NO LOG', 'LENGTH'))
    sys.exit(bad > 0)
