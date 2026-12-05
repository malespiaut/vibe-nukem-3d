# M1 Oracle and trace test

Exit test: `ctest --test-dir build -L retail --output-on-failure && sh tools/oracle/regen.sh --check`
Trace gate: M1-10

The port plays the three shipped 1.5 demos (9,879 tics) with traces equal to committed traces of the
DOS EXE, and the oracle regenerates those committed traces from the EXE. Runs on the local runner.
After this milestone every later change can be proven; before it, nothing is refactored.

`tools/tracespike/` is the working prototype of everything below. Read it, move what is named, and
delete from it what you moved. Measurements behind the numbers: `docs/evidence/README.md`, 1c.

## M1-01 Trace format and library

- Kind: non-simulation
- Depends: none
- Traces: unchanged
- Acceptance: `python3 -m unittest discover -s tools/trace -p 'test_*.py'`
- Runs on: any

Goal: one definition of the trace, used by the DOS side and checked against by the port.

- Move `tracelib.py`, `psfields.py`, `tracediff.py`, `dumpdiff.py` from `tools/tracespike/` to `tools/trace/`.
  Scripts left in the spike import them from the new place.
- Write `docs/trace-format.md`: the line (`TIC seed= pos= ang= ps= nspr= spr= sec= wal= hit=`), the
  byte layout each CRC32 covers (player 911 bytes in 1.5 and 1.4, 1362 in 1.3D; sprite 44;
  sector 40; wall 32; `hittype` 71, live sprites only, script pointers as word indexes), and the
  mask table with the reason for each field (evidence 1c, "Fields that differ for a reason that is
  not a port bug", plus `T1`, `T2`, `T5` of `MUSICANDSFX`).
- `tools/trace/test_tracelib.py`: synthetic records only. Each mask changes the bytes it names and
  no others; a changed unmasked byte changes the CRC; `tracediff.py` exits 0 on equal files, 1 with
  the first divergent tic otherwise, 1 on different lengths.
- Short form, for the replays: one 8-digit CRC32 of the full line per tic, line N for tic N - 1. A
  full trace is about 130 bytes per tic, a short one 9. `tracediff.py` compares a full trace with a
  short one.

Not here: any change to what is masked. The table is copied, not revised.

## M1-02 Boot floppy recipe

- Kind: non-simulation
- Depends: none
- Traces: unchanged
- Acceptance: `sh tools/oracle/mkboot.sh build/boot.img && sh tools/oracle/mkboot.sh --check build/boot.img`
- Runs on: any

Goal: the DOS boot floppy is built by a script, since nothing of it may be committed.

- `tools/oracle/mkboot.sh OUT`: download the FreeDOS 1.3 Floppy Edition boot image and `HIMEMX.EXE`,
  `UDVD2.SYS`, `SHSUCDX.COM` from the FreeDOS repository on ibiblio. Pin each download by sha256
  in the script; refuse a mismatch. Assemble with `mtools`.
- `FDCONFIG.SYS` and `FDAUTO.BAT` as in `tools/tracespike/README.md`, with `BUFFERS=40`: the 1.4 EXE
  dies on `BUFFERS=20` (evidence 1e).
- `--check IMG`: the image lists the four files and the two texts match.
- Downloads go to `build/`, never to the repository.

## M1-03 DOS oracle writes text traces

- Kind: non-simulation
- Depends: M1-01, M1-02
- Traces: unchanged
- Acceptance: `sh tools/oracle/selftest.sh`
- Runs on: data

Goal: `tools/oracle/dostrace.py` produces a trace file from an original EXE, with no raw dump left
on disk.

- Start from `tools/tracespike/dostrace.py`. Keep the two alternating breakpoints (evidence 1c,
  "Oracle checks").
- Address tables move to `tools/oracle/addr/1.5.json`, `1.4.json`, `1.3d.json`.
- Compute each line in the harness with `tools/trace/tracelib.py`. `--raw FILE` keeps the raw stream
  for debugging; default is none.
- Inputs come from `$DN3D_GAMEFILES`, read only. The harness copies the install to a temporary
  directory, adds `tools/oracle/duke3d.cfg` (committed; sound off, 320x200, as the README of the
  spike says), and builds the CD ISO for 1.5 and 1.4 from the `.bin` track in a temporary file.
- `tools/oracle/selftest.sh`: 1.5 DEMO1, 300 tics, twice. Pass when the two traces are equal, tic 0 is
  `0 seed=c35b31c2 pos=-52885,25963,-24896 ang=1768 ps=6ad59aa9 nspr=499 spr=2920a75a sec=beba61e5 wal=78bccc45 hit=82199477`
  and tic 299 is
  `299 seed=f511532d pos=3806,21327,57376 ang=37 ps=5ebffb7a nspr=488 spr=52aafd9f sec=b9f4756e wal=30cbed6b hit=7be420e6`.

Not here: frame capture, menus, savegames. Those parts of the spike stay where they are until M5.

## M1-04 Reference traces of the shipped demos

- Kind: non-simulation
- Depends: M1-03
- Traces: unchanged
- Acceptance: `sh tools/oracle/regen.sh --check`
- Runs on: data

Goal: the DOS traces are in the repository, and one command proves they still come out of the EXE.

- `tests/corpus.txt`, one line per trace: `NAME VERSION DEMO MAP TICS`, `MAP` is `-` for the demo's own
  map. First lines: `1.5/demo1 1.5 DEMO1.DMO - 2706`, `1.5/demo2 … 3936`, `1.5/demo3 … 3237`,
  `1.4/demo1 … 3808`, `1.4/demo2 … 2162`, `1.4/demo3 … 1657`, `1.3d/demo1 … 7031`, `1.3d/demo2 … 11269`.
- For 1.4 add three more lines named `1.4/demoN+grpcon`: the same demos with the GRP's own
  `GAME.CON` and `USER.CON` beside the EXE instead of the installed ones (evidence 1e).
- `tests/traces/NAME.trace` for each line. Trace files are not game data.
- `tools/oracle/regen.sh`: regenerate every trace, several emulators in parallel but at most four
  (evidence: seven at once missed boot timeouts). `--check` compares with the committed files and
  exits 1 at the first difference, printing the tic. `--only PREFIX` limits both to the corpus
  lines whose name starts with PREFIX.

## M1-05 CMake build of the tree as it stands

- Kind: non-simulation
- Depends: none
- Traces: unchanged
- Acceptance: `cmake -B build -S . && cmake --build build -j && test -x build/duke3d`
- Runs on: any

Goal: one build command on Linux, with no change to any file under `Engine/` or `Game/`.

- Root `CMakeLists.txt`, target `duke3d`. Start from `tools/tracespike/build-port.sh`: the same file
  list, the stub `SDL_mixer.h`, sound off.
- Flags: `-std=gnu17 -O2 -fwrapv -fno-strict-aliasing -no-pie -fpermissive`. `-no-pie` because CON
  code keeps pointers in 32-bit slots; `-fpermissive` because HEAD has 143 errors under GCC 14
  (evidence 1a, 64-bit). M2 and M3 remove both flags.
- System SDL 1.2 through `pkg-config sdl`. This is the tree's existing dependency, not a new one,
  and M2 replaces it with SDL3.
- Leave the autotools, Visual Studio and Xcode files alone; M2 deletes them.

## M1-06 Port writes the trace

- Kind: non-simulation
- Depends: M1-01, M1-04, M1-05
- Traces: unchanged
- Acceptance: `ctest --test-dir build -L unit --output-on-failure && python3 tools/trace/port.py 1.5/demo1 --equal-tics 1 --seed-tics 2232`
- Runs on: data

Goal: the port writes the same trace line as the oracle at every entry of `domovethings()`.

- `Game/src/trace.c`, `trace.h`: new files, new-code rules. One call added at the top of
  `domovethings()` in `Game/src/game.c`. Active only when the environment has `DN3D_TRACE=FILE`.
- Serialise into the DOS layouts of `docs/trace-format.md` field by field (`tools/trace/psfields.py`
  has every offset of the 911-byte player record), apply the masks, CRC32 with the zlib polynomial.
  Never hash a host struct.
- `tests/unit/test_trace.c`, CTest label `unit`: a player record with known values serialises to the
  expected bytes at ten named offsets; one masked field does not change the CRC.
- `tools/trace/port.py NAME [--equal-tics N] [--seed-tics N]`: run `build/duke3d` headless
  (`SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy`) in a temporary directory holding a link to the
  GRP of that version and `tools/oracle/duke3d.cfg`; compare with `tests/traces/NAME.trace`. Without
  options every tic must be equal. `--equal-tics N`: at least the first N. `--seed-tics N`: the
  seed column for at least the first N.
- The numbers: the tree as it stands leaves tic 0 equal, diverges at tic 1 (demo cameras) and keeps
  the seed until tic 2232 (evidence 1c).

If tic 0 is not equal, stop and report which column differs. Do not add a mask.

## M1-07 Restore the demo cameras

- Kind: fix
- Depends: M1-06
- Traces: may change: sector effector 27 turns again, so sprite fields differ from tic 1
- Acceptance: `python3 tools/trace/port.py 1.5/demo1 --equal-tics 1816`
- Runs on: data

`G/actors.c:6728-6730` has the condition of the camera code replaced by `0` (`FIX_00013`). Restore
2003: `ACTORS.C:6709`. Show first that `port.py 1.5/demo1 --equal-tics 2` fails. After the change
DEMO1 is equal up to tic 1816, where the next issue starts.

## M1-08 Give FindDistance2D its early returns

- Kind: fix
- Depends: M1-07
- Traces: may change: a sprite's `xvel` at DEMO1 tic 1816 becomes 273 as on DOS
- Acceptance: `python3 tools/trace/port.py 1.5/demo1 && python3 tools/trace/port.py 1.5/demo2 --equal-tics 1075`
- Runs on: data

`G/global.c:456`: the original MACT routine returns early when a component is zero, EXE 1.5 0xa41c9
to 0xa41d5. MACT has no source: put the disassembly of the whole routine in the pull request and
write the C from it. Read `FindDistance3D` in the EXE the same way and report what you find; change
it only if the disassembly differs from the tree.

## M1-09 Reproduce the unset local of movestandables

- Kind: fix
- Depends: M1-08
- Traces: may change: a SIDEBOLT sprite's translucency bit at DEMO2 tic 1075
- Acceptance: `sh -c 'for d in demo1 demo2 demo3; do python3 tools/trace/port.py 1.5/$d || exit 1; done'`
- Runs on: data

The original reads the local `l` before writing it (2003: `ACTORS.C`, SIDEBOLT1 case,
`if(l&1) s->cstat ^= 2`). In the 1.5 EXE `l` is `[esp+8]` of `movestandables`, read at 0x2c598;
that stack slot is the loop index of `moveeffectors`, last written at 0x38baf with a negative
value. The tree forces `l=0` at `G/actors.c:1519`.

Write the value as explicit, named code with a comment citing both addresses: `l` starts at -1 on
entry for 1.5. Do not rely on an uninitialised variable. Not proven and to be stated in the pull
request: that no call between the two functions leaves another value in that slot. 1.3D has another
frame (`sub esp,0x34`) and is not part of this issue.

## M1-10 Trace test in CTest and on the runner

- Kind: non-simulation
- Depends: M1-09
- Traces: unchanged
- Acceptance: `ctest --test-dir build -L retail --output-on-failure`
- Runs on: data

Goal: the gate. From here on a pull request is checked by one command.

- CMake adds one test per 1.5 line of `tests/corpus.txt`, named `trace_NAME`, label `retail`, each
  running `tools/trace/port.py NAME`.
- With `DN3D_GAMEFILES` unset the tests fail with a message. They never skip.
- `.github/workflows/retail.yml` on `[self-hosted, dn3d-data]`: push to `master` and
  `workflow_dispatch` only, no `pull_request` trigger, actions pinned by commit as in
  `oracle-preflight.yml`. Steps: preflight, build, `ctest -L unit`, `ctest -L retail`.
- `.github/workflows/oracle.yml`, same runner: weekly and `workflow_dispatch`. Steps: preflight,
  `mkboot.sh`, `regen.sh --check`.
- No log or artefact of either workflow may hold a raw dump or a frame.
- The runner image (`tools/ci-runner/Containerfile`) has no SDL 1.2 development package; add it.
  The owner must run `tools/ci-runner/install.sh` again before `retail.yml` can pass: ask in the
  pull request.

## M1-11 Untimed playback under test

- Kind: non-simulation
- Depends: M1-10
- Traces: unchanged
- Acceptance: `sh -c 'ctest --test-dir build -L retail --output-on-failure && timeout 60 python3 tools/trace/port.py 1.5/demo2'`
- Runs on: data

Demo playback follows the wall clock: 3936 tics take 131 seconds. With `DN3D_UNTIMED=1` in the
environment the game clock advances exactly one tic per pass of the playback loop, one frame is
still drawn per tic, and nothing sleeps. `port.py` sets it. The change is in the timer sampling,
not in simulation code. The traces must not move, and DEMO2 must finish inside 60 seconds.

## M1-12 Replays of the shipped inputs on other maps

- Kind: non-simulation
- Depends: M1-11
- Traces: unchanged
- Acceptance: `sh -c 'sh tools/oracle/regen.sh --check && python3 tools/trace/status.py --check'`
- Runs on: data

The shipped demos execute about half of the simulation code. The EXE accepts a demo whose header
names another map (bytes 5 and 6: volume, level), so each input stream is a test on every map.

- `tests/corpus.txt` gains `1.5/demoN@ExLy` for the three 1.5 demos on each of the 41 maps of the
  1.5 GRP, except each demo's own map: 120 lines. `regen.sh` and `port.py` make the derived demo in
  a temporary directory and delete it. It is never stored.
- Commit the 120 DOS traces in short form.
- CTest label `replay` for them.
- `tools/trace/status.py`: run the port on every corpus line that is not a shipped demo and print
  `NAME equal` or `NAME TIC` for the first divergence. `tests/corpus-status.txt` holds that
  output. `--check` passes when the file is still true. `--improved BASE` passes when it is true, no
  line is worse than in commit `BASE`, and at least one is better.
- Do not fix a divergence here and do not mask it. Each one becomes an issue of M3; M3 ends when
  every line says `equal`.

## M1-13 Coverage of changed lines

- Kind: non-simulation
- Depends: M1-12
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/check/covered.py --self-test && python3 tools/check/covered.py HEAD~1 HEAD'`
- Runs on: data

A refactor of simulation code must show that the corpus executes every line it changed.

- `tools/check/simfiles.txt`: the simulation files (`Game/src/actors.c`, `player.c`, `sector.c`,
  `gamedef.c`, `premap.c`, `game.c`, `global.c`, `Engine/src/engine.c`, and what they include).
- `tools/check/covered.py BASE HEAD`: build `HEAD` with `--coverage` in `build-cov`, play every
  corpus line that `tests/corpus-status.txt` calls equal plus the shipped demos, read gcov, take the
  lines `git diff -U0 BASE HEAD` changed in simulation files. Exit 0 when each executable one ran
  at least once; otherwise print them and exit 1.
- `--self-test`: canned gcov text and a canned diff, one covered case and one uncovered.
- Also print the per-file percentages, to compare with evidence 1c.

## M1-14 Identical-code check for renames

- Kind: non-simulation
- Depends: M1-05
- Traces: unchanged
- Acceptance: `sh tools/check/bincmp.sh --self-test`
- Runs on: any

`tools/check/bincmp.sh BASE HEAD`: build both commits in temporary worktrees with the same flags,
`-g0` and `-ffile-prefix-map`, then compare the code and data sections of every object. Exit 0 when
all are equal. `--self-test` makes two throwaway commits in a temporary clone: renaming a static
function passes, changing a constant fails. `assert` prints file and line, so a rename that moves
lines changes the data: say so in the output when only line numbers differ.

## M1-15 Baselines for warnings and long functions

- Kind: non-simulation
- Depends: M1-05
- Traces: unchanged
- Acceptance: `python3 tools/check/baseline.py --check`
- Runs on: any

AGENTS.md lets two counts only fall: warnings per original file, and functions over 70 lines.

- `tools/check/baseline.py`: compile each file under `Engine/src` and `Game/src` with
  `-Wall -Wextra -Wpedantic -Wconversion -fsyntax-only` and count warnings per file; count functions
  over 70 lines per file.
- `tools/check/baseline.json` holds both. `--check` exits 1 when any count is above it. `--update`
  rewrites it and refuses to raise a count.

## M1-16 Convergence check against the 1.5 source text

- Kind: non-simulation
- Depends: M1-05
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/check/converge.py --self-test && python3 tools/check/converge.py --check'`
- Runs on: any

A simulation file has converged when its diff against the reconstructed 1.5 source holds only
allowlisted hunks (AGENTS.md, section 5).

- `tools/check/fetch_refs.sh`: clone gamesrc-ver-recreation/duke3d at commit `fdb214c` into
  `build/refs/recon`. Not committed.
- `tools/check/converge.py FILE...`: resolve the conditionals of the reference for the 1.5 build
  (`APPVER_DN3DREV` is `AV_DR_DN3D15`; `WW2`, `NAM`, `EDUKE` and the like undefined), normalise
  whitespace and type spelling on both sides (`long` against `int32_t` is not a hunk), diff function
  by function. A hunk is allowed when `tools/check/allowlist/FILE.txt` lists its hash with one of
  the five reasons of AGENTS.md, section 5. Print the others.
- `--count` writes `tools/check/converge.json`, the number of unlisted hunks per file. `--check`
  exits 1 when a number rose. `--all` exits 0 only when every number is 0; that is M3's exit.
- `--self-test`: a reference and a file made in a temporary directory; an allowlisted hunk passes,
  an unlisted one fails, a type respelling is not a hunk.
