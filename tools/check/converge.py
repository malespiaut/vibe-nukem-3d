#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Hunks of a simulation file's diff against the 1.5 source text that the allowlist does not allow.

Usage: converge.py [--zero] FILE... | --count | --check | --all | --self-test
"""
import contextlib
import difflib
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TABLE = "tools/check/converge.txt"
COUNTS = "tools/check/converge.json"
ALLOW_DIR = "tools/check/allowlist"
REASONS = ("type", "pointer", "bug", "platform", "version")
FILE_UNIT = "(file)"

# Names defined before each file is read (M1-16, step 3). The AV_DR_ values: RECON: GAMEVER.H:12-19.
# APPVER_DN3DREV is AV_DR_DN3D15, the 1.5 build: RECON: GAMEVER.H:31, MAKEFILE:14.
# LIBVER_BUILDREV: build/refs/recon-build/MAKEFILE:14, README.md:102.
# VOLUMEALL and PLUTOPAK (RECON: DUKE3D.H:42-43) are defined without a value: their entry is None.
PREDEFINED = {
    "APPVER_DN3DREV": 199612110, "AV_DR_DN3D13": 199604190, "AV_DR_DN3D14": 199610210,
    "AV_DR_DN3DGPLSRC": 199610320, "AV_DR_DN3D15": 199612110, "AV_DR_NAM10": 199805150,
    "AV_DR_WW2GI10": 199902280, "AV_DR_EDK20021": 200006191, "AV_DR_EDK20023": 200006200,
    "LIBVER_BUILDREV": 19961112, "VOLUMEALL": None, "PLUTOPAK": None,
}

NAME = r"[A-Za-z_][A-Za-z_0-9]*"
LITERAL = r'"(?:\\.|[^"\\\n])*"?|' + r"'(?:\\.|[^'\\\n])*'?"
COMMENT_RE = re.compile(LITERAL + r"|/\*.*?(?:\*/|\Z)|//[^\n]*", re.S)
PUNCT = ("<<= >>= ... -> ++ -- << >> <= >= == != && || += -= *= /= %= &= |= ^=").split()
TOKEN_RE = re.compile("|".join(
    [NAME, r"(?:[0-9]|\.[0-9])(?:[eEpP][+-]|[A-Za-z0-9_.])*", LITERAL]
    + [re.escape(p) for p in PUNCT] + [r"\S"]))
EXPR_RE = re.compile(r"\s*(?:(" + NAME + r")|([0-9][A-Za-z0-9_]*)|(&&|\|\||[=!<>]=|[<>()!])|(\S))")
DECIMAL_RE = re.compile(r"([0-9]+)[uUlL]*")
DIRECTIVE_RE = re.compile(r"\s*#\s*(" + NAME + r")?(.*)")
COMPARE = {
    "<": lambda a, b: a < b, ">": lambda a, b: a > b, "<=": lambda a, b: a <= b,
    ">=": lambda a, b: a >= b, "==": lambda a, b: a == b, "!=": lambda a, b: a != b,
}
CONDITIONALS = ("if", "ifdef", "ifndef", "elif", "else", "endif")
FIXED = {}
for _bits in ("8", "16", "32"):
    for _sign in ("i", "u"):
        _long = "int" if _sign == "i" else "uint"
        for _spelling in (f"{_long}{_bits}_t", f"{_long}{_bits}", f"{_sign}{_bits}"):
            FIXED[_spelling] = f"{_sign}{_bits}"
BASIC = {"unsigned", "signed", "long", "short", "int", "char"}


class Stop(Exception):
    """Ends the run with exit 2 and this message."""


# Step 1 and 2: logical lines without comments.

def read_logical(path):
    """Text of path after step 1, and the physical line where each of its lines starts."""
    with open(path, encoding="latin-1", newline="") as f:
        raw = f.read().replace("\r", "")
    starts = []
    physical = 1
    for line in re.sub(r"\\\n", "\0", raw).split("\n"):
        starts.append(physical)
        physical += line.count("\0") + 1
    return raw.replace("\\\n", ""), starts


def strip_comments(text):
    """Step 2: a block comment becomes a space and its line feeds; a line comment goes."""
    def one(m):
        s = m.group(0)
        if s.startswith("/*"):
            return " " + "\n" * s.count("\n")
        if s.startswith("//"):
            return ""
        return s
    return COMMENT_RE.sub(one, text)


# Step 3: #if expressions.

class Expr:
    """Parser of one #if or #elif expression, binding ! then comparisons then && then ||."""

    def __init__(self, text, defines, where):
        self.defines = defines
        self.where = where
        self.toks = []
        for m in EXPR_RE.finditer(text):
            if m.group(4):
                raise Stop(f"{where}: unexpected {m.group(4)!r} in #if")
            if m.group(2) and not DECIMAL_RE.fullmatch(m.group(2)):
                raise Stop(f"{where}: not a decimal integer: {m.group(2)}")
            self.toks.append(m.group(1) or m.group(2) or m.group(3))
        if text.strip() and not self.toks:
            raise Stop(f"{where}: bad #if")
        self.pos = 0

    def peek(self):
        return self.toks[self.pos] if self.pos < len(self.toks) else None

    def take(self):
        tok = self.peek()
        if tok is None:
            raise Stop(f"{self.where}: #if expression ends early")
        self.pos += 1
        return tok

    def value(self):
        v = self.or_expr()
        if self.peek() is not None:
            raise Stop(f"{self.where}: unexpected {self.peek()!r} in #if")
        return v

    def or_expr(self):
        v = self.and_expr()
        while self.peek() == "||":
            self.take()
            w = self.and_expr()
            v = int(bool(v) or bool(w))
        return v

    def and_expr(self):
        v = self.compare()
        while self.peek() == "&&":
            self.take()
            w = self.compare()
            v = int(bool(v) and bool(w))
        return v

    def compare(self):
        v = self.unary()
        while self.peek() in COMPARE:
            op = self.take()
            v = int(COMPARE[op](v, self.unary()))
        return v

    def unary(self):
        if self.peek() == "!":
            self.take()
            return int(not self.unary())
        return self.primary()

    def primary(self):
        tok = self.take()
        if tok == "(":
            v = self.or_expr()
            if self.take() != ")":
                raise Stop(f"{self.where}: ')' expected in #if")
            return v
        if tok == "defined":
            return self.defined()
        if DECIMAL_RE.fullmatch(tok):
            return int(DECIMAL_RE.fullmatch(tok).group(1))
        if not re.fullmatch(NAME, tok):
            raise Stop(f"{self.where}: unexpected {tok!r} in #if")
        if tok not in self.defines:
            return 0
        if self.defines[tok] is None:
            raise Stop(f"{self.where}: {tok} is defined without a value")
        return self.defines[tok]

    def defined(self):
        paren = self.peek() == "("
        if paren:
            self.take()
        name = self.take()
        if not re.fullmatch(NAME, name):
            raise Stop(f"{self.where}: name expected after defined")
        if paren and self.take() != ")":
            raise Stop(f"{self.where}: ')' expected after defined")
        return int(name in self.defines)


