# M2 Platform layer and CI on three systems

Exit test: `sh -c 'sh tools/check/ci_green.sh build.yml && ctest --test-dir build -L "retail|selfframes" --output-on-failure'`

The game builds as strict C17 on Linux, macOS and Windows on GitHub's machines, uses SDL3 alone
through one platform layer, and still equals the DOS traces. Sound stays off until M6, network play
is gone until M10.

## M2-01 Types header and refusals

- Kind: non-simulation
- Depends: M1-10
- Traces: unchanged
- Acceptance: `sh -c 'cmake --build build -j && ctest --test-dir build -L unit --output-on-failure'`
- Runs on: any

`Platform/src/types.h`, new-code rules: `u8 i8 u16 i16 u32 i32 u64 i64 f32 f64`, `size`, `usize`,
`uptr`, `b32`, `countof`; the two attribute macros (printf format, must-use result); `assert` that is
always on, prints file and line and aborts; `_Static_assert`s that refuse MSVC, 32-bit hosts and
big-endian hosts. `tests/unit/test_types.c` checks the sizes and that `assert(0)` ends the process
with its message. No existing file includes it yet.

## M2-02 Strict C17 build

- Kind: refactor
- Depends: M1-13
- Traces: unchanged
- Acceptance: `sh -c 'cmake --build build -j && ctest --test-dir build -L retail --output-on-failure && python3 tools/check/covered.py origin/master HEAD'`
- Runs on: data

Remove `-fpermissive` and build with `-std=c17 -Wpedantic -D_DEFAULT_SOURCE`. HEAD has 130 errors
in `Engine/src/engine.c` and 13 in `Game/src/audiolib/multivoc.c` under GCC 14 (evidence 1a, 64-bit).
Fix each with the smallest change that keeps the value computed: a cast or a type, never a new
expression. `G/scriplib.h:193` uses `bool` as an identifier, which newer C forbids; rename it. Lines of `engine.c` no demo runs get
a demo first (AGENTS.md, section 5).

## M2-03 Remove ENet and the network transport

- Kind: non-simulation
- Depends: M1-10
- Traces: unchanged
- Acceptance: `sh -c 'cmake --build build -j && ctest --test-dir build -L retail --output-on-failure && ! grep -rIli enet Engine Game CMakeLists.txt'`
- Runs on: data

Delete `Engine/src/enet/`, `mmulti.c`, `mmulti.cpp`, `mmulti_stable.*`, `mmulti_unstable.h`,
`network.c`, `network.h`. Link `Engine/src/dummy_multi.c`. `getpackets()` and its callers in
`Game/src` are original code and stay. Single player and demo playback only, until M10.

## M2-04 Frame hashes of the port itself

- Kind: non-simulation
- Depends: M1-10, M1-11
- Traces: unchanged
- Acceptance: `ctest --test-dir build -L selfframes --output-on-failure`
- Runs on: data

A net under the platform work: the video change must not move a pixel. `DN3D_FRAME=FILE:TIC,...`
makes the port append `NAME TIC crc32(64000 indexes) crc32(768 palette bytes)` for the frame drawn
after each of those tics, with the clock held as `tools/tracespike/port-trace.patch` does
(`dn3dtrace.c`: `frame_arm`, `dn3d_frame_done`). `tests/selfframes.txt` holds the lines for the 27
frames of evidence 1c, taken from the port as it is. CTest label `selfframes`. These are the port
against itself, not against DOS; M5 replaces them.

## M2-05 SDL3 and video through the platform layer

- Kind: non-simulation
- Depends: M2-01, M2-04
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j && ctest --test-dir build -L "unit|retail|selfframes" --output-on-failure'`
- Runs on: data

CMake fetches SDL3 at a pinned release, checks its sha256, builds it and links it statically.
`Platform/src/plat.h` and `plat_video.c`: the engine hands over a 320x200 8-bit frame and a palette;
the platform converts and scales to 4:3. `Engine/src/display.c` loses every SDL call. Video sizes:
vanilla's list only. The headless mode the tests use stays (`SDL_VIDEODRIVER=dummy`).

## M2-06 Input through the platform layer

- Kind: non-simulation
- Depends: M2-05
- Traces: unchanged
- Acceptance: `sh -c 'cmake --build build -j && ctest --test-dir build -L "unit|retail" --output-on-failure'`
- Runs on: data

`plat_input.c`: SDL events become DOS scan codes in `KB_KeyDown[]`, mouse and joystick deltas.
Sampled once per tic at a fixed point of the loop; no callback writes game state.
`tests/unit/test_input.c` feeds synthetic SDL key events and checks the scan codes for the 101-key
set, including the extended ones. Scaling of mouse and joystick stays as the tree has it; M6-10
reads MACT's from the EXE.

