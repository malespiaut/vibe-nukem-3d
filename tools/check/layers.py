#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""The layers of AGENTS.md section 11 in the tracked .c and .h files.

The layers are Game/src/ above Engine/src/ above Platform/src/. A finding is a line
`PATH:LINE: KIND: NAME`:
- sdl: an include whose name starts with SDL, or an identifier that starts with SDL_, in a file
  that is neither Platform/src/*_sdl.c nor tests/unit/*_sdl.c;
- call: a call of a name of the file system, the clock or sockets (CALLS) in a file of Game/src
  or Engine/src;
- up: an include, in a file of Platform/src or Engine/src, that resolves to a tracked file of a
  higher layer;
- stale: a row of tools/check/layers-allow.txt that matches no finding.
Comments, string literals and character constants are blanked first; includes are read with
the strings kept.

It does not see a call through a macro, through a function pointer or of a name CALLS lacks;
a call in a file outside Game/src and Engine/src; a symbol that one library defines and another
imports. It reads an include under `#if 0` as any other.

Prints the findings, then the stale rows, and exits 1; with none prints
`layers: no finding in N files` and exits 0. Usage error, bad row, no checkout: exit 2.

Usage: layers.py | layers.py --self-test
"""
import bisect
import os
import posixpath
import re
import shutil
import signal
import subprocess
import sys
import tempfile

USAGE = "usage: layers.py | layers.py --self-test"
ALLOW_FILE = "tools/check/layers-allow.txt"
KINDS = ("sdl", "call", "up")
# Higher number, higher layer. Also the directories an include is looked for in, in this order.
LAYERS = {"Engine/src": 2, "Game/src": 3, "Platform/src": 1}
SDL_FILE = re.compile(r"(?:Platform/src|tests/unit)/[^/]*_sdl\.c")
CALLS = frozenset((
    # The file system.
    "open close read write lseek fstat stat lstat access mkdir rmdir unlink remove rename "
    "opendir readdir closedir creat fopen freopen fdopen fclose fread fwrite fseek ftell rewind "
    "fgetc fgets fputc fputs fflush fscanf getc ungetc feof ferror fileno tmpfile chdir getcwd "
    "_findfirst _findnext _findclose "
    # The clock.
    "time clock clock_gettime gettimeofday localtime gmtime mktime sleep usleep nanosleep "
    # Sockets.
    "socket bind listen accept connect send recv sendto recvfrom select poll setsockopt "
    "getsockopt gethostbyname getaddrinfo closesocket").split())
# A // comment, which a backslash at the end of a line continues; a /* */ comment; a string
# literal or a character constant, which ends at its quote or at the end of its line.
BLANKED = re.compile(r"//(?:\\(?:\r?\n|.)|[^\\\n])*|(?s:/\*.*?(?:\*/|\Z))"
                     r"|\"(?:\\.|[^\"\\\n])*\"?|'(?:\\.|[^'\\\n])*'?")
INCLUDE = re.compile(r"\s*#\s*include\s*(?:<([^>]*)>|\"([^\"]*)\")")
SDL_NAME = re.compile(r"(?<![A-Za-z0-9_])SDL_[A-Za-z0-9_]*")
CALL = re.compile(r"(?<![A-Za-z0-9_])([A-Za-z_][A-Za-z0-9_]*)\s*\(")


def fail(message):
    """Print message on stderr and exit 2."""
    print("layers.py: " + message, file=sys.stderr)
    sys.exit(2)


def drop_git_variables():
    """Remove from os.environ what `git rev-parse --local-env-vars` lists, such as GIT_DIR:
    a git command that inherits them works on the repository they name."""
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


def spaces(text):
    """text with each character but the line ends made a space."""
    return re.sub(r"[^\r\n]", " ", text)


def blank(text):
    """(code, kept): text with comments and literals blanked, and with comments blanked."""
    code = BLANKED.sub(lambda m: spaces(m.group()), text)
    kept = BLANKED.sub(lambda m: spaces(m.group()) if m.group()[0] == "/" else m.group(), text)
    return code, kept