# Step 3 and 4: directives.

def define(defines, rest):
    """#define on a kept line: a value when the body is one decimal integer."""
    m = re.match(r"\s*(" + NAME + r")(\()?(.*)", rest)
    if not m:
        return
    body = DECIMAL_RE.fullmatch(m.group(3).strip())
    defines[m.group(1)] = int(body.group(1)) if body and not m.group(2) else None


def conditional(stack, name, rest, defines, where):
    """Apply one conditional directive to the stack of [parent kept, branch taken, kept]."""
    kept = stack[-1][2] if stack else True
    if name in ("if", "ifdef", "ifndef"):
        if not kept:
            stack.append([False, True, False])
            return
        if name == "if":
            v = bool(Expr(rest, defines, where).value())
        else:
            word = rest.split()
            if not word:
                raise Stop(f"{where}: #{name} without a name")
            v = (word[0] in defines) == (name == "ifdef")
        stack.append([True, v, v])
        return
    if not stack:
        raise Stop(f"{where}: #{name} without #if")
    top = stack[-1]
    if name == "endif":
        stack.pop()
    elif name == "else":
        top[2] = top[0] and not top[1]
        top[1] = True
    elif top[0] and not top[1]:
        top[2] = bool(Expr(rest, defines, where).value())
        top[1] = top[2]
    else:
        top[2] = False


