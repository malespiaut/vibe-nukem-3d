// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// File names written for DOS, whose file system ignores case, on a file system that does not.
#ifndef PLAT_PATH_H
#define PLAT_PATH_H

#include <plat_types.h>

// Changes name in place. Nothing for a null pointer, an empty name or a name that access
// finds with F_OK. Else the name is read from the left: each `\` read becomes `/`, and each
// component takes the spelling of the first entry of its directory that equals it under
// strcasecmp, among the first 1 << 20 entries readdir gives. The directory of the first
// component is `/` after a leading separator, else `./`. The work ends at a separator that is
// the last character, at a directory that cannot be opened and at a component with no such
// entry.
void plat_path_fix(char *name);

struct plat_path_dir {
    const char *dir;
    b32 ok;
};

// The directory of the running program, from the host (Platform/src/plat_host_sdl.c): a path
// that ends in a separator, valid until plat_video_exit. Not ok, and dir NULL, when the host
// cannot tell.
ATTR_MUST_USE struct plat_path_dir plat_path_program_dir(void);

#endif
