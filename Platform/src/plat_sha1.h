// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// SHA-1 of FIPS 180-4, section 6.1: a pure function of bytes.
#ifndef PLAT_SHA1_H
#define PLAT_SHA1_H

#include <plat_types.h>

enum { PLAT_SHA1_BYTES = 20, PLAT_SHA1_BLOCK = 64 };

// The hash values, the number of bytes given so far, and the bytes of the block not yet hashed.
struct plat_sha1 {
    u32 h[5];
    u64 length;
    u8 block[PLAT_SHA1_BLOCK];
};

// The initial hash value of FIPS 180-4, section 5.3.1, and no byte.
void plat_sha1_init(struct plat_sha1 *s);
// Adds n bytes to the message.
void plat_sha1_update(struct plat_sha1 *s, const u8 *bytes, usize n);
// Pads the message, writes its 20-byte digest, then does what plat_sha1_init does.
void plat_sha1_final(struct plat_sha1 *s, u8 *digest);

#endif
