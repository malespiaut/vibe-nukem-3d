// SPDX-License-Identifier: GPL-2.0-or-later
// plat_sha1 and version.c. Usage: test_version version | messages | grps
// Files are written in a directory made under the directory for temporary files (TEMP on
// Windows, TMPDIR elsewhere, /tmp without it). It is removed at the end, and on SIGABRT once
// make_top has set the handler: a failed assertion removed it on Linux and under Wine, but under
// Wine one of write_file, where the file is open, left it with that file in it.
#define _POSIX_C_SOURCE 200809L // mkdtemp

#include <signal.h>
#include <string.h>
#include <unistd.h>

#include <plat_sha1.h>
#include <plat_types.h>
#include <version.h>

enum { PATH_BYTES = 4096, MILLION = 1000000, RAMP_BYTES = 40000 };

static const char sha1_empty[] = "da39a3ee5e6b4b0d3255bfef95601890afd80709";
static const char sha1_abc[] = "a9993e364706816aba3e25717850c26c9cd0d89d";
static const char sha1_1_3d[] = "3d508eaf3360605b0204301c259bd898717cf468";
static const char sha1_1_4[] = "61e70f883df9552395406bf3d64f887f3c709438";
static const char sha1_1_5[] = "4fdef8559e2d35b1727fe92f021df9c148cf696c";

static char top[PATH_BYTES];
static char file_path[PATH_BYTES];

// Removes what the test made. Run at the end and from SIGABRT, hence unlink and rmdir alone.
static void clean(void)
{
    unlink(file_path);
    rmdir(top);
}

static void on_abort(i32 signal_number)
{
    (void)signal_number;
    clean();
}

static void make_top(void)
{
#ifdef _WIN32
    const char *tmp = getenv("TEMP");
#else
    const char *tmp = getenv("TMPDIR");
#endif
    if (tmp == NULL) {
        tmp = "/tmp";
    }
    i32 n = snprintf(top, PATH_BYTES, "%s/version.XXXXXX", tmp);
    assert(n > 0);
    assert(n < PATH_BYTES);
    assert(mkdtemp(top) != NULL);
    n = snprintf(file_path, PATH_BYTES, "%s/abc.grp", top);
    assert(n > 0);
    assert(n < PATH_BYTES);
    assert(signal(SIGABRT, on_abort) != SIG_ERR);
}

// file_path with the n bytes of bytes in it.
static void write_file(const u8 *bytes, usize n)
{
    FILE *f = fopen(file_path, "wb");
    assert(f != NULL);
    assert(fwrite(bytes, 1, n, f) == n);
    assert(fclose(f) == 0);
}

// The 40 hex digits of the digest s holds; s is reset.
static const char *final_hex(struct plat_sha1 *s)
{
    static char hex[VERSION_HEX_BYTES];
    u8 digest[PLAT_SHA1_BYTES];
    plat_sha1_final(s, digest);
    for (i32 i = 0; i < PLAT_SHA1_BYTES; i++) {
        i32 n = snprintf(hex + 2 * i, 3, "%02x", digest[i]);
        assert(n == 2);
    }
    return hex;
}

static const char *sha1_of(const char *text)
{
    struct plat_sha1 s;
    plat_sha1_init(&s);
    plat_sha1_update(&s, (const u8 *)text, strlen(text));
    return final_hex(&s);
}

// The vectors of FIPS 180-4 and RFC 3174, then abc in three updates after a final.
static void test_sha1(void)
{
    static u8 million[MILLION];
    struct plat_sha1 s;

    assert(strcmp(sha1_of(""), sha1_empty) == 0);
    assert(strcmp(sha1_of("abc"), sha1_abc) == 0);
    assert(strcmp(sha1_of("abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq"),
                  "84983e441c3bd26ebaae4aa1f95129e5e54670f1") == 0);
    memset(million, 'a', sizeof million);
    plat_sha1_init(&s);
    plat_sha1_update(&s, million, sizeof million);
    assert(strcmp(final_hex(&s), "34aa973cd4c4daa4f61eeb2bdbad27316534016f") == 0);
    plat_sha1_update(&s, (const u8 *)"a", 1);
    plat_sha1_update(&s, (const u8 *)"b", 1);
    plat_sha1_update(&s, (const u8 *)"c", 1);
    assert(strcmp(final_hex(&s), sha1_abc) == 0);
}

static struct version_result from_hex(const char *hex)
{
    u8 digest[PLAT_SHA1_BYTES];
    assert(strlen(hex) == 2 * PLAT_SHA1_BYTES);
    for (i32 i = 0; i < PLAT_SHA1_BYTES; i++) {
        u32 byte = 0;
        assert(sscanf(hex + 2 * i, "%2x", &byte) == 1);
        digest[i] = (u8)byte;
    }
    return version_from_sha1(digest);
}

// Names the case before an assertion fails: a loop or a helper shares the line of one.
static void expect_none(struct version_result r, const char *what)
{
    if (r.ok != 0 || r.version != VERSION_NONE) {
        fprintf(stderr, "a version for: \"%s\"\n", what);
    }
    assert(r.ok == 0);
    assert(r.version == VERSION_NONE);
}

static void expect_no_row(const char *hex)
{
    expect_none(from_hex(hex), hex);
}

