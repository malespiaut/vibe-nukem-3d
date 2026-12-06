// SPDX-License-Identifier: GPL-2.0-or-later
// plat_host_sdl.c against SDL3: events the test pushes, and a virtual joystick. SDL_INIT_EVENTS
// and SDL_INIT_JOYSTICK only. Usage: test_input_sdl [no_stick]
// CMake gives BUILD_SDLJOYSTICK the name of the test's stick, or none with no_stick.
#include <string.h>

#include <SDL3/SDL.h>

#include <plat_input.h>
#include <plat_types.h>

enum {
    STICK_AXES = 2,
    STICK_BUTTONS = 3,
    STICK_HATS = 1,
};

enum key_dir { KEY_UP, KEY_DOWN };
enum key_repeat { NO_REPEAT, REPEAT };
enum stick_env { STICK_NAMED, STICK_NONE };

// The old scancodes[] of Engine/src/display.c by SDL's names: each key that had a code.
static const struct {
    SDL_Scancode scancode;
    u16 code;
} old_table[] = {
    {SDL_SCANCODE_ESCAPE, 0x01},
    {SDL_SCANCODE_1, 0x02},
    {SDL_SCANCODE_2, 0x03},
    {SDL_SCANCODE_3, 0x04},
    {SDL_SCANCODE_4, 0x05},
    {SDL_SCANCODE_5, 0x06},
    {SDL_SCANCODE_6, 0x07},
    {SDL_SCANCODE_7, 0x08},
    {SDL_SCANCODE_8, 0x09},
    {SDL_SCANCODE_9, 0x0A},
    {SDL_SCANCODE_0, 0x0B},
    {SDL_SCANCODE_MINUS, 0x0C},
    {SDL_SCANCODE_EQUALS, 0x0D},
    {SDL_SCANCODE_BACKSPACE, 0x0E},
    {SDL_SCANCODE_TAB, 0x0F},
    {SDL_SCANCODE_Q, 0x10},
    {SDL_SCANCODE_W, 0x11},
    {SDL_SCANCODE_E, 0x12},
    {SDL_SCANCODE_R, 0x13},
    {SDL_SCANCODE_T, 0x14},
    {SDL_SCANCODE_Y, 0x15},
    {SDL_SCANCODE_U, 0x16},
    {SDL_SCANCODE_I, 0x17},
    {SDL_SCANCODE_O, 0x18},
    {SDL_SCANCODE_P, 0x19},
    {SDL_SCANCODE_LEFTBRACKET, 0x1A},
    {SDL_SCANCODE_RIGHTBRACKET, 0x1B},
    {SDL_SCANCODE_RETURN, 0x1C},
    {SDL_SCANCODE_LCTRL, 0x1D},
    {SDL_SCANCODE_A, 0x1E},
    {SDL_SCANCODE_S, 0x1F},
    {SDL_SCANCODE_D, 0x20},
    {SDL_SCANCODE_F, 0x21},
    {SDL_SCANCODE_G, 0x22},
    {SDL_SCANCODE_H, 0x23},
    {SDL_SCANCODE_J, 0x24},
    {SDL_SCANCODE_K, 0x25},
    {SDL_SCANCODE_L, 0x26},
    {SDL_SCANCODE_SEMICOLON, 0x27},
    {SDL_SCANCODE_APOSTROPHE, 0x28},
    {SDL_SCANCODE_GRAVE, 0x29},
    {SDL_SCANCODE_LSHIFT, 0x2A},
    {SDL_SCANCODE_BACKSLASH, 0x2B},
    {SDL_SCANCODE_Z, 0x2C},
    {SDL_SCANCODE_X, 0x2D},
    {SDL_SCANCODE_C, 0x2E},
    {SDL_SCANCODE_V, 0x2F},
    {SDL_SCANCODE_B, 0x30},
    {SDL_SCANCODE_N, 0x31},
    {SDL_SCANCODE_M, 0x32},
    {SDL_SCANCODE_COMMA, 0x33},
    {SDL_SCANCODE_PERIOD, 0x34},
    {SDL_SCANCODE_SLASH, 0x35},
    {SDL_SCANCODE_RSHIFT, 0x36},
    {SDL_SCANCODE_KP_MULTIPLY, 0x37},
    {SDL_SCANCODE_LALT, 0x38},
    {SDL_SCANCODE_SPACE, 0x39},
    {SDL_SCANCODE_CAPSLOCK, 0x3A},
    {SDL_SCANCODE_F1, 0x3B},
    {SDL_SCANCODE_F2, 0x3C},
    {SDL_SCANCODE_F3, 0x3D},
    {SDL_SCANCODE_F4, 0x3E},
    {SDL_SCANCODE_F5, 0x3F},
    {SDL_SCANCODE_F6, 0x40},
    {SDL_SCANCODE_F7, 0x41},
    {SDL_SCANCODE_F8, 0x42},
    {SDL_SCANCODE_F9, 0x43},
    {SDL_SCANCODE_F10, 0x44},
    {SDL_SCANCODE_NUMLOCKCLEAR, 0x45},
    {SDL_SCANCODE_SCROLLLOCK, 0x46},
    {SDL_SCANCODE_KP_7, 0x47},
    {SDL_SCANCODE_KP_8, 0x48},
    {SDL_SCANCODE_KP_9, 0x49},
    {SDL_SCANCODE_KP_MINUS, 0x4A},
    {SDL_SCANCODE_KP_4, 0x4B},
    {SDL_SCANCODE_KP_5, 0x4C},
    {SDL_SCANCODE_KP_6, 0x4D},
    {SDL_SCANCODE_KP_PLUS, 0x4E},
    {SDL_SCANCODE_KP_1, 0x4F},
    {SDL_SCANCODE_KP_2, 0x50},
    {SDL_SCANCODE_KP_3, 0x51},
    {SDL_SCANCODE_KP_0, 0x52},
    {SDL_SCANCODE_KP_PERIOD, 0x53},
    {SDL_SCANCODE_F11, 0x57},
    {SDL_SCANCODE_F12, 0x58},
    {SDL_SCANCODE_PAUSE, 0x59},
    {SDL_SCANCODE_KP_ENTER, 0xE01C},
    {SDL_SCANCODE_RCTRL, 0xE01D},
    {SDL_SCANCODE_KP_DIVIDE, 0xE035},
    {SDL_SCANCODE_PRINTSCREEN, 0xE037},
    {SDL_SCANCODE_SYSREQ, 0xE037},
    {SDL_SCANCODE_RALT, 0xE038},
    {SDL_SCANCODE_HOME, 0xE047},
    {SDL_SCANCODE_UP, 0xE048},
    {SDL_SCANCODE_PAGEUP, 0xE049},
    {SDL_SCANCODE_LEFT, 0xE04B},
    {SDL_SCANCODE_RIGHT, 0xE04D},
    {SDL_SCANCODE_END, 0xE04F},
    {SDL_SCANCODE_DOWN, 0xE050},
    {SDL_SCANCODE_PAGEDOWN, 0xE051},
    {SDL_SCANCODE_INSERT, 0xE052},
    {SDL_SCANCODE_DELETE, 0xE053},
};

