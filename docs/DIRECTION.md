# Direction

Outcome of the planning session of 2026-12-04. The owner accepted every decision below. Lines marked
**my call** were chosen by the planning agent inside an accepted decision and are open to reversal.
Measurements are in `docs/evidence/README.md`; section numbers such as (1c) refer to it. The rules
that follow from this file are in `AGENTS.md`.

Changed on 2026-12-05 at the owner's request: version 1.4 is supported, after its data was replaced
and measured (1e), and a reconstruction of the 1.3D game code is used as a guide (1f).

## Goal

A port in the spirit of Chocolate Doom: behaviour identical to the original DOS game, bugs included,
for v1.3D, v1.4 and Atomic v1.5. 64-bit clean. Builds and runs on Linux, macOS and Windows with modern
CMake. GitHub Actions builds, packages and attaches binaries to the release page for every git tag.
Source refactored for readability. LAN and internet multiplayer restored the way Chocolate Doom did
it. Unit tests where they earn their place. Only AI agents write the code.

## Ground rule

The original DOS executables are the specification.

| Source | Tag in citations | Standing |
|---|---|---|
| `DUKE3D.EXE` registered 1.3D, 1.4 and Atomic 1.5 (checksums in `tools/ci-runner/preflight.sh`) | `EXE 1.5 0x...`, `EXE 1.4 0x...`, `EXE 1.3D 0x...` | The specification. Decides every disagreement. |
| 3D Realms source release, 2003 | `2003:` | Text of record for 1.5 game code. |
| Ken Silverman's Build release | `KEN:` | Text of record for the engine. |
| gamesrc-ver-recreation | `RECON:` | The only source that rebuilds the 1.4 and 1.5 game EXEs (1b). Target text when files converge; its conditionals are the text of 1.4. |
| abedegno/duke3d-1.3d | `R13:` | A guide to the 1.3D EXE. Agrees with it wherever checked; its rebuild cannot be repeated, and `GAME` and `moveeffectors` are not linked from its C (1f). Says where to read the EXE; decides nothing. |
| This tree (`Game/`, `Engine/`) | `G/`, `E/` | Running baseline. Its reading has no authority. |
| Any other port | none | No authority. |

Every 1.3D behaviour comes from the 1.3D EXE and its data. `R13:` says where to look.

## Decisions

### Licensing

One static binary. Engine files stay in a directory of their own under Ken's licence, with his
notices restored. Everything else is GPL v2 or later. New code carries a written linking exception,
as EDuke32 does. Nuked OPL3 stays a separate file under LGPL 2.1 or later. All three licence texts
ship. A dynamic engine library was considered and rejected: it changes neither the GPL side nor
Ken's terms, and costs import declarations across the simulation headers. This is a reading, not
legal advice. A release that contains the engine cannot be sold or put on physical media.

### CI

- GitHub-hosted runners: builds on three OSes, packaging, unit tests, master-server tests, and trace
  tests on shareware 1.3D, which CI downloads at run time (its licence lets free sites offer it).
- Local runner `dn3d-data` (`tools/ci-runner/`): every test that needs retail data, on the EXE or on
  the port. Retail data never reaches the repository or GitHub's machines.
- The repository is public, so the runner is a throwaway rootless container per job, with
  `gamefiles/` read-only, and refuses to start unless outside pull requests wait for approval.

### 1. Starting point

Keep this tree as the running baseline, with the original sources as the text of record. The tree
plays all three 1.5 demos in step with the EXE once three departures are fixed (demo cameras that
do not turn, `FindDistance2D`, an uninitialised local in the SIDEBOLT code; 1c), so it is a working
start. It is not evidence of anything.

### 2. Faithfulness against readability

Priority order, higher wins:

1. Per-tic simulation state equals the DOS EXE of that version, bugs and undefined-behaviour
   results included.
2. Files the original reads and writes: demos in both directions, savegames, config, CON quirks.
3. What the player sees and hears at 320x200.
4. Defined behaviour on 64-bit: an original bug is reproduced by explicit, named code that cites
   the EXE address, never by luck of compiler or memory layout.
5. Readability (the rulebook).
6. Performance.

Proof per kind of change:

