# SPDX-License-Identifier: GPL-2.0-or-later
import sys, struct, bisect
sys.path.insert(0, '.')
from le import LE
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
le = LE(sys.argv[1]); code = le.image_fixed(1); base = le.objects[0]['base']
md = Cs(CS_ARCH_X86, CS_MODE_32)
def dis(addr, n=30, show=True):
    off = addr - base; out = []
    for i, ins in enumerate(md.disasm(code[off:off+n*12], addr)):
        out.append(ins)
        if show: print('  %08x  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
        if i + 1 >= n: break
    return out
targets = {}
for o in range(len(code) - 5):
    if code[o] == 0xE8:
        t = base + o + 5 + struct.unpack_from('<i', code, o + 1)[0]
        if base <= t < base + len(code): targets.setdefault(t, []).append(base + o)
ents = sorted(t for t in targets if len(targets[t]) >= 1)
def func_of(a): return ents[bisect.bisect_right(ents, a) - 1]
if __name__ == '__main__':
    for a in sys.argv[2:]:
        a = int(a, 16); f = func_of(a)
        print('addr %08x in func %08x, callers of func: %s' % (a, f, ' '.join('%08x(in %08x)' % (c, func_of(c)) for c in targets[f][:12])))
        dis(f, 40)
