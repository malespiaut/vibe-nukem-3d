#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Carry the harness's link addresses from one EXE to another built from nearly the same source.
# A data address is found through the code that refers to it: take each fixup site in the known EXE, the code around
# it with every fixup field zeroed, find that pattern in the other EXE, read the fixup target there. Majority wins.
# Usage: xferaddr.py 1.5/DUKE3D.EXE OTHER/DUKE3D.EXE   (prints candidates with their votes; addresses of 1.5 from dostrace.py)
import collections, re, struct, sys
from le import LE
import dostrace

def load(path):
    le = LE(path); base = le.objects[0]['base']
    code = bytearray(le.image(1)); fix = {}
    for on, off, st, tobj, toff in le.fixups():
        if on == 1 and st == 7 and 0 <= off <= len(code) - 4:
            fix[off] = le.objects[tobj - 1]['base'] + toff
            code[off:off + 4] = b'\0\0\0\0'
    return le, base, bytes(code), fix

kle, kbase, kcode, kfix = load(sys.argv[1]); ole, obase, ocode, ofix = load(sys.argv[2])
print('objects known:', [(hex(o['base']), hex(o['vsize'])) for o in kle.objects], 'other:', [(hex(o['base']), hex(o['vsize'])) for o in ole.objects])
K = dostrace.VERSIONS['1.5']; BEFORE, AFTER = 20, 24
by_target = collections.defaultdict(list)
for off, tgt in kfix.items(): by_target[tgt].append(off)

def data_addr(name, addr, span=0):
    votes = collections.Counter()
    for delta in range(0, span + 1):   # also references into the object (arrays, struct members)
        for off in by_target.get(addr + delta, [])[:400]:
            pat = kcode[off - BEFORE:off + AFTER]
            at = ocode.find(pat)
            if at < 0 or ocode.find(pat, at + 1) >= 0: continue
            if at + BEFORE in ofix: votes[ofix[at + BEFORE] - delta] += 1
    return votes.most_common(3)

def code_addr(addr, n=48):
    pat = kcode[addr - kbase:addr - kbase + n]; at = ocode.find(pat)
    return None if at < 0 or ocode.find(pat, at + 1) >= 0 else at + obase

for name in ('randomseed', 'head_operand', 'sprite', 'wall', 'sector', 'ps', 'hittype', 'script', 'totalclock', 'lockclock',
             'lastvisinc', 'cloudtotalclock', 'keydown', 'rand'):
    print('%-16s 1.5 %#x -> %s' % (name, K[name], [(hex(a), n) for a, n in data_addr(name, K[name], 8 if name in ('ps', 'sprite', 'wall', 'sector', 'hittype') else 0)]))
for name in ('krand', 'domovethings', 'preflip', 'flipped'):
    a = code_addr(K[name] - (16 if name in ('preflip', 'flipped') else 0), 40)
    print('%-16s 1.5 %#x -> %s' % (name, K[name], hex(a + (16 if name in ('preflip', 'flipped') else 0)) if a else None))
