// SPDX-License-Identifier: GPL-2.0-or-later
// plat_input.c with a host of its own: a queue of events the test fills, and a count of the
// calls of plat_host_clear_mods. The sc_ constants are those of Game/src/keyboard.h.
#include <string.h>

#include <plat_types.h>
#include <keyboard.h>
#include <plat_input.h>

enum {
    QUEUE_MAX = 8,
    USAGE_A = 0x04,
    USAGE_M = 0x10,
    USAGE_RETURN = 0x28,
    USAGE_PAUSE = 0x48,
    USAGE_RIGHT = 0x4F,
    USAGE_KP_ENTER = 0x58,
    USAGE_LCTRL = 0xE0,
    USAGE_LSHIFT = 0xE1,
    USAGE_UNKNOWN = 0x03,
    USAGE_PAST_TABLE = 0x1FF,
};

// The host: the events pushed and not yet polled, and the calls that clear the modifiers.
static struct plat_host_event queue[QUEUE_MAX];
static i32 queue_head;
static i32 queue_tail;
static i32 clear_mods_calls;

b32 plat_host_poll(struct plat_host_event *out)
{
    if (queue_head == queue_tail) {
        return 0;
    }
    *out = queue[queue_head];
    queue_head++;
    return 1;
}

void plat_host_clear_mods(void)
{
    clear_mods_calls++;
}

static void push(struct plat_host_event event)
{
    assert(queue_tail < QUEUE_MAX);
    queue[queue_tail] = event;
    queue_tail++;
}

static void queue_reset(void)
{
    queue_head = 0;
    queue_tail = 0;
}

// What the engine is told for the one event pushed; the queue is empty after it.
static struct plat_input_event next(enum plat_mouse_mode mode)
{
    struct plat_input_event out;

    memset(&out, 0xAA, sizeof(out));
    assert(plat_input_next(&out, mode));
    assert(queue_head == queue_tail);
    queue_reset();
    return out;
}

static struct plat_host_event key(u16 usage, u8 down, u16 mods)
{
    struct plat_host_event event = {0};

    event.kind = PLAT_HOST_KEY;
    event.usage = usage;
    event.down = down;
    event.mods = mods;
    return event;
}

static struct plat_host_event repeat(u16 usage, u16 mods)
{
    struct plat_host_event event = key(usage, 1, mods);

    event.repeat = 1;
    return event;
}

static struct plat_host_event button(u8 number, u8 down)
{
    struct plat_host_event event = {0};

    event.kind = PLAT_HOST_MOUSE_BUTTON;
    event.button = number;
    event.down = down;
    return event;
}

static struct plat_host_event moved(u8 kind, i32 x, i32 y)
{
    struct plat_host_event event = {0};

    event.kind = kind;
    event.x = x;
    event.y = y;
    return event;
}

// A key that gives the keyboard handler count bytes, first and second.
static void expect_keys(struct plat_host_event event, u8 count, u8 first, u8 second)
{
    push(event);
    struct plat_input_event out = next(PLAT_MOUSE_FREE);
    assert(out.kind == PLAT_INPUT_KEYS);
    assert(out.count == count);
    assert(out.bytes[0] == first);
    assert(count < 2 || out.bytes[1] == second);
}

static void expect_kind(struct plat_host_event event, u8 kind, u8 count)
{
    push(event);
    struct plat_input_event out = next(PLAT_MOUSE_FREE);
    assert(out.kind == kind);
    assert(out.count == count);
}

static void expect_none(struct plat_host_event event)
{
    expect_kind(event, PLAT_INPUT_NONE, 0);
}

// Each usage of the old scancodes[] of Engine/src/display.c and the sc_ constant the game reads
// for it. ext: for an extended key, the byte after 0xE0.
struct row {
    u16 usage;
    u8 sc;
    u8 ext;
};

