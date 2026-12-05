#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""What a script can see of AGENTS.md sections 8 and 9, per file and per rule.

A count may not rise: a commit is measured against its base, a file the base does not have
counts from 0 there, and no count is stored; the base is counted by this tool, not by its own.
Rows of tools/check/style-allow.txt, `FILE RULE COUNT REASON`, allow a count that cannot be 0.

Rules: `column`, lines over 100 columns, every kind; `name`, Python or shell definitions and C
functions with a name of 30 characters or more; and for C only `brace`, `goto`, `recursion`
(functions on a cycle of calls within their file), `type`, `boolparam` (parameters that hold a
flag type and no `*`) and `balance` (1 for a file whose brace depth falls below 0 or does not
end at 0).

Usage: style.py --print | --check [BASE] | --all | --self-test
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

USAGE = "usage: style.py --print | --check [BASE] | --all | --self-test"
RULES = ("column", "name", "brace", "goto", "recursion", "type", "boolparam", "balance")
ALLOW_FILE = "tools/check/style-allow.txt"
COLUMNS = 100
TAB = 4
LONG_NAME = 30
PY_NAME = re.compile(r"^ *(def|class) +[A-Za-z_0-9]{30,}")
SH_NAME = re.compile(r"^ *[A-Za-z_][A-Za-z_0-9]{29,} *\(\)")
# A /* */ comment, a // comment, or a string or character literal. A literal stops before the
# end of its line; a backslash takes the next character, a newline included, with it.
COMMENT_OR_LITERAL = re.compile(
    r"/\*.*?(?:\*/|\Z)|//[^\n]*|\"(?:\\.|[^\"\\\n])*\"?|'(?:\\.|[^'\\\n])*'?", re.S)
TOKEN = re.compile(r"[A-Za-z_][A-Za-z_0-9]*|[0-9][A-Za-z_0-9.]*|\S")
NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
TYPES = frozenset((
    "int", "long", "short", "unsigned", "signed", "float", "double", "bool", "_Bool",
    "int8_t", "uint8_t", "int16_t", "uint16_t", "int32_t", "uint32_t", "int64_t", "uint64_t",
    "size_t", "ssize_t", "ptrdiff_t", "intptr_t", "uintptr_t", "intmax_t", "uintmax_t"))
BOOLS = frozenset(("b32", "bool", "_Bool"))


def fail(message):
    """Print message on stderr and exit 2."""
    print("style.py: " + message, file=sys.stderr)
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
    """'c', 'py', 'sh' or 'cmake' by the name of path; None for every other file."""
    base = path.rsplit("/", 1)[-1]
    if base.endswith((".c", ".h")):
        return "c"
    if base.endswith(".py"):
        return "py"
    if base.endswith(".sh"):
        return "sh"
    if base == "CMakeLists.txt" or base.endswith(".cmake"):
        return "cmake"
    return None


def decode(kind, data):
    """data as text: Latin-1 for C, UTF-8 with errors replaced otherwise; no carriage return."""
    text = data.decode("latin-1") if kind == "c" else data.decode("utf-8", "replace")
    return text.replace("\r", "")


def c_tokens(text):
    """The tokens of C text, after comments and literals are removed (a /* */ comment leaves
    one space) and then the preprocessor lines."""
    text = COMMENT_OR_LITERAL.sub(lambda m: " " if m.group().startswith("/*") else "", text)
    kept = []
    continued = False
    for line in text.split("\n"):
        # A directive and the lines its trailing backslashes join to it are dropped.
        if continued or line.lstrip().startswith("#"):
            continued = line.endswith("\\")
            continue
        kept.append(line)
    return TOKEN.findall("\n".join(kept))


def match_parens(tokens):
    """{index of '(' or ')': index of its partner} for every pair that matches."""
    partner = {}
    open_at = []
    for i, t in enumerate(tokens):
        if t == "(":
            open_at.append(i)
        elif t == ")" and open_at:
            j = open_at.pop()
            partner[i] = j
            partner[j] = i
    return partner


