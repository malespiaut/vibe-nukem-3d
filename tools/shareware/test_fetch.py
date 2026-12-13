# SPDX-License-Identifier: GPL-2.0-or-later
"""fetch.py without the network: archives the test makes, read through file: addresses with
the test's own pins. The real address and pins are compared with literals and not downloaded."""
import hashlib
import io
import os
import pathlib
import signal
import socket
import subprocess
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fetch  # noqa: E402

TOOL = os.path.join(HERE, "fetch.py")
GRP = bytes(range(10))
EXE = b"MZ-exe"
GRP_SHA = "1f825aa2f0020ef7cf91dfa30da4668d791c5d4824fc8e41354b89ec05795ab3"
EXE_SHA = "dc09dd06b7c81f29c9e0a791de966967eedceaab19e59e9b21190ab3fe5c8a6c"
USAGE = "fetch.py: usage: fetch.py DIR | --check DIR\n"


def make_zip(members):
    """A zip of (name, bytes) with deflate, as the real one, and a fixed time."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as out:
        for name, data in members:
            out.writestr(zipfile.ZipInfo(name, (1996, 4, 24, 13, 30, 0)), data,
                         zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def make_archive(inner_members=(("DEMO1.DMO", b"d"), ("DUKE3D.GRP", GRP), ("DUKE3D.EXE", EXE)),
                 outer_name="DN3DSW13.SHR"):
    inner = make_zip(inner_members)
    return make_zip([("LICENSE.TXT", b"text"), ("INSTALL.EXE", b"inst"), (outer_name, inner)])


def pins_of(archive, files=(("DUKE3D.GRP", GRP_SHA), ("DUKE3D.EXE", EXE_SHA))):
    return fetch.Pins(len(archive), hashlib.sha256(archive).hexdigest(), files)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dest = os.path.join(self.tmp.name, "sw")

    def serve(self, data):
        """The file: address of a file holding data."""
        path = os.path.join(self.tmp.name, "served.zip")
        with open(path, "wb") as out:
            out.write(data)
        return pathlib.Path(path).as_uri()

    def run_fetch(self, url, pins, check=False):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch("sys.stdout", out), mock.patch("sys.stderr", err):
            status = fetch.check(self.dest, pins) if check else fetch.fetch(self.dest, url, pins)
        return status, out.getvalue(), err.getvalue()

    def put(self, name, data):
        os.makedirs(self.dest, exist_ok=True)
        with open(os.path.join(self.dest, name), "wb") as out:
            out.write(data)

    def listing(self):
        return sorted(os.listdir(self.dest)) if os.path.isdir(self.dest) else None


class Fetch(Base):
    def setUp(self):
        super().setUp()
        self.archive = make_archive()
        self.pins = pins_of(self.archive)
        self.url = self.serve(self.archive)

    def test_new_dir(self):
        status, out, err = self.run_fetch(self.url, self.pins)
        self.assertEqual((status, out, err), (0, "fetch.py: %s written\n" % self.dest, ""))
        self.assertEqual(self.listing(), ["DUKE3D.EXE", "DUKE3D.GRP"])
        with open(os.path.join(self.dest, "DUKE3D.GRP"), "rb") as grp:
            self.assertEqual(grp.read(), GRP)
        with open(os.path.join(self.dest, "DUKE3D.EXE"), "rb") as exe:
            self.assertEqual(exe.read(), EXE)

    def test_up_to_date(self):
        self.put("DUKE3D.GRP", GRP)
        self.put("DUKE3D.EXE", EXE)
        status, out, err = self.run_fetch("file:///no/such/archive", self.pins)
        self.assertEqual((status, out, err), (0, "fetch.py: %s ok\n" % self.dest, ""))

    def test_wrong_file_replaced(self):
        self.put("DUKE3D.GRP", b"bad")
        self.put("DUKE3D.EXE", EXE)
        self.put("NOTES", b"mine")
        status, out, _ = self.run_fetch(self.url, self.pins)
        self.assertEqual((status, out), (0, "fetch.py: %s written\n" % self.dest))
        self.assertEqual(self.listing(), ["DUKE3D.EXE", "DUKE3D.GRP", "NOTES"])
        with open(os.path.join(self.dest, "DUKE3D.GRP"), "rb") as grp:
            self.assertEqual(grp.read(), GRP)

    def refused(self, url, pins, line):
        """Status 1 and exactly this line; a wrong file already there is as it was."""
        self.put("DUKE3D.GRP", b"bad")
        status, out, err = self.run_fetch(url, pins)
        self.assertEqual((status, out, err), (1, "", "fetch.py: %s\n" % line))
        self.assertEqual(self.listing(), ["DUKE3D.GRP"])
        with open(os.path.join(self.dest, "DUKE3D.GRP"), "rb") as grp:
            self.assertEqual(grp.read(), b"bad")

    def test_other_bytes(self):
        other = bytearray(self.archive)
        other[100] ^= 1
        got = hashlib.sha256(other).hexdigest()
        self.refused(self.serve(bytes(other)), self.pins,
                     "archive sha256 is %s, not %s" % (got, self.pins.archive_sha256))

    def test_size(self):
        for data in (self.archive + b"x", self.archive[:-1]):
            self.refused(self.serve(data), self.pins, "archive is not %d bytes" % len(self.archive))

    def test_not_a_zip(self):
        data = b"0123456789"
        self.refused(self.serve(data), pins_of(data), "archive: File is not a zip file")

    def test_outer_member_missing(self):
        data = make_archive(outer_name="DN3DSW13.ZIP")
        self.refused(self.serve(data), pins_of(data), "archive: no DN3DSW13.SHR")

    def test_inner_member_missing(self):
        for inner, name in (((("DUKE3D.GRP", GRP),), "DUKE3D.EXE"),
                            ((("duke3d.grp", GRP), ("DUKE3D.EXE", EXE)), "DUKE3D.GRP")):
            data = make_archive(inner)
            self.refused(self.serve(data), pins_of(data), "archive: no " + name)

    def test_file_sha256(self):
        for files, name, got, want in (
                ((("DUKE3D.GRP", EXE_SHA), ("DUKE3D.EXE", EXE_SHA)), "DUKE3D.GRP", GRP_SHA,
                 EXE_SHA),
                ((("DUKE3D.GRP", GRP_SHA), ("DUKE3D.EXE", GRP_SHA)), "DUKE3D.EXE", EXE_SHA,
                 GRP_SHA)):
            self.refused(self.url, pins_of(self.archive, files),
                         "%s sha256 is %s, not %s" % (name, got, want))

    def test_no_answer(self):
        socket.setdefaulttimeout(10)  # bounds this test's wait if the code passes no timeout
        self.addCleanup(socket.setdefaulttimeout, None)
        with socket.socket() as quiet:  # accepts the connection in the kernel, never answers
            quiet.bind(("127.0.0.1", 0))
            quiet.listen(1)
            url = "http://127.0.0.1:%d/a.zip" % quiet.getsockname()[1]
            with mock.patch.object(fetch, "TIMEOUT_S", 0.3):
                status, out, err = self.run_fetch(url, self.pins)
        self.assertEqual((status, out), (1, ""))
        self.assertTrue(err.startswith("fetch.py: cannot read %s: " % url), err)
        self.assertEqual(err.count("\n"), 1)
        self.assertIsNone(self.listing())


class Check(Base):
    pins = fetch.Pins(0, "", (("DUKE3D.GRP", GRP_SHA), ("DUKE3D.EXE", EXE_SHA)))

    def test_ok(self):
        self.put("DUKE3D.GRP", GRP)
        self.put("DUKE3D.EXE", EXE)
        self.assertEqual(self.run_fetch("", self.pins, True),
                         (0, "fetch.py: %s ok\n" % self.dest, ""))

    def test_missing(self):
        self.put("DUKE3D.GRP", GRP)
        self.assertEqual(self.run_fetch("", self.pins, True),
                         (1, "", "fetch.py: %s: DUKE3D.EXE is missing\n" % self.dest))

    def test_wrong(self):
        self.put("DUKE3D.GRP", b"bad")
        self.put("DUKE3D.EXE", EXE)
        got = hashlib.sha256(b"bad").hexdigest()
        self.assertEqual(self.run_fetch("", self.pins, True),
                         (1, "", "fetch.py: %s: DUKE3D.GRP sha256 is %s, not %s\n"
                          % (self.dest, got, GRP_SHA)))

    def test_no_dir(self):
        self.assertEqual(self.run_fetch("", self.pins, True),
                         (1, "", "fetch.py: %s: DUKE3D.GRP is missing\nfetch.py: %s: DUKE3D.EXE is "
                          "missing\n" % (self.dest, self.dest)))


class Command(Base):
    def run_tool(self, *args):
        done = subprocess.run([sys.executable, "-B", TOOL, *args], capture_output=True, text=True)
        return done.returncode, done.stdout, done.stderr

    def test_usage(self):
        for args in ((), ("a", "b"), ("--check",), ("--check", "a", "b"), ("--bogus", "a"),
                     ("-x",), ("",), ("--check", ""), ("--check", "-x")):
            self.assertEqual(self.run_tool(*args), (2, "", USAGE), args)

    def test_dest_is_a_file(self):
        with open(self.dest, "wb") as out:
            out.write(b"x")
        for args in ((self.dest,), ("--check", self.dest)):
            status, out, err = self.run_tool(*args)
            self.assertEqual((status, out), (1, ""), args)
            self.assertTrue(err.startswith("fetch.py: ") and err.count("\n") == 1, err)

    def test_check_real_pins(self):
        lines = "fetch.py: %s: DUKE3D.GRP is missing\nfetch.py: %s: DUKE3D.EXE is missing\n"
        self.assertEqual(self.run_tool("--check", self.dest),
                         (1, "", lines % (self.dest, self.dest)))

    def test_real_address_and_pins(self):
        self.assertEqual(fetch.URL, "https://archive.org/download/3dduke13SW/Files/"
                         "v1.3d%20%281998%20Repack%29/3dduke13SW.zip")
        grp = "f943d0c2e2a0803a644a2107c81ea897dec87596d9dd1a6a432131ad6f5818d6"
        exe = "6e6f5159f21e795302221622df8be89325ede968c099126d5421dbec589ab3be"
        self.assertEqual(fetch.PINS, fetch.Pins(
            5924374, "c67efd179022bc6d9bde54f404c707cbcbdc15423c20be72e277bc2bdddf3d0e",
            (("DUKE3D.GRP", grp), ("DUKE3D.EXE", exe))))

    def test_main_real_address_pins(self):
        asked = []

        def answer(url, timeout):
            asked.append((url, timeout))
            return io.BytesIO(make_archive())

        out, err = io.StringIO(), io.StringIO()
        handlers = mock.Mock()  # the test's process keeps its own handlers
        with mock.patch("urllib.request.urlopen", answer), mock.patch("sys.stdout", out), \
                mock.patch("sys.stderr", err), \
                mock.patch.object(fetch, "install_signal_handlers", handlers):
            status = fetch.main(["fetch.py", self.dest])
        self.assertEqual((status, out.getvalue(), err.getvalue()),
                         (1, "", "fetch.py: archive is not 5924374 bytes\n"))
        self.assertEqual(asked, [(fetch.URL, 60)])
        handlers.assert_called_once_with()
        self.assertIsNone(self.listing())


@unittest.skipIf(sys.platform == "win32", "signals are sent with os.kill: POSIX only")
class Signals(Base):
    CHILD = """
