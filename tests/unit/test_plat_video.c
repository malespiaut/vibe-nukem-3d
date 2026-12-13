// SPDX-License-Identifier: GPL-2.0-or-later
// plat_video.c with a host of its own: a log of the calls, one line each, and answers the test
// sets. Usage: test_plat_video
#include <stdarg.h>
#include <string.h>

#include <plat_types.h>
#include <plat_video.h>

enum {
    LOG_BYTES = 512,
    LINE_BYTES = 160,
    LEVELS = 64,
    LONG_TITLE = 79,
    TITLE_KEPT = 63,
};

// (v * 255) / 63 for v from 0 to 63.
static const u8 level_table[LEVELS] = {
    0,   4,   8,   12,  16,  20,  24,  28,  32,  36,  40,  44,  48,  52,  56,  60,
    64,  68,  72,  76,  80,  85,  89,  93,  97,  101, 105, 109, 113, 117, 121, 125,
    129, 133, 137, 141, 145, 149, 153, 157, 161, 165, 170, 174, 178, 182, 186, 190,
    194, 198, 202, 206, 210, 214, 218, 222, 226, 230, 234, 238, 242, 246, 250, 255,
};

// The host: the log of its calls, what it answers, and the last palette it got.
static char host_log[LOG_BYTES];
static u8 host_frame[4];
static u8 *host_open_answer;
static struct plat_ok host_init_answer;
static struct plat_ok host_answer;
static u8 host_rgba[PLAT_PALETTE_BYTES];
static i32 host_palette_calls;
static const char host_driver_text[] = "test driver";
static const char host_error_text[] = "test error";

ATTR_PRINTF(1, 2) static void host_line(const char *format, ...)
{
    char line[LINE_BYTES] = {0};
    va_list args;
    i32 n = 0;

    va_start(args, format);
    n = vsnprintf(line, sizeof(line), format, args);
    va_end(args);
    assert(n > 0);
    assert(strlen(host_log) + strlen(line) + 2 <= sizeof(host_log));
    strcat(host_log, line);
    strcat(host_log, "\n");
}

// The log since the last call equals want, lines ended by \n; the log is emptied.
static void expect_log(const char *want)
{
    assert(strcmp(host_log, want) == 0);
    memset(host_log, 0, sizeof(host_log));
}

struct plat_ok plat_host_video_init(void)
{
    host_line("init");
    return host_init_answer;
}

void plat_host_video_quit(void)
{
    host_line("quit");
}

void plat_host_video_exit(void)
{
    host_line("exit");
}

u8 *plat_host_video_open(const char *title, enum plat_screen screen, i32 w, i32 h,
                         i32 screen_w, i32 screen_h)
{
    host_line("open %s %d %dx%d %dx%d", title, (i32)screen, w, h, screen_w, screen_h);
    return host_open_answer;
}

void plat_host_video_close(void)
{
    host_line("close");
}

struct plat_ok plat_host_video_palette(const u8 *rgba)
{
    host_palette_calls++;
    memcpy(host_rgba, rgba, sizeof(host_rgba));
    return host_answer;
}

void plat_host_video_show(void)
{
    host_line("show");
}

struct plat_ok plat_host_video_capture(const char *path)
{
    host_line("capture %s", path);
    return host_answer;
}

struct plat_ok plat_host_video_icon(const u8 *bmp, usize size)
{
    host_line("icon %d %zu", (i32)bmp[0], size);
    return host_answer;
}

b32 plat_host_video_grabbed(void)
{
    host_line("grabbed");
    return host_answer.ok;
}

void plat_host_video_grab(enum plat_grab mode)
{
    host_line("grab %d", (i32)mode);
}

const char *plat_host_video_driver(void)
{
    host_line("driver");
    return host_driver_text;
}

const char *plat_host_video_error(void)
{
    host_line("error");
    return host_error_text;
}

static void expect_closed(void)
{
    assert(plat_video_pixels() == NULL);
    assert(plat_video_width() == 0);
    assert(plat_video_height() == 0);
}

static void test_screen_h(void)
{
    assert(plat_video_screen_h(320) == 240);
    assert(plat_video_screen_h(640) == 480);
    assert(plat_video_screen_h(800) == 600);
    assert(plat_video_screen_h(1024) == 768);
    assert(plat_video_screen_h(322) == 241);
    assert(plat_video_screen_h(1) == 0);
}

static void test_modes(void)
{
    static const i32 sizes[][2] = {{320, 200}, {640, 350}, {640, 480}, {800, 600}, {1024, 768}};
    i32 w = 0;
    i32 h = 0;

    for (i32 i = 0; i < (i32)countof(sizes); i++) {
        assert(plat_video_mode(i, &w, &h));
        assert(w == sizes[i][0]);
        assert(h == sizes[i][1]);
    }
    w = 11;
    h = 12;
    assert(!plat_video_mode(5, &w, &h));
    assert(!plat_video_mode(-1, &w, &h));
    assert(w == 11);
    assert(h == 12);
}