// SDL's scan codes are the usages plat_input_key_code takes.
static void test_table(void)
{
    assert(countof(old_table) == 102);
    for (i32 i = 0; i < countof(old_table); i++) {
        assert(plat_input_key_code((u16)old_table[i].scancode) == old_table[i].code);
    }

    i32 coded = 0;
    for (i32 scancode = 0; scancode < SDL_SCANCODE_COUNT; scancode++) {
        coded += plat_input_key_code((u16)scancode) != 0;
    }
    assert(SDL_SCANCODE_COUNT == 512);
    assert(coded == 102);
}

// Pushes one event and gives what plat_host_poll makes of it; nothing waits after it.
static struct plat_host_event host_of(SDL_Event event)
{
    struct plat_host_event out;
    struct plat_host_event none;

    memset(&out, 0xAA, sizeof(out));
    assert(SDL_PushEvent(&event));
    assert(plat_host_poll(&out));
    memset(&none, 0xAA, sizeof(none));
    assert(!plat_host_poll(&none));
    assert(none.kind == 0xAA);
    assert(none.x == (i32)0xAAAAAAAA);
    return out;
}

static SDL_Event key_event(SDL_Scancode scancode, enum key_dir dir, enum key_repeat repeat,
                           SDL_Keymod mod)
{
    SDL_Event event;

    memset(&event, 0, sizeof(event));
    event.type = dir == KEY_DOWN ? SDL_EVENT_KEY_DOWN : SDL_EVENT_KEY_UP;
    event.key.scancode = scancode;
    event.key.down = dir == KEY_DOWN;
    event.key.repeat = repeat == REPEAT;
    event.key.mod = mod;
    return event;
}

