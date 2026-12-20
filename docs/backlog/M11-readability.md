# M11 Readability

Exit test: `sh -c 'python3 tools/check/style.py --all && python3 tools/check/baseline.py --zero && ctest --test-dir build -L "retail|retail14|retail13|replay|own|shareware" --output-on-failure && ctest --test-dir build-clang -L "retail|retail14|retail13|replay|own|shareware" --output-on-failure'`

The original files follow sections 7 to 11 of AGENTS.md: project types, no function over 70 lines,
names under 30 characters, no warning, no `goto`, layers kept. Every trace is still equal.

This comes last among the code milestones because a file is refactored only after it has converged
and has its 1.3D and 1.4 branches. A refactor may change only lines the corpus runs; M11-05 decides
how much of each file that is, and with it the size of this milestone.

## M11-01 Style checker

- Kind: non-simulation
- Depends: M1-15
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/check/style.py --self-test && python3 tools/check/style.py --check'`
- Runs on: any

`tools/check/style.py` counts, per file and per rule, what a script can see of AGENTS.md sections
8 and 9. Like `baseline.py` (M1-15) it stores no count: a commit is measured against its base, a
count may not rise, and a new file starts at 0. It comes before the first new C file (M1-06) so
that new code is checked from its first line. The original files reach 0 in this milestone.
Function length is not here: `baseline.py` counts it.

**Files.** The files git tracks, by name: C is `*.c` and `*.h`, Python is `*.py`, shell is
`*.sh`, CMake is `CMakeLists.txt` and `*.cmake`. Every other file is left out. A C file is read
as Latin-1, the others as UTF-8 with `errors='replace'`. Every carriage return is deleted. A
tracked file that is not on disk is skipped.

**One rule for every kind.** `column`: the lines of more than 100 characters, each tab first
widened to the next multiple of 4 (`str.expandtabs(4)`).

**One rule for Python and shell.** `name`: in Python the lines that match
`^ *(def|class) +[A-Za-z_0-9]{30,}`, in shell the lines that match
`^ *[A-Za-z_][A-Za-z_0-9]{29,} *\(\)`.

**C text.** The six C rules read tokens, made in this order:

1. A `/* */` comment becomes one space, a `//` comment ends at the end of its line. Neither
   starts inside a string or character literal. A literal ends at its closing quote or at the
   end of the line, and a backslash takes the next character with it. The literal is dropped
   whole.
2. A line whose first character that is not white space is `#` is dropped, and so is every line
   that follows a dropped line ending with a backslash. Conditionals are not resolved: every
   branch is read.
3. A token is a name (`[A-Za-z_][A-Za-z_0-9]*`), a number (`[0-9][A-Za-z_0-9.]*`) or any other
   single character that is not white space.

A function opens at a `{` at brace depth 0 whose previous token is `)`, when the token before
the `(` matching that `)` is a name. That name is the function's, the tokens between that `(`
and `)` are its parameters, and its body runs to the `}` that brings the depth back to 0.

**Six rules for C.**

- `name`: the functions whose name has 30 characters or more.
- `brace`: each `if`, `for` or `while` whose next token is not `(`, whose `(` has no matching
  `)`, or whose matching `)` is not followed by `{`; each `else` followed by neither `{` nor `if`; each `do` not followed by `{`. A
  `while` that directly follows the `}` closing a block opened by `do {` ends that statement and
  is not counted.
- `goto`: the tokens `goto`.
- `recursion`: the functions whose body holds their own name directly followed by `(`.
- `type`: the tokens `int`, `long`, `short`, `unsigned`, `signed`, `float`, `double`, `bool`,
  `_Bool`, `int8_t`, `uint8_t`, `int16_t`, `uint16_t`, `int32_t`, `uint32_t`, `int64_t`,
  `uint64_t`, `size_t`, `ssize_t`, `ptrdiff_t`, `intptr_t`, `uintptr_t`. The tokens of a
  `typedef` statement that reaches its `;` before any `{` are not counted: that is how the
  project's own types are made.
- `boolparam`: the parameters of functions, split at the commas outside parentheses, that hold
  `b32`, `bool` or `_Bool`.

**Allowance.** Some counts cannot be 0: libc and SDL require `int` in places. Rows of
`tools/check/style-allow.txt` are `FILE RULE COUNT REASON`, the reason being the rest of the
line and not empty. A missing file is empty, and a line that is empty or starts with `#` is
skipped; so is one of white space only. Of two rows for one file and rule the later counts.
`--print` does not read the file. This issue commits no such file.

**Commands.**

- `--print`: one line `FILE RULE N` for each count that is not 0, sorted by file, the rules in
  the order `column name brace goto recursion type boolparam`; then one line `total RULE N` for
  each of the seven rules. Exit 0.
- `--check [BASE]`: `BASE` defaults to the merge base with `origin/master`. Its files are read
  from git (`git ls-tree -r`, `git show`), no worktree is made. The other side is the files git
  tracks, as they are on disk. A count fails when it is higher than both its count in `BASE`
  and its allowance; a file `BASE` does not have counts from 0 there. For each failing count
  one line `FILE RULE N was M`, M being the larger of the two, and exit 1. Otherwise
  `style: not worse than` and the commit of `BASE`, exit 0.
- `--all`: one line `FILE RULE N` for each count above its allowance, exit 1 when there is one.
- `--self-test`.
- Exit 2 with one line on stderr: a usage error, a `BASE` that is no commit, a current directory
  outside a git checkout, any other git command that fails, a row of the allowance file that has not its four parts, names an
  unknown rule or has a count that is not a decimal number.
- Before any other git command the tool removes from its environment every variable that
  `git rev-parse --local-env-vars` lists: git exports them to hooks, and a git command that
  inherits them works on the repository they name (M1-18).
- Python standard library only.

**Expected.** In the tree of commit `fb74e36`: 164 C files, 21 Python, 12 shell, 1 CMake, 1452
functions, and these totals. They come from a throwaway script that follows the rules above. A
tool that prints other numbers there has a defect, or this text has: report the first file that
differs, do not adjust.

| Rule | Total | `Game/src/actors.c` | `Game/src/game.c` | `Engine/src/engine.c` | `Game/src/scriplib.c` |
|---|---|---|---|---|---|
| `column` | 1227 | 91 | 217 | 286 | 3 |
| `name` | 24 | 0 | 2 | 0 | 0 |
| `brace` | 4616 | 609 | 842 | 1026 | 31 |
| `goto` | 164 | 101 | 17 | 10 | 0 |
| `recursion` | 20 | 0 | 0 | 0 | 3 |
| `type` | 9245 | 146 | 496 | 1035 | 33 |
| `boolparam` | 2 | 0 | 0 | 0 | 2 |

`tools/trace/test_tracelib.py` has 14 of the 24 names.

**Tested by `--self-test`**, on text of its own and in a temporary git repository of its own:

- `column`: a line of 100 characters is not counted, one of 101 is; a line of 24 tabs and 5
  characters is counted;
- `name`: a Python `def` with a name of 29 characters is not counted, one of 30 is; a shell
  function with a name of 30 is; a C function with a name of 30 is;
- `brace`: `if (a) b;` counts 1 and `if (a) { b; }` counts 0; `else b;` counts 1 and
  `else if (a) { b; }` counts 0; `do { b; } while (a);` counts 0; `while (a);` counts 1;
- `goto`: one `goto` counts 1; the word in a comment and in a string counts 0;
- `recursion`: a function that calls itself counts 1, one that calls another counts 0;
- `type`: `int x;` counts 1, `unsigned long y;` counts 2, `i32 z;` counts 0,
  `typedef int32_t i32;` counts 0, `typedef struct { int a; } s;` counts 1;
- `boolparam`: `void f(b32 on) { }` counts 1, `void f(i32 n) { }` counts 0;
- a line `#define X if (a) goto b` counts nothing;
- `--check`: a commit that adds a counted line to a file fails; one that removes one passes; a
  new file with a count fails; a new file with none passes; with an allowance row of that
  count the new file passes, and with one more than the row allows it fails;
- `--all` exits 1 while a count is above its allowance and 0 when none is;
- an allowance row that names an unknown rule exits 2;
- with `GIT_DIR` and `GIT_INDEX_FILE` naming a second repository, `--check` run as a child
  process gives the same result, and `HEAD` and `git status` of that repository are as before.
  The tool writes nothing through git, so only the first half of this case can be broken in
  the tool; the second half guards the self-test's own git commands.

