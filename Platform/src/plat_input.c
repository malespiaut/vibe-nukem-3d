// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The host's events made into what the engine reads: the bytes keyhandler takes, and the
// mouse's motion count and button bits.
#include <plat_input.h>
#include <plat_script.h>

enum {
    USAGE_M = 0x10,
    USAGE_RETURN = 0x28,
    USAGE_PAUSE = 0x48,
    USAGE_KP_ENTER = 0x58,
    USAGE_LALT = 0xE2,
    USAGE_RALT = 0xE6,
    CODE_COUNT = 0xE7, // one more than the highest usage that has a code
    EXTENDED = 0xE0,
    RELEASE = 0x80, // added to the code of a key that goes up
    BALL_DIVISOR = 100,
    BUTTON_LEFT = 1,
    BUTTON_MIDDLE = 2,
    BUTTON_RIGHT = 3,
    WHEEL_UP_BIT = 1 << 3,
    WHEEL_DOWN_BIT = 1 << 4,
};

// The DOS code of each usage, as scancodes[] of Engine/src/display.c had it: 0xE0 above the
// code of an extended key.
static const u16 key_codes[CODE_COUNT] = {
    [0x04] = 0x1E,   // A
    [0x05] = 0x30,   // B
    [0x06] = 0x2E,   // C
    [0x07] = 0x20,   // D
    [0x08] = 0x12,   // E
    [0x09] = 0x21,   // F
    [0x0A] = 0x22,   // G
    [0x0B] = 0x23,   // H
    [0x0C] = 0x17,   // I
    [0x0D] = 0x24,   // J
    [0x0E] = 0x25,   // K
    [0x0F] = 0x26,   // L
    [0x10] = 0x32,   // M
    [0x11] = 0x31,   // N
    [0x12] = 0x18,   // O
    [0x13] = 0x19,   // P
    [0x14] = 0x10,   // Q
    [0x15] = 0x13,   // R
    [0x16] = 0x1F,   // S
    [0x17] = 0x14,   // T
    [0x18] = 0x16,   // U
    [0x19] = 0x2F,   // V
    [0x1A] = 0x11,   // W
    [0x1B] = 0x2D,   // X
    [0x1C] = 0x15,   // Y
    [0x1D] = 0x2C,   // Z
    [0x1E] = 0x02,   // 1
    [0x1F] = 0x03,   // 2
    [0x20] = 0x04,   // 3
    [0x21] = 0x05,   // 4
    [0x22] = 0x06,   // 5
    [0x23] = 0x07,   // 6
    [0x24] = 0x08,   // 7
    [0x25] = 0x09,   // 8
    [0x26] = 0x0A,   // 9
    [0x27] = 0x0B,   // 0
    [0x28] = 0x1C,   // Return
    [0x29] = 0x01,   // Escape
    [0x2A] = 0x0E,   // Backspace
    [0x2B] = 0x0F,   // Tab
    [0x2C] = 0x39,   // Space
    [0x2D] = 0x0C,   // Minus
    [0x2E] = 0x0D,   // Equals
    [0x2F] = 0x1A,   // Left bracket
    [0x30] = 0x1B,   // Right bracket
    [0x31] = 0x2B,   // Backslash
    [0x33] = 0x27,   // Semicolon
    [0x34] = 0x28,   // Apostrophe
    [0x35] = 0x29,   // Grave
    [0x36] = 0x33,   // Comma
    [0x37] = 0x34,   // Period
    [0x38] = 0x35,   // Slash
    [0x39] = 0x3A,   // Caps Lock
    [0x3A] = 0x3B,   // F1
    [0x3B] = 0x3C,   // F2
    [0x3C] = 0x3D,   // F3
    [0x3D] = 0x3E,   // F4
    [0x3E] = 0x3F,   // F5
    [0x3F] = 0x40,   // F6
    [0x40] = 0x41,   // F7
    [0x41] = 0x42,   // F8
    [0x42] = 0x43,   // F9
    [0x43] = 0x44,   // F10
    [0x44] = 0x57,   // F11
    [0x45] = 0x58,   // F12
    [0x46] = 0xE037, // Print Screen
    [0x47] = 0x46,   // Scroll Lock
    [0x48] = 0x59,   // Pause
    [0x49] = 0xE052, // Insert
    [0x4A] = 0xE047, // Home
    [0x4B] = 0xE049, // Page Up
    [0x4C] = 0xE053, // Delete
    [0x4D] = 0xE04F, // End
    [0x4E] = 0xE051, // Page Down
    [0x4F] = 0xE04D, // Right
    [0x50] = 0xE04B, // Left
    [0x51] = 0xE050, // Down
    [0x52] = 0xE048, // Up
    [0x53] = 0x45,   // Num Lock
    [0x54] = 0xE035, // Keypad /
    [0x55] = 0x37,   // Keypad *
    [0x56] = 0x4A,   // Keypad -
    [0x57] = 0x4E,   // Keypad +
    [0x58] = 0xE01C, // Keypad Enter
    [0x59] = 0x4F,   // Keypad 1
    [0x5A] = 0x50,   // Keypad 2
    [0x5B] = 0x51,   // Keypad 3
    [0x5C] = 0x4B,   // Keypad 4
    [0x5D] = 0x4C,   // Keypad 5
    [0x5E] = 0x4D,   // Keypad 6
    [0x5F] = 0x47,   // Keypad 7
    [0x60] = 0x48,   // Keypad 8
    [0x61] = 0x49,   // Keypad 9
    [0x62] = 0x52,   // Keypad 0
    [0x63] = 0x53,   // Keypad .
    [0x9A] = 0xE037, // SysRq
    [0xE0] = 0x1D,   // Left Ctrl
    [0xE1] = 0x2A,   // Left Shift
    [0xE2] = 0x38,   // Left Alt
    [0xE4] = 0xE01D, // Right Ctrl
    [0xE5] = 0x36,   // Right Shift
    [0xE6] = 0xE038, // Right Alt
};

