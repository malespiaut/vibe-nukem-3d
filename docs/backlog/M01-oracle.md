# M1 Oracle and trace test

Exit test: `ctest --test-dir build -L retail --no-tests=error --output-on-failure && sh tools/oracle/regen.sh --check`
Trace gate: M1-10

The port plays the three shipped 1.5 demos (9,879 tics) with traces equal to committed traces of the
DOS EXE, and the oracle regenerates those committed traces from the EXE. Runs on the local runner.
After this milestone every later change can be proven; before it, nothing is refactored.

`tools/tracespike/` is the working prototype of everything below. Read it, move what is named, and
delete from it what you moved. Where an issue and the spike disagree, the issue decides. Where the
issue is silent and you had to choose, say what you chose in the pull request. Measurements behind
the numbers: `docs/evidence/README.md`, 1c. `.gitignore` already ignores `/build/`.

A new source file (C, CMake, Python, shell) carries the SPDX line of AGENTS.md section 12 in its
first two lines and keeps to 100 columns.

## M1-01 Trace format and library

- Kind: non-simulation
- Depends: M1-17
- Traces: unchanged
- Acceptance: `python3 -m unittest discover -s tools/trace -p 'test_*.py'`
- Runs on: any

Goal: one definition of the trace, used by the DOS side and checked against by the port.

- Move `tracelib.py`, `psfields.py`, `tracediff.py`, `dumpdiff.py` from `tools/tracespike/` to `tools/trace/`.
  Scripts left in the spike import them from the new place.
