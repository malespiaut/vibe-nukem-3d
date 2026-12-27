// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The host functions of plat_clock.h, plat_input.h, plat_path.h and plat_video.h, over SDL3.
#include <string.h>

#include <SDL3/SDL.h>

#include <plat_clock.h>
#include <plat_input.h>
#include <plat_path.h>
#include <plat_types.h>
#include <plat_video.h>

#define JOYSTICK_ENV "BUILD_SDLJOYSTICK"

static SDL_Joystick *joystick;

// The window and its renderer, the 8-bit surface the engine draws on, its palette, and a texture
// that shows the surface through that palette, scaled to the window.
static SDL_Window *window;
static SDL_Renderer *renderer;
static SDL_Surface *surface;
static SDL_Palette *palette;
static SDL_Texture *texture;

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

struct plat_ok plat_host_video_init(void)
{
    struct plat_ok result = {0};

    result.ok = SDL_Init(SDL_INIT_VIDEO);
    return result;
}

void plat_host_video_quit(void)
{
    SDL_QuitSubSystem(SDL_INIT_VIDEO);
}

void plat_host_video_exit(void)
{
    SDL_Quit();
}

// The objects of plat_host_video_open; what was made stays when a later call fails.
static b32 create_video(const char *title, enum plat_screen screen, i32 w, i32 h, i32 screen_w,
                        i32 screen_h)
{
    SDL_WindowFlags flags = 0;
    b32 ok = 0;

    if (screen == PLAT_FULLSCREEN) {
        flags = SDL_WINDOW_FULLSCREEN;
    }
    if (!SDL_CreateWindowAndRenderer(title, screen_w, screen_h, flags, &window, &renderer)) {
        return 0;
    }
    surface = SDL_CreateSurface(w, h, SDL_PIXELFORMAT_INDEX8);
    if (surface == NULL) {
        return 0;
    }
    palette = SDL_CreateSurfacePalette(surface);
    texture = SDL_CreateTexture(renderer, SDL_PIXELFORMAT_INDEX8, SDL_TEXTUREACCESS_STREAMING,
                                w, h);
    ok = (palette != NULL) && (texture != NULL);
    ok = ok && SDL_SetTexturePalette(texture, palette);
    ok = ok && SDL_SetTextureScaleMode(texture, SDL_SCALEMODE_NEAREST);
    ok = ok && SDL_SetRenderLogicalPresentation(renderer, screen_w, screen_h,
                                                SDL_LOGICAL_PRESENTATION_LETTERBOX);
    return ok;
}

u8 *plat_host_video_open(const char *title, enum plat_screen screen, i32 w, i32 h,
                         i32 screen_w, i32 screen_h)
{
    assert(title != NULL);
    assert(window == NULL);
    SDL_ClearError();
    if (!create_video(title, screen, w, h, screen_w, screen_h)) {
        return NULL;
    }
    return surface->pixels;
}

void plat_host_video_close(void)
{
    SDL_DestroyTexture(texture);
    SDL_DestroySurface(surface);
    SDL_DestroyRenderer(renderer);
    SDL_DestroyWindow(window);
    texture = NULL;
    palette = NULL;
    surface = NULL;
    renderer = NULL;
    window = NULL;
}

struct plat_ok plat_host_video_palette(const u8 *rgba)
{
    struct plat_ok result = {0};
    SDL_Color colours[PLAT_PALETTE_ENTRIES];

    assert(rgba != NULL);
    memset(colours, 0, sizeof(colours));
    if (palette == NULL) {
        return result;
    }
    for (i32 i = 0; i < PLAT_PALETTE_ENTRIES; i++) {
        colours[i].r = rgba[4 * i];
        colours[i].g = rgba[4 * i + 1];
        colours[i].b = rgba[4 * i + 2];
        colours[i].a = rgba[4 * i + 3];
    }
    result.ok = SDL_SetPaletteColors(palette, colours, 0, PLAT_PALETTE_ENTRIES);
    return result;
}

void plat_host_video_show(void)
{
    assert(surface != NULL);
    SDL_UpdateTexture(texture, NULL, surface->pixels, surface->pitch);
    SDL_RenderClear(renderer);
    SDL_RenderTexture(renderer, texture, NULL, NULL);
    SDL_RenderPresent(renderer);
}

struct plat_ok plat_host_video_capture(const char *path)
{
    struct plat_ok result = {0};

    result.ok = SDL_SaveBMP(surface, path);
    return result;
}

struct plat_ok plat_host_video_icon(const u8 *bmp, usize size)
{
    struct plat_ok result = {0};
    SDL_Surface *image = NULL;

    image = SDL_LoadBMP_IO(SDL_IOFromConstMem(bmp, size), true);
    if (image == NULL) {
        return result;
    }
    SDL_SetSurfaceColorKey(image, true, 0); // index 0 of the image is transparent
    SDL_SetWindowIcon(window, image);
    SDL_DestroySurface(image);
    result.ok = 1;
    return result;
}

b32 plat_host_video_grabbed(void)
{
    return SDL_GetWindowRelativeMouseMode(window);
}

void plat_host_video_grab(enum plat_grab mode)
{
    SDL_SetWindowRelativeMouseMode(window, mode == PLAT_GRAB_ON);
}

const char *plat_host_video_driver(void)
{
    return SDL_GetCurrentVideoDriver();
}

const char *plat_host_video_error(void)
{
    return SDL_GetError();
}

struct plat_path_dir plat_path_program_dir(void)
{
    struct plat_path_dir result = {0};

    // SDL keeps the text and needs no SDL_Init for it.
    result.dir = SDL_GetBasePath();
    result.ok = result.dir != NULL;
    return result;
}
