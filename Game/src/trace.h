// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// Trace lines of docs/trace-format.md, written by the port.
#ifndef TRACE_H
#define TRACE_H

#include <plat_types.h>

struct player_struct;

// Bytes of the DOS (packed) player record.
enum { TRACE_PS_BYTES = 911 };

// Called at the top of domovethings(). While a demo plays (ud.recstat 2), gives the number of
// its tics begun to plat_frame_tic; where plat_frame_hold takes the tic, sets totalclock to
// lockclock + TICSPERFRAME and lastvisinc to 0; and with DN3D_TRACE=FILE in the environment
// appends one full trace line to FILE and flushes it; FILE is opened for appending at the first
// call and never truncated. Exits the game when FILE cannot be opened or written. With
// DN3D_TRACE_TICS=N as well, calls exit(EXIT_SUCCESS) once it has written N lines
// (trace_tics_limit).
void trace_tic(void);

// N of DN3D_TRACE_TICS=N: a decimal number above 0, else 0, which sets no limit.
i32 trace_tics_limit(const char *value);

// The DOS record of p, its masked fields zeroed.
void trace_player(const struct player_struct *p, u8 out[TRACE_PS_BYTES]);

// The `ps` column: CRC32 of the records of players[0] to players[count - 1].
u32 trace_ps_crc(const struct player_struct *players, i32 count);

#endif
