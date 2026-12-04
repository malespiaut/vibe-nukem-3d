# Departures audit: Chocolate Duke3D tree vs DOS sources

Tree: <repo> (git HEAD e1143cf, 197 commits, import of xDuke at ebe36c1).
Refs: Duke 2003 v1.5 source (R:), Ken's Build release (K:). Port paths abbreviated G/ = Game/src, E/ = Engine/src.
Normalised copies and scripts are in scratch/work-a1/ (ref/, port/, nref/, nport/).

## 0. Headline

- FIX_000xx: 79 distinct ids, 127 id-occurrences on 126 lines (game.c:8129 carries two ids). The "79" is correct. Three ids (70, 86, 87) appear only inside a commented-out banner printf (G/game.c:8127-8138), no code carries them.
- The most dangerous departures for DMO sync are NOT FIX-marked: three deleted `IFMOVING;` statements (G/actors.c:1296, 1572, 1667) and a changed operator precedence (G/actors.c:1474). Both were introduced by this fork's own cleanup commits (c141492, fc9f072), i.e. they are not xDuke inheritance.
- Core simulation engine functions (clipmove, getzrange, hitscan, neartag, updatesector, setsprite, insertsprite/deletesprite, changespritesect/stat, pushmove, dragpoint, krand, getangle, ksqrt, rotatepoint, cansee, inside, nextsectorneighborz, lastwall, alignflorslope, get*zofslope, clipinsidebox, keepaway, raytrace, lintersect/rintersect) are token-identical to Ken's ENGINE.C apart from types, `picanm`->`tiles[].animFlags`, `updatesector` variable rename, and `inside` variable rename (section 2.G). Fixed-point helpers are C reimplementations of the Watcom pragmas.
- In the Duke game code, the tic path (domovethings, moveloop, fakedomovethings, moveactors etc.) is identical to the 2003 source except the items listed in section 2.A.

## 1. FIX markers

Method: `grep -rn 'FIX_000' Game Engine` (files: 22; gamefiles/ ignored); distinct ids by `grep -o` + `sort -u` = 79; occurrences = 127. Raw list: scratch/work-a1/fix.txt. "Ref" cites are to the 2003 source (R:) or Ken (K:). Where no ref counterpart exists (SDL, menus, console) it says so.

Class counts below the table. Classes follow the brief (SIM, DEMO/NET, RENDER, UI/INPUT/MENU, SOUND, PORTABILITY, FEATURE). Ids that span two classes show both.

