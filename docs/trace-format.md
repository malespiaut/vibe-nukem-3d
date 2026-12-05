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