// The motion count and the button bits, between two reads of the engine.
static i32 mouse_x;
static i32 mouse_y;
static i32 mouse_buttons;

// Return went down with Shift held: it gives keypad Enter's code until it goes up.
static b32 keypad_enter_held;

u16 plat_input_key_code(u16 usage)
{
    if (usage >= CODE_COUNT) {
        return 0;
    }
    return key_codes[usage];
}

// Keypad Enter's code for Return pressed with Shift, and for its release; else 0.
static u16 keypad_enter_code(const struct plat_host_event *host)
{
    if (host->usage != USAGE_RETURN) {
        return 0;
    }
    if (host->down) {
        if ((host->mods & PLAT_MOD_SHIFT) == 0) {
            return 0;
        }
        keypad_enter_held = 1;
        return key_codes[USAGE_KP_ENTER];
    }
    if (!keypad_enter_held) {
        return 0;
    }
    keypad_enter_held = 0;
    return key_codes[USAGE_KP_ENTER];
}

// The bytes of a key: 0xE0 for an extended code, then the usage's own low byte, plus RELEASE
// for a key that goes up.
static void key_bytes(struct plat_input_event *out, u16 code, const struct plat_host_event *host)
{
    u8 low = (u8)(key_codes[host->usage] & 0xFF);

    out->kind = PLAT_INPUT_KEYS;
    if ((code >> 8) != 0) {
        out->bytes[out->count] = EXTENDED;
        out->count++;
    }
    if (!host->down) {
        low = (u8)(low + RELEASE);
    }
    out->bytes[out->count] = low;
    out->count++;
}

static b32 is_grab_chord(const struct plat_host_event *host)
{
    if (host->usage != USAGE_M || !host->down) {
        return 0;
    }
    return (host->mods & PLAT_MOD_CTRL) != 0;
}

static b32 is_fullscreen_chord(const struct plat_host_event *host)
{
    if (host->usage != USAGE_RETURN && host->usage != USAGE_KP_ENTER) {
        return 0;
    }
    if (!host->down) {
        return 0;
    }
    return (host->mods & PLAT_MOD_ALT) != 0;
}

