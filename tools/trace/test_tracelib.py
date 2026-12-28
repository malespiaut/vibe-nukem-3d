# SPDX-License-Identifier: GPL-2.0-or-later
import os, random, struct, subprocess, sys, tempfile, unittest, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tracelib as T

HERE = os.path.dirname(os.path.abspath(__file__))
rnd = random.Random(1)

def rec(n):
    return bytearray(rnd.randrange(256) for _ in range(n))

def changed(a, b):
    return {i for i in range(len(a)) if a[i] != b[i]}

class Masks(unittest.TestCase):
    """Every mask of docs/trace-format.md, each condition tried on both sides, bytes stated here."""

    def test_ps15(self):
        # all-ones record: each masked byte changes; the bytes are stated here
        ps = b'\xff' * 911
        want = set(range(616, 620)) | set(range(828, 832)) | set(range(894, 898))
        self.assertEqual(changed(ps, T.canon_ps(ps)), want)
        for i in want:
            self.assertEqual(T.canon_ps(ps)[i], 0)

    def test_ps13(self):
        # visibility, scream_voice and palette of the 1.3D record; the bytes are stated here
        ps = b'\xff' * 1362
        want = set(range(616, 620)) | set(range(1298, 1302)) | set(range(1345, 1349))
        self.assertEqual(changed(ps, T.canon_ps(ps)), want)
        for i in want:
            self.assertEqual(T.canon_ps(ps)[i], 0)

    def test_ps_other_size_untouched(self):
        for n in (910, 912, 1361, 1363):
            ps = b'\xff' * n
            self.assertEqual(T.canon_ps(ps), ps)

    def sprite(self, picnum, lotag=0, yvel=0):
        b = bytearray(b'\x55' * 44)
        struct.pack_into('<h', b, 14, picnum)
        struct.pack_into('<h', b, 38, lotag)
        struct.pack_into('<h', b, 34, yvel)
        b[19] = b[23] = 0xaa
        return bytes(b)

    def test_sprite_filler_kept(self):
        for picnum in (0, 100, 1405):
            s = self.sprite(picnum)
            self.assertEqual(T.canon_sprite(s, 0)[19], 0xaa)

    def test_sprite_yoffset_only_for_aplayer(self):
        for picnum, zeroed in ((1404, False), (1405, True), (1406, False)):
            s = self.sprite(picnum)
            c = T.canon_sprite(s, 0)
            self.assertEqual(changed(s, c), {23} if zeroed else set())
            self.assertEqual(c[23], 0 if zeroed else 0xaa)

    def test_sprite_camera_clamp_values(self):
        cases = ((-500, -100), (-1, -100), (0, 0), (50, 50), (199, 199), (200, 300), (250, 300))
        for yvel, out in cases:
            s = self.sprite(1, 27, yvel)
            c = T.canon_sprite(s, 0)
            self.assertEqual(struct.unpack_from('<h', c, 34)[0], out)
            self.assertTrue(changed(s, c) <= {34, 35})

    def test_sprite_camera_clamp_conditions(self):
        # picnum 1 and lotag 27 together; every other pair leaves yvel alone
        for picnum, lotag, clamped in ((0, 27, False), (1, 27, True), (2, 27, False),
                                       (1, 26, False), (1, 28, False), (1, 0, False)):
            for yvel in (-500, 500):
                s = self.sprite(picnum, lotag, yvel)
                c = T.canon_sprite(s, 0)
                got = struct.unpack_from('<h', c, 34)[0]
                want = (-100 if yvel < 0 else 300) if clamped else yvel
                self.assertEqual(got, want, (picnum, lotag, yvel))

    def test_sprite_live(self):
        spr = bytearray(4096 * 44)
        for i in range(4096):
            struct.pack_into('<h', spr, i * 44 + 26, 1024)
        for i, statnum in ((1, 1023), (2, 1025), (3, 0), (4, 1024)):
            struct.pack_into('<h', spr, i * 44 + 26, statnum)
        self.assertEqual(T.live_sprites(bytes(spr)), [1, 2, 3])

    def sector(self, ceilingstat, picnum):
        b = bytearray(b'\x55' * 40)
        struct.pack_into('<h', b, 12, ceilingstat)
        struct.pack_into('<h', b, 16, picnum)
        return bytes(b)

    def test_sector_clouds_conditions(self):
        for stat, picnum, zeroed in ((0, 79, False), (1, 79, True), (2, 79, False),
                                     (3, 79, True), (1, 78, False), (1, 80, False),
                                     (0, 78, False), (0x100, 79, False), (0x101, 79, True)):
            s = self.sector(stat, picnum)
            c = T.canon_sectors(s)
            self.assertEqual(changed(s, c), {22, 23} if zeroed else set(), (stat, picnum))
            if zeroed:
                self.assertEqual(c[22:24], bytes(2))

    def test_sector_clouds_each_record(self):
        secs = self.sector(1, 79) + self.sector(0, 79) + self.sector(1, 79)
        c = T.canon_sectors(secs)
        self.assertEqual(changed(secs, c), {22, 23, 102, 103})

    def hit(self, picnum, extra, n=1, index=0):
        """n sprites and n hittype records; the one at index is the one under test."""
        spr = bytearray(b'\x55' * 44 * n)
        struct.pack_into('<h', spr, index * 44 + 14, picnum)
        h = bytearray(b'\x66' * 71 * n)
        struct.pack_into('<h', h, index * 71 + 5, extra)
        for o in range(47, 71, 4):
            struct.pack_into('<I', h, index * 71 + o, 0x1234567 + o)   # outside script[]
        return bytes(spr), bytes(h)

    def test_hit_dispicnum_always(self):
        for extra in (-1, 0, 5):
            spr, h = self.hit(100, extra)
            c = T.canon_hit(h, spr, 0, 0, 0)
            self.assertEqual(c[15:17], bytes(2))
            self.assertTrue(15 in changed(h, c) and 16 in changed(h, c))

    def test_hit_ang_only_below_zero(self):
        for extra, zeroed in ((-32768, True), (-2, True), (-1, True), (0, False), (1, False),
                              (32767, False)):
            spr, h = self.hit(100, extra)
            c = T.canon_hit(h, spr, 0, 0, 0)
            self.assertEqual(changed(h, c), {3, 4, 15, 16} if zeroed else {15, 16}, extra)

    def test_hit_musicandsfx_conditions(self):
        t_bytes = set(range(47, 55)) | set(range(63, 67))
        for picnum, zeroed in ((4, False), (5, True), (6, False)):
            spr, h = self.hit(picnum, 5)
            c = T.canon_hit(h, spr, 0, 0, 0)
            self.assertEqual(changed(h, c), {15, 16} | (t_bytes if zeroed else set()), picnum)
            for i in t_bytes if zeroed else ():
                self.assertEqual(c[i], 0)

    def test_hit_uses_its_own_sprite_and_record(self):
        # three records; only record 1 has MUSICANDSFX and extra < 0
        spr, h = self.hit(5, -1, n=3, index=1)
        c0 = T.canon_hit(h, spr, 0, 0, 0)
        c1 = T.canon_hit(h, spr, 1, 0, 0)
        c2 = T.canon_hit(h, spr, 2, 0, 0)
        self.assertEqual(changed(h[0:71], c0), {15, 16})
        self.assertEqual(changed(h[71:142], c1),
                         {3, 4, 15, 16} | set(range(47, 55)) | set(range(63, 67)))
        self.assertEqual(changed(h[142:213], c2), {15, 16})

    def test_hit_script_pointer_words(self):
        # each of the six words, at both ends of script[] and one word outside each end
        spr, h = self.hit(100, 5)
        edges = ((0x5000 - 4, 0x5000 - 4), (0x5000 - 1, 0x5000 - 1),
                 (0x5000, 0x80000000), (0x5000 + 4, 0x80000001),
                 (0x5000 + 396, 0x80000063), (0x5000 + 399, 0x80000063),
                 (0x5000 + 400, 0x5000 + 400))
        for off in (47, 51, 55, 59, 63, 67):
            for v, out in edges:
                hh = bytearray(h)
                struct.pack_into('<I', hh, off, v)
                c = T.canon_hit(bytes(hh), spr, 0, 0x5000, 100)
                self.assertEqual(struct.unpack_from('<I', c, off)[0], out, (off, hex(v)))

    def test_hit_script_pointer_word_index_rounds_down(self):
        spr, h = self.hit(100, 5)
        hh = bytearray(h)
        struct.pack_into('<I', hh, 51, 0x5000 + 13)
        c = T.canon_hit(bytes(hh), spr, 0, 0x5000, 100)
        self.assertEqual(struct.unpack_from('<I', c, 51)[0], 0x80000003)

    def test_hit_no_script_means_no_conversion(self):
        spr, h = self.hit(100, 5)
        self.assertEqual(changed(h, T.canon_hit(h, spr, 0, 0x1234567 + 47, 0)), {15, 16})

