# Step 1 evidence

Collected on 2026-12-04 against HEAD `e1143cf`. Detailed reports sit next to this file:
`1a-departures.md`, `1a-64bit.md`, `1b-13d.md`, `1f-13d-reconstruction.md`, `chocdoom-net.md`. The trace harness is in
`tools/tracespike/`. Sections 1e and 1f were added on 2026-12-05.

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
| `1.1-sw` | "Unregistered Shareware **v1.1**" | 1076339 | `fd9af07000fb0b49262c8a235b5c0fe16b50d8e7` | 3 (9-byte header) |
| `1.3d-sw` | "Unregistered Shareware v1.3D" | 1178963 | `8f3d99cfcbdef212a02c471eadfe8683f673dd15` | 3 (layout of `1.3d`, see below) |

Three things to know about these directories:

- `1.1-sw` holds shareware v1.1 (files dated 1996-02-20), which is out of scope. Until 2026-12-13 it was named `1.3d-sw`,
  and texts written before that date call it so.
- `1.3d-sw` holds shareware 1.3D since 2026-12-13, at the owner's request: the 17 files of `DN3DSW13.SHR` from the download
  described below, unpacked into `c-drive/DUKE3D` with the dates the archive gives them, and the downloaded archive beside
  `c-drive` as `3dduke13SW.zip`. `INSTALL.EXE` was not run, and there is no CD image and no `DUKE3D.CFG`.
- `1.4` was replaced on 2026-12-04 and is now a complete Plutonium Pak install with its CD image; see 1e. Before
  that it held the 1.4 EXE beside a GRP with the 1.3D file list, which is what earlier versions of this file described.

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
- Departures with no marker, outside the tic path (found in 1c): the `gamestartup` compile leaves `script[]` two words shorter than
  the EXE's; three drawing routines use exact arithmetic where the EXE's assembly does not; one `displayweapon` expression is
  regrouped; the main menu has no PLAY ON TEN entry.
- Found by the menu, fade and savegame checks (1c, "Menus and 2D screens"):
  - `G/gamedef.c:1158, 1185, 1215, 1251, 1571`: on Unix (`PLATFORM_UNIX`) the tree keeps the last character of every
    `definevolumename`, `defineskillname` and `definelevelname` line and cuts one byte, not two, from the end of a CON file
    (2003: `GAMEDEF.C:1135, 1158, 1184, 1216, 1503`). The shipped CON files use CR LF, so every name ends in CR.
  - `E/draw.c:13`: every pixel drawn decrements `pixelsAllowed`, which starts at 1,410,065,408 (10000000000 stored in 32 bits)
    and is refilled only by `drawrooms()` (`E/engine.c:2811`). A screen with no 3D view stops drawing once it runs out: about
    22,000 full frames.
  - Before its first frame the tree sets the palette once with entry 255 at (63,0,63). The 1.3D EXE does the same; the 1.5 EXE
    does not.
  - The 1.3D EXE draws the main menu logo and entries 4 rows above where 1.5 draws them. The tree uses the 1.5 rows for both.
  - The options menu is xDuke's (game options, keyboard, mouse, sound, video); the original one is gone.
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
- gamesrc-ver-recreation has nothing for the 1.3D game EXE (md5 `13012cc5…` is in none of its lists). A separate
  reconstruction of it was published in November 2026; 1f says what of it could be confirmed.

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
| Records in `hittype[]` | 2048 | 4096 | first address referenced after the array: EXE 1.3D 0x100f98 = 0xdd798 + 2048 x 71; EXE 1.5 0x137888 = 0xf0888 + 4096 x 71 |
| Still unknown | `BYTEVERSION`, savegame layout, net protocol, actor, weapon and sector logic deltas, engine revision and limits, CON compiler behaviour | | |

The 1.3D demo header decodes as: `reccnt` (4), volume, level, skill, coop (1 each), multimode (2), monsters_off (2), three respawn
flags (4 each). DEMO1 is E2L8 with 7031 tics, DEMO2 is E3L3 with 11269 tics. The shareware v1.1 header is 9 bytes.

The frame-size row matters because of the uninitialised local found in 1c: its value comes from the stack, so it must be read from
each binary separately.

