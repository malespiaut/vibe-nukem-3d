// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// Checksums of the frames the port shows: one line per frame in $DN3D_FRAME.
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <plat_frame.h>
#include <plat_rand.h>
#include <plat_types.h>

enum {
    FRAME_WIDTH = 320,
    FRAME_HEIGHT = 200,
    PALETTE_ENTRIES = 256,
    ENTRY_BYTES = 4,  // blue, green, red, a fourth byte
    COLOUR_BYTES = 3, // blue, green, red
    LINE_BYTES = 64,
};

enum { MAX_TICS = 256 };

// A held tic shows two redraws: the first settles `visibility` (RECON: GAME.C:3183), the second
// is the frame.
enum { HOLD_NONE = 0, HOLD_FRAME = 1, HOLD_SETTLE = 2 };

// How many tics of a demo have begun; 0 until the first.
static i32 frame_tic;

// The tics of DN3D_FRAME_TICS, in order, read at the first call; wanted_next is the first not
// held yet. wanted_count is -1 until then, 0 when DN3D_FRAME or DN3D_FRAME_TICS is not set.
static i32 wanted[MAX_TICS];
static i32 wanted_count = -1;
static i32 wanted_next;
static i32 held_tic;
static i32 hold = HOLD_NONE;
static u8 palette[PALETTE_ENTRIES * ENTRY_BYTES];

u32 plat_crc32(u32 crc, const u8 *bytes, usize n)
{
    u32 c = ~crc;

    for (usize i = 0; i < n; i++) {
        c ^= bytes[i];
        for (u32 k = 0; k < 8; k++) {
            c = (c >> 1) ^ (0xedb88320u & (0u - (c & 1u)));
        }
    }
    return ~c;
}

void plat_frame_tic(i32 tic)
{
    assert(tic > 0);
    frame_tic = tic;
}

static void fail(const char *path, const char *what, const char *why)
{
    fprintf(stderr, "frame: %s: %s: %s\n", path, what, why);
    exit(EXIT_FAILURE);
}

// DN3D_FRAME_TICS is `TIC,TIC,...`, decimal digits, each above the one before it. Without
// DN3D_FRAME, or without DN3D_FRAME_TICS, no tic is wanted.
static void read_wanted(void)
{
    const char *text = getenv("DN3D_FRAME_TICS");

    wanted_count = 0;
    if (getenv("DN3D_FRAME") == NULL || text == NULL) {
        return;
    }
    for (;;) {
        if (*text < '0' || *text > '9' || wanted_count == MAX_TICS) {
            fail("DN3D_FRAME_TICS", "not a list of tics", text);
        }
        char *end = NULL;
        i64 tic = strtoll(text, &end, 10);
        if (tic > INT32_MAX || (wanted_count > 0 && tic <= wanted[wanted_count - 1])) {
            fail("DN3D_FRAME_TICS", "not a list of tics", text);
        }
        wanted[wanted_count++] = (i32)tic;
        if (*end == '\0') {
            return;
        }
        if (*end != ',') {
            fail("DN3D_FRAME_TICS", "not a list of tics", end);
        }
        text = end + 1;
    }
}

b32 plat_frame_hold(i32 tic)
{
    if (wanted_count < 0) {
        read_wanted();
    }
    if (wanted_next == wanted_count || wanted[wanted_next] != tic) {
        return 0;
    }
    wanted_next++;
    held_tic = tic;
    hold = HOLD_SETTLE;
    return 1;
}

b32 plat_frame_holding(void)
{
    return hold != HOLD_NONE;
}

void plat_frame_palette(const u8 *bgr0)
{
    assert(bgr0 != NULL);
    memcpy(palette, bgr0, sizeof palette);
}

static u32 indexes_crc(const u8 *indexes, i32 pitch)
{
    u32 crc = 0;

    for (i32 y = 0; y < FRAME_HEIGHT; y++) {
        crc = plat_crc32(crc, indexes + (usize)y * (usize)pitch, FRAME_WIDTH);
    }
    return crc;
}

// The fourth byte of each entry is left out.
static u32 palette_crc(void)
{
    u8 colours[PALETTE_ENTRIES * COLOUR_BYTES];

    for (i32 i = 0; i < PALETTE_ENTRIES; i++) {
        memcpy(colours + i * COLOUR_BYTES, palette + i * ENTRY_BYTES, COLOUR_BYTES);
    }
    return plat_crc32(0, colours, sizeof colours);
}

void plat_frame_show(const u8 *indexes, i32 pitch)
{
    const char *path = getenv("DN3D_FRAME");
    char line[LINE_BYTES];

    if (path == NULL) {
        return;
    }
    if (wanted_count < 0) {
        read_wanted();
    }

    // With DN3D_FRAME_TICS only the second redraw of a held tic is a frame; the first only
    // passes, and the state of rand() is 1 after it, as the EXE has it.
    i32 tic = frame_tic;
    if (wanted_count == 0 && tic == 0) {
        return;
    }
    if (wanted_count > 0) {
        if (hold == HOLD_NONE) {
            return;
        }
        if (hold == HOLD_SETTLE) {
            hold = HOLD_FRAME;
            plat_rand_set(1);
            return;
        }
        hold = HOLD_NONE;
        tic = held_tic;
    }
    assert(indexes != NULL);
    assert(pitch >= FRAME_WIDTH);

    // One line, flushed by fclose; the file stays closed between frames. Binary mode: the C
    // library of Windows writes LF as CR LF in text mode.
    i32 n = snprintf(line, sizeof line, "%" PRId32 " %08" PRIx32 " %08" PRIx32 "\n", tic,
                     indexes_crc(indexes, pitch), palette_crc());
    assert(n > 0);
    assert((usize)n < sizeof line);
    FILE *file = fopen(path, "ab");
    if (file == NULL) {
        fail(path, "cannot open", strerror(errno));
    }
    if (fputs(line, file) == EOF) {
        fail(path, "cannot write", strerror(errno));
    }
    if (fclose(file) != 0) {
        fail(path, "cannot write", strerror(errno));
    }
}