class Crc(unittest.TestCase):
    def state(self):
        rnd.seed(7)
        spr = bytearray(4096 * 44)
        for i in range(4096):
            struct.pack_into('<h', spr, i * 44 + 26, 1024)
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

    def test_line_without_hit(self):
        st = self.state()
        l = T.trace_line(5, 0xabc, [bytes(st['ps'])], bytes(st['spr']), bytes(st['sec']),
                         bytes(st['wal']))
        self.assertEqual([x.split('=')[0] for x in l.split()][-2:], ['sec', 'wal'])
        self.assertNotIn('hit=', l)

    def test_pos_and_ang(self):
        st = self.state()
        ps = bytearray(911)
        struct.pack_into('<3i', ps, 532, 10, -20, 30)
        struct.pack_into('<h', ps, 644, -5)
        args = (bytes(st['spr']), bytes(st['sec']), bytes(st['wal']))
        l = T.trace_line(7, 1, [bytes(ps)], *args)
        self.assertIn(' seed=00000001 pos=10,-20,30 ang=-5 ', l)
        self.assertTrue(l.startswith('7 '))
        # the 1.3D record: ang at 640
        ps = bytearray(1362)
        struct.pack_into('<3i', ps, 532, 11, -21, 31)
        struct.pack_into('<h', ps, 640, -6)
        struct.pack_into('<h', ps, 644, 99)
        l = T.trace_line(7, 1, [bytes(ps)], *args)
        self.assertIn(' seed=00000001 pos=11,-21,31 ang=-6 ', l)
        # a player record of another size prints zeros
        l = T.trace_line(7, 1, [b'\xff' * 1000], *args)
        self.assertIn(' pos=0,0,0 ang=0 ', l)

    def test_sprite_index_in_crc(self):
        # the same sprite bytes at another index give another CRC
        spr = bytearray(4096 * 44)
        for i in range(4096):
            struct.pack_into('<h', spr, i * 44 + 26, 1024)
        st = self.state()
        crcs = []
        for idx in (3, 4):
            sp = bytearray(spr)
            struct.pack_into('<h', sp, idx * 44 + 26, 1)
            crcs.append(T.trace_line(0, 0, [bytes(911)], bytes(sp), b'', b'').split()[6])
        self.assertNotEqual(crcs[0], crcs[1])

    def test_line_shape(self):
        l = self.line(self.state())
        self.assertEqual([x.split('=')[0] for x in l.split()],
                         ['5', 'seed', 'pos', 'ang', 'ps', 'nspr', 'spr', 'sec', 'wal', 'hit'])
        self.assertEqual(T.short_line(l), '%08x' % zlib.crc32(l.encode()))