def includes(kept):
    """[(line number, name, quoted)] of the #include lines of kept."""
    found = []
    for number, line in enumerate(kept.split("\n"), 1):
        m = INCLUDE.match(line)
        if m is None:
            continue
        quoted = m.group(2) is not None
        found.append((number, m.group(2) if quoted else m.group(1), quoted))
    return found


def layer_of(path):
    """The layer of path, 0 for a file of none."""
    for top, rank in LAYERS.items():
        if path.startswith(top + "/"):
            return rank
    return 0


def resolve(path, name, quoted, tracked):
    """The tracked file an include of name in path finds first, or None."""
    dirs = [posixpath.dirname(path)] if quoted else []
    for d in dirs + list(LAYERS):
        target = posixpath.normpath(posixpath.join(d, name))
        if target in tracked:
            return target
    return None


def sdl_findings(path, code, incs):
    """(line, kind, name) of the sdl rule."""
    if SDL_FILE.fullmatch(path):
        return []
    found = [(number, "sdl", name) for number, name, _ in incs if name.startswith("SDL")]
    for number, line in enumerate(code.split("\n"), 1):
        found += [(number, "sdl", m.group()) for m in SDL_NAME.finditer(line)]
    return found


def call_findings(path, code):
    """(line, kind, name) of the call rule."""
    if layer_of(path) < LAYERS["Engine/src"]:
        return []
    ends = [i for i, ch in enumerate(code) if ch == "\n"]
    found = []
    for m in CALL.finditer(code):
        if m.group(1) not in CALLS:
            continue
        # A member: `.` or `->` before the name, white space allowed between.
        before = code[:m.start()].rstrip()
        if before.endswith((".", "->")):
            continue
        found.append((bisect.bisect_left(ends, m.start()) + 1, "call", m.group(1)))
    return found


def up_findings(path, incs, tracked):
    """(line, kind, name) of the up rule."""
    rank = layer_of(path)
    if rank not in (LAYERS["Platform/src"], LAYERS["Engine/src"]):
        return []
    found = []
    for number, name, quoted in incs:
        target = resolve(path, name, quoted, tracked)
        if target is not None and layer_of(target) > rank:
            found.append((number, "up", target))
    return found


def file_findings(path, text, tracked):
    """[(path, line, kind, name)] of one file, in the order of its lines."""
    code, kept = blank(text)
    incs = includes(kept)
    lines = code.split("\n")
    for number, _, _ in incs:
        lines[number - 1] = spaces(lines[number - 1])
    code = "\n".join(lines)
    found = sdl_findings(path, code, incs) + call_findings(path, code)
    found += up_findings(path, incs, tracked)
    found.sort(key=lambda f: f[0])
    return [(path, *f) for f in found]


def read_allowance(root):
    """[(row, file, kind, name)] of the allowance file, [] when it is missing. Exit 2 on a
    bad row."""
    path = os.path.join(root, ALLOW_FILE)
    if not os.path.isfile(path):
        return []
    with open(path, "rb") as f:
        text = f.read().decode("latin-1")
    rows = []
    for number, line in enumerate(text.split("\n"), 1):
        line = line.rstrip("\r")
        if line == "" or line.startswith("#"):
            continue
        parts = line.split(None, 3)
        where = f"{ALLOW_FILE}:{number}: "
        if len(parts) < 4:
            fail(where + "want FILE KIND NAME REASON")
        if parts[1] not in KINDS:
            fail(where + "unknown kind " + parts[1])
        rows.append((number, parts[0], parts[1], parts[2]))
    return rows