| Change | Proof it must carry |
|---|---|
| Refactor of simulation code | Traces identical on the whole corpus, and every changed line executed by at least one corpus demo. A line no demo reaches gets a demo first. |
| Fix toward vanilla | A corpus demo that diverged from DOS before and matches after. If no demo can reach it, the EXE address and disassembly go in the pull request. |
| Non-simulation code | Traces unchanged, plus its own test. |
| Rename-only or format-only | Byte-identical compiled code before and after. |

Simulation files are first made equal to the reconstructed 1.5 source, and only then refactored.

**My call**, what "equal" means: the target text is gamesrc-ver-recreation's 1.5 code. A file has
converged when its diff against that text holds only hunks on a committed allowlist, each with one
of these reasons: fixed-width type spelling, 64-bit pointer storage, explicit reproduction of an
original bug (priority 4), a call into the platform layer, a 1.3D branch (decision 5). Every other
departure in `docs/evidence/1a-departures.md` goes away with convergence.

Why the proof is this strict: the three shipped 1.5 demos execute about half of the simulation code
(`actors.c` 49%, `moveeffectors` 26%), and a build that matched all 9,879 tics still held four
other known departures (three deleted `IFMOVING` statements, one changed precedence) that no demo
executes (1c). The corpus is therefore the shipped demos, their input streams replayed on other
maps (the EXE accepts this, 1c), and demos added to reach uncovered lines.

**My call**, where the corpus lives: shipped demos stay in `gamefiles/`. Replays on other maps are
derived from them at test time and not stored. Demos the project makes itself hold only its own
inputs and are committed. Reference traces from the DOS EXE are text checksums, not game data, and
are committed, so a port-side test needs no emulator. The oracle job on the local runner
regenerates them and fails if they differ.

### 3. Rulebook

Authority: faithfulness rules, then the owner's coding conventions, then Tiger Style, then
Wellons's style. The rules themselves are in `AGENTS.md`. What was decided against the first draft:

- **C17, not C99.** The rulebook needs `_Static_assert` and `_Noreturn`. `-std=c17 -Wpedantic`, plus
  two GNU attributes (printf format, must-use result) behind macros in one header.
- **GCC and Clang only, `-fwrapv -fno-strict-aliasing`. No MSVC.** `krand()` relies on signed
  overflow, and MSVC has no documented equivalent.
- **One simulation side effect per statement.** The result depends on the compiler today: a clang
  build diverges from DOS at tic 59 of DEMO1 because C leaves argument order open and 27 lines pass
  several `krand()` calls to one call. Forcing the EXE's order makes clang match on all 9,879 tics.
- **Names:** rename by default. A name stays if it is data the game reads (CON keywords, config
  keys, file names, switches), or while its file has not converged on the 1.5 source.
- **Limits:** 70 lines per function is hard in new code; in original code the count may only fall.
  A rough count in the planning session found 138 of 823 functions over the limit; it is not in the
  evidence file, and a script in the first milestone sets the real baseline.

### 4. Networking

The simulation and what it consumes stay vanilla. Everything that moves bytes is new.

| Part | Verdict |
|---|---|
| `domovethings()` and below, the input struct and ring, local input building, prediction, the sync byte and its message, `.DMO` recording of netgames | untouched |
| `mmulti.c`, ENet, `getpackets()`, master/slave and peer modes, xDuke packet types | removed |
| Relay server that never simulates: in-process for the host, standalone when dedicated | new |
| Loopback and UDP transports behind one interface; own UDP module, no SDL_net | new |
| Reliable channel for chat, RTS, new game and quit; handshake with version and data checksums; LAN discovery by broadcast; resend windows and clock sync | new |
| Master server, in this repository, in C, sharing the game's packet code | new |

- Written to Chocolate Doom's design (`docs/evidence/chocdoom-net.md`), not copied from it.
- Master server: registration every 30 seconds, query-back before listing, server list, NAT hole
  punching. It faces the public internet, so it has fixed-size tables, a per-address rate limit,
  and sends no reply larger than the request until the asker echoes a token. The owner runs it.
  Release binaries default to `master.vibe-nukem-3d.org`, with a switch to name another.
- Loss test: clients and server talk through a seeded proxy that drops, delays, reorders and
  duplicates packets. It passes when all clients' traces are equal, and equal to the DOS EXE
  playing a `.DMO` of the same inputs.

### 5. Versions