static const struct row rows[] = {
    {0x04, sc_A, 0},
    {0x05, sc_B, 0},
    {0x06, sc_C, 0},
    {0x07, sc_D, 0},
    {0x08, sc_E, 0},
    {0x09, sc_F, 0},
    {0x0A, sc_G, 0},
    {0x0B, sc_H, 0},
    {0x0C, sc_I, 0},
    {0x0D, sc_J, 0},
    {0x0E, sc_K, 0},
    {0x0F, sc_L, 0},
    {0x10, sc_M, 0},
    {0x11, sc_N, 0},
    {0x12, sc_O, 0},
    {0x13, sc_P, 0},
    {0x14, sc_Q, 0},
    {0x15, sc_R, 0},
    {0x16, sc_S, 0},
    {0x17, sc_T, 0},
    {0x18, sc_U, 0},
    {0x19, sc_V, 0},
    {0x1A, sc_W, 0},
    {0x1B, sc_X, 0},
    {0x1C, sc_Y, 0},
    {0x1D, sc_Z, 0},
    {0x1E, sc_1, 0},
    {0x1F, sc_2, 0},
    {0x20, sc_3, 0},
    {0x21, sc_4, 0},
    {0x22, sc_5, 0},
    {0x23, sc_6, 0},
    {0x24, sc_7, 0},
    {0x25, sc_8, 0},
    {0x26, sc_9, 0},
    {0x27, sc_0, 0},
    {0x28, sc_Return, 0},
    {0x29, sc_Escape, 0},
    {0x2A, sc_BackSpace, 0},
    {0x2B, sc_Tab, 0},
    {0x2C, sc_Space, 0},
    {0x2D, sc_Minus, 0},
    {0x2E, sc_Equals, 0},
    {0x2F, sc_OpenBracket, 0},
    {0x30, sc_CloseBracket, 0},
    {0x31, sc_BackSlash, 0},
    {0x33, sc_SemiColon, 0},
    {0x34, sc_Quote, 0},
    {0x35, sc_Tilde, 0},
    {0x36, sc_Comma, 0},
    {0x37, sc_Period, 0},
    {0x38, sc_Slash, 0},
    {0x39, sc_CapsLock, 0},
    {0x3A, sc_F1, 0},
    {0x3B, sc_F2, 0},
    {0x3C, sc_F3, 0},
    {0x3D, sc_F4, 0},
    {0x3E, sc_F5, 0},
    {0x3F, sc_F6, 0},
    {0x40, sc_F7, 0},
    {0x41, sc_F8, 0},
    {0x42, sc_F9, 0},
    {0x43, sc_F10, 0},
    {0x44, sc_F11, 0},
    {0x45, sc_F12, 0},
    {0x46, sc_PrintScreen, 0x37},
    {0x47, sc_ScrollLock, 0},
    {0x48, sc_Pause, 0},
    {0x49, sc_Insert, 0x52},
    {0x4A, sc_Home, 0x47},
    {0x4B, sc_PgUp, 0x49},
    {0x4C, sc_Delete, 0x53},
    {0x4D, sc_End, 0x4F},
    {0x4E, sc_PgDn, 0x51},
    {0x4F, sc_RightArrow, 0x4D},
    {0x50, sc_LeftArrow, 0x4B},
    {0x51, sc_DownArrow, 0x50},
    {0x52, sc_UpArrow, 0x48},
    {0x53, sc_NumLock, 0},
    {0x54, sc_kpad_Slash, 0x35},
    {0x55, sc_Kpad_Star, 0},
    {0x56, sc_kpad_Minus, 0},
    {0x57, sc_kpad_Plus, 0},
    {0x58, sc_kpad_Enter, 0x1C},
    {0x59, sc_kpad_1, 0},
    {0x5A, sc_kpad_2, 0},
    {0x5B, sc_kpad_3, 0},
    {0x5C, sc_kpad_4, 0},
    {0x5D, sc_kpad_5, 0},
    {0x5E, sc_kpad_6, 0},
    {0x5F, sc_kpad_7, 0},
    {0x60, sc_kpad_8, 0},
    {0x61, sc_kpad_9, 0},
    {0x62, sc_kpad_0, 0},
    {0x63, sc_kpad_Period, 0},
    {0x9A, sc_PrintScreen, 0x37},
    {0xE0, sc_LeftControl, 0},
    {0xE1, sc_LeftShift, 0},
    {0xE2, sc_LeftAlt, 0},
    {0xE4, sc_RightControl, 0x1D},
    {0xE5, sc_RightShift, 0},
    {0xE6, sc_RightAlt, 0x38},
};