- Write `docs/trace-format.md`: the line (`TIC seed= pos= ang= ps= nspr= spr= sec= wal= hit=`,
  `TIC` being the tic number in decimal), the
  byte layout each CRC32 covers (player 911 bytes in 1.5 and 1.4, 1362 in 1.3D; sprite 44;
  sector 40; wall 32; `hittype` 71, live sprites only, script pointers as word indexes), and the
  mask table with the reason for each field (evidence 1c, "Fields that differ for a reason that is
  not a port bug", plus `T1`, `T2`, `T5` of `MUSICANDSFX`).
- `tools/trace/test_tracelib.py`: synthetic records only. In a loop over every byte offset of every
  record kind (player 911 and 1362, sprite 44, sector 40, wall 32, `hittype` 71): changing that
  byte alone changes the CRC column of its kind where the table below leaves the byte alone, and
  leaves the whole line equal where the table zeroes it. A wall has no mask. The clamped `yvel`
  and the script words are tested by their values instead. `tracediff.py` exits 0 on equal files, 1 with
  the first divergent tic otherwise, 1 on different lengths, 2 with a usage line when it is not
  given two files (none, one or three).
- The masks, as `tracelib.py` applies them. The reasons are in evidence 1c. The tests state these
  bytes and values themselves, never take them from the tables they test, and try each condition
  on both sides. A CRC32 written as a literal, computed once outside the test, is a stated value.

  | Record | Bytes | Changed when | To |
  |---|---|---|---|
  | player, 911 bytes (1.5, 1.4) | 616..619 `visibility`, 828..831 `scream_voice`, 894..897 `palette` | always | zero |
  | player, 1362 bytes (1.3D) | 616..619 `visibility` | always | zero |
  | sprite, 44 bytes | 19 `filler` | always | zero |
  | sprite | 23 `yoffset` | picnum (14..15) is 1405, `APLAYER` | zero |
  | sprite | 34..35 `yvel` | picnum is 1, `SECTOREFFECTOR`, and lotag (38..39) is 27 | -100 if below 0, 300 if above 199, else unchanged: -1 gives -100, 0 and 199 stay, 200 gives 300 |
  | sector, 40 bytes | 22..23, ceiling panning | bit 0 of ceilingstat (12..13) is set and ceilingpicnum (16..17) is 79, `CLOUDYSKIES` | zero |
  | `hittype`, 71 bytes | 15..16 `dispicnum` | always | zero |
  | `hittype` | 3..4 `ang` | `extra` (5..6) is below 0; not when it is 0 | zero |
  | `hittype` | 47..54 `T1`, `T2` and 63..66 `T5` | the sprite's picnum is 5, `MUSICANDSFX` | zero |
  | `hittype` | each 32-bit word at 47, 51, 55, 59, 63, 67 | its value v has `script <= v < script + 4 * words` | `0x80000000 \| (v - script) / 4` |

  A sprite is live when its statnum (26..27) is not 1024.
- Also tested: a file is a short trace only when it has lines and every line is 8 lowercase hex
  digits, so an empty file and a file that mixes both forms are full traces; a full trace equals
  its own short form; full against short with one changed tic names that tic.
- Also tested, on the full line: the tic is decimal at tic 10 and above; `nspr` is the number of
  live sprites; sprite 0 and sprite 4095 can be live; every CRC column and the seed are 8
  lowercase hex digits, also for a value below 0x10000000, and so is a short line; a script word is
  converted at `script + 4 * words - 1` and not at `script + 4 * words`.
- Short form, for the replays: one line per tic, line 1 for tic 0, holding the CRC32 of the full
  line's text without its newline as 8 lowercase hex digits. A file is a short trace when every
  line is that. A full trace is about 130 bytes per tic, a short one 9. `tracediff.py` compares a
  full trace with a short one and then names the tic only.
- `T1`, `T2`, `T5` are the CON names of `temp_data[0]`, `[1]`, `[4]`; write both.

Not here: any change to what is masked. The table is copied, not revised.

## M1-02 Boot floppy recipe

- Kind: non-simulation
- Depends: none
- Traces: unchanged
- Acceptance: `sh tools/oracle/mkboot.sh build/boot.img && sh tools/oracle/mkboot.sh --check build/boot.img`
- Runs on: any

Goal: the DOS boot floppy is built by a script, since nothing of it may be committed.

- `tools/oracle/mkboot.sh OUT`: download the FreeDOS 1.3 Floppy Edition (its 1.44 MB image,
  `144m/x86BOOT.img`) and the `himemx`, `udvd2` and `shsucdx` packages from
  `https://www.ibiblio.org/pub/micro/pc-stuff/freedos/files`. Pin the sha256 of each archive in the
  script; refuse a mismatch. Assemble with `mtools`. Never execute a downloaded file.
- `FDCONFIG.SYS`, six lines, each ending in CRLF, 152 bytes: `LASTDRIVE=Z`, `BUFFERS=50`,
  `FILES=40`, `DEVICE=\HIMEMX.EXE`, `DEVICE=\UDVD2.SYS /D:CDROM1`,
  `SHELL=\FREEDOS\BIN\COMMAND.COM \FREEDOS\BIN /E:1024 /P=\FDAUTO.BAT`. With its disc attached
  the 1.4 EXE dies on `BUFFERS=20` and 30, the 1.5 EXE on 40 and 60; 50 starts both, and 1.3D
  (evidence 1e). This issue was merged with 40; M1-03 found that out and corrected the script.
- `FDAUTO.BAT`, five lines, each ending in CRLF, 63 bytes: `@echo off`,
  `\SHSUCDX.COM /D:CDROM1`, `C:`, `cd \DUKE3D`, `DUKE3D.EXE`.
- `--check IMG`: the image is 1474560 bytes and six files on it have the sha256 below. The script
  states the six values. It does not take the two texts' values from the code that writes them:
  then a wrong text would pass its own check.

  | File | sha256 |
  |---|---|
  | `KERNEL.SYS` | `f34a7483c575fcf2709d9a7d0bc3db81c6211c279530f9e1bf78576b9233924d` |
  | `HIMEMX.EXE` | `abd7a5f5cae2a3a34e577e20097076062dd9177bb754058b35d754537d32fbbd` |
  | `UDVD2.SYS` | `748a22d72e4245eb176ba6f6dd264a2ba571634d320fff19297791d5d1a57b5e` |
  | `SHSUCDX.COM` | `9db5ccd8cb731a731b953a5ca4b04537cbc2d772d392de4a7ea173080e6d6488` |
  | `FDCONFIG.SYS` | `ff8d9fcd25e6f9a188812cf67a638449a196b8e1d955ac79f86b7511b742cb10` |
  | `FDAUTO.BAT` | `35f7313ce37ea62478f481046de356731629b48213599ee567a4321e3d20b679` |

  The four programs are those of the image the evidence runs booted from, which is not in the
  tree.
- With any other arguments `mkboot.sh` prints a usage line and exits 2. A build that fails leaves
  no `OUT` behind.
- Downloads go to `build/`, never to the repository. Do not edit `.gitignore`.
- The image is not booted here; M1-03 boots it. Its bytes differ from build to build (`mtools`
  writes file times), so nothing pins the hash of the image itself.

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

- Tested by `selftest.sh`: the two traces are equal; tic 0 and tic 299 are the two lines above; a
  run leaves no file but its trace (no raw stream, no copy of the install, no ISO).

If the image of `mkboot.sh` does not boot the EXE, correct `mkboot.sh` in this pull request.

Not here: frame capture, menus, savegames. Those parts of the spike stay where they are until M5.

## M1-04 Reference traces of the shipped demos

- Kind: non-simulation
- Depends: M1-03
- Traces: unchanged
- Acceptance: `sh tools/oracle/regen.sh --check`
- Runs on: data

Goal: the DOS traces are in the repository, and one command proves they still come out of the EXE.

**Corpus.** `tests/corpus.txt` has one line per trace, five fields separated by one space:
`NAME VERSION DEMO MAP TICS`. `DEMO` is a file of the install, `MAP` the map it plays, `TICS` the
number of lines of the trace. Empty lines and lines that start with `#` are skipped. The file
holds the eleven lines of this table, in this order. The trace of a line is
`tests/traces/NAME.trace`, in the full form of `docs/trace-format.md`. Trace files are not game
data.

| Line of `tests/corpus.txt` | sha256 of its trace |
|---|---|
| `1.5/demo1 1.5 DEMO1.DMO E3L11 2706` | `3c0c455de2c12ad196d25e8ce80dcc9a55a5534304b074cb9ab7fb2532f8b738` |
| `1.5/demo2 1.5 DEMO2.DMO E4L11 3936` | `1ee26efbf1c887f99bc345b9d64f584728c844b8252f80a72ab039d5eac2bcd1` |
| `1.5/demo3 1.5 DEMO3.DMO E4L2 3237` | `cbcde47d8f921eea95aa0e12b4eae3b0b8f2a46a96cfde98782d92c9684682b3` |
| `1.4/demo1 1.4 DEMO1.DMO E3L11 3808` | `7988f3b5b078e795b680518901ac219eff2ef1189d79fa0fccccfaffb2570307` |
| `1.4/demo2 1.4 DEMO2.DMO E4L11 2162` | `24f3e53e3ba42203402a683dfa814fb1f9a43b2f62829a3a72e1f42f181aab83` |
| `1.4/demo3 1.4 DEMO3.DMO E4L2 1657` | `9021f20fd8210614324b01b1b8d61526ed970ea84753ec557b11099b28003558` |
| `1.4/demo1+grpcon 1.4 DEMO1.DMO E3L11 3808` | `77f02f784894385a279da1f0821b32cddfcb2048ba7f33a1bf5551c2a7932c6c` |
| `1.4/demo2+grpcon 1.4 DEMO2.DMO E4L11 2162` | `7fd0a97924f7897c5af78fb3f1852c3ab240b63df33baa55a0dfa915b58c8ec4` |
| `1.4/demo3+grpcon 1.4 DEMO3.DMO E4L2 1657` | `e695fd7f1b62712dfacb269146d433e20f82068e834b8bd0ff5fcf26ed48e53e` |
| `1.3d/demo1 1.3d DEMO1.DMO E2L8 7031` | `97d5a22d5e669ba191912e52512e1649a506552e1de1579f978cacfdbfdd000b` |
| `1.3d/demo2 1.3d DEMO2.DMO E3L3 11269` | `37c3f6eef79401fa4ad9410a6ac64d5464f00c5809098b6b5403f3e494039f51` |

The coordinator made these traces with the oracle of M1-03 on 2026-12-05; `1.4/demo3` and the two
1.3D lines were made twice, with equal results. A trace of yours with another hash is not
committed: stop and report the line and the hash you get in two runs.

**The GRP's own CON files.** The 1.4 install has the 1.5 `USER.CON` beside the EXE, and a
`GAME.CON` that is the 1.5 file plus one empty line. The EXE reads those before the GRP's, and
the GRP holds older ones (evidence 1e). A line
whose name ends with `+grpcon` plays with the GRP's own. `tools/oracle/dostrace.py` gains the
option `--grpcon`: in its copy of the install, `GAME.CON` and `USER.CON` are replaced by the
files of those names inside the copy's `DUKE3D.GRP`, which `grp_file()` reads. In the 1.4 GRP
they are 151133 and 45449 bytes, sha1 `a19ce539c9db82f5a9107a6a5a204f5fc8629789` and
`b0c41c202ac86c5a418feb318471a4c900727a7e`. `DEFS.CON` is the same file in both places and
stays. Each `+grpcon` trace differs from the trace without it at tic 0, in the `hit` column.

**`tools/oracle/regen.sh [--check] [--only PREFIX]`.**

- For each line of the corpus it runs `python3 tools/oracle/dostrace.py --version VERSION --map
  MAP.MAP --demo DEMO --tics TICS --timeout 1800`, with `--grpcon` for a `+grpcon` name, at most
  four at a time: seven at once missed boot timeouts.
- The boot floppy is `build/boot.img`, made with `mkboot.sh` when it is missing and checked with
  `mkboot.sh --check` in every run, as `selftest.sh` does.
- Without `--check` each trace is written to `tests/traces/NAME.trace` and `NAME: written` is
  printed, once every run has succeeded: a run that fails leaves `tests/` as it was.
- With `--check` nothing under `tests/` is written. Each new trace goes to a temporary directory
  and is compared by `python3 tools/trace/tracediff.py COMMITTED NEW`. For each line of the
  corpus, in the corpus's order, the script prints `NAME: ` and the first line `tracediff.py`
  printed (`identical: 2706 tics`, `first divergence at tic 5: seed differ`), or
  `NAME: no committed trace`. Exit 1 when a line is not `identical`.
- `--only PREFIX` keeps the lines of the corpus whose name starts with `PREFIX`. When none is
  left, exit 2.
- Exit 2 with one line on stderr: an unknown option, `--only` without its `PREFIX`,
  `DN3D_GAMEFILES` not set, a line of the corpus that has not five fields (whether `--only`
  keeps it or not), a `dostrace.py` that fails (the last line of its stderr is the message).
  The script waits for its runs in the order it started them, and learns that one failed when
  it waits for that one. From then on no run is started, the others are stopped, and no
  `NAME:` line is printed. Until then the older runs go on and new ones may start: POSIX `sh`
  cannot wait for whichever run ends first.
- The lines `mkboot.sh` prints come first, on stdout. A boot floppy that fails
  `mkboot.sh --check` ends the script before any run, with the status of `mkboot.sh`.
- The temporary directory is removed when the script ends, whatever its exit status, and no
  emulator is left running. A signal stops the other runs at once and ends the script with
  exit 1 when the run it is waiting for has ended; that can take minutes.
- Measured: the whole corpus takes 14 minutes with four emulators.
- Measured: one emulator does about 20 tics a second, 90 seconds for the 1657 tics of
  `1.4/demo3` and 180 for the 3237 of `1.5/demo3`. The corpus has 43433 tics.

**Checked.** A break is judged with `sh tools/oracle/regen.sh --check --only 1.4/demo3`, which
runs two lines of the corpus in about 90 seconds, instead of the whole acceptance command
(`SKEPTIC.md`, row 10):

- one line changed in `tests/traces/1.4/demo3.trace` makes it exit 1 and print
  `1.4/demo3: first divergence at tic N` with that line's tic;
- `tests/traces/1.4/demo3+grpcon.trace` removed makes it exit 1 and print
  `1.4/demo3+grpcon: no committed trace`;
- a `dostrace.py` that ignores `--grpcon` makes it exit 1 and print
  `1.4/demo3+grpcon: first divergence at tic 0: hit differ`.

Checked once, by hand: `sha256sum` of the eleven committed traces gives the values of the table,
and `tests/corpus.txt` holds its eleven lines.

Not here: replays on other maps (M1-12), the port's trace (M1-06), shareware 1.3D (M9), a script
that stops at once on a failure or a signal. Its review found three ends of the script that are
wrong: M1-25.

## M1-05 CMake build of the tree as it stands

- Kind: non-simulation
- Depends: none
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j && exe=$PWD/build/duke3d && cd "$(mktemp -d)" && SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy timeout 20 "$exe" </dev/null 2>&1 | grep -q "GRP file"'`
- Runs on: any

Goal: one build command on Linux, with no change to any file under `Engine/` or `Game/`.

- Root `CMakeLists.txt`, target `duke3d`. The file list is that of
  `tools/tracespike/build-port.sh` without `dn3dtrace.c`, which only the spike's patch adds. The
  stub `SDL_mixer.h` stays in `tools/tracespike/mixstub` and is used from there; M2-09 removes it.
- Flags, all of them: `-std=gnu17 -O2 -w -fwrapv -fno-strict-aliasing
  -fno-aggressive-loop-optimizations -fcommon -no-pie -fpermissive -DPLATFORM_UNIX`, and
  `premap.c` at `-O0` as `Game/src/Makefile.am` has it. Not counted: what CMake adds by itself
  (`-I`, `-MD` and its companions, `-Wl,--dependency-file`) and what `pkg-config --cflags sdl`
  gives. `-no-pie` is a link option; on a compile line it changes nothing and may be there.
  - `-no-pie`: CON code keeps pointers in 32-bit slots. `-fpermissive`: HEAD has 143 errors under
    GCC 14 (evidence 1a, 64-bit). M3-09 removes `-no-pie`, M2-02 removes `-fpermissive`.
  - `-fno-aggressive-loop-optimizations`: the build the evidence measured had it (1c), and the tree
    indexes past arrays.
  - `-fcommon`: the tree defines some variables in two files.
  - `-w`: the warnings of original files are counted by M1-15 with its own compile.
- Link as the measured build did (`tools/tracespike/build-port.sh`, its last `gcc` line):
  - Four static libraries: `Game`, `audio`, `midi`, `Engine`. `USRHOOKS_GetMem` and
    `USRHOOKS_FreeMem` are defined in `usrhooks.c` and in `sounds.c`, `syncstate` in
    `dummy_multi.c` and in `mmulti.c`; only archives keep the link from failing on them.
  - Link options `-no-pie -Wl,-u,main`. Libraries in the order `Game audio midi Engine Game`, then
    SDL and `m`. Without `-Wl,-u,main` and with `Game` once the program is the same byte for
    byte under GCC 16.2; the issue keeps the measured line.
  - CMake wants a source for the executable: one empty file that the build writes into the build
    directory. It is the only file compiled beyond the list.
- The acceptance command also starts the program in an empty directory: with no game data it names
  the GRP file it looked for and ends. It cannot see a flag: the reviewer reads the compile and
  link lines of `cmake --build build --verbose`.
- System SDL 1.2 through `pkg-config sdl`. This is the tree's existing dependency, not a new one,
  and M2 replaces it with SDL3.
- Leave the autotools, Visual Studio and Xcode files alone; M2 deletes them.

## M1-06 Port writes the trace

- Kind: non-simulation
- Depends: M1-01, M1-04, M1-05
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L unit --output-on-failure && python3 tools/trace/port.py 1.5/demo1 --equal-tics 1 --columns seed,pos,ang,ps,nspr,spr,sec,wal --seed-tics 2232'`
- Runs on: data

Goal: the port writes the same trace line as the oracle at every entry of `domovethings()`.

- `Game/src/trace.c`, `trace.h`: new files, new-code rules. One call added at the top of
  `domovethings()` in `Game/src/game.c`. With `DN3D_TRACE=FILE` in the environment, and while a
  demo plays (`ud.recstat` is 2), each call appends one line in the full form of
  `docs/trace-format.md` to `FILE` and flushes it. Without the variable the call does nothing.
- The project's types arrive with M2-01. Until then the new C files use the `<stdint.h>` names.
  When `tools/check/style.py` is in the tree (M11-01), each new C file gets a row in
  `tools/check/style-allow.txt` for the rule `type`, with its count and the reason `M2-01`.
  `baseline.py --check` measures the new files from 0: no warning, no function over 70 lines.
  `assert` and `countof` arrive with M2-01 as well, and there is no platform layer yet: until
  then the new files have compile-time checks only, a macro of their own for the length of an
  array, and call libc directly.
- `CMakeLists.txt` compiles the new C files with the flags of AGENTS.md section 6 for new
  files, and with `-fcommon`, since the original headers define variables. The directories of
  those headers are system include directories for the new files, so that a warning of an
  original header does not stop their build (until M2-02). `enable_testing()` and the unit
  test are added there.
- Serialise into the DOS layouts of `docs/trace-format.md` field by field (`tools/trace/psfields.py`
  has every offset of the 911-byte player record), apply the masks, CRC32 with the zlib polynomial.
  Never hash a host struct.
- `tools/tracespike/port-trace.patch` has a hook at the same place that writes raw bytes. It
  shows where each array lives in this tree and which fields are wider here than in DOS. Take
  from it what the trace needs. Its frame, palette and menu parts stay in the spike, and its
  changes to other files are the fixes of M1-07 to M1-09 and of M5: none of them is made here.
- `tests/unit/test_trace.c`, CTest label `unit`. Tested: a player record with known values
  serialises to the expected bytes at `zoom` 0, `posx` 532, `posz` 540, `horiz` 544, `ang` 644,
  `cursectnum` 650, `ammo_amount` 658 (12 values of 2 bytes), `frag` 684, `gotweapon` 881 (12
  bytes) and `return_to_center` 910; a change of `visibility` (616), `scream_voice` (828) or
  `palette` (894) leaves the `ps` column equal; a change of `posx` does not.
- `tools/trace/port.py NAME [--equal-tics N] [--columns LIST] [--seed-tics N]`, for the 1.5 lines of
  `tests/corpus.txt`: run `build/duke3d` with `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy` and
  `DN3D_TRACE` in a temporary directory that holds links to the GRP and to the demo file of the
  1.5 install under `$DN3D_GAMEFILES`, and a copy of `tools/oracle/duke3d.cfg`. Stop the port when
  its trace has `TICS` lines, or after 600 seconds, and remove the directory. Compare the first
  `TICS` lines with `tests/traces/NAME.trace`; a tic the port did not reach differs. The port
  does not end with the demo: it plays the next one and its tic number runs on, so the lines
  after the first `TICS` are of no use.
- Without options: exit 0 when every tic is equal, else exit 1 with the line `tracediff.py`
  prints for the first divergence. `--equal-tics N`: exit 0 when tics 0 to N-1 are equal.
  `--columns LIST` makes `--equal-tics` compare only the columns it names, separated by commas,
  of `seed pos ang ps nspr spr sec wal hit`. `--seed-tics N`: exit 0 when the `seed` column of
  tics 0 to N-1 is equal. With `--equal-tics` and `--seed-tics`, both must hold. Exit 2 with
  one line on stderr: a name that is no line of the corpus, a line of another version (until M4
  and M8), a name in `LIST` that is no column, `--columns` without `--equal-tics`,
  `DN3D_GAMEFILES` not set, `build/duke3d` missing.
- The numbers, measured on 2026-12-06 with the spike's hook alone on this tree, for
  `1.5/demo1`: each column first differs at tic `hit` 0, `spr` 1, `wal` 2230, `seed` 2232, `sec`
  2233, `nspr` 2247, `ps` 2313, `pos` 2391; `ang` never does. `spr` is the demo cameras
  (M1-07). `hit` holds addresses into the compiled script, and the tree compiles it two words
  shorter than the EXE (M1-24): that is why the acceptance command leaves `hit` out.
- Checked on this tree: `port.py 1.5/demo1 --equal-tics 1` exits 1 and prints
  `first divergence at tic 0: hit differ`; with the `--columns` of the acceptance command,
  `--equal-tics 2` exits 1; `--seed-tics 2233` exits 1; `port.py 1.5/demo1` with no option
  exits 1.

If another column than `hit` differs at tic 0, stop and report it. Do not add a mask.

Choices of its author, seen in the review. The new C files are also compiled with `-O2` and the
definitions SDL asks for. The file is opened at the first call, whatever `ud.recstat` is, and
is appended to. The game ends with one line on stderr when the file cannot be opened or
written. `ps` covers `ud.multimode` players. `port.py` also stops waiting when the port exits.
The review found two ends of `port.py` that are wrong: M1-26.

## M1-07 Restore the demo cameras

- Kind: fix
- Depends: M1-24, M1-17
- Traces: may change: sector effector 27 turns again, so sprite fields differ from tic 1
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && python3 tools/trace/port.py 1.5/demo1 --equal-tics 1816'`
- Runs on: data

`G/actors.c:6730` has the condition of the camera code replaced by `0`; the two lines above it
and the end of that line are comments of the port about it (`FIX_00013`). The three lines become
the one line of 2003: `ACTORS.C:6709`, RECON: `ACTORS.C:6837`, without those comments: after the
change they describe nothing. Nothing else of the file changes. Show first that
`port.py 1.5/demo1 --equal-tics 2` fails, with `first divergence at tic 1: spr differ`. After the
change tics 0 to 1815 of DEMO1 are equal; tic 1816 is where the next issue starts. Measured on
2026-12-06 in a scratch copy with M1-24 in: `first divergence at tic 1816: spr differ`.

`tools/check/converge.json` changes too. Measured with the condition restored:
`python3 tools/check/converge.py --check` exits 1 and prints
`Game/src/actors.c: 26 not allowed, committed 27`. Commit the count with
`python3 tools/check/converge.py --count` (AGENTS.md, section 5); `--check` then exits 0.

## M1-08 Give FindDistance2D its early returns

- Kind: fix
- Depends: M1-07
- Traces: may change: a sprite's `xvel` at DEMO1 tic 1816 becomes 273 as on DOS
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && python3 tools/trace/port.py 1.5/demo1 && python3 tools/trace/port.py 1.5/demo2 --equal-tics 1075'`
- Runs on: data

`G/global.c:456`, `FindDistance2D`: the original MACT routine, EXE 1.5 0xa41b0 to 0xa420a,
returns early when a component is zero. Read there on 2026-12-06: after both absolute values it
tests `iy` at 0xa41c9 and, when it is zero, returns `ix` (0xa41cd to 0xa41d2); then it tests `ix`
at 0xa41d3 and, when it is zero, jumps at 0xa41d5 to the exit at 0xa4207 with `iy` as the
result. The rest computes what `G/global.c:463` to `472` compute. MACT has no source: the
reconstruction has its headers and `MACT386.LIB` only (RECON: `MACT/`), so the routine is read in
the EXE. Put the disassembly of the whole routine in the pull request and write the two returns
from it, in that order, with a comment citing the addresses.

`FindDistance3D`, EXE 1.5 0xa420c to 0xa4262, has no early return and computes what
`G/global.c:475` to `500` compute: it does not change. Put its disassembly in the pull request
too and say what you read. If your reading of either routine differs from these two paragraphs,
stop and report it.

Before the change, with M1-07 in, the first differing tic of each column, as the author and the
review of M1-07 both measured it (`ang` of `1.5/demo1` never differs):

| Line | seed | pos | ang | ps | nspr | spr | sec | wal | hit |
|---|---|---|---|---|---|---|---|---|---|
| `1.5/demo1` | 2232 | 2391 | | 2313 | 2247 | 1816 | 2233 | 2230 | 1817 |
| `1.5/demo2` | 2230 | 2255 | 2444 | 2254 | 2234 | 1075 | 2233 | 2230 | 1905 |
| `1.5/demo3` | 1574 | 1779 | 1799 | 1644 | 1590 | 842 | 1610 | 1608 | 842 |

Measured on 2026-12-06 in a scratch copy with
the two early returns: `1.5/demo1` is identical, `1.5/demo2` gives
`first divergence at tic 1075: spr differ`. In that copy `python3 tools/check/converge.py --check`
exits 0: the counts hold. If yours counts a hunk more, the hunk goes on
`tools/check/allowlist/global.c.txt` with the reason `bug` and the EXE address.

Seen by its review: after the change `1.5/demo3` is identical too, and `1.5/demo2` differs in
`spr` alone. The acceptance command shows the first return only: with the second one taken out,
`1.5/demo1` and `1.5/demo2` stay as the command wants them and `1.5/demo3` first differs at tic
842 again. The value 273 of the header cannot be read from a trace, which holds checksums; the
routine of the EXE returns 273 for (273, 0) where the tree returned 263.

## M1-09 Reproduce the unset local of movestandables

- Kind: fix
- Depends: M1-08
- Traces: may change: a SIDEBOLT sprite's translucency bit at DEMO2 tic 1075
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && for d in demo1 demo2 demo3; do python3 tools/trace/port.py 1.5/$d || exit 1; done'`
- Runs on: data

The original reads the local `l` without writing it first: 2003: `ACTORS.C:2170`, RECON:
`ACTORS.C:2281`, in the SIDEBOLT1 case, is `if(l&1) s->cstat ^= 2;`, and that case writes no `l`.
The BOLT1 case has the same line at 2215 (RECON: 2326), after `l = global_random&7;` at 2212 (RECON:
2323). What `l` holds there is in no source: it is read in the EXE. In the 1.5 EXE `l` is `[esp+8]`
of `movestandables`, and 0x2c598 reads its low byte; on entry that stack slot holds what
`moveeffectors` left there at 0x38baf. The tree forces `l=0` at `G/actors.c:1519`.

Read in the 1.5 EXE on 2026-12-06:

- Every other use of `l` in the function is that same slot. The tripbomb code writes it at 0x2b71b
  and 0x2b7c6 (2003: `ACTORS.C:1794` and `1808`, RECON: `ACTORS.C:1889` and `1903`, `l = s->ang;`),
  BOLT1 at 0x2c6b9. So a tripbomb or a BOLT1 moved earlier in the same call leaves its value for a
  later SIDEBOLT1, in the EXE as in C with one variable: only the value on entry needs code.
- `moveeffectors` is called at 0x25356 and `movestandables` at 0x2535b, the next instruction:
  nothing runs between them. Both save six registers; the first takes 0x58 bytes for its
  locals (0x332f6), the second 0x24 (0x2acc6). So `[esp+0x3c]` of the first is the address of
  `[esp+8]` of the second.
- `[esp+0x3c]` is the index of the last loop of `moveeffectors`, and every write of it in that
  loop is at 0x38baf: first the head of the list, loaded as a word at 0x38b2b, then the next
  sprite of the list, a word again (0x38ba2 to 0x38baf). The loop ends when that word is
  negative (0x38bb7, 0x38bba); a list ends with -1 (KEN: `ENGINE.C:4278` for an empty one). So
  on entry of `movestandables` the low word of `l` is 0xFFFF. Its high word is 0 when the loop
  ran at least once, else whatever the high word of `eax` was at 0x38b2b.
- 0x2c598 reads one byte, so SIDEBOLT1 finds bit 0 set whenever no tripbomb and no BOLT1 wrote
  `l` earlier in the call, whatever the high word is.

Before the change, with M1-08 in: `1.5/demo1` and `1.5/demo3` are identical, and `1.5/demo2`
differs in the `spr` column alone, first at tic 1075 (measured by the author and the review of
M1-08).

Write the value as explicit, named code with a comment citing 0x38baf and 0x2c598: `l` starts at
-1 on entry for 1.5. That is the low word the EXE has; the comment says that nothing reads more
than the low byte before a write. Do not rely on an uninitialised variable. Read the addresses
above yourself first, with the disassembly in the pull request; if your reading differs, stop
and report it. 1.3D has another
frame (`sub esp,0x34`) and is not part of this issue. Measured on 2026-12-06 in a scratch copy
with `l` starting at -1: the three 1.5 demos are identical, 2706, 3936 and 3237 tics. In that
copy `python3 tools/check/converge.py --check` exits 0: the counts hold, since the line was a
hunk before. If yours counts a hunk more, the hunk goes on `tools/check/allowlist/actors.c.txt`
with the reason `bug` and both addresses.

Seen by its review: the value is a named constant, which counts one hunk more, on the
allowlist. Only bit 0 of `l` is ever read before a write, so no trace tells -1 from what the
EXE holds. That nothing writes the slot between the `ret` at 0x38bc9 and 0x2acc0, an interrupt
on DOS for one, rests on the reference traces and on no disassembly. The older comment at
`G/actors.c:2194` still says "with l = 0": M3-14 removes it.

## M1-10 Trace test in CTest and on the runner

- Kind: non-simulation
- Depends: M1-11, M1-25
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L retail --no-tests=error --output-on-failure'`
- Runs on: data

Goal: the gate. From here on a pull request is checked by one command.

- `ctest` exits 0 when no test has the label (`No tests were found!!!`): without
  `--no-tests=error` the acceptance command passes on the tree before the change. With it the
  command exits 8 there.

- CMake adds one test per 1.5 line of `tests/corpus.txt`, named `trace_NAME` with the name as the
  corpus has it (`trace_1.5/demo1`: CTest takes the slash), label `retail`, each running
  `tools/trace/port.py NAME`.
- A test plays the port of its own build directory. `port.py` plays `build/duke3d` whatever
  directory CMake configured, so `ctest --test-dir build-clang` (M3) would judge the wrong
  program: `port.py` gains the option `--exe PATH`, default `build/duke3d`, and CMake passes
  `$<TARGET_FILE:duke3d>`. Checked: a case of `tools/trace/test_port.py` where `--exe` names a
  stand-in elsewhere and the tree has no `build/duke3d`; and, configured in a second directory,
  `ctest --test-dir DIR --show-only=json-v1` names that directory's `duke3d` in the command of
  each `retail` test.
- With `DN3D_GAMEFILES` unset the tests fail with a message (`port.py` exits 2 with
  `port.py: DN3D_GAMEFILES is not set`). They never skip.
- Checked: with `DN3D_GAMEFILES` unset `ctest -L retail` fails; with one line of a committed 1.5
  trace changed it fails and names that tic.
- `.github/workflows/retail.yml` on `[self-hosted, dn3d-data]`: push to `master` and
  `workflow_dispatch` only, no `pull_request` trigger, actions pinned by commit as in
  `oracle-preflight.yml`. Steps: preflight, build, `ctest -L unit`, `ctest -L retail`, each
  `ctest` with `--no-tests=error`.
- `.github/workflows/oracle.yml`, same runner: weekly and `workflow_dispatch`. Steps: preflight,
  `mkboot.sh build/boot.img` (the file `regen.py` reads), `regen.sh --check`. A cancelled job
  sends the script more than one signal; since M1-25 it then leaves no copy of a game file and
  no emulator. The weekly time and the time limit of each job are the author's choice.
- CMake adds the test `regen_test`, label `unit`, which runs `sh tools/oracle/regen_test.sh`
  (M1-25), and the test `trace_tools`, label `unit`, which runs
  `python3 -m unittest discover -s tools/trace -p 'test_*.py'`: the gate rests on `port.py` and
  `tracediff.py`. Measured on 2026-12-06: the second takes about 4 seconds.
- The tree builds with SDL 1.2 until M2 (`pkg_check_modules(SDL12 REQUIRED sdl)` in
  `CMakeLists.txt`). Since M1-11 `port.py` plays a demo untimed: the three `retail` tests take
  about half a minute together.
- No log or artefact of either workflow may hold a raw dump or a frame. Neither workflow has a
  cache or an upload step: `build/refs/` (M1-17) holds CON, MAP and EXE files of the reference
  repositories, and `build/` holds whatever a test leaves.
- The runner image (`tools/ci-runner/Containerfile`) has no SDL 1.2 development package; add
  `libsdl1.2-dev`. Seen on 2026-12-06 in the image's base, Ubuntu 24.04: version 1.2.68-2 of
  sdl12-compat, the SDL 1.2 interface over SDL2. The runner runs a private copy of the image
  (`tools/ci-runner/README.md`), so the owner must run `tools/ci-runner/install.sh` again before
  `retail.yml` can pass: ask in the pull request. Until then its build step fails on each push
  to `master`. Seen on 2026-12-06 in that base: `/usr/bin/ps`, which `regen_test.sh` calls,
  is there, and the packages of the Containerfile with `libsdl1.2-dev` bring SDL2 2.30.0.

Seen by its review, left as it is:

- The steps of both workflows pass by hand in fresh worktrees, `preflight.sh` apart, which
  reports this machine's game files as writable; `regen.sh --check` took 801 seconds.
- A corpus line added in a scratch copy gets its test at the next build.
- `--exe` with a file that cannot be executed gives a traceback and exit 1, and leaves
  nothing.
- CMake's filter drops a corpus name that holds `#` anywhere; `port.py` skips only a line
  that starts with one. The corpus has no such name.
- The module docstring of `tools/trace/test_port.py` still says "a stand-in for
  build/duke3d" (M1-12 corrects it).
- `retail.yml` starts on every push to `master`, rule and backlog commits included. After
  the merge its first run failed, as said above; `oracle-preflight` passed.

## M1-11 Untimed playback under test

- Kind: non-simulation
- Depends: M1-09
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && for d in demo1 demo2 demo3; do timeout 60 python3 tools/trace/port.py 1.5/$d || exit 1; done'`
- Runs on: data

Demo playback follows the wall clock: the 3936 tics of DEMO2 take 131 seconds, the start of the
port about 20 more, and the three 1.5 demos six and a half minutes together. Every author and
every review plays them several times.

- With `DN3D_UNTIMED=1` in the environment each call of `sampletimer` (`E/display.c:1853`) adds
  one tic to `totalclock` and does not read the host's clock. Without the variable nothing
  changes.
- One tic is `TICSPERFRAME`, 4 units of the clock: `TICRATE/g_iTicksPerFrame`, 120/26
  (`G/duke3d.h:190`, `G/game.c:83` and `84`). Engine code does not include the game's header:
  the 4 is a named constant beside `sampletimer`, with a comment that gives this derivation.
  M2 replaces it with its own clock, whose issue names `DN3D_UNTIMED`.
- The variable is read in `E/display.c` and nowhere under `Game/src`.
- `port.py` sets the variable for the port it starts and its docstring says so. A case of
  `tools/trace/test_port.py` shows that the stand-in gets it.
- Why one tic for each call is right: the playback loop is `G/game.c:8889`. It moves a tic
  while `totalclock` is at least `lockclock+TICSPERFRAME` (`G/game.c:8892`, `domovethings` at
  8909, which adds `TICSPERFRAME` to `lockclock` at `G/game.c:9564`), and it calls
  `sampletimer` once in each pass, through `getpackets` (`G/game.c:8980`, `G/game.c:467`),
  before `nextpage`. So a pass moves one tic and draws one frame. A second call of
  `getpackets`, at `G/game.c:8926`, is made only when `ud.multimode` is over 1; the three demos
  have one player.
- Measured on 2026-12-06 in a scratch copy of `9ffba9d` whose `sampletimer` adds 4 when the
  variable is set: the three demos identical, in 5, 11 and 7 seconds.
- Checked: when `port.py` does not set the variable the acceptance command exits 1: `timeout`
  ends `port.py` on DEMO1, which takes about 110 seconds. The pull request shows that run.

Seen by its review: the three traces are byte-equal on the tree before, and after with and
without the variable; with it the demos take 4, 11 and 6 seconds. The acceptance command does
not see the length of the tic: with 8, 3 or 1 in place of 4 the demos are identical inside the
timeout, and so they are when the host's clock is read as well. Only the value `1` of the
variable turns the mode on. The constant holds for the initial values of two console variables
(`G/cvar_defs.c:55` and `56`), which `port.py` does not change.

Seen later, while M2-04 was measured: with the variable a pass of the playback loop moves
three tics and draws one frame, not one tic: DEMO1 shows 901 frames in its 2706 tics. The
sentence above that counts one call of `sampletimer` in each pass is wrong; the traces do not
depend on it.

## M1-12 Replays of the shipped inputs on other maps

- Kind: non-simulation
- Depends: M1-10
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L "unit|retail" --no-tests=error --output-on-failure && sh tools/oracle/regen.sh --check --only 1.5/demo1@E1L1 && python3 tools/trace/port.py 1.5/demo1@E1L1'`
- Runs on: data

Goal: the corpus holds each 1.5 input stream on every map of the game, with its DOS trace.

The shipped demos execute about half of the simulation code. A demo names its map in its
header: `opendemoread` reads the volume from byte 5 of the file and the level from byte 6, each
counted from 0 (`RECON: GAME.C:8537` and `8538`), and `playback` enters that level
(`RECON: GAME.C:8687`). So each input stream is a test on every map. Evidence 1c did it once,
DEMO1 on E1L1.

**Corpus.**

- `tests/corpus.txt` gains 120 lines after its eleven, `1.5/demoN@ExLy 1.5 DEMON.DMO ExLy TICS`:
  demo 1, then 2, then 3, each on the 41 maps of the 1.5 GRP except its own (`E3L11`, `E4L11`,
  `E4L2`), in the order `E1L1` to `E1L8`, `E2L1` to `E2L11`, `E3L1` to `E3L11`, `E4L1` to
  `E4L11`. `TICS` is the demo's: 2706, 3936, 3237.
- A line whose name has an `@` is a replay. It plays a copy of `DEMO` whose byte 5 is the
  volume of `MAP` less 1 and whose byte 6 is its level less 1 (`E1L1`: 0 and 0). A tool makes
  the copy in its temporary directory and removes it with that directory. The copy is derived
  from a shipped demo: it is never stored and never shown.
- `playback` gives `domovethings` the whole stream (`RECON: GAME.C:8704`); a level that ends
  or a player who dies meanwhile only changes `gm` (`RECON: SECTOR.C:3022`, `PLAYER.C:3110`,
  `GAMEDEF.C:10059`). Measured on 2026-12-06 with the port of `64a91de`: each of the 120
  replays gives its `TICS` lines. Under DOS two were run, the two of the table below, and both
  give theirs. A DOS run that gives fewer is not shortened: stop and report the line.

**Tools.**

- `dostrace.py` gains `--replay`: in its copy of the install, the two bytes of the demo are set
  from `--map`. Without the option the demo is as installed.
- `regen.py` passes `--replay` for a replay and writes its trace in the short form of
  `docs/trace-format.md`: 9 bytes a tic, where the full form has about 130. The 120 traces hold
  395,160 tics: 3.6 MB, against 51 MB. The eleven stay in full form. `--check` is as before:
  `tracediff.py` takes either form, and against a short trace it names the tic alone.
- `port.py` plays a replay: the demo in its temporary directory is the copy, not a link, and
  the docstring says so. Without options it compares through `tracediff.py`. `--equal-tics`
  and `--seed-tics` compare columns, which a short trace has not: with either, a replay is a
  usage error, exit 2 with one line.
- CMake: the `retail` tests stay the three of M1-10. A replay gets no test here (M1-27 gives
  each one its own): `ctest --test-dir build -L retail -N` lists three tests.
- `.github/workflows/oracle.yml` (M1-10) runs the whole of `regen.sh --check`, which takes
  about 2 hours 20 minutes from here on: its job gets `timeout-minutes: 240`.
- The module docstring of `tools/trace/test_port.py` says "a stand-in for build/duke3d".
  Since M1-10 one case puts the stand-in elsewhere: the sentence is corrected.

**Traces.** Commit `tests/traces/1.5/demoN@ExLy.trace` for the 120 lines, made by
`sh tools/oracle/regen.sh --only 1.5/demoN@` for N from 1 to 3, which leaves the eleven alone.

| Line | Bytes | sha256 of its trace, short form |
|---|---|---|
| `1.5/demo1@E1L1` | 24354 | `f88de03354f853f3a95c8f93f554c02967590cc1a3e9c317ecb0024d3ce46134` |
| `1.5/demo2@E1L1` | 35424 | `d8eb58295ddcbd2f6308c6de7302560ebc820dff2195a23e0902b964ccb03020` |

The coordinator made these two under DOS on 2026-12-06, with the oracle of `64a91de` and a
wrapper that set the two bytes: 121 and 165 seconds, three emulators running. The port of
`64a91de` gives the same lines for both, tic for tic. A trace of yours with another hash is not
committed: stop and report the line and the hash you get in two runs.

**Time.** The 120 replays hold nine times the tics of the eleven, which take 14 minutes: about
two hours with four emulators, estimated, and 2 hours 20 minutes for the whole of
`regen.sh --check`. The acceptance command therefore checks one replay under DOS, in about
three minutes, and the whole is run by hand:

- the author makes the 120 traces once and says in the pull request how long it took;
- the review runs `sh tools/oracle/regen.sh --check --only 1.5/demo` once on `head`, in the
  background under `timeout 10800`, with no other emulator of its own: 123 lines, each
  `identical`. That is the second making of every trace; a line that is not identical is
  reported with both results.

**Tested.**

- `tools/trace/test_port.py`, case `test_replay`: the corpus of the test has a replay on `E2L3`
  with a committed trace in short form. The stand-in writes the trace's lines when the demo in
  its directory is a regular file, no link, whose bytes 5 and 6 are 1 and 2 and whose other
  bytes are the install's; else it exits at once. `port.py NAME` prints `identical: N tics`
  and exits 0; with `--equal-tics 1` it exits 2 and starts no stand-in.
- `tools/oracle/regen_test.sh`, case `replay`: a corpus of two lines, the second a replay, and
  a stand-in that keeps its arguments. Without `--check`: the second run got `--replay` and the
  first did not; the replay's file under `tests/traces/` is the short form of what its
  stand-in wrote, the other's is what its stand-in wrote. With `--check` after that: two
  `identical` lines, exit 0.
- `dostrace.py --replay` is tested on the data, by the acceptance command. Measured: without
  the two bytes set, `--map E1L1.MAP --demo DEMO1.DMO` differs from the trace of
  `1.5/demo1@E1L1` at tic 0 in every column. So a `dostrace.py` that ignores `--replay` makes
  `sh tools/oracle/regen.sh --check --only 1.5/demo1@E1L1` exit 1 and print
  `1.5/demo1@E1L1: first divergence at tic 0`. A break of it is judged with that command.
- The last command of the acceptance line prints `identical: 2706 tics`.

Settled from what its author raised (pull request 176):

- A replay whose MAP is not `ExLy` is a usage error of `port.py`, exit 2 with one line, and
  ends `dostrace.py --replay` with one line. The issue did not name the case.
- The stand-in of `regen_test.sh` keeps its arguments in the file it already wrote.
- The first making of `1.5/demo2@` failed on one line while `/tmp` was full. `regen.py`
  writes nothing when a run fails, so all 40 were made again. The `dostrace.py` that died
  left its emulator: `regen.py` does not signal a run it has already reaped, as its
  docstring says. Each emulator run holds about 700 MB under `TMPDIR`.
- `--replay` writes into the copy of the install, as `--grpcon` does. The copy keeps the
  mode bits of the game files, and each of them has the owner's write bit (measured here:
  285 files). The runner mounts them read-only, which changes no mode bit.

