// SPDX-License-Identifier: GPL-2.0-or-later
// Platform/src/plat_types.h: sizes and signs, countof, assert, and the two attribute macros.
#include "plat_types.h"

#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

// Defined by the compile tests of CMakeLists.txt, each to draw one warning from the header's
// attributes.
#ifdef TYPES_TEST_DROP_RESULT
#define DROP_RESULT() must_use_value()
#else
#define DROP_RESULT() ((void)0)
#endif
#ifdef TYPES_TEST_BAD_FORMAT
#define BAD_FORMAT() print_note("%d\n", "text")
#else
#define BAD_FORMAT() ((void)0)
#endif

#define CHECK(c) check((c) != 0, #c)

static i32 failures;

static void check(i32 ok, const char *what)
{
    if (ok) {
        return;
    }
    fprintf(stderr, "test_types: FAIL: %s\n", what);
    failures++;
}

static ATTR_MUST_USE i32 must_use_value(void)
{
    return 7;
}

static ATTR_PRINTF(1, 2) void print_note(const char *format, ...)
{
    va_list args;
    va_start(args, format);
    vfprintf(stdout, format, args);
    va_end(args);
}

// The handler types_assert needs: CTest fails a test that a signal ends.
static void on_abort(i32 signal_number)
{
    (void)signal_number;
    fputs("aborted\n", stderr);
    _Exit(0);
}

static void check_sizes(void)
{
    CHECK(sizeof(u8) == 1);
    CHECK(sizeof(i8) == 1);
    CHECK(sizeof(u16) == 2);
    CHECK(sizeof(i16) == 2);
    CHECK(sizeof(u32) == 4);
    CHECK(sizeof(i32) == 4);
    CHECK(sizeof(u64) == 8);
    CHECK(sizeof(i64) == 8);
    CHECK(sizeof(f32) == 4);
    CHECK(sizeof(f64) == 8);
    CHECK(sizeof(b32) == 4);
    CHECK(sizeof(size) == 8);
    CHECK(sizeof(usize) == 8);
    CHECK(sizeof(uptr) == 8);
}

static void check_signs(void)
{
    CHECK((u8)-1 > 0);
    CHECK((i8)-1 < 0);
    CHECK((u16)-1 > 0);
    CHECK((i16)-1 < 0);
    CHECK((u32)-1 > 0);
    CHECK((i32)-1 < 0);
    CHECK((u64)-1 > 0);
    CHECK((i64)-1 < 0);
    CHECK((b32)-1 < 0);
    CHECK((size)-1 < 0);
    CHECK((usize)-1 > 0);
    CHECK((uptr)-1 > 0);

    // A floating type keeps a half.
    CHECK((f32)0.5f > 0);
    CHECK((f64)0.5 > 0);
}

static void check_countof(void)
{
    u8 seven[7];
    memset(seven, 0, sizeof(seven));
    CHECK(countof(seven) == 7);
    CHECK(_Generic(countof(seven), size: 1, default: 0));
}

i32 main(i32 argc, char **argv)
{
    // types_assert: the handler prints `aborted` after the assertion's line.
    if (argc == 2 && strcmp(argv[1], "assert") == 0) {
        signal(SIGABRT, on_abort);
        assert(argc == 1);
        return 1;
    }

    check_sizes();
    check_signs();
    check_countof();
    CHECK(must_use_value() == 7);
    DROP_RESULT();
    BAD_FORMAT();
    if (failures != 0) {
        return 1;
    }
    print_note("test_types: %s\n", "ok");
    return 0;
}
