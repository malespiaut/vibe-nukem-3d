#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Where the port stands on each replay of tests/corpus.txt: tests/corpus-status.txt.

Usage: status.py NAME [--exe PATH] | --write [--exe PATH] | --check | --improved BASE
       | --all-equal

The file has one line for each replay (a 1.5 line whose name has an @ or starts with own/), in
the corpus's order: `NAME equal`, or `NAME TIC` with the first tic that differs or that the port
did not reach.

NAME: plays the replay by calling main of port.py in this process, with --exe passed on, so the
port, the temporary directory, the signals and their limits are those of port.py. Prints the
line: from the first line port.py prints, `identical: N tics` gives `equal`, `first divergence
at tic T` gives T, `equal for N tics, then lengths differ` gives N. Exit 0 when the file has
that line; 1 when it has another line for NAME or none, said on stderr. When port.py prints no
result, nothing on stdout and port.py's exit status (2 for a usage error, 1 after a signal).
--write: plays every replay, one after the other, and writes the file once each gave a line;
before that the file is not touched. When a replay gives no line, the exit status is port.py's.
--check: plays nothing. Exit 0 when the file has exactly the replays of the corpus, in its order,
each with `equal` or a tic below its TICS in decimal; else 1 and the first wrong line on stderr.
--improved BASE: plays nothing. Exit 0 when --check holds, no line is worse than in
`git show BASE:tests/corpus-status.txt` and one is better: worse is `equal` that became a tic, a
tic that became a lower one, or a line of BASE gone; better is a tic that became a higher one or
`equal`. Exit 2 when git gives no such file. Git runs after baseline.py's drop_git_variables.
--all-equal: plays nothing. Exit 0 when --check holds and every line says `equal`.
Exit 2 with one line on stderr on a usage error.
"""
import argparse
import contextlib
import io
import os
import re
import signal
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "check"))
import port  # noqa: E402
from baseline import drop_git_variables  # noqa: E402

STATUS = "tests/corpus-status.txt"
RESULTS = ((re.compile(r"identical: \d+ tics"), lambda m: "equal"),
           (re.compile(r"first divergence at tic (\d+)"), lambda m: m.group(1)),
           (re.compile(r"equal for (\d+) tics, then lengths differ"), lambda m: m.group(1)))
TIC = re.compile(r"0|[1-9][0-9]*")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        print("status.py: " + message, file=sys.stderr)
        sys.exit(2)


def parse(argv):
    """The options: exactly one mode, --exe only with NAME or --write."""
    ap = Parser(add_help=False)
    ap.add_argument("name", nargs="?")
    ap.add_argument("--exe")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--improved", metavar="BASE")
    ap.add_argument("--all-equal", action="store_true")
    a = ap.parse_args(argv)
    modes = [a.name is not None, a.write, a.check, a.improved is not None, a.all_equal]
    if sum(modes) != 1:
        ap.error("give one of NAME, --write, --check, --improved BASE, --all-equal")
    if a.exe is not None and not (a.name is not None or a.write):
        ap.error("--exe goes with NAME or --write")
    return a


def replays():
    """[(NAME, TICS)] of the 1.5 lines of the corpus whose name has an @ or starts with own/."""
    out = []
    with open(os.path.join(ROOT, "tests", "corpus.txt")) as f:
        for line in f:
            fields = line.split()
            if fields and not fields[0].startswith("#") \
                    and ("@" in fields[0] or fields[0].startswith("own/")) and fields[1] == "1.5":
                out.append((fields[0], int(fields[4])))
    return out


def read_status(text=None):
    """The lines of the file, or of text."""
    if text is None:
        try:
            with open(os.path.join(ROOT, STATUS)) as f:
                text = f.read()
        except FileNotFoundError:
            text = ""
    return text.splitlines()


def play(name, exe):
    """(line, status): the line of the replay name, or None and port.py's exit status."""
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            status = port.main([name] + (["--exe", exe] if exe else []))
    except SystemExit as e:
        status = e.code
    first = out.getvalue().splitlines()[:1]
    if not first:
        return None, status
    for pattern, value in RESULTS:
        m = pattern.match(first[0])
        if m:
            return "%s %s" % (name, value(m)), status
    sys.exit("status.py: port.py printed " + first[0])


def one(name, exe):
    line, status = play(name, exe)
    if line is None:
        return status
    print(line)
    have = [x for x in read_status() if x.split(" ")[0] == name]
    if have == [line]:
        return 0
    print("status.py: %s has %s" % (STATUS, have[0] if have else "no line for " + name),
          file=sys.stderr)
    return 1


def write(exe):
    lines = []
    for name, _ in replays():
        mask = signal.pthread_sigmask(signal.SIG_BLOCK, []) \
            if hasattr(signal, "pthread_sigmask") else None
        line, status = play(name, exe)
        if mask is not None:
            # port.py blocks its signals once it has a result: unblock them for the next replay.
            signal.pthread_sigmask(signal.SIG_SETMASK, mask)
        if line is None:
            return status
        print(line, flush=True)
        lines.append(line)
    with open(os.path.join(ROOT, STATUS), "w") as f:
        f.write("".join(x + "\n" for x in lines))
    return 0


def wrong(lines):
    """The first line of lines that --check rejects, said in words, or None."""
    want = replays()
    for i in range(max(len(want), len(lines))):
        where = "%s:%d: " % (STATUS, i + 1)
        if i >= len(lines):
            return where + "no line for " + want[i][0]
        if i >= len(want):
            return where + "one line too many: " + lines[i]
        name, tics = want[i]
        fields = lines[i].split(" ")
        if len(fields) != 2 or fields[0] != name:
            return where + "%s, where the corpus has %s" % (lines[i], name)
        if fields[1] == "equal":
            continue
        if not TIC.fullmatch(fields[1]) or int(fields[1]) >= tics:
            return where + "%s: neither equal nor a tic below %d" % (lines[i], tics)
    return None


def rank(value):
    """equal above every tic."""
    return float("inf") if value == "equal" else int(value)


def improved(base):
    drop_git_variables()
    done = subprocess.run(["git", "-C", ROOT, "show", base + ":" + STATUS], capture_output=True,
                          text=True)
    if done.returncode != 0:
        print("status.py: git show: " + done.stderr.strip(), file=sys.stderr)
        return 2
    now = dict(x.split(" ") for x in read_status())
    better = False
    for line in read_status(done.stdout):
        name, value = line.split(" ")
        if name not in now or rank(now[name]) < rank(value):
            print("status.py: worse than %s: %s, now %s" % (base, line, now.get(name, "gone")),
                  file=sys.stderr)
            return 1
        better = better or rank(now[name]) > rank(value)
    if not better:
        print("status.py: no line better than in " + base, file=sys.stderr)
        return 1
    return 0


def main(argv):
    a = parse(argv)
    if a.name is not None:
        return one(a.name, a.exe)
    if a.write:
        return write(a.exe)
    lines = read_status()
    error = wrong(lines)
    if error:
        print("status.py: " + error, file=sys.stderr)
        return 1
    if a.improved is not None:
        return improved(a.improved)
    if a.all_equal:
        for line in lines:
            if not line.endswith(" equal"):
                print("status.py: not equal: " + line, file=sys.stderr)
                return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
