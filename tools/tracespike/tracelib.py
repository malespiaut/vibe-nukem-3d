"""Shared trace format for the DOS oracle and the port. One text line per tic,
state sampled at domovethings() entry. Layouts are the DOS (packed) ones."""
import struct, zlib

MAXSPRITES, MAXSTATUS = 4096, 1024
PS_SIZE = 911
# raw-stream magic -> sizeof(player_struct) in that EXE. shortcut: only the 1.5 layout is decoded; for 1.3D
# the player bytes are hashed raw and pos/ang print as 0, upgrade when the 1.3D struct is mapped.
PS_SIZES = {0x43525444: 911, 0x44335444: 1362}

from psfields import PS_FIELDS

# Player fields that are not simulation state and are zeroed before comparing:
#   scream_voice  audio voice handle
#   palette       pointer
#   visibility    changed once per rendered frame in displayrooms() (GAME.C:2970), so frame-rate dependent on DOS too
NOT_SIM = ('scream_voice', 'palette', 'visibility')

def canon_ps(ps):
    if len(ps) != PS_SIZE:
        return ps
    b = bytearray(ps)
    for name, off, sz, n in PS_FIELDS:
        if name in NOT_SIM:
            b[off:off + sz * n] = bytes(sz * n)
    return bytes(b)

def live_sprites(spr):
    return [i for i in range(MAXSPRITES) if struct.unpack_from('<h', spr, i * 44 + 26)[0] != MAXSTATUS]

APLAYER, CLOUDYSKIES = 1405, 79

def canon_sprite(spr, i):
    """Sprite i without the bytes that are not simulation state.
    filler (19): never written by the game; on DOS a new sprite keeps what the slot held before, which at
        level start is CON label text (GAME.C:7108 parks labels in sprite[]).
    yoffset (23) of player sprites: written by animatesprites() once per rendered frame (GAME.C:5317)."""
    b = bytearray(spr[i * 44:i * 44 + 44])
    b[19] = 0
    if struct.unpack_from('<h', b, 14)[0] == APLAYER:
        b[23] = 0
    return bytes(b)

def canon_sectors(sec):
    """Cloud ceilings pan once per rendered frame in moveclouds() (GAME.C:2211): mask their panning."""
    b = bytearray(sec)
    for o in range(0, len(b), 40):
        ceilingstat, _, ceilingpicnum = struct.unpack_from('<3h', b, o + 12)
        if ceilingstat & 1 and ceilingpicnum == CLOUDYSKIES:
            b[o + 22:o + 24] = b'\0\0'
    return bytes(b)

def trace_line(tic, seed, players, spr, sec, wal):
    live = live_sprites(spr)
    blob = b''.join(struct.pack('<H', i) + canon_sprite(spr, i) for i in live)
    px, py, pz, ang = struct.unpack_from('<3i', players[0], 532) + struct.unpack_from('<h', players[0], 644) if len(players[0]) == PS_SIZE else (0, 0, 0, 0)
    return '%d seed=%08x pos=%d,%d,%d ang=%d ps=%08x nspr=%d spr=%08x sec=%08x wal=%08x' % (
        tic, seed, px, py, pz, ang, zlib.crc32(b''.join(players)), len(live),
        zlib.crc32(blob), zlib.crc32(canon_sectors(sec)), zlib.crc32(wal))

def dump(prefix, tic, players, spr, sec, wal):
    for name, blob in (('ps', b''.join(players)), ('sprite', spr), ('sector', sec), ('wall', wal)):
        open('%s.tic%d.%s' % (prefix, tic, name), 'wb').write(blob)
