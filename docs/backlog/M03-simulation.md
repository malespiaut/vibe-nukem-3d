# M3 Vanilla 1.5 simulation

Exit test: `sh -c 'python3 tools/check/converge.py --all && python3 tools/trace/status.py --all-equal && for b in build build-clang build-uchar build-mingw; do ctest --test-dir $b -L "retail|replay|own" --output-on-failure || exit 1; done'`

Every simulation file equals the reconstructed 1.5 source apart from allowlisted hunks, and the
port equals the 1.5 EXE on the shipped demos, on their replays over all maps and on the project's
own demos, built with GCC, with Clang, with unsigned `char`, and for Windows.

## M3-01 Clang in the trace test, krand calls in the EXE's order

- Kind: fix
- Depends: M1-10
- Traces: may change: only in Clang builds, which diverge today at DEMO1 tic 59; GCC traces stay equal
- Acceptance: `sh -c 'cmake -B build-clang -S . -DCMAKE_C_COMPILER=clang && cmake --build build-clang -j && ctest --test-dir build-clang -L retail --output-on-failure && ctest --test-dir build -L retail --output-on-failure'`
- Runs on: data

C leaves the order of argument evaluation open. 27 lines pass two or more `krand()` calls to one
call, and `RANDOMSCRAP` (15 uses) passes four; GCC evaluates right to left as the EXE does, Clang
left to right (evidence 1c, "Compiler dependence"). Put each call into a local first, in the EXE's
order, one side effect per statement. For the lines no demo runs, the pull request shows the EXE's
order from the disassembly. `tools/tracespike/port-evalorder.patch` is the proof of cause, not the
fix. `retail.yml` gains the Clang build; the runner image gains `clang`, and the owner runs
`tools/ci-runner/install.sh` again.

`CMakeLists.txt` passes `-fno-aggressive-loop-optimizations` to every compiler, and Clang stops
on it (`unknown argument`, seen in the review of M1-20). Pass it to GCC only. Then
`CC=clang python3 tools/check/baseline.py --print` runs on the tree; say what it counts.

## M3-02 Demo maker

- Kind: non-simulation
- Depends: M1-12
- Traces: unchanged
- Acceptance: `sh -c 'python3 -m unittest discover -s tools/trace -p "test_mkdemo.py" && sh tools/oracle/regen.sh --check --only own/walk && python3 tools/trace/port.py own/walk'`
- Runs on: data

`tools/trace/mkdemo.py SCRIPT OUT`: a text script of inputs per tic (bits, forward, strafe, turn,
look) becomes a 1.5 `.DMO`: the header of 2003 `GAME.C` `opendemowrite`, then the input records
through Ken's `dfwrite` compression (`tools/tracespike/savdec.py` has the decoder). The script is
the project's own and is committed under `tests/demos/`; the `.DMO` is made at test time.
First demo: `tests/demos/walk.txt`, E1L1, 600 tics of walking and firing. Corpus line `own/walk`,
CTest label `own`. The DOS EXE must play it: its trace is committed like the others.

## M3-03 Demos that reach the four altered lines of actors.c

- Kind: non-simulation
- Depends: M1-13, M3-02
- Traces: unchanged
- Acceptance: `python3 tools/check/covered.py --reached Game/src/actors.c:1296 Game/src/actors.c:1474 Game/src/actors.c:1572 Game/src/actors.c:1667`
- Runs on: data

The tree deleted three `IFMOVING;` statements (2003: `ACTORS.C:1277, 1553, 1648`) and changed a
precedence (`ACTORS.C:1455`). No shipped demo runs those lines. Add `--reached FILE:LINE...` to
`covered.py`: exit 0 when the corpus executes each line. Look at the replays first; where none
reaches a line, add a demo script that does (cranes, a falling object). Each new line of the corpus
gets its DOS trace and its line in `tests/corpus-status.txt`, which will show a divergence. Do not
fix it here.

## M3-04 Restore the three IFMOVING statements

- Kind: fix
- Depends: M3-03
- Traces: may change: movement of the sprites those statements govern, on the corpus lines of M3-03
- Acceptance: `python3 tools/trace/status.py --improved origin/master`
- Runs on: data

`G/actors.c:1296, 1572, 1667` against 2003: `ACTORS.C:1277, 1553, 1648`. Put them back.

## M3-05 Restore the precedence in movefallers

