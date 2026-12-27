// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The game's clock, the host's clock and the time functions of the C library.
#ifndef PLAT_CLOCK_H
#define PLAT_CLOCK_H

#include <time.h>

#include <plat_types.h>

// The clock counts rate units a second from now. A second call starts a new count.
void plat_clock_start(i32 rate);
// Samples give 0 until the next start.
void plat_clock_stop(void);
// 0 while a frame is held (plat_frame_holding of plat_frame.h). Else, with DN3D_UNTIMED=1 in the
// environment: 4, started or not, and no read of the host. Else the whole units since the start,
// less those that earlier samples gave, and 0 before a start.
i32 plat_clock_sample(void);
// The host's clock in milliseconds.
u32 plat_clock_ms(void);
// Waits that long.
void plat_clock_wait_ms(u32 ms);

// Each calls the function of the C library of its name with the arguments it got.
clock_t plat_clock(void);
time_t plat_time(time_t *out);
struct tm *plat_localtime(const time_t *when);

// The host, Platform/src/plat_host_sdl.c: its monotonic clock in nanoseconds, and its wait.
u64 plat_host_ns(void);
void plat_host_wait_ns(u64 ns);

#endif
