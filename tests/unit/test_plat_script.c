// SPDX-License-Identifier: GPL-2.0-or-later
// plat_script_next, plat_script_key and plat_script_on. Usage: test_plat_script FILE | none
// FILE: the test writes three records to FILE and sets DN3D_INPUT to it. none: no variable.
#define _POSIX_C_SOURCE 200809L // setenv, unsetenv

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <plat_script.h>
#include <plat_types.h>

#ifdef _WIN32
// _putenv_s with an empty value removes the variable.
#define setenv(name, value, overwrite) _putenv_s(name, value)
#define unsetenv(name) _putenv_s(name, "")
#endif

enum { RECORDS = 3, RECORD_BYTES = 10, QUIT_BITS = 0x04000000, KEY = 0x46, SENTINEL = 0x5a };

// avel, horz, fvel, svel, bits of each record: each field differs from the others.
static const struct plat_script_input want[RECORDS] = {
    {.avel = 1, .horz = 2, .fvel = 3, .svel = 4, .bits = 5},
    {.avel = -128, .horz = 127, .fvel = -32768, .svel = 32767, .bits = 0xffffffffu},
    {.avel = -5, .horz = 7, .fvel = -1160, .svel = 1230, .bits = 0x80000024u},
};

// The 10 bytes of r, little-endian.
static void put_record(u8 *b, const struct plat_script_input *r)
{
    u16 fvel = (u16)r->fvel;
    u16 svel = (u16)r->svel;

    b[0] = (u8)r->avel;
    b[1] = (u8)r->horz;
    b[2] = (u8)(fvel & 0xff);
    b[3] = (u8)(fvel >> 8);
    b[4] = (u8)(svel & 0xff);
    b[5] = (u8)(svel >> 8);
    for (i32 i = 0; i < 4; i++) {
        b[6 + i] = (u8)(r->bits >> (8 * i));
    }
}

static void write_records(const char *path)
{
    u8 bytes[RECORDS * RECORD_BYTES];
    FILE *f = fopen(path, "wb");

    assert(f != NULL);
    for (i32 i = 0; i < RECORDS; i++) {
        put_record(bytes + i * RECORD_BYTES, &want[i]);
    }
    usize n = fwrite(bytes, 1, sizeof bytes, f);
    assert(n == sizeof bytes);
    assert(fclose(f) == 0);
}

// No key before the quit record; each field of each record.
static void records(void)
{
    struct plat_input_event key = {0};

    for (i32 i = 0; i < RECORDS; i++) {
        struct plat_script_input got = {0};
        assert(plat_script_key(&key) == 0);
        assert(plat_script_next(&got) == 1);
        assert(got.avel == want[i].avel);
        assert(got.horz == want[i].horz);
        assert(got.fvel == want[i].fvel);
        assert(got.svel == want[i].svel);
        assert(got.bits == want[i].bits);
    }
}

// The quit record twice, then a key on the second call and none on the first and third.
static void after_the_end(void)
{
    struct plat_input_event key = {0};

    for (i32 i = 0; i < 2; i++) {
        struct plat_script_input got = {.avel = 1, .horz = 1, .fvel = 1, .svel = 1, .bits = 1};
        assert(plat_script_next(&got) == 1);
        assert(got.avel == 0);
        assert(got.horz == 0);
        assert(got.fvel == 0);
        assert(got.svel == 0);
        assert(got.bits == QUIT_BITS);
    }
    assert(plat_script_key(&key) == 0);
    assert(plat_script_key(&key) == 1);
    assert(key.kind == PLAT_INPUT_KEYS);
    assert(key.count == 1);
    assert(key.bytes[0] == KEY);
    memset(&key, SENTINEL, sizeof key);
    assert(plat_script_key(&key) == 0);
    assert(key.kind == SENTINEL);
    assert(plat_script_on() == 1);
}

// No variable: 0, *out not written, no key.
static void none(void)
{
    struct plat_script_input got = {0};
    struct plat_script_input before = {0};
    struct plat_input_event key = {0};

    assert(unsetenv("DN3D_INPUT") == 0);
    assert(plat_script_on() == 0);
    memset(&got, SENTINEL, sizeof got);
    memcpy(&before, &got, sizeof got);
    assert(plat_script_next(&got) == 0);
    assert(memcmp(&got, &before, sizeof got) == 0);
    assert(plat_script_key(&key) == 0);
    assert(plat_script_next(&got) == 0);
    assert(plat_script_key(&key) == 0);
    assert(plat_script_on() == 0);
}

i32 main(i32 argc, char **argv)
{
    assert(argc == 2);
    if (strcmp(argv[1], "none") == 0) {
        none();
        puts("plat_script_none: ok");
        return 0;
    }

    const char *path = argv[1];
    write_records(path);
    assert(setenv("DN3D_INPUT", path, 1) == 0);
    assert(plat_script_on() == 1);
    records();
    after_the_end();
    assert(remove(path) == 0);
    puts("plat_script: ok");
    return 0;
}
