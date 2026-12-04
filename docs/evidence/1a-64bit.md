# 64-bit cleanliness audit, Chocolate Duke3D (tree <repo>, HEAD e1143cf)

Read-only. Nothing built in-tree. Raw logs and scripts: scratch/work-a2/
Paths are relative to the repo root. "Built set" = files in the Makefile.am SOURCES lists (built.txt in work-a2).
Nothing was run at runtime (no binary built), so every "crashes" below is by inspection and marked as such.
Machine: gcc 16.2.1, clang 23.1.5, x86_64 Linux, French locale (logs re-run with LC_ALL=C).

## 0. Headline

* The tree does NOT compile as-is with a current GCC. Engine/src/engine.c gives 130 errors (-Wint-conversion, 129 + 1 incompatible-pointer-types) and Game/src/audiolib/multivoc.c gives 13 errors (-Wincompatible-pointer-types). GCC 14+ made both hard errors. With `-Wno-error=int-conversion -Wno-error=incompatible-pointer-types` (or -fpermissive, or -std=gnu89 on engine.c) every built file passes -fsyntax-only (rc=0 for all 40 built files). configure.ac does not pass those flags, only -Wno-pointer-to-int-cast / -Wno-int-to-pointer-cast, which are different classes.
* The tree is a half-finished 64-bit port. Two opposite mechanisms coexist: (a) the CON/savegame code stores pointers as truncated int32 and works only if the targets sit below 2 GB (non-PIE link, static data); (b) the renderer (draw.c/draw.h) was widened to intptr_t/uint8_t*, but engine.c still truncates pointers to int32 in about 30 places, including heap and framebuffer pointers that can never be below 4 GB.
* No README or build file claims 64-bit support. Only git log does (section 8).

## 1. Pointer/integer conversions

### 1.1 CON bytecode: script[], insptr, actorscrptr, g_t, labelcode  (mechanism: TRUNCATION to int32, no widening, no indexing)
Declarations: Game/src/global.c:158-159, Game/src/duke3d.h:550,553: `int32_t script[MAXSCRIPTSIZE], *scriptptr,*insptr,*labelcode; int32_t *actorscrptr[MAXTILES],*parsing_actor`. Original (duke3d-2003 GLOBAL.C:112) was `long script[]`; long was 32-bit so the slots were pointer-sized. Here the slots are still 4 bytes, the pointers are 8.
Pointers stored into 32-bit slots (explicit casts, -Wpointer-to-int-cast):
* Game/src/gamedef.c:486, 631, 789, 843 `labelcode[labelcnt] = (int32_t) scriptptr`
* gamedef.c:1020, 1101 `*tempscrptr = (int32_t) scriptptr` (if/else/while jump targets)
* gamedef.c:1588 `*script = (int32_t) scriptptr` (script[0] = end of script)
Pointers read back from 32-bit slots (-Wint-to-pointer-cast; sign-extends if bit 31 set):
* gamedef.c:1769, 1901 `moveptr = (int32_t *)g_t[1]`; 2040, 2227, 2582 `insptr = (int32_t *) *(insptr+1)`; 2190-2192 `*(int32_t *)(g_t[5]...)`; 3156, 3160, 3162 `*(int32_t*)(g_t[4]+N)`; game.c:5905, 5953 `*(int32_t *)(t4+8)`, `*(int32_t *)t4` with `int32_t t4` (game.c:5406, 5594: t4 = T5).
g_t itself is `static int32_t *g_t` (gamedef.c:40, set at 3136 to `&hittype[g_i].temp_data[0]`): g_t[1], g_t[4], g_t[5] hold script addresses (g_t[5] = *insptr at gamedef.c:2189; also T2/T5/T6 are used the same way in game.c).
actorscrptr[] and parsing_actor are real 8-byte pointers (gamedef.c:873-877 etc.), so they are fine in memory; the problem is only their savegame I/O (section 2).
Does it work on x86_64? Only by accident: (int32_t)ptr is lossless iff the address is below 2 GB (above 2 GB it also sign-extends wrongly on the way back). script[] is a .bss array, so it holds for a non-PIE x86_64 link (base 0x400000) and fails for any PIE link (default on current distros: 0x55.. / 0x7f.. addresses). Build files: no -no-pie, no -static (configure.ac:33-34, Makefile.am). Not verified at runtime.
Observable vs DOS: CON programs cannot read these slots as values (they only see ints through parse()), so no script-visible change. Game C code observes them through the FIX_00093 heuristic `if(t4>10000)` (game.c:5894ff) which separates "address" from "timer" in T5: still true for low non-PIE addresses, false for negative truncated values.
Mis-detection risk shared with DOS: saveplayer decides "is a pointer" by value range only (menues.c:620-621), so a CON constant in [&script[0], &script[MAXSCRIPTSIZE]) is rewritten (DOS bug too, but the range moves with the load address).

### 1.2 Other stores of pointers in int slots
* Game/src/actors.c:6489, 6491: `l = (int32_t)&sc->ceilingz / &sc->floorz`, then 6495-6505 `*(int32_t*)l`. sector[] is static, so same "works below 2 GB only" condition. Same code in DOS with 32-bit pointers.
* Engine/src/unix_compat.h:28 (and macos_compat.h:28, dukewin.h:57): `#define FP_OFF(x) ((int32_t)(x))` ("Horrible horrible macro" comment). win32_compat.h:55 uses `(long)`, which is 32-bit on LLP64 Windows, so Windows truncates as well. Uses in built code (all truncate, crash for heap pointers):
  engine.c:1865 (j = FP_OFF(palookup[globalpal])), 3061, 3107, 3108, 3537-3538 `clearbufbyte((void*)FP_OFF(colhere)...)`, 4776 (asm3), 8220, 8221, 8232 (makepalookup remap tables, heap), 8940 (asm3).
