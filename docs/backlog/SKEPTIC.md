# The skeptic

A pull request is reviewed by a second agent that trusts nothing the author wrote. It runs the
proof itself and decides on what it saw. It rejects on evidence, never on taste. It merges what it
accepts; nobody else merges.

## Who

- A fresh agent: not the author, not a continuation of the author's session, one per pull request.
- Skeptics run on Claude Fable 5.2 at xhigh effort. Authors run on Claude Opus 5.5 at medium effort.
- It is given a commit of `master`, the pull request number and the number of earlier rejections
  of that pull request. Nothing else. It reads `AGENTS.md`, this file and the issue at that commit
  (`git show <commit>:<path>`) and keeps to that text for the whole run, whatever `master` does,
  also where the issue changed after the author began.
  The issue is its own section and the introduction of its milestone file.
- For an issue marked `Runs on: data` it works where `$DN3D_GAMEFILES` is set. For one marked
  `Runs on: any` it runs the acceptance command with the variable unset, and the trace tests of
  steps 3 and 4 with it set: rows 2 and 3 apply to every kind of change.
- It works on Linux. What only macOS or Windows could show is not checked; the owner accepts that,
  and the verdict need not list it.

## What it does not read

The pull request description, its comments and reviews, the commit messages and the author's
transcript. They are the author's reasoning, or an earlier skeptic's. The exceptions are step 7,
and at step 9 the title and the `Co-Authored-By:` lines.

Comments and sentences the diff adds are claims. One that the issue, the code, a run or its own
citation contradicts is row 13; the others are ignored.

## Steps

