#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Frame checksums of the port playing a 1.5 line of tests/corpus.txt, against its own.

Usage: selfframes.py NAME [--exe PATH] [--write]

Runs tools/trace/port.py NAME, with --exe PATH if given, and DN3D_FRAME set to a file in a
temporary directory, which is removed on every way out. When port.py does not exit 0, prints
what it printed and exits with its status: nothing is compared. Keeps the complete lines of
that file, `TIC INDEXES PALETTE`, whose TIC is below the TICS of NAME, and compares them with
tests/selfframes/NAME.txt: `NAME: identical: N frames` and exit 0; `NAME: first difference at
frame F, tic T: WHAT`, WHAT naming the fields that differ (tic, indexes, palette, joined by
"and"), F counted from 0 and T the file's; or `NAME: equal for N frames, then lengths differ:
A vs B`, A the lines of the file, B the port's; exit 1. --write writes that file and compares
nothing. A name that is no line of the corpus, or no file to compare with: one line on stderr
and exit 2.
"""
import argparse
import os
import shutil
import signal
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FIELDS = ("tic", "indexes", "palette")
STOP_SIGNALS = tuple(getattr(signal, n) for n in ("SIGTERM", "SIGHUP") if hasattr(signal, n))


class Parser(argparse.ArgumentParser):
    def error(self, message):
        usage_error(message)


def usage_error(message):
    print("selfframes.py: " + message, file=sys.stderr)
    sys.exit(2)


def on_signal(signum, frame):
    """Leave through the finally clauses, which stop port.py and remove the directory."""
    sys.exit(1)


def corpus_tics(name):
    """TICS of the line NAME of the corpus; exit 2 when there is none."""
    with open(os.path.join(ROOT, "tests", "corpus.txt")) as f:
        for line in f:
            fields = line.split()
            if fields and not fields[0].startswith("#") and fields[0] == name:
                return int(fields[4])
    usage_error("no line of tests/corpus.txt: " + name)


def read_lines(path):
    """The lines of path that end with a newline; [] when it does not exist."""
    try:
        with open(path) as f:
            text = f.read()
    except FileNotFoundError:
        return []
    return text[:text.rfind("\n") + 1].splitlines()


def run_port(name, exe, tmp):
    """Status, stdout and stderr of port.py, and the lines it left in DN3D_FRAME."""
    frames = os.path.join(tmp, "frames.txt")
    command = [sys.executable, os.path.join(ROOT, "tools", "trace", "port.py"), name]
    if exe is not None:
        command += ["--exe", exe]
    env = dict(os.environ, DN3D_FRAME=frames)
    proc = subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)
    try:
        out, err = proc.communicate()
    finally:
        # port.py stops its port and removes its own directory on TERM.
        if proc.poll() is None:
            proc.terminate()
            proc.wait()
    return proc.returncode, out, err, read_lines(frames)


def compare(name, ref, port):
    """Print the result and return the exit status."""
    for i, (a, b) in enumerate(zip(ref, port)):
        if a == b:
            continue
        fa, fb = a.split(), b.split()
        what = [f for k, f in enumerate(FIELDS) if fa[k:k + 1] != fb[k:k + 1]]
        print("%s: first difference at frame %d, tic %s: %s"
              % (name, i, fa[0], " and ".join(what)))
        return 1
    if len(ref) != len(port):
        print("%s: equal for %d frames, then lengths differ: %d vs %d"
              % (name, min(len(ref), len(port)), len(ref), len(port)))
        return 1
    print("%s: identical: %d frames" % (name, len(ref)))
    return 0


def main(argv):
    for s in STOP_SIGNALS:
        signal.signal(s, on_signal)
    ap = Parser(add_help=False)
    ap.add_argument("name")
    ap.add_argument("--exe")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    tics = corpus_tics(a.name)
    expected = os.path.join(ROOT, "tests", "selfframes", a.name + ".txt")
    if not a.write and not os.path.isfile(expected):
        usage_error("no file to compare with: tests/selfframes/%s.txt" % a.name)

    tmp = tempfile.mkdtemp(prefix="selfframes-")
    try:
        status, out, err, lines = run_port(a.name, a.exe, tmp)
    finally:
        shutil.rmtree(tmp)
    if status != 0:
        sys.stdout.write(out)
        sys.stderr.write(err)
        return status

    # Lines from TICS on are written while port.py stops the port: they differ between runs.
    port = [line for line in lines if int(line.split()[0]) < tics]
    if a.write:
        os.makedirs(os.path.dirname(expected), exist_ok=True)
        with open(expected, "w") as f:
            f.write("".join(line + "\n" for line in port))
        print("%s: wrote %d frames" % (a.name, len(port)))
        return 0
    return compare(a.name, read_lines(expected), port)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