def preprocess(path):
    """Steps 1 to 4: a list of ('text', chunk) and ('dir', canonical line)."""
    text, starts = read_logical(path)
    defines = dict(PREDEFINED)
    stack = []
    items = []
    chunk = []
    for i, line in enumerate(strip_comments(text).split("\n")):
        m = DIRECTIVE_RE.fullmatch(line) if line.lstrip().startswith("#") else None
        if not m:
            if not stack or stack[-1][2]:
                chunk.append(line)
            continue
        name = m.group(1) or ""
        rest = m.group(2)
        if name in CONDITIONALS:
            conditional(stack, name, rest, defines, f"{path}:{starts[i]}")
            continue
        if stack and not stack[-1][2]:
            continue
        if name == "define":
            define(defines, rest)
        elif name == "undef" and rest.split():
            defines.pop(rest.split()[0], None)
        if name == "include":
            continue
        items.append(("text", "\n".join(chunk)))
        chunk = []
        items.append(("dir", " ".join(["#", name] + rest.split())))
    if stack:
        raise Stop(f"{path}: #if without #endif")
    items.append(("text", "\n".join(chunk)))
    return items


# Step 5 and 6: tokens and canonical lines.

def type_token(run, side):
    """A run of basic type words as a list of one token; a tree run holding long as it is."""
    if side == "tree" and "long" in run:
        return run
    if "char" in run:
        return ["i8" if "signed" in run else "u8"]
    if "short" in run:
        return ["u16" if "unsigned" in run else "i16"]
    return ["u32" if "unsigned" in run else "i32"]


def tokens(chunk, side):
    """Step 5: the tokens of a chunk with type spellings made one."""
    out = []
    run = []
    for tok in TOKEN_RE.findall(chunk):
        if tok in BASIC:
            run.append(tok)
            continue
        if run:
            out += type_token(run, side)
            run = []
        out.append(FIXED.get(tok, tok))
    if run:
        out += type_token(run, side)
    return out


def canonical(path, side):
    """Step 6: (directive line, None) or (canonical line, its tokens) for each line of path."""
    lines = []
    for kind, value in preprocess(path):
        if kind == "dir":
            lines.append((value, None))
            continue
        cur = []
        depth = 0
        for tok in tokens(value, side):
            cur.append(tok)
            depth += (tok == "(") - (tok == ")")
            if tok in (";", "{", "}") and depth <= 0:
                lines.append((" ".join(cur), cur))
                cur = []
        if cur:
            lines.append((" ".join(cur), cur))
    return lines


# Units.

def function_name(toks):
    """The name of the function a depth-0 line of these tokens opens, or None."""
    if toks[-2:] != [")", "{"]:
        return None
    depth = 0
    for i in range(len(toks) - 2, -1, -1):
        depth += (toks[i] == ")") - (toks[i] == "(")
        if depth == 0:
            if i > 0 and re.fullmatch(NAME, toks[i - 1]):
                return toks[i - 1]
            return None
    return None


def units(path, side):
    """The canonical lines of path in a dict by unit name, (file) included."""
    out = {FILE_UNIT: []}
    depth = 0
    current = None
    for line, toks in canonical(path, side):
        if toks is None:
            out[current or FILE_UNIT].append(line)
            continue
        if current is None and depth == 0:
            name = function_name(toks)
            if name is not None:
                if name in out:
                    raise Stop(f"{path}: function {name} opened twice")
                out[name] = []
                current = name
        out[current or FILE_UNIT].append(line)
        depth += toks.count("{") - toks.count("}")
        if current is not None and depth == 0:
            current = None
    return out


