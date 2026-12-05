# SPDX-License-Identifier: GPL-2.0-or-later
import os, random, struct, subprocess, sys, tempfile, unittest, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tracelib as T
from psfields import PS_FIELDS

HERE = os.path.dirname(os.path.abspath(__file__))
rnd = random.Random(1)

def rec(n):
    return bytearray(rnd.randrange(256) for _ in range(n))

def changed(a, b):
    return {i for i in range(len(a)) if a[i] != b[i]}

def field(name):
    f = [x for x in PS_FIELDS if x[0] == name][0]
    return set(range(f[1], f[1] + f[2] * f[3]))

class Masks(unittest.TestCase):
    def test_ps15(self):
        ps = bytes(rec(T.PS_SIZE))
        want = set().union(*(field(n) for n in T.NOT_SIM))
        self.assertTrue(changed(ps, T.canon_ps(ps)) <= want)
        self.assertEqual(changed(ps, T.canon_ps(ps)), {i for i in want if ps[i]})

    def test_ps13(self):
        ps = bytes(rec(T.PS13_SIZE))
        self.assertEqual(changed(ps, T.canon_ps(ps)), {i for i in range(616, 620) if ps[i]})

    def test_ps_other_size_untouched(self):
        ps = bytes(rec(100))
        self.assertEqual(T.canon_ps(ps), ps)

    def sprite(self, picnum, lotag=0, yvel=0):
        b = rec(44)
        struct.pack_into('<h', b, 14, picnum); struct.pack_into('<h', b, 38, lotag)
        struct.pack_into('<h', b, 34, yvel); b[19] = b[23] = 0xaa
        return bytes(b)

    def test_sprite_filler_only(self):
        s = self.sprite(100)
        self.assertEqual(changed(s, T.canon_sprite(s, 0)), {19})

    def test_sprite_player_yoffset(self):
        s = self.sprite(T.APLAYER)
        self.assertEqual(changed(s, T.canon_sprite(s, 0)), {19, 23})

    def test_sprite_camera_clamp(self):
        for yvel, out in ((-500, -100), (250, 300), (50, 50)):
            s = self.sprite(T.SECTOREFFECTOR, 27, yvel)
            c = T.canon_sprite(s, 0)
            self.assertEqual(struct.unpack_from('<h', c, 34)[0], out)
            self.assertTrue(changed(s, c) <= {19, 34, 35})
        s = self.sprite(T.SECTOREFFECTOR, 26, 500)   # other lotag: no clamp
        self.assertEqual(changed(s, T.canon_sprite(s, 0)), {19})

    def test_sector_clouds(self):
        sec = bytearray(rec(80))
        for o in (0, 40):
            struct.pack_into('<3h', sec, o + 12, 1, 0, T.CLOUDYSKIES)
        sec[22:24] = b'\1\1'; sec[62:64] = b'\1\1'
        sec[40 + 12:40 + 14] = struct.pack('<h', 0)   # second sector: not a cloud sky
        out = T.canon_sectors(bytes(sec))
        self.assertEqual(changed(sec, out), {22, 23})

    def hit(self, picnum, extra):
        spr = bytearray(rec(44)); struct.pack_into('<h', spr, 14, picnum)
        h = rec(71); struct.pack_into('<h', h, 5, extra)
        for o in range(47, 71, 4):
            struct.pack_into('<I', h, o, 0x1234567 + o)   # outside script[]
        return bytes(spr), bytes(h)

    def test_hit_dispicnum_and_ang(self):
        spr, h = self.hit(100, 5)
        self.assertEqual(changed(h, T.canon_hit(h, spr, 0, 0, 0)), {15, 16})
        spr, h = self.hit(100, -1)
        self.assertEqual(changed(h, T.canon_hit(h, spr, 0, 0, 0)), {3, 4, 15, 16})

    def test_hit_musicandsfx(self):
        spr, h = self.hit(T.MUSICANDSFX, 5)
        want = {15, 16} | set(range(47, 55)) | set(range(63, 67))
        self.assertEqual(changed(h, T.canon_hit(h, spr, 0, 0, 0)), want)

    def test_hit_script_pointer(self):
        spr, h = self.hit(100, 5)
        h = bytearray(h); struct.pack_into('<I', h, 51, 0x5000 + 12)
        c = T.canon_hit(bytes(h), spr, 0, 0x5000, 100)
        self.assertEqual(struct.unpack_from('<I', c, 51)[0], 0x80000003)
        self.assertEqual(changed(h, c), {15, 16, 51, 52, 54})   # byte 53 is 0 before and after

