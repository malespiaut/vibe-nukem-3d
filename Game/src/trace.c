// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The trace line of docs/trace-format.md. Each record is written field by field in the DOS
// (packed) layout, masked as that file says, and hashed with CRC32 (zlib polynomial).
#include <errno.h>
#include <inttypes.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <duke3d.h>
#include <plat_frame.h>
#include <plat_types.h>
#include <plat_file.h>

#include "script_word.h"
#include "trace.h"

extern i32 lastvisinc;

enum {
    SPRITE_BYTES = 44,
    SECTOR_BYTES = 40,
    WALL_BYTES = 32,
    HIT_BYTES = 71,
    RECSTAT_PLAYBACK = 2,
    LINE_BYTES = 256,
};

// Byte offsets in the DOS records that a mask or the re-encoding writes.
enum {
    SPR_YOFFSET = 23,
    SPR_YVEL = 34,
    SEC_CEILINGPANNING = 22,
    HIT_ANG = 3,
    HIT_TEMP_DATA = 47,
    TEMP_DATA_COUNT = 6,
};

// lotag of sector effector 27, the demo camera.
enum { SE_CAMERA = 27 };

typedef enum { FIELD_KEPT, FIELD_MASKED } field_mask;

// One field of a host struct and its place in the DOS record, which follows the previous row.
typedef struct {
    u16 host_offset;
    u8 host_size;  // bytes of one element in the host struct
    u8 dos_size;   // bytes of one element in the DOS record
    u8 count;
    u8 mask;       // field_mask: FIELD_MASKED is written as zeros
} field;

#define COUNT(a) (sizeof(a) / sizeof((a)[0]))
#define K FIELD_KEPT
#define M FIELD_MASKED
#define HOST_SIZE(T, name, n) (sizeof(((T *)0)->name) / (n))
#define ROW(T, name, dos, n, mask) {offsetof(T, name), HOST_SIZE(T, name, n), dos, n, mask},
#define DOS_SIZE(name, dos, n, mask) +(dos) * (n)
// A host element narrower than the DOS one would need sign extension, which put_fields lacks.
#define WIDE(T, name, dos, n) _Static_assert(HOST_SIZE(T, name, n) >= (dos), #name " narrower");

