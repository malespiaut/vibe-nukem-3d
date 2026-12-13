// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The kept state of the window, the palette conversion and the list of sizes. The host does
// the rest.
#include <string.h>

#include <plat_video.h>

enum {
    TITLE_BYTES = 64, // 63 bytes and the end
    LEVEL_MASK = 63,  // the 6 bits of a VGA colour
    LEVEL_MAX = 255,
};

// The sizes getvalidvesamodes of Engine/src/display.c adds to the mode list, in that order.
static const i32 modes[][2] = {{320, 200}, {640, 350}, {640, 480}, {800, 600}, {1024, 768}};

static char title[TITLE_BYTES];
static enum plat_screen screen_kind;
static u8 *pixels;
static i32 width;
static i32 height;

struct plat_ok plat_video_init(const char *name, enum plat_screen screen)
{
    usize n = 0;

    assert(name != NULL);
    n = strlen(name);
    if (n > TITLE_BYTES - 1) {
        n = TITLE_BYTES - 1;
    }
    memset(title, 0, sizeof(title));
    memcpy(title, name, n);
    screen_kind = screen;
    return plat_host_video_init();
}

void plat_video_quit(void)
{
    plat_video_close();
    plat_host_video_quit();
}

void plat_video_exit(void)
{
    plat_host_video_exit();
}

struct plat_ok plat_video_open(i32 w, i32 h)
{
    struct plat_ok result = {0};
    u8 *frame = NULL;

    assert(w > 0);
    assert(h >= 0);
    plat_video_close();
    frame = plat_host_video_open(title, screen_kind, w, h, w, plat_video_screen_h(w));
    if (frame == NULL) {
        return result;
    }
    pixels = frame;
    width = w;
    height = h;
    result.ok = 1;
    return result;
}

void plat_video_close(void)
{
    plat_host_video_close();
    pixels = NULL;
    width = 0;
    height = 0;
}

u8 *plat_video_pixels(void)
{
    return pixels;
}

i32 plat_video_width(void)
{
    return width;
}

i32 plat_video_height(void)
{
    return height;
}

// 0 to 63, from the low 6 bits of v, made 0 to 255.
static u8 level(u8 v)
{
    return (u8)((v & LEVEL_MASK) * LEVEL_MAX / LEVEL_MASK);
}

struct plat_ok plat_video_palette(const u8 *bgr0)
{
    u8 rgba[PLAT_PALETTE_BYTES] = {0};

    assert(bgr0 != NULL);
    for (i32 i = 0; i < PLAT_PALETTE_BYTES; i += 4) {
        rgba[i] = level(bgr0[i + 2]);
        rgba[i + 1] = level(bgr0[i + 1]);
        rgba[i + 2] = level(bgr0[i]);
        rgba[i + 3] = LEVEL_MAX;
    }
    return plat_host_video_palette(rgba);
}

void plat_video_show(void)
{
    plat_host_video_show();
}

struct plat_ok plat_video_capture(const char *path)
{
    assert(path != NULL);
    return plat_host_video_capture(path);
}

struct plat_ok plat_video_icon(const u8 *bmp, usize size)
{
    assert(bmp != NULL);
    return plat_host_video_icon(bmp, size);
}

b32 plat_video_grabbed(void)
{
    return plat_host_video_grabbed();
}

void plat_video_grab(enum plat_grab mode)
{
    plat_host_video_grab(mode);
}

const char *plat_video_driver(void)
{
    return plat_host_video_driver();
}

const char *plat_video_error(void)
{
    return plat_host_video_error();
}

b32 plat_video_mode(i32 index, i32 *w, i32 *h)
{
    assert(w != NULL);
    assert(h != NULL);
    if (index < 0) {
        return 0;
    }
    if (index >= (i32)countof(modes)) {
        return 0;
    }
    *w = modes[index][0];
    *h = modes[index][1];
    return 1;
}

i32 plat_video_screen_h(i32 w)
{
    return w * 3 / 4;
}