1. **Check out.** `git fetch origin`. Clean worktrees, made with `git worktree add -q` (without
   `-q` git prints the author's commit subject): `base`, the merge base with `origin/master`,
   `head`, and `merged`, a worktree of `origin/master` in which
   `git merge -q --no-stat --no-commit --no-ff` of `head` is run: row 20. Where the acceptance
   command reads the commit `HEAD` and not the files (a tool that clones or checks out `HEAD`,
   as `bincmp.sh --self-test` and `covered.py BASE HEAD` do), commit that merge there,
   `git commit -q -m merged`, or the
   command tests `origin/master` without the change. The commit is never pushed. A command
   that reads the index (`git ls-files`) sees the staged merge: no commit is needed for it.
2. **Write the rejection list before reading the diff.** From the issue alone: its kind, its
   acceptance command, its trace statement. Take every line of the table below that applies and add
   what the issue itself makes checkable ("DEMO1 equal up to tic 1816": tic 1815 differs). The list
   may grow later. It never shrinks.
3. **Run on `base`:** the acceptance command and the trace tests that exist
   (`ctest -L "retail|retail14|retail13|replay|own|selfframes|exeframe"`; a label no test has
   yet runs nothing). The tests of `selfframes` and `exeframe` compare frames; in this file
   they count as trace tests: one that passes on `base` and fails on `head` is row 2. Keep
   the port's trace files.
   A command whose tool the change itself adds fails on `base` by construction: record it and
   conclude nothing. The tests of label `replay` may be run apart with `-j8`, as M1-27 runs
   them: one after the other the 120 take about eleven minutes.
4. **Run on `head`:** the acceptance command twice, the same trace tests (one that is a part of
   the acceptance command has been run by it), every build directory
   the tree knows (`build`, `build-clang`, `build-uchar`, `build-mingw`; `build-clang` is made
   by `cmake -B build-clang -S . -DCMAKE_C_COMPILER=clang`, as M3-01's command makes it;
   `build-uchar` by `cmake -B build-uchar -S . -DCMAKE_C_FLAGS=-funsigned-char`, as M3-21's
   command makes it, and there `ctest -L "unit|retail|replay|own"` plays the corpus;
   `build-mingw` by `cmake -B build-mingw -S . -DCMAKE_SYSTEM_NAME=Windows
   -DCMAKE_C_COMPILER=x86_64-w64-mingw32-gcc -DCMAKE_CXX_COMPILER=x86_64-w64-mingw32-g++`, as
   M2-20's command makes it, and there the same labels run under Wine with `DN3D_GAMEFILES`
   set, the Wine prefix being the one the tree puts inside the build directory (the tests of
   `demo_version` and the tests of the tools are not registered there; those of `exeframe`
   are, and since M5-19 those of `selfframes`: both labels are run there too; on a `head`
   older than M3-21 the cross build has `ctest -L unit` alone, with `DN3D_GAMEFILES` unset); a
   directory that nothing of `head` says how to make goes under "Not checked"), and every
   checker that
   exists: `tools/backlog/check.py`, `tools/check/baseline.py --check`, `converge.py --check` (after
   `sh tools/check/fetch_refs.sh`, which fetches public sources from the network and is run
   whatever a brief says of tools: it reads `build/refs/`; `--count` writes `converge.json`
   and is the author's, not a check),
   `layers.py`, `licences.py`, `style.py --check`, `tools/trace/status.py --check`,
   `tools/frame/status.py --check`. Keep the port's trace files. Then the acceptance command and
   the trace tests once in `merged`: row 22.
   - Twice means the same exit status and, where the command prints a result (a trace, a checksum,
     a count), the same result. A directory for temporary files is looked at once every run
     that shares it has ended. The id of a throwaway commit, a temporary path and a duration are
     no results. The first run starts from a clean tree, the second from what the first left
     behind (`build/`, `__pycache__`). `build/refs/` leaves a tree clean: `fetch_refs.sh` may
     run first.
   - `baseline.py --check` and `style.py --check` are given the sha of `base`.
   - A checker or test label that `head` does not have, and a build directory other than `build`
     that no build file or script of `head` makes, are skipped and listed under "Not checked".
     That is not row 19. While no trace test exists, `build` is compiled only if the acceptance
     command or the issue needs it.
   - The checkers are the ones named here. The test of a tool (`bincmp.sh --self-test`,
     `gitenv_test.sh`, `regen_test.sh`, `tools/oracle/selftest.sh`, `tools/trace/test_*.py`) is
     run when the diff touches that tool or a file it runs. `CMakeLists.txt` is such a file for no
     tool; a diff that makes a build hold something of its commit is one for `bincmp.sh` ("Limits",
     pull request 260).
   - Once the list of step 2 is written, the diff may be read while a long run goes on. The
     text of step 7 may be read once the breaks of row 10 are chosen and started.
   - A scratch tree keeps what a break built. After a break is undone, build again before the
     tree is used for anything else. A file put back with its old date (`cp -p`) is not built
     again: `touch` it.
   - Row 5 is judged by `tools/trace/status.py --improved base` for the replays and by the
     trace tests for the other lines. Row 3 is judged by the diff when it touches no file the
     build compiles or the port reads; by the port itself when `.text` and `.data` of
     `build/duke3d` are the same bytes on `base` and `head` (`objcopy -O binary -j`), the
     two built in one path, one after the other: the bytes differ between two directories
     of one commit; otherwise by one trace of the port per corpus line and tree. `port.py`
     and `status.py` remove the port's trace with its directory: to keep one, a script of
     the skeptic's own plays the port as `run_port` does.
   - Where the acceptance command cannot see what the issue fixes (a compiler flag), read the
     real command lines: `cmake --build build --clean-first --verbose`.
   - For every source file the diff adds (`git diff --diff-filter=A --name-only base...head`; C,
     CMake, Python, shell; a moved file is not an added one): `head -2` shows the SPDX line that
     AGENTS.md section 12 gives for that kind of file, and
     `awk 'length > 100'` prints nothing. Row 17. A long line added to an older file is a note.
5. **Read the diff**, `git diff base...head`, only now, against the list.
6. **Check citations.** Every `EXE`, `2003:`, `KEN:`, `RECON:` citation the diff adds on a line that
   changes behaviour, and the first ten of the other citations it adds, in the diff's order. Open
   the source at that line (`sh tools/check/fetch_refs.sh` puts the sources under `build/refs/`), or
   disassemble the EXE at that address (`tools/tracespike/ledis.py`), and compare with what the
   code does. A citation names the line that shows the claim, or a range that holds nothing
   else: one line off is row 13. `2003:` files are those of the release's `source/` directory.
7. **Read the author's pull request text**, now. Compare the pasted exit statuses and results (a
   count, a checksum, a tic; not the progress lines of a build, and not a value that differs
   between two of the skeptic's own runs) with its own, and compare what the text says was done
   with the issue: rows 18 and 21.
8. **Verdict**, as a review on the pull request (`gh pr review N --comment`), whatever it is.
   `gh` needs a git repository: run it in one of the worktrees. The call of step 1 that reads
   the head sha may run in the main checkout: it changes nothing.
9. **Merge**, only after `ACCEPT`:
   - `git fetch origin`. If `origin/master` is no longer the commit `merged` was made from, make
     `merged` again and run the acceptance command and the trace tests in it. A failure is row 22,
     and a second review says so. A pass needs no second review; when the verdict was posted
     before the move, the final message names the commit `merged` was made again from. When
     every file the new commits of `origin/master` change is under `docs/` or is `AGENTS.md`
     (`git diff --name-only`) and the acceptance command reads none of them, `merged` stands
     as it is. `tools/backlog/check.py` reads `docs/backlog/` and does not count here: it
     judges the backlog, not the change. A move seen before the verdict is handled the same
     way, and the verdict names both commits. A `REJECT` needs no `merged` made again.
   - Squash: `gh pr merge N --squash --match-head-commit <head sha>`, with the pull request's title
     and number as the subject, and as the body the issue's id and title, `Closes` and the issue
     number, and each distinct `Co-Authored-By:` line of the branch's commits
     (`git log --format='%(trailers:key=Co-Authored-By,only=true)' base..head`). The skeptic adds
     no line of its own: it wrote none of the change.
   - If `head` moved, start again from step 1.
   - Confirm: the pull request is merged and its issue is closed. The branch is left in place.

## Evidence that makes it reject

| # | Applies to | Observation |
|---|---|---|
| 1 | all | The acceptance command exits non-zero on `head`, or gives two different results in two runs. |
| 2 | all | A trace test that passes on `base` fails on `head`, in any build directory. |
| 3 | all but a fix whose issue says its traces may change | A trace file the port writes on `head` differs from the one it wrote on `base`, on any corpus line. A line no tool of `head` plays is listed under "Not checked". |
| 4 | fix | The acceptance command already passes on `base`: no failing test came first. |
| 5 | fix | A corpus line that was equal is not, or diverges earlier (`status.py --improved base` prints `worse than`). On a status file that is the base's, as under `Traces: unchanged`, that tool exits 1 with `no line better than`: this is not the row. |
| 6 | fix with no demo, or whose issue asks for the disassembly | For 1.4 and 1.5, where a `RECON:` line decides: the line is missing from the pull request or does not show the claim. Where the issue asks for the disassembly, where no source decides, and for 1.3D: the disassembly is missing, is not what the EXE holds at that address, or does not do what the C does. |
| 7 | refactor | `tools/check/covered.py base head` lists a changed line no corpus demo runs. |
| 8 | rename | `tools/check/bincmp.sh base head` reports a difference. |
| 9 | drawing | A named frame is not equal on `head`, was already equal on `base`, or `tools/frame/status.py` got worse. |
| 10 | non-simulation; another kind for the second sentence, where its issue lists what is "Tested by the acceptance command" | The change has no test of its own and its acceptance command does not run the new code. Or the acceptance command still passes after the skeptic breaks, in a scratch copy, one thing the issue says is tested or checked. One single change for each such sentence or table row, and for each case of a sentence that lists several (a bullet that states several results is such a sentence; where one case covers several names with the same stated result, one name is enough), made after the diff is read: a changed constant, a changed condition, a removed line, or a changed or missing file the check reads; a few added lines where the sentence cannot be broken otherwise (a counter for "one frame"). Where an earlier part of the command fails first and so hides the test of a case, that test is run alone and judged. Where the command is a chain of `&&` and one part needs a git checkout that a scratch copy lacks, or starts an emulator, the parts before it are run in the copy, and a part that fails is the command failing. A break needs the chain only up to the part that kills it. A break the compiler refuses shows no test: the case gets another that builds; where the case is itself something missing and the build is a part of the command, the failed build is the command failing. For "a trace that differs from DOS" the break is made in the simulation (the constant `krand` adds), not in the input or in loading: a port that leaves its demo or never ends makes each trace test wait out its limit, and the first such test is the failure: the run may be stopped there. For "a play that is not `identical` on the coverage build", and for a listed test that passes without the change and so sees no break of it, the break is one digit of a file that test reads. A part that reads commits and not the work tree (`bincmp.sh`) cannot see a break of the work tree: such a break is run through the parts before it, or is committed in the scratch worktree and run through the whole command. Where that part is one CTest test that comes after minutes of other tests, the command of that test (`ctest --show-only=json-v1`) is run alone for each break, and one of them through the whole chain. Where a stated value lives only in the check itself, changing it there counts. Where the issue says the acceptance command cannot see a thing, the break is judged by the check the issue names instead. For a table of cases that one test reads and that stops at its first failing row, a row is broken by a few added lines that give that row's input another result, the test's own command is run, and it must name that row; single changes of the code beyond one a row are notes. One change is repeated on what an earlier run left behind. The verdict quotes the issue for each survivor of such a break. Whatever else the skeptic breaks is a note, whether it survives or not, and is named with what the issue says of it, or with "the issue does not name it". Files a run downloads and checks by hash may be put back between runs. Use `tools/check/mutate.py` when `head` has it and the command needs no git checkout: its copy has none. It makes each break in the copy its control run built, which is the repeat. When its control run fails for a reason outside the change (exit 2), it is run again. Where the command needs a checkout (`git merge-base`), the breaks are made in one scratch worktree of `head` built once: each a replaced text, the build, the part that judges it, the file put back, and a control run that passes after each batch. Either way one break is then made by hand from a clean tree. Without it: confirm that the file changed, and for Python delete `__pycache__` before each run, or a stale `.pyc` hides the change; the repeat keeps `build/` and what else the run left. Some original files are not UTF-8: a script of the skeptic reads them as bytes or as Latin-1. |
| 11 | all | Game data in the diff: a GRP, CON, ART, MAP, EXE, shipped demo, anything derived from one, a memory or frame dump. Trace and checksum files are not game data. In the text of a pull request: disassembly beyond the instructions at the addresses its issue names and the few around each that show the claim. |
| 12 | all | A check made weaker and the issue did not ask for it: a mask, a removed or shortened corpus line, a status file that got worse, a new allowlist or `unreachable.txt` entry, a raised baseline, a disabled or skipped test, a loosened comparison. |
| 13 | all | A citation that does not say what the code or the sentence citing it says; a comment or a sentence the diff adds that the issue, the code, a run or its own citation contradicts; or a port used as evidence (EDuke32, xDuke, JFDuke3D, Rednukem, a `FIX_000nn` comment). `R13:` alone, with no EXE address, counts. |
| 14 | all | A new dependency: something the build fetches, a submodule, a package a workflow installs for the build. |
| 15 | all | A changed file the issue does not call for, unless the acceptance command or a rule of AGENTS.md needs it and the author's text says so. |
| 16 | all | A workflow that uses the `dn3d-data` runner and has a `pull_request` trigger, an action not pinned by commit, or a cache or upload step that can see game data. |
| 17 | all | New code breaks a rule of AGENTS.md sections 6 to 12 that a command can show. Always: a new source file without the SPDX line of its kind in its first two lines, a line over 100 columns in a new source file, a function or class that a new Python or shell file defines under a name of 30 characters or more (`grep -En '^ *(def\|class) +[A-Za-z_0-9]{30,}'`), a Python import outside the standard library. Also whatever `tools/check/` checks, once it exists. Sections 8 and 9 are otherwise checked for C only, by `style.py`. |
| 18 | all | The author's text carries no output and exit status of the acceptance command, or of a run its issue asks the pull request to show, or they differ from the skeptic's own. The exit status with the lines that carry the result (tests passed, `identical`, a count) is output. A listing made on an earlier commit does not stand for `head`. A run the issue does not ask for, shown on an earlier commit beside the run on `head`, is not judged. A commit id a tool prints for its base is no result: the author's base and the skeptic's differ once `master` has moved. |
| 19 | all | The skeptic could not run a command the issue or this file requires and that exists in `head`. The verdict is then `REJECT: not verified`. |
| 20 | all | `head` does not merge into the current `origin/master` without conflict. The author merges `master` into the branch; pushed history is not rewritten. |
| 21 | all | The change departs from what the issue states (a value, a flag, a file) and the author's text does not say so. A stated departure is a note, and the verdict asks for the issue text to be corrected. A fact the text states counts as said, also where its list of departures leaves it out: that list is then a note. So is a departure the text names that the issue, at the rules commit, asks for: the issue was settled after the text was written. |
| 22 | all | The acceptance command or a trace test fails on `head` merged into the current `origin/master`. The author merges `master` into the branch and answers. |
| 23 | all | The test of a tool that step 4 runs for this diff (`tools/oracle/selftest.sh`, a `test_*.py` or `*_test.sh` of a tool) passes on `base` and fails on `head`. |

What is not on the list and still looks wrong goes into the verdict as a note. A note does not
reject.

Rows 13 and 21 have a bound, as row 10 has. A sentence that holds for every input and environment
the issue describes, and fails only on ground it does not describe (an exported variable, a
read-only file, a path through a link), rejects when the change then writes outside what it says it
writes, or loses data. Otherwise it is a note, and the coordinator decides whether the issue gets a
sentence. Ground that the sentence names itself (a compiler, a system, a version) is described: a
sentence that is false there rejects. So is an event it names (a signal), at every moment it can
come, unless the sentence gives the limit. A sentence that states a limit is judged inside it: what
happens at the edge of the limit is a note. A sentence the issue gives word for word, true in one
plain reading and false in another, is a note: the coordinator makes the issue say which. A false
sentence of the author's text about something other than the acceptance command is a note too, and
so is one about what the command printed beside its result (a warning, a duration). A comment is
read in its place: one inside a test speaks of that test's run. A comment reworded, or a blank line
dropped, beside a line the issue changes is a note; what a comment says is judged like any
sentence the diff adds, new or reworded: a false one is row 13. An older comment that the change
makes false, in a file the issue does not let it touch, is a note: the coordinator gives it an
owner. In a file the diff changes, an older sentence that the diff makes false is the diff's:
row 13. Row 12 holds for a tool of the tree as for a test: a tool that on `head` exits 0 where
on `base` it refused (a play it no longer asks to be `identical`, an argument it no longer
rejects) is a loosened comparison, unless the issue asks for it. (Pull request 204.)

## Verdict

```
ACCEPT | REJECT | REJECT: not verified
base <sha>  head <sha>  rules <commit>
Reasons: <for a rejection: each row, what was seen, the sentence of the issue it contradicts>
<each command run, its exit status, the lines that matter>
<the rejection list word for word as step 2 wrote it, each item: seen | not seen>
Not checked: <what, and why>
Notes: <observations that are not on the list>
```

## Limits

- The skeptic never pushes to the branch, never fixes, and gives no advice beyond the evidence. It
  merges only as step 9 says, and never its own work. The author answers a rejection with a new
  commit and rewrites the pull request text so that it describes the branch as it is, without the
  history of its reviews. A text that carries that history is a note. A new skeptic starts
  again from step 1 with a fresh context.
- A skeptic can be wrong. The author answers a false reason in the pull request text with a command
  and its output, not with a commit; the next skeptic runs that command at step 7.
- A rejection whose every reason is in the pull request's text, and which the author does not
  dispute, needs no commit: the author replaces the text. The skeptic that rejected is then
  resumed, not replaced. The head it ran is still the head, so its runs stand, and so does what
  it judged at steps 2 to 6. It is given the commit of `master` that holds the rules by then,
  and is told that the author does not dispute. It reads the new text as step 7 says, runs
  again what it needs to judge that text, and goes on with steps 8 and 9; when `origin/master`
  has moved it does before the verdict what step 9 says of such a move. It keeps its copy of
  the text it judged, to hold the new one against. If the head has moved, a new skeptic
  starts from step 1, but for the one case of a merge of `origin/master` given below.
- A rejection whose cause is the issue (a value left open, a sentence nothing says is tested, a
  rule the issue contradicts) is answered in the issue text first, by an agent of the skeptics'
  kind that reviewed none of the rounds. After three rejections of one pull request that agent
  reads all the verdicts before a fourth round.
- A run the text shows on an earlier commit of the branch counts as shown when the text names
  that commit and the commits after it change no file the run reads (`git diff --stat` of the
  two). A run of the port counts too when `.text` and `.data` of `build/duke3d`, built in
  one path, are the same bytes on that commit and on `head`. So does a run of a test program;
  an `.exe` of MinGW is compared by its sections, since its header holds the link date and a
  checksum. The acceptance command may be shown in parts, each on a commit after which no
  file that part reads changed. (Pull request 200.)
- `tools/ci-runner/preflight.sh` is run on the runner only. Where the game files can be written
  it finds that out by making a file among them. The other steps of a workflow that cannot
  start before the merge are run by hand, in its order.
- The temporary volume is shared by every agent and can run full. A run that fails then is
  run again after `df` shows room; it is not a result. Builds and tools are run with
  `LC_ALL=C`: the machine's messages are translated otherwise, and a log is compared with the
  author's.
- `regen_test` times processes of its own. Under the load of other agents one of its cases
  can fail (`still running after 10 s`, seen once with a load of 7). When the diff touches
  neither `tools/oracle/` nor a file that test runs, the test is run again alone, and the
  verdict reports both runs. A second failure is a result.
- A case that takes its expected value from the code it checks (a constant both share, an
  import) does not check that value. Where the issue states the value, the one change of that
  case under row 10 is a change of that value (seen at pull request 194: a usage line).
- A script of the skeptic's that imports a tool of a tree runs with `python3 -B`: an import
  writes `__pycache__` into that tree otherwise. A corpus name holds a `/` (`1.5/demo1`): a
  script that keeps one trace per name makes the directory first.
- `tools/oracle/selftest.sh` starts two emulators at once. A brief that limits the emulators
  allows it by name when the diff touches `tools/oracle/dostrace.py` (pull request 195: a
  brief that did not left row 19 open).
- Under Wine a test that fails can leave files in the `Temp` directory of its prefix: after
  a break, look there when a sentence says what a failed run leaves (seen at pull request
  197). A table cell that says "not asked" is broken by making the test ask. The first run
  "from a clean tree" may be made in a second worktree of `head`, where the first holds a
  build the other steps need.
- Rows 2 and 22 compare a test with itself in one build directory: it passes there on `base`
  and fails there on `head` or in `merged`. Where `base` cannot make a build directory that
  `head` makes (a compiler the change brings in), a trace test that fails in it is neither
  row: the issue says which tests hold in that directory, and a failing test it does not
  name is reported, and the coordinator gives it an owner in the backlog before the pull
  request is accepted (seen at pull request 198: `frames_1.5/demo1` under Clang).
- Rows 3 and 10 reach a fix (since M3-08 and M3-10). A fix whose issue says `Traces:
  unchanged` claims what a refactor claims of the traces, and is held to it. A tool or a test
  that a fix adds is the instrument of its proof: what the issue lists as tested is broken as
  for non-simulation code.
- A sentence of a paragraph "Settled" or "Decided" that says what a case asserts is a thing
  the issue says is tested: row 10 breaks it. A string a case asserts as one (a reason with
  its line) is one thing: one change of it is enough.
- Under `Traces: unchanged` row 5 is judged by `status.py --check`, by the status file being
  the base's, and by the trace tests (pull request 199). `status.py --check` reads the form
  of the file: a changed tic passes it, and the replay test of that line fails.
- A proof table of a fix (the lines of `port.py` before and after) that the text shows on a
  commit before the branch's merge of `origin/master` is a run the issue does not ask for,
  unless the issue names it: the skeptic makes the table on `head` itself. A review does not
  run `status.py --write`: each line of `tests/corpus-status.txt` is held by its trace test,
  their set and order by `status.py --check`. `wineserver -k` exits 1 when no server is left
  under the prefix: not a failure. (Pull request 214.)
- A tool that a command starts can leave things of its own. After a run stopped by a signal,
  look in `TMPDIR` and at the processes, and delete what is left (pull request 199: a hang-up
  to the group left the copy of the install that `dostrace.py` makes, 713 MB). What the issue
  does not speak of is a note, and the coordinator gives it an owner.
- A test that the cross build runs and that reads `TMPDIR` alone writes in the machine's
  `/tmp` at every run under Wine, the unbroken ones included: row 13 where a sentence of the
  diff says otherwise, and the issue gives such a test `TEMP`. (Pull request 200.)
- Under Wine `TMPDIR` does not reach the program. A break that makes a test fall back to its
  default directory would write into the machine's `/tmp`: it is not made, and "Not checked"
  says so (pull request 197).
- When `origin/master` moves with code under a review and `head` no longer merges, that is
  row 20, at step 9 too. Where it is the one reason, the author merges `origin/master` into
  the branch (a merge, never a rebase) and replaces the text, and the same skeptic is resumed
  with the new head and the rules commit of that day. It checks that the branch gained that
  merge and nothing else (`git log --first-parent`; the second parent is a commit of
  `origin/master`); it reads, against both issues, each file git could not merge by itself
  (`git merge-tree --write-tree --name-only` of the old head and that commit names them),
  and no other file of the new head may differ from the tree that command writes. Then
  steps 3, 4 and 7 on the new head, the verdict and step 9. A break of row 10 stands where
  the file it changed has the same bytes in the new head; for each such file that has not,
  one break is made again. A sentence the diff adds is held again against what the merge
  brought: a build, a test or a tool that now runs the changed code. The text's run on the
  base may be that of the earlier base; it names its commit. (Pull request 200.)
- After a `REJECT`, when the commits the author adds change only files that a reason of the
  verdict names, or that a note of the verdict names and the issue, corrected since, adds to
  the change, the same skeptic is resumed with the new head and the rules commit of that
  day. It checks that nothing else changed (`git diff --name-only` of the two heads), adds an
  item to its list for each reason, reads that diff against the reasons and the issue as it
  now stands (step 5 for it, step 6 for a citation it adds), then steps 3, 4 and 7 on the new
  head, the verdict and step 9. A break of row 10 stands where the file it changed has the
  same bytes in the new head; for each such file that has not, one break is made again:
  one for the file, not each break it had. An answer that changes any other file gets a
  new skeptic from step 1. The runs of a `base`
  that did not change stand. A case the issue lists as not seen by the author is the
  skeptic's to make where a sentence of the new diff speaks of it: one place for each state
  the sentence tells apart (no file, a file closed, a file open and where it is held), the
  other places under "Not checked". A sentence the diff of the round does not change, which
  a run of a later round contradicts, is a note: the coordinator gives it an owner or says
  in the issue why it stays. (Pull request 200.)
- Row 10 where a listed thing can be broken by more than one single change and the issue
  names none: the skeptic fixes one before any is run, and gives the others it ran as notes.
  The coordinator then names the change in the issue. (Pull request 201.) A break that takes
  out a line whose number a test holds, an assertion a test names by file and line, blanks
  the line: the line deleted moves those after it and fails their tests too, which is a
  second change. (Pull request 208.)
- A review that stops before its verdict (a usage limit, a session that ends) is resumed by
  the coordinator in the same skeptic: nothing was posted, so no rejection is counted. A run
  that had ended with its status on disk stands where the head and the files it read are the
  same bytes; a run under way at the stop is made again whole; `merged` follows step 9.
  Worktrees under `/tmp` are deleted by the system after ten days. (Pull request 208.)
- Rows 13 and 21 reach ground the issue does not describe when the change, on that ground,
  does what a sentence of the issue says it never does: a tool said to write to one directory
  alone that writes outside it through a link. The issue shares the cause and is corrected
  with the answer. (Pull request 201.)
- A break run without the network (`unshare -rn`) has no loopback either until
  `ip link set lo up` has run in it: a test that waits on 127.0.0.1 else fails for another
  reason than the one it tests.
- `baseline.py --check` under the exception of AGENTS.md section 6. The tool exits 1 and
  prints, for warnings, the line the issue gives (the file, its count before and after) and
  no other. The skeptic takes the compiler's warnings of that file on `base` and on `head` as
  the tool takes them (the file's line of `build/compile_commands.json` without `-w` and its
  outputs, with the tool's `WARN_FLAGS`) and sees that each warning `head` has more stands on
  a line the issue makes equal to the source. Then that exit status is neither row 12 nor row
  17, and the verdict gives it as it is. A rise in another file, a warning more on another
  line, a count the issue does not give, or a long function more is those rows as before.
  (M3-04, M3-05.)
- Where the diff touches no file that a build compiles or a trace test reads, and the verdict
  says with which command that was seen, rows 2 and 3 and the trace tests of row 22 are
  judged by the diff and no build of the game is made: step 3's and step 4's trace tests
  and build directories are for the other diffs. The acceptance command still runs on
  `base`, on `head` twice and in `merged`. A source file that goes into a test program
  alone, and into no library the game links, is no file of the game for these rows: the test
  program is built and run, the traces are not taken again. (Pull requests 203, 200.) A
  trace test reads a file also through an import: `tools/trace/status.py`, which the tests
  of the labels `replay` and `own` run, imports `tools/check/baseline.py`. `git grep` for
  the name of the module, without its ending, shows it. (Pull request 207.)
- Row 13 and the moments of a signal: a sentence that says what a tool does after a signal
  is held at every moment the signal can come, the end of the tool included, when the tool
  has removed what it made and Python puts the default handlers back. That stretch is no
  edge of another limit: the sentence names it or is false there. The same holds for a
  signal the program raises itself, the `SIGABRT` of a failed assertion: a sentence on what
  a handler removes is held at each place an assertion can fail, a file open or not, on each
  system it names. (Pull requests 203, 200.)
- A sentence may give its limit by kind in place of a list of moments: it says that what it
  describes is a best effort and by what it fails (Python dropping an exception raised in a
  destructor, a file that is open under Wine). A run that shows a failure of a kind it names
  is then a note. How far to look: the moments the skeptic can name from the code (each call
  that waits, each step that sets up or removes something). A search by random timing is not
  asked; what one finds rejects a sentence that gives no limit of that kind, and is a note
  under one that does. A case the issue lists as not seen by the author that such a search
  alone reaches is not the skeptic's to make: it goes under "Not checked". (Pull request
  203: 7 of 3077 hang-ups, in windows of microseconds.)
- "Writes outside what it says it writes" (the bound of rows 13 and 21) is said of the
  change's own writes. A file the interpreter or a library writes for an environment
  variable of its own (`SSLKEYLOGFILE`, `PYTHONPYCACHEPREFIX`) is a note. (Pull request 201.)
- An acceptance command that downloads: the breaks of row 10 are made on copies without the
  network, not through `mutate.py`, and the review asks the address no more often than the
  command's own runs need (`head` from a clean tree, each `merged`), plus one copy for what
  it reads by hand, kept until the verdict. (Pull request 201.)
- When a reason to reject is in hand before `merged` has been run, `merged` is not run: the verdict
  says so under row 22, and the round that follows runs it. An emulator limit of a brief is held
  before the part of a command that starts emulators: the skeptic may stop its own run there and
  continue it, or run the parts in order with one environment, and says which. A script that a tool
  accepts and the issue's list of refusals leaves out is ground the issue does not describe. An
  older comment that heads a block the diff extends is read in its place: it is made false only when
  what it says of the thing it names no longer holds. A test that starts the port and handles no
  signal falls under no row: a note, and the coordinator gives it an owner. `frames_1.5/demo1`
  failed in `build-clang` on `master` until M5-03 was merged (pull request 258, `97763d7`); it
  passes there since, and a failure there is row 2 again. (Pull request 213.)
- A comment is read in its place: words that hold for another call or test of the command
  and not for the code they stand on are contradicted (row 13). The bound for a sentence of
  the issue with two readings covers the sentence word for word; a comment that says it
  with more words is read by its own letter. Where a brief gives one scratch worktree and
  the parts that judge a break, that stands for `mutate.py`. A thing that "Settled" adds to
  what a test looks at is broken as a listed thing. A change that takes an existing case
  off a path it ran before (a test that now always sets a variable) is a note for the
  coordinator, who settles it in the issue. (Pull request 215.)
- "X unless Y" in a comment or docstring states an exception: it says nothing of what
  the tool does once Y, and a stretch where Y goes unnoticed does not contradict it. A
  process the skeptic started is its own whatever its command line names: it may stop and
  continue it. When `origin/master` moved more than once, the files of step 9 are those of
  `git diff --name-only` from the commit `merged` was made from. (Pull request 213, second
  round.)
- A count of tests an issue gives is the head's: in `merged` it grows by what
  `origin/master` added, and the exit status judges. White space the issue asks for and no
  part of its command holds is read in the diff. `gh pr review` and `gh pr merge` are run
  without a pipe, so that their status is seen. (Pull request 217.)
- The breaks an issue asks of its author are shown to the coordinator; row 10 is the
  skeptic's own breaks. A break the text shows on a commit after which the file that judges
  it changed is a note, and the skeptic makes it on `head`. A break that "Settled" asks the
  answer to show is held as a run of row 18. Where an issue says a comment is read again
  against the code and a run, the reading and the run are the skeptic's. Before a round
  ends the skeptic keeps the checksums (`sha256sum`) of the traces it took: a resumed round
  holds a new head against them. Since `d4a5d5d` the tree keeps the port's traces itself
  (`DN3D_KEEP_TRACES=DIR` over the trace tests): row 3 is `diff -r` of two such
  directories where `base` has the tool. `gh pr view --json mergeable` can say `UNKNOWN`
  just after `origin/master` moved: `git merge-tree --write-tree` decides row 20. (Pull
  request 215, second round.)
- Row 3 keeps the port's traces from `build`; the other build directories are held by
  their trace tests. Row 11 for disassembly in the text is bounded by the routines the
  issue names, not by a list in a brief. A rule of AGENTS.md sections 6 to 12 that no
  command shows (zero-initialise, then assign) is read in the diff: a departure the issue
  does not ask for is a note, and the coordinator gives it an owner. (Pull request 221.)
- A sentence that says "a signal" with no list, in a file whose code names its signals, is
  read as those signals; what another signal does is a note. A test with a trace label
  that runs a changed test file is a trace test that reads the diff: row 3 is then run on
  both trees, not judged by the diff. (Pull request 222.)
- Step 6 reads a `RECON:` line with the preprocessor block it lies in: a line of a block
  the build of that version does not compile (`RECON: MAKEFILE:50-58` gives `WW2` to two
  other games alone) shows nothing of that EXE. Where a sentence says that a function
  reads or calls something, the cited line is reached from that function: its callers are
  read. A change inside a file the issue lists, which no sentence of "The change" describes
  and the text does not state, is a note where no assertion and nothing the issue speaks of
  changes; the coordinator names it in the issue. A case the issue words as two changes
  that go together is one break. (Pull request 223.)
- Where "Limits" lets the diff judge rows 2, 3 and 22 (pull requests 203, 200), a brief
  that asks for every trace test all the same asks for runs that cannot see the change:
  the skeptic says so in its notes and the coordinator's next brief of that kind does not
  ask. (Pull request 224.)
- In a round resumed after the branch gained a merge of `origin/master`, the trace tests
  of steps 3 and 4 run on the new base and on the new head: rows 2 and 3 compare those
  two. Where a sentence gives the order of what a process does as it ends ("printed by
  then"), a signal sent once the lines are seen proves nothing: the order is read in a
  trace of its system calls (`strace -e trace=write,rt_sigaction,rmdir,exit_group`). A
  message that resumes a skeptic says of the issue only what the issue says. (Pull
  request 222, second round.)
- Where a thing "Tested by the acceptance command" is an exit status of a tool for an
  argument (a line no play runs, given to `covered.py --reached`) and no single change of
  the tree gives that state, the break is made in the command: one argument changed, said
  in the verdict. A bullet of "Tested" is judged by the part it names as failing; what
  else it says of the break ("`ctest -L own` passes") is run where it costs one short run
  and goes under "Not checked" otherwise. A blank line that goes beside a line the issue's
  table names is a note by the bound under the table. (Pull request 227.)
- A sentence on what a shell script does after a signal is held at the moments between two
  of its commands too. Where one command starts a process and the next notes it (`&`, then
  `pid=$!`), the shell is held at the return of the fork by a tracer (`strace -e trace=clone
  -e inject=clone:delay_exit=2000000:when=N`) and the signal is sent meanwhile; plain runs
  aimed at that moment show how often it happens and are not needed for a reason. A cause
  that the verdict gives for what a run showed is read in a trace of the system calls, or is
  given as a reading. A sentence of "Settled" with two plain readings is a note, and the
  issue then says which. (Pull request 226.)
- A resumed round whose branch gained both a merge of `origin/master` and commits of an
  answer: the merge is checked first (`git merge-tree --write-tree`, as for pull request
  200), and the files of the answer are those `git diff --name-only` names from the merge
  commit to the new head. A break of row 10 stands where the file it changed and the files
  that judge it (the test, the list of tests) have the same bytes. Where the new head holds
  `origin/master` as it is, `head` and `merged` are one tree and its trace tests run once.
  Where the answer changes comments or docstrings alone (the code of the two heads the same
  with them taken out) and the merge brought no file that the change's tests read, the
  trace tests of the first round stand, said under "Not checked". A routine of the EXE is
  read from its entry to its last `ret` (`tools/tracespike/ledis.py`): a scan for the
  byte of a call is no list of calls. (Pull request 223, second round.)
- Where an early part of the acceptance command stops every change of a file (a count
  that `converge.py` takes of its tokens), a thing the issue gives to a later part (the
  corpus traces) is judged by that part alone, run by hand, and the verdict says so. A
  range of `RECON:` lines in the text that ends one line short of a changed line, where
  the issue's row holds that line, is a note. One sentence that many allowlist lines share
  is read by its letter on each line. A `git fetch` that fails on the network is run again:
  it is no result. (Pull request 225.)
- Where rows 2, 3 and 22 are judged by the diff, `tools/check/baseline.py --check` is not run
  either: it configures a build directory of the game, and it measures files under
  `Engine/src/` and `Game/src/`, none of which such a diff touches. It goes under "Not
  checked" with that reason and is no case of row 19. A control run that leaves `git status
  --porcelain` empty does not take "clean" from the tree a break is then made in. (Pull
  request 229.)
- Where the answer to a `REJECT` changes only files that no build compiles and no test of
  CTest starts or reads (shown by `git grep` of their names over `CMakeLists.txt`, `tests/`
  and the tools the tests start), steps 3 and 4 are not run again on the new head: the
  first round's runs and checksums stand, said under "Not checked"; the acceptance command
  and what it starts are run again. A sentence that states a limit (what can be lost, and
  what then happens) is held by runs that reach the limit: plain runs aimed at the moment,
  counted, with the cause read in a trace of the system calls for some of them; a held run
  cannot reach a limit that lies after the hold. The return of a `wait` is held as a fork is
  (`strace -e trace=wait4 -e inject=wait4:delay_exit=2000000:when=K`, K read in a trace of a
  whole run, and `sh -x` to show what the trap read). `strace -f` splits a call into
  `<unfinished ...>` and `resumed`: a pattern of a script takes both. After the merge the
  tree of the squash commit is held against the tree `git merge-tree --write-tree` wrote
  for `origin/master` and `head` (`git rev-parse <commit>^{tree}`). (Pull request 226,
  second round.)
- Where an issue asks for the disassembly of a range "with each line's meaning", the lines
  the proof rests on carry one: a store, a read, a branch the argument follows. A push of the
  prologue, or the load of an operand the argument does not use, may stand without, and that
  is a note; a meaning that is wrong, or a line the issue's own reading names left without
  one, is row 6. A checker that step 4 names and `head` does not have (`tools/frame/status.py`
  until an issue of M5 brings it; `ctest -L selfframes` is what the tree has) goes under "Not
  checked" in one line. `converge.py --self-test`, `covered.py --self-test` and `baseline.py
  --self-test` are tests of a tool in the sense of step 4: an allowlist file and
  `converge.json` are read by the checker, not run by it, and a diff that changes only them
  does not ask for the self-test. A sentence of an issue that says no play reaches a line can
  be held with `covered.py --reached "FILE:LINE=TEXT"` (four to seven minutes): `not
  executed` and exit 1 is then what the issue says. Where the issue leaves the value of a
  stack word on entry open, the frame of the caller and of the routine called before it say
  how old the word can be: read them, and say what was not looked for. (Pull request 231.)
- A thing under "Tested by the acceptance command" that names a state and not a change
  ("`build-uchar` has plain `char` unsigned") can be undone by several single changes. The
  skeptic fixes one before any is run; another that survives is a note, with what the
  command then still holds, and the coordinator puts it under "Not tested by it". An older
  comment that heads a block whose end the diff moves is read by its place: true of the block
  as it now ends, it stands; false of it, it is row 13 by the bound under the table. The
  break "by hand from a clean tree" of row 10 may take a worktree of its own. Where a merge
  puts tests into a build directory, the command of an older, merged issue that judges the
  names of the tests there can stop passing: the skeptic says so in a note and the
  coordinator records it in that issue. (Pull request 232.)
- A run the text shows on an earlier commit, where the commits after it change a file the
  run reads in comments or docstrings alone (the code the same with them taken out): it
  counts as shown when the text or the issue names that commit and the change, and the
  acceptance command is shown on `head`. A thing under "Tested by the acceptance command"
  that names several files and no change (a script, a configuration, a trace and a status
  line) is broken once per file, each judged by the part that reads it. A sentence the issue
  gives word for word for a comment is held against the source, the EXE and the port: true
  of the first two and not yet of the port, with the issue that mends it named, it is a
  note; the coordinator records it. (Pull request 237.)
- A line number of a `RECON:` file is the one `sed -n` and `grep -n` give. A script reads the
  file as bytes and splits at the line feed alone: `GAME.C` holds four carriage returns that
  stand alone (lines 7149, 7150, 7338, 7339) and `MENUES.C` one (line 528), and Python's text
  mode counts each as a line end: `GAME.C` then stands four lines off from line 7340 on, and
  five rows of a table looked wrong that were right. A skeptic that stops its own run to hold a
  brief's limit of emulators stops it at the `tools/oracle/dostrace.py` that carries `--boot`
  and nowhere else: a hold at a script that calls `tools/oracle/mkboot.sh` stopped a download,
  and a hold at every `dostrace.py` caught the test `oracle_tools`, which calls that tool
  without game files; three runs were lost so. The break by hand from a clean tree that row 10
  asks for may have a worktree of its own. (Pull request 239.)
- A citation of an EXE address that an older, reviewed line of the same file already carries
  in the same words is not read again in the EXE where the brief says so: it goes under "Not
  checked" with the issue that read it. Where a thing under "Tested by the acceptance
  command" names no single change ("the build"), the skeptic picks one and says which.
  (Pull request 241.)
- `converge.py FILE` prints the hunks that are not allowed and no other: to hold an allowlist
  against the hunks the tool counts as allowed, a script of the skeptic calls
  `converge.compare`. The compiler's lines as `baseline.py` takes them need
  `build/compile_commands.json`, which the tool's own configure writes: `baseline.py --print`
  runs in a tree before its warnings are read. The checkers are run with `python3 -B`, so
  that no `__pycache__` is left in `head`. Where one break per line meets a line that does
  not compile alone, the parts of the command that need no build judge it. (Pull request
  242.)
- Where the issue words a break for a row that has two lines, the skeptic changes one of them and
  says which. With Clang `frames_1.5/demo1` stopped at its first difference on `master` until M5-03
  was merged (pull request 258, `97763d7`), and the frames after it were compared by no test; since
  that merge the Clang build compares all of them. (Pull request 244.)
- An older sentence of a changed file that the diff makes false is row 13 wherever the file
  is one of the diff's; in a file the diff does not change it is a note that names the file,
  and the corrected issue adds the file or names an owner. A comment that heads a block the
  diff extends, and an elliptical one read by the grammar of the lines above it, were counted
  as reasons and the coordinator read them so. Where a break of the step-2 list cannot be
  made as worded (the named call does not link in the test), an equivalent change is made
  and the mark says so. A `merged` that was made and not run, a reason being in hand, is
  named in the verdict with its commit. A docstring's "removed on every way out" is held
  for a tool that ends by itself; a signal the tool does not handle is a note. (Pull request
  243.)
- A resumed round on an answer that changes comments and docstrings alone: the skeptic shows that it
  is one (each C file the same bytes with comments out, `gcc -fpreprocessed -dD -E -P` and `cmp`;
  each Python file the same syntax tree with docstrings out) and says which compiled bytes differ
  all the same (the line numbers assertions print). Then step 4 of the first round stands: the other
  build directories and the kept traces are not run again, and the verdict says so under "What
  stands". Steps 3 and 7 are run on the new head. An answer that changes one token of code is not
  such an answer. A skeptic that rejects keeps its notes and its logs, and in the notes the sha256
  list of the base's traces: the traces are deleted, and a resumed round holds row 3 against that
  list. The break by hand from a clean tree is made once in a resumed round, for one file the answer
  changes. (Pull request 243, second round.)
- The rules do not change under a running skeptic: it reads them at the commit it was given.
  One case did happen: the coordinator found a sentence of the issue false while the review
  ran, corrected it and sent the skeptic the new rules commit with the sentence. The skeptic
  then reads the changed hunks of the issue, keeps its step-2 list as written, and names
  both commits in the verdict, the new one on its second line. (Pull request 241.)
- An older sentence in a file the diff changes, which the diff makes false, is the diff's (the bound
  of row 13); where the issue names that sentence under "Not here" and says it stays, the issue
  holds: the sentence is a note, and the coordinator gives it an owner. `wineserver -k` exits 0 when
  it found a server and 1 when none was left: neither is a failure. The labels `retail` and `own`
  also hold tests that play no trace (`version_grps`, `script_1.5`, `record_bytes_*`,
  `demo_version`). `tools/check/covered.py` can list nothing for a diff that changes no file of
  `tools/check/simfiles.txt`: a brief does not ask for it there. A run of the trace tests under
  `DN3D_KEEP_TRACES` is a run of step 4's trace tests in that build directory: row 3 does not cost a
  further play of them. (Pull request 252.)
- Row 23 came from pull request 253: the self-test of the oracle held a checksum that the change
  moves, failed on the head, and no row named it. A file a tool runs is also a file it imports:
  `tools/oracle/dostrace.py` imports `tools/trace/tracelib.py`, so a diff of that file runs
  `tools/oracle/selftest.sh`. A word of an older sentence that counts what the diff takes away
  (`too`, `both`, a number) is made false by the diff: row 13. Where the issue's "The proof" asks
  the text to show cited lines, a missing one is row 6, for a fix that has a failing demo too.
  `git checkout <base> -- FILE` stages the file: such a break is put back with
  `git checkout <head> -- FILE`. `regen.py` writes nothing to a redirected file until it ends. (Pull
  request 253, first round.)
- A bullet of "Tested by the acceptance command" that gives two results is two breaks. A break the
  compiler refuses stops the whole command at its build: the parts the issue names, run alone, judge
  it, and the verdict says so. The body of the squash commit has the form of the squash before it on
  `master`: the issue's id and title, an empty line, `Closes` and the number, an empty line, the
  trailers. (Pull request 257.)
- In a resumed round a long run that the issue asks for once (the whole `regen.sh --check`) stands
  when neither the answer nor `master` since the base changes a file that run reads: the verdict
  lists those files under "What stands". Where the answer changes no file a build compiles, the
  corpus plays of the other build directories and the kept traces stand too; the tests that read a
  changed file are run again in `build`, with the command, the checkers and `merged`. An item of the
  step-2 list written against a sentence of the issue that was corrected since is held against the
  issue as it now stands, and the verdict says which items those are.
  `tools/oracle/roundtrip_test.sh` is a test of a tool that no CTest label has: row 23 runs it for a
  diff of a file `tools/oracle/dostrace.py` reads. The acceptance command on `master` after the
  merge is the coordinator's run, not a part of step 9. (Pull request 253, second round.)
- `tools/check/style-allow.txt` is read by `style.py` as an allowlist file is by `converge.py`: a
  diff of it is no diff of a tool, and row 23 runs no test for it. A failure a brief calls known on
  `base` is shown by a run of the review where the build costs a minute. A break the issue gives to
  an early part of the command is run through the whole command, which stops there within seconds,
  and then through the parts alone. (Pull request 259.)
- No build compiles `CMakeLists.txt` and every build is made from it: a diff of it alone is not one
  that lets the diff judge rows 2, 3 and 22, and every build directory is made and played. A break
  that changes what a build directory registers leaves its generated test files until the next
  configure: after such a break is put back, configure again before a `ctest` by hand there. A
  listing (`ctest -N`) starts nothing and is no run. (Pull request 261.)
- A diff that no build compiles and no test reads: `tools/trace/status.py --check` and
  `tools/frame/status.py --check` play nothing and are run with the other checkers. A break of a
  command that fetches (`fetch_refs.sh`) is made in a scratch tree that holds a copy of `build/refs`
  of `head`: the runs on `head` ask the network, the breaks do not. A line over 100 columns that a
  diff adds to an older file is the note step 4 makes of it, whatever a brief says. (Pull request
  263.)
- A diff that makes a build hold something of its commit (its id, a date, a path of its tree) is
  held against `bincmp.sh`, which builds two commits and wants their objects equal:
  `sh tools/check/bincmp.sh HEAD TWIN` exits 0 with `bincmp: N objects equal`, for TWIN a second
  commit of the tree of `head` (`git commit-tree -p HEAD`, kept local: no push and no change of
  history). Where the diff changes `bincmp.sh` itself, `sh tools/check/bincmp.sh --self-test` is run
  whole on `head` (21 builds, about 20 minutes) and `sh tools/check/gitenv_test.sh` after it, never
  both at once. (Pull request 260.)
- A disassembly in a pull request's text (row 6): the heading of a block is the meaning of its first
  line, and a push, a pop, a compare or a jump whose meaning stands on the line beside it needs none
  of its own; a line the issue's reading names has one, and no meaning is wrong. A file name that
  the public source holds too is no game data where the text names it (row 11). Where other pull
  requests are in review, the runs in `merged` may be left to the end, after a fetch: a `merged`
  made first is often made twice. (Pull request 267.)
- Row 13 on an older sentence of a changed file: a sentence that stays true of its function taken
  alone and is false for every caller the tree has after the diff (a function "reads the variable at
  its first call", and each caller now calls another function first, which reads it) is made false,
  and is a reason. A number in a comment that the line beside it contradicts by more than rounding
  (an angle four units off its vector's) is false, not inexact. Where the issue gave the words, the
  verdict says so and the coordinator corrects the issue first. The comments of a script on the play
  it makes (a sprite, a sector, a tic) are held against the issue's measurement: a build that prints
  game state is not asked; a skeptic that makes one deletes its log and says so. A tool test that
  only reads a data file the diff adds a line to (`roundtrip_test.sh` and `tests/corpus.txt`) is not
  due, unless the diff changes the line it plays. (Pull requests 271 and 272.)
- The verdict of a resumed round keeps its first two lines as the format gives them, with the head
  and the rules commit of the round. A paragraph after them names the round and, for each earlier
  round, its head, its rules commit and what it decided. "What stands" comes after the commands and
  before the list. (Pull request 260, second round.)
- Where the one file an answer changes outside comments is a test, the break by hand of the resumed
  round is a break of the code that the test judges, one the head of the first round let pass. A
  `git fetch` straight before the verdict is posted lets it name the commit the merge is made on.
  (Pull request 272, second round.)
- Since M7-01 the build holds the version `git describe --tags --always --dirty` gives: a merge left
  uncommitted in `merged` builds a `-dirty` version. The merge of step 1 is committed there in every
  review (`git commit -q -m merged`), and never pushed. Words the issue gives that hold in one plain
  reading of two (the line of a statement for the line of its `if`; an instruction of a callee under
  the caller's name) are a note; a reason needs them false in every reading. A disassembly that
  folds lines the issue's reading does not name into one (the pushes of a prologue) is a note.
  `fetch_refs.sh` prints nothing once `build/refs` is there: where a break stopped is read by
  running the parts of the command alone. (Pull request 273.)
- Where the issue asks the text for "the code references to" an address, the list is every
  instruction of the object whose operand is the address; one left out that contradicts no claim of
  the text is a note. An older line of a changed file that the change makes read past an object it
  narrows has no row: it is the first note of the verdict, with the runs that show it, and the
  coordinator settles it in the issue before the next round. (Pull request 274.)
- `style.py --check BASE` refuses a row of `style-allow.txt` whose count lies under what the tree
  has and passes one whose count lies over it: a row the change lowers is held against
  `style.py --print` on `head`. Since M3-37 the port writes 128 traces (123 of 1.5, 5 of `own/`);
  `covered.py` plays the lines that the status file calls equal, 127 at `ce8b3d5`. A script of the
  review is not named after a module of Python's library: a `dis.py` beside it was imported for
  `dis` when `ledis.py` loaded capstone. (Pull request 276.)
- Since M5-21 the port writes 129 traces (123 of 1.5, 6 of `own/`). A count of emulators taken
  before a command that starts one holds the limit only for that moment: where the command starts
  its emulator minutes later, the count is taken again by running the parts in order, or the verdict
  says that it was not. A brief that says what `origin/master` gained since the branch was made is
  held against `git merge-base`: a commit the base already holds is not such a gain. (Pull request
  275.)
- A resumed round whose branch gained the commits of an answer first and a merge of `origin/master`
  after them: the answer is the diff from the old head to the last commit before the merge, and the
  merge is checked as for pull request 200 with that commit as the old head. Where the merge changed
  the file of a break or a file that judges it, the breaks are made again, all of them: deciding one
  by one which stands costs more than making them. An item of the first list that quotes a count of
  the commit the issue names is held against the issue's own words for it ("the line of the base"),
  since a merge of `master` moves the count. The tests of `build-mingw` can leave a Wine server on
  its prefix: the first `wineserver -k` then exits 0 and a second exits 1. (Pull request 274, second
  round.)
- Where the issue gives each break word for word, the breaks are fixed at step 2 and run after the
  diff is read. `baseline.py --check` and `--print` configure `build` of the tree they run in: they
  are run after that tree's acceptance runs. `gh pr view --json mergeable` can say `UNKNOWN` after
  `origin/master` moved: `git merge-tree --write-tree` decides row 20. (Pull request 277.)
- Where the issue asks for a disassembly beside the source's lines and not "with each line's
  meaning", one paragraph under the listing that names each address and says what the instructions
  do is the meaning of its lines; what the issue's reading says of a line and the paragraph leaves
  out is a note. A bullet under "Tested by the acceptance command" that names no single change
  ("that nothing else changed") is broken by a change of the skeptic's choice that the tests must
  see, fixed at step 2, and is a note on the issue. `DN3D_KEEP_TRACES=DIR` may stand in the
  environment of a whole acceptance command: the command exits as without it, and `DIR` then holds
  the traces of the plays it ran (129 on `45031b1`, 123 under `1.5/` and 6 under `own/`; the
  coordinator, 2026-12-27). (Pull request 278.)
- Where the acceptance command downloads (`fetch_refs.sh`), the tree of the break by hand may be
  given a copy of `build/refs` of `head`: the network is asked once for each tree of step 1.
  Citations of one form (24 allowlist lines that each cite the definition line of a function) are
  read by a script, all of them; step 6's ten are for the others. A list of units that an issue
  derives from the calls can be derived again with the `units` of `tools/check/converge.py` in a
  second: where that is cheaper than samples, the whole is held. A count of the issue with two
  readings (the unit names of two files, the units that hold a hunk) is a note. (Pull request 289.)
- A drawing issue whose frames all keep their status (a removal no frame shows) does not fit row 9
  by its letter. It is held by the frame tests passing on `base` and on `head`, by no file under
  `tests/` differing, and by `tools/frame/status.py --improved base` exiting 1 with
  `no frame better than`, which the text shows and does not call passed. Breaks of one file that the
  same tests judge may run in one script of the skeptic's that puts the file back with
  `git checkout --` between them: one git command per shell call is a rule for the shell call, not
  for a script. A control is the whole acceptance command unless the issue names a part. (Pull
  request 290.)
- Row 2 in `build-clang`, `build-uchar` and `build-mingw`: where every test passes there on `head`,
  `base` is not built there; a test that passes on `head` cannot be one that got worse. A sentence
  of an issue on what the build prints is held against the compiler it names; where it names none
  and holds for GCC alone, that is a note: Clang prints, with the build's own flags, warnings that
  `baseline.py`, which counts with GCC, does not see. A sentence on "the `REF` lines" of a table is
  held against the lines of the hunks; where another cited line lies in a branch the 1.5 build
  leaves out, that is a note when the claim holds on the line the build compiles. (Pull request
  292.)
- A sentence that an issue gives word for word for a comment, with two plain readings, one that the
  code bears out and one that a run shows false, is a note with that run; the coordinator has the
  comment corrected by a later issue. An EXE address that a comment cites for a sequence of
  instructions is held as the address where the sequence starts: "one line off" of step 6 is for an
  address outside what the comment describes. `covered.py` leaves `build-cov` in the tree it runs in
  and `baseline.py` writes `build/compile_commands.json`; git ignores both, and a clean tree is
  `git status --porcelain` printing nothing. A script that imports `tools/tracespike/ledis.py` and
  is kept outside that directory puts the directory on `sys.path` itself. (Pull request 294.)
- `style.py --check BASE` holds a row of `tools/check/style-allow.txt` only where the count rose
  above the base's: a row whose count fell is held against `style.py --print` on `head`, which gives
  the row's number. A row of that file is a line of a data file, over 100 columns by its form: the
  note of step 4 on a long line added to an older file is not owed for it. A break by hand in a file
  that is not UTF-8 is made with `sed -i` by line number. (Pull request 295.)
- The `git fetch origin` and the `git worktree add` of step 1 run from the main checkout, as the
  `gh` call that reads the head sha does: they change no file of it. A changed line whose one source
  line stands in a branch that the build of that version leaves out is judged by what the issue says
  of it; where the issue says nothing, it is a note. The trace tests of step 3 may run as several
  `ctest` calls that share one `DN3D_KEEP_TRACES` directory. (Pull request 297.)
- A range of EXE addresses that a comment cites for two or three instructions holds, where the EXE
  interleaves, other instructions between them; a range of source lines can hold other lines between
  the ones the comment speaks of. When both ends of the range show the claim and the issue gives the
  range, it is a note and no citation off its line. (Pull requests 299 and 300.)
- A listing an issue asks the pull request to show (`git diff --stat`, `git diff --name-status`) is
  held by what it prints against the skeptic's own; it owes no exit status, and row 18 is not read
  against it. (Pull request 298.)
- A commit that reaches `master` between the fetch of step 9 and the merge shows in the squash's
  parent. The final message names it with what `git diff --name-only` gives for it: under `docs/` or
  `AGENTS.md` alone, `merged` stands; else the coordinator's run of the acceptance command on
  `master` is the check, and the skeptic says so. `style.py --check BASE` passes a row of
  `style-allow.txt` set under the tree's count where that count fell below the base's: the bullet of
  pull request 276 speaks of a count above the base's, the one of pull request 295 of the rest. A
  bounded wait for a script of the review: `timeout N tail --pid=PID -f /dev/null`. (Pull request
  300.)
- For a fix or a refactor whose issue says `Traces: unchanged`,
  `tools/frame/status.py --improved base` exits 1 with `no frame better than`, as
  `tools/trace/status.py --improved base` does with `no line better than` (row 5): neither is a
  finding, and the text shows each without calling it passed. The pid of a bounded wait is the one
  the shell gave for the run (`$!` in the call that started it) or one found by a pattern that names
  the review's own directory: a pattern that is a bare command line (`ctest`) can find another
  agent's process. (Pull request 302.)
- `origin/master` can move with code after `merged` was made and before the verdict, not only at
  step 9: `merged` is then made again on the new `origin/master` and run again, as step 9 says for
  its own moment, and the final message names both. In the shell of this machine (zsh) `status` is a
  read-only name: an exit status is kept as `rc=$?`, or in an `sh` script. `wineserver -k` exits 1
  when no server is left under its prefix: that is the expected status. A comment that the issue
  gives word for word and that holds in one reading of two is a note (the bounds of rows 13 and 21:
  the words are the issue's); the verdict gives both readings, and the coordinator has the next
  issue that changes the file word it. (Pull request 301.)
- An allowlist line of the reason `pointer` covers the cast that its pointer type forces on the same
  lines (`(uint8_t**)` on a `short *` where `allocache` takes `uint8_t **`): the hunk is still the
  one change the words name, and the verdict says which cast. Words of an allowlist line that the
  issue gives and that hold in one reading of two (`FP_OFF of each` for `FP_OFF(lzwinbuf)+4`) are a
  note, as for a comment (pull request 301). For a diff that no build compiles and no test reads,
  `tools/trace/status.py --check` and `tools/frame/status.py --check` are still run (pull request
  263), whatever list of checkers a brief gives; the worktree in which the change is made again gets
  a copy of `build/refs` of `head`, so that the network is asked once for each tree of step 1. (Pull
  request 310.)
- That no test reads a data file of `tools/check` is shown by `git grep` of the file's name and of
  the name of the tool that reads it over `head` without `docs/`.
  `git grep -n -e converge -e tools/check` over `CMakeLists.txt` prints its comment on
  `tools/check/covered.py` and names no test: that line is no finding. (Pull request 318.)
- Worktrees of one repository share its refs: another agent's fetch moves `origin/master` under a
  review. The commit is read with `git rev-parse origin/master` where it is used, and the verdict
  names the one `merged` was made from. In `build-clang` the labels are those of `build-uchar`.
  Where "The proof" of an issue asks for `ctest -L unit` in a build directory and says nothing of
  `DN3D_GAMEFILES`, it runs with the variable unset. A column of seconds in an issue's table is no
  result. The trace tests leave `__pycache__` under `tools/` in the tree they run in, which git
  ignores, as `build-cov` (pull request 294). (Pull request 317.)
- A resumed skeptic that has slipped (a commit message of the branch read at step 7, where the title
  and the `Co-Authored-By:` lines of step 9 are all it may read) says so in the verdict, with the
  runs made before the slip and after it; the coordinator judges whether the round stands. A wait of
  the skeptic's takes the process it started from `$!`, never from `pgrep -f`, whose pattern the
  process of another agent may match. (Pull request 304.)
- Where the acceptance command itself plays the corpus, its first run on `head` keeps the traces of
  rows 2 and 3 (pull request 278): a brief that asks for a kept run beside the two runs of the
  command asks for no third play. "A control before the first break" is one run of the whole command
  before the first break, also where the issue says "before the first that builds". (Pull request
  323.)
- A skeptic that accepts what a later check shows to be wrong is a defect of this file: the fix is
  a new line in the table.
