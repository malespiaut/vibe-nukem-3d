# Trace format

Code: `tools/trace/tracelib.py`. Test: `tools/trace/test_tracelib.py`. The layouts are the DOS (packed)
ones. State is sampled at the entry of `domovethings()`.

## Line

One text line per tic. `TIC` is the tic number in decimal, counted from 0:

    TIC seed=%08x pos=X,Y,Z ang=A ps=%08x nspr=N spr=%08x sec=%08x wal=%08x hit=%08x

- `seed`: the random seed. `pos`, `ang`: player 0 `posx,posy,posz` (offsets 532, 536, 540) and `ang`
  (644, in 1.3D 640); printed as 0 where the player record is neither 911 nor 1362 bytes.
- `hit=` is present only where the record carries `hittype[]` (1.5 `DTR2`, 1.3D `DT3H`).
- Every CRC is CRC32 (zlib), lowercase 8 hex digits.

## What each CRC covers

| Column | Bytes |
|---|---|
| `ps` | Players 0 to n-1 end to end. The caller applies the player masks below (`canon_ps`) before `trace_line()` hashes them. 911 bytes each in 1.5 and 1.4, 1362 in 1.3D. |
| `nspr` | Count of live sprites: `statnum != 1024` (`MAXSTATUS`, i16 at sprite offset 26). |
| `spr` | For each live sprite in index order: u16 LE index, then its 44 masked bytes. |
| `sec` | `numsectors` x 40 bytes, masked. |
| `wal` | `numwalls` x 32 bytes, unmasked. |
| `hit` | `hittype[i]`, 71 bytes, masked, for live sprites only in index order. Script pointers in `temp_data` are word indexes (below). |

`hittype` layout (71): `cgg` u8 @0, `picnum` i16 @1, `ang` @3, `extra` @5, `owner` @7, `movflag` @9,
`tempang` @11, `actorstayput` @13, `dispicnum` @15, `timetosleep` @17 (all i16), `floorz` @19,
`ceilingz` @23, `lastvx` @27, `lastvy` @31, `bposx` @35, `bposy` @39, `bposz` @43 (i32), `temp_data[6]`
i32 @47 to 70. Sprite offsets used: `picnum` 14, `yoffset` 23, `statnum` 26, `yvel` 34, `lotag` 38.

## Masks

