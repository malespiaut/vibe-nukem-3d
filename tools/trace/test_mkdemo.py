# SPDX-License-Identifier: GPL-2.0-or-later
"""mkdemo.py: the demo file, the script and the command; the three shipped 1.5 demos made again."""
import hashlib
import os
import random
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkdemo  # noqa: E402

TOOL = os.path.join(HERE, "mkdemo.py")
HEADER = 675
RECORD = struct.Struct("<bbhhI")  # avel horz fvel svel bits
CALL = 2520
FULL = """volume 2
level 10
skill 3
coop 1
ffire 2
players 1
monsters_off 513
respawn_monsters 7
respawn_items 0x09
respawn_inventory 11
playerai 13
name Duke Nukem
auto_run 1
aim_mode 2
tic 1 bits=0x80000004 fvel=-2 svel=300 avel=-5 horz=7
"""
DEMOS = ("DEMO1.DMO", "DEMO2.DMO", "DEMO3.DMO")


def make(text):
    """The demo of the script text."""
    fields, runs = mkdemo.parse_script(text)
    return mkdemo.make_demo(fields, runs)


def uncompress(block):
    """The bytes block holds: a port of KEN: CACHE1D.C:610-647."""
    uncompleng, strtot = struct.unpack_from("<hh", block, 0)
    if strtot == 0:
        return bytes(block[4:4 + uncompleng])
    data = bytes(block) + bytes(4)
    lzwbuf2 = list(range(256)) + [0] * (strtot + 1)
    lzwbuf3 = list(range(256)) + [0] * (strtot + 1)
    out = bytearray()
    currstr, bitcnt, numbits, oneupnumbits = 256, 4 << 3, 8, 1 << 8
    while True:
        word = int.from_bytes(data[bitcnt >> 3:(bitcnt >> 3) + 4], "little")
        dat = (word >> (bitcnt & 7)) & (oneupnumbits - 1)
        bitcnt += numbits
        if (dat & ((oneupnumbits >> 1) - 1)) > ((currstr - 1) & ((oneupnumbits >> 1) - 1)):
            dat &= (oneupnumbits >> 1) - 1
            bitcnt -= 1
        lzwbuf3[currstr] = dat
        lzwbuf1 = []
        while dat >= 256:
            lzwbuf1.append(lzwbuf2[dat])
            dat = lzwbuf3[dat]
        out.append(dat)
        out += bytes(reversed(lzwbuf1))
        lzwbuf2[currstr - 1] = dat
        lzwbuf2[currstr] = dat
        currstr += 1
        if currstr > oneupnumbits:
            numbits += 1
            oneupnumbits <<= 1
        if currstr >= strtot:
            return bytes(out[:uncompleng])


def blocks(demo):
    """[(length word, block)] of the demo after its header."""
    out = []
    at = HEADER
    while at < len(demo):
        (leng,) = struct.unpack_from("<h", demo, at)
        out.append((leng, demo[at + 2:at + 2 + leng]))
        at += 2 + leng
    return out


def records(demo):
    """The 10-byte records of a one-player demo, read in calls of at most 2520, as kdfread."""
    (count,) = struct.unpack_from("<I", demo, 0)
    queue = [uncompress(b) for _, b in blocks(demo)]
    out = []
    while len(out) < count:
        n = min(count - len(out), CALL)
        buf = queue.pop(0)
        k = 10
        rec = bytearray(buf[:10])
        out.append(bytes(rec))
        for _ in range(1, n):
            if k >= len(buf):
                buf = queue.pop(0)
                k = 0
            rec = bytearray((rec[j] + buf[k + j]) & 255 for j in range(10))
            out.append(bytes(rec))
            k += 10
    return out


def header_fields(demo):
    """The fields of the script that give demo's header."""
    fields = {}
    for name, (offset, fmt, _, _) in mkdemo.HEADER.items():
        (fields[name],) = struct.unpack_from(fmt, demo, offset)
    fields["name"] = demo[30:62].split(b"\0")[0].decode("ascii")
    return fields


