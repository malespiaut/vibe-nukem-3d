# Step 1 evidence

Collected on 2026-12-04 against HEAD `e1143cf`. Detailed reports sit next to this file:
`1a-departures.md`, `1a-64bit.md`, `1b-13d.md`, `chocdoom-net.md`. The trace harness is in `tools/tracespike/`.

Notation:

- `G/` is `Game/src/`, `E/` is `Engine/src/` in this tree.
- `2003:` is the 3D Realms source release (`source/` unless `extras/` is named).
- `KEN:` is Ken Silverman's Build source release.
- `EXE 1.5 0x…` and `EXE 1.3D 0x…` are link-time addresses in that `DUKE3D.EXE` (LE object 1 based at 0x10000).

## Inputs in `gamefiles/`

| Directory | What the EXE says it is | EXE bytes | EXE sha1 | Shipped demos |
|---|---|---|---|---|
| `1.3d` | "Full Version v1.3D" | 1179131 | `a64cc5b61cba728427cfcc537aa2f74438ea4c65` | 2 (no version byte) |
| `1.5` | "v1.5 - Atomic Edition" | 1246231 | `f0dc7f1ca810aa517fcad544a3bf5af623a3e44e` | 3 (version 117) |
| `1.4` | "v1.4 - Atomic Edition" | 1240151 | `772d922b16f7b0b11305f1aa7a3fcbb534f884d1` | 3 (version 116) |
| `1.3d-sw` | "Unregistered Shareware **v1.1**" | 1076339 | `fd9af07000fb0b49262c8a235b5c0fe16b50d8e7` | 3 (9-byte header) |

Two things are not what the directory names suggest:

- `1.3d-sw` holds shareware v1.1 (files dated 1996-02-20), not shareware 1.3D.
- `1.4` holds the 1.4 EXE with a 26,524,524-byte GRP that has the 1.3D file list (339 files, 30 maps, no
  episode 4). Its own DEMO2 and DEMO3 are on episode 4 maps, so they cannot play from this install.

## 1a. Departures from vanilla in this tree

Full list with file:line for every marker: `1a-departures.md`.

- 79 distinct `FIX_000nn` ids, 127 occurrences. Ids 70, 86 and 87 exist only in a commented banner (`G/game.c:8127-8138`).
- Markers that change the simulation: 12, 13, 15, 23, 37, 40, 66, 93. Adjacent: 22, 41, 58, 80.
- Departures with no marker, in simulation code:
  - Three deleted `IFMOVING;` statements: `G/actors.c:1296, 1572, 1667` (2003: `ACTORS.C:1277, 1553, 1648`, commit `c141492`).
  - Precedence change `(32+(TRAND&63))` at `G/actors.c:1474` (2003: `ACTORS.C:1455` has `(32+TRAND&63)`, commit `fc9f072`).
  - Variables given an initial value the original leaves undefined: `l=0` `G/actors.c:1519`, `q=0` `G/actors.c:4930`, `j=0` `G/sector.c:551`.
  - Bounds guards where the original reads out of range: `G/sector.c:886`, `G/sector.c:2715`.
  - `FindDistance2D` lacks two early returns of the original MACT routine: `G/global.c:456` (found by trace, see 1c).
- Format and version handling: `BYTEVERSION` 119 with a GRP CRC block in new demos (`G/game.c:8736, 8756`); input bits 6 and 7 repurposed
  (`G/player.c:2693-2728, 1905-1912`); version chosen at run time from the GRP CRC (`G/duke3d.h:117-126`); 1.3 CON constants are
  guesses (`G/gamedef.c:1380-1477`); `MAXTILES` 6144 to 9216; savegames incompatible with DOS.
- The engine's simulation functions (`clipmove`, `getzrange`, `hitscan`, `updatesector`, `krand` and the rest) are token-identical to
  `KEN:ENGINE.C` apart from types. The game tic path matches 2003 apart from the items above.
