// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The version of the game data: from the SHA-1 of the base GRP, or from the switch /y.
#ifndef VERSION_H
#define VERSION_H

#include <plat_types.h>

// In order of release, so that "1.4 or later" is one comparison. The numbers are never stored.
enum version { VERSION_NONE, VERSION_1_3D, VERSION_1_4, VERSION_1_5 };

struct version_result {
    b32 ok;
    enum version version;
};

enum { VERSION_HEX_BYTES = 41 };

// What the game plays; VERSION_NONE until version_select says yes.
extern enum version game_version;

// The row of a 20-byte digest; ok 0 and VERSION_NONE for none.
ATTR_MUST_USE struct version_result version_from_sha1(const u8 *digest);
// ok 1 for 1.3d, 1.4 and 1.5; ok 0 and VERSION_NONE for any other text.
ATTR_MUST_USE struct version_result version_from_name(const char *name);
// The row of the SHA-1 of the file at path. hex, VERSION_HEX_BYTES bytes, gets its 40 lowercase
// digits and a zero byte, or "" when the file cannot be read to its end.
ATTR_MUST_USE struct version_result version_from_grp(const char *path, char *hex);
// 1.3d, 1.4, 1.5; none for VERSION_NONE.
ATTR_MUST_USE const char *version_name(enum version v);
// Sets game_version from forced_name when it is not NULL, else from the file at grp_path, and
// prints one line that says which. Else prints why not, returns ok 0 and leaves game_version.
ATTR_MUST_USE struct version_result version_select(const char *grp_path,
                                                   const char *forced_name);

#endif