def find_functions(tokens, partner):
    """(name, parameter tokens, body tokens) of each function.

    A '{' at brace depth 0 opens one when its previous token is ')' and the token before the
    matching '(' is a name; the body runs to the '}' that brings the depth back to 0.
    """
    found = []
    depth = 0
    opened = None
    for i, t in enumerate(tokens):
        if t == "{":
            close = i - 1
            if depth == 0 and close >= 0 and tokens[close] == ")" and close in partner:
                start = partner[close]
                if start > 0 and NAME.fullmatch(tokens[start - 1]):
                    opened = (tokens[start - 1], tokens[start + 1:close], i)
            depth += 1
        elif t == "}":
            depth -= 1
            if depth == 0 and opened is not None:
                found.append((opened[0], opened[1], tokens[opened[2] + 1:i]))
                opened = None
    return found


def after(tokens, i):
    """The token after index i, or '' at the end."""
    return tokens[i + 1] if i + 1 < len(tokens) else ""


def count_brace(tokens, partner):
    """The count of the rule `brace`: each if, for or while not followed by `( ... ) {`, else
    followed by neither '{' nor if, do not followed by '{'; but not the while just after the
    '}' of a block opened by `do {`."""
    n = 0
    do_blocks = []  # per open '{': whether 'do' came just before it
    do_ends = set()  # indexes of the '}' that close a block opened by 'do {'
    for i, t in enumerate(tokens):
        if t == "{":
            do_blocks.append(i > 0 and tokens[i - 1] == "do")
        elif t == "}":
            if do_blocks and do_blocks.pop():
                do_ends.add(i)
        elif t in ("if", "for", "while"):
            if t == "while" and i - 1 in do_ends:
                continue
            if after(tokens, i) != "(" or i + 1 not in partner:
                n += 1
            elif after(tokens, partner[i + 1]) != "{":
                n += 1
        elif t == "else":
            n += after(tokens, i) not in ("{", "if")
        elif t == "do":
            n += after(tokens, i) != "{"
    return n


def count_types(tokens):
    """The number of tokens of TYPES outside a typedef that reaches its ';' before any '{'."""
    n = 0
    i = 0
    while i < len(tokens):
        if tokens[i] == "typedef":
            end = i
            while end < len(tokens) and tokens[end] not in (";", "{"):
                end += 1
            if end < len(tokens) and tokens[end] == ";":
                i = end + 1
                continue
        n += tokens[i] in TYPES
        i += 1
    return n


def count_boolparams(functions):
    """The number of parameters, split at the commas outside parentheses, that hold one of
    BOOLS and no '*'."""
    n = 0
    for _, params, _ in functions:
        depth = 0
        part = []
        for t in params + [","]:
            if t == "," and depth == 0:
                n += any(p in BOOLS for p in part) and "*" not in part
                part = []
                continue
            depth += (t == "(") - (t == ")")
            part.append(t)
    return n


def calls_of(body, names):
    """The names of names that body calls: a name directly followed by '(' and not directly
    preceded by '.' or by '-' '>'."""
    called = set()
    for k in range(len(body) - 1):
        if body[k] not in names or body[k + 1] != "(":
            continue
        if k > 0 and body[k - 1] == ".":
            continue
        if k > 1 and body[k - 2] == "-" and body[k - 1] == ">":
            continue
        called.add(body[k])
    return called


def count_cycles(functions):
    """The number of functions that lie on a cycle of calls among functions, a function that
    calls itself included. A call to a name reaches every function of that name."""
    by_name = {}
    for i, f in enumerate(functions):
        by_name.setdefault(f[0], []).append(i)
    calls = [[j for name in calls_of(f[2], by_name) for j in by_name[name]]
             for f in functions]
    n = 0
    for i in range(len(functions)):
        seen = set(calls[i])
        todo = list(seen)
        while todo and i not in seen:
            for j in calls[todo.pop()]:
                if j not in seen:
                    seen.add(j)
                    todo.append(j)
        n += i in seen
    return n


def count_balance(tokens):
    """1 when the brace depth of tokens falls below 0 or does not end at 0, else 0."""
    depth = 0
    for t in tokens:
        depth += (t == "{") - (t == "}")
        if depth < 0:
            return 1
    return int(depth != 0)


def c_counts(text):
    """{rule: count} of the seven C rules, and the number of functions."""
    tokens = c_tokens(text)
    partner = match_parens(tokens)
    functions = find_functions(tokens, partner)
    counts = {
        "name": sum(len(f[0]) >= LONG_NAME for f in functions),
        "brace": count_brace(tokens, partner),
        "goto": tokens.count("goto"),
        "recursion": count_cycles(functions),
        "type": count_types(tokens),
        "boolparam": count_boolparams(functions),
        "balance": count_balance(tokens),
    }
    return counts, len(functions)


