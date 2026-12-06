# SPDX-License-Identifier: GPL-2.0-or-later
"""selfframes.py in a copied tree with a stand-in for tools/trace/port.py: no game file."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = "1.5/demo1"
TICS = 9
WAIT_S = 60
FRAMES = ["3 036b425e a0976fa3", "6 5cc594b0 a0976fa3", "8 c21b15cd 1b76e15a"]

# Writes LINES to $DN3D_FRAME and its arguments and that path to ARGS, prints OUT, exits STATUS.
STANDIN = """
import os, sys
with open(ARGS, "w") as f:
    f.write(" ".join(sys.argv[1:]) + "\\n" + os.environ["DN3D_FRAME"] + "\\n")
with open(os.environ["DN3D_FRAME"], "a") as f:
    f.write("".join(line + "\\n" for line in LINES))
print(OUT)
sys.exit(STATUS)
"""


class SelfFrames(unittest.TestCase):
    def setUp(self):
        top = tempfile.TemporaryDirectory(prefix="test_selfframes-")
        self.addCleanup(top.cleanup)
        self.tree = os.path.join(top.name, "tree")
        shutil.copytree(HERE, os.path.join(self.tree, "tools", "frame"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        os.makedirs(os.path.join(self.tree, "tools", "trace"))
        os.makedirs(os.path.join(self.tree, "tests", "selfframes", "1.5"))
        with open(os.path.join(self.tree, "tests", "corpus.txt"), "w") as f:
            f.write("# NAME VERSION DEMO MAP TICS\n%s 1.5 DEMO1.DMO E3L11 %d\n" % (NAME, TICS))
        self.expected = os.path.join(self.tree, "tests", "selfframes", NAME + ".txt")
        self.args = os.path.join(top.name, "args")
        self.tmp = os.path.join(top.name, "tmp")
        os.mkdir(self.tmp)

    def standin(self, lines, status=0, out="identical: 9 tics"):
        head = "ARGS = %r\nLINES = %r\nOUT = %r\nSTATUS = %d\n" % (self.args, lines, out, status)
        with open(os.path.join(self.tree, "tools", "trace", "port.py"), "w") as f:
            f.write(head + STANDIN)

    def write_expected(self, lines):
        with open(self.expected, "w") as f:
            f.write("".join(line + "\n" for line in lines))

    def run_tool(self, *options, name=NAME):
        env = dict(os.environ, TMPDIR=self.tmp)
        tool = os.path.join(self.tree, "tools", "frame", "selfframes.py")
        return subprocess.run([sys.executable, tool, name, *options], env=env,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True,
                              timeout=WAIT_S)

    def test_identical(self):
        self.standin(FRAMES)
        self.write_expected(FRAMES)
        done = self.run_tool("--exe", "elsewhere/duke3d")
        self.assertEqual(done.stdout, NAME + ": identical: 3 frames\n")
        self.assertEqual(done.returncode, 0)
        with open(self.args) as f:
            self.assertEqual(f.readline(), NAME + " --exe elsewhere/duke3d\n")

    def test_indexes(self):
        self.standin(FRAMES[:1] + ["6 5cc594b1 a0976fa3"] + FRAMES[2:])
        self.write_expected(FRAMES)
        done = self.run_tool()
        self.assertEqual(done.stdout, NAME + ": first difference at frame 1, tic 6: indexes\n")
        self.assertEqual(done.returncode, 1)

    def test_palette(self):
        self.standin(FRAMES[:2] + ["8 c21b15cd 1b76e15b"])
        self.write_expected(FRAMES)
        done = self.run_tool()
        self.assertEqual(done.stdout, NAME + ": first difference at frame 2, tic 8: palette\n")
        self.assertEqual(done.returncode, 1)

    def test_lengths(self):
        self.standin(FRAMES[:2])
        self.write_expected(FRAMES)
        done = self.run_tool()
        self.assertEqual(done.stdout,
                         NAME + ": equal for 2 frames, then lengths differ: 3 vs 2\n")
        self.assertEqual(done.returncode, 1)

    def test_beyond_tics(self):
        self.standin(FRAMES + ["9 00000000 00000000", "12 11111111 11111111"])
        self.write_expected(FRAMES)
        done = self.run_tool()
        self.assertEqual(done.stdout, NAME + ": identical: 3 frames\n")
        self.assertEqual(done.returncode, 0)

    def test_port_fails(self):
        self.standin(FRAMES[:1], status=3, out="first divergence at tic 4: spr differ")
        self.write_expected(FRAMES)
        done = self.run_tool()
        self.assertEqual(done.stdout, "first divergence at tic 4: spr differ\n")
        self.assertEqual(done.returncode, 3)

    def test_no_file(self):
        self.standin(FRAMES)
        done = self.run_tool()
        self.assertEqual(done.stdout, "")
        self.assertRegex(done.stderr, r"\Aselfframes\.py: [^\n]*\n\Z")
        self.assertEqual(done.returncode, 2)
        self.write_expected(FRAMES)
        done = self.run_tool(name="1.5/demo9")
        self.assertRegex(done.stderr, r"\Aselfframes\.py: [^\n]*\n\Z")
        self.assertEqual(done.returncode, 2)
        self.assertFalse(os.path.exists(self.args), "port.py ran")

    def test_write(self):
        self.standin(FRAMES + ["9 00000000 00000000"])
        done = self.run_tool("--write")
        self.assertEqual(done.returncode, 0)
        with open(self.expected) as f:
            self.assertEqual(f.read().splitlines(), FRAMES)

    def test_cleans(self):
        for status in (0, 1):
            self.standin(FRAMES, status=status)
            self.write_expected(FRAMES)
            done = self.run_tool()
            self.assertEqual(done.returncode, status)
            with open(self.args) as f:
                frames = f.read().splitlines()[1]
            self.assertTrue(frames.startswith(self.tmp + os.sep), frames)
            self.assertEqual(os.listdir(self.tmp), [])


if __name__ == "__main__":
    unittest.main()
