#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""The port's frames of a demo of tests/frames.txt, held against the lines of the DOS EXE.

Usage: port.py NAME TIC [--exe PATH]

NAME TIC is a line of tests/frames.txt. Plays NAME once with tools/trace/port.py (--exe PATH
passed on), with DN3D_FRAME set to a file in a temporary directory, removed on every way out, and
DN3D_FRAME_TICS set to TIC. The port holds the clock at the entry of that tic of its trace and
writes `TIC INDEXES PALETTE` for the second redraw (Platform/src/plat_frame.h). Compares that line
with the line of TIC in tests/frames/NAME.txt: `NAME TIC: equal`, exit 0; or `NAME TIC: differs:
WHAT`, WHAT being indexes, palette or both, exit 1. When tools/trace/port.py does not exit 0 its
output is printed and its status is the exit status: a run whose trace differs from the
committed one proves nothing about its frames. A run that wrote no line for TIC: `NAME TIC: no
line from the port`, exit 1. A NAME TIC that tests/frames.txt does not list, or that
tests/frames/NAME.txt has no line for: one line on stderr and exit 2.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "oracle"))
from frames import Refused, read_list  # noqa: E402

FRAMES = "tests/frames.txt"
FIELDS = ("indexes", "palette")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        usage_error(message)


def usage_error(message):
    print("port.py: " + message, file=sys.stderr)
    sys.exit(2)


def listed():
    """{NAME: [TIC, ...]} of tests/frames.txt; exit 2 when it is refused."""
    with open(os.path.join(ROOT, "tests", "corpus.txt")) as f:
        names = {line.split()[0] for line in f if line.split() and line[0] != "#"}
    try:
        return read_list(os.path.join(ROOT, FRAMES), names)
    except Refused as e:
        usage_error("%s:%s" % (FRAMES, e))


def exe_lines(name, tics):
    """{TIC: (INDEXES, PALETTE)} of tests/frames/NAME.txt for each of tics; exit 2 when one has
    no line there."""
    path = os.path.join("tests", "frames", name + ".txt")
    with open(os.path.join(ROOT, path)) as f:
        lines = {int(w[0]): tuple(w[1:]) for w in (line.split() for line in f)}
    for tic in tics:
        if tic not in lines:
            usage_error("%s has no line for tic %d" % (path, tic))
    return lines


def play(name, tics, exe):
    """(status, stdout, stderr, {TIC: (INDEXES, PALETTE)}) of tools/trace/port.py playing name
    with a frame held at each of tics. Only complete lines of the port's file count."""
    tmp = tempfile.mkdtemp(prefix="frames-")
    try:
        out = os.path.join(tmp, "frames.txt")
        command = [sys.executable, os.path.join(ROOT, "tools", "trace", "port.py"), name]
        if exe is not None:
            command += ["--exe", exe]
        env = dict(os.environ, DN3D_FRAME=out, DN3D_FRAME_TICS=",".join(map(str, tics)))
        proc = subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            stdout, stderr = proc.communicate()
        finally:
            # tools/trace/port.py stops its port and removes its own directory on TERM.
            if proc.poll() is None:
                proc.terminate()
                proc.wait()
        try:
            with open(out) as f:
                text = f.read()
        except FileNotFoundError:
            text = ""
        lines = text[:text.rfind("\n") + 1].splitlines()
        return proc.returncode, stdout, stderr, {int(w[0]): tuple(w[1:]) for w in
                                                 (line.split() for line in lines)}
    finally:
        shutil.rmtree(tmp)


def difference(exe_line, port_line):
    """equal, indexes, palette or both: which of the two checksums differ."""
    if port_line == exe_line:
        return "equal"
    wrong = [f for f, a, b in zip(FIELDS, exe_line, port_line) if a != b]
    return " and ".join(wrong).replace("indexes and palette", "both")


def main(argv):
    ap = Parser(add_help=False)
    ap.add_argument("name")
    ap.add_argument("tic", type=int)
    ap.add_argument("--exe")
    a = ap.parse_args(argv)
    if a.tic not in listed().get(a.name, []):
        usage_error("%s %d is not a line of %s" % (a.name, a.tic, FRAMES))
    ref = exe_lines(a.name, [a.tic])
    status, out, err, got = play(a.name, [a.tic], a.exe)
    if status != 0:
        sys.stdout.write(out)
        sys.stderr.write(err)
        return status
    if a.tic not in got:
        print("%s %d: no line from the port" % (a.name, a.tic))
        return 1
    what = difference(ref[a.tic], got[a.tic])
    if what == "equal":
        print("%s %d: equal" % (a.name, a.tic))
        return 0
    print("%s %d: differs: %s" % (a.name, a.tic, what))
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