def dead_sprites():
    spr = bytearray(4096 * 44)
    for i in range(4096):
        struct.pack_into('<h', spr, i * 44 + 26, 1024)
    return spr


class FullLine(unittest.TestCase):
    """The full line itself: tic in decimal, nspr, sprites 0 and 4095, 8-digit hex columns."""

    def line(self, tic=0, live=(), hit=None, script=0, words=0):
        spr = dead_sprites()
        for i in live:
            struct.pack_into('<h', spr, i * 44 + 26, 0)
        return T.trace_line(tic, 0, [bytes(911)], bytes(spr), b'', b'', hit, script, words)

    def test_tic_decimal(self):
        for tic, head in ((10, '10 '), (15, '15 '), (2705, '2705 '), (99999, '99999 ')):
            self.assertTrue(self.line(tic).startswith(head), tic)

    def test_nspr_counts_live_sprites(self):
        for live, want in (((), 0), ((0,), 1), ((0, 4095), 2), ((0, 7, 4095), 3)):
            self.assertIn(' nspr=%s ' % want, self.line(live=live), live)

    def test_sprite_0_and_4095_live(self):
        spr = dead_sprites()
        for i in (0, 4095):
            struct.pack_into('<h', spr, i * 44 + 26, 0)
        self.assertEqual(T.live_sprites(bytes(spr)), [0, 4095])
        base = T.trace_line(0, 0, [bytes(911)], bytes(spr), b'', b'')
        for i in (0, 4095):
            sp = bytearray(spr)
            sp[i * 44] ^= 1
            new = T.trace_line(0, 0, [bytes(911)], bytes(sp), b'', b'')
            self.assertNotEqual(new.split()[6], base.split()[6], i)

    def test_columns_are_8_lowercase_hex(self):
        # every CRC and the seed below 0x10000000 and holding a letter; inputs found by search
        spr = dead_sprites()
        spr[0:44] = struct.pack('<I', 13) + bytes(40)            # sprite 0, statnum 0: live
        hit = bytearray(4096 * 71)
        hit[0:4] = struct.pack('<I', 16)
        line = T.trace_line(12, 0x0abcdef1, [struct.pack('<I', 13) + bytes(907)], bytes(spr),
                            struct.pack('<I', 36) + bytes(36), struct.pack('<I', 9) + bytes(28),
                            bytes(hit))
        self.assertEqual(line, '12 seed=0abcdef1 pos=0,0,0 ang=0 ps=077153a4 nspr=1 '
                               'spr=0bc71450 sec=0bd27fd3 wal=0bc46453 hit=03dfc665')

    def test_short_line_8_digits(self):
        self.assertEqual(T.short_line('line 1'), '0b69d6dd')

    def test_script_word_edges(self):
        # with script 0x5000 and 100 words, +399 is word 99 and +400 is outside
        for off in (47, 51, 55, 59, 63, 67):
            lines = {}
            for v in (0x5000 + 399, 0x80000063, 0x5000 + 400, 0x80000064):
                hit = bytearray(4096 * 71)
                struct.pack_into('<I', hit, 3 * 71 + off, v)
                lines[v] = self.line(live=(3,), hit=bytes(hit), script=0x5000, words=100)
            self.assertEqual(lines[0x5000 + 399], lines[0x80000063], off)
            self.assertNotEqual(lines[0x5000 + 400], lines[0x80000064], off)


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
            paths = (paths + paths[:1])[:nargs]   # three: A, B and A again
            cmd = [sys.executable, os.path.join(HERE, 'tracediff.py')] + paths
            r = subprocess.run(cmd, capture_output=True, text=True)
        return r.returncode, r.stdout, r.stderr

    def test_equal(self):
        self.assertEqual(self.run_diff(FULL, FULL)[0], 0)

    def test_first_divergence(self):
        b = list(FULL)
        b[2] = b[2].replace('ps=00000002', 'ps=0000000f')
        rc, out, _ = self.run_diff(FULL, b)
        self.assertEqual(rc, 1)
        self.assertIn('tic 2: ps differ', out)

    def test_lengths(self):
        self.assertEqual(self.run_diff(FULL, FULL[:3])[0], 1)

    def test_usage(self):
        for n in (0, 1, 3):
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
            self.assertNotIn('differ', out)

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


