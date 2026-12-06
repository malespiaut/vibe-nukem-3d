// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// Checksums of the frames the port shows, for tools/frame/selfframes.py.
#ifndef PLAT_FRAME_H
#define PLAT_FRAME_H

#include <plat_types.h>

// zlib's crc32(crc, bytes, n): start from 0, chain the result.
u32 plat_crc32(u32 crc, const u8 *bytes, usize n);

// tic: how many tics of a demo have begun, 1 at the first. trace_tic gives the number of the
// trace line it writes, or would write, counted from 1.
void plat_frame_tic(i32 tic);

// Keeps the 256 entries of blue, green, red and a fourth byte, 1024 bytes.
void plat_frame_palette(const u8 *bgr0);

// With DN3D_FRAME=FILE in the environment and once a tic has begun, appends
// "TIC INDEXES PALETTE" to FILE: the last tic given, the CRC32 of 200 rows of 320 bytes pitch
// apart from indexes, and the CRC32 of blue, green and red of the 256 entries kept. Exits the
// game when FILE cannot be opened or written. Without the variable it does nothing.
void plat_frame_show(const u8 *indexes, i32 pitch);

#endif
