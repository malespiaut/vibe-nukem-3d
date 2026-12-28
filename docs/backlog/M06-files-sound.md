# M6 Files, sound and input

Exit test: `sh -c 'ctest --test-dir build -L "files|sound" --output-on-failure && ctest --test-dir build-san -L hostile --output-on-failure && python3 tools/oracle/control.py 1.5'`

Savegames and the config file go both ways between the port and the DOS EXE. The game plays sound
through the original mixer and music through the original OPL driver, and the calls it makes and
the OPL registers it writes are those of the EXE. Mouse and joystick are scaled as MACT does. A
damaged or hostile file ends with a message, not with a fault.

Not covered by this exit test and stated as not proven: that the mixed samples are bit-equal to a
Sound Blaster's output.

## M6-01 The oracle saves at a chosen tic

- Kind: non-simulation
- Depends: M5-01
- Traces: unchanged
- Acceptance: `sh tools/oracle/savetest.sh 1.5/demo1 600`
- Runs on: data

`tools/tracespike/dossave.py` makes the EXE save by sending keys to a free-running guest, so the
tic varies, and the menu offers no save while a demo plays (2003: `MENUES.C:1768-1798`, the main
menu; `MENUES.C:1946` picks the in-game menu only in `MODE_GAME`). At
the `domovethings` breakpoint of tic N the harness calls `saveplayer` itself: find it in the EXE,
confirm from its first instructions that the slot arrives in EAX, push the return address, set
EIP. The guest writes to a disk image (QEMU's directory drive aborts when the guest creates a
file). `savetest.sh` saves twice at the same tic and passes when the two files are byte-identical
and the trace of the run equals the reference. If the EXE cannot save this way, or the files
differ, report which decoded section differs and stop. The port saves at a tic with `DN3D_SAVE=TIC`.

## M6-02 The port writes the DOS savegame format

- Kind: fix
- Depends: M6-01, M3-09
- Traces: unchanged: file format only
- Acceptance: `python3 tools/save/compare.py 1.5/demo1 600`
- Runs on: data

2003 `MENUES.C` `saveplayer`: Ken's `dfwrite` records, structures packed to one byte, `script[]`
whole with pointers as byte offsets after one flag byte per word (`MENUES.C:586-599`). The tree
writes host structures (`G/menues.c:372-378, 398-399, 636-646, 730-732`). `tools/save/compare.py`
decodes the port's save and the EXE's save of the same tic (decoder: `tools/tracespike/savdec.py`)
and compares section by section, with the masks of the trace format for the fields drawing writes.
Each record has a compile-time size check.

