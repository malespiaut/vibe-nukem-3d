# M5 Drawing and screens, 1.5 and 1.4

Exit test: `sh -c 'python3 tools/frame/status.py --all-equal && ctest --test-dir build -L "frames|palettes" --output-on-failure'`

Every frame named in `tests/frames.txt` has the palette indexes and colours of the same frame of
the EXE: the 95 demo frames of 1.5 and the 14 of 1.4 measured in `docs/evidence/README.md` (1c, 1e),
the menus, the 2D screens. The start-up palettes come in the EXE's order. 320x200 only.

A frame dump is game data and is never stored. The repository holds one line per frame: its two
checksums.

## M5-01 Frame hashes from the EXE

- Kind: non-simulation
- Depends: M1-10
- Traces: unchanged
- Acceptance: `sh tools/oracle/regen.sh --check --frames`
- Runs on: data

Move frame capture from `tools/tracespike/dostrace.py` into the oracle: the clock held at a tic
boundary, the per-frame leftovers reset, the C library `rand()` state set to 1 before each redraw,
key lists, the second redraw taken, the screen with no demo (evidence 1c, "Pixel comparison").
`tests/frames.txt`: `NAME TIC [KEYS]` per frame; start with the 27 + 68 frames of 1.5 and the 14 of
1.4. `tests/frames/NAME.txt` gets `TIC crc32(indexes) crc32(palette entries in use)`. With `--frames`,
`regen.sh` regenerates and compares them. Traces taken with capture on must equal those without.

## M5-02 Frame test on the port, and the EXE's rand()

- Kind: non-simulation
- Depends: M5-01, M2-04
- Traces: unchanged
- Acceptance: `sh -c 'ctest --test-dir build -L unit --output-on-failure && python3 tools/frame/status.py --check'`
- Runs on: data

- `Game/src/crand.c`: the EXE's C library generator, `state = state * 1103515245 + 12345`, result
  `(state >> 16) & 0x7fff` (EXE 1.5 0xaa3ef). Every `rand()` call of the game goes to it, where it
  stands. Unit test: the first five values from state 1.
- The capture of M2-04 holds that state as the oracle does and writes the two checksums.
- `tools/frame/port.py NAME TIC`: exit 0 when the port's line equals the EXE's. On a mismatch it may
  write both pictures to a temporary directory for the developer; never into the repository or a log.
- `tools/frame/status.py`: `tests/frame-status.txt`, `--check`, `--improved BASE`, `--all-equal`, as
  `tools/trace/status.py`. Expected at first: 13 of the first 27 equal (evidence 1c).
- CTest label `frames`: one test per frame that `tests/frame-status.txt` calls equal.
- `tests/selfframes.txt` and its label go.

Known since the review of pull request 198 (M3-01), not looked into. The port built by Clang
draws 5 of the 901 frames of `1.5/demo1` otherwise than the port built by GCC, in the indexes
alone, at tics 492, 738, 1197, 1875 and 2490; the frames of `1.5/demo2` and `1.5/demo3` and the
traces of the 124 lines are the same. It follows one object: the Clang build linked with
`engine.c.o` of the GCC build draws the frames of `tests/selfframes/1.5/demo1.txt`, which were
written from a GCC build; `engine.c` compiled by Clang at `-O0` and at `-O1` draws as its
`-O2` build. A lead of the review, not tested: pointers cut to 32 bits, through `FP_OFF`
at `E/engine.c` 1866, 3062, 3108, 4777 and 8941 and by a cast of `globalpalwritten` to
`int32_t` at 694 (lines of `14966bc`). Which of the two builds draws
those frames as the EXE does is not known: no frame of the port is held against the EXE yet.
This issue's frame test runs on both builds, `build` and `build-clang`; a frame that the two
draw differently is not called equal before both equal the EXE, and the cause is found here
or in the issue of M5-04 to M5-07 whose frame shows it.

