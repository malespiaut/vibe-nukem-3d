#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Does the corpus execute every line that BASE..HEAD changed in a simulation file, or the
lines named on the command line?

Usage: covered.py BASE HEAD | --reached FILE:LINE[=TEXT]... | --self-test

The simulation files are those of tools/check/simfiles.txt. HEAD must name the commit that is
checked out, and no file of simfiles.txt may differ from it, else exit 2 with one line. Git runs
as tools/check/baseline.py runs it, after drop_git_variables.

Configures build-cov with -DDN3D_COVERAGE=ON, builds its duke3d and deletes every .gcda file
under it. Plays the three shipped 1.5 demos and each replay that tests/corpus-status.txt calls
equal, with `tools/trace/port.py NAME --exe build-cov/duke3d`, eight at a time; a play whose
line is not `identical` is exit 2 with its name. Runs gcov in a temporary directory under
LC_ALL=C and reads the count of each line; a file of simfiles.txt without coverage data is
exit 2 with one line.

Prints `FILE: RAN of TOTAL lines` for each file of simfiles.txt. The changed lines are the lines
of HEAD in `git diff -U0 BASE HEAD` of those files; one that gcov does not call executable is
ignored. Exit 0 when each of the others ran at least once, else each is printed as FILE:LINE
and the exit status is 1.

--reached FILE:LINE[=TEXT]...: FILE is a file of simfiles.txt, LINE a decimal number from 1 with
no leading zero. With =TEXT, the line of the work tree, white space at both ends left out, must
be TEXT. Builds build-cov as above and plays what BASE HEAD plays and, in addition, each line of
tests/corpus-status.txt whose name starts with own/, whatever it says; a play of an own/ line
need not be identical. Prints, for each argument in the order given, `FILE:LINE: N`, N the sum
of gcov's counts over the plays, or `FILE:LINE: not executed`. Exit 0 when each ran, 1 when one
did not, the other lines printed too. Exit 2 with one line on stderr for: no argument; an
argument not of that form or whose FILE is outside simfiles.txt; a text that is not the line's,
or with =TEXT a LINE past the end of FILE; DN3D_GAMEFILES unset or empty; a failed build; a play
other than of an own/ line that is not identical; a line gcov does not call executable; a file
without coverage data. Runs no git. An own/ line may be made to diverge from DOS, so a count
above 0 of its play before a fix is no proof of the fix.

--self-test: canned gcov data, a canned diff, canned arguments and canned results of plays; no
build, no game file.