// The 911-byte player record, offsets in tools/trace/psfields.py.
#define PS_FIELDS(X) \
    X(zoom, 4, 1, K) X(exitx, 4, 1, K) X(exity, 4, 1, K) X(loogiex, 4, 64, K) X(loogiey, 4, 64, K) \
    X(numloogs, 4, 1, K) X(loogcnt, 4, 1, K) X(posx, 4, 1, K) X(posy, 4, 1, K) X(posz, 4, 1, K) \
    X(horiz, 4, 1, K) X(ohoriz, 4, 1, K) X(ohorizoff, 4, 1, K) X(invdisptime, 4, 1, K) \
    X(bobposx, 4, 1, K) X(bobposy, 4, 1, K) X(oposx, 4, 1, K) X(oposy, 4, 1, K) X(oposz, 4, 1, K) \
    X(pyoff, 4, 1, K) X(opyoff, 4, 1, K) X(posxv, 4, 1, K) X(posyv, 4, 1, K) X(poszv, 4, 1, K) \
    X(last_pissed_time, 4, 1, K) X(truefz, 4, 1, K) X(truecz, 4, 1, K) X(player_par, 4, 1, K) \
    X(visibility, 4, 1, M) X(bobcounter, 4, 1, K) X(weapon_sway, 4, 1, K) X(pals_time, 4, 1, K) \
    X(randomflamex, 4, 1, K) X(crack_time, 4, 1, K) X(aim_mode, 4, 1, K) X(ang, 2, 1, K) \
    X(oang, 2, 1, K) X(angvel, 2, 1, K) X(cursectnum, 2, 1, K) X(look_ang, 2, 1, K) \
    X(last_extra, 2, 1, K) X(subweapon, 2, 1, K) X(ammo_amount, 2, 12, K) \
    X(wackedbyactor, 2, 1, K) X(frag, 2, 1, K) X(fraggedself, 2, 1, K) X(curr_weapon, 2, 1, K) \
    X(last_weapon, 2, 1, K) X(tipincs, 2, 1, K) X(horizoff, 2, 1, K) X(wantweaponfire, 2, 1, K) \
    X(holoduke_amount, 2, 1, K) X(newowner, 2, 1, K) X(hurt_delay, 2, 1, K) \
    X(hbomb_hold_delay, 2, 1, K) X(jumping_counter, 2, 1, K) X(airleft, 2, 1, K) \
    X(knee_incs, 2, 1, K) X(access_incs, 2, 1, K) X(fta, 2, 1, K) X(ftq, 2, 1, K) \
    X(access_wallnum, 2, 1, K) X(access_spritenum, 2, 1, K) X(kickback_pic, 2, 1, K) \
    X(got_access, 2, 1, K) X(weapon_ang, 2, 1, K) X(firstaid_amount, 2, 1, K) \
    X(somethingonplayer, 2, 1, K) X(on_crane, 2, 1, K) X(i, 2, 1, K) \
    X(one_parallax_sectnum, 2, 1, K) X(over_shoulder_on, 2, 1, K) X(random_club_frame, 2, 1, K) \
    X(fist_incs, 2, 1, K) X(one_eighty_count, 2, 1, K) X(cheat_phase, 2, 1, K) \
    X(dummyplayersprite, 2, 1, K) X(extra_extra8, 2, 1, K) X(quick_kick, 2, 1, K) \
    X(heat_amount, 2, 1, K) X(actorsqu, 2, 1, K) X(timebeforeexit, 2, 1, K) \
    X(customexitsound, 2, 1, K) X(weaprecs, 2, 16, K) X(weapreccnt, 2, 1, K) \
    X(interface_toggle_flag, 2, 1, K) X(rotscrnang, 2, 1, K) X(dead_flag, 2, 1, K) \
    X(show_empty_weapon, 2, 1, K) X(scuba_amount, 2, 1, K) X(jetpack_amount, 2, 1, K) \
    X(steroids_amount, 2, 1, K) X(shield_amount, 2, 1, K) X(holoduke_on, 2, 1, K) \
    X(pycount, 2, 1, K) X(weapon_pos, 2, 1, K) X(frag_ps, 2, 1, K) X(transporter_hold, 2, 1, K) \
    X(last_full_weapon, 2, 1, K) X(footprintshade, 2, 1, K) X(boot_amount, 2, 1, K) \
    X(scream_voice, 4, 1, M) X(gm, 1, 1, K) X(on_warping_sector, 1, 1, K) \
    X(footprintcount, 1, 1, K) X(hbomb_on, 1, 1, K) X(jumping_toggle, 1, 1, K) \
    X(rapid_fire_hold, 1, 1, K) X(on_ground, 1, 1, K) X(name, 1, 32, K) X(inven_icon, 1, 1, K) \
    X(buttonpalette, 1, 1, K) X(jetpack_on, 1, 1, K) X(spritebridge, 1, 1, K) \
    X(lastrandomspot, 1, 1, K) X(scuba_on, 1, 1, K) X(footprintpal, 1, 1, K) X(heat_on, 1, 1, K) \
    X(holster_weapon, 1, 1, K) X(falling_counter, 1, 1, K) X(gotweapon, 1, 12, K) \
    X(refresh_inventory, 1, 1, K) X(palette, 4, 1, M) X(toggle_key_flag, 1, 1, K) \
    X(knuckle_incs, 1, 1, K) X(walking_snd_toggle, 1, 1, K) X(palookup, 1, 1, K) \
    X(hard_landing, 1, 1, K) X(max_secret_rooms, 1, 1, K) X(secret_rooms, 1, 1, K) \
    X(pals, 1, 3, K) X(max_actors_killed, 1, 1, K) X(actors_killed, 1, 1, K) \
    X(return_to_center, 1, 1, K)

#define SPRITE_FIELDS(X) \
    X(x, 4, 1, K) X(y, 4, 1, K) X(z, 4, 1, K) X(cstat, 2, 1, K) X(picnum, 2, 1, K) \
    X(shade, 1, 1, K) X(pal, 1, 1, K) X(clipdist, 1, 1, K) X(filler, 1, 1, K) \
    X(xrepeat, 1, 1, K) X(yrepeat, 1, 1, K) X(xoffset, 1, 1, K) X(yoffset, 1, 1, K) \
    X(sectnum, 2, 1, K) X(statnum, 2, 1, K) X(ang, 2, 1, K) X(owner, 2, 1, K) \
    X(xvel, 2, 1, K) X(yvel, 2, 1, K) X(zvel, 2, 1, K) X(lotag, 2, 1, K) X(hitag, 2, 1, K) \
    X(extra, 2, 1, K)