- Kind: fix
- Depends: M3-03
- Traces: may change: `xvel` of falling sprites on the corpus line of M3-03
- Acceptance: `python3 tools/trace/status.py --improved origin/master`
- Runs on: data

`G/actors.c:1474` has `(32+(TRAND&63))`; the original is `(32+TRAND&63)` (2003: `ACTORS.C:1455`).

## M3-06 The other unset locals

- Kind: fix
- Depends: M3-02
- Traces: may change: wherever `q` or `j` is read before it is written
- Acceptance: `sh -c 'ctest --test-dir build -L retail --output-on-failure && python3 tools/trace/status.py --check'`
- Runs on: data

The tree gives `q` (`G/actors.c:4930`) and `j` (`G/sector.c:551`) the value 0; the original leaves
them unset. For each: find the stack slot in the 1.5 EXE and what wrote it last, as was done for
`l` (M1-09), and write the value as explicit code citing the addresses. If the value depends on the
caller, say which callers and stop if they disagree. A demo that reaches the read goes in first.

## M3-07 Reads out of range made explicit

- Kind: fix
- Depends: M3-02
- Traces: may change: wherever the original reads past an array and the tree does not
- Acceptance: `sh -c 'ctest --test-dir build -L retail --output-on-failure && python3 tools/trace/status.py --check'`
- Runs on: data

Four places: the guards the tree added at `G/sector.c:886` and `G/sector.c:2715`, the `sprite[-1]`
read (`G/game.c:4424-4430`, 2003: `GAME.C:3942`), the `bossmove` over-read (`G/game.c:9793`). For
each, read in the 1.5 EXE which memory the access reaches (the address of the array and of what
lies beside it) and write that as named code: the neighbour's value, not a host out-of-range read.

## M3-08 CON compiler as the original

- Kind: fix
- Depends: M1-10
- Traces: unchanged: the trace turns script pointers into indexes, and names are not simulation state
- Acceptance: `python3 tools/trace/script.py 1.5`
- Runs on: data

Three departures (evidence 1a, 1c): `gamestartup` leaves `script[]` two words short (2003:
`GAMEDEF.C:1399`); on Unix the tree keeps the CR of every volume, skill and level name and cuts one
byte, not two, at the end of a CON file (`G/gamedef.c:1158, 1185, 1215, 1251, 1571`; 2003:
`GAMEDEF.C:1135, 1158, 1184, 1216, 1503`). `tools/trace/script.py VERSION`: the oracle reads
`script[]` and the name tables from the EXE's memory after start-up, the port writes its own with
`DN3D_SCRIPT=FILE`; pointers become word indexes on both sides; exit 0 when equal.

## M3-09 CON words are 32-bit indexes

- Kind: refactor
- Depends: M1-13, M3-08
- Traces: unchanged
- Acceptance: `sh -c 'cmake --build build -j && ! readelf -h build/duke3d | grep -q "EXEC " && ctest --test-dir build -L "retail|replay" --output-on-failure && python3 tools/trace/script.py 1.5 && python3 tools/check/covered.py origin/master HEAD'`
- Runs on: data

The tree keeps host pointers in 32-bit script slots and so links only as a non-PIE program
(`G/gamedef.c:486, 631, 789, 843, 1020, 1101, 1588`; read back at `1769, 1901, 2040, 2227, 2582` and
`G/game.c:5905, 5953`). Store what the EXE stores, a 32-bit word, holding a word index where the
EXE holds an address, with the flag array the savegame code already has (2003: `MENUES.C:586-599`).
`hittype[].temp_data` follows. Remove `-no-pie`.

Known before it starts: the renderer keeps pointers in 32 bits too (`FP_OFF`,
`E/unix_compat.h:28`, and the 26 casts to `int32_t` that M2-02 made visible in
`E/engine.c`; evidence 1a). No issue has them yet, and a program linked without `-no-pie`
cannot run before they are gone.

## M3-10 Version from the data, not from guesses

- Kind: non-simulation
- Depends: M1-10
- Traces: unchanged
- Acceptance: `sh -c 'cmake --build build -j && ctest --test-dir build -L "unit|retail" --output-on-failure'`
- Runs on: data

`Game/src/version.c`: the version is an enum chosen from the sha1 of the GRP (the four in
`tools/ci-runner/preflight.sh` plus shareware 1.3D later), with a command-line switch to force it.
Remove xDuke's identification by CRC and by compiled CON size and its question on standard input
(`G/gamedef.c:1585-1637`, `FIX_00022`). Unknown data: refuse with a message. Unit test on the table.