Signals: covered.py sets no handler and stops nothing. A signal ends it as Python does by
default; each port.py it started ends with its demo, at most 20 seconds later, and removes its
directory, since the port ends by itself. Nothing is promised of the exit status.
"""
import concurrent.futures
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from baseline import drop_git_variables  # noqa: E402

BUILD = "build-cov"
JOBS = 8
SHIPPED = ("1.5/demo1", "1.5/demo2", "1.5/demo3")
HUNK = re.compile(r"@@ -\S+ \+(\d+)(?:,(\d+))? @@")
REACHED = re.compile(r"([^:=]+):([1-9][0-9]*)(?:=(.*))?", re.S)
USAGE = "usage: covered.py BASE HEAD | --reached FILE:LINE[=TEXT]... | --self-test"


def fail(message):
    print("covered.py: " + message, file=sys.stderr)
    sys.exit(2)


def git(*args):
    """Run git in the tree and return its stripped output; a failure is exit 2."""
    done = subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True)
    if done.returncode != 0:
        lines = done.stderr.strip().splitlines() or ["failed"]
        fail("git %s: %s" % (" ".join(args), lines[0]))
    return done.stdout.strip()


def sim_files():
    with open(os.path.join(HERE, "simfiles.txt")) as f:
        return [s.strip() for s in f if s.strip()]


def check_head(head, files):
    """Exit 2 unless head is the commit checked out and no file of files differs from it."""
    done = subprocess.run(["git", "-C", ROOT, "rev-parse", "--verify", "-q", head + "^{commit}"],
                          capture_output=True, text=True)
    if done.returncode != 0 or done.stdout.strip() != git("rev-parse", "HEAD"):
        fail("%s is not the commit checked out" % head)
    if git("status", "--porcelain", "--", *files):
        fail("a file of simfiles.txt differs from %s" % head)


def build():
    """Configure and build build-cov, then delete its .gcda files."""
    for cmd in (["cmake", "-B", BUILD, "-S", ".", "-DDN3D_COVERAGE=ON"],
                ["cmake", "--build", BUILD, "-j%d" % JOBS, "--target", "duke3d"]):
        sys.stdout.flush()
        if subprocess.run(cmd, cwd=ROOT).returncode != 0:
            fail("%s failed" % " ".join(cmd))
    for top, _, names in os.walk(os.path.join(ROOT, BUILD)):
        for n in names:
            if n.endswith(".gcda"):
                os.remove(os.path.join(top, n))


def plays(own):
    """The shipped 1.5 demos and the replays tests/corpus-status.txt calls equal; with own, also
    its lines whose name starts with own/."""
    names = list(SHIPPED)
    with open(os.path.join(ROOT, "tests", "corpus-status.txt")) as f:
        for s in f:
            w = s.split()
            if w[1:] == ["equal"] or (own and w and w[0].startswith("own/")):
                names.append(w[0])
    return names


def play(name):
    """The first line port.py prints for name, or its first line on stderr."""
    exe = os.path.join(ROOT, BUILD, "duke3d")
    done = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "trace", "port.py"), name,
                           "--exe", exe], cwd=ROOT, capture_output=True, text=True)
    lines = done.stdout.splitlines() or done.stderr.splitlines() or ["exit %d" % done.returncode]
    return lines[0]


def judge(results, own):
    """None, or the message of exit 2 for results, [(name, first line of its play)]: a play
    that is not identical, but for one of an own/ line when own is true."""
    bad = []
    for name, line in results:
        if line.startswith("identical"):
            continue
        if own and name.startswith("own/"):
            continue
        bad.append(name)
    if not bad:
        return None
    return "not identical on the coverage build: " + " ".join(sorted(bad))


def play_all(own):
    """Play every line of plays(own), JOBS at a time; exit 2 with judge(): the BASE HEAD form,
    own false, lets no play pass that is not identical; --reached, own true, lets those of
    own/ lines pass."""
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=JOBS) as pool:
        jobs = {pool.submit(play, n): n for n in plays(own)}
        for job in concurrent.futures.as_completed(jobs):
            line = job.result()
            print("%s: %s" % (jobs[job], line), flush=True)
            results.append((jobs[job], line))
    message = judge(results, own)
    if message is not None:
        fail(message)


def parse_gcov(text, root):
    """{file relative to root: {line: count}} of gcov's JSON documents in text; a line gcov
    gives more than once, as for a header in several objects, has the sum of its counts."""
    counts = {}
    dec = json.JSONDecoder()
    i = 0
    while True:
        while i < len(text) and text[i].isspace():
            i += 1
        if i == len(text):
            return counts
        doc, i = dec.raw_decode(text, i)
        for f in doc["files"]:
            path = os.path.join(doc["current_working_directory"], f["file"])
            rel = os.path.relpath(os.path.realpath(path), os.path.realpath(root))
            lines = counts.setdefault(rel.replace(os.sep, "/"), {})
            for ln in f["lines"]:
                lines[ln["line_number"]] = lines.get(ln["line_number"], 0) + ln["count"]


def gcov():
    """parse_gcov() of every .gcda file under build-cov."""
    gcdas = []
    for top, _, names in os.walk(os.path.join(ROOT, BUILD)):
        gcdas += [os.path.join(top, n) for n in names if n.endswith(".gcda")]
    if not gcdas:
        return {}
    with tempfile.TemporaryDirectory(prefix="covered-") as tmp:
        done = subprocess.run(["gcov", "--json-format", "--stdout", *sorted(gcdas)], cwd=tmp,
                              env=dict(os.environ, LC_ALL="C"), capture_output=True, text=True)
    if done.returncode != 0:
        fail("gcov failed: " + (done.stderr.strip().splitlines() or [""])[0])
    return parse_gcov(done.stdout, ROOT)


def parse_diff(text):
    """{file: [line of HEAD]} of the changed lines in a `git diff -U0` text."""
    changed = {}
    cur = None
    header = False
    for line in text.splitlines():
        if line.startswith("diff --git "):
            header, cur = True, None
        elif header and line.startswith("+++ "):
            path = line[4:]
            cur = path[2:] if path.startswith("b/") else None
        elif line.startswith("@@"):
            header = False
            m = HUNK.match(line)
            if cur is None or m is None:
                continue
            start = int(m.group(1))
            count = 1 if m.group(2) is None else int(m.group(2))
            changed.setdefault(cur, []).extend(range(start, start + count))
    return changed


def uncovered(changed, counts, files):
    """FILE:LINE of each changed line of files that gcov calls executable and that never ran."""
    out = []
    for rel in files:
        for n in changed.get(rel, []):
            c = counts.get(rel, {}).get(n)
            if c is None:
                continue
            if c == 0:
                out.append("%s:%d" % (rel, n))
    return out


def parse_reached(arg, files):
    """(FILE, LINE, TEXT or None) of a FILE:LINE[=TEXT] argument; ValueError if it is not of
    that form or FILE is not in files."""
    m = REACHED.fullmatch(arg)
    if m is None:
        raise ValueError("%s is not FILE:LINE[=TEXT]" % arg)
    if m.group(1) not in files:
        raise ValueError("%s is not a file of simfiles.txt" % m.group(1))
    return m.group(1), int(m.group(2)), m.group(3)


def check_text(data, rel, n, text):
    """ValueError unless line n of the bytes data, white space at both ends left out, is text
    with the same left out."""
    lines = data.split(b"\n")
    if data.endswith(b"\n"):
        lines.pop()
    if n > len(lines):
        raise ValueError("%s:%d is past the end of the file" % (rel, n))
    have = lines[n - 1].strip()
    want = os.fsencode(text).strip()
    if have != want:
        raise ValueError("%s:%d holds '%s', not '%s'" % (rel, n, have.decode("latin-1"),
                                                       want.decode("latin-1")))


def reached(targets, counts):
    """(lines to print, status) for the (FILE, LINE, TEXT) of targets; ValueError for a line
    gcov does not call executable or a file without coverage data."""
    out = []
    status = 0
    for rel, n, _ in targets:
        if rel not in counts:
            raise ValueError("no coverage data for " + rel)
        c = counts[rel].get(n)
        if c is None:
            raise ValueError("%s:%d is no code (gcov does not call it executable)" % (rel, n))
        if c > 0:
            out.append("%s:%d: %d" % (rel, n, c))
        else:
            out.append("%s:%d: not executed" % (rel, n))
            status = 1
    return out, status


def table(counts, files):
    return ["%s: %d of %d lines" % (rel, sum(c > 0 for c in counts[rel].values()),
                                    len(counts[rel])) for rel in files]


SELF_ROOT = "/r"
SELF_FILES = ["Game/src/game.c", "Engine/src/fixedPoint_math.h"]
# game.c: 10 ran, 11 did not, 12 is not executable. The header is in two objects. other.c
# is outside SELF_FILES.
SELF_GCOV = "\n".join(json.dumps(d) for d in (
    {"current_working_directory": "/r/build-cov", "files": [
        {"file": "/r/Game/src/game.c", "lines": [
            {"line_number": 10, "count": 5}, {"line_number": 11, "count": 0}]},
        {"file": "/r/Engine/src/fixedPoint_math.h", "lines": [{"line_number": 3, "count": 2}]}]},
    {"current_working_directory": "/r/build-cov", "files": [
        {"file": "../Engine/src/fixedPoint_math.h", "lines": [{"line_number": 3, "count": 0}]},
        {"file": "/r/Game/src/other.c", "lines": [{"line_number": 10, "count": 0}]}]},
)) + "\n"
SELF_DIFF = """diff --git a/Game/src/game.c b/Game/src/game.c
--- a/Game/src/game.c
+++ b/Game/src/game.c
@@ -9,0 +10,3 @@ void f(void)
+    a = 1;
+    b = 2;
+
diff --git a/Game/src/other.c b/Game/src/other.c
--- a/Game/src/other.c
+++ b/Game/src/other.c
@@ -10 +10 @@
-    c = 3;
+    c = 4;
diff --git a/Engine/src/fixedPoint_math.h b/Engine/src/fixedPoint_math.h
--- a/Engine/src/fixedPoint_math.h
+++ b/Engine/src/fixedPoint_math.h
@@ -3 +3 @@
-    return x;
+    return y;
"""
SELF_WANT = ["Game/src/game.c:11"]


def refused(fn, *args):
    """True when fn(*args) raises ValueError."""
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def reached_cases(counts):
    """The names of the cases of reached() that fail."""
    g, h = "Game/src/game.c", "Engine/src/fixedPoint_math.h"
    bad = []
    if reached([(g, 10, None), (g, 11, None)], counts) != ([g + ":10: 5", g + ":11: not executed"],
                                                          1):
        bad.append("reached 10 11")
    if reached([(h, 3, None)], counts) != ([h + ":3: 2"], 0):
        bad.append("reached header")
    if not refused(reached, [(g, 12, None)], counts):
        bad.append("reached 12")
    return bad


def parse_cases():
    """The names of the cases of parse_reached() and check_text() that fail."""
    bad = [a for a in ("Game/src/game.c", "Game/src/game.c:0", "Game/src/game.c:01",
                       "Game/src/game.c:-1", "Game/src/game.c:1x", "Game/src/x.c:1")
           if not refused(parse_reached, a, SELF_FILES)]
    if parse_reached("Game/src/game.c:2=a:b = 2;", SELF_FILES) != ("Game/src/game.c", 2,
                                                                   "a:b = 2;"):
        bad.append("parse text")
    data = b"x\n\t a:b = 2; \r\n"
    if refused(check_text, data, "f", 2, " a:b = 2;\t"):
        bad.append("check_text white space")
    if not refused(check_text, data, "f", 2, "a:b = 3;"):
        bad.append("check_text other text")
    if not refused(check_text, data, "f", 3, ""):
        bad.append("check_text past the end")
    return bad


def judge_cases():
    """The names of the cases of judge() that fail, on canned results of plays."""
    ok = "identical: 600 tics"
    off = "first divergence at tic 0: seed differ"
    bad = []
    if judge([("1.5/demo1", ok), ("own/walk", off)], False) != (
            "not identical on the coverage build: own/walk"):
        bad.append("judge BASE HEAD own/walk")
    if judge([("1.5/demo1", ok), ("own/holo", off)], True) is not None:
        bad.append("judge reached own/holo")
    if judge([("1.5/demo1@E1L2", off), ("own/holo", ok)], True) != (
            "not identical on the coverage build: 1.5/demo1@E1L2"):
        bad.append("judge reached 1.5/demo1@E1L2")
    return bad


def self_test():
    """uncovered() of SELF_DIFF and SELF_GCOV is SELF_WANT, and the cases of reached_cases(),
    parse_cases() and judge_cases() hold: exit 0, else 1."""
    counts = parse_gcov(SELF_GCOV, SELF_ROOT)
    got = uncovered(parse_diff(SELF_DIFF), counts, SELF_FILES)
    for line in got:
        print(line)
    print("\n".join(table(counts, SELF_FILES)))
    bad = reached_cases(counts) + parse_cases() + judge_cases()
    for name in bad:
        print("FAILED: " + name)
    ok = got == SELF_WANT and not bad
    print("self-test %s: want %s" % ("passed" if ok else "FAILED", " ".join(SELF_WANT)))
    return 0 if ok else 1


def main_reached(args):
    """--reached: exit 0, 1 or 2 as the docstring says."""
    if not args:
        fail(USAGE)
    files = sim_files()
    targets = []
    try:
        for a in args:
            targets.append(parse_reached(a, files))
        for rel, n, text in targets:
            if text is not None:
                with open(os.path.join(ROOT, rel), "rb") as f:
                    check_text(f.read(), rel, n, text)
    except ValueError as e:
        fail(str(e))
    if not os.environ.get("DN3D_GAMEFILES"):
        fail("DN3D_GAMEFILES is not set or empty")
    build()
    play_all(True)
    try:
        out, status = reached(targets, gcov())
    except ValueError as e:
        fail(str(e))
    print("\n".join(out))
    return status


def main(argv):
    if argv[:1] == ["--reached"]:
        return main_reached(argv[1:])
    drop_git_variables()
    if argv == ["--self-test"]:
        return self_test()
    if len(argv) != 2 or any(a.startswith("-") for a in argv):
        fail(USAGE)
    base, head = argv
    files = sim_files()
    check_head(head, files)
    diff = git("diff", "-U0", "--no-color", "--no-ext-diff", "--no-renames", "--src-prefix=a/",
               "--dst-prefix=b/", base, head)
    build()
    play_all(False)
    counts = gcov()
    for rel in files:
        if rel not in counts:
            fail("no coverage data for " + rel)
    print("\n".join(table(counts, files)))
    missed = uncovered(parse_diff(diff), counts, files)
    for line in missed:
        print(line)
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
