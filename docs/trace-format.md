# Trace format

Code: `tools/trace/tracelib.py`. Test: `tools/trace/test_tracelib.py`. The layouts are the DOS (packed)
ones. State is sampled at the entry of `domovethings()`.

## Line

One text line per tic. `TIC` is the tic number in decimal, counted from 0:

    TIC seed=%08x pos=X,Y,Z ang=A ps=%08x nspr=N spr=%08x sec=%08x wal=%08x hit=%08x

- `seed`: the random seed. `pos`, `ang`: player 0 `posx,posy,posz` (offsets 532, 536, 540) and `ang`
  (644); printed as 0 where the player struct is not 911 bytes (1.3D, until its struct is mapped).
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
i32 @47 to 70. Sprite offsets used: `picnum` 14, `filler` 19, `yoffset` 23, `statnum` 26, `yvel` 34, `lotag` 38.

## Masks

Zeroed before the CRC unless stated. Copied from `docs/evidence/README.md` 1c ("Fields that differ
for a reason that is not a port bug") and the `MUSICANDSFX` row; none is revised here.

| Field | Bytes | Reason |
|---|---|---|
| `ps.scream_voice` | 828..831 | a voice handle returned by `spritesound`, 2003: `PLAYER.C:2867` |
| `ps.palette` | 894..897 | a pointer, 2003: `PREMAP.C:468` |
| `ps.visibility` | 616..619 (also 1.3D, same offset) | changed once per rendered frame in `displayrooms()`, 2003: `GAME.C:2970-2973`, and set to -127 by `animatesprites()` for an `EXPLOSION2`, `GAME.C:5541` |
| sprite `filler` | 19 | never written by the game; holds leftover CON label text on DOS, 2003: `GAME.C:7108-7109` |
| `yoffset` of `APLAYER` (1405) sprites | 23 | `animatesprites()` per rendered frame, 2003: `GAME.C:5317-5318` |
| `yvel` of sector effector 27 (picnum 1, lotag 27) | 34..35 | not zeroed: clamped as `displayrooms()` does (-100 if below 0, 300 if above 199, else unchanged), 2003: `GAME.C:2795-2796` |
| sector ceiling panning when `ceilingstat & 1` and `ceilingpicnum == 79` (`CLOUDYSKIES`) | 22..23 | `moveclouds()` per rendered frame, 2003: `GAME.C:2211-2227` |
| `hittype.dispicnum` | 15..16 | written by `animatesprites()` per frame, 2003: `GAME.C:5465`, `5477`, `5621`; read only in `animatesprites()` itself, at `GAME.C:5464`, `5475`, `5599` |
| `hittype.ang` while `extra < 0` | 3..4 | written only on a weapon hit; before that, leftover memory |
| `hittype.temp_data[0]`, `[1]`, `[4]` (`T1`, `T2`, `T5` in the CON source's numbering) of `MUSICANDSFX` (5) sprites | 47..54, 63..66 | `movefx()` keeps `SoundToggle` (`T2`), "is playing" (`T1`) and a countdown to the next random sound (`T5`) there, so they follow the sound set-up, 2003: `ACTORS.C:1327-1331`, `1370`, `1380-1386` |

Not a mask but a re-encoding: a `temp_data` word `v` with `script <= v < script + 4 * words` (the
script base and size come from the raw header; `MAXSCRIPTSIZE` 20460 in 1.5, 20000 in 1.3D) becomes
`0x80000000 | (v - script) >> 2`.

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