static void test_table(void)
{
    struct version_result r = from_hex(sha1_1_3d);
    assert(r.ok == 1 && r.version == VERSION_1_3D);
    r = from_hex(sha1_1_4);
    assert(r.ok == 1 && r.version == VERSION_1_4);
    r = from_hex(sha1_1_5);
    assert(r.ok == 1 && r.version == VERSION_1_5);
    expect_no_row("4fdef8559e2d35b1727fe92f021df9c148cf696d");
    expect_no_row("5fdef8559e2d35b1727fe92f021df9c148cf696c");
    expect_no_row("5166d6e4dbba2b8abb2fda48257f0fcbdbf17626");
    expect_no_row("0000000000000000000000000000000000000000");
}

static void test_names(void)
{
    struct version_result r = version_from_name("1.3d");
    assert(r.ok == 1 && r.version == VERSION_1_3D);
    r = version_from_name("1.4");
    assert(r.ok == 1 && r.version == VERSION_1_4);
    r = version_from_name("1.5");
    assert(r.ok == 1 && r.version == VERSION_1_5);
    static const char *const bad[] = {"", "1.3D", "1.5 ", "1.6", "none", "1.3d-sw"};
    for (i32 i = 0; i < countof(bad); i++) {
        expect_none(version_from_name(bad[i]), bad[i]);
    }
    assert(strcmp(version_name(VERSION_NONE), "none") == 0);
    assert(strcmp(version_name(VERSION_1_3D), "1.3d") == 0);
    assert(strcmp(version_name(VERSION_1_4), "1.4") == 0);
    assert(strcmp(version_name(VERSION_1_5), "1.5") == 0);
    assert(VERSION_1_3D < VERSION_1_4);
    assert(VERSION_1_4 < VERSION_1_5);
}

// abc, 40000 bytes of i mod 251, no byte, no file, a directory.
static void test_files(void)
{
    static u8 ramp[RAMP_BYTES];
    char hex[VERSION_HEX_BYTES];

    write_file((const u8 *)"abc", 3);
    expect_none(version_from_grp(file_path, hex), "abc");
    assert(strcmp(hex, sha1_abc) == 0);
    for (i32 i = 0; i < RAMP_BYTES; i++) {
        ramp[i] = (u8)(i % 251);
    }
    write_file(ramp, sizeof ramp);
    expect_none(version_from_grp(file_path, hex), "40000 bytes");
    assert(strcmp(hex, "a42317f69804ad9363a0e993c601e2a1f02fb990") == 0);
    write_file(ramp, 0);
    expect_none(version_from_grp(file_path, hex), "no byte");
    assert(strcmp(hex, sha1_empty) == 0);
    assert(unlink(file_path) == 0);
    expect_none(version_from_grp(file_path, hex), "no file");
    assert(hex[0] == '\0');
    expect_none(version_from_grp(".", hex), ".");
    assert(hex[0] == '\0');
}

// The lines CMakeLists.txt's expression names, in its order, with nothing between.
static void test_messages(void)
{
    write_file((const u8 *)"abc", 3);
    game_version = VERSION_1_5;
    struct version_result r = version_select(file_path, NULL);
    assert(r.ok == 0 && game_version == VERSION_1_5);
    r = version_select(file_path, "1.6");
    assert(r.ok == 0 && game_version == VERSION_1_5);
    r = version_select(file_path, "");
    assert(r.ok == 0 && game_version == VERSION_1_5);
    r = version_select(file_path, "1.4");
    assert(r.ok == 1 && game_version == VERSION_1_4);
    assert(unlink(file_path) == 0);
    r = version_select(file_path, NULL);
    assert(r.ok == 0 && game_version == VERSION_1_4);
    r = version_select(file_path, "1.3d");
    assert(r.ok == 1 && game_version == VERSION_1_3D);
    puts("messages ok");
}

// The three GRPs of $DN3D_GAMEFILES; exit 77, a skip for CTest, without it.
static i32 test_grps(void)
{
    static const char *const names[] = {"1.3d", "1.4", "1.5"};
    static const enum version versions[] = {VERSION_1_3D, VERSION_1_4, VERSION_1_5};
    const char *gamefiles = getenv("DN3D_GAMEFILES");
    if (gamefiles == NULL) {
        puts("DN3D_GAMEFILES is not set; no GRP read");
        return 77;
    }
    for (i32 i = 0; i < countof(names); i++) {
        char path[PATH_BYTES];
        char hex[VERSION_HEX_BYTES];
        i32 n = snprintf(path, PATH_BYTES, "%s/%s/c-drive/DUKE3D/DUKE3D.GRP", gamefiles,
                         names[i]);
        assert(n > 0 && n < PATH_BYTES);
        struct version_result r = version_from_grp(path, hex);
        if (r.ok != 1 || r.version != versions[i]) {
            fprintf(stderr, "not version %s: %s\n", names[i], path);
        }
        assert(r.ok == 1 && r.version == versions[i]);
        game_version = VERSION_NONE;
        r = version_select(path, NULL);
        assert(r.ok == 1 && game_version == versions[i]);
    }
    puts("grps ok");
    return 0;
}

i32 main(i32 argc, char **argv)
{
    assert(argc == 2);
    if (strcmp(argv[1], "grps") == 0) {
        return test_grps();
    }
    make_top();
    if (strcmp(argv[1], "messages") == 0) {
        test_messages();
    } else {
        assert(strcmp(argv[1], "version") == 0);
        test_sha1();
        test_table();
        test_names();
        test_files();
        puts("version ok");
    }
    clean();
    return 0;
}
