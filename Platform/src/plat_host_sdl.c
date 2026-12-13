// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The host functions of plat_clock.h and plat_input.h, over SDL3.
#include <string.h>

#include <SDL3/SDL.h>

#include <plat_clock.h>
#include <plat_input.h>
#include <plat_types.h>

#define JOYSTICK_ENV "BUILD_SDLJOYSTICK"

static SDL_Joystick *joystick;

u64 plat_host_ns(void)
{
    return SDL_GetTicksNS();
}

void plat_host_wait_ns(u64 ns)
{
    SDL_DelayNS(ns);
}

static u16 mods_of(SDL_Keymod mod)
{
    u16 mods = 0;

    if (mod & SDL_KMOD_SHIFT) {
        mods |= PLAT_MOD_SHIFT;
    }
    if (mod & SDL_KMOD_CTRL) {
        mods |= PLAT_MOD_CTRL;
    }
    if (mod & SDL_KMOD_ALT) {
        mods |= PLAT_MOD_ALT;
    }
    return mods;
}

// 1, -1 or 0 for a scroll above, below or equal to 0.
static i32 wheel_sign(f32 y)
{
    if (y > 0) {
        return 1;
    }
    if (y < 0) {
        return -1;
    }
    return 0;
}

b32 plat_host_poll(struct plat_host_event *out)
{
    SDL_Event event;

    assert(out != NULL);
    if (!SDL_PollEvent(&event)) {
        return 0;
    }
    memset(out, 0, sizeof(*out));
    switch (event.type) {
    case SDL_EVENT_KEY_DOWN:
    case SDL_EVENT_KEY_UP:
        out->kind = PLAT_HOST_KEY;
        out->down = event.key.down;
        out->repeat = event.key.repeat;
        out->usage = (u16)event.key.scancode;
        out->mods = mods_of(event.key.mod);
        break;
    case SDL_EVENT_MOUSE_MOTION:
        out->kind = PLAT_HOST_MOUSE_MOTION;
        out->x = (i32)event.motion.xrel;
        out->y = (i32)event.motion.yrel;
        break;
    case SDL_EVENT_MOUSE_BUTTON_DOWN:
    case SDL_EVENT_MOUSE_BUTTON_UP:
        out->kind = PLAT_HOST_MOUSE_BUTTON;
        out->down = event.button.down;
        out->button = event.button.button;
        break;
    case SDL_EVENT_MOUSE_WHEEL:
        out->kind = PLAT_HOST_MOUSE_WHEEL;
        out->y = wheel_sign(event.wheel.y);
        break;
    case SDL_EVENT_JOYSTICK_BALL_MOTION:
        out->kind = PLAT_HOST_JOY_BALL;
        out->x = event.jball.xrel;
        out->y = event.jball.yrel;
        break;
    case SDL_EVENT_QUIT:
        out->kind = PLAT_HOST_QUIT;
        break;
    default:
        break;
    }
    return 1;
}

void plat_host_clear_mods(void)
{
    SDL_SetModState(SDL_KMOD_NONE);
}

// The index of the last stick named wanted, else 0. Prints each stick.
static i32 favored_stick(const SDL_JoystickID *sticks, i32 count, const char *wanted)
{
    i32 favored = 0;

    for (i32 i = 0; i < count; i++) {
        const char *name = SDL_GetJoystickNameForID(sticks[i]);
        if ((wanted != NULL) && (strcmp(wanted, name) == 0)) {
            favored = i;
        }
        printf("Stick #%d: [%s]\n", i, name);
    }
    return favored;
}

// Tries to open one of the sticks SDL lists, if it lists any, as _joystick_init of
// Engine/src/display.c did.
static void open_stick(const char *wanted)
{
    i32 count = 0;
    SDL_JoystickID *sticks = SDL_GetJoysticks(&count);

    printf("SDL sees %d joystick%s.\n", count, count == 1 ? "" : "s");
    if (count == 0) {
        SDL_free(sticks);
        return;
    }
    i32 favored = favored_stick(sticks, count, wanted);
    printf("Using Stick #%d.", favored);
    if ((wanted == NULL) && (count > 1)) {
        printf("Set " JOYSTICK_ENV " to one of the above names to change.\n");
    }
    joystick = SDL_OpenJoystick(sticks[favored]);
    SDL_free(sticks);
    if (joystick == NULL) {
        printf("Joystick #%d failed to init: %s\n", favored, SDL_GetError());
        return;
    }
    printf("Joystick initialized. %d axes, %d buttons, %d hats, %d balls.\n",
           SDL_GetNumJoystickAxes(joystick), SDL_GetNumJoystickButtons(joystick),
           SDL_GetNumJoystickHats(joystick), SDL_GetNumJoystickBalls(joystick));
}

void plat_joystick_init(void)
{
    const char *wanted = getenv(JOYSTICK_ENV);

    if (joystick != NULL) {
        printf("Joystick appears to be already initialized.\n");
        printf("...deinitializing for stick redetection...\n");
        plat_joystick_deinit();
    }
    if ((wanted != NULL) && (strcmp(wanted, "none") == 0)) {
        printf("Skipping joystick detection/initialization at user request\n");
        return;
    }
    printf("Initializing SDL joystick subsystem...");
    printf(" (export environment variable " JOYSTICK_ENV "=none to skip)\n");
    if (!SDL_Init(SDL_INIT_JOYSTICK)) {
        printf("SDL_Init(SDL_INIT_JOYSTICK) failed: [%s].\n", SDL_GetError());
        return;
    }
    open_stick(wanted);
}

void plat_joystick_deinit(void)
{
    if (joystick == NULL) {
        return;
    }
    printf("Closing joystick device...\n");
    SDL_CloseJoystick(joystick);
    printf("Joystick device closed. Deinitializing SDL subsystem...\n");
    SDL_QuitSubSystem(SDL_INIT_JOYSTICK);
    printf("SDL joystick subsystem deinitialized.\n");
    joystick = NULL;
}

b32 plat_joystick_update(void)
{
    if (joystick == NULL) {
        return 0;
    }
    SDL_UpdateJoysticks();
    return 1;
}

i32 plat_joystick_axis(i32 axis)
{
    if (joystick == NULL) {
        return 0;
    }
    return SDL_GetJoystickAxis(joystick, axis);
}

i32 plat_joystick_hat(i32 hat)
{
    if (joystick == NULL) {
        return -1;
    }
    return SDL_GetJoystickHat(joystick, hat);
}

b32 plat_joystick_button(i32 button)
{
    if (joystick == NULL) {
        return 0;
    }
    return SDL_GetJoystickButton(joystick, button) != 0;
}