#define SECTOR_FIELDS(X) \
    X(wallptr, 2, 1, K) X(wallnum, 2, 1, K) X(ceilingz, 4, 1, K) X(floorz, 4, 1, K) \
    X(ceilingstat, 2, 1, K) X(floorstat, 2, 1, K) X(ceilingpicnum, 2, 1, K) \
    X(ceilingheinum, 2, 1, K) X(ceilingshade, 1, 1, K) X(ceilingpal, 1, 1, K) \
    X(ceilingxpanning, 1, 1, K) X(ceilingypanning, 1, 1, K) X(floorpicnum, 2, 1, K) \
    X(floorheinum, 2, 1, K) X(floorshade, 1, 1, K) X(floorpal, 1, 1, K) \
    X(floorxpanning, 1, 1, K) X(floorypanning, 1, 1, K) X(visibility, 1, 1, K) \
    X(filler, 1, 1, K) X(lotag, 2, 1, K) X(hitag, 2, 1, K) X(extra, 2, 1, K)

#define WALL_FIELDS(X) \
    X(x, 4, 1, K) X(y, 4, 1, K) X(point2, 2, 1, K) X(nextwall, 2, 1, K) \
    X(nextsector, 2, 1, K) X(cstat, 2, 1, K) X(picnum, 2, 1, K) X(overpicnum, 2, 1, K) \
    X(shade, 1, 1, K) X(pal, 1, 1, K) X(xrepeat, 1, 1, K) X(yrepeat, 1, 1, K) \
    X(xpanning, 1, 1, K) X(ypanning, 1, 1, K) X(lotag, 2, 1, K) X(hitag, 2, 1, K) \
    X(extra, 2, 1, K)

#define HIT_FIELDS(X) \
    X(cgg, 1, 1, K) X(picnum, 2, 1, K) X(ang, 2, 1, K) X(extra, 2, 1, K) X(owner, 2, 1, K) \
    X(movflag, 2, 1, K) X(tempang, 2, 1, K) X(actorstayput, 2, 1, K) X(dispicnum, 2, 1, M) \
    X(timetosleep, 2, 1, K) X(floorz, 4, 1, K) X(ceilingz, 4, 1, K) X(lastvx, 4, 1, K) \
    X(lastvy, 4, 1, K) X(bposx, 4, 1, K) X(bposy, 4, 1, K) X(bposz, 4, 1, K) \
    X(temp_data, 4, 6, K)

#define PS_ROW(name, dos, n, mask) ROW(struct player_struct, name, dos, n, mask)
#define SPRITE_ROW(name, dos, n, mask) ROW(spritetype, name, dos, n, mask)
#define SECTOR_ROW(name, dos, n, mask) ROW(sectortype, name, dos, n, mask)
#define WALL_ROW(name, dos, n, mask) ROW(walltype, name, dos, n, mask)
#define HIT_ROW(name, dos, n, mask) ROW(struct weaponhit, name, dos, n, mask)
#define PS_WIDE(name, dos, n, mask) WIDE(struct player_struct, name, dos, n)
#define SPRITE_WIDE(name, dos, n, mask) WIDE(spritetype, name, dos, n)
#define SECTOR_WIDE(name, dos, n, mask) WIDE(sectortype, name, dos, n)
#define WALL_WIDE(name, dos, n, mask) WIDE(walltype, name, dos, n)
#define HIT_WIDE(name, dos, n, mask) WIDE(struct weaponhit, name, dos, n)

static const field ps_fields[] = {PS_FIELDS(PS_ROW)};
static const field sprite_fields[] = {SPRITE_FIELDS(SPRITE_ROW)};
static const field sector_fields[] = {SECTOR_FIELDS(SECTOR_ROW)};
static const field wall_fields[] = {WALL_FIELDS(WALL_ROW)};
static const field hit_fields[] = {HIT_FIELDS(HIT_ROW)};

PS_FIELDS(PS_WIDE)
SPRITE_FIELDS(SPRITE_WIDE)
SECTOR_FIELDS(SECTOR_WIDE)
WALL_FIELDS(WALL_WIDE)
HIT_FIELDS(HIT_WIDE)

// Each record's rows add up to its DOS size.
_Static_assert(0 PS_FIELDS(DOS_SIZE) == TRACE_PS_BYTES, "player record size");
_Static_assert(0 SPRITE_FIELDS(DOS_SIZE) == SPRITE_BYTES, "sprite record size");
_Static_assert(0 SECTOR_FIELDS(DOS_SIZE) == SECTOR_BYTES, "sector record size");
_Static_assert(0 WALL_FIELDS(DOS_SIZE) == WALL_BYTES, "wall record size");
_Static_assert(0 HIT_FIELDS(DOS_SIZE) == HIT_BYTES, "hittype record size");

