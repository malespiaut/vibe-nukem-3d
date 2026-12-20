# SPDX-License-Identifier: GPL-2.0-or-later
"""scriptlib.py on made-up dumps, and script.py in a copied tree with a stand-in for the port:
no game file, no build, no emulator."""
import os
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import scriptlib  # noqa: E402
from scriptlib import NAMES, SCRIPT_WORD, SECTIONS, WORDS  # noqa: E402

ADDRESS = 0x200000
PORT_ADDRESS = 0x13f0e8  # script of tools/oracle/addr/1.5.json, the header of the port's dump
CON = b"made up\r\n"
WAIT_S = 120
TERM_S = 10


def tables(fill=0):
    """Made-up tables of the right sizes, each byte fill."""
    return {name: bytes([fill]) * (n * size) for name, n, size in SECTIONS}


def word(table, i, v):
    """table with its word i set to v."""
    b = bytearray(table)
    struct.pack_into("<I", b, 4 * i, v)
    return bytes(b)


def get_word(table, i):
    return struct.unpack_from("<I", table, 4 * i)[0]


class Lib(unittest.TestCase):
    def test_parse(self):
        t = tables(7)
        address, got = scriptlib.parse(scriptlib.make(ADDRESS, t))
        self.assertEqual(address, ADDRESS)
        self.assertEqual(got, t)

    def test_parse_header(self):
        dump = scriptlib.make(0, tables())
        for bad in (b"XXXX" + dump[4:], dump[:8] + struct.pack("<I", 20000) + dump[12:]):
            with self.assertRaises(scriptlib.DumpError):
                scriptlib.parse(bad)

    def test_parse_name(self):
        dump = bytearray(scriptlib.make(0, tables()))
        dump[12] = ord("x")  # the first letter of "script"
        with self.assertRaises(scriptlib.DumpError):
            scriptlib.parse(bytes(dump))

    def test_parse_length(self):
        t = tables()
        t["betaname"] = bytes(81)
        with self.assertRaises(scriptlib.DumpError):
            scriptlib.parse(scriptlib.make(0, t))

    def test_parse_cut(self):
        dump = scriptlib.make(0, tables())
        for bad in (dump[:-1], dump + b"\0", dump[:11]):
            with self.assertRaises(scriptlib.DumpError):
                scriptlib.parse(bad)

    def test_canon_lower(self):
        t = tables()
        t["script"] = word(word(t["script"], 0, ADDRESS), 1, ADDRESS - 1)
        got = scriptlib.canon(ADDRESS, t)["script"]
        self.assertEqual(get_word(got, 0), SCRIPT_WORD)
        self.assertEqual(get_word(got, 1), ADDRESS - 1)

    def test_canon_upper(self):
        t = tables()
        end = ADDRESS + 4 * WORDS
        t["script"] = word(word(t["script"], 0, end - 4), 1, end)
        got = scriptlib.canon(ADDRESS, t)["script"]
        self.assertEqual(get_word(got, 0), SCRIPT_WORD | (WORDS - 1))
        self.assertEqual(get_word(got, 1), end)

    def test_canon_shift(self):
        t = tables()
        t["script"] = word(t["script"], 5, ADDRESS + 4 * 1234 + 3)
        self.assertEqual(get_word(scriptlib.canon(ADDRESS, t)["script"], 5), SCRIPT_WORD | 1234)

    def test_canon_actors(self):
        t = tables()
        t["actorscrptr"] = word(t["actorscrptr"], 6143, ADDRESS + 8)
        got = scriptlib.canon(ADDRESS, t)["actorscrptr"]
        self.assertEqual(get_word(got, 6143), SCRIPT_WORD | 2)

    def test_canon_others(self):
        t = tables()
        t["partime"] = word(t["partime"], 0, ADDRESS)
        t["startup"] = word(t["startup"], 0, ADDRESS)
        self.assertEqual(scriptlib.canon(ADDRESS, t), t)

    def test_canon_zero(self):
        t = tables()
        t["script"] = word(t["script"], 0, 4)
        self.assertEqual(get_word(scriptlib.canon(0, t)["script"], 0), SCRIPT_WORD | 1)

    def test_crcs(self):
        t = tables(3)
        got = scriptlib.crcs(t)
        self.assertEqual([name for name, _ in got], list(NAMES))
        self.assertEqual(len(got), 20)
        self.assertEqual(got[0][1], zlib.crc32(t["script"]))

    def test_every_section(self):
        ref = dict(scriptlib.crcs(tables()))
        for name in NAMES:
            t = tables()
            t[name] = b"\1" + t[name][1:]
            self.assertEqual(scriptlib.differing(scriptlib.crcs(t), ref), [name])

    def test_ref(self):
        sums = scriptlib.crcs(tables(9))
        text = scriptlib.ref_text(sums)
        self.assertEqual(text.splitlines()[0], "script %08x" % sums[0][1])
        self.assertEqual(scriptlib.parse_ref(text), dict(sums))

    def test_ref_bad(self):
        lines = scriptlib.ref_text(scriptlib.crcs(tables())).splitlines()
        for bad in (lines[1:], lines + lines[:1], ["script xyz"] + lines[1:],
                    ["script"] + lines[1:]):
            with self.assertRaises(scriptlib.DumpError):
                scriptlib.parse_ref("\n".join(bad) + "\n")

    def test_startup(self):
        values = {"spriteqamount": b"\xff\xff", "camerashitable": b"\xff", "labelcnt": b"\5\0\0\0"}

        def read(name, offset, size):
            if name == "max_ammo_amount":
                return struct.pack("<i", offset // 4 + 100)
            return values.get(name, bytes(size))
        got = struct.unpack("<31I", scriptlib.startup(read))
        self.assertEqual(got[15:25], (101, 102, 103, 104, 105, 106, 107, 108, 109, 111))
        self.assertEqual(got[25], 0xff)
        self.assertEqual(got[28], 0xffffffff)
        self.assertEqual(got[30], 5)

    def test_diff_cr(self):
        port, exe = tables(), tables()
        port["level_names"] = b"AB\r" + bytes(30) + b"CD\r" + bytes(44 * 33 - 36)
        exe["level_names"] = b"AB\0" + bytes(30) + b"CD\r" + bytes(44 * 33 - 36)
        lines, total = scriptlib.diff(port, exe)
        self.assertEqual(lines, ["level_names 44 1",
                                 "  level_names index 0: a CR where the EXE ends the text",
                                 "differ: 1 entries"])
        self.assertEqual(total, 1)

    def test_diff_cr_exe(self):
        port, exe = tables(), tables()
        port["skill_names"] = bytes(33 * 4) + b"X\0" + bytes(31)
        exe["skill_names"] = bytes(33 * 4) + b"X\r" + bytes(31)
        lines, _ = scriptlib.diff(port, exe)
        self.assertEqual(lines[1], "  skill_names index 4: the text ends where the EXE has a CR")

    def test_diff_bytes(self):
        port, exe = tables(), tables()
        port["script"] = word(port["script"], 7, 0x01020304)
        port["soundm"] = b"\1" * 450
        lines, total = scriptlib.diff(port, exe)
        self.assertEqual(lines[:2], ["script 20460 1", "  script index 7: 4 bytes"])
        self.assertEqual(lines[2], "soundm 450 450")
        self.assertEqual(lines[-1], "differ: 451 entries")
        self.assertEqual(total, 451)

    def test_diff_equal(self):
        self.assertEqual(scriptlib.diff(tables(), tables()), (["differ: 0 entries"], 0))


# The stand-in: writes DUMP to DN3D_SCRIPT unless DUMP is None and one trace line, then exits.
# With TAIL, it exits first unless GAME.CON of its directory reads as CON + " 99".
PLAY = """
import os, sys
if TAIL:
    with open("GAME.CON", "rb") as f:
        if f.read() != CON + b" 99":
            sys.exit(1)
if DUMP is not None:
    with open(os.environ["DN3D_SCRIPT"], "wb") as f:
        f.write(DUMP)
with open(os.environ["DN3D_TRACE"], "a") as f:
    f.write("0 line\\n")
"""

# Writes its pid to PIDFILE, then never ends.
HANG = """
import os, time
with open(PIDFILE + ".new", "w") as f:
    f.write(str(os.getpid()))
os.rename(PIDFILE + ".new", PIDFILE)
while True:
    time.sleep(1)
"""


class Script(unittest.TestCase):
    def setUp(self):
        top = tempfile.TemporaryDirectory(prefix="test_script-")
        self.addCleanup(top.cleanup)
        self.tree = os.path.join(top.name, "tree")
        shutil.copytree(HERE, os.path.join(self.tree, "tools", "trace"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        os.makedirs(os.path.join(self.tree, "tools", "oracle"))
        shutil.copy(os.path.join(ROOT, "tools", "oracle", "duke3d.cfg"),
                    os.path.join(self.tree, "tools", "oracle"))
        os.makedirs(os.path.join(self.tree, "tools", "oracle", "addr"))
        shutil.copy(os.path.join(ROOT, "tools", "oracle", "addr", "1.5.json"),
                    os.path.join(self.tree, "tools", "oracle", "addr"))
        os.makedirs(os.path.join(self.tree, "tests", "script"))
        with open(os.path.join(self.tree, "tests", "corpus.txt"), "w") as f:
            f.write("1.5/demo1 1.5 DEMO1.DMO E3L11 2706\n")
        self.tables = tables(5)
        self.write_ref(scriptlib.crcs(self.tables))
        self.gamefiles = os.path.join(top.name, "gamefiles")
        install = os.path.join(self.gamefiles, "1.5", "c-drive", "DUKE3D")
        os.makedirs(install)
        for name, data in (("DUKE3D.GRP", b""), ("GAME.CON", CON), ("DEMO1.DMO", bytes(16))):
            with open(os.path.join(install, name), "wb") as f:
                f.write(data)
        self.tmp = os.path.join(top.name, "tmp")
        os.mkdir(self.tmp)
        self.pidfile = os.path.join(top.name, "standin.pid")
        self.proc = None
        self.addCleanup(self.stop)

    def stop(self):
        if self.proc is not None and self.proc.poll() is None:
            self.proc.kill()
            self.proc.communicate()
        if os.path.exists(self.pidfile):
            with open(self.pidfile) as f:
                pid = int(f.read())
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

    def write_ref(self, sums):
        with open(os.path.join(self.tree, "tests", "script", "1.5.txt"), "w") as f:
            f.write(scriptlib.ref_text(sums))

    def standin(self, body, dump=None, tail=False):
        os.makedirs(os.path.join(self.tree, "build"), exist_ok=True)
        exe = os.path.join(self.tree, "build", "duke3d")
        head = "#!%s\nPIDFILE = %r\nDUMP = %r\nTAIL = %r\nCON = %r\n" % (
            sys.executable, self.pidfile, dump, tail, CON)
        with open(exe, "w") as f:
            f.write(head + body)
        os.chmod(exe, 0o755)

    def start(self, *args, gamefiles=True):
        env = dict(os.environ, TMPDIR=self.tmp)
        env.pop("DN3D_GAMEFILES", None)
        if gamefiles:
            env["DN3D_GAMEFILES"] = self.gamefiles
        script = os.path.join(self.tree, "tools", "trace", "script.py")
        self.proc = subprocess.Popen([sys.executable, "-B", script, *args], env=env,
                                     stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True)

    def result(self):
        out, err = self.proc.communicate(timeout=WAIT_S)
        self.assertEqual(os.listdir(self.tmp), [])
        return self.proc.returncode, out, err

    def test_versions(self):
        for version in ("1.4", "1.3d"):
            self.start(version)
            want = "script.py: %s: the port does not play it\n" % version
            self.assertEqual(self.result(), (2, "", want))
        self.start("1.6")
        self.assertEqual(self.result(), (2, "", "script.py: not a version: 1.6\n"))

    def test_gamefiles(self):
        self.start("1.5", gamefiles=False)
        self.assertEqual(self.result(), (2, "", "script.py: DN3D_GAMEFILES is not set\n"))

    def test_equal(self):
        t = dict(self.tables)
        t["script"] = word(t["script"], 3, PORT_ADDRESS + 4 * 9)
        t["actorscrptr"] = word(t["actorscrptr"], 1, PORT_ADDRESS + 4 * 2)
        self.standin(PLAY, scriptlib.make(PORT_ADDRESS, t))
        t["script"] = word(t["script"], 3, SCRIPT_WORD | 9)
        t["actorscrptr"] = word(t["actorscrptr"], 1, SCRIPT_WORD | 2)
        self.write_ref(scriptlib.crcs(t))
        self.start("1.5")
        self.assertEqual(self.result(), (0, "equal: 20 tables\n", ""))

    def test_differ(self):
        t = dict(self.tables)
        t["fta_quotes"] = b"\0" + t["fta_quotes"][1:]
        t["startup"] = b"\0" + t["startup"][1:]
        self.standin(PLAY, scriptlib.make(PORT_ADDRESS, t))
        self.start("1.5")
        self.assertEqual(self.result(), (1, "differ: fta_quotes\ndiffer: startup\n", ""))

    def test_no_dump(self):
        for dump in (None, scriptlib.make(PORT_ADDRESS, self.tables)[:-1],
                     scriptlib.make(0, self.tables), scriptlib.make(PORT_ADDRESS + 4, self.tables)):
            self.standin(PLAY, dump)
            self.start("1.5")
            self.assertEqual(self.result(), (1, "differ: no dump\n", ""))

    def test_tail(self):
        self.standin(PLAY, scriptlib.make(PORT_ADDRESS, self.tables), tail=True)
        self.start("1.5", "--tail")
        self.assertEqual(self.result(), (0, "equal: 20 tables\n", ""))
        self.start("1.5")
        self.assertEqual(self.result(), (1, "differ: no dump\n", ""))

    def test_term(self):
        self.standin(HANG)
        self.start("1.5")
        deadline = time.monotonic() + WAIT_S
        while not os.path.exists(self.pidfile):
            self.assertIsNone(self.proc.poll(), "script.py ended before the stand-in ran")
            self.assertLess(time.monotonic(), deadline, "the stand-in did not start")
            time.sleep(0.05)
        with open(self.pidfile) as f:
            pid = int(f.read())
        self.proc.send_signal(signal.SIGTERM)
        out, _ = self.proc.communicate(timeout=TERM_S)
        self.assertEqual((self.proc.returncode, out), (1, ""))
        self.assertEqual(os.listdir(self.tmp), [])
        with self.assertRaises(ProcessLookupError):
            os.kill(pid, 0)


if __name__ == "__main__":
    unittest.main()