| id | occurrences (port file:line) | what it changes vs original | class |
|---|---|---|---|
| FIX_00001 | E/display.c:385 | Windowed-mode mouse speed (SDL mouse scaling). No reference counterpart (SDL port code). | UI/INPUT/MENU |
| FIX_00002 | E/display.c:436 | New windowed/fullscreen toggle implementation (SDL). No ref counterpart. | PORTABILITY |
| FIX_00003 | E/display.c:528 | Pause mode responsive (SDL event loop). No ref counterpart. | UI/INPUT/MENU |
| FIX_00004 | E/display.c:779 | SDL.dll/SDL_mixer.dll linked into exe. Build note only. | PORTABILITY |
| FIX_00005 | E/display.c:464 | Mouse pointer on/off toggle (display.c). | UI/INPUT/MENU |
| FIX_00006 | E/display.c:919 G/game.c:10586 | Screenshot naming + message (takescreenshot() game.c:6621, :10073 replaces ref screencapture("duke0000.pcx") at ref game.c:6141, :9019, :9213). | FEATURE |
| FIX_00007 | E/display.c:1776 | Timer: game tick rate derived from a 64-bit platform timer instead of DOS timer interrupt (display.c:1776 ff.). Does not change tic content, only tic arrival timing. | PORTABILITY |
| FIX_00008 | E/mmulti.c:1693 | mmulti COMMIT_CMD_SCORE accepted silently (ref MMULTI.C has no ENet; this is the ENet-based mmulti.c). | DEMO/NET |
| FIX_00009 | G/game.c:1156 E/engine.c:3314 | Per-player map CRC (engine.c:3314-3318, premap.c:1650) and GRP CRC32 exchanged and shown on OOS (game.c:1156). New packets 131-134 (game.c:748-770). Adds data to packets that DOS peers do not send. | DEMO/NET |
| FIX_00011 | G/_functio.h:101 G/config.c:292 G/config.c:603 | duke3d.cfg optional, default created (config.c:292, :603). | PORTABILITY |
| FIX_00012 | G/duke3d.h:506 G/actors.c:133 | addweapon(): new p->weaponautoswitch gate; weapon switch on pickup is skipped when the flag is set. Ref actors.c:122-146 always switches. Bypassed when ud.playing_demo_rev is 27/28/116/117 (actors.c:141-144). Flag itself is carried in input bit 7 (player.c:2693, :1912). | SIM |
| FIX_00013 | G/actors.c:6728 | SE 27 camera disabled: condition replaced by `0` (actors.c:6730). Ref actors.c:6709 `sprite[ps[p].i].extra>0 && myconnectindex==screenpeek`. Effect is on sprite fields ang/yvel of the SE sprite and ud.camerasprite (render); no RNG use in the branch. Sim-state change but not known to feed other sim. | SIM (low impact) |
| FIX_00014 | G/config.c:395 G/control.c:732 | Mouse Y cursor sensitivity in menus. | UI/INPUT/MENU |
| FIX_00015 | G/global.c:52 G/config.c:570 G/config.c:709 G/game.c:8620 G/player.c:229 G/duke3d.h:412 | Accept old demo versions 116/117/118 (PLUTOPAK) or 27/28/29 (else) at game.c:8620-8650 (ref game.c:7686 accepts only BYTEVERSION). BYTEVERSION_* globals global.c:52-70; ud.playing_demo_rev duke3d.h:412; old-version bypasses in player.c:229-236 (aim), player.c:2706-2730 (bits 6/7), actors.c:141, sector.c:2441, premap.c:1140. config.c:570 accepts old versions in savegame header scan; config.c:709 forced audio params. | SIM+DEMO/NET (spans several) |
| FIX_00016 | G/config.c:842 | Built-in keyboard/mouse setup. | UI/INPUT/MENU |
| FIX_00017 | G/console.c:94 | autoexec.cfg not needed. | PORTABILITY |
| FIX_00018 | G/control.c:37 | Removed smoothmouse option. | UI/INPUT/MENU |
| FIX_00019 | G/control.c:51 G/control.c:121 G/control.c:235 G/control.c:556 G/control.c:790 | DigitalAxis handling in control.c (5 sites). | UI/INPUT/MENU |
| FIX_00020 | G/control.c:399 | Block assigning a function to ESC. | UI/INPUT/MENU |
| FIX_00021 | G/player.c:1816 | Mouse Y no longer moves Duke: info.dz=0 (player.c:1817). Ref player.c:1779 getinput used info.dz for forward move. Affects locally generated input only (not playback). | UI/INPUT/MENU |
| FIX_00022 | G/cvar_defs.c:36 G/game.c:8160 G/duke3d.h:89 G/gamedef.c:1608 | GRP/CON identification by CRC32 (duke3d.h:89 ff, game.c:8160, gamedef.c:1608); cvar_defs.c:36 is marker 22b: sound sharper (SOUND). Introduces runtime VOLUMEONE/VOLUMEALL/PLUTOPAK macros (duke3d.h:123-126), see section 2. | SIM-adjacent (selects behaviours at run time); sound part SOUND |
| FIX_00023 | G/duke3d.h:503 | autoaim state moved into player_struct (duke3d.h:503 auto_aim). Ref has no player_struct.auto_aim; autoaim was ud-local. Carried in input bit 6. | SIM |
| FIX_00024 | G/game.c:1140 | SHOW_INFO key shows map CRC (dispVersion game.c:1140 ff). | UI/INPUT/MENU |
| FIX_00025 | G/game.c:1808 | Toggle FPS/map name in game. | UI/INPUT/MENU |
| FIX_00026 | G/game.c:1830 G/player.c:1376 | ud.hideweapon: weapon sprite not drawn (player.c:1376 displayweapon; toggle player.c:1926). Display only. | RENDER |
| FIX_00027 | G/game.c:1952 G/game.c:6633 G/game.c:6652 G/menues.c:3219 | Extra small statusbar/HUD (4 sites). | RENDER |
| FIX_00028 | G/game.c:2440 | gameexit does not call video driver. | PORTABILITY |
| FIX_00029 | G/game.c:2452 | Cinematics on/off (game.c:2452; also premap.c:1005 newgame, game.c:7517). | UI/INPUT/MENU |
| FIX_00030 | G/game.c:7072 | Brightness step. | UI/INPUT/MENU |
| FIX_00031 | G/game.c:7819 | Player names limited to 10 chars (game.c:7819; also getpackets case 6 game.c:636 `i<=11`). Ref name field is 32. | DEMO/NET |
| FIX_00032 | G/game.c:8099 | Multi-GRP base manager: duke3d*.grp (game.c:8099, filesystem.c). | PORTABILITY |
| FIX_00033 | G/game.c:8148 | Fake multi/AI players working (game.c:8148; premap.c:1150-1170, player.c:2595, player.c:4148). | FEATURE |
| FIX_00034 | G/game.c:8679 G/game.c:8699 | Demo playback no longer reads/applies ud.auto_run and no longer resets ud.showweapons/auto_run (game.c:8679, :8699). Ref game.c:7703 reads auto_run, ref game.c:7727-ish resets. auto_run only feeds getinput (ref player.c:1892), so no playback effect found. | DEMO/NET (no sim effect found) |
| FIX_00036 | G/menues.c:781 | Mouse wheel in menus. | UI/INPUT/MENU |
| FIX_00037 | G/names.h:628 G/soundefs.h:626 | FRAMEEFFECT1_13CON=3999 added (names.h:628, soundefs.h:626) and handled in actors.c:4525, game.c:3850, game.c:6083 as extra case labels beside FRAMEEFFECT1 (ref actors.c has only FRAMEEFFECT1 (R:actors.c:4506)). Needed because 1.3/1.3d CONs use a different tile for the frame effect (per the comment; not verified against a 1.3 CON). | SIM (compat for 1.3 CONs) |
| FIX_00038 | G/player.c:1806 | Mouse accuracy: remainders carried between tics (player.c:1806-1812, :2068-2090). Ref player.c getinput divides each tic. Local input only. | UI/INPUT/MENU |
| FIX_00039 | G/player.c:1846 | Autoaim toggle bullet-only/full (player.c:1846). Feeds bit 6 -> p->auto_aim -> aim() gate (player.c:229). Gameplay-affecting in new-format games, not in old demos. | UI/INPUT/MENU (feeds FIX_00023) |
| FIX_00040 | G/sector.c:2440 | sector.c:2440-2470 cheatkeys(): for non-old demos, toggle-key edge detection replaced by `interface_toggle_flag` bitmask (uint32 now, was short, duke3d.h) ; ref sector.c:2431-2435 used `!(sb_snum&mask)` / flag==0. Old demos (27/28/116/117) keep old branch. | SIM |
| FIX_00041 | G/sounds.c:316 | OpponentSoundToggle: opponent's sounds in DM played (sounds.c:316). Ref sounds.c:334 xyzsound returned -1 for other players' sounds when ud.coop!=1. Default is ON (config.c:221). Changes Sound[].num which CON `ifsound` and a few actors read (ref gamedef.c:2231, actors.c:2624...), so can reach sim. | SOUND (can reach sim via Sound[].num) |
| FIX_00042 | G/menues.c:3127 | Built-in video setup menu. | UI/INPUT/MENU |
| FIX_00043 | G/global.c:523 | Nicer exit on error (global.c:523). | PORTABILITY |
| FIX_00044 | G/game.c:7169 | Markers on by default with -net (game.c:7169). ud.marker is display-only in the ref (not checked beyond grep). | UI/INPUT/MENU |
| FIX_00045 | G/menues.c:2780 | Autoaim toggle in menu. | UI/INPUT/MENU |
| FIX_00052 | G/control.c:525 | Mouse Y twice as sensitive. | UI/INPUT/MENU |
| FIX_00056 | G/game.c:6439 G/player.c:1852 G/player.c:1927 G/actors.c:176 G/menues.c:2774 G/menues.c:3200 | vscrn() refresh calls (6 sites). | RENDER |
| FIX_00057 | G/console.c:327 | ESC from console leaves pause. | UI/INPUT/MENU |
| FIX_00058 | G/game.c:9513 E/engine.c:3194 | engine.c:3194 loadboard() memset sprite/sector/wall to 0 before loading (Ken's loadboard ENGINE.C:1910 does not). Reason given: compilecons uses sprite[] as scratch so stale bytes survive. Could change unused-sprite fields, therefore possible sim effect; unsure. game.c:9513 saves a screenshot thumbnail to duke3d.tmp before saveplayer (ref game.c:8454 domovethings calls saveplayer directly). | PORTABILITY (engine.c part: unsure, possibly SIM) |
| FIX_00060 | G/menues.c:826 | Key repeat in menu. | UI/INPUT/MENU |
| FIX_00061 | E/display.c:740 | srand(time) at startup so random player IDs differ (display.c:740). libc rand(), not krand. | DEMO/NET |
| FIX_00062 | G/game.c:8207 G/game.c:8642 G/game.c:8735 G/gamedef.c:1603 | GRP CRC array written after version byte in new demos and compared on playback (game.c:8642-8660, writer game.c:8736); gamedef.c:1603 detects 1.4 by con size 16208 + 1794 labels. Ref opendemoread game.c:7664 has no CRC block. | DEMO/NET |
| FIX_00063 | E/display.c:1420 | Angle fix on fullscreen toggle (display.c:1420). | UI/INPUT/MENU |
| FIX_00064 | G/game.c:7603 | Cinematic explosions only if PLUTOPAK (game.c:7603). | RENDER |
| FIX_00065 | G/game.c:6733 | Music cycling F5. | SOUND |
| FIX_00066 | G/sector.c:2434 | Quick kick allowed regardless of weapon state when !PLUTOPAK: sector.c:2433 adds `!PLUTOPAK ||` to ref sector.c:2425. Comment claims 1.3d DOS behaviour; not verifiable from the 1.5 source. For 1.4/1.5 GRPs the condition equals the ref. | SIM (1.3/1.3d only) |
| FIX_00067 | G/scriplib.c:275 | cfg parser negative values (scriplib.c:275). | PORTABILITY |
| FIX_00068 | G/menues.c:3731 | Menu left/right in multiplayer new game. | UI/INPUT/MENU |
| FIX_00069 | G/menues.c:2092 | Esc at menu green screen. | UI/INPUT/MENU |
| FIX_00070 | G/game.c:8129 | Only in a commented-out banner printf (game.c:8129 'Undone FIX_00070'); no code carries this id. | UI/INPUT/MENU |
| FIX_00071 | G/gamedef.c:1549 | No prompt for internal default CON (gamedef.c:1549). Ref loadefs game.c gamedef.c:1460 asks 'COPY INTERNAL DEFAULTS' and has loadfromgrouponly fallback. | PORTABILITY |
| FIX_00073 | G/menues.c:3580 | Menu off bug. | UI/INPUT/MENU |
| FIX_00074 | G/game.c:6749 | Shift-F5 music. | SOUND |
| FIX_00075 | G/menues.c:800 | Menu mouse Y. | UI/INPUT/MENU |
| FIX_00076 | G/premap.c:1149 G/player.c:2595 | Bot default names from libc rand() (premap.c:1149-1175; ps[i].fakeplayer); 'killed' quote only if screenpeek==frag_ps (player.c:2595). rand() not krand, so no sim RNG use. | FEATURE |
| FIX_00077 | G/game.c:7629 G/keyboard.c:137 | Menu goes straight to New Game (game.c:7629, keyboard.c:137). | UI/INPUT/MENU |
| FIX_00078 | G/console.c:160 G/console.c:330 | Console in pause: pause_on cleared in single-player (console.c:160, :330); faketimerhandler skips getinput while console is open (game.c:817 `if(!CONSOLE_IsActive())`, ref game.c:652 calls getinput unconditionally). | DEMO/NET |
| FIX_00079 | G/game.c:7634 | Waiting-player screen. | UI/INPUT/MENU |
| FIX_00080 | G/premap.c:1136 G/game.c:8692 G/game.c:8755 | New-format demos (v119) store ud.wchoice per player (game.c:8692-8694 read, :8755-8756 write); for old demos wchoice of every player is overwritten from local ud.mywchoice (premap.c:1140-1147, comment 'assuming.... :-('). In ref, wchoice[0] is the config array itself (ref config.c:603) and others stay zero. wchoice drives checkavailweapon (actors.c:226) so it is SIM-relevant. | DEMO/NET (SIM-relevant) |
| FIX_00081 | G/game.c:3031 | Screen border in menu. | RENDER |
| FIX_00082 | G/duke3d.h:404 | ud.multimode_bot: /q ignored in demo (duke3d.h:404, game.c:8834 `ud.multimode_bot<2`). | DEMO/NET |
| FIX_00084 | G/menues.c:267 G/menues.c:280 G/menues.c:1743 G/menues.c:1765 | Load-game bugs on ESC/wrong version (4 sites). | UI/INPUT/MENU |
| FIX_00085 | G/game.c:2885 E/engine.c:9126 | Video driver optimisation. | RENDER |
| FIX_00086 | G/game.c:8127 | Only in commented-out banner (game.c:8127). | UI/INPUT/MENU |
| FIX_00087 | G/game.c:8129 | Only in commented-out banner (game.c:8129). | UI/INPUT/MENU |
| FIX_00088 | G/game.c:8131 E/engine.c:4861 | engine.c:4861 draw: palookup[globalpal]==NULL falls back to pal 0 (Ken's drawsprite equivalent has no guard). Render only. | RENDER (portability crash fix) |
| FIX_00089 | G/game.c:2434 G/game.c:8133 | Scoreboard for last quitting DM player (game.c:2434). | UI/INPUT/MENU |
| FIX_00090 | G/game.c:1211 G/game.c:8135 | Removed info key (game.c:1211). | UI/INPUT/MENU |
| FIX_00091 | G/game.c:7650 G/game.c:8137 | Main theme timing (game.c:7650). | SOUND |
| FIX_00092 | G/config.c:576 G/game.c:8138 | Corrupted save-slot name read: config.c:576 reads extra 4-byte header dword before name. Save header format as ref config.c:525-531 loops, but accepts versions 27/28/116/117 (config.c:570-574). | UI/INPUT/MENU |
| FIX_00093 | G/game.c:5892 G/gamedef.c:2202 | gamedef.c:2202 `action` command (case 7): action address 2048 mapped to 0 (ref gamedef.c:2114 `g_t[4] = *insptr`). Changes CON interpretation (blimp CON bug). game.c:5892: animatesprites guard `t4>10000` before dereferencing t4 as an address (ref game.c:5409 `if(t4)`); render only but depends on pointers fitting int32. | SIM (gamedef) / RENDER (game.c) |

Class tally (primary class; multi-class ids counted once): SIM-touching ids = 12, 13, 15, 23, 37, 40, 66, 93 (clear) plus 22, 41, 58, 80 (adjacent or unsure). DEMO/NET = 8, 9, 31, 34, 61, 62, 78, 80, 82 (and 15). UI/INPUT/MENU is the bulk (about 36 ids). PORTABILITY about 10. RENDER = 1, 26, 27, 56, 64, 81, 85, 88. FEATURE = 6, 33, 76. SOUND = 41, 65, 74, 91 and the 22b sub-marker.

## 2. Departures with no FIX marker

### 2.A Simulation code (actors/player/sector/premap/gamedef/game tic path)

Per-file churn, `diff -w` on CR-stripped copies (lines added+removed, includes type renames; types normalised in nref/nport are noted separately):

| file | ref lines | port lines | diff -w churn | note |
|---|---|---|---|---|
| actors.c | 7136 | 7157 | 185 | mostly long->int32_t |
| player.c | 4336 | 4462 | 524 | input rewrite (getinput), autoaim, hide weapon |
| sector.c | 3223 | 3249 | 174 | |
| premap.c | 1563 | 1728 | 393 | file paths, bots, wchoice |
| gamedef.c | 3215 | 3314 | 607 | CON constant parser, CRC/version logic |
| global.c | 174 | 914 | 848 | became the home of version tables, BYTEVERSION_*, crc32 table, misc |
| game.c | 9786 | 10923 | 3267 | |
| menues.c | 3535 | 4695 | 2352 | UI |
| config.c | 734 | 893 | 521 | |
| sounds.c | 672 | 666 | 112 | audiolib/SDL_mixer |
| rts.c / animlib.c | 239/340 | 240/335 | 27 / 21 | file I/O |
| duke3d.h | 546 | 696 | 470 | |
| names.h / soundefs.h | 752/1231 | 754/1233 | 4 / 4 | only FRAMEEFFECT1_13CON |

Function-level churn after normalising types (python difflib over normalised tokens, /tmp/fn.py, /tmp/ext2.py): actors.c functions with real changes are only addweapon, hitradius (diff = boundary artifact: movesprite is placed after it; hitradius body itself has 0 changes), moveeffectors (SE27 camera, q=0), movestandables (IFMOVING, l=0), moveplayers (IFMOVING), movefallers (precedence). spawn() (G/game.c:3604) differs only by the extra `case FRAMEEFFECT1_13CON` (G/game.c:3850). domovethings (G/game.c:9497), moveloop (:9000) and fakedomovethings (:9058) are identical except types, the FIX_00058 screenshot before saveplayer (:9513-9517), and cosmetic braces.

Unmarked simulation departures, each verified by reading both sides:

1. Deleted calls `IFMOVING;` (expands to `if(ssp(i,CLIPMASK0));`, R:duke3d.h:219). The statement was replaced by a blank line at three places:
   - G/actors.c:1296 moveplayers, branch `s->extra<8` (R:actors.c:1277). The sprite is no longer moved by xvel=128 along p->ang for 8 tics.
   - G/actors.c:1572 movestandables, crane state t[0]==1 (R:actors.c:1553). Crane stops moving horizontally while xvel increases.
   - G/actors.c:1667 movestandables, crane state t[0]==6 (R:actors.c:1648). Arrival test at G/actors.c:1668 can then never be satisfied by movement.
   Removed in commit c141492 ("Created network module. Removed warnings", 2012-12-23, `git show c141492 -- Game/src/actors.c`), evidently to silence empty-body warnings; ssp() has side effects (clipmove + setsprite), see G/actors.c:713. Present in the xDuke import ebe36c1. Class: SIM, definite.
2. Operator precedence "fix": G/actors.c:1474 `s->xvel = (32+(TRAND&63));` vs R:actors.c:1455 `s->xvel = (32+TRAND&63);` which evaluates as `(32+TRAND)&63`. Value range changes from 0..63 to 32..95 and the distribution changes. Introduced by fc9f072 (-Wparentheses cleanup). RNG consumption count is unchanged (one krand either way), positions of later krand values are unchanged, but sprite velocity differs. Class: SIM, definite. (Other `32+(TRAND&63)` at G/actors.c:3650 is in both.)
3. Uninitialised-variable "fixes" (vanilla reads garbage): `l=0` in movestandables G/actors.c:1519 with G/actors.c:2189 comment "l not defined here. Line is met in 2nd demo with l = 0" (R:actors.c:2170 and :2215 `if(l&1) s->cstat ^= 2;`), `q=0` in moveeffectors G/actors.c:4930, `j=0` in operatesectors G/sector.c:551. DOS value unknown. 2189 only toggles cstat bit 2 of a sprite. Class: SIM, unsure of effect.
4. G/sector.c:886-889 `if(i<0) return;` before using sprite index i (comment "FIXME: CRASH HERE"); R:sector.c has no guard (vanilla would index sprite[-1]). Class: SIM edge case (out-of-bounds at vanilla).
5. G/sector.c:2715 `j < MAX_WEAPONS &&` before `p->gotweapon[j]` (commit de2d608: "j is ... > 4 billion at one point during the demo"). Vanilla reads gotweapon[j] out of bounds; DOS result unknown. Class: SIM edge case, hit by a real demo.
6. G/sector.c:2440-2470 interface_toggle_flag logic, G/duke3d.h player_struct field widened short->uint32_t (FIX_00040). Old-demo branch preserves ref logic only for versions 27/28/116/117; versions 118/29 take the new path.
7. G/premap.c:1136-1147 (FIX_00080) copies local config weapon order into ud.wchoice, for old demos into all players. For vanilla multi-player demos the other players' wchoice were zeros (ud static, ref game.c getnames sets only own). Class: SIM for multiplayer DMOs.
8. G/premap.c:525-527 resetplayerstats adds weaponautoswitch=0, auto_aim=2, fakeplayer=0 (fields do not exist in ref player_struct, R:duke3d.h:326 ff.).
9. Input bits 6 and 7 re-purposed. R:player.c:2610-2619 treats bit6/bit7 of sb_snum as Look_Left/Right (look_ang, rotscrnang). Port G/player.c:2693-2694 reads them as p->weaponautoswitch/p->auto_aim and G/player.c:2706-2728 drives look_ang from the LOCAL keyboard state (ACTION(gamefunc_Look_Left), only when ud.recstat != 2) except for demo versions 27/28/116/117. G/player.c:1905-1912 writes the new meaning into recorded input. Effect on sim: p->auto_aim now affects aim() (G/player.c:229-236, called at G/player.c:497, 726, 814, 995, 1090) and p->weaponautoswitch affects addweapon (G/actors.c:128-162). look_ang/rotscrnang is local state in a networked game (differs between peers).
10. G/gamedef.c:1370-1480 the 30-parameter constants command (ud.const_visibility ... lasermode) rewritten to guess 1.3 vs 1.5 CONs (keyword() probe G/gamedef.c:1380, conVersion=15 at :1386), with defaults gc=176 (labelled "guess"), MAXGROWAMMO=50 (:1460), lasermode=0 (:1477) for 1.3 CONs; ref R:gamedef.c:1337-1395 reads all 30 params blindly. For 1.5 CONs result is identical. `gc` default 176 is labelled "guess".
11. G/gamedef.c:2202 FIX_00093 (listed in table): action address 2048 -> 0.
12. G/gamedef.c:1603-1606: if con size == 16208 and 1794 labels, conVersion becomes 14 (1.4 detection). Used by VOLUMEALL macro only.
13. Sound-dependent sim: CON `ifsound` and several actors branch on Sound[].num (R:gamedef.c:2225/2231, R:actors.c:2508, 3549, 5188). Value is a function of mixer playback and of VoiceToggle/OpponentSoundToggle (G/sounds.c:316, default 1 at G/config.c:221). Sound[].num decrement is in the mixer callback (G/sounds.c:636). The DOS engine had the same dependency on the sound card, but timing and the DM opponent-sound default differ. Not tested whether any shipped CON/actor result changes the sim.
14. G/duke3d.h (TICRATE/TICSPERFRAME defines) TICRATE/TICSPERFRAME are variables (g_iTickRate=120, g_iTicksPerFrame=26, G/game.c:82-83), changeable at run time by console cvars "TickRate"/"TicksPerFrame" (G/cvar_defs.c:55-56). Defaults reproduce R:duke3d.h `TICRATE 120`, `TICSPERFRAME (TICRATE/26)` = 4.
15. G/game.c:817 `if(!CONSOLE_IsActive()) getinput(...)` in faketimerhandler (R:game.c:652 unconditional); G/game.c:793 adds Alt-F4 quit.
16. G/game.c:8834 `if(numplayers<2 && ud.multimode_bot<2) foundemo = opendemoread(...)` and G/game.c:8802 `which_demo = 1` (R:game.c:7800 `which_demo = 0`, comment in port: "working on Linux, flipped back to 1 --ryan") - attract-mode demos play, no sim impact on a given DMO.
17. Savegame: G/menues.c:196/261 compare to BYTEVERSION=119; whole structs are dumped (dfwrite of ps[], sprite[], hittype[], ... ). player_struct gained auto_aim, weaponautoswitch, fakeplayer, interface_toggle_flag 16->32 bits; `char *palette` field is a pointer (8 bytes on 64-bit); MAXTILES 6144->9216 changes size of arrays saved (actortype etc.). DOS saves cannot be loaded and 32/64-bit builds are mutually incompatible. G/menues.c:257, 265, 278 only set ready2send/ototalclock when ud.recstat != 2 (ref loadplayer R:menues.c:186 onward is unconditional).
18. 64-bit hazard in the CON VM: script[] is `int32_t`, and code addresses are stored as 32-bit casts of pointers (G/gamedef.c:486, 631, 789, 843, 1020) and read back as pointers (G/gamedef.c:2187-2192, G/game.c:5895-5897). configure.ac:29-30 silences -Wpointer-to-int-cast and has no -m32. Works only if script[] sits below 4 GiB. Not built or run in this audit.

### 2.B Demo / net / save format

- Demo header: version byte is BYTEVERSION=119 (G/global.c:68; ref 116, R:duke3d.h:55-57), followed by 4*MAXGROUPFILES CRC32 block (G/game.c:8736), then the ref fields, then per player aim_mode byte + 12 wchoice ints (G/game.c:8756; ref only aim_mode). Reader accepts: PLUTOPAK GRP: 116/117/118/119; other GRPs: 27/28/29/119 (G/game.c:8620-8650). A 1.3 demo is refused by a 1.4/1.5 GRP and vice versa. Demo body (LZW dfwrite/kdfread of recsync) is the same algorithm as Ken's CACHE1D.C (G/game.c:8773, :8897; E/filesystem.c:572-700 vs K:CACHE1D.C:432-540, token diff: types only).
- Input struct `input` is `#pragma pack(1)` = 10 bytes (G/duke3d.h:339-348). R:duke3d.h:246-252 has no pack pragma and MAKEFILE:1-30 has no -zp option. Watcom wcc386 default packing not verified here; sizeof(input) is multiplied into the demo stream (R:game.c, G/game.c:8773). If the DOS exe used 12-byte records, original DMOs would not parse. NOT CHECKED against a real .DMO.
- Net: E/mmulti.c is an ENet/UDP implementation (E/mmulti.c:18-22), unrelated to Ken's serial/IPX MMULTI.C (not diffed). getpackets case 6 no longer errors on version mismatch (R:game.c:524) but rejects peers announcing BYTEVERSION 27/117 (G/game.c:640-646); new packet types 131-134 (G/game.c:748-770). Not interoperable with DOS peers.
- config/savegame headers accept old versions (G/config.c:570-574).

### 2.C How the tree tells 1.3/1.3d/1.4/1.5 apart

- Compile time: none. R:duke3d.h:41-43 defines VOLUMEALL and PLUTOPAK (VOLUMEONE commented out) (1.5 build); G/duke3d.h:123-126 turns VOLUMEONE, VOLUMEALL, PLUTOPAK into run-time macros:
  `VOLUMEONE (getGRPcrc32(0)==CRC_BASE_GRP_SHAREWARE_13)`, `VOLUMEALL (crc==FULL_13 || (conVersion==13 && crc not shareware/plutonium/atomic))`, `PLUTOPAK (!VOLUMEONE && !VOLUMEALL)`.
  CRCs: shareware 1.3 0x983AD923, full 1.3d 0xBBC9CE44, plutonium 1.4 0xF514A6AC, atomic 1.5 0xFD3DCFF1 (G/duke3d.h:117-120). Table with sizes in G/global.c:33-44.
  Consequence: with the Atomic GRP VOLUMEALL is false, PLUTOPAK true. Leftover `#ifdef/#ifndef VOLUMEONE` are always-defined-macro traps but only exist inside the commented block G/actors.c:253-380 (inside a /* */ block); G/menues.c:3813, 3939, 4111 `#ifndef ONELEVELDEMO` always compile in (ONELEVELDEMO is never defined; same as ref 1.5).
- Run time also: conVersion (13/14/15) guessed from CON content (G/gamedef.c:1378-1390, :1603-1606); grpVersion enum via probing for DUKEDC9.MAP / DUKESW.BIN / E4L11.MAP / E3L11.MAP (G/game.c:8165-8205). `ud.playing_demo_rev` (uint8) carries the demo's version during playback.
- Behaviour switched by it: quick kick (FIX_00066), cinematics (FIX_00064), shareware weapon limits (G/actors.c:227, G/player.c:1896, :3600-3668 now `if(VOLUMEONE)`; ref #ifdef VOLUMEONE), FRAMEEFFECT1_13CON (FIX_00037), 1.3 CON constant defaults (2.A.10). Whether the real 1.3d executable has other sim differences from 1.5: not checkable from these references.

### 2.D Added / replaced files (evidence = existence and size; not all read)

- Game: console.c (626 lines; cvar console, FIX_00078 etc.), cvars.c (53), cvar_defs.c (357; cvars: console colors, Classic, EnableCubic, TickRate, TicksPerFrame, Debug*), dummy_audiolib.c (215; stub MUSIC_*/FX_* when no real backend), midi/sdl_midi.c (188; SDL_mixer music), audiolib/ (original DOS audiolib sources kept but Makefile.am:2 builds only fx_man.c dsl.c ll_man.c multivoc.c mv_mix.c mvreverb.c nodpmi.c pitch.c user.c usrhooks.c: SDL back end), keyboard.c, control.c, scriplib.c (mact replacements; not in ref dir, no ref to diff), ClassicMode via g_CV_classic (G/console.c:120, :356).
- Engine: display.c (1941; SDL video/input/timer, FIX_00001-7,61,63,85), draw.c (923; C versions of A.ASM, "reverse engineered", commit 553f9ff), tiles.c (385; replaces tilesizx/tilesizy/waloff/picanm arrays by `tiles[]` struct), filesystem.c (737; GRP manager, CRCs, kopen4load/TCkopen4load), cache.c (233; replaces CACHE1D allocator), fixedPoint_math.c/.h (replaces PRAGMAS.H), network.c (221; function-pointer switch between "unstable" and "stable" mmulti), mmulti.c (1717; ENet), dummy_multi.c (15), enet/ (bundled ENet), unbuilt in autoconf: mmulti.cpp, mmulti_stable.cpp, multi.c (Engine/src/Makefile.am:2 lists cache display draw dummy_multi engine filesystem fixedPoint_math mmulti network tiles).

### 2.E Constants, limits, types

- Only #define differences in duke3d.h/build.h vs ref: MAXTILES 6144 -> 9216 (G/E build.h), TICRATE/TICSPERFRAME runtime, BYTEVERSION runtime 119, PLUTOPAK/VOLUME* runtime, `sync` renamed `duke_sync` (name clash), added MAX_PATH. MAXSCRIPTSIZE 20460, MAXSPRITES 4096, MOVEFIFOSIZ 256, RECSYNCBUFSIZ 2520, MAX_WEAPONS 12, NUM_SOUNDS 450 unchanged.
- Types: long -> int32_t, char -> uint8_t (project-wide sed-like change; `char` signedness traps are possible where code relied on signed char: e.g. `signed char` kept as int8_t in input.avel/horz, G/duke3d.h:343).
- Names: struct typedef -> plain struct; `tilesizx/y[]` -> `tiles[].dim.width/height`; `waloff[]` -> `tiles[].data`; `picanm[]` -> `tiles[].animFlags`; `FTA(q,p)` -> `FTA(q,p,mode)`; BUTTON() -> ACTION(); `sgn` -> `ksgn` (same semantics).
- Player names 10 chars on wire, 32 in memory.
- Shareware banner level name `levname[l]=0` instead of 255 (G/premap.c:1519, was R:premap.c:1396 `levname[l]=255; levname[l+1]=0`; the 255 suffix was Ken's "load from group only" marker, K:ENGINE.C:1915 which the port's loadboard dropped).

### 2.F Removed code

TEN (`playonten` commented, G/global.c:211), CD check (`testcd`, `copyprotect`, `writestring`, `cacheicon` absent in port; R:game.c:7273-7360, copyprotect in the ref already `return`s on its first line), DOS setup/"COPY INTERNAL DEFAULTS" prompts in loadefs (R:gamedef.c:1460-1540), mode 0x3 text-mode stuff, Ctrl-Alt-Del style quit kept (G/game.c:793), 2D `dashow2dsector` kept. `eightytwofifty` (/8 music option) kept.

### 2.G Engine vs Ken's ENGINE.C (sim functions)

Method: extract function bodies, strip comments/whitespace, normalise integer type names, tokenise, difflib (script /tmp/ext2.py; output reproducible by `python3 -I /tmp/ext2.py ref/kengine.c port/engine.c <names>` in work-a1).
Result per function (ref line / port line): clipmove K:5030/E:6862, getzrange K:6200/E:7734, hitscan K:4520/E:6233, neartag K:4789/E:6582 (only picanm->tiles[].animFlags and added `static` or dropped unused `z2`), updatesector K:5532/E:7354 (variable rename `sectnum`->`lastKnownSector`, braces; same logic), inside K:2733/E:4549 (`cnt`->`wallCrossed`, braces), pushmove K:5399/E:7237 (unused `dasprclipmask` and the already-commented PushFACEsprites block dropped), cansee, setsprite (unused `bad,j` dropped), insertsprite/deletesprite, changespritesect/stat, dragpoint, krand (E:7727-7730: `randomseed = randomseed*27584621+1; return ((uint32_t)randomseed)>>16`, same as K:6194), getangle, ksqrt, rotatepoint, nextsectorneighborz, lastwall, alignflorslope, getflorzofslope/getceilzofslope/getzsofslope, clipinsidebox, keepaway, raytrace, lintersect/rintersect, insertspritesect/stat, deletespritesect/stat: no semantic difference found.
- loadtables (E:3493): reads sintable/radarang via kread16 loop (endianness), same data. initksqrt same. nsqrtasm (E:279-293) and krecipasm (E:297-304) are C ports of K:ENGINE.C:337-380 asm; I compared the algorithm by hand and found them equivalent; not executed.
- fixedPoint_math.h: scale/mulscale/dmulscale/tmulscale/divscale use int64 and truncate to 32 bits; the Watcom `idiv` raises #DE if the 64/32 quotient overflows 32 bits, the C code silently truncates; divide-by-zero would SIGFPE. Differences only where DOS would have crashed. No check was made that the shift counts match asm for N=32 and N=0.
- loadboard (E:3183-3330): per-field endian-safe reads (same layout), plus memset of sprite/sector/wall (FIX_00058), mapCRC. saveboard similar.
- Renderer (drawrooms, wallscan, A.ASM replacement, getpixel...): assembly to C, noise, not examined. Ken's public ENGINE.C is a 2000 version; I cannot say what Duke's shipped 1996-97 engine.obj did. The tree's sim functions resemble Ken's 2000 release exactly.

## 3. Top risks to demo sync (original .DMO from DOS 1.3d/1.4/1.5)

Ordered by confidence that it changes the sim.

1. G/actors.c:1296, 1572, 1667 deleted `IFMOVING;` (movement of dead-player-ish sprite and of cranes). Definite divergence wherever those states occur (cranes, certain player sprite state).
2. G/actors.c:1474 precedence change in movefallers xvel. Definite divergence when the branch runs.
3. G/premap.c:1136-1147 weapon preference (ud.wchoice) comes from the local config, not the demo; DMOs from DOS have no wchoice (same as DOS, which also used the local config) but multi-player DMOs differ (DOS zeros vs port copies). Also G/config.c:676-687 default order only applied when config both zero.
4. G/gamedef.c:2202 action address 2048 -> 0 (CON `action` with a literal 2048) and G/gamedef.c:1437-1470 1.3-CON constant guesses (gc=176 etc.). Affects 1.3/1.3d DMOs.
5. G/actors.c:2189 / 1519 `l=0` uninitialised read; G/actors.c:4930, G/sector.c:551 other `=0` initialisers. Unknown DOS values.
6. G/sector.c:2715 and :886 out-of-bounds guards where vanilla reads past arrays (the first is documented as hit in a real demo).
7. G/sector.c:2440-2470 toggle handling: demos 118/29 and any BYTEVERSION not in {27,28,116,117,118?} take the new path; for DOS demos 116/117 old path is kept. Also G/player.c:2706-2728 look/aim bits; G/actors.c:141 and G/player.c:229-236 bypass lists contain exactly 27/28/116/117 but opendemoread accepts 29/118/119 (G/game.c:8620-8650) so for 118/29 the new semantics apply.
8. Sound[].num dependent CON/actor branches (G/sounds.c:316, 636; OpponentSoundToggle default 1 at G/config.c:221): plausible divergence in DM-style or sound-heavy scenes; unverified.
9. Cvars TickRate/TicksPerFrame (G/cvar_defs.c:55-56): if changed, TICSPERFRAME != 4 changes movement scale; defaults are fine.
10. loadboard memset (E/engine.c:3194): zeroing unused sprite/sector/wall entries. Possible if some spawned sprite field is read before written; unsure.
11. Struct layout/`input` packing: G/duke3d.h:339 pack(1) 10 bytes vs unknown Watcom packing; if wrong the DMO stream desyncs immediately. NOT CHECKED.
12. 64-bit pointer truncation in CON action/move/ai addresses (G/gamedef.c:486 etc.); if build is 64-bit PIE, expect a crash rather than a drift.

## 4. Not checked

Renderer and ASM replacements; menues.c/config.c/control.c/keyboard.c content beyond FIX comments and savegame/demo header paths; console.c internals; audiolib and sdl_midi; ENet and E/mmulti.c vs K:MMULTI.C; E/tiles.c, E/draw.c, E/cache.c behaviour; scriplib.c and control.c (no ref, mact is not in the supplied dir); game.c rendering, HUD and `main()` body except as listed; `cheats()` (case order differs, not diffed beyond a skim); sprite-type `animatesprites`; whether any original DMO actually plays (no DMO was available; nothing was built or run); Watcom struct packing; 1.3d/1.4 exe behaviour (only the 1.5 source is available); git commits other than those named (c141492, fc9f072, de2d608, dddd52e, b5c9aea) were only listed, not read.