Not here: `tests/corpus-status.txt`, `status.py` and the tests of label `replay` (M1-27); the
replays of 1.4 and 1.3D (M4-02, M8-01). No divergence is fixed or masked here: the port equals
DOS on the two replays measured, and nothing is known of the other 118.

Seen by its review, left as it is (pull request 176):

- Played without the test filter, the port differs from DOS on 72 of the 120 replays
  (`1.5/demo2@E2L5` first at tic 1961, `1.5/demo3@E4L11` at 1069). M1-27 records each.
- `--seed-tics` with a replay ends with exit 2 and one line, as `--equal-tics` does, but no
  test reads it: with that half of the condition removed the tests pass.
- A map of the form `ExLy` that no byte can hold (`E0L1`) ends `port.py` and `dostrace.py`
  with a traceback and exit 1; the temporary directory is removed. `port.py` takes `ExLy`
  in capitals only, `dostrace.py --replay` in either case.
- The eight lines of 1.4 and 1.3D go through the changed tools too. The review made them
  again: identical. The whole corpus took 91 minutes with four emulators.
- `mutate.py` prints `killed` without the exit status of the command, so "exit 1" of a
  broken run is read from the line it passes on.

## M1-13 Coverage of changed lines

- Kind: non-simulation
- Depends: M1-27
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/check/covered.py --self-test && python3 tools/check/covered.py HEAD~1 HEAD'`
- Runs on: data

