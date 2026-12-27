// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The C library's rand() of the DOS EXE, not the host's.
#ifndef PLAT_RAND_H
#define PLAT_RAND_H

#include <plat_types.h>

// EXE 1.5 0xaa3ef: state = state * 0x41c64e6d + 0x3039; the result is (state >> 16) & 0x7fff.
i32 plat_rand(void);

// The state, 1 at start-up (EXE 1.5 0xe25a4).
void plat_rand_set(u32 state);

#endif
