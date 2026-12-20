# SPDX-License-Identifier: GPL-2.0-or-later
"""record.py with a stand-in for the port: no game file, no build."""
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkdemo  # noqa: E402

RECORD = os.path.join(HERE, "record.py")
SCRIPT = "volume 1\nlevel 2\nskill 3\nffire 1\nname DUKE\ntic 5 fvel=3\ntic 2 bits=4\n"
ARGS = ["/v2", "/l3", "/s3", "/r"]
WAIT_S = 120
TERM_S = 10

# Writes its pid to PIDFILE; exits 4 unless its arguments are ARGS, DN3D_UNTIMED is 1 and the
# file DN3D_INPUT names holds INPUT; else writes MADE to demo1.dmo, or what BODY says.
HEAD = """
import os, sys, time
with open(PIDFILE + ".new", "w") as f:
    f.write(str(os.getpid()))
os.rename(PIDFILE + ".new", PIDFILE)
if sys.argv[1:] != ARGS or os.environ.get("DN3D_UNTIMED") != "1":
    sys.exit(4)
with open(os.environ["DN3D_INPUT"], "rb") as f:
    if f.read() != INPUT:
        sys.exit(4)
"""
WRITES = HEAD + """
with open("demo1.dmo", "wb") as f:
    f.write(MADE)
"""
FAILS = HEAD + "sys.exit(3)\n"
NO_FILE = HEAD + "sys.exit(0)\n"
SLEEPS = HEAD + """
while True:
    time.sleep(1)
"""


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