A refactor of simulation code must show that the corpus executes every line it changed.

**The port ends by itself.** `port.py` stops the port with `KILL` once the trace has its lines,
and a port that is killed writes no coverage data. Measured on 2026-12-06 in a scratch copy of
`de6afeb` built with `--coverage`: no `.gcda` file after the three demos; 37 when the port
leaves through `exit`.

- `Game/src/trace.c`: with `DN3D_TRACE_TICS=N` in the environment, N a decimal number above 0,
  `trace_tic` calls `exit(EXIT_SUCCESS)` once it has written N lines. Any other value is as no
  variable. The tic of the last line is then not simulated; no line of a trace shows its result.
- `port.py` sets `DN3D_TRACE_TICS` to the `TICS` of the line for every port it starts, and its
  docstring says so. It stops a port that does not end as it did before. A case of
  `tools/trace/test_port.py` shows that the stand-in gets the variable.
- Measured with that change: each of the three demos ends with exit status 0 and exactly its
  `TICS` lines, equal to the committed trace.

**The coverage build.**

- A CMake option `DN3D_COVERAGE`, off by default: everything is compiled and linked with
  `--coverage`, and with `-O0` where `CMakeLists.txt` says `-O2`. At `-O2` gcov counts fewer
  lines as executable (`G/actors.c`: 3690 against 3904); at `-O0` the totals of evidence 1c
  come out, as in the table below.
- Measured with `-O0` and `--coverage`: the traces of the three demos equal the committed ones,
  in 5, 12 and 7 seconds; six ports at once leave the same executed lines as one after the
  other.

**`tools/check/covered.py BASE HEAD`.**

- `tools/check/simfiles.txt`, one path a line: `Game/src/actors.c`, `player.c`, `sector.c`,
  `gamedef.c`, `premap.c`, `game.c`, `global.c`, `Engine/src/engine.c`, and
  `Engine/src/fixedPoint_math.h`, the one header for which gcov gives lines.
- Exit 2 with one line unless `HEAD` names the commit that is checked out and no file of
  `simfiles.txt` differs from it: the lines of the diff must be the lines that are built. Git
  is run as `tools/check/baseline.py` runs it, after `drop_git_variables`.
- It configures `build-cov` with `-DDN3D_COVERAGE=ON`, builds it, and deletes every `.gcda`
  file under it: the counts of an earlier run would add up.
- It plays the three shipped 1.5 demos and each replay that `tests/corpus-status.txt` calls
  `equal`, with `port.py NAME --exe build-cov/duke3d`, eight at a time. A line that is not
  `identical` there is exit 2 with its name: the coverage build must give the DOS trace.
- It runs `gcov` in a temporary directory, under `LC_ALL=C`, and reads the count of each line,
  not the summary: gcov's messages are translated (seen here: `Lignes exécutées`). A file of
  `simfiles.txt` without coverage data is exit 2 with one line.
- The changed lines are the lines of `HEAD` in `git diff -U0 BASE HEAD` of the files of
  `simfiles.txt`. One that gcov calls not executable is ignored. Exit 0 when each of the
  others ran at least once; else each is printed as `FILE:LINE` and the exit status is 1.
- It prints `FILE: RAN of TOTAL lines` for each file of `simfiles.txt`.
- Signals: `covered.py` sets no handler and stops nothing. A signal ends it as Python does by
  default; the `port.py` it started end with their demos, at most 20 seconds later, and remove
  their directories, since the port ends by itself. The docstring says so. Nothing is promised
  of the exit status.

With the three shipped demos alone, GCC 16.2, at `de6afeb`:

| File | Lines run | Executable lines |
|---|---|---|
| `Game/src/actors.c` | 1931 | 3904 |
| `Game/src/player.c` | 1251 | 2511 |
| `Game/src/sector.c` | 637 | 1744 |
| `Game/src/game.c` | 1946 | 5665 |
| `Game/src/gamedef.c` | 1383 | 1866 |
| `Game/src/premap.c` | 720 | 972 |
| `Game/src/global.c` | 69 | 305 |
| `Engine/src/engine.c` | 4010 | 5500 |

The replays add to the lines run. The pull request gives the table as `covered.py` prints it.
A total that differs under the same compiler: stop and report it.

**Tested.**

- `--self-test`: canned gcov data and a canned diff, no build and no game file. A changed line
  with a count passes; one with count 0 fails and is printed; one that is not executable is
  ignored; a changed line of a file outside `simfiles.txt` is ignored.
- On the data, each in a scratch copy with one commit on top of `head`, by
  `python3 tools/check/covered.py HEAD~1 HEAD`. Lines as numbered at `df4c3fd`:
  - a commit that changes `G/game.c:9505` (`if( sync[i].bits&(1<<17) )` in `domovethings`,
    run 9876 times by the three demos): exit 0;
  - a commit that changes `G/game.c:8759` (`totalreccnt = 0;` in `opendemowrite`, which no
    playback calls): exit 1 and `Game/src/game.c:8759`;
  - with the `exit` taken out of `trace_tic`: exit 2, no coverage data.
- The second command of the acceptance line changes no line of a simulation file: it shows
  the build, the plays and the table, and exits 0.

Known before it starts, from what landed since this was measured:

- The build fetches SDL3 and compiles it before the tree's options are given (M2-05).
  `DN3D_COVERAGE` stands with the tree's options: SDL3's files are not instrumented, and
  the link of `duke3d` gets `--coverage`. A `build-cov` costs the 115 MB and the 30 seconds
  of SDL3 once more.
- Read, not measured: since `de6afeb` the files of `simfiles.txt` changed line for line, by
  casts (M2-02) and by the names of the file calls (M2-08), but for include and
  preprocessor lines (`git diff --numstat de6afeb`: `E/engine.c` 108 added and 107 removed,
  `G/game.c` 33 and 34, `G/gamedef.c` 5 and 4, `G/global.c` 18 and 17, the others none).
  The table above is expected as it is. Where a number differs, the pull request names the
  changed lines that account for it; it is a stop only when none does. The numbers of the
  two lines of `G/game.c` under "Tested" are those of `df4c3fd`.
- `tests/corpus-status.txt` (M1-27) calls 48 of the 120 replays `equal`: with the three
  shipped demos, 51 plays.

Settled from what its author raised (pull request 185):

- `port.py` kills no port that is leaving: once the trace has its lines it waits up to 5
  seconds (`END_S`) for the port to end, then stops it as before. Without the wait, a poll
  that falls between the last line and the end of `exit` kills the port while it writes its
  coverage data.
- N is read by `trace_tics_limit`, declared in `Game/src/trace.h` so that
  `tests/unit/test_trace.c` reads it: `2706`, `1` and `2147483647` give themselves; no
  variable, an empty one, `0`, `-5`, `+5`, a leading space, `5x`, `0x10` and `2147483648`
  give 0, which sets no limit. Both files are this issue's.
- `DN3D_TRACE_TICS` acts only with `DN3D_TRACE`: without a trace no line is written.
- `covered.py` builds the target `duke3d` alone in `build-cov`. Plays that are not
  `identical` give one line that names each of them, once every play has ended, and exit 2.
- The table above has no row for `Engine/src/fixedPoint_math.h`; `covered.py` prints one,
  as for every file of `simfiles.txt`.
- Measured by the author on the head, GCC 16.2.1: with the three shipped demos alone the
  lines run and the totals are those of the table. With the 48 replays that are `equal`
  the lines run are 2405, 1464, 811, 2181, 1422, 775, 69 and 4100, in the table's order,
  and 37 of 49 for the header. The acceptance command takes 104 to 134 seconds. The two
  lines of `G/game.c` under "Tested" are at 9505 and 8759.
- Not run by the author: a play that is not `identical`, a `HEAD` that is not the commit
  checked out, a signal to `covered.py`.

Seen by its review, left as it is (pull request 185, accepted):

- The table above is of the tree before M2-07. That change took 22 lines out of
  `Game/src/global.c`: on `master` with both, the file has 295 executable lines and 69 run.
  A total that differs because another change moved the file is no reason to stop.
- What a signal does, in one run each. `TERM` to `covered.py` alone: it ends in 0.2 seconds,
  the 8 `port.py` that run end within 17.8 seconds and none starts after. `INT` to it alone:
  Python waits for the pool, so 40 more `port.py` start and it ends 94.7 seconds later.
  After both, the temporary directory is empty. The sentence above on signals describes
  `TERM`; for `INT` its 20 seconds count from the end of `covered.py`, not from the signal.
- A signal that reaches `port.py` while it waits `END_S` for the port is acted on when the
  wait ends, up to 5 seconds later than before. Read in the code, not run.
- `tools/frame/selfframes.py` has a comment, untouched here, that says lines from `TICS` on
  are written while `port.py` stops the port. The port now leaves at `TICS`. The file goes
  with M5-02.
- With `DN3D_GAMEFILES` unset `covered.py` builds, prints one line for each of the 51 plays
  and exits 2 with one line that names them.