Not here: the `clang-format` rule (M11-04), the two new options of `baseline.py` (M11-10), names
other than function names (M11-02).

Its review found rules that miss a violation or count what is none: M11-11.

## M11-02 Rename table

- Kind: non-simulation
- Depends: M11-01
- Traces: unchanged
- Acceptance: `python3 tools/check/renames.py --self-test`
- Runs on: any

`docs/renames.tsv`: old name, new name, file. `tools/check/renames.py` exits 1 when an old name is
still defined in the tree, a new name is 30 characters or longer, or two old names map to one new
name in the same scope. Names the game reads as data (CON keywords, config keys, file names,
switches) are listed in `tools/check/data-names.txt` and may not be renamed.

## M11-03 Project type names

- Kind: rename
- Depends: M1-14, M3-14, M3-15, M3-16, M3-17, M3-18, M3-19, M3-20, M3-21, M5-11, M11-01
- Traces: unchanged
- Acceptance: `sh tools/check/bincmp.sh origin/master HEAD`
- Runs on: any

`int32_t` becomes `i32` and so on, in every converged file, with `Platform/src/plat_types.h`. Spelling
only: a change of width is not part of this issue. The convergence check already ignores type
spelling.

## M11-04 clang-format

- Kind: rename
- Depends: M11-03
- Traces: unchanged
- Acceptance: `sh -c 'sh tools/check/bincmp.sh origin/master HEAD && python3 tools/check/converge.py --check'`
- Runs on: any

Add `.clang-format` (100 columns, 4 spaces, braces as section 9) and format every original file,
one commit per directory. `converge.py` compares after formatting both sides.
`tools/check/style.py` (M11-01) gains the rule `format`: 1 for a C file that
`clang-format --dry-run -Werror` refuses.

## M11-05 Demos that reach the rest of the simulation code

- Kind: non-simulation
- Depends: M3-02, M1-13, M8-07
- Traces: unchanged
- Acceptance: `python3 tools/check/covered.py --report tools/check/coverage.json --check`
- Runs on: data

`covered.py --report` writes, per simulation file, the executable lines no equal corpus line runs.
Add demo scripts (all versions) that reach them, each with its DOS trace; a new demo that diverges
is a bug to fix first, in its own pull request. Lines no input can reach go into
`tools/check/unreachable.txt` with the condition that cannot hold and its citation; a refactor may
not touch a listed line. `--check` passes when every executable line is covered or listed. File
this issue once per file if one pull request is too large.

Known since M3-03 (2026-12-13): no corpus line runs the statement of `movefallers` that M3-05
restores, `s->xvel = (32+TRAND&63);`. M3-03, under "Not here", names the sprites of the 1.5
maps that its drafting agent found able to reach it and what each needs; none was tried.

## M11-06 Split one long function (filed once per function)

- Kind: refactor
- Depends: M11-04, M11-05, M11-10
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/check/baseline.py --fell long_functions origin/master && python3 tools/check/covered.py origin/master HEAD && ctest --test-dir build -L "retail|retail14|retail13|replay|own" --output-on-failure && ctest --test-dir build-clang -L "retail|retail14|retail13|replay|own" --output-on-failure'`
- Runs on: data

One function of the list `baseline.py --print` gives per pull request, largest first (`moveeffectors`,
`processinput`, `spawn`, `parsecommand`, `drawrooms`). Cut it along its own `case` labels and
blocks into `static` functions of at most 70 lines; statements keep their order; a `goto` goes when
its function is split. Citations of the 2003 source stay findable: each new function names the
original function and line range in its comment.

## M11-07 Rename one file's names (filed once per file)

- Kind: rename
- Depends: M11-02, M11-06
- Traces: unchanged
- Acceptance: `sh -c 'sh tools/check/bincmp.sh origin/master HEAD && python3 tools/check/renames.py'`
- Runs on: any

`snake_case`, units last, under 30 characters, every old name entered in `docs/renames.tsv`. Names
on `tools/check/data-names.txt` stay.

## M11-08 One file to zero warnings (filed once per file)

- Kind: refactor
- Depends: M11-06
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/check/baseline.py --fell warnings origin/master && python3 tools/check/covered.py origin/master HEAD && ctest --test-dir build -L "retail|retail14|retail13|replay|own" --output-on-failure && ctest --test-dir build-clang -L "retail|retail14|retail13|replay|own" --output-on-failure'`
- Runs on: data

`-Wall -Wextra -Wpedantic -Wconversion` on one original file until its count is 0, then the file
joins the `-Werror` list. A cast states what the EXE does: where Watcom truncates or
sign-extends, cite the instruction. Plain `char` data becomes `u8`.

## M11-09 Visibility and layers

- Kind: refactor
- Depends: M2-11, M11-07
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/check/layers.py --strict && python3 tools/check/covered.py origin/master HEAD && ctest --test-dir build -L "retail|retail14|retail13|replay|own" --output-on-failure'`
- Runs on: data

Every function and variable no other file uses becomes `static`. `layers.py --strict`: the engine
includes no game header, the game reaches the platform only through `plat.h`, `Net/` includes no
game header but the input record's. Where a layer is crossed today, list the crossings in the pull
request and move one declaration per commit.

## M11-10 baseline.py: --fell and --zero

- Kind: non-simulation
- Depends: M1-20
- Traces: unchanged
- Acceptance: `sh -c 'mkdir -p build && python3 tools/check/baseline.py --self-test > build/baseline-selftest.out && test "$(grep -c -E "^self-test --fell " build/baseline-selftest.out)" -eq 9 && test "$(grep -c -E "^self-test --zero, " build/baseline-selftest.out)" -eq 3 && test "$(grep -c -E "^self-test usage, " build/baseline-selftest.out)" -eq 3'`
- Runs on: any

`tools/check/baseline.py` gains two options. M11-06 and M11-08 call the first in their
acceptance commands (`--fell long_functions origin/master`, `--fell warnings origin/master`),
the exit test of this milestone the second.

**What the tree has**, at `c4e0999`: the usage line `Usage: baseline.py --print | --check
[BASE] | --self-test`. `--print` ends with `total warnings N` and `total long functions N`,
the sums over the files of `Engine/src/` and `Game/src/` that `build/compile_commands.json`
compiles. `--check [BASE]` measures a worktree of BASE with the compile lines of the working
tree (`measure_base`), compares file by file, and removes that worktree. An argument list
the tool does not know prints the usage line on stderr and exits 1.

**The change**, in `tools/check/baseline.py` alone:

- The usage line becomes `Usage: baseline.py --print | --check [BASE] | --fell COUNT BASE |
  --zero | --self-test`, in one line of the docstring.
- `--fell COUNT BASE`. COUNT is `warnings` or `long_functions`. NOW is the total of the
  working tree as `--print` gives it. WAS is the sum over the same files in commit BASE,
  measured as `--check` measures its base; a file BASE does not have counts 0 there. It
  prints one line, `baseline: total warnings WAS -> NOW since BASE` or `baseline: total long
  functions WAS -> NOW since BASE`, with BASE as it was given, after the lines `--check`
  prints for a file of the base measured with its own flags. Exit 0 when NOW is lower than
  WAS, 1 when it is equal or higher. The worktree of BASE is removed as `--check` removes
  it. What `do_check` does to measure a base becomes a function both options call;
  `--check` prints and returns what it does today.
- `--zero`. Measures the working tree as `--print` does, prints the two total lines of
  `--print` and no other, and exits 0 when both totals are 0, else 1.
- Usage errors: `--fell` with a COUNT of another name, or with other than two arguments after
  it; `--zero` with an argument. Each prints on stderr what the tool prints there today for
  an argument list it does not know, its docstring, which holds the usage line; nothing on
  stdout; exit 1. The exit status does not tell a usage error from a count that did not
  fall; the printed line does, and the cases below hold it.
- A file that does not compile, a BASE git does not know: as `--check` has them today.
- The docstring says what each option compares and its limit: the totals are over the files
  the working tree builds, so a file that BASE builds and the tree does not is counted on
  neither side, and deleting a file is no fall.

