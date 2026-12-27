// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The game's clock over the host's, and the time functions of the C library for the code outside
// the platform layer (AGENTS.md section 11).
#include <string.h>

#include <plat_clock.h>
#include <plat_frame.h>
#include <plat_types.h>

enum { NS_PER_MS = 1000000 };

static const u64 NS_PER_S = 1000000000u;

// One game tic in totalclock units: TICSPERFRAME of Game/src/duke3d.h, TICRATE/g_iTicksPerFrame,
// with g_iTickRate 120 and g_iTicksPerFrame 26 of Game/src/game.c: 120/26 in integer division.
#define UNTIMED_TIC_CLOCK 4

// rate is 0 while the clock is stopped. given: the units the samples since the start gave.
static i32 clock_rate;
static u64 clock_start_ns;
static u64 clock_last_ns;
static u64 clock_given;

// DN3D_UNTIMED=1: each sample gives one tic, or none while a frame is held, and reads no host
// clock. Any other value is as none.
static b32 untimed(void)
{
    const char *value = getenv("DN3D_UNTIMED");
    if (value == NULL) {
        return 0;
    }
    return strcmp(value, "1") == 0;
}

void plat_clock_start(i32 rate)
{
    assert(rate > 0);
    clock_rate = rate;
    clock_given = 0;
    if (untimed()) {
        return;
    }
    clock_start_ns = plat_host_ns();
    clock_last_ns = clock_start_ns;
}

void plat_clock_stop(void)
{
    clock_rate = 0;
}

i32 plat_clock_sample(void)
{
    // A frame is held: no tic is due until it is written.
    if (plat_frame_holding()) {
        return 0;
    }
    if (untimed()) {
        return UNTIMED_TIC_CLOCK;
    }
    if (clock_rate == 0) {
        return 0;
    }

    // Counted from the start, so that no fraction is lost between two samples.
    u64 now_ns = plat_host_ns();
    if (now_ns < clock_last_ns) {
        now_ns = clock_last_ns;
    }
    clock_last_ns = now_ns;
    u64 total = (now_ns - clock_start_ns) * (u64)clock_rate / NS_PER_S;
    assert(total >= clock_given);
    u64 units = total - clock_given;
    clock_given = total;
    return (i32)units;
}

u32 plat_clock_ms(void)
{
    return (u32)(plat_host_ns() / NS_PER_MS);
}

void plat_clock_wait_ms(u32 ms)
{
    plat_host_wait_ns((u64)ms * NS_PER_MS);
}

clock_t plat_clock(void)
{
    return clock();
}

time_t plat_time(time_t *out)
{
    return time(out);
}

struct tm *plat_localtime(const time_t *when)
{
    return localtime(when);
}