def count_text(kind, text):
    """{rule: count} for every rule of RULES, of text of that kind."""
    lines = text.split("\n")
    counts = dict.fromkeys(RULES, 0)
    counts["column"] = sum(len(s.expandtabs(TAB)) > COLUMNS for s in lines)
    if kind == "py":
        counts["name"] = sum(bool(PY_NAME.match(s)) for s in lines)
    elif kind == "sh":
        counts["name"] = sum(bool(SH_NAME.match(s)) for s in lines)
    elif kind == "c":
        counts.update(c_counts(text)[0])
    return counts


def disk_files(root):
    """{path: bytes} of the tracked files under root that kind_of() gives a kind and that
    exist on disk."""
    files = {}
    for name in os.fsdecode(git(root, "ls-files", "-z")).split("\0"):
        path = os.path.join(root, name)
        if name and kind_of(name) and os.path.isfile(path):
            with open(path, "rb") as f:
                files[name] = f.read()
    return files


def commit_files(root, base):
    """{path: bytes} of the files of commit base that kind_of() gives a kind, read with
    git ls-tree and git show."""
    files = {}
    for entry in os.fsdecode(git(root, "ls-tree", "-r", "-z", base)).split("\0"):
        if not entry:
            continue
        meta, name = entry.split("\t", 1)
        if meta.split()[1] == "blob" and kind_of(name):
            files[name] = git(root, "show", f"{base}:{name}")
    return files


def measure(files):
    """{path: {rule: count}} of files, a {path: bytes}."""
    return {name: count_text(kind_of(name), decode(kind_of(name), data))
            for name, data in sorted(files.items())}


def read_allowance(root):
    """{(file, rule): count} of the allowance file; {} when it is missing. Exit 2 on a bad row.
    A line of white space only counts as empty. A later row for the same file and rule
    replaces an earlier one."""
    path = os.path.join(root, ALLOW_FILE)
    if not os.path.exists(path):
        return {}
    allowed = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for number, line in enumerate(f, 1):
            if not line.strip() or line.startswith("#"):
                continue
            parts = line.split(None, 3)
            where = f"{ALLOW_FILE}:{number}: "
            if len(parts) != 4:
                fail(where + "want FILE RULE COUNT REASON")
            if parts[1] not in RULES:
                fail(where + "unknown rule " + parts[1])
            if not re.fullmatch(r"[0-9]+", parts[2]):
                fail(where + "count is not a decimal number: " + parts[2])
            allowed[(parts[0], parts[1])] = int(parts[2])
    return allowed


def do_print(root):
    """Print each count that is not 0, then the eight totals. Return 0."""
    counts = measure(disk_files(root))
    for name, by_rule in counts.items():
        for rule in RULES:
            if by_rule[rule]:
                print(f"{name} {rule} {by_rule[rule]}")
    for rule in RULES:
        print(f"total {rule} {sum(c[rule] for c in counts.values())}")
    return 0


def do_check(root, base):
    """Print each count higher than both its count in base and its allowance. Return 1 when
    there is one, else print the commit of base and return 0. A base of None is the merge
    base of HEAD and origin/master."""
    if base is None:
        base = git(root, "merge-base", "HEAD", "origin/master").decode().strip()
    done = subprocess.run(["git", "rev-parse", "--verify", "--quiet", base + "^{commit}"],
                          cwd=root, capture_output=True, text=True)
    if done.returncode != 0:
        fail("not a commit: " + base)
    commit = done.stdout.strip()
    allowed = read_allowance(root)
    old = measure(commit_files(root, commit))
    status = 0
    for name, by_rule in measure(disk_files(root)).items():
        for rule in RULES:
            was = max(old.get(name, {}).get(rule, 0), allowed.get((name, rule), 0))
            if by_rule[rule] > was:
                print(f"{name} {rule} {by_rule[rule]} was {was}")
                status = 1
    if status == 0:
        print("style: not worse than " + commit)
    return status


def do_all(root):
    """Print each count above its allowance. Return 1 when there is one, else 0."""
    allowed = read_allowance(root)
    status = 0
    for name, by_rule in measure(disk_files(root)).items():
        for rule in RULES:
            if by_rule[rule] > allowed.get((name, rule), 0):
                print(f"{name} {rule} {by_rule[rule]}")
                status = 1
    return status


