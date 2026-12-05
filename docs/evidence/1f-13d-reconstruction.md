# 1f. What the 1.3D reconstruction says differs from the 2003 source

Source: abedegno/duke3d-1.3d at `69037cb`, `src/game/`, cited here as `R13:`. Read on 2026-12-05 by a reviewing agent, source
against source. Only the rows marked EXE were also read in the 1.3D machine code (`README.md`, 1f). Everything else is a pointer
to where the 1.3D EXE has to be read, not a finding.

## Data

| Item | 1.3D (`R13:`) | 2003 |
|---|---|---|
| `player_struct` | 1362 bytes (`include/playdef.h:67`, EXE): no `aim_mode`, `subweapon`, `wantweaponfire`; `weaprecs[256]`; `name[13]`; one more flag byte used as the aim state | `DUKE3D.H:326-375`: `weaprecs[16]`, `name[32]` |
| `MAX_WEAPONS` | 11 (`include/duke3d.h:219`) | 12 (`DUKE3D.H:191`) |
| `hittype[]` | 2048 records (`global.c:663`, EXE) | `MAXSPRITES` (`GLOBAL.C:38`) |
| `script[]` | 20000 entries (`global.c:653`) | `MAXSCRIPTSIZE` 20460 |
| `spriteq[]` | 64, index wrapped with `& 63` (`actors.c:696`, EXE) | 1024, `% spriteqamount` (`ACTORS.C:711-718`) |
| `NUM_SOUNDS` | 348 (`include/duke3d.h:114-116`) | 450 (`DUKE3D.H:97`) |
| Packet version | 103 (`game.c:539`, `game.c:7186`) | `BYTEVERSION` 116 (`GAME.C:524`, `GAME.C:7204`) |
| Demo header | no version byte; `reccnt`, volume, level, skill, coop, multimode, monsters off, three respawn values (`game.c:7466-7490`, EXE) | `GAME.C:7664-7790`: version, `m_ffire`, `playerai`, names, `auto_run`, `boardfilename`, `aim_mode` per player |
| `closedemowrite` | always patches the length (`game.c:7542`) | only when `reccnt > 0` |

`domovethings` (`game.c:8184`; `GAME.C:8454`): the same call order per tic. Absent in 1.3D: the multiplayer save and load block
(`GAME.C:8459-8505`), the `user_quote_time` loop (`GAME.C:8517-8528`), `closedemowrite()` in the quit loop (`GAME.C:8549`). Its
callers ignore the result.

Functions the 1.3D files do not have: `lotsofmail`, `lotsofpaper`, `adduserquote`, `copyprotect`, `testcd`, `gametextpal`,
`minitextshade`, `moveclouds`, `typemode`, `computergetinput`, `getspritescore`, `breakwall`, `copydefaultcons`, `clearfifo`,
`clearfrags`, `docacheit`, `resetmys`, `tloadtile`.

## Logic, 2003 location then `R13:` location

