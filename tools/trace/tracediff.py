#!/usr/bin/env python3
"""Compare two trace files, full or short form; exit 0 if equal, 1 otherwise, naming the first divergent tic
(and, for two full traces, the fields). A full trace is compared with a short one through its short form."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tracelib import short_line, is_short

def main(argv):
    a = open(argv[1]).read().splitlines(); b = open(argv[2]).read().splitlines()
    full = not is_short(a) and not is_short(b)
    ka = a if full else [l if is_short([l]) else short_line(l) for l in a]
    kb = b if full else [l if is_short([l]) else short_line(l) for l in b]
    for i, (x, y) in enumerate(zip(ka, kb)):
        if x == y:
            continue
        if full:
            fx, fy = x.split()[1:], y.split()[1:]
            diff = [p.split('=')[0] for p, q in zip(fx, fy) if p != q]
            print('first divergence at tic %d: %s differ' % (i, ','.join(diff)))
        else:
            print('first divergence at tic %d' % i)
        print('  A: ' + x); print('  B: ' + y)
        return 1
    if len(a) != len(b):
        print('equal for %d tics, then lengths differ: %d vs %d' % (min(len(a), len(b)), len(a), len(b)))
        return 1
    print('identical: %d tics' % len(a))
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv))
