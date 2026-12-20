#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""test_demo_version.py stopped by a signal leaves no port and no directory.

A stand-in for the port, which writes its PID to a file and sleeps, and an empty directory as
DN3D_GAMEFILES: no game file, no build. For TERM, HUP (where the host names it) and INT in turn,
test_demo_version.py is started on the stand-in with a new TMPDIR and gets the signal once the
PID file is there. Then, in this order: the stand-in is gone, TMPDIR is empty, stderr is empty,
stdout has no `demo_version ok`, the status is 1.
"""
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
WAIT_S = 30
END_S = 30
HANG = """#!%s
import os, time
with open(%r + ".new", "w") as f:
    f.write(str(os.getpid()))
os.rename(%r + ".new", %r)
time.sleep(600)
"""


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


class Stopped(unittest.TestCase):
    def setUp(self):
        top = tempfile.TemporaryDirectory()
        self.addCleanup(top.cleanup)
        self.tmp = os.path.join(top.name, "tmp")
        self.gamefiles = os.path.join(top.name, "gamefiles")
        os.mkdir(self.tmp)
        os.mkdir(self.gamefiles)
        self.pidfile = os.path.join(top.name, "standin.pid")
        self.exe = os.path.join(top.name, "standin")
        with open(self.exe, "w") as f:
            f.write(HANG % (sys.executable, self.pidfile, self.pidfile, self.pidfile))
        os.chmod(self.exe, 0o755)
        self.proc = None
        self.addCleanup(self.stop)

    def stop(self):
        """Kill the test and the stand-in if either still runs."""
        if self.proc is not None and self.proc.poll() is None:
            self.proc.kill()
            self.proc.communicate()
        if os.path.exists(self.pidfile):
            with open(self.pidfile) as f:
                pid = int(f.read())
            if alive(pid):
                os.kill(pid, signal.SIGKILL)

    def stopped_by(self, signum):
        env = dict(os.environ, DN3D_GAMEFILES=self.gamefiles, TMPDIR=self.tmp)
        test = os.path.join(HERE, "test_demo_version.py")
        self.proc = subprocess.Popen([sys.executable, "-B", test, self.exe], env=env,
                                     stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True)
        deadline = time.monotonic() + WAIT_S
        while not os.path.exists(self.pidfile):
            self.assertIsNone(self.proc.poll(), "the test ended before the stand-in ran")
            self.assertLess(time.monotonic(), deadline, "the stand-in did not start")
            time.sleep(0.05)
        with open(self.pidfile) as f:
            pid = int(f.read())
        self.proc.send_signal(signum)
        out, err = self.proc.communicate(timeout=END_S)
        self.assertFalse(alive(pid), "the stand-in still runs")
        self.assertEqual(os.listdir(self.tmp), [])
        self.assertEqual(err, "")
        self.assertNotIn("demo_version ok", out)
        self.assertEqual(self.proc.returncode, 1)

    def test_term(self):
        self.stopped_by(signal.SIGTERM)

    @unittest.skipUnless(hasattr(signal, "SIGHUP"), "the host names no HUP")
    def test_hup(self):
        self.stopped_by(signal.SIGHUP)

    def test_int(self):
        self.stopped_by(signal.SIGINT)


if __name__ == "__main__":
    unittest.main()
