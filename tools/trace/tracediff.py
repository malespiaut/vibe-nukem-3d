#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Compare two trace files, full or short form.

Exit 0 if equal, 1 otherwise (naming the first divergent tic, and for two full traces the
fields), 2 with a usage line if not given two files. A full trace is compared with a short one
through its short form.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tracelib import short_line, is_short  # noqa: E402


def main(argv):
    if len(argv) != 3:
        print('usage: tracediff.py A.trace B.trace', file=sys.stderr)
        return 2
    with open(argv[1]) as f:
        a = f.read().splitlines()
    with open(argv[2]) as f:
        b = f.read().splitlines()
    full = not is_short(a) and not is_short(b)
    # A file is short or full as a whole; a full file is hashed line by line.
    ka = a if is_short(a) or full else [short_line(x) for x in a]
    kb = b if is_short(b) or full else [short_line(x) for x in b]
    for i, (x, y) in enumerate(zip(ka, kb)):
        if x == y:
            continue
        if full:
            fx, fy = x.split()[1:], y.split()[1:]
            diff = [p.split('=')[0] for p, q in zip(fx, fy) if p != q]
            print('first divergence at tic %d: %s differ' % (i, ','.join(diff)))
        else:
            print('first divergence at tic %d' % i)
        print('  A: ' + x)
        print('  B: ' + y)
        return 1
    if len(a) != len(b):
        print('equal for %d tics, then lengths differ: %d vs %d'
              % (min(len(a), len(b)), len(a), len(b)))
        return 1
    print('identical: %d tics' % len(a))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