class Record(unittest.TestCase):
    def setUp(self):
        top = tempfile.TemporaryDirectory(prefix="test_record-")
        self.addCleanup(top.cleanup)
        self.top = top.name
        install = os.path.join(self.top, "gamefiles", "1.5", "c-drive", "DUKE3D")
        os.makedirs(install)
        open(os.path.join(install, "DUKE3D.GRP"), "wb").close()
        self.tmp = os.path.join(self.top, "tmp")
        os.mkdir(self.tmp)
        self.pidfile = os.path.join(self.top, "standin.pid")
        self.exe = os.path.join(self.top, "duke3d")
        self.proc = None
        self.addCleanup(self.stop)

    def stop(self):
        """Kill record.py and the stand-in if either still runs."""
        if self.proc is not None and self.proc.poll() is None:
            self.proc.kill()
            self.proc.communicate()
        if os.path.exists(self.pidfile):
            with open(self.pidfile) as f:
                pid = int(f.read())
            if alive(pid):
                os.kill(pid, signal.SIGKILL)

    def script(self, text):
        path = os.path.join(self.top, "s.txt")
        with open(path, "w") as f:
            f.write(text)
        return path

    def standin(self, body, made=b""):
        fields, runs = mkdemo.parse_script(SCRIPT)
        records = b"".join(mkdemo.RECORD.pack(*r) * n for n, r in runs)
        head = "#!%s\nPIDFILE = %r\nARGS = %r\nINPUT = %r\nMADE = %r\n" % (
            sys.executable, self.pidfile, ARGS, records, made)
        with open(self.exe, "w") as f:
            f.write(head + body)
        os.chmod(self.exe, 0o755)

    def start(self, *args, code=None, gamefiles=None):
        if gamefiles is None:
            gamefiles = os.path.join(self.top, "gamefiles")
        env = dict(os.environ, DN3D_GAMEFILES=gamefiles, TMPDIR=self.tmp)
        command = [sys.executable, RECORD]
        if code is not None:
            command = [sys.executable, "-c", code, RECORD]
        self.proc = subprocess.Popen(command + list(args), cwd=self.top, env=env,
                                     stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True)

    def run_record(self, *args, code=None, gamefiles=None):
        self.start(*args, code=code, gamefiles=gamefiles)
        out, err = self.proc.communicate(timeout=WAIT_S)
        self.assertEqual(os.listdir(self.tmp), [])
        return self.proc.returncode, out, err

    def assert_refused(self, text, reason):
        self.standin(WRITES)
        status, out, err = self.run_record(self.script(text), "--same", "--exe", self.exe)
        self.assertEqual(status, 2, err)
        self.assertEqual(out, "")
        self.assertEqual(len(err.splitlines()), 1, err)
        self.assertIn(reason, err)
        self.assertFalse(os.path.exists(self.pidfile), "the stand-in started")

    def test_refused(self):
        base = "ffire 1\ntic 5\n"
        self.assert_refused("tic 5\n", "ffire 0: the port records 1")
        self.assert_refused("ffire 2\ntic 5\n", "ffire 2: the port records 1")
        for field in ("coop", "monsters_off", "respawn_monsters", "respawn_items",
                      "respawn_inventory", "playerai"):
            self.assert_refused("%s 1\n" % field + base, "%s 1: the port records 0" % field)
        self.assert_refused("ffire 1\nplayers 2\ntic 5\n", "s.txt:2: ")
        self.assert_refused("ffire 1\ntic 2520\n", "2520 tics, a multiple of 2520")
        self.assert_refused("ffire 1\ntic 2000\ntic 3040\n", "5040 tics, a multiple of 2520")
        self.assert_refused("ffire 1\ntic 0\n", "s.txt:2: 0 is not in 1 to 1048576")

    def test_header_refused(self):
        base = "ffire 1\nname DUKE\ntic 5\n"
        self.assert_refused("skill 4\n" + base, "skill 4: above 3")
        # Refused for its skill, not for respawn_monsters, which the port records 1 for it.
        self.assert_refused("skill 4\nrespawn_monsters 1\n" + base, "skill 4: above 3")
        self.assert_refused("level 11\n" + base, "level 11: above 10")
        # Skill 3 and level 10 pass on to the next check.
        self.assert_refused("skill 3\nlevel 10\nffire 2\nname DUKE\ntic 5\n",
                            "ffire 2: the port records 1")

    def test_name_refused(self):
        self.assert_refused("ffire 1\ntic 5\n", "no name: the port records XDUKE")
        self.assert_refused("ffire 1\nname DUKe\ntic 5\n", "name DUKe: a lower-case letter")
        self.assert_refused("ffire 1\nname DUKENUKEM3D\ntic 5\n",
                            "name DUKENUKEM3D: 11 characters, more than 10")
        self.assert_refused('ffire 1\nname DU"KE\ntic 5\n', 'name DU"KE: a "')

    def test_usage(self):
        self.standin(WRITES)
        path = self.script(SCRIPT)
        for args in ([], [path], [path, "out", "--same"], [path, "out", "more"],
                     [path, "--bogus"]):
            status, out, err = self.run_record(*args, "--exe", self.exe)
            self.assertEqual(status, 2, args)
            self.assertEqual(out, "")
            self.assertEqual(len(err.splitlines()), 1, err)
        status, _, err = self.run_record(path, "--same", "--exe", self.exe + ".none")
        self.assertEqual(status, 2)
        self.assertEqual(len(err.splitlines()), 1, err)
        status, _, err = self.run_record(path, "--same", "--exe", self.exe, gamefiles="")
        self.assertEqual((status, err), (2, "record.py: DN3D_GAMEFILES is not set\n"))
        self.assertFalse(os.path.exists(self.pidfile), "the stand-in started")

    def test_same(self):
        made = mkdemo.make_demo(*mkdemo.parse_script(SCRIPT))
        self.standin(WRITES, made)
        status, out, err = self.run_record(self.script(SCRIPT), "--same", "--exe", self.exe)
        self.assertEqual((status, out, err), (0, "the same bytes: %d\n" % len(made), ""))

        other = bytearray(made)
        other[700] ^= 1
        self.standin(WRITES, bytes(other))
        status, out, err = self.run_record(self.script(SCRIPT), "--same", "--exe", self.exe)
        self.assertEqual((status, out), (1, "first difference at offset 700\n"))

        self.standin(WRITES, made[:690])
        status, out, err = self.run_record(self.script(SCRIPT), "--same", "--exe", self.exe)
        self.assertEqual((status, out), (1, "first difference at offset 690\n"))

    def test_out(self):
        self.standin(WRITES, b"recorded")
        out_path = os.path.join(self.top, "out.dmo")
        status, out, err = self.run_record(self.script(SCRIPT), out_path, "--exe", self.exe)
        self.assertEqual((status, out, err), (0, "%s: 8 bytes\n" % out_path, ""))
        with open(out_path, "rb") as f:
            self.assertEqual(f.read(), b"recorded")

        missing = os.path.join(self.top, "no", "out.dmo")
        status, out, err = self.run_record(self.script(SCRIPT), missing, "--exe", self.exe)
        self.assertEqual((status, out), (1, ""))
        self.assertEqual(len(err.splitlines()), 1, err)

    def test_port_fails(self):
        for body, reason in ((FAILS, "the port exited with status 3"),
                             (NO_FILE, "the port left no demo1.dmo")):
            self.standin(body)
            status, out, err = self.run_record(self.script(SCRIPT), "--same", "--exe", self.exe)
            self.assertEqual((status, out), (1, ""))
            self.assertEqual(err, "record.py: %s\n" % reason)

    def test_timeout(self):
        self.standin(SLEEPS)
        code = ("import sys; sys.argv = sys.argv[1:]; sys.path.insert(0, %r); "
                "import record; record.TIMEOUT_S = 1; sys.exit(record.main(sys.argv[1:]))" % HERE)
        status, out, err = self.run_record(self.script(SCRIPT), "--same", "--exe", self.exe,
                                           code=code)
        self.assertEqual((status, out), (1, ""))
        self.assertEqual(err, "record.py: the port ran for more than 1 s\n")
        with open(self.pidfile) as f:
            self.assertFalse(alive(int(f.read())), "the stand-in still runs")

    def test_term(self):
        self.standin(SLEEPS)
        self.start(self.script(SCRIPT), "--same", "--exe", self.exe)
        deadline = time.monotonic() + WAIT_S
        while not os.path.exists(self.pidfile):
            self.assertIsNone(self.proc.poll(), "record.py ended before the stand-in ran")
            self.assertLess(time.monotonic(), deadline, "the stand-in did not start")
            time.sleep(0.05)
        with open(self.pidfile) as f:
            pid = int(f.read())
        self.proc.send_signal(signal.SIGTERM)
        out, _ = self.proc.communicate(timeout=TERM_S)
        self.assertEqual((self.proc.returncode, out), (1, ""))
        self.assertFalse(alive(pid), "the stand-in still runs")
        self.assertEqual(os.listdir(self.tmp), [])


if __name__ == "__main__":
    unittest.main()
