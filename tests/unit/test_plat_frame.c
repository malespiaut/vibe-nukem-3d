// SPDX-License-Identifier: GPL-2.0-or-later
// plat_frame_show: the lines it appends to $DN3D_FRAME. Usage: test_plat_frame FILE [held|off]
#define _POSIX_C_SOURCE 200809L // setenv, unsetenv

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <plat_frame.h>
#include <plat_rand.h>
#include <plat_types.h>

#ifdef _WIN32
// _putenv_s with an empty value removes the variable.
#define setenv(name, value, overwrite) _putenv_s(name, value)
#define unsetenv(name) _putenv_s(name, "")
#endif

enum { WIDTH = 320, HEIGHT = 200, PADDED = 324, PALETTE_BYTES = 1024, LINE_BYTES = 64,
       TEXT_BYTES = 16 * LINE_BYTES };

static u8 frame[PADDED * HEIGHT];
static u8 palette[PALETTE_BYTES];

// The bytes of path; "" when it does not exist. Read in binary mode, so that a CR shows.
static const char *read_all(const char *path)
{
    static char text[TEXT_BYTES];
    FILE *f = fopen(path, "rb");

    memset(text, 0, sizeof text);
    if (f == NULL) {
        return text;
    }
    usize n = fread(text, 1, sizeof text - 1, f);
    assert(n < sizeof text - 1);
    assert(fclose(f) == 0);
    return text;
}

// The last line of path, without its line end.
static const char *last_line(const char *path)
{
    static char text[TEXT_BYTES];
    const char *all = read_all(path);
    usize len = strlen(all);

    assert(len > 0);
    memcpy(text, all, len);
    assert(text[len - 1] == '\n');
    text[len - 1] = '\0';
    const char *line_end = strrchr(text, '\n');
    if (line_end == NULL) {
        return text;
    }
    return line_end + 1;
}

// The field-th word (0: TIC, 1: INDEXES, 2: PALETTE) of the last line of path.
static const char *word(const char *path, i32 field)
{
    static char out[LINE_BYTES];
    const char *p = last_line(path);

    for (i32 i = 0; i < field; i++) {
        p = strchr(p, ' ');
        assert(p != NULL);
        p++;
    }
    usize n = strcspn(p, " ");
    assert(n < sizeof out);
    memcpy(out, p, n);
    out[n] = '\0';
    return out;
}

static void show(i32 pitch)
{
    plat_frame_palette(palette);
    plat_frame_show(frame, pitch);
}

// Without the variable, and before the first tic: no line.
static void no_line(const char *path)
{
    assert(setenv("DN3D_FRAME", path, 1) == 0);
    show(WIDTH);
    assert(strcmp(read_all(path), "") == 0);

    assert(unsetenv("DN3D_FRAME") == 0);
    plat_frame_tic(1);
    plat_frame_tic(7);
    show(WIDTH);
    assert(strcmp(read_all(path), "") == 0);
}

// A frame and a palette of zeros; padding and the fourth byte change nothing.
static void zeros(const char *path)
{
    assert(setenv("DN3D_FRAME", path, 1) == 0);
    show(WIDTH);
    assert(strcmp(read_all(path), "7 7dc291ab f5a0f415\n") == 0);

    for (i32 y = 0; y < HEIGHT; y++) {
        memset(frame + y * PADDED + WIDTH, 0xff, PADDED - WIDTH);
    }
    for (i32 i = 3; i < PALETTE_BYTES; i += 4) {
        palette[i] = 0xff;
    }
    show(PADDED);
    assert(strcmp(last_line(path), "7 7dc291ab f5a0f415") == 0);
}

// One index changes INDEXES alone, one colour PALETTE alone.
static void one_change(const char *path)
{
    frame[PADDED * HEIGHT / 2] = 1;
    show(PADDED);
    assert(strcmp(word(path, 1), "7dc291ab") != 0);
    assert(strcmp(word(path, 2), "f5a0f415") == 0);

    frame[PADDED * HEIGHT / 2] = 0;
    palette[PALETTE_BYTES - 2] = 63;
    show(PADDED);
    assert(strcmp(word(path, 1), "7dc291ab") == 0);
    assert(strcmp(word(path, 2), "f5a0f415") != 0);
}

// A held tic: its clock is held from plat_frame_hold to the second redraw, which alone writes a
// line, with the held tic whatever plat_frame_tic said.
static void held(const char *path)
{
    assert(setenv("DN3D_FRAME", path, 1) == 0);
    assert(setenv("DN3D_FRAME_TICS", "0,5", 1) == 0);

    // Tic 0 is a tic like another: wanted, held, written as 0.
    plat_frame_tic(1);
    assert(plat_frame_hold(0));
    assert(plat_frame_holding());
    plat_rand_set(5);
    show(WIDTH);
    assert(plat_frame_holding());
    assert(strcmp(read_all(path), "") == 0);

    // The first redraw leaves the state of plat_rand at 1: its first value is 16838.
    assert(plat_rand() == 16838);
    show(WIDTH);
    assert(!plat_frame_holding());
    assert(strcmp(read_all(path), "0 7dc291ab f5a0f415\n") == 0);

    // A tic not in the list is not held; its redraws write nothing.
    plat_frame_tic(4);
    assert(!plat_frame_hold(3));
    assert(!plat_frame_holding());
    show(WIDTH);
    assert(strcmp(read_all(path), "0 7dc291ab f5a0f415\n") == 0);

    plat_frame_tic(6);
    assert(plat_frame_hold(5));
    show(WIDTH);
    show(WIDTH);
    assert(strcmp(last_line(path), "5 7dc291ab f5a0f415") == 0);
    assert(!plat_frame_hold(5));
}

// DN3D_FRAME_TICS without DN3D_FRAME wants no tic.
static void off(void)
{
    assert(unsetenv("DN3D_FRAME") == 0);
    assert(setenv("DN3D_FRAME_TICS", "1", 1) == 0);
    assert(!plat_frame_hold(1));
    assert(!plat_frame_holding());
}

i32 main(i32 argc, char **argv)
{
    assert(argc == 2 || argc == 3);
    const char *path = argv[1];

    if (argc == 3 && strcmp(argv[2], "off") == 0) {
        off();
        puts("plat_frame off: ok");
        return 0;
    }
    if (argc == 3) {
        assert(strcmp(argv[2], "held") == 0);
        (void)remove(path);
        held(path);
        assert(remove(path) == 0);
        puts("plat_frame held: ok");
        return 0;
    }

    (void)remove(path);
    no_line(path);
    zeros(path);
    one_change(path);
    assert(remove(path) == 0);
    puts("plat_frame: ok");
    return 0;
}