## M5-03 Rocket launcher expression

- Kind: drawing
- Depends: M5-02
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/frame/port.py 1.5/demo1 1800 && python3 tools/frame/port.py 1.5/demo1 2600 && python3 tools/frame/status.py --improved origin/master'`
- Runs on: data

`G/player.c`, `displayweapon`: the tree has `sintable[(768+(((*kb)<<7)&2047))]`, the original
`sintable[(768+((*kb)<<7)&2047)]` (2003: `PLAYER.C:1420`), which reads past the table while the
launcher fires. Restore it, with the read past the 2048 entries as explicit code: find in the EXE
what lies after `sintable[]`. If M3-15 already restored the text, this issue is the explicit read.

## M5-04 Floor and ceiling spans as the assembly draws them

- Kind: drawing
- Depends: M5-02
- Traces: unchanged
- Acceptance: `python3 tools/frame/status.py --improved origin/master`
- Runs on: data

`hlineasm4` (`E/draw.c:57`; `KEN: A.ASM:169-316`): exact texture coordinates only for spans of 8
pixels or fewer and for the 1 to 3 pixels before a 4-byte aligned address; after that the x integer
bits ride in the low byte of the y register (evidence 1c, cause 2). The alignment is that of the
pixel's address in the DOS frame buffer (1.5: 0x18c8038), computed from that address and the index,
never from a host pointer. `tools/tracespike/port-trace.patch` has a register-exact model that
proves the cause; write the port's own.

## M5-05 Wall columns four at a time

- Kind: drawing
- Depends: M5-02
- Traces: unchanged
- Acceptance: `python3 tools/frame/status.py --improved origin/master`
- Runs on: data

`vlineasm4` (`E/draw.c:403`; `KEN: A.ASM:600-745`): four texture positions packed in three
registers; columns 0 and 2 lose the low 9 bits of position and step, columns 1 and 3 keep 16
fraction bits, and `vplce[]` is written back in that form (evidence 1c, cause 3).

## M5-06 Edge arrays two columns per write

- Kind: drawing
- Depends: M5-02
- Traces: unchanged
- Acceptance: `python3 tools/frame/status.py --improved origin/master`
- Runs on: data

`qinterpolatedown16short` (`E/fixedPoint_math.c:49`; `KEN: PRAGMAS.H:1539`; EXE 1.5 0x6e6a8): two
columns per 32-bit write, the first value not masked, so a negative first value takes 1 from the
second. Pairs start at 4-byte aligned DOS addresses: `uplc` 0x1b9e64, `dplc` 0x1b8564, `uwall`
0x1b3c64, `dwall` 0x1bf3e4 (evidence 1c, cause 4). Alignment from those addresses and the index.

## M5-07 Reads past a tile or table

- Kind: drawing
- Depends: M5-04, M5-05, M5-06
- Traces: unchanged
- Acceptance: `python3 tools/frame/status.py --check`
- Runs on: data

On DOS a read past the end of a tile returns what the art cache holds there (evidence 1c, cause 5:
1.5 DEMO3 tic 2000, pixel (240,129), tile 672). The port makes each such read explicit and returns
a fixed value. `tests/frames/NAME.txt` may carry, after a frame's checksums, the list of pixels that
depend on such a read; the frame test compares all other pixels. The list for that frame holds that
one pixel. Adding a pixel to a list needs the EXE address of the read in the pull request.

## M5-08 Main menu with its seven entries

- Kind: drawing
- Depends: M5-02
- Traces: unchanged
- Acceptance: `python3 tools/frame/status.py --improved origin/master`
- Runs on: data

The EXE's main menu has NEW GAME, PLAY ON TEN, OPTIONS, LOAD GAME, HELP, CREDITS, QUIT; the tree has
six on other rows (6423 pixels). Restore 2003 `MENUES.C`. Choosing PLAY ON TEN shows what the EXE
shows ("YOU MUST BE IN WINDOWS 95 TO PLAY ON TEN / PRESS ANY KEY..."); add that frame. The cursor
moves at every press as `probe` does (2003: `MENUES.C:747`), not after a release (`FIX_00060`,
`G/menues.c:826`).

