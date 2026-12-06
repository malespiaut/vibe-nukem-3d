# SPDX-License-Identifier: GPL-2.0-or-later
"""Shared trace format for the DOS oracle and the port. One text line per tic,
state sampled at domovethings() entry. Layouts are the DOS (packed) ones."""
import struct, zlib

MAXSPRITES, MAXSTATUS = 4096, 1024
PS_SIZE = 911
# raw-stream magic -> sizeof(player_struct) in that EXE. shortcut: only the 1.5 layout is decoded; for 1.3D
# the player bytes are hashed raw and pos/ang print as 0, upgrade when the 1.3D struct is mapped.
PS_SIZES = {0x43525444: 911, 0x32525444: 911, 0x44335444: 1362, 0x48335444: 1362}
# Magics whose header also carries the address of script[] and whose records end with hittype[],
# with that EXE's MAXSCRIPTSIZE: 'DTR2' (1.5) and 'DT3H' (1.3D).
HIT_MAGICS = {0x32525444: 20460, 0x48335444: 20000}
HIT_SIZE = 71

from psfields import PS_FIELDS

# Player fields that are not simulation state and are zeroed before comparing:
#   scream_voice  audio voice handle
#   palette       pointer
#   visibility    changed once per rendered frame in displayrooms() (GAME.C:2970), so frame-rate dependent on DOS too
NOT_SIM = ('scream_voice', 'palette', 'visibility')

PS13_SIZE, PS13_VISIBILITY = 1362, 616   # 1.3D: the one field two runs of the EXE disagree on (a long, same offset as in 1.5)

def canon_ps(ps):
    if len(ps) == PS13_SIZE:
        return ps[:PS13_VISIBILITY] + bytes(4) + ps[PS13_VISIBILITY + 4:]
    if len(ps) != PS_SIZE:
        return ps
    b = bytearray(ps)
    for name, off, sz, n in PS_FIELDS:
        if name in NOT_SIM:
            b[off:off + sz * n] = bytes(sz * n)
    return bytes(b)

def live_sprites(spr):
    return [i for i in range(MAXSPRITES) if struct.unpack_from('<h', spr, i * 44 + 26)[0] != MAXSTATUS]

APLAYER, CLOUDYSKIES, SECTOREFFECTOR, MUSICANDSFX = 1405, 79, 1, 5

def canon_sprite(spr, i):
    """Sprite i without the bytes that are not simulation state.
    filler (19): never written by the game; on DOS a new sprite keeps what the slot held before, which at
        level start is CON label text (GAME.C:7109 parks labels in sprite[]).
    yoffset (23) of player sprites: written by animatesprites() once per rendered frame (GAME.C:5317).
    yvel (34) of the demo camera, sector effector 27: displayrooms() clamps it once per rendered frame
        (GAME.C:2795), so apply the same clamp here."""
    b = bytearray(spr[i * 44:i * 44 + 44])
    b[19] = 0
    picnum, yvel, lotag = struct.unpack_from('<h', b, 14)[0], struct.unpack_from('<h', b, 34)[0], struct.unpack_from('<h', b, 38)[0]
    if picnum == APLAYER:
        b[23] = 0
    if picnum == SECTOREFFECTOR and lotag == 27:
        struct.pack_into('<h', b, 34, -100 if yvel < 0 else 300 if yvel > 199 else yvel)
    return bytes(b)

def canon_sectors(sec):
    """Cloud ceilings pan once per rendered frame in moveclouds() (GAME.C:2211): mask their panning."""
    b = bytearray(sec)
    for o in range(0, len(b), 40):
        ceilingstat, _, ceilingpicnum = struct.unpack_from('<3h', b, o + 12)
        if ceilingstat & 1 and ceilingpicnum == CLOUDYSKIES:
            b[o + 22:o + 24] = b'\0\0'
    return bytes(b)

def canon_hit(hit, spr, i, script, words):
    """hittype[i] without what is not comparable.
    dispicnum (15): written by animatesprites() once per rendered frame.
    ang (3): only written when a weapon hits, and only read while extra >= 0; until then it holds what the
        memory held before, which on DOS is CON label text.
    temp_data (47..70): a CON actor keeps pointers into script[] there; turn them into word indexes.
    T1, T2, T5 of MUSICANDSFX sprites: movefx() keeps SoundToggle, "is playing" and a countdown
        there (ACTORS.C movefx), so they follow the sound set-up, not the simulation."""
    b = bytearray(hit[i * HIT_SIZE:(i + 1) * HIT_SIZE])
    b[15:17] = b'\0\0'
    if struct.unpack_from('<h', b, 5)[0] < 0:   # extra < 0: no hit pending, so ang was never written for it
        b[3:5] = b'\0\0'
    if struct.unpack_from('<h', spr, i * 44 + 14)[0] == MUSICANDSFX:
        b[47:55] = bytes(8); b[63:67] = bytes(4)   # T1, T2, T5
    for o in range(47, 71, 4):
        v = struct.unpack_from('<I', b, o)[0]
        if script <= v < script + words * 4:
            struct.pack_into('<I', b, o, 0x80000000 | (v - script) >> 2)
    return bytes(b)

def trace_line(tic, seed, players, spr, sec, wal, hit=None, script=0, words=0):
    live = live_sprites(spr)
    hitcol = ' hit=%08x' % zlib.crc32(b''.join(canon_hit(hit, spr, i, script, words) for i in live)) if hit else ''
    blob = b''.join(struct.pack('<H', i) + canon_sprite(spr, i) for i in live)
    px, py, pz, ang = struct.unpack_from('<3i', players[0], 532) + struct.unpack_from('<h', players[0], 644) if len(players[0]) == PS_SIZE else (0, 0, 0, 0)
    return '%d seed=%08x pos=%d,%d,%d ang=%d ps=%08x nspr=%d spr=%08x sec=%08x wal=%08x' % (
        tic, seed, px, py, pz, ang, zlib.crc32(b''.join(players)), len(live),
        zlib.crc32(blob), zlib.crc32(canon_sectors(sec)), zlib.crc32(wal)) + hitcol

def dump(prefix, tic, players, spr, sec, wal, hit=None, script=0, words=0):
    canon = b''.join(canon_hit(hit, spr, i, script, words) for i in range(MAXSPRITES)) if hit else b''
    for name, blob in (('ps', b''.join(players)), ('sprite', spr), ('sector', sec), ('wall', wal), ('hit', canon)):
        open('%s.tic%d.%s' % (prefix, tic, name), 'wb').write(blob)

def short_line(line):
    """Short form: CRC32 of the full line (no newline), 8 hex digits."""
    return '%08x' % zlib.crc32(line.encode())

def is_short(lines):
    hexdigits = '0123456789abcdef'
    return bool(lines) and all(len(l) == 8 and all(c in hexdigits for c in l) for l in lines)
