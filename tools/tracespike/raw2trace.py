#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Turn a raw per-tic state stream (port DN3D_TRACE file or dostrace.py output) into trace lines.
Usage: raw2trace.py RAW OUT.trace [--dump-tic N ...]"""
import struct
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'trace'))
from tracelib import *
raw, out = sys.argv[1], sys.argv[2]
dumps = [int(x) for x in sys.argv[4::2]] if len(sys.argv) > 3 else []
f = open(raw, 'rb'); o = open(out, 'w'); tic = 0
while True:
    h = f.read(24)
    if len(h) < 24: break
    magic, seed, numsectors, numwalls, nplayers, reccnt = struct.unpack('<6I', h)
    assert magic in PS_SIZES, 'bad magic at tic %d' % tic
    words = HIT_MAGICS.get(magic, 0)   # 0: a record without hittype[]
    script = struct.unpack('<I', f.read(4))[0] if words else 0
    players = [canon_ps(f.read(PS_SIZES[magic])) for _ in range(nplayers)]
    spr = f.read(MAXSPRITES * 44); sec = f.read(numsectors * 40); wal = f.read(numwalls * 32)
    hit = f.read(MAXSPRITES * HIT_SIZE) if words else None
    o.write(trace_line(tic, seed, players, spr, sec, wal, hit, script, words) + '\n')
    if tic in dumps: dump(out, tic, players, spr, sec, wal, hit, script, words)
    tic += 1
print('%d tics' % tic, file=sys.stderr)
