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

Seen by its review, left as it is (#167):

- Three changes to the header pass the seven tests: `countof` without its division (the
  array of the test has elements of one byte), an `assert` that fails whatever its condition
  (no test passes a true one through it), and `printf` for `gnu_printf` (only MinGW-w64 shows
  it, as said above). The next change to the header adds the first two cases to the test.
- `<assert.h>` included after the header puts the library's macro back, which `NDEBUG` turns
  off. `G/duke3d.h:71` includes `G/dukeunix.h`, which includes it (line 39): a new file that
  includes `duke3d.h` after `plat_types.h` asserts with the library's macro. M2-08 takes the
  include out of the headers.
- The five compile tests pass `-std=c17` and `-I` for `Platform/src` besides the options of
  the table.
- `CMakeLists.txt` holds the number of the line of `test_types.c` that asserts, 108. A line
  added above it changes both.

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

Seen by its review, left as it is (#168): the `grep` of the acceptance command knows six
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

## M2-05 SDL3 and video through the platform layer

- Kind: non-simulation
- Depends: M2-01, M2-04, M2-09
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

No header that other files include keeps `#include <assert.h>` (`G/dukeunix.h:39`,
`G/dukewin.h:25` and the three `_compat.h`): it replaces the `assert` of `plat_types.h` in a
new file (M2-01, seen by its review). A file that asserts includes it itself.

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
  one, and that `FX_SetupSoundBlaster` leaves its three outputs as they were.
- `CMakeLists.txt`: a library of the new file, built as `trace` is and with `Platform/src`
  as an ordinary include directory, as `test_types` has it (the test likewise), takes the
  place of `audio` and `midi` on the link line. The lists `A` and `A_SRC` and the two libraries go;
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
  differ from DOS.

Seen, not part of this issue: with `FXDevice = 0` and `MusicDevice = 0` in a scratch copy of
the config the scratch build starts and its three traces are still identical. What the
simulation reads with sound on is M6-07's subject. `playmusic` (`G/sounds.c:258`) calls
`PlayMusic`, which the original does not have; it stays until `sounds.c` converges.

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