# Hunks and the allowlist.

def hunk_hash(unit, ref, tree):
    """The first 16 hex digits of the SHA-256 of a hunk."""
    text = unit + "\n" + "\n".join(ref) + "\n--\n" + "\n".join(tree)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def hunks(ref_units, tree_units, names):
    """(unit, hash, reference lines, tree lines) of every opcode that is not equal."""
    out = []
    for unit in sorted(set(ref_units) | set(tree_units)):
        if names is not None and unit not in names:
            continue
        a = ref_units.get(unit, [])
        b = tree_units.get(unit, [])
        matcher = difflib.SequenceMatcher(None, a, b, autojunk=False)
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag != "equal":
                out.append((unit, hunk_hash(unit, a[i1:i2], b[j1:j2]), a[i1:i2], b[j1:j2]))
    return out


def read_allowlist(root, tree):
    """The set of hashes the tree file's allowlist allows; empty when the file is missing."""
    path = os.path.join(root, ALLOW_DIR, os.path.basename(tree) + ".txt")
    if not os.path.exists(path):
        return set()
    allowed = set()
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip() or line.startswith("#"):
                continue
            words = line.split(None, 2)
            ok = len(words) == 3 and re.fullmatch(r"[0-9a-f]{16}", words[0])
            if not ok or words[1] not in REASONS:
                raise Stop(f"{path}:{n}: expected: hash, one of {', '.join(REASONS)}, citation")
            allowed.add(words[0])
    return allowed


# Rows and commands.

def read_table(root):
    """A dict from each row's tree file to the list of its other fields: reference, list."""
    rows = {}
    with open(os.path.join(root, TABLE), encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            words = line.split("#", 1)[0].split()
            if not words:
                continue
            if len(words) not in (2, 3) or words[0] in rows:
                raise Stop(f"{TABLE}:{n}: expected: tree, reference, optional list")
            rows[words[0]] = words[1:]
    return rows


def read_names(root, rel):
    """The set of unit names a list file holds, one per line."""
    with open(os.path.join(root, rel), encoding="utf-8") as f:
        return {line.strip() for line in f if line.strip()}


def compare(root, tree, row):
    """Hunks of one row, and those of them the allowlist does not allow."""
    ref = os.path.join(root, row[0])
    if not os.path.exists(ref):
        raise Stop(f"{row[0]} is missing: run sh tools/check/fetch_refs.sh")
    for rel in [tree] + row[1:]:
        if not os.path.exists(os.path.join(root, rel)):
            raise Stop(f"{rel} is missing")
    names = read_names(root, row[1]) if len(row) > 1 else None
    found = hunks(units(ref, "ref"), units(os.path.join(root, tree), "tree"), names)
    allowed = read_allowlist(root, tree)
    return found, [h for h in found if h[1] not in allowed]


def show(root, files, zero):
    """Print the hunks of each file that are not allowed; 1 with zero and one of them, else 0."""
    rows = read_table(root)
    rels = [f if f in rows else os.path.relpath(os.path.abspath(f), root).replace(os.sep, "/")
            for f in files]
    for f, rel in zip(files, rels):
        if rel not in rows:
            raise Stop(f"{f} is not a row of {TABLE}")
    status = 0
    for rel in rels:
        found, bad = compare(root, rel, rows[rel])
        for unit, digest, ref, tree in bad:
            print(f"{rel} {unit} {digest}")
            for line in ref:
                print(f"- {line}")
            for line in tree:
                print(f"+ {line}")
        print(f"{rel}: {len(bad)} not allowed, {len(found) - len(bad)} allowed")
        if zero and bad:
            status = 1
    return status


def counts(root):
    """A dict from each row's tree file to its count of hunks not allowed."""
    rows = read_table(root)
    return {tree: len(compare(root, tree, row)[1]) for tree, row in rows.items()}


def do_count(root):
    """--count: count every row, then write the counts, an empty line between two of them."""
    # git's merge takes changes of two neighbouring lines as one conflict; with a line between
    # them it merges both.
    text = json.dumps(counts(root), indent=1, sort_keys=True).replace(",\n", ",\n\n") + "\n"
    with open(os.path.join(root, COUNTS), "w", encoding="utf-8") as f:
        f.write(text)
    return 0


def do_check(root):
    """--check: 1 when a row's count is not the committed one, or a committed count has no row,
    else 0."""
    path = os.path.join(root, COUNTS)
    committed = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            committed = json.load(f)
    status = 0
    rows = read_table(root)
    for tree in sorted(set(committed) - set(rows)):
        print(f"{tree}: committed {committed[tree]}, no row of {TABLE}")
        status = 1
    for tree, n in counts(root).items():
        if committed.get(tree) != n:
            print(f"{tree}: {n} not allowed, committed {committed.get(tree, 'none')}")
            status = 1
    if status == 0:
        print(f"converge.py: the counts of {COUNTS} hold")
    return status


def do_all(root):
    """--all: 0 only when every row's count is 0."""
    status = 0
    for tree, n in counts(root).items():
        print(f"{tree}: {n} not allowed")
        if n != 0:
            status = 1
    return status


# Self-test.

REF_TEXT = """int a;
long b;
#if (APPVER_DN3DREV >= AV_DR_DN3D15)
int first;
#else
int second;
#endif
#ifdef WW2
int ww2;
#endif
void f(long x) {
    x = 1;
}
void g(void) {
    b = 2;
}
"""

TREE_TEXT = """int  a;   // tree comment
int32_t b;
#if (APPVER_DN3DREV >= AV_DR_DN3D15)
int first;
#else
int other;
#endif
#ifdef WW2
int nothing;
#endif
void g(void)
{
    b = /* inline */ 2;
}
void f(int32_t x) {
    x =
        1;
}
"""


def write(root, rel, text):
    """Write text to the file rel under root, making its directories."""
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="latin-1") as f:
        f.write(text)