TAB_LINE = "\t" * 24
NAME_29 = "a" * 29
NAME_30 = "a" * 30
TEXT_CASES = [
    # (file, text, rule, count count_text must give)
    ("a.c", "x" * 100 + "\n", "column", 0),
    ("a.c", "x" * 101 + "\n", "column", 1),
    ("a.c", TAB_LINE + "xxxxx\n", "column", 1),
    ("a.c", TAB_LINE + "xxxx\n", "column", 0),
    ("a.py", f"def {NAME_29}():\n", "name", 0),
    ("a.py", f"def {NAME_30}():\n", "name", 1),
    ("a.sh", f"{NAME_30}() {{\n", "name", 1),
    ("a.c", f"void {NAME_30}(void) {{ }}\n", "name", 1),
    ("a.c", f"void {NAME_29}(void) {{ }}\n", "name", 0),
    ("a.c", "if (a) b;\n", "brace", 1),
    ("a.c", "if (a) { b; }\n", "brace", 0),
    ("a.c", "else b;\n", "brace", 1),
    ("a.c", "else if (a) { b; }\n", "brace", 0),
    ("a.c", "do { b; } while (a);\n", "brace", 0),
    ("a.c", "while (a);\n", "brace", 1),
    ("a.c", "void f(void) { goto x; x: ; }\n", "goto", 1),
    ("a.c", "/* goto */\n", "goto", 0),
    ("a.c", '"goto";\n', "goto", 0),
    ("a.c", "void f(void) { f(); }\n", "recursion", 1),
    ("a.c", "void f(void) { g(); }\n", "recursion", 0),
    ("a.c", "int x;\n", "type", 1),
    ("a.c", "unsigned long y;\n", "type", 2),
    ("a.c", "i32 z;\n", "type", 0),
    ("a.c", "typedef int32_t i32;\n", "type", 0),
    ("a.c", "typedef struct { int a; } s;\n", "type", 1),
    ("a.c", "void f(b32 on) { }\n", "boolparam", 1),
    ("a.c", "void f(i32 n) { }\n", "boolparam", 0),
    ("a.c", "}\n", "balance", 1),
    ("a.c", "} {\n", "balance", 1),
    ("a.c", "void f(void) {\n", "balance", 1),
    ("a.c", "void f(void) { }\n", "balance", 0),
    ("a.c", "void f(void) { g(); } void g(void) { f(); }\n", "recursion", 2),
    ("a.c", "void f(void) { g(); } void g(void) { }\n", "recursion", 0),
    ("a.c", "void f(void) { p->f(); }\n", "recursion", 0),
    ("a.c", "void f(void) { s.f(); }\n", "recursion", 0),
    ("a.c", "void f(b32 *ok) { }\n", "boolparam", 0),
    ("a.c", "uintmax_t x;\n", "type", 1),
]
DEFINE_LINE = "#define X if (a) goto b\n"
ONE_GOTO = "void f(void) { goto x; x: ; }\n"
TWO_GOTOS = "void f(void) { goto x; goto x; x: ; }\n"
NO_GOTO = "void f(void) { }\n"


def test_texts():
    """Check TEXT_CASES and DEFINE_LINE with count_text. Return the number that failed."""
    failed = 0
    for name, text, rule, want in TEXT_CASES:
        got = count_text(kind_of(name), text)[rule]
        print(f"self-test {rule} {text.strip()!r}: {got}, want {want}")
        failed += got != want
    got = sum(count_text("c", DEFINE_LINE).values())
    print(f"self-test {DEFINE_LINE.strip()!r}: {got} in all rules, want 0")
    failed += got != 0
    return failed


def run_tool(root, args, env=None):
    """(exit status, standard output) of this script run with args in root."""
    done = subprocess.run([sys.executable, os.path.abspath(__file__), *args], cwd=root,
                          capture_output=True, text=True, env=env)
    return done.returncode, done.stdout


def commit_file(root, name, text):
    """Write text to root/name, add it and commit it."""
    with open(os.path.join(root, name), "w", encoding="utf-8") as f:
        f.write(text)
    git(root, "add", name)
    git(root, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
        "commit", "-q", "-m", "t")


def write_allowance(root, text):
    """Write text as the allowance file of root."""
    os.makedirs(os.path.join(root, os.path.dirname(ALLOW_FILE)), exist_ok=True)
    with open(os.path.join(root, ALLOW_FILE), "w", encoding="utf-8") as f:
        f.write(text)