- Networking is ENet (`E/mmulti.c`), not interoperable with DOS.
- The tree does not play the shipped 1.3D demo: with the 1.3D GRP it starts ("Con version: Looks like v13") and never reaches the
  demo, because the reader expects a version byte the 1996 file does not have (`G/game.c:8618-8640`).

## 1a. 64-bit cleanliness

Full list: `1a-64bit.md`.

- HEAD does not compile with GCC 14 or later: 130 errors in `E/engine.c`, 13 in `G/audiolib/multivoc.c`. It builds with `-fpermissive`.
- CON bytecode stores pointers in 32-bit slots: `G/gamedef.c:486, 631, 789, 843, 1020, 1101, 1588`, read back at `G/gamedef.c:1769, 1901, 2040, 2227, 2582`
  and `G/game.c:5905, 5953`. It works only when linked non-PIE with data below 2 GB.
- Renderer pointer truncation: `FP_OFF` (`E/unix_compat.h:28`) and about 30 sites in `E/engine.c` (693, 1865, 1914, 3050-3131, 4111-4262, 8220-8232, 8363-8378, 8940, 9005).
- Savegames corrupt on x86_64: 8-byte pointers written as 4-byte records (`G/menues.c:372-378, 398-399, 636-646, 730-732`); `player_struct` is 944 bytes on
  x86_64 and 932 with `-m32`.
- `G/audiolib/nodpmi.c:150-165` keeps a pointer in an `int` and frees it. `G/audiolib/multivoc.c:718` reads 8 bytes of a 4-byte field.
- Undefined behaviour the simulation depends on: `krand` signed overflow (`E/engine.c:7727`, no `-fwrapv`), `sprite[-1]` read (`G/game.c:4424-4430`, also in
  2003: `GAME.C:3942`), `bossmove` over-read (`G/game.c:9793`).
- No inline assembly remains. `E/draw.c` and `E/fixedPoint_math.h` are C.
- Measured in 1c: built `-O0`, non-PIE, the tree plays two full 1.5 demos on x86_64 in step with the DOS EXE.

## 1b. What is known about 1.3D

Full report: `1b-13d.md`.

- The 2003 `source/` is between 1.4 and 1.5 (`BYTEVERSION` 116, `VERSION "1.4"`). True 1.5 is in `extras/` (117).
- The only reconstruction that rebuilds original EXEs is gamesrc-ver-recreation. It covers the **1.4 and 1.5 game EXEs** and the 1.3D
  **Build editor**. It does not cover the 1.3D game EXE. It needs Watcom C 10.0 exactly and is not byte-identical. MACT and the DOS
  extender are not rebuilt. Its target md5 values match our 1.4 EXE (`ed82781e…`) and 1.5 EXE (`7f92da0b…`).
- No public source or reconstruction exists for the 1.3D game EXE (md5 `13012cc5…` is in no list).

Differences that only the 1.3D binary can settle. The first six were measured here:

| Item | 1.3D | 1.5 | Where |
|---|---|---|---|
| `sizeof(player_struct)` | 1362 | 911 | EXE 1.3D 0x47770 `imul esi,edx,0x552`; 2003: `DUKE3D.H` |
| `ps[]`, `ps.i` offset | 0x11bd30, +0x2d4 | 0x155bd8, +0x2de | EXE 1.3D 0x47776, 0x4777c |
| Demo header | 24 bytes, no version byte | 4 + version byte 117 + fields | `gamefiles/1.3d/…/DEMO1.DMO` offset 0 to 0x17 |
| `movestandables` frame | `sub esp,0x34` | `sub esp,0x24` | EXE 1.3D 0x27836; EXE 1.5 0x2acc6 |
| `domovethings` | 0x22170 | 0x24d10 | found through `global_random = TRAND` |
| `krand`, `randomseed` | 0x6c241, 0x251998 | 0x76455, 0x2a8ec4 | signature search |
| CON language | 98 keywords | 112 | `1b-13d.md` section 2 |
| Still unknown | `BYTEVERSION`, savegame layout, net protocol, actor, weapon and sector logic deltas, engine revision and limits, CON compiler behaviour | | |