The `hittype[]` row: the engine of 1.3D allows 4096 sprites like 1.5 (`sprite[]` at 0x1cdbc0, 44 bytes each), so a sprite with an
index of 2048 or more uses the memory after the array as its record. The harness reads 4096 records for that reason. No shipped
demo was checked for reaching such an index.

### Shareware 1.3D (fetched; in `gamefiles/1.3d-sw` since 2026-12-13)

Source: `https://archive.org/download/3dduke13SW/Files/v1.3d%20%281998%20Repack%29/3dduke13SW.zip`, 5924374 bytes, sha1
`72b832734d72c829cecaffd8d8ae0eb38995aeb3`. It holds `DN3DSW13.SHR`, a DOS self-extractor that ends with a zip, whose game files are dated 1996-04-24.
Downloaded again on 2026-12-13: the same bytes, sha256 `c67efd179022bc6d9bde54f404c707cbcbdc15423c20be72e277bc2bdddf3d0e`.
Its four members are `LICENSE.TXT`, `INSTALL.EXE`, `DN3DSW13.SHR` and `FILE_ID.DIZ`; the 17 members of `DN3DSW13.SHR` are
plain file names. Both zips use deflate alone, and Python's `zipfile` reads them. sha256 of `DUKE3D.GRP`
`f943d0c2e2a0803a644a2107c81ea897dec87596d9dd1a6a432131ad6f5818d6`, of `DUKE3D.EXE`
`6e6f5159f21e795302221622df8be89325ede968c099126d5421dbec589ab3be`.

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

The port of `6e294ab`, started once on `1.3d-sw` on 2026-12-13 (links to the GRP, the three CON files and `DEMO1.DMO`,
`/ddemo1.dmo`, the dummy drivers, `DN3D_UNTIMED=1`, killed after 25 seconds): `GRP identified as: SHAREWARE 1.3D`,
`Con version: Looks like v13`, no question, no line about the demo. What it did until the kill was not looked at.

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
| `ps.scream_voice` | 2003: `PLAYER.C:2867`, a voice handle returned by `spritesound` | zeroed |
| `ps.palette` | 2003: `PREMAP.C:468`, a pointer | zeroed |
| player sprite `yoffset` | 2003: `GAME.C:5317-5318` | zeroed |
| cloud sector ceiling panning | 2003: `GAME.C:2211-2227` (`moveclouds`) | zeroed |
| `hittype[].dispicnum` | 2003: `GAME.C:5465, 5477, 5621`, read only in `animatesprites()` itself: `GAME.C:5464, 5475, 5599` | zeroed |
| `yvel` of the demo camera (sector effector 27) | 2003: `GAME.C:2795-2796`, clamped in `displayrooms` | same clamp applied |
| `hittype[].ang` while `extra < 0` | written only on a weapon hit; before that it is leftover memory | zeroed |
| `T1`, `T2`, `T5` of `MUSICANDSFX` sprites | 2003: `ACTORS.C:1327-1329` (`T2 = SoundToggle`) and the lines after | zeroed |

The demo camera row was found the hard way: a slower DOS run skipped one frame between two tics and the trace diverged at DEMO2
tic 1467. Any earlier match on that field was timing luck.

The sprite `filler` byte is not masked since M3-13. No statement that the 1.5 build compiles names it, so on DOS and in the port
a sprite keeps the byte its slot held: a map's byte where a map load has filled the slot, a saved game's where the load of a game
has (`RECON: MENUES.C:368`), else what the CON compiler left, which keeps its label text in `sprite[]` (`RECON: GAME.C:7776`).

Oracle checks:

- Same demo twice on DOS (1.5 DEMO1): identical, 2706 of 2706.
- A first version of the harness resumed from the breakpoint by single-stepping. When an interrupt was pending the step landed in
  its handler, the handler returned to the breakpoint, and the same tic was recorded twice (tics 34 and 1352 in one run). With the
  duplicates removed the run matched. The harness now alternates two breakpoints (entry and entry+1) and the repeat is exact.
  Lesson for the plan: the oracle needs its own repeatability test.
