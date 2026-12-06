#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Licence texts, Ken Silverman's notice and SPDX lines of the tracked files (AGENTS.md,
section 12).

A source file is C (.c, .h), CMake (CMakeLists.txt, .cmake), Python (.py) or shell (.sh). Its
SPDX line is its first line, or its second under a `#!` line: a comment that ends with
`SPDX-License-Identifier: ID`, a closing `*/` allowed after it. Rules:
- a source file outside Engine/ and Game/ has one;
- ID is EXCEPTION_ID in a C file under Platform/, Game/ or Engine/, PLAIN_ID in every other
  source file; a C file under Game/ or Engine/ is held to it only when it has the line;
- a C file under Engine/src without the line holds lines 17 to 19 of BUILDLIC.TXT, in that
  order, each after its comment mark, and line 25 or the tree's other line;
  Engine/src/unix_compat.h is held to neither (NOTICE_EXEMPT);
- Engine/BUILDLIC.TXT and LICENSES/GPL-2.0-or-later.txt are the released texts, by sha256;
- LICENSES/Build-linking-exception.txt is there and not empty;
- README.md holds lines 17 to 19 of BUILDLIC.TXT.

Prints `FILE: REASON` for each finding and exits 1; with none prints
`licences: no finding in N files` and exits 0. Usage error: exit 2.

Usage: licences.py | licences.py --self-test
"""
import hashlib
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile

USAGE = "usage: licences.py | licences.py --self-test"
PLAIN_ID = "GPL-2.0-or-later"
EXCEPTION_ID = "GPL-2.0-or-later WITH AdditionRef-Build-linking-exception"
KEN_TEXT = "Engine/BUILDLIC.TXT"
GPL_TEXT = "LICENSES/GPL-2.0-or-later.txt"
EXCEPTION_TEXT = "LICENSES/Build-linking-exception.txt"
RELEASED = {
    KEN_TEXT: "54856ef1e01f294f2aef48c2e094deceac489e9533be55f1c946da8a44808519",
    GPL_TEXT: "70402dc11b4b91b2e2b4821592ff9cb31ff2f4c6f3dedae15efde5395c7ee170",
}
# KEN: BUILDLIC.TXT:17-19, the text after each `//`.
NOTICE = (
    '"Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman',
    'Ken Silverman\'s official web site: "http://www.advsys.net/ken"',
    'See the included license file "BUILDLIC.TXT" for license info.',
)
# KEN: BUILDLIC.TXT:25, and the line the tree gives the engine files that are not his.
RELEASE_LINES = (
    "This file has been modified from Ken Silverman's original release",
    "This file IS NOT A PART OF Ken Silverman's original release",
)
# Files held to no notice rule: path, reason.
NOTICE_EXEMPT = {
    "Engine/src/unix_compat.h": "its author marked it GPLv3+; M2-17 replaces it",
}
COMMENT_MARKS = ("//", "/*", "*")
SPDX = re.compile(r".*SPDX-License-Identifier: (\S(?:.*\S)?)\s*$")


def fail(message):
    """Print message on stderr and exit 2."""
    print("licences.py: " + message, file=sys.stderr)
    sys.exit(2)


def drop_git_variables():
    """Remove from os.environ what `git rev-parse --local-env-vars` lists, such as GIT_DIR:
    git exports them to hooks, and a git command that inherits them works on the repository
    they name."""
    env = {"PATH": os.environ.get("PATH", os.defpath)}
    done = subprocess.run(["git", "rev-parse", "--local-env-vars"], env=env,
                          capture_output=True, text=True)
    if done.returncode != 0:
        fail("git rev-parse --local-env-vars: " + done.stderr.strip())
    for name in done.stdout.split():
        os.environ.pop(name, None)


def git(root, *args):
    """git's standard output as bytes, run in root. Exit 2 when git fails."""
    done = subprocess.run(["git", *args], cwd=root, capture_output=True)
    if done.returncode != 0:
        err = done.stderr.decode("utf-8", "replace").strip().splitlines()
        fail(f"git {' '.join(args)}: {err[-1] if err else 'failed'}")
    return done.stdout