The 1.3D demo header decodes as: `reccnt` (4), volume, level, skill, coop (1 each), multimode (2), monsters_off (2), three respawn
flags (4 each). DEMO1 is E2L8 with 7031 tics, DEMO2 is E3L3 with 11269 tics. The shareware v1.1 header is 9 bytes.

The frame-size row matters because of the uninitialised local found in 1c: its value comes from the stack, so it must be read from
each binary separately.

### Shareware 1.3D (fetched, not in `gamefiles/`)

Source: `https://archive.org/download/3dduke13SW/Files/v1.3d%20%281998%20Repack%29/3dduke13SW.zip`, 5924374 bytes, sha1
`72b832734d72c829cecaffd8d8ae0eb38995aeb3`. It holds `DN3DSW13.SHR`, a zip whose game files are dated 1996-04-24.

| Item | Shareware 1.3D | Registered 1.3D |
|---|---|---|
| `DUKE3D.EXE` | "Unregistered Shareware v1.3D", 1178963 bytes, sha1 `8f3d99cfcbdef212a02c471eadfe8683f673dd15` | "Full Version v1.3D", 1179131 bytes |
| Code object | 0x9a329 bytes | 0x9a619 bytes |
| `domovethings` prologue | one hit, 0x22430 | one hit, 0x22170 |
| Player struct size (`imul esi,edx,0x552`) | 1362 | 1362 |
| `GAME.CON`, `DEFS.CON`, `USER.CON` (loose files) | byte-identical | |
| `DUKE3D.GRP` | 11035779 bytes, sha1 `a58bdbfaf28416528a0d9a4452f896f46774a806`, 215 entries | 339 entries |
| GRP entries shared | 200 identical; 14 differ (`TILES000`-`TILES0xx.ART`, the `USER.CON` inside the GRP) | |
| Maps | E1L1 to E1L6, each byte-identical to the registered one | 30 maps |
| Demos | 24-byte header, same layout: DEMO1 E1L2 2164 tics, DEMO2 E1L6 3325 tics, DEMO3 E1L1 1582 tics | DEMO1, DEMO2 |

Its `LICENSE.TXT` lets free WWW and FTP sites offer the game. Not done: the oracle has not been run on this EXE (its addresses
are not derived), and the effect of the shareware build switch on the simulation is not established.

Chocolate Doom's master server is a separate 513-line Python script (`github.com/chocolate-doom/master-server`, GPL v2 or later).
It lists a server only after querying it back from a second socket, drops servers not refreshed for 2 hours, splits list replies
at 1400 bytes and has an address block list. It has no rate limit and no challenge.

## 1c. Trace comparison

Feasible, and done. Method: QEMU (TCG) boots FreeDOS and runs the original EXE. A hardware breakpoint at `domovethings()` stops the
VM once per tic. Guest RAM is a shared file, read while stopped. The tree gets a small dump at the same point, written in the DOS
byte layout. Sound is off on both sides. Each tic is reduced to the random seed plus CRC32 of the player struct, live sprites,
sectors and walls.

Results, 1.5 EXE against this tree:

| Demo | Map | Tics | Tree as it stands (trace hook only) | With the three scratch fixes below |
|---|---|---|---|---|
| DEMO1 | E3L11 | 2706 | tic 1 (sprites); seed lost at tic 2232 | identical, 2706 of 2706 |
| DEMO2 | E4L11 | 3936 | tic 1 (sprites); seed lost at tic 2230 | identical, 3936 of 3936 |
| DEMO3 | E4L2 | 3237 | tic 1 (sprites); seed lost at tic 1574 | identical, 3237 of 3237 |

Real divergences found, in the order they appeared:

1. **DEMO1 tic 1.** Demo cameras (SE 27) do not turn. `FIX_00013` replaced the condition with `0`: `G/actors.c:6728-6730`, 2003: `ACTORS.C:6709`.
2. **DEMO1 tic 1816.** A RECON sprite gets `xvel` 136 instead of 273. `FindDistance2D` at `G/global.c:456` lacks the original's early
   returns for a zero component: EXE 1.5 0xa41c9 to 0xa41d5. MACT has no source, so this came from the binary.