## M3-11 Demo files in the 1.5 format, both ways

- Kind: fix
- Depends: M3-02, M3-10
- Traces: unchanged: the shipped demos already take the original path
- Acceptance: `sh tools/oracle/roundtrip.sh 1.5 own/walk`
- Runs on: data

The tree writes demos with `BYTEVERSION` 119 and a GRP checksum block, and accepts several versions
(`FIX_00015`, `FIX_00080`; `G/game.c:8618-8756`). Read and write `BYTEVERSION` 117 only, as 2003
`extras/` `GAME.C` does. `DN3D_INPUT=SCRIPT` makes the port take its inputs from a demo script and
record. `tools/oracle/roundtrip.sh`: the port records `own/walk`, the DOS EXE plays that file, the
two traces are equal.

## M3-12 Input bits and player fields xDuke added

- Kind: fix
- Depends: M1-16, M3-11
- Traces: unchanged: demos of version 116 and 117 are already routed around these additions
- Acceptance: `sh -c 'ctest --test-dir build -L "retail|replay|own" --output-on-failure && python3 tools/check/converge.py --check'`
- Runs on: data

Remove `FIX_00012` (weapon auto-switch flag, input bit 7), `FIX_00023` and `FIX_00039` (auto-aim in
the player record, bit 6), `FIX_00040` (toggle handling in `cheatkeys`), with the code paths that
tested the demo version to avoid them. Cite the 2003 lines given in
`docs/evidence/1a-departures.md` for each.

## M3-13 Map load leaves memory as the original does

- Kind: fix
- Depends: M1-27
- Traces: may change: the sprite `filler` byte stops being masked and must equal DOS
- Acceptance: `sh -c 'sh tools/oracle/regen.sh --check && ctest --test-dir build -L "retail|replay" --output-on-failure'`
- Runs on: data

The tree clears `sprite[]`, `sector[]` and `wall[]` before loading a map (`FIX_00058`,
`E/engine.c:3194`); Ken's `loadboard` does not, and the CON compiler parks label text in `sprite[]`
(2003: `GAME.C:7108-7109`), which is what the unused `filler` byte holds on DOS. Remove the
clearing, reproduce the parking, drop the `filler` mask from `docs/trace-format.md`, the library
and `trace.c`, and regenerate the reference traces. A stronger check, not a weaker one.

## M3-14 Converge actors.c

- Kind: fix
- Depends: M1-16, M3-04, M3-05, M3-12
- Traces: may change: only where a line the tree had altered runs; each is listed with its RECON line
- Acceptance: `sh -c 'python3 tools/check/converge.py Game/src/actors.c --zero && ctest --test-dir build -L "retail|replay|own" --output-on-failure'`
- Runs on: data

Make `Game/src/actors.c` equal to RECON `ACTORS.C` built as 1.5. Every remaining hunk is on
`tools/check/allowlist/actors.c.txt` with one of the five reasons. No rename, no reformatting, no
split. `--zero` exits 0 when the file has no unlisted hunk. The tree's comment on the SIDEBOLT1
line, "l not defined here. Line is met in 2nd demo with l = 0", goes: since M1-09 `l` is -1
there, and `converge.py` does not compare comments.

## M3-15 Converge player.c

- Kind: fix
- Depends: M1-16, M3-12
- Traces: may change: only where a line the tree had altered runs; each is listed with its RECON line
- Acceptance: `sh -c 'python3 tools/check/converge.py Game/src/player.c --zero && ctest --test-dir build -L "retail|replay|own" --output-on-failure'`
- Runs on: data

As M3-14, for `Game/src/player.c` against RECON `PLAYER.C`. The drawing half of the file
(`displayweapon` and the rest) converges here too; its pixels are M5's.

## M3-16 Converge sector.c

- Kind: fix
- Depends: M1-16, M3-07, M3-12
- Traces: may change: only where a line the tree had altered runs; each is listed with its RECON line
- Acceptance: `sh -c 'python3 tools/check/converge.py Game/src/sector.c --zero && ctest --test-dir build -L "retail|replay|own" --output-on-failure'`
- Runs on: data

As M3-14, for `Game/src/sector.c` against RECON `SECTOR.C`.

## M3-17 Converge gamedef.c