static u16 mods_of(SDL_Keymod mod)
{
    return host_of(key_event(SDL_SCANCODE_A, KEY_DOWN, NO_REPEAT, mod)).mods;
}

static void test_keys(void)
{
    SDL_Event a_down = key_event(SDL_SCANCODE_A, KEY_DOWN, NO_REPEAT, SDL_KMOD_NONE);
    struct plat_host_event host = host_of(a_down);
    assert(host.kind == 1);
    assert(host.down == 1);
    assert(host.repeat == 0);
    assert(host.usage == 4);
    assert(host.mods == 0);
    assert(host.x == 0);
    assert(host.y == 0);

    host = host_of(key_event(SDL_SCANCODE_KP_ENTER, KEY_UP, REPEAT,
                                            SDL_KMOD_LSHIFT | SDL_KMOD_RCTRL));
    assert(host.kind == 1);
    assert(host.down == 0);
    assert(host.repeat == 1);
    assert(host.usage == 88);
    assert(host.mods == 3);

    assert(mods_of(SDL_KMOD_RSHIFT) == 1);
    assert(mods_of(SDL_KMOD_LCTRL) == 2);
    assert(mods_of(SDL_KMOD_LALT) == 4);
    assert(mods_of(SDL_KMOD_RALT) == 4);
    assert(mods_of(SDL_KMOD_CAPS | SDL_KMOD_NUM) == 0);
}

static i32 wheel_of(f32 x, f32 y)
{
    SDL_Event event;

    memset(&event, 0, sizeof(event));
    event.type = SDL_EVENT_MOUSE_WHEEL;
    event.wheel.x = x;
    event.wheel.y = y;
    struct plat_host_event host = host_of(event);
    assert(host.kind == 4);
    return host.y;
}

static void test_mouse(void)
{
    SDL_Event event;

    memset(&event, 0, sizeof(event));
    event.type = SDL_EVENT_MOUSE_MOTION;
    event.motion.xrel = -2.9f;
    event.motion.yrel = 2.9f;
    struct plat_host_event host = host_of(event);
    assert(host.kind == 2);
    assert(host.x == -2);
    assert(host.y == 2);

    memset(&event, 0, sizeof(event));
    event.type = SDL_EVENT_MOUSE_BUTTON_DOWN;
    event.button.button = SDL_BUTTON_RIGHT;
    event.button.down = true;
    host = host_of(event);
    assert(host.kind == 3);
    assert(host.button == 3);
    assert(host.down == 1);

    memset(&event, 0, sizeof(event));
    event.type = SDL_EVENT_MOUSE_BUTTON_UP;
    event.button.button = SDL_BUTTON_X2;
    event.button.down = false;
    host = host_of(event);
    assert(host.kind == 3);
    assert(host.button == 5);
    assert(host.down == 0);

    assert(wheel_of(0.0f, 1.5f) == 1);
    assert(wheel_of(0.0f, -0.25f) == -1);
    assert(wheel_of(3.0f, 0.0f) == 0);
}

// An event that comes out as kind 0 with nothing set.
static void expect_other(SDL_Event event)
{
    struct plat_host_event host = host_of(event);
    assert(host.kind == 0);
    assert(host.down == 0);
    assert(host.x == 0);
    assert(host.y == 0);
}