def check(root):
    """Print the findings and stale rows of the tree at root. Return 1 when there is one,
    else 0."""
    names = os.fsdecode(git(root, "ls-files", "-z")).split("\0")
    tracked = set(n for n in names if n)
    rows = read_allowance(root)
    found = []
    count = 0
    for name in sorted(tracked):
        full = os.path.join(root, name)
        if not name.endswith((".c", ".h")) or not os.path.isfile(full):
            continue
        with open(full, "rb") as f:
            found += file_findings(name, f.read().decode("latin-1"), tracked)
        count += 1
    keys = set((f[0], f[2], f[3]) for f in found)
    allowed = set((r[1], r[2], r[3]) for r in rows)
    for path, line, kind, name in found:
        if (path, kind, name) not in allowed:
            print(f"{path}:{line}: {kind}: {name}")
    stale = [r for r in rows if (r[1], r[2], r[3]) not in keys]
    for number, path, kind, name in stale:
        print(f"{ALLOW_FILE}:{number}: stale: {path} {kind} {name}")
    if stale or any((f[0], f[2], f[3]) not in allowed for f in found):
        return 1
    print(f"layers: no finding in {count} files")
    return 0


# Self-test: a base tree with no finding, and the cases run over it.
BASE = {
    "Platform/src/plat.h": b"int plat;\n",
    "Platform/src/plat_sdl.c": b"#include <SDL3/SDL.h>\nint v = SDL_INIT_VIDEO;\n",
    "tests/unit/test_x_sdl.c": b"#include <SDL3/SDL.h>\nint v = SDL_INIT_VIDEO;\n",
    "Engine/src/e.h": b"int e;\n",
    "Engine/src/e.c": b'#include "plat.h"\n#include "e.h"\n',
    "Game/src/g.h": b"int g;\n",
    "Game/src/g.c": b'#include "e.h"\n#include <plat.h>\n#include "../../Engine/src/e.h"\n'
                    b'#include "g.h"\n',
    "tests/unit/test_g.c": b'#include "g.h"\n#include <e.h>\n#include "plat.h"\n',
    "Game/src/notes.txt": b"SDL_Quit(); open(0);\n",
}
# The 70 names of the call rule, apart from CALLS, so that a name dropped from it is seen.
LIST_NAMES = (
    "open close read write lseek fstat stat lstat access mkdir rmdir unlink remove rename opendir "
    "readdir closedir creat fopen freopen fdopen fclose fread fwrite fseek ftell rewind fgetc "
    "fgets fputc fputs fflush fscanf getc ungetc feof ferror fileno tmpfile chdir getcwd "
    "_findfirst _findnext _findclose "
    "time clock clock_gettime gettimeofday localtime gmtime mktime sleep usleep nanosleep "
    "socket bind listen accept connect send recv sendto recvfrom select poll setsockopt "
    "getsockopt gethostbyname getaddrinfo closesocket").split()
SDL_H = b"#include <SDL3/SDL.h>\n"
THREE_CALLS = b"int a = open(0, 0);\nlong t = time(0);\nint s = socket(1, 2, 3);\n"
USAGE_ERR = ["layers.py: " + USAGE]


def none_in(n):
    """The line of a run with no finding in n files."""
    return [f"layers: no finding in {n} files"]


def case(name, files, status, out, err=(), **how):
    """A case: files over the base, the exit status and the lines of stdout and stderr.
    how: args, sub (the directory run in), env, untracked (files not added to git), repo
    (False: no git repository is made)."""
    return {"name": name, "files": files, "status": status, "out": list(out), "err": list(err),
            "args": how.get("args", []), "sub": how.get("sub", ""), "env": how.get("env", {}),
            "untracked": how.get("untracked", {}), "repo": how.get("repo", True)}


