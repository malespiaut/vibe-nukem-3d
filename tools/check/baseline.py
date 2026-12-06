#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Warnings and long functions of the original files, measured against a base commit.

Usage: baseline.py --print | --check [BASE] | --self-test
"""
import concurrent.futures
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile

SOURCE_DIRS = ("Engine/src/", "Game/src/")
WARN_FLAGS = ["-Wall", "-Wextra", "-Wpedantic", "-Wconversion", "-fsyntax-only"]
DROP_WITH_VALUE = {"-o", "-MT", "-MF"}
LONG_LINES = 70
JOBS = 8
MARKER = re.compile(r'#\s*(\d+)\s+"((?:[^"\\]|\\.)*)"')


def drop_git_variables():
    """Remove from os.environ what `git rev-parse --local-env-vars` lists, such as GIT_DIR:
    git exports them to hooks, and a git command that inherits them works on the repository
    they name."""
    env = {"PATH": os.environ.get("PATH", os.defpath)}
    done = subprocess.run(["git", "rev-parse", "--local-env-vars"], env=env,
                          capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit("git rev-parse --local-env-vars: " + done.stderr.strip())
    for name in done.stdout.split():
        os.environ.pop(name, None)


def git(root, *args):
    """Run git in root and return its stripped output; a failure ends the program."""
    done = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"git {' '.join(args)}: {done.stderr.strip()}")
    return done.stdout.strip()


def load_entries(root):
    """Compile lines of the files under SOURCE_DIRS, keyed by path relative to root.

    A tree with a CMakeLists.txt is configured first, so a file added to the build since
    build/ was configured is measured.
    """
    db = os.path.join(root, "build", "compile_commands.json")
    if os.path.exists(os.path.join(root, "CMakeLists.txt")):
        subprocess.run(["cmake", "-B", "build", "-S", ".", "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON"],
                       cwd=root, check=True, stdout=subprocess.DEVNULL)
    with open(db, encoding="utf-8") as f:
        entries = json.load(f)
    lines = {}
    for e in entries:
        path = os.path.join(e["directory"], e["file"])
        rel = os.path.relpath(path, root).replace(os.sep, "/")
        if not rel.startswith(SOURCE_DIRS):
            continue
        args = e["arguments"] if "arguments" in e else shlex.split(e["command"])
        lines[rel] = (e["directory"], args)
    return lines


def strip_outputs(args):
    """The compile line without its -c, -o, -MD, -MT and -MF arguments."""
    out = []
    skip = False
    for a in args:
        if skip:
            skip = False
            continue
        if a in DROP_WITH_VALUE:
            skip = True
            continue
        if a in ("-c", "-MD"):
            continue
        out.append(a)
    return out


class CompileFailed(Exception):
    """A compile line that failed; the message holds the line and the compiler's errors."""


def run(cwd, args):
    """Run a compiler line under LC_ALL=C; raise CompileFailed when it fails."""
    env = dict(os.environ, LC_ALL="C")
    done = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        raise CompileFailed(f"compile failed: {shlex.join(args)}\n{done.stderr}")
    return done


def count_warnings(cwd, args):
    """Lines with 'warning:' when -w is dropped and WARN_FLAGS are added."""
    line = [a for a in strip_outputs(args) if a != "-w"] + WARN_FLAGS
    done = run(cwd, line)
    return sum("warning:" in s for s in (done.stdout + done.stderr).splitlines())


def skip_literal(text, i):
    """Index just past the string or character literal that starts at text[i]."""
    quote = text[i]
    i += 1
    while i < len(text) and text[i] != quote and text[i] != "\n":
        i += 2 if text[i] == "\\" else 1
    return i + 1


