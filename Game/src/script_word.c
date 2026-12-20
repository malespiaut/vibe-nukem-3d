// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// Script addresses on the link base of the 1.5 EXE (script_word.h).
#include <string.h>

#include <duke3d.h>
#include <plat_types.h>

#include "script_word.h"

// One past the last byte of script[].
enum { SCRIPT_END = SCRIPT_BASE + 4 * MAXSCRIPTSIZE };

// docs/trace-format.md: a script address in a trace or a dump is this or-ed with its word index.
#define SCRIPT_INDEX 0x80000000u

i32 script_to_word(const i32 *p)
{
    return SCRIPT_BASE + 4 * (i32)(p - script);
}

i32 script_read(i32 word)
{
    i32 v = 0;

    assert(word >= SCRIPT_BASE);
    assert(word <= SCRIPT_END - 4);
    memcpy(&v, (const u8 *)script + (word - SCRIPT_BASE), sizeof v);
    return v;
}

i32 *script_from_word(i32 word)
{
    assert(word >= SCRIPT_BASE);
    assert(word < SCRIPT_END);
    assert(word % 4 == 0);
    return script + (word - SCRIPT_BASE) / 4;
}

u32 script_canon(u32 v)
{
    if (v < SCRIPT_BASE) {
        return v;
    }
    if (v >= SCRIPT_END) {
        return v;
    }
    return SCRIPT_INDEX | (v - SCRIPT_BASE) >> 2;
}
