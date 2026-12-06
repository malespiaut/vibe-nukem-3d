#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Does the corpus execute every line that BASE..HEAD changed in a simulation file?

Usage: covered.py BASE HEAD | --self-test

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

--self-test: canned gcov data and a canned diff; no build, no game file.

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


def plays():
    """The shipped 1.5 demos and the replays tests/corpus-status.txt calls equal."""
    names = list(SHIPPED)
    with open(os.path.join(ROOT, "tests", "corpus-status.txt")) as f:
        names += [s.split()[0] for s in f if s.split()[1:] == ["equal"]]
    return names


def play(name):
    """The first line port.py prints for name, or its first line on stderr."""
    exe = os.path.join(ROOT, BUILD, "duke3d")
    done = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "trace", "port.py"), name,
                           "--exe", exe], cwd=ROOT, capture_output=True, text=True)
    lines = done.stdout.splitlines() or done.stderr.splitlines() or ["exit %d" % done.returncode]
    return lines[0]


def play_all():
    """Play every line of plays(), JOBS at a time; exit 2 when one is not identical."""
    bad = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=JOBS) as pool:
        jobs = {pool.submit(play, n): n for n in plays()}
        for job in concurrent.futures.as_completed(jobs):
            line = job.result()
            print("%s: %s" % (jobs[job], line), flush=True)
            if not line.startswith("identical"):
                bad.append(jobs[job])
    if bad:
        fail("not identical on the coverage build: " + " ".join(sorted(bad)))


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


def parse_diff(text, files):
    """{file: [line of HEAD]} of the changed lines of files in a `git diff -U0` text."""
    changed = {}
    cur = None
    header = False
    for line in text.splitlines():
        if line.startswith("diff --git "):
            header, cur = True, None
        elif header and line.startswith("+++ "):
            path = line[4:]
            cur = path[2:] if path.startswith("b/") and path[2:] in files else None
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


def self_test():
    """uncovered() of SELF_DIFF and SELF_GCOV is SELF_WANT: exit 0, else 1."""
    counts = parse_gcov(SELF_GCOV, SELF_ROOT)
    got = uncovered(parse_diff(SELF_DIFF, SELF_FILES), counts, SELF_FILES)
    for line in got:
        print(line)
    print("\n".join(table(counts, SELF_FILES)))
    ok = got == SELF_WANT
    print("self-test %s: want %s" % ("passed" if ok else "FAILED", " ".join(SELF_WANT)))
    return 0 if ok else 1


def main(argv):
    drop_git_variables()
    if argv == ["--self-test"]:
        return self_test()
    if len(argv) != 2 or any(a.startswith("-") for a in argv):
        fail("usage: covered.py BASE HEAD | --self-test")
    base, head = argv
    files = sim_files()
    check_head(head, files)
    diff = git("diff", "-U0", "--no-color", "--no-ext-diff", "--no-renames", "--src-prefix=a/",
               "--dst-prefix=b/", base, head)
    build()
    play_all()
    counts = gcov()
    for rel in files:
        if rel not in counts:
            fail("no coverage data for " + rel)
    print("\n".join(table(counts, files)))
    missed = uncovered(parse_diff(diff, files), counts, files)
    for line in missed:
        print(line)
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
