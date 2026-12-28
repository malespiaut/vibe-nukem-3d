# Backlog

Twelve milestones, in order. Each file holds a milestone's exit test and its issues.

| # | File | Ends when |
|---|---|---|
| M1 | `M01-oracle.md` | the port equals the 1.5 EXE on its three demos, tested by one command; the oracle regenerates the committed traces |
| M2 | `M02-platform.md` | strict C17, SDL3 alone behind a platform layer, built on three systems by GitHub |
| M3 | `M03-simulation.md` | every simulation file equals the 1.5 source text; traces equal on demos, replays over all maps and own demos, in four builds |
| M4 | `M04-v14.md` | the same for the 1.4 EXE |
| M5 | `M05-drawing.md` | every named frame and the start-up palettes equal the EXE, 1.5 and 1.4 |
| M6 | `M06-files-sound.md` | savegames and config go both ways; sound calls and OPL writes equal; hostile files refused |
| M7 | `M07-release.md` | a tag publishes packages for three systems; the Linux one plays the retail demos on the local runner |
| M8 | `M08-v13d.md` | the same as M3, M5 and M6 for the registered 1.3D EXE |
| M9 | `M09-shareware.md` | shareware 1.3D equal; GitHub's machines play its demos in the build and from each package |
| M10 | `M10-network.md` | four clients stay in step under injected loss, equal to DOS; master server |
| M11 | `M11-readability.md` | original files follow the style rules; every trace still equal |
| M12 | `M12-setup.md` | a setup tool writes the original config format |

## An issue

```
## M1-03 Title, at most 70 characters

- Kind: refactor | fix | non-simulation | rename | drawing     (AGENTS.md, section 5)
- Depends: none | M1-01, M1-02
- Traces: unchanged | unchanged: why | may change: why
- Acceptance: `one command that exits 0`
- Runs on: any | data                                           (data: needs $DN3D_GAMEFILES)

What to do, with the citations and numbers the agent needs. What is not part of it.
```

One issue is one pull request, written by an agent that has read `AGENTS.md` and the issue, and
reviewed as `SKEPTIC.md` says. Only a fix may change traces.

| Role | Runs on | Does |
|---|---|---|
| Author | Claude Opus 5.5, medium effort | one issue, one pull request; answers a rejection with a new commit |
| Skeptic | Claude Fable 5.2, xhigh effort | reviews one pull request, and merges it if it accepts |
| Coordinator | Claude Fable 5.2 | starts authors and skeptics; corrects an issue text after a rejection; pushes to `master` the commits that change only `AGENTS.md`, `docs/` and `tools/backlog/`; writes no other code |

An issue is started only when every issue it depends on is closed.

An issue whose change brings a test or a check says what is tested, value by value. The author
breaks each of those once and sees the acceptance command fail; the skeptic breaks only those
(`SKEPTIC.md`, row 10).

Some issues are a pattern for several pull requests, and their number is not known in advance:
M8-06, M8-09, M9-03, M11-06, M11-07 and M11-08 say so in their title, M10-02 and M11-05 in their
text. Each instance is still one pull request with the same acceptance command.

## Check

```
python3 tools/backlog/check.py            # exit 0: the backlog is well formed
python3 tools/backlog/check.py --self-test
```

It fails when a milestone has no exit test; when an issue lacks a field, has no text, or has an
acceptance that is not one command; when a dependency is unknown, points to a later milestone or
closes a cycle; when a kind other than fix may change traces; when a refactor or rename does not
depend on the trace gate (M1-10).

## Filing

```
python3 tools/backlog/file.py             # print what differs between these files and GitHub
python3 tools/backlog/file.py --apply     # create what is missing, edit what differs
```

Every issue is filed. These files stay the source: change an issue here, then run the script. An
issue is found again by the id that starts its title, so nothing is created twice.

| On GitHub | From |
|---|---|
| Title | the heading |
| Body | the fields, the text, the milestone's introduction and exit test |
| Milestone | `M1 Oracle and trace test` and so on |
| Label `kind: ...` | the kind |
| Label `runs on: data` or `runs on: any` | whether it needs the original game files |
| Label `repeatable` | "filed once per function" or "per file" in the title: the issue is the pattern |
| "Blocked by" links | the dependencies; the body names them too |

An issue removed or renumbered here is not closed by the script: it prints it, and the owner closes
it. Later milestones will be resized with what the finished ones teach; the script then edits the
filed issues in place.

## Decided by the owner on 2026-12-05

- A damaged or hostile file is refused with a message (M6-11).
- The CD check of 1.4 and 1.5 counts as passed.
- The first release (M7) comes before 1.3D. Its macOS package is arm64 only and unsigned.
- 1.3D is one pull request per function that differs (M8-06).
- Windows is checked through MinGW-w64 under Wine (M3-21).
- The SPDX check covers source files only: C, CMake, Python, shell.
- New code linked into the game carries `GPL-2.0-or-later WITH AdditionRef-Build-linking-exception`.
- Agents run the project once direction, issues and review are settled: authors on Claude Opus 5.5
  at medium effort, skeptics on Claude Fable 5.2 at xhigh effort. The skeptic merges.
- The coordinator pushes rule and backlog commits to `master` itself.
- Authors and skeptics work on Linux. That they cannot test macOS and Windows is accepted: those
  systems are covered by GitHub's builds (M2-12) and by Wine (M3-21), not by a review.

## What only the owner does

- Runs `tools/ci-runner/install.sh` again when an issue changes the runner image (M1-10, M3-21).
- Pushes tags (M7-04 and every release).
- Approves the URL the shareware comes from (M9-01).
- Runs the master server.
- Adds a workflow step, or allows agents to write under `.github/workflows/`: the session's
  permission system refused an author's edit of a workflow (M2-05). Waiting on it: the labels
  `own` and `replay` in `retail.yml` (M3-02), the Clang build of `retail.yml` with `clang` in
  the runner image (M3-01), and the whole of M2-12.

## What the pilot showed

Three issues of M1 went through an author and a fresh skeptic per round on 2026-12-05.

| Issue | Round 1 | Round 2 | Round 3 | Round 4 | Round 5 | Round 6 |
|---|---|---|---|---|---|---|
| M1-05 build | accept | reject | accept | | | |
| M1-02 boot floppy | accept | reject | reject | accept | | |
| M1-01 trace library | accept | reject | reject | reject | reject | accept |

They are pull requests 129 (M1-01), 130 (M1-02) and 131 (M1-05). Checked afterwards with game
data: the build of M1-05 with the spike's trace patch applied gives traces equal to the DOS EXE on
the three 1.5 demos, 2706, 3936 and 3237 tics.

Round 1 accepted three branches with defects: a build flag the measured build had was missing, a
check passed a damaged image, tests passed on broken code, one text carried no output, new files
had no SPDX line. The issue texts and the protocol were corrected, and every later rejection but
one named a defect that was there.

- An issue states exact values: flags, bytes, hashes, exit codes. It does not say "as in" another
  file. Each rejection of rounds 2 to 4 traced back to a value the issue had left open.
- An acceptance command runs the thing it accepts.
- The skeptic rejects a text with no output, a new file with no SPDX line, an untold departure
  from the issue and a branch that does not merge (rows 17, 18, 20, 21).
- A surviving broken-code change rejects only when it contradicts the issue, and only three kinds
  of change count (row 10). Every fresh skeptic had found another one; M1-01 ended when its issue
  asked for a loop over every byte and a test on both sides of every condition.
- A pull request rejected three times has its issue text corrected before a fourth round.
- A skeptic can be wrong. One reason of round 4 was false; the author answers such a reason with a
  command, not a commit.
- Every filed issue ends with a hand-in checklist. M1-17 fetches the sources the citations need;
  M1-18 is a helper for breaking code, because two of six hand-made attempts gave a false result.
- An agent's worktree starts from `origin/master`. Push `master` before starting an author or a
  skeptic, or it reads old rules: round 2 did.
- Two issues with no dependency between them must not need the same file. The checker cannot see
  that; row 20 catches it at review.

No issue changed size: an author round took one to six minutes, a review two to four. The count
changed: three to six rounds per issue while its text was loose, one once it was exact. The three
were the smallest kind, with no game data and no simulation code. Nothing is known yet about
fixes, refactors and oracle work.

## What the first reviews on Fable 5.2 showed

On 2026-12-05 the three pull requests the pilot had accepted were reviewed again, each by a fresh
skeptic on Claude Fable 5.2 at xhigh effort. All three were rejected, each on a defect that was
there.

| Pull request | Rejected on |
|---|---|
| 129, M1-01 | four sentences of the issue no test covered (tic in decimal, 8 digits, the last script word, sprite 0), and a sentence of the document that contradicts its own citation |
| 130, M1-02 | an SPDX line that names no licence of the project; `--check` compared the boot texts with the code that writes them, and did not look at the image's size |
| 131, M1-05 | a comment that says M2 removes two flags where the issue has M2 and M3 |

Each author answered once, in three to five minutes, and the second review accepted and merged
all three: 130, then 131, then 129, each tested on the `master` the one before had left. With the
spike's trace patch applied, the merged `master` replays the three 1.5 demos equal to the DOS
traces, read through the merged trace tools.