- 1.3D EXE: the same harness works with the 1.3D address table (no CD needed). DEMO1 (E2L8, 7031 tics) was captured three times:
  seed, sprites, sectors and walls are identical on all 7031 tics. At tic 0 all 5471 walls and 739 sectors match the map file, which
  validates the addresses. The raw player bytes differ between runs in one field only: the long at offset 616, `visibility`, the same
  offset as in 1.5. With it masked and `hittype[]` added, two runs of the first 3000 tics are identical, one of them with frame
  captures. `posx` is at offset 532 as in 1.5.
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

The build that matched all 9879 tics still contains four known departures in simulation code: the deleted `IFMOVING;` statements
near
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

Music: the same run with `MusicToggle = 1`, `MusicDevice = 3` (AdLib) and QEMU's `-device adlib` added. The traces equal the
no-sound traces on all 9879 tics. A music-only recording has sound in 57 of 65 seconds, so the music did play.

`hittype[]` in the trace. Link addresses: 1.5 `hittype` 0xf0888, `script` 0x13f0e8 (20460 words); 1.3D `hittype` 0xdd798, `script`
0x106300 (20000 words). 71 bytes per sprite, packed, in both. `hittype` was found in a guest RAM snapshot (`dostrace.py
--snapshot`) by its `picnum` field against `sprite[]`; in 1.3D `bposx` is also near `x` for 822 of 822 live sprites. `script` comes
from the fixup table: each EXE refers to that address 20 times and to the word after it once. CON actors keep pointers into
`script[]` in `temp_data`; the trace turns them into word indexes. With `hittype[]` hashed, the scratch build still equals DOS on
all three 1.5 demos (9879 tics).

An earlier value for the 1.5 `script` address, 0x13f0f0, came from matching the tree's compiled script and was two words too high,
because the tree's script is two words shorter. On DOS `script[1]` is 60 (the `gamestartup` keyword) and `script[2]` its last
parameter: the original ends that case with `scriptptr++` (2003: `GAMEDEF.C:1399`), the tree starts it with `scriptptr--` and has no
`scriptptr++` (`G/gamedef.c`, case 60). The trace rebases pointers, so no trace sees this. Restored in the scratch build; traces
unchanged.

Savegame. The original writes `script[]` whole, pointers turned into byte offsets, after one flag byte per word (2003:
`MENUES.C:586-599`), and reads it back on load (2003: `MENUES.C:316-317`). A save therefore carries its own script, and the
layout decides the bytes of the file, not whether it loads. Checked on a savegame written by the 1.5 EXE in E1L1 (`dossave.py`,
then `savdec.py`): 1,004,973 bytes decoded; the flag block sits at byte 581,163 and the script at 601,623, which is
the sum of the writes the 2003 source makes before them, with `animwall[]` at 6 bytes per record (packed) and 64 `spriteq`
entries; the script block equals `script[]` in the EXE's memory, and its words 0 to 2 are 64836, 60, 0. A save written with the
tree's layout would be 8 bytes of script shorter with every later offset moved. Not tested: the tree loading this file.

Limits of what was compared: globals other than these are not hashed. Only single-player demos exist, so nothing here exercises
net sync.

Fallback if the emulator route ever fails (it did not): build the 1.4 and 1.5 EXEs from gamesrc-ver-recreation with Watcom C 10.0,
add the dump there, and run them under any DOS emulator. This gives no oracle for 1.3D.

### Pixel comparison

Method. A frame depends on the simulation state, on the clock, and on a little state left by earlier frames. Both sides remove the
last two, then draw:

1. At the entry of tic N, hold the clock at that tic's boundary (`totalclock = lockclock + 4`). On DOS the harness masks the timer
   interrupt at the interrupt controller; the scratch build skips its timer sampling. Interpolation is then 0 on both sides.
2. Reset what earlier frames left: `lastvisinc = 0`, `cloudtotalclock = totalclock`, cloud ceiling panning 0, and before each
   redraw the state of the C library `rand()` set to 1 (cause 6).
3. The clock is held, so the game redraws the same state. Take the second frame; the first one settles `visibility`.
4. DOS: read the 64000 palette indexes at 0xA0000 and QEMU's screen dump after `nextpage()` returns to `playback()`.
   Scratch build: dump the frame buffer and the last palette at the same point. `framediff.py` compares indexes, then colours.

