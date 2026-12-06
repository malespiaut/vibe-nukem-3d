// SPDX-License-Identifier: GPL-2.0-or-later
// Game/src/sound_off.c: the result of each function that has one, and the outputs of
// FX_SetupSoundBlaster left as they were.
#include <string.h>

#include <audiolib/fx_man.h>
#include <audiolib/music.h>

// Last: the game headers music.h includes bring in <assert.h>, whose assert this one replaces.
#include "plat_types.h"

// Values no function returns, so that a write shows.
enum { UNSET = 0x5a5a };

// The functions that return FX_Ok.
static void check_fx_ok(void)
{
    u8 sample[4] = {0};
    fx_blaster_config blaster = {0};
    i32 voices = UNSET;
    i32 bits = UNSET;
    i32 channels = UNSET;

    assert(FX_Init(0, 8, 2, 16, 11025) == FX_Ok);
    assert(FX_SetupSoundBlaster(blaster, &voices, &bits, &channels) == FX_Ok);
    assert(voices == UNSET);
    assert(bits == UNSET);
    assert(channels == UNSET);
    assert(FX_Shutdown() == FX_Ok);
    assert(FX_SetCallBack(NULL) == FX_Ok);
    assert(FX_StopSound(1) == FX_Ok);
    assert(FX_StopAllSounds() == FX_Ok);
    assert(FX_Pan3D(1, 0, 0) == FX_Ok);
    assert(FX_PlayVOC3D(sample, 0, 0, 0, 0, 1) == FX_Ok);
    assert(FX_PlayWAV3D(sample, 0, 0, 0, 0, 1) == FX_Ok);
    assert(FX_PlayLoopedVOC(sample, 0, 1, 0, 255, 255, 255, 0, 1) == FX_Ok);
    assert(FX_PlayLoopedWAV(sample, 0, 1, 0, 255, 255, 255, 0, 1) == FX_Ok);
}

// The other results of the table of M2-09.
static void check_others(void)
{
    assert(FX_VoiceAvailable(0) == 1);
    assert(FX_GetReverseStereo() == 0);
    assert(strcmp(FX_ErrorString(FX_Error), "") == 0);
    assert(MUSIC_Init(0, 0) == MUSIC_Ok);
    assert(MUSIC_Shutdown() == MUSIC_Ok);
    assert(MUSIC_StopSong() == MUSIC_Ok);
}

// funct.h, which music.h includes, declares main with its two parameters.
i32 main(i32 argc, char **argv)
{
    (void)argc;
    (void)argv;
    check_fx_ok();
    check_others();
    return 0;
}