// Entry i: blue i & 63, green (i + 21) & 63, red (i + 42) & 63, fourth byte i.
static void test_palette_levels(void)
{
    u8 bgr0[PLAT_PALETTE_BYTES] = {0};

    for (i32 i = 0; i < PLAT_PALETTE_ENTRIES; i++) {
        bgr0[4 * i] = (u8)(i & 63);
        bgr0[4 * i + 1] = (u8)((i + 21) & 63);
        bgr0[4 * i + 2] = (u8)((i + 42) & 63);
        bgr0[4 * i + 3] = (u8)i;
    }
    host_answer.ok = 1;
    host_palette_calls = 0;
    assert(plat_video_palette(bgr0).ok);
    assert(host_palette_calls == 1);
    for (i32 i = 0; i < PLAT_PALETTE_ENTRIES; i++) {
        assert(host_rgba[4 * i] == level_table[(i + 42) & 63]);
        assert(host_rgba[4 * i + 1] == level_table[(i + 21) & 63]);
        assert(host_rgba[4 * i + 2] == level_table[i & 63]);
        assert(host_rgba[4 * i + 3] == 255);
    }
}

// Colour bytes above 63 keep their low 6 bits; the host's answer comes back.
static void test_palette_mask(void)
{
    u8 bgr0[PLAT_PALETTE_BYTES] = {0};

    bgr0[0] = 0xff;
    bgr0[1] = 0x40;
    bgr0[2] = 0x7f;
    host_answer.ok = 1;
    assert(plat_video_palette(bgr0).ok);
    assert(host_rgba[0] == 255);
    assert(host_rgba[1] == 0);
    assert(host_rgba[2] == 255);
    assert(host_rgba[3] == 255);
    host_answer.ok = 0;
    assert(!plat_video_palette(bgr0).ok);
    assert(host_palette_calls == 3);
}

static void test_open(void)
{
    expect_closed();
    host_init_answer.ok = 1;
    assert(plat_video_init("Duke Nukem 3D", PLAT_FULLSCREEN).ok);
    expect_log("init\n");

    host_open_answer = host_frame;
    assert(plat_video_open(320, 200).ok);
    expect_log("close\nopen Duke Nukem 3D 1 320x200 320x240\n");
    assert(plat_video_pixels() == host_frame);
    assert(plat_video_width() == 320);
    assert(plat_video_height() == 200);

    assert(plat_video_open(640, 350).ok);
    expect_log("close\nopen Duke Nukem 3D 1 640x350 640x480\n");
    assert(plat_video_width() == 640);
    assert(plat_video_height() == 350);

    plat_video_close();
    expect_log("close\n");
    expect_closed();

    host_open_answer = NULL;
    assert(!plat_video_open(800, 600).ok);
    expect_log("close\nopen Duke Nukem 3D 1 800x600 800x600\n");
    expect_closed();
}

static void test_title(void)
{
    char title[LONG_TITLE + 1] = {0};
    char want[LINE_BYTES] = {0};

    memset(title, 'T', LONG_TITLE);
    host_init_answer.ok = 1;
    assert(plat_video_init(title, PLAT_WINDOWED).ok);
    host_open_answer = host_frame;
    assert(plat_video_open(320, 200).ok);
    title[TITLE_KEPT] = '\0';
    assert(snprintf(want, sizeof(want), "init\nclose\nopen %s 0 320x200 320x240\n", title) > 0);
    expect_log(want);

    host_init_answer.ok = 0;
    assert(!plat_video_init("x", PLAT_WINDOWED).ok);
    expect_log("init\n");
}

static void test_pass_through(void)
{
    const u8 bmp[3] = {0x42, 0x4d, 0};

    plat_video_quit();
    expect_log("close\nquit\n");
    expect_closed();
    plat_video_exit();
    expect_log("exit\n");
    plat_video_show();
    expect_log("show\n");

    for (b32 ok = 1; ok >= 0; ok--) {
        host_answer.ok = ok;
        assert(plat_video_capture("shot.bmp").ok == ok);
        assert(plat_video_icon(bmp, sizeof(bmp)).ok == ok);
        assert(plat_video_grabbed() == ok);
        expect_log("capture shot.bmp\nicon 66 3\ngrabbed\n");
    }
    plat_video_grab(PLAT_GRAB_ON);
    plat_video_grab(PLAT_GRAB_OFF);
    expect_log("grab 1\ngrab 0\n");
    assert(plat_video_driver() == host_driver_text);
    assert(plat_video_error() == host_error_text);
    expect_log("driver\nerror\n");
}

i32 main(void)
{
    test_screen_h();
    test_modes();
    test_palette_levels();
    test_palette_mask();
    test_open();
    test_title();
    test_pass_through();
    puts("plat_video: ok");
    return 0;
}
