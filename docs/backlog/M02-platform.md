# M2 Platform layer and CI on three systems

Exit test: `sh -c 'sh tools/check/ci_green.sh build.yml && ctest --test-dir build -L "retail|selfframes" --no-tests=error --output-on-failure'`

The game builds as strict C17 on Linux, macOS and Windows on GitHub's machines, uses SDL3 alone
through one platform layer, and still equals the DOS traces. Sound stays off until M6, network play
is gone until M10.

## M2-01 Types header and refusals

- Kind: non-simulation
- Depends: M1-10
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -R "^types_" --no-tests=error --output-on-failure && ctest --test-dir build -L unit --no-tests=error --output-on-failure'`
- Runs on: any

Goal: the header every new C file starts from (AGENTS.md, sections 6 and 8). No existing file
includes it yet.

- Before the change the acceptance command exits 8: no test is named `types_`.
- `Platform/src/types.h`, in this order:
  - The three refusals, before any `#include`, each with a message that names what it refuses:
    `#error` when `_MSC_VER` is defined; `_Static_assert(__SIZEOF_POINTER__ == 8, ...)`;
    `_Static_assert(__BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__, ...)`. GCC and Clang define
    both macros, so a test can give them another value.
  - `u8 i8 u16 i16 u32 i32 u64 i64` from `<stdint.h>`; `f32`, `f64`; `b32`, an `i32`; `size`
    (`ptrdiff_t`), `usize` (`size_t`), `uptr` (`uintptr_t`).
  - `countof(a)`, of type `size`.
  - `ATTR_PRINTF(format_index, args_index)` and `ATTR_MUST_USE`: the two GNU attributes of
    section 6, `format(gnu_printf, ...)` and `warn_unused_result`.
  - `assert(c)`: on whatever `NDEBUG` says. It prints `FILE:LINE: assertion failed: TEXT` and
    a line end on stderr, then calls `abort`.
- `gnu_printf`, not `printf`. Measured on 2026-12-06 with a call that passes `%zu %lld %td`,
  under `-std=c17 -Wall -Wextra -Wpedantic -Wconversion -Werror`: `format(printf, ...)` passes
  under GCC 16.2 and Clang 23.1 on Linux and fails under MinGW-w64 GCC 16.2 (`unknown
  conversion type character 'z' in format`); `format(gnu_printf, ...)` passes under the three.
- `tests/unit/test_types.c` is built with the options of new files (`NEW_C_OPTIONS`) and
  `-DNDEBUG`, with `Platform/src` as an ordinary include directory, not `SYSTEM`: a warning in
  the header stops the build. Seven CMake tests, label `unit`:

| Test | What runs | Passes when |
|---|---|---|
| `types_sizes` | `test_types` | exit 0: the size of each type, the sign of each integer type (`(u8)-1 > 0`, `(i8)-1 < 0`), `countof` of an array of 7 |
| `types_assert` | `test_types assert` | the output holds `test_types.c:LINE: assertion failed: ` with the text of the condition, then a line end, then `aborted` |
| `types_msvc` | the compiler on `test_types.c` with `-fsyntax-only -D_MSC_VER=1900` | the output holds the header's message |
| `types_32bit` | the same with `-D__SIZEOF_POINTER__=4` | the same |
| `types_big_endian` | the same with `-D__BYTE_ORDER__=__ORDER_BIG_ENDIAN__` | the same |
| `types_must_use` | the compiler on `test_types.c` with `-c -Wall -Wextra` and a macro that makes the file drop the result of an `ATTR_MUST_USE` function | the output holds `-Wunused-result` |
| `types_printf` | the same with a macro that makes the file pass a string for `%d` to an `ATTR_PRINTF` function | the output holds `-Wformat` |

- `types_assert`: in the mode `assert` the program sets a handler for `SIGABRT` that prints
  `aborted` on stderr and calls `_Exit(0)`, fails an assertion, and returns 1 after it. A
  handler entered through `abort` may call the library (C17, 7.14.1.1, paragraph 5). Measured:
  CTest counts a test that a signal ends as failed (`Subprocess aborted***Exception`), whatever
  `PASS_REGULAR_EXPRESSION` and `WILL_FAIL` say; and with an `assert` that prints and calls
  `exit(1)` the program prints no `aborted`.