class Demo(unittest.TestCase):
    def assert_refused(self, text, reason=None):
        with self.assertRaises(mkdemo.Refused) as caught:
            make(text)
        if reason is not None:
            self.assertEqual(str(caught.exception), reason)

    def test_header(self):
        demo = make(FULL)
        want = bytearray(HEADER)
        struct.pack_into("<IB5BHH4I", want, 0, 1, 117, 2, 10, 3, 1, 2, 1, 513, 7, 9, 11, 13)
        want[30:41] = b"Duke Nukem\0"
        struct.pack_into("<I", want, 542, 1)
        want[674] = 2
        self.assertEqual(demo[:HEADER], bytes(want))

    def test_defaults(self):
        want = bytearray(HEADER)
        struct.pack_into("<IB5BH", want, 0, 1, 117, 0, 0, 0, 0, 0, 1)
        self.assertEqual(make("tic 1")[:HEADER], bytes(want))

    def test_record(self):
        self.assertEqual(records(make(FULL)), [bytes.fromhex("fb07feff2c0104000080")])

    def test_stored_block(self):
        demo = make(FULL)
        self.assertEqual(len(demo), 691)
        self.assertEqual(demo[HEADER:HEADER + 6], struct.pack("<hhh", 14, 10, 0))
        self.assertEqual(demo[HEADER + 6:], bytes.fromhex("fb07feff2c0104000080"))

    def test_difference(self):
        demo = make("tic 1 avel=1 fvel=1000 bits=5\ntic 1 avel=-1 fvel=3 bits=4")
        first = RECORD.pack(1, 0, 1000, 0, 5)
        second = RECORD.pack(-1, 0, 3, 0, 4)
        diff = bytes((b - a) & 255 for a, b in zip(first, second))
        self.assertEqual([uncompress(b) for _, b in blocks(demo)], [first + diff])

    def test_compressed_block(self):
        demo = make("tic 600 fvel=40 bits=36")
        ((leng, block),) = blocks(demo)
        self.assertEqual(leng, 133)
        self.assertEqual(struct.unpack_from("<hh", block, 0), (6000, 370))
        self.assertEqual(records(demo), [RECORD.pack(0, 0, 40, 0, 36)] * 600)

    def test_blocks_of_a_call(self):
        lines = ["tic 1 avel=%d horz=%d fvel=%d svel=%d bits=%d"
                 % (i % 8, i % 5, i * 7 % 1000, -(i % 9), i >> 7) for i in range(2521)]
        demo = make("\n".join(lines))
        self.assertEqual(struct.unpack_from("<I", demo, 0), (2521,))
        heads = [struct.unpack_from("<hh", b, 0) for _, b in blocks(demo)]
        self.assertEqual([h[0] for h in heads], [16380, 8820, 10])
        self.assertNotEqual(heads[0][1], 0)
        self.assertNotEqual(heads[1][1], 0)
        self.assertEqual(heads[2][1], 0)
        self.assertEqual(blocks(demo)[2][1][4:], bytes.fromhex("00008002000013000000"))

    def test_roundtrip(self):
        rng = random.Random(30)
        keys = (("avel", -128, 127), ("horz", -128, 127), ("fvel", -32768, 32767),
                ("svel", -32768, 32767), ("bits", 0, 4294967295))
        lines, want = [], []
        for i in range(1000):
            count = (1, 3, 2, 2)[i % 4]
            values = {k: rng.choice((lo, hi, rng.randint(lo, hi), 0)) for k, lo, hi in keys}
            given = [k for k in values if rng.random() < 0.8]
            lines.append("tic %d " % count + " ".join("%s=%d" % (k, values[k]) for k in given))
            fields = [values[k] if k in given else 0 for k, _, _ in keys]
            want += [RECORD.pack(*fields)] * count
        self.assertEqual(len(want), 2000)
        self.assertEqual(records(make("\n".join(lines))), want)

    def test_pinned(self):
        demo = make(FULL + "tic 700 fvel=3 svel=-9 avel=1\n")
        self.assertEqual(len(demo), 834)
        self.assertEqual(hashlib.sha256(demo).hexdigest(),
                         "4b594ff542bfba263fcf3a11542f23f2a277fedfe4f805abbb0f97c74754c428")

    def test_range(self):
        for text in ("volume 256", "volume -1", "monsters_off 65536", "playerai 2147483648",
                     "players 2", "players 0"):
            with self.subTest(text):
                self.assert_refused(text + "\ntic 1")
        for key in ("avel=128", "avel=-129", "horz=128", "fvel=32768", "svel=-32769",
                    "bits=4294967296", "bits=-1"):
            with self.subTest(key):
                self.assert_refused("tic 1 " + key)

    def test_edges_accepted(self):
        demo = make("volume 255\nmonsters_off 65535\nplayerai 2147483647\nname " + "n" * 31 +
                    "\ntic 1 avel=-128 horz=127 fvel=-32768 svel=32767 bits=0xffffffff")
        self.assertEqual(struct.unpack_from("<B", demo, 5), (255,))
        self.assertEqual(struct.unpack_from("<H", demo, 12), (65535,))
        self.assertEqual(struct.unpack_from("<I", demo, 26), (2147483647,))
        self.assertEqual(demo[30:62], b"n" * 31 + b"\0")
        self.assertEqual(records(demo), [RECORD.pack(-128, 127, -32768, 32767, 0xffffffff)])

    def test_tics(self):
        self.assert_refused("volume 0\n", "end: no tic line")
        self.assert_refused("", "end: no tic line")
        self.assert_refused("tic 0", "1: 0 is not in 1 to 1048576")
        for text in ("tic -1", "tic", "tic 1048577"):
            with self.subTest(text):
                self.assert_refused(text)
        self.assert_refused("tic 1048576\ntic 1", "2: more than 1048576 tics")
        self.assertEqual(mkdemo.parse_script("tic 1048576")[1], [(1048576, (0, 0, 0, 0, 0))])

    def test_words(self):
        self.assert_refused("volume 1\nvolume 1\ntic 1", "2: twice: volume")
        for text in ("bogus 1", "board X", "volume", "volume 1 2", "volume 01", "volume 0b1",
                     "volume 1_0", "name", "name " + "n" * 32, "name D\x01ke"):
            with self.subTest(text):
                self.assert_refused(text + "\ntic 1")
        for text in ("tic 1 fvel=1 fvel=2", "tic 1 foo=1", "tic 1 fvel", "tic 1 fvel=",
                     "tic 1.5"):
            with self.subTest(text):
                self.assert_refused(text)

    def test_text(self):
        self.assertEqual(make("name Duke # nick\ntic 1")[30:62], b"Duke" + bytes(28))
        plain = "skill 2\ntic 3 fvel=5\ntic 2\nname D\n"
        self.assertEqual(make("# lead\r\nskill 2\r\ntic 3 fvel=5\r\ntic 2\r\nname D\r\n"),
                         make(plain))
        self.assert_refused("tic 1\nskill 1\nlevel x\n", "3: not a number: 'x'")


