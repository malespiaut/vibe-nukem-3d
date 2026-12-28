// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release
// converted from asm to c by Jonof

#include <stdio.h>
#include "platform.h"
#include "fixedPoint_math.h"

void clearbuf(void *d, int32_t c, int32_t a)
{
	int32_t *p = (int32_t*)d;
	while ((c--) > 0) *(p++) = a;
}

void clearbufbyte(void *D, int32_t c, int32_t a)
{ // Cringe City
	uint8_t  *p = (uint8_t *)D;
	int32_t m[4] = { 0xffl,0xff00l,0xff0000l,0xff000000l };
	int32_t n[4] = { 0,8,16,24 };
	int32_t z=0;
	while ((c--) > 0) {
		*(p++) = (uint8_t )((a & m[z])>>n[z]);
		z=(z+1)&3;
	}
}

void copybuf(void *s, void *d, int32_t c)
{
	int32_t *p = (int32_t*)s, *q = (int32_t*)d;
	while ((c--) > 0) *(q++) = *(p++);
}

void copybufbyte(void *S, void *D, int32_t c)
{
	uint8_t  *p = (uint8_t *)S, *q = (uint8_t *)D;
	while((c--) > 0) *(q++) = *(p++);
}

void copybufreverse(void *S, void *D, int32_t c)
{
	uint8_t  *p = (uint8_t *)S, *q = (uint8_t *)D;
	while((c--) > 0) *(q++) = *(p--);
}

void qinterpolatedown16(int32_t* bufptr, int32_t num, int32_t val, int32_t add)
{ // gee, I wonder who could have provided this...
    int32_t i, *lptr = bufptr;
    for(i=0;i<num;i++) { lptr[i] = (val>>16); val += add; }
}

// qinterpolatedown16short of PRAGMAS.H (RECON: PRAGMAS.H:3373-3405, the branch
// LIBVER_BUILDREV >= 19960531 at 1831; KEN: PRAGMAS.H:1539). Watcom inlines it at five
// places of each EXE, the same 71 bytes in the three (EXE 1.5 0x6e6a8, 0x6e79a, 0x77c07,
// 0x7d7f7, 0x7e169). It writes count shorts of value >> 16, value stepping by step, and
// from the first address that is 0 modulo 4 two shorts per dword write.

// The low two bits of the DOS address of buffer[0]. Every caller passes uwall, dwall, uplc
// or dplc (RECON: ENGINE.C:5756, 5771, 9074, 9079, and mostbuf at 11276 and 11454): EXE
// 1.5 0x1b3c64, 0x1bf3e4, 0x1b9e64, 0x1b8564; 1.4 0x194a44, 0x19c784, 0x19a1e4, 0x1956c4;
// 1.3D 0x172f80, 0x180900, 0x17c380, 0x177880 (the add eax and mov eax before each place
// and call).
#define EDGE_DOS_LOW_BITS 0u

// The high half of a register.
#define EDGE_HIGH_HALF 0xffff0000u

// One short: mov ebx, edx, sar ebx, 16 and mov word ptr [eax], bx (EXE 1.5 0x6e6b0,
// 0x6e6e7).
static i16 edge_short(i32 value)
{
    return (i16)(value >> 16);
}

// buffer[index] is the first short written. test ecx, ecx and jz endit: a count of 0
// writes nothing (EXE 1.5 0x6e6a8). The EXE takes a count under 0 as one over 2^31; here
// it writes nothing, as the tree's loop did.
void qinterpolatedown16short(i16 *buffer, i32 index, i32 count, i32 value, i32 step)
{
    u32 dos_address = EDGE_DOS_LOW_BITS + 2u * (u32)index;
    i32 left = count;
    i32 at = index;

    if (left <= 0) {
        return;
    }

    // test al, 2: at an address of 2 modulo 4, one short first (EXE 1.5 0x6e6ac-0x6e6be).
    if ((dos_address & 2u) != 0) {
        buffer[at] = edge_short(value);
        value += step;
        at++;
        left--;
    }

    // The pairs, one dword each (EXE 1.5 0x6e6c0-0x6e6e0): sar ebx, 16 of the first
    // value, its sign in the high half (0x6e6c9), and add ebx, edi of the second without
    // its low half (0x6e6d6). The first is not masked: a negative first value takes 1
    // from the second short.
    while (left >= 2) {
        u32 first = (u32)(value >> 16);
        value += step;
        u32 second = (u32)value & EDGE_HIGH_HALF;
        value += step;
        u32 pair = first + second;

        buffer[at] = (i16)(pair & 0xffffu);
        buffer[at + 1] = (i16)(pair >> 16);
        at += 2;
        left -= 2;
    }

    // test cl, 1: the last short of an odd count (EXE 1.5 0x6e6e2-0x6e6ec).
    if (left == 1) {
        buffer[at] = edge_short(value);
    }
}