- The five compile tests pass through `PASS_REGULAR_EXPRESSION`, which makes CTest leave the
  exit status aside. They match the header's own text or the name of a warning option, never
  the compiler's words: GCC on the review machine prints those in another language. The last
  two have no `-Werror`, with which GCC names the option `-Werror=unused-result`, and they
  compile (`-c`, the object inside the build directory): GCC 16.2 reports no dropped result
  under `-fsyntax-only`.
- Measured on 2026-12-06 with a header and a test written to this text, under GCC 16.2 and
  Clang 23.1: the seven pass, and an eighth that compiles the file as it is fails (`Required
  regular expression not found`). Both files compile under MinGW-w64 GCC 16.2 with the options
  of new files.
- Tested by the acceptance command: a type of another size or sign; `assert` off under
  `NDEBUG`, without file, line or text, or ending without `abort`; each refusal removed; each
  attribute macro defined empty.

## M2-02 Strict C17 build

- Kind: refactor
- Depends: M1-13
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L retail --no-tests=error --output-on-failure && python3 tools/check/covered.py origin/master HEAD'`
- Runs on: data

Remove `-fpermissive` and build with `-std=c17 -Wpedantic -D_DEFAULT_SOURCE`. HEAD has 130
errors in `Engine/src/engine.c` and 13 in `Game/src/audiolib/multivoc.c` under GCC 14 (evidence
1a, 64-bit). Fix each with the smallest change that keeps the value computed: a cast or a type,
never a new expression. `G/scriplib.h:193` uses `bool` as an identifier, which newer C forbids;
rename it. Lines of `engine.c` no demo runs get a demo first (AGENTS.md, section 5).

## M2-03 Remove ENet and the network transport

- Kind: non-simulation
- Depends: M1-10
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L retail --no-tests=error --output-on-failure && ! git ls-files Engine/src | grep -E "^Engine/src/(enet/|mmulti)" && ! grep -rIl -E "\benet|ENet|USER_DUMMY_NETWORK|nNetMode|mmulti_|Networking" --include="*.[ch]" --include=CMakeLists.txt Engine/src Game/src CMakeLists.txt'`
- Runs on: data

Goal: the network code another port added leaves the tree. Single player and demo playback
only, until M10.

Measured on 2026-12-06 on `7fd5c42`:

- `E/unix_compat.h:65` defines `USER_DUMMY_NETWORK`, so on Linux each function of
  `E/network.c` compiles to an empty body, or to `return 0`. `E/win32_compat.h` does not
  define it.
- The port holds the 17 symbols of `network.c` and the variables of `E/dummy_multi.c`. Of the
  20 symbols of `E/mmulti.c` it holds one name, `syncstate`, which `dummy_multi.c` defines
  too. It holds no symbol of ENet. (`nm` of `build/duke3d` against `nm` of each member of
  `build/libEngine.a`.)
- `Engine/src/enet/` holds 12 files: headers, `README`, `LICENSE`, `ChangeLog`. No C source.
- Ten functions of `network.c` are called under `Game/src`: `initmultiplayers`, `sendpacket`,
  `setpackettimeout`, `uninitmultiplayers`, `sendlogon`, `sendlogoff`, `getoutputcirclesize`,
  `getpacket`, `flushpackets`, `genericmultifunction`. Four have no caller: `callcommit`,
  `initcrc`, `getcrc`, `setsocket`. `Setup_UnstableNetworking` and `Setup_StableNetworking`
  are called from `_platform_init` alone (`E/display.c:744` and `756`).
- Before the change the acceptance command exits 1 at `git ls-files`, which lists 17 files.

The change:

- Delete `Engine/src/enet/`, `mmulti.c`, `mmulti.cpp`, `mmulti_stable.cpp`, `mmulti_stable.h`
  and `mmulti_unstable.h`. `mmulti` leaves the list `E` (`CMakeLists.txt:20`). The comment at
  `CMakeLists.txt:46` names two pairs of files that define a symbol twice; it keeps the pair
  that is left.
- `network.c` and `network.h` stay: they are what `Game/src` calls, and M10 fills them. In
  `network.c` each block `#ifndef USER_DUMMY_NETWORK` to `#endif` goes with what it holds, so
  that each of the ten functions has the body it compiles to on Linux today. `nNetMode`, the
  two `Setup_` functions, the four functions without a caller and the line
  `//#include "mmulti_stable.h"` go, and with them six prototypes of `network.h`.