Known since M3-09 was brought to standard: the ten lines of `Game/src/menues.c` that tell a
script address from a number use `SCRIPT_BASE` since M3-09, and no test ran them: this
issue's comparison is their first. The lines of `actorscrptr[]` and `animateptr[]` kept
their host casts. A number of a CON file that lies in the range of the addresses of the
oracle's run and not in the port's, or the other way, gives a file that differs (M3-09, "The
base"): none is in the 1.5 CON files.

Known since M3-13 was brought to standard: M3-13 takes the clearing of `FIX_00058` out of
`loadboard`, so `saveplayer` reads `actorscrptr[PN]` for slots of `sprite[]` that hold the CON
compiler's label text (`G/menues.c:688`, `714`), as on DOS (`RECON: MENUES.C:773`, `799`). No
test saves a game yet. This issue says what the EXE reads when `PN` lies beyond
`actorscrptr[]` and reproduces it by explicit code that cites the address.

Known since M3-19 was brought to standard (2026-12-27), not looked into: `domovethings` has a block
the 1.5 source does not have, the `savetemp` copy under FIX_00058 (hunk a022a6ef1ae89691 of
`G/game.c`, left not allowed). Without it `saveplayer` writes tile data that was never drawn. This
issue says whether the original has that state and what the port writes there.

Known since M3-40 was brought to standard (2026-12-28): M3-40 gives the tile arrays the source's
names, and the hunk of the `savetemp` block, a022a6ef1ae89691 above, is dd1b7513d85fdc9e once M3-40
is merged: its third line is then
`+ savetemp ( "duke3d.tmp" , waloff [ MAXTILES - 1 ] , 160 * 100 ) ;`.

Known since M3-45 was brought to standard (2026-12-28): M3-45 makes `MAXTILES` 6144, the value of
the 1.5 and 1.4 builds, so `saveplayer` and `loadplayer` write and read 6144 bytes of `actortype`
and 24576 bytes of `actorscrptr` (`G/menues.c:356`, `373`, `640`, `675`), the counts of
`RECON: MENUES.C:390`, `419`, `726` and `761`. The 24576 bytes are still the start of an array of
host pointers of 8 bytes each, not 6144 offsets of 4: this issue's.

## M6-03 The port loads a DOS savegame

- Kind: fix
- Depends: M6-02
- Traces: unchanged: file format only
- Acceptance: `python3 tools/save/resume.py 1.5/demo1 600`
- Runs on: data

`tools/save/resume.py`: the port loads the EXE's save of tic N and writes one trace line; it equals
line N of the reference trace. The reverse, the EXE loading the port's save, with the oracle.

Known since M3-32 was brought to standard (2026-12-27): the music after a load. In `loadplayer` the
tree sets `music_select` under `if(music_changed == 0)` (`G/menues.c:454` on `883d150`). The source
has that `if` inside `#if (APPVER_DN3DREV < AV_DR_DN3D15)` (`RECON: MENUES.C:525-529`), which the
1.5 build does not take: 1.5 sets `music_select` whether or not the music had been changed
(`RECON: MENUES.C:530`). No test loads a game before this issue, so the line is this issue's.

## M6-04 1.4 savegames

- Kind: fix
- Depends: M6-03, M4-01
- Traces: unchanged: file format only
- Acceptance: `sh -c 'python3 tools/save/compare.py 1.4/demo1 600 && python3 tools/save/resume.py 1.4/demo1 600'`
- Runs on: data

`RECON: MENUES.C` has 3 conditional lines in `loadplayer` and 2 in `savetemp` between 1.4 and 1.5.
Branch on the version, citing the 1.4 EXE.

Known since M3-09 was brought to standard: `SCRIPT_BASE` is the link address of `script[]`
in 1.5; `tools/oracle/addr/1.4.json` has `0x13d128` for 1.4. The base changes no play; it
shows in a savegame of a CON file with a number in the range (M3-09, "The base").


## M6-05 DUKE3D.CFG both ways

- Kind: fix
- Depends: M2-08, M5-02
- Traces: unchanged: file format only
- Acceptance: `ctest --test-dir build -L files --output-on-failure`
- Runs on: data

The port reads a `DUKE3D.CFG` written by the original `SETUP.EXE` and writes one the EXE reads with
the same settings. Test: the oracle starts the EXE with the port's file and reads the settings back
from its memory. Keys xDuke added are not written. CTest label `files`, which also runs M6-02 to
M6-04.

Known since M3-11 was brought to standard (2026-12-20), seen once by its drafting agent and
not looked into: with the line `PlayerName = DUKE`, no quotes, in `[Comm Setup]`, the name is
not read and the port ends with SIGSEGV at exit, in `CONFIG_WriteSetup` under `SCRIPT_Free`
(exit status -11); with the name in quotes it exits 0. What the EXE does with that line is
not known.

Known since M5-02 was brought to standard (2026-12-20). The defaults of `CONFIG_SetDefaults`
are not the source's (`RECON: CONFIG.C:274-293`): `G/config.c:224` and `225` have `FXVolume =
220` and `MusicVolume = 200` where the source has 192 and 128 (`CONFIG.C:280`, `281`);
`G/config.c:248` has `ud.crosshair = 1` where the source has 0 (`CONFIG.C:290`); and
`G/config.c:239` sets `ud.brightness = 16`, which the source's function does not set (the
EXE's palettes equal the port's with `ScreenGamma = 0`). The tree's function has other
lines the source's has not (223, 226, 227, 231, 232, 237, 240 to 243 and 251 to 272 of
`50294ad`); the drafting agent of M5-02 listed them and looked into none. Brightness
and crosshair reach the frames: `frame_config` of `tools/trace/port.py` (M5-02) adds the keys
`ScreenGamma = 0` and `Crosshairs = 0` to the configuration of a frame run and stands in for
the defaults. This issue makes the defaults the source's, takes `frame_config`, its two tests
and its paragraph of the module docstring out, and writes `tests/selfframes/` again: the
committed self frames were drawn with the port's defaults.

Known since M3-31 was brought to standard (2026-12-27): the switch `-u` without digits. After
`puts("Using default weapon orders.");` the source sets `ud.wchoice[0][0]` to `[9]` to 3, 4, 5, 7,
8, 6, 0, 2, 9, 1 (`RECON: GAME.C:7524-7533`: the `#else` of `#ifdef EDUKE`, which the 1.5 build does
not define), so that `CONFIG_ReadSetup`, which runs later and reads the keys `WeaponChoice0` to `9`
only where the first two numbers are 0 (`RECON: CONFIG.C:636-654`), leaves the order of the config
unread. The tree has the `puts` and no assignment (`G/game.c:7464` on the tree M3-30 leaves): with
`-u` alone it reads the config's order. This issue puts the ten lines back, with a test that starts
the port with `-u` and a config.

