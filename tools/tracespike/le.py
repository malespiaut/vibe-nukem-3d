#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Minimal LE (linear executable) reader for DOS/4GW-bound Watcom EXEs.
Usage: le.py EXE            -> print header/objects
As module: LE(path).objects, .image(objno) -> bytes with fixups NOT applied, .fixups()"""
import struct, sys

class LE:
    def __init__(self, path):
        self.d = d = open(path, 'rb').read()
        # find LE header: 'LE' 0 0 (byte order, word order little), format level 0, cpu 2 (386), os 1
        off = 0
        self.le = None
        while True:
            off = d.find(b'LE\x00\x00\x00\x00\x00\x00', off)
            if off < 0: break
            cpu, osv = struct.unpack_from('<HH', d, off + 8)
            if cpu in (2, 3) and osv in (1, 2, 3, 4):
                self.le = off; break
            off += 1
        if self.le is None: raise SystemExit('no LE header')
        h = self.le
        g = lambda o, f='<I': struct.unpack_from(f, d, h + o)[0]
        self.npages = g(0x14); self.eip_obj = g(0x18); self.eip = g(0x1c)
        self.esp_obj = g(0x20); self.esp = g(0x24); self.pagesize = g(0x28)
        self.lastpage = g(0x2c); self.objtab = g(0x40); self.nobj = g(0x44)
        self.pagemap = g(0x48); self.fixpagetab = g(0x68); self.fixrectab = g(0x6c)
        self.datapages = g(0x80)  # from start of file (of the MZ that holds this LE)
        # the LE's own MZ stub start: data pages offset is relative to that file start
        # find the MZ start: search backwards for an MZ whose e_lfanew == h - mz
        self.mz = 0
        for mz in range(h, -1, -1):
            if d[mz:mz+2] == b'MZ' and struct.unpack_from('<I', d, mz + 0x3c)[0] == h - mz:
                self.mz = mz; break
        self.objects = []
        for i in range(self.nobj):
            vsize, base, flags, pidx, pcnt, _ = struct.unpack_from('<6I', d, h + self.objtab + i * 24)
            self.objects.append(dict(no=i+1, vsize=vsize, base=base, flags=flags, pidx=pidx, pcnt=pcnt))

    def image(self, objno):
        o = self.objects[objno - 1]
        out = bytearray(o['vsize'])
        for p in range(o['pcnt']):
            pg = o['pidx'] + p  # 1-based logical page
            e = self.d[self.le + self.pagemap + (pg - 1) * 4: self.le + self.pagemap + pg * 4]
            pageno = (e[0] << 16) | (e[1] << 8) | e[2]   # LE: 24-bit big-endian page number
            foff = self.mz + self.datapages + (pageno - 1) * self.pagesize
            n = self.lastpage if pg == self.npages else self.pagesize
            chunk = self.d[foff:foff + n]
            dst = p * self.pagesize
            chunk = chunk[:max(0, o['vsize'] - dst)]
            out[dst:dst + len(chunk)] = chunk
        return bytes(out)

    def fixups(self):
        """Yield (objno, offset_in_obj, srctype, target_objno, target_off) for internal fixups."""
        d = self.d; h = self.le
        pt = h + self.fixpagetab; rt = h + self.fixrectab
        for o in self.objects:
            for p in range(o['pcnt']):
                pg = o['pidx'] + p
                a, b = struct.unpack_from('<II', d, pt + (pg - 1) * 4)
                q = rt + a; end = rt + b
                while q < end:
                    st, fl = d[q], d[q+1]; q += 2
                    if st & 0x20:
                        cnt = d[q]; q += 1; srcs = None
                    else:
                        srcs = [struct.unpack_from('<h', d, q)[0]]; q += 2
                    assert fl & 3 == 0, 'non-internal fixup %x' % fl
                    if fl & 0x40: tobj = struct.unpack_from('<H', d, q)[0]; q += 2
                    else: tobj = d[q]; q += 1
                    if (st & 0xf) == 2: toff = 0
                    elif fl & 0x10: toff = struct.unpack_from('<I', d, q)[0]; q += 4
                    else: toff = struct.unpack_from('<H', d, q)[0]; q += 2
                    if srcs is None:
                        srcs = list(struct.unpack_from('<%dh' % cnt, d, q)); q += 2 * cnt
                    for s_ in srcs:
                        yield o['no'], p * self.pagesize + s_, st & 0xf, tobj, toff

    def image_fixed(self, objno):
        img = bytearray(self.image(objno))
        for on, off, st, tobj, toff in self.fixups():
            if on != objno or off < 0 or off + 4 > len(img): continue
            tgt = self.objects[tobj - 1]['base'] + toff
            if st == 7: struct.pack_into('<I', img, off, tgt)
            elif st == 8: struct.pack_into('<i', img, off, tgt - (self.objects[objno-1]['base'] + off + 4))
        return bytes(img)

if __name__ == '__main__':
    le = LE(sys.argv[1])
    print('LE at 0x%x mz at 0x%x pages %d pagesize %d eip %d:%08x esp %d:%08x datapages 0x%x' % (
        le.le, le.mz, le.npages, le.pagesize, le.eip_obj, le.eip, le.esp_obj, le.esp, le.datapages))
    for o in le.objects:
        print('obj %(no)d base %(base)08x vsize %(vsize)08x flags %(flags)04x pages %(pidx)d+%(pcnt)d' % o)
    import collections
    c = collections.Counter((on, st, tobj) for on, off, st, tobj, toff in le.fixups())
    for k in sorted(c): print('fixups obj %d srctype %d -> obj %d: %d' % (*k, c[k]))
