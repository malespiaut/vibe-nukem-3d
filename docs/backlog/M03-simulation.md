# M3 Vanilla 1.5 simulation

Exit test: `sh -c 'python3 tools/check/converge.py --all && python3 tools/trace/status.py --all-equal && for b in build build-clang build-uchar build-mingw; do ctest --test-dir $b -L "retail|replay|own" --output-on-failure || exit 1; done'`

Every simulation file equals the reconstructed 1.5 source apart from allowlisted hunks, and the
port equals the 1.5 EXE on the shipped demos, on their replays over all maps and on the project's
own demos, built with GCC, with Clang, with unsigned `char`, and for Windows.

## M3-01 Clang in the trace test, krand calls in the EXE's order

- Kind: fix
- Depends: M1-27
- Traces: may change: 69 replays leave the EXE at a `dead_flag` under GCC today and become `equal`
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && cmake -B build-clang -S . -DCMAKE_C_COMPILER=clang && cmake --build build-clang -j8 && for b in build build-clang; do ctest --test-dir $b -L "retail|replay|own" -j8 --no-tests=error --output-on-failure || exit 1; done && python3 tools/trace/status.py --check'`
- Runs on: data

Goal: the port gives the EXE's trace whichever of GCC and Clang builds it. C leaves open the
order in which the arguments of a call and the operands of `+` and `&` are evaluated. Where two
`krand()` calls stand in one such expression, the compiler picks which runs first, and the
random numbers land in different places. Each such call goes into a local first, in the order
the 1.5 EXE has (AGENTS.md section 7, first row), and Clang builds the tree. No file of
`tests/traces/` changes: those are the EXE's. The port's own trace changes.

**What the tree has**, at `a94f52a`. `Game/src/actors.c`, `game.c`, `gamedef.c`, `player.c`,
`sector.c` and `duke3d.h` are there as at `9917f72`, where the scratch change below was made.

- `CMakeLists.txt` gives `-fno-aggressive-loop-optimizations` to every compiler. Clang 23.1.5
  stops on it at the first file of the tree: `clang: error: unknown argument:
  '-fno-aggressive-loop-optimizations'`.
- 38 statements hold two or more `krand()` calls (through `TRAND`) that C does not order: 23
  written out, in the first table, and the 15 uses of `RANDOMSCRAP` (`Game/src/duke3d.h:186`),
  which gives seven calls to `EGS` as arguments, in the second table. Counted two ways. The
  agent that drafted this text walked Clang's syntax tree. The coordinator split the
  preprocessed text of `Game/src/*.c` and `Engine/src/*.c` at `;`, `{` and `}`: 39 pieces hold
  two or more `krand(`, and one of them is ordered by its `if`, `sector.c`, `if(
  (krand()&255) < 32 ) animwall[p].tag = 128<<(krand()&3)`.
- The same walk looked for a `krand()` call that stands unordered beside another call, taking
  as harmless a hand-made list (`mulscale` and its family, `klabs`, `ksgn`, `ldist`, `dist`,
  `inside`, `getangle`, `min`, `max`): it found none. It found 11 pairs of other calls, none
  with `krand()`: seven of `mulscale` or `dmulscale` in `Engine/src/engine.c`, two of
  `toupper` in `Game/src/global.c`, and in `Game/src/game.c` `fakedomovethings`
  (`ceilingspace`, `floorspace`) and `opendemoread`. Nobody read those callees; they are not
  this issue's. The walk is not in the tree.
- GCC 16.2.1 evaluates the arguments of a call last to first, as the EXE does, and the
  operands of the `dead_flag` line right to left, as the EXE does not. Clang evaluates both
  first to last. So GCC leaves the EXE on one statement and Clang on 37.
- `tests/corpus-status.txt` has 120 lines, 48 of them `equal`. With the flag given to GCC
  alone and nothing else changed, the agent measured the Clang build: 14 of the 120 replays
  equal, and the three `retail` tests fail.

**The order in the 1.5 EXE**, read by the coordinator on 2026-12-13 at each address below. Each
address is a `call` instruction: of `EGS` (0x18850), or of `krand` (0x76455) where the row
gives two. `RECON:` and `2003:` hold the statements as the tree has them
(`RECON: PLAYER.C:3201` for `dead_flag`); the order is the compiler's, which no source shows.

- Arguments: the last argument is evaluated first, in each of the 37 statements. Before each
  cited `call` of `EGS` stand as many calls of `krand` as the statement has, and what is done
  with each result (its mask or its modulus, and what it is added to) names the argument. For
  `guts`: 0x2918d (masked with 0x7ff, taken from -512: `zv`), 0x2919a (with 0x1f, 48 added:
  `ve`), 0x291c4 (with 0x1fff: `z`), 0x291d0 (with 0xff, added to `s->y`), 0x291df (with
  0xff, added to `s->x`). For the two `cansee` statements of `movefta` the first call's result
  is taken from `ps[p].oposz` and the second's from `s->z`.
- `dead_flag`: the call at 0x501ef is masked with 1, shifted by 10 and taken from 512; the
  call at 0x50202 follows and its low byte is added. The left operand is first.

The 23 statements written out. "Locals" is the EXE's order, named after the argument each
feeds; "Runs" is how often the statement ran in the 51 plays of `covered.py` on `9917f72`,
counted by the agent with gcov:

| File and line | Function | Calls | Locals, in the EXE's order | EXE 1.5 | Runs |
|---|---|---|---|---|---|
| `actors.c:745` | `lotsofmoney` | 2 | `a` `z` | 0x28f8e | 1 |
| `actors.c:755` | `lotsofmail` | 2 | `a` `z` | 0x2900e | 0 |
| `actors.c:765` | `lotsofpaper` | 2 | `a` `z` | 0x2908e | 0 |
| `actors.c:799` | `guts` | 5 | `zv` `ve` `z` `y` `x` | 0x291fd | 328 |
| `actors.c:832` | `gutsdir` | 2 | `zv` `ve` | 0x2933c | 0 |
| `actors.c:949` | `movefta`, first `cansee` | 2 | `z2` `z1` | 0x296e5, 0x29709 | 82450 |
| `actors.c:952` | `movefta`, second `cansee` | 2 | `z2` `z1` | 0x29731, 0x29757 | 102591 |
| `actors.c:1943` | `movestandables` | 5 | `zv` `ve` `a` `pn` `z` | 0x2bc46 | 16 |
| `actors.c:3655` | `moveactors` | 3 | `zv` `ve` `a` | 0x304a6 | 0 |
| `actors.c:3692` | `moveactors` | 4 | `zv` `ve` `a` `pn` | 0x30715 | 8 |
| `actors.c:3805` | `moveactors` | 4 | `zv` `ve` `a` `pn` | 0x30c11 | 16 |
| `game.c:10321` | `vglass` | 4 | `ve` `a` `pn` `z` | 0x270d7 | 0 |
| `game.c:10336` | `lotsofglass`, first | 2 | `zv` `ve` | 0x271c0 | 8 |
| `game.c:10367` | `lotsofglass`, second | 2 | `zv` `ve` | 0x27358 | 620 |
| `game.c:10380` | `spriteglass` | 3 | `zv` `ve` `s` | 0x27415 | 80 |
| `game.c:10424` | `lotsofcolourglass`, first | 3 | `zv` `ve` `z` | 0x2761f | 0 |
| `game.c:10447` | `lotsofcolourglass`, second | 2 | `zv` `ve` | 0x2779f | 0 |
| `gamedef.c:2646-2650` | `parse`, the debris case | 8 | `zv` `ve` `a` `yr` `xr` `z` `y` `x` | 0x3e527 | 427 |
| `player.c:129` | `tracers` | 3 | `a` `yr` `xr` | 0x49914 | 24 |
| `player.c:2565` | `processinput`, `dead_flag` | 2 | `hi` `lo` | 0x501ef, 0x50202 | 1 |
| `sector.c:2020` | `checkhitsprite` | 5 | `zv` `ve` `a` `pn` `z` | 0x5cf3d | 0 |
| `sector.c:2035` | `checkhitsprite` | 4 | `zv` `ve` `a` `pn` | 0x5d00b | 12 |
| `sector.c:2066-2067` | `checkhitsprite` | 4 | `zv` `ve` `a` `pn` | 0x5d23e | 15 |

`zv` is the argument `zvel` of `EGS`, `ve` its `ve`, `a` its `a`, `pn` its `pn`, `s` its `s`,
`yr` and `xr` its `yr` and `xr`, `x`, `y`, `z` its position; `z1` and `z2` are the two heights
of `cansee`; `hi` feeds `(TRAND&1)<<10` and `lo` feeds `TRAND&255`.

The 15 uses of `RANDOMSCRAP`. Each is, in the EXE, seven calls of `krand` in the order `zv`
`ve` `a` `pn` `z` `y` `x` and then the cited `call` of `EGS`; the coordinator read all 15:

| File and line | Function | EXE 1.5 | Runs in the 51 plays |
|---|---|---|---|
| `actors.c:1505` | `movefallers` | 0x2ac8c | yes |
| `actors.c:1794` | `movestandables` | 0x2b64b | no |
| `actors.c:2076` | `movestandables` | 0x2c0f8 | yes |
| `actors.c:2383` | `movestandables` | 0x2cc55 | yes |
| `actors.c:3245` | `moveactors` | 0x2f2cf | yes |
| `actors.c:3430` | `moveactors` | 0x2fb66 | yes |
| `actors.c:3445` | `moveactors` | 0x2fc83 | yes |
| `actors.c:4122` | `moveactors` | 0x31732 | yes |
| `actors.c:4323` | `moveactors` | 0x31dd0 | no |
| `actors.c:4334` | `moveactors` | 0x31ea6 | no |
| `actors.c:4352` | `moveactors` | 0x31fbc | no |
| `actors.c:6066` | `moveeffectors` | 0x35f5d | yes |
| `actors.c:7068` | `moveeffectors` | 0x388ae | yes |
| `sector.c:2049` | `checkhitsprite` | 0x5d14f | yes |
| `sector.c:2278` | `checkhitsprite` | 0x5da9e | no |

Of the 38 statements 25 run in the plays and 13 do not: 8 of the first table and 5 of the
second.

**The change**, file by file:

1. `Game/src/actors.c`, `game.c`, `gamedef.c`, `player.c`, `sector.c`: each of the 23 statements
   becomes a block in braces. It holds one `i32` local for each call, named `rnd_` and the
   name of the table, each set from `TRAND` in a statement of its own, in the table's order,
   and then the statement with the locals where the calls stood. A comment above the locals
   cites the row's address or addresses as `EXE 1.5 0x...` and says which comes first. No
   other line of these files changes.
2. `Game/src/duke3d.h`: `RANDOMSCRAP` becomes a `do { } while(0)` with the seven locals in the
   order `zv` `ve` `a` `pn` `z` `y` `x` and the `EGS` call. Its comment cites `EXE 1.5 0x2ac8c`,
   the first use, and says that the last argument is evaluated first. The 15 lines that use the
   macro do not change.
3. `CMakeLists.txt`: `-fno-aggressive-loop-optimizations` goes to GCC alone, as
   `$<$<C_COMPILER_ID:GNU>:-fno-aggressive-loop-optimizations>`. Nothing else of the file.
4. `tests/corpus-status.txt`: written by `python3 tools/trace/status.py --write`. 69 lines go
   from a tic to `equal`; no other line changes. The three lines that keep a tic are
   `1.5/demo1@E4L9 511`, `1.5/demo2@E4L9 1436` and `1.5/demo3@E4L9 441`.
5. `tools/check/allowlist/`: one line for each new hunk of the four files `converge.py`
   compares (`actors.c`, `gamedef.c`, `player.c`, `sector.c`; it does not compare `game.c`),
   reason `bug`, citing the row's EXE address. `player.c.txt` and `sector.c.txt` are new.
   Decided by the coordinator: the order a compiler gave to what C leaves open is written
   under `bug`, the reason AGENTS.md section 5 has for "explicit reproduction". The scratch
   change needed 17 lines; one of them is for the closing brace of the block of `gutsdir`,
   which the comparison shows as a hunk of its own. `tools/check/converge.json` does not
   change.
6. `README.md`, under "Build": `GCC, the one compiler that builds the tree today,` becomes
   `GCC or Clang, the two compilers that build the tree today,`. Nothing else of the file.
   The sentence is M2-10's and this change makes it false; what stands behind the new one is
   this issue's command, on Linux, with GCC 16.2.1 and Clang 23.1.5. Added on 2026-12-13,
   after the author had started.
7. No workflow and nothing under `tools/ci-runner/`: see "Not here". `tools/tracespike/` stays
   as it is; `port-evalorder.patch` there showed the cause and is not the fix.

**Measured.** By the agent that drafted this, on a scratch change (`ceb6ed5`, never pushed)
over `9917f72`, GCC 16.2.1 and Clang 23.1.5:

- With the change the port's traces under GCC and under Clang are the same bytes on the 123
  lines the port plays (3 shipped demos, 120 replays), and 117 replays are `equal` under each.
  Before it, GCC has 48 and Clang 14. 71 of the port's 123 traces change under GCC, each first
  in the column `ps`.
- `python3 tools/check/covered.py 9917f72 HEAD` exits 1: 35 changed lines that no play runs,
  14 of `actors.c`, 14 of `game.c`, 7 of `sector.c`. They are the lines of the 8 statements of
  the first table whose "Runs" is 0. This kind of change does not ask `covered.py` to pass.
- `CC=clang python3 tools/check/baseline.py --print` exits 0 and counts 4254 warnings; GCC
  has 4120. Not made again: see "Settled" below.
- Breaks, judged by the 123 tests of `retail|replay` of each build:

| Break | GCC | Clang |
|---|---|---|
| `RANDOMSCRAP`: the locals `y` and `x` swapped | 28 fail | 28 fail |
| `guts`: `zv` and `ve` swapped | 54 fail | 54 fail |
| `dead_flag`: `hi` and `lo` swapped | 69 fail | 69 fail |
| `dead_flag` in its old form | 69 fail | pass |
| `lotsofglass`, second, in its old form | pass | 21 fail |
| `vglass` in its old form (0 runs) | pass | pass |
| `gutsdir`: `zv` and `ve` swapped (0 runs) | pass | pass |
| the flag given to Clang again | | the build stops |

By the coordinator, on 2026-12-13:

- The command on `121c4e2` (the code of `a94f52a`), with a GCC build already there: exit 2 in
  30 seconds, at the first file of the tree in `build-clang`, with the line of Clang above.
- The scratch change on `9917f72`: exit 0 in 234 seconds, `100% tests passed out of 123` twice.
- The scratch change put on `a94f52a` (`a42a6ca`, never pushed), other agents building on
  the machine: exit 0 in 308 seconds from a tree with no build directory and in 242 on what
  that left, `100% tests passed out of 123` twice in each run. The 22 tests of `unit` pass in
  `build` and in `build-clang`. `converge.py --check` exits 0 after `fetch_refs.sh`
  (`the counts of tools/check/converge.json hold`); `baseline.py --check a94f52a` and
  `style.py --check a94f52a` exit 0 (`not worse than`); `licences.py` exits 0;
  `python3 tools/trace/status.py --improved a94f52a` exits 0. The status file's diff is 69
  lines, each from a tic to `equal`.
- With the line of `1.5/demo1@E1L2` put back to its tic, 1665, the test
  `trace_1.5/demo1@E1L2` of `build` fails; `status.py --check` still exits 0, since it plays
  nothing.

**Tested by the acceptance command**, each broken once and seen to fail it (the table above):

- Clang builds the tree: the flag given to Clang again stops the build of `build-clang`.
- The order of the locals of `RANDOMSCRAP`, of `guts` and of `dead_flag`: two locals swapped
  fail replays under both compilers.
- That `dead_flag` and the second statement of `lotsofglass` are written with locals: each in
  its old form fails replays under one compiler, GCC for the first and Clang for the second.
- The 69 lines of the status file: one put back to its tic fails the replay test of its
  name.

**Not tested by it:**

- The 20 other statements of the first table and the uses of the macro one by one. The author
  swaps two locals in each of the 12 others of the first table that run, builds with GCC,
  runs the 123 tests and reports how many fail. A statement that no test fails for, and the 13
  that no play runs, rest on the EXE alone: for each of those the pull request shows the
  disassembly from the first `krand` call to the cited `call`, as text, and no more of the
  EXE (AGENTS.md section 5, "Fix toward vanilla").
- The order in the 1.3D and 1.4 EXEs: not read. The port plays no line of those versions.
- The three lines of E4L9, which keep their tics: another cause, not this issue's.
- Clang's warnings: `baseline.py --check` compares the base and the head under the compile
  commands of `build/`, which the acceptance command configures with GCC.
- The 11 pairs of calls that are not `krand()`, above.
- That a workflow builds with Clang: none does. macOS and Windows.
- The frames the port draws under Clang: the label `selfframes` is not in the command, and one
  of its three tests fails in `build-clang` ("Settled after its first review", below).

**Not here:** the Clang build of `retail.yml` and `clang` in the runner image, which are the
owner's (`docs/backlog/README.md`, "What only the owner does"): the session's permission
system refused an author's edit of a workflow under M2-05. A baseline of Clang's warnings.
The 1.3D and 1.4 branches. The E4L9 divergence. A check that finds unordered calls by itself.
What `Engine/src/engine.c` draws when Clang compiles it (M5-02).

Known since M3-02 landed (`6e294ab`), by the coordinator: the corpus has one more line,
`own/walk`, with a test of the label `own`, and `tests/corpus-status.txt` has 121 lines. The
acceptance command names that label, so that each compiler plays the line. The counts of the
text above are those of `a94f52a` and of the 120 replays.

Settled from what its author raised (pull request 198):

- The allowlist has 17 lines for 18 new hunks: the blocks at 0x30715 and 0x30c11 of
  `moveactors` have the same text and so one hash, and one line cites both addresses. "One
  line for each new hunk" of item 5 holds for the 16 others.
- `covered.py` names 36 lines for the author and not the 35 of the scratch change: the
  statement at 0x5cf3d of `sector.c` stands on one more line. They are the lines of the same
  8 statements.
- The counts of warnings under "Measured" (4254 and 4120) are the drafting agent's on
  `9917f72` and were not made again. On `6e294ab` the coordinator's `baseline.py --print` ends
  with `total warnings 2055` under GCC; the author counts 2055 under GCC and 2122 under Clang
  on its change. No baseline is committed: `baseline.py --check BASE` measures the base and
  the head with the compile commands of `build/`, and `CC` decides only when `build/` is
  made. The two sentences that said otherwise are corrected above.
- The line of `README.md` that item 6 changes has 101 columns after it. No rule bounds a line
  of that file and nothing else of it may change: it stays.
- The failing run before the change was made on `d95c416` with the command as it stood then,
  without the label `own`: exit 2 in 66 seconds at Clang's `unknown argument`. With the flag
  given to GCC alone and nothing else, 110 of the 123 tests of `build-clang` fail, the three
  of `retail` among them, and the 123 of `build` pass.
- The author's numbers on `14966bc`, to be compared with the review's: the command exits 0 in
  316 seconds from a tree with no build directory and in 248 on what that left, `100% tests
  passed out of 124` in each build each time. The status file has 121 lines, 118 of them
  `equal`. The traces of the 124 lines the port plays are the same bytes from `build` and
  from `build-clang`.
- The breaks of the table, `covered.py` and the 12 swaps were made on `6039ef9` and judged by
  the 123 tests of `retail|replay`; the commits after it change no C file. Each of the 12
  swaps fails at least one test under GCC (1 to 49 tests), so the disassembly of the pull
  request is that of the 13 statements no play runs.

Settled after its first review (pull request 198, rejected on rows 2 and 22, one test):

- What the review saw on `14966bc`: the test `frames_1.5/demo1` (label `selfframes`) passes in
  `build` and fails in `build-clang`, `1.5/demo1: first difference at frame 163, tic 492:
  indexes`, the same in five runs over three Clang builds. 5 of the 901 frames differ, at tics
  492, 738, 1197, 1875 and 2490, in the indexes alone; `frames_1.5/demo2` and `demo3` pass
  under Clang. It follows one object: the Clang build linked with `engine.c.o` of the GCC
  build draws the 901 frames. The traces of the 124 lines are the same bytes under both
  compilers. On the base with the flag given to GCC alone, under Clang, the three tests of
  `selfframes` fail and 111 of the 124 trace tests.
- It is not this issue's. The change touches no file of `Engine/src`; no Clang build of the
  tree existed before it, so no frame test passed under Clang that fails now; the files of
  `tests/selfframes/` were written from a GCC build (M2-04) and say what that build draws, not
  what the EXE draws. The command asks under Clang for the labels `retail`, `replay` and `own`
  and not for `selfframes`: this text did not say why, and says now, in "Not tested by it" and
  "Not here", that the frames under Clang are not held.
- Its owner is M5-02, the frame test against the EXE, which has the finding in its text. A
  lead of the review that is simulation code (`getzrange`) is noted in M3-06.
- Rows 2 and 22 compare a test with itself in one build directory. `docs/backlog/SKEPTIC.md`
  ("Limits") says so now, and what holds in a build directory that the base cannot make.
- The pull request text names, under what was not checked, the tests of `selfframes` in
  `build-clang` and what the review saw of them.
- Read by the review, left as they are: the locals are declarations with an initialiser
  (`i32 rnd_a = TRAND;`), which is the form meant by "each set from `TRAND` in a statement of
  its own": one declaration for each call, in the table's order. In `tracers` the cited `call`
  at 0x49914 is shared by both branches of the `if`, and the three calls of `krand` reach it by
  a jump: the sentence that as many calls of `krand` stand before each cited `call` holds
  there by the flow of control. Two lines added to `tools/check/allowlist/actors.c.txt` have
  101 and 104 columns: an allowlist line is one hunk with its reason and its citation, and
  stays on one line. For the 12 swaps the author gives how many tests fail for each, which
  the item above asks for now.
- No other row. The review's numbers on `14966bc`: the command exits 0 in 369 seconds from a
  clean tree and in 330 on what that left, `100% tests passed out of 124` in each build each
  time; on the base it exits 2 in 57 seconds at Clang's `unknown argument`. Each of its seven
  breaks was killed. It read the EXE at the 27 addresses of the comments and at the 14 other
  uses of the macro, and each is the call the table says, with the calls of `krand` in the
  order of the locals. `status.py --improved` on the base's commit exits 0; between base and
  head 71 of the 124 traces of the port differ: the 69 replays that become `equal`, and
  `1.5/demo1@E4L9` and `1.5/demo2@E4L9`.

Seen by its second verdict, left as it is (pull request 198, accepted, merged as `bd95553`):

- No row under the rules of `515230c`, by the skeptic that rejected, resumed: the head had
  not moved, its runs stood, and nothing was built again for the verdict. In `build-clang`
  the 124 tests of `retail`, `replay` and `own` pass on the head and in the merged tree, and
  `frames_1.5/demo1` fails there as reported (M5-02).
- `master` moved with code twice before the merge (M3-08, then M2-20). The merged tree was
  made again each time, without conflict, and the command run in it: exit 0 in 347 and in 359
  seconds, `100% tests passed out of 126` in `build` and in `build-clang`, the two tests of
  M3-08 among them; `selfframes` 3 of 3 in `build`, 2 of 3 in `build-clang`.
- By the coordinator on `bd95553`, with kept build directories: the command exits 0 in 388
  seconds, `100% tests passed out of 126` in `build` and in `build-clang`.
- Counted by the review in the sources: 39 pieces between `;`, `{` and `}` hold two or more
  calls of `krand` on the base, and one on the head, the one whose `if` orders them.

## M3-02 Demo maker

- Kind: non-simulation
- Depends: M1-27
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && python3 -m unittest discover -s tools/trace -p "test_mkdemo.py" && ctest --test-dir build -L "unit|retail" --no-tests=error --output-on-failure && ctest --test-dir build -L own --no-tests=error --output-on-failure && sh tools/oracle/regen.sh --check --only own/walk && python3 tools/trace/status.py --check'`
- Runs on: data

Goal: the corpus gets demos that the project writes itself. M3-03, M3-06 and M3-07 need demos that
reach lines no shipped demo reaches, and M3-11 needs the file format both ways. This issue brings
the tool that makes a 1.5 `.DMO` from a text script, the first script, and the corpus line
`own/walk` with its DOS trace.

**What the tree has**, measured at `9917f72`:

- No tool writes a demo. `tools/tracespike/savdec.py` decodes the blocks of Ken's `dfwrite` for
  savegames; nothing makes them. `Game/src/game.c` has `opendemowrite`, `record` and
  `closedemowrite`, which M3-11 owns and which this issue does not read as evidence.
- `tests/corpus.txt` has 132 lines, `NAME VERSION DEMO MAP TICS`: 11 shipped demos and 120
  replays of 1.5, and one more line is the change. A demo is a file of the install:
  `dostrace.py --demo NAME` copies the install and passes `/dNAME` to the EXE, `port.py` links
  `DEMO` of the install into its directory. Neither can be given another file.
- `CMakeLists.txt` makes a `retail` and a `selfframes` test for each 1.5 line whose name has no
  `@`, and a `replay` test for each with one. A line `own/walk` would match the first rule.
- `status.py` and `tests/corpus-status.txt` hold the lines whose name has an `@`: 120, of which
  48 say `equal`. `covered.py` plays the three shipped demos and each line of that file that
  says `equal`.
- `.github/workflows/oracle.yml` runs the whole of `regen.sh --check`; `retail.yml` runs the
  labels `unit` and `retail` only. No workflow runs `replay`.

**The 1.5 demo file.** Sources: `RECON: GAME.C:8569-8641` (`opendemowrite`, `record`,
`closedemowrite`), `RECON: DUKE3D.H:69` (`BYTEVERSION` 117 for 1.5; `2003: DUKE3D.H:57` has 116, the
version of 1.3D and 1.4), `RECON: DUKE3D.H:273-278` (`input`), `RECON: DUKE3D.H:76` (`RECSYNCBUFSIZ`
2520), `RECON: DUKE3D.H:311` (`user_name[MAXPLAYERS][32]`, `RECON: BUILD.H:12` `MAXPLAYERS` 16),
`KEN: CACHE1D.C:428-608` (`LZWSIZE`, `dfwrite`, `compress`). The text of `dfwrite` and `compress` in
`2003: SRC/CACHE1D.C` is `KEN:`'s apart from line ends; the 1996-11-12 engine
(`build/refs/recon-build/CACHE1D.C:764-913`) differs only in `#if` branches for older builds. `2003:
GAME.C:7722-7788` is the same code, with `NULL` in the `fopen` test. A `long` is 4 bytes, `int32` 4,
`short` 2, plain `char` is unsigned (AGENTS.md, 7). All numbers are little-endian. One player:

| Offset | Bytes | Field | Written by |
|---|---|---|---|
| 0 | 4 | count of input records: tics times players, patched at the end | `GAME.C:8585`, `8635` |
| 4 | 1 | `BYTEVERSION`, 117 | `8586` |
| 5 | 1 | `volume`, `ud.volume_number`, from 0 (E1 is 0) | `8587` |
| 6 | 1 | `level`, `ud.level_number`, from 0 (L1 is 0) | `8588` |
| 7 | 1 | `skill`, `ud.player_skill` | `8589` |
| 8 | 1 | `coop`, low byte of `ud.m_coop` | `8590` |
| 9 | 1 | `ffire`, low byte of `ud.m_ffire` | `8591` |
| 10 | 2 | `players`, `ud.multimode` | `8592` |
| 12 | 2 | `monsters_off`, `ud.m_monsters_off` | `8593` |
| 14 | 4 | `respawn_monsters` | `8594` |
| 18 | 4 | `respawn_items` | `8595` |
| 22 | 4 | `respawn_inventory` | `8596` |
| 26 | 4 | `playerai` | `8597` |
| 30 | 512 | `ud.user_name`, 16 names of 32 bytes; player 0 first, text then zero bytes | `8598` |
| 542 | 4 | `auto_run` | `8599` |
| 546 | 128 | `boardfilename`, all zero here: no user map | `8600` |
| 674 | 1 | `aim_mode` of player 0, low byte of `ps[0].aim_mode` | `8602-8603` |
| 675 | | the blocks of the inputs | `8620`, `8632` |

The inputs. One record is 10 bytes (`DUKE3D.H:273-278`, packed, as the three shipped demos
show): `avel` (signed byte), `horz` (signed byte), `fvel` (signed 16 bits), `svel` (signed 16
bits), `bits` (unsigned 32 bits). `fvel` and `svel` are not forward and strafe: `getinput`
(`RECON: PLAYER.C:2490-2732`) stores `momx` and `momy`, the velocity on the map's x and y axes,
`mulscale9(vel, sintable[...])` of the view angle plus friction, and `processinput` adds
`fvel*doubvel<<6` to `posxv` (`PLAYER.C:3971`). `bits` is the button word of `getinput` (bit 2
fire, bit 5 run, bits 8 to 11 the weapon).

The tics go to files in calls of at most `RECSYNCBUFSIZ` records (`record`, `GAME.C:8618`): N
tics are `N div 2520` calls of 2520 records and one of the rest, when it is above 0. For one
player the order is: the call's first record as it is, then each record minus the one before it,
byte by byte modulo 256, taken inside the call and continued over its blocks. Those bytes fill a
buffer; whenever it holds more than `LZWSIZE` less 10, 16374 bytes, `compress` turns it into a
block (`CACHE1D.C:523`, `533`), so the first block of a full call holds 1638 records, 16380 bytes,
the second 882 records, 8820, and a call of fewer records is one block when it is under 1638.
The file holds, for each block, its length as 16 bits, then the block. The block is what `compress`
(`CACHE1D.C:548-608`) returns: 16 bits for the number of bytes it was made from, 16 bits for the
entries (`addrcnt`, 0 for a block stored as it is), then the bits, or, stored, the bytes. A block is
stored when the code stream, 32 bits of header included, rounded up to bytes is not shorter than
the bytes it was made from. `closedemowrite` (`GAME.C:8626-8640`) writes the last call, then the
count at offset 0; the file ends with the last block.

`compress` is ported statement by statement. What the port needs besides the text: its tables
are `lzwbuf1` (the byte of an entry, entries 0 to 255 are their own value), `lzwbuf2` (first
child, `-1` for 0 to 255 and for each new entry) and `lzwbuf3` (next sibling, `-1` for each new
entry); the output buffer is zeroed up to `(n+15)+3` rounded to 4 bytes and each code is OR-ed
into the 32-bit little-endian word at byte `bitcnt>>3`, shifted by `bitcnt&7`; the code is
`numbits` wide, which starts at 8 and grows when `addrcnt` passes `oneupnumbits`, and loses a bit
when `addr & ((oneupnumbits>>1)-1)` is above `(addrcnt-1) & ((oneupnumbits>>1)-1)`; the loop
stops at the end of the input or when `bitcnt` reaches `8n`, and one more code follows it. At
the end of the input the original reads one byte past it for an entry that is not read again:
the port writes 0.

A count of 0: `closedemowrite` stores the count only when `ud.reccnt` is above 0 after the last
`record`, so a demo whose number of records is a multiple of 2520 keeps count 0 in the file the
original makes (`GAME.C:8630-8637`). The tool writes the count of the script instead; reading
such a file works (`playback` reads calls of `min(reccnt, 2520)`, `GAME.C:8711-8712`). This is a
choice and no behaviour of the original.

Made again from their decoded fields and inputs, with the tool's `dfwrite`, on 2026-12-13:

| Demo | Tics | Bytes | Blocks (bytes held, entries) | sha256, shipped and made again |
|---|---|---|---|---|
| `DEMO1.DMO` | 2706 | 11140 | 16380 (4681), 8820 (2961), 1860 (842) | `e20d990faa9e5b40081504bb59f39ed43507697b51802eb1387bd76ab8e58bc5` |
| `DEMO2.DMO` | 3936 | 16417 | 16380 (4904), 8820 (2830), 14160 (4444) | `4823e8e18194214f865aefeced53452826b6b35bca9d5f94da873f542b6722dd` |
| `DEMO3.DMO` | 3237 | 9225 | 16380 (3691), 8820 (1952), 7170 (1651) | `e9ad36a3dc9d71674b74fd51af81f5747d76f005c83ffd70703b57def53397d6` |

The two sides have the same checksum for each: all three are made again byte for byte. No shipped
demo holds a stored block, a second call of one record, or a last call of exactly 2520 records; see
"Not tested by it".

**The script.** Text, ASCII, lines ended by `\n`, `#` starts a comment to the end of the line,
words split at white space (a `\r` before `\n` is white space). A line is blank, a header line
`FIELD VALUE` or a tic line. A number is `-` then decimal digits with no leading zero (or `0`),
or `0x` and hex digits; where the table gives no minus sign it is refused. A header line may
come anywhere, once for each field; the file holds at least one tic line.

| Header field | Range | Default | File |
|---|---|---|---|
| `volume`, `level`, `skill`, `coop`, `ffire`, `aim_mode` | 0 to 255 | 0 | one byte, offsets 5 to 9 and 674 |
| `players` | 1 to 1 | 1 | 16 bits at 10: multiplayer demos are M10's |
| `monsters_off` | 0 to 65535 | 0 | 16 bits at 12 |
| `respawn_monsters`, `respawn_items`, `respawn_inventory`, `playerai`, `auto_run` | 0 to 2147483647 | 0 | 32 bits at 14, 18, 22, 26, 542 |
| `name` | 1 to 31 characters, code 32 to 126, the rest of the line, up to a `#` | empty: 32 zero bytes | text then zeros, offset 30; the other 480 bytes are zero |

| Tic key | Range | Default | Record field |
|---|---|---|---|
| `bits` | 0 to 4294967295 | 0 | `bits` |
| `fvel`, `svel` | -32768 to 32767 | 0 | `fvel`, `svel` |
| `avel`, `horz` | -128 to 127 | 0 | `avel`, `horz` |

A tic line is `tic COUNT` and then the keys, each at most once, as `key=number` with no space:
COUNT tics with those inputs. A key left out is 0 for that line, not what the line before it
had. COUNT is 1 to 1048576, and the tics of the script are at most 1048576 in all; that bound is
the project's, so that the tool ends. What is refused, with the line number and the reason (the
reason is a sentence of the cases below): a word that is no field and no `tic`, a field twice, a
field without a value or with two, a number out of its range or not of the form above, a key
that is no key or is given twice or has no `=`, `tic` without COUNT, COUNT 0, a name of more than
31 characters or with a character outside 32 to 126, a script with no tic, more than 1048576
tics. `board` (a user map), `players` above 1 and a second player are not fields.

**Exit status.** `tools/trace/mkdemo.py SCRIPT OUT`: 0 and the line `OUT: N tics, B bytes` on
standard output when `OUT` is written. 2, one line `mkdemo.py: usage: mkdemo.py SCRIPT OUT` or
`mkdemo.py: SCRIPT:LINE: REASON` (`SCRIPT:end: no tic line`, or `SCRIPT: ` and the system's text
when it cannot be read or holds a byte above 127) on standard error, and `OUT` not touched: a
usage error, a script that cannot be read, a script that is refused. 1, one line, when `OUT`
cannot be written. Nothing is written to `OUT` before the whole script is parsed.

**The change**, file by file:

- `tools/trace/mkdemo.py` (new): the above. Functions `parse_script`, `make_demo`, `compress`,
  `dfwrite`, `demo_from_script(PATH)` (the bytes, or `Refused`, `OSError`, `UnicodeError`),
  `script_path(ROOT, NAME)` (`ROOT/tests/demos/X.txt` for `own/X`) and `main`. Its docstring may
  say what the script is, the exit statuses, and that the three shipped 1.5 demos are made again
  byte for byte from their fields (measured above); it may not say that the output equals the
  original's for a stored block or for a number of inputs that is a multiple of 2520. SPDX
  `GPL-2.0-or-later`.
- `tests/demos/walk.txt` (new, no SPDX line: it is data): the script below.
- `tests/corpus.txt`: the line `own/walk 1.5 WALK.DMO E1L1 600`, last. For a name that starts
  with `own/` the DEMO column is the name of the file the EXE and the port are given (`/dwalk.dmo`
  for the port, as for the others); the script is `tests/demos/` and the rest of the name with
  `.txt` added; the demo is made from it each time and exists in no repository.
- `tests/traces/own/walk.trace`: made by `sh tools/oracle/regen.sh --only own/walk`, the full
  form of the 11 shipped lines (600 lines, 74344 bytes), sha256 as above.
- `tests/corpus-status.txt`: the line `own/walk equal`, last.
- `tools/oracle/dostrace.py`: the option `--demo-file FILE`, which copies FILE into the install's
  copy as the file `--demo` names; with `--replay` a usage error. The docstring says so.
- `tools/oracle/regen.py`: for a name that starts with `own/` it makes the demo into the script's
  temporary directory with `mkdemo.demo_from_script` and passes `--demo-file`; a script that is
  refused or cannot be read is exit 2 and one line `regen.sh: SCRIPT:LINE: REASON`. The trace is
  written in full form. The docstring says so.
- `tools/trace/port.py`: the demo of an `own/` line is made in the play's temporary directory,
  not linked; a script that is refused or cannot be read is a usage error, exit 2 and one line.
  `status.py`: its list of replays also holds the 1.5 lines whose name starts with `own/`, and
  its docstring says so. `covered.py` is not changed: it reads the lines of the status file that
  say `equal`.
- `CMakeLists.txt`: the `retail` and `selfframes` loop skips a name that starts with `own/`;
  a new loop makes, for each 1.5 line whose name starts with `own/`, the test `trace_NAME` with
  label `own` that runs `status.py NAME --exe $<TARGET_FILE:duke3d>`.
- Tests, standard library only: `tools/trace/test_mkdemo.py` (new, the cases below),
  `tools/trace/test_port.py` (`test_own`, `test_own_refused`), `tools/trace/test_status.py`
  (`test_own`), `tools/oracle/regen_test.sh` (the case `own`).
- No other file. `retail.yml` is not changed.

The script `tests/demos/walk.txt` has these lines, in this order, and may have comments and blank
lines between them: `volume 0`, `level 0`, `skill 2`, `name DUKE`, `tic 60`,
`tic 100 fvel=350 svel=1230`, `tic 30 fvel=350 svel=1230 bits=4`, `tic 40 bits=4`,
`tic 60 fvel=350 svel=1230 avel=8`, `tic 100 fvel=-1160 svel=-2280 bits=32`,
`tic 30 fvel=-1160 svel=-2280 bits=36`, `tic 80 fvel=-1140 svel=580`, `tic 100`: 600 tics. The
demo made from it has 845 bytes and the sha256
`a5184ebdfdeb639a6914373ae4547e7c8435197b6e87a01dd0d59ab1d2866ca2`; its trace has the sha256
`da560578fac214afa4dba059fe9b33924a1cdc769c64e5a5be1c909d198a12b2`. The start angle of E1L1 is
422 in the trace; walking is `vel` 40, which gives 350 and 1230 there, running `vel` 80 with bit 5;
the run and the step to the left come after a turn to the angle 1382. A throwaway demo of the same
lines with the last `tic 100` replaced by `tic 2021` (2521 tics: calls of 2520 and 1, three blocks,
the last stored) was played once by the DOS EXE (115 seconds) and by the port, outside the
corpus: 2521 lines each, `identical: 2521 tics`.

**The cases** of `tools/trace/test_mkdemo.py`, values in decimal. `FULL` is the script
`volume 2`, `level 10`, `skill 3`, `coop 1`, `ffire 2`, `players 1`, `monsters_off 513`,
`respawn_monsters 7`, `respawn_items 0x09`, `respawn_inventory 11`, `playerai 13`,
`name Duke Nukem`, `auto_run 1`, `aim_mode 2`, `tic 1 bits=0x80000004 fvel=-2 svel=300 avel=-5
horz=7`. The decoder of the test is its own port of `uncompress` (`KEN: CACHE1D.C:610-647`).

- `test_header`: the first 675 bytes of `FULL` are, at 0 the count 1, at 4 the byte 117, at 5 to 9
  the bytes 2, 10, 3, 1, 2, at 10 and 12 the words 1 and 513, at 14 to 29 the words 7, 9, 11, 13,
  at 30 `Duke Nukem` and a zero, at 542 the word 1, at 674 the byte 2, all else zero.
- `test_defaults`: `tic 1` alone gives the same bytes with only the count, 117 and `players` 1.
- `test_record`: the one record of `FULL` is `fb 07 fe ff 2c 01 04 00 00 80`.
- `test_stored_block`: that record's block has the length word 14, then 10, 0 and the 10 bytes;
  the file is 691 bytes.
- `test_difference`: `tic 1 avel=1 fvel=1000 bits=5` then `tic 1 avel=-1 fvel=3 bits=4`: the
  first record, then the 10 differences.
- `test_compressed_block`: `tic 600 fvel=40 bits=36`: one block of 133 bytes, 370 entries, 6000
  bytes held; the 600 records come back.
- `test_blocks_of_a_call`: 2521 tics with varying inputs: count 2521; blocks holding 16380, 8820 and
  10 bytes, the first two compressed and the last stored; the record 2520 is `00 00 80 02 00 00 13
  00 00 00`.
- `test_roundtrip`: 1000 lines of `tic` with COUNT 1 to 3 and varied inputs over the full ranges
  (2000 tics): each input comes back from the file.
- `test_pinned`: `FULL` and `tic 700 fvel=3 svel=-9 avel=1`: 834 bytes, sha256
  `4b594ff542bfba263fcf3a11542f23f2a277fedfe4f805abbb0f97c74754c428`. This is the tool's own
  output and guards against a change; the evidence that its bytes are the EXE's is `Shipped`.
- `Shipped.test_remake`: with `DN3D_GAMEFILES` set, the three demos of
  `$DN3D_GAMEFILES/1.5/c-drive/DUKE3D` are decoded and made again, and each made again equals the
  shipped bytes. Without it the case is skipped and says so.
- `test_range`, a script that is refused for each of: `volume 256`, `volume -1`,
  `monsters_off 65536`, `playerai 2147483648`, `players 2`, `players 0`, `avel=128`,
  `avel=-129`, `horz=128`, `fvel=32768`, `svel=-32769`, `bits=4294967296`, `bits=-1`; and
  `test_edges_accepted`: `volume 255`, `monsters_off 65535`, `playerai 2147483647`, a name of 31
  characters, `avel=-128`, `horz=127`, `fvel=-32768`, `svel=32767`, `bits=0xffffffff`.
- `test_tics`: refused: no tic line, an empty script, `tic 0`, `tic -1`, `tic`, `tic 1048577`,
  and `tic 1048576` then `tic 1` (reason `2: more than 1048576 tics`); accepted: `tic 1048576`.
- `test_words`: refused: a field twice (`2: twice: volume`), `bogus 1`, `board X`, `volume` alone,
  `volume 1 2`, `volume 01`, `volume 0b1`, `volume 1_0`, `tic 1 fvel=1 fvel=2`, `tic 1 foo=1`,
  `tic 1 fvel`, `tic 1 fvel=`, `tic 1.5`, `name` alone, a name of 32 characters, a name with
  the character 1.
- `test_text`: `name Duke # nick` has the name `Duke`; a script with CRLF line ends, a leading
  comment and a header after the tics is the same demo as its plain form; the error of a script
  whose third line is bad names line 3.
- `Command`: written (stdout `OUT: 3 tics, B bytes`, exit 0, the bytes of `make`); refused
  (`tic 0`: exit 2, stderr one line `mkdemo.py: SCRIPT:1: 0 is not in 1 to 1048576`, a
  pre-existing `OUT` of 6 bytes unchanged); usage with 0, 1 and 3 arguments (exit 2, one line);
  a script that does not exist, and one with the byte 233 (exit 2, one line, no `OUT`); an `OUT`
  in a directory that does not exist (exit 1, one line).
- `tools/trace/test_port.py`, `test_own`: a tree whose `tests/demos/t.txt` is `volume 0` and
  `tic 5 fvel=3`, a line `own/t 1.5 T.DMO E1L1 N`, an install with no `T.DMO`; the stand-in exits
  at once unless `t.dmo` of its directory is a regular file, no link, whose bytes are those of
  `demo_from_script`; the result is `identical: N tics`, exit 0. `test_own_refused`: the script
  `tic 0` gives exit 2, one line that holds `t.txt:1: 0 is not in 1 to 1048576`, no stand-in
  started, nothing left in the temporary directory.
- `tools/trace/test_status.py`, `test_own`: `--check` exits 1 naming `own/t` while the file has
  no line for it, 0 with `own/t equal`; `status.py own/t` prints `own/t equal` and exits 0.
- `tools/oracle/regen_test.sh`, case `own`: the run of `own/t` gets `--demo-file`, no
  `--replay`, and the file holds what `mkdemo.py` makes of `tests/demos/t.txt`; the run of the
  other line gets neither; `tests/traces/own/t.trace` is what the stand-in wrote; the script `tic 0`
  gives exit 2 and one line that holds `tests/demos/t.txt:1: `.

**Measured** on 2026-12-13, GCC 16.2.1, Python 3.14.10, with the change in a scratch tree on
`9917f72`:

- The acceptance command before the change exits 5 at its third part, one second after a build
  that had nothing to do: `python3 -m unittest discover` prints `Ran 0 tests` and `NO TESTS RAN`.
- With it, on a built tree, twice: exit 0 in 151 and 147 seconds. 24 of 24 tests of `unit|retail`
  (21 and 3), 1 of 1 of `own`, then `own/walk: identical: 600 tics` from the DOS EXE, then
  `status.py --check` exit 0. `ctest -L replay -j8`: 120 of 120, 200 seconds. The 120 replay
  lines of the status file and the three shipped traces are unchanged.
- `sh tools/oracle/regen.sh --only own/walk`: 54 seconds, one emulator, the trace of 600 lines.
  `python3 tools/trace/port.py own/walk` prints `identical: 600 tics`, exit 0, 2 seconds.
  The port equals the EXE on all 600 tics: the line of `corpus-status.txt` is `own/walk equal`.
- That the player moved and fired in the EXE's run, from the committed trace: `pos` x and y
  differ from tic 0 first at tic 61, 388 distinct positions, 387 tics where it changes, `ang` 61
  values from 422 to 1382; `nspr` is 591 on each tic from 50 to 159 and 594 at tic 162, two
  tics after the first `bits=4` at tic 160, 650 at its largest from 160 to 259; it changes again
  at the second burst, tics 390 to 419 (591 at tic 390, 604 at tic 419, 606 at its highest).
  The `ps` and `seed` columns change on each
  of the 599 steps.
- `licences.py`, `style.py --check 9917f72` and `baseline.py --check 9917f72` exit 0;
  `python3 tools/backlog/check.py` exits 0 with this text in place of the old one.
- `python3 tools/check/covered.py 9917f72 HEAD` exits 0 in 184 seconds: 52 plays `identical`,
  `own/walk` among them (51 on `9917f72`). Its table is the one of `9917f72` line for line
  (`actors.c` 2405 of 3904, `engine.c` 4100 of 5500, `game.c` 2181 of 5665, and the rest): the 600
  tics of `walk` run no line that the 48 replays and the shipped demos do not.

Known before it starts: M2-18 has landed since (`fc3ca91`). The label `unit` has one test
more there, 22, so the labels `unit|retail` hold 25 where this text says 24. `git diff 9917f72
fc3ca91` over `tools/trace`, `tools/oracle`, `tests/corpus.txt`, `tests/corpus-status.txt`,
`tests/traces`, `tools/check/covered.py` and `CMakeLists.txt` shows the files of the library
`plat` and the test `plat_path` in `CMakeLists.txt` and nothing else: the loops over the corpus
are as they were. The author gives the counts of its own base.

Decided by the coordinator, from what the draft of this text raised:

- The corpus keeps five columns. For an own line DEMO is the name of the made file, and the
  script is found from the name, as above.
- The trace of an own line is committed in full form, as the 11 shipped lines are: the column
  that differs is then readable. `walk` is 74344 bytes.
- The tools of M1 that the list of changes names are this issue's to change, each with its
  case; no other.
- The sha256 values of this text are checksums, which AGENTS.md section 2 does not count as
  game data. The test does not hold them: it compares the made bytes with the file it read.
- Seen by the coordinator on the scratch change (`0de4247`), on 2026-12-13: `python3 -m
  unittest discover -s tools/trace -p "test_mkdemo.py"` with `DN3D_GAMEFILES` set runs 20
  tests, `OK`; `python3 tools/trace/port.py own/walk` prints `identical: 600 tics`; `sh
  tools/oracle/regen.sh --check --only own/walk` exits 0 in 53 seconds with `own/walk:
  identical: 600 tics`; the demo made from `walk.txt` and the committed trace have the two
  sha256 values given above.

**Tested by the acceptance command:**

- The 675 bytes of the header field by field, the record field by field, the differences, the
  split into calls and blocks, the stored and the compressed block and the compression of the
  three shipped demos made again (`test_mkdemo.py`); each refusal and each end of a range of the
  cases above; the exit statuses and the lines of the tool.
- The corpus line, its demo, its script and its trace: the DOS EXE plays the demo made from
  `walk.txt` and gives the committed trace; the port gives it too; the status file says so.
- The label `own` (the separate `ctest -L own` exits 8 when no test has it), and that the status
  file has the line of `own/walk` (`status.py --check`).
- Breaks, each stopped by the first part named. The corpus line:
  removed (`ctest -L own`, exit 8), `TICS` 599 (`regen.sh --check`: `equal for 599 tics, then
  lengths differ: 600 vs 599`), `MAP` `E1L2` (`first divergence at tic 0: sec,wal differ`). The
  script: `fvel=351` in one line, `skill 3` (`ctest -L own`). The status file `own/walk 5`, the
  trace file with its first line changed (`ctest -L own`), `status.py` without the `own/` rule
  (`status.py --check`). The label `replay` in place of `own` (`ctest -L own`).

**Not tested by it:**

- That the block of a stored `compress` result, and a call of exactly 2520 records, are what the
  EXE writes: no shipped demo has them, and the EXE's reader accepted a stored block in the
  throwaway demo above, which tests the reader only. The equal cases of `compress`: a block whose
  code stream is exactly as long as its input (the break `<=` for `<` survives), and the bit
  limit of its loop, which changes no output.
- That `own/walk` is no `retail` or `selfframes` test: without the `continue()` of the first loop
  of `CMakeLists.txt`, `cmake` stops at its configure step, only because the second loop makes the
  test `trace_own/walk` too. Named differently, the two would both run.
- The name of the file in the DEMO column of an own line: it is the name given to the EXE and to
  the port, and any 8.3 name that the corpus has once works.
- That `Shipped.test_remake` ran: without `DN3D_GAMEFILES` the case is skipped. The command's own
  `regen.sh` step exits 2 without it.
- A player count above 1, a user map, `BYTEVERSION` other than 117, demos of 1.3D and 1.4.
- That the 1.4 and 1.3D tools take the new `--demo-file`: it is read by no line of theirs.
- A workflow: none runs the label `own` or `replay`; `oracle.yml` plays `own/walk` by the whole
  of `regen.sh --check`.
- The line number of nine refusals, each of which a case asserts as refused: `not a field`,
  `needs one value`, `not a key`, `twice:` of a key, `has no =`, `tic needs a COUNT`, `name
  needs a value`, `name of N characters`, `name holds the character`. With that number one too
  high in one of them the command exits 0 (the first review, on `2b0b433`). The cases assert
  the line of five refusals: `1: 0 is not in 1 to 1048576`, `2: more than 1048576 tics`, `2:
  twice: volume`, `end: no tic line`, `3: not a number: 'x'`.
- The rule of the minus sign, which `-0` alone reaches and no case has; the character 127 in
  a name (the cases have the character 1); the check `has no =` (without it `tic 1 fvel` is
  refused as no number); that `regen.py` makes the demos before `mkboot.sh` runs.
- `dfwrite` of an item above `LZWSIZE` bytes (`KEN: CACHE1D.C:517`): the tool has no such
  statement and gives it records of 10 bytes.

**Not here:** the demos M3-03, M3-06 and M3-07 need; recording a demo from the port or reading a
script from the port (M3-11); two or more players (M10); the user maps `boardfilename` names;
`--reached` of `covered.py` (M3-03). A workflow step for `own` or `replay`: no issue has it.
The session's permission system refused an author's edit of a workflow under M2-05, so the
step is the owner's to add or to allow (`docs/backlog/README.md`, "What only the owner
does"). A divergence between the port and the EXE on an own line is not fixed here: `walk`
shows none.

Settled from what its author raised (pull request 195):

- The functions the list of changes names are those other tools and the tests call. The
  helpers under them are the author's: `number`, `name_value`, `tic_line`, `put_code`,
  `longest` and `script_error` in `mkdemo.py`, `own_demo` and the argument `made` of `run_port`
  in `port.py`, `own_demos` in `regen.py`. They are no departure.
- The cases spell four reasons word for word (`0 is not in 1 to 1048576`, `more than 1048576
  tics`, `twice: volume`, `no tic line`). The text of each other refusal is the tool's own;
  its case asserts the refusal, and for `3: not a number: 'x'` alone the reason with its
  line. A minus sign before a number whose range has none, `-0` included, is refused as out
  of its range.
- `test_tics` accepts `tic 1048576` through `parse_script` and does not make the demo of 10 MB.
- The stand-in of `tools/oracle/regen_test.sh` copies the file `--demo-file` names beside its
  output, so that the case `own` can compare it: a part of the test.
- `compress` sets `lzwbuf3[i]` to `(i+1)&255` for the first 256 entries, as `KEN: CACHE1D.C`
  does. The loop reaches an entry of `lzwbuf3` only from a child of `lzwbuf2`, which is 256 or
  above, so those 256 values are never read: a break of them changes no output and is no
  survivor of a tested thing.
- The header comment of `tools/oracle/regen.sh` gives exit 2 "on a usage or corpus error or a
  failed run". A script of an own line that is refused is an error of the corpus: the comment
  stands and the file does not change.
- The author's numbers, to be compared with the review's, on `2b0b433` (the change is
  `79c8bc6` and `58ce484`, then the merge of `a94f52a`, which moved in `docs/` alone). Before
  the change, on `cbe33fb` with no `build/`: exit 5 after 29 seconds, `Ran 0 tests`. With it:
  exit 0 in 175 seconds from a tree with no `build/` and in 147 on what that left (both on
  `58ce484`), and in 137 on `2b0b433`; 25 of 25 tests of `unit|retail`, 1 of 1 of `own`,
  `own/walk: identical: 600 tics`. 120 of 120 replays in 154 seconds; `covered.py cbe33fb
  HEAD` exits 0 with 52 plays. The demo and the trace have the two sha256 values above. From
  the trace: `pos` x and y first change at tic 61; `ang` first changes at tic 231; `nspr` is
  632 at tic 0 and 581 at tic 1. 23 single changes of `mkdemo.py`, each failing
  `test_mkdemo.py`, and two that pass it: `<=` for `<` in the stored test (see "Not tested by
  it") and the first 256 entries of `lzwbuf3` (above). `licences.py` counts 333 files.

Settled after its first review (pull request 195, rejected on rows 10 and 21, one fact):

- The cause is this text. The paragraph above said of each other refusal that "its case
  asserts the refusal and the line number". The coordinator wrote that after the author's
  text, without reading the cases; the author never claimed it. `assert_refused` called
  without a reason asserts the refusal alone. The sentence is corrected, and the nine line
  numbers stand under "Not tested by it" with the break that showed them. The change is as
  the issue is now: no commit is asked for.
- Row 19 in its letter: `tools/oracle/selftest.sh` tests `dostrace.py`, which the diff
  touches, and starts two emulators at once; the review's brief allowed one. The resumed
  review runs it.
- Two sentences of the author's text are to be corrected. The comment above the stand-in of
  `regen_test.sh` says that it copies the file of `--demo-file`; the header comment says only
  that the demo is passed. `status.py` without the `own/` rule is stopped by `status.py
  --check` (`one line too many: own/walk equal`); `ctest -L own` passes with that break.
- Seen by that review, on `2b0b433`: 132 breaks of listed things killed, among them each of
  the 13 refused values and the 9 accepted edges; the 123 traces of the port the same bytes
  on base and head, and the trace of `own/walk` the committed one; the acceptance command
  exit 0 on head twice (163 and 135 seconds) and in the merged tree of `5e2ec7e` (183
  seconds); `regen.sh --check --only '1.4/demo3+'` identical through the changed tools.

Seen by its review, left as it is (pull request 195, accepted in its second round, merged as
`6e294ab`):

- No row. 137 single changes of listed things, each killed; the five reasons a case spells,
  each broken in its text and killed. `sh tools/oracle/selftest.sh` exits 0 in 46 seconds
  through the changed `dostrace.py`, and one shipped line, `1.4/demo3+grpcon`, is identical
  through `regen.sh --check`. The other 131 lines of the corpus were not made again through
  the changed `regen.py` and `dostrace.py`: read in the diff, no statement of either changes
  without `own/` and without `--demo-file`.
- "Each stopped by the first part named" does not hold for `status.py` without the `own/`
  rule: in the chain `ctest -L "unit|retail"` stops it first (`trace_tools`, `test_own` of
  `test_status.py`); `status.py --check` run alone exits 1 with `one line too many`.
- The docstring of `longest` cites `KEN: CACHE1D.C:562-577` as the inner loop of `compress`;
  the loop is lines 563 to 577, and line 562 is the statement before it, which the function
  has too.
- The author's text says of the first 256 entries of `lzwbuf3` that the issue does not name
  them; the paragraph "Settled from what its author raised" names them.
- A corpus name that starts with `own/` and holds an `@` would get two tests of one name and
  `--demo-file` with `--replay`: no line is such. `compress` of no byte raises
  `UnboundLocalError`; `dfwrite` does not call it so.
- By the coordinator on `6e294ab`, with the game files: the command exits 0 in 149 seconds,
  `Ran 20 tests`, `OK`, `100% tests passed out of 25`, `100% tests passed out of 1`,
  `own/walk: identical: 600 tics`.

## M3-03 Demos that reach the altered lines of actors.c

- Kind: non-simulation
- Depends: M1-13, M3-02
- Traces: unchanged: no trace and no status line that exists changes; two of each are added
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && python3 tools/check/covered.py --self-test && ctest --test-dir build -L own --no-tests=error --output-on-failure && sh tools/oracle/regen.sh --check --only own/ && python3 tools/trace/status.py --check && python3 tools/check/covered.py --reached "Game/src/actors.c:1337=s->extra++;" "Game/src/actors.c:1614=if( s->xvel < 184 )"'`
- Runs on: data

Goal: the corpus gets demos that bring the port to the places where the tree departs from the
1.5 source in `actors.c`, so that M3-04 can show a corpus line that leaves the DOS EXE before its
change and follows it after, and so that `covered.py` can say whether a line is run. The tree
deleted three `IFMOVING;` statements and changed the precedence of one expression. This issue
brings `covered.py --reached` and two corpus lines with their DOS traces. No demo is made for
the fourth place (`movefallers`): see "Not here". It fixes none of the four.

**The four places**, at `bd95553` (the tree) against the sources. `IFMOVING` is
`#define IFMOVING if(ssp(i,CLIPMASK0))` (`RECON: DUKE3D.H:244`, `2003: DUKE3D.H:219`), so
`IFMOVING;` is `if(ssp(i,CLIPMASK0));`: the empty statement after the `if` does nothing, and the
call is made for its effect, `movesprite()` with the sprite's `xvel` along its `ang` and `zvel`
(`RECON: ACTORS.C:736-748`, the same in the tree). The tree has a line with white space only in
place of each statement. A line of white space is no code and gcov does not count it: the
table gives the executable line before each deleted statement, which runs in the tics in
which the statement would, and that is the line this issue's command names.

| # | Function | Tree line at `bd95553`, text | `RECON:` line, text | `2003:` line | Original does | Tree does |
|---|---|---|---|---|---|---|
| 1 | `moveplayers` | 1338, white space; 1337 is `s->extra++;` | `ACTORS.C:1326`, `IFMOVING;` after `s->extra++;` | `ACTORS.C:1277` | moves the holoduke decoy by `xvel` 128 along `ang` on each of its first 8 tics | the decoy does not move |
| 2 | `movestandables` | 1619, white space; 1614 is `if( s->xvel < 184 )` | `ACTORS.C:1623`, `IFMOVING;` after the block `if( s->xvel < 184 ){...}` | `ACTORS.C:1553` | crane state 1: moves the crane toward the player's sector, then `if(sect == t[1]) t[0]++` | the crane never moves, so it stays in state 1 |
| 3 | `movestandables` | 1714, white space; 1713 is `s->ang = getangle(msx[t[4]]-s->x,msy[t[4]]-s->y);` | `ACTORS.C:1718`, `IFMOVING;` after that line | `ACTORS.C:1648` | crane state 6: moves the crane home | the crane does not move in state 6 |
| 4 | `movefallers` | 1516, `s->xvel = (32+(TRAND&63));` | `ACTORS.C:1525`, `s->xvel = (32+TRAND&63);` | `ACTORS.C:1455` | `(32+TRAND&63)` is `(32+krand())&63`, for `krand()` the 16 bits of `KEN: ENGINE.C:6194-6198`: 0 to 63 | `32+(krand()&63)`: 32 to 95 |

The number 4 as values: for `krand()&63` of 0, 31, 32 and 63 the original gives 32, 63, 0 and 31
and the tree 32, 63, 64 and 95. The two agree on one half of the 64 residues.

Which sprites bring the game to each place (the states are read in `RECON:`; the conditions of
the first two are those a demo needs):

- 1: a sprite of statnum 10 with `owner` -1, `picnum` `APLAYER`: the decoy the player makes with
  the key Holo_Duke, bit 24 of the input (`RECON: SECTOR.C:2863`, `PLAYER.C:2598`) when
  `holoduke_amount` is above 0 and `holoduke_on` is -1: `EGS(...,APLAYER,...,-1,10)` with
  `sprite[i].extra = 0` (`SECTOR.C:2879-2886`). `moveplayers` takes the `else` branch of
  `if(s->owner >= 0)` (`ACTORS.C:1219`), `s->extra < 8` (`ACTORS.C:1321`) holds for the first
  8 tics. `holoduke_amount` is 2400 after the pickup `HOLODUKE` (read by the drafting agent
  with a debugger in the play of `own/holo`).
- 2 and 3: a sprite of `CRANE`, `CRANE+1`, `CRANE+2` or `CRANE+3` in statnum 6 (`ACTORS.C:1588`).
  `t[0]` is its state, `t[1]` the sector of its pole, where a sprite of statnum 1, 2, 6 or 10
  starts it (`ACTORS.C:1595-1613`, `GAME.C:4121-4157`: `T2 = sprite[s].sectnum` of the pole
  before the pole is moved). State 1 runs until the crane is in sector `t[1]`; states 2 to 5
  take it down and up; state 6 (`ACTORS.C:1713`) moves it back to its start. So place 3 can
  only run after place 2 has been restored: without the statement of 2 the crane never
  leaves state 1.
- 4: a sprite of statnum 12 (`GAME.C:3399-3401`: `if( SHT ) changespritestat(i,12)`) whose
  `T1` is 1 and whose `lotag` is above 0 (`ACTORS.C:1518-1525`). `T1` becomes 1 when a weapon
  hit names `FIREEXT`, `RPG`, `RADIUSEXPLOSION`, `SEENINE` or `OOZFILTER` (`ACTORS.C:1490`);
  `lotag` falls by 3 in each tic, and the line runs in the tic in which it reaches 0 or less.

**What reached them before this issue**, measured by the drafting agent on 2026-12-13 at
`f1be3ab`, the tree before M3-01, where each line of the table above stood 42 lines higher
(1295, 1572, 1671, 1474), with the coverage build (`-DDN3D_COVERAGE=ON`, `-O0`), each of the
124 plays alone (the three shipped demos, the 120 replays and `own/walk`) by a throwaway
script, not kept: `port.py NAME --exe build-cov/duke3d` with `GCOV_PREFIX` set to a directory
of its own, then gcov's JSON of that directory. All 124 ran.

| Line (text) | Plays that execute it |
|---|---|
| `s->extra++;` | none (0 of 124) |
| `if( s->xvel < 184 )` | 3: `1.5/demo1@E4L9` (2195 times), `demo2@E4L9` (2500), `demo3@E4L9` (2796); none of them says `equal` in `tests/corpus-status.txt`, and `covered.py` plays only the lines that do |
| `s->ang = getangle(...)` | none |
| `s->xvel = (32+(TRAND&63));` | none; `else if(T1 == 1)`, seven lines above it, runs in 5 plays (`1.5/demo3`, `demo1@E3L5`, `demo2@E3L5`, `demo3@E3L5`, `demo2@E4L6`) and `if(s->lotag <= 0)`, two lines above it, in none: those sprites have `lotag` 0 |

**The corpus lines this issue adds**; each is one player on a map of the 1.5 GRP, made by
`tools/trace/mkdemo.py` from a script of this issue. The coordinates are those of the `pos`
column of the trace; `fvel` and `svel` are the velocity on the map's x and
y axes (M3-02), 1280 as a length for walking.

| Line | Map, skill | Script | Tics | What the demo does |
|---|---|---|---|---|
| `own/holo` | E1L8 (volume 0, level 7), 2 | `tests/demos/holo.txt` | 171 | walks 135 tics along the line from the start (29683, 33796) to the holoduke (40704, 36736), both in sector 0; `holoduke_amount` is 2400 from about tic 145 (read with a debugger, not in the trace); tic 150 presses bit 24; the decoy lives 21 more tics; `s->extra++` runs 8 times |
| `own/crane` | E4L9 (volume 3, level 8), 2 | `tests/demos/crane.txt` | 572 | 35 tics of fall from z -179200 into the water, 10 of jump (bit 0: back on the surface), 5 of stand, 122 of walk from (7537, -2701) toward (9472, 7424), then 400 of stand; the player is in sector 232, the pole's sector of crane 726, from tic 172 |

Their status in `tests/corpus-status.txt` and their DOS traces, `sh tools/oracle/regen.sh --only
own/holo` (40 seconds, the boot floppy included) and `--only own/crane` (52 seconds), one
emulator each, the files of `tests/traces/own/`: `own/holo 151`, `own/crane 173`.

- `own/crane`, tic 173, column `spr`: at tic 172 the entry of `domovethings()` shows `t[0]` 1
  (read with a debugger); the EXE moves the crane in that tic, the tree does not. The line of
  place 2 is the cause: M3-04 moves it to `equal`.
- `own/holo`, tic 151, columns `spr,hit`: tic 150 presses the key and makes the decoy, which
  `moveplayers` moves in the same tic in the EXE and not in the tree. M3-04 clears `spr`; `hit`
  stays, and the line stays at 151: see "Not here".

**The change**, file by file:

- `tools/check/covered.py`: `--reached FILE:LINE[=TEXT]...`. FILE is one of
  `tools/check/simfiles.txt`, LINE a decimal number from 1 with no leading zero. With `=TEXT`, the
  line of the work tree, white space at both ends left out, must be TEXT, else exit 2 and
  `covered.py: FILE:LINE holds 'X', not 'Y'`: a file that another change moved is an error and not
  another line that runs. Builds `build-cov` as `BASE HEAD` does and plays what it plays and, in
  addition, each line of `tests/corpus-status.txt` whose name starts with `own/`, whatever it
  says; a play of an own line need not be `identical`, any other must be, else exit 2. Prints one
  line for each argument in the order given: `FILE:LINE: N` for N above 0, the sum of the counts
  of gcov over the plays, or `FILE:LINE: not executed`. Exit 0 when each ran, 1 when one did not
  (the other lines are printed), 2 with one line on stderr for: an argument that is not
  `FILE:LINE[=TEXT]` of that form or whose FILE is outside `simfiles.txt`; a text that is not
  the line's; `DN3D_GAMEFILES` unset or empty; a build that fails; a play that must be identical
  and is not; a line gcov does not call executable (`FILE:LINE is no code (gcov does not call it
  executable)`); a file without coverage data. A call without arguments after `--reached` is a
  usage error. The docstring says so and, that a count above 0 of an own play before a fix is no
  proof of the fix. `--self-test` gets the cases below. No `git` is run by `--reached`.
- `tests/demos/holo.txt` and `tests/demos/crane.txt`: the scripts (no SPDX line: data), in
  the form of `tests/demos/walk.txt`, each with a head comment that says what the demo does.
  The statements of each are those of "The two scripts" below, in that order: the tics and
  the counts of this text follow from them.
- `tests/corpus.txt`: `own/holo 1.5 HOLO.DMO E1L8 171` and `own/crane 1.5 CRANE.DMO E4L9 572`,
  after `own/walk`.
- `tests/traces/own/holo.trace` (171 lines, 20581 bytes) and `crane.trace` (572 lines):
  `sh tools/oracle/regen.sh --only own/holo`, `--only own/crane`.
- `tests/corpus-status.txt`: `own/holo 151` and `own/crane 173`, after `own/walk equal`.
- No other file. `CMakeLists.txt` makes the two `own` tests from the corpus lines.

**The two scripts**, each statement on a line of its own, after `name DUKE`:

| Script | `volume`, `level`, `skill` | Statements |
|---|---|---|
| `holo.txt` | 0, 7, 2 | `tic 5`; `tic 135 fvel=1236 svel=329`; `tic 10`; `tic 1 bits=0x1000000`; `tic 20` |
| `crane.txt` | 3, 8, 2 | `tic 35`; `tic 10 bits=1`; `tic 5`; `tic 122 fvel=240 svel=1257`; `tic 400` |

**The cases of `--self-test`** (canned gcov data, the data of the existing self-test, no build, no
game file): `Game/src/game.c` 10 ran 5 times and 11 did not, 12 is no code, the header line 3
ran twice in one object and 0 times in another. `reached`: lines 10 and 11 give `...:10: 5`,
`...:11: not executed` and status 1; the header line gives `...: 2` and 0; line 12 is exit 2.
`parse_reached` refuses `Game/src/game.c`, `:0`, `:01`, `:-1`, `:1x` and `Game/src/x.c:1`, and
reads `Game/src/game.c:2=a:b = 2;` as line 2 with the text `a:b = 2;`. `check_text` takes
white space at both ends of the line and of the text away, refuses a different text and a line
past the end of the file.

**Measured by the drafting agent**, on 2026-12-13, GCC 16.2.1, Python 3.14, on its change
committed on `f1be3ab` (never pushed), with the line numbers of that tree, other agents
running on the machine:

- The command with those line numbers: exit 0 in 593 seconds and in 690 on what that left.
  Its last two lines were `Game/src/actors.c:1295: 8` and `Game/src/actors.c:1572: 399`: the
  first line run by `own/holo`, 8 times (`s->extra < 8`), the second by `own/crane`, in each of
  the 572 less 173 tics from the one in which the crane starts.
- With the lines of places 3 and 4 named too, `covered.py --reached` with four arguments
  exits 1 in 359 seconds and says `not executed` for both.
- `python3 tools/trace/port.py own/holo` prints `first divergence at tic 151: spr,hit differ` and
  `own/crane` `first divergence at tic 173: spr differ`, exit 1: those are the lines of the
  status file.

**Tested by the acceptance command**, each broken once by the drafting agent and seen to fail it:

- The scripts: in `holo.txt` `tic 135` to `tic 134`; in `crane.txt` `fvel=240` to `241`, and
  `level 8` to `level 7`. Each fails `ctest -L own` (exit 8).
- The status file: `own/holo 151` to `152`, and `own/crane 173` to `equal`. Each fails
  `ctest -L own`.
- The traces: one digit of line 1 of `holo.trace`: fails `ctest -L own`.
- The corpus lines: for `own/holo` the tics 171 to 170, and the map E1L8 to E1L7. Each fails
  `regen.sh --check --only own/` (exit 1).
- `covered.py`, each failing `--self-test`: `c > 0` to `c >= 0`; status 0 where a line did not
  run; the check of the text left out; an argument with a leading zero taken; the test for a
  line that is no code left out.
- That `--reached` plays the `own/` lines: left out, it prints `not executed` for both lines
  and exits 1. That it lets them diverge: asked to be `identical`, it exits 2 and names
  `own/crane` and `own/holo`.

**Not tested by it:** the two counts the last part prints: 8 and 399 are held against no
expected value, and the part passes with any count above 0. The order of the lines in
`tests/corpus.txt`. The messages of `covered.py` beyond those the cases of `--self-test`
name. What `--reached` does with a file of `simfiles.txt` other than `actors.c`. The two new
tests in `build-clang`: the command builds `build` alone, and the coordinator did not run
them under Clang on this change; the review does (SKEPTIC.md step 4).

**Not here:** the fix of the four places (M3-04, M3-05). The `hit` column of `own/holo`
(M3-07). A demo for place 4: the drafting agent looked through the maps of 1.5 for sprites of
statnum 12 with `lotag` above 0 and found them on E2L6 (sprites 323, 325, 328 and 475), on
E4L2 (782) and on E4L3 (510); the first need a climb of 20480 units, the second a path of
about 47000 units and a chain of explosions, the third a door. None was tried. M11-05 has
the demo; M3-05 rests on the sources.

**Decided by the coordinator:**

- The command names each line with its text (`FILE:LINE=TEXT`): another change that moves
  `actors.c` makes the command exit 2, and the author then takes the numbers again and says
  so. No other pull request that is open on 2026-12-13 changes that file.
- `--reached` plays the lines whose name starts with `own/` whatever their status: a demo
  made to show a divergence is not `equal` before its fix. `covered.py BASE HEAD` keeps
  playing the `equal` lines alone.
- Place 4 gets no demo here. Its fix, M3-05, is proved by the source lines (AGENTS.md section
  5, a fix no demo reaches).

**By the coordinator**, 2026-12-13, GCC 16.2.1, `nice -n 19`, with the game files, other agents
running:

- On `bd95553` the command exits 2 in 54 seconds, at its last part: `covered.py: usage:
  covered.py BASE HEAD | --self-test`. The parts before it pass there, `ctest -L own` with
  the one test `own/walk`.
- The drafting agent's commit applied to `bd95553` (never pushed), with the line numbers of
  this text, `build` there and `build-cov` not: the command exits 0 in 349 seconds.
  `100% tests passed out of 3` for the label `own`; `regen.sh --check` says `identical` for
  `own/walk` (600 tics), `own/holo` (171) and `own/crane` (572); `status.py --check` prints
  nothing; `covered.py --reached` plays 123 lines, 121 of them `identical`, `own/holo`
  `first divergence at tic 151: spr,hit differ` and `own/crane` `first divergence at tic 173:
  spr differ`; the last two lines are `Game/src/actors.c:1337: 8` and
  `Game/src/actors.c:1614: 399`.
- The sources at each line this text cites were read: they hold what it says of them.

Settled from what its author raised (pull request 204, head `f8f6972`):

- The words this text did not give are the author's and are now the issue's. The usage
  line, printed for a call without arguments after `--reached` and for the bad calls of
  before: `covered.py: usage: covered.py BASE HEAD | --reached FILE:LINE[=TEXT]... |
  --self-test`. On stderr with exit 2, each after `covered.py: `: `ARG is not
  FILE:LINE[=TEXT]`; `FILE is not a file of simfiles.txt`; `FILE:LINE is past the end of the
  file`, for an argument with `=TEXT` whose LINE the file of the work tree does not have;
  `DN3D_GAMEFILES is not set or empty`. No case of `--self-test` holds these words: "Not
  tested by it" has them.
- `--reached` prints the line of each play as `BASE HEAD` does, and not the table `FILE: RAN
  of TOTAL lines`.
- `--reached` is told from the other forms before `drop_git_variables` is called, because
  that function runs `git rev-parse`; `--self-test` and `BASE HEAD` call it as before.
- The acceptance command starts three emulators at once: `regen.sh --check --only own/`
  plays the three lines together, and `regen.sh` runs up to four. That is the command's own
  and inside what the machine is given.
- The author's numbers, on `f8f6972`: before the change, on `cb6f7f2`, the command exits 2
  in 57 seconds at its last part with the usage line of before; after it, exit 0 in 413
  seconds and in 381 on what that left, with the lines this text gives (`100% tests passed
  out of 3`, the three `identical` lines of `regen.sh`, 123 plays of which 121 `identical`,
  `Game/src/actors.c:1337: 8`, `Game/src/actors.c:1614: 399`). `ctest -L
  "retail|replay|own"` 128 of 128 and `ctest -L unit` 22 of 22 in `build`; in `build-clang`
  `ctest -L own` 3 of 3. Its breaks, each killed: three of the scripts, two of the status
  file and one of a trace by `ctest -L own`, two of the corpus lines by `regen.sh --check`,
  five of `covered.py` by `--self-test`, and the two of the `own/` plays as this text says.
- Since the branch was pushed, `origin/master` has moved with pull request 201 (M9-01):
  `CMakeLists.txt` and `tools/shareware/`. The branch merges into it without a conflict
  (`git merge-tree`) and was not merged by its author. `ctest -L unit` holds one test more
  there.

Changed after the first review (pull request 204, rejected on `f8f6972`), 2026-12-13:

- The one reason, row 12: `play_all` of `covered.py` lets the play of a line whose name
  starts with `own/` be other than `identical` in both forms. `covered.py BASE HEAD` plays
  `own/walk`, which the status file calls `equal`, and on `f8f6972` it no longer exits 2
  when that play is not `identical`. The review changed one digit of line 1 of
  `tests/traces/own/walk.trace` in a scratch tree: the tool of `f8f6972` printed `own/walk:
  first divergence at tic 0: seed differ` and exited 0; the tool of `cb6f7f2` on the same
  tree exited 2 with `covered.py: not identical on the coverage build: own/walk`.
- This text shares the cause: it gave the tolerance to `--reached` by the subject of one
  sentence, said nowhere that the other form keeps its refusal, and listed no test of it.
- What holds from now on: `covered.py BASE HEAD` exits 2 with `not identical on the coverage
  build:` and the names for the play of any line that is not `identical`, an `own/` line
  among them, as on `cb6f7f2`. `--reached` alone lets the play of an `own/` line be other
  than `identical`; for any other line it exits 2 the same way. The sentence of the
  docstring on the `BASE HEAD` form, "a play whose line is not `identical` is exit 2 with
  its name", stays as it is and is true again; the docstring of `play_all` says which form
  lets what pass.
- `--self-test` gains three cases on canned results of plays, with no build and no game
  file, each printed as `FAILED: NAME` when it fails, like the cases it has. One: the
  `BASE HEAD` form, `own/walk` given a line that is not `identical` and every other play
  `identical`: refused, exit 2, the message naming `own/walk`. Two: the `--reached` form,
  an `own/` line not `identical` and every other `identical`: not refused. Three: the
  `--reached` form, a line that is no `own/` line not `identical`: refused, the message
  naming it. How the judgement is cut out of `play_all` so that a case can give it canned
  results is the author's; the review replaced `play` by a stand-in, and a function that
  judges the names and lines of finished plays needs none.
- "Tested by the acceptance command" gains two: the `own/` clause put back on the `BASE
  HEAD` form fails case one of `--self-test`; taken from the `--reached` form it fails case
  two, and the last part of the command exits 2 as this text had it. "The check of the text
  left out" in that list is the comparison inside `check_text`: left out, `--self-test`
  fails with `FAILED: check_text other text` (the review's run).
- "Not tested by it" gains one: the call of `check_text` in `main_reached`. Left out,
  `--self-test` passes (the review's run), and so does the command, which gives the right
  texts (read by the review, not run). By hand on `f8f6972` the review saw the refusal:
  `--reached "Game/src/actors.c:1337=s->extra--;"` exits 2 before any build with
  `Game/src/actors.c:1337 holds 's->extra++;', not 's->extra--;'`.
- The answer changes `tools/check/covered.py` alone. No merge is asked: the branch merges
  into `15961bf` (`git merge-tree`, the coordinator's run), which pull request 203 moved in
  `tools/oracle/dostrace.py` and `tools/oracle/selftest.sh`. The part `regen.sh --check
  --only own/` of the command runs that tool: the review runs the command in the merged
  tree.
- From the review, left as they are. A LINE past the end of FILE given without `=TEXT` is
  refused after the build and the plays, as `is no code`, and not before (read, not run).
  Five more single changes of `covered.py` that this text does not list each fail
  `--self-test`. `frames_1.5/demo1` fails in `build-clang` on the base, on the head and in
  the merged tree alike. The review's numbers on `f8f6972`: the command exits 0 in 399
  seconds and in 346, and in 423 in the merged tree of `ad5da05`; `ctest -L
  "retail|retail14|retail13|replay|own|selfframes"` passes 131 of 131 in `build` and 130 of
  131 in `build-clang`; the 124 traces the port writes on the base are the same bytes on
  the head; its breaks a to o, each killed by the part this text names.

Settled from what its author raised in its answer (pull request 204, head `3bcb747`):

- One commit on `f8f6972`, in `tools/check/covered.py` alone (`git diff --name-only`, the
  coordinator's run). No merge; the branch merges into `1f6cf41` (`git merge-tree`).
- The judgement is a new function, `judge(results, own)`, which returns the message or
  `None`; `play_all` collects the first line of each play and calls `fail` with the message.
  The three cases are `judge BASE HEAD own/walk`, `judge reached own/holo` and `judge reached
  1.5/demo1@E1L2`: the names are the author's. They hold what `judge` returns. That
  `play_all` exits 2 with that message is run by no case and joins "Not tested by it". The
  author saw it once with the review's stand-in for `play`: the tool of `f8f6972` exits 0,
  the tool of `3bcb747` exits 2 with `covered.py: not identical on the coverage build:
  own/walk`.
- Two rewordings of the docstring beyond what this text asked, each of a sentence that the
  code then holds: `--self-test` is said to use canned results of plays too; "a LINE past
  the end of FILE" is said of an argument with `=TEXT`, where the tool refuses it before the
  build.
- "Taken from the `--reached` form [...] the last part of the command exits 2": the author
  ran that on `f8f6972` (exit 2, naming `own/crane own/holo`) and not on `3bcb747`, where
  the same break fails `--self-test` with `FAILED: judge reached own/holo`, exit 1. The
  other break fails it with `FAILED: judge BASE HEAD own/walk`, exit 1.
- The author's numbers on `3bcb747`: `--self-test` exit 0; the command exits 0 in 343
  seconds, once, with the lines of before (3 of 3, the three `identical`, 123 plays of which
  121 `identical`, 8 and 399); `baseline.py --check` and `style.py --check` against
  `cb6f7f2` and `licences.py` exit 0. Shown on `f8f6972` and not made again: the trace tests
  beyond `own`, `ctest -L unit`, `build-clang`, `layers.py`, `tools/backlog/check.py`,
  `converge.py --check`. None of them runs `covered.py`: `CMakeLists.txt` names it in a
  comment alone.
- The command starts three emulators at once in `regen.sh --check --only own/`. That is the
  command; a brief that allows an author two is wrong for it.

Seen by its second review, left as it is (pull request 204, accepted, merged as `b0c51e1`):

- "The `own/` clause put back on the `BASE HEAD` form" can be made by two single changes.
  In `judge` it fails `--self-test` (`FAILED: judge BASE HEAD own/walk`). At the call in
  `play_all`, `judge(results, True)` for `judge(results, own)`, it passes: no case runs
  `play_all`. `fail(message)` never called passes too. Both are what "Settled" puts under
  "Not tested by it". The review saw them by a stand-in for `play` and by one whole run:
  `covered.py HEAD HEAD` with one digit of `tests/traces/own/walk.trace` changed exits 2
  after 366 seconds and names `own/walk`; on `f8f6972` that run exited 0. A case that runs
  `play_all` over a stand-in would close it; no issue asks for one.
- "Changed after the first review" says of case one "refused, exit 2". The case holds the
  message `judge` returns and no exit status, as "Settled" says, which decides.
- The call of `check_text` left out of `main_reached` passes `--self-test`, as "Not tested
  by it" says.
- The pull request's text has a part "Answer to the first review", which is history. It
  says its breaks shown on `f8f6972` touch nothing `3bcb747` changes "but for the five
  `--self-test` breaks", where the break of `--reached` asking the `own/` lines to be
  identical was made in `play_all`, which `3bcb747` changes. It leaves the reworded
  sentence on `--self-test` out of its departures. The text is merged as it is.
- Break n of the first round (`plays` without the `own/` clause) was not made again:
  `plays` has the same text in both heads.
- The review's numbers on `3bcb747`: the command exits 0 after 463 and 513 seconds, and
  after 643 in the merged tree of `7caad98`, with the lines of before; the trace tests in
  that merged tree, 132 of 132 in `build` and 131 of 132 in `build-clang`
  (`frames_1.5/demo1`, which fails there on the base too). The load was 17 to 42.
- The coordinator's run of the command on `b0c51e1`, GCC 16.2.1, with the game files: exit
  0 in 656 seconds on a build directory of before; `self-test passed`, 3 of 3, the three
  `identical` of `regen.sh`, 123 plays of which 121 `identical`, `Game/src/actors.c:1337: 8`
  and `Game/src/actors.c:1614: 399`; nothing left in its `TMPDIR`, `git status` clean.

## M3-04 Restore the three IFMOVING statements

- Kind: fix
- Depends: M3-03
- Traces: may change: `own/crane` and three E4L9 replays become `equal`; `own/holo` keeps `hit`
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && python3 tools/check/converge.py --check && python3 tools/trace/port.py own/holo --equal-tics 171 --columns seed,pos,ang,ps,nspr,spr,sec,wal && python3 tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own" -j8 --no-tests=error --output-on-failure && python3 tools/check/covered.py --reached "Game/src/actors.c:1337=s->extra++;" "Game/src/actors.c:1614=if( s->xvel < 184 )" "Game/src/actors.c:1713=s->ang = getangle(msx[t[4]]-s->x,msy[t[4]]-s->y);"'`
- Runs on: data

Goal: `moveplayers` and `movestandables` move their sprites where the 1.5 source does. The tree
turned three `IFMOVING;` statements into lines of white space: places 1 to 3 of the table of
M3-03, which gives the lines of the tree and of both sources and says what each statement
does. They come back as the source has them. No file of `tests/traces/` changes: those are
the EXE's. The port's own trace changes.

**What the tree has**, at `bd95553` with M3-03 on it (the line numbers hold on `master` as long
as the acceptance command of M3-03 passes there: it names two of them with their text):

- `Game/src/actors.c` 1338, 1619 and 1714 hold white space where `RECON: ACTORS.C:1326`, `1623`
  and `1718` (`2003: ACTORS.C:1277`, `1553`, `1648`) hold `IFMOVING;`.
- `tools/check/converge.json` counts 26 hunks for `Game/src/actors.c`.
- `tests/corpus-status.txt`: `1.5/demo1@E4L9 511`, `1.5/demo2@E4L9 1436`, `1.5/demo3@E4L9 441`,
  `own/holo 151`, `own/crane 173`. E4L9 has the crane of `own/crane`, which the tree leaves in
  its state 1 for ever.

**The change**:

- `Game/src/actors.c`: each of the three lines becomes `IFMOVING;` with the white space before
  it that the line above it has, as in `RECON:`. No comment is added: the line is the
  source's text, and this text holds the citations. Nothing else of the file changes.
- `tools/check/converge.json`: `"Game/src/actors.c"` from 26 to 23, by `converge.py --count`.
- `tests/corpus-status.txt`: `own/crane equal`, `1.5/demo1@E4L9 equal`,
  `1.5/demo2@E4L9 equal`, `1.5/demo3@E4L9 equal`, by `status.py --write`. `own/holo` stays
  `151`: its `spr` column becomes equal and its `hit` column does not (see "Not here").
- No other file.

**The warnings.** Each restored statement is `if(ssp(i,CLIPMASK0));`, an `if` with an empty
body, and GCC warns of it under `-Wextra` (`-Wempty-body`). `tools/check/baseline.py --check`
on this change exits 1 and prints `Game/src/actors.c: warnings 230 -> 233` (231 and 234 on
the older tree of "By the coordinator"; 230 is the count on `b0c51e1`). That rise of 3,
in that file, on those three lines, is what AGENTS.md section 6 allows a line made equal to
the 1.5 source text; SKEPTIC.md, "Limits", says how the review holds it. The pull request
gives the tool's output and exit status as they are and does not call the check passed. No
other count of the baseline rises, and no function becomes longer.

**The proof** (AGENTS.md section 5, a fix toward vanilla: a corpus demo that diverged from DOS
before the change and matches after):

| Corpus line | Before | After |
|---|---|---|
| `own/crane` | `first divergence at tic 173: spr differ` | `identical: 572 tics` |
| `1.5/demo1@E4L9` | 511 | `identical: 2706 tics` |
| `1.5/demo2@E4L9` | 1436 | `identical: 3936 tics` |
| `1.5/demo3@E4L9` | 441 | `identical: 3237 tics` |
| `own/holo` | `first divergence at tic 151: spr,hit differ` | `first divergence at tic 151: hit differ` |

`own/crane` and the replays prove places 2 and 3. Place 1 is proved by `own/holo` in the
columns that are not `hit`: the acceptance command plays it with `--equal-tics 171 --columns
seed,pos,ang,ps,nspr,spr,sec,wal`, which fails before the change at tic 151 and passes after.
`covered.py BASE HEAD` is a refactor's proof and is not asked here: it plays the `equal` lines
alone and would not count the line of place 1, which `own/holo` alone runs. `covered.py
--reached` in the command shows that the corpus runs the line before each restored statement.

**By the coordinator**, 2026-12-13, GCC 16.2.1, `nice -n 19`, with the game files, other agents
running. The drafting agent's change of M3-03 applied to `bd95553`, and on it this change as
this text has it, neither pushed:

- Without this change the command exits 1 in 4 seconds on a build already made:
  `converge.py: the counts of tools/check/converge.json hold`, then `first divergence at
  tic 151: spr differ` from `port.py own/holo --equal-tics 171 --columns ...`.
- With it the command exits 0 in 485 seconds and in 545 on what that left: the line of
  `converge.py`, `equal` from `port.py`, `100% tests passed out of 128`, and from
  `covered.py --reached`, which plays 126 lines, 125 of them `identical` and `own/holo`
  `first divergence at tic 151: hit differ`: `Game/src/actors.c:1337: 8`,
  `Game/src/actors.c:1614: 819` and `Game/src/actors.c:1713: 755`.
- The diff against the tree of M3-03 is 3 lines of `actors.c` (16 spaces become 16 spaces
  and `IFMOVING;`), 4 lines of `tests/corpus-status.txt` as `status.py --write` gives them
  (1162 seconds, one play at a time) and the one line of `converge.json`.
- `baseline.py --check` against the tree of M3-03 exits 1: `Game/src/actors.c: warnings
  231 -> 234`, `baseline: worse than`. The compiler's warnings of the file, taken as that
  tool takes them: `suggest braces around empty body in an 'if' statement [-Wempty-body]` on
  lines 1338, 1619 and 1714, which are white space in the tree of M3-03.
- `covered.py` with the tree of M3-03 as BASE exits 1 in 352 seconds and names
  `Game/src/actors.c:1338` alone.
- On the same change with a comment on each of the three lines (the same code): `style.py
  --check` against the tree of M3-03, `layers.py` and `licences.py` exit 0; in `build-clang`
  (Clang 23.1.5) `ctest -L "retail|replay|own"` passes 128 of 128; in `build`
  `ctest -L selfframes` passes 3 of 3.

**Measured by the drafting agent**, 2026-12-13, on its change on `f1be3ab` (before M3-01,
with a comment on each line, the lines 42 higher): with the statements back the crane of
`own/crane` goes through its whole cycle: state 1 at tic 172, 2 at 246, 3 at 321, 4 at 323,
5 at 334, 6 at 411, 7 at 479, 8 at 510, 9 at 542, 0 at 543.

**Tested by the acceptance command**, each broken once by the drafting agent on its change
on `f1be3ab` and seen to fail it:

- The statement of place 2, and the statement of place 3, taken out: `ctest -L own` fails
  (`trace_own/crane`).
- The statement of place 1 taken out: `port.py own/holo --equal-tics 171 --columns ...` fails,
  and no other part does (`ctest -L own` passes: the line stays at 151 either way).
- The status of `own/crane`, and of each of the three replays, put back to what it was:
  `status.py --check` or the trace test of that line fails.
- `converge.json` with 24, and with 22, for `Game/src/actors.c`: `converge.py --check` fails.

**Not tested by it:** the `hit` column of `own/holo`. The rise of the warnings (the command
does not run `baseline.py`). The build with Clang: the command builds `build` alone; the
review runs the trace tests in `build-clang` too (SKEPTIC.md step 4).

**Not here:** the `hit` column of `own/holo` at tic 151 (M3-07). The precedence in
`movefallers`, place 4 (M3-05).

**Decided by the coordinator:**

- The three lines carry no comment. The drafting agent's change had `// RECON: ..., 2003: ...`
  on each; a line that is the source's text needs no citation in the tree, and the file is
  compared with that text by `converge.py`.
- The command does not run `status.py --improved`: on `master` after the merge that tool has
  no line better than its base and exits 1. The review judges row 5 with it against the base.
- The rise of the warnings is accepted, by the rule named above.

Known since pull request 204 (M3-03) was merged as `b0c51e1`, the coordinator's runs there,
2026-12-20, GCC 16.2.1:

- Lines 1338, 1619 and 1714 of `Game/src/actors.c` are 16 spaces; `converge.json` has 26
  for that file; the five lines of `tests/corpus-status.txt` are as "What the tree has"
  gives them.
- The command exits 1 in 3 seconds on a build already made: the line of `converge.py`,
  then `first divergence at tic 151: spr differ`.
- `baseline.py --print`: `Game/src/actors.c warnings 230`, one fewer than on the tree of
  "By the coordinator". "The warnings" now reads 230 and 233; nobody has built the change
  on this tree, so 233 is 230 and the three warnings seen there.
- `ctest -N -L "retail|replay|own"` lists 129 tests, where "By the coordinator" has 128.

Settled after the author's report, before the review of pull request 214:

- With any one of the three statements taken out, `converge.py --check` fails first: the
  file then has 24 hunks where `converge.json` says 23. "And no other part does", of place
  1, speaks of the parts after it: the break is judged by the part the list names, run
  alone.
- A status put back (173, 511, 1436 or 441) is a tic the file may hold: `status.py
  --check` exits 0 and the trace test of that line fails. That is the "or" of the list.
- The branch holds a merge of `origin/master` at `bd897c8`, made after pull request 208:
  `converge.json` keeps 23 for `actors.c` from the branch and 76 for `gamedef.c` from
  `master`. The three labels hold 129 tests, as the note above says.

Seen by its review (pull request 214, accepted at the first round, merged as `adef182`),
2026-12-20, GCC 16.2.1 and Clang 23.1.7, load 12 to 54:

- The command on the head: exit 0 twice (724 and 833 seconds) and once in the merged tree
  (897); on the base exit 1 with the two lines "Known since" gives. By the coordinator on
  `master` at `adef182`: exit 0 in 570 seconds.
- One trace of the port for each of the 126 lines of 1.5, from the base and from the head:
  121 are the same bytes; the five of the table differ, first at tics 511, 1436, 441, 151
  and 173.
- Nine breaks, each failing where the list says: a statement out (three), a status put back
  (four), the count one up and one down. With the statement of place 3 alone out,
  `own/crane` leaves DOS at tic 412.
- The three new warnings are `-Wempty-body` on lines 1338, 1619 and 1714 and
  `baseline.py --check` prints the one line "The warnings" gives, exit 1. `Game/src/actors.c`
  has 233 warnings on `master` now.
- In `build-clang` the three labels pass, 129 of 129. `frames_1.5/demo1` fails there on the
  base and on the head, at frame 163 (M5-02).
- Not run by it: the 8 corpus lines of 1.4 and 1.3D (no tool of the tree plays them), and
  the squash commit itself, whose tree is the one `git merge-tree` writes.

## M3-05 Restore the precedence in movefallers

- Kind: fix
- Depends: M3-04
- Traces: unchanged: no demo of the corpus runs the line (M3-03, place 4); the proof is the source
- Acceptance: `sh -c 'grep -q -F "s->xvel = (32+TRAND&63);" Game/src/actors.c && cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && python3 tools/check/converge.py --check && python3 tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: the falling sprite of `movefallers` gets the `xvel` the 1.5 source gives it. Place 4 of
the table of M3-03: `RECON: ACTORS.C:1525` and `2003: ACTORS.C:1455` hold
`s->xvel = (32+TRAND&63);`, which C reads as `(32+krand())&63`, 0 to 63. The tree has
`s->xvel = (32+(TRAND&63));`, 32 to 95, at `Game/src/actors.c` 1516 (`bd95553`). The two
agree for one half of the values of `krand()&63` and differ by 64 for the other: M3-03 gives
four of them.

**The change**:

- `Game/src/actors.c`: that line becomes `s->xvel = (32+TRAND&63);`, the source's text, with
  the white space it has. No comment is added, as in M3-04. Nothing else of the file changes.
- `tools/check/converge.json`: `"Game/src/actors.c"` from 23 to 22, by `converge.py --count`.
- No other file. `tests/corpus-status.txt` does not change.

**The warnings.** GCC warns of the source's expression under `-Wall` (`-Wparentheses`: `+`
inside `&`). `tools/check/baseline.py --check` on this change exits 1 and prints
`Game/src/actors.c: warnings 233 -> 234`. That rise of 1, in that file, on that line, is what
AGENTS.md section 6 allows; SKEPTIC.md, "Limits", says how the review holds it. The pull
request gives the tool's output and exit status as they are.

**The proof.** No corpus line runs the statement, so no trace can show the fix (AGENTS.md
section 5: where no demo can reach the code, for 1.5 the `RECON:` lines). The pull request
quotes `RECON: ACTORS.C:1525` and the line of the tree after the change, and
`converge.py --check` holds the file against the source text: the count falls by one.
M3-03 says which sprites reach the line and why no demo was made; M11-05 has that demo.

**By the coordinator**, 2026-12-13, GCC 16.2.1, `nice -n 19`, with the game files, other agents
running. The changes of M3-03 (the drafting agent's) and of M3-04 applied to `bd95553` as
their texts have them, and on them this change, none pushed:

- Without this change the command exits 1 at once: the `grep` finds no such line.
- With it the command exits 0 in 148 seconds and in 167 on what that left:
  `converge.py: the counts of tools/check/converge.json hold`, nothing from `status.py`,
  `100% tests passed out of 128`.
- The diff against the tree of M3-04 is the one line of `actors.c` and the one line of
  `converge.json`.
- `baseline.py --check` against the tree of M3-04 exits 1: `Game/src/actors.c: warnings
  234 -> 235`, `baseline: worse than`. The compiler's warning, taken as that tool takes
  it: `suggest parentheses around '+' in operand of '&' [-Wparentheses]` on line 1516.
  `style.py --check` against that tree exits 0.
- Not run by the coordinator on this change: the tests in `build-clang`, `licences.py`,
  `layers.py`, `ctest -L selfframes`.

**Tested by the acceptance command:** the text of the line (the `grep`, which fails on the
base), and that the file has one hunk less against the 1.5 source than `converge.json` held
(the drafting agent broke its change three ways and saw `converge.py --check` fail each
time: the tree's old expression put back, the mask 63 made 62, the count left at 23).

**Not tested by it:** the value. The drafting agent's change with `(32+TRAND&62)` passed all
the trace tests: no demo reaches the line. Of that break the `grep` and `converge.py --check`
are the parts that fail: both hold the text of the line, none its value in a play. The rise
of the warnings (the command does not run `baseline.py`).

**Not here:** a demo that reaches the line (M11-05).

Known since pull request 214 (M3-04) was merged as `adef182`, the coordinator's runs there,
2026-12-20, GCC 16.2.1, this change made in a scratch tree and not pushed:

- The line is at 1516 still and `converge.json` has 23 for the file.
- Without the change the command exits 1 at once, at the `grep`.
- With it: exit 0 in 201 seconds, `converge.py: the counts of tools/check/converge.json hold`,
  `100% tests passed out of 129`, where "By the coordinator" has 128.
- `baseline.py --check adef182`: exit 1, `Game/src/actors.c: warnings 233 -> 234`,
  `baseline: worse than`. "By the coordinator" counted 234 and 235 on an older tree; "The
  warnings" has today's numbers.
- Every run the pull request shows is made on its head, and names the commit.

Settled after the author's report, before the review of pull request 217:

- "Not tested by it" said that `converge.py --check` is the one part that fails when the
  mask is made 62. The `grep` fails there too, and first: the sentence names both now.
- The branch is one commit on `8f67fb2`, where the line is at 1516 still.

Seen by its review (pull request 217, accepted at the first round, merged as `ed5e159`),
2026-12-20, GCC 16.2.1 and Clang 23.1.7, load 11 to 42:

- The command on the head: exit 0 twice (254 and 231 seconds) and in two merged trees (192
  and 307), the second made again after pull request 213 landed; on the base exit 1 at the
  `grep`, no build made. By the coordinator on `master` at `ed5e159`: exit 0 in 295 seconds.
- One trace of the port for each of the 126 lines of 1.5, from the base and from the head:
  the same bytes.
- The three breaks fail where "Settled" says; the count left at 23 was made again from a
  clean tree.
- `baseline.py --check` prints the one line "The warnings" gives, exit 1; the warning is
  `-Wparentheses` on line 1516. `Game/src/actors.c` has 234 warnings on `master` now.
- In the compiled object `movefallers` goes from `and $0x3f`, `add $0x20` to `add $0x20`,
  `and $0x3f`, and nothing else differs.
- Left as it is: no part of the command holds the white space before the text of the line
  (with 20 spaces made 16 the `grep` and `converge.py --check` pass). It was read: the line
  is the 2003 line byte for byte.
- Not run by it: the 8 corpus lines of 1.4 and 1.3D; the value of `xvel` in a play, which
  waits for the demo of M11-05.

## M3-06 The unset locals q and j

- Kind: fix
- Depends: M3-02, M3-12, M3-17
- Traces: unchanged: no line of the corpus reaches a read of `q` or `j` before a write (measured, see below)
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py --check && ! python3 -B tools/check/converge.py Game/src/sector.c | grep -q "i32 j = 0 , l , q" && ! python3 -B tools/check/converge.py Game/src/actors.c | grep -q "i32 q = 0 , l , m" && grep -q "^    q = MOVEEFFECTORS_Q_ON_ENTRY;" Game/src/actors.c && python3 -B tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own|unit" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: the tree gives `q` of `moveeffectors` and `j` of `operatesectors` the value 0 where the 1.5
source leaves them unset. Measured: `j` is never read before it is written, so its initialiser
goes. `q` has one read before a write, in a case no map of the game uses, and what the EXE holds
there is what earlier calls left on the stack: no code can give it. `q` keeps a stand-in, named,
with the addresses, on the allowlist. The `daz` and `daz2` of `getzrange` are not unset reads
(place 3).

This issue is for the author who has read AGENTS.md and this text and nothing else. A drafting
agent measured on `c5a822b` (GCC 16.2.1, Clang 23.1.7); the coordinator read every source line
cited here and measured again on `5a24862`, whose files under `Game/src` are those of
`8cd199a`: the line numbers and counts below are of that commit. Nothing of the game files is
in this text. No `RECON:` line cited here lies in a preprocessor block.

**What the tree has**, at `5a24862`.

- `Game/src/actors.c` 4993 (`moveeffectors`): `int32_t q=0, l, m, x, st, j, *t;`. The 1.5 source
  has `long q, l, m, x, st, j, *t;` (`RECON: ACTORS.C:5040`).
- `Game/src/sector.c` 551 (`operatesectors`): `int32_t j=0, l, q, startwall, endwall;`. The source
  has `long j, l, q, startwall, endwall;` (`RECON: SECTOR.C:546`).
- `python3 -B tools/check/converge.py Game/src/actors.c Game/src/sector.c` prints each as a hunk
  that is not allowed (`moveeffectors` d74607dc203e0df7, `operatesectors` dd9372779ac31224), then
  `Game/src/actors.c: 18 not allowed, 13 allowed` and `Game/src/sector.c: 40 not allowed, 3
  allowed`; `tools/check/converge.json` holds 18 and 40.
- Both initialisers come with the import of the other port's code (`git log -S` finds each first
  in commit ebe36c1, by the drafting agent). The record gives no reason for either.

**Place 1: `j` of `operatesectors`. No read before a write.**

- Every use of `j` in `RECON: SECTOR.C:546-981` was read, by the drafting agent and by the
  coordinator. Each `case` that reads `j` writes it first on every path: 30 (558), 31 (569), 9
  (the `for` of 624), 16 and 17 (719, 724), 18 and 19 (742), 29 (754 or 756, the two arms of one
  `if`), 20 (in the first arm 791, or 797 when the loop over the sector's sprites ends at -1, as
  the engine's lists end; in the second arm 801, and where that gives a negative number the
  `goto REDODOOR` of 807 enters the first arm), 21 (825, or 830 or 831), 22 (847 to 855; the
  value is never read), 23 (866), 25 (906), 27 (938), 28 (959, 967). Case 26 calls
  `operatesectors` again: a new frame, with its own `j`.
- So the EXE's value of `j` on entry is not read, and 0 changes nothing. By the drafting agent:
  GCC 16.2.1 at `-O2 -Wall` warns with the initialiser taken out that `j` may be used
  uninitialised at the `setanimation` of case 20 (`RECON: SECTOR.C:813`), which both arms
  before it assign: the warning is the compiler's, not a path of the source. The build of the
  tree compiles original files without `-Wall`.
- The change: `Game/src/sector.c` 551 becomes `int32_t j, l, q, startwall, endwall;`.

**Place 2: `q` of `moveeffectors`. One read before a write, in case 5.**

- The source: every use of `q` in `RECON: ACTORS.C:5038-7263` was read, by the drafting agent
  and by the coordinator. Cases 0 (5073), 14 and 6 (5307, inside the `if(s->xvel)` that holds
  every read), 17 (6241) and 19 (6444, 6469, 6497) write it before they read it. Case 5
  (`RECON: ACTORS.C:5800`) does not: with `s->owner` at -1 (5810) it searches the locators
  (5812-5829: `LocateTheLocator((short)t[4],-1)` at 5816, `q = s->owner;` at 5824 under `l >
  m`), and after the loop `s->owner = q;` (5831) and `s->zvel = ksgn(sprite[q].z-s->z)<<4;`
  (5832) read `q`. When no locator has the lotag 0 the loop ends at its first pass and `q` was
  never written by this sprite; it then holds what an earlier sprite of the same call left (a
  local keeps its value from one sprite to the next), or, with none, what the function found
  on entry.
- What the read goes into: `s->owner`, a field of `sprite[]` in the `spr` column of the trace,
  and `s->zvel`, from a read of `sprite[q]` that can lie outside the array.
- The EXE, 1.5, read by the coordinator with `tools/tracespike/ledis.py`: `moveeffectors` is at
  0x332f0 (six pushes, then `sub esp, 0x58` at 0x332f6). `q` is `[esp+0x30]`. No instruction from
  0x332f0 to 0x33522 names that slot; 0x33522 is `mov [esp+0x30], eax` after `sar eax, 3`, the
  `q = sc->extra>>3` of case 0. In case 5, 0x3533c is `mov [esp+0x30], edx` (`q = s->owner` in
  the loop); 0x35349 `imul ebx, [esp+0x30], 0x2c`, 0x3534e `mov eax, [esp+0x30]` and 0x35352
  `mov [ebp+0x1e], ax` are the two reads and the store of `s->owner`. By the drafting agent,
  not held again: the other stores to the slot are at 0x33544, 0x33e10, 0x35414, 0x360f6,
  0x36910, 0x369d6 and 0x36b1a; the one call of the function is at 0x25356; on entry the slot
  lies below the caller's stack pointer, in memory that the functions called earlier in the
  tic used for their frames.
- Measured by the drafting agent in the EXE under the emulator (a script of its own, deleted),
  the function stopped at 0x332f9 each tic, 400 tics of the first shipped demo and 600 of the
  second: `esp` is the same at every stop, and the word at `esp+0x30` is not: 541 different
  values in the 600 tics of the second play, other values in the first. It follows what the
  functions called before left on the stack that tic.
- Outcome: the value on entry depends on the stack history of `domovethings()`, which the port
  does not model. No explicit code can give it. The port keeps 0 as a named stand-in that says
  it is not the EXE's value, as `MOVESTANDABLES_L_ON_ENTRY` of M1-09 is named; whether that is
  acceptable is the owner's to say, and the coordinator has asked.
- Reached by no play. By the drafting agent, counts only: the maps of the 1.5, 1.4 and 1.3D
  GRPs and of the two shareware GRPs (41, 41, 30, 6 and 6) hold no sprite of picnum 1
  (`RECON: NAMES.H:1`) with lotag 5, and no line of the source gives a sprite that lotag. By the
  coordinator, `covered.py --reached` over the 126 plays of 1.5 on a trial of the same change
  on `3e1b75e` (the same three C files): `Game/src/actors.c:4999: 406256`,
  `Game/src/actors.c:5778: not executed` (`q = s->owner;`) and `Game/src/actors.c:5785: not
  executed` (`s->owner = q;`), exit 1 in 324 seconds.
  A demo of the project cannot reach it: that needs a map with a sprite the game's maps do
  not have, and a map is game data (M3-22 asks the owner about a map of the project's own).

**The change.** Five files and no other.

- `Game/src/duke3d.h`, after the line of `SPRITE_AT` (601) and an empty line, a comment of four
  lines, word for word (each line starts with `// ` and is broken as the 100 columns of the
  file need: the first line ends with "stores nothing", the second with "unwritten when",
  the third with "reads what"): "EXE 1.5 keeps q of moveeffectors at [esp+0x30] (the function
  is at 0x332f0) and stores nothing there before its cases. Case 5 reads it at 0x35349 after a
  search that leaves it unwritten when no locator has lotag 0. Where no earlier sprite of the
  call wrote it either, the EXE reads what earlier calls left on the stack: this stand-in is
  not that value." Under it `#define MOVEEFFECTORS_Q_ON_ENTRY 0`.
- `Game/src/actors.c` 4993: the declaration as the source has it, `int32_t q, l, m, x, st, j,
  *t;`. A new line 4999, `    q = MOVEEFFECTORS_Q_ON_ENTRY;`, before `fricxv = fricyv = 0;`. No
  other line.
- `Game/src/sector.c` 551 as in place 1.
- `tools/check/allowlist/actors.c.txt`, one line more: `d5d8f727e53c5507 bug EXE 1.5 0x332f6, EXE
  1.5 0x35349: q of moveeffectors on entry` (one line in the file). The reason is `bug`: an
  original unset read, the stand-in explicit.
- Why the name is not defined beside `MOVESTANDABLES_L_ON_ENTRY` in `actors.c`, with the value
  in the declaration, as M1-09 has it: tried by the coordinator. A second `#define` there
  joins the first in one hunk of the file's own unit, whose hash changes, so the allowlist
  line of M1-09 no longer matches (19 not allowed, 12 allowed). In `duke3d.h`, which
  `converge.py` does not compare, the declaration stays the source's and one line is added.
- `tools/check/converge.json`, by `python3 -B tools/check/converge.py --count`: `actors.c` 18 to
  17, `sector.c` 40 to 39.

**The proof** (AGENTS.md section 5, a fix toward vanilla with no demo that can reach the code).
`j`: `RECON: SECTOR.C:546`, the declaration, and the reading of place 1. `q`: `RECON:
ACTORS.C:5040` for the declaration; for the value on entry, which no source decides, the
pull request shows the disassembly, as text, of 0x332f0 to 0x332f9, of 0x3351b to 0x33522 and
of 0x3533c to 0x35352, with each line's meaning, and no more of the EXE. It also says in
"Not checked" that the stand-in is not the EXE's value. The author reads the addresses first;
if the reading differs from the one above, stop and report.

**Measured by the coordinator**, a trial of one local commit on `5a24862`, never pushed, GCC
16.2.1, other agents running:

- On `5a24862`, `build` already made: exit 1 after 2 seconds. The last line printed is
  `converge.py: the counts of tools/check/converge.json hold`: the first `!` part finds `i32 j =
  0 , l , q` among the hunks of `sector.c`. That is the failing state the pull request shows.
- On the trial (the five files, the counts by `--count`): exit 0 twice, in 191 and 164 seconds,
  each `100% tests passed out of 171`; `git status` clean and `TMPDIR` empty after each.
  `converge.py Game/src/actors.c Game/src/sector.c` prints there `Game/src/actors.c: 17 not
  allowed, 14 allowed` and `Game/src/sector.c: 39 not allowed, 3 allowed`.
- The count 171 is of `5a24862`: a test that another pull request adds raises it, and the exit
  status judges.

**Tested by the acceptance command**, each broken once on the trial, the parts of the command
that judge the text run after each (`converge.py --check`, the two `!` parts, the `grep` of
the statement):

| Single change | What stops it |
|---|---|
| `j=0` back in `sector.c` | `--check` exit 1, and the `!` part on `i32 j = 0 , l , q` |
| `q=0` back in the declaration, the statement kept | `--check` exit 1, and the `!` part on `i32 q = 0 , l , m` |
| `actors.c` as `5a24862` has it (`q=0`, no statement) | `--check`, that `!` part and the `grep` of the statement |
| the allowlist line taken out | `--check` exit 1 |
| the statement taken out | the `grep` of the statement alone: `--check` exits 0, since a line of the allowlist that matches no hunk is not an error |

**Not tested by it:**

- The value of `MOVEEFFECTORS_Q_ON_ENTRY`: put to 1, every part exits 0 (the hash is of the
  text before expansion) and no play reads `q` there. Only a map with a sprite of lotag 5 and
  no locator of lotag 0 shows it, and then only against the EXE.
- The place of the statement: moved under `fricxv = fricyv = 0;`, every part exits 0 (the hash
  is of the hunk's text and its function). The diff shows it.
- That the stack word on entry never matters in the 126 plays: it is not read there (the
  counts above).
- 1.4 and 1.3D: their frames differ; not read.

**Place 3: `daz` and `daz2` of `getzrange`. Not unset reads; no change.**

- `Engine/src/engine.c` 7968 and 7972 (`if ((z > daz) && (daz > *ceilz))`, `if ((z < daz2) &&
  (daz2 < *florz))`) sit under `if (clipyou != 0)` (7966). In `KEN: ENGINE.C:6296-6387`,
  `clipyou` is set to 1 in the cases 0 and 16 only after `daz` and `daz2` are assigned
  (6303-6308, 6322-6326), and case 32 assigns both first (6330) and sets `clipyou` after; a
  `cstat&48` of 48 matches no case and leaves `clipyou` 0. Read by the drafting agent and by
  the coordinator. The tree has no initialiser there.
- By the drafting agent: Clang 23.1.7 names them with `-Wconditional-uninitialized`; the
  compiler cannot see that `clipyou` is the flag of the two stores. Nothing for the EXE to
  hold. M3-20 compares this function with the engine source.

**Not here:**

- Locals the tree leaves unset where the source does too, and whose read is a bug of the
  original. Found by the drafting agent, not looked into: `p` of `movestandables`, read in
  `spritesound(DUKE_GRUNT,ps[p].i)` before `p = findplayer(s,&x)` (`RECON: ACTORS.C:1648-1649`);
  `clostest` in `game.c` (`RECON: GAME.C:4777`); `fs` and `furthest_angle` in `gamedef.c`; and
  by the drafting agent of M3-15, `x2`, `y2` and `z2` of `computergetinput`, which the tree
  sets to 0 (`RECON: PLAYER.C:6270`). Their host values are undefined in the port or a guess.
  They are M3-28.
- Initialisers in the engine's drawing and editor functions: not simulation code; M5.
- `MOVESTANDABLES_L_ON_ENTRY` of `movestandables`: M1-09, done.
- The other locals the tree declares with a value where the source has none of that name
  (`added_new_weapon`, `playing_old_demo`, `rnd_*`, `tmp`, `y`, `k`): the other port's additions
  or the `krand` order of M3-01, not unset locals of the source.
- M3-22 declares `lz` on the line of `q` in `moveeffectors`: this change makes that line equal
  to the source, which M3-22's text expects.

**Seen by its review** (pull request 231 on the head `2d6428f`, accepted and merged as
`80c4e28`), 2026-12-20: nothing against the change. The command by the coordinator on
`master` at `80c4e28`: exit 0 twice, in 200 and 191 seconds, each `100% tests passed
out of 171`; `git status` clean after each.

- The five breaks of "Tested by the acceptance command", between two controls: each is
  stopped by the parts of the command the table names. The 126 traces of the port are the
  same bytes before and after.
- Place 1 holds: every use of `j` in `RECON: SECTOR.C:546-981` was read case by case, and each
  case writes before it reads. Place 2 holds: cases 0, 14 and 6, 17 and 19 write `q` before
  any read of it, and case 5 reads it at `RECON: ACTORS.C:5831-5832`.
- The EXE, read by the review from the entry 0x332f0 to the routine's one `ret` at 0x38bc9:
  nine stores to `[esp+0x30]`, one for each write of `q` in the source. Of the 132
  instructions from 0x332f0 to 0x33522 the last alone names the slot.
- New, and more than the comment of `duke3d.h` says. The routine has one caller, at 0x25356,
  straight after the call of 0x2ee40 at 0x25351. The slot lies 0x44 below the caller's stack
  pointer (the return address, six pushes, `sub esp, 0x58`, and `q` at 0x30 above), and that
  word is `[esp+8]` of the frame of 0x2ee40 (six pushes and `sub esp, 0x30`): these
  instructions and the sums were read again by the coordinator. By the review, no
  instruction of 0x2ee40, from its entry to its `ret` at 0x32089, names `[esp+8]`. So for the
  first sprite of a call the word is older than the routine called before. What wrote it
  was not looked for, and neither was whether an interrupt of DOS writes there between the
  two calls: who gives `MOVEEFFECTORS_Q_ON_ENTRY` the EXE's value starts here.
- `covered.py --reached` on the two statements of case 5 that use `q` (`q = s->owner;` and
  `s->owner = q;`, `Game/src/actors.c` 5778 and 5785 on the head): both `not executed`. No
  play of the corpus enters that search, which is more than "no play reads `q` there".
- A note of the review, no finding: the pull request's text gives a meaning for 10 of the
  18 lines of disassembly it shows; the six pushes and two loads of operands have none.
  `docs/backlog/SKEPTIC.md` now says which lines need one.
- Not checked by the review: the word the EXE finds in the slot (no emulator was started),
  `build-uchar`, and the lines of 1.4 and 1.3D.

## M3-07 Reads before sprite[] and hittype[] as the EXE has them

- Kind: fix
- Depends: M3-03, M3-04
- Traces: may change: `own/holo` alone, from a first divergence at tic 151 to `equal`
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && python3 -B tools/trace/port.py own/holo && python3 -B tools/check/converge.py --check && python3 -B tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own|unit" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: where the tree's simulation code reads `sprite[-1]` or `hittype[-1]`, it reads what the
1.5 EXE has there, by named code, and not what the host has before those arrays. This text
replaces the paragraph written before anything was measured. Five places were looked at:
three are this change (1, 2 and 4), one is a comment (3), one is not simulation (5).

Measured by the drafting agent, 2026-12-13, on `cbc0c84` (a tree never pushed: `bd95553` with
the first commit of pull request 204 and the changes of M3-04 and M3-05 as their drafting
agents made them) and on its five local commits on top, with the 1.5 EXE under QEMU. Where
the coordinator measured, the text says so. Nothing of the game files is in this text: a value
named here is a field value at a tic, an address or an index. Line numbers of the tree are
given twice: at `cbc0c84`, and on `7caad98` where pull request 200 left `Game/src/game.c` 90
lines shorter.

**What lies before the arrays in the 1.5 EXE.**

- `sprite[]` is at 0x2258a4 (`tools/oracle/addr/1.5.json`) and `palette[768]`
  (`RECON: BUILD.H:139`) at 0x2255a4: 0x2255a4 + 768 = 0x2258a4. `sprite[-1]` is the last 44
  bytes of `palette[]`, bytes 724 to 767. Read by the coordinator in the EXE: 0x693a9 passes
  0x2255a4 and 768 to `kread` (`loadpalette`, `build/refs/recon-build/ENGINE.C:3135`), and
  0x57de1 to 0x57ded write 0 to 0x2258a3, 0x2258a2 and 0x2258a1 (`RECON: PREMAP.C:1310`,
  `palette[765] = palette[766] = palette[767] = 0`). Those three bytes are the high byte of
  `hitag` and the two of `extra` of `sprite[-1]`; no field this issue reads. The drafting
  agent read the 44 bytes in guest memory at tics 0, 10, 100, 149, 150, 151 and 152 of
  `own/holo`: the same each time.
- `hittype[]` is at 0xf0888 and `animategoal[MAXANIMATES]`, 256 bytes, at 0xf0788: the
  function at 0x58fb0 names that address five times (`doanimations`, by the drafting agent's
  reading of its compare, `RECON: SECTOR.C:281`). The DOS record of `hittype[]` has 71 bytes,
  so `hittype[-1].floorz` (offset 19) is at 0xf0854, which is `animategoal[51]`, and
  `.ceilingz` (offset 23) is `animategoal[52]`. The map load sets `animatecnt` to 0
  (`RECON: PREMAP.C:621`) and no line of the source clears `animategoal[]`: it is written
  at `RECON: SECTOR.C:287`, `364` and `823-824`, an entry at a time, and whole by the load
  of a saved game (`MENUES.C:458`). Both entries were 0 at the read in `own/holo`.
- In the port, `nm` of `build/duke3d` at `cbc0c84`: `sprite[-1].picnum` is two bytes of
  padding after `pskybits`, `.sectnum` and `.statnum` are the two halves of `globaly1`, a
  variable of the renderer, and `hittype[-1].floorz` and `.ceilingz` are `animategoal[59]`
  and `[60]`. The linker decides it: AGENTS.md section 4, priority 4.

**Place 1: `EGS` with an owner of -1** (`own/holo`, tic 150).

- The tree, `Game/src/game.c`, `EGS` (lines 3512, 3525 and 3526 at `cbc0c84`; 3483, 3496 and
  3497 on `7caad98`): `hittype[i].picnum = sprite[s_ow].picnum;`, `hittype[i].floorz =
  hittype[s_ow].floorz;` and `ceilingz` likewise, with `s_ow` of -1.
- The source: `RECON: GAME.C:3246` and `3259-3260`, in no `#if` block. The owner of -1 is
  the holoduke decoy's, `RECON: SECTOR.C:2879-2883`.
- The EXE: `EGS` is at 0x18850. 0x18924, `mov bx,[ebx+0x2258b2]`, reads `sprite[s_ow].picnum`;
  0x18990 and 0x1899c, `mov ecx,[ebx+0xf089b]` and `mov ebx,[ebx+0xf089f]`, read
  `hittype[s_ow].floorz` and `.ceilingz` (read by the coordinator too). The drafting agent
  stopped the emulator at 0x18924 with `ebx` of 0xffffffd4: once in `own/holo`, at tic 150;
  the word read is 22, and `animategoal[51]` and `[52]` are 0.
- The divergence at tic 151 is `hittype[19].picnum` alone, 22 in the EXE and 0 in the port
  (sprite 19 is the decoy); `floorz` and `ceilingz` are 0 on both sides, so the two reads of
  `hittype[-1]` are not what `own/holo` shows. Found from the raw state of the EXE (160
  tics) and a dump of the port's records, both deleted.

**Place 2: the guard in `operatesectors`, case 23** (`Game/src/sector.c`, lines 885 to 889,
under "Why would this ever be -1?", closed by "FIXME: CRASH HERE").

- The source, `RECON: SECTOR.C:864-882`, has no guard. When no effector 11 of the sector is
  idle the search ends with `i` of -1 and `j` of -1, and `l = sector[SECT].lotag&0x8000;`
  reads `sprite[-1].sectnum`. `l` is used under `if(j >= 0)` alone.
- The EXE: 0x5a39d, `movsx edx,word [eax+0x2258bc]`, reads `sprite[i].sectnum` and 0x5a3ad
  the `lotag` of that sector (read by the coordinator). With `i` of -1 the word is bytes 748
  and 749 of the palette, the value 17, a sector in range: nothing faults, and 0x5a3bb
  leaves before `l` is used (the drafting agent's reading).
- The guard gives what the EXE gives in every state: the loop leaves `i < 0` exactly when
  `j < 0`. What the change removes is a line that is not the source's.
- No line of the corpus reaches it with `i < 0`: 0 times in the 126 lines of 1.5 the drafting
  agent played with a counter. A swing door used while its effectors still move would.

**Place 3: `j < MAX_WEAPONS &&`** (`Game/src/sector.c`, `cheatkeys`, line 2740).

- `j` is `unsigned long` (`RECON: SECTOR.C:2409`) and `j = ( (sb_snum&(15<<8))>>8 ) - 1;`
  (2641) is 0xffffffff when no weapon key is down: 924 times in 115 lines of the corpus,
  and 12 to 14 never (the drafting agent's counter). The guard keeps `p->gotweapon[j]` from
  a read 4 GB away.
- The EXE, read by the coordinator: 0x5e8f2, `cmp byte [ecx+esi+0x371],0`, reads
  `gotweapon[j]` with a 32-bit address, which wraps to the byte before `gotweapon[]`;
  0x5e8fa, `je 0x5eaf3`, on a zero byte; 0x5e909, `je 0x5eaf3`, when `j` is the weapon held;
  0x5e90f and 0x5e912, `cmp ecx,0xb` and `ja 0x5eaf3`. Whatever the byte holds, a `j` above
  11 goes to 0x5eaf3, where the guard sends it. The guard is equal to the EXE and stays; the
  read is not made, since it decides nothing.
- The drafting agent stopped the emulator at 0x5e8f2 in `own/holo`: at tic 150 alone, `ecx`
  0xffffffff, the byte 0, next stop 0x5eaf3.

**Place 4: `sprite[j]` in `spawn`, case WATERDRIP** (`Game/src/game.c`, line 4426 at
`cbc0c84`, 4397 on `7caad98`).

- The source: `RECON: GAME.C:4166`, `if(j >= 0 && sprite[j].statnum == 10 ||
  sprite[j].statnum == 1)`. A sprite of the map comes with `j` of -1, and the second test
  reads `sprite[-1].statnum`; were it 1, the block would read `sprite[-1].pal`.
- The EXE, read by the coordinator: 0x1b12d and 0x1b130, `test ax,ax` and `jl 0x1b140`;
  0x1b148, `cmp word [edx+0x2258be],1`, the second test; 0x1b162, `cmp byte
  [eax+0x2258b5],1`, the `pal`. With `j` of -1 the word is bytes 750 and 751 of the palette,
  the value 10496: neither 10 nor 1, so the `else if(j == -1)` branch runs.
- The tree reads the high half of `globaly1` there. It is not 1 in the corpus; a change of
  the renderer could make it so.
- Reached 380 times in 40 lines of the corpus, each time with `j` of -1 (the counter).

**Place 5: `bossmove[]` read past its end.** Not this issue's. `dobonus` (`RECON:
GAME.C:9534` and `9579`; `Game/src/game.c` 9662 and 9707 on `7caad98`) reads `bossmove[t+2]`
with `t` up to 30 on an array of 30. `dobonus(0)` is called by `main` alone (`RECON:
GAME.C:8447`); the two other calls pass 1 (`GAME.C:2167`, `PREMAP.C:1017`), which jumps over
it (`GAME.C:9556`). It is the screen after the last level of the first episode, drawn in a
loop of its own: `domovethings()` does not run it. What lies after the array is the stack of
`dobonus`, not read. It is M5-13's, which gains a note.

**The change.**

- `Game/src/duke3d.h`, after the declaration of `animategoal`. The comment, word for word:
  "EXE 1.5 links palette[] directly before sprite[] (0x2255a4 + 768 = 0x2258a4) and
  animategoal[] directly before hittype[] (0xf0788 + 256 = 0xf0888). The DOS record of
  hittype[] has 71 bytes, so hittype[-1].floorz (offset 19) and .ceilingz (offset 23) are
  animategoal[51] and [52]." Under it: `HITTYPE_DOS_BYTES` 71; `HITTYPE_M1_FLOORZ` and
  `HITTYPE_M1_CEILINGZ`, the two entries of `animategoal`, their index computed from the
  sizes and the offsets 19 and 23; a function `sprite_m1` that returns a `spritetype` copied
  with `memcpy` from the last `sizeof(spritetype)` bytes of `palette`; `SPRITE_AT(n)`, which
  is `sprite_m1()` for an `n` of -1 and `sprite[n]` otherwise; four `_Static_assert` lines
  (`spritetype` 44 bytes, `palette` 768, `animategoal` 256, the `floorz` slot a whole entry).
- By value and not through a pointer: the drafting agent's form casts `palette + 724` to
  `spritetype *`, which C leaves undefined where the host does not align `palette` to 4
  bytes. In the build of this machine it is aligned (`nm`: 0xa94260), so the drafting
  agent's runs stand. Settled by the coordinator; the by-value form was run by the
  coordinator alone, as said below.
- `SPRITE_AT` knows -1 alone. No other negative index is known in these places.
- `Game/src/game.c`, `EGS`: `hittype[i].picnum = SPRITE_AT(s_ow).picnum;`, and
  `hittype[i].floorz = s_ow == -1 ? HITTYPE_M1_FLOORZ : hittype[s_ow].floorz;`, `ceilingz`
  likewise.
- `Game/src/game.c`, `spawn`, case WATERDRIP: the second `sprite[j].statnum` and the
  `sprite[j].pal` become `SPRITE_AT(j).statnum` and `SPRITE_AT(j).pal`; the first test, under
  `j >= 0`, stays.
- `Game/src/sector.c`, case 23: the guard and its two comments go; the line is `l =
  sector[SPRITE_AT(i).sectnum].lotag&0x8000;`.
- `Game/src/sector.c`, `cheatkeys`: a comment before the `else if(j < MAX_WEAPONS && ...`
  line, word for word: "j is 0xffffffff when no weapon key is down and 12 to 14 when bits 8
  to 11 of the input hold 13 to 15. EXE 1.5 0x5e8f2 reads gotweapon[j] with a 32-bit
  address; 0x5e8fa and 0x5e912 send j above 11 to 0x5eaf3, where this guard sends it too:
  the read decides nothing."
- `tests/corpus-status.txt`: `own/holo equal`.
- `tools/check/converge.json` and the allowlists as `converge.py` asks: in the spike the
  counts held (the guard's hunk of `sector.c` gives way to another). No other file.
- No new line over 100 columns: `style.py --check` against the base exits 0. The comments
  given word for word are broken where the author needs.
- This is the 1.5 layout. 1.4 and 1.3D have their own (M4, M8).

**The proof** (AGENTS.md section 5, a fix toward vanilla). Place 1: `own/holo` leaves the
EXE at tic 151 before and is `identical` after. Places 2 and 4 change no line of the corpus
and no demo can show them: the guard equals the EXE, and the host's value is neither 1 nor
10. Their proof is the `RECON:` lines above and, for what lies before `sprite[]`, which no
source decides, the EXE addresses with their disassembly in the pull request, those routines
and no more of the EXE. Place 3 is a comment.

**Measured.** By the drafting agent, GCC 16.2.1, other agents running:

- `port.py own/holo` on `cbc0c84`: `first divergence at tic 151: hit differ`, exit 1; on the
  spike `identical: 171 tics`, exit 0.
- The 126 lines of 1.5 played with the spike: each `identical`, `own/walk` (600 tics) and
  `own/crane` (572) among them.
- The command on `cbc0c84`, the build made: exit 1 in 6 seconds. On the spike: exit 0 in 168
  seconds, `identical: 171 tics`, `converge.py: the counts of tools/check/converge.json
  hold`, `100% tests passed out of 150`.
- `baseline.py --check cbc0c84`: exit 0.

By the coordinator, in a worktree of its own, GCC 16.2.1, load near 25:

- The command on `cbc0c84`: exit 1 in 76 seconds from an empty tree, `first divergence at
  tic 151: hit differ`. On the spike (`7a5adaf`, the pointer form): exit 0 in 263 seconds,
  `identical: 171 tics`, the `converge.py` line, `100% tests passed out of 150`.
- On the spike with `sprite_m1` by value and `.` for `->` at the four reads: exit 0 in 334
  seconds, the same three lines; `baseline.py --check cbc0c84` exit 0.
- `style.py --check cbc0c84` on the spike: exit 1, `Game/src/duke3d.h column 6 was 4` and
  `Game/src/sector.c column 30 was 27`. The two macro lines and the three comment lines of
  the spike are over 100 columns; the drafting agent did not run that check. With the index
  in a macro of its own and the comment on four lines: `style.py --check`, `converge.py
  --check` and `baseline.py --check` exit 0, `port.py own/holo` says `identical: 171 tics`,
  `ctest -L "own|unit"` passes 25 of 25. The whole command was not run again on that last
  form, which differs from the one before in line breaks and one macro name.
- Not run by the coordinator: the breaks, Clang, the cross build, a tree with M3-04 and
  without M3-05, and anything on `master`, where neither M3-03 nor M3-04 is merged. The
  numbers are made again on `master` before an author starts.

**Tested by the acceptance command**, each broken once by the drafting agent on the spike:

- `EGS` reads `sprite[s_ow].picnum` again: `port.py own/holo` exits 1, `first divergence at
  tic 151: hit differ`.
- The 44 bytes taken one byte higher in `palette`: the same.
- `HITTYPE_DOS_BYTES` 72: the build fails on the assertion of the `floorz` slot.
- The `own/holo` line of `tests/corpus-status.txt` put back to 151: `status.py --check`
  fails.
- The guard `j < MAX_WEAPONS &&` taken out: `port.py own/holo` exits 1, `equal for 151 tics,
  then lengths differ: 171 vs 151` (the port stops at tic 150).

**Not tested by it:**

- `floorz` and `ceilingz` of `EGS`: taken back to `hittype[s_ow]`, or the index 51 changed,
  `own/holo` stays `identical`; both entries are 0 there.
- Place 4, taken back to `sprite[j]`, and place 2, taken back to `sector[SECT]` with the
  guard out: every line the drafting agent played stays `identical`.
- The comment of place 3.
- That the 44 bytes are the same in every play: they are read from a file at start-up and
  three of them are then set to 0; `own/holo` alone was read in the emulator.
- 1.4 and 1.3D.

**Not here:** place 5. Any other read before an array in the simulation files: these five
places alone were looked at. The words of the CON script that are no script address (the
note below). A demo for place 2: it could change no trace.

Known since pull request 214 (M3-04) was merged as `adef182`, the coordinator's runs there,
2026-12-20, GCC 16.2.1, load near 30, the change made in a scratch tree and not pushed:

- Line numbers on `adef182`. `Game/src/game.c` is one line longer than on `7caad98` at these
  places: `EGS` 3484, 3497 and 3498; WATERDRIP in `spawn` 4398; `dobonus` (place 5) one
  line further too. `Game/src/sector.c`: 885 to 889 and 2740, as above. `own/holo 151` is
  line 122 of `tests/corpus-status.txt`.
- The command without the change: exit 1 in 47 seconds from an empty tree, `first divergence
  at tic 151: hit differ`.
- With the change in the last form of "By the coordinator" (`sprite_m1` by value, the index
  in a macro of its own, the comments broken under 100 columns): exit 0 in 257 seconds,
  `identical: 171 tics`, `converge.py: the counts of tools/check/converge.json hold`,
  `100% tests passed out of 163`, where the older runs have 150.
- On that tree `baseline.py --check adef182` and `style.py --check adef182` exit 0, and
  `converge.py Game/src/sector.c` prints `42 not allowed, 3 allowed`: `converge.json` and
  the allowlists do not change. The diff is four files: `duke3d.h` 21 lines more, `game.c`
  5 lines changed, `sector.c` 7 lines out and 5 in, one line of `tests/corpus-status.txt`.
- Still not run by the coordinator: the breaks, Clang, the cross build.
- Every run the pull request shows is made on its head or on its base, and names the commit.

Known since M3-09 was brought to standard, to be read when a play shows it: `script_read`
and `script_from_word` of M3-09 stop the program when a word that is no script address is
read as one. Two such words are known (M3-09, "Why addresses"): the counter of the pipe bomb
and the action word 2048 that the tree's `FIX_00093` sets to 0. Where a play of the EXE is
found to read through one, what it reads is this issue's kind of read. None is known in the
corpus, and this change does not look for one.

Settled after the author's report, before the review of pull request 221:

- "Tested by the acceptance command" said that the `own/holo` line put back to 151 fails
  `status.py --check`. It does not: `--check` plays nothing and exits 0. The part of the
  command that fails is its `ctest`, exit 8, at `trace_own/holo`: `status.py:
  tests/corpus-status.txt has own/holo 151`. That is what judges this break.
- `Game/src/duke3d.h` grows by 24 lines in the author's form and by 21 in the coordinator's:
  the lines of a comment and of a macro are broken where the author needs, and their
  number is no rule.
- The branch is two commits on `8f67fb2`; the line numbers of "Known since pull request 214"
  hold there.

Seen by its review (pull request 221, accepted at the first round, merged as `0fca494`),
2026-12-20, GCC 16.2.1 and Clang 23.1.7, load 27 to 50:

- The command on the head: exit 0 twice (306 and 344 seconds), `identical: 171 tics`, 163 of
  163; in two merged trees (255 and 282 seconds), 169 of 169; on the base exit 1 after 37
  seconds with `first divergence at tic 151: hit differ`. By the coordinator at `138074a`
  (`0fca494` and one commit in `docs/`): exit 0 in 274 seconds, 169 of 169.
- One trace of the port for each of the 126 lines of 1.5, from the base and from the head:
  125 are the same bytes; `own/holo` differs at tics 151 to 170, in `hit` alone, and on the
  head is the committed trace byte for byte.
- The five breaks fail as the issue says. The guard of `cheatkeys` taken out also fails
  `converge.py --check` (`Game/src/sector.c: 41 not allowed, committed 42`). `floorz` and
  `ceilingz` of `EGS` put back to `hittype[s_ow]`, which the issue lists as not tested:
  `identical: 171 tics`.
- Each instruction the text shows is the one the EXE has at that address, and each `RECON:`
  line says what the issue says of it, but one: `if(j >= 0)` is `SECTOR.C:882`, and the
  range of place 2 is corrected above from `864-880`.
- The words at offsets 14, 24 and 26 of the last 44 bytes of the palette are 22, 17 and
  10496 in the GRP of every version under `gamefiles`: `sector[17]` is in range with each.
- Left as it is, each with its owner: the comment of `cheatkeys` names two cases of `j`
  above 11, and the previous-weapon key leaves 0xffffffff too, with the detonator in hand
  or when the loop ends at `i == 10`; the guard sends it the same way (M3-16 completes the
  comment). `sprite_m1` declares `spritetype s;` and fills it whole with `memcpy`, where
  AGENTS.md section 8 says to zero-initialise first; no checker looks (M3-19, which changes
  `Game/src/duke3d.h`).
- Not run by it: an emulator; places 2 and 4 and the two reads of `hittype[-1]` by a play
  (no corpus line reaches them with another result); 1.4 and 1.3D.

## M3-08 CON compiler as the original

- Kind: fix
- Depends: M1-10
- Traces: unchanged: only name bytes and the cut of the CON text change, and the trace holds no name
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && python3 tools/trace/script.py 1.5 && python3 tools/trace/script.py 1.5 --oracle && ctest --test-dir build -L "unit|retail|replay|own" -j8 --no-tests=error --output-on-failure && python3 tools/trace/status.py --check'`
- Runs on: data

Goal: what the CON compiler leaves in memory after start-up is what the 1.5 EXE leaves, table by
table, and one command shows it. Measured on `5e2ec7e`, the tree differs from the EXE on Unix in
two ways and in nothing else: the volume, skill and level names keep the CR of the CON file's
line end, and the end of a CON file is cut one byte short. The old text of this issue named a
third, a `script[]` two words short after `gamestartup`; the measurement below finds none.

**What the tree has**, at `5e2ec7e`; `Game/src/gamedef.c` is the same file at `3655f9a`. Five
`PLATFORM_UNIX` branches in it, each the original line with a Unix line beside it. `converge.py`
reads `PLATFORM_UNIX` as undefined, so it sees the original line and never the departure. The
original opens the GRP and a CON file beside it as binary (`KEN: CACHE1D.C:256`, `:324`,
`O_BINARY`), so CR LF reaches the compiler whole. The sources decide all five: no EXE address
is cited and none is read for this issue.

| Tree, `Game/src/gamedef.c` | What it stores | The original |
|---|---|---|
| volume name, in `case 14` | `[i]`, the CR stays last | `[i-1]`; `2003: GAMEDEF.C:1135`, `RECON: GAMEDEF.C:7378` |
| skill name, in `case 15` | `[i]` | `[i-1]`; `2003: GAMEDEF.C:1158`, `RECON: GAMEDEF.C:7401` |
| level name, after the file name | `[i]` | `[i-1]`, an original line that ends the file name; `2003: GAMEDEF.C:1184`, `RECON: GAMEDEF.C:7427` |
| level name, at its end | `[i]` | `[i-1]`; `2003: GAMEDEF.C:1216`, `RECON: GAMEDEF.C:7459` |
| end of the text, in `loadefs` | `textptr[fs-1] = 0` | `textptr[fs-2] = 0`; `2003: GAMEDEF.C:1503`, `RECON: GAMEDEF.C:8874` |

The five tree lines stand at 1159, 1186, 1216, 1252 and 1575 of `Game/src/gamedef.c`.

**What the compile fills.** `tools/trace/scriptlib.py` holds the list; counts are those of 1.5.

| Table | Entries | Entry | Read per tic |
|---|---|---|---|
| `script` | the compiled words | 4 bytes | yes |
| `actorscrptr` | 6144 | 4 bytes, a pointer | yes |
| `actortype` | 6144 | 1 byte | yes |
| `volume_names` | 4 | 33 bytes | no |
| `skill_names` | 5 | 33 bytes | no |
| `level_names` | 44 | 33 bytes | no |
| `level_file_names` | 44 | 128 bytes | no |
| `partime`, `designertime` | 44 each | 4 bytes | no |
| `music_fn` | 44 | 13 bytes | no |
| `env_music_fn` | 4 | 13 bytes | no |
| `fta_quotes` | 192 | 64 bytes | no |
| `sounds` | 450 | 14 bytes | no |
| `soundps`, `soundpe`, `soundvo` | 450 each | 2 bytes | no |
| `soundm`, `soundpr` | 450 each | 1 byte | no |
| `betaname` | 1 | 80 bytes | no |
| `startup`: the 30 `gamestartup` values in the order of `case 60`, then `labelcnt` | 31 | 4 bytes | the values, yes |

Pointers in `script` and `actorscrptr` become word indexes by the rule of
`tools/trace/tracelib.py`: a value inside the table is `0x80000000` plus its word index. The
labels live in memory the game reuses after start-up (`sector[]`, `sprite[]`) and the CON text in
`hittype[]`; they are not compared.

**The tool, `tools/trace/script.py VERSION`.** Output word for word:

| Mode | Output | Exit |
|---|---|---|
| default: the port runs the first tic of its demo with `DN3D_SCRIPT=FILE`; each table is summed and held against `tests/script/1.5.txt` | `equal: 20 tables` | 0 |
| the same, a table differs | `differ: NAME`, one line each | 1 |
| the port wrote no file | `differ: no dump` | 1 |
| `--tail`: the port reads a copy of `GAME.CON` with ` 99` after its last line, in a temporary directory | `equal: 20 tables`, or the lines above | 0, 1 |
| `--oracle`: the EXE under the emulator, stopped at the `domovethings()` entry of tic 0 | the same lines | 0, 1 |
| `--oracle --write`: makes `tests/script/1.5.txt` from the EXE | `written: 20 tables` | 0 |
| `--diff`: the port against the EXE, entry by entry | `NAME ENTRIES DIFFER`, then `  NAME index I: KIND`, then `differ: N entries` | 0, 1 |
| 1.4 and 1.3d | `script.py: 1.4: the port does not play it` on stderr | 2 |
| bad version, `DN3D_GAMEFILES` unset, a file missing | `script.py: ...` on stderr | 2 |

`tests/script/1.5.txt` holds one CRC-32 per table of the canonical bytes, made by the oracle and
committed; it is 20 numbers, not game data. The port writes its dump from `script_dump()` in
`Game/src/script_dump.c`, called once at the top of `domovethings()`, silent unless
`DN3D_SCRIPT` is set. `tools/oracle/dostrace.py --script FILE` writes the EXE's dump from
`tools/oracle/addr/1.5.json`, which gains 40 variable addresses.

The dump, of the port and of the EXE alike, and the copy of `GAME.CON` that `--tail` makes are
game data. `script.py` writes them in a temporary directory of its own and removes it on every
way out, a signal included; no line it prints holds a byte of a table; no test, log or workflow
step keeps a dump. `--oracle` builds `build/boot.img` with `tools/oracle/mkboot.sh` when it is
missing, as `regen.sh` and `selftest.sh` do, and starts one emulator.

**The change, line by line.**

- `Game/src/gamedef.c`: the five branches become the original lines, each with a comment citing
  its source line. The comment of the third says it is an original bug that is kept.
- `Game/src/script_dump.c`, `script_dump.h`: new. `Game/src/game.c` gains one include and one
  line, `script_dump();`, before `trace_tic();` in `domovethings()`.
- `CMakeLists.txt`: the file joins the trace library; tests `script_1.5` and `script_1.5_tail`,
  label `retail`.
- `tools/trace/scriptlib.py`, `script.py`, `test_script.py` (27 unit tests, run by
  `trace_tools`); `tools/oracle/dostrace.py` and `addr/1.5.json`; `tests/script/1.5.txt`;
  `docs/trace-format.md`, section "Script dump".

**Measured**, on `5e2ec7e` and on the change (a local commit, never pushed), 2026-12-13.

- The port with the five lines as on the base, against the EXE, `script.py 1.5 --diff`: 52
  entries differ, all one kind, a byte 13 at the end of the entry: volume_names 4 of 4,
  skill_names 4 of 5, level_names 44 of 44. The other 17 tables are equal. With the change,
  `equal: 20 tables`; the EXE held against the file gives `equal: 20 tables` too (30 s a run).
- The EXE on two more demos: no table differs from the file.
- The cut at the end cannot be seen on the shipped CONs. `--tail` adds ` 99`: the EXE cuts it
  as `fs-2` does, and the port with `fs-1` stops with an error and writes no dump.
- The acceptance command on the change exits 0 in 201, 194 and 162 s (three runs). On `5e2ec7e`
  it exits 2 at once: `tools/trace/script.py` is not there. The command then had neither the
  `--oracle` part nor the label `own`.
- With only the five lines as on the base: `script.py 1.5` prints `differ: volume_names`,
  `differ: skill_names`, `differ: level_names`, exit 1.
- The port's trace of each of the 123 1.5 corpus lines is equal from `5e2ec7e` and from
  the change. `ctest -L "unit|retail|replay"`: 147 of 147 pass. `status.py --check`: exit 0.
  `ctest -L selfframes`: 3 of 3 pass.
- `covered.py 5e2ec7e HEAD`: exit 0, 127 s; `gamedef.c` 1422 of 1866 lines.
- `converge.py --check`, `style.py --check 5e2ec7e`, `baseline.py --check 5e2ec7e`,
  `licences.py`, `layers.py`, `tools/backlog/check.py`: exit 0. Warnings: `gamedef.c` 137 before
  and after, `game.c` 390 before and after, `script_dump.c` 0. The longest function of
  `gamedef.c` goes from 1042 to 1030 lines.

**Tested by the acceptance command.**

- Any byte of the 20 tables of the port that differs from the EXE's: `script.py 1.5` and the test
  `script_1.5`.
- The CR at the end of a volume name, of a skill name and of a level name: each of the three
  lines put back to `[i]` gives its `differ:` line.
- The cut at the end of the text: `fs-1` is seen by the test `script_1.5_tail` alone.
- The reference file against the EXE, `script.py 1.5 --oracle`: a digit of
  `tests/script/1.5.txt` changed, or an address of `addr/1.5.json` moved: 4 bytes in `gc`,
  `max_ammo_amount` or `labelcnt` give `differ: startup`, 1 byte in `soundm` gives
  `differ: soundm`; 4 bytes in `level_names` or `actorscrptr` give `differ:` and the table's
  name (the author's runs).
- The tool's rules: the two bounds of the pointer rule and a section left out of the
  comparison, by its unit tests in `trace_tools`; the shift, the flag bit and `actorscrptr`
  left as pointers, by `script.py 1.5`.
- The traces: the replays, `own/walk` and `status.py --check`.

**Not tested by it.** The write after the file name of a level (the third line of the table):
put back to `[i]` it gives `equal: 20 tables`, since the write at the end of the name covers
it on the shipped CON files; it is the original's line and is kept as its text. `betaname` is
all zeros in both dumps (the drafting agent's note): an address or a section that reads other
zero bytes in its place compares equal. The 1.4 and 1.3D compiles. CON files other than the 1.5
install's.

**Not here.** 1.4 and 1.3D: the port plays neither. Pointer width (M3-09). The labels.

**Decided by the coordinator.**

- `Depends: M1-10` stands: the oracle tools this builds on are all in the tree.
- `tests/script/1.5.txt` is committed: 20 checksums are not game data (row 11 of
  `docs/backlog/SKEPTIC.md`).
- `script_dump()` is called from `domovethings()` and not from `trace_tic()`: `test_trace`
  links `trace.c` alone and defines the globals it reads, and a call from `trace_tic` would
  make it define those of the 20 tables too.
- `script.py 1.5 --oracle` is a part of the acceptance command: the reference file is the
  EXE's only while a run against the EXE says so. It costs one emulator and about 30 seconds.
- The kind is `fix` with traces unchanged: rows 3 and 10 of `docs/backlog/SKEPTIC.md` reach it
  ("Limits" there). The failing state is the tool on the tree with `gamedef.c` as the base
  has it: the pull request shows that run (three `differ:` lines, exit 1; with `--tail`,
  `differ: no dump`, exit 1).
- The comments of the five lines cite the source line (`2003:` or `RECON:`; the table above
  has both) and no EXE address.
- The oracle needs the address each table has in the EXE, and no source gives a link address:
  the drafting agent read the 40 in the 1.5 EXE, each as the operand of an instruction that
  writes the table, and wrote them into `addr/1.5.json` and into a table of the section
  "Script dump" of `docs/trace-format.md`, beside the `RECON:` lines that declare and write
  each. The author is handed both texts and checks each address at its instruction before
  committing it. They are claims of the pull request (row 13), and a moved address is one of
  the things `--oracle` tests.
- The port's `MAXTILES` is 9216 and `RECON: BUILD.H:10` has 6144; the dump writes the EXE's
  6144 entries of `actorscrptr` and of `actortype`. The difference is M3-20's, where it is
  noted.
- M3-10 (on its way) removes lines 1607 to 1666 of `gamedef.c` and changes `game.c` and
  `CMakeLists.txt`; M3-01 changes `game.c` and `CMakeLists.txt`. Whichever lands later merges
  `master`.
- `tools/trace/port.py` changed with M3-02 after the spike was made: `run_port` takes the
  bytes of a made demo (`made`, `None` here) before the number of tics.

**By the coordinator**, 2026-12-13, GCC 16.2.1, `nice -n 19`, with the game files, on the spike
merged with `3655f9a` (never pushed; conflicts in `CMakeLists.txt` and `dostrace.py`, each side
adding lines, and the call of `run_port` given its new argument).

- The acceptance command as it stands above, `build/boot.img` being there: exit 0 in 197
  seconds: `equal: 20 tables` from the port, `equal: 20 tables` from the EXE, `100% tests
  passed out of 148`, `status.py --check` silent.
- With `Game/src/gamedef.c` as `3655f9a` has it and the rest of the spike: `script.py 1.5`
  prints `differ: volume_names`, `differ: skill_names`, `differ: level_names` and exits 1;
  `script.py 1.5 --tail` prints `differ: no dump` and exits 1. Put back, both print
  `equal: 20 tables` and exit 0.
- On the merge, before `run_port` was adapted: `layers.py` no finding in 102 files,
  `converge.py --check` the counts hold, `style.py --check 3655f9a` and `baseline.py --check
  3655f9a` not worse, `licences.py` no finding in 341 files.
- Sources read: `RECON: GAMEDEF.C:7378`, `7401`, `7427`, `7459` and `8874`,
  `2003: GAMEDEF.C:1135`, `1158`, `1184`, `1216` and `1503`, `KEN: CACHE1D.C:256` and `324` say
  what the table and the sentence above it say.
- Not run by the coordinator: `covered.py`, the breaks, `--oracle --write`, `--diff`.

Settled from what its author raised (pull request 199):

- `--diff` with no entry that differs ends with `differ: 0 entries` and exits 0: the table
  above gives that last line for both exit statuses, and the author kept to its letter.
- `script.py` takes `--exe PATH`, as `port.py` and `status.py` do, and the two CTest tests give
  it the `duke3d` of their build directory. The table of modes did not name it.
- A dump that is cut short or is no dump of this form counts as none: `differ: no dump`,
  exit 1. A failed run of the emulator exits 2.
- The kind that `--diff` prints is a phrase of the tool and no number of a byte: a line it
  prints holds no byte of a table. The tool has two for a name: `a CR where the EXE ends the
  text`, which the 52 entries of `585ccd5` say, and `the text ends where the EXE has a CR`.
- `--tail` has no oracle side: that the EXE compiles the CON file with ` 99` after its end to
  the same tables was seen by the drafting agent alone and not made again. The cut of two
  bytes rests on `RECON: GAMEDEF.C:8874` and `2003: GAMEDEF.C:1503`; the test `script_1.5_tail`
  holds the port to the tables of the unchanged file.
- The addresses: the author read the instruction of each of the 40 in the EXE and each
  `RECON:` line of the drafting agent's table. One was wrong there: the jump table of
  `gamestartup` is at 0x396e4, not 0x39520; its 30 entries were checked against the cases in
  order. The row of `level_names` gained `RECON: GAMEDEF.C:7427`.
- The corpus has 124 lines of 1.5 since M3-02 (`own/walk`), not the 123 of "Measured".
- The author's numbers on `d01f208`, to be compared with the review's: the command exits 0 in
  290 seconds from a tree whose `build/` held `build/refs/` alone (it made `build/boot.img`)
  and in 228 on what that left: `equal: 20 tables` twice and `100% tests passed out of 148`
  each time. On `585ccd5`, the tool and the dump with `gamedef.c` as the base has it:
  `script.py 1.5` prints the three `differ:` lines and exits 1, `--tail` prints
  `differ: no dump` and exits 1, `--diff` ends with `differ: 52 entries` and exits 1,
  `--oracle` prints `equal: 20 tables`. The 124 traces of the port are the same bytes from
  base and head. Its breaks: each killed, but for the write after the file name of a level, as
  "Not tested by it" says.

Seen by its review, left as it is (pull request 199, accepted, merged as `d75a7e1`):

- No row. The command exits 0 in 360 seconds from a tree whose `build/` held `build/refs/`
  alone, in 263 on what that left and in 231 in the merged tree: `equal: 20 tables` twice and
  `100% tests passed out of 148` each time; on the base it stops at its third part, exit 2.
  One trace of the port for each of the 124 lines of 1.5, on base and on head: the same
  bytes. The 22 instructions of the table of `docs/trace-format.md` and the 30 entries of the
  jump table read in the EXE, the five lines read in both sources. The last byte of each of
  the 20 tables changed in turn, and each other listed thing broken once: each killed.
  `sh tools/oracle/selftest.sh` exits 0 through the changed `dostrace.py`; the other 131
  lines of the corpus were not made again through it. By the coordinator on `d75a7e1`, on a
  kept build: exit 0 in 335 seconds, the same three lines.
- A hang-up to the process group while `script.py 1.5 --oracle` runs the emulator (a terminal
  that closes): `script.py` exits 1 and removes its own directory; `dostrace.py`, which sets
  a handler for TERM alone, dies of the signal and leaves its `dn3d-oracle-*` in `TMPDIR`, 713
  MB of the install. M11-12 has it.
- The two bounds of the pointer rule are held by the unit tests in `scriptlib.canon`. The
  port has the same two in `script_word` of `script_dump.c`, and no part of the command sees
  either: `v > base` and `v <= end` each still give `equal: 20 tables`. So does `called = 1;`
  removed. M3-09, which stores no pointer in a word, has the function next.
- In `script_dump.c` the comment "The tables written as they are: the port's arrays have the
  EXE's sizes." stands above 16 equalities and one `>=`, for `actortype`: the port's has 9216
  entries and is written cut to 6144. It is true of the 16.
- `docs/trace-format.md` gives `max_ammo_amount` "from 0x15e328 (0x3aff4 and 0x3afe2)" under
  "each the operand of the store of its case": the two displacements are 0x15e2f0, indexed by
  the case number, and 0x15e354; 0x15e328 is the base both give. The address of `betaname`
  rests on the disassembly alone: the table is zeros.
- `status.py --check` reads the form of `tests/corpus-status.txt`: a tic changed in it (1665
  to 1666) passes it, and the replay test of that line fails. A line removed fails it.
- Read, not run: `script.py` leaves the standard error of `mkboot.sh` as it is, so a failing
  `mkboot.sh` gives its own lines before `script.py: tools/oracle/mkboot.sh ...: exit N`.
- Four table lines the change adds to `docs/trace-format.md` are over 100 columns, as older
  lines of that document are.

## M3-09 CON words hold script addresses on the EXE's link base

- Kind: refactor
- Depends: M1-13, M3-08
- Traces: unchanged: the trace writes a script address as its word index, on both sides
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -R "^script_word$" --no-tests=error --output-on-failure && ctest --test-dir build -L "unit|retail|replay|own" -j8 --no-tests=error --output-on-failure && python3 tools/trace/script.py 1.5 && sh tools/check/fetch_refs.sh && python3 tools/check/converge.py --check && python3 tools/check/covered.py origin/master HEAD'`
- Runs on: data

Goal: the 32-bit words of `script[]`, `labelcode[]` and `hittype[].temp_data` that hold a
script address hold a number that does not depend on where the host put the program: the link
address of `script[]` in the 1.5 EXE plus 4 times the word index. Today they hold the low half
of a host pointer, which is the whole pointer only because the program is linked with
`-no-pie`. The old text of this issue asked for word indexes and for `-no-pie` to go. Neither
is done here: "Why addresses" and "Not here" say why.

**What the tree has**, at `bd95553` (no pull request merged since changes `Game/src/`). Seven
stores of a host pointer into a 32-bit word, and the words read back through a cast.

Table A, the stores, all in `Game/src/gamedef.c`:

| Function | Line | Stores | Source |
|---|---|---|---|
| `parsecommand`, `state` | 487 | `labelcode[labelcnt]` | `RECON: GAMEDEF.C:5281` |
| `parsecommand`, `move`, `ai`, `action` | 632, 790, 844 | `labelcode[labelcnt++]` | `RECON: GAMEDEF.C:5494, 5649, 5707` |
| `parsecommand`, `else` | 1021 | `*tempscrptr` | `RECON: GAMEDEF.C:5965` |
| `parsecommand`, the `if` family | 1102 | `*tempscrptr` | `RECON: GAMEDEF.C:7321` |
| `loadefs` | 1581 | `*script`, the end of the script | `RECON: GAMEDEF.C:8889`, `EXE 1.5 0x3b2f5` |

Table B, the reads. Each casts a word, or a word plus a number of bytes, to a pointer:

| Function | Reads | Source | Kind |
|---|---|---|---|
| `alterang`, `move` | `g_t[1]`, and 4 bytes on | `RECON: GAMEDEF.C:9073-9080, 9207-9210` | value at a byte address |
| `parseifelse` | `*(insptr+1)` | `RECON: GAMEDEF.C:9347` | jump |
| `parse`, `ai` | `g_t[5]`, `+4`, `+8` | `RECON: GAMEDEF.C:9534-9536` | value at a byte address |
| `parse`, `else` and `state` | `*(insptr+1)` | `RECON: GAMEDEF.C:9563, 9922` | jump |
| `execute` | `g_t[4]+16`, `+12`, `+4` | `RECON: GAMEDEF.C:11338-11344` | value at a byte address |
| `animatesprites` of `Game/src/game.c` | `t4+8`, `t4` | `RECON: GAME.C:5643, 5691` | value at a byte address |

`Game/src/menues.c` tells an address from a number by a range test on `&script[0]` when it
saves and loads a game: ten lines, `RECON: MENUES.C:409, 438, 736, 739, 751, 775, 777, 782,
787, 800`. `Game/src/trace.c` (`encode_script`) and `Game/src/script_dump.c` (`script_word`)
turn the host's words into word indexes for the trace and for the dump of M3-08.

**Why addresses and not indexes.** The source computes with byte addresses: `g_t[4]+16`,
`g_t[5]+8`, `t4+8`, and the range test of the savegame code. A word that holds an address on
a fixed base keeps each of those expressions as the source has it; a word index would change
them all. It also keeps apart what the EXE keeps apart: a word that is no script address
stays a number that `script_read` can refuse by name. Two such words are known. `t[4]++` of
the pipe bomb (`RECON: ACTORS.C:4208`) counts in the word that `execute` and `animatesprites`
read as an action address for a sprite they reach. The tree's `FIX_00093` in `parse`
(`Game/src/gamedef.c`, the `action` case) sets an action word of 2048 to 0, with a comment
that the CON code of 1.3 and 1.4 gives that number where an address belongs; it is another
port's change, M3-17 removes it, and it stays here. Whether the 1.5 EXE reads through such a
word in any play was not measured; no line of the corpus does in the simulation (the trace
tests pass with a `script_read` that stops there).

**The base.** `SCRIPT_BASE` is `0x13f0e8`: the address `script[]` has in the 1.5 EXE as it
is linked. `EXE 1.5 0x3b2f5` is `mov dword ptr [0x13f0e8], eax`, the store of `*script`
(`RECON: GAMEDEF.C:8889`), and `tools/oracle/addr/1.5.json` has the same number as `script`.
The EXE in memory holds more: DOS/4GW loads the data of the program at an offset that
`find_game` of `tools/oracle/dostrace.py` finds for each run (0x1ce000 in the one log of the
oracle the coordinator kept), so the word of the DOS machine is this base plus that offset
plus 4 times the index. No number is "the" EXE's: the offset is the DOS machine's. The link
address is the one the EXE file itself gives and every citation of this project uses. What
the choice can change: which numbers that are no addresses fall in the range and are taken
for addresses, by the savegame code (a flag and an offset in the file where the EXE of
another offset writes the number; the program that wrote the file gets the same word back
when it loads it) and by the rule of the trace (the two sides then differ, and `script.py`
says so for the script). No constant of the CON files that test compiles is in either range:
it prints `equal: 20 tables`.

**Design.** New names, in `Game/src/script_word.h` and `Game/src/script_word.c`, new code
(SPDX line of code linked into the game, the flags of new files):

- `SCRIPT_BASE`: that address, with a comment that cites `EXE 1.5 0x3b2f5` and says it is the
  link address.
- `script_to_word(p)`: the word of a pointer into `script[]` or one word past its end:
  `SCRIPT_BASE + 4 * (p - script)`. No check: the EXE has none.
- `script_read(word)`: the 32-bit value at that byte address, little-endian, at any byte
  offset, by `memcpy`. It asserts that the four bytes lie inside `script[]`.
- `script_from_word(word)`: the pointer, for a jump only. It asserts that the word is in the
  range and a multiple of 4.
- `script_canon(v)`: the rule of `docs/trace-format.md` and `tools/trace/tracelib.py`: a `v`
  with `SCRIPT_BASE <= v < SCRIPT_BASE + 4 * MAXSCRIPTSIZE` becomes `0x80000000` or-ed with
  `(v - SCRIPT_BASE) >> 2`; any other stays. It replaces the host rule of `encode_script`.

A read outside `script[]`: the EXE reads its own or DOS's memory there and carries on. The
port cannot give those bytes, so `script_read` and `script_from_word` stop the program with
the line of the project's `assert`. The tree of today reads host memory at that number or
ends at a segmentation fault. The comment of each function says so in those terms and
claims no more. What the EXE reads there, where a play is found to reach it, is M3-07's.

`scriptptr`, `insptr`, `parsing_actor` and `actorscrptr[]` stay host pointers: they are not
words that a trace, a dump or `script[]` holds.

**The change**, file by file:

- `Game/src/gamedef.c`: the seven stores of Table A through `script_to_word`; the reads of
  Table B through `script_read`, with `moveptr` of `alterang` and `move` a 32-bit word and
  the word after it read at `moveptr+4`; the three jumps through `script_from_word`. Each
  expression keeps the shape of the source: `script_read(g_t[4]+16)` for
  `*(long *)(g_t[4]+16)`. `FIX_00093` stays as it is.
- `Game/src/game.c`: the two reads of `animatesprites`.
- `Game/src/menues.c`: in the ten lines named above `SCRIPT_BASE` stands for
  `(int32_t)&script[0]` and `SCRIPT_BASE + 4 * MAXSCRIPTSIZE` for
  `(int32_t)(&script[MAXSCRIPTSIZE])`; nothing else of them changes. The lines of
  `actorscrptr[]` and `animateptr[]` stay.
- `Game/src/trace.c`: `encode_script` calls `script_canon`; its own constant and bounds go.
- `Game/src/script_dump.c` and `.h`: the dump holds the words as they are, its header is
  `SCRIPT_BASE`, and the word of an actor without code is 0. `script_word` goes. The comment
  above the size checks no longer says the port's arrays have the EXE's sizes: `actortype`
  has 9216 entries against 6144.
- `tools/trace/script.py`, `scriptlib.py`, `test_script.py`: the port's dump is read with the
  address `script` of `tools/oracle/addr/1.5.json`; a dump with another header counts as
  none (`differ: no dump`, exit 1). The form "header 0, words already indexes" goes.
- `docs/trace-format.md`: the paragraph on the dump says what the port now writes. Its
  sentence that a CON constant in the range of one side's addresses makes the two sides
  differ stays true and stays: the ranges of the two sides are not the same (see "The base").
- `CMakeLists.txt`: `script_word.c` joins the library `trace`. `tests/unit/test_script_word.c`
  with seven tests of label `unit`: `script_word` (the values: words of `script[0]`,
  `script[7]` and the end; pointers back; reads at a word, at 16 bytes on, at 1 and 3 bytes
  off a word, of the first and the last word; `script_canon` at each side of each bound, of 0
  and of a number), and six that pass when the assertion's line is printed:
  `script_word_low`, `_high`, `_zero` and `_odd` for `script_from_word`,
  `script_word_read_low` and `_read_high` for `script_read`. One more test of label `unit`,
  `ptrcast_con`: the compiler of the build on `Game/src/gamedef.c` and `Game/src/game.c` with
  `-fsyntax-only -Werror=pointer-to-int-cast -Werror=int-to-pointer-cast` and the
  definitions and include directories the build gives those files.
- `tools/check/allowlist/gamedef.c.txt`: the lines of reason `pointer` the new hunks need,
  each citing its `RECON:` lines of Table A or B; `tools/check/converge.json`:
  `"Game/src/gamedef.c"` by `converge.py --count` (the drafting agent's change: 12 lines, and
  77 to 76).
- No other file. `-no-pie` stays, with its comment corrected: the CON words no longer need
  it; the renderer and SE 21 do (M5-15, M3-22).

The eight new tests run in every build directory: `build`, `build-clang`, and the cross
build of M2-20, where `ctest -L unit` runs them under Wine. They pass in all three; the pull
request gives the three counts.

**Measured by the drafting agent**, 2026-12-13, on `bd95553` and on its change (a local
commit, never pushed), GCC 16.2.1:

- Casts between a pointer and an integer of another size, by `gcc -std=c17 -fsyntax-only
  -Wpointer-to-int-cast -Wint-to-pointer-cast` on each file of `Game/src` and `Engine/src`,
  counting the warnings `of different size`: 99 before and 67 after; `gamedef.c` 19 to 0,
  `game.c` 2 to 0, `menues.c` 29 to 18.
- The port's traces of the 124 lines of 1.5 in `tests/corpus.txt`, played from `bd95553` and
  from the change: the same bytes.
- `covered.py bd95553 HEAD` exits 0 (`gamedef.c`: 1493 of 1875 lines run).
  `baseline.py --check`: `gamedef.c` 137 to 118 warnings, `game.c` 390 to 388, `menues.c`
  250 to 239.
- In `build-clang`, `ctest -L "unit|retail|replay|own|selfframes"`: 158 of 159;
  `frames_1.5/demo1` fails there; M3-01 has one of the three tests of label `selfframes`
  failing in `build-clang`.
- With `-no-pie` taken out of a copy of the change: a segmentation fault at start in
  `clearbufbyte`, called by `initfastcolorlookup`; 129 of 159 tests fail.

**By the coordinator**, 2026-12-13, GCC 16.2.1, `nice -n 19`, with the game files, other agents
running. The drafting agent's change applied to `3af44c3` (the code of `fa00aa0`), not
pushed:

- Without the change, on a build already made, the command exits 8 in 3 seconds at its
  third part: `No tests were found!!!`.
- With it the command exits 0 in 626 seconds and in 679 on what that left:
  `100% tests passed out of 1`, `100% tests passed out of 157`, the eight new tests among
  them, `equal: 20 tables`, `converge.py: the counts of tools/check/converge.json hold`, and
  the table of `covered.py` with no line under it (`Game/src/gamedef.c: 1493 of 1875 lines`,
  `Game/src/game.c: 2248 of 5686 lines`).
- `baseline.py --check` and `style.py --check` against `3af44c3`, `licences.py`, `layers.py`
  and `status.py --check` exit 0; `ctest -L selfframes` passes 3 of 3 in `build`.
- The cross build of M2-20 up to its `ctest -L unit`: exit 0, 27 of 27, the eight new tests
  among them, `ptrcast_con` run by the cross compiler.
- `EXE 1.5 0x3b2f5`, read in the EXE: `mov dword ptr [0x13f0e8], eax`.
- Not run by the coordinator on this change: `build-clang`, and the breaks below.
- Pull requests 200 (M3-10) and 204 (M3-03) are open. The first adds tests of label `unit`
  and `retail`, the second two of label `own`: the 157 grows by theirs when they land.

**Tested by the acceptance command.** Broken one at a time by the drafting agent on its
change, each judged by a short set and not by the whole command (`script.py 1.5`,
`converge.py --check`, the tests `script_word*`, `ptrcast_con`, `script_1.5*`,
`trace_1.5/demo1` to `demo3`, `trace_own/walk`); each failed it:

- A store of Table A put back as the host cast it was: `ptrcast_con` fails, and
  `script.py 1.5`.
- A read of Table B put back as the cast it was: `ptrcast_con` fails.
- `encode_script` of `trace.c` with the tree's old rule: the trace tests fail.
- `script_canon`: its lower bound made `>`, its upper bound made `<=`: `script_word` fails.
- `script_read`: its lower bound left out fails `script_word_read_low`, its upper bound left
  out fails `script_word_read_high`.
- `script_from_word`: the lower bound, the upper bound, the test of the multiple of 4, each
  left out: `script_word_low` and `script_word_zero`, `script_word_high`, `script_word_odd`.
- `SCRIPT_BASE` made `0x13f0ec`: `script.py 1.5` prints `differ: no dump`.
- The dump: an actor without code written as a word of `SCRIPT_BASE`; a header of 0:
  `script.py 1.5` fails.
- A line of reason `pointer` taken out of the allowlist: `converge.py --check` fails.

**Not tested by it:** the ten lines of `menues.c`. Put back to `(int32_t)&script[0]` the
command still passes: no test saves or loads a game. M6-02 and M6-03 hold them against the
EXE's savegames; the pull request names them as changed lines no test runs. The words under
another compiler than GCC: the command builds `build` alone, and the review runs the tests
in `build-clang` (SKEPTIC.md step 4). The frames. What `script_read` does to a play that
reads outside `script[]`: none is known in the corpus.

**Not here:**

- `-no-pie`. The renderer keeps pointers in 32 bits (`FP_OFF` and the casts of
  `Engine/src/engine.c`) and so does SE 21 of `Game/src/actors.c`: M5-15 and M3-22. The
  sentence of M1-05 that this issue removes `-no-pie` is M5-15's now.
- The words of `actorscrptr[]` and `animateptr[]` in a savegame (M6-02).
- The bases of 1.4 and 1.3D: `tools/oracle/addr/1.4.json` and `1.3d.json` give `script` as
  `0x13d128` and `0x106300`. The base changes no play and no trace, each side turning its
  own addresses into indexes; it shows in a savegame of a CON file with a number in the
  range. M6-04 has the note for 1.4; no issue has 1.3D savegames yet.
- `FIX_00093` (M3-17).

**Decided by the coordinator:**

- Addresses on the link base, not indexes and not the address of one DOS run: "Why addresses"
  and "The base".
- A read outside `script[]` stops the program. It is no assertion in original code that
  states more than the EXE guarantees (AGENTS.md section 7) made worse: the tree of today has
  no defined result there either, and the stop names the word.
- `ptrcast_con` is wanted: the trace tests and `covered.py` see the lines a demo runs and
  no other, and `converge.py` holds `gamedef.c` and not `game.c`.
- The reason `pointer` of the allowlist is the "64-bit pointer storage" of AGENTS.md section
  5: `REASONS` of `tools/check/converge.py` has that word.
- The ten lines of `menues.c` change here although no test runs them: left as they are they
  would compare the new words with host addresses, flag none, and write a file that is not
  the EXE's form.

Known since pull request 200 (M3-10) was merged as `c4e0999`, 2026-12-13, read by the
coordinator in `git diff bd95553 c4e0999`:

- That pull request changed `Game/src/gamedef.c` in `loadefs` alone and left
  `Game/src/game.c` 90 lines shorter. The store of `loadefs` in Table A is line 1580 now;
  the six other lines of Table A are where they were. `animatesprites` starts 29 lines
  higher. `menues.c`, `trace.c` and `script_dump.c` did not change. The functions and the
  texts of the tables hold; the line numbers of `game.c` are those of `bd95553`.
- The drafting agent's change merges into `c4e0999` without a conflict (`git merge-tree`). It
  was not built or run there by anyone: the measurements above are of `bd95553` and of
  `3af44c3`.
- The counts of tests grow by the tests that pull request added, as "By the coordinator"
  says.

Settled from what its author raised (pull request 208, head `e0dc7d7`):

- Four commits, the last a merge of `b7c39a1` (pull requests 200 and 203). 16 files, those
  this text lists (`git diff --stat` against `origin/master`, the coordinator's run); the
  branch merges into `79c3dbb` (`git merge-tree`).
- `gamedef.c`, `game.c` and `menues.c` each gain a line `#include "script_word.h"`. This
  text did not name it; the calls need the declaration, and it is part of the change.
- The second count of tests is 161 where this text says 157: pull request 200 added four,
  as "By the coordinator" said it would. The seven tests of `tests/unit/test_script_word.c`
  and `ptrcast_con` are the eight new ones.
- 12 lines of reason `pointer` on the allowlist and the count of `gamedef.c` from 77 to 76,
  as in the drafting agent's change. One line serves three stores: the hunk has the same
  text at three stores of `labelcode` (the author's reading). Four hunks the change touches
  stay off the allowlist and in the count, since each also holds another departure of the
  tree: the store of `loadefs`, the declaration of `move`, the two stores through
  `tempscrptr`. They are M3-17's.
- `docs/trace-format.md`: the paragraph on the dump changed. The one on `temp_data` in a
  trace did not, and stays true: `encode_script` gives the same numbers through
  `script_canon`.
- "A store of Table A put back": the author saw `ptrcast_con` fail and `script.py 1.5`
  print `differ: script`, exit 1. `differ: no dump` is what a wrong header gives.
- The six tests of an assertion hold, in `CMakeLists.txt`, the line number of their
  assertion in `script_word.c`, as `types_assert` holds one of `test_types.c`, and compare
  without the end of the line, which is CR LF under Wine. A change that moves those lines
  fails the tests until the numbers follow.
- The count of casts of "Measured by the drafting agent": the author's try printed 0 for
  `menues.c` and was left. The coordinator's count on `e0dc7d7`, each file of `Game/src`
  and `Engine/src` with its options of `build/compile_commands.json` and
  `-Wpointer-to-int-cast -Wint-to-pointer-cast -fsyntax-only`, the lines `of different
  size`: 67; `gamedef.c` and `game.c` none, `menues.c` 18, `actors.c` 6, and 43 in four
  files of `Engine/src`. As that paragraph says.
- The author's numbers on `e0dc7d7`. The command exits 0 in 498 seconds from no `build/`
  and in 543 on what that left: 1 of 1, 161 of 161, `equal: 20 tables`, the `converge.py`
  line, the table of `covered.py` with no line under it (`gamedef.c` 1487 of 1849 lines,
  `game.c` 2221 of 5586). Before, on `6f29cb9` and on `b7c39a1`: exit 8 in 32 seconds, `No
  tests were found!!!`. In `build-clang`, `-L "unit|retail|replay|own"`: 161 of 161. The
  cross build, `ctest -L unit` under Wine: 29 of 29. `ctest -L selfframes` in `build`: 3 of
  3; in `build-clang` that label was not run. `baseline.py --check b7c39a1` exit 0
  (`gamedef.c` 130 to 111 warnings, `game.c` 341 to 339, `menues.c` 183 to 172);
  `style.py --check b7c39a1`, `licences.py`, `layers.py` and `status.py --check` exit 0. The
  port's traces of the 124 lines of 1.5 from `b7c39a1` and from `e0dc7d7`: the same bytes,
  by a script of the author's. The breaks of "Tested by the acceptance command", each alone
  on `e0dc7d7`: each fails in the part named there.

Seen by its review, left as it is (pull request 208, accepted on the first round, merged as
`5ac2f9e`):

- The comment of `SCRIPT_INDEX` in `Game/src/script_word.c` says "a script address in a trace
  or a dump is this or-ed with its word index". That is the canonical form of
  `docs/trace-format.md`; the file the port writes holds addresses on `SCRIPT_BASE` since
  this change, and `scriptlib.canon` in Python turns them. Read as the document reads, the
  sentence holds. M3-17, the next change of that code, puts the words "canonical form" there.
- `docs/trace-format.md` keeps "the address `script[]` has in the memory read" for the second
  word of a dump's header; for the port that is the link address, as the new sentence two
  lines on says.
- The count of `gamedef.c` falls from 77 to 76 because two hunks of `loadefs` became one,
  not because a departure went, as "Settled" has it.
- Three lines over 100 columns went into older files: `menues.c:651`, which is the source's
  line, and two lines of the allowlist.
- The older comment of another port above `if(t4>10000)` in `game.c` ("ok for w32. Doesn't
  work for other plateform") stays. With addresses on `SCRIPT_BASE` the test holds on every
  host; M5-11 and M3-17 have that code.
- An assertion of `script_word.c` blanked keeps the line numbers and fails its own test
  alone; the line deleted fails every assertion test after it by its number, as "Settled"
  says of a moved line.
- The numbers of the casts (99 and 67) are counted with each file's line of
  `build/compile_commands.json`, `-fsyntax-only -Wpointer-to-int-cast -Wint-to-pointer-cast`;
  this text did not say how. The review counted the same.
- While CMake makes the Wine prefix of the cross build, Wine prints `Unhandled page fault on
  read access` once; the configure goes on and the 29 tests pass. Not this change's.
- The review's numbers: the command on `e0dc7d7`, exit 0 in 591 and 549 seconds; on the
  base, exit 8 in 49 seconds; in the merged tree of `d18054b`, exit 0 in 508 seconds, 163 of
  163. `build-clang`: 163 of 164 with `selfframes`, `frames_1.5/demo1` failing on the base
  too. The cross build: 29 of 29. The port's traces of the 124 lines of 1.5 from base and
  head: the same bytes, by a script of the review's. The breaks a to o of its list: each
  fails. The review stopped on a usage limit on 2026-12-13 and went on on 2026-12-20; the
  runs under way at the stop were made again whole.
- Run by nobody: `build-uchar`; `build-clang` and the cross build in the merged tree; the
  ten lines of `menues.c` (no test saves or loads a game); a play that reads outside
  `script[]`.
- The coordinator's run of the command on `5ac2f9e`, GCC 16.2.1, with the game files: exit
  0 in 463 seconds; 1 of 1, 163 of 163, `equal: 20 tables`, the `converge.py` line, the table
  of `covered.py` with no line under it (`origin/master` was two backlog commits ahead of
  that tree, so it had no changed line to judge); nothing left in its `TMPDIR`, `git
  status` clean.

## M3-10 Version from the data, not from guesses

- Kind: fix
- Depends: M1-10, M1-13, M1-16, M2-08
- Traces: unchanged: what is removed asks and prints, and the macros keep their 1.5 values
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -R "^version" --no-tests=error --output-on-failure && ctest --test-dir build -L "unit|retail|selfframes|own" --no-tests=error --output-on-failure && ctest --test-dir build -L replay -j8 --no-tests=error'`
- Runs on: data

Goal: the port takes the version of the game data from the SHA-1 of the base GRP, against a table
of three rows (registered 1.3D, 1.4, 1.5), or from the switch `/y`. A GRP no row names is refused
with one message and exit status 2. Nothing is asked on standard input to decide it. The tree
decides today by the CRC32 of the GRP, by the names of four files inside it, and by the size of the
compiled CON files, and it asks three kinds of question (below). This issue replaces those with the
table and removes them. What differs between the versions is M4's, M8's and M9's: this issue
decides and stores the version, and changes no behaviour of the original on any of the three
installs.

Kind: a fix toward vanilla, as M3-12 is. What is removed stands partly in simulation files (the
block at the end of `loadefs`, and three macros of `duke3d.h` that simulation code reads) and is
no line of the original (`RECON:` lines below). No corpus demo shows a difference: on the 1.5
data the removed code prints, asks nothing and writes no simulation state. The proof is those
`RECON:` lines (AGENTS.md section 5) and traces that are the same bytes as before (row 3 of
`docs/backlog/SKEPTIC.md`). The new code (the hash, the table, the switch, the refusal) is
outside the simulation and has tests of its own: the review breaks each thing under "Tested by
the acceptance command" once (row 10). The proof of a refactor cannot be given: `covered.py`
names six changed lines no play runs, all outside the simulation (the command line, its help,
the refusal in `main`, a netgame packet).

**What the tree has**, at `d95c416`. Measured on 2026-12-13, GCC 16.2.1. `G/` is `Game/src/`,
`E/` is `Engine/src/`. No file of `Game/`, `Engine/` or `Platform/` differs between `d95c416`
and `3655f9a`: the line numbers below hold there.

Where the tree decides which version the data is, or asks:

- `G/game.c:8164-8206`, in `main`: four names looked up in the GRP with `kopen4load`
  (`DUKEDC9.MAP`, `DUKESW.BIN`, `E4L11.MAP`, `E3L11.MAP`) set `grpVersion`.
- `G/game.c:8208-8233`: `groupefil_crc32[0]`, the CRC32 that `E/filesystem.c:145-151` takes over
  the whole GRP, against four constants (`G/duke3d.h:105-108`). A match prints `GRP identified
  as: NAME`. No match prints the four official CRC32 and sizes and asks `Do you want to continue
  anyway? (Y/N)`, read with `getch()` (`G/dukeunix.h:84` defines it as `getchar`). `n` ends the
  program with `Error(EXIT_SUCCESS,"")`: status 0.
- `G/gamedef.c:1607-1610`, in `loadefs`: the size of the compiled CON (`ud.conSize[0] == 16208`
  and `labelcnt == 1794`) turns `conVersion` from 15 into 14; then `Con version: Looks like v%d`.
- `G/gamedef.c:1612-1666`: three more questions (`Reload normal GRP internal *.CON files?
  (Y/N)`), each when `conVersion` differs from what the GRP's CRC32 says, each read with
  `getch()`.
- `G/gamedef.c:1387`: `conVersion = 15` when the 26th parameter of `gamestartup` is a number. This
  guesses from the CON content, not from the data: it stays here and goes with the guessed 1.3
  constants of M3-17 (`G/gamedef.c:1380-1477`).
- `G/duke3d.h:110-114`: `VOLUMEONE` is `getGRPcrc32(0)==CRC_BASE_GRP_SHAREWARE_13`, `VOLUMEALL`
  the CRC32 of 1.3D or `conVersion == 13` with none of the three others, `PLUTOPAK` neither of
  those.

Readers, counted with `git grep -cw NAME d95c416 -- Game/src Engine/src`: `VOLUMEONE` 47 uses in
`actors.c` 8, `config.c` 1, `game.c` 14, `menues.c` 17, `player.c` 5, `premap.c` 2 (and its two
lines in `duke3d.h`); `PLUTOPAK` 16 in `game.c` 5, `menues.c` 10, `sector.c` 1; `VOLUMEALL` 1 in
`game.c`; `conVersion` 15; `grpVersion` 10 (two read it into a packet byte, `G/game.c:7843`,
`G/cvar_defs.c:208`); `getGRPcrc32` 4 in `gamedef.c`.

What the port does, started on each install of `gamefiles/` with this change not made. How: a new
directory with links to the install's GRP as `duke3d.grp`, to its CON files that sit beside the
GRP, and to its `DEMO1.DMO`, a copy of `tools/oracle/duke3d.cfg`, the command line `/ddemo1`,
`SDL_VIDEODRIVER=dummy`, `SDL_AUDIODRIVER=dummy`, standard input from `/dev/null`, output
read from a file, the port killed after 25 seconds (`timeout -k 2 25`: without `-k` the port
that waits at a question is not stopped). No window opened. Each install has its own three CON
files beside the GRP. This start shows the lines of the table and writes no trace: the counts
of trace lines further down come from plays with `/ddemo1.dmo` and `DN3D_UNTIMED=1`.

| Install | SHA-1 of its GRP | What `d95c416` does |
|---|---|---|
| 1.5 | `4fdef855...` | CRC32 matches: `GRP identified as: ATOMIC 1.5`; plays the three demos |
| 1.4, its CON files beside the GRP | `61e70f88...` | `GRP identified as: PLUTONIUM 1.4`; `Con version: Looks like v15` (64832 bytes, 1795 labels); asks `Reload normal GRP internal *.CON files? (Y/N)` and waits |
| 1.4, the GRP alone | `61e70f88...` | the same question (64840 bytes, 1794 labels: the size test wants 16208 words and fires on neither CON set) |
| registered 1.3D | `3d508eaf...` | `GRP identified as: FULL 1.3D`; `Con version: Looks like v13`; plays no demo: `demo1.dmo is a demo version 1. We want v. 27, 28, 29 or 119` |
| shareware 1.1 (the install `1.1-sw`, named `1.3d-sw` when this was measured) | `5166d6e4...` | CRC32 912E1E8D is none of the four (the tree's shareware constant has 11035779 bytes, this GRP 10442980): `The content of your original BASE *.GRP is corrupted`, asks `Do you want to continue anyway? (Y/N)` and waits; answered `y`, it stops at the compile of its own `GAME.CON` |
| a 16-byte GRP made for the test | `3121a752...` | the same question |

"Waits": the port was still in its read of standard input when it was killed, 25 seconds
(exit 124) or 27 (exit 137) after it started. The 1.4 and 1.3D lines of the original EXEs do not
ask any of this.

**What the originals do.** Each DOS EXE is one version and chooses nothing at run time.
`RECON:` builds an EXE from `MAKEFILE` with `appver_exedef` set once (`MAKEFILE:10-14`,
`DOBUILD.BAT:30`), which sets `APPVER_DN3DREV` to one of the dates of `GAMEVER.H:12-31`; the
game files define `VOLUMEALL` and `PLUTOPAK` and leave `VOLUMEONE` out (`RECON: DUKE3D.H:42-45`).
`loadefs` ends by printing `Code Size` (`RECON: GAMEDEF.C:8954-8967`) and asks nothing about a
version. It does ask one thing on a CON file with errors (`RECON: GAMEDEF.C:8929-8950`): the tree
dropped that question as `FIX_00071`; it is not this issue's. The 1.3D EXE was not read for this
issue. The choice of a version at run time is the project's (`docs/DIRECTION.md`, decision 5).
The command line of the original answers a letter it does not know with its help and `exit(0)`
(`RECON: GAME.C:7212-7216`).

**The table.** The version is the SHA-1 of the base GRP alone, not of the GRP and the CON files.
The EXE does not look at its CON files either, a user may edit them, and the 1.4 install has CON
files beside the GRP that are not the GRP's, which the EXE reads first (evidence 1e, M4-01): one
GRP, two CON sets, one version. A known GRP with other CON files is that version, and the CON
files are compiled as they are. The SHA-1 of the GRPs of `gamefiles/`, by `sha1sum` on
2026-12-13:

| Version | Name | File under `gamefiles/` | SHA-1 | Bytes | In `preflight.sh` |
|---|---|---|---|---|---|
| `VERSION_1_3D` | `1.3d` | `1.3d/c-drive/DUKE3D/DUKE3D.GRP` | `3d508eaf3360605b0204301c259bd898717cf468` | 26524524 | yes |
| `VERSION_1_4` | `1.4` | `1.4/c-drive/DUKE3D/DUKE3D.GRP` | `61e70f883df9552395406bf3d64f887f3c709438` | 44348015 | yes |
| `VERSION_1_5` | `1.5` | `1.5/c-drive/DUKE3D/DUKE3D.GRP` | `4fdef8559e2d35b1727fe92f021df9c148cf696c` | 44356548 | yes |
| none (shareware 1.1) | | `1.1-sw/c-drive/DUKE3D/DUKE3D.GRP` | `5166d6e4dbba2b8abb2fda48257f0fcbdbf17626` | 10442980 | no |
| none yet (shareware 1.3D) | | `1.3d-sw/c-drive/DUKE3D/DUKE3D.GRP` | `a58bdbfaf28416528a0d9a4452f896f46774a806` | 11035779 | no |

`preflight.sh` has three GRP lines, not four: the old text of this issue counted four. Shareware
1.3D has no row here: `VOLUMEONE` has 47 readers whose shareware behaviour M9-03 decides from the
shareware EXE. Its row, its enum value and the meaning of `VOLUMEONE` come together there. Until
then a shareware GRP is unknown data. The one of shareware 1.1 starts no better with `/y1.3d`
than it did before: `d95c416`, asked `(Y/N)` and answered `y`, and this change with `/y1.3d`,
both stop at the compile of the GRP's own `GAME.CON` (`ERROR in CON(GAME.CON)`, exit status 0).

"Unknown data": the base GRP, the first `duke3d*.grp` that `findGRPToUse` finds
(`G/game.c:8059-8094`, unchanged), whose SHA-1 is no row of the table or which cannot be read to
its end. Group files given with `/g` are not looked at. The port then prints two lines on
standard output and exits with status 2, as `Error(2, "")` does, before it opens a window, a sound
device or a CON file. The status is the one M7-01 gives for the missing GRP. The lines, with
NAME the file's name as `findGRPToUse` gave it and SHA1 its 40 lowercase hex digits:

- `Unknown game data: NAME has SHA-1 SHA1.`
- `The versions are 1.3d, 1.4 and 1.5. To play it as one of them, give /y and its name, as /y1.5.`

A GRP that cannot be read gets one line, `Cannot read the game data file NAME.`, and status 2. A
success prints one line, `Game version 1.5, from the SHA-1 of NAME.` The text claims that the
GRP was read and that the SHA-1 and the name are those; the message does not claim the file is
genuine, complete or the one the user meant.

**The switch.** `/yVERSION`, with the name attached as `/gFILE` and `/xFILE` take theirs: `1.3d`,
`1.4` or `1.5`, lower case, nothing else. `y` is no case of the original's `checkcommandline`
(`RECON: GAME.C:7217-7490`), which answers it with its help: the switch is the project's own
(`docs/DIRECTION.md`, decision 5, "with a switch to override") and when it is absent the port does
what it did. It overrides for unknown data too, and for known data: the GRP is not read then, and
`/y1.4` on the 1.5 GRP plays the 1.5 data as 1.4. A bad value (`/y1.6`, `/y`, `/y1.3D`) prints
`/yTEXT is not a game version. The versions are 1.3d, 1.4 and 1.5.` and exits with status 2. When
`/y` is given twice, the last counts, as with the other switches. `comlinehelp` gains one line,
`/yVERSION`, after `/xFILE`.

**SHA-1.** AGENTS.md section 2 forbids a new dependency, so the hash is written here:
`Platform/src/plat_sha1.c` and `plat_sha1.h`, in the library `plat`. It is a pure function of
bytes, as `plat_crc32` of `plat_frame.c` is, and `plat` is below `Game`, so that `Engine` can use
it later (the handshake of M10 compares data checksums). `Game/src/version.c` reads the GRP
through `plat_open`, `plat_read` and `plat_close` (M2-08), in chunks of 16384 bytes on the stack,
at most 65536 chunks: no allocation, a loop with a bound. It opens with `O_RDONLY` alone: the
binary mode Windows needs is `plat_open`'s own, which M2-20 gives it.
Vectors, from FIPS 180-4 and RFC 3174, checked here with `sha1sum`:

| Message | SHA-1 |
|---|---|
| the empty message | `da39a3ee5e6b4b0d3255bfef95601890afd80709` |
| `abc` | `a9993e364706816aba3e25717850c26c9cd0d89d` |
| `abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq` (56 bytes) | `84983e441c3bd26ebaae4aa1f95129e5e54670f1` |
| one million `a` | `34aa973cd4c4daa4f61eeb2bdbad27316534016f` |

**The interface.** `Game/src/version.h`, in the library `game_version` (new, with the new-file flags
of `NEW_C_OPTIONS`; `duke3d` links it after `Game` and before `plat`; `CMakeLists.txt` adds
`plat_sha1.c` to `plat`):

| Name | Result |
|---|---|
| `enum version` | in order of release: `VERSION_NONE` (0), `VERSION_1_3D`, `VERSION_1_4`, `VERSION_1_5`. The numbers are never stored |
| `struct version_result` | `{ b32 ok; enum version version; }`, 8 bytes |
| `enum version game_version` | what the game plays; `VERSION_NONE` until `version_select` says yes |
| `version_from_sha1(const u8 *digest)` | the row of a 20-byte digest, `ok` 0 for none |
| `version_from_name(const char *name)` | `ok` 1 for the three names of `version_name`, 0 for any other text |
| `version_from_grp(const char *path, char *hex)` | the row of the SHA-1 of the file; `hex` gets its 40 digits and a zero byte, or `""` when the file cannot be read to its end |
| `version_name(enum version)` | `1.3d`, `1.4`, `1.5`; `none` for `VERSION_NONE` |
| `version_select(const char *grp_path, const char *forced_name)` | sets `game_version` from `forced_name` when it is not NULL, else from the file; prints the line above; 0 after printing why not, with `game_version` unchanged |

The order of the enum is for "1.4 or later" as one comparison, as `APPVER_DN3DREV >=` of `RECON:`
is (`GAMEVER.H:12-19`); M4's branches (`spawn`, the demo version of M4-04, the CON files beside
the GRP of M4-01) read `game_version` and need nothing else. M9-03 inserts its value after
`VERSION_1_3D`. The result types and the functions are `ATTR_MUST_USE`.

**The change, file by file.**

- `Platform/src/plat_sha1.h`, `plat_sha1.c`: new. `plat_sha1_init`, `plat_sha1_update`,
  `plat_sha1_final` (it resets the state).
- `Game/src/version.h`, `version.c`: new. The table holds the three digests as 40-character
  strings, so that they can be searched for in `tools/ci-runner/preflight.sh`; a comment says the
  digests are the ones of that file, which is a statement of the code, not checked by a tool.
- `Game/src/duke3d.h`: `#include "version.h"`. `extern ... grpVersion`, the enum `UNKNOWN_GRP`
  to `DUKEITOUTINDC_GRP`, the comment on `FIX_00022` and the three macros go. Their replacements:
  `VOLUMEONE (0)`, `VOLUMEALL (game_version == VERSION_1_3D)`,
  `PLUTOPAK (game_version >= VERSION_1_4)`, with a comment that no row is shareware yet. Stay:
  the four `CRC_BASE_GRP_*`, `MAX_KNOWN_GRP`, `crc32_t`, `crc32lookup`, `conVersion`.
- `Game/src/game.c`: `grpVersion2char` goes (no caller). `load_duke3d_groupfile` fills a buffer
  of `main` with the GRP's path. The block from `FIX_00022` to the question (`G/game.c:8161-8233`)
  goes. `checkcommandline` gets `case 'y'` that keeps the text after the letter, and the line of
  `comlinehelp`. After `checkcommandline`, `main` calls `version_select` and ends with
  `Error(2, "")` when it says 0. `buf[1] = grpVersion` becomes `game_version`. The unused
  `kbdKey` goes with its use.
- `Game/src/gamedef.c`: `G/gamedef.c:1607-1666` goes (the size test, `Con version: Looks like`,
  the three questions), and `kbdKey` of `loadefs`. `ud.conSize[0]` is still set: packets read it.
- `Game/src/global.c`: `grpVersion` goes. `Game/src/cvar_defs.c`: `tempbuf[1] = game_version`.
- `Engine/src/filesystem.c`, `filesystem.h`: `getGRPcrc32` goes, no caller left.
- `CMakeLists.txt`: the library `game_version`, `plat_sha1.c`, `test_version` with its three tests,
  `version_port`, the link line.
- `tests/unit/test_version.c`, `tests/unit/test_version_port.py`: new.
- No other file. `tools/trace/port.py`, the workflows and `preflight.sh` stay: the GRPs the
  port is started on are the three rows.

Packets: the byte a netgame sends in packet 6 was `grpVersion`, a number of 0 to 4 read off four
file names, and is now `game_version`, 1 to 3. The receiver compares it with two obsolete numbers
only (`G/game.c:642`). No test sends it. M10 replaces the packets.

**The cases of the unit test** (CTest label `unit`, each test a case list of `test_version`, a
binary of `tests/unit/test_version.c`; `version_grps` has label `retail`).

`version`:

- SHA-1 of the four messages of the table above, and of `abc` given in three updates of one byte,
  after the state was reset by the digest of the million `a`.
- `version_from_sha1`: the three rows give 1.3D, 1.4, 1.5 with `ok` 1. No row, `ok` 0 and
  `VERSION_NONE`: the 1.5 digest with its last hex digit `c` made `d`; with its first digit `4`
  made `5`; the shareware digest `5166d6e4dbba2b8abb2fda48257f0fcbdbf17626`; twenty zero bytes.
- `version_from_name`: `1.3d`, `1.4`, `1.5` give their versions; `""`, `1.3D`, `1.5 ` (a trailing
  space), `1.6`, `none`, `1.3d-sw` give `ok` 0. `version_name` of the four values: `none`,
  `1.3d`, `1.4`, `1.5`. `VERSION_1_3D < VERSION_1_4 < VERSION_1_5`.
- `version_from_grp` on files the test writes: `abc` (3 bytes): `ok` 0, `hex` is the SHA-1 of
  `abc`; 40000 bytes, byte i being i mod 251 (two full chunks and a short one):
  `a42317f69804ad9363a0e993c601e2a1f02fb990`; no byte: the SHA-1 of the empty message; the file
  removed: `ok` 0 and `hex[0]` is 0; the directory `.`: the same.

`version_messages`: `version_select` is called on a file of the test's own with `abc` in it
and prints, in this order and with nothing between, the lines the regular expression of
`CMakeLists.txt` names: no switch: the two lines of unknown data, with that file's name and
`a9993e364706816aba3e25717850c26c9cd0d89d`, result 0; `/y1.6`: `/y1.6 is not a game version. ...`,
0; the empty text: `/y is not a game version. ...`, 0; `1.4`: `Game version 1.4, as /y says.`, 1
and `game_version` is `VERSION_1_4`; the file removed and no switch: `Cannot read the game data
file NAME.`, 0; `1.3d` with the file removed: `Game version 1.3d, as /y says.`, 1. In each 0
case `game_version` is as it was before the call. The last line the test prints is `messages ok`;
the expression needs it, since `PASS_REGULAR_EXPRESSION` makes CTest ignore the exit status.

`version_grps` (needs `DN3D_GAMEFILES`; without it the test prints `DN3D_GAMEFILES is not set; no
GRP read` and exits 77, which CTest reports as skipped): for `1.3d`, `1.4` and `1.5` under
`$DN3D_GAMEFILES/V/c-drive/DUKE3D/DUKE3D.GRP`, `version_from_grp` gives `ok` 1 and the version of
the name, and `version_select` sets `game_version` to it.

`version_port` (`tests/unit/test_version_port.py DUKE3D`): in a new directory a `duke3d.grp` of
the 16 bytes `KenSilverman` and four zero bytes, SHA-1 `3121a752b7623b6f78757a32ac7b10e3179abcd0`.
`duke3d` is started there with SDL's dummy drivers, a pipe on standard input that is held open and
never written to, and a kill after 20 seconds. No argument: exit 2 and the two lines of unknown
data, with `duke3d.grp` and that SHA-1. `/y1.6`: exit 2 and the line of the bad name. `/y1.5`:
the line `Game version 1.5, as /y says.` and no `Unknown game data`; what the port does after that
line is not tested.

**Measured**, 2026-12-13, GCC 16.2.1, `nice -n 19`, a shared and loaded machine, base `d95c416`,
spike `62b8842` (14 files, 741 lines added, 198 removed).

- The acceptance command on `d95c416`: exit 8 after 1 s (`No tests were found!!!` at the first
  `ctest -R "^version" --no-tests=error`). On the spike: exit 0 in 290 s and 322 s (two runs on
  the final commit): `^version` 4 of 4, `unit|retail|selfframes` 32 of 32, `replay` 120 of 120. The
  command then had no label `own`: M3-02 had not landed.
- `version_port` on the `d95c416` binary: the three runs time out (exit -9), so the test fails
  there. The 1.5, 1.4 and 1.3D installs on the spike: see the table above for the base; the spike
  prints `Game version 1.5, from the SHA-1 of duke3d.grp.` (9879 trace lines for the three
  demos, as the base), and for 1.4 asks nothing and plays demo 1: its 3808 trace lines equal
  `tests/traces/1.4/demo1.trace`, with the CON files beside the GRP and with the GRP alone
  (against the `+grpcon` trace). 1.3D prints its line and still cannot play a version-1 demo.
  The shareware GRP and the 16-byte GRP exit with status 2 and the two lines, no read of
  standard input.
- Time to hash the 44356548-byte GRP: 0.213 to 0.227 s (three runs, warm cache); 1.3D 0.13 s,
  shareware 0.05 s.
- `tools/check/covered.py d95c416 HEAD`: the 51 plays identical; it exits 1 and names six
  lines of `Game/src/game.c` no play runs: 7081 (the help line), 7231, 7233, 7234 (`case 'y'`),
  7822 (`buf[1]`, the netgame packet) and 8160 (`Error(2, "")`, refusal). The three of
  `case 'y'` and 8160 are run by `version_port`; 7081 and 7822 by no test.
- `style.py --check d95c416`, `baseline.py --check d95c416`, `converge.py --check` (counts
  unchanged: `gamedef.c` 77, `global.c` 38), `licences.py` (335 files): exit 0.
- Break series (one edit, build, run, restore): 28 edits. The tests that kill them are the first
  four of this list.

| Edit | Result |
|---|---|
| a digit of each of the three rows; the 1.4 row given 1.5; the 1.3D row removed | killed, `version`, `version_grps` |
| SHA-1: `rotl` 5 to 6, length times 7, length at 55, a round constant, no reset after final | killed, `version` |
| `hash_file` adds a whole chunk; a read error taken as end of file | killed, `version` |
| `/y` name by prefix; `1.3D` accepted | killed, `version` |
| `/y` ignored; refusal removed; bad name returns 1; text changed (3 edits); no `Cannot read` | killed, `version_messages` |
| a read of standard input on refusal | killed, `version_port` only |
| `Error(2)` to `Error(0)`; `case 'y'` empty; `version_select` called without the switch | killed, `version_port` |
| `version_select` never called | killed, `version_port` |
| `PLUTOPAK` as `== 1.4`; `VOLUMEONE` as 1 | killed, by replay and trace tests |
| `VOLUMEALL` as `== 1.5` | SURVIVED: its one reader (`G/game.c`) is run by no test |

**Tested by the acceptance command**: the SHA-1 of the vectors and of three files, the table (the
three rows, a flipped first and last bit, the digest of the shareware 1.1 GRP, zeros), the
names, five messages (the two lines of unknown data, the bad value of `/y`, `as /y says`,
`Cannot read`),
the three installs' SHA-1 and version (when `DN3D_GAMEFILES` is set), the refusal of
unknown data with status 2 and no read of standard input, `/y` with a good and a bad value, and
that the 120 replays, `own/walk` and the unit, retail and frame tests give what they gave.

**Not tested by it**: `VOLUMEALL`'s one reader; the netgame packet byte (`G/game.c:7822`); the
text of the line `Game version 1.5, from the SHA-1 of NAME.` (it needs a GRP of the game, and
no test compares it); the line of `comlinehelp`; that a
1.3D or 1.4 install plays like its EXE (M4, M8); that the digests equal those of
`tools/ci-runner/preflight.sh` (no tool compares them); the 1.4 demos 2 and 3 apart from demo 1;
`findGRPToUse` taking the first `duke3d*.grp` in directory order; the other reads of standard
input (`G/game.c` `/disableautoaim`, `E/filesystem.c` five `getchar` waits, `G/tiles.c:142`);
the build of M2-20 for Windows (below, by the coordinator).

**Not here**: shareware (M9-03); the guesses from CON content (`conVersion`, M3-17); the
demo-version and checksum blocks (`FIX_00062` at `G/game.c:8643`, `8736`, M3-11); the packets of
M10; behaviour that differs by version (M4, M8, M9); any change to the question at CON errors
(`FIX_00071`); a choice among several `duke3d*.grp`; the removal of `crc32lookup`.

**Decided by the coordinator.**

- The switch is `/yVERSION`. That there is a switch is `docs/DIRECTION.md`, decision 5 ("with a
  switch to override"); the letter is the coordinator's, and the owner may name another.
- Shareware has no row and no enum value, and `VOLUMEONE` is 0, until M9-03, whose text has it.
- A known GRP with other CON files is that version. Unknown data: the lines go to standard
  output, the status is 2, nothing is read.
- The types have tags and no `typedef`, as `Platform/src/plat_video.h` has `struct plat_ok`.
- The library target is `game_version` and not `version`. Under M2-20's build for Windows SDL3
  links the system library `version`, and a target of the tree with that name takes its place:
  CMake stops at its generate step with `export called with target "SDL3-static" which requires
  target "version" that is not in any export set`.
- `version_port` starts the port of the host. Where M2-20 has landed before this change, it
  stands inside `if(NOT CMAKE_CROSSCOMPILING)` with the other tests that do; `version`,
  `version_messages` and `version_grps` stay outside and run under Wine too.
- `version_grps` exits 77 without `DN3D_GAMEFILES` and CTest reports it as skipped: this issue
  asks for that skip (row 12 of `docs/backlog/SKEPTIC.md`).
- The pull request shows, beside the acceptance command, `ctest --test-dir build -R "^version"
  --no-tests=error` on its base (exit 8, `No tests were found!!!`), and cites the `RECON:`
  lines of "What the originals do" for what it removes.
- M2-20 (pull request 197) and M3-01 are on their way and touch `CMakeLists.txt` and `game.c`;
  M3-08 will touch `gamedef.c` and `game.c`. Whichever lands later merges `master`. With M2-20
  the one conflict is the line `target_link_libraries(duke3d ...)` of `CMakeLists.txt`.

**By the coordinator**, 2026-12-13, GCC 16.2.1, `nice -n 19`, with the game files, on the spike
of the drafting agent (never pushed).

- Merged with `9e1c7fb` (M3-02 in): the command without the label `own` exits 0 in 307
  seconds: 4 of 4, 32 of 32, 120 of 120; `ctest -L own` 1 of 1. `layers.py`: no finding in 105
  files. `status.py --check`, `style.py --check 9e1c7fb`, `baseline.py --check 9e1c7fb` and
  `licences.py` (341 files): exit 0.
- That tree merged with the branch of pull request 197 (the code of `cf4d38a`), the library
  target renamed and `version_port` inside the `if`: the acceptance command as it stands above
  exits 0 in 293 seconds: 4 of 4, 33 of 33, 120 of 120. `layers.py`: no finding in 105 files.
  `converge.py --check`: the counts hold. The build of M2-20 (`build-mingw`, then `ctest -L
  "unit|retail"` under Wine with no game files given): `100% tests passed out of 22`,
  `version` and `version_messages` among them, `version_grps` skipped. With the target named
  `version`: the CMake message above, and no build.
- On `6e294ab`, a build being there: `ctest --test-dir build -R "^version" --no-tests=error`
  exits 8 with `No tests were found!!!`: the command stops at its third part.
- Not run by the coordinator: `covered.py`, the breaks, the plays of the 1.4 and 1.3D installs.

Settled from what its author raised (pull request 200):

- The install that the first table of this issue called shareware 1.3D holds shareware 1.1:
  the digest `5166d6e4...` is that of a GRP of 10442980 bytes that no version of this project
  plays. The test keeps it as one digest that has no row. Found by the coordinator while M9-01
  was prepared; the code of the pull request names no version for that digest.
- On 2026-12-13, after the pull request was opened, the owner had that install renamed `1.1-sw`
  and shareware 1.3D put into `1.3d-sw` (`docs/evidence/README.md`, "Inputs in `gamefiles/`"):
  a GRP of 11035779 bytes with the SHA-1 `a58bdbfaf28416528a0d9a4452f896f46774a806`. It has no
  row either until M9-03. Seen by the coordinator on `6e294ab`: the port prints
  `GRP identified as: SHAREWARE 1.3D` on it, asks nothing and runs until it is killed after 25
  seconds. With this change it is unknown data by the table; not run by the coordinator, with
  or without `/y1.3d`. The loss is meant: until M9-03 the port plays no shareware data unless
  `/y` is given, and then as the version `/y` names, with `VOLUMEONE` 0.
- The help line (`G/game.c` 7081 at the base) is run by no test: `/y1.6` is a known letter with
  a bad value and prints no help. The sentence above is corrected.
- The message of a success from the SHA-1 is compared by no test: the lists above say so now.
  A case for it would need a GRP of the game in a test of the label `retail`; not asked here.
- The recipe of "What the port does" gave `/ddemo1`, which writes no trace line in 25 seconds
  on any install, and `timeout 25`, which did not stop the base port at its question: both
  corrected above. The author's plays used `DN3D_UNTIMED=1`, `timeout -k 2 25`, a second run
  with standard input a file of 4096 bytes whose offset is read afterwards (0 with the change,
  4096 on the base), and a third with `/ddemo1.dmo` for the traces.
- `version_select` returns a `struct version_result`, as section 8 of `AGENTS.md` asks of a
  function that can fail; its `ok` is the 0 or 1 this text gives as the result.
- `version_select` flushes standard output after its line, so that a port killed later with
  its output in a pipe has shown it.
- The switch is the lower-case letter alone: `/Y1.5` is no switch of the port.
- A test case that a helper or a loop shares prints its input before the assertion.
- The author's numbers on `f6c3711`, to be compared with the review's: the command exits 0 in
  389 seconds from a tree with no `build/` and in 368 on what that left: 4 of 4, 33 of 33, 120
  of 120 each time. On `f69b404` it exits 8 after 34 seconds at its third part with
  `No tests were found!!!`. The 124 traces of the port for 1.5 are the same bytes from base and
  head. `covered.py f69b404 HEAD` exits 1 and names six lines of `game.c`: 7214, 7215, 7216
  (`case 'y'`) and 8161 (`Error(2, "")`), run by `version_port`; 7081 and 7822, run by no test.
  Its breaks: each killed, but for `VOLUMEALL` as `== VERSION_1_5` and a change to the text of
  the success line from the SHA-1, which "Not tested by it" names.
- M3-08 and M2-20 landed while the review of `f6c3711` ran, and that head no longer merged:
  one conflict, in `CMakeLists.txt`. The author merged `48a1fbe` into the branch: the head is
  `75abd20`, and `CMakeLists.txt` is the one file that is not git's own merge. In it
  `game_version` stands in the link line of `duke3d`, after M2-20's block; `version_port` is
  inside `if(NOT CMAKE_CROSSCOMPILING)`, after the tests of the tools, with a comment of its
  own; `version`, `version_messages` and `version_grps` stay outside. M3-08's include moves
  the lines of `game.c` named above by one (7082, 7215 to 7217, 7823, 8162).
- The author's numbers on `75abd20`, to be compared with the review's: the command exits 0 in
  528 seconds from a tree with no `build/` and in 481 on what that left: 4 of 4, 35 of 35, 120
  of 120 each time; `python3 tools/trace/script.py 1.5` says `equal: 20 tables`; the cross
  build of M2-20 with `DN3D_GAMEFILES` unset configures, builds and passes `ctest -L unit`,
  21 of 21, `version` and `version_messages` among them, and of its 22 tests `version_grps`
  is skipped and none is `version_port`. Not made again by the author on that head:
  `covered.py`, the traces of base against head, the plays of the installs, the breaks, and
  the parts of M2-20's command after `ctest`.

Changed after the first review (pull request 200, rejected on `75abd20`), 2026-12-13:

- The one reason, row 13: the head comment of `tests/unit/test_version.c` says "Files are
  written in a directory made under TMPDIR and removed, also when an assertion fails." In the
  cross build of M2-20, which came with the merge, `version` and `version_messages` run under
  Wine, where `TMPDIR` does not reach the program: `make_top` reads no other variable and
  takes `/tmp`, which Wine gives as the machine's `/tmp` (seen with `strace`: one directory
  `version.XXXXXX` made there at each run, and removed). This text shared the cause: it said
  nothing of where that test writes under Wine, and the coordinator's and the author's cross
  builds passed and wrote there unseen.
- The answer, in `tests/unit/test_version.c` alone: `make_top` reads `TEMP` where `_WIN32` is
  defined and `TMPDIR` elsewhere, `/tmp` without it, as `make_top` of
  `tests/unit/test_plat_file.c` does. The head comment says so in the words of that file's
  head comment, "(TEMP on Windows, TMPDIR elsewhere, /tmp without it)". Of the removal it
  claims what the author has seen and no more: on Linux a failing run removes the directory
  (the review: of about 70 failing runs one left it, with a `TMPDIR` of 4073 to 4080
  characters, which fails before the handler is set); under Wine either the author makes a
  run of the cross build fail and says what stays, or the comment says that it was not seen
  there. Such a run writes in the `Temp` of the prefix, inside `build-mingw`.
- The comment at `_POSIX_C_SOURCE` of that file says `mkdtemp, rmdir`; the review saw that
  without the define `mkdtemp` alone is undeclared on Linux. The author says what it sees
  and words the comment by it.
- Expected after the change, and measured by the author: in the cross build `ctest -R
  "^version"` makes its directories under `build-mingw/wineprefix` and none in the machine's
  `/tmp` (`strace -f -e trace=mkdir,mkdirat,rmdir ctest --test-dir build-mingw -R "^version$"`
  as the review ran it, or a listing of `/tmp` for `version.*` during a run); on Linux under
  `TMPDIR` as before. No part of the acceptance command shows it: it is "Not tested by it".
- Also "Not tested by it", from the review's breaks: which stream the two lines of unknown
  data go to (sent to standard error the four tests pass; "Decided" says standard output),
  and the flush after the line of `version_select`.
- Seen by the review and left as it is: a `/y` that follows `/dNAME` or `/gNAME` where NAME
  has no dot is lost. The original appends `.dmo` in place (`RECON: GAME.C:7411`,
  `strcat(c,".dmo")`) and writes over the start of the next argument: `/ddemo1 /y1.4` on a 1.5
  install prints `Game version 1.5, from the SHA-1 of duke3d.grp.`, and `/ddemo1.dmo /y1.4`
  prints `Game version 1.4, as /y says.` The original's line stays; the refusal's advice
  holds for a `/y` that is not behind such an argument. The letter of the switch is the
  owner's to change ("Decided by the coordinator").
- Notes of the review, no change asked: the docstring of `run()` in
  `tests/unit/test_version_port.py` says "(exit status, standard output)" where standard
  error is captured into it; `version_from_grp` reads a file of 65535 chunks and refuses one
  byte more, where its comments say "more than MAX_CHUNKS chunks"; `VERSION_HEX_BYTES` in
  `version.h` is a name the interface table lacks; a failed assertion of `version_messages`
  fails the test though its expression is set; the configure step of the cross build starts
  `wine regedit`, so `ctest` is not the one thing that starts Wine.
- The review's numbers on `75abd20`: base `48a1fbe` exits 8 after 28 seconds; the command
  exits 0 in 337 and in 374 seconds, and in 417 in the merged tree of `8dd002d` (4 of 4, 35
  of 35, 120 of 120); the cross build 21 of 21 in 51 seconds; 124 traces of the port the same
  bytes from `48a1fbe` and `75abd20`; `covered.py` names the six lines given above; 70 breaks
  of listed things killed on `f6c3711`, two made again on `75abd20`.

Settled from what its author raised in its answer (pull request 200, head `6e16607`):

- One commit on `75abd20`, in `tests/unit/test_version.c` alone: `make_top` reads `TEMP`
  where `_WIN32` is defined; the comment at the define is `// mkdtemp` (with `-std=c17`, GCC
  and Clang report `mkdtemp` alone as undeclared without it); the head comment names the
  directory in the words of `test_plat_file.c` and says of the removal: at the end, and on
  `SIGABRT` once `make_top` has set the handler, with what the author saw. No merge; the
  branch merges into `0148dc9`, where M9-01 has landed.
- What the author saw for that comment, each break undone at once. An assertion that fails
  with no file open (the expected digest of `abc` changed): on Linux exit 134 and the
  directory removed; under Wine `ctest` exit 8 and the directory removed from the `Temp` of
  the prefix. The assertion of `write_file` made to fail while its file is open: on Linux
  the directory removed; under Wine a directory `version.XXXXXX` stays in the `Temp` of the
  prefix with a file `abc.grp` of 0 bytes. The machine's `/tmp` got nothing in either.
- Not seen by the author: an assertion of `make_top` before the handler is set (the comment
  claims nothing before it); an assertion inside `version.c` while it holds the file open,
  under Wine.
- The author's numbers. On `75abd20` the cross build's `ctest -R "^version"` makes
  `version.XXXXXX` under `dosdevices/z:/tmp`, the machine's `/tmp`, for `version` and for
  `version_messages`. On `6e16607`: the cross build passes `ctest -L unit`, 21 of 21, in 61
  seconds; those two directories are made and removed under
  `build-mingw/wineprefix/drive_c/users/NAME/AppData/Local/Temp` and `/tmp` holds no
  `version.*`; on Linux under `TMPDIR`. The acceptance command exits 0 in 413 seconds from
  a tree with no `build/` and in 474 on what that left: 4 of 4, 35 of 35, 120 of 120.
  `licences.py`, `layers.py`, `style.py --check` and `baseline.py --check` against `48a1fbe`
  exit 0. Not made again on `6e16607`: `covered.py`, the traces of base against head, the
  plays of the installs, the breaks of `version.c` and `game.c`, and the checks the text
  gives for `75abd20`.

Changed after the second review (pull request 200, rejected on `6e16607`), 2026-12-13:

- The one reason, row 13 again, in the sentence the answer added to the head comment of
  `tests/unit/test_version.c`: "It is removed at the end, and on SIGABRT once make_top has
  set the handler: a failed assertion removed it on Linux and under Wine, but under Wine one
  of write_file, where the file is open, left it with that file in it." The review made the
  case this text listed as not seen by the author: with `LENGTH_AT` of
  `Platform/src/plat_sha1.c` as 55, the assertion `s->length % PLAT_SHA1_BLOCK == 0` fails
  under `version_from_grp`, which holds the file open; under Wine `version_messages` then
  leaves its directory with `abc.grp` of 3 bytes in it, twice of two runs. The handler is set
  and the assertion is none of `write_file`.
- The cause is this text: it asked for a comment that claims "what the author has seen and
  no more" and then took the author's sentence, whose first clause claims more. The comment
  is now given word for word, its line breaks left to the author, and each clause of it has
  its limit: "Files are written in a directory made under the directory for temporary files
  (TEMP on Windows, TMPDIR elsewhere, /tmp without it). It is removed at the end. A failed
  assertion can leave it: once make_top has set the handler, SIGABRT removes what it can, and
  under Wine a file that is open at that moment stays, and the directory with it." It
  replaces lines 3 to 6 of the file. Held against the code by the coordinator: `clean` is
  `unlink(file_path); rmdir(top);`, the handler `on_abort` calls it, and `make_top` sets
  the handler in its last statement. Held
  against the runs of the author and of the review: no file open, removed on Linux and
  under Wine; the file open in `write_file` or under `version_from_grp`, removed on Linux,
  left under Wine. Nothing else of the file changes, and no other file.
- The pull request's text says of the removal what this comment says and gives the runs it
  rests on with who made them. It lists as not checked: the other assertions under
  `version_from_grp` and those of `plat_sha1_update` under Wine, an assertion of `make_top`
  before the handler is set, a real Windows.
- From the review, left as they are: in the merged tree the second part of the command is 36
  of 36 since M9-01 (`shareware_tools`), 35 on the head; with MinGW the test compiles without
  the define, and `// mkdtemp` is what GCC and Clang report on Linux; a failing run under Wine
  leaves its directory in the `Temp` of the prefix until `build-mingw` is configured again.
  Its numbers on `6e16607`: the command exits 0 in 341 seconds and in 271, and in 418 in the
  merged tree of `1bb0708`; the cross build's `ctest -L unit` 21 of 21 in 65 seconds; the 124
  traces of base and head the same bytes; the checkers exit 0.

Settled from what its author raised in its second answer (pull request 200, head `166aa78`):

- One commit on `6e16607`, in `tests/unit/test_version.c` alone: lines 4 to 6 are the
  comment given above, word for word (line 3 did not change). The author read each clause
  against `clean`, `on_abort` and `make_top` and found none that the code contradicts. No
  merge; the branch merges into `03ba240`.
- The author's runs on `166aa78`: `cmake --build build -j8` exit 0; `ctest -R "^version"` exit
  0, 4 of 4; `style.py --check 48a1fbe` and `licences.py` exit 0. Not made again, as asked:
  the whole command, the cross build, the traces and the other checkers; the text says the
  runs of `6e16607` stand for them. The change is a comment.

Seen by its third review, left as it is (pull request 200, accepted, merged as `c4e0999`):

- The comment at `clean` in `tests/unit/test_version.c`, "Removes what the test made.", has
  had the same bytes since the first head. Under Wine with a file open `clean` removes
  nothing. The head comment of the file gives that limit; the one at `clean` stays.
- Nine failing runs over the three rounds, each as the head comment says: no file made, the
  file closed, the file open in the test, the file open in `version.c` at three assertions
  (`hash_file`, `plat_sha1_update`, `plat_sha1_final`), before the handler is set, at the
  handler; each on Linux and under Wine. Not made to fail with the file open: the
  assertions of `plat_sha1_init`, `compress`, `rotl`, `round_f` and `round_k`, the others of
  those three functions, and `fclose` in `write_file`. Not run: `/tmp` without `TMPDIR`,
  `version_grps` under Wine, a real Windows.
- The pull request's text says the last head differs "in four comment lines"; `git diff
  --numstat` gives 3 and 3.
- The test program of `6e16607` and of `166aa78` is the same: on Linux the same bytes, with
  MinGW the same `.text`, `.data` and `.rdata`, and four bytes of the header apart (the link
  date and the checksum).
- The review's numbers on `166aa78`: the command exits 0 in 633 seconds from a clean tree
  and in 308 on what that left (4 of 4, 35 of 35, 120 of 120), in 387 in the merged tree of
  `f93ee74` and in 333 in that of `46a371c` (4 of 4, 36 of 36, 120 of 120); the cross build's
  `ctest -L unit` 21 of 21. The load was between 18 and 37.
- The coordinator's run of the command on `c4e0999`, GCC 16.2.1, with the game files: exit
  0 in 339 seconds on a build directory of before, 4 of 4, 36 of 36, 120 of 120; nothing
  left in its `TMPDIR`.

## M3-11 Demo files in the 1.5 format, both ways

- Kind: fix
- Depends: M3-02, M3-03, M3-10
- Traces: unchanged: the corpus demos are of version 117; the scripts' new line changes no DOS trace
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -R "^(plat_script|record_bytes_|demo_version)" --no-tests=error --output-on-failure && ctest --test-dir build -L "unit|retail|replay|own" -j8 --no-tests=error --output-on-failure && sh tools/oracle/regen.sh --check --only own/ && sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py --check && python3 -B tools/trace/status.py --check && python3 -B tools/check/layers.py && python3 -B tools/check/licences.py && python3 -B tools/check/style.py --check "$(git merge-base origin/master HEAD)" && python3 -B tools/check/baseline.py --check "$(git merge-base origin/master HEAD)"'`
- Runs on: data

Goal: the port writes the demo file as the 1.5 EXE does and reads no other, and a test can make
it record with no window, no keyboard and no question at the end. Proof: the file the port
records from each script of `tests/demos/` is the file `tools/trace/mkdemo.py` makes of that
script, byte for byte, and the port plays a demo whose version byte is 117 and no other.

The text of before asked for three things. This issue holds two, the recording from a script
and the format; M3-23 holds the third, the DOS EXE playing what the port recorded. A drafting
agent diagnosed it on `1f6cf41` with a spike, never pushed; the coordinator ran that spike again
on `d18054b`. No file this text cites changed between the two commits. A spike proves a
design: the author writes the change from this text and runs its own commands.

Since `5ac2f9e` (M3-09), merged after these runs, `G/game.c` has one more line near its top:
every line number of `G/game.c` in this text is one higher there. The `exit` of `G/trace.c`
is at line 441 there, and the labels `unit|retail|replay|own` hold 163 tests, 169 with this
change.

**What the tree has**, at `d18054b`. `G/` is `Game/src/`, `RECON:` is `build/refs/recon`.

Recording:

- `/r` sets `ud.m_recstat` to 1 (`G/game.c:7371`, `RECON: GAME.C:7404`). `enterlevel` copies it
  to `ud.recstat` and calls `opendemowrite` (`G/premap.c:1461`, `1572`; `RECON:
  PREMAP.C:1433`, `1529`); `domovethings` calls `record` once a tic (`G/game.c:9559`, `RECON:
  GAME.C:9433`).
- The inputs of a tic come from `getinput` (`G/player.c:1800`), called from `faketimerhandler`
  (`G/game.c:792`). It reads keyboard, mouse and joystick and makes `fvel` and `svel` from the
  view angle and friction (`G/player.c:2129`). A script of `tests/demos/` holds those values as
  they stand in a demo, so no sequence of keys gives a chosen `fvel` and `svel`.
- Nothing ends a recording but the quit bit of an input record (bit 26 of `bits`,
  `G/game.c:9513`, `RECON: GAME.C:9389-9393`): `domovethings` calls `closedemowrite` and
  `gameexit(" ")`, which shows a screen and waits for a key with no limit (`showtwoscreens`,
  `G/game.c:2326-2381`, called at `2426`; with the 1.5 data the one screen of `2358-2380`,
  whose wait at `2378` the 1.5 EXE ends after 2400 ticks of the clock, `RECON: GAME.C:2129`).
  The drafting agent's first run wrote a whole file and then waited there for 3 minutes.
- `DN3D_UNTIMED=1` makes each sample of the clock one tic; the dummy video and audio drivers
  are what `tools/trace/port.py` uses.
- The port's defaults are the name `XDUKE` (`G/global.c:210`), run mode 1 (`G/config.c:240`)
  and `ud.m_ffire` 1 (`G/config.c:250`, `RECON: CONFIG.C:292`); `tools/oracle/duke3d.cfg` sets
  none of them, and the port has no switch and no key of the file for `ud.m_ffire`.

The format:

| Place | The tree | `RECON:` | Whose |
|---|---|---|---|
| `G/global.c:70` | `int BYTEVERSION = 119; // xDuke v19.7` | `DUKE3D.H:59-71`: a macro, 117 where the build is 1.5 and not `VOLUMEONE` | this issue |
| `G/global.c:59-68` | `BYTEVERSION_27 28 29 116 117 118 1_3` | none | M3-12 (their readers), M3-18 (the file) |
| `G/game.c:8530` | `printf("%s has version = %d\n", ...)` | none | this issue |
| `G/game.c:8532-8552` | `FIX_00015`: accepts 116, 117, 118 and 119 with `PLUTOPAK`, 27, 28, 29 and 119 without | `GAME.C:8532`: `ver != BYTEVERSION` returns 0 | this issue |
| `G/game.c:8554-8577` | `FIX_00062`: reads 16 bytes of GRP checksums when `ver==BYTEVERSION` and refuses a file whose differ | none | this issue |
| `G/game.c:8591-8592` | `FIX_00034`: reads the run mode into `dummy` | `GAME.C:8549`: into `ud.auto_run` | this issue |
| `G/game.c:8600-8607` | `FIX_00080`: reads `ud.wchoice[i]` for `ver==BYTEVERSION` | `GAME.C:8558-8559`: the aim byte alone | this issue |
| `G/game.c:8611-8612` | `FIX_00034`: `ud.pause_on = 0` | `GAME.C:8562`: `ud.showweapons = ud.pause_on = ud.auto_run = 0` | this issue |
| `G/game.c:8647-8648` | `FIX_00062`: writes the 16 bytes after the version byte | none | this issue |
| `G/game.c:8664-8669` | writes `ps[i].aim_mode` and `ud.wchoice[i]` (48 bytes) | `GAME.C:8602-8603`: the aim byte | this issue |
| `G/game.c:8675-8707` | `record`, `closedemowrite`: the source's text but for `plat_fseek` and `frecfilep = NULL` | `GAME.C:8609-8641` | not changed here, see "The count 0" |
| `G/menues.c:195`, `260`, `557` | `bv != BYTEVERSION`, `bv = BYTEVERSION` of a savegame | `MENUES.C:178`, `270`, `657` | M6-02 to M6-04 |
| `G/config.c:573-577` | the list of savegames accepts 119, 27, 28, 116, 117 | `CONFIG.C:563`: `!= BYTEVERSION` returns | M6-02 to M6-04 |
| `G/game.c:613-619` | the packet of names: 27 or 117 is an obsolete opponent | `GAME.C:594`: `!= BYTEVERSION` | M10 |
| `G/game.c:7823`, `G/cvar_defs.c:208` | a packet byte from `game_version` | `GAME.C:7887`: `BYTEVERSION` | M10 |
| `G/actors.c:141-144`, `G/player.c:240-243`, `2718-2721`, `2731-2734`, `G/sector.c:2466-2469`, `G/premap.c:1140-1145` | `ud.playing_demo_rev == BYTEVERSION_27` and the like | none (`FIX_00012`, `23`, `39`, `40`, `80`) | M3-12, M3-18 |

All eight uses of the macro in `RECON:` are in the table. Once `BYTEVERSION` is 117 the
savegame lines stamp and test 117 as `RECON:` does: a savegame the port writes carries 117
where it carried 119. Nothing in the corpus saves or loads a game; M6-02's comparison is the
first run of those lines.

**The original** (`RECON: GAME.C:8510-8641`). `opendemoread` reads the count (4 bytes) and the
version byte and returns 0 for any version but `BYTEVERSION` (`8530-8536`); reads the fields of
the table of M3-02 in order, with no block between the version byte and the volume, the run
mode into `ud.auto_run` (`8549`); sets `ud.m_level_number` to 7 and `ud.m_volume_number` to 0
when the board name is not empty; reads one aim byte for each player (`8558-8559`); clears the
cheats and `ud.showweapons`, `ud.pause_on` and `ud.auto_run` (`8560-8562`) and calls `newgame`.
`opendemowrite` (`8569-8607`) writes the same fields and one aim byte for each player.

**The design of the recording**, the coordinator's choice among three the draft weighed:

- Taken: `DN3D_INPUT=FILE`, a test hook of the platform layer as `DN3D_UNTIMED` and
  `DN3D_FRAME` are. FILE holds one 10-byte record for each tic, as a demo's records are before
  they are compressed (`RECON: DUKE3D.H:273-278`: `avel` and `horz` signed bytes, `fvel` and
  `svel` signed 16 bits, `bits` 32 bits, little-endian). `faketimerhandler` asks the platform
  layer for the next record; with one it fills `loc` and does not call `getinput`; without
  `DN3D_INPUT` it calls `getinput` as before. After the last record the platform layer gives,
  for ever, a record that is 0 but for bit 26: the original's own way to end a recording.
  `closedemowrite` runs before that tic is recorded, so the file holds the script's tics and no
  more. From then on `plat_input_next` gives one key press on every second call, so that each
  exit screen, which empties the queue and then waits, sees a key and the emptying ends. The
  key is Scroll Lock, `0x46`, which no game function reads (`G/keyboard.c:176` names it).
- Not taken: the host's events made so that `getinput` gives the values. It reaches no chosen
  `fvel` and `svel`.
- Not taken: `DN3D_INPUT=SCRIPT`, the port parsing the script, as the text of before said. It
  needs a second parser of the grammar of `mkdemo.py`, in C. One parser stays, the Python one.

**The change.**

1. `Platform/src/plat_script.h` and `plat_script.c`, new, in the library `plat`, with the
   options of new code: `struct plat_script_input` (`i8 avel`, `i8 horz`, `i16 fvel`, `i16
   svel`, `u32 bits`), the constant `PLAT_SCRIPT_QUIT` (`1u << 26`), `b32 plat_script_next(struct
   plat_script_input *out)` and `b32 plat_script_key(struct plat_input_event *out)`. The first
   returns 0 and writes nothing without `DN3D_INPUT`; it reads the variable once, opens the
   file in binary mode, and where it cannot it prints one line on stderr and exits with status
   1; a read of fewer than 10 bytes is the end. The second is 0 until the quit record has been
   given, then 1 with a key down of `0x46` on every second call.
2. `Platform/src/plat_input.c`: `plat_input_next` calls `plat_script_key` first and returns 1
   with its event when it gives one. Its comment in `Platform/src/plat_input.h` says so.
3. `G/game.c`, `faketimerhandler`: the call `getinput(myconnectindex)` becomes a block that
   fills `loc.avel`, `horz`, `fvel`, `svel` and `bits` from `plat_script_next` or else calls
   `getinput`, braces on both branches, under one comment, word for word:
   `// DN3D_INPUT: the next record of the file, in place of getinput`. `#include
   "plat_script.h"` after `plat_clock.h`.
4. `tools/trace/record.py`, new: `record.py SCRIPT OUT [--exe PATH]` records the script and
   writes the port's file to OUT; `record.py SCRIPT --same [--exe PATH]` records it and
   compares the file with what `mkdemo.py` makes of SCRIPT, printing `the same bytes: N` or
   `first difference at offset K`. It reads the script with `mkdemo.parse_script`, writes the
   records of its `tic` lines to a file in a temporary directory with links to the GRP and the
   CON files of the install as `port.py` makes them, and runs the port there with
   `DN3D_INPUT`, `DN3D_UNTIMED=1`, the dummy drivers and a time limit. `volume`, `level` and
   `skill` become `/vN`, `/lN` and `/sN` (`G/game.c:7382-7405`: volume and level from 1, the
   skill as it stands) with `/r`; `name` becomes `PlayerName = "NAME"`, in quotes, `auto_run`
   becomes `RunMode = N` and `aim_mode` `GameMouseAiming = N` (`G/config.c:747`) in a copy of
   `tools/oracle/duke3d.cfg`. What the port cannot be given is refused: an `ffire` other than
   1, and `coop`, `monsters_off`, `respawn_*`, `playerai` or `players` other than what the port
   writes (0, 0, 0, 0, 1); a script whose tics are a multiple of 2520 ("The count 0"); a
   script with no `name`, or with one the port does not record as it stands: a lower-case
   letter, more than 10 characters (`G/game.c:7802-7805`), a `"`. Exit 0;
   2 for a usage error or a refused script, with one line on stderr; 1 when the port fails,
   runs out of time, leaves no file, or `--same` finds a difference. TERM, HUP and INT stop
   the port and remove the directory; so does every other way out.
5. `tools/trace/test_record.py`, new, run by the test `trace_tools` as `test_port.py` is: the
   refusals one by one, the exit statuses with a stand-in for the port (one that fails, one
   that leaves no file, one that sleeps past the limit), and a TERM that leaves no directory
   and no process.
6. `G/global.c:70`: `int BYTEVERSION = 117;` with the comment `// RECON: DUKE3D.H:69`. The
   other `BYTEVERSION_*` stay.
7. `G/game.c`, `opendemoread`: the declarations `fname`, `j`, `dummy` and
   `groupefil_crc32_from_demo` go; the `printf` goes; lines 8532 to 8577 become the five lines
   of `RECON: GAME.C:8532-8536`; the run mode is read into `ud.auto_run` (`8549`); the loop
   reads the aim byte alone (`8558-8559`, no braces); the line before `newgame` is `RECON:
   GAME.C:8562`. The opening through `TCkopen4load` and `ud.playing_demo_rev = ver` stay.
   `opendemowrite`: the checksum block and the `wchoice` write go; the loop writes the aim byte
   alone (`8602-8603`). The comments `FIX_00015`, `00034`, `00062` and `00080` of the two
   functions go with their lines, and no comment is added: the lines are the source's.
8. `tests/demos/walk.txt`, `holo.txt` and `crane.txt`: the line `ffire 1` after `name`, with a
   comment that says why: `ud.m_ffire` starts as 1 (`RECON: CONFIG.C:292`) and the port has no
   switch for it, so a recording says 1.
9. `CMakeLists.txt` and the tests: `plat_script.c` in `plat`; `tests/unit/test_plat_script.c` as
   `plat_script` (a file of records made by the test: each field of each record, then the
   quit record twice, then a key on the second call and none on the first and third) and
   `plat_script_none` (no variable: 0, `*out` untouched, no key), label `unit`. The test sets
   the variable as `tests/unit/test_plat_frame.c` does, lines 13 to 15 of it for Windows.
   For each own line of the corpus `record_bytes_NAME`, label `own`: `record.py
   tests/demos/NAME.txt --same`. `tests/unit/test_demo_version.py` as `demo_version`, label
   `own`, one test: a copy of the demo of `walk.txt` with byte 4 set to 117 gives one trace
   line under `DN3D_TRACE_TICS=1` and the port exits; with 27, 28, 116, 118 and 119 it gives
   none in 6 seconds each.
10. No other file. `tools/check/converge.json` does not change: `game.c` is no file
    `converge.py` compares yet (M3-19) and the line of `global.c` lies inside a hunk.

The commits: the recording and the tests first, the format after. The pull request shows
`ctest -R "^(record_bytes_|demo_version)"` failing on the first and passing on the head.

**Decided by the coordinator.**

- One issue where the draft had two. The draft's test of the recording alone played the
  recorded file and asked for a trace identical to the DOS trace; on `d18054b` that fails for
  `own/holo` and `own/crane` (first divergence at tics 151 and 173, where the port itself
  diverges on those lines today). With the format in the same change the comparison of bytes
  is the proof, and the bytes are those the tests `trace_own/NAME` play already.
- The lines of `FIX_00034` go with the rest: the two functions become the source's text. A
  demo then sets the run mode to 0 as the original does.
- With the 1.4 data the port plays no demo from this change until M4-04: the 1.4 demos are of
  version 116. Measured by the drafting agent: before, 100 trace lines of the 1.4 `DEMO1`;
  with the spike, none. A branch on the version comes after the file has converged (AGENTS.md
  section 5). No test and no line of `tests/corpus-status.txt` plays 1.4 data.
- `ffire 1` goes into the scripts. A switch of the port for the fire mode would be a new
  option.
- `DN3D_INPUT` names a file of records, not a script.

**The count 0.** `closedemowrite` stores the count only when `ud.reccnt` is above 0 after the
last `record` (`RECON: GAME.C:8630-8637`): a recording whose tics are a multiple of 2520 keeps
0 in its first four bytes. Measured by the drafting agent with a script of 2520 tics: the
port's file differs from `mkdemo.py`'s in those four bytes alone; the DOS EXE and the port
both play it as another game than the script's from tic 0 (the same tic 0 line from both,
`seed=854a59ad nspr=1126`, where the script's is `seed=eb1387f9 nspr=632`); and the port ends
with SIGSEGV, because `gameexit` calls `closedemowrite` again with `ud.recstat` still 1 and
`frecfilep` NULL. The original closes a closed stream there, and what its C library does
then is in no source: nobody has read it in the EXE. The file `mkdemo.py` makes of such a
script holds the script's count (M3-02) and the EXE plays it as the script, so a recording of
such a length cannot equal it. This issue changes nothing in `closedemowrite`, `record.py`
refuses such a script, and M3-19 has the note.

**Measured by the drafting agent**, 2026-12-13, on `1f6cf41`, GCC 16.2.1, other agents running:

- The file the port records for the script of `own/walk` is 845 bytes, equal to `mkdemo.py`'s
  (`cmp`), once the script says `ffire 1`. With the recording alone and the format of before
  it is 909 bytes: the version byte 119, 16 bytes after it, 48 bytes after the aim byte; the
  rest of the file is the same bytes.
- On that tree of the recording alone, `ctest -R "^(record_bytes_|demo_version)"` exits 8, both
  tests failed, in 24 seconds; with the format, 0 in 33 seconds.
- The base plays a demo of version 117, 116 and 118 (600 trace lines) and none of 119, 27 or
  28; the spike plays 117 alone.
- `covered.py` on the spike names 11 lines of `G/game.c`: the block in `faketimerhandler`, the
  two lines of the refusal and one of `opendemowrite`. The corpus plays demos and records
  none; a port that refuses is killed and writes no coverage. Under a coverage build the
  recording ran the block 784 times. This issue is no refactor: its tests are the proof.
- A game that records is not the game the EXE has when it plays the file: with the trace
  allowed for a recording, tic 0 differs from the DOS line in `ps` and `spr`. Not looked
  into; `ud.playing_demo_rev` is 0 then and the lines of M3-12 take their other branch. No
  trace of a recording is compared here.
- `PlayerName = DUKE` without quotes is not read, and the port then ends with SIGSEGV in
  `CONFIG_WriteSetup` at exit. Not fixed here; M6-05 has the note.

**By the coordinator**, 2026-12-20, GCC 16.2.1, with the game files, a review and an author
running beside:

- On `d18054b`: `cmake` and the build, then the first `ctest` of the command: exit 8, `No tests
  were found!!!`, 25 seconds in all. The labels `unit|retail|replay|own` hold 155 tests.
- The spike put on `d18054b` (its patch applies), with `ffire 1` in `holo.txt` and `crane.txt`
  and `demo_version` once: `plat_script` 2 of 2; `record_bytes_own/walk`, `holo` and `crane`
  pass in 1.4 seconds each and `demo_version` in 32; the labels, 162 of 164 in 198 seconds,
  the two failures being the play-back tests this text drops. Without them the labels hold
  161 tests.
- `sh tools/oracle/regen.sh --check --only own/` with the three changed scripts: exit 0 in 65
  seconds, `own/walk: identical: 600 tics`, `own/holo: identical: 171 tics`, `own/crane:
  identical: 572 tics`. It starts three emulators at once.
- `converge.py --check`, `status.py --check`, `layers.py` (110 files), `licences.py` (361
  files) and `baseline.py --check d18054b` exit 0. `style.py --check d18054b` exits 1 on the
  spike: two lines of `CMakeLists.txt` over 100 columns (the reason for `--same`) and two
  findings of the rule `type` in `tests/unit/test_plat_script.c`.
- The spike's unit test calls `setenv` and nothing for Windows; `test_plat_frame.c` shows the
  form. The cross build was not run.

**Tested by the acceptance command**, each broken once by the drafting agent on the spike
with a rebuild. Where it says "the play-back test", the failure was seen on the test this
text drops, which started the same `record.py`; the author makes each again and says what
`record_bytes_NAME` shows.

- `avel` and `horz` swapped in `plat_script_next`: `plat_script` aborts; the play-back test
  fails.
- A key on every call of `plat_script_key`, no quit bit at the end, no key after the end:
  `plat_script` aborts for each; the play-back test fails or runs out of time.
- The call of `plat_script_next` in `faketimerhandler` not made: the play-back test runs out
  of time; `plat_script` passes.
- The level of `record.py` one too high: the play-back test fails.
- `BYTEVERSION` 119: `record_bytes_own/walk` and `demo_version` fail and `trace_1.5/demo1`
  runs out of time, the shipped demos being refused.
- The block of checksums written again after the version byte; the `wchoice` write put back;
  `ffire 1` taken out of a script: `record_bytes_NAME` fails for each.
- `opendemoread` accepting 116 as well: `demo_version` fails; the rest passes.
- Each refusal and each exit status of `record.py`, and its removal of the directory on
  TERM: by `test_record.py`, which the author writes; one change for each case.

**Not tested by it:**

- That `opendemoread` reads the run mode into `ud.auto_run` and clears `ud.showweapons` and
  `ud.auto_run`. With the run mode read into a local, and with the last line cut to
  `ud.pause_on = 0`, the command passes. What the lines change is the run mode after a demo,
  which the port writes to `duke3d.cfg` when it exits (`G/config.c:831`); a port stopped by
  `DN3D_TRACE_TICS` writes no configuration (`G/trace.c:452`), so no test here reaches it. The
  proof of those two lines is `RECON: GAME.C:8549` and `8562`.
- The real clock and a keyboard; `DN3D_INPUT` with a demo playing or two players.
- The 1.4 and 1.3D data. `build-clang`, `build-uchar` and `build-mingw` are the author's to
  run where the brief gives them.

**Settled after the author's report, before the review of pull request 213.**

- `fname = firstdemofile;` of `opendemoread` goes with the declaration of `fname`; the two
  calls of `TCkopen4load` stay.
- `RECON: GAME.C:8559` gives `kread` a fourth argument, `,1`. `kread` takes three (`KEN:
  CACHE1D.C:359`): the line of the tree has three.
- `players` other than 1 is refused by `mkdemo.parse_script`, which `record.py` calls:
  `record.py` has no check of its own for it.
- The name. The port writes the name in upper case and keeps 10 characters
  (`G/game.c:7802-7805`), and without a `PlayerName` it writes `XDUKE`. A script with no
  `name`, or with a name those lines change, or with a `"`, is refused as item 4 now says,
  with a case of `test_record.py` for each. Not tested: a name with a space.
- The comment of `plat_input_next` in `Platform/src/plat_input.h` gets the key of
  `plat_script_key` (item 2).
- `record.py SCRIPT OUT` prints `OUT: B bytes` on success. Its time limit is 120 seconds,
  fixed, with a `shortcut:` comment: the scripts of `tests/demos` record in seconds.

**Settled after the first review of pull request 213**, which rejected by row 13 for one
sentence of `tools/trace/record.py`. The answer changes that file alone.

- The docstring of `Failed`. The exception is raised where the port runs past the limit,
  exits with a status other than 0, or leaves no `demo1.dmo`: `main` then prints its text
  on stderr and exits 1. A file that differs under `--same` raises nothing: `first
  difference at offset K` goes to stdout, like `the same bytes: N` and `OUT: B bytes`, and
  the status is 1. The docstring says the first and not the second.
- The comment over `PORT_FIELDS`, "whatever the script says", does not hold for every script
  the tool takes: the port reads `/sN` modulo 5 and sets `respawn_monsters` for 4, and reads
  `/lN` less 1 modulo 11 (`checkcommandline`, `Game/src/game.c`). Seen by the review: a
  script with `skill 4` under `--same` gives `first difference at offset 14`, with `skill 7`
  offset 7, exit 1 each. The comment is reworded so that it holds; the tool refuses no
  such script here (M3-23 adds the two refusals).
- `PLAT_SCRIPT_QUIT` is `(1u << 26)`: item 1 says so now.
- The commits: the tests fail on the first and pass on the head; how many lie between is
  the author's.
- Two lines of `opendemoread` and `opendemowrite` differ from the source on the base and
  are named by no item: `char d[]` where `RECON: GAME.C` has `char *d`. They stay; they are
  M3-19's, which compares the file. The `fullpathdemofilename` block is under "Not here".
- Not tested by the command, each seen by the review as a change that passes: a read of
  fewer than 10 bytes taken as the end (with the test made "no byte read" the six tests
  pass; by hand a file of 25 bytes gives 2 records); the status 1 of `record.py` for a
  signal that comes once the port has ended; the value 120 of the limit, which
  `test_timeout` sets itself.
- `tests/unit/test_demo_version.py` stopped by TERM leaves its port and its directory
  (M11-14).

**Not here:** the DOS side (M3-23); `closedemowrite` and the count 0 (M3-19); `gameexit` and
`playback` (M3-19); `fullpathdemofilename[16]` of `opendemowrite` (`G/game.c:8625`), which a
long directory name overflows; the other readers of `ud.playing_demo_rev` (M3-12); the
savegame and packet lines; `BYTEVERSION` by version (M4-04, M8); the unquoted name (M6-05);
the wait of the exit screen, which the 1.5 EXE ends after 2400 ticks and the tree does not
(`RECON: GAME.C:2129`); a step of a workflow, which is the owner's.

Seen by its second review (pull request 213, accepted, merged as `962c11b`), 2026-12-20, the
same skeptic resumed on an answer in one file:

- The answer changes comments and docstrings of `tools/trace/record.py` and nothing else:
  the code of the two heads is the same without them. The docstring of `Failed`, the comment
  over `PORT_FIELDS` and two more sentences the author reworded hold against the code and
  runs: the port records `respawn_monsters` 1 for the skills 4 and 9 of ten played, and
  `XDUKE` with a configuration that has no `PlayerName`.
- The command on the head: exit 0 twice and once in the merged tree. By the coordinator on
  `master` at `962c11b`: exit 0 in 328 seconds.
- Left as it is: a signal sent in the stretch where `main` has blocked the three and has
  not yet looked is not noted, so the run ends as one without a signal (status 1 with the
  text of `Failed` on stderr, or status 0 with `the same bytes`); a port file that cannot be
  executed ends `record.py` with a traceback and status 1, nothing left behind.
- For M3-23: a script with `skill 4` and `respawn_monsters 1` is refused with
  `respawn_monsters 1: the port records 0`, and for that skill the port records 1.

**Settled when M3-30 was brought to standard**, 2026-12-27: the row of the table above on
`G/global.c:59-68` names M3-18 for the file. Of its seven names `BYTEVERSION_1_3` goes in M3-30, and
`29` and `118` in M3-31; `27`, `28`, `116` and `117` keep their readers (`G/config.c:574-577`,
`G/game.c:616`) and stay with `BYTEVERSION` and `crc32lookup` in the hunk `(file) 96131e39c40f1a66`
of `global.c`, not allowed, for the issues M3-30 names.

## M3-12 Input bits and player fields xDuke added

- Kind: fix
- Depends: M1-16, M3-11
- Traces: unchanged: the corpus is of version 117 and no input of it has bit 6 or 7 (measured)
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py --check && python3 -B tools/trace/status.py --check && python3 -B tools/check/covered.py --reached "Game/src/actors.c:132=p->random_club_frame = 0;" "Game/src/actors.c:147=p->curr_weapon = weapon;" "Game/src/player.c:493=j = aim( s, AUTO_AIM_ANGLE );" "Game/src/player.c:282=sdist = mulscale(dx3,xv,14) + mulscale(dy3,yv,14);" "Game/src/sector.c:2459=p->interface_toggle_flag = 0;" "Game/src/sector.c:2462=p->interface_toggle_flag = 1;" && ctest --test-dir build -L "unit|retail|replay|own" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `actors.c`, `player.c` and `sector.c` hold no line of the four changes xDuke made to the
simulation, so that M3-14, M3-15 and M3-16 start from files that differ from `RECON:` by
spelling and by the changes those issues own. The four changes: the weapon auto-switch flag
(`FIX_00012`, input bit 7, a field of the player record), the auto-aim flag (`FIX_00023` and
`FIX_00039`, input bit 6, a field of the player record, a key that toggles it, a parameter of
`aim`), the toggle keys of `cheatkeys` (`FIX_00040`, a 32-bit `interface_toggle_flag`), and the
tests of `ud.playing_demo_rev` that sent a version 27, 28, 116 or 117 demo around each. After
this change the bits 6 and 7 of the input word are the keys Look_Left and Look_Right, as in the
EXE, in `getinput` and in `processinput` both. One pull request, four commits in the order of
"The change".

Words: `G/` is `Game/src/`, `RECON:` is `build/refs/recon` after `sh tools/check/fetch_refs.sh`.
The tree has no `WW2`, `EDUKE` or `NAM`; each `RECON:` line cited here was read with its `#if`
block, and where a block stands the cited line is in the branch of the 1.5 build (`WW2` and
`NAM` not defined: `RECON: MAKEFILE:56-57`, `GAMEVER.H`).

**What the tree has**, at `13bd57e` (`master` `7e0e3e4` with pull request 213, M3-11, merged),
measured on 2026-12-20, GCC 16.2.1, other agents running on the machine. Pull request 214
(M3-04) has merged since: it moved no line of the places named here and took `actors.c` in
`converge.json` from 26 to 23. Where a count of the drafting agent's tree differs from
today's, "By the coordinator" has today's.

- The 1.5 source has no `weaponautoswitch`, `auto_aim` or `fakeplayer` in `struct player_struct`
  (`RECON: DUKE3D.H:351-408`), and `interface_toggle_flag` is a `short` there (`DUKE3D.H:377`).
  The tree has the three fields at the end of the record and a `uint32_t` toggle flag
  (`G/duke3d.h:463`, `487-497`).
- The 1.5 source gives bit 6 of `input.bits` to Look_Left and bit 7 to Look_Right
  (`RECON: PLAYER.C:2553-2554`, read at `3345` and `3362`). The tree puts the auto-aim flag in
  bit 6 and the auto-switch flag in bit 7 (`G/player.c:1881-1882`), stores both in the player
  record each tic (`2707-2708`), and reads the look keys from the keyboard (`2723`, `2737`)
  unless the demo is of version 27, 28, 116 or 117, when it reads the bits as the source does.
  A game that is not a demo has `ud.playing_demo_rev` 0, so the tree takes the xDuke branch
  in `addweapon`, `aim`, `processinput` and `cheatkeys` there.
- After M3-11 the port plays version 117 and no other (`G/game.c:8539`). Of the tests of the
  demo version only the one for 117 can be true in a demo; 27, 28 and 116 never.
- The corpus (`tests/corpus.txt`: 3 shipped 1.5 demos, 120 replays, 3 own scripts) runs the old
  branches alone. Counted by the drafting agent with a decoder of its own, in each record of
  the three 1.5 demos (2706, 3936 and 3237 records) and the three 1.4 demos (3808, 2162 and
  1657): bits 6 and 7 are never set (0 of 17506 records; the decoder consumed each file to its
  last byte). The 1.3D demos (versions 1 and 2, another header) were not decoded and are not
  played. The scripts of `tests/demos/` use the bits 0, 2, 5 and 24 and the values 1, 4, 32, 36
  and `0x1000000`: no bit 6 or 7. So no corpus input has either bit, and the EXE's look-left
  and look-right lines (`RECON: PLAYER.C:3345-3377`) are run by no corpus demo.
- A game the port records (`DN3D_INPUT`, M3-11) takes the xDuke branches: its inputs come from
  the file, `ud.playing_demo_rev` is 0, `p->auto_aim` is stored as 1 because bit 6 is clear,
  and four of the five calls of `aim` then get 0 for the new parameter (`G/player.c:733`,
  `821`, `1002`, `1093`), where the EXE aims. A game played with the keyboard records bit 6 as
  set (the default of `ud.auto_aim` is 2, `G/config.c:254`) and bit 7 as `ud.weaponautoswitch`,
  and does not record Look_Left or Look_Right: the DOS EXE plays such a demo with the view
  held turned left (`RECON: PLAYER.C:3345-3359`). No test records a game with keys.
- The tree has no size check of `struct player_struct` or of `input`, and writes the first
  as raw bytes: `kdfread(ps,sizeof(ps),1,fil)` and `dfwrite(ps,sizeof(ps),1,fil)`
  (`G/menues.c:343`, `628`); `input` is written as raw bytes by `record` (`G/game.c:8638`, `8650`,
  read at `8762`) and copied in packets. `struct user_defs` is written field by field
  (`G/menues.c:607-750`, `G/game.c:8606-8618`), not whole. Measured with `pahole` on `sector.c`
  built with `-g`: `sizeof(struct player_struct)` is 944 at `13bd57e`; `rotscrnang` is at 800,
  `scream_voice` at 832.
- `python3 -B tools/check/converge.py` at `13bd57e`: `actors.c` 26 (23 today), `player.c` 77,
  `sector.c` 42, `premap.c` 61 hunks (`tools/check/converge.json`). Compiler warnings of the
  three files there (`baseline.py --print`): 230 (233 today), 188, 87; 123 long functions.
- `ctest --test-dir build -L "unit|retail|replay|own" -j8 --no-tests=error` on `13bd57e`: 169
  tests, all passed, exit 0, 312 seconds (load average 37).

**What the original does.** Source lines first; none was checked against the EXE, since the
source rebuilds the 1.5 EXE (AGENTS.md section 3) and no result here depends on the compiled
layout but one, named below.

- `addweapon` takes the weapon, clears `random_club_frame`, sets the holster state, clears
  `kickback_pic` and stores `curr_weapon`, always (`RECON: ACTORS.C:133-154`, `175`, where `155-174`
  is under `EDUKE`). It has no flag that skips the switch.
- `aim(s, aang)` has two parameters and no test before its search (`RECON: PLAYER.C:212`,
  `243-308`); its five callers in `shoot` pass the angle alone (`511`, `777`, `866`, `1067`,
  `1162`; `511` is in the `#else` of `WW2`, `1162` in the `#else` of `NAM`).
- `getinput` builds bit 6 from Look_Left and bit 7 from Look_Right (`RECON: PLAYER.C:2553-2554`).
  Nothing in it toggles an auto-aim mode.
- `processinput` turns the view left when bit 6 is set and right when bit 7 is set
  (`RECON: PLAYER.C:3345-3360` with the `#else` of `WW2` at `3356-3359`, and `3362-3377` with
  `3373-3376`): `look_ang` by 152 and `rotscrnang` by 24, whatever the keyboard or the game
  mode says.
- `cheatkeys` zeroes `interface_toggle_flag` when none of the toggle bits is set, and else, when
  the flag is 0 and bit 17 is clear, sets it to 1 and runs the key (`RECON: SECTOR.C:2438-2443`).
  The flag is a `short` and holds 0 or 1 only.
- The trace sums 2 bytes of the flag at offset 796 of the 911-byte record
  (`tools/trace/psfields.py`, `G/trace.c`): in a demo of 117 the tree stored 0 and 1 too, so
  that column is the same before and after for the corpus.

**The change**, four commits. Each line becomes the `RECON:` text, with the spelling the tree
already uses for the same words (`ACTION` for `BUTTON`, `int16_t`): no rename, no reformatting
of a line the change does not touch, and no comment on a line that becomes the source's text.
Line numbers are those of `13bd57e`; "RECON" is `build/refs/recon`.

Commit 1, `FIX_00012`:

| Place | Text at `13bd57e` | Becomes | RECON |
|---|---|---|---|
| `G/actors.c:125` | `int added_new_weapon = false;` | goes | `ACTORS.C:131-132`: none |
| `G/actors.c:133-137` | comment `FIX_00012`, `if(p->weaponautoswitch)  // Anti antiswitch ordered`, `added_new_weapon = true;` | go | `ACTORS.C:133-138`: the block ends after the `GROW_WEAPON` store |
| `G/actors.c:140-145` and the `}` that closes the block | `if (added_new_weapon==false \|\| ud.playing_demo_rev == BYTEVERSION_27 ... _117 )` with its comment and braces | go; the body (`random_club_frame` to `curr_weapon = weapon`) stays, at the indentation of `ACTORS.C:140-154`, `175` | `ACTORS.C:140-154`, `175` |
| `G/duke3d.h:492-495` | the `FIX_00012` comment and `int32 weaponautoswitch;` of `struct player_struct` | go | `DUKE3D.H:351-408`: none |
| `G/premap.c:525` | `p->weaponautoswitch	 = 0;` | goes | `PREMAP.C` `resetplayerstats`: none |
| `G/player.c:1882` | `loc.bits \|=   ud.weaponautoswitch<<7;` | `loc.bits \|=   ACTION(gamefunc_Look_Right)<<7;` | `PLAYER.C:2554` |
| `G/player.c:2707` | `p->weaponautoswitch = (sb_snum&(1<<7))?1:0;` | goes | none |
| `G/player.c:2730-2744` | `// 1<<7 : ANTIWEAPONSWITCH`, `if( ((ud.playing_demo_rev == ...) && sb_snum&(1<<7)) \|\| (ACTION(gamefunc_Look_Right) && ...) ) {` and its body | `if( sb_snum&(1<<7) )` with the body of `PLAYER.C:3374-3375` | `PLAYER.C:3362-3377`, `3373-3376` |

Commit 2, `FIX_00023` and `FIX_00039`:

| Place | Text at `13bd57e` | Becomes | RECON |
|---|---|---|---|
| `G/duke3d.h:487-490` | the comments and `int32 auto_aim;` of `struct player_struct` | go | `DUKE3D.H:351-408`: none |
| `G/premap.c:526` | `p->auto_aim          = 2;` | goes | none |
| `G/funct.h:201` | `extern short aim(spritetype *s,short aang, short auto_aim);` | `extern short aim(spritetype *s,short aang);` | `FUNCT.H:169` |
| `G/player.c:210` | `short aim(spritetype *s,short aang, short auto_aim)` | `short aim(spritetype *s,short aang)` | `PLAYER.C:212` |
| `G/player.c:236-245` and the `}` before `return j;` (`312`) | `FIX_00015` comment, `if((auto_aim && nHostForceDisableAutoaim == 0)\|\| ud.playing_demo_rev == ...)`, its comment and `{` | go; the `for` loop stays, one tab deeper than the source | `PLAYER.C:243-308` |
| `G/player.c:504`, `733`, `821`, `1002`, `1093` | `aim( s, AUTO_AIM_ANGLE, ps[p].auto_aim!= 0 )` (`504`), `ps[p].auto_aim==2` (the others), `aim( s, 48, ps[p].auto_aim==2)` (`821`) | `aim( s, AUTO_AIM_ANGLE )`, `aim( s, 48 )` | `PLAYER.C:511`, `777`, `866`, `1067`, `1162` |
| `G/player.c:1853-1864` | `FIX_00039` block: `if( ACTION(gamefunc_Auto_Aim) && nHostForceDisableAutoaim == 0) { ud.auto_aim++; ... CONTROL_ClearAction(gamefunc_Auto_Aim); }` | goes | none |
| `G/player.c:1881` | `loc.bits \|=   (ud.auto_aim==2)<<6; // ...` | `loc.bits \|=   ACTION(gamefunc_Look_Left)<<6;` | `PLAYER.C:2553` |
| `G/player.c:2708` | `p->auto_aim = (sb_snum&(1<<6))?2:1; // ...` | goes | none |
| `G/player.c:2717-2728` | `// 1<<6: toggle ud.auto_aim`, `if( ((ud.playing_demo_rev == ...) && sb_snum&(1<<6)) \|\| (ACTION(gamefunc_Look_Left) && ...) ) {` and its body | `if( sb_snum&(1<<6) )` with the body of `PLAYER.C:3357-3358` | `PLAYER.C:3345-3360`, `3356-3359` |

Commit 3, `FIX_00040`:

| Place | Text at `13bd57e` | Becomes | RECON |
|---|---|---|---|
| `G/sector.c:2439` | `uint8_t  playing_old_demo = 0;` | goes | `SECTOR.C:2405-2410`: none |
| `G/sector.c:2459-2480` | `FIX_00040` comment, the assignment of `playing_old_demo`, the `if(!playing_old_demo) { j = ...; sb_snum = j & ~p->interface_toggle_flag; ... }`, the two-branch `if` and `else if` and `if(playing_old_demo)` before the store of 1 | `if( !(sb_snum&(...)) )` `p->interface_toggle_flag = 0;` `else if(p->interface_toggle_flag == 0 && ( sb_snum&(1<<17) ) == 0)` `{` `p->interface_toggle_flag = 1;`; the mask is the source's | `SECTOR.C:2438-2443` |
| `G/duke3d.h:462-463` | `short weaprecs[16],weapreccnt;` and `uint32_t interface_toggle_flag;` | `short weaprecs[16],weapreccnt,interface_toggle_flag;` | `DUKE3D.H:377` |

Commit 4, the counts and the layout checks (new lines, each with its comment word for word):

- `tools/check/converge.json` by `python3 -B tools/check/converge.py --count`: `actors.c` 23 to 19,
  `player.c` 77 to 65, `sector.c` 42 to 40 (`gamedef.c`, `global.c`, `premap.c` unchanged).
- `G/duke3d.h`, after `struct player_struct`, with the comment `// EXE 1.5 player record
  (tools/trace/psfields.py): rotscrnang at 798, scream_voice at 828.` on one line, and these
  three lines:
  `_Static_assert(offsetof(struct player_struct, rotscrnang) == 798, "player_struct offset");`,
  `_Static_assert(offsetof(struct player_struct, scream_voice) == 828, "player_struct offset");`,
  `_Static_assert(sizeof(struct player_struct) == 920, "player_struct size: LP64 and LLP64");`.
- `G/duke3d.h`, after `typedef struct {...} input;`:
  `_Static_assert(sizeof(input) == 10, "input: one record of a demo is 10 bytes");`.

No other file. In particular `tools/trace/psfields.py`, `G/trace.c` and `docs/trace-format.md`
stay: the DOS record is fixed, the trace never held the three fields, and the row of
`interface_toggle_flag` reads 2 bytes of a host field that is now 2 bytes (the `WIDE` check of
`trace.c` holds).

**What stays, and who has it.** Each line that still names the fields compiles and has no effect
on the simulation after this change.

| Place at `13bd57e` | What | Owner |
|---|---|---|
| `ud.auto_aim`, `ud.weaponautoswitch` (`G/duke3d.h:395-396`) | fields of `struct user_defs`; the source has neither | the last of M5-09, M6-05, M3-19 and M10 to remove a line that names them |
| `G/menues.c:2768-2775`, `2808-2815` | the rows WEAPON SWITCH and AUTOAIM of the options menu | M5-09 (the original options menu) |
| `G/config.c:252-254`, `670`, `673-675`, `836-838` | defaults, keys `WeaponAutoSwitch` and `AutoAim` | M6-05 ("Keys xDuke added are not written") |
| `G/_functio.h:95`, `165`, `G/function.h:100` | the key function `Auto_Aim`, now bound to nothing | M6-05 (the file `DUKE3D.CFG`) |
| `G/premap.c:1583-1594` | the two `FTA` of autoaim in `enterlevel` | M3-18 |
| `G/premap.c:527`, `1165`, `1542`, `G/game.c:1152`, `G/duke3d.h:497` | `fakeplayer` (bots): not one of the four changes | M3-18 for the premap lines, M3-19 for `game.c` and the field |
| `G/premap.c:1140-1145` | the one remaining reader of `ud.playing_demo_rev` (`FIX_00080`) | M3-18, which removes the block |
| `G/game.c:8545`, `8851`, `8856`, `G/config.c:256`, `G/duke3d.h:399` | the store, the two clears and the field `ud.playing_demo_rev` | the issue that removes the block above leaves them with no reader: M3-19 for `game.c`, M6-05 for `config.c` |
| `G/game.c:83`, `7203-7205`, `7796-7797`, `7847`, `7971-7974`, `732-735`, `G/menues.c:2772`, `2813`, `G/config.c:837`, `G/premap.c:1589` | `nHostForceDisableAutoaim`, the switch `/disableautoaim` and packet 133 | M10 (netplay), M3-19 for the two stores to `ud.auto_aim` |
| `G/global.c:59-68`, `G/duke3d.h:117-123`, `G/config.c:574-577`, `G/game.c:616` | the `BYTEVERSION_*` variables; `27`, `28`, `116`, `117` still have readers | M3-18, M6-02 to M6-04, M10 |

M3-18 as drafted has the stores of `weaponautoswitch`, `auto_aim` and `fakeplayer` in
`resetplayerstats` as one hunk of its table. After this change two of the three stores are
gone, the field `fakeplayer` and its store stay; its hunk (`premap.c` 61, unchanged by this
change) shrinks to the one store of `fakeplayer`.

**Meeting the other work.** M3-05 (pull request 217) changes line 1516 of `actors.c` and takes
its count from 23 to 22; M3-07 changes `duke3d.h` after `animategoal`, `game.c`, and in
`sector.c` case 23 of `operatesectors` and a comment in `cheatkeys` below the lines of commit
3. This change touches `actors.c` at 125-176. Whoever lands second merges `origin/master` and
recomputes with `converge.py --count` (with M3-05 `actors.c` ends at 18), and line numbers
of `sector.c` and `duke3d.h` given here move by what M3-07 adds. `G/actors.c` keeps the call
`vscrn();` (`FIX_00056`) at the end of `addweapon`: M3-14.

**Measured by the drafting agent**, 2026-12-20, GCC 16.2.1 (Clang 23.1.7), load average 30 to 45,
on a spike of four commits on `13bd57e`, never pushed:

- `ctest -L "unit|retail|replay|own" -j8 --no-tests=error` after each commit: 169 of 169
  passed, exit 0, 321 seconds (commit 1), 332 (2), 325 (3) and 456 (4, with load). The traces
  of the corpus are the same bytes: no line of `tests/corpus-status.txt` changes, and
  `python3 -B tools/trace/status.py --check` exits 0.
- The command with its `covered.py` part last, as the drafting agent had it, on commit 4:
  exit 0, 522 seconds; on `13bd57e` with the spike's `converge.json` and offset checks it
  stops at `converge.py --check`, exit 1 (last bullet).
- Clang (`cmake -B build-clang -S . -DCMAKE_C_COMPILER=clang`, 64 seconds): `ctest -L
  "retail|replay|own"` 133 of 133, exit 0, 170 seconds. `ctest -L selfframes` 3 of 3, 36 seconds.
- `converge.py` before and after: `actors.c` 26 to 22, `player.c` 77 to 65, `sector.c` 42 to 40,
  `premap.c` 61 to 61; `converge.py --check` exits 0 after `--count`.
- `baseline.py --check 13bd57e` exits 0 (`not worse than`); warnings: `sector.c` 87 to 85, every
  other file equal; long functions 123 to 123 (`aim` 105 to 94 lines, `shoot`
  335 to 322, `getinput` 1686 to 1666, `cheatkeys` 494 to 476). `style.py --check 13bd57e`,
  `licences.py` and `layers.py` exit 0.
- `pahole`: `sizeof(struct player_struct)` 944 to 920; `interface_toggle_flag` 4 bytes to 2;
  `rotscrnang` 800 to 798; `scream_voice` 832 to 828; `sizeof(struct user_defs)` 2932 both.
- `covered.py 13bd57e HEAD` exits 1 in 300 seconds and names 11 changed lines that no corpus play
  runs: `actors.c` 141-143 (the holstered branch of `addweapon`, source text re-indented),
  `player.c` 722 and 991 (the calls of `aim` for the two weapons no demo fires as a player),
  `1857` and `1858` (`getinput` builds the bits; a demo does not call it), and `2692`, `2693`,
  `2698`, `2699` (the bodies of look-left and look-right). The proof for those lines is their
  `RECON:` text above, and for the look bodies that no demo has bit 6 or 7. `covered.py
  --reached` on the six lines of the acceptance command exits 0: `actors.c:132` 266,
  `actors.c:147` 266, `player.c:493` 4782, `player.c:282` 17422, `sector.c:2459` 366779,
  `sector.c:2462` 2401 plays of the line.
- A recording with the trace on, which `trace.c` does not do (a local change of the drafting
  agent, `ud.recstat != RECSTAT_PLAYBACK` read as `ud.recstat == 0`, never committed): the
  three scripts of `tests/demos/` recorded by `DN3D_INPUT` and traced. At `13bd57e` and at
  commit 3 `walk` and `crane` give the same 600 and 572 lines; `holo` differs from tic 151 in
  `ps` alone (the key of bit 24 is the first toggle key of the script, and the flag is the one
  `ps` field that changes). All three differ from the committed traces at tic 0 in `ps` and
  `spr`, before and after: a cause that is not these lines and is not looked into
  (M3-19 has the note). So no recorded game is shown equal to DOS by this change.
- Before: the spike's `converge.json` and the two offset checks put on `13bd57e`:
  `converge.py --check` exit 1 (`26 not allowed, committed 22`, `77`, `65`; `42`, `40`) and the
  build exit 2 (`static assertion failed: "player_struct offset"`, twice).

**By the coordinator**, 2026-12-20, GCC 16.2.1, load 20 to 30, on `master` `6271143` with pull
request 213 merged (a local merge, never pushed) and the four changes of the spike applied:

- `converge.py --count` writes `actors.c` 23 to 19, `player.c` 77 to 65, `sector.c` 42 to 40.
- Without the change (`adef182`, a built tree) the command stops at `covered.py`, before
  that makes its coverage build, exit 2 in 8 seconds: `covered.py: Game/src/actors.c:132
  holds '', not 'p->random_club_frame = 0;'`. That is the failing state the pull request
  shows.
- With it: exit 0 in 557 seconds; `converge.py: the counts of tools/check/converge.json
  hold`, `100% tests passed out of 169`, and the six counts 272, 272, 4911, 17943, 375915
  and 2461, which are above the drafting agent's: three replays play further since M3-04.
  With the `covered.py` part last: exit 0 in 681 seconds, the same lines.
- `baseline.py --check` and `style.py --check` against that merge exit 0.
- The cross build (`cmake -B build-mingw -S . -DCMAKE_SYSTEM_NAME=Windows` with the two
  MinGW-w64 compilers, as M2-20 has it) builds: the four assertions hold there.
- Not run by the coordinator: the breaks, Clang, `covered.py BASE HEAD`, the recordings.

**Tested by the acceptance command**, each broken once by the drafting agent on the spike
(commit 4) and put back:

- The block of `FIX_00040` put back in `cheatkeys` (the reverse of commit 3 on `sector.c`):
  `converge.py --check` fails (`42 not allowed, committed 40`); the build and `ctest -L own`
  (7 of 7) pass, since a demo of 117 takes the old branch.
- `player_struct.weaponautoswitch` put back at the end of the record: the build fails
  (`static assertion failed: "player_struct size: LP64 and LLP64"`); converge passes.
- `uint32_t interface_toggle_flag` put back: the build fails on both offset checks and on
  the size check.
- `interface_toggle_flag` stored 0 where the source stores 1 (`G/sector.c:2462`):
  `converge.py --check` fails (`41 not allowed, committed 40`); `ctest -L own` passes 7 of 7, so
  the corpus lines of `own/` do not see it (the full corpus was not run with this break).
- `look_ang -= 153` in the look-left body, which no demo runs: `converge.py --check` fails
  (`66 not allowed, committed 65`); `ctest -L own` passes.
- `ud.playing_demo_rev != BYTEVERSION_117` put back on the first store of `addweapon`:
  `converge.py --check` fails (`23 not allowed, committed 22`; 20 and 19 on today's tree);
  `ctest -L own` passes.
- `converge.json` with 66 for `player.c`: `converge.py --check` fails (`65 not allowed,
  committed 66`).
- The part `covered.py --reached` fails with exit 1 for a line the corpus does not run, and
  with exit 2 for a line that does not hold the text given; neither was broken here.

**Not tested by it:**

- Bit 7 of `getinput` read from `ud.weaponautoswitch` again: broken once, nothing fails (the
  build passes, `converge.py` counts the same hunk of `getinput` as before, which is already
  different from the source by `ACTION` for `BUTTON`, `ctest -L own` passes 7 of 7). The same
  holds for bit 6 and `ud.auto_aim`. What would show it is removing the two `ud` fields (see
  "Decided") or a test that builds the bits of `getinput` from a set of key states.
- That a game played or recorded plays like DOS: no corpus line records or plays with keys, and
  a recording differs from DOS at tic 0 for a reason this change does not touch.
- `1.3D` and `1.4` behaviour of these lines: the 1.4 demos are version 116 and are refused
  (M3-11, M4-04); no branch by version is added.
- The menu, the configuration keys and the netplay lines of "What stays": they are dead code
  after this change and compile.
- The size check of `struct player_struct` is a number for the 64-bit hosts the project builds
  for; the cross build builds it. The number changes when `fakeplayer` goes.

**Not here:** the two fields of `struct user_defs` and the menu, key and configuration lines
that feed them (M5-09, M6-05); `fakeplayer`, the bot code and `FIX_00080` (M3-18, M3-19);
`nHostForceDisableAutoaim` and the netplay lines (M10); the `ACTION` for `BUTTON` spelling
(hunks of M3-15 and M3-16) and the third parameter of `FTA` (M3-25); `FIX_00056`, `FIX_00066`; the
DOS layout of `struct player_struct` in a savegame (M6-02); tic 0 of a recording.

**Decided by the coordinator.**

- The smaller pull request. `ud.auto_aim`, `ud.weaponautoswitch` and the lines that feed them
  stay, dead, with the owners "What stays" names. The break "bit read again from `ud`" stays
  under "Not tested by it".
- The field `ud.playing_demo_rev` with its stores, and the field `fakeplayer`, go in M3-19,
  after M3-18 has removed the last reader of the first. Whoever removes `fakeplayer` changes
  the 920 of the size check.
- The size check is what AGENTS.md section 7 asks of a record written as raw bytes. 920 is
  the size on the 64-bit hosts the project builds for. M6-02 replaces it when a saved game
  gets the DOS layout.
- The comment of the offset checks says what the two lines check and where the numbers
  are from. The drafting agent's said "Fields up to scream_voice lie where the EXE has
  them", which two offsets do not show.
- `covered.py --reached` stands before `ctest` in the command: it reads the text of its six
  lines before it builds, so the command fails in a second on a tree without the change.
- Tic 0 of a game the port records, against the play of its file: not this issue's. M3-19
  has the note.

Known since pull request 221 (M3-07) was merged as `0fca494`, 2026-12-20: it took six lines
out of `Game/src/sector.c` before `cheatkeys` and put four in after the place this issue
changes. Every line number of that file in this text, the two of the acceptance command
among them, is six lower than when the issue was filed: the coordinator applied the four
trial patches on `0fca494` and read the lines again. No other number of this text moved:
that pull request adds 24 lines to `Game/src/duke3d.h` after line 582, below every line
cited here, and changes `Game/src/game.c` line for line. A branch made before the merge
merges `origin/master` before it runs the command.

**Settled after the author's report, before its review**, 2026-12-20, on its head `9488215`
(four commits and two merges of `origin/master`, the last at `138074a`).

- The brace of the `if` taken out of `aim` is line 312 of `G/player.c`; 311 closes the `for`.
  The table said 311; the author took out the right one.
- `RECON: PLAYER.C:3347` and `3364` are the comments `// look_left` and `// look_right`,
  outside the bodies the table names. They do not come: `converge.py` compares no comment.
- The two calls of `aim` (`G/player.c:493`, `722`) keep the tabs the tree has. White space
  is no hunk.
- The break of `uint32_t interface_toggle_flag` fails the size check too.
- Bases. The branch holds pull requests 217, 215 and 221. `baseline.py --check`, `style.py
  --check` and `covered.py` take the merge base, `138074a`: `covered.py` then names the
  eleven lines of this issue and no other, and `baseline.py --check` exits 0. Against
  `962c11b`, which the branch was made from, they also name what pull request 217 brought:
  `actors.c:1500`, and `Game/src/actors.c: warnings 233 -> 234`. The failing run of the
  unchanged tree is on `962c11b`, with the two `sector.c` lines as the command had them
  then (2465, 2468): it stops at `actors.c:132`, before either is read.
- The command on that head, by the author, twice: exit 0. Both runs: 272, 272, 4911, 17943,
  375915 and 2461 plays of the six lines, in the command's order, and `100% tests passed
  out of 169` (read by the coordinator in the author's two logs). The plays under
  "Measured" are of the corpus before pull requests 213 and 214 added to it.

**Seen by its review** (pull request 227, accepted and merged as `cc86199`), 2026-12-20:

- The command: exit 2 on `base` at `covered.py` (`Game/src/actors.c:132 holds ''`); exit 0
  twice on the head (601 and 558 seconds) with the six counts above and 169 tests. Two
  pull requests merged under the review (224, 222): the merged tree was made and run three
  times, the last with 170 tests.
- The 126 traces of the port are the same bytes on `base` and on the head, with GCC and
  with Clang. By the hash of each hunk, 4, 12 and 2 hunks went, each a row of the tables,
  and none is new.
- Nine breaks, each failing as "Tested" says. The one of `covered.py --reached` with exit 1
  was made in the command: its third argument names line 722, which holds the same text
  and which no play runs. No single change of the tree gives that state.
- By the coordinator on `master` at `cc86199`: the command, exit 0 in 495 seconds, the
  six counts as above, `100% tests passed out of 170`.
- Two sentences of this text are inexact, and stay as they were reviewed:
  - "Measured" names two long functions one function off. 335 to 322 lines is `getinput`,
    1686 to 1666 is `processinput` (on `cc86199`: lines 1789-2111 and 2326-3992 of
    `Game/src/player.c`); `shoot` has 803.
  - "What stays" says each line that still names the fields has no effect on the
    simulation. The first `FTA` of autoaim in `enterlevel` (`Game/src/premap.c:1581-1585` on
    `cc86199`) has one: with `AutoAim = 1` in the configuration and `ud.recstat` other than 2
    it shows a quote, which writes `fta` and `ftq` of the player, and the quote says "Bullet
    only" where every weapon aims now. The default is 2 (`Game/src/config.c:254`) and a
    playback has `ud.recstat` 2: no corpus line reaches it. Read in the code, not run.
    M3-18, which owns the lines, has the note.
- Notes, left as they are. Six blank lines went beside lines the tables name; in `actors.c`
  and `player.c` what is left is the source's text. The pull request's text gives
  "2459-2462" over five lines (2458-2462) and names one of its two merges. The comment of
  `Game/src/menues.c:2771` ("Autoaim mode can now be toggled") stands in a file this change
  may not touch: M5-09 has the note.

**Settled when M3-30 was brought to standard**, 2026-12-27: the row above on the `BYTEVERSION_*`
variables names M3-18; the file is M3-30's and the two names without a reader are M3-30's and
M3-31's, as the note at the end of M3-11 says.

**Settled when M3-31 was brought to standard**, 2026-12-27: the row of the table of "What stays" on
`G/premap.c:1140-1145` gives the block of `FIX_00080` to M3-18, and so do "Not here" and the second
item of "Decided by the coordinator". M3-31 removes the block and the bot names of
`resetpspritevars`, and with them the last reader of `ud.playing_demo_rev`; the store of
`fakeplayer` in `resetplayerstats` and the two `FTA` of autoaim stay M3-18's.

## M3-13 Map load leaves memory as the original does

- Kind: fix
- Depends: M1-27, M3-25, M3-27
- Traces: may change: the mask of sprite byte 19 goes, so the checksum `spr` of a tic (in a short trace, the line of the tic) changes wherever a live sprite holds a nonzero byte 19: 43 reference traces are written again by the EXE of their version (36 of 1.5, 4 of 1.4, 2 of 1.3D, `own/walk`), and the port's traces of the 37 it plays change the same way; no other checksum changes and no line of `tests/corpus-status.txt` moves
- Acceptance: `sh -c 'python3 -B tools/trace/test_tracelib.py -k test_sprite_filler_kept && ! grep -E "memset\((sprite|sector|wall)," Engine/src/engine.c && cmake -B build -S . && cmake --build build -j8 && sh tools/oracle/regen.sh --check --only own/walk && ctest --test-dir build -L "retail|replay|own|unit" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: the trace compares byte 19 (`filler`) of every live sprite, and `loadboard` leaves
`sprite[]`, `sector[]` and `wall[]` as the EXE leaves them, so that the port's byte equals the
EXE's without a mask. A stronger check, not a weaker one. This text replaces the paragraph
written before anything was measured.

This issue is for the author who has read AGENTS.md and this text and nothing else. Measured by
a drafting agent on 2026-12-20 on `50294ad`, and by the coordinator on 2026-12-20 on the code of
`77e2d78` and on 2026-12-27 on `master` at `5ae91a2` (the code of `6eb369b`: pull requests 239,
241 and 242 are merged), GCC 16.2.1, Python 3.14.10, with the game files and the EXEs under the
emulator. No byte of a game file is in this text: a value named here is a count, a tic, an
address, a line number or a status.

**What the tree has**, at `5ae91a2`, and the same at `5ad4c45` (pull request 244, merged since,
changes none of these files).

- `E/engine.c:3194-3205`, at the top of `loadboard`: an empty line, eight comment lines that
  start `// FIX_00058:`, and three statements, `memset(sprite, 0, sizeof(sprite));`,
  `memset(sector, 0, sizeof(sector));` and `memset(wall, 0, sizeof(wall));`. No other `memset`
  of the three arrays stands in `E/` or `G/`.
- `G/trace.c:105`, in the fields of a sprite: `X(filler, 1, 1, M)`. `M` is `FIELD_MASKED` and
  `K` is `FIELD_KEPT` (`G/trace.c:53-54`): the port leaves byte 19 of a sprite out of `spr`.
- `tools/trace/tracelib.py:42-50`, `canon_sprite`: two lines of the docstring on `filler (19)`
  (44-45) and the statement `b[19] = 0` (50): the same mask on the EXE's side.
- `tools/trace/test_tracelib.py`: `test_sprite_filler_always` (45-48), and the sets of changed
  bytes that hold 19 (lines 54, 63, 468 and 473).
- `docs/trace-format.md:31` and `43`, `docs/evidence/README.md:190` and `198-199`: the mask
  and the reason given for it.
- `G/game.c:7721-7723` (`compilecons`) sets `mymembuf`, `labelcode` and `label` to `hittype`,
  `sector` and `sprite`, as the source does. No line of `G/` or `E/` stores to the `filler` of
  a sprite but the map reader (`E/engine.c:3289`).

**What the original does.**

- The CON compiler keeps its tables in the game's arrays: `RECON: GAME.C:7774-7776` (2003:
  `GAME.C:7107-7109`) sets `mymembuf` to `hittype[]`, `labelcode` to `sector[]` and `label` to
  `sprite[]`. `getlabel` writes the text of label `labelcnt` at `label[labelcnt<<6]`, 64 bytes
  apart from `sprite[0]` on (`RECON: GAMEDEF.C:5100`, `5102`; `labelcnt` starts at 0, `8879`),
  and `loadefs` reads the CON file to `mymembuf` (`RECON: GAME.C:7782`, `GAMEDEF.C:8859`,
  `8864`).
- `loadboard` (`build/refs/recon-build/ENGINE.C:3012-3054`) clears the three `show2d` arrays
  (3027-3029) and none of `sprite[]`, `sector[]` and `wall[]`: it reads `numsectors`,
  `numwalls` and `numsprites` records over the start of each (3037-3044). A slot from
  `numsprites` on keeps what it held.
- No statement of the 1.5 build names the field. The source's two stores to a `filler`,
  `RECON: GAMEDEF.C:3707` (a sector's) and `3856` (a sprite's), lie in the block `#if
  (APPVER_DN3DREV >= AV_DR_EDK20021)` of `GAMEDEF.C:372-4240`, which 1.5 does not compile; that
  block lies under `#ifdef WW2` (`GAMEDEF.C:370-4935`), which the 1.5 build does not define
  (`RECON: MAKEFILE:56-57`; added on 2026-12-27 from the author's report). The declarations
  are `RECON: BUILD.H:61` and `110`. `EGS` (`RECON: GAME.C:3209-3287`) sets the
  fields of the sprite it makes one by one, and not this one.
- So byte 19 of a sprite is what its slot held when the sprite was made: a map's byte where a map
  load has filled the slot, a saved game's where the load of a game has (`loadplayer` reads all
  `MAXSPRITES` records, `RECON: MENUES.C:368`, in no preprocessor block; `G/menues.c:334`; added on
  2026-12-27 from the first review; no test loads a game), else what the compiler left.
- `saveplayer` reads `actorscrptr[PN]` for every `i` below `MAXSPRITES`, live or not (`RECON:
  MENUES.C:773`, `799`; `G/menues.c:688`, `714`). That read is the reason `FIX_00058` gives
  for the clearing. No demo reaches it.

**Measured by the drafting agent**, 2026-12-20, on `50294ad`, from dumps of the arrays of the
port and of the EXE under the emulator, which lay in its scratch directory and are deleted;
the coordinator did not measure these again.

- Before the first `loadboard`, `sprite[]` of the EXE and of the port are the same 180224
  bytes and `wall[]` is all 0 in both. `sector[]` differs in 960 bytes, all in the first
  7180: words of `labelcode`, addresses of DOS in the EXE and indexes in the port.
- EXE, at `loadboard`, at `prelevel` and at nine tics of `own/walk` (two runs), `1.5/demo1`,
  `1.5/demo2` on E3L5 and `own/crane`: every slot the map filled holds the map's byte, and
  byte 19 of every other slot is the byte it held before the load, for all 4096 slots at
  every stop. The two runs of `own/walk` give the same three arrays at every stop.

**Measured by the coordinator.**

- 2026-12-20, steps 1 to 6 on the code of `77e2d78`: `sh tools/oracle/regen.sh`, whole, four
  emulators at a time (`JOBS` of `tools/oracle/regen.py`), under a load of 30 to 50: exit 0 in
  5683 seconds, 135 runs. 43 files under `tests/traces/` change, 50742 lines in all, and `git
  status` names no other file:
  - 1.5, full traces: `demo1` (1163 of 2706 lines, the first at tic 85) and `demo3` (1552 of
    3237, tic 213). `demo2` stays.
  - 1.5, short traces, 34 replays: `demo1` on E1L1, E1L7, E1L8, E2L10, E3L4, E3L5, E3L6,
    E3L9, E3L10, E4L2, E4L6, E4L7; `demo2` on E1L8, E2L5, E2L9, E3L4, E3L5, E3L6, E3L9,
    E3L11, E4L2, E4L6, E4L7, E4L9; `demo3` on E1L1, E1L7, E2L10, E3L3, E3L5, E3L9, E3L10,
    E3L11, E4L6, E4L9.
  - 1.4: `demo1` and its `+grpcon` line (3216 of 3808, tic 164), `demo3` and its `+grpcon`
    line (307 of 1657, tic 184).
  - 1.3D: `demo1` (4324 of 7031, tic 2235) and `demo2` (the same 4324 lines: see "Found on
    the way").
  - `own/walk`: 388 of 600, tics 212 to 599.

  In the nine full traces the changed lines differ in `spr` and in nothing else. The 92 other
  files are the committed bytes. On that tree `ctest -L "retail|replay|own|unit" -j8` passes,
  174 of 174: without the mask the port's trace equals the EXE's on each of the 127 lines it
  plays (123 of 1.5 and the 4 of `own/`).
- 2026-12-27, the same change and the same 43 files carried onto `5ae91a2`, where they apply
  as they are. With the 43 files and steps 2 to 6 but without step 1, `python3 -B
  tools/trace/port.py NAME` exits 1 with `first divergence at tic 212: spr differ` for
  `own/walk`, `at tic 85` for `1.5/demo1` and `at tic 213` for `1.5/demo3`, and exits 0 with
  `identical: 572 tics` for `own/crane`. That is the failing state: the port diverges from
  DOS where the mask hid it.
- The command: on `5ae91a2` and on `5ad4c45` exit 5 at once, at its first part, which prints
  `NO TESTS RAN`: the test it names does not exist yet. With the change exit 0 twice, in
  232 and 211 seconds, each with `own/walk: identical: 600 tics` from `regen.sh --check` and
  `100% tests passed out of 174`; `git status` clean, `TMPDIR` empty and no emulator left
  after each. Carried onto `5ad4c45`, where the change and the 43 files apply as they are:
  exit 0 once more, in 222 seconds.
- The breaks, each alone in a tree of its own, with a control before and after in which every
  part passes: under "Tested by the acceptance command".

**The change.** One pull request: 7 files, and the 43 trace files the EXE writes anew.

1. `E/engine.c`: lines 3194-3205 of `loadboard` go: the empty line, the eight comment lines
   and the three `memset`s. No comment is added: the function then clears what the source's
   clears.
2. `G/trace.c:105`: `X(filler, 1, 1, M)` becomes `X(filler, 1, 1, K)`.
3. `tools/trace/tracelib.py`: lines 44-45 of the docstring of `canon_sprite` (the two lines
   on `filler (19)`) and line 50, `b[19] = 0`, go. Nothing is added.
4. `tools/trace/test_tracelib.py`: `test_sprite_filler_always` becomes
   `test_sprite_filler_kept` and its assertion `self.assertEqual(T.canon_sprite(s, 0)[19],
   0xaa)`; line 54 expects `{23} if zeroed else set()`; line 63 `<= {34, 35}`; line 468
   `set()`; line 473 `{23}`.
   Added after the first review: the comment of line 471 loses its word `too`, which counted byte
   19, and reads
   `# picnum 1405: yoffset is masked; flipping the picnum bytes themselves still shows`;
   in the docstring of `Masks`, line 16, the words `the issue's table` become `docs/trace-format.md`
   (the line then has 100 columns): the table of M1-01 keeps its row of byte 19 as a record, and the
   file's is the one the tests hold.
5. `docs/trace-format.md`: line 31 loses the words `` `filler` 19, `` and the row of line 43
   goes.
6. `docs/evidence/README.md`: the row of line 190 goes, and lines 198-199 become this
   paragraph, word for word; its line breaks are yours (the file has no fixed width, so the
   counts of your diff for this file can differ from the trial's 3 added and 3 removed; the
   trial's whole diff of the six files is 11 added and 27 removed):
   ``The sprite `filler` byte is not masked since M3-13. No statement that the 1.5 build
   compiles names it, so on DOS and in the port a sprite keeps the byte its slot held: a
   map's byte where a map load has filled the slot, a saved game's where the load of a game
   has (`RECON: MENUES.C:368`), else what the CON compiler left, which keeps its label text
   in `sprite[]` (`RECON: GAME.C:7776`).``
   These are the words since the first review: the paragraph it read said `writes it` and did not
   name the load of a game.
7. The traces: `sh tools/oracle/regen.sh`, whole, once, on the tree of steps 1 to 6 (about 95
   minutes; it starts four emulators at a time itself). It rewrites the files whose bytes
   differ: the 43 named above and no other. Commit them. The coordinator holds them against
   its own 43 before the review starts.
8. `tools/oracle/selftest.sh:14` (added after the first review): `spr=52aafd9f` becomes
   `spr=006322e8`, the checksum of tic 299 as the EXE gives it without the mask, which is that of
   line 300 of the new `tests/traces/1.5/demo1.trace`. Line 12, tic 0, stays: line 1 of that trace
   does not change.

Do not rename, do not reformat. `docs/evidence/1a-departures.md` stays: it is the audit of its
day.

**The proof** (AGENTS.md section 5, a fix toward vanilla). The mask hid the divergence, so no
corpus line diverged while it stood. The pull request shows the failing state first: steps 2
to 7 without step 1, and `python3 -B tools/trace/port.py own/walk` with its `first divergence
at tic 212: spr differ` and exit status 1; then the same with step 1, `identical: 600 tics`
and exit status 0. It shows `git status` after the whole `regen.sh` (the 43 files), the lines
of "What the original does" beside the tree's lines, those of every bullet (`RECON: MAKEFILE:56-57`,
`MENUES.C:368`, `773` and `799` among them), `sh tools/oracle/selftest.sh` on its head with its last
line and exit status, and the command twice. `python3 -B
tools/trace/status.py --improved BASE` exits 1 with `status.py: no line better than in`: every
line of the status file says `equal` before and after, because the mask hid the divergence.
That is not a line made worse; the pull request shows it with its exit status.

**Tested by the acceptance command**, each thing with the single change that breaks it and
what then fails (the coordinator's runs on `5ae91a2` with the change):

- The EXE's side keeps the byte: `b[19] = 0` put back into `canon_sprite`: the first part
  exits 1, `AssertionError: 0 != 170`. (The whole `test_tracelib.py` then has five failures.)
- `loadboard` clears none of the three: `memset(sprite, 0, sizeof(sprite));` put back, or the
  one of `sector`, or the one of `wall`: the second part prints the line and the command
  stops, exit 1.
- The port's side keeps the byte: `K` written `M` again at `G/trace.c:105`: after the build,
  `ctest` ends with `37 tests failed out of 174`, exit 8: the `trace_` tests of the 37
  changed lines the port plays; `1.5/demo1` says `first divergence at tic 85: spr differ`
  and `1.5/demo3` the same at tic 213.
- The port's bytes are the EXE's: the `memset` of `sprite` put back, with the second part
  left out of the command: after the build, `ctest` fails the same 37 of 174, exit 8.
- The committed reference of `own/walk` is the EXE's: one digit of `spr` at tic 300 changed
  in `tests/traces/own/walk.trace`: `sh tools/oracle/regen.sh --check --only own/walk`
  exits 1 with `own/walk: first divergence at tic 300: spr differ`.

**Not tested by it**:

- The 42 other changed references against the EXE: the command plays `own/walk` alone under
  the emulator. The author's whole `regen.sh` writes them, the coordinator holds them against
  its own, and the skeptic runs `sh tools/oracle/regen.sh --check`, whole, once.
- The `memset`s of `sector` and of `wall` beyond the `grep`: with both put back and the
  second part left out, `ctest` ends with `100% tests passed out of 174`, exit 0: no corpus
  line reads what they clear. The 960 bytes of `sector[]` that differ between the EXE and
  the port (above) are not compared: `sec` covers `numsectors` records.
- The lines of 1.4 and of 1.3D in the port: it does not play them yet (M4, M8). Their new
  references are what the EXE of their version gives. Where the 1.3D EXE keeps its labels was
  not read in it, and nothing of this change depends on it.
- `saveplayer`: with the clearing gone, `actorscrptr[PN]` is read for slots that hold label
  text (`G/menues.c:688`, `714`), as on DOS. No test saves a game. The drafting agent saw
  `saveplayer` end in a fault with and without the clearing; the coordinator did not run it.
  M6-02 owns the function.
- `tools/oracle/selftest.sh`: the command does not run it (three runs of the emulator). The first
  review saw it exit 0 on `582a770` and 1 on `97f60cd`, with `selftest: FAIL: tic 299 is:` and the
  EXE's line, which has `spr=006322e8`. The coordinator ran it on the code of `97f60cd` with step 8:
  exit 0 in 51 s, `selftest: ok, 300 tics, tic 0 and tic 299 as expected, both runs equal`. The pull
  request shows the author's run, and a review runs it (SKEPTIC step 4).
- The two documentation files: no test reads them.

**Not here**:

- The mask of `hittype[].ang` while `extra` is below 0, which is of the same family: its own
  issue, not written.
- The docstring of `canon_hit` in `tools/trace/tracelib.py`, where it speaks of label text.
- Any 1.3D or 1.4 branch.

**Decided by the coordinator.**

- The command plays one line under the emulator, `own/walk` (three minutes), where the whole
  `regen.sh --check` takes an hour and a half. The whole regeneration is run three times in
  all: by the coordinator (done), by the author (step 7) and by the skeptic.
- No comment replaces `FIX_00058`: the code is the source's text, and this text holds the
  reasons.

**Found on the way**, and not part of this issue: the committed `tests/traces/1.3d/demo2.trace`
equals `tests/traces/1.3d/demo1.trace` on its first 7031 lines in every checksum but `sec` and
`wal`: the 1.3D EXE plays `DEMO1.DMO` in both runs. M8-12 owns it. Step 7 writes the file again
as the oracle gives it today.

**Sentences elsewhere that this text overtakes**, records of their day that stay as written:
the row of the sprite's byte 19 in the mask table of M1-01 (`docs/backlog/M01-oracle.md`),
`FIX_00058` in `docs/evidence/1a-departures.md`, the line of tic 299 that M1-03 records
(`docs/backlog/M01-oracle.md:140`), and the old text of this issue.

**Started on `582a770`**, 2026-12-27; its code is the code of `5ad4c45`.

**Settled after the first review** (pull request 253 on the head `97f60cd`, rejected on 2026-12-27
by rows 13 and 6; the coordinator, who reviewed no round, wrote this). Row 13: step 4 gave the lines
of `tools/trace/test_tracelib.py` that change and no words for the comment of line 471, whose `too`
the change makes false: the cause was this text, and step 4 now has the words. Row 6: the pull
request's text did not show the lines of the last bullet of "What the original does" nor
`RECON: MAKEFILE:56-57`, which this text gained after the author began: "The proof" now names them.
Three notes of the verdict are settled here too. `tools/oracle/selftest.sh:14` held the checksum of
tic 299 with the mask, so the script failed on the head: step 8, and the count of files is 7. The
docstring of `Masks` named a table that keeps the row: step 4. The paragraph of
`docs/evidence/README.md` named two sources of the byte where the source has a third, the load of a
game, and said `writes it` of a field that whole records are read over: step 6 has new words. The
review's sweep (`git grep -nE` for `spr=` and eight hex digits outside `tests/traces/`) found the
old checksum in no other tool; the coordinator ran it again on `97f60cd` with the same result. The
acceptance command does not change.

**Seen by its review** (pull request 253 on the head `4c7d915`, second round, accepted and merged as
`7cb60a0`), 2026-12-27: nothing against the change. The command by the coordinator on `master` at
`7cb60a0`: exit 0 once, in 275 seconds, with `own/walk: identical: 600 tics` and
`100% tests passed out of 178`; `sh tools/oracle/selftest.sh` there: exit 0 in 52 seconds, its last
line `selftest: ok, 300 tics, tic 0 and tic 299 as expected, both runs equal`; `git status` clean
and `TMPDIR` empty after each.

- The answer is three files: line 14 of `tools/oracle/selftest.sh` alone, lines 16 and 471 of
  `tools/trace/test_tracelib.py`, and the paragraph of `docs/evidence/README.md`, word for word step
  6. The review read the source for the name `filler`: no statement that the 1.5 build compiles
  names it, and whole records are written into `sprite[]` at `build/refs/recon-build/ENGINE.C:3044`
  and at `RECON: MENUES.C:368` alone.
- On `4c7d915`: the command twice, exit 0 in 289 and 227 seconds with 174 tests; the 127 traces the
  port writes have the checksums of those of `97f60cd`; `build-clang` and `build-uchar` 174 of 174,
  `build-mingw` under Wine 166 of 166; `test_tracelib.py` 53 tests; `tools/oracle/roundtrip_test.sh`
  eight lines `ok`. With `b[19] = 0` back in `canon_sprite` the command stops at its first part with
  `AssertionError: 0 != 170`. In the merged tree on `97763d7` the command passes with 178 tests, and
  the tests of `selfframes` and `exeframe` pass.
- From the first round stand, the answer changing no file they read: the whole `regen.sh --check`
  (5652 s, 135 lines `identical`, on `97f60cd`), six of the seven breaks, the failing state and the
  two plays under gdb.
- Two notes. The author ran the whole `regen.sh` of step 7 on the tree of steps 2 to 6, where this
  text says after steps 1 to 6: the oracle reads no C file, so step 1 does not change what step 7
  writes, and the review's whole `--check` ran on a head that has step 1. The lines this text gives
  for `saveplayer` (`G/menues.c:688`, `714`) are those of its base: on `master` since pull request
  257 they are 687 and 713.
- Not checked by the review: the load of a game and `saveplayer` (no test loads or saves a game);
  the memory of the EXEs (nothing dumped or disassembled in the review); the lines of 1.4 and 1.3D,
  which the port does not play.

## M3-14 Converge actors.c as far as the rules go

- Kind: fix
- Depends: M1-16, M3-04, M3-05, M3-06, M3-12, M3-25
- Traces: unchanged: the lines that go are dead (`VOLUMEONE`), a `case` no sprite of the corpus reaches (tile 3999), a call that changes drawing state only (`vscrn`) and declarations; every line of the corpus stays `equal`
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && ! python3 -B tools/check/converge.py Game/src/actors.c | grep -E "^Game/src/actors\.c ((addweapon|checkavailweapon|ifhitbyweapon|moveeffectors|moveexplosions|movestandables|movetransports|moveweapons) |movesprite (e710ef395f09d5a2|6e2a0debb3530911))" && python3 -B tools/check/converge.py --check && ! grep -q "l not defined here" Game/src/actors.c && python3 -B tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own|unit|selfframes" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `Game/src/actors.c` equals `RECON: ACTORS.C` built as 1.5, apart from hunks on
`tools/check/allowlist/actors.c.txt`, each with one of the five reasons of AGENTS.md section 5
and a citation, and apart from 2 hunks that no reason of the five fits (listed under "What
stays"). The count of `actors.c` in `tools/check/converge.json` falls from 14 to 2; M3-25,
merged before this issue starts, took it from 17 to 14. This issue does not reach `--zero`:
one of the 2 is M3-20's (the engine's `tilesizy[]`) and one is M3-29's (the byte the source
reads of `numenvsnds`). The text of M3-14 that stood before said `--zero`; it was written
before anything was measured. The rulings of the coordinator apply: `pointer` only for a
pointer the EXE keeps in 32 bits, `version` only for a branch that cites an EXE address, `bug`
only with an address. The proof is `converge.py --check` with the committed count, the list of
functions that have no hunk left, and the traces.

This issue is for the author who has read AGENTS.md and this text and nothing else.

**What the tree has**, at `f6ade41` (`master`), measured by the drafting agent on 2026-12-20,
GCC 16.2.1, Clang 23.1.7. `G/` is `Game/src/`, `RECON:` is `build/refs/recon` after
`sh tools/check/fetch_refs.sh`. Each `RECON:` line cited was read with the preprocessor lines
above it (the drafting agent listed every `#if`, `#ifdef`, `#ifndef`, `#else` and `#endif` of
`ACTORS.C` with `awk`; the list is in the notes): no cited line lies under `WW2`, `EDUKE` or
`NAM`; `RECON: ACTORS.C:237-239` lies under `#ifdef VOLUMEONE`, which the 1.5 build does not
define (`RECON: DUKE3D.H:45` has it commented out), and so is not in the text `converge.py`
compares; `RECON: ACTORS.C:155-176` is an `EDUKE` block inside `addweapon` that no row cites.
M3-25 is merged when this issue starts: it took the third argument from the three calls of
`FTA` in this file, rows 6, 8 and 9 of the table, each on its own line, and nothing else of
`actors.c`; no line number below moves.

- `python3 -B tools/check/converge.py Game/src/actors.c` prints `17 not allowed, 14 allowed`
  (`14 not allowed, 14 allowed` once M3-25 is merged); `tools/check/converge.json` holds 17;
  `tools/check/allowlist/actors.c.txt` has 13 lines (the
  line of `f1d598e661eaccd5` allows two hunks, so 31 hunks in all). Of the 14 allowed hunks
  none changes: they are the `krand` calls in the EXE's order (`bug`), `MOVESTANDABLES_L_ON_ENTRY`
  and `MOVEEFFECTORS_Q_ON_ENTRY`.
- The file has no word of the compiled script. `grep -n
  "script\|insptr\|moveptr\|actionptr\|aiptr\|scrptr"`
  finds no line in `G/actors.c` and none in `RECON: ACTORS.C`. So the note of M3-14 on
  `script_read` and `script_from_word` has no line to serve here: no hunk of this file reads a
  word of the script as an address. The only pointer kept in a 32-bit word is SE 21 of
  `moveeffectors` (`RECON: ACTORS.C:6599-6615`, `G/actors.c:6553` on `f6ade41`): the tree has
  `(int32_t)` where the source has `(long)`, the tool reads the two as one spelling, and there
  is no hunk. M3-22 owns it.
- The sound calls (`FX_SetReverb`, `FX_VoiceAvailable`, `FX_StopAllSounds`) are the source's
  text in the tree; the file has no call into the timer and none into SDL. No hunk is of the
  reason `platform`.
- `python3 -B tools/check/baseline.py --print` gives `Game/src/actors.c warnings 234` and 123 long
  functions in all.
- Clang, `-Wuninitialized -Wsometimes-uninitialized -Wconditional-uninitialized` on
  `G/actors.c`, finds one read of a local before a write: `p` of `movestandables`
  (`RECON: ACTORS.C:1648` reads `ps[p].i`, `1649` writes `p`). The tree has the same two lines
  and the source declares `p` without a value: no hunk. It stays with M3-28. The tool's list
  is not a proof that no other exists.

**What the original does**, hunk by hunk. The table has one row per hunk, in the order
`converge.py` prints them at `f6ade41`, 17 rows. Class: 1 a spelling that compiles on 64 bits to
what the source's text does; 2 a pointer the EXE keeps in 32 bits; 3 a call into the platform
layer; 4 a change of behaviour the tree made; 5 code the source has and the tree lacks; 6 an
original bug that needs explicit code on 64 bits. A hunk with one line of class 4 is class 4.
"G/" is the line of `f6ade41`; End says what the hunk is after this issue.

| # | Unit | Hash | G/ | What differs | Class | End | RECON: |
|---|---|---|---|---|---|---|---|
| 1 | (file) | 084edd70faad4e5b | 29-30 | `extern i32 numenvsnds;` and a definition `u8 actor_tog;` where the source has `extern u8 numenvsnds, actor_tog;` | 1 | `actor_tog` becomes `extern`; the hunk stays, no reason (M3-29), as 624d1997 | 38 |
| 2 | addweapon | d7461be198cb84c1 | 160 | call `vscrn();` (`FIX_00056`) at the end | 4 | goes | 131-188 |
| 3 | checkavailweapon | 90c26c5955492169 | 211-212 | `if (VOLUMEONE) if (weap > 6) continue;` | 4 | goes | 237-239 |
| 4 | ifhitbyweapon | 10fd644d9f2bb0a4 | 1041 | local `k` missing | 1 | goes | 1038 |
| 5 | ifhitbyweapon | a5af649f584a7d27 | 1073-1074 | braces round the store to `frag_ps` missing | 1 | goes | 1070-1074 |
| 6 | ifsquished | d6228c3eeebfa64d | 413 | third argument `0` of `FTA` | 4 | gone before this issue (M3-25) | 452 |
| 7 | moveeffectors | 25525fcb440a61e5 | 5238-5239 | `(char *)` casts of `tempbuf` in `sprintf` and `gameexit`; `%d` for `%ld` | 1 | the casts go; `%d` stays `type` (9d628a9f) | 5284-5285 |
| 8 | moveeffectors | 88056374d7cc1984 | 5822 | third argument `0` of `FTA` | 4 | gone before this issue (M3-25) | 5868 |
| 9 | moveeffectors | a185ca67fa97e407 | 6440 | third argument `0` of `FTA` | 4 | gone before this issue (M3-25) | 6486 |
| 10 | moveexplosions | 781f14609709c9b5 | 4460 | local `k` missing | 1 | goes | 4507 |
| 11 | moveexplosions | a8e36f81983b8d55 | 4588 | extra `case FRAMEEFFECT1_13CON:` (`FIX_00037`) | 4 | goes | 4634 |
| 12 | movesprite | e710ef395f09d5a2 | 610 | return type `int` written | 1 | stays `type` (e710ef39) | 649 |
| 13 | movesprite | 6e2a0debb3530911 | 613 | local `a` missing | 1 | goes | 652 |
| 14 | movesprite | 2e1dd8a84e1b0a51 | 631 | `tiles[].dim.height` for `tilesizy[]` | 1 | stays, no reason (M3-20) | 670 |
| 15 | movestandables | 844ab4141241862b | 1549-1550 | locals `nextk`, `q`, `x1`, `y1` missing; `l` given `MOVESTANDABLES_L_ON_ENTRY` in its declaration | 6 | the locals go; the store of `l` on its own line stays `bug` (024840f3) | 1569-1570 |
| 16 | movetransports | ec6bab4dc0028c39 | 2840 | local `nextk` missing | 1 | goes | 2892 |
| 17 | moveweapons | 3a49ccdf244d59f5 | 2494-2495 | locals `tempsect`, `l`, `x1`, `y1` missing | 1 | goes | 2546-2547 |

Counts: class 1: 10 hunks (1, 4, 5, 7, 10, 12, 13, 14, 16, 17); class 4: 6 (2, 3, 6, 8, 9, 11);
class 6: 1 (15); classes 2, 3 and 5: 0. M3-25 takes rows 6, 8 and 9 first: 14 are left. After
this issue 9 more are gone (2, 3, 4, 5, 10, 11, 13, 16, 17), 3 have an allowlist line (7, 12,
15) and 2 stay not allowed (1, 14). The reasons of the three lines are `type` twice and `bug`
once.

**The class 4 hunks and the class 6 hunk**, what the source says, and who runs them. "Reached" was
measured at `f6ade41` with `python3 -B tools/check/covered.py --reached` (the corpus: the three
shipped 1.5 demos, the 120 replays and the own demos; the number is the sum of gcov's counts).

- Row 2, `vscrn();` (`G/actors.c:160`, `RECON: ACTORS.C:131-188`): the source's `addweapon`
  ends with the `switch` on the weapon; `grep -n vscrn build/refs/recon/ACTORS.C` finds
  nothing. `vscrn` (`G/premap.c:357`, `RECON: PREMAP.C:374`) clamps `ud.screen_size`, calls
  `flushperms` when it is 0, calls `setview` and sets `pub` and `pus`: it changes the
  viewport and the drawing flags, and the tree's version does so at every weapon pick-up and
  switch. Reached: line 160 ran 272 times. `addweapon` is called from `G/actors.c`,
  `G/gamedef.c`, `G/player.c` and `G/sector.c`, so `domovethings()` runs it. Its effect is
  drawing, which is priority 3;
  `ctest -L selfframes` (the port's frames against its own, three demos) passes before and
  after, so no frame of those three demos shows it. The frame test against the EXE (M5-02)
  was not run for this issue. `G/player.c:1910` and six other places hold the same call
  (`docs/evidence/1a-departures.md`, `FIX_00056`; also `G/game.c:6427`, `G/menues.c:2765` and
  `3191`): `player.c` is M3-15's, `game.c` M3-19's, `menues.c` M5-11's.
- Row 3, `if (VOLUMEONE) if (weap > 6) continue;` (`G/actors.c:211-212`): the source has
  `if(weap > 6) continue;` under `#ifdef VOLUMEONE` (`RECON: ACTORS.C:237-239`), which the 1.5
  build does not compile. `VOLUMEONE` is the macro `(0)` in `G/duke3d.h:99`: the two lines are
  dead. gcov calls neither executable (`covered.py --reached` on 211 and on 212 each exit 2,
  `is no code`). They go; the shareware weapon limit belongs to the branch that M9-03 adds,
  with the address of the shareware EXE (AGENTS.md section 5: a 1.3D branch comes after the
  file has converged). Not `version`: the line cites no EXE address.
- Row 11, `case FRAMEEFFECT1_13CON:` (`G/actors.c:4588`, `RECON: ACTORS.C:4634`): the tile 3999
  of `G/names.h:629` that `FIX_00037` added, next to the 1.5 `FRAMEEFFECT1` (4095,
  `G/names.h:627`). The body is shared: the line after the labels, `if(s->owner >= 0)`, ran
  33720 times (`G/actors.c:4589`), and gcov cannot tell the two labels apart. So the drafting
  agent put a probe in
  a scratch copy of `moveexplosions` (one byte appended to a file when the picnum of a sprite
  of status 5 is 3999; the probe was removed) and played `ctest -L "retail|replay|own"` (126
  lines, exit 0): the file was never written. No play has such a sprite; the proof of the line
  that goes is the source's text. The tile is `FRAMEEFFECT1` of the 1.3D data (the comment
  of `G/names.h:629` says what `FIX_00037` meant it for): what a 1.3D play does with it comes
  back in M8 as a branch that cites the 1.3D EXE, after the file has converged (AGENTS.md
  section 5). `G/game.c:3838` and `6071` and the two `#define`s (`G/names.h:629`,
  `G/soundefs.h:627`) stay: M3-19 owns the first two, and the name stays defined for M8.
- Row 15, `l` (`G/actors.c:1550`): the tree's `int32_t l=MOVESTANDABLES_L_ON_ENTRY, x, *t;`
  where `RECON: ACTORS.C:1570` has `long l, x, *t, x1, y1;`. The value is M1-09's (read in
  the EXE: EXE 1.5 0x38baf, EXE 1.5 0x2c598); only its place changes: the store becomes one
  statement before `i = headspritestat[6];`, as `q = MOVEEFFECTORS_Q_ON_ENTRY;` is in
  `moveeffectors` (M3-06). Reached: the SIDEBOLT1 line that reads `l` (`G/actors.c:2229`, `RECON:
  ACTORS.C:2281`) ran 346 times. The four locals the tree lacks (`nextk`, `q`, `x1`, `y1`) are
  declared and never used in the source: a count of each name over the function, `RECON:
  ACTORS.C:1567` to its closing brace, finds the declaration only.
- The comment of `G/actors.c:2229`, `// l not defined here. Line is met in 2nd demo with l = 0.`:
  since M1-09 `l` is -1 there (`MOVESTANDABLES_L_ON_ENTRY`), the comment is wrong, and
  `converge.py` does not compare comments. It goes, and the line is the source's text,
  `if(l&1) s->cstat ^= 2;`.
- Rows 6, 8 and 9 (`FTA`): `RECON: ACTORS.C:452`, `5868`, `6486` call `FTA` with two arguments;
  M3-25 gave the tree's calls the same text before this issue starts. Not here.

**The class 1 hunks.**

- Row 1 was sorted as a spelling, and half of it is one. The source declares both names
  `char`, which the tree spells `u8` (`char` of Watcom is unsigned). `actor_tog` is defined
  in `RECON: GAME.C:153` and `G/game.c:110`; the tree's `u8 actor_tog;` in `actors.c` is a
  second, tentative definition that only `-fcommon`
  (`CMakeLists.txt:41`, `63`) lets link. It becomes `extern uint8_t  actor_tog;`.
  `numenvsnds` is defined `long` in `RECON: SOUNDS.C:15` and `int32_t` in `G/sounds.c:43`, and
  the tree declares it `extern int32_t numenvsnds;` as it is defined. The source's `char`
  reads one byte of it (`RECON: ACTORS.C:1425`, the one read of this file); the tree reads 32
  bits. The two differ for a value of 256 or more, so this is not a spelling: the line stays
  as it is, the hunk stays not allowed, and M3-29 reads the EXE and writes the byte read as
  explicit code. The source's own text, `extern u8 numenvsnds` beside a 32-bit definition,
  would read the low byte by the luck of the layout, which AGENTS.md section 4, priority 4,
  forbids.
- Rows 4, 10, 13, 16, 17 (locals): the source declares `k` in `ifhitbyweapon` and in
  `moveexplosions`, `a` in `movesprite`, `nextk` in `movetransports`, and `tempsect`, `l`,
  `x1`, `y1` in `moveweapons`; none is used (`python3` over each function's lines in
  `RECON: ACTORS.C`: one occurrence, the declaration). They come back; each brings an
  unused-variable warning.
- Row 5: the source has braces round the store; the comment between them is not compared.
- Row 7: the source's `sprintf(tempbuf, ...)` and `gameexit(tempbuf)` pass `tempbuf` as it is;
  the tree's `(char *)` only silences a sign warning (`tempbuf` is `u8[2048]`, `G/global.c:96`,
  and `sprintf` takes `char *`). The casts go (AGENTS.md section 6, the exception for a line
  made equal to the source). The `%ld` of the source prints `t[3]`, an `i32`: the tree's `%d`
  stays, `type`.
- Row 12: `RECON: ACTORS.C:649` has `movesprite(` with no return type, which C89 reads as `int`;
  C17 does not allow it, and the tree writes `int`. Stays, `type`.
- Row 14: `tiles[].dim.height` is the engine's name. No reason of the five fits. M3-20 settles the
  engine's names (its text names this kind of hunk: `parse` 9a24f4140af107d7 of `gamedef.c`).

**What stays** (2 hunks not allowed after this issue): row 1, which is M3-29's, and row 14,
which is M3-20's. `--zero` passes when both are merged and not before. Each of them
recomputes `converge.json` with `converge.py --count`.

**The change**, in the order of the table. Only three files change: `G/actors.c`,
`tools/check/allowlist/actors.c.txt` and `tools/check/converge.json`. The drafting agent's spike
changes 15 lines added and 16 removed in `actors.c`.

1. `G/actors.c`, class 4: the line `vscrn();` with its comment, in `addweapon`; the two lines of
   `if (VOLUMEONE)` in `checkavailweapon`; the label `case FRAMEEFFECT1_13CON:` in
   `moveexplosions`; the comment `// l not defined here. Line is met in 2nd demo with l = 0.`
   at the end of the line `if(l&1) s->cstat ^= 2;`. No line is added and no comment.
2. `G/actors.c`, class 1 and 6: row 1 `extern int32_t numenvsnds;` stays and
   `extern uint8_t  actor_tog;` replaces the definition; locals as in rows 4, 10, 13, 15, 16, 17
   (the names, in the source's order: `short j, k, p;`, `short i, j, k, nexti, sect, p;`,
   `short retval, dasectnum, a, cd;`, `short i, j, k, m, nexti, nextj, nextk, p, q, sect;` and
   `int32_t l, x, *t, x1, y1;`, `..., nexti, nextj, nextk;`, `short i, j, k, nexti, p, q,
   tempsect;` and `int32_t dax,day,daz, x, l, ll, x1, y1;`, with the tree's types); the braces of
   row 5; the casts of row 7 out; and in `movestandables` the statement `l =
   MOVESTANDABLES_L_ON_ENTRY;` on the line before `i = headspritestat[6];`. No rename, no
   reformatting, no new comment.
3. `tools/check/allowlist/actors.c.txt`: three lines at the end of the file, each with the
   hash `converge.py` prints for its hunk after steps 1 and 2 (the hash of a hunk changes with
   any change of its text; the three below are those of the coordinator's trial), words as
   follows:
   - `9d628a9f4fa60621 type`, then `RECON: ACTORS.C:5284: %ld of a 32-bit value printed %d`
   - `e710ef395f09d5a2 type`, then `RECON: ACTORS.C:649: the source gives movesprite no return
     type, which is int; the tree writes int`
   - `024840f309bfaa49 bug`, then `EXE 1.5 0x38baf, EXE 1.5 0x2c598: the store of l of
     movestandables on entry, named MOVESTANDABLES_L_ON_ENTRY`
   Each line is one line of the file: hash, reason, one space, the words with single spaces.
   The file has 13 lines before and 16 after. The hunk of row 1 gets no line: after step 2
   the tool prints it as `(file) 624d199720f56484`, not allowed.
4. `tools/check/converge.json`: `python3 -B tools/check/converge.py --count`, run once (it
   rewrites the file): `actors.c` 14 to 2, the other five as they are.

Not here: the three `FTA` calls (M3-25); the engine's `tilesizy[]` (M3-20); `p` of
`movestandables` and the other unset locals (M3-28); the byte read of `numenvsnds` (M3-29);
SE 21 (M3-22); the shareware branch (M9-03); the tile 3999 of 1.3D (M8); the other `vscrn`
calls (M3-15, M3-18, M3-19, M5-11); the cases of `FRAMEEFFECT1_13CON` in `G/game.c` (M3-19)
and its two `#define`s.

**The proof** (AGENTS.md section 5, a fix toward vanilla). No corpus line diverges before this
change, so none can match after it: the proof is the `RECON:` line of each row of the table,
which the pull request gives row by row beside the tree's line after the change, and
`converge.py`, which compares the two texts. No trace the port writes changes (row 3 of the
table of `docs/backlog/SKEPTIC.md`), and `python3 -B tools/trace/status.py --improved BASE`
exits 1 with `no line better than`, as that file says of a status file that is the base's.

**Measured by the drafting agent**, spike of three local commits on `f6ade41`, never pushed
(`f89fdbe` class 4 lines; `5b35de1` class 1 and 6 lines, allowlist, count; `f3ae85b` the
citations), before M3-25 and with a fourth allowlist line, for row 1, that this text does not
take over: its counts are 17 to 4 where this issue's are 14 to 2, and its command asked for
the line `4 not allowed` where this one names the functions. Its `actors.c` is the one this
text asks for. GCC 16.2.1, Clang 23.1.7, MinGW-w64 GCC 16.2.0 with Wine 11.23, machine loaded
(load average 9 to 27). Logs are in the notes.

- Units: 17 hunks = class 1: 10, class 4: 6, class 6: 1.
- Before, `f6ade41`: `converge.py --check` exit 0 with 17; `status.py --check` exit 0; `ctest
  --test-dir build -L "retail|replay|own|unit" -j8` 172 of 172, exit 0, 231 s.
- Commit `f89fdbe` (class 4 lines alone): `converge.py Game/src/actors.c` `14 not allowed, 14
  allowed`; `ctest -L "retail|replay|own|unit|selfframes"` 175 of 175, exit 0, 185 s.
- Commit `5b35de1` and `f3ae85b` (the same `actors.c`): `4 not allowed, 18 allowed`;
  `converge.py --check` exit 0; `status.py --check` exit 0; ctest 175 of 175, exit 0, 201 s.
- The acceptance command, whole, on `f3ae85b`: exit 0 in 184 s on a build made, with `converge.py:
  the counts of tools/check/converge.json hold` and `100% tests passed out of 175`.
- On `f6ade41` the command stops at its `grep`: `converge.py Game/src/actors.c` ends `17 not
  allowed, 14 allowed`, `grep -q` exits 1. With the spike's allowlist and `converge.json` and
  the unchanged `actors.c` it ends `16 not allowed, 15 allowed` and `converge.py --check` exits 1
  (`16 not allowed, committed 4`).
- No trace moves: all 123 lines of `tests/corpus-status.txt` are `equal` and stay so (`status.py
  --check` exit 0), and the 6 `retail` tests pass. Frames: `ctest -L selfframes` 3 of 3 on
  GCC, exit 0.
- Clang 23.1.7 (`build-clang`): ctest 174 of 175, exit 8, 142 s; the one failure is
  `frames_1.5/demo1` (`first difference at frame 163, tic 492: indexes`). The same line on
  `f6ade41` built with Clang prints the same (the drafting agent put the base `actors.c` back,
  rebuilt `build-clang` and ran `selfframes.py 1.5/demo1`). M5-03 owns it (this line said
  M5-02 before M5-02 was brought to standard).
- `build-uchar` (`-funsigned-char`): `ctest -L "retail|replay|own|unit"` 172 of 172, exit 0, 185 s.
  `build-mingw` under Wine: 164 of 164, exit 0, 218 s (the cross build has no `selfframes`).
- Warnings, `baseline.py --print`: `actors.c` 234 before, 248 after. The 14 that come: 12 unused
  variables (`a`, `k` twice, `l`, `nextk` twice, `q`, `tempsect`, `x1` twice, `y1` twice) and 2
  `-Wpointer-sign` (the `sprintf` and `gameexit` of row 7). None goes. Long functions: 123 before
  and after. `style.py --check f6ade41`, `licences.py`, `layers.py`: exit 0.
- `covered.py f6ade41 f3ae85b`: exit 1 and lists `Game/src/actors.c:5237` and `5238`, the
  `sprintf` and `gameexit` of row 7 (SE 6 and 14 without a locator): no play reaches them.
  Every other changed line the tool counts as executable ran.

**Measured by the coordinator**, 2026-12-20, on the tree M3-25 leaves: the head `9931328` of
pull request 237 (M3-27) with the spike of M3-25 carried onto it (`converge.json` by
`--count`), then the drafting agent's three commits carried over, the allowlist line of row 1
taken out and `converge.json` made again. GCC 16.2.1, MinGW-w64 GCC 16.2.0 with Wine 11.23,
`nice -n 19`, other agents running.

- Before: `converge.py Game/src/actors.c` ends `14 not allowed, 14 allowed`; the command exits
  1 in 34 seconds at its first `grep`, which prints the 12 lines of the functions it
  names.
- With the change: `2 not allowed, 17 allowed`, the two being `(file) 624d199720f56484` and
  `movesprite 2e1dd8a84e1b0a51`; `converge.py --count` writes `actors.c` 2. The command exits
  0 twice, in 212 and 171 seconds, `100% tests passed out of 177`; `git status` clean
  and `TMPDIR` empty after each.
- `build-uchar`, `ctest -L "retail|replay|own|unit" -j8`: exit 0, 174 of 174 in
  205 seconds; `build-mingw` under Wine: exit 0, 166 of 166 in 217
  seconds. Clang was not run again: the drafting agent's run stands, with the one frame test
  that fails there before and after.
- `covered.py` on the change: exit 1 in 292 seconds, `Game/src/actors.c:5237` and
  `5238` and no other line.
- `style.py --check`, `licences.py` and `layers.py` against the base: exit 0.

**The warnings.** `python3 -B tools/check/baseline.py --check BASE`, BASE the commit the branch
starts from, exits 1 with `Game/src/actors.c: warnings 234 -> 248` and a last line that
starts `baseline: worse than`. AGENTS.md section 6 allows the 14 that the lines made equal to the
source bring, where the issue names the file and the counts: `actors.c` 234 before,
248 after: 12 unused variables (`a`, `k` twice, `l`, `nextk` twice, `q`, `tempsect`,
`x1` twice, `y1` twice) and 2 `-Wpointer-sign` (the `sprintf` and `gameexit` of row 7). The
pull request shows the tool's output and exit status as they are and does not call the check
passed. No other file's count rises, and the count of long functions stays 123: of the
functions that are over the limit already two grow and one shrinks ("Settled").

**Tested by the acceptance command**, each thing singly and what then fails (the coordinator's
trial; "the list" is the first `grep` of the command, which fails when it prints a line):

- each line that goes stays gone: `case FRAMEEFFECT1_13CON:`, `vscrn();`, the two lines of
  `if (VOLUMEONE)`, the declaration `short j, p;` of `ifhitbyweapon`, or the two casts of row
  7 put back each make the list print the function (`moveexplosions`, `addweapon`,
  `checkavailweapon`, `ifhitbyweapon`, `moveeffectors`), and `converge.py --check` exits 1
  with `3 not allowed, committed 2`;
- the allowlist is complete: its last line removed makes the list print `movestandables` and
  `--check` exit 1;
- the comment of the SIDEBOLT1 line stays gone: put back, it makes no hunk (`converge.py`
  does not compare comments); the `! grep -q "l not defined here"` of the command fails;
- the simulation: `l = MOVESTANDABLES_L_ON_ENTRY;` changed to `l = 0;` makes the list print
  `movestandables`, and `trace_1.5/demo2` fails, as M1-09 said it would;
- the build: the compile of `actors.c` on 64 bits with GCC. Clang, `-funsigned-char` and
  MinGW are not in the command: the author runs each once.

**Not tested by it**: that no sprite of the corpus is a `FRAMEEFFECT1_13CON` (measured once
with a probe, not repeatable by the command); `vscrn();` in `addweapon` put back is seen by
`converge.py` only: no trace and none of the three frame tests moves (checked: `selfframes`
passes with and without it), so a drawing effect of the call that those three demos do not show
is not covered, and the frame test against the EXE (M5-02) was not run; the SE 6 and 14 error
path (row 7), which no play reaches; the other builds; `--zero`; a hunk that comes new in a
function the list does not name and is put on the allowlist (the reviewer reads the three
lines). The read of `numenvsnds` is M3-29's.

**Decided by the coordinator.**

- Row 1: the hunk gets no reason. `type` is for a spelling, and a 32-bit read where the
  source's declaration reads a byte is a difference of behaviour, however far from any play.
  M3-29 reads the EXE and has it.
- `vscrn();` goes now. The source decides (`RECON: ACTORS.C:131-188` has no such call), no
  trace sees the call, and the port's frames of the three demos are the same with and without
  it. A frame of the EXE cannot be held against the port's yet (M5-02); what the call hid, if
  anything, shows there.
- `case FRAMEEFFECT1_13CON:` goes now and comes back in M8 as a branch on the version; the
  cases of `game.c` are M3-19's, and the two `#define`s stay.
- The acceptance command names functions and two hashes, not a count: M3-20 and M3-29 move the
  count of this file, and `converge.py --check` holds it to the committed one.
- The sentence "Known since M3-09 was brought to standard" of the old text is gone with it:
  this file reads no word of the script.

**Started on the `master` that has pull request 239** (M3-25, merged as `3d62ae2`),
2026-12-20. The code of that tree is the tree this text was measured on (`git diff` of `Game`,
`Engine`, `Platform`, `tools`, `tests` and `CMakeLists.txt` against the trial's base prints
nothing); `converge.py Game/src/actors.c` ends `14 not allowed, 14 allowed` on it, and the trial's
patch applies. The counts of tests are the tree's: M5-02, in work, adds three.

**Settled after the author's report, before its review** (pull request 241 on the head
`65af17d`, base `591bf51`), 2026-12-20:

- The diff of the pull request is the coordinator's trial, byte for byte apart from the
  `index` lines (`git diff 591bf51 65af17d` held against the trial's patch): "Measured by the
  coordinator" was measured on this code.
- Row 2 cites `RECON: ACTORS.C:131-188`, the whole of the source's `addweapon`: the claim is
  that no line of the function calls `vscrn`, so the range is the function and no single line.
- "The warnings": the author took the count before the change (234) from `baseline.py
  --check` and ran `--print` after the change alone; the 14 warnings that come are named from
  the compiler's output on both trees.
- `master` moved to `77e2d78` after the author started, in `docs/backlog/` alone.
- "The warnings" said that no function becomes longer than it is. That was false as written
  and is corrected there (found when the author of M3-16 reported the same sentence of that
  issue): `ifhitbyweapon` has 83 lines where it had 81, `movestandables` 905 where it had 904
  and `moveexplosions` 530 where it had 531 (`baseline.py --print` on `591bf51` and on
  `65af17d`, the coordinator's runs): the two braces the source has in `ifhitbyweapon`, the
  store of `l` on a line of its own in `movestandables`, and the `case` this text takes out
  of `moveexplosions`. What AGENTS.md section 9 and `baseline.py` hold is the number of long
  functions: 123 on both. The pull request's text says the same of that number.

**Seen by its review** (pull request 241 on the head `65af17d`, accepted and merged as
`1ed0224`), 2026-12-20: nothing against the change. The command by the coordinator on `master`
at `1ed0224`: exit 0 once, in 197 seconds, with `converge.py: the counts of
tools/check/converge.json hold` and `100% tests passed out of 177`; `git status` clean and
`TMPDIR` empty after it.

- Nine breaks for the things under "Tested by the acceptance command", none survives. The
  127 traces the port writes are the same bytes on the base and on the head. `build-clang`
  and `build-uchar` 174 of 174, `build-mingw` under Wine 166 of 166.
- Each changed line was read against `RECON: ACTORS.C` with the list of every preprocessor
  conditional of that file; no cited line lies under `WW2`, `EDUKE` or `NAM`. The 14 new
  warnings are the ones "The warnings" names, each on a line made equal to the source.
- Not under "Tested" nor under "Not tested", and it belongs under the second: the `extern`
  of `actor_tog` (row 1, step 2). The definition `uint8_t  actor_tog;` put back passes the
  parts of the command before the tests: the hunk `(file)` takes the base's hash, the count
  stays 2 and the list of the command names no `(file)` line. The reading of the diff holds
  it, and M3-29 has the hunk.
- "Tested", the build: the thing names no single change. The review took the declaration of
  `actor_tog` out; the author took a `;` out.
- The pull request says `converge.py` prints the same hashes on its tree: with the committed
  allowlist the tool prints none of the three new ones; it prints each once its line is
  taken out.
- Not checked by the review: the EXE at the two addresses of the `bug` line, which says no
  more than M1-09 read; the base in the three other build directories; the corpus lines of
  1.4 and 1.3D; a drawing effect of the removed `vscrn();` that the three self-frame demos
  do not show, which waits for the frame test against the EXE (M5-02).

## M3-15 Converge player.c as far as the rules go

- Kind: fix
- Depends: M1-16, M3-06, M3-12, M3-25
- Traces: unchanged: of the lines that go, the corpus runs none that changes a value of the simulation: the declarations come back, the tests of `VOLUMEONE` are dead (`VOLUMEONE` is `(0)`), the lines of `getinput`, of `computergetinput` and of the FIX_00076 test never run in a play (`covered.py --reached` at `06b1b36`; the one live test, FIX_00026's, is true in every play); every line of the corpus stays `equal`
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py Game/src/player.c | tail -n 1 | grep -x "Game/src/player.c: 11 not allowed, 20 allowed" && python3 -B tools/check/converge.py --check && python3 -B tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own|unit|selfframes" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `Game/src/player.c` equals `RECON: PLAYER.C` built as 1.5, apart from hunks on
`tools/check/allowlist/player.c.txt`, each with one of the five reasons of AGENTS.md section 5 and
a citation, and apart from 11 hunks that no reason of the five fits (listed under "What stays").
The count of `player.c` in `tools/check/converge.json` falls from 58 to 11; M3-25, merged before
this issue starts, took it from 65 to 58. This issue does not reach `--zero`: of the 11, 2 are
M3-28's (`x2`, `y2`, `z2` of `computergetinput`), 6 are M3-20's (`tiles[].dim.height` for
`tilesizy[]` in `shoot`) and 3 are M5-03's (drawing lines that move a frame of the port). The
rulings of the coordinator apply: `pointer` only for a pointer the EXE keeps in 32 bits, `version`
only for a branch that cites an EXE address, `bug` only with an address. The proof is
`converge.py --check` with the committed count, the last line of the tool for this file, which
the command holds with `grep -x` (it sees an allowlist line whose hunk is gone, which `--check`
does not), and the traces.

This issue is for the author who has read AGENTS.md and this text and nothing else.

**What the tree has**, at `06b1b36` (`50294ad`, `master`, with the coordinator's trial of M3-25;
never pushed), measured by the drafting agent on 2026-12-20 with GCC 16.2.1 and Clang 23.1.7.
`G/` is `Game/src/`, `RECON:` is `build/refs/recon` after `sh tools/check/fetch_refs.sh`. The
drafting agent listed every `#if`, `#ifdef`, `#ifndef`, `#else` and `#endif` of `PLAYER.C` with a
script and read each cited `RECON:` line with the block it lies in; the blocks that matter are
under "The preprocessor" below. M3-25 is merged since (pull request 239, `3d62ae2`): "Measured
by the coordinator" says what holds on that `master`.

- `python3 -B tools/check/converge.py Game/src/player.c` prints `58 not allowed, 2 allowed`;
  `tools/check/converge.json` holds 58; `tools/check/allowlist/player.c.txt` has 2 lines
  (`c710b81bc7ff5e37` `bug` `EXE 1.5 0x49914`, the `krand` calls of `tracers`; `70ff5f7e43abb361`
  `bug` `EXE 1.5 0x501ef, 0x50202`, those of `dead_flag` in `processinput`). `G/player.c` has 4430
  lines, `RECON: PLAYER.C` 6611.
- The file has two halves. What `domovethings()` runs (`RECON: GAME.C:9294`): `processinput`
  (`RECON: GAME.C:9447`), with `doincrements`, `checkweapons` (`RECON: GAMEDEF.C:9605`),
  `incur_damage`, `shoot`, `tracers`. What `faketimerhandler` runs and `domovethings()` does not:
  `getinput` (`RECON: GAME.C:729`) and `computergetinput` (`RECON: GAME.C:759`, under
  `ud.playerai`), with `getspritescore` and `fdmatrix`. `faketimerhandler` returns at `RECON:
  GAME.C:720` when `ready2send` is 0; no play of the corpus runs a line of the two. The drawing
  half:
  `displayweapon` and `displaymasks` (`RECON: GAME.C:2500`, `2502`).
- The only lines of this file that read the compiled script are the two that read
  `*actorscrptr[atwith]` (`RECON: PLAYER.C:619` and `734`, in `shoot`, outside every `#if`): the
  first word of the actor's code, a number, read through a table of host pointers. They are the
  tree's lines too (`G/player.c:565`, `680`) and make no hunk. So the note of M3-15 on
  `script_read` and `script_from_word` has no line to serve here: no `pointer` reason.
- `rand()`: the 1.5 build calls it in this file (`RECON: PLAYER.C:1933`, `1947`, `1950`, `1956`,
  `2231`, `2232`, `2447`, `2448`, `2908`, `6350`, `6354`, `6534`); the tree has the same twelve
  calls and no hunk lies on them. The ones of `displayweapon` are the frame test's (M5-02);
  M5-18 gives every call the EXE's generator through `G/duke3d.h` and changes no line here.
- The clock: `totalclock` is read at the same lines in both texts (`RECON: PLAYER.C:2519`,
  `2520`, `2906`, `5182`, `5446`, `5660`, `5783`, `5855`, `5899`, `6011`, `6165`, `6386`, `6581`);
  no hunk lies on one.
- `python3 -B tools/check/baseline.py --print`: `player.c` 188 warnings and 7 long
  functions (`aim`, `shoot`, `displayweapon`, `getinput`, `doincrements`, `processinput`,
  `computergetinput`); 1898 warnings and 123 long functions in all.
- Clang 23.1.7 with `-Wuninitialized -Wsometimes-uninitialized -Wconditional-uninitialized` on
  `G/player.c` prints no warning: the tree gives `x2`, `y2`, `z2` of `computergetinput` a value
  (rows 3 and 4), so the read the source makes of them unset (`RECON: PLAYER.C:6270`) is not
  visible to the tool. The source's other locals were not looked at one by one; M3-28 holds the
  list. The tool's silence is not a proof that no other unset read exists.

**What the original does**, hunk by hunk. The table has one row per hunk, in the order
`converge.py` prints them at `06b1b36`: 60 rows, the 58 not allowed and the 2 allowed (rows 36
and 60). Class: 1 a spelling that compiles on 64 bits to what the source's text does; 2 a pointer
the EXE keeps in 32 bits; 3 a call into the platform layer; 4 a change of behaviour the tree
made; 5 code the source has and the tree lacks; 6 an original bug that needs explicit code on 64
bits. A hunk with one line of class 4 is class 4. `G/` is the line of `06b1b36`; End says what the
hunk is after this issue. Rows with `none` under `RECON:` have no line of the source in that
place; rows with the tree's lines `-` are lines the tree lacks.

| # | Unit | Hash | What differs | Class | End | RECON: | G/ at 06b1b36 |
|---|---|---|---|---|---|---|---|
| 1 | (file) | d149c2ed5761d3c7 | `fdmatrix` initialiser nested in 12 brace pairs, the source's is flat | 1 | goes; `-Wmissing-braces` comes | 6224-6237 | 4038-4051 |
| 2 | checkweapons | 94688b6a38126843 | local `j` missing | 1 | goes | 2931 | 2306 |
| 3 | computergetinput | 79a2ab5db8310b0a | `z2 = y2 = x2 = 0;`: the source leaves `x2`, `y2`, `z2` unset until the first `cansee` | 6 | stays, no reason (M3-28) | none | 4073-4074 |
| 4 | computergetinput | ccec15fbe6366a98 | stores of `x2`, `y2`, `z2` from the goal player before the first `cansee`: the source leaves them unset there | 4 | stays, no reason (M3-28) | none | 4085-4087 |
| 5 | computergetinput | 59a1e814d380472e | `max_player_health` for 100 | 4 | goes | 6297-6298 | 4116-4117 |
| 6 | displaymasks | a7e733efdff943f9 | local `i` missing | 1 | goes | 1401 | 1215 |
| 7 | displaymasks | 8c896ba17e9b8368 | `tiles[].dim.height` for `tilesizy[]`; the parentheses give `192 - h*65536` where the source gives `(192 - h)*65536` | 4 | M5-03 changes the text; stays, no reason (M3-20) | 1412-1413 | 1226-1227 |
| 8 | displaymasks | 0ff381be773a6ed6 | as row 7, the `else` branch | 4 | M5-03 changes the text; stays, no reason (M3-20) | 1417-1418 | 1231-1232 |
| 9 | displayweapon | b1c4bd38fd32e9ff | locals `x1`, `y1`, `x2` missing | 1 | goes | 1479 | 1293 |
| 10 | displayweapon | 1c4fcf638f8b71e4 | FIX_00026: the weapon hidden by `ud.hideweapon`, a block round the `switch` | 4 | goes | 1565-1566 | 1370-1376 |
| 11 | displayweapon | 1d34e04cdde2e00e | parentheses of the index: `768 + ((kb<<7)&2047)` for `(768 + (kb<<7))&2047` | 4 | stays, no reason (M5-03) | 1637 | 1428 |
| 12 | displayweapon | dca565b37ba48196 | the two closing braces of row 10 | 4 | goes | none | 1771-1772 |
| 13 | doincrements | e5ba0b47ea0e21b9 | local `i` missing | 1 | goes | 2737 | 2116 |
| 14 | getinput | 77eb55dfa98cfe1e | FIX_00038: three `static fixed` for the mouse remainders | 4 | goes | none | 1801-1805 |
| 15 | getinput | f5e1b3a0720877c9 | FIX_00021: `info.dz = 0;` | 4 | goes | none | 1811-1813 |
| 16 | getinput | 5ce61dcedd41fa9a | `ACTION` for `BUTTON` | 3 | stays `platform` | 2521-2523 | 1828-1831 |
| 17 | getinput | 389e8c904bb32b4b | `ACTION` for `BUTTON` | 3 | stays `platform` | 2526 | 1834 |
| 18 | getinput | 76ab572e38cd7b4d | `ACTION` for `BUTTON`, 8 lines | 3 | stays `platform` | 2542-2554 | 1850-1858 |
| 19 | getinput | bdb152a3cbf30355 | `ACTION` for `BUTTON`, 12 lines; `if (!VOLUMEONE) {` for `#ifndef VOLUMEONE` | 4 | the test goes; `ACTION` stays `platform` (dcb47febeae06edc) | 2557-2583 | 1861-1889 |
| 20 | getinput | a45a57316ff88082 | `ACTION` for `BUTTON`; `ud.gitdat_mdk` test round the medkit bit; FIX_00026 and FIX_00056 `Hide_Weapon` block | 4 | the class 4 lines go; `ACTION` stays `platform` (7517bb22564880c6) | 2587-2594 | 1892-1913 |
| 21 | getinput | 9cf8fb6149b649cd | `ACTION` for `BUTTON` | 3 | stays `platform` | 2596 | 1915 |
| 22 | getinput | fe46cae302c8f79e | `ACTION` for `BUTTON`, 2 lines | 3 | stays `platform` | 2598-2599 | 1917-1918 |
| 23 | getinput | d8e1d44f4ce64968 | `ACTION` for `BUTTON`, 4 lines | 3 | stays `platform` | 2601-2604 | 1920-1923 |
| 24 | getinput | a76a5e80317a7696 | `ACTION` for `BUTTON` | 3 | stays `platform` | 2606-2607 | 1925-1926 |
| 25 | getinput | e0200501705a558c | braces round `info.dz *= 2`; the `Strafe` lines with the mouse remainder; the `myaimmode` block (FIX_00021, FIX_00038) | 4 | the class 4 lines go; `ACTION` stays `platform` (33e91a33992ff806) | 2609-2623 | 1928-1933 |
| 26 | getinput | c48c084d41d19669 | `svel -= info.dx` replaced by the remainders and `svel = -info.dx>>6` (FIX_00038) | 4 | goes | 2625-2626 | 1935-1950 |
| 27 | getinput | 66d9665f84067c20 | `switch(ControllerType)` with the mouse and joystick pitch (xDuke) | 4 | goes | none | 1953-1996 |
| 28 | getinput | 21a1a2019d4fd6a2 | `ACTION` for `BUTTON` | 3 | stays `platform` | 2639-2643 | 2010-2014 |
| 29 | getinput | 2f9f3462306ceaf7 | `ACTION` for `BUTTON` | 3 | stays `platform` | 2646-2647 | 2017-2018 |
| 30 | getinput | c3e9a559365706d2 | `ACTION` for `BUTTON` | 3 | stays `platform` | 2653-2654 | 2024-2025 |
| 31 | getinput | f28d4a7d6b0a245a | `ACTION` for `BUTTON` | 3 | stays `platform` | 2665-2666 | 2036-2037 |
| 32 | getinput | 09b922dd4169ca20 | `ACTION` for `BUTTON`; `angvel` stored by the two strafe keys (FIX_00038) | 4 | the class 4 lines go; `ACTION` stays `platform` (2f26037cdf69467b) | 2682-2693 | 2053-2070 |
| 33 | getspritescore | acd42944f6637939 | `static` and the return type `i32` where the source has implicit int | 1 | stays `type` (989f62900a28fdc9) | 6179-6184 | 3993-3998 |
| 34 | incur_damage | 291879b8de8baed5 | locals `i`, `damage_source` missing | 1 | goes | 63 | 55 |
| 35 | processinput | 10221e949629c1e3 | local `u8 text[512]` | 1 | goes | none | 2334 |
| 36 | processinput | 70ff5f7e43abb361 | `TRAND` calls of `dead_flag` in locals | 6 | allowed `bug`, as before | 3199-3201 | 2546-2553 |
| 37 | processinput | 67e92b3d7c564f8e | FIX_00076: `else if(screenpeek == p->frag_ps)` for `else` | 4 | goes | 3230-3231 | 2582-2584 |
| 38 | processinput | 7d2f2086109e67ac | `%d` for `%ld` (`KILLED BY PLAYER`) | 1 | stays `type` | 3240 | 2593 |
| 39 | processinput | 837f9aa7d396d527 | FIX_00076 `else if(screenpeek == p->frag_ps)` for `else`; `%d` for `%ld` (`KILLED PLAYER`) | 4 | the FIX_00076 line goes; the `%d` stays `type` (102ee66a77f34279) | 3243-3245 | 2596-2598 |
| 40 | processinput | d323e3791f9cb3cc | `text` for `tempbuf` | 1 | goes | 3254-3255 | 2607-2608 |
| 41 | processinput | d3aba127b8cf634d | `ksgn` for `sgn` | 1 | goes | 3832-3834 | 3100-3102 |
| 42 | processinput | 2230f9cc8b55fcfd | braces round the inner `if` of the walking sound | 1 | goes; `-Wdangling-else` comes | 3934-3937 | 3202-3206 |
| 43 | processinput | 5b34626869c1e45a | braces of the `else` | 1 | goes | 3965-3966 | 3234-3240 |
| 44 | processinput | 367a32afdbad2f22 | `if (VOLUMEONE) break;` in `case TRIPBOMB_WEAPON` for `#ifndef VOLUMEONE` | 4 | goes | 4501-4507 | 3566-3570 |
| 45 | processinput | 6b07e984194a6246 | the same in `case SHRINKER_WEAPON: case GROW_WEAPON` | 4 | goes | 4551-4578 | 3608-3613 |
| 46 | processinput | ce92902516abdca2 | the same in `case FREEZE_WEAPON` | 4 | goes | 4592-4599 | 3626-3630 |
| 47 | processinput | 05132d371d26cd6a | the same in `case DEVISTATOR_WEAPON` | 4 | goes | 4611-4617 | 3635-3638 |
| 48 | processinput | ef9e8207fb986ff5 | braces of the `RPG_WEAPON` body missing | 1 | goes | 4630-4642 | 3644-3647 |
| 49 | processinput | f5f96ca89f0f616d | braces of the `KNEE_WEAPON` body missing | 1 | goes | 4644-4655 | 3649-3651 |
| 50 | processinput | 56ceeefcb793fa2c | braces round `p->visibility = 0; lastvisinc = totalclock+32;` of `GROW_WEAPON` missing (opening) | 1 | goes | 5774-5780 | 3880-3881 |
| 51 | processinput | f9aba5ef3664ff32 | the closing one | 1 | goes | 5784 | 3881 |
| 52 | processinput | 56ceeefcb793fa2c | the same braces in `DEVISTATOR_WEAPON` (opening) | 1 | goes | 5896 | 3909-3910 |
| 53 | processinput | f9aba5ef3664ff32 | the closing one | 1 | goes | 5900 | 3910 |
| 54 | shoot | 518b3dbc03e8b271 | `tiles[].dim.height` for `tilesizy[]` | 1 | stays, no reason (M3-20) | 345 | 338 |
| 55 | shoot | dffe39dfe8b2d6c0 | the same | 1 | stays, no reason (M3-20) | 515 | 496 |
| 56 | shoot | 3407184d3542270e | the same | 1 | stays, no reason (M3-20) | 781 | 725 |
| 57 | shoot | 104c27e611e4b4ac | the same | 1 | stays, no reason (M3-20) | 869 | 813 |
| 58 | shoot | dffe39dfe8b2d6c0 | the same | 1 | stays, no reason (M3-20) | 1070 | 994 |
| 59 | shoot | f3ea5188eb8d8fef | the same | 1 | stays, no reason (M3-20) | 1165 | 1085 |
| 60 | tracers | c710b81bc7ff5e37 | `krand` calls of `tracers` in locals | 6 | allowed `bug`, as before | 137-138 | 128-136 |

Counts of the 58 not allowed: class 1: 25, class 3: 11, class 4: 21, class 6: 1 (row 3), classes
2 and 5: 0. After this issue 29 are gone (rows 1, 2, 5, 6, 9, 10, 12, 13, 14, 15, 26, 27, 34, 35,
37, 40 to 53), 18 have an allowlist line (15 `platform`, 3 `type`) and 11 stay not allowed (rows
3, 4, 7, 8, 11, 54 to 59). A hunk of four rows (19, 20, 25, 32) mixes class 4 lines with `ACTION`
lines: the class 4 lines go and what is left is a hunk with a new hash, which is the one the
allowlist carries. The two allowed rows stay.

**The preprocessor.** `RECON: DUKE3D.H:45` has `VOLUMEONE` commented out, `converge.py` predefines
`APPVER_DN3DREV` as `AV_DR_DN3D15` (199612110, `RECON: GAMEVER.H:15`), `WW2`, `WW2WEAPON`, `NAM`
and `EDUKE` are undefined. So: `RECON: PLAYER.C:2548-2552` has the `EDUKE` line 2549 not compiled
and the `#else` line 2551 compiled; 2575-2584 (`#ifndef VOLUMEONE`, row 19) is compiled;
4500-4631 (`#ifndef VOLUMEONE`, rows 44 to 47) is compiled, with the `#else` of each `WW2` pair
(4504, 4574, 4596, 4606, 4614, 4625) compiled and the `WW2` line not; 4636-4641 and 4649-4654 (rows
48 and 49) are `WW2` blocks not compiled; 5777-5779 is `#if (APPVER_DN3DREV >= AV_DR_WW2GI10)`
(`RECON: GAMEVER.H:17`, 199902280): false, so the `{` of 5780 and the `}` of 5784 (rows 50 and
51) belong to the 1.5 text and the `if` of 5778 does not; 5893-5895 is `#ifdef WW2`, not compiled,
so 5896 and 5900 (rows 52, 53) are the braces; 1159-1170 is `#ifdef NAM`
with its `#else` (1161), and row 59 (1165) lies in the `#else`, compiled. No other cited
line lies in a block.

**The class 4 lines**, what the source says, and who runs them. "Reached" was measured at
`06b1b36` with `python3 -B tools/check/covered.py --reached` on the line named, the plays being
the three shipped 1.5 demos, the replays and the `own/` demos (the number is the sum of gcov's
counts); "not executed" is the tool's word.

- Row 10 and 12, FIX_00026: the tree draws the weapon only `if(!ud.hideweapon || cw==KNEE_WEAPON ||
  cw == HANDREMOTE_WEAPON)` in a block round the `switch` of `displayweapon` (`G/player.c:1373`);
  the source has `else switch(cw)` (`RECON: PLAYER.C:1565`). The test line ran 77766 times and
  was true each time: `ud.hideweapon` is 0 in the plays. After this issue `HideWeapon` of the
  configuration (`G/config.c:671`) and the menu (`G/menues.c:2764`) no longer hide the weapon of
  `displayweapon`; `G/game.c:1812` still reads the flag, and the fields are M5-09's and M6-05's.
- Row 14, 15, 19, 20, 25, 26, 27, 32 (`getinput`): the three `static fixed` (FIX_00038), `info.dz
  = 0;` (FIX_00021), the `if (!VOLUMEONE) {` round the four weapon keys, the `ud.gitdat_mdk` test
  round the medkit bit, the `Hide_Weapon` block (FIX_00026 and FIX_00056), the mouse remainders in
  the `Strafe` and `angvel` lines, the `ControllerType` switch (xDuke) and the `angvel` stores of
  the two strafe keys. The source is `RECON: PLAYER.C:2557-2583`, `2609-2627` and `2682-2693`: the
  keys read `if (BUTTON(gamefunc_Weapon_7)) j = 7;`, the medkit line is `loc.bits |=
  BUTTON(gamefunc_MedKit)<<16;`, and `if( CONTROL_JoystickEnabled ) if ( running ) info.dz *= 2;`
  is followed by `myaimmode`, `svel -= info.dx;` and `vel = -info.dz>>6;`. No line of these ran in
  any play (`G/player.c:1813`, `1881`, `1896`, `1907`, `1939`, `1943`, `1946`, `1947`, `1955`,
  `2057`, `2063` of `06b1b36`: `not executed`): the demos play with `ready2send` at 0. The proof is
  the source's text.
- Rows 37 and 39, FIX_00076: `else if(screenpeek == p->frag_ps)` where the source has `else`
  (`RECON: PLAYER.C:3230`, `3243`). The lines 2582 and 2596 of `06b1b36` did not run (`not
  executed`): they need a frag in a game of two players or more.
- Row 5 (`computergetinput`): `max_player_health` where the source has the number 100 (`RECON:
  PLAYER.C:6297`). The two differ when the script sets the maximum, in a game with bots. The line
  4116 of `06b1b36` did not run (`not executed`).
- Rows 44 to 47: `if (VOLUMEONE) break;` in the cases `TRIPBOMB_WEAPON`, `SHRINKER_WEAPON`/
  `GROW_WEAPON`, `FREEZE_WEAPON` and `DEVISTATOR_WEAPON` of `processinput`, and row 19's `if
  (!VOLUMEONE) {`. They are the run-time form of `#ifndef VOLUMEONE` (`RECON: PLAYER.C:2575`,
  `4500`); `G/duke3d.h:99` defines `VOLUMEONE` as `(0)`, so they are dead: they go, as M3-14
  decided for `checkavailweapon`, and the shareware branch comes back with M9-03, citing the
  shareware EXE. Taking a test out changes no more than the test: none of the five has an `else`
  or text of its own (the four `break` lines stand alone and `if (!VOLUMEONE)` has a block of
  four `if` lines, which become the source's four lines).
- Row 4 stays: the tree stores the goal player's position in `x2`, `y2`, `z2` before the first
  `cansee` of `computergetinput`; the source has no such line there and reads them unset
  (`RECON: PLAYER.C:6268-6270`). Taking the stores out would change what the tree reads at that
  `cansee` from a position to 0, which is a guess in place of a guess; it is M3-28's with row 3.

**The class 1 hunks.**

- Rows 2, 6, 9, 13, 34, 35: locals the source declares and the tree does not (`short j,cw;`,
  `short i, p;`, `long weapon_xoffset, i, j, x1, y1, x2;`, `long /*j,*/i,snum;`, `short i,
  damage_source;`), and the `u8 text[512]` of row 35, which the source does not have: its
  `sprintf` and `sendscore` take `tempbuf` (rows 35 and 40). The compiler warns of eight of the
  names as unused ("The warnings"), as M3-14 says of its own locals.
- Row 1: the twelve rows of `fdmatrix` (`G/player.c:4038-4051`, `RECON: PLAYER.C:6224-6237`) have
  a brace pair round each of their twelve numbers in the tree and none in the source.
- Rows 41, 42, 43, 48 to 53: `sgn` for `ksgn` (`RECON: PLAYER.C:3834`, `E/fixedPoint_math.h:146`),
  braces the source has and the tree lacks or the other way round: the walking sound (`RECON:
  PLAYER.C:3934-3937` has `if(truefdist < PHEIGHT+(8<<8) )` and `if( k == 1 || k == 3 )` with no
  braces round them, and 3965-3966 `else if(p->walking_snd_toggle > 0)`; the tree has braces
  round the first body and an `else` block with an inner `if`. The `else` binds to `if( k == 1
  || k == 3 )` in both texts, so the behaviour is the same; the compiler warns of the dangling
  `else`),
  the `RPG_WEAPON` and `KNEE_WEAPON` bodies (`RECON: PLAYER.C:4630-4655`) and the `GROW_WEAPON`
  and `DEVISTATOR_WEAPON` blocks (`5780-5784`, `5896-5900`).
- Row 33 and rows 38, 39: `getspritescore` is `static int` in the tree where `RECON:
  PLAYER.C:6183` has no return type, which C89 reads as `int` and C17 does not allow: `type`.
  The two frag lines print `%d` for the `%ld` of `RECON: PLAYER.C:3240` and `3245`, a 32-bit
  value on both sides: `type`, in the words M3-14 uses (`RECON: ACTORS.C:5284`).
- Rows 16 to 18, 21 to 24, 28 to 31 and the `ACTION` lines of rows 19, 20, 25, 32: `ACTION`
  for `BUTTON`. `BUTTON(x)` is the macro of MACT's `RECON: MACT/CONTROL.H:49`, which has no source
  in the release; `ACTION` is `int ACTION(int i)` of `G/control.c:90`, which reads the keyboard,
  the mouse and the joystick states. The 15 hunks are a call into the platform layer in the sense
  of AGENTS.md section 5 and carry the reason `platform`, one line each, as decided; no
  `#define` hides the departure. How the buttons follow the keyboard is M6-10's.
- Rows 54 to 59: `tiles[].dim.height` for `tilesizy[]`, the engine's name; no reason of the five
  fits, M3-20 settles it.

**What stays** (11 hunks not allowed after this issue), by owner:

- M3-28 (2 hunks): row 3 and row 4, the values of `x2`, `y2`, `z2` that the source leaves unset.
  The tree's line `z2 = y2 = x2 = 0;` does not change here, by the coordinator's decision, and
  the stores of row 4 stay with it.
- M3-20 (6 hunks now, 8 after M5-03): rows 54 to 59, and rows 7 and 8 once M5-03 has given them
  the source's parentheses.
- M5-03 (3 hunks): rows 7, 8 and 11, drawing lines that move a frame of the port. Of them row 11
  goes in M5-03 and rows 7 and 8 stay, for M3-20.

**The change**, in the order of the table. Four files change: `G/player.c`,
`tools/check/allowlist/player.c.txt`, `tools/check/converge.json` and `tools/check/style-allow.txt`.
No comment is added to any line: the lines are the source's text and this text holds the
citations. No line is reformatted and nothing is renamed.

1. `G/player.c`, class 1: the locals of rows 2, 6, 9, 13, 34 (`short j,cw;` at 2306, `short i, p;`
   at 1215, `int32_t weapon_xoffset, i, j, x1, y1, x2;` at 1293, `int32_t i,snum;` at 2116 and
   `short i, damage_source;` after `damage` at 54, with the tree's types); the twelve rows of
   `fdmatrix` flat (4038-4051); `sgn` for `ksgn` (3100-3102) and the local `text` out with
   `tempbuf` in its two lines (2334, 2607-2608); the braces of the walking sound (3202-3206,
   3234-3240), of `RPG_WEAPON` and `KNEE_WEAPON` (3644-3651) and of `GROW_WEAPON` and
   `DEVISTATOR_WEAPON` (the four of rows 50 to 53); `int32_t getspritescore(int32_t snum, int32_t
   dapicnum)` for the `static int` (3993).
2. `G/player.c`, class 4: the FIX_00026 test and its block in `displayweapon` for `else
   switch(cw)` (1370-1376 and the two closing braces, 1771-1772); in `getinput` the lines of rows
   14, 15, 19, 20, 25, 26, 27 and 32 as the source has them, with `ACTION` for `BUTTON` and the
   comments of the lines that stay left alone (the statics and `info.dz = 0;` at 1801-1813; the
   `if (!VOLUMEONE)` wrapper at 1879; the medkit and `Hide_Weapon` blocks at 1895-1912; `if
   ( CONTROL_JoystickEnabled ) if ( running ) info.dz *= 2;` through `vel = -info.dz>>6;` as
   `RECON: PLAYER.C:2609-2627`; the two `angvel` lines of the strafe keys at 2056-2064); the
   `else` for `else if(screenpeek == p->frag_ps)` at 2582 and 2596; `100` for
   `max_player_health` at 4116; the four `if (VOLUMEONE) break;` lines (3568, 3611, 3628, 3636).
   The `#ifdef EDUKE` lines of the source are not brought in: they are not compiled and
   `converge.py` does not read them.
3. `tools/check/allowlist/player.c.txt`: 18 lines at the end of the file, each with the hash
   `converge.py` prints after steps 1 and 2, words as follows, one line each (hash, reason, one
   space, the words with single spaces). The file has 2 lines before and 20 after.
   - `5ce61dcedd41fa9a platform`, then `RECON: PLAYER.C:2521-2523: BUTTON of MACT read through
     ACTION of G/control.c`
   - `389e8c904bb32b4b platform`, then `RECON: PLAYER.C:2526: BUTTON of MACT read through ACTION of
     G/control.c`
   - `76ab572e38cd7b4d platform`, then `RECON: PLAYER.C:2542-2554: BUTTON of MACT read through
     ACTION of G/control.c`
   - `dcb47febeae06edc platform`, then `RECON: PLAYER.C:2557-2583: BUTTON of MACT read through
     ACTION of G/control.c`
   - `7517bb22564880c6 platform`, then `RECON: PLAYER.C:2587-2594: BUTTON of MACT read through
     ACTION of G/control.c`
   - `9cf8fb6149b649cd platform`, then `RECON: PLAYER.C:2596: BUTTON of MACT read through ACTION of
     G/control.c`
   - `fe46cae302c8f79e platform`, then `RECON: PLAYER.C:2598-2599: BUTTON of MACT read through
     ACTION of G/control.c`
   - `d8e1d44f4ce64968 platform`, then `RECON: PLAYER.C:2601-2604: BUTTON of MACT read through
     ACTION of G/control.c`
   - `a76a5e80317a7696 platform`, then `RECON: PLAYER.C:2606-2607: BUTTON of MACT read through
     ACTION of G/control.c`
   - `33e91a33992ff806 platform`, then `RECON: PLAYER.C:2612-2614: BUTTON of MACT read through
     ACTION of G/control.c`
   - `21a1a2019d4fd6a2 platform`, then `RECON: PLAYER.C:2639-2643: BUTTON of MACT read through
     ACTION of G/control.c`
   - `2f9f3462306ceaf7 platform`, then `RECON: PLAYER.C:2646-2647: BUTTON of MACT read through
     ACTION of G/control.c`
   - `c3e9a559365706d2 platform`, then `RECON: PLAYER.C:2653-2654: BUTTON of MACT read through
     ACTION of G/control.c`
   - `f28d4a7d6b0a245a platform`, then `RECON: PLAYER.C:2665-2666: BUTTON of MACT read through
     ACTION of G/control.c`
   - `2f26037cdf69467b platform`, then `RECON: PLAYER.C:2682-2693: BUTTON of MACT read through
     ACTION of G/control.c`
   - `989f62900a28fdc9 type`, then `RECON: PLAYER.C:6183: the return type the source leaves to
     implicit int`
   - `7d2f2086109e67ac type`, then `RECON: PLAYER.C:3240: %ld of a 32-bit value printed %d`
   - `102ee66a77f34279 type`, then `RECON: PLAYER.C:3245: %ld of a 32-bit value printed %d`
4. `tools/check/converge.json`: `python3 -B tools/check/converge.py --count`, run once (it rewrites
   the file): `player.c` 58 to 11, the other five as they are.
5. `tools/check/style-allow.txt`, two rows, word for word, each allowing one count of one rule in
   one file, for lines the source's text makes: `Game/src/player.c brace 461 one-line if and
   else of RECON: PLAYER.C:1565, 2609-2627, 3965` and `Game/src/player.c type 117 the local short
   i, damage_source; of RECON: PLAYER.C:63`. Why, as AGENTS.md section 2 rule 3 asks: the lines
   are the source's text, which section 5 makes `player.c` equal to and section 9 does not
   outrank; `python3 -B tools/check/style.py --check 06b1b36` on the spike without the two rows
   prints `Game/src/player.c brace 461 was 457` and `Game/src/player.c type 117 was 116` and
   exits 1; with them it prints `style: not worse than` and exits 0. The issue that converges
   the file takes a row out if its line is gone then.

Do not rename, do not reformat, do not split a function. Not here: the lines of the table that
stay.

**Not here**: the third argument of `FTA` (M3-25, merged first); the engine's `tiles[]` (M3-20);
the unset `x2`, `y2`, `z2` (M3-28); the drawing lines of rows 7, 8 and 11 (M5-03); the shareware
branch (M9-03); `ud.hideweapon` and `ud.gitdat_mdk`, the configuration and menu lines that feed
them (M5-09, M6-05) and the other `vscrn` calls (`G/game.c`, `G/menues.c`); `BUTTON` and the
keyboard (M6-10); the host's `rand()` (M5-18); 1.3D and 1.4 branches, which come after
convergence (AGENTS.md section 5).

**The proof** (AGENTS.md section 5, a fix toward vanilla). No corpus line diverges before this
change, so none can match after it: the proof is the `RECON:` line of each row of the table,
which the pull request gives row by row beside the tree's line after the change, and
`converge.py`, which compares the two texts. No trace the port writes changes (row 3 of the table
of `docs/backlog/SKEPTIC.md`), and `python3 -B tools/trace/status.py --improved BASE` on the
spike, whose status file is the base's, prints `status.py: no line better than in 06b1b36` and
exits 1, as that file says of it.

**Measured by the drafting agent**, spike of one local commit `004161b` on `06b1b36`, never
pushed, GCC 16.2.1, Clang 23.1.7, MinGW-w64 GCC 16.2.0 with Wine 11.23, machine loaded (load
average 25 to 32 during the runs; five other agents built and played). The spike carries over
the first round's commits, taken on `a861ccf` (`c37226a` to `1416a13`, branch `spike-315`, left
as it is), by `git apply --3way`, which applied cleanly; then the tests of `VOLUMEONE` out, the
allowlist and the counts again, and the stores of row 4 put back.

- Units: 58 hunks not allowed = class 1: 25, class 3: 11, class 4: 21, class 6: 1.
- Before, `06b1b36`: the acceptance command exits 1 in 62 s, after the build, at the `grep -x`:
  `converge.py Game/src/player.c` ends `Game/src/player.c: 58 not allowed, 2 allowed` and nothing
  after it runs. `python3 -B tools/trace/status.py --improved 06b1b36` exits 1 with `status.py: no
  line better than in 06b1b36`.
- After, `004161b`: `converge.py Game/src/player.c` ends `Game/src/player.c: 11 not allowed, 20
  allowed`; the acceptance command, whole, exits 0 twice, in 251 s and 297 s, with `converge.py: the
  counts of tools/check/converge.json hold` and `100% tests passed out of 177` (247.6 s and 294.5 s
  of test time); `git status` clean and `TMPDIR` empty after each. `status.py --check`: exit 0.
- No trace moves: `tests/corpus-status.txt` is not touched and `status.py --check` exits 0; the 6
  `retail`, the replay and the `own` tests pass in those runs. Frames: `ctest -L "^selfframes$"` on
  GCC, 3 of 3, exit 0, 40 s. On Clang (`build-clang`) the same label ends `67% tests passed, 1 tests
  failed out of 3`, exit 8, 22 s: `frames_1.5/demo1`. It fails the same way on the base: M5-03 has
  its cause (`sintable[]`, row 11); the drafting agent did not build the base with Clang.
- Other builds, `ctest --test-dir DIR -L "retail|replay|own|unit" -j8 --no-tests=error` under
  `timeout 1800`, each exit 0: `build-clang` 174 of 174 in 140 s; `build-uchar`
  (`-funsigned-char`) 174 of 174 in 193 s; `build-mingw` under Wine 11.23 (the prefix inside the
  build directory) 166 of 166 in 230 s; `wineserver -k` with that prefix: exit 1, no server was
  running.
- `baseline.py --print`: `player.c` 188 before, 199 after (+11); total 1898 before and 1909 after;
  long functions 123 before and after. `style.py --check 06b1b36`: exit 1 without the two rows of
  step 5 (`Game/src/player.c brace 461 was 457`, `Game/src/player.c type 117 was 116`), exit 0 with
  them. `licences.py` (no finding in 377 files) and `layers.py` (no finding in 114 files): exit 0.
- `covered.py 06b1b36 HEAD`: exit 1 in 404 s; `Game/src/player.c: 1507 of 2456 lines`; the changed
  lines no play reaches are in "Not tested by it".
- `covered.py --reached` at `06b1b36` on the lines the table names: see the class 4 notes above
  and "Not tested by it" (exit 1 in 434 s: lines not executed).

**The warnings.** `python3 -B tools/check/baseline.py --check 06b1b36` exits 1 with
`Game/src/player.c: warnings 188 -> 199` and a last line that starts `baseline: worse
than`. AGENTS.md section 6 allows the 11 that the lines made equal to the source bring where
the issue names the file and the counts: `player.c` 188 before, 199 after; 12 come
and 1 goes. Come: 8 unused variables (`i` three times, `j`, `x1`, `x2`, `y1`, `damage_source`),
2 `-Wpointer-sign` (the `sprintf` and `sendscore` that take `tempbuf`, a `u8` array), 1
`-Wdangling-else` (the walking sound), 1 `-Wmissing-braces` (`fdmatrix`). Goes: 1
`-Wsign-conversion`. No other file's count rises and no function becomes longer than the limit
allows: long functions 123 before and after. The pull request shows the tool's output and exit
status as they are and does not call the check passed.

**Tested by the acceptance command**, each thing singly, run on `004161b` by the drafting agent
(the `grep -x` of the command and `converge.py --check`; "last line" is the tool's last line for
the file):

- each line that goes stays gone: `info.dz = 0;` put back after `CONTROL_GetInput( &info );`
  (row 15), `if (VOLUMEONE) break;` put back after `case TRIPBOMB_WEAPON:` (row 44), the first
  `else if(screenpeek == p->frag_ps)` put back (row 37), `short j,cw;` back to `short cw;` (row 2)
  or `sgn` back to `ksgn` (row 41) each make the last line `12 not allowed, 20 allowed`, the
  `grep -x` exit 1 and `--check` exit 1 with `12 not allowed, committed 11`;
- the allowlist is complete: its last line removed makes the last line `12 not allowed, 19
  allowed`, the `grep -x` exit 1 and `--check` exit 1;
- an allowlist line whose hunk is gone is seen by the `grep -x` and not by `--check`: the first
  `%d` of the frag lines turned back into `%ld` makes the last line `11 not allowed, 19
  allowed`, `grep -x` exit 1, `--check` exit 0. An extra line with a hash that matches no hunk
  is seen by neither (the tool counts hunks): `11 not allowed, 20 allowed`, both exit 0;
- an `ACTION` hunk keeps its text: `ACTION(gamefunc_Jump)` changed to
  `ACTION(gamefunc_Crouch)` makes the last line `12 not allowed, 19 allowed`, both exit 1;
- the simulation: `<<6` changed to `<<5` in `p->posxv += ((sync[snum].fvel*doubvel)<<6);` (the
  first line of the movement of `processinput`, `G/player.c:3148`) makes both exit 1 and, after a
  rebuild, `ctest -L "retail|replay|own|unit|selfframes"` ends `27% tests passed, 130 tests
  failed out of 177`, exit 8, 325 s (the trace tests of `trace_1.5/demo2@E1L5` among them);
- the build: the compile of `player.c` on 64 bits with GCC. Clang, `-funsigned-char` and MinGW are
  not in the command: the drafting agent ran each once, above.

**Not tested by it**: any edit inside a hunk that stays not allowed (the `tiles` lines of `shoot`,
rows 54 to 59, and the lines of rows 3, 4, 7, 8 and 11): the count does not see the text.
Shown: `.dim.height` changed to `.dim.width` in the first `shoot` line makes the last line `11 not
allowed, 20 allowed`, both exit 0. Every changed line no play reaches, with its `RECON:` line
(`covered.py 06b1b36 HEAD`, `G/` of `004161b`): `G/player.c:1879` (`RECON: PLAYER.C:2591`, the
medkit bit), `1899` (2611), `1902` (2614), `1903` (2615), `1905` (2617), `1907` (2619), `1908`
(2620), `1909` (2621), `1911` (2623), `1914` (2626) in `getinput`; `2516` and `2517` (3254, 3255,
the `sprintf` and `sendscore` of the second frag line); `3905` (6183, the `getspritescore`
header); `4024` (6297, the `100` of `computergetinput`). The class 4 lines that go, measured at
`06b1b36` with `covered.py --reached`: the FIX_00026 test `G/player.c:1373` ran 77766 times, true
each time; `1813` (`info.dz = 0;`), `1881`, `1896`, `1907`, `1939`, `1943`, `1946`, `1947`, `1955`,
`2057` and `2063` of `getinput`, `2582` and `2596` (the FIX_00076 tests), `4074`, `4085` and
`4116` of `computergetinput`: `not executed`; the lines after the four tests of `VOLUMEONE`
(`3569`, `3612`, `3629`, `3637`) ran 13, 10, 2 and 13 times, and the tests are dead. The
`if (!VOLUMEONE)` of `1879` and the four `if (VOLUMEONE) break;` are no code for gcov. Also not
tested: the frames of a game with `HideWeapon` set; the style rows (the command does not run
`style.py`); `--zero`.

**Decided by the coordinator** (the answers to the first round's questions).

- `ACTION` for `BUTTON` is `platform`, one allowlist line per hunk; no `#define`.
- The two rows of `style-allow.txt` are accepted, in M3-25's form, where `style.py --check BASE`
  fails without them.
- `x2`, `y2`, `z2` of `computergetinput` stay not allowed and are M3-28's.
- The warnings are accepted under AGENTS.md section 6, with the counts and the kinds named.
- The run-time tests of `VOLUMEONE` go, as in M3-14; the shareware branch comes with M9-03.
- The two `%d` for `%ld` hunks get `type` lines, in the words of M3-14.
- The three drawing lines (rows 7, 8 and 11) are M5-03's, after M5-02 and M5-18: that issue
  existed before this text and no new one is made. What the drafting agent measured of them in
  round two is recorded there.
- Row 4 stays with row 3, as the drafting agent left it in round two: with the three stores
  out, the first `cansee` of `computergetinput` would read the tree's 0 where it reads the goal
  player's position, one invented value for another, and no line of the source decides
  between them. Both rows are M3-28's.

**Measured by the coordinator**, 2026-12-20, on `master` at `77e2d78` (the code of `3d62ae2`,
which is the code of `06b1b36`: `git diff 06b1b36 77e2d78` names no file of `Game`, `Engine`,
`Platform`, `tools`, `tests` and no `CMakeLists.txt`) with the spike's commit `004161b` carried
onto it by `git cherry-pick`, in a tree of its own, never pushed; GCC 16.2.1, `nice -n 19`,
other agents running.

- On `77e2d78` `converge.py Game/src/player.c` ends `58 not allowed, 2 allowed`, and the 58
  hashes are the table's, in the table's order (a script held the two lists together). With
  the spike it ends `11 not allowed, 20 allowed`, the 11 being rows 3, 4, 7, 8, 11 and 54 to
  59, and `converge.py --check` passes with `player.c` at 11 and the other five counts as they
  are (`actors.c` 14, `gamedef.c` 5, `global.c` 37, `premap.c` 61, `sector.c` 14: M3-14 and
  M3-16, in work, move the first and the last).
- The command: on the base exit 1 in 43 seconds, at the `grep -x`; with the spike
  exit 0 twice, in 285 and 215 seconds, `100% tests passed out of 177` each time; `git
  status` clean and `TMPDIR` empty after each. The count of tests is the tree's: M5-02, in
  work, adds three.
- Read in the source by the coordinator: every `RECON:` line this text cites outside the
  table, with the `#if` lines round it, and the lines each of the 18 allowlist lines cites
  (each range holds the `BUTTON` lines or the line of its `type`; six ranges start on the
  empty line before them, as the tool prints the hunk). The draft had 6300 lines for `RECON:
  PLAYER.C` (6611), `1161` for the `#ifdef NAM` of 1159, `G/` for `E/fixedPoint_math.h` and
  the date of the day after: corrected above. The tree lines named outside the table were read
  at `77e2d78`: `G/duke3d.h:99`, `G/control.c:90`, `G/config.c:671`, `G/menues.c:2764`,
  `G/game.c:1812`, `G/player.c:1373`, `1428`, `4074`, `4085-4087`, `4116`.
- `baseline.py --print` on both trees: 123 long functions on each, and no long function of
  `player.c` grows (`displayweapon` 486 lines to 479, `getinput` 322 to 239, `processinput`
  1666 to 1663, the other four as they are).
- Not run by the coordinator: the three other build directories, `covered.py` and the breaks;
  those are the drafting agent's, above, and the author runs each.

**Started on the `master` that has pull requests 241 and 242** (M3-14, merged as `1ed0224`,
and M3-16, merged as `6eb369b`), 2026-12-20. They changed `Game/src/actors.c` and
`Game/src/sector.c`, the allowlist of each and their counts in `tools/check/converge.json`
(14 to 2 and 14 to 0), and no other file: on that tree `converge.py Game/src/player.c` ends
`58 not allowed, 2 allowed`, and with the coordinator's trial carried onto it `11 not
allowed, 20 allowed`, `converge.py --check` passing (the tool alone; the command was not
run again there). The trial's patch is the same on the three trees apart from its `index`
lines. The counts of tests are the tree's: M5-02, in review as pull request 243, adds three
to the label list.

**Settled after the author's report, before its review** (pull request 244 on the head
`62161ff`, base `64ba2a0`), 2026-12-27:

- The diff of the pull request is the coordinator's trial as carried onto `64ba2a0`, byte
  for byte apart from the `index` lines (`git diff 64ba2a0 62161ff` held against the trial's
  patch): 4 files, 72 lines added, 144 removed.
- The totals of `baseline.py --print` on this base are 1926 warnings before and 1937 after,
  where this text has 1898 and 1909 on `06b1b36`: pull requests 241 and 242 brought 14
  each. The counts of `player.c`, 188 and 199, and the 123 long functions are this text's.
- The break of the simulation (`<<6` written `<<5`): the author's run ends `27% tests
  passed, 129 tests failed out of 177`, where the drafting agent's ended with 130 on its
  tree (read in the author's log; which test differs was not looked for). The break shows
  that the trace tests fail; the count is the tree's and the run's.
- The author named the warnings from a compile of its own with the tool's flags, whose
  tally is one under `baseline.py`'s on both trees; the difference, 11, and the kinds are
  this text's.
- `covered.py 64ba2a0 HEAD` exits 1 and lists the 14 lines "Not tested by it" names, with
  the same numbers.

**Seen by its review** (pull request 244 on the head `62161ff`, accepted and merged as
`5ad4c45`), 2026-12-27: nothing against the change. The command by the coordinator on `master`
at `5ad4c45`: exit 0 once, in 167 seconds, with `Game/src/player.c: 11 not allowed, 20
allowed`, `converge.py: the counts of tools/check/converge.json hold` and `100% tests passed
out of 177`; `git status` clean and `TMPDIR` empty after it.

- Ten breaks, none survives; the two survivors this text states (an allowlist line with a
  hash of no hunk, `.dim.width` in the first `shoot` line) were run and hold. The 127 traces
  the port writes are the same bytes on the base and on the head. `build-clang` and
  `build-uchar` 174 of 174, `build-mingw` under Wine 166 of 166. `covered.py` lists the 14
  lines of "Not tested by it" and no other.
- Row 35 and "The class 1 hunks" say the tree had a local `u8 text[512]`: it had `char
  text[512];`. The tool prints both as `u8`, and the words were taken from its output. The
  two `-Wpointer-sign` of "The warnings" are counted rightly.
- "No line is reformatted" was this text's, and the trial it gave turns a line of eight
  spaces after the walking-sound block into an empty line and drops the three empty lines
  after the removed `switch(ControllerType)`: blank lines beside changed lines, a note.
- The `brace` row of `tools/check/style-allow.txt`, this text's words, names `RECON:
  PLAYER.C:1565, 2609-2627, 3965`. The change brings 11 sites the rule counts: 8 in those
  lines and three at `RECON: PLAYER.C:2683`, `2686` and `3935`; 7 go: 457 to 461. The row
  reads as a list and is not one. The issue that next changes that row names the three.
- The pull request's table gives `RECON: PLAYER.C:3832-3833` and `3934-3935` for rows 41 and
  42, whose lines are 3833-3834 and 3935-3936; this text's rows hold them. Its tally of
  warnings by name leaves out one `-Wmisleading-indentation` (`player.c:117` on the base),
  which is why it is one under the tool's on both trees.
- With Clang, `frames_1.5/demo1` stops at frame 163, tic 492, on the base and on the head
  alike (M5-03 owns it), so no test compared the frames after it between the two trees, and
  this change touches `displayweapon`. With GCC the frames of the three demos are equal.
- Not checked by the review: the base in `build-uchar` and `build-mingw`; the 14 lines no
  play reaches, at run time; the frames of a game with `HideWeapon` set; the corpus lines of
  1.4 and 1.3D; the EXE (no line of the diff cites an address).

**Settled when M5-03 was brought to standard**, 2026-12-27: this text gives the three drawing lines,
rows 7, 8 and 11 of its table, to M5-03. M5-03 keeps row 11, the launcher line of `displayweapon`,
which two frames of the EXE prove. Rows 7 and 8, the mask lines of `displaymasks`, are M5-20's,
which first needs a play that draws the mask; they stay for M3-20 after it, as this text says.

## M3-16 Converge sector.c

- Kind: fix
- Depends: M1-16, M3-06, M3-07, M3-12, M3-25
- Traces: unchanged: what goes or comes is declarations of locals nothing reads, one store to such a local, one pair of parentheses, a prototype and comments; the line with a version test stays, and 1.4 and 1.5 give it the value the source gives
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py Game/src/sector.c | grep -x "Game/src/sector.c: 0 not allowed, 8 allowed" && python3 -B tools/check/converge.py --check && python3 -B tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own|unit" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `Game/src/sector.c` equals `RECON: SECTOR.C` built as 1.5, apart from 8 hunks on
`tools/check/allowlist/sector.c.txt`, each with one of the five reasons of AGENTS.md section 5
and a citation. The count of `sector.c` in `tools/check/converge.json` falls from 14 to 0: the
file has converged, the first of the six. M3-25, merged before this issue starts, takes the
count from 39 to 14. The rulings of the coordinator apply: `pointer` only for a pointer the
EXE keeps in 32 bits, `version` only for a branch that cites an EXE address, `bug` only with
an address. The proof is the tool's last line for the file, `converge.py --check` with the
committed count, and the traces.

This issue is for the author who has read AGENTS.md and this text and nothing else.

**What the tree has**, on the tree M3-25 leaves. `G/` is `Game/src/`; `RECON:` is
`build/refs/recon` after `sh tools/check/fetch_refs.sh`. The `G/` line numbers are those of
`master` at `50294ad`: M3-25 changes 27 lines of this file in place and moves none.

- `python3 -B tools/check/converge.py Game/src/sector.c` ends `14 not allowed, 3 allowed`;
  `tools/check/converge.json` holds 14; the allowlist has 3 lines (the `krand` calls of
  `checkhitsprite`, `bug`, M3-01). 17 hunks, 17 distinct hashes.
- Each `RECON:` line cited below was read with its `#if` block by the drafting agent (all lie
  in the 1.5 text; the `WW2` blocks of the file hold no line a hunk cites), and its text again
  by the coordinator.
- The tree's text is the 2003 text with spelling changes. No hunk is a rewritten function.
- In the tool's output `-` is the source and `+` the tree.

**What the original does.** One row per hunk, in the order `converge.py` prints them. Class:
1 a spelling or an unused local the source's text brings back; 2 a pointer the EXE keeps in 32
bits; 3 a call into the platform layer; 4 a change of behaviour the tree made; 5 code the
source has and the tree lacks; 6 an original bug that needs explicit code. End: what the hunk
is after this issue.

| # | Unit | Hash | G/ | What differs | Class | End | RECON: |
|---|---|---|---|---|---|---|---|
| 1 | (file) | 8150f4548fb7f304 | 210-212 | a prototype of `FindDistance3D` under two lines of comment; the source has none | 1 | goes | 208-215 |
| 2 | cheatkeys | a22424fb007df155 | 2451 | `!PLUTOPAK \|\|` in the quick-kick test | 4 | stays `version` | 2422-2423 |
| 3 | cheatkeys | d0b2d4cb4397cadf | 2720 | `j < MAX_WEAPONS &&` before `p->gotweapon[j]` | 6 | stays `bug` | 2757-2758 |
| 4 | checkhitceiling | 9aec5771b1b5db82 | 1868 | locals `q`, `darkestwall`, `darkestceiling`, `nfloors`, `nceilings`, `wal` left out | 1 | goes | 1865-1867 |
| 5 | checkhitsprite | 52f3774226cf2479 | 1943 | locals `l`, `nextj` left out | 1 | goes | 1940 |
| 6-8 | checkhitsprite | 22561e4f556a7e5c, e5322638bd75adef, 97cf1d165ace116b | | `krand` calls in the EXE's order | 6 | stay `bug`, as they are | |
| 9 | checkhitswitch | 9c3333f17bdd58b2 | 1477 | one pair of parentheses fewer round `(sprite[x].hitag) == lotag` | 1 | goes | 1472 |
| 10 | checkhitwall | b7ba8b30daff904a | 1563-1564 | locals `nfloors`, `nceilings`, `nextj` left out | 1 | goes | 1559-1560 |
| 11 | checkhitwall | 58b230fa62f9ca89 | 1564 | local `s` left out | 1 | goes | 1562 |
| 12 | getanimationgoal | 33de185db88e8fd5 | 338 | the source gives no return type; the tree writes `int32_t` | 1 | stays `type` | 333 |
| 13 | operateactivators | 43f6e3777ae92162 | 1015 | local `nexti` left out | 1 | goes | 1010 |
| 14 | operatesectors | 671cca3b8dd69b91 | 553 | `sect_error` declared in a comment only | 1 | goes | 548 |
| 15 | operatesectors | 0811a982c1867969 | 556 | `sect_error = 0;` in a comment only | 1 | goes | 551 |
| 16 | operatesectors | 6564de8007b2e1b7 | 885 | `sector[SPRITE_AT(i).sectnum]` for `sector[SECT]` | 6 | stays `bug` | 880 |
| 17 | setanimation | 32769bed0c72a047 | 352 | the source gives no return type; the tree writes `int32_t` | 1 | stays `type` | 347 |

Counts: class 1: 11 hunks (9 go: 1, 4, 5, 9, 10, 11, 13, 14, 15; 2 stay `type`: 12, 17);
class 4: 1 (hunk 2); class 6: 5 (3 allowed already, 2 of M3-07 that get their line); classes
2, 3 and 5: 0. After this issue 9 hunks are gone and 8 are allowed: the 3 there are and 5 new.

Points the file has of its own:

1. Hunk 2, `!PLUTOPAK ||`. `PLUTOPAK` is `game_version >= VERSION_1_4` (`G/duke3d.h:101`), and
   the 1.5 build of the source defines it (`RECON: DUKE3D.H:43`): for 1.4 and 1.5 the line
   has the source's value. The tree's comment on it names `FIX_00066`, a change of another
   port, which is no evidence. The EXEs decide, read by the drafting agent and again by the
   coordinator with `tools/tracespike/ledis.py`: EXE 1.5 0x5e23e tests `quick_kick`
   (`[esi+0x2f0]`), 0x5e248 `curr_weapon` against 0, 0x5e252 `kickback_pic`, and 0x5e26c calls
   `FTA` with 0x50; EXE 1.4 0x5ddbe, 0x5ddc8, 0x5ddd2 are the same three tests; EXE 1.3D 0x533c0
   tests `quick_kick` (`[esi+0x2e6]`) and goes to `mov eax,0x50` at 0x533ca with no test of the
   weapon. The shareware 1.3D EXE has the 1.3D code at 0x53140 to 0x5315a; AGENTS.md section 3
   has no form to cite that EXE, so no line of the tree cites it. The tree's line equals every
   EXE. It stays, with the reason `version` and a comment that cites the addresses (see
   "Decided by the coordinator"). No corpus line runs the kick: `covered.py --reached` gave
   `G/sector.c:2451` and `2454` as not executed (the drafting agent, on `a861ccf`).
2. Hunks 3 and 16 are M3-07's (pull request 221): explicit code for two reads the EXE makes
   outside an array. They stay, each with a line of reason `bug` and the address M3-07 gives:
   EXE 1.5 0x5e8f2 reads `gotweapon[j]` with a 32-bit address, and 0x5e8fa and 0x5e912 send `j`
   above 11 to 0x5eaf3, where the guard sends it too; EXE 1.5 0x5a39d reads `sprite[i].sectnum`
   with `i` of -1 (`SPRITE_AT`, `G/duke3d.h:601`). Lines 2720 and 885 run in the corpus (1287
   and 5 times on `a861ccf`, the drafting agent's count).
3. The comment before the guard of hunk 3 names two cases of `j` above 11. There is a third,
   which the review of pull request 221 found: the previous-weapon key. `RECON:
   PLAYER.C:2570-2571` gives the key the value 11, so `j` is 10 at `RECON: SECTOR.C:2641`;
   `2650-2653` make it the direction -1, which is 0xffffffff in the `unsigned long` of `2409`;
   the loop of `2656` gives `j` a weapon when it finds one, and leaves it when it ends at `i
   == 10` (`2698-2701`) or does not start: its test is false with `curr_weapon` of 10, the
   detonator. The next-weapon key leaves 1, a weapon: not this case. This issue completes the
   comment. Whether a corpus line ends the loop that way was not measured.
4. Hunks 14 and 15: the tree keeps `sect_error` in two comments. The source declares it and
   stores 0 in it (`RECON: SECTOR.C:548`, `551`); nothing reads it. Both lines become code.
5. Hunk 1: the tree declares `FindDistance3D` in `G/global.h:13`. The three lines go and the
   file includes that header, as `G/sounds.c:36-37` does. `converge.py` compares no
   `#include` line.
6. No hunk is a call into the Apogee sound code, DOS or the timer, and no line of the file
   reads a word of the script as an address (`*actorscrptr[SHOTSPARK1]`, `RECON:
   SECTOR.C:2054`, is a number): no line of reason `platform` or `pointer`.

**The change.** Three files: `G/sector.c`, `tools/check/allowlist/sector.c.txt`,
`tools/check/converge.json`. Where a text is given it is word for word. No rename, no
reformatting, no split, no other comment.

1. Hunk 1: the two comment lines and `int FindDistance3D(int ix, int iy, int iz);` go;
   `#include "global.h"` comes on the line after `#include "duke3d.h"`.
2. Hunks 4, 5, 10, 11, 13: the declarations as the source has them, with the tree's
   spelling of the types: `short i, j, q, darkestwall, darkestceiling;`, `signed char
   nfloors,nceilings;` and `walltype *wal;` in `checkhitceiling`; `short j, k, l, nextj, p;`
   in `checkhitsprite`; in `checkhitwall` `signed char nfloors,nceilings;` and `short nextj;`
   before `walltype *wal;`, and `spritetype *s;` after it; `short i, j, k, *p, nexti;` in
   `operateactivators`.
3. Hunks 14 and 15: `uint8_t  sect_error;` and `sect_error = 0;` without the `//`.
4. Hunk 9: `if( ((sprite[x].hitag) == lotag) )`.
5. Hunk 2: the line stays. The comment line under it, `// FIX_00066: ...`, is replaced by
   two lines: `// 1.3D kicks whatever the weapon: EXE 1.3D 0x533c0 tests quick_kick alone; EXE
   1.4` / `// 0x5ddc8 and EXE 1.5 0x5e248 test curr_weapon and kickback_pic too.`
6. Hunk 3: the comment before the guard becomes: `j is 0xffffffff when no weapon key is down
   and when the previous-weapon key finds none (its loop does not start, as with the
   detonator in hand, or ends at i == 10); it is 12 to 14 when bits 8 to 11 of the input hold
   13 to 15. EXE 1.5 0x5e8f2 reads gotweapon[j] with a 32-bit address; 0x5e8fa and 0x5e912
   send j above 11 to 0x5eaf3, where this guard sends it too: the read decides nothing.` The
   author breaks it into comment lines of at most 100 columns.
7. `tools/check/allowlist/sector.c.txt`: five lines after the three it has, each one line of
   the file (hash, reason, one space, the words with single spaces):
   - `a22424fb007df155 version`, then `EXE 1.3D 0x533c0: 1.3D tests quick_kick alone; EXE 1.4
     0x5ddc8 and EXE 1.5 0x5e248 test the weapon`
   - `d0b2d4cb4397cadf bug`, then `EXE 1.5 0x5e8f2: gotweapon[j] read with a 32-bit address; j
     above 11 leaves at 0x5e8fa, 0x5e912`
   - `33de185db88e8fd5 type`, then `RECON: SECTOR.C:333: getanimationgoal has no return type,
     int, 32 bits: i32`
   - `32769bed0c72a047 type`, then `RECON: SECTOR.C:347: setanimation has no return type, int,
     32 bits: i32`
   - `6564de8007b2e1b7 bug`, then `EXE 1.5 0x5a39d: sprite[-1].sectnum read from the end of
     palette[] when no effector is idle`
8. `tools/check/converge.json`: `python3 -B tools/check/converge.py --count`, run once (it
   rewrites the file): `sector.c` 14 to 0, the other five as they are.

Not here: the `FTA` calls (M3-25); `j` and `q` of `operatesectors` (M3-06, merged); the other
files of M3-14 to M3-19; the macros of `G/duke3d.h` the file uses (`SECT`, `T1`, `SLT`:
`converge.py` compares no header); the 1.3D table of M8, which gains hunk 2.

**The proof** (AGENTS.md section 5, a fix toward vanilla). No corpus line diverges before
this change, so none can match after it: the proof is the `RECON:` line of each row, which
the pull request gives row by row beside the tree's line after the change, the EXE addresses
of hunk 2 with their disassembly (the three tests of 1.5 and of 1.4, the one of 1.3D, and no
more of the EXEs than that), and `converge.py`, which compares the two texts. No trace the
port writes changes (row 3 of the table of `docs/backlog/SKEPTIC.md`), and `python3 -B
tools/trace/status.py --improved BASE` exits 1 with `no line better than`, as that file says
of a status file that is the base's.

**Measured by the drafting agent**, 2026-12-20, on `a861ccf`, where M3-25, M3-06, M3-21 and
M3-27 were not merged (43 hunks then, 40 not allowed; a spike of three local commits, never
pushed; GCC 16.2.1 and Clang 23.1.7). What still holds of it:

- Warnings by `baseline.py --print`: `sector.c` 85 before, 99 after. The 14 that come: 13
  `-Wunused-variable` (`darkestceiling`, `darkestwall`, `l`, `nceilings` twice, `nexti`,
  `nextj` twice, `nfloors` twice, `q`, `s`, `wal`) and 1 `-Wunused-but-set-variable`
  (`sect_error`). None goes.
- `covered.py --reached` on that tree: lines 2451 and 2454 not executed; 2720 1287 times;
  885 5 times; 1477 2174 times.
- Clang there: every trace test passes on the base and on the spike.
- `tools/trace/port.py 1.3d/demo1` answers `is a line of version 1.3d, not 1.5`: no test plays
  a 1.3D line, so hunk 2 is unmeasured for 1.3D.

**Measured by the coordinator**, 2026-12-20, on the tree M3-25 leaves: the head `9931328` of
pull request 237, whose code is that of `50294ad`, with the spike of M3-25 carried onto it
(`converge.json` by `--count`), then the drafting agent's three commits carried over and
`converge.json` made again. GCC 16.2.1, Clang 23.1.7, MinGW-w64 GCC 16.2.0 with Wine 11.23,
`nice -n 19`, other agents running.

- Before: the command exits 1 at its `grep`: the tool's last line is `Game/src/sector.c: 14
  not allowed, 3 allowed`.
- With the change: `Game/src/sector.c: 0 not allowed, 8 allowed`, `converge.py: the counts of
  tools/check/converge.json hold`, and the command exits 0 twice, in 192 and 175 seconds,
  `100% tests passed out of 174`; `git status` clean and `TMPDIR` empty after each. The diff:
  3 files, 24 lines added, 16 removed.
- `ctest -L "retail|replay|own|unit" -j8` in `build-clang`: exit 0, 174 of 174 in 141
  seconds; in `build-uchar`: exit 0, 174 of 174 in 213 seconds; in `build-mingw` under
  Wine: exit 0, 166 of 166 in 234 seconds.
- `baseline.py --print`: `sector.c` 85 before, 99 after; total 1898 before, 1912 after; long
  functions 123. `style.py --check`, `licences.py` and `layers.py` against the base: exit 0.
- `status.py --improved` against the base: exit 1, `status.py: no line better than`.
- `covered.py` on the change: exit 0 in 461 seconds: every changed line the tool counts
  as executable ran in a play.

**The warnings.** `python3 -B tools/check/baseline.py --check BASE`, BASE the commit the
branch starts from, exits 1 with `Game/src/sector.c: warnings 85 -> 99` and a last line that
starts `baseline: worse than`. AGENTS.md section 6 allows the 14 that the lines made equal to
the source bring, where the issue names the file and the counts: `sector.c` 85 before, 99
after, the 14 listed above. The pull request shows the tool's output and exit status as they
are and does not call the check passed. No other file's count rises, and the count of long
functions stays 123: two functions that are over the limit already grow by two lines each,
`checkhitwall` by declarations the source has and `cheatkeys` by the two comments this text
gives ("Settled").

**Tested by the acceptance command**, each thing singly and what then fails (the
coordinator's trial; "the line" is the `grep -x` of the command):

- each hunk that goes stays gone: the prototype, the two comments of `sect_error`, `nexti`,
  the parentheses, the locals of `checkhitwall`, of `checkhitceiling` or of `checkhitsprite`
  put back as the tree had them each give `1 not allowed, 8 allowed` (the hunks of
  `sect_error` and of `checkhitwall`, which are two each, `2 not allowed`): the line fails and
  `converge.py --check` exits 1;
- the allowlist is complete: any one of its 8 lines removed gives `1 not allowed, 7 allowed`;
  the line fails and `--check` exits 1;
- the allowlist has no line left over: `!PLUTOPAK ||` taken out, `SPRITE_AT(i).sectnum` put
  back to `SECT`, or the guard `j < MAX_WEAPONS &&` taken out each make a hunk equal to the
  source: `0 not allowed, 7 allowed`, `--check` exits 0, and the line fails. It is the one
  part of the command that sees them, but for the guard, which two traces see as well;
- the simulation: with the guard taken out `trace_own/holo` and `trace_own/holster` fail;
  `+ 1` of `ldist` changed to `+ 2` gives `1 not allowed` and `trace_1.5/demo1` fails;
- the build: the compile of `sector.c` on 64 bits with GCC. Clang, `-funsigned-char` and
  MinGW are not in the command: the author runs each once.

**Not tested by it**: the words of the two comments; hunk 2 in any version (no corpus line
presses the kick key, and no test plays a 1.3D line): taken out, it moves no trace; that the
previous-weapon key leaves 0xffffffff (no demo of the project does it; one that presses the
key with the detonator in hand would, and would need the guard); `SPRITE_AT` with `i` of -1,
which no corpus line reaches (M3-07); `FindDistance3D` through `G/global.h` beyond the
compile; the other builds.

**Decided by the coordinator.**

- Hunk 2 stays, with the reason `version`. AGENTS.md section 5 says a version branch is added
  after the file has converged; this one is not added: the tree has it, it equals the three
  EXEs, and the addresses are read. Taking it out would move 1.3D away from its EXE until M8
  put it back. The other way was taken for `FRAMEEFFECT1_13CON` in M3-14, where no EXE was
  read. M8 lists hunk 2 in its table of 1.3D differences and plays it.
- The `FIX_00066` comment is replaced: a branch on the version cites the EXE address of that
  version (AGENTS.md section 5), and another port's change number is no citation.
- The shareware 1.3D EXE is read and not cited: AGENTS.md section 3 gives no form for it. The
  owner decides the form before M9-03.
- The command holds both counts of the file's last line. `converge.py --check` does not see
  an allowlist line whose hunk is gone; the `8 allowed` does. M3-25 is the one open issue that
  changes this file, and it is merged first.

**Started on the `master` that has pull request 239** (M3-25, merged as `3d62ae2`),
2026-12-20. The code of that tree is the tree this text was measured on (`git diff` of `Game`,
`Engine`, `Platform`, `tools`, `tests` and `CMakeLists.txt` against the trial's base prints
nothing); `converge.py Game/src/sector.c` ends `14 not allowed, 3 allowed` on it, and the trial's
patch applies. The counts of tests are the tree's: M5-02, in work, adds three.

**Settled after the author's report, before its review** (pull request 242 on the head
`05b7944`, base `591bf51`), 2026-12-20:

- The diff of the pull request is the coordinator's trial apart from the line breaks of the
  comment of step 6, which this text leaves to the author: five lines where the trial had
  six, so the two lines of that comment that `master` has are written again with the new
  breaks. The diff has 25 lines added and 18 removed where "Measured by the coordinator" has
  24 and 16. The words of the two comments are those of steps 5 and 6.
- "The warnings" said that no function becomes longer than it is. That was false as written
  and is corrected there: `checkhitwall` has 239 lines where it had 237 and `cheatkeys` 482
  where it had 480 (`baseline.py --print` on `591bf51` and on `05b7944`, the coordinator's
  runs). What AGENTS.md section 9 and `baseline.py` hold is the number of long functions:
  123 on both.
- The comment of step 6 and the `bug` line of the allowlist, "0x5e8fa and 0x5e912 send j
  above 11 to 0x5eaf3": read by the coordinator in the 1.5 EXE. 0x5e8f2 compares the byte
  `gotweapon[j]` with 0 and 0x5e8fa jumps to 0x5eaf3 when it is 0; 0x5e909 jumps there when
  `j` is `curr_weapon`, which a `j` above 11 is not; 0x5e90f compares `j` with 11 and 0x5e912
  jumps there when it is above. So a `j` above 11 arrives at 0x5eaf3 whatever the byte holds,
  by 0x5e8fa when it is 0 and by 0x5e912 when it is not: the sentence speaks of the two jumps
  together and does not say that 0x5e8fa tests `j`.
- The failing run on the base prints no line of `converge.py`: `grep -x` prints a line only
  when it matches. The last line, `14 not allowed, 3 allowed`, is seen by running the tool
  alone on that tree.

**Seen by its review** (pull request 242 on the head `05b7944`, accepted and merged as
`6eb369b`), 2026-12-20: nothing against the change. The command by the coordinator on `master`
at `64ba2a0` (the code of `6eb369b`): exit 0 once, in 191 seconds, with `Game/src/sector.c:
0 not allowed, 8 allowed`, `converge.py: the counts of tools/check/converge.json hold` and
`100% tests passed out of 174`; `git status` clean and `TMPDIR` empty after it.

- 29 breaks, none survives: one for each line of each thing under "Tested by the acceptance
  command", each of the 8 allowlist lines among them. The 127 traces the port writes are the
  same bytes on the base and on the head. `build-clang` and `build-uchar` 174 of 174,
  `build-mingw` under Wine 166 of 166.
- The review read the EXEs at every address the diff cites, and each holds what the comment
  or the allowlist line says: the three comparisons of 1.5 and of 1.4 and the one of 1.3D
  for hunk 2 (the shareware 1.3D EXE has the same at 0x53140), the read and the two jumps of
  hunk 3, the read of hunk 16.
- The comment of step 5 says "EXE 1.4 0x5ddc8 and EXE 1.5 0x5e248 test curr_weapon and
  kickback_pic too". The instruction at each of the two addresses compares `curr_weapon`;
  `kickback_pic` is compared ten bytes on, at 0x5ddd2 and 0x5e252, as point 1 of this text
  says. The sentence is true of the code from that address and not of the one instruction:
  a note by the bound of row 13. The words were this text's. The issue that next changes
  that line of `G/sector.c` writes both addresses of each version.
- "The proof" asks for the disassembly of hunk 2 "and no more of the EXEs than that"; the
  pull request also shows four instructions of 1.5 for hunks 3 and 16, at addresses this
  text names. Row 11 was not seen in it; this text did not say whether they may be shown.
- Beyond the list: `#include "global.h"` taken out leaves `0 not allowed, 8 allowed` (the
  tool compares no `#include`) and stops the build, as "Not tested by it" says of
  `FindDistance3D`.
- Pull request 241 was merged between the verdict and the merge: the merged tree was made
  again on `1ed0224` and the command run in it, exit 0 in 230 seconds.
- Not checked by the review: the base in the three other build directories; the corpus
  lines of 1.4 and 1.3D; at run time, what "Not tested by it" lists (hunk 2 in any version,
  the previous-weapon key that leaves `j` at 0xffffffff, `SPRITE_AT` with `i` of -1).

## M3-17 Converge gamedef.c

- Kind: fix
- Depends: M1-16, M3-02, M3-09, M3-10, M3-11
- Traces: unchanged: where the corpus runs a line that goes, the 1.5 data give it the value the source text gives; the proof of each line is its RECON text
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py Game/src/gamedef.c | grep -q "^Game/src/gamedef.c: 6 not allowed" && python3 -B tools/check/converge.py --check && python3 -B tools/trace/script.py 1.5 && python3 -B tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own|unit" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `Game/src/gamedef.c` equals `RECON: GAMEDEF.C` built as 1.5, apart from hunks on
`tools/check/allowlist/gamedef.c.txt`, each with one of the five reasons of AGENTS.md section 5
and a citation, and apart from the 6 hunks this issue leaves not allowed because no reason of the
five fits them (listed under "What stays"). The count of `gamedef.c` in `tools/check/converge.json`
falls from 76 to 6. The rule of the coordinator applies: `pointer` only for a pointer the EXE keeps
in 32 bits, `version` only for a branch that cites an EXE address, `bug` only with an address. This
issue does not reach `--zero`; its proof is `converge.py --check` with the committed count, the
compiler dump `script.py 1.5` and the traces. Of the 6, four are M3-24's, which is held, one
is M3-25's and one has a note in M3-20.

This issue is for the author who has read AGENTS.md and this text and nothing else.

**What the tree has**, at `fb54034`, measured by the drafting agent on 2026-12-20, GCC 16.2.1.
`G/` is `Game/src/`, `RECON:` is `build/refs/recon` after `sh tools/check/fetch_refs.sh`.
`git diff --stat fb54034 c18f051` prints nothing for `G/gamedef.c`, `G/funct.h`, `G/duke3d.h`,
`G/global.c`, `G/script_word.c` and the allowlist: their line numbers hold on today's
`master`. Pull request 213 (M3-11) changes one line of `G/global.c` and moves none; it moves
`compilecons` of `G/game.c`. "By the coordinator" has the runs on today's tree.

- `python3 -B tools/check/converge.py Game/src/gamedef.c` prints `76 not allowed, 17 allowed`;
  `tools/check/converge.json` holds 76; `tools/check/allowlist/gamedef.c.txt` has 15 lines. The 76
  hunks have 71 distinct hashes (the `%ld` hunk 771e5d8a849b7a2b stands for five places).
- Each `RECON:` line cited was read with its `#if` block (the drafting agent listed what the
  preprocessor keeps with a script of its own, not committed): none lies under `WW2`, `EDUKE` or
  `NAM`; where the source tests `APPVER_DN3DREV` the line is in the 1.5 branch.
- The file has two halves. The compiler: the keyword table, `keyword`, `transnum`, `transword`,
  `parsecommand`, `passone`, `loadefs`, `copydefaultcons`. Its product is the compiled script and
  the tables of `docs/trace-format.md`, section "Script dump". The interpreter: `parse`, `move`,
  `furthestcanseepoint`, `dodge`, `ifsquished` and the rest. Its product is the trace.
- `python3 -B tools/trace/script.py 1.5` prints `equal: 20 tables` at `fb54034`, exit 0. It plays
  the first tic of the corpus line 1.5/demo1 and holds the CRC32 of the 20 tables against
  `tests/script/1.5.txt`. A change of one stored word of the compiler on 1.5 shows there.

**What the original does.** The table has one row per hunk, in the order `converge.py` prints
them, 76 rows. Class: 1 a spelling that compiles to what the source's text does on 64 bits; 2 a
pointer the EXE keeps in 32 bits; 3 a call into the platform layer; 4 a change of behaviour the
tree made (a hunk with one such line is class 4); 5 code the source has and the tree lacks; 6 an
original bug that needs explicit code. End: what the hunk is after this issue.

| # | Unit | Hash | What differs | Class | End | RECON: |
|---|---|---|---|---|---|---|
| 1 | (file) | b136f95245c28946 | `last_used_text` split off the declaration of the u8 flags and made non-static; the `static` goes back | 1 | stays `type` (aa423985) | 79 |
| 2 | (file) | ddaf3aed657448ab | prototypes of `FixFilePath` (header `global.h` now), `lotsofmail`, `lotsofpaper` (the source calls the last two undeclared: `funct.h`) | 1 | goes | 9797, 9807, 5586 |
| 3 | (file) | fc562a5454ebf8c9 | `defaultcons` without `NUM_DEFAULT_CONS` and the braces round each string | 1 | goes | 7705-7711 |
| 4 | copydefaultcons | 811ecf68925392f0 | loop bound 3 for `NUM_DEFAULT_CONS`; `TCkopen4load` (game_dir) for `kopen4load`; `plat_fopen` for `fopen` | 4 | goes; `plat_fopen` stays `platform` (50590dbc) | 7720-7723 |
| 5 | copydefaultcons | 2902d4d2079abe12 | `fpo == NULL` for `fpo == -1` | 4 | goes; `plat_fclose` stays `platform` (82deaf0d) | 7727 |
| 6 | copydefaultcons | c5bc9e9b78f61ba7 | `fpo == NULL` for `fpo == -1` | 4 | goes | 7730 |
| 7 | furthestcanseepoint | e3503cfc6e711548 | local `tempang` missing | 1 | goes | 9034 |
| 8 | keyword | 89b6cc536d6f91f8 | cast `(const u8 *)` of `tempbuf` in `strcmp` | 1 | goes | 5127-5128 |
| 9 | loadefs | 6d8b132ae8819880 | `readfromGRP` parameter; local `i` missing | 4 | the parameter goes; `i32 i` stays not allowed (1104baf0, M3-24) | 8807-8809 |
| 10 | loadefs | f22194e95acef89e | prompt of a missing external CON and `copydefaultcons`; `loadfromgrouponly` flow of `fp == 0`; `memset(script)`; `TCkopen4load`; `fp <= 0` and `Error` | 4 | the rest goes; the question stays not allowed (fb43d8f5, M3-24) | 8818-8849 |
| 11 | loadefs | b87bc300b0753b05 | stores of `ud.conCRC[0]` (xDuke netplay) | 4 | goes | none |
| 12 | loadefs | 8265084f4d2105a5 | `passone(readfromGRP)`; the question after warnings; `script_to_word`; `printf` with `%hhd` and `%c` | 4 | the class 4 lines go; the question stays not allowed with `*script` and the `printf` (1fe8262c, M3-24) | 8888-8918 |
| 13 | loadefs | 6645d9a45455b9bc | the question after errors, the `loadfromgrouponly` stores, replaced by `Error(EXIT_SUCCESS, ...)` (`FIX_00071`) | 4 | stays not allowed (M3-24) | 8922-8952 |
| 14 | loadefs | fbf1d51e872b071c | `ud.conSize[0]` store (xDuke netplay); `%d` for `%ld` | 4 | goes; `printf` stays `type` (2bdce0c2) | 8965 |
| 15 | move | cb134d9674e71406 | `moveptr` a 32-bit word; local `j` missing | 2 | stays `pointer` (2bf69103); `j` goes | 9140-9141 |
| 16 | parse | 37155d398fe909b4 | local `sect` missing | 1 | goes | 9455 |
| 17 | parse | 62a64f026e814dff | braces of `if(j == 0)` missing | 1 | goes | 9466-9471 |
| 18 | parse | 579760fe4689e22b | `FIX_00093`: an action word of 2048 stored as 0 | 4 | goes | 9546 |
| 19 | parse | 9a24f4140af107d7 | `tiles[].dim.height` for `tilesizy[]` | 1 | stays, no reason | 9634 |
| 20 | parse | 96a6246c50b87ee3 | `(i16 *)` cast of `&j` for `pushmove` | 1 | stays `type` (96a6246c) | 9747 |
| 21 | parse | 1be6c8c7a8bf36b4 | `%d` for `%ld` | 1 | stays `type` (1be6c8c7) | 9841 |
| 22 | parse | 80522778489f1631 | third argument `0` of `FTA` | 4 | stays, no reason | 11165 |
| 23 | parsecommand | a7cbb2a50efaa866 | `readfromGRP` parameter of `parsecommand` | 4 | goes | 5239 |
| 24 | parsecommand | 63a2f65039234d48 | `tw` an i32 for a u8; `origtptr` declared apart | 1 | goes; `origtptr` stays `type` (c828e654) | 5242 |
| 25 | parsecommand | e5d038dec48000f1 | %ld printed %d; the third argument, which no conversion prints, left out | 1 | the argument comes back; the `%d` stays `type` (6b56a822) | 5268 |
| 26 | parsecommand | 771e5d8a849b7a2b | %ld printed %d (%hd) | 1 | stays `type` (771e5d8a) | 5295 |
| 27 | parsecommand | c2ddd0036191d7bf | %ld printed %d (%hd) | 1 | stays `type` (c2ddd003) | 5310 |
| 28 | parsecommand | b7d91ccc31403442 | %ld printed %d (%hd) | 1 | stays `type` (b7d91ccc) | 5335 |
| 29 | parsecommand | aab15e67a4f6e163 | %ld printed %d (%hd) | 1 | stays `type` (aab15e67) | 5342 |
| 30 | parsecommand | 4db0f4b7320ad581 | %ld printed %d (%hd) | 1 | stays `type` (4db0f4b7) | 5347 |
| 31 | parsecommand | 771e5d8a849b7a2b | %ld printed %d (%hd) | 1 | stays `type` (771e5d8a) | 5416 |
| 32 | parsecommand | b9844ed6b02a38b3 | %ld printed %d (%hd) | 1 | stays `type` (b9844ed6) | 5425 |
| 33 | parsecommand | 2726d2c01fb69102 | braces of `if(i == labelcnt)` missing | 1 | goes | 5433-5436 |
| 34 | parsecommand | 771e5d8a849b7a2b | %ld printed %d (%hd) | 1 | stays `type` (771e5d8a) | 5482 |
| 35 | parsecommand | e998f8aab35d199a | %ld printed %d (%hd) | 1 | stays `type` (e998f8aa) | 5490 |
| 36 | parsecommand | 3a849e2e831b3a95 | `case 55` rewritten in a block with a local `includedconfile[512]` | 4 | goes | 5570 |
| 37 | parsecommand | 37a3ce7d521ad697 | `FixFilePath`; `sprintf` of the name; `TCkopen4load`; `fp <= 0` | 4 | goes; `FixFilePath` stays `platform` (e1fc8fdb) | 5586 |
| 38 | parsecommand | cb3ad3988a58f2c6 | text `ln` for `L`; `%hd`; a second `printf` and `gameexit("")` after the error | 4 | goes; `printf` stays `type` (7a65327e) | 5590 |
| 39 | parsecommand | d2a060352b99acd1 | `includedconfile` for `tempbuf` in the message | 4 | goes | 5596 |
| 40 | parsecommand | cd9c702d0421a544 | `ud.conCRC[0]` store; `readfromGRP` | 4 | goes | 5612-5613 |
| 41 | parsecommand | 2302c12e09e92d9b | closing brace of the block of `case 55` | 4 | goes | 5619 |
| 42 | parsecommand | 771e5d8a849b7a2b | %ld printed %d (%hd) | 1 | stays `type` (771e5d8a) | 5636 |
| 43 | parsecommand | 21328a8db783d817 | %ld printed %d (%hd) | 1 | stays `type` (21328a8d) | 5644 |
| 44 | parsecommand | 771e5d8a849b7a2b | %ld printed %d (%hd) | 1 | stays `type` (771e5d8a) | 5690 |
| 45 | parsecommand | c6dfba15f887672e | %ld printed %d (%hd) | 1 | stays `type` (c6dfba15) | 5699 |
| 46 | parsecommand | 92bd6f2f2048a558 | %ld printed %d (%hd) | 1 | stays `type` (92bd6f2f) | 5725 |
| 47 | parsecommand | aeb088fe48eaeaa2 | %ld printed %d (%hd) | 1 | stays `type` (aeb088fe) | 5731 |
| 48 | parsecommand | 6c2980d450717962 | %ld printed %d (%hd) | 1 | stays `type` (6c2980d4) | 5853 |
| 49 | parsecommand | 330e41db6c18cd2a | %ld printed %d (%hd) | 1 | stays `type` (330e41db) | 5863 |
| 50 | parsecommand | 96d1a7e9a119d0a4 | `readfromGRP`; `script_to_word` for `(long)` | 4 | goes; `script_to_word` stays `pointer` (f0939870) | 5964-5965 |
| 51 | parsecommand | 65a5d1d14921be3d | %ld printed %d (%hd) | 1 | stays `type` (65a5d1d1) | 5971 |
| 52 | parsecommand | c9e0339382203036 | `readfromGRP` | 4 | goes | 7315-7316 |
| 53 | parsecommand | 96d1a7e9a119d0a4 | `readfromGRP`; `script_to_word` for `(long)` | 4 | goes; `script_to_word` stays `pointer` (f0939870) | 7319-7321 |
| 54 | parsecommand | 042136d46d345c95 | `readfromGRP` | 4 | goes | 7327-7328 |
| 55 | parsecommand | 0169bb90b80bf068 | %ld printed %d (%hd) | 1 | stays `type` (0169bb90) | 7335 |
| 56 | parsecommand | 9f314bb7276e74c1 | %ld printed %d (%hd) | 1 | stays `type` (9f314bb7) | 7372 |
| 57 | parsecommand | edd555e495a84f41 | %ld printed %d (%hd) | 1 | stays `type` (edd555e4) | 7395 |
| 58 | parsecommand | b2b482d9fdcfbd2f | %ld printed %d (%hd) | 1 | stays `type` (b2b482d9) | 7421 |
| 59 | parsecommand | 2cc08af47c9062b8 | %ld printed %d (%hd) | 1 | stays `type` (2cc08af4) | 7453 |
| 60 | parsecommand | c3885e84882f9647 | %ld printed %d (%hd) | 1 | stays `type` (c3885e84) | 7468 |
| 61 | parsecommand | 47d86425a79d9e19 | %ld printed %d (%hd) | 1 | stays `type` (47d86425) | 7482 |
| 62 | parsecommand | 376d98a8c221f785 | %ld printed %d (%hd) | 1 | stays `type` (376d98a8) | 7496 |
| 63 | parsecommand | 3b0c114385a64437 | %ld printed %d (%hd) | 1 | stays `type` (3b0c1143) | 7511 |
| 64 | parsecommand | 34ffc40133af1f3f | %ld printed %d (%hd) | 1 | stays `type` (34ffc401) | 7559 |
| 65 | parsecommand | 4eb7a3fb679965f8 | %ld printed %d (%hd) | 1 | stays `type` (4eb7a3fb) | 7566 |
| 66 | parsecommand | 7b011ec94873eddc | `case 60`: a block with `params[30]`, `for` for `while` | 4 | goes | 7591-7593 |
| 67 | parsecommand | cc93565a64ef5d61 | `case 60`: the guess of the version at the 26th word | 4 | goes | 7598-7601 |
| 68 | parsecommand | c73b16e86736b70a | `case 60`: the stores after the loop, with 1.3 defaults | 4 | goes | 7603-7654 |
| 69 | parsecommand | 1dbf92ed4671ebc2 | `case 60`: `lasermode` | 4 | goes | 7655-7658 |
| 70 | parsecommand | c8f9227004743b0b | `case 60`: the `else` of the 1.3 defaults | 4 | goes | 7660 |
| 71 | passone | 64e04e4ed24d988a | `readfromGRP` parameter of `passone` | 4 | goes | 7669-7671 |
| 72 | transnum | 84c3bd53d304abd1 | %ld printed %d (%hd) | 1 | stays `type` (84c3bd53) | 5208 |
| 73 | transnum | ee80d5a4664ead84 | cast `(const u8 *)` of `tempbuf` in `strcmp` | 1 | goes | 5215 |
| 74 | transnum | dce947c84b8a02c3 | %ld printed %d (%hd) | 1 | stays `type` (dce947c8) | 5226 |
| 75 | transword | cd17beeea1b7dde2 | cast `(const u8 *)` of `tempbuf` in `strcmp` | 1 | goes | 5156 |
| 76 | transword | f7ec34ba85e69722 | %ld printed %d (%hd), six lines | 1 | stays `type` (f7ec34ba) | 5168-5177 |

Counts: class 1: 47 hunks, class 2: 1, class 4: 28, classes 3, 5 and 6: 0. The platform calls
(`plat_fopen`, `plat_fclose`, `FixFilePath`) sit in hunks whose other lines are class 4, so they are
counted 4 and their `platform` part stays on the allowlist after the class 4 lines go.

**The class 4 lines**, what the source says, and who runs them. Reach was measured at `fb54034`
with `python3 -B tools/check/covered.py --reached` on those lines (the corpus: the 3 shipped 1.5
demos and the replays; its count is the number of times gcov saw the line).

- Rows 9 to 14 and 36 to 41, 50, 52 to 54, 71 (`readfromGRP`, `includedconfile`, `FixFilePath`,
  `conCRC`, `conSize`, the `Error` of a missing file): xDuke's CON loading by name and checksum
  for netplay. Source: `RECON: GAMEDEF.C:5570-5619` (`case 55`, include), `8807-8965` (`loadefs`).
  Run: lines 723, 727, 728 and 753 of `fb54034` ran 246 times, 1543 to 1564 and 1594 ran 123
  times: they are the `include` and the file read, which the source also does; the removed
  statements only fill `ud.conCRC` and `ud.conSize`, which the trace does not read. The lines
  1550 and 1588 (`Error`) did not run: they need a CON that is absent or has errors. Their
  proof is the source text.
- Rows 66 to 70 (`case 60`, the guessed 1.3 constants): the tree reads 25 values, tests whether
  a 26th keyword follows (`conVersion = 15`) and otherwise sets `gc = 176`,
  `max_ammo_amount[GROW_WEAPON] = 50`, `lasermode = 0` and leaves `spriteqamount` at its
  default. The source, `RECON: GAMEDEF.C:7591-7662`, reads 30 values always. Run: 1370 to 1460
  ran 123 times, the 1.3 branch (1434, 1454, 1471) 0 times. After the change the 1.5 compile is
  the same: `script.py 1.5` equal, and the console of the port on the 1.5 and 1.4 installs
  prints the same `Code Size:` and `1795 labels` before and after. On the 1.3D install the port
  stops with `Found 0 warning(s), 7 error(s).` after (the first error is at line 108 of GAME.CON),
  where before it compiled (`Code Size:48528 bytes(1425 labels)`). The port does not play 1.3D
  yet (`script.py` exits 2 for it); M8-03 restores 1.3D from its EXE. `conVersion` has no reader
  left (`G/global.c:52`, `G/duke3d.h:78`); this issue leaves the two lines to M3-18.
- Row 18 (`FIX_00093`, `g_t[4] = ((*insptr)==2048)?0:(*insptr)` against `g_t[4] = *insptr`):
  `RECON: GAMEDEF.C:9546` stores the action word; the reads are at `11335-11344`. Run: 29747
  times, and no `action` of the 1.5 CON files takes a define of value 2048 (the drafting agent
  scanned the install's CON files in a temporary directory, kept nothing). The 1.4 GRP CON
  (line 476 of its GAME.CON) and the 1.3D CON (line 157) each hold one such `action`; the loose
  1.4 CON files do not. With the line gone, `script_read` stops the program on that word where
  a CON has such an action: the CON of the 1.4 GRP, which is read only where the loose CON
  files are absent, and the 1.3D CON, which no longer compiles after this change (rows 66 to
  70). The original reads the address 2048, below the first object of the EXE (0x10000),
  which is DOS low memory: no source decides it, and the emulator was not run for it. For 1.5
  and the corpus nothing changes. Owners: M4-01 for the CON of the 1.4 GRP, M8-03 for 1.3D.
- Row 22 (`FTA(*insptr,&ps[g_p],0)` against `FTA(*insptr,&ps[g_p])`, `RECON: GAMEDEF.C:11165`): the
  tree's `FTA` has a third argument (`docs/evidence/1a-departures.md:178`), 57 callers pass 1 and
  26 pass 0. No reason of the five fits it; it stays not allowed. Owner: M3-25.
- Row 19 (`tiles[].dim.height` for `tilesizy[]`, `RECON: GAMEDEF.C:9634`): the engine's name. It
  stays not allowed; M3-20 has the note.

**What stays** (6 hunks not allowed after this issue): rows 19 and 22 above, and the 4 hunks of
`loadefs` that are the console questions of the source (`loadefs` 1104baf068880f04,
fb43d8f5ea121180, 1fe8262c7bc8b4c7, 6645d9a45455b9bc). They belong to M3-24, which is held.

**The change**, in the order of the table. Where the spike needed an edit outside `gamedef.c`,
it is named.

1. `G/gamedef.c`: every row whose End is `goes`: the text of the row's `RECON:` lines, with
   the tree's names (`u8`, `i32`, `script_to_word`, `plat_fopen`, `plat_fclose`, `FixFilePath`).
   The locals `tempang`, `j` and `sect` and the braces of `if(i == labelcnt)` and `if(j == 0)` come
   back; they bring warnings (below). The casts `(const char *)tempbuf` go: the source passes
   `tempbuf` as it is, and the sign warnings that come are allowed by AGENTS.md section 6, the
   file and its count named here: `G/gamedef.c` 111 before, 123 after. The file includes
   `global.h`, which declares `FixFilePath`: row 2 takes the file's own prototype out, and
   `converge.py` compares no `#include` line.
2. `G/funct.h`: `parsecommand(void)`, `passone(void)`, `loadefs(char *, char *)`; the prototypes of
   `lotsofmail` and `lotsofpaper` (the source calls them undeclared; the tree needs them).
3. `G/global.c:128` and `G/duke3d.h:577`: `loadfromgrouponly` joins the two declarations the
   source has it in (`RECON: GLOBAL.C:79`, `DUKE3D.H:490`). The tree has no such variable
   today. M3-18 comes after this issue and finds it done.
4. `G/game.c`, `compilecons`: `loadefs` with two arguments, then the second call under
   `if( loadfromgrouponly )` with its `printf`, `RECON: GAME.C:7782-7786`, with the tree's
   `userconfilename`: one line changed, five added. It answers the `loadfromgrouponly = 1;
   return;` that step 1 restores in `loadefs`. No other line of `game.c`.
5. `G/script_word.c` line 13: the comment of `SCRIPT_INDEX` says `Canonical form of
   docs/trace-format.md: a script address is this or-ed with its word index.` It stays on one
   line: the tests of `CMakeLists.txt` hold the line numbers of the asserts of this file.
6. `tools/check/allowlist/gamedef.c.txt`: the 40 lines of the rows that stay, written last, from
   the hashes `converge.py` prints after steps 1 to 5: 35 `type` (the `%ld` printed as `%d` and
   `%hd`, the split declarations of `last_used_text` and `origtptr`, the cast of `pushmove`),
   3 `platform` (`plat_fopen`, `plat_fclose`, `FixFilePath`) and 2 `pointer` (`moveptr`, and
   one line for the two places of `*tempscrptr = script_to_word(...)`). The citation of each
   is the `RECON:` line. The file has 15 lines before and 55 after.
7. `tools/check/converge.json`: `python3 -B tools/check/converge.py --count`: `gamedef.c` 6,
   `global.c` 37.

Do not rename, do not reformat, do not split a function. Not here: the `RECON:` of 1.3D (M8).

**Measured by the drafting agent**, spike of 2 local commits on `fb54034`, never pushed,
GCC 16.2.1 and Clang 23.1.7:

- Units: 76 hunks = class 1: 47, 2: 1, 4: 28.
- Result before: `converge.py --check` exit 0 with 76; `script.py 1.5` `equal: 20 tables`;
  `ctest -L "retail|replay|own|unit" -j8` 163 of 163, exit 0, 169 s.
- Result after (commit 1, this issue): `converge.py` prints `gamedef.c: 6 not allowed, 62 allowed`;
  `--check` exit 0 with the new `converge.json`; `script.py 1.5` and `script.py 1.5 --tail`
  `equal: 20 tables`; ctest 163 of 163, exit 0, 382 s (GCC).
  Clang 23.1.7: ctest 163 of 163, exit 0, 107 s.
- No trace moves. Frames: `ctest -L selfframes` (the 3 demos of 1.5) 3 of 3 on GCC, exit 0. On
  Clang `frames_1.5/demo1` fails (`first difference at frame 163, tic 492: indexes`) and `demo2`,
  `demo3` pass; the same failure is on `fb54034` built with Clang (the drafting agent ran
  `selfframes.py 1.5/demo1` on it), so it is not from this change; M5-02 owns it.
- Warnings by `baseline.py --print`: `gamedef.c` 111 before, 122 after. Added 14: 3 braces round a
  scalar initialiser, 2 pointer against integer comparisons (`fpo == -1`), 1 case label out of
  range, 1 sign of `kopen4load`, 3 sign of `strcmp`, 3 unused variables (`j`, `sect`, `tempang`),
  1 `int32_t` to `uint8_t`. Removed 3. Long functions: 124 before and after (the total).
  `style.py`, `licences.py`, `layers.py`: exit 0.
- Fails at `fb54034`: with the new `converge.json` and this allowlist and no change of
  `gamedef.c`, `converge.py --check` exits 1 (`Game/src/gamedef.c: 41 not allowed, committed 6`; the
  `global.c` line of it is the next point).
- `global.c` count: 38 before, 37 after (the declaration `loadfromgrouponly` is the one hunk that
  goes). `converge.json` therefore holds 37 for `global.c`; M3-18 comes after and counts from 37.

**By the coordinator**, 2026-12-20, GCC 16.2.1, load 20 to 30, on `master` `6271143` with pull
request 213 merged (a local merge, never pushed) and the first commit of the spike applied:

- Before the change the command stops at its `grep`, exit 1 in 41 seconds: `converge.py
  Game/src/gamedef.c` ends with `Game/src/gamedef.c: 76 not allowed, 17 allowed`. That is the
  failing state the pull request shows.
- `converge.py --count` writes `gamedef.c` 76 to 6 and `global.c` 38 to 37.
- With it: exit 0 in 229 seconds; `Game/src/gamedef.c: 6 not allowed, 62 allowed`,
  `converge.py: the counts of tools/check/converge.json hold`, `equal: 20 tables` and
  `100% tests passed out of 169` (pull request 213 adds six tests to the 163).
- `baseline.py --check` against that merge exits 1 with the one line `Game/src/gamedef.c:
  warnings 111 -> 122`; `style.py --check` exits 0.
- The 76 hashes of the table are those `converge.py Game/src/gamedef.c` prints on `adef182`,
  in its order. The first `RECON:` line of each row was read against the first line of its
  hunk: twelve rows cited a line or two beside it and are corrected here (7, 8, 9, 12, 13,
  40, 52, 54, 67 to 70). The 6 hunks left are the four of `loadefs` and `parse`
  9a24f4140af107d7 (row 19) and 80522778489f1631 (row 22).
- On `adef182`, `FTA` has 83 calls: 57 give 1 and 26 give 0.
- Not run by the coordinator: the breaks, Clang, the cross build, the port on the 1.4 and
  1.3D installs, the reach counts, the scan of the CON files.

**The warnings.** `python3 tools/check/baseline.py --check <base>` exits 1 on the head with the
one line `Game/src/gamedef.c: warnings 111 -> 123`: the lines made equal to the source bring
them, and AGENTS.md section 6 allows that where the issue names the file and the count. The
pull request shows that run and lists the warnings that came and went, as the drafting
agent's list above. No other count of the baseline rises, and no function becomes longer
than 70 lines.

**Breaks**, each alone on the spike, which part of the command sees it:

- the last line of the allowlist removed: `converge.py --check` exit 1
  (`7 not allowed, committed 6`); the `grep` of the command, added since, stops such a break
  first, and `converge.py --check` is then run alone;
- the `FIX_00093` line put back: `converge.py --check` exit 1, same line; the traces do not move;
- two keywords of the table swapped (`fall`, `state`): `script.py 1.5` prints `differ: no dump`
  (the CON does not compile) and `--check` exit 1;
- the word a keyword stores changed (`*scriptptr = i+1`): `script.py 1.5` prints `differ: script`;
- a condition of `parse` changed (`j == 0` to `j != 0` in `furthestcanseepoint`'s caller):
  `converge.py --check` exit 1; `script.py` stays `equal`. The traces were not run for this break.

**Tested by the acceptance command**: the allowlist is complete and exact (`--check` compares the
count with the committed one: a hunk that appears raises it); the compiler's tables for 1.5; the
corpus traces. **Not tested by it**: the lines the corpus does not run (the `Error` paths, the 1.3
branch, `FIX_00093`'s 2048 case); the compiler on 1.4 and 1.3D CON files (the console of the port
on the 1.4 install is the same before and after; on 1.3D it fails after, see above); `--zero`.

**Not here**: the questions of `loadefs` (M3-24), `FTA`'s third argument (M3-25), the engine
names `tiles[]` (M3-20), M3-18's premap.c and global.c, `conVersion`'s declaration (M3-18),
`fopen` failing in `copydefaultcons`: with the source's `fpo == -1` the port would call
`plat_fwrite` on a NULL stream, and what the Watcom library does has no source. After this
issue nothing calls `copydefaultcons` (`G/gamedef.c:1444` of the trial): the question waits
with M3-24.

**Decided by the coordinator.**

- The second issue of the draft is M3-24 and is held: AGENTS.md section 9 has no exception
  for a function that the source's text makes longer than 70 lines.
- The second `loadefs` of `compilecons` is here and not there: it belongs to the flow of
  `loadfromgrouponly` that step 1 restores, and the spike has it in its first commit.
- The `grep` of the command is what fails before the change; `converge.py --check` alone
  passes on a tree where nothing was done.
- After this change the port stops on the 1.3D CON with 7 errors. The constants that let it
  compile were another port's guess (AGENTS.md section 2, rule 4); M8-03 reads them in the
  1.3D EXE.
- The value 2048 as an action: this change makes no line for it. M4-01 and M8-03 have the
  note.

**Settled after the author's report, before its review**, 2026-12-20. Measured by the
coordinator on the author's head `4b8db97`, GCC 16.2.1.

- Row 25. `RECON: GAMEDEF.C:5268` passes `label+(labelcnt<<6)` after `j`, and no conversion of
  the format prints it; the tree left it out, and the spike's allowlist line covered that
  under `type`. Leaving an argument out is none of the five reasons: the argument comes
  back. The hunk is then the `%d` alone, its hash 6b56a82275d5b89d, and the allowlist line
  of e5d038dec48000f1 becomes that hash with the citation of the `%ld`. `converge.py
  Game/src/gamedef.c` then prints `6 not allowed, 62 allowed` again (7 and 61 before the
  line is replaced), and `baseline.py --print` gives `gamedef.c` 123 where the head had 122.
  The counts 122 and "Added 14" of the two measured parts above are the spike's, without
  the argument. The line is in the error path of a comment that does not end: no corpus
  play runs it, and its proof is the source line.
- Row 76. The six `printf` of the source are lines 5168, 5170, 5172, 5174, 5176 and 5177;
  5178 is blank. The range said 5178.
- `global.h`. The spike had the include and the text did not name it: step 1 does now.
- `FixFilePath` is counted `platform`. It is the port's own (`RECON: GLOBAL.C` has none), and
  since M2-18 its one statement is `plat_path_fix(filename)`: the call of `gamedef.c` goes
  into the platform layer through it.
- The author's citation of f0939870 names what the two stores are, "the fail location of
  an if and of else" (`RECON: GAMEDEF.C:5963`, the comment of the first). Its wording is the
  author's, read by the review against lines 5965 and 7321.
- Bases. `master` moved under the author twice. The failing run of the unchanged tree
  stays on the commit the branch was made from; `baseline.py --check`, `style.py --check`
  and `covered.py` take the merge base of the head.

**Settled after the merge of pull request 227**, 2026-12-20, on the author's head `def48ab`.

- The head is `4bddfd4` merged with `origin/master` at `cc86199`. git could not merge one
  file by itself, `tools/check/converge.json`; the head has what `--count` writes there:
  `actors.c` 18, `gamedef.c` 6, `global.c` 37, `player.c` 65, `premap.c` 61, `sector.c` 40. No
  other file of the head differs from the tree `git merge-tree --write-tree` writes of the
  two (the coordinator's check). The merge changed none of `gamedef.c`, `global.c`, `game.c`,
  `script_word.c` and the allowlist.
- Item 3 of "The change": the declaration with `loadfromgrouponly` is line 572 of
  `Game/src/duke3d.h` on that head (577 before: five lines fewer stand above it since pull
  request 227); `Game/src/global.c:128` is as said.
- The command ends with `100% tests passed out of 170`: pull request 222 added one test. By
  the author twice on `def48ab`: exit 0 in 252 and 191 seconds, each with `converge.py: the
  counts of tools/check/converge.json hold` and `equal: 20 tables` (read by the coordinator
  in the author's two logs). `licences.py` counts 365 files there.
- `baseline.py --check`, `style.py --check` and `covered.py` take `cc86199`, the merge base
  of that head.

**Seen by its review** (pull request 225, accepted and merged as `8cd199a`), 2026-12-20:
nothing against the change. The command by the coordinator on `master` at `8cd199a`: exit
0 in 202 seconds, `converge.py: the counts of tools/check/converge.json hold`, `equal: 20
tables`, `100% tests passed out of 171` (pull request 223 added one test).

- Read by the review and not run: `kopen4load` gives -1 for a file it does not find, which
  the source's `fp == 0` (`Game/src/gamedef.c` 718 and 1480 on `8cd199a`) does not catch. For
  an `include` that is missing, and for a CON in neither the directory nor the GRP, the
  port goes on to `kfilelength(-1)`, which reads `openFiles[-1]` (`Engine/src/filesystem.c`);
  before this change the tree stopped there with `gameexit` or `Error`. The coordinator read
  the three places. "Not tested by it" lists the `Error` paths; M3-26 owns what the EXE does.
- The sentence "Tested by the acceptance command: the corpus traces" names a part that no
  change of `gamedef.c` reaches: the `grep` on the count stops the command first. The
  review ran the trace tests by hand for that break: 3 of 6 of `retail` fail.
- 31 of the 40 new allowlist lines share one sentence, `%ld of a 32-bit value printed %d
  (%hd of a short)`. It holds on each line read as two cases; on 29 lines one of the two
  does not occur. The issue gave no words for the citations. M3-14 to M3-16 and M3-18 give
  them.
- `baseline.py --check` prints a second line beside the one the issue names, `baseline:
  worse than` with the base.

## M3-18 Converge the rest of premap.c as far as the rules go

- Kind: fix
- Depends: M1-16, M3-12, M3-32
- Traces: unchanged: every hunk that goes is dead in a corpus play (a second player, a user map, the shareware branch, packet 132, a draw of the fragbars) or a declaration, or it runs with the result the source's line has there (the look-up of a map and of `LOOKUP.DAT` with no game directory, `ud.showcinematics` 1, `fakeplayer` 0 over 0), or it is an effect no trace holds (`Sound[].lock`, `displayrooms`, `ud.mapCRC`, a key state), and every line of `tests/corpus-status.txt` stays as it is
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py Game/src/premap.c | grep -x "Game/src/premap.c: 24 not allowed, 3 allowed" && ! grep -n CHECK_XDUKE_REV Game/src/premap.c && python3 -B tools/check/converge.py --check && python3 -B tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `Game/src/premap.c` equals `RECON: PREMAP.C` built as 1.5, apart from three hunks on
`tools/check/allowlist/premap.c.txt`, each with one of the five reasons of AGENTS.md section 5 and a
citation, and apart from 24 hunks that no reason of the five fits: each holds the engine's `tiles[]`
form for `waloff[]` or `tilesizy[]` and nothing else that this issue can change (listed under "What
stays", M3-20's). The count of `premap.c` in `tools/check/converge.json` falls from 55 to 24. This
issue does not reach `--zero`. M3-31 and M3-32, merged before it, took the count from 61 to 55. The
two blocks of the file under `#ifdef CHECK_XDUKE_REV`, which neither the compiler nor `converge.py`
sees, go too.

This issue is for the author who has read AGENTS.md and this text and nothing else.

**What the tree has**, at `c05ebc6`, the commit that merged M3-32 (pull request 257). The drafting
agent measured on 2026-12-20 on `06b1b36` (GCC 16.2.1); the coordinator carried its change onto
`c05ebc6`, changed it in four places ("Decided by the coordinator") and measured again ("Measured"),
and the line numbers of `G/` and `E/` here are those of `c05ebc6`. `G/` is `Game/src/`, `E/` is
`Engine/src/`; `RECON:` is `build/refs/recon` after `sh tools/check/fetch_refs.sh`. Each `RECON:`
line cited was read with the preprocessor lines above it. The cited lines lie in the text
`converge.py` compares, which is the 1.5 build: `RECON: PREMAP.C:257-261` is read at its `#else`
(1.5), `1463-1478` at `#ifndef VOLUMEONE` (`RECON: DUKE3D.H:45` has `VOLUMEONE` commented out),
`1582-1584` at `#if (APPVER_DN3DREV >= AV_DR_DN3D15)`; the lines under `#ifdef WW2` (559-561,
582-584, 1061-1094, 1349-1353, 1442-1447), the `#else` of `VOLUMEONE` (1479-1490) and
`#ifdef VOLUMEONE` (1532-1534) are not compiled, and none of them is cited as text of 1.5.

- `python3 -B tools/check/converge.py Game/src/premap.c` ends with
  `Game/src/premap.c: 55 not allowed, 0 allowed`; `tools/check/converge.json` holds 55;
  `tools/check/allowlist/premap.c.txt` does not exist.
- `python3 -B tools/check/baseline.py --print` gives `Game/src/premap.c warnings 21`,
  `Game/src/game.c warnings 337` and `total long functions 123`.
- Of the 55 hunks, 23 differ from the source in nothing but the engine's `tiles[]` form
  (`tiles[x].data == NULL` for `waloff[x] == 0`, and once `tiles[x].data == (u8 *)LA` for
  `waloff[x] == LA`), one holds that form together with a line this issue changes (`xyzmirror`), and
  31 hold the lines of the table below.
- The one pointer the EXE keeps in 32 bits here is `Sound[num].ptr` (`RECON: PREMAP.C:262`,
  `allocache((long *)&Sound[num].ptr,l,&Sound[num].lock);`): the tree's `allocache` takes the
  address of a 64-bit pointer (`G/premap.c:253`), so the cast is not there.
- Two blocks of `enterlevel` stand under `#ifdef CHECK_XDUKE_REV`, `G/premap.c:1471-1481` and
  `1512-1515`. Nothing defines the name:
  `grep -rn CHECK_XDUKE_REV Game Engine Platform CMakeLists.txt` finds seven lines, each an `#ifdef`
  (`G/premap.c` two, `G/game.c` four, `G/duke3d.h` one). The compiler does not see the blocks, and
  `converge.py`, which compares the text after the preprocessor, counts no hunk for them. A block of
  the same kind, `#ifdef _DEBUG_NETWORKING_` in `waitforeverybody` (`G/premap.c:1265-1270`; the name
  is in two `#ifdef` lines of the tree, here and `G/game.c:457`, and in no definition), lies among
  the lines of row 18.

**What the original does**, hunk by hunk. The table has one row per hunk that this issue changes or
allows: 32 rows. Class: 1 a spelling or a local that compiles on 64 bits to what the source's text
does; 2 a pointer the EXE keeps in 32 bits; 3 a call into the platform layer; 4 a change of
behaviour the tree made; 5 code the source has and the tree lacks; 6 an original bug that needs
explicit code on 64 bits. A hunk with one line of class 4 is class 4. "Ran" is gcov's count over the
127 plays of the corpus (three shipped demos, 120 replays, own demos) on the line of the text that
goes, measured by the drafting agent with a coverage build at `06b1b36`; the coordinator did not
count again.

| # | Unit | Hash | G/ | What differs | Class | End | RECON: | Ran (127 plays) |
|---|---|---|---|---|---|---|---|---|
| 1 | getsound | 11fee088979361bc | 243 | `TCkopen4load(sounds[num],0)` for `kopen4load(sounds[num],loadfromgrouponly)` | 4 | goes | 244 | 0 |
| 2 | getsound | 11e7a218de2e2c8c | 252-253 | `Sound[num].lock = 2;` for `199`; `allocache(&Sound[num].ptr,...)` for `(long *)&...` | 4 | the lock goes; the line of `allocache` stays, `pointer` (48d3f4e12bb01222) | 257-262 (the `#else` of 257-261) | 0 |
| 3 | xyzmirror | 2546253cd9fb3734 | 334-339 | parameter named `tileId`; `tiles[].data`, `tiles[].dim` for `waloff[]`, `tilesizy[]`, `tilesizx[]` | 1 | the name goes; `tiles[]` stays not allowed (M3-20), hash 4c90200626e0c8f2 | 361-364 | 0 |
| 4 | xyzmirror | 038267ccbc1b250c | 346 | `squarerotatetile(tileId)` | 1 | goes | 371 | 0 |
| 5 | vscrn | a4a446cd35367552 | 351 | locals `i`, `j` missing | 1 | goes | 376 | 526 |
| 6 | vscrn | bd58f845aeda84e0 | 365 | `y1 += countfragbars();` for the loop inline | 4 | goes | 389-399 | 526 |
| 7 | countfragbars | 2288de607e4d2e54 | 379-396 | a function the source does not have | 4 | goes (moves to `G/game.c`) | none | 136074 |
| 8 | resetinventory | 1be48658b44a6e92 | 550 | local `i` missing | 1 | goes | 567 | 130 |
| 9 | resetplayerstats | 57f861759e610c4c | 419 | local `i` missing | 1 | goes | 433 | 127 |
| 10 | resetplayerstats | b2cccb6e6cf40b6f | 517 | `p->fakeplayer = 0;` | 4 | goes | 430-531 (none) | 127 |
| 11 | newgame | 419882ac1e916a1f | 995 | `if (ud.showcinematics)` before the test of the cinematic | 4 | goes | 1019 | 127 |
| 12 | resetpspritevars | da82938696170075 | 1063-1064 | `circ`, `firstx`, `firsty` commented out | 1 | goes | 1127-1128 | 127 |
| 13 | resetpspritevars | cdc2d5dd633b8db1 | 1127 | `circ = 2048/ud.multimode;` commented out | 5 | comes back | 1191 | 127 |
| 14 | resetpspritevars | ff148baaddc4aa91 | 1140-1144 | the stores of `firstx`, `firsty` commented out | 5 | come back | 1204-1208 | 127 |
| 15 | genspriteremaps | d3afea7f4ba0ecb2 | 1227 | `TCkopen4load(lookfn,0)` | 4 | goes | 1291 | 127 |
| 16 | genspriteremaps | 211270180ff35d21 | 1230-1234 | `else { gameexit(...); return; }` | 4 | goes | 1294-1295 | 0 |
| 17 | genspriteremaps | 38dea0a2c7e139c9 | 1240 | cast `(uint8_t*)tempbuf` | 1 | goes | 1301 | 3175 |
| 18 | waitforeverybody | 9d58e0ac7ed4e416 | 1260-1272 | braces round the `return`; `printf("waitforeverybody()\n");` | 4 | goes | 1321 | 381 (test) and 0 (the printf) |
| 19 | waitforeverybody | e84031b0f68eb61a | 1275-1282 | braces round the `for` and its `if` | 1 | goes | 1323-1325 | 0 |
| 20 | waitforeverybody | 36f2aef82e79aa76 | 1287 | `_idle();` in the loop | 3 | stays, `platform` (36f2aef82e79aa76) | 1328-1333 | 0 |
| 21 | waitforeverybody | 3761d6e841d9de13 | 1289-1295 | braces round the `for` and its `if` | 1 | goes | 1331-1332 | 0 |
| 22 | dofrontscreens | 03e727920dc45ec4 | 1302 | local `tincs` missing | 1 | goes | 1338 | 127 |
| 23 | enterlevel | bace989fdfd55e41 | 1387 | local `j` missing | 1 | goes | 1429 | 127 |
| 24 | enterlevel | 03786b19298bcb9e | 1390-1393 | locals `fulllevelfilename`, `text`; `KB_ClearKeyDown(sc_Pause);` | 4 | goes | 1429-1433 (none) | 127 |
| 25 | enterlevel | 57998b40e5fc0797 | 1417-1418 | `if (!VOLUMEONE) {` for `#ifndef VOLUMEONE` | 4 | goes | 1463 | 127 |
| 26 | enterlevel | 66c703f0a71b4289 | 1422-1431 | user map looked up in the game directory, other message | 4 | goes | 1467-1471 | 0 |
| 27 | enterlevel | 5bf1492e89603985 | 1434-1462 | internal map looked up in the game directory, `printf`; the shareware branch `} else {` | 4 | goes | 1473-1477 (1479-1490 is the `#else`) | 127 (internal map), 0 (the rest) |
| 28 | enterlevel | 81c7a181376d9647 | 1517-1527 | two `FTA(103,...)` of autoaim | 4 | goes | 1530-1536 (none) | 0 |
| 29 | enterlevel | 38f85698c472b913 | 1572 | `displayrooms(myconnectindex,65536);` missing after this line | 5 | comes back | 1582-1584 (`#if (APPVER_DN3DREV >= AV_DR_DN3D15)`) | 127 (the line before) |
| 30 | enterlevel | c0b3ebba15d28620 | 1581-1589 | packet 132 with the map CRC | 4 | goes | 1591-1592 (none) | 0 |
| 31 | enterlevel | 43cad2565d482ddc | 1590-1592 | the closing brace of the above and `ud.mapCRC[myconnectindex] = mapCRC;` | 4 | goes | 1591-1592 (none) | 127 |
| 32 | tloadtile | bd0043857abad65d | 36 | `static void tloadtile` for a function without a return type | 1 | becomes `int32_t tloadtile`; stays, `type` (4a8b530dbd1a92d9) | 33 | 127 |

Counts: class 1: 12 hunks; class 3: 1; class 4: 16; class 5: 3; class 2 and 6: 0 (the cast of
`allocache`, in row 2, is `pointer`, listed under class 4 by its lock). After this issue 28 hunks
are gone, 3 have an allowlist line (rows 2, 20 and 32) and 24 stay not allowed: the 23 and what is
left of row 3.

**The class 4 hunks and what the source says**, with the corpus's word on each.

- Rows 1 and 2, `getsound`: `RECON: PREMAP.C:244` opens the file with
  `kopen4load(sounds[num],loadfromgrouponly)`; `RECON: PREMAP.C:257-261` sets the lock to 2 before
  1.5 and to 199 in 1.5. The tree calls `TCkopen4load(sounds[num],0)` and sets 2. The lock is the
  cache's priority: the readers of `Sound[].lock` in `Game/src` test it against 200
  (`G/premap.c:986`, `G/game.c:9826-9838`, `G/sounds.c:394`, `463`), and 2 and 199 are both below
  200. `loadfromgrouponly` is defined in `G/global.c:119`, declared in `G/duke3d.h:572` and set by
  `G/gamedef.c:1487`; `TCkopen4load` (`E/filesystem.c:706`) differs from `kopen4load` in looking in
  the game directory first. Ran: 0: with sound off no corpus play loads a sound (lines 243 and 252).
- Rows 3 and 4: the parameter is `wn` in the source and `tileId` in the tree: name only. The source
  writes the test and the call on one line (`RECON: PREMAP.C:363`) and the tree's lines take that
  form; what then differs is `tiles[wn].data == NULL` and `tiles[wn].dim` (M3-20). The mirror is not
  drawn in a corpus play (0).
- Rows 6 and 7: the tree's `vscrn` adds `countfragbars()` to `y1`; the source's `vscrn` has the loop
  inline (`RECON: PREMAP.C:389-399`), which `countfragbars` repeats. `G/game.c:1909` also calls
  `countfragbars` (`coolgaugetext`, the other port's frag bar, M5-11's), and nothing else does:
  `grep -rn countfragbars Game/src` finds the definition, the declaration `G/funct.h:144` and the
  two calls. So the function moves to `G/game.c`, before `coolgaugetext`, as `static` (AGENTS.md
  section 8: no other file needs it), with braces and `i32` (the style gate counts both), and its
  declaration goes: the text is the tree's, in a file that has not converged. In a corpus play `j`
  is never 1 or more (the lines of the four increments ran 0 times): both forms add 0.
- Row 10, `fakeplayer`: `RECON: PREMAP.C:430-531`, the source's `resetplayerstats`, stores no
  `fakeplayer`. After M3-31 nothing else writes the field: `grep -rn fakeplayer Game/src` finds this
  store, a read of `G/premap.c:1476` under `#ifdef CHECK_XDUKE_REV` (not compiled; it goes with its
  block), the read of `G/game.c:1152` and the declaration `G/duke3d.h:487`, which M3-19 owns. The
  store ran 127 times and wrote 0 over 0.
- Row 11: `RECON: PREMAP.C:1019` tests the cinematic without `ud.showcinematics`. The key
  `ShowCinematics` of the config (`G/config.c:251`, `669`, `833`; default 1), the menu item
  (`G/menues.c:2760`, `2799`) and the two tests of `G/game.c` (`2440`, `7519`) stay: M6-05 and M5-11
  own them. Ran 127 times, default 1: no play skips the cinematic.
- Rows 15 to 17: `RECON: PREMAP.C:1291` calls `kopen4load(lookfn,0)`, `1294-1295` has no `return`
  after `gameexit`, `1301` passes `tempbuf` without a cast. Since M3-30 `tempbuf` is `uint8_t`
  (`G/global.c:89`), the type `makepalookup` takes (`E/engine.h:121`): the line without the cast
  brings no warning.
- Rows 18 to 21, `waitforeverybody`: the source's function is one test, one send loop and one wait
  loop (`RECON: PREMAP.C:1321-1333`); the tree adds braces, prints the text `waitforeverybody()` and
  holds the block under `#ifdef _DEBUG_NETWORKING_`, which goes with the lines round it. Ran 381
  times to its first test and never beyond it (one player). The `_idle();` of row 20 stays:
  `E/display.c:924`, which handles the events of the host when a window is open and waits 1 ms
  through `plat_clock_wait_ms`. Reason `platform`: a call the game makes for the host, which reaches
  the platform layer through one function of the tree, as `FixFilePath` in
  `tools/check/allowlist/gamedef.c.txt` and `ACTION` in `player.c.txt` do.
- Rows 23 to 31, `enterlevel`: `KB_ClearKeyDown(sc_Pause)` (127 runs; the source's function has no
  such call), the look-up of the map in the game directory (127 runs for the internal map: with
  `SafeFileExists` false the tree falls back to the name the source passes, which the tests show)
  and of a user map (0), the shareware branch (`VOLUMEONE` is `(0)`, `G/duke3d.h:97`: dead; M9-03
  brings the shareware branch with its EXE address), the two `FTA` of autoaim (0 runs: a playback
  has `ud.recstat` 2), packet 132 and `ud.mapCRC` (netplay; the store ran 127 times; the field is
  read by `G/game.c:1155` and `1202` and written for the other players by `G/game.c:729`, the
  netplay lines M10 owns). Row 29 puts back the line that draws the rooms before the first frame of
  a level, `displayrooms(myconnectindex,65536);` (`RECON: PREMAP.C:1582-1584`, 1.5 only: the line
  before it ran 127 times).

**The class 1 and class 5 hunks.**

- The locals come back as the source declares them: `i, j` of `vscrn` (row 5), which the loop of row
  6 uses; `short i;` of `resetplayerstats` and `resetinventory` (rows 9, 8), `tincs` (22) and `j` of
  `enterlevel` (23), which nothing uses; `circ`, `firstx`, `firsty` (12), which the stores of rows
  13 and 14 set and nothing reads. Each unused one brings a warning, listed under "The warnings"; so
  do `l` and `levname` of `enterlevel`, which the source declares (`RECON: PREMAP.C:1430-1431`) and
  uses in the `#else` of `VOLUMEONE` alone.
- Rows 13 and 14: the tree commented out `circ = 2048/ud.multimode;` and the stores of `firstx`,
  `firsty`. The source's lines come back; the corpus plays run the first with `ud.multimode` 1
  (`G/game.c:8156` sets it before the command line is read; `7382` and `8234` give it other values,
  from a switch of the other port and from the number of players, and were not followed), so the
  division is of a non-zero number.
- Row 3 keeps `tiles[]`: the engine's name (M3-20).
- Row 32, `tloadtile`: the source writes `tloadtile(short tilenume)` with no return type, which is
  `int` in the C of the EXE's compiler, and no `return` (`RECON: PREMAP.C:33-36`); the tree has
  `static void`. No reason of the five allows `static` or `void`. The merged precedent is
  `getspritescore` of `player.c` (M3-15: `tools/check/allowlist/player.c.txt`, "the return type the
  source leaves to implicit int"), which the tree writes `int32_t`. So the line becomes
  `int32_t tloadtile(short tilenume)` and its hunk is allowed with the same words.
  `grep -rn tloadtile` finds 42 lines in `G/premap.c` and 42 in `RECON: PREMAP.C` and none in
  another file of either; all but the definition are calls that are statements, `tloadtile(x);`: no
  value is read, so a function that ends without `return` is defined on the host (C17 6.9.1,
  paragraph 12). It loses `static` because the source's line has none (section 5 goes before section
  8, AGENTS.md section 4). Neither the build nor the flags of `baseline.py` warn of it.

**The two blocks the tool does not see.** `G/premap.c:1471-1481` and `1512-1515`, under
`#ifdef CHECK_XDUKE_REV`, go, the first with the two blank lines after it and the second with the
one after it, so that one blank line stands between `resetpspritevars(g);` and `cachedebug = 0;` and
one between the comment of `FTA(40,...)` and the loop over the players, as
`RECON: PREMAP.C:1498-1500` and `1534-1536`. Why here: the goal is the source's text, and a block no
compiler sees is text the source has not. That it changes nothing the program does is the `grep` of
"What the tree has": no definition of the name. The two comment lines `G/premap.c:1509-1510`
(`//if (VOLUMEONE)` and the `FTA(40,...)` under it) stay: the source has the call under
`#ifdef VOLUMEONE` (`RECON: PREMAP.C:1532-1534`), the shareware build's, M9-03's.

**What stays** (24 hunks not allowed after this issue). Each is `waloff[x] == 0` written
`tiles[x].data == NULL` or the `tilesizy[]` form, with nothing else that differs; the owner is
M3-20, which settles the engine's names (its text says so). The hash is the tool's, after this
issue:

| Unit | Hunks | Hashes |
|---|---|---|
| cachegoodsprites | 5 | c42fbf9f7a885ab8, 08e37319236ae7d1, 7f0b436373123c31, 7bcd69610acfad04, 9a81daae4ce8fa3b |
| cacheit | 5 | 8af2786a75a33c1d, ccea00f54d545e9e, c725b9d3a2793f22, a84ac1ef6ffae102, 042a9121ff671b13 |
| cachespritenum | 8 | d3c82b996acfa6c4 (three hunks of one text), d41cf22e7a1847c7, a299402c8ff6370c, ebeb20a9761a681d, 9fa1083077b7d906, 741020231f6e6616 |
| prelevel | 5 | aef9d4996163dc4f, 20918e765d69fd12, 364602002d10ecbf, dd0eef32aa61a4bc, 44fd10da54c76702 |
| xyzmirror | 1 | 4c90200626e0c8f2 |

**The allowlist**, three lines of `tools/check/allowlist/premap.c.txt` (new; a data file, no SPDX
line), each the hash `converge.py` prints after the change, then the reason, one space, the words:

| Line, word for word |
|---|
| `48d3f4e12bb01222 pointer RECON: PREMAP.C:262: the source passes (long *)&Sound[num].ptr, a 32-bit pointer of the EXE; the tree keeps a 64-bit pointer in Sound[].ptr and allocache takes its address` |
| `4a8b530dbd1a92d9 type RECON: PREMAP.C:33: the return type the source leaves to implicit int` |
| `36f2aef82e79aa76 platform RECON: PREMAP.C:1328-1333: _idle() of Engine/src/display.c in the wait loop, which handles the events of the host and waits 1 ms through plat_clock_wait_ms; the source's loop calls getpackets alone` |

**The change**, in the order of the table. Files: `G/premap.c`, `G/game.c`, `G/funct.h`,
`tools/check/allowlist/premap.c.txt` (new), `tools/check/style-allow.txt`,
`tools/check/converge.json`. The coordinator's commit of it has 44 lines added and 165 removed in
`premap.c`, 29 added in `game.c`, one removed in `funct.h` (`git diff --numstat`).

1. `G/premap.c`, class 4. `getsound`: `fp = kopen4load(sounds[num],loadfromgrouponly);` and
   `Sound[num].lock = 199;`. `vscrn`: the loop of `RECON: PREMAP.C:389-399` in place of
   `y1 += countfragbars();`, and its locals `int32_t i, j, ss, x1, x2, y1, y2;`; `countfragbars`
   (379-396) and the two blank lines after it out. `resetplayerstats`: the store of `fakeplayer`
   out. `newgame`: the line `if (ud.showcinematics)` out (the `if` it guarded keeps its indentation;
   `converge.py` compares no white space). `genspriteremaps`: `fp = kopen4load(lookfn,0);`,
   `else gameexit(...)` without braces and without `return;`, `tempbuf` without its cast.
   `waitforeverybody` as `RECON: PREMAP.C:1317-1334`, with `int32_t i;` and with the line
   `        _idle();  /* let input queue run... */` kept as the first line of the `do` body.
   `enterlevel`: the locals `fulllevelfilename` and `text` and the line of `KB_ClearKeyDown` out;
   lines 1417-1462 become the text of `RECON: PREMAP.C:1465-1477`, the two branches of `loadboard`
   with `boardfilename` and `level_file_names[...]`, `sprintf(tempbuf,"Map %s not found!",...)` and
   `gameexit(tempbuf);`, with no `if (!VOLUMEONE)` round them and no `else` of it; the two blocks of
   `FTA(103,...)` out with the line between them and the two after them (1517-1529);
   `displayrooms(myconnectindex,65536);` on the line after `drawbackground();`; lines 1580-1593 out,
   so that `resettimevars();  // Here we go` is the last statement.
2. `G/premap.c`, class 1 and 5: the locals as the source declares them (`short i,j;` in
   `enterlevel`, `int32_t tincs,i,j;` in `dofrontscreens`, `short i;` in `resetplayerstats` and
   `resetinventory`, `short i, j, nexti,circ;` and `int32_t firstx,firsty;` in `resetpspritevars`),
   `circ = 2048/ud.multimode;` and the stores of `firstx` and `firsty` with the source's braces;
   `xyzmirror` with the parameter `wn` and the test and `loadtile(wn);` on one line;
   `int32_t tloadtile(short tilenume)`.
3. `G/premap.c`: the two blocks under `#ifdef CHECK_XDUKE_REV` out, as "The two blocks the tool does
   not see" says.
4. `G/game.c`: the function `static i32 countfragbars(void)` before `coolgaugetext`, the tree's own
   text of `G/premap.c:379-396` with `i32 i, j, y = 0;`, braces on every `if` and `for`, and
   `return y;`. `G/funct.h`: line 144, `int countfragbars(void);`, out.
5. `tools/check/allowlist/premap.c.txt`: the three lines above.
6. `tools/check/style-allow.txt`: one row after the last, word for word in "The braces".
7. `tools/check/converge.json`: `python3 -B tools/check/converge.py --count`, run once: `premap.c`
   55 to 24.

Not here: the 24 hunks (M3-20); `ud.showcinematics` outside this file (M5-11, M6-05); the other
users of `TCkopen4load` (`G/game.c:8535`, `8542`, `G/menues.c:191`, `255`, `4608`, `G/sounds.c:275`,
and the engine); the shareware branch and the two comment lines of `FTA(40,...)` (M9-03);
`fakeplayer` in `G/game.c` and `G/duke3d.h`, and the blocks under `#ifdef CHECK_XDUKE_REV` and
`#ifdef _DEBUG_NETWORKING_` of `G/game.c` and `G/duke3d.h` (M3-19, which has a note of this day);
`coolgaugetext` and the text of `countfragbars` (M5-11); the 1.3D branches (M8); the readers of
`ud.mapCRC` and the receiving side of packet 132 (M10): after this issue nothing stores
`ud.mapCRC[myconnectindex]`, and the two reads of `G/game.c` hold what another player's packet
brought against 0, in a netplay no test plays. The lines `#include "filesystem.h"` and
`#include "game.h"` of `G/premap.c`, which the source has not, stay: the tool compares no
`#include`, and the file needs their declarations.

**The proof** (AGENTS.md section 5, a fix toward vanilla). No corpus line diverges before this
change, so none can match after it: the proof is the `RECON:` line of each row of the table, which
the pull request gives row by row beside the tree's line after the change, and `converge.py`, which
compares the two texts. For the two blocks of step 3 it is the `grep` that finds no definition of
the name. No trace the port writes changes (row 3 of the table of `docs/backlog/SKEPTIC.md`), and
`python3 -B tools/trace/status.py --improved BASE`, for BASE the commit the branch starts from,
exits 1 with `status.py: no line better than in BASE`, as that file says of a status file that is
the base's.

**Measured** by the coordinator on 2026-12-27, GCC 16.2.1, `LC_ALL=C`, `nice -n 19`, an empty
`TMPDIR` for each run, on the change carried onto `c05ebc6` (a commit of the coordinator's, not
pushed), with other agents building and playing on the machine. The runs were made before M3-32 was
merged, on the coordinator's own commit of its change: outside `docs/` that commit holds the files
of `c05ebc6`, byte for byte (`git diff --stat`).

- The acceptance command on `c05ebc6`, in a tree already built: exit 1 in 1 s, at its first
  `grep -x` (`converge.py` ends with `Game/src/premap.c: 55 not allowed, 0 allowed` on that commit).
- On the change, run twice, the second time on what the first left: exit 0 in 194 s and 186 s; both
  print `Game/src/premap.c: 24 not allowed, 3 allowed`,
  `converge.py: the counts of tools/check/converge.json hold` and `100% tests passed out of 184`;
  entries left in the empty `TMPDIR` 0 and `git status` lines 0 after each. The number of tests is
  the tree's, and other merges move it.
- `converge.json`: `premap.c` 55 to 24 not allowed, plus 3 allowed.
- `licences.py` (`no finding in 387 files`) and `layers.py` (`no finding in 117 files`): exit 0.
  `tools/trace/status.py --check`, `tools/frame/status.py --check` and `converge.py --check`: exit
  0. `tools/trace/status.py --improved c05ebc6`: `no line better than in c05ebc6`, exit 1.
- `baseline.py --check c05ebc6`: `Game/src/premap.c: warnings 21 -> 29`,
  `baseline: worse than c05ebc6`, exit 1. See "The warnings".
- `style.py --check c05ebc6`: with the row of `style-allow.txt`, `style: not worse than` and exit 0;
  without it, `Game/src/premap.c brace 144 was 143`, exit 1.
- `python3 -B tools/check/covered.py c05ebc6 HEAD` (not a row for a fix): exit 1 in 322 s. It lists
  21 lines of `G/premap.c` and 12 of `G/game.c` that no play runs: "Not tested by it" names them.
- Not run by the coordinator: `build-clang`, `build-uchar` and `build-mingw`. The drafting agent ran
  them on its own commit over `06b1b36`, before the four changes of "Decided by the coordinator":
  every test of the labels `retail`, `replay`, `own` and `unit` passed in each.

**The warnings** (AGENTS.md section 6, the exception for a line an issue makes equal to the 1.5
source text, which asks that the issue name the file and its count before and after).
`Game/src/premap.c` has 21 before and 29 after. With the flags of `baseline.py`
(`-Wall -Wextra -Wpedantic -Wconversion -fsyntax-only`) the coordinator compared the two lists, by
kind and line of the change: the source's text brings 6 `-Wunused-variable` (`i` at 408 and 539,
`tincs` 1262, `j` 1347, `l` 1348, `levname` 1349), 3 `-Wunused-but-set-variable` (`circ` 1051,
`firstx` and `firsty` 1052), 4 `-Wpointer-sign` (`sprintf` and `gameexit` on `tempbuf`, lines 1377,
1378, 1383, 1384) and 1 `-Wconversion` of `int32` to `short` (1115, the store of `circ`); it takes
away 2 `-Wconversion` of `int` to `char` and 1 `-Woverflow` (the packet 132), 2
`-Wmisleading-indentation` and 1 `-Wconversion` of `size_t` to `int32_t` (the shareware branch). Net
8. `Game/src/game.c` has 337 and 337 (`countfragbars` brings none). The long functions of the tree
are 123 and 123; `enterlevel` falls from 209 lines to 128. The pull request shows
`baseline.py --check` with its exit status as it is, 1, and does not call the check passed.

**The braces.** `style.py --check` counts the `if`, `for` and `else` without braces in `premap.c`:
143 before and 144 after. By the coordinator's reading of the change, the source's text brings 12
(six in the loop of `vscrn`, `RECON: PREMAP.C:389-399`; the `else gameexit(...)` of
`genspriteremaps`, `1294-1295`; five in `waitforeverybody`, `1321-1332`) and takes 9 away (the six
of `countfragbars`, which get braces in `G/game.c`; the `if (ud.showcinematics)` of `newgame`; the
`for` and the `if` of packet 132), and the first block under `#ifdef CHECK_XDUKE_REV` takes 2 with
it: 143 + 12 - 9 - 2. The coordinator decided as M3-25 did for the F8 key: the lines take the
source's text, and one row of `tools/check/style-allow.txt` allows the count. The row, word for
word:

| Row |
|---|
| `Game/src/premap.c brace 144 one-line if, for and else of RECON: PREMAP.C:389-399, 1294-1295 and 1321-1332` |

Why, as AGENTS.md section 2 rule 3 asks: the lines are the source's text, which section 5 makes
`premap.c` equal to and section 9 does not outrank. The row allows the count the change has and no
more: one more line without braces makes the check fail. It is a row of a file the rule of SKEPTIC
row 12 reads (a check made weaker), which the issue asks for and says why.

**Tested by the acceptance command**, each thing singly. The parts: A the count line of
`converge.py Game/src/premap.c` (`grep -x`), G the `! grep -n CHECK_XDUKE_REV`, B
`converge.py --check`, C `status.py --check`, D the build and the tests. Each break is one change
made alone on the change and undone; the coordinator made each on 2026-12-27. What A prints is the
last line of `converge.py Game/src/premap.c`.

- Each of the three allowlist lines is the hunk it names, one break per line: any one taken out
  makes A fail and print `Game/src/premap.c: 25 not allowed, 2 allowed`, and B fail and print
  `Game/src/premap.c: 25 not allowed, committed 24`.
- `getsound` locks with 199 (row 2): `Sound[num].lock = 2;` put back, A fails and prints
  `Game/src/premap.c: 25 not allowed, 2 allowed` (the allowlisted cast and the lock are one hunk).
- `getsound` and `genspriteremaps` read the file as the source (rows 1 and 15), one break each:
  `TCkopen4load(sounds[num],0)` put back, and `TCkopen4load(lookfn,0)` put back: A fails and prints
  `Game/src/premap.c: 25 not allowed, 3 allowed`.
- `resetplayerstats` stores no `fakeplayer` (row 10): `p->fakeplayer        = 0;` put back before
  `setpal(p);`, A fails and prints `Game/src/premap.c: 25 not allowed, 3 allowed`.
- `newgame` tests no `ud.showcinematics` (row 11): the line `if (ud.showcinematics)` put back, A
  fails and prints the same line.
- `resetpspritevars` stores `circ` (row 13): the line made a comment again, A fails and prints the
  same line.
- `enterlevel` draws the rooms (row 29): `displayrooms(myconnectindex,65536);` taken out, A fails
  and prints the same line.
- The platform hunk is the one named (row 20): `_idle();` taken out of `waitforeverybody`, A fails
  and prints `Game/src/premap.c: 24 not allowed, 2 allowed`; B passes.
- `tloadtile` has the precedent's type (row 32): `static void tloadtile(short tilenume)` put back, A
  fails and prints `Game/src/premap.c: 25 not allowed, 2 allowed`.
- The blocks under `#ifdef CHECK_XDUKE_REV` are gone: the second put back before the loop over the
  players, G fails and prints `1422:#ifdef CHECK_XDUKE_REV`; A and B pass.
- The committed count: `converge.json` with `premap.c` 25 for 24, B fails and prints
  `Game/src/premap.c: 24 not allowed, committed 25`, exit 1.
- `countfragbars` is defined in `G/game.c`, D (`cmake --build build -j8`, exit 2): the definition
  renamed `countfragbarz` gives a line that holds, after the path of the tree,
  `Game/src/game.c:1938:17: error: implicit declaration of function 'countfragbars'`.

**Not tested by it.** The row of `style-allow.txt` is no part of the command: with `144` changed to
`143`, or with the row out, `python3 -B tools/check/style.py --check c05ebc6` prints
`Game/src/premap.c brace 144 was 143` and exits 1 (the coordinator ran both). The `static` of
`countfragbars`: without it the tree builds and `style.py --check` passes; the author checks it by
reading. The `displayrooms` of row 29 in a frame: with the line out, the tree builds and the six
tests of the labels `selfframes` and `exeframe` pass (`100% tests passed out of 6`): no frame test
sees it, and A alone does.

Lines of the change that no corpus play runs, by `covered.py` on the change (line numbers of the
coordinator's commit of it): in `G/premap.c` the two changed lines of `getsound` (243, 252),
`xyzmirror` (334, 336, 337, 344), the body of the loop of `vscrn` (365-367, 369-372), the
`else gameexit(...)` of `genspriteremaps` (1218), the two loop bodies of `waitforeverybody` (1248,
1256), and in `enterlevel` the `loadboard` of a user map with its two lines of failure (1375, 1377,
1378) and the two of the internal map (1383, 1384); in `G/game.c` the block of `countfragbars` under
its test of `ud.multimode > 1` (1894-1897, 1901, 1902, 1904, 1905, 1907, 1908, 1910, 1911). For each
the proof is its `RECON:` line in the table; for the block of `countfragbars`, which is the tree's
own text moved, the diff.

Hunks of the table that no break above names (the locals, the look-ups of a user map and of the
internal map, the shareware branch, the autoaim messages, packet 132 and `mapCRC`,
`KB_ClearKeyDown`, `waitforeverybody` without its `printf` and its braces) are seen by A as a group
only: the count of 24 and 3 holds only when every one of them equals the source. The first block
under `#ifdef CHECK_XDUKE_REV`, the blank lines of step 3 and the place of `countfragbars` in
`G/game.c`: read in the diff. The tests of D: every hunk that changes is dead in a corpus play, runs
with the source's result or is an effect no trace and no frame holds, so no test tells this change
from its base; of D the build alone judges a break of this text, and the tests show that the tree
plays as before. C, `status.py --check`, does not read anything this issue changes.

**Decided by the coordinator**, 2026-12-27; the owner may overturn each. The first four are where
the change differs from the drafting agent's.

- `tloadtile` is `int32_t tloadtile(short tilenume)`, allowed with the words of the precedent of
  `player.c`; the drafting agent kept `static void` and allowed that, which no reason of AGENTS.md
  section 5 covers.
- `countfragbars` is `static` in `G/game.c` and its line of `G/funct.h` goes; the drafting agent
  kept it visible.
- The two blocks under `#ifdef CHECK_XDUKE_REV` go here, and the command asks that the name be gone
  from the file; the drafting agent left them, the tool not seeing them.
- The row of `style-allow.txt` allows 144, the count the change has, where the drafting agent's row
  had 146: the first block took two lines without braces with it. The allowlist line of `_idle()`
  cites `RECON: PREMAP.C:1328-1333`, the whole loop, and the line of `allocache` cites 262, the line
  of the call.
- `_idle();` stays in the wait loop with the reason `platform`, by the two precedents named under
  rows 18 to 21. M10, which owns the netplay, may take it out with the loop's other lines.
- The label `exeframe` is in the label list of the command, as in M3-31 and M3-32, and
  `status.py --check` stays in it, as in M3-30.

**Sentences elsewhere it meets**: the table of M3-12 and its paragraph "Settled when M3-31 was
brought to standard" give the store of `fakeplayer` in `resetplayerstats` and the two `FTA` of
autoaim in `enterlevel` to this issue: rows 10 and 28. M3-25 names three calls of `FTA` in
`enterlevel` as this issue's, one under `#ifdef CHECK_XDUKE_REV` and the two of autoaim: the first
goes with the second block, the two with row 28. M3-19 has a note of this day on the blocks under
`#ifdef CHECK_XDUKE_REV` and `#ifdef _DEBUG_NETWORKING_` that are left in `G/game.c` and
`G/duke3d.h`.

**Started on the `master` that first holds this paragraph**, 2026-12-27; its files outside `docs/`
are those of `c05ebc6`.

**Seen by its review** (pull request 259 on the head `27f9e98`, accepted and merged as `025043a`),
2026-12-27: nothing against the change. The command by the coordinator on `master` at `025043a`:
exit 0 once, in 249 seconds, with `Game/src/premap.c: 24 not allowed, 3 allowed`,
`converge.py: the counts of tools/check/converge.json hold` and `100% tests passed out of 184`;
`git status` clean and `TMPDIR` empty after it.

- Fifteen breaks and one by hand from a clean tree, none survives: each stops the command in the
  part this text names and prints the line it gives. The break of `fakeplayer` was made as worded
  here, before `setpal(p);`; the base had the store after it, and either place is one hunk for A.
- The 127 traces the port writes are the same bytes on the base and on the head. `covered.py` exits
  1 with the 33 lines "Not tested by it" names, line for line. `build-clang` and `build-uchar` 178
  of 178, `build-mingw` under Wine 169 of 169, `exeframe` 3 of 3 in each. `frames_1.5/demo1` fails
  under Clang on the base and on the head alike, the branch being older than the merge of M5-03, and
  passes in the merged tree. `master` gained pull request 253 under the review: the merged tree was
  made on `3c91673` and again on `1a4ddce`, and the command passes in both with 184 tests.
- By hash: the base has 55 hunks, the 32 of the table and 23 others; the head has the 24 of "What
  stays" (those 23 and `xyzmirror 4c90200626e0c8f2`) and the three allowed. `baseline.py --check`
  exits 1 with the one line of "The warnings"; taken as the tool takes them, the head has 14
  warnings more (6 `-Wunused-variable`, 3 `-Wunused-but-set-variable`, 4 `-Wpointer-sign`, 1
  `-Wconversion`) and 6 fewer, each of the 14 on a line this text names.
- Notes on this text. The allowlist line of `_idle()` says that it "handles the events of the host";
  `E/display.c:926-927` does so only when a window is open, as the paragraph on rows 18 to 21 says
  and the allowlist line does not: the line is committed with those words, and the issue that next
  changes `tools/check/allowlist/premap.c.txt` (M3-20) gives it the clause. In "The warnings" the
  two `-Wmisleading-indentation` that go stand at the base's `G/premap.c:336` (`xyzmirror`) and
  `992` (`newgame`), not in the shareware branch. The line of white space after `KB_ClearKeyDown`
  (base 1394) goes with it, which step 1 and row 24 do not name; the source has no such line.
  `countfragbars` in `G/game.c` keeps the tree's tabs, has no assertion and a loop without a fixed
  bound: the tree's own text, as step 4 asks, and M5-11 owns it. After this change nothing reads the
  engine's `mapCRC`, which "Not here" does not name: M3-20 has the note.
- Not checked by the review: the base in `build-uchar` and `build-mingw`; the other build
  directories in the merged tree, but for the self frames under Clang; the 33 changed lines no play
  runs, which rest on the reading against `RECON: PREMAP.C` alone.

## M3-19 Converge the tic group of game.c on the 1.5 source

- Kind: fix
- Depends: M1-16, M3-11, M3-13, M3-18, M3-34
- Traces: unchanged: of the lines that change only `G/game.c:4236` runs in a corpus play, and it becomes `krand()` where the tree has `TRAND`, which `G/duke3d.h:257` defines as `krand()`; every line of `tests/corpus-status.txt` stays as it is
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py Game/src/game.c | grep -x "Game/src/game.c: 42 not allowed, 20 allowed" && python3 -B tools/check/converge.py --check && python3 -B tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `Game/src/game.c` becomes a row of `tools/check/converge.txt`, compared on the 26 units of a
new `tools/check/game-sim.txt`: the functions of the file that `domovethings()` runs or that the
converged files call, and those that read and write a demo (AGENTS.md section 5). Five hunks of the
tic group go, 20 go on a new allowlist and 42 stay not allowed, the count
`tools/check/converge.json` then holds. M3-35 (the demo functions) and M3-36 (`gameexit` and
`closedemowrite`) lower it to 16 and to 7; each of the seven that stay has an owner ("What stays").
The drawing and menu functions of the file are M5-11's, where the row loses its list.

This issue is for the author who has read AGENTS.md and this text and nothing else. A drafting agent
measured on `3ce7cdc` on 2026-12-27 and wrote the change as a commit of its own (`1ca3ea5`, never
pushed); the coordinator carried that commit onto `0f2b091` and ran the command again ("Measured").
The files this issue changes have the same bytes on `3ce7cdc`, `0f2b091` and `956e69b`. `G/` is
`Game/src/`. Line numbers are those of `956e69b`. Pull request 260 (M7-01), if it is merged first,
moves the lines of `game.c` after 29 and touches no unit of the list: find a line by its text.

**What the tree has**, at `956e69b`:

- `game.c` is no row of `converge.txt`: `python3 -B tools/check/converge.py Game/src/game.c` prints
  `converge.py: Game/src/game.c is not a row of tools/check/converge.txt`.
- With the row and the list and nothing else changed: `Game/src/game.c: 66 not allowed, 0 allowed`
  (the drafting agent). Without a list the file has 351 hunks in 74 units (the coordinator).
- `G/game.c:402` `static void adduserquote(char  *daquote)`.
- `G/game.c:3498` (`EGS`): the message of `gameexit` has sentences the source does not have.
- `G/game.c:3626` (`spawn`): `char text[512];`, which the three `sprintf` and `gameexit` of lines
  5204-5205, 5221-5222 and 5253-5254 use in place of `tempbuf`.
- `G/game.c:4236` (`spawn`): `sp->cstat = 16+(TRAND&12);`.
- `G/game.c:8910-8915` (`moveloop`): the `while` of `fakedomovethings` in braces, under the `if` of
  8909.
- `G/duke3d.h:596` (`sprite_m1`): `spritetype s;`, filled whole by the `memcpy` under it.

**What the original does**: `RECON: GAME.C:417` `adduserquote(char *daquote)`, implicit int and not
static; `3217` `gameexit(" Too many sprites spawned.");`; `3956` `sp->cstat = 16+(krand()&12);`;
`4929`, `4946` and `4978` `sprintf(tempbuf,...)` with `%ld`, each followed by `gameexit(tempbuf);`,
and no `text`; `8807-8808` `if (numplayers > 1)` and the `while` with its call on one line. None of
these lines is under an `#if` (the coordinator read each).

**The change**, in this order:

1. The first commit of the branch, alone: `G/duke3d.h:596` becomes `spritetype s = {0};` (AGENTS.md
   section 8; known since the review of pull request 221). No comment. Its proof is of the
   rename-only kind: `sh tools/check/bincmp.sh BASE COMMIT`, for BASE the commit the branch starts
   from and COMMIT this one, exits 0 with a line `bincmp: N objects equal` (the drafting agent, for
   that line alone on `3ce7cdc`: 383).
2. `tools/check/converge.txt`: the row
   `Game/src/game.c     build/refs/recon/GAME.C    tools/check/game-sim.txt`, as the last row.
3. `tools/check/game-sim.txt`, new, a data file with no SPDX line and no comment: 26 names, one per
   line, in this order: `EGS`, `FTA`, `LocateTheLocator`, `adduserquote`, `badguy`, `badguypic`,
   `ceilingglass`, `check_fta_sounds`, `closedemowrite`, `domovethings`, `fakedomovethings`,
   `fakedomovethingscorrect`, `gameexit`, `inventory`, `lotsofcolourglass`, `lotsofglass`,
   `moveloop`, `opendemoread`, `opendemowrite`, `playback`, `record`, `sendscore`, `spawn`,
   `spriteglass`, `vglass`, `wallswitchcheck`.
4. `G/game.c:402` becomes `int32_t adduserquote(char  *daquote)`. `G/game.c:3498` becomes
   `        gameexit(" Too many sprites spawned.");`. `G/game.c:3626` goes; lines 5204, 5221 and
   5253 write `tempbuf` where they wrote `text` and keep the tree's `%d`; lines 5205, 5222 and 5254
   become `gameexit(tempbuf);`. `G/game.c:4236` becomes
   `                sp->cstat = 16+(krand()&12);`. `G/game.c:8910-8915` become the one line
   `        while (fakemovefifoplc < movefifoend[myconnectindex]) fakedomovethings();`. No comment
   is added.
5. `tools/check/allowlist/game.c.txt`, new: the 20 lines of the table below, in its order, each the
   hash `converge.py` prints for the hunk, the reason and the citation with its words.
6. `tools/check/converge.json`: `"Game/src/game.c": 42`, written by `converge.py --count`; no other
   count moves.
7. `tools/check/style-allow.txt`: the two rows of "The braces and the type".

| Unit | Line of the file |
|---|---|
| EGS | `ad04f0ea0fa9801d bug EXE 1.5 0x18924: sprite[s_ow].picnum with s_ow -1 reads the end of palette[] (SPRITE_AT, M3-07)` |
| EGS | `1810c7ebd22343f6 bug EXE 1.5 0x18990, 0x1899c: hittype[-1].floorz and ceilingz read animategoal[51] and [52] (HITTYPE_M1, M3-07)` |
| spawn | `e65f22bb8d719396 bug EXE 1.5 0x1b148: sprite[-1].statnum of WATERDRIP read through sprite_m1 (M3-07)` |
| spawn | `5531eebc856c473b bug EXE 1.5 0x1b162: sprite[-1].pal of WATERDRIP read through sprite_m1 (M3-07)` |
| spawn | `2cdf2bda948d4862 type RECON: GAME.C:4929: %ld of a 32-bit value printed %d` |
| spawn | `867432b67d42bd62 type RECON: GAME.C:4946: %ld of a 32-bit value printed %d` |
| spawn | `72321e0cbaefa09b type RECON: GAME.C:4978: %ld of a 32-bit value printed %d` |
| adduserquote | `53f2638bf8a9aced type RECON: GAME.C:417: the return type the source leaves to implicit int` |
| lotsofglass | `ccfa6be62f666b24 bug EXE 1.5 0x27148, 0x27165, 0x27172: krand calls of lotsofglass in the EXE's order` |
| lotsofglass | `255f4a110fb8b7d5 bug EXE 1.5 0x27278, 0x272de, 0x27302, 0x2730f: krand calls of lotsofglass in the EXE's order` |
| lotsofglass | `0e70261ba2f1c303 bug EXE 1.5 0x27358: closing brace of the block of the krand locals of lotsofglass` |
| lotsofcolourglass | `44504b4c6863746e bug EXE 1.5 0x2759b, 0x275b2, 0x275bf, 0x275f4: krand calls of lotsofcolourglass in the EXE's order` |
| lotsofcolourglass | `dfb88269ea4044c6 bug EXE 1.5 0x276bf, 0x27725, 0x27749, 0x27756: krand calls of lotsofcolourglass in the EXE's order` |
| spriteglass | `620fb2b81c37bde2 bug EXE 1.5 0x27390, 0x27397, 0x273b6, 0x273c3, 0x273e3: krand calls of spriteglass in the EXE's order` |
| vglass | `4f9240538a8e7eb1 bug EXE 1.5 0x27074, 0x2708e, 0x270a1, 0x270c3: krand calls of vglass in the EXE's order` |
| vglass | `1637fe9009f916ce bug EXE 1.5 0x270d7: closing brace of the block of the krand locals of vglass` |
| domovethings | `6039cd64347e0ae8 type RECON: GAME.C:9314-9315: fta_quotes[122] where the source passes &fta_quotes[122], a pointer to the array` |
| domovethings | `5cff79a57f347a5f type RECON: GAME.C:9320: fta_quotes[122] where the source passes &fta_quotes[122], a pointer to the array` |
| domovethings | `a9c3f9a9cd4d444d type RECON: GAME.C:9337-9338: fta_quotes[122] where the source passes &fta_quotes[122], a pointer to the array` |
| domovethings | `2dfd693061938365 type RECON: GAME.C:9343: fta_quotes[122] where the source passes &fta_quotes[122], a pointer to the array` |

The citations of the table. The four lines of `EGS` and of `WATERDRIP` are those of M3-07, which put
the explicit reads there. The `krand` lines: each address is a call of `krand` (0x76455) before the
call of `EGS` (0x18850) of its block, read in the 1.5 EXE by the drafting agent; the coordinator
read `vglass` again (calls at 0x27074, 0x2708e, 0x270a1 and 0x270c3, then `EGS` at 0x270d7), and the
order is that of the tree's locals. `ceilingglass` has one `krand` to an argument list and no hunk.

**What stays** not allowed after the three issues, seven hunks, each with the owner the coordinator
gives it:

- `domovethings` 23b44eeb1b5f1827, `script_dump(); trace_tic();`, the project's own trace: none of
  the five reasons of AGENTS.md section 5 fits it, and a sixth is the owner's to give. Until then
  the count holds it.
- `domovethings` a022a6ef1ae89691, the `savetemp` block of FIX_00058: M6-02, which writes the
  savegame, says whether the original has it.
- `opendemoread` c858005994efb754 and 8bf73d8fc56280ec, `kread` with a fourth argument the source
  passes and the tree's prototype refuses: M3-35.
- `gameexit` d6b5220870cb4bab (the copy of the message) and 8613924157010e65 (`binscreen`): M3-36.
- `spawn` dc183aea2a05c3f8, `case FRAMEEFFECT1_13CON:`. The 1.5 EXE compares the picnum of `spawn`
  with 4095 (0x19130) and with 3999 nowhere in its code; the 1.3D EXE with 3999 (0x17f26) and
  nowhere with 4095 (the drafting agent, by a scan of every `cmp`; `R13: game.c:3232` beside it).
  The tree has both cases for every version. The case stays: the branch on the version comes after
  convergence (AGENTS.md section 5), in M8-08.

In this issue the other 35 of the 42 are the hunks M3-35 and M3-36 take.

**The warnings** (AGENTS.md section 6, the exception for a line an issue makes equal to the 1.5
source text). `Game/src/game.c` has 337 before and 343 after: six `-Wpointer-sign`, `tempbuf` being
a `uint8_t[2048]` passed to `sprintf` and to `gameexit` at the three places the source has.
`python3 -B tools/check/baseline.py --check BASE` then prints `Game/src/game.c: warnings 337 -> 343`
and exits 1: the pull request shows it with its exit status as it is and does not call the check
passed. The long functions are 123 and 123.

**The braces and the type.** `style.py --check` counts in `game.c` the statements without braces,
which rise by two (the `if` and the `while` of `RECON: GAME.C:8807-8808`), and the type names
section 8 does not give, which rise by one (the `int32_t` of `adduserquote`). The lines take the
source's text, as M3-18 decided for `premap.c`, and two rows of `tools/check/style-allow.txt` allow
the counts the change has and no more. The row
`Game/src/game.c brace 838 one-line if of RECON: GAME.C:6986` becomes the first, and the second is
new, after it:

| Row |
|---|
| `Game/src/game.c brace 840 one-line if and while of RECON: GAME.C:6986 and 8808` |
| `Game/src/game.c type 487 the return type of RECON: GAME.C:417, which the source leaves to implicit int` |

**The proof** (AGENTS.md section 5, a fix toward vanilla). No corpus line diverges before this
change, so none can match after it: the proof is the `RECON:` line of each changed line of `game.c`,
which the pull request gives beside the tree's line after the change, and `converge.py`, which
compares the two texts. For step 1 it is the run of `bincmp.sh`. No trace the port writes changes,
and `python3 -B tools/trace/status.py --improved BASE`, for BASE the commit the branch starts from,
exits 1 with `status.py: no line better than in BASE`.

**Measured.** By the drafting agent, 2026-12-27, GCC 16.2.1 and Clang, on `3ce7cdc` and on
`1ca3ea5`: both compilers build both; the six labels pass, 184 of 184; `status.py --check`,
`converge.py --check`, `licences.py`, `layers.py` and `tools/frame/status.py --check` exit 0;
`style.py --check 3ce7cdc` exits 0 with the two rows; `baseline.py --print` gives
`Game/src/game.c warnings 337` and 343; the acceptance command exits 1 in 3 s on `3ce7cdc` and 0 in
205 s and in 171 s on `1ca3ea5`, before its breaks and after. `covered.py` on `3ce7cdc`:
`G/game.c:4236` runs 2407 times in the corpus, and no other line that changes runs.

By the coordinator, 2026-12-27, `LC_ALL=C`, `nice -n 19`, other agents building and playing, on
`0f2b091` and on `1ca3ea5` carried there (a commit of its own, not pushed): the acceptance command
exits 1 in 37 s on `0f2b091`, from a tree not yet built, with
`converge.py: Game/src/game.c is not a row of tools/check/converge.txt`; on the change it exits 0 in
226 s with `Game/src/game.c: 42 not allowed, 20 allowed`,
`converge.py: the counts of tools/check/converge.json hold` and `100% tests passed out of 184`. The
number of tests is the tree's, and other merges move it. On `956e69b` with the change, where M3-34
has changed `converge.py`, the count line and `converge.py --check` print the same two lines.

**Tested by the acceptance command**, each break alone on `1ca3ea5`, by the drafting agent; each
makes the command exit 1, at the `grep -x` unless said, and the count line is what `converge.py`
printed then:

- Each allowlist line is the hunk it names: the first line taken out: `43 not allowed, 19 allowed`.
- The message of `EGS` is the source's: the line of `3ce7cdc` put back:
  `43 not allowed, 20 allowed`.
- `spawn` calls `krand()`: `TRAND&12` put back: `43 not allowed, 20 allowed`. A line neither text
  has, `16+(krand()&8)`: the same count line.
- `adduserquote` has the source's line: `static void adduserquote` put back:
  `43 not allowed, 19 allowed`.
- The row: taken out of `converge.txt`:
  `converge.py: Game/src/game.c is not a row of tools/check/converge.txt`.
- The list holds `spawn`: its name taken off `game-sim.txt`: `41 not allowed, 15 allowed`.
- The committed count: 43 for 42 in `converge.json`: `converge.py --check` prints
  `Game/src/game.c: 42 not allowed, committed 43`, exit 1 there.

**Not tested by it.** A name taken off `game-sim.txt` whose unit has no hunk (`badguy`: the count
stays 42): the list is read in the diff against step 3. The rows of `style-allow.txt` and the line
of step 1 are no part of the command: `style.py --check BASE` and `bincmp.sh` judge them. The
`tempbuf` of the three messages and the `while` of `moveloop`: no corpus play runs them, and the
count line alone sees them. The tests of the command show that the tree plays as before; no test
tells this change from its base.

**Decided by the coordinator**, 2026-12-27; the owner may overturn each.

- The file is cut in three issues by function group, and the row comes with the first: the count
  falls 66, 42, 16, 7.
- `adduserquote` loses `static` and gets `int32_t`, with the words of the precedent of `player.c`
  (M3-15, `getspritescore`) and of `premap.c` (M3-18, `tloadtile`): section 5 goes before section 8.
  Its four callers are statements; no value is read.
- The units off the list: `getpackets` and `faketimerhandler` are M10-06's; every other one,
  `cheats` and the `(file)` unit among them, is M5-11's, where the row loses its list.
- The owners of the seven hunks of "What stays".
- Step 1 rides with this issue as its first commit: a pull request of its own would cost a review
  for one line.

**Seen while drafting**, the question the first text of this issue left open: a game the port
records differs at tic 0 from the play of its file in two things. `ps[0].gm` is 4 against 0: the
recording enters the level with `MODE_GAME`, the play with `MODE_DEMO`, which leaves `gm` as it was
(`RECON: PREMAP.C:1520-1526`). Five sprites of the effector with lotag 27 have cstat 0 against
0x8000 and repeats 64 against 0: `spawn` sets them under `if(ud.recstat == 1)`
(`RECON: GAME.C:4664-4668`, the same text in the tree, no hunk). Both are what the source does when
it records (the drafting agent, `own/walk` recorded and played by the port with a local change of
`trace.c`, never committed).

**Not here:** the demo functions (M3-35); `gameexit` and `closedemowrite` (M3-36); every unit off
the list; the fields `playing_demo_rev`, `fakeplayer`, `mapCRC` and `rev` of `G/duke3d.h`, whose
readers lie off the list or in M3-35.

**Started on the `master` that first holds this paragraph**, 2026-12-27; its files outside `docs/`
are those of `956e69b`.

**Seen by its review** (pull request 270 on the head `6470041`, accepted and merged as `99619f9`),
2026-12-27: nothing against the change. The command by the coordinator on `master` at `99619f9`:
exit 0 in 185 seconds, `Game/src/game.c: 42 not allowed, 20 allowed`, the counts hold, 184 tests of
184, and `git status` clean after it.

- Eight breaks and the last again by hand from a clean tree: none survives, each with the count line
  given here. The 127 traces the port writes are the same bytes on base and head. The six warnings
  the head has more are `-Wpointer-sign` on the three `sprintf(tempbuf,` and the three
  `gameexit(tempbuf);`; 123 long functions on both.
- Wrong in this text, and left as written. The goal's "Five hunks of the tic group go, 20 go on a
  new allowlist and 42 stay" sums to 67 against the 66 measured: by hash four go with nothing in
  their place, four become allowed hunks with a new hash (`adduserquote`, the three `sprintf`), 16
  are allowed as they were and 42 stay. In "What stays", 8613924157010e65 is the `binscreen` hunk as
  it is after M3-36: on this head the line stands in the hunk f10a626cb6ef95ed, with `if ( true ) {`
  against `if ( playonten == 0 ) {`, which M3-36 takes; the other six are among the 42. The `brace`
  row of `tools/check/style-allow.txt` names 8808 for an `if` that opens on 8807. The paragraph on
  the citations says each address of a `krand` line is a call of `krand`: the two "closing brace"
  lines cite the `EGS` call of their block (0x270d7, 0x27358), a form a merged line has
  (`actors.c.txt`, `gutsdir`). The reason `type` of the four `fta_quotes` lines has a precedent the
  text does not name (`gamedef.c.txt`, 96a6246c50b87ee3).
- For the next issue of the chain: a hash given for a hunk says the tree it holds on, and a sum of
  hunks is made by hash.

## M3-20 Engine simulation functions against the 1996-11-12 engine

- Kind: non-simulation
- Depends: M1-16, M1-17, M3-18, M3-19, M3-34
- Traces: unchanged: the change touches five files under `tools/check/`, which the build does not compile, and no line of `Engine/`, `Game/` or `Platform/`
- Acceptance: `sh -c 'sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py Engine/src/engine.c >/dev/null && ! python3 -B tools/check/converge.py Engine/src/engine.c | grep -E "62f045d76d5e5625|127082efff8e917e|f4aa9128e5cddc2b|98ba82330b30a806|8fa57bdefa1e18c1|283bbc2d1d33542e|9cea86b267326868|74095003c371c9d6|e76e60e6e7c4011a|a67e2f18419e7666|e147c3703f89866d|4315d04fbbd13c12|6103356c40ac403a|260761dfe3202411|60a798cf8a1e9e42|f53c87e8f4f01f7b|74c52e3f1bac6ee0|3aaabe760aba5c1c|caae4531c1efadb5|9b734e3ed7415f21|d5f16032078e0211|4e9ff933721b6ecf|ad8e8818fa161041|9c1ad4f3b4a76357" && python3 -B tools/check/converge.py --check'`
- Runs on: data

Goal: `Engine/src/engine.c` becomes a row of `tools/check/converge.txt`, compared with
`build/refs/recon-build/ENGINE.C` (the engine the 1.5 EXE links, `LIBVER_BUILDREV` 19961112, which
`converge.py` predefines: M1-16) on the 38 units of a new `tools/check/engine-sim.txt`: the engine
functions the compared game units call, closed over the calls inside the engine, and two start-up
functions whose tables the simulation reads. Of the 91 hunks of those units, 24 go on a new
allowlist and 67 stay not allowed, the count `tools/check/converge.json` then holds. No line of
code changes. M3-38 to M3-41 take the 67 to 0, each a pull request of its own ("Not here").

This issue is for the author who has read AGENTS.md and this text and nothing else. A drafting agent
measured on `131c786` on 2026-12-27 and wrote the change as a commit of its own (`25b3909`, never
pushed); the coordinator made it again from this text ("Measured by the coordinator"). `E/` is
`Engine/src/`, `G/` is `Game/src/`, `REF` is `build/refs/recon-build/ENGINE.C` after
`sh tools/check/fetch_refs.sh`. Line numbers are those of `131c786`, whose files outside `docs/` are
those of `45031b1`; `E/engine.c` is the same file on `63a74b3`. M5-10, once merged, takes one line
out of `E/engine.c` before 2778 and eight more before 2815: every line number of `E/engine.c` beyond
2814 in this text is then 9 less.

**What the tree has**, at `131c786`, by the drafting agent:

- `tools/check/converge.txt` has seven rows, none for a file of `Engine/`:
  `python3 -B tools/check/converge.py Engine/src/engine.c` prints
  `converge.py: Engine/src/engine.c is not a row of tools/check/converge.txt` and exits 2.
- With the row and no list: `Engine/src/engine.c: 628 not allowed, 0 allowed`, in 135 units.
- With the row and the list of step 2: `Engine/src/engine.c: 91 not allowed, 0 allowed`.
- Each of the 24 functions of the table defines itself `int NAME(` (the tree's line in the last
  column), and `REF` defines it with no return type, which is `int` in the C of the EXE's compiler.
  Each such hunk is the one line, `i32 NAME ( ... ) {` against `NAME ( ... ) {`, with the same
  parameters.
- `tools/check/allowlist/premap.c.txt:3`, the line of `_idle()`, says it "handles the events of the
  host"; `E/display.c:926-927` does so only under `if (plat_video_pixels() != NULL)`, that is when
  a window is open (M3-18's review asked the next issue that changes the file for the clause).

**How the list was made**, by the drafting agent. The calls: every name of a unit of `E/engine.c`
followed by `(` in the canonical tokens of the units the game rows compare (the whole file where a
row has no list), then of the engine units so reached. Ten of them were left out by reading as
drawing or screen (`clearview`, `drawmasks`, `drawrooms`, `flushperms`, `makepalookup`,
`nextpage`, `rotatesprite`, `setgamemode`, `setview`, `setviewback`). `loadtables` and
`initksqrt` are in for the tables they fill (`sintable` and `radarang`, `sqrtable` and
`shlookup`), which `getangle`, `rotatepoint`, `ksqrt` and the slope functions read. Then a
coverage build (`covered.py --reached Engine/src/engine.c:7718`, 129 plays identical, and gcov's
function counts): each of the 38 ran at least 129 times. A play draws, so the counts do not tell
drawing from simulation; the list rests on the calls. Left off:

- `nsqrtasm` (`E/engine.c:280-296`): C in the tree, a `#pragma aux` in `REF:459-472`, which the
  tool counts in the `(file)` unit. Listed, it is one hunk of 13 lines against none
  (00f566ff9edfaf66). An assembly routine written in C is judged against its instructions, not a
  text.
- `(file)`: 20 hunks of declarations, most of them drawing state; M3-19 left the `(file)` of
  `game.c` off too.
- `alignceilslope`: no game unit calls it, and it ran 0 times.
- Every other unit: drawing, the 2D map, the editor, video, mouse, and the other port's own
  (`_swap16`, `_swap32`, `write8`, `write16`, `write32`, called by `saveboard`).

**The change**, in this order:

1. `tools/check/converge.txt`: the row
   `Engine/src/engine.c build/refs/recon-build/ENGINE.C tools/check/engine-sim.txt`, as the last
   row.
2. `tools/check/engine-sim.txt`, new, a data file with no SPDX line and no comment: 38 names, one
   per line, in the order `LC_ALL=C sort` gives, as `tools/check/game-sim.txt` is: `alignflorslope`,
   `cansee`, `changespritesect`, `changespritestat`, `clipinsidebox`, `clipinsideboxline`,
   `clipmove`, `deletesprite`, `deletespritesect`, `deletespritestat`, `dragpoint`, `getangle`,
   `getceilzofslope`, `getflorzofslope`, `getzrange`, `getzsofslope`, `hitscan`, `initksqrt`,
   `initspritelists`, `insertsprite`, `insertspritesect`, `insertspritestat`, `inside`, `keepaway`,
   `krand`, `ksqrt`, `lastwall`, `lintersect`, `loadboard`, `loadtables`, `neartag`,
   `nextsectorneighborz`, `pushmove`, `raytrace`, `rintersect`, `rotatepoint`, `setsprite`,
   `updatesector`.
3. `tools/check/allowlist/engine.c.txt`, new: the 24 lines of the table below, in its order, each
   the hash `converge.py` prints for the hunk, the reason and the citation with its words. The
   words are those of the merged lines of `game.c`, `player.c` and `premap.c`
   (53f2638bf8a9aced, 989f62900a28fdc9, 4a8b530dbd1a92d9); the citation is the definition line
   of `REF` by its path, as the comment of `E/tiles.c:112` cites the engine (M3-32).
4. `tools/check/allowlist/premap.c.txt:3`: "which handles the events of the host and waits 1 ms"
   becomes "which handles the events of the host when a window is open and waits 1 ms". The hash
   and the rest of the line stay.
5. `tools/check/converge.json`: `"Engine/src/engine.c": 67`, written by `converge.py --count`; no
   other count moves.

| Unit | Line of the file | `E/engine.c` |
|---|---|---|
| cansee | `62f045d76d5e5625 type build/refs/recon-build/ENGINE.C:6720: the return type the source leaves to implicit int` | 6079 |
| changespritesect | `127082efff8e917e type build/refs/recon-build/ENGINE.C:6636: the return type the source leaves to implicit int` | 5990 |
| changespritestat | `f4aa9128e5cddc2b type build/refs/recon-build/ENGINE.C:6646: the return type the source leaves to implicit int` | 6001 |
| clipinsidebox | `98ba82330b30a806 type build/refs/recon-build/ENGINE.C:4344: the return type the source leaves to implicit int` | 4371 |
| clipmove | `8fa57bdefa1e18c1 type build/refs/recon-build/ENGINE.C:7293: the return type the source leaves to implicit int` | 6851 |
| deletesprite | `283bbc2d1d33542e type build/refs/recon-build/ENGINE.C:6590: the return type the source leaves to implicit int` | 5941 |
| deletespritesect | `9cea86b267326868 type build/refs/recon-build/ENGINE.C:6596: the return type the source leaves to implicit int` | 5948 |
| deletespritestat | `74095003c371c9d6 type build/refs/recon-build/ENGINE.C:6616: the return type the source leaves to implicit int` | 5969 |
| getangle | `e76e60e6e7c4011a type build/refs/recon-build/ENGINE.C:4626: the return type the source leaves to implicit int` | 4591 |
| getceilzofslope | `a67e2f18419e7666 type build/refs/recon-build/ENGINE.C:11070: the return type the source leaves to implicit int` | 9150 |
| getflorzofslope | `e147c3703f89866d type build/refs/recon-build/ENGINE.C:11097: the return type the source leaves to implicit int` | 9166 |
| hitscan | `4315d04fbbd13c12 type build/refs/recon-build/ENGINE.C:6771: the return type the source leaves to implicit int` | 6222 |
| insertsprite | `6103356c40ac403a type build/refs/recon-build/ENGINE.C:6536: the return type the source leaves to implicit int` | 5884 |
| insertspritesect | `260761dfe3202411 type build/refs/recon-build/ENGINE.C:6542: the return type the source leaves to implicit int` | 5891 |
| insertspritestat | `60a798cf8a1e9e42 type build/refs/recon-build/ENGINE.C:6566: the return type the source leaves to implicit int` | 5916 |
| inside | `f53c87e8f4f01f7b type build/refs/recon-build/ENGINE.C:4578: the return type the source leaves to implicit int` | 4538 |
| krand | `74c52e3f1bac6ee0 type build/refs/recon-build/ENGINE.C:8572: the return type the source leaves to implicit int` | 7716 |
| ksqrt | `3aaabe760aba5c1c type build/refs/recon-build/ENGINE.C:4638: the return type the source leaves to implicit int` | 4610 |
| lastwall | `caae4531c1efadb5 type build/refs/recon-build/ENGINE.C:7263: the return type the source leaves to implicit int` | 6751 |
| lintersect | `9b734e3ed7415f21 type build/refs/recon-build/ENGINE.C:7166: the return type the source leaves to implicit int` | 6148 |
| neartag | `d5f16032078e0211 type build/refs/recon-build/ENGINE.C:7048: the return type the source leaves to implicit int` | 6571 |
| nextsectorneighborz | `4e9ff933721b6ecf type build/refs/recon-build/ENGINE.C:6656: the return type the source leaves to implicit int` | 6012 |
| pushmove | `ad8e8818fa161041 type build/refs/recon-build/ENGINE.C:7668: the return type the source leaves to implicit int` | 7226 |
| rintersect | `9c1ad4f3b4a76357 type build/refs/recon-build/ENGINE.C:7194: the return type the source leaves to implicit int` | 6186 |

Each definition line of `REF` in the table was found by `grep -nE "^NAME *\("`, once per name, and
none lies in a branch of `#if` that the 1.5 build does not take (the drafting agent; the tool
compares the taken branch only, and each hunk is the tool's).

**The proof** (AGENTS.md section 5, non-simulation code): traces unchanged, since nothing compiled
changes, and the test of its own is the acceptance command: `converge.py` compares the two texts and
`--check` holds the count. `python3 -B tools/trace/status.py --check` exits 0 on the change. The
pull request shows, with output and exit status: the acceptance command on its base (it fails) and
on its head; `git diff --stat BASE`, which names the five files and no other; the last line of
`python3 -B tools/check/converge.py Engine/src/engine.c`;
`python3 -B tools/check/converge.py --self-test`; and the build and the six labels of `ctest` once
on the head, to show that the tree plays as before. The other build directories are not asked: no
file they compile changes (SKEPTIC.md, "Limits").

**Measured by the drafting agent**, 2026-12-27, `LC_ALL=C`, `nice -n 19`, GCC of the machine, other
agents building and playing, on `131c786` and on `25b3909` (the change, one commit on it):

- The command without its `grep` (the draft's) exits 2 in 0 s on `131c786` with
  `converge.py: Engine/src/engine.c is not a row of tools/check/converge.txt`, and 0 in 1 s on
  `25b3909` with `converge.py: the counts of tools/check/converge.json hold`.
  `python3 -B tools/check/converge.py Engine/src/engine.c` prints, as its last line,
  `Engine/src/engine.c: 67 not allowed, 24 allowed`.
- On `25b3909`: `cmake -B build -S .` exit 0 in 21 s; `cmake --build build -j8` exit 0 in 6 s;
  `ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error`
  exit 0 in 200 s in a first run (its count line not kept); a second run, at a load average of
  25 to 30, exit 8 in 213 s, `99% tests passed, 1 tests failed out of 194`, the one `regen_test`
  at its case `frames`, which runs stand-ins in a tree of its own and not the port
  (`tools/oracle/regen_test.sh:65-71`) and failed alike on the spike of M3-40 and alone here;
  SKEPTIC.md "Limits" names that test as one the load can fail (the number of tests is the
  tree's, and other merges move it);
  `converge.py --check` and `--self-test`,
  `tools/trace/status.py --check`, `tools/frame/status.py --check` exit 0;
  `tools/check/layers.py` `layers: no finding in 118 files`; `tools/check/licences.py`
  `licences: no finding in 404 files`; `style.py --check 131c786`
  `style: not worse than 131c786e28bab7c574d8eb35157036f6055421d0`; `baseline.py --check 131c786`
  `baseline: not worse than 131c786`; `tools/backlog/check.py`
  `12 milestones, 181 issues, 0 errors`; each exit 0.

**Tested by the acceptance command**, each break alone on `030e406` (the coordinator's trial,
below), with the exit status of the command and the line it then printed; a control passed before
the first and after the last:

- The row: taken out of `converge.txt`: exit 2,
  `converge.py: Engine/src/engine.c is not a row of tools/check/converge.txt`.
- Each of the 24 hunks is allowed: the first allowlist line taken out: exit 1,
  `Engine/src/engine.c cansee 62f045d76d5e5625`, the line the `grep` finds; the same line and status
  with 68 committed for 67 beside it. No allowlist line and 91 committed: exit 1 and 24 lines, one
  `Engine/src/engine.c UNIT HASH` for each line of the table.
- The reason is one of the five: `type` of the first line made `style`: exit 2, `converge.py:`, the
  whole path of `tools/check/allowlist/engine.c.txt`, then
  `:1: expected: hash, one of type, pointer, bug, platform, version, citation`.
- The list is read: `engine-sim.txt` deleted: exit 2,
  `converge.py: tools/check/engine-sim.txt is missing`; `clipmove` taken off it: exit 1,
  `Engine/src/engine.c: 58 not allowed, committed 67`.
- The committed count: 68 for 67 in `converge.json`: exit 1,
  `Engine/src/engine.c: 67 not allowed, committed 68`; the engine's count taken out: exit 1,
  `Engine/src/engine.c: 67 not allowed, committed none`.
- The units are compared: `krand` made `(randomseed*27584621)+3` (`E/engine.c:7718`): exit 1,
  `Engine/src/engine.c: 68 not allowed, committed 67`; the two tests of `cansee` made the source's
  text (`E/engine.c:6113`, `6116`): exit 1, `Engine/src/engine.c: 65 not allowed, committed 67`.

**Not tested by it.** A name taken off the list whose unit has no hunk that is not allowed (`krand`:
exit 0, the count stays 67): the list is read in the diff against step 2. The words of step 4 (the
line as the base has it: exit 0): the hash is the same with and without them. The order of the list
and of the allowlist's lines, and the words of the 24 lines after the reason. No test of the tree
tells this change from its base: nothing the build compiles changes.

**Measured by the coordinator**, 2026-12-27, `LC_ALL=C`, on `63a74b3` and local commits that are
never pushed.

- On the drafting agent's `25b3909`: `converge.py Engine/src/engine.c` ends
  `Engine/src/engine.c: 67 not allowed, 24 allowed`; with the row and no list it ends
  `Engine/src/engine.c: 604 not allowed, 24 allowed`, the 628 of the agent, 20 of them in the
  `(file)` unit.
- The table: its 24 lines are the lines of the agent's `allowlist/engine.c.txt`, in its order; each
  definition line it cites is the only line of `REF` that starts with the name and `(`; each line of
  the last column starts `int NAME(` in `E/engine.c` (`int clipmove (`, with a space, for one).
- `030e406`: the change made on `63a74b3` by a script from this text alone (the row, the list of
  step 2, the 24 lines of the table, the words of step 4, then `converge.py --count`). Against
  `25b3909` it differs in the place of `inside` in the list, in what M3-29 merged since
  (`G/actors.c`, two lines of its allowlist, the count of `actors.c`) and in nothing else;
  `git diff --stat 63a74b3` names the five files, 66 insertions and 1 deletion.
- The acceptance command exits 2 on `63a74b3`,
  `converge.py: Engine/src/engine.c is not a row of tools/check/converge.txt`, and 0 in 1 s on
  `030e406`, `converge.py: the counts of tools/check/converge.json hold`.
- Not run by the coordinator on the trial: the build and the tests (no compiled file changes; the
  drafting agent's runs are above).

**Decided by the coordinator**, on the drafting agent's proposals:

- Kind non-simulation: no line the build compiles changes, so no trace and no frame can.
- The acceptance command names no count: M3-38 to M3-41 move the count of `engine.c`, and
  M3-40 those of four game files, and the command passes after each when it commits its count.
- `nsqrtasm` and `(file)` are off the list and the two start-up functions on it, as "How the list
  was made" says: map loading and the tables the tic reads are simulation code (AGENTS.md section
  5).
- The command names the 24 hashes and no count: a hunk of the 24 that the allowlist lacks is printed
  with its hash, whatever `converge.json` holds, and a later issue that takes such a hunk away or
  leaves it allowed keeps the command passing.
- The engine's source is cited by its path, `build/refs/recon-build/ENGINE.C:N`: AGENTS.md section 3
  gives `RECON:` to the game's reconstruction, and the backlog has cited the engine's by path since
  M3-02.
- The engine's names (`tiles[]`) get no reason of their own: M3-40 gives the engine its arrays back
  under the source's names, which is what section 5 asks first; the freeze of section 10 keeps a
  name from moving away from the source.

**Not here**, each class of the 67 with the issue that takes it (stubs at the end of this file):

- The return type `void` or `static` where the source leaves implicit int (10), the locals and the
  dead statement the tree dropped or initialised (6), and three definition lines that hold both
  (`raytrace`, `setsprite`): M3-38, 18 hunks. `loadboard`'s line (4c8100bcaf3991c8) is M3-41's.
- `inside` and `updatesector`, braces and renamed names (10), and the two tests of `cansee` the
  tree took from the 1997 engine (00545b99a937196c twice): M3-39, 12 hunks.
- The engine's names: `tiles[]` for `tilesizx`, `tilesizy`, `picanm`, `waloff`, `walock`, 31 hunks
  here and 33 in `G/actors.c`, `gamedef.c`, `player.c` and `premap.c`: M3-40.
- `loadboard` and `loadtables`: the reads one field at a time, `TCkopen4load`, the byte 255 of a
  map's name, the engine's `mapCRC`: M3-41, 6 hunks.
- `moustat` (`G/global.c`, 4ef2b2c70a3e461a, left by M3-30): M3-42. `MAXTILES`: M3-45.
- The functions of the list's kind in other files (`E/tiles.c`: `loadpics`, `loadtile`;
  `E/filesystem.c`: `kopen4load`, `kread` and the rest): M3-43 and M3-44. `nsqrtasm`: M3-46.
- The `(file)` unit of `E/engine.c` and every unit off the list, 537 hunks: M5-23.

Started on the `master` that first holds this paragraph, 2026-12-27; its files outside `docs/` are
those of `63a74b3`.

**Seen by its review** (pull request 289 on the head `b08a033`, accepted and merged as `c5aba2c`),
2026-12-27: nothing against the change. The command by the coordinator on `master` at `c5aba2c`:
exit 0 in 1 second, `converge.py: the counts of tools/check/converge.json hold`;
`converge.py Engine/src/engine.c` ends `Engine/src/engine.c: 67 not allowed, 24 allowed`.

- No build of the game was made: `git grep` finds the five files named in `tools/check/converge.py`
  and in the new row alone, and no `CMakeLists.txt`, workflow, test or other tool names, runs or
  imports the tool. The build and the six labels are the author's run (exit 0,
  `100% tests passed out of 194`).
- The 24 lines are the table's byte for byte. With the allowlist emptied each of the 24 hashes is
  printed once, for its unit, over a hunk of the one line; 24 of the 91 hunks have that form and no
  more. Each cited line of `REF` is the only line that starts with the name and `(` and stands
  inside no `#if`.
- The list, derived again by a script of the review with the tool's own units: the units the game
  rows compare call 33 units of `E/engine.c`; ten are the ten this text leaves out as drawing or
  screen; the other 23, closed over the calls inside the engine without those ten, give 37, the 36
  of the list that are no start-up function and `nsqrtasm`. No compared unit calls `initksqrt` or
  `loadtables`, as "How the list was made" says.
- Eleven breaks, each with the status and the line this text gives; the first allowlist line again
  by hand from a clean tree. With the first line out and 68 committed, and with no line and 91
  committed, `converge.py --check` alone exits 0: the `grep` of the 24 hashes is what holds them.
  Both of "Not tested by it" exit 0.
- A note on this text: "in 135 units" of "What the tree has" counts the unit names the two files
  have together; 134 of them hold a hunk (`getpixel` holds none). The stub of M5-23 says 134 since.
- A note on the pull request: it gives `style.py --check` and `baseline.py --check` the commit
  `63a74b3`, which the author's brief named, and not the branch's base `67a50f9`; the two have the
  same files outside `docs/`.


## M3-21 Traces under unsigned char and under Wine

- Kind: non-simulation
- Depends: M2-05, M2-20, M3-01
- Traces: unchanged: the plain GCC and Clang traces stay equal; the new builds equal them
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && cmake -B build-uchar -S . -DCMAKE_C_FLAGS=-funsigned-char && cmake --build build-uchar -j8 && cmake -B build-mingw -S . -DCMAKE_SYSTEM_NAME=Windows -DCMAKE_C_COMPILER=x86_64-w64-mingw32-gcc -DCMAKE_CXX_COMPILER=x86_64-w64-mingw32-g++ && cmake --build build-mingw -j8 && ctest --test-dir build-uchar -R "^char_sign$" --no-tests=error --output-on-failure && ctest --test-dir build-mingw -R "^trace_1\.5/demo1$" --no-tests=error --output-on-failure && ctest --test-dir build -L "unit|retail|replay|own" -j8 --no-tests=error --output-on-failure && ctest --test-dir build-uchar -L "unit|retail|replay|own" -j8 --no-tests=error --output-on-failure && ctest --test-dir build-mingw -L "unit|retail|replay|own" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `build-uchar` (GCC, plain `char` unsigned as Watcom's) and `build-mingw` (MinGW-w64, run
under Wine) are made by the commands above and play the corpus. This text replaces the
paragraph written before anything was measured. That paragraph said "where a trace differs, a
type is wrong". Measured on `b4fd062`, no trace differs in either build, so no type changes
and nothing in `Game/src` or `Engine/src` is touched: the change is the recipe and its tests.
What the owner does (the workflow and the runner) is not here: see "Not here".

This issue is for the author who has read AGENTS.md and this text and nothing else. The
drafting agent measured on `b4fd062`. The coordinator read the cited lines, carried the spike
onto `3e1b75e` (three local commits, never pushed; `git cherry-pick` merged `CMakeLists.txt`
by itself) and ran the command there: "Measured by the coordinator".

**What the tree has**, measured by the drafting agent on 2026-12-20, on `b4fd062` and on three
local commits on it that were never pushed (the spike, `72f1ba8`), GCC 16.2.1, Clang 23.1.7,
MinGW-w64 GCC 16.2.0, Wine 11.23, CMake 4.5.2, other agents running. Each build directory was
made once and kept; `DN3D_KEEP_TRACES` kept the port's trace of every line of 1.5 (126
files, three demos, 120 replays and three own lines) of each play.

- `build-uchar` is made by `cmake -B build-uchar -S . -DCMAKE_C_FLAGS=-funsigned-char`. The
  tree's own flags stay: `cmake --build build-uchar --verbose` shows `-funsigned-char -std=c17
  -Wpedantic -D_DEFAULT_SOURCE -O2 -fwrapv -fno-strict-aliasing -fno-aggressive-loop-optimizations
  -fcommon -no-pie` on `Game/src/actors.c`, and 396 lines of the log hold the flag. It reaches
  every file, SDL3's and the new C files' too: `CMakeLists.txt` gives those files their own
  options through `COMPILE_OPTIONS`, which replace `add_compile_options` and keep `CMAKE_C_FLAGS`.
- On `build-uchar` with GCC, `ctest` exits 0 for `retail` (6 tests, 32 seconds), `own` (7, 44),
  `selfframes` (3, 37), `replay` (120, `-j8`, 174) and `unit` (37, `-j8`, 45). The 126
  traces are the same bytes as those of the plain GCC build (`diff -rq` of the two directories
  prints nothing). The plain build's own runs exit 0 in 39, 45, 30, 157 and 42 seconds.
- On `build-uchar` with Clang (`-DCMAKE_C_COMPILER=clang -DCMAKE_C_FLAGS=-funsigned-char`): the same
  126 traces, byte for byte; `retail`, `own`, `replay` and `unit` exit 0; `selfframes` exits 8
  with `frames_1.5/demo1` failing, which `docs/backlog/SKEPTIC.md` names as failing in
  `build-clang` until M5-02. Whether it fails the same way without the flag was not run.
- `build-mingw` is made by the line of M2-20's acceptance command. Under Wine, `port.py --exe`
  with a script of three lines that runs `wine duke3d.exe` plays the whole corpus: the 126
  lines (`port.py` for the three demos, `status.py` for the 120 replays and three own lines),
  8 at a time, in 166 seconds, each exit 0, and the 126 traces are the same bytes as the plain
  GCC build's. The game files are found as on Linux: `port.py` links them in its temporary
  directory, the program is started in it, and `DN3D_TRACE` is the Unix path of that
  directory, which Wine's C library opens. `TMPDIR` stays on the host, since `port.py` is the
  host's. After the runs no process with the prefix in its environment was left.
- Plain `char` in the two source directories: 143 lines of `Game/src` and `Engine/src` name it
  without `signed`, `unsigned`, `const`, a cast or a pointer (counted with `grep`, comments
  out). The drafting agent read all but the 16 of `Engine/src/multi.c`, a file the build does
  not compile. They hold text (file names, quotes, menu strings, `char text[512]`) or
  scratch: `tempbuf` of `Engine/src/engine.c` marks bunches and holds a mirror texture's
  bytes; `error` and `warning` of `Game/src/duke3d.h` count the CON compiler's messages;
  `char ii` of `Game/src/game.c`, in `strget`, indexes a buffer of 41 under `c == 998`, and is the
  only line GCC's `-Wchar-subscripts` names in the two directories (twice, 2539 and 2540, the
  password echo of a menu). None is simulation state that a number's sign decides. Simulation
  data that Watcom's `char` holds is already `uint8_t` or `int8_t`. A warning is a guide, not a
  proof, and the 126 equal traces are what this rests on.
- The CON text is read through `char *textptr` (`Game/src/gamedef.c`, `isalnum(*textptr)` and
  `isaltok`). A byte at or above 0x80 is read as a negative number by default and as itself
  with `-funsigned-char`. Counted with `grep -P '[\x80-\xff]'`: 0 lines in the 9 CON files of
  1.4 and 1.5 under `gamefiles`; 1 line in 1 CON file of 1.3D, and the same in the shareware
  1.3D. 1.3D is not played by the port today (M8); see "Not here".
- `build-mingw` has no trace test on `b4fd062`: `CMakeLists.txt` puts every test that starts
  the port in `if(NOT CMAKE_CROSSCOMPILING)`, and `ctest --test-dir build-mingw -L retail
  --no-tests=error` there exits 0 and runs nothing (`version_grps`, skipped).
- `ctest -L selfframes` under Wine: `frames_1.5/demo1` passes, `frames_1.5/demo2` fails at
  "frame 348, tic 1047: indexes" and `frames_1.5/demo3` fails too. With every `rand()` of
  `Game/src/game.c` and `Game/src/player.c` replaced by 0, a local edit never committed,
  `1.5/demo2` gives on Linux and under Wine the same 1311 frame lines (`cmp` prints nothing),
  and on Linux alone the same first difference from the committed file, frame 348. The host's
  `rand()` is the cause: the committed frames are those of glibc's. `M5-02` replaces
  the host's `rand()` with the EXE's (`EXE 1.5 0xaa3ef`) and drops `tests/selfframes`.

**What the original does.** Nothing is read from an EXE for this change: no type changes. Two
facts the text above relies on, each from its source:

- Watcom's plain `char` is unsigned (`AGENTS.md` section 7). The sources spell the signed ones
  out: `RECON: BUILD.H:109`, `signed char shade;` in `spritetype`, and `RECON: DUKE3D.H:275`,
  `signed char avel, horz;` in `input`; neither line lies in a preprocessor block. The next
  line of `BUILD.H`, 110, `char pal, clipdist, filler;`, is unsigned in Watcom, and in the tree
  `uint8_t`. The tree has `int8_t shade` at `Engine/src/build.h:124` and `int8_t avel, horz` at
  `Game/src/duke3d.h:329`.
- `long` is 32 bits in Watcom, as in MinGW-w64, and 64 on Linux: `RECON: BUILD.H:107`, `long
  x, y, z;`. Outside comments, `grep -w long` finds the word in `Engine/src/display.c` (a
  string of a macro), in `Game/src/trace.c` (an error message) and in `Engine/src/multi.c` (60
  lines, a file the build does not compile). Simulation state is `int32_t`.

**The change.**

- `tests/unit/test_char_sign.c`, new: `argv[1]` is `signed` or `unsigned`; exit 0 when
  `(char)255 > 0` agrees, 1 and a line on stderr when not, 2 and a line of usage with no
  argument. Its first line is `// SPDX-License-Identifier: GPL-2.0-or-later`; its second, word
  for word: `// The sign of plain char: argv[1] is "signed" or "unsigned". Exit 0 when the
  compiler has it so.` (one line in the file). It includes `plat_types.h`: `i32 main(i32 argc,
  char **argv)`, and the flag that holds `c > 0` is a `b32`, so that `style.py` counts no `int`.
  Comment before the check, word
  for word: "Watcom's plain char is unsigned; build-uchar gives it that sign with
  -funsigned-char."
- `CMakeLists.txt`, after `sound_off`: the target `test_char_sign` with `NEW_C_OPTIONS` and
  `Platform/src` as an include directory; `CHAR_SIGN` is `unsigned` when `CMAKE_C_FLAGS`
  matches `-funsigned-char` and `signed` otherwise; the test `char_sign` of label `unit`
  runs it. Comment, word for word: "Plain char as the flags of this build directory leave it:
  unsigned when CMAKE_C_FLAGS has -funsigned-char, as in build-uchar, signed otherwise."
- `CMakeLists.txt`, the block `if(NOT CMAKE_CROSSCOMPILING)` ends after `version_port`. A new
  block before the first trace loop sets `DUKE3D_EXE`: `$<TARGET_FILE:duke3d>` on the host; in a
  cross build the file `${CMAKE_BINARY_DIR}/duke3d-wine`, which `file(GENERATE)` writes with
  the mode of its owner's execution: `#!/bin/sh`, then `exec` and the words of
  `CMAKE_CROSSCOMPILING_EMULATOR` (`env -u DISPLAY -u WAYLAND_DISPLAY WINEPREFIX=... wine`), the
  path of `duke3d.exe`, and `"$@"`. Comment, word for word: "The program the trace tests start. A
  cross build starts it through its emulator: port.py takes one path, so a script of the build
  directory holds the command."
- `CMakeLists.txt`: the seven `$<TARGET_FILE:duke3d>` of the loops (`trace_` of the 1.5 demos,
  `frames_`, `script_1.5` and its tail, the replays, the own lines, `record_bytes_`) become
  `${DUKE3D_EXE}`. Those loops are no longer in the host-only block. `frames_` is inside
  `if(NOT CMAKE_CROSSCOMPILING)`, with this addition to its comment, word for word: "Not in a
  cross build: the file holds what a host build draws, and the rand() of another C library
  gives other numbers (M5-02)." (The drafting agent's spike said "two of the three differ there"; it
  measured the cause on `1.5/demo2` alone.)
  `demo_version` and `demo_version_signal` stay host-only, in a block of their own at the
  end. `version_port`, `regen_test`, `trace_tools`, `oracle_tools`, `frame_tools` and
  `shareware_tools` stay
  where they were.
- No other file. In particular nothing in `Game/src`, `Engine/src` or `Platform/src`, and no
  new option: the recipe of `build-uchar` is `-DCMAKE_C_FLAGS=-funsigned-char`, which the
  coordinator writes into `docs/backlog/SKEPTIC.md`, step 4, when this issue is merged. A
  CMake option would reach `add_compile_options` and not the new C files, which replace it: the
  variable of CMake reaches all.

**Measured by the coordinator**, 2026-12-20, GCC 16.2.1, MinGW-w64 GCC 16.2.0, Wine 11.23,
`nice -n 19`, other agents running, the build directories made by the command itself:

- On `3e1b75e`, `build` already made: exit 8 after 74 seconds, at the first `ctest`: `No
  tests were found!!!` (`char_sign` does not exist). That is the failing state the pull request
  shows.
- On the spike, the three directories made by the command: exit 0 in 789 seconds: `100% tests
  passed out of 1` twice, then `out of 172` (`build`), `out of 172` (`build-uchar`) and `out
  of 164` (`build-mingw`). `git status` clean, `TMPDIR` empty and no process of Wine left
  afterwards. The counts are of `3e1b75e`: a test that another pull request adds raises them,
  and the exit status judges.
- The flag as `b32` (the drafting agent's spike had `i32`): the test builds in `build` and
  `build-uchar`; by hand `signed` exits 0 in `build` and 1 in `build-uchar`, `unsigned` the
  reverse, no argument 2; `style.py --check` and `licences.py` exit 0.

**Measured by the drafting agent** on `b4fd062` and its spike there, GCC 16.2.1, `nice -n 19`,
other agents running, the game files at `$DN3D_GAMEFILES`.

- The acceptance command on `b4fd062` (a copy made by `git archive`, no build directory):
  exit 8 after 256 seconds, at the first `ctest` with `No tests were found!!!`, since `char_sign`
  does not exist. By hand on that copy, `ctest --test-dir build-mingw -R '^trace_1\.5/demo1$'
  --no-tests=error` exits 8 too.
- On the spike with the directories already made: exit 0 in 614 seconds, and again in 522:
  `100% tests passed out of 1`, `... out of 1`, `... out of 171` (`build`), `... out of 171`
  (`build-uchar`) and `... out of 164` (`build-mingw`), each corpus play 167 seconds of test
  time (`ctest`'s own total, `-j8`).
- With the spike: `status.py --check`, `converge.py --check`, `baseline.py --check b4fd062`,
  `style.py --check b4fd062`, `licences.py`, `layers.py` and `tools/backlog/check.py` exit 0,
  each in under 4 seconds (`style.py` exited 1 on the first form of the test, which spelled
  `int`; the `i32` form is the one above).
- `build-mingw` under Wine, one at a time: `retail` 6 tests exit 0 (45 seconds), `own` 6
  tests (14), `replay` 120 with `-j8` (175), `unit` 31 (under 1).
- Breaks, each a local edit put back afterwards, on the build named:

| Edit | Build | Result |
|---|---|---|
| `int8_t shade;` of `spritetype` in `Engine/src/build.h` becomes `char shade;` | `build-uchar` | `retail` 3 and `own` 3 fail; `port.py 1.5/demo1`: `first divergence at tic 1: sec,wal,hit differ`; `own/walk` tic 1; `own/holo` tic 151 `spr` |
| the same | `build` | `port.py 1.5/demo1`: `identical: 2706 tics` |
| `int8_t avel, horz;` of `input` in `Game/src/duke3d.h` becomes `char avel, horz;` | `build-uchar` | `port.py 1.5/demo1`: `first divergence at tic 24: ang,ps,spr differ`; the three own lines stay `identical` |
| the same | `build` | `port.py 1.5/demo1`: `identical: 2706 tics` |
| `HOST_BINARY` of `Platform/src/plat_file.c` is 0 under `_WIN32` | `build-mingw` | `port.py own/walk`: `equal for 0 tics, then lengths differ: 600 vs 0`, 4 seconds |
| the `-Wl,--image-base=0x400000` line of `CMakeLists.txt` out | `build-mingw` | the same line, 3 seconds |
| `long` in place of `int32_t` for `randomseed` of `Engine/src/build.h` (the build of `test_trace` stops: a declaration of `test_trace.c` differs; only `duke3d` made) | `build`, `build-mingw` | `port.py own/walk`: `identical: 600 tics` in both |
| `long` in place of `int32_t` for `posxv, posyv, poszv` of the `player_struct` in `Game/src/duke3d.h` | `build`, `build-mingw` | the same |

**Tested by the acceptance command**, each thing singly:

- `build-uchar` has plain `char` unsigned: `char_sign` is `test_char_sign unsigned` there. By
  hand, `build/test_char_sign unsigned` and `build-uchar/test_char_sign signed` each exit 1 with
  a line on stderr, and with no argument it exits 2. A `build-uchar` made without the flag was
  not run.
- Plain `char` data that the simulation reads as a signed number: `shade` of sprites, `avel` and
  `horz` of the input, each put back to `char`, fail the traces of `build-uchar` (rows 1 and 3
  above) and not of `build`: the second is what the build is for.
- The Windows build plays: the binary mode of the files and the image base, each taken out,
  fail `port.py own/walk` under Wine at once (rows 5 and 6; `trace_own/walk` runs that).
- `build-mingw` has the trace tests: `-R "^trace_1\.5/demo1$"` fails when there are none.
- The traces of `build` stay equal: its `retail`, `replay` and `own` tests are in the command.

**Not tested by it:**

- A `long` where `int32_t` stands (rows 7 and 8): no trace of any build moves. `randomseed`
  keeps its low 32 bits when it is 64 bits wide, and the trace line holds 32. The trace
  covers fields, so a `long` that keeps the 32-bit values is not seen. What breaks on a
  `long` that changes a value is a type not seen in the corpus.
- Clang with `-funsigned-char`: measured, not in the command (the command names no Clang build;
  M3-01 owns Clang).
- The frames under Wine and under `-funsigned-char` with Clang (`selfframes`): see "Not here".
- A byte at or above 0x80 in a CON file (1.3D), in either build.
- That the plain GCC and Clang traces stay equal to these builds' beyond the corpus: the
  command compares each build with the committed traces, not with each other. The drafting
  agent's byte comparison of the kept traces is not a command of the tree.

**Not here:**

- The sentence of `docs/backlog/SKEPTIC.md`, step 4, on the two builds: the coordinator's.
- `.github/workflows/retail.yml` gaining the two builds, the runner image gaining `mingw-w64`
  (the C compiler and the C++ one, `x86_64-w64-mingw32-g++`, which SDL3's configure asks for)
  and `wine`, and `tools/ci-runner/install.sh` run again. They are the owner's; no agent
  writes or runs them. What a later issue needs from them: both build directories made
  and tested in the order of the command above, `DN3D_GAMEFILES` set as for `build`, the job's
  30-minute limit (`retail.yml`: `timeout-minutes: 30`) against 522 seconds measured here on
  a machine with 24 cores, and a Wine of the version of the measure (11.23; the image's
  `ubuntu:24.04` carries another, not measured).
- The frame test under Wine: M5-02 owns the `rand()` and `selfframes`.
- 1.3D: CON text with a byte at or above 0x80 read through `isalnum(*textptr)` with a
  negative argument, which the C library of Windows may refuse. M8 owns 1.3D.
- `frames_1.5/demo1` with Clang: known, M5-02.
- macOS with retail data, as the old text said.
- An option or a preset: not needed, see "The change".

**Settled after the author's report, before its review**, 2026-12-20 (pull request 232, head
`cf0d54d` on `2115f3f`). One row of the drafting agent's table no longer holds as written, and
the change does not rest on it.

- Row 8 (`long` for `posxv, posyv, poszv` of `player_struct`), measured on `b4fd062`: in
  `build` the tree no longer builds with that edit. Pull request 227 (`cc86199`, after
  `b4fd062`) added three `_Static_assert` to `Game/src/duke3d.h` (491 to 493 on `2115f3f`:
  two offsets of `player_struct` and its size, 920), and a `long` of 8 bytes moves all three;
  seen by the author, and the lines read by the coordinator. In `build-mingw`, where `long` has
  4 bytes, `port.py own/walk` stays identical, as the row says.
- So the first sentence of "Not tested by it" stands for row 7 in both builds and for row 8
  in `build-mingw`; in `build` the compiler now stops row 8. A `long` in a struct that has no
  such assertion is still not seen.
- The author's two runs of the command on `cf0d54d`: exit 0 in 773 and 652 seconds, the five
  summaries as "Measured by the coordinator" gives them (1, 1, 172, 172, 164). One earlier
  try stopped at SDL3's configure after 5 seconds, while other checks of the author shared
  its `TMPDIR`; the pull request says so.
- The branch holds no merge of `origin/master`, which has gained pull request 226 (files of
  `tools/trace/` and `tools/oracle/`) since: the tests under Wine were not run with them by
  the author. `merged` of the review has both.

**Seen by its review** (pull request 232 on the head `cf0d54d`, accepted and merged as
`f6ade41`), 2026-12-20: nothing against the change. The command by the coordinator on
`master` at `f6ade41`: exit 0 once, in 681 seconds, the five summaries `100% tests passed
out of` 1, 1, 172, 172 and 164; `git status` clean and `TMPDIR` empty after it.

- Seven breaks of the five listed things, none survives; the rows of the table that the
  review made again give the same lines. The 126 traces the port writes are the same bytes on
  base and head, and on head in `build`, `build-uchar` and `build-mingw` under Wine.
- `cmake --build build-uchar --clean-first --verbose`: 382 compile lines, none without
  `-funsigned-char`, `Game/src/actors.c` and the new test among them.
- Not tested by the command, found beyond the list: `-fsigned-char` appended to
  `add_compile_options` makes the game's plain `char` signed again in `build-uchar`, and
  `char_sign`, `trace_1.5/demo1` and `trace_own/walk` pass there; with `shade` as `char` as
  well, `trace_1.5/demo1` still passes. `char_sign` is built with `NEW_C_OPTIONS`, which
  replace `add_compile_options`: it holds that the flag of `CMAKE_C_FLAGS` reaches a new C
  file, not the sign of the game's files. What holds that sign is the configure line of
  the command and the two rows of the table on `shade` and on `avel, horz`.
- A host whose plain `char` is unsigned with no flag: `clang --target=aarch64-linux-gnu`
  accepts `_Static_assert((char)255 > 0, ...)`, the targets of x86-64 Linux, arm64 macOS and
  x86-64 MinGW refuse it. On Linux on aarch64 `char_sign` would ask for `signed` and fail in
  a plain build. No such host runs this workflow and the tree names no architecture: for a
  later issue, with the owner's word on whether that host is wanted.
- With the `if` round the frame tests taken out, under Wine: `frames_1.5/demo1` passes,
  `frames_1.5/demo2` first differs at frame 348, tic 1047, and `frames_1.5/demo3` at frame 562,
  tic 1689. M5-02 and M5-18 take it from there.
- M2-20's command no longer passes: its name check counts the trace tests this issue puts
  into the cross build (126 lines of `ctest -N` on `master`). Recorded in M2-20.
- Two notes on `CMakeLists.txt`, no finding. The older comment "The tests below run on the
  host: a cross build leaves them out." heads the first host-only block, which now ends after
  `version_port`: it holds for that block and no longer for every test below it in the file.
  The words of the generated script are not quoted: a build directory with a blank in its
  path would split them. The issue that next touches those lines takes both.
- Not checked by the review: `build-clang` on base and in `merged`, Clang with
  `-funsigned-char`, the two `long` edits, what a failed run leaves in the `Temp` directory
  of the Wine prefix.

## M3-22 SE 21 holds no pointer in 32 bits

- Kind: refactor
- Depends: M3-09
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -R "^ptrcast_actors$" --no-tests=error --output-on-failure && ctest --test-dir build -L "unit|retail|replay|own" -j8 --no-tests=error --output-on-failure && sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py --check && python3 -B tools/check/covered.py "$(git merge-base origin/master HEAD)" HEAD && python3 -B tools/check/style.py --check "$(git merge-base origin/master HEAD)" && python3 -B tools/check/baseline.py --check "$(git merge-base origin/master HEAD)"'`
- Runs on: data

**Not to be started.** The proof of a refactor of simulation code asks that a corpus demo
runs every changed line (`AGENTS.md` section 5), and no map the game ships has the sprite
these lines serve. A demo can reach them only on a map of the project's own. Rule 1 of
section 2 names two things that are committed, demos the project makes and trace files; a
map is not one of them: the owner decides. Nothing is wrong on the screen or in a trace
meanwhile: the addresses fit 32 bits while the program is linked as it is.

`Game/src/actors.c`, SE 21 of `moveeffectors`, lines 6568 to 6584 at `bd897c8`: `l =
(int32_t) &sc->ceilingz;` or `l = (int32_t) &sc->floorz;`, then four reads and writes
through `*(int32_t *)l`. The source has the same with `long`: `RECON: ACTORS.C:6599-6615`.
Six casts between a pointer and a 32-bit integer, which hold only while the link keeps the
image low: `-no-pie` at `CMakeLists.txt:41` and `98`, `--image-base=0x400000` at `102` for
Windows. The comment at `CMakeLists.txt:38` names SE 21 and this issue.

**Measured by the coordinator**, 2026-12-20, on `bd897c8`, GCC 16.2.1, Clang 23.1.5.

- `python3 -B tools/check/covered.py --reached` for the six lines: exit 1 in 509 seconds,
  the machine loaded; each line `not executed`. The line before them, `if( t[0] == 0 )
  break;`, always leaves: `t[0]` of an SE 21 is set by a `MASTERSWITCH` of its sector
  (`G/actors.c:2135-2156`, `RECON: ACTORS.C:2171`).
- The maps of the five group files on the machine, read sprite by sprite (picnum 1, the
  `lotag` at offset 38 of the 44 bytes): 1.5 and 1.4, 41 maps and 5034 SE sprites each;
  registered 1.3D, 30 and 3392; shareware 1.3D, 6 and 1239; shareware 1.1, 6 and 1238.
  None has a `lotag` of 21.
- The compiler as the test `ptrcast_con` runs it, on `Game/src/actors.c`: exit 1, six
  errors, the six lines, and no other in the file. The same on every other file of
  `Game/src` and `Engine/src`, counting the lines with `error:`: `menues.c` 18 (savegames,
  M6-02), `cache.c` 4, `display.c` 2, `draw.c` 20, `engine.c` 17 (M5-15). `-no-pie` stays.

**The change, tried and not committed.**

- `Game/src/actors.c`: a local `int32_t *lz;` declared after `walltype *wal;`, with a
  comment; `lz = &sc->ceilingz;` or `lz = &sc->floorz;`; the four other lines through
  `*lz`. `l` is no longer written there. Declared on the line of `q`, it changes the hunk
  of `q=0`, which is M3-06's.
- `CMakeLists.txt`: a test `ptrcast_actors` of the label `unit`, the command of
  `ptrcast_con` on `Game/src/actors.c`; the comment at line 38 without SE 21.
- `tools/check/allowlist/actors.c.txt`: four hunks, reason `pointer`, citing `RECON:
  ACTORS.C:6599-6615`: the declaration, the two assignments, the read, the three lines that
  move the z. `tools/check/converge.json` keeps 26 for the file.

With it: the compiler's command exits 0; `converge.py Game/src/actors.c` gives `26 not
allowed, 17 allowed` (13 before) and `converge.py --check` exits 0; `style.py --check
bd897c8` exits 0. Clang with `-Wno-everything -Wuninitialized -Wsometimes-uninitialized
-Wconditional-uninitialized` reports no read of `l` in `moveeffectors`, before the change
or after it; with the assignment at line 6506 taken out of a copy it reports the read at
6512. So no later line reads the address the source leaves in `l`, and the change needs no
line that keeps it there.

**Not measured:** the tests of the four labels and `baseline.py` with the change.
`covered.py` of the command exits 1 while no demo runs the lines.

**Tested by the acceptance command**, once it can pass: that `actors.c` has no such cast
(`ptrcast_actors`; a cast put back fails it); that the hunks are on the allowlist; that a
demo runs each changed line.

## M3-23 The DOS EXE plays what the port recorded

- Kind: non-simulation
- Depends: M3-11
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/oracle/roundtrip.sh 1.5 own/walk && sh tools/oracle/roundtrip_test.sh && ctest --test-dir build -R "^trace_tools$" --no-tests=error --output-on-failure && python3 -B tools/check/licences.py && python3 -B tools/check/style.py --check "$(git merge-base origin/master HEAD)"'`
- Runs on: data

Goal: one command shows that the DOS EXE plays a demo the port recorded to the trace the port
makes of the same file. `sh tools/oracle/roundtrip.sh VERSION NAME`: the port records the
script of the own line NAME (`tools/trace/record.py`, M3-11); `dostrace.py --demo-file` plays
that file under QEMU; the port plays it (`port.py NAME --demo-file FILE`); `tracediff.py`
compares the two traces. It prints the line of `mkboot.sh --check`, then `record:`, `dos:`
and `port:`, each with the last line its step's tool printed, and ends with the line of
`tracediff.py`. Where `build/boot.img` is missing, the line of the `mkboot.sh` that makes it
comes first. M4-04 and M8 name this tool for their versions.

What it adds: after M3-11 the recorded file of an own line is, byte for byte, the file
`regen.sh --check --only own/` has the EXE play, so for those lines the DOS half repeats that
check. The tool is the one command that plays the port's own file on both sides, and the
only check that would show a recorded file the script's demo does not equal.

**The change.**

- `tools/oracle/roundtrip.sh`, new, with the SPDX line: `set -eu`; a refusal (exit 2, one line
  on stderr) for a count of arguments other than two, a VERSION other than 1.5, a NAME that
  is no own line of that version in `tests/corpus.txt`, `DN3D_GAMEFILES` not set or empty, a
  missing `build/duke3d`; `build/boot.img` made by `mkboot.sh` when it is
  missing, as `selftest.sh` does; a directory from `mktemp -d`; an `EXIT` trap that stops the
  emulator and removes the directory; a trap on HUP, INT and TERM that exits 1. TICS, DEMO and
  MAP come from the corpus line. Exit 0 when the traces are identical, 1 when they differ or
  a step fails, whatever status the step had. `port.py` is a step: it fails where the
  port's trace of the file is not the committed trace of NAME; `tracediff.py` runs all the
  same, and the tool exits 1.
- `tools/trace/port.py`: the option `--demo-file FILE`, which plays FILE in place of the demo
  `mkdemo.py` makes, for an own line: the script is then not read. A usage error (exit 2)
  for a line that is no own line and for a FILE that cannot be read. One case of
  `tools/trace/test_port.py` holds the three.
- `tools/oracle/roundtrip_test.sh`, new: each refusal with its reason on the line of
  stderr, and the signal: start the tool, wait at most 240 seconds for the emulator's file
  `ram` under its `TMPDIR`, send HUP, expect status 1, an empty `TMPDIR` and no process that
  names it.
- No change to `dostrace.py`, `regen.py` or a workflow.

**Measured by the drafting agent** on its spike, 2026-12-13, one emulator at a time: `sh
tools/oracle/roundtrip.sh 1.5 own/walk` exit 0 in 57 seconds, `600 tics in 46s`, `identical:
600 tics`, nothing left in `TMPDIR`; with HUP sent once the file `ram` was there: exit 1,
`dostrace: terminated`, `TMPDIR` empty, no process naming it.

**By the coordinator**, 2026-12-20, the spike's tool on `d18054b` with the change of M3-11:
`sh tools/oracle/roundtrip.sh 1.5 own/walk` exit 0 in 65 seconds, `600 tics in 54s`,
`identical: 600 tics`; nothing left in `TMPDIR`, `git status` clean. The spike has no
`roundtrip_test.sh` and no case of `test_port.py`.

**Tested by the acceptance command:** the round trip itself, the refusals and the signal. The
author breaks each once: the recorded file changed in one `tic` before the DOS step must give
`first divergence` on the `port:` line and exit 1 (the last line stays `identical`: both
sides played the changed file); the trap on the signals left out, and the `EXIT` trap left
out, must each fail `roundtrip_test.sh`; a refusal left out must fail it; `--demo-file`
ignored by `port.py` must fail its case.

**Not tested by it:** `own/holo` and `own/crane` (the command plays `own/walk` alone; the
coordinator ran the tool on both, below); a script that is no own line; the 1.4 and 1.3D EXEs
(M4-04, M8); a failure of QEMU other than a signal; INT and TERM, and a signal while
`mkboot.sh` or `tracediff.py` runs; a `sh` other than bash, which is `/bin/sh` here.

**Not here:** a workflow step, which is the owner's; any change to what the port records.

Known since the first review of pull request 213 (M3-11), added to this change:
`tools/trace/record.py` refuses a script whose `skill` is above 3 or whose `level` is above
10, exit 2 with one line on stderr after the pattern of its other refusals, each with a case
in `tools/trace/test_record.py`. The port reads `/sN` modulo 5 and sets `respawn_monsters`
for 4, and reads `/lN` less 1 modulo 11 (`checkcommandline`, `Game/src/game.c`), so it
records such a script with another header: under `--same` a script with `skill 4` gives
`first difference at offset 14`, exit 1, and without `--same` the file differs from the
script without a word. The comment over `PORT_FIELDS` then needs no limit. `trace_tools`,
which the acceptance command runs, holds the two cases; the author breaks each once.

Known since pull requests 214 (M3-04) and 213 (M3-11) were merged:

- The port equals DOS on `own/crane` now: the author runs the tool on it once and reports
  what it prints. `own/holo` waits for M3-07.
- The refusal of a `skill` above 3 comes before the check of `PORT_FIELDS`: a script with
  `skill 4` and `respawn_monsters 1` was refused with `respawn_monsters 1: the port records
  0`, which is false for that skill.

**Settled after the author's report, before its review**, 2026-12-20. Six sentences of
"The change" and of the tested list were made to say what the author found and built, on
its head `e2666a6`:

- The status after HUP. Where `sh` is bash, a tool without the trap on the signals still
  runs its `EXIT` trap and dies of the signal: status 129, nothing left. "A status other
  than 0" let that break pass; the test asks for 1, the status of the trap.
- The break of one tic. `tracediff.py` holds the DOS trace of the run against the port's
  trace of the same file, so a file changed for both sides stays `identical` there. What
  shows it is `port.py`, which holds the port against the committed trace of the line. By
  the author's report, of which no log is kept: `port: first divergence at tic 301:
  ang,ps,spr differ` with the `avel` of tic 300 raised by 5, exit 1; one byte changed in
  the compressed file stops the DOS run in its time limit.
- The refusals the text did not name: a count of arguments other than two, an empty
  `DN3D_GAMEFILES`, an own line of another version; `--demo-file` for a line that is no own
  line or with a file that cannot be read. Each case holds the reason too: without it a
  version refused as "no own line" passed for the refusal of the version.
- The lines the tool prints: `mkboot:`'s check line comes first.
- `own/crane` and `own/holo`, by the coordinator on that head, one emulator each: exit 0
  in 73 and 50 seconds, `identical: 572 tics` and `identical: 171 tics`, nothing left under
  `TMPDIR`. Pull request 221 (M3-07) made the second equal.
- The command by the author, twice (read by the coordinator in the author's two logs):
  exit 0 in 103 seconds each, `dos: 600 tics in 57s`, `port: identical: 600 tics`,
  `identical: 600 tics`.

**Seen by the coordinator before its review**, 2026-12-20, on the head `e2666a6`: one
sentence of the tool's head comment is false at a moment it names, and the issue had left
the words to the author. It gives them now. No line of code changes.

The comment said: "HUP, INT or TERM makes it exit 1: at once while a step runs, once it has
ended while mkboot.sh or tracediff.py runs." The traps are set after `mktemp -d`, and
`mkboot.sh` runs before it. 18 runs of the tool with stand-ins for `mkboot.sh` and for
`python3` (no emulator, no game file), one signal each, sent to the shell once the stand-in
of that moment sleeps, under bash (`/bin/sh`) and under dash:

| Moment | Shell | HUP | INT | TERM |
|---|---|---|---|---|
| `mkboot.sh` runs | bash | dies of it | exit 0, the whole run made | dies of it |
| `mkboot.sh` runs | dash | dies of it | dies of it | dies of it |
| the step `record` runs | both | exit 1 at once | exit 1 at once | exit 1 at once |
| `tracediff.py` runs | both | exit 1 once it ended | exit 1 once it ended | exit 1 once it ended |

`TMPDIR` was empty after each. Where the shell died, the stand-in of `mkboot.sh` ran on
(for HUP and TERM; "Seen by its first review" corrects it for INT under dash).

The head comment of `tools/oracle/roundtrip.sh`, word for word, its lines broken as the file
needs, a line of `#` alone between the two paragraphs ("Seen by its first review" adds one
sentence to the second):

"roundtrip.sh VERSION NAME: the port records the script of the own line NAME of
tests/corpus.txt (tools/trace/record.py), the DOS EXE plays that file (dostrace.py
--demo-file), the port plays it (port.py NAME --demo-file), and tracediff.py compares the
DOS trace with the port's. TICS, DEMO and MAP come from the corpus line. Prints the line of
mkboot.sh --check, one line for each of the three steps, the last its tool printed, then
what tracediff.py prints. Makes build/boot.img with mkboot.sh when it is missing, which
prints a line of its own first."

"Exit 0 when the two traces are identical and each step succeeds; 1 when they differ or a
step fails, port.py failing also where the port's trace is not tests/traces/NAME.trace; 2
with one line on stderr for a usage error, a VERSION other than 1.5, a NAME that is no own
line of the corpus, DN3D_GAMEFILES not set or empty, or build/duke3d missing. The recorded
demo, the traces and the files of the steps are made in a directory of mktemp -d, which is
TMPDIR for the steps. The traps are set once that directory is made. From then on an exit
sends TERM to the step that runs, waits for it and removes the directory, and HUP, INT or
TERM makes the tool exit 1: at once while a step runs, once it has ended while tracediff.py
runs. Before the traps are set (the checks, mkboot.sh, mktemp) a signal acts as the shell's
default; during the removal at exit it is ignored. In the commands next to either edge the
directory can stay. A signal ignored when the shell starts stays ignored."

The first sentence of the head comment of `tools/oracle/roundtrip_test.sh`, word for word:
"roundtrip_test.sh: tools/oracle/roundtrip.sh refuses what it cannot run, and a run sent HUP
while its emulator runs leaves nothing."

The limit "the directory can stay" is given by kind: between `mktemp -d` and the two
`trap` lines, and between the start of the `EXIT` trap and its first command, a signal
finds no trap or the trap that exits. A run that shows it is a note. The answer changes the
two comments and nothing else.

**Settled after the author's answer**, 2026-12-20, on its head `4d59675` (a merge of
`origin/master` at `0cb1e3a` and one commit).

- The two heads differ, the merge aside, in the two head comments alone; no line of code
  changed (`git diff e2666a6 4d59675` over the tree, by the coordinator).
- The author asked whether `mkboot.sh` prints one line when it makes the image. It does, on
  success: `curl -fsSL` prints nothing, `unzip -p` writes into files, `mcopy` prints
  nothing, and line 103 is the `echo` of `mkboot: wrote`. A failure prints on stderr and
  ends the tool.
- "A signal acts as the shell's default" before the traps: the author did not run it; the
  18 runs above are the coordinator's.
- The command by the author on that head, twice (read by the coordinator in the author's
  logs): exit 0 in 180 and 132 seconds, `dos: 600 tics in 76s` and `in 65s`, `port:
  identical: 600 tics`, `identical: 600 tics`, the eight `ok` lines of `roundtrip_test.sh`.
  The breaks were made on `e2666a6`; the code they changed has the same bytes.

**Seen by its first review**, 2026-12-20, pull request 226 on the head `4d59675`: REJECT on
row 13 for one sentence of the head comment of `tools/oracle/roundtrip.sh`, which this issue
gave word for word. The sentence promises what the tool should do and the code did not keep
it: the code changes, and the comment gains one limit.

The sentence: "From then on an exit sends TERM to the step that runs, waits for it and
removes the directory, and HUP, INT or TERM makes the tool exit 1: at once while a step
runs, once it has ended while tracediff.py runs." `step` starts its command with `&` and
sets `pid=$!` in the next command. A signal between the two runs the `EXIT` trap with `pid`
empty: the tool exits 1, and the step is sent no TERM, is not waited for and runs on.

- The review held the shell at the return of the step's fork (`strace -e trace=clone -e
  inject=clone:delay_exit=2000000:when=N`, N 5, 7 and 9 for `record`, `dos` and `port`;
  stand-ins for `python3` and `mkboot.sh`, no emulator, no game file) and sent one signal
  meanwhile: 18 runs of 18 (bash and dash, the three steps, HUP, INT, TERM) exit 1 with the
  step never sent TERM and running on after the tool.
- The coordinator made the same 18 runs on that head with the review's scripts: the same;
  and after the `port` step the directory the tool had removed was there again 3.7 seconds
  later, made by the step's stand-in as `port.py` makes the directory of `DN3D_KEEP_TRACES`.

**The change of this round**, in `tools/oracle/roundtrip.sh` and in no other file:

- The `EXIT` trap no longer reads a variable the script sets after the start of a step. It
  reads `$!`, which the shell sets as it starts the step, and holds it against `waited`, the
  step whose `wait` has returned.
- The line `pid=` becomes `waited=`. Over it a comment, word for word: "The EXIT trap reads
  $!, which the shell sets as it starts a step: a variable assigned after the start would be
  empty for a signal between the two. waited is the step whose wait has returned."
- In `cleanup`, the three lines after `trap '' HUP INT TERM` become:
  `if [ "${!:-}" != "$waited" ]; then`,
  `kill "$!" 2> /dev/null || true` and
  `wait "$!" 2> /dev/null || true`.
- In `step`: the line `pid=$!` goes; `wait "$pid" || status=$?` becomes
  `wait "$!" || status=$?`; the line `pid=` becomes `waited=$!`.
- The second paragraph of the head comment gains one sentence, after "once it has ended
  while tracediff.py runs.", word for word: "A TERM that reaches a step before the shell's
  child has started the step's program can be lost: the tool then exits 1 once the step has
  ended by itself." No other word of the two head comments changes.
- No new case of `roundtrip_test.sh` and no other line: see "Not tested" below.

**Measured by the coordinator**, 2026-12-20, on a copy of the head's script with those
lines, with the review's stand-ins and scripts (no emulator, no game file):

- The held fork, the same 18 runs: exit 1, the step's stand-in noted its TERM and did not
  run on, `TMPDIR` empty at the exit and 3.7 seconds later: 18 of 18.
- The review's other runs made again: one signal at five moments (30 runs), at the two
  edges and during the wait of the `EXIT` trap (18), and ignored at the start (12): each as
  on the head. Under dash, INT while `mkboot.sh` runs kills the shell only once `mkboot.sh`
  has ended, and under bash the run goes on to exit 0: the sentence under the table above,
  "Where the shell died, the stand-in of `mkboot.sh` ran on", holds for HUP and TERM.
- `${!:-}` is empty before the first step under `set -u`, in bash and in dash (one run of
  each); `shellcheck` 0.12.0 has no finding on the copy.
- The limit that stays. One HUP sent to the shell D microseconds after a mark that a second
  copy writes on the line before the `&` of the `dos` step, D from 0 to 2900 by 100, six
  runs each, no tracer. A late exit is: exit 1 only once the step had ended by itself, the
  step having noted no TERM; in the other runs the tool exits 1 at once and the step was
  stopped or never started.

| Shell | Stand-in of `python3` | Runs | Late exits | Tool's exit after the signal |
|---|---|---|---|---|
| bash | a Python program that sleeps 250 ms | 180 | 13 | 314 to 317 ms |
| dash | the same | 180 | 13 | 314 to 316 ms |
| bash | the review's shell script, 250 ms | 180 | 14 | 264 to 266 ms |
| dash | the same | 180 | 18 | 264 to 267 ms |

- In every late exit the `EXIT` trap began within 2 ms of the signal (a mark the copy writes
  as the trap begins) and D was 1500 or less: the trap ran at once and waited for the
  step. `TMPDIR` was empty after each.
- Where the TERM goes, read in a trace of the system calls of one late exit under bash
  (`strace -f`; under the tracer 22 runs of 60 were late exits): the shell's child gets the
  TERM between its fork and its `execve`, while it puts the signal handlers back; it sets a
  handler of its own for TERM, sends itself the signal again, takes it in that handler and
  goes on to `execve` the step's program 0.3 ms later, which runs to its end. The TERM is
  lost in bash's child; no line of the script reaches it. Dash was not read.
- The review took its late exits (6 of 108 for HUP on the head) for a signal that came
  before `wait "$pid"` took hold. In the coordinator's late exits the trap had begun at
  once; a trap that begins late was not seen, and the new sentence covers the one cause
  that was.

**Tested, not tested and the answer.**

- Not tested by the acceptance command: the change of this round. No case of
  `roundtrip_test.sh` reaches the start of a step: that needs the shell held at a fork,
  which takes a tracer, and the tree's tests ask for none. The review judges it by the
  held-fork runs; the break is the `EXIT` trap reading a variable set after the `&` line
  again, which those runs show in 18 of 18.
- Not tested either, seen by the review: `&& $2 == v` taken out of the `awk` line passes
  `roundtrip_test.sh`. No line of `tests/corpus.txt` can show it while the one VERSION is
  1.5 and every own line is of 1.5.
- "Each case holds the reason too" ("Settled after the author's report") speaks of the
  cases of `roundtrip_test.sh`. The case `test_demo_file` of `tools/trace/test_port.py`
  holds exit 2, nothing on stdout and one line on stderr for its two refusals, and no
  reason: it stays as it is.
- The answer: one commit on the branch that changes `tools/oracle/roundtrip.sh` alone, as
  above; no merge of `origin/master` (at `3872567` the branch merges without conflict, by
  `git merge-tree`). The author shows in the pull request the held-fork runs before and
  after the change, made with a script of its own that is not committed, runs the
  acceptance command twice on the new head, and makes again the three breaks of
  `roundtrip.sh` (the trap on the signals left out, the `EXIT` trap left out, a refusal left
  out), which were made on `e2666a6`; the breaks of `port.py` and `record.py` stand, their
  files having the same bytes. The pull request's text is written for the new head: the
  sentence as it is now, and no history of the review.

**Seen by its second review** (pull request 226 on the head `8484fc9`, accepted and merged as
`4c05b4a`), 2026-12-20: nothing against the change. The command by the coordinator on
`master` at `4c05b4a`: exit 0 twice, in 96 and 97 seconds, `git status` clean and
`TMPDIR` empty after each.

- The limit the comment states is reached by plain runs alone: a held run cannot reach it,
  the child having started the program. Of 1080 runs of the review with one signal aimed at
  the start of a step (a stand-in tree, bash and dash, no tracer) none left a step alive
  after the tool; 30 exited late (exit 1, 264 to 314 ms after the signal with a step of 250
  ms, the step noting no TERM). Read in traces for HUP at the `dos` step: in 14 of 15 late
  exits the shell's `kill` reaches the child before its `execve` of the step returns; in
  one the review's pattern missed a line the tracer had split.
- After a lost TERM the tool waits for the step to end by itself: for the `dos` step that
  is at most the 1800 seconds `roundtrip.sh` gives `dostrace.py`. The head comment says the
  tool then exits 1 once the step has ended.
- Between the return of a step's `wait` and `waited=$!` the trap sends TERM to a pid that
  is already reaped: 6 held runs (the `dos` step, both shells), exit 1, `port` not started,
  `TMPDIR` empty. Not seen: a pid given again between two steps, which would make `$!`
  equal `waited` while a step runs; the `record` and `port` steps held at their `wait`.
- Not seen: the real `record.py`, `dostrace.py` and `port.py` at the start of a step, and
  a late exit with the emulator (stand-ins only); a signal sent to `roundtrip_test.sh`
  itself.
- The table of late exits under "Measured by the coordinator" (13, 13, 14 and 18 of 180)
  was not made again: such counts follow the machine's load and the mark aimed from.
- "The answer" above asks the author to make again three breaks of `roundtrip.sh` and
  leaves out the break of one tic, which `roundtrip.sh` judges too: the review made it on
  the head (`port: first divergence at tic 301`, exit 1).
- A note on the text: its `git diff --stat origin/master -- tests` is empty against the
  merge base and not against the `origin/master` of the review. A text names the commit it
  compares with.

## M3-24 The console questions of loadefs

- Kind: fix
- Depends: M3-17
- Traces: unchanged: the corpus has GAME.CON, USER.CON and DEFS.CON on disk and they compile clean, so no demo reaches a question
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py Game/src/gamedef.c | grep -q "^Game/src/gamedef.c: 2 not allowed" && python3 -B tools/check/converge.py --check && python3 -B tools/trace/script.py 1.5 && python3 -B tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own|unit" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

**Not to be started.** Two things wait for the owner of the project:

1. The spike makes `loadefs` 118 lines; `baseline.py --check` then prints `Game/src/gamedef.c:
   long functions 4 -> 5` and exits 1. AGENTS.md section 9 lets the number of long functions
   only fall and has no exception for a function made equal to the source; section 6 has
   one, for warnings alone.
2. The source asks on the DOS text screen and reads the keyboard (`KB_Getch`). The port has
   `KB_Getch`; whether it can read a key at that point of start-up, before it has a window,
   is not measured, and a port that waits there for a key nobody can give is worse than the
   `Error` the tree has.

Goal: `loadefs` equals `RECON: GAMEDEF.C:8807-8968`: the questions asked when a CON is
missing or has warnings or errors (`KB_Getch`, `KB_KeyWaiting`, `KB_FlushKeyboardQueue`,
`copydefaultcons`, the stores of `loadfromgrouponly`). `converge.json` for `gamedef.c` falls
from 6 to 2.

Measured by the drafting agent of M3-17 on its spike (the second of two commits on
`fb54034`, never pushed): `converge.py` prints `gamedef.c: 2 not allowed, 63 allowed` (rows 19
and 22 of M3-17); ctest 163 of 163, exit 0, on GCC (478 s) and Clang 23.1.7 (281 s); warnings
122 as after M3-17; long functions of the file 5. The questions wait in `KB_Getch` when
GAME.CON is missing on disk; the corpus never reaches them, so the proof of the lines is
`RECON:`. `*script = script_to_word(scriptptr)` and its `printf` are one more `pointer` line
(hash d07bf09c9af71c22, `RECON: GAMEDEF.C:8889`). The `%d` of the source's `Found %ld
warning(s)` stays `type`. The spike changes `G/duke3d.h`, `G/gamedef.c`, the allowlist and
`converge.json`.

With the questions comes `copydefaultcons` as a caller has it: with the source's `fpo == -1`
(`RECON: GAMEDEF.C:7727`, `7730`) a failed `fopen` reaches `plat_fwrite` with a NULL stream.
What the Watcom library does there is in no source: it is read in the EXE first.

Not brought to standard.

## M3-25 FTA takes two arguments

- Kind: fix
- Depends: M3-12, M3-17, M3-27
- Traces: may change: the trace the port writes of `own/holster` alone, from tic 61 on, where it becomes the EXE's (the status line `own/holster 61` of M3-27 becomes `own/holster equal`); no committed trace file changes, every other line is `equal` before and after, the corpus's other 4 of 81 reached calls give 0, and 174 of 174 tests pass with GCC and with Clang
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py --check && [ "$(sed -n "/^void FTA(/,/^}/p" Game/src/game.c)" = "$(sed -n "/^void FTA(/,/^}/p" build/refs/recon/GAME.C | tr -d "\r")" ] && [ "$(sed -n "/KeyPressed( sc_F8 ))/,/^        }/p" Game/src/game.c | tr -d " \n")" = "$(sed -n "/KeyPressed( sc_F8 ))/,/^        }/p" build/refs/recon/GAME.C | tr -d " \r\n")" ] && [ "$(grep -c "^ *FTA(2[12],&ps\[myconnectindex\]);" Game/src/game.c)" = 3 ] && [ "$(cat Game/src/*.c | grep -c "ud\.fta_on *= *[^= ]")" = 4 ] && python3 -B tools/trace/port.py own/holster && sh tools/oracle/roundtrip.sh 1.5 own/holster && python3 -B tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own|unit" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `FTA`, the function that puts a message on the screen, has the two parameters the 1.5 source
gives it, every call is the source's text, and the messages switch does what the source's lines
do. `FTA` stores the quote number in `p->ftq` and 100 in `p->fta`, and `operatefta` draws it; the
original does so only while `ud.fta_on` is 1, the value F8 toggles and the key `Messages` of
`DUKE3D.CFG` holds. The tree has a third parameter, `mode`, and `if( ud.fta_on == 1 || mode)`:
a call that gives 1 shows its message with the messages off. 55 of the 81 calls give 1. The
counts of `tools/check/converge.json` fall for four of the six files the tool compares, and
the calls of the three files it does not compare (`game.c`, `menues.c`, `sounds.c`) are
brought to the source's text by the same change, which the command checks by text where the
tool cannot. Each call is a hunk of its file against the source; M3-14 to M3-19 leave all of
them to this issue.

This issue is for the author who has read AGENTS.md and this text and nothing else.

**What the tree has**, at `bd4893c`, measured by the drafting agent on 2026-12-20, GCC 16.2.1,
Clang 23.1.7. `G/` is `Game/src/`, `RECON:` is `build/refs/recon` after `sh
tools/check/fetch_refs.sh`. Each `RECON:` line cited was read with its `#if` block (the
drafting agent listed the preprocessor lines above each call with a script of its own, not
committed); where a line lies under a condition the text says so.

- The function: `G/game.c:2322` `void FTA(short q,struct player_struct *p, int mode)`, line 2324
  `if( ud.fta_on == 1 || mode)`; the declaration `G/funct.h:372`. The source has
  `RECON: GAME.C:2080` `void FTA(short q,struct player_struct *p)`, `2082` `if( ud.fta_on ==
  1)` and `RECON: FUNCT.H:337` `extern void FTA(short q,struct player_struct *p);`; no `#if`
  stands between 2080 and 2097, and the unit `FTA` of the copy of the tool holds these two
  lines and nothing else (4 lines of 2 and 2). `operatefta` (`G/game.c:2268`, `RECON:
  GAME.C:2017`) has no hunk in the copy of the tool; this issue does not touch it.
- The calls: `grep -n "FTA("` on `Game/src/*.c` and `funct.h` finds 89 lines: `actors.c` 3,
  `game.c` 39, `gamedef.c` 1, `menues.c` 4, `player.c` 9, `premap.c` 4, `sector.c` 27,
  `sounds.c` 1, `funct.h` 1. Of these 89 one is the definition, one the declaration and six
  are comments (`G/game.c:6163`, `6373`, `6379`, `6577`, `6610`, `G/premap.c:1574`), which
  leaves 81 calls: 26 give 0 and 55 give 1. One of the 81, `G/premap.c:1578`, stands under
  `#ifdef CHECK_XDUKE_REV`, which nothing defines (`grep -rn CHECK_XDUKE_REV Game
  CMakeLists.txt` finds no `#define`): the compiler does not see it.
- Kinds, as the table below gives them for each call. (a) the third argument is 0 and the call
  is the source's with the argument taken out: 26 calls. (b) the source sets `ud.fta_on` round
  the call: 1 call, the F8 key. (c) the third argument is 1 and the source has the plain call:
  50 calls. (d) the source has no such call in the 1.5 build: 4 calls. (e) the source has the
  call and the tree has it as a comment: 2 places, `G/game.c:6373` and `6379`.
- Of the 81 calls, 43 lie in the six files `tools/check/converge.txt` lists (`actors.c` 3,
  `gamedef.c` 1, `player.c` 9, `premap.c` 3, `sector.c` 27) and 38 in the three it does not
  (`game.c` 33, `menues.c` 4, `sounds.c` 1): `python3 -B tools/check/converge.py
  Game/src/game.c` prints `converge.py: Game/src/game.c is not a row of
  tools/check/converge.txt`, and the same for the other two. For them the drafting agent used
  a copy of `converge.py` and of the allowlist directory outside the tree, with the three
  rows added to the copy of `converge.txt` and an empty `converge.json`: `game.c` 371 not
  allowed, `menues.c` 168, `sounds.c` 22, no hunk allowed. Those numbers are of the copy, not
  of the tree.
- `python3 -B tools/check/converge.py FILE` on the five compared files with a call prints
  `actors.c` 18 not allowed, `gamedef.c` 6, `player.c` 65, `premap.c` 61, `sector.c` 40;
  `tools/check/converge.json` holds the same, with `global.c` 37. No line of
  `tools/check/allowlist/` holds a call of `FTA`: the allowed hunks are 13 in `actors.c`, 2 in
  `player.c`, 3 in `sector.c`, 62 in `gamedef.c`, none in `premap.c`, and this change leaves
  those numbers as they are.
- What a run plays with. `tools/oracle/duke3d.cfg` has no key `Messages` (`grep -c Messages`
  prints 0). The port's `SCRIPT_GetNumber` (`G/scriplib.c:687-713`) stores into `*number` only
  when it finds the key, so `ud.fta_on` stays at 1 (`G/game.c:7116` in `checkcommandline`,
  `RECON: GAME.C:7176`); the key is read at `G/config.c:655` (`RECON: CONFIG.C:624`) and written
  at `G/config.c:811` (`RECON: CONFIG.C:732`). No menu of the tree or of the source holds the
  switch; F8 toggles it (`G/game.c:6965-6970`, `RECON: GAME.C:6982-6993`). So every line of
  `tests/corpus.txt` plays with the messages on, except the line M3-27 adds, `own/holster`: it
  plays with `tests/demos/holster.cfg`, `Messages = 0`, in the EXE and in the port. This issue
  assumes M3-27 is merged. At `bd4893c` with M3-27 (the drafting agent's spike A, local), the
  port's trace of `own/holster` differs from the EXE's from tic 61 in the `ps` column, and
  `tests/corpus-status.txt` says `own/holster 61`.
- `p->fta` and `p->ftq` are in the `ps` column of the trace: `tools/trace/psfields.py` has
  `fta` at 714 and `ftq` at 716 of the player record, and `docs/trace-format.md` masks neither.
- What the corpus runs. `python3 -B tools/check/covered.py --reached` on the spike of this issue
  (below), with the 78 call lines of the six simulation files that the spike has (the dead
  `G/premap.c:1578` is no code for gcov: the tool refuses it with exit 2, so it is left out), plus
  `G/game.c:2329` (`p->fta = 100;`), plays the 3 shipped 1.5 demos, the replays and the 4 own
  lines in 360 seconds, exit 1 (a line not executed): 6 of the 78 call lines run:
  `G/actors.c:413` 1997 times, `G/gamedef.c:2943` 140837, `G/sector.c:1050` 6, `2842` once,
  and, new with `own/holster`, `G/sector.c:2813` once and `2819` once (rows 35 and 36). Each of the
  four older ones gives 0 (kind a). The two of `own/holster` give 1 on `bd4893c` and run with
  `ud.fta_on` 0; `G/game.c:2329` runs 142841 times, the sum of the four older ones: the two
  calls of `own/holster` stop at the `if` of `FTA`, as `RECON: GAME.C:2082` does. The other 72
  call lines do not run, among them 43 of the 45 calls of kind (c) in those files, the two places of
  kind (e) and the four of `domovethings`. `menues.c` and `sounds.c` are not simulation files of
  `tools/check/simfiles.txt`: `covered.py` takes neither, and their 5 calls were not asked
  about.
- Where the calls of kind (c) stand: 6 in `player.c` (`processinput` and `getinput`), 8 in
  `sector.c` (`checkhitswitch`, `cheatkeys`), 31 in `game.c` (4 in `domovethings`, 16 in
  `cheats`, 11 in `nonsharedkeys`), 4 in `menues.c`, 1 in `sounds.c`. `domovethings`
  (`G/game.c:9367`) calls `cheatkeys`, `processinput` and `checksectors` (`9527`, `9531`, `9532`);
  `getinput` is called from `faketimerhandler` (`G/game.c:806`, the function starts at 761), not
  from it; `cheats` and `nonsharedkeys` are called from `main` (`G/game.c:8481` and `8484`).

**What the original does.** All lines are `RECON:`, read with their `#if` blocks.

- `GAME.C:2080-2097`: `FTA` has two parameters and does nothing unless `ud.fta_on == 1`: it
  returns early when a quote 115 or 116 is showing and `q` is not one of them, sets `p->fta`
  to 100 and, when `p->ftq` differs from `q` or `q` is 26, stores `q` and sets `pub` and `pus`.
  With `ud.fta_on` not 1, `FTA` changes nothing; no call of the source is an exception except
  the F8 handler below, which makes the switch 1 for the length of its call.
- `GAME.C:6982-6993`, the F8 key in `nonsharedkeys`: `ud.fta_on = !ud.fta_on;` then
  `if(ud.fta_on) FTA(23,&ps[myconnectindex]);` and else a block that stores 1 in `ud.fta_on`,
  calls `FTA(24,&ps[myconnectindex]);` and stores 0 again. The message that says the messages
  are off is shown by setting the switch for the length of one call, and it is the only place
  that does. The tree has one call, `FTA(24-ud.fta_on,&ps[myconnectindex],1)`, which gives the
  same two quotes and the same final value of `ud.fta_on`; its difference is the third
  argument.
- `GAME.C:6448` and `6454`, in `cheats`: `FTA(22,&ps[myconnectindex]);` after the block that
  toggles `over_shoulder_on`, and `FTA(21,&ps[myconnectindex]);` in the case after it. No `#if`
  stands round either. The tree has them as `// FTA(22,&ps[myconnectindex],1);` and `//
  FTA(21,&ps[myconnectindex]);` (`G/game.c:6373`, `6379`).
- `PREMAP.C:1533`, the only call of the source's `enterlevel`, stands under `#ifdef VOLUMEONE`:
  not in the 1.5 build, which defines `VOLUMEALL` and `PLUTOPAK`. The tree's three calls there
  (`G/premap.c:1578`, `1584`, `1590`) are xDuke's. The two live ones belong to M3-18 (below).
- `GAME.C:6666`, in `nonsharedkeys`: `FTA(103,&ps[myconnectindex]);` after `screencapture` of
  the F12 key. The tree calls `takescreenshot()` there, and its own `FTA(103,&ps[screenpeek],1)`
  stands at the end of that function (`G/game.c:10567`), which the source does not have. M6-12
  owns the F12 key.
- `ud.fta_on` is stored in four places of the source: `GAME.C:6985`, `6989`, `6991` and `7176`.
  `GAMEDEF.C:927`, `1405` and `1409` read and write it for a CON user definition: the tree has
  no `USERDEFS_` name, and this issue does not look at it.
- Of the 77 rows that have one `RECON:` line and are not the F8 key, 74 equal the source's call
  once the third argument is taken out, white space apart (the drafting agent compared the
  texts with a script of its own, not committed). The three others: rows 70 and 71
  (`G/game.c:7070` and `7071`) have `ud.brightness>>3` where the source's lines `7092` and
  `7093` have `>>2` (`FIX_00030`, and `< 40` and `< 80` for `< 20` and `< 40`), and row 76
  (`G/game.c:10567`) has `&ps[screenpeek]` where the source's call has `&ps[myconnectindex]`.

**The calls.** One row per call of `d4b1806`, in the order of the files of `converge.txt`
and then `game.c`, `menues.c`, `sounds.c`. `G/ line` is the line of `d4b1806`; `Arg` the third
argument there; `RECON:` the line of the source's call (`none` where it has none); `Kind` as
above; `Unit and hash` the unit and hash `converge.py` prints for the hunk that holds the call
(`actors.c` to `sector.c`: the tree's tool; `game.c`, `menues.c`, `sounds.c`: the copy
described above); `Hunk after` what the spike does to that hunk: `goes` (the hunk is the call
alone and becomes equal) or `stays` (another difference is in it). Where two calls give the
same hash, one hunk holds both lines. Under `#if` the source's lines are: `RECON: GAME.C:6116`
under `#ifndef WW2`, `6473` under `#ifndef VOLUMEONE`, `6497` under `#ifndef WW2GI`
(all three kept in the 1.5 build); `RECON: SECTOR.C:2500` and `2905` are under `#ifdef WW2`
and are not the 1.5 build's, the rows cite `2510` and `2910`, their `#else` branches.

| # | G/ line | Function | Arg | RECON: | Kind | Unit and hash | Hunk after |
|---|---|---|---|---|---|---|---|
| 1 | actors.c:413 | ifsquished | 0 | 452 | a | ifsquished d6228c3eeebfa64d | goes |
| 2 | actors.c:5821 | moveeffectors | 0 | 5868 | a | moveeffectors 88056374d7cc1984 | goes |
| 3 | actors.c:6439 | moveeffectors | 0 | 6486 | a | moveeffectors a185ca67fa97e407 | goes |
| 4 | gamedef.c:2943 | parse | 0 | 11165 | a | parse 80522778489f1631 | goes |
| 5 | player.c:1838 | getinput | 1 | 2530 | c | getinput 7d763732677930df | goes |
| 6 | player.c:2254 | doincrements | 0 | 2875 | a | doincrements d5d110341c410af2 | goes |
| 7 | player.c:2494 | processinput | 0 | 3127 | a | processinput f25b376062abdabf | goes |
| 8 | player.c:2580 | processinput | 1 | 3228 | c | processinput 3e9754d66eba9b49 | goes |
| 9 | player.c:2586 | processinput | 1 | 3233 | c | processinput 2f2c40a3713bb880 | goes |
| 10 | player.c:2594 | processinput | 1 | 3241 | c | processinput a79d73126f0562d0 | stays |
| 11 | player.c:2599 | processinput | 1 | 3246 | c | processinput 184142f7cfe1ffc6 | stays |
| 12 | player.c:3190 | processinput | 0 | 3922 | a | processinput 617b3ab8189774ed | goes |
| 13 | player.c:3533 | processinput | 1 | 4392 | c | processinput 34b705dbf4fb3033 | goes |
| 14 | premap.c:1578 | enterlevel | 1 | none | d | (none: `#ifdef CHECK_XDUKE_REV`) | none (dead code) |
| 15 | premap.c:1584 | enterlevel | 1 | none | d | enterlevel f6a069c4f9c2ccdf | stays |
| 16 | premap.c:1590 | enterlevel | 1 | none | d | enterlevel f6a069c4f9c2ccdf | stays |
| 17 | sector.c:1049 | operateactivators | 0 | 1044 | a | operateactivators 0314249d5867e878 | goes |
| 18 | sector.c:1050 | operateactivators | 0 | 1045 | a | operateactivators 0314249d5867e878 | goes |
| 19 | sector.c:1201 | checkhitswitch | 1 | 1196 | c | checkhitswitch cb64473d65a107b0 | goes |
| 20 | sector.c:1208 | checkhitswitch | 1 | 1203 | c | checkhitswitch 5d00fd8365b2ee3d | goes |
| 21 | sector.c:1215 | checkhitswitch | 1 | 1210 | c | checkhitswitch 31aeba0702ee9aa6 | goes |
| 22 | sector.c:1493 | checkhitswitch | 1 | 1488 | c | checkhitswitch 5b36ed0437cbd2b8 | goes |
| 23 | sector.c:1494 | checkhitswitch | 1 | 1489 | c | checkhitswitch 5b36ed0437cbd2b8 | goes |
| 24 | sector.c:1497 | checkhitswitch | 1 | 1492 | c | checkhitswitch cf1e37e93b39e587 | goes |
| 25 | sector.c:2455 | cheatkeys | 0 | 2432 | a | cheatkeys 3c1353cf6a54d7e3 | goes |
| 26 | sector.c:2505 | cheatkeys | 0 | 2510 | a | cheatkeys cf63631133c8fa1b | goes |
| 27 | sector.c:2515 | cheatkeys | 0 | 2528 | a | cheatkeys 3783c7e8ee7bd1a7 | goes |
| 28 | sector.c:2590 | cheatkeys | 0 | 2631 | a | cheatkeys 82da7cd24e416513 | goes |
| 29 | sector.c:2591 | cheatkeys | 0 | 2632 | a | cheatkeys 9719281c81114746 | goes |
| 30 | sector.c:2592 | cheatkeys | 0 | 2633 | a | cheatkeys ece9621988066001 | goes |
| 31 | sector.c:2593 | cheatkeys | 0 | 2634 | a | cheatkeys 9512e1084930cddc | goes |
| 32 | sector.c:2594 | cheatkeys | 0 | 2635 | a | cheatkeys bd96a80c3a217461 | goes |
| 33 | sector.c:2595 | cheatkeys | 0 | 2636 | a | cheatkeys 6e174d070f74e4b0 | goes |
| 34 | sector.c:2596 | cheatkeys | 0 | 2637 | a | cheatkeys 344ed0f2c274bbe5 | goes |
| 35 | sector.c:2813 | cheatkeys | 1 | 2851 | c | cheatkeys f050a15c81a13603 | goes |
| 36 | sector.c:2819 | cheatkeys | 1 | 2857 | c | cheatkeys 3c492dc532e69fb5 | goes |
| 37 | sector.c:2842 | cheatkeys | 0 | 2887 | a | cheatkeys 25b9372abe1b6a31 | goes |
| 38 | sector.c:2844 | cheatkeys | 0 | 2889 | a | cheatkeys 96e33889d16e96b5 | goes |
| 39 | sector.c:2852 | cheatkeys | 0 | 2910 | a | cheatkeys b6cb1d7bf41156f3 | goes |
| 40 | sector.c:2895 | cheatkeys | 0 | 2969 | a | cheatkeys 9476d44557e5462d | goes |
| 41 | sector.c:2904 | cheatkeys | 0 | 2978 | a | cheatkeys 527efb7b6da24342 | goes |
| 42 | sector.c:2907 | cheatkeys | 0 | 2981 | a | cheatkeys 2d566c3e43959808 | goes |
| 43 | sector.c:2928 | checksectors | 0 | 3017 | a | checksectors 44cb74a012ce4e25 | goes |
| 44 | game.c:6219 | cheats | 1 | 6213 | c | cheats 238939908f28be0c | goes |
| 45 | game.c:6227 | cheats | 1 | 6221 | c | cheats 6deb308f3f5ee8c2 | goes |
| 46 | game.c:6264 | cheats | 1 | 6326 | c | cheats 15cbb3d7b7862298 | goes |
| 47 | game.c:6398 | cheats | 1 | 6473 | c | cheats d0cc72240a7a90b1 | goes |
| 48 | game.c:6420 | cheats | 1 | 6497 | c | cheats 15cbb3d7b7862298 | goes |
| 49 | game.c:6433 | cheats | 1 | 6535 | c | cheats b6a477d38f72182b | stays |
| 50 | game.c:6443 | cheats | 1 | 6544 | c | cheats b6a477d38f72182b | stays |
| 51 | game.c:6468 | cheats | 1 | 6525 | c | cheats b6a477d38f72182b | stays |
| 52 | game.c:6481 | cheats | 1 | 6510 | c | cheats 455b5d55e500c455 | goes |
| 53 | game.c:6489 | cheats | 1 | 6518 | c | cheats d6ea0042b745add5 | goes |
| 54 | game.c:6496 | cheats | 1 | 6186 | c | cheats 441a5b44e7d4f74b | goes |
| 55 | game.c:6505 | cheats | 1 | 6176 | c | cheats 6718f027ab5141b0 | stays |
| 56 | game.c:6522 | cheats | 1 | 6102 | c | cheats b2d81da4cfd49142 | stays |
| 57 | game.c:6536 | cheats | 1 | 6116 | c | cheats c46cf4b578cc3693 | stays |
| 58 | game.c:6544 | cheats | 1 | 6124 | c | cheats 6453c30fc95e0fdd | stays |
| 59 | game.c:6571 | cheats | 1 | 6605 | c | cheats 649365fc51c5ad7e | goes |
| 60 | game.c:6676 | nonsharedkeys | 1 | 6702 | c | nonsharedkeys 544d0fbde62d509a | goes |
| 61 | game.c:6683 | nonsharedkeys | 1 | 6709 | c | nonsharedkeys ee3d04ea9dba4584 | goes |
| 62 | game.c:6696 | nonsharedkeys | 1 | 6722 | c | nonsharedkeys ea9c94528c6489ec | goes |
| 63 | game.c:6740 | nonsharedkeys | 1 | 6755 | c | nonsharedkeys bc544510010ebdcc | stays |
| 64 | game.c:6843 | nonsharedkeys | 1 | 6858 | c | nonsharedkeys 91f9d5b3cd9faf89 | goes |
| 65 | game.c:6916 | nonsharedkeys | 1 | 6933 | c | nonsharedkeys 91f9d5b3cd9faf89 | goes |
| 66 | game.c:6952 | nonsharedkeys | 1 | 6969 | c | nonsharedkeys 8c0e46290e106f42 | goes |
| 67 | game.c:6961 | nonsharedkeys | 1 | 6978 | c | nonsharedkeys e5b24940a814ed35 | stays |
| 68 | game.c:6969 | nonsharedkeys | 1 | 6986, 6990 | b | nonsharedkeys 767fb0a710494f17 | stays |
| 69 | game.c:7036 | nonsharedkeys | 1 | 7059 | c | nonsharedkeys 3fd8c7c79e1cfbc5 | goes |
| 70 | game.c:7070 | nonsharedkeys | 1 | 7092 | c | nonsharedkeys 8cdbcb350b2460b3 | goes |
| 71 | game.c:7071 | nonsharedkeys | 1 | 7093 | c | nonsharedkeys 8cdbcb350b2460b3 | goes |
| 72 | game.c:9398 | domovethings | 1 | 9316 | c | domovethings 0563a077ab20a904 | stays |
| 73 | game.c:9403 | domovethings | 1 | 9321 | c | domovethings 4fe7e16a79cba810 | stays |
| 74 | game.c:9421 | domovethings | 1 | 9339 | c | domovethings b0918ed376b00ac3 | stays |
| 75 | game.c:9426 | domovethings | 1 | 9344 | c | domovethings 6806fd1a5dfc09fa | stays |
| 76 | game.c:10572 | takescreenshot | 1 | 6666 | d | takescreenshot eab3ee92bc68ae86 | stays |
| 77 | menues.c:198 | loadpheader | 1 | 180 | c | loadpheader 2a3d9249c173a975 | goes |
| 78 | menues.c:263 | loadplayer | 1 | 272 | c | loadplayer 0d9cbf226dfe700d | goes |
| 79 | menues.c:284 | loadplayer | 1 | 291 | c | loadplayer eecfde068a63ff05 | stays |
| 80 | menues.c:766 | saveplayer | 1 | 854 | c | saveplayer e90f74b89bb5a611 | stays |
| 81 | sounds.c:279 | loadsound | 1 | 310 | c | loadsound cfce342d6a4f3494 | stays |

The table has 81 rows; the four dead or xDuke calls of kind (d) are rows 14, 15, 16 and 76, and
the two places of kind (e) and the F8 key's second call are not rows: they are in "The change".

**The change.** In the order of the spike's commits; each file builds on its own.

1. `G/game.c:2322` and `2324`: `void FTA(short q,struct player_struct *p)` and
   `    if( ud.fta_on == 1)`, as `RECON: GAME.C:2080` and `2082`. Nothing else of the function
   changes.
2. `G/funct.h:372`: `extern void FTA(short q,struct player_struct *p);`, as `RECON: FUNCT.H:337`.
3. The 80 calls of the table whose Kind is a, c or d (26 and 50 and 4): the comma and the digit
   before the closing parenthesis go. No other character of the line changes: the comment after
   `G/sector.c:2928` stays, and so do the spaces of `G/game.c:7070` and `7071`. The brightness
   conditions of those two lines (`< 40` and `>> 3` where the source has `< 20` and `>> 2`)
   are `FIX_00030`'s and stay a hunk of `game.c`. The calls of kind (d) take the two-argument
   form because the definition has two parameters: the blocks round the three in `G/premap.c`
   (`1576-1591`: the `#ifdef CHECK_XDUKE_REV` block and the two `if` blocks of autoaim) stay for
   M3-18, which removes them, and the call of `takescreenshot` (`G/game.c:10572`) stays for
   M6-12, which brings back the source's F12 key. If M3-18 is merged first, rows 14 to 16 are
   gone and the author skips them.
4. The F8 key, `G/game.c:6965-6970`: line 6969, `FTA(24-ud.fta_on,&ps[myconnectindex],1);`,
   becomes these seven lines, word for word, the source's text (`RECON: GAME.C:6986-6992`),
   with the indentation of the line it replaces (12 spaces for `if`, `else` and the braces,
   16 for the statements). Line 6968, `ud.fta_on = !ud.fta_on;`, stays.

       if(ud.fta_on) FTA(23,&ps[myconnectindex]);
       else
       {
           ud.fta_on = 1;
           FTA(24,&ps[myconnectindex]);
           ud.fta_on = 0;
       }

5. The two calls of `cheats` that the tree has as comments: `G/game.c:6373`,
   `// FTA(22,&ps[myconnectindex],1);`, becomes `FTA(22,&ps[myconnectindex]);`, and `6379`,
   `// FTA(21,&ps[myconnectindex]);`, becomes `FTA(21,&ps[myconnectindex]);`, each with the
   indentation it has (24 spaces), as `RECON: GAME.C:6448` and `6454`. They run when the
   cheat words of those two cases are typed, which no demo does.
6. `tools/check/style-allow.txt`, one row, word for word: `Game/src/game.c brace 838 one-line if
   of RECON: GAME.C:6986`. Why, as AGENTS.md section 2 rule 3 asks: the one-line `if` of step 4
   is the source's text, which section 5 makes `game.c` equal to and section 9 does not
   outrank; `python3 -B tools/check/style.py --check bd4893c` on the spike without the row
   printed `Game/src/game.c brace 838 was 837` and exited 1, with it exits 0. The row allows one
   count in one file and one rule; it holds no simulation state; the issue that converges
   `game.c` takes it out if the line is gone then.
7. `tools/check/converge.json`, by `python3 -B tools/check/converge.py --count` (it rewrites the
   file; run it once): `actors.c` 17 to 14, `gamedef.c` 6 to 5, `player.c` 65 to 58, `sector.c`
   39 to 14; `premap.c` 61 and `global.c` 37 stay (the counts of the tree M3-27 leaves; on the
   drafting agent's base they were 18 to 15 and 40 to 15, the same hunks).
8. `tests/corpus-status.txt`: `own/holster 61` becomes `own/holster equal`. The pull request
   shows `python3 -B tools/trace/status.py --improved BASE`, BASE the commit that merged M3-27:
   exit 0, the one better line being `own/holster`.
9. No comment is added to any line: the lines are the source's text and this text holds the
   citations. No other file changes; `tools/check/allowlist/` stays as it is.

What each compared file's counts do, measured on the spike with `converge.py FILE` (hashes
before and after): `actors.c`: the three hunks `d6228c3eeebfa64d`,
`88056374d7cc1984`, `a185ca67fa97e407` go. `gamedef.c` 6 to 5: `80522778489f1631` goes.
`player.c` 65 to 58: nine hunks go and two come: `a79d73126f0562d0` (the `%ld` of `KILLED BY
PLAYER`) becomes `7d2f2086109e67ac` and `184142f7cfe1ffc6` (the `else if(screenpeek ==
p->frag_ps)` of `FIX_00076`) becomes `837f9aa7d396d527`: both stay, smaller, and are M3-15's.
`sector.c`: 25 hunks go and no new one comes. `premap.c` 61 to 61: `f6a069c4f9c2ccdf`
becomes `81c7a181376d9647`, the two autoaim blocks of `enterlevel` with their calls in the two
argument form, and M3-18 owns it. `global.c` 37 stays. In the copy of the tool (`game.c`,
`menues.c` and `sounds.c` are no row of `converge.txt`): `game.c` 371 to 353, `menues.c` 168 to
166, `sounds.c` 22 to 22 (the hunk of `loadsound` keeps its `%ld`). The command names no count:
`converge.py --check` holds the committed counts to the computed ones, and `--count` is run
once, so a pull request that merges first and moves a count leaves the command as it is.

**The warnings.** `baseline.py --print`, `bd4893c` against the spike: `game.c` 338 before, 337
after (the call `FTA(24-ud.fta_on,...)`, an `int` for a `short`, is gone); every other file is
as before; total 1899 to 1898. `baseline.py --check bd4893c` exit 0. `nonsharedkeys` goes from
479 to 485 lines (the F8 block); no function becomes longer than 70 lines that was not already,
and the long functions of the list are the same 11. The new lines are the source's text.

**The proof** (AGENTS.md section 5, a fix toward vanilla). For the two calls `own/holster`
reaches, `G/sector.c:2813` and `2819` (rows 35 and 36, `FTA(73,p)` and `FTA(74,p)` of
`cheatkeys`), the proof is a corpus line that diverges before the change and matches after:
`python3 -B tools/trace/port.py own/holster` prints `first divergence at tic 61: ps differ` and
exits 1 on the spike of M3-27, `identical: 260 tics` and exits 0 on the spike of this issue,
and the committed trace is the EXE's with the messages off. For every other call no corpus line
reaches it with the messages off (the first paragraph of "What the tree has"), so the proof is
the `RECON:` lines of the table, which the reviewer reads call by call: `git diff -U0 bd4893c
-- Game/src` has 85 removed lines that name `FTA` and 86 added; after the comma and the digit
before the parenthesis are taken out of the removed ones, 80 equal an added line, and the 5
left are the definition, the declaration, the two comments of `cheats` and the F8 line (the
drafting agent's own script, not committed; the reviewer can pair them by hand with
`git diff -U0 bd4893c -- Game/src | grep FTA`).

**Measured by the drafting agent**, 2026-12-20, `nice -n 19`, GCC 16.2.1 and Clang 23.1.7,
with the game files, other agents running. The spike is 13 local commits on the spike of M3-27
(`bd4893c` and its one commit), never pushed: ten of the first round's commits carried over
(the definition and the declaration, one per file after them, and the commit that takes out the
temporary macro that let each file build alone), then `converge.json` by `--count`, the allowance
row and the status line. `sh tools/check/fetch_refs.sh` exit 0.

- The spike of M3-27 alone, the same command: exit 1 in 4 seconds, after the build and
  `converge.py: the counts of tools/check/converge.json hold`, at the comparison of the body
  of `FTA` (no output: `[ ... ]` is false). The five parts run one by one on that tree
  (`acc325_parts.sh` of the drafting agent: the comparison of `FTA`, of the F8 block, the two
  counts, and `converge.py`) fail in four: `FTA` text, F8 text, cheats (0 of 3), stores (0 of
  4); `python3 -B tools/trace/port.py own/holster` on it: exit 1, `first divergence at tic 61:
  ps differ`, in 2 seconds.
- The spike of this issue, the command: exit 0 in 174 seconds, `100% tests passed out of 173`
  with GCC (the whole command also in 198 seconds on the first run, before M3-27's
  docstrings were reworded; the same 173). `identical: 260 tics` for `own/holster`.
- Clang (`cmake -B build-clang -S . -DCMAKE_C_COMPILER=clang`, then the label run): exit 0 in
  118 seconds, `100% tests passed out of 173`.
- `status.py --improved spike-327`: exit 0 (the commit of M3-27 is the base; the corpus status is
  `own/holster equal`); `status.py --check` exit 0; `converge.py --check` exit 0.
- `style.py --check bd4893c` exit 0 (exit 1 without the row of step 6); `baseline.py --check
  bd4893c` exit 0; `licences.py` exit 0 (374 files); `layers.py` exit 0 (113 files).
- `covered.py --reached` with the lines of "What the corpus runs": exit 1 in 360 seconds, the
  six lines run and the other 72 not, as there; `own/holster: identical: 260 tics` in the
  plays it made.
- `git diff --shortstat spike-327 spike-325b`: 12 files, 98 lines added, 91 removed.
- Frames: not run in this round. The first round ran `selfframes.py 1.5/demo1`, `demo2` and
  `demo3` with GCC on a spike with the same calls on another base: identical (901, 1311 and 1078
  frames); no drawing code changes here.

**Breaks**, each alone on the spike's head, with the whole command run and the part that stops
first (exit status and seconds as the drafting agent saw them):

- `FTA` given `int mode` in the definition and the declaration, `|| mode` in the body, and `,0`
  back on one call (`G/actors.c:413`): the build, exit 2 in 1 second, `too few arguments to
  function 'FTA'; expected 3, have 2` at `G/actors.c:5821` and `6439`.
- `,0` back on one call alone: the build, exit 2 in 1 second, `too many arguments to function
  'FTA'; expected 2, have 3` at `G/actors.c:413`.
- `int mode = 0;` and `|| mode` put back inside `FTA` with two parameters (it compiles): the
  comparison of the body of `FTA` with `RECON: GAME.C`, exit 1 in 2 seconds, after `converge.py`
  said the counts hold.
- The F8 key as the tree had it (`FTA(24-ud.fta_on,&ps[myconnectindex]);`): the comparison of the
  F8 block, exit 1 in 3 seconds; the count of the stores of `ud.fta_on` (2, not 4) fails as well.
- Braces round `FTA(23,...)` (the form of the first round): the comparison of the F8 block,
  exit 1 in 3 seconds, and only it.
- A call of kind (c) in a compared file shown with the messages off: `FTA(73,p);`
  (`G/sector.c:2813`) in a block that stores 1 in `ud.fta_on` before it and the old value
  after: `converge.py --check`, exit 1 in 2 seconds, `Game/src/sector.c: 17 not allowed,
  committed 15`.
- The same block round a new `FTA(122,&ps[myconnectindex]);` at the start of `domovethings`
  (`G/game.c`), a file the tool does not compare: the count of the stores of `ud.fta_on` (5, not
  4), exit 1 in 3 seconds.
- The same block round the call of `G/sounds.c`: the same part, exit 1 in 2 seconds.
- `// FTA(22,&ps[myconnectindex]);` back as a comment: the count of the cheat lines (2, not 3),
  exit 1 in 3 seconds.
- The status line `own/holster 61` back (the port equal): `status.py --check` passes, `ctest -R
  '^trace_own/holster$'` fails, exit 8 in 2 seconds.
- Not caught: one quote number of `G/menues.c:198` changed from 114 to 115: the whole command, exit
  0 in 181 seconds.

**Tested by the acceptance command**, each singly: that no live call of the tree has a third
argument and that `FTA` is declared and defined with two parameters (the build: C refuses a call
with another number of arguments, in every file the build compiles); that the compared files
have the counts the tool computes and the committed ones hold them (`converge.py --check`); that
the body of `FTA` is the source's, character for character; that the F8 block is the source's
text, white space apart; that the two cheat calls are live; that `ud.fta_on` is stored in the
four places the source stores it (the default and the three of the F8 key), so that no call
shows a message with the messages off by setting the switch round it; that the port plays
`own/holster` as the EXE does, which the base port does not (tic 61); that the recording the
port makes of that script plays the same on the EXE with the messages off (the round trip,
which exits 1 before this change: M3-27, step 12; the coordinator added the part and the
drafting agent did not run it); that the status file is honest and the corpus plays as before
(`status.py --check` and ctest).

**Not tested by it**: a call of the three files the tool does not compare whose text is wrong
in any other way (the drafting agent changed the quote number of `G/menues.c:198` from 114 to
115: the command exits 0); `FTA` called with a wrong first or second argument anywhere; a
message made by writing `p->fta` or `p->ftq` directly; the call under `#ifdef CHECK_XDUKE_REV`
(`G/premap.c:1578`: with the third argument back it still builds, and every part passes); the
two calls of kind (e) and the F8 key itself, which no demo reaches, and the 43 calls of kind
(c) the corpus does not run: their proof is the `RECON:` lines; `style.py` (the row of step 6
is not tested: without it `style.py --check` exits 1, and the command does not run it);
`selfframes.py` and the frame tests (no drawing code changes; the drafting agent did not run
them in this round).

**Not here**: the autoaim blocks of `enterlevel` and their `if` conditions (M3-18); the F12
key and `takescreenshot` (M6-12); the brightness keys (`FIX_00030`, `G/game.c:7057-7071`), the
cheat words of `cheats` that the tree has in another order than the source (hunks `cheats` of
the copy: `case 19`, `case 11`, `case 9` and `case 23` stand where the source has other cases),
and the `else if(screenpeek == p->frag_ps)` of `FIX_00076` (`G/player.c:2582` and `2596`):
they are M3-19, M5-11 and M3-15. The CON `fta_on` user definition of `RECON: GAMEDEF.C:927`,
`1405`, `1409` (the tree has none). `docs/evidence/1a-departures.md:178` lists `FTA(q,p,mode)`
among the renamed names; the file stays as it is, a record of its commit.

**Decided by the coordinator**: the F8 key takes the source's text, one-line `if` included
(`RECON: GAME.C:6986`), because `game.c` is a simulation file and AGENTS.md section 5 puts the
source's text before section 9; the one row of `style-allow.txt` (step 6) allows the one
count. The corpus line is M3-27, merged first, so that this fix is shown by a line that
diverges before it and matches after (AGENTS.md sections 5 and 13); the `RECON:` lines stay the
proof only for the calls no line reaches. The command names no count of `converge.json`,
because other pull requests move them. `docs/evidence/1a-departures.md` stays as it is.

**Measured by the coordinator** on the tree M3-27 leaves, 2026-12-20: the head `9931328` of
pull request 237 (M3-27, under review), which holds `master` at `2f06aad`, and on it the
spike's thirteen commits carried over without a conflict, `converge.json` made again by
`--count`. GCC 16.2.1, Clang 23.1.7, MinGW-w64 GCC 16.2.0 with Wine 11.23, `nice -n 19`, other
agents running. Everything above is the drafting agent's, on `bd4893c` and its two spikes,
but for the lines this paragraph names; the coordinator read again `RECON: GAME.C:2080-2082`,
`6985-6991`, `7176` and `CONFIG.C:624` and `732`, and not the 81 rows.

- Before, on `9931328`: the command exits 1 in 36 seconds, after the build, the fetch and
  `converge.py --check`, at the comparison of the body of `FTA`.
- With the change: exit 0 twice, in 255 and 239 seconds, `100% tests passed out of 174`,
  `identical: 260 tics` from the round trip; `git status` clean and `TMPDIR` empty after each.
- `converge.py --count` gives `actors.c` 17 to 14, `gamedef.c` 6 to 5, `player.c` 65 to 58,
  `sector.c` 39 to 14, as step 7 now says. Rows 2 and 3 of the table are `G/actors.c:5822` and
  `6440` there; M3-27 changes no C file, so every other line number of the table is the
  drafting agent's unless pull requests 226 or 231 moved it: the author finds each call by its
  text.
- `style.py --check 9931328` exits 0 with the row of step 6 and, without it, exits 1 with
  `Game/src/game.c brace 838 was 837`: the row's count stands. `baseline.py --check 9931328`
  exit 0 (`game.c` 338 to 337, total 1899 to 1898); `licences.py` (377 files) and `layers.py`
  (114 files) exit 0; `status.py --improved 9931328` exits 0 and prints nothing.
- The other build directories, `ctest -L "retail|replay|own|unit" -j8`, each exit 0:
  `build-clang` 174 of 174 in 155 seconds, `build-uchar` 174 of 174 in 200 seconds,
  `build-mingw` under Wine 166 of 166 in 224 seconds. The command does not run them; the
  author runs each once and shows it (`docs/backlog/SKEPTIC.md`, step 4, has the recipes).
- `git diff --shortstat` of the change: 12 files, 98 lines added, 91 removed, as on the
  drafting agent's base.
- The breaks were not run again on this tree. The counts "Breaks" names for `sector.c` (17
  not allowed, committed 15) are those of the drafting agent's base, where the file had one
  hunk more; the author and the review say the ones they see.
- The Traces line says "may change" since this paragraph: the trace the port writes of
  `own/holster` is not the one it wrote before, which is the fix, and row 3 of the table of
  `docs/backlog/SKEPTIC.md` is about every trace the port writes.

**Started on the `master` that has pull request 237** (merged as `ff0a15c`), 2026-12-20. That
tree differs from `9931328` in `docs/` alone (`git diff --stat 9931328 ff0a15c` names no file
outside it): what "Measured by the coordinator" says holds on it. With this issue merged,
lines 2 and 3 of `tests/demos/holster.txt` are true of the port as well.

**Settled after the author's report, before its review** (pull request 239 on the head
`5da3822`), 2026-12-20:

- The diff of the pull request is the coordinator's trial, byte for byte apart from the
  `index` lines (`git diff 50294ad 5da3822` held against the trial's patch): "Measured by the
  coordinator" was measured on this code.
- "Breaks", the call of `G/sector.c:2813` shown with the messages off: on this base the tool
  says `Game/src/sector.c: 16 not allowed, committed 14` (the author's run), where the
  bullet has 17 and 15.
- "74 equal the source's call ... white space apart" speaks of the call. Row 43
  (`G/sector.c:2928`) keeps the tree's comment `// secret place found` after it: no step takes
  a comment out, and `converge.py` compares none.

**Seen by its review** (pull request 239 on the head `5da3822`, accepted and merged as
`3d62ae2`), 2026-12-20: nothing against the change. The command by the coordinator on `master`
at `3d62ae2`: exit 0 once, in 273 seconds, with `converge.py: the counts of
tools/check/converge.json hold`, `identical: 260 tics` of `port.py` and of the round trip and
`100% tests passed out of 174`; `git status` clean and `TMPDIR` empty after it.

- 22 breaks, none survives: the ten of "Breaks" and twelve for the things under "Tested by
  the acceptance command". Each of the 81 rows was held against its `RECON:` line by a script
  of the review, with the preprocessor block the line lies in.
- The 126 other traces the port writes are the same bytes on the base and on the head; that
  of `own/holster` differs on 161 lines, tics 61 to 221, in the column `ps` alone, and the
  head's is the committed file, which `regen.sh --check --only own/holster` finds identical
  to the EXE's. `status.py --improved` against `50294ad` and against `ff0a15c`: exit 0.
- `build-clang` and `build-uchar` 174 of 174, `build-mingw` under Wine 166 of 166.
- "Measured by the drafting agent" has "stores (0 of 4)" for the base: the count there is 2,
  as "Breaks" says.
- "Breaks", the block round a call: the count of stores is 5 for a block on one line and 6
  for one on several; the part fails either way.
- "Tested by the acceptance command", the stores of `ud.fta_on`: the count looks for
  `ud.fta_on =`. A store written `ud.fta_on |= 1;` and `ud.fta_on &= 0;` round a call leaves
  it at 4 (read on the text by the review, not built): that no call sets the switch round
  itself in that spelling is not tested by the command.
- "The warnings", "the long functions of the list are the same 11": `baseline.py --print`
  lists 123 long functions on the base and on the head, the same but for `nonsharedkeys`,
  479 lines and then 485; which 11 the sentence means is not said.
- Step 8 asks for `--improved` against the commit that merged M3-27; the pull request shows
  it against `50294ad`, which differs from `ff0a15c` in `docs/` alone.
- Not checked by the review: the 74 changed lines no play reaches, at run time (read against
  the source); the base in the three other build directories; the corpus lines of 1.4 and
  1.3D, which no tool plays in the port.

## M3-26 A CON file that is not found

- Kind: fix
- Depends: M3-17
- Traces: unchanged: the new lines run only on a missing CON file, which no corpus line has
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -R "^con_not_found$" --no-tests=error --output-on-failure && python3 -B tools/check/converge.py --check && python3 -B tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own|unit" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: where the 1.5 EXE loses control because a CON file is not found, the port stops, by
named code, after the line the EXE prints last. Today the port reads outside an array there.
The EXE's own outcome cannot be reproduced on 64 bits: it reads the rest of the group file
over the memory after the CON text, its stack among it. This text replaces the stub, which
was written from a review's reading and was not run. The drafting agent read the layout and
ran the three EXEs; what it did not reach is under "Not here".

**What the tree has** (the drafting agent, `bd4893c`, GCC):

- `Game/src/gamedef.c` 717-718 (the `include` of `parsecommand`) and 1479-1480 (`loadefs`)
  test `fp == 0`, as `RECON: GAMEDEF.C:5586-5587` and `8836-8837` do. The drafting agent
  read the preprocessor blocks of both files with a script: those lines lie in none.
- `Engine/src/filesystem.c` 321 returns -1 from `kopen4load` for a file it does not find.
  `kfilelength` (423-425) and `kread` (330-332) then take `&openFiles[-1]` and read its
  `used`. An address-sanitizer build of the same commit (`-fsanitize=address`, in a
  directory of the drafting agent) stops at the first call of both rows with
  `global-buffer-overflow`, READ of size 4, 4 bytes before `openFiles`, in `kfilelength`
  (`filesystem.c:425`), called from `loadefs` (`gamedef.c:1494`) or from `parsecommand`
  (`gamedef.c:725`).
- In the release build `nm` puts `openFiles` at 0x956260 behind `lzwbuf1` (0x956248, 8
  bytes): the four bytes read are padding, 0. The port prints `Invalide handle.
  Unrecoverable error.`, reads a key with `getchar()`, and exits 0 on end of input. Run with
  standard input on `/dev/null`: exit 0; with a pipe held open, as the test below has it: it
  waits until killed. That the bytes are 0 is the linker's choice (AGENTS.md section 4,
  priority 4), not the code's.
- The include row prints `Compiling:` but not `Including:` (`kfilelength` runs before the
  `printf` at `gamedef.c:727`); the EXE prints both.

**What the original does.**

- The source. `RECON: GAMEDEF.C:5586-5608` (include) and `8836-8874` (`loadefs`) are the
  lines above. The group-file code has no `RECON:` source (it is `CACHE1D.OBJ`); Ken's
  `KEN: SRC/CACHE1D.C:307-356` (`kopen4load`), `359-383` (`kread`), `407-415`
  (`kfilelength`) and `417-422` (`kclose`) are the text the EXE's four routines follow, read
  against the disassembly by the drafting agent. `kopen4load` ends in `return(-1)` (line 356),
  `kclose` returns at once for a negative handle (line 419), `kfilelength` and `kread` do
  not look at the handle: `groupnum = filegrp[handle]` (lines 364 and 411).
- EXE 1.5, the drafting agent's reading. 0x804e4 is `kopen4load`; it ends with
  `mov eax,0xffffffff` at 0x80599. `loadefs` calls it at 0x3b1ea and tests `test eax,eax;
  jne` at 0x3b1f1; the include does so at 0x39f49 and 0x39f50: -1 is not 0, so both go on to
  the compile path. 0x8079a is `kfilelength`: `mov dl,byte [eax+0x2ab2a4]` (0x8079f),
  `mov ebx,[eax+0xd8a55]` (0x807bf), `mov eax,[edx*4+0x2ab294]` (0x807c5), then the
  difference of two words of that array. 0x80616 is `kread`: the same three reads (0x80626,
  0x80632, 0x80669), `filepos[]` at 0x80676, a compare with `groupfilpos[]` (0x80684),
  `lseek` at 0xab45b (called at 0x806a4), the minimum at 0x806d8, `read` at 0xab866 (called
  at 0x806ea), whose `int 21h` with function 0x3f is at 0xab8ab or 0xab8e3 with the count in
  `ecx`. 0x807db is `kclose`: `test eax,eax; jl` (0x807de) returns for -1.
- What lies before each array in the 1.5 EXE, read in guest memory at tic 0 of a demo
  (peeks of the drafting agent) and in the code:

| array | address | what lies before it | the value at -1 | constant or state |
|---|---|---|---|---|
| `filegrp[64]` (bytes) | 0x2ab2a4 | `gfileoffs[4]`, 0x2ab294 | byte 0x2ab2a3, the top byte of `gfileoffs[3]` | 0, constant: the pointer is 0 while fewer than four group files are open |
| `filehan[64]` | 0xd8a55 | `groupfil[4]`, 0xd8a45 | `groupfil[3]` | -1, constant (initialised data) while fewer than four group files are open |
| `filepos[64]` | 0x2ab304 | `groupfilpos[4]`, 0x2ab2f4 | `groupfilpos[3]` | 0, constant (BSS) while fewer than four group files are open |
| `gfileoffs[0][]` | its `kmalloc` block | the length word of the Watcom heap block, `H` | `H` | constant of the GRP: 0x729 (1833) for 456 files, 0xd for 1 file; both are 4 times (files+1) plus 5 |

  Nothing written by game code lies before these arrays in 1.5: the same value each time.
- Step by step, 1.5, with `H` = 1833 (the real GRP, 456 files, 44,356,548 bytes).
  `kfilelength(-1)` is `gfileoffs[0][0] - gfileoffs[0][-1]` = -1833. In `loadefs` that is
  `fs`: `last_used_size` -1833 and, at 0x3b25d, `textptr[fs-2] = 0` 1835 bytes before
  `mymembuf`. In the include it is `j`: the zero lands 1833 bytes before `textptr`.
  `kread(-1,textptr,-1833)`: `i = gfileoffs[0][-1] + filepos[-1]` = 1833 differs from
  `groupfilpos[0]`, so `lseek(groupfil[0], 1833 + 16*457 = 9145)`; the length stays -1833
  (as an unsigned count 4 GB less 1833); DOS reads to the end of the group file into
  `textptr`: 44,347,403 bytes = 44,356,548 - 9,145. The stack of the guest lies about
  2.2 MB above `textptr` (ESP 0x50c070, `textptr` 0x2e3734 in the run below) and is
  overwritten; `kread` returns by it.
- What the player sees, the drafting agent's runs under QEMU (the boot floppy of
  `tools/oracle/mkboot.sh`, DOS/4GW 1.97 as the guest prints it):
  the last line is `Including: 'NOSUCH.CON'.` (or `Compiling: 'GAME.CON'.`), then nothing
  for minutes: the read is 44 MB, done in chunks (a register sample showed counts of
  0x2000). At 760 seconds the guest was still running: three samples of EIP, 0x2e088c3a,
  0x2e20425e and 0x2e354146, all above the 32 MB of the guest, `eax` 0x2a4b00b = 44,347,403
  each time. On a GRP of 3,000,032
  bytes with one file of zeros the read ends in seconds and the screen shows `DOS/4GW
  Professional error (2001): exception 06h (invalid opcode) at 180:00000013`, `eax` 0x2dc6b3
  = 3,000,032 - 45, the stack zeros; the exit status is above 1 and below 255 (the batch
  file tested `ERRORLEVEL` 1, 2 and 255).

**The ways a player asks for a CON file that is not there**, 1.5 first. Rows 1, 3, 5 and 6
reach the open; the table gives what the EXE does.

| row | how | what stops it before the open, or the open's result | EXE 1.5 under QEMU |
|---|---|---|---|
| 1 | GAME.CON not in the directory, in the GRP | `loadefs` asks first (`RECON: GAMEDEF.C:8818-8832`, M3-24) | answered `n`: compiles from the GRP and plays (64 s, a stop at `domovethings`) |
| 2 | `/xNAME`, NAME not in the directory | `SafeFileExists(c)` (`RECON: GAME.C:7223`) looks in the directory only: `/xGAME.CON` with GAME.CON only in the GRP is refused too | `Could not find con file`, exit status 255 (1.5 and 1.4); 1.3D prints the same and its status is 0 |
| 3 | GAME.CON in neither: DUKE3D.GRP (the one group file `main` opens, `RECON: GAME.C:8222`) lacks it, or is absent | the question of row 1, then the open: -1 | `Compiling: 'GAME.CON'.`, then the exception above (GRP of 3 MB); not run on the real GRP |
| 4 | `include` found in the directory or in the GRP | none | `Including:`, fine (every run above) |
| 5 | `include` of a file in neither, the includer from the directory (`/x`, or GAME.CON beside the EXE) | the open: -1 | `Including: 'NOSUCH.CON'.`, then the long read; the GRP of 3 MB: the exception |
| 6 | the same, the includer from the GRP | the open: -1 (a custom GRP: the real one holds all it includes) | the same as row 5 on 1.5 (constants); not run on 1.5 |

  `loadfromgrouponly` is 1 only after an answer `y` to a question of `loadefs` (`RECON:
  GAMEDEF.C:8913`, `8947`; M3-24): the open then looks in group 0 alone (`k = 0`, `KEN: SRC/
  CACHE1D.C:333`) and the read is the same. Not run.

**Where 1.4 and 1.3D differ** (the drafting agent, runs below; nothing of this is changed here).

- 1.4: the same engine code, other addresses: `kopen4load` 0x7f374, `kfilelength` 0x7f62a,
  `filegrp` 0x29d8c0, `filepos` 0x29d900 directly behind it, `gfileoffs` 0x29da00, `filehan`
  0xd8a9d, `groupfil` 0xd8a8d. `filegrp[-1]` is padding (0), `filehan[-1]` is -1 and `H` is
  the same, but `filepos[-1]` is the four bytes `filegrp[60..63]`, which are state: slot 63 is
  the first handle `kopen4load` hands out, and `filegrp[h]` is set at an open and never
  cleared. With the includer from the directory `filegrp[63]` is 255, `filepos[-1]` is
  0xff000000, `i` is `H` plus that, the `lseek` goes past the end and `read` returns 0
  (0x7f57f, `eax` 0): nothing is written, the include parses what the last include left at
  `textptr`, and the run printed 118 (stub GRP) warnings of duplicate definitions, `Too many
  warnings or errors` and the question `INTERNAL DEFAULTS (y/N)?`. With the includer from
  the GRP, `filegrp[63]` is 0, `filepos[-1]` 0 and the read is the 1.5 one (3,000,003 bytes,
  the same exception). The two runs differ in nothing but where GAME.CON was opened from.
- 1.3D: the older engine with one group file. `kfilelength` (0x76a23) takes `filepos[-1]`, the
  dword at 0x252a7c, which holds three bytes of game state (0x5f7a3 and 0x5f7a9 store the
  first two; 25 operands in the code name 0x252a7e); it is 0x200 at tic 0 of a demo and the
  include's read starts there. As it is not negative the length
  is `fileoffs[g+1] - fileoffs[g]` with `g` = `groupfil` (0xc7d55) = 5, the DOS handle of
  the GRP: entry 5, the size of DEFS.CON in this GRP, 28,893. `kread` (0x768d5) reads that
  entry from byte 0x200 for 28,381 bytes and adds them to `filepos[-1]`, which becomes
  0x70dd (read after the run): game state is overwritten. The run printed 172 warnings of
  duplicate definitions, `Too many warnings or errors` and the same question.

**The change** (the spike, two local commits on `bd4893c`, `c474986` and `4902c1b`, never
pushed):

- `Engine/src/filesystem.c`, before `kread`: a constant `KOPEN_NOT_FOUND` (-1) and
  `con_not_found_stop()`, which calls `Error(EXIT_FAILURE, "A CON file was not found. The
  DOS game reads the wrong bytes from here on; this port stops.\n")`. The comment above
  them, word for word: "EXE 1.5 0x804e4 (kopen4load) gives -1 for a file it does not
  find, and loadefs (0x3b1f1) and the include of parsecommand (0x39f50) test the handle
  against 0. kfilelength (0x8079a) and kread (0x80616) then index filegrp[], filehan[] and
  filepos[] at -1, which read other variables, and kread reads the rest of the group file
  over the CON text and the memory after it. The EXE does not end in a state this port can
  model: it stops here."
- `kread`: first statement, `if (handle == KOPEN_NOT_FOUND){ con_not_found_stop(); }`.
- `kfilelength`: first statement, `if (handle == KOPEN_NOT_FOUND){ return 0; }`, with the
  comment, word for word: "EXE 1.5 0x8079a gives a value that no later line of this port
  reads: kread stops first." The stop is in `kread` and not here so that the include prints
  `Including:` before it, as the EXE does.
- `kclose` already returns for -1 (line 447): unchanged. `gamedef.c` stays equal to the
  source (`converge.py` still prints `6 not allowed` for it); `converge.json` and the
  allowlists do not change.
- `tests/unit/test_con_not_found.py` and its `add_test` (label `unit`), after
  `version_port`: a GRP of one file of 3,000,000 zeros (a sparse file, no game data), three
  CON files the test writes, `/y1.5`, SDL's dummy drivers, a held-open standard input, a kill
  after 5 seconds. Row 1: no GAME.CON: status 1 and `Compiling: 'GAME.CON'.` directly
  followed by the stop message. Row 2: `/xTEST.CON` (`include NOSUCH.CON`): status 1 and
  `Compiling: 'TEST.CON'.`, `Including: 'NOSUCH.CON'.`, the stop message, in that order.
  Row 3: `/xCTRL.CON` includes a file that is there (one unknown word): `Including:
  'INC.CON'.`, `ERROR in CON(CTRL.CON)`, no stop message. All three: no `Invalide handle`.
- Where it meets the others. M3-24 changes `loadefs` in `gamedef.c`; the stop is behind it,
  in `kread`, and does not move. M3-24's `copydefaultcons` also passes -1 to `kfilelength`
  and `kread` when a default is missing (`gamedef.c:1451`, `1465`, `1467`): it reaches this
  stop too; the EXE there (`kopen4load(...,1)`, group 0 alone) was not run. M3-20 compares
  `Engine/src/engine.c`; `converge.txt` has no row for `filesystem.c`, so nothing meets.

**The proof** (AGENTS.md section 5, a fix toward vanilla). No corpus demo reaches a missing
CON file. For 1.5 the proof is the `RECON:` lines above for the test of 0, and, for the
group-file code that has no source, the EXE addresses with their meaning in words and the
runs below; the pull request shows those routines and no more of the EXE.

**Measured by the drafting agent**, 2026-12-20, a tree of `bd4893c` and the two local
commits, GCC 16.2.1, the EXEs under QEMU of `tools/oracle` (the guest's `ERRORLEVEL` was
tested by a batch file the runner appends; guest memory read through the gdb stub). The
seconds are the runner's, from QEMU's start to its last sample:

- 1.5, a demo played as a baseline: a stop at `domovethings` after 41 s.
- 1.5, row 5 on the real GRP and GAME.CON with an include at its end: 760 s without an end
  (above); at 121 s still reading.
- 1.5, row 5, GRP of 3 MB: 101 s, exception 06h. Row 3, the same GRP, key `n` sent at 40 s:
  237 s, the same exception, `Missing external con file(s).` and `COPY INTERNAL DEFAULTS
  TO DIRECTORY(Y/n)?` before `Compiling: 'GAME.CON'.`.
- 1.5, the test's own TEST.CON (`include NOSUCH.CON`, `/xTEST.CON`) on the 3 MB GRP: 174 s;
  `Compiling: 'TEST.CON'.`, `Including: 'NOSUCH.CON'.`, then exception 06h at
  180:00000013 with `eax` 0x2dc6b3: the two lines the test holds, in that order.
- 1.5, row 1: 64 s, plays. Row 2: 6 s, status 255; `/xGAME.CON` with the file only in the
  GRP: 6 s, `Could not find con file`, status 255.
- 1.5 with a GRP of one file of 1 byte (`stub1`, 33 bytes) and GAME.CON removed: `Compiling:
  'GAME.CON'.` and `Code Size:0 bytes(0 labels).`: the read returned 0 bytes past the end
  of the file (position 45 of 33 bytes), an empty script. The GRP's size moves the outcome:
  the bytes read are the size less 9,145 on the real GRP and less 45 here, as the two
  `eax` values above say.
- 1.4: `kfilelength(-1)` returned 0xfffffff3 (-13) for the 3 MB GRP (a stop at 0x7f66a); the
  read returned 0 (0x7f57f) for the includer from the directory, on the 3 MB and on the real
  GRP (54 s); 3,000,003 bytes and exception 06h for the includer from the GRP. 1.4 `/x` of a
  missing file: 255.
- 1.3D: the real GRP, the include at the end of GAME.CON: 150 s, 172 warnings, the question
  `INTERNAL DEFAULTS (y/N)?`; `/x` of a missing file: status 0.
- The port: `build/duke3d` of `bd4893c` with the stub GRP and `/y1.5`: row 1 and row 2 print
  `Invalide handle. Unrecoverable error.` and exit 0 on `/dev/null`; the test on the commit
  with the test alone: exit 8 in 7 s, `assert status == 1, status`, `AssertionError: -9`.
- The command on `c474986` (the test alone): exit 8 in 7 seconds. On `4902c1b`: exit 0 in
  231 seconds: `con_not_found` 2.6 s, `converge.py: the counts of
  tools/check/converge.json hold`, `100% tests passed out of 172`. `baseline.py --check
  bd4893c`: `not worse`, exit 0; `style.py --check bd4893c` exit 0; `licences.py`: no finding
  in 372 files.

**Tested by the acceptance command**, each broken once by the drafting agent on the spike
(`ctest -R '^con_not_found$'`, exit 8 each):

- The stop taken out of `kread`: row 1, `assert status == 1`, status -9 (the port waits in
  `getchar`).
- The stop in `kfilelength` and `return 0` out of it: row 1 passes, row 2 fails: `Including:
  'NOSUCH.CON'.` is not printed.
- `EXIT_SUCCESS` in the stop: row 1, status 0.
- The stop on every handle from -1 up: row 2 fails at `Including:` (the stop comes at the
  read of TEST.CON).
- A word of the message changed: row 1, the `Compiling:` line followed by the stop.
- The stop also on a read of 10 bytes (the found include of row 3): row 3, `ERROR in
  CON(CTRL.CON)` missing; rows 1 and 2 pass.
- The corpus: it needs the retail files and is the part that says traces are unchanged.

**Not tested by it:**

- That the EXE does the same: the test holds the lines before the stop on a stub GRP, and
  the EXE lines on the same stub are in "Measured"; no test runs the EXE.
- The text of the message beyond its one fixed string; the exit status 1 is the project's
  choice (see the questions), not the EXE's.
- `Game/src/game.c` and 1.4 and 1.3D: below.

**Not here:**

- 1.4 with the includer from the directory, and 1.3D: the EXE goes on there (reads 0 bytes,
  parses what lies at `textptr`; reads entry 5 and changes three game bytes). The stop is
  wrong for them as the port's reads are today; a model needs, for 1.4, a copy of
  `filegrp[60..63]` set at each open and kept after the close, `H` as 4 times (files+1) plus
  5, and the leftover text in the buffer; for 1.3D the three bytes at 0x252a7c, not named.
  AGENTS.md section 5 asks for a version branch only after the file has converged; the
  question is below.
- The 1.5 read smaller than the 2.2 MB between `textptr` and the stack: no run (a GRP that
  small holds no game).
- `/x` and its status: 255 in the EXE (1.4 and 1.5), 0 in 1.3D and in the port
  (`Game/src/game.c:7245-7246`, `Error(EXIT_SUCCESS`). Reported, not changed.
- The question and the copy of the defaults (M3-24); the answer `y` and a second `loadefs`.
- Rows 3 and 6 on the real GRP and 1.5 row 6; the 4-group case (`/g` three times).

**Not started: the owner decides.** By the coordinator, 2026-12-20. Everything above is the
drafting agent's, on `bd4893c`, its two local commits and its runs of the three EXEs. The
coordinator read again `RECON: GAMEDEF.C:5586-5587` and `8836-8837`, the tree's lines of
`gamedef.c` and `filesystem.c` named under "What the tree has", and in the 1.5 EXE 0x80599,
0x3b1ea to 0x3b1f1, 0x39f49 to 0x39f50, 0x8079f (a `mov dl`, corrected above) and 0x807de:
they hold. The runs under the emulator and the tables were not made again.

1. May the port stop, with a message of its own and the status 1, where the 1.5 EXE loses
   control? The EXE's end depends on the size of the group file and is an exception of the
   DOS extender or a read of minutes over its own stack: no state a 64-bit port can hold.
   AGENTS.md section 2 rule 2 forbids changing what the original does, and section 4
   priority 4 asks for named code where the original has a bug: neither says what the port
   does where the original has no end to copy. The coordinator's reading for the owner: yes,
   stop, as the draft has it: the lines the EXE prints before it loses control are kept, the
   stop is named code with the EXE addresses, and the alternative, the same lines and then a
   wait without end, shows the player less.
2. For 1.4 and 1.3D the EXE goes on (rows of "Where 1.4 and 1.3D differ"): one issue each in
   M4 and M8, as run-time branches in `filesystem.c`, or none? Until the answer the stop
   would hold for the three versions, which is wrong for those two, and the issue says so.
3. The status of `/x` with a file that is not there (255 in the 1.4 and 1.5 EXEs, 0 in 1.3D
   and in the port): an issue of one line of its own?

No author starts before the answer to 1. Before one does, the text is measured again on the
`master` of that day (M3-24 changes `loadefs` beside it).

## M3-27 A corpus line with the messages off

- Kind: non-simulation
- Depends: M3-23
- Traces: unchanged: no committed trace changes; one is added, `tests/traces/own/holster.trace` (260 lines, made by the EXE), and `tests/corpus-status.txt` gets the line `own/holster 61`
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && python3 -B tools/trace/status.py own/holster && sh tools/oracle/regen.sh --check --only own/holster && sh tools/oracle/roundtrip.sh 1.5 own/holster | grep -x "first divergence at tic 61: ps differ" && python3 -B tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own|unit" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: one line of the corpus plays with the messages switch off, in the DOS EXE and in the port,
so that a change of `FTA` (M3-25) is shown by a trace that diverges before it and matches after
(AGENTS.md sections 5 and 13), not only by `RECON:` lines. The smallest change that gives a line
its own configuration file: the file `tests/demos/NAME.cfg` of an own line, when it exists, is
the configuration the EXE and the port play that line with. Today every line plays with
`tools/oracle/duke3d.cfg` and nothing else can be given.

This issue is for the author who has read AGENTS.md and this text and nothing else. Measured by
a drafting agent on `bd4893c` (GCC 16.2.1, Clang 23.1.7) with the game files and one emulator
at a time; the spike is local commits on `bd4893c`, never pushed. Since then pull request 226
(M3-23, `roundtrip.sh` and `--demo-file`) and 231 (M3-06) were merged: the coordinator carried
the spike onto `1f99046` as a trial of one local commit, never pushed, added the change of
`roundtrip.sh` (step 12), and measured the command there. The line numbers below are those of
`1f99046`. No byte of a game file is in this text: the demo is made from a script of the
project, and its trace is a trace file.

**What the tree has**, at `1f99046`.

- `tools/oracle/duke3d.cfg` is the only configuration. It has no key `Messages` (`grep -c
  Messages` prints 0). Its readers: `tools/trace/port.py:172` copies it into the directory the
  port runs in; `tools/oracle/dostrace.py:302` copies it into the install's copy as
  `DUKE3D.CFG`; `tools/trace/record.py:146` reads it to make the recording's file (name, run
  mode and aim mode added). The tests of the tools copy it as well (`test_status.py:55`,
  `test_script.py:217`, `test_port.py:130`, `tests/unit/test_demo_version.py:62`), and so does
  the throwaway harness of `tools/tracespike/README.md`, which this issue leaves alone.
- With the key missing the port keeps `ud.fta_on` at 1: `G/scriplib.c:687-713` stores into
  `*number` only when it finds the key; the key is read at `G/config.c:655` (`RECON: CONFIG.C:624`)
  and the default is `G/game.c:7116` (`RECON: GAME.C:7176`). So every line of `tests/corpus.txt`
  plays with the messages on.
- What plays a corpus line, and where it takes the configuration:
  `port.py` (the port; the line above); `status.py` (calls `port.main`); `selfframes.py:70` and
  `covered.py:122` (both run `port.py NAME`); `script.py:133` (calls `port.run_port` for the
  shipped line `1.5/demo1` only); `regen.py` (its `start`, `regen.py:209-232`, runs
  `dostrace.py`, for the traces and, with `--frames`, for the frames);
  `tools/oracle/roundtrip.sh` (its three steps, lines 86 to 93: `record.py`, then `dostrace.py`
  and `port.py NAME --demo-file`; no test of CTest runs it, the command of M3-23 does, on
  `own/walk`). The CMake tests call `status.py` and `record.py`.
- `own/walk`, `own/holo`, `own/crane` are the own lines (`tests/corpus.txt:133-135`); each
  has a script `tests/demos/NAME.txt` and no other file there. `mkdemo.script_path`
  (`tools/trace/mkdemo.py:259`) gives the script's path from the line's name.

**What the drafting agent found** (the demo of this issue). The script `holster` (E1L1, 260
tics, input bit 19 held for 2 tics at tic 60 and again at tic 122; bit 19 is the holster key,
which reaches `cheatkeys`: `G/sector.c:2813` and `2819`, `FTA(73,p,1)` and `FTA(74,p,1)`)
plays the same way on the port and the EXE with the messages on: `identical: 260 tics` for
`bd4893c`'s port and for the EXE with `tools/oracle/duke3d.cfg`. With one line added to the
file, `Messages = 0` under `[Screen Setup]`, the EXE's trace differs from the first one in the
`ps` column from tic 61 (the player's `fta` and `ftq`, `tools/trace/psfields.py`), 161 tics
(61 to 221), and the port of `bd4893c` differs from that new EXE trace from tic 61: its
`FTA(73,p,1)` shows the message with the messages off, `RECON: GAME.C:2082` does not. So the
EXE's configuration reaches `ud.fta_on`, and the port diverges from it today. The same demo
with the same configuration, in the port of the change of M3-25, is identical for 260 tics.

**The change.** The coordinator's trial on `1f99046` is one commit, 14 files, 395 lines added,
16 removed (`git diff --stat`): the 13 files of the drafting agent's spike and `roundtrip.sh`.

1. `tools/trace/mkdemo.py`, after `script_path`: `config_path(root, name)`, the file a line
   plays with. Its docstring, word for word: `The configuration file the corpus line name
   plays with: for an own line, root/tests/demos/ and the rest of the name with .cfg when that
   file exists; else tools/oracle/duke3d.cfg.` (two lines of at most 100 columns.) It returns
   `root/tests/demos/X.cfg` for the line `own/X` when that file exists, else
   `root/tools/oracle/duke3d.cfg`.
2. `tools/oracle/dostrace.py`: option `--cfg FILE`, default `duke3d.cfg` beside the tool, its
   help `file copied into the install's copy as DUKE3D.CFG`; line 302 copies `a.cfg`. One
   sentence is added at the end of the paragraph of the docstring that names the options:
   `With --cfg FILE, FILE is copied as DUKE3D.CFG in place of the duke3d.cfg beside this file.`
3. `tools/oracle/regen.py` `start`: an own line's run gets `--cfg` and `mkdemo.config_path(ROOT,
   name)`. The docstring of the file says so: `the run gets --cfg with the file
   mkdemo.config_path gives: tests/demos/ and the rest of the name with .cfg when that file
   exists, else tools/oracle/duke3d.cfg;` between `passed with --demo-file;` and `its trace is
   written in full form, as for a line with no @.` (the docstring is the existing text with
   those words; the author keeps its own line breaks at 100 columns).
4. `tools/trace/port.py`: `run_port` takes `config` before `tics`, and line 172 copies it to
   `tmp/duke3d.cfg`; its docstring gets `config is the file copied to tmp/duke3d.cfg.`; `main`
   passes `mkdemo.config_path(ROOT, a.name)`. The module's docstring ends its first paragraph
   with: `For an own line that has the file tests/demos/ and the rest of the name with .cfg,
   duke3d.cfg is a copy of that file (mkdemo.config_path), not of tools/oracle/duke3d.cfg.`
5. `tools/trace/script.py:133`: the one other caller of `run_port` passes
   `tools/oracle/duke3d.cfg`, so that `script_1.5` and `script_1.5_tail` play as before (the
   first run of the spike without this line failed those two tests and `trace_tools`).
6. `tests/demos/holster.txt`, the script (made by the project; 14 lines: three of comment,
   five of head, an empty one and five of tics; the file is in the drafting agent's
   products). Its first three lines, word for word: `# One player on E1L1, 260
   tics: lower the weapon and raise it again (input bit 19, twice). The` / `# line plays with
   tests/demos/holster.cfg, Messages = 0: ud.fta_on is 0, and FTA then shows` / `# nothing
   (RECON: GAME.C:2082).`
7. `tests/demos/holster.cfg`: `tools/oracle/duke3d.cfg` with the line `Messages = 0` after
   `[Screen Setup]`, nothing else (12 lines).
8. `tests/corpus.txt`, after `own/crane`: `own/holster 1.5 HOLSTER.DMO E1L1 260`.
9. `tests/traces/own/holster.trace`: made by `sh tools/oracle/regen.sh --only own/holster` with
   the spike's tools (the EXE, one emulator, 50 seconds, exit 0); its sha256 is
   `f70b767ddeb595eed2b715eaa6f79eaaf66bfb990bbb600be89265fcf3c47fee`, the same as the file the
   drafting agent made earlier with copies of the tools outside the tree
   (`holster-messages-off.trace` of the products). The author makes it again and holds it against
   that sum; the oracle job of the local runner regenerates it.
10. `tests/corpus-status.txt`, after `own/crane equal`: `own/holster 61`. `status.py own/holster`
    prints `own/holster 61` and exits 0; `status.py --check` exits 0. The 61 is the first tic
    of `ps` where the port of `bd4893c` differs from the EXE: M3-25 turns it to `equal`.
11. Tests: `tools/trace/test_mkdemo.py` class `Config` (three tests: no file gives the oracle's;
    a `.cfg` beside the script is the line's; every committed `tests/demos/*.cfg` is the oracle's
    file plus the line `Messages = 0`, so that they cannot drift); `tools/trace/test_port.py`
    `test_own_cfg` (the stand-in port fails unless its `duke3d.cfg` is the copy of
    `tests/demos/t.cfg`); `tools/oracle/regen_test.sh` (its stand-in `dostrace.py` copies the
    file of `--cfg` to `$UP.cfg`; the own test checks that it is `duke3d.cfg` without
    `t.cfg` and `t.cfg` with it; the run with `t.cfg` keeps what the case found before it, as
    the case's last run does: `written=$seen` before the line that writes `t.cfg`, and
    `seen="$written$seen"` after that run's `finish 0`, because `finish` empties `seen`). Their
    comments, word for word: `# Exits at once unless
    duke3d.cfg of its directory is the text of tests/demos/t.cfg; else PLAY.`;
    `Each committed .cfg is the oracle's file with one line added: Messages = 0.`;
    `The copy of tests/demos/t.cfg is the port's duke3d.cfg, not the oracle's.`;
    `No file for a shipped line, nor for an own line without a .cfg.`; and the last two lines
    of the comment that heads the own case become three: `# is what its stand-in wrote. Its
    run gets --cfg with tools/oracle/duke3d.cfg and, started again` / `# alone once
    tests/demos/t.cfg exists, with that file. Then the script `tic 0`: exit 2 and one` / `#
    line naming it.`
12. `tools/oracle/roundtrip.sh`: the EXE gets the file `port.py` copies. After the line that
    refuses a missing `build/duke3d`, an empty line and then, word for word:

        # The file port.py copies for this line (mkdemo.config_path): the EXE gets the same.
        CFG=$ROOT/tests/demos/${NAME#own/}.cfg
        [ -f "$CFG" ] || CFG=$ROOT/tools/oracle/duke3d.cfg

    The `dos` step gets `--cfg "$CFG"` after `--demo-file "$TMP/demo.dmo"`. The first paragraph
    of the head comment ends with this sentence after `which prints a line of its own first.`,
    word for word (the author breaks it at 100 columns): `The EXE and the port play with the
    same configuration: tests/demos/ and the rest of NAME with .cfg when that file exists, else
    tools/oracle/duke3d.cfg.` Nothing else of the file changes, and `roundtrip_test.sh` does
    not: it has no stand-in for the EXE's step. What tests the step is the command: until
    M3-25 the port shows the message with the messages off, so the round trip of `own/holster`
    exits 1 and `tracediff.py` prints `first divergence at tic 61: ps differ`; without `--cfg`
    the EXE plays with the messages on, the two traces are then the same, and the last line is
    `identical: 260 tics` (the tool still exits 1: the port's trace is not the committed one).
    M3-25 turns the part into the plain call, which then exits 0.
13. Not changed, with the reason: `record.py` (it writes the keys the port is given, and the
    messages switch changes no key; `record_bytes_own/holster` passes: the recorded file is the
    one `mkdemo.py` makes; the round trip's recording is of the keys alone as well);
    `selfframes.py` and `covered.py` (they run `port.py NAME`, which chooses the file; with
    `--reached`, `covered.py` plays the own lines whatever their status and does not stop at
    one that is not identical: `plays` and `judge`, `tools/check/covered.py:107-140`);
    `status.py` (it calls `port.main`); `tests/frames.txt` (the line has
    no frames); `tools/tracespike/`; the tests that copy `duke3d.cfg` for a shipped demo.

**Measured by the coordinator**, 2026-12-20, on `1f99046` and on the trial there, GCC 16.2.1,
`nice -n 19`, other agents running, one emulator at a time.

- The command on `1f99046`, `build` already made: exit 2 after 4 seconds, at
  `status.py own/holster`: `port.py: no line of tests/corpus.txt: own/holster`. That is the
  failing state the pull request shows.
- The command on the trial: exit 0 twice, in 359 and 287 seconds. It prints `own/holster
  61`, `own/holster: identical: 260 tics` (the EXE against the committed trace), the line of
  `grep`, `first divergence at tic 61: ps differ`, and `100% tests passed out of 173`
  (171 on `1f99046`: the two more are `trace_own/holster` and `record_bytes_own/holster`).
  `git status` clean and `TMPDIR` empty after each.
- `tests/traces/own/holster.trace` of the trial is the drafting agent's file: sha256
  `f70b767ddeb595eed2b715eaa6f79eaaf66bfb990bbb600be89265fcf3c47fee`, and `regen.sh --check`
  of the command made it again from the EXE each time.
- The count 173 is of the trial: a test that another pull request adds raises it, and
  the exit status judges.

**Measured by the drafting agent** on its spike on `bd4893c`, not run again by the coordinator.

- `style.py --check bd4893c` exit 0; `baseline.py --check bd4893c` exit 0 (no C file changes,
  so no warning count moves); `licences.py` exit 0; `layers.py` exit 0. The files the change
  adds or edits stay within 100 columns.
- The label run with Clang: not run for this issue: it changes no C file.

**Breaks**, each alone, with the part of the command that stops it (the part named was run,
not the whole command, since every part before it passes). The first two by the coordinator
on the trial, the others by the drafting agent on its spike:

- `roundtrip.sh` without `--cfg "$CFG"`: `sh tools/oracle/roundtrip.sh 1.5 own/holster | grep
  "first divergence at tic 61: ps differ"`, exit 1 in 54 seconds: the tool's last line is
  `identical: 260 tics`.

- `port.py` copies the oracle's file whatever the line (`shutil.copyfile(config,` replaced by the
  oracle's path): `ctest -R '^trace_tools$'`, exit 8 in 28 seconds, `test_own_cfg` fails.
- `regen.py` without `--cfg`: `ctest -R '^regen_test$'`, exit 8 in 45 seconds, `FAIL own: own/t
  with t.cfg: --cfg is not tests/demos/t.cfg`.
- `dostrace.py` copies the file beside it and ignores `--cfg`: `sh tools/oracle/regen.sh --check
  --only own/holster`, exit 1 in 49 seconds, `own/holster: first divergence at tic 61: ps
  differ` (the EXE then plays with the messages on).
- `tests/demos/holster.cfg` taken away: the same `regen.sh` line, the same message; and
  `trace_tools`, exit 8 in 28 seconds, `test_committed` fails (no `.cfg` is committed).
- `Messages = 1` in `holster.cfg`: `trace_tools`, exit 8 in 27 seconds, `test_committed` fails.
- `own/holster equal` in the status file while the port diverges: `ctest -R
  '^trace_own/holster$'`, exit 8 in 2 seconds.
- `script.py` calling `run_port` without the file: `ctest -R '^script_1.5$'`, exit 8 in under 1
  second (`run_port() missing 1 required positional argument`).

**Tested by the acceptance command**: that the line is in the corpus with a script, a
configuration, a trace and a status; that the EXE plays it with that configuration and gives
the committed trace (`regen.sh --check`: the oracle's own check, on the local runner); that the
port copies the file the line names (the unit test with a stand-in port); that `regen.py` gives
it to `dostrace.py` (the stand-in of `regen_test.sh`); that the committed `.cfg` is the oracle's
plus the one line; that the status file is the port's result (`trace_own/holster` plays the port
and fails unless the line matches); that the round trip gives the EXE the line's file (the
`grep` part).

**Not tested by it**: that the real port reads `Messages = 0` into `ud.fta_on` (the port with
the file and without it differs only after M3-25, since before it `FTA(73,p,1)` shows the message
whatever the switch is: the status line is 61 either way); that the round trip of the line
exits 0 (it cannot before M3-25, whose command has the plain call); a
`.cfg` for a line that is not an own line (not supported: `config_path` ignores it); the key
`Messages` read by the EXE's library (the EXE's trace shows it: 161 tics differ from the
messages-on trace).

**Not here**: M3-25, which brings `FTA` to the source's two arguments and turns the status line
to `equal`; a field of the script for the switch (the file is the existing form of the
configuration); a second line with the messages off; frames for the line.

**Decided by the coordinator**: the issue takes the number M3-27 and comes first; M3-25
depends on it, so that its proof is a line that diverges before and matches after. Reason:
AGENTS.md sections 5 and 13.

**Settled since M3-21 was merged** (pull request 232, `f6ade41`, after this text was filed),
2026-12-20. M3-21 changes `CMakeLists.txt` and adds one unit test, no file of this issue; the
corpus line makes `trace_own/holster` and `record_bytes_own/holster` through the loops of
`CMakeLists.txt`, which this change does not touch. Since M3-21 those loops also run in
`build-uchar` and, under Wine, in `build-mingw` (`docs/backlog/SKEPTIC.md`, step 4, has both
recipes), and a review plays the corpus there. Measured by the coordinator on the trial with
`f6ade41` merged into it: `ctest -L "unit|retail|replay|own" -j8` exits 0 in `build-uchar`,
`100% tests passed out of 174` in 217 seconds, and in `build-mingw` under Wine, `100% tests
passed out of 166` in 221 seconds; `trace_own/holster` and `record_bytes_own/holster` pass in
both. In `build` the count is then 174, not 173 (`char_sign`). The acceptance command does not
run the two directories; the author merges `origin/master`, runs both once and shows them in
the pull request. M3-25 is the one issue that waits for this one.

**Settled after the author's report, before its review** (pull request 237 on the head
`e72511d`), 2026-12-20. The author raised three points and the text above now has them.

- The script has 14 lines, not 12 (step 6). The trace made from it has the sum of step 9.
- `tools/oracle/regen_test.sh`: `finish` empties `seen` (line 264 on that head), so the trial's
  run with `t.cfg` dropped every failure the own case had found before it, the checks of
  `--demo-file` among them. Step 11 now asks for the two lines that keep them. Seen in the
  author's logs: with `regen.py` passing no `--cfg`, the script without the two lines prints
  `FAIL own: own/t with t.cfg: --cfg is not tests/demos/t.cfg` and with them the case
  without `t.cfg` as well, on one line.
- The comment of the own case said "Both get --cfg", after a sentence about the two runs of the
  case: `regen.py` gives `--cfg` to an own line only, and `ow/b` is none. The words of step 11
  now speak of the run of `own/t`. The sentence of `regen.py`'s docstring (step 3) said which
  file the run gets when the `.cfg` exists and left the other case to `mkdemo.config_path`: it
  now names both, as the test asks for both.
- The author's runs on `e72511d`, which holds a merge of `61861a1`: the command exits 0 twice,
  `100% tests passed out of 174`; in `build-uchar` 174 of 174, in `build-mingw` under Wine 166
  of 166 (its logs; 319 and 283 seconds by its report). The eight breaks are caught as "Breaks"
  says. The words of steps 3 and 11 changed after those runs: the author runs the command again
  on the head that has them.

**Seen by its review** (pull request 237 on the head `9931328`, accepted and merged as
`ff0a15c`), 2026-12-20: nothing against the change. The command by the coordinator on `master`
at `ff0a15c`: exit 0 once, in 274 seconds, with `own/holster 61`, `own/holster: identical:
260 tics`, `first divergence at tic 61: ps differ` and `100% tests passed out of 174`;
`git status` clean and `TMPDIR` empty after it.

- Nineteen breaks, none survives: the eight of "Breaks", one for each file or line of the
  seven things under "Tested by the acceptance command", and what "Settled" says the own case
  of `regen_test.sh` keeps. The review's own `regen.sh --only own/holster` in a scratch
  worktree wrote the committed trace: 260 lines, the same sha256.
- The 126 traces the port wrote on the base are the same bytes on the head. The head writes
  one more, of `own/holster`: it differs from the committed one at 161 tics, 61 to 221, in
  the column `ps` alone.
- `build-clang` and `build-uchar` 174 of 174, `build-mingw` under Wine 166 of 166.
  `tools/oracle/selftest.sh` exit 0: the diff touches `dostrace.py`, and no part of the
  command runs that tool without `--cfg`.
- "Breaks", first bullet, is wrong as written: it gives `grep` without `-x`, and on the
  output of that break a plain `grep` finds `port: first divergence at tic 61: ps differ` and
  exits 0. The acceptance command has `-x`; with it the part exits 1.
- `tests/demos/holster.txt`, lines 2 and 3, the words this issue gave: "FTA then shows
  nothing (RECON: GAME.C:2082)" is true of the source and of the EXE. The port still shows
  the message (`G/game.c:2324`, `|| mode`) until M3-25 is merged; then it is true of the
  port as well.
- `regen_test.sh`: the copy of `duke3d.cfg` into its tree, the reworded comment of the
  stand-in and `rm -f "$tmp/up.cfg"` are in no sentence of "The change". The check of step 11
  needs them.
- Not checked by the review: that the port reads `Messages = 0` into `ud.fta_on` (listed
  above as not tested); the EXE traces of the other corpus lines through the changed
  `dostrace.py`, which the oracle job makes again; the other three build directories on the
  base.

## M3-28 The other locals the source leaves unset

- Kind: fix
- Depends: M3-06
- Traces: unchanged: expected, not measured; the draft measures which of the reads a corpus line reaches
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L "retail|replay|own|unit" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Not brought to standard; the command is a stand-in. M3-06 took the two locals to which the
tree had added an initialiser, `q` of `moveeffectors` and `j` of `operatesectors`. Left are
locals that the source leaves unset and reads before a write, where the port's value is what
the host's stack holds or a guess. Found by the drafting agents of M3-06 and M3-15, not
looked into:

- `p` of `movestandables`, read in `spritesound(DUKE_GRUNT,ps[p].i)` before `p =
  findplayer(s,&x)` (`RECON: ACTORS.C:1648-1649`);
- `clostest` in `game.c` (`RECON: GAME.C:4777`);
- `fs` and `furthest_angle` in `gamedef.c`;
- `x2`, `y2` and `z2` of `computergetinput`, which the first `cansee` reads unset (`RECON:
  PLAYER.C:6270`). The tree sets them to 0 (`G/player.c:4074` at `77e2d78`) and then stores the
  goal player's position in them before that `cansee` (`G/player.c:4085-4087`): rows 3 and 4 of
  the table of M3-15, the hunks `79a2ab5db8310b0a` and `ccec15fbe6366a98`, which M3-15 leaves
  not allowed for this issue.

What the draft needs for each: the declaration in the source and every read before a write,
case by case; whether a corpus line reaches the read (`covered.py --reached`); the frame of
the routine in the 1.5 EXE; and, as the review of pull request 231 did for `q`, the frame of
its caller and of the routine called before it, which say how old the stack word can be.
Where a play reaches the read, the word the EXE finds there is read in the emulator. Then
the explicit named code of AGENTS.md section 7 with the EXE address, as
`MOVESTANDABLES_L_ON_ENTRY` (M1-09) and `MOVEEFFECTORS_Q_ON_ENTRY` (M3-06) have it. The value
of `MOVEEFFECTORS_Q_ON_ENTRY`, 0 as a stand-in, is the question M3-06 records for the owner;
"Seen by its review" of M3-06 says where the search for the EXE's value starts.

## M3-29 The byte that actors.c reads of numenvsnds

- Kind: fix
- Depends: M3-14
- Traces: unchanged: the two readings differ only when `numenvsnds` is 256 or more, and no play of the corpus counts a sound: its setup files have `FXDevice = 13`, with which `xyzsound` returns before it counts one
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && grep -F "if(NUMENVSNDS_LOW_BYTE == NumVoices)" Game/src/actors.c && sh tools/check/fetch_refs.sh && ! python3 -B tools/check/converge.py Game/src/actors.c | grep -F numenvsnds && python3 -B tools/check/converge.py --check && python3 -B tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `movefx` compares the low byte of `numenvsnds` with `NumVoices`, as the three EXEs do, by code
that says so. The source gets that byte from a declaration that differs from the definition; the
tree declares the variable with its 32 bits and compares them all. Of the two hunks of
`Game/src/actors.c` that the allowlist does not have, the one of the declaration becomes an allowed
hunk; the other is M3-20's.

**What the source has.** `RECON: ACTORS.C:38` declares `extern char numenvsnds,actor_tog;` and
`RECON: SOUNDS.C:15` defines `long backflag,numenvsnds;`. Watcom's `char` is unsigned. The one read
of the name in `ACTORS.C` is `if(numenvsnds == NumVoices)` (`RECON: ACTORS.C:1425`, in `movefx`,
which starts at 1346); `NumVoices` is an `int32` (`RECON: CONFIG.C:54`, `SOUNDS.H:15`). `pan3dsound`
(`RECON: SOUNDS.C:558`) sets the variable to 0 (563) and adds 1 (611) for each playing sound whose
owner is a `MUSICANDSFX` sprite with a lotag below 999. Which of the four bytes the declaration of
`ACTORS.C` names is a matter of the compiled layout: the EXE decides (AGENTS.md section 3).

**Read in the three EXEs** by the coordinator on 2026-12-27 (`dis` of `tools/tracespike/ledis.py`).
`NumVoices` is the variable whose address the call that reads the key `NumVoices` of the setup file
gets (`RECON: CONFIG.C:664`; EXE 1.5 0x62315). In each EXE four instructions name that address, one
of them in `movefx`, and three name the address of `numenvsnds`: the read of `movefx` and, in one
other function, a store and an increment, which by the source are those of `pan3dsound`.

| | EXE 1.5 | EXE 1.4 | EXE 1.3D |
|---|---|---|---|
| `numenvsnds` | 0x18c244 | 0x18a284 | 0x14f744 |
| `NumVoices` | 0x18c2c4 | 0x18a300 | 0x14f7c0 |
| `movefx`: `xor eax, eax` | 0x2a704 | 0x2a294 | 0x272e2 |
| `mov ebx, dword ptr [NumVoices]` | 0x2a706 | 0x2a296 | 0x272e4 |
| `mov al, byte ptr [numenvsnds]` | 0x2a70c | 0x2a29c | 0x272ea |
| `cmp eax, ebx` | 0x2a711 | 0x2a2a1 | 0x272ef |
| `jne` past the block | 0x2a713 | 0x2a2a3 | 0x272f1 |
| the store: `mov dword ptr [numenvsnds], edx` | 0x60a84 | 0x605e4 | 0x55974 |
| the increment: `inc dword ptr [numenvsnds]` | 0x60cd3 | 0x60833 | 0x55bab |

So the compare takes the byte at the address of the variable, its low byte, without a sign, against
the 32 bits of `NumVoices`, and the writes are of 32 bits. The three versions have the same
instructions: the change holds no branch on the version.

**What the tree has**, at `a82762c` (the code of the `master` this text starts from), each line read
there by the coordinator: `G/actors.c:29` is `extern int32_t numenvsnds;` and line 30
`extern uint8_t  actor_tog;`; `G/actors.c:1399` is `if(numenvsnds == NumVoices)`, in `movefx`
(1341); `G/sounds.c:43` is `int32_t backflag,numenvsnds;`, and `pan3dsound` (526) writes the
variable at 531 and 579. `python3 -B tools/check/converge.py Game/src/actors.c` prints two hunks and
`Game/src/actors.c: 2 not allowed, 17 allowed`: `(file)` 624d199720f56484, the source's one
declaration against the tree's two, and `movesprite` 2e1dd8a84e1b0a51, which is M3-20's. The tree's
compare gives what the EXE's gives while the count is below 256.

**The change.** `Game/src/actors.c`, `tools/check/allowlist/actors.c.txt` and
`tools/check/converge.json`. No other file.

1. `G/actors.c:29` stays. After it come the three lines of the first table, word for word.
2. `G/actors.c:1399` becomes `if(NUMENVSNDS_LOW_BYTE == NumVoices)`, with the white space before it
   as it is. No other line of `movefx` changes.
3. `tools/check/allowlist/actors.c.txt` gains the two lines of the second table after its last line,
   word for word.
4. `tools/check/converge.json`: the count of `Game/src/actors.c` falls from 2 to 1, as
   `python3 -B tools/check/converge.py --count` writes it.

| Line | `Game/src/actors.c`, after line 29 |
|---|---|
| 30 | `// movefx compares one byte of the 32-bit numenvsnds (EXE 1.5 0x2a70c, EXE 1.4 0x2a29c,` |
| 31 | `// EXE 1.3D 0x272ea): the source declares it char here and long in sounds.c.` |
| 32 | `#define NUMENVSNDS_LOW_BYTE ((uint8_t)numenvsnds)` |

| Line | `tools/check/allowlist/actors.c.txt`, after line 16 |
|---|---|
| 17 | `8bdb3a2fed30596f bug EXE 1.5 0x2a70c: numenvsnds declared with the 32 bits of its definition, its byte read named NUMENVSNDS_LOW_BYTE` |
| 18 | `65f1beed7ede1ad2 bug EXE 1.5 0x2a70c: movefx compares the low byte of numenvsnds` |

After the change `converge.py Game/src/actors.c` prints the hunk of `movesprite` alone and
`Game/src/actors.c: 1 not allowed, 19 allowed`: the hunk of the declaration is `(file)`
8bdb3a2fed30596f, which holds the `#define` too, and the compare is `movefx` 65f1beed7ede1ad2. The
file writes its types `uint8_t` and `int32_t`; the macro does the same.

**The proof** (AGENTS.md section 5, a fix where no demo reaches the difference). The pull request
shows, for each of the three EXEs, the disassembly of the five instructions of `movefx` and of the
store and the increment, at the addresses of the table (21 lines, and no more of the EXE), beside
`RECON: ACTORS.C:38`, `1425` and `SOUNDS.C:15`; the acceptance command with its output on the base
(exit 1) and on the head (exit 0); `python3 -B tools/check/covered.py BASE HEAD` with its exit
status (the compare runs in the corpus: step 2 is a covered line); and it says that no play of the
corpus makes the two readings differ, so the traces prove only that nothing else changed.

**Measured by the coordinator** on 2026-12-27, on two trials of its own, never pushed, each the
three files as steps 1 to 4: `3ba7007` on `9d01e3a` and, after pull request 274 was merged,
`1d2bb1f` on `a82762c`. That merge changes no file of this issue and adds three tests. The machine
was loaded by other agents.

- The command on `a82762c`, with `build` made: exit 1 in 1 s; the `grep -F` prints nothing.
- The command on `1d2bb1f`: exit 0 in 195 s. It prints the line of the compare,
  `converge.py: the counts of tools/check/converge.json hold` and `100% tests passed out of 194`. On
  `3ba7007`: exit 0 in 235 s, 191 tests.
- On `1d2bb1f`: `style.py --check a82762c` exit 0; `baseline.py --check a82762c` exit 0 with
  `baseline: not worse than a82762c`, so the change adds no warning; `layers.py` exit 0 (118 files);
  `licences.py` exit 0 (402 files). On `3ba7007`: `tools/frame/status.py --check` exit 0;
  `tools/trace/status.py --improved 9d01e3a` exit 1 with
  `status.py: no line better than in 9d01e3a`, as a change that moves no trace gives.
- `python3 -B tools/check/covered.py 9d01e3a HEAD` on `3ba7007`: exit 0 in 304 s, every play
  identical: the changed line that gcov calls executable, the compare at line 1402 of the trial,
  runs. `covered.py --reached Game/src/actors.c:1402 Game/src/actors.c:1404` there prints
  `Game/src/actors.c:1402: 818` for the compare and `Game/src/actors.c:1404: not executed` for the
  first line of the block it guards: the compare is never true in the corpus. Not made again on
  `1d2bb1f`.
- Why the count is 0 there, read and not measured (`sounds.c` is no file of
  `tools/check/simfiles.txt`, and `covered.py --reached` refuses it): `FXDevice = 13` stands at
  `tools/oracle/duke3d.cfg:7`, `tests/demos/holster.cfg:8` and `tests/demos/name36.cfg:8`, the setup
  files of every play (`config_path` of `tools/trace/mkdemo.py`); 13 is `NumSoundCards`
  (`RECON: SNDCARDS.H:34`, the fourteenth name of an enum that starts at 0, line 20 being a
  comment); `G/config.c:705-709` leaves that value as read; `xyzsound` returns at
  `G/sounds.c:300-307` when `FXDevice == NumSoundCards`, before the one `Sound[num].num++` of the
  file (430); so `pan3dsound` finds no playing sound to count.
- The largest value the arrays allow is 1800: `Sound[num].num` stops at 4 (`RECON: SOUNDS.C:337`)
  and `NUM_SOUNDS` is 450 (`RECON: DUKE3D.H:113`, the branch without `EDUKE`). The arrays do not
  exclude 256. How many sounds a DOS machine with a sound card can play at once was not looked into:
  the change makes the port's compare the EXE's at every value.

**Tested by the acceptance command**, each with the single change that breaks it, tried by the
coordinator on `3ba7007`:

- The compare reads the macro. With the compare as the base has it, `if(numenvsnds == NumVoices)`,
  the `grep -F` prints nothing and the command exits 1.
- The macro reads one byte. With `(uint16_t)` for `(uint8_t)` the hunk `(file)` has another hash and
  is not allowed: the `grep -F numenvsnds` behind `converge.py` prints its three lines,
  `- extern u8 numenvsnds , actor_tog ;`, `+ extern i32 numenvsnds ;` and
  `+ # define NUMENVSNDS_LOW_BYTE ((uint16_t)numenvsnds)`, and the command exits 1.
- The hunk of the declaration is allowed. With line 17 of the allowlist taken away, the same part
  prints the three lines, the third with `(uint8_t)`, and the command exits 1.
- The hunk of the compare is allowed. With line 18 of the allowlist taken away, the same part prints
  `- if ( numenvsnds == NumVoices ) {`, and the command exits 1.
- The count. With `tools/check/converge.json` left at 2, `converge.py --check` prints
  `Game/src/actors.c: 1 not allowed, committed 2`, and the command exits 1.
- That nothing else changed: the tests of the six labels, which play each line of the corpus that
  the port plays.

Each of the five was tried on the three parts of the command that stand before the tests, without
the build and `fetch_refs.sh`; the control before the first and after the last exits 0 with the line
of the compare and `converge.py: the counts of tools/check/converge.json hold`.

**Not tested by it.** What the compare decides. With the macro made
`((uint8_t)(numenvsnds + NumVoices))`, which is true at each of the compares of the corpus, the 191
tests of the six labels pass (tried by the coordinator on `3ba7007`, exit 0 in 206 s): the block
then jumps past `T1 = 1;` (`G/actors.c:1414`), and the trace masks `T1` of `MUSICANDSFX` sprites.
The command holds the text of the macro and of the compare, by the hash of their hunks and by the
`grep -F`; the disassembly in the pull request is what proves them. The words of the two comment
lines: `converge.py` leaves comments out. That the macro yields the low byte for a count of 256 or
more: no test calls `movefx` with such a count, and a test of the cast alone would test the
compiler. 1.4 and 1.3D: the port plays neither yet, and the code has no branch for them.

**Not here.** `NumVoices = 32;` at `G/config.c:730`, the tree's own line after the read of the key:
the setup file is M6-05. What `pan3dsound` counts and what `FX_VoiceAvailable` answers when no sound
plays: the sound state the simulation reads is M6-07, and the trace masks `T1`, `T2` and `T5` of
`MUSICANDSFX` sprites until then. `actor_tog`, which M3-14 made `extern`. The hunk of `movesprite`:
M3-20.

**Decided by the coordinator.**

- Both hunks get the reason `bug`, not `type` for the declaration as the stub of 2026-12-20 said:
  the tree's declaration is not the source's type spelled with a fixed width, it is the width of the
  definition, chosen so that the read of one byte is code and not the layout's (AGENTS.md section 4,
  priority 4).
- The read has a name, a macro beside the declaration, as `MOVESTANDABLES_L_ON_ENTRY`
  (`G/actors.c:1544`) names the value of an unset local: priority 4 asks for named code that cites
  the EXE address.
- No unit test and no demo of the project: none can make the count 256 while the plays have no
  sound, and with sound the count is not the EXE's before M6-07.

**Started on the `master` that first holds this paragraph**, 2026-12-27; its files outside `docs/`
are those of `a82762c`.

**Seen by its review** (pull request 278 on the head `673829f`, accepted and merged as `63a74b3`),
2026-12-27: nothing against the change. The command by the coordinator on `master` at `63a74b3`:
exit 0 in 186 seconds, the line of the compare,
`converge.py: the counts of tools/check/converge.json hold` and `100% tests passed out of 194`, the
tree clean and `TMPDIR` empty after it; `converge.py Game/src/actors.c` then ends
`Game/src/actors.c: 1 not allowed, 19 allowed`.

- Each of the 21 instructions of the table stands at its address in its EXE, and each line of the
  pull request's disassembly is what the EXE holds there (a script of the review). The four bytes of
  the address of `numenvsnds` occur three times in object 1 of each EXE, at the three instructions
  of the table, and nowhere in objects 2 and 3; the fixup table has three records with that target.
- The head with lines 17 and 18 of the allowlist taken out prints the hunks
  `(file) 8bdb3a2fed30596f` and `movefx 65f1beed7ede1ad2` beside the one of `movesprite`: the hashes
  of the two lines. The head with the three new lines taken out and the name put back in the compare
  is the base's file byte for byte.
- Each of the five breaks prints what this text gives; the second again by hand from a clean tree.
  The sixth bullet of "Tested by the acceptance command" names no single change, a fault of this
  text: the review made the constant `krand` adds 2, and the command exits 8 with
  `30% tests passed, 136 tests failed out of 194`.
- `covered.py` on the base and the head: exit 0 in 330 seconds, 129 plays `identical`, no line
  listed.
- Notes, no reasons: the pull request explains its 21 lines in one paragraph under them, not line by
  line, and does not say that the `jne` goes past the block; its third block is headed `EXE 1.3d`
  where AGENTS.md section 3 writes `EXE 1.3D`.

## M3-30 Converge global.c as far as the rules go

- Kind: fix
- Depends: M1-16, M3-10, M3-17, M3-25
- Traces: unchanged: no line of the corpus reads a name that goes (`conVersion`, `BYTEVERSION_1_3`), the initialisers of `volume_names` and `skill_names` are text of the menus, which no trace holds, and every line of `tests/corpus-status.txt` stays as it is
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py Game/src/global.c | grep -x "Game/src/global.c: 4 not allowed, 2 allowed" && python3 -B tools/check/converge.py Game/src/global.c | grep -v "^[+-]" | grep -c -E "^Game/src/global.c [(]file[)] (96131e39c40f1a66|4ef2b2c70a3e461a|e1914482b419310b|2f3384fcb4b5b33b)$" | grep -x 4 && python3 -B tools/check/converge.py --check && python3 -B tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own|unit|selfframes" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `Game/src/global.c` equals `RECON: GLOBAL.C` built as 1.5, apart from hunks on
`tools/check/allowlist/global.c.txt`, each with one of the five reasons of AGENTS.md section 5 and a
citation, and apart from 4 hunks that no reason fits (listed under "What stays"). The count of
`global.c` in `tools/check/converge.json` falls from 37 to 4. The stub of M3-18 that stood before
said `--zero` and said that `conVersion` goes; it was written before anything was measured. M3-30
(this issue), M3-31 (the weapon order of the config), M3-32 (the cache functions) and M3-18 (the
rest of `premap.c`) replace it; they merge in that order. The rulings of the coordinator apply:
`pointer` only for a pointer the EXE keeps in 32 bits, `version` only for a branch that cites an EXE
address, `bug` only with an address, `platform` only for a call into the platform layer, and a hunk
whose only difference is the engine's name for a thing stays not allowed.

This issue is for the author who has read AGENTS.md and this text and nothing else.

**What the tree has**, at `5ad4c45`, the code of `master` on 2026-12-27. The drafting agent measured
on 2026-12-20 on `06b1b36` (GCC 16.2.1); `git diff --stat 06b1b36 5ad4c45` over `Game`, `Engine`,
`Platform`, `tools`, `tests` and `CMakeLists.txt` names `actors.c`, `player.c`, `sector.c`, their
three allowlists, `tools/check/converge.json` and `tools/check/style-allow.txt` (pull requests 241,
242 and 244) and no other file, so every other file this text names is the same at both, line
numbers included. The coordinator carried the drafting agent's change onto `5ad4c45` and measured
again ("Measured"). `G/` is `Game/src/`, `E/` is `Engine/src/`; `RECON:` is `build/refs/recon` after
`sh tools/check/fetch_refs.sh`. Each `RECON:` line cited was read with the preprocessor lines above
it. The drafting agent listed every `#if`, `#ifdef`, `#ifndef`, `#else`, `#elif` and `#endif` of
`GLOBAL.C` with `awk`: there is none, so no cited line of it lies under `WW2`, `EDUKE` or `NAM`.
`RECON: DUKE3D.H:69` (`#define BYTEVERSION 117`) lies under `#else // APPVER_DN3DREV` (line 65) and
`#else` (line 68), the 1.5 text, and is cited as M3-11 gives it; `RECON: DUKE3D.H:305` and `45` lie
under none. `RECON: CONFIG.C:598`, `601`, `GAME.C:7878-7881` lie under none.

- `python3 -B tools/check/converge.py Game/src/global.c` prints `37 not allowed, 0 allowed`;
  `tools/check/converge.json` holds 37; `tools/check/allowlist/global.c.txt` does not exist. The 37
  are 9 hunks of the unit `(file)` and 28 functions.
- `RECON: GLOBAL.C` is 170 lines of data and holds no function. Of the 28 functions of `G/global.c`,
  12 are declared by the headers of the Apogee library, which comes without source: `CheckParm`,
  `Error`, `RegisterShutdownFunction`, `SafeFree`, `SafeMalloc`, `SafeRealloc`
  (`RECON: MACT/UTIL_LIB.H`), `SafeFileExists`, `SafeOpenAppend`, `SafeOpenRead`, `SafeOpenWrite`,
  `SafeRead`, `SafeWrite` (`RECON: MACT/FILE_LIB.H`). `FindDistance2D` and `FindDistance3D` are
  routines of that library which M1-08 read in the EXE (EXE 1.5 0xa41b0 to 0xa420a and 0xa420c to
  0xa4262). The other 14 are named by no header of `RECON: MACT/` and are not in `2003: GLOBAL.C`
  (174 lines, no function): `FixFilePath`, `KeepShort`, `Keepint32_t`, `SafeLevelMalloc`,
  `SafeWriteString`, `Shutdown`, `SwapIntelLong`, `SwapIntelLongArray`, `SwapIntelShort`,
  `SwapIntelShortArray`, `SwapShort`, `Swapint32_t`, `setup_homedir`, `write2disk`. No issue has
  read the 26 against the EXE, and nothing compares them: they are not read here either. Who calls
  them (`grep -c -w` over the `.c` files of `Game/src`, `Engine/src` and `Platform/src`): simulation
  code among others, `FindDistance2D` in `actors.c`, `player.c`, `sector.c` and `game.c`,
  `FixFilePath` in `gamedef.c`, `SafeFileExists` in `premap.c`; `KeepShort`, `Keepint32_t`,
  `SafeLevelMalloc`, `SafeOpenAppend`, `SafeOpenWrite`, `SafeWrite`, `SafeWriteString`, the six
  `Swap` functions, `setup_homedir` and `write2disk`, 15 of the 28, are named in `global.c` alone.
- `python3 -B tools/check/baseline.py --print` gives `Game/src/global.c warnings 34`.
- `ctest --test-dir build -L "retail|replay|own|unit|selfframes" -j8` plays 177 tests on `5ad4c45`,
  all of which pass; the number is the tree's, and other merges move it (pull request 243, M5-02,
  adds three).

**What the original does**, hunk by hunk. The table has one row per hunk of the unit `(file)` in the
order `converge.py` prints them at `5ad4c45`. Class: 1 a spelling that compiles on 64 bits to what
the source's text does; 2 a pointer the EXE keeps in 32 bits; 3 a call into the platform layer; 4 a
change of behaviour the tree made; 5 code the source has and the tree lacks; 6 an original bug that
needs explicit code on 64 bits. "G/" is the line of `5ad4c45`.

| # | Hash | G/ | What differs | Class | End | RECON: |
|---|---|---|---|---|---|---|
| 1 | c83e2e7e1637d5a8 | 42-70 | `crc32lookup`, `conVersion`, `BYTEVERSION_27 28 29 116 117 118 1_3`, and `BYTEVERSION` as a variable | 4 | `conVersion` and `BYTEVERSION_1_3` go; the rest stays not allowed, hash 96131e39c40f1a66 (M6-02 to M6-04 and M10, see "What stays") | none; `DUKE3D.H:69` for `BYTEVERSION` |
| 2 | 4ef2b2c70a3e461a | 82-84 | `moustat` defined under `#if PLATFORM_DOS`, which no file of the tree defines; the engine defines it (`E/engine.c:49`) | 1 | stays not allowed (M3-20) | 38 |
| 3 | 04a6e71824023849 | 96-97 | `packbuf` on a line of its own | 1 | goes | 49 |
| 4 | 9ece728e512d8f9e | 108-109 | `level_file_names` on a line of its own | 1 | goes | 60 |
| 5 | 5a7e350bd54f6053 | 111-112 | `volume_names` and `skill_names` initialised | 4 | goes | 62-63 |
| 6 | f26ecc13d16841fc | 162-163 | `killit_flag` on a line of its own | 1 | stays, `type` (f26ecc13d16841fc) | 113 |
| 7 | a4b00411dddd0eb3 | 168-172 | `typebuf`, `music_fn`, `music_select` on lines of their own | 1 | stays, `type` (a4b00411dddd0eb3) | 118, 120 |
| 8 | 56a793f2928bf852 | 210-214 | `myname[2048] = "XDUKE"`; `playonten` missing from the `networkmode` line, two `CTW` comments | 4 | `playonten` comes back; `myname` stays not allowed, hash e1914482b419310b (M3-33) | 158-159 |
| 9 | 2f3384fcb4b5b33b | 362, 666-669, 781, 819 | `#error`, four `#undef`, `ApogeePath`, `shutdown_func`: lines of the tree's port of the library | 4 | stays not allowed (M6-13) | none |

Counts: class 1: 5 hunks (2, 3, 4, 6, 7); class 4: 4 (1, 5, 8, 9); classes 2, 3, 5 and 6: 0. After
this issue 3 hunks are gone (3, 4, 5), 2 have an allowlist line (6, 7) and 4 stay not allowed (1, 2,
8, 9), 2 of them with a smaller text than before. The 28 functions leave the comparison; step 3 of
the change says why.

**The class 4 hunks**, what the source says, and who reads them.

- Row 5, the initialisers (`G/global.c:111-112`): `RECON: GLOBAL.C:62-63` has
  `char volume_names[4][33];` and `char skill_names[5][33];` and no value. The only writers in
  `RECON:` and in the tree are the commands `definevolumename` and `defineskillname` of the CON
  (`RECON: GAMEDEF.C:7368-7401`, `G/gamedef.c:1135-1172`); the readers are `G/game.c:2810`,
  `G/menues.c:2293-2309`, `2412-2415`, `4064-4071` (`RECON: GAME.C:2561`, `MENUES.C:2097-2110`,
  `2173-2176`, `3084-3092`). The tree's comment on the initialisers said "Names are not in 1.3 con
  files. MUST be in code." So, from the code alone: with the initialisers gone a start whose CON has
  no `definevolumename` and no `defineskillname` (the comment says that of 1.3D, which this drafting
  agent did not read) shows empty names in the four lines of the episode menu, the four of the skill
  menu, the multiplayer menu and the line `minitext` draws at `G/game.c:2810`. What 1.3D needs comes
  back in M8 as a branch that cites the 1.3D EXE, with the four volume names and the five skill
  names of the old initialisers as the table to check against the EXE's data: M8-03 (the CON of
  1.3D) gains the row. The tree prints the names of 1.5's CON with or without the initialisers:
  `script.py 1.5` (M3-09) compares the two tables with the EXE after the CON is read and passes on
  both sides of this change.
- Row 8, `playonten` (`G/global.c:212-215`): the source's line is
  `char networkmode = 255, movesperpacket = 1,gamequit = 0,playonten = 0,everyothertime;`
  (`RECON: GLOBAL.C:159`). The tree dropped the name and left it in two comments marked `CTW`; no
  line of `G/` reads it (`grep -n playonten Game/src/*.c Game/src/*.h` finds comments only:
  `G/game.c:2437`, `2453`, `G/global.c:213`, `G/duke3d.h:687`). The name comes back in the line and
  in `extern` of `G/duke3d.h:686-689`, as the source has it, and the two `CTW` comment pairs go.
- Row 1: `conVersion` (`G/global.c:52`, `G/duke3d.h:78`) has no reader any more: M3-17 took the
  last, in `gamedef.c` (`grep -rn conVersion Game Engine Platform tools tests` finds the two lines).
  `BYTEVERSION_1_3` (`G/global.c:68`, `G/duke3d.h:123`) has none either. Both go, each with its
  `extern`. The other names have readers: `BYTEVERSION_27`, `28`, `116`, `117` are read by
  `G/config.c:573-577` (the list of saved games) and `G/menues.c:196`, `261`, `558` use
  `BYTEVERSION` for the stamp of a save; `G/game.c:616` reads `27` and `117`; `G/game.c:8550` and
  `8599`, the reader and the writer of a demo, read `BYTEVERSION`; and `G/premap.c:1138-1143`, the
  block of `FIX_00080`, reads `27`, `28`, `29`, `116`, `117` and `118`, which M3-31 removes,
  together with `BYTEVERSION_29` and `BYTEVERSION_118`. `crc32lookup` is read by
  `grpVersion2char_from_crc` (`G/game.c:416-428`), which the netplay lines `G/game.c:7970`, `7974`
  call. The coordinator's rule: a name that is read stays with the reason `version` only where its
  line cites the EXE address of that version, taken from the text of M3-10 or M3-11. Neither text
  gives an address for these names: the drafting agent read both. (M4-04 gives EXE 1.4 0x22a93 and
  EXE 1.5 0x22f03 for the compare of the version byte of a demo with 116 and 117; the line is not
  M3-10's or M3-11's, so it is not used here.) So the hunk stays not allowed. The sentence of M3-11
  that this contradicts is the row of its table that says `G/global.c:59-68`,
  `BYTEVERSION_27 28 29 116 117 118 1_3` belongs to "M3-12 (their readers), M3-18 (the file)" (words
  of M3-11 that predate this split) and the table of M3-12 that says `27`, `28`, `116`, `117` "still
  have readers": the first reads as if the file lost the names, and four of them stay.

**The class 1 hunks, and row 9.**

- Rows 3 and 4: the source declares `tempbuf, packbuf` and `level_names, level_file_names` in one
  declaration each; the tree split them. They are joined again.
- Rows 6 and 7: the source declares `killit_flag` with `label, textptr, error, warning`, `typebuf`
  with `display_mirror, typebuflen`, and `music_select` with `music_fn`, each line as `char`
  (`RECON: GLOBAL.C:113`, `118`, `120`). The tree declares `killit_flag`, `display_mirror`,
  `typebuflen` and `music_select` as `uint8_t` on lines of their own and keeps `char` for the rest
  (AGENTS.md section 7: plain `char` is for text), so a source line is two lines. They stay, `type`.
  `error` and `warning`, which are counts and not text, are `char` in the tree's line as they were:
  their type is not this issue's.
- Row 2: `RECON: GLOBAL.C:38` defines `moustat` with `spriteq`; `E/engine.c:49` defines it `uint8_t`
  and `E/display.h:23` declares it. Defining it here too is a second definition of another type. The
  tree's own definition, `short moustat = 0;` (`G/global.c:83`), and its `extern short int moustat;`
  (`G/duke3d.h:511`) each stand between `#if PLATFORM_DOS` and `#endif`; no file of `Game`, `Engine`
  or `Platform` and no `CMakeLists.txt` defines `PLATFORM_DOS`, so neither is compiled. The engine's
  names are M3-20's: the hunk stays not allowed and is listed.
- Row 9: the tree's own portability block: `#error` of the `PLATFORM_*` chain (`G/global.c:362`),
  `#undef` of four byte-swap macros (`666-669`), `ApogeePath` and `shutdown_func`, which
  `setup_homedir` and `Shutdown` use. No line of it is in `RECON:`, whose `GLOBAL.C` has no
  function. The drafting agent allowed the hunk as `platform`; none of the seven lines is a call
  into the platform layer and no other reason of the five fits, so it stays not allowed, for M6-13,
  which owns the 28 functions these lines serve.

**What stays** (4 hunks not allowed after this issue):

- `(file) 96131e39c40f1a66`: `crc32lookup` and `BYTEVERSION_27 28 29 116 117 118` and `BYTEVERSION`
  as variables. Owners: `BYTEVERSION_27`, `28`, `116`, `117` and `BYTEVERSION`: M6-02 to M6-04
  (`G/config.c`, `G/menues.c`) and M10 (`G/game.c:616`); `29` and `118`: M3-31; `crc32lookup`: M10
  (the two calls at `G/game.c:7970`, `7974`).
- `(file) 4ef2b2c70a3e461a`: `moustat`, M3-20.
- `(file) 2f3384fcb4b5b33b`: the seven lines of row 9, M6-13.
- `(file) e1914482b419310b`: `myname[2048] = "XDUKE"`. No reason fits: `bug` needs an address. M3-33
  owns it. Its facts, at `5ad4c45`, are the next four items.
- `myname`, declarations: the source declares
  `char myname[32],camerashitable,freezerhurtowner=0,lasermode;` (`RECON: GLOBAL.C:158`) and
  `extern char myname[32];` (`RECON: DUKE3D.H:305`); the tree defines
  `char  myname[2048] = "XDUKE";` (`G/global.c:210`) and declares `extern char  myname[2048];`
  (`G/duke3d.h:365`);
- `myname`, writers in the tree: `G/config.c:624`, `SCRIPT_GetString(...,"PlayerName",&myname[0])`
  (`RECON: CONFIG.C:598`), and `G/config.c:627`, `if( dummy ) strcpy(myname,_argv[dummy+1]);` for a
  switch of the command line (`RECON: CONFIG.C:601`); no other line of `Game`, `Engine` or
  `Platform` writes it;
- `myname`, readers in the tree: `G/game.c:7827`, `7829`, `7830` in `getnames`
  (`RECON: GAME.C:7878`, `7880`, `7881`), which stops at 10 characters where the source's loop stops
  at the end of the string; and `G/config.c:883`, `SCRIPT_PutString(...,"PlayerName",myname)`, which
  `RECON: CONFIG.C` has no line for (it names `PlayerName` once, at 598); a comment at
  `tools/trace/record.py:132` names the buffer;
- `myname`, what the sizes mean: the source's buffer is 32 bytes, so a name of 32 characters or more
  written by either writer runs past the end in the source and fits in the tree; the source's text
  of the buffer is empty at start, the tree's starts with `XDUKE`, which `getnames` uses when the
  config has no `PlayerName`. The EXE was not read.

**The change**, in the order of the table. Files: `G/global.c`, `G/duke3d.h`,
`tools/check/converge.txt`, `tools/check/global-units.txt` (new),
`tools/check/allowlist/global.c.txt` (new), `tools/check/converge.json`: six files and no other.

1. `G/global.c`: `uint8_t  tempbuf[2048], packbuf[576];` on one line (row 3);
   `char level_names[44][33],level_file_names[44][128];` on one line (row 4);
   `char  volume_names[4][33];` and `char  skill_names[5][33];` without initialiser, the comment
   after the first gone with it (row 5); the line of row 8,
   `uint8_t  networkmode = 255, movesperpacket = 1,gamequit = 0,playonten = 0,everyothertime;`, in
   place of the four lines there: the comment `// CTW - MODIFICATION`, the commented copy of the
   line, the line without `playonten` and the comment `// CTW END - MODIFICATION`; the definitions
   `uint8_t  conVersion = 13;` and `int BYTEVERSION_1_3 = 1; // for 1.3 demos (Not compatible)` out,
   each with the blank line after it.
2. `G/duke3d.h`: `extern uint8_t  conVersion;` out with the blank line after it;
   `extern int BYTEVERSION_1_3;` out; the line
   `extern uint8_t  stereo,eightytwofifty,playerswhenstarted,playonten,everyothertime;` in place of
   the four lines there (the `CTW` comment pair, the commented copy and the line without
   `playonten`).
3. `tools/check/global-units.txt`: one line, `(file)`, and no SPDX line: AGENTS.md section 12 gives
   data files none. `tools/check/converge.txt`: the row of `Game/src/global.c` gets the third
   column, `tools/check/global-units.txt`, two spaces after the second, which the header of that
   file calls the optional file of unit names to compare. This takes the 28 functions of
   `G/global.c` out of the comparison: a comparison loosened, which AGENTS.md section 2 rule 3
   forbids unless the issue asks for it and says why. Why: `RECON: GLOBAL.C` holds no function, so
   each of the 28 is compared with no text and no change of it can make it equal; what proves a
   library that comes without source is the EXE (AGENTS.md section 3), not `converge.py`. The 28
   stay simulation code where simulation code calls them, and every trace test still runs those a
   play reaches. The count of `global.c` is then the distance of the file's data from
   `RECON: GLOBAL.C`. M6-13 owns the 28 functions.
4. `tools/check/allowlist/global.c.txt`, two lines, each a row of the table below: the hash, one
   space, the reason, one space, the words. The hashes are those `converge.py` gives the two hunks
   after steps 1 to 3 (the hash of a hunk changes with any change of its text).

| Hash | Reason | Words |
|---|---|---|
| `f26ecc13d16841fc` | `type` | `RECON: GLOBAL.C:113: killit_flag, a flag, declared uint8_t apart from the char declaration of label, textptr, error and warning (AGENTS.md section 7)` |
| `a4b00411dddd0eb3` | `type` | `RECON: GLOBAL.C:118, 120: typebuf and music_fn, text, declared char apart from the uint8_t display_mirror, typebuflen and music_select (AGENTS.md section 7)` |

5. `tools/check/converge.json`: `python3 -B tools/check/converge.py --count`, run once: `global.c`
   37 to 4, the others as they are.

Not here: the bytes of `myname` (M3-33); `moustat` and the engine's names (M3-20); `BYTEVERSION_29`
and `118` (M3-31); the 28 functions and the seven lines of row 9 (M6-13); the demo and save formats
that read the names that stay (M6, M10); the shareware and 1.3D names of volumes and skills (M8-03,
M9-03). No comment is added and no other line of the two C files changes.

**The proof** (AGENTS.md section 5, a fix toward vanilla). No corpus line diverges before this
change, so none can match after it: the proof is the `RECON:` line of each row of the table, which
the pull request gives row by row beside the tree's line after the change, and `converge.py`, which
compares the two texts. No trace the port writes changes (row 3 of the table of
`docs/backlog/SKEPTIC.md`), and `python3 -B tools/trace/status.py --improved BASE` exits 1 with
`status.py: no line better than in BASE`, as that file says of a status file that is the base's.

**Measured.** By the drafting agent on 2026-12-20, on its commit `4927f6f` of this change on
`06b1b36` (the same change of the two C files, `converge.txt` and the unit list; its allowlist had
other words and a third line, for row 9): `covered.py 06b1b36 HEAD` exits 0 in 373 s: every line the
commit changes runs in a play or is not code. By the coordinator on 2026-12-27, GCC 16.2.1, on
`5ad4c45` and on the change of this text carried onto it (a local commit, never pushed), with
`LC_ALL=C`, an empty `TMPDIR` for each run and `build` up to date at each start, while an author
regenerated reference traces on the machine:

- The acceptance command on `5ad4c45`: exit 1 in 1 s, at its first `grep -x`:
  `converge.py Game/src/global.c` ends with `Game/src/global.c: 37 not allowed, 0 allowed` there,
  and a failing `grep -x` prints nothing.
- On the change, run twice: exit 0 in 167 s and 165 s; each prints
  `Game/src/global.c: 4 not allowed, 2 allowed`, `4`,
  `converge.py: the counts of tools/check/converge.json hold` and `100% tests passed out of 177`;
  `TMPDIR` was empty and `git status --porcelain` printed nothing after each.
- `converge.json`: `global.c` 37 to 4; no other count moves.
- `python3 -B tools/trace/script.py 1.5` on the change: `equal: 20 tables`, exit 0.
- `baseline.py --check 5ad4c45`: `baseline: not worse than 5ad4c45`, exit 0.
  `style.py --check 5ad4c45`: `style: not worse than` and the full hash, exit 0. `licences.py`:
  `licences: no finding in 379 files`, exit 0. `layers.py`: `layers: no finding in 114 files`, exit
  0. `status.py --improved 5ad4c45`: `status.py: no line better than in 5ad4c45`, exit 1.
  `status.py --all-equal`: exit 0.

**The warnings** (AGENTS.md section 6). `baseline.py --print` gives `Game/src/global.c warnings 34`
and `total long functions 123` on `5ad4c45` and on the change alike; no file gains a warning.

**Tested by the acceptance command**, each thing singly. The parts of the command are: A the first
`grep -x` (the count line of `converge.py`), B the second command (the four hashes of "What stays",
counted, `grep -x 4`), C `converge.py --check`, D `status.py --check`, E the build and the 177
tests. Each break is one change made alone on the coordinator's commit of this change and undone, on
2026-12-27, with a control before the first and after the last; "prints" is the last line of
`converge.py Game/src/global.c`, and for B the number `grep -c` prints.

- The joined declaration of `tempbuf` and `packbuf` (row 3): split in two lines again, A fails and
  `converge.py` prints `Game/src/global.c: 5 not allowed, 2 allowed`.
- The joined declaration of `level_names` and `level_file_names` (row 4): split again, A fails, same
  line.
- The initialisers of `volume_names` and `skill_names` are gone (row 5): `= {0}` put after
  `volume_names[4][33]` makes A fail with the same line; `= {0}` after `skill_names[5][33]`
  likewise.
- `playonten` is in the `networkmode` line (row 8): taken out, A passes (`4 not allowed, 2 allowed`)
  and B fails: `grep -c` prints 3.
- `conVersion` is gone (row 1): `uint8_t  conVersion = 13;` put back on the line before
  `int BYTEVERSION_27 = 27;`, A passes and B fails (`grep -c` prints 3). `BYTEVERSION_1_3` is gone:
  `int BYTEVERSION_1_3 = 1;` put back on the line before `int BYTEVERSION = 117;`, the same. A
  second `int BYTEVERSION_29 = 29;` put on that line, the same. This is why B is there: A alone does
  not see text put into a hunk that is already not allowed.
- The two allowlist lines: each removed in turn (the line of `killit_flag`, the line of `typebuf`),
  A fails and prints `Game/src/global.c: 5 not allowed, 1 allowed`; B prints 4.
- A line equal to the source stays equal: `respawnactortime=768` changed to `767`, A fails and
  prints `5 not allowed, 2 allowed`.
- The hunk of `moustat` (row 2): `uint8_t moustat;` added on the line after
  `short spriteq[1024],spriteqloc,spriteqamount=64;`, A passes and B fails (`grep -c` prints 3).
- The hunk of `myname` (row 8): `"XDUKE"` changed to `"XDUKF"`, A passes and B fails (`grep -c`
  prints 3).
- The hunk of row 9: `ApogeePath[256]` changed to `ApogeePath[257]`, A passes and B fails (`grep -c`
  prints 3).
- The unit list: the third column of the `global.c` row of `converge.txt` taken out, A fails and
  prints `Game/src/global.c: 32 not allowed, 2 allowed`.
- The committed count: `converge.json` with `global.c` 5 for 4, C fails and prints
  `Game/src/global.c: 4 not allowed, committed 5`, exit 1.
- The names the program reads are still defined, E (`cmake --build build -j8`, exit 2,
  `collect2: error: ld returned 1 exit status`): the line `uint8_t  tempbuf[2048], packbuf[576];`
  taken out of `G/global.c` gives 15 lines `undefined reference to` for `tempbuf` and 7 for
  `packbuf`; the line of `level_names` and `level_file_names` taken out gives 9 for `level_names`
  and 5 for `level_file_names`.
- The 177 tests: no change of this issue is read by one of them (declarations); the part E shows
  only that the tree builds and plays as before.

**Not tested by it**: the `extern` lines of `G/duke3d.h` (`conVersion`, `BYTEVERSION_1_3` out,
`playonten` back): an `extern` with no definition and no reader compiles and links, so no part of
the command sees one put back or left out; what a start of 1.3D shows in the menus without the
initialisers of `volume_names` and `skill_names` (`RECON: GLOBAL.C:62-63` has none): no corpus play,
frame test or command of the tree reads the names, and nothing starts the CON of 1.3D before M8;
that nothing reads `playonten` (`RECON: GLOBAL.C:159`); D, `status.py --check`, does not read
anything this issue changes. `covered.py` shows every changed line runs or is not code. The words of
the two allowlist lines after the reason: `converge.py` reads the hash and the reason.

**Decided by the coordinator**, 2026-12-27; the owner may overturn each.

- Row 9 stays not allowed (the drafting agent's text allowed it as `platform`).
- The unit list of step 3, which takes the 28 functions out of the comparison, with M6-13 as their
  owner.
- `status.py --check` stays in the command, as in the commands of M3-14 to M3-17, though it reads
  nothing this issue changes.
- M3-33 and M6-13 are filed as stubs with this text. M3-31, M3-32 and M3-18 are filed as stubs too,
  each with its header and goal: the coordinator measures each on the tree its predecessor leaves
  and then files its text.

**Sentences elsewhere it overtakes**: the row of the table of M3-11 on `G/global.c:59-68` and the
row of M3-12 on the `BYTEVERSION_*` variables (each has a note of this day); the stub of M3-18 that
stood before.

**Started on `2aa9ce5`**, 2026-12-27; its code is the code of `5ad4c45`. Pull request 243 (M5-02)
was merged while the author worked: the label list of the command plays 180 tests on a tree that has
it.

**Seen by its review** (pull request 251 on the head `37b8ecf`, accepted and merged as `266194d`),
2026-12-27: nothing against the change. The command by the coordinator on `master` at `266194d`:
exit 0 once, in 251 seconds, with `Game/src/global.c: 4 not allowed, 2 allowed`, `4`,
`converge.py: the counts of tools/check/converge.json hold` and `100% tests passed out of 180`;
`git status` clean and `TMPDIR` empty after it.

- 19 breaks, none survives: 18 are this text's, each seen by the part and with the line this text
  gives. The 127 traces the port writes are the same bytes on the base and on the head.
  `build-clang` and `build-uchar` 174 of 174, `build-mingw` under Wine 166 of 166. In the merged
  tree the command passes with 180 tests, `ctest -L exeframe` with 3 of 3, and
  `tools/frame/status.py --check` exits 0.
- The last thing under "Tested by the acceptance command", the 177 tests, names no change: it is a
  sentence for "Not tested by it" (`docs/backlog/SKEPTIC.md`, pull request 232). The review picked a
  break of its own, the constant `krand` adds, 2 for 1: 130 of 177 tests fail.
- The break "a second `int BYTEVERSION_29 = 29;`" does not compile
  (`redefinition of 'BYTEVERSION_29'`, build exit 2), so the whole command stops at its build: "A
  passes, B fails, 3" holds of the two parts run alone, which is how `docs/backlog/SKEPTIC.md`
  judges such a line (pull request 242).
- The diff of the pull request is byte for byte the change the coordinator had carried onto
  `5ad4c45`.
- Not checked by the review: the base and the merged tree in the three other build directories; what
  "Not tested by it" lists; of the sentences on who reads and writes the names that stay, more than
  that `conVersion`, `BYTEVERSION_1_3` and `CTW` are in neither file, that no line reads
  `playonten`, and that nothing defines `PLATFORM_DOS`.

## M3-31 The weapon order is the config's, as the 1.5 source has it

- Kind: fix
- Depends: M1-16, M3-12, M3-30
- Traces: unchanged: with one player the demo copy that goes (it runs in every corpus play) puts the ten numbers of `ud.mywchoice` into `ud.wchoice[0]`, and the code that comes reads the config into `ud.wchoice[0]` itself, the same ten numbers; the bots are in no corpus line (all are one player); every line of `tests/corpus-status.txt` stays as it is
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py Game/src/premap.c | grep -x "Game/src/premap.c: 59 not allowed, 0 allowed" && ! python3 -B tools/check/converge.py Game/src/premap.c | grep -E "^Game/src/premap.c resetpspritevars (859fa8d8db36f11c|3afd9ff076cf3133)" && ! grep -rn "mywchoice\|BYTEVERSION_29\|BYTEVERSION_118" Game/src && python3 -B tools/check/converge.py --check && python3 -B tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: the weapon order of the player is `ud.wchoice[0]`, read from the config and set by the digits
of the switch `-u` as `RECON:` has it, and `resetpspritevars` copies nothing and names no bot. The
count of `premap.c` in `tools/check/converge.json` falls from 61 to 59. The stub of M3-18 that stood
before M3-30 said that `FIX_00080` goes; this issue is that, with the edits it needs in four more
files.

This issue is for the author who has read AGENTS.md and this text and nothing else.

**What the tree has**, at `266194d`, the `master` of 2026-12-27 with M3-30 (pull request 251)
merged. The drafting agent measured on 2026-12-20 on `06b1b36` (GCC 16.2.1); the coordinator carried
its change onto `266194d` and measured again ("Measured"), and the line numbers of `G/` here are
those of `266194d`. `G/` is `Game/src/`; `RECON:` is `build/refs/recon` after
`sh tools/check/fetch_refs.sh`. Each `RECON:` line cited was read with the preprocessor lines above
it. None lies under `WW2`, `EDUKE` or `NAM`, apart from `RECON: GAME.C:7524-7533`, cited under "Not
here": they are the `#else` (7523) of `#ifdef EDUKE` (7512) inside `#if 1` (7510), and the 1.5 build
defines none of the three names (`RECON: MAKEFILE:56-57`), so it compiles them.

- `converge.py Game/src/premap.c` prints `61 not allowed, 0 allowed`; `converge.json` holds 61 for
  `premap.c`.
- `G/duke3d.h:384` declares the fields `mywchoice[MAX_WEAPONS]`, `wchoice[MAXPLAYERS][MAX_WEAPONS]`
  and `playerai` on one line; `RECON: DUKE3D.H:327` has
  `int32 wchoice[MAXPLAYERS][MAX_WEAPONS],playerai;`. The tree's field `mywchoice` holds the order
  of the config: it is read and written in `G/config.c:678-694`, `872`, set by `-u` in
  `G/game.c:7448-7457` and copied by `getnames` (`G/game.c:7890-7891`). The source reads and writes
  `ud.wchoice[0]` in each place: `RECON: CONFIG.C:636-652`, `754` (the writer takes
  `ud.wchoice[myconnectindex]`), `RECON: GAME.C:7490-7499`, `7905-7906`.
- `G/premap.c:1077-1100` (`BOT_MAX_NAME`, `bot_used`, `bot_names`) and `1134-1165` (`FIX_00080`,
  `FIX_00076`) are in `resetpspritevars`; `RECON: PREMAP.C:1161-1164` has `resetplayerstats(0);` and
  the `memcpy` of `ps[0]` into the other players, and nothing of either block.
- The block reads `ud.playing_demo_rev` and the names `BYTEVERSION_27`, `_28`, `_29`, `_116`, `_117`
  and `_118`. After this change nothing reads `ud.playing_demo_rev`:
  `grep -rn playing_demo_rev Game/src` finds the store `G/game.c:8556`, the two clears `8862`,
  `8867`, the clear `G/config.c:256` and the field, which M3-19 and M6-05 own (the table of M3-12).
  And nothing reads `BYTEVERSION_29` or `BYTEVERSION_118`, which `G/global.c:63-64` define and
  `G/duke3d.h:117`, `120` declare. The other four names keep their readers (`G/config.c:574-577`,
  `G/game.c:616`).
- `converge.py` hashes: `resetpspritevars 859fa8d8db36f11c` (the bot names) and
  `resetpspritevars 3afd9ff076cf3133` (the two blocks). The tool prints three more hunks of that
  unit, `da82938696170075`, `cdc2d5dd633b8db1` and `ff148baaddc4aa91`: the source's `circ`,
  `firstx` and `firsty`, which the tree has as comments. They are M3-18's, and this issue leaves
  them as they are.

**What the original does**, hunk by hunk. Class as in M3-30.

| # | Unit | Hash | G/ | What differs | Class | End | RECON: |
|---|---|---|---|---|---|---|---|
| 1 | resetpspritevars | 859fa8d8db36f11c | 1077-1100 | table of 20 bot names, `bot_used` | 4 | goes | 1126-1160: none |
| 2 | resetpspritevars | 3afd9ff076cf3133 | 1134-1165 | `memcpy` of `ud.mywchoice` (`FIX_00080`), the demo test on `BYTEVERSION_*`, bot names by `rand()` and `fakeplayer` (`FIX_00076`) | 4 | goes | 1161-1164 |

- Row 2 reads `ud.mywchoice` (the config order), writes `ud.wchoice[0]` and `ud.wchoice[i]` for
  every player of a demo, and calls `rand()` for each bot: the source's text has none of it.
  `RECON: ACTORS.C:236` reads `ud.wchoice[snum][i]`, so the order is simulation state:
  `checkavailweapon` takes the next weapon by it. AGENTS.md section 7 has `rand()` called exactly
  where the EXE calls it (M5-18 makes it the EXE's generator): a call the source does not make
  changes the sequence a later `rand()` sees.
- Reached, measured by the drafting agent on `06b1b36` with a coverage build of that commit, whose
  `premap.c` is the one of `266194d` (`covered.py` played the three shipped demos, the 120 replays
  and the own demos; the figures are gcov's counts over 127 plays): the test
  `if(numplayers<2 && !(g&MODE_DEMO))` (`G/premap.c:1135`) ran 127 times and its `memcpy` (1136)
  never: every corpus play is a demo. The test on `ud.playing_demo_rev` (1138-1143) ran 127 times
  and its `for` (1144) 254 times: **the copy for a demo ran in every corpus play**, 127 times
  (1145). So this change is proved by the corpus for one player: the ten numbers `wchoice[0]` holds
  after the change are the ones the copy put there before, and all 124 lines of
  `tests/corpus-status.txt` stay `equal`. The bot block (1148-1163) ran its test 127 times and
  nothing inside it: no play has a second player.

**What stays**: nothing of `premap.c` in this issue; 59 hunks are left in the file for M3-32 and
M3-18.

**The change**, in the order of the table. Files: `G/premap.c`, `G/config.c`, `G/game.c`,
`G/duke3d.h`, `G/global.c`, `tools/check/converge.json`.

1. `G/premap.c`: lines 1077-1100 (`#define BOT_MAX_NAME 20`, the line of `bot_used`, the 20 lines of
   `bot_names` and the two blank lines after them) and 1134-1165 (the comment `// FIX_00080: ...`,
   the `if` with its `memcpy`, the `if` on `ud.playing_demo_rev` with its `for`, the comment
   `// FIX_00076: ...`, the `if` with its `for`, and the blank line after it) out; nothing else of
   the file changes.
2. `G/config.c`: `ud.mywchoice[` becomes `ud.wchoice[0][` on the 12 lines of 678-694 that have it,
   and the writer at 872 takes `ud.wchoice[myconnectindex][dummy]` as `RECON: CONFIG.C:754`.
   `G/game.c`: `ud.mywchoice[` becomes `ud.wchoice[0][` at 7448, 7455, 7457, 7890 and 7891.
   `G/duke3d.h:384`: `mywchoice[MAX_WEAPONS],` out. No other change in these files.
3. `G/global.c:63-64` (`BYTEVERSION_29`, `BYTEVERSION_118`) with the blank line after them, and
   `G/duke3d.h:117`, `120` (their `extern`) out.
4. `tools/check/converge.json`: `python3 -B tools/check/converge.py --count`, run once: `premap.c`
   61 to 59.

Not here: `ud.playing_demo_rev` and the writers of it (M3-19, M6-05); the other four `BYTEVERSION_*`
(M6-02 to M6-04, M10); the netplay packet 9 that sends the order (M10); the cache functions (M3-32);
the rest of `premap.c` (M3-18). And the switch `-u` without digits: after
`puts("Using default weapon orders.");` the source sets `ud.wchoice[0][0]` to `[9]` to 3, 4, 5, 7,
8, 6, 0, 2, 9, 1 (`RECON: GAME.C:7524-7533`), so that `CONFIG_ReadSetup`, which runs later
(`RECON: GAME.C:8238`, `8290`, `7804`) and reads the keys `WeaponChoice0` to `9` only where the
first two numbers are 0 (`RECON: CONFIG.C:636-654`), leaves the order of the config unread. The tree
has the `puts` and no assignment (`G/game.c:7464`), so with `-u` alone it reads the config's order.
That is M6-05's, which reads the config both ways and has a note of this day: no test of this issue
starts the port with `-u`.

**The proof.** As in M3-30: no corpus line diverges before, so none can match after; the proof is
the `RECON:` line of each row and `converge.py`. `status.py --improved` with the base of the branch
exits 1 with `no line better than`.

**Measured** by the coordinator on 2026-12-27, GCC 16.2.1, on the drafting agent's change carried
onto `266194d` (a commit of the coordinator's, not pushed), with other agents building and playing
on the machine. The runs were made while pull request 251 was in review, on a local merge of its
head with the `master` of then: outside `docs/` that merge holds the files of `266194d`, byte for
byte (`git diff --stat`). The drafting agent's first version of the second part of the command ended
with a space after the closing parenthesis, which no line of `converge.py` has, so the part could
not fail; the command of this text is the fixed one, and every figure here was taken with it.

- The acceptance command on `266194d`: exit 1 in 6 s, at its first `grep -x` (`converge.py` prints
  `Game/src/premap.c: 61 not allowed, 0 allowed` on that commit; a failing `grep -x` prints nothing
  itself).
- On the change, run twice, the second time on what the first left: exit 0 in 240 s and 270 s; both
  print `Game/src/premap.c: 59 not allowed, 0 allowed`,
  `converge.py: the counts of tools/check/converge.json hold` and `100% tests passed out of 183`;
  entries left in the empty `TMPDIR` 0 and `git status` lines 0 after each. The number of tests is
  the tree's, and other merges move it.
- `converge.json`: `premap.c` 61 to 59.
- `baseline.py --check 266194d`: not worse, exit 0. `style.py --check 266194d`: exit 0.
  `licences.py` and `layers.py`: no finding, exit 0. `status.py --check`: exit 0.
  `status.py --improved 266194d`: `no line better than in 266194d`, exit 1. `converge.py --check`:
  counts hold, exit 0.
- `covered.py`, run by the drafting agent on its own commit of this change over `06b1b36` (the five
  files are the same there but for line numbers of `global.c` and `duke3d.h`): exit 1 in 359 s,
  listing five lines, which are under "Not tested". The coordinator did not run it again.

**The warnings** (`baseline.py --print`). `Game/src/premap.c` 23 before, 21 after (the bot-name
block). `config.c` 13, `game.c` 337 and `global.c` 34 as before; the count of long functions 123 and
123.

**Tested by the acceptance command**, each thing singly. The parts: A the count line of
`converge.py Game/src/premap.c` (`grep -x`), B the `!` `grep -E` of the two hashes of
`resetpspritevars`, C the `! grep -rn` of the three names, D `converge.py --check`, E
`status.py --check`, F the build and the tests. Each break is one change made alone on the change
and undone; the coordinator made each on 2026-12-27.

- The bot names are gone (row 1): the 24 lines put back where they stood, before the call of `EGS`
  in `resetpspritevars`. A fails and prints `Game/src/premap.c: 60 not allowed, 0 allowed`; B fails
  too and prints `Game/src/premap.c resetpspritevars 859fa8d8db36f11c`.
- The blocks of `FIX_00080` and `FIX_00076` are gone (row 2): the 32 lines put back where they
  stood, before `if(ud.recstat != 2) for(i=0;i<MAXPLAYERS;i++)`. A fails and prints
  `Game/src/premap.c: 60 not allowed, 0 allowed`; B fails too and prints
  `Game/src/premap.c resetpspritevars 3afd9ff076cf3133`, and C prints the five lines of the block
  that hold a name (three hold `mywchoice`, one `BYTEVERSION_29` and one `BYTEVERSION_118`).
- Both rows together, the `premap.c` of `266194d`: A prints
  `Game/src/premap.c: 61 not allowed, 0 allowed` and B prints both hashes.
- `mywchoice` is not a field: `mywchoice[MAX_WEAPONS],` put back in `G/duke3d.h` before `wchoice`, C
  fails and prints the line of the three fields, `Game/src/duke3d.h:382:` before it.
- `BYTEVERSION_29` and `BYTEVERSION_118` are gone, one break per place. `extern int BYTEVERSION_29;`
  put back in `G/duke3d.h` on the line before `extern int BYTEVERSION_116;`: C fails and prints
  `Game/src/duke3d.h:117:extern int BYTEVERSION_29;`. `extern int BYTEVERSION_118;` put back there:
  C prints `Game/src/duke3d.h:117:extern int BYTEVERSION_118;`. `int BYTEVERSION_29 = 29;` put back
  in `G/global.c` on the line before `int BYTEVERSION = 117;`: C prints
  `Game/src/global.c:63:int BYTEVERSION_29 = 29;`. `int BYTEVERSION_118 = 118;` put back there: C
  prints `Game/src/global.c:63:int BYTEVERSION_118 = 118;`.
- The config and the command line use `ud.wchoice[0]`, one break per place, F
  (`cmake --build build -j8`, exit 2). `ud.mywchoice[0] = 3;` for `ud.wchoice[0][0] = 3;` in the
  reader gives a line that starts with
  `config.c:680:11: error: 'struct user_defs' has no member named 'mywchoice'`;
  `ud.mywchoice[dummy]` in the writer gives `config.c:872:54: error:` with the same words;
  `ud.mywchoice[j]` for `ud.wchoice[0][j]` on the line with `*c-'0'` of the switch `-u` gives
  `game.c:7448:36: error:` with the same words; `ud.mywchoice[i]` for `ud.wchoice[0][i]` on the line
  of `buf[l]` in `getnames` gives `game.c:7891:36: error:` with the same words.
- The default weapon order is the config's, F (the tests): `ud.wchoice[0][2] = 5;` changed to `= 1;`
  in the default order of `G/config.c`: `ctest` with the label list of the command exits 8 in 194 s,
  `97% tests passed, 6 tests failed out of 183`: `exeframe_1.5/demo3`, `frames_1.5/demo3`,
  `trace_1.5/demo3`, `trace_1.5/demo1@E4L5`, `trace_1.5/demo2@E4L4` and `trace_1.5/demo2@E4L6` fail.
- The committed count: `converge.json` with `premap.c` 60 for 59, D fails and prints
  `Game/src/premap.c: 59 not allowed, committed 60`, exit 1.

**Not tested by it**, the five lines `covered.py` lists (the line numbers are those of the change on
`266194d` too), no play reaches them: `G/game.c:7448`, `7455`, `7457`, the switch `-u` of the
command line (`RECON: GAME.C:7490-7499`), and `7890`, `7891`, the weapon order `getnames` copies for
the netplay packet 9 (`RECON: GAME.C:7905-7906`). The break of `getnames` above is the build's only.
That a second player and the bots of `FIX_00076` are gone from `resetpspritevars`: no play has a
second player (`RECON: PREMAP.C:1161-1164`). That the config writer saves
`ud.wchoice[myconnectindex]` (`RECON: CONFIG.C:754`): the writer runs at the exit of a game, which
no test plays. `covered.py` measures the files of `tools/check/simfiles.txt`, and `G/config.c` is
not one: of the 13 lines of step 2 in that file it says nothing. E, `status.py --check`, does not
read anything this issue changes.

**Decided by the coordinator**, 2026-12-27; the owner may overturn each.

- The ten lines of the switch `-u` without digits are not put back here but in M6-05, where a test
  can start the port with a config and read the order back.
- `status.py --check` stays in the command, as in M3-30.
- The label `exeframe` is in the label list of the command: the frame tests exist since M5-02 (pull
  request 243), and the weapon a player holds is drawn.
- `docs/evidence/1a-departures.md`, which names `FIX_00080` at `G/premap.c:1136`, is the record of
  what was measured then and does not change.

**Sentences elsewhere it overtakes**: the rows of the table of M3-12 that give the block of
`FIX_00080` and the `BYTEVERSION_*` variables to M3-18, and the sentence of M3-19 that waits for
M3-18 to remove the last reader of `ud.playing_demo_rev` (each has a note of this day): it is this
issue that removes it.

**Started on `0dfbb45`**, 2026-12-27; its files outside `docs/` are those of `266194d`.

**Settled after the author's report**, 2026-12-27, three sentences of this text, each marked above:
the three other hunks of `resetpspritevars`, which the first text did not name (the author's brief
said to stop at a hunk of that unit the table does not hold; the author went on and said so, which
was right: the three are not this issue's); the five lines part C prints for the break of row 2,
where the first text said three; and what `covered.py` does not measure.

**Seen by its review** (pull request 254 on the head `6d0ba78`, accepted and merged as `883d150`),
2026-12-27: nothing against the change. The command by the coordinator on `master` at `883d150`:
exit 0 once, in 185 seconds, with `Game/src/premap.c: 59 not allowed, 0 allowed`,
`converge.py: the counts of tools/check/converge.json hold` and `100% tests passed out of 184`;
`git status` clean and `TMPDIR` empty after it.

- 14 breaks, none survives, each seen by the part and with the line this text gives. The break of
  row 2 does not compile once the field is gone, so the whole command stops at its build: the parts
  A, B and C run alone judge it, as this text words it.
- The 127 traces the port writes are the same bytes on the base and on the head. `covered.py` lists
  the five lines of "Not tested by it" and no other. `build-clang` and `build-uchar` 177 of 177,
  `build-mingw` under Wine 168 of 168, `exeframe` 3 of 3 in each. Pull request 252 (M5-18) was
  merged under the review: in the merged tree the command passes with 184 tests.
- The source, read by the review with every `#if`, `#else` and `#endif` from line 1: no block is
  open at the lines this text cites, and each of the 18 changed lines of `config.c` and `game.c` is
  its source line, white space out, but for the older cast `(uint8_t )` of `G/game.c:7891` where
  `GAME.C:7906` has `(char)`.
- Two faults of this text, neither touching the change. It says `GAME.C:7905-7906` lie after "the
  `#endif` (7898)": that `#endif` is line 7899, the block `#if (APPVER_DN3DREV < AV_DR_DN3D15)` is
  7896-7899. The paragraph "Settled after the author's report" says its three sentences are "each
  marked above": no mark stands in the text.
- Three sentences of the pull request's text are inexact (the line number above, a range of
  `PREMAP.C` narrower than the row's, a quotation of this text from before it was settled): notes,
  by the bound under the table of `docs/backlog/SKEPTIC.md`.
- Not checked by the review: `build-clang` on the base; the other build directories in the merged
  tree; the port started with `-u`, with a second player, or to the exit of a game ("Not tested by
  it").

## M3-32 The cache functions are the 1.5 source's

- Kind: fix
- Depends: M1-16, M3-31
- Traces: unchanged: `cacheit` and `docacheit` have always been called one after the other (two places), and the fused function runs the same statements in the same order; `cachedebug` is written 0 and read by nothing in the tree; every line of `tests/corpus-status.txt` stays as it is
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py Game/src/premap.c | grep -x "Game/src/premap.c: 55 not allowed, 0 allowed" && ! python3 -B tools/check/converge.py Game/src/premap.c | grep -E "^Game/src/premap.c (docacheit |cacheit (306e9cd3715cd5e6|35222fc214d1c1df)|enterlevel (52e9db96b665fd97|de4e59af34656747))" && ! grep -rn "docacheit" Game/src && python3 -B tools/check/converge.py --check && python3 -B tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `cacheit` is one function, as the 1.5 build has it, and `enterlevel` sets `cachedebug` as the
source does. The count of `premap.c` in `tools/check/converge.json` falls from 59 to 55.

This issue is for the author who has read AGENTS.md and this text and nothing else.

**What the tree has**, at `883d150`, the commit that merged M3-31 (pull request 254). The drafting
agent measured on 2026-12-20 on `06b1b36` (GCC 16.2.1); the coordinator carried its change onto
`883d150` and measured again ("Measured"), and the line numbers of `G/` and `E/` here are those of
`883d150`. `G/` is `Game/src/`, `E/` is `Engine/src/`; `RECON:` is `build/refs/recon` after
`sh tools/check/fetch_refs.sh`, and the engine of the 1.5 EXE is `build/refs/recon-build/ENGINE.C`
with `LIBVER_BUILDREV` 19961112, as `converge.py` sets it. Each line cited was read with its
preprocessor block: `RECON: PREMAP.C:338-345`, `1506-1508` and `MENUES.C:525-529` are
`#if (APPVER_DN3DREV < AV_DR_DN3D15)`, which the 1.5 build does not take; the other lines cited are
in the 1.5 text.

- `converge.py Game/src/premap.c` prints `59 not allowed, 0 allowed`; `converge.json` holds 59.
- `G/premap.c:279-320` is `cacheit`, which ends after the loop over the sprites (`}` at 320), and
  `322-338` is `docacheit`, a function of its own that loads the tiles `gotpic` marks, calls
  `getpackets()` every 8 tiles and clears `gotpic`. `RECON: PREMAP.C:338-345` makes the second
  function exist in the builds before 1.5 only: in 1.5 its loop is the end of `cacheit`
  (`RECON: PREMAP.C:347-359`), and the source says so in a comment ("Function were fused in 1.5").
- `docacheit` is called by `G/premap.c:1497` and `G/menues.c:452`, each on the line after
  `cacheit()`, and declared in `G/premap.h:14`. `RECON: PREMAP.C:1505-1508` and `MENUES.C:524-526`
  call `cacheit()` alone in 1.5; the source has no other call of either function.
- `cachedebug` is not in the tree (`grep -rn cachedebug Game Engine` finds nothing).
  `RECON: PREMAP.C:1500` sets it to 0 in `enterlevel`, and `RECON: DUKE3D.H:532` declares it,
  `extern char cachedebug,earthquaketime;`. The 1.5 engine defines it `char cachedebug = 0;`
  (`build/refs/recon-build/ENGINE.C:4090-4092`, under `#if (LIBVER_BUILDREV >= 19960427L)`; the
  definition of line 317 is for the engines before), and `loadtile` prints the number of a tile when
  it is set (`build/refs/recon-build/ENGINE.C:4120`). The tree's `loadtile` (`E/tiles.c:112`) does
  not print.

**What the original does**, hunk by hunk. Class as in M3-30.

| # | Unit | Hash | G/ | What differs | Class | End | RECON: |
|---|---|---|---|---|---|---|---|
| 1 | cacheit | 306e9cd3715cd5e6 | 320-338 | the loop of tiles is a function of its own, `docacheit` | 4 | goes | 338-358 |
| 2 | cacheit | 35222fc214d1c1df | 336-338 | the end of that loop and the closing brace | 4 | goes | 357-359 |
| 3 | docacheit | 1b275826b66a6a96 | 322-338 | a function that 1.5 does not have | 4 | goes | 338-345 |
| 4 | enterlevel | de4e59af34656747 | 1497 | the call `docacheit();` | 4 | goes | 1506-1508 |
| 5 | enterlevel | 52e9db96b665fd97 | 1492 | `cachedebug = 0;` missing | 5 | comes back | 1500 |

Counts: class 4: 4 hunks (1 to 4); class 5: 1 (5). After this issue hunk 1 and 2 are replaced by one
hunk that is not allowed because it holds the engine's `tiles[]` form (`cacheit 042a9121ff671b13`,
the line `if ( ( gotpic [ ... ] ) && tiles [ i ] . data == NULL )`, which M3-20 owns), 3, 4 and 5
are gone: 59 to 55.

- Rows 1 to 4: no sprite or tile is loaded differently. The statements of `docacheit` run at the end
  of `cacheit`, after the loop over the sprites, in the same order; there is no other caller of
  either function (`grep -rn "cacheit()" Game/src` finds the two places). `getpackets()` is called
  by the fused loop where the old function called it. The loop then runs with the `short i,j;` of
  `cacheit` (`G/premap.c:281`, `RECON: PREMAP.C:300`) where `docacheit` had `int32_t i,j;`: `i`
  stays under `MAXTILES` (9216, `E/build.h:15`) and `j` counts the tiles loaded, at most as many.
- Row 5: the variable is read by the engine's `loadtile` in the source only. The tree's engine has
  no such read, so the store changes nothing the tree does; it makes the line equal to the source.
  The variable is defined once, in the engine file that holds `loadtile`, as the reference engine
  does, with the project's spelling of the source's `char`, `u8` (AGENTS.md sections 7 and 8):
  `style.py --check` counts the lines of a file that spell a type otherwise, and the count may only
  fall. The `extern` of `G/duke3d.h:644` keeps the `uint8_t` its line has; `u8` is that type
  (`Platform/src/plat_types.h:20`).
- `loadplayer` (`G/menues.c:451-452`): the second call goes, as `RECON: MENUES.C:524-526`;
  `MENUES.C` is not in `converge.txt`.

**The change.** Files: `G/premap.c`, `G/premap.h`, `G/menues.c`, `G/duke3d.h`, `E/tiles.c`,
`tools/check/converge.json`.

1. `G/premap.c`: the lines 320-325 (`}`, blank, `void docacheit(void)`, `{`, `    int32_t i,j;`,
   blank) go, so that `    j = 0;`, the loop `for(i=0;i<MAXTILES;i++)` and
   `clearbufbyte(gotpic,sizeof(gotpic),0L);` follow the loop over the sprites inside `cacheit`; two
   of the three blank lines after its last `}` go, so that one stays before `void xyzmirror`, as
   `RECON: PREMAP.C:359-361`; `    docacheit();` (1497) out of `enterlevel`; `    cachedebug = 0;`
   on the line before `    automapping = 0;` (1492), as `RECON: PREMAP.C:1500-1501`.
2. `G/premap.h`: `void docacheit(void);` out. `G/menues.c`: `     docacheit();` out of `loadplayer`.
3. `E/tiles.c`: before `void loadtile(short tilenume)` (112) two lines and a blank line. The two
   lines, word for word, are in the table under this list. No other change in the engine.
   `G/duke3d.h:644`: `cachedebug,` is added in the line `extern uint8_t  earthquaketime;`, which
   becomes the third line of the table (`RECON: DUKE3D.H:532`).
4. `tools/check/converge.json`: `python3 -B tools/check/converge.py --count`, run once: `premap.c`
   59 to 55.

| File | Line, word for word |
|---|---|
| `E/tiles.c` | `// build/refs/recon-build/ENGINE.C:4091, under LIBVER_BUILDREV >= 19960427L; read at 4120, not here.` |
| `E/tiles.c` | `u8 cachedebug = 0;` |
| `G/duke3d.h` | `extern uint8_t  cachedebug,earthquaketime;` |

What the comment says, held against the source by the coordinator: line 4091 of
`build/refs/recon-build/ENGINE.C` is `char cachedebug = 0;`, line 4090 is
`#if (LIBVER_BUILDREV >= 19960427L)`, line 4120 is `if (cachedebug) printf("Tile:%ld\n",tilenume);`
in `loadtile`, and the tree's `loadtile` has no such line.

Not here: the print of `loadtile` that `cachedebug` guards (engine, M3-20); the other hunks of
`premap.c` (M3-18). And `if(music_changed == 0)` (`G/menues.c:454`), two lines under the call that
goes: the source has it inside the same `#if` (`RECON: MENUES.C:525-529`), so the 1.5 build sets
`music_select` in `loadplayer` whether or not the music had changed (`RECON: MENUES.C:530`), and the
tree does not. That is M6-03's, which loads a game, and it has a note of this day: no test of this
issue loads one.

**The proof.** As in M3-30. For `cachedebug`, `RECON: PREMAP.C:1500` and
`build/refs/recon-build/ENGINE.C:4090-4092` (read with the `#if` above it). `status.py --improved`
with the base of the branch exits 1 with `no line better than`.

**Measured** by the coordinator on 2026-12-27, GCC 16.2.1, on the drafting agent's change carried
onto `883d150` (a commit of the coordinator's, not pushed) with the two lines of `E/tiles.c` as the
table gives them, and with other agents building and playing on the machine. The runs were made on a
stand-in of the coordinator's, `c1107a3` with the head of pull request 254 merged: outside `docs/`
it holds the files of `883d150`, byte for byte (`git diff --stat`).

- The acceptance command on `883d150`: exit 1 in 34 s, at its first `grep -x` (`converge.py` prints
  `Game/src/premap.c: 59 not allowed, 0 allowed` on that commit).
- On the change, run twice, the second time on what the first left: exit 0 in 211 s and 181 s; both
  print `Game/src/premap.c: 55 not allowed, 0 allowed`,
  `converge.py: the counts of tools/check/converge.json hold` and `100% tests passed out of 184`;
  entries left in the empty `TMPDIR` 0 and `git status` lines 0 after each. The number of tests is
  the tree's, and other merges move it.
- `converge.json`: `premap.c` 59 to 55.
- `baseline.py --check 883d150`: not worse, exit 0. `style.py --check 883d150`: exit 0.
  `licences.py` and `layers.py`: no finding, exit 0. `status.py --check`: exit 0.
  `status.py --improved 883d150`: `no line better than in 883d150`, exit 1. `converge.py --check`:
  counts hold, exit 0.
- `covered.py`, run by the drafting agent on its own commit of this change over `06b1b36`: exit 0 in
  388 s: every changed line runs or is not code. The coordinator did not run it again.

**The warnings** (`baseline.py --print`). `Game/src/premap.c` 21 before, 21 after;
`Engine/src/tiles.c` 29 and 29; the count of long functions 123 and 123.

**Tested by the acceptance command**, each thing singly. The parts: A the count line of
`converge.py Game/src/premap.c` (`grep -x`), B the `!` `grep -E` of the hashes of `docacheit`,
`cacheit` and `enterlevel`, C the `! grep -rn docacheit Game/src`, D `converge.py --check`, E
`status.py --check`, F the build and the tests. Each break is one change made alone on the change
and undone; the coordinator made each on 2026-12-27.

- `cacheit` is one function (rows 1 to 3): the six lines of step 1 put back before `    j = 0;`. A
  fails and prints `Game/src/premap.c: 57 not allowed, 0 allowed`; B fails too and prints the hunks
  `cacheit 306e9cd3715cd5e6`, `cacheit 35222fc214d1c1df` and `docacheit 1b275826b66a6a96`; C prints
  `Game/src/premap.c:322:void docacheit(void)`. With the whole `premap.c` of `883d150` put back A
  prints `Game/src/premap.c: 59 not allowed, 0 allowed`.
- `enterlevel` stores `cachedebug = 0;` (row 5): the line taken out, A fails and prints
  `Game/src/premap.c: 56 not allowed, 0 allowed`, and B prints
  `Game/src/premap.c enterlevel 52e9db96b665fd97`.
- Nothing calls or declares `docacheit`, one break per place: `    docacheit();` put back on the
  line after `    cacheit();` of `enterlevel` (row 4), A prints
  `Game/src/premap.c: 56 not allowed, 0 allowed`, B prints
  `Game/src/premap.c enterlevel de4e59af34656747` and C prints
  `Game/src/premap.c:1490:    docacheit();`; the declaration `void docacheit(void);` put back in
  `G/premap.h` before `void clearfifo(void);`, C prints
  `Game/src/premap.h:14:void docacheit(void);`; the call put back in `loadplayer` of `G/menues.c` on
  the line after `cacheit();`, C prints `Game/src/menues.c:452:     docacheit();`.
- The engine defines `cachedebug` and the game declares it, F (`cmake --build build -j8`, exit 2):
  the line `u8 cachedebug = 0;` taken out of `E/tiles.c` gives one line `undefined reference to` for
  `cachedebug` and `collect2: error: ld returned 1 exit status`; `cachedebug,` taken out of the
  `extern` line of `G/duke3d.h` gives a line that holds
  `Game/src/premap.c:1484:5: error: 'cachedebug' undeclared`, after the path of the tree.
- The committed count: `converge.json` with `premap.c` 56 for 55, D fails and prints
  `Game/src/premap.c: 55 not allowed, committed 56`, exit 1.

**Not tested by it**: that the order of the statements of the fused `cacheit` is the old order (a
loop moved above the other would change nothing the traces hold: the cache and `gotpic` are no
simulation state, and no line of the command compares the text of the function but A, which counts
hunks). The two lines of `E/tiles.c`: no test reads a comment, and the definition is read by
nothing: the tree's `loadtile` has not the print of `build/refs/recon-build/ENGINE.C:4120`. The
spelling `u8`: `style.py --check`, which the command does not run, exits 1 with
`Engine/src/tiles.c type 50 was 49` where the line is `uint8_t  cachedebug = 0;` (the coordinator
ran it). That the type of the definition is the type of the `extern`: no file sees both (`E/tiles.c`
does not include `G/duke3d.h`), as in the source. `loadplayer` without its second call: no play
loads a game. E, `status.py --check`, does not read anything this issue changes. The tests of F: the
fused function runs the same statements in the same order, so no test tells this change from its
base; of F the build alone judges a break of this text (the two of `cachedebug`), and the tests show
that the tree plays as before.

**Decided by the coordinator**, 2026-12-27; the owner may overturn each.

- `cachedebug` is `u8` in `E/tiles.c`, as the drafting agent's change had it, though the file spells
  its other bytes `uint8_t`: `style.py --check` refuses one more line of that spelling.
- The comment of `E/tiles.c` cites the engine by the path the backlog uses for it,
  `build/refs/recon-build/ENGINE.C`: AGENTS.md section 3 has no shorter form for that file.
- `if(music_changed == 0)` of `loadplayer` is not changed here but in M6-03.
- `status.py --check` stays in the command, as in M3-30.
- The label `exeframe` is in the label list of the command, as in M3-31.

**Started on the `master` that first holds this paragraph**, 2026-12-27; its files outside `docs/`
are those of `883d150`.

**Settled after the author's report, before its review** (pull request 257 on the head `23affbc`,
2026-12-27). One sentence of "Tested by the acceptance command" was false by the letter: the
compiler prints the line of the `G/duke3d.h` break with the path of the tree before
`Game/src/premap.c:1484:5:`, so the line does not start with it. The sentence said "a line that
starts with" and now says "a line that holds"; file, line, column and message are as they were. The
coordinator's own run had cut the path off before it read the line.

**Seen by its review** (pull request 257 on the head `23affbc`, accepted and merged as `c05ebc6`),
2026-12-27: nothing against the change. The command by the coordinator on `master` at `c05ebc6`:
exit 0 once, in 170 seconds, with `Game/src/premap.c: 55 not allowed, 0 allowed`,
`converge.py: the counts of tools/check/converge.json hold` and `100% tests passed out of 184`;
`git status` clean and `TMPDIR` empty after it.

- Nine breaks and one by hand from a clean tree, none survives, each with the line this text gives.
  One omission of this text: the call put back in `enterlevel` and the call put back in `loadplayer`
  do not compile (`implicit declaration of function 'docacheit'`), so the whole command stops at its
  build with exit 2; the parts A, B and C run alone print the lines given here. The text gave the
  two breaks to those parts and did not say that the build refuses them first.
- The 127 traces the port writes are the same bytes on the base and on the head; `covered.py` lists
  no line. `build-clang` and `build-uchar` 178 of 178, `build-mingw` under Wine 169 of 169,
  `exeframe` 3 of 3 in each. In the merged tree the command passes with 184 tests.
- By hash, the five hunks of the table are gone, `cacheit 042a9121ff671b13` is new and the other 54
  are the base's. The lines this text cites were read by the review with the block each lies in, and
  hold. With `uint8_t  cachedebug = 0;` in `E/tiles.c`, `style.py --check` exits 1 with
  `Engine/src/tiles.c type 50 was 49`, as "Not tested by it" says.
- A note on the pull request's text: it cites `RECON: PREMAP.C:337-359` for rows 1 to 3, where the
  rows start at 338; line 337 is the brace before them.
- Not checked by the review: the base in `build-uchar` and `build-mingw`; the other build
  directories in the merged tree; what "Not tested by it" lists was read in the diff against the
  source, not run.

## M3-33 The player name as the source declares it

- Kind: fix
- Depends: M3-30, M3-37
- Traces: may change: `own/name36` goes from `38` to `equal` in `tests/corpus-status.txt` (its 36-character PlayerName now reaches `max_ammo_amount[1]` as on DOS, and the pistol's ammunition stays); no other line of the file moves; a demo the port records without a name holds 32 zero bytes where it held `XDUKE`
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && ! python3 -B tools/check/converge.py Game/src/global.c | grep -F myname && python3 -B tools/check/converge.py --check && python3 -B tools/trace/status.py --check && grep -x "own/name36 equal" tests/corpus-status.txt && ctest --test-dir build -R "^record_name_" --no-tests=error --output-on-failure && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `myname` is the source's 32 bytes, and a name that does not fit lands where the 1.5 EXE puts
it, by explicit code that cites the EXE: in `max_ammo_amount`, which the simulation reads. The
hunk `(file) e1914482b419310b` of `Game/src/global.c` goes; its line gets an allowlist line,
`type`; the count of `global.c` in `tools/check/converge.json` falls from 4 to 3. The proof is the
corpus line `own/name36` of M3-37, which diverges from DOS before this change and matches after.

This issue is for the author who has read AGENTS.md and this text and nothing else.

**What the tree has**, measured by the drafting agent on 2026-12-27 on `c2f3e3a` (the `master` of
that day; M3-37 is the local commit `adf7459` on it). `G/` is `Game/src/`; `RECON:` is
`build/refs/recon` after `sh tools/check/fetch_refs.sh`. Each `RECON:` line cited was read with
the preprocessor lines above it: `GLOBAL.C` has none, `CONFIG.C:578-712`, `GAME.C:7772-7804`,
`7874-7894`, `GAMEDEF.C:5239-7668`, `8807-8900` and `PREMAP.C:1586` lie under none that the 1.5
build leaves out, and `GAME.C:7861` lies under the `#if (APPVER_DN3DREV >= AV_DR_DN3D15)` of 7859.

The line numbers of the tree in this text are those of `6b41bfa`, the `master` that holds M3-37,
M7-01, M5-22 and M3-35: the coordinator moved them there on 2026-12-27. Of the files cited,
`G/game.c` alone had moved since `c2f3e3a`; a script held each cited line against the same line of
`c2f3e3a`. What the drafting agent measured stays as it measured it, on the commits it names.

- `converge.py Game/src/global.c` prints `Game/src/global.c: 4 not allowed, 2 allowed`; the hunk
  `(file) e1914482b419310b` is `- u8 myname [ 32 ] , camerashitable , freezerhurtowner = 0 ,
  lasermode ;` against `+ u8 myname [ 2048 ] = "XDUKE" ;` and `+ u8 camerashitable ,
  freezerhurtowner = 0 , lasermode ;` (converge.py spells `char` and `uint8_t` both `u8`).
- Declarations: `char  myname[2048] = "XDUKE";` (`G/global.c:201`), `extern char  myname[2048];`
  (`G/duke3d.h:365`). The source: `char myname[32],camerashitable,freezerhurtowner=0,lasermode;`
  (`RECON: GLOBAL.C:158`), `extern char myname[32];` (`RECON: DUKE3D.H:305`).
- Writers: `SCRIPT_GetString( scripthandle, "Comm Setup","PlayerName",&myname[0]);`
  (`G/config.c:624`, `RECON: CONFIG.C:598`) and `if( dummy ) strcpy(myname,_argv[dummy+1]);`
  (`G/config.c:627`, `RECON: CONFIG.C:601`). No other line of `Game`, `Engine` or `Platform`
  writes `myname` (`grep -rn myname`: 8 lines in all, the 7 here and `tools/trace/record.py:132`).
- Readers: `getnames` (`G/game.c:7863`) copies `toupper(myname[l])` into
  `ud.user_name[myconnectindex][l]` and `buf[l+2]` for `l<=9 && myname[l]` (`G/game.c:7868-7871`,
  under the comment `FIX_00031` of 7867); the source's loop is `for(l=0;myname[l];l++)`
  (`RECON: GAME.C:7878-7881`). `SCRIPT_PutString( scripthandle, "Comm Setup","PlayerName",myname);`
  (`G/config.c:883`) has no line in `RECON: CONFIG.C`.
- The order of start-up: `Startup` calls `CONFIG_GetSetupFilename(); CONFIG_ReadSetup();` and then
  `compilecons();` (`G/game.c:7787-7790`); the source calls `compilecons();` first
  (`RECON: GAME.C:7801`, then `7803-7804`). The CON sets `max_ammo_amount` (`RECON:
  GAMEDEF.C:7636-7640`, `[1]` to `[9]` and `[11]`); in the source the name is read after it, in
  the tree before it.
- `getnames` is called in `main` after `sendlogon` (`G/game.c:8302`), where the 1.4 build calls it
  (`RECON: GAME.C:8318-8319`, `#if (APPVER_DN3DREV < AV_DR_DN3D15)`); 1.5 calls it at the end of
  `Startup` (`7859-7861`). In a game of one player nothing between the two places reads what
  `getnames` writes. Not here (M5-14 owns the 1.4 branches of `getnames`).
- The send of `getnames` (`G/game.c:7886-7904`) runs under `if(numplayers > 1)`. The build links
  `Engine/src/dummy_multi.c` (`CMakeLists.txt:47`, the list `E`), whose `numplayers` starts at 1
  (`dummy_multi.c:16`); the one other write in the linked files is `numplayers--`
  (`G/game.c:9494`). So the tree never runs those lines today.
- `tools/trace/record.py:130-141`, `check_name`, refuses a script with no name ("the port records
  XDUKE") and a name of more than `NAME_MAX = 10` characters (line 59), and its docstring says so
  (131-133, and the module docstring at 25-27); `tools/trace/test_record.py:144` and `146-147` test
  the two refusals.
- `tests/corpus-status.txt`: `own/name36 38`, the line of M3-37 (merged as `21e9b70`).

**What the original does.**

The source (`RECON:`, 1.5). `myname` is 32 zero bytes at start. `Startup` compiles the CON
(`GAME.C:7801`), then `CONFIG_ReadSetup` copies PlayerName into `myname` (`CONFIG.C:598`) and, with
the switch `NAME`, the next argument over it (`601`); neither copy has a bound. Without the key the
buffer stays empty. `getnames` (`GAME.C:7874-7894`) copies the name in upper case to its zero into
`ud.user_name[myconnectindex]` (`char user_name[MAXPLAYERS][32]`, `DUKE3D.H:311`, then
`ridecule[10][40]`, `312`), with no zero after it, and to `buf[2]` on (`char buf[80]`,
`GLOBAL.C:51`); with more than one player it adds `buf[0] = 6`, `buf[1] = BYTEVERSION`, a zero at
`buf[l+2]` and sends `l+3` bytes (`7885-7894`). The demo header holds all 512 bytes of
`ud.user_name` (`GAME.C:8598`). No saved game holds it, no trace line holds a field of `ud`. No
line changes the name's case but `toupper` in `getnames`, and none cuts it.

What else the order of start-up decides, by a reading of both sides. `compilecons`
(`RECON: GAME.C:7772-7792`) and `loadefs` (`GAMEDEF.C:8807-8900`) write `hittype`, `sector`,
`sprite` as scratch, `script`, `actorscrptr`, `actortype`, `tempbuf`, and through `parsecommand`
the tables of names and sounds and the 30 values of `gamestartup` (`GAMEDEF.C:7591-7666`:
`ud.const_visibility`, `impact_damage`, `max_player_health`, `max_armour_amount`, the respawn
times, `dukefriction`, `gc`, the blast radii, `max_ammo_amount`, `camerashitable`,
`numfreezebounces`, `freezerhurtowner`, `spriteqamount`, `lasermode`). `CONFIG_ReadSetup`
(`CONFIG.C:578-712`, with `CONFIG_SetDefaults`, `274-293`) writes `ud.ridecule`, `myname`,
`boardfilename`, `ud.rtsname`, the screen, sound and control settings, the `ud` fields of the
menus (`shadows`, `pwlockout`, `detail`, `screen_tilting`, `fta_on`, `brightness`, `screen_size`,
`lockout`, `executions`, `auto_run`, `crosshair`, `wchoice`, `mouseflip`, `m_marker`, `m_ffire`),
`ps[0].aim_mode`, `myaimmode`, the keys, and `buf` (the `sprintf` of `WeaponChoice`). No variable
is in both lists. The tree's `CONFIG_ReadSetup` (`G/config.c:595-797`) adds xDuke's `ud` fields
and writes no variable of the first list either. So the order changes only where a name of 33
characters or more ends; the label run on the change (below) plays every other line as before.

The EXE (1.5), read by the drafting agent with `tools/tracespike/le.py` and capstone.
Addresses are link-time, object 1 at 0x10000, object 3 at 0xd0000.

- `myname` is 0x15e308: `CONFIG_ReadSetup` passes it to `SCRIPT_GetString` (EXE 1.5 0x61f51-
  0x61f65, the call to 0xa3440) and to `strcpy` (0x61f89-0x61f8e, the call to 0xaa17e, after
  `CheckParm` at 0xa17c0); `getnames` (0x22360) reads 0x15e308 plus `l`.
- Behind it: 0x15e328, `max_ammo_amount`, 12 `long`s (`tools/oracle/addr/1.5.json`; the CON
  compiler stores `*scriptptr` into `[11]` at 0x3afe2 and into `[j-14]` at 0x3aff4, as
  0x15e2f0 + 4*j, `RECON: GAMEDEF.C:7638-7640`), then 0x15e358, `MusicPtr`, 72000
  bytes (0x5ffb0-0x5ffca: `playmusic` checks a length against 72000 and reads the file there,
  `RECON: SOUNDS.C:288-296`).
- `SCRIPT_GetString`, 0xa3440-0xa34d5: a key that is not there leaves the buffer as it is
  (0xa346f); a value that does not start with a quote calls `Error` (0xa347a-0xa3486); it counts
  the characters to the closing quote and calls `Error` when the count passes 80 (0xa349c,
  0xa34a1); then it copies the characters (0xa34b6-0xa34cb) and a zero (0xa34ce). `Error`
  (0xa175c) runs the shutdown function, prints and calls 0xaa37d with 1, which has the shape of
  the C library's `exit`. So the config gives 0 to 80 characters; 81 bytes with the zero.
- `CheckParm` (0xa17c0-0xa1848) copies each argument into a local of 128 bytes and compares its
  first token with the switch; `strcpy` of `_argv[i+1]` has no bound in the EXE. What bounds an
  argument is the C library's start-up, which was not read, so how long a name the command line
  can pass on DOS is not known.
- `getnames`, 0x22368-0x223a5: `toupper` (0xaa0e7) of each byte into 0x189408 +
  `myconnectindex`*32 + `l` (0x2237f; `ud.ridecule` follows at 0x189608) and into 0x13f08a + `l`
  (0x22394, `buf+2+l`). Behind `buf` (0x13f088, 80 bytes): 0x13f0d8, `playerquitflag[16]` (read
  at 0x12389 beside `movefifoend`, as `RECON: GAME.C:925`), then 0x13f0e8, `script`, whose first
  word the compiler leaves unused (it starts at 0x13f0ec, 0x3b2af; `RECON: GAMEDEF.C:8880`).

So, on DOS, a name of n characters (the table counts from 0):

| n | What it writes past its buffer | Read by |
|---|---|---|
| 32 | the zero in byte 0 of `max_ammo_amount[0]`, which is 0 already (the CON does not set `[0]`) | nothing changes |
| 33-79 | name byte i into byte (i-32) mod 4 of `max_ammo_amount[(i-32)/4]`, the zero after it; from n = 36 the pistol's `[1]` | `addammo` (`RECON: ACTORS.C:127-128`, `GAMEDEF.C:9777-9783`), `PLAYER.C:6197-6202`, the status bar (`GAME.C:1391-1490`): simulation state and the screen, for the whole run |
| 33 or more | `getnames`: bytes 32 on into `ud.user_name[myconnectindex+1]` on, no zero | the demo header, the screens that draw names |
| 79-80 | `getnames`: `buf[80]`, `buf[81]`, so `playerquitflag[0]`, `[1]` | set to 1 by `enterlevel` (`RECON: PREMAP.C:1586`) before a game's first tic; read by the network code only (`GAME.C:470-500`, `925-992`), which a game of one player does not reach |
| 80 | the zero in `MusicPtr[0]` | nothing: each load writes it before its one reader |
| 81 or more, config | nothing: `Error`, the game stops (0xa34a1) | |
| 81 or more, command line | `MusicPtr` on; from 95 `script[0]`, from 99 `script[1]`, the first word of the compiled CON | not run |

The trace of M3-37 shows the row of 33-79 on DOS: with a PlayerName of 36 characters the EXE
leaves the pistol's ammunition of E4L8 where it is for 200 tics (`nspr=887` from tic 1 to 199),
and the port of `adf7459` takes it at tic 38.

**The change.** Files: `G/global.c`, `G/duke3d.h`, `G/config.c`, `G/game.c`, `CMakeLists.txt`,
`tests/corpus-status.txt`, `tests/names/none.txt` and `tests/names/long.txt` (new),
`tools/trace/name_spill.py` (new), `tools/trace/record.py`, `tools/trace/test_record.py`,
`tools/check/allowlist/global.c.txt`, `tools/check/converge.json`.

1. `G/global.c:201`: `char  myname[32];` in place of `char  myname[2048] = "XDUKE";`; the next
   line, `uint8_t  camerashitable,freezerhurtowner=0,lasermode;`, stays (AGENTS.md section 7: the
   name is text, the three are not). `G/duke3d.h:365`: `extern char  myname[32];`, and after it
   `void myname_copy(const char *s);`.
2. The order of start-up, a step of its own: in `Startup` (`G/game.c:7787-7790`), `compilecons();`
   and its blank line move before `CONFIG_GetSetupFilename();`, as `RECON: GAME.C:7801`, then
   `7803-7804`. Without it the CON's store into `max_ammo_amount[1]` comes after the name and
   overwrites it (the breaks below).
3. `G/game.c`, before `getnames`: a type and five functions, each with the comment of the table
   below. `dos_byte(spans, count, i)` returns the byte at offset `i` of variables laid out one
   after the other; past the last it stops the port with an assertion, because what the EXE holds
   there was not read. `myname_byte(i)` over `myname`, `max_ammo_amount`, `MusicPtr`;
   `buf_byte(i)` over `buf`, `playerquitflag`, `script`; `user_name_byte(i)` over `ud.user_name`,
   `ud.ridecule`; each `static`. `myname_copy(s)`, the one that `G/config.c` calls, writes every
   byte of `s` and its zero through `myname_byte`. Bytes are written through `u8 *`, which C
   allows over any object; the hosts are little-endian (`Platform/src/plat_types.h`), as DOS.
4. `getnames`: the comment `FIX_00031` goes; the loop is
   `for(l=0;*myname_byte((u32)l);l++)`, its two stores
   `*user_name_byte((u32)(myconnectindex*32+l)) = (u8)toupper(*myname_byte((u32)l));` and
   `*buf_byte((u32)(l+2)) = (u8)toupper(*myname_byte((u32)l));`; `buf[l+2] = 0;` becomes
   `*buf_byte((u32)(l+2)) = 0;`; after `l += 3;` a `static u8 packet[sizeof(buf) +
   sizeof(playerquitflag) + sizeof(script)]` takes the `l` bytes `buf_byte` gives, and the two
   `sendpacket` calls send `packet` (the second, xDuke's packet 133, with `packet[0] = 133;` after
   its `buf[0] = 133;`), so that the port never reads past `buf`. These lines lie under
   `numplayers > 1`, which the tree does not reach (above).
5. `G/config.c:624`: a block with `char name[128] = {0};`, `memcpy(name, myname, sizeof(myname));`,
   `SCRIPT_GetString` into `name` and `myname_copy(name);`, with the comment of the table.
   `G/config.c:627`:
   `if( dummy ) myname_copy(_argv[dummy+1]);`.
6. `tools/trace/record.py`: `NAME_MAX` (59) goes; `check_name` returns where there is no name and
   no longer checks the length (mkdemo.py refuses more than 31 characters, `NAME_MAX = 31`); its
   docstring and the module docstring's sentence are the table's. `tools/trace/test_record.py`:
   the two refusals of lines 144 and 146-147 go.
7. `tests/names/none.txt`: a comment line, `ffire 1`, `tic 5`. `tests/names/long.txt`: a comment
   line, `ffire 1`, `name ABCDEFGHIJKLMNOPQRSTUVWXYZ01234` (31 characters), `tic 5`. No SPDX line:
   data files.
8. `tools/trace/name_spill.py`: records 5 tics as `record.record` does with PlayerName set to 80
   lower-case letters, and checks that the 512 bytes of `ud.user_name` in the header (offset 30)
   are the name in upper case, then zeros. Prints `80 characters`, exit 0; else the first offset
   that differs, exit 1; the port's failure on stderr, exit 1; usage, exit 2.
9. `CMakeLists.txt`, after the loop of `record_bytes_`: `record_name_none` and `record_name_long`
   (`record.py tests/names/NAME.txt --same --exe ${DUKE3D_EXE}`) and `record_name_spill`
   (`name_spill.py --exe ${DUKE3D_EXE}`), label `own`, with the comment of the table.
10. `tools/check/allowlist/global.c.txt`: the line of the table. `tools/check/converge.json`:
    `python3 -B tools/check/converge.py --count`, once: `global.c` 4 to 3.
11. `tests/corpus-status.txt`: `own/name36 38` becomes `own/name36 equal`.

| File | Line, word for word |
|---|---|
| `G/game.c` | `// One byte of variables the EXE lays out one after the other, by its offset from the first.` |
| `G/game.c` | `// What the EXE holds after the last variable of the span was not read: the port stops.` |
| `G/game.c` | `// EXE 1.5 0x15e308 myname[32], 0x15e328 max_ammo_amount[12], 0x15e358 MusicPtr: the copies` |
| `G/game.c` | `// of RECON: CONFIG.C:598 and 601 have no bound, so a longer name runs on into the next two.` |
| `G/game.c` | `// EXE 1.5 0x13f088 buf[80], 0x13f0d8 playerquitflag[16], 0x13f0e8 script: getnames writes` |
| `G/game.c` | `// buf[l+2] with no bound (RECON: GAME.C:7881, EXE 1.5 0x22394).` |
| `G/game.c` | `// EXE 1.5 0x2237f writes ud.user_name (0x189408) at myconnectindex*32+l with no bound;` |
| `G/game.c` | `// ud.ridecule follows it (0x189608).` |
| `G/game.c` | `// strcpy(myname,s) of RECON: CONFIG.C:601, and the copy of SCRIPT_GetString (EXE 1.5` |
| `G/game.c` | `// 0xa34ba-0xa34ce): every byte of s and its NUL, past the 32 of myname as on DOS.` |
| `G/game.c` | `// sendpacket reads l bytes from buf on, past buf what the EXE lays out after it.` |
| `G/config.c` | `// SCRIPT_Load reads lines of 127 characters at most (G/scriplib.c, curline[128]).` |
| `G/config.c` | `// Without the key name keeps what myname holds, as the EXE's buffer (EXE 1.5 0xa346f).` |
| `CMakeLists.txt` | `# The name the port records: none without PlayerName, and every character of a long one.` |
| `record.py`, `check_name` | `A usage error for a name the port does not record as it stands (G/game.c, getnames: myname in upper case to its end, RECON: GAME.C:7878-7881; none, as mkdemo.py writes for a script without one, where the configuration has no PlayerName, RECON: GLOBAL.C:158).` |
| `record.py`, module | `...; a script whose name has a lower-case letter or a `"`, which the port does not record as it stands.` |
| `global.c.txt` | `8c4f80fef9f0ad24 type RECON: GLOBAL.C:158: myname, text, declared char apart from the uint8_t camerashitable, freezerhurtowner and lasermode (AGENTS.md section 7)` |

The hash is the one `converge.py` gives the hunk after steps 1 to 5; it changes with the hunk's
text.

What the port does with a name, after the change: as the table of the original up to 80
characters, from the config or the command line. Past that, two things. A config value of 81 to
about 111 characters, which the EXE stops on, is taken (the tree's `SCRIPT_GetString`,
`G/scriplib.c`, has its own parser, lines of 127 characters; M6-05). A command-line name past the
end of `MusicPtr` (72080 bytes from `myname`), past `ud.ridecule` for player p, or of 32767
characters or more (`l` is a `short`) stops the port with the assertion of `dos_byte`: the EXE
was not read past those variables. The C library's start-up, which bounds an argument on DOS,
was not read either, so whether DOS can pass such a name is not known.

**The proof** (AGENTS.md section 5, a fix toward vanilla): the corpus line `own/name36` of
M3-37, `first divergence at tic 38: ps,nspr,spr,hit differ` on `adf7459`, `identical: 200 tics`
on the change; `status.py --improved` of the base exits 0 for it alone. With it, the `RECON:`
lines above for the declaration, the copies, `getnames` and the order, and for the layout, which
no source shows, the EXE addresses above with their disassembly, which the pull request gives:
0x61f51-0x61f8e, 0xa3440-0xa34d5, 0x22360-0x223c6 and the code references to 0x15e328, 0x15e358,
0x13f0d8 and 0x13f0e8.

**Measured by the drafting agent**, 2026-12-27, GCC of the machine, on `adf7459` (M3-37 on
`c2f3e3a`) and on its child `c0374ab` (the change of this text), both local commits, never
pushed, `LC_ALL=C`, `TMPDIR` given by its canonical path, while other agents built and ran
emulators on the machine. The command run here had
`python3 -B tools/trace/status.py --improved adf7459` where this text has the `grep -x` of the
status line ("Decided by the coordinator").

- The acceptance command on `adf7459`: exit 1 in 1 s (build up to date), at `! ... grep -F
  myname`, which prints `- u8 myname [ 32 ] , camerashitable , freezerhurtowner = 0 , lasermode ;`
  and `+ u8 myname [ 2048 ] = "XDUKE" ;`.
- On `c0374ab`, run twice, the second on what the first left: exit 0 in 213 s and 224 s; each
  prints `converge.py: the counts of tools/check/converge.json hold`, `100% tests passed out of 3`
  and `100% tests passed out of 189`; `TMPDIR` entries 0 and `git status --porcelain` lines 0
  after them. The label list holds 186 tests on `adf7459` and the 3 `record_name_` tests more.
- `port.py own/name36` against the EXE's trace: the port of `adf7459` prints `first divergence at
  tic 38: ps,nspr,spr,hit differ`, the port of `c0374ab` `identical: 200 tics`.
- `converge.py Game/src/global.c` on `c0374ab`: `Game/src/global.c: 3 not allowed, 3 allowed`;
  before `--count`, `converge.py --check` exits 1 with `Game/src/global.c: 3 not allowed,
  committed 4`; after it, exit 0.
- On `c0374ab`: `baseline.py --check adf7459`, `baseline: not worse than adf7459`;
  `style.py --check adf7459`, `style: not worse than` and the full hash; `licences.py`,
  `licences: no finding in 393 files`; `layers.py`, `layers: no finding in 117 files`;
  `tools/trace/status.py --check`, `tools/frame/status.py --check` and
  `tools/trace/status.py --improved adf7459`: exit 0 each.
- With step 2 left out, the header the port records for an 80-character config name differs
  from byte 36 of the name on, and `own/name36` diverges (the breaks below): the CON's store into
  `max_ammo_amount[1]` comes after the name.
- `regen_test` fails, on the base as well, when `TMPDIR` is given as a path with `..` in it:
  `regen_test.sh` compares the path `mktemp -d` gives with the canonical one. With a canonical
  `TMPDIR` it passes.

**Changed lines no demo covers** (`covered.py adf7459 c0374ab` on `c0374ab`: exit 1 in 302 s,
every play `identical`, `own/name36: identical: 200 tics` among them). It names 7 lines of
`G/game.c`, as numbered on `c0374ab`: 7863, the assertion of `dos_byte`, which no name reaches;
7946, 7951, 7952, 7957, 7963 and 7964, the zero, the copy into `packet` and the two `sendpacket`
calls under `numplayers > 1`, which the tree does not reach (above). `G/config.c` is not a file
of `tools/check/simfiles.txt`; every play runs its `CONFIG_ReadSetup`, and the `NAME` switch's
line, which none passes.

On the change carried onto `3e1ffc1` (the coordinator, `covered.py 3e1ffc1 48a200c`): exit 1 in 272
s, 128 plays `identical`, and the same 7 lines of `G/game.c`, there 7875, 7958, 7963, 7964, 7969,
7975 and 7976. They keep these numbers on `6b41bfa`: M3-35 changes `G/game.c` from line 8593 on.

**The warnings** (`baseline.py --print`, on `c0374ab`): `config.c` 13, `game.c` 335, `global.c`
34; long functions 123. `baseline.py --check adf7459`: `baseline: not worse than adf7459`, exit 0.
On the change carried onto `6b41bfa`: `config.c` 13, `game.c` 342 (344 on `6b41bfa` itself),
`global.c` 34, long functions 123; `baseline.py --check 6b41bfa`:
`baseline: not worse than 6b41bfa`, exit 0.

**Tested by the acceptance command**, each thing singly. The parts: A `! converge.py
Game/src/global.c | grep -F myname`, B `converge.py --check`, C the three `record_name_` tests,
D `trace_own/name36` (the label run's test of the line), E `status.py --improved adf7459`, run by
the drafting agent where the command has `grep -x "own/name36 equal" tests/corpus-status.txt`. Each
break is one change made alone on `c0374ab` and undone, by the drafting agent, with a control
before the first and after the last.

- The control before the first break and after the last: A prints nothing, B
  `converge.py: the counts of tools/check/converge.json hold`, C and D pass, E exits 0.
- `myname` without its old initialiser (step 1): `= "XDUKE"` put after `myname[32]`: A fails and
  prints the two lines of the hunk; B fails, `Game/src/global.c: 4 not allowed, committed 3`;
  `record_name_none` fails, `first difference at offset 30`.
- The allowlist line (step 10): its hash changed by one digit, A fails and prints the hunk as it
  then stands, the first line of the break above and `+ u8 myname [ 32 ] ;`, and B fails with the
  same line as above ("the same two lines" until the first review).
- `getnames` to the end of the name (step 4): `l<=9 &&` put back in its loop, `record_name_long`
  fails with `first difference at offset 40` and `record_name_spill` with
  `first difference at offset 10 of ud.user_name`.
- The order of start-up (step 2): `CONFIG_GetSetupFilename(); CONFIG_ReadSetup();` put back before
  `compilecons();`: `record_name_spill` fails with `first difference at offset 36 of
  ud.user_name`, and D fails.
- The upper case (step 4): `(u8)toupper(...)` taken out of the store into `user_name_byte`,
  `record_name_spill` fails with `first difference at offset 0 of ud.user_name`.
- The layout behind `myname` (step 3): `max_ammo_amount` taken out of the spans of `myname_byte`,
  so that the name runs into `MusicPtr`: D fails; A, B, C and E pass. The first round's spike
  had no test that this break failed.
- The copy past 32 bytes (steps 3 and 5): `myname_copy(name);` of `G/config.c` made
  `strcpy(myname,name);` again: `record_name_spill` fails with `first difference at offset 32 of
  ud.user_name`, and D fails.
- The committed count (step 10): `converge.json` with `global.c` 4 for 3, B fails and prints
  `Game/src/global.c: 3 not allowed, committed 4`.
- `record.py` takes a script with no name (step 6): the refusal put back, `record_name_none` fails
  and prints `record.py: tests/names/none.txt: no name: the port records XDUKE`.
- The status line (step 11): `own/name36 38` left as M3-37 has it, D fails and E exits 1.
- Each part was run alone on each break: the whole command stops at its first failing part.

**Not tested by it**: `buf_byte` past `buf` and `user_name_byte` past `ud.user_name`: no test
reaches either with one player and 80 characters but `playerquitflag[0]` and `[1]`, which nothing
reads before `enterlevel`; the `packet` of a netgame, which the tree cannot run. A name from the
command line: no test passes the switch. The `toupper` of `buf`. The comments and the allowlist's
words.

**Decided by the coordinator**, 2026-12-27; the owner may overturn each.

- The command has `grep -x "own/name36 equal" tests/corpus-status.txt` where the draft had
  `status.py --improved origin/master`, which exits 1 on `master` once this change is merged. With
  the status line left at `38` the `grep` exits 1 by its text. The pull request shows
  `python3 -B tools/trace/status.py --improved BASE`, for BASE the commit the branch starts from,
  with its exit status 0, under "The proof" (it prints nothing then; "and its line" until
  2026-12-27).
- The assertion of `dos_byte` stays. AGENTS.md section 7 lets no assertion of original code state
  more than the EXE guarantees; this one is in new code and stops the port where what the EXE holds
  was not read (section 16), on a name no DOS command line is known to pass. The owner is told.
- The order of start-up is a step of this issue: without it the line of the proof does not match.
- The `packet` of `getnames` stays, though no build reaches it: the port never reads past `buf`.
- `myname_copy` is visible to `G/config.c`, which calls it (AGENTS.md section 8 asks in the issue
  before visibility widens): granted. The four other functions and the type are `static`.
- The new functions lie in `G/game.c`, before `getnames`, their one reader: no new file.
- The demo first (M3-37), then this change. A config value of 81 characters or more is M6-05's,
  which has a note.
- Asked by the author with pull request 274: the comment line of each file of `tests/names/` (step
  7) and the docstring and the two comments at the constants of `tools/trace/name_spill.py` (step 8)
  are not in the table. The steps say what each file holds and does; the words are the author's,
  they are no departure, and the review reads each against the code and the lines it cites
  (SKEPTIC.md row 13). The coordinator read the citations of the docstring on `b792a5c`:
  `RECON: GAME.C:7801-7804`, `7878-7881`, `8598` with the 30 bytes before it, and
  `RECON: DUKE3D.H:311`.

**Measured by the coordinator**, 2026-12-27, GCC, `LC_ALL=C`, `nice -n 19`, other agents building
and playing. `c0374ab` carried onto `6b41bfa` by a `git cherry-pick` that met no conflict (the local
commit `6912067`, not pushed). The acceptance command on `6b41bfa`: exit 1 in 4 s at
`! ... grep -F myname`, which prints the two lines of the hunk. On the change: exit 0 in 203 s,
`converge.py: the counts of tools/check/converge.json hold`, `own/name36 equal`,
`100% tests passed out of 3` and `100% tests passed out of 191`; the tree clean and `TMPDIR` empty
after it. `python3 -B tools/trace/status.py --improved 6b41bfa`: exit 0, no output.
`converge.py Game/src/global.c`: `Game/src/global.c: 3 not allowed, 3 allowed`;
`converge.py Game/src/game.c`: `Game/src/game.c: 14 not allowed, 26 allowed`, the line of the base.
`style.py --check 6b41bfa`, `baseline.py --check 6b41bfa`, `licences.py`
(`no finding in 400 files`), `layers.py` (`no finding in 118 files`) and
`tools/frame/status.py --check`: exit 0 each. Before that the same carry onto three earlier commits
of `master`: `21e9b70` (the command twice, exit 0 in 243 s and 218 s, 189 tests), `44fc086` (exit 0
in 242 s, 190 tests) and `3e1ffc1` (exit 0 in 174 s, 191 tests, and `covered.py`, above). The number
of tests is the tree's, and other merges move it. The breaks under "Tested by the acceptance
command" are the drafting agent's on `c0374ab` and were not made again on the carried change.

**Started on the `master` that first holds this paragraph**, 2026-12-27; its files outside `docs/`
are those of `6b41bfa`.

**After the first review** (pull request 274 at `b792a5c`: REJECT, row 13, rules `83f74fd`). The
reason: the module docstring of `tools/trace/record.py` says the copy of the configuration has
`PlayerName = "NAME"`, which the change makes false for a script without a name, and step 6 gave no
words for that sentence: the issue shared the cause. The first note of the review: with a PlayerName
of 32 characters or more `myname` holds no zero, and the tree's own line of `CONFIG_WriteSetup` that
writes PlayerName at exit (`G/config.c:883` on `6b41bfa`, 891 on the branch) reads it as a string,
past its 32 bytes, to the first zero of the host's layout: the port rewrote the user's `duke3d.cfg`
with the name cut at 32 characters, where the base left it whole (AGENTS.md section 4, priorities 2
and 4). `RECON: CONFIG.C:722-766`, `CONFIG_WriteSetup` of the source, writes no PlayerName: the line
is the tree's own and goes, and the file keeps the line it was read with. Four steps more, in the
same thirteen files:

12. `tools/trace/record.py`: two lines of the module docstring and the docstring of `config` become
    the rows of the table below, word for word. Nothing else of the file.
13. `G/config.c`, `CONFIG_WriteSetup`: the line
    `   SCRIPT_PutString( scripthandle, "Comm Setup","PlayerName",myname);` goes, with nothing in
    its place. It was the last reader of `myname` as a string: after it `myname` is read by the
    `memcpy` of 32 bytes in `CONFIG_ReadSetup` and through `myname_byte`, and by nothing else.
14. `tools/trace/name_spill.py`: inside the `with` of its temporary directory, after the port ended,
    it reads `duke3d.cfg` there as bytes and holds whether one of its lines is `PlayerName = "` with
    the 80 letters as given and `"`. After the comparison of `ud.user_name`, which stays first with
    its message, a file without that line prints `duke3d.cfg: another PlayerName` and exits 1.
    `next` gets the length of the bytes read as its default, so that a file too short for the 512
    bytes prints an offset. The sentence of the docstring from `where the 512 bytes` on becomes the
    rows of the table.
15. The text of the pull request describes the branch as it is, without the history of its review.
    Its list of the code references to 0x15e328 has six instructions: the one at 0x1f4cd, the same
    instruction as at 0x1efc4, was missing. It gives `RECON: GAME.C:7885-7894` beside the tree's
    lines under `numplayers > 1` in `getnames`. Under "Changed lines no demo covers" it names what
    `covered.py` lists on the new head.

| File | Line, word for word |
|---|---|
| `record.py`, module, line 10 | `tools/oracle/duke3d.cfg with RunMode and GameMouseAiming of the script's auto_run and aim_mode` |
| `record.py`, module, line 11 | `and its name, if any, as PlayerName. Runs the port there, build/duke3d of the tree or the PATH of` |
| `record.py`, `config` | `"""The text of duke3d.cfg: the oracle's, with the run mode, the aim mode and the name if any."""` |
| `name_spill.py`, docstring | `where the 512 bytes of ud.user_name in the header hold the name in upper case, then zero bytes,` |
| `name_spill.py`, docstring | `and the duke3d.cfg the port leaves has the PlayerName line it was given (CONFIG_WriteSetup writes` |
| `name_spill.py`, docstring | `none, RECON: CONFIG.C:722-766); else prints the offset of the first byte that differs or` |
| `name_spill.py`, docstring | `` `duke3d.cfg: another PlayerName`, or on stderr why the port failed, and exits 1. Exit 2 on a `` |
| `name_spill.py`, docstring | `usage error.` |

**Tested by the acceptance command**, one thing more, by the coordinator on the trial: the line of
step 13 put back before the line of `RTSName`: `record_name_spill` fails and prints
`duke3d.cfg: another PlayerName`; part C exits 8 with `67% tests passed, 1 tests failed out of 3`,
and the whole command exits 8 there, in 5 s. The control after it: exit 0 in 158 s.

**Measured by the coordinator** on the answer, 2026-12-27: the trial is the local commit `13feffc`
on `6912067` (the change of pull request 274 on `6b41bfa`), never pushed. Before step 13, the port
of `6912067` given a PlayerName of 31, 32, 36 and 80 letters (5 tics recorded as `record.record`
does, then the PlayerName line of the `duke3d.cfg` it left): 31 and 32 as given, 36 and 80 cut to 32
characters. With step 13: 0, 31, 32, 36 and 80 letters as given. `name_spill.py` of step 14 on a
port that still has the line: `duke3d.cfg: another PlayerName`, exit 1; without the line
`80 characters`, exit 0. The acceptance command on `4ac9a8a`, which is `13feffc` with other words in
the two docstrings of `record.py`: exit 0 in 183 s,
`converge.py: the counts of tools/check/converge.json hold`, `own/name36 equal`,
`100% tests passed out of 3` and `100% tests passed out of 191`;
`tools/trace/status.py --improved 6b41bfa` exit 0, no output; `style.py --check 6b41bfa`,
`baseline.py --check 6b41bfa` (`config.c` 13, `game.c` 342, `global.c` 34, long functions 123),
`licences.py` (400 files), `layers.py` (118 files) and `tools/frame/status.py --check`: exit 0 each.
On `13feffc`: the three `record_name_` tests and `trace_tools` pass, `style.py --check` and
`licences.py` exit 0; the whole command was not run again there, nor `covered.py`, nor the other
build directories. `master` holds M3-36 since `ce8b3d5` (`Game/src/game.c` in `gameexit`,
`closedemowrite` and `opendemoread`, before and after the lines of this change): the branch merges
with it by itself (`git merge-tree`), and `Game/src/game.c` then has 346 warnings before and 344
after.

**Decided by the coordinator** on the notes of the first review, 2026-12-27; the owner may overturn
each.

- The line of `CONFIG_WriteSetup` goes here and not in M6-05: this change is what makes it read past
  an array. A name given with the switch is then not written to the file, as in the source.
- `name_spill.py` with a `--exe` that does not exist ends with a traceback and exit 1, and a `TERM`
  while the port runs leaves its directory under `TMPDIR`: it is a test, the tests give it a port
  that exists, and it stays.
- The loop of `myname_copy` has no bound of its own but the assertion of `dos_byte` at the end of
  the last variable, and the five new functions hold one assertion between them (AGENTS.md section
  9): they stay as step 3 gives them. The owner is told.
- The comment and the assertion of `dos_byte` say "the last variable of the span" where `dos_span`
  is one variable: the words stay.
- The answer, pull request 274 at `1642911`: `name_spill.py` takes the lines of `duke3d.cfg` with
  `bytes.splitlines()` where the coordinator's trial had `split(b"\n")`, so that a line that ends in
  CR LF is the line too. Step 14 says "one of its lines": both are that, and it is no departure from
  this text. The trial was not run in `build-mingw`; the author ran the answer there, with the three
  tests `record_name_` among its 182. Outside that line the answer is the trial, byte for byte.
- Since `9d01e3a` `master` holds M5-21, whose line `own/scuba equal` comes after the line this
  change turns in `tests/corpus-status.txt`: the two did not merge by themselves, and the branch
  gained a merge of `origin/master` (`59dd8ee`, parents `1642911` and `9d01e3a`). It differs from
  what git merges by itself in that file alone, whose last two lines are `own/name36 equal` and
  `own/scuba equal`. The numbers of this text are those of the commits it names. On `59dd8ee`, by
  the author's runs: the label run has 194 tests, `Game/src/game.c` has 346 warnings before and 344
  after, there are 122 long functions, and the seven lines `covered.py` lists are `Game/src/game.c`
  7862, 7945, 7950, 7951, 7956, 7962 and 7963.

**Seen by its second review** (pull request 274 on the head `59dd8ee`, accepted and merged as
`a82762c`), 2026-12-27: nothing against the change. The command by the coordinator on `master` at
`a82762c`: exit 0 in 202 seconds, `converge.py: the counts of tools/check/converge.json hold`,
`own/name36 equal`, `100% tests passed out of 3` and `100% tests passed out of 194`, the tree clean
and `TMPDIR` empty after it.

- The eleven breaks, each on `59dd8ee` through the whole command and then the parts alone: none
  survives, each with the line this text gives; the one of step 13 again by hand from a clean tree.
  The port of that head leaves the `PlayerName` line as it was given for 0, 31, 32, 36 and 80
  letters with GCC, and for 32, 36 and 80 with Clang; on `b792a5c` 36 and 80 came back cut to 32.
- `name_spill.py` with stand-ins for the port: a port that exits 3, one that leaves no demo, a demo
  of 3 bytes and one of 130, a setup file with lines that end CR LF, another `PlayerName` line, and
  a wrong byte with another line: each gives the line and the exit status its docstring states, the
  comparison of `ud.user_name` first.
- Each of the 141 lines of disassembly of the pull request is what the 1.5 EXE holds at its address,
  and its lists of the instructions that name 0x15e328 (6), 0x15e358 (2), 0x13f0d8 (12) and 0x13f0e8
  (20) are complete.
- No file the build compiles raises `numplayers` above 1 (`Engine/src/dummy_multi.c:16`;
  `Engine/src/multi.c` is not in the list of `CMakeLists.txt:47`): the lines under `numplayers > 1`
  of `getnames` are reached by no build, and M10 owns them.
- Left as they are: the allowlist line of step 10 is over 100 columns, in a file whose older lines
  are too; the line of the text at 0xa34c4 is what `ledis.py` prints for an instruction with the
  prefix F2. A name given with the switch `NAME` is not written to the setup file, as in the source
  ("Decided").

**Not here**: a config value of 81 characters or more and a value without quotes, which the EXE
stops on (EXE 1.5 0xa34a1, 0xa347a) and the tree reads otherwise: M6-05's (the `SCRIPT_PutString`
of PlayerName was listed here until the first review: step 13). `getnames` where 1.4
calls it, and its other xDuke lines (`game_version`, packet 133, `CHECK_XDUKE_REV`): M5-14 and
M10; the receiving side of packet 6, which the tree cuts at 10 characters (`G/game.c:613-615`;
`RECON: GAME.C:603-605` has no bound): M10; the console's name command (`G/cvar_defs.c:192-198`):
xDuke's, AGENTS.md section 15; `_argv[dummy+1]` when the switch is the last argument (a null
pointer in both): not looked into. 1.4 (`RECON:` has the same copies and the same order of
start-up; the layout of the 1.4 EXE was not read) and 1.3D (not read): notes for M4 and M8.

## M3-34 converge.py --check fails on a count with no row

- Kind: non-simulation
- Depends: M1-16
- Traces: unchanged: no file of the game changes
- Acceptance: `sh -c 'grep -q "check on a count without its row" tools/check/converge.py && python3 -B tools/check/converge.py --self-test && sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py --check'`
- Runs on: any

Goal: `converge.py --check` exits 1 when `tools/check/converge.json` holds a count for a file that
is no row of `tools/check/converge.txt`. Today it exits 0: a row can be deleted and the check passes
while the count stays committed. The review of M1-16 saw it; M3-19 adds a row and depends on this.

This issue is for the author who has read AGENTS.md and this text and nothing else. A drafting agent
wrote the change on `3ce7cdc`; the coordinator ran it again on `a0955f7` on 2026-12-27.
`tools/check/` has the same bytes on both.

**What the tree has**, at `a0955f7`. `do_check` of `tools/check/converge.py` (lines 467-482) loops
over `counts(root)`, the rows of `converge.txt`. A key of `converge.json` that no row names is never
read. The table has six rows and the file six counts. With the row of `Game/src/sector.c` deleted
from the table, `python3 -B tools/check/converge.py --check` prints
`converge.py: the counts of tools/check/converge.json hold` and exits 0 (the coordinator).

**The change**, in `tools/check/converge.py` alone:

- In `do_check`, after `status = 0` (line 474), four lines: `rows = read_table(root)`, then
  `for tree in sorted(set(committed) - set(rows)):`, and in the loop
  `print(f"{tree}: committed {committed[tree]}, no row of {TABLE}")` and `status = 1`.
- Its docstring (line 468) becomes "--check: 1 when a row's count is not the committed one, or a
  committed count has no row, else 0.", on two lines, the second `else 0.`: one line would pass 100
  columns.
- In `self_test_in`, after `expect("--all on 0", run(root, "--all"), 0)` (line 605) and an empty
  line, a block under the comment "--check fails on a count of converge.json whose file is no row of
  converge.txt.": `run(root, "--count")` expected 0 under the name
  `"--count before a count without its row"`; the text of the counts file read and kept; the file
  written again with a key `"gone.c": 0` put after its first line, and an empty line after the key
  as `--count` writes one after each count; `run(root, "--check")` expected 1 under the name
  `"--check on a count without its row"`; the kept text written back;
  `run(root, "--check")` expected 0 under the name `"--check without that count"`. The acceptance
  command looks for the second name.

**Measured by the coordinator** on `a0955f7`, 2026-12-27, `LC_ALL=C`, `build/refs` already fetched:

- The acceptance command on `a0955f7`: exit 1 at once and no line: the `grep` finds nothing.
- With the change: exit 0 in under a second, `converge.py: self-test passed` and
  `converge.py: the counts of tools/check/converge.json hold`.
- With the change, `--check` alone after the row of `Game/src/sector.c` is deleted from the table:
  `Game/src/sector.c: committed 0, no row of tools/check/converge.txt`, exit 1.

**Tested by the acceptance command**, each with the single change that breaks it, on the change, by
the coordinator:

- The self-test holds the case: the block taken out is the base: exit 1 at the `grep`.
- A count without a row fails: `status = 1` taken out of the new loop: exit 1,
  `AssertionError: self-test: --check on a count without its row: got 0, want 1`. The two sets
  swapped, `set(rows) - set(committed)`: the same line.
- No count of the tree is without its row: a key `"x.c": 0` added to `tools/check/converge.json`:
  `x.c: committed 0, no row of tools/check/converge.txt`, exit 1 at the last part.

**Not tested by it:** a row whose file `converge.json` lacks (exit 1 today, `committed none`); a
`converge.json` that is no JSON.

**Not here:** the row of `Game/src/game.c` (M3-19). A name taken off a unit list whose unit has no
hunk: the count does not move and nothing sees it.

**The proof** (non-simulation code: traces unchanged, plus a test of its own). The pull request
shows the acceptance command on its base, exit 1, and on its head, exit 0 with the two lines. No
file the build compiles or the port reads changes: it says so and runs no trace test.

**Started on the `master` that first holds this paragraph**, 2026-12-27; its files outside `docs/`
are those of `a0955f7`.

**Seen by its review** (pull request 263 on the head `ba01d75`, accepted and merged as `956e69b`),
2026-12-27: nothing against the change. The command by the coordinator on `master` at `956e69b`:
exit 0 in 1 second with the two lines, and `git status` clean after it.

- Three breaks, one for each thing, and the second again by hand from a clean tree: none survives,
  each with the line given here; the two sets swapped give the same line. `--check` alone: a row
  deleted gives the `no row` line and exit 1 on the head and exit 0 on the base; a count taken out
  of the file or changed still gives exit 1 on both.
- Notes on this text. The docstring of `self_test_in`, "The cases of the issue on a table, reference
  and tree file of its own under root.", heads a function that now holds a case of this issue, where
  the cases of later issues stand in `self_test_late`: it stays, since the case runs on that table,
  reference and tree file (the coordinator). In a tree without `build/refs`, `--check` on a count
  with no row prints its line and exits 2, not the 1 of the docstring: `counts()` stops there, as on
  the base in every state; the docstring speaks of a tree that has its references. The key of the
  third thing goes anywhere in the file: the review put it last.

## M3-35 Converge the demo functions of game.c

- Kind: fix
- Depends: M3-19
- Traces: unchanged: `opendemoread` and `playback` run in every corpus play, and the lines that change there give the source's result where the game's CON files are files of the directory (`loadfromgrouponly` 0), as in every play of `tools/trace/port.py`; the other lines are menus, the console and a field nothing reads
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py Game/src/game.c | grep -x "Game/src/game.c: 14 not allowed, 26 allowed" && python3 -B tools/check/converge.py --check && python3 -B tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `opendemoread`, `opendemowrite` and `playback` become the text of `RECON: GAME.C:8510-8566`,
`8569-8607` and `8646-8801` built as 1.5, but for the six hunks the allowlist names. Of the 42 hunks
of `Game/src/game.c` that are not allowed, 28 are in these three functions: 22 go with nothing in
their place, one becomes an allowed hunk with a new hash, and five are allowed with the hash they
have. 14 stay, none of them in the three functions.

**What the tree has**, at `99619f9`: `python3 -B tools/check/converge.py Game/src/game.c` prints
`Game/src/game.c: 42 not allowed, 20 allowed`. The 28 hunks, by the hash the tool prints for each (a
hash that stands twice is one text at two places), with the lines of `G/game.c` at `99619f9` and the
lines of the source, each read there by the coordinator:

| Hash | Unit | `G/game.c` | The tree has | Outcome | `RECON: GAME.C` |
|---|---|---|---|---|---|
| c2ace23a8ed92d05 | `opendemoread` | 8550 | `char  d[] = "demo_.dmo";` for the source's pointer to a literal it writes into | stays, `bug` | 8512, 8517, 8519 |
| efe0381a4f2caf2d | `opendemoread` | 8563-8566 | `TCkopen4load(firstdemofile,0)`, in braces | goes | 8525 |
| 1194ba62bc85c506 | `opendemoread` | 8569-8575 | `TCkopen4load(d,0)`, in braces, and an empty line | goes | 8527-8528 |
| 30a293f10b4e0e08 | `opendemoread` | 8584-8585 | `ud.playing_demo_rev = ver;` and an empty line | goes | none: between 8536 and 8537 |
| c858005994efb754 | `opendemoread` | 8596 | `kread` of `ud.user_name` with three arguments | stays, `bug`, a comment above it | 8548 |
| 8bf73d8fc56280ec | `opendemoread` | 8605-8606 | `kread` of `aim_mode` with three arguments | stays, `bug`, a comment above the call | 8558-8559 |
| c7be1e7a4e8a28ba | `opendemowrite` | 8619 | `char  d[] = "demo1.dmo";` | goes | 8571 |
| 3dea7c829e628fd9 | `opendemowrite` | 8623 | `char  fullpathdemofilename[16];` | goes | none |
| 36bd200bb5421beb | `opendemowrite` | 8629-8642 | the path of a game directory (`getGameDir`), three comment lines, `plat_fopen` of that path compared with `NULL` | becomes 052529a75f75d3c5, `platform` | 8583, 8585-8603 |
| 2393295bc873e68f | `playback` | after 8714 | no `short p;` | goes: the line comes | 8649 |
| 888386b275273399 | `playback` | 8717-8720 | braces of `if( ready2send )` | goes | 8652 |
| df98582d8183d8d0 | `playback` | 8738 | `&& ud.multimode_bot<2` | goes | 8665 |
| 630704d2d22569ad, 233a6e9192280268 | `playback` | 8751-8756 | `CONSOLE_HandleInput();`, `menus();` under `if( !CONSOLE_IsActive())`, `CONSOLE_Render();` | goes | 8676 |
| b783be8b4f2e451a | `playback` | 8759-8762 | braces of the `for` of `palto` | goes | 8679 |
| 5c7312c2731a6e93 | `playback` | 8770-8773 | braces of `if(which_demo == 10)` | goes | 8686 |
| 3d50180f183d2411, f3fbf6bbdf39d96d | `playback` | 8819-8822 | `nonsharedkeys();` under `if( !CONSOLE_IsActive() )` | goes | 8729 |
| 5a8080e8d926cf33 | `playback` | 8833-8836 | a `printf` and braces at `goto RECHECK;`, and no block of `sc_Escape` after it | goes: the block comes | 8739-8750 |
| 630704d2d22569ad, 233a6e9192280268 | `playback` | 8846-8851 | the three console lines again | goes | 8760 |
| 3d50180f183d2411, f3fbf6bbdf39d96d | `playback` | 8855-8867 | `if( !CONSOLE_IsActive() )` and its braces around `CONTROL_GetInput` and the `if` under it, and an empty line | goes | 8764-8772 |
| 8b65a463e59253ee | `playback` | 8858 | `ACTION(gamefunc_SendMessage)` for `BUTTON` | stays, `platform` | 8765 |
| 14d448076fee056e | `playback` | 8861 | `CONTROL_ClearAction` for `CONTROL_ClearButton` | stays, `platform` | 8768 |
| 122c8e828c1e39cc | `playback` | 8879-8883 | `BETAVERSION` drawn under `if (VOLUMEONE)`, an empty line, `getpackets();` after two tabs | goes | 8784-8788 |
| c42550dced746729 | `playback` | 8890 | `ud.playing_demo_rev = 0;` | goes | none: between 8794 and 8795 |
| 95148238bf8d7843 | `playback` | 8895-8899 | `ud.playing_demo_rev = 0;` and braces of the last `if` | goes | 8798-8799 |

`RECON: GAME.C:8580-8584` is an `#if` on the version: the 1.5 build compiles 8583. `8784-8787` lies
under `#ifdef VOLUMEONE`, which the 1.5 build does not compile (`RECON: DUKE3D.H:45`), and
`VOLUMEONE` is the macro `(0)` of `G/duke3d.h:97` since M3-10: the test is dead, and it goes as the
tests of `VOLUMEONE` of the files converged before went (M3-14, M3-15). `RECON: GAME.C` holds none
of `playing_demo_rev`, `getGameDir`, `TCkopen4load`, `CONSOLE_` and `multimode_bot`.
`ud.playing_demo_rev` has no reader: the field of `G/duke3d.h:400` and the line of `G/config.c:256`
stay (M6-05).

**The change.** `Game/src/game.c`, `tools/check/allowlist/game.c.txt`, `tools/check/converge.json`
and `tools/check/style-allow.txt`. No other file.

1. `Game/src/game.c`: each row of the table that says "goes" becomes the source's lines, token for
   token, with the tree's spelling of types (`uint8_t`, `int32_t`) and in the indentation of the
   source's line. The lines that come, as the tree has them after the change:
   `         if ((recfilep = kopen4load(firstdemofile,loadfromgrouponly)) == -1) return(0);` in the
   braces of the `if` above it; `     else` and
   `         if ((recfilep = kopen4load(d,loadfromgrouponly)) == -1) return(0);`;
   `    char  *d = "demo1.dmo";`;
   `    if ((frecfilep = plat_fopen(d,"wb")) == (FILE *)NULL) return;`; `    short p;` after the
   line of `int32_t i,j,k,l,t;`; `    if( ready2send ) return 0;`;
   `    if(numplayers < 2) foundemo = opendemoread(which_demo);`; `        menus();` twice, the
   second indented 12; `        for(t=63;t>0;t-=7) palto(0,0,0,t);`;
   `        if(which_demo == 10) which_demo = 1;`; `            nonsharedkeys();`;
   `            goto RECHECK;` under its `if`, an empty line and the nine lines of
   `RECON: GAME.C:8742-8750` with an empty line after them; `CONTROL_GetInput( &noshareinfo );` and
   the `if` of `ACTION` with its block, one level to the left; `        getpackets();`;
   `    if(ps[myconnectindex].gm&MODE_MENU) goto RECHECK;`. Nothing else of the file: no rename, no
   reformatting of a line the table does not name.
2. Two comments, word for word, each on the line above its call and indented as it: above the
   `kread` of `ud.user_name`,
   `// EXE 1.5 0x22ff6: the source's fourth argument, 1, goes into ecx; kread never reads it.`;
   above the `kread` of `aim_mode`, under its `for`,
   `// EXE 1.5 0x23071: the source's fourth argument, 1, goes into ecx; kread never reads it.`. The
   two calls keep three arguments. No other comment.
3. `tools/check/allowlist/game.c.txt`: six lines after its 20, in this order:

   | Line of `tools/check/allowlist/game.c.txt`, word for word |
   |---|
   | `052529a75f75d3c5 platform RECON: GAME.C:8583, 8585-8603: fopen and fwrite of opendemowrite through plat_fopen and plat_fwrite` |
   | `8b65a463e59253ee platform RECON: GAME.C:8765: BUTTON of MACT read through ACTION of G/control.c` |
   | `14d448076fee056e platform RECON: GAME.C:8768: CONTROL_ClearButton of MACT through CONTROL_ClearAction` |
   | `c2ace23a8ed92d05 bug EXE 1.5 0x22e69, 0x22e72, 0x22e80: the literal "demo_.dmo" written in place, kept in a writable array` |
   | `c858005994efb754 bug EXE 1.5 0x22ff6, 0x80616, 0x80653, 0xab870: the source's fourth argument of kread goes into ecx, which kread saves and writes before it reads it` |
   | `8bf73d8fc56280ec bug EXE 1.5 0x23071, 0x80616, 0x80653, 0xab870: the source's fourth argument of kread goes into ecx, which kread saves and writes before it reads it` |

4. `tools/check/converge.json`: what `python3 -B tools/check/converge.py --count` writes:
   `"Game/src/game.c": 14`, the other six as they are.
5. `tools/check/style-allow.txt`: the two rows of `Game/src/game.c` become the two below, word for
   word. Seven one-line statements come and the two of the `VOLUMEONE` lines go: 840 and 5.

   | Row of `tools/check/style-allow.txt`, word for word |
   |---|
   | `Game/src/game.c brace 845 one-line if, for and while of RECON: GAME.C:6986, 8525, 8528, 8652, 8679, 8686, 8740, 8799 and 8808` |
   | `Game/src/game.c type 488 the return type of RECON: GAME.C:417, which the source leaves to implicit int, and the local short p; of RECON: GAME.C:8649` |

**The two `kread` calls**, read in the 1.5 EXE by the coordinator on 2026-12-27 (`dis` of
`tools/tracespike/ledis.py`), since the result lies in the compiled calls and no source shows it.
`RECON: GAME.C:8548` and `8559` pass four arguments to `kread`, which `KEN: CACHE1D.C` declares with
three; the tree's prototype refuses such a call. `opendemoread` is at 0x22e60. The value 1 is loaded
into `ecx` at 0x22ff6: the instruction stands before the call of 0x22ffb, which reads the 4 bytes of
`ud.playerai` (`edx` 0x189cdb, `ebx` 4), and the read of `ud.user_name` is the next call, 0x2300f
(`edx` 0x189408, `ebx` 0x200), which `ecx` reaches unchanged. In the loop the value is loaded at
0x23071, copied into `ebx` at 0x2307d as the length, and the call is 0x2308d. `kread` (0x80616)
pushes `ecx` at its entry and pops it at 0x80719. For a file of a group it writes `ecx` at 0x80653
before any read of it; for a file of the directory it calls `read` (0xab866) at 0x80649, which
pushes `ecx` and writes it at 0xab870. So the fourth argument changes nothing, and the tree's call
of three is the explicit form of it: reason `bug`. The pull request shows the disassembly of
0x22fe7-0x2300f, 0x23071-0x2308d, 0x80616-0x80653, 0x80711-0x8071a and 0xab866-0xab870, and no more
of the EXE.

**The literal of `opendemoread`**, read the same way: 0x22e69 loads the address of the literal
(0xd0ea4), 0x22e72 and 0x22e80 write its fifth byte (0xd0ea8) in place. Every call writes that byte
before it uses the name, so an array of the function gives the same name: reason `bug`, and the pull
request shows 0x22e60-0x22e86.

**The warnings** (AGENTS.md section 6, the exception for a line an issue makes equal to the 1.5
source text). `Game/src/game.c` has 343 before and 344 after: `short p;` is unused, as in the
source. `python3 -B tools/check/baseline.py --check BASE` then prints
`Game/src/game.c: warnings 343 -> 344` and exits 1: the pull request shows it with its exit status
as it is and does not call the check passed. The long functions are 123 and 123.

**The proof** (AGENTS.md section 5, a fix toward vanilla). No corpus line diverges before this
change, so none can match after it: the proof is the `RECON:` line of each changed line of `game.c`,
which the pull request gives beside the tree's line after the change, the disassembly named above
for the three `bug` lines, and `converge.py`, which compares the two texts. No trace the port writes
changes, and `python3 -B tools/trace/status.py --improved BASE`, for BASE the commit the branch
starts from, exits 1 with `status.py: no line better than in BASE`. The pull request names the
changed lines no corpus play runs (`python3 -B tools/check/covered.py BASE HEAD`).

**Measured by the coordinator**, 2026-12-27, `LC_ALL=C`, `nice -n 19`, other agents building and
playing, on `99619f9` and on a trial of this text (the drafting agent's commit `159fe9d` carried
there, with the two comments and the two `kread` lines of the allowlist; commits of its own, never
pushed). The acceptance command exits 1 in 2 s on `99619f9`, at its `grep -x`: the count line there
is `Game/src/game.c: 42 not allowed, 20 allowed`. On the trial it exits 0 in 256 s with
`Game/src/game.c: 14 not allowed, 26 allowed`,
`converge.py: the counts of tools/check/converge.json hold` and `100% tests passed out of 184`; the
number of tests is the tree's, and other merges move it. `style.py --check 99619f9` exits 0 with the
two rows; `licences.py` and `layers.py` exit 0; `TMPDIR` empty and the tree clean after it.

**Tested by the acceptance command**, each break alone on the trial, by the coordinator; each makes
the command exit 1, at the `grep -x` unless said, and the count line is what `converge.py` printed
then:

- Each allowlist line is the hunk it names: the line of 052529a75f75d3c5 taken out:
  `15 not allowed, 25 allowed`.
- `playback` asks `numplayers` alone: `&& ud.multimode_bot<2` put back:
  `15 not allowed, 26 allowed`.
- `opendemoread` opens as the source: `TCkopen4load(d,0)` put back for
  `kopen4load(d,loadfromgrouponly)`: `15 not allowed, 26 allowed`.
- No store of the demo's version: `ud.playing_demo_rev = ver;` put back:
  `15 not allowed, 26 allowed`.
- The block of `sc_Escape`: its ten lines taken out: `15 not allowed, 26 allowed`.
- The committed count: 15 for 14 in `converge.json`: `converge.py --check` prints the line and exits
  1 there: `Game/src/game.c: 14 not allowed, committed 15`.

**Not tested by it.** The two comments, the words of the six allowlist lines and the rows of
`style-allow.txt` (`style.py --check BASE` judges the rows): read in the diff. The block of
`sc_Escape`, the `menus()` of `playback` and `opendemowrite`: no corpus play presses a key or
records through a path of a game directory, and the count line alone sees them. A directory whose
CON files are in the group alone: `loadfromgrouponly` is then 1 and a demo is read from the group
only, as the source does; no test has such a directory. The tests of the command show that the tree
plays as before; no test tells this change from its base.

**Decided by the coordinator**, 2026-12-27; the owner may overturn each.

- The two `kread` hunks go on the allowlist as `bug`, since the reading above agrees with the
  drafting agent's: the count is 14 and 26, not the 16 and 24 of the first text.
- The first text's command also asked that `game.c` hold no `playing_demo_rev`: taken out. The three
  lines are in compared units, and the count line sees each.
- The console calls of `playback` go with this issue; the console itself is M5-11's. The test of
  `ud.multimode_bot` and the path of `-game_dir` go as M3-17 took `TCkopen4load` out of
  `copydefaultcons`.
- The drafting agent's line for 14d448076fee056e cited `RECON: GAME.C:8767`, which is
  `KB_FlushKeyboardQueue();`: the call is on 8768. Its `brace` row named 8583 and 8665, statements
  the tree had on one line before, and left out 8740: the row above names the seven that come.

**Not here:** `gameexit` and `closedemowrite` (M3-36); the five hunks M3-19 left with their owners;
the field `ud.playing_demo_rev` and `G/config.c:256` (M6-05); `TCkopen4load` and `getGameDir` in the
functions `converge.py` does not compare; the console (M5-11).

**Started on the `master` that first holds this paragraph**, 2026-12-27; its files outside `docs/`
are those of `99619f9`.

**Seen by its review** (pull request 273 on the head `d3a2853`, accepted and merged as `6b41bfa`),
2026-12-27: nothing against the change. The command by the coordinator on `master` at `6b41bfa`:
exit 0 in 199 seconds, `Game/src/game.c: 14 not allowed, 26 allowed`,
`converge.py: the counts of tools/check/converge.json hold` and `100% tests passed out of 188`, the
tree clean and `TMPDIR` empty after it. Line numbers below are those of `6b41bfa` unless said.

- Three rows of the table of this text, at `99619f9`, are off: the row of c858005994efb754 gives
  `G/game.c` 8596 for the `kread` of `ud.user_name`, which is on 8597; the row of 8bf73d8fc56280ec
  gives 8605-8606 for the `for` and its `kread` of 8606-8607; the row of 36bd200bb5421beb says three
  comment lines where 8629-8642 hold six. The change does what the rows say.
- White space, which `converge.py` does not compare: the row of 1194ba62bc85c506 takes away an empty
  line the source has (`RECON: GAME.C:8529`), and the tree keeps one before the `kread` of
  `ud.volume_number` that the source has not (8536-8537).
- Two citations hold in one plain reading of two: the `brace` row names 8740 and 8808 at `99619f9`,
  the lines of the statements without braces, for an `if` that opens one line above each; the lines
  of c858005994efb754 and 8bf73d8fc56280ec say "kread saves and writes" and cite 0xab870, an
  instruction of `read`, which `kread` calls for a file of the directory.
- `G/duke3d.h:391` keeps the comment `FIX_00082` on `ud.multimode_bot`; after this change no line
  reads the field, which `G/game.c:7171` and `7421-7423` write. No issue owns it: it goes when the
  command line of `game.c` and `G/duke3d.h` converge.
- `char  d[] = "demo_.dmo";` (`G/game.c:8580`) is on the allowlist as `bug` with its three
  addresses, and the code has no comment that cites them (AGENTS.md section 7). This text asked for
  no other comment; M3-36, which changes the functions after it, gets the step.
- The reason `platform` of 8b65a463e59253ee (`ACTION`) has a precedent this text does not name, the
  15 lines of `tools/check/allowlist/player.c.txt`; that of 14d448076fee056e (`CONTROL_ClearAction`)
  is the first of its kind in a merged allowlist.
- No test presses Escape in a demo, records through `opendemowrite` or runs with `loadfromgrouponly`
  1: those lines rest on the token comparison with the source, as "Not tested by it" says. The text
  of the pull request folded the pushes 0x22e61-0x22e65 into one line and gave 8818-8825 for a block
  that ends on 8826: notes.

## M3-36 Converge gameexit and closedemowrite

- Kind: fix
- Depends: M3-35
- Traces: unchanged: no play of a demo runs either function, `tools/trace/port.py` ends the port from the trace hook (`exit`, `G/trace.c:451`); a recording runs both after its last tic, and its file is compared by the tests `record_`
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py Game/src/game.c | grep -x "Game/src/game.c: 4 not allowed, 31 allowed" && python3 -B tools/check/converge.py --check && python3 -B tools/trace/status.py --check && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `gameexit` becomes the text of `RECON: GAME.C:2147-2203` built as 1.5 and `closedemowrite`
that of `8626-8640`, but for the five hunks the allowlist names and one that stays; the second close
of a recording becomes explicit code. Of the 14 hunks of `Game/src/game.c` that are not allowed, 11
are in these two functions: five go with nothing in their place, three become an allowed hunk with a
new hash, two are allowed with the hash they have, and one becomes a smaller hunk that stays. Four
stay: that one, two of `domovethings` and one of `spawn`.

**What the tree has**, at `6b41bfa` (the code of the `master` this text starts from):
`python3 -B tools/check/converge.py Game/src/game.c` prints
`Game/src/game.c: 14 not allowed, 26 allowed`. The 11 hunks, by the hash the tool prints for each,
with the lines of `G/game.c` at `6b41bfa` and the lines of the source, each read there by the
coordinator:

| Hash | Unit | `G/game.c` | The tree has | Outcome | `RECON: GAME.C` |
|---|---|---|---|---|---|
| d6b5220870cb4bab | `gameexit` | 2441-2445 | the parameter `msg`, its copy `char  t[256];`, and no `short i;` | becomes 4bb774a8be409b52, `bug`: the parameter is `t`, `short i;` comes, the copy is `copy` | 2147-2149, 2192 |
| baa5e569dfff86f4 | `gameexit` | 2449-2450 | `allowtimetocorrecterrorswhenquitting();` alone, without braces | goes: the block comes | 2153-2157 |
| d2190f4de4e55cbb | `gameexit` | 2452-2459 | `if(frecfilep != NULL)` for the source's `else if(ud.recstat == 2)`, `frecfilep = NULL;` in its braces | becomes 0e93d7784bca41d4, `bug` | 2159-2160 |
| 56da861d027503bc | `gameexit` | 2464-2465 | `ud.m_recstat != 2 && ud.last_level >= 0 &&` (the comment `FIX_00089`) | goes | 2165 |
| 1bd9ce2a4f821d10 | `gameexit` | 2468-2472 | five comment lines (`FIX_00028`) and no `setgamemode` | goes: the line comes | 2171 |
| 011ba39b86182c54 | `gameexit` | 2475-2484 | `uninitmultiplayers();` under `if(playerswhenstarted > 1)`; `true` for `playonten == 0`; `if(ud.showcinematics)` (`FIX_00029`) | goes | 2179-2180 |
| f10a626cb6ef95ed | `gameexit` | 2493-2501 | no `binscreen();`, `if(true)` for `if(playonten == 0)` | becomes 8613924157010e65, which stays: `binscreen();` alone | 2189-2190 |
| f14f4544b8dbbc31 | `gameexit` | 2504-2508 | `printf("\n%s\n",t);` under `#else` of `#if PLATFORM_DOS` | goes | 2193-2194 |
| 9582eb3f1d0c0bf2 | `gameexit` | 2515-2517 | `plat_unlink("duke3d.tmp");` and `Error(EXIT_SUCCESS, "");` | stays, `platform` | 2200, 2202 |
| 46c335341695e630 | `closedemowrite` | 8698-8699 | `plat_fseek` and `plat_fwrite` | stays, `platform` | 8634-8635 |
| 51cc9b1a3cb182ff | `closedemowrite` | 8702-8703 | `plat_fclose(frecfilep);` and `frecfilep = NULL;` | becomes 5faee7945d24da18, `bug` | 8638 |

`RECON: GAME.C:2168-2172` is an `#if` on the version: the 1.5 build compiles 2171. `2174-2177` lies
under `#ifdef ONELEVELDEMO`, which no build defines (`RECON: DUKE3D.H:46` is a comment). The source
holds no `showcinematics`. `playonten` is the variable of `G/global.c:203`, which no line of the
tree writes: `playonten == 0` is true where `true` stood. The three hunks that this change leaves
alone: 23b44eeb1b5f1827 and a022a6ef1ae89691 of `domovethings`, dc183aea2a05c3f8 of `spawn`.

**Read in the 1.5 EXE** by the coordinator on 2026-12-27 (`dis` of `tools/tracespike/ledis.py`), for
what no source shows: the C library's `fclose`, and where the source writes into a string.
`gameexit` is 0x16020-0x1615a and is the source line for line: `ud.recstat` (0x189ceb) is read at
0x16066; 1 calls `closedemowrite` at 0x16071, 2 calls `fclose` (0xaa21b) of `frecfilep` (0xd7f5c) at
0x16082; `dobonus` is called at 0x160b9 and `setgamemode` at 0x160cf; `showtwoscreens` (0x15ef0) at
0x160ef under `playonten` (0xd8368) 0; `binscreen` (0x15fe0) at 0x16105; and at 0x1611f, where the
message is one blank, a zero byte is written at the address the caller passed
(`RECON: GAME.C:2192`). The callers pass literals and `tempbuf`: the DOS program can write its
literals and the host cannot, and after that write the function only prints the string and ends the
program. A copy gives the same output: reason `bug`, as the literal of `opendemoread`
(c2ace23a8ed92d05). The longest literal a caller passes has 164 characters, and the six messages
built in `tempbuf` are a format of under 100 characters with one or two numbers, or
`Map %s not found!` with a name of at most 127 characters: 255 hold each.

`closedemowrite` is 0x23440-0x234c9: with `ud.recstat` 1 and `ud.reccnt` (0x1899a3) above 0 it
writes the rest, seeks and writes the count and sets `ud.recstat` and `ud.m_recstat` to 0; with
`ud.reccnt` 0 it does none of that; in both cases it calls `fclose` of `frecfilep` at 0x234bf. So a
recording that ends with `ud.reccnt` 0 (its tics a multiple of 2520, `RECON: GAME.C:8618-8622`)
leaves `ud.recstat` 1 and the count of the file 0, and the next call, that of `gameexit` at 0x16071,
closes the stream a second time. `fclose` (0xaa21b-0xaa249) walks the list of open streams (its head
at 0x327844): for a stream the list does not hold it returns -1 at 0xaa228-0xaa22f and calls
nothing. The close of an open stream ends in 0xad4b0-0xad4e8, which takes the stream's node off that
list (0xad4d6) and puts it on the list at 0x327790. So the second `fclose` of a stream, and the
`fclose` of a pointer that was never opened (`frecfilep` starts as NULL, `RECON: GAME.C:163`),
return -1 and change nothing, as long as no `fopen` ran between: the tree marks a closed stream with
NULL and skips the call. The pull request shows the disassembly of 0x16066-0x16087, 0x16114-0x16121,
0x23445-0x23456 with 0x234ba-0x234c4, 0xaa21b-0xaa249 and 0xad4b0-0xad4e8, and no more of the EXE.

**The change.** `Game/src/game.c`, `tools/check/allowlist/game.c.txt`, `tools/check/converge.json`
and `tools/check/style-allow.txt`. No other file.

1. `gameexit`, from its first line to the line before `    if(*t != 0) ps[myconnectindex].palette`:
   the ten lines of the first table below, word for word (the fifth is empty), in place of lines
   2441-2445 and the empty line 2446 stays after them. The body reads `t` as before.
2. `gameexit`, the rest: each row of the table above that says "goes" becomes the source's lines,
   token for token, in the indentation of the source's line, and every comment line of `CTW`,
   `FIX_00089`, `FIX_00028` and `FIX_00029` in the function goes. The lines that come, as the tree
   has them after the change: `    if(numplayers > 1)`, `    {`,
   `        allowtimetocorrecterrorswhenquitting();`, `        uninitmultiplayers();`, `    }`;
   `    if(ud.recstat == 1) closedemowrite();` on one line, then the eleven lines of the second
   table; `    if(playerswhenstarted > 1 && ud.coop != 1 && *t == ' ')`;
   `        setgamemode(ScreenMode,ScreenWidth,ScreenHeight);` after `dobonus(1);`;
   `    if( *t != 0 && *(t+1) != 'V' && *(t+1) != 'Y' && playonten == 0 )` and
   `        showtwoscreens();`; after `        setvmode(0x3);` the lines
   `        if(playonten == 0)`, `        {`, `            if(*t == ' ' && *(t+1) == 0) *t = 0;`,
   the `printf` of 22 `\n` of `RECON: GAME.C:2193`, `            printf("%s%s","\n",t);` and
   `        }`. `plat_unlink("duke3d.tmp");` and `Error(EXIT_SUCCESS, "");` stay as they are, and no
   `binscreen();` comes.
3. `closedemowrite`: lines 8702-8703 become the nine lines of the third table. Nothing else of the
   function.
4. `opendemoread`: the two comment lines of the fourth table above `    char  d[] = "demo_.dmo";`
   (line 8580), which the review of pull request 273 found missing (AGENTS.md section 7).
5. Nothing else of `Game/src/game.c`: no rename, no reformatting, no other comment.

   | `gameexit`, its head, word for word |
   |---|
   | `void gameexit(char  *t)` |
   | `{` |
   | `    short i;` |
   | `    char  copy[256];` |
   | (an empty line) |
   | `    // RECON: GAME.C:2192, EXE 1.5 0x1611f: a zero is written into the caller's string, which is` |
   | `    // a literal at most callers. The host cannot write a literal: t becomes a copy, which holds` |
   | `    // every message a caller passes.` |
   | `    strncpy(copy,t,256); copy[255] = 0;` |
   | `    t = copy;` |

   | `gameexit`, after `    if(ud.recstat == 1) closedemowrite();`, word for word |
   |---|
   | `    else if(ud.recstat == 2)` |
   | `    {` |
   | `        // EXE 1.5 0x16082: fclose (0xaa21b) of frecfilep. For a stream that is not open (none was` |
   | `        // opened, or closedemowrite closed it) it returns -1 and does nothing else` |
   | `        // (0xaa224-0xaa22f).` |
   | `        if (frecfilep != NULL)` |
   | `        {` |
   | `            plat_fclose(frecfilep);` |
   | `        }` |
   | `        frecfilep = NULL;` |
   | `    }` |

   | `closedemowrite`, after the `}` of `if (ud.reccnt > 0)`, word for word |
   |---|
   | `        // A call with ud.reccnt 0 closes the stream and leaves ud.recstat 1, so a later call` |
   | `        // closes it a second time (EXE 1.5 0x234bf). fclose (0xaa21b) returns -1 for a stream` |
   | `        // that its list of open streams does not hold and does nothing else (0xaa224-0xaa22f).` |
   | `        // NULL marks the closed stream for the host.` |
   | `        if (frecfilep != NULL)` |
   | `        {` |
   | `            plat_fclose(frecfilep);` |
   | `        }` |
   | `        frecfilep = NULL;` |

   | `opendemoread`, above `    char  d[] = "demo_.dmo";`, word for word |
   |---|
   | `    // RECON: GAME.C:8512, 8517, 8519: d points at the literal "demo_.dmo", whose fifth character` |
   | `    // is written in place (EXE 1.5 0x22e69, 0x22e72, 0x22e80). The host cannot write a literal.` |

6. `tools/check/allowlist/game.c.txt`: five lines after its 26, in this order:

   | Line of `tools/check/allowlist/game.c.txt`, word for word |
   |---|
   | `46c335341695e630 platform RECON: GAME.C:8634-8635: fseek and fwrite of closedemowrite through plat_fseek and plat_fwrite` |
   | `5faee7945d24da18 bug EXE 1.5 0x234bf, 0xaa21b-0xaa22f: the second fclose of the stream returns -1 and changes nothing` |
   | `4bb774a8be409b52 bug RECON: GAME.C:2192, EXE 1.5 0x1611f: the zero written into the caller's string, a literal at most callers, goes into a copy` |
   | `0e93d7784bca41d4 bug EXE 1.5 0x16082, 0xaa21b-0xaa22f: fclose of a stream that is not open returns -1 and changes nothing` |
   | `9582eb3f1d0c0bf2 platform RECON: GAME.C:2200, 2202: unlink through plat_unlink, exit through Error, which closes the host video` |

7. `tools/check/converge.json`: what `python3 -B tools/check/converge.py --count` writes:
   `"Game/src/game.c": 4`, the other six as they are.
8. `tools/check/style-allow.txt`: the two rows of `Game/src/game.c` become the two below, word for
   word. Three statements without braces go (845 to 842) and `short i;` comes (488 to 489).

   | Row of `tools/check/style-allow.txt`, word for word |
   |---|
   | `Game/src/game.c brace 842 one-line if, for and while of RECON: GAME.C:6986, 8525, 8528, 8652, 8679, 8686, 8740, 8799 and 8808` |
   | `Game/src/game.c type 489 the return type of RECON: GAME.C:417, which the source leaves to implicit int, and the locals short i; of RECON: GAME.C:2149 and short p; of RECON: GAME.C:8649` |

**The warnings** (AGENTS.md section 6, the exception for a line an issue makes equal to the 1.5
source text). `Game/src/game.c` has 344 before and 346 after: `short i;` is unused, as in the
source, and `setgamemode(ScreenMode,ScreenWidth,ScreenHeight);` passes an `int32` where the
prototype of `E/engine.h:39` has `uint8_t`. `python3 -B tools/check/baseline.py --check BASE` then
prints `Game/src/game.c: warnings 344 -> 346` and exits 1: the pull request shows it with its exit
status as it is and does not call the check passed. On a `master` that holds M3-33, which takes two
warnings off the file, the two numbers are 342 and 344. The long functions fall from 123 to 122.

**The proof** (AGENTS.md section 5, a fix toward vanilla). No corpus line diverges before this
change and none plays these lines, so the pull request shows, for each row of the table that says
"goes" or "becomes", the `RECON:` line beside the tree's line after the change, and for the three
`bug` hunks the disassembly named above, a line of words beside each instruction that matters.
`python3 -B tools/trace/status.py --improved BASE` exits 1 with `no line better than`: it is shown
as it is.

**Measured by the coordinator**, 2026-12-27, GCC, `LC_ALL=C`, `nice -n 19`, two authors building and
playing beside it. The trial is the local commit `485d303` on `92a1a72`, never pushed: the drafting
agent's `8c031f1` carried there (`Game/src/game.c` merged by itself, the three files of
`tools/check/` by hand), then the head of `gameexit`, the comments, the allowlist line of the copy
and the two rows as this text gives them. The acceptance command on `92a1a72`: exit 1 in 4 s at the
`grep -x`; the count line there is `Game/src/game.c: 14 not allowed, 26 allowed`. On the trial: exit
0 in 248 s with `Game/src/game.c: 4 not allowed, 31 allowed`,
`converge.py: the counts of tools/check/converge.json hold` and `100% tests passed out of 188`; the
tree clean and `TMPDIR` empty after it. `style.py --check 92a1a72`, `licences.py` (397 files),
`layers.py` (118 files) and `tools/frame/status.py --check`: exit 0 each.
`baseline.py --check 92a1a72`: `Game/src/game.c: warnings 344 -> 346` and
`baseline: worse than 92a1a72`, exit 1. `tools/trace/status.py --improved 92a1a72`:
`status.py: no line better than in 92a1a72`, exit 1. `git diff --stat 92a1a72 485d303 -- tests`
prints nothing.

`python3 -B tools/check/covered.py 92a1a72 485d303`: exit 1 in 275 s, its 127 plays `identical` (the
lines of 1.5 and of `own/` that `tests/corpus-status.txt` calls equal), and 15 lines of `G/game.c`
on the trial that no play runs, which are all the lines of the change that hold a statement: 2441,
2449, 2450, 2457, 2460, 2461, 2466, 2468, 2476, 2479, 2482, 2483, 2492, 8695 and 8697.

The second close, by hand: a script of 2520 tics (`volume 0`, `level 0`, `skill 2`, `name DUKE`,
`ffire 1`, `tic 2520`) given to `python3 -B tools/trace/record.py SCRIPT OUT`, with the refusal of
`tools/trace/record.py:123` lifted in the scratch tree for the run and put back after it. On
`92a1a72`: `record.py: the port exited with status -11`, exit 1. On the trial: exit 0 and a file of
1043 bytes whose count, its first four bytes, is 0, as `closedemowrite` leaves it with `ud.reccnt`
0. The file is deleted.

**Tested by the acceptance command**, each thing singly, by the coordinator on `485d303`, each
undone at once and judged by `python3 -B tools/check/converge.py Game/src/game.c` and
`python3 -B tools/check/converge.py --check` run alone, not by the whole command. For all but the
last the `grep -x` of the count line is the part that fails; the last line the tool prints:

- Each of the five allowlist lines taken out, in turn: `Game/src/game.c: 5 not allowed, 30 allowed`.
- `uninitmultiplayers();` taken out of the block of `numplayers > 1`: `5 not allowed, 31 allowed`.
- `else if(ud.recstat == 2)` taken out, its block left: `5 not allowed, 30 allowed`.
- The two tests of `FIX_00089` put back, `ud.m_recstat != 2 && ud.last_level >= 0 &&`:
  `5 not allowed, 31 allowed`.
- `setgamemode(ScreenMode,ScreenWidth,ScreenHeight);` taken out: `5 not allowed, 31 allowed`.
- `if(ud.showcinematics)` put back above `showtwoscreens();`: `5 not allowed, 31 allowed`.
- The two `printf` replaced by `printf("\n%s\n",t);`: `5 not allowed, 31 allowed`.
- The guard of `closedemowrite` taken out, `plat_fclose(frecfilep);` alone before
  `frecfilep = NULL;`: `5 not allowed, 30 allowed`.
- `short i;` taken out: `5 not allowed, 30 allowed`.
- The committed count, 5 for 4 in `converge.json`: the count line stays, and `converge.py --check`
  prints `Game/src/game.c: 4 not allowed, committed 5` and exits 1 there.

**Not tested by it.** The comments, the words of the five allowlist lines and the rows of
`style-allow.txt` (`style.py --check BASE` judges the rows): read in the diff. The second close:
`tools/trace/record.py` refuses a script whose tics are a multiple of 2520, so no test records one;
the coordinator's run above is by hand. The branch of `ud.recstat` 2, `dobonus` with `setgamemode`,
and `uninitmultiplayers`: no test quits while a demo plays or has more than one player. The
recording tests end the port through `gameexit(" ")` (`G/game.c:9484`, after `closedemowrite` wrote
the count): by the coordinator's reading, not by a count of `covered.py`, which plays demos only,
they run the head of the function, `showtwoscreens`, the two `printf` and the last three calls; they
compare the file, not what the port prints.

**Decided by the coordinator**, 2026-12-27; the owner may overturn each.

- The copy of the message goes on the allowlist as `bug`, as the first text of this issue said it
  would if 0x1611f held. The parameter keeps the source's name and `t = copy;` makes the body the
  source's: the hunk is four added lines, and `short i;` comes back as `short p;` did in M3-35.
- The 22 line feeds and `printf("%s%s","\n",t);` come with the source's lines: on DOS they move the
  cursor below the screen `binscreen` loads. `binscreen();` itself stays out (8613924157010e65): it
  reads a file of the game into the text screen at 0xb8000, which the host has not, and waits for
  the issue of M5 that draws the original's text screen. The first text gave 0x15ef0 for it: that is
  `showtwoscreens`; `binscreen` is 0x15fe0.
- `frecfilep = NULL;` after each close stays inside the two `bug` hunks: NULL is how the host knows
  a closed stream, which the EXE knows by its list.
- `showtwoscreens` is called as the source calls it; the function itself is not a unit `converge.py`
  compares and does not change.
- Asked by the author with pull request 276: this text gives 0xaa228-0xaa22f for the return of -1,
  the two comments 0xaa224-0xaa22f and two allowlist lines 0xaa21b-0xaa22f. All three stand: 0xaa21b
  is the first instruction of `fclose`, 0xaa224 the test for the end of the list, 0xaa228 where -1
  is loaded, and each range ends at the `ret` of 0xaa22f.

**Not here:** `binscreen` and the text screen (M5); the two hunks of `domovethings` and the one of
`spawn`; `showtwoscreens`; the readers and the menu line of `ud.showcinematics` (`G/game.c:7560`,
`G/menues.c`, `G/config.c`); a recording that goes on after its stream was closed with `ud.recstat`
left at 1 (`record` then writes to a closed stream, and a later `fopen` of the EXE can take the
freed stream from the list at 0x327790: not read, and the tree's `dfwrite` would get NULL); the
refusal of `tools/trace/record.py` and a test that records 2520 tics, which needs
`tools/trace/mkdemo.py` to write the count 0 (an issue of its own).

**Started on the `master` that first holds this paragraph**, 2026-12-27; its files outside `docs/`
are those of `6b41bfa`.

**Seen by its review** (pull request 276 on the head `7362061`, accepted and merged as `ce8b3d5`),
2026-12-27: nothing against the change. The command by the coordinator on `master` at `ce8b3d5`:
exit 0 in 157 seconds, `Game/src/game.c: 4 not allowed, 31 allowed`,
`converge.py: the counts of tools/check/converge.json hold` and `100% tests passed out of 188`, the
tree clean and `TMPDIR` empty after it.

- "(`style.py --check BASE` judges the rows)" holds for the `type` row alone: a count may lie under
  its row, so with `brace 845` of the base put back for 842 the check passes. 842 is what
  `style.py --print` counts on the head.
- The reason `platform` of 9582eb3f1d0c0bf2: `Error` is a function of `G/global.c` that calls
  `plat_video_exit()`, not one of the platform layer. The line holds by the precedent of M3-35
  (`ACTION` of `G/control.c`, 8b65a463e59253ee), which this text does not name for it.
- `RECON: GAME.C:163` is cited without its block: 160-164 is an `#if` on the version whose other
  branch starts `frecfilep` at -1. The 1.5 build compiles 163.
- The review ran the second close by hand as this text gives it: the port of the base ends with
  status -11, the port of the head writes 1043 bytes whose count is 0.

## M3-37 A corpus line with a long player name

- Kind: non-simulation
- Depends: M3-27
- Traces: unchanged: no committed trace changes; one is added, `tests/traces/own/name36.trace` (200 lines, made by the EXE), and `tests/corpus-status.txt` gets the line `own/name36 38`
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && python3 -B tools/trace/status.py --check && ctest --test-dir build -R "^(trace|record_bytes)_own/name36$" --no-tests=error --output-on-failure && sh tools/oracle/regen.sh --check --only own/name36 && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: one line of the corpus plays with a PlayerName of 36 characters, in the DOS EXE and in the
port, so that M3-33 (the player name as the source declares it) is shown by a trace that
diverges before it and matches after (AGENTS.md section 5, a fix toward vanilla), not only by
`RECON:` lines and EXE addresses. On DOS the zero after a 36-character name lands in byte 0 of
`max_ammo_amount[1]`, the pistol's (EXE 1.5 0x15e308 `myname[32]`, then 0x15e328
`max_ammo_amount`; M3-33 gives the disassembly), and the pistol's ammunition is then refused.

This issue is for the author who has read AGENTS.md and this text and nothing else. Measured by
a drafting agent on 2026-12-27 on `c2f3e3a` (the `master` of that day) with the game files and
one emulator at a time; the spike is the local commit `adf7459` on `c2f3e3a`, never pushed. Line
numbers are those of `c2f3e3a`. No byte of a game file is in this text: the demo is made from a
script of the project, its configuration is the project's, and its trace is a trace file.

**What the tree has**, at `c2f3e3a`.

- The own lines are `tests/corpus.txt:133-136`; `own/holster` alone has a configuration,
  `tests/demos/holster.cfg`, the file `mkdemo.config_path` gives (M3-27). `port.py`, `regen.py`
  and `dostrace.py --cfg` play a line with it.
- No configuration of the corpus has a PlayerName: `tools/oracle/duke3d.cfg` and `holster.cfg`
  have no `[Comm Setup]`.
- `tools/trace/test_mkdemo.py:275-287`, `test_committed`: every `tests/demos/*.cfg` is the
  oracle's file with the one line `Messages = 0` added. A second file with more lines fails it.
- The pickup: the CON command `addammo` sets `killit_flag = 2` and adds nothing when
  `ps[g_p].ammo_amount[*insptr] >= max_ammo_amount[*insptr]` (`RECON: GAMEDEF.C:9777-9783`), so
  the item stays. With `max_ammo_amount[1]` at 0 the pistol's ammunition is never taken.

**What the drafting agent found.** The script `name36` (E4L8, 200 tics: stand 30, walk 40 at
`fvel=-20 svel=1280`, stand 130) walks over the pistol ammunition ahead of the start. E4L8 was
chosen as the map whose nearest item `AMMO` (`G/names.h:53`) lies nearly straight ahead of the start
(the start looks at angle 497 and the item lies at angle 513 from it; "straight ahead" until the
first review), by a scratch reading of the maps that is not kept. With `tests/demos/name36.cfg`:

- The EXE (`sh tools/oracle/regen.sh --only own/name36`, exit 0, 50 s on `c2f3e3a` with the
  files added): `nspr=918` at tic 0, then `nspr=887` from tic 1 to 199. The item stays.
- The port of `c2f3e3a` against it: `first divergence at tic 38: ps,nspr,spr,hit differ`; its
  `nspr` is 887 to tic 37 and 886 from tic 38. It takes the item: its `myname` is 2048 bytes
  (`G/global.c:201`), and the name does not reach `max_ammo_amount`.
- The port of the M3-33 spike (`c0374ab`) against it: `identical: 200 tics`.
- Without the emulator first (step F1 of M3-33): the traces of the port of `c2f3e3a` and of
  `c0374ab`, `DN3D_KEEP_TRACES` set, first differ at tic 38 in `ps,nspr,spr,hit`.

**The change.** Six files.

1. `tests/demos/name36.txt`, the script (12 lines: three of comment, five of head, an empty one,
   three of tics). Its comment, word for word: `# One player on E4L8, 200 tics: walks to the
   pistol ammunition ahead of the start. The line plays` / `# with tests/demos/name36.cfg, a
   PlayerName of 36 characters. fvel and svel are the velocity on` / `# the map's x and y axes.`
   Head: `volume 3`, `level 7`, `skill 2`, `name DUKE`, `ffire 1`. Tics: `tic 30`, `tic 40
   fvel=-20 svel=1280`, `tic 130`, each with a comment (`stand`, `walk: vel 40 at angle 517`,
   `stand`).
   517 is the angle of the line's vector to the nearest unit (517.09), as `tests/demos/walk.txt:11`
   says 422 of `fvel=350 svel=1230` (421.64). Until the first review this text gave 513, the angle
   at which the item lies from the start.
2. `tests/demos/name36.cfg`: `tests/demos/holster.cfg`, then an empty line, `[Comm Setup]` and
   `PlayerName = "ABCDEFGHIJKLMNOPQRSTUVWXYZABCDEFGHIJ"` (15 lines). The line `Messages = 0` is
   holster's; the line was not tried without it.
3. `tests/corpus.txt`, after `own/holster`: `own/name36 1.5 NAME36.DMO E4L8 200`.
4. `tests/traces/own/name36.trace`: made by `sh tools/oracle/regen.sh --only own/name36`; its
   sha256 is `f99e6afc0010b206592bcf03c0a118dac4673ae77f34cd5ef27e6d75f11df07b`. The author makes
   it again and holds it against that sum.
5. `tests/corpus-status.txt`, after `own/holster equal`: `own/name36 38`.
6. `tools/trace/test_mkdemo.py`: before `class Config`, a table `TAIL` of the lines a committed
   file has at its end beyond the oracle's, `{"name36.cfg": ["", "[Comm Setup]", 'PlayerName =
   "' + "ABCDEFGHIJKLMNOPQRSTUVWXYZ" + "ABCDEFGHIJ" + '"']}`, under the comment `# name36.cfg: a
   PlayerName of 36 characters, whose zero the EXE writes into max_ammo_amount[1].`;
   `test_committed` compares with `base + TAIL.get(name, [])`, and its docstring is `Each
   committed .cfg is the oracle's file with one line added, Messages = 0, and then the lines
   TAIL has under its name, if it has any.`
   It is on two lines, the first ending with `and then`. Until the first review it ended
   `and the lines of TAIL at its end`, which can be read as every line of `TAIL` in each file. The
   comparison stays exact: a file not in `TAIL` is held to the oracle's file plus `Messages = 0`, as
   before. AGENTS.md section 2.3: the test changes because a second configuration is committed, and
   nothing it compared is let through.

**Measured by the drafting agent**, 2026-12-27, GCC of the machine, `LC_ALL=C`, `TMPDIR` a
canonical path, while other agents built and ran emulators on the machine.

- The acceptance command on `c2f3e3a`: exit 8 in 3 s, at `ctest -R`, `No tests were found!!!`.
- On `adf7459`, run twice, the second on what the first left: exit 0 in 238 s and 239 s; each
  prints `100% tests passed out of 2`, `own/name36: identical: 200 tics` and `100% tests passed
  out of 186`; `TMPDIR` entries 0 and `git status --porcelain` lines 0 after them.
- A first trial without step 6 (the local commit `c20ca29`): exit 8 in 227 s, `trace_tools`
  alone failed, in `test_committed`; hence step 6.
- `status.py own/name36 --exe` the port of `c2f3e3a`: `own/name36 38`, exit 0.
- On `adf7459`: `style.py --check c2f3e3a`, `style: not worse than` and the full hash;
  `licences.py`, `licences: no finding in 390 files`; `layers.py`, `layers: no finding in 117
  files`: exit 0 each. `status.py --improved c2f3e3a`: `status.py: no line better than in
  c2f3e3a`, exit 1, as a new line that is not `equal` gives.
- `sh tools/oracle/regen.sh --check --only own/name36`, alone, on the files of `adf7459`:
  `own/name36: identical: 200 tics`, exit 0, 48 s.

**Tested by the acceptance command**, each break made alone on `adf7459` and undone, with a
control before the first and after the last. The parts: S `status.py --check`, T
`trace_own/name36`, R `record_bytes_own/name36`, U `trace_tools`, and for the last three breaks
G `regen.sh --check --only own/name36` (the emulator, one run each).

- Controls: S exit 0, T, R and U pass.
- `own/name36 39` for `38`: T fails; S, R, U pass.
- The status line taken out: S fails, `status.py: tests/corpus-status.txt:125: no line for
  own/name36`, exit 1; T fails.
- `test_mkdemo.py`'s `TAIL` one letter off: U fails.
- The committed trace with the seed of tic 10 changed: T fails; G prints `own/name36: first
  divergence at tic 10: seed differ`.
- `name36.cfg` without its `[Comm Setup]` lines: U fails; G prints `own/name36: first divergence
  at tic 38: ps,nspr,spr,hit differ` (the EXE then takes the item, as the port does); T passes,
  the port of `adf7459` diverging at 38 from the trace either way.
- The corpus line with 199 tics for 200: S, T, R, U pass; G fails,
  `own/name36: equal for 199 tics, then lengths differ: 200 vs 199`, exit 1 in 48 s (the
  coordinator, on `adf7459` carried onto `49ac418`; the drafting agent had not run G on it).

**Not tested by it**: the same play without `Messages = 0`. That the port diverges for the reason of
M3-33: the command shows only that it diverges at tic 38; M3-33's change, which makes it
`identical: 200 tics`, shows the reason. A comment of the script and the docstring: no part of the
command compares them (unittest prints the first line of the docstring under a failing
`test_committed`; "reads" until the second review).

**Measured by the coordinator**, 2026-12-27, `LC_ALL=C`, `nice -n 19`, other agents building and
playing. The files under `tests/`, `tools/trace/` and `tools/oracle/` have the same bytes on
`c2f3e3a` and on `49ac418`, so the line numbers above are those of `49ac418`; each cited line was
read there. `adf7459` carried onto `49ac418` (a commit of its own, not pushed): the acceptance
command exits 8 in 30 s on `49ac418`, from a tree not yet built, with `No tests were found!!!`; on
the change it exits 0 in 279 s with `100% tests passed out of 2`, `own/name36: identical: 200 tics`
and `100% tests passed out of 186`, and the trace has the sha256 above; `TMPDIR` empty and the tree
clean after it. The number of tests is the tree's, and other merges move it.

**Decided by the coordinator**, 2026-12-27; the owner may overturn each.

- The demo comes before the change of the port, in a pull request of its own (AGENTS.md section 5):
  its status line `38` is the divergence M3-33 removes.
- `Messages = 0` stays in `name36.cfg`: the file is `holster.cfg` with three lines after it, and
  `test_committed` goes on holding every committed configuration to the oracle's file with that one
  line added. The play without it is not tried.
- `TAIL` is asked for and weakens nothing (AGENTS.md section 2, rule 3): the test compared one file
  exactly and now compares two exactly.

**Started on the `master` that first holds this paragraph**, 2026-12-27; its files outside `docs/`
are those of `956e69b`.

**Seen by the first review** (pull request 271 on the head `69fa3df`, rejected), 2026-12-27. One
reason, row 13, and this text was its cause: it gave the comment of the walk word for word as
`walk: vel 40 at angle 513`, and the vector of that line, `fvel=-20 svel=1280`, is at angle 517.
Checked by the coordinator on the map and by arithmetic, numbers only: the start angle is 497, the
nearest `AMMO` lies at 513.35 from the start, the vector is at 517.09. Nothing else stood against
the change: the command twice on the head, exit 0 in 282 s and 233 s; 127 kept traces of the base
the same bytes on the head; the trace the review made itself is the committed one; the six breaks as
this text gives them and one by hand from a clean tree; the three other build directories.

**The answer** changes two files and no code: line 11 of `tests/demos/name36.txt` (the number 513
becomes 517, nothing else, the comment stays at its column) and the docstring of `test_committed` in
`tools/trace/test_mkdemo.py` (step 6). By the coordinator on `69fa3df` with the two lines changed (a
local commit, not pushed): `mkdemo.py` makes the same 764 bytes from the script before and after;
`python3 -B -m unittest test_mkdemo` in `tools/trace`, `Ran 23 tests`, `OK (skipped=1)`;
`test_mkdemo.py` has the same syntax tree with docstrings out. The trace, the status line and the
configuration do not change.

- The script's `svel=1280` is one more than vel 40 gives at angle 517 (1279): a rounded input, as
  that of `tests/demos/walk.txt`. It stays: with `fvel=-20 svel=1279` the port's play differs from
  the committed trace from tic 31 (the review's run), so the line would need a new trace of the EXE
  for one unit of a comment's exactness.
- `regen.sh --check --only own/name36` alone and `roundtrip_test.sh` are in no step of SKEPTIC.md
  for this diff; the review ran the first once and left the second under "Not checked".

**Seen by its second review** (pull request 271 on the head `103df3d`, accepted and merged as
`21e9b70`), 2026-12-27: nothing against the change. The command by the coordinator on `master` at
`21e9b70`: exit 0 in 233 seconds, `100% tests passed out of 2`, `own/name36: identical: 200 tics`,
`100% tests passed out of 186`, the tree clean and `TMPDIR` empty after it.

- The answer was shown to be a comment and a docstring alone: one byte of the script differs and
  `mkdemo.py` makes the same 764 bytes from both; `test_mkdemo.py` has the same syntax tree with
  docstrings out. The break of `TAIL` made again, in the built tree and by hand from a clean tree
  (the whole command, exit 8 in 354 s, `trace_tools (Failed)`). In `merged` on `e1e037d` the command
  exits 0 in 294 s.
- The text of the pull request carried a section on its review, which "Limits" of SKEPTIC.md asks a
  text not to do: the coordinator's message to the author had asked for it. A message for an answer
  asks for a text that describes the branch as it is.

**Not here**: the change of the port (M3-33). A name from the command line, which no line
passes. 1.4 and 1.3D: their layouts were not read.


## M3-38 The engine's functions declared as the 1996 source declares them

- Kind: fix
- Depends: M3-20
- Traces: unchanged: five functions return `int` where no caller reads a value, two lose `static`, locals come back that nothing reads, two initialisers go that no path needs, and one store comes back whose only reader is inside a block comment of the source; 129 traces of the port identical before and after on a spike
- Acceptance: `sh -c 'sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py Engine/src/engine.c >/dev/null && ! python3 -B tools/check/converge.py Engine/src/engine.c | grep -E "f6ff735a45d7b844|d6e7a435680b3dd8|630ec1d276b79cdc|6c4b9071f156f6a9|bb588b07ed06d098|2a4f1b2b4008275b|1f3f09f41c0c442b|e34a553e1e238e85|8fbccd0efa323856|ee384b8e2198f764|1bdea635effed50b|bc4d34127c06e708|f83b3166457c5d90|5e7fcc6f65b4474c|134fe63854e6fa8e|4628f732cc0094a5|a2df7103f9ef1ad8|665914072cee75e3|8f4c6a35bb383d28|aa7b55bd27df72d9|bd81e00ce8abf552|27960dcd4ce9f6ec" && python3 -B tools/check/converge.py --check && cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: 14 of the 67 hunks of `Engine/src/engine.c` that M3-20 leaves not allowed go. Eight hunks on a
definition line become allowed `type` hunks with a new hash, as the 24 of M3-20 are: seven lose
`static` or `void`, and `setsprite` gets its two locals back. Six hunks of locals, initialisers and
one store go with nothing in their place. The count falls from 67 to 53. Four more definition lines
of the stub (`alignflorslope`, `getzrange`, `getzsofslope`, `keepaway`) stay as they are: their
source holds `return;`, which C17 refuses in a function that returns `int` ("Not here", "For the
owner").

This issue is for the author who has read AGENTS.md and this text and nothing else. A drafting agent
measured on 2026-12-27 on a local commit that held the change of M3-20 as the coordinator had made
it from that issue's text. M3-20 is merged since (pull request 289, `c5aba2c`) with the same bytes:
`git diff --stat` between the agent's tree and `c5aba2c` over `Engine`, `Game`, `Platform`, `tests`,
`tools` and `CMakeLists.txt` prints nothing (coordinator), and this text names that tree `c5aba2c`.
The agent's spike is a local commit on it, never pushed. `master` has gained M5-10 since (pull
request 290, `36d1981`), which takes nine lines out of `E/engine.c` above every line this issue
names and changes no line it names: the coordinator put the agent's change on `36d1981` and ran it
again ("Measured by the coordinator"). `E/` is `Engine/src/`, `G/` is `Game/src/`, `REF` is
`build/refs/recon-build/ENGINE.C` after `sh tools/check/fetch_refs.sh`. Line numbers are those of
`36d1981`, by `grep -n`: each line of `E/engine.c` is 9 less than on `c5aba2c`, where the agent ran.
The change keeps every one of them (`pushmove` gains one line and loses one).

**What the tree has**, by the drafting agent on `c5aba2c` and again by the coordinator on `36d1981`.
`python3 -B tools/check/converge.py Engine/src/engine.c` exits 0 and ends
`Engine/src/engine.c: 67 not allowed, 24 allowed`. The 18 hunks of the stub, each as the tool
prints it (unit and hash), with the tree's line, what the tree has, and the source's line. None of
the `REF` lines lies inside an `#if` (a scan of the directive nesting at each line, drafting
agent).

| Unit | Hash | `E/engine.c` | The tree has | `REF` | Outcome here |
|---|---|---|---|---|---|
| alignflorslope | ce1a71e600e152f5 | 9236 | `void`; the body has `return;` (9246) | 11180, `return;` 11190, 11204 | stays |
| clipinsideboxline | f6ff735a45d7b844 | 4397 | `static int` | 4370 | `int`, allowed 134fe63854e6fa8e |
| dragpoint | d6e7a435680b3dd8 | 6699 | `void`, no `return` | 7221, no `return` | `int`, allowed 4628f732cc0094a5 |
| getzrange | f72bd8cef4e92d77 | 7714 | `void`; `return;` (7734) | 8578, `return;` 8596 | stays |
| getzsofslope | ad5210e239d301a9 | 9188 | `void`; `return;` (9206) | 11124, `return;` 11139 under `#else` | stays |
| initksqrt | 630ec1d276b79cdc | 3454 | `static void initksqrt(void)` | 4652 `initksqrt()` | `int initksqrt()`, allowed a2df7103f9ef1ad8 |
| initspritelists | 6c4b9071f156f6a9 | 5843 | `void initspritelists(void)` | 6506 `initspritelists()` | `int initspritelists()`, allowed 665914072cee75e3 |
| keepaway | 8215a6df8654f6f8 | 6768 | `static void`; `return;` (6782) | 7618, `return;` 7629 | stays |
| loadtables | bb588b07ed06d098 | 3473 | `static void loadtables(void)` | 3103 `loadtables()` | `int loadtables()`, allowed 8f4c6a35bb383d28 |
| rotatepoint | 2a4f1b2b4008275b | 7379 | `void`, no `return` | 7836, no `return` | `int`, allowed bd81e00ce8abf552 |
| raytrace | 1f3f09f41c0c442b | 6790, 6792 | `static int`, and no local `t` | 7635, 7637 | `int` and `t`, allowed aa7b55bd27df72d9 |
| setsprite | e34a553e1e238e85 | 5824, 5826 | `int` already; no locals `bad`, `j` | 6461, 6463 | `bad, j` back, allowed 27960dcd4ce9f6ec |
| getzrange | 8fbccd0efa323856 | 7726 | `uint8_t  clipyou;`, no `bad` | 8590 `char bad, clipyou;` | goes |
| hitscan | ee384b8e2198f764 | 6221 | `y1=0, z1=0`, no `z2` | 6778 | goes |
| neartag | 1bdea635effed50b | 6568 | no `z2` | 7052 | goes |
| pushmove | bc4d34127c06e708 | 7222 | `walltype *wal;`, no `wal2`, no `spr` | 7672-7673 | goes |
| pushmove | f83b3166457c5d90 | 7224-7225 | `//    int32_t dasprclipmask;` then `int32_t dawalclipmask;` | 7675 | goes |
| pushmove | 5e7fcc6f65b4474c | 7232 | `//    dasprclipmask = (cliptype>>16);` | 7682 | goes |

Where the stub was wrong, by the drafting agent on `c5aba2c`: the hitscan hunk lies at 6221 and
the source's declaration at `REF:6778` (the stub gives 6777, the definition line, beside the
declaration line 6221 of the tree). Eleven definition lines have `void` or `static`, not twelve:
`setsprite` is `int setsprite(` already and is a hunk only because its local line follows it; two
hunks hold a definition line and a local (`raytrace`, `setsprite`), not three as M3-20's "Not
here" says. The stub's count 49 cannot be reached by this issue (the four `return;` functions).

**The twelve definition lines**, by the drafting agent (`grep -rnw` over `Engine`, `Game`,
`Platform`, `tests` and `tools`).

- Prototypes: `E/engine.h:42` `getzsofslope`, `47` `initspritelists`, `75` `getzrange`, `78`
  `alignflorslope`, `85` `rotatepoint`, `93` `setsprite` (`int` already), `94` `dragpoint`; none
  elsewhere. `clipinsideboxline`, `initksqrt`, `keepaway`, `loadtables` and `raytrace` have no
  prototype and no caller outside `E/engine.c`, and no other file of the tree defines a name of the
  twelve (nor `build/_deps/sdl3-build/libSDL3.a`, by `nm`).
- Callers: `dragpoint` `G/actors.c:916`, `6526`, `6527`; `rotatepoint` `G/actors.c:911`, `5125`,
  `5160`, `5325`, `5352`; `initspritelists` `E/engine.c:3195`; `initksqrt` `E/engine.c:3479`;
  `loadtables` `E/engine.c:3608`. Each is a statement: no caller reads the value. The source's
  callers are statements too. So the five functions that end without `return` (`dragpoint`,
  `rotatepoint`, `initksqrt`, `initspritelists`, `loadtables`) are defined on the host: C17
  6.9.1 paragraph 12 makes the end of such a function undefined only when the caller uses the
  value. `clipinsideboxline` (callers `E/engine.c:7025`, `7094`, `7099`, `7105`, `7110`, `7861`)
  and `raytrace` (`7126`) read their value and return one on every path, in the tree and in
  `REF` (4377-4393, 7656 and 7665). `setsprite` has 51 calls in the `.c` files of `G/` and
  `E/`, all statements; it returns on every path.
- `alignflorslope`, `getzrange`, `getzsofslope`, `keepaway`: the source writes `return;` in a
  function of implicit int. C17 6.8.6.4 paragraph 1: "A return statement without an expression shall
  only appear in a function whose return type is void." With `int` for `void` on the four lines and
  their prototypes GCC 16.2.1 stops on `E/engine.c` with four errors,
  `'return' with no value, in function returning non-void [-Wreturn-mismatch]`, at 6782, 7734, 9206
  and 9246 (the agent's log). The agent reports that Clang 23.1.7 stops alike; its log of that Clang
  run holds one refused flag and nothing of the file. On a function of five lines with the same
  `return;` the coordinator saw both stop under `-std=c17 -Wpedantic -fsyntax-only`: GCC with the
  line above, Clang with `non-void function 'keepaway' should return a value [-Wreturn-mismatch]`.
  Every caller of the four is a statement.
- `static`: `clipinsideboxline`, `initksqrt`, `loadtables` and `raytrace` lose it. AGENTS.md
  section 8 asks before widening visibility and section 5 asks for the source's text first; the
  merged precedents decide for section 5 (M3-18, `tloadtile`: "No reason of the five allows
  `static` or `void`"; M3-19, `adduserquote`). This text is the asking that section 8 wants.
- Spelling: `int NAME(`, as the 24 lines of M3-20 in the same file. `int32_t dragpoint(` gives the
  same hash (4628f732cc0094a5) and the same `style.py` count (`type 1211` on `c5aba2c`): both are a
  name of `TYPES` in `tools/check/style.py:39-42`, and `converge.py` writes each `i32`.
- `()` for `(void)` in `initksqrt`, `initspritelists`, `loadtables`: the source's text, as
  `int krand()` (`E/engine.c:7707`, M3-20) has it. With `(void)` kept the hunk is
  `i32 initksqrt ( void ) {` against `initksqrt ( ) {`, not a return type alone. The prototype of
  `initspritelists` keeps `(void)`, as `int krand(void);` (`E/engine.h:115`) does.

**The locals and the store**, by the drafting agent (every line of the function naming the local,
by a script over each function's braces, in `REF` and in the tree).

- `raytrace` `t` (`REF:7637`), `setsprite` `bad`, `j` (`REF:6463`), `getzrange` `bad`
  (`REF:8590`), `neartag` `z2` (`REF:7052`), `hitscan` `z2` (`REF:6778`), `pushmove` `wal2`
  (`REF:7672`): each is named on its declaration line alone, in the source and in the tree.
- `pushmove` `spr` (`REF:7673`) and `dasprclipmask` (`REF:7675`, set at `7682`): read only inside
  the block comment `/*Push FACE sprites ... */` of `REF:7694-7726`. The tree has no such loop and
  no such comment. The comment is not a token `converge.py` compares and does not come with this
  issue.
- `hitscan` `y1=0, z1=0`: the reads of `y1` and `z1` before the walls are `E/engine.c:6286-6294`
  and `6334-6342`, each under `x1 != 0x7fffffff`; `x1` is set to `0x7fffffff` at 6249 and 6297, and
  each store of another value into `x1` (6269, 6282, 6317, 6330) has the stores of `y1` and `z1` on
  the same path before the read (6270-6271; 6277 and 6283; 6318-6319; 6325 and 6331). After that
  each of `x1`, `y1`, `z1` is stored before it is read (6350-6351, 6394-6396). No path reads one
  unset; the source is the same at `REF:6801-6884`. GCC with `-O2 -Wall -Wextra
  -Wmaybe-uninitialized -Wuninitialized` and Clang with `-Wuninitialized
  -Wsometimes-uninitialized`, both on the spike's `E/engine.c` with the build's own flags, warn of
  none in the file.

**The change.** `Engine/src/engine.c`, `Engine/src/engine.h`,
`tools/check/allowlist/engine.c.txt`, `tools/check/converge.json`, `tools/check/style-allow.txt`.
No other file. Each line below is given as `36d1981` has it, then as it becomes, word for word.

1. `E/engine.c:3454` `static void initksqrt(void)` becomes `int initksqrt()`.
2. `E/engine.c:3473` `static void loadtables(void)` becomes `int loadtables()`.
3. `E/engine.c:4397`: `static ` goes before `int clipinsideboxline(`; the rest of the line stays.
4. `E/engine.c:5826` `    short tempsectnum;` becomes `    short bad, j, tempsectnum;`.
5. `E/engine.c:5843` `void initspritelists(void)` becomes `int initspritelists()`.
6. `E/engine.c:6221` becomes
   `    int32_t z, zz, x1, y1, z1, x2, y2, z2, x3, y3, x4, y4, intx, inty, intz;`.
7. `E/engine.c:6568` becomes
   `    int32_t i, z, zz, xe, ye, ze, x1, y1, z1, x2, y2, z2, intx, inty, intz;`.
8. `E/engine.c:6699`: `void dragpoint(` becomes `int dragpoint(`; the rest stays.
9. `E/engine.c:6790`: `static int raytrace(` becomes `int raytrace(`; the rest stays.
10. `E/engine.c:6792` becomes
    `    int32_t x1, y1, x2, y2, t, bot, topu, nintx, ninty, cnt, z, hitwall;`.
11. `E/engine.c:7222` `    walltype *wal;` becomes the two lines `    walltype *wal, *wal2;` and
    `    spritetype *spr;`.
12. `E/engine.c:7224` `//    int32_t dasprclipmask;` goes, and `7225` `    int32_t dawalclipmask;`
    becomes `    int32_t dasprclipmask, dawalclipmask;`.
13. `E/engine.c:7232` `//    dasprclipmask = (cliptype>>16);` becomes
    `    dasprclipmask = (cliptype>>16);`.
14. `E/engine.c:7379`: `void rotatepoint(` becomes `int rotatepoint(`; the rest stays.
15. `E/engine.c:7726` `    uint8_t  clipyou;` becomes `    uint8_t  bad, clipyou;`.
16. `E/engine.h:47` `void initspritelists(void);` becomes `int initspritelists(void);`; `85`
    `void rotatepoint(` becomes `int rotatepoint(` (its second line, 86, stays); `94`
    `void dragpoint(` becomes `int dragpoint(`. Without them the build stops at `conflicting
    types`.
17. Nothing else of the two files: `alignflorslope`, `getzrange`, `getzsofslope` and `keepaway`
    keep their lines, and no comment comes.
18. `tools/check/allowlist/engine.c.txt`: eight lines after its 24, in this order, word for word:

    | Line of `tools/check/allowlist/engine.c.txt` |
    |---|
    | `134fe63854e6fa8e type build/refs/recon-build/ENGINE.C:4370: the return type the source leaves to implicit int` |
    | `4628f732cc0094a5 type build/refs/recon-build/ENGINE.C:7221: the return type the source leaves to implicit int` |
    | `a2df7103f9ef1ad8 type build/refs/recon-build/ENGINE.C:4652: the return type the source leaves to implicit int` |
    | `665914072cee75e3 type build/refs/recon-build/ENGINE.C:6506: the return type the source leaves to implicit int` |
    | `8f4c6a35bb383d28 type build/refs/recon-build/ENGINE.C:3103: the return type the source leaves to implicit int` |
    | `aa7b55bd27df72d9 type build/refs/recon-build/ENGINE.C:7635: the return type the source leaves to implicit int` |
    | `bd81e00ce8abf552 type build/refs/recon-build/ENGINE.C:7836: the return type the source leaves to implicit int` |
    | `27960dcd4ce9f6ec type build/refs/recon-build/ENGINE.C:6461: the return type the source leaves to implicit int` |

19. `tools/check/converge.json`: what `python3 -B tools/check/converge.py --count` writes,
    `"Engine/src/engine.c": 53`; no other count moves.
20. `tools/check/style-allow.txt`: `style.py` counts five more type names in `E/engine.c` (1205 to
    1210 on `36d1981`, the five `int` that replace `void`; the agent counted 1206 to 1211 on
    `c5aba2c`, before M5-10 took one `int` out of the file) and three more in `E/engine.h` (311 to
    314), which has no row. The first row becomes the first below, and the second below comes after
    the row `Engine/src/engine.c column 296`, word for word:

    | Row of `tools/check/style-allow.txt` |
    |---|
    | `Engine/src/engine.c type 1210 casts of the strict build, and the return type int of build/refs/recon-build/ENGINE.C:3103, 4652, 6506, 7221 and 7836, which the source leaves to implicit int` |
    | `Engine/src/engine.h type 314 the return type int of the prototypes of initspritelists, rotatepoint and dragpoint, which build/refs/recon-build/ENGINE.C:6506, 7836 and 7221 leave to implicit int` |

**The warnings** (AGENTS.md section 6, the exception for a line an issue makes equal to the 1.5
source text). `python3 -B tools/check/baseline.py --print` counts for `Engine/src/engine.c` 261 on
`c5aba2c` and 271 on the spike; the long functions of the file stay 32 and the total stays 122.
By kind (the flags of `baseline.py` with GCC; the same lines in both commits but these): ten new,
each on a line this issue makes the source's:

- `-Wunused-variable`, eight: `bad` and `j` at 5826 (`REF:6463`), `z2` at 6221 (`REF:6778`), `z2`
  at 6568 (`REF:7052`), `t` at 6792 (`REF:7637`), `wal2` at 7222 (`REF:7672`), `spr` at 7223
  (`REF:7673`), `bad` at 7726 (`REF:8590`).
- `-Wunused-but-set-variable`, one: `dasprclipmask` at 7225 (`REF:7675`, `7682`).
- `-Wsign-conversion`, one: `dasprclipmask = (cliptype>>16);` at 7232 (`REF:7682`), a `uint32_t`
  into an `int32_t`.

`baseline.py --check BASE` then prints `Engine/src/engine.c: warnings 261 -> 271` and
`baseline: worse than BASE` and exits 1: the pull request shows it as it is and does not call the
check passed. Not counted by `baseline.py` (it compiles with `-fsyntax-only`, which does no flow
analysis): a compile with `-O2 -Wall` adds five `-Wreturn-type`, `control reaches end of non-void
function`, at the closing braces 3470, 3499, 5872, 6739, 7389 (the five functions without
`return`); Clang adds those five and three `-Wstrict-prototypes` at 3454, 3473, 5843 (it gives one
already at 7707, `krand`). The build itself (`-std=c17 -Wpedantic`, no `-Wall`) prints none of
them.

**The proof** (AGENTS.md section 5, a fix toward vanilla). No corpus line diverges before the
change: the lines change no value any play reads. The pull request shows, for each of the 14 hunks,
the `REF` line beside the tree's line after the change, and the two runs below.

- `python3 -B tools/check/covered.py BASE HEAD`: exits 0 with no `FILE:LINE` printed. Of the
  changed lines gcov calls only the definition lines and 7232 executable; a declaration is no line
  it counts. `covered.py --reached` on them, by the drafting agent (129 plays, each `identical`):
  3454 129, 3473 129, 4397 1399226, 5824 1185863, 5843 129, 6699 20622440, 6790 885773, 7232
  406712, 7379 21491645. (`--reached` on a declaration line exits 2,
  `covered.py: Engine/src/engine.c:5826 is no code (gcov does not call it executable)`.)
- The traces of the port on BASE and on HEAD, kept by `DN3D_KEEP_TRACES=DIR` in the environment
  of the `ctest` run of the acceptance command, then `diff -r` of the two directories: nothing.

**Measured by the drafting agent**, 2026-12-27, `LC_ALL=C`, `nice -n 19`, GCC 16.2.1, Clang
23.1.7, `TMPDIR` in its own directory, other agents building and playing (load average 9 to 29).

- The acceptance command on `c5aba2c`: exit 1 in 0 s at the `grep`, which prints 14 lines, the
  last `Engine/src/engine.c setsprite e34a553e1e238e85`. On the spike: exit 8 in 237 s;
  `converge.py: the counts of tools/check/converge.json hold`, the build passes, then
  `99% tests passed, 1 tests failed out of 194`, the one `regen_test` at its case `frames`, which
  runs stand-ins and not the port (`tools/oracle/regen_test.sh:65-71`). It failed alike in each of
  the four runs of that test the agent made, on `c5aba2c` too (`ctest` exit 8 in 197 s there, the
  same count line). The cause is the spelling of the agent's `TMPDIR`, not the load and not this
  change ("Measured by the coordinator").
- On the spike: `converge.py Engine/src/engine.c` ends `Engine/src/engine.c: 53 not allowed, 32
  allowed`; `cmake -B build -S .` exit 0 in 0 s (configured before; 29 s with the build on
  `c5aba2c`), `cmake --build build -j8` exit 0 in 3 s; `tools/trace/status.py --check`,
  `tools/frame/status.py --check`, `converge.py --check` (`the counts ... hold`) and `--self-test`
  (`converge.py: self-test passed`) exit 0; `layers.py` `layers: no finding in 118 files`;
  `licences.py` `licences: no finding in 404 files`; `style.py --check c5aba2c`
  `style: not worse than` and the hash of its base; `tools/backlog/check.py`
  `12 milestones, 191 issues, 0 errors`; each exit 0 in under 3 s. `baseline.py --check c5aba2c`:
  exit 1, `Engine/src/engine.c: warnings 261 -> 271`, `baseline: worse than c5aba2c`. Without the
  two rows of step 20 `style.py --check c5aba2c` exits 1 with `Engine/src/engine.c type 1211 was
  1206` and `Engine/src/engine.h type 314 was 311`.
- `covered.py c5aba2c HEAD`: exit 0 in 278 s, 129 plays `identical`. The `--reached` run above:
  exit 0 in 289 s.
- Clang (`cmake -B build-clang -S . -DCMAKE_C_COMPILER=clang`): build exit 0 in 26 s; `ctest -L
  "unit|retail|replay|own" -j8 --no-tests=error` exit 8 in 140 s,
  `99% tests passed, 1 tests failed out of 187`, `regen_test` alone. `-funsigned-char`
  (`build-uchar`): build exit 0 in 28 s; the same labels exit 8, the same line, `regen_test`
  alone. No `build-mingw`: its tests run under Wine; the author and the review make it.
- The traces: `ctest` of the six labels with `DN3D_KEEP_TRACES` on `c5aba2c` and on the spike, 129
  files each, `diff -r` exit 0 with no output. Both directories were deleted.

**Measured by the coordinator**, 2026-12-27, `LC_ALL=C`, `nice -n 19`, GCC 16.2.1, the game files,
`TMPDIR` a plain path, a load average of 6 to 13. The trial is the agent's spike put on a commit by
`git cherry-pick`: first on `c5aba2c`, then on `36d1981` with the row of step 20 at 1210. Local
commits, never pushed.

- On `c5aba2c`: the acceptance command exits 1 in 0 s at its `grep`, which prints 14 lines; on the
  trial there it exits 0 in 194 s, `converge.py: the counts of tools/check/converge.json hold`,
  `100% tests passed out of 194`.
- On `36d1981`: the command exits 1 in 0 s, the same 14 lines, the last
  `Engine/src/engine.c setsprite e34a553e1e238e85`; `converge.py Engine/src/engine.c` ends
  `Engine/src/engine.c: 67 not allowed, 24 allowed` and prints the 18 hashes of the table, each
  under its unit. On the trial there: exit 0 in 170 s, the count line,
  `100% tests passed out of 194`, the tree clean and `TMPDIR` empty after it;
  `converge.py Engine/src/engine.c` ends `Engine/src/engine.c: 53 not allowed, 32 allowed`. The
  command ran while the row of step 20 still said 1211, in a file the command does not read.
- `git diff -U0 36d1981` of the trial changes `E/engine.c` at 3454, 3473, 4397, 5826, 5843, 6221,
  6568, 6699, 6790, 6792, 7222, 7224-7225, 7232, 7379 and 7726, and `E/engine.h` at 47, 85 and 94:
  the lines of steps 1 to 16. Five files, 30 insertions, 21 deletions.
- `style.py --print` on `36d1981`: `Engine/src/engine.c type 1205`, `Engine/src/engine.h type 311`;
  on the trial 1210 and 314. `style.py --check 36d1981` on the trial: exit 0,
  `style: not worse than` and the hash. With `tools/check/style-allow.txt` as `36d1981` has it: exit
  1, `Engine/src/engine.c type 1210 was 1206`, `Engine/src/engine.h type 314 was 311`.
- `baseline.py --check 36d1981` on the trial: exit 1, `Engine/src/engine.c: warnings 261 -> 271`,
  `baseline: worse than 36d1981`, and no other line.
- Three breaks of the list below again, on the trial of `c5aba2c`, judged by the same part of the
  command, between two controls that exit 0: the allowlist line of `clipinsideboxline` out, exit 1,
  `Engine/src/engine.c clipinsideboxline 134fe63854e6fa8e`; `void` back on `dragpoint`, exit 1,
  `Engine/src/engine.c dragpoint d6e7a435680b3dd8`; 54 committed, exit 1,
  `Engine/src/engine.c: 53 not allowed, committed 54`.
- `regen_test`: its case `frames` holds the path of a run against the name `mktemp -d` printed
  (`tools/oracle/regen_test.sh:543`). `sh tools/oracle/regen_test.sh` alone on `c5aba2c`: with
  `TMPDIR` a plain absolute path, exit 0 in 44 s and ten lines `ok`; with a `/` at its end, the
  same; with `DIR/a/../b`, exit 1 and `FAIL frames: run of E1L1: ...`, as the agent saw. Give
  `TMPDIR` an absolute path with no `..`. The test is M5-24's.
- Not run by the coordinator: `covered.py`, the kept traces, the Clang and `-funsigned-char` builds,
  `build-mingw`, and the breaks other than the three.

**Tested by the acceptance command**, each break alone on the spike by the drafting agent, judged
by the command's part from `converge.py Engine/src/engine.c >/dev/null` to `converge.py --check`
run alone (the build and tests are not run for a break the part already fails), with its exit
status and last line; a control before the first and after the last exits 0 with
`converge.py: the counts of tools/check/converge.json hold`:

- The allowlist line of `clipinsideboxline` taken out: exit 1,
  `Engine/src/engine.c clipinsideboxline 134fe63854e6fa8e`.
- Its reason `type` made `style`: exit 2, `converge.py:`, the whole path of
  `tools/check/allowlist/engine.c.txt`, then
  `:25: expected: hash, one of type, pointer, bug, platform, version, citation`.
- `static` back on `clipinsideboxline`: exit 1,
  `Engine/src/engine.c clipinsideboxline f6ff735a45d7b844`.
- `void` back on `dragpoint` in `E/engine.c`: exit 1, `Engine/src/engine.c dragpoint
  d6e7a435680b3dd8`; in `E/engine.h:94` alone: `cmake --build build -j8` exit 2,
  `Engine/src/engine.c:6699:5: error: conflicting types for 'dragpoint'`.
- `(void)` for `()` in `initksqrt`; `static int` back on `raytrace`; `t` taken out of `raytrace`;
  `y1=0, z1=0` alone put back in `hitscan` (with `z2` kept); `spritetype *spr;` taken out of
  `pushmove`: each exit 1, `Engine/src/engine.c: 54 not allowed, committed 53`.
- `bad, j` taken out of `setsprite`: exit 1, `Engine/src/engine.c setsprite e34a553e1e238e85`.
- `bad` taken out of `getzrange`: exit 1, `Engine/src/engine.c getzrange 8fbccd0efa323856`.
- Line 6221 of `36d1981` put back: exit 1, `Engine/src/engine.c hitscan ee384b8e2198f764`.
- `z2` taken out of `neartag`: exit 1, `Engine/src/engine.c neartag 1bdea635effed50b`.
- `dasprclipmask = (cliptype>>16);` commented out again: exit 1,
  `Engine/src/engine.c pushmove 5e7fcc6f65b4474c`.
- The committed count, 54 for 53: exit 1, `Engine/src/engine.c: 53 not allowed, committed 54`.

**Not tested by it.** The prototype of `initspritelists` written `int initspritelists();` in
`E/engine.h:47`: the part exits 0 and the build passes (tried); a header is not a compared file.
The words of the eight allowlist lines after the reason, their order, and the rows of
`style-allow.txt` (`style.py --check BASE` judges the counts of the rows, not their words): read
in the diff. The warnings: `baseline.py` counts them, outside the command. The tests of the
command show that the tree plays as before; no test tells this change from its base, and no break
of the `ctest` part was tried.

**Not here.**

- `alignflorslope` (ce1a71e600e152f5), `getzrange` (f72bd8cef4e92d77), `getzsofslope`
  (ad5210e239d301a9), `keepaway` (8215a6df8654f6f8): their source has `return;`, so `int` does not
  compile. They wait for the owner ("For the owner"). With `static` taken off `keepaway` alone
  its hash would be a38afb3159e26bb2 (`void keepaway` against `keepaway`), tried and undone.
- M3-39: `updatesector` (f6daf133241a7ad6) has the same `return;` (`REF:7806`, `7819`, `7830`):
  `int updatesector(` does not compile either, and its stub's "an allowed `type` hunk with a new
  hash, as in M3-38" holds only if the owner allows `void`. Its prototype is
  `E/engine.h:45`. Nothing here changes a line M3-39 names. Count after both, by the stub's
  numbers: 53 to 42, or 41 with that line allowed; not measured.
- M3-40: the `tiles[]` hunks of `getzrange`, `hitscan` and `neartag` are lines of their own; the
  declarations this issue changes are not among them. M3-41: `loadtables` f1b5875ee8cf21c1 is the
  body (`E/engine.c:3483-3489`), a hunk apart from the definition line 8f4c6a35bb383d28.
- The block comment of `REF:7694-7726` and every other comment of the source.
- The changed prototypes: `dragpoint`, `rotatepoint` and `initspritelists` now return `int` to the
  callers of `G/actors.c` and `E/engine.c`; each call stays a statement. A later caller that read
  the value of one of the five functions without `return` would read an undefined value (C17
  6.9.1 paragraph 12).

**Decided by the coordinator**, 2026-12-27, on the drafting agent's questions:

- The four functions with `return;` stay `void` and not allowed here, and the count is 53. Whether
  such a line may be allowed is not the coordinator's to say ("For the owner").
- `static` goes from `clipinsideboxline`, `initksqrt`, `loadtables` and `raytrace`. AGENTS.md
  section 5 asks for the source's text before section 8 asks for `static`; `tloadtile` (M3-18) and
  `adduserquote` (M3-19) are merged that way. This text is the asking section 8 wants.
- `int`, not `int32_t`, for the five that were `void`: the spelling of the 24 lines of M3-20.
- `()` in the three definitions, as the source has it and as the tree has `int krand()`
  (`E/engine.c:7707`) beside `int krand(void);` (`E/engine.h:115`). The prototype of
  `initspritelists` keeps `(void)`: a header is no compared file.
- The eight allowlist lines come after the 24, in the order of the table; the row of `E/engine.h`
  comes after the rows of `E/engine.c` in `tools/check/style-allow.txt`.
- The command pins the 22 hashes and no count, as M3-20's does: M3-39 to M3-41 commit counts of
  their own and keep it passing.
- The warnings of `E/engine.c` rise from 261 to 271 on lines this issue makes the source's:
  AGENTS.md section 6 allows that when the issue names the file and both counts, which "The
  warnings" does.

**For the owner.** Five definition lines of `E/engine.c` cannot take the source's text under C17:
`alignflorslope`, `getzrange`, `getzsofslope`, `keepaway` and `updatesector` (M3-39). The source
leaves their return type to implicit int and leaves them with `return;`; C17 6.8.6.4 refuses that in
a function returning `int`, and GCC and Clang stop. The tree has them `void`. None of the five
reasons of AGENTS.md section 5 names this. May such a line be allowed as `type`, with words such as
"void for the implicit int of the source, whose return; C17 6.8.6.4 refuses in a function returning
int"? Until then the five stay not allowed and `E/engine.c` cannot reach 0. The coordinator's
proposal: yes; it is the type C17 needs for the source's own statements, and no caller reads a
value.

Started on the `master` that first holds this paragraph, 2026-12-27; its files outside `docs/` are
those of `36d1981`.

**Seen by its review** (pull request 292 on the head `1e13f1e`, accepted and merged as `d7fefc1`),
2026-12-28: nothing against the change. The command by the coordinator on `master` at `d7fefc1`:
exit 0 in 179 seconds, `converge.py: the counts of tools/check/converge.json hold` and
`100% tests passed out of 194`, `Engine/src/engine.c: 53 not allowed, 32 allowed`, the tree clean
and `TMPDIR` empty after it.

- "The build itself (`-std=c17 -Wpedantic`, no `-Wall`) prints none of them" holds for GCC. The
  build of `build-clang` prints for `E/engine.c`, with the build's own flags, the five
  `-Wreturn-type` (3470, 3499, 5872, 6739, 7389) and the three `-Wstrict-prototypes` (3454, 3473,
  5843): 23 warnings for the file on the base, 31 on the head. `baseline.py` counts with GCC and
  sees none of them; no checker counts Clang's.
- "None of the `REF` lines lies inside an `#if`" holds for the 17 lines of the 14 hunks. Of the
  `return;` lines cited for the four functions that stay `void`, `REF:11190` lies in the branch
  `#if (LIBVER_BUILDREV < 19960427L)`, which the 1.5 build leaves out; the `return;` of
  `alignflorslope` in the 1.5 build is `REF:11204`, in its `#else`, and `REF:11139` lies in an
  `#else` of the same test.
- `tools/tracespike/port-evalorder.patch` has `void dragpoint(...)` of `E/engine.h:94` as a context
  line and no longer applies. No tool or test applies it, and `port-trace.patch`, which it is
  applied after, applied on neither tree: the harness is the throwaway one of AGENTS.md section 5,
  and no issue keeps its patches applying.
- The row of `Engine/src/engine.h` in `tools/check/style-allow.txt` allows 314 type names and its
  words name three: the other 311 had no row on the base.

## M3-39 inside, updatesector and cansee as the 1996 text

- Kind: fix
- Depends: M3-38
- Traces: unchanged: a local and a parameter take the source's names, four pairs of braces go, and in `cansee` two tests give the result of the tree's tests on every value that reaches them (`bot > 0`, ensured by the line before); 129 traces of the port identical before and after on a spike
- Acceptance: `sh -c 'sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py Engine/src/engine.c >/dev/null && ! python3 -B tools/check/converge.py Engine/src/engine.c | grep -E "81db25b6641a2702|518793ea01fafc6b|36d150a1340c6000|ee8186f4bc9ed521|f6daf133241a7ad6|6bf15880addd5b54|bfe9257c8bb055e4|784618b25c85d686|c49e11019dcef194|a249f280dc643fb7|00545b99a937196c" && python3 -B tools/check/converge.py --check && cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: 12 of the 53 hunks of `Engine/src/engine.c` that M3-38 leaves not allowed go from the
tool's list. Eleven go with nothing in their place: in `inside` the local the tree calls
`wallCrossed` and the braces of an `if` and `else`; in `updatesector` the parameter the tree calls
`lastKnownSector` in the body and the braces of a `return` and a `for`; in `cansee` two tests
written as a later engine writes them. The twelfth, the definition line of `updatesector`, takes
the source's parameter name and stays not allowed with a new hash: its source holds `return;`, so
the line stays `void` (M3-38, "For the owner"). The count falls from 53 to 42.

This issue is for the author who has read AGENTS.md and this text and nothing else. A drafting agent
measured on 2026-12-28 on `cc5638a`, a local commit, never pushed, that held the change of M3-38
before its merge. `d7fefc1`, the `master` that holds M3-38 (pull request 292), has the same files
outside `docs/`: `git diff cc5638a d7fefc1` names files of `docs/` alone (coordinator). The
coordinator ran the change again on `cc5638a` ("Measured by the coordinator"). `E/` is
`Engine/src/`, `REF` is `build/refs/recon-build/ENGINE.C` after `sh tools/check/fetch_refs.sh`. Line
numbers are those of `d7fefc1`, by `grep -n`; the change takes four lines out of `inside` and four
out of `updatesector`, so a line of `E/engine.c` after 4568 is 4 less after the change, after 7344 6
less, after 7373 8 less.

**What the tree has**, by the drafting agent.
`python3 -B tools/check/converge.py Engine/src/engine.c` exits 0 and ends
`Engine/src/engine.c: 53 not allowed, 32 allowed`, and prints each of the 12 hashes of the table
under its unit (00545b99a937196c twice). `converge.py` predefines `LIBVER_BUILDREV` 19961112
(`tools/check/converge.py:27-33`): in `inside` it compares the `#else` branches of `REF:4582-4588`,
`4601-4613` and `4617-4623` (`unsigned long cnt;` at 4587, 4612, `return(cnt>>31);` at 4622), and
in `cansee` the first branch of `#if (LIBVER_BUILDREV < 19970602L)` (`REF:6742-6748`), 6743-6744.
`updatesector` (`REF:7801-7834`) holds no directive.

| Unit | Hash | `E/engine.c` | The tree has | `REF` | Outcome |
|---|---|---|---|---|---|
| inside | 81db25b6641a2702 | 4533 | `uint32_t  wallCrossed;` | 4587 `unsigned long cnt;` | goes: `cnt` |
| inside | 518793ea01fafc6b | 4538 | `wallCrossed = 0;` | 4592 | goes: `cnt` |
| inside | 36d150a1340c6000 | 4555-4568 | `if` and `else` each with braces (4556, 4560, 4562, 4568) about `wallCrossed ^= ...` (4559, 4567) | 4612, one line, no braces | goes: `cnt`, braces out |
| inside | ee8186f4bc9ed521 | 4578 | `return(wallCrossed>>31);` | 4622 | goes: `cnt` |
| updatesector | f6daf133241a7ad6 | 7334 | `void updatesector(int32_t x, int32_t y, short *lastKnownSector)` | 7801, `return;` at 7806, 7819, 7830 | becomes 9a06489936d93b2e, stays: `void` against implicit int |
| updatesector | 6bf15880addd5b54 | 7340-7350 | `lastKnownSector` at 7340, 7347, 7349, 7350; braces 7341, 7344 about `return;` | 7806-7811 | goes |
| updatesector | bfe9257c8bb055e4 | 7357 | `*lastKnownSector = i;` | 7818 | goes |
| updatesector | 784618b25c85d686 | 7366-7370 | braces 7367 (and 7373) about the `if` of the `for`; `*lastKnownSector = i;` at 7370 | 7826-7829 | goes |
| updatesector | c49e11019dcef194 | none | the source's `*sectnum = -1;`, printed as deleted | 7833 | goes |
| updatesector | a249f280dc643fb7 | 7373-7376 | `*lastKnownSector = -1;` (7375) and a `}`, printed as added | 7833-7834 | goes |
| cansee | 00545b99a937196c | 6104 | `if ((uint32_t)t >= (uint32_t)bot)` | 6743, the test of the earlier engine (under `cansee` below) | goes |
| cansee | 00545b99a937196c | 6107 | `if ((uint32_t)t >= (uint32_t)bot)` | 6744, the same test | goes |

The last two hunks of `updatesector` are one difference: the tool lines up the `}` of 7373 with
the source's closing brace, prints the source's `*sectnum = -1;` as a deletion
(c49e11019dcef194) and the tree's 7375 with the function's last `}` as an insertion
(a249f280dc643fb7). The tool prints no other hunk of the three functions: no token differs beyond
these (the definition lines of `inside` and `cansee` are allowed `type` hunks of M3-20,
f53c87e8f4f01f7b and 62f045d76d5e5625).


**`inside`** (`E/engine.c:4529-4579`, `REF:4578-4624`), by the drafting agent. The local is named
on 4533, 4538, 4559, 4567 and 4578 and nowhere else (`grep -n wallCrossed` over `E/`, `G/` and
`Platform/`: those five lines). The function has no other local, parameter or macro named `cnt`
(locals `wal`, `i`, `x1`, `y1`, `x2`, `y2`; parameters `x`, `y`, `sectnum`; `grep -rn` of
`#define cnt` over the three directories: none). `uint32_t` is what `converge.py` writes `u32` for
`unsigned long` too, so the declaration's type stays. The comments of the function stay where they
are; one block lies after the `if` and one after the `else`, before the statement, which C allows.

**`updatesector`** (`E/engine.c:7334-7376`, `REF:7801-7834`), by the drafting agent. The parameter
is named on 7334, 7340, 7347, 7349, 7350, 7357, 7370 and 7375, and in the comment above the
function at 7324 (`grep -n lastKnownSector`: those nine lines, all in `E/engine.c`). The prototype
`E/engine.h:45` is `void updatesector(int32_t x, int32_t y, int16_t *sectnum);` already: it does
not change. The callers: 44 calls in `E/engine.c` (5), `G/actors.c`, `G/game.c`, `G/gamedef.c`,
`G/player.c`, `G/premap.c` and `G/sector.c` (`grep -rn "updatesector *("` over `E/` and
`G/`: 46 lines, less the definition and the prototype), each a statement passing a `short *`; none
changes, and the change touches no file but `E/engine.c` and two files of `tools/check/`.
`REF:7806` `if (inside(x,y,*sectnum) == 1) return;` and `REF:7819`, `7830` `return;` in a function
of implicit int: under C17 6.8.6.4 paragraph 1 the line cannot become `int` (M3-38, "Not here"),
and it stays `void`. After the rename the tool prints for it
`Engine/src/engine.c updatesector 9a06489936d93b2e`, with
`- updatesector ( i32 x , i32 y , i16 * sectnum ) {` against
`+ void updatesector ( i32 x , i32 y , i16 * sectnum ) {`.

**`cansee`** (`E/engine.c:6070-6136`, `REF:6720-6790`), by the drafting agent. The source has
both texts: `REF:6743-6744` `if ((t < 0) || (t >= bot)) continue;` under
`#if (LIBVER_BUILDREV < 19970602L)`, and `REF:6746-6747`
`if ((unsigned)t >= (unsigned)bot) continue;` under its `#else`. The tree's 6104 and 6107 are
the `#else` text with `uint32_t`; no comment of the tree speaks of it (no comment lies in the
function). `t` and `bot` are `long` in
the source (`REF:6725`, 32 bits under Watcom) and `int32_t` in the tree (6076). Each test follows
`if (bot <= 0) continue;` (`REF:6741`; the tree's 6100-6101) with no store to `bot` between, so
`bot` lies in 1 to 2^31-1 where they run.

The argument. With `bot` in 1 to 2^31-1, a `t` below 0 converts to a `uint32_t` of 2^31 or more,
above `bot`, so both tests are true; a `t` of 0 or more converts to itself, and both tests are
`t >= bot`. `t` is a 32-bit two's-complement value (`int32_t`, the build's `-fwrapv`), and the
tests change no value: what follows reads the same `t` and `bot`. A script of the drafting agent
held the two tests on 424847 pairs (the edges of both ranges and random values): no difference.
That is no proof; the two sentences are.

**The change.** `Engine/src/engine.c`, `tools/check/style-allow.txt`, `tools/check/converge.json`.
No other file. Each line is given as `cc5638a` has it, then as it becomes, word for word.

1. `E/engine.c:4533` `    uint32_t  wallCrossed;` becomes `    uint32_t  cnt;`.
2. `E/engine.c:4538` `    wallCrossed = 0;` becomes `    cnt = 0;`.
3. `E/engine.c:4556`, `4560`, `4562` and `4568`, each `            {` or `            }`, go.
4. `E/engine.c:4559` `                wallCrossed ^= x1;` becomes `                cnt ^= x1;`;
   `4567` `                wallCrossed ^= (x1*y2-x2*y1)^y2;` becomes
   `                cnt ^= (x1*y2-x2*y1)^y2;`. The comments of 4554, 4557-4558 and 4563-4566 stay.
5. `E/engine.c:4578` `    return(wallCrossed>>31);` becomes `    return(cnt>>31);`.
6. `E/engine.c:6104` and `6107`, each `            if ((uint32_t)t >= (uint32_t)bot)`, become
   `            if ((t < 0) || (t >= bot))`. The `continue;` lines 6105 and 6108 stay.
7. `E/engine.c:7324`, in the comment above `updatesector`: the word `lastKnownSector` at its start
   becomes `sectnum`; the rest of the line stays. The comment names the parameter,
   and its lines 7326-7328 call it `sectnum` already.
8. `E/engine.c:7334` becomes `void updatesector(int32_t x, int32_t y, short *sectnum)`.
9. `E/engine.c:7340` becomes `    if (inside(x,y,*sectnum) == 1)`; `7341` `    {` and `7344` `    }`
   go; the comment 7342 and `7343` `        return;` stay.
10. `E/engine.c:7347` becomes `    if ((*sectnum >= 0) && (*sectnum < numsectors))`; `7349`
    `        wal = &wall[sector[*sectnum].wallptr];`; `7350`
    `        j = sector[*sectnum].wallnum;`; `7357` `                    *sectnum = i;`.
11. `E/engine.c:7367` `    {` and `7373` `    }` go; the `if` block 7368-7372 keeps its indent.
    `7370` becomes `            *sectnum = i;`.
12. `E/engine.c:7375` becomes `    *sectnum = -1;`.
13. `E/engine.h`: nothing. Its line 45 has the source's name.
14. `tools/check/converge.json`: what `python3 -B tools/check/converge.py --count` writes,
    `"Engine/src/engine.c": 42`; no other count moves.
15. `tools/check/style-allow.txt`. `style.py --print` counts for `E/engine.c` `brace 1025` and
    `type 1210` on `cc5638a`, `brace 1029` and `type 1206` after the change: four statements
    without braces come (the `if` and the `else` of `REF:4612`, the `if` of 7806, the `for` of
    7826), and four `uint32_t` go with the casts of `cansee`. The file has no `brace` row, so
    `style.py --check cc5638a` exits 1 with `Engine/src/engine.c brace 1029 was 1025`. The first
    row becomes the first below; the second comes after the row `Engine/src/engine.c column 296`,
    word for word:

    | Row of `tools/check/style-allow.txt` |
    |---|
    | `Engine/src/engine.c type 1206 casts of the strict build, and the return type int of build/refs/recon-build/ENGINE.C:3103, 4652, 6506, 7221 and 7836, which the source leaves to implicit int` |
    | `Engine/src/engine.c brace 1029 one-line if, else and for of build/refs/recon-build/ENGINE.C:4612, 7806 and 7826` |

**The warnings.** `python3 -B tools/check/baseline.py --print`, by the drafting agent: 271 for
`Engine/src/engine.c` on `cc5638a` and on the spike, the long functions of the file 32 and 32,
the totals 1964 and 122 on the spike. By kind, the compiler's lines as `baseline.py` takes them
(249 in the file and 22 in `E/platform.h` and `E/fixedPoint_math.h`): the same messages in both
commits, line numbers aside (a sorted list without them, `diff` exit 0). The lines of the three
functions keep theirs: three `-Wsign-conversion` in `inside` (the two `cnt ^=` and the `return`,
as with `wallCrossed`) and the `-Wconversion` of 6129 and of the two `*sectnum = i;`. The two
tests of `cansee` bring none. `baseline.py --check cc5638a` on the spike: exit 0,
`baseline: not worse than cc5638a`.

**The proof** (AGENTS.md section 5, a fix toward vanilla). No corpus line diverges before the
change: a name, braces and a test with the same result change no value any play reads. The pull
request shows, for each of the 12 hunks, the `REF` line beside the tree's line after the change,
the argument of `cansee` above, and the runs below.

- `python3 -B tools/check/covered.py BASE HEAD`: exits 0 with no `FILE:LINE` printed. `--reached`
  on the changed lines of the spike (129 plays, each `identical`; the line numbers of the spike):
  4538 41583109, 4558 8715182, 4564 767594, 4574 41583109 (`inside`); 6100 21066887, 6103 4185182
  (`cansee`); 7330 1835039, 7336 1835039, 7341 281077, 7343 279354,
  7344 279354, 7351 24914, 7363 246484, 7367 9679 (`updatesector`). The declaration 4533 and the
  comment 7320 are no lines gcov counts.
- The traces of the port on BASE and on HEAD, kept by `DN3D_KEEP_TRACES=DIR` in the environment
  of the `ctest` run, then `diff -r` of the two directories: nothing.

**Measured by the drafting agent**, 2026-12-28, `LC_ALL=C`, `nice -n 19`, GCC 16.2.1, the game
files, `TMPDIR` a plain absolute path under the agent's directory, other agents building and
playing (load average 7 to 11). The spike is the local commit `1a6aa4b` on `cc5638a`, never
pushed: the change above, three files, 19 insertions, 26 deletions.

- The acceptance command on `cc5638a`: exit 1 in 0 s at its `grep`, which prints 12 lines, the
  last `Engine/src/engine.c updatesector a249f280dc643fb7`. On the spike: exit 0 in 191 s,
  `converge.py: the counts of tools/check/converge.json hold`, `100% tests passed out of 194`.
- On `cc5638a` the build and the six labels: `ctest` exit 0 in 198 s,
  `100% tests passed out of 194`.
- On the spike: `converge.py Engine/src/engine.c` exit 0,
  `Engine/src/engine.c: 42 not allowed, 32 allowed`; the 42 hashes are the 53 of `cc5638a`
  without the 12 and with 9a06489936d93b2e (sorted lists, `diff`). `converge.py --check`,
  `--self-test` (`converge.py: self-test passed`), `layers.py`
  (`layers: no finding in 118 files`), `licences.py`
  (`licences: no finding in 404 files`), `tools/backlog/check.py`, `tools/trace/status.py --check`,
  `tools/frame/status.py --check` and `style.py --check cc5638a` (`style: not worse than` and the
  hash of its base): each exit 0 in under 2 s. `baseline.py --print` and `--check cc5638a`: exit
  0 in 2 s each.
- `covered.py cc5638a HEAD`: exit 0 in 313 s, 129 plays `identical`. The `--reached` run above:
  exit 0 in 273 s.
- Clang 23 (`cmake -B build-clang -S . -DCMAKE_C_COMPILER=clang`): configure exit 0 in 25 s,
  build exit 0 in 4 s; `ctest -L "unit|retail|replay|own" -j8 --no-tests=error` exit 0 in 143 s,
  `100% tests passed out of 187`. `-funsigned-char` (`build-uchar`): configure exit 0 in 21 s,
  build exit 0 in 8 s, the same labels exit 0 in 200 s, the same line. No `build-mingw`: its
  tests run under Wine; the author and the review make it.
- The traces: `ctest` of the six labels with `DN3D_KEEP_TRACES` on `cc5638a` and on the spike, 129
  files each, `diff -r` exit 0 with no output. Both directories were deleted.

**Measured by the coordinator**, 2026-12-28, GCC 16.2.1, the game files, `LC_ALL=C`, `nice -n 19`,
`TMPDIR` a plain path, three agents building and playing beside, on `cc5638a` and on the drafting
agent's change put on it as a patch, three files.

- The command on `cc5638a`: exit 1 in 6 s, the fetch of the sources included, at its `grep`, which
  prints the 12 lines of the table; `converge.py Engine/src/engine.c` ends
  `Engine/src/engine.c: 53 not allowed, 32 allowed`.
- With the change: `git diff --numstat` gives `Engine/src/engine.c` 16 and 24,
  `tools/check/converge.json` 1 and 1, `tools/check/style-allow.txt` 2 and 1.
  `converge.py Engine/src/engine.c` ends `Engine/src/engine.c: 42 not allowed, 32 allowed` and
  prints `Engine/src/engine.c updatesector 9a06489936d93b2e` over the two lines given under
  `updatesector`. The command: exit 0 in 223 s,
  `converge.py: the counts of tools/check/converge.json hold`, `100% tests passed out of 194`;
  `TMPDIR` empty after it.
- `style.py --check cc5638a`: exit 0, `style: not worse than` and the hash; `style.py --print` gives
  `Engine/src/engine.c brace 1029` and `Engine/src/engine.c type 1206`, and 32 long functions for
  the file. `baseline.py --check cc5638a`: exit 0, `baseline: not worse than cc5638a`;
  `baseline.py --print` gives `Engine/src/engine.c warnings 271`.
- The drafting agent's logs, read: the lines of its breaks and of its two controls, the 14 counts of
  `--reached` and the 129 plays `identical` of `covered.py` are as this text gives them.
- Not run by the coordinator: `covered.py`, the kept traces, the breaks, `build-clang`,
  `build-uchar`, `build-mingw`.

**Tested by the acceptance command**, each break alone on the spike by the drafting agent, judged
by the command's part from `converge.py Engine/src/engine.c >/dev/null` to `converge.py --check`
run alone (the build and tests are not run for a break the part already fails), with its exit
status and last line; a control before the first and after the last exits 0 with
`converge.py: the counts of tools/check/converge.json hold`:

- `wallCrossed` back on the five lines of `inside`: exit 1, three lines, the last
  `Engine/src/engine.c inside ee8186f4bc9ed521` (with 81db25b6641a2702 and 518793ea01fafc6b).
- The four braces back in `inside`: exit 1, `Engine/src/engine.c: 43 not allowed, committed 42`.
- `lastKnownSector` back on the definition line alone: exit 1,
  `Engine/src/engine.c updatesector f6daf133241a7ad6` (the build would stop; the part judges it).
- `lastKnownSector` back on the definition line and the seven lines of the body: exit 1, three
  lines, `Engine/src/engine.c updatesector f6daf133241a7ad6` then
  `Engine/src/engine.c updatesector bfe9257c8bb055e4` twice.
- The braces back about `return;` in `updatesector`: exit 1,
  `Engine/src/engine.c: 43 not allowed, committed 42`.
- The braces back about the `if` of the `for`: exit 1,
  `Engine/src/engine.c: 44 not allowed, committed 42`.
- The first test of `cansee` back to `(uint32_t)t >= (uint32_t)bot`: exit 1,
  `Engine/src/engine.c cansee 00545b99a937196c`; the second alone: the same line.
- The committed count, 43 for 42: exit 1, `Engine/src/engine.c: 42 not allowed, committed 43`.

**Not tested by it.** The prototype `E/engine.h:45` with `lastKnownSector` for `sectnum`: the part
exits 0 (tried); a header is no compared file. The comment of 7324 and every other comment: read
in the diff. The two rows of `style-allow.txt`: `style.py --check BASE` judges them, outside the
command (without the `brace` row it exits 1, tried). The warnings: `baseline.py`, outside the
command. The tests of the command show that the tree plays as before; no test tells this change
from its base, and no break of the `ctest` part was tried.

**Not here.**

- The definition line of `updatesector`, 9a06489936d93b2e after this change: it stays `void` and
  not allowed until the owner answers M3-38's "For the owner". If the owner allows such lines, its
  line of `tools/check/allowlist/engine.c.txt` would be the one below, word for word; with it
  `converge.py Engine/src/engine.c` ends `Engine/src/engine.c: 41 not allowed, 33 allowed`
  (tried on the spike and undone; `--check` then needs `--count`). Not added here.

  | Line of `tools/check/allowlist/engine.c.txt`, not added |
  |---|
  | `9a06489936d93b2e type build/refs/recon-build/ENGINE.C:7801: void for the implicit int of the source, whose return; C17 6.8.6.4 refuses in a function returning int` |

- M3-40: the tile arrays; none of the three functions names `tiles[` (tree) or a tile array (`REF`).
  M3-41: `loadboard` and `loadtables`, above every line this issue changes. Their stubs cite no
  line of `E/engine.c` below 4556: only the line numbers of a reader of `cc5638a` move. Neither
  touches a hash the command pins, and each commits a lower count with `--count`, which keeps
  `--check` passing.
- The comments of the three functions, which are not the source's: a comment is no token
  `converge.py` compares.

**Decided by the coordinator**, 2026-12-28; the owner may overturn each:

- The comments of `inside` and `updatesector` stay where they stand, between an `if` or `else` and
  its statement: a comment is no token the tool compares, and moving one is no part of this change.
- The comment at `E/engine.c:7324` takes `sectnum` for `lastKnownSector`: it names the parameter,
  which has that name no more.
- The row `Engine/src/engine.c type` falls from 1210 to 1206 with the count: a row is a ceiling, and
  it allows what the file has and no more.
- The new `brace` row comes after `Engine/src/engine.c column 296` and cites the line where each
  statement opens (`REF:4612` holds the `if` and the `else`).
- The command pins the ten hashes of the eleven hunks that go and f6daf133241a7ad6, and no count, as
  M3-20's and M3-38's do; it does not pin 9a06489936d93b2e, which the owner may allow later.

**For the owner**, the question of M3-38: may the `void` definition line of `updatesector`
(9a06489936d93b2e after this change) be allowed as `type`, with the line "Not here" gives? Until
then it stays not allowed and the count is 42.

Started on the `master` that first holds this paragraph, 2026-12-28; its files outside `docs/` are
those of `d7fefc1`.

**Seen by its review** (pull request 295 on the head `24ea44b`, accepted and merged as `fa5a344`),
2026-12-28: nothing against the change. The command by the coordinator on `master` at `fa5a344`:
exit 0 in 172 s, `converge.py: the counts of tools/check/converge.json hold`,
`100% tests passed out of 194`, the tree clean after it; `converge.py Engine/src/engine.c` ends
`Engine/src/engine.c: 42 not allowed, 32 allowed`.

- A script of the review applied steps 1 to 12 to the base's `Engine/src/engine.c`, each line by its
  number and this text's words: byte for byte the head's. `converge.py --count` on the head changes
  nothing; lines 1 and 3 of `tools/check/style-allow.txt` are the two rows of this text.
- The pairs of unit and hash on the head are the base's less the 12, plus
  `Engine/src/engine.c updatesector 9a06489936d93b2e`; the 32 allowed hashes are the same on both.
- The three claims of the Traces line, read on the head: `cnt` and `sectnum` stand on changed lines
  alone and no macro defines them; each `if`, `else` and `for` that lost its braces governs the one
  statement the braces held; `bot` is stored once, before `if (bot <= 0) continue;`, and `t` and
  `bot` are `int32_t`.
- Nine breaks and no survivor, each with the lines this text gives; the braces of step 11 again by
  hand through the whole command: exit 1 in 1 s,
  `Engine/src/engine.c: 44 not allowed, committed 42`.
- 129 traces kept on the base, on the head and in `merged`: the same bytes. `covered.py` with the
  base and the head: exit 0 in 336 s, no line named.
- In `merged` (the head on `ec2a072`, which holds pull request 294) the command passes.
- Notes on this text. "Not tested by it" says `style.py --check BASE` judges the two rows: it holds
  the `brace` row; the count of the `type` row fell, the tool asks for no row there, and `type 1205`
  for 1206 still passes: that row is held against `style.py --print`. The `brace` row says "one-line
  if, else and for": the `for` of `REF:7826` runs to 7831, and the words hold as "without braces".
  Clang with the flags of `build-clang` gives 43 warnings for `Engine/src/engine.c` on the base and
  on the head, the same messages; no checker counts them.


## M3-40 The engine's tile arrays under the source's names

- Kind: fix
- Depends: M3-39
- Traces: unchanged: the five arrays hold what the five fields held, at the same indexes, with the same types; 129 traces of the port identical before and after on a spike
- Acceptance: `sh -c 'sh tools/check/fetch_refs.sh && ! grep -rlE "tiles\[|tile_t" Engine/src Game/src Platform && python3 -B tools/check/converge.py Game/src/actors.c Game/src/gamedef.c Game/src/player.c Game/src/premap.c Game/src/game.c Engine/src/engine.c >/dev/null && ! python3 -B tools/check/converge.py Game/src/actors.c Game/src/gamedef.c Game/src/player.c Game/src/premap.c Game/src/game.c Engine/src/engine.c | grep -E "2e1dd8a84e1b0a51|9a24f4140af107d7|e04d764ca97f96af|f3ea5188eb8d8fef|c725b9d3a2793f22|a84ac1ef6ffae102|a022a6ef1ae89691|aebd22ba22ff5af9|4d2cf0f91f5298bc|4da9dcddd0eefac4|a44f996be240cd2f" && python3 -B tools/check/converge.py --check && cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: the tree's one array of structs `tiles[]` becomes the five arrays of the source,
`tilesizx`, `tilesizy`, `walock`, `picanm` and `waloff`, in every file that names it. Of the 66
hunks the tool prints that hold the token `tiles` (64 hashes, some printed more than once), 64 go;
one, in `cacheit`, takes a new hash and an allowlist line of reason `pointer`; one, the `savetemp`
block of `domovethings`, takes a new hash and stays M6-02's. The counts fall: `Engine/src/engine.c`
42 to 11, `Game/src/actors.c` 1 to 0, `gamedef.c` 5 to 4, `player.c` 10 to 2, `premap.c` 24 to 0.

This issue is for the author who has read AGENTS.md and this text and nothing else. A drafting agent
measured on 2026-12-28 on `685b460`, a local commit, never pushed, that held the change of M3-39
before its merge. Its files outside `docs/` are those of the branch of pull request 295 (M3-39),
byte for byte; the `master` that holds M3-39, `fa5a344`, differs from it outside `docs/` in the five
files of M5-04 alone (`Engine/src/draw.c`, `tests/frame-status.txt` and three files under
`tests/selfframes/`), none of which names a tile array, so the line numbers of this text hold there.
The coordinator made the change again on `685b460` from the words of "The change" alone, got the
drafting agent's 13 files byte for byte, and ran it ("Measured by the coordinator"). `E/` is
`Engine/src/`, `G/` is `Game/src/`, `REF` is `build/refs/recon-build/ENGINE.C` after
`sh tools/check/fetch_refs.sh`; a `RECON:` line is a line of `build/refs/recon/`. Line numbers are
those of `685b460`, by `grep -n`.

**What the tree has**, by the drafting agent on `685b460`.

- `E/tiles.h:41-54`: `typedef struct dimensions_s{ short width; short height; } dimensions_t;`,
  the struct `tile_s` with the fields `dimensions_t dim;`, `uint8_t lock;`, `int32_t animFlags;`
  and `uint8_t* data;`, typed `tile_t`, and `extern tile_t tiles[MAXTILES];`; `E/tiles.h:20-36` a
  block comment that holds the old arrays and `dimensions_t tiles[MAXTILES];`. `E/tiles.c:20`
  `tile_t tiles[MAXTILES];`.
- No other name goes with the struct: `tile_t` is named on `E/tiles.h:51`, `54` and `E/tiles.c:20`
  alone; `dimensions_t` also types the locals `E/tiles.c:68` (`squarerotatetile`) and
  `E/engine.c:4807` (`drawsprite`), which name no tile array, and it stays. No function takes or
  returns a `tile_t`; no `sizeof`, `memset` or `clearbuf` covers `tiles` (`grep -rn` over `E/`,
  `G/`, `Platform/`). No file reads or writes the struct as raw bytes: the ART loader
  `loadpics` reads each field with `kread16` and `kread32` (`E/tiles.c:243-252`), and no savegame
  line names `tiles[`.
- 279 lines name `tiles[` (`grep -rc`): `E/engine.c` 125, `E/tiles.c` 44, `E/tiles.h` 2,
  `G/actors.c` 1, `G/game.c` 22, `G/gamedef.c` 1, `G/menues.c` 34, `G/player.c` 10, `G/premap.c` 40;
  none in `Platform/`. The forms, counted per use with the perl pattern of
  step 2: `E/engine.c` `.animFlags` 43, `.data` 17, `.dim.height` 41, `.dim.width` 34; `E/tiles.c`
  11, 10, 10, 10 and `.lock` 6; `G/game.c` 1, 7, 1, 10, `.lock` 6; `G/menues.c` 3, 9, 5, 11, `.lock`
  8; `G/premap.c` `.data` 39, `.dim.height` 1, `.dim.width` 1; `G/actors.c`, `G/gamedef.c` one
  `.dim.height` each; `G/player.c` ten `.dim.height`. Pointers to an element: `&tiles[X].data` and
  `&tiles[X].lock` passed to `allocache` (`E/tiles.c:154`, `183`, `G/game.c:3314`, `3324`,
  `G/menues.c:211`, `323`, `4618`), `&tiles[i].dim.width`, `.dim.height`, `.animFlags` passed to
  `kread16` and `kread32` (`E/tiles.c:244`, `248`, `252`). No line breaks a `tiles[...]` in two
  (`grep` of a line that ends inside one: none); indexes hold a `]` or a `->` (`E/engine.c:5746`,
  `5748`, `G/player.c:497`, `G/premap.c:288` among others).
- `numtiles` of the source (`build/refs/recon-build/BUILD.H:171`) is `int32_t numTiles` of
  `E/tiles.c:22`, written by `loadpics` and read nowhere else; no hunk names it, and it stays.
- `python3 -B tools/check/converge.py FILE` on the eight compared files, each exit 0, ends:
  `Game/src/actors.c: 1 not allowed, 19 allowed`, `Game/src/gamedef.c: 5 not allowed, 62 allowed`,
  `Game/src/global.c: 3 not allowed, 3 allowed`, `Game/src/player.c: 10 not allowed, 20 allowed`,
  `Game/src/premap.c: 24 not allowed, 3 allowed`, `Game/src/sector.c: 0 not allowed, 8 allowed`,
  `Game/src/game.c: 4 not allowed, 31 allowed`, `Engine/src/engine.c: 42 not allowed, 32 allowed`.

The hunks that hold the token `tiles`, by a script of the drafting agent that rewrites in each
hunk's tree lines `tiles [ X ] . dim . width` to `tilesizx [ X ]` (and `. dim . height`, `. lock`,
`. animFlags`, `. data` to `tilesizy`, `walock`, `picanm`, `waloff`), `waloff [ X ] == NULL` to
`waloff [ X ] == 0`, and compares the result with the hunk's reference lines. "goes": equal after
the rewrite. The lines are the `tiles[` lines of the unit; a hash printed more than once is one
line repeated in the unit.

| File | Unit | Hashes | `tiles[` lines | Outcome |
|---|---|---|---|---|
| `G/actors.c` | movesprite | 2e1dd8a84e1b0a51 | 631 | goes |
| `G/gamedef.c` | parse | 9a24f4140af107d7 | 2162 | goes |
| `G/player.c` | displaymasks | e04d764ca97f96af, 1902b61f07ac5585 | 1227-1228, 1232-1233 | goes |
| `G/player.c` | shoot | 518b3dbc03e8b271, dffe39dfe8b2d6c0 (twice), 3407184d3542270e, 104c27e611e4b4ac, f3ea5188eb8d8fef | 339, 497, 726, 814, 995, 1086 | goes |
| `G/premap.c` | cachespritenum | d3c82b996acfa6c4 (three times), d41cf22e7a1847c7, a299402c8ff6370c, ebeb20a9761a681d, 9fa1083077b7d906, 741020231f6e6616 | 55, 60, 65, 83, 86, 93, 126, 136, 158 | goes |
| `G/premap.c` | cachegoodsprites | c42fbf9f7a885ab8, 08e37319236ae7d1, 7f0b436373123c31, 7bcd69610acfad04, 9a81daae4ce8fa3b | 168-231, 14 lines | goes |
| `G/premap.c` | cacheit | 8af2786a75a33c1d, ccea00f54d545e9e, a84ac1ef6ffae102, 042a9121ff671b13 | 288, 290, 292, 298, 300, 314, 323 | goes |
| `G/premap.c` | cacheit | c725b9d3a2793f22 | 303 | becomes 15f3e7122278a187, allowed `pointer` |
| `G/premap.c` | xyzmirror | 4c90200626e0c8f2 | 336-337 | goes |
| `G/premap.c` | prelevel | aef9d4996163dc4f, 20918e765d69fd12, 364602002d10ecbf, dd0eef32aa61a4bc, 44fd10da54c76702 | 677, 681, 856, 884, 890, 904 | goes |
| `G/game.c` | domovethings | a022a6ef1ae89691 | 9466 | becomes dd1b7513d85fdc9e, stays: M6-02 |
| `E/engine.c` | hitscan | dbfc45e4cb7e6a1f, e6c46c18ecc128ab, c58c15023cc93f04, 6852a3e74979d600, 5bc20043dfacb8b1, 4047a4dab4bcb1df, cfa728f7a3a07a0a, fc0ed6b516cc04bd, 44dfb2b311eee293, 4da9dcddd0eefac4 | 6403-6500 | goes |
| `E/engine.c` | neartag | de0c5df139d6c9a1, 4f4b842984205786, a44f996be240cd2f | 6656-6668 | goes |
| `E/engine.c` | clipmove | aebd22ba22ff5af9, 5d3e642bd4d1548f (twice), 221a067dc910b1f2, 8f3b386ffba864e0, 87296063118fbcae, 3b86a02370407507, 41215580f3aa50ec, dff248bf144c87ff | 6972-7067 | goes |
| `E/engine.c` | getzrange | 4cab18688fd24bfc (twice), f48283e57f935bb8 (twice), b27766b88f176422, 4eadd10dca415f8f, f53e377107690477, 1470416ad88b29a2, 4d2cf0f91f5298bc | 7831-7885 | goes |

By file: `E/engine.c` 31 printed hunks (`clipmove` 9, `getzrange` 9, `hitscan` 10, `neartag` 3),
`G/actors.c` 1, `G/gamedef.c` 1, `G/player.c` 8, `G/premap.c` 24, `G/game.c` 1; `G/global.c` and
`G/sector.c` none. On `131c786` the counts of `E/engine.c` were 67 before and 36
after; M3-38 and M3-39 took 25 since, and they are now 42 and 11. The 11 that stay in `E/engine.c`
are the 42 less the 31 (sorted lists,
`comm`, by the drafting agent): the `void` lines of `alignflorslope`, `getzrange`, `getzsofslope`,
`keepaway`, `updatesector`, five of `loadboard`, one of `loadtables` (M3-38, M3-39, M3-41).

**What the source has.** `build/refs/recon-build/BUILD.H:169-171`, under `EXTERN`, which
`BUILD.H:29-33` defines empty under `ENGINE` (set by `REF`) and `extern` elsewhere:
`EXTERN short tilesizx[MAXTILES], tilesizy[MAXTILES];`, `EXTERN char walock[MAXTILES];`,
`EXTERN long numtiles, picanm[MAXTILES], waloff[MAXTILES];`. Under Watcom `short` is 16 bits signed,
`char` unsigned 8 bits, `long` 32 bits; `waloff` holds the address of a tile's pixels as a `long`
(`REF:3716` `clearbuf((long)(&waloff[0]),(long)MAXTILES,0L);`). `REF` names the five arrays on
190 lines, `RECON: PREMAP.C` on 41, `MENUES.C` 30, `GAME.C` 29, `PLAYER.C` 10, `ACTORS.C` 1,
`GAMEDEF.C` 1 (`grep -cw`). The tree's `E/build.h:34-38` has the same `EXTERN` and
`E/build.h:172-174` the three lines that come before `BUILD.H:169`.

**The types**, by the drafting agent. Each array keeps the type of its field: `tilesizx`,
`tilesizy` `short` (field `short`, source `short`); `walock` `uint8_t` (field `uint8_t`, source
`char`, unsigned under Watcom: AGENTS.md section 7); `picanm` `int32_t` (field `int32_t`, source
`long`); `waloff` `uint8_t *` (field `uint8_t*`, source `long` that holds an address: 64-bit
pointer storage, AGENTS.md section 5). No width or sign changes, so no stored value changes. The
spelling is that of the lines around them in `E/build.h` (`short`, `uint8_t`, `int32_t`), which
`converge.py` reads as `i16`, `u8`, `i32`.

**The stores**, by the drafting agent (`grep -rnP` of an assignment or of `&` before one of the
five names on the spike). Each writes the element the field was, with the same type, so the same
bytes: `setviewtotile` (`E/tiles.c:35-36`), `setgotpic` (102-103), `loadtile` (153-154: `walock`
then `allocache(&waloff[..],..,&walock[..])`), `allocatepermanenttile` (182-187), `loadpics`
(215-217 zero `tilesizx`, `tilesizy`, `picanm` for every tile, 244-252 `kread16`, `kread32` from
the ART header, as `REF:4176-4178` and the `kread` comments of 242-250), `initengine`
(`E/engine.c:3628-3629`, `waloff[i] = NULL` for every tile, where `REF:3716` clears `MAXTILES`
longs), `G/game.c:3312-3324`, `3446`, `3453`, `3458`, `7807`
(`tilesizx[MIRROR] = tilesizy[MIRROR] = 0;`, `RECON: GAME.C:7840`), `G/menues.c:193`, `211-213`,
`320-326`, `1462`, `4615-4625`,
`4666`, `4683` (`RECON: MENUES.C:175`, `192-193` the same text), and `E/cache.c`, which writes
through the pointers `allocache` was given (`*cac[].hand = 0`, `*cac[].lock`): the same elements.
The arrays are zero at start as the struct was (static storage).

**The layout.** On DOS the five arrays lie one after another as `BUILD.H` declares them; in the
tree today each tile's fields lie together in one struct of 16 bytes. A read at an index outside 0
to `MAXTILES-1` read the next tile's fields in the tree and reads, after the change, whatever the
compiler puts behind the array; it was undefined and stays so. The change adds and removes no
index: every line keeps its index expression, and the bounds checks of `loadtile` and
`allocatepermanenttile` (`E/tiles.c:123`, `177`) stay. Reads past a tile's pixels are M5-07's; what
lies behind `waloff[]` at 6144 and beyond is M3-45's. Neither changes here.

**The change.** `E/build.h`, `E/tiles.h`, `E/tiles.c`, `E/engine.c`, `G/actors.c`, `G/game.c`,
`G/gamedef.c`, `G/menues.c`, `G/player.c`, `G/premap.c`, `tools/check/allowlist/premap.c.txt`,
`tools/check/converge.json`, `tools/check/style-allow.txt`. No other file.

1. `E/build.h`: after line 174
   (`EXTERN short nextspritesect[MAXSPRITES], nextspritestat[MAXSPRITES];`) come an empty
   line and these five lines, word for word:
   - `// build/refs/recon-build/BUILD.H:169-171; waloff holds an address in a long there.`
   - `EXTERN short tilesizx[MAXTILES], tilesizy[MAXTILES];`
   - `EXTERN uint8_t  walock[MAXTILES];`
   - `EXTERN int32_t picanm[MAXTILES];`
   - `EXTERN uint8_t  *waloff[MAXTILES];`

   `E/engine.c:11` defines `ENGINE` before it includes `build.h`, so the arrays are defined there,
   as `REF` defines them; every other file sees them `extern` (`E/tiles.h:16` includes `build.h`).
2. The substitution: a file `rename.sh` in the author's scratch directory, outside the tree, with
   the ten lines below, run once from the root of the worktree with `sh` and the file's path, and
   not committed. It changes 276 lines in 8 files on `685b460`.
   - `set -e`
   - `F="Engine/src/engine.c Engine/src/tiles.c Game/src/actors.c Game/src/game.c"`
   - `F="$F Game/src/gamedef.c Game/src/menues.c Game/src/player.c Game/src/premap.c"`
   - `I='(\[(?:[^][]++|(?-1))*\])'`
   - `perl -pi -e 's/\btiles'"$I"'\.dim\.width\b/tilesizx$1/g' $F`
   - `perl -pi -e 's/\btiles'"$I"'\.dim\.height\b/tilesizy$1/g' $F`
   - `perl -pi -e 's/\btiles'"$I"'\.lock\b/walock$1/g' $F`
   - `perl -pi -e 's/\btiles'"$I"'\.animFlags\b/picanm$1/g' $F`
   - `perl -pi -e 's/\btiles'"$I"'\.data\b/waloff$1/g' $F`
   - `perl -pi -e 's/(\bwaloff'"$I"' *== *)NULL\b/${1}0/g' Game/src/premap.c`

   The pattern takes an index with brackets inside it (`tiles[sector[i].ceilingpicnum]`,
   `tiles[tspriteptr[k]->picnum]`). The last line writes `== 0` for `== NULL` on the 38 lines of
   `G/premap.c` that test `waloff`, as `RECON: PREMAP.C` writes them; `NULL` stays in the other
   files (`E/tiles.c:152`, `309`, `G/game.c:3313`, `3323`, `G/menues.c:210`, `322`), which no hunk
   holds.
3. What the script cannot do, by hand: `E/tiles.h:18-40` (the empty lines and the block comment of
   the old arrays) and `E/tiles.h:45-54` (an empty line, `typedef struct tile_s{` to `} tile_t;`,
   two empty lines, `extern tile_t tiles[MAXTILES];`) go; the `dimensions_t` typedef at 41-44 stays,
   with one empty line before and after it. `E/tiles.c:20` `tile_t tiles[MAXTILES];` and the empty
   line 21 go. No other line: the drafting agent's `grep -rn` of `tiles[` and `tile_t` after the
   script and these deletions prints nothing.
4. `G/premap.c:303` becomes `            if( waloff[sector[i].ceilingpicnum] == (uint8_t*)LA)` by
   the script and keeps its cast. `RECON: PREMAP.C:322` is
   `if( waloff[sector[i].ceilingpicnum] == LA)`, a `long` that holds an address compared with the
   tile number `LA` (89, `G/names.h:84`, `RECON: NAMES.H:58`). With `waloff` a `uint8_t *` the
   comparison with an integer other than a null pointer constant breaks a constraint of C17 6.5.9
   paragraph 2, so it needs the cast: the hunk is 64-bit pointer storage. Its line goes at the end
   of `tools/check/allowlist/premap.c.txt`, word for word:

   | Line of `tools/check/allowlist/premap.c.txt` |
   |---|
   | `15f3e7122278a187 pointer RECON: PREMAP.C:322: waloff[] holds a 64-bit pointer where the source keeps the address in a long, and C17 6.5.9 compares a pointer with the tile number LA only through a cast` |

5. `python3 -B tools/check/converge.py --count` writes `"Engine/src/engine.c": 11`,
   `"Game/src/actors.c": 0`, `"Game/src/gamedef.c": 4`, `"Game/src/player.c": 2`,
   `"Game/src/premap.c": 0`; `game.c` 4, `global.c` 3, `sector.c` 0 do not move.
6. `tools/check/style-allow.txt`. `style.py --print` on `685b460` counts
   `Engine/src/build.h type 60`, `Engine/src/engine.c column 296`, `Engine/src/tiles.h type 29`;
   after the change 64, 279 and 26 (four type words come with the declarations of step 1; 17
   lines of `E/engine.c` fall to 100 columns or fewer; the struct takes three). `build.h` has no
   row, so `style.py --check 685b460`
   exits 1 with `Engine/src/build.h type 64 was 60`. The row below comes first in the file, before
   the rows of `Engine/src/engine.c`, and the row
   `Engine/src/engine.c column 296 casts of the strict build` becomes
   `Engine/src/engine.c column 279 casts of the strict build`, word for word:

   | Row of `tools/check/style-allow.txt` |
   |---|
   | `Engine/src/build.h type 64 the tile arrays of build/refs/recon-build/BUILD.H:169-171, which the source declares short, char and long` |

After it `converge.py` prints for `G/premap.c` `Game/src/premap.c: 0 not allowed, 4 allowed`, and
for `G/game.c` `Game/src/game.c domovethings dd1b7513d85fdc9e` over four `+` lines, the third
`+ savetemp ( "duke3d.tmp" , waloff [ MAXTILES - 1 ] , 160 * 100 ) ;`.

**The warnings.** `python3 -B tools/check/baseline.py --print`, by the drafting agent, on
`685b460` and on the spike: the same warnings for every file (`E/engine.c` 271, `E/tiles.c` 29,
`G/actors.c` 248, `G/game.c` 344, `G/gamedef.c` 123, `G/menues.c` 172, `G/player.c` 204,
`G/premap.c` 29), totals 1964 and 122 long functions on both (1959 and 122 on `fa5a344`, where
`Engine/src/draw.c` has five fewer); the one line that differs is the long function `loadpics`,
`Engine/src/tiles.c:206 100` before and `:204 100` after. The compiler's
warnings of the eight changed C files with `-Wall -Wextra -Wpedantic -Wconversion`, file and message
without the line number, sorted under `LC_ALL=C`: 1420 lines on each commit, `diff` exit 0.
`baseline.py --check 685b460` on the spike: exit 0, `baseline: not worse than 685b460`.

**The proof** (AGENTS.md section 5, a fix toward vanilla). No corpus line diverges before the
change: the same values at the same indexes are read. The pull request shows, for the 37 changed
lines no corpus play runs (below), the line of the source beside each, and the runs below. It is
no rename-only change: the compiled code addresses five arrays where it addressed one, so the
bytes differ. The lines of `G/menues.c`, `E/tiles.c` and of the units of `E/engine.c` and `G/game.c`
that `converge.py` does not compare are held by the script alone: the review makes steps 1 to 6
again on the base, from the words of this text, and holds the 13 files against the head. Where a
line of the 37 differs from the source's in more than the array's name (a cast, a line the tree
splits in two, `NULL` for 0), the pull request gives the source line that names the same array
at that place and says what else differs. `G/game.c:9466` has no line in the source (the
`savetemp` block of "Not here"): the pull request says so.

- `python3 -B tools/check/covered.py BASE HEAD`: on the spike it exits 1, 129 plays `identical`,
  and prints 37 lines no play runs: `G/player.c` 4 (`shoot` 726, 995; `displaymasks` 1232, 1233),
  `G/premap.c` 5 (`cachespritenum` 136; `cachegoodsprites` 172, 175; `xyzmirror` 336, 337),
  `G/game.c` 11 (`gametextpal` 228, 247; `gametextpart` 277, 303; `displayrooms` 3312-3314, 3446;
  `nonsharedkeys` 6877, 6949; `domovethings` 9466), `E/engine.c` 17 (`hitscan` 6465; `rotatesprite`
  8074, 8077, 8098, 8100; `drawmapview` 8714, 8715, 8717, 8722, 8814, 8815, 8825, 8827, 8897, 8898,
  8901, 8906). For a fix no demo reaches, section 5 asks the `RECON:` lines.
- The traces of the port on BASE and on HEAD, kept by `DN3D_KEEP_TRACES=DIR` in the environment of
  the `ctest` run, then `diff -r` of the two directories: nothing.
- `git diff --stat BASE HEAD -- tests/`: nothing.

**Measured by the drafting agent**, 2026-12-28, `LC_ALL=C`, `nice -n 19`, GCC 16.2.1, the game
files, `TMPDIR` a plain absolute path under the agent's directory, other agents building and
playing (load average 11 to 23). The spike is the local commit `b3817ce` on `685b460`, never
pushed: the change above, 13 files, 290 insertions, 317 deletions.

- The acceptance command on `685b460`: exit 1 in 0 s at its first `grep`, which prints the nine
  file names that hold `tiles[`. On the spike: exit 0 in 191 s,
  `converge.py: the counts of tools/check/converge.json hold`, `100% tests passed out of 194`.
- On `685b460` the build and the six labels: `ctest` exit 0 in 208 s,
  `100% tests passed out of 194`; on the spike exit 0 in 207 s, the same line.
- `converge.py FILE` on the spike, each exit 0: `Game/src/actors.c: 0 not allowed, 19 allowed`,
  `Game/src/gamedef.c: 4 not allowed, 62 allowed`, `Game/src/global.c: 3 not allowed, 3 allowed`,
  `Game/src/player.c: 2 not allowed, 20 allowed`, `Game/src/premap.c: 0 not allowed, 4 allowed`,
  `Game/src/sector.c: 0 not allowed, 8 allowed`, `Game/src/game.c: 4 not allowed, 31 allowed`,
  `Engine/src/engine.c: 11 not allowed, 32 allowed`.
- `converge.py --check`, `--self-test` (`converge.py: self-test passed`), `layers.py`
  (`layers: no finding in 118 files`), `licences.py` (`licences: no finding in 404 files`),
  `tools/backlog/check.py`, `tools/trace/status.py --check`, `tools/frame/status.py --check`,
  `style.py --check 685b460` (`style: not worse than` and the hash): each exit 0 in under 2 s.
  `baseline.py --print` and `--check 685b460`: exit 0 in 2 s each.
- The parts of the commands of M3-20, M3-38 and M3-39 up to their `converge.py --check`, on the
  spike: exit 0 each (their hashes stay gone).
- `covered.py 685b460 HEAD`: exit 1 in 301 s, 129 plays `identical`, the 37 lines above.
- Clang 23 (`cmake -B build-clang -S . -DCMAKE_C_COMPILER=clang`): configure exit 0 in 26 s,
  build exit 0 in 5 s; `ctest -L "unit|retail|replay|own" -j8 --no-tests=error` exit 0 in 138 s,
  `100% tests passed out of 187`; `-L "^exeframe$"` exit 0, 4 tests; `-L "^selfframes$"` exit 0, 3
  tests. `-funsigned-char` (`build-uchar`): configure exit 0 in 17 s, build exit 0 in 6 s, the same
  labels exit 0 in 335 s, 23 s and 20 s, the same lines. No `build-mingw`: its tests run under Wine;
  the author and the review make it.
- The traces: `ctest` of the six labels with `DN3D_KEEP_TRACES` on `685b460` and on the spike, 129
  files each, `diff -r` exit 0 with no output. Both directories were deleted.
- The frames: `own/scuba` 220 and 250 (`exeframe`, `selfframes`) draw `displaymasks`, whose lines
  1227-1228 read `tilesizy[SCUBAMASK]` after the change; no frame of `tests/frames.txt` is a menu,
  so no test draws the tiles of `MAXTILES-3` that `G/menues.c` fills.

**Measured by the coordinator**, 2026-12-28, on `685b460` and on the change made again from this
text (a local commit on `685b460`, never pushed), `LC_ALL=C`, `nice -n 19`, GCC 16.2.1, the game
files, other agents building and playing:

- Steps 1, 3, 4 and 6 by a script that takes each line from "The change", step 2 by a `rename.sh`
  written from its ten bullets, step 5 by `converge.py --count`: `git diff` against the drafting
  agent's spike prints nothing; 13 files, 290 insertions, 317 deletions.
- The acceptance command on `685b460`: exit 1 in 0 s; its first `grep` prints nine file names,
  `Engine/src/tiles.h`, `Engine/src/tiles.c`, `Engine/src/engine.c`, `Game/src/premap.c`,
  `Game/src/player.c`, `Game/src/menues.c`, `Game/src/gamedef.c`, `Game/src/game.c`,
  `Game/src/actors.c`, which hold `tiles[` on 2, 44, 125, 40, 10, 34, 1, 22 and 1 lines (`grep -c`).
  `converge.py` with the six files of the command prints the eleven pinned hashes there, one line
  each.
- On the change: exit 0 in 273 s, `converge.py: the counts of tools/check/converge.json hold`,
  `100% tests passed out of 194`; `git status --porcelain` prints nothing and `TMPDIR` is empty
  after it.
- `converge.py FILE`, the last line of each: on `685b460` 1, 5, 3, 10, 24, 0, 4 and 42 not allowed
  for `actors.c`, `gamedef.c`, `global.c`, `player.c`, `premap.c`, `sector.c`, `game.c` and
  `engine.c`; on the change 0, 4, 3, 2, 0, 0, 4 and 11, with
  `Game/src/premap.c: 0 not allowed, 4 allowed` (3 allowed before) and the other counts of allowed
  hunks as before.
- `converge.py Game/src/game.c` on the change prints `Game/src/game.c domovethings dd1b7513d85fdc9e`
  with four lines, the third `+ savetemp ( "duke3d.tmp" , waloff [ MAXTILES - 1 ] , 160 * 100 ) ;`.
- `style.py --check 685b460`, `baseline.py --check 685b460`, `layers.py`
  (`layers: no finding in 118 files`), `licences.py` (`licences: no finding in 404 files`),
  `tools/trace/status.py --check`, `tools/frame/status.py --check`, `converge.py --self-test`: each
  exit 0. `style.py --print` has `Engine/src/build.h type 64`, `Engine/src/engine.c column 279` and
  `Engine/src/tiles.h type 26`; `baseline.py --print` has the eight warning counts of "The
  warnings".
- `covered.py 685b460 HEAD`: exit 1 in 336 s, 129 plays `identical`, and the 37 lines of "The
  proof", each number the same.
- On `fa5a344`, the `master` that holds M3-39, and on the same change put on it (`git cherry-pick`,
  no conflict; 13 files, 290 insertions, 317 deletions): the command exits 1 in 0 s on `fa5a344`
  with the nine file names, and 0 in 178 s on the change with the same two lines; the eight last
  lines of `converge.py` are those above; `style.py --check fa5a344`, `baseline.py --check fa5a344`,
  `tools/trace/status.py --check` and `tools/frame/status.py --check` exit 0. With the new row of
  `style-allow.txt` taken out, `style.py --check fa5a344` exits 1 with
  `Engine/src/build.h type 64 was 60`; with `column 296` left in the lowered row it exits 0.
- Read in the sources: `BUILD.H:29-33` and `169-171`, `REF:3716` and `4176-4178`,
  `RECON: PREMAP.C:322`, `NAMES.H:58`, `GAME.C:7840`, `MENUES.C:175` and `192-193`, and the seven
  `grep -cw` counts; in the tree at `685b460`: `E/build.h:15`, `34-38` and `172-174`,
  `E/engine.c:11`, `G/names.h:84`, `G/premap.c:303`. Each is as this text says.
- Not run by the coordinator: `build-clang`, `build-uchar`, `build-mingw`; the kept traces of the
  two commits; the warnings by kind.

**Tested by the acceptance command**, each break alone on the change, by the coordinator, judged by
the part of the command before the build (from `fetch_refs.sh` to `converge.py --check`): its exit
status and the one line it then prints. A break of the first six puts one line back as it was and
nothing else (the tree would not compile; the command stops before the build). For those the second
line is what the part from the first `converge.py` on prints when it is run alone: the hash the
command pins. A control before the first and after the last: exit 0,
`converge.py: the counts of tools/check/converge.json hold`.

- `G/actors.c:631` with `tiles[sprite[spritenum].picnum].dim.height` for
  `tilesizy[sprite[spritenum].picnum]`: exit 1, `Game/src/actors.c`; alone,
  `Game/src/actors.c movesprite 2e1dd8a84e1b0a51`.
- `G/gamedef.c:2162` with `tiles[g_sp->picnum].dim.height` for `tilesizy[g_sp->picnum]`: exit 1,
  `Game/src/gamedef.c`; alone, `Game/src/gamedef.c parse 9a24f4140af107d7`.
- `G/player.c:1086` with `tiles[sprite[j].picnum].dim.height` for `tilesizy[sprite[j].picnum]`: exit
  1, `Game/src/player.c`; alone, `Game/src/player.c shoot f3ea5188eb8d8fef`.
- `G/premap.c:314` with `tiles[sprite[j].picnum].data == NULL` for `waloff[sprite[j].picnum] == 0`:
  exit 1, `Game/src/premap.c`; alone, `Game/src/premap.c cacheit a84ac1ef6ffae102`.
- `G/game.c:9466` with `tiles[MAXTILES-1].data` for `waloff[MAXTILES-1]`: exit 1, `Game/src/game.c`;
  alone, `Game/src/game.c domovethings a022a6ef1ae89691`.
- `E/engine.c:6668` with `tiles[spr->picnum].dim.width` for `tilesizx[spr->picnum]`: exit 1,
  `Engine/src/engine.c`; alone, `Engine/src/engine.c neartag a44f996be240cd2f`.
- `G/premap.c:314` with `== NULL` for `== 0`, the name kept: exit 1,
  `Game/src/premap.c: 1 not allowed, committed 0`.
- `E/engine.c:6668` with `(tilesizx[spr->picnum])` in parentheses: exit 1,
  `Engine/src/engine.c: 12 not allowed, committed 11`.
- The allowlist line of step 4 taken out: exit 1, `Game/src/premap.c: 1 not allowed, committed 0`.
- `"Engine/src/engine.c": 12` for `11` in `tools/check/converge.json`: exit 1,
  `Engine/src/engine.c: 11 not allowed, committed 12`.

**Not tested by it.** The two names swapped in a file no play runs and no row compares:
`G/menues.c:212` written `tilesizy[MAXTILES-3] = 100;` and `213` `tilesizx[MAXTILES-3] = 160;`,
where the change gives `tilesizx` and then `tilesizy` (`RECON: MENUES.C:193`); the whole command
exits 0 in 208 s, `100% tests passed out of 194` (the drafting agent, tried and undone). The new row
of `style-allow.txt`: `style.py --check BASE` judges it, outside the command (without it exits 1
with `Engine/src/build.h type 64 was 60`, tried). The lowered row, `Engine/src/engine.c column 279`:
`style.py --print` gives that count; with 296 left in the row `style.py --check BASE` still exits 0,
since the count fell (the coordinator, tried). The warnings: `baseline.py`, outside the command. The
declarations of step 1 and their comment, the deletions of step 3: read in the diff. The 37 lines
no play runs: their source lines, in the pull request. The tests show that the tree plays as
before; no test tells this change from its base, and no break of the `ctest` part was tried.

**Not here.**

- `domovethings` dd1b7513d85fdc9e (a022a6ef1ae89691 before): the `savetemp` block that M3-19
  ("What stays") gives to M6-02, with `waloff [ MAXTILES - 1 ]` for `tiles [ MAXTILES - 1 ] . data`.
  M6-02's text cites a022a6ef1ae89691 and has a note with the new hash; M3-19's text is a record of
  its day and stays.
- `numTiles` of `E/tiles.c:22` for the source's `numtiles`: no hunk names it.
- `initengine` (`E/engine.c:3628-3629`) clears `waloff` with a loop where `REF:3716` calls
  `clearbuf` on `MAXTILES` longs: `initengine` is on no list of `converge.py`, and a pointer is 8
  bytes; M5-23's.
- M3-41: `loadboard` and `loadtables`, none of whose lines names a tile array (on `685b460`
  `loadboard` opens at `E/engine.c:3175` and `loadtables` at 3473; the changed lines nearest
  are in `transmaskwallscan`, 3158 onwards, and in `initengine`, 3626 onwards). M3-43 makes
  `E/tiles.c` a row: after this issue its lines name the source's arrays.
- M3-45 (`MAXTILES`): the arrays keep `MAXTILES` as `E/build.h:15` defines it.
- Lines of the drawing issues, on `685b460` by content: `wallscan` 1268 and `maskwallscan` 1458
  (M5-05), the calls of `qinterpolatedown16short` at 2006, 2177, 3914, 3919, 5543, 5559 (M5-06),
  `hline` 680, 2874, `fillpolygon` 8335-8336 and `setviewback` 9031 (M5-04): none of the 125 changed
  lines of `E/engine.c` lies within three lines of one of them (a script of the drafting agent over
  the changed line numbers). `E/tiles.c:42`, which M5-04 cites (`frameplace = tiles[tilenume].data;`
  in `setviewtotile`), is changed here and becomes `E/tiles.c:40`. M5-15 and M5-23 name no line of
  `E/engine.c`.

**Decided by the coordinator**, 2026-12-28; the owner may overturn each:

- The arrays are declared in `E/build.h` after its line 174, where `BUILD.H:169-171` has them, and
  defined by `EXTERN` in `E/engine.c`, as the source defines them; not in `E/tiles.h` and
  `E/tiles.c`.
- Their types are spelled `short`, `uint8_t`, `int32_t`, as the lines around them in `E/build.h`,
  not `i16`, `u8`, `i32`: `E/build.h` includes no header that defines those, the file has not
  converged (AGENTS.md section 10), and `converge.py` reads the two spellings as one. The cost is
  the row `Engine/src/build.h type 64`.
- The block comment `E/tiles.h:20-36` goes with the struct: it describes the declarations that go,
  and it holds the text `tiles[`, which the command's `grep` finds.
- `dimensions_t` stays: two locals use it and neither names a tile array.
- `== NULL` becomes `== 0` in `G/premap.c` alone, where the hunks need it; the six `NULL` of
  `E/tiles.c`, `G/game.c` and `G/menues.c` stay.
- The row `Engine/src/engine.c column` falls from 296 to 279 with the count: a row is a ceiling, and
  it allows what the file has and no more (as M3-39 decided for its `type` row).
- The command pins eleven hashes, one or more for each compared file that changes, and no count, as
  M3-20's, M3-38's and M3-39's do. Every pinned hash holds the token `tiles`: none comes back but by
  a tile struct put back.
- The kind is fix, as M3-38 and M3-39: the file is made equal to the 1.5 source text, no corpus line
  can show it, and for the 37 changed lines no play runs the pull request gives the source's line
  beside each (AGENTS.md section 5).

Started on the `master` that first holds this paragraph, 2026-12-28; its files outside `docs/` are
those of `fa5a344`.

Settled from what its author raised (pull request 297), before its review. The total of warnings:
1964 is the figure of `685b460`; on `fa5a344` and on the change put on it `baseline.py --print`
gives `total warnings 1959` and `total long functions 122` (the coordinator), since M5-04 took five
warnings of `Engine/src/draw.c`, 122 to 117; "The warnings" says so now. Two of the stores this text
lists are not the 1.5 text, and this change leaves them as they are: `G/game.c:3312` stores 254 in
`walock[MAXTILES-1]` and `G/game.c:3446` stores 1 there, the branch `APPVER_DN3DREV < AV_DR_DN3D15`
of `RECON: GAME.C:3019-3020` and `3160-3161`, which is the 2003 release (`2003: GAME.C:2817`,
`2950`); the 1.5 build stores 199 (`RECON: GAME.C:3022`) and has no second store
(`RECON: GAME.C:3164-3166`, a comment). `displayrooms` is on no list of `converge.py`: M5-11 has it.

**Seen by its review** (pull request 297 on the head `e27b458`, accepted and merged as `e668caa`),
2026-12-28: nothing against the change. The command by the coordinator on `master` at `e668caa`:
exit 0 in 184 s, `converge.py: the counts of tools/check/converge.json hold`,
`100% tests passed out of 194`, the tree clean after it.

- The review made the change again in a worktree of the base from this text's words (step 1 by
  `sed`, `rename.sh` written from the ten bullets and run once, the deletions by line number, the
  allowlist line, the two rows, `converge.py --count`): the whole tree byte for byte the head's.
- The other way round: each of the 276 changed lines of the eight C files, with `NAME[X]` written
  back as `tiles[X].FIELD` (296 uses) and `== 0` as `== NULL` in `Game/src/premap.c`, is the base's
  line; every use keeps its index expression. On the base nothing read or wrote the struct by its
  size.
- The hunks: the 66 of the base that hold the token `tiles` are this text's table; those not allowed
  on the head (24) are the base's (89) less the 66, plus
  `Game/src/game.c domovethings dd1b7513d85fdc9e`; the allowed ones (179) are the base's (178) plus
  `Game/src/premap.c cacheit 15f3e7122278a187`.
- Ten breaks and no survivor, each with the line this text gives; the parentheses of
  `Engine/src/engine.c:6668` again by hand through the whole command: exit 1 in 1 s,
  `Engine/src/engine.c: 12 not allowed, committed 11`.
- 129 traces kept on the base, on the head and in `merged`: the same bytes. `covered.py` with the
  base and the head: exit 1 in 362 s, the 37 lines of "The proof". In `merged` (the head on
  `f3436ed`) the command passes.
- Notes on this text. The Goal says "64 hashes": the table's 66 hunks have 60 distinct hashes, and
  64 is the number of hunks that go. "The layout" says the struct had 16 bytes: `sizeof(tile_t)` was
  24 in this build (`lock` at 4, `animFlags` at 8, `data` at 16), the `#pragma pack()` of
  `Engine/src/build.h:133` ending the packing before `tiles.h` declared it. "The proof" names
  `Game/src/game.c:9466` as the one changed line without a source line: `Game/src/game.c:3446` has
  none in the branch the 1.5 build takes either, as "Settled" says. `style.py --check` passes with
  `column 278` in the lowered row too: the row is held by `style.py --print`. 19 changed lines are
  over 100 columns; each was longer on the base.
- For a later issue: the build links with `-fcommon` (`CMakeLists.txt:41`, `63`), so a second file
  that defined `ENGINE` would not fail the link; that `Engine/src/engine.c:11` alone defines it
  rests on a `grep`. `docs/evidence/1a-64bit.md` and `1a-departures.md` describe `tiles[]`: both
  name the commit they read (`e1143cf`) and stay as they are.


## M3-41 loadboard and loadtables read as the source reads

- Kind: fix
- Depends: M3-40
- Traces: unchanged: one `kread` of a record array fills the same bytes of the same fields as the reads field by field it replaces (the three records have no padding and the host is little-endian), every corpus map name ends with a byte other than 255, and no test sets a game directory; 129 traces of the port identical before and after on a spike
- Acceptance: `sh -c 'sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py Engine/src/engine.c >/dev/null && ! python3 -B tools/check/converge.py Engine/src/engine.c | grep -E "4c8100bcaf3991c8|68624e321d8ba8a3|2ba03f8ba9e00e0f|63db869b1fb7632b|8c72ea247e095049|f1b5875ee8cf21c1" && ! grep -rnw mapCRC Engine/src && grep -qF "if ((uint8_t)filename[i] == 255) { filename[i] = 0; i = 1; } else i = 0;" Engine/src/engine.c && test "$(grep -cE "^_Static_assert\(sizeof\((sectortype|walltype|spritetype)\) == " Engine/src/build.h)" = 3 && python3 -B tools/check/converge.py --check && cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `loadboard` and `loadtables` of `Engine/src/engine.c` become the text of
`build/refs/recon-build/ENGINE.C:3012-3054` and `3103-3125`. The six hunks of the two functions
that `converge.py` does not allow go; three new ones take allowlist lines (the return type, a cast
that keeps the byte 255 unsigned, the `clearbuf` pointers). The engine's `mapCRC` goes, and the
three map records get compile-time size checks. The count of `Engine/src/engine.c` falls from 11
to 5: the five `void` definition lines that wait for the owner (M3-38, "For the owner").

This issue is for the author who has read AGENTS.md and this text and nothing else. A drafting agent
measured on 2026-12-28 on `3040e37`, a local commit, never pushed: `f3436ed` with the change of
M3-40 on it as pull request 297 had it. That pull request is merged since as `e668caa`, and the two
trees are the same (`git diff --quiet 3040e37 e668caa`, exit 0, by the coordinator): what is said of
`3040e37` below holds for `e668caa`, the line numbers too. The coordinator made the change again
from this text on `32795f2` (`master`; its files outside `docs/` are those of `e668caa`) and ran it
("Measured by the coordinator"). `E/` is `Engine/src/`, `G/` is `Game/src/`, `REF` is
`build/refs/recon-build/ENGINE.C` after `sh tools/check/fetch_refs.sh`; a `RECON:` line is a line of
`build/refs/recon/`. Line numbers are those of `e668caa`, by `grep -n`.

**What the tree has**, by the drafting agent on `3040e37`.
`python3 -B tools/check/converge.py Engine/src/engine.c` exits 0 and ends
`Engine/src/engine.c: 11 not allowed, 32 allowed`. Five are the `void` lines of
`alignflorslope` ce1a71e600e152f5, `getzrange` f72bd8cef4e92d77, `getzsofslope` ad5210e239d301a9,
`keepaway` 8215a6df8654f6f8 and `updatesector` 9a06489936d93b2e (M3-38, not here). The six of this
issue (`loadboard` at `E/engine.c:3175-3301`, `loadtables` at `3473-3499`):

| Unit | Hash | Tree lines | `REF` lines | What differs | Outcome |
|---|---|---|---|---|---|
| loadboard | 4c8100bcaf3991c8 | 3175-3176, 3178 | 3012-3013 | `int` return type, and a local `int x;` the source has not | goes; the definition line stays as b4c3e6e402f2c014, allowed `type` |
| loadboard | 68624e321d8ba8a3 | 3180-3182, 3184, 3186 | 3017-3019 | locals `sect`, `s`, `w` and `x = 0;`; no cut of a last byte 255; `kopen4load(filename, 0)` for `kopen4load(filename,i)` | goes; the 255 test stays as dfa7b2d4c15a6cc2, allowed `type` |
| loadboard | 2ba03f8ba9e00e0f | 3192 | 3022 | `kread32(fil,&mapversion);` for `kread(fil,&mapversion,4);` | goes |
| loadboard | 63db869b1fb7632b | 3197-3283 | 3027-3044 | `clearbuf` with pointers where the source casts to `long`; `kread32`, `kread16`, `kread8` one field at a time in three loops for one `kread` per header field and per record array | goes; the three `clearbuf` lines stay as 913d74b7895aba51, allowed `pointer` |
| loadboard | 8c72ea247e095049 | 3296-3298 | none (between 3052 and 3053) | `mapCRC = crc16(...)` three times, after the comment line 3294 | goes |
| loadtables | f1b5875ee8cf21c1 | 3483-3489 | 3113-3116 | `TCkopen4load` for `kopen4load`; 2048 and 640 `kread16` in two loops for two `kread` | goes |

**What the source has.** `REF:3012-3054` and `3103-3125`, in no `#if` block (the nearest
conditionals end at `REF:3008` and are of `transmaskwall`). `loadboard`: no return type (implicit
`int`), the locals `short fil, i, numsprites;`, then
`i = strlen(filename)-1;`, `if (filename[i] == 255) { filename[i] = 0; i = 1; } else i = 0;`,
`if ((fil = kopen4load(filename,i)) == -1)`, `kread(fil,&mapversion,4);`, the three `clearbuf`
lines with `(long)` casts, five `kread` of 4, 4, 4, 2, 2 bytes, then for sectors, walls and sprites
`kread(fil,&numsectors,2);` and `kread(fil,&sector[0],sizeof(sectortype)*numsectors);` and the like,
the `insertsprite` loop, `updatesector`, `kclose(fil); return(0);`. `loadtables`: no return type,
`kopen4load("tables.dat",0)`, `kread(fil,sintable,2048*2);`, `kread(fil,radarang,640*2);`, the rest
as the tree. The 1.5 EXE agrees (`loadboard` at EXE 1.5 0x68f67, called from `enterlevel` at
0x584a5; the drafting agent's disassembly with `tools/tracespike/ledis.py`): `strlen` at 0x68f78,
`i` kept as a `short` (`movsx ebx, bx`, 0x68f80), `cmp byte ptr [ebx], 0xff` at 0x68f85 (an unsigned
byte compare), `kopen4load` at 0x68f9b with `i` as its second argument, `kread` of
`numsectors*40` (`shl 2; add; shl 3`, 0x69072-0x69080), `numwalls*32` (`shl 5`, 0x690a7) and
`numsprites*44` (`imul ebx, ebx, 0x2c`, 0x690c4); the `clearbuf` calls are inlined as
`rep stosd` of 0x20, 0x80 and 0x100 dwords.

**The records**, by the drafting agent on `3040e37`. `E/build.h:60-131` and
`build/refs/recon-build/BUILD.H:60-126` declare `sectortype`, `walltype` and `spritetype` with the
same fields in the same order. The widths and signs are the same under Watcom, where `long` is 32
bits, `short` 16 signed and `char` 8 unsigned: the tree spells `long` `int32_t`, `char` `uint8_t`,
`signed char` `int8_t` and `unsigned char` `uint8_t`, `short` `short`. On this host (a program of
the drafting agent with `offsetof` over every field, GCC 16.2.1 and Clang 23, the same output): the
sizes are 40, 32 and 44, as the comments `BUILD.H:59`, `88`, `114` say and as the multipliers of
the EXE above are. Every field lies at a multiple of its own size, so no padding lies between
fields or at the end under any packing: `sectortype` `ceilingz` at 4, `floorz` 8, the four shorts
12-18, `ceilingshade` 20, the three bytes 21-23, `floorpicnum` 24, `floorheinum` 26, `floorshade`
28, the bytes 29-33, `lotag` 34, `hitag` 36, `extra` 38; `walltype` `x` 0, `y` 4, six shorts 8-18,
`shade` 20, five bytes 21-25, `lotag` 26, `hitag` 28, `extra` 30; `spritetype` `x`, `y`, `z` 0-8,
`cstat` 12, `picnum` 14, eight bytes 16-23, ten shorts 24-42 (`sectnum` 24 and `statnum` 26, which
the EXE reads at 0x690dd-0x690e4 at offsets 0x18 and 0x1a). The tree wraps them in
`#pragma pack(1)` (`E/build.h:40`, `133`), `BUILD.H:36-39` only from 19970709; with the pragma
taken out of a copy of `build.h` the program prints the same offsets. A map of version 7 is that
layout as bytes: the header `mapversion` 4, `posx`, `posy`, `posz` 4 each, `ang` 2, `cursectnum`
2, then a count of 2 bytes and the records for each of the three arrays, each read whole by
`REF:3038`, `3041`, `3044`. The tree's loops read the same fields in the same order, each with
`kread8`, `kread16`, `kread32` of `E/filesystem.c:361-382`, which read 1, 2 or 4 bytes and swap
nothing on a little-endian host (`BUILDSWAP_INTEL16`, `32`). So one `kread` of a record array
leaves the bytes the loop left. A big-endian host is refused at compile time:
`Platform/src/plat_types.h:12-13`, which `CMakeLists.txt:262-272` tests.

No compile-time size check of the three records exists (`grep -rn` of `sizeof(sectortype)`,
`walltype`, `spritetype` and `_Static_assert` over `E/`, `G/`, `Platform/`); `G/menues.c:331-334`
and `615-618` read and write them as raw bytes too, in savegames. The tree spells such a check
`_Static_assert` (`G/duke3d.h:333`, `G/script_dump.c:25-41`). Step 7 adds three.

`loadtables`: `sintable` is `EXTERN short sintable[2048];` (`E/build.h:159`), `radarang` is
`static short radarang[1280]` (`E/engine.c:81`); `REF` reads 4096 and 1280 bytes, the first 2048
and 640 shorts, which the loops read two bytes at a time. The same bytes, as above.

A read past the end of the file, or a count above the array's size, reads or writes the same bytes
in both forms; a count above `MAXSECTORS`, `MAXWALLS` or `MAXSPRITES` overruns the array in both and
is undefined in both; no shipped map has one (not counted here: the trace test plays them all). A
negative count, which no shipped map has either, ran no loop in the tree and is a length for `kread`
in the source's form: not measured.

**The name and the open**, by the drafting agent.

- `kopen4load(char *filename, char searchfirst)` of `build/refs/recon-build/CACHE1D.C:484-566`,
  the branch `LIBVER_BUILDREV >= 19960724`: with `searchfirst == 0` it opens a file of that name on
  disk first (505-517), then looks in every group file from the last (539); with any other value it
  skips the disk and looks in group file 0 alone (541). The tree's `kopen4load`
  (`E/filesystem.c:272-323`, parameter `openOnlyFromGRP`) skips the disk for a value other than 0
  too, but then looks in every group file: a difference of `E/filesystem.c`, which is M3-44's, and
  which no corpus play shows (one group file).
- The 255: `RECON: PREMAP.C:1479-1491`, the branch `#else` of `#ifndef VOLUMEONE` (1463), copies
  the name into `levname`, puts 255 and then 0 after it (1483-1484) and calls
  `loadboard(levname,...)`. Only the shareware build appends it; the 1.5 build calls `loadboard`
  with `boardfilename` (1467) or with `level_file_names[(ud.volume_number*11)+ud.level_number]`
  (1473), neither of which ends with 255 (the CON compiler stops a name at a space or a line feed,
  `RECON: GAMEDEF.C:7415`). The tree's `G/premap.c:1373-1385` is the `#ifndef` branch alone;
  `VOLUMEONE` is 0 (`G/duke3d.h:97`). So in 1.5 the branch of the 255 never runs and `i` is 0, which
  is the argument the tree passes today: the change of the open changes nothing at run time.
- The type: `filename` is plain `char *` in the tree (`E/engine.c:3175`, `E/engine.h:60`), and
  both callers pass `char` arrays (`G/premap.c:1375`, `1381`). Plain `char` is signed on this host,
  so `filename[i] == 255` is never true and GCC says so (`-Wtype-limits`). The line the change gives
  is `if ((uint8_t)filename[i] == 255) { filename[i] = 0; i = 1; } else i = 0;`: it compares the
  byte as the EXE compares it (EXE 1.5 0x68f85), whatever the sign of `char`. `converge.py` reads
  `(uint8_t)` as `( u8 )` and prints the line as a hunk (dfa7b2d4c15a6cc2): it takes an allowlist
  line of reason `type`, as `tools/check/allowlist/global.c.txt:1-3` allows char spellings. The
  parameter stays `char *`: as `uint8_t *` it would bring `-Wpointer-sign` to `strlen`, `kopen4load`
  and both callers in `G/premap.c`.
- An empty name: `strlen` is 0, `i` is -1 and the source reads `filename[-1]`, and writes 0 there
  when that byte is 255. The callers: `G/premap.c:1375` only when `boardfilename[0] != 0` (1373);
  `G/premap.c:1381` with a name of `level_file_names`, which is empty only for a volume and level
  the CON does not define. The 1.5 `USER.CON` defines all 44 (volumes 0 to 3, 11 each), each name
  8 or 9 bytes long (a script of the drafting agent, counts only). So no caller passes an empty
  name with the shipped data; a user CON could. For an index k above 0 the byte read is
  `level_file_names[k-1][127]`, in the tree as in the EXE (the table at 0xee690, 128 bytes an
  entry: 0x58498-0x584a0); for k equal to 0 it is the byte before the table, 0xee68f in the EXE,
  which no line of code names but the CON compiler's own store (0x3aa39, an index from 1); what
  variable lies there is not known (no link map; `level_names` is at 0x185398, not before it). The
  read stays as the source has it. GCC and Clang say nothing of it; a test program of the drafting
  agent with the same lines, under `-fsanitize=address,undefined`, gives nothing for k equal to 1
  and, with GCC, `global-buffer-overflow` for k equal to 0 (Clang put something readable there).
- `loadtables`: `TCkopen4load` (`E/filesystem.c:706-725`) puts the game directory of `-game_dir`
  (`G/game.c:7200-7210`, `setGameDir`) before the name when one is set and the file is there, and
  calls `kopen4load` with the name as it is otherwise. Nothing else sets one; no test, no file of
  `tests/` and no tool names `-game_dir` (`grep -rln game_dir tests tools CMakeLists.txt`: none).
  So the change is the same call where none is set. With `-game_dir`, `tables.dat` is no longer
  looked for in that directory: a switch of the other port (AGENTS.md section 15), which the 1.5
  source does not have. `E/tiles.c:139`, `231`, `E/engine.c:3549` (`loadpalette`), `G/menues.c`
  and `G/sounds.c` keep `TCkopen4load`.

**What the source has not.**

- `mapCRC`: the tree names it on `E/engine.c:276` (`uint16_t mapCRC;`), `E/build.h:139`
  (`EXTERN uint16_t mapCRC;`, a definition in `E/engine.c`, which defines `ENGINE`) and
  `E/engine.c:3296-3298`, the stores (`grep -rnw` over `E/`, `G/`, `Platform/`). Nothing reads it:
  `G/game.c:731`, `1168`, `1215` name `ud.mapCRC`, a field of `G/duke3d.h:409`, which M3-18 stopped
  storing from it (M3-18, row 31) and whose readers are M10's. `REF`, `BUILD.H` and `RECON:` hold no
  `mapCRC`. The three stores, the comment line 3294 before them, the empty lines 3293 and 3295,
  `E/engine.c:276` and `E/build.h:139`, each with the empty line after it, go. `crc16`
  (`E/filesystem.c:229`, `E/filesystem.h:28`) then has no caller (`grep -rnw`); it stays, M3-44's.
- `int x;` and the locals `sect`, `s`, `w` go with the loops that used them; `x = 0;` goes.
- The `clearbuf` lines: `REF:3027-3029` passes `(long)(&show2dsector[0])`; the tree's `clearbuf`
  takes a pointer, and a pointer does not fit a 32-bit `long` here. They stay as the tree has them;
  `converge.py` then prints them as their own hunk, 913d74b7895aba51, `pointer`.
- The definition line: `REF:3012` leaves the return type to implicit `int`, which C17 has not; the
  tree's `int` stays, and the hunk b4c3e6e402f2c014 is of the kind M3-38 allowed with reason `type`
  for 32 lines of `tools/check/allowlist/engine.c.txt` (`loadtables`'s own is 8f4c6a35bb383d28, at
  `REF:3103`).

**The change.** `E/engine.c`, `E/build.h`, `tools/check/allowlist/engine.c.txt`,
`tools/check/converge.json`, `tools/check/style-allow.txt`. No other file. Four spaces as the file
indents; no tab.

1. `E/engine.c:3178-3186`, from `    int x;` to `    if ((fil = kopen4load(filename, 0)) == -1)`,
   becomes these five lines:
   - `    short fil, i, numsprites;`
   - (an empty line)
   - `    i = strlen(filename)-1;`
   - `    if ((uint8_t)filename[i] == 255) { filename[i] = 0; i = 1; } else i = 0;`
   - `    if ((fil = kopen4load(filename,i)) == -1)`

   Lines 3175-3177 (the definition and `{`) and 3187-3191 stay.
2. `E/engine.c:3192` `    kread32(fil,&mapversion);` becomes `    kread(fil,&mapversion,4);`.
   Lines 3193-3200 stay.
3. `E/engine.c:3201-3285`, from `    kread32(fil,daposx);` to the second empty line after the loop
   of the sprites, become these fifteen lines; line 3286 (`    for(i=0; i<numsprites; i++)`)
   follows:
   - `    kread(fil,daposx,4);`
   - `    kread(fil,daposy,4);`
   - `    kread(fil,daposz,4);`
   - `    kread(fil,daang,2);`
   - `    kread(fil,dacursectnum,2);`
   - (an empty line)
   - `    kread(fil,&numsectors,2);`
   - `    kread(fil,&sector[0],sizeof(sectortype)*numsectors);`
   - (an empty line)
   - `    kread(fil,&numwalls,2);`
   - `    kread(fil,&wall[0],sizeof(walltype)*numwalls);`
   - (an empty line)
   - `    kread(fil,&numsprites,2);`
   - `    kread(fil,&sprite[0],sizeof(spritetype)*numsprites);`
   - (an empty line)
4. `E/engine.c:3293-3299`, the empty line after `    kclose(fil);`, the comment
   `    // FIX_00009: ...`, an empty line, the three `mapCRC` lines and the empty line after them,
   go: `    kclose(fil);` is followed by `    return(0);`.
5. `E/engine.c:276` `uint16_t mapCRC;` and the empty line 277 go.
6. `E/engine.c:3483-3490`, from `        if ((fil = TCkopen4load("tables.dat",0)) != -1)` to the
   empty line after the second loop, become these four lines; line 3491 (`for(i=0; i<640; i++) ...`)
   follows:
   - `        if ((fil = kopen4load("tables.dat",0)) != -1)`
   - `        {`
   - `            kread(fil,sintable,2048*2);`
   - `            kread(fil,radarang,640*2);`
7. `E/build.h:139` `EXTERN uint16_t mapCRC;` and the empty line 140 go. After line 133
   (`#pragma pack()`) and the empty line 134 come these four lines and an empty line, word for word:
   - `// loadboard reads a map's records as raw bytes: build/refs/recon-build/ENGINE.C:3038-3044.`
   - `_Static_assert(sizeof(sectortype) == 40, "sectortype: one record of a map is 40 bytes");`
   - `_Static_assert(sizeof(walltype) == 32, "walltype: one record of a map is 32 bytes");`
   - `_Static_assert(sizeof(spritetype) == 44, "spritetype: one record of a map is 44 bytes");`
8. At the end of `tools/check/allowlist/engine.c.txt`, these three lines, word for word:

   | Line of `tools/check/allowlist/engine.c.txt` |
   |---|
   | `b4c3e6e402f2c014 type build/refs/recon-build/ENGINE.C:3012: the return type the source leaves to implicit int` |
   | `dfa7b2d4c15a6cc2 type build/refs/recon-build/ENGINE.C:3018, EXE 1.5 0x68f85: the byte of the name compared as the unsigned char of Watcom, which a cast keeps where plain char is signed (AGENTS.md section 7)` |
   | `913d74b7895aba51 pointer build/refs/recon-build/ENGINE.C:3027-3029: clearbuf takes the address of each show2d array as a pointer where the source casts it to a long` |

9. `python3 -B tools/check/converge.py --count` writes `"Engine/src/engine.c": 5`; the other
   counts do not move.
10. `tools/check/style-allow.txt`: `style.py --print` counts on `3040e37`
    `Engine/src/build.h type 64`, `Engine/src/engine.c brace 1029`, `Engine/src/engine.c type 1206`,
    and after steps 1 to 7 63, 1028 and 1183 (`uint16_t` of `mapCRC`; the types of the locals and of
    the `kread8` casts). Each count fell, so `style.py --check 3040e37` exits 0 without a change of
    the file; as M3-40 decided for its row, a row allows what the file has and no more, and three
    rows lower their number, the words kept:
    - `Engine/src/build.h type 64 the tile arrays of` ... becomes
      `Engine/src/build.h type 63 the tile arrays of` ...
    - `Engine/src/engine.c type 1206 casts of the strict build,` ... becomes
      `Engine/src/engine.c type 1183 casts of the strict build,` ...
    - `Engine/src/engine.c brace 1029 one-line if,` ... becomes
      `Engine/src/engine.c brace 1028 one-line if,` ...

After it `converge.py Engine/src/engine.c` ends `Engine/src/engine.c: 5 not allowed, 35 allowed`
and prints the five `void` lines alone. `loadboard` spans `E/engine.c:3173-3218`, `loadtables`
`3390-3412`. The diff: 5 files, 31 insertions, 112 deletions.

**The warnings**, by the drafting agent: `python3 -B tools/check/baseline.py --print` on `3040e37`
and on the spike. `Engine/src/engine.c` 271 before and 269 after; `total warnings` 1959 and 1957;
`total long functions` 122 and 121, since `loadboard` (`Engine/src/engine.c:3177 125` before) is no
longer one; every other file the same. By kind, the compile line of `build/compile_commands.json`
with `-Wall -Wextra -Wconversion -fsyntax-only`: in `loadboard` before, `-Wconversion` at 3186 (the
`int32_t` of `kopen4load` into the `short fil`) and `-Wconversion` and `-Wsign-conversion` at each
of 3296-3298 (`mapCRC`), 7; after, `-Wconversion` at 3178 (`strlen` into the `short i`) and 3180
(the open, as before) and `-Wsign-conversion` at 3202, 3205 and 3208 (the `short` count in
`sizeof(...)*count`), 5. The four new ones stand on lines made equal to the 1.5 text, which
AGENTS.md section 6 allows; the file's count falls by 2. `loadtables`: none before or after.
`baseline.py --check 3040e37` on the spike: exit 0, `baseline: not worse than 3040e37`.

**The proof** (AGENTS.md section 5, a fix toward vanilla). No corpus line diverges before the
change: the same bytes are read into the same fields. The pull request shows:

- `python3 -B tools/check/covered.py BASE HEAD`: on the spike exit 0 in 335 s, 129 plays
  `identical`, no line printed: every changed line that gcov calls executable ran. The branch of
  the 255 (`filename[i] = 0; i = 1;`) shares line 3179 with its test and never runs in a corpus
  play; for it the pull request gives `REF:3018`, EXE 1.5 0x68f85-0x68f92 and
  `RECON: PREMAP.C:1483`.
- The traces of the port on BASE and on HEAD, kept by `DN3D_KEEP_TRACES=DIR` in the environment of
  the `ctest` run, then `diff -r` of the two directories: nothing. The first line of each trace is
  taken at the entry of `domovethings` after the map is loaded and holds `nspr` and the checksums
  `spr`, `sec` and `wal` of the live sprites, the sectors and the walls: a wrong read shows on tic 0
  (two fields of `walltype` swapped: `first divergence at tic 0: wal differ`, below).
- `git diff --stat BASE HEAD -- tests/`: nothing.

**Measured by the drafting agent**, 2026-12-28, `LC_ALL=C`, `nice -n 19`, GCC 16.2.1, the game
files, `TMPDIR` a plain absolute path under the agent's directory, other agents building and
playing. The spike is the local commit `8d708c1` on `3040e37`, never pushed: the change above.

- The acceptance command on `3040e37`: exit 1 in 0 s; its second `converge.py` prints the six
  pinned hashes, one line each (`Engine/src/engine.c loadboard 4c8100bcaf3991c8` and the five
  others). On the spike: exit 0 in 254 s,
  `converge.py: the counts of tools/check/converge.json hold`, `100% tests passed out of 194` (that
  run was of the command before its `grep -qF` was added); the command as above: exit 0 in 168 s on
  the spike, the same two lines, and exit 1 on `3040e37`.
- On `3040e37` the build and the six labels: `ctest` exit 0 in 214 s,
  `100% tests passed out of 194`.
- `converge.py --check`, `--self-test` (`converge.py: self-test passed`), `layers.py`
  (`layers: no finding in 118 files`), `licences.py` (`licences: no finding in 404 files`),
  `tools/backlog/check.py`, `tools/trace/status.py --check`, `tools/frame/status.py --check`,
  `style.py --check 3040e37` (`style: not worse than` and the hash): each exit 0 in under 2 s.
- Clang 23 (`cmake -B build-clang -S . -DCMAKE_C_COMPILER=clang`): configure exit 0 in 26 s,
  build exit 0 in 4 s; `ctest -L "unit|retail|replay|own" -j8 --no-tests=error` exit 0 in 141 s,
  `100% tests passed out of 187`; `-L "^exeframe$"` exit 0, 4 tests; `-L "^selfframes$"` exit 0, 3
  tests. `-funsigned-char` (`build-uchar`): configure exit 0 in 22 s, build exit 0 in 11 s, the same
  labels exit 0 in 194 s, 12 s and 14 s, the same lines. No `build-mingw`: its tests run under Wine;
  the author and the review make it.
- The traces: the six labels with `DN3D_KEEP_TRACES` on `3040e37` and on the spike, 129 files each,
  `diff -r` exit 0 with no output. Both directories were deleted.

**Measured by the coordinator**, 2026-12-28, `LC_ALL=C`, `nice -n 19`, GCC 16.2.1, the game files,
`DISPLAY` and `WAYLAND_DISPLAY` unset, `TMPDIR` a plain absolute path, other agents building and
running emulators beside it. The trial is the local commit `e4e347f` on `32795f2`, never pushed; the
runs of the base are of a worktree at `e668caa`, whose files outside `docs/` are those of `32795f2`.

- Steps 1 to 8 and 10, applied to `32795f2` by a script from this text (the bullets and the table
  rows as they stand), and step 9 by `converge.py --count`: the five files are the bytes of the
  drafting agent's spike (`cmp`, each exit 0). `git diff --numstat`: `E/build.h` 5 and 2,
  `E/engine.c` 19 and 106, `tools/check/allowlist/engine.c.txt` 3 and 0, `tools/check/converge.json`
  1 and 1, `tools/check/style-allow.txt` 3 and 3.
- The command on `e668caa`: exit 1 in 0 s, the six lines of the pinned hashes. On the trial: exit 0
  in 247 s and, after the breaks, exit 0 in 170 s; each time
  `converge.py: the counts of tools/check/converge.json hold` and `100% tests passed out of 194`.
- The traces: the six labels with `DN3D_KEEP_TRACES` on `e668caa` (exit 0 in 185 s, 194 of 194) and
  the first run of the command on the trial: 129 files each, `diff -r` exit 0 with no output. Both
  directories were deleted.
- On the trial, each exit 0: `converge.py --check`; `converge.py --self-test`,
  `converge.py: self-test passed`; `style.py --check 32795f2`, `style: not worse than` and the hash;
  `baseline.py --check 32795f2`, `baseline: not worse than 32795f2`; `layers.py`,
  `layers: no finding in 118 files`; `licences.py`, `licences: no finding in 404 files`;
  `tools/trace/status.py --check`; `tools/frame/status.py --check`; `tools/backlog/check.py`.
  `converge.py Engine/src/engine.c` ends `Engine/src/engine.c: 5 not allowed, 35 allowed`.
  `baseline.py --print`: `Engine/src/engine.c warnings 269`, `total warnings 1957`,
  `total long functions 121`. `style.py --print`: `Engine/src/build.h type 63`,
  `Engine/src/engine.c brace 1028`, `Engine/src/engine.c type 1183`.
- `covered.py 32795f2 HEAD` on the trial: exit 0 in 268 s, 129 plays `identical`,
  `Engine/src/engine.c: 4037 of 5426 lines`, no changed line named.
- The breaks, each alone on the trial and undone by `git checkout`: the thirteen of the first list
  below, with a control before and after, give the exit statuses and the lines the list has. The two
  of the records by the whole command: the record 2 bytes too long, exit 2 in 1 s with the line of
  the list; the two fields swapped, exit 8 in 182 s,
  `47% tests passed, 103 tests failed out of 194`, `first divergence at tic 0: wal differ`.
- With M5-05: the trial merged by `git merge` with the coordinator's trial of M5-05 (`13002f4`,
  never pushed): no conflict. In the merge the part of the command before the build exits 0,
  `style.py --check 32795f2` exits 0, `style.py --print` gives `Engine/src/engine.c type 1181` under
  the row's 1183, `converge.py Engine/src/engine.c` ends
  `Engine/src/engine.c: 5 not allowed, 35 allowed`, and the two lines of M5-05 stand at 1266 and
  1456. The merge was not built.
- The sources and the EXE, read by the coordinator: `REF:3012-3054` and `3103-3125`;
  `build/refs/recon-build/CACHE1D.C:484-566`; `RECON: PREMAP.C:1463-1491`; the three records of
  `E/build.h:60-131` against `build/refs/recon-build/BUILD.H:60-126`, which differ in comments and
  in the spelling of the types alone; EXE 1.5 0x68f67-0x68f9b, 0x6906b-0x690f6 and 0x58498-0x584a5,
  which are as "What the source has" says. Not read: the `rep stosd` of the `clearbuf` calls and the
  store at 0x3aa39.
- Not run by the coordinator: `build-clang`, `build-uchar`, `build-mingw`; the `#pragma pack` lines
  taken out; the drafting agent's program of the layout and its test of the empty name.

**Tested by the acceptance command**, each break alone on the spike, by the drafting agent, judged
by the part of the command before the build (from `fetch_refs.sh` to `converge.py --check`): its
exit status and the one line it then prints. A control before the first and after the last: exit 0,
`converge.py: the counts of tools/check/converge.json hold`.

- `    int x;` put back after the `{` of `loadboard`: exit 1,
  `Engine/src/engine.c loadboard 4c8100bcaf3991c8`.
- `kread32(fil,&mapversion);` for `kread(fil,&mapversion,4);`: exit 1,
  `Engine/src/engine.c loadboard 2ba03f8ba9e00e0f`.
- `kopen4load(filename,0)` for `kopen4load(filename,i)`: exit 1,
  `Engine/src/engine.c: 6 not allowed, committed 5`.
- `TCkopen4load("tables.dat",0)` for `kopen4load("tables.dat",0)`: exit 1, the same line.
- `sizeof(sectortype)*(numsectors-1)` for `sizeof(sectortype)*numsectors`: exit 1, the same line.
- `kread(fil,sintable,2047*2);` for `2048*2`: exit 1, the same line.
- `clearbuf((int32_t)(intptr_t)(&show2dwall[0]),...` for `clearbuf(&show2dwall[0],...` in
  `loadboard` (line 3193 after the change; `initengine` holds the same line at 3546): exit 1, the
  same line.
- The cast taken off (`if (filename[i] == 255)`, the source's line; `converge.py` alone then ends
  `5 not allowed, 34 allowed` and `--check` exits 0, with an allowlist line that no hunk has): exit
  1, no line (the `grep -qF`). `(int8_t)` for `(uint8_t)`: exit 1, no line.
- `    mapCRC = 0;` put before `    kclose(fil);`, a store with no declaration: exit 1,
  `Engine/src/engine.c:3216:    mapCRC = 0;`.
- The `walltype` size check taken out of `E/build.h`: exit 1, no line (the `test`).
- The allowlist line 913d74b7895aba51 taken out: exit 1,
  `Engine/src/engine.c: 6 not allowed, committed 5`.
- `"Engine/src/engine.c": 6` for `5` in `tools/check/converge.json`: exit 1,
  `Engine/src/engine.c: 5 not allowed, committed 6`.

The records, by the whole command:

- `hitag, lotag` for `lotag, hitag` in `walltype` (`E/build.h:98`): the part before the build exits
  0; the whole command exits 8 in 183 s, `47% tests passed, 103 tests failed out of 194`;
  `trace_1.5/demo1` prints `first divergence at tic 0: wal differ`, and `frames_1.5/demo1` fails.
- `int32_t wallptr; short wallnum;` for `short wallptr, wallnum;` (a record 2 bytes too long): exit
  2 at the build,
  `E/build.h:136:1: error: static assertion failed: "sectortype: one record of a map is 40 bytes"`.

**Not tested by it.** `#pragma pack(1)` and `#pragma pack()` taken out of `E/build.h`: the layout
does not change ("The records"), and the whole command exits 0 in 183 s,
`100% tests passed out of 194` (the drafting agent, tried and undone). The behaviour of `kopen4load`
with a second argument other than 0 (`E/filesystem.c`, M3-44) and the branch of the 255, which no
corpus play runs. A game directory: no test sets one. The empty name. The comment of step 7 and the
messages of the size checks: read in the diff. The three lowered rows of `style-allow.txt`: with the
old numbers `style.py --check BASE` still exits 0. The warnings: `baseline.py`, outside the command.

**Not here.**

- The five `void` definition lines (M3-38, "For the owner").
- `crc16` of `E/filesystem.c:229`, which has no caller after this change; `kopen4load`, which looks
  in every group file where the source looks in group file 0 alone for a second argument other
  than 0, and opens no file for an empty name where the source's loop matches the last file of a
  group file: M3-44.
- `E/tiles.c` (`loadpics`, `loadtile`, their `TCkopen4load`): M3-43; nothing here changes it.
- The shareware branch of `RECON: PREMAP.C:1479-1491` that appends the 255, which `G/premap.c`
  has not; 1.3D and 1.4 (`loadboard` has no `#if` in `REF`; what the 1.3D EXE does is M8's).
- `saveboard` and `write8`, `write16`, `write32` (`E/engine.c:3304-3330` onwards): on no list
  (M5-23).
- Lines of the drawing issues: `wallscan` 1268 and `maskwallscan` 1458 (M5-05), the calls of
  `qinterpolatedown16short` at 2006, 2177, 3914, 3919, 5543, 5559 (M5-06): none of the changed lines
  lies within three lines of one. They move up: 1266, 1456, 2004, 2175, 3827, 3832, 5456, 5472 after
  the change, by the two lines of step 5 and the 85 of steps 1 to 6. M5-15 and M5-23 name no line of
  `E/engine.c`. M5-05 is in work beside this issue, on the same base: its two lines are no lines of
  this change, and the two branches merge without a conflict ("Measured by the coordinator").

**Decided by the coordinator; the owner may overturn.**

- `mapCRC` goes whole: the three stores, `E/engine.c:276` and `E/build.h:139`. Nothing reads it, and
  the source has no such variable. `E/engine.c:276` stands in the unit `(file)`, which M5-23 has;
  M5-23 depends on this issue and finds the line gone.
- The 255 is compared through `(uint8_t)`, an allowed hunk of reason `type`: the byte is original
  `char` data, which Watcom reads unsigned (AGENTS.md section 7). The parameter stays `char *`, as
  `E/engine.h:60` and both callers have it.
- The size checks stand in `E/build.h` after the records, three `_Static_assert` lines with the
  words of step 7; no `offsetof`.
- The empty name is left as the source reads it, without code of its own: `filename[-1]` is read, a
  byte outside the name. No caller passes an empty name with the shipped data; for an entry above 0
  of `level_file_names` the byte is the one the EXE reads; for entry 0 the EXE reads its 0xee68f,
  and what lies there is not known. AGENTS.md section 7 asks for explicit code where the original
  reads outside an object: that is M3-44's, with the empty name of `kopen4load` ("Known since M3-41"
  there), once the EXE's byte is read.
- The three rows of `tools/check/style-allow.txt` fall with their counts. M5-05, in work beside this
  issue, takes two `uint8_t` from `E/engine.c` (lines 1268 and 1458) and leaves the row: after both
  merges the row `Engine/src/engine.c type` stands 2 above the count, whichever merges second, and
  `style.py --check` passes in both orders ("Measured by the coordinator"). The next issue that
  lowers the row takes the 2.
- The command pins the six hashes that go and no count, and asks that no `mapCRC` be left, for the
  line of the cast and for the three size checks. The kind is fix, as M3-38 to M3-40.
- `converge.py --check` says nothing of an allowlist line that no hunk has: with the cast taken off
  the tool alone passes, and the `grep -qF` of the command is there for that. The tool is not this
  issue's; no issue is filed for it.

Started on the `master` that first holds this paragraph, 2026-12-28; its files outside `docs/` are
those of `e668caa`.

Settled from what its author raised (pull request 300), before its review: the break of the
`clearbuf` cast named a line that `Engine/src/engine.c` holds twice, in `loadboard` and in
`initengine`. The bullet under "Tested by the acceptance command" names the place now. Nothing else
was raised.

**Seen by its review** (pull request 300 on the head `30521ec`, accepted and merged as `164dac8`),
2026-12-28: nothing against the change. The command by the coordinator on `master` at `164dac8`:
exit 0 in 182 s, `converge.py: the counts of tools/check/converge.json hold`,
`100% tests passed out of 194`, `Engine/src/engine.c: 5 not allowed, 35 allowed`, the tree clean
after it.

- The command on the base: exit 1 in 5 s, the six lines of the pinned hashes. On the head: exit 0 in
  274 s and again in 207 s. `master` moved twice with code under the review (pull requests 299 and
  298): `merged` on `f1ba0a9` exit 0 in 229 s, on `601965f` exit 0 in 210 s, 194 tests each, git
  merging `Engine/src/engine.c` by itself.
- The review made the change again in a worktree of the base, steps 1 to 8 and 10 by a script from
  this text's words (each line by its number, each old line asserted first) and step 9 by
  `converge.py --count`: `git diff` against the head prints nothing, the whole tree.
- The hunks: the pairs of unit and hash of the head are those of the base less the six, plus
  `b4c3e6e402f2c014`, `dfa7b2d4c15a6cc2` and `913d74b7895aba51`, each allowed. Each allowlist line
  taken out in turn prints its own hash over the hunk its words describe; no allowlist line is
  without a hunk; the seven other rows have the counts of the base.
- The records: a program with `offsetof` over the 63 fields, GCC and Clang, with and without the two
  pragma lines: sizes 40, 32 and 44 and the offsets of "The records". A script over the loops of the
  base: 23, 17 and 23 reads, each field once, in the record's order and width.
- The warnings as the tool takes them: the base has seven compiler lines in the two functions (3186,
  and two at each of 3296 to 3298), the head five (3178, 3180, 3202, 3205, 3208); the 264 others are
  the same messages.
- 129 traces kept on the base, on the head and in each `merged`: the same bytes. `covered.py` with
  the base and the head: exit 0 in 356 s, no line named. The other build directories: 187, 187 and
  178 tests, and 4 and 3 frame tests in each.
- Fourteen breaks and no survivor, each with the line this text gives; the two of the records by the
  whole command: exit 8 in 216 s with `47% tests passed, 103 tests failed out of 194`, and exit 2 in
  1 s at the static assertion. `kopen4load(filename,0)` again by hand through the whole command:
  exit 1 in 1 s, `Engine/src/engine.c: 6 not allowed, committed 5`. Of "Not tested by it": the two
  `#pragma pack` lines out pass the whole command (exit 0 in 296 s), the three old numbers in
  `style-allow.txt` pass `style.py --check`.
- Notes on this text. The comment of step 7 cites `build/refs/recon-build/ENGINE.C:3038-3044`: the
  three reads of records are its lines 3038, 3041 and 3044; 3040 and 3043 read the two-byte counts
  of the walls and the sprites, 3039 and 3042 are empty. The rows `Engine/src/engine.c brace 1028`
  and `type 1183` keep their words: one of the 1028 is now the `else i = 0;` of `REF:3018` and one
  of the 1183 the `(uint8_t)` of the cast, and the words name neither. `style.py --check` with the
  base also exits 0 with each of the three rows one below its count: the numbers are held by
  `style.py --print` alone. `docs/evidence/1a-departures.md:190-192` and `1a-64bit.md:99` describe
  the reads field by field and `mapCRC`: both name the commit they read (`e1143cf`) and stay as they
  are.
- For a later issue. On `master` at `164dac8`, with M5-05 merged too, `style.py --print` gives
  `Engine/src/engine.c type 1181` and the row says 1183 (measured by the coordinator): the next
  issue that changes that count writes the row's number from `style.py --print`. M3-45, which
  changes `Engine/src/build.h`, writes the comment over the size checks with the three line numbers.
  A negative count of records was not measured: in the tree's `kread` a negative length reaches
  `read` as a very large count (read by the review, not run): M3-44's, with
  `Engine/src/filesystem.c`.

## M3-42 moustat as the source defines it

- Kind: fix
- Depends: M3-20
- Traces: unchanged: no trace field holds either `moustat`, the game's has no reader, `domovethings` (`G/game.c:9445-9643`) calls none of the callers of `getmousevalues` (grep of its body), and under the dummy video driver of every test `getmousevalues` gives 0, 0, 0 on both commits (a debugger); 129 traces of the port identical before and after on the coordinator's trial
- Acceptance: `sh -c 'sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py Game/src/global.c >/dev/null && ! python3 -B tools/check/converge.py Game/src/global.c | grep -F 4ef2b2c70a3e461a && test "$(grep -cw moustat Game/src/global.c)" = 1 && grep -B1 -xF "extern short int moustat;" Game/src/duke3d.h | grep -qxF "extern struct user_defs ud;" && grep -qxF "static uint8_t  moustat = 0;" Engine/src/engine.c && grep -qxF "    return(moustat = setupmouse());" Engine/src/engine.c && ! grep -nw moustat Engine/src/display.c Engine/src/display.h && grep -A5 -xF "static void init_new_res_vars(int32_t davidoption)" Engine/src/display.c | grep -qxF "    initmouse();" && python3 -B tools/check/converge.py --check && cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: the game defines `short moustat` on the line of `spriteq` and declares it in `duke3d.h`, as
`RECON: GLOBAL.C:38` and `RECON: DUKE3D.H:422` do; the engine keeps its own `moustat`, `static`,
as `build/refs/recon-build/ENGINE.C:105` has it. The hunk
`Game/src/global.c (file) 4ef2b2c70a3e461a` goes and no new one comes: the count of
`Game/src/global.c` falls from 3 to 2. Once the engine's variable is `static`,
`Engine/src/display.c` can no longer store 1 in it; the engine's own `initmouse` stores what
`setupmouse` returns, as `ENGINE.C:7850` does, and the call of `setupmouse` in `init_new_res_vars`
becomes a call of `initmouse`. The port reads the mouse where and when it read it before (in every
corpus play, by gcov; a real mouse is not measured).

This issue is for the author who has read AGENTS.md and this text and nothing else. A drafting agent
measured on 2026-12-28 on `c27074b`, a local commit that is never pushed: `601965f` with the change
of pull request 300 (M3-41) on it. Pull request 300 merged as it was: the files of `c27074b` outside
`docs/` are those of `a50920f` (`master` when the coordinator measured; `git diff --quiet`), and the
commits since change `docs/` alone. The coordinator read the lines of the source and of the tree
again, made the spike again on `a50920f` from the steps of the draft by a script (the same bytes),
made the command ask where the call of `initmouse` stands ("Decided by the coordinator") and ran the
result ("Measured by the coordinator"). `E/` is `Engine/src/`, `G/` is `Game/src/`, `REF` is
`build/refs/recon-build/ENGINE.C` after `sh tools/check/fetch_refs.sh`; a `RECON:` line is a line of
`build/refs/recon/`. Line numbers are those of `a50920f`, by `grep -n`.

**What the tree has**, by the drafting agent on `c27074b`, read again by the coordinator on
`a50920f`.

`python3 -B tools/check/converge.py Game/src/global.c` exits 0 and ends
`Game/src/global.c: 3 not allowed, 3 allowed`:

| Unit | Hash | Tree lines | Source lines | What differs | Whose |
|---|---|---|---|---|---|
| (file) | 267503b008f7139b | 42-50, 57, 58, 60, 61, 63 | none | `crc32lookup`, `BYTEVERSION_27`, `116`, `28`, `117`, and `BYTEVERSION` as a variable | M6-02 to M6-04 and M10 (M3-30, "What stays"; M3-11, "Settled when M3-30 was brought to standard": the hash was 96131e39c40f1a66 before M3-31 took `29` and `118`) |
| (file) | 4ef2b2c70a3e461a | 72 | `RECON: GLOBAL.C:38` | the tree's line has no `,moustat` | this issue |
| (file) | 2f3384fcb4b5b33b | 350, 654-657, 769, 807 | none | `#error`, four `#undef`, `ApogeePath`, `shutdown_func` | M6-13 (M3-30, row 9) |

The tool reads `#if PLATFORM_DOS` as false (no file defines the name, and `converge.py` does not
predefine it), so it does not see the tree's own definition:

- `G/global.c:72-79`: `short spriteq[1024],spriteqloc,spriteqamount=64;`, an empty line,
  `// ported build engine has this, too.  --ryan.`, `#if PLATFORM_DOS`, `short moustat = 0;`,
  `#endif`, an empty line, `struct animwalltype animwall[MAXANIMWALLS];`.
- `G/duke3d.h:508-515`: `extern struct user_defs ud;`, an empty line, the same comment,
  `#if PLATFORM_DOS`, `extern short int moustat;`, `#endif`, an empty line,
  `extern short int global_random;`.

`PLATFORM_DOS` is named on 25 lines of `G/` and `E/` (`git grep -n`), and no file of the tree
defines it (`git grep` of `define PLATFORM_DOS` and `-DPLATFORM_DOS`: nothing);
`CMakeLists.txt:42` defines `PLATFORM_UNIX`. The other two blocks of these files,
`G/global.c:225` (`_dos_findfirst`) and `G/duke3d.h:58` (`<dos.h>`, `<bios.h>`, `<io.h>`), are not
this issue's.

The engine's variable, every line that names it (`grep -rnw moustat` over `E/`, `G/`, `Platform/`,
`tests/`, `tools/`, `CMakeLists.txt`):

- `E/engine.c:48-49`: `/* used to be static. --ryan. */` and `uint8_t  moustat = 0;`, outside every
  `#if`.
- `E/display.h:23`: `extern uint8_t  moustat;`. `E/engine.h:137` includes `display.h`, and
  `G/duke3d.h:150` includes `engine.h`: every file of `G/` that includes `duke3d.h` sees it.
- `E/display.c:582-586`, in `setupmouse` (573-594): a comment of four lines, then
  `    moustat = 1;`.
- `E/engine.c:7297-7300`, `initmouse`: `    return(moustat = setupmouse());`.
- `E/engine.c:7303-7313`, `getmousevalues`: `if (moustat == 0)` gives 0, 0, 0 and returns; else
  `readmousexy` and `readmousebstatus` (`E/display.c`), which read `plat_mouse_take` and
  `plat_mouse_buttons` of the platform layer (M2-06).

The callers, by `grep -rn` of the three names:

- `initmouse`: none. `E/engine.h:38` declares it.
- `setupmouse`: `E/display.c:113`, the first statement of `init_new_res_vars` (108), after its two
  declarations and an empty line. `go_to_new_vid_mode` (187) calls `init_new_res_vars` at 197, after
  `plat_video_open` has succeeded (190-195; a failure ends the program through `Error`).
  `go_to_new_vid_mode` is called by `_setgamemode` (351, the call at 376), which `setgamemode`
  (`E/engine.c:3509-3513`), `fullscreen_toggle_and_change_driver` (`E/display.c:215`) and
  `G/menues.c:3181` call; `setgamemode` is called by `G/game.c:2479`, `8389`, `8395` and
  `G/menues.c:3173`.
- `getmousevalues`: `G/control.c:889`, in `updateMouse` (885), which `MOUSE_GetDelta` (909) calls,
  which `CONTROL_GetInput` (480, the call at 492) calls.

`setupmouse` returns 0 when `plat_video_pixels()` is NULL, else holds the mouse, clears its count,
sets `moustat` to 1, drops the pending events and returns 1 (`E/display.c:573-594`).
`plat_video_pixels` is NULL before the first `plat_video_open` and after `plat_video_close`, and
not NULL after a `plat_video_open` that succeeded (`Platform/src/plat_video.c:49-79`). So in the
tree the call of `E/display.c:113` always finds a window and returns 1.

**What the source has.**

- `RECON: GLOBAL.C:38`, in no `#if` block:
  `short spriteq[1024],spriteqloc,spriteqamount=64,moustat;`. The next line is
  `struct animwalltype animwall[MAXANIMWALLS];`.
- `RECON: DUKE3D.H:418-423`, in no `#if` block:
  `extern short spriteq[1024],spriteqloc,spriteqamount;`,
  `extern struct player_struct ps[MAXPLAYERS];`, `extern struct player_orig po[MAXPLAYERS];`,
  `extern struct user_defs ud;`, `extern short int moustat;`, `extern short int global_random;`.
- Nothing of the 1.5 game reads or writes the game's `moustat`. `grep -rniw moustat` over
  `build/refs/recon/` finds `GLOBAL.C:38`, `DUKE3D.H:422` and `ASTUB.C:2362`, a comment
  (`// if (option[3] != 0) moustat =`) before the line `initmouse();` (2363). `ASTUB.C` is the
  editor's: `RECON: MAKEFILE:34` builds `build.exe` from it, and the game's link
  (`RECON: MAKEFILE.LNK:9-11`) names `game`, `actors`, `gamedef`, `global`, `menues`, `player`,
  `premap`, `sector`, `sounds`, `rts`, `config`, `engine`, `cache1d`, `mmulti`, `a`, `animlib` and
  three libraries, not `astub`.
- `REF:105`, in no `#if` block (the one before it ends at 103): `static char moustat = 0;`.
- `REF:7848-7858`, in no `#if` block: `initmouse()` with `return(moustat = setupmouse());`, and
  `getmousevalues(short *mousx, short *mousy, short *bstatus)` with
  `if (moustat == 0) { *mousx = 0; *mousy = 0; *bstatus = 0; return; }`,
  `readmousexy(mousx,mousy);`, `readmousebstatus(bstatus);`. `setupmouse` is the pragma of
  `build/refs/recon-build/PRAGMAS.H:3215`, in the `#else` (1831) of
  `#if (LIBVER_BUILDREV < 19960531L)` (8), the same text as at 1346 (`int 33h` with `ax` 0, then
  `and eax, 0x0000ffff`): the mouse driver's reset, which gives 0xffff with a driver and 0 without,
  so `moustat` is 255 or 0 there. The tree's `setupmouse` gives 1; only `== 0` reads it.
- Who calls the engine's `initmouse` in the 1.5 game: no file of `build/refs/recon/` (`grep -rn`).
  `build/refs/recon-build/GAME.C:338` (Ken's sample game, `if (option[3] != 0) initmouse();` before
  `initengine`) and `build/refs/recon-build/BSTUB.C:121` (the editor) are no files of the game's
  link. Of the objects and libraries that link names, only `build/refs/recon/ENGINE.OBJ` holds the
  strings `initmouse_` and `getmousevalues_` (`strings -a` of each, by the drafting agent);
  `MACT386.LIB` holds `MOUSE_Init_`, `MOUSE_GetDelta_`, `MOUSE_GetButtons_` and none of the
  engine's three names. So the source shows no caller of the engine's `initmouse` or
  `getmousevalues` in the 1.5 game; MACT has mouse routines of its own, whose code is not read
  here. No disassembly was made; no sentence here rests on what the EXE calls.

Where the tree's two functions differ from `REF`: the return types `int` and `void` where the source
leaves implicit `int`, and the braces of `getmousevalues`, split over six lines. Neither function is
on `tools/check/engine-sim.txt`, and its `(file)` unit is not either (M3-20; M5-23 has them): not
here.

**The mouse state at start-up**, by the drafting agent, `gdb` on `build/duke3d` (no debug
information: a hardware watchpoint on the byte of the engine's `moustat` and breakpoints on the
three functions) under the dummy drivers, through `tools/trace/port.py 1.5/demo1` with a wrapper as
`--exe`; each run `identical: 2706 tics`.

- On `c27074b`: `moustat` 0 at the start. The first write stores 1, in `_setgamemode` called from
  `main` (`setupmouse` is inlined there; its breakpoint is not hit), after
  `Loading palette/lookups.` is printed, which is `G/game.c:8388` before the call of 8389.
  `initmouse` is never entered. The first `getmousevalues` comes after it, from `CONTROL_GetInput`,
  called by `nonsharedkeys` in `playback`, with `moustat` 1, and gives x 0, y 0, buttons 0 (the
  three shorts read at its return).
- On the spike: `moustat` 0 at the start; `initmouse` is entered from `_setgamemode`, calls
  `setupmouse`, and stores 1 on its return; the first `getmousevalues`, from the same caller, finds
  1 and gives x 0, y 0, buttons 0. The game's `moustat` is never written.
- Before the first `getmousevalues` nothing else writes the engine's byte in either run; after it
  nothing writes it before the end of the play.
- In the corpus: `covered.py --reached` on the spike, all 129 plays: `initmouse`'s line
  (`E/engine.c:7298` on the spike) ran 129 times, `if (moustat == 0) {` 135701 times, its
  `*mousx = 0;` not once, `readmousexy(mousx,mousy);` 135701 times. On `c27074b` (lines 7299, 7305,
  7306, 7311): `initmouse`'s line not executed, `if (moustat == 0) {` 135701, `*mousx = 0;` not
  executed, `readmousexy(mousx,mousy);` 135701. So in every play of the corpus the mouse is read
  from the platform at every call, before the change and after it.

Under the dummy video driver no mouse event comes, so `plat_mouse_take` gives 0, 0 and
`plat_mouse_buttons` 0: the values are the same whether `moustat` is 0 or 1. No test of the tree
moves a mouse: `grep -rli mouse` over `tests/`, `tools/` and `CMakeLists.txt` finds
`tests/unit/test_input.c` and `test_input_sdl.c`, which test `plat_mouse_clear`, `plat_mouse_take`
and `plat_mouse_buttons` through a host of their own and link `plat` (and `plat_sdl`) alone, not the
engine (M2-06), and `tools/trace/record.py`, which writes `GameMouseAiming` into a configuration.
No test program links `libEngine.a` but `duke3d` (`CMakeLists.txt:104-111`).

**The link**, question (a), by the drafting agent with GCC 16.2.1, Clang 23.1.7 and GNU ld 2.47.
The build compiles every file with `-fcommon` (`CMakeLists.txt:41`, and `63` for new files).

- The game's two places alone as the source has them (steps 1 and 2 below), the engine's untouched:
  the compile stops. GCC, `cmake --build build -j8` exit 2,
  `Game/src/duke3d.h:509:18: error: conflicting types for 'moustat'; have 'short int'` with
  `note: previous declaration of 'moustat' with type 'uint8_t'` at `Engine/src/display.h:23`, in
  every file of `G/` that it reached (9 errors). Clang, `build-clang`, exit 2,
  `error: redeclaration of 'moustat' with a different type: 'short' vs 'uint8_t'` and the `aka`.
- To reach the link, the same with `E/display.h:23` taken out and `extern uint8_t  moustat;` put
  before `setupmouse` in `E/display.c` (a stand-in, not a proposal): GCC and Clang both build, exit
  0, and `ld` prints one warning of it (and its `NOTE:` line): the size of symbol `moustat` changed
  from 2 in `libGame.a(global.c.o)` to 1 in `libEngine.a(engine.c.o)` (the line quotes the name
  between a backquote and a quote, which a code span cannot hold). `nm -S build/duke3d` shows one
  `moustat`, `B`, of 1 byte: the game's tentative `short` became a common symbol, and `ld` gave it
  the engine's definition. Two variables of the source would be one byte of the port, and a store of
  the game's `short` would write the byte after it. A program of two files with the same two lines
  gives the same with both compilers, and an alignment warning too (1 against 2); with
  `-fno-common`, `multiple definition of 'moustat'`, exit 1.
- With the engine's `static` and nothing else of this change (steps 1 to 4): GCC exit 2,
  `Engine/src/display.c:586:5: error: 'moustat' undeclared (first use in this function)`.
- With the whole change: `nm -S build/duke3d` shows two, the engine's `b` of 1 byte and the game's
  `B` of 2 bytes, and no warning of `ld`.
- If `E/display.c` declared `extern uint8_t  moustat;` again and stored 1 (tried on the spike):
  GCC builds, exit 0, no warning, and the store lands in the game's `short`, since the engine's is
  `static`: the engine's stays 0 and `getmousevalues` gives zeros. The command's
  `! grep -nw moustat Engine/src/display.c Engine/src/display.h` is there for that.

So the engine's variable becomes `static` in the same change: with `E/display.h:23` the game's
declaration does not compile, and without the `static` the two names are one variable.

**The cut**, question (b). AGENTS.md section 8 keeps a variable `static` unless another file needs
it; section 11 lets a file talk to its own layer and the one below; section 2 rule 2 forbids a
change of what the original does: the mouse the port reads before the change is read after it.

- Chosen: `E/display.c:113` calls `initmouse()` in place of `setupmouse()`, and the store of 1 in
  `setupmouse` goes with its comment. `initmouse` is `E/engine.c`, the same layer; it is declared in
  `E/engine.h:38`, which `E/display.c:39` includes. The store comes after `plat_input_drain` where
  it came before it; nothing between reads `moustat`. Where `setupmouse` returns 0 (no window) the
  engine's `moustat` becomes 0 where the tree left it as it was; that call never finds no window
  (above). Cost: 1 line changed and 6 lines taken out of `E/display.c`; the store is the source's
  `REF:7850`, and `initmouse` gets its first caller.
- Not chosen: `G/game.c` calls `initmouse()` after `setgamemode` (8389), as Ken's sample game calls
  it before `initengine`. `setupmouse` would run twice at start, holding the mouse and dropping the
  pending events twice, and `fullscreen_toggle_and_change_driver` and `G/menues.c:3181` would set a
  mode without it. It adds a line to `G/game.c`, whose `main` the 1.5 source does not have so (no
  call of `initmouse` in `RECON: GAME.C`). The store of `E/display.c` still has to go.
- Not chosen: a new engine function that sets the variable (`setmoustat(1)`) called by
  `E/display.c`. A name the source has not, for what `initmouse` already does.
- Not chosen: `E/display.c` keeps the store through its own `extern`: it then binds to the game's
  variable (above).

**The change.** `G/global.c`, `G/duke3d.h`, `E/engine.c`, `E/display.h`, `E/display.c`,
`tools/check/converge.json`. No other file. The white space as each file has it; no tab is added.

1. `G/global.c:72-78`, from `short spriteq[1024],spriteqloc,spriteqamount=64;` to the empty line
   after `#endif`, become this one line; line 79 (`struct animwalltype animwall[MAXANIMWALLS];`)
   follows:
   - `short spriteq[1024],spriteqloc,spriteqamount=64,moustat;`
2. `G/duke3d.h:509-514`, from the empty line after `extern struct user_defs ud;` to the empty line
   after `#endif`, become this one line; line 515 (`extern short int global_random;`) follows:
   - `extern short int moustat;`
3. `E/engine.c:48-49`, `/* used to be static. --ryan. */` and `uint8_t  moustat = 0;`, become this
   one line, with the two spaces after `uint8_t` that the file writes (`E/engine.c:59`,
   `static uint8_t  globalpolytype;`); the empty lines 47 and 50 stay:
   - `static uint8_t  moustat = 0;`
4. `E/display.h:23`, `extern uint8_t  moustat;`, goes.
5. `E/display.c:113`, `    setupmouse();`, becomes:
   - `    initmouse();`
6. `E/display.c:582-587`, the four lines of the comment from `        /*` to `         */`,
   `    moustat = 1;` and the empty line after it, go: `    plat_mouse_clear();` (580) and the empty
   line 581 are followed by the comment line that starts with a tab at 588.
7. `python3 -B tools/check/converge.py --count` writes `"Game/src/global.c": 2`; the other counts
   do not move.
8. `tools/check/style-allow.txt` does not change: `style.py --print` gives on the base
   `Engine/src/display.h type 58` and `Game/src/global.c type 148`, after the change 57 and 147 (the
   `uint8_t` of step 4, the `short` of the `#if` block of step 1, which the tool counts), and no row
   names either file. Every other count is the same; `Engine/src/engine.c type 1181` before and
   after (M5-06 lowers that count and its row; this change moves neither).

After it `converge.py Game/src/global.c` ends `Game/src/global.c: 2 not allowed, 3 allowed` and
prints 267503b008f7139b and 2f3384fcb4b5b33b, the same hashes as before;
`converge.py Engine/src/engine.c` ends `Engine/src/engine.c: 5 not allowed, 35 allowed`
before and after. The diff: 6 files, 4 insertions, 23 deletions. `E/engine.c` is one line shorter
from line 49 on.

**The warnings**, by the drafting agent: `python3 -B tools/check/baseline.py --print` on `c27074b`
and on the spike. `Engine/src/display.c warnings 32`, `Engine/src/engine.c warnings 269`,
`Game/src/global.c warnings 34`, `total warnings 1951`, `total long functions 121`, the same on
both; only the line numbers of the long functions move (`E/display.c:749` becomes 743, each of
`E/engine.c` one less). By kind, the compile line of `build/compile_commands.json` with
`-Wall -Wextra -Wpedantic -Wconversion -fsyntax-only`, GCC and Clang: nothing on `G/global.c:72`,
`E/engine.c:48` or `E/display.c:113` of the spike. `E/engine.c:7299` (7298 on the spike),
`return(moustat = setupmouse());`, has `-Wconversion` (GCC) and `-Wimplicit-int-conversion` (Clang)
from `int` to `uint8_t` on both commits: the line does not change. `baseline.py --check c27074b` on
the spike: exit 0, `baseline: not worse than c27074b`.

**The proof** (AGENTS.md section 5, a fix toward vanilla). No corpus demo can diverge before the
change: neither variable is in the trace; `domovethings` (`G/game.c:9445-9643`) names none of
`nonsharedkeys`, `getinput`, `CONTROL_GetInput`, `MOUSE_GetDelta` and `getmousevalues` (`grep` of
its body; what it calls further was not followed); and the dummy driver gives the same zeros
either way ("The mouse state at start-up"). The pull request gives the `RECON:` lines `GLOBAL.C:38`,
`DUKE3D.H:422`, and `build/refs/recon-build/ENGINE.C:105` and `7848-7858`, and shows:

- The traces of the port on BASE and on HEAD, kept by `DN3D_KEEP_TRACES=DIR` in the environment of
  the `ctest` run, then `diff -r` of the two directories: nothing.
- `python3 -B tools/check/covered.py BASE HEAD`: exit 0, 129 plays `identical`, no line named. The
  changed lines of the two simulation files of the change are a definition each
  (`G/global.c:72`, `E/engine.c:48`), which gcov does not call executable; `E/display.c` and the
  headers are no files of `tools/check/simfiles.txt`.
- `python3 -B tools/check/covered.py --reached` with the four lines of `initmouse` and
  `getmousevalues` on HEAD (`Engine/src/engine.c:7298=return(moustat = setupmouse());`,
  `Engine/src/engine.c:7304=if (moustat == 0) {`, `Engine/src/engine.c:7305=*mousx = 0;`,
  `Engine/src/engine.c:7310=readmousexy(mousx,mousy);`): exit 1, the line 7305 `not executed` and
  the three others run. That is the mouse read from the platform in every play, as on BASE.
- `nm -S build/duke3d | grep -w moustat` on HEAD: two lines, `b` of size 1 and `B` of size 2.
- `git diff --stat BASE HEAD -- tests/`: nothing.

**Measured by the drafting agent**, 2026-12-28, `LC_ALL=C`, `nice -n 19`, GCC 16.2.1, the game
files, `DISPLAY` and `WAYLAND_DISPLAY` unset, `TMPDIR` a plain absolute path under the agent's
directory, other agents building and playing. The spike is the local commit `b677cf9` on
`c27074b`, never pushed: the change above, steps 1 to 7.

- The acceptance command on `c27074b`: exit 1 in 0 s, one line,
  `Game/src/global.c (file) 4ef2b2c70a3e461a`. On the spike: exit 0 in 173 s,
  `converge.py: the counts of tools/check/converge.json hold`, `100% tests passed out of 194`.
- On `c27074b`: `cmake -B build -S .` exit 0 in 22 s, `cmake --build build -j8` exit 0 in 7 s, the
  six labels exit 0 in 190 s, `100% tests passed out of 194`. On the spike, in the same directory:
  configure exit 0, build exit 0 in 2 s, the six labels exit 0 in 168 s, the same line.
- `converge.py Game/src/global.c`: exit 0 on both, the last line `3 not allowed, 3 allowed` before
  and `2 not allowed, 3 allowed` after. `converge.py Engine/src/engine.c`: exit 0 on both,
  `Engine/src/engine.c: 5 not allowed, 35 allowed`.
- On the spike, each exit 0 in under 2 s: `converge.py --check`
  (`converge.py: the counts of tools/check/converge.json hold`), `converge.py --self-test`
  (`converge.py: self-test passed`), `layers.py` (`layers: no finding in 118 files`),
  `licences.py` (`licences: no finding in 463 files`), `tools/backlog/check.py`
  (`12 milestones, 194 issues, 0 errors`), `tools/trace/status.py --check`,
  `tools/frame/status.py --check`, `style.py --check c27074b` (`style: not worse than` and the
  hash). `baseline.py --check c27074b`: exit 0 in 3 s, `baseline: not worse than c27074b`.
- `covered.py c27074b HEAD` on the spike: exit 0 in 289 s, 129 plays `identical`,
  `Game/src/global.c: 45 of 259 lines`, `Engine/src/engine.c: 4039 of 5426 lines`, no changed line
  named. `covered.py --reached` with the four lines of "The proof": exit 1 in 252 s,
  `Engine/src/engine.c:7298: 129`, `Engine/src/engine.c:7304: 135701`,
  `Engine/src/engine.c:7305: not executed`, `Engine/src/engine.c:7310: 135701`. On `c27074b` with
  its lines 7299, 7305, 7306 and 7311: exit 1 in 240 s, `Engine/src/engine.c:7299: not executed`,
  `Engine/src/engine.c:7305: 135701`, `Engine/src/engine.c:7306: not executed`,
  `Engine/src/engine.c:7311: 135701`; 129 plays `identical` in each run.
- Clang 23.1.7 (`build-clang`, `-DCMAKE_C_COMPILER=clang`): configure exit 0 in 26 s, build exit 0;
  `ctest -L "unit|retail|replay|own" -j8 --no-tests=error` exit 0 in 139 s,
  `100% tests passed out of 187`; `-L "^exeframe$"` exit 0 in 7 s, 4 tests; `-L "^selfframes$"` exit
  0 in 8 s, 3 tests. `-funsigned-char` (`build-uchar`): configure exit 0 in 19 s, build exit 0 in
  6 s, the same labels exit 0 in 190 s, 16 s and 18 s, the same counts. In both, `nm -S` shows the
  two symbols of "The proof" and the build log no warning that names `moustat`. No `build-mingw`:
  its tests run under Wine; the author and the review make it.
- The traces: the six labels with `DN3D_KEEP_TRACES` on `c27074b` and on the spike, 129 files each,
  `diff -r` exit 0 with no output. Both directories were deleted.
  `git diff --stat c27074b b677cf9 -- tests/`: nothing.

**Measured by the coordinator**, 2026-12-28, GCC 16.2.1, the game files, no emulator of its own,
`LC_ALL=C`, `TMPDIR` a plain path, `nice -n 19`, two agents building and playing beside it, on
`a50920f` (`master` then; its files outside `docs/` are those of `164dac8`) and on a local commit of
it that is never pushed and holds "The change" (`b27b8ea`).

- Steps 1 to 6 applied to `a50920f` by a script from the draft's text, then step 7: the six files
  are byte for byte those of the spike `b677cf9` (`cmp`). `git diff --numstat` of the trial: 1 and 7
  (`E/display.c`), 0 and 1 (`E/display.h`), 1 and 2 (`E/engine.c`), 0 and 5 (`G/duke3d.h`), 1 and 7
  (`G/global.c`), 1 and 1 (`tools/check/converge.json`).
- The command on `a50920f`: exit 1 in 6 s, its last line
  `Game/src/global.c (file) 4ef2b2c70a3e461a`. On the trial: exit 0 in 168 s,
  `converge.py: the counts of tools/check/converge.json hold`, `100% tests passed out of 194`; no
  warning of the build names `moustat`. After it `git status --porcelain` printed nothing and
  `TMPDIR` was empty.
- The traces: the six labels with `DN3D_KEEP_TRACES` on `a50920f` (exit 0 in 188 s, 194 of 194) and,
  in the environment of the command, on the trial; `diff -r` of the two directories, 129 files each,
  exit 0.
- `nm -S build/duke3d`: on `a50920f` one `moustat`, `B`, 1 byte; on the trial two, `b` of 1 byte and
  `B` of 2 bytes.
- On the trial: `converge.py Game/src/global.c` ends `Game/src/global.c: 2 not allowed, 3 allowed`,
  `converge.py Engine/src/engine.c` `Engine/src/engine.c: 5 not allowed, 35 allowed`. Each exit 0:
  `converge.py --check`, `converge.py --self-test`, `tools/frame/status.py --check`,
  `tools/trace/status.py --check`, `style.py --check a50920f` (`style: not worse than` and the
  hash), `baseline.py --check a50920f` (`baseline: not worse than a50920f`), `layers.py`
  (`layers: no finding in 118 files`), `licences.py` (`licences: no finding in 463 files`),
  `tools/backlog/check.py`. `style.py --print`: `Engine/src/display.h type 57`,
  `Game/src/global.c type 147`, `Engine/src/engine.c type 1181`. `baseline.py --print`:
  `Engine/src/display.c warnings 32`, `Engine/src/engine.c warnings 269`,
  `Game/src/global.c warnings 34`, `total warnings 1951`, `total long functions 121`.
- `covered.py a50920f HEAD` on the trial: exit 0 in 290 s, 129 plays `identical`,
  `Game/src/global.c: 45 of 259 lines`, `Engine/src/engine.c: 4039 of 5426 lines`, no changed line
  named. `covered.py --reached` with the four lines of "The proof": exit 1 in 258 s,
  `Engine/src/engine.c:7298: 129`, `Engine/src/engine.c:7304: 135701`,
  `Engine/src/engine.c:7305: not executed`, `Engine/src/engine.c:7310: 135701`.
- The twelve breaks of the list below, each alone on the trial, with a control before and after: the
  exit status and the line the list gives.
- The source, read by the coordinator: `RECON: GLOBAL.C:38-39`, `DUKE3D.H:418-423`,
  `ASTUB.C:2362-2363`, `MAKEFILE:34`, `MAKEFILE.LNK:9-11`, `REF:99-105` and `7848-7858`,
  `build/refs/recon-build/PRAGMAS.H:3215-3219`, `build/refs/recon-build/GAME.C:338` and
  `BSTUB.C:121` are as this text quotes them; no file of `build/refs/recon/` but `ASTUB.C` names
  `initmouse` or `getmousevalues` (`grep -rn`); `strings -a` finds the two names in `ENGINE.OBJ` and
  not in `MACT386.LIB`, which holds `MOUSE_GetDelta_` and `MOUSE_GetButtons_`.
- M5-06, in work beside this issue, changes six lines of `E/engine.c` in place (2004, 2175, 3827,
  3832, 5456, 5472) and line 2 of `tools/check/style-allow.txt`. The two trials on one tree
  (`git cherry-pick` of this trial on that of M5-06, no conflict): this command exits 0 in 239 s and
  that of M5-06 exits 0 in 181 s, `100% tests passed out of 194` each; `style.py --print` there
  gives `Engine/src/engine.c type 1175`.
- Not run by the coordinator: `build-clang`, `build-uchar` (the drafting agent ran both on its
  spike) and `build-mingw`; the debugger and the link trials of the drafting agent.

**Tested by the acceptance command**, each break alone on the coordinator's trial, judged by the
part of the command before the build (from `fetch_refs.sh` to `converge.py --check`), with the lines
of `fetch_refs.sh` left out: its exit status and the one line it then prints. A control before the
first and after the last: exit 0, `converge.py: the counts of tools/check/converge.json hold`. The
drafting agent had the same for the first eleven on its spike.

- `,moustat` taken off `G/global.c:72` (the base's line): exit 1,
  `Game/src/global.c (file) 4ef2b2c70a3e461a`.
- `#if PLATFORM_DOS`, `short moustat = 0;` and `#endif` put back after that line: exit 1, no line
  (the `test` of the count).
- `moustat` on a line of its own, `short moustat;`, after `spriteqamount=64;`: exit 1,
  `Game/src/global.c: 3 not allowed, committed 2`.
- The declaration of `G/duke3d.h` put back between `#if PLATFORM_DOS` and `#endif`: exit 1, no line
  (the `grep -B1`).
- `static` taken off `E/engine.c:48` (`uint8_t  moustat = 0;`): exit 1, no line.
- `static char moustat = 0;`, the source's spelling, for `static uint8_t  moustat = 0;`: exit 1, no
  line.
- `    return(setupmouse());` for `    return(moustat = setupmouse());` in `initmouse` (the state
  never set): exit 1, no line.
- `    setupmouse();` back for `    initmouse();` in `init_new_res_vars` (the state never set): exit
  1, no line.
- `extern uint8_t  moustat;` put before `int setupmouse(void)` in `E/display.c`: exit 1,
  `Engine/src/display.c:573:extern uint8_t  moustat;`.
- `extern uint8_t  moustat;` put back as `E/display.h:23`: exit 1,
  `Engine/src/display.h:23:extern uint8_t  moustat;`.
- `"Game/src/global.c": 3` for `2` in `tools/check/converge.json`: exit 1,
  `Game/src/global.c: 2 not allowed, committed 3`.
- `    initmouse();` taken out of `init_new_res_vars` and put in `go_to_new_vid_mode` before
  `if (!plat_video_open(w, h).ok)` (the state set before a window exists): exit 1, no line (the
  `grep -A5`).

**Not tested by it.**

What the tests of the command do not see, each tried alone on the spike by the drafting agent and
undone by `git checkout`. Each of the first three is stopped by a `grep` of the command alone.

- `static` taken off the engine's line: the `grep -qxF` above alone stops it. The build exits 0
  with the one warning of `ld` of "The link", `nm -S build/duke3d` shows one `moustat` of 1 byte,
  and the six labels exit 0 in 172 s, `100% tests passed out of 194`.
- The state never set (`    setupmouse();` back in `init_new_res_vars`): the `grep -qxF` of
  `    initmouse();` alone stops it. The build and the six labels exit 0 in 175 s, 194 of 194.
- The state set too early: `    initmouse();` taken out of `init_new_res_vars` and put in
  `go_to_new_vid_mode` before `if (!plat_video_open(w, h).ok)`. The `grep -A5` of the command alone
  stops it: the call must stand within five lines of the head of `init_new_res_vars`. With the
  command as the draft had it (`grep -qxF "    initmouse();" Engine/src/display.c`) the whole
  command exited 0 in 172 s, `100% tests passed out of 194`. A debugger on that build: the first
  `getmousevalues` of `1.5/demo1` finds the engine's `moustat` 0 (`setupmouse` found no window), so
  the port reads no mouse at all. `covered.py --reached` of "The proof" was not run on that build.
- A real mouse, held or free, and a change of video mode while the game runs
  (`fullscreen_toggle_and_change_driver`, `G/menues.c:3173`, `3181`): no test makes one
  (`docs/backlog/README.md`, "No test covers"); read in the diff, the call stays the first line of
  `init_new_res_vars` and runs at every mode set as `setupmouse` did.
- The branch of `setupmouse` that returns 0: never taken from `init_new_res_vars` ("What the tree
  has").
- The comment lines that go, and the lines of `G/duke3d.h` and `G/global.c` that are no hunk of the
  tool's: read in the diff. The warnings: `baseline.py`, outside the command.

**Not here.**

- The two other hunks of `G/global.c`: 267503b008f7139b (M6-02 to M6-04, M10) and 2f3384fcb4b5b33b
  (M6-13).
- The other blocks of `PLATFORM_DOS`: `G/global.c:225`, `G/duke3d.h:58`, and those of
  `G/sounds.c`, `G/game.c`, `G/config.c`, `E/engine.c:3249`, `E/multi.c`.
- `initmouse` and `getmousevalues` as the source writes them (implicit `int`, the one-line `if`):
  units off the list of `tools/check/engine-sim.txt`, M5-23; so is the `(file)` unit of `E/engine.c`
  that holds line 48. `converge.py` reads `uint8_t` and `char` both as `u8`, so line 48 gives no
  hunk once that unit is compared.
- The value of the engine's `moustat` (1 in the tree, 255 under DOS with a mouse driver): only
  `== 0` reads it. `setupmouse`, `readmousexy`, `readmousebstatus` of `E/display.c` stay.
- M6-10, mouse and joystick scaling as MACT: the 1.5 game reads the mouse through MACT, not through
  `getmousevalues`. This change keeps the engine's state private to `E/engine.c` and set where the
  video mode is set; when M6-10 takes `G/control.c:889` away from `getmousevalues`, nothing here
  stands in its way, and nothing here reads `G/control.c`.
- 1.3D and 1.4: no `#if` of the version stands at `RECON: GLOBAL.C:38`, `DUKE3D.H:422`, `REF:105` or
  `7848-7858`; what the 1.3D EXE does is M8's.
- The lines of M5-06, in work beside this issue: the six calls of `qinterpolatedown16short` in
  `E/engine.c` (2004, 2175, 3827, 3832, 5456, 5472), none within three lines of `E/engine.c:48-49`;
  each is one line higher after this change. The two changes merge without a conflict ("Measured by
  the coordinator"). M5-23 names `moustat` among the declarations of the `(file)` unit of
  `E/engine.c`: this issue takes it.

**Decided by the coordinator**; the owner may overturn each in a line:

- The cut: `init_new_res_vars` calls `initmouse`, and `setupmouse` stores nothing (`E/display.c`, 1
  line changed, 6 removed). The store is then the source's line `REF:7850`, in the engine's own
  file. Not taken: the call in `G/game.c` after `setgamemode` (it would run `setupmouse` twice at
  start, leave the two other mode sets without it and add a line the 1.5 `main` has not); a setter
  of the engine's (a name the source has not); an `extern` in `E/display.c` (it binds to the game's
  variable).
- The engine's line is `static uint8_t  moustat = 0;`: `uint8_t` for the source's `char` (AGENTS.md
  section 7), as the file spells its other `static` byte variables, and not `u8`, which `E/engine.c`
  does not use. The comment `/* used to be static. --ryan. */` goes: it is false after the change.
- `G/duke3d.h`, which `converge.py` does not compare, is made the source's text too: its block and
  comment go, and the declaration follows `extern struct user_defs ud;` as at
  `RECON: DUKE3D.H:421-422`.
- No test of its own. Under the dummy driver `getmousevalues` gives zeros whatever `moustat` holds;
  no test program links the engine; a test of the state would need the window of `plat_video_open`
  and mouse events through the host. In its place the pull request shows `covered.py --reached` on
  its head ("The proof"): with the state never set or set too early `moustat` stays 0, so
  `*mousx = 0;` would run and `readmousexy` would not. It is not in the command: its line numbers
  move with later issues, and it takes some 250 s more.
- The command asks where the call stands (the `grep -A5` after the head of `init_new_res_vars`): the
  drafting agent found that a call moved before `plat_video_open` passed every test and left the
  port without a mouse. The `grep` holds as long as the two declarations and the empty line before
  the call stay; an issue that changes them changes the command's number with them.
- The kind stays fix, as the stub has it: `G/global.c` is a simulation file made equal to its source
  line, and no demo can show the change; the proof is the `RECON:` lines. The traces may not change.
- The command pins the hash that goes and no count, asks for the game's two lines, for the engine's
  `static` line and for the store of `initmouse`, and that `E/display.c` and `E/display.h` name no
  `moustat`.
- The stub called `E/display.c` the platform layer: it is of the engine's layer (`layers.py`, the
  layers of `Engine/src` and `Platform/src`), and reaches the variable through `initmouse` alone.

Started on the `master` that first holds this paragraph, 2026-12-28; its files outside `docs/` are
those of `164dac8`.

**Seen by its review** (pull request 302 on the head `12947ca`, accepted and merged as `cf370ef`),
2026-12-28: nothing against the change and nothing against this text. The command by the coordinator
on `master` at `cf370ef`: exit 0 in 171 s,
`converge.py: the counts of tools/check/converge.json hold`, `100% tests passed out of 194`,
`Game/src/global.c: 2 not allowed, 3 allowed`, the tree clean after it.

- The command on the base: exit 1 in 6 s, the one line of the pinned hash. On the head: exit 0 in
  249 s and again in 207 s; in `merged`, the head merged into `2af3a11`: exit 0 in 235 s; 194 tests
  each. `master` did not move under the review.
- The review made the change again in a worktree of the base, steps 1 to 6 by a script from this
  text's line numbers and words and step 7 by `converge.py --count`: `git diff` against the head
  prints nothing, the whole tree.
- The hunks over the eight rows: the pairs of unit and hash of the head (199) are those of the base
  (200) less `Game/src/global.c (file) 4ef2b2c70a3e461a`; none new, the allowed ones the same.
- The source, each line with the nesting of the conditionals before it, 0 at each:
  `RECON: GLOBAL.C:38`, `DUKE3D.H:421-422`, `REF:105` and `REF:7848-7858` are as this text quotes
  them.
- The Traces line: `Game/src/trace.c` names no `moustat`; `grep -rnw moustat Game/src` finds the
  definition and the declaration alone; `G/game.c:9445-9643` names none of the five functions; every
  tool and test that starts the port sets the dummy video driver itself or goes through
  `tools/trace/port.py`, which sets it, and the cross build sets it in the registry of its prefix.
- A debugger again, on `1.5/demo1`, `identical: 2706 tics` both times. On the base the byte goes 0
  to 1 in `_setgamemode`, and `initmouse` and `setupmouse` are not entered; on the head `initmouse`
  is entered from `_setgamemode`, `setupmouse` from it, and the byte is written 1 in `initmouse`.
  The first `getmousevalues` finds 1 and returns 0, 0, 0 on both. One write of the engine's byte in
  the whole play, none of the game's `short`.
- `nm -S`: one `moustat` (`B`, 1 byte) on the base; `b` of 1 byte and `B` of 2 on the head and in
  `merged`, the same two in `build-clang` and `build-uchar`; `b` and `B` in the cross build, whose
  `nm` prints no sizes.
- 129 traces kept on the base, on the head and in `merged`: the same bytes. `covered.py` with the
  base and the head: exit 0 in 335 s, no line named. `covered.py --reached` with the four lines of
  "The proof": exit 1 in 290 s, `7298: 129`, `7304: 135701`, `7305: not executed`, `7310: 135701`.
  The other build directories: 187, 187 and 178 tests, and 4 and 3 frame tests in each.
- Twelve breaks and no survivor, each with the status and the line this text gives;
  `    setupmouse();` back in `init_new_res_vars` again by hand through the whole command: exit 1 in
  1 s, no build made. Of "Not tested by it", the first again: `static` off the engine's line builds
  with the one warning of `ld`, `nm -S` shows one `moustat` of 1 byte, and the six labels exit 0 in
  222 s, 194 of 194.
- Notes. `PLATFORM_DOS` is named on 25 lines of `G/` and `E/` on the base and on 23 on the head.
  `tools/frame/status.py --improved` with the base exits 1 with `no frame better than` on this
  change, as `tools/trace/status.py --improved` does with `no line better than`.
- Not checked by the review: a real window and a real mouse, and a change of video mode while the
  game runs (no test makes one; the port still reading the mouse after a mode set in play rests on
  the diff, the gcov counts and the two debugger runs); the link trials of "The link" but the one
  above; the second and third of "Not tested by it" with a build.

## M3-43 E/tiles.c a row of the check

- Kind: non-simulation
- Depends: M3-40
- Traces: unchanged: a row, a list, an allowlist and a count
- Acceptance: `sh -c 'echo stand-in: the drafting agent of this issue writes the command; exit 1'`
- Runs on: data

Known, by the drafting agent of M3-20 on `131c786`: `loadpics` (`E/tiles.c:204`, `REF:4167`)
fills the sizes and `picanm` of every tile, which `clipmove`, `getzrange`, `hitscan`, `neartag`,
`movesprite`, `shoot` and `parse` read; `loadtile` (`E/tiles.c:115`, `REF:4093`) is called by
`cacheit`. Each ran (129 and 102706 times, gcov). The reference is `REF`: a row
`Engine/src/tiles.c build/refs/recon-build/ENGINE.C LIST` is a row the tool takes, with its
allowlist `tools/check/allowlist/tiles.c.txt`. M3-32 left the print of `loadtile` under
`cachedebug` to M3-20.

Missing: the list, the count, and whether `loadpics` (start-up) belongs on it.

Known since M5-05 was brought to standard (2026-12-28), found by its drafting agent and read by the
coordinator: in `setviewtotile` (`E/tiles.c:52` on `e668caa`) the tree has `j += tileWidth;` where
the source has `j += ysiz` (`RECON: ENGINE.C:10831`, the line
`j = 0; for(i=0;i<=xsiz;i++) { ylookup[i] = j, j += ysiz; }`), so `ylookup` steps by the width while
`setBytesPerLine(tileHeight)` sets the height. The two differ for a tile that is not square, as the
one `G/game.c` draws a tilted screen to. Not measured: which frame shows it.

## M3-44 E/filesystem.c a row of the check

- Kind: non-simulation
- Depends: M3-41
- Traces: unchanged: a row, a list, an allowlist and a count
- Acceptance: `sh -c 'echo stand-in: the drafting agent of this issue writes the command; exit 1'`
- Runs on: data

Known, by the drafting agent of M3-20 on `131c786`: `loadboard` and `loadtables` call
`kopen4load`, `kread`, `klseek`, `kclose`, `kfilelength` of `E/filesystem.c` (each ran, gcov).
The 1.5 EXE links `CACHE1D.OBJ` of 19961207 (`build/refs/recon-build/DOBUILD.BAT:57`,
`README.md:31-32`), while `converge.py` predefines `LIBVER_BUILDREV` 19961112 for every row. The
conditionals of `build/refs/recon-build/CACHE1D.C` compare with 19960319, 19960427, 19960724,
19960925, 19961012 and 20000614 (grep): none lies between the two dates, so the predefined value
gives the 19961207 text. M3-26 noted that `converge.txt` has no row for this file.

Missing: the list, the count, the other port's group-file code that the file holds.

Known since M3-41 was brought to standard (2026-12-28), read by its drafting agent and by the
coordinator: `loadboard` (`build/refs/recon-build/ENGINE.C:3017-3019`, EXE 1.5 0x68f78-0x68f9b)
reads `filename[strlen(filename)-1]` and, where that byte is 255, stores 0 there and opens with a
second argument of 1. For an empty name that is the byte before the name. M3-41 leaves the read as
the source has it, without code of its own. The callers (`G/premap.c:1375`, `1381`) pass an empty
name only for an entry of `level_file_names` that the CON does not define; the 1.5 `USER.CON`
defines all 44. For an entry above 0 the byte is byte 127 of the entry before, in the tree as in the
EXE (the table at 0xee690, 128 bytes an entry: 0x58498-0x584a0). For entry 0 the EXE reads its
0xee68f: what lies there is not known (no link map), and on the host it is what the compiler put
before the table. `kopen4load` then gets the empty name: the source's loop
(`build/refs/recon-build/CACHE1D.C:549-555`) leaves `bad` 0 at the first byte and takes the last
file of the last group file, where the tree's `strncasecmp` (`E/filesystem.c:309`) matches none; the
source's loop also takes a name that is the start of a longer one. Read, not run. This issue reads
what the EXE holds at 0xee68f and gives the read of an empty name explicit code (AGENTS.md section
7), or says what is missing.

Known since the review of M3-41 (pull request 300, 2026-12-28), read and not run: a map whose count
of sectors, walls or sprites is negative gives the source's `kread` a negative length; in the tree's
`kread` it reaches `read` as a very large count. This issue says what the source's `kread` does with
it (`build/refs/recon-build/CACHE1D.C`) and what the tree's must do.

## M3-45 MAXTILES as the 1996-11-12 engine has it

- Kind: fix
- Depends: M3-40
- Traces: unchanged: expected, no shipped map holds a tile number of 6144 or more; to be measured
- Acceptance: `sh -c 'echo stand-in: the drafting agent of this issue writes the command; exit 1'`
- Runs on: data

Known, by the drafting agent of M3-20 on `131c786`: `E/build.h:15` `#define MAXTILES 9216`;
`build/refs/recon-build/BUILD.H:9-15` gives 6144 for `19960724 <= LIBVER_BUILDREV < 19971004`.
Arrays of that size: the five tile arrays (M3-40), `gotpic` (`E/tiles.c:28`), `picsiz`,
`tilefilenum`, `tilefileoffs` (`E/engine.c:75-77`), `actorscrptr`, `actortype`
(`G/global.c:152`, `156`). The maps of the 1.5 and 1.4 GRP (41 each) hold no tile number above
6143 (largest wall overpicnum 6143, sector picnum 5119, sprite picnum 5102; the ART headers end
at tile 5119); 1.3D (30 maps) and shareware 1.3D (6) neither. The code's `MAXTILES-1`, `-2`,
`-3` (`G/game.c:3312-3458`, `G/menues.c:193-4683`) are 9215 to 9213 in the tree and 6143 to 6141
in the 1.5 build. `G/menues.c:356`, `373`, `640`, `675` read and write `MAXTILES` entries of
`actortype` and `actorscrptr` in a savegame (M6-02). `Game/src/script_dump.c:19` already writes
6144.

Missing: the tile numbers of the CON files (not counted); what the 1.5 EXE holds behind the tile
arrays at 6144 and beyond, which only a user map reaches (not read: the 19961112 objects are not
among `build/refs/recon-build/origobjs/`); whether this follows M6-02, which owns the savegame's
layout (a milestone may not depend on a later one, so the order is kept by hand).

Known since the review of M3-41 (pull request 300, 2026-12-28): the comment over the three size
checks of `Engine/src/build.h` cites `build/refs/recon-build/ENGINE.C:3038-3044`; the three reads of
records are lines 3038, 3041 and 3044, and the lines between read two counts. This issue, which
changes that file, writes `ENGINE.C:3038, 3041 and 3044` there.

## M3-46 nsqrtasm against its pragma

- Kind: fix
- Depends: M3-20
- Traces: unchanged: a test of its own, no line of the simulation changes unless the test finds a difference
- Acceptance: `sh -c 'echo stand-in: the drafting agent of this issue writes the command; exit 1'`
- Runs on: any

Known, by the drafting agent of M3-20 on `131c786`: `nsqrtasm` (`E/engine.c:280-296`) is C; the
1.5 engine has `#pragma aux nsqrtasm` (`REF:459-472`, `LIBVER_BUILDREV >= 19960427L`), 12
instructions over `shlookup` and `sqrtable`. It runs under `ksqrt`, `getceilzofslope`,
`getflorzofslope`, `getzsofslope`, `clipmove`, `hitscan` (9665954 calls in the corpus, gcov). Read
side by side by the drafting agent, the C does what the instructions do; not tested.

Missing: a test that compares the two over every input (2^32) or a reason why a sample suffices;
the same for the other pragmas of `PRAGMAS.H` the simulation calls (`E/fixedPoint_math.h`),
which `simfiles.txt` names and no row compares.