def find_functions(text, source):
    """(line, length) of each function of source in the preprocessed text.

    A '{' at brace depth 0 whose previous token is ')' opens a function and the matching '}'
    closes it. Lines come from the line markers.
    """
    want = os.path.realpath(source)
    found = []
    depth = 0
    prev = ""
    opened = None
    cur_file, cur_line = "", 0
    for raw in text.split("\n"):
        # A line marker sets file and line of the next line; other directives are skipped.
        if raw.startswith("#"):
            m = MARKER.match(raw)
            if m:
                cur_file, cur_line = m.group(2), int(m.group(1))
            else:
                cur_line += 1
            continue
        i = 0
        while i < len(raw):
            c = raw[i]
            if c in "\"'":
                i = skip_literal(raw, i)
                prev = c
                continue
            i += 1
            if c.isspace():
                continue
            if c == "{":
                if depth == 0 and prev == ")":
                    opened = (cur_file, cur_line)
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0 and opened is not None:
                    if opened[0] == cur_file and os.path.realpath(cur_file) == want:
                        found.append((opened[1], cur_line - opened[1] + 1))
                    opened = None
            prev = c
        cur_line += 1
    return found


def long_functions(cwd, args, source):
    """(line, length) of each function of source over LONG_LINES lines."""
    done = run(cwd, strip_outputs(args) + ["-E"])
    return [f for f in find_functions(done.stdout, source) if f[1] > LONG_LINES]


def measure_file(root, rel, cwd, args, src_root):
    """(warnings, long functions) of rel in root, with src_root's paths moved to root, but
    those under src_root's build/, which only src_root has.

    None when root does not have rel.
    """
    path = os.path.join(root, rel)
    if not os.path.exists(path):
        return None
    build = src_root + "/build/"
    moved = [a if build in a else a.replace(src_root + "/", root + "/") for a in args]
    return count_warnings(cwd, moved), long_functions(cwd, moved, path)


def measure_all(root, lines, src_root):
    """{rel: (warnings, long functions), None, or the CompileFailed of rel} for every compile
    line, JOBS files at a time."""
    def one(rel, cwd, args):
        try:
            return measure_file(root, rel, cwd, args, src_root)
        except CompileFailed as e:
            return e

    with concurrent.futures.ThreadPoolExecutor(max_workers=JOBS) as pool:
        jobs = {rel: pool.submit(one, rel, cwd, args) for rel, (cwd, args) in lines.items()}
        return {rel: job.result() for rel, job in sorted(jobs.items())}


def measure(root, lines, src_root):
    """{rel: (warnings, long functions) or None} for every compile line; raise the first
    CompileFailed, in the order of the paths."""
    counts = measure_all(root, lines, src_root)
    for c in counts.values():
        if isinstance(c, CompileFailed):
            raise c
    return counts


def measure_base(tree, lines, root):
    """measure() of the worktree tree with root's compile lines. A file that does not compile
    with root's line is measured with the line tree's own build has for it; tree is
    configured for that once. Without such a line, or when it fails too, raise the first
    CompileFailed of root's lines."""
    counts = measure_all(tree, lines, root)
    failed = [rel for rel, c in counts.items() if isinstance(c, CompileFailed)]
    if not failed:
        return counts
    first = counts[failed[0]]
    if not os.path.exists(os.path.join(tree, "CMakeLists.txt")):
        raise first
    try:
        own = load_entries(tree)
    except (subprocess.CalledProcessError, OSError, ValueError):
        raise first from None
    if any(rel not in own for rel in failed):
        raise first
    try:
        counts.update(measure(tree, {rel: own[rel] for rel in failed}, tree))
    except CompileFailed:
        raise first from None
    for rel in failed:
        print(f"{rel}: base measured with its own flags")
    return counts


def do_print(root):
    """Per file its warnings and long functions, then both totals."""
    counts = measure(root, load_entries(root), root)
    counts = {rel: c or (0, []) for rel, c in counts.items()}
    for rel, (warnings, longs) in counts.items():
        print(f"{rel} warnings {warnings}")
        for line, length in longs:
            print(f"{rel}:{line} {length}")
    print(f"total warnings {sum(c[0] for c in counts.values())}")
    print(f"total long functions {sum(len(c[1]) for c in counts.values())}")
    return 0