SDL_CASES = [
    case("sdl include in game", {"Game/src/a.c": SDL_H}, 1, ["Game/src/a.c:1: sdl: SDL3/SDL.h"]),
    case("sdl name in engine", {"Engine/src/a.c": b"int a;\nint b = SDL_INIT_VIDEO;\n"}, 1,
         ["Engine/src/a.c:2: sdl: SDL_INIT_VIDEO"]),
    case("sdl in a Platform file not _sdl.c",
         {"Platform/src/a.c": b"#include <SDL3/SDL.h>\nint b = SDL_Q;\n"}, 1,
         ["Platform/src/a.c:1: sdl: SDL3/SDL.h", "Platform/src/a.c:2: sdl: SDL_Q"]),
    case("sdl in Platform _sdl.h", {"Platform/src/a_sdl.h": SDL_H}, 1,
         ["Platform/src/a_sdl.h:1: sdl: SDL3/SDL.h"]),
    case("sdl in a subdirectory of Platform", {"Platform/src/s/a_sdl.c": SDL_H}, 1,
         ["Platform/src/s/a_sdl.c:1: sdl: SDL3/SDL.h"]),
    case("sdl in a test not _sdl.c", {"tests/unit/a.c": SDL_H}, 1,
         ["tests/unit/a.c:1: sdl: SDL3/SDL.h"]),
    case("sdl in _sdl.c elsewhere", {"tests/a_sdl.c": SDL_H, "Game/src/a_sdl.c": SDL_H}, 1,
         ["Game/src/a_sdl.c:1: sdl: SDL3/SDL.h", "tests/a_sdl.c:1: sdl: SDL3/SDL.h"]),
    case("sdl include with spaces",
         {"Game/src/a.c": b'#  include  <SDL3/SDL.h>\n# include "SDL.h"\n \t#include "SDL_x.h"\n'},
         1, ["Game/src/a.c:1: sdl: SDL3/SDL.h", "Game/src/a.c:2: sdl: SDL.h",
             "Game/src/a.c:3: sdl: SDL_x.h"]),
    case("SDL_main.h is one finding", {"Game/src/a.c": b"#include <SDL3/SDL_main.h>\n"}, 1,
         ["Game/src/a.c:1: sdl: SDL3/SDL_main.h"]),
    case("two names on a line, digits in them", {"Game/src/a.c": b"int a = SDL_A1 + SDL_B2;\n"},
         1, ["Game/src/a.c:1: sdl: SDL_A1", "Game/src/a.c:1: sdl: SDL_B2"]),
    case("sdl in a file of tools", {"tools/a.c": b"int a = SDL_A;\n"}, 1,
         ["tools/a.c:1: sdl: SDL_A"]),
]

Q = ["Game/src/a.c:1: sdl: SDL_Q"]
BLANK_CASES = [
    case("no finding in comments, strings and names",
         {"Game/src/a.c": b'// SDL_A open(0)\n/* SDL_B\n open(1) */\n'
                          b'char *s = "a\\" SDL_C open(2)";\n'
                          b"int c = 'SDL_'; int my_SDL_x; int xSDL_y; int SDL3; int SDLx;\n"},
         0, none_in(9)),
    case("quote in a character constant",
         {"Game/src/a.c": b"char q = '\"'; SDL_Q(); char r = '\"';\n"}, 1, Q),
    case("escaped backslash before the closing quote",
         {"Game/src/a.c": b'char *s = "a\\\\"; SDL_Q();\n'}, 1, Q),
    case("quote that is not closed in a line",
         {"Game/src/a.c": b'#error "oops\nint a = SDL_Q;\nchar *s = "x";\n'}, 1,
         ["Game/src/a.c:2: sdl: SDL_Q"]),
    case("comment mark in a string", {"Game/src/a.c": b'char *s = "//"; SDL_Q();\n'}, 1, Q),
    case("comment opener in a string", {"Game/src/a.c": b'char *s = "/*"; SDL_Q();\n'}, 1, Q),
    case("between two comments", {"Game/src/a.c": b"/* a */ SDL_Q(); /* b */\n"}, 1, Q),
    case("line comment continued", {"Game/src/a.c": b"// x \\\nSDL_A\nint a = SDL_B;\n"}, 1,
         ["Game/src/a.c:3: sdl: SDL_B"]),
    case("apostrophe in a line of text", {"Game/src/a.c": b"#error don't\nint a = SDL_Q;\n"},
         1, ["Game/src/a.c:2: sdl: SDL_Q"]),
    case("line after a long comment", {"Game/src/a.c": b"/* a\nb\nc */\nint v = SDL_Q;\n"}, 1,
         ["Game/src/a.c:4: sdl: SDL_Q"]),
    case("byte above 0x7F", {"Game/src/a.c": b"// caf\xe9 \xc3\xa9\nint v = SDL_Q;\n"}, 1,
         ["Game/src/a.c:2: sdl: SDL_Q"]),
    case("CRLF line ends", {"Game/src/a.c": b"int a;\r\n#include <SDL3/SDL.h>\r\n"}, 1,
         ["Game/src/a.c:2: sdl: SDL3/SDL.h"]),
]

