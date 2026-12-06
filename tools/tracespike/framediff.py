#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Compare one 320x200 frame of DUKE3D.EXE with the same frame of the port.

    framediff.py DOS_PREFIX.TIC PORT_PREFIX.TIC.frame [OUT.png]

DOS_PREFIX.TIC.vga and .ppm come from dostrace.py --frames, the .frame file from the port's DN3D_FRAME hook.
Compares palette indexes pixel by pixel, then the colours of the indexes in use (6 bits per channel).
OUT.png, if given: DOS frame, port frame, differing pixels in white, side by side. Exit status 1 if they differ."""
import re, sys, struct, zlib

W, H = 320, 200

def read_ppm(path):
    d = open(path, 'rb').read()
    m = re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s', d)   # exactly one whitespace byte ends the header
    assert m, 'not a binary PPM'
    w, h = int(m.group(1)), int(m.group(2))
    assert len(d) - m.end() == w * h * 3, 'PPM pixel data has the wrong size'
    return w, h, d[m.end():]

def write_png(path, w, h, rgb):
    raw = b''.join(b'\0' + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h))
    chunk = lambda t, b: struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>2I5B', w, h, 8, 2, 0, 0, 0))
                           + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))

dos = open(sys.argv[1] + '.vga', 'rb').read()
pw, ph, ppm = read_ppm(sys.argv[1] + '.ppm')
port = open(sys.argv[2], 'rb').read()
assert len(dos) == W * H and len(port) == W * H + 1024 and pw % W == 0 and ph % H == 0
port_idx, port_pal = port[:W * H], port[W * H:]

# The DOS palette, from what QEMU displays: one colour per index, or the index read is not what was displayed.
dos_pal = {}
for i, c in enumerate(dos):
    o = ((i // W) * (ph // H) * pw + (i % W) * (pw // W)) * 3
    rgb6 = tuple(v >> 2 for v in ppm[o:o + 3])
    assert dos_pal.setdefault(c, rgb6) == rgb6, 'index %d shown in two colours: VGA memory and display disagree' % c

bad = [i for i in range(W * H) if dos[i] != port_idx[i]]
pal_bad = [c for c in sorted(dos_pal) if dos_pal[c] != (port_pal[c * 4 + 2], port_pal[c * 4 + 1], port_pal[c * 4])]
print('pixels differing: %d of %d' % (len(bad), W * H))
if bad:
    xs, ys = [i % W for i in bad], [i // W for i in bad]
    print('  inside x %d..%d, y %d..%d' % (min(xs), max(xs), min(ys), max(ys)))
    for i in bad[:8]:
        print('  (%d,%d): DOS index %d, port %d' % (i % W, i // W, dos[i], port_idx[i]))
print('palette entries differing among the %d in use: %d' % (len(dos_pal), len(pal_bad)))
for c in pal_bad[:4]:
    print('  index %d: DOS %s, port %s' % (c, dos_pal[c], (port_pal[c * 4 + 2], port_pal[c * 4 + 1], port_pal[c * 4])))

if len(sys.argv) > 3:
    rgb = lambda pal, c: bytes(min(255, v * 4) for v in pal(c))
    badset = set(bad); img = bytearray()
    for y in range(H):
        for src in ('dos', 'port', 'diff'):
            for x in range(W):
                i = y * W + x
                if src == 'dos': img += rgb(lambda c: dos_pal[c], dos[i])
                elif src == 'port': img += rgb(lambda c: (port_pal[c * 4 + 2], port_pal[c * 4 + 1], port_pal[c * 4]), port_idx[i])
                else: img += b'\xff\xff\xff' if i in badset else b'\0\0\0'
    write_png(sys.argv[3], W * 3, H, bytes(img))
sys.exit(1 if bad or pal_bad else 0)