static void test_other(void)
{
    SDL_Event event;

    memset(&event, 0, sizeof(event));
    event.type = SDL_EVENT_JOYSTICK_BALL_MOTION;
    event.jball.xrel = -300;
    event.jball.yrel = 7;
    struct plat_host_event host = host_of(event);
    assert(host.kind == 5);
    assert(host.x == -300);
    assert(host.y == 7);

    memset(&event, 0, sizeof(event));
    event.type = SDL_EVENT_JOYSTICK_BUTTON_DOWN;
    event.jbutton.down = true;
    expect_other(event);
    memset(&event, 0, sizeof(event));
    event.type = SDL_EVENT_WINDOW_SHOWN;
    expect_other(event);

    memset(&event, 0, sizeof(event));
    event.type = SDL_EVENT_QUIT;
    assert(host_of(event).kind == 6);

    SDL_SetModState(SDL_KMOD_LALT | SDL_KMOD_LSHIFT);
    assert(SDL_GetModState() != 0);
    plat_host_clear_mods();
    assert(SDL_GetModState() == 0);
}

// The test's stick: two axes, three buttons, one hat.
static SDL_Joystick *attach_stick(void)
{
    SDL_VirtualJoystickDesc desc;

    SDL_INIT_INTERFACE(&desc);
    desc.type = SDL_JOYSTICK_TYPE_UNKNOWN;
    desc.naxes = STICK_AXES;
    desc.nbuttons = STICK_BUTTONS;
    desc.nhats = STICK_HATS;
    desc.name = "plat test stick";
    SDL_JoystickID id = SDL_AttachVirtualJoystick(&desc);
    assert(id != 0);
    SDL_Joystick *stick = SDL_OpenJoystick(id);
    assert(stick != NULL);
    return stick;
}

// The stick plat_joystick_init opened, read through the four functions.
static void expect_open(SDL_Joystick *stick)
{
    assert(SDL_SetJoystickVirtualAxis(stick, 1, -1234));
    assert(SDL_SetJoystickVirtualButton(stick, 2, true));
    assert(SDL_SetJoystickVirtualHat(stick, 0, SDL_HAT_RIGHTUP));
    assert(plat_joystick_update() == 1);
    assert(plat_joystick_axis(0) == 0);
    assert(plat_joystick_axis(1) == -1234);
    assert(plat_joystick_button(0) == 0);
    assert(plat_joystick_button(2) == 1);
    assert(plat_joystick_hat(0) == SDL_HAT_RIGHTUP);

    assert(SDL_SetJoystickVirtualButton(stick, 2, false));
    assert(plat_joystick_update() == 1);
    assert(plat_joystick_button(2) == 0);
}

// No stick open: the values of the four functions whatever the stick does.
static void expect_closed(SDL_Joystick *stick)
{
    assert(SDL_SetJoystickVirtualAxis(stick, 1, 777));
    assert(SDL_SetJoystickVirtualButton(stick, 2, true));
    assert(plat_joystick_update() == 0);
    assert(plat_joystick_axis(1) == 0);
    assert(plat_joystick_button(2) == 0);
    assert(plat_joystick_hat(0) == -1);
}

static void test_stick(enum stick_env env)
{
    SDL_Joystick *stick = attach_stick();

    plat_joystick_init();
    if (env == STICK_NONE) {
        expect_closed(stick);
    } else {
        expect_open(stick);
        plat_joystick_deinit();
        expect_closed(stick);
    }
    plat_joystick_deinit();
    SDL_CloseJoystick(stick);
}

i32 main(i32 argc, char **argv)
{
    enum stick_env env = STICK_NAMED;

    if (argc == 2) {
        assert(strcmp(argv[1], "no_stick") == 0);
        env = STICK_NONE;
    } else {
        assert(argc == 1);
    }
    assert(SDL_Init(SDL_INIT_EVENTS | SDL_INIT_JOYSTICK));
    plat_input_drain(); // the events SDL queues itself for the devices it finds

    test_table();
    test_keys();
    test_mouse();
    test_other();
    test_stick(env);
    SDL_Quit();
    puts(env == STICK_NONE ? "input_sdl no_stick: ok" : "input_sdl: ok");
    return 0;
}
