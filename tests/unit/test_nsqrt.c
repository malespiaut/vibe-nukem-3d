// SPDX-License-Identifier: GPL-2.0-or-later
// ksqrt of E/engine.c, which returns nsqrtasm, against the pragma nsqrtasm of the 1.5
// engine over every input of 32 bits. The pragma is RECON: ENGINE.C:459-473, in the #else
// (458) of #if (LIBVER_BUILDREV < 19960427L) (417); the 1.5 engine is 19961112
// (DOBUILD.BAT:55). Its tables are filled as initksqrt fills them (4681-4690, the #else at
// 4680), with the pragma msqrtasm (476-491). Each instruction is one statement below, on
// 32-bit registers; a table is read as the instructions read it, a word at a byte offset.
// EXE 1.5 0x6b435-0x6b462 in ksqrt (0x6b433), and 15 more places, hold these 12
// instructions; EXE 1.4 holds them too (0x6ab06 in ksqrt).
#include <stdio.h>
#include <stdlib.h>

#include "plat_types.h"

// The tree's functions under test (E/engine.c:3370, E/engine.c:4509). No header declares
// initksqrt.
i32 initksqrt(void);
i32 ksqrt(i32 num);

// static unsigned short sqrtable[4096], shlookup[4096+256]; (RECON: ENGINE.C:154)
#define SQRTABLE_WORDS 4096
#define SHLOOKUP_WORDS (4096 + 256)

// Every input of 32 bits.
#define INPUTS ((u64)1 << 32)

typedef struct {
    u8 sqrtable[SQRTABLE_WORDS * 2];
    u8 shlookup[SHLOOKUP_WORDS * 2];
} tables;

// The word at a byte offset, low byte first, as mov cx and mov ax read it.
static u16 word_at(const u8 *table, u32 byte_offset)
{
    return (u16)(table[byte_offset] | (u32)table[byte_offset + 1] << 8);
}

static void put_word(u8 *table, u32 byte_offset, u16 value)
{
    table[byte_offset] = (u8)(value & 0xffu);
    table[byte_offset + 1] = (u8)(value >> 8);
}

// msqrtasm (RECON: ENGINE.C:476-491): parm [ecx], the result in eax. jl compares signed.
static u32 pragma_msqrtasm(u32 ecx)
{
    u32 eax = 0x40000000u;
    u32 ebx = 0x20000000u;
    u32 carry = 0;
    i32 round = 0;

    // begit to jnz begit: 15 rounds, ebx from 0x20000000 down to 0 by shr ebx, 2.
    do {
        if ((i32)ecx >= (i32)eax) {
            ecx = ecx - eax;
            eax = eax + ebx * 4u;
        }
        eax = eax - ebx;
        eax = eax >> 1;
        ebx = ebx >> 2;
        round++;
    } while (ebx != 0);
    assert(round == 15);

    // cmp ecx, eax sets the carry when ecx is below eax, unsigned; sbb eax, -1 adds 1 less
    // the carry.
    carry = ecx < eax ? 1u : 0u;
    eax = eax + 1u - carry;
    eax = eax >> 1;
    return eax;
}

// The loop of initksqrt (RECON: ENGINE.C:4681-4690), long i, j, k.
static void fill_tables(tables *t)
{
    i32 j = 1;
    i32 k = 0;

    for (i32 i = 0; i < SQRTABLE_WORDS; i++) {
        if (i >= j) {
            j <<= 2;
            k++;
        }
        u32 root = pragma_msqrtasm((u32)((i << 18) + 131072));
        put_word(t->sqrtable, (u32)i * 2u, (u16)(root << 1));
        put_word(t->shlookup, (u32)i * 2u, (u16)((k << 1) + ((10 - k) << 8)));
        if (i < 256) {
            put_word(t->shlookup, (u32)(i + 4096) * 2u,
                     (u16)(((k + 6) << 1) + ((10 - (k + 6)) << 8)));
        }
    }
    assert(j == 4096);
    assert(k == 6);
}

// nsqrtasm (RECON: ENGINE.C:459-473): parm [eax], the result in eax. ecx starts as whatever
// the caller left; only cx is read, after mov cx writes it. shr masks its count to 5 bits.
static u32 pragma_nsqrtasm(const tables *t, u32 eax)
{
    u32 ebx = 0;
    u32 ecx = 0xffffffffu;
    b32 zero = (eax & 0xff000000u) == 0;

    ebx = eax;
    if (zero) {
        ebx = ebx >> 12;
        ecx = (ecx & 0xffff0000u) | word_at(t->shlookup, ebx * 2u);
    } else {
        ebx = ebx >> 24;
        ecx = (ecx & 0xffff0000u) | word_at(t->shlookup, ebx * 2u + 8192u);
    }
    eax = eax >> (ecx & 31u);
    ecx = (ecx & 0xffffff00u) | ((ecx >> 8) & 0xffu);
    assert(eax < SQRTABLE_WORDS);
    eax = (eax & 0xffff0000u) | word_at(t->sqrtable, eax * 2u);
    eax = eax >> (ecx & 31u);
    return eax;
}

// The six names that the engine's files take from the game. The test links the engine
// without the game, which holds main; nothing calls them.
i32 BFullScreen = 0;
i32 ScreenMode = 0;

static void not_called(const char *name)
{
    fprintf(stderr, "test_nsqrt: %s called\n", name);
    abort();
}

void faketimerhandler(void)
{
    not_called("faketimerhandler");
}

void keyhandler(void)
{
    not_called("keyhandler");
}

void Error(i32 error_type, char *error, ...)
{
    (void)error_type;
    (void)error;
    not_called("Error");
}

i32 SafeFileExists(const char *filename)
{
    (void)filename;
    not_called("SafeFileExists");
    return 0;
}

static tables pragma_tables;

i32 main(void)
{
    u64 checked = 0;

    initksqrt();
    fill_tables(&pragma_tables);

    // Every input, the pragma's result against the tree's.
    for (u64 n = 0; n < INPUTS; n++) {
        u32 input = (u32)n;
        u32 want = pragma_nsqrtasm(&pragma_tables, input);
        u32 got = (u32)ksqrt((i32)input);

        if (want != got) {
            printf("test_nsqrt: first difference at 0x%08x: the pragma %u, ksqrt %u\n",
                   input, want, got);
            return 1;
        }
        checked++;
    }
    if (checked != INPUTS) {
        printf("test_nsqrt: the loop checked other than 2^32 inputs\n");
        return 1;
    }
    printf("test_nsqrt: ksqrt gives the pragma's result for each of the 2^32 inputs\n");
    return 0;
}
