// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The host functions of plat_clock.h, over SDL3.
#include <SDL3/SDL_timer.h>

#include <plat_clock.h>
#include <plat_types.h>

u64 plat_host_ns(void)
{
    return SDL_GetTicksNS();
}

void plat_host_wait_ns(u64 ns)
{
    SDL_DelayNS(ns);
}
