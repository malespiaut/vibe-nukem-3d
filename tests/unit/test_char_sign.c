// SPDX-License-Identifier: GPL-2.0-or-later
// The sign of plain char: argv[1] is "signed" or "unsigned". Exit 0 when the compiler has it so.
#include <stdio.h>
#include <string.h>

#include "plat_types.h"

i32 main(i32 argc, char **argv)
{
    char c = (char)255;
    b32 is_unsigned = c > 0;

    if (argc != 2) {
        fprintf(stderr, "usage: test_char_sign signed|unsigned\n");
        return 2;
    }

    // Watcom's plain char is unsigned; build-uchar gives it that sign with -funsigned-char.
    if (strcmp(argv[1], is_unsigned ? "unsigned" : "signed") != 0) {
        fprintf(stderr, "plain char is %s, not %s\n", is_unsigned ? "unsigned" : "signed", argv[1]);
        return 1;
    }
    return 0;
}
