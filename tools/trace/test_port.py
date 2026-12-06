# SPDX-License-Identifier: GPL-2.0-or-later
"""port.py in a copied tree with a stand-in for build/duke3d: no game file, no build."""
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
NAME = "1.5/demo1"
WAIT_S = 120
TERM_S = 10

# Writes its pid to PIDFILE, then never ends and writes no trace line.
HANG = """
import os, time
with open(PIDFILE + ".new", "w") as f:
    f.write(str(os.getpid()))
os.rename(PIDFILE + ".new", PIDFILE)
while True:
    time.sleep(1)
"""

# Exits at once without duke3d.grp in its directory, else writes the TICS lines of TRACE.
PLAY = """
import os, sys
try:
    open("duke3d.grp", "rb").close()
except OSError:
    sys.exit(1)
with open(TRACE) as f:
    lines = f.read().splitlines()[:TICS]
with open(os.environ["DN3D_TRACE"], "a") as f:
    f.write("".join(line + "\\n" for line in lines))
"""

# PLAY, but exits at once unless DN3D_UNTIMED is 1 in its environment.
UNTIMED = """
import os, sys
if os.environ.get("DN3D_UNTIMED") != "1":
    sys.exit(1)
""" + PLAY


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


class Port(unittest.TestCase):
    def setUp(self):
        top = tempfile.TemporaryDirectory(prefix="test_port-")
        self.addCleanup(top.cleanup)
        self.tree = os.path.join(top.name, "tree")
        shutil.copytree(HERE, os.path.join(self.tree, "tools", "trace"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        os.makedirs(os.path.join(self.tree, "tools", "oracle"))
        shutil.copy(os.path.join(ROOT, "tools", "oracle", "duke3d.cfg"),
                    os.path.join(self.tree, "tools", "oracle"))
        with open(os.path.join(ROOT, "tests", "corpus.txt")) as f:
            line = [x for x in f if x.split()[:1] == [NAME]][0]
        self.tics = int(line.split()[4])
        os.makedirs(os.path.join(self.tree, "tests", "traces", "1.5"))
        with open(os.path.join(self.tree, "tests", "corpus.txt"), "w") as f:
            f.write(line)
        self.trace = os.path.join(self.tree, "tests", "traces", NAME + ".trace")
        shutil.copy(os.path.join(ROOT, "tests", "traces", NAME + ".trace"), self.trace)

        # The install, under the directory port.py is started in.
        self.cwd = os.path.join(top.name, "cwd")
        install = os.path.join(self.cwd, "gamefiles", "1.5", "c-drive", "DUKE3D")
        os.makedirs(install)
        for name in ("DUKE3D.GRP", "DEMO1.DMO"):
            open(os.path.join(install, name), "wb").close()
        self.tmp = os.path.join(top.name, "tmp")
        os.mkdir(self.tmp)
        self.pidfile = os.path.join(top.name, "standin.pid")
        self.proc = None
        self.addCleanup(self.stop)

    def stop(self):
        """Kill port.py and the stand-in if either still runs."""
        if self.proc is not None and self.proc.poll() is None:
            self.proc.kill()
            self.proc.communicate()
        if os.path.exists(self.pidfile):
            with open(self.pidfile) as f:
                pid = int(f.read())
            if alive(pid):
                os.kill(pid, signal.SIGKILL)

    def standin(self, body, exe=None):
        if exe is None:
            os.makedirs(os.path.join(self.tree, "build"))
            exe = os.path.join(self.tree, "build", "duke3d")
        head = "#!%s\nPIDFILE = %r\nTRACE = %r\nTICS = %d\n" % (
            sys.executable, self.pidfile, self.trace, self.tics)
        with open(exe, "w") as f:
            f.write(head + body)
        os.chmod(exe, 0o755)

    def start(self, gamefiles, *options):
        env = dict(os.environ, DN3D_GAMEFILES=gamefiles, TMPDIR=self.tmp)
        env.pop("DN3D_UNTIMED", None)  # test_untimed shows port.py sets it itself
        port = os.path.join(self.tree, "tools", "trace", "port.py")
        self.proc = subprocess.Popen([sys.executable, port, NAME, *options], cwd=self.cwd, env=env,
                                     stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True)

    def test_term(self):
        self.standin(HANG)
        self.start(os.path.join(self.cwd, "gamefiles"))
        deadline = time.monotonic() + WAIT_S
        while not os.path.exists(self.pidfile):
            self.assertIsNone(self.proc.poll(), "port.py ended before the stand-in ran")
            self.assertLess(time.monotonic(), deadline, "the stand-in did not start")
            time.sleep(0.05)
        with open(self.pidfile) as f:
            pid = int(f.read())
        self.proc.send_signal(signal.SIGTERM)
        out, _ = self.proc.communicate(timeout=TERM_S)
        self.assertEqual(self.proc.returncode, 1)
        self.assertEqual(out, "")
        self.assertFalse(alive(pid), "the stand-in still runs")
        self.assertEqual(os.listdir(self.tmp), [])

    def test_relative(self):
        self.standin(PLAY)
        # Without options port.py prints the line of tracediff.py; with --equal-tics, "equal".
        self.start("gamefiles", "--equal-tics", str(self.tics))
        out, _ = self.proc.communicate(timeout=WAIT_S)
        self.assertEqual(out, "equal\n")
        self.assertEqual(self.proc.returncode, 0)

    def test_untimed(self):
        self.standin(UNTIMED)
        self.start(os.path.join(self.cwd, "gamefiles"), "--equal-tics", str(self.tics))
        out, _ = self.proc.communicate(timeout=WAIT_S)
        self.assertEqual(out, "equal\n")
        self.assertEqual(self.proc.returncode, 0)

    def test_exe(self):
        # --exe names a stand-in outside the tree, and the tree has no build/duke3d.
        exe = os.path.join(self.cwd, "other", "duke3d")
        os.makedirs(os.path.dirname(exe))
        self.standin(PLAY, exe)
        self.start(os.path.join(self.cwd, "gamefiles"), "--exe", exe, "--equal-tics",
                   str(self.tics))
        out, _ = self.proc.communicate(timeout=WAIT_S)
        self.assertFalse(os.path.exists(os.path.join(self.tree, "build", "duke3d")))
        self.assertEqual(out, "equal\n")
        self.assertEqual(self.proc.returncode, 0)


if __name__ == "__main__":
    unittest.main()