- Kind: fix
- Depends: M1-16, M3-02, M3-09, M3-10
- Traces: may change: only where a line the tree had altered runs; each is listed with its RECON line
- Acceptance: `sh -c 'python3 tools/check/converge.py Game/src/gamedef.c --zero && python3 tools/trace/script.py 1.5 && ctest --test-dir build -L "retail|replay|own" --output-on-failure'`
- Runs on: data

As M3-14, for `Game/src/gamedef.c` against RECON `GAMEDEF.C`. The 1.3 constants the tree guesses
(`G/gamedef.c:1380-1477`) and the action address 2048 (`FIX_00093`) go; 1.3D comes back in M8 from
the EXE.

## M3-18 Converge premap.c and global.c

- Kind: fix
- Depends: M1-16, M3-02, M3-10
- Traces: may change: only where a line the tree had altered runs; each is listed with its RECON line
- Acceptance: `sh -c 'python3 tools/check/converge.py Game/src/premap.c Game/src/global.c --zero && ctest --test-dir build -L "retail|replay|own" --output-on-failure'`
- Runs on: data

As M3-14. `FIX_00080` (weapon order copied from the local config into every player,
`G/premap.c:1136-1147`) goes.

## M3-19 Converge the simulation half of game.c

- Kind: fix
- Depends: M1-16, M3-11, M3-13
- Traces: may change: only where a line the tree had altered runs; each is listed with its RECON line
- Acceptance: `sh -c 'python3 tools/check/converge.py Game/src/game.c --zero && ctest --test-dir build -L "retail|replay|own" --output-on-failure'`
- Runs on: data

As M3-14, for the functions of `Game/src/game.c` that `domovethings()` reaches plus demo reading and
writing: list them in `tools/check/game-sim.txt` (`spawn`, `domovethings`, `moveloop`, `playback`,
`opendemoread`, `record` and the rest) and add the row `Game/src/game.c build/refs/recon/GAME.C
tools/check/game-sim.txt` to `tools/check/converge.txt` (M1-16), with its count in
`tools/check/converge.json`. The drawing and menu functions of the file converge in M5.

`converge.py --check` learns one thing first, tested by its `--self-test`: a file with a count in
`converge.json` that is no row of `converge.txt` is exit 1. The review of M1-16 removed a row and
the check still passed.

## M3-20 Engine simulation functions against the 1996-11-12 engine

- Kind: fix
- Depends: M1-16, M2-02, M3-02, M3-19
- Traces: may change: only where a line the tree had altered runs; each is listed with its reference line
- Acceptance: `sh -c 'python3 tools/check/converge.py Engine/src/engine.c --zero && ctest --test-dir build -L "retail|replay|own" --output-on-failure'`
- Runs on: data

The engine reconstruction is `build/refs/recon-build` (M1-17); the 1.5 EXE
links its build of 1996-11-12. Converge the functions the simulation calls (`clipmove`, `getzrange`,
`hitscan`, `updatesector`, `krand`, `movesprite`'s callees, `setsprite`, `insertsprite`, `cansee` and
the rest; list them in `tools/check/engine-sim.txt`, and add the row `Engine/src/engine.c
build/refs/recon-build/ENGINE.C tools/check/engine-sim.txt` to `tools/check/converge.txt`). Evidence
1a found them token-identical to Ken's text apart from types, so few hunks are expected.

## M3-21 Traces on a Windows build and with unsigned char

- Kind: fix
- Depends: M2-05, M3-01
- Traces: may change: only in the two new builds; the GCC and Clang traces on Linux stay equal
- Acceptance: `sh -c 'ctest --test-dir build-uchar -L retail --output-on-failure && ctest --test-dir build-mingw -L retail --output-on-failure && ctest --test-dir build -L retail --output-on-failure'`
- Runs on: data

Retail data never reaches a Windows or macOS machine, so two more builds run on the local runner:

- `build-uchar`: GCC with `-funsigned-char`. Watcom's `char` is unsigned; the host's is signed on
  x86 and on Apple's ARM, unsigned on other ARM systems.
- `build-mingw`: cross-compiled with MinGW-w64 and run under Wine. `long` is 32 bits there and 64
  on Linux.

Where a trace differs, a type is wrong: give the value the width and sign the EXE gives it, citing
the instruction. `retail.yml` gains both builds; the runner image gains `mingw-w64` and `wine`, and
the owner runs `tools/ci-runner/install.sh` again. Not covered: the macOS build with retail data.
