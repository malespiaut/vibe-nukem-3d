#!/usr/bin/env python3
"""Compare two trace files; exit 0 if equal, 1 otherwise, naming the first divergent tic and fields."""
import sys
a = open(sys.argv[1]).read().splitlines(); b = open(sys.argv[2]).read().splitlines()
for i, (x, y) in enumerate(zip(a, b)):
    if x != y:
        fx, fy = x.split()[1:], y.split()[1:]
        diff = [p.split('=')[0] for p, q in zip(fx, fy) if p != q]
        print('first divergence at tic %d: %s differ' % (i, ','.join(diff)))
        print('  A: ' + x); print('  B: ' + y)
        sys.exit(1)
if len(a) != len(b):
    print('equal for %d tics, then lengths differ: %d vs %d' % (min(len(a), len(b)), len(a), len(b))); sys.exit(1)
print('identical: %d tics' % len(a))
