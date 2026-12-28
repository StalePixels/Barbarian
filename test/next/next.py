#!/usr/bin/env python3
"""The build on the Next beside the rules on this computer, which rules.py compares
with the original.

usage: next.py [CASE ...]

Both start a fight with the same random numbers. The state must be the same in every
pass, and the passes must take the frames that the rules say.
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import look

sys.path.insert(0, os.path.join(look.ROOT, 'test', 'rules'))
import rules  # noqa: E402

DEMO = '7-7.4:23'
ONE = '7-7.4:24 10-10.4:1c 14-14.4:23'       # one player, Kempston, start
# part, seconds, keys, time of the pokes, setup for the host, level before the first fight
CASES = {
    'demo1': (1, 40, DEMO, 8.4, '80 80 65 ff', None),
    'demo2': (2, 40, DEMO, 8.4, '80 80 65 ff', None),
    'demo1-late': (1, 40, DEMO, 8.4, '80 80 65 6', 6),
    'one1': (1, 40, ONE, 15.5, '5 80 ff ff', None),
    'wizard': (1, 30, ONE, 15.5, '5 80 ff 7', 7),
}


def run(name):
    part, seconds, keys, at, setup, level = CASES[name]
    seed = 0x1234
    pokes = '%s:seed+0=34 %s:seed+1=12' % (at, at) + (' %s:level+0=%x' % (at, level) if level is not None else '')
    _, log = look.run('x-' + name, seconds, '1.5-1.8:%s ' % ('24' if part == 1 else '1c') + keys, '', pokes)
    with open(log) as f:
        theirs = [x.split() for x in f]
    if len(theirs) < 20:
        return name, 'NO LOG'
    ours = subprocess.run([os.path.join(rules.OUT, 'host'), rules.tape(part), str(part), str(len(theirs)), '%s %x' % (setup, seed)],
                          env=dict(os.environ, BARBARIAN_NEXT='1'), capture_output=True, text=True).stdout.splitlines()
    ours = [x.split() for x in ours if len(x) > 60]
    text = []
    for i, (a, b) in enumerate(zip(theirs, ours)):
        head = b[4] if b[4][2:4] != '00' else a[3]
        if a[2] != b[3] or a[4] != b[5] or a[5] != b[6]:
            text.append('PASS %d: %s, rules %s' % (i, a[2:6], b[3:7]))
            break
    else:
        i = min(len(theirs), len(ours))
        head = ''
    same = n = 0
    whole = [0, 0]
    for k in range(1, i):
        t = (float(theirs[k][0]) - float(theirs[k - 1][0])) * 50.3
        if t > 40:
            continue
        want = -(-int(ours[k][1]) // rules.FRAME)
        n += 1
        same += round(t) == want
        whole[0] += t
        whole[1] += want
    new = sum((int(b[9]) - int(a[9])) & 0xFFFF for a, b in zip(theirs, theirs[1:]))
    old = sum((int(b[11]) - int(a[11])) & 0xFF for a, b in zip(theirs, theirs[1:]) if float(b[0]) - float(a[0]) < 3)
    text.append('%d passes, frames as the rules say in %d%%, whole time %+.1f%%, tiles lost %s, pictures for each frame %.2f' % (
        i, 100 * same // max(n, 1), 100 * (whole[0] / max(whole[1], 1) - 1), theirs[-1][7], new / max(old, 1)))
    return name, '; '.join(text)


if __name__ == '__main__':
    rules.build()
    bad = 0
    with ThreadPoolExecutor(5) as pool:
        for name, text in pool.map(run, sys.argv[1:] or CASES):
            print('%-12s %s' % (name, text), flush=True)
            bad += any(w in text for w in ('PASS ', 'NO LOG'))
    sys.exit(bad > 0)
