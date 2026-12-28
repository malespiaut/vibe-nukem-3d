# SPDX-License-Identifier: GPL-2.0-or-later
"""The committed reference traces of tests/corpus.txt: no two lines of one version that name
different demo files have traces equal on every tic of the shorter one. In a full trace sec and
wal are left out, as they are taken over the counts of the map the line names; a short trace is
compared line by line, and a full one against it in its short form. The files under tests/traces/
are the traces of the lines, no more and no fewer. No emulator, no game file."""
import itertools
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "trace"))
from tracelib import is_short, short_line

CORPUS = os.path.join(ROOT, "tests", "corpus.txt")
SEC_WAL = re.compile(r" (sec|wal)=[0-9a-f]{8}")


def corpus():
    with open(CORPUS, encoding="utf-8", newline="") as f:
        lines = f.read().split("\n")
    return [[x for x in line.replace("\t", " ").split(" ") if x]
            for line in lines if line != "" and not line.startswith("#")]


def trace(name):
    with open(os.path.join(ROOT, "tests", "traces", name + ".trace")) as f:
        return f.read().splitlines()


def forms(lines):
    if is_short(lines):
        return lines, None
    return [short_line(x) for x in lines], [SEC_WAL.sub("", x) for x in lines]


def equal_tics(a, b):
    ka, kb = (a[1], b[1]) if a[1] is not None and b[1] is not None else (a[0], b[0])
    n = 0
    for x, y in zip(ka, kb):
        if x != y:
            break
        n += 1
    return n


class CorpusTest(unittest.TestCase):
    def test_lines_play_own_demo(self):
        lines = corpus()
        traces = {fields[0]: forms(trace(fields[0])) for fields in lines}
        same = []
        for a, b in itertools.combinations(lines, 2):
            if a[1] != b[1] or a[2] == b[2]:
                continue
            n = equal_tics(traces[a[0]], traces[b[0]])
            if n == min(len(traces[a[0]][0]), len(traces[b[0]][0])):
                same.append("%s and %s: equal on all %d tics" % (a[0], b[0], n))
        self.assertEqual(same, [])

    def test_traces_have_lines(self):
        top = os.path.join(ROOT, "tests", "traces")
        files = {os.path.relpath(os.path.join(d, n), top) for d, _, names in os.walk(top)
                 for n in names}
        self.assertEqual(sorted(files), sorted(f[0] + ".trace" for f in corpus()))


if __name__ == "__main__":
    unittest.main()