def kind_of(path):
    """'c', 'cmake', 'py' or 'sh' by the name of path; None for every other file."""
    base = path.rsplit("/", 1)[-1]
    if base.endswith((".c", ".h")):
        return "c"
    if base == "CMakeLists.txt" or base.endswith(".cmake"):
        return "cmake"
    if base.endswith(".py"):
        return "py"
    if base.endswith(".sh"):
        return "sh"
    return None


def read_lines(path):
    """The lines of the file at path, Latin-1, without line ends; None when it is no file."""
    if not os.path.isfile(path):
        return None
    with open(path, "rb") as f:
        return f.read().decode("latin-1").replace("\r", "").split("\n")


def spdx_id(kind, lines):
    """The identifier of the SPDX line of a file of that kind, or None."""
    at = 1 if lines[0].startswith("#!") else 0
    if at >= len(lines):
        return None
    line = lines[at].strip()
    marks = ("//", "/*") if kind == "c" else ("#",)
    if not line.startswith(marks):
        return None
    if kind == "c" and line.startswith("/*") and line.endswith("*/"):
        line = line[:-2]
    found = SPDX.fullmatch(line)
    return found.group(1) if found else None


def comment_body(line):
    """The text of line after its comment mark, stripped; None for a line without one."""
    line = line.strip()
    for mark in COMMENT_MARKS:
        if line.startswith(mark):
            return line[len(mark):].strip()
    return None


def has_notice(lines):
    """Whether lines hold the three NOTICE lines one after the other, each after a mark."""
    bodies = [comment_body(s) for s in lines]
    for i in range(len(bodies) - len(NOTICE) + 1):
        if tuple(bodies[i:i + len(NOTICE)]) == NOTICE:
            return True
    return False


def expected_id(path, kind):
    """The identifier a source file must carry."""
    if kind == "c" and path.startswith(("Platform/", "Game/", "Engine/")):
        return EXCEPTION_ID
    return PLAIN_ID


def source_findings(path, kind, lines):
    """The reasons a source file breaks the SPDX and notice rules."""
    ident = spdx_id(kind, lines)
    original = path.startswith(("Engine/", "Game/"))
    if ident is None and not original:
        return ["no SPDX line"]
    if ident is not None:
        want = expected_id(path, kind)
        return [] if ident == want else [f'SPDX identifier "{ident}", expected "{want}"']
    if kind != "c" or not path.startswith("Engine/src/") or path in NOTICE_EXEMPT:
        return []
    found = []
    if not has_notice(lines):
        found.append("lacks Ken Silverman's notice")
    if not any(comment_body(s) in RELEASE_LINES for s in lines):
        found.append("lacks the line on Ken Silverman's release")
    return found


def text_findings(root, tracked):
    """(file, reason) for the licence texts and README.md."""
    found = []
    for name, digest in RELEASED.items():
        path = os.path.join(root, name)
        if name not in tracked or not os.path.isfile(path):
            found.append((name, "missing"))
            continue
        with open(path, "rb") as f:
            if hashlib.sha256(f.read()).hexdigest() != digest:
                found.append((name, "is not the released text"))
    path = os.path.join(root, EXCEPTION_TEXT)
    if EXCEPTION_TEXT not in tracked or not os.path.isfile(path) or not os.path.getsize(path):
        found.append((EXCEPTION_TEXT, "missing"))
    readme = read_lines(os.path.join(root, "README.md")) if "README.md" in tracked else None
    if readme is None or not has_notice(readme):
        found.append(("README.md", "lacks Ken Silverman's notice"))
    return found


def check(root):
    """Print the findings of the tree at root. Return 1 when there is one, else 0."""
    names = os.fsdecode(git(root, "ls-files", "-z")).split("\0")
    tracked = set(n for n in names if n)
    found = []
    for name in sorted(tracked):
        kind = kind_of(name)
        lines = read_lines(os.path.join(root, name)) if kind else None
        if lines is not None:
            found += [(name, r) for r in source_findings(name, kind, lines)]
    found += text_findings(root, tracked)
    for name, reason in found:
        print(f"{name}: {reason}")
    if found:
        return 1
    print(f"licences: no finding in {len(tracked)} files")
    return 0


