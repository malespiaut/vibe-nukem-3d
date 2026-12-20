# SPDX-License-Identifier: GPL-2.0-or-later
"""frames.py: the list and its refusals, line_of, and the options dostrace.py refuses before it
starts an emulator. No emulator, no game file."""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import frames  # noqa: E402

DOSTRACE = os.path.join(HERE, "dostrace.py")
NAMES = {"1.5/demo1", "1.5/demo2"}
ZEROS = "7 7dc291ab f5a0f415"  # tests/unit/test_plat_frame.c


def read(text):
    """read_list of text written to a temporary file."""
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "frames.txt")
        with open(path, "w") as f:
            f.write(text)
        return frames.read_list(path, NAMES)


def dostrace(*args):
    """Exit status and stderr of dostrace.py with a demo of 300 tics and args."""
    cmd = [sys.executable, "-B", DOSTRACE, "--gamefiles", "/nonexistent", "--map", "E3L11.MAP",
           "--demo", "DEMO1.DMO", "--tics", "300", "--out", "/nonexistent/t", *args]
    done = subprocess.run(cmd, capture_output=True, text=True)
    return done.returncode, done.stderr


class ListTest(unittest.TestCase):
    def test_read_list(self):
        got = read("# comment\n\n1.5/demo1 20\n1.5/demo2\t7\n1.5/demo1  60\n")
        self.assertEqual(got, {"1.5/demo1": [20, 60], "1.5/demo2": [7]})

    def test_refused(self):
        cases = (
            ("1.5/demo1\n", 1, "1 fields, expected 2"),
            ("1.5/demo1 20 1\n", 1, "3 fields, expected 2"),
            ("1.5/demo1 20\n1.5/demo9 20\n", 2, "no line of tests/corpus.txt is named 1.5/demo9"),
            ("1.5/demo1 2O\n", 1, "TIC is not decimal digits: 2O"),
            ("1.5/demo1 -1\n", 1, "TIC is not decimal digits: -1"),
            ("1.5/demo1 20\n1.5/demo1 20\n", 2, "TIC 20 is not above 20, the one before it"),
            ("1.5/demo1 20\n1.5/demo1 19\n", 2, "TIC 19 is not above 20, the one before it"),
        )
        for text, lineno, reason in cases:
            with self.subTest(text=text):
                with self.assertRaises(frames.Refused) as cm:
                    read(text)
                self.assertEqual((cm.exception.lineno, cm.exception.reason), (lineno, reason))


class LineTest(unittest.TestCase):
    def test_zeros(self):
        self.assertEqual(frames.line_of(7, bytes(64000), bytes(768)), ZEROS)

    def test_checksums(self):
        dac = bytes(range(256)) * 3
        bgr = bytearray(768)
        bgr[0::3], bgr[1::3], bgr[2::3] = dac[2::3], dac[1::3], dac[0::3]
        line = frames.line_of(7, bytes(64000), dac)
        self.assertEqual(line, "7 7dc291ab %08x" % frames.zlib.crc32(bytes(bgr)))
        self.assertNotEqual(line.split()[2], "%08x" % frames.zlib.crc32(dac))

    def test_one_byte(self):
        indexes = bytearray(64000)
        indexes[63999] = 1
        dac = bytearray(768)
        dac[767] = 1
        a = frames.line_of(7, bytes(indexes), bytes(768)).split()
        b = frames.line_of(7, bytes(64000), bytes(dac)).split()
        self.assertEqual((a[1] != "7dc291ab", a[2]), (True, "f5a0f415"))
        self.assertEqual((b[1], b[2] != "f5a0f415"), ("7dc291ab", True))


class OptionTest(unittest.TestCase):
    def refused(self, want, *args):
        status, err = dostrace(*args)
        self.assertEqual(status, 2, err)
        self.assertIn(want, err)

    def test_frames_alone(self):
        self.refused("--frames and --frames-out go together", "--frames", "20")
        self.refused("--frames and --frames-out go together", "--frames-out", "/nonexistent/f")

    def test_version_13d(self):
        self.refused("--frames needs --version 1.5 or 1.4", "--version", "1.3d", "--frames", "20",
                     "--frames-out", "/nonexistent/f")

    def test_not_tics(self):
        for tics in ("", "20,", "20,x", "-1"):
            with self.subTest(tics=tics):
                self.refused("--frames: not a list of tics", "--frames=" + tics,
                             "--frames-out", "/nonexistent/f")

    def test_tic_too_late(self):
        self.refused("--frames: tic 300 is not below --tics", "--frames", "20,300",
                     "--frames-out", "/nonexistent/f")
        status, err = dostrace("--frames", "299", "--frames-out", "/nonexistent/f", "--timeout",
                               "0", "--boot", "/nonexistent/boot.img")
        self.assertNotIn("not below", err)
        self.assertNotEqual(status, 0)


if __name__ == "__main__":
    unittest.main()
