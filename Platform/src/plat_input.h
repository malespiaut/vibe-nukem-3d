// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// Keyboard, mouse and joystick: the host's events, and what the engine makes of them.
#ifndef PLAT_INPUT_H
#define PLAT_INPUT_H

#include <plat_types.h>

// plat_host_event.kind.
enum plat_host_kind {
    PLAT_HOST_OTHER = 0,
    PLAT_HOST_KEY = 1,
    PLAT_HOST_MOUSE_MOTION = 2,
    PLAT_HOST_MOUSE_BUTTON = 3,
    PLAT_HOST_MOUSE_WHEEL = 4,
    PLAT_HOST_JOY_BALL = 5,
    PLAT_HOST_QUIT = 6,
};

// Bits of plat_host_event.mods, either side of each modifier.
enum {
    PLAT_MOD_SHIFT = 1,
    PLAT_MOD_CTRL = 2,
    PLAT_MOD_ALT = 4,
};

// One event of the host. Fields a kind does not name are 0.
struct plat_host_event {
    u8 kind;   // enum plat_host_kind
    u8 down;   // KEY, MOUSE_BUTTON: 1 pressed, 0 released
    u8 repeat; // KEY: 1 for a repeat of a held key
    u8 button; // MOUSE_BUTTON: the host's number, 1 left, 2 middle, 3 right
    u16 usage; // KEY: usage number of the USB keyboard page
    u16 mods;  // KEY: PLAT_MOD_ bits
    i32 x;     // MOUSE_MOTION, JOY_BALL: movement
    i32 y;     // MOUSE_MOTION, JOY_BALL: movement; MOUSE_WHEEL: 1, -1 or 0
};

// The host, Platform/src/plat_host_sdl.c.
// One event into *out and 1; 0 and *out not written when no event waits.
b32 plat_host_poll(struct plat_host_event *out);
// The host's modifier state becomes empty.
void plat_host_clear_mods(void);

// plat_input_event.kind: what the engine does for one host event.
enum plat_input_kind {
    PLAT_INPUT_NONE = 0,        // nothing: the event was dropped, or changed the mouse only
    PLAT_INPUT_KEYS = 1,        // give bytes[0] to bytes[count - 1] to keyhandler
    PLAT_INPUT_FULLSCREEN = 2,  // switch the video mode, give the bytes, plat_input_clear_mods
    PLAT_INPUT_GRAB_TOGGLE = 3, // free the mouse if it is held, hold it if it is free
    PLAT_INPUT_QUIT = 4,        // leave the game
};

// What the engine says of the mouse when it asks for an event.
enum plat_mouse_mode {
    PLAT_MOUSE_NO_VIDEO = 0, // no window: a motion is dropped
    PLAT_MOUSE_FREE = 1,     // a window that does not hold the mouse: a mouse motion clears
                             // the count
    PLAT_MOUSE_GRABBED = 2,  // the window holds the mouse: a mouse motion adds to the count
};

struct plat_input_event {
    u8 kind;  // enum plat_input_kind
    u8 count; // bytes given
    u8 bytes[3];
};

enum { PLAT_INPUT_DRAIN_MAX = 65536 };

// The DOS code of a usage: 0xNN, 0xE0NN for an extended key, 0 for none.
u16 plat_input_key_code(u16 usage);
// The key of plat_script_key into *out and 1 where it gives one; else one event of
// plat_host_poll into *out and 1; 0 and *out not written when none waits.
b32 plat_input_next(struct plat_input_event *out, enum plat_mouse_mode mode);
// Calls plat_host_clear_mods.
void plat_input_clear_mods(void);
// Drops the host's events, at most PLAT_INPUT_DRAIN_MAX.
void plat_input_drain(void);
// The motion count becomes 0, 0. The buttons stay.
void plat_mouse_clear(void);
// The motion count into *x, *y, then 0, 0.
void plat_mouse_take(i32 *x, i32 *y);
// The button bits: 0 left, 1 right, 2 middle, 3 wheel up, 4 wheel down. Bits 3 and 4 are
// cleared after the read.
i32 plat_mouse_buttons(void);

// The joystick, Platform/src/plat_host_sdl.c. With BUILD_SDLJOYSTICK=none init opens no stick;
// else it tries to open, of the sticks SDL lists, the last that has the variable's value as its
// name, or the first.
void plat_joystick_init(void);
void plat_joystick_deinit(void);
b32 plat_joystick_update(void);       // 0 with no stick open
i32 plat_joystick_axis(i32 axis);     // 0 with no stick open
i32 plat_joystick_hat(i32 hat);       // -1 with no stick open
b32 plat_joystick_button(i32 button); // 0 with no stick open

#endif
