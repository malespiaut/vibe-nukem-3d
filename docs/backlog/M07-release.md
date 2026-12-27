# M7 First release

Exit test: `sh tools/release/verify.sh latest`

A git tag makes GitHub build, package and attach binaries for Linux, macOS and Windows. Each
package starts on a machine with nothing installed, and the Linux package plays the 1.5 and 1.4
demos on the local runner with traces equal to DOS. No package holds game data.

The owner pushes tags. Agents do not. Until M9 no hosted machine has data the port can play, so
the hosted check is only that the program starts.

## M7-01 Start-up without data

- Kind: non-simulation
- Depends: M2-08, M3-10
- Traces: unchanged: with a GRP in the working directory the change prints another first line and does nothing else
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -R "^start$" --no-tests=error --output-on-failure && ctest --test-dir build -L "unit|retail" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: the program that M7-02 packs starts on a machine with nothing installed, says what it is and
what it lacks, and stops with status 2 before any window. When no `duke3d*.grp` is in the working
directory the port looks beside its executable too. The first line it prints is its own version,
from `git describe` at build time. Where a GRP is in the working directory nothing changes but that
first line. This text replaces the five lines written before the platform layer existed, which asked
for the same three things. A drafting agent measured on `1c5d9f8` and wrote the change on a commit
of its own; the coordinator carried that change onto `97763d7`, changed it in three places ("Decided
by the coordinator") and measured again ("Measured"). `G/` is `Game/src/`, `E/` is `Engine/src/`,
`P/` is `Platform/src/`. Line numbers are those of `97763d7`. The first review of pull request 260
found that the change broke `tools/check/bincmp.sh`: this text was corrected for it on 2026-12-27,
and each place it added says so.

**What the tree has**, at `97763d7` (the coordinator, GCC, with `SDL_VIDEODRIVER=dummy` and
`SDL_AUDIODRIVER=dummy`, `DISPLAY`, `WAYLAND_DISPLAY` and `DN3D_GAMEFILES` unset, standard input
`/dev/null`, under `timeout 20`; the last two runs of the first item are the drafting agent's, on
`1c5d9f8`, where every file named here but `G/duke3d.h` has the same bytes):

- `build/duke3d` started in an empty directory: exit 0, standard error empty. Standard output:
  `*** Chocolate DukeNukem3D v1.0 ***`, an empty line,
  `Scanning directory './' for a GRP file like 'duke3d*.grp'.`, then five lines that start
  `Could not initialize any original BASE duke3d*.grp file`. The directory stays empty. The same
  binary copied alone into a directory and started from another, empty one: the same lines, exit 0.
  With a 16-byte `duke3d.grp` (`KenSilverman` and four zero bytes) beside that copy and none in the
  working directory: the same lines, exit 0. The tree never looks beside its executable.
- With that 16-byte file in the working directory: the two lines of unknown data of M3-10 and exit 2
  (`tests/unit/test_version_port.py`). The tests reach a real GRP the same way:
  `tools/trace/port.py:182` links it into a new directory as `duke3d.grp` and starts the port there
  (`cwd=tmp`, line 204). "The working directory" here is the process's.
- The path: `main` (`G/game.c:8122`) prints the `Chocolate` line (8153) and calls
  `load_duke3d_groupfile` (8105-8120), which calls `findGRPToUse` (8065-8101). That scans `./`
  (`getGameDir()` is empty there: `-game_dir` is read by `checkcommandline`, 7172-7183, which `main`
  calls later, at 8184), prints the scanning line (8082) and takes the first entry that
  `dukeGRP_Match` (8053-8060) accepts; it returns without closing the directory. With none, `main`
  calls `Error(EXIT_SUCCESS, ...)` (8160-8164). `Error` (`G/global.c:411-436`) calls
  `plat_video_exit`, prints and calls `exit`.
- No window before that: the host's video is first started in `_platform_init`
  (`E/display.c:289-325`, which prints a line that starts `Video Driver` at 323), called at
  `G/game.c:8191`, after the GRP and after `version_select` (8187). `duke3d` links `sound_off`
  (`CMakeLists.txt:105`): no sound device is opened.
- The version: no value of build time reaches the code. `CHOCOLATE_DUKE_REV_X` and `_DOT_Y`
  (`G/duke3d.h:86-87`, 1 and 0) are xDuke's; `G/game.c:7836-7837` stores them too, and they stay.
- Beside the executable: the platform layer has no such call and the C library has none. SDL3
  3.4.22, which the build pins, has `SDL_GetBasePath`: the directory of the program, ending in a
  separator, kept by SDL until `SDL_Quit`, and it needs no `SDL_Init`.
- `tests/unit/test_start.py` of this issue, run on the binary of `97763d7`: exit 1,
  `AssertionError: 0` (the exit status of its first case).

**What the original does** (`RECON: GAME.C`; each line was read with the preprocessor lines above
it):

- `main` (`RECON: GAME.C:8112`) calls `copyprotect` (8124, under `#ifndef NOCOPYPROTECT`), writes
  its header into the text screen with `printstr` (8133-8174; the routine is 7559-7573), prints two
  newlines (8181) and calls `initgroupfile("duke3d.grp")` (8222, the `#else` of `#ifdef NAM`): the
  working directory alone, and the result is dropped. `checkcommandline` comes after (8238). The
  2003 release has the same order (`2003: GAME.C:7360-7406`).
- `initgroupfile` (`build/refs/recon-build/CACHE1D.C:374`, `KEN: SRC/CACHE1D.C:249`) prints nothing
  when the open fails.
- Without the GRP the original goes on: `Startup` (8290; the function is 7795) reaches `compilecons`
  (7772-7792) and `loadefs`. Where the CON file is not in the working directory `loadefs` prints
  `Missing external con file(s).` and a question and waits for a key (`RECON: GAMEDEF.C:8818-8826`);
  then it loses control where the open fails, as M3-26 describes (8836-8837). For a missing GRP the
  original has no stop and no message: the port has nothing of it to keep there, and it stops before
  `loadefs`, on the base too.
- So the search beside the executable changes nothing where the original finds its data, since the
  working directory comes first; the version line takes the place of a line of xDuke, which is no
  line of the original; status 2 and its message take the place of xDuke's message and status 0. The
  original's header on the text screen and its two newlines are M5's.

**The change**, 8 files, 3 of them new.

- `Platform/src/plat_version.h`, new: `extern const char plat_version[];`. The comment of the file:
  "The version of this build, written at build time by Platform/src/plat_version.cmake." The comment
  of the declaration: "What `git describe --tags --always --dirty` printed in the source tree at the
  last build that changed it, or "unknown" where git or the checkout is missing."
- `Platform/src/plat_version.cmake`, new, SPDX `GPL-2.0-or-later`. `cmake -DSRC=DIR -DOUT=FILE -P`
  runs `git describe --tags --always --dirty` in `SRC` with `execute_process` and `ERROR_QUIET`; a
  status other than 0 or an empty result gives `unknown`. It writes `OUT`: a comment line "Written
  by Platform/src/plat_version.cmake.", `#include <plat_version.h>`, an empty line and
  `const char plat_version[] = "VERSION";`. It writes only when the text differs from the file's, so
  that a build with the same version compiles nothing again. The text is put together with
  `string(CONCAT ...)`: `set` with two strings joins them with a `;`. Its head comment, after the
  SPDX line: "cmake -DSRC=DIR -DOUT=FILE -P plat_version.cmake: writes FILE, the C file that defines
  plat_version (plat_version.h), from `git describe --tags --always --dirty` run in DIR, or
  "unknown" when that fails. FILE is written only when its text changes: the same version rebuilds
  nothing."
- `CMakeLists.txt`: `${CMAKE_BINARY_DIR}/plat_version.c` is a source of `plat`. A target
  `plat_version_c`, with `BYPRODUCTS` that file, runs the script at every build with
  `-DSRC=${CMAKE_SOURCE_DIR}`, and `add_dependencies(plat plat_version_c)`. Its comment:
  "plat_version.c, from git describe at each build (Platform/src/plat_version.cmake)." The test
  `start` is added after the `set_tests_properties` of the unit tests that stand before
  `if(NOT CMAKE_CROSSCOMPILING)`, so that the cross build has it: `python3` with
  `tests/unit/test_start.py`, `${CMAKE_SOURCE_DIR}`, `$<TARGET_FILE:duke3d>` and
  `${CMAKE_CROSSCOMPILING_EMULATOR}` (empty on the host, Wine in the cross build), label `unit`. Its
  comment: "The port without a GRP, with one beside it and with one in the working directory; in a
  cross build through its emulator."
- `Platform/src/plat_path.h` includes `<plat_types.h>` and gains `struct plat_path_dir` (a
  `const char *dir` and a `b32 ok`) and
  `ATTR_MUST_USE struct plat_path_dir plat_path_program_dir(void);`. Its comment: "The directory of
  the running program, from the host (Platform/src/plat_host_sdl.c): a path that ends in a
  separator, valid until plat_video_exit. Not ok, and dir NULL, when the host cannot tell."
- `Platform/src/plat_host_sdl.c` defines it: the result zero-initialised, `dir` from
  `SDL_GetBasePath()`, `ok` when that is not NULL, with the comment "SDL keeps the text and needs no
  SDL_Init for it." The file includes `<plat_path.h>` and its head comment becomes "The host
  functions of plat_clock.h, plat_input.h, plat_path.h and plat_video.h, over SDL3." The function
  lives in the SDL file as the other host functions do: in `plat_path.c` it would make `plat`, which
  names no SDL, call SDL.
- `Game/src/game.c` includes `"plat_path.h"` and `"plat_version.h"` after `"plat_script.h"`. Line
  8153 becomes `printf("vibe-nukem-3d %s\n\n", plat_version);`. In the `findGRPToUse` of 8065-8101,
  after the loop over `./`: the comment "None there: then the directory of the program, which the
  original does not look in."; `plat_closedir(dir)`; `struct plat_path_dir program = {0};` and, on
  the next line, `program = plat_path_program_dir();` (AGENTS.md section 8: zero-initialise, then
  assign), and a return when it is not ok; the scanning line of 8082 again with that directory;
  `plat_opendir` and a return when it gives NULL; the first entry that `dukeGRP_Match` accepts, its
  length by `(i32)strlen`, written with `snprintf` into the 512 bytes of `groupfilefullpath` as the
  directory followed by the name; `plat_closedir`. Braces on every `if` and no `int`: `style.py`
  counts both in `game.c`. The `Error` of 8160-8164 becomes a call of `Error` with the status 2, the
  argument `baseDir` and the format
  `"No game data: no GRP file like '%s' could be opened in those directories.\n"`: the scanning
  lines before it name the directories.
- `tools/check/bincmp.sh`, added on 2026-12-27 after the first review. In `build_commit` (the `if`
  of lines 70-71) the `cmake --build` of a commit is started with `GIT_DIR="$tmp/no-repository"`
  before it, a path that does not exist; the condition is broken after its `||`, so that no line
  passes 100 columns. Above the `if`, the comment "The build finds no git repository, so that it
  holds the version "unknown" and not the id of its commit (Platform/src/plat_version.cmake): no two
  commits would compile to the same code." Without it the object of `plat_version.c` holds the id of
  its commit and `bincmp.sh` finds no two commits equal: no rename can show its proof (AGENTS.md
  section 5), and M11-03, M11-04 and M11-07 cannot pass their commands. The script of the version
  and its header keep every word: `unknown` is what the script writes where git finds no repository.
- `tests/unit/test_start.py`, new, SPDX `GPL-2.0-or-later`, modelled on
  `tests/unit/test_version_port.py`. Usage `test_start.py SOURCE DUKE3D [EMULATOR...]`. In a new
  directory under `TMPDIR`: a copy of the binary in `bin/` and an empty `cwd/`. The copy is started
  in `cwd/`, through the emulator when one is given, with SDL's dummy drivers, `DISPLAY` and
  `WAYLAND_DISPLAY` taken out of the environment, a pipe held open on standard input and a kill
  after 20 seconds. Standard output is read, `\r\n` as `\n`; standard error is printed and not
  judged, since Wine writes lines of its own there. Both go to files beside `cwd/`. The directory is
  removed at the end. It prints `start ok`. The three cases:
  - no GRP: exit 2; the first line of standard output is `vibe-nukem-3d ` and what
    `git describe --tags --always --dirty` prints in SOURCE, or `unknown` when that fails, and the
    second line is empty; one scanning line for `./`; a second one whose directory ends in `bin` (a
    separator after it left out); the refusal line; no line that starts `Video Driver`; `cwd/` is
    empty after;
  - a GRP of 17 bytes (`KenSilverman` and five zero bytes) in `bin/` alone: exit 2 and
    `Unknown game data: DIRduke3d.grp has SHA-1 SHA1.`, DIR being the directory of the second
    scanning line and SHA1 computed with `hashlib`;
  - besides that one, the 16-byte GRP in `cwd/`: exit 2, the line of unknown data with `duke3d.grp`
    alone and its own SHA-1, and one scanning line only.

The docstring of the test, after its first line "The port's start-up with and without a GRP
(M7-01)." and the usage line: "In a new directory under TMPDIR: a copy of DUKE3D in bin/ and an
empty working directory cwd/. The copy is started in cwd, through EMULATOR when it is given, with
SDL's dummy drivers, a pipe on standard input that is held open and never written to, and a kill
after 20 seconds. Its standard output is read:", then the three cases as a list: "no GRP: exit 2;
the first line is `vibe-nukem-3d VERSION`, VERSION being what `git describe --tags --always --dirty`
prints in SOURCE, or `unknown` when it fails, and the second is empty; one scanning line for `./`,
one for bin/ and the refusal; no video driver line; cwd stays empty;", "a GRP in bin/ alone: exit 2
and the line of unknown data with its path in bin/;", "a GRP in cwd/ and another in bin/: the one of
cwd/, and one scanning line.", and after them: "The GRPs hold no file: `KenSilverman`, four zero
bytes, and for the one of bin/ a fifth zero byte, so that their SHA-1 tell them apart. Prints
`start ok` and exits 0 when each case gives what it should; else an assertion fails." The function
that starts the port says of itself: "(exit status, lines of standard output) of command started in
cwd; -9 when killed. Standard error is printed, not returned: Wine writes its own lines there."
`git_version` says: "What the build should have taken from git in source, or `unknown`."
`program_dir` says: "The directory of the second scanning line, which the port took for its own."
(Both given here on 2026-12-27; they are the words of pull request 260.)

**Decided by the coordinator**, 2026-12-27; the owner may overturn each.

- `plat_path_program_dir` returns a struct with an `ok` field (AGENTS.md section 8: a function that
  can fail returns one when it fits in 16 bytes; `struct plat_ok` of `P/plat_video.h` is the tree's
  precedent). The drafting agent returned a pointer that may be NULL.
- The directory of `./` is closed before the second one is opened. The drafting agent stored the
  second into the same variable and left the first open. On the base the tree never closes it; this
  issue closes it on the path it adds, and the return with a GRP found stays as it is.
- The test holds the empty second line: the `printf` keeps the two newlines of the line it replaces,
  and with one newline the drafting agent's test still passed. Its docstring says "and the refusal"
  where the draft said "then the refusal": the test does not hold the order.
- The first line is `vibe-nukem-3d VERSION`: the project's name as M7-02 names its archives. When M5
  restores the original's header, that issue says where this line goes.
- `git describe --tags --always --dirty`: a tag without annotation counts, since the owner pushes
  the tags by hand; a tree with changes says `-dirty`; a tree with no tag gives the short commit id;
  a build outside a checkout says `unknown`. A version inside an archive made by `git archive` is
  not built here.
- The search beside the executable covers the GRP alone. The CON files, the config, demos and saved
  games stay in the working directory, where the original has them; M7-02's `README.txt` says where
  the files go.
- `plat_version.cmake` lies in `Platform/src/`, beside the header whose value it writes. The tree
  has no other CMake script and no directory for one.

- After the first review of pull request 260: `bincmp.sh` keeps the version out of its own builds,
  by a build that finds no repository. The build gets no switch that tells it its version, the
  script of the version and its header keep every word, and `bincmp.sh` compares every object as
  before.
- The head comment of `Platform/src/plat_path.h` stays: it speaks of `plat_path_fix`, and the new
  declaration has a comment of its own.

**Measured** by the coordinator on 2026-12-27, GCC 16.2.1, `LC_ALL=C`, `nice -n 19`, an empty
`TMPDIR` for each run, with other agents building and playing on the machine, on the change as a
commit of the coordinator's on `97763d7` (not pushed).

- The acceptance command on `97763d7`, in a tree already built: exit 8 in under a second, at its
  first `ctest`, with `No tests were found!!!`.
- On the change: exit 0 in 71 s from a clean tree and in 44 s on what that left, each with
  `100% tests passed out of 1` and `100% tests passed out of 50`; `git status` clean and `TMPDIR`
  empty after each. `build/plat_version.c` then holds the short id of the commit, which is what
  `git describe --tags --always --dirty` prints there: the repository has no tag.
- `ctest -L "retail|replay|own|unit|selfframes|exeframe" -j8`: exit 0 in 207 s, 185 of 185, one more
  than on the base.
- `style.py --check` and `baseline.py --check` against the base, `layers.py`
  (`no finding in 118 files`), `licences.py` (`no finding in 389 files`), `converge.py --check`,
  `tools/trace/status.py --check` and `tools/frame/status.py --check`: exit 0 each.
  `baseline.py --print`: `Game/src/game.c warnings 337` and `total long functions 123`.
- `python3 -B tools/check/covered.py` with the base and the change (no row of SKEPTIC.md for this
  kind; `G/game.c` is a file of `tools/check/simfiles.txt`): exit 1 in 300 s, 127 plays `identical`,
  and it lists 14 lines of `Game/src/game.c`: the 13 executable lines the change adds to
  `findGRPToUse` after its first loop, and the line of the call of `Error`. With the line of
  `program` cut in two (the correction of 2026-12-27) it lists 15, 14 of them in `findGRPToUse`: the
  author's run on `c000ea5`, exit 1 in 595 s, lines 8104-8108, 8110-8113, 8115-8118, 8121 and 8182.
  No play of the corpus is without a GRP in its working directory. The test `start` runs them, and
  the pull request names them as the changed lines no demo covers (AGENTS.md section 13).
- The cross build as SKEPTIC.md step 4 makes it. The test `start` alone under Wine, on the change:
  exit 0; there the second scanning line names a directory that starts with a drive letter and ends
  in `bin` and a backslash, and the GRP beside the program is named with that directory before it.
  The whole of it was run on the same change carried on `f3aa1d1`, before pull request 258 was
  merged (one line of `G/player.c`, two files under `tests/` and a count, none of which the change
  touches): build exit 0 in 50 s; `ctest -L "unit|retail|replay|own" -j8` with `DN3D_GAMEFILES` set:
  exit 0 in 216 s, 170 of 170.
- The drafting agent's runs that the coordinator did not repeat: after a new commit `cmake --build`
  links the programs again and `plat_version.c` holds the new id, and a second build links none; the
  script run with `SRC` outside any checkout, and with a `PATH` that has no `git`, writes `unknown`.

- The first review of pull request 260, on its head `8f7f68a`:
  `sh tools/check/bincmp.sh --self-test` exits 0 on the base, with 21 lines `self-test: ok`, and 1
  on the head, where the three cases that want 0 get 1 (`rename a static function`,
  `rename a global variable two files use`, `rename a function that another file calls`), each with
  `CMakeFiles/plat.dir/plat_version.c.o: differs`; `sh tools/check/bincmp.sh` given two commits that
  hold the tree of `8f7f68a` exits 1 with that line.
- The coordinator, 2026-12-27, on `8f7f68a` with the change of `bincmp.sh` and the two lines of
  `game.c` as a commit of its own (not pushed), `nice -n 19`, other agents building: the acceptance
  command exit 0 in 67 s, 1 of 1 and 50 of 50; `sh tools/check/bincmp.sh` given that commit and a
  second commit of the same tree (`git commit-tree`): exit 0 in 83 s, `bincmp: 384 objects equal`;
  `sh tools/check/bincmp.sh --self-test`: exit 0 in 1122 s, 21 lines `self-test: ok` and
  `self-test: passed`; `git status` clean and `TMPDIR` empty after each.

**Tested by the acceptance command.** Each row is one change made by the coordinator on the change,
then `cmake --build build -j8` and `ctest --test-dir build -R "^start$"`, then the file put back;
each build passed and each `ctest` exited 8 with the assertion named. A control before the first and
after the last passed. A break leaves the tree with changes, so the version ends in `-dirty` for the
build and for the test alike.

| Thing | The single change | What the test says |
|---|---|---|
| the version comes from `git describe` | `set(version v9)` after the `endif()` of the script | `AssertionError: vibe-nukem-3d v9` |
| `--dirty` | taken out of the script's command | the first line has no `-dirty` |
| `--always` | taken out of the script's command | `AssertionError: vibe-nukem-3d unknown` |
| the version line is the first | the `printf` of the version line taken out | the first line is the scanning line |
| the empty second line | one `\n` for two in that `printf` | the second line is the scanning line |
| status 2 | `Error(0, ...)` | `AssertionError: 0` |
| the refusal line | `opened` made `found` | the line is not among those printed |
| the search beside the executable | `result.ok = 0;` in `plat_path_program_dir` | one scanning line where two are wanted |
| the second scanning line | its `printf` taken out | one scanning line where two are wanted |
| the path of the GRP found there | `snprintf` without the directory | `AssertionError: -9`: the open fails, `initgroupfile` waits on `getchar` (`E/filesystem.c:81-85`) and the test kills it |
| the working directory first | `0 &&` before the `dukeGRP_Match` of the first loop | the third case finds the GRP of `bin/` |
| the directory is the program's | `result.dir = "./";` | the scanning line of `./` is printed twice |
| no window before the refusal | `_platform_init` called before `load_duke3d_groupfile` | a line `Video Driver: 'dummy'.` |

The second `ctest` of the command holds that the other tests of `unit` and `retail` pass as they
did. With the change of the row "the working directory first", `ctest -L "unit|retail" -j8` exits 8
with 7 of 50 failing: `start`, `version_port`, the three tests `trace_1.5/demoN`, `script_1.5` and
`script_1.5_tail` (the coordinator, on the change).

**Tested by `sh tools/check/bincmp.sh --self-test`**, which the review runs because the diff touches
the tool (SKEPTIC.md step 4): with `GIT_DIR="$tmp/no-repository"` taken off the build the three
cases named under "Measured" get 1 where they want 0, `self-test: FAILED`, exit 1. That is the head
`8f7f68a` as its review ran it; the coordinator did not run it again.

**Not tested by it:**

- The test with DUKE3D or EMULATOR missing: it ends on `FileNotFoundError`, exit 1, its directory
  removed. A `TERM` sent to the test while the port runs: its directory stays under `TMPDIR` (the
  first review, one run each). The last sentence of the docstring speaks of the three cases.
- `tools/check/gitenv_test.sh`, whose line 109 runs `bincmp.sh --self-test` once more: the
  coordinator ran it on its trial commit after the self-test: exit 0 in 1327 s, the four lines
  `ok baseline.py`, `ok bincmp.sh`, `ok fetch_refs.sh` and `ok fetch_refs.sh status`. The review
  runs it on the head (SKEPTIC.md step 4).
- The `plat_closedir` of the first directory: with it taken out the test passes. It is read in the
  diff.
- `--tags`: the repository has no tag, and only the owner pushes tags (M7-04).
- A build from a source archive, or on a machine with no `git`: the drafting agent ran the script
  alone for both.
- macOS: not run here. Windows: only under Wine, in the cross build.
- A `duke3d*.grp` beside the executable that is no GRP archive (`E/filesystem.c:97-103` prints its
  own error): no case makes one. A program directory that the host gives and that cannot be opened.
- The `findGRPToUse` under `PLATFORM_WIN32` (`G/game.c:7996-8050`): no build of the tree compiles
  it, the cross build included, and it stays as it is.

**Not here:**

- The original's header on the text screen and its two newlines (M5). `-game_dir`, which the tree
  reads after the search. The `getchar` waits of `E/filesystem.c` (83, 334, 390, 427, 452), which
  M3-10 lists. The directory that `findGRPToUse` leaves open where it finds a GRP in `./`.
- `CHOCOLATE_DUKE_REV_X` and `_DOT_Y` (M10). The choice among several `duke3d*.grp` (M3-10 leaves
  it). 1.4's CON files beside its EXE (M4-01): they are found from the working directory only.

**The proof** (non-simulation code: traces unchanged, plus a test of its own). The pull request
shows the acceptance command on its base, failing with `No tests were found!!!`, and on its head
with exit 0; `tools/trace/status.py --check` with exit 0; the lines the port prints in an empty
directory on its head; and the cross build's `ctest -L unit` under Wine with `start` passing, or
says that it could not run it. Since the first review it also shows
`sh tools/check/bincmp.sh --self-test` on its head, with exit 0 and `self-test: passed`.

**Started on the `master` that first holds this paragraph**, 2026-12-27; its files outside `docs/`
are those of `97763d7`.

**Seen by its second review** (pull request 260 on the head `c000ea5`, accepted and merged as
`0a2a4cf`), 2026-12-27: nothing against the change. The command by the coordinator on `master` at
`0a2a4cf`: exit 0 in 73 seconds, `100% tests passed out of 1`, `100% tests passed out of 50`, the
tree clean and `TMPDIR` empty after it; `build/plat_version.c` holds `"0a2a4cf"`.

- On the head: `sh tools/check/bincmp.sh --self-test` exit 0 in 1202 s with 21 `self-test: ok`, then
  `sh tools/check/gitenv_test.sh` exit 0 in 1274 s with its four `ok`; two commits of one tree,
  `bincmp: 384 objects equal` in 129 s; with the `GIT_DIR=` assignment taken off the build line,
  exit 1 with `plat_version.c.o: differs`, the two commit ids in `.rodata`. `covered.py`: exit 1 in
  324 s, the 15 lines given above. Neither tool test was run in `merged`. On `master` at `3e1ffc1`
  the coordinator ran `sh tools/check/bincmp.sh --self-test`: exit 0 in 930 s, 21 `self-test: ok`
  and `self-test: passed`; `gitenv_test.sh` was not run there.
- `bincmp.sh` now builds every commit with the version `unknown`: a change of
  `Platform/src/plat_version.cmake` that shows only inside a repository is not seen by it. It stays:
  the test `start` holds the version a build in a repository prints (the rows of `--dirty`,
  `--always` and `set(version v9)` above).
- The text named the 15 lines under its departures; this text gives both counts, so it is none. It
  said `build-clang` and `build-uchar` were not run on its head: they pass there, 179, 3 and 3 each
  (the review's runs).
- The head is older than M5-19: its cross build registers no test of `selfframes`, and
  `No tests were found!!!` there is no failure; `merged` has them, 176 of 176 under Wine. No open
  head is older than M5-19, so SKEPTIC.md gets no clause for it.

## M7-02 Packages

- Kind: non-simulation
- Depends: M2-10, M2-12
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/release/check_package.py --self-test && sh tools/release/package.sh build/dist && python3 tools/release/check_package.py build/dist/*'`
- Runs on: any

`tools/release/package.sh DIR` builds a release configuration and writes one archive:
`vibe-nukem-3d-VERSION-linux-x86_64.tar.gz`, `-macos-arm64.zip` or `-windows-x86_64.zip`. Inside:
the binary, `README.txt` (which game files are needed and where they go), the GPL v2 text, the
linking exception, `BUILDLIC.TXT`, SDL's licence, and the LGPL text once Nuked OPL3 is in the tree.
`README.txt` repeats Ken Silverman's condition: not sold, not put on physical media.

`tools/release/check_package.py ARCHIVE...` exits 1 when a listed file is missing, when the binary
needs a shared library outside the system's own (`ldd`, `otool -L`, `objdump -p`), or when any
member has a game data extension (GRP, CON, ART, MAP, DMO, RTS, VOC, MID, ANM, SAV).

Not built: an Intel macOS package, code signing, notarisation, installers.

## M7-03 Package workflow

- Kind: non-simulation
- Depends: M7-01, M7-02
- Traces: unchanged
- Acceptance: `sh tools/check/ci_green.sh package.yml`
- Runs on: any

`.github/workflows/package.yml`, hosted runners, on pull requests and on `workflow_call`. Per
system: job `package` builds and runs `package.sh` and `check_package.py`, then uploads the archive;
job `smoke` runs on a fresh runner with no checkout of the source and no compiler step: it
downloads the archive, unpacks it in an empty directory, runs the binary and expects status 2 and
the version line.

## M7-04 Release on tag

- Kind: non-simulation
- Depends: M7-03, M4-01
- Traces: unchanged
- Acceptance: `sh tools/release/verify.sh v0.0.0-rc1`
- Runs on: any

`.github/workflows/release.yml`, on tags `v*` only:

1. calls `package.yml`;
2. job `retail` on `[self-hosted, dn3d-data]`: preflight, download the Linux archive, unpack, and
   run `python3 tools/trace/port.py --binary PATH NAME` for the six shipped demos of 1.5 and 1.4
   (`port.py` gains `--binary`);
3. job `publish`, after both: create the release of that tag with the three archives and a
   `SHA256SUMS` file. A tag with a `-` in it is a pre-release. Only this job may write.

`tools/release/verify.sh TAG`: download the release with `gh`, check the sums, run
`check_package.py` on each archive, and check that the workflow run of that tag is green in every
job. `latest` means the newest release that is not a pre-release.

Ask the owner in the pull request to push `v0.0.0-rc1` on your branch head. Do not push it.