CALL_CASES = [
    case("calls of the three groups in game", {"Game/src/a.c": THREE_CALLS}, 1,
         ["Game/src/a.c:1: call: open", "Game/src/a.c:2: call: time",
          "Game/src/a.c:3: call: socket"]),
    case("calls of the three groups in engine", {"Engine/src/a.c": THREE_CALLS}, 1,
         ["Engine/src/a.c:1: call: open", "Engine/src/a.c:2: call: time",
          "Engine/src/a.c:3: call: socket"]),
    case("every name of the lists",
         {"Game/src/a.c": "".join(f"x = {n}(0);\n" for n in LIST_NAMES).encode()}, 1,
         [f"Game/src/a.c:{i}: call: {n}" for i, n in enumerate(LIST_NAMES, 1)]),
    case("space or newline before the paren",
         {"Game/src/a.c": b"x = open (0);\ny = fopen\n (0);\n"}, 1,
         ["Game/src/a.c:1: call: open", "Game/src/a.c:2: call: fopen"]),
    case("after a greater-than", {"Game/src/a.c": b"x = n>read(0);\n"}, 1,
         ["Game/src/a.c:1: call: read"]),
    case("names that are no call",
         {"Game/src/a.c": b"int a = plat_open(0) + kopen(0) + xread(0) + read2(0);\n"
                          b"int b = p->read(0) + s.close(0) + p -> write (0) + q . send(1);\n"
                          b"int time = 0;\ntime++;\nint c = time;\n/* open(0) */ // close(0)\n"
                          b'char *s = "open(0)";\n'},
         0, none_in(9)),
    case("name after a digit", {"Game/src/a.c": b"int a = 12read(0);\n"}, 0, none_in(9)),
    case("names of no list",
         {"Game/src/a.c": b'printf("x"); fprintf(stderr, "x"); getenv("x"); exit(1); malloc(1);'
                          b" free(0);\n"},
         0, none_in(9)),
    case("calls outside the two directories",
         {"Platform/src/a.c": THREE_CALLS, "tests/unit/a.c": THREE_CALLS,
          "tools/a.c": THREE_CALLS}, 0, none_in(11)),
]

