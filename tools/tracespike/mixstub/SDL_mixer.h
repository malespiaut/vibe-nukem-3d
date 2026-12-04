/* Stub of SDL_mixer 1.2 for the headless trace build: no sound at all. */
#ifndef MIXSTUB_H
#define MIXSTUB_H
#include "SDL.h"
typedef struct Mix_Chunk { int allocated; Uint8 *abuf; Uint32 alen; Uint8 volume; } Mix_Chunk;
typedef struct Mix_Music Mix_Music;
#define MIX_DEFAULT_FORMAT AUDIO_S16SYS
#define MIX_MAX_VOLUME 128
#define MIX_CHANNEL_POST -2
static inline int Mix_OpenAudio(int f, Uint16 fmt, int ch, int sz) { (void)f; (void)fmt; (void)ch; (void)sz; return -1; }
static inline void Mix_CloseAudio(void) {}
static inline void Mix_FreeChunk(Mix_Chunk *c) { (void)c; }
static inline const char *Mix_GetError(void) { return "mixstub: no sound"; }
static inline int Mix_HaltChannel(int c) { (void)c; return 0; }
static inline int Mix_HaltMusic(void) { return 0; }
static inline Mix_Music *Mix_LoadMUS_RW(SDL_RWops *rw) { (void)rw; return 0; }
static inline int Mix_PausedMusic(void) { return 0; }
static inline void Mix_PauseMusic(void) {}
static inline int Mix_PlayChannel(int c, Mix_Chunk *k, int l) { (void)c; (void)k; (void)l; return -1; }
static inline int Mix_PlayingMusic(void) { return 0; }
static inline int Mix_PlayMusic(Mix_Music *m, int l) { (void)m; (void)l; return -1; }
static inline Mix_Chunk *Mix_QuickLoad_RAW(Uint8 *m, Uint32 l) { (void)m; (void)l; return 0; }
typedef void (*Mix_EffectFunc_t)(int, void *, int, void *);
typedef void (*Mix_EffectDone_t)(int, void *);
static inline int Mix_RegisterEffect(int c, Mix_EffectFunc_t f, Mix_EffectDone_t d, void *a) { (void)c; (void)f; (void)d; (void)a; return 0; }
static inline void Mix_ResumeMusic(void) {}
static inline void Mix_SetPostMix(void (*f)(void *, Uint8 *, int), void *a) { (void)f; (void)a; }
static inline int Mix_VolumeMusic(int v) { (void)v; return 0; }
#endif
