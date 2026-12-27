// SPDX-License-Identifier: GPL-2.0-or-later
// plat_rand: the generator of the DOS EXE's C library (EXE 1.5 0xaa3ef) from state 1.
#include <stdio.h>

#include <plat_rand.h>
#include <plat_types.h>

enum { COUNT = 5 };

// The first five values from state 1, and the state set again.
i32 main(void)
{
    const i32 first[COUNT] = {16838, 5758, 10113, 17515, 31051};

    for (i32 i = 0; i < COUNT; i++) {
        assert(plat_rand() == first[i]);
    }
    plat_rand_set(1);
    assert(plat_rand() == first[0]);

    puts("plat_rand: ok");
    return 0;
}