def make_repo(root):
    """A git repository at root whose first commit holds a.c with one goto; return its id."""
    os.makedirs(root)
    git(root, "init", "-q")
    commit_file(root, "a.c", ONE_GOTO)
    return git(root, "rev-parse", "HEAD").decode().strip()


CHECK_STEPS = [
    # (what the step tests, file to write and commit and its text, both None for none,
    # allowance text or None to keep it, arguments, exit status, what the first line printed
    # starts with). Steps follow each other; --check alone is given the first commit.
    ("added goto fails", "a.c", TWO_GOTOS, None, ["--check"], 1, "a.c goto 2 was 1"),
    ("removed goto passes", "a.c", NO_GOTO, None, ["--check"], 0, "style: not worse than"),
    ("new file without count passes", "c.c", NO_GOTO, None, ["--check"], 0, "style:"),
    ("new file with count fails", "b.c", ONE_GOTO, None, ["--check"], 1, "b.c goto 1 was 0"),
    ("--all above allowance", None, None, None, ["--all"], 1, "b.c goto 1"),
    ("allowed new file passes", None, None, "b.c goto 1 libc\n", ["--check"], 0, "style:"),
    ("--all at allowance", None, None, "b.c goto 1 libc\n", ["--all"], 0, ""),
    ("one above allowance fails", "b.c", TWO_GOTOS, "b.c goto 1 libc\n", ["--check"], 1,
     "b.c goto 2 was 1"),
    ("unknown rule exits 2", None, None, "b.c gotos 9 libc\n", ["--check"], 2, ""),
    ("no commit exits 2", None, None, "", ["--check", "nosuchcommit"], 2, ""),
]


def test_steps(root, base):
    """Run CHECK_STEPS in the repository at root. Return the number that failed."""
    failed = 0
    for name, path, text, allowance, args, want, line in CHECK_STEPS:
        if path is not None:
            commit_file(root, path, text)
        if allowance is not None:
            write_allowance(root, allowance)
        args = args + [base] if args == ["--check"] else args
        got, out = run_tool(root, args)
        first = (out.splitlines() or [""])[0]
        print(f"self-test {name}: exit {got} {first!r}, want {want} {line!r}")
        failed += got != want or not first.startswith(line)
    return failed


def test_git_variables(root, base, other):
    """Run --check in root with GIT_DIR and GIT_INDEX_FILE naming the repository other.
    Return 1 when the result differs from that of a run without them, when that run does not
    fail (it must, for a run on other to be told apart), or when other's HEAD or git status
    changed, else 0."""
    write_allowance(root, "")
    commit_file(other, "z.c", TWO_GOTOS)
    before = [git(other, "rev-parse", "HEAD"), git(other, "status", "--porcelain")]
    plain = run_tool(root, ["--check", base])
    named = dict(os.environ, GIT_DIR=os.path.join(other, ".git"),
                 GIT_INDEX_FILE=os.path.join(other, ".git", "index"))
    got = run_tool(root, ["--check", base], named)
    after_run = [git(other, "rev-parse", "HEAD"), git(other, "status", "--porcelain")]
    ok = got == plain and plain[0] == 1 and before == after_run
    print(f"self-test GIT_DIR and GIT_INDEX_FILE of another repository: {got[0]}, want "
          f"{plain[0]}; its HEAD and status {'kept' if before == after_run else 'changed'}")
    return 0 if ok else 1


def self_test():
    """Run the text cases, then the repository steps in a temporary directory that is removed
    whatever the result. Return 1 when a case failed, else 0."""
    failed = test_texts()
    tmp = tempfile.mkdtemp(prefix="style-test-")
    try:
        root = os.path.join(tmp, "repo")
        other = os.path.join(tmp, "other")
        base = make_repo(root)
        make_repo(other)
        failed += test_steps(root, base)
        failed += test_git_variables(root, base, other)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("self-test " + ("FAILED" if failed else "passed"))
    return 1 if failed else 0


def main(argv):
    drop_git_variables()
    if argv == ["--self-test"]:
        return self_test()
    done = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                          text=True)
    if done.returncode != 0:
        fail("not inside a git checkout")
    root = done.stdout.strip()
    if argv == ["--print"]:
        return do_print(root)
    if argv == ["--all"]:
        return do_all(root)
    if argv[:1] == ["--check"] and len(argv) <= 2:
        return do_check(root, argv[1] if len(argv) == 2 else None)
    fail(USAGE)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