**The cases of `--self-test`.** The lines it prints today stay as they are, in their order:
13 lines of cases, then `self-test passed`. Fifteen lines of cases come before that last
line, each `self-test NAME: ` followed by what was got and what was wanted. Whether they run
in the repository the self-test has or in one of their own is the author's. A `--fell` case
holds the exit status and both totals of the printed line; a `--zero` case the exit status
and both total lines; a usage case the exit status, the usage line among the lines of
stderr and an empty stdout.

| NAME | The tree against its base | Exit |
|---|---|---|
| `--fell warnings, one removed` | one warning fewer | 0 |
| `--fell warnings, equal` | the base itself | 1 |
| `--fell warnings, one added` | one warning more | 1 |
| `--fell warnings, one removed and one added` | in two files | 1 |
| `--fell warnings, two removed and one added` | in two files | 0 |
| `--fell warnings, a long function removed` | no warning removed | 1 |
| `--fell long_functions, one removed` | a function of 71 lines cut to 70 | 0 |
| `--fell long_functions, equal` | the base itself | 1 |
| `--fell long_functions, a warning removed` | no long function removed | 1 |
| `usage, --fell with another count` | `--fell errors BASE` | 1 |
| `usage, --fell without BASE` | `--fell warnings` | 1 |
| `usage, --zero with an argument` | `--zero x` | 1 |
| `--zero, one warning` | no long function | 1 |
| `--zero, one long function` | no warning | 1 |
| `--zero, none` | neither | 0 |

**Tested by the acceptance command**, each a single change of the new code that must fail
`--self-test`, the first part of the command. Nobody has made this change yet: each line
below is to be seen by the author and by the review, and one that survives is reported.

- The comparison of `--fell` as lower or equal: the two cases `equal` fail.
- `--fell` judging file by file, exit 0 as soon as one file fell: `one removed and one added`
  fails. Exit 1 as soon as one file rose: `two removed and one added` fails.
- `long_functions` reading the warnings, or `warnings` the long functions: `a long function
  removed` and `a warning removed` fail.
- The two totals of the printed line in the other order: each `--fell` case whose totals
  differ fails.
- `--zero` judging one total alone: `one warning` or `one long function` fails.
- A COUNT of another name taken for `warnings`: `usage, --fell with another count` fails.

The three counts of the command hold that the fifteen lines are printed: before the change
no line of the self-test starts with `self-test --fell `.

**Not tested by it:** the two options on the real tree, which takes minutes of compiling
(M11-06, M11-08 and the exit test run them there). A BASE git does not know. A file that does
not compile. The words of the docstring.

**Not here:** the commands of M11-06 and M11-08. `--check` and `--print`: what they print and
return does not change, and the 13 lines of today hold that.

**By the coordinator**, 2026-12-13, on `46a371c`, whose `baseline.py` has the bytes of
`c4e0999`: the command exits 1 in 2 seconds. `--self-test` passes and prints its 14 lines;
the first count finds 0 lines for 9.

Changed after its author stopped, 2026-12-13 (no pull request yet; a local commit `e0bca09`):

- The command as first filed counted `^self-test --zero ` with a space, and the names of the
  table have a comma there: the count was 0 for 3 with the change made. The coordinator's
  mistake; the pattern is `^self-test --zero, ` now. The author's run of the command as
  first filed on its change: exit 1 in 4 seconds, 9 lines of `--fell`, 3 of `usage, `, each
  case as wanted, `self-test passed`.
- "The usage line on stderr" was said of a tool that prints its whole docstring there. The
  text above now says so; nothing of that behaviour changes.

Seen by its review, left as it is (pull request 207, accepted on the first round, merged as
`0c54877`):

- One change the review made beyond the list survives: without the removal of the worktree
  of BASE in `measure_commit` the command exits 0 and 21 `baseline-*` directories stay in
  `TMPDIR`. "The worktree of BASE is removed as `--check` removes it" is a sentence of this
  text and no line of "Tested by the acceptance command"; the lines are those `--check`
  had, moved. No test holds that removal, for `--check` either.
- The self-test prints the three `--zero` cases before the three usage cases; the table
  above has them the other way and states no order.
- The comment of `FELL_CASES` calls its fifth field the line wanted after `baseline: `; the
  code adds ` since HEAD` after it. The older comment above `SELF_TEST_CMAKE` and the
  docstring of `first_commit` speak of the self-test's first repository; the second uses
  the same CMake text and has no `inc_a` and no `loud` directory. Notes of the review.
- "Minutes of compiling" for the two options on the real tree: the review saw 29 seconds
  for `--zero` from a tree with no `build/` and 3 for `--fell warnings`; the author 22 and
  3.
- Run by nobody: a signal sent to `--fell` while the worktree of BASE exists; `--fell` on
  the real tree with totals that differ.
- `tools/trace/status.py`, which every test of the labels `replay` and `own` runs, imports
  `drop_git_variables` from `baseline.py`: a trace test reads the file this issue changes.
  The review judged row 2 by runs for that reason: in `build`, 120 of 120 and 10 of 10 on
  base and on head, 120 of 120 and 12 of 12 in the merged tree of `b0c51e1`; in
  `build-clang` each test with the same result on base and head. SKEPTIC.md now says that
  an import counts.
- The coordinator's run of the command on `0c54877`: exit 0 in 4 seconds, 29 lines, the
  last `self-test passed`; nothing left in its `TMPDIR`.

## M11-11 style.py: cycles of calls, unbalanced braces

- Kind: non-simulation
- Depends: M11-01
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/check/style.py --self-test && python3 tools/check/style.py --check'`
- Runs on: any

The review of M11-01 accepted the tool as its issue describes it, and showed where the rules of
that issue miss a plain violation or count what is none. This issue changes four rules and adds
one. The text of M11-01 holds for everything else.

- `balance`, a new C rule, last in the order of the rules: 1 for a file whose brace depth falls
  below 0 or does not end at 0. After such a place the tool finds no function, and `name`,
  `recursion` and `boolparam` count short without a sign. Two `#if` branches that each open the
  same function are enough.
- `recursion`: the functions that lie on a cycle of calls among the functions of their file. A
  function calls another one when its body holds the other's name, directly followed by `(` and
  not directly preceded by `.` or by `->` (the tokens `-` and `>`): `p->f()` calls a member. A
  function that calls itself is a cycle of one. A cycle that passes through another file is not
  seen. Where two functions of a file have one name, a call to that name reaches both.
- `boolparam`: a parameter that also holds `*` is not counted. A pointer to a flag is no flag.
- `type`: `intmax_t` and `uintmax_t` join the list.
- `--check` counts both sides with the tool of the working tree, so this change passes its own
  `--check`.

**Expected.** In the tree of commit `e762deb`: 164 C files, 22 Python, 12 shell, 1 CMake, 1452
functions. Totals: `column` 1227, `name` 24, `brace` 4616, `goto` 164, `recursion` 25, `type`
9249, `boolparam` 1, `balance` 0. `recursion` is 4 in `Game/src/game.c`
(`allowtimetocorrecterrorswhenquitting`, `dobonus`, `gameexit`, `getpackets`), 4 in
`Game/src/gamedef.c` (`loadefs`, `parse`, `parsecommand`, `parseifelse`) and 3 in
`Game/src/scriplib.c`; `boolparam` is 1 in `Game/src/scriplib.c`. The numbers come from a
throwaway script that follows the rules above. A tool that prints other numbers there has a
defect, or this text has: report the first file that differs, do not adjust.

**Tested by `--self-test`.** The cases of M11-01 stay, with the same results. New cases:

- `balance`: a file that is one `}` counts 1; `} {` counts 1, the only case where the depth
  falls below 0 and still ends at 0; `void f(void) {` counts 1; `void f(void) { }` counts 0;
- `recursion`: `void f(void) { g(); } void g(void) { f(); }` counts 2;
  `void f(void) { g(); } void g(void) { }` counts 0; `void f(void) { p->f(); }` counts 0;
  `void f(void) { s.f(); }` counts 0;
- `boolparam`: `void f(b32 *ok) { }` counts 0;
- `type`: `uintmax_t x;` counts 1.

Not here: a tracked symbolic link (the tree has none), `async def` and a `def` indented with a
tab in Python, a file that cannot be read.

Not tested, as its review showed: `intmax_t`, two functions of one name, the place of `balance`
in the order of the rules, and a cycle of more than two functions. `a-- > f()` reads as a member
call.