class Crc(unittest.TestCase):
    def state(self):
        rnd.seed(7)
        spr = bytearray(4096 * 44)
        for i in range(4096):
            struct.pack_into('<h', spr, i * 44 + 26, T.MAXSTATUS)
        for i in (3, 9):
            struct.pack_into('<h', spr, i * 44 + 26, 1)
        return {'ps': bytearray(rec(T.PS_SIZE)), 'spr': spr, 'sec': bytearray(rec(80)),
                'wal': bytearray(rec(64)), 'hit': bytearray(rec(2 * 4096 * 71))}

    def line(self, st):
        return T.trace_line(5, 0xabc, [bytes(st['ps'])], bytes(st['spr']), bytes(st['sec']),
                            bytes(st['wal']), bytes(st['hit']))

    def columns_changed(self, key, index):
        st = self.state()
        base = self.line(st).split()
        st[key][index] ^= 1
        new = self.line(st).split()
        return [a.split('=')[0] for a, b in zip(base, new) if a != b]

    def test_unmasked_byte_changes_crc(self):
        self.assertEqual(self.columns_changed('ps', 0), ['ps'])
        self.assertEqual(self.columns_changed('spr', 3 * 44), ['spr'])
        self.assertEqual(self.columns_changed('sec', 0), ['sec'])
        self.assertEqual(self.columns_changed('wal', 0), ['wal'])
        self.assertEqual(self.columns_changed('hit', 3 * 71), ['hit'])

    def test_dead_sprite_hit_not_covered(self):
        self.assertEqual(self.columns_changed('hit', 4 * 71), [])

    def test_line_shape(self):
        l = self.line(self.state())
        self.assertEqual([x.split('=')[0] for x in l.split()],
                         ['5', 'seed', 'pos', 'ang', 'ps', 'nspr', 'spr', 'sec', 'wal', 'hit'])
        self.assertEqual(T.short_line(l), '%08x' % zlib.crc32(l.encode()))


class IsShort(unittest.TestCase):
    def test_short(self):
        self.assertTrue(T.is_short(['0123abcd', 'ffffffff']))

    def test_empty_is_full(self):
        self.assertFalse(T.is_short([]))

    def test_mixed_is_full(self):
        self.assertFalse(T.is_short(['0123abcd', '0 seed=00000000']))
        self.assertFalse(T.is_short(['0 seed=00000000', '0123abcd']))

    def test_not_lowercase_hex_or_not_8(self):
        self.assertFalse(T.is_short(['0123ABCD']))
        self.assertFalse(T.is_short(['0123abcg']))
        self.assertFalse(T.is_short(['0123abc']))
        self.assertFalse(T.is_short(['0123abcde']))


FULL = ['%d seed=%08x pos=1,2,3 ang=4 ps=%08x nspr=1 spr=00000000 sec=00000000 wal=00000000'
        % (i, i, i) for i in range(4)]


class Diff(unittest.TestCase):
    def run_diff(self, a, b, nargs=2):
        with tempfile.TemporaryDirectory() as d:
            paths = []
            for name, ls in (('a', a), ('b', b)):
                p = os.path.join(d, name)
                with open(p, 'w') as f:
                    f.write(''.join(l + '\n' for l in ls))
                paths.append(p)
            cmd = [sys.executable, os.path.join(HERE, 'tracediff.py')] + paths[:nargs]
            r = subprocess.run(cmd, capture_output=True, text=True)
        return r.returncode, r.stdout, r.stderr

    def test_equal(self):
        self.assertEqual(self.run_diff(FULL, FULL)[0], 0)

    def test_first_divergence(self):
        b = list(FULL)
        b[2] = b[2].replace('ps=00000002', 'ps=0000000f')
        b[3] = b[3].replace('seed', 'seed=')
        rc, out, _ = self.run_diff(FULL, b)
        self.assertEqual(rc, 1)
        self.assertIn('tic 2: ps differ', out)

    def test_lengths(self):
        self.assertEqual(self.run_diff(FULL, FULL[:3])[0], 1)

    def test_usage(self):
        for n in (0, 1):
            rc, out, err = self.run_diff(FULL, FULL, nargs=n)
            self.assertEqual(rc, 2)
            self.assertIn('usage', err)

    def test_full_equals_its_short_form(self):
        short = [T.short_line(l) for l in FULL]
        self.assertEqual(self.run_diff(FULL, short)[0], 0)
        self.assertEqual(self.run_diff(short, FULL)[0], 0)
        self.assertEqual(self.run_diff(short, short)[0], 0)

    def test_short_changed_tic_named(self):
        short = [T.short_line(l) for l in FULL]
        short[1] = '00000000'
        for a, b in ((FULL, short), (short, FULL)):
            rc, out, _ = self.run_diff(a, b)
            self.assertEqual(rc, 1)
            self.assertIn('tic 1', out)
            self.assertNotIn('differ:', out)

    def test_short_lengths(self):
        short = [T.short_line(l) for l in FULL]
        self.assertEqual(self.run_diff(FULL, short[:2])[0], 1)

    def test_empty_files_are_full(self):
        self.assertEqual(self.run_diff([], [])[0], 0)
        self.assertEqual(self.run_diff([], FULL)[0], 1)

    def test_mixed_file_is_full(self):
        mixed = [FULL[0], T.short_line(FULL[1])]
        # compared as a full trace: line 1 is not the short form of FULL[1]
        rc, out, _ = self.run_diff(mixed, FULL[:2])
        self.assertEqual(rc, 1)
        self.assertIn('tic 1: ', out)
        self.assertEqual(self.run_diff(mixed, mixed)[0], 0)
        # a full trace's own short form does not equal a mixed file
        self.assertEqual(self.run_diff(mixed, [T.short_line(l) for l in FULL[:2]])[0], 1)


if __name__ == '__main__':
    unittest.main()