def run(root, *args):
    """Exit status of main on root, its output swallowed."""
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return main(list(args), root)


def expect(what, got, want):
    """Raise AssertionError, which fails the self-test, unless got equals want."""
    if got != want:
        raise AssertionError(f"self-test: {what}: got {got}, want {want}")


def self_test_in(root):
    """The cases of the issue on a table, reference and tree file of its own under root."""
    write(root, TABLE, "t.c ref/T.C  # row\n")
    write(root, "ref/T.C", REF_TEXT)
    write(root, "t.c", TREE_TEXT)
    allow = os.path.join(ALLOW_DIR, "t.c.txt")

    # White space, line breaks, comments, long against int32_t, #if, moved function: no hunk.
    expect("same text", counts(root), {"t.c": 0})
    expect("--zero on no hunk", run(root, "--zero", "t.c"), 0)

    # A changed statement is one hunk; its hash on the allowlist allows it.
    write(root, "t.c", TREE_TEXT.replace("x =\n", "x = 2 +"))
    found, _ = compare(root, "t.c", read_table(root)["t.c"])
    expect("changed statement", [(h[0], h[2], h[3]) for h in found],
           [("f", ["x = 1 ;"], ["x = 2 + 1 ;"])])
    expect("--zero on a hunk", run(root, "--zero", "t.c"), 1)
    expect("--zero after the file", run(root, "t.c", "--zero"), 1)
    write(root, allow, f"# comment\n\n{found[0][1]} bug EXE 1.5 0x10000\n")
    expect("--zero on an allowed hunk", run(root, "--zero", "t.c"), 0)
    expect("count of an allowed hunk", counts(root), {"t.c": 0})
    write(root, allow, f"{found[0][1]} style EXE 1.5 0x10000\n")
    expect("sixth reason", run(root, "t.c"), 2)
    os.remove(os.path.join(root, allow))

    # long in the tree against long in the reference is one hunk.
    write(root, "t.c", TREE_TEXT.replace("int32_t b", "long b"))
    expect("long in the tree", counts(root), {"t.c": 1})

    # The #else branch and the WW2 block are not compared; the first branch is.
    write(root, "t.c", TREE_TEXT.replace("int first", "int changed"))
    expect("first branch", counts(root), {"t.c": 1})

    # With a list, a unit it does not name is not counted.
    write(root, TABLE, "t.c ref/T.C names.txt\n")
    write(root, "names.txt", "g\n")
    write(root, "t.c", TREE_TEXT.replace("x =\n", "x = 2 +"))
    expect("unit not listed", counts(root), {"t.c": 0})
    write(root, "names.txt", "f\n")
    expect("unit listed", counts(root), {"t.c": 1})

    # --check: equal passes, one higher and one lower fail; --all fails while a count is not 0.
    expect("--count", run(root, "--count"), 0)
    expect("--check on the committed count", run(root, "--check"), 0)
    expect("--all on a count of 1", run(root, "--all"), 1)
    write(root, "t.c", TREE_TEXT.replace("x =\n", "x = 2 +").replace("b = ", "b = 3 +"))
    write(root, "names.txt", "f\ng\n")
    expect("--check one higher", run(root, "--check"), 1)
    write(root, "t.c", TREE_TEXT)
    expect("--check one lower", run(root, "--check"), 1)
    expect("--all on 0", run(root, "--all"), 0)

    # --check fails on a count of converge.json whose file is no row of converge.txt.
    expect("--count before a count without its row", run(root, "--count"), 0)
    with open(os.path.join(root, COUNTS), encoding="utf-8") as f:
        kept = f.read()
    write(root, COUNTS, kept.replace('{\n', '{\n "gone.c": 0,\n\n', 1))
    expect("--check on a count without its row", run(root, "--check"), 1)
    write(root, COUNTS, kept)
    expect("--check without that count", run(root, "--check"), 0)