Known since M3-33 was drafted (2026-12-27), not looked into. A PlayerName of 81 characters or more
in the configuration, and a value without quotes: the 1.5 EXE stops in `SCRIPT_GetString` (EXE 1.5
0xa349c-0xa34a1 and 0xa347a-0xa3486, each a call of `Error`, 0xa175c); the tree's `SCRIPT_GetString`
(`G/scriplib.c`) takes a value of up to about 111 characters, and M3-33 leaves that as it is. The
drafting agent played a PlayerName of 81 letters under the emulator: `tools/oracle/dostrace.py`
exits 1 after 127 s at its wait for the first `domovethings()` (`dostrace.py:247`) and writes no
trace, which fits a stop at `Error`; the tool shows neither the message nor the exit, so this issue
needs a way to see the EXE leave.
`SCRIPT_PutString( scripthandle, "Comm Setup","PlayerName",myname);` (`G/config.c:883`) has no line
in `RECON: CONFIG.C`. What `Error` prints, and whether its shutdown function writes the
configuration, was not read.

## M6-06 Sound calls of the EXE, per tic

- Kind: non-simulation
- Depends: M1-04
- Traces: unchanged
- Acceptance: `sh tools/oracle/regen.sh --check --sound`
- Runs on: data

With sound on (`FXDevice` Sound Blaster, QEMU `-device sb16`), break at the entry of the audio
library calls the game makes (`FX_PlayVOC3D`, `FX_PlayWAV3D`, `FX_StopSound`, `FX_Pan3D`, `MUSIC_PlaySong`
and the rest; find them in the EXE) and log `TIC call arguments`. `tests/sound/NAME.txt` for the
three 1.5 demos. `rand()` picks the pitch (2003: `SOUNDS.C:360-472`): set its state at tic 0 so the
log repeats, and prove it repeats.

## M6-07 Sound state the simulation reads

- Kind: fix
- Depends: M1-10, M2-09, M6-06
- Traces: may change: with sound on, `T1`, `T2`, `T5` of `MUSICANDSFX` sprites stop being masked and must equal DOS
- Acceptance: `sh -c 'sh tools/oracle/regen.sh --check && ctest --test-dir build -L "retail|sound" --output-on-failure'`
- Runs on: data