class Shipped(unittest.TestCase):
    def test_remake(self):
        gamefiles = os.environ.get("DN3D_GAMEFILES")
        if not gamefiles:
            self.skipTest("DN3D_GAMEFILES is not set")
        install = os.path.join(gamefiles, "1.5", "c-drive", "DUKE3D")
        for name in DEMOS:
            with self.subTest(name), open(os.path.join(install, name), "rb") as f:
                shipped = f.read()
                runs = [(1, RECORD.unpack(r)) for r in records(shipped)]
                remade = mkdemo.make_demo(header_fields(shipped), runs)
                self.assertTrue(remade == shipped, name + " is not made again")


# name36.cfg: a PlayerName of 36 characters, whose zero the EXE writes into max_ammo_amount[1].
TAIL = {"name36.cfg": ["", "[Comm Setup]", 'PlayerName = "' + "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                                                       + "ABCDEFGHIJ" + '"']}


class Config(unittest.TestCase):
    def test_default(self):
        """No file for a shipped line, nor for an own line without a .cfg."""
        with tempfile.TemporaryDirectory(prefix="test_mkdemo-") as root:
            want = os.path.join(root, "tools", "oracle", "duke3d.cfg")
            self.assertEqual(mkdemo.config_path(root, "1.5/demo1"), want)
            self.assertEqual(mkdemo.config_path(root, "own/t"), want)

    def test_own(self):
        with tempfile.TemporaryDirectory(prefix="test_mkdemo-") as root:
            os.makedirs(os.path.join(root, "tests", "demos"))
            path = os.path.join(root, "tests", "demos", "t.cfg")
            open(path, "w").close()
            self.assertEqual(mkdemo.config_path(root, "own/t"), path)
            self.assertNotEqual(mkdemo.config_path(root, "1.5/t"), path)

    def test_committed(self):
        """Each committed .cfg is the oracle's file with one line added, Messages = 0, and then
        the lines TAIL has under its name, if it has any."""
        root = os.path.dirname(os.path.dirname(HERE))
        with open(mkdemo.config_path(root, "1.5/demo1")) as f:
            base = f.read().splitlines()
        demos = os.path.join(root, "tests", "demos")
        names = [n for n in sorted(os.listdir(demos)) if n.endswith(".cfg")]
        self.assertTrue(names)
        for name in names:
            with self.subTest(name), open(os.path.join(demos, name)) as f:
                lines = f.read().splitlines()
            lines.remove("Messages = 0")
            self.assertEqual(lines, base + TAIL.get(name, []))


class Command(unittest.TestCase):
    def setUp(self):
        top = tempfile.TemporaryDirectory(prefix="test_mkdemo-")
        self.addCleanup(top.cleanup)
        self.dir = top.name
        self.script = os.path.join(self.dir, "s.txt")
        self.out = os.path.join(self.dir, "out.dmo")

    def run_tool(self, *args):
        return subprocess.run([sys.executable, TOOL, *args], stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=60)

    def write_script(self, data):
        with open(self.script, "wb") as f:
            f.write(data)

    def assert_one_line(self, done, status):
        self.assertEqual(done.returncode, status, done.stderr)
        self.assertEqual(done.stdout, "")
        self.assertEqual(len(done.stderr.splitlines()), 1, done.stderr)

    def test_written(self):
        self.write_script(b"tic 3 fvel=1\n")
        done = self.run_tool(self.script, self.out)
        with open(self.out, "rb") as f:
            data = f.read()
        self.assertEqual(done.returncode, 0)
        self.assertEqual(done.stdout, "%s: 3 tics, %d bytes\n" % (self.out, len(data)))
        self.assertEqual(data, make("tic 3 fvel=1\n"))

    def test_refused(self):
        self.write_script(b"tic 0\n")
        with open(self.out, "wb") as f:
            f.write(b"before")
        done = self.run_tool(self.script, self.out)
        self.assert_one_line(done, 2)
        self.assertEqual(done.stderr,
                         "mkdemo.py: %s:1: 0 is not in 1 to 1048576\n" % self.script)
        with open(self.out, "rb") as f:
            self.assertEqual(f.read(), b"before")

    def test_usage(self):
        for args in ((), (self.script,), (self.script, self.out, "x")):
            with self.subTest(len(args)):
                done = self.run_tool(*args)
                self.assert_one_line(done, 2)
                self.assertEqual(done.stderr, "mkdemo.py: usage: mkdemo.py SCRIPT OUT\n")

    def test_unreadable(self):
        for data in (None, b"tic 1 # \xe9\n"):
            with self.subTest(data):
                if data is not None:
                    self.write_script(data)
                done = self.run_tool(self.script, self.out)
                self.assert_one_line(done, 2)
                self.assertTrue(done.stderr.startswith("mkdemo.py: %s: " % self.script))
                self.assertFalse(os.path.exists(self.out))

    def test_unwritable(self):
        self.write_script(b"tic 1\n")
        done = self.run_tool(self.script, os.path.join(self.dir, "none", "out.dmo"))
        self.assert_one_line(done, 1)


if __name__ == "__main__":
    unittest.main()
