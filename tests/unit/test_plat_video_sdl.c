// SPDX-License-Identifier: GPL-2.0-or-later
// plat_video.c and the video of plat_host_sdl.c against SDL3. Usage: test_plat_video_sdl FILE
// CMake gives SDL_VIDEODRIVER=dummy, under which the renderer is the software one, and FILE,
// where the capture is written and then removed. The screen is read back with
// SDL_RenderReadPixels of the window's renderer.
#include <string.h>

#include <SDL3/SDL.h>

#include <plat_types.h>
#include <plat_video.h>

enum {
    LEVELS = 64,
    PATH_BYTES = 4096,
    ICON_BYTES = 66,
    COLUMNS_W = 320,
    COLUMNS_H = 200,
    PALETTE_INDEX = 5,
};

// (v * 255) / 63 for v from 0 to 63.
static const u8 level_table[LEVELS] = {
    0,   4,   8,   12,  16,  20,  24,  28,  32,  36,  40,  44,  48,  52,  56,  60,
    64,  68,  72,  76,  80,  85,  89,  93,  97,  101, 105, 109, 113, 117, 121, 125,
    129, 133, 137, 141, 145, 149, 153, 157, 161, 165, 170, 174, 178, 182, 186, 190,
    194, 198, 202, 206, 210, 214, 218, 222, 226, 230, 234, 238, 242, 246, 250, 255,
};

// A BMP of 1 by 1 pixel, 1 bit a pixel: file header, information header, 2 colours, 1 row.
static const u8 icon_bmp[ICON_BYTES] = {
    'B', 'M', 66, 0, 0, 0, 0, 0, 0, 0, 62, 0, 0, 0,
    40, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 4, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 255, 255, 255, 0,
    0x80, 0, 0, 0,
};

static u8 ramp[PLAT_PALETTE_BYTES];

// Entry i: blue i & 63, green i >> 6, red 0.
static void set_ramp(void)
{
    memset(ramp, 0, sizeof(ramp));
    for (i32 i = 0; i < PLAT_PALETTE_ENTRIES; i++) {
        ramp[4 * i] = (u8)(i & 63);
        ramp[4 * i + 1] = (u8)(i >> 6);
    }
    assert(plat_video_palette(ramp).ok);
}

static SDL_Window *only_window(void)
{
    i32 count = 0;
    SDL_Window **windows = NULL;
    SDL_Window *window = NULL;

    windows = SDL_GetWindows(&count);
    assert(windows != NULL);
    assert(count == 1);
    window = windows[0];
    SDL_free(windows);
    return window;
}

// The screen as red, green, blue, alpha bytes.
static SDL_Surface *read_screen(void)
{
    SDL_Surface *shot = NULL;
    SDL_Surface *rgba = NULL;

    shot = SDL_RenderReadPixels(SDL_GetRenderer(only_window()), NULL);
    assert(shot != NULL);
    rgba = SDL_ConvertSurface(shot, SDL_PIXELFORMAT_RGBA32);
    assert(rgba != NULL);
    SDL_DestroySurface(shot);
    return rgba;
}

static const u8 *pixel_at(const SDL_Surface *screen, i32 x, i32 y)
{
    const u8 *row = NULL;

    assert(x < screen->w);
    assert(y < screen->h);
    row = (const u8 *)screen->pixels + y * screen->pitch;
    return row + 4 * x;
}

// The pixel shows entry of the ramp.
static void expect_entry(const SDL_Surface *screen, i32 x, i32 y, i32 entry)
{
    const u8 *p = NULL;

    p = pixel_at(screen, x, y);
    assert(p[0] == 0);
    assert(p[1] == level_table[entry >> 6]);
    assert(p[2] == level_table[entry & 63]);
    assert(p[3] == 255);
}

static void expect_window(const char *title, SDL_WindowFlags fullscreen)
{
    SDL_Window *window = NULL;

    window = only_window();
    assert(strcmp(SDL_GetWindowTitle(window), title) == 0);
    assert((SDL_GetWindowFlags(window) & SDL_WINDOW_FULLSCREEN) == fullscreen);
}

static void expect_window_size(i32 w, i32 h)
{
    i32 window_w = 0;
    i32 window_h = 0;

    assert(SDL_GetWindowSize(only_window(), &window_w, &window_h));
    assert(window_w == w);
    assert(window_h == h);
}

static void test_start(void)
{
    assert(plat_video_init("plat_video_sdl", PLAT_WINDOWED).ok);
    assert(!plat_video_open(320, 0).ok);
    assert(plat_video_pixels() == NULL);
    assert(plat_video_width() == 0);
    assert(strcmp(plat_video_error(), "Texture dimensions can't be 0") == 0);
    assert(strcmp(plat_video_driver(), "dummy") == 0);
    assert(plat_video_open(320, 200).ok);
    expect_window("plat_video_sdl", 0);
}

// Row r of the frame holds index r % 256; screen row y shows frame row
// (2y + 1) * h / (2 * screen_h).
static void test_size(i32 w, i32 h)
{
    i32 screen_h = 0;
    SDL_Surface *screen = NULL;
    u8 *pixels = NULL;

    screen_h = w * 3 / 4;
    assert(plat_video_open(w, h).ok);
    expect_window_size(w, screen_h);
    assert(plat_video_width() == w);
    assert(plat_video_height() == h);
    pixels = plat_video_pixels();
    for (i32 r = 0; r < h; r++) {
        memset(pixels + r * w, r % 256, (usize)w);
    }
    set_ramp();
    plat_video_show();
    screen = read_screen();
    assert(screen->w == w);
    assert(screen->h == screen_h);
    for (i32 y = 0; y < screen_h; y++) {
        i32 row = 0;

        row = (2 * y + 1) * h / (2 * screen_h);
        for (i32 x = 0; x < w; x++) {
            expect_entry(screen, x, y, row % 256);
        }
    }
    SDL_DestroySurface(screen);
}