3. **DEMO2 tic 1075** (with fixes 1 and 2 in). A SIDEBOLT sprite's translucency bit differs. The original reads the local `l` before writing it
   (2003: `ACTORS.C`, SIDEBOLT1 case, `if(l&1) s->cstat ^= 2`). In the 1.5 EXE `l` is `[esp+8]` in `movestandables` (read at 0x2c598).
   That stack address is `[esp+0x3c]` in `moveeffectors`, the loop index, last written at 0x38baf with a negative value. So the low
   word is 0xFFFF at entry and the bit is set unless an earlier sprite in the same call assigned `l`. The tree forces `l=0`
   (`G/actors.c:1519`). Setting it to -1 makes the whole demo match.

Fields that differ for a reason that is not a port bug. Most are written by drawing code once per rendered frame, so they depend
on frame rate on DOS too:

| Field | Written at | Handling in the trace |
|---|---|---|
| `ps.visibility` | 2003: `GAME.C:2970-2973`, `GAME.C:5541` | zeroed |
| player sprite `yoffset` | 2003: `GAME.C:5317-5318` | zeroed |
| cloud sector ceiling panning | 2003: `GAME.C:2211-2227` (`moveclouds`) | zeroed |
| `hittype[].dispicnum` | 2003: `GAME.C:5465, 5477, 5621`, read only at `GAME.C:5599` | zeroed |
| sprite `filler` byte | never written by the game | zeroed |
| `yvel` of the demo camera (sector effector 27) | 2003: `GAME.C:2795-2796`, clamped in `displayrooms` | same clamp applied |
| `hittype[].ang` while `extra < 0` | written only on a weapon hit; before that it is leftover memory | zeroed |
| `T1`, `T2`, `T5` of `MUSICANDSFX` sprites | 2003: `ACTORS.C:1327-1329` (`T2 = SoundToggle`) and the lines after | zeroed |

The demo camera row was found the hard way: a slower DOS run skipped one frame between two tics and the trace diverged at DEMO2
tic 1467. Any earlier match on that field was timing luck.

The `filler` byte holds leftover CON label text on DOS, because the compiler parks labels in `sprite[]` (2003: `GAME.C:7108-7109`). The tree
zeroes the arrays at map load (`FIX_00058`, `E/engine.c:3194`).

Oracle checks:

- Same demo twice on DOS (1.5 DEMO1): identical, 2706 of 2706.
- A first version of the harness resumed from the breakpoint by single-stepping. When an interrupt was pending the step landed in
  its handler, the handler returned to the breakpoint, and the same tic was recorded twice (tics 34 and 1352 in one run). With the
  duplicates removed the run matched. The harness now alternates two breakpoints (entry and entry+1) and the repeat is exact.
  Lesson for the plan: the oracle needs its own repeatability test.
- 1.3D EXE: the same harness works with the 1.3D address table (no CD needed). DEMO1 (E2L8, 7031 tics) was captured three times:
  seed, sprites, sectors and walls are identical on all 7031 tics. At tic 0 all 5471 walls and 739 sectors match the map file, which
  validates the addresses. The raw player bytes differ between runs on a few hundred tics because the 1.3D `player_struct` is not
  decoded yet, so its frame-rate dependent fields are not masked. `posx` is at offset 532 as in 1.5.
- There is no port side for 1.3D: the tree cannot play the 1.3D demo (see 1a).
- Speed: DOS side about 24 tics per second of wall time. Port side 30 tics per second because playback is real time.
- The 1.5 retail EXE refuses to start without the CD (`MSCDEX` plus `D:\support\DUKE3D.IDF`), so the harness mounts the CD image.

Coverage of the shipped demos, measured with gcov on the scratch build over all three 1.5 demos (9879 tics):