def do_check(root, base):
    """Exit status 1 when a file has more warnings or long functions than in base."""
    lines = load_entries(root)
    if base is None:
        base = git(root, "merge-base", "HEAD", "origin/master")
    tmp = tempfile.mkdtemp(prefix="baseline-")
    tree = os.path.join(os.path.realpath(tmp), "base")
    try:
        git(root, "worktree", "add", "-q", "--detach", tree, base)
        old = measure_base(tree, lines, root)
    finally:
        subprocess.run(["git", "-C", root, "worktree", "remove", "--force", tree],
                       capture_output=True)
        subprocess.run(["git", "-C", root, "worktree", "prune"], capture_output=True)
        subprocess.run(["rm", "-rf", tmp])
    new = measure(root, lines, root)
    status = 0
    for rel, now in new.items():
        if now is None:
            continue
        warnings, longs = now
        # A file the base does not have counts from 0.
        was_warnings, was_longs = old[rel] or (0, [])
        if warnings > was_warnings:
            print(f"{rel}: warnings {was_warnings} -> {warnings}")
            status = 1
        if len(longs) > len(was_longs):
            print(f"{rel}: long functions {len(was_longs)} -> {len(longs)}")
            status = 1
    print("baseline: " + ("worse than " if status else "not worse than ") + base)
    return status


ONE_WARNING = "int f(void) { int x; return 0; }\n"
SELF_TEST_STEPS = [
    # (what the step tests, file, its text, expected exit status of --check against the first
    # commit, which holds Game/src/a.c and Engine/src/e.c as ONE_WARNING, LOUD_FILE, GEN_FILE
    # and H_FILE).
    # Steps follow each other.
    ("added warning", "Game/src/a.c", "int f(void) { int x; int y; return 0; }\n", 1),
    ("removed warning", "Game/src/a.c", "int f(void) { return 0; }\n", 0),
    ("70 lines", "Game/src/a.c", "int g(void)\n{\n" + "    ;\n" * 68 + "}\n", 0),
    ("71 lines", "Game/src/a.c", "int g(void)\n{\n" + "    ;\n" * 69 + "}\n", 1),
    ("back to base", "Game/src/a.c", ONE_WARNING, 0),
    ("added warning, Engine/src", "Engine/src/e.c", "int f(void) { int x; int y; return 0; }\n", 1),
    ("Engine/src back to base", "Engine/src/e.c", ONE_WARNING, 0),
    ("joins configured build", "Game/src/d.c", ONE_WARNING, 1),
    ("new file, one warning", "Engine/src/b.c", ONE_WARNING, 1),
]
# Compiled without -w; its one warning comes from -Wconversion. --print must count 1.
# It is in build/ from the start, so the count does not depend on configuring again.
LOUD_FILE = "Game/src/loud/c.c"
LOUD_TEXT = "char f(int x) { return x; }\n"
# Globbed, so a file written after configuring joins the build only when cmake runs again.
# gen.h is written into build/ at configure time; inc_a holds h.h.
SELF_TEST_CMAKE = """cmake_minimum_required(VERSION 3.16)
project(t C)
file(GLOB quiet Engine/src/*.c Game/src/*.c)
file(GLOB loud Game/src/loud/*.c)
set_source_files_properties(${quiet} PROPERTIES COMPILE_OPTIONS -w)
add_compile_options(-std=c17)
file(WRITE ${CMAKE_BINARY_DIR}/gen/gen.h "int gen(void);\\n")
include_directories(${CMAKE_BINARY_DIR}/gen inc_a)
add_library(t STATIC ${quiet} ${loud})
"""
GEN_FILE = "Game/src/g.c"
GEN_TEXT = '#include "gen.h"\nint g(void) { return 0; }\n'
H_FILE = "Game/src/h.c"
H_TEXT = '#include "h.h"\n' + ONE_WARNING
OWN_FLAGS = ": base measured with its own flags"


def self_test():
    """Run --check and --print in a temporary repository; exit status 1 on a wrong result."""
    tmp = tempfile.mkdtemp(prefix="baseline-test-")
    try:
        return self_test_in(os.path.realpath(tmp))
    finally:
        subprocess.run(["rm", "-rf", tmp])


COMMIT = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
          "commit", "-q", "-m", "t"]


def write(root, rel, text):
    """Write text to rel in root."""
    with open(os.path.join(root, rel), "w", encoding="utf-8") as f:
        f.write(text)


