// SPDX-License-Identifier: GPL-2.0-or-later
// The player record of Game/src/trace.c: DOS offsets and the masks of the `ps` column.
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include <duke3d.h>
#include <trace.h>

// The game state trace.c reads. trace_tic() is not called here.
struct user_defs ud;
struct player_struct ps[MAXPLAYERS];
spritetype sprite[MAXSPRITES];
sectortype sector[MAXSECTORS];
walltype wall[MAXWALLS];
short numsectors, numwalls;
int32_t randomseed;
struct weaponhit hittype[MAXSPRITES];
int32_t script[MAXSCRIPTSIZE];

enum { WEAPONS = 12 };

static int32_t failures;

static void expect(int32_t ok, const char *what)
{
    if (ok) {
        return;
    }
    fprintf(stderr, "test_trace: FAIL: %s\n", what);
    failures++;
}

// value, little-endian, in n bytes of want at offset.
static void put_le(uint8_t *want, uint32_t offset, uint32_t value, uint32_t n)
{
    for (uint32_t b = 0; b < n; b++) {
        want[offset + b] = (uint8_t)(value >> (8 * b));
    }
}

// A record with known values in the tested fields and zeros elsewhere, and its DOS bytes.
static void known_player(struct player_struct *p, uint8_t want[TRACE_PS_BYTES])
{
    memset(p, 0, sizeof *p);
    memset(want, 0, TRACE_PS_BYTES);

    p->zoom = 0x01020304;
    put_le(want, 0, 0x01020304, 4);
    p->posx = 0x05060708;
    put_le(want, 532, 0x05060708, 4);
    p->posz = -0x090a0b0c;
    put_le(want, 540, (uint32_t)-0x090a0b0c, 4);
    p->horiz = 0x0d0e0f10;
    put_le(want, 544, 0x0d0e0f10, 4);
    p->ang = 0x1112;
    put_le(want, 644, 0x1112, 2);
    p->cursectnum = 0x1314;
    put_le(want, 650, 0x1314, 2);
    for (uint32_t k = 0; k < WEAPONS; k++) {
        p->ammo_amount[k] = (short)(0x2000 + 0x101 * k);
        put_le(want, 658 + 2 * k, 0x2000 + 0x101 * k, 2);
    }
    p->frag = -2;
    put_le(want, 684, 0xfffe, 2);
    for (uint32_t k = 0; k < WEAPONS; k++) {
        p->gotweapon[k] = (uint8_t)(0x40 + k);
        want[881 + k] = (uint8_t)(0x40 + k);
    }
    p->return_to_center = 0x7e;
    want[910] = 0x7e;
}

static void test_layout(void)
{
    struct player_struct p;
    uint8_t want[TRACE_PS_BYTES];
    uint8_t got[TRACE_PS_BYTES];

    known_player(&p, want);
    memset(got, 0xaa, sizeof got);
    trace_player(&p, got);
    for (uint32_t i = 0; i < TRACE_PS_BYTES; i++) {
        if (got[i] != want[i]) {
            fprintf(stderr, "test_trace: byte %u is %02x, want %02x\n", (unsigned)i, got[i],
                    want[i]);
            expect(0, "player record bytes");
            return;
        }
    }
}

static void test_masks(void)
{
    struct player_struct p;
    uint8_t want[TRACE_PS_BYTES];
    uint8_t palette = 0;

    known_player(&p, want);
    uint32_t base = trace_ps_crc(&p, 1);

    p.visibility = 0x21222324;
    expect(trace_ps_crc(&p, 1) == base, "visibility (616) changes ps");
    known_player(&p, want);
    p.scream_voice = 0x25262728;
    expect(trace_ps_crc(&p, 1) == base, "scream_voice (828) changes ps");
    known_player(&p, want);
    p.palette = &palette;
    expect(trace_ps_crc(&p, 1) == base, "palette (894) changes ps");
    known_player(&p, want);
    p.posx++;
    expect(trace_ps_crc(&p, 1) != base, "posx (532) leaves ps equal");
}

// The signature that Game/src/funct.h declares.
int main(int argc, char **argv)
{
    (void)argc;
    (void)argv;

    test_layout();
    test_masks();
    if (failures != 0) {
        return 1;
    }
    puts("test_trace: ok");
    return 0;
}
