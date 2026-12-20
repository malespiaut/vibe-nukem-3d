#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""A 1.5 demo file, .DMO, of one player, made from a text script.

Usage: mkdemo.py SCRIPT OUT

The script is ASCII text. `#` starts a comment to the end of the line; words are split at white
space. A line is blank, a header line `FIELD VALUE`, or a tic line `tic COUNT KEY=NUMBER...`:
COUNT tics with those inputs, a key left out being 0. The header fields are volume, level,
skill, coop, ffire, players, monsters_off, respawn_monsters, respawn_items, respawn_inventory,
playerai, auto_run, aim_mode and name; the keys are avel, horz, fvel, svel and bits. A number is
decimal, with `-` where its range allows it, or 0x and hex digits. The script holds 1 to 1048576
tics. The three shipped 1.5 demos are made again byte for byte from their fields and inputs.

Exit 0 with `OUT: N tics, B bytes` on stdout when OUT is written. Exit 2 with one line on stderr,
OUT not touched, on a usage error, a script that cannot be read or holds a byte above 127, or a
script that is refused (`SCRIPT:LINE: REASON`). Exit 1 with one line when OUT cannot be written.
"""
import os
import re
import struct
import sys

BYTEVERSION = 117  # RECON: DUKE3D.H:69
RECSYNCBUFSIZ = 2520  # RECON: DUKE3D.H:76
LZWSIZE = 16384  # KEN: CACHE1D.C:428
LZWTABLE = LZWSIZE + (LZWSIZE >> 4)
HEADER_SIZE = 675
NAME_AT = 30
NAME_MAX = 31
MAX_TICS = 1048576
RECORD = struct.Struct("<bbhhI")  # input, RECON: DUKE3D.H:273-278
I32_MAX = 2147483647

# field: (offset, format, lowest, highest)
HEADER = {
    "volume": (5, "<B", 0, 255), "level": (6, "<B", 0, 255), "skill": (7, "<B", 0, 255),
    "coop": (8, "<B", 0, 255), "ffire": (9, "<B", 0, 255), "players": (10, "<H", 1, 1),
    "monsters_off": (12, "<H", 0, 65535), "respawn_monsters": (14, "<I", 0, I32_MAX),
    "respawn_items": (18, "<I", 0, I32_MAX), "respawn_inventory": (22, "<I", 0, I32_MAX),
    "playerai": (26, "<I", 0, I32_MAX), "auto_run": (542, "<I", 0, I32_MAX),
    "aim_mode": (674, "<B", 0, 255),
}
DEFAULTS = {"players": 1}
# key: (lowest, highest), in the order of the record's fields
KEYS = {"avel": (-128, 127), "horz": (-128, 127), "fvel": (-32768, 32767),
        "svel": (-32768, 32767), "bits": (0, 4294967295)}
NUMBER = re.compile(r"-?(0|[1-9][0-9]*)|0x[0-9a-fA-F]+")
WHITE = re.compile(r"[ \t\r\v\f]+")


class Refused(Exception):
    """A script that is refused: str() is `LINE: REASON`."""

    def __init__(self, line, reason):
        super().__init__("%s: %s" % (line, reason))


def number(line, text, low, high):
    """The value of text, a number from low to high; else Refused."""
    if not NUMBER.fullmatch(text):
        raise Refused(line, "not a number: %r" % text)
    value = int(text, 16) if text.startswith("0x") else int(text)
    if value < low or value > high or (text.startswith("-") and low >= 0):
        raise Refused(line, "%s is not in %d to %d" % (text, low, high))
    return value


def name_value(line, text):
    """The name of the header line whose text after `name` is text."""
    name = text.strip(" \t\r\v\f")
    if not name:
        raise Refused(line, "name needs a value")
    if len(name) > NAME_MAX:
        raise Refused(line, "name of %d characters, more than %d" % (len(name), NAME_MAX))
    for c in name:
        if ord(c) < 32 or ord(c) > 126:
            raise Refused(line, "name holds the character %d, outside 32 to 126" % ord(c))
    return name


def tic_line(line, words):
    """(COUNT, record) of the words of a tic line."""
    if len(words) < 2:
        raise Refused(line, "tic needs a COUNT")
    count = number(line, words[1], 1, MAX_TICS)
    values = {}
    for word in words[2:]:
        key, eq, text = word.partition("=")
        if key not in KEYS:
            raise Refused(line, "not a key: " + key)
        if key in values:
            raise Refused(line, "twice: " + key)
        if not eq:
            raise Refused(line, key + " has no =")
        values[key] = number(line, text, *KEYS[key])
    return count, tuple(values.get(key, 0) for key in KEYS)


def parse_script(text):
    """(fields, runs) of the script text: {field: value}, [(COUNT, record)]; else Refused."""
    fields, runs = {}, []
    total = 0
    for line, raw in enumerate(text.split("\n"), 1):
        body = raw.split("#", 1)[0]
        words = [w for w in WHITE.split(body) if w]
        if not words:
            continue
        if words[0] == "tic":
            count, record = tic_line(line, words)
            total += count
            if total > MAX_TICS:
                raise Refused(line, "more than %d tics" % MAX_TICS)
            runs.append((count, record))
            continue
        if words[0] != "name" and words[0] not in HEADER:
            raise Refused(line, "not a field: " + words[0])
        if words[0] in fields:
            raise Refused(line, "twice: " + words[0])
        if words[0] == "name":
            fields["name"] = name_value(line, body.lstrip(" \t\r\v\f")[len("name"):])
            continue
        if len(words) != 2:
            raise Refused(line, words[0] + " needs one value")
        fields[words[0]] = number(line, words[1], *HEADER[words[0]][2:])
    if not runs:
        raise Refused("end", "no tic line")
    return fields, runs


def put_code(out, bitcnt, addr, addrcnt, numbits, oneupnumbits):
    """OR the code addr into out at bit bitcnt; the next bitcnt (KEN: CACHE1D.C:582-586)."""
    at = bitcnt >> 3
    word = int.from_bytes(out[at:at + 4], "little") | (addr << (bitcnt & 7))
    out[at:at + 4] = word.to_bytes(4, "little")
    bitcnt += numbits
    if (addr & ((oneupnumbits >> 1) - 1)) > ((addrcnt - 1) & ((oneupnumbits >> 1) - 1)):
        bitcnt -= 1
    return bitcnt


def longest(lzwinbuf, uncompleng, bytecnt1, tables, addrcnt):
    """The inner loop of compress (KEN: CACHE1D.C:562-577): (addr, bytecnt1)."""
    lzwbuf1, lzwbuf2, lzwbuf3 = tables
    addr = lzwinbuf[bytecnt1]
    for _ in range(uncompleng):
        bytecnt1 += 1
        if bytecnt1 == uncompleng:
            break
        if lzwbuf2[addr] < 0:
            lzwbuf2[addr] = addrcnt
            break
        newaddr = lzwbuf2[addr]
        for _ in range(LZWTABLE):
            if lzwbuf1[newaddr] == lzwinbuf[bytecnt1]:
                break
            zx = lzwbuf3[newaddr]
            if zx < 0:
                lzwbuf3[newaddr] = addrcnt
                break
            newaddr = zx
        if lzwbuf3[newaddr] == addrcnt:
            break
        addr = newaddr
    return addr, bytecnt1


def compress(lzwinbuf):
    """The block compress makes of the bytes lzwinbuf (KEN: CACHE1D.C:548-608)."""
    uncompleng = len(lzwinbuf)
    # The original reads one byte past the input for an entry that is not read again: 0 here.
    lzwinbuf = bytes(lzwinbuf) + b"\0"
    lzwbuf1 = bytearray(LZWTABLE)
    lzwbuf2 = [0] * LZWTABLE
    lzwbuf3 = [0] * LZWTABLE
    for i in range(255, -1, -1):
        lzwbuf1[i] = i
        lzwbuf3[i] = (i + 1) & 255
        lzwbuf2[i] = -1
    lzwoutbuf = bytearray((((uncompleng + 15) + 3) >> 2) * 4)

    addrcnt, bytecnt1, bitcnt = 256, 0, 4 << 3
    numbits, oneupnumbits = 8, 1 << 8
    for _ in range(uncompleng):
        addr, bytecnt1 = longest(lzwinbuf, uncompleng, bytecnt1, (lzwbuf1, lzwbuf2, lzwbuf3),
                                 addrcnt)
        lzwbuf1[addrcnt] = lzwinbuf[bytecnt1]
        lzwbuf2[addrcnt] = -1
        lzwbuf3[addrcnt] = -1
        bitcnt = put_code(lzwoutbuf, bitcnt, addr, addrcnt, numbits, oneupnumbits)
        addrcnt += 1
        if addrcnt > oneupnumbits:
            numbits += 1
            oneupnumbits <<= 1
        if not (bytecnt1 < uncompleng and bitcnt < (uncompleng << 3)):
            break
    bitcnt = put_code(lzwoutbuf, bitcnt, addr, addrcnt, numbits, oneupnumbits)

    if ((bitcnt + 7) >> 3) < uncompleng:
        struct.pack_into("<hh", lzwoutbuf, 0, uncompleng, addrcnt)
        return bytes(lzwoutbuf[:(bitcnt + 7) >> 3])
    return struct.pack("<hh", uncompleng, 0) + lzwinbuf[:uncompleng]


def dfwrite(buffer, dasizeof, count):
    """The bytes dfwrite writes for count items of dasizeof bytes (KEN: CACHE1D.C:504-546)."""
    out = bytearray()
    lzwbuf4 = bytearray(LZWSIZE)

    def flush(k):
        block = compress(lzwbuf4[:k])
        out.extend(struct.pack("<h", len(block)) + block)

    lzwbuf4[:dasizeof] = buffer[:dasizeof]
    k = dasizeof
    if k > LZWSIZE - dasizeof:
        flush(k)
        k = 0
    for i in range(1, count):
        ptr = (i - 1) * dasizeof
        for j in range(dasizeof):
            lzwbuf4[j + k] = (buffer[ptr + j + dasizeof] - buffer[ptr + j]) & 255
        k += dasizeof
        if k > LZWSIZE - dasizeof:
            flush(k)
            k = 0
    if k > 0:
        flush(k)
    return bytes(out)


def make_demo(fields, runs):
    """The demo file of the header fields and the runs [(COUNT, record)] of parse_script."""
    inputs = b"".join(RECORD.pack(*record) * count for count, record in runs)
    total = len(inputs) // RECORD.size
    head = bytearray(HEADER_SIZE)
    struct.pack_into("<IB", head, 0, total, BYTEVERSION)
    for field, (offset, fmt, _, _) in HEADER.items():
        struct.pack_into(fmt, head, offset, fields.get(field, DEFAULTS.get(field, 0)))
    name = fields.get("name", "").encode("ascii")
    head[NAME_AT:NAME_AT + len(name)] = name

    # record: calls of at most RECSYNCBUFSIZ records (RECON: GAME.C:8618-8621).
    out = [bytes(head)]
    call = RECSYNCBUFSIZ * RECORD.size
    for at in range(0, len(inputs), call):
        chunk = inputs[at:at + call]
        out.append(dfwrite(chunk, RECORD.size, len(chunk) // RECORD.size))
    return b"".join(out)


def demo_from_script(path):
    """The demo of the script at path; raises Refused, OSError or UnicodeError."""
    with open(path, encoding="ascii", newline="") as f:
        text = f.read()
    return make_demo(*parse_script(text))


def script_path(root, name):
    """The script of the corpus line own/X: root/tests/demos/X.txt."""
    return os.path.join(root, "tests", "demos", name[len("own/"):] + ".txt")


def config_path(root, name):
    """The configuration file the corpus line name plays with: for an own line, root/tests/demos/
    and the rest of the name with .cfg when that file exists; else tools/oracle/duke3d.cfg."""
    if name.startswith("own/"):
        path = script_path(root, name)[:-len(".txt")] + ".cfg"
        if os.path.isfile(path):
            return path
    return os.path.join(root, "tools", "oracle", "duke3d.cfg")


def script_error(path, error):
    """The line that says why the script at path gave no demo: Refused, OSError, UnicodeError."""
    if isinstance(error, Refused):
        return "%s:%s" % (path, error)
    if isinstance(error, OSError):
        return "%s: %s" % (path, error.strerror)
    return "%s: %s" % (path, error)


def main(argv):
    if len(argv) != 2:
        print("mkdemo.py: usage: mkdemo.py SCRIPT OUT", file=sys.stderr)
        return 2
    script, out = argv
    try:
        demo = demo_from_script(script)
    except (Refused, OSError, UnicodeError) as e:
        print("mkdemo.py: " + script_error(script, e), file=sys.stderr)
        return 2
    try:
        with open(out, "wb") as f:
            f.write(demo)
    except OSError as e:
        print("mkdemo.py: %s: %s" % (out, e.strerror), file=sys.stderr)
        return 1
    (tics,) = struct.unpack_from("<I", demo, 0)
    print("%s: %d tics, %d bytes" % (out, tics, len(demo)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