1.5 link addresses used: `totalclock` 0x2aa1ac, `lockclock` 0x185ce8, `lastvisinc` 0x18c200, `cloudtotalclock` 0xd8374, the call
to `nextpage()` in `playback()` 0x239f6, `KB_KeyDown` 0x327080. 1.3D: `totalclock` 0x2519a8, `lockclock` 0x14c5a4, `lastvisinc`
0x14f700, the call 0x20ee0. No separate cloud clock was found in the 1.3D EXE, so step 2 skips it there.

Frames: 27 spread over the three demos (9, 10 and 8), plus 68 of DEMO1, one every 40 tics. Of those 68, 19 use the water palette
and 11 a tinted one (`pals_time > 0`).

| Check | Result |
|---|---|
| DOS against a second DOS run | 27 of 27 identical, indexes and displayed image |
| Traces with capture against traces without | identical on all 9879 tics, DOS and scratch build |
| Palette entries in use | equal in all 95 frames |
| Tree's drawing code against DOS | 13 of the first 27 identical; DEMO1 tics 1800 and 2600 differ by 5905 and 5800 pixels |
| With the four drawing changes below | 94 of 95 identical; one frame differs by one pixel (cause 5) |
| The 27 again after the menu and fade work | traces identical on 9879 tics; 26 identical, the same one pixel in the 27th |
| The 27 again with `rand()` held (cause 6) | the same |

Causes, each confirmed by changing the scratch build and comparing again. The lines and the words on the tree are those of that day: cause 1 is
merged since (M5-03, pull request 258), cause 2 (M5-04, pull request 294), cause 3 (M5-05, pull request 299) and cause 4 (M5-06, pull request 301).

1. `G/player.c`, `displayweapon`, rocket launcher: the tree has `sintable[(768+(((*kb)<<7)&2047))]` where the original has
   `sintable[(768+((*kb)<<7)&2047)]` (2003: `PLAYER.C:1420`). The tree's form reads past the 2048 entries of `sintable[]` while
   the launcher fires. This was the two frames with thousands of differing pixels.
2. Floor and ceiling spans, `hlineasm4` (`E/draw.c:57`; `KEN:A.ASM:169-316`; the same loop is in both EXEs). The assembly uses
   exact texture coordinates only for spans of 8 pixels or fewer and for the 1 to 3 pixels before a 4-byte aligned address. After
   that it keeps the x integer bits in the low byte of the y register: y and its step lose their low 8 bits, and a borrow from the
   x fraction takes 256 from y. The tree uses exact arithmetic. Alignment is on the pixel's address in the DOS frame buffer (1.5:
   0x18c8038, 1.3D: 0x4ac038, both 4-byte aligned).
3. Wall columns four at a time, `vlineasm4` (`E/draw.c:403`; `KEN:A.ASM:600-745`). Four texture positions are packed in three
   registers: columns 0 and 2 lose the low 9 bits of position and step, columns 1 and 3 keep 16 fraction bits. `vplce[]` is
   written back in that reduced form.
4. Edge arrays, `qinterpolatedown16short` (`E/fixedPoint_math.c:49`; `KEN:PRAGMAS.H:1539`; EXE 1.5 0x6e6a8, inline in four
   functions). It stores two columns per 32-bit write and does not mask the first value, so a negative first value takes 1 from
   the second. Seen as one wall pixel on the top row in 4 of the 68 DEMO1 frames. Pairs start at 4-byte aligned addresses; the
   four arrays filled this way are aligned in the EXE (`uplc` 0x1b9e64, `dplc` 0x1b8564, `uwall` 0x1b3c64, `dwall` 0x1bf3e4).
   The scratch model takes the alignment from its own pointer, which holds only because its arrays happen to be aligned the
   same way; the port must take it from the DOS address (AGENTS.md, section 7).
5. DEMO3 tic 2000, pixel (240,129): a translucent floor sprite, tile 672 (14x32, 448 bytes). The EXE calls `thline` (0xb6350)
   with the same arguments as the scratch build. The last texel of the span is index 452, past the end of the tile. DOS reads 255
   there (transparent), the scratch build reads 0. The value depends on what the art cache holds after the tile, not on the
   drawing code. Left as it is. Seen again on 2026-12-20 at DEMO1 tic 2200 (tile 1226, row 159, columns 48 to 55), where two
   runs of the EXE itself gave two pictures (`docs/backlog/M05-drawing.md`, M5-01 and M5-07).