## M11-12 dostrace.py: a hang-up leaves nothing

- Kind: non-simulation
- Depends: M3-08
- Traces: unchanged
- Acceptance: `sh -c 'mkdir -p build && sh tools/oracle/selftest.sh > build/selftest.out && grep -q -x "selftest: a run stopped by HUP left nothing" build/selftest.out'`
- Runs on: data

`tools/oracle/dostrace.py` copies the install, the CD image and the boot floppy into a
temporary directory and starts the emulator. In `main` it sets a handler for `SIGTERM` alone.
A `SIGHUP` kills it where it stands: the directory stays, and the emulator stays too unless
the signal reached it as well.

Measured by the coordinator, 2026-12-13, on `48a1fbe`, Python 3.14.10: `dostrace.py --version
1.5 --map E1L1.MAP --demo DEMO1.DMO --tics 100000 --timeout 150`, started in a session of its
own with a `TMPDIR` of its own; the signal sent 8 seconds after a file `ram` was in its
directory (the emulator makes that file); then up to 40 seconds for the tool to end.

| Signal, sent to | The tool | Left in `TMPDIR` | The emulator |
|---|---|---|---|
| TERM, the tool alone | exits 1 | nothing | gone |
| INT, the tool alone | dies of the signal | nothing | gone |
| HUP, the tool alone | dies of the signal | `dn3d-oracle-*`, 746413721 bytes | still runs |
| HUP, its process group | dies of the signal | `dn3d-oracle-*`, 746413721 bytes | gone |

No run wrote a trace. The review of pull request 199 saw the fourth row through
`tools/trace/script.py 1.5 --oracle`, which starts the tool in its own process group and with
its own `TMPDIR`: 713 MB of the install left. Started by `sh` as `cmd &`, a Python program has
`SIGINT` ignored (`signal.getsignal(signal.SIGINT)` gives `SIG_IGN` there, measured the same
day): the second row holds for a tool that was not started that way.

The change, and nothing else:

- `tools/oracle/dostrace.py`: `SIGHUP` gets the handler `SIGTERM` has. Its docstring says
  after which signals the directory is deleted and the emulator stopped. It claims nothing
  for `SIGKILL`, and nothing for `SIGINT` where the tool was started with it ignored.
- `tools/oracle/selftest.sh`: once its two runs are judged, a third run, alone, with a
  `TMPDIR` of its own under the script's temporary directory, an output directory of its own
  beside the two, `--tics 100000` and `--timeout 300`. The script waits, 240 seconds at
  most, until a file `ram` is in a directory of that `TMPDIR`, sends `HUP` to the process of
  the tool alone, and waits for it. It fails, with `selftest: FAIL:` and what it saw, when
  the file did not come in time, when the status of the tool is 0, when that `TMPDIR` is not
  empty, when a process is left whose command line names that `TMPDIR` (the emulator's does:
  its files are there), or when the run wrote a trace. It kills such a process before it
  fails, and the tool where the file did not come. When all hold it prints `selftest: a run
  stopped by HUP left nothing`, then its last line, which stays as it is. The head comment
  of the script says what the third run is. No more than two emulators run at once.

Tested by the acceptance command, each a case: after a hang-up sent to the tool alone while
the emulator runs, the status of the tool is not 0; its `TMPDIR` is empty; no process names
that `TMPDIR`; no trace is written.