// The value of a host element of size bytes, zero-extended.
static u64 read_host(const u8 *src, u8 size)
{
    u8 v8 = 0;
    u16 v16 = 0;
    u32 v32 = 0;
    u64 v64 = 0;

    switch (size) {
    case 1:
        memcpy(&v8, src, 1);
        return v8;
    case 2:
        memcpy(&v16, src, 2);
        return v16;
    case 4:
        memcpy(&v32, src, 4);
        return v32;
    default:
        memcpy(&v64, src, 8);
        return v64;
    }
}

// The DOS record of host, little-endian, row after row.
static void put_fields(const field *rows, usize count, const void *host, u8 *out)
{
    const u8 *base = host;

    for (usize r = 0; r < count; r++) {
        const field *f = &rows[r];

        for (u32 k = 0; k < f->count; k++) {
            u64 v = 0;

            if (f->mask == FIELD_KEPT) {
                v = read_host(base + f->host_offset + k * f->host_size, f->host_size);
            }
            for (u32 b = 0; b < f->dos_size; b++) {
                *out++ = (u8)(v >> (8 * b));
            }
        }
    }
}

static u32 get_u32(const u8 *b)
{
    return (u32)b[0] | (u32)b[1] << 8 | (u32)b[2] << 16 | (u32)b[3] << 24;
}

static void put_u16(u8 *b, u16 v)
{
    b[0] = (u8)v;
    b[1] = (u8)(v >> 8);
}

static void put_u32(u8 *b, u32 v)
{
    put_u16(b, (u16)v);
    put_u16(b + 2, (u16)(v >> 16));
}

void trace_player(const struct player_struct *p, u8 out[TRACE_PS_BYTES])
{
    put_fields(ps_fields, COUNT(ps_fields), p, out);
}

u32 trace_ps_crc(const struct player_struct *players, i32 count)
{
    u8 record[TRACE_PS_BYTES];
    u32 crc = 0;

    for (i32 i = 0; i < count; i++) {
        trace_player(&players[i], record);
        crc = plat_crc32(crc, record, sizeof record);
    }
    return crc;
}

static i32 live_sprites(void)
{
    i32 live = 0;

    for (i32 i = 0; i < MAXSPRITES; i++) {
        if (sprite[i].statnum != MAXSTATUS) {
            live++;
        }
    }
    return live;
}

// The yvel that displayrooms() leaves to a camera, 2003: GAME.C:2795-2796.
static i16 camera_yvel(i16 yvel)
{
    if (yvel < 0) {
        return -100;
    }
    if (yvel > 199) {
        return 300;
    }
    return yvel;
}

// `spr`: for each live sprite, its index (u16) and its masked record.
static u32 sprites_crc(void)
{
    u8 record[2 + SPRITE_BYTES];
    u32 crc = 0;

    for (i32 i = 0; i < MAXSPRITES; i++) {
        const spritetype *s = &sprite[i];

        if (s->statnum == MAXSTATUS) {
            continue;
        }
        put_u16(record, (u16)i);
        put_fields(sprite_fields, COUNT(sprite_fields), s, record + 2);

        // yoffset of a player sprite: animatesprites() per frame.
        if (s->picnum == APLAYER) {
            record[2 + SPR_YOFFSET] = 0;
        }

        // yvel of sector effector 27, the demo camera: clamped, not zeroed.
        if (s->picnum == SECTOREFFECTOR && s->lotag == SE_CAMERA) {
            put_u16(record + 2 + SPR_YVEL, (u16)camera_yvel(s->yvel));
        }
        crc = plat_crc32(crc, record, sizeof record);
    }
    return crc;
}

// `sec`: numsectors masked records.
static u32 sectors_crc(void)
{
    u8 record[SECTOR_BYTES];
    u32 crc = 0;

    for (i32 i = 0; i < numsectors; i++) {
        const sectortype *s = &sector[i];

        put_fields(sector_fields, COUNT(sector_fields), s, record);

        // Ceiling panning of cloudy skies: moveclouds() per frame.
        if ((s->ceilingstat & 1) && s->ceilingpicnum == CLOUDYSKIES) {
            put_u16(record + SEC_CEILINGPANNING, 0);
        }
        crc = plat_crc32(crc, record, sizeof record);
    }
    return crc;
}

// `wal`: numwalls records, unmasked.
static u32 walls_crc(void)
{
    u8 record[WALL_BYTES];
    u32 crc = 0;

    for (i32 i = 0; i < numwalls; i++) {
        put_fields(wall_fields, COUNT(wall_fields), &wall[i], record);
        crc = plat_crc32(crc, record, sizeof record);
    }
    return crc;
}