UP_CASES = [
    case("Platform includes Engine", {"Platform/src/a.c": b'#include "e.h"\n'}, 1,
         ["Platform/src/a.c:1: up: Engine/src/e.h"]),
    case("Platform includes Game by a path with ..",
         {"Platform/src/a.c": b'#include "../../Game/src/g.h"\n'}, 1,
         ["Platform/src/a.c:1: up: Game/src/g.h"]),
    case("Platform includes Game in angle brackets", {"Platform/src/a.c": b"#include <g.h>\n"},
         1, ["Platform/src/a.c:1: up: Game/src/g.h"]),
    case("Engine includes Game by two ways",
         {"Engine/src/a.c": b'#include "../../Game/src/g.h"\n#include "g.h"\n'}, 1,
         ["Engine/src/a.c:1: up: Game/src/g.h", "Engine/src/a.c:2: up: Game/src/g.h"]),
    case("system header beside a tracked namesake",
         {"Game/src/types.h": b"int t;\n", "Engine/src/a.c": b"#include <sys/types.h>\n"}, 0,
         none_in(10)),
    case("namesake of a header beside the file",
         {"Engine/src/own.h": b"int o;\n", "Game/src/own.h": b"int o;\n",
          "Engine/src/a.c": b'#include "own.h"\n', "Engine/src/s/own2.h": b"int o;\n",
          "Game/src/own2.h": b"int o;\n", "Engine/src/s/a.c": b'#include "own2.h"\n'},
         0, none_in(14)),
    case("angle brackets do not look beside the file",
         {"Engine/src/s/w.h": b"int w;\n", "Game/src/w.h": b"int w;\n",
          "Engine/src/s/a.c": b"#include <w.h>\n"}, 1, ["Engine/src/s/a.c:1: up: Game/src/w.h"]),
    case("includes that are no finding",
         {"Engine/src/a.c": b'// #include "g.h"\n/* #include "g.h" */\n#include "nothing.h"\n'
                            b'#include "../../../Game/src/g.h"\n'
                            b'#include "../../tests/unit/test_x_sdl.c"\n'
                            b'/* a\n#include "g.h"\n*/\n#include "e.h" /* x */\n',
          "Game/src/a.c": b'#include "e.h"\n'}, 0, none_in(10)),
    case("include after a comment on its line", {"Engine/src/a.c": b'/* a */ #include "g.h"\n'},
         1, ["Engine/src/a.c:1: up: Game/src/g.h"]),
    case("a namesake in two layers, found in the order of the build",
         {"Engine/src/d.h": b"int d;\n", "Game/src/d.h": b"int d;\n",
          "Platform/src/d.h": b"int d;\n", "Platform/src/q.h": b"int q;\n",
          "Game/src/q.h": b"int q;\n", "Platform/src/s/a.c": b'#include "d.h"\n',
          "Engine/src/a.c": b"#include <q.h>\n"}, 1,
         ["Engine/src/a.c:1: up: Game/src/q.h", "Platform/src/s/a.c:1: up: Engine/src/d.h"]),
]

ALLOW_ERR = "layers.py: " + ALLOW_FILE + ":1: "
ALLOW_CASES = [
    case("a row takes its finding away",
         {"Game/src/a.c": SDL_H, ALLOW_FILE: b"Game/src/a.c sdl SDL3/SDL.h the reason\n"}, 0,
         none_in(9)),
    case("a row takes every finding of its name",
         {"Game/src/a.c": b"int a = SDL_A + SDL_A + SDL_B;\n",
          ALLOW_FILE: b"Game/src/a.c sdl SDL_A why\n"}, 1, ["Game/src/a.c:1: sdl: SDL_B"]),
    case("a row of another kind or file stays stale and the finding stays",
         {"Game/src/a.c": SDL_H,
          ALLOW_FILE: b"Game/src/a.c call SDL3/SDL.h why\nGame/src/b.c sdl SDL3/SDL.h why\n"},
         1, ["Game/src/a.c:1: sdl: SDL3/SDL.h",
             f"{ALLOW_FILE}:1: stale: Game/src/a.c call SDL3/SDL.h",
             f"{ALLOW_FILE}:2: stale: Game/src/b.c sdl SDL3/SDL.h"]),
    case("a row that matches nothing",
         {ALLOW_FILE: b"# a comment\n\nGame/src/nope.c sdl SDL_X the reason is two words\n"}, 1,
         [f"{ALLOW_FILE}:3: stale: Game/src/nope.c sdl SDL_X"]),
    case("a comment line is no row, a long reason is one",
         {"Game/src/a.c": SDL_H, ALLOW_FILE: b"Game/src/a.c sdl SDL3/SDL.h why, in 5 words\n"
                                             b"# Game/src/nope.c sdl SDL_X why\n"},
         0, none_in(9)),
    case("row with three fields", {ALLOW_FILE: b"Game/src/a.c sdl SDL_X\n"}, 2, [],
         [ALLOW_ERR + "want FILE KIND NAME REASON"]),
    case("row with an unknown kind", {ALLOW_FILE: b"Game/src/a.c stale SDL_X why\n"}, 2, [],
         [ALLOW_ERR + "unknown kind stale"]),
]

