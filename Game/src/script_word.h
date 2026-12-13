// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// A 32-bit word of script[], labelcode[] or hittype[].temp_data that holds a script address.
#ifndef SCRIPT_WORD_H
#define SCRIPT_WORD_H

#include <plat_types.h>

// The link address of script[] in the 1.5 EXE: EXE 1.5 0x3b2f5, mov dword ptr [0x13f0e8], eax,
// stores *script there.
enum { SCRIPT_BASE = 0x13f0e8 };

// The word of p, a pointer into script[] or one word past its end.
i32 script_to_word(const i32 *p);

// The 32-bit value, little-endian, at the byte address word, at any byte offset. Where the four
// bytes do not lie inside script[], the EXE reads its own or DOS's memory there and carries on;
// the port cannot give those bytes, and this stops the program with the line of the project's
// assert.
i32 script_read(i32 word);

// The pointer of word, for a jump. Where word is outside script[] or no multiple of 4, the EXE
// goes on reading at that address; this stops the program with the line of the project's assert.
i32 *script_from_word(i32 word);

// The rule of docs/trace-format.md: v with SCRIPT_BASE <= v < SCRIPT_BASE + 4 * MAXSCRIPTSIZE
// becomes 0x80000000 | (v - SCRIPT_BASE) >> 2; any other v stays.
u32 script_canon(u32 v);

#endif
