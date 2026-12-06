// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// Trace lines of docs/trace-format.md, written by the port.
#ifndef TRACE_H
#define TRACE_H

#include <stdint.h>

struct player_struct;

// Bytes of the DOS (packed) player record.
enum { TRACE_PS_BYTES = 911 };

// Called at the top of domovethings(). With DN3D_TRACE=FILE in the environment and while a demo
// plays (ud.recstat 2), appends one full trace line to FILE and flushes it; FILE is opened for
// appending at the first call and never truncated. Exits the game when FILE cannot be opened
// or written. Without the variable it does nothing.
void trace_tic(void);

// The DOS record of p, its masked fields zeroed.
void trace_player(const struct player_struct *p, uint8_t out[TRACE_PS_BYTES]);

// The `ps` column: CRC32 of the records of players[0] to players[count - 1].
uint32_t trace_ps_crc(const struct player_struct *players, int32_t count);

#endif
