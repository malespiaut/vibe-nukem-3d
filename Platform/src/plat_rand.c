// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The C library's rand() of the DOS EXE, not the host's.
#include <plat_rand.h>

static u32 rand_state = 1;

i32 plat_rand(void)
{
    rand_state = rand_state * 0x41c64e6du + 0x3039u;
    return (i32)((rand_state >> 16) & 0x7fffu);
}

void plat_rand_set(u32 state)
{
    rand_state = state;
}
