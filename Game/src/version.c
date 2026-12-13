// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The version of the game data, from the SHA-1 of the base GRP or from the switch /y. Each DOS
// EXE is one version; the port chooses at run time (docs/DIRECTION.md, decision 5).
#include <fcntl.h>
#include <string.h>

#include <plat_file.h>
#include <plat_sha1.h>
#include <plat_types.h>
#include <version.h>

// A file is read in chunks on the stack, at most MAX_CHUNKS of them: 1 GiB.
enum { CHUNK_BYTES = 16384, MAX_CHUNKS = 65536 };

struct row {
    const char *sha1;
    enum version version;
};

// The SHA-1 of the base GRPs, as tools/ci-runner/preflight.sh names them. No row is shareware.
static const struct row rows[] = {
    {"3d508eaf3360605b0204301c259bd898717cf468", VERSION_1_3D},
    {"61e70f883df9552395406bf3d64f887f3c709438", VERSION_1_4},
    {"4fdef8559e2d35b1727fe92f021df9c148cf696c", VERSION_1_5},
};

static const char *const names[] = {"none", "1.3d", "1.4", "1.5"};

static const char versions_line[] = "The versions are 1.3d, 1.4 and 1.5.";

enum version game_version = VERSION_NONE;

// 40 lowercase hex digits and a zero byte.
static void to_hex(const u8 *digest, char *hex)
{
    static const char digits[] = "0123456789abcdef";
    assert(digest != NULL);
    assert(hex != NULL);
    for (i32 i = 0; i < PLAT_SHA1_BYTES; i++) {
        hex[2 * i] = digits[digest[i] >> 4];
        hex[2 * i + 1] = digits[digest[i] & 15];
    }
    hex[2 * PLAT_SHA1_BYTES] = '\0';
}

struct version_result version_from_sha1(const u8 *digest)
{
    struct version_result r = {0};
    char hex[VERSION_HEX_BYTES];
    assert(digest != NULL);
    to_hex(digest, hex);
    for (i32 i = 0; i < countof(rows); i++) {
        if (strcmp(hex, rows[i].sha1) == 0) {
            r.ok = 1;
            r.version = rows[i].version;
        }
    }
    return r;
}

struct version_result version_from_name(const char *name)
{
    struct version_result r = {0};
    assert(name != NULL);
    for (i32 v = VERSION_1_3D; v < countof(names); v++) {
        if (strcmp(name, names[v]) == 0) {
            r.ok = 1;
            r.version = (enum version)v;
        }
    }
    assert(r.ok || r.version == VERSION_NONE);
    return r;
}

const char *version_name(enum version v)
{
    assert(v >= VERSION_NONE);
    assert(v < countof(names));
    return names[v];
}

// The digest of what is left to read of fd; 0 when a read fails or the file has more than
// MAX_CHUNKS chunks.
ATTR_MUST_USE static b32 hash_file(i32 fd, u8 *digest)
{
    struct plat_sha1 s;
    u8 chunk[CHUNK_BYTES];
    assert(fd >= 0);
    assert(digest != NULL);
    plat_sha1_init(&s);
    for (i32 i = 0; i < MAX_CHUNKS; i++) {
        size n = plat_read(fd, chunk, CHUNK_BYTES);
        if (n < 0) {
            return 0;
        }
        if (n == 0) {
            plat_sha1_final(&s, digest);
            return 1;
        }
        plat_sha1_update(&s, chunk, (usize)n);
    }
    return 0;
}

struct version_result version_from_grp(const char *path, char *hex)
{
    struct version_result none = {0};
    u8 digest[PLAT_SHA1_BYTES];
    assert(path != NULL);
    assert(hex != NULL);
    hex[0] = '\0';

    i32 fd = plat_open(path, O_RDONLY);
    if (fd < 0) {
        return none;
    }
    b32 read_all = hash_file(fd, digest);
    if (plat_close(fd) != 0 || !read_all) {
        return none;
    }
    to_hex(digest, hex);
    return version_from_sha1(digest);
}

// The version /y names, or its refusal.
static struct version_result select_forced(const char *forced_name)
{
    assert(forced_name != NULL);
    struct version_result r = version_from_name(forced_name);
    if (!r.ok) {
        printf("/y%s is not a game version. %s\n", forced_name, versions_line);
        return r;
    }
    printf("Game version %s, as /y says.\n", version_name(r.version));
    return r;
}

// The version of the GRP's SHA-1, or why there is none.
static struct version_result select_grp(const char *grp_path)
{
    char hex[VERSION_HEX_BYTES];
    assert(grp_path != NULL);
    struct version_result r = version_from_grp(grp_path, hex);
    if (hex[0] == '\0') {
        printf("Cannot read the game data file %s.\n", grp_path);
        return r;
    }
    if (!r.ok) {
        printf("Unknown game data: %s has SHA-1 %s.\n", grp_path, hex);
        printf("%s To play it as one of them, give /y and its name, as /y1.5.\n", versions_line);
        return r;
    }
    printf("Game version %s, from the SHA-1 of %s.\n", version_name(r.version), grp_path);
    return r;
}

struct version_result version_select(const char *grp_path, const char *forced_name)
{
    assert(grp_path != NULL || forced_name != NULL);
    struct version_result r = {0};
    if (forced_name != NULL) {
        r = select_forced(forced_name);
    } else {
        r = select_grp(grp_path);
    }
    // The port may be killed later, with stdout a pipe: the line is out first.
    (void)plat_fflush(stdout);
    if (r.ok) {
        game_version = r.version;
    }
    assert(!r.ok || game_version != VERSION_NONE);
    return r;
}
