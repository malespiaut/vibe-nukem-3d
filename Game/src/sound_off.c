// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The functions of the audio library the game calls, each doing nothing: sound is off until
// M6-07 and M6-08 bring back the original library. The prototypes are those of the two
// headers.
#include "plat_types.h"

#include <audiolib/fx_man.h>
#include <audiolib/music.h>

// Start-up and shut-down succeed. FX_SetupSoundBlaster writes none of its outputs.
i32 FX_Init(i32 sound_card, i32 voices, i32 channels, i32 sample_bits, u32 mix_rate)
{
    (void)sound_card;
    (void)voices;
    (void)channels;
    (void)sample_bits;
    (void)mix_rate;
    return FX_Ok;
}

i32 FX_SetupSoundBlaster(fx_blaster_config blaster, i32 *max_voices, i32 *max_sample_bits,
                         i32 *max_channels)
{
    (void)blaster;
    (void)max_voices;
    (void)max_sample_bits;
    (void)max_channels;
    return FX_Ok;
}

i32 FX_Shutdown(void)
{
    return FX_Ok;
}

i32 FX_SetCallBack(void (*function)(i32))
{
    (void)function;
    return FX_Ok;
}

char *FX_ErrorString(i32 error_number)
{
    (void)error_number;
    return "";
}

// Settings are dropped.
void FX_SetVolume(i32 volume)
{
    (void)volume;
}

void FX_SetReverseStereo(i32 setting)
{
    (void)setting;
}

i32 FX_GetReverseStereo(void)
{
    return 0;
}

void FX_SetReverb(i32 reverb)
{
    (void)reverb;
}

void FX_SetReverbDelay(i32 delay)
{
    (void)delay;
}

// 1, as the library answers before it is started: G/actors.c reads it in movefx.
i32 FX_VoiceAvailable(i32 priority)
{
    (void)priority;
    return 1;
}

// A play function returns FX_Ok, which G/sounds.c takes as no voice.
i32 FX_PlayVOC3D(u8 *ptr, i32 pitch_offset, i32 angle, i32 distance, i32 priority,
                 u32 callback_value)
{
    (void)ptr;
    (void)pitch_offset;
    (void)angle;
    (void)distance;
    (void)priority;
    (void)callback_value;
    return FX_Ok;
}

i32 FX_PlayWAV3D(u8 *ptr, i32 pitch_offset, i32 angle, i32 distance, i32 priority,
                 u32 callback_value)
{
    (void)ptr;
    (void)pitch_offset;
    (void)angle;
    (void)distance;
    (void)priority;
    (void)callback_value;
    return FX_Ok;
}

i32 FX_PlayLoopedVOC(u8 *ptr, i32 loop_start, i32 loop_end, i32 pitch_offset, i32 volume,
                     i32 left, i32 right, i32 priority, u32 callback_value)
{
    (void)ptr;
    (void)loop_start;
    (void)loop_end;
    (void)pitch_offset;
    (void)volume;
    (void)left;
    (void)right;
    (void)priority;
    (void)callback_value;
    return FX_Ok;
}

i32 FX_PlayLoopedWAV(u8 *ptr, i32 loop_start, i32 loop_end, i32 pitch_offset, i32 volume,
                     i32 left, i32 right, i32 priority, u32 callback_value)
{
    (void)ptr;
    (void)loop_start;
    (void)loop_end;
    (void)pitch_offset;
    (void)volume;
    (void)left;
    (void)right;
    (void)priority;
    (void)callback_value;
    return FX_Ok;
}

// No voice plays, so there is none to move or stop.
i32 FX_Pan3D(i32 handle, i32 angle, i32 distance)
{
    (void)handle;
    (void)angle;
    (void)distance;
    return FX_Ok;
}

i32 FX_StopSound(i32 handle)
{
    (void)handle;
    return FX_Ok;
}

i32 FX_StopAllSounds(void)
{
    return FX_Ok;
}

// Music: start-up, shut-down and stop succeed; the rest is dropped.
i32 MUSIC_Init(i32 sound_card, i32 address)
{
    (void)sound_card;
    (void)address;
    return MUSIC_Ok;
}

i32 MUSIC_Shutdown(void)
{
    return MUSIC_Ok;
}

i32 MUSIC_StopSong(void)
{
    return MUSIC_Ok;
}

void MUSIC_SetVolume(i32 volume)
{
    (void)volume;
}

void MUSIC_Continue(void)
{
}

void MUSIC_Pause(void)
{
}

void MUSIC_RegisterTimbreBank(u8 *timbres)
{
    (void)timbres;
}

void PlayMusic(char *filename)
{
    (void)filename;
}
