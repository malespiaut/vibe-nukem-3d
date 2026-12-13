// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The script dump of docs/trace-format.md, section "Script dump": the tables the CON compiler
// fills, in the order and the layout of tools/trace/scriptlib.py, little-endian.
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <duke3d.h>
#include <plat_file.h>
#include <plat_types.h>

#include "script_dump.h"

enum {
    DUMP_MAGIC = 0x43534e44,
    NAME_BYTES = 24,
    EXE_TILES = 6144,  // MAXTILES of RECON: BUILD.H:10; the port's is larger
    STARTUP_WORDS = 31,
};

// docs/trace-format.md: a pointer into script[] is written as SCRIPT_WORD | its word index.
#define SCRIPT_WORD 0x80000000u

// The tables written as they are: the port's arrays have the EXE's sizes.
_Static_assert(sizeof volume_names == 4 * 33, "volume_names");
_Static_assert(sizeof skill_names == 5 * 33, "skill_names");
_Static_assert(sizeof level_names == 44 * 33, "level_names");
_Static_assert(sizeof level_file_names == 44 * 128, "level_file_names");
_Static_assert(sizeof partime == 44 * 4, "partime");
_Static_assert(sizeof designertime == 44 * 4, "designertime");
_Static_assert(sizeof music_fn == 44 * 13, "music_fn");
_Static_assert(sizeof env_music_fn == 4 * 13, "env_music_fn");
_Static_assert(sizeof fta_quotes == 192 * 64, "fta_quotes");
_Static_assert(sizeof sounds == 450 * 14, "sounds");
_Static_assert(sizeof soundps == 450 * 2, "soundps");
_Static_assert(sizeof soundpe == 450 * 2, "soundpe");
_Static_assert(sizeof soundvo == 450 * 2, "soundvo");
_Static_assert(sizeof soundm == 450, "soundm");
_Static_assert(sizeof soundpr == 450, "soundpr");
_Static_assert(sizeof betaname == 80, "betaname");
_Static_assert(sizeof actortype >= EXE_TILES, "actortype");

static FILE *file;
static const char *path;

// The largest section, script[], built here before it is written.
static u8 words[MAXSCRIPTSIZE * 4];

static void fail(const char *what, const char *why)
{
    fprintf(stderr, "script_dump: %s: %s: %s\n", path, what, why);
    exit(EXIT_FAILURE);
}

static void put(const void *data, usize count)
{
    if (plat_fwrite(data, 1, count, file) != count) {
        fail("cannot write", strerror(errno));
    }
}

static void put_u32(u8 *out, u32 v)
{
    for (u32 b = 0; b < 4; b++) {
        out[b] = (u8)(v >> (8 * b));
    }
}

static void put_word(u32 v)
{
    u8 b[4];

    put_u32(b, v);
    put(b, sizeof b);
}

// A section: its name padded with zeros, its length, then its bytes.
static void section(const char *name, const void *data, usize count)
{
    char padded[NAME_BYTES];

    memset(padded, 0, sizeof padded);
    memcpy(padded, name, strlen(name));
    put(padded, sizeof padded);
    put_word((u32)count);
    put(data, count);
}

// v as a word of the dump: a pointer into script[] becomes its word index.
static u32 script_word(u64 v)
{
    // script[] holds the low 32 bits of a pointer: the build links with -no-pie.
    u64 base = (u32)(uptr)script;
    u64 end = base + 4u * MAXSCRIPTSIZE;

    if (v >= base && v < end) {
        return SCRIPT_WORD | (u32)((v - base) >> 2);
    }
    return (u32)v;
}

static void script_section(void)
{
    for (u32 i = 0; i < MAXSCRIPTSIZE; i++) {
        put_u32(words + 4 * i, script_word((u32)script[i]));
    }
    section("script", words, sizeof words);
}

// actorscrptr[]: NULL or a pointer into script[].
static void actor_section(void)
{
    for (u32 i = 0; i < EXE_TILES; i++) {
        put_u32(words + 4 * i, script_word((u32)(uptr)actorscrptr[i]));
    }
    section("actorscrptr", words, 4u * EXE_TILES);
}

// The 30 values of gamestartup in the order of its cases, RECON: GAMEDEF.C:7601-7657, each as
// the 32-bit value of its type, then labelcnt.
static void startup_section(void)
{
    static const i32 ammo[] = {PISTOL_WEAPON,   SHOTGUN_WEAPON,    CHAINGUN_WEAPON,
                               RPG_WEAPON,      HANDBOMB_WEAPON,   SHRINKER_WEAPON,
                               DEVISTATOR_WEAPON, TRIPBOMB_WEAPON, FREEZE_WEAPON,
                               GROW_WEAPON};
    i32 v[STARTUP_WORDS];
    u32 n = 0;

    v[n++] = ud.const_visibility;
    v[n++] = impact_damage;
    v[n++] = max_player_health;
    v[n++] = max_armour_amount;
    v[n++] = respawnactortime;
    v[n++] = respawnitemtime;
    v[n++] = dukefriction;
    v[n++] = gc;
    v[n++] = rpgblastradius;
    v[n++] = pipebombblastradius;
    v[n++] = shrinkerblastradius;
    v[n++] = tripbombblastradius;
    v[n++] = morterblastradius;
    v[n++] = bouncemineblastradius;
    v[n++] = seenineblastradius;
    for (u32 k = 0; k < sizeof ammo / sizeof ammo[0]; k++) {
        v[n++] = max_ammo_amount[ammo[k]];
    }
    v[n++] = camerashitable;
    v[n++] = numfreezebounces;
    v[n++] = freezerhurtowner;
    v[n++] = spriteqamount;
    v[n++] = lasermode;
    v[n++] = labelcnt;
    assert(n == STARTUP_WORDS);
    for (u32 i = 0; i < n; i++) {
        put_u32(words + 4 * i, (u32)v[i]);
    }
    section("startup", words, 4u * n);
}

static void tables(void)
{
    script_section();
    actor_section();
    section("actortype", actortype, EXE_TILES);
    section("volume_names", volume_names, sizeof volume_names);
    section("skill_names", skill_names, sizeof skill_names);
    section("level_names", level_names, sizeof level_names);
    section("level_file_names", level_file_names, sizeof level_file_names);
    section("partime", partime, sizeof partime);
    section("designertime", designertime, sizeof designertime);
    section("music_fn", music_fn, sizeof music_fn);
    section("env_music_fn", env_music_fn, sizeof env_music_fn);
    section("fta_quotes", fta_quotes, sizeof fta_quotes);
    section("sounds", sounds, sizeof sounds);
    section("soundps", soundps, sizeof soundps);
    section("soundpe", soundpe, sizeof soundpe);
    section("soundvo", soundvo, sizeof soundvo);
    section("soundm", soundm, sizeof soundm);
    section("soundpr", soundpr, sizeof soundpr);
    section("betaname", betaname, sizeof betaname);
    startup_section();
}

void script_dump(void)
{
    static i32 called;

    if (called) {
        return;
    }
    called = 1;
    path = getenv("DN3D_SCRIPT");
    if (path == NULL) {
        return;
    }
    file = plat_fopen(path, "wb");
    if (file == NULL) {
        fail("cannot open", strerror(errno));
    }

    // The header: the magic, 0 for the address of script[] (the pointer words are indexes
    // already), the size of script[] in words.
    put_word(DUMP_MAGIC);
    put_word(0);
    put_word(MAXSCRIPTSIZE);
    tables();
    if (plat_fclose(file) != 0) {
        fail("cannot write", strerror(errno));
    }
}
