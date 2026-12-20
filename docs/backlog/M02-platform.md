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
includes it yet; M2-13 gives the trace files its types.

- Before the change the acceptance command exits 8: no test is named `types_`.
- `Platform/src/plat_types.h`, in this order:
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
- The name is not `types.h`. `Game/src/types.h` exists and `Game/src` is an include directory
  of every target (`include_directories` in `CMakeLists.txt`), so `#include <types.h>` finds
  that file unless `Platform/src` is put before it target by target, and a file of `Game/src`
  that includes `"types.h"` finds it whatever the order (M2-13 is such a file). A name of its
  own needs no order.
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

Seen by its review, left as it is (pull request 167):

- Three changes to the header pass the seven tests: `countof` without its division (the
  array of the test has elements of one byte), an `assert` that fails whatever its condition
  (no test passes a true one through it), and `printf` for `gnu_printf` (only MinGW-w64 shows
  it, as said above). The next change to the header adds the first two cases to the test.
- `<assert.h>` included after the header puts the library's macro back, which `NDEBUG` turns
  off. `G/duke3d.h:71` includes `G/dukeunix.h`, which includes it (line 39): a new file that
  includes `duke3d.h` after `plat_types.h` asserts with the library's macro. M2-17 takes the
  include out of the headers.
- The five compile tests pass `-std=c17` and `-I` for `Platform/src` besides the options of
  the table.
- `CMakeLists.txt` holds the number of the line of `test_types.c` that asserts, 108. A line
  added above it changes both.

## M2-02 Strict C17 build

- Kind: non-simulation
- Depends: M2-04
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L "unit|retail|selfframes" --no-tests=error --output-on-failure && ! grep -n -E "fpermissive|gnu17|[ (]-w[ )]" CMakeLists.txt && grep -q -F -e "-std=c17 -Wpedantic -D_DEFAULT_SOURCE" CMakeLists.txt'`
- Runs on: data

Goal: the original files build as C17, without `-fpermissive` and without `-w` (AGENTS.md,
section 6).

Measured on 2026-12-06 on `99fd371`, GCC 16.2:

- With `-std=c17 -D_DEFAULT_SOURCE` in place of `-std=gnu17` and without `-fpermissive`, 27
  of the 28 original files compile. `Engine/src/engine.c` has 130 errors on 102 lines: 129
  of `-Wint-conversion` and one of `-Wincompatible-pointer-types` (the first argument of
  `allocache`). By function: `dorotatesprite` 62, `wallscan` 19, `maskwallscan` 19,
  `transmaskvline2` 15, `transmaskvline` 5, `fillpolygon` 5, `grouscan` 2, `makepalookup`,
  `clearview` and `completemirror` 1 each. A tree with M2-05's change has the same 130.
- Each is a pointer where an integer is declared, or the reverse:
  `bufplce[z] = tiles[globalpicnum].data+i;` gives a pointer to an `intptr_t`,
  `prevlineasm1(..., bufplce[0], ...)` gives an `intptr_t` to a `uint8_t *`, and
  `p = frameplace+ylookup[windowy1]+windowx1;` gives a pointer to an `int32_t`. 26 lines
  are of the last sort: they cut a pointer to 32 bits, which holds while the program is
  linked with `-no-pie`.
- With a cast at each of the 102 lines and the flags as they are,
  `sh tools/check/bincmp.sh` finds every object equal: `bincmp: 33 objects equal`.
- With the flags changed as well, the tree builds, the 14 tests of `unit` and `retail`
  pass and the three traces are identical. `bincmp.sh` then finds two objects changed,
  `Game/src/config.c.o` and `Game/src/game.c.o`: under `-std=gnu17` each imports `stpcpy`,
  which GCC puts in place of other string calls, and under `-std=c17` neither does.
- Without `-w` and with `-Wpedantic` the 28 files print 155 warnings and no error.
- `tools/check/baseline.py --check` is not worse and names `Engine/src/engine.c` as
  measured with the base's own flags (M2-14).
- `tools/check/style.py --check` exits 1 with the casts written as
  `(uint8_t *)(intptr_t)(...)`: `Engine/src/engine.c column 297 was 286` and
  `type 1272 was 1035`. Each cast adds one or two type names to a line that is long
  already.
- Before the change the acceptance command exits 1: `grep` finds lines 8 to 12 of
  `CMakeLists.txt`.

The change, in two commits:

1. **The casts.** In `Engine/src/engine.c` each of the 130 conversions gets a cast that
   keeps the value the compiler computed: `(TYPE)` where both sides have the width of a
   pointer, `(TYPE)(intptr_t)` where an `int32_t` is on one side. No new expression, no
   changed type of a variable or a parameter, no other line. The pull request shows
   `sh tools/check/bincmp.sh PARENT CASTS` with its output, `CASTS` the commit of the casts
   and `PARENT` its parent: every object equal.
2. **The flags.** In `CMakeLists.txt` the options of the original files become
   `-std=c17 -Wpedantic -D_DEFAULT_SOURCE` in place of `-std=gnu17`, and `-w` and
   `-fpermissive` go. The comment above them (lines 8 and 9) says what is left: `-no-pie`
   and why. No source file changes in this commit.

- The casts use the names the file has (`intptr_t`, `uint8_t`, `int32_t`): `engine.c` does
  not include `plat_types.h`, and its types are M11's.
- `tools/check/style-allow.txt` gains two rows for `Engine/src/engine.c`, `type` and
  `column`, with the counts `tools/check/style.py --print` gives after the casts and the
  reason "casts of the strict build". AGENTS.md section 2 rule 3 asks for the why: a cast is
  a type name on a line, and the 102 lines cannot lose a type or a column elsewhere without
  a change this issue does not make. The pull request gives both counts before and after.
- The 26 casts to `int32_t` are the renderer's pointers in 32 bits (evidence 1a). They stay
  as they are, now visible: `grep -c "(int32_t)(intptr_t)" Engine/src/engine.c`.
- The directories of the original headers stay `SYSTEM` for the new files.
- Why the kind: the casts compile to the same bytes, so they are format-only and
  `bincmp.sh` is their proof. The flags change no source line, so no line is left to be
  covered; two objects change, and the traces and the frames of the port are the proof.

- Tested by the acceptance command: a cast left out (the build stops); a flag left as it
  was; a port whose traces differ from DOS or whose frames differ from its own.
- Not tested by it: that each cast keeps the value, which `bincmp.sh` on the first commit
  shows; Clang, which does not build this tree until M3-01.

Settled from what its author raised (pull request 179):

- The two rows of `tools/check/style-allow.txt` hold what `style.py --print` gives for the
  casts as written, 1206 and 296; the 1272 and 297 above were a scratch spelling's. The
  rows go into the commit of the casts, which raises the counts.
- The casts to `int32_t` are 27 on 26 lines: line 3110 has two.
- The argument of `allocache` keeps the cast it had and gains `(uint8_t **)` before it.
- The tree has grown: `bincmp.sh` compares 35 objects, and the build prints 156 warnings,
  one of them for the empty `build/main.c` the build makes.
- `bincmp.sh` on the whole change names the program too: `duke3d` no longer imports
  `stpcpy`.
- Before the change the first `grep` prints lines 8, 9, 10 and 12 of `CMakeLists.txt`.

Seen by its review, left as it is (pull request 179):

- The build compiles 27 original files, not 28: the 28th line with those options is the
  empty `build/main.c`. The 155 warnings come from the 27, and the tests of the three
  labels are 19 now.
- One warning of `engine.c` is on a line that got a cast (`1914`,
  `-Wpointer-to-int-cast`). It comes from the older cast `(int32_t)nptr2` there; the new
  one draws none.
- The flags change eight functions: `checkcommandline`, `dobonus`, `domovethings`,
  `findGRPToUse`, `getpackets`, `moveclouds` and `typemode` in `game.c.o`,
  `CONFIG_ReadSetup` in `config.c.o`. Where their calls differ, `stpcpy` gives way to
  `strcpy`, `strlen` and `strcat`. `domovethings` is among them: the traces and the frames
  are its proof, and they are equal.
- The first `grep` of the acceptance command misses a `-w` at the end of a line: its
  pattern wants a space or `)` after it.
