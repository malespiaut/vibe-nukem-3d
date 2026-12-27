// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// DN3D_INPUT=FILE: one 10-byte record of FILE for each tic, then the quit record, then keys
// for the exit screens.
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <plat_script.h>
#include <plat_types.h>

enum {
    RECORD_BYTES = 10,
    KEY_SCROLL_LOCK = 0x46, // read by no game function
};

// The state of the file: not looked at, no variable, records left, all given.
enum script_state {
    SCRIPT_UNREAD = 0,
    SCRIPT_NONE = 1,
    SCRIPT_RECORDS = 2,
    SCRIPT_ENDED = 3,
};

static enum script_state state;
static FILE *file;
// Calls of plat_script_key since the quit record was given.
static u32 key_calls;

static void open_file(void)
{
    const char *path = getenv("DN3D_INPUT");

    if (path == NULL) {
        state = SCRIPT_NONE;
        return;
    }

    // Binary mode: the C library of Windows changes CR LF in text mode.
    file = fopen(path, "rb");
    if (file == NULL) {
        fprintf(stderr, "input: %s: cannot open: %s\n", path, strerror(errno));
        exit(EXIT_FAILURE);
    }
    state = SCRIPT_RECORDS;
}

static u16 le16(const u8 *b)
{
    return (u16)(b[0] | b[1] << 8);
}

// The next record into *out, or 0 at the end of the file: a read of fewer than 10 bytes.
static b32 read_record(struct plat_script_input *out)
{
    u8 b[RECORD_BYTES];

    assert(file != NULL);
    if (fread(b, 1, sizeof b, file) != sizeof b) {
        (void)fclose(file);
        file = NULL;
        return 0;
    }
    out->avel = (i8)b[0];
    out->horz = (i8)b[1];
    out->fvel = (i16)le16(b + 2);
    out->svel = (i16)le16(b + 4);
    out->bits = (u32)le16(b + 6) | (u32)le16(b + 8) << 16;
    return 1;
}

b32 plat_script_next(struct plat_script_input *out)
{
    assert(out != NULL);
    if (state == SCRIPT_UNREAD) {
        open_file();
    }
    if (state == SCRIPT_NONE) {
        return 0;
    }
    if (state == SCRIPT_RECORDS && read_record(out)) {
        return 1;
    }

    // After the last record: the original's own end of a recording, the quit bit.
    state = SCRIPT_ENDED;
    memset(out, 0, sizeof *out);
    out->bits = PLAT_SCRIPT_QUIT;
    return 1;
}

b32 plat_script_on(void)
{
    if (state == SCRIPT_UNREAD) {
        open_file();
    }
    return state != SCRIPT_NONE;
}

b32 plat_script_key(struct plat_input_event *out)
{
    assert(out != NULL);
    if (state != SCRIPT_ENDED) {
        return 0;
    }

    // Each exit screen empties the queue, then waits for a key: a key on one call in two lets
    // the emptying end.
    key_calls++;
    if (key_calls % 2 != 0) {
        return 0;
    }
    memset(out, 0, sizeof *out);
    out->kind = PLAT_INPUT_KEYS;
    out->count = 1;
    out->bytes[0] = KEY_SCROLL_LOCK;
    return 1;
}
