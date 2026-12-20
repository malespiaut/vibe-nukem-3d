# SPDX-License-Identifier: GPL-2.0-or-later
"""status.py in a copied tree with a stand-in for the port: no game file, no build."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from tracelib import short_line  # noqa: E402
FIRST = "1.5/demo1@E2L3"
SECOND = "1.5/demo1@E2L4"
OWN = "own/t"
TICS = 10
DEMO = bytes(range(16))  # the install's demo: made up, not a shipped one
WAIT_S = 120
STATUS = os.path.join("tests", "corpus-status.txt")

# Writes the TICS lines of TRACE, changed as MODE says: "tic" changes line 5, "short" keeps 7,
# "once" removes this file first, so that the next port.py finds no port.
PLAY = """
import os, sys
if MODE == "once":
    os.remove(sys.argv[0])
with open(TRACE) as f:
    lines = f.read().splitlines()[:TICS]
if MODE == "tic":
    lines[5] = "%08x" % (int(lines[5], 16) ^ 1)
if MODE == "short":
    lines = lines[:7]
with open(os.environ["DN3D_TRACE"], "a") as f:
    f.write("".join(line + "\\n" for line in lines))
"""


def git_free_env():
    """os.environ without what `git rev-parse --local-env-vars` lists, as gitenv_test.sh does."""
    env = {"PATH": os.environ.get("PATH", os.defpath)}
    names = subprocess.run(["git", "rev-parse", "--local-env-vars"], env=env, check=True,
                           capture_output=True, text=True).stdout.split()
    return {k: v for k, v in os.environ.items() if k not in names}


class Status(unittest.TestCase):
    def setUp(self):
        top = tempfile.TemporaryDirectory(prefix="test_status-")
        self.addCleanup(top.cleanup)
        self.tree = os.path.join(top.name, "tree")
        shutil.copytree(HERE, os.path.join(self.tree, "tools", "trace"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        os.makedirs(os.path.join(self.tree, "tools", "oracle"))
        shutil.copy(os.path.join(ROOT, "tools", "oracle", "duke3d.cfg"),
                    os.path.join(self.tree, "tools", "oracle"))
        os.makedirs(os.path.join(self.tree, "tools", "check"))
        shutil.copy(os.path.join(ROOT, "tools", "check", "baseline.py"),
                    os.path.join(self.tree, "tools", "check"))

        # Two replays whose committed trace is short: the short form of 1.5/demo1's first tics.
        with open(os.path.join(ROOT, "tests", "traces", "1.5", "demo1.trace")) as f:
            short = [short_line(x) for x in f.read().splitlines()[:TICS]]
        os.makedirs(os.path.join(self.tree, "tests", "traces", "1.5"))
        self.trace = os.path.join(self.tree, "tests", "traces", FIRST + ".trace")
        with open(os.path.join(self.tree, "tests", "corpus.txt"), "w") as f:
            f.write("# NAME VERSION DEMO MAP TICS\n1.5/demo1 1.5 DEMO1.DMO E3L11 2706\n")
            for name in (FIRST, SECOND):
                f.write("%s 1.5 DEMO1.DMO %s %d\n" % (name, name[-4:], TICS))
                with open(os.path.join(self.tree, "tests", "traces", name + ".trace"), "w") as t:
                    t.write("".join(x + "\n" for x in short))

        install = os.path.join(top.name, "gamefiles", "1.5", "c-drive", "DUKE3D")
        os.makedirs(install)
        open(os.path.join(install, "DUKE3D.GRP"), "wb").close()
        with open(os.path.join(install, "DEMO1.DMO"), "wb") as f:
            f.write(DEMO)
        self.tmp = os.path.join(top.name, "tmp")
        os.mkdir(self.tmp)
        self.env = dict(git_free_env(), DN3D_GAMEFILES=os.path.dirname(os.path.dirname(
            os.path.dirname(install))), TMPDIR=self.tmp)

    def tearDown(self):
        self.assertEqual(os.listdir(self.tmp), [])

    def standin(self, mode):
        exe = os.path.join(self.tree, "build", "duke3d")
        os.makedirs(os.path.dirname(exe), exist_ok=True)
        head = "#!%s\nTRACE = %r\nTICS = %d\nMODE = %r\n" % (
            sys.executable, self.trace, TICS, mode)
        with open(exe, "w") as f:
            f.write(head + PLAY)
        os.chmod(exe, 0o755)

    def write_status(self, *lines):
        with open(os.path.join(self.tree, STATUS), "w") as f:
            f.write("".join(x + "\n" for x in lines))

    def read_status(self):
        with open(os.path.join(self.tree, STATUS)) as f:
            return f.read()

    def run_status(self, *args):
        status = os.path.join(self.tree, "tools", "trace", "status.py")
        # Exported by a caller, the variable would put a stand-in's lines in its DIR.
        env = {k: v for k, v in self.env.items() if k != "DN3D_KEEP_TRACES"}
        return subprocess.run([sys.executable, status, *args], cwd=self.tree, env=env,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True,
                              timeout=WAIT_S)

    def assert_exit(self, want, *args):
        done = self.run_status(*args)
        self.assertEqual(done.returncode, want, done.stdout + done.stderr)
        return done

    def test_equal(self):
        self.standin("equal")
        self.write_status(FIRST + " equal", SECOND + " equal")
        done = self.assert_exit(0, FIRST)
        self.assertEqual(done.stdout, FIRST + " equal\n")
        self.write_status(FIRST + " 5", SECOND + " equal")
        done = self.assert_exit(1, FIRST)
        self.assertEqual(done.stdout, FIRST + " equal\n")
        self.write_status(SECOND + " equal")
        self.assert_exit(1, FIRST)

    def test_tic(self):
        self.standin("tic")
        self.write_status(FIRST + " 5", SECOND + " equal")
        done = self.assert_exit(0, FIRST)
        self.assertEqual(done.stdout, FIRST + " 5\n")

    def test_short(self):
        self.standin("short")
        self.write_status(FIRST + " 7", SECOND + " equal")
        done = self.assert_exit(0, FIRST)
        self.assertEqual(done.stdout, FIRST + " 7\n")

    def test_check(self):
        self.write_status(FIRST + " equal", SECOND + " 9")
        self.assert_exit(0, "--check")
        # Each wrong file, and what the one line on stderr names.
        for lines, named in (([FIRST + " equal"], SECOND),
                             ([FIRST + " equal", SECOND + " 9", SECOND + " 9"], ":3: "),
                             ([SECOND + " 9", FIRST + " equal"], SECOND + " 9"),
                             ([FIRST + " x", SECOND + " 9"], FIRST + " x"),
                             ([FIRST + " equal", SECOND + " 10"], SECOND + " 10")):
            self.write_status(*lines)
            err = self.assert_exit(1, "--check").stderr
            self.assertEqual(len(err.splitlines()), 1, err)
            self.assertIn(named, err)

    def test_improved(self):
        def git(*args):
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c",
                            "commit.gpgsign=false", "-c", "init.defaultBranch=main", *args],
                           cwd=self.tree, env=self.env, check=True, capture_output=True)

        def improved(base, now):
            self.write_status(*base)
            git("add", STATUS)
            git("commit", "-q", "--allow-empty", "-m", "base")
            self.write_status(*now)
            return self.run_status("--improved", "HEAD").returncode

        git("init", "-q")
        git("commit", "-q", "--allow-empty", "-m", "no file")
        self.write_status(FIRST + " 3", SECOND + " 6")
        self.assertEqual(self.run_status("--improved", "HEAD").returncode, 2)
        base = [FIRST + " 3", SECOND + " 6"]
        self.assertEqual(improved(base, [FIRST + " 4", SECOND + " 6"]), 0)
        self.assertEqual(improved(base, base), 1)
        self.assertEqual(improved(base, [FIRST + " 4", SECOND + " 5"]), 1)
        self.assertEqual(improved([FIRST + " 3", SECOND + " equal"],
                                  [FIRST + " 4", SECOND + " 6"]), 1)

    def test_all_equal(self):
        self.write_status(FIRST + " equal", SECOND + " equal")
        self.assert_exit(0, "--all-equal")
        self.write_status(FIRST + " equal", SECOND + " 6")
        self.assert_exit(1, "--all-equal")

    def test_write(self):
        self.standin("equal")
        self.write_status(FIRST + " 5", SECOND + " 5")
        self.assert_exit(0, "--write")
        self.assertEqual(self.read_status(), FIRST + " equal\n" + SECOND + " equal\n")

        # The first replay's stand-in removes itself: the second finds no port.
        self.standin("once")
        self.write_status(FIRST + " 5", SECOND + " 5")
        self.assert_exit(2, "--write")
        self.assertEqual(self.read_status(), FIRST + " 5\n" + SECOND + " 5\n")

    def test_own(self):
        # own/t, a demo made from tests/demos/t.txt, after the two replays; its trace is full.
        os.makedirs(os.path.join(self.tree, "tests", "demos"))
        with open(os.path.join(self.tree, "tests", "demos", "t.txt"), "w") as f:
            f.write("tic %d\n" % TICS)
        with open(os.path.join(self.tree, "tests", "corpus.txt"), "a") as f:
            f.write("%s 1.5 T.DMO E1L1 %d\n" % (OWN, TICS))
        os.makedirs(os.path.join(self.tree, "tests", "traces", "own"))
        self.trace = os.path.join(self.tree, "tests", "traces", OWN + ".trace")
        shutil.copy(os.path.join(ROOT, "tests", "traces", "1.5", "demo1.trace"), self.trace)
        self.write_status(FIRST + " equal", SECOND + " equal")
        err = self.assert_exit(1, "--check").stderr
        self.assertIn(OWN, err)
        self.write_status(FIRST + " equal", SECOND + " equal", OWN + " equal")
        self.assert_exit(0, "--check")
        self.standin("equal")
        done = self.assert_exit(0, OWN)
        self.assertEqual(done.stdout, OWN + " equal\n")

    def test_keep_exported(self):
        # DN3D_KEEP_TRACES in the environment the test got does not reach status.py, which runs
        # port.py: no DIR is made.
        keep = os.path.join(os.path.dirname(self.tmp), "kept")
        self.env["DN3D_KEEP_TRACES"] = keep
        self.standin("equal")
        self.write_status(FIRST + " equal", SECOND + " equal")
        self.assert_exit(0, FIRST)
        self.assertFalse(os.path.exists(keep), "a stand-in's lines were kept")


if __name__ == "__main__":
    unittest.main()