- The comment of `CMakeLists.txt` gives one reason for `-no-pie`, CON code. The 27 casts to
  `int32_t` need it too (M3-09).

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
  20 symbols `E/mmulti.c` defines (`nm` types `T`, `D`, `B`, `R`) it holds one name,
  `syncstate`, which `dummy_multi.c` defines too. Its object has 8 common symbols besides:
  `_argc`, `_argv`, `connecthead`, `connectpoint2`, `myconnectindex` and `numplayers` are
  also those of other members and are in the port; `crctable` and `tmpmax` are not in it. It
  holds no symbol of ENet. (`nm` of `build/duke3d` against `nm` of each member of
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
  `E/macos_compat.h:60`, each with the blank line after it.
- A comment that describes only what goes, goes with it: the one above `callcommit` in
  `network.c` (the choice between the two modes) and the one above the loop in
  `_platform_init`. `network.c` may end with a line end.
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

Seen by its review, left as it is (pull request 168): the `grep` of the acceptance command knows six
names. A prototype of one of the four functions without a caller left in `network.h`, or
`mmulti.c` named in a comment, passes it; the diff removes all of them. The blank line 745 of
`display.c`, between the call and the loop, went with them. No macOS or Windows build was
made: on Windows the ten functions did the transport's work before and now do nothing.

## M2-04 Frame hashes of the port itself

- Kind: non-simulation
- Depends: M1-10, M1-11, M2-13
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L selfframes --no-tests=error --output-on-failure && ctest --test-dir build -L "unit|retail" --no-tests=error --output-on-failure'`
- Runs on: data

Goal: a net under the platform work: the video change of M2-05 must not move a pixel. It is
the port against itself, not against DOS; M5 replaces it.

Measured on 2026-12-06 in a scratch copy of `7fd5c42` that writes one line for each frame it
hands to the screen:

- Under `DN3D_UNTIMED=1` a pass of the playback loop moves three tics and shows one frame, in
  every pass of the three 1.5 demos: frames after 3, 6, 9 and so on tics. Below the TICS of
  the corpus that is 901, 1311 and 1078 frames.
- Two runs of each demo write the same lines. So does a run that calls `srand(1)` before the
  first line: the checksums of these demos do not depend on the host's `rand()`, which
  `_platform_init` seeds from a clock (`E/display.c:742`) and `displayweapon` calls
  (`G/player.c:1536`).
- The trace of each of these runs is identical to DOS.
- The frame is whole in `_nextpage` (`E/display.c:1461`). Once that returns, `nextpage` draws
  on the buffer again (`E/engine.c:4352`).
- `E/display.c` compiles with a header written to M2-01's text included after its own.
- The lines are those of a GCC build. Clang does not build this tree (`CMakeLists.txt:11` has
  an option it does not know), and its simulation differs from DEMO1 tic 59 on until M3-01.
- Before the change the acceptance command exits 8: no test has the label `selfframes`.

The port:

- `Platform/src/plat_frame.c` and `plat_frame.h`, new code, the first files of the platform
  layer. They name no variable of the engine or the game, so `test_trace` links them without
  either: code of `trace.c` that names `frameplace` breaks that link (measured).
  - `plat_crc32(u32 crc, const u8 *bytes, usize n)`: `crc_add` of `G/trace.c:226` moves here,
    and `trace.c` calls it.
  - `plat_frame_tic(i32 tic)`: how many tics of a demo have begun. `trace_tic` calls it at
    each tic of a demo with the number of the line it writes, or would write: its count no
    longer waits for `DN3D_TRACE`.
  - `plat_frame_palette(const u8 *bgr0)`: keeps the 1024 bytes handed to `VBE_setPalette`
    (`E/display.c:1330`), which calls it.
  - `plat_frame_show(const u8 *indexes, i32 pitch)`: `_nextpage` calls it with `frameplace`
    and `bytesperline` before it updates the screen. With `DN3D_FRAME=FILE` in the
    environment, and once a tic has begun, it appends `TIC INDEXES PALETTE` and a line end to
    FILE and flushes it. Without the variable it does nothing.
- TIC is the number last given. INDEXES is the CRC32 of 200 rows of 320 bytes, `pitch` apart.
  PALETTE is the CRC32 of 768 bytes: blue, green and red of each of the 256 entries kept, in
  that order, without the fourth byte. Both are 8 hex digits. For a frame and a palette of
  zeros they are `7dc291ab` and `f5a0f415`.
- A FILE that cannot be opened or written: one line on stderr and exit 1, as `trace_tic` does.
- The three calls are the whole change of the original files. `display.c` gets no variable:
  its count of the style rule `type` may not rise (`tools/check/style.py`).
- `tests/unit/test_plat_frame.c`, CMake test `plat_frame`, label `unit`: no line without the
  variable; no line before the first tic; the two values above; a pitch of 324 with other
  bytes in the padding gives the same INDEXES; another fourth byte gives the same PALETTE; one
  changed index or colour changes its checksum and not the other.

The tool:

- `tools/frame/selfframes.py NAME [--exe PATH] [--write]` runs `tools/trace/port.py NAME` in
  a process of its own, hands `--exe` on, and sets `DN3D_FRAME` to a file in a temporary
  directory of its own, which it removes on every way out. `port.py` gives its environment
  to the port (`tools/trace/port.py:110`).
- When `port.py` does not exit 0 it prints what `port.py` printed and exits with that status:
  the frames of a port whose trace differs are not judged.
- It keeps the lines whose TIC is below the TICS of NAME in `tests/corpus.txt`. `port.py`
  stops the port some time after the last tic, so the lines from TICS on differ from run to
  run; each line below TICS is written before the trace line that makes `port.py` stop.
- It compares them with `tests/selfframes/NAME.txt`: `NAME: identical: N frames` and exit 0;
  `NAME: first difference at frame F, tic T: indexes` (or `palette`, or `indexes and
  palette`), or `NAME: equal for N frames, then lengths differ: A vs B`, and exit 1. A name
  the corpus does not have, or no file to compare with: one line on stderr and exit 2.
- `--write` writes that file and compares nothing.
- `tests/selfframes/1.5/demo1.txt`, `demo2.txt` and `demo3.txt` are written by `--write`:
  901, 1311 and 1078 lines, 20 to 30 KB each. Checksums are not game data.
- CMake: a test `frames_NAME` for each 1.5 line of the corpus, label `selfframes`, running
  `selfframes.py NAME --exe $<TARGET_FILE:duke3d>`; and the test `frame_tools`, label `unit`,
  running `python3 -m unittest discover -s tools/frame -p 'test_*.py'`.
- `tools/frame/test_selfframes.py` runs the tool in a copied tree with a stand-in for
  `port.py`, as `tools/trace/test_port.py` does for the port. Cases: `test_identical`,
  `test_indexes`, `test_palette`, `test_lengths`, `test_beyond_tics` (lines from TICS on are
  dropped), `test_port_fails` (the status is handed on and nothing is compared),
  `test_no_file`, `test_write`, `test_cleans` (no temporary directory left, also when
  `port.py` fails).
- Tested by the acceptance command: a port that changes one index or one colour of one frame;
  a line written before the first tic; each case of the two unit tests.
- Not here: a clock held at a tic boundary, the state earlier frames leave, the state of
  `rand()`. Those belong to the frame test against DOS (M5). The lines depend on three tics
  a frame: an issue that changes how untimed playback counts says so and writes them again.

Settled from what its author raised (pull request 177):

- The number given to `plat_frame_tic` counts from 1: it is 1 during the first tic. Counted
  from 0, the frames shown after the last tic of a demo carry a tic below TICS and DEMO1
  keeps 1155 lines, not 901 (measured by the author).
- `selfframes.py`: a line whose TIC differs is named with `tic` as well (`tic and indexes`).
  F counts from 0, T is the tic of the committed line, and in `A vs B` A is the committed
  file. `--write` prints `NAME: wrote N frames`.
- `plat_frame_show` opens FILE, writes and closes it at each frame: closing is the flush.
- The comment of `trace_tic` in `Game/src/trace.h` follows what the function now does.
- The three assertions of `Engine/src/display.c` (lines 178, 262, 1082) become the
  project's. They were on already: the build defines no `NDEBUG` for that file.
- `CMakeLists.txt`: the comment above the corpus loop stays as `master` has it, and the
  frame test gets a comment of its own inside the loop. Pull request 176 changes that
  comment and the line under it; so the two merge in either order.
- `tests/unit/test_plat_frame.c` uses `setenv` and `unsetenv`, which MinGW-w64 does not
  declare: M2-12 has it.
- No test runs `trace_tic` without `DN3D_TRACE`, nor the two failures of `plat_frame.c`.

Seen by its review, left as it is (pull request 177):

- `trace_tic` counts the tics of a demo in an `i32` and `plat_frame_tic` asserts a tic
  above 0: after 2^31 tics of playback, over two years at 30 a second, the port aborts.
- Run by hand, the port without `DN3D_TRACE` writes the committed frames, and a file that
  cannot be opened or written ends it with one line and exit 1.
- Two older comments of `CMakeLists.txt` say less than the lines under them: the one above
  the link line does not name `plat`, and "The gate rests on port.py and tracediff.py"
  stands above `frame_tools` too.
- No test reads the line `NAME: wrote N frames`.
- INT ends `selfframes.py` with Python's traceback; its directory is removed and `port.py`
  stopped, as on TERM and HUP.
- A break of `plat_frame.c` that changes every frame fails the frame tests first, and the
  unit test is then not run by the command. Run alone it fails for each such break.
- The frames were compared with GCC 16.2 on one machine.

## M2-05 SDL3 in place of SDL 1.2

- Kind: non-simulation
- Depends: M2-04, M2-09, M2-14
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L "unit|retail|selfframes" --no-tests=error --output-on-failure && ! ldd build/duke3d | grep -i sdl && nm build/duke3d | grep -q " T SDL_CreateWindowAndRenderer$" && ! grep -n -E "SDL12|pkg_check_modules|PkgConfig" CMakeLists.txt && ! grep -rIn -E "\"SDL\.h\"|SDL_WM_|SDLK_|SDL_SetColors|SDL_ListModes" Engine/src Game/src'`
- Runs on: data

Goal: the port links SDL3, statically, and nothing else of SDL. This issue changes the
library and the calls into it where they stand. It moves no code into the platform layer and
adds no behaviour: M2-06 (input), M2-07 (clock) and M2-15 (video) do that, each with tests.

Measured on 2026-12-06 in a scratch tree, `e46238c` with the audio library replaced as M2-09
says and changed as below:

- It builds. `ldd build/duke3d` names libm and libc. The three 1.5 traces are identical to
  DOS and the ten `unit` tests pass.
- Under `SDL_VIDEODRIVER=dummy` the port still shows every frame: in `1.5/demo1` a debugger
  stops at the 301st call of `SDL_RenderPresent`, after 44 calls of `SDL_SetPaletteColors`.
- SDL 3.4.22 shows a texture of `SDL_PIXELFORMAT_INDEX8` through a palette
  (`SDL_SetTexturePalette`) in each renderer the review machine has (`opengl`, `opengles2`,
  `vulkan`, `gpu`, `software`): a pixel read back has the colour of its palette entry, and
  the new colour one frame after `SDL_SetPaletteColors`. `SDL_SaveBMP` of a surface of that
  format with a palette writes an 8-bit BMP.
- The release: `SDL3-3.4.22.tar.gz`, 15668511 bytes, sha256
  `60311d7eb782ba4db8dcf29c01c25e04071973a464a31dd96016dcdbe3ec9427`, at
  `https://github.com/libsdl-org/SDL/releases/download/release-3.4.22/`. Fetched, configured
  and built it adds about 30 seconds to a first build and 115 MB to `build/`.
- In `ubuntu:24.04` with the packages of `tools/ci-runner/Containerfile`, SDL's configure
  stops (`SDL could not find X11 or Wayland development libraries`). With
  `-DSDL_UNIX_CONSOLE_BUILD=ON` it configures and builds with the video drivers `dummy` and
  `offscreen`, and a window opens under `SDL_VIDEODRIVER=dummy`.
- In the same image with `libx11-dev` and `libxext-dev` added it stops too (`Couldn't find
  dependency package for XCURSOR`): once X11 is found, every extension SDL asks for must be
  there. With `libx11-dev libxext-dev libxcursor-dev libxi-dev libxfixes-dev libxrandr-dev
  libxss-dev libxtst-dev` it configures without that option, with the video drivers `dummy`,
  `offscreen` and `x11(dynamic)`; a window opens under `SDL_VIDEODRIVER=dummy`, and `ldd` of
  the program names `libm` and `libc` alone, since X11 is loaded at run time (measured on
  2026-12-06).
- `python3 tools/check/style.py --check` passes and `Engine/src/display.c` has 42 warnings
  where `e46238c` has 46 (`baseline.py --print`), once the new lines are written as said
  under "Counts".
- Before the change the acceptance command exits 1 at `ldd`, which names `libSDL-1.2.so.0`.

`CMakeLists.txt`:

- `cmake_minimum_required(VERSION 3.24)`: `FetchContent` then takes
  `DOWNLOAD_EXTRACT_TIMESTAMP TRUE`, without which CMake 4.5 prints a warning on every run
  (measured: none with it).
- The two `PkgConfig` lines and every `${SDL12_...}` go. In their place, before the first
  `add_compile_options` so that the tree's options do not reach SDL's files:
  `include(FetchContent)`, `SDL_STATIC ON`, `SDL_SHARED OFF` and `SDL_TEST_LIBRARY OFF` set
  in the cache, `FetchContent_Declare(SDL3 URL ... URL_HASH SHA256=...)` with the release
  above, `FetchContent_MakeAvailable(SDL3)`.
- `Game` and `Engine` link `SDL3::SDL3-static` as `PUBLIC`: their files get its include
  directory and `duke3d` its link line.
- `tools/ci-runner/Containerfile` installs those eight packages in place of
  `libsdl1.2-dev`: the runner builds SDL3 with its X11 driver and needs no option of its
  own. No workflow changes. The
  owner runs `tools/ci-runner/install.sh` again; until then the job `retail` fails at its
  configure step, as it has on every push since its image was built
  (`Package 'sdl' ... not found`: the image is older than that package's line).

The game's files:

- `G/global.c:513` includes `<SDL3/SDL.h>`; its `SDL_Quit()` stays.
- `G/menues.c` loses its include and `extern SDL_Surface *surface` (lines 33 and 37). Its
  three calls of `SDL_WM_GrabInput` (2684 to 2692, 2735) become calls of two functions that
  join `E/display.c` and `E/display.h`, `mouse_grabbed` and `mouse_grab_toggle`; the Ctrl+M
  code of `sdl_key_filter` calls the second. Its `SDL_QuitSubSystem(SDL_INIT_VIDEO)` (3189)
  becomes `_uninitengine()`, which is that call.
- The includes of `"SDL.h"` that no Linux build compiles go: `G/game.c:28-29` (the `#elif`
  for Apple), `G/duke3d.h:82-85` and `G/dukewin.h:10-12` (`USE_SDL` is defined nowhere).

`E/display.c` includes `<SDL3/SDL.h>`. Each call keeps its place:

| SDL 1.2 | SDL3 |
|---|---|
| `SDL_SetVideoMode(w, h, 8, flags)` and the surface it returns | `SDL_CreateWindowAndRenderer` with the title; `surface` is `SDL_CreateSurface(w, h, SDL_PIXELFORMAT_INDEX8)` with `SDL_CreateSurfacePalette`; a streaming texture of that format and size with `SDL_SetTexturePalette` of the same palette and `SDL_SCALEMODE_NEAREST`; `SDL_SetRenderLogicalPresentation(renderer, w, h, SDL_LOGICAL_PRESENTATION_LETTERBOX)`. The four are destroyed before a new mode is set and before each `SDL_QuitSubSystem(SDL_INIT_VIDEO)` |
| `SDL_FULLSCREEN`, `SDL_HWPALETTE` | `SDL_WINDOW_FULLSCREEN`, nothing |
| `SDL_UpdateRect`, both calls | `SDL_UpdateTexture` from the surface, `SDL_RenderClear`, `SDL_RenderTexture` over the whole output, `SDL_RenderPresent` |
| `SDL_SetColors` | `SDL_SetPaletteColors` on that palette; `a` is 255 where `unused` was written. The conversion of the 6-bit values stays as it is (M2-15) |
| `surface->format->palette` | that palette |
| `SDL_WM_SetCaption` | goes: the title is given at creation |
| `SDL_LoadBMP_RW(SDL_RWFromMem(...), 1)`, `SDL_SetColorKey`, `SDL_WM_SetIcon` | once the window exists: `SDL_LoadBMP_IO(SDL_IOFromConstMem(...), true)`, `SDL_SetSurfaceColorKey`, `SDL_SetWindowIcon`, `SDL_DestroySurface` |
| `SDL_WM_GrabInput(SDL_GRAB_QUERY) == SDL_GRAB_ON` | `SDL_GetWindowRelativeMouseMode(window)` |
| `SDL_WM_GrabInput` on or off, with its `SDL_ShowCursor` | `SDL_SetWindowRelativeMouseMode(window, true)` or `false` |
| `get_physical_resolutions` (`SDL_ListModes`, `SDL_GetVideoInfo`) and the loop that adds its sizes | go: SDL3 scales a frame of any size. The list keeps `stdres` and `BUILD_USERSCREENRES` until M2-15 |
| `scancodes[SDLK_LAST]`, `SDLK_x`, `event->key.keysym.sym` | `scancodes[SDL_SCANCODE_COUNT]`, the `SDL_SCANCODE_` name of the same key (113 uses; `QUOTE` is `APOSTROPHE`, `BACKQUOTE` `GRAVE`, `NUMLOCK` `NUMLOCKCLEAR`, `SCROLLOCK` `SCROLLLOCK`, `PRINT` `PRINTSCREEN`, `KP0` `KP_0` and so on), `event->key.scancode` |
| `event->key.state == SDL_PRESSED`, `keysym.mod & KMOD_x`, `KMOD_NONE` | `event->key.down`, `event->key.mod & SDL_KMOD_x`, `SDL_KMOD_NONE` |
| a key that repeats | SDL 1.2 sent no event here. A key event with `repeat` set is dropped |
| `SDL_KEYDOWN`, `SDL_KEYUP`, `SDL_MOUSEMOTION`, `SDL_MOUSEBUTTONDOWN`, `SDL_MOUSEBUTTONUP`, `SDL_JOYBALLMOTION`, `SDL_JOYBUTTONDOWN`, `SDL_JOYBUTTONUP`, `SDL_QUIT` | `SDL_EVENT_KEY_DOWN`, `SDL_EVENT_KEY_UP`, `SDL_EVENT_MOUSE_MOTION`, `SDL_EVENT_MOUSE_BUTTON_DOWN`, `SDL_EVENT_MOUSE_BUTTON_UP`, `SDL_EVENT_JOYSTICK_BALL_MOTION`, `SDL_EVENT_JOYSTICK_BUTTON_DOWN`, `SDL_EVENT_JOYSTICK_BUTTON_UP`, `SDL_EVENT_QUIT` |
| the wheel, buttons 4 and 5 of SDL 1.2 | `SDL_EVENT_MOUSE_WHEEL` sets bit 3 of `mouse_buttons` when `wheel.y > 0` and bit 4 when it is below 0, as those buttons did. A button above `SDL_BUTTON_RIGHT` is dropped: 4 and 5 are side buttons in SDL3 |
| `event->button.state`, `event->motion.xrel` and `yrel` | `event->button.down`; the two are `float` and are cast |
| `SDL_Init(...) == -1` and `!= 0`, `SDL_INIT_NOPARACHUTE` | `!SDL_Init(...)`; the flag goes |
| `SDL_NumJoysticks`, `SDL_JoystickName(i)`, `SDL_JoystickOpen(i)` | `SDL_GetJoysticks(&n)`, freed with `SDL_free`; `SDL_GetJoystickNameForID`; `SDL_OpenJoystick` |
| `SDL_JoystickNumAxes`, `NumButtons`, `NumHats`, `NumBalls`, `SDL_JoystickGetAxis`, `GetHat`, `GetButton`, `SDL_JoystickUpdate`, `SDL_JoystickClose` | `SDL_GetNumJoystickAxes`, `Buttons`, `Hats`, `Balls`, `SDL_GetJoystickAxis`, `Hat`, `Button`, `SDL_UpdateJoysticks`, `SDL_CloseJoystick` |
| `SDL_JoystickEventState(SDL_QUERY)` | goes: nothing read its result |
| `SDL_VideoDriverName(buffer, n)` | `SDL_GetCurrentVideoDriver()` |
| `SDL_putenv("SDL_VIDEODRIVER=Quartz")`, `putenv("SDL_VIDEO_CENTERED=1")` | go: SDL3 has no driver of that name and reads no such variable |
| `SDL_FillRect` | `SDL_FillSurfaceRect` |
| `SDL_GetTicks()` | the same; it returns 64 bits and is cast |
| `output_surface_info`, `__append_sdl_surface_flag` and its macro, `output_driver_info`, `output_sdl_versions` | go with their three calls: they print fields SDL3 does not have |

- Unchanged: `SDL_SaveBMP`, `SDL_PollEvent`, `SDL_Delay`, `SDL_Quit`, `SDL_QuitSubSystem`,
  `SDL_GetError`, `SDL_ClearError`, `SDL_MUSTLOCK`, `SDL_LockSurface`, `SDL_UnlockSurface`,
  `SDL_Color`, `SDL_Rect`, and every line the table does not name: comments, lines inside
  `#if 0`, the shape of the event code, the timer, the calls into `plat_frame.c` (M2-04).
- The variable that holds the SDL palette is not named `palette`: the engine has that name.
- Counts: the new lines of `display.c` and `display.h` have braces and the project's types,
  so that no count of `tools/check/style.py` rises; `display.h` includes `plat_types.h`
  (measured: the tree builds). The warnings of `display.c` do not rise: `(void)` for the four
  parameters of `_updateScreenRect`, which SDL3 does not take, and `dummyString` goes with
  the call that filled it.
- `tools/tracespike/` is not kept building.
- Tested by the acceptance command: the port linked with SDL 1.2, or with a shared SDL3; a
  name of the `grep` left in a source file; `PkgConfig` left in the build file; a hash that
  is not the release's (the configure stops).
- Not tested by it: what the window shows, the key table, the mouse and the joystick. No
  test here reads a screen or presses a key. They are judged by the table against SDL's
  headers (`build/_deps/sdl3-src/include/SDL3/`, and `SDL_oldnames.h` there for the
  renames), and by a debugger that reaches `SDL_RenderPresent` once for each frame of a
  demo. M2-06 and M2-15 replace this code and test what they write.

Settled from what its author raised, before the pull request:

- `G/game.c` has the two includes at lines 29 and 30.
- `SDL_GetJoysticks` may give NULL: the count of joysticks is then 0. The surface owns its
  palette, which is not destroyed apart. `SDL_SetModState` keeps its name.
- `VBE_getPalette`, which nothing calls, reads `a` where it read `unused`.
- The comment on SDL 1.2 above the removed `SDL_WM_SetIcon` goes with the call, and the
  comment beside the fourth palette byte follows its new name.
- The three cache variables are set without `FORCE`: a value given on the command line
  stays, and so does one an older `build/CMakeCache.txt` holds.
- The runner: this text first asked for `-DSDL_UNIX_CONSOLE_BUILD=ON` in
  `.github/workflows/retail.yml`. The session's permission system refused the author's edit
  of the workflow, and nobody made it another way. The image has to be built again in any
  case, so the packages go there and the workflow stays as it is. The hosted jobs of M2-12
  install these eight and four more, for Wayland.

Settled from what its author raised (pull request 180):

- The measured block is that of `e46238c`. The tests of the three labels are 20 now. Since
  M2-08 gave each of its files a first include, every line number this text gives in
  `G/global.c`, `G/menues.c` and `G/game.c` is one higher (`G/global.c:514`), and
  `E/display.c` includes `"plat_file.h"` on the line after `<plat_frame.h>`: its object
  still imports `abort` and no `__assert_fail`, and the acceptance command of M2-08 still
  passes.
- `-DSDL_UNIX_CONSOLE_BUILD=ON`, in the first measured bullet on the image, is a fact and
  nothing uses it.
- The eight packages take two lines of the `Containerfile`: one would pass 100 columns.
- With a hash that is not the release's, CMake fetches the archive several times before the
  configure stops: that break is slow and uses the network each time.
- The directories of SDL3's headers reach the original files as plain include directories,
  not `SYSTEM`. The build prints warnings since M2-02; no count of `baseline.py` rose.

Seen by its review, left as it is (pull request 180):

- `Engine/src/cache.c.o` imports `abort` where it imported `__assert_fail`: `display.h`
  brings `plat_types.h` in after `<assert.h>` has reached `cache.c`, so its one assertion
  (line 201) is the project's now.
- SDL3 is compiled with no optimisation level: the tree sets no `CMAKE_BUILD_TYPE`, and its
  `-O2` comes after the fetch, where this text puts it (M2-12).
- The 120 replays, played on the base and on the head: each trace equal, byte for byte.
- A debugger under the dummy driver: `SDL_RenderPresent`, `SDL_UpdateTexture`,
  `SDL_RenderTexture`, `_nextpage` and `plat_frame_show` are each reached 1218 times in
  `1.5/demo1`, `SDL_SetPaletteColors` 208 times. Called by hand there,
  `fullscreen_toggle_and_change_driver()` makes a second window and the demo goes on,
  `mouse_grab_toggle()` turns `mouse_grabbed()` from 1 to 0, and `_uninitengine()` leaves
  `surface` at 0.
- Left by the table as it is followed: `titleNameShort` is written and never read, and
  `else if (button != 4 && button != 5)` of `sdl_mouse_button_filter` can no longer be
  false (M2-06 replaces that code).
- The comment `// Install icon` gained ", once the window exists", and `G/dukewin.h` lost
  the blank line after its three removed lines.
- On the review machine SDL configures the video drivers `dummy`, `kmsdrm`, `offscreen`,
  `wayland` and `x11`. No window was opened and no pixel read back from a renderer.

## M2-06 Input through the platform layer

- Kind: non-simulation
- Depends: M2-05, M2-07
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -R "^input" --no-tests=error --output-on-failure && ctest --test-dir build -L "unit|retail|selfframes" --no-tests=error --output-on-failure && ! nm -A -u build/libGame.a build/libEngine.a build/libtrace.a build/libsound_off.a | grep -E " U (SDL_PollEvent|SDL_SetModState|SDL_free|SDL_UpdateJoysticks|SDL_OpenJoystick|SDL_CloseJoystick|SDL_GetJoysticks|SDL_GetJoystick(NameForID|Axis|Hat|Button)|SDL_GetNumJoystick(Axes|Buttons|Hats|Balls))$" && ! nm -u build/libplat.a | grep -E " U SDL_" && python3 tools/check/baseline.py --check "$(git merge-base origin/master HEAD)"'`
- Runs on: data

Goal: the calls that read the keyboard, the mouse and the joystick go into the library
`plat_sdl`; what the port makes of an event (the scan codes, the key filter, the mouse counters)
goes into the library `plat`, which names no SDL, and gets a test. `Engine/src/display.c` keeps no
SDL input call: it asks `plat` for the next event and does with it what the tree did. This issue
moves code and changes no behaviour. M2-05 left this code as it stood, translated to SDL3 and
untested.

M2-07 has made the library `plat_sdl` (`Platform/src/plat_host_sdl.c`, linking
`SDL3::SDL3-static`; `duke3d` links it after `plat`). This issue adds to that file. M2-15 adds its
video calls to it later.

Known before it starts: the line numbers below are of `b4376dd`, the tree with M2-07, counted
again on 2026-12-07. The change itself was made and measured in a scratch tree at `d189218`,
before M2-07: under "Measured", each count of the tree is given for `b4376dd` beside it, and
what the change makes of it there is the author's to measure. A number that differs from what
stands here is given and explained in the pull request; it stops the work only when nothing
accounts for it.

**What the tree does.** Read on 2026-12-06 at `d189218`, numbered at `b4376dd`; `E/` is
`Engine/src/display.c` unless a file is named, `G/` is `Game/src`.

- Two loops call `SDL_PollEvent`: `handle_events` (E/display.c:521, the call at 525), and
  `setupmouse` (:1295, the call at 1314), which drops what is pending after it holds the mouse.
  `_handle_events` (:531) calls `handle_events`. It is called from `CONTROL_GetInput`
  (G/control.c:490), `KB_KeyWaiting` (G/keyboard.c:109), `KB_FlushKeyboardQueue` (:134) and seven
  places of `G/menues.c` (1527, 1706, 1777, 1790, 1842, 3559, 3585), and from `_nextpage`
  (E/display.c:1379) and `_idle` (:1664). `KB_Getch` calls `_idle` in a loop
  (G/keyboard.c:116).
- `root_sdl_event_filter` (:482) sends a key to `sdl_key_filter` (:417), a mouse or joystick-ball
  motion to `sdl_mouse_motion_filter` (:324), a button to `sdl_mouse_button_filter` (:272) and the
  wheel to `sdl_mouse_wheel_filter` (:313). A joystick button is ignored. `SDL_EVENT_QUIT` calls
  `Error(EXIT_SUCCESS, ...)` (:511).
- `sdl_key_filter` drops a repeat (:422); on Ctrl and M calls `mouse_grab_toggle` (:435); on Alt
  and Return or keypad Enter calls `fullscreen_toggle_and_change_driver` (:444, defined at 395),
  then `keyhandler` three times with 0xE0, 0xB8 and 0xB8, then `SDL_SetModState` (:447-453);
  otherwise looks the key up in `scancodes[]` (:103, filled in `_platform_init`, lines 724-827) and
  gives `keyhandler` (G/keyboard.c:53) 0xE0 first for an extended key, then the low byte, plus 128
  for a release. `keyhandler` reads each byte through `_readlastkeyhit` (:657, of `lastkey`, :99)
  and writes `KB_KeyDown`, `KB_LastScan` and `keyIsWaiting` (G/keyboard.c:92-97).
- The release of Pause is dropped (:488). Return pressed with Shift held is the keypad's Enter
  until Return goes up (`handle_keypad_enter_hack`, :364).
- The mouse: a button's number 3 and 2 swap, so that bit 1 is the right button; a press sets the
  bit, a release flips it (:297, 299), a button above the right one is dropped (:287); the wheel
  sets bit 3 (up) or 4 (down) (:316, 318), which `readmousebstatus` (:1333) clears after the read.
  A motion adds to `mouse_relative_x` and `mouse_relative_y` when the window holds the mouse, clears
  them when it does not, and does nothing with no `surface` (:326-336). A joystick ball replaces
  them with its movement divided by 100 (:331-332), whatever the grab. `readmousexy` (:1322) gives
  them shifted left by 2 and clears them. `setupmouse` is called from `init_new_res_vars` (:136).
- The joystick: `_joystick_init` (:538, reads `BUILD_SDLJOYSTICK`), `_joystick_deinit` (:604),
  `_joystick_update` (:618), `_joystick_axis` (:628), `_joystick_hat` (:638), `_joystick_button`
  (:648). Their callers are `G/control.c` (582, 616, 627, 638, 652, 668, 753, 773, 849, 927) and
  `G/cvar_defs.c` (78, 84, 97). All six are also declared in `E/display.h` (59-64) and
  `G/joystick.h` (8-13).
- The table has 102 keys with a code, 101 different codes: Print Screen and SysRq both give 0xE037.
  The codes are those of `RECON: KEYBOARD.H:17-129` (106 `sc_` constants; Game/src/keyboard.h has
  the same 106 names and values, `diff` of their `#define` lines prints nothing), but `sc_None`,
  `sc_Bad`, `sc_LastScanCode` and the aliases `sc_Enter` and `sc_Plus`: every other constant is
  made by a key. An extended key goes through 0xE0 and `extscanToSC` (G/keyboard.c:418-432), which
  gives 15 constants: 0x5A, 0x5E, 0x5F and 0x61 to 0x6C.

**New files.** `Platform/src/plat_input.h` and `plat_input.c`, in the library `plat`, with the
options of new code. Neither includes an SDL header or names an SDL function; `libplat.a` imports
no `SDL_` symbol. `plat_input.h` includes `<plat_types.h>` alone; `plat_input.c` includes
`<plat_input.h>` alone. A comment of the new files that points into the tree names a file and
a function, never a line number: the next change above it makes the number stale.

The host, defined in `Platform/src/plat_host_sdl.c` (a test of `plat` defines them itself):

| Declaration | What it does |
|---|---|
| `struct plat_host_event` | `u8 kind, down, repeat, button; u16 usage, mods; i32 x, y` |
| `b32 plat_host_poll(struct plat_host_event *out)` | One `SDL_PollEvent`. 1 and `*out` set; 0 and `*out` not written when no event waits |
| `void plat_host_clear_mods(void)` | `SDL_SetModState(SDL_KMOD_NONE)` |
| `void plat_joystick_init(void)` | `_joystick_init`, with the same messages |
| `void plat_joystick_deinit(void)` | `_joystick_deinit`, with the same messages |
| `b32 plat_joystick_update(void)` | 0 with no stick open; else `SDL_UpdateJoysticks()` and 1 |
| `i32 plat_joystick_axis(i32 axis)` | `SDL_GetJoystickAxis`; 0 with no stick open |
| `i32 plat_joystick_hat(i32 hat)` | `SDL_GetJoystickHat`; -1 with no stick open |
| `b32 plat_joystick_button(i32 button)` | `SDL_GetJoystickButton(...) != 0`; 0 with no stick open |

`plat_host_poll` fills the struct, all of it set, from the SDL event:

| `kind` | SDL event | Other fields |
|---|---|---|
| `PLAT_HOST_KEY` (1) | `SDL_EVENT_KEY_DOWN`, `SDL_EVENT_KEY_UP` | `down`, `repeat`; `usage` is `(u16)key.scancode`; `mods` is `PLAT_MOD_SHIFT` (1), `PLAT_MOD_CTRL` (2) and `PLAT_MOD_ALT` (4) for each of `key.mod & SDL_KMOD_SHIFT`, `SDL_KMOD_CTRL`, `SDL_KMOD_ALT` that is set |
| `PLAT_HOST_MOUSE_MOTION` (2) | `SDL_EVENT_MOUSE_MOTION` | `x`, `y` are `(i32)motion.xrel` and `yrel` |
| `PLAT_HOST_MOUSE_BUTTON` (3) | `SDL_EVENT_MOUSE_BUTTON_DOWN`, `_UP` | `button` is `button.button`; `down` |
| `PLAT_HOST_MOUSE_WHEEL` (4) | `SDL_EVENT_MOUSE_WHEEL` | `y` is 1, -1 or 0 for `wheel.y` above, below or equal to 0 |
| `PLAT_HOST_JOY_BALL` (5) | `SDL_EVENT_JOYSTICK_BALL_MOTION` | `x`, `y` are `jball.xrel` and `yrel` |
| `PLAT_HOST_QUIT` (6) | `SDL_EVENT_QUIT` | none |
| `PLAT_HOST_OTHER` (0) | every other event, joystick buttons among them | none |

The usage numbers are the USB keyboard page's, and SDL's scan codes are those numbers: Return is
0x28, A is 0x04, Right Alt is 0xE6 (`SDL_scancode.h` of SDL 3.4.22).

The library `plat`:

| Function | What it does |
|---|---|
| `u16 plat_input_key_code(u16 usage)` | The table: the DOS code of a usage, 0xNN or 0xE0NN for an extended key, 0 for a usage with none or past the table (231 entries). 102 usages have a code, those of the old `scancodes[]` |
| `b32 plat_input_next(struct plat_input_event *out, enum plat_mouse_mode mode)` | Takes one event from `plat_host_poll`. 0 when none waits, `*out` not written. Else 1 and `*out` set: `kind`, `count`, `bytes` |
| `void plat_input_clear_mods(void)` | Calls `plat_host_clear_mods` |
| `void plat_input_drain(void)` | Calls `plat_host_poll` until it gives 0, at most `PLAT_INPUT_DRAIN_MAX` (65536) times |
| `void plat_mouse_clear(void)` | The motion count becomes 0, 0. The buttons stay |
| `void plat_mouse_take(i32 *x, i32 *y)` | The count into `*x`, `*y`, then 0, 0 |
| `i32 plat_mouse_buttons(void)` | The button bits, then bits 3 and 4 cleared |

`struct plat_input_event` is `u8 kind, count, bytes[3]`. `kind` and `mode` are enums:

| Name | Value | Meaning |
|---|---|---|
| `PLAT_INPUT_NONE` | 0 | nothing for the engine: the event was dropped, or changed the mouse only |
| `PLAT_INPUT_KEYS` | 1 | give `bytes[0]` to `bytes[count - 1]` to `keyhandler` |
| `PLAT_INPUT_FULLSCREEN` | 2 | switch the video mode, give the bytes, then call `plat_input_clear_mods` |
| `PLAT_INPUT_GRAB_TOGGLE` | 3 | free the mouse if it is held, hold it if it is free |
| `PLAT_INPUT_QUIT` | 4 | leave the game |
| `PLAT_MOUSE_NO_VIDEO` | 0 | there is no window: a motion is dropped |
| `PLAT_MOUSE_FREE` | 1 | a window that does not hold the mouse: a mouse motion clears the count |
| `PLAT_MOUSE_GRABBED` | 2 | the window holds the mouse: a mouse motion adds to the count |

`plat_input_next` does for a host event what the tree did, in the tree's order:

- A key, on release of Pause: nothing. A repeat: nothing.
- Ctrl and M, pressed: `PLAT_INPUT_GRAB_TOGGLE`, no bytes.
- Alt and Return, or Alt and keypad Enter, pressed: `PLAT_INPUT_FULLSCREEN`, 3 bytes 0xE0, 0xB8,
  0xB8.
- Otherwise the code is the table's, except for Return: pressed with Shift held it takes the code
  of keypad Enter and sets a flag; released with the flag set it takes that code and clears the
  flag. A usage with no code: nothing. Else `PLAT_INPUT_KEYS`: for an extended code 0xE0, then
  the table's low byte for the usage (not the keypad's: for Return it is 0x1C, the same), plus
  0x80 on a release. One byte or two.
- A button: only 1 (left), 2 (middle) and 3 (right) count. 3 becomes 2 and 2 becomes 3. A press
  sets bit `button - 1` of the button bits, a release flips it.
- The wheel: `y` above 0 sets bit 3, below 0 bit 4.
- A mouse motion: dropped with `PLAT_MOUSE_NO_VIDEO`; with `PLAT_MOUSE_GRABBED` it adds `x` and
  `y` to the count; with `PLAT_MOUSE_FREE` it sets the count to 0, 0. A ball: dropped with
  `PLAT_MOUSE_NO_VIDEO`, else the count becomes `x / 100` and `y / 100`, towards 0.
- `PLAT_HOST_QUIT`: `PLAT_INPUT_QUIT`. Any other event: `PLAT_INPUT_NONE`.
- `count` is 0 and `kind` `PLAT_INPUT_NONE` unless one of the lines above says otherwise.

Where the original or the tree does what no code of ours needs to say aloud: the table is indexed
by the host's number, so an `SDL_Scancode` past 511 or a usage past 230 is dropped where the tree
read `scancodes[]` out of range (undefined); a button numbered 0 is dropped where the tree shifted
by -1 (undefined). SDL sends neither.

**`Engine/src/display.c`.** Functions by name; the numbers are those of `b4376dd`.

- These go, with their comments: `BUILD_SDLJOYSTICK` (37); `mouse_relative_x`, `mouse_relative_y`
  and `mouse_buttons` (96-98); `scancodes` (103) and its `memset` and 102 assignments in
  `_platform_init` (724-827); `sdl_mouse_button_filter` (272), `sdl_mouse_wheel_filter` (313),
  `sdl_mouse_motion_filter` (324), `handle_keypad_enter_hack` (364), `sdl_key_filter` (417),
  `root_sdl_event_filter` (482); `joystick` (537) and the six `_joystick_` functions (538-654); the
  local `event` of `setupmouse`.
- `handle_events` (521) becomes: `while (plat_input_next(&event, mouse_mode()))`, and for each
  event a `switch` on `event.kind`. `PLAT_INPUT_KEYS` calls `feed_keys`. `PLAT_INPUT_FULLSCREEN`
  calls `fullscreen_toggle_and_change_driver()`, `feed_keys`, then `plat_input_clear_mods()`.
  `PLAT_INPUT_GRAB_TOGGLE` calls `mouse_grab_toggle()`. `PLAT_INPUT_QUIT` calls
  `Error(EXIT_SUCCESS, "Exit through SDL\n")`. Two static functions join: `feed_keys(const struct
  plat_input_event *)` sets `lastkey` to each byte and calls `keyhandler()`; `mouse_mode()` gives
  `PLAT_MOUSE_NO_VIDEO` when `surface` is NULL, else `PLAT_MOUSE_GRABBED` when
  `SDL_GetWindowRelativeMouseMode(window)` is true, else `PLAT_MOUSE_FREE`. It is asked before each
  event, so that a Ctrl and M in the middle of a poll counts for the events after it, as it did.
- `setupmouse` calls `plat_mouse_clear()` where it cleared the two counts, and `plat_input_drain()`
  where it looped on `SDL_PollEvent`. `readmousexy` takes the counts with `plat_mouse_take` and
  gives them shifted left by 2 as before. `readmousebstatus` gives `plat_mouse_buttons()`.
- Stay as they are: `lastkey` and `_readlastkeyhit`, `fullscreen_toggle_and_change_driver`,
  `mouse_grabbed`, `mouse_grab_toggle`, `_handle_events`, `_nextpage`, `_idle`, the calls of
  `setupmouse` and of `getmousevalues`.
- `#include "plat_input.h"` is the line after `#include "plat_clock.h"` (63), outside every `#if`.
  `<SDL3/SDL.h>` stays: the video code needs it.
- `E/display.h` loses the six `_joystick_` declarations (59-64). `G/joystick.h` loses its six
  (8-13) and keeps `JOYSTICK_UpdateHats`.

**`Game/src`.** `G/control.c` and `G/cvar_defs.c` call `plat_joystick_init`, `_deinit`,
`_update`, `_axis`, `_hat` and `_button` where they called the `_joystick_` functions: the 10 and
the 3 lines above, and the comment `//SETBUTTON based on _joystick_button().` (G/control.c:665).
Nothing else on those lines changes. Each file gets `#include "plat_input.h"` as the line after
its `#include "joystick.h"` (29 and 19), before which no `#if` stands. `G/keyboard.c` is untouched.

**CMake.** `plat` gains `plat_input.c`. `duke3d` keeps linking `plat` and `plat_sdl`, `plat` first.
Two programs, both with the options of new files and no `SYSTEM` include of `Platform/src`:

| Program | Links | Tests |
|---|---|---|
| `tests/unit/test_input.c` | `plat` alone | `input`, label `unit` |
| `tests/unit/test_input_sdl.c` | `plat`, `plat_sdl` | `input_sdl` with `ENVIRONMENT "BUILD_SDLJOYSTICK=plat test stick"`, and `input_sdl_no_stick` (the argument `no_stick`) with `ENVIRONMENT "BUILD_SDLJOYSTICK=none"`, both label `unit` |

`test_input.c` includes `<plat_types.h>`, then `<keyboard.h>` (`Game/src` is a `SYSTEM` include
directory, as for `test_trace`) for the `sc_` constants. `test_input_sdl.c` includes
`<SDL3/SDL.h>`, which it gets from `plat_sdl`. It is a test of `plat_sdl` and names SDL:
M2-11's check does not read `tests/` for it. Each program's `main` is `i32 main(i32 argc,
char **argv)` and sets no variable itself.

**Cases of `input`.** The test's host is a queue of events it fills and a count of the calls of
`plat_host_clear_mods`. After each push the queue is empty again.

- The table: 102 rows of usage and `sc_` constant, taken from the old `scancodes[]` and written
  with the names of `RECON: KEYBOARD.H`. A row without an extended key has that code. A row with
  one has the code 0xE0 and the low byte, and the low byte, through the 15 pairs of
  `G/keyboard.c:418-432`, gives that constant. 16 rows are extended. Of 65,536 usages 102 have a
  code. The constants made are 0x01-0x53, 0x57-0x59, 0x5A, 0x5E, 0x5F and 0x61-0x6C: 101.
  Usage 0x46 (Print Screen) and 0x9A (SysRq) give 0xE037; Pause (0x48) gives 0x59.
- Keys, with no modifier: A down gives 1 byte 0x1E, up 0x9E. Right down gives 0xE0 0x4D, up
  0xE0 0xCD. Keypad Enter down gives 0xE0 0x1C. Left Ctrl down gives 0x1D, Left Shift up 0xAA.
  Pause down gives 0x59; Pause up gives `PLAT_INPUT_NONE` with `count` 0. A repeat of A, usage 3,
  usage 0x1FF down and up: the same.
- Return, no modifier: down 0x1C, up 0x9C. Return with Shift: down 0xE0 0x1C; then up with no
  modifier 0xE0 0x9C; then up again 0x9C. Return up with Shift and no press before: 0x9C.
- Ctrl and M down, and with Shift too: `PLAT_INPUT_GRAB_TOGGLE`, `count` 0. M down with no
  modifier: 0x32. M up with Ctrl: 0xB2. A repeat of Ctrl and M: `PLAT_INPUT_NONE`.
- Alt and Return down: `PLAT_INPUT_FULLSCREEN`, `count` 3, bytes 0xE0 0xB8 0xB8. Alt and keypad
  Enter down: the same kind and count. Alt and Return up: 0x9C. `plat_host_clear_mods` has been
  called 0 times; after `plat_input_clear_mods()`, once.
- Buttons: 3 down gives bit 1 (2), then up 0. 2 down gives 4, up 0. 1 down gives 1; with 3 and 2
  down 7; 1 up 6; 1 up again 7 (the flip); then 1, 2 and 3 up give 0. Buttons 4, 5, 6 and 0 down:
  the bits stay 0.
- The wheel: `y` 1 gives 8 and the next read 0; `y` -1 gives 16; both and button 1 give 25, then 1;
  `y` 0 changes nothing.
- Motion: held, (3, -2) and (4, 5) give (7, 3) at the take and (0, 0) at the next. Held (3, 3)
  then no video (9, 9): (3, 3). Held (3, 3) then free (9, 9): (0, 0). Ball (250, -250) after
  held (3, 3): (2, -2) with the mode held and with it free; with no video the ball is dropped
  and (3, 3) stays. Ball (100, -199): (1, -1); (99, -99): (0, 0). `plat_mouse_clear` after
  held (3, 3) gives (0, 0) and leaves button 1 set.
- `PLAT_HOST_QUIT`: `PLAT_INPUT_QUIT`. `PLAT_HOST_OTHER`: `PLAT_INPUT_NONE`. With no event
  waiting `plat_input_next` gives 0 and does not write `*out`. After 8 key events,
  `plat_input_drain()` has taken all 8.

**Cases of `input_sdl`.** The test runs `SDL_Init(SDL_INIT_EVENTS | SDL_INIT_JOYSTICK)` only: no
window, no sound, no video driver. Right after it the test calls `plat_input_drain()`: SDL
queues events of its own for the devices it finds, and the machine of the measurements has a
joystick device. The cases of events come before the virtual joystick is attached.

- The table by SDL's names: the 102 pairs of `SDL_SCANCODE_` constant and old code, each
  `plat_input_key_code((u16)scancode)` equal; and of the 512 scan codes 102 have a code.
- Pushed with `SDL_PushEvent` and polled with `plat_host_poll`, with nothing left after it:
  A down, no modifier: `kind` 1, `down` 1, `repeat` 0, `usage` 4, `mods` 0, `x` and `y` 0. Keypad
  Enter up, repeat, with `SDL_KMOD_LSHIFT | SDL_KMOD_RCTRL`: `down` 0, `repeat` 1, `usage` 88,
  `mods` 3. A key with `SDL_KMOD_RSHIFT`: `mods` 1; `LCTRL`: 2; `LALT` or `RALT`: 4;
  `SDL_KMOD_CAPS | SDL_KMOD_NUM`: 0.
- Motion with `xrel` -2.9 and `yrel` 2.9: `x` -2, `y` 2. A right-button press: `kind` 3, `button`
  3, `down` 1; the release of `SDL_BUTTON_X2`: `button` 5, `down` 0. Wheel `y` 1.5: 1; -0.25: -1;
  0 with `x` 3: 0.
- Ball `xrel` -300, `yrel` 7: `kind` 5, `x` -300, `y` 7. A joystick button press, and
  `SDL_EVENT_WINDOW_SHOWN`: `kind` 0 and `down`, `x`, `y` 0. `SDL_EVENT_QUIT`: `kind` 6.
- `SDL_SetModState(SDL_KMOD_LALT | SDL_KMOD_LSHIFT)` makes `SDL_GetModState()` non-zero;
  after `plat_host_clear_mods()` it is 0.
- A virtual joystick of 2 axes, 3 buttons and 1 hat, named `plat test stick`, made with
  `SDL_AttachVirtualJoystick`. With `BUILD_SDLJOYSTICK` its name, after `plat_joystick_init()`:
  `plat_joystick_update()` is 1; with axis 1 at -1234 `plat_joystick_axis(0)` is 0 and `(1)` is
  -1234; with button 2 down `plat_joystick_button(0)` is 0 and `(2)` is 1, and 0 again with it
  up; with the hat at `SDL_HAT_RIGHTUP` `plat_joystick_hat(0)` is `SDL_HAT_RIGHTUP`. After
  `plat_joystick_deinit()`, with axis 1 at 777 and button 2 down: update 0, axis 0, button 0,
  hat -1. With `BUILD_SDLJOYSTICK=none` (`input_sdl_no_stick`) the same four values hold right
  after `plat_joystick_init()`.

**Measured** on 2026-12-06 with this change in a scratch tree at `d189218`, GCC 16.2.1, SDL
3.4.22. `Platform/src/plat_host_sdl.c` and the library `plat_sdl` were made as M2-07 says, no
more than this change needs. The counts given for `b4376dd` were taken on 2026-12-07 on that
tree as it is, without the change.

- Before the change the acceptance command exits 8 at its first `ctest`: `No tests were found!!!`
  for `^input`, on `b4376dd` too. The `nm` part alone lists 15 imports, all in `display.c.o`,
  on `d189218` and on `b4376dd` alike:
  `SDL_PollEvent`, `SDL_SetModState`, `SDL_free`, `SDL_UpdateJoysticks`, `SDL_OpenJoystick`,
  `SDL_CloseJoystick`, `SDL_GetJoysticks`, `SDL_GetJoystickNameForID`, `SDL_GetJoystickAxis`,
  `SDL_GetJoystickHat`, `SDL_GetJoystickButton` and the four `SDL_GetNumJoystick` names. The four
  libraries imported 49 `SDL_` names at `d189218` and 34 with the change. At `b4376dd` they
  import 47: 46 in `display.c.o`, and `SDL_Quit` in `global.c.o`.
- With it, at `d189218`, the command exited 0: the 23 tests of the three labels passed (the 20
  of `d189218` and `input`, `input_sdl`, `input_sdl_no_stick`), and the three traces were
  identical to DOS. The three frame tests passed too: no frame moved. `baseline.py --check`
  printed `not worse`; `Engine/src/display.c` had 42 warnings before and after, and the
  functions longer than 70 lines of the whole tree fell from 127 to 126 (`_platform_init`, 153
  lines, became short). `tools/check/style.py --check d189218` passed: the `brace` count of
  `display.c` fell from 82 to 60 and its `type` from 187 to 165, `display.h` 70 to 63,
  `joystick.h` 7 to 0. `converge.py --check` still held.
- At `b4376dd`, before the change: 22 tests of the three labels, so 25 with the three new
  ones; 37 warnings in `Engine/src/display.c`; 127 functions longer than 70 lines, among them
  `_platform_init` with 150; and `style.py --print` counts `brace` 77 and `type` 161 for
  `display.c`, `type` 69 for `display.h` and 7 for `joystick.h`.
- `libplat.a` imports no `SDL_` symbol; `plat_input.c.o` imports `abort`, `fprintf`, `stderr`,
  `__stack_chk_fail` and the two host functions. `libplat_sdl.a` imports the 15 names above and
  `SDL_Init`, `SDL_GetError`, `SDL_QuitSubSystem`. At `b4376dd` it imports `SDL_DelayNS` and
  `SDL_GetTicksNS`, M2-07's, which stay.
- A gdb session on the built port under the dummy drivers, stopped at tic 60 of `1.5/demo1`,
  pushed 36 events with `SDL_PushEvent` and called `_handle_events()` after each: keys A, Right,
  keypad Enter, Return with and without Shift, Pause, Print Screen, SysRq, Ctrl, Alt, a repeat, an
  unknown usage; mouse motion, three buttons, the side buttons, the wheel; Ctrl and M held and
  free; a joystick ball held and free and a joystick button; Alt and Return, Alt and keypad
  Enter. After each it read `KB_KeyDown`, `KB_LastScan`, `mouse_grabbed()` and
  `getmousevalues`. `d189218` and the change gave the same 36 lines, and the same exit after
  `SDL_EVENT_QUIT`. Their standard output of 4 seconds of `1.5/demo1` is the same too, the
  joystick lines included. Standard error is not: one line of it carries a line number of
  `control.c` (below, seen by the reviews).
- Polls, with gdb breakpoints counting calls up to the last tic of the corpus line, under
  `DN3D_UNTIMED=1`: in `1.5/demo1` (2706 tics) `_nextpage` 1218, `CONTROL_GetInput` 902,
  `KB_KeyWaiting` 603, `KB_FlushKeyboardQueue` 6, `_idle` 0, `getinput` 0: 2729 polls. In
  `1.5/demo2` (3936 tics) 1628, 1312, 603, 6, 0, 0; in `1.5/demo3` (3237 tics) 1395, 1079, 603,
  6, 0, 0. Not measured: a recorded game, which needs a player.
- Breaks: 66 single changes of `plat_input.c` and `plat_host_sdl.c` (a code of the table, the
  release bit, the repeat, Pause, each of the chords, the keypad hack and its flag, the button
  swap, the flip, the wheel bits and their clear, each mode of the motion, the ball's divisor
  and its replace, the take and the clear, the drain, the host's modifier bits, usage, truncation,
  wheel sign, button, ball and quit, the stick's axis, hat, button, update and its handle, the
  `none` and the name) each fail at least one of the three tests. One does not: leaving out
  `SDL_CloseJoystick` in `plat_joystick_deinit`.

- Tested by the acceptance command: each case above, so that a change of one code of the table,
  of a byte, a bit, a mode or a sign of the filters, of a field the host fills, of one of the
  six joystick functions or of the choice by `BUILD_SDLJOYSTICK` fails it (the choice by
  name only where SDL lists another stick before the test's, as on the machine of the first
  review; the choice of `none` on every machine); an object of the
  engine or the game that still imports one of the 15 names; an SDL symbol in `libplat.a`; a port
  that does not build, whose traces differ from DOS or whose frames differ from its own.
- Not tested by it: that `handle_events` does what the dispatch above says (it needs the whole
  engine; the gdb session above is how it was judged, and the diff is read against that list);
  `mouse_mode()`; the shift by 2 in `readmousexy`; that `setupmouse` still drops what is pending;
  that `plat_joystick_deinit` closes the device (a refcount no test reads); the joystick's
  messages; a real keyboard, mouse or joystick; the number and the places of the polls; that
  Game/src/keyboard.h and `RECON: KEYBOARD.H` agree (the test takes its constants from the first;
  the 106 `#define` lines are equal today: `sh tools/check/fetch_refs.sh`, then `diff` of
  `grep -E '^#define +sc_'` of the two files).

**Sampled once per tic.** AGENTS.md section 9 asks for input sampled once per tic and for no
callback that touches game state. The second holds before and after: no SDL event filter or
callback is set, `plat_input_next` is pulled by `handle_events` and nothing in `plat` calls the
engine or the game. The first is not made here, and the places stay as they are:

- A recorded game: `getinput` runs from `faketimerhandler` once for each tic it admits
  (G/game.c:820, after the test at 801), and `CONTROL_GetInput` polls before it reads. The other
  polls decide what `menus`, `cheats`, the Escape of `checksectors` and the Look keys of
  `processinput` (G/player.c:2711, 2725) see in between; one poll per tic would move them by up
  to a frame.
- A played demo: `ready2send` is 0 (G/game.c:8882), `faketimerhandler` returns at 801 and
  `getinput` never runs: the measured polls above come from `nonsharedkeys` (G/game.c:6616),
  `probe` (G/menues.c:809), `_nextpage` and `KB_KeyWaiting`. A fixed point would be a new call in
  the loop of `playback` (G/game.c:8809), and `KB_KeyWaiting` there (:8875) is what leaves the demo.
- The menus and the screens that wait for a key: 13 loops of `G/game.c` are `while(
  !KB_KeyWaiting() ...)` (2371, 2384, 2406, 8287, 9710, 9717, 9724, 9731, 9834, 9861, 9905, 9914,
  9967), three with an empty body: the poll is the only thing in them. `KB_Getch` loops on `_idle`.
  No tic passes there.
- On DOS the keyboard is an interrupt: `KB_KeyDown` is `volatile` (`RECON: KEYBOARD.H:150`) and
  changes between any two instructions. Many polls are closer to that than one.
- What only the EXE decides (MACT has no source): when `CONTROL_GetInput` updates the button
  states, how the handler maps the 0xE0 and 0xE1 sequences and Pause, the size of the character
  queue and what a full one does, whether `KB_FlushKeyboardQueue` and `CONTROL_ClearButton` clear
  `KB_KeyDown`. M6-10 reads `CONTROL_GetInput`; nothing owns the keyboard handler and the queue.

**Scaling stays.** The shift by 2 of `readmousexy` (E/display.c:1324, 1326) stays in `display.c`.
The division of a ball by 100 moves with the filter into `plat_input.c`. The multiplications by
the sensitivities (`G/control.c:500`, 526, 530), the float scale and the dead zone of the joystick
(`JoyAnalogScale`, 84, 614-655, 814, 847) stay where they are. M6-10 owns all of them.

Where the original does something else, left to the issue that owns it: the tree reads
`KB_KeyDown` through `ACTION()` (`G/control.c:89`) where the original reads the button states
(`RECON: MACT/CONTROL.H:49`, `146-149`); `KB_Getch` gives the last scan code behind one flag
(`G/keyboard.c:113-125`) where `RECON: KEYBOARD.H:182-185` describes a queue;
`KB_FlushKeyboardQueue` clears `KB_KeyDown` as well (`G/keyboard.c:136`); `getinput` puts
`ud.auto_aim` and `ud.weaponautoswitch` in bits 6 and 7 (`G/player.c:1874-1875`) where the
original has Look_Left and Look_Right (`RECON: PLAYER.C:2553-2554`), and `processinput` reads those
keys itself (`G/player.c:2711`, `2725`): M3-15 with `player.c`.

Settled from what its author raised (pull request 186):

- The library `plat_sdl` links `SDL3::SDL3-static` as `PUBLIC`, where M2-07 wrote `PRIVATE`:
  that is how `test_input_sdl` gets `<SDL3/SDL.h>` from it, as the CMake paragraph above says
  it does.
- `Platform/src/plat_host_sdl.c` includes `<SDL3/SDL.h>` where it included
  `<SDL3/SDL_timer.h>`: it reads events and the joystick now.
- The balls (100, -199) and (99, -99) of the motion cases are pushed with the mode held.
- The comment `/* !!! rcg TEMP */` goes with `root_sdl_event_filter`.
- The table is constant, where `scancodes[]` held zeros until `_platform_init` filled it. No
  poll comes before that. Read in `main` of `G/game.c`, not run: nothing between its first
  line and its call of `_platform_init` calls `_handle_events`, `_idle`, `_nextpage` or a
  function of `KB_` or `CONTROL_`; the `getch` there is `getchar` (`G/dukeunix.h`).
  `_platform_init` runs again from `fullscreen_toggle_and_change_driver` and from
  `G/menues.c`, where it filled the same values again.
- Measured by the author on the head, beside the counts of `b4376dd` above: 25 tests of the
  three labels; 32 `SDL_` names in the four libraries, 31 of them in `display.c.o`; 37
  warnings in `display.c`; 126 long functions; `brace` 55 and `type` 139 for `display.c`,
  `type` 62 for `display.h` and 0 for `joystick.h`. The acceptance command takes 89 to 109
  seconds, the 120 replays pass, and `bincmp.sh` against the base exits 1 with
  `display.c.o`, `control.c.o` and `plat_host_sdl.c.o` changed.
- Not run by the author: the debugger session of "Measured". What the command cannot test
  is read in the diff against the list under "`Engine/src/display.c`".

Settled after the first review (pull request 186, rejected on row 13):

- The comment above the three bytes of the chord in `plat_input_next` said that Right Alt
  goes down. No byte of the three is a press: 0xE0 is the prefix of an extended key, and
  each 0xB8 is the code 0x38 of an Alt key with the bit of a release. The comment says
  that.
- The comments of `PLAT_MOUSE_FREE` and `PLAT_MOUSE_GRABBED` in `plat_input.h` say "a mouse
  motion", the words of this issue: a ball replaces the count in both. That of
  `PLAT_MOUSE_NO_VIDEO` keeps "a motion": the mouse's and the ball's are both dropped there.
- `readmousexy` gives its two locals the value 0 before `plat_mouse_take` writes them
  (AGENTS.md, section 8).
- The text of the pull request carries the acceptance command itself, beside its output and
  status (AGENTS.md, section 13).
- Two sentences of this issue were at fault and are corrected above: `extscanToSC` gives 15
  constants up to 0x6C, not "0x5A to 0x69"; and the test of the choice by name has a limit,
  which the sentence "Tested by the acceptance command" now gives.
- Three other comments the change added said more than the code under them, and the author
  narrowed them in its answer: the one at the head of `plat_input.c` (the table holds the
  codes `keyhandler` takes, Pause as 0x59 among them, not those of a PC keyboard), and the
  two of the joystick, above `open_stick` in `plat_host_sdl.c` and above
  `plat_joystick_init` in `plat_input.h` (no stick is opened when SDL lists none or when
  the open fails).
- No code changes but the two locals. The first review saw the code, the tests and the
  traces hold on every other row.

Seen by its second review, left as it is (pull request 186, accepted, merged as `3e1a3db`):

- No row. 156 breaks of the listed cases, 85 in `plat_input` and 71 in the host and CMake,
  each killed by a test or, for eight, stopped by the compiler and made again another way.
  The 123 traces of the port are the same bytes on base and head.
- A debugger session of the review, which the author had not run: 53 events pushed with
  `SDL_PushEvent` at the 60th `domovethings` of `1.5/demo1`, `_handle_events()` after each,
  then `KB_KeyDown`, `KB_LastScan`, `mouse_grabbed()`, `readmousebstatus`, `readmousexy`
  and `SDL_GetModState()`: the same 55 lines on base and head.
- One line the port prints differs between base and head, on standard error:
  `STUB: CONTROL_ClearAssignments` names `control.c:471` before and `control.c:472` after.
  It carries `__LINE__`, and the include this issue adds to `control.c` moves it.
- Breaks beyond the listed cases that pass the three tests: a press that flips its bit
  where it sets it (no case presses a button that is down); `SDL_CloseJoystick` or
  `SDL_QuitSubSystem(SDL_INIT_JOYSTICK)` left out of `plat_joystick_deinit`; the search
  stopped at the first stick of the wanted name (differs with two sticks of one name); a
  drain bound of 8; `bytes[0]` of `*out` written with no event waiting.
- `event` in `handle_events` and in `plat_host_poll` is not given a value where it is
  declared (AGENTS.md, section 8); each is written before it is read, and no tool counts it.
- The comment of `usage` in `plat_input.h`, "usage number of the USB keyboard page", the
  words of this issue: SDL's scancodes from 257 on are not of that page. None has a code.
- After a key with no code `lastkey` keeps its last byte, where the old filter left 0.
  `keyhandler` alone reads it, and `feed_keys` writes it before each call.
- The choice of the stick by name was judged because a gamepad is plugged into the machine
  of the reviews.
- On `3e1a3db` the acceptance command exits 0 in 114 seconds on a built tree: 3 of 3, 25 of
  25, `baseline: not worse`. The four libraries import 32 `SDL_` names there.

Not here: the window, the grab (`mouse_grabbed`, `mouse_grab_toggle`), the video switch and
`fullscreen_toggle_and_change_driver` (M2-15); `SDL_Init`,
`SDL_QuitSubSystem` and `SDL_GetWindowRelativeMouseMode`, which the video code keeps; the scaling,
the button states and the keyboard queue (M6-10 and what it leaves); the layer check (M2-11); the
headers `G/joystick.h` and `E/display.h` stay, short of the lines above (M2-17).

## M2-07 Clock through the platform layer

- Kind: non-simulation
- Depends: M2-05
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -R "^plat_clock" --no-tests=error --output-on-failure && ctest --test-dir build -L "unit|retail|selfframes" --no-tests=error --output-on-failure && ! nm -A -u build/libGame.a build/libEngine.a build/libtrace.a build/libsound_off.a | grep -E " U (clock|time|localtime|SDL_GetTicks|SDL_GetTicksNS|SDL_Delay|SDL_DelayNS)$" && python3 tools/check/baseline.py --check "$(git merge-base origin/master HEAD)"'`
- Runs on: data

Goal: the game's clock and every other reading of time go through `Platform/src/plat_clock.c`.
No object of `Engine/src` or `Game/src` imports SDL's timer or the C library's clock.

**What DOS does, and what the tree does.** `inittimer` schedules `timerhandler` 120 times a
second (`RECON: GAME.C:179-182`; `TICRATE`, `RECON: DUKE3D.H:105`) and `timerhandler` adds 1
to `totalclock` (`RECON: GAME.C:174-177`): the clock moves under the program, between any two
instructions. The tree has no interrupt. Its `sampletimer` adds what has passed since it was
last called, and three places call it: `getpackets` (`G/game.c:466`), the main loop
(`G/game.c:8494`) and the bonus screen (`G/game.c:10112`), as numbered at `9930ac8`. Between
two calls the clock stands still. This issue changes neither the three places nor that
mechanism: it moves the arithmetic and the host's clock out of the engine.

**New files.** `Platform/src/plat_clock.h` and `plat_clock.c`, in the library `plat` of M2-04:

| Function | What it does |
|---|---|
| `void plat_clock_start(i32 rate)` | The clock counts `rate` units a second from now. A second call starts a new count. |
| `void plat_clock_stop(void)` | Samples give 0 until the next start. |
| `i32 plat_clock_sample(void)` | The whole units since the start, less those that earlier samples gave. 0 before a start. |
| `u32 plat_clock_ms(void)` | The host's clock in milliseconds. |
| `void plat_clock_wait_ms(u32 ms)` | Waits that long. |
| `clock_t plat_clock(void)` | The C library's `clock`. |
| `time_t plat_time(time_t *out)` | The C library's `time`. |
| `struct tm *plat_localtime(const time_t *when)` | The C library's `localtime`. |
| `u64 plat_host_ns(void)` | The host's monotonic clock in nanoseconds. |
| `void plat_host_wait_ns(u64 ns)` | The host's wait. |

- The units are counted from the start, not from the last sample:
  `(now - start) * rate / 1000000000` in `u64`, so that no fraction is lost between two
  samples. A host time below the last one read counts as the last one.
- `DN3D_UNTIMED=1` (M1-11) moves here. With it `plat_clock_sample` gives 4 at each call,
  started or not, and does not call `plat_host_ns`. Any other value is as no variable. The
  constant 4 and the comment that derives it move from `E/display.c` to `plat_clock.c`.
- The last two functions are declared in `plat_clock.h` and defined in
  `Platform/src/plat_host_sdl.c`, as `SDL_GetTicksNS()` and `SDL_DelayNS(ns)`
  (`SDL_timer.h:213` and `281` of SDL 3.4.22). That file is the only new one that includes an
  SDL header. It is a library of its own, `plat_sdl`, which links `SDL3::SDL3-static`;
  `duke3d` links `plat` and `plat_sdl`. `plat` names no SDL: a unit test links `plat` and
  defines the two host functions itself. M2-06 and M2-15 add their SDL calls to `plat_sdl`.
- The three functions of the C library are a seam as M2-08's: argument for argument, no
  behaviour of their own.

**`Engine/src/display.c`.** Functions by name; the numbers are those of `9930ac8`, where
M2-05 landed.

- `inittimer` (1747) calls `plat_clock_start(tickspersecond)` and returns 0. `uninittimer`
  (1776) calls `plat_clock_stop()`. `sampletimer` (1791) is
  `totalclock += plat_clock_sample();`.
- These go, with their comments: `timerfreq`, `timerlastsample`, `timerticspersec`,
  `usertimercallback` (1716 to 1719), `installusertimercallback` (1726), `gettimerfreq`
  (1836), `UNTIMED_TIC_CLOCK` (1786), the two declarations and the four definitions of
  `TIMER_GetPlatformTicksInOneSecond` and `TIMER_GetPlatformTicks` (57, 58, 1865 to 1885),
  and the comment "FIX_00007" above the block. Measured with `grep`: nothing outside the
  block names them.
- `getticks` (1825) goes with what it feeds: `last_render_ticks`, `total_render_time` and
  `total_rendered_frames` (116 to 118) and the lines of `_setgamemode` (917) and `_nextpage`
  (1412 to 1419) that set them. Measured: no file but `display.c` names the two counters.
  The declaration of `getticks` leaves `E/display.h`.
- `_platform_init` (697; the call at 703) seeds the host's `rand` with
  `srand(plat_clock_ms())`, where it took SDL's milliseconds. What `rand` is, is M5-02's
  subject.
- `_idle` (1690) waits with `plat_clock_wait_ms(1)`.
- `#include "plat_clock.h"` is the line after `#include "plat_file.h"` (74), which stands
  after `<assert.h>`: the file's assertions stay the project's (M2-08).

**`Game/src`**, as numbered at `9930ac8`.

- `G/config.c:127` and `128`: the two `clock()` become `plat_clock()`. It is the wait of
  `RECON: CONFIG.C:181-182`, which stays a loop.
- `G/console.c:419`: `plat_time(NULL)`. `G/game.c:10600` and `10601`: `plat_time` and
  `plat_localtime`.
- `_dos_getdate` (`G/global.c:436`) has no caller, and the 1.5 source has no such function
  (`grep` over `build/refs/recon`). It goes, with `struct dosdate_t` and the prototype in
  `G/dukeunix.h:50-58` and, while that file exists, in `G/dukewin.h:32-40`.
  `Game/src/global.c` then has 38 hunks where 39 are committed: run
  `python3 tools/check/converge.py --count` and commit `tools/check/converge.json`.
- `#include "plat_clock.h"` is the first directive of `config.c`, `console.c` and `game.c`,
  before every `#if`, or the second where `"plat_file.h"` is the first (M2-08 measured why).

**CMake.** `plat` gains `plat_clock.c`. `plat_sdl` is built as `plat` is. One program,
`tests/unit/test_plat_clock.c`, two tests of label `unit`: `plat_clock` with
`ENVIRONMENT "DN3D_UNTIMED=0"`, and `plat_clock_untimed`, which gives it the argument
`untimed`, with `ENVIRONMENT "DN3D_UNTIMED=1"`. The test sets no variable itself: `setenv` is
not C17 and MinGW-w64 does not declare it. Its `main` is `i32 main(i32 argc, char **argv)`.

**Cases.** The test's host is a time it sets, a sum of the waits and a count of the reads.

- Before a start: 0.
- After `plat_clock_start(120)`: 0 at the same time; 120 one second later; then 0.
- 8,333,333 ns after that: 0. One nanosecond more: 1.
- At 3600 seconds after the start: 431,879, the hour's 432,000 less the 121 given.
- The host back at 3599 seconds: 0. At 3600 seconds and 8,333,334 ns: 1.
- After `plat_clock_stop()`, one second later: 0. A new start, half a second later: 60.
- Untimed: 4 before a start, 4 and 4 after one with a second gone, and no read of the host.
- `plat_clock_ms()` at 5,000,999,999 ns: 5000. `plat_clock_wait_ms(3)`: the host is asked
  for 3,000,000 ns.
- `plat_time(&t)` returns `t`, above 0. `plat_localtime` of 400 days after the epoch
  (34,560,000 seconds, 5 February 1971 in UTC) has `tm_year` 71, in every time zone: none
  lies further than 14 hours from UTC. `plat_clock()` is not `(clock_t)-1`.

**Measured** on 2026-12-06 with this change in a scratch tree, `9e2002d` with M2-05's
change as it then stood, GCC 16.2:

- Before the change the acceptance command exits 8: no test is named `plat_clock`. On
  `9930ac8` its `nm` part lists 8 imports: `clock` in `config.c.o`; `time` in `console.c.o`;
  `time` and `localtime` in `game.c.o` and in `global.c.o`; `SDL_Delay` and `SDL_GetTicks`
  in `display.c.o`.
- After it: the two clock tests pass, the 16 tests of `unit` and `retail` (17 since M2-08)
  pass with the three traces identical, and `nm` lists nothing. `libplat.a` imports `abort
  clock fprintf getenv localtime time` and the two host functions; `libplat_sdl.a` imports
  `SDL_DelayNS` and `SDL_GetTicksNS`.
- A timed playback of DEMO2, without `DN3D_UNTIMED`, under the dummy drivers: 30 tics a
  second once the demo plays. A tic is 4 units of 120 a second: 30. The logos take about 20
  seconds before the first tic.
- `tools/check/baseline.py --check` is not worse. `tools/check/style.py --check` is not
  worse; with `int main(int argc, char **argv)` it counts 2 of the rule `type`.
- `tools/check/converge.py --check` exits 1 until the count is committed:
  `Game/src/global.c: 38 not allowed, committed 39`.
- Not measured: the `selfframes` tests, which the scratch tree did not have. An untimed
  sample gives 4 as before, so no frame of M2-04 may move. If one does, stop and report it.

- Tested by the acceptance command: each case above; an object of the engine or the game
  that still imports one of the seven names; a port that does not build, whose traces
  differ from DOS or whose frames differ from its own.
- Not tested by it: the three places that call `sampletimer`; the speed of a timed game,
  which the author measures once as above and gives in the pull request; the wait of
  `_idle`; the seed.

Settled from what its author raised (pull request 183):

- The speed of a timed game is counted from the first tic. An earlier text here gave 1200
  tics for 40 seconds from the port's start, which does not hold: measured by the author, no
  trace line for the first 20 seconds, then 542 lines in 18 seconds, 30.1 a second, and the
  same on the base built and run the same way.
- The comment that moves with the constant 4 cited lines of an older tree. It names what
  it derives the 4 from and no line (after the first review, below).
- Untimed, `plat_clock_start` reads no host either: the case "no read of the host" counts
  the reads of the start and of the samples.
- "With their comments": the header "NATIVE TIMER FUNCTION DECLARATION" and the comment under
  it, "This timer stuff is all Ken's idea", the comment on OpenWatcom and the two comments
  above the four definitions go. The comment above `inittimer`, the one of "FIX_00061" above
  `srand` and the copy of `getticks` in a comment at the end of the file stay.
- `libplat.a` imports `stderr` too: the project's `assert` prints there.
- An assertion of `plat_clock_sample` (the units counted are never fewer than those given)
  is what stops two breaks, a host clock that goes back without the clamp and a start that
  keeps the old count: a test that aborts fails.
- No line of the change is simulation code: `sampletimer` runs in the loop, outside
  `domovethings`, and the other lines are the config wait, the console, the screen capture
  and a function nothing calls. No coverage is asked.
- Measured by the author on the head: 22 tests of `unit`, `retail` and `selfframes` (the 20
  of `master` and the two), the acceptance command in 98 to 133 seconds, `bincmp.sh` against
  the base exit 1 with `display.c.o` and `global.c.o` changed and the renamed imports in
  `config.c.o`, `console.c.o` and `game.c.o`.

Settled after the first review (pull request 183, rejected on rows 21 and 13). The issue was
the cause of both:

- "One year after the epoch" gave no value, and the 365 days the test took are 1970 in
  every zone west of Greenwich: with `TZ=America/New_York` the acceptance command exits 8.
  The case names its value now, 400 days. The pull request shows the two clock tests under
  `TZ=Etc/GMT+12` and `TZ=Pacific/Kiritimati`, the two ends.
- The comment of the constant 4 cited `Game/src/game.c:82 and 83`, as an earlier text here
  told it to, and this change adds an include above those lines: on the head they are 83
  and 84. A line number of the tree in a comment is stale with the next line added above
  it. The comment names `TICSPERFRAME` of `Game/src/duke3d.h` and `g_iTickRate` and
  `g_iTicksPerFrame` of `Game/src/game.c`, and no line.
- `plat_clock_start` asserts a rate above 0: its one caller gives `TICRATE`. It stays.
- Seen there and left: `plat_localtime` through `gmtime`, and a `DN3D_UNTIMED` taken as set
  for every value but `0`, pass the tests, which give the variable 0 and 1 and cannot set a
  time zone. The count `(now - start) * rate` wraps after about 4.9 years of one run.

Seen by its second review, left as it is (pull request 183, accepted):

- The two tests run 40 of the 41 lines of `plat_clock.c`: both set `DN3D_UNTIMED`, so the
  return for an unset variable is never run.
- Three breaks survive: the two named above, and the assertion of a rate above 0 removed
  from `plat_clock_start` (no test starts the clock with a rate of 0).
- `inittimer` returned at once on a second call; it now starts a new count. The game calls
  it once.
- `test_plat_clock` passes under each of the 599 zones of the machine's zone files.
- Timed playback of DEMO2 of 1.5, measured by the review: no trace line for 21 seconds,
  then 29.99 lines a second on the head and 30.04 on its base.
- The traces of the port on the 123 lines of 1.5 are the same bytes before and after.
- On the merged `master` (`b4376dd`) the acceptance command exits 0 in 103 seconds: 2 of 2,
  22 of 22, `baseline: not worse` against the commit before the merge.

Not here: where the loop samples the clock; `rand` (M5-02); the busy loop of `config.c`.

## M2-08 File calls through the platform layer

- Kind: non-simulation
- Depends: M2-04, M2-09
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -R "^plat_file$" --no-tests=error --output-on-failure && ctest --test-dir build -L "unit|retail|selfframes" --no-tests=error --output-on-failure && ! nm -A -u build/libGame.a build/libEngine.a build/libtrace.a build/libsound_off.a | grep -E " U (open|read|write|close|lseek|stat|mkdir|unlink|fopen|fclose|fread|fwrite|fseek|fgets|fputs|fflush|opendir|readdir|closedir)$" | grep -v -E "filesystem\.c\.o: +U (open|read|lseek|close)$|global\.c\.o: +U (opendir|readdir|closedir)$" && ! nm -A -u build/libEngine.a | grep -E "display\.c\.o: +U __assert_fail$" && python3 tools/check/baseline.py --check "$(git merge-base origin/master HEAD)"'`
- Runs on: data

Goal: the files outside `Platform/` call the file and directory functions of the C library
through one file of the platform layer (AGENTS.md, section 11), but for the calls beneath
loading. This issue is a seam and nothing more: each call
outside that file keeps its arguments and gains a prefix. It adds no behaviour and no
interface of its own; the calls take their shape when their files converge (M3) and when the
formats get their issues (M3-11, M6-02, M6-05). The calls that run beneath map, demo and CON
loading are simulation code (AGENTS.md, section 5): M2-16 moves them, with the proof a
refactor owes.

Measured on 2026-12-06 in a scratch tree, `27e2b97` with the branch of M2-09 merged and
changed as below:

- Before, the objects of `libGame.a`, `libEngine.a` and `libtrace.a` import 21 file and
  directory functions of the C library, 59 imports in all (`nm -u`): `access close closedir
  fclose fflush fgets fopen fputs fread fseek fstat fwrite lseek mkdir open opendir read
  readdir stat unlink write`. `fprintf` is imported too, and five objects print to `stderr`
  with it (`STUBBED`, `G/dukeunix.h:20`): `nm` does not tell its file calls from those.
- After, the tree builds and the 14 tests of `unit` and `retail` pass, the three traces
  identical. The scratch tree had no frame tests: the command runs the three of M2-04 as
  well, and no frame may move. Of the 19 names of the acceptance command the objects import
  only what loading keeps: `open read lseek close` in `filesystem.c.o` and `opendir readdir
  closedir` in `global.c.o`.
- With `plat_` taken off the 20 names again, the 13 files differ from their old text by
  the include line alone, and `G/dukeunix.h` by its macro.
- `tools/check/baseline.py --check` is not worse. `tools/check/style.py --check` counts one
  line over 100 columns: the link line of `duke3d` with one more library on it.
  `tools/check/converge.py --check` exits 1, `Game/src/gamedef.c: 79 not allowed, committed
  77`.
- The first directive of `G/sounds.c`, `G/config.c` and `G/game.c` opens an `#if` that the
  build leaves out. With the new include inside it the tree still builds and its tests
  pass: the tree compiles a call of an undeclared function without a word (`-w`,
  `-fpermissive`), and a `FILE *` then comes back as an `int`. `baseline.py --check` is what
  shows it: `Game/src/config.c: warnings 14 -> 19`, `Game/src/game.c: warnings 390 -> 404`,
  `Game/src/sounds.c: warnings 23 -> 24`.
- Before the change the acceptance command exits 8: no test is named `plat_file`.

`Platform/src/plat_file.c` and `plat_file.h`, new code. Each function calls the library
function of its name with the arguments it got and returns its result:

| Prototype |
|---|
| `i32 plat_open(const char *name, i32 flags, ...);` |
| `size plat_read(i32 fd, void *buffer, usize count);` |
| `size plat_write(i32 fd, const void *buffer, usize count);` |
| `i32 plat_close(i32 fd);` |
| `i64 plat_lseek(i32 fd, i64 offset, i32 whence);` |
| `i32 plat_stat(const char *name, struct stat *out);` |
| `i32 plat_mkdir(const char *name);` |
| `i32 plat_unlink(const char *name);` |
| `FILE *plat_fopen(const char *name, const char *mode);` |
| `i32 plat_fclose(FILE *file);` |
| `usize plat_fread(void *buffer, usize item_size, usize count, FILE *file);` |
| `usize plat_fwrite(const void *buffer, usize item_size, usize count, FILE *file);` |
| `i32 plat_fseek(FILE *file, i64 offset, i32 whence);` |
| `char *plat_fgets(char *line, i32 line_size, FILE *file);` |
| `i32 plat_fputs(const char *text, FILE *file);` |
| `i32 plat_fprintf(FILE *file, const char *format, ...) ATTR_PRINTF(2, 3);` |
| `i32 plat_fflush(FILE *file);` |
| `DIR *plat_opendir(const char *name);` |
| `struct dirent *plat_readdir(DIR *dir);` |
| `i32 plat_closedir(DIR *dir);` |

- `plat_open` reads its third argument only when `flags` has `O_CREAT`: the calls have two
  arguments or three. `plat_fprintf` goes through `vfprintf`.
- `plat_mkdir` takes the name alone and gives the mode `0777`: the macro of
  `G/dukeunix.h:96` did that for the three calls, and goes with its two comment lines.
- `size` and `usize` stand where the library has `ssize_t` and `size_t`, `i64` where it has
  `off_t` and `long`. The handles stay the library's (`FILE *`, `DIR *`, a descriptor, and
  `struct stat` and `struct dirent`): the header includes `<dirent.h>` and `<sys/stat.h>`.
