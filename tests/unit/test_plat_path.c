// SPDX-License-Identifier: GPL-2.0-or-later
// plat_path_fix on the names of a table, in a directory made under the directory for temporary
// files (TEMP on Windows, TMPDIR elsewhere, /tmp without it) and removed, also when an assertion
// fails.
#define _POSIX_C_SOURCE 200809L // mkdtemp, rmdir, chdir

#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#include <plat_file.h>
#include <plat_path.h>
#include <plat_types.h>

enum { PATH_BYTES = 4096 };

// The byte put after the terminating zero of each name.
static const char GUARD = '#';

// What the test makes in its directory, directories before what they hold.
static const char *const DIRS[] = {"Sub", "Sub/Deep"};
// Windows takes \ as a separator: no file has it in its name there.
static const char *const FILES[] = {
    "plain.txt", "UPPER.CON", "Sub/File.TXT", "Sub/Deep/x.dat",
#ifndef _WIN32
    "back\\slash.txt",
#endif
};

// A name given, then the name after the call. The last two cases of the issue's table are
// check_absolute and the call after it in main.
static const char *const CASES[][2] = {
    {"", ""},
    {"plain.txt", "plain.txt"},
    {"PLAIN.TXT", "plain.txt"},
    {"upper.con", "UPPER.CON"},
    {"missing.txt", "missing.txt"},
    {"Sub/File.TXT", "Sub/File.TXT"},
    {"SUB/FILE.txt", "Sub/File.TXT"},
    {"sub\\file.txt", "Sub/File.TXT"},
    {"Sub\\File.TXT", "Sub/File.TXT"},
    {"SUB\\DEEP\\X.DAT", "Sub/Deep/x.dat"},
    {"sub/deep", "Sub/Deep"},
    {"sub/missing.txt", "Sub/missing.txt"},
    {"sub\\missing\\x.dat", "Sub/missing/x.dat"},
    {"nope\\x\\y", "nope/x\\y"},
    {"SUB/", "SUB/"},
    {"SUB\\", "SUB/"},
    {"sub/DEEP/", "Sub/DEEP/"},
    {"SUB/deep\\", "Sub/deep/"},
    {"SUB//FILE.TXT", "Sub//FILE.TXT"},
    {"./PLAIN.TXT", "./plain.txt"},
    {"Sub/../PLAIN.TXT", "Sub/../plain.txt"},
    {"SUB/../UPPER.con", "Sub/../UPPER.CON"},
    {"PLAIN.TXT/more/x", "plain.txt/more/x"},
    {"PLAIN.TXT/more/x\\y", "plain.txt/more/x\\y"},
#ifndef _WIN32
    {"back\\slash.txt", "back\\slash.txt"},
#endif
    {"\\", "/"},
    {"/", "/"},
};

static char top[PATH_BYTES];

static void join(char *out, const char *name)
{
    i32 n = snprintf(out, PATH_BYTES, "%s/%s", top, name);
    assert(n > 0);
    assert(n < PATH_BYTES);
}

// The full names of FILES, then of DIRS.
static char made[countof(FILES) + countof(DIRS)][PATH_BYTES];

// Removes what the test made, contents first, from outside it: Windows does not remove the
// current directory. Run at the end and from SIGABRT, hence unlink, chdir and rmdir alone, on
// names joined before.
static void clean(void)
{
    for (usize i = 0; i < countof(FILES); i++) {
        unlink(made[i]);
    }
    for (usize i = countof(DIRS); i > 0; i--) {
        rmdir(made[countof(FILES) + i - 1]);
    }
    // chdir is declared warn_unused_result where _FORTIFY_SOURCE is set; main's last assertion
    // shows a directory left.
    i32 up = chdir("..");
    (void)up;
    rmdir(top);
}

// abort() ends the process once the handler returns.
static void on_abort(i32 signal_number)
{
    (void)signal_number;
    clean();
}

static void make_tree(void)
{
#ifdef _WIN32
    const char *tmp = getenv("TEMP");
#else
    const char *tmp = getenv("TMPDIR");
#endif
    if (tmp == NULL) {
        tmp = "/tmp";
    }
    i32 n = snprintf(top, PATH_BYTES, "%s/plat_path.XXXXXX", tmp);
    assert(n > 0);
    assert(n < PATH_BYTES);
    assert(mkdtemp(top) != NULL);
    for (usize i = 0; i < countof(FILES); i++) {
        join(made[i], FILES[i]);
    }
    for (usize i = 0; i < countof(DIRS); i++) {
        join(made[countof(FILES) + i], DIRS[i]);
        assert(plat_mkdir(made[countof(FILES) + i]) == 0);
    }
    for (usize i = 0; i < countof(FILES); i++) {
        i32 fd = open(made[i], O_WRONLY | O_CREAT | O_EXCL, 0666);
        assert(fd >= 0);
        assert(close(fd) == 0);
    }
    assert(chdir(top) == 0);
}

// Fixes a copy of given with GUARD after its zero, and compares. A name that access finds is
// left as it is; Windows finds a name in any case and with \ for /.
static void check(const char *given, const char *after)
{
    char name[PATH_BYTES] = {0};
    usize n = strlen(given);
    assert(n + 2 <= sizeof name);
#ifdef _WIN32
    if (access(given, F_OK) == 0) {
        after = given;
    }
#endif
    memcpy(name, given, n + 1);
    name[n + 1] = GUARD;

    plat_path_fix(name);
    if (strcmp(name, after) != 0) {
        fprintf(stderr, "\"%s\" gave \"%s\", not \"%s\"\n", given, name, after);
    }
    assert(strcmp(name, after) == 0);
    assert(name[n + 1] == GUARD);
}

// The directory of the test, then /SUB/FILE.TXT. Each component of the directory is looked up
// too: this holds where no directory above the test's has, beside it, a name that differs from
// its own by case alone and that readdir gives first. On Windows check expects the name as given,
// since access finds it, and no component is looked up.
static void check_absolute(void)
{
    char given[PATH_BYTES];
    char after[PATH_BYTES];
    join(given, "SUB/FILE.TXT");
    join(after, "Sub/File.TXT");
    check(given, after);
}

i32 main(void)
{
    signal(SIGABRT, on_abort);
    make_tree();
    plat_path_fix(NULL);
    for (usize i = 0; i < countof(CASES); i++) {
        check(CASES[i][0], CASES[i][1]);
    }
    check_absolute();
    check("PLAIN.TXT/more", "plain.txt/more");
    clean();
    assert(access(top, F_OK) == -1);
    return 0;
}