def first_commit(root):
    """Make the self-test's repository in root, configure build/ and commit; return the sha."""
    for d in ("Game/src", "Engine/src", "inc_a", os.path.dirname(LOUD_FILE)):
        os.makedirs(os.path.join(root, d), exist_ok=True)
    for rel in ("Game/src/a.c", "Engine/src/e.c"):
        write(root, rel, ONE_WARNING)
    write(root, LOUD_FILE, LOUD_TEXT)
    write(root, GEN_FILE, GEN_TEXT)
    write(root, H_FILE, H_TEXT)
    write(root, "inc_a/h.h", "int h(void);\n")
    write(root, "CMakeLists.txt", SELF_TEST_CMAKE)
    # build/ is configured before the steps add files to the build.
    subprocess.run(["cmake", "-B", "build", "-S", ".", "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON"],
                   cwd=root, check=True, stdout=subprocess.DEVNULL)
    git(root, "init", "-q")
    git(root, "add", "Game", "Engine", "inc_a", "CMakeLists.txt")
    git(root, *COMMIT)
    return git(root, "rev-parse", "HEAD")


def check_step(root, base):
    """Run --check against base in root: (exit status, files measured with their own flags)."""
    done = subprocess.run([sys.executable, os.path.abspath(__file__), "--check", base],
                          cwd=root, capture_output=True, text=True)
    return done.returncode, sum(s.endswith(OWN_FLAGS) for s in done.stdout.splitlines())


def own_flag_step(root, base, name, want, want_own):
    """Commit the change in root, check it against base and print the result; 1 if wrong."""
    git(root, "add", "-A", "Game", "CMakeLists.txt")
    git(root, *COMMIT)
    got, own = check_step(root, base)
    print(f"self-test {name}: exit {got}, want {want}, own flags {own}, want {want_own}")
    return int(got != want or own != want_own)


def own_flag_steps(root, base):
    """The steps whose base files may need their own compile lines; 1 on a wrong result."""
    # The two new files of SELF_TEST_STEPS go, so that a step can pass.
    git(root, "rm", "-q", "Game/src/d.c", "Engine/src/b.c")
    git(root, *COMMIT)
    write(root, GEN_FILE, "/* c */\n" + GEN_TEXT)
    failed = own_flag_step(root, base, "header in build/", 0, 0)
    git(root, "mv", "inc_a", "inc_b")
    write(root, "CMakeLists.txt", SELF_TEST_CMAKE.replace("inc_a", "inc_b"))
    failed |= own_flag_step(root, base, "base needs its own flags", 0, 1)
    write(root, H_FILE, '#include "h.h"\nint f(void) { int x; int y; return 0; }\n')
    failed |= own_flag_step(root, base, "base needs its own flags, added warning", 1, 1)
    return failed


def self_test_in(root):
    """The steps of SELF_TEST_STEPS, the count of LOUD_FILE, then own_flag_steps, in a
    repository in root."""
    base = first_commit(root)
    failed = 0
    for name, rel, text, want in SELF_TEST_STEPS:
        write(root, rel, text)
        git(root, "add", rel)
        git(root, *COMMIT)
        got = check_step(root, base)[0]
        print(f"self-test {name}: exit {got}, want {want}")
        failed |= got != want
    out = subprocess.run([sys.executable, os.path.abspath(__file__), "--print"],
                         cwd=root, capture_output=True, text=True).stdout.splitlines()
    got = [s for s in out if s.startswith(LOUD_FILE + " ")]
    print(f"self-test no -w, one -Wconversion warning: {got}, want {LOUD_FILE} warnings 1")
    failed |= got != [f"{LOUD_FILE} warnings 1"]
    failed |= own_flag_steps(root, base)
    print("self-test " + ("FAILED" if failed else "passed"))
    return 1 if failed else 0


def main(argv):
    drop_git_variables()
    if argv == ["--self-test"]:
        return self_test()
    root = git(os.getcwd(), "rev-parse", "--show-toplevel")
    try:
        if argv == ["--print"]:
            return do_print(root)
        if argv[:1] == ["--check"] and len(argv) <= 2:
            return do_check(root, argv[1] if len(argv) == 2 else None)
    except CompileFailed as e:
        sys.exit(str(e))
    sys.exit(__doc__.strip())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