// The 15 pairs of extscanToSC in KB_Startup of Game/src/keyboard.c.
static const struct {
    u8 ext;
    u8 sc;
} extended_map[] = {
    {0x1C, sc_kpad_Enter}, {0x1D, sc_RightControl}, {0x35, sc_kpad_Slash},
    {0x37, sc_PrintScreen}, {0x38, sc_RightAlt},    {0x47, sc_Home},
    {0x48, sc_UpArrow},    {0x49, sc_PgUp},         {0x4B, sc_LeftArrow},
    {0x4D, sc_RightArrow}, {0x4F, sc_End},          {0x50, sc_DownArrow},
    {0x51, sc_PgDn},       {0x52, sc_Insert},       {0x53, sc_Delete},
};

static u8 extended_sc(u8 ext)
{
    for (i32 i = 0; i < countof(extended_map); i++) {
        if (extended_map[i].ext == ext) {
            return extended_map[i].sc;
        }
    }
    return 0;
}

// Whether a key of the old table makes the constant sc.
static b32 sc_made(i32 sc)
{
    if (sc >= 0x01 && sc <= 0x53) {
        return 1;
    }
    if (sc >= 0x57 && sc <= 0x59) {
        return 1;
    }
    if (sc == 0x5A || sc == 0x5E || sc == 0x5F) {
        return 1;
    }
    return sc >= 0x61 && sc <= 0x6C;
}

// The table: each row's code, and the constant it makes once the game maps an extended key.
static void test_table(void)
{
    b32 made[256] = {0};
    i32 extended = 0;

    assert(countof(rows) == 102);
    assert(countof(extended_map) == 15);
    for (i32 i = 0; i < countof(rows); i++) {
        u16 code = plat_input_key_code(rows[i].usage);
        u8 sc = rows[i].sc;

        if (rows[i].ext == 0) {
            assert(code == sc);
        } else {
            assert(code == (0xE000 | rows[i].ext));
            assert(extended_sc(rows[i].ext) == sc);
            extended++;
        }
        made[sc] = 1;
    }
    assert(extended == 16);

    // Of the 65,536 usages, those of the rows alone have a code.
    i32 coded = 0;
    for (i32 usage = 0; usage <= 0xFFFF; usage++) {
        coded += plat_input_key_code((u16)usage) != 0;
    }
    assert(coded == 102);

    // The constants made: 101, Print Screen and SysRq being one.
    i32 distinct = 0;
    for (i32 sc = 0; sc < countof(made); sc++) {
        assert(made[sc] == sc_made(sc));
        distinct += made[sc];
    }
    assert(distinct == 101);
    assert(plat_input_key_code(0x46) == 0xE037);
    assert(plat_input_key_code(0x9A) == 0xE037);
    assert(plat_input_key_code(USAGE_PAUSE) == 0x59);
}

// Keys with no modifier, the release of Pause, a repeat and usages with no code.
static void test_keys(void)
{
    expect_keys(key(USAGE_A, 1, 0), 1, 0x1E, 0);
    expect_keys(key(USAGE_A, 0, 0), 1, 0x9E, 0);
    expect_keys(key(USAGE_RIGHT, 1, 0), 2, 0xE0, 0x4D);
    expect_keys(key(USAGE_RIGHT, 0, 0), 2, 0xE0, 0xCD);
    expect_keys(key(USAGE_KP_ENTER, 1, 0), 2, 0xE0, 0x1C);
    expect_keys(key(USAGE_LCTRL, 1, 0), 1, 0x1D, 0);
    expect_keys(key(USAGE_LSHIFT, 0, 0), 1, 0xAA, 0);
    expect_keys(key(USAGE_PAUSE, 1, 0), 1, 0x59, 0);
    expect_none(key(USAGE_PAUSE, 0, 0));
    expect_none(repeat(USAGE_A, 0));
    expect_none(key(USAGE_UNKNOWN, 1, 0));
    expect_none(key(USAGE_PAST_TABLE, 1, 0));
    expect_none(key(USAGE_PAST_TABLE, 0, 0));
}