* Engine/src/engine.c:693 `asm3 = (int32_t)globalpalwritten + ...` (slowhline), 1914 `slopevlin(..., (int32_t)nptr2, ...)`. asm3 is `intptr_t` (engine.c:194) but draw.c:40 declares `extern uint8_t *asm3` (type mismatch across TUs, benign on LP64 only because sizes match).
* Engine/src/engine.c:3050 `int32_t palookupoffs` receives a pointer (3061), then goes to tvlineasm1(..., pointer arg) (3075); 4111/4116/4120 setuprhlineasm4/setuprmhlineasm4 4th arg = palookupoffs pointer into an int32_t parameter; 4150-4251 rhlineasm4/rmhlineasm4 arg 6 `ylookup[y1]+x+frameplace` (a framebuffer pointer) into `int32_t dest`; 4154 etc. arg 2; 4260/4262 setupspritevline/msetupspritevline arg 1 palookupoffs into int32_t; 3110 setuptvlineasm2 args 2,3; 1867 setupslopevlin; 8363, 8373, 9005 `p = ylookup[y]+x+frameplace` into `int32_t p` (8364 passes it on to hlineasm4(uint8_t* dest)).
  draw.c bodies then dereference the truncated values: draw.c:129, 132, 185, 186 (`((uint8_t*)i3)[...]`, `((uint8_t*)rmach6b)[...]` with int32/uint32 variables), 331, 342, 353, 354, 532, 592, 900, 901, 903; draw.c:431, 469 `(uint32_t)dest` comparisons; draw.c:856 `(float)(int32_t)asm3`.
  Net effect by inspection: rhlineasm4/rmhlineasm4 (floor-aligned sprites), tvlineasm1/2 (translucent masked walls and sprites), slopevlin float path, mhline/thline/hlineasm4 callers at 8364-8378 (floor/ceiling span drawers in the drawalls/ceiling path) all use int-sized pointers and cannot work on a framebuffer above 4 GB. `commit 2744754` fixed only some sprite cases.
  Which of them break depends on whether SDL surface pixels (mmap, >4 GB) and kkmalloc'd palookup (brk heap, <4 GB only in non-PIE with small heap) are above 4 GB. Not verified at runtime.
* engine.c:1320, 1503, 3071, 3073, 3120-3131, 4028, 9123 assign pointers into `intptr_t`: lossless (this is the widened style) but is the compile error source.
* Engine/src/display.c:1535-1536 `blocksize = ((uint32_t)surface_end) - ((uint32_t)pixels + offset)`: truncated pointers, difference is right modulo 2^32, so harmless unless the surface is over 4 GB (cosmetic).