- No function is `ATTR_MUST_USE` and none handles an error. The callers do with a result
  what the 1.5 source does, which includes dropping it (`RECON: GAME.C:8634-8635`), and a
  must-use result would add a warning to an original file at each such call.

The calls renamed, 111 in 13 files:

| File | Calls |
|---|---|
| `E/display.c` | `fopen` 2, `fwrite` 4, `fclose` 2 |
| `E/engine.c` | `open` 1, `write` 3, `close` 1 |
| `E/filesystem.c` | `fread` 4, `fwrite` 6, `lseek` 1 (line 391) |
| `G/config.c` | `fopen` 3, `fclose` 3 |
| `G/console.c` | `fopen` 1, `fgets` 1, `fclose` 1 |
| `G/game.c` | `open` 1, `read` 1, `close` 1, `fopen` 1, `fwrite` 20, `fseek` 1, `fclose` 2, `opendir` 1, `readdir` 1, `mkdir` 2, `unlink` 1 |
| `G/gamedef.c` | `fopen` 1, `fwrite` 1, `fclose` 2 |
| `G/global.c` | `open` 5, `read` 1, `write` 2, `fopen` 1, `fprintf` 1, `fclose` 1, `opendir` 2, `readdir` 1, `closedir` 1, `mkdir` 1 |
| `G/menues.c` | `open` 1, `write` 1, `close` 1, `fopen` 1, `fclose` 1, `opendir` 1, `readdir` 1, `closedir` 1, `stat` 1 |
| `G/rts.c` | `lseek` 2 |
| `G/scriplib.c` | `fopen` 2, `fgets` 1, `fprintf` 6, `fclose` 2 |
| `G/sounds.c` | `unlink` 1 |
| `G/trace.c` | `fopen` 1, `fputs` 1, `fflush` 1 |

- A call is one of the 20 names followed by `(`, outside comments and strings, in a `.c`
  file the build compiles or a header of `Engine/src` or `Game/src`. It is renamed in every
  branch of the preprocessor, also one the build leaves out (`G/global.c:573` and `608`).
  Nothing else on the line changes.
- A call whose stream is `stderr` or `stdout` stays: it prints, it reads no file. They are
  `G/global.c:885`, `E/engine.c:7469`, `G/trace.c:390` and the two forms of `STUBBED`.
- These stay for M2-16, beneath loading: in `E/filesystem.c` lines 74, 83, 114, 134 and 140
  (`initgroupfile`), 287 (`kopen4load`), 335, 341 and 348 (`kread`), 411 (the `fstat` of
  `filelength`) and 452 (`kclose`); in `G/global.c` lines 238, 260, 269, 280 and 290
  (`FixFilePath`), 592 and 594 (`SafeFileExists`). `klseek` (line 391) is renamed here: the
  tile loader alone calls it (`E/tiles.c:152`). The port's own `filelength`
  (`E/filesystem.c:409`) and its calls keep their name.
- Functions nothing calls are renamed like the rest. None is deleted.
- Each of the 13 files includes the header: `"plat_file.h"` as the first directive of an
  original file, before every `#if`, and `<plat_file.h>` after `<plat_types.h>` in
  `G/trace.c`. An original file then keeps the `assert` it has: a later header brings
  `<assert.h>` in (M2-01, seen by its review).
- `Engine/src/display.c` is the exception: its three assertions are the project's since
  M2-04, because `<plat_frame.h>` reads `plat_types.h` after `<assert.h>`. Its include of
  `"plat_file.h"` is the line after `#include <plat_frame.h>`, outside every `#if`, and the
  three stay the project's: `display.c.o` imports `abort` and no `__assert_fail`, which
  the acceptance command reads.
- `CMakeLists.txt`: `plat_file.c` is built with the options of new code, in the library
  `plat`, where M2-04 put `plat_frame.c`. `duke3d` and `test_trace` link it:
  `G/trace.c` calls it now. A line that passes 100 columns is wrapped.
- `tests/unit/test_plat_file.c`, CMake test `plat_file`, label `unit`. It works in a
  directory it makes under `TMPDIR` (`/tmp` without it) and removes, with the file mask
  set to 0, and checks each of the 20 functions against what it left on disk:
  - `plat_mkdir` makes a directory that `plat_stat` shows as one, with the mode `0777`.
  - `plat_open` with `O_CREAT` and a mode makes a file of that mode; without `O_CREAT` and
    with two arguments it opens it; a missing name gives -1. Bytes written with
    `plat_write` come back through `plat_read` from the offset `plat_lseek` set, and
    `plat_lseek` to the end gives the size. `plat_close` gives 0, then -1 for the same
    descriptor.
  - `plat_fopen`, `plat_fwrite`, `plat_fputs`, `plat_fprintf` with a conversion,
    `plat_fflush` and `plat_fclose` write a file whose bytes `plat_fread`, `plat_fseek` and
    `plat_fgets` then give back; a missing name gives `NULL`.
  - `plat_opendir`, `plat_readdir` and `plat_closedir` list the names made, and no other
    but `.` and `..`.
  - `plat_unlink` removes a file: 0, then -1.
- `tools/check/allowlist/gamedef.c.txt`, a new file: the two hunks the rename adds in
  `copydefaultcons`, each with the reason `platform`: the `fwrite` (`RECON: GAMEDEF.C:7739`,
  hash `933b05ce6d122ec0` in the scratch tree) and the last `fclose` (`RECON:
  GAMEDEF.C:7742`, `6287cc6f2d0f92c3`). The count of `converge.json` stays 77. The two other
  renamed lines of that function are in hunks that differ already.
- Tested by the acceptance command: a function of the seam that does not do what the
  library function does (a result dropped, an argument not passed on, the third argument of
  `plat_open`, the mode of `plat_mkdir`); one of the 19 names still imported by an object
  that has no call of it beneath loading; the include of an original file where the build
  does not read it; a trace that differs from DOS.
- Not tested by it: that a renamed call does what it did. No test saves a game, records a
  demo, writes the config file, lists user maps or makes the screenshot directory. And
  `nm` does not see the seven calls of `fprintf`, the `lseek` of `E/filesystem.c:391`, nor
  the four directory calls of `_dos_findfirst` and `_dos_findnext` in `G/global.c`. All of
  these are judged by the diff: with the prefix taken off the 20 names, the 13 files and
  `dukeunix.h` differ from the base by what is said above and nothing else.

Settled after the first review (pull request 178, rejected on rows 13 and 21):

- The cause of row 21 was this text: since M2-04 its two sentences on the include could
  not both hold for `Engine/src/display.c`. The exception above and the new part of the
  acceptance command settle it. The rename check cannot see what an include line changes;
  `nm` and the preprocessor can.
- The comment at the head of `Platform/src/plat_file.c` says what the file is and claims no
  more than holds: the file and directory functions of the C library for the code outside
  the platform layer. `plat_frame.c` and the calls beneath loading call the library too.
- Seen by that review, left as it is: `plat_file.c` compiles here without its
  `_POSIX_C_SOURCE` line (glibc 2.44); the test sees `plat_fclose`, `plat_fflush`,
  `plat_fputs`, `plat_fseek`, `plat_closedir` and `plat_mkdir` succeed only; under
  `PLATFORM_WIN32`, which no build compiles, `G/global.c:574` and `609` give `plat_open`
  the flag `O_CREAT` and no third argument (M2-12).

Settled from what its author raised (pull request 178):

- `duke3d` and `test_trace` link `plat` since M2-04, so no link line changes and none
  passes 100 columns.
- "One file of the platform layer" speaks of the files outside `Platform/`:
  `Platform/src/plat_frame.c` (M2-04) calls `fopen`, `fputs`, `fclose` and `fprintf` itself
  and stays. The platform layer is where the library is called (AGENTS.md, section 11),
  and the acceptance command reads the four libraries outside it.
- The `fprintf` to `stderr` of `G/trace.c` is at line 377 since M2-04.
- Of the 18 calls left for M2-16, 14 bear one of the 20 names. The other four are the
  `fstat` of `E/filesystem.c:411` and the `access` of `G/global.c:238`, `592` and `594`.
- `plat_fseek` gives its `i64` to `fseek` and `plat_lseek` casts to `off_t`. Where `long`
  has 32 bits, under MinGW-w64, the first is a conversion `-Wconversion` names: M2-12.

Seen by its second review, left as it is (pull request 178, accepted):

- An include inside a dead `#if` stops the build since M2-02 (`implicit declaration of
  function 'plat_fopen'`). The sentence above that `baseline.py --check` shows it, and its
  three counts, were measured under `-w -fpermissive` and no longer describe the tree.
- The test seeks with `SEEK_SET` only: `plat_fseek` passing another `whence` on is not
  seen. The condition of `plat_open` inverted is not seen either: the mode stays in its
  register here and the file still gets `0640`.
- The head comment of `plat_file.h` says each function calls the one of its name with the
  arguments it got. `plat_fprintf` calls `vfprintf` and `plat_mkdir` adds `0777`, as this
  text says beside that sentence.
- The 1.4 and 1.3D lines of the corpus and the 120 replays are played by no test yet.

Not here:

- The 18 calls beneath loading (M2-16).
- `printf`, `puts`, `getchar` and `exit`: the console and the process.
- `clock`, `time` and `localtime` (M2-07). `getenv` and `putenv` in `E/display.c` (M2-05,
  M2-06, M2-07, M2-15). `SDL_SaveBMP` (M2-15).
- The Win32 calls of the branches under `#ifdef _WIN32` (`G/game.c:7990-8043`), which no
  build here compiles (M2-12).
- Finding a file whatever the case of its name: `FixFilePath` stays where it is.
- The compat headers (M2-17).

## M2-09 Sound off: a silent audio library, no SDL_mixer

- Kind: non-simulation
- Depends: M1-10, M2-01
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -R "^sound_off$" --no-tests=error --output-on-failure && ctest --test-dir build -L "unit|retail" --no-tests=error --output-on-failure && ! git ls-files | grep -E "^(Game/src/midi/|tools/tracespike/mixstub/|Game/src/dummy_audiolib\.c)" && ! git ls-files Game/src/audiolib | grep -v -E "/(fx_man|music|sndcards|usrhooks)\.h$" && ! grep -rIl -E "SDL_mixer\.h|mixstub|\bMix_" --include="*.[ch]" --include=CMakeLists.txt Engine/src Game/src CMakeLists.txt && ! nm build/duke3d | grep -E " [TtDdBb] (MV_|DSL_)"'`
- Runs on: data

Goal: the port links no sound code and no stand-in for SDL_mixer. The calls the game makes into
the audio library reach one new file that plays nothing. M6-07 and M6-08 bring the original
library back from the 2003 release.

Measured on 2026-12-06 on `e9dbff2`:

- The port holds every symbol of the ten files of `Game/src/audiolib/` the build compiles
  (`fx_man dsl ll_man multivoc mv_mix mvreverb nodpmi pitch user usrhooks`) and of
  `Game/src/midi/sdl_midi.c`. `dsl.c` and `sdl_midi.c` call SDL_mixer, whose header is the
  stand-in `tools/tracespike/mixstub/SDL_mixer.h`; `multivoc.c`, `multivoc.h` and `mvreverb.c`
  call SDL. `Game/src/dummy_audiolib.c` defines no symbol: its functions are inside two
  comments (lines 16 to 76 and 81 to 214).
- The objects of `Game/src` refer to 26 functions of those files (`nm -u` of each member of
  `build/libGame.a`): the 25 of the table below and `PlayMusic` (`G/sounds.c:264`,
  `G/cvar_defs.c:325`; `G/audiolib/music.h:97`).
- With sound off (`FXDevice = 13` and `MusicDevice = 13` in `tools/oracle/duke3d.cfg`, which
  is `NumSoundCards`) the three 1.5 demos call five of them: `MUSIC_RegisterTimbreBank`,
  `FX_StopAllSounds`, `MUSIC_StopSong`, `FX_SetReverb` and `FX_VoiceAvailable`.
- `FX_VoiceAvailable` is the one whose result simulation code reads (`G/actors.c:1372`, in
  `movefx`). With sound off it returns 1 today: the library was never started, `VoicePool`
  is all zero and so is not an empty list (a debugger at its first call in DEMO1:
  `MV_Installed` 0, the two pointers of `VoicePool` 0, result 1). The original has the same
  code: `2003:` `audiolib/SOURCE/FX_MAN.C:753`, `MULTIVOC.C:1265`, `LINKLIST.H:100`. The
  result decides whether `T1` of a `MUSICANDSFX` sprite becomes 1, a field the trace masks
  (`docs/trace-format.md`): no trace test sees it, the unit test does.
- Before the change the acceptance command exits 8: no test is named `sound_off`. On that
  tree the first `git ls-files` lists 4 files, the second 73, the `grep` 4, and `nm` 129
  symbols.

The change:

- `Game/src/sound_off.c`, a new file under the rules of new files: the 26 functions, each
  doing nothing.

| Result | Functions |
|---|---|
| `FX_Ok` | `FX_Init`, `FX_SetupSoundBlaster` (it writes none of its three outputs), `FX_Shutdown`, `FX_SetCallBack`, `FX_StopSound`, `FX_StopAllSounds`, `FX_Pan3D`, `FX_PlayVOC3D`, `FX_PlayWAV3D`, `FX_PlayLoopedVOC`, `FX_PlayLoopedWAV` |
| 1 | `FX_VoiceAvailable` |
| 0 | `FX_GetReverseStereo` |
| an empty string | `FX_ErrorString` |
| `MUSIC_Ok` | `MUSIC_Init`, `MUSIC_Shutdown`, `MUSIC_StopSong` |
| none | `FX_SetVolume`, `FX_SetReverseStereo`, `FX_SetReverb`, `FX_SetReverbDelay`, `MUSIC_SetVolume`, `MUSIC_Continue`, `MUSIC_Pause`, `MUSIC_RegisterTimbreBank`, `PlayMusic` |

- A play function returns `FX_Ok`, which `G/sounds.c` takes as no voice (`voice > FX_Ok`,
  lines 425 and 490): `Sound[].num` stays 0, as it does with sound off.
- The file includes `plat_types.h` (M2-01), then `<audiolib/fx_man.h>` and
  `<audiolib/music.h>`, in the angle form, as `G/trace.c` includes `<duke3d.h>`: the quote
  form finds them beside the file and not through the `SYSTEM` directory, and a warning of
  `fixedPoint_math.h` then stops the build (measured). The prototypes stay as the two headers
  have them; each definition spells `int` as `i32`, `unsigned` as `u32` and `unsigned char`
  as `u8`, which are the same types on every host the project accepts, and the compiler
  refuses a definition that does not agree with its prototype (measured on the six of
  `dummy_audiolib.c` that did not).