// Return pressed with Shift is keypad Enter until it goes up.
static void test_keypad_enter(void)
{
    expect_keys(key(USAGE_RETURN, 1, 0), 1, 0x1C, 0);
    expect_keys(key(USAGE_RETURN, 0, 0), 1, 0x9C, 0);
    expect_keys(key(USAGE_RETURN, 1, PLAT_MOD_SHIFT), 2, 0xE0, 0x1C);
    expect_keys(key(USAGE_RETURN, 0, 0), 2, 0xE0, 0x9C);
    expect_keys(key(USAGE_RETURN, 0, 0), 1, 0x9C, 0);
    expect_keys(key(USAGE_RETURN, 0, PLAT_MOD_SHIFT), 1, 0x9C, 0);
}

// Ctrl and M, and Alt and either Enter.
static void test_chords(void)
{
    expect_kind(key(USAGE_M, 1, PLAT_MOD_CTRL), PLAT_INPUT_GRAB_TOGGLE, 0);
    expect_kind(key(USAGE_M, 1, PLAT_MOD_CTRL | PLAT_MOD_SHIFT), PLAT_INPUT_GRAB_TOGGLE, 0);
    expect_keys(key(USAGE_M, 1, 0), 1, 0x32, 0);
    expect_keys(key(USAGE_M, 0, PLAT_MOD_CTRL), 1, 0xB2, 0);
    expect_none(repeat(USAGE_M, PLAT_MOD_CTRL));

    push(key(USAGE_RETURN, 1, PLAT_MOD_ALT));
    struct plat_input_event out = next(PLAT_MOUSE_FREE);
    assert(out.kind == PLAT_INPUT_FULLSCREEN);
    assert(out.count == 3);
    assert(out.bytes[0] == 0xE0);
    assert(out.bytes[1] == 0xB8);
    assert(out.bytes[2] == 0xB8);
    expect_kind(key(USAGE_KP_ENTER, 1, PLAT_MOD_ALT), PLAT_INPUT_FULLSCREEN, 3);
    expect_keys(key(USAGE_RETURN, 0, PLAT_MOD_ALT), 1, 0x9C, 0);

    assert(clear_mods_calls == 0);
    plat_input_clear_mods();
    assert(clear_mods_calls == 1);
}

// The host's buttons 1, 3 and 2 are bits 0, 1 and 2; a release flips its bit.
static void test_buttons(void)
{
    expect_none(button(3, 1));
    assert(plat_mouse_buttons() == 2);
    expect_none(button(3, 0));
    assert(plat_mouse_buttons() == 0);
    expect_none(button(2, 1));
    assert(plat_mouse_buttons() == 4);
    expect_none(button(2, 0));
    assert(plat_mouse_buttons() == 0);

    expect_none(button(1, 1));
    assert(plat_mouse_buttons() == 1);
    expect_none(button(3, 1));
    expect_none(button(2, 1));
    assert(plat_mouse_buttons() == 7);
    expect_none(button(1, 0));
    assert(plat_mouse_buttons() == 6);
    expect_none(button(1, 0));
    assert(plat_mouse_buttons() == 7);
    expect_none(button(1, 0));
    expect_none(button(2, 0));
    expect_none(button(3, 0));
    assert(plat_mouse_buttons() == 0);

    expect_none(button(4, 1));
    expect_none(button(5, 1));
    expect_none(button(6, 1));
    expect_none(button(0, 1));
    assert(plat_mouse_buttons() == 0);
}

// The wheel sets bit 3 or 4 until the next read.
static void test_wheel(void)
{
    expect_none(moved(PLAT_HOST_MOUSE_WHEEL, 0, 1));
    assert(plat_mouse_buttons() == 8);
    assert(plat_mouse_buttons() == 0);
    expect_none(moved(PLAT_HOST_MOUSE_WHEEL, 0, -1));
    assert(plat_mouse_buttons() == 16);

    expect_none(moved(PLAT_HOST_MOUSE_WHEEL, 0, 1));
    expect_none(moved(PLAT_HOST_MOUSE_WHEEL, 0, -1));
    expect_none(button(1, 1));
    assert(plat_mouse_buttons() == 25);
    assert(plat_mouse_buttons() == 1);
    expect_none(moved(PLAT_HOST_MOUSE_WHEEL, 0, 0));
    assert(plat_mouse_buttons() == 1);
    expect_none(button(1, 0));
    assert(plat_mouse_buttons() == 0);
}

