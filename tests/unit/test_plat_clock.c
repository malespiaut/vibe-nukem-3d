// SPDX-License-Identifier: GPL-2.0-or-later
// plat_clock.c against a host clock this test sets. Usage: test_plat_clock [untimed]
// CMake gives DN3D_UNTIMED=0, or DN3D_UNTIMED=1 with the argument untimed.
#include <string.h>

#include <plat_clock.h>
#include <plat_types.h>

enum { RATE = 120 };

static const u64 NS_PER_S = 1000000000u;
static const u64 START_NS = 7000000000u;

// The host: a time the test sets, the sum of the waits asked for, the count of the reads.
static u64 host_now_ns;
static u64 host_waited_ns;
static i32 host_reads;

u64 plat_host_ns(void)
{
    host_reads++;
    return host_now_ns;
}

void plat_host_wait_ns(u64 ns)
{
    host_waited_ns += ns;
}

// The sample at START_NS + offset_ns.
static i32 sample_at(u64 offset_ns)
{
    host_now_ns = START_NS + offset_ns;
    return plat_clock_sample();
}

// Whole units from the start, nothing lost between samples; a host back in time counts as the
// last time read.
static void timed(void)
{
    host_now_ns = START_NS;
    assert(plat_clock_sample() == 0);

    plat_clock_start(RATE);
    assert(sample_at(0) == 0);
    assert(sample_at(NS_PER_S) == RATE);
    assert(sample_at(NS_PER_S) == 0);
    assert(sample_at(NS_PER_S + 8333333u) == 0);
    assert(sample_at(NS_PER_S + 8333334u) == 1);
    assert(sample_at(3600 * NS_PER_S) == 431879);
    assert(sample_at(3599 * NS_PER_S) == 0);
    assert(sample_at(3600 * NS_PER_S + 8333334u) == 1);

    plat_clock_stop();
    assert(sample_at(3601 * NS_PER_S) == 0);
    plat_clock_start(RATE);
    assert(sample_at(3601 * NS_PER_S + NS_PER_S / 2) == 60);
    assert(host_reads > 0);
}

// Milliseconds of the host, and the wait handed to it in nanoseconds.
static void host(void)
{
    host_now_ns = 5000999999u;
    assert(plat_clock_ms() == 5000);
    plat_clock_wait_ms(3);
    assert(host_waited_ns == 3000000u);
}

// The three functions of the C library.
static void libc(void)
{
    time_t t = 0;
    assert(plat_time(&t) == t);
    assert(t > 0);

    // 5 February 1971 in UTC: 1971 in every zone, none further than 14 hours from UTC.
    time_t days_400 = 400 * 24 * 60 * 60;
    const struct tm *tm = plat_localtime(&days_400);
    assert(tm != NULL);
    assert(tm->tm_year == 71);
    assert(plat_clock() != (clock_t)-1);
}

// DN3D_UNTIMED=1: 4 at each sample, started or not, and no read of the host.
static void untimed(void)
{
    host_now_ns = START_NS;
    assert(plat_clock_sample() == 4);
    plat_clock_start(RATE);
    host_now_ns = START_NS + NS_PER_S;
    assert(plat_clock_sample() == 4);
    assert(plat_clock_sample() == 4);
    assert(host_reads == 0);
}

i32 main(i32 argc, char **argv)
{
    if (argc == 2) {
        assert(strcmp(argv[1], "untimed") == 0);
        untimed();
        puts("plat_clock untimed: ok");
        return 0;
    }
    assert(argc == 1);
    timed();
    host();
    libc();
    puts("plat_clock: ok");
    return 0;
}