- Only a run by hand sees exit status 1 and the printed lines of a changed line that no
  demo runs: the acceptance command on a tree that passes never does. The review made the
  three runs "on the data" itself: exit 0, exit 1 with `Game/src/game.c:8759`, exit 2.
- 21 breaks killed, the twelve values of `trace_tics_limit` each by its own. On the 123
  lines of 1.5 each port ended by itself with status 0 and exactly its lines, and the
  traces before and after are the same.
- On the merged `master` (`e64d9de`) the acceptance command exits 0 in 122 seconds: the
  self-test passes, 51 plays are `identical`, and the table is the one above but for
  `Game/src/global.c: 69 of 295 lines`.

Not here: `--reached` (M3-03), `--report` (M11-05), coverage of the 1.4 and 1.3D lines.

## M1-14 Identical-code check for renames

- Kind: non-simulation
- Depends: M1-05
- Traces: unchanged
- Acceptance: `sh tools/check/bincmp.sh --self-test`
- Runs on: any

`tools/check/bincmp.sh BASE HEAD` proves that two commits compile to the same code.

- Build both commits in temporary worktrees: `cmake -B build -S .` with
  `-DCMAKE_C_FLAGS='-g0 -ffile-prefix-map=WORKTREE=.'`, then `cmake --build`. The tools run under
  `LC_ALL=C`: `readelf` prints in the user's language otherwise.
- Compare every object file of the two builds, by path. Two objects are equal when they have
  - the same sections named `.text*`, `.rodata*`, `.data*` and `.bss*`, with the same sizes;
  - the same bytes in the first three kinds (`objcopy -O binary --only-section`);
  - the same relocations: offset, type, index in the symbol table and addend (`readelf -rW`
    without its name column). Measured with GCC 16.2: a renamed function or variable keeps its
    index. A call that goes to another function loses it only when the file names both
    functions; M1-21 closes that gap.
- Exit 0 when every object is equal. Otherwise print each object and what differs, then the line
  `assert and __LINE__ carry line numbers: a change that moves lines changes the code`, and exit 1.
  An object only one build has is a difference.
- The linked program is not compared: under `-fcommon` the linker places common symbols by name,
  so a rename moves them.
- `--self-test` makes throwaway commits in a temporary clone of the repository and compares each
  with its parent. Tested: renaming a static function passes; renaming a global variable that two
  files use passes; changing a constant fails; making a call go to another function fails; adding
  a source file to the build fails.

## M1-15 Baselines for warnings and long functions

- Kind: non-simulation
- Depends: M1-05
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/check/baseline.py --self-test && python3 tools/check/baseline.py --check'`
- Runs on: any

AGENTS.md lets two counts only fall: warnings per original file, and functions over 70 lines. A
warning count depends on the compiler, so none is stored: a commit is measured against its base
with the compiler at hand.

- Files and flags come from `build/compile_commands.json`: the files under `Engine/src` and
  `Game/src` that the build compiles, 40 today. When it is missing, `tools/check/baseline.py` runs
  `cmake -B build -S . -DCMAKE_EXPORT_COMPILE_COMMANDS=ON` first.
- Warnings of a file: its compile line with `-w` replaced by
  `-Wall -Wextra -Wpedantic -Wconversion -fsyntax-only`, without its `-o`, `-MD`, `-MT` and `-MF`
  arguments, run under `LC_ALL=C`. The count is the number of lines with `warning:`.
- Long functions of a file: in the compiler's `-E` output for the same line, a `{` at brace depth
  0 whose previous token is `)` opens a function and the matching `}` closes it; string and
  character literals are skipped. The length is the closing line minus the opening line plus one,
  read from the line markers. Only functions of the file itself count. Over 70 is long.
- `--print`: per file the warning count and each long function as `FILE:LINE LENGTH`, then both
  totals. Put the totals in the pull request.
- `--check [BASE]`: measure `BASE` in a temporary worktree and the working tree, both with the
  flags of the working tree's `compile_commands.json`. `BASE` defaults to the merge base with
  `origin/master`. Exit 1 and print the file when one has more warnings or more long functions
  than in `BASE`. A file `BASE` does not have counts from 0.
- `--self-test`, in a temporary git repository with a `compile_commands.json` of its own. Tested:
  a commit that adds a warning to a file fails; one that removes a warning passes; a function of
  exactly 70 lines is not long; growing it to 71 fails; a new file with one warning fails.
- Python standard library only.

## M1-16 Convergence check against the 1.5 source text

- Kind: non-simulation
- Depends: M1-05, M1-17
- Traces: unchanged
- Acceptance: `sh -c 'sh tools/check/fetch_refs.sh && python3 tools/check/converge.py --self-test && python3 tools/check/converge.py --check'`
- Runs on: any

A simulation file has converged when its diff against the reconstructed 1.5 source holds only
allowlisted hunks (AGENTS.md, section 5). `tools/check/converge.py` counts the hunks that are not
allowed. The rules below were run as a throwaway script first; the numbers under "Expected" are
its. Python standard library only.

**Rows.** `tools/check/converge.txt` has one row per compared file: the file of the tree, its
reference, and optionally a file that lists unit names, one per line; then only those units are
compared. `#` starts a comment. This issue commits six rows. Later issues add the others: M3-19
`game.c` with a list, M3-20 the engine with a list, M5-11 `menues.c`.

| Tree | Reference |
|---|---|
| `Game/src/actors.c` | `build/refs/recon/ACTORS.C` |
| `Game/src/gamedef.c` | `build/refs/recon/GAMEDEF.C` |
| `Game/src/global.c` | `build/refs/recon/GLOBAL.C` |
| `Game/src/player.c` | `build/refs/recon/PLAYER.C` |
| `Game/src/premap.c` | `build/refs/recon/PREMAP.C` |
| `Game/src/sector.c` | `build/refs/recon/SECTOR.C` |

**Canonical lines.** Both files of a row go through the same steps. Only the last sentence of
step 5 differs by side.

1. Read as Latin-1. Delete every carriage return, then every backslash that a line feed follows,
   with that line feed.
2. Comments: `/* ... */` becomes one space followed by the line feeds it held; `//` runs to the end
   of the line. Neither starts inside a string or character literal; a literal ends at its closing
   quote or at the end of the line.
3. A line whose first non-blank character is `#` is a directive. `#if`, `#ifdef`, `#ifndef`,
   `#elif`, `#else` and `#endif` are resolved and removed, with the lines of the branches not taken.
   - Defined at the start, with a value: `AV_DR_DN3D13` 199604190, `AV_DR_DN3D14` 199610210,
     `AV_DR_DN3DGPLSRC` 199610320, `AV_DR_DN3D15` 199612110, `AV_DR_NAM10` 199805150,
     `AV_DR_WW2GI10` 199902280, `AV_DR_EDK20021` 200006191, `AV_DR_EDK20023` 200006200 (RECON:
     `GAMEVER.H:12-19`); `APPVER_DN3DREV` 199612110, which is `AV_DR_DN3D15`, the 1.5 build
     (RECON: `GAMEVER.H:31`, `MAKEFILE:14` with `DN3D15`); `LIBVER_BUILDREV` 19961112, the engine
     the 1.5 EXE links (`build/refs/recon-build/MAKEFILE:16`, `README.md:102`). Defined without a
     value: `VOLUMEALL`, `PLUTOPAK` (RECON: `DUKE3D.H:42-43`).
   - `#define NAME` on a kept line defines `NAME` from there on: with a value when its body is one
     decimal integer (suffixes as below), without a value otherwise, a macro with parameters
     included. `#undef` on a kept line removes it. `#include` is not followed.
   - `#ifdef`, `#ifndef` and `defined` ask whether the name is defined. An `#if` or `#elif`
     expression holds decimal integers with optional `u`, `U`, `l`, `L` suffixes, names,
     `defined NAME`, `defined(NAME)`, parentheses, `!`, the six comparisons, `&&` and `||`, binding
     in that order from the tightest. A name that is not defined is 0. Anything else in it, a name
     defined without a value included, ends the run with exit 2 and the file and line. An `#if`
     inside a branch not taken and an `#elif` after a taken branch are not evaluated. Conditionals
     that do not balance are exit 2. A number with a leading zero is read as decimal. An
     expression is evaluated whole: `&&` and `||` do not skip their right side.
4. `#include` lines are dropped. Every other kept directive is one canonical line: `#`, a space,
   its name and, when something follows the name, a space and the rest of the line with each run
   of white space made one space.