import os, pathlib, sys
sys.path.insert(0, %r)
import fetch
src, dest, signo = sys.argv[1:4]
fetch.install_signal_handlers()
real = os.replace
def kill_first(*a):
    parts = [os.path.join(dest, n + ".part") for n in ("DUKE3D.GRP", "DUKE3D.EXE")]
    if all(os.path.isfile(p) for p in parts):
        os.kill(os.getpid(), int(signo))
    return real(*a)
fetch.os.replace = kill_first
archive = open(src, "rb").read()
pins = fetch.Pins(len(archive), fetch.sha256(archive),
                  (("DUKE3D.GRP", %r), ("DUKE3D.EXE", %r)))
sys.exit(fetch.fetch(dest, pathlib.Path(src).as_uri(), pins))
"""

    def test_signal_leaves_nothing(self):
        src = os.path.join(self.tmp.name, "a.zip")
        with open(src, "wb") as out:
            out.write(make_archive())
        code = self.CHILD % (HERE, GRP_SHA, EXE_SHA)
        for signo in (signal.SIGHUP, signal.SIGINT, signal.SIGTERM):
            done = subprocess.run([sys.executable, "-B", "-c", code, src, self.dest,
                                   str(int(signo))], capture_output=True, text=True)
            self.assertEqual((done.returncode, done.stdout, done.stderr), (1, "", ""), signo)
            self.assertIsNone(self.listing(), signo)

    def test_signal_keeps_other_files(self):
        src = os.path.join(self.tmp.name, "a.zip")
        with open(src, "wb") as out:
            out.write(make_archive())
        self.put("NOTES", b"mine")
        code = self.CHILD % (HERE, GRP_SHA, EXE_SHA)
        done = subprocess.run([sys.executable, "-B", "-c", code, src, self.dest,
                               str(int(signal.SIGTERM))], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (1, "", ""))
        self.assertEqual(self.listing(), ["NOTES"])

    def test_signal_keeps_empty_dir(self):
        src = os.path.join(self.tmp.name, "a.zip")
        with open(src, "wb") as out:
            out.write(make_archive())
        os.mkdir(self.dest)
        code = self.CHILD % (HERE, GRP_SHA, EXE_SHA)
        done = subprocess.run([sys.executable, "-B", "-c", code, src, self.dest,
                               str(int(signal.SIGTERM))], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (1, "", ""))
        self.assertEqual(self.listing(), [])


@unittest.skipIf(sys.platform == "win32", "a symbolic link needs a privilege there")
class Links(Base):
    def setUp(self):
        super().setUp()
        archive = make_archive()
        self.pins = pins_of(archive)
        self.url = self.serve(archive)
        self.outside = os.path.join(self.tmp.name, "outside")
        os.mkdir(self.dest)

    def put_outside(self):
        with open(self.outside, "wb") as out:
            out.write(b"x" * 18)

    def written(self):
        """Exit 0, the written line, and DIR holds the two files of the test, neither a link."""
        status, out, err = self.run_fetch(self.url, self.pins)
        self.assertEqual((status, out, err), (0, "fetch.py: %s written\n" % self.dest, ""))
        self.assertEqual(self.listing(), ["DUKE3D.EXE", "DUKE3D.GRP"])
        for name, data in (("DUKE3D.GRP", GRP), ("DUKE3D.EXE", EXE)):
            path = os.path.join(self.dest, name)
            self.assertFalse(os.path.islink(path), name)
            with open(path, "rb") as got:
                self.assertEqual(got.read(), data, name)

    def assert_outside_kept(self):
        with open(self.outside, "rb") as got:
            self.assertEqual(got.read(), b"x" * 18)

    def test_part_is_a_link(self):
        self.put_outside()
        os.symlink(self.outside, os.path.join(self.dest, "DUKE3D.GRP.part"))
        self.written()
        self.assert_outside_kept()

    def test_part_is_a_dangling_link(self):
        os.symlink(self.outside, os.path.join(self.dest, "DUKE3D.EXE.part"))
        self.written()
        self.assertFalse(os.path.lexists(self.outside))

    def test_part_is_a_hard_link(self):
        self.put_outside()
        os.link(self.outside, os.path.join(self.dest, "DUKE3D.GRP.part"))
        self.written()
        self.assert_outside_kept()

    def test_final_is_a_link(self):
        self.put_outside()
        os.symlink(self.outside, os.path.join(self.dest, "DUKE3D.GRP"))
        self.written()
        self.assert_outside_kept()


if __name__ == "__main__":
    unittest.main()
