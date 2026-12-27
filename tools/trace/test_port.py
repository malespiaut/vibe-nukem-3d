# SPDX-License-Identifier: GPL-2.0-or-later
"""port.py in a copied tree with a stand-in for the port: no game file, no build."""
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from tracelib import short_line  # noqa: E402
import mkdemo  # noqa: E402
NAME = "1.5/demo1"
REPLAY = "1.5/demo1@E2L3"
OWN = "own/t"
DEMO = bytes(range(16))  # the install's demo: made up, not a shipped one
OWN_SCRIPT = "volume 0\ntic 5 fvel=3\n"
CON = {"GAME.CON": b"game\n", "USER.CON": b"user\n"}  # made up; test_con puts them in the install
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

# PLAY, but exits at once unless DN3D_TRACE_TICS is TICS in decimal in its environment.
TRACE_TICS = """
import os, sys
if os.environ.get("DN3D_TRACE_TICS") != str(TICS):
    sys.exit(1)
""" + PLAY

# Exits at once unless the demo named by /dFILE is a regular file, no link, whose bytes are
# DEMO's with 1 and 2 at 5 and 6 (E2L3); else PLAY.
REPLAYED = """
import os, sys
demo = sys.argv[1][2:]
want = bytearray(DEMO)
want[5:7] = bytes([1, 2])
if os.path.islink(demo) or not os.path.isfile(demo):
    sys.exit(1)
with open(demo, "rb") as f:
    if f.read() != bytes(want):
        sys.exit(1)
""" + PLAY

# Exits at once unless GAME.CON and USER.CON of its directory are links with the bytes of CON
# and no DEFS.CON is there, a dangling link included; else PLAY.
CONS = """
import os, sys
for name in ("GAME.CON", "USER.CON"):
    if not os.path.islink(name):
        sys.exit(1)
    with open(name, "rb") as f:
        if f.read() != CON[name]:
            sys.exit(1)
if os.path.lexists("DEFS.CON"):
    sys.exit(1)
""" + PLAY

# Exits at once unless t.dmo of its directory is a regular file, no link, whose bytes are MADE;
# else PLAY.
MADE_DEMO = """
import os, sys
if os.path.islink("t.dmo") or not os.path.isfile("t.dmo"):
    sys.exit(1)
with open("t.dmo", "rb") as f:
    if f.read() != MADE:
        sys.exit(1)
""" + PLAY

# Exits at once unless duke3d.cfg of its directory is the text of tests/demos/t.cfg; else PLAY.
CFG_FILE = """
import sys
with open("duke3d.cfg") as f:
    if f.read() != "Messages = 0\\n":
        sys.exit(1)
""" + PLAY

# Exits at once unless duke3d.cfg of its directory is the file of tests/demos/t.cfg with the two
# keys of a frame added; else PLAY.
FRAME_CFG_FILE = """
import sys
WANT = "[Screen Setup]\\nScreenGamma = 0\\nMessages = 0\\n\\n[Misc]\\nCrosshairs = 0\\n"
with open("duke3d.cfg") as f:
    if f.read() != WANT:
        sys.exit(1)
""" + PLAY