def self_test_late(root):
    """Cases after self_test_in: braces in literals, the empty line --count writes and a --count
    that ends with exit 2."""
    # A brace inside a string literal does not move a statement into another unit.
    write(root, TABLE, "t.c ref/T.C\n")
    function = 'void f(void) {\n    s = " { ";\n}\n'
    write(root, "ref/T.C", function + "int z;\n")
    write(root, "t.c", "int z;\n" + function)
    expect("brace in a literal", counts(root), {"t.c": 0})

    # --count writes an empty line between two counts.
    write(root, TABLE, "t.c ref/T.C\nu.c ref/T.C\n")
    write(root, "u.c", "int z;\n")
    expect("--count of two rows", run(root, "--count"), 0)
    with open(os.path.join(root, COUNTS), encoding="utf-8") as f:
        expect("converge.json of two rows", f.read(), '{\n "t.c": 0,\n\n "u.c": 1\n}\n')
    write(root, TABLE, "t.c ref/T.C\n")

    # A --count that ends with exit 2 leaves converge.json as it was.
    write(root, COUNTS, "kept\n")
    os.remove(os.path.join(root, "ref/T.C"))
    expect("--count without its reference", run(root, "--count"), 2)
    with open(os.path.join(root, COUNTS), encoding="utf-8") as f:
        expect("converge.json after exit 2", f.read(), "kept\n")


def self_test():
    """Run the cases in a temporary directory; 0, or an AssertionError."""
    tmp = tempfile.mkdtemp(prefix="converge-test-")
    try:
        self_test_in(tmp)
        self_test_late(tmp)
    finally:
        shutil.rmtree(tmp)
    print("converge.py: self-test passed")
    return 0


def main(argv, root=ROOT):
    """The exit status of the command argv on the tree at root."""
    try:
        if argv == ["--self-test"]:
            return self_test()
        if argv in (["--count"], ["--check"], ["--all"]):
            return {"--count": do_count, "--check": do_check, "--all": do_all}[argv[0]](root)
        zero = "--zero" in argv
        files = [a for a in argv if a != "--zero"]
        if not files or any(f.startswith("--") for f in files):
            print(__doc__.strip().splitlines()[-1], file=sys.stderr)
            return 2
        return show(root, files, zero)
    except Stop as e:
        print(f"converge.py: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