| # | Function | 1.3D behaviour | 2003 | `R13:` |
|---|---|---|---|---|
| 1 | `addweapon` | the shrinker does not also grant the expander | `ACTORS.C:127` | `actors.c:143` |
| 2 | `checkavailweapon` | older version, no `wantweaponfire` | `ACTORS.C:182-236` | `actors.c:217` |
| 3 | `ifsquished` | tests `over_shoulder_on == 1` where 2003 tests `ud.clipping`; `6<<8` and `!(lotag & 32768)` where 2003 has `12<<8` and `lotag != 23` | `ACTORS.C:393-406` | `actors.c:370-379` |
| 4 | `hitradius` | tank and `BOSS4` not excluded from the push; no `FEM10` | `ACTORS.C:554`, `565` | `actors.c:538`, `555` |
| 5 | `movesprite` | clip distance fixed at 128, no actor-type case | `ACTORS.C:642`, `677` | `actors.c:659` |
| 6 | `ifhitbyweapon` | no coop or friendly-fire owner test | `ACTORS.C:1010-1017` | `actors.c:950` |
| 7 | `moveplayers` | no `on_crane` test, and more | `ACTORS.C:1125` | `actors.c:1061` |
| 8 | `moveweapons` | `rnd(184)` under water where 2003 has `rnd(140)` (EXE) | `ACTORS.C:2761` | `actors.c:2722` |
| 9 | `moveweapons` | `yvel < 1` alone where 2003 has four terms | `ACTORS.C:2493` | `actors.c:2461` |
| 10 | `movestandables` | no `SIDEBOLT1` cases | `ACTORS.C:2142-2178` | `actors.c:2151` |
| 11 | `movestandables` | `BOLT1+1`: `TRAND & 1` where 2003 has `(TRAND & 7) == 0` | `ACTORS.C:2217` | `actors.c:2189` |
| 12 | `movetransports` | no skip when the owner is the sprite itself | `ACTORS.C:2793` | `actors.c:2753` |
| 13 | `guts` | no palette 6 and `JIBS2` handling | `ACTORS.C:773-787` | `actors.c:731` |
| 14 | `shoot` | aim does not skip coop or friendly-fire targets; `ldist + 1` in the vertical speed | `PLAYER.C:240-246`, `532` | `player.c:254`, `575` |
| 15 | `shoot` | no `GROWSPARK` case | `PLAYER.C:984-1074` | `player.c:1038` |
| 16 | `shoot` | no `FREEZEBLAST` condition, no 290 squared test | `PLAYER.C:886`, `936` | `player.c:928`, `978` |
| 17 | `getinput` | no multiplayer save and load bits; no mouse flip | `PLAYER.C:1823-1831`, `1904` | `player.c:2389`, `2466` |
| 18 | `processinput` | `extra > 0` test without `ud.clipping`; knockback shifted by 6 where 2003 shifts by 4 | `PLAYER.C:2253`, `2324` | `player.c:2839`, `2910` |
| 19 | `processinput` | no `fraggedself++` branch | `PLAYER.C:2521-2523` | `player.c:3106` |
| 20 | `cheatkeys` | no expander toggle, no `wantweaponfire`; night vision only when `cheat_phase == 0` | `SECTOR.C:2573-2682`, `2472` | `sector.c:2507-2552`, `2696` |
| 21 | `cheatkeys` | first aid test is `>=` where 2003 has `>` | `SECTOR.C:2831` | `sector.c:2712` |
| 22 | `check_activator_motion` | lotag 36 where 2003 has 18 | `SECTOR.C:99-113` | `sector.c:118-126` |
| 23 | `ldist` | no `+ 1` | `SECTOR.C:207` | `sector.c:217` |
| 24 | `operatesectors` | sets or clears bit 15 of the lotag where 2003 toggles it | `SECTOR.C:813` | `sector.c:817` |
| 25 | `operateactivators` | no `SHT` filter | `SECTOR.C:1052-1071` | `sector.c:1054` |
| 26 | `checkhitswitch` | sound height from `ps[screenpeek]` where 2003 uses `ps[snum]` | `SECTOR.C:1422` | `sector.c:1404` |
| 27 | `checkhitsprite` | `timetosleep` 0 where 2003 has `SLEEPTIME`; tank not excluded from the boss test; simpler freezer test | `SECTOR.C:2324`, `2310`, `2331` | `sector.c:2261`, `2248`, `2268` |
| 28 | `checkhitsprite` | `CLOCK` becomes `BROKENCLOCK`; no `GENERICPOLE2`, `PANNEL3`, `JURYGUY` | `SECTOR.C:2026`, `2195`, `2223` | `sector.c:2214` |
| 29 | `checkhitwall` | `SCREENBREAK14-19` and `TECHWALL5-16` cases inlined or absent | `SECTOR.C:1550-1721` | `sector.c:1521-1673` |
| 30 | `checksectors` | no `< 16383` lotag range; mirror test without `i < 1280` | `SECTOR.C:2924`, `2972` | `sector.c:2805`, `2853` |

Not read: all 246 hunks of `actors.c` and 322 of `player.c` (skimmed), `gamedef.c`, `premap.c`, `menues.c`, `engine.c`.
