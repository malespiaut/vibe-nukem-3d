// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// File names written for DOS, whose file system ignores case, on a file system that does not.
#ifndef PLAT_PATH_H
#define PLAT_PATH_H

// Changes name in place. Nothing for a null pointer, an empty name or a name that access
// finds with F_OK. Else the name is read from the left: each `\` read becomes `/`, and each
// component takes the spelling of the first entry of its directory that equals it under
// strcasecmp, among the first 1 << 20 entries readdir gives. The directory of the first
// component is `/` after a leading separator, else `./`. The work ends at a separator that is
// the last character, at a directory that cannot be opened and at a component with no such
// entry.
void plat_path_fix(char *name);

#endif