- `tests/unit/test_sound_off.c`, test `sound_off`, label `unit`: it links the new file and
  nothing else of the game, and checks the result of each function of the table that has
  one, and that `FX_SetupSoundBlaster` leaves its three outputs as they were. It includes
  `plat_types.h` after the two headers: they bring `<assert.h>` in (`G/dukeunix.h:39`), and
  the `assert` a file has is that of the last of the two it included (M2-01).
- `CMakeLists.txt`: a library of the new file, built as `trace` is and with `Platform/src`
  as an ordinary include directory, as `test_types` has it (the test likewise), takes the
  place of `audio` and `midi` on the link line. Since M2-13 that directory is also one of
  every target; the two targets name it all the same, as `test_types` still does. The lists
  `A` and `A_SRC` and the two libraries go;
  `dummy_audiolib` leaves the list `G`; `tools/tracespike/mixstub` leaves the two lists of
  include directories. The comment above the link line names `usrhooks.c`, which is no
  longer built: it is made true of what is left.
- `Game/src/duke3d.h`: the line `#include "SDL_mixer.h"` goes. Nothing else under `Game/src`
  changes but the deletions.
- Deleted: `Game/src/midi/`, `tools/tracespike/mixstub/`, `Game/src/dummy_audiolib.c`, and
  the 73 files of `Game/src/audiolib/` other than the four headers game files include
  (`fx_man.h`, `music.h`, `sndcards.h`, `usrhooks.h`). Those 73 are another port's edit of the
  Apogee code (SDL mutexes, a layer over SDL_mixer) and DOS drivers no build compiles. M6-08
  starts from the text of record, `audiolib/SOURCE` of the 2003 release, which
  `tools/check/fetch_refs.sh` fetches.
- Other build files name deleted files and are not changed: the autotools and Visual Studio
  files go in M2-10. `tools/tracespike/build-port.sh` and its `README.md` name `mixstub` and
  are not changed either (AGENTS.md, section 5).
- Measured in a scratch tree built to this text, with GCC 16.2: the acceptance command's
  parts pass (the tests of the labels `unit` and `retail`, the two lists empty, no file
  found by `grep`, no symbol found by `nm`); `tools/check/baseline.py --check` is not worse;
  `tools/check/style.py --check` counts no `type` in the new file.
- Tested by the acceptance command: a result other than the table's; an output of
  `FX_SetupSoundBlaster` written; a listed file left in the tree; a kept source file that
  names SDL_mixer; a port that still holds the library, does not build, or whose three traces
  differ from DOS. No change of the new file moves a trace (seen by its author: with the two
  3D play functions returning 2 the unit test fails and the three trace tests pass). The
  trace tests guard the rest of the build here; their break is made in a reference trace.

Seen, not part of this issue: with `FXDevice = 0` and `MusicDevice = 0` in a scratch copy of
the config the scratch build starts and its three traces are still identical. What the
simulation reads with sound on is M6-07's subject. `playmusic` (`G/sounds.c:258`) calls
`PlayMusic`, which the original does not have; it stays until `sounds.c` converges, and so
does its comment (line 263), which names SDL_mixer as a version of the code that came before.

Seen by its review, left as it is (pull request 170):

- The nine functions without a result are called by no unit test. The link holds their
  names; only a trace would see a body that does something.
- "No symbol is defined twice" (`CMakeLists.txt`) holds for the linker: 18 names are common
  symbols of more than one object, which `-fcommon` merges.
- `sound_off.c.o` holds seven common symbols of `duke3d.h`, which `music.h` includes; the
  unit test links them with it.
- `duke3d` keeps `USRHOOKS_GetMem` and `USRHOOKS_FreeMem` (`G/sounds.c:213` and `224`).
- `README.md` lines 16 and 40 name SDL_mixer as needed, and the Xcode project names deleted
  files: M2-10 has both.

## M2-10 One build system, licence files in place

- Kind: non-simulation
- Depends: M2-05
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/check/licences.py --self-test && python3 tools/check/licences.py && ! git ls-files | grep -v -E "^(\.github|docs|tools|tests|Platform|LICENSES|Engine/src|Game/src)/|^(\.gitattributes|\.gitignore|AGENTS\.md|CMakeLists\.txt|README\.md|Engine/BUILDLIC\.TXT)$" | grep . && ! git ls-files | grep -E "Makefile\.am$|^Engine/src/windows/" && sh tools/check/bincmp.sh "$(git merge-base origin/master HEAD)" HEAD'`
- Runs on: any

Goal: CMake is the only build system, the three licence texts are in the tree, each engine
file carries Ken Silverman's notice, each new source file its SPDX line, and a check holds it
so (AGENTS.md, section 12).

Measured on 2026-12-06 on `cb19921`, and counted again on `9930ac8`, where M2-05 landed:
the 26 files of `Engine/src` and their three groups, the nine headers, the 28 files to
delete, the 20 files without SPDX line and the lines of `README.md` are as below.
`bincmp.sh` compares SDL3's objects too since M2-05: `bincmp: 361 objects equal` between
`9930ac8` and `2d55a42`, in 77 seconds. Its run in a scratch tree with this change was not
made again.

- The tree has no licence text. Ken Silverman's is `build/refs/ken/BUILDLIC.TXT` (71 lines,
  3087 bytes, CRLF, sha256 `54856ef1e01f294f2aef48c2e094deceac489e9533be55f1c946da8a44808519`),
  the GPL's is `build/refs/2003/GNU.TXT` (87 lines, 14882 bytes, sha256
  `70402dc11b4b91b2e2b4821592ff9cb31ff2f4c6f3dedae15efde5395c7ee170`); `sh
  tools/check/fetch_refs.sh` fetches both.
- `KEN: BUILDLIC.TXT:12-25`, term 4: what is distributed includes the three lines 17 to 19
  "somewhere in the archive", the file itself, and line 25 in "any source files that you
  modify".
- Of the 26 C files and headers of `Engine/src`, 7 have his three lines and line 25
  (`build.h cache.c cache.h draw.c engine.c fixedPoint_math.h multi.c`), 5 the three lines and
  the tree's other line, "This file IS NOT A PART OF Ken Silverman's original release"
  (`display.c display.h draw.h engine.h win32_compat.h`), and 14 none.
- Of those 14, seven define or declare functions that his release defines, counted by name:
  `filesystem.c` 12 and `filesystem.h` 10 (`KEN: CACHE1D.C`), `fixedPoint_math.c` 7
  (`KEN: PRAGMAS.H`), `tiles.c` 8 and `tiles.h` 8 (`KEN: ENGINE.C`), `network.c` 10 and
  `network.h` 10 (`KEN: MMULTI.C`). Five share no name with it: `dummy_multi.c icon.h
  macos_compat.h platform.h unix_compat.h`. Two are another author's, under a licence of
  their own that each states: `windows/inttypes.h` and `windows/stdint.h`.
- Those two are for Microsoft's compiler and stop any other (`#error` at line 33 of each).
  Nine headers include `windows/inttypes.h` where `_WIN32` is defined, which MinGW-w64
  defines: `Engine/src/build.h draw.h win32_compat.h`, `Game/src/duke3d.h types.h util_lib.h
  cvars.h cvar_defs.h audiolib/fx_man.h`.
- `Engine/src/unix_compat.h` is marked "(GPLv3+)" by its author (line 6). M2-17 replaces it.
- 26 files belong to other build systems or are read by none: `Makefile.am`, `configure.ac`,
  `autogen.sh`, `duke3d_vs2012.sln`, `vs2005/` (1 file), `xcode/` (9), `Engine/Engine.vcproj`,
  `Engine/Engine.vcxproj` and its `.filters`, `Engine/src/Makefile.am`, the same three project
  files under `Game/`, `Game/Makefile.am`, `Game/src/Makefile.am`,
  `Game/chocolateDukeResources.rc`, `Game/duke_icon.ico`, `Game/duke_icon.png`. With the two
  headers of `Engine/src/windows/` that is 28.
- 20 source files under `tools/` have no SPDX line: the four scripts of `tools/ci-runner/`,
  `tools/trace/dumpdiff.py`, `psfields.py` and `tracelib.py`, and the 13 of
  `tools/tracespike/`. Every other source file under `Platform/`, `tools/` and `tests/` has
  the line of its kind, and so have `CMakeLists.txt`, `Game/src/trace.c`, `trace.h` and
  `sound_off.c`. The line is the first of the file, or the second under a `#!` line.
- `README.md` says how to build with the files this issue deletes and names SDL and
  SDL_mixer (lines 16, 23 to 25 and 40).
- In a scratch tree with the deletions, the nine includes and the notices below,
  `sh tools/check/bincmp.sh` against `cb19921` exits 0: `bincmp: 35 objects equal`.
- With `Engine/BUILDLIC.TXT -text` and `LICENSES/GPL-2.0-or-later.txt -text` in
  `.gitattributes`, git stores and checks out both texts byte for byte
  (`git ls-files --eol`: `i/crlf w/crlf` for the first).
- Before the change the acceptance command exits 2: there is no `licences.py`.

The change:

1. **Deleted:** the 28 files above. In the nine headers the five lines from `#ifdef _WIN32`
   to `#endif` around the include become `#include <inttypes.h>`; in `win32_compat.h` it is
   the one line 99.
2. **Texts:** `Engine/BUILDLIC.TXT` and `LICENSES/GPL-2.0-or-later.txt`, each the fetched
   file byte for byte, with the two rows of `.gitattributes`.
   `LICENSES/Build-linking-exception.txt` holds the text below and nothing else.
3. **Notices:** four `//` lines above everything else in eleven files of `Engine/src`:
   lines 17 to 19 of `BUILDLIC.TXT` as they stand there, then line 25 in the seven files
   that share names with his release, and the tree's other line in `dummy_multi.c icon.h
   macos_compat.h platform.h`. The twelve files that have a notice keep it as it is.
   `unix_compat.h` is left alone.
4. **SPDX:** the line `GPL-2.0-or-later` in the 20 files of `tools/`.
5. **`README.md`,** written again, short: what the project is (AGENTS.md, section 1) and
   that it is not finished; that it ships no game data and needs the owner's own; what a
   build needs (GCC, the one compiler that builds the tree today; CMake 3.24 or later;
   network access at the first configure, which fetches SDL3; on Linux the eight packages
   M2-05 names, by their Ubuntu names) and the two commands
   (`cmake -B build -S .`, `cmake --build build`); the
   licences by directory (`Engine/`: `Engine/BUILDLIC.TXT`, with his three lines quoted and
   his terms 2 and 3 in one sentence: distributed over the Internet only, free of charge;
   `Game/`: GPL v2 or later, `LICENSES/GPL-2.0-or-later.txt`; `Platform/`: the same with
   `LICENSES/Build-linking-exception.txt`; `tools/` and `tests/`: GPL v2 or later); that the
   tree started from Chocolate Duke3D, with the three names the present file credits. It
   names no SDL 1.2, no SDL_mixer and no deleted file.
6. **`tools/check/licences.py`,** new.

The text of `LICENSES/Build-linking-exception.txt`, after the form the Free Software
Foundation publishes for a library under an incompatible licence:

> Build linking exception
>
> As a special exception, the copyright holders of a file that names this exception give
> you permission to combine that file with the Build engine of Ken Silverman, as he released
> it under the terms of BUILDLIC.TXT, and with modified versions of that engine under the
> same terms. You may copy and distribute the combined work following the terms of the GNU
> General Public License for the file and the terms of BUILDLIC.TXT for the engine, provided
> that you include the source code of the engine when and as the GNU General Public License
> requires distribution of source code.
>
> Those who modify the file are not obliged to grant this exception for their version. The
> GNU General Public License gives permission to release a modified version without this
> exception; this exception also makes it possible to release a modified version which
> carries it forward.

`licences.py` takes no argument, or `--self-test`. It reads the tracked files of the tree it
runs in (`git ls-files`), prints one line `FILE: REASON` for each finding and exits 1; with
none it prints `licences: no finding in N files` and exits 0. Anything else on the command
line: one line on stderr, exit 2. A source file is C (`.c`, `.h`), CMake (`CMakeLists.txt`,
`.cmake`), Python (`.py`) or shell (`.sh`).

| Rule | Finding |
|---|---|
| A source file outside `Engine/` and `Game/` has an SPDX line: its first line, or its second under a `#!` line, is a comment that ends with `SPDX-License-Identifier: ` and the identifier (a closing `*/` may follow) | `FILE: no SPDX line` |
| The identifier is `GPL-2.0-or-later WITH AdditionRef-Build-linking-exception` in a C file under `Platform/`, `Game/` or `Engine/`, and `GPL-2.0-or-later` in every other source file. A C file under `Game/` or `Engine/` is held to this only when it has an SPDX line | `FILE: SPDX identifier "X", expected "Y"` |
| A C file under `Engine/src` without an SPDX line holds lines 17 to 19 of `BUILDLIC.TXT`, in that order, each after its comment mark | `FILE: lacks Ken Silverman's notice` |
| and line 25 or the tree's other line | `FILE: lacks the line on Ken Silverman's release` |
| `Engine/src/unix_compat.h` is held to neither: one named row in the tool, with the reason and "M2-17" | |
| `Engine/BUILDLIC.TXT` and `LICENSES/GPL-2.0-or-later.txt` are there with the two sha256 above | `FILE: missing`, `FILE: is not the released text` |
| `LICENSES/Build-linking-exception.txt` is there and not empty | `FILE: missing` |
| `README.md` holds lines 17 to 19 of `BUILDLIC.TXT` | `README.md: lacks Ken Silverman's notice` |