static void test_sizes(void)
{
    i32 w = 0;
    i32 h = 0;

    for (i32 i = 0; plat_video_mode(i, &w, &h); i++) {
        test_size(w, h);
    }
}

// Column x of a 320 by 200 frame holds index x % 200.
static void test_columns(void)
{
    SDL_Surface *screen = NULL;
    u8 *pixels = NULL;

    assert(plat_video_open(COLUMNS_W, COLUMNS_H).ok);
    pixels = plat_video_pixels();
    for (i32 i = 0; i < COLUMNS_W * COLUMNS_H; i++) {
        pixels[i] = (u8)(i % COLUMNS_W % COLUMNS_H);
    }
    set_ramp();
    plat_video_show();
    screen = read_screen();
    for (i32 y = 0; y < screen->h; y++) {
        for (i32 x = 0; x < COLUMNS_W; x++) {
            expect_entry(screen, x, y, x % COLUMNS_H);
        }
    }
    SDL_DestroySurface(screen);
}

static void expect_colour(u8 r, u8 g, u8 b)
{
    SDL_Surface *screen = NULL;
    const u8 *p = NULL;

    screen = read_screen();
    p = pixel_at(screen, 0, 0);
    assert(p[0] == r);
    assert(p[1] == g);
    assert(p[2] == b);
    assert(p[3] == 255);
    SDL_DestroySurface(screen);
}

// A palette set after a shown frame shows with the next frame.
static void test_palette_change(void)
{
    u8 bgr0[PLAT_PALETTE_BYTES] = {0};

    memset(plat_video_pixels(), PALETTE_INDEX, COLUMNS_W * COLUMNS_H);
    bgr0[4 * PALETTE_INDEX] = 63;
    assert(plat_video_palette(bgr0).ok);
    plat_video_show();
    expect_colour(0, 0, 255);
    bgr0[4 * PALETTE_INDEX] = 0;
    bgr0[4 * PALETTE_INDEX + 1] = 21;
    bgr0[4 * PALETTE_INDEX + 2] = 42;
    assert(plat_video_palette(bgr0).ok);
    plat_video_show();
    expect_colour(170, 85, 0);
}

static void expect_capture(const char *path, const u8 *frame)
{
    SDL_Surface *loaded = NULL;
    SDL_Palette *palette = NULL;

    loaded = SDL_LoadBMP(path);
    assert(loaded != NULL);
    assert(loaded->format == SDL_PIXELFORMAT_INDEX8);
    assert(loaded->w == COLUMNS_W);
    assert(loaded->h == COLUMNS_H);
    for (i32 y = 0; y < COLUMNS_H; y++) {
        const u8 *row = NULL;

        row = (const u8 *)loaded->pixels + y * loaded->pitch;
        assert(memcmp(row, frame + y * COLUMNS_W, COLUMNS_W) == 0);
    }
    palette = SDL_GetSurfacePalette(loaded);
    assert(palette != NULL);
    assert(palette->ncolors == PLAT_PALETTE_ENTRIES);
    for (i32 i = 0; i < PLAT_PALETTE_ENTRIES; i++) {
        assert(palette->colors[i].r == 0);
        assert(palette->colors[i].g == level_table[i >> 6]);
        assert(palette->colors[i].b == level_table[i & 63]);
    }
    SDL_DestroySurface(loaded);
}

// Index i * 7 / 3 at pixel i, the ramp palette.
static void test_capture(const char *path)
{
    char missing[PATH_BYTES] = {0};
    u8 *pixels = NULL;

    pixels = plat_video_pixels();
    for (i32 i = 0; i < COLUMNS_W * COLUMNS_H; i++) {
        pixels[i] = (u8)(i * 7 / 3);
    }
    set_ramp();
    assert(plat_video_capture(path).ok);
    expect_capture(path, pixels);
    assert(remove(path) == 0);
    assert(snprintf(missing, sizeof(missing), "%s.missing/shot.bmp", path) > 0);
    assert(!plat_video_capture(missing).ok);
}

static void test_icon(void)
{
    static const char text[] = "not a bitmap";

    assert(plat_video_icon(icon_bmp, sizeof(icon_bmp)).ok);
    assert(!plat_video_icon(icon_bmp, sizeof(icon_bmp) - 1).ok);
    assert(!plat_video_icon((const u8 *)text, sizeof(text) - 1).ok);
}

static void test_grab(void)
{
    plat_video_grab(PLAT_GRAB_ON);
    assert(plat_video_grabbed());
    plat_video_grab(PLAT_GRAB_OFF);
    assert(!plat_video_grabbed());
    plat_video_grab(PLAT_GRAB_ON);
    assert(plat_video_grabbed());
}

static void test_closed(void)
{
    plat_video_close();
    assert(plat_video_pixels() == NULL);
    assert(plat_video_width() == 0);
    assert(!plat_video_grabbed());
    assert(!plat_video_palette(ramp).ok);
    plat_video_quit();
    assert(plat_video_init("again", PLAT_FULLSCREEN).ok);
    assert(plat_video_open(640, 480).ok);
    expect_window("again", SDL_WINDOW_FULLSCREEN);
}

i32 main(i32 argc, char **argv)
{
    assert(argc == 2);
    test_start();
    test_sizes();
    test_columns();
    test_palette_change();
    test_capture(argv[1]);
    test_icon();
    test_grab();
    test_closed();
    plat_video_quit();
    plat_video_exit();
    puts("plat_video_sdl: ok");
    return 0;
}