Zeroed before the CRC unless stated. Copied from `docs/evidence/README.md` 1c ("Fields that differ
for a reason that is not a port bug") and the `MUSICANDSFX` row; none is revised here.

| Field | Bytes | Reason |
|---|---|---|
| `ps.scream_voice` | 828..831; 1.3D 1298..1301 | a voice handle returned by `spritesound`, 2003: `PLAYER.C:2867`; EXE 1.3D 0x48c4b stores what `spritesound` (0x55860) returns |
| `ps.palette` | 894..897; 1.3D 1345..1348 | a pointer, 2003: `PREMAP.C:468`; EXE 1.3D 0x4b1d7 (`resetplayerstats`) stores the address 0x245bc0 |
| `ps.visibility` | 616..619, 1.3D the same | changed once per rendered frame in `displayrooms()`, 2003: `GAME.C:2970-2973`, and set to -127 by `animatesprites()` for an `EXPLOSION2`, `GAME.C:5541`; EXE 1.3D 0x1775b and 0x17768 in `displayrooms` (0x16cc0), 0x1d1d3 for picnum 0x762 |
| `yoffset` of `APLAYER` (1405) sprites | 23 | `animatesprites()` per rendered frame, 2003: `GAME.C:5317-5318` |
| `yvel` of sector effector 27 (picnum 1, lotag 27) | 34..35 | not zeroed: clamped as `displayrooms()` does (-100 if below 0, 300 if above 199, else unchanged), 2003: `GAME.C:2795-2796` |
| sector ceiling panning when `ceilingstat & 1` and `ceilingpicnum == 79` (`CLOUDYSKIES`) | 22..23 | `moveclouds()` per rendered frame, 2003: `GAME.C:2211-2227` |
| `hittype.dispicnum` | 15..16 | written by `animatesprites()` per frame, 2003: `GAME.C:5465`, `5477`, `5621`; read only in `animatesprites()` itself, at `GAME.C:5464`, `5475`, `5599` |
| `hittype.ang` while `extra < 0` | 3..4 | written only on a weapon hit; before that, leftover memory |
| `hittype.temp_data[0]`, `[1]`, `[4]` (`T1`, `T2`, `T5` in the CON source's numbering) of `MUSICANDSFX` (5) sprites | 47..54, 63..66 | `movefx()` keeps `SoundToggle` (`T2`), "is playing" (`T1`) and a countdown to the next random sound (`T5`) there, so they follow the sound set-up, 2003: `ACTORS.C:1327-1331`, `1370`, `1380-1386` |

The player masks are applied by the table of the record's size in `tools/trace/psfields.py`:
`PS_FIELDS` (911 bytes, 1.5 and 1.4), `PS13_FIELDS` (1362 bytes, 1.3D, below).

Not a mask but a re-encoding: a `temp_data` word `v` with `script <= v < script + 4 * words` (the
script base and size come from the raw header; `MAXSCRIPTSIZE` 20460 in 1.5, 20000 in 1.3D) becomes
`0x80000000 | (v - script) >> 2`.

## Player record of 1.3D

`PS13_FIELDS` of `tools/trace/psfields.py`, 1362 bytes, packed: every field follows the one before
with no gap, and no byte is left over. Test: `tools/trace/test_psfields.py`. `ps` of the 1.3D EXE is
at 0x11bd30; the EXE indexes it by 1362, `imul esi, edx, 0x552` then `add esi, 0x11bd30` at 0x47770
(`processinput`, 0x47760). Each row names one instruction of the 1.3D EXE that uses the field at its
offset with the width of the field: a displacement of 0x11bd30 plus the offset, or a register that
holds `ps` plus 1362 times the player. `resetplayerstats` (0x4afe0) puts that address in `eax` at
0x4afe4 and 0x4afff and does not write `eax` again before its call at 0x4b2fe; `resetweapons`
(0x4b310) in `edx` at 0x4b320, `resetprestat` (0x4b450) in `ebx` at 0x4b475, `cheatkeys` (0x53350)
in `esi` at 0x53374, `processinput` in `esi` at 0x47776. An array's count is the room to the next
field, with the loop bound where the EXE has one. The names are those of `PS_FIELDS` where the field
is the same. The 1.3D record has no `subweapon` and no `wantweaponfire`; `aim_mode` is one byte at
1332 where 1.5 has four bytes at 640; `ammo_amount` and `gotweapon` have 11 entries, not 12;
`weaprecs` 256, not 16; `name` 13 bytes, not 32.

| Field | Offset | Size | Count | EXE 1.3D | Instruction |
|---|---|---|---|---|---|
| `zoom` | 0 | 4 | 1 | 0x1f1ad | dword written at `eax + 0x11bd30`, ps + 0 |
| `exitx` | 4 | 4 | 1 | 0x4c0b7 | dword written, displacement 0x11bd34 |
| `exity` | 8 | 4 | 1 | 0x4c0bd | dword written, displacement 0x11bd38 |
| `loogiex` | 12 | 4 | 64 | 0x2a138 | dword written at `ebx + eax*4 + 0x11bd3c`; 256 bytes to `loogiey` |
| `loogiey` | 268 | 4 | 64 | 0x446db | dword read at `eax + 0x11be3c`; 256 bytes to `numloogs` |
| `numloogs` | 524 | 4 | 1 | 0x2a0f7 | dword written, displacement 0x11bf3c |
| `loogcnt` | 528 | 4 | 1 | 0x4b0ae | resetplayerstats: dword written through `eax` |
| `posx` | 532 | 4 | 1 | 0x25811 | dword written, displacement 0x11bf44 |
| `posy` | 536 | 4 | 1 | 0x2581d | dword written, displacement 0x11bf48 |
| `posz` | 540 | 4 | 1 | 0x25829 | dword written, displacement 0x11bf4c |
| `horiz` | 544 | 4 | 1 | 0x4b129 | resetplayerstats: dword written through `eax` |
| `ohoriz` | 548 | 4 | 1 | 0x4b184 | resetplayerstats: dword written through `eax` |
| `ohorizoff` | 552 | 4 | 1 | 0x47922 | processinput: dword written through `esi` |
| `invdisptime` | 556 | 4 | 1 | 0x4b06f | resetplayerstats: dword written through `eax` |
| `bobposx` | 560 | 4 | 1 | 0x2a830 | dword written, displacement 0x11bf60 |
| `bobposy` | 564 | 4 | 1 | 0x2a84d | dword written, displacement 0x11bf64 |
| `oposx` | 568 | 4 | 1 | 0x27e1d | dword written, displacement 0x11bf68 |
| `oposy` | 572 | 4 | 1 | 0x27e39 | dword written, displacement 0x11bf6c |
| `oposz` | 576 | 4 | 1 | 0x27e59 | dword written, displacement 0x11bf70 |
| `pyoff` | 580 | 4 | 1 | 0x4b09a | resetplayerstats: dword written through `eax` |
| `opyoff` | 584 | 4 | 1 | 0x4b0a4 | resetplayerstats: dword written through `eax` |
| `posxv` | 588 | 4 | 1 | 0x4b23f | resetplayerstats: dword written through `eax` |
| `posyv` | 592 | 4 | 1 | 0x4b24c | resetplayerstats: dword written through `eax` |
| `poszv` | 596 | 4 | 1 | 0x4b259 | resetplayerstats: dword written through `eax` |
| `last_pissed_time` | 600 | 4 | 1 | 0x4b080 | resetplayerstats: dword written through `eax` |
| `truefz` | 604 | 4 | 1 | 0x31a7f | dword written, displacement 0x11bf8c |
| `truecz` | 608 | 4 | 1 | 0x31a72 | dword written, displacement 0x11bf90 |
| `player_par` | 612 | 4 | 1 | 0x4b14d | resetplayerstats: dword written through `eax` |
| `visibility` | 616 | 4 | 1 | 0x1d1d3 | dword written, displacement 0x11bf98 |
| `bobcounter` | 620 | 4 | 1 | 0x4b13c | resetplayerstats: dword written through `eax` |
| `weapon_sway` | 624 | 4 | 1 | 0x4b0c1 | resetplayerstats: dword written through `eax` |
| `pals_time` | 628 | 4 | 1 | 0x2d9ab | dword written, displacement 0x11bfa4 |
| `randomflamex` | 632 | 4 | 1 | - | no instruction: the 4 bytes between `pals_time` and `crack_time` |
| `crack_time` | 636 | 4 | 1 | 0x4b0e6 | resetplayerstats: dword written through `eax` |
| `ang` | 640 | 2 | 1 | 0x2583d | word written, displacement 0x11bfb0 |
| `oang` | 642 | 2 | 1 | 0x4cf41 | word written, displacement 0x11bfb2 |
| `angvel` | 644 | 2 | 1 | 0x4b0b8 | resetplayerstats: word written through `eax` |
| `cursectnum` | 646 | 2 | 1 | 0x27e7e | word written, displacement 0x11bfb6 |
| `look_ang` | 648 | 2 | 1 | 0x4b267 | resetplayerstats: word written through `eax` |
| `last_extra` | 650 | 2 | 1 | 0x1da79 | word written, displacement 0x11bfba |
| `ammo_amount` | 652 | 2 | 11 | 0x4b350 | resetweapons: word written at `edx + ebx*2 + 0x28c`, loop bound 11 at 0x4b35a |
| `wackedbyactor` | 674 | 2 | 1 | 0x4b022 | resetplayerstats: word written through `eax` |
| `frag` | 676 | 2 | 1 | 0x4d0f1 | word written, displacement 0x11bfd4 |
| `fraggedself` | 678 | 2 | 1 | 0x4d0e3 | word written, displacement 0x11bfd6 |
| `curr_weapon` | 680 | 2 | 1 | 0x4b295 | resetplayerstats: word read through `eax` |
| `last_weapon` | 682 | 2 | 1 | 0x4b399 | resetweapons: word written -1 through `edx` |
| `tipincs` | 684 | 2 | 1 | 0x4b056 | resetplayerstats: word written through `eax` |
| `horizoff` | 686 | 2 | 1 | 0x4b133 | resetplayerstats: word written through `eax` |
| `holoduke_amount` | 688 | 2 | 1 | 0x1d820 | word written, displacement 0x11bfe0 |
| `newowner` | 690 | 2 | 1 | 0x4b21f | resetplayerstats: word written through `eax` |
| `hurt_delay` | 692 | 2 | 1 | 0x4b102 | resetplayerstats: word written through `eax` |
| `hbomb_hold_delay` | 694 | 2 | 1 | 0x4b0f0 | resetplayerstats: word written through `eax` |
| `jumping_counter` | 696 | 2 | 1 | 0x4b228 | resetplayerstats: word written through `eax` |
| `airleft` | 698 | 2 | 1 | 0x4b15e | resetplayerstats: word written through `eax` |
| `knee_incs` | 700 | 2 | 1 | 0x4b2ee | resetplayerstats: word written through `eax` |
| `access_incs` | 702 | 2 | 1 | 0x50388 | word written, displacement 0x11bfee |
| `fta` | 704 | 2 | 1 | 0x4b04d | resetplayerstats: word written through `eax` |
| `ftq` | 706 | 2 | 1 | 0x4b044 | resetplayerstats: word written through `eax` |
| `access_wallnum` | 708 | 2 | 1 | 0x50401 | word written, displacement 0x11bff4 |
| `access_spritenum` | 710 | 2 | 1 | 0x4b175 | resetplayerstats: word written through `eax` |
| `kickback_pic` | 712 | 2 | 1 | 0x4b2b1 | resetplayerstats: word written through `eax` |
| `got_access` | 714 | 2 | 1 | 0x4b19d | resetplayerstats: word written through `eax` |
| `weapon_ang` | 716 | 2 | 1 | 0x4b2d5 | resetplayerstats: word written through `eax` |
| `firstaid_amount` | 718 | 2 | 1 | 0x1d814 | word written, displacement 0x11bffe |
| `somethingonplayer` | 720 | 2 | 1 | 0x4b27a | resetplayerstats: word written through `eax` |
| `on_crane` | 722 | 2 | 1 | 0x4b29c | resetplayerstats: word written through `eax` |
| `i` | 724 | 2 | 1 | 0x4ced7 | word written, displacement 0x11c004 |
| `one_parallax_sectnum` | 726 | 2 | 1 | 0x4c069 | word written, displacement 0x11c006 |
| `over_shoulder_on` | 728 | 2 | 1 | 0x1de34 | word written, displacement 0x11c008 |
| `random_club_frame` | 730 | 2 | 1 | 0x4b1b3 | resetplayerstats: word written through `eax` |
| `fist_incs` | 732 | 2 | 1 | 0x4b2e5 | resetplayerstats: word written through `eax` |
| `one_eighty_count` | 734 | 2 | 1 | 0x4b283 | resetplayerstats: word written through `eax` |
| `cheat_phase` | 736 | 2 | 1 | 0x4b28c | resetplayerstats: word written through `eax` |
| `dummyplayersprite` | 738 | 2 | 1 | 0x4b0dd | resetplayerstats: word written through `eax` |
| `extra_extra8` | 740 | 2 | 1 | 0x4b0cb | resetplayerstats: word written through `eax` |
| `quick_kick` | 742 | 2 | 1 | 0x4b032 | resetplayerstats: word written through `eax` |
| `heat_amount` | 744 | 2 | 1 | 0x1d7d6 | word written, displacement 0x11c018 |
| `actorsqu` | 746 | 2 | 1 | 0x4b066 | resetplayerstats: word written through `eax` |
| `timebeforeexit` | 748 | 2 | 1 | 0x380d5 | word written, displacement 0x11c01c |
| `customexitsound` | 750 | 2 | 1 | 0x380ff | word written, displacement 0x11c01e |
| `weaprecs` | 752 | 2 | 256 | 0x2d917 | word written at `eax + ebx*2 + 0x11c020`; the count is below 255 (0x2d8ff); 512 bytes to `weapreccnt` |
| `weapreccnt` | 1264 | 2 | 1 | 0x2d90c | word written, displacement 0x11c220 |
| `interface_toggle_flag` | 1266 | 2 | 1 | 0x533e8 | cheatkeys: word written 0 through `esi` |
| `rotscrnang` | 1268 | 2 | 1 | 0x4b216 | resetplayerstats: word written through `eax` |
| `dead_flag` | 1270 | 2 | 1 | 0x4b019 | resetplayerstats: word written through `eax` |
| `show_empty_weapon` | 1272 | 2 | 1 | 0x4b0d4 | resetplayerstats: word written through `eax` |
| `scuba_amount` | 1274 | 2 | 1 | 0x1d7fa | word written, displacement 0x11c22a |
| `jetpack_amount` | 1276 | 2 | 1 | 0x1d801 | word written, displacement 0x11c22c |
| `steroids_amount` | 1278 | 2 | 1 | 0x4b1e8 | resetplayerstats: word written through `eax` |
| `shield_amount` | 1280 | 2 | 1 | 0x1d7e9 | word written, displacement 0x11c230 |
| `holoduke_on` | 1282 | 2 | 1 | 0x4b206 | resetplayerstats: word written through `eax` |
| `pycount` | 1284 | 2 | 1 | 0x4b091 | resetplayerstats: word written through `eax` |
| `weapon_pos` | 1286 | 2 | 1 | 0x4b2c5 | resetplayerstats: word written through `eax` |
| `frag_ps` | 1288 | 2 | 1 | 0x26745 | word written, displacement 0x11c238 |
| `transporter_hold` | 1290 | 2 | 1 | 0x4b0f9 | resetplayerstats: word written through `eax` |
| `last_full_weapon` | 1292 | 2 | 1 | 0x4b03b | resetplayerstats: word written through `eax` |
| `footprintshade` | 1294 | 2 | 1 | 0x4b119 | resetplayerstats: word written through `eax` |
| `boot_amount` | 1296 | 2 | 1 | 0x1d7e2 | word written, displacement 0x11c240 |
| `scream_voice` | 1298 | 4 | 1 | 0x48c4b | processinput: dword written with what `spritesound` (0x55860) returns |
| `gm` | 1302 | 1 | 1 | 0x16175 | byte written, displacement 0x11c246 |
| `on_warping_sector` | 1303 | 1 | 1 | 0x4b1c2 | resetplayerstats: byte written through `eax` |
| `footprintcount` | 1304 | 1 | 1 | 0x4b10b | resetplayerstats: byte written through `eax` |
| `hbomb_on` | 1305 | 1 | 1 | 0x2d6d3 | byte compared, displacement 0x11c249 |
| `jumping_toggle` | 1306 | 1 | 1 | 0x4b122 | resetplayerstats: byte written through `eax` |
| `rapid_fire_hold` | 1307 | 1 | 1 | 0x4b167 | resetplayerstats: byte written through `eax` |
| `on_ground` | 1308 | 1 | 1 | 0x4b146 | resetplayerstats: byte written through `eax` |
| `name` | 1309 | 1 | 13 | - | no instruction: the 13 bytes between `on_ground` and `inven_icon` |
| `inven_icon` | 1322 | 1 | 1 | 0x4b1f1 | resetplayerstats: byte written through `eax` |
| `buttonpalette` | 1323 | 1 | 1 | 0x4b05f | resetplayerstats: byte written through `eax` |
| `jetpack_on` | 1324 | 1 | 1 | 0x4b1ff | resetplayerstats: byte written through `eax` |
| `spritebridge` | 1325 | 1 | 1 | 0x4b1c9 | resetplayerstats: byte written through `eax` |
| `lastrandomspot` | 1326 | 1 | 1 | 0x4b4cc | resetprestat: byte written 0 through `ebx` |
| `scuba_on` | 1327 | 1 | 1 | 0x44b6b | byte compared, displacement 0x11c25f |
| `footprintpal` | 1328 | 1 | 1 | 0x4b112 | resetplayerstats: byte written through `eax` |
| `heat_on` | 1329 | 1 | 1 | 0x4b1f8 | resetplayerstats: byte written through `eax` |
| `holster_weapon` | 1330 | 1 | 1 | 0x4b08a | resetplayerstats: byte written through `eax` |
| `falling_counter` | 1331 | 1 | 1 | 0x4b02b | resetplayerstats: byte written through `eax` |
| `aim_mode` | 1332 | 1 | 1 | 0x5339f | cheatkeys: byte written with bit 23 of the input bits |
| `gotweapon` | 1333 | 1 | 11 | 0x4b337 | resetweapons: byte written at `edx + ebx + 0x535`, loop bound 11 at 0x4b33f |
| `refresh_inventory` | 1344 | 1 | 1 | 0x4b079 | resetplayerstats: byte written through `eax` |
| `palette` | 1345 | 4 | 1 | 0x4b1d7 | resetplayerstats: dword written through `eax` |
| `toggle_key_flag` | 1349 | 1 | 1 | 0x4b16e | resetplayerstats: byte written through `eax` |
| `knuckle_incs` | 1350 | 1 | 1 | 0x4b2de | resetplayerstats: byte written through `eax` |
| `walking_snd_toggle` | 1351 | 1 | 1 | 0x4b2ce | resetplayerstats: byte written through `eax` |
| `palookup` | 1352 | 1 | 1 | 0x4ce70 | byte written, displacement 0x11c278 |
| `hard_landing` | 1353 | 1 | 1 | 0x4b236 | resetplayerstats: byte written through `eax` |
| `max_secret_rooms` | 1354 | 1 | 1 | 0x23b32 | byte read, displacement 0x11c27a |
| `secret_rooms` | 1355 | 1 | 1 | 0x23ade | byte read, displacement 0x11c27b |
| `pals` | 1356 | 1 | 3 | 0x2d9a5 | byte written at ps + 1356; +1 and +2 read and written beside it; 3 bytes to `max_actors_killed` |
| `max_actors_killed` | 1359 | 1 | 1 | 0x1a197 | byte incremented, displacement 0x11c27f |
| `actors_killed` | 1360 | 1 | 1 | 0x2c8ed | byte written, displacement 0x11c280 |
| `return_to_center` | 1361 | 1 | 1 | 0x4b157 | resetplayerstats: byte written through `eax` |

## Short form

One line per tic, line 1 for tic 0, holding the CRC32 of the full line's text without its newline as 8 lowercase hex digits. A file is a short trace only when it has lines and every line is that: an empty file and a file mixing both forms are full traces. A full trace
is about 130 bytes per tic, a short one 9. `tools/trace/tracediff.py A B` compares two traces in
either form; a full trace is reduced to its short form when the other is short. Exit 0 if equal, 1 at
the first divergent tic, 1 if the lengths differ, 2 with a usage line if not given two files. Against a short trace only the tic is named.

## Script dump

Code: `tools/trace/scriptlib.py` and `tools/trace/script.py`. Test: `tools/trace/test_script.py`.
What the CON compiler leaves in memory, read at the entry of the first `domovethings()`: by the
port with `DN3D_SCRIPT=FILE` (`Game/src/script_dump.c`, called at the top of `domovethings()`),
by the oracle with `dostrace.py --script FILE`. One file, little-endian: three u32
(`0x43534e44`, the address `script[]` has in the memory read, its size in words), then
sections, each a name of 24 bytes padded with zeros, a u32 length and the bytes. The tables are
those of the 1.5 EXE in its layout, 6144 entries for `actorscrptr[]` and `actortype[]`
(`MAXTILES` of `RECON: BUILD.H:10`; the port's is larger). The dump is game data: `script.py`
keeps it in a temporary directory it removes.

Canonical form: in `script` and `actorscrptr`, a u32 `v` with `script <= v < script + 4 *
20460` becomes `0x80000000 | (v - script) >> 2`, as for `temp_data` above. A CON constant that
falls in the range of one side's addresses is turned too: the two sides then differ, and
`script.py` says so. The port writes the words as it holds them: a word that holds a script
address holds `0x13f0e8` (`SCRIPT_BASE` of `Game/src/script_word.h`, the link address of
`script[]` in the 1.5 EXE) plus 4 times the word index, its header holds `0x13f0e8`, and an
entry of `actorscrptr` without code is 0. `script.py` counts a dump of the port with another
header as none. `tests/script/1.5.txt` holds one line `NAME CRC32` per section (zlib CRC32 of
its canonical bytes, 8 lowercase hex digits), made by `script.py 1.5 --oracle --write` from the
EXE.

| Section | Entries x bytes | EXE 1.5 | Instruction that names it | RECON: `GLOBAL.C` declares, `GAMEDEF.C` writes |
|---|---|---|---|---|
| `script` | 20460 x 4 | 0x13f0e8 | 0x3b2f5 `mov [0x13f0e8], eax` (`*script = scriptptr`) | 111; 8889 (`*script`), the rest through `scriptptr` |
| `actorscrptr` | 6144 x 4 | 0x139088 | 0x3a43e `mov [edx*4 + 0x139088], eax` | 112; 5741, 5880 |
| `actortype` | 6144 x 1 | 0x137888 | 0x3a5a7 `mov [eax + 0x137888], bl` | 115; 5881 |
| `volume_names` | 4 x 33 | 0x185310 | 0x3a8b4 and 0x3a8fe, displacement 0x18530f | 62; 7368, 7378 |
| `skill_names` | 5 x 33 | 0x189359 | 0x3a973 and 0x3a9bd, displacement 0x189358 | 63; 7391, 7401 |
| `level_names` | 44 x 33 | 0x185398 | 0x3abd4 and 0x3ac24, displacement 0x185397 | 60; 7427, 7449, 7459 |
| `level_file_names` | 44 x 128 | 0xee690 | 0x3aa39, displacement 0xee68f | 60; 7417 |
| `partime` | 44 x 4 | 0xf0418 | 0x3ab02 `mov [edx*4 + 0xf0418], ecx` | 61; 7431 |
| `designertime` | 44 x 4 | 0xee560 | 0x3ab7e `mov [edx*4 + 0xee560], ecx` | 61; 7438 |
| `music_fn` | 44 x 13 | 0x185cf4 | 0x39e0b `mov [eax + 0x185cf4], dl` | 120; 5535, 5538 |
| `env_music_fn` | 4 x 13 | 0x185f40 | 0x39e9d `mov [edx + 0x185f40], al` | 121; 5558, 5561 |
| `fta_quotes` | 192 x 64 | 0x1594c8 | 0x3acfe `mov [ecx + edi + 0x1594c8], bh` | 47; 7478, 7488 |
| `sounds` | 450 x 14 | 0x185f88 | 0x3adeb `mov [ecx + eax*2 + 0x185f88], dh` | 70; 7506, 7517 |
| `soundps` | 450 x 2 | 0x184f8c | 0x3ae07 | 68; 7520 |
| `soundpe` | 450 x 2 | 0x184c08 | 0x3ae24 | 68; 7523 |
| `soundpr` | 450 x 1 | 0x187a22 | 0x3ae40 | 69; 7526 |
| `soundm` | 450 x 1 | 0x187860 | 0x3ae5a | 69; 7529 |
| `soundvo` | 450 x 2 | 0x185944 | 0x3ae77 | 68; 7532 |
| `betaname` | 1 x 80 | 0xee510 | 0x3a821 `mov [ebx + 0xee510], ch` | 58; 7344, 7347 |
| `startup` | 31 x 4 | see below | 0x3af2b to 0x3b05a, the cases of the jump table at 0x396e4 | 7601 to 7657 |

`startup` holds, as u32, the 30 values `gamestartup` sets in the order of its parameters
(`RECON: GAMEDEF.C:7591-7663`), then `labelcnt`; a `char` is zero-extended, a `short` and a
`long` sign-extended. Addresses of the EXE, each the operand of the store of its case:
`ud.const_visibility` 0x189983 (0x3af2d), `impact_damage` 0x187850, `max_player_health` 0x187844,
`max_armour_amount` 0x18783c, `respawnactortime` 0xd8338, `respawnitemtime` 0xd833c,
`dukefriction` 0xd8360, `gc` 0x187840, `rpgblastradius` 0x184bbc, `pipebombblastradius` 0x184bc4,
`shrinkerblastradius` 0x184bb0, `tripbombblastradius` 0x184bc0, `morterblastradius` 0x184bd0,
`bouncemineblastradius` 0x184bb4, `seenineblastradius` 0x184bc8, `max_ammo_amount[1]` to `[9]` and
`[11]` from 0x15e328 (0x3aff4 and 0x3afe2), `camerashitable` 0x189d6d (1 byte), `numfreezebounces`
0xd836c, `freezerhurtowner` 0xd8364 (1 byte), `spriteqamount` 0xd8334 (2 bytes), `lasermode`
0x189d6a (1 byte), `labelcnt` 0x187824 (0x39888).