- `--self-test` makes a git repository in a temporary directory of its own and runs the
  tool there as a process. A `finally` around the cases removes the directory: when they
  end (a pass, a failing case, exit 2, an exception), and when INT, TERM or HUP stops them
  (the tool turns TERM and HUP into an exit, INT is Python's exception). Seen by the second
  review: removed in 15 runs of 15 for each of the three signals sent in mid-run; left in
  12 runs of 12 when the signal comes while the `finally` removes it (6 to 10 ms of a run
  of 1.2 seconds). By the code and not tried: a signal between the making of the directory
  and the `try` leaves it, and so does a signal the tool does not catch. Nothing is
  promised of the exit status after a signal, nor of a second signal. The directory holds
  made-up trees and the two released texts, no game data: no more is built. One case for
  each finding of the table, each a tree with that one thing wrong, the line printed and
  the status read; and
  these, which give no finding: a tree with all in place; the SPDX line under `#!`; the
  `/* */` form; a `.txt`, `.json`, `.md`, `.yml` and `.trace` file without a line under
  `tools/` and `tests/`; a C file under `Game/src` without a line; an engine file with the
  tree's other line; `Engine/src/unix_compat.h` with no notice. These give one: the SPDX
  line as third line; as second line under a line that is no `#!`; the exception's
  identifier in `tools/x.py`; the plain one in `Platform/src/x.c` and in a C file of
  `Game/src`; an engine file with two of the three lines; one byte changed in
  `Engine/BUILDLIC.TXT`.
- Why the kind: the tool is new code with a test of its own. The lines of original files
  that change are comments and the nine includes, and `bincmp.sh` shows every object equal;
  so no line is left to be covered and the traces cannot move.

Open, the owner's: `Engine/src/icon.h` is a 32 by 32 picture of the game's logo, which
`display.c` gives the window; `Game/duke_icon.ico`, `Game/duke_icon.png` and the icon of
`xcode/` show the same and go here because no build reads them. Whether a release may carry
the picture is not decided. `icon.h` stays until it is.

- Tested by the acceptance command: each rule of the table (the self-test); the tree itself
  against the rules; a file left of another build system; an include or a notice that
  changes the compiled code.
- Not tested by it: a build under MinGW-w64 (M2-12); what `README.md` says beyond the three
  lines; that the exception's text is the one above, which the review reads; that the
  self-test's directory is removed, which is seen by runs by hand, within the limits above.

Settled from what its author raised (pull request 182):

- `Engine/src/icon.h` gets its notice, as the list of the eleven files says. That is the one
  change to it; whether the file stays is the owner's, as said above.
- The three lines of a notice are written as the twelve files that have them write them:
  from `//`, without the seven spaces that stand before them in `BUILDLIC.TXT`.
- `--self-test` reads the two released texts from the checkout that holds the tool, since
  it cannot carry their text, and exits 2 without them. It has one case beyond the list: an
  argument the tool does not know is exit 2, seen inside a repository.
- `licences.py` lists the tree with `git ls-files`, so a break of the tree is made in a
  worktree: a copy by `mutate.py` has no checkout and shows the self-test alone.
- The comment of `CMakeLists.txt` above the `-O0` of `premap.c` names
  `Game/src/Makefile.am` as a file that is there. It says instead that the build file the
  tree came with did so. `tools/tracespike/build-port.sh:18`, which names it too, is the
  throwaway harness and stays.
- Counted by the author on `d189218`: 52 findings before the change; after it
  `licences: no finding in 314 files`, 23 cases of the self-test and its line
  `self-test passed`, `bincmp: 361 objects equal`, and about 80 seconds for the acceptance
  command.

Settled after the first review (pull request 182, rejected on row 13):

- `README.md` said "A C compiler (GCC or Clang)", and with Clang its two commands do not
  build: `CMakeLists.txt` gives `-fno-aggressive-loop-optimizations` to every compiler and
  Clang refuses it (M2-02, "Not tested by it"). The issue shared the cause: item 5 asked
  for "what a build needs" and named no compiler. It names GCC now. M2-12, which makes
  Clang and MinGW-w64 build, adds them to the file.
- Seen there and left: the tool's module docstring gives the notice rule without the row
  of `unix_compat.h`, and the docstring of `cases()` says "every case" while the usage
  case stands in `run_cases`. Both are sentences of the new file: the author corrects them
  with the answer.
- Rule 3's "in that order, each after its comment mark" has no case of the self-test: a
  tool that takes the three lines in any order, or without their mark, passes it. By hand
  the tool gives the finding for both.
- A tracked source file that is gone from the work tree gives no finding and is counted.

Settled after the second review (pull request 182, rejected on rows 21 and 13). The issue was
the cause again:

- After the first review this text said the self-test's directory is "removed on every way
  out (... INT, TERM and HUP ...)", from three signals tried at three moments. A TERM, HUP or
  INT that comes while the `finally` removes the directory leaves it: 12 runs of 12 with
  the signal up to 6 ms after the last case. The docstring of `self_test()` said the same.
  The rule that must hold at every moment cannot be met (README, "No test covers"): the
  bullet above now names the mechanism and its limits. The docstring says that a `finally`
  removes the directory and that a signal during the removal leaves it, and no more. No
  code changes: nothing in that directory needs more.
- Seen there and left: the self-test builds its trees from the tool's own constants, so a
  changed identifier or notice line passes `--self-test` and is caught by the tool on the
  tree, the second part of the command. "Is a comment", of rule 1, has no case.
- Measured there: CMake 3.24.0 configures and builds, 3.23.3 stops at
  `cmake_minimum_required`; a first configure without network stops at the SDL3 download.

Seen by its third review, left as it is (pull request 182, accepted):

- The edge of the limit. With a signal put on the one `rmdir` of the directory itself, the
  last system call of the removal, nothing is left and the line `self-test passed` is not
  printed. In 33 runs of 33 with the signal 0 to 6 ms after the last case the directory is
  left, as the docstring says; 8 ms after it the removal had ended. In mid-run, 84 runs,
  nothing is left.
- Breaks that pass the command, beyond the listed cases: `Engine/` taken out of the
  directories of the exception's identifier; `.h`, `.cmake` and `CMakeLists.txt` each no
  longer a source file; the test of the comment mark; a released text that is there and not
  tracked; the notice asked of all of `Engine/`; the two handlers and the `finally` removed.
- The notice is asked as three lines one after the other; the table says "in that order".
  No file of the tree has a line between them.
- 63 breaks of the listed things killed. The two released texts are the fetched files byte
  for byte, as stored and as checked out.
- On the merged `master` (`b7a500a`, with M2-07 and M1-13) the acceptance command exits 0
  in 62 seconds: 23 cases and `self-test passed`, `licences: no finding in 323 files`,
  `bincmp: 364 objects equal` against the commit before the merge.

Not here: the 14 files of `Game/src` that name no licence (`console.c console.h cvars.c
cvars.h cvar_defs.c cvar_defs.h` go with M5, `DbgHelp.h` and `dukewin.h` with M2-17;
`dukeunix.h game.h global.h joystick.h premap.h sounddebugdefs.h` stay as they are, under
what `README.md` says of `Game/`); `Engine/src/unix_compat.h` (M2-17); the entries of
`.gitignore`; a licence line in workflow files.

## M2-11 Layer check

- Kind: non-simulation
- Depends: M2-06, M2-07, M2-08, M2-09, M2-15, M2-16, M2-18
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/check/layers.py --self-test && python3 tools/check/layers.py && ! grep -q -E "target_link_libraries\((Game|Engine) " CMakeLists.txt && cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L unit --no-tests=error --output-on-failure && sh tools/check/bincmp.sh "$(git merge-base origin/master HEAD)" HEAD'`
- Runs on: any

Goal: a script reads the tracked C files and finds what AGENTS.md section 11 forbids: SDL named
outside the SDL half of the platform layer, a call into the file system, the clock or sockets
from `Game/src` or `Engine/src`, and an include that goes to a higher layer. What stays is a row
of a file of allowances, with its reason. The build stops giving SDL's headers to `Game` and
`Engine`. The compiled code stays the same, which `bincmp.sh` shows.

**What the tree has.** Measured on 2026-12-13 on `3b41e09`, the head of pull request 193
(M2-18), whose tree outside `docs/` is that of `121c4e2`, the `master` that holds M2-15,
M2-17 and M2-18; GCC 16.2.1. The tool of this issue, written as a spike and copied in, gave
the numbers of findings and files.

- `Game` and `Engine` are linked with `SDL3::SDL3-static` by two lines of `CMakeLists.txt`, and
  that gives their files SDL's include directories: 31 of the 48 compile commands of the tree's
  own files hold them (9 of `Engine/src`, 18 of `Game/src`, `Platform/src/plat_host_sdl.c`, the
  two tests whose names end in `_sdl.c`, and the empty `main.c` that CMake writes for
  `duke3d`). `plat_sdl` has a line of its own.
- 100 tracked `.c` and `.h` files: 21 in `Engine/src`, 54 in `Game/src` (4 of them in
  `Game/src/audiolib`), 14 in `Platform/src`, 11 in `tests/unit`.
- Without an allowance file the tool prints 6 findings and exits 1: 3 `call` (`_findfirst`,
  `_findnext` and `_findclose`, once each in `Game/src/global.c`) and 3 `up`
  (`Engine/src/cache.c` includes `Game/src/cvar_defs.h` and `Game/src/types.h`,
  `Engine/src/filesystem.c` includes `Game/src/global.h`). No `sdl` finding. No name of the
  clock and none of sockets is called in the two directories.
- Before M2-15 and M2-18, on `0a356fe` (98 files), it printed 82: 68 `sdl` (66 in
  `Engine/src/display.c`, 2 in `Game/src/global.c`), 11 `call` and the same 3 `up`. M2-15 took
  out the SDL names, M2-18 the calls of `close`, `access`, `opendir`, `readdir` and `closedir`.
- `_findfirst`, `_findnext` and `_findclose` stand in the arm of `Game/src/global.c` that begins
  at `#elif PLATFORM_WIN32`. No `CMakeLists.txt` of the tree defines that macro.
- `Engine/src/cache.c` and `Engine/src/filesystem.c` include a header of `Game/src` by a path
  with `..`. `Error` is declared in `Game/src/global.h`; `filesystem.c` calls it.
- `libEngine.a` imports six names that `libGame.a` defines: `BFullScreen`, `Error`,
  `SafeFileExists`, `ScreenMode`, `faketimerhandler`, `keyhandler` (`nm`). A check of the
  sources does not see them. `libplat.a` and `libplat_sdl.a` import nothing that
  `libEngine.a` or `libGame.a` defines.

**The change.**

1. `tools/check/layers.py`, new, below. `python3 tools/check/layers.py --self-test` runs the
   cases below and prints `self-test passed` and exits 0, or prints `self-test FAILED` and
   exits 1.
2. `tools/check/layers-allow.txt`, new: the six rows below.
3. `CMakeLists.txt`: the two lines `target_link_libraries(Game PUBLIC SDL3::SDL3-static)` and
   `target_link_libraries(Engine PUBLIC SDL3::SDL3-static)` go. SDL's headers then come with
   `plat_sdl` and with the targets that link it, and with no other target. The line of
   `plat_sdl` stays.
4. No file of `Game/src` or `Engine/src`: the rows below say why each finding stays. This
   issue changes no compiled code, and `bincmp.sh` shows it.

**The tool.** `layers.py` takes no argument, or `--self-test`; anything else is one line on
stderr and exit 2. It lists the tracked files of the checkout it runs in (`git ls-files`, with
the variables `git rev-parse --local-env-vars` lists dropped), reads those that end in `.c` or
`.h` and are files on disk, as Latin-1, and exits 2 outside a checkout. It reads, per file:

- the text with comments, string literals and character constants blanked (each character but
  the line ends becomes a space; a literal ends at the end of its line; a backslash takes the
  next character with it; a `//` comment goes on over a line that ends in a backslash);
- the `#include` lines, from the text with comments blanked and strings kept: optional white
  space, `#`, optional white space, `include`, optional white space, then a name between `<>`
  or between `""`. The name keeps its text as written. These lines are blanked in the text the
  other rules read.

The layers are `Game/src/` above `Engine/src/` above `Platform/src/`; a file of `tests/` or
`tools/` is in none. A finding is a line `PATH:LINE: KIND: NAME`.

| Kind | A finding when | NAME |
|---|---|---|
| `sdl` | A file is neither `Platform/src/*_sdl.c` nor `tests/unit/*_sdl.c` (the `*` holds no `/`), and has an include whose name starts with `SDL`, or an identifier that starts with `SDL_` (not directly after a letter, digit or `_`) | the include's name as written, or the identifier |
| `call` | A file under `Game/src/` or `Engine/src/` has an identifier of the list below, white space, `(`, and the identifier does not stand after a letter, digit or `_`, nor after `.` or `->` (white space allowed between) | the identifier |
| `up` | A file under `Platform/src/` or `Engine/src/` includes a name that resolves to a tracked file of a higher layer | the path of that file |
| `stale` | A row of the allowance file matches no finding | `FILE KIND NAME` of the row |

The list of `call` has three groups. The file system: `open close read write lseek fstat stat
lstat access mkdir rmdir unlink remove rename opendir readdir closedir creat fopen freopen
fdopen fclose fread fwrite fseek ftell rewind fgetc fgets fputc fputs fflush fscanf getc
ungetc feof ferror fileno tmpfile chdir getcwd _findfirst _findnext _findclose`. The clock:
`time clock clock_gettime gettimeofday localtime gmtime mktime sleep usleep nanosleep`.
Sockets: `socket bind listen accept connect send recv sendto recvfrom select poll setsockopt
getsockopt gethostbyname getaddrinfo closesocket`: 70 names. `printf`, `fprintf`, `getenv`,
`exit` and the allocator are not in it. Whether a name of the list is a call of the file system
is not asked: `read` in a file of `Game/src` is a finding wherever it stands.

An include resolves as follows. A name in quotes is looked for beside the including file, then
in `Engine/src`, `Game/src` and `Platform/src`, in that order; a name in angle brackets in those
three only. A path is folded (`.` and `..`); one that leaves the top directory is no file. The
first tracked file found is the target. A name that resolves to no tracked file is a system
header and no finding: `<sys/types.h>` is not `Game/src/types.h`. A target outside the three
layers is no finding.

Output: the findings of the tree, sorted by path and then by line number, one line each; then
a line `tools/check/layers-allow.txt:ROW: stale: FILE KIND NAME` for each stale row, ROW its
line number in the file. With a finding or a stale row the tool exits 1 and prints no more.
With none it prints `layers: no finding in N files` (N the `.c` and `.h` files read) and exits 0.

The allowance file has rows `FILE KIND NAME REASON` as `tools/check/style-allow.txt` has
`FILE RULE COUNT REASON`: fields split on white space, REASON the rest of the line. A line that
is empty or starts with `#` is no row. A row takes away every finding of that file, kind and
name. A row with fewer than four fields, or with a kind that is not `sdl`, `call` or `up`, is
one line on stderr and exit 2. The file may be missing: no row. It is read from the work tree.

The docstring of the tool says what it checks and what it cannot see: a call through a macro, a
function pointer or a name the list lacks; an include under `#if 0`, which it reads as any other;
a symbol that one library defines and another imports; a file outside the two directories.

**The allowance file** holds a first line `# FILE KIND NAME REASON: a row takes away every
finding of that file, kind and name`, with no line break in it, and these six rows, written
as here. Each reason says what was seen on `3b41e09`, and the row stays only while that holds.

| FILE | KIND | NAME | REASON, as in the file | Seen |
|---|---|---|---|---|
| `Engine/src/cache.c` | `up` | `Game/src/cvar_defs.h` | `bincmp: cache.c.o differs without both includes` | `bincmp.sh` of the tree against a commit without the two includes of `Game/src` in `cache.c`: exit 1, `cache.c.o` differs, 13 lines of symbols (the common symbols those headers define go) |
| `Engine/src/cache.c` | `up` | `Game/src/types.h` | `bincmp: cache.c.o differs without both includes` | the same |
| `Engine/src/filesystem.c` | `up` | `Game/src/global.h` | `gcc: Error is undeclared without it` | `gcc -fsyntax-only -std=gnu17 -DPLATFORM_UNIX=1` with `-I` for the three source directories, on `filesystem.c` without the include: `implicit declaration of function 'Error'`, an error under GCC 16 |
| `Game/src/global.c` | `call` | `_findfirst` | `bincmp: global.c.o differs without the PLATFORM_WIN32 arm` | `bincmp.sh` of the tree against a commit without that arm: exit 1, `global.c.o` differs in three constants of `.text`, which `bincmp.sh` says is what a change that moves lines does to `assert` and `__LINE__` |
| `Game/src/global.c` | `call` | `_findnext` | the same reason | the same |
| `Game/src/global.c` | `call` | `_findclose` | the same reason | the same |

These six are the findings of that tree. The tool shows it: without a row, the finding of that
row is the one printed (seen for each of the six, one removed at a time). A row that a later
change makes stale is a finding, and goes with the change that made it.

**The self-test** makes, for each case, a git repository in a directory of its own under a
temporary directory, writes the base and the files of the case, runs `git add -A`, then writes
the files the case does not add to git, and runs the tool as a process in it. A `finally`
around the cases removes the temporary directory, and the tool turns TERM and HUP into an
exit, as `licences.py` does (M2-10): a signal that comes while the `finally` removes the
directory leaves it, and so does one the tool does not catch. The docstring of the
self-test says that a `finally` removes the directory and that a signal during the removal
leaves it, and no more. A case passes when the exit status, the lines of stdout and the lines
of stderr are those of its row. Files are given as their text with `\n`, `\r` and `\t` for
those characters, `\\` for one backslash and `\xNN` for a byte above 0x7F; a file has the
bytes shown and no more.

The base, with no finding, 8 files of `.c` and `.h` and 1 other:

- `Platform/src/plat.h`: `int plat;\n`
- `Platform/src/plat_sdl.c` and `tests/unit/test_x_sdl.c`, each:
  `#include <SDL3/SDL.h>\nint v = SDL_INIT_VIDEO;\n`
- `Engine/src/e.h`: `int e;\n`; `Engine/src/e.c`: `#include "plat.h"\n#include "e.h"\n`
- `Game/src/g.h`: `int g;\n`; `Game/src/g.c`:
  `#include "e.h"\n#include <plat.h>\n#include "../../Engine/src/e.h"\n#include "g.h"\n`
- `tests/unit/test_g.c`: `#include "g.h"\n#include <e.h>\n#include "plat.h"\n`
- `Game/src/notes.txt`: `SDL_Quit(); open(0);\n`

With nothing added the tool prints `layers: no finding in 8 files`, exit 0. The 57 cases, in the
order the tool runs them; "Lines printed" is stdout in order, and a case with no file lists
none over the base. The cases of exit 2 print nothing on stdout.


**`sdl`**

| Case | Made, over the base | Exit | Lines printed |
|---|---|---|---|
| sdl include in game | `Game/src/a.c`: `#include <SDL3/SDL.h>\n` | 1 | `Game/src/a.c:1: sdl: SDL3/SDL.h` |
| sdl name in engine | `Engine/src/a.c`: `int a;\nint b = SDL_INIT_VIDEO;\n` | 1 | `Engine/src/a.c:2: sdl: SDL_INIT_VIDEO` |
| sdl in a Platform file not _sdl.c | `Platform/src/a.c`: `#include <SDL3/SDL.h>\nint b = SDL_Q;\n` | 1 | `Platform/src/a.c:1: sdl: SDL3/SDL.h` `Platform/src/a.c:2: sdl: SDL_Q` |
| sdl in Platform _sdl.h | `Platform/src/a_sdl.h`: `#include <SDL3/SDL.h>\n` | 1 | `Platform/src/a_sdl.h:1: sdl: SDL3/SDL.h` |
| sdl in a subdirectory of Platform | `Platform/src/s/a_sdl.c`: `#include <SDL3/SDL.h>\n` | 1 | `Platform/src/s/a_sdl.c:1: sdl: SDL3/SDL.h` |
| sdl in a test not _sdl.c | `tests/unit/a.c`: `#include <SDL3/SDL.h>\n` | 1 | `tests/unit/a.c:1: sdl: SDL3/SDL.h` |
| sdl in _sdl.c elsewhere | `tests/a_sdl.c`: `#include <SDL3/SDL.h>\n`; `Game/src/a_sdl.c`: `#include <SDL3/SDL.h>\n` | 1 | `Game/src/a_sdl.c:1: sdl: SDL3/SDL.h` `tests/a_sdl.c:1: sdl: SDL3/SDL.h` |
| sdl include with spaces | `Game/src/a.c`: `#  include  <SDL3/SDL.h>\n# include "SDL.h"\n \t#include "SDL_x.h"\n` | 1 | `Game/src/a.c:1: sdl: SDL3/SDL.h` `Game/src/a.c:2: sdl: SDL.h` `Game/src/a.c:3: sdl: SDL_x.h` |
| SDL_main.h is one finding | `Game/src/a.c`: `#include <SDL3/SDL_main.h>\n` | 1 | `Game/src/a.c:1: sdl: SDL3/SDL_main.h` |
| two names on a line, digits in them | `Game/src/a.c`: `int a = SDL_A1 + SDL_B2;\n` | 1 | `Game/src/a.c:1: sdl: SDL_A1` `Game/src/a.c:1: sdl: SDL_B2` |
| sdl in a file of tools | `tools/a.c`: `int a = SDL_A;\n` | 1 | `tools/a.c:1: sdl: SDL_A` |

**What is blanked**

| Case | Made, over the base | Exit | Lines printed |
|---|---|---|---|
| no finding in comments, strings and names | `Game/src/a.c`: `// SDL_A open(0)\n/* SDL_B\n open(1) */\nchar *s = "a\\" SDL_C open(2)";\nint c = 'SDL_'; int my_SDL_x; int xSDL_y; int SDL3; int SDLx;\n` | 0 | `layers: no finding in 9 files` |
| quote in a character constant | `Game/src/a.c`: `char q = '"'; SDL_Q(); char r = '"';\n` | 1 | `Game/src/a.c:1: sdl: SDL_Q` |
| escaped backslash before the closing quote | `Game/src/a.c`: `char *s = "a\\\\"; SDL_Q();\n` | 1 | `Game/src/a.c:1: sdl: SDL_Q` |
| quote that is not closed in a line | `Game/src/a.c`: `#error "oops\nint a = SDL_Q;\nchar *s = "x";\n` | 1 | `Game/src/a.c:2: sdl: SDL_Q` |
| comment mark in a string | `Game/src/a.c`: `char *s = "//"; SDL_Q();\n` | 1 | `Game/src/a.c:1: sdl: SDL_Q` |
| comment opener in a string | `Game/src/a.c`: `char *s = "/*"; SDL_Q();\n` | 1 | `Game/src/a.c:1: sdl: SDL_Q` |
| between two comments | `Game/src/a.c`: `/* a */ SDL_Q(); /* b */\n` | 1 | `Game/src/a.c:1: sdl: SDL_Q` |
| line comment continued | `Game/src/a.c`: `// x \\\nSDL_A\nint a = SDL_B;\n` | 1 | `Game/src/a.c:3: sdl: SDL_B` |
| apostrophe in a line of text | `Game/src/a.c`: `#error don't\nint a = SDL_Q;\n` | 1 | `Game/src/a.c:2: sdl: SDL_Q` |
| line after a long comment | `Game/src/a.c`: `/* a\nb\nc */\nint v = SDL_Q;\n` | 1 | `Game/src/a.c:4: sdl: SDL_Q` |
| byte above 0x7F | `Game/src/a.c`: `// caf\xe9 \xc3\xa9\nint v = SDL_Q;\n` | 1 | `Game/src/a.c:2: sdl: SDL_Q` |
| CRLF line ends | `Game/src/a.c`: `int a;\r\n#include <SDL3/SDL.h>\r\n` | 1 | `Game/src/a.c:2: sdl: SDL3/SDL.h` |

**`call`**

| Case | Made, over the base | Exit | Lines printed |
|---|---|---|---|
| calls of the three groups in game | `Game/src/a.c`: `int a = open(0, 0);\nlong t = time(0);\nint s = socket(1, 2, 3);\n` | 1 | `Game/src/a.c:1: call: open` `Game/src/a.c:2: call: time` `Game/src/a.c:3: call: socket` |
| calls of the three groups in engine | `Engine/src/a.c`: `int a = open(0, 0);\nlong t = time(0);\nint s = socket(1, 2, 3);\n` | 1 | `Engine/src/a.c:1: call: open` `Engine/src/a.c:2: call: time` `Engine/src/a.c:3: call: socket` |
| every name of the lists | `Game/src/a.c`: the line `x = NAME(0);\n` for each of the 70 names, in the order of the three groups | 1 | 70 lines `Game/src/a.c:I: call: NAME`, I from 1 to 70 |
| space or newline before the paren | `Game/src/a.c`: `x = open (0);\ny = fopen\n (0);\n` | 1 | `Game/src/a.c:1: call: open` `Game/src/a.c:2: call: fopen` |
| after a greater-than | `Game/src/a.c`: `x = n>read(0);\n` | 1 | `Game/src/a.c:1: call: read` |
| names that are no call | `Game/src/a.c`: `int a = plat_open(0) + kopen(0) + xread(0) + read2(0);\nint b = p->read(0) + s.close(0) + p -> write (0) + q . send(1);\nint time = 0;\ntime++;\nint c = time;\n/* open(0) */ // close(0)\nchar *s = "open(0)";\n` | 0 | `layers: no finding in 9 files` |
| name after a digit | `Game/src/a.c`: `int a = 12read(0);\n` | 0 | `layers: no finding in 9 files` |
| names of no list | `Game/src/a.c`: `printf("x"); fprintf(stderr, "x"); getenv("x"); exit(1); malloc(1); free(0);\n` | 0 | `layers: no finding in 9 files` |
| calls outside the two directories | `Platform/src/a.c`: `int a = open(0, 0);\nlong t = time(0);\nint s = socket(1, 2, 3);\n`; `tests/unit/a.c`: `int a = open(0, 0);\nlong t = time(0);\nint s = socket(1, 2, 3);\n`; `tools/a.c`: `int a = open(0, 0);\nlong t = time(0);\nint s = socket(1, 2, 3);\n` | 0 | `layers: no finding in 11 files` |

**`up`**

| Case | Made, over the base | Exit | Lines printed |
|---|---|---|---|
| Platform includes Engine | `Platform/src/a.c`: `#include "e.h"\n` | 1 | `Platform/src/a.c:1: up: Engine/src/e.h` |
| Platform includes Game by a path with .. | `Platform/src/a.c`: `#include "../../Game/src/g.h"\n` | 1 | `Platform/src/a.c:1: up: Game/src/g.h` |
| Platform includes Game in angle brackets | `Platform/src/a.c`: `#include <g.h>\n` | 1 | `Platform/src/a.c:1: up: Game/src/g.h` |
| Engine includes Game by two ways | `Engine/src/a.c`: `#include "../../Game/src/g.h"\n#include "g.h"\n` | 1 | `Engine/src/a.c:1: up: Game/src/g.h` `Engine/src/a.c:2: up: Game/src/g.h` |
| system header beside a tracked namesake | `Game/src/types.h`: `int t;\n`; `Engine/src/a.c`: `#include <sys/types.h>\n` | 0 | `layers: no finding in 10 files` |
| namesake of a header beside the file | `Engine/src/own.h`: `int o;\n`; `Game/src/own.h`: `int o;\n`; `Engine/src/a.c`: `#include "own.h"\n`; `Engine/src/s/own2.h`: `int o;\n`; `Game/src/own2.h`: `int o;\n`; `Engine/src/s/a.c`: `#include "own2.h"\n` | 0 | `layers: no finding in 14 files` |
| angle brackets do not look beside the file | `Engine/src/s/w.h`: `int w;\n`; `Game/src/w.h`: `int w;\n`; `Engine/src/s/a.c`: `#include <w.h>\n` | 1 | `Engine/src/s/a.c:1: up: Game/src/w.h` |
| includes that are no finding | `Engine/src/a.c`: `// #include "g.h"\n/* #include "g.h" */\n#include "nothing.h"\n#include "../../../Game/src/g.h"\n#include "../../tests/unit/test_x_sdl.c"\n/* a\n#include "g.h"\n*/\n#include "e.h" /* x */\n`; `Game/src/a.c`: `#include "e.h"\n` | 0 | `layers: no finding in 10 files` |
| include after a comment on its line | `Engine/src/a.c`: `/* a */ #include "g.h"\n` | 1 | `Engine/src/a.c:1: up: Game/src/g.h` |
| a namesake in two layers, found in the order of the build | `Engine/src/d.h`: `int d;\n`; `Game/src/d.h`: `int d;\n`; `Platform/src/d.h`: `int d;\n`; `Platform/src/q.h`: `int q;\n`; `Game/src/q.h`: `int q;\n`; `Platform/src/s/a.c`: `#include "d.h"\n`; `Engine/src/a.c`: `#include <q.h>\n` | 1 | `Engine/src/a.c:1: up: Game/src/q.h` `Platform/src/s/a.c:1: up: Engine/src/d.h` |

**The allowance file**

| Case | Made, over the base | Exit | Lines printed |
|---|---|---|---|
| a row takes its finding away | `Game/src/a.c`: `#include <SDL3/SDL.h>\n`; `tools/check/layers-allow.txt`: `Game/src/a.c sdl SDL3/SDL.h the reason\n` | 0 | `layers: no finding in 9 files` |
| a row takes every finding of its name | `Game/src/a.c`: `int a = SDL_A + SDL_A + SDL_B;\n`; `tools/check/layers-allow.txt`: `Game/src/a.c sdl SDL_A why\n` | 1 | `Game/src/a.c:1: sdl: SDL_B` |
| a row of another kind or file stays stale and the finding stays | `Game/src/a.c`: `#include <SDL3/SDL.h>\n`; `tools/check/layers-allow.txt`: `Game/src/a.c call SDL3/SDL.h why\nGame/src/b.c sdl SDL3/SDL.h why\n` | 1 | `Game/src/a.c:1: sdl: SDL3/SDL.h` `tools/check/layers-allow.txt:1: stale: Game/src/a.c call SDL3/SDL.h` `tools/check/layers-allow.txt:2: stale: Game/src/b.c sdl SDL3/SDL.h` |
| a row that matches nothing | `tools/check/layers-allow.txt`: `# a comment\n\nGame/src/nope.c sdl SDL_X the reason is two words\n` | 1 | `tools/check/layers-allow.txt:3: stale: Game/src/nope.c sdl SDL_X` |
| a comment line is no row, a long reason is one | `Game/src/a.c`: `#include <SDL3/SDL.h>\n`; `tools/check/layers-allow.txt`: `Game/src/a.c sdl SDL3/SDL.h why, in 5 words\n# Game/src/nope.c sdl SDL_X why\n` | 0 | `layers: no finding in 9 files` |
| row with three fields | `tools/check/layers-allow.txt`: `Game/src/a.c sdl SDL_X\n` | 2 | stdout empty; stderr: `layers.py: tools/check/layers-allow.txt:1: want FILE KIND NAME REASON` |
| row with an unknown kind | `tools/check/layers-allow.txt`: `Game/src/a.c stale SDL_X why\n` | 2 | stdout empty; stderr: `layers.py: tools/check/layers-allow.txt:1: unknown kind stale` |

**What is read, the order, how it is run**

| Case | Made, over the base | Exit | Lines printed |
|---|---|---|---|
| a file that is not tracked | not added to git: `Game/src/u.c`: `int a = SDL_A;\n` | 0 | `layers: no finding in 8 files` |
| files that are no .c or .h | `Game/src/a.txt`: `int a = SDL_A;\n` | 0 | `layers: no finding in 8 files` |
| sorted by file, then by line number | `Game/src/z.c`: `int a = SDL_Z;\n`; `Game/src/a.c`: `\n\n\n\n\n\n\n\n\nint b = SDL_B;\nint c = SDL_C;\n`; `Engine/src/m.c`: `int a = SDL_M;\n`; `Game/src/b.c`: `int a = SDL_A;\nint b = SDL_B;\n` | 1 | `Engine/src/m.c:1: sdl: SDL_M` `Game/src/a.c:10: sdl: SDL_B` `Game/src/a.c:11: sdl: SDL_C` `Game/src/b.c:1: sdl: SDL_A` `Game/src/b.c:2: sdl: SDL_B` `Game/src/z.c:1: sdl: SDL_Z` |
| run in a subdirectory | `Game/src/a.c`: `#include <SDL3/SDL.h>\n`; run in `Game/src` | 1 | `Game/src/a.c:1: sdl: SDL3/SDL.h` |
| GIT_DIR in the environment | `Game/src/a.c`: `#include <SDL3/SDL.h>\n`; run with `GIT_DIR=/nonexistent` | 1 | `Game/src/a.c:1: sdl: SDL3/SDL.h` |
| an argument | run with `--x` | 2 | stdout empty; stderr: `layers.py: usage: layers.py \| layers.py --self-test` |
| two arguments | run with `--self-test --x` | 2 | stdout empty; stderr: `layers.py: usage: layers.py \| layers.py --self-test` |
| outside a checkout | a directory that is no git checkout | 2 | stdout empty; stderr: `layers.py: not inside a git checkout` |


The case "every name of the lists" has its own copy of the 70 names in the self-test, apart from
the tool's, so that a name dropped from the tool's list is seen.

**Measured** on 2026-12-13, GCC 16.2.1, with the tool and the change in a scratch tree on
`3b41e09`, where no other commit is named.

- Before the change the acceptance command exits 2 at its first part (`python3: can't open
  file`: there is no `layers.py`).
- With it, on `121c4e2`, the command exits 0 in 167 seconds on a build directory that did
  not exist and in 136 on what that left, other builds running on the machine: the 57 cases
  and `self-test passed`, `layers: no finding in 100 files`, `100% tests passed out of 22`,
  `bincmp: 372 objects equal`. Less its last part it took 75 and 60 seconds. Put one of the
  two `CMakeLists.txt` lines back and the command exits 1 at its `grep`; so does
  `target_link_libraries(Engine PRIVATE m)`.
- `nm -A -u build/libGame.a build/libEngine.a`, filtered for ` U SDL_`: 0 lines, as before
  the change (M2-15).
- `compile_commands.json` with the change (`baseline.py` writes it), 48 entries outside
  SDL3's own: SDL3's include directories are in the command of
  `Platform/src/plat_host_sdl.c`, `tests/unit/test_input_sdl.c`,
  `tests/unit/test_plat_video_sdl.c` and `build/main.c`, which CMake writes empty for `duke3d`
  and which gets them through `plat_sdl`; in none of the other 44.
- This machine has `/usr/include/SDL3/SDL.h`: the compile command of `Game/src/global.c` with
  the change, run with `-include SDL3/SDL.h`, exits 0. A file that includes SDL still compiles
  here without the two lines, so the tool is the check and the build is not.
- Without the line that links `plat_sdl` with SDL the build exits 2 at the links of `duke3d`,
  `test_input_sdl` and `test_plat_video_sdl`, with 194 undefined references to `SDL_` names.
- With the change `python3 tools/check/licences.py` exits 0 (`no finding in 331 files`), and
  `style.py --check 3b41e09` and `baseline.py --check 3b41e09` exit 0 (`not worse than`). The
  self-test takes about 3 seconds and prints 59 lines.
- What the tool does not see, each tried in a made-up tree under `Game/src` or `Engine/src`: a
  call through a macro (`#define OPEN open`, then `OPEN("x", 0);`, and `CALL(open)` with
  `#define CALL(f) f("x", 0)`), through a function pointer (`int (*fn)(const char *, int, ...) =
  open;`) and through a name the list lacks (`pread(`): no finding in each. An include under
  `#if 0` of a header of a higher layer: one `up` finding.
- A scan of the two directories of `0a356fe` for 128 names (126 of them not in the list:
  `pread`, `pwrite`, `ftruncate`, `fsync`, `fcntl`, `popen`, `system`, `strftime`, `ctime`,
  `localtime_r`, `recvmsg`, `shutdown`, `inet_addr`, `_open`, `_stat`, `_dos_open` and others)
  found only `_dos_findfirst` and `_dos_findnext`, the tree's own functions: defined in
  `global.c`, declared in `dukeunix.h` and `dukewin.h`, called in `menues.c`. No name was
  added to the list.
- Seen on `be9bf2e` by the coordinator's script, not repeated: `fprintf` is called 9 times in
  5 files, each time to `stderr`; `filelength` 6 times, the tree's own function. Neither is a
  call of the file system.
- Breaks of the tool (see "Tested"), made on `0a356fe` with the tool these numbers come
  from: 93, each made once in a copy of the tool, each run through the self-test: 92 fail
  it, 1 passes, and that one changes nothing a run shows: with
  `Platform/src` taken out of the directories a name is looked for in, a name found only there
  is of the lowest layer or of none, and is no finding either way.

- Tested by the acceptance command, each broken once and seen to fail it (the self-test, except
  where said):
  - `sdl`: an include of an SDL header and an identifier `SDL_` in a file of the game, of the
    engine, of `Platform/src` not ending in `_sdl.c`, of a test not ending in `_sdl.c`, of
    `tools/`; no finding in `Platform/src/*_sdl.c` and `tests/unit/*_sdl.c` only (not a
    subdirectory, not `.h`, not another directory of `tests/`, not `Game/src`); an include
    with spaces or white space before the `#`; one finding for `<SDL3/SDL_main.h>`; an
    identifier with digits whole; no finding for a name that only holds `SDL_`.
  - What is blanked: a `//` comment, a `/* */` comment over two lines, a comment continued by a
    backslash, a string with an escaped quote, with an escaped backslash before the closing
    quote and with `//` or `/*` in it, a character constant and the quote in one, an
    apostrophe or a quote left open in a line, and an include inside a comment.
  - `call`: one name of each group in a file of the game and of the engine; each of the 70
    names; `open (` and a name and `(` on two lines; `n>read(`; no finding for `plat_open(`,
    `kopen(`, `xread(`, `read2(`, `12read(`, `p->read(`, `s.close(`, `p -> write (`,
    `q . send(`, a variable `time`, a call in a comment or a string, a call in `Platform/src`,
    `tests/` or `tools/`, nor for `printf`, `fprintf`, `getenv`, `exit`, `malloc`, `free`.
  - `up`: `Platform/src` including a header of the engine and of the game, by a bare name, by a
    path with `..` and in angle brackets; `Engine/src` including a header of the game by a path
    with `..` and by a bare name; the order in which a name is looked for; a header beside the
    including file before its namesake of a higher layer; angle brackets that do not look beside
    the file; no finding for `<sys/types.h>` beside `Game/src/types.h`, for a path that leaves
    the top directory, for a header of `tests/`, for an unresolved name, for an include in a
    comment, for the game or a test including the engine, and for an include of the layer's own.
  - The allowance file: a row takes away its finding and every finding of its name; a row that
    matches nothing, and one of another kind or file, is `stale` and exit 1, with the row
    number counted from the first line; fewer than four fields and an unknown kind are exit 2
    with their line; a comment line is no row; a reason of several words.
  - What is read and printed: the count in the last line, which counts `.c` and `.h` only;
    a file that is not tracked and a file that is not `.c` or `.h` are not read; the order of
    the lines; the line number after a comment of several lines, after a CRLF, and with a byte
    above 0x7F in the file; the run from a subdirectory; `GIT_DIR` in the environment; an
    argument; no checkout.
  - The compiled code: `bincmp.sh` compares the commit with the one it started from. Not
    broken here; the command of M2-17 has the same part, and its review saw it name the
    objects of a changed definition and of a changed line.
  - The two lines of `CMakeLists.txt` (the `grep` part: put one back and it exits 1); the
    build (take the `plat_sdl` link line away and it fails at three links, above); the tree
    against the tool and the six rows (take one row away and the tool prints that finding,
    seen for each).
- Not tested by it: that the list is the list of the file system, the clock and sockets of
  AGENTS.md section 11 (the review reads it); what the tool cannot see, listed above; that SDL
  headers are refused by the build (on a machine with SDL's development files in the system
  directories they are not); the reasons of the rows, which the review reads; a
  `target_link_libraries` of `Game` or `Engine` written another way than the regular
  expression says (`(Game)`, a space after the bracket); that any unit test concerns this
  change (they run to show the build still works); that the tool is run by a workflow; what
  a signal during the self-test leaves (the limits are those measured for `licences.py`
  under M2-10, and were not tried again here).

Not here: wiring the tool into a workflow; the symbols that one library defines and another
imports (the six names of `libEngine.a` above), which `nm` shows and the tool does not; a rule
on `printf`, `getenv`, `exit` or the allocator; a rule that the game includes the engine and not
the platform layer; the files of `tools/` and `tests/` beyond the SDL rule; the 1.3D and 1.4
lines.

Settled from what its author raised (pull request 194):

- The self-test runs the base first and then the 57 cases: 58 runs, a line for each, and the
  line `self-test passed`, which are the 59 lines measured. The base is none of the 57.
- A line of the allowance file that holds white space alone is not empty: it is a row with
  fewer than four fields, one line on stderr and exit 2. `tools/check/style.py` reads such a
  line of its own file as no row; the two tools differ there, and no case has such a line.
- A backslash at the end of a line inside a string literal or a character constant: the
  literal ends before it, the backslash stays as it is, and the next line is read as code. A
  `//` comment alone goes on over a line end. No case has it.
- The rule `call` takes a whole identifier, so a letter or `_` before a name of the list
  makes another identifier, which the list lacks. "Does not stand after a letter, digit or
  `_`" is its own check for the digit alone (the case "name after a digit"). A break of the
  letter and `_` parts of that check changes no result: it is no survivor of a tested thing.
  For the rule `sdl` each of the three parts changes what the tool finds; the table has a
  name for the letter (`xSDL_y`) and for `_` (`my_SDL_x`) and none for a digit.
- The author's numbers, to be compared with the review's, on `91da252` (the change is
  `e766807`, then the merge of `cbe33fb`, which moved in `docs/` alone): the command exits 0
  in 166 seconds from a tree with no `build/` and in 145 on what that left, with `self-test
  passed`, `layers: no finding in 100 files`, `100% tests passed out of 22` and `bincmp: 372
  objects equal`; before the change it exits 2 (no `layers.py`). 94 breaks of the tool, each
  failing the self-test; seven were made a second time, three because their text stands
  twice in the tool (the list of names is copied in the self-test) and four because their
  first form changed nothing a case sees.

Seen by its review, left as it is (pull request 194, accepted, merged as `a01b398`):

- No row. 172 single changes of the tool, each judged by the self-test of the changed copy,
  each exit 1: 24 of the rule `sdl`, 16 of what is blanked, 17 of the rule `call` and each
  of the 70 names taken out of the list alone, 20 of the rule `up`, 13 of the allowance
  file, 12 of what is read and printed. Each of the 57 rows and the base say `FAILED` under
  a break made for it. Each of the six rows of the allowance file taken away gives that
  finding and no other; a link line put back fails the `grep`; the `plat_sdl` link line
  taken away gives 194 undefined references at three links; a changed constant of
  `Engine/src/cache.c` fails `bincmp.sh`. The 123 traces of the port are the same bytes on
  base and head, and so are `.text` and `.data` of `build/duke3d`.
- Two single changes pass the whole command. With the digit taken out of the check before
  `SDL_`, no case fails: the table has no name such as `a1SDL_x`. With the text of the
  tool's constant `USAGE` changed, the cases "an argument" and "two arguments" pass: the
  self-test takes their line from that constant, while the tables above state the line.
- Not named above as tested, and passing when taken away: the check that a tracked file is a
  file on disk (no case has a tracked file gone from disk), and the two signal handlers of
  the self-test. TERM, HUP and INT sent to the self-test at four moments each: its directory
  is gone in 12 of 12 runs.
- `#define myopen(x) open(x)` in a file of `Engine/src` is a finding of the kind `call` at
  the line of the definition: "it does not see a call through a macro" holds for the use.
- By the coordinator on `a01b398`, `DN3D_GAMEFILES` unset: the command exits 0 in 124
  seconds, `self-test passed`, `layers: no finding in 100 files`, `100% tests passed out of
  22`, `bincmp: 372 objects equal`. On `master` the last part compares the commit with
  itself.

## M2-12 Builds on three systems on GitHub

- Kind: non-simulation
- Depends: M2-02, M2-03, M2-10, M2-11, M2-20
- Traces: unchanged
- Acceptance: `sh tools/check/ci_green.sh build.yml`
- Runs on: any

`.github/workflows/build.yml` on GitHub-hosted runners: Ubuntu with GCC and with Clang, macOS with
Clang, Windows with MinGW-w64 GCC through MSYS2, on the tree that M2-20 builds. Each builds
and runs `ctest -L unit`,
`tools/backlog/check.py`, `tools/check/layers.py`, `tools/check/licences.py`. Actions pinned by
commit. Trigger: pull requests and pushes to `master`. The Linux jobs install what SDL's
configure needs for X11 and Wayland; measured in `ubuntu:24.04` on 2026-12-06, with these it
configures with both: `libx11-dev libxext-dev libxrandr-dev libxcursor-dev libxfixes-dev
libxi-dev libxss-dev libxtst-dev libxkbcommon-dev libwayland-dev libegl1-mesa-dev
libdecor-0-dev`. `tools/check/ci_green.sh WORKFLOW` uses
`gh` and exits 0 when the last run of that workflow for the checked-out commit succeeded in
every job; it exits 1 when there is no run. No step caches or uploads `build/`: once a job runs
`tools/check/fetch_refs.sh`, `build/refs/` holds CON, MAP and EXE files of the reference
repositories (`SKEPTIC.md`, row 16).

Known before it starts: SDL3 is compiled with no optimisation level (M2-05, seen by its
review): the tree sets no `CMAKE_BUILD_TYPE` and gives its `-O2` after the fetch. A build
type would also define `NDEBUG`, which turns off the library's `assert` in the original
files that still use it: the level is given to SDL3 without one. `README.md` names the compilers
that build the tree (M2-10; M3-01 adds Clang to that sentence): this issue adds to it what
its jobs show beyond that. On MSYS2 `CMAKE_CROSSCOMPILING` is off, so `regen_test`,
`trace_tools` and `frame_tools`, which M2-20 leaves out of a cross build, are registered
there; whether the job runs them is this issue's.

Known since M2-18 (seen by its review): the test `plat_path` fails at its absolute row when
`TMPDIR` ends with `/`, which is the default of macOS, and when it is relative. The Windows
half is M2-20's: `plat_path_fix` is the same code there and leaves a name that `access`
finds as it is, which on Windows is each name that differs by case or by `\`; the test
leaves out the file with `\` in its name and expects such a name unchanged.

Measured on 2026-12-06 on `989f110`, to be used when this issue is brought to standard. Each
compile line of `build/compile_commands.json` was given to the other compiler with
`-fsyntax-only`; nothing was linked or run.

- Clang 23.1, without `-fno-aggressive-loop-optimizations`, which it refuses: every file
  passes but `Engine/src/engine.c`, with the 130 errors M2-02 removes. So after M2-02 a Clang
  build needs that flag given to GCC alone. M3-01 has the sentence; this issue needs it
  first.

Measured again on 2026-12-13, in scratch trees, nothing of it committed. What the block
above says of Clang is of an older tree.

- Clang 23.1.5 on `5bceac9`, with the line `-fno-aggressive-loop-optimizations` taken out of
  `CMakeLists.txt`: `cmake -B build-clang -S . -DCMAKE_C_COMPILER=clang` and the build exit
  0 with no error and 473 warnings (233 of them `-Winvalid-utf8`, 98 `-Wstrict-prototypes`);
  `ctest --test-dir build-clang -L unit` with `DN3D_GAMEFILES` unset: 19 of 19. The trace
  tests were not run there (M3-01).
- The measurements with MinGW-w64, of both dates, are M2-20's now: it built the tree to
  its link and ran it under Wine. Not measured: macOS, and a native build on MSYS2.

## M2-13 Project types in the trace files

- Kind: rename
- Depends: M2-01
- Traces: unchanged
- Acceptance: `sh -c 'base=$(git merge-base origin/master HEAD) && sh tools/check/bincmp.sh "$base" HEAD && python3 tools/check/style.py --check "$base" && ! grep -q M2-01 tools/check/style-allow.txt && ! python3 tools/check/style.py --print | grep -E "^(Game/src/trace\.[ch]|tests/unit/test_trace\.c) type "'`
- Runs on: any

`G/trace.c`, `G/trace.h` and `tests/unit/test_trace.c` were written before the project had
its types (M1-06). Each has a row in `tools/check/style-allow.txt` for the rule `type`, with
the reason `M2-01`: 83, 3 and 27 on `7fd5c42`.

- The three files include `plat_types.h` and spell every type the rule counts as the
  project's: `u8` for `uint8_t`, `i32` for `int`, `usize` for `size_t`, and so on. Each is
  the same type on the hosts the header accepts, so the compiled code does not change.
- `CMakeLists.txt`: `Platform/src` joins `include_directories`, for every target.
  `G/game.c:57` includes `trace.h` and so the new header; an include directory of the two
  trace targets alone stops the build of `game.c` (measured).
- Nothing else changes: `COUNT` stays (`countof` has another type), and no `assert` is added.
- The three rows leave `style-allow.txt`, which stays, empty, and `style.py --print` has no
  `type` line for the three files: `--check` alone passes on any count that did not rise.
- Where the header's include goes in each file is free. After `duke3d.h`, the `assert` of
  the header is the one the file has (M2-01, seen by its review).
- The two checks compare with the commit the branch left `master` at, not with
  `origin/master`: another pull request merged meanwhile changes other objects and counts.
- Before the change the acceptance command exits 1 at `grep`.
- Measured on 2026-12-06 on the head of M2-01's pull request, with the include line alone in
  the three files and the directory added: `bincmp.sh` exits 0, `44 objects equal`. `game.c`
  then sees the header's names and its `assert`, and compiles to the same code. On `33ffd8a`,
  after M2-03, the tree has 43 objects.

Seen by its review, left as it is (pull request 169):

- In `trace.h` the new include took the line of `#include <stdint.h>`, which the header
  includes itself. `tests/unit/test_trace.c` keeps its own and uses no name of it now.
- The acceptance command does not see whether `style-allow.txt` is there: without the file
  `grep` fails as it does on an empty one.
- In a tree where the branch is merged into `origin/master`, the command's `base` is
  `origin/master` itself: its two checks then compare the merge with `master`.
- `CMakeLists.txt:15` is 100 columns long.

## M2-14 baseline.py: a base that the tree's compile lines cannot build

- Kind: non-simulation
- Depends: M1-20
- Traces: unchanged
- Acceptance: `sh -c 'out=$(python3 tools/check/baseline.py --self-test) && for s in "header in build/: exit 0, want 0, own flags 0, want 0" "base needs its own flags: exit 0, want 0, own flags 1, want 1" "base needs its own flags, added warning: exit 1, want 1, own flags 1, want 1"; do printf "%s\n" "$out" | grep -qx "self-test $s" || exit 1; done'`
- Runs on: any

`baseline.py --check BASE` measures the files of `BASE` with the compile lines of the working
tree, their paths moved to a worktree of `BASE` (M1-15): a change of flags is then not
counted as a change of code. Two things stop it once SDL3 is fetched (M2-05). Measured on
2026-12-06 in the scratch tree of M2-05:

- `python3 tools/check/baseline.py --check origin/master` exits 1 with `compile failed:` and
  `base/Engine/src/display.c:39:10: fatal error: SDL.h: No such file or directory`. The file
  of `BASE` needs SDL 1.2, and the tree's lines no longer name its directory.
- The line of `display.c` then has `-IROOT/build/_deps/sdl3-src/include`. Moved to the
  worktree of `BASE` that directory does not exist: `measure_file` moves every argument that
  starts with the tree's root, and the worktree has no `build/`. `--check` against the
  scratch tree's own commit passes on the review machine only because `/usr/include/SDL3`
  holds the same release there. A machine without it stops.

The change:

- An argument that names a path under the working tree's `build/` is not moved.
- A file of `BASE` that does not compile with the tree's line is measured with the line
  `BASE` has for it: the tool configures the worktree of `BASE` as `load_entries` does, once
  in a run and only when a file needs it, and takes the line from there. Both counts of that
  file, warnings and long functions, come from that line. For each such file it prints
  `FILE: base measured with its own flags`.
- When that line fails too, or `BASE` has no line for the file, no `CMakeLists.txt`, or
  one that does not configure, the tool ends as today, with the message of the first
  failure. A file of the working tree
  that does not compile ends it as today.
- `--self-test`: the first commit of its repository gains three things. A header that its
  `CMakeLists.txt` writes into the build directory at configure time, on an include
  directory there, and `Game/src/g.c`, which includes it. A directory `inc_a` with `h.h`,
  `include_directories(inc_a)`, and `Game/src/h.c`, which includes `h.h` and has one warning.
  Three steps follow the others, each a commit checked against the first, and each prints
  its line with the number of files the run named as measured with their own flags. The
  steps before them leave files with a warning that the first commit does not have: a
  commit takes those files out before the three.
  - `header in build/`: `g.c` gains a comment. Exit 0, and no file is named.
  - `base needs its own flags`: `inc_a` becomes `inc_b`, in the tree and in
    `CMakeLists.txt`. Exit 0, one file named.
  - `base needs its own flags, added warning`: `h.c` gains a second warning. Exit 1, one
    file named.
- The steps before them keep their results and the form of their lines.
- Before the change the acceptance command exits 1: the self-test prints none of the lines.
- A bug fix starts with a failing test (AGENTS.md, section 13): add the three steps first,
  paste their failing lines in the pull request, then change the tool.
- Tested by the acceptance command: a path under `build/` moved; no second measurement; a
  file of `BASE` that fails counted as 0; such a file left out of the comparison.

Seen by its review, left as it is (pull request 173):

- An include directory that is `build/` itself is still moved: the tool looks for
  `ROOT/build/` in the argument. The file of `BASE` then fails with the tree's line and is
  measured with its own.
- When `BASE` does not configure, CMake's own error comes before the message of the first
  failure.
- No step of the self-test reaches the four ends of the second measurement, nor "once in a
  run", nor "both counts". The review's own cases did, and they hold.
- The worktree of `BASE` is made under the resolved temporary directory: with `TMPDIR`
  through a symbolic link the tool otherwise does not find its own lines.
- Read, not run: the worktree of `BASE` is configured with CMake's defaults and `CC`. A
  `build/` whose cache names another compiler would have two compilers counting.
- The tree of M2-05 was simulated. Its pull request is the first real run.

## M2-15 Video through the platform layer

- Kind: non-simulation
- Depends: M2-05, M2-07, M2-06
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -R "^plat_video" --no-tests=error --output-on-failure && ctest --test-dir build -L "unit|retail|selfframes" --no-tests=error --output-on-failure && ! nm -A -u build/libGame.a build/libEngine.a build/libtrace.a build/libsound_off.a | grep -E " U SDL_" && ! nm -u build/libplat.a | grep -q SDL_ && python3 tools/check/baseline.py --check "$(git merge-base origin/master HEAD)" && python3 tools/check/style.py --check "$(git merge-base origin/master HEAD)"'`
- Runs on: data

Goal: the window, the renderer, the 8-bit frame, the palette, the picture's shape, the list of
sizes, the screen capture, the icon, the name of the video driver and the mouse's hold on the
window move out of `Engine/src/display.c` into `Platform/src/plat_video.c` and the library
`plat_sdl` that M2-07 made, with tests. No object of the engine or of the game then imports an
SDL name. The engine hands over an 8-bit frame and a palette of 6-bit values, as it
did; what SDL does with them is the platform's. This issue is a move and a test. Where the player
sees something else afterwards, the text says what, on which side of the hand-over to
`plat_frame_show` and `plat_frame_palette` it falls (M2-04), and why no trace and no frame moves.

All numbers in this text are those of `3e1a3db`, the merge of M2-06. They were measured on
2026-12-13 with GCC 16.2.1, SDL 3.4.22, under `SDL_VIDEODRIVER=dummy` where a window opens, on
`f707164`, the head of M2-06's pull request, whose files outside `docs/` are those of
`3e1a3db`. Functions are named, and the line of `3e1a3db` stands beside the name.

**Measured before the change** (a clean `build/`):

- The acceptance command exits 8 at its first `ctest`: no test is named `plat_video`. Its
  first `nm` part, run alone, exits 1 and lists 32 imports: 31 in `display.c.o` and
  `SDL_Quit` in `global.c.o`. `libplat.a` imports no SDL name.
- `ctest -L "unit|retail|selfframes"` runs 25 tests and they pass. `baseline.py --print` counts
  37 warnings in `display.c` and 39 in `global.c`.
- `display.c.o` imports 31 SDL names and `global.c.o` one. After the change neither imports
  any: `libGame.a`, `libEngine.a`, `libtrace.a` and `libsound_off.a` import no `SDL_` name.
  `libplat_sdl.a` imports 46.

**New files.** `Platform/src/plat_video.h` and `plat_video.c`, in the library `plat`: new code,
first line `// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception`.
`plat` names no SDL. The header defines `struct plat_ok { b32 ok; }`, the enums
`PLAT_WINDOWED` and `PLAT_FULLSCREEN` (`enum plat_screen`), `PLAT_GRAB_OFF` and `PLAT_GRAB_ON`
(`enum plat_grab`) and `PLAT_PALETTE_ENTRIES` 256 and `PLAT_PALETTE_BYTES` 1024.

| Function | What it does |
|---|---|
| `struct plat_ok plat_video_init(const char *title, enum plat_screen screen)` | Keeps the title (cut to 63 bytes) and the screen kind for the next window, then calls the host's init. `ATTR_MUST_USE` |
| `void plat_video_quit(void)` | `plat_video_close()`, then the host's quit |
| `void plat_video_exit(void)` | The host's exit |
| `struct plat_ok plat_video_open(i32 w, i32 h)` | Asserts `w` above 0 and `h` not below 0. `plat_video_close()`, then the host opens a window `w` by `plat_video_screen_h(w)` with the kept title and kind and a frame `w` by `h`. On success keeps the frame, `w` and `h`; on failure nothing is open. `ATTR_MUST_USE` |
| `void plat_video_close(void)` | The host's close; the frame becomes `NULL` and the sizes 0 |
| `u8 *plat_video_pixels(void)`, `i32 plat_video_width(void)`, `i32 plat_video_height(void)` | The frame and its size; `NULL` and 0 when nothing is open |
| `struct plat_ok plat_video_palette(const u8 *bgr0)` | Entry `i` of the 1024 bytes is blue, green, red and a fourth byte. The host gets red, green, blue and 255, each colour as `(v & 63) * 255 / 63` in integers. Returns the host's answer |
| `void plat_video_show(void)` | The host shows the frame |
| `struct plat_ok plat_video_capture(const char *path)` | The host writes the frame and its palette as a BMP |
| `struct plat_ok plat_video_icon(const u8 *bmp, usize size)` | The host takes the bytes of a BMP as the icon |
| `b32 plat_video_grabbed(void)`, `void plat_video_grab(enum plat_grab mode)` | Whether the window holds the mouse; hold it or free it |
| `const char *plat_video_driver(void)`, `const char *plat_video_error(void)` | The host's video driver name and last error |
| `b32 plat_video_mode(i32 index, i32 *w, i32 *h)` | Sets `w` and `h` to size `index` of the list and returns 1; past the last, returns 0 and leaves them |
| `i32 plat_video_screen_h(i32 w)` | `w * 3 / 4` |

The list is `320x200 640x350 640x480 800x600 1024x768`, in that order: `stdres` of
`getvalidvesamodes` (`E/display.c:693`), which the tree's sort and culls leave as it is
(measured: the port prints `Final sorted modelist: (320x200) (640x350) (640x480) (800x600)
(1024x768)` before and after). No other function of `plat_video.c` has a side effect beyond the
kept state (`title`, the screen kind, the frame pointer and the two sizes, all `static`). A
comment of the new files that points into the tree names a file and a function, never a line
number.

The host side is declared in `plat_video.h` and defined in `Platform/src/plat_host_sdl.c`, the
file M2-07 made, by adding the functions below to it (M2-07's two clock functions and M2-06's
input and joystick functions stay). The file is compiled with the options of new code, as M2-07
made it, and is the only file that names an SDL video call. Each call is the one the tree makes
at the base line given.

| Host function | The SDL calls, as the tree makes them |
|---|---|
| `struct plat_ok plat_host_video_init(void)` | `SDL_Init(SDL_INIT_VIDEO)` (385) |
| `void plat_host_video_quit(void)` | `SDL_QuitSubSystem(SDL_INIT_VIDEO)` (282, 439, 875) |
| `void plat_host_video_exit(void)` | `SDL_Quit()` (`G/global.c:497`) |
| `u8 *plat_host_video_open(const char *title, enum plat_screen screen, i32 w, i32 h, i32 screen_w, i32 screen_h)` | `SDL_ClearError`, then `create_video` (222-242) with its window `screen_w` by `screen_h` in place of `w` by `h`, `SDL_WINDOW_FULLSCREEN` or 0 as flags, and `SDL_SetRenderLogicalPresentation(renderer, screen_w, screen_h, SDL_LOGICAL_PRESENTATION_LETTERBOX)`. The frame is `surface->pixels`; `NULL` when a call fails, what was made stays until the next close |
| `void plat_host_video_close(void)` | the four destroy calls and the five `NULL`s of `destroy_video` (207-218) |
| `struct plat_ok plat_host_video_palette(const u8 *rgba)` | `SDL_SetPaletteColors(palette, colours, 0, 256)` from 256 entries of red, green, blue, alpha (849); false when no window is open |
| `void plat_host_video_show(void)` | `SDL_UpdateTexture`, `SDL_RenderClear`, `SDL_RenderTexture`, `SDL_RenderPresent` (247-250) |
| `struct plat_ok plat_host_video_capture(const char *path)` | `SDL_SaveBMP(surface, path)` (428) |
| `struct plat_ok plat_host_video_icon(const u8 *bmp, usize size)` | `SDL_LoadBMP_IO(SDL_IOFromConstMem(bmp, size), true)`, `SDL_SetSurfaceColorKey(image, true, 0)`, `SDL_SetWindowIcon`, `SDL_DestroySurface` (478-482). `ok` is false when the bytes load as no image; whether the window takes the icon is not told: the dummy driver refuses it, and the tree dropped the answer |
| `b32 plat_host_video_grabbed(void)`, `void plat_host_video_grab(enum plat_grab mode)` | `SDL_GetWindowRelativeMouseMode(window)`, `SDL_SetWindowRelativeMouseMode(window, mode == PLAT_GRAB_ON)` (306, 886, 931, 938-941) |
| `const char *plat_host_video_driver(void)`, `const char *plat_host_video_error(void)` | `SDL_GetCurrentVideoDriver()` (417), `SDL_GetError()` |

**`Engine/src/display.c`**, by function, with the base line.

| Function | Becomes |
|---|---|
| `get_framebuffer` (112), `_getVideoBase` (1249), `drawpixel16` (991) | `plat_video_pixels()` where each had `surface->pixels`; the cast of `get_framebuffer` is `(uint8_t *)` where it was `(Uint8 *)` |
| `init_new_res_vars` (127) | `plat_video_width()` and `plat_video_height()` where it had `surface->w` and `surface->h` (134, 135, 139, 143), `plat_video_pixels()` for 147 |
| `go_to_new_vid_mode` (253) | `if (!plat_video_open(w, h).ok)`, with `plat_video_error()` in the message, in place of `destroy_video`, `SDL_ClearError` and `create_video` (256-262) |
| `fullscreen_toggle_and_change_driver` (268) | `plat_video_width()` and `plat_video_height()` for 277 and 278; `plat_video_quit()` for 281 and 282 |
| `mouse_mode` (301) | `plat_video_pixels() == NULL` for `surface == NULL` (303), `mouse_grabbed()` for 306 |
| `_platform_init` (373) | `if (title == NULL) title = "BUILD";` moves above the call; `plat_video_init(title, BFullScreen ? PLAT_FULLSCREEN : PLAT_WINDOWED)` in place of `SDL_Init`, `string_dupe` and the flags (385, 402-411), the failure message names `plat_video_error()`; `(void)iconName;` joins `(void)argc` and `(void)argv`; the print of the driver (417) uses `plat_video_driver()` |
| `screencapture` (422) | `plat_video_capture(filename);` for 428; it returns 0 as it did |
| `setvmode` (433), `_uninitengine` (872) | `plat_video_quit()` for the two calls (438-439, 874-875) |
| `_setgamemode` (446) | `plat_video_icon(iconBMP, sizeof(iconBMP));` for 478-482, inside the `#ifndef PLATFORM_MACOSX`; its two locals go (449, 450) |
| `getvalidvesamodes` (689) | fills the list with `for (i = 0; plat_video_mode(i, &w, &h); i++) add_vesa_mode("standard", w, h);` in place of `stdres`, `add_user_defined_resolution` and `cleanup_vesa_modelist`; the print stays |
| `VBE_setPalette` (806) | `return(plat_video_palette(palettebuffer).ok);` in place of the conversion and `SDL_SetPaletteColors` (821-824, 840-849); `memcpy` to `lastPalette` and `plat_frame_palette` stay, before it; the comment above it names `plat_video_palette` for the conversion |
| `setupmouse` (881) | `plat_video_pixels() == NULL` for `surface == NULL` (883), `plat_video_grab(PLAT_GRAB_ON)` for 886; `plat_mouse_clear()` and `plat_input_drain()` (888, 897) stay |
| `mouse_grabbed` (929), `mouse_grab_toggle` (936) | `plat_video_grabbed()`, `plat_video_grab(PLAT_GRAB_OFF)` and `plat_video_grab(PLAT_GRAB_ON)`; same names and results |
| `_updateScreenRect` (946), `_nextpage` (957) | `plat_video_show()` for `present_frame()`; `_nextpage` keeps its order: `_handle_events`, `plat_frame_show`, show |
| `fillscreen16` (997), `DrawHorizontalRun` (1034), `DrawVerticalRun` (1048), `drawline16` (1062) | `plat_video_width()` and `plat_video_height()` for `surface->w` and `surface->h`, `get_framebuffer()` where it was; the `SDL_MUSTLOCK`, `SDL_LockSurface` and `SDL_UnlockSurface` lines go (no lock is needed: the frame is memory the host does not take back) and `UNLOCK_SURFACE_AND_RETURN` becomes `return;`; the three `Uint8 *` locals of `fillscreen16` (999-1001) are `uint8_t *` |
| `clear2dscreen` (1221) | `int32_t rows = 0;` set to 350, 336 or 480 under the three conditions it had for `rect.h`, cut to `plat_video_height()`, then `memset(plat_video_pixels(), 0, width * rows)`. Where `qsetmode` is neither 350 nor 480, nothing is cleared: the tree's `rect.h` was never set there and `KEN: ENGINE.C:5817-5826` clears nothing |
| `_idle` (1242) | `plat_video_pixels() != NULL` for `surface != NULL`; `plat_clock_wait_ms(1)` stays (M2-07) |

- `#include "plat_video.h"` is the line after the last of the `plat_` includes (`"plat_input.h"`,
  63), which stand after `<assert.h>`: the file's assertions stay the project's.
- `#include <SDL3/SDL.h>` (38) goes. Measured with `grep` on the change: `SDL_` and `Uint` are
  left in `display.c` only in comments and in the text of two messages, and no header of
  `Engine/src` or `Game/src` includes an SDL header.
- Deleted, by name: `surface` (89), `window`, `renderer`, `texture`, `sdl_palette` (90-93),
  `sdl_flags` (95), `titleNameLong` and `titleNameShort` (102, 103), `destroy_video` (207),
  `create_video` (222), `present_frame` (245), `string_dupe` (359), `get_dimensions_from_str`
  (491), `get_max_screen_res` (527), `add_user_defined_resolution` (562), `remove_vesa_mode`
  (578), `cull_large_vesa_modes` (596), `cull_duplicate_vesa_modes` (616), `swap_macro` (632),
  `sort_vesa_modelist` (635), `cleanup_vesa_modelist` (659), `VBE_getPalette` (853; nothing
  calls it) with its declaration in `E/display.h:61`, and the macros `BUILD_USERSCREENRES`,
  `BUILD_MAXSCREENRES` (33, 34), `DEFAULT_MAXRESWIDTH`, `DEFAULT_MAXRESHEIGHT` (72, 73) and
  `UNLOCK_SURFACE_AND_RETURN` (76). Measured with `git grep -w` outside `docs/`: `surface`,
  `window` and `texture` are also words of comments and names of other things in other files
  (`texture` is a local of `E/draw.c`), and no other file names one of the others. The tree
  with the change builds and links without them.
- Stays as it is, by name: `handle_events`, `feed_keys` and `mouse_mode` but for the two lines
  above (M2-06); `plat_mouse_clear` and `plat_input_drain` in `setupmouse`; the timer,
  `inittimer`, `uninittimer` and `sampletimer` (M2-07); `_setgamemode`'s clamp to `MAXXDIM`
  and `MAXYDIM`, its check against the list and its 640 by 480 fallback; `init_new_res_vars`'
  other lines; `getvalidvesamodes`' `vidoption = 1` and its once-only flag; the other `BUILD_`
  names that are defined and never read (28-32, 35, 36); `WriteTranslucToFile`,
  `WritePaletteToFile` and their floating point; `icon.h` and `iconBMP`.
- Counts: no function of `display.c` of 70 lines or fewer passes 70. Measured:
  `baseline.py --print` gives 31 warnings in `display.c` where `3e1a3db` has 37, and the
  same two functions over 70 lines (`init_new_res_vars` 75, `drawline16` 156 to 153).

**`Game/src/global.c`.** `SDL_Quit()` in `Error` (497) becomes `plat_video_exit()`. `#include
<SDL3/SDL.h>` (492) goes and `#include "plat_video.h"` takes the line after `#include
"plat_file.h"` (27). Measured: `tools/check/converge.py --check` still passes, with no change
of `converge.json` or the allowlist. `SDL_Quit` ends the library, not video alone; nobody else
owns it and M2-11 needs `global.c` free of SDL headers, so it is this issue's.

**`E/display.h`** loses the declaration of `VBE_getPalette`. Nothing else of it changes.

**CMake.** `plat` gains `Platform/src/plat_video.c`. `plat_sdl` and the link line of `duke3d`
are M2-07's and stay. Two programs, built with `NEW_C_OPTIONS`, label `unit`:

| Test | Program, links | Runs |
|---|---|---|
| `plat_video` | `tests/unit/test_plat_video.c`, `plat` alone | no argument; defines the thirteen host functions itself |
| `plat_video_sdl` | `tests/unit/test_plat_video_sdl.c`, `plat` and `plat_sdl` | the argument `${CMAKE_BINARY_DIR}/plat_video_sdl.bmp`; `ENVIRONMENT "SDL_VIDEODRIVER=dummy;SDL_AUDIODRIVER=dummy"` |

Both set no variable themselves (M2-07: `setenv` is not C17). `main` is `i32 main(void)` in the
first and `i32 main(i32 argc, char **argv)` in the second. The second includes `<SDL3/SDL.h>`,
which is allowed in a test of `plat_sdl`; `plat` and every other test stay free of it. The second
test takes SDL's `int` out-parameters in `i32` locals: `style.py` counts a plain `int` in a new
file as a `type` and the acceptance command fails on it. Measured: `plat_sdl` and both tests
compile under `-Wall -Wextra -Wpedantic -Wconversion -Werror` with SDL's directory as a plain
include directory.

**Cases of `plat_video`.** The host is a log of calls, one line each, and an answer the test sets.

- `plat_video_screen_h`: 320 gives 240, 640 gives 480, 800 gives 600, 1024 gives 768, 322
  gives 241, 1 gives 0.
- `plat_video_mode`: index 0 to 4 give 320x200, 640x350, 640x480, 800x600, 1024x768; index 5
  and index -1 return 0 and leave `w` and `h` as they were.
- Palette: entry `i` of 256 has blue `i & 63`, green `(i + 21) & 63`, red `(i + 42) & 63`
  and fourth byte `i`. The host gets, for each entry, red, green and blue from this table
  by value, and alpha 255, and one `palette` call. The table, for 0 to 63: 0 4 8 12 16 20 24 28
  32 36 40 44 48 52 56 60 64 68 72 76 80 85 89 93 97 101 105 109 113 117 121 125 129 133 137
  141 145 149 153 157 161 165 170 174 178 182 186 190 194 198 202 206 210 214 218 222 226 230
  234 238 242 246 250 255. The integer formula gives the table (measured, in C at `-O0` and
  `-O2`: `(uint8_t)((((float)v)/63.0)*255.0)` of `E/display.c:841` gives the same 64 values).
- Blue 0xff, green 0x40, red 0x7f give red 255, green 0, blue 255: the low 6 bits. A host that
  answers false makes `plat_video_palette` return false.
- Start-up and open: before any call the frame is `NULL` and the sizes 0.
  `plat_video_init("Duke Nukem 3D", PLAT_FULLSCREEN)` logs `init`; `plat_video_open(320, 200)`
  logs `close` then `open Duke Nukem 3D 1 320x200 320x240`, and the frame is the host's, the
  sizes 320 and 200. A second open of 640 by 350 logs `close` and `open ... 640x350 640x480`.
  `plat_video_close` logs `close` and the frame is `NULL` and the sizes 0.
- An open the host fails (it answers `NULL`) of 800 by 600 returns false after `close` and
  `open ... 800x600 800x600`, with the frame `NULL` and the sizes 0.
- A title of 79 bytes reaches the host as its first 63; `PLAT_WINDOWED` reaches it as 0; a
  host that fails `init` makes `plat_video_init` return false.
- `plat_video_quit` logs `close` then `quit`; `plat_video_exit` logs `exit`; `show`,
  `capture shot.bmp`, `icon` with its first byte and size, `grab 1`, `grab 0`, `grabbed`,
  `driver` and `error` reach the host with their arguments, and the answers come back (true and
  false for the three that return one).

**Cases of `plat_video_sdl`.** Under the dummy driver the renderer is the software one; the
test reads the screen back with `SDL_RenderReadPixels` of the window's renderer
(`SDL_GetWindows`, `SDL_GetRenderer`) as red, green, blue, alpha.

- Start: `plat_video_init("plat_video_sdl", PLAT_WINDOWED)` is ok. A frame of 320 by 0 is
  refused: not ok, the frame `NULL`, the width 0, `plat_video_error()` equal to `Texture
  dimensions can't be 0` (measured: `SDL_CreateSurface` makes the surface of 320 by 0 and
  `SDL_CreateTexture` refuses the texture with that text). `plat_video_driver()` is `dummy`.
  Opening 320 by 200 gives a window titled `plat_video_sdl` without `SDL_WINDOW_FULLSCREEN`.
- For each size of the list: the window is `w` by `w * 3 / 4`; the frame is `w` by `h`; the
  screen read back is `w` by `w * 3 / 4`. Row `r` of the frame holds the index `r % 256` and
  the palette gives entry `i` blue `i & 63` and green `i >> 6`. Screen row `y` shows, in every
  column, the colour of entry `(2y + 1) * h / (2 * screen_h) % 256` with the table above for
  its blue and green, red 0 and alpha 255. Measured: that holds for every pixel of the five
  sizes: SDL's nearest scaling picks the row that holds the centre of the screen row.
- 320 by 200, column `x` holding index `x % 200`: screen column `x` shows entry `x % 200`.
- A palette set after a shown frame shows with the next frame: a frame of index 5, entry 5
  blue 63, gives 0, 0, 255, 255; entry 5 set to green 21 and red 42 gives 170, 85, 0, 255.
- The capture of a 320 by 200 frame with the ramp palette and index `i * 7 / 3` at pixel `i`
  loads with `SDL_LoadBMP` as `SDL_PIXELFORMAT_INDEX8`, 320 by 200, each row equal to the
  frame's, and each palette entry red 0, green and blue from the table. A path in a directory
  that does not exist gives not ok. The test removes its file.
- Icon: the 66 bytes of a 1 by 1, 1-bit BMP are ok; the same less one byte, and 12 bytes of
  text, are not.
- Grab: on gives `plat_video_grabbed()` true, off gives false, on gives true.
- Closed: the frame is `NULL`, the width 0, `plat_video_grabbed()` false and
  `plat_video_palette` not ok. After `plat_video_quit`, `plat_video_init("again",
  PLAT_FULLSCREEN)` and an open of 640 by 480 give a window titled `again` with
  `SDL_WINDOW_FULLSCREEN` set. `plat_video_quit` and `plat_video_exit` end the program.

**What changes for the player, and why no trace and no frame moves.**

- The window is `w` by `w * 3 / 4` and the picture fills it: 4:3 whatever the frame. The tree
  made the window and its logical size `w` by `h`, so 320 by 200 showed as 16:10. This is a
  change of what is seen (AGENTS.md, section 4, row 3) and its source is DIRECTION.md, section
  6 (`docs/DIRECTION.md:174`: "SDL converts the palette and scales to 4:3"). The engine gives
  every size the shape of 320 by 200: `setaspect(65536L,(long)divscale16(ydim*320L,xdim*200L))`
  (`KEN: ENGINE.C:6407`) makes 65536 for 320 by 200, 78643 for 640 by 480 (1.2) and 57344 for
  640 by 350 (0.875), the three pictures of one screen. No source says "4:3" in words.
- It falls after the hand-over: the frame tests hash 200 rows of `frameplace` and the 6-bit
  palette in `plat_frame_show` and `plat_frame_palette`, both before `plat_video_show` and
  before the conversion. `xdim` and `ydim` are the frame's size (`plat_video_width()` and
  `plat_video_height()`), not the window's, and `bytesperline` is the width: SDL's pitch for
  the five sizes is the width (measured: 320, 640, 640, 800, 1024), so the frame's rows lie as
  they did.