| File or function | Lines executed |
|---|---|
| `G/actors.c` | 49% of 3904 |
| `G/player.c` | 50% of 2511 |
| `G/sector.c` | 37% of 1744 |
| `G/game.c` | 34% of 5665 |
| `G/gamedef.c` | 74% of 1866 |
| `E/engine.c` | 73% of 5500 |
| `moveeffectors` | 26% of 1288 |
| `moveactors` | 47% of 703 |
| `movestandables` | 50% of 498 |
| `processinput` | 61% of 975 |

The build that matched all 9879 tics still contains four known departures in simulation code: the deleted `IFMOVING;` statements near
`G/actors.c:1296, 1572, 1667` and the precedence change at `G/actors.c:1474`. None of those lines is executed by any shipped demo.
Trace equality on the shipped demos is therefore not proof that a change is safe.

Widening the corpus: a copy of DEMO1 with header bytes 5 and 6 set to 0 replays the same inputs on E1L1. The 1.5 EXE accepts it,
and EXE and scratch build agree on all 2706 tics. So each shipped input stream can be replayed on every map and skill without
writing a demo encoder.

Compiler dependence: the same scratch source was built four ways and replayed against the DOS traces.

| Build | DEMO1 | DEMO2 | DEMO3 |
|---|---|---|---|
| gcc 16.2.1 `-O0` | identical | identical | identical |
| gcc 16.2.1 `-O2` | identical | identical | identical |
| clang 23.1.5 `-O0` | tic 59 (sprites) | tic 196 (sprites) | tic 74 (sprites) |
| clang 23.1.5 `-O2` | tic 59 (sprites) | tic 196 (sprites) | tic 74 (sprites) |

Cause at DEMO1 tic 59: `G/player.c:129`, `EGS(sect,x1,y1,z1,WATERBUBBLE,-32,4+(TRAND&3),4+(TRAND&3),TRAND&2047,0,0,ps[0].i,5)`.
Three `krand()` calls are arguments of one call. C leaves their order unspecified. gcc evaluates them right to left, as the EXE
does; clang evaluates them left to right, so `xrepeat`, `yrepeat` and `ang` of eight bubbles get each other's numbers. The seed
stays equal. The tree has 27 lines with two or more `krand()` calls and 15 uses of `RANDOMSCRAP`, which passes four. Of the 27,
the demos execute 12. Chocolate Doom met the same problem and wrote `P_SubRandom` (`refs/chocolate-doom/src/doom/m_random.c:68`).

The first divergences of the other two demos are the same class: DEMO2 tic 196 is `guts()` (`G/actors.c:799`, picnums 1772, 1776,
2250, 2286) and `RANDOMSCRAP` (picnums 2392-2403); DEMO3 tic 74 is `RANDOMSCRAP` (picnums 2393-2403).

Causal check: `tools/tracespike/port-evalorder.patch` wraps `EGS` and `cansee` in macros that evaluate their arguments right to
left on any compiler. Nothing else changes.

| Build with the patch | DEMO1 | DEMO2 | DEMO3 |
|---|---|---|---|
| gcc 16.2.1 `-O0` | identical | identical | identical |
| clang 23.1.5 `-O0` | identical | identical | identical |
| clang 23.1.5 `-O2` | identical | identical | identical |

So on the code the demos execute, the argument order of these two calls is the whole difference between the compilers.

Language standard, same patched source under gcc 16.2.1:

| Mode | Result |
|---|---|
| `-std=gnu17` | builds; identical on all three demos |
| `-std=c17 -D_DEFAULT_SOURCE` | builds; identical on all three demos |
| `-std=gnu23` (this compiler's default) | `G/config.c`, `G/game.c`, `G/scriplib.c` fail: `G/scriplib.h:193` uses `bool` as an identifier |

Sound and the simulation. Simulation files read sound state: `Sound[].num` on 20 lines (`G/actors.c` 7, `G/player.c` 8,
`G/sector.c` 2, `G/gamedef.c` 3), and `issoundplaying`, `isspritemakingsound`, `FX_VoiceAvailable` or `scream_voice` on 11 lines
(`G/actors.c` 1, `G/player.c` 7, `G/sector.c` 3). The 1.5 `GAME.CON` uses `ifnosounds` 4 times and
`soundonce` 52 times. Test: DEMO1 on the 1.5 EXE with `dostrace.py --qemu-args '-audiodev wav,id=snd,path=OUT.wav -device
sb16,audiodev=snd'` and a `DUKE3D.CFG` with `FXDevice = 0`, `BlasterType = 6`, `SoundToggle = 1`, 16 bit, 22000 Hz. QEMU's recording
has sound in 89 of 107 seconds. The trace equals the no-sound trace on all 2706 tics.

Wider run: all three demos with `SoundToggle`, `VoiceToggle` and `AmbienceToggle` set to 1, and `hittype[]` in the trace. Seed,
player, sprites, sectors and walls equal the no-sound run on all 9879 tics. `hittype[]` differs from tic 1, only in `T1`, `T2` and
`T5` of `MUSICANDSFX` sprites, where `movefx()` keeps `SoundToggle`, a playing flag and a countdown. With those three masked the
runs are identical. So on these demos sound reaches no other simulation state.

`hittype[]` in the trace. 1.5 link addresses: `hittype` 0xf0888 (71 bytes per sprite, packed), `script` 0x13f0f0. Both were found
in a guest RAM snapshot (`dostrace.py --snapshot`): `hittype` by its `picnum` field against `sprite[]`, `script` by matching the
port's compiled script (12192 plain words equal, 4014 of 4015 pointer words equal after rebasing; word 0 is 0 on DOS at tic 600 and
a pointer in the tree, not explained). CON actors keep pointers into `script[]` in `temp_data`; the trace turns them into word
indexes. With `hittype[]` hashed, the scratch build still equals DOS on all three demos (9879 tics).

Limits of what was compared: globals other than these are not hashed, and 1.3D traces carry no `hittype[]` (its addresses are
not derived). Only single-player demos exist, so nothing here exercises net sync.

Fallback if the emulator route ever fails (it did not): build the 1.4 and 1.5 EXEs from gamesrc-ver-recreation with Watcom C 10.0,
add the dump there, and run them under any DOS emulator. This gives no oracle for 1.3D.

### Pixel comparison

Method. A frame depends on the simulation state, on the clock, and on a little state left by earlier frames. Both sides remove the
last two, then draw:

1. At the entry of tic N, hold the clock at that tic's boundary (`totalclock = lockclock + 4`). On DOS the harness masks the timer
   interrupt at the interrupt controller; the scratch build skips its timer sampling. Interpolation is then 0 on both sides.
2. Reset what earlier frames left: `lastvisinc = 0`, `cloudtotalclock = totalclock`, cloud ceiling panning 0.
3. The clock is held, so the game redraws the same state. Take the second frame; the first one settles `visibility`.
4. DOS: read the 64000 palette indexes at 0xA0000 and QEMU's screen dump after `nextpage()` returns to `playback()`.
   Scratch build: dump the frame buffer and the last palette at the same point. `framediff.py` compares indexes, then colours.

1.5 link addresses used: `totalclock` 0x2aa1ac, `lockclock` 0x185ce8, `lastvisinc` 0x18c200, `cloudtotalclock` 0xd8374, the call
to `nextpage()` in `playback()` 0x239f6.

Results on 27 frames (9, 10 and 8 from DEMO1, DEMO2, DEMO3):

| Check | Result |
|---|---|
| DOS against a second DOS run | 27 of 27 identical, indexes and displayed image |
| Traces with capture against traces without | identical on all 9879 tics, DOS and scratch build |
| Palette entries in use | equal in all 27 frames |
| Scratch build against DOS, first run | 13 identical; DEMO1 tics 1800 and 2600 differ by 5905 and 5800 pixels |
| After restoring one expression (below) | 15 identical, 11 differ by 1 to 7 pixels, 1 by 162 pixels on one row |

Departure found: `G/player.c`, `displayweapon`, rocket launcher: the tree has `sintable[(768+(((*kb)<<7)&2047))]` where the
original has `sintable[(768+((*kb)<<7)&2047)]` (2003: `PLAYER.C:1420`). The tree's form reads past the 2048 entries of
`sintable[]` while the launcher fires. Drawing code only, so no trace can see it.