# Self-test: a base tree with every rule met, and cases that each change one thing in it.
SH_HEAD = "#!/bin/sh\n# SPDX-License-Identifier: " + PLAIN_ID + "\n"
NOTICE_C = "".join(f"// {s}\n" for s in NOTICE)
MODIFIED_C = NOTICE_C + f"// {RELEASE_LINES[0]}\n"
NOT_HIS_C = NOTICE_C + f"// {RELEASE_LINES[1]}\n"
README = "Notice:\n\n```\n" + "".join(f"       // {s}\n" for s in NOTICE) + "```\n"


def base_tree(texts):
    """{path: bytes} of a tree that breaks no rule; texts holds the two released texts."""
    tree = {
        "CMakeLists.txt": f"# SPDX-License-Identifier: {PLAIN_ID}\n",
        "Platform/src/p.c": f"// SPDX-License-Identifier: {EXCEPTION_ID}\nint p;\n",
        "Platform/src/p.h": f"/* SPDX-License-Identifier: {EXCEPTION_ID} */\n",
        "Game/src/g.c": "int g;\n",
        "Engine/src/e.c": MODIFIED_C + "int e;\n",
        "Engine/src/e.h": "/*\n" + "".join(f" * {s}\n" for s in NOTICE)
                          + f" * {RELEASE_LINES[0]}\n */\n",
        "tools/t.sh": SH_HEAD + "true\n",
        "tools/t.py": f"# SPDX-License-Identifier: {PLAIN_ID}\n",
        "tests/x.cmake": f"# SPDX-License-Identifier: {PLAIN_ID}\n",
        EXCEPTION_TEXT: "Build linking exception\n",
        "README.md": README,
    }
    tree = {k: v.encode() for k, v in tree.items()}
    tree.update(texts)
    return tree


def changed(tree, edits):
    """A copy of tree with edits applied: path to text, or to None to remove the file."""
    new = dict(tree)
    for path, text in edits.items():
        if text is None:
            new.pop(path, None)
        else:
            new[path] = text if isinstance(text, bytes) else text.encode()
    return new


def flip_byte(data):
    """data with its first byte changed."""
    return bytes([data[0] ^ 1]) + data[1:]


def cases(tree):
    """(name, tree, lines the tool must print, exit status) of every case but the usage
    case, which run_cases makes."""
    ken = tree[KEN_TEXT]
    gpl = tree[GPL_TEXT]
    two_lines = "".join(f"// {s}\n" for s in NOTICE[:2]) + f"// {RELEASE_LINES[0]}\n"
    found = [
        ("no SPDX line", {"tools/x.py": "pass\n"}, "tools/x.py: no SPDX line"),
        ("SPDX line third", {"tools/x.py": "\n\n# SPDX-License-Identifier: GPL-2.0-or-later\n"},
         "tools/x.py: no SPDX line"),
        ("SPDX line second under no #!", {"tools/x.sh": "# x\n# SPDX-License-Identifier: "
                                          + PLAIN_ID + "\n"}, "tools/x.sh: no SPDX line"),
        ("exception in tools/x.py", {"tools/x.py": f"# SPDX-License-Identifier: {EXCEPTION_ID}\n"},
         f'tools/x.py: SPDX identifier "{EXCEPTION_ID}", expected "{PLAIN_ID}"'),
        ("plain in Platform/src/x.c", {"Platform/src/x.c": f"// SPDX-License-Identifier: "
                                       f"{PLAIN_ID}\n"},
         f'Platform/src/x.c: SPDX identifier "{PLAIN_ID}", expected "{EXCEPTION_ID}"'),
        ("plain in Game/src/x.c", {"Game/src/x.c": f"/* SPDX-License-Identifier: {PLAIN_ID} */\n"},
         f'Game/src/x.c: SPDX identifier "{PLAIN_ID}", expected "{EXCEPTION_ID}"'),
        ("engine file with two of three lines", {"Engine/src/x.c": two_lines},
         "Engine/src/x.c: lacks Ken Silverman's notice"),
        ("engine file without line 25", {"Engine/src/x.c": NOTICE_C},
         "Engine/src/x.c: lacks the line on Ken Silverman's release"),
        ("no BUILDLIC.TXT", {KEN_TEXT: None}, f"{KEN_TEXT}: missing"),
        ("one byte of BUILDLIC.TXT", {KEN_TEXT: flip_byte(ken)},
         f"{KEN_TEXT}: is not the released text"),
        ("no GPL text", {GPL_TEXT: None}, f"{GPL_TEXT}: missing"),
        ("one byte of the GPL text", {GPL_TEXT: flip_byte(gpl)},
         f"{GPL_TEXT}: is not the released text"),
        ("no exception text", {EXCEPTION_TEXT: None}, f"{EXCEPTION_TEXT}: missing"),
        ("empty exception text", {EXCEPTION_TEXT: ""}, f"{EXCEPTION_TEXT}: missing"),
        ("README.md without notice", {"README.md": "Notice.\n"},
         "README.md: lacks Ken Silverman's notice"),
    ]
    clean = [
        ("all in place", {}),
        ("SPDX line under #!", {"tools/y.sh": SH_HEAD}),
        ("/* */ form", {"Platform/src/y.h": f"/* SPDX-License-Identifier: {EXCEPTION_ID} */\n"}),
        ("files of no source kind", {f"{d}/y.{e}": "y\n" for d in ("tools", "tests")
                                     for e in ("txt", "json", "md", "yml", "trace")}),
        ("C file of Game/src without line", {"Game/src/y.h": "int y;\n"}),
        ("engine file with the other line", {"Engine/src/y.h": NOT_HIS_C}),
        ("unix_compat.h without notice", {"Engine/src/unix_compat.h": "int u;\n"}),
    ]
    return ([(n, changed(tree, e), [line], 1) for n, e, line in found]
            + [(n, changed(tree, e), None, 0) for n, e in clean])