RUN_CASES = [
    case("a file that is not tracked", {}, 0, none_in(8),
         untracked={"Game/src/u.c": b"int a = SDL_A;\n"}),
    case("files that are no .c or .h", {"Game/src/a.txt": b"int a = SDL_A;\n"}, 0, none_in(8)),
    case("sorted by file, then by line number",
         {"Game/src/z.c": b"int a = SDL_Z;\n",
          "Game/src/a.c": b"\n\n\n\n\n\n\n\n\nint b = SDL_B;\nint c = SDL_C;\n",
          "Engine/src/m.c": b"int a = SDL_M;\n",
          "Game/src/b.c": b"int a = SDL_A;\nint b = SDL_B;\n"},
         1, ["Engine/src/m.c:1: sdl: SDL_M", "Game/src/a.c:10: sdl: SDL_B",
             "Game/src/a.c:11: sdl: SDL_C", "Game/src/b.c:1: sdl: SDL_A",
             "Game/src/b.c:2: sdl: SDL_B", "Game/src/z.c:1: sdl: SDL_Z"]),
    case("run in a subdirectory", {"Game/src/a.c": SDL_H}, 1, ["Game/src/a.c:1: sdl: SDL3/SDL.h"],
         sub="Game/src"),
    case("GIT_DIR in the environment", {"Game/src/a.c": SDL_H}, 1,
         ["Game/src/a.c:1: sdl: SDL3/SDL.h"], env={"GIT_DIR": "/nonexistent"}),
    case("an argument", {}, 2, [], USAGE_ERR, args=["--x"]),
    case("two arguments", {}, 2, [], USAGE_ERR, args=["--self-test", "--x"]),
    case("outside a checkout", {}, 2, [], ["layers.py: not inside a git checkout"], repo=False),
]

CASES = SDL_CASES + BLANK_CASES + CALL_CASES + UP_CASES + ALLOW_CASES + RUN_CASES


def write_files(root, files):
    """Write files, {path: bytes}, under root."""
    for path, data in files.items():
        os.makedirs(os.path.join(root, os.path.dirname(path)), exist_ok=True)
        with open(os.path.join(root, path), "wb") as f:
            f.write(data)


def run_case(tmp, c):
    """Make the tree of case c in a new directory of tmp and run the tool there. Return
    (exit status, stdout lines, stderr lines)."""
    root = os.path.join(tmp, str(len(os.listdir(tmp))))
    os.makedirs(root)
    env = dict(os.environ, **c["env"])
    if c["repo"]:
        git(root, "init", "-q")
        write_files(root, {**BASE, **c["files"]})
        git(root, "add", "-A")
        write_files(root, c["untracked"])
    else:
        # git does not look for a checkout in tmp or above it.
        env["GIT_CEILING_DIRECTORIES"] = tmp
    done = subprocess.run([sys.executable, os.path.abspath(__file__), *c["args"]],
                          cwd=os.path.join(root, c["sub"]), env=env, capture_output=True)
    out = done.stdout.decode("latin-1").splitlines()
    err = done.stderr.decode("latin-1").splitlines()
    return done.returncode, out, err


def run_cases(tmp):
    """Run the base, then every case. Return the number that failed."""
    failed = 0
    for c in [case("base", {}, 0, none_in(8))] + CASES:
        got = run_case(tmp, c)
        if got == (c["status"], c["out"], c["err"]):
            print(f"self-test {c['name']}: ok")
            continue
        print(f"self-test {c['name']}: FAILED: exit {got[0]} stdout {got[1]} stderr {got[2]}, "
              f"want exit {c['status']} stdout {c['out']} stderr {c['err']}")
        failed += 1
    return failed


def self_test():
    """Run the cases in a temporary directory, which a `finally` removes; a signal during
    the removal leaves it."""
    tmp = tempfile.mkdtemp(prefix="layers-test-")
    try:
        failed = run_cases(tmp)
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