class EveryByte(unittest.TestCase):
    """Flip each byte of each record alone. Where the table leaves the byte alone, the CRC column of
    its kind changes; where the table zeroes it, the whole line stays equal. Two records of each
    kind, so that a CRC cut after the first record fails too. The masked bytes are stated here."""

    PS911_MASKED = set(range(616, 620)) | set(range(828, 832)) | set(range(894, 898))
    PS1362_MASKED = set(range(616, 620)) | set(range(1298, 1302)) | set(range(1345, 1349))

    def base(self, ps_size=911, picnum=100, extra=5, cloud=False, hit_picnum=100):
        rnd.seed(11)
        spr = bytearray(4096 * 44)
        for i in range(4096):
            struct.pack_into('<h', spr, i * 44 + 26, 1024)
        for i in (3, 9):
            spr[i * 44:i * 44 + 44] = rec(44)
            struct.pack_into('<h', spr, i * 44 + 14, picnum)
            struct.pack_into('<h', spr, i * 44 + 26, 1)
            struct.pack_into('<h', spr, i * 44 + 38, 0)
        hit = bytearray(4096 * 71)
        for i in (3, 9):
            hit[i * 71:i * 71 + 71] = rec(71)
            struct.pack_into('<h', hit, i * 71 + 5, extra)
        sec = bytearray(rec(80))
        for o in (0, 40):
            struct.pack_into('<3h', sec, o + 12, 1 if cloud else 0, 0, 79 if cloud else 100)
        wal = bytearray(rec(64))
        for o in (0, 40):   # walls laid out like cloud sectors: no wall mask exists
            struct.pack_into('<3h', wal, o + 12, 1, 0, 79)
        players = [bytearray(rec(ps_size)), bytearray(rec(ps_size))]
        return {'ps': players, 'spr': spr, 'sec': sec, 'wal': wal, 'hit': hit,
                'hit_picnum': hit_picnum}

    def line(self, st):
        spr = bytearray(st['spr'])
        if st['hit_picnum'] != 100:
            for i in (3, 9):
                struct.pack_into('<h', spr, i * 44 + 14, st['hit_picnum'])
        players = [T.canon_ps(bytes(p)) for p in st['ps']]
        return T.trace_line(5, 0xabc, players, bytes(spr), bytes(st['sec']), bytes(st['wal']),
                            bytes(st['hit']))

    def check(self, st, column, records, size, masked, key=None):
        """records: list of (bytearray, offset of record start, label)."""
        base = self.line(st)
        base_cols = base.split()
        for buf, start, label in records:
            for off in range(size):
                buf[start + off] ^= 1
                new = self.line(st)
                buf[start + off] ^= 1
                if off in masked:
                    self.assertEqual(new, base, (column, label, off))
                    continue
                cols = [a.split('=')[0] for a, b in zip(base_cols, new.split()) if a != b]
                self.assertIn(column, cols, (column, label, off))

    def test_player_911(self):
        st = self.base()
        recs = [(st['ps'][0], 0, 'p0'), (st['ps'][1], 0, 'p1')]
        self.check(st, 'ps', recs, 911, self.PS911_MASKED)

    def test_player_1362(self):
        st = self.base(ps_size=1362)
        recs = [(st['ps'][0], 0, 'p0'), (st['ps'][1], 0, 'p1')]
        self.check(st, 'ps', recs, 1362, self.PS1362_MASKED)

    def sprite_records(self, st):
        return [(st['spr'], 3 * 44, 's3'), (st['spr'], 9 * 44, 's9')]

    def test_sprite_plain(self):
        st = self.base()
        self.check(st, 'spr', self.sprite_records(st), 44, set())

    def test_sprite_player(self):
        # picnum 1405: yoffset is masked; flipping the picnum bytes themselves still shows
        st = self.base(picnum=1405)
        self.check(st, 'spr', self.sprite_records(st), 44, {23})

    def test_sector_plain(self):
        st = self.base()
        self.check(st, 'sec', [(st['sec'], 0, 'c0'), (st['sec'], 40, 'c1')], 40, set())

    def test_sector_cloud(self):
        st = self.base(cloud=True)
        self.check(st, 'sec', [(st['sec'], 0, 'c0'), (st['sec'], 40, 'c1')], 40, {22, 23})

    def test_wall(self):
        st = self.base()
        self.check(st, 'wal', [(st['wal'], 0, 'w0'), (st['wal'], 32, 'w1')], 32, set())

    def hit_records(self, st):
        return [(st['hit'], 3 * 71, 'h3'), (st['hit'], 9 * 71, 'h9')]

    def test_hit_plain(self):
        st = self.base()
        self.check(st, 'hit', self.hit_records(st), 71, {15, 16})

    def test_hit_extra_below_zero(self):
        st = self.base(extra=-1)
        self.check(st, 'hit', self.hit_records(st), 71, {3, 4, 15, 16})

    def test_hit_musicandsfx(self):
        st = self.base(hit_picnum=5)
        masked = {15, 16} | set(range(47, 55)) | set(range(63, 67))
        self.check(st, 'hit', self.hit_records(st), 71, masked)

    def test_hit_musicandsfx_extra_below_zero(self):
        st = self.base(extra=-1, hit_picnum=5)
        masked = {3, 4, 15, 16} | set(range(47, 55)) | set(range(63, 67))
        self.check(st, 'hit', self.hit_records(st), 71, masked)


if __name__ == '__main__':
    unittest.main()
