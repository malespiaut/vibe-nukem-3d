#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Field-level diff of two raw state dumps written by --dump-tic. Usage: dumpdiff.py A.trace B.trace TIC"""
import struct, sys
SPRITE = [('x','i'),('y','i'),('z','i'),('cstat','h'),('picnum','h'),('shade','b'),('pal','B'),('clipdist','B'),
          ('filler','B'),('xrepeat','B'),('yrepeat','B'),('xoffset','b'),('yoffset','b'),('sectnum','h'),
          ('statnum','h'),('ang','h'),('owner','h'),('xvel','h'),('yvel','h'),('zvel','h'),('lotag','h'),
          ('hitag','h'),('extra','h')]
SECTOR = [('wallptr','h'),('wallnum','h'),('ceilingz','i'),('floorz','i'),('ceilingstat','h'),('floorstat','h'),
          ('ceilingpicnum','h'),('ceilingheinum','h'),('ceilingshade','b'),('ceilingpal','B'),('ceilingxpanning','B'),
          ('ceilingypanning','B'),('floorpicnum','h'),('floorheinum','h'),('floorshade','b'),('floorpal','B'),
          ('floorxpanning','B'),('floorypanning','B'),('visibility','B'),('filler','B'),('lotag','h'),('hitag','h'),('extra','h')]
WALL = [('x','i'),('y','i'),('point2','h'),('nextwall','h'),('nextsector','h'),('cstat','h'),('picnum','h'),
        ('overpicnum','h'),('shade','b'),('pal','B'),('xrepeat','B'),('yrepeat','B'),('xpanning','B'),('ypanning','B'),
        ('lotag','h'),('hitag','h'),('extra','h')]
def diff(name, fields, a, b, limit=12, only=None):
    fmt = '<' + ''.join(t for _, t in fields); size = struct.calcsize(fmt); n = 0
    for i in (only if only is not None else range(min(len(a), len(b)) // size)):
        ra, rb = a[i*size:(i+1)*size], b[i*size:(i+1)*size]
        if ra != rb:
            va, vb = struct.unpack(fmt, ra), struct.unpack(fmt, rb)
            d = ['%s %d->%d' % (f[0], x, y) for f, x, y in zip(fields, va, vb) if x != y]
            same = dict(zip((f[0] for f in fields), va))
            extra = ' [picnum %d statnum %d]' % (same['picnum'], same['statnum']) if name == 'sprite' else ''
            if n < limit: print('  %s[%d]%s: %s' % (name, i, extra, ', '.join(d)))
            n += 1
    print('%s: %d records differ' % (name, n))
A, B, tic = sys.argv[1], sys.argv[2], sys.argv[3]
rd = lambda p, k: open('%s.tic%s.%s' % (p, tic, k), 'rb').read()
diff('sprite', SPRITE, rd(A, 'sprite'), rd(B, 'sprite'))
diff('sector', SECTOR, rd(A, 'sector'), rd(B, 'sector'))
diff('wall', WALL, rd(A, 'wall'), rd(B, 'wall'))
HIT = [('cgg','B'),('picnum','h'),('ang','h'),('extra','h'),('owner','h'),('movflag','h'),('tempang','h'),
       ('actorstayput','h'),('dispicnum','h'),('timetosleep','h'),('floorz','i'),('ceilingz','i'),('lastvx','i'),
       ('lastvy','i'),('bposx','i'),('bposy','i'),('bposz','i')] + [('t%d' % k, 'i') for k in range(6)]
import os
if os.path.exists('%s.tic%s.hit' % (A, tic)) and os.path.getsize('%s.tic%s.hit' % (A, tic)):
    live = [i for i in range(4096) if struct.unpack_from('<h', rd(A, 'sprite'), i * 44 + 26)[0] != 1024]
    diff('hit', HIT, rd(A, 'hit'), rd(B, 'hit'), only=live)
from tracelib import PS_LAYOUTS
pa, pb = rd(A, 'ps'), rd(B, 'ps')
# 1.3D, else 1.5 and 1.4: a dump of 911-byte records is a multiple of 1362 only from 1362 players
size = 1362 if len(pa) % 1362 == 0 else 911
for pl in range(len(pa) // size):
    for name, off, sz, n in PS_LAYOUTS[size]:
        for k in range(n):
            o = pl * size + off + k * sz
            if pa[o:o+sz] != pb[o:o+sz]:
                va = int.from_bytes(pa[o:o+sz], 'little', signed=True); vb = int.from_bytes(pb[o:o+sz], 'little', signed=True)
                print('  ps[%d].%s%s: %d -> %d' % (pl, name, '[%d]' % k if n > 1 else '', va, vb))
