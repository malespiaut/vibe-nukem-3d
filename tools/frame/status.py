#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Where the port stands on each frame of tests/frames.txt: tests/frame-status.txt.

Usage: status.py NAME [--exe PATH] | --write [--exe PATH] | --check | --improved BASE
       | --all-equal

The file has one line for each line of tests/frames.txt, in its order: `NAME TIC STATUS`, STATUS
being equal, or indexes, palette or both: which checksum of the frame differs from the line of
tests/frames/NAME.txt.

NAME: plays the demo once with the frames of NAME held (port.play of tools/frame/port.py, --exe
passed on) and prints one line, `NAME: equal F of N frames`. Exit 0 when each frame has in the
file the status the play gave; else 1 and, on stderr, the first frame that has another or none:
`status.py: tests/frame-status.txt has X for NAME TIC, the port gives Y`. When tools/trace/port.py
does not exit 0 its output is printed and its status is the exit status; so does a tic of
NAME to which the port wrote no line, with a line on stderr.
--write: plays every NAME of tests/frames.txt one after the other and writes the file once all
were played; before that the file is not touched.
--check: plays nothing. Exit 0 when the file has exactly the lines of tests/frames.txt, in its
order, each with one of the four statuses; else 1 and the first wrong line on stderr.
--improved BASE: plays nothing. Exit 0 when --check holds, no frame is worse than in
`git show BASE:tests/frame-status.txt` and one is better: worse is equal that became another
status, or a line of BASE gone; better is a status that became equal. Exit 2 when git gives no
such file. Git runs after baseline.py's drop_git_variables.
--all-equal: plays nothing. Exit 0 when --check holds and every line says equal.
Exit 2 with one line on stderr on a usage error.
"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "check"))
import port  # noqa: E402
from baseline import drop_git_variables  # noqa: E402

STATUS = "tests/frame-status.txt"
STATUSES = ("equal", "indexes", "palette", "both")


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
    """(statuses, 0): {TIC: STATUS} of the frames of name. Where tools/trace/port.py does not exit
    0: (None, its exit status), after printing what it printed. Where the port wrote no line for a
    tic: (None, 1), after one line on stderr."""
    tics = port.listed()[name]
    ref = port.exe_lines(name, tics)
    status, out, err, got = port.play(name, tics, exe)
    if status != 0:
        sys.stdout.write(out)
        sys.stderr.write(err)
        return None, status
    for tic in tics:
        if tic not in got:
            print("status.py: no line from the port for %s %d" % (name, tic), file=sys.stderr)
            return None, 1
    return {t: port.difference(ref[t], got[t]) for t in tics}, 0


def one(name, exe):
    if name not in port.listed():
        port.usage_error("no frame of %s in %s" % (name, port.FRAMES))
    result, status = play(name, exe)
    if result is None:
        return status
    print("%s: equal %d of %d frames" % (name, list(result.values()).count("equal"), len(result)))
    have = {tuple(x.split(" ")[:2]): x.split(" ")[2] for x in read_status()
            if x.split(" ")[0] == name}
    for tic, now in result.items():
        if have.get((name, str(tic))) != now:
            print("status.py: %s has %s for %s %d, the port gives %s"
                  % (STATUS, have.get((name, str(tic)), "no line"), name, tic, now),
                  file=sys.stderr)
            return 1
    return 0


def write(exe):
    lines = []
    for name in port.listed():
        result, status = play(name, exe)
        if result is None:
            return status
        lines += ["%s %d %s" % (name, tic, now) for tic, now in result.items()]
        print("%s: equal %d of %d frames" % (name, list(result.values()).count("equal"),
                                             len(result)), flush=True)
    with open(os.path.join(ROOT, STATUS), "w") as f:
        f.write("".join(x + "\n" for x in lines))
    return 0


def wrong(lines):
    """The first line of lines that --check rejects, said in words, or None."""
    want = [(n, t) for n, tics in port.listed().items() for t in tics]
    for i in range(max(len(want), len(lines))):
        where = "%s:%d: " % (STATUS, i + 1)
        if i >= len(lines):
            return where + "no line for %s %d" % want[i]
        if i >= len(want):
            return where + "one line too many: " + lines[i]
        fields = lines[i].split(" ")
        if len(fields) != 3 or fields[:2] != [want[i][0], str(want[i][1])]:
            return where + "%s, where tests/frames.txt has %s %d" % ((lines[i],) + want[i])
        if fields[2] not in STATUSES:
            return where + "%s: the status is none of %s" % (lines[i], ", ".join(STATUSES))
    return None


def improved(base):
    drop_git_variables()
    done = subprocess.run(["git", "-C", ROOT, "show", base + ":" + STATUS], capture_output=True,
                          text=True)
    if done.returncode != 0:
        print("status.py: git show: " + done.stderr.strip(), file=sys.stderr)
        return 2
    now = {" ".join(x.split(" ")[:2]): x.split(" ")[2] for x in read_status()}
    better = False
    for line in read_status(done.stdout):
        key, value = " ".join(line.split(" ")[:2]), line.split(" ")[2]
        if key not in now or (value == "equal" and now[key] != "equal"):
            print("status.py: worse than %s: %s, now %s" % (base, line, now.get(key, "gone")),
                  file=sys.stderr)
            return 1
        better = better or (value != "equal" and now[key] == "equal")
    if not better:
        print("status.py: no frame better than in " + base, file=sys.stderr)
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