## M5-09 The original options menus; xDuke's interface removed

- Kind: drawing
- Depends: M5-08
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/frame/status.py --improved origin/master && ! ls Game/src/console.c Game/src/cvars.c Game/src/cvar_defs.c 2>/dev/null'`
- Runs on: data

The options menu is xDuke's (27869 pixels). Restore the original options, sound, parental lock and
save menus from 2003 `MENUES.C` and add a frame of each to `tests/frames.txt`. Delete the console,
the cvars and the built-in key and video menus.

Found by M2-15, settled when this issue is brought to standard: the video size feeds the
simulation (`ps[p].loogiex[x] = TRAND%xdim;`, `RECON: ACTORS.C:2743-2744`, and both fields are in
the trace), and the video menu (`G/menues.c:3173`) is what changes it in a running game. Which
sizes are vanilla's no source decides: `RECON: GAMEDEFS.H:130-156` names 7 screen-buffer sizes and
13 VESA sizes that nothing else of RECON reads; what the 1.5 EXE takes from `DUKE3D.CFG` is read
from the EXE. Until then the port's list is the five sizes of M2-15.

## M5-10 The pixel counter

- Kind: drawing
- Depends: M5-02
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/frame/status.py --check && ! grep -n pixelsAllowed Engine/src/*.c'`
- Runs on: data

`E/draw.c:13`: every pixel drawn decrements `pixelsAllowed`, refilled only by `drawrooms()`
(`E/engine.c:2811`), so a screen with no 3D view goes black after about 22,000 frames. Not in Ken's
source. Remove it.

## M5-11 Converge the drawing and menu code

- Kind: drawing
- Depends: M5-09, M5-10, M3-19
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/check/converge.py Game/src/game.c Game/src/menues.c --zero && python3 tools/frame/status.py --check && ctest --test-dir build -L "retail|replay|own" --output-on-failure'`
- Runs on: data

The rest of `Game/src/game.c` and all of `Game/src/menues.c` against RECON built as 1.5, as M3-14:
in `tools/check/converge.txt` the `game.c` row loses its list and `Game/src/menues.c
build/refs/recon/MENUES.C` is added.
Two things stay out. `getpackets()` and the network menus are left as they are; M10 replaces them.
The CD check (`RECON: GAME.C:7950-7954`, `testcd`) asks the platform layer, which answers that the
disc is present: an allowlisted hunk with the reason "a call into the platform layer".

Found by M2-15 in `Engine/src`, owned by nothing yet, settled when this issue is brought to
standard: mode setting is not the engine's (`getvalidvesamodes` sets `vidoption = 1`,
`_setgamemode` returns 0 always, so the fallback of `G/game.c:8333-8341` never runs, and there is
no early return for an unchanged mode, `KEN: ENGINE.C:2080-2081`); `printext256` shows a frame in
the middle of drawing (`_updateScreenRect`, `E/engine.c:7725`, where `KEN: ENGINE.C:6165-6192`
has no such call).

## M5-12 Start-up palettes and fades

- Kind: non-simulation
- Depends: M5-01
- Traces: unchanged
- Acceptance: `ctest --test-dir build -L palettes --output-on-failure`
- Runs on: data

From `tools/tracespike/palseq.py`: the oracle logs every palette the EXE writes to the VGA DAC from
start-up through the logos into DEMO1, 200 tics; `tests/palettes/1.5.txt` holds one checksum per
palette, repeats dropped. The port logs the palettes it sets (`DN3D_PALLOG`). CTest label
`palettes`: the two lists are equal from the first shared palette on. Known: 1.5 writes no palette
before its first frame, the tree writes one (evidence 1a); remove that for 1.5.

Found by M2-15, owned by nothing yet, settled when this issue is brought to standard: on DOS a
palette shows when it is written to the DAC (`KEN: VES2.H:706-732`), in the port with the next
shown frame; and `palto` (`G/menues.c:4142`) lacks the wait of one retrace before each step
(`RECON: MENUES.C:3179-3180`, `limitrate`). So a loop of fades shows no steps. This issue compares
the lists of palettes, not when they show.

## M5-13 The 2D screens not compared yet

- Kind: drawing
- Depends: M5-11
- Traces: unchanged
- Acceptance: `python3 tools/frame/status.py --improved origin/master`
- Runs on: data

Add frames of the logo and title screens, the bonus screens, the overhead map, the load and save
menus with one save present, the help and credits pages and the quit prompt to `tests/frames.txt`,
with their EXE checksums, and make the port equal on each. One pull request per screen that needs
a code change; screens that are already equal may share one.

Known since M3-07 was brought to standard (2026-12-13), not looked into: in the screen after
the last level of the first episode, `dobonus` reads `bossmove[t+2]` with `t` up to 30 on an
array of 30 (`RECON: GAME.C:9534` and `9579`; `Game/src/game.c` 9662 and 9707 on `7caad98`).
What lies after the array on the stack of `dobonus` in the 1.5 EXE was not read; the tree
reads past its own array there. `dobonus(0)` is called by `main` alone (`RECON:
GAME.C:8447`), so no trace shows it. The frame of that screen, which this issue adds, shows
it or does not; where it does, the read becomes explicit code that cites the EXE address,
as M3-07 did for `sprite[-1]`.

## M5-14 1.4 screens and start-up

- Kind: drawing
- Depends: M4-01, M5-12, M5-13
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/frame/status.py --improved origin/master && ctest --test-dir build -L palettes --output-on-failure'`
- Runs on: data

The 1.4 code differs from 1.5 outside the simulation (`RECON:`, conditionals on `AV_DR_DN3D15` and
`AV_DR_DN3DGPLSRC`: `displayrooms` 8, `main` 7, `getnames` 6, `enterlevel` 5, `Startup` 3, `Logo` 2
and others; evidence 1e). Add each as a run-time branch citing the 1.4 EXE address. Add the 1.4
frames of the screens of M5-08, M5-09 and M5-13 and `tests/palettes/1.4.txt`.

## M5-15 The renderer holds no pointer in 32 bits, and -no-pie goes

- Kind: drawing
- Depends: M3-09, M3-22, M5-04, M5-05, M5-06
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ! readelf -h build/duke3d | grep -q "EXEC " && ctest --test-dir build -L "unit|retail|replay|own|selfframes" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Filed on 2026-12-13, when M3-09 was brought to standard; to be brought to standard itself
before it starts. The program is linked with `-no-pie` because code keeps pointers in 32-bit
integers. M3-09 takes the CON words out of that and M3-22 SE 21; the renderer is left.
`FP_OFF` of `Engine/src/platform.h` is `((int32_t)(x))`; `Engine/src/engine.c` has 11 uses of
it and 26 casts `(int32_t)(intptr_t)` (`grep -c`, at `bd95553`). From the drafting agent of
M3-09: GCC counts 17 casts `of different size` in that file; a copy of the change of M3-09
linked without `-no-pie` ends at a segmentation fault at start in `clearbufbyte`, called by
`initfastcolorlookup`, and 129 of 159 tests fail; with that one cast moved by hand the stop
moved to the next. M2-20 gives the Windows program a fixed image base for the same reason.
The sentence of M1-05 that M3-09 removes `-no-pie` is this issue's.

To measure first: the casts by file once M5-04 to M5-06 have rewritten the drawers; which of
them the frame test reaches; the lines of `CMakeLists.txt` that carry `-no-pie` and the image
base of the Windows build; what a macOS build needs, where no address fits 32 bits.
