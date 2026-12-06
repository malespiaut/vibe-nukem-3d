// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The types, macros and refusals every new C file starts from (AGENTS.md sections 6 and 8).
#ifndef PLAT_TYPES_H
#define PLAT_TYPES_H

// The hosts AGENTS.md section 6 refuses, before any header can fail on them first.
#ifdef _MSC_VER
#error "plat_types.h refuses MSVC: build with GCC or Clang"
#endif
_Static_assert(__SIZEOF_POINTER__ == 8,
               "plat_types.h refuses a pointer size other than 8 bytes");
_Static_assert(__BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__,
               "plat_types.h refuses a big-endian target");

#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

typedef uint8_t u8;
typedef int8_t i8;
typedef uint16_t u16;
typedef int16_t i16;
typedef uint32_t u32;
typedef int32_t i32;
typedef uint64_t u64;
typedef int64_t i64;
typedef float f32;
typedef double f64;
typedef i32 b32;
typedef ptrdiff_t size;
typedef size_t usize;
typedef uintptr_t uptr;

#define countof(a) ((size)(sizeof(a) / sizeof((a)[0])))

#define ATTR_PRINTF(format_index, args_index) \
    __attribute__((format(gnu_printf, format_index, args_index)))
#define ATTR_MUST_USE __attribute__((warn_unused_result))

// Always on, whatever NDEBUG says (AGENTS.md section 8).
#undef assert
#define assert(c)                                                                   \
    do {                                                                            \
        if (!(c)) {                                                                 \
            fprintf(stderr, "%s:%d: assertion failed: %s\n", __FILE__, __LINE__, #c); \
            abort();                                                                \
        }                                                                           \
    } while (0)

#endif
