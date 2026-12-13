// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// SHA-1 as FIPS 180-4 gives it: functions 4.1.1, constants 4.2.1, padding 5.1.1, initial hash
// value 5.3.1, computation 6.1.2.
#include <plat_sha1.h>
#include <plat_types.h>

enum { SCHEDULE_WORDS = 80, LENGTH_AT = 56 };

static u32 rotl(u32 x, u32 n)
{
    assert(n > 0);
    assert(n < 32);
    return (x << n) | (x >> (32 - n));
}

static u32 load_be32(const u8 *p)
{
    return ((u32)p[0] << 24) | ((u32)p[1] << 16) | ((u32)p[2] << 8) | (u32)p[3];
}

// f(t) and K(t) of rounds t: Ch, Parity, Maj, Parity.
static u32 round_f(i32 t, u32 b, u32 c, u32 d)
{
    assert(t >= 0);
    assert(t < SCHEDULE_WORDS);
    if (t < 20) {
        return (b & c) ^ (~b & d);
    }
    if (t >= 40 && t < 60) {
        return (b & c) ^ (b & d) ^ (c & d);
    }
    return b ^ c ^ d;
}

static u32 round_k(i32 t)
{
    static const u32 k[4] = {0x5a827999u, 0x6ed9eba1u, 0x8f1bbcdcu, 0xca62c1d6u};
    assert(t >= 0);
    assert(t < SCHEDULE_WORDS);
    return k[t / 20];
}

// One block of 64 bytes into the hash values.
static void compress(u32 *h, const u8 *block)
{
    u32 w[SCHEDULE_WORDS];
    assert(h != NULL);
    assert(block != NULL);

    // The message schedule.
    for (i32 t = 0; t < 16; t++) {
        w[t] = load_be32(block + 4 * t);
    }
    for (i32 t = 16; t < SCHEDULE_WORDS; t++) {
        w[t] = rotl(w[t - 3] ^ w[t - 8] ^ w[t - 14] ^ w[t - 16], 1);
    }

    // The 80 rounds, then the sums.
    u32 a = h[0];
    u32 b = h[1];
    u32 c = h[2];
    u32 d = h[3];
    u32 e = h[4];
    for (i32 t = 0; t < SCHEDULE_WORDS; t++) {
        u32 temp = rotl(a, 5) + round_f(t, b, c, d) + e + round_k(t) + w[t];
        e = d;
        d = c;
        c = rotl(b, 30);
        b = a;
        a = temp;
    }
    h[0] += a;
    h[1] += b;
    h[2] += c;
    h[3] += d;
    h[4] += e;
}

void plat_sha1_init(struct plat_sha1 *s)
{
    static const u32 h0[5] = {0x67452301u, 0xefcdab89u, 0x98badcfeu, 0x10325476u, 0xc3d2e1f0u};
    assert(s != NULL);
    for (i32 i = 0; i < 5; i++) {
        s->h[i] = h0[i];
    }
    s->length = 0;
    for (i32 i = 0; i < PLAT_SHA1_BLOCK; i++) {
        s->block[i] = 0;
    }
}

void plat_sha1_update(struct plat_sha1 *s, const u8 *bytes, usize n)
{
    assert(s != NULL);
    assert(bytes != NULL || n == 0);
    for (usize i = 0; i < n; i++) {
        s->block[s->length % PLAT_SHA1_BLOCK] = bytes[i];
        s->length++;
        if (s->length % PLAT_SHA1_BLOCK == 0) {
            compress(s->h, s->block);
        }
    }
}

void plat_sha1_final(struct plat_sha1 *s, u8 *digest)
{
    assert(s != NULL);
    assert(digest != NULL);

    // The bit 1, zeros up to 56 bytes of a block, the length in bits on 8 bytes, big-endian.
    u64 bits = s->length * 8;
    const u8 one = 0x80;
    const u8 zero = 0;
    plat_sha1_update(s, &one, 1);
    for (i32 i = 0; i < PLAT_SHA1_BLOCK && s->length % PLAT_SHA1_BLOCK != LENGTH_AT; i++) {
        plat_sha1_update(s, &zero, 1);
    }
    u8 length[8];
    for (i32 i = 0; i < 8; i++) {
        length[i] = (u8)(bits >> (56 - 8 * i));
    }
    plat_sha1_update(s, length, 8);
    assert(s->length % PLAT_SHA1_BLOCK == 0);

    // The digest: the five hash values, big-endian.
    for (i32 i = 0; i < PLAT_SHA1_BYTES; i++) {
        digest[i] = (u8)(s->h[i / 4] >> (24 - 8 * (i % 4)));
    }
    plat_sha1_init(s);
}
