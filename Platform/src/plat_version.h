// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The version of this build, written at build time by Platform/src/plat_version.cmake.
#ifndef PLAT_VERSION_H
#define PLAT_VERSION_H

// What `git describe --tags --always --dirty` printed in the source tree at the last build that
// changed it, or "unknown" where git or the checkout is missing.
extern const char plat_version[];

#endif
