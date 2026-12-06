#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Decode a savegame written with Ken's dfwrite() (KEN: CACHE1D.C:504, uncompress() at 610) and check its script
# block against script[] in a RAM snapshot of the same 1.5 EXE (dostrace.py --snapshot).
# Usage: savdec.py GAME0.SAV RAM_SNAPSHOT
import struct
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'trace'))
import dostrace, tracelib

# What saveplayer() writes before the script (2003: MENUES.C:544-585), in bytes. Structures are packed to 1 byte.
BEFORE_SCRIPT = dict(
    bv=4, multimode=4, name=19, volume=4, level=4, skill=4, thumbnail=160 * 100, numwalls=2, wall=8192 * 32,
    numsectors=2, sector=1024 * 40, sprite=4096 * 44, headspritesect=2 * 1025, prevspritesect=2 * 4096,
    nextspritesect=2 * 4096, headspritestat=2 * 1025, prevspritestat=2 * 4096, nextspritestat=2 * 4096,
    numcyclers=2, cyclers=12 * 256, ps=911 * 16, po=16 * 16, numanimwalls=2, animwall=6 * 512, msx=4 * 2048,
    msy=4 * 2048, spriteqloc=2, spriteqamount=2, spriteq=2 * 64, mirrorcnt=2, mirrorwall=2 * 64, mirrorsector=2 * 64,
    show2dsector=1024 >> 3, actortype=6144, boardfilename=128, numclouds=2, clouds=256, cloudx=256, cloudy=256)

def uncompress(buf):
    uncompleng, strtot = struct.unpack_from('<HH', buf)
    if strtot == 0:
        return buf[4:4 + uncompleng]
    pad = buf + bytes(8)
    b2 = list(range(256)) + [0] * 20000; b3 = list(range(256)) + [0] * 20000
    out = bytearray(); currstr, bitcnt, numbits, oneup = 256, 32, 8, 256
    while True:
        dat = (struct.unpack_from('<I', pad, bitcnt >> 3)[0] >> (bitcnt & 7)) & (oneup - 1)
        bitcnt += numbits
        if (dat & ((oneup >> 1) - 1)) > ((currstr - 1) & ((oneup >> 1) - 1)):
            dat &= (oneup >> 1) - 1; bitcnt -= 1
        b3[currstr] = dat
        stack = []
        while dat >= 256:
            stack.append(b2[dat]); dat = b3[dat]
        out.append(dat); out.extend(reversed(stack))
        b2[currstr - 1] = dat; b2[currstr] = dat
        currstr += 1
        if currstr > oneup:
            numbits += 1; oneup <<= 1
        if currstr >= strtot:
            break
    assert len(out) == uncompleng, (len(out), uncompleng)
    return bytes(out)

def decode(data):   # the file is a sequence of (16-bit length, compressed chunk)
    o = 0; out = []
    while o < len(data):
        leng = struct.unpack_from('<H', data, o)[0]
        out.append(uncompress(data[o + 2:o + 2 + leng])); o += 2 + leng
    assert o == len(data), 'trailing bytes'
    return b''.join(out)

def delta(b, size):   # dfwrite stores the first record as it is, then byte differences between records
    return b[:size] + bytes((b[i] - b[i - size]) & 255 for i in range(size, len(b)))

if __name__ == '__main__':
    stream = decode(open(sys.argv[1], 'rb').read())
    ram = open(sys.argv[2], 'rb').read()
    link = dostrace.VERSIONS['1.5']; words = tracelib.HIT_MAGICS[link['magic']]

    # script[] as the EXE holds it, then as saveplayer() stores it: a flag per word that points into script[],
    # and those words as byte offsets (2003: MENUES.C:586-599).
    base = link['script'] + struct.unpack('<I', dostrace.KRAND_RE.search(ram).group(1))[0] - link['randomseed']
    script = struct.unpack_from('<%dI' % words, ram, base)
    flags = bytes(base <= w < base + 4 * words for w in script)
    saved = struct.pack('<%dI' % words, *[w - base if f else w for w, f in zip(script, flags)])

    want = sum(BEFORE_SCRIPT.values())
    at_flags, at_script = stream.find(delta(flags, 1)), stream.find(delta(saved, 4))
    print('%d bytes decoded; pointer flags at %d, script at %d; the 2003 write order gives %d and %d' % (
        len(stream), at_flags, at_script, want, want + words))
    print('script[0..2] in the file: %d, %d, %d' % struct.unpack_from('<3I', saved))
    sys.exit(0 if (at_flags, at_script) == (want, want + words) else 1)