static void take_expect(i32 want_x, i32 want_y)
{
    i32 x = 99;
    i32 y = 99;

    plat_mouse_take(&x, &y);
    assert(x == want_x);
    assert(y == want_y);
}

static void motion(u8 kind, enum plat_mouse_mode mode, i32 x, i32 y)
{
    push(moved(kind, x, y));
    struct plat_input_event out = next(mode);
    assert(out.kind == PLAT_INPUT_NONE);
    assert(out.count == 0);
}

// A ball of (250, -250) after a held motion of (3, 3), in mode mode.
static void ball_after_held(enum plat_mouse_mode mode)
{
    motion(PLAT_HOST_MOUSE_MOTION, PLAT_MOUSE_GRABBED, 3, 3);
    motion(PLAT_HOST_JOY_BALL, mode, 250, -250);
}

// The motion count by mode, the ball, the take and the clear.
static void test_motion(void)
{
    motion(PLAT_HOST_MOUSE_MOTION, PLAT_MOUSE_GRABBED, 3, -2);
    motion(PLAT_HOST_MOUSE_MOTION, PLAT_MOUSE_GRABBED, 4, 5);
    take_expect(7, 3);
    take_expect(0, 0);

    motion(PLAT_HOST_MOUSE_MOTION, PLAT_MOUSE_GRABBED, 3, 3);
    motion(PLAT_HOST_MOUSE_MOTION, PLAT_MOUSE_NO_VIDEO, 9, 9);
    take_expect(3, 3);
    motion(PLAT_HOST_MOUSE_MOTION, PLAT_MOUSE_GRABBED, 3, 3);
    motion(PLAT_HOST_MOUSE_MOTION, PLAT_MOUSE_FREE, 9, 9);
    take_expect(0, 0);

    ball_after_held(PLAT_MOUSE_GRABBED);
    take_expect(2, -2);
    ball_after_held(PLAT_MOUSE_FREE);
    take_expect(2, -2);
    ball_after_held(PLAT_MOUSE_NO_VIDEO);
    take_expect(3, 3);
    motion(PLAT_HOST_JOY_BALL, PLAT_MOUSE_GRABBED, 100, -199);
    take_expect(1, -1);
    motion(PLAT_HOST_JOY_BALL, PLAT_MOUSE_GRABBED, 99, -99);
    take_expect(0, 0);

    expect_none(button(1, 1));
    motion(PLAT_HOST_MOUSE_MOTION, PLAT_MOUSE_GRABBED, 3, 3);
    plat_mouse_clear();
    take_expect(0, 0);
    assert(plat_mouse_buttons() == 1);
    expect_none(button(1, 0));
    assert(plat_mouse_buttons() == 0);
}

// Quit, another event, an empty queue and the drain.
static void test_other(void)
{
    expect_kind(moved(PLAT_HOST_QUIT, 0, 0), PLAT_INPUT_QUIT, 0);
    expect_none(moved(PLAT_HOST_OTHER, 0, 0));

    struct plat_input_event out;
    memset(&out, 0xAA, sizeof(out));
    assert(!plat_input_next(&out, PLAT_MOUSE_FREE));
    assert(out.kind == 0xAA);
    assert(out.count == 0xAA);

    for (i32 i = 0; i < QUEUE_MAX; i++) {
        push(key(USAGE_A, 1, 0));
    }
    plat_input_drain();
    assert(queue_head == QUEUE_MAX);
    queue_reset();
}

i32 main(i32 argc, char **argv)
{
    (void)argv;
    assert(argc == 1);
    test_table();
    test_keys();
    test_keypad_enter();
    test_chords();
    test_buttons();
    test_wheel();
    test_motion();
    test_other();
    puts("input: ok");
    return 0;
}