// temp_data words in the range of script addresses become word indexes (script_canon).
static void encode_script(u8 *temp_data)
{
    for (u32 k = 0; k < TEMP_DATA_COUNT; k++) {
        put_u32(temp_data + 4 * k, script_canon(get_u32(temp_data + 4 * k)));
    }
}

// `hit`: hittype[] of each live sprite, masked and re-encoded.
static u32 hits_crc(void)
{
    u8 record[HIT_BYTES];
    u32 crc = 0;

    for (i32 i = 0; i < MAXSPRITES; i++) {
        if (sprite[i].statnum == MAXSTATUS) {
            continue;
        }
        put_fields(hit_fields, COUNT(hit_fields), &hittype[i], record);

        // ang while extra < 0: written only on a weapon hit.
        if (hittype[i].extra < 0) {
            put_u16(record + HIT_ANG, 0);
        }

        // T1, T2, T5 of MUSICANDSFX: movefx() keeps the sound state there.
        if (sprite[i].picnum == MUSICANDSFX) {
            memset(record + HIT_TEMP_DATA, 0, 2 * 4);
            memset(record + HIT_TEMP_DATA + 4 * 4, 0, 4);
        }
        encode_script(record + HIT_TEMP_DATA);
        crc = plat_crc32(crc, record, sizeof record);
    }
    return crc;
}

static void fail(const char *path, const char *what, const char *why)
{
    fprintf(stderr, "trace: %s: %s: %s\n", path, what, why);
    exit(EXIT_FAILURE);
}

i32 trace_tics_limit(const char *value)
{
    i64 n = 0;

    if (value == NULL || *value == '\0') {
        return 0;
    }
    for (const char *c = value; *c != '\0'; c++) {
        if (*c < '0' || *c > '9') {
            return 0;
        }
        n = n * 10 + (*c - '0');

        // No tic count reaches it: as no limit.
        if (n > INT32_MAX) {
            return 0;
        }
    }
    return (i32)n;
}

void trace_tic(void)
{
    static i32 opened;
    static FILE *file;
    static const char *path;
    static i32 tic;
    static i32 limit;
    char line[LINE_BYTES];

    if (!opened) {
        opened = 1;
        limit = trace_tics_limit(getenv("DN3D_TRACE_TICS"));
        path = getenv("DN3D_TRACE");
        if (path != NULL) {
            file = plat_fopen(path, "a");
            if (file == NULL) {
                fail(path, "cannot open", strerror(errno));
            }
        }
    }
    if (ud.recstat != RECSTAT_PLAYBACK) {
        return;
    }

    // plat_frame_tic gets the count of the tics of a demo that have begun, plat_frame_hold the
    // number of this tic from 0, as a trace line gives it; both with or without DN3D_TRACE.
    i32 this_tic = tic;
    tic++;
    plat_frame_tic(tic);

    // A frame is wanted at the entry of this tic: the clock on a tic boundary and no muzzle-flash
    // fade left by earlier frames, as steps 1 and 2 of tools/oracle/frames.py have them.
    if (plat_frame_hold(this_tic)) {
        totalclock = lockclock + TICSPERFRAME;
        lastvisinc = 0;
    }
    if (file == NULL) {
        return;
    }

    // One line of docs/trace-format.md, full form.
    i32 n = snprintf(line, sizeof line,
                     "%" PRId32 " seed=%08" PRIx32 " pos=%" PRId32 ",%" PRId32 ",%" PRId32
                     " ang=%d ps=%08" PRIx32 " nspr=%" PRId32 " spr=%08" PRIx32
                     " sec=%08" PRIx32 " wal=%08" PRIx32 " hit=%08" PRIx32 "\n",
                     this_tic, (u32)randomseed, ps[0].posx, ps[0].posy, ps[0].posz, ps[0].ang,
                     trace_ps_crc(ps, ud.multimode), live_sprites(), sprites_crc(),
                     sectors_crc(), walls_crc(), hits_crc());
    if (n < 0 || (usize)n >= sizeof line) {
        fail(path, "cannot format", "line too long");
    }
    if (plat_fputs(line, file) == EOF || plat_fflush(file) != 0) {
        fail(path, "cannot write", strerror(errno));
    }

    // The port ends by itself, so that atexit work such as coverage data is written.
    if (tic == limit) {
        exit(EXIT_SUCCESS);
    }
}