### 1.3 Cache system (Engine/src/cache.c, cache.h)
Widened properly: `allocache(uint8_t **newhandle, int32_t newbytes, uint8_t *newlockptr)` (cache.h:21), `cactype {uint8_t **hand; int32_t leng; uint8_t *lock}` (cache.c:62-66), `cachestart` is `uint8_t*`, initcache called with `pic` pointer (tiles.c:276). `lockbyte` pointers are real pointers. sizeof(cactype)=24 now (12 in DOS); all copies use sizeof.
Leftovers:
* cache.c:175 `suckcache(int32_t*)`: compares `(int32_t)(*cac[i].hand) == (int32_t)suckptr` (truncated compare; false equals possible). Only caller display.c:254 (screenalloctype==1). Callers pass `(int32_t*)screen`. Also `*cac[i].hand` is dereferenced for free blocks whose hand is NULL (same as Ken's original CACHE1D.C:138ff).
* cache.c:159,163 `copybuf(&cac[i+1],&cac[i],(cacnum-i)*sizeof(cactype))`: copybuf counts dwords, so it copies 4x the intended bytes; identical to Ken's CACHE1D.C:154,159 (pre-existing, with 12-byte cactype it was 4x as well).
* cache.c:100, 222 printf of pointers as `0x%x`/`(int8_t)*hand` (cosmetic, error path).
* engine.c:8210 `allocache((int32_t *)&palookup[palnum],...)` incompatible pointer type (compile error), the cast is only a type lie, handle is 8 bytes: works.
* filesystem.c:580-583, 618-622, 661-665: `allocache((uint8_t**)&lzwbuf2,...)`, fine.
* waloff[]: tiles.h:31 `uint8_t* waloff[MAXTILES]` declared, no users (not checked beyond grep). Tile pointers are `tiles[].data` (`uint8_t*`, tiles.h tile_t) and `tiles[].lock` is a uint8_t, fine.
* The savegame preview tile uses allocache handles too (menues.c:211, 323): fine.

### 1.4 animateptr[], curipos[], RTS, audio
* animateptr: `int32_t *animateptr[MAXANIMATES]` (global.c:86, duke3d.h:596), real 8-byte pointers into sector[] fields (sector.c:296, 308 compare with `&sector[i].ceilingz`). Fine in memory. Savegame I/O broken (section 2). curipos[] same: real pointers, never saved (rebuilt by setinterpolation at menues.c:531), fine.
* RTS: `static uint8_t **lumpcache` sized `numlumps*sizeof(*lumpcache)` (rts.c:35, 136-138), allocache handle OK. lumpinfo_t `{char name[8]; int32 handle,position,size}` no pointers. RTS on-disk structs filelump_t/wadinfo_t are int32+char[8]: 16/12 bytes with natural alignment, no pragma needed; read with SafeRead directly (rts.c:80, 90).
* audiolib: sample cache `SAMPLE.ptr` is `uint8_t*` (duke3d.h:359) via allocache (sounds.c:287, premap.c:253), fine; voices are addressed by int handle. `callbackval`: `unsigned long` in multivoc.c/h (e.g. multivoc.h:93-112, multivoc.c:1068, 2075...) and `uint32_t` in fx_man.c:631-829, the callback pointer typed `void(*)(unsigned long)` in multivoc.c:133 but `void(*)(int32_t)` in fx_man.h/sounds.c:605. The value is a sound index (sounds.c:505), so widening to 8 bytes loses nothing; the mismatched function-pointer types are an ABI-level UB that works on x86_64/arm64 (arg in a register).
  Real defects:
  - Game/src/audiolib/nodpmi.c:150-165: `DPMI_GetDOSMemory(void **ptr, int *descriptor, ...)` stores `*descriptor = (int)*ptr` (pointer in an int); `DPMI_FreeDOSMemory(int descriptor)` does `free((void*)descriptor)`. Callers multivoc.c:2973 (init), 3067 and 3255 (shutdown / error path): free() of a truncated pointer, will abort/crash on MV_Shutdown if heap pointer is above 4 GB or sign-extends (by inspection).
  - multivoc.c:831 `voice->DemandFeed(&voice->sound, &voice->BlockLength)`: BlockLength is `unsigned long` (8 bytes) but the callback type (multivoc.h:91, dummy_audiolib.c:70) takes `uint32_t *length`: a callee writing 4 bytes leaves the upper half stale. Compile error under GCC 14+. Only reachable from FX_StartDemandFeedPlayback, which the game does not call (grep): dead path.
  - multivoc.c:597 `blocklength = (*(unsigned long*)(ptr+1)) & 0x00ffffff` over-reads 4 bytes past a 4-byte header (masked, value right, tail over-read); multivoc.c:718 `samplespeed = *(unsigned long *)ptr` reads 8 bytes where the VOC block-9 field is 4 bytes: **upper 4 bytes come from the next fields (BitsPerSample/Channels/Format) and are not masked**, so samplespeed is wrong for VOC "new sound data" (type 9) blocks (real 64-bit bug, only for type-9 VOCs, which the stock Duke GRP does not use; not checked).
  - multivoc.c:769-779 `(unsigned long)voice->LoopEnd`: pointer/offset aliasing through LoopStart/LoopEnd char* fields (pointer as offset, works).
  - clang -Wshorten-64-to-32: multivoc.c has 18 hits (unsigned long -> unsigned int in 385, 408, 760, 771, 970, 1076, 1123, ...), mostly harmless narrowing of sizes/rates.

## 2. Savegames and demos

### 2.1 Savegame (Game/src/menues.c saveplayer ~L555-745, loadplayer L219-470; compression in Engine/src/filesystem.c kdfread L572, dfread L616, dfwrite L654)
Format: LZW + per-record delta compression with record size `dasizeof` (filesystem.c:572-612), so *any* struct size change shifts the delta stream, not just the layout.
Pointer fixups (all via `(int32_t)` casts of 8-byte pointers):
* script[]: menues.c:362-368 (load) and 614-633 (save): fixups subtract/add `(int32_t)&script[0]`; script is int32 so file layout equals DOS (4-byte slots). Correct if script[] is low-memory (section 1.1).
* actorscrptr[]: save menues.c:636-646 `dfwrite(&actorscrptr[0],4,MAXTILES,fil)`; load 372-378 `kdfread(&actorscrptr[0],4,MAXTILES,fil)`. **Bug**: array of 8-byte pointers written/read as 4-byte records. Save writes the first 36864 bytes of the 73728-byte array (the first half of the entries, each as lo/hi dword pairs); load fills the same first half with packed records and then treats each 8-byte slot as a pointer. After a load, actorscrptr[] for tiles >= MAXTILES/2 are untouched stale, and the low half is garbage. Not "fixed" by commit caf9454 (that only touched lzw buffers, filesystem.c).
* animateptr[]: save 730-732, load 398-399: same `4,MAXANIMATES` on an 8-byte-element array, same corruption (animateptr is `int32_t *`, duke3d.h:596). animatecnt-1 loop reads 8-byte slots containing two packed offsets.
* hittype[] T2/T5/T6: menues.c:650-690 (save) and 380-390 (load), fixups use `(int32_t)&script[0]`, hittype.temp_data is int32 (72-byte struct both builds), file layout matches DOS.
* ps[] (struct player_struct, duke3d.h:~395-480) contains `uint8_t *palette` (duke3d.h:494; also in DOS `char *palette`, GLOBAL DUKE3D.H:369) and is written raw: `dfwrite(ps,sizeof(ps),1,fil)` (save) / `kdfread(ps,sizeof(ps),1,fil)` (load, menues.c:344). Measured with gcc: sizeof(player_struct) is 944 on x86_64 vs 932 with -m32 for this very tree (offset of palette 904 vs 900), so a 32-bit build of this tree and a 64-bit one write incompatible savegames. The loaded palette pointer is stale (ASLR) but setpal() reassigns it for the local player (player.c:34-46, called at menues.c:461), other players' palette stays stale (read at game.c:2897 via screenpeek; not checked whether reachable).
* SAMPLE (duke3d.h:358-362) has a pointer but is not saved. `tiles[MAXTILES-3]` preview is regenerated.
* Savegame also writes `bv` as int32_t (DOS: long, same width) and `BYTEVERSION` here is 119 (global.c:68) vs 117 for 1.5 / 116 / 27 in the 2003 source (DUKE3D.H:55-57), `loadplayer` rejects any other value with FTA(114) (menues.c:260-268).
Would a DOS savegame load? No, for independent reasons: (1) version byte 117 != 119, rejected at menues.c:260; (2) even if forced, player_struct differs from the DOS one (here interface_toggle_flag is uint32_t instead of short, plus new fields auto_aim, weaponautoswitch, fakeplayer, and aim_mode shuffle; duke3d.h vs DUKE3D.H:326-375) so sizeof(ps) differs and the delta stream desyncs; (3) player_struct also embeds a pointer. Also user-visible fields are not written by DOS saves. Not checked: ud/other fields order beyond ps.
A 32-bit-built save from the same tree loads in the 64-bit build? No (ps size 932 vs 944).

### 2.2 Demos (Game/src/game.c opendemoread ~L8590-8700, opendemowrite L8706-8760, record L8762-8775, closedemowrite L8777-8793, playback L8860-8905)
* No pointers written. Records are `input` (duke3d.h:340-346) under `#pragma pack(push)/pack(1)`: `int8_t avel,horz; short fvel,svel; uint32_t bits` = 10 bytes = same as DOS (DUKE3D.H:248-253 `signed char, short, unsigned long` = 10 bytes with Watcom pack). Demo body via dfwrite/kdfread (record size sizeof(input)*multimode), so it matches DOS.
* Header: reccnt int32_t (game.c:8615 matches DOS sizeof(long)), ver byte, then for ver==BYTEVERSION (119) a new CRC block `groupefil_crc32` (8680-8645), `wchoice` per player (8694). Older versions 116/117/118 (1.5) and 27/28/29 (1.3) are accepted (8618-8640) and skip the new blocks, so DOS-recorded retail demos (v117) pass the version gate. Fields are read with single-byte `kread(..., sizeof(uint8_t))` into int32 members (8667-8671, 8690): little-endian only, relies on the upper bytes being zero (identical to DOS).
* closedemowrite writes reccnt with `sizeof(int32_t)` at offset 0 (game.c:8788). `fseek(frecfilep,SEEK_SET,0L)` arguments are swapped (offset=SEEK_SET=0, whence=0L=SEEK_SET) which works by luck.
* So a DOS demo loads here, but whether it stays in sync depends on simulation determinism (sections 3 and 5): not verified at runtime. Git log: de2d608 (j>4 billion index in the built-in demo) shows the demo path read garbage on 64-bit until patched.

## 3. Platform-width types
* types.h (Game/src/types.h:44-50): int32 = int, uint32 = unsigned int, `typedef int64_t float128`, `#define boolean uint8_t`. Fixed-width everywhere in game structs: the `long` sweep was done in Game/ and most of Engine/ (the headers use int32_t).
* Remaining `long`/`unsigned long` in built files (not exhaustive, all from grep -w long):
  - Engine/src/mmulti.c: 43, 51, 58-65, 96, 102, 137-160, 226-306, 335-361, 383, 477, 511, 525, 548, 887-888, 947, 1077 (`long` counters, `crctable[256]` (L51), `gcomtype.longcalladdress` L84, `extern long totalclock` L58 vs Game's `int32_t totalclock` mismatch: on LP64 mmulti reads 8 bytes of a 4-byte variable, mmulti.c:58 real bug if totalclock is used there; not checked usage). The wire struct gcomtype (mmulti.c:75-85) is local (not sent raw), packet bytes are `char buffer[]`.
  - Engine/src/mmulti_stable.h:6-17, mmulti_unstable.h:6-17: `long` in prototypes (headers only, not built: mmulti_stable.cpp is not in Makefile.am).
  - Game/src/audiolib/multivoc.[ch]: many `unsigned long`/`long` (see 1.4); fx_man.h:53-59 `unsigned long Address,Type,...` fx_device fields (not on disk).
* time_t: global.c:437 `time_t curtime = time(NULL)`, game.c:10594-10600, console.c:418. Fine (no cast to int).
* printf formats: gcc -Wformat=2 produced 0 diagnostics on the built set; clang -Wformat 0 (see appx). Hand-grep for `%l`: mmulti.c:237-508 print `long` with %ld (correct), global.c:636,651 `%ld` with `count`, global.c:673-697 `%lu` with `size` (SafeMalloc size type: ok per clang only 661 narrowing). menues/game: commented-out.
* Narrowing size_t/ssize_t/off_t -> int32_t (clang -Wshorten-64-to-32, 63 hits): filesystem.c:140, 335, 348, 391, 675, 685, 692 (file lengths < 2 GB, cosmetic); global.c:661; mmulti.c:203, 368, 738, 771; scriplib.c:262; display.c:999, 1004; game.c (4), menues.c (2), console.c (2), draw.c:726, 777, 778, 858, 859 (asm2 intptr_t into int32_t, intentional integer use but see 1.2).
* sizeof(long) assumptions: none found by grep (`sizeof(long)`, `sizeof(int)`, `sizeof( *void`). Bitfields: none (grep for `:N;` in structs found none).
* Other width bug: Engine/src/draw.c:13 `int32_t pixelsAllowed = 10000000000;` overflows (gcc -Woverflow: becomes 1410065408; still positive, a debug limiter decremented per pixel in the draw loops, so after 1.4 billion pixels rendering stops; same on any platform).
* Not 64-bit but found: Game/src/config.c:547, menues.c ~575, `char fullpathsavefilename[16]` receives `"%s\\%s"` with the TC dir (game.c opendemowrite has `char fullpathdemofilename[16]` too): buffer overflow with a game dir (gcc -Wformat-overflow flagged filesystem.c:708 and premap.c:1496, game.c:10644/10650, gamedef.c:723).

## 4. On-disk and wire layout
* Map (Engine/src/engine.c loadboard ~L3205-3300), ART (tiles.c:228-245), written field by field with kread8/16/32 and BUILDSWAP_INTEL16/32 (filesystem.c:356-380): layout- and endian-safe. Struct packing for in-memory sectortype/walltype/spritetype: `#pragma pack(1)` ... `#pragma pack()` in Engine/src/build.h:44-137 (sizes 40/32/44 measured, equal on -m32 and -m64). The savegame writes them raw (`dfwrite(&wall[0],sizeof(walltype),MAXWALLS,fil)` menues.c ~580), which is correct because of pack(1) and int32_t fields; same bytes as DOS.
* Palette/lookups: premap.c:1295-1313 kread of byte arrays; tables read as bytes. RTS: see 1.4. ANM: Game/src/animlib.h lpfileheader(128 bytes)/lp_descriptor(6 bytes) are memcpy'd from the file buffer (animlib.c:107, 258, 270); they have no pragma pack but all members are naturally aligned (checked by hand: sizes 128 and 6), so correct; no static assert guards it. anim_t holds a `byte *buffer` pointer but is never written to disk.
* CFG: text file via scriplib (SafeRead of text), plus config.c:568-578 `dfread(&dummy,4,1,fil)` skipping to savegame names. No binary struct.
* player_struct, user_defs (ud) saved raw, see 2.1. user_defs size is equal (2932) on -m32 and -m64.
* The `input` struct (10 bytes packed) is also the net sync record. Network packets in game.c are assembled with explicit byte/short/int32 pokes (not checked in detail for `long`; gcc found no pointer or width issue there).
* Endianness: only kread16/32 and BUILDSWAP_* macros convert. Savegames, demos, and most fread of arrays assume little endian. global.c:711-775 defines SwapIntel* helpers; no caller found in built files (grep). global.h:16-41 defines BYTE_ORDER heuristics. So big-endian (not the target) would break saves/demos.
* Unsigned vs signed: DOS packed `char` fields are now uint8_t/int8_t in saved structs (spritetype shade is int8_t = signed char, as in the original `signed char`); verified for sector/wall/sprite (build.h:64-135), player_struct (uint8_t where DOS had plain char, which is unsigned in Watcom).

## 5. Arithmetic and compiler assumptions
* krand: Engine/src/engine.c:7727-7731 `randomseed = (randomseed*27584621)+1` with `int32_t randomseed` (build.h:162): signed overflow = undefined behaviour in C. Works with gcc at -O0/-O2 in practice, but -fwrapv is not set. Results are bit-identical to DOS only because gcc wraps in practice. premap.c is compiled at -O0 (Game/src/Makefile.am:premap.o rule), hinting at past optimisation trouble.
* nsqrtasm called with `ox*ox+oy*oy` in int32 (engine.c:766, 1010, 1772 and callers of ksqrt): signed overflow UB (asm wraps), arg is uint32.
* mulscale/dmulscale/tmulscale/divscale/scale (Engine/src/fixedPoint_math.h:56-80): all through int64_t, results cast to int (match imul+shrd; N=32 gives high word). Differences from DOS: `scale()` and `divscale()` overflow and wrap silently instead of #DE; divide by zero in `divscale`/`scale` is a SIGFPE (also a #DE on DOS); `(int64_t)i1<<i3` with negative i1 is UB on paper (gcc does arithmetic). Not verified equal for all N by test.
* getangle (engine.c:4602-4619): same as Ken's, uses `scale`; ksqrt via nsqrtasm tables.
* krecipasm (engine.c:297-302): `float f=(float)i; i=*(int32_t*)&f;` type punning; gcc -O2 without -fno-strict-aliasing warns 'f is used uninitialized' (engine.c:300). configure.ac passes -fno-strict-aliasing, so OK there, but builds with other flags (xcode, vs project) are exposed. Shifts of negative values: `>>` on negative ints used throughout (arithmetic on gcc); gcc -Wshift-negative-value gave 0 hits.
* shld macro draw.c:21: `(((b)>>(32-(c))) | ((a)<<(c)))`: UB when c==0 (shift by 32); callers draw.c:74, 741, 790 pass `bits` from tile size logs.
* klabs(INT_MIN) UB (fixedPoint_math.h:147).
* Plain `char` signedness: Watcom's default is unsigned char. No -funsigned-char anywhere (configure.ac, Makefile.am, vs/xcode not opened). The tree dealt with it by retyping data to uint8_t/int8_t (types.h:30-31 `uint8`, `int8`; `uint8_t` for gotweapon/name/pals etc. in duke3d.h) rather than by a compiler flag. Remaining plain `char` is strings/buffers (global.c:92-171, config.c, console.c, mmulti.c:44-69). Not exhaustively checked: plain `char` used as a counter or index (game.c:2549 `char b[41],ii` is used as array subscript, gcc -Wchar-subscripts at game.c:2551-2552; mmulti.c `char syncstate`, `errorgotnum`).
* Struct-member / array overflow vanilla relied on:
  - Game/src/game.c:9748-9796 `int32_t bossmove[30]` iterated `for(t=0;t<35;t+=5)` reads `bossmove[t+2..t+4]` up to index 34 (gcc -O2 flags `iteration 6 invokes undefined behavior`, gccO2_Game_src_game.c.log). The reads past the array pick up stack garbage in the ending cutscene. configure.ac passes `-fno-aggressive-loop-optimizations` precisely to hide this. Same in the 2003 source (not checked line by line).
  - game.c:4424-4430 WATERDRIP: `(j >= 0 && sprite[j].statnum == 10) || sprite[j].statnum == 1` then `sprite[j].pal` with j==-1: reads sprite[-1] (memory before the global sprite[]). In the 2003 source at GAME.C:3942 the same expression (operator precedence bug without the parens). Value depends on what precedes `sprite[]` in the data segment, so it differs between DOS, 32-bit Linux and x86_64 (`sp->pal` and `sp->z -= 18<<8` for map-placed water drips; gameplay and demo-visible).
  - sector.c:2712: `p->gotweapon[j]` with j > 4 billion during the demo; patched in de2d608 with `j < MAX_WEAPONS` (uninitialised weapon index, symptom of a deeper bug, root cause not found here).
  - gamedef.c:1578 `clearbuf(actorscrptr,MAXSPRITES,0L)` clears MAXSPRITES dwords of an array of MAXTILES pointers (vanilla clears 4096 dwords of 9216; here 4096*4 bytes of a 73728-byte array): the rest relies on static zero-init.
  - Uninitialised reads from gcc -O2: menues.c:4390 x2,y2; gamedef.c:1572 fs; actors.c:1597 p; game.c:454 id (grpVersion2char), 5035 clostest (-Wmaybe-uninitialized is disabled by configure.ac -Wno-maybe-uninitialized).
  - suckcache null deref and copybuf 4x copy: section 1.3 (Ken's bugs).
* Division rounding: C99 truncation toward zero, same as idiv. No evidence of a floor-division assumption (not checked exhaustively).

## 6. x86-only / inline assembly
* No inline asm, no `#pragma aux`, no `__asm` in the built set. grep hits for `#pragma aux` are only in Engine/src/multi.c:110-140 and mmulti.c:588 (inside `#ifdef PLATFORM_DOS`, not built; multi.c is not in Makefile.am) and the original DUKE3D.H `sgn` pragma (replaced by ksgn, fixedPoint_math.h:139).
* A.ASM replacement: Engine/src/draw.c (923 lines, C translation of the Build column/row drawers; vlineasm4 L403, mvlineasm4 L443, hlineasm4 L52, slopevlin L851, tvlineasm1/2 L308...). It is compiled on every platform (libEngine_a_SOURCES). PRAGMAS.H replacement: Engine/src/fixedPoint_math.[ch] (mulscale, divscale, clearbuf, copybuf, ...; "converted from asm to c by Jonof"), engine.c static nsqrtasm/krecipasm (L279-302). No x86-only intrinsics or `__i386__` guards found.
* The C replacement is faithful to the asm's register tricks and therefore carries the 32-bit pointer assumptions from section 1.2 (e.g. `colorIndex` int32 holding a palookup pointer whose low byte is replaced by the texel, draw.c:185; relies on 256-byte alignment and a 32-bit register).
* audiolib: dsl.c (SDL_mixer glue), dummy_audiolib.c; DOS drivers (adlibfx.c, al_midi.c, awe32.c, blaster.c, dma.c, dpmi.c, gus*.c, irq.c, midi.c, mpu401.c, music.c, myprint.c, pas16.c, sndscape.c, sndsrc.c, task_man.c, nomusic.c) are not in Makefile.am and do not compile on Linux (they failed -fsyntax-only for missing DOS headers; not relevant).

## 7. Compiler evidence
Flags: see work-a2/flags.txt (the requested set + `$(pkg-config --cflags sdl)`). SDL_mixer 1.2 has no .pc or header on this machine (only SDL2_mixer), so I used a 16-line stub work-a2/stub/SDL_mixer.h with the declarations the tree uses. Include paths: `-IEngine/src -IGame/src` (Makefile.am: Game uses Engine/src; Engine uses Game/src; audiolib and midi use Engine/src).
Per-file logs: work-a2/gcc_<path>.log (strict), gccperm_<path>.log (-fpermissive), clang_<path>.log, gccO2_<path>.log. Unbuilt DOS files in audiolib (27 files) were also tried in the first pass and fail on missing headers; they are not built, so excluded from the counts.
* Does every built file pass -fsyntax-only on x86_64 with gcc 16.2.1? NO. 38 of 40 pass. FAIL: Engine/src/engine.c (130 errors: 129 -Wint-conversion, 1 -Wincompatible-pointer-types) and Game/src/audiolib/multivoc.c (13 errors, -Wincompatible-pointer-types at 831 (x2), 1425 and others). With -fpermissive or -Wno-error=int-conversion -Wno-error=incompatible-pointer-types all 40 pass (rc_permissive.txt empty).
* Warning totals (strict run): unused-parameter 165, sign-compare 161, int-conversion 129 (all engine.c), pointer-to-int-cast 57, int-to-pointer-cast 45, pointer-sign 22, misleading-indentation 18, incompatible-pointer-types 14, discarded-qualifiers 11, a few others (appendix A). Zero -Wformat, zero -Wshift-negative-value.
* 64-bit relevant ones (pointer-to-int-cast + int-to-pointer-cast + int-conversion, from the -fpermissive run): Engine/src/engine.c 146 (13 p2i, 4 i2p, 129 int-conv), draw.c 20, menues.c 29, gamedef.c 19, actors.c 6, cache.c 4, display.c 2, game.c 2, multivoc.c 1, nodpmi.c 2. Every one is in sections 1.1-1.4 or 2.
* Real 64-bit bugs among the warnings: gamedef.c (all 18 sites, work only below 2 GB), actors.c:6489-6505, game.c:5905/5953, menues.c:369-399 and 651-732 (savegame fixups and the 4-byte-record bug), engine.c:693, 1914, 4776, 8220-8232, 8940, the int-conversion sites of 1.2, nodpmi.c:156/163, draw.c 129-132, 185-186, 331-354, 414-469, 532, 592, 856-903.
* Harmless: cache.c:100/175/222, display.c:1535, the int-conversion that go to intptr_t parameters (engine.c 1320-1380, 1503-1547, 3071-3131, 4028-4098: lossless, only fail the strict compile), draw.c:726/777/778 (asm2 used as an integer).
* clang 23 second opinion: int-conversion 129, shorten-64-to-32 63, pointer-to-int-cast 56, int-to-pointer-cast 43, incompatible-function-pointer-types 10 (callbackval functions in multivoc.c/fx_man.c, sounds.c). Nothing new beyond the above.
* GCC -O2 extra diagnostics (not covered by -fsyntax-only): appendix D.

## 8. What the build files claim
* configure.ac:30-34: `CFLAGS_WARNINGS="-Wall -Wno-pointer-sign -Wno-pointer-to-int-cast -Wno-int-to-pointer-cast -Wno-parentheses -Wno-maybe-uninitialized -Wno-unused-but-set-variable -Wno-unused-function -Wno-unused-result"`, plus `-fno-strict-aliasing -fno-aggressive-loop-optimizations -DPLATFORM_UNIX`. So the two pointer/int cast classes that matter here are muted (they would have printed ~102 warnings); -Wno-maybe-uninitialized hides 6 gcc -O2 hits; -fno-aggressive-loop-optimizations hides the bossmove OOB loop (game.c:9793); -fno-strict-aliasing covers krecipasm. Not present: -fwrapv (krand UB), -fno-pie/-no-pie (needed for the truncation scheme), -m32, -funsigned-char, -std. configure.ac does not mention 64-bit. `-Wno-int-conversion` is absent, hence the GCC 14+ failure.
* Game/src/Makefile.am: premap.o forced to -O0.
* README.md has no 64-bit/32-bit text (grep). autogen.sh nothing.
* git log (`git log --oneline | grep -i -E '64|x86_64|amd64|pointer'`): 9176462 Merge PR #23 rohit-n/build-64bit; 2744754 "64-bit: Fix crashes related to drawing certain sprites through the save game menu and in-game security camera"; caf9454 "64-bit: Save games read and write without crashing" (diff: only removes FP_OFF in filesystem.c compress/uncompress); 5becfc2 "64-bit: Sounds now (mostly) play correctly"; de2d608 "64-bit: Add bounds check in weapon switching ... > 4 billion"; bef0add "64-bit: Fix initial segfaults. Game starts up and plays some of starting demo" (draw.c, draw.h, engine.c); 90f44c4 "Converted more int32 to pointer", 2a0d941 "frampleace,frameoffset are now pointer instead of int32_t", 64238b9 inventory percentage. Claim level: "doesn't crash / plays the demo", never "correct". The author's own messages confirm the port is incomplete ("mostly").

## Ranking

### Must fix before any 64-bit trace can be trusted
1. Make the tree compile with current GCC/clang without -fpermissive: engine.c (130 errors) and multivoc.c (13 errors). Until then nobody is running HEAD built by a current compiler; a "trace" would be of an older toolchain or a locally patched build.
2. Pointer-truncation in the renderer: FP_OFF macro (unix_compat.h:28, macos_compat.h:28, dukewin.h:57) and every site in engine.c 1.2 (693, 1867, 1914, 3050-3131, 3537, 4111-4262, 4776, 8220-8232, 8363-8378, 8940, 9005) plus the int32 parameters of draw.h (rhlineasm4/rmhlineasm4/setuprhlineasm4/setuprmhlineasm4/setuptvlineasm2/setupspritevline/msetupspritevline/hlineasm4 callers). These silently give wrong pixels or crash by ASLR-dependent address.
3. CON script pointer scheme: script[]/labelcode/actorscrptr/g_t/T2,T5,T6/`(int32_t)&sc->ceilingz` stored as 32-bit. Decide: either force non-PIE (<2 GB) or convert to indices/offsets. Until then any trace depends on ASLR and link mode. Includes the `t4>10000` heuristic (game.c:5894).
4. Savegame: actorscrptr and animateptr read/written as 4-byte records of 8-byte elements (menues.c:372-378, 398-399, 636-646, 730-732); ps[] contains a pointer so sizeof differs between 32/64-bit builds (944 vs 932). Make a canonical on-disk layout. Not a DOS save compatibility issue (DOS saves are already rejected by version 119 and the changed ps layout).
5. nodpmi.c DPMI_GetDOSMemory/FreeDOSMemory pointer-in-int (shutdown/free crash) and multivoc.c:718 `*(unsigned long*)ptr` over-read for VOC type-9 blocks (plus 597); multivoc.c:831 BlockLength type vs callback.
6. Determinism hazards that make traces non-reproducible and not equal to DOS: game.c:4424-4430 sprite[-1] read (WATERDRIP), game.c:9793 bossmove OOB, krand signed overflow UB (engine.c:7727; add -fwrapv or use uint32), nsqrtasm argument overflow (engine.c:766, 1010, 1772), the uninitialised variables in appendix D (menues.c:4390, gamedef.c:1572, actors.c:1597, game.c:454, 5035). Also sector.c:2712 weapon index garbage (root cause unknown).
7. mmulti.c:58 `extern long totalclock` against `int32_t totalclock` in Game (8-byte read of a 4-byte object on LP64; check usage before trusting network traces).

### Cosmetic / lower priority
* cache.c:100, 175, 222 (printf/debug casts, suckcache compare), display.c:1535, draw.c:13 overflow constant, draw.c:726/777/778 narrowing of asm2, `long` in mmulti.c locals and prototypes, `unsigned long` fields in fx_man.h, -Wsign-compare (161) and -Wunused-parameter (165), misleading-indentation, pointer-sign (22), clang shorten-64-to-32 on file lengths (filesystem.c), fseek argument order game.c:8789, fullpathsavefilename[16] overflow (config.c:547, menues.c:575) and other -Wformat-overflow, unused DOS audiolib files not built, big-endian support (not a target), shld by 0 (draw.c:21), klabs(INT_MIN), -Wchar-subscripts.

Not checked: runtime behaviour (no binary was built or run); vs2005/xcode project flags; whether SDL surface and palookup actually land above 4 GB under each allocator; network packet building in game.c for width issues beyond grep; full list of plain `char` used numerically; MV_Mix* and mv_mix.c data-width details (only compile-checked); Windows LLP64 specifics beyond FP_OFF/long (Engine/src/windows ignored as instructed).

## Appendix A. gcc warning counts by category (strict run, logs gcc_*.log)
        165 [-Wunused-parameter]
        161 [-Wsign-compare]
        129 [-Wint-conversion]
         57 [-Wpointer-to-int-cast]
         45 [-Wint-to-pointer-cast]
         22 [-Wpointer-sign]
         18 [-Wmisleading-indentation]
         14 [-Wincompatible-pointer-types]
         11 [-Wdiscarded-qualifiers]
          4 [-Wunused-but-set-variable=]
          3 [-Warray-parameter=]
          2 [-Wchar-subscripts]
          2 [-Waddress]
          1 [-Wtautological-compare]
          1 [-Woverflow]
          1 [-Wcompare-distinct-pointer-types]

## Appendix B. per-file (warnings errors) gcc 16.2.1, logs gcc_<path>.log; pointer-int categories from -fpermissive run gccperm_*.log
    Game/src/actors.c warn=10 err=0 ptr/int=6
    Game/src/animlib.c warn=0 err=0 ptr/int=0
    Game/src/config.c warn=1 err=0 ptr/int=0
    Game/src/console.c warn=0 err=0 ptr/int=0
    Game/src/control.c warn=15 err=0 ptr/int=0
    Game/src/cvar_defs.c warn=6 err=0 ptr/int=0
    Game/src/cvars.c warn=1 err=0 ptr/int=0
    Game/src/dummy_audiolib.c warn=0 err=0 ptr/int=0
    Game/src/game.c warn=79 err=0 ptr/int=2
    Game/src/gamedef.c warn=25 err=0 ptr/int=19
    Game/src/global.c warn=15 err=0 ptr/int=0
    Game/src/keyboard.c warn=3 err=0 ptr/int=0
    Game/src/menues.c warn=104 err=0 ptr/int=29
    Game/src/player.c warn=7 err=0 ptr/int=0
    Game/src/premap.c warn=3 err=0 ptr/int=0
    Game/src/rts.c warn=1 err=0 ptr/int=0
    Game/src/scriplib.c warn=44 err=0 ptr/int=0
    Game/src/sector.c warn=10 err=0 ptr/int=0
    Game/src/sounds.c warn=0 err=0 ptr/int=0
    Game/src/audiolib/fx_man.c warn=9 err=0 ptr/int=0
    Game/src/audiolib/dsl.c warn=3 err=0 ptr/int=0
    Game/src/audiolib/ll_man.c warn=0 err=0 ptr/int=0
    Game/src/audiolib/multivoc.c warn=21 err=13 ptr/int=1
    Game/src/audiolib/mv_mix.c warn=2 err=0 ptr/int=0
    Game/src/audiolib/mvreverb.c warn=0 err=0 ptr/int=0
    Game/src/audiolib/nodpmi.c warn=8 err=0 ptr/int=2
    Game/src/audiolib/pitch.c warn=0 err=0 ptr/int=0
    Game/src/audiolib/user.c warn=2 err=0 ptr/int=0
    Game/src/audiolib/usrhooks.c warn=0 err=0 ptr/int=0
    Game/src/midi/sdl_midi.c warn=21 err=0 ptr/int=0
    Engine/src/cache.c warn=4 err=0 ptr/int=4
    Engine/src/display.c warn=9 err=0 ptr/int=2
    Engine/src/draw.c warn=31 err=0 ptr/int=20
    Engine/src/dummy_multi.c warn=0 err=0 ptr/int=0
    Engine/src/engine.c warn=24 err=130 ptr/int=146
    Engine/src/filesystem.c warn=0 err=0 ptr/int=0
    Engine/src/fixedPoint_math.c warn=0 err=0 ptr/int=0
    Engine/src/mmulti.c warn=17 err=0 ptr/int=0
    Engine/src/network.c warn=17 err=0 ptr/int=0
    Engine/src/tiles.c warn=1 err=0 ptr/int=0

## Appendix C. clang 23 (-Wshorten-64-to-32 etc.), logs clang_*.log
        129 [-Wint-conversion]
         63 [-Wshorten-64-to-32]
         56 [-Wpointer-to-int-cast]
         43 [-Wint-to-pointer-cast]
         11 [-Wincompatible-pointer-types-discards-qualifiers]
         10 [-Wincompatible-function-pointer-types]
          4 [-Wint-to-void-pointer-cast]
          4 [-Wincompatible-pointer-types]
          1 [-Wvoid-pointer-to-int-cast]

## Appendix D. -O2 only diagnostics (gccO2_*.log)
    Game/src/actors.c:1597:33: warning: 'p' may be used uninitialized [-Wmaybe-uninitialized]
    Game/src/console.c:178:17: warning: 'strncat' specified bound 1 equals source length [-Wstringop-overflow=]
    Game/src/menues.c:4390:25: warning: 'x2' may be used uninitialized [-Wmaybe-uninitialized]
    Game/src/menues.c:4390:25: warning: 'y2' may be used uninitialized [-Wmaybe-uninitialized]
    Game/src/premap.c:1496:36: warning: '%s' directive writing up to 511 bytes into a region of size 503 [-Wformat-overflow=]
    Engine/src/filesystem.c:708:46: warning: 'sprintf' may write a terminating nul past the end of the destination [-Wformat-overflow=]
    Game/src/gamedef.c:723:59: warning: '%s' directive writing up to 2047 bytes into a region of size 512 [-Wformat-overflow=]
    Game/src/gamedef.c:1572:16: warning: 'fs' may be used uninitialized [-Wmaybe-uninitialized]
    Engine/src/engine.c:300:7: warning: 'f' is used uninitialized [-Wuninitialized]
    Game/src/game.c:9793:56: warning: iteration 6 invokes undefined behavior [-Waggressive-loop-optimizations]
    Game/src/game.c:454:15: warning: 'id' may be used uninitialized [-Wmaybe-uninitialized]
    Game/src/game.c:10650:42: warning: '%s' directive writing up to 2047 bytes into a region of size 244 [-Wformat-overflow=]
    Game/src/game.c:10644:46: warning: '%s' directive writing up to 2047 bytes into a region of size 243 [-Wformat-overflow=]
    Game/src/game.c:4424:65: warning: array subscript -1 is below array bounds of 'spritetype[4096]' [-Warray-bounds=]
    Game/src/game.c:5035:28: warning: 'clostest' may be used uninitialized [-Wmaybe-uninitialized]