Simulation code reads `Sound[].num` on 20 lines and voice state on 11 (evidence 1c, "Sound and the
simulation"). Remove `FIX_00041` (opponents' sounds). Add sound-on reference traces
(`1.5/demoN+sound`) with the three `MUSICANDSFX` fields unmasked, and make the port equal: it must
keep the same per-sound counters as the EXE whether or not a device plays them. The port's log of
sound calls equals `tests/sound/NAME.txt`. CTest label `sound`.

## M6-08 The original mixer on the game thread

- Kind: non-simulation
- Depends: M2-09, M2-11, M6-07
- Traces: unchanged
- Acceptance: `sh -c 'ctest --test-dir build -L "unit|sound|retail" --output-on-failure && python3 tools/check/layers.py'`
- Runs on: data

The Apogee sound code of the 2003 release mixes on the game thread, advancing with game tics; SDL's
audio thread only copies finished samples from a fixed ring (`plat_audio.c`). No allocation after
start-up, no lock held while mixing. Unit test: a known VOC through the mixer at two pitches and
two pans gives the checksums the test names; with `DN3D_UNTIMED` the samples produced per tic are
the same every run.

Known before it starts: above its last include, `tests/unit/test_sound_off.c` says that the
game headers `music.h` includes bring in `<assert.h>`. Since M2-17 none does (seen by its
review). The comment goes with that file, or is corrected, here.

## M6-09 OPL music

- Kind: non-simulation
- Depends: M6-08
- Traces: unchanged
- Acceptance: `ctest --test-dir build -L sound --output-on-failure`
- Runs on: data

The original AdLib music driver of the 2003 release on Nuked OPL3 (one unmodified LGPL file). The
oracle logs the EXE's writes to ports 0x388 and 0x389 with their tic for one song
(`MusicDevice` AdLib, QEMU `-device adlib`); find how QEMU can log them, and if it cannot, stop and
say so. `tests/sound/opl-NAME.txt` holds the register writes in order; the port's are equal.
No General MIDI output.

## M6-10 Mouse and joystick scaling as MACT

- Kind: fix
- Depends: M2-06, M1-03
- Traces: unchanged: a demo holds inputs after scaling
- Acceptance: `python3 tools/oracle/control.py 1.5`
- Runs on: data

MACT has no source. Disassemble `CONTROL_GetInput` and what it calls in the 1.5 EXE, put the
listing in the pull request, and write the port's routine from it. `tools/oracle/control.py`: at
the routine's entry the harness writes 20 seeded sets of mouse and joystick counters into guest
memory and reads `ControlInfo` at its return; a small test program calls the port's routine on the
same 20 sets; the results are equal.

Found by M2-06, owned by nothing yet, settled when this issue is brought to standard (here or
in an issue of its own): the keyboard handler of MACT. How it maps the 0xE0 and 0xE1 sequences
and Pause, the size of the character queue and what a full one does, when `CONTROL_GetInput`
updates the button states, and whether `KB_FlushKeyboardQueue` and `CONTROL_ClearButton`
clear `KB_KeyDown`. The tree reads `KB_KeyDown` through `ACTION()` (`G/control.c:89`) where
the original reads the button states (`RECON: MACT/CONTROL.H:49`), and `KB_Getch` gives the
last scan code behind one flag where `RECON: KEYBOARD.H:182-185` describes a queue.

## M6-11 Damaged and hostile files

- Kind: non-simulation
- Depends: M2-08, M3-02
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build-san -S . -DDN3D_SANITIZE=ON && cmake --build build-san -j && ctest --test-dir build-san -L hostile --output-on-failure && ctest --test-dir build -L "retail|replay|own" --output-on-failure'`
- Runs on: data

Maps, demos, savegames and CON files come from the internet. The original loaders trust every
count and index; on DOS a bad one overwrites memory. The port cannot reproduce that, so it refuses
such a file.

- `Game/src/validate.c`, new code: before an original loader runs, check the file's structure:
  counts within the arrays, indexes within the counts, lengths within the file, compressed records
  that expand within their buffer. A file that fails is refused with a message. The loaders
  themselves do not change.
- Refuse only what would make the port read or write outside an array. Every map, demo and CON
  file of the four versions must pass: that is the `retail` and `replay` labels still equal.
- `DN3D_SANITIZE` is a CMake option for the address and undefined-behaviour sanitizers.
- CTest label `hostile`, sanitizer build: 100,000 seeded mutations (truncation, bit flips, counts
  set to their limits) of a project-made map, a project-made demo and a savegame of it; each one
  plays or is refused, none faults. `tools/trace/mkmap.py` writes the project's map: one square
  room, format version 7 (`KEN: BUILDINF.TXT`).
- CON files: run the same mutations on a small project-made CON. If the original compiler faults,
  list the places in the pull request; do not change it here.

## M6-12 Screen capture as the original writes it

- Kind: fix
- Depends: M2-15, M5-02
- Traces: unchanged: a capture writes a file and no simulation state
- Acceptance: `ctest --test-dir build -L capture --no-tests=error --output-on-failure`
- Runs on: data

Found by M2-15. F12 in the original writes a PCX file, `duke0000.pcx` and up
(`RECON: GAME.C:6654-6666`; `KEN: ENGINE.C:2607-2731` is a later engine's `screencapture`). The
tree writes a BMP, under a name `takescreenshot` (`G/game.c:10590`) takes from `tempbuf` and not
from the string it builds (10645, 10651). Whether the 1.5 EXE's routine is the one of `KEN:` is
read from the EXE. CTest label `capture`: the port and the EXE under the oracle capture the same
frame at a tic boundary, as the frame test holds it, and the two files have the same sha256. A
capture is game data: only its checksum is committed.

## M6-13 The library functions of global.c

- Kind: fix
- Depends: M3-30
- Traces: unchanged: expected, not measured; the draft says which of the functions a corpus play runs
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -L "retail|replay|own|unit" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Not brought to standard; the command is a stand-in. `RECON: GLOBAL.C` holds no function;
`Game/src/global.c` holds 28, which M3-30 takes out of the comparison of `converge.py` with a unit
list, and seven lines that serve them, which M3-30 leaves not allowed (the hunk
`(file) 2f3384fcb4b5b33b`: `#error`, four `#undef`, `ApogeePath`, `shutdown_func`). M3-30 lists the
28 under "What the tree has": 12 that the headers of the Apogee library declare
(`RECON: MACT/UTIL_LIB.H`, `MACT/FILE_LIB.H`), `FindDistance2D` and `FindDistance3D`, which M1-08
read in the EXE, and 14 that no header of `RECON: MACT/` names.

What the draft needs:

- for each of the 12, the routine in the 1.5 EXE (the library comes without source: AGENTS.md
  section 3) and what the tree's function does that the routine does not;
- for each of the 14, who calls it (15 of the 28 are named in no `.c` file but `global.c`; M3-30
  says which) and, where nothing does, that it goes;
- where the functions that stay belong: `global.c` equals `RECON: GLOBAL.C` only when it holds no
  function, so they move with the seven lines to a file of their own, and the hunk and the unit list
  of M3-30 go.
