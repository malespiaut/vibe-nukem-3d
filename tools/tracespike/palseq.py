#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Fades: the palettes the DOS game wrote to the VGA DAC (dostrace.py --qemu-args "-trace vga_std_write_io -D LOG")
# against those the scratch build gave to its video layer (DN3D_PALLOG=FILE), 6 bits per component on both sides.
# Repeats of the same palette are dropped; both lists are lined up on the first palette they share.
# Usage: palseq.py DOS_LOG PORT_PALLOG. Exit 0 if the shorter list equals the start of the longer one.
import re, sys

def dos_palettes(path):
    pal = bytearray(768); pos = 768; out = []
    for m in re.finditer(r'addr 0x3c([89]), val (0x[0-9a-f]+)', open(path).read()):
        value = int(m.group(2), 16)
        if m.group(1) == '8':   # DAC write index
            pos = value * 3
            continue
        if pos >= 768:
            continue
        pal[pos] = value; pos += 1
        if pos == 768:   # entry 255 written: one palette is complete
            out.append(bytes(pal))
    return out

def port_palettes(path):   # 1024-byte records of b, g, r, 0
    d = open(path, 'rb').read()
    return [bytes(d[o + i * 4 + 2 - c] for i in range(256) for c in range(3)) for o in range(0, len(d), 1024)]

def distinct_runs(seq):
    return [p for i, p in enumerate(seq) if i == 0 or seq[i - 1] != p]

if __name__ == '__main__':
    dos, port = distinct_runs(dos_palettes(sys.argv[1])), distinct_runs(port_palettes(sys.argv[2]))
    first = next(i for i, p in enumerate(dos) if p in port)
    a, b = dos[first:], port[port.index(dos[first]):]
    equal = 0
    while equal < min(len(a), len(b)) and a[equal] == b[equal]:
        equal += 1
    print('before the first shared palette: DOS %d, port %d' % (first, len(port) - len(b)))
    print('from it on: DOS %d, port %d, equal for the first %d' % (len(a), len(b), equal))
    sys.exit(0 if equal == min(len(a), len(b)) else 1)
