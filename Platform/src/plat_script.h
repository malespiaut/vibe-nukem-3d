// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// DN3D_INPUT=FILE: the inputs of each tic read from FILE in place of the keyboard, a test hook.
#ifndef PLAT_SCRIPT_H
#define PLAT_SCRIPT_H

#include <plat_input.h>
#include <plat_types.h>

// One record of FILE: 10 bytes, little-endian, as a demo's records are before they are
// compressed (RECON: DUKE3D.H:273-278).
struct plat_script_input {
    i8 avel;
    i8 horz;
    i16 fvel;
    i16 svel;
    u32 bits;
};

// The quit bit of bits, given after the last record of FILE (RECON: GAME.C:9389-9393).
#define PLAT_SCRIPT_QUIT (1u << 26)

// Without DN3D_INPUT: 0, *out not written. Else 1 and the next record of FILE; after the last,
// for ever, a record that is 0 but for PLAT_SCRIPT_QUIT. The variable is read by the first
// call of this function or of plat_script_on. A FILE that cannot be opened: one line on
// stderr and exit status 1.
b32 plat_script_next(struct plat_script_input *out);

// 0 without DN3D_INPUT, else 1: before, during and after the records of FILE. Reads the
// variable, and opens FILE, if no earlier call did.
b32 plat_script_on(void);

// 0 until plat_script_next has given the quit record; from then on 1 and a key down of 0x46,
// Scroll Lock, on every second call, the others 0. *out is written only when 1.
b32 plat_script_key(struct plat_input_event *out);

#endif