6. 1.4 DEMO2, tic 2100, the chaingun firing: 2321 pixels. `displayweapon` moves the gun by `1-(rand()&3)` and its flashes by
   `rand()&7` (2003: `PLAYER.C:1524-1547`). This is the C library's `rand()`, not `krand()`, and its state depends on how many
   frames were drawn before. Three runs gave three pictures: the 1.4 EXE, the 1.5 EXE on the same inputs and the scratch build
   differ pairwise, the gun body by a uniform 1 or 2 columns. The generator is `state = state * 1103515245 + 12345`, result
   `(state >> 16) & 0x7fff`: EXE 1.5 0xaa3ef (state at 0xe25a4), EXE 1.4 0xa927f (0xe25e4), EXE 1.3D 0x9e875 (0xd1898). With
   the state set to 1 before each redraw on DOS, and the same generator and reset in the scratch build, the three pictures are
   identical. The other callers (2003): shrinker, expander and freezer on screen (`PLAYER.C:1691-1738`), `animatesprites`
   (`GAME.C:5188`), the bonus screen (`GAME.C:9070`), sound pitch (`SOUNDS.C:360-472`), the choice between two knuckle sounds
   in `doincrements` (`PLAYER.C:2192`, inside the simulation, sound only), the bot's input (`PLAYER.C:4075-4259`). The tree
   calls the host's `rand()` at the same places.

Changes 2 to 4 and the generator of cause 6 are in `port-trace.patch`. They prove the cause; the port needs its own versions.

Menus and 2D screens. With the clock held, keys are marked as pressed in `KB_KeyDown[]`, one before each redraw (QEMU drops
`sendkey` while the guest is stopped), then the frame is captured. The EXE's menu cursor moves at every press (2003:
`MENUES.C:747`); the tree's moves again only after a release (`FIX_00060`, `G/menues.c:826`), so its key list has releases.
1.5, over DEMO1 at tic 300 unless noted; palettes equal in every frame:

| Screen | Pixels differing | Cause |
|---|---|---|
| Main menu (tic 1000) | 6423, x 99..218, y 71..164 | The EXE has seven entries (NEW GAME, PLAY ON TEN, OPTIONS, LOAD GAME, HELP, CREDITS, QUIT), the tree six on other rows |
| PLAY ON TEN | no tree side | "YOU MUST BE IN WINDOWS 95 TO PLAY ON TEN / PRESS ANY KEY..." |
| Episode menu | 6462, then 0 | The CR kept in each episode name moves the centred text 2 or 3 pixels; 0 once the names are cut as in the original |
| Skill menu | 0 | Captured after that change |
| Options | 27869 | xDuke's menu |
| Load game | 0 | |
| Help, both pages | 0 | |
| Credits, three pages | 0 | |
| Quit prompt | 0 | |
| Main menu with no demo (`/dNONE.DMO`) | 6423 | As the main menu; the tiled background is equal |

The no-demo frame of the tree came out black whenever the machine was busy: the title loop had drawn enough frames to exhaust
`pixelsAllowed` (1a). The capture refills it.

Fades. Every palette the EXE writes to the VGA DAC (QEMU trace of ports 0x3c8 and 0x3c9) against every palette the scratch build
sets, repeats dropped (`palseq.py`). 1.5, start-up through the logos into DEMO1, 200 tics: the 42 palettes of the EXE are the first
42 of the scratch build, in order. 1.3D, start-up to the main menu, the tree running on the 1.3D data: 59 of 59. A fade-in ends one
step short of the full palette on both sides: its loop stops at 7 of 64 (2003: `GAME.C:6966`). Before these, DOS shows two palettes
that are not the game's (the VGA default colours); the tree's extra first palette is in 1a. This compares colours and order, not the
time each step is shown.

1.3D. Five frames of DEMO1 (tics 100, 400, 600, 900, 1300) captured in two runs of the 1.3D EXE are identical, indexes and
displayed image. The tree cannot play the demo (1a), so the one frame compared is the main menu with no demo (drive without
`DEMO*.DMO`, `totalclock` held at 1000): palette and background equal; 11737 pixels differ, x 42..280, y 8..149, because the
1.3D EXE draws the logo and the six entries 4 rows higher (text rows 51..145 against 55..149).

