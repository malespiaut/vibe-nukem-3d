// SPDX-License-Identifier: GPL-2.0-or-later
// Game/src/script_word.c: words of script addresses, reads, jumps and the rule of the trace.
// With an argument, one call whose assertion stops the program (the CTest tests script_word_*).
#include <signal.h>
#include <string.h>

#include <duke3d.h>
#include <plat_types.h>
#include <script_word.h>

// The table script_word.c reads.
i32 script[MAXSCRIPTSIZE];

#define CHECK(c) check((c) != 0, #c)

// script[] of the 1.5 EXE: its link address, its words, and one byte past its end.
enum {
    BASE = 0x13f0e8,
    WORDS = 20460,
    END = 0x153098,
};

static i32 failures;

static void check(i32 ok, const char *what)
{
    if (ok) {
        return;
    }
    fprintf(stderr, "test_script_word: FAIL: %s\n", what);
    failures++;
}

static void check_words(void)
{
    CHECK(END == BASE + 4 * WORDS);
    CHECK(script_to_word(&script[0]) == BASE);
    CHECK(script_to_word(&script[7]) == BASE + 28);
    CHECK(script_to_word(script + WORDS) == END);
    CHECK(script_from_word(BASE) == &script[0]);
    CHECK(script_from_word(BASE + 28) == &script[7]);
    CHECK(script_from_word(END - 4) == &script[WORDS - 1]);
}

static void check_reads(void)
{
    script[0] = 0x11223344;
    script[1] = 0x55667788;
    script[4] = 0x0a0b0c0d;
    script[WORDS - 1] = -2;

    CHECK(script_read(BASE) == 0x11223344);
    CHECK(script_read(BASE + 16) == 0x0a0b0c0d);
    CHECK(script_read(BASE + 1) == (i32)0x88112233);
    CHECK(script_read(BASE + 3) == 0x66778811);
    CHECK(script_read(END - 4) == -2);
}

static void check_canon(void)
{
    CHECK(script_canon(BASE - 1) == BASE - 1);
    CHECK(script_canon(BASE) == 0x80000000u);
    CHECK(script_canon(BASE + 28) == 0x80000007u);
    CHECK(script_canon(END - 1) == 0x80004febu);
    CHECK(script_canon(END) == END);
    CHECK(script_canon(0) == 0);
    CHECK(script_canon(1234) == 1234);
}

// CTest fails a test that a signal ends: the assertion's abort ends it with status 0.
static void on_abort(i32 signal_number)
{
    (void)signal_number;
    _Exit(0);
}

// The call named by arg, which an assertion of script_word.c stops; 1 when it returns.
static i32 stopped(const char *arg)
{
    static const struct {
        const char *name;
        i32 word;
    } jumps[] = {{"low", BASE - 4}, {"high", END}, {"zero", 0}, {"odd", BASE + 2}};

    for (u32 k = 0; k < countof(jumps); k++) {
        if (strcmp(arg, jumps[k].name) == 0) {
            script_from_word(jumps[k].word);
        }
    }
    if (strcmp(arg, "read_low") == 0) {
        script_read(BASE - 1);
    }
    if (strcmp(arg, "read_high") == 0) {
        script_read(END - 3);
    }
    fprintf(stderr, "test_script_word: %s: no assertion stopped the call\n", arg);
    return 1;
}

i32 main(i32 argc, char **argv)
{
    if (argc == 2) {
        signal(SIGABRT, on_abort);
        return stopped(argv[1]);
    }
    check_words();
    check_reads();
    check_canon();
    if (failures != 0) {
        return 1;
    }
    printf("test_script_word: ok\n");
    return 0;
}