Not traced: the remaining differences (1 to 7 scattered pixels; one full row of the view off by one shade at DEMO1 tic 300). They
repeat exactly from run to run. The tree draws with a C translation of Ken's assembly (`E/draw.c`), which is the first suspect.

Limits: frames of `playback()` only (no menus, no 2D screens, no palette fades in these 27 frames), 320x200, 1.5 only.

## 1d. Constraints

Licences in play:

| Part | Licence | Evidence |
|---|---|---|
| Duke game code | GPL v2 or later | 2003: `README.TXT:13`, `GNU.TXT`, file headers (`GAME.C:1-25`) |
| Build engine | Ken Silverman's licence | `KEN:BUILDLIC.TXT` |
| Audiolib (Jim Dosé) | GPL, shipped in the 2003 release | headers in `G/audiolib/` |
| MACT (scriplib, control, keyboard, util_lib) | no source released, only `.LIB` | this tree has rewrites |
| ENet | MIT | `E/enet/LICENSE` |
| Game data | proprietary | 2003: `README.TXT:15`; `gamefiles/1.5/…/LICENSE.DOC` |

What limits a release:

- `BUILDLIC.TXT` allows derived works only over the Internet, free of charge, with no commercial use ([2], [3], [5]). It requires the three-line
  notice, the licence file itself, and "This file has been modified from Ken Silverman's original release" in each changed file ([4]).
  This is not GPL-compatible. Every Duke port ships the two licences side by side. A release binary therefore cannot be sold or put
  on physical media, and distributions that require free licences will not carry it.
- This tree has no `BUILDLIC.TXT`, no `GNU.TXT` or `COPYING`, and no top-level licence file. Eight engine files carry the "modified" notice.
- `G/DbgHelp.h` is a Microsoft header marked "All rights reserved". It cannot ship in a GPL source tree.
- `E/unix_compat.h` is marked GPLv3 or later. Keeping it makes the combined work GPLv3.
- 36 of the tree's own source files carry no licence text in their first 40 lines. Examples: `E/filesystem.c`, `E/tiles.c`, `E/network.c`,
  `E/fixedPoint_math.c`, `G/console.c`, `G/cvars.c`, `G/dummy_audiolib.c`, `G/midi/sdl_midi.c`, `G/audiolib/dsl.c`, `G/audiolib/mv_mix.c`. Their
  licence rests on the project README only, which names none.
- Data: "You cannot redistribute our data or data files from the original game" (2003: `README.TXT:15`). The retail `LICENSE.DOC` allows legal
  backups only ([2]) and forbids reverse engineering ([5][B]). No retail GRP, CON, DMO, RTS or EXE may enter the repo, a release, or a
  public CI cache or artefact.
- Shareware: `gamefiles/1.3d-sw/…/LICENSE.DOC` (v1.1 terms) lets free online services offer the game, but only as the complete unmodified
  set of files ([3][B], [3][C]), and 3D Realms can end the grant with 30 days notice ([5]). A CI job may download the package from a
  public mirror at run time and verify a pinned hash. It should not be committed, and the GRP alone may not be redistributed.
- Traces derived from retail demos: per-tic CRC lines contain no game data. Raw dumps contain map geometry and must stay local.
- The DOS oracle needs the retail EXE (and CD image for 1.5), so it can only run on a machine that has them. The port side needs the
  retail GRP and demo file to play a retail demo at all. So no retail trace test can run on GitHub-hosted machines, in either
  direction. Those jobs run on the local runner (`tools/ci-runner/`). Hosted runners can build, package, run unit tests, and run
  trace tests on shareware data fetched at run time.
- FreeDOS, HIMEMX, UDVD2 and SHSUCDX are free software but should be fetched, not committed.
- Trademarks: "Duke Nukem" and the 3D Realms marks are reserved (`LICENSE.DOC` [1]). The project name and release assets should not use them
  as a brand.
- MACT: any reimplementation must come from the EXE's behaviour or from this tree's GPL rewrites, never from the non-released library source.
