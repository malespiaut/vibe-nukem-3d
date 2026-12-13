// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The window, the 8-bit frame the engine draws on, its palette, and the list of sizes.
#ifndef PLAT_VIDEO_H
#define PLAT_VIDEO_H

#include <plat_types.h>

struct plat_ok {
    b32 ok;
};

// The window's kind.
enum plat_screen {
    PLAT_WINDOWED = 0,
    PLAT_FULLSCREEN = 1,
};

// Whether the window holds the mouse.
enum plat_grab {
    PLAT_GRAB_OFF = 0,
    PLAT_GRAB_ON = 1,
};

enum {
    PLAT_PALETTE_ENTRIES = 256,
    PLAT_PALETTE_BYTES = 1024, // 4 bytes an entry
};

// Keeps the title, cut to 63 bytes, and the kind for the next window, then starts the host's
// video.
ATTR_MUST_USE struct plat_ok plat_video_init(const char *title, enum plat_screen screen);
// plat_video_close, then the host's video stops.
void plat_video_quit(void);
// The host ends its library.
void plat_video_exit(void);
// Closes, then opens a window w by plat_video_screen_h(w) with the kept title and kind, showing
// a frame of w by h bytes. On failure the frame is NULL and the sizes 0. w above 0, h not
// below 0.
ATTR_MUST_USE struct plat_ok plat_video_open(i32 w, i32 h);
// The host closes the window. The frame becomes NULL and the sizes 0.
void plat_video_close(void);
// The frame, w by h bytes, row after row; NULL when nothing is open.
u8 *plat_video_pixels(void);
// The frame's size; 0 when nothing is open.
i32 plat_video_width(void);
i32 plat_video_height(void);
// Entry i of the 1024 bytes is blue, green, red and a fourth byte, each colour 6 bits. The host
// gets red, green, blue and 255, each colour as (v & 63) * 255 / 63. The host's answer.
struct plat_ok plat_video_palette(const u8 *bgr0);
// The host shows the frame.
void plat_video_show(void);
// The host writes the frame and its palette as a BMP file.
struct plat_ok plat_video_capture(const char *path);
// The host takes the bytes of a BMP file as the window's icon.
struct plat_ok plat_video_icon(const u8 *bmp, usize size);
b32 plat_video_grabbed(void);
void plat_video_grab(enum plat_grab mode);
// The host's video driver name and its last error.
const char *plat_video_driver(void);
const char *plat_video_error(void);
// Sets *w and *h to size index of the list and gives 1; past the list gives 0 and leaves them.
b32 plat_video_mode(i32 index, i32 *w, i32 *h);
// The window's height for a frame w wide: w * 3 / 4.
i32 plat_video_screen_h(i32 w);

// The host, Platform/src/plat_host_sdl.c.
struct plat_ok plat_host_video_init(void);
void plat_host_video_quit(void);
void plat_host_video_exit(void);
// A window screen_w by screen_h of that title and kind, and a frame w by h; NULL on failure.
u8 *plat_host_video_open(const char *title, enum plat_screen screen, i32 w, i32 h,
                         i32 screen_w, i32 screen_h);
void plat_host_video_close(void);
// 256 entries of red, green, blue and alpha. Not ok when no window is open.
struct plat_ok plat_host_video_palette(const u8 *rgba);
void plat_host_video_show(void);
struct plat_ok plat_host_video_capture(const char *path);
// Not ok when the bytes load as no image.
struct plat_ok plat_host_video_icon(const u8 *bmp, usize size);
b32 plat_host_video_grabbed(void);
void plat_host_video_grab(enum plat_grab mode);
const char *plat_host_video_driver(void);
const char *plat_host_video_error(void);

#endif
