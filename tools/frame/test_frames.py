# SPDX-License-Identifier: GPL-2.0-or-later
"""port.py and status.py of tools/frame in a copied tree with a stand-in for tools/trace/port.py:
no game file, no build."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
NAME = "1.5/demo1"
OTHER = "1.5/demo2"
WAIT_S = 60
STATUS = os.path.join("tests", "frame-status.txt")
EXE_LINES = {NAME: ["20 aaaaaaaa 11111111", "60 bbbbbbbb 11111111"],
             OTHER: ["200 cccccccc 22222222"]}

# Writes LINES to $DN3D_FRAME, its arguments and DN3D_FRAME_TICS to ARGS, prints OUT, exits
# STATUS.
STANDIN = """
import os, sys
with open(ARGS, "w") as f:
    f.write(" ".join(sys.argv[1:]) + "\\n" + os.environ["DN3D_FRAME_TICS"] + "\\n")
with open(os.environ["DN3D_FRAME"], "a") as f:
    f.write("".join(line + "\\n" for line in LINES.get(sys.argv[1], [])))
print(OUT)
sys.exit(STATUS)
"""


class Frames(unittest.TestCase):
    def setUp(self):
        top = tempfile.TemporaryDirectory(prefix="test_frames-")
        self.addCleanup(top.cleanup)
        self.tree = os.path.join(top.name, "tree")
        shutil.copytree(HERE, os.path.join(self.tree, "tools", "frame"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        for tool in ("oracle", "check"):
            os.makedirs(os.path.join(self.tree, "tools", tool))
        shutil.copy(os.path.join(ROOT, "tools", "oracle", "frames.py"),
                    os.path.join(self.tree, "tools", "oracle"))
        shutil.copy(os.path.join(ROOT, "tools", "check", "baseline.py"),
                    os.path.join(self.tree, "tools", "check"))
        os.makedirs(os.path.join(self.tree, "tools", "trace"))
        os.makedirs(os.path.join(self.tree, "tests", "frames", "1.5"))
        with open(os.path.join(self.tree, "tests", "corpus.txt"), "w") as f:
            f.write("# NAME VERSION DEMO MAP TICS\n%s 1.5 DEMO1.DMO E3L11 100\n"
                    "%s 1.5 DEMO2.DMO E4L11 300\n" % (NAME, OTHER))
        with open(os.path.join(self.tree, "tests", "frames.txt"), "w") as f:
            f.write("# NAME TIC\n%s 20\n%s 60\n%s 200\n" % (NAME, NAME, OTHER))
        for name, lines in EXE_LINES.items():
            with open(os.path.join(self.tree, "tests", "frames", name + ".txt"), "w") as f:
                f.write("".join(line + "\n" for line in lines))
        self.args = os.path.join(top.name, "args")
        self.tmp = os.path.join(top.name, "tmp")
        os.mkdir(self.tmp)

    def standin(self, lines, status=0, out="identical: 100 tics"):
        head = "ARGS = %r\nLINES = %r\nOUT = %r\nSTATUS = %d\n" % (self.args, lines, out, status)
        with open(os.path.join(self.tree, "tools", "trace", "port.py"), "w") as f:
            f.write(head + STANDIN)

    def status_file(self, lines):
        with open(os.path.join(self.tree, STATUS), "w") as f:
            f.write("".join(line + "\n" for line in lines))

    def run_tool(self, tool, *args):
        env = dict(os.environ, TMPDIR=self.tmp)
        return subprocess.run([sys.executable, os.path.join(self.tree, "tools", "frame", tool),
                               *args], env=env, stdin=subprocess.DEVNULL, capture_output=True,
                              text=True, timeout=WAIT_S, cwd=self.tree)

    def test_judge(self):
        self.standin({NAME: ["20 aaaaaaaa 11111111", "60 bbbbbbbb 99999999"]})
        done = self.run_tool("port.py", NAME, "20", "--exe", "/x/duke3d")
        self.assertEqual((done.returncode, done.stdout), (0, NAME + " 20: equal\n"))
        with open(self.args) as f:
            self.assertEqual(f.read(), NAME + " --exe /x/duke3d\n20\n")
        done = self.run_tool("port.py", NAME, "60")
        self.assertEqual((done.returncode, done.stdout), (1, NAME + " 60: differs: palette\n"))
        self.assertEqual(os.listdir(self.tmp), [])

    def test_kinds(self):
        for line, what in (("20 aaaaaaaa 99999999", "palette"), ("20 99999999 11111111", "indexes"),
                           ("20 99999999 99999999", "both")):
            self.standin({NAME: [line]})
            done = self.run_tool("port.py", NAME, "20")
            self.assertEqual(done.stdout, "%s 20: differs: %s\n" % (NAME, what))

    def test_no_line_and_port_failure(self):
        self.standin({})
        done = self.run_tool("port.py", NAME, "20")
        self.assertEqual((done.returncode, done.stdout), (1, NAME + " 20: no line from the port\n"))
        self.standin({NAME: ["20 aaaaaaaa 11111111"]}, status=1, out="first divergence at tic 5")
        done = self.run_tool("port.py", NAME, "20")
        self.assertEqual((done.returncode, done.stdout), (1, "first divergence at tic 5\n"))

    def test_unlisted(self):
        self.standin({})
        for args in ((NAME, "21"), ("1.5/demo3", "20"), (NAME,)):
            done = self.run_tool("port.py", *args)
            self.assertEqual(done.returncode, 2)
            self.assertRegex(done.stderr, r"\Aport\.py: [^\n]*\n\Z")

    def test_no_exe_line(self):
        self.standin({})
        with open(os.path.join(self.tree, "tests", "frames", NAME + ".txt"), "w") as f:
            f.write(EXE_LINES[NAME][0] + "\n")
        for tool, args in (("port.py", (NAME, "60")), ("status.py", (NAME,))):
            done = self.run_tool(tool, *args)
            self.assertEqual(done.returncode, 2)
            self.assertIn("tests/frames/%s.txt has no line for tic 60" % NAME, done.stderr)
        self.assertFalse(os.path.exists(self.args))

    def test_missing_frame(self):
        self.standin({NAME: ["20 aaaaaaaa 11111111"]})
        done = self.run_tool("status.py", NAME)
        self.assertEqual(done.returncode, 1)
        self.assertIn("no line from the port for %s 60" % NAME, done.stderr)

    def test_name(self):
        self.standin({NAME: ["20 aaaaaaaa 11111111", "60 99999999 11111111"]})
        self.status_file([NAME + " 20 equal", NAME + " 60 indexes", OTHER + " 200 both"])
        done = self.run_tool("status.py", NAME)
        self.assertEqual((done.returncode, done.stdout), (0, NAME + ": equal 1 of 2 frames\n"))
        with open(self.args) as f:
            self.assertEqual(f.read(), NAME + "\n20,60\n")
        self.status_file([NAME + " 20 equal", NAME + " 60 equal", OTHER + " 200 both"])
        done = self.run_tool("status.py", NAME)
        self.assertEqual(done.returncode, 1)
        self.assertIn("has equal for %s 60, the port gives indexes" % NAME, done.stderr)
        self.status_file([NAME + " 20 indexes", NAME + " 60 indexes", OTHER + " 200 both"])
        done = self.run_tool("status.py", NAME)
        self.assertEqual(done.returncode, 1)
        self.assertIn("has indexes for %s 20, the port gives equal" % NAME, done.stderr)

    def test_check(self):
        good = [NAME + " 20 equal", NAME + " 60 indexes", OTHER + " 200 both"]
        self.status_file(good)
        self.assertEqual(self.run_tool("status.py", "--check").returncode, 0)
        for bad in (good[:2], good + [good[0]], [good[1], good[0], good[2]],
                    [good[0], NAME + " 60 same", good[2]], [good[0], NAME + " 60", good[2]]):
            self.status_file(bad)
            done = self.run_tool("status.py", "--check")
            self.assertEqual(done.returncode, 1, bad)
            self.assertRegex(done.stderr, r"\Astatus\.py: tests/frame-status\.txt:\d+: ")

    def test_improved(self):
        def git(*args):
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c",
                            "commit.gpgsign=false", *args], cwd=self.tree, check=True,
                           capture_output=True, env=git_free_env())

        def improved(base, now):
            self.status_file(base)
            git("add", STATUS)
            git("commit", "-q", "--allow-empty", "-m", "base")
            self.status_file(now)
            return self.run_tool("status.py", "--improved", "HEAD").returncode

        git("init", "-q")
        git("commit", "-q", "--allow-empty", "-m", "no file")
        base = [NAME + " 20 equal", NAME + " 60 indexes", OTHER + " 200 both"]
        self.status_file(base)
        self.assertEqual(self.run_tool("status.py", "--improved", "HEAD").returncode, 2)
        self.assertEqual(improved(base, [base[0], NAME + " 60 equal", base[2]]), 0)
        self.assertEqual(improved(base, base), 1)
        self.assertEqual(improved(base, [NAME + " 20 indexes", NAME + " 60 equal", base[2]]), 1)
        self.assertEqual(improved(base, [base[0], NAME + " 60 palette", base[2]]), 1)

    def test_all_equal_and_write(self):
        self.standin({NAME: ["20 aaaaaaaa 11111111", "60 bbbbbbbb 11111111"],
                      OTHER: ["200 cccccccc 22222222"]})
        self.assertEqual(self.run_tool("status.py", "--write").returncode, 0)
        with open(os.path.join(self.tree, STATUS)) as f:
            self.assertEqual(f.read().split("\n")[:3], [NAME + " 20 equal", NAME + " 60 equal",
                                                         OTHER + " 200 equal"])
        self.assertEqual(self.run_tool("status.py", "--all-equal").returncode, 0)
        self.status_file([NAME + " 20 equal", NAME + " 60 indexes", OTHER + " 200 equal"])
        self.assertEqual(self.run_tool("status.py", "--all-equal").returncode, 1)
        self.standin({}, status=3)
        self.status_file(["kept"])
        self.assertEqual(self.run_tool("status.py", "--write").returncode, 3)
        with open(os.path.join(self.tree, STATUS)) as f:
            self.assertEqual(f.read(), "kept\n")


def git_free_env():
    """os.environ without what `git rev-parse --local-env-vars` lists, as gitenv_test.sh does."""
    env = {"PATH": os.environ.get("PATH", os.defpath)}
    names = subprocess.run(["git", "rev-parse", "--local-env-vars"], env=env, check=True,
                           capture_output=True, text=True).stdout.split()
    return {k: v for k, v in os.environ.items() if k not in names}


if __name__ == "__main__":
    unittest.main()