- The conversion is integer: equal for 0 to 63 (above). A value above 63 was a float to
  `Uint8` conversion out of range, which C leaves undefined; it is its low 6 bits now, which
  is what a VGA DAC keeps. No source line says so. Measured with a debugger on the first 1200,
  1300 and 1070 frames of the three 1.5 demos, 194, 367 and 171 palettes: none holds a
  colour byte above 63, none is set while no window is open.
- `BUILD_USERSCREENRES` and `BUILD_MAXSCREENRES` go: they add sizes outside the list and cull
  it, which the original has no counterpart for (AGENTS.md, section 15; DIRECTION.md, section
  7). Measured with `grep`: only `display.c` reads them and no tool or test sets them. The
  list itself is not changed (below). The line `Setting resolution ceiling to (1600x1200).`
  that `cull_large_vesa_modes` printed goes with them (measured: it is the one line of the
  port's standard output on 30 tics of `1.5/demo1` that differs before and after).
- The title is kept in a buffer of 64 bytes, where `string_dupe` took a copy at each
  `_platform_init` (408) and never freed the copy before.
- Measured with a debugger under the dummy driver, in `1.5/demo1`, on the base and on the spike
  alike: when `SDL_RenderPresent` is hit the 1000th time, `_nextpage` has been hit 1000 times,
  `SDL_SetPaletteColors` 145 times, `SDL_SetWindowIcon` and `SDL_CreateWindowAndRenderer` once;
  `clear2dscreen`, `drawline16`, `fillscreen16` and `SDL_SaveBMP` have not been hit. On the
  base and on the spike, `clear2dscreen` and `SDL_SaveBMP` have not been hit up to the 1200th,
  1300th and 1070th frame of the three 1.5 demos either.
- After the change the three `trace_` tests and the three `frames_` tests pass: 27 tests of
  `unit`, `retail` and `selfframes` where there were 25. `baseline.py --check` and
  `style.py --check` exit 0 with the base `f707164`; `converge.py --check` exits 0. The
  acceptance command with that base in place of its merge base exits 0, in 125 to 185
  seconds.

**Tested by the acceptance command.** One break each:

- `plat_video_screen_h` other than `w * 3 / 4`; the list changed in a size, shortened, or its
  bound off by one.
- The palette: a colour not `(v & 63) * 255 / 63`, red and blue swapped, alpha not 255, a value
  not masked to 6 bits, an entry left out, the host's answer dropped.
- `plat_video_open`: another size passed for the window's height, no close before it, a frame
  or size kept after a failure, the width and height swapped, `plat_video_init`'s kind not
  kept, a title not cut at 63 bytes, its result dropped.
- `plat_video_quit` without the host's quit, `plat_video_exit` without the host's exit,
  `plat_video_close` that leaves the frame set, any pass-through (`show`, `capture`, `icon`,
  `grab`, `grabbed`, `driver`, `error`) that changes an argument or an answer.
- In the host: nearest scaling changed, the logical size or the window's height other than the
  picture's, red and blue of the palette changed, no `SDL_UpdateTexture`, a capture that
  writes nothing or another surface, an icon that is never ok, a grab inverted, the fullscreen
  flag not set from the kind, the title not given, the driver name, the error text, a window
  that `close` does not destroy, a palette of 255 entries, a frame pointer moved.
- An object of `libGame.a`, `libEngine.a`, `libtrace.a` or `libsound_off.a` that imports an
  `SDL_` name; an SDL name in `libplat.a`; a warning or a long function more
  in an original file; a trace that differs from DOS; a frame that differs from the port's own.

**Not tested by it.** What the dummy driver and a test cannot read, judged by the diff and the
measurements above:

- A real window, a real screen, the full-screen mode of a real display, whether a window takes
  the icon (the dummy driver refuses) or shows its colour key, the letterbox bars, a window
  resized by the player, the mouse held on a real window.
- That `display.c` calls the new functions where the table says and keeps `xdim`, `ydim`,
  `bytesperline` and `frameplace` as they were: the three traces and the three frame tests see
  it, the unit tests do not. `getvalidvesamodes` and the removal of the two `BUILD_` options: the
  port's printed list is equal before and after (measured), no test reads it.
- `clear2dscreen`, `fillscreen16`, `drawline16` and `SDL_SaveBMP` through the game: no demo
  reaches them (measured above); `screencapture` is covered by `plat_video_capture` alone.
- The `SDL_Quit` of `Error`, and the start of the video subsystem by `_platform_init`, which no
  test reaches; the include of `plat_video.h` in `global.c`.
- That `plat_host_video_init` reports a failure of `SDL_Init`, which the dummy driver does not
  give, and that the host copies alpha (it is 255 always).
- The speed of a shown frame, and Clang, MinGW-w64 and macOS: the tree does not build under
  Clang until M3-01, and M2-12 builds the other two.

Settled from what its author raised (pull request 192):

- `display.c` has 32 warnings where this text says 31, and 110 for the rule `type` of
  `style.py` where the scratch change had 112. The row of `clear2dscreen` gives the size of
  its `memset` as a product of two `int32_t`, which the compiler reports once under
  `-Wsign-conversion`; the scratch change cast both factors to `size_t`, which the row does
  not ask. The row decides: 32 and 110 stand. The base has 37 and 139.
- `plat_host_video_open` asserts that no window is open, and `plat_host_video_show` that a
  surface exists. The table of host functions names neither. Both are within AGENTS.md
  section 9 for new code: `plat_video_open` closes before it opens, and the tree's
  `present_frame` read `surface->pixels`, so a missing surface stopped the port there too.
- Under the dummy driver a full-screen window did not get the size the test asked for
  (seen by the author, who did not keep the size). The case of the window opened again
  checks its title and its flag, as this text asks, and not its size.
- The author's numbers on its head, which merges `0a356fe`, beside those above: before the
  change the command exits 8 after 30 seconds, and its first `nm` part alone lists the 32
  imports; with it, exit 0 in 142 seconds from a clean tree and 113 on what that left, 2 of
  2 and 27 of 27; 120 of 120 replays; no `SDL_` import in the four libraries nor in
  `libplat.a`, 46 in `libplat_sdl.a` (20 before); `licences: no finding in 331 files`.
- The author ran no debugger session: the counts this text gives from one are the
  coordinator's, made on the scratch change.

Seen by its review, left as it is (pull request 192, accepted, merged as `3fda2f1`):

- No row. 133 single changes of the listed cases, each killed; seven more that the compiler
  or the linker refused were made another way. The 123 traces of the port are the same
  bytes on base, on head and in the merged tree. `master` moved under the review (M2-17):
  the merged tree was made again on `577e7ec` and the command and the trace tests run in it.
- "A warning more in an original file" is judged against the base, as `baseline.py` does:
  one more in `display.c` passes (33 against the base's 37), the sixth fails.
- Host lines no test reads, beyond those "Not tested by it" names; a break of each passed:
  the palette copied from entry 1 (entry 0 is black in the tests); `SDL_Init` (SDL starts
  video when the window is made); a failed call of `create_video` not reported;
  `SDL_RenderClear`, `SDL_RenderPresent` (the test reads the renderer), `SDL_ClearError`;
  each destroy of texture, surface and renderer and their three `NULL`s; what the host's
  quit and exit do; the palette's check for no window; `SDL_SetWindowIcon`; the logical
  presentation removed or made `STRETCH` (under the dummy driver the window has the logical
  size); the two host assertions. These rest on the review's reading of the diff.
- `plat_video.c` asserts six times more than the table says, each that a pointer it is
  given is not `NULL` (the title, `bgr0`, `path`, `bmp`, `w` and `h` of `plat_video_mode`).
  No call of the tree gives `NULL`; they are of the kind settled above for the host.
- The comment of `plat_video.h` on the frame, "w by h bytes, row after row", holds for the
  five sizes and for every width that is a multiple of 4: SDL's pitch for a width of 322 is
  324 (the review's probe). The port asks for no such width.
- "Before any call the frame is `NULL`": the test reads it before any open, after calls of
  three functions that keep no state.
- One line over 100 columns is added to `Engine/src/display.c`, the message of
  `_platform_init` (121 columns); `style.py` counts 4 such lines there, 5 on the base.
- With gdb under the dummy drivers, on base and on head, at the 60th `domovethings` of
  `1.5/demo1`: `mouse_grab_toggle`, `fullscreen_toggle_and_change_driver`, `drawline16`,
  `drawpixel16`, `fillscreen16` and `clear2dscreen` (`qsetmode` 350 and 480), called by
  hand, printed the same 11 lines on both, and the port then ended with the committed
  trace. Over the whole of the three 1.5 demos 208, 493 and 189 palettes reach
  `VBE_setPalette`, none with a byte above 63, none while no frame is open.
- The review's context was summarised in its middle: the tables of `plat_video.h`,
  `plat_video.c`, the host, `display.c`, `global.c`, `display.h` and `CMakeLists.txt` were
  judged line by line before that and spot-checked after.
- On `3fda2f1` the acceptance command exits 0 in 101 seconds on a built tree: 2 of 2, 27 of
  27, both `nm` parts silent, `baseline` and `style` `not worse than` that commit (the
  merge base of `master` with itself: those two parts compare nothing there).

Not here, each seen by the inventory of this issue and left to the owner named:

- Nothing owns these two, which are one change: a palette change shows on DOS when it is
  written (the DAC; `KEN: VES2.H:706-732`), and in the tree at the next shown frame; and `palto`
  (`G/menues.c:4142`) lacks the wait of one retrace before each step that
  `RECON: MENUES.C:3179-3180` has. So a loop of fades shows no steps. The wait has no test
  (`docs/backlog/README.md`, "No test covers"). M5-12 compares palette lists, not their timing.
- The capture's format: the original writes PCX files `duke0000.pcx` and up (`RECON:
  GAME.C:6654-6666`, `KEN: ENGINE.C:2607-2731`), the tree a BMP under a name `takescreenshot`
  (`G/game.c:10591`) takes from `tempbuf` and not from the string it builds (10646, 10652).
  Whether the 1.5 EXE's own `screencapture` equals Ken's later one needs the EXE.
- The video size feeds the simulation: `ps[p].loogiex[x] = TRAND%xdim;` and the same with
  `ydim` (`G/actors.c:2656-2657`, as `RECON: ACTORS.C:2743-2744`), and both fields are in the
  trace (`G/trace.c:66`). Only mode setting writes `xdim` and `ydim`. Alt and Enter keep the
  size; the video menu (`G/menues.c:3173`) changes it, and M5-09 deletes that menu.
- Which sizes are vanilla's. No source decides: `RECON: GAMEDEFS.H:130-156` names 7 screen-buffer
  sizes and 13 VESA sizes, which no file of RECON but that header names, and `RECON: ASTUB.C:126`
  has a third list; what `SETUP.EXE` writes is in the EXE. The five of the tree stay.
- Mode setting is not the engine's: `getvalidvesamodes` sets `vidoption = 1` (703),
  `_setgamemode` returns 0 always so the fallback of `G/game.c:8334-8341` never runs, and
  there is no early return for an unchanged mode (`KEN: ENGINE.C:2080-2081`).
- `printext256` shows a frame in the middle of drawing: `_updateScreenRect` (`E/engine.c:7725`)
  presents the frame, where `KEN: ENGINE.C:6165-6192` has no such call. `_updateScreenRect`
  keeps its name and calls `plat_video_show`.
- What M2-06 moved and `handle_events` dispatches: the events, Alt and Enter, the joysticks and
  the quit event; the clock and the seed of `rand` (M2-07); a rewrite of `fillscreen16`'s 32-bit
  pointer arithmetic (1021).

## M2-16 File calls beneath loading

- Kind: refactor
- Depends: M2-08, M1-13
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L "unit|retail" --no-tests=error --output-on-failure && grep -qx "Engine/src/filesystem.c" tools/check/simfiles.txt && python3 tools/check/covered.py "$(git merge-base origin/master HEAD)" HEAD && ! nm -A -u build/libGame.a build/libEngine.a build/libtrace.a build/libsound_off.a | grep -E " U (open|read|write|lseek|fstat|stat|mkdir|unlink|fopen|fclose|fread|fwrite|fseek|fgets|fputs|fflush)$"'`
- Runs on: data

Goal: the ten calls of the C library that `Engine/src/filesystem.c` makes beneath map, demo and
CON loading, and that the corpus runs, go through `plat_file`, as M2-08 renamed the others.
Loading is simulation code (AGENTS.md, section 5), so the proof is a refactor's: traces
identical, and every changed line run by the corpus, which `tools/check/covered.py` (M1-13)
shows once the file is on its list.

**What the tree does.** M2-08 left 18 calls. The lines are numbered at `b7a500a`. The runs
were counted on 2026-12-07 at `e64d9de`, where the lines of `filesystem.c` stand four lower
(M2-10 put a notice of four lines at its top), from the coverage data of the 51 plays of
`covered.py`: the three shipped demos of 1.5 and the 48 replays that are `equal`.

| Line | Call | Function | Runs |
|---|---|---|---|
| `E/filesystem.c:79` | `open` | `initgroupfile` | 51 |
| `E/filesystem.c:88` | `read` | `initgroupfile` | 51 |
| `E/filesystem.c:119` | `read` | `initgroupfile` | 51 |
| `E/filesystem.c:139` | `lseek` | `initgroupfile` | 51 |
| `E/filesystem.c:145` | `read` | `initgroupfile` | 2244 |
| `E/filesystem.c:292` | `open` | `kopen4load` | 3362 |
| `E/filesystem.c:340` | `read` | `kread` | 1173 |
| `E/filesystem.c:346` | `lseek` | `kread` | 5,397,094 |
| `E/filesystem.c:353` | `read` | `kread` | 5,397,094 |
| `E/filesystem.c:416` | `fstat` | `filelength` | 153 |
| `E/filesystem.c:457` | `close` | `kclose` | 0 |
| `G/global.c:239` | `access` | `FixFilePath` | 306 |
| `G/global.c:261` | `opendir` | `FixFilePath` | 204 |
| `G/global.c:270` | `opendir` | `FixFilePath` | 0 |
| `G/global.c:281` | `readdir` | `FixFilePath` | 2040 |
| `G/global.c:291` | `closedir` | `FixFilePath` | 204 |
| `G/global.c:571` | `access` | `SafeFileExists` | not compiled: under `PLATFORM_WIN32` |
| `G/global.c:573` | `access` | `SafeFileExists` | 153 |

`nm -A -u` of the four libraries lists nine of the names: `open`, `read`, `lseek`, `fstat` and
`close` in `filesystem.c.o`; `access`, `opendir`, `readdir` and `closedir` in `global.c.o`.

**The change.**

- `Engine/src/filesystem.c`: the ten lines of the table with a count above 0 call `plat_open`
  (79, 292), `plat_read` (88, 119, 145, 340, 353), `plat_lseek` (139, 346) and `plat_fstat`
  (416) where they called `open`, `read`, `lseek` and `fstat`. Nothing else on those lines
  changes: not an argument, not a cast, not what is done with the result. The `open` of line 79
  keeps its third argument, which `plat_open` reads only with `O_CREAT`, as `open` does. The
  file includes `plat_file.h` already (M2-08).
- `Platform/src/plat_file.h` and `plat_file.c`: `i32 plat_fstat(i32 fd, struct stat *out);`
  after `plat_stat`. It calls `fstat` with the arguments it got and returns its result, as the
  first comment of the header says of every function there.
- `tests/unit/test_plat_file.c`, in the case of the descriptor: once the six bytes are written
  and before the descriptor is closed, `plat_fstat(fd, &st)` is 0, `S_ISREG(st.st_mode)` holds
  and `st.st_size` is 6; after the two closes that end the case, `plat_fstat(fd, &st)` is -1.
- `tools/check/simfiles.txt`: the line `Engine/src/filesystem.c`, after `Engine/src/engine.c`.
  Without it `covered.py` reads no line of that file and the proof says nothing: the
  acceptance command reads the list for it. M1-13 named nine paths; there are ten now.
- No other file. `tools/check/converge.py` does not compare `filesystem.c`.

**Left as they are**, for M2-18:

- The `close` of `kclose` (`E/filesystem.c:457`). In the 51 plays `kclose` gets a handle in
  use 3260 times, never one of a file opened from disk: the port leaves at its last trace
  line (M1-13) with its demo still open.
- The five calls of `FixFilePath` (`G/global.c:239` to 291). The second `opendir` (270) is
  for a name with a directory in it, and no play asks for one. The function is the port's
  own, not the original's (`RECON: GLOBAL.C` has none), and is moved or renamed whole.
- The two calls of `SafeFileExists` (`G/global.c:571`, 573): the first is compiled under
  `PLATFORM_WIN32` alone, in no build this workflow makes.

After this issue the four libraries import `close` (`filesystem.c.o`) and `access`, `opendir`,
`readdir`, `closedir` (`global.c.o`), and none of the names the acceptance command lists.

**Measured** on 2026-12-07, GCC 16.2.1, with this change in a scratch tree at `c469666`, whose
code is that of `e64d9de`.

- Before the change the acceptance command exits 1, in 80 seconds on a built tree: 19 of 19
  tests pass, then `tools/check/simfiles.txt` has no line for the file. The `nm` part alone
  lists `open`, `read`, `lseek` and `fstat`, each in `filesystem.c.o`.
- With it the command exits 0, in 241 seconds from a clean tree: 19 of 19 tests; 51 plays
  `identical`; the table of `covered.py` as on `master` (`Game/src/global.c: 69 of 295
  lines`) with the row `Engine/src/filesystem.c: 184 of 326 lines` after that of
  `Engine/src/engine.c`; no line printed as not run; nothing from the `nm` part.
- `ctest -L replay -j8`: 120 of 120. `baseline.py --check`: `not worse`, with 34 warnings in
  `Engine/src/filesystem.c` before and after. `style.py --check`: `not worse`.
- With the `close` of `kclose` renamed too, in one more commit, `covered.py` exits 1 and
  prints the line of that `close` as `Engine/src/filesystem.c:LINE`.
- Not measured: `bincmp.sh`, and a second run on what the first left.

- Tested by the acceptance command: the two results of `plat_fstat` (0 with the size 6 on an
  open file, -1 on a closed descriptor); a changed line of a file of the list that no play
  runs (`covered.py` exits 1 and prints it); the file missing from the list; a play that is
  not `identical` on the coverage build; one of the four names still imported; the three
  shipped demos against DOS on the normal build.
- Not tested by it: the 120 replays on the normal build (label `replay`, which the review
  runs); that each renamed call gets the arguments it got, which is read in the diff, ten
  lines; macOS and Windows (`filelength` at line 416 is compiled for Linux and macOS alone).

Seen by its review, left as it is (pull request 189, accepted, merged as `cc11671`):

- No row. With `plat_` taken off its ten lines, `filesystem.c` of the head is the base's
  file byte for byte. Seven breaks, each a commit run through the whole command, each
  killed. The 123 traces of the port are the same bytes on base and head.
- The run counts of the table above hold on the head's coverage data, line for line.
- "A play that is not `identical` on the coverage build" was broken by changing one digit
  of a reference trace the check reads: a change of the code fails `retail` first, unless
  it is compiled into the coverage build alone, which is how the author broke it.
- With `plat_fstat` filling nothing, the three shipped demos still equal DOS: what
  `filelength` returns reaches no trace line there, and the unit test alone sees it.
- With `SEEK_CUR` for `SEEK_SET` in the `plat_lseek` of `kread` the port never ends:
  `port.py` stops it after 600 seconds, three times, and the command takes 1863 seconds.
- `master` moved three times under the review, once with code (M2-06): the merged tree was
  made again on it and the command and the trace tests passed there.
- On `cc11671` the acceptance command exits 0 in 197 seconds on a built tree: 22 of 22
  tests, 51 plays `identical`, `Engine/src/filesystem.c: 184 of 326 lines`.

Not here: the seven calls left (M2-18); the layer check (M2-11); `Engine/src/unix_compat.h`
and the other headers (M2-17).

## M2-17 Headers no build includes

- Kind: rename
- Depends: M2-05, M2-16
- Traces: unchanged
- Acceptance: `sh -c 'sh tools/check/bincmp.sh "$(git merge-base origin/master HEAD)" HEAD && ! git ls-files | grep -E "(win32_compat|macos_compat|unix_compat|dukewin|DbgHelp)\.h$" && ! git grep -q -E "include *<assert\.h>" -- "*.h" && ! grep -q NOTICE_EXEMPT tools/check/licences.py && python3 tools/check/licences.py --self-test && python3 tools/check/licences.py'`
- Runs on: any

Goal: five headers go, `E/platform.h` defines itself what a build read of one of them, and no
header gives `<assert.h>` to the files that include it. The compiled code stays the same, which
`bincmp.sh` shows.

**What the tree has.** Lines of `57d788e`.

- `E/platform.h:8-18` chooses a header by platform. CMake defines `PLATFORM_UNIX` on every
  host and nothing in the tree defines `PLATFORM_WIN32`, so a build reads
  `Engine/src/unix_compat.h` (65 lines) and never `Engine/src/win32_compat.h` (106 lines),
  `Engine/src/macos_compat.h` (64) or `doscmpat.h`, which the tree does not have.
- `G/duke3d.h:74-76` includes `Game/src/dukewin.h` (72 lines) under `PLATFORM_WIN32`.
  `Game/src/DbgHelp.h` (2437 lines) is a Microsoft header no file includes.
- The author of `unix_compat.h` marked it "(GPLv3+)" (line 6), which is none of the licences
  of AGENTS.md section 12 (`docs/evidence/README.md`, "What limits a release").
  `tools/check/licences.py` holds it to no rule: `NOTICE_EXEMPT` (M2-10).
- `<assert.h>` is included by `E/unix_compat.h:56` and `G/dukeunix.h:39`: 28 of the 40
  translation units of the tree read it through them (`gcc -H`). It replaces the `assert` of
  `plat_types.h` in a file that includes that header first (M2-01, seen by its review). Two
  files assert through the two headers alone: `E/cache.c:201` and `G/menues.c:1342`
  (`G/scriplib.c` and `E/display.c` include `<assert.h>` themselves). In `cache.c` the macro in
  effect is the project's already: `display.h` comes after `platform.h` and brings
  `plat_types.h`. In `menues.c` it is the library's: `plat_file.h` comes first and `duke3d.h`
  after it.

**What a build reads of `unix_compat.h`.** Measured on 2026-12-13, GCC 16.2.1, glibc, at
`57d788e` and again at `bd573be`, the head of M2-16's pull request before its merge: each
definition and each include was taken out in turn, top to bottom, and left out when the tree
still built and its 40 objects were the same bytes. Both times fourteen are read. The last
column is from `bd573be`, with a build that goes on after an error
(`cmake --build build -j8 -- -k`): the files in which the compiler reports one.

| Line | What | Errors in |
|---|---|---|
| 13 | `PLATFORM_SUPPORTS_SDL`, no value | `display.c`, at its `#error` |
| 17 | `kmalloc(x)`, which is `malloc(x)` | `filesystem.c` |
| 18 | `kkmalloc(x)`, which is `malloc(x)` | `engine.c`, `tiles.c` |
| 20 | `kkfree(x)`, which is `free(x)` | `display.c`, `engine.c` |
| 28 | `FP_OFF(x)`, the pointer `x` cast to `int32_t` | `engine.c` |
| 30-32 | `max(x, y)`, the larger of the two | `engine.c`, `tiles.c` |
| 34-36 | `min(x, y)`, the smaller of the two | `engine.c`, `filesystem.c` |
| 38 | `<inttypes.h>` | `platform.h` itself (line 24), `fixedPoint_math.h`, `fixedPoint_math.c`, `network.h`, `network.c` |
| 39 | `__int64`, which is `int64_t` | `draw.c` |
| 41 | `O_BINARY`, which is 0 | `engine.c`, `filesystem.c` |
| 52 | `stricmp`, which is `strcasecmp` | `config.c`, `game.c`, `keyboard.c`, `menues.c` |
| 60 | `<unistd.h>` | `filesystem.c` (`close`) |
| 61 | `<fcntl.h>` | `filesystem.c` (`O_RDONLY`) |
| 63 | `<string.h>` | `filesystem.c`, `tiles.c` (`memset`, `strcpy`, `strncpy`) |

Eleven are not: `<stdlib.h>` (15), `kfree` (19), `UDP_NETWORKING` (43), `PLATFORM_UNIX` (45,
which the command line defines), `strcmpi` (53, which `G/dukeunix.h:60-62` defines), `S_IREAD`
(55, which glibc defines), `<assert.h>` (56), `<sys/types.h>` (57), `<sys/stat.h>` (58),
`<sys/uio.h>` (59, which MinGW-w64 lacks) and `<dirent.h>` (62).

**The change.**

- The five files go: `Engine/src/win32_compat.h`, `Engine/src/macos_compat.h`,
  `Engine/src/unix_compat.h`, `Game/src/dukewin.h`, `Game/src/DbgHelp.h`.
- `Engine/src/platform.h`: in place of lines 8 to 18, the four includes and the ten
  definitions of the table, each with the meaning the table gives, `max` and `min` with their
  arguments and their result in parentheses. They are written from the table, not copied
  from `unix_compat.h`. No `#if`, no `#ifndef`, nothing the table does not name.
- `Game/src/duke3d.h`: lines 74 to 76 go.
- `Game/src/dukeunix.h`: line 39 goes.
- `Game/src/menues.c`: line 36, which is empty, becomes `#include <assert.h>`. The assert of
  line 1342 keeps the library's macro and its line number, and both are in the compiled
  code. No line is added to a `.c` file or taken out of one.
- `tools/check/licences.py`: `NOTICE_EXEMPT` goes, with the sentence of the docstring that
  names it, its comment, the test `or path in NOTICE_EXEMPT` and the case "unix_compat.h
  without notice" of `--self-test`, which leaves 22 cases.
- No other file.

**Measured** on 2026-12-13, with this change in a scratch tree at `57d788e`.

- Before the change the acceptance command exits 1 after 83 seconds: `bincmp: 364 objects
  equal`, then the names of the five files.
- With it the command exits 0 after 79 seconds: `bincmp: 364 objects equal`, the 22 cases and
  `self-test passed`, `licences: no finding in 318 files`.
- The 40 objects of the tree itself are the same files byte for byte before and after, with
  154 warnings from the compiler both times. `baseline.py --check` and `style.py --check`:
  `not worse`.
- Without the line in `menues.c`, `menues.c.o` differs, and no other object.
- The same change on `bd573be`, with `bincmp.sh bd573be HEAD` as the first part of the
  command: exit 0 after 90 seconds, `bincmp: 364 objects equal`, the 22 cases,
  `licences: no finding in 318 files`; `baseline.py --check` and `style.py --check`:
  `not worse`. The run before the change was not made again there.

Known before it starts: M2-18 takes `close` out of `filesystem.c`, the one name for which
the table has `<unistd.h>`. This issue writes the four includes of the table whichever of
the two lands first; what `platform.h` needs after M2-18 was not measured.

Known before it starts: M2-06 and M2-16 have landed since (`cc11671`). `git diff 57d788e
cc11671` is empty over the files this issue names by line (`platform.h`, the five headers,
`duke3d.h`, `dukeunix.h`, `menues.c`, `cache.c`, `licences.py`). The tree has more objects
and more files than the counts above: the author gives the counts of its own base.

- Tested by the acceptance command: the compiled code, object by object (a definition with
  another meaning, a missing one, the line of `menues.c`); the five files; a header that
  includes `<assert.h>`; `NOTICE_EXEMPT`; the licence rules on the tree as it then is.
- Not tested by it: that nothing is in `platform.h` beyond the table, which is read in the
  diff; macOS, Windows and Clang (M2-12): `S_IREAD` and `strcasecmp` come from the C library
  of each.

Settled from what its author raised (pull request 191):

- In `platform.h` the four includes stand first and the ten definitions after them, in the
  order of the table, with one empty line between the two groups. An empty line names
  nothing: it is within "nothing the table does not name".
- Where lines 74 to 76 of `duke3d.h` stood, two empty lines now follow each other. The
  issue says that the three lines go, and no more.
- The author's numbers on its head, which merges `0a356fe`, beside those above: before the
  change the command exits 1 after 85 seconds, `bincmp: 367 objects equal`, then the five
  names; with it, exit 0 in 66 to 77 seconds, 367 objects equal, the 22 cases,
  `licences: no finding in 322 files`. The compiler gives 155 warnings before and after;
  the 11 for `FP_OFF` name its definition in `platform.h` where they named
  `unix_compat.h:28`, and `baseline.py --check` says `not worse`. The 43 objects of the
  tree's own build are the same bytes.
- The author ran no trace test: for this kind the compiled code is the proof (AGENTS.md,
  section 5). The review runs them (`SKEPTIC.md`, rows 2 and 3).

Seen by its review, left as it is (pull request 191, accepted, merged as `e64ec85`):

- No row. Seven breaks, each a commit run through the whole command, each killed. The 123
  traces of the port are the same bytes on base and head, and `duke3d` is the same file
  when both are built in one directory.
- "A missing one": each of the four includes and ten definitions of `platform.h`, made an
  empty line in turn, stops the build, in the files the table names. No break of that case
  builds, so the build is what kills it.
- A comment the change makes false, in a file this issue does not touch: above its last
  include, `tests/unit/test_sound_off.c` says that the game headers bring in `<assert.h>`.
  None does now (`gcc -H`: twice on base, not at all on head). M6-08 has the sentence.
- Beyond the list, one break passed every part after `bincmp.sh`: `unix_compat.h` exempted
  by the end of its path in place of `NOTICE_EXEMPT`. The file is gone, so nothing is left
  to exempt.
- The author showed its run before the change on `fcc2250` and gave that commit to
  `baseline.py` and `style.py`; the merge base of its head is `0a356fe`. The two differ in
  `docs/`, `tools/trace/port.py` and `tools/trace/test_port.py` alone, and the review's runs
  against `0a356fe` say the same.
- Seen by the coordinator on the head, outside what this issue covers: the headers of
  MinGW-w64 use `__int64` themselves, and the definition of `platform.h` breaks them. The
  measurements are under M2-12.
- On `e64ec85` the acceptance command exits 0 in 80 seconds: `bincmp: 367 objects equal`
  (the merge base of `master` with itself is the same commit: that part compares nothing
  there), the 22 cases, `self-test passed`, `licences: no finding in 322 files`.

Not here: the other branches under `PLATFORM_WIN32`, `PLATFORM_DOS` and `PLATFORM_MACOSX`
(`G/duke3d.h:58-64` and `70-72`, `G/global.c`, `G/global.h`, `E/display.c`, `E/engine.c`); the
`assert` of the original files, whichever macro it is; `G/dukeunix.h` itself.

## M2-18 The file calls no corpus run reaches

- Kind: refactor
- Depends: M2-16, M2-19
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L "unit|retail" --no-tests=error --output-on-failure && python3 tools/check/covered.py "$(git merge-base origin/master HEAD)" HEAD && ! nm -A -u build/libGame.a build/libEngine.a build/libtrace.a build/libsound_off.a | grep -E " U (close|access|opendir|readdir|closedir)$"'`
- Runs on: data

Goal: the seven calls of the C library that M2-16 leaves beneath loading go through the
platform layer. A refactor may not change a line no demo runs (AGENTS.md, section 5): M2-19
makes the plays run one of them, and the function that holds five others moves into
`Platform/`, where a unit test runs every line of it.

**What the tree does.** Lines of `57d788e`. Runs over the 51 plays of `covered.py`: on
`master`, and with the change of M2-19 in a scratch tree (both on 2026-12-13).

| Line | Call | Function | Runs | With M2-19 |
|---|---|---|---|---|
| `E/filesystem.c:457` | `close` | `kclose` | 0 | 153 |
| `G/global.c:239` | `access` | `FixFilePath` | 306 | 306 |
| `G/global.c:261` | `opendir` | `FixFilePath` | 204 | 102 |
| `G/global.c:270` | `opendir` | `FixFilePath` | 0 | 0 |
| `G/global.c:281` | `readdir` | `FixFilePath` | 2040 | 1581 |
| `G/global.c:291` | `closedir` | `FixFilePath` | 204 | 102 |
| `G/global.c:571` | `access` | `SafeFileExists` | not compiled | not compiled |
| `G/global.c:573` | `access` | `SafeFileExists` | 153 | 153 |

- `FixFilePath` (`G/global.c:230-303`) is the port's own: `RECON: GLOBAL.C` has none, and DOS
  needs none, its file system ignoring case. Given a name, it makes it the spelling the file
  system has. Its second `opendir` runs for a name with a directory in it that `access` does
  not find. Tried by hand on 2026-12-13: with `/xSUB/GAME.CON` and the file at
  `sub/game.con`, the line runs once and the port then stops with "CON(SUB/GAME.CON) not
  found": `SafeFileExists` corrects a copy of the name and `loadefs` opens the name as
  given. The other callers that give a directory do so under `-game_dir`, an option of xDuke
  (AGENTS.md, section 15). So no play that the port keeps reaches the line, and the function
  moves instead.
- Line 571 is under `PLATFORM_WIN32`, which nothing in the tree defines. `covered.py` passes
  over a changed line that gcov does not call executable.

**The change.**

- `Engine/src/filesystem.c`, `kclose`: `plat_close(` where it calls `close(`.
- `Game/src/global.c`, `SafeFileExists`: `plat_access(` where it calls `access(`, on both
  lines, the one no build compiles included. `i32 plat_access(const char *name, i32 mode);`
  in `Platform/src/plat_file.h` after `plat_fstat` (M2-16): it calls `access`, as the first
  comment of that header says. In `tests/unit/test_plat_file.c`: `plat_access` with `F_OK`
  is 0 for a file the test made and -1 for a name it did not make.
- `Game/src/global.c`, `FixFilePath`: its body, from `#if PLATFORM_UNIX` to `#endif`, becomes
  the one line `plat_path_fix(filename);`. No caller changes.
- `Platform/src/plat_path.h` and `plat_path.c`, in the library `plat`:
  `void plat_path_fix(char *name);`, written to the rules of new code from what the present
  function does (below). `tests/unit/test_plat_path.c`, CTest test `plat_path`, label `unit`,
  linked with `plat` alone.
- `tools/check/converge.py --check` must pass: if the count of `Game/src/global.c` fell, it
  is committed with `--count`.

**What `plat_path_fix` does**, read in the present function and measured with it, compiled
alone, on 2026-12-13.

1. A null pointer, an empty name, or a name that `access` finds with `F_OK`: nothing.
2. The name is read from left to right. Each `\` met becomes `/`. A component ends at a
   separator or at the end of the name.
3. A separator in the first place is passed over; the first directory read is then `/`, and
   `./` otherwise.
4. A separator that is the last character ends the work at once: the component before it
   is not looked up.
5. A component is looked up among the entries of the directory that the name before it
   gives. The first entry `readdir` returns that equals it under `strcasecmp` takes its
   place.
6. A directory that cannot be opened, or no such entry: the work ends, and what comes after
   stays as given.

Cases of `plat_path`. The test makes a directory with the directories `Sub` and `Sub/Deep`
and the empty files `plain.txt`, `UPPER.CON`, `Sub/File.TXT`, `Sub/Deep/x.dat` and
`back\slash.txt` (one file, with a backslash in its name), and works in it. It makes that
directory under `TMPDIR`, or under `/tmp` when that is not set, as
`tests/unit/test_plat_file.c` does, and removes it at its end and when one of its assertions
fails; a test that is killed leaves it.

| Name given | Name after |
|---|---|
| the empty name | the same |
| `plain.txt` | the same |
| `PLAIN.TXT` | `plain.txt` |
| `upper.con` | `UPPER.CON` |
| `missing.txt` | the same |
| `Sub/File.TXT` | the same |
| `SUB/FILE.txt` | `Sub/File.TXT` |
| `sub\file.txt` | `Sub/File.TXT` |
| `Sub\File.TXT` | `Sub/File.TXT` |
| `SUB\DEEP\X.DAT` | `Sub/Deep/x.dat` |
| `sub/deep` | `Sub/Deep` |
| `sub/missing.txt` | `Sub/missing.txt` |
| `sub\missing\x.dat` | `Sub/missing/x.dat` |
| `nope\x\y` | `nope/x\y` |
| `SUB/` | the same |
| `SUB\` | `SUB/` |
| `sub/DEEP/` | `Sub/DEEP/` |
| `SUB/deep\` | `Sub/deep/` |
| `SUB//FILE.TXT` | `Sub//FILE.TXT` |
| `./PLAIN.TXT` | `./plain.txt` |
| `Sub/../PLAIN.TXT` | `Sub/../plain.txt` |
| `SUB/../UPPER.con` | `Sub/../UPPER.CON` |
| `PLAIN.TXT/more/x` | `plain.txt/more/x` |
| `PLAIN.TXT/more/x\y` | `plain.txt/more/x\y` |
| `back\slash.txt` | the same |
| `\` | `/` |
| `/` | the same |
| the directory of the test, then `/SUB/FILE.TXT` | that directory, then `/Sub/File.TXT` |
| `PLAIN.TXT/more` | `plain.txt/more` |

- A null pointer returns.
- The test puts a byte it knows after the terminating zero of each name and finds it there
  after the call.
- The absolute case holds where no directory above the test's has, beside it, a name that
  differs from its own by case alone and that `readdir` gives first. The test's comment says
  so.
- The last row is the one departure from the present function. There the directory
  `plain.txt` cannot be opened while the component in hand ends the name, and the present
  function writes `/` over the terminating zero: what the caller then reads is whatever its
  buffer holds after the name (measured: `plain.txt/more/at`, `at` left by an earlier name).
  `plat_path_fix` leaves the zero. No name on disk matches either result.

**Measured** on 2026-12-13, GCC 16.2.1, with this change in a scratch tree that held the
changes of M2-16 and M2-19 as they stood that day, neither of them merged.

- Before the change the acceptance command exits 1 after 251 seconds from a clean tree: 19
  of 19 tests, 51 plays `identical`, `Game/src/global.c: 69 of 295 lines`,
  `Engine/src/filesystem.c: 186 of 326 lines`, then the five names: `access`, `closedir`,
  `opendir` and `readdir` in `global.c.o`, `close` in `filesystem.c.o`.
- With it the command exits 0 after 225 seconds on a built tree: 20 of 20 tests, 51 plays
  `identical`, `Game/src/global.c: 45 of 259 lines`, `Engine/src/filesystem.c: 186 of 326
  lines`, no line printed as not run, nothing from the `nm` part.
- `converge.py --check`: the counts hold, that of `Game/src/global.c` among them.
  `baseline.py --check` and `style.py --check`: `not worse`. `licences.py`: no finding in 326
  files. `ctest -L replay -j8`: 120 of 120.
- Not measured: a break of each case; `bincmp.sh`; a second run on what the first left.

Known before it starts: M2-06, M2-16 and M2-19 have landed since (`7ed1a40`). `git diff
bd573be 7ed1a40` is empty over `Game/src/global.c`, `Engine/src/filesystem.c`,
`Platform/src/plat_file.c`, `Platform/src/plat_file.h`, `tests/unit/test_plat_file.c` and
`tools/check/simfiles.txt`: the lines named above are where they were. The tree has three
more tests of the label `unit` than the counts above (M2-06): on `7ed1a40` the two labels
of the command hold 22. The author gives the counts of its own base. M2-15 changes
`Game/src/global.c` at `Error` and gives the library `plat` a file in `CMakeLists.txt`, as
this issue does: whichever lands second merges `master`, and the lines of `SafeFileExists`
then stand lower.

Settled from what its author raised (pull request 193):

- Two rows more, the two before `\`, for what the author's breaks showed the table could not
  see. Measured on 2026-12-13 with the present function and with `plat_path_fix` of
  `a08342e`, compiled into one program: both give the results of the 29 rows, the last
  row's departure apart. `back\slash.txt` is a name `access` finds: without rule 1 it
  becomes `back/slash.txt`. In `PLAIN.TXT/more/x\y` the directory `plain.txt` cannot be
  opened when `more` is looked up: with such a directory taken as found the name becomes
  `plain.txt/more/x/y`.
- The check for an empty name has no row: without it `access` does not find the name, the
  loop looks nothing up, and no result differs (the author's break, which survived).
- A second departure: `plat_path_fix` reads at most `1 << 20` entries of a directory, the
  fixed bound AGENTS.md section 9 asks of a loop, and the present function reads them all.
  The header says so. No directory of that size was tried.
- `Game/src/global.c` gains `#include "plat_path.h"`: the declaration, no executable line.
  `converge.py --check` holds with it (the author's run). M2-15 has landed since
  (`3fda2f1`) and put `#include "plat_video.h"` after `#include "plat_file.h"`: the three
  stand in the order `plat_file.h`, `plat_path.h`, `plat_video.h`. In `CMakeLists.txt` the
  library `plat` holds both new files, on lines of at most 100 columns.
- The comment of `_POSIX_C_SOURCE` in `Platform/src/plat_file.c` names `access` too.
- `plat_path.c` holds six assertions, two a function. Read by the coordinator, not broken:
  each states what the lines before it make true for every name (an entry equal under
  `strcasecmp` has the component's length; a directory's name is never empty; the bounds of
  a component), and none stops the port on a name the present function took.
- `RECON: GLOBAL.C` and `2003: GLOBAL.C` hold no `FixFilePath` (`grep -c`: 0 and 0, by the
  coordinator; the author did not open them).
- The author's numbers on `a08342e`, which merges `577e7ec`, beside those above. Before
  the change, on `0a356fe`: exit 1 after 233 seconds, 22 of 22 tests, 51 plays `identical`,
  `Game/src/global.c: 69 of 295 lines`, `Engine/src/filesystem.c: 186 of 326 lines`, the
  five names. With it: exit 0 in 226 seconds from a clean tree and 196 on what that left,
  23 of 23 tests, `Game/src/global.c: 45 of 259 lines`, the other lines as above; 120 of 120
  replays; `licences: no finding in 325 files`. `bincmp.sh` exits 1, as a refactor does:
  the objects of the files this issue changes differ, and `test_trace`, which links `plat`.
- The author's head after this paragraph, `3b41e09`, which merges `19e13fa` (M2-15 and
  M2-17 in it): the test has the 29 rows and `plat_path.c` did not change for them. Exit 0
  in 223 seconds from a clean tree and 182 on what that left: 25 of 25 tests, 51 plays
  `identical`, `Game/src/global.c: 45 of 259 lines`, `Engine/src/filesystem.c: 186 of 326
  lines`; 120 of 120 replays; `licences: no finding in 329 files`. With the `access` check
  removed the test prints that `back\slash.txt` gave `back/slash.txt`; with a directory
  that cannot be opened taken as found, that `PLAIN.TXT/more/x\y` gave
  `plain.txt/more/x/y`. `bincmp.sh` was not run again on that head.

- Tested by the acceptance command: each row of the table and the null pointer; the two
  results of `plat_access`; a changed line of a simulation file that no play runs, the
  `plat_close` of `kclose` among them (`covered.py` exits 1 and prints it); one of the five
  names still imported; the three shipped demos against DOS.
- Not tested by it: the 120 replays (label `replay`, which the review runs); line 571,
  which no build compiles and which is read in the diff; the check for an empty name and
  the bound of `1 << 20` entries (above); macOS and Windows.

Seen by its review, left as it is (pull request 193, accepted, merged as `121c4e2`):

- No row. Each of the 29 rows was broken by three added lines that give its name another
  first character, and the test named that row each time; the null pointer, `plat_access`
  two ways, a changed line no play runs, the `plat_close` of `kclose` run by no play, a name
  still imported and `krand` were each killed. The 123 traces of the port are the same bytes
  on base and head.
- The present function and `plat_path_fix` in one program, on 467,699 names of the review's
  own (up to six components, both separators, a directory that cannot be read, one that
  cannot be searched, names equal but for case, links, a byte above 127): the results differ
  on 7,134 names, each time by the `/` the present function writes over the terminating
  zero and by nothing else. No assertion fired.
- Twenty single changes of `plat_path.c` beyond one a row: each killed, the bound made 1
  and 3 among them, but the check for an empty name removed, which survives as said above.
  One more was refused by the compiler.
- The test runs 57 of 57 executable lines of `plat_path.c` (gcov, `-O0`). In the 51 plays
  `plat_path_fix` runs 306 times: `access` finds 204 names, the 102 others are looked up in
  `./` and in `/` and none is found, so the lines that copy a spelling run in no play.
- The absolute row fails on ground this text does not describe, each tried once: a
  `TMPDIR` that ends with `/` (the empty component after it has no entry), a relative
  `TMPDIR` (and the test's directory then stays), a directory above the test's that can be
  searched and not read. The first is the default of macOS: M2-12 has the sentence.
- With `plat_access` answering -1 for a file that is there, the three shipped demos still
  equal DOS: the test `plat_file` alone sees it.
- `CMakeLists.txt` defines `PLATFORM_UNIX` for every build, so the `#if PLATFORM_UNIX` that
  went with the body of `FixFilePath` changes nothing that is compiled today. What a build
  for Windows gets is not decided here: M2-12 has the sentence.
- The command took 215 to 349 seconds under the load of that hour, more than the 190 to 250
  the review was told.
- On `121c4e2` the acceptance command exits 0 in 216 seconds on a built tree: 25 of 25
  tests, 51 plays `identical`, `Game/src/global.c: 45 of 259 lines`,
  `Engine/src/filesystem.c: 186 of 326 lines`, nothing from the `nm` part (`covered.py`
  compares that commit with itself there: no line is a changed line).

Not here: `-game_dir` and the callers that use it; the other branches under
`PLATFORM_WIN32`; the layer check (M2-11).

## M2-19 Plays read the CON files beside the demo

- Kind: non-simulation
- Depends: M1-13
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && grep -q "def test_con" tools/trace/test_port.py && ctest --test-dir build -L "unit|retail|selfframes" --no-tests=error --output-on-failure && ctest --test-dir build -L replay -j8 --no-tests=error'`
- Runs on: data

Found by M2-16. The DOS run that gives each reference trace has `DEFS.CON`, `GAME.CON` and
`USER.CON` beside its EXE: `tools/oracle/dostrace.py` copies the whole install, and the game
opens a file on disk before it looks in the GRP (`KEN: CACHE1D.C:322`; `loadefs` opens its
files that way, `2003: GAMEDEF.C:1481` and `707`). A play of the port has the GRP, the
demo and the config alone (`run_port` of `tools/trace/port.py`): the port compiles the CON
files of the GRP and closes no file it opened from disk before its last trace line. The
`close` of `kclose` (`KEN: CACHE1D.C:420`, `E/filesystem.c:457`) runs in no play, and M2-18
may not change it.

In the 1.5 install the three files have the bytes of the GRP's own (compared on 2026-12-13).

**The change.**

- `tools/trace/port.py`, `run_port`: the play's directory gets a link to `DEFS.CON`, to
  `GAME.CON` and to `USER.CON` of the install, under those names, each when the install has
  the file. The docstring of the file names them where it names the links to the GRP and to
  the demo.
- `tools/trace/test_port.py`: the case `test_con`. The install of the test gets `GAME.CON`
  and `USER.CON`, of a few bytes the test makes up, and no `DEFS.CON`. Its stand-in for the
  port exits at once unless `GAME.CON` and `USER.CON` of its directory are links with those
  bytes and no `DEFS.CON` is there, a dangling link included; else it plays as the others do.
  The result is `equal` and exit 0.
- No other file.

**Measured** on 2026-12-13, GCC 16.2.1, with this change in a scratch tree at `57d788e`.

- Before the change the acceptance command exits 1 at its `grep`, one second after a build
  that had nothing to do.
- With it the command exits 0 in 241 seconds on a built tree: 22 of 22 tests, then 120 of
  120 replays.
- `tools/trace/status.py --check` exits 0. The 51 plays of `covered.py` are `identical` and
  its table is the one of `master`.
- Counted by gcov over those 51 plays, with the number on `master` in brackets: the `close`
  of `kclose` 153 (0); the `read` of `kread` for a file on disk, `E/filesystem.c:340`, 1326
  (1173); the `fstat` of `filelength` 306 (153); the first `opendir` of `FixFilePath` 102
  (204).
- `test_con` alone fails without the change of `port.py` and passes with it.

- Tested by the acceptance command: the two links and the file the install lacks
  (`test_con`, in the test `trace_tools`); the three shipped demos against DOS, the port's
  frames against its own (`tools/frame/selfframes.py` plays through `port.py`), and the 120
  replays against `tests/corpus-status.txt`, all played with the links.
- Not tested by it: that the `close` then runs, which the command of M2-18 shows; an
  install whose CON files differ from its GRP's (none of 1.5 here does).

Settled from what its author raised (pull request 190):

- The sentence of the docstring of `port.py` that names the links is wrapped again, five
  lines where it had four: that is within "the docstring names them".
- The author's numbers on its head, beside those above: before the change the command exits
  1 at its `grep` 25 seconds after a clean tree; with it, exit 0 in 240 to 299 seconds, 22
  of 22 and 120 of 120; the gcov counts are those above; `bincmp.sh` finds the 364 objects
  equal, since no compiled file changes.

Seen by its review, left as it is (pull request 190, accepted, merged as `7ed1a40`):

- No row. Ten breaks, each killed: six for the listed cases and four beyond them (a copy
  in place of a link, a link under a lower-case name, every link aimed at `USER.CON`, no
  link at all). The 123 traces of the port are the same bytes on base and head.
- The tests of `retail`, `selfframes` and `replay` pass with no link at all, as before the
  change: none of them can tell whether a link is there. The review broke their three
  cases through the file each reads. `test_con` alone sees the links.
- "The install has the file" is `os.path.isfile` in the code: a directory of that name gets
  no link. No install described here has one.
- `converge.py --check` was not run: its brief listed five checkers without it. The diff
  touches no file it reads.
- `master` moved four times under the review, twice with code (M2-06, M2-16): three merged
  trees, about a third of its time.
- On `7ed1a40` the acceptance command exits 0 in 243 seconds on a built tree: 25 of 25
  tests, then 120 of 120 replays.

Not here: the other files the install holds beside its GRP (`DUKE.RTS`); the 1.3D and 1.4
lines, which `port.py` does not play.

## M2-20 MinGW-w64 builds the tree

- Kind: non-simulation
- Depends: M2-08, M2-15, M2-17, M2-18
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build-mingw -S . -DCMAKE_SYSTEM_NAME=Windows -DCMAKE_C_COMPILER=x86_64-w64-mingw32-gcc -DCMAKE_CXX_COMPILER=x86_64-w64-mingw32-g++ && cmake --build build-mingw -j8 && ctest --test-dir build-mingw -L unit --no-tests=error --output-on-failure -j8 && ! ctest --test-dir build-mingw -N | grep -q -E ": (regen_test|trace_tools|frame_tools|trace_|frames_)" && x86_64-w64-mingw32-objdump -p build-mingw/duke3d.exe > build-mingw/duke3d.pe && grep -q -E "^ImageBase[[:space:]]+0000000000400000$" build-mingw/duke3d.pe && grep -q -E "^DllCharacteristics[[:space:]]+00000100$" build-mingw/duke3d.pe && ! grep "DLL Name" build-mingw/duke3d.pe | grep -v -i -E "(kernel32|user32|gdi32|advapi32|imm32|ole32|oleaut32|setupapi|shell32|version|winmm|api-ms-win-crt-[a-z-]+-l1-1-0)\.dll$" | grep -q . && { sh tools/check/bincmp.sh "$(git merge-base origin/master HEAD)" HEAD > build-mingw/bincmp.out; [ $? -le 1 ]; } && ! grep -E "^[^ ]+: differs" build-mingw/bincmp.out | grep -v -E "^(CMakeFiles/plat\.dir/Platform/src/plat_frame\.c\.o|CMakeFiles/test_plat_(file|frame|path)\.dir/tests/unit/test_plat_(file|frame|path)\.c\.o|test_plat_(frame|path)): differs" | grep -q .'`
- Runs on: any

Split off M2-12, which keeps the workflow on GitHub. Goal: MinGW-w64 GCC, run on Linux, builds the
tree and links `duke3d.exe`; the tests of the label `unit` that such a build registers, 19 today,
run and pass under Wine; the compiled code of the Linux build is the same except in the files the
table below names, which `bincmp.sh` shows. A Windows build of the tree is then something a command
makes and checks, and M2-12 and M3-21 start from it.

**What the tree has.** Measured on 2026-12-13 on `fc3ca91`: MinGW-w64 GCC 16.2.0 with the
UCRT, Wine 11.23, CMake 4.5.1, on Linux. Counts of errors are of `cmake --build ... -- -k` with
`-j1`, which goes on after an error.

- Configure. `-DCMAKE_SYSTEM_NAME=Windows` alone stops at the test compile of the C compiler (the
  host's GCC links for Linux); with the C compiler named it stops at the test compile of the C++
  compiler, which SDL3's build asks for; with both named it configures, in 28 seconds on a
  directory with no SDL3. CMake finds `x86_64-w64-mingw32-windres` by itself.
- SDL3 3.4.22, from the pinned archive, builds as a static library for this target
  (`libSDL3.a`, 6,873,848 bytes). Its target gives the link `-lkernel32 -luser32 -lgdi32
  -lwinmm -limm32 -lole32 -loleaut32 -lversion -luuid -ladvapi32 -lsetupapi -lshell32
  -ldinput8`; the tree names none. `duke3d.exe` imports 11 DLLs of Windows (`KERNEL32`,
  `USER32`, `GDI32`, `ADVAPI32`, `IMM32`, `ole32`, `OLEAUT32`, `SETUPAPI`, `SHELL32`,
  `VERSION`, `WINMM`) and 12 `api-ms-win-crt-*` DLLs (the UCRT, part of Windows 10 and later);
  none of `libgcc_s`, `libwinpthread` or `libstdc++`.
- The flags `CMakeLists.txt` gives every compiler, each taken out in turn and the tree built
  again with the other changes of this issue in place: `-fcommon` is needed, the link stops
  with `multiple definition of 'typebuf'` (then `mymembuf`, `_argv`, `_argc`); `-no-pie` as a
  compile option changes nothing (the build and the first demo are as with it); as a link option
  it clears `DYNAMICBASE` and `HIGH_ENTROPY_VA` (`DllCharacteristics` 0x160 becomes 0x100),
  and without it the first demo writes no trace line under Wine, with the image base below;
  `-fno-aggressive-loop-optimizations` is accepted, and the first demo is `identical` without it
  (that tells nothing of the other two, nor of other compilers: it stays, M3-01 has it);
  `PLATFORM_UNIX` is read by `Game/src/dukeunix.h`, and without it 14 errors name `STUBBED`,
  `getch`, `printchrasm` and `Z_AvailHeap`: on Windows too the macro means "the POSIX arms of the
  tree", and no arm of the tree is for Windows (`PLATFORM_WIN32` is defined by no build; the
  `_WIN32` of the compiler is what the table below handles).
- Errors of `fc3ca91`, in the order met: 56 error lines in 7 files. `Engine/src/tiles.c` 41 (the
  headers of MinGW-w64 define `__int64` as `long long`, and `Engine/src/platform.h` as
  `int64_t`); `Game/src/global.h` stops five files at `#error Please define your platform`
  (`filesystem.c`, `game.c`, `global.c`, `rts.c`, `sounds.c`: MinGW-w64 defines no `BYTE_ORDER`);
  `Game/src/global.c` 5 more (`strlwr`, `strupr`, `itoa`, `ltoa`, `ultoa`, which the C library
  declares with other types); `Game/src/game.c` 1 more, in the arm under `_WIN32` that no build
  has compiled (`findGRPToUse` of Microsoft's file functions, with `windows.h` and `getch`);
  `Platform/src/plat_file.c` 4 (`read` and `write` take an `unsigned` count, `mkdir` one
  argument, `fseek` a `long`). With the first two groups out of the way, 10 errors are left
  in 3 files (`game.c` 1, `global.c` 5, `plat_file.c` 4); then 3 in 2 tests
  (`test_plat_frame.c`: `setenv` and `unsetenv`; `test_plat_path.c`: `mkdir`); then the tree
  links.
- Warnings: 139 classed lines on the whole build, against 149 on the Linux build of `fc3ca91`. No
  file and class pair is new; `Game/src/global.c` has 6 `-Wpointer-sign` fewer and
  `Engine/src/fixedPoint_math.c` one `-Woverflow` fewer, since the five functions of
  `global.c` are not compiled; `Game/src/dukeunix.h` gives 33 `-Wpedantic` and not 36. The 24
  warnings `'O_BINARY' redefined` that the unchanged `platform.h` gives are a new class: the
  C library defines `O_BINARY` as 0x8000 and `platform.h` as 0.
- What `O_BINARY` and the mode do to a file on Windows, by a run under Wine of a program of 40
  lines: `fopen(name, "w")` writes `a LF b LF` as 6 bytes and `"wb"` as 4; `fopen(name, "r")`
  and `open(name, 0)` read 3 of 8 bytes where a Ctrl-Z stands and `open(name, 0x8000)` reads 8.
  The C library's `O_BINARY` is 0x8000, so `platform.h`'s 0 is the text mode. In the port, with
  `platform.h` as it was, no binary mode and `duke3d.exe` linked as below, the first demo ran for
  300 seconds at 94 percent of a core, wrote no trace line and did not end; with the library's
  `O_BINARY` and no binary mode in the platform layer, it ended `identical: 2706 tics`.
- Where Windows puts the program. Linked as it stands, `duke3d.exe` has the image base
  0x140000000 (`-no-pie` clears the flags that let Windows move it), and the first demo ends
  at a page fault in `clearbufbyte`: `engine.c` gives `FP_OFF` a pointer to 32 bits, 0x1404d7ca0
  becoming 0x404d7ca0. With `-Wl,--image-base=0x400000` the image is below 4 GB, and the
  play ends. GNU `ld` for this target does not take `--disable-large-address-aware`
  (`unrecognized option`), so no link option measured here brings the heap down. Under Wine a
  program of 20 lines linked at 0x400000 had its static data at 0x5280A0 and its stack, its
  process heap, `malloc` and `VirtualAlloc` between 0x5C3A5FE5C and 0x5C8850000, above 4 GB. The
  three 1.5 demos and the 120 replays play with the heap there (below).
- Plays under Wine, `SDL_VIDEODRIVER=dummy` through the prefix's registry (below), with
  `tools/trace/port.py` and the program in place of `build/duke3d` (a script of three lines that
  starts `wine duke3d.exe`): `1.5/demo1` `identical: 2706 tics` in 8 seconds, `1.5/demo2`
  `identical: 3936 tics` in 17, `1.5/demo3` `identical: 3237 tics` in 10; and `status.py` on the
  120 replays of the corpus, 8 at a time, in 155 seconds: each exits 0, so each gives the line
  that `tests/corpus-status.txt` holds. The temporary directories of `port.py` were removed.
- Tests. Of the 22 tests of the label `unit` on Linux, 19 are programs of the tree or compiler
  commands: `test_trace`, `plat_frame`, `plat_file`, `plat_path`, `plat_clock`,
  `plat_clock_untimed`, `input`, `input_sdl`, `input_sdl_no_stick`, `plat_video`, `plat_video_sdl`,
  `sound_off`, `types_sizes`, `types_assert`, and the five `types_msvc`, `types_32bit`,
  `types_big_endian`, `types_must_use` and `types_printf`, which run `x86_64-w64-mingw32-gcc` itself
  on the host as they stand. The other 3 are `regen_test`, `trace_tools` and `frame_tools`, which
  need `sh` and Python (`tools/oracle/regen_test.sh` and the `unittest` of `tools/trace` and
  `tools/frame`) and nothing of the build. The 14 programs, each run under `wine` by hand, fail in
  these places, in the order met: `test_plat_file` at the mode of a file made with 0640 (Windows
  gives 0666) and at "nothing on disk until the flush" after `plat_fprintf` (the C library's
  `vfprintf` of MinGW-w64 flushes the stream); `test_plat_path` at the file with `\` in its name
  (the file system takes `\` as a separator), then at 15 of its 26 table rows and the absolute row
  (an `access` that finds a name in any case and with `\` leaves it as it is, which is what
  `plat_path.h` says), then at removing its directory (Windows does not remove the current
  directory); `test_plat_video_sdl` at the driver (`window creation failed`: Wine takes
  `SDL_VIDEODRIVER`, `SDL_AUDIODRIVER`, `SDL_VIDEO_DRIVER`, `SDL_AUDIO_DRIVER` and `TMPDIR` out of
  the environment of a Windows program; a value in `HKCU\Environment` of the prefix reaches it). The
  other programs pass as they stand.
- `plat_fseek` and `plat_lseek` with an offset of 4,294,967,296: the first cuts it to a `long`
  of 32 bits, the second to an `off_t`; `_fseeki64` and `_lseeki64` take it.

**The change.** Each row says what it is: a call into the platform layer; a type spelling; an arm
of the preprocessor that a compiler switches by itself, with what stands in it; a definition of
`platform.h` that fights the system's headers; a function the tree defines and the system
declares otherwise.

| File | Change | What it is |
|---|---|---|
| `CMakeLists.txt` | after `FetchContent_MakeAvailable`: `if(CMAKE_CROSSCOMPILING)` sets `CMAKE_CROSSCOMPILING_EMULATOR` to `env -u DISPLAY -u WAYLAND_DISPLAY WINEPREFIX=${CMAKE_BINARY_DIR}/wineprefix WINEDEBUG=-all wine`; writes `${CMAKE_BINARY_DIR}/wine-env.reg` (`SDL_VIDEODRIVER` and `SDL_AUDIODRIVER` set to `dummy` under `HKEY_CURRENT_USER\Environment`); removes the prefix; imports the file with `wine regedit /S`, with `COMMAND_ERROR_IS_FATAL ANY`. A comment above it says why: Wine takes those variables out of the environment | build |
| `CMakeLists.txt` | after the link options of `duke3d`: `if(WIN32)` gives it `-Wl,--image-base=0x400000`, with a comment: the same as `-no-pie` on Linux, the default image base does not fit 32 bits | build |
| `CMakeLists.txt` | `if(NOT CMAKE_CROSSCOMPILING)` from `regen_test` to the end of the file: `regen_test`, `trace_tools`, `frame_tools` and every loop over the corpus (`trace_`, `frames_`, the replays, and the loop of `own` once M3-02 has landed), with a comment: they run on the host. The `-fcommon`, `-no-pie`, `-fno-aggressive-loop-optimizations` and `PLATFORM_UNIX` lines stay as they are | build |
| `Engine/src/platform.h` | `#ifndef __int64` and `#endif` around `#define __int64 int64_t`; `#ifndef O_BINARY` and `#endif` around `#define O_BINARY 0`. `draw.c` is not touched: it spells `__int64` as before, and MinGW-w64 gives that name `long long` | definition that fights the system |
| `Game/src/global.h` | `#if PLATFORM_WIN32` becomes `#if PLATFORM_WIN32 \|\| defined(_WIN32)`; in the arm, `BYTE_ORDER` is `LITTLE_ENDIAN`, which the same file has defined as 1234 above it | arm |
| `Game/src/game.c` | the two `#ifdef _WIN32` (the include of `windows.h`, and the arm of `findGRPToUse` for `FindFirstFile`) become `#ifdef PLATFORM_WIN32`, so that Windows takes the other arm, the one with `plat_opendir` and `d_namlen` | arm |
| `Game/src/global.c` | `#if PLATFORM_UNIX` before `strlwr` becomes `#if PLATFORM_UNIX && !defined(_WIN32)`: the five functions go; nothing in the tree calls them and the C library has them | function the system declares otherwise |
| `Platform/src/plat_file.c` | `#include <limits.h>` and `<string.h>`; `HOST_COUNT(count)`: the count clamped to `INT_MAX` under `_WIN32`, as it stands elsewhere, used by `plat_read` and `plat_write`; `HOST_BINARY`: `_O_BINARY` under `_WIN32`, 0 elsewhere, ORed to the flags in both `open` calls of `plat_open`; `plat_lseek` calls `_lseeki64`, `plat_mkdir` `mkdir(name)`, `plat_fseek` `_fseeki64`, under `_WIN32`; `plat_fopen` puts a `b` after the mode when it has none (`assert` on a mode of 7 characters or more), under `_WIN32`. A comment says what text mode does | platform layer |
| `Platform/src/plat_file.h` | two comments. The first, three lines where two stood: `The file and directory functions of the C library. Without _WIN32 each calls the function of its`, `name with the arguments it got and returns its result; plat_mkdir adds a mode and plat_fprintf` and `calls vfprintf. plat_file.c has the Windows arms.` The one above `plat_mkdir`, on the line it stands on: `mkdir with the mode 0777; with no mode under _WIN32.` | comment |
| `Platform/src/plat_frame.c` | `fopen(path, "a")` becomes `fopen(path, "ab")`, and the comment above says why | platform layer |
| `tests/unit/test_plat_file.c`, `test_plat_path.c`, `test_plat_frame.c` | as the three tables below say | test |
| No other file | `plat_path.c`, `plat_clock.c`, `plat_host_sdl.c`, `plat_input.c`, `plat_video.c`, the headers of `Platform/src` and `draw.c` build and pass as they are; no file of `Game/src` or `Engine/src` outside the rows above | |

`plat_path_fix` does what its header says on Windows without a change: a name that `access`
finds is left alone, and Windows finds a name in any case and with `\` for `/`. A name it does
not find is looked up as on Linux (`readdir` and `strcasecmp`, which MinGW-w64 has). `plat_clock`
and `plat_host_sdl.c` ask for nothing: their tests pass under Wine.

**The tests.** `tests/unit/test_plat_file.c`:

| Case | Value on Windows | Value elsewhere |
|---|---|---|
| mode of a file made with 0640 under `umask(0)` | 0666 | 0640 |
| size after `plat_fopen("w")`, `plat_fwrite` of the 4 bytes `a`, LF, `b`, LF, `plat_fclose` | 4 | 4 |
| bytes `x`, CR, LF, `y`, 0x1A, `z`, CR, LF written with `"wb"`, read with `plat_fopen("r")` and `plat_fread` of 16 | 8, equal to what was written | 8, equal |
| the same file, `plat_open(O_RDONLY)` and `plat_read` of 16 | 8 | 8 |
| `plat_lseek(fd, 4294967296, SEEK_SET)` on a new file | 4294967296 | 4294967296 |
| after `plat_write` of 1 byte there, `plat_lseek(fd, 0, SEEK_END)` | 4294967297 | 4294967297 |
| `plat_fseek(f, 4294967296, SEEK_SET)` on a new stream `"wb"`, 1 byte written, closed, then `plat_lseek(fd, 0, SEEK_END)` on the file | 0, then 4294967297 | 0, then 4294967297 |
| size of the stream's file after 8 bytes and before `plat_fprintf` | 0 | 0 |
| size of the same after `plat_fprintf` and before `plat_fflush` | not asked | 0 |
| the directory for temporary files | the variable `TEMP` | `TMPDIR`; `/tmp` when the variable is not there |

The two offset rows make a sparse file of 4 GiB under the directory for temporary files, and
`st_size` is not read: `struct stat` of MinGW-w64 holds a `long`. `test_binary` runs before
`test_big_offset`, which runs before `test_dir`; every other row stays where it was.

`tests/unit/test_plat_path.c`:

| Case | Value on Windows | Value elsewhere |
|---|---|---|
| files made | `plain.txt`, `UPPER.CON`, `Sub/File.TXT`, `Sub/Deep/x.dat` (4) | those and `back\slash.txt` (5) |
| rows of the table | 26: the row `back\slash.txt` is left out | 27 |
| a row whose given name `access(given, F_OK)` finds | the name given, unchanged (19 of the 26 rows. Fifteen differ from elsewhere: `PLAIN.TXT`, `upper.con`, `SUB/FILE.txt`, `sub\file.txt`, `Sub\File.TXT`, `SUB\DEEP\X.DAT`, `sub/deep`, `SUB\`, `sub/DEEP/`, `SUB/deep\`, `SUB//FILE.TXT`, `./PLAIN.TXT`, `Sub/../PLAIN.TXT`, `SUB/../UPPER.con`, `\`. Four are found elsewhere too and their second column is the name given: `plain.txt`, `Sub/File.TXT`, `SUB/`, `/`) | the table's second column |
| a row it does not find (7 of the 26: `""`, `missing.txt`, `sub/missing.txt`, `sub\missing\x.dat`, `nope\x\y`, `PLAIN.TXT/more/x`, `PLAIN.TXT/more/x\y`) | the table's second column | the same |
| the absolute row, `<dir>/SUB/FILE.TXT` | unchanged | `<dir>/Sub/File.TXT` |
| `PLAIN.TXT/more` | `plain.txt/more` | `plain.txt/more` |
| the directories of the test | made by `plat_mkdir`, which is `mkdir(name, 0777)` on Linux | the same |
| removal | `chdir("..")` before `rmdir` of the directory, on every system | the same |
| the directory for temporary files | `TEMP` | `TMPDIR`, else `/tmp` |

`tests/unit/test_plat_frame.c`: under `_WIN32`, `setenv(name, value, overwrite)` is
`_putenv_s(name, value)` and `unsetenv(name)` is `_putenv_s(name, "")`, which removes the
variable; the file the test reads is opened with `"rb"`, so that a CR LF in it shows.

**Measured** on 2026-12-13, with this change in a scratch tree at `fc3ca91`, MinGW-w64 GCC
16.2.0, Wine 11.23.

- Before the change the acceptance command exits 2 after 37 seconds, at `cmake --build`:
  `plat_file.c` has the four errors above. After it, in a clean directory, it exits 0 in 179
  seconds (the archive of SDL3 is fetched and built in it); the second time, with the tree built,
  exit 0 in 115 seconds, of which `bincmp.sh` takes about 80.
- `ctest -L unit` of the cross build: 19 of 19 in 5 seconds with `-j8`; one after the other each
  test takes 4.5 seconds, which is Wine's start.
- `bincmp.sh fc3ca91 HEAD` on the Linux build names exactly: `plat_frame.c.o` (the mode `"ab"`),
  `test_plat_file.c.o`, `test_plat_frame.c.o`, `test_plat_path.c.o` and the program
  `test_plat_path`. With the three tests and `plat_frame.c` taken back to `fc3ca91` it gives
  `bincmp: 372 objects equal`: no object of `Game/src`, `Engine/src` or `plat_file.c` moves.
- On Linux, as before: `ctest -L "unit|retail|selfframes"` and `ctest -L replay -j8` (counts
  below).
- Breaks, 24 changes of the tree each run through the acceptance command: 22 make it exit
  non-zero (among them: the image base, `-no-pie`, a DLL, each arm of `plat_file.c`, each arm
  of the tests, the guard of `__int64`, the tests of the host in a cross build, a move of an
  object of `Game/src`); 2 leave it at 0: the guard of `O_BINARY` in `platform.h` and the
  variable `TEMP` in the tests (Wine sets the counterpart of `TMPDIR` too).

- Tested by the acceptance command: the build for Windows to its link, each error above (an arm, a
  definition, a call that is put back stops the build); the 19 tests under Wine, and so each Windows
  arm of `plat_file.c` that a row reaches (the binary mode of both open calls, the 64-bit offsets of
  `plat_lseek` and `plat_fseek`, `mkdir` with one argument), the rule of `plat_path_fix` there,
  `setenv` of the test, the video driver of the prefix; the image base, the flags that clear
  `DYNAMICBASE`, and the DLLs `duke3d.exe` imports; that the tests of the host are left out of a
  cross build (their names are not among its tests); that no object of `Game/src`, `Engine/src` or
  the rest of `Platform/src` changes on Linux.
- Not tested by it: the include of `windows.h` in `game.c`, which goes under `PLATFORM_WIN32`
  with the arm of `findGRPToUse` (put back under `_WIN32` the tree builds and the tests pass);
  the audio driver of the prefix (no test opens an audio device: without the line
  `SDL_AUDIODRIVER` of `wine-env.reg` the 19 tests pass); the `"rb"` of `test_plat_frame.c`
  alone (with `"r"` the test passes; with `"rb"` it kills `plat_frame.c` put back to `"a"`);
  that no other test is left out of a cross build (the 19 names above are read in
  `ctest --test-dir build-mingw -N`); a real Windows; a real window; what Wine does not show (the
  NTFS rules for a sparse file, the rights of a file, `TEMP` on a machine that has none); the clamp
  of `HOST_COUNT` (a count over 2,147,483,647 bytes needs a buffer of 2 GiB); `plat_stat` of a file
  over 2 GiB (`struct stat` of MinGW-w64); that `platform.h` guards `O_BINARY` (without the guard
  the build gives 24 warnings and the same code); `TEMP` against `TMPDIR` (a break of it survives);
  the effect of `-fno-aggressive-loop-optimizations`; a play (it needs the game files; M3-21 puts
  the traces under Wine into CTest).

Not here: the workflow on GitHub and the native build on MSYS2 (M2-12); macOS and Clang; the 32-bit
pointers in script slots (M3-09) and in the renderer (`FP_OFF` and the 26 casts of M2-02, no
issue), which this issue does not remove and which the image base only lets work, with the heap
above 4 GB; the traces and frames of a Windows build in CTest (M3-21); the installer, and the
UCRT of a Windows older than 10.

Known before it starts: this text was measured on `fc3ca91`. Since then M2-11 has landed
(`a01b398`): it took the two lines that link `Game` and `Engine` to SDL3 out of
`CMakeLists.txt` and brought `tools/check/layers.py`; the calls this change adds stand in
`Platform/src/plat_file.c`, where that tool looks for none. Two changes on their way touch
`CMakeLists.txt`: M3-02 (pull request 195) adds a loop for the label `own` after the loop of
the replays, which then stands inside the `if(NOT CMAKE_CROSSCOMPILING)` too; M3-01 gives
`-fno-aggressive-loop-optimizations` to GCC alone, and MinGW-w64 GCC is GCC and keeps it.
A test of the label `unit` that another issue adds changes the number 19 and nothing else
of this text.

Decided by the coordinator:

- The acceptance command names the host's tests that a cross build must not have; the draft
  of this text counted the tests, which another issue's new test would have broken.
- A cross build needs Wine at its configure step: the prefix is made there, and a failure
  stops the configure. Nobody needs a cross build without its tests today.
- A comment this change adds says what the C library of Windows does, as measured above (CR
  LF for LF, the end at Ctrl-Z, a count of 32 bits), and says nothing of other systems.
- `README.md` does not change: MinGW-w64 GCC is GCC, and M2-12 says what its jobs show.

By the coordinator, on 2026-12-13: the command above on the scratch change (`1bcc232`, never
pushed, over `fc3ca91`), with `build-mingw` already there: exit 0 in 82 seconds, `100% tests
passed out of 19`, the image base 0x400000, `DllCharacteristics` 0x100, 23 DLL names, and
none of the host's tests among those of `build-mingw`. On `121c4e2`, the code of `917791f`:
exit 2 in 30 seconds at `cmake --build`, with the four errors of `plat_file.c`. On the scratch
change `style.py --check fc3ca91` and `baseline.py --check fc3ca91` exit 0 (`not worse than`),
`licences.py` exits 0 (329 files) and `converge.py --check` exits 0. A `build-mingw` holds 582
MB, 380 of them the Wine prefix. The scratch change merged with `a01b398` (no conflict), from
a tree with no `build-mingw/`: exit 0 in 112 seconds, 19 of 19, `bincmp.sh` naming the five
files above and no other; `layers.py` exits 0 there, `no finding in 100 files`.

Settled from what its author raised (pull request 197):

- `Platform/src/plat_file.h` joined the table of the change after the author reported that
  its first comment and the one above `plat_mkdir` are false on Windows once `plat_file.c`
  has its arms. No object moves by it: `bincmp.sh` names the same five files.
- Under Wine `access` finds 19 of the 26 rows and the absolute row. The table of
  `test_plat_path.c` above said 15 and listed four found names as not found; their expected
  name is the name given either way, and the test applies the rule at run time. The two rows
  are corrected.
- Before the change `test_plat_file` fails at a third place under Wine: the size after
  `plat_fflush`, 13 bytes for 11 in text mode. The list under "What the tree has" lacks it.
- The include of `windows.h` in `game.c` put back under `_WIN32`: the tree builds and the 19
  tests pass. The change stands, so that no arm of the game is switched by a macro the
  compiler defines itself, and it is listed as not tested. "Each error above" is each line
  that fails to compile; that include is none.
- `chdir("..")` of `test_plat_path.c` stands in a function that also runs from `SIGABRT`
  and asserts nothing. Its result goes into a local that is cast to `void`: the author
  reports that the C library of Linux marks `chdir` must-use where `_FORTIFY_SOURCE` is set
  and that a cast of the call does not silence GCC there. A directory left behind fails the
  last assertion of `main`. No departure.
- The body of `if(NOT CMAKE_CROSSCOMPILING)` is not indented, so that the lines of the tests
  are not changed lines. No departure. The file `wine-env.reg` starts with `REGEDIT4`; the
  table gives its values and not its first line. No departure.
- `bincmp.sh` compares commits: a break of the compiled code reaches it as a commit of a
  scratch worktree, not as a change of the working tree.
- The author's numbers, to be compared with the review's, on `6d4c047`: the command exits 0
  in 166 seconds from a tree with no `build-mingw/` and in 154 on what that left, `100% tests
  passed out of 19`, `ImageBase 0000000000400000`, `DllCharacteristics 00000100`, 23 DLL
  names, `bincmp.out` naming the five files; before the change exit 2 in 37 seconds. On Linux
  22 of 22 `unit`, 6 of 6 `retail|selfframes`, 120 of 120 replays. `1.5/demo1` under Wine:
  `identical: 2706 tics`. 28 breaks: 24 killed; the four that pass are the guard of
  `O_BINARY`, `TEMP` in each of the two tests, and the include of `windows.h`.
- M3-02 landed (`6e294ab`) while the review of this change waited. Its test `trace_own/walk`
  matched no name of the acceptance command, which had `trace_[0-9]`: the command has
  `trace_` now, which names each test of the corpus and `trace_tools`, and not `test_trace`
  (the pattern starts at the colon of the line `ctest -N` prints).
- The author's numbers on `cf4d38a`, the head with `3655f9a` merged: the command as it stands
  exits 0 in 126 seconds from a tree with no `build-mingw/` and in 91 on what that left,
  `100% tests passed out of 19`, the three `objdump` results as above, `bincmp.out` the same
  95 lines as on `6d4c047`. With the loop of the `own` tests moved out of the `if`, not
  committed: exit 1 in 12 seconds at the name check, where `ctest -N` shows
  `Test #20: trace_own/walk`. On Linux, on the merge `6f64934` whose code `cf4d38a` has: 22 of
  22 `unit`, 6 of 6 `retail|selfframes`, 1 of 1 `own`, 120 of 120 replays. Not made again on
  that head: the play under Wine and the 28 breaks, which stay those of `6d4c047`.

Settled after its first review (pull request 197, rejected on row 13, one sentence):

- The head comment of `tests/unit/test_plat_file.c` said of the test's directory "removed, also
  when an assertion fails". Under Wine the review saw it left in 10 of 12 failing runs: where a
  descriptor or a stream of the test is open at the failing assertion, `unlink` of the open file
  fails and `rmdir` after it, and the directory stays under the prefix's `Temp` with that file
  in it. The two failing runs that left nothing had no file open. On Linux the sentence held.
  The comment now says both: removed at the end; when an assertion fails, removed on Windows
  only where no file of the test is open at it. The cleanup itself does not change: what a
  failed run leaves is inside the prefix, which the next configure removes.
- The same words at the head of `tests/unit/test_plat_path.c` stay: the review made 9 failing
  runs of that test, at assertions of `make_tree` and `check`, and each removed its directory;
  no file is open at them.
- The comment above `check_absolute` of `test_plat_path.c`, which the change did not touch,
  says that each component of the directory is looked up. On Windows `check` expects the name
  as given, since `access` finds it, and nothing is looked up: the comment gains that case. An
  older sentence that a change makes false is the change's to correct.
- The first comment of `Platform/src/plat_file.h` was given by this issue with a false half:
  `plat_fprintf` calls `vfprintf`, and `plat_mkdir` adds a mode. The table has its new words,
  on three lines.
- "The drivers of the prefix" named two things and one test: the video driver is tested, the
  audio driver is not, and the `"rb"` of `test_plat_frame.c` alone is not. Both lists say so
  now.
- No other row. The review's numbers on `cf4d38a`: the command exits 0 in 166 seconds in a
  clean worktree and in 92 on what that left, 19 of 19, the two header values, 23 DLL names,
  `bincmp.out` of 95 lines naming the five files; on the base exit 2 in 36 seconds. 124 traces
  of the port the same bytes from base and head. 47 breaks of listed things, each killed.
  `1.5/demo1`, `demo2` and `demo3` under Wine: `identical`, 2706, 3936 and 3237 tics.
- The author's answer is `108166e`: the three comments and no line of code. The head comment
  of `test_plat_file.c` is one line longer, so the line of each assertion under it moves by
  one and `test_plat_file.c.o` is no longer the object of `cf4d38a`: two lines of `bincmp.out`
  differ from that head's, in a file that was among the five. The author's numbers on
  `108166e`, to be compared with the review's: the command exits 0 in 170 seconds from a tree
  with no `build-mingw/` and in 172 on what that left, `100% tests passed out of 19`, the two
  header values, 23 DLL names, `bincmp.out` of 95 lines naming the five files. On Linux 22
  `unit` tests without the game files, 7 of `retail`, `selfframes` and `own`, 120 replays. The
  plays under Wine and the breaks were not made again by the author.

Seen by its second review, left as it is (pull request 197, accepted, merged as `48a1fbe`):

- No row, on a whole review of `108166e`. Under a load of 35 to 50 the command exits 0 in
  294 seconds twice on the head and in 178 in the merged tree, and in 140 in the merged tree
  made again once M3-08 had landed: 19 of 19, the two header values, 23 DLL names,
  `bincmp.out` of 95 lines naming the five files; on the base exit 2 after 59 seconds at the
  four errors of `plat_file.c`. 124 traces of the port the same bytes from base and head. 49
  breaks of listed things, each killed. The three demos of 1.5 under Wine: `identical`, 2706,
  3936 and 3237 tics. By the coordinator on `48a1fbe`, with a kept `build-mingw/`: exit 0 in
  162 seconds, 19 of 19, the two header values, 23 DLL names, and `bincmp.out` of one line,
  `bincmp: 373 objects equal`: on `master` the command compares the commit with itself.
- The head comment of `test_plat_file.c` against runs: of 21 failing runs under Wine, the 13
  that fail where a descriptor or a stream of the test is open left the directory with that
  one file, and the 8 where none is open left nothing; on Linux three failing runs left
  nothing. Ten failing runs of `test_plat_path` under Wine removed the directory.
- The column "Value elsewhere" of the two tables of tests is run by no part of the acceptance
  command, which has no Linux test: the Linux `ctest -L unit` of a review sees it.
- The name check of the command names `regen_test`, `trace_tools`, `frame_tools`, `trace_`
  and `frames_`. The tests M3-08 added, `script_1.5` and `script_1.5_tail`, stand inside the
  `if` since the merge; moved out of it, the check would not see them.
- `plat_fopen` puts `b` after any mode without one: a mode with `t` would become `tb`. The 13
  calls of the tree give `r`, `w`, `a`, `rb` and `wb`.
- Broken beyond the list, each surviving as "Not tested by it" says: the guard of `O_BINARY`,
  the include of `windows.h` back under `_WIN32`, the line `SDL_AUDIODRIVER` of
  `wine-env.reg`, `"rb"` of `test_plat_frame.c`. Without the line `SDL_VIDEODRIVER`,
  `plat_video_init` still passes and the test fails at the text of the refused frame.
- `TEMP` against `TMPDIR` was not broken: under Wine `TMPDIR` does not reach the program, and
  the broken test would make its directory in the machine's `/tmp`.
- With `DISPLAY` and `WAYLAND_DISPLAY` removed, Wine 11.23 still writes `MESA-EGL: warning`
  lines to standard error at each start; they are in the output of a failing test.
- The text of the pull request names earlier commits and their runs: the history of the
  hand-ins, which `SKEPTIC.md` keeps out of the text.

**Since M3-21** (pull request 232, merged as `f6ade41`), 2026-12-20: the part `! ctest --test-dir
build-mingw -N | grep -q -E ": (regen_test|trace_tools|frame_tools|trace_|frames_)"` of the
command above no longer passes, and is not meant to. M3-21 puts the trace tests into the cross
build, where they run under Wine: 126 lines of `ctest -N` there now match `trace_`. The
command is the record of what was accepted when this issue was merged; since M3-21 its own
command holds the cross build. Seen by the review of pull request 232; no tool or workflow
of the tree runs the command of this issue.
