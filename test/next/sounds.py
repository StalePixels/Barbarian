#!/usr/bin/env python3
"""The changes of the speaker on the Next beside those of the original.

The tune of the menu: each time between two changes, for the first seconds. The sounds
of a fight: each sound of the Next must have the times that the original's loop has for
one of the lists on the tape.
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import look

sys.path.insert(0, os.path.join(look.ROOT, 'test', 'rules'))
sys.path.insert(0, os.path.join(look.ROOT, 'tools', 'map'))
import rules  # noqa: E402
from orig import PARTS  # noqa: E402

LISTS = ({'swish': 0xBC6A, 'clash': 0xBC7E, 'block': 0xBC88, 'body': 0xBC54, 'cut': 0xBCA7, 'thud': 0xBCB1},
         {'swish': 0xBC48, 'clash': 0xBC34, 'block': 0xBC52, 'body': 0xBC1E, 'cut': 0xBC71, 'thud': 0xBC7B, 'bonus': 0xBC85})
PINESY = os.environ.get('PINESY', '/Applications/Pinesy.app/Contents/MacOS/Pinesy')


def read(path):
    with open(path) as f:
        return [(float(a), int(b)) for a, b in (x.split() for x in f if x.count(' ') == 1)]


def original():
    out = os.path.join(look.OUT, 's-original')
    os.makedirs(out, exist_ok=True)
    env = dict(os.environ, BARBARIAN_SPEAKER=out + '/log', BARBARIAN_ORIGINAL=rules.tape(1), SDL_VIDEODRIVER='dummy')
    subprocess.run(['timeout', '-k', '5', '50', PINESY, '--', 'spectrum', '-rompath', rules.os.environ['BARBARIAN_ROMS'], '-video', 'none', '-sound', 'none',
                    '-nothrottle', '-skip_gameinfo', '-noplugins', '-autoboot_script', os.path.join(look.HERE, 'speaker.lua'), '-autoboot_delay', '0',
                    '-seconds_to_run', '22', '-cfg_directory', out, '-nvram_directory', out, '-snapshot_directory', out], env=env, capture_output=True)
    return read(out + '/log')


def ours(name, part, seconds, keys):
    log = os.path.join(look.OUT, 's-%s.speaker' % name)
    os.environ['BARBARIAN_LOOK'] = os.path.join(look.HERE, 'look.lua')
    subprocess.run([sys.executable, '-c', 'import look, sys; look.PROBE = "speaker.lua"; look.run(*eval(sys.argv[1]))', repr(('s-' + name, seconds, keys))],
                   env=dict(os.environ, BARBARIAN_SPEAKER=log), cwd=look.HERE)
    return read(log)


def gaps(edges):
    return [b[0] - a[0] for a, b in zip(edges, edges[1:])]


def tune():
    with ThreadPoolExecutor(2) as pool:
        a, b = pool.submit(original), pool.submit(ours, 'tune', 1, 22, '1.5-1.8:24')
        a, b = gaps(a.result()), gaps(b.result())
    # both from the first long run of changes
    n = min(len(a), len(b), 40000)
    bad = [i for i in range(n) if abs(a[i] - b[i]) > 12 and a[i] < 20000]
    whole = sum(b[:n]) / sum(a[:n]) - 1
    print('tune: %d changes, %d with another time, whole time %+.2f%%' % (n, len(bad), 100 * whole), [(i, round(a[i]), round(b[i])) for i in bad[:5]])
    return n < 5000 or len(bad) > n / 200


def fight(part):
    edges = ours('fight%d' % part, part, 40, '1.5-1.8:%s 7-7.4:23' % ('24' if part == 1 else '1c'))
    want = {}
    m = PARTS[part - 1].MEM
    for name, at in LISTS[part - 1].items():
        t = []
        while m[at]:
            t += [25 * m[at] + 98, 25 * m[at] + 28]
            at += 1
        want[name] = t[1:]          # from the first change on
    sounds, run = [], []
    for (t, on), g in zip(edges, gaps(edges) + [1e9]):
        run.append(g)
        if g > 9000 and not on:
            sounds.append(run[:-1])
            run = []
    found, bad = {}, 0
    for s in sounds:
        best = min(want, key=lambda k: sum(abs(x - y) for x, y in zip(s, want[k])) / max(1, min(len(s), len(want[k]))) + 1e5 * (len(s) != len(want[k])))
        off = max([abs(x - y) for x, y in zip(s, want[best])] or [0])
        if len(s) != len(want[best]) or off > 60:
            if len(s) > 200:
                continue            # the tune
            bad += 1
            print('  not a sound of the original:', len(s), [round(x) for x in s[:8]], best, [round(x) for x in want[best][:8]])
        else:
            found[best] = max(found.get(best, 0), off)
    print('part %d: %d sounds, %d wrong, largest difference in T-states:' % (part, len(sounds), bad), {k: round(v) for k, v in found.items()})
    return bad > 0 or not found


if __name__ == '__main__':
    os.environ.get('BARBARIAN_ROMS') or sys.exit('BARBARIAN_ROMS: the folder that has the spectrum ROM set of MAME')
    with ThreadPoolExecutor(3) as pool:
        jobs = [pool.submit(tune), pool.submit(fight, 1), pool.submit(fight, 2)]
        sys.exit(any([j.result() for j in jobs]))
