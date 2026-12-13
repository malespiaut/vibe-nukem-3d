// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// Checksums of the frames the port shows: one line per frame in $DN3D_FRAME.
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <plat_frame.h>
#include <plat_types.h>

enum {
    FRAME_WIDTH = 320,
    FRAME_HEIGHT = 200,
    PALETTE_ENTRIES = 256,
    ENTRY_BYTES = 4,  // blue, green, red, a fourth byte
    COLOUR_BYTES = 3, // blue, green, red
    LINE_BYTES = 64,
};

// How many tics of a demo have begun; 0 until the first.
static i32 frame_tic;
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

static void fail(const char *path, const char *what, const char *why)
{
    fprintf(stderr, "frame: %s: %s: %s\n", path, what, why);
    exit(EXIT_FAILURE);
}

void plat_frame_show(const u8 *indexes, i32 pitch)
{
    const char *path = getenv("DN3D_FRAME");
    char line[LINE_BYTES];

    if (path == NULL) {
        return;
    }
    if (frame_tic == 0) {
        return;
    }
    assert(indexes != NULL);
    assert(pitch >= FRAME_WIDTH);

    // One line, flushed by fclose; the file stays closed between frames. Binary mode: the C
    // library of Windows writes LF as CR LF in text mode.
    i32 n = snprintf(line, sizeof line, "%" PRId32 " %08" PRIx32 " %08" PRIx32 "\n", frame_tic,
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