static void key_event(const struct plat_host_event *host, struct plat_input_event *out)
{
    if (!host->down && host->usage == USAGE_PAUSE) {
        return;
    }
    if (host->repeat) {
        return;
    }
    if (is_grab_chord(host)) {
        out->kind = PLAT_INPUT_GRAB_TOGGLE;
        return;
    }

    // 0xE0, the prefix of an extended key, then the code of Right Alt and the code of Left Alt,
    // each with RELEASE: 0xE0, 0xB8, 0xB8.
    if (is_fullscreen_chord(host)) {
        out->kind = PLAT_INPUT_FULLSCREEN;
        out->bytes[0] = (u8)(key_codes[USAGE_RALT] >> 8);
        out->bytes[1] = (u8)((key_codes[USAGE_RALT] & 0xFF) + RELEASE);
        out->bytes[2] = (u8)((key_codes[USAGE_LALT] & 0xFF) + RELEASE);
        out->count = 3;
        return;
    }

    u16 code = keypad_enter_code(host);
    if (code == 0) {
        code = plat_input_key_code(host->usage);
    }
    if (code == 0) {
        return;
    }
    key_bytes(out, code, host);
}

// The host's right button is bit 1 and its middle button bit 2. A release flips the bit.
static void button_event(const struct plat_host_event *host)
{
    i32 button = host->button;

    if (button < BUTTON_LEFT || button > BUTTON_RIGHT) {
        return;
    }
    if (button == BUTTON_RIGHT) {
        button = BUTTON_MIDDLE;
    } else if (button == BUTTON_MIDDLE) {
        button = BUTTON_RIGHT;
    }
    if (host->down) {
        mouse_buttons |= 1 << (button - 1);
    } else {
        mouse_buttons ^= 1 << (button - 1);
    }
}

static void wheel_event(const struct plat_host_event *host)
{
    if (host->y > 0) {
        mouse_buttons |= WHEEL_UP_BIT;
    } else if (host->y < 0) {
        mouse_buttons |= WHEEL_DOWN_BIT;
    }
}

// Both kinds are dropped with no video. Else a ball replaces the count, and a mouse motion adds
// to it while the window holds the mouse and clears it while it does not.
static void motion_event(const struct plat_host_event *host, enum plat_mouse_mode mode)
{
    if (mode == PLAT_MOUSE_NO_VIDEO) {
        return;
    }
    if (host->kind == PLAT_HOST_JOY_BALL) {
        mouse_x = host->x / BALL_DIVISOR;
        mouse_y = host->y / BALL_DIVISOR;
        return;
    }
    if (mode == PLAT_MOUSE_GRABBED) {
        mouse_x += host->x;
        mouse_y += host->y;
        return;
    }
    mouse_x = 0;
    mouse_y = 0;
}

b32 plat_input_next(struct plat_input_event *out, enum plat_mouse_mode mode)
{
    struct plat_host_event host = {0};

    assert(out != NULL);
    if (plat_script_key(out)) {
        return 1;
    }
    if (!plat_host_poll(&host)) {
        return 0;
    }
    out->kind = PLAT_INPUT_NONE;
    out->count = 0;
    switch (host.kind) {
    case PLAT_HOST_KEY:
        key_event(&host, out);
        break;
    case PLAT_HOST_MOUSE_MOTION:
    case PLAT_HOST_JOY_BALL:
        motion_event(&host, mode);
        break;
    case PLAT_HOST_MOUSE_BUTTON:
        button_event(&host);
        break;
    case PLAT_HOST_MOUSE_WHEEL:
        wheel_event(&host);
        break;
    case PLAT_HOST_QUIT:
        out->kind = PLAT_INPUT_QUIT;
        break;
    default:
        break;
    }
    assert(out->count <= countof(out->bytes));
    return 1;
}

void plat_input_clear_mods(void)
{
    plat_host_clear_mods();
}

void plat_input_drain(void)
{
    struct plat_host_event host = {0};

    for (i32 n = 0; n < PLAT_INPUT_DRAIN_MAX; n++) {
        if (!plat_host_poll(&host)) {
            return;
        }
    }
}

void plat_mouse_clear(void)
{
    mouse_x = 0;
    mouse_y = 0;
}

void plat_mouse_take(i32 *x, i32 *y)
{
    assert(x != NULL);
    assert(y != NULL);
    *x = mouse_x;
    *y = mouse_y;
    mouse_x = 0;
    mouse_y = 0;
}

i32 plat_mouse_buttons(void)
{
    i32 buttons = mouse_buttons;

    mouse_buttons &= ~(WHEEL_UP_BIT | WHEEL_DOWN_BIT);
    return buttons;
}