- `E/display.c`: the two includes at lines 46 and 47 go. In `_platform_init` the call at line
  744 goes, and the loop over the arguments at lines 746 to 760, which chooses between the two
  modes and does nothing else: `-netmode_stable` is not an option of the original. `i` goes
  with the loop. `argc` and `argv` are then unused; the signature stays, since two of its
  three callers are under `Game/src`, and two `(void)` statements keep the warning count of
  the file from rising (`tools/check/baseline.py`).
- The line `#define USER_DUMMY_NETWORK 1` goes from `E/unix_compat.h:65` and
  `E/macos_compat.h:60`.
- `E/multi.c` stays: it is Ken Silverman's file, not built.
- Nothing under `Game/src` changes. Two comments there name the deleted files and stay:
  `G/game.c:10795` is the original's (`RECON: GAME.C:10533`), and `G/game.c:490` leaves when
  the file converges (M3).
- Other build files name the deleted files and are not changed: `Engine/src/Makefile.am`,
  `configure.ac`, the Visual Studio files under `Engine/` and the Xcode project go in M2-10.
  `tools/tracespike/build-port.sh` names `mmulti` and is not changed either (AGENTS.md,
  section 5): its patch no longer applies to this tree (`git apply --check
  tools/tracespike/port-trace.patch` exits 1).
- Tested by the acceptance command: one of the listed files left in the tree; a kept source
  file that names what was removed; a port that does not build, or whose three traces differ
  from DOS.

## M2-04 Frame hashes of the port itself

- Kind: non-simulation
- Depends: M1-10, M1-11
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L selfframes --no-tests=error --output-on-failure'`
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
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L "unit|retail|selfframes" --no-tests=error --output-on-failure'`
- Runs on: data

CMake fetches SDL3 at a pinned release, checks its sha256, builds it and links it statically.
`Platform/src/plat.h` and `plat_video.c`: the engine hands over a 320x200 8-bit frame and a palette;
the platform converts and scales to 4:3. `Engine/src/display.c` loses every SDL call. Video sizes:
vanilla's list only. The headless mode the tests use stays (`SDL_VIDEODRIVER=dummy`).

## M2-06 Input through the platform layer

- Kind: non-simulation
- Depends: M2-05
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L "unit|retail" --no-tests=error --output-on-failure'`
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
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L "unit|retail" --no-tests=error --output-on-failure'`
- Runs on: data

`plat_clock.c`: `totalclock` counts 120 per second from SDL's monotonic clock, read at fixed points
of the loop. `DN3D_UNTIMED` (M1-11) moves here. `tests/unit/test_clock.c` drives it with a fake
time source: 1 second gives 120, a long stall gives the right total, the count never goes back.

## M2-08 Files through the platform layer

- Kind: non-simulation
- Depends: M2-01
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L "unit|retail" --no-tests=error --output-on-failure'`
- Runs on: data

`plat_file.c`: open, read, write, seek, size, and finding a file whatever the case of its name.
`Engine/src/filesystem.c`, `Game/src/config.c` and the demo and savegame code call it and nothing
else. Delete `unix_compat.h`, `win32_compat.h`, `macos_compat.h`, `DbgHelp.h` and what only they
needed. `tests/unit/test_file.c` works in a temporary directory.

## M2-09 Sound off behind the platform interface

- Kind: non-simulation
- Depends: M2-05
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L retail --no-tests=error --output-on-failure && ! grep -rIl SDL_mixer Engine Game Platform CMakeLists.txt'`
- Runs on: data

Remove the SDL_mixer stub and `Game/src/midi`. The game links a silent implementation of the calls
`Game/src/sounds.c` makes. What the simulation reads of the sound state keeps the values it has
today with sound off. M6 brings the real mixer.

## M2-10 One build system, licence files in place

- Kind: non-simulation
- Depends: M2-05
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/check/licences.py && cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L retail --no-tests=error --output-on-failure'`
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
`tools/backlog/check.py`, `tools/check/layers.py`, `tools/check/licences.py`. Actions pinned by
commit. Trigger: pull requests and pushes to `master`. `tools/check/ci_green.sh WORKFLOW` uses
`gh` and exits 0 when the last run of that workflow for the checked-out commit succeeded in
every job; it exits 1 when there is no run. No step caches or uploads `build/`: once a job runs
`tools/check/fetch_refs.sh`, `build/refs/` holds CON, MAP and EXE files of the reference
repositories (`SKEPTIC.md`, row 16).