Correction: an earlier version of this file said the palettes were equal in all 27 frames. That had not been checked for the
frames with pixel differences. Checking it showed a channel-rotated palette in one frame, which was a bug in `framediff.py`: its
PPM header parsing dropped leading pixel bytes with whitespace values. Fixed, and the reader now asserts the pixel data size. The
statement holds for all 95 frames.

Limits: 320x200 only. Not compared: the logo and title screens as frames (only their palettes), the bonus screens, the overhead
map, the sound and parental lock menus, the save menu, menus on 1.3D other than the main one, and the time a fade step stays on
screen. A read past the end of a tile or table returns whatever memory holds (cause 5), so a
frame test has to exclude such pixels or the port has to define them.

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
- Shareware: `gamefiles/1.1-sw/…/LICENSE.DOC` (v1.1 terms) lets free online services offer the game, but only as the complete unmodified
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

## 1e. Version 1.4

Collected on 2026-12-05. The GRP is neither the 1.3D nor the 1.5 one:

| `DUKE3D.GRP` | 1.3D | 1.4 | 1.5 |
|---|---|---|---|
| Bytes | 26524524 | 44348015 | 44356548 |
| sha1 | `3d508eaf3360605b0204301c259bd898717cf468` | `61e70f883df9552395406bf3d64f887f3c709438` | `4fdef8559e2d35b1727fe92f021df9c148cf696c` |
| Files, maps | 339, 30 | 456, 41 | 456, 41 |

1.4 against 1.5: the same 456 names in another order; six files differ: `DEMO1.DMO`, `DEMO2.DMO`, `DEMO3.DMO`, `DUKE3D.BIN`,
`GAME.CON`, `USER.CON`. 1.4 against 1.3D: 118 files only in 1.4, `KICKHEAD.VOC` only in 1.3D, 37 files of the same name differ.

CON files. The install has `GAME.CON`, `USER.CON` and `DEFS.CON` beside the EXE. The EXE reads those before the GRP's, and when
they are missing it asks whether to copy the GRP's out. They are not the GRP's:

| File | Inside the 1.4 GRP | Beside the 1.4 EXE | 1.5 |
|---|---|---|---|
| `GAME.CON` | 151133 bytes: other blimp respawn code, `ifmove 1` where 1.5 has a named move | 151192 bytes, sha1 `9321e62fcece9835f74c81322279daa225b1f175`: the 1.5 file plus one empty line | 151190 bytes |
| `USER.CON` | 45449 bytes: `SWEARFREQUENCY` defined in another place | the 1.5 file, sha1 `0d6b7adc786709bdea6dff7d21ed2f2a49487a20` | 45482 bytes |
| `DEFS.CON` | the same file in all three | | |

So a stock 1.4 install runs the actor code of 1.5, and its GRP holds an older one.

Demos: version byte 116, the header fields of 1.5 (`RECON: GAME.C`, `opendemoread`, no conditional). DEMO1 is E3L11 with 3808
tics, DEMO2 E4L11 with 2162, DEMO3 E4L2 with 1657.

Oracle. The link addresses were carried over from the 1.5 EXE: zero the fixup fields of both code images, take the bytes around
each 1.5 instruction that refers to a known address, find them once in the 1.4 image, read its fixup target (`xferaddr.py`). The
call to `nextpage()` in `playback()` was found by pattern. Checked in a RAM snapshot at tic 600 of DEMO1: the player's position
equals that of sprite `ps.i`, which has the player's tile; `script[1]` is 60 as in 1.5. The player record has the 1.5 layout
(911 bytes).