def run_case(root, tree):
    """Make a git repository of tree at root; (exit status, output lines) of the tool there."""
    for path, data in tree.items():
        os.makedirs(os.path.join(root, os.path.dirname(path)), exist_ok=True)
        with open(os.path.join(root, path), "wb") as f:
            f.write(data)
    git(root, "init", "-q")
    git(root, "add", "-A")
    done = subprocess.run([sys.executable, os.path.abspath(__file__)], cwd=root,
                          capture_output=True, text=True)
    return done.returncode, done.stdout.splitlines()


def run_cases(tmp, texts):
    """Run every case in a directory of its own under tmp. Return the number that failed."""
    failed = 0
    for number, (name, tree, want, status) in enumerate(cases(base_tree(texts))):
        got, out = run_case(os.path.join(tmp, str(number)), tree)
        if want is None:
            want = [f"licences: no finding in {len(tree)} files"]
        ok = got == status and out == want
        print(f"self-test {name}: exit {got} {out}, want {status} {want}")
        failed += not ok
    root = os.path.join(tmp, "usage")
    os.makedirs(root)
    git(root, "init", "-q")
    done = subprocess.run([sys.executable, os.path.abspath(__file__), "--x"], cwd=root,
                          capture_output=True, text=True)
    lines = done.stderr.splitlines()
    print(f"self-test usage: exit {done.returncode}, {len(lines)} line on stderr, want 2, 1")
    failed += done.returncode != 2 or len(lines) != 1
    return failed


def self_test():
    """Run the cases in a temporary directory, which a `finally` removes; a signal during
    the removal leaves it. The released texts are read from the checkout that holds this
    script. Return 1 when a case failed, else 0."""
    top = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    texts = {}
    for name in RELEASED:
        if not os.path.isfile(os.path.join(top, name)):
            fail(f"self-test needs {name}")
        with open(os.path.join(top, name), "rb") as f:
            texts[name] = f.read()
    tmp = tempfile.mkdtemp(prefix="licences-test-")
    try:
        failed = run_cases(tmp, texts)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("self-test " + ("FAILED" if failed else "passed"))
    return 1 if failed else 0


def main(argv):
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(130))
    signal.signal(signal.SIGHUP, lambda *_: sys.exit(130))
    if argv not in ([], ["--self-test"]):
        fail(USAGE)
    drop_git_variables()
    if argv == ["--self-test"]:
        return self_test()
    done = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                          text=True)
    if done.returncode != 0:
        fail("not inside a git checkout")
    return check(done.stdout.strip())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