# Writes the TICS lines of TRACE with 0 put before the seed of the last: a play that diverges.
DIVERGED = """
import os
with open(TRACE) as f:
    lines = f.read().splitlines()[:TICS]
lines[-1] = lines[-1].replace(" seed=", " seed=0", 1)
with open(os.environ["DN3D_TRACE"], "a") as f:
    f.write("".join(line + "\\n" for line in lines))
"""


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
        self.install = install
        os.makedirs(install)
        open(os.path.join(install, "DUKE3D.GRP"), "wb").close()
        with open(os.path.join(install, "DEMO1.DMO"), "wb") as f:
            f.write(DEMO)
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

    def standin(self, body, exe=None, made=b""):
        if exe is None:
            os.makedirs(os.path.join(self.tree, "build"))
            exe = os.path.join(self.tree, "build", "duke3d")
        head = "#!%s\nPIDFILE = %r\nTRACE = %r\nTICS = %d\nDEMO = %r\nCON = %r\nMADE = %r\n" % (
            sys.executable, self.pidfile, self.trace, self.tics, DEMO, CON, made)
        with open(exe, "w") as f:
            f.write(head + body)
        os.chmod(exe, 0o755)

    def start(self, gamefiles, *options, name=NAME, keep=None, frame_tics=None):
        env = dict(os.environ, DN3D_GAMEFILES=gamefiles, TMPDIR=self.tmp)
        # Exported by a caller, the variable would put a stand-in's lines in its DIR.
        env.pop("DN3D_KEEP_TRACES", None)
        if keep is not None:
            env["DN3D_KEEP_TRACES"] = keep
        env.pop("DN3D_UNTIMED", None)  # test_untimed shows port.py sets it itself
        env.pop("DN3D_TRACE_TICS", None)  # and test_trace_tics this one
        env.pop("DN3D_FRAME_TICS", None)  # test_frame_keys puts it back with frame_tics=
        if frame_tics is not None:
            env["DN3D_FRAME_TICS"] = frame_tics
        port = os.path.join(self.tree, "tools", "trace", "port.py")
        self.proc = subprocess.Popen([sys.executable, port, name, *options], cwd=self.cwd, env=env,
                                     stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True)

    def test_term(self):
        # One run with DN3D_KEEP_TRACES and one without: each exits 1 with nothing on stdout,
        # and the first keeps no trace.
        self.standin(HANG)
        keep = os.path.join(self.cwd, "kept")
        self.term(keep)
        self.term(None)
        self.assertFalse(os.path.exists(keep), "a stopped run kept a trace")

    def term(self, keep):
        """TERM once the stand-in runs: exit 1, no stdout, the stand-in ended, TMPDIR empty."""
        self.start(os.path.join(self.cwd, "gamefiles"), keep=keep)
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
        os.remove(self.pidfile)  # the next run's stand-in writes its own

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

    def test_trace_tics(self):
        self.standin(TRACE_TICS)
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

    def test_con(self):
        # The install has GAME.CON and USER.CON and no DEFS.CON.
        for name, data in CON.items():
            with open(os.path.join(self.install, name), "wb") as f:
                f.write(data)
        self.standin(CONS)
        self.start(os.path.join(self.cwd, "gamefiles"), "--equal-tics", str(self.tics))
        out, _ = self.proc.communicate(timeout=WAIT_S)
        self.assertEqual(out, "equal\n")
        self.assertEqual(self.proc.returncode, 0)

    def test_replay(self):
        # A replay on E2L3 whose committed trace is the short form of NAME's.
        with open(self.trace) as f:
            short = [short_line(x) for x in f.read().splitlines()[:self.tics]]
        with open(os.path.join(self.tree, "tests", "traces", REPLAY + ".trace"), "w") as f:
            f.write("".join(x + "\n" for x in short))
        with open(os.path.join(self.tree, "tests", "corpus.txt"), "a") as f:
            f.write("%s 1.5 DEMO1.DMO E2L3 %d\n" % (REPLAY, self.tics))
        self.standin(REPLAYED)
        gamefiles = os.path.join(self.cwd, "gamefiles")
        self.start(gamefiles, name=REPLAY)
        out, _ = self.proc.communicate(timeout=WAIT_S)
        self.assertEqual(out, "identical: %d tics\n" % self.tics)
        self.assertEqual(self.proc.returncode, 0)

        # --equal-tics compares columns, which a short trace has not: no stand-in starts.
        self.standin(HANG, os.path.join(self.tree, "build", "duke3d"))
        self.start(gamefiles, "--equal-tics", "1", name=REPLAY)
        out, err = self.proc.communicate(timeout=WAIT_S)
        self.assertEqual(self.proc.returncode, 2)
        self.assertEqual(out, "")
        self.assertEqual(len(err.splitlines()), 1)
        self.assertFalse(os.path.exists(self.pidfile), "the stand-in started")

    def own_tree(self, script):
        """The line own/t, its script and its committed trace, NAME's; the install has no T.DMO."""
        os.makedirs(os.path.join(self.tree, "tests", "demos"))
        path = os.path.join(self.tree, "tests", "demos", "t.txt")
        with open(path, "w") as f:
            f.write(script)
        os.makedirs(os.path.join(self.tree, "tests", "traces", "own"))
        shutil.copy(self.trace, os.path.join(self.tree, "tests", "traces", OWN + ".trace"))
        with open(os.path.join(self.tree, "tests", "corpus.txt"), "a") as f:
            f.write("%s 1.5 T.DMO E1L1 %d\n" % (OWN, self.tics))
        return path

    def test_own(self):
        made = mkdemo.demo_from_script(self.own_tree(OWN_SCRIPT))
        self.standin(MADE_DEMO, made=made)
        self.start(os.path.join(self.cwd, "gamefiles"), name=OWN)
        out, _ = self.proc.communicate(timeout=WAIT_S)
        self.assertEqual(out, "identical: %d tics\n" % self.tics)
        self.assertEqual(self.proc.returncode, 0)

    def test_demo_file(self):
        # The stand-in plays only the bytes of the file, which are not mkdemo.py's of the script.
        self.own_tree(OWN_SCRIPT)
        path = os.path.join(self.cwd, "given.dmo")
        with open(path, "wb") as f:
            f.write(DEMO)
        self.standin(MADE_DEMO, made=DEMO)
        gamefiles = os.path.join(self.cwd, "gamefiles")
        self.start(gamefiles, "--demo-file", path, name=OWN)
        out, _ = self.proc.communicate(timeout=WAIT_S)
        self.assertEqual(out, "identical: %d tics\n" % self.tics)
        self.assertEqual(self.proc.returncode, 0)

        # A line that is no own line, and a file that cannot be read: no stand-in starts.
        self.standin(HANG, os.path.join(self.tree, "build", "duke3d"))
        for name, given in ((NAME, path), (OWN, path + ".none")):
            self.start(gamefiles, "--demo-file", given, name=name)
            out, err = self.proc.communicate(timeout=WAIT_S)
            self.assertEqual((self.proc.returncode, out), (2, ""))
            self.assertEqual(len(err.splitlines()), 1, err)
        self.assertFalse(os.path.exists(self.pidfile), "the stand-in started")
        self.assertEqual(os.listdir(self.tmp), [])

    def test_own_cfg(self):
        """The copy of tests/demos/t.cfg is the port's duke3d.cfg, not the oracle's."""
        made = mkdemo.demo_from_script(self.own_tree(OWN_SCRIPT))
        with open(os.path.join(self.tree, "tests", "demos", "t.cfg"), "w") as f:
            f.write("Messages = 0\n")
        self.standin(CFG_FILE, made=made)
        self.start(os.path.join(self.cwd, "gamefiles"), name=OWN)
        out, _ = self.proc.communicate(timeout=WAIT_S)
        self.assertEqual(out, "identical: %d tics\n" % self.tics)
        self.assertEqual(self.proc.returncode, 0)

    def test_frame_keys(self):
        """With DN3D_FRAME_TICS the keys of a frame are added to the line's own file, whichever
        file the line has."""
        made = mkdemo.demo_from_script(self.own_tree(OWN_SCRIPT))
        with open(os.path.join(self.tree, "tests", "demos", "t.cfg"), "w") as f:
            f.write("[Screen Setup]\nMessages = 0\n")
        self.standin(FRAME_CFG_FILE, made=made)
        self.start(os.path.join(self.cwd, "gamefiles"), name=OWN, frame_tics="20")
        out, _ = self.proc.communicate(timeout=WAIT_S)
        self.assertEqual(out, "identical: %d tics\n" % self.tics)
        self.assertEqual(self.proc.returncode, 0)

    def test_own_refused(self):
        self.own_tree("tic 0\n")
        self.standin(HANG)
        self.start(os.path.join(self.cwd, "gamefiles"), name=OWN)
        out, err = self.proc.communicate(timeout=WAIT_S)
        self.assertEqual(self.proc.returncode, 2)
        self.assertEqual(out, "")
        self.assertEqual(len(err.splitlines()), 1, err)
        self.assertIn("t.txt:1: 0 is not in 1 to 1048576", err)
        self.assertFalse(os.path.exists(self.pidfile), "the stand-in started")
        self.assertEqual(os.listdir(self.tmp), [])

    def kept(self, body):
        """Stdout, exit status and bytes of the file DN3D_KEEP_TRACES gives for NAME."""
        self.standin(body)
        keep = os.path.join(self.cwd, "kept")
        self.start(os.path.join(self.cwd, "gamefiles"), keep=keep)
        out, _ = self.proc.communicate(timeout=WAIT_S)
        with open(os.path.join(keep, NAME + ".trace"), "rb") as f:
            return out, self.proc.returncode, f.read()

    def committed(self):
        with open(self.trace) as f:
            return f.read().splitlines()[:self.tics]

    def test_keep(self):
        want = self.committed()
        out, status, data = self.kept(PLAY)
        self.assertEqual(out, "identical: %d tics\n" % self.tics)
        self.assertEqual(status, 0)
        self.assertEqual(data, "".join(x + "\n" for x in want).encode())

    def test_keep_diverged(self):
        want = self.committed()
        want[-1] = want[-1].replace(" seed=", " seed=0", 1)
        out, status, data = self.kept(DIVERGED)
        self.assertEqual(out, "first divergence at tic %d: seed differ\n" % (self.tics - 1))
        self.assertEqual(status, 1)
        self.assertEqual(data, "".join(x + "\n" for x in want).encode())

    def test_keep_unset(self):
        # Without DN3D_KEEP_TRACES, once port.py has ended, no .trace file is under the test's
        # directory outside tree/tests/traces.
        self.standin(PLAY)
        self.start(os.path.join(self.cwd, "gamefiles"))
        out, _ = self.proc.communicate(timeout=WAIT_S)
        self.assertEqual(self.proc.returncode, 0)
        committed = os.path.join(self.tree, "tests", "traces")
        made = [os.path.join(d, n) for d, _, names in os.walk(os.path.dirname(self.cwd))
                for n in names if n.endswith(".trace") and not d.startswith(committed)]
        self.assertEqual(made, [])

    def test_keep_exported(self):
        # DN3D_KEEP_TRACES in the environment of the test does not reach port.py: no DIR is made.
        self.standin(PLAY)
        keep = os.path.join(self.cwd, "kept")
        with mock.patch.dict(os.environ, {"DN3D_KEEP_TRACES": keep}):
            self.start(os.path.join(self.cwd, "gamefiles"))
        self.proc.communicate(timeout=WAIT_S)
        self.assertEqual(self.proc.returncode, 0)
        self.assertFalse(os.path.exists(keep), "a stand-in's lines were kept")


class FrameConfig(unittest.TestCase):
    def test_keys(self):
        # The oracle's file plus two keys: the keys, and nothing else, are what a frame adds.
        import port
        with open(os.path.join(ROOT, "tools", "oracle", "duke3d.cfg")) as f:
            oracle = f.read()
        text = port.frame_config(oracle)
        self.assertEqual(text.split("\n")[1], "ScreenGamma = 0")
        self.assertTrue(text.endswith("\n[Misc]\nCrosshairs = 0\n"))
        plain = text.replace("ScreenGamma = 0\n", "", 1).removesuffix("\n[Misc]\nCrosshairs = 0\n")
        self.assertEqual(plain, oracle)


if __name__ == "__main__":
    unittest.main()
