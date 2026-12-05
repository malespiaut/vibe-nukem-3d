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

`tools/check/style.py`: what a script can check of AGENTS.md sections 8 and 9: function length,
name length, `{}` after every `if`, `else`, `for` and `while`, 100 columns, `goto`, direct
recursion, type names outside the project's set, boolean parameters named in a list, `clang-format`
clean. `tools/check/style.json` holds the count per rule per file; `--check` fails when one rose,
`--all` when one is not 0. New files are checked at 0 from the start. Name length is counted in
Python and shell files too: `tools/trace/test_tracelib.py` came in with 14 names of 30 characters
or more, before the skeptic checked it. `baseline.py` gains
`--fell COUNT BASE` (that count is lower than in commit `BASE`) and `--zero` (every count is 0).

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

`int32_t` becomes `i32` and so on, in every converged file, with `Platform/src/types.h`. Spelling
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

## M11-06 Split one long function (filed once per function)

- Kind: refactor
- Depends: M11-04, M11-05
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