A review took 11 to 23 minutes. What changed:

- A stronger skeptic always finds a surviving change: one of them tried 135. Row 10 now breaks only
  what the issue lists as tested, one change for each item, and the issues list more.
- A check does not take its expected value from the code it checks. M1-02 states six hashes.
- A false comment or sentence rejects (row 13). It is cheap to correct and misleads the next agent.
- The merged tree is tested before the verdict, not after it (row 22).
- A skeptic reads the rules at one commit. Two rule changes landed under running skeptics.
- AGENTS.md section 6 described the tree after M2 and M1-05 built it otherwise; section 6 says so.
- Every open issue of M1 now says what its test or check covers.
- `master` takes rule and backlog commits that no pull request carries. The coordinator pushes
  them: it merges `origin/master` into them first and never rebases a commit a verdict names.

## What the first autonomous run showed

On 2026-12-05 the coordinator ran the open issues of M1 without the owner: one author per issue,
one fresh skeptic per round.

| Issue | Pull request | Rounds | What the reviews found |
|---|---|---|---|
| M1-17 reference sources | 133 | accept | |
| M1-15 warning and length counts | 134 | accept | two holes of the issue, filed as M1-19 |
| M1-19 | 137 | accept | the self-test fails under Clang, filed as M1-20 |
| M1-20 | 141 | accept | the tree does not compile under Clang at all; M3-01 says so now |
| M1-14 identical-code check | 136 | accept | a sentence of the issue is false; filed as M1-21 |
| M1-03 DOS oracle | 138 | accept | |
| M1-16 convergence check | 139 | reject, accept | a docstring the code contradicts |
| M1-18 mutation helper | 132 | reject three times, accept | three ways to write outside its copy |
| M1-21 | 143 | accept | thread-local data, and a name that a library defines, still compare as equal; filed as M1-23 |
| M11-01 style checker | 146 | accept | a C file with unbalanced braces is counted short; filed as M11-11 |
| M11-11 | 149 | accept | four things its self-test does not guard, listed in the issue |
| M1-22 git's variables | 150 | reject, accept | a false comment; the test itself ran git under the variables |
| M1-04 reference traces | 151 | reject, accept | the issue said more of a failing run than the script does; a second signal leaves copies of game files in the temporary directory: M1-25 |
| M1-23 | 153 | accept | two sentences of the issue that no case reaches, shown by hand; now under "Not tested" |
| M1-06 port trace | 155 | accept | `port.py` killed by `TERM` leaves the port running; a relative `DN3D_GAMEFILES` fails: M1-26 |
| M1-24 gamestartup | 159 | reject, accept | a comment cited the line after the one it meant; the issue gave only ranges |
| M1-26 port.py signals | 158 | reject, accept | a docstring and a test comment said more than the code; limits noted in the issue |
| M1-07 demo cameras | 160 | accept | nothing; author and skeptic each wrote a script to keep a port trace and compare it by column, until M1-12 brings `status.py` |
| M1-08 FindDistance2D | 161 | accept | the acceptance command sees the first return only; `1.5/demo3` shows the second |
| M1-09 unset local | 162 | accept | nothing; an older comment of the tree now says the wrong value: M3-14 removes it |
| M1-11 untimed playback | 163 | accept | nothing; the author measured what the issue had estimated, and the text was corrected before the review |
| M1-10 CTest gate and workflows | 166 | accept | nothing; three points the author raised were settled in the issue before the review |
| M2-01 types header | 167 | accept | nothing; three changes to the header that its tests let through, and `<assert.h>` after it, are listed in the issue |
| M2-03 remove ENet | 168 | accept | nothing; four small departures and a miscounted list of symbols were settled in the issue and the text before the review |
| M2-02 strict C17 | 179 | accept | nothing; 130 casts read one by one, every object equal after them, and the flags change eight functions of two objects with traces and frames equal. Five numbers of the issue had grown with the tree and were settled before the review |
| M2-04 self frames | 177 | accept | nothing; 22 breaks, each killed. Before its review the author moved one comment so that it and 176 merge in either order |
| M2-05 SDL3 | 180 | accept | nothing; the table of calls read row by row against SDL's headers, six breaks killed, 120 replays equal before and after. Before the pull request the author stopped at a refused edit of a workflow; the issue then put eight X11 packages in the runner image and left the workflow alone |
| M1-27 replay status | 181 | accept | nothing; 23 breaks killed, the file written again byte for byte, the traces of 123 lines equal on both trees. `master` moved with code (180) before the verdict: a second merged tree. Two more breaks survive that no sentence of the issue covers |
| M2-10 licences | 182 | reject | row 13: `README.md` names Clang as a compiler that builds the tree, and it does not. The issue shared the cause: it asked for "what a build needs" and named no compiler. All else held: 45 breaks killed, the two texts byte for byte |
| M2-10 licences | 182 | reject | second round, rows 21 and 13: a signal that comes while the self-test removes its directory leaves it, and the sentence the coordinator wrote into the issue after the first round said it could not. 53 breaks killed. The issue now names the mechanism and its limits |
| M2-10 licences | 182 | accept | third round, nothing; 63 breaks killed, a signal in mid-run leaves nothing in 84 runs. `master` moved with code before the verdict: merged tree made again on it. One judgement: the docstring's limit does not hold at the last system call of the removal, where nothing is left |
| M2-06 input | 186 | reject | row 13: a new comment says a key goes down where the three bytes of the chord are a prefix and two releases. Nothing else: 123 traces of the port the same bytes on base and head, 115 breaks of the listed cases killed. Two sentences of the issue were wrong or without their limit, corrected |
| M2-06 input | 186 | accept | second round, nothing; 156 breaks of the listed cases killed, 123 traces the same bytes, a debugger session of 53 pushed events gives the same 55 lines on base and head. One line of standard error differs: a line number of `control.c`, moved by an include the issue asks for |
| M2-16 file calls | 189 | accept | nothing; ten call lines renamed and nothing else, seven breaks killed, 123 traces the same bytes. One break of a loading call left a port that never ends: 31 minutes of waiting, and the protocol now lets the first such test count. `master` moved with code (186) before the merge: merged tree made and run again |
| M2-19 CON files beside the demo | 190 | accept | nothing; ten breaks killed, 123 traces the same bytes, the gcov counts of the issue found again. Three of its listed tests pass without the change: the protocol now says how such a case is broken. `master` moved twice with code under it: three merged trees |
| M2-17 headers no build includes | 191 | accept | nothing; five headers gone, the 43 objects and the program the same bytes, seven breaks killed, 123 traces the same. An older comment in a test became false and has an owner now (M6-08). The definition of `__int64` it keeps, as its issue asks, breaks MinGW-w64: measured for M2-12 |
| M2-15 video | 192 | accept | nothing; 133 breaks killed, 123 traces the same, no SDL name left in the game or the engine. Twenty-odd host lines (the destroys of close, the present, the host's quit) are read by no test and rest on the diff; the issue now lists them. The review's context was summarised midway |
| M2-18 path calls | 193 | accept | nothing; each of the 29 rows broken and named by the test, 123 traces the same; old and new function compared on 467,699 names, differing only by the stated departure. The author's own breaks had shown two rules no row saw: two rows were added before the review. The test fails where `TMPDIR` ends with `/` (macOS's default): M2-12 has it |
| M2-11 layer check | 194 | accept | nothing; 172 breaks of the tool and each of the 70 names killed by the self-test, each of the 57 rows failing under a break made for it, 123 traces the same bytes. Two single changes pass the whole command: a digit before `SDL_` has no case, and two cases take the usage line from the tool's own constant. Row 10 now breaks such a case at the value it borrows |
| M3-02 demo maker | 195 | reject | rows 10 and 21, the issue the cause: a sentence the coordinator added after the author's text said that each refusal's case asserts its line number, and nine do not. 132 breaks of listed things killed. Row 19 in its letter: the brief allowed one emulator and `selftest.sh` starts two |
| M3-02 demo maker | 195 | accept | second round, by the skeptic that rejected, resumed: no commit, the issue corrected and the text replaced. 137 breaks of listed things killed, `selftest.sh` run, 123 traces the same bytes and `own/walk` the committed one. The other 131 lines were not regenerated through the changed oracle tools |
| M2-20 MinGW-w64 build | 197 | reject | row 13: a reworded head comment of a test said its directory is removed when an assertion fails; under Wine it stays where a file is open at the assertion (10 of 12 failing runs). Everything else held: 47 breaks killed, 124 traces the same bytes. Also seen: a comment this issue prescribed was false for two functions |
| M3-01 krand order | 198 | reject | rows 2 and 22 by their letter: `frames_1.5/demo1` fails under Clang, 5 of 901 frames, in `engine.c`, which the change does not touch; no Clang build existed on the base. Cause: the issue was silent on frames under Clang and row 2 said "in any build directory". Everything else held: seven breaks killed, the EXE read at the 27 addresses of the comments and at the 14 other uses of the macro |
| M3-01 krand order | 198 | accept | second verdict of the skeptic that rejected, resumed under the corrected rules: nothing; the head had not moved and nothing was built again for the verdict. `master` moved twice with code before the merge (M3-08, M2-20): merged tree made and run again each time, 126 of 126 under both compilers |
| M3-08 CON tables | 199 | accept | nothing. 148 of 148 twice and in the merged tree, 124 traces of the port the same bytes from base and head, the 40 addresses read in the EXE, the last byte of each of the 20 tables and the other listed things broken, each killed. Found outside the issue: `dostrace.py` handles TERM alone, and a hang-up leaves its copy of the install, 713 MB (M11-12) |
| M2-20 MinGW-w64 build | 197 | accept | second round, by a new skeptic, a whole review of the head: nothing. 49 breaks of listed things killed, 124 traces the same bytes, 21 failing runs of `test_plat_file` under Wine held against its head comment. `master` moved with code after the verdict (M3-08): merged tree made and run again |
| M9-01 shareware fetch | 201 | reject | rows 21 and 13, the first inside its bound: with `DIR/DUKE3D.GRP.part` a symbolic link to a file outside `DIR` the tool exits 0 and that file holds the GRP (a hard link the same; a dangling link makes a new file outside), against "The program writes to no place but `DIR`"; the issue shared the cause, its step 4 asked for a plain write and described no link. And a docstring "Reads only memory" on a function that reads the address. All else held: the command twice and in two merged trees, 42 breaks killed, the archive read again. Notes: four single changes the test survives, a test comment that claims a failure, a heading line and a `...` in the quotation. Issue corrected: step 4 removes then makes anew, a class `Links`, 26 tests |
| M3-10 version from data | 200 | reject | row 13, one sentence: the head comment of `test_version.c` says its files go under `TMPDIR`; in the cross build that the merge of `48a1fbe` brought, the test runs under Wine, reads no `TEMP` and writes in the machine's `/tmp` at every run. One skeptic, two heads (`f6c3711`, then `75abd20` by the bullet for a merge): all else held on both, 70 breaks killed, 124 traces the same bytes, the plays of the installs, the merged tree. The issue shared the cause and is corrected; the answer touches that file alone and the same skeptic is resumed (new bullet of "Limits"). Found beside it: a `/y` behind `/dNAME` without a dot is lost to the original's `strcat` |
| M11-12 dostrace.py hang-up | 203 | reject | row 13, one sentence: the docstring gives exit status 1 after `TERM` or `HUP` once the directory is made, and a first signal sent after the directory is deleted and the trace written, while Python ends, gives status 0 or death by the signal (six runs, 0.1 to 5 ms after the trace file is there). The issue's list of moments the docstring leaves out lacked that one: corrected. All else held: the command on base, twice on head and in the merged tree, five breaks killed, 13 signals at four moments as the docstring says. Rows 2, 3 and 22 judged by the diff, no game built (new bullet of "Limits") |
| M9-01 shareware fetch | 201 | accept | second round, by a new skeptic, a whole review of the head: nothing. 45 breaks of listed things killed, the ground of the first rejection by hand (three kinds of link under a `.part` name and under a final name, a directory there), each row of the table by hand, the archive read once more, the quotation held line by line against `LICENSE.TXT`, the merged tree made twice (`AGENTS.md` had moved: step 9 now lets it stand). One judgement, taken as a note: a file Python writes for `SSLKEYLOGFILE` is not the tool's write |
| M3-10 version from data | 200 | reject | second round, the same skeptic resumed on a head that changed one test file: row 13 again, in the sentence the answer added. The comment said a failed assertion left the directory under Wine "in `write_file`, where the file is open"; the review made an assertion fail under `version_from_grp`, which holds the file open too, and the directory stayed. The issue had asked for "what the author has seen and no more" and then accepted a sentence with a general first clause: a comment on what a failing test leaves is now given word for word, with its limit in each clause |
| M11-12 dostrace.py hang-up | 203 | reject | second round, the same skeptic resumed on a head that changed the docstring alone: row 13 again, the same sentence at a moment it does not name. 3077 hang-ups aimed at the 6 ms in which the boot floppy is written: 3 tools hung on a lock of `subprocess`, 4 went on (Python drops an exception that a handler raises in a destructor or a callback). The issue had twice given a list of moments; no list is long enough. The docstring is now given word for word as a best effort with the two things Python can do, and the protocol says a limit may be one of kind and how far a review looks |
| M11-12 dostrace.py hang-up | 203 | accept | third round, the same skeptic resumed on a head that changed the docstring alone: the words of the issue, word for word, each sentence held against the code and against the runs of the two first rounds; one break made again. Two rules pulled apart (a case the author did not see is the skeptic's to make; a search by random timing is not asked): the protocol now says which wins. The resume message forbade `fetch_refs.sh`, which step 4 needs: the coordinator's mistake. On `master` the command exits 0 in 42 s (the coordinator's run) |
| M3-03 demos for actors.c | 204 | reject | row 12, one clause: the tolerance the issue gives `covered.py --reached` for plays of `own/` lines was written into the function both forms share, so `covered.py BASE HEAD` no longer refused an `own/` play that is not `identical`. The acceptance command passed; the review found it by reading and showed it with one digit of a trace changed. The issue had given the tolerance by the subject of one sentence and listed no test of the other form: it now says what each form refuses and asks for three cases of `--self-test`. The protocol gains that row 12 holds for a tool's own refusals, and that an older sentence the diff makes false in a file it changes is the diff's |
| M3-10 version from data | 200 | accept | third round, the same skeptic resumed a second time on a head that changed three comment lines: the comment is the issue's word for word and nine failing runs hold each clause, on Linux and under Wine. `origin/master` moved three times under the review, once with code: the merged tree was made again and the command run in it before the merge. Left: an older comment at `clean` that is false under Wine with a file open, as a note. On `master` the command exits 0 in 339 s (the coordinator's run) |
| M3-03 demos for actors.c | 204 | accept | second round, the same skeptic resumed on an answer in one file: the `BASE HEAD` form refuses again, seen by a whole run and by a stand-in for the plays. Two single changes at the call of `judge` pass the self-test, as the issue says under "Not tested by it". `origin/master` moved twice in `docs/` during the round. On `master` the command exits 0 in 656 s (the coordinator's run) |
| M11-10 baseline.py --fell and --zero | 207 | accept | first round. The author had stopped on an acceptance command that could not pass, the coordinator's mistake in one pattern, corrected before the pull request. The review found that a trace test reads `baseline.py` through an import of `status.py` and judged row 2 by runs; `origin/master` moved with code (204) and `merged` was made again. One change beyond the list survives: the worktree of BASE left in `TMPDIR`. On `master` the command exits 0 in 4 s (the coordinator's run) |
| M3-09 script addresses on the link base | 208 | accept | first round, 15 breaks, each failing. The review stopped on a usage limit and was resumed a week later in the same skeptic; `origin/master` had moved with code (204, 207) and `merged` was made again. Author and review each wrote a script to keep the port's traces of the 124 lines of 1.5 for row 3: no tool of the tree keeps them. On `master` the command exits 0 in 463 s (the coordinator's run) |
| M3-04 IFMOVING | 214 | accept | first round, nothing. Nine breaks killed; one trace of the port per corpus line from base and head: 121 the same bytes, the five the issue names differ. `baseline.py --check` exits 1 by the three warnings the issue names, and the review held the rise against the issue, not against the tool's exit. `master` moved in `docs/` under it: the merged tree stood. The author's proof table was shown on the commit before the branch's merge of `master`; the review made it again on the head |
| M3-11 demo format | 213 | reject | row 13, one sentence: the docstring of an exception in `record.py` says it covers a file that differs, and that case raises nothing. Everything else held: 33 breaks of listed things killed, 126 traces the same bytes, signals at ten moments. Notes settled in the issue: a comment that fails for a skill of 4, three things no test sees, a test that leaves its port under TERM (M11-14) |
| M11-13 kept traces | 215 | reject | row 13, two comments of `test_port.py`, the issue the cause of both: a reason for a line of the test that holds for other tests of the command and not for the one it stands in, and "no file is made" of a run that makes a file and removes it. Everything else held: six breaks of listed things and four of the author killed, the 126 kept traces the same bytes as those of the base, on two runs and in `merged`. Three notes became parts of the answer or an issue: `test_term` no longer stopped a run without the variable; `test_status.py` hands the variable on (M11-15) |
| M3-11 demo format | 213 | accept | second round, the same skeptic resumed on an answer that changed comments and docstrings of one file; the code of the two heads compared without them is the same. The four reworded sentences held against the port (ten skills recorded, four names). `origin/master` moved twice in `docs/` during the round: `merged` stood. One judgement: "unless a signal came" read as an exception, not as a claim about every signal |
| M3-05 movefallers | 217 | accept | first round, nothing. Three breaks killed, 126 traces of the port the same bytes on base and head, the one new warning the one the issue names. `origin/master` moved with code under the review: `merged` was made and run again. The brief carried one sentence of another pull request's diff; the skeptic read it for what it could mean and said so |
| M11-13 kept traces | 215 | accept | second round, the same skeptic resumed on an answer in one test file. Each reworded comment held against a probe; seven breaks killed. `origin/master` moved with code twice under the round: `merged` made twice. It had kept the checksums of its traces of the base, so row 3 held without playing the base again. One slip in the posted verdict (which run held `kept2`), said in its report |
| M3-07 reads before the arrays | 221 | accept | first round, nothing. Five breaks killed; 125 of 126 traces of the port the same bytes, `own/holo` equal to DOS; every instruction the text shows read in the EXE. `origin/master` moved with code three times under the review: `merged` made again twice. Notes: a citation of the issue two lines short, a third case the issue's comment does not name, one rule no checker looks at |
| M11-14 test signal | 222 | reject | row 13, one clause of a docstring: a signal after the last look "changes nothing". Sent when the last line reaches stdout it kills the test, status of the signal, its work done: 54 of 60 runs with a stand-in. Four breaks killed, the command exit 0 twice. The issue left the words of the docstring to the author and took `port.py` as the model, which blocks the signals there: it gives the words now |
| M5-01 frame hashes | 223 | reject | row 13, one sentence of a docstring that the issue gave word for word: `domovethings()` reads the clock at four cited lines and `rand()` "in the bots' input". One line lies in a `WW2` block, two in `computergetinput()`, which `faketimerhandler()` calls and `domovethings()` does not. The command exit 0 twice, 14 breaks killed, the three files written again with the committed bytes. The coordinator had read the cited lines and neither their blocks nor their callers: the issue gives new words |
| M11-15 keep exported | 224 | accept | first round, two breaks, each failing with the issue's line. With the variable exported `base` leaves three files of stand-ins and `head` makes no directory. `origin/master` moved twice in `docs/` under it and `merged` stood. The brief asked for every trace test on three trees: 35 minutes that could not see a change of two test files, where "Limits" lets the diff judge. Acceptance on `master`: exit 0 in 31 s |
| M11-14 test signal | 222 | accept | second round, the same skeptic resumed on a head that gained a merge of `origin/master` and one commit on the docstring: the issue's paragraph word for word, each sentence held by a run (a signal before the first play, between two plays, after the last look, as Python starts and as it ends; the order at the end read in `strace`). One break made again. `origin/master` moved with code (224) before `merged` was made: it was made on the new one. Acceptance on `master`: exit 0 in 33 s |
| M3-12 input bits | 227 | accept | first round, 61 minutes. Nine breaks, none survives; 126 traces the same bytes with GCC and Clang; by hunk hash 4, 12 and 2 hunks went and none is new. Two pull requests merged under it (224, 222): three `merged` trees, ten minutes each. Two sentences of the issue inexact (two function names in "Measured"; "no effect on the simulation" for an `FTA` of `enterlevel` that M3-18 owns): notes. Acceptance on `master`: exit 0 in 495 s |
| M3-23 round trip | 226 | reject | row 13, one sentence of the head comment of `roundtrip.sh` that the issue gave word for word: an exit "sends TERM to the step that runs". A signal between the `&` that starts a step and the `pid=$!` after it leaves the step running after the tool: 18 runs of 18 with the shell held at the fork by `strace`, bash and dash. The command exit 0 twice, seven breaks killed, 126 traces the same bytes. The coordinator had sent its signals while a step slept and none as it starts: the trap reads `$!` now, and the comment names the TERM that the shell's child loses before its `execve` |
| M5-01 frame hashes | 223 | accept | second round, the same skeptic resumed on a head that gained a merge of `origin/master` and one commit on the docstring: the issue's two sentences word for word, each clause held against the source with its blocks and callers and against the EXE read from each entry to its last `ret`. One break made again; `merged`, not run in the first round, exit 0. The trace tests ran on three trees for a change of a docstring: 25 minutes. Its first verdict had given a wrong end of `domovethings()`, from a scan for a byte. Acceptance on `master`: exit 0 in 246 s |
| M3-17 converge gamedef.c | 225 | accept | first round, 40 minutes. Six breaks, none survives; by hunk hash the 76 rows end as the issue's table says, 6 left; each of the 40 new allowlist lines read with the `RECON:` lines it names and their blocks; 126 traces the same bytes with GCC and Clang. `origin/master` moved with code (223) between the verdict and the merge: one more merged tree. Read and not run: a CON that is not found now goes on to `kfilelength(-1)`, where the tree stopped before: M3-26. Acceptance on `master`: exit 0 in 202 s |
| M11-16 count lines | 229 | accept | first round, 15 minutes, no build of the game: the diff is a checker and its count file, and rows 2, 3 and 22 were judged by it. Two breaks, each failing as the issue says. The claim about git held with `git merge-file` on every pair of neighbouring rows and with one real `git merge`. `origin/master` moved in `docs/` before the verdict and `merged` stood. Acceptance on `master`: exit 0 in 1 s |
| M3-23 round trip | 226 | accept | second round, the same skeptic resumed on a head with one commit more, in `roundtrip.sh` alone: the `EXIT` trap reads `$!`. Held at the fork, 18 runs of 18 send TERM to the step and leave `TMPDIR` empty; the old head and the break of this round, 18 of 18 the step runs on. Held at the return of `wait`, 6 of 6. Of 1080 plain runs aimed at the start of a step none leaves a step alive and 30 exit late, the limit the comment now states. Five breaks killed. `origin/master` moved in `docs/` before the verdict and `merged` stood. Acceptance on `master`: exit 0 twice, 96 and 97 s |
| M3-06 unset locals | 231 | accept | first round, 36 minutes. Five breaks between two controls, each stopped by the parts of the command the issue names; 126 traces the same bytes on both trees. Every use of `j` and of `q` read in the source case by case; the three ranges of the 1.5 EXE read instruction for instruction, and the routine swept from its entry to its one `ret`: nine stores to the slot of `q` for the nine writes of the source. Beyond the issue: the slot is a word that the routine called just before never names, so what `q` holds on entry can be older than that call. The two statements of case 5 that use `q` are executed by no play (`covered.py --reached`). One note: the text gives a meaning for 10 of the 18 lines of disassembly it shows. `origin/master` moved in `docs/` before the verdict and `merged` stood. Acceptance on `master`: exit 0 twice, 200 and 191 s |
| M3-21 uchar and Wine | 232 | accept | first round, 47 minutes. Seven breaks of the listed things, none survives; the 126 traces are the same bytes on both trees and in `build`, `build-uchar` and `build-mingw` under Wine. Two things beyond the list: a flag appended to `add_compile_options` that makes the game's `char` signed again in `build-uchar` passes (`char_sign` sees the flags of the new C files only), and on a host whose plain `char` is unsigned without a flag (Linux on aarch64) `char_sign` would ask for `signed`. M2-20's own command no longer passes: its name check refuses the trace tests this issue puts into the cross build. Acceptance on `master`: exit 0 once, 681 s |
| M3-27 messages off | 237 | accept | first round, 52 minutes. Nineteen breaks, none survives; the review's own `regen.sh --only own/holster` writes the committed trace. The 126 traces the port wrote before are the same bytes on both trees; the new one of `own/holster` differs from the EXE's at 161 tics, 61 to 221, in `ps` alone, which M3-25 mends. Two sentences of the issue found wrong and recorded there: a break given with `grep` without `-x`, and a comment of the demo script that is true of the EXE and not yet of the port. The brief limited the emulators and did not name `selftest.sh`; the skeptic asked. Acceptance on `master`: exit 0 once, 274 s |
| M3-25 FTA two arguments | 239 | accept | first round, 49 minutes of the reviewer's own time on a loaded machine. 22 breaks, none survives. Each of the 81 rows held against its source line by a script of the review. The 126 other traces the port writes are the same bytes on both trees; that of `own/holster` changes at 161 tics, 61 to 221, in `ps` alone, and is the committed one, which the review's own `regen.sh --check --only own/holster` finds to be the EXE's. Five sentences of the issue found inexact and recorded there. The review held its emulator runs behind a supervisor of its own to keep the brief's limit and lost three runs to it: SKEPTIC.md now says where such a hold goes. Acceptance on `master`: exit 0 once, 273 s |
| M3-14 actors.c as the source | 241 | accept | first round, 46 minutes of the reviewer's own time on a loaded machine. Nine breaks for the list of the issue, none survives; of the breaks beyond the list one survives: `actor_tog` back as a definition leaves the count at 2, and the issue named it under neither "Tested" nor "Not tested". The 127 traces the port writes are the same bytes on both trees. One sentence of the issue (no function becomes longer) was false and was corrected while the review ran, so the rules commit moved under a running skeptic: SKEPTIC.md now says what a skeptic does then. Acceptance on `master`: exit 0 once, 197 s |
| M3-16 sector.c as the source | 242 | accept | first round, 45 minutes of the reviewer's own time on a loaded machine. 29 breaks, none survives. The review read the three EXEs at every address the diff cites. One comment the issue gave word for word names one address for two comparisons, the second ten bytes on: a note, recorded in the issue. Pull request 241 landed between the verdict and the merge: the merged tree was made and run again, 4 minutes, and git merged `converge.json` by itself. Acceptance on `master`: exit 0 once, 191 s |
| M3-15 player.c as the source | 244 | accept | first round, 37 minutes of the reviewer's own time under a load of 18 to 47. Ten breaks, none survives; the two survivors the issue states were run and hold. Seven notes, none a reason: two `RECON:` ranges of the pull request's table one line off, a `style-allow.txt` row that names eight of the eleven sites it covers, four blank-line changes beside changed lines where the issue said no line is reformatted, a `char` the issue called `u8`. Acceptance on `master`: exit 0 once, 167 s |
| M5-02 frame test against the EXE | 243 | reject | row 13, six sentences, and nothing else: the command, the traces and 19 breaks held. The cause is the issue: its spike carried twelve comments and docstrings the text did not give, two of them false, and the change made four older sentences of changed files false (`DN3D_UNTIMED=1` no longer gives a tic while a frame is held) without new words for them. The review stopped on a usage limit after two runs and was resumed seven days later in the same skeptic. The issue now gives the words, in eight files |
| M5-02 frame test against the EXE | 243 | accept | second round, the same reviewer resumed on an answer of comments alone: eight files, the C files the same bytes with comments out, the Python files the same syntax tree with docstrings out. The six sentences hold, each against the code and a run. Four breaks made again, none survives; the command twice and in the merge; three other build directories. 34 minutes of the reviewer's own time, 25 of them in the other build directories, for a change whose compiled code differs in two assertion line numbers: the protocol now lets the first round's step 4 stand for such an answer. Notes: the settlement named `Game/src/trace.c` for assertion lines it has not (corrected); a sentence of `Platform/src/plat_clock.h` that is false with `DN3D_UNTIMED=1`, on the base too; three notes of round one the issue had not taken up (taken up). Acceptance on `master`: exit 0 once, 255 s |
| M3-30 global.c as far as the rules go | 251 | accept | first round, 39 minutes of the reviewer's own time. 19 breaks, none survives; the 127 traces the port writes are the same bytes on both trees. The diff is byte for byte the coordinator's trial of the issue. Pull request 243 landed after the branch was made: the merged tree plays 180 tests and the three frame tests against the EXE, and all pass. Two notes on the issue's text: a tested thing that names no change, and a break that does not compile. Acceptance on `master`: exit 0 once, 251 s |
| M5-18 the EXE's rand() | 252 | accept | first round, 36 minutes of the reviewer's own time. Nine breaks, none survives: the seven of the issue, and two of the review's own for a tested thing that names no change. The reviewer read the three routines, the start value and the 18 calls in the EXE itself: they are what the issue gives. The 127 traces the port writes are the same bytes on both trees. The diff is byte for byte the coordinator's trial of the issue, the two self-frame files included. One older comment of `CMakeLists.txt` is no longer true and has an owner now, M5-19. Acceptance on `master`: exit 0 once, 593 s |
| M3-31 the weapon order of the config | 254 | accept | first round, 38 minutes of the reviewer's own time. 14 breaks, none survives; the 127 traces the port writes are the same bytes on both trees. The diff is byte for byte the coordinator's trial of the issue. Pull request 252 landed under the review: the merged tree plays 184 tests, and all pass. Two notes on the issue's text: a line number one too low, and a paragraph that speaks of marks the text does not have. Acceptance on `master`: exit 0 once, 185 s |
| M3-13 map load leaves memory as the original | 253 | reject | first round, 2 hours 20 minutes with the whole `regen.sh --check` (5652 s, 135 lines `identical`). Rows 13 and 6: a test comment whose word `too` counted the mask that goes, for which the issue gave no words, and three cited lines the text did not show. The change itself held: seven breaks killed, 43 references as the issue names them. A note found more than the reasons: the self-test of the oracle pinned a checksum the change moves and failed on the head, and no row named that. The issue was corrected and row 23 added |
| M3-32 the cache functions | 257 | accept | first round, 40 minutes. Nine breaks and one by hand, none survives; the 127 traces the port writes are the same bytes on both trees. The diff is byte for byte the coordinator's trial. The author's one note (the compiler's line starts with the path of the tree) was settled in the issue before the review began. One omission of the issue: two of its breaks do not compile, so the whole command stops at the build. Acceptance on `master`: exit 0 once, 170 s |
| M5-03 the launcher line of player.c | 258 | accept | first round, 46 minutes. Five breaks between two controls and one by hand, none survives; the 127 traces the port writes are the same bytes on both trees. Two frames of the EXE that differed are equal, with the GCC and with the Clang build, and no frame got worse. The diff is byte for byte the coordinator's trial. `master` moved twice under the review, once with code: the merged tree was made and run again. Since this merge `frames_1.5/demo1` passes in `build-clang`. Acceptance on `master`: exit 0 once, 223 s |
| M3-13 map load leaves memory as the original | 253 | accept | second round, 43 minutes, the same skeptic resumed on a head with one commit more in three files: one checksum of `tools/oracle/selftest.sh`, a comment and a docstring of `tools/trace/test_tracelib.py`, a paragraph of `docs/evidence/README.md`. Nothing. The command twice, the three other build directories, `selftest.sh` and the round-trip test run again; the 127 kept traces have the checksums of the first round. The whole `regen.sh --check` of the first round stands: the answer changes no file it reads. Merged tree on `97763d7`: 178 tests. Acceptance on `master`: exit 0 once, 275 s, and `selftest.sh` exit 0 |
| M3-18 the rest of premap.c | 259 | accept | first round, 45 minutes. Fifteen breaks and one by hand, none survives, each with the line the issue gives; the 127 traces the port writes are the same bytes on both trees. The diff is byte for byte the coordinator's trial. By hash the 32 hunks of the table are gone and the 24 that stay are the issue's. `baseline.py --check` exits 1 with `Game/src/premap.c: warnings 21 -> 29`, which the issue names under the exception of section 6: each of the 14 warnings the head has more stands on a line the issue names. `master` moved with code under the review (pull request 253): the merged tree was made and run twice. Eight notes, none a reason. Acceptance on `master`: exit 0 once, 249 s |
| M5-19 the self frames in the cross build | 261 | accept | first round, 33 minutes. Four breaks and one by hand from a clean tree, none survives, each with the line the issue gives. The diff is byte for byte the coordinator's trial. A host build registers the same 184 tests on base and head, the cross build 172 and 175; the 127 traces the port writes are the same bytes on both. Every build directory was made and played, though the diff is of `CMakeLists.txt` alone. Three notes, none a reason. Acceptance on `master`: exit 0 once, 58 s; the six labels in `build-mingw`: 175 of 175, 183 s |
| M3-34 a count with no row | 263 | accept | first round, 12 minutes; the author took two. Three breaks and one by hand from a clean tree, none survives, each with the line the issue gives. No build compiles the file and no test or tool reads it (two `git grep`), so rows 2, 3 and 22 were judged by the diff and no build of the game was made. The author asked about two forms; the issue settled them before the review |
| M3-19 the tic group of game.c | 270 | accept | first round, 40 minutes. Eight breaks between two controls and one by hand from a clean tree, none survives, each with the count line the issue gives; the 127 traces the port writes are the same bytes on both trees. The diff is byte for byte the coordinator's trial. `baseline.py --check` exits 1 with `Game/src/game.c: warnings 337 -> 343`, the exception of AGENTS.md section 6: six `-Wpointer-sign` on the six lines the issue names. Every `krand` address of the allowlist read in the EXE. Five notes on the issue's own words, none on the change |
| M8-12 the 1.3D EXE plays the demo of its line | 267 | accept | first round, 69 minutes. Three breaks between two controls and one by hand from a clean tree, none survives, each with the line the issue gives; the trace the review made itself has the sha256 of the Traces line. Each of the 100 lines of the text's disassembly is what the EXE holds at its address. `master` moved twice under the review, once with code: `merged` made and run again. Notes: 62 lines of disassembly with no meaning of their own, a file name of the source in a comment, a `--demo` in another case than the install's file |
| M3-37 a corpus line with a long player name | 271 | reject once, accept | first round, 51 minutes: one reason, row 13, a comment that gave the walk as angle 513 where its vector is at 517; the issue had given the words and was corrected first. Second round, 29 minutes, the same skeptic: the answer is one number of a comment and a docstring, shown to be that alone (the same 764 bytes of demo, the same syntax tree), so the other build directories, the kept traces and five breaks stand. Six breaks in the first round, none survives; the trace the review made itself is the committed one. Note: the text told of its review, which the coordinator's message to the author had asked for against "Limits" |
| M7-01 start-up without data | 260 | reject once, accept | first round: one reason, row 23: the change makes every build compile the id of its commit, so `bincmp.sh --self-test` failed three cases on the head; the issue had not seen the tool and was corrected first (an eighth file, `tools/check/bincmp.sh`). Second round, 52 minutes, the same skeptic: the self-test whole (1202 s) and `gitenv_test.sh` (1274 s) pass, two commits of one tree compare equal, the 127 traces are those of the base by their sha256 list, one break made again for each changed file. `master` gained code under the round: `merged` was made twice. Notes: the text called a count the issue gives a departure; the head, older than M5-19, has no `selfframes` in its cross build |
| M5-22 a recording keeps its whole script | 272 | reject once, accept | first round: one reason, row 13: the change puts another call before the one a sentence of `Platform/src/plat_script.h` calls the first, and the issue had repeated that sentence; it was corrected first. Second round, 49 minutes, the same skeptic: the answer changes two comments and takes one line out of the unit test, so the kept traces and the six breaks of the first round stand; the command twice, the three other build directories, the new break in a scratch tree and by hand. `master` moved three times under the round: `merged` was made last, and once more after the verdict |
| M3-35 the demo functions of game.c | 273 | accept | first round, 41 minutes. The command twice on the head, 127 kept traces the same bytes on base and head, the three other build directories, the six breaks through the whole command and one again by hand, each of the six allowlist lines taken out in turn, the EXE read at the six ranges. `master` gained code twice under the review: `merged` was made once, last. Notes: three rows of the issue's table give a line number one off; after the change no line reads `ud.multimode_bot`; the literal of `opendemoread` has no comment that cites its addresses |
| M3-36 gameexit and closedemowrite | 276 | accept | first round, 30 minutes. The command twice on the head and once in `merged`, 128 kept traces the same bytes on base and head, the three other build directories, the 14 breaks through the whole command and one again by hand from a clean tree, the EXE read at the six ranges and each of the 70 lines of disassembly of the text held against it, the second close by hand at 2520 tics. `master` did not move under the review. Notes: `style.py --check BASE` passes with the `brace` row of the base put back, so it holds one of the issue's two rows; the reason `platform` of one allowlist line stands on a precedent the issue does not name; `RECON: GAME.C:163` is cited without its preprocessor block |
| M5-21 the scuba line and two frames of the EXE | 275 | accept | first round, 47 minutes. The command twice on the head and once in `merged`, the trace and the two frame lines made again with the emulator and equal to the committed bytes, 129 kept traces against 128 with only the new one more, the three other build directories, ten breaks between two controls and one by hand from a clean tree, none survives. `master` moved in `docs/` alone. It was reviewed while pull request 274 was with its author: the two do not merge by themselves. Notes: the test of the two frames passes while the port draws both otherwise, which the issue asks for; the block of `CMakeLists.txt` is read when the build is configured; the brief placed a merge after the branch that the branch already held |
| M3-33 the player name as the source declares it | 274 | reject once, accept | first round: one reason, row 13: the change made an older sentence of `tools/trace/record.py` false, and the issue had not given its words; its first note was a line of `CONFIG_WriteSetup` that then read the name past its 32 bytes and cut it in the user's file. The issue was corrected first (four steps more: the line goes, as the source has none, and the tool checks the file the port leaves). Second round, 43 minutes, the same skeptic: the branch had gained the answer and then a merge of `master`; all eleven breaks made again on the new head, none survives; the command twice on the head and once in `merged`, 129 kept traces with only `own/name36` other than on the base, the three other build directories, each of the 141 lines of disassembly of the text held against the EXE |
| M5-20 the scuba mask lines of player.c | 277 | accept | first round, 42 minutes. The command twice on the head and once in `merged`, both frames `equal` on the head and `indexes` on the base, 129 kept traces the same bytes on both, the three other build directories, four breaks between two controls and one by hand from a clean tree, none survives; the four lines are the source's bytes with the one name replaced. The diff is byte for byte the coordinator's trial. `baseline.py --check` exits 1 with `Game/src/player.c: warnings 200 -> 204`, the exception of AGENTS.md section 6. `master` gained code under the review (pull request 274): `merged` was made once, last, on it |
| M3-29 the byte actors.c reads of numenvsnds | 278 | accept | first round, 37 minutes. The command twice on the head and once in `merged`, exit 1 on the base where the `grep -F` prints nothing; 129 kept traces the same bytes on both, the three other build directories; the 21 instructions of the text held against the three EXEs at their addresses, and the address of `numenvsnds` named by three instructions and no more in each; five breaks with the lines the issue gives and a sixth of the review's choice, between two controls, one again by hand from a clean tree, none survives. The diff is byte for byte the coordinator's trial. `master` moved in `docs/` under the review: `merged` stood |
| M3-20 engine.c a row of the convergence check | 289 | accept | first round, 16 minutes, with no build of the game: no build compiles and no test reads one of the five files, shown by `git grep`. The command on the base (exit 2), twice on the head and in `merged`; the 24 lines byte for byte the issue's, each hash the tool's for a one-line hunk and each cited line the only definition of its function, in no `#if`; eleven breaks between two controls with the status and line the issue gives, one again by hand, none survives; the list of 38 derived again whole from the calls with the tool's own units. The diff is byte for byte the coordinator's trial. One note on the issue: "in 135 units" counts the unit names of the two files, 134 hold a hunk |
| M5-10 the pixel counter | 290 | accept | first round, 37 minutes. The command on the base (exit 1 at its `grep`, 31 lines), twice on the head and in `merged`, 194 tests each; 129 kept traces the same bytes on base, head and `merged`; the three files made again from the base's by a script that follows the steps, byte for byte the head's; 22 breaks between two controls and one by hand from a clean tree, none survives, every count of the table of the 18 writes as the issue gives it; the three other build directories. One count of the issue (28 characters for 27) was the author's find and was settled before the review |
| M3-38 the engine's functions as the 1996 source declares them | 292 | accept | first round, 38 minutes. The command on the base (exit 1 at its `grep`, 14 lines), twice on the head and in `merged`, 194 tests each; 129 kept traces the same bytes on base, head and `merged`; the diff at the lines the issue names and no other, each the issue's word for word; each of the eight allowlist lines taken out in turn gives a two-line hunk, the return type alone; the 17 lines of the source read, in no `#if`; `hitscan` read path by path for the two locals that lose their initialiser; 16 breaks between two controls and one by hand, none survives; the three other build directories; `baseline.py --check` shown as exit 1 with the ten warnings the issue names. Notes on the issue: its sentence on what the build prints holds for GCC alone, and one `return;` it cites lies in a branch the 1.5 build leaves out |
| M5-04 floor and ceiling spans as the assembly draws them | 294 | accept | first round, 39 minutes. The command on the base (exit 1 at its `test` after the build, nothing printed), twice on the head and in `merged`, 194 tests each; the twenty frames `indexes` on the base and `equal` on the head by the port's own play, 57 equal, no other line moved; lines 54 to 181 of `Engine/src/draw.c` the issue's 128 bullets byte for byte; the status file and the three self frame files written again by the tools with nothing left changed; 129 kept traces the same bytes on base, head and `merged`; `A.ASM:140-367` read beside the code step by step, and the routine the same in the three EXEs, 128 instructions in 0x1e5 bytes; eight breaks between two controls and one by hand through the whole command, none survives, every count and line the table's; the three other build directories. Notes: one sentence of a comment the issue gives word for word, "The steps are built the same way", holds for the layout and not for the operations; the port reads each texel after it has written the pixels before it, which can differ from the EXE only where a span's texture is the tile being drawn to |
| M3-39 inside, updatesector and cansee as the 1996 text | 295 | accept | first round, 37 minutes. The command on the base (exit 1 at its `grep`, the 12 lines), twice on the head and in `merged`, 194 tests each; 129 kept traces the same bytes on base, head and `merged`; steps 1 to 12 applied to the base's file by a script, byte for byte the head's; the pairs of unit and hash of the head those of the base less the 12, plus the `void` line of `updatesector`; the source's lines read with the `#if` branch of each; the three claims of the Traces line read in the code; nine breaks between two controls and one by hand through the whole command, none survives; the three other build directories. Notes on the issue: `style.py --check` holds the `brace` row and not the `type` row, whose count fell; the `for` its `brace` row calls one-line runs over six lines of the source |
| M3-40 the engine's tile arrays under the source's names | 297 | accept | first round, 34 minutes. The command on the base (exit 1 at its first `grep`, the nine names), twice on the head and in `merged`, 194 tests each; 129 kept traces the same bytes on base, head and `merged`; the change made again from the issue's words in a worktree of the base, the whole tree byte for byte the head's; each of the 276 changed lines written back to the struct is the base's line; the 36 source lines of the text's table read with the `#if` stack of each; ten breaks between two controls and one by hand through the whole command, none survives; the three other build directories. Notes on the issue: its table has 60 distinct hashes where the Goal says 64; the struct had 24 bytes, not 16; two changed lines of `Game/src/game.c` have their source line in a branch the 1.5 build leaves out, which the paragraph settled before the review says |
| M5-05 wall columns four at a time, aligned on the DOS address | 299 | accept | first round, 40 minutes. The command on the base (exit 1 at its `test` after the build, nothing printed), twice on the head and in `merged`, 194 tests each; the 35 frames `indexes` on the base and `equal` on the head by the port's own play, 92 of 96 equal, no other line moved; the three source files made again from the base's by a script that follows steps 1 to 5, the head's byte for byte; the status file and the three self frame files written again by the tools with nothing left changed; 129 kept traces the same bytes on base, head and `merged`; `A.ASM:653-798` and `371-404` read beside the 121 lines, and the two routines compared in the three EXEs with immediates masked, the same instructions; eleven breaks between two controls and one by hand through the whole command, none survives; the three other build directories. Notes on the issue: the comment over `vline_pack` cites the steps' lines first where its sentence names the positions first; two cited EXE ranges hold other instructions between the ones named; the assertions of `dos_frame_address` are now reached from `wallscan` and `maskwallscan`, of which the issue says nothing |
| M8-01 replays of the 1.3D inputs on its maps | 298 | accept | first round, 50 minutes. The command on the base (exit 2 at its first part), twice on the head (444 and 443 s, the EXE under the emulator) and in `merged`, made twice because `master` moved with code under the review; the 58 new traces held by sha256, bytes and lines against the issue's table, each in the short form, no two equal; the words of the diff against "The change", word for word; the ten reads of `opendemoread` in the 1.3D EXE; four breaks between two controls and one by hand, none survives, and with the first break the EXE diverges at tic 0; the tools' own tests on base and head; the three other build directories. Notes: the text shows two `git diff` listings without an exit status, and takes the base's count of tests from the issue |
| M3-41 loadboard and loadtables read as the source reads | 300 | accept | first round, 40 minutes. The command on the base (exit 1 at its second `converge.py`, the six pinned hashes), twice on the head and in `merged`, made twice because `master` moved twice with code under the review, 194 tests each; 129 kept traces the same bytes on base, head and each `merged`; the change made again from the issue's words in a worktree of the base, the whole tree the head's; the two functions read beside `REF:3012-3054` and `3103-3125` line for line; the three records by `offsetof` with GCC and Clang, with and without the pragma lines; each allowlist line taken out prints its own hash; fourteen breaks between two controls and one by hand, none survives; the three other build directories. Notes on the issue: the comment over the size checks cites lines 3038-3044, of which 3038, 3041 and 3044 are the reads |
| M3-42 moustat as the source defines it | 302 | accept | first round, 37 minutes. The command on the base (exit 1 at its second `converge.py`, the line of the pinned hash), twice on the head and in `merged`, 194 tests each; 129 kept traces the same bytes on base, head and `merged`; the change made again from the issue's words in a worktree of the base, the whole tree the head's; the four places of the source read with the conditionals before them; the debugger runs of the issue repeated on base and head; `covered.py --reached` exit 1 with the four lines the issue states; twelve breaks between two controls and one by hand, none survives; the three other build directories. Nothing against the issue's text |
| M5-06 edge arrays two columns per write, aligned on the DOS address | 301 | accept | first round, 61 minutes. The command on the base (exit 1 at its `test` after the build, nothing printed), twice on the head and in `merged`, made twice because `master` moved with code under the review, 194 tests each; the four frames `indexes` on the base and `equal` on the head, 96 of 96 equal, no other line moved; the three source files and the row of `style-allow.txt` made again from the base's by scripts that follow steps 1 to 4, the head's byte for byte; the status file and the three self frame files written again by the tools with nothing left changed; 129 kept traces the same bytes on base, head and each `merged`; the pragma read beside the 66 lines, its 29 instructions in the 1.5 EXE, its 71 bytes five times in each of the three EXEs, the twelve array addresses multiples of 4; the routine against the pragma's instructions written out register by register, 400000 random calls with GCC and with Clang, the same shorts; thirteen breaks between two controls and one by hand through the whole command, none survives; the three other build directories. Notes on the issue: four sentences of the comments it gives word for word hold in one reading of two |
| M3-44 E/filesystem.c a row of the check | 310 | accept | first round, 18 minutes. The command on the base (exit 2, the file is no row), twice on the head and in `merged`; no build compiles the four files and no test reads them, so no kept traces and no other build directory ("Limits"); the build and the 194 tests once on the head; the 39 hunks by a script over the tool: 31 not allowed, the 19 hashes of M3-47 and the 12 of M3-48, 8 allowed by the six lines, each read beside the source and the tree; the four files made again from the issue's words, the head's byte for byte; the list derived again from the units of the eight other rows; twelve breaks between two controls and one by hand, none survives. Notes on the issue: the words of two allowlist lines (`FP_OFF(lzwinbuf)+4`; a cast at 586-587) |
| M3-43 E/tiles.c a row of the check | 318 | accept | first round, 14 minutes. The command on the base (exit 2, the file is no row), twice on the head and in `merged`; no build compiles the four files and no test reads them, so no kept traces and no other build directory ("Limits"); the build and the 194 tests once on the head; the 14 hunks of `tiles.c` the table's units and hashes by a script over the tool, the 37 of `filesystem.c` the six of `klseek`, the 19 of M3-47 and the 12 of M3-48; the four hunks that differ in behaviour read beside the source with their conditional; the four files made again from the issue's words, the head's byte for byte; the list derived again from the units of the nine other rows; fourteen breaks between two controls and one by hand, none survives. Note on the issue: the source lines of the last hunk of `klseek` (646-647 for 645-646) |
| M3-46 nsqrtasm against its pragma | 317 | accept | first round, 32 minutes. The command on the base (exit 8, no test of that name: the change adds it), twice on the head and in `merged`; 129 kept traces of base, head and `merged`, no difference; the four build directories with the tests of `unit` (45, 45, 45, 37 under Wine) and the trace labels; the test made again from the 183 bullets, the head's bytes; the three models against the source statement by statement; the twelve instructions read at the 16 places of EXE 1.5 and the 16 of EXE 1.4, a search of the code objects finds no other; 16 breaks between two controls, each with the table's status and line, the three that pass those the issue names, one by hand. Notes on the issue: `MAKEFILE:16` for `MAKEFILE:14`; a sentence of a comment with two readings; a comment that cites line numbers of the tree (M3-60) |
| M5-24 regen_test holds its paths whatever the spelling of TMPDIR | 304 | reject | row 13, the issue the cause: the first comment line, which the issue gave word for word, said "no doubled /", and under bash a `TMPDIR` that begins with `//` leaves `$tmp` beginning with `//`. The rest held: the base exit 1 with nine `ok`, the head exit 0 twice with ten, four breaks, nine spellings of `TMPDIR`, the `cd` made to fail. Three notes on the issue (five or six `ok` for the break of `os.killpg`; whose `cd` refuses a link before `..`; `CDPATH`) |
| M5-24 regen_test holds its paths whatever the spelling of TMPDIR | 304 | accept | second round, 48 minutes, the same skeptic resumed on an answer of three comment lines: the file made again from the corrected bullets, the head's byte for byte; the clause held in 45 runs of lines 1 to 69 (fifteen spellings under `sh`, `bash` and `dash`); the command twice on the head and in `merged`, made twice because `master` moved with code; one break of the file again between two controls; the unit tests and seven checkers. Note: the parenthesis of the comment does not list all that `os.path.abspath` takes out |
| M3-45 MAXTILES as the 1996-11-12 engine has it | 323 | accept | first round, 42 minutes. The command on the base (exit 1 at once), twice on the head and in `merged`; 129 kept traces of base, head and `merged`, no difference; `covered.py`; the four build directories with every label; the change made again on bytes, the head's tree; the 92 uses held against the table by a script; the six source citations with their conditionals and 16 addresses of the three EXEs; the maxima of the game files by scripts of its own; seven breaks between two controls, six fail as the issue says and the seventh passes as it says, one by hand. Notes: a sentence of `docs/trace-format.md` the change makes false (M3-60); three `sizeof(gotpic)` lines the table of uses does not hold; a value the stub M3-58 had not read |
| M2-07 clock | 183 | reject | rows 21 and 13, the issue the cause of both: a test value it left open fails west of Greenwich ("in every time zone"), and a line number it told a comment to cite moved by the change's own include. 27 breaks killed, 123 traces equal on both trees |
| M2-07 clock | 183 | accept | second round, nothing; 24 breaks killed, 123 traces equal on both trees, the clock test under 599 time zones. One judgement: a timed run shown on an earlier commit counted, the port's code bytes being the same |
| M1-13 covered lines | 185 | accept | nothing; 21 breaks killed, the three data checks made by hand, each of 123 ports ends by itself with its lines. `master` moved with code after the verdict: merged tree made and run again. Notes: what `INT` does, a table that M2-07 moved |
| M2-08 file seam | 178 | reject | rows 13 and 21: a comment that claims more than holds, and `display.c` lost the project's assertions through the place of one include. The issue shared the cause: two of its sentences could not both hold since M2-04 |
| M2-08 file seam | 178 | accept | second round, on a new head: both points answered, eight breaks killed. `master` moved twice under it, once with code (176), which cost a second merged tree. One measured sentence of the issue had gone stale with the strict build |
| M2-09 sound off | 170 | accept | nothing; 77 files deleted, 26 functions that do nothing in their place, the three traces byte-equal to base. It stopped merging when 169 landed: its first review was stopped before a verdict and the author merged `master` |
| M2-14 baseline.py own flags | 173 | accept | nothing; the review made ten cases of its own for the ends the self-test does not reach, and they hold. The tree of M2-05 was only simulated: its pull request is the first real run |
| M2-13 trace types | 169 | accept | nothing; `<stdint.h>` left `trace.h`, which the issue did not say; `master` moved twice under the review, in `docs/` only, and each move cost it a merged tree |
| M1-12 replays | 176 | accept | nothing; the review made all 123 traces of 1.5 again in 78 minutes with four emulators and each was identical, then the eight of 1.4 and 1.3D, which the changed tools make too. `master` moved with code under it and cost a second merged tree. Today the port differs from DOS on 72 of the 120 replays |
| M1-25 regen.sh on signals | 156 | reject four times, accept | twice a moment where a shell trap fails; once the exit status while Python ends; once the pull request's text alone. Each time the issue was the cause or shared it |

- A change can be accepted and still be wrong, when its issue is. M1-14 does what its issue says,
  and the issue said that a call sent to another function always shows in the object file. The
  skeptic showed a case where it does not. Such a note becomes a new issue: three of the six
  tools got one.
- Authors find wrong issues before any review: a sentence that contradicted the acceptance
  command (M1-17), a boot floppy that does not start the 1.5 EXE (M1-02, found in M1-03), a
  citation that named other lines (M1-16). The issue is corrected first, then reviewed.
- Where an issue pins a result, the coordinator measures it first: the six counts of M1-16 came
  from a throwaway script, and the author's tool gave them at once. M1-04 pins the hash of every
  trace the same way.
- A tool that writes files or runs git meets environments its issue never described: a link, an
  exported `GIT_DIR`, a submodule's git directory. Each fresh skeptic found another one. It ended
  when the issue stated the rule they share (nothing is written, and nothing runs, outside the
  copy) and asked the tool to check that rule itself; and when rows 13 and 21 got a bound.
- A sentence the coordinator takes from an author's report is a claim like any other. M1-04 got
  one about a failing run ("no run is started, the others are stopped") that the script only
  keeps when the failing run is the oldest; the review found it, and the pull request was
  rejected for a sentence its code never promised. Read the code before the issue says it.
- A citation is checked by printing the cited lines with their numbers. The coordinator read
  the lines of M1-24's citation and still passed 1400 for 1399; the issue gave ranges that
  ended on the wrong line. An issue names the line of each statement it asks for.
- While a review runs an acceptance command of many minutes, the coordinator holds its pushes:
  step 9 repeats that command when `origin/master` has moved.
- A check that no input can reach alone cannot be broken for row 10. The issue says so, and the
  skeptic reads the code instead.
- Row 10 breaks one thing for each tested case. Which change is picked still decides some
  outcomes; what survives beyond the listed cases is a note.
- A review runs an acceptance command at least four times: on `base`, twice on `head`, in
  `merged`. One that takes hours is not run. M1-12's regenerated every trace, 2 hours 20 minutes
  once the replays are in: it now checks one replay, and the issue says who runs the whole once
  by hand. M3-13's plays `own/walk` alone since it was brought to standard, and says who runs
  the whole. The commands of M4-02 and M8-01 still run the whole of `regen.sh --check`; they
  change when their milestone is brought to standard.
- `ctest -L LABEL` exits 0 when no test has the label. An acceptance command that rests on a
  label calls `ctest` with `--no-tests=error`, or it passes before the change: M1-10's did.
- Many short runs go to CTest, one test each, under `-j8`: M1-27 has 120 and no tool of its
  own that supervises processes. Commands of later issues that play the replays get `-j8` when
  their milestone is brought to standard: one after the other the 120 take about 16 minutes.
- A pull request's text is reviewed like its code. The fourth review of M1-25 passed the code
  on 8300 signal rounds and rejected the text: it showed the run "before the change" with an
  older test. The coordinator's message to the author had asked for another run and for the
  history of the hand-ins, which `SKEPTIC.md` keeps out of the text. A message to an author
  repeats each run the issue asks the pull request to show, and asks for no history.
- A step made for the runner is not run by hand elsewhere. `preflight.sh` tests whether the
  game files can be written by making a file among them, which it removes. The coordinator's
  briefs for M1-10 asked for every workflow step by hand: its author and its review each ran
  it on this machine. No game file changed and nothing was left. A brief names the steps to
  run, and leaves that one out.
- The temporary volume (a 32 GB tmpfs, shared with the owner's other sessions) ran full while
  two reviews, an author's four emulators and a trial build worked. Dumps and copies the
  coordinator had left from the first measurements held 4.5 GB of it; they are deleted. The
  coordinator deletes a scratch copy or dump when its measurement is written down, and looks
  at `df` before it starts an agent.
- A skeptic's own reproducer started as a background job of its shell has `INT` ignored from
  the start. The brief says so.
- An agent stops only the processes it started. A drafting agent that cleaned up at the end
  of its work killed `duke3d` processes by name and by number; they were the ports of an
  author's test run, which lost 8 of 129 tests. Every brief now says: never `pkill` or
  `killall` by name, and no kill of a process whose command line does not name your own
  directories.
- An author can stop without handing in. One did, with three commits and no push; it was resumed.
- A reason an issue gives for a line of a test is held against the command: which of its
  calls runs that test, and with which environment. One was true of the 129 trace tests and
  false for the test it was written into (pull request 215).
- A brief made from an earlier one by replacing whole lines keeps what stands inside a
  line that was not replaced. One sentence on the diff of pull request 214 reached the
  reviews of 217 and 221. The generator of a brief now checks the words of the old diff too.
- A squash merge can land between a skeptic's last fetch and its merge. The commits in between
  were rule and backlog commits only; the coordinator runs the acceptance command on the merged
  `master` after every merge.

- Three rejections in a row had the issue as their cause (pull requests 178, 182, 183): two
  sentences that could not both hold, a list that left a thing open ("what a build needs"), a
  value given as a phrase ("one year after the epoch"), a line number of the tree that a
  comment was told to cite. An issue gives each test value as a number, names what a written
  file may claim, and has new comments cite names of the tree, never its line numbers.
- A sentence the coordinator adds to an issue after a review is a claim like any other. One
  said a directory is removed "on every way out", after three signals tried at three moments;
  the next review found the moment where it is not (pull request 182, second round). What a
  review saw at some moments is written as seen at those moments, with the limit.
- A cited source line is read with the block it lies in and with its callers. Two issues
  in a row gave an author words the coordinator had not held that far: a sentence true while
  a step runs and false while the step before the traps runs (pull request 226, found by
  18 runs with stand-ins before the review), and a sentence whose cited lines exist but lie
  in another game's block or in a function the named one never calls (pull request 223).
- A loop of a shell that waits for a file or a process needs an upper bound. Six such loops
  of three finished agents never ended, five of them for seven days: one waited for 27
  lines of a file that got 25, one for a line a tool never wrote, one for a process number
  that `pgrep -f` took from its own shell. Each kept its agent "waiting on its own
  background work". Briefs say so now.
- A wildcard `rm` refused to a drafting agent left files derived from the EXE in its
  directory. A brief says: remove what was derived from the game files one file at a time,
  by its full path.
- An issue that changes a constant gives, beside the lines that name it, the `sizeof` of each array
  it sizes and the sentences under `docs/` that state its value. Pull request 323 (`MAXTILES`) made
  `docs/trace-format.md:69-70` false and changed what three `clearbufbyte(gotpic,sizeof(gotpic),0L)`
  lines clear, none of which its table of uses held; the source has the same three lines, so nothing
  was wrong, and nobody had looked.

An author round took 3 to 37 minutes, a review 10 to 34, and a review costs more than the change
it reads. Nothing is known yet about fixes and refactors of simulation code.

## Sizes

M1 is written out in full. Later milestones are compact and their sizes are estimates. Before a
milestone starts, its issues are brought to the standard of M1 with what the finished ones taught:
exact values, what is tested, no file shared between independent issues.

Two are open-ended by nature: M8, one pull request per function of the 1.3D EXE that differs, and
M11, whose size depends on how much of the code the corpus runs (M11-05).

## No test covers

- A real window, a real sound device, a real keyboard: every test is headless.
- The macOS build with retail data. Windows is covered by a cross-build under Wine (M3-21), and
  both by the shareware demos from M9 on.
- Whether mixed sound equals a Sound Blaster's output. Calls and OPL register writes are compared.
- How long each step of a fade is shown.
- Play against DOS machines: out of scope.
- A rule that must hold at every moment of a shell script cannot be met: a trap runs between any
  two commands, a signal sent to a child before its `exec` is lost, and each review of M1-25
  found another moment. The coordinator's own measurement passed because its stand-in ended at
  once, which the real tool does not. Where a tool must survive signals, the issue names the
  mechanism and its limits (Python, a handler that only notes, a process group for each child,
  `KILL`, the signals blocked before the end), the coordinator tries it first with a stand-in
  that fails as the real tool does, and the tests are of that mechanism. The third review found
  no round that left anything, and one more moment for the exit status: Python puts the default
  handlers back just before it ends. A limit is stated for each signal it was measured with.
  M3-23 gave a head comment such a sentence again (pull request 226): the comment of a shell
  tool says what its traps do, and the start of a child is one of its limits, tried with the
  shell held at the fork by a tracer before the words are given.