## M2-07 Clock through the platform layer

- Kind: non-simulation
- Depends: M2-05
- Traces: unchanged
- Acceptance: `sh -c 'cmake --build build -j && ctest --test-dir build -L "unit|retail" --output-on-failure'`
- Runs on: data

`plat_clock.c`: `totalclock` counts 120 per second from SDL's monotonic clock, read at fixed points
of the loop. `DN3D_UNTIMED` (M1-11) moves here. `tests/unit/test_clock.c` drives it with a fake
time source: 1 second gives 120, a long stall gives the right total, the count never goes back.

## M2-08 Files through the platform layer

- Kind: non-simulation
- Depends: M2-01
- Traces: unchanged
- Acceptance: `sh -c 'cmake --build build -j && ctest --test-dir build -L "unit|retail" --output-on-failure'`
- Runs on: data

`plat_file.c`: open, read, write, seek, size, and finding a file whatever the case of its name.
`Engine/src/filesystem.c`, `Game/src/config.c` and the demo and savegame code call it and nothing
else. Delete `unix_compat.h`, `win32_compat.h`, `macos_compat.h`, `DbgHelp.h` and what only they
needed. `tests/unit/test_file.c` works in a temporary directory.

## M2-09 Sound off behind the platform interface

- Kind: non-simulation
- Depends: M2-05
- Traces: unchanged
- Acceptance: `sh -c 'cmake --build build -j && ctest --test-dir build -L retail --output-on-failure && ! grep -rIl SDL_mixer Engine Game Platform CMakeLists.txt'`
- Runs on: data

Remove the SDL_mixer stub and `Game/src/midi`. The game links a silent implementation of the calls
`Game/src/sounds.c` makes. What the simulation reads of the sound state keeps the values it has
today with sound off. M6 brings the real mixer.

## M2-10 One build system, licence files in place

- Kind: non-simulation
- Depends: M2-05
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/check/licences.py && cmake --build build -j && ctest --test-dir build -L retail --output-on-failure'`
- Runs on: data

Delete the autotools, Visual Studio and Xcode files. Add `BUILDLIC.TXT` (Ken Silverman's licence)
to the engine directory, the GPL v2 text and the project's linking exception at the root, and the
"modified" notice in every engine file that differs from his release. `tools/check/licences.py`
exits 1 when a source file (C, CMake, Python, shell) under `Platform/`, `tools/` or `tests/` lacks
an SPDX line, or an engine file lacks Ken's three-line notice. Data files carry none.

The SPDX lines are those of AGENTS.md section 12, and `licences.py` requires them:
`GPL-2.0-or-later WITH AdditionRef-Build-linking-exception` in new code linked into the game,
`GPL-2.0-or-later` in tools and tests. `AdditionRef-` is the SPDX 3.0 form for an exception that
is not on the SPDX list. The exception's text goes to `LICENSES/Build-linking-exception.txt`.

## M2-11 Layer check

- Kind: non-simulation
- Depends: M2-06, M2-07, M2-08, M2-09
- Traces: unchanged
- Acceptance: `python3 tools/check/layers.py`
- Runs on: any

`tools/check/layers.py` exits 1 when a file outside `Platform/` includes an SDL header or calls
`fopen`, `open`, `socket`, `time`, `clock_gettime` or their kin (AGENTS.md, section 11). It must
pass on the tree as M2-06 to M2-09 leave it. `--self-test` with two small made-up files.

## M2-12 Builds on three systems on GitHub

- Kind: non-simulation
- Depends: M2-02, M2-03, M2-10, M2-11
- Traces: unchanged
- Acceptance: `sh tools/check/ci_green.sh build.yml`
- Runs on: any

`.github/workflows/build.yml` on GitHub-hosted runners: Ubuntu with GCC and with Clang, macOS with
Clang, Windows with MinGW-w64 GCC through MSYS2. Each builds and runs `ctest -L unit`,
`tools/backlog/check.py`, `tools/check/layers.py`, `tools/check/licences.py`. Actions pinned by commit.
Trigger: pull requests and pushes to `master`. `tools/check/ci_green.sh WORKFLOW` uses `gh` and
exits 0 when the last run of that workflow for the checked-out commit succeeded in every job; it
exits 1 when there is no run. No step caches or uploads `build/`: once a job runs
`tools/check/fetch_refs.sh`, `build/refs/` holds CON, MAP and EXE files of the reference
repositories (`SKEPTIC.md`, row 16).