Not tested by it: `SIGTERM` and `SIGINT` (the table above; the change leaves their code as
it is); a signal to the process group; a signal before the emulator starts or while the
directory is deleted; a second signal; `script.py` and `regen.py`, which start the tool;
the two runs of the script stopped by a signal to the script. Added after the first review:
a signal once the directory is deleted, while the trace is written and Python ends; a signal
to the script during its third run (read by the review: the script's directory goes, the
tool and its emulator stay for at most the 300 seconds of `--timeout`); a tool that has
ended before the script sends `HUP` (read by the review: `kill` fails under `set -e` and
the script ends on the shell's message, without `selftest: FAIL:`).

The pull request shows the script with its third run on the tool as `48a1fbe` has it, failing
on the directory that is left, then passing with the change; the first of its commits adds
the third run alone. It names the kind of each file: both are tools, no file the port is
built from or reads changes, and `sh tools/oracle/selftest.sh` is the test of the tool the
protocol asks for.

Settled from what its author raised (pull request 203):

- The script sends the signal as soon as the file `ram` is there, about a second after the
  tool starts; the table above was measured 8 seconds after it. Both are moments at which
  the emulator runs.
- The docstring names `SIGTERM` and `SIGHUP` as handled once the directory is made, `SIGINT`
  where it is not ignored, and the moments it does not speak for: while the directory is
  made or deleted, while the emulator is started or stopped, a second signal, and from the
  end of the deletion on, while the trace is written and Python ends (added after the first
  review, below).
- The case "no process names that `TMPDIR`" is broken so that the two first runs still end:
  the kill of the emulator in `run` is skipped only while a `SystemExit` is handled. With
  that kill removed outright the emulators of the two first runs stay, three at once.
- The author changed `selftest.sh` in the work tree while a run of the command on the base
  was reading it, and put the text back during that run: the failing state on the base rests
  on the coordinator's run below, not on that one.
- The author's numbers on `b720fa4`, to be compared with the review's: the command exits 0
  in 49 seconds from a tree with no `build/` and in 44 on what that left, each with the line
  asked for before the last. With the third run on the unchanged tool (`c473ac7`), the
  script exits 1 in 43 seconds: `selftest: FAIL: run 3 left in its TMPDIR:` with the name of
  a directory `dn3d-oracle-*` and the number of a process, and nothing is left after it.
  Five breaks, each killed. `sh tools/oracle/regen_test.sh`: 9 lines `ok`, exit 0.

**By the coordinator**, 2026-12-13, on `48a1fbe` with the game files: the acceptance command
exits 1 in 58 seconds. The script passes there with its three lines (`mkboot: build/boot.img
ok`, `selftest: two runs in 57s`, and its last line); the line asked for is not among them.

Changed after the first review (pull request 203, rejected on `b720fa4`), 2026-12-13:

- The one reason, row 13: the docstring of `dostrace.py` says "Once the directory is made,
  after SIGTERM or SIGHUP the emulator is stopped, the directory deleted and the exit status
  is 1; after SIGINT, where it is not ignored, the same is done and the tool dies of the
  signal", and leaves out four moments. A fifth is not among them. The review sent a first
  signal to the tool alone after its directory was deleted and its trace written, while
  Python ended (the tool ends 15 ms after the trace file is there): `HUP` 0.1 ms after it
  gives exit status 0, `HUP` 2 and 5 ms after it death by signal 1, `TERM` death by signal
  15, `INT` 0.1 ms after it exit status 0. In each run the `TMPDIR` is empty and no emulator
  is left. This text shared the cause: its "Settled" gave the list of moments, without that
  one.
- The answer, in the docstring of `tools/oracle/dostrace.py` alone: the sentence gives its
  limit for that moment too. From the end of the deletion on, the review saw the tool end
  with status 0, with status 1 and by the signal, and the trace file whole and empty (status
  1 and the empty file with a stand-in for the emulator); the directory was gone and no
  emulator left. The docstring claims no status and no trace for a signal that comes then.
  The words are the author's; the docstring of `tools/oracle/regen.py` names the like
  moment ("nor while Python ends").
- No change of the code and none of `selftest.sh`: the acceptance command and its cases
  stand as they are.
- Seen by the review with the tool of `b720fa4`, to be compared with a later one: the
  command exits 1 on `1a13321` in 44 seconds and 0 on the head in 48 and 43, and 0 in the
  merged tree of `09fefb7` in 46; five breaks of the four cases and of the handler, each
  killed; 13 runs with `TERM`, `HUP` and `INT` at four moments while the directory is there,
  each as the docstring says, nothing left; `dash -n` and `shellcheck -s sh` find nothing
  on the new lines.

Settled from what its author raised in its answer (pull request 203, head `b56ff82`):

- One commit on `b720fa4`, in the docstring of `tools/oracle/dostrace.py` alone: after the
  four moments it adds "For a signal that comes from the end of the deletion on, while the
  trace is written and Python ends, no exit status and no trace is claimed." No code, no
  change of `selftest.sh`, no merge; the branch merges into `a8b4674`.
- The author saw the moment once on `b56ff82`: the tool with `--tics 1`, `HUP` to the tool
  alone as soon as the file of `--out` was there: exit status 1, `dostrace: terminated`, an
  empty trace file, nothing left. The other outcomes rest on the review's runs.
- The pull request's text shows a run of the command on the base as the author's, exit 1 in
  45 seconds. The run that the author disturbed was an earlier one; the coordinator and the
  review saw the same on the base (58 and 44 seconds). The text may show it.
- The author's numbers on `b56ff82`: the command exits 0 in 42 seconds, once, on what
  earlier runs left in `build/`, with the line asked for before the last; `regen_test.sh`
  9 lines `ok`; `licences.py`, `style.py --check` and `baseline.py --check` against
  `1a13321` exit 0. `layers.py` and `tools/backlog/check.py` were run on `b720fa4` alone.
  The breaks are those of `b720fa4`.

Changed after the second review (pull request 203, rejected on `b56ff82`), 2026-12-13:

- The one reason, row 13 again, on the same sentence of the docstring at a moment it does
  not name: while `make_boot` writes the boot floppy (`mtype`, then `mcopy`), the directory
  made and the emulator not started. The review sent one `HUP` to the tool alone 0 to 6
  milliseconds after `boot.img` was there, 1677 times on 1.3D and 1400 times on 1.5. Three
  tools hung (no output, no status, the directory left with the copy of the install; one
  still ran 113 seconds after the signal with `--timeout 100`; stopped, they stood at `with
  self._waitpid_lock:` of `subprocess.py`), and four went on as if no signal had come
  (`Exception ignored while calling deallocator` or `weakref callback`, with `SystemExit:
  dostrace: terminated` under it; the trace written, exit status 0). The other 3070 ended
  with status 1 and an empty `TMPDIR`.
- The cause is Python's and no place in the tool: an exception that a signal handler raises
  inside a destructor or a callback is printed and dropped, and one raised just after
  `subprocess` has taken its lock leaves the lock taken. A list of moments stays short of
  it, and this text shared the fault twice by giving such a list. The handler is not
  changed here: the like of it serves `SIGTERM` on the base, and a handler that does the
  cleaning itself is another change with tests of its own, which no issue has.
- The docstring says what the tool does and that it is a best effort. From "Once the
  directory is made" to "no exit status and no trace is claimed." its words become these,
  word for word, the line breaks the author's: "Before it makes the directory, the tool
  gives SIGTERM and SIGHUP a handler that raises SystemExit; SIGINT is left to Python, which
  raises KeyboardInterrupt where the signal is not ignored. The exception is a best effort
  to stop the emulator and delete the directory on the way out, and no guarantee. Python
  can drop it (raised in a destructor or a callback: the tool goes on) or hang on it (raised
  inside a lock of subprocess), and it can come while the directory or the emulator is set
  up or taken down, while another signal is handled, or when the tool ends: what is left
  then, and the exit status, are not claimed. selftest.sh sends one SIGHUP once the
  emulator's file ram is there and fails unless the exit status is not 0, no trace is
  written and nothing is left." This replaces what "The change", both "Settled" parts and
  the first "Changed" part say of the docstring's words; what they say of the code and of
  `selftest.sh` stands.
- Held against the code of `b56ff82` by the coordinator: the loop that gives `SIGTERM` and
  `SIGHUP` the handler `sys.exit('dostrace: terminated')` stands before `with
  tempfile.TemporaryDirectory`; the file names `SIGINT` in its docstring alone; the third
  run of `selftest.sh` waits for a file `ram`, sends `HUP`, and fails on a status of 0, on
  what is left in its `TMPDIR`, on a process that names it and on a file written. The two
  things Python can do are the review's runs above.
- No other line of `dostrace.py` changes and no other file. The pull request's text says of
  signals what the docstring says, gives the review's numbers as the review's, and lists as
  not checked: `TERM` and `INT` in those windows, another Python.
- From the review, left as they are: the command does not reach the moment (it sends `HUP`
  once `ram` is there) and passed in each run: exit 1 on the base in 45 seconds, exit 0 on
  `b56ff82` in 47 and in 42, and in the merged trees of `0b04f22` and `3af44c3` in 47. Twice
  of the 3070 an emulator of the tool's group still ran when the tool had ended with status
  1: the signal came while the emulator was started. `q.wait()` in the `finally` of `run`
  takes the same lock of `subprocess` (read, not run). Known and left: the tool can hang
  with its directory when a signal comes in such a window; `timeout -k` around a run ends
  it, and the directory stays.

Settled from what its author raised in its second answer (pull request 203, head `d595b65`):

- One commit on `b56ff82`, in the docstring of `tools/oracle/dostrace.py` alone: the words
  above, word for word, read in the file by the coordinator. No code, no change of
  `selftest.sh`, no merge; the branch merges into `7c3ccff`.
- The sentence before those words, "The install is copied, [...] into one temporary
  directory, which is deleted at exit.", is the base's: `1a13321` has it, and the diff
  changes no word of it. It stays. It speaks of an exit of the tool; what a signal can
  leave is in the words that follow it.
- The author's numbers on `d595b65`: the command exits 0 in 42 seconds, once, with the line
  asked for before the last; `style.py --check` and `baseline.py --check` against
  `1a13321` and `licences.py` exit 0. Not run on `d595b65`: `regen_test.sh`, `layers.py`,
  `tools/backlog/check.py`, a second run of the command, a break, a hang-up of the author's
  own in the windows of the review.

Seen by its third review, left as it is (pull request 203, accepted, merged as `46a371c`):

- The tool can still hang with its directory, or run on to its end, when a signal lands in
  the windows of the second review. The acceptance command does not reach them.
- "Python can drop it [...] or hang on it" is said of the exception of either kind. The hang
  was seen for `SystemExit` alone, the exception of `SIGTERM` and `SIGHUP`. For
  `KeyboardInterrupt` the review read `subprocess.py` of Python 3.14.10 and ran nothing:
  `Popen.wait` and `Popen.__exit__` then wait with a timeout and take the lock without
  blocking. The sentence is wider than what was seen for `SIGINT`.
- `TERM` and `INT` in those windows: sent by nobody.
- The review ran on `d595b65` what the author had not: `regen_test.sh` (9 lines `ok`),
  `layers.py`, `tools/backlog/check.py`, a second run of the command, and one break (the kill
  in `run` skipped while a `SystemExit` is handled: exit 1, `selftest: FAIL: run 3 left
  processes`).
- The coordinator's run of the command on `46a371c`, with the game files: exit 0 in 42
  seconds, the line asked for before the last, the `TMPDIR` empty after it.


## M11-13 port.py keeps the port's traces of a test run

- Kind: non-simulation
- Depends: M3-03
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -R "^trace_tools$" --no-tests=error --output-on-failure && rm -rf build/kept1 build/kept2 && DN3D_KEEP_TRACES="$PWD/build/kept1" ctest --test-dir build -L "retail|replay|own" -j8 --no-tests=error && DN3D_KEEP_TRACES="$PWD/build/kept2" ctest --test-dir build -L "retail|replay|own" -j8 --no-tests=error && diff -r build/kept1 build/kept2 && test "$(find build/kept1 -name "*.trace" | wc -l)" -eq "$(grep -c -E "^[^# ]+ 1\.5 " tests/corpus.txt)"'`
- Runs on: data

Goal: one command keeps the trace the port writes for every line of 1.5 in the corpus, so
that the traces of two builds can be compared with `diff -r`.

Row 3 of `docs/backlog/SKEPTIC.md` rejects a change after which a trace the port writes
differs from the one it wrote before, on any corpus line. The trace tests do not show that:
the committed trace of a replay is short, and a line the port does not play to the end is
compared up to its first divergence. No tool of the tree keeps what the port wrote:
`tools/trace/port.py` removes its temporary directory. The author of M3-09 and its review
each wrote a script around `port.run_port` for it.

**The change.**

- `tools/trace/port.py`, `main`: where the environment has `DN3D_KEEP_TRACES`, a directory,
  the lines the port wrote for NAME (what `run_port` returns: complete lines, at most TICS)
  are written to `DIR/NAME.trace`, each with its newline, the directories made as needed,
  before the comparison and whatever it finds. Without the variable nothing changes. A run
  stopped by a signal writes none. The docstring says so.
- `tools/trace/test_port.py`: with the variable, the file holds the lines of the stand-in
  port, for a play that is identical and for one that diverges; without it no file is made.
- No other file. An environment variable and no option: the tests call `status.py NAME`,
  which calls `main` of `port.py`, and `ctest` hands the environment on.

**By the coordinator**, 2026-12-20, on `9d8050d`, with nine lines added to `main` as a trial
and taken out again, GCC 16.2.1, other agents running: `DN3D_KEEP_TRACES=DIR ctest --test-dir
build -L "retail|replay|own" -j8`, two runs into two directories: exit 0 in 196 and 161
seconds, 126 files of 48 MB in each, `diff -r` of the two exit 0. The corpus has 126 lines
of 1.5. On `9d8050d` the command above exits 2 after 518 seconds, the machine loaded, at
`diff -r`: `diff: build/kept1: No such file or directory`.

**Tested by the acceptance command:** that each line of 1.5 gives a file (the count); that
two runs give the same bytes; by `test_port.py`, that the file holds the port's lines, also
where the comparison fails, and that nothing is written without the variable. The author
breaks each once: the write left out; the write after the comparison's `return`; the
variable read where it is not set.

**Not tested by it:** the traces of two builds that differ. The lines of 1.4 and 1.3D: no
tool plays them.

**Not here:** `docs/backlog/SKEPTIC.md`, which the coordinator changes after the merge: row 3
then names this command. Kept traces are not committed.

Settled after the author's report, before the review of pull request 215:

- The variable set and empty is as the variable not set: no file. A relative DIR is read
  from the directory `port.py` was started in. The docstring says both; no test has either.
- `test_port.py` takes the variable out of the environment of the tool it starts unless
  the case sets it: `ctest` hands on the environment of the acceptance command.
- A run stopped by TERM keeps no file: `test_term` looks.
- "The write after the comparison's `return`" was broken both ways it can be read: a write
  the `return` makes unreachable, and a write made only when the comparison finds no
  difference. Each fails `trace_tools`.
- One of the author's three runs of the command on the head failed: 8 of the 129 tests of
  its second `ctest`, all replays, next to each other in the log, ended within one minute
  after 0.6 to 10.6 seconds; the runs before and after it exit 0. Not shown, but the
  times fit: in that minute a drafting agent of the coordinator, at the end of its work,
  killed processes named `duke3d` that it took for its own (its report says so). The
  kernel's log has no line for them.

**Settled after the first review of pull request 215** (`REJECT`, row 13, two comments of
`tools/trace/test_port.py`; every run, break and comparison of traces held):

- The second bullet of "Settled" above gave a reason that does not hold for this test. The
  command runs `trace_tools` with a `ctest` that is given no variable; the two `ctest` that
  are given it run the labels `retail`, `replay` and `own`, and `trace_tools` has the label
  `unit`. The reason is: where a caller exports the variable and runs `trace_tools`, the
  tool a case starts would write the lines of a stand-in into the caller's DIR. The
  comment at the `pop` says that.
- "Without it no file is made" (The change) means: a run without the variable keeps no
  trace. `port.py` makes `port.trace` in its temporary directory in every run and removes
  it with the directory. What `test_keep_unset` shows is that, once `port.py` has ended,
  no `.trace` file is under the test's directory outside `tree/tests/traces`; its comment
  says that and no more.
- `test_term` stops one run with the variable set and one without it. With the variable
  alone, as the head `49c779a` has it, `if stopped and keep:` for `if stopped:` passes the
  120 cases, and before this change the case ran without the variable.
- The answer changes `tools/trace/test_port.py` and no other file. It shows that break
  failing `trace_tools`, and each comment and docstring the pull request adds is read again
  against the code under it and a run.
- Not tested, and not asked: the variable read with a default inside the tree's own
  `tests/traces`; a DIR that cannot be written (`port.py` ends with a traceback and status
  1); `newline="\n"`, which matters on Windows alone; a KILL during the write.
- `tools/trace/test_status.py` hands an exported `DN3D_KEEP_TRACES` on to the `port.py` it
  starts: M11-15.

Seen by its second review (pull request 215, accepted, merged as `d4a5d5d`), 2026-12-20,
the same skeptic resumed on an answer in `tools/trace/test_port.py` alone:

- `tools/trace/port.py` is the same bytes on both heads. The three comments and two
  docstrings the answer adds or rewords held, each against a probe in the code under it.
- The command on the head: exit 0 twice (514 and 584 seconds) and in two merged trees (658
  and 692), the second made after pull requests 213 and 217 landed: there the three labels
  hold 133 tests. By the coordinator on `master` at `d4a5d5d`: exit 0 in 416 seconds, the
  command without its `rm -rf`, which a safety check of the coordinator's session refuses
  inside `sh -c`; the two directories were not there.
- Row 3: the 126 kept files are the bytes of the skeptic's own traces of the base, and in
  each merged tree those of its own traces of that `master`.
- Seven breaks of `port.py` fail, the five of the issue and the author's two.
- Left as it is: no case shows the `pop` of `test_port.py`. With its two lines out the 120
  cases pass, and with an absolute DIR exported the cases of that file leave three files
  of a stand-in there: M11-15 asks for the case.
- Not run again on the new head, since they read no file it changes: the cross build, the
  other tests of `unit`, the other checkers.

## M11-14 test_demo_version.py stops its port on a signal

- Kind: non-simulation
- Depends: M3-11
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -R "^demo_version_signal$" --no-tests=error --output-on-failure && ctest --test-dir build -R "^demo_version$" --no-tests=error --output-on-failure && python3 -B tools/check/licences.py && python3 -B tools/check/style.py --check "$(git merge-base origin/master HEAD)"'`
- Runs on: data

Goal: `tests/unit/test_demo_version.py`, stopped by TERM, HUP or INT, kills its port, removes
its directory under `TMPDIR` and exits 1, as `tools/trace/port.py` does, and a second test
shows it.

Seen by the first review of pull request 213 (M3-11): the test stopped by TERM while a
refused demo plays leaves its port running and its directory `demo_version.*` under `TMPDIR`
(links to the GRP and the CON files, a copy of `duke3d.cfg`, the project's own demo, a
trace).

**The change.** Three files and no other.

- `tests/unit/test_demo_version.py`: `STOP_SIGNALS`, `stopped` and `on_signal` as
  `tools/trace/port.py` has them: the handler notes the signal and does nothing else. `main`
  sets the handler before anything is made. `play` waits in steps of `POLL_S`, 0.1 second,
  while no signal came, the port runs and the limit is not reached, in place of
  `proc.wait(timeout=limit)`; its `finally` kills the port as today. `main` returns 1 after
  a `play` when a signal came, inside the `try` whose `finally` removes the directory. The
  docstring of the file says what a signal gives, in the words under "Seen by its first
  review".
- `tests/unit/test_demo_version_signal.py`, new, with the SPDX line, `unittest`: a stand-in
  for the port that writes its PID to a file and sleeps, an empty directory as
  `DN3D_GAMEFILES`, a new `TMPDIR`. For TERM, HUP and INT in turn, HUP where the host names
  it, the test starts `test_demo_version.py` on the stand-in, waits for the PID file, sends
  the signal and asserts in this order: the stand-in is gone, `TMPDIR` is empty, stderr is
  empty, stdout has no `demo_version ok`, the status is 1. No game file and no build.
- `CMakeLists.txt`: the test `demo_version_signal`, label `unit`, after `demo_version`
  inside the block of the host build.

**By the coordinator**, 2026-12-20, a trial on `ed5e159`, the new test run by itself with
`python3 -B tests/unit/test_demo_version_signal.py`:

- With `test_demo_version.py` as `master` has it: status 1, three failures. TERM and HUP:
  `the stand-in still runs`. INT: the assertion on stderr, where Python's
  `KeyboardInterrupt` runs the two `finally` and prints a traceback.
- With the change: `Ran 3 tests`, `OK`, in under a second; `TMPDIR` empty, no stand-in left.
- `python3 -B tests/unit/test_demo_version.py` on the port built of `ed5e159`, with the
  change: the six `version` lines as before, `demo_version ok`, status 0 in 33 seconds.
- `licences.py` and `style.py --check ed5e159`: exit 0.
- On the tree as it is the first `ctest` of the command ends with `No tests were found!!!`,
  status 8: the failing state the author shows. The command as one command was not run on
  the trial, which has no build directory of its own.

**Tested by the acceptance command.** The author breaks each once and says what fails:

| Break | Seen by the coordinator on the trial |
|---|---|
| the handler not set (the file of `master`) | TERM, HUP: `the stand-in still runs`; INT: stderr |
| `"SIGHUP"` out of `STOP_SIGNALS` | `test_hup` alone: `the stand-in still runs` |
| the loop of `play` does not look at `stopped` | the three end in `TimeoutExpired`, 30 seconds each |
| `main` does not return 1 after the `play` | the three fail at stderr: the traceback of an assertion |

**Not tested by it:** a signal before `main` sets the handler, which acts as Python's
default; a signal between two plays, after which the next port is started and killed at
once; a signal after `main` looked the last time, which the docstring describes and the
first review ran; a second signal; KILL; macOS and Windows.

**Not here:** `tools/trace/port.py`; the limits `PLAY_S` and `REFUSED_S`; another test.

**Seen by its first review** (pull request 222, rejected on row 13, one clause), 2026-12-20,
on the head `522852c`:

- The command on the head: exit 0 twice; on the base status 8 at its first `ctest`. The
  four breaks fail as the table says. No trace test moves, under GCC and Clang.
- The docstring said of a signal that comes after `main` looked the last time that it
  "changes nothing". A signal sent when `demo_version ok` reaches stdout kills the test:
  status -15, -1 or -2, the seven lines printed, stderr and `TMPDIR` empty. The real port,
  one run each: TERM -15, HUP -1, INT 0. A stand-in that exits at once, 20 runs each: TERM
  17 times -15, HUP 19 times -1, INT 18 times -2, the others 0. Sent just after the last
  look, TERM and HUP gave status 0 with `demo_version ok`.
- `tools/trace/port.py`, the model, has those words under a `pthread_sigmask` that this
  test does not have. The issue gave no words: it does now. No code changes for it: a test
  that dies of a signal with its work done leaves nothing.

The last paragraph of the docstring of `tests/unit/test_demo_version.py`, the one on
signals, word for word, its lines broken as the file needs. (This text called it "the
second paragraph" until the answer was pushed, and the pull request's text says so after
it: it is the fourth of four.)

"TERM, HUP or INT, those the host's Python names, while a play runs: the port is killed, the
directory under TMPDIR removed and the status is 1, with nothing on stderr and no
`demo_version ok`. The handler main sets first only notes the signal, and main looks for one
after each play. At another moment a noted signal cuts the next play short and is seen after
it; where no play follows it changes nothing. Before main, during Python's start, they act
as Python's defaults. While Python ends, its handlers gone, one kills the test: its
directory is removed and its lines are printed by then."

The answer changes that paragraph and nothing else, in that file alone. Seen by the
coordinator on its head `6b95db9`: the paragraph is these words, white space aside, and the
two heads differ in that file alone, `origin/master` merged aside.

Notes of that review, left as they are:

- "a signal" in the comment of `CMakeLists.txt` and in the first line of the new test's
  docstring was read as TERM, HUP or INT, the signals of that test. USR1 while the
  stand-in sleeps gives status -10 and leaves the stand-in and the directory.
- "with nothing on stderr": a signal before a failing assertion of `main` (no argument,
  `DN3D_GAMEFILES` not set) leaves that assertion's traceback. The words above say "while a
  play runs".
- `stop` of the new test finds the stand-in by its PID file: one that has not written it
  yet is not looked for.

**Seen by its second review** (pull request 222, accepted and merged as `6964e2b`),
2026-12-20, by the skeptic that rejected, on the head `6b95db9`:

- The paragraph is the words above. Each sentence was held by a run: a signal while a
  play runs (a stand-in and the real port); a signal noted before the first play and
  between two plays; after the last look (status 0, the seven lines); during Python's
  start (the status of the signal, nothing printed); when the last line reaches stdout
  (HUP and INT kill the test, the directory gone and the lines printed). The order at the
  end was read in a trace of system calls: the directory removed, the lines written, the
  handlers put back, the exit.
- The break "`main` does not return 1 after the `play`" was made again and fails; the 126
  traces of the port are the same bytes on base, on the head and in the merged tree.
- By the coordinator on `master` at `6964e2b`: the command, exit 0 in 33 seconds;
  `ctest -L unit -j8`: 37 of 37, exit 0.
- Notes, left as they are. "the port is killed": where the port has ended by itself and
  the play still reads its trace, nothing is left to kill; `play` calls `proc.kill()` all
  the same and no port is left either way. The pull request's text called the paragraph
  "the second", and its list of what no test covers left out a signal after the last look,
  which "Not tested by it" has.

## M11-15 test_status.py takes DN3D_KEEP_TRACES out of its environment

- Kind: non-simulation
- Depends: M11-13
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && python3 -B tools/trace/test_status.py Status.test_keep_exported && python3 -B tools/trace/test_port.py Port.test_keep_exported && ctest --test-dir build -R "^trace_tools$" --no-tests=error --output-on-failure && python3 -B tools/check/style.py --check "$(git merge-base origin/master HEAD)"'`
- Runs on: data

Goal: a caller that exports `DN3D_KEEP_TRACES` and runs the tests of `tools/trace/` gets no
line of a stand-in in its DIR, and one case in each of the two test files whose tests
run `port.py` shows it.

Seen by the two reviews of pull request 215 (M11-13). `tools/trace/test_status.py` hands its
environment on to `status.py`, which runs `main` of `port.py` in its own process
(`tools/trace/status.py:104`). `tools/trace/test_port.py`, which starts `port.py`, takes
the variable out (the `pop` in `start`), and no case shows that: with its two lines out
the cases pass. A `ctest` over the label `unit` and the trace labels under the variable
would keep a stand-in's lines under the name of a replay.

**The change.** Two files and no other.

- `tools/trace/test_status.py`: `run_status` gives `status.py` the environment of the test
  without `DN3D_KEEP_TRACES`, under the comment `test_port.py` has at its `pop`, word for
  word: `Exported by a caller, the variable would put a stand-in's lines in its DIR.` A case
  `test_keep_exported`: the variable, naming a directory beside the test's `tmp`, is put
  into the environment the test got; one play that is `equal`; status 0 and no such
  directory.
- `tools/trace/test_port.py`: a case `test_keep_exported`: `start` is called with no `keep`
  while `os.environ` holds the variable, naming a directory in the test's `cwd`
  (`unittest.mock.patch.dict`); the play ends with status 0 and no such directory. The
  file gains the line `from unittest import mock` for it; no line it had changes.

**By the coordinator**, 2026-12-20, a trial on `1046fa3`, `TMPDIR` its own, `DN3D_GAMEFILES`
not set, and the variable not set unless said:

- On the tree as it is, `python3 -B tools/trace/test_status.py Status.test_keep_exported`
  and the same of `test_port.py Port`: status 1 each, `AttributeError: type object 'Status'
  has no attribute 'test_keep_exported'` and the like for `Port`. The command fails at the
  first. `python3 -B -m unittest discover -s tools/trace -p "test_*.py"`: `Ran 128 tests`,
  `OK (skipped=1)`; with `DN3D_KEEP_TRACES=DIR` exported, the same, and DIR holds
  `1.5/demo1@E2L3.trace`, `1.5/demo1@E2L4.trace` and `own/t.trace`.
- With the change: each of the two cases `Ran 1 test`, `OK`, 0.6 second; the whole
  `Ran 130 tests`, `OK (skipped=1)`, 28 seconds; with the variable exported the same, and
  DIR is not made.
- `style.py --check 1046fa3`: exit 0.
- Not run by the coordinator: the command as one command; the trial has no build directory.

**Tested by the acceptance command.** The author breaks each once and says what fails:

| Break | Seen by the coordinator on the trial |
|---|---|
| `run_status` gives `self.env` as it is | `Status.test_keep_exported`: `a stand-in's lines were kept` |
| the `pop` of `start` taken out of `test_port.py` | `Port.test_keep_exported`: `a stand-in's lines were kept` |

**Not tested by it:** a third test that would run `port.py` with the caller's environment
(the run over all of `tools/trace/` with the variable exported is the coordinator's, not
the command's); the tests of `tools/oracle/` and `tools/frame/`, which start no
`tools/trace/port.py` today (`tools/frame/test_selfframes.py` writes a stand-in for it).

**Not here:** `tools/trace/port.py` and `status.py`; a change of what the variable does.

**Settled after the author's report, before its review**, 2026-12-20. Three sentences of
this text were corrected; the change they describe is the same.

- `status.py` starts no `port.py`: it imports it and calls its `main`. The text said "the
  `port.py` that `status.py` starts" and now says what the code does. The comment of the
  author's case in `test_status.py` says "does not reach status.py, which runs port.py".
- The case of `test_port.py` needs `from unittest import mock`. The text said no other line
  of the file changes; the trial had the import too.
- `OK (skipped=1)` is the result with `DN3D_GAMEFILES` not set, as the coordinator ran it.
  With it set no test is skipped: `Ran 130 tests`, `OK` (the author, on its head).

**Seen by its review** (pull request 224, accepted and merged as `a723462`), 2026-12-20:

- On `base` the command exits 1 at its first case (`type object 'Status' has no attribute
  'test_keep_exported'`); on the head exit 0 twice, and in the merged tree. Each break of
  the table fails with `a stand-in's lines were kept`.
- With the variable exported, the whole of `tools/trace/` leaves three files of stand-ins
  on `base` and makes no directory on the head; neither `status.py` nor the stand-in gets
  the variable (the review's `strace`).
- By the coordinator on `master` at `a723462`: the command, exit 0 in 31 seconds.
- Notes, left as they are. "status.py, which runs port.py", in the comment of the case of
  `test_status.py`: it calls `main` of `port.py` and starts none, as the goal says. The
  case puts the variable into the copy `setUp` makes of the environment, not into
  `os.environ`; a run with it exported gives the same. `test_improved` hands the caller's
  environment to `git`, which does not read the variable.

## M11-16 converge.json: an empty line between two counts

- Kind: non-simulation
- Depends: M1-16
- Traces: unchanged
- Acceptance: `sh -c 'sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py --self-test && python3 -B tools/check/converge.py --count && git diff --exit-code -- tools/check/converge.json && test "$(grep -c "^$" tools/check/converge.json)" = 5 && python3 -B tools/check/converge.py --check && python3 -B tools/check/style.py --check "$(git merge-base origin/master HEAD)" && python3 -B tools/check/licences.py'`
- Runs on: any

Goal: two pull requests that each change the count of another file in
`tools/check/converge.json` merge without a conflict in that file.

Seen at pull requests 227 (M3-12) and 225 (M3-17). The file holds one line for each row of
`tools/check/converge.txt`, the lines one after the other (M1-16 gave that form:
`json.dumps(counts, indent=1, sort_keys=True)` and a line feed). git's merge takes changes
of two neighbouring lines as one conflict. 227 changed the lines of `actors.c`, `player.c`
and `sector.c`, 225 changes those of `gamedef.c` and `global.c`: the second to merge is
merged by hand, and a review under which the other merges ends on row 20. M3-06, M3-14 to
M3-16, M3-18 and M3-25 change the file next.

**The change.** Two files and no other.

- `tools/check/converge.py`, `do_count`: the text it writes gets an empty line after each
  comma that ends a line: `json.dumps(counts(root), indent=1, sort_keys=True).replace(",\n",
  ",\n\n") + "\n"`. Its docstring, word for word: `--count: count every row, then write the
  counts, an empty line between two of them.` Over the statement, the comment, word for word:
  `git's merge takes changes of two neighbouring lines as one conflict; with a line between
  them it merges both.` (broken as the file needs). `do_check` reads the file with
  `json.load` and does not change.
- `tools/check/converge.py`, `self_test_late`, between its two cases, a third under the
  comment `--count writes an empty line between two counts.`: the table gets a second row,
  `u.c` on the reference of `t.c`; `u.c` holds `int z;` and a line feed, one hunk against
  that reference; `--count` exits 0 (`expect` name `--count of two rows`); the file is,
  byte for byte, an opening brace, ` "t.c": 0,`, an empty line, ` "u.c": 1`, a closing
  brace, each with its line feed (`expect` name `converge.json of two rows`); then the
  table is the one row again, so that the case after it runs as it did.
- `tools/check/converge.json`: what `python3 -B tools/check/converge.py --count` writes then:
  the counts `origin/master` has at that moment, five empty lines.

**Order.** Pull request 225 changes two counts of the file and is under review. The pull
request of this issue is opened at once; its review starts when 225 has merged, or been
rejected, and the author has merged `origin/master` into the branch. A conflict in the file
is resolved by running `--count` again.

**By the coordinator**, 2026-12-20, a trial on `a861ccf` (one local commit, never pushed),
`build/refs/` already fetched:

- On the tree as it is the command exits 1 at its `test`: the self-test passes, `--count`
  writes the file it had, and the file has no empty line. That is the failing state the pull
  request shows.
- With the change: exit 0 in 2 seconds; `converge.py: self-test passed`, `converge.py: the
  counts of tools/check/converge.json hold`, `style: not worse than`, `licences: no finding in
  365 files`. The file has the six counts it had and five empty lines.
- `git merge-file -p` on three copies of the file, one side with `actors.c` 18 to 17, the
  other with `gamedef.c` 76 to 6 and `global.c` 38 to 37: exit 1 on the file as it is; exit 0
  on the file of the trial, and the result holds 17, 6 and 37.

**Tested by the acceptance command.** The author breaks each once and says what fails:

| Break | Seen by the coordinator on the trial |
|---|---|
| `do_count` writes the text without the `replace` | exit 1 at `--self-test`: `AssertionError: self-test: converge.json of two rows` |
| the file committed as `master` has it, the tool changed | exit 1 at `git diff --exit-code`: `--count` writes five lines more |

**Not tested by it:** that git merges two such branches (the coordinator's run of
`git merge-file` above; the command starts no merge). The `5` of the command is the six
rows the table has today.

**Not here:** the counts themselves; `tools/check/converge.txt`; another form of the file
(one file for each row).

**Settled after the author's report, before its review**, 2026-12-20, on the head `2caf642`
of pull request 229:

- The diff of `tools/check/converge.py` is the trial's: the docstring and the two comments
  are the words above (the coordinator's reading of `git diff 5cf5a6b 2caf642`).
- `self_test_late` has a third case now and its docstring names two. It becomes, word for
  word, broken as the file needs: `Cases after self_test_in: braces in literals, the empty
  line --count writes and a --count that ends with exit 2.` The author adds that in a commit
  of its own with the merge that "Order" asks for; no other line changes.
- The pull request's text says that the merge will come. Once it is made the text shows
  the branch as it is.

**Settled after the merge of pull request 225**, 2026-12-20, on the head `3ab0555` of pull
request 229: `250b785`, a merge of `2caf642` and of `origin/master` at `8cd199a`, then one
commit on the docstring of `self_test_late`.

- `tools/check/converge.json` on that head holds 18, 6, 37, 65, 61 and 40, the counts of
  `8cd199a`, with five empty lines; the diff against `origin/master` names that file and
  `tools/check/converge.py` and no other (`git diff --name-only`, by the coordinator).
- The docstring is the words above over two lines; no line of the file is over 100 columns.
- The command by the coordinator on that head, twice: exit 0, `converge.py: self-test
  passed`, `converge.py: the counts of tools/check/converge.json hold`, `style: not worse
  than` with `8cd199a`, `licences: no finding in 371 files`; `git status` clean after each.

**Seen by its review** (pull request 229, accepted and merged as `ef94ea0`), 2026-12-20:
nothing against the change. The command by the coordinator on `master` at `ef94ea0`: exit 0
in 1 second, the same four lines, `git status` clean.

- Not tested by the command: the line of the new case that puts the table back to one row.
  With it blanked `--self-test` passes, since the case after it ends with exit 2 under
  either table.
- Seen with git 2.56.1 alone (`git merge-file` on each pair of neighbouring rows, and one
  `git merge` in a throwaway repository of the review): GitHub's own merge of two such pull
  requests was not seen. A branch that adds or removes a row of the table can still
  conflict with a neighbour's change of a count.