5. The text between two directives is cut into tokens: a name (`[A-Za-z_][A-Za-z_0-9]*`); a number
   (a digit, or a dot and a digit, then letters, digits, `_` and dots, and a sign where it follows
   `e`, `E`, `p` or `P`); a string or character literal with its backslash escapes; one of `<<=`
   `>>=` `...` `->` `++` `--` `<<` `>>` `<=` `>=` `==` `!=` `&&` `||` `+=` `-=` `*=` `/=` `%=` `&=`
   `|=` `^=`; otherwise one character that is not white space. Then type spellings are made one:
   - `int8_t`, `int8` and `i8` become `i8`; `uint8_t`, `uint8` and `u8` become `u8`; the same for
     16 and 32 bits.
   - A run of `unsigned`, `signed`, `long`, `short`, `int` and `char` tokens standing next to each
     other becomes one token: with `char` in it, `i8` when `signed` is in it and `u8` otherwise
     (Watcom's `char` is unsigned); else with `short` in it, `u16` when `unsigned` is in it and
     `i16` otherwise; else `u32` when `unsigned` is in it and `i32` otherwise.
   - On the tree's side a run that holds `long` is left as it is: `long` is 64 bits on Linux and
     macOS, so it never equals the reference.
6. A canonical line is its tokens joined by one space. It ends after each `;`, `{` and `}` that is
   not inside parentheses. A kept directive ends the line before it, and the count of open
   parentheses starts again after it. A removed conditional and a dropped `#include` do neither:
   the text reads as if they were not there.

**Units.** Brace depth is counted over the tokens of the canonical lines, directives left out; a
brace inside a string or character literal is part of that token and is not counted. A line at
depth 0 that ends with `) {` opens a function when the token before the `(` matching that `)` is
a name: that is the function's name, and the function ends with the line that brings the depth
back to 0.
Every other line belongs to the unit `(file)`. A directive inside a function belongs to it. A
function name opened twice in one file is exit 2.

**Hunks.** For every unit name of either side, limited to the row's list when it has one:
`difflib.SequenceMatcher(None, reference_lines, tree_lines, autojunk=False).get_opcodes()`, and
each opcode that is not `equal` is a hunk. A unit one side lacks has no lines there. The hash of a
hunk is the first 16 hex digits of the SHA-256, over UTF-8, of: the unit name, a line feed, the
hunk's reference lines joined by line feeds, a line feed, `--`, a line feed, its tree lines joined
by line feeds. Equal hunks of one unit share a hash, and one allowlist line allows them all.

**Allowlist.** `tools/check/allowlist/actors.c.txt` for `Game/src/actors.c`, and so on by base
name. A missing file is empty. A line is a hash of 16 lowercase hex digits, a reason and free
text, which is the citation; all three are needed.
The reason is one of `type`, `pointer`, `bug`, `platform`, `version`: the five of AGENTS.md
section 5, in its order. Blank lines and lines starting with `#` are skipped; any other line is
exit 2. A hunk is allowed when its hash is listed. This issue commits no allowlist.

**Commands.**

- `converge.py FILE...`: each `FILE` is the tree file of a row, or exit 2. Print every hunk that is
  not allowed: a line `FILE UNIT HASH`, its reference lines after `- `, its tree lines after `+ `.
  Then `FILE: N not allowed, M allowed`. Exit 0. With `--zero`, before or after the files:
  exit 1 when an `N` is not 0.
- `--count` writes `tools/check/converge.json`, `N` by tree file for every row:
  `json.dumps(counts, indent=1, sort_keys=True)` and a line feed. This issue commits it. Every
  row is counted before the file is opened: a run that ends with exit 2 leaves it as it was.
- `--check` exits 1, with the file and both numbers, when the `N` of a row is not the committed
  one, higher or lower, or the row has none. A change that lowers a count commits the new one.
- `--all` exits 0 only when every `N` is 0; that is M3's exit.
- A reference file that is missing: exit 2 and the text `run sh tools/check/fetch_refs.sh`. A
  tree file or a list file that is missing: exit 2.

**Expected.** On `master` at `2c15974` the throwaway script counted `actors.c` 27, `gamedef.c` 78,
`global.c` 39, `player.c` 77, `premap.c` 61, `sector.c` 42. `--count` gives these six numbers as
long as `git diff 2c15974 -- Game/src` shows none of the six files. A different number is a defect
of the tool or of this text: do not adjust; stop and report the count per unit (section 16).

**Tested by `--self-test`**, with a table, a reference, a tree file and an allowlist of its own in
a temporary directory, without `build/refs`:

- a changed statement is one hunk and `--zero` exits 1; with its hash on the allowlist `--zero`
  exits 0;
- an allowlist line with a sixth reason exits 2;
- other white space, other line breaks and comments make no hunk;
- `long` in the reference against `int32_t` in the tree is no hunk; `long` in the tree against
  `long` in the reference is one;
- of `#if (APPVER_DN3DREV >= AV_DR_DN3D15)` with an `#else`, the first branch is compared and the
  second is not; a block under `#ifdef WW2` is not compared;
- a function that stands at another place in the tree's file makes no hunk;
- with a list in the row, a hunk in a unit the list does not name is not counted;
- `--check` exits 0 on the committed count, 1 when the count is one higher, 1 when it is one lower;
- `--all` exits 1 while a count is not 0;
- `--zero` after the file gives the exit status it gives before it;
- a brace inside a string literal does not move a statement into another unit;
- a `--count` that ends with exit 2 leaves `converge.json` as it was.

## M1-17 Reference sources fetched by a script

- Kind: non-simulation
- Depends: none
- Traces: unchanged
- Acceptance: `sh -c 'sh tools/check/fetch_refs.sh && sh tools/check/fetch_refs.sh --check'`
- Runs on: any

Every claim about the original cites a source (AGENTS.md, section 3), so authors and the skeptic
need the same copies. `tools/check/fetch_refs.sh` fetches them into `build/refs/`, each pinned:

| Directory | What | Pin |
|---|---|---|
| `2003` | 3D Realms source release, the copy at github.com/videogamepreservation/dukenukem3d | commit `ef609159bd352985a0c63734a11241d86c873fe5` |
| `ken` | Ken Silverman's release, `https://advsys.net/ken/buildsrc/kenbuild.zip` | sha256 `704a5eee1b722ed5f452d3fb1aff197f0d201ff9737839846268c6b1e07f8e1f` |
| `recon` | github.com/gamesrc-ver-recreation/duke3d | commit `fdb214ceea671341aa03d54d09fb7fe47940d3b7` |
| `recon-build` | github.com/gamesrc-ver-recreation/build | commit `88ffca1bdb8d93c731f6d02e62ae5119393bc73b` |
| `r13` | github.com/abedegno/duke3d-1.3d, a guide and not evidence | commit `69037cb710a2017f55da983754fc72e225789cc0` |

`--check` exits 1 when a directory is missing or is not at its pin. Checked: one digit of a pin
changed in the script makes the acceptance command exit non-zero; one directory removed makes
`--check` alone exit 1 (the acceptance command fetches first, which puts it back). `kenbuild.zip`
holds its sources in a nested `SRC.ZIP`: unpack that into `ken/SRC/`, so that `KEN: ENGINE.C:4210`
opens as a file. The files are read, never built and never run. Nothing of them is committed. The five pins were fetched and checked on
2026-12-05.

## M1-18 Helper that breaks code to test a test

- Kind: non-simulation
- Depends: none
- Traces: unchanged
- Acceptance: `python3 tools/check/mutate.py --self-test`
- Runs on: any

The skeptic breaks new code to see a test fail (`docs/backlog/SKEPTIC.md`, row 10), and an author
does the same before handing in. In the pilot two of six hand-written attempts gave a false
result: a stale `.pyc` hid one change, and a pattern that matched nothing counted as a survivor.

- `tools/check/mutate.py FILE OLD NEW -- COMMAND...`: copy the files git tracks to a temporary
  directory, replace the text `OLD` in `FILE` by `NEW`, run `COMMAND` there with
  `PYTHONDONTWRITEBYTECODE=1`, delete the copy.
- Exit 0 and print `killed` when the command fails. Exit 1 and print `survived` when it passes.
  Exit 2 when `OLD` does not occur exactly once in `FILE`, and on every other error. An empty
  `OLD`, and a `NEW` equal to `OLD`, are exit 2: nothing would change.
- Only the copy is ever written. `FILE` is resolved with its symbolic links (`os.path.realpath`)
  and must be a tracked file below the top directory of the checkout the tool runs in, resolved
  the same way; anything else exits 2. A first review found the checkout's own file changed when
  `FILE` was named through a symbolic link or lay in another checkout.
- git exports `GIT_DIR`, `GIT_INDEX_FILE` and others to hooks and to `rebase -x`, and a git
  command that inherits them works on the repository they name, wherever it runs. Every git
  command of the tool, the self-test's included, and `COMMAND` get an environment without the
  variables that `git rev-parse --local-env-vars` lists. A second review found the self-test
  staging its files in the repository `GIT_DIR` named.
- `COMMAND` runs in the copy, in the directory that corresponds to the one the tool was started
  in. That directory, resolved with `os.path.realpath`, must be the top directory of the checkout
  or below it; otherwise exit 2 before anything is copied. git reports a top directory elsewhere
  for a repository that has `core.worktree`, and every submodule has it. A third review started
  the tool in a submodule's git directory: `COMMAND` ran outside the copy, the tool printed
  `survived`, and a directory was left beside the copy.
- One rule covers the three reviews. The file that is changed and the directory `COMMAND` runs
  in are below the copy, or the copy itself, once resolved with `os.path.realpath`. The tool
  checks both just before it uses them and exits 2 otherwise, whatever led there. Both checks
  stand behind the tests on `FILE` and on the start directory, which stop every known input
  first. The acceptance command therefore cannot see either check removed alone; they are read
  in the code, not broken (`SKEPTIC.md`, row 10).
- Control run: `COMMAND` runs first on the unchanged copy. When it fails there, exit 2 and say
  so: the copy lacks something the command needs (an untracked file, `build/`), and every change
  would count as `killed`.
- `--self-test`, in a temporary tree of its own: a change a test reads is `killed`; a change no
  test reads is `survived`; a text that does not occur exits 2; a `FILE` named through a symbolic
  link to the checkout is changed in the copy only; a `FILE` of another checkout exits 2 and is
  left as it was; a command that fails on the unchanged copy exits 2; with `GIT_DIR` and
  `GIT_INDEX_FILE` naming another repository the result is the same and `git status` of that
  repository is as before; started in the git directory of a repository whose `core.worktree`
  names its work tree, the tool exits 2, `COMMAND` does not run, and the temporary directory
  holds nothing afterwards.
- Python standard library only. It never copies `gamefiles/`.

## M1-19 baseline.py measures what the build compiles now

- Kind: non-simulation
- Depends: M1-15
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/check/baseline.py --self-test && python3 tools/check/baseline.py --check'`
- Runs on: any

The review of M1-15 found two holes in `tools/check/baseline.py`. Neither was in its issue.

- It configures only when `build/compile_commands.json` is missing, so a file added to the build
  after that is not measured: with an older `build/` in place, a new file with a warning passed
  `--check`. Configure on every run (`cmake -B build -S . -DCMAKE_EXPORT_COMPILE_COMMANDS=ON`)
  when the tree has a `CMakeLists.txt`.
- It puts the warning flags in place of `-w`, so a compile line without `-w` is counted with the
  build's own flags, and M2-02 removes `-w`. Add the four warning flags and `-fsyntax-only` to
  every line, and drop `-w` where it is.
- Tested by `--self-test`, in a repository that has a `CMakeLists.txt` of its own: a file with one
  warning that joins the build after `build/` was configured fails `--check`; a file whose compile
  line has no `-w` and which has one `-Wconversion` warning counts 1.
- A bug fix starts with a failing test (AGENTS.md, section 13): add the two cases first, paste
  their failing lines in the pull request, then change the tool.

## M1-20 baseline.py counts the same under Clang

- Kind: non-simulation
- Depends: M1-19
- Traces: unchanged
- Acceptance: `sh -c 'CC=gcc python3 tools/check/baseline.py --self-test && CC=clang python3 tools/check/baseline.py --self-test && python3 tools/check/baseline.py --check'`
- Runs on: any

The review of M1-19 found that `python3 tools/check/baseline.py --self-test` fails where the
compiler is Clang: `no -w, one -Wconversion warning` counts 2, not 1. With `-fsyntax-only` on a
line that has `-c`, Clang's driver prints `clang: warning: argument unused during compilation:
'-c'`, and the tool counts every line with `warning:`. AGENTS.md section 6 names both compilers.

- Drop `-c` from the compile line, as `-o`, `-MD`, `-MT` and `-MF` are dropped.
- Tested by the acceptance command: `--self-test` passes with `CC=gcc` and with `CC=clang`. The
  self-test's repository is configured by CMake, which reads `CC`.
- M1-19 moved the self-test's only file under `Engine/src` behind a step that already fails, so
  nothing shows any more that `Engine/src` is measured. Add the case, tested: a commit that adds
  a warning to a file under `Engine/src`, and changes nothing else, fails `--check`.
- A bug fix starts with a failing test (AGENTS.md, section 13): paste the failing line of the
  Clang run before the change.

## M1-21 bincmp.sh: a renamed symbol is one symbol in every object

- Kind: non-simulation
- Depends: M1-14
- Traces: unchanged
- Acceptance: `sh tools/check/bincmp.sh --self-test`
- Runs on: any

The review of M1-14 accepted the tool as its issue describes it, and showed that the issue is
wrong. It said that a call which goes to another function does not keep its index in the symbol
table. It does when the file names the new function nowhere else: the new name takes the old
one's place. Seen: `int one(int x); int two(int x); int caller(int x) { return one(x) * 2; }`
changed to call `two` compares as equal, exit 0. So does a variable renamed onto the name of
another file's variable, which `-fcommon` then merges with it. The proof of a rename
(`SKEPTIC.md`, row 8) rests on this tool.

- In every object, pair the symbols of BASE and HEAD by their index in the symbol table
  (`readelf -sW`, under `LC_ALL=C`). A pair must have the same value, size, type, binding,
  visibility and section index (`UND`, `COM`, `ABS` or a number); only the name may differ. This
  also catches what no section shows: a common variable that changed size.
- Symbols bound `LOCAL` need nothing more: their names mean nothing outside their object.
- For symbols bound `GLOBAL` or `WEAK`, collect the pairs of names, BASE name and HEAD name, over
  all objects of the build whose symbol tables are equal but for names; an object whose tables
  differ is a difference already, and its names are not printed. They must be a one-to-one renaming: no BASE name paired with two HEAD
  names, no HEAD name paired with two BASE names. A name that no object of its build defines
  (its section index is `UND` in every object) must be paired with itself: only what the tree
  defines can be renamed. This rule decides only a pair of two such names. When one of the two
  is defined in some object, the name at its index there is defined on both sides, so the
  one-to-one rule already refuses the pair.
- Print each offending name with the objects that disagree, then the closing line, and exit 1.
- When a tool the script runs fails (`readelf`, `objcopy`, `od`, `cmake`), exit 2. Today a
  `readelf` that fails compares as equal.
- Tested by `--self-test`. The cases of M1-14 stay, with the same results. New cases: a call that
  goes to another function which its file names nowhere else fails; a variable renamed onto the
  name of a variable of another file fails; a call to a function no object of the build defines
  that goes to another such function fails; a variable without initialiser whose array grows
  from 10 to 20 elements fails; renaming a function that another file calls passes; renaming
  it where it is defined and not where it is called fails (the only case that needs "no BASE
  name paired with two HEAD names"); with a `readelf` first in `PATH` that exits 1 the tool
  exits 2.
- A bug fix starts with a failing test (AGENTS.md, section 13): add the first two new cases
  alone, and paste their failing lines in the pull request.
- Its review found more that compares as equal: M1-23.

## M1-22 Three tools keep git's variables away from git

- Kind: non-simulation
- Depends: M1-17, M1-20, M1-21
- Traces: unchanged
- Acceptance: `sh tools/check/gitenv_test.sh`
- Runs on: any

git exports `GIT_DIR`, `GIT_INDEX_FILE` and others to hooks and to `rebase -x`, and a git command
that inherits them works on the repository they name, wherever it runs. M1-18 closed that for
`mutate.py`, M11-01 for `style.py`. Three older tools have it. Seen on 2026-12-05 on `master` at
`1ddc02e`, with `GIT_DIR` naming a throwaway repository of one commit and `GIT_INDEX_FILE` its
`index` file, as a hook has them, one command after the other on the same throwaway:

- `python3 tools/check/baseline.py --self-test` exits 0 and leaves ten more commits on the
  throwaway's branch, another index and a `git status` that is not empty.
- `sh tools/check/bincmp.sh --self-test` exits 0 after 9 seconds instead of 82: it built commits
  of the throwaway, not the game. It leaves 15 more commits, a detached `HEAD` and 15 more
  worktree entries there.
- `sh tools/check/fetch_refs.sh --check` unsets `GIT_DIR` and `GIT_WORK_TREE` only. It prints
  `fatal: unable to read` and an object name four times on stderr, takes each failed
  `git status` for a directory without changes, prints `ok` five times and exits 0. The four git
  directories are not checked. The throwaway stays as it was.

What changes:

- Each of the three tools removes from its environment, before any other git command, every
  variable that `git rev-parse --local-env-vars` lists. A tool in which that command fails stops
  with a status that is not 0.
- `fetch_refs.sh`: a directory whose `git status` fails is not ok.
- `tools/check/gitenv_test.sh`, new. It runs `sh tools/check/fetch_refs.sh` first, which fetches
  what `build/refs/` lacks. Then it runs four cases and prints one line for each: `ok NAME`, or
  `FAIL NAME: ` and what it saw, on that line. Exit 1 when a case failed. Exit 2 with one line on stderr
  when it cannot run: a first `fetch_refs.sh` that fails, no temporary directory.
- Cases `baseline.py`, `bincmp.sh` and `fetch_refs.sh`: a throwaway repository with one commit,
  made anew for each case in the temporary directory. `GIT_DIR` names its git directory and
  `GIT_INDEX_FILE` its `index` file in the environment of
  `python3 tools/check/baseline.py --self-test`, of `sh tools/check/bincmp.sh --self-test` and of
  `sh tools/check/fetch_refs.sh --check`. A case passes when its command exits 0 and the
  throwaway is as before: the same output of `git rev-parse HEAD`, `git symbolic-ref HEAD`,
  `git rev-list --all --count` and `git worktree list`, an empty `git status --porcelain`, the
  same sha256 of the `index` file.
- Case `fetch_refs.sh status`: no variable. First in `PATH` stands a `git` that exits 1 when one
  of its arguments is `status` and runs the real `git` otherwise. The case passes when
  `sh tools/check/fetch_refs.sh --check` exits 1.
- The script is a tool of the same kind: it removes git's variables from its own environment
  before any other git command, and gives `GIT_DIR` and `GIT_INDEX_FILE` only to the three
  commands under test. The acceptance command cannot see that removal, because it would have
  to run itself under the variables: read it in the code.
- The script's own git commands on a throwaway name it with `--git-dir` and `--work-tree`; the
  `git init` that makes one is given its directory instead. Its `git status` has
  `--no-optional-locks`, so that the script itself does not write the index. The temporary
  directory is removed whatever the exit status. `fetch_refs.sh` keeps unpacking into
  `build/refs/.ken-check`, as before this issue.
- Before the fix, on `master` at `54ed6e7`, the four lines are `FAIL baseline.py`,
  `FAIL bincmp.sh`, `ok fetch_refs.sh` and `FAIL fetch_refs.sh status`. The third is the false
  `ok` described above; the fourth case is what shows it.
- Tested by the acceptance command, four cases. With the removal of the variables taken out of
  `baseline.py`, of `bincmp.sh` or of `fetch_refs.sh`, it exits 1 with the `FAIL` line of that
  tool. With a `git status` that fails counted as clean again, it exits 1 with
  `FAIL fetch_refs.sh status`.
- A bug fix starts with a failing test (AGENTS.md, section 13): commit `gitenv_test.sh` alone
  first and paste its four lines in the pull request.
- Measured: `bincmp.sh --self-test` takes 82 seconds, so the acceptance command takes about two
  minutes after the first fetch.

## M1-23 bincmp.sh: thread-local data, relocation targets, library names

- Kind: non-simulation
- Depends: M1-22
- Traces: unchanged
- Acceptance: `sh tools/check/bincmp.sh --self-test`
- Runs on: any

The review of M1-21 accepted the tool and showed two kinds of change that it still compares as
equal, and one comparison that its self-test no longer guards. The proof of a rename
(`SKEPTIC.md`, row 8) rests on this tool.

- Thread-local data. `_Thread_local int v = 1;` changed to `= 2` compares as equal: `.tdata` is
  not among the compared sections. `.tdata*` joins `.text*`, `.rodata*` and `.data*` (sizes and
  bytes), `.tbss*` joins `.bss*` (sizes).
- Names that a library defines. The objects cannot show that a renamed variable or function now
  has the name of one that a shared library of the link defines; the linker then binds the two
  together. Seen with the build's flags on the self-test's own files: `fixture_count` renamed to
  `optind` gives the linked program the dynamic symbol `optind@GLIBC_2.2.5`, and a function
  renamed to `malloc` gives it `malloc`. Before, the program has neither. So the linked programs
  are compared too.
- A program is a file of the build directory, outside directories named `CMakeFiles`, that
  `find -type f -perm -u+x` lists and that starts with the four bytes of an ELF file
  (`7f 45 4c 46`). A program that only one build has is a difference, as an object is.
- The dynamic symbols of a program of both builds (`readelf --dyn-syms -W`) must be equal: for
  each symbol its type, binding, visibility, its name with the version, and whether its section
  index is `UND`. Their order does not count. A difference prints the program's path and the
  lines that differ, as for an object. A `readelf` that fails on a program is exit 2. The
  number in brackets that `readelf` prints after some names is not compared: the name carries
  the version.
- The self-test's fixture gains a program of its own that calls into its library, so that the
  library's objects are linked without naming a target of the game.
- Tested by `--self-test`. The fifteen cases of today stay, with the same results. New cases:
  - changing the initial value of a thread-local variable fails;
  - in a file that calls one function twice and another once, making the second of the two
    calls go to the other function fails. The symbol table of the file stays as it is; only
    the symbol index of one relocation differs. Since M1-21 the case "make a call go to another
    function" is caught by the symbol table first, and nothing guarded that index;
  - making a function weak fails (`__attribute__((weak))`: the binding alone differs);
  - hiding a function fails (`__attribute__((visibility("hidden")))`: the visibility alone);
  - renaming a variable of the fixture to `optind`, in every file that names it, fails. The
    objects are a one-to-one renaming, so only the comparison of programs can refuse it. The
    program gains a dynamic symbol, so this case fails whether names are compared or not;
  - a variable of the fixture, in an object linked into its program, has the name of a variable
    the C library defines: `opterr`. Renaming it to `optopt` fails. The objects are a
    one-to-one renaming and the program keeps its number of dynamic symbols: one name differs
    and nothing else. This is the only case that guards the name.
- Measured on 2026-12-06. With the six cases and the tool as it was before this issue, the
  self-test prints `FAIL` with `exit 0, want 1` for three of them: the thread-local value,
  `optind`, and `opterr` to `optopt`. It prints `ok` for the other three: those comparisons
  existed and had no case. With the tool of this issue and the name left out of the compared
  line of a dynamic symbol, only the case of `opterr` prints `FAIL`.
- Not tested: `.tbss*`, and the value, type and section index of a symbol. A thread-local array
  that grows changes the size of its symbol, which is compared. The review showed the other
  three with file-scope assembly. Read them in the code. Not tested either: a `readelf` that
  fails on a program, and a program that only one build has. The review of this issue showed
  both by hand.
- `sh tools/check/bincmp.sh BASE HEAD` on two commits of the game that differ by a comment
  prints `bincmp: N objects equal` as before, exit 0.
- Not compared, still: the order of the objects in a link, sections other than those named, the
  bytes of a program.

## M1-24 CON compiler keeps the two words of gamestartup

- Kind: fix
- Depends: M1-06
- Traces: may change: the script is two words longer, so `hit` becomes equal at tic 0
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && python3 tools/trace/port.py 1.5/demo1 --equal-tics 1'`
- Runs on: data

`hittype[]` holds addresses into the compiled script, and the `hit` column of the port differs
from DOS at tic 0 (M1-06). The cause is one keyword. For `gamestartup`, the original leaves the
keyword and the last of its 30 parameters in `script[]`: it does not step back before the loop
and steps forward after it, 2003: `GAMEDEF.C:1328` to `1400`, RECON: `GAMEDEF.C:7591` to `7663`.
Those ranges are the whole case, from `case 60:` to its `return 0;`. The loop starts at 2003:
`GAMEDEF.C:1330`, RECON: `GAMEDEF.C:7593`; the step forward, `scriptptr++;`, is 2003:
`GAMEDEF.C:1399`, RECON: `GAMEDEF.C:7662`.
The tree steps back first (`scriptptr--`, `G/gamedef.c:1371`) and has no step forward before
the `return 0;` of `G/gamedef.c:1480`, so every address after `gamestartup` is two words lower.

- Change those two places and nothing else of the case. Its reading of shorter parameter lists
  is not in the original either; it goes when the file converges (M3).
- Show first that the acceptance command fails on the tree, with
  `first divergence at tic 0: hit differ`.
- `tools/check/converge.json` changes too. Measured on 2026-12-06 with the two lines changed:
  `python3 tools/check/converge.py --check` exits 1 and prints
  `Game/src/gamedef.c: 77 not allowed, committed 78`. Commit the count with
  `python3 tools/check/converge.py --count` (AGENTS.md, section 5); `--check` then exits 0.
- Measured on 2026-12-06 with these two lines changed in a scratch copy, for `1.5/demo1`: tic 0
  is equal in every column, and each column first differs at tic `spr` 1, `hit` 2, `wal` 2230,
  `seed` 2232, `sec` 2233, `nspr` 2247, `ps` 2313, `pos` 2391. After this issue
  `port.py 1.5/demo1 --equal-tics 2` exits 1 and prints `first divergence at tic 1: spr differ`.


## M1-25 regen.sh stops at once and leaves nothing

- Kind: non-simulation
- Depends: M1-04
- Traces: unchanged
- Acceptance: `sh tools/oracle/regen_test.sh`
- Runs on: any

The review of M1-04 accepted `tools/oracle/regen.sh` and showed three ends that are wrong.
Measured on 2026-12-06 with the script of `f0ca990` in a scratch tree, where a stand-in for
`dostrace.py` sleeps and no emulator runs:

| Case | Seen |
|---|---|
| two runs of 8 s, `TERM` to the script after 1.5 s | exit 1 after 8 s, nothing left |
| the same, and a second `TERM` 0.4 s later | exit 1 after 2 s, the temporary directory left, one run still going |
| a run that fails and writes nothing on stderr | exit 2, nothing on stderr |
| no `tests/corpus.txt` | exit 1 under bash, exit 2 under dash, the shell's own message |

With the real oracle the temporary directory holds copies of game files, and a cancelled job of
the runner sends more than one signal.

Two hand-ins kept the supervision in shell, `a9ed5cb` and `a63cdcd`, and were rejected. What
their reviews showed, each by a run:

- A shell runs a trap between any two commands, and bash's `wait` can return at once after two
  signals: a clean-up was cut short and runs were left.
- `TERM` sent to a run between its fork and its `exec` is lost: the script then waited for that
  run to end by itself.
- The real `dostrace.py` leaves its emulator when `TERM` reaches it twice: its handler
  (`tools/oracle/dostrace.py:317`) raises again inside the `finally` that kills the emulator
  (`tools/oracle/dostrace.py:290-292`). The script of `a63cdcd` sent each run `TERM` more than
  once for one signal and left emulators that the script of `f0ca990` did not.

So the supervision moves to Python, where a handler runs between two instructions of the main
thread, and the runs are stopped by a signal they can neither catch nor lose.

Measured on 2026-12-06 with a scratch supervisor built as the rules below say and a stand-in that
has the handler and the `finally` of `dostrace.py` and a child: 3100 rounds of four runs, three sets
at once. 1500 with one `TERM` 0 to 80 ms after the start; 800 with two `TERM` 0 to 3 ms apart and
800 with `TERM` to the script and then to its process group, both 0 to 250 ms after the start. Every
round ended within 10 s with no process and no directory left. The status was 1, except in 764
rounds where the signal came before the handler was set, up to 33 ms after the start, and ended the
script by default.

- `tools/oracle/regen.py` is new and does what `regen.sh` did: the same options, output, files and
  exit statuses. `regen.sh` keeps its header comment and is otherwise one command,
  `exec python3 -B "$(dirname "$0")/regen.py" "$@"`, so every command that names it still holds.
  Where that header speaks of a signal it points to the limits in `regen.py` and states none
  itself: the docstring is where each is said. A failure the shell left to a command has the
  script's own line, or Python's traceback, and exit 1: a temporary directory that cannot be
  made, a trace that cannot be moved.
- `main` first sets one handler for `HUP`, `INT` and `TERM`. The handler notes the signal and
  does nothing else. The main line looks at the note before it starts a run, at least every
  0.2 s while it waits for a run, and after each command it runs in the foreground (`mkboot.sh`,
  the comparison) before it uses what that command returned.
- Every way out of the script, with or without a temporary directory, first blocks the three
  signals (`signal.pthread_sigmask`) and then looks at the note once more: a signal noted by
  then gives exit 1, whatever else happened. A signal that comes after the block is never
  delivered and changes nothing, the exit status included: not during the clean-up and not
  while Python ends. Python puts the default handlers back about 4 ms before the process ends;
  the third review sent a second `TERM` there, and the script of `d9644af`, which kept its
  handler and did not block, was ended by that signal in 255 of 300 rounds, with nothing left.
  Measured on 2026-12-06 with the scratch supervisor and two `TERM` 0 to 3 ms apart once the
  handler was set: without the block 223 of 300 rounds were ended by `TERM`; with it none, all
  exit 1.
- Each run is started in a session of its own (`start_new_session=True`), with its `TMPDIR`
  inside the script's temporary directory as before.
- Every way out of `main` once the temporary directory exists, an exception included, goes
  through one clean-up: `KILL` to the process group of each run not yet reaped; reap those runs;
  wait until each of those groups is empty, for at most 10 s in all (the emulator is a member
  of the group, not a child of the script); remove the temporary directory. No other signal is
  sent to a run. The clean-up runs with the three signals blocked.
- Limits, which the docstring of `regen.py` states and nothing in it contradicts. Before `main`
  has set the handler, during the shell's `exec` and Python's start, a signal does what the
  shell and Python do with it by default. `TERM` and `HUP` end the script: nothing is started
  yet, nothing is left, and the status is not 1. `INT` can do the same, or give Python's
  traceback and exit 1, or be lost in Python's start, and the script then runs on as if it had
  not come: the third review saw each, the last in 1 round of 300. `KILL` to the script leaves
  its runs and its directory. A signal while a command
  runs in the foreground is acted on when that command ends. A group that is not empty after
  the 10 s is left, and the directory is removed all the same. A run that ended by itself and
  is reaped is not signalled: its group's number can be another's by then, so a process it
  left in its group stays. One that ended and is not yet reaped is killed with its group.
  `dostrace.py` kills its emulator before it ends (`dostrace.py:290-292`).
- A failing run that wrote nothing on stderr: exit 2, and the one line on stderr is the
  script's own, starts with `regen.sh: ` and holds the name of the corpus line. A failing run
  that wrote something: its last line, as before. The other runs are stopped by the clean-up.
- A `tests/corpus.txt` that is missing or cannot be read: exit 2 and one line on stderr that
  starts with `regen.sh: `.
- Unchanged: the script still learns that a run failed when it waits for that run, in the order
  of the starts. Every other sentence of M1-04 holds, and `sh tools/oracle/regen.sh --check`
  prints the same eleven lines. Every comment of both files is true after the change.
- `tools/oracle/regen_test.sh` is the test. It needs no game file, no emulator and no network.
  It makes a tree in a temporary directory with copies of `tools/oracle/regen.sh`,
  `tools/oracle/regen.py` and `tools/trace/`, a stand-in for `tools/oracle/dostrace.py` and for
  `tools/oracle/mkboot.sh`, and a corpus of its own, and runs `regen.sh` there, under the shell
  that runs the test, with `DN3D_GAMEFILES` naming an empty directory. How the stand-in is told
  to sleep, fail or write a trace is the author's choice. A `regen.py` that does not exist is
  no failed step of the set-up: the test says so on stderr and goes on, so that it can run
  against the script of `a63cdcd`.
- The stand-in puts a file in its `TMPDIR` and starts a child that stands for the emulator. The
  child stays in the stand-in's process group, as the emulator stays in that of `dostrace.py`.
  In the cases `signal` and `early signal` the stand-in and its child ignore `HUP`, `INT` and
  `TERM`: only `KILL` ends them.
- The test prints one line for each case, `ok NAME` or `FAIL NAME: ` and what it saw, and exits
  1 when a case failed. Without a temporary directory it exits 2 with one line on stderr; any
  other step of its set-up that fails is exit 2 as well, the writing of each stand-in included,
  and a signal to the test is exit 130.
  It removes its temporary directory and leaves no process, whatever its exit status. A case
  that waits for the script gives it about 10 seconds and then stops what is left itself.
- Tested by the acceptance command, one case each:
  - `signal`: two runs that would last 60 s. `TERM` twice to the script, 200 microseconds
    apart, while it waits for the first run. The script exits 1 within 10 s, no stand-in and no
    child of one is left, and its temporary directory is gone. Broken by a clean-up that sends
    `TERM`, or that signals the run and not its group;
  - `early signal`: 100 rounds of four runs that would last 60 s. In each round one `TERM` to the
    script a time D after it is started, D spread over 0 to 100 ms. Each round ends within 10 s with
    no stand-in, no child and no directory left, and with exit 1 or ended by `TERM`, as it is when
    the signal comes before the handler is set; the test cannot tell when that was and takes either.
    One round that ends otherwise fails the case. This is a case of chance: it guards against a
    handler that does more than note, which can lose a run that is started and not yet known to the
    clean-up. A break of that is judged by up to three runs of the test: one that fails is enough;
  - `late signal`: 100 rounds whose stand-in for `mkboot.sh` leaves a mark, so that the handler
    is known to be set. In each round `TERM` to the script once the mark is there and a second
    `TERM` 0 to 3 ms later, spread over that range. Each round ends within 10 s with exit 1 and
    nothing left; a round ended by `TERM` fails the case. Broken by a way out that does not
    block the signals. A case of chance for that break, which the third review's script met
    in 255 of 300 rounds: judged by up to three runs of the test, one that fails is enough;
  - `failing run`: the first of three runs fails after 1 s with two lines on stderr, the others
    would last 60 s. Exit 2 within 10 s, stderr is the second line and nothing else, stdout has
    no `NAME:` line, no stand-in and no child is left, `tests/` is as before;
  - `silent run`: the same with a failing run that writes nothing. Exit 2, one line on stderr
    that starts with `regen.sh: ` and holds the line's name;
  - `no corpus`: exit 2, one line on stderr that starts with `regen.sh: `;
  - `check`: two runs that write a trace equal to the committed one, with `--check`. Exit 0 and
    two lines `NAME: identical: N tics` in the corpus's order.
- The cases `second signal` and `quick signals` of the earlier hand-ins are gone: they timed a
  second signal against a clean-up that took a second, and this one takes milliseconds and
  runs with the signals blocked.
- Before the change: the test as it is at the head under review, run in a tree that has
  `regen.sh` of `a63cdcd` and no `regen.py`, prints `FAIL signal`, since that script sends
  `TERM` and waits. The pull request shows that run, each of its lines and its exit status. The
  fourth review ran it: seven lines, four of them `FAIL` (`signal`, `early signal`,
  `failing run`, `silent run`), exit 1.
- Not tested: `HUP` and `INT`, a signal during the comparison, a corpus that exists and cannot
  be read. The acceptance command starts no emulator. Run by hand on the data and paste, with
  the exit status: `sh tools/oracle/regen.sh --check`, its eleven lines, about 14 minutes; and
  `sh tools/oracle/regen.sh --check --only 1.4/demo3` with one `TERM` to the script once both
  emulators run: the time it takes to end, and that afterwards no `qemu-system-i386` whose
  command line names the script's temporary directory is left and `TMPDIR` is empty.

Not here: `dostrace.py` run alone, which still leaves its emulator on two `TERM`, as under
`timeout`; a script that learns of a failure at once; the test's place in CI (M1-10).

Seen by its reviews, left as it is:

- The fourth review ran 8300 signal rounds of its own on the head that was merged: none hung,
  left a process or left a directory, and with the handler set every one ended with exit 1.
  `INT` lost in Python's start was met once in 300 rounds of the third review and in none of
  850 of the fourth.
- `alive()` catches `ProcessLookupError` only. A group number that another user's group takes
  in the milliseconds after its leader is reaped would give `PermissionError`, a traceback and
  the temporary directory left. Read, not run.
- `regen.py` acts on a `HUP` or `INT` that was ignored when it started (`nohup`, a background
  job of a shell). The shell script could not trap those; `port.py` does the same (M1-26).
- The docstring states the limit of a run that ended by itself without saying when a run is
  reaped. The issue says the two cases apart.
- The test takes 37 to 48 seconds.

## M1-26 port.py stops the port on a signal and takes a relative path

- Kind: non-simulation
- Depends: M1-06
- Traces: unchanged
- Acceptance: `python3 -m unittest discover -s tools/trace -p 'test_port.py'`
- Runs on: any

The review of M1-06 accepted `tools/trace/port.py` and showed two ends that are wrong. Both read
in its code at `fe702de`:

- `TERM` ends Python at once: the `finally` that kills the port and the one that removes the
  temporary directory do not run. The port does not end with its demo, so it goes on for good
  and appends to its trace. `timeout` sends `TERM`.
- The links to the GRP and to the demo are made from `DN3D_GAMEFILES` as given. A relative path
  gives links that lead nowhere from the temporary directory; the port exits at once and
  `port.py` prints `first divergence at tic 0: not reached`, exit 1.

Rules:

- On `TERM` or `HUP`, `port.py` stops the port, removes its temporary directory and exits 1,
  with nothing on stdout. `INT` already does the first two; it exits 1 as well, without a
  traceback. This holds from the start of `main` until `main` looks for a signal, which it
  does once, after the port has been stopped and its trace read. Before `main`, while Python
  starts, the signal does what Python does with it. With a usage error found as well the exit
  status stays 2. Just before it looks, `main` blocks the three; a signal after that changes
  nothing: the result is printed and its exit status kept.
- `port.py` names no signal that the host's Python lacks: `SIGHUP` is left out where `signal`
  has none, and nothing is blocked where `signal.pthread_sigmask` does not exist (Windows has
  neither). A signal that comes there after `main` has looked is noted and changes nothing all
  the same. Read in the code, and run on 2026-12-06 with both names removed from `signal`: the
  acceptance command ran its 2 tests, `OK`. This workflow has no such host, and whether the
  rest of `port.py` works on one (the links, the name of the port's file) is not looked at.
- A relative `DN3D_GAMEFILES` is read from the directory `port.py` was started in.
- `tools/trace/test_port.py` is new: `unittest`, standard library only, no game file and no
  build of the port. It makes a tree in a temporary directory with copies of `tools/trace/`
  and `tools/oracle/duke3d.cfg`, a corpus with one 1.5 line and its committed trace, an install
  directory with an empty GRP and demo, and a stand-in for `build/duke3d`. It runs the copy of
  `port.py` there, and leaves no process and no directory behind, whatever its result.
- Tested by the acceptance command, one test each:
  - `test_term`: the stand-in writes no line and does not end. `TERM` to `port.py` once the
    stand-in runs: `port.py` exits 1 within 10 seconds with nothing on stdout, the stand-in is
    gone, and the temporary directory `port.py` was given holds nothing;
  - `test_relative`: `DN3D_GAMEFILES` is a relative path. The stand-in exits at once when it
    cannot open `duke3d.grp` in its directory, else it writes the `TICS` lines of the committed
    trace. `port.py`, started with `--equal-tics TICS` from a directory outside the tree,
    prints `equal` and exits 0.
- Before the change both tests fail. The first commit holds the test alone; the pull request
  shows its output. A test that passes there: stop and report it.
- Not tested: `HUP` and `INT`, a signal at another moment than while the port runs, the link
  to the demo. The acceptance command plays no demo: run the acceptance command of M1-06 once
  by hand on the data and paste its output and exit status.

Limits its review showed, left as they are:

- Without `pthread_sigmask`, a signal that comes after `main` has returned, while Python ends,
  ends the process with the signal's status: the result is printed, its exit status is lost.
  The docstring of `port.py` does not say so.
- `DN3D_GAMEFILES` is made absolute as text. A path that goes up through a symbolic link
  (`DIR/LINK/../gamefiles`) then names another directory than before the change.
- A `HUP` that was ignored when `port.py` started (`nohup`) stops it all the same.

Not here: the other tools' signals, `port.py` for 1.4 and 1.3D lines (M4, M8).

## M1-27 State of each replay, one test each

- Kind: non-simulation
- Depends: M1-12
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L replay -j8 --no-tests=error --output-on-failure && ctest --test-dir build -L "unit|retail" --no-tests=error --output-on-failure && python3 tools/trace/status.py --check'`
- Runs on: data

Goal: one file says where the port stands on each replay, and one test for each replay shows
that the file is true.

- `tests/corpus-status.txt` has one line for each replay of the corpus, in the corpus's order:
  `NAME equal`, or `NAME TIC` with the first tic that differs or that the port did not reach.
- `tools/trace/status.py NAME [--exe PATH]` plays the replay `NAME` and prints its line. It
  calls `main` of `port.py` in its own process, with `--exe` passed on (M1-10), so the port,
  the temporary directory, the signals and their limits are those of `port.py` (M1-26), and the
  docstring says so. From the first line `port.py` prints: `identical: N tics` gives `equal`,
  `first divergence at tic T` gives `T`, `equal for N tics, then lengths differ` gives `N`.
  Exit 0 when the line printed is the line of the file; exit 1 when the file has another line
  for `NAME` or none, with that on stderr; what `port.py` exits with when it prints no result
  (2 for a usage error, 1 after a signal), and then nothing on stdout.
- `status.py --write [--exe PATH]` plays every replay, one after the other, and writes the
  file once every replay gave a line; before that the file is not touched. Measured on
  2026-12-06 with the port of `64a91de`, four at a time beside three emulators: the 120
  replays took 853 seconds between them, 15 for the longest.
- `status.py --check` plays nothing. Exit 0 when the file has exactly the replays of the
  corpus, in its order, each with `equal` or a tic below its `TICS` in decimal; else exit 1 and
  the first line that is wrong.
- `status.py --improved BASE` plays nothing. Exit 0 when `--check` holds, no line is worse than
  in `git show BASE:tests/corpus-status.txt` and at least one is better. Worse: `equal` became
  a tic, a tic became a lower one, a line of `BASE` is gone. Better: a tic became a higher one
  or `equal`. A line `BASE` has not is neither. Exit 2 when git gives no such file. It runs
  git as `tools/check/baseline.py` does, after `drop_git_variables`.
- `status.py --all-equal` plays nothing. Exit 0 when `--check` holds and every line says
  `equal`.
- CMake: for each replay a test `trace_NAME`, label `replay`, that runs
  `status.py NAME --exe $<TARGET_FILE:duke3d>`. `ctest --test-dir build -L replay -N` lists
  120 tests; with `-j8` they take about two minutes, estimated from the 853 seconds.
- That the file is true is shown by `ctest -L replay` and by nothing else: `--check`,
  `--improved` and `--all-equal` read text. An acceptance command that calls one of them runs
  the tests of label `replay` as well.
- Do not fix a divergence here and do not mask it. Each one becomes an issue of M3; M3 ends
  when every line says `equal`. The pull request gives the number of lines that are not.

Tested by `tools/trace/test_status.py`, which the test `trace_tools` (M1-10) finds: `unittest`,
standard library only, no game file, no build of the port, a tree as `test_port.py` makes it
with a replay whose committed trace is short.

- `test_equal`: the stand-in writes the committed lines. `status.py NAME` prints `NAME equal`;
  exit 0 when the file has that line, 1 when the file says `NAME 5`, 1 when it has no line.
- `test_tic`: the stand-in writes them with line 5 changed: `NAME 5`.
- `test_short`: the stand-in writes 7 lines and ends: `NAME 7`.
- `test_check`: exit 0 on a true file; exit 1 with a line missing, with one too many, with two
  in the other order, with `NAME x`, and with a tic that is not below `TICS`.
- `test_improved`: in a git repository the test makes in its temporary directory, after it
  dropped git's variables as `tools/check/gitenv_test.sh` does: exit 0 when one tic rose and
  the rest is as in `BASE`; 1 when nothing changed; 1 when one rose and one fell; 1 when
  `equal` became a tic; 2 when `BASE` has no file.
- `test_all_equal`: exit 0 when every line says `equal`, 1 with one tic.
- `test_write`: with two replays, the file holds their two lines in the corpus's order; when
  the stand-in of the second cannot be started, exit 2 and the file is as before.

Settled from what its author raised (pull request 181):

- "The replays of the corpus" are the lines of version 1.5 with an `@` in their name: every
  replay today. The CMake loop and `--check` read them so; M8-01 widens both.
- `--improved` looks at the file as `--check` does before it asks git: a file that fails
  `--check` gives exit 1 also where `BASE` has none.
- `--write` prints each line as its replay ends. `main` of `port.py` leaves TERM, HUP and
  INT blocked when it returns, which a process that ends there never sees: `--write`, which
  calls it once for each replay, puts the mask back after each call.
- `test_write`, "cannot be started": the port's file is missing, which is the one case
  where `port.py` exits 2. The stand-in of the test removes its own file. A file that is
  there and cannot be run ends `port.py` with a traceback and exit 1 (M1-10), not here.
- The label is `replay`. `ctest -L` takes a pattern, so a label `replays` would be found
  too: no check tells them apart.
- Not tested: a line of `BASE` that is gone, for `--improved`; that git runs without its
  variables; the usage errors of `status.py`; a signal during `--write`.
- Measured by the author on the port of `a9e4896`: `--write` takes about 650 seconds, the
  120 tests with `-j8` about 110, the acceptance command about 185 from a clean tree. 72
  lines are not `equal`, the 72 the review of M1-12 counted.

Seen by its review, left as it is (pull request 181):

- The file holds for the SDL3 port too: `--write` with the port of the merged tree gives
  the committed bytes, 48 lines `equal` and 72 not.
- Two breaks no test sees: `status.py` no longer hands `--exe` to `port.py`, and a tic
  taken by `isdigit` where the code asks for decimal digits without a leading zero. The
  acceptance command configures in `build`, where the port `port.py` takes by itself is
  the same file: the first shows only once a second build directory stands beside it (M3).
- The count of 120 tests and the `--exe` of the CMake line are held by no check: read with
  `ctest -N` and `ctest --show-only=json-v1`.
- `--check` takes a file with CRLF line ends or without its last newline. `--write` writes
  neither.
- `status.py NAME` with a 1.5 line that is no replay plays it and exits 1 for want of a
  line.
- No workflow runs the label `replay`: the file is held true by the acceptance commands
  that name the label.
- Durations beside other runs: the acceptance command 182 to 193 seconds, `--write` 849.

Not here: the 1.4 and 1.3D lines (M4, M8); a line for a demo of the project's own (M3-02).

## M1-28 The boot floppy check of two runs at once

- Kind: non-simulation
- Depends: M1-25
- Traces: unchanged
- Acceptance: `sh -c 'echo stand-in: the drafting agent of this issue writes the command; exit 1'`
- Runs on: data

Not brought to standard. Known, by the drafting agent of M8-01 on a local trial on `2df58a3`,
2026-12-28: three `sh tools/oracle/regen.sh --only PREFIX` started in one instant in one tree ended
in 5 seconds with exit 1, `sha256sum:` and the path of `build/dl/chk.KERNEL.SYS` with
`No such file or directory`, then `mkboot: KERNEL.SYS sha256 differs`, and wrote nothing; started 30
seconds apart, none failed. `tools/oracle/mkboot.sh --check` copies each file out of the image to
`build/dl/chk.NAME` after an `rm -f` of that path (`tools/oracle/mkboot.sh:45-47`), and `regen.py`
runs it at its start (`tools/oracle/regen.py:192`): two checks at once in one tree share those
files. The oracle workflow runs one `regen.sh` and is not touched by it.

Missing: the failure made at will (two checks at once, by a test with no emulator); the change (a
directory of its own for each check, or a lock); the acceptance command; the breaks.