One binary. The version comes from the checksums of the game data, with a switch to override.

| Version | Verdict | Why |
|---|---|---|
| Atomic 1.5 | in, first | oracle and baseline both proven; source exists |
| 1.4 | in, with 1.5 | oracle proven; the 1.5 code equals the 1.4 EXE on its three demos; RECON has its text; one known simulation difference (1e) |
| Registered 1.3D | in | oracle proven; every difference must come from the binary |
| Shareware 1.3D | in, with registered 1.3D | same code plus a switch; the only data public CI may use |
| Shareware 1.1 | out | older code, other demo format, nothing known |

**My call**, how 1.3D and 1.4 code is shaped: run-time branches on the version inside the shared
files, each citing the EXE address of that version, added to a file only after it has converged on
1.5.

**My call**, 1.4 data: the install puts CON files beside the EXE that are not the GRP's, and the EXE
runs either set (1e). The corpus plays the 1.4 demos with both.

**My call**, size of 1.3D: `R13:` differs from the 1.5 text in several hundred hunks of the
simulation files (1f), so the 1.3D milestone is cut by function, not by file, and each issue ends
on the 1.3D demos' traces.

### 6. Sound, video, input

SDL3 alone, pinned by hash, built from source by CMake and linked statically.

| Part | Verdict |
|---|---|
| Timing | The 120 Hz clock comes from SDL's monotonic clock, read at fixed points of the loop. No callback touches game state. |
| Video | Ken's software renderer draws 8-bit frames as on DOS; SDL converts the palette and scales to 4:3. Default 320x200; vanilla's VESA sizes allowed; pixel proof at 320x200 only. |
| Digital sound | The original Apogee mixer from the 2003 release. It advances with game tics on the game thread; SDL's audio thread only copies samples. |
| Music | The original OPL driver on Nuked OPL3. No General MIDI output. |
| Input | SDL events become DOS scan codes and mouse and joystick deltas; scaling follows MACT, read from the EXE. |
| Config | `DUKE3D.CFG` keeps its format, so a vanilla file loads. |

### 7. Non-goals

- Play with DOS machines (IPX, serial, modem); more than 8 players.
- Shareware 1.1, NAM, WW2GI. Add-ons are not blocked and not tested.
- MSVC, 32-bit hosts, big-endian hosts: refused at compile time.
- Renderer changes: OpenGL, true colour, widescreen, sizes outside vanilla's list.
- Music other than OPL.
- Everything xDuke added (console, cvars, built-in key and video menus), unless a modern OS needs it.
- Fixes of vanilla bugs and new options, even off by default.
- EDuke CON extensions, hi-res packs; other ports' demos, savegames and netplay.
- `BUILD.EXE`, `EDITART.EXE` and the other shipped tools.
- Performance work; mobile, console and web builds.
- SDL_mixer, SDL_net, ENet, the engine as a library.

A replacement for `SETUP.EXE` is not built before the first release. It is the last milestone: a
separate tool that writes the vanilla CFG format.

## What is proven

| Fact | Where |
|---|---|
| A per-tic trace of the original EXE can be taken under QEMU and repeats exactly, for 1.5, 1.4 and 1.3D | 1c, 1e |
| The tree with three fixes equals the 1.5 EXE on all 9,879 tics of the shipped demos, `hittype[]` included | 1c |
| gcc builds match; clang builds match only with the EXE's argument order forced | 1c |
| Sound and AdLib music on do not change the trace, once three sound-only fields are masked | 1c |
| A frame of the EXE can be compared pixel by pixel with the port's | 1c, pixel comparison |
| With three drawing routines modelled on the EXE's assembly and one expression restored, 94 of 95 frames are identical; the last differs by one pixel read past the end of a tile | 1c, pixel comparison |
| The tree's main menu differs from the EXE's (no PLAY ON TEN entry) | 1c, pixel comparison |
| Ten more menu and text screens of 1.5 compared: seven identical, the episode and skill menus identical once CON names are cut as in the original, the options menu is xDuke's | 1c, menus and 2D screens |
| Fades: the start-up palettes are equal in colour and order, 42 of 42 on 1.5 and 59 of 59 on 1.3D | 1c, menus and 2D screens |
| The tree on the 1.3D data against the 1.3D EXE, one frame: background and palette equal, the main menu 4 rows off | 1c, menus and 2D screens |
| A savegame written by the 1.5 EXE decodes with the 2003 write order, and its script block equals the EXE's `script[]` | 1c, savegame |
| The 1.4 GRP differs from the 1.3D and the 1.5 one | 1e |
| The tree's 1.5 code with those fixes equals the 1.4 EXE on all 7,627 tics of the 1.4 demos, with either set of 1.4 CON files, and on 14 of 14 frames | 1e |
| 1.4 differs from 1.5 in the simulation in one known place, `spawn`, and one shipped map reaches it: the traces differ on E4L3 from tic 0 | 1e |
| Drawing and sound call the C library `rand()`, the same generator in all three EXEs; with its state held, frames that use it compare exactly | 1c, cause 6 |
| `hittype[]` has 2048 records in 1.3D against 4096 sprites | 1b |
| `R13:` agrees with the 1.3D EXE on its hash, 12 addresses and 5 facts read in the machine code | 1f |
| The local runner takes a GitHub job and passes its preflight | `tools/ci-runner/` |

