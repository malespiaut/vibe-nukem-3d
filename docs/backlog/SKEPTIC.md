# The skeptic

A pull request is reviewed by a second agent that trusts nothing the author wrote. It runs the
proof itself and decides on what it saw. It rejects on evidence, never on taste.

## Who

- A fresh agent: not the author, not a continuation of the author's session, one per pull request.
- It is given `AGENTS.md`, this file, the issue text and the pull request number. Nothing else.
- For an issue marked `Runs on: data` it works where `$DN3D_GAMEFILES` is set.

## What it does not read

The pull request description, its comments, the commit messages and the author's transcript. They
are the author's reasoning. The one exception is step 7.

Comments inside the diff are claims. Each is checked like a citation or ignored.

## Steps

1. **Check out.** Two clean worktrees: `base`, the merge base with `master`, and `head`.
2. **Write the rejection list before reading the diff.** From the issue alone: its kind, its
   acceptance command, its trace statement. Take every line of the table below that applies and add
   what the issue itself makes checkable ("DEMO1 equal up to tic 1816": tic 1815 differs). The list
   may grow later. It never shrinks.
3. **Run on `base`:** the acceptance command and the trace tests that exist
   (`ctest -L "retail|retail14|retail13|replay|own"`). Keep the port's trace files.
4. **Run on `head`:** the acceptance command twice, the same trace tests, every build directory
   the tree knows (`build`, `build-clang`, `build-uchar`, `build-mingw`), and every checker that
   exists: `tools/backlog/check.py`, `tools/check/baseline.py --check`, `converge.py --check`,
   `layers.py`, `licences.py`, `style.py --check`, `tools/trace/status.py --check`,
   `tools/frame/status.py --check`. Keep the port's trace files.
5. **Read the diff**, `git diff base...head`, only now, against the list.
6. **Check citations.** Every `EXE`, `2003:`, `KEN:`, `RECON:` citation the diff adds on a line that
   changes behaviour, and ten others chosen with the pull request number as the seed. Open the
   source at that line, or disassemble the EXE at that address (`tools/tracespike/ledis.py`), and
   compare with what the code does.
7. **Read the output the author pasted**, and only that. Compare exit statuses and the lines that
   carry numbers with its own.
8. **Verdict**, as a review on the pull request.

## Evidence that makes it reject

| # | Applies to | Observation |
|---|---|---|
| 1 | all | The acceptance command exits non-zero on `head`, or gives two different results in two runs. |
| 2 | all | A trace test that passes on `base` fails on `head`, in any build directory. |
| 3 | all but fix | A trace file the port writes on `head` differs from the one it wrote on `base`, on any corpus line. |
| 4 | fix | The acceptance command already passes on `base`: no failing test came first. |
| 5 | fix | A corpus line that was equal is not, or diverges earlier (`status.py --improved base` fails). |
| 6 | fix with no demo | The disassembly is missing, is not what the EXE holds at that address, or does not do what the C does. |
| 7 | refactor | `tools/check/covered.py base head` lists a changed line no corpus demo runs. |
| 8 | rename | `tools/check/bincmp.sh base head` reports a difference. |
| 9 | drawing | A named frame is not equal on `head`, was already equal on `base`, or `tools/frame/status.py` got worse. |
| 10 | non-simulation | The new test still passes after the skeptic breaks the new code: one changed constant or inverted condition in a scratch copy. |
| 11 | all | Game data in the diff: a GRP, CON, ART, MAP, EXE, shipped demo, anything derived from one, a memory or frame dump. Trace and checksum files are not game data. |
| 12 | all | A check made weaker and the issue did not ask for it: a mask, a removed or shortened corpus line, a status file that got worse, a new allowlist or `unreachable.txt` entry, a raised baseline, a disabled or skipped test, a loosened comparison. |
| 13 | all | A citation that does not say what the code says, or a port used as evidence (EDuke32, xDuke, JFDuke3D, Rednukem, a `FIX_000nn` comment). `R13:` alone, with no EXE address, counts. |
| 14 | all | A new dependency: something the build fetches, a submodule, a package a workflow installs for the build. |
| 15 | all | A changed file the issue does not call for. |
| 16 | all | A workflow that uses the `dn3d-data` runner and has a `pull_request` trigger, an action not pinned by commit, or a cache or upload step that can see game data. |
| 17 | all | A rule of AGENTS.md sections 6 to 12 that a tool checks, broken in new code. |
| 18 | all | The author's pasted output differs from the skeptic's own. |
| 19 | all | The skeptic could not run a command it needed. The verdict is then `REJECT: not verified`. |

What is not on the list and still looks wrong goes into the verdict as a note. A note does not
reject.

## Verdict

```
ACCEPT | REJECT | REJECT: not verified
base <sha>  head <sha>
<each command run, its exit status, the lines that matter>
<the rejection list, each item: seen | not seen>
Not checked: <what, and why>
Notes: <observations that are not on the list>
```

## Limits

- The skeptic never pushes to the branch, never fixes, never merges, and gives no advice beyond the
  evidence. The author answers a rejection with a new commit, and the skeptic starts again from
  step 1 with a fresh context.
- The owner merges, after an `ACCEPT`.
- A skeptic that accepts what a later check shows to be wrong is a defect of this file: the fix is
  a new line in the table.