| Check | Result |
|---|---|
| 1.4 EXE, two runs under different DOS memory layouts and discs (Plutonium Pak, Atomic) | identical: 3808, 2162 and 1657 tics |
| Scratch build (this tree's 1.5 code with the changes of 1c) on the 1.4 GRP and the installed CON files, against the 1.4 EXE | identical on all 7627 tics |
| The same with the GRP's own CON files on both sides | identical on all 7627 tics; these traces differ from the previous ones from tic 0 |
| 1.5 EXE playing the inputs of the 1.4 DEMO2 (version byte changed in a scratch copy), against the 1.4 EXE | identical on 2162 tics |
| 14 frames of the three demos (6, 4, 4), 1.4 EXE against scratch build | 13 identical; 14 once `rand()` is held (cause 6 of the pixel comparison) |
| Tics 100, 800, 1500, 2100 of those DEMO2 inputs, 1.5 EXE against 1.4 EXE | frame buffers equal, 0 bytes differ |
| DEMO2 inputs on E4L3, 600 tics: 1.4 EXE against 1.5 EXE and against the scratch build | the sprite checksum differs from tic 0 to the end; seed, players, sectors, walls and `hittype[]` are equal. 1.5 EXE against scratch build: identical |

What differs in the source (RECON at `fdb214c`, lines conditional on `AV_DR_DN3D15` or `AV_DR_DN3DGPLSRC`): `GAME.C` 48,
`PREMAP.C` 14, `MENUES.C` 10, `SOUNDS.C` 8, `DUKE3D.H` 2, `BUILD.H` 2. None in `ACTORS.C`, `PLAYER.C`, `SECTOR.C`, `GAMEDEF.C`.
By function: `displayrooms` 8, `main` 7, `getnames` 6, `enterlevel` 5, the sound start-up and precaching 11, `loadplayer` 3,
`Startup` 3, `CenterRudder` 3, `spawn` 2, `animatesprites` 2, `Logo` 2, `typemode` 2, `playanm` 2, `menus` 2, `savetemp` 2, and
one or two each in fourteen more.

- Simulation: `spawn` only. 1.5 puts sector effectors 40 to 45 on status list 15 and gives tile `FOF` (13) its own case; 1.4
  puts every sector effector on list 3 and has no such case ("No FOF in 1.4"). One shipped map has such a sprite: E4L3, one sector
  effector. That is the E4L3 row above.
- `BYTEVERSION` 116; packet 125 exists only in 1.4 (`RECON: GAME.C:450`).
- The CD check. 1.4 quits with "Please put Duke Nukem 3D Atomic Edition CD in drive." whenever the check failed, 1.5 only with
  one player (`RECON: GAME.C:7950-7954`). Seen: without `CDROM.INI` the 1.4 EXE prints that and exits.
- 1.4 links the engine build of 1996-08-20, 1.5 that of 1996-11-12. RECON's engine has 74 conditional lines between them, 51 in
  `ENGINE.C`: `drawsprite` 16 (those read are voxel drawing, which the game does not use), `setgamemode` 5, `initengine` 4, `drawmasks` 3, `qloadkvx` 3, and one or
  two each in `ceilscan`, `florscan`, `hline`, `prepwall`, `transmaskvline2`, `dosetaspect`, `lastwall`, `nextpage`,
  `loadpalette`, `clearallviews`, `uninitengine`. The 14 frames above did not show any of them.

Two things got in the way and are not about the game:

- On the harness's first boot disk the 1.4 EXE died with "Invalid Opcode" before the game started, with either disc and with
  other emulated CPUs, video cards and memory sizes. `testcd` gives the CD driver a protected-mode address for the disc's
  copyright file name (`int 2Fh`, AX 1502h; `RECON: GAME.C:8048-8052`), and that name was found in conventional memory at 0x13e7a
  after the 1.4 check. Without `CDROM.INI`, so without the call, the EXE starts. With `BUFFERS=40` instead of 20, or any of four
  other changes to `FDCONFIG.SYS`, it runs. The 1.5 EXE has the same call and did not fail. Not proven: that this write is what
  kills it.
  Measured again on 2026-12-05 for issue M1-03 (pull request 138), each EXE with its disc attached and the same floppy but for
  one line: the 1.5 EXE dies the same way with `BUFFERS=40` and 60 and runs with 20, 30 and 50; the 1.4 EXE dies with 20 and
  30 and runs with 40, 50 and 60; 1.3D, which has no check, runs with 40 and 50. So the 1.5 EXE fails too, and whether the
  write does harm depends on where DOS has put things. `BUFFERS=50` starts all three and is what `tools/oracle/mkboot.sh`
  writes. The 1.5 references of section 1c were made on such a floppy.
- The tree recognises the 1.4 GRP by checksum, guesses the CON version from the compiled size, matches neither 1.4 variant,
  asks a question on standard input and waits (`G/gamedef.c:1585-1637`). xDuke code; the runs above answer "n".

Not done for 1.4: menus, fades, savegames, frames of the 2D screens. The sound, menu and start-up differences listed above
were read, not run.

## 1f. The 1.3D reconstruction (abedegno/duke3d-1.3d)

Read at commit `69037cb` (2026-11-17) on 2026-12-05. It says it is a "source-assisted reconstruction of the registered DOS v1.3D
executable" whose rebuilt `DUKE3D.EXE` has 1,179,131 bytes and 0 differing bytes.

| Claim or content | Checked how | Result |
|---|---|---|
| Its target is our EXE | sha256 in its README against `gamefiles/1.3d` | equal (`a197b6b4…60de0cf4`) |
| The rebuild is byte-identical | cannot be run: no compilers, no objects, five empty submodules, a private "vendor-source overlay" of 477 files | not confirmed. Its own files disagree: the README says 0 bytes differ, `docs/recovery-progress.md` says 7, and the 0 comes from a route that copies 7 + 96 bytes out of the original image |
| Its symbol addresses | 12 addresses found here independently (1b, 1c) against the bindings in its `evidence/*.json` | 12 of 12 equal: `domovethings`, `krand`, `randomseed`, `sprite`, `wall`, `sector`, `ps`, `hittype`, `script`, `totalclock`, `lockclock`, `lastvisinc` |
| `sizeof(player_struct)` 1362 (`include/playdef.h:67`) | EXE 1.3D 0x47770 | equal |
| `hittype[2048]` (`global.c:663`) | fixup targets in the EXE (1b) | equal |
| `rnd(184)` where 1.5 has `rnd(140)` in `moveweapons` (`actors.c:2722`) | EXE 1.3D 0x29880, `moveweapons`: one compare after `krand()`, with 0x47 = 255 - 184 | equal |
| `insertspriteq` wraps with `& 63` (`actors.c:696`) | EXE 1.3D 0x25de0: `and al, 0x3f` | equal |
| Demo header has no version byte (`game.c:7466-7490`) | EXE 1.3D 0x206f0, `opendemoread`: ten reads, no compare of a version | equal, and it is the header decoded in 1b |

What is linked is not all C. Seven game modules are linked from their C and each has a receipt for its object code: `player`,
`sector`, `menues`, `premap`, `gamedef`, `sounds`, `config`. `actors.c` supplies 36 of 37 functions; `moveeffectors` is linked
from assembly, its C differs in 298 bytes. `GAME` is linked from assembly; `game.c` is a reading aid for it, with 79 of 81
bodies said to be exact (not `spawn`, not `checkcommandline`) and no per-function receipt in the tree. `global.c` has no receipt.
The receipts are the author's; none can be re-run here.

The C derives from RECON at `fdb214c`, the commit read here. Against that text (`diff -w -B`, changed lines and hunks, RECON's
inactive NAM, WW2GI and EDuke text included): `actors.c` 954 and 225, `player.c` 975 and 117, `sector.c` 470 and 93,
`premap.c` 1052 and 76, `game.c` 2143 and 392, `menues.c` 1498 and 257. Of the 74 hunks of `sector.c` against the 2003 text,
about 6 are spelling; the rest change behaviour. Thirty such differences are listed with both locations in
`1f-13d-reconstruction.md`; examples: `ldist` without the `+ 1`, `hitradius` not excluding the tank, `movesprite` with a fixed clip distance
of 128, no coop or friendly-fire test in `ifhitbyweapon` and `shoot`, `MAX_WEAPONS` 11, `spriteq[64]`, `script[20000]`,
`NUM_SOUNDS` 348, packet version 103, `domovethings` without the multiplayer save and load block.

Verdict: a guide to the 1.3D EXE, consistent with it wherever it was checked (hash, 12 addresses, 5 facts read in the machine
code). Not a proof: the rebuild cannot be repeated, `GAME` and `moveeffectors` are not linked from C, and no behaviour was
compared. The behavioural check is the port's own 1.3D work: the 1.3D demos traced against the 1.3D EXE. Not done: building
any of its C, comparing more than the five facts, reading `engine.c`.