## Not proven, or still open

| Item | Whose move |
|---|---|
| The oracle has not been run on the shareware 1.3D EXE; whether the shareware switch changes the simulation | first issue of the shareware work |
| Whether the DOS EXE plays a multiplayer `.DMO` that we generate | first issue of the network milestone |
| Savegames: a DOS save can be made and decoded, but not at a chosen tic, so two saves cannot be compared byte for byte yet; the tree loading a DOS save is untested | an early issue |
| No port side for 1.3D: the tree cannot play a 1.3D demo | 1.3D milestone |
| Frames not compared: logo and title screens (only their palettes), bonus screens, overhead map, the sound, parental lock and save menus, 1.3D menus other than the main one; how long a fade step is shown | renderer and menu issues |
| 1.4: menus, fades, savegames and 2D screens not compared; its sound, menu and start-up differences read in RECON, not run; packet 125 | 1.4 issues |
| 1.3D: a sprite with index 2048 or more uses the memory after `hittype[]`. **My call:** read what follows the array from the EXE and reproduce it with explicit code | 1.3D milestone |
| `R13:` was not built and no behaviour of it was compared | each 1.3D issue, by trace |
| Whether the 1.4 and 1.5 EXEs start under the oracle depends on the DOS memory layout: the CD check writes through an address the driver was not meant to get (1e). `BUFFERS=50` starts both today; the cause is not proven | whoever changes the boot floppy: run the three EXEs first |
| The CD check: 1.4 and 1.5 quit without their disc (1e). **My call:** the port behaves as with the disc present; a port cannot ask for a CD | start-up issue |
| The port's `rand()`. **My call:** one copy of the EXE's generator, apart from `krand()`, called where the EXE calls it; the frame test sets its state on both sides | renderer issues |
| Windows toolchain. **My call:** MinGW-w64 GCC through MSYS2 | CI milestone |
| What PLAY ON TEN does when chosen. **My call:** reproduce the EXE's screens, read from the EXE | menu issue |
| Reads past the end of a tile or table return whatever memory holds on DOS. **My call:** the port makes each such read explicit with a fixed value, and the frame test lists the pixels that depend on one instead of counting them | renderer issues |

## What the backlog must respect

- Trace comparison for the port exists in the repository before anything is refactored.
  `tools/tracespike/` is throwaway evidence and is replaced, not extended.
- Each milestone ends on a test no agent's judgment decides: trace equality on named demos, CI
  green on three OSes, a release artefact that plays a demo on a clean runner, a netgame that stays
  in sync under injected loss.
- Departures already found each need an issue: the three trace fixes, the four uncovered ones, the
  argument-order hoisting, the `gamestartup` script layout, the rocket launcher expression, the
  three drawing routines, the main menu, the 1.3D demo reader, the CR kept in CON names and the
  CON end-of-file cut on Unix, the pixel counter that blanks 2D screens, the options menu, the
  1.3D menu rows, the first palette write (1a, 1c), the 1.4 branch in `spawn`, the C library
  generator, the question xDuke asks about CON versions, `hittype[2048]` in 1.3D (1b, 1e). Every
  other entry of `1a-departures.md` is closed by convergence or by an issue of its own.
