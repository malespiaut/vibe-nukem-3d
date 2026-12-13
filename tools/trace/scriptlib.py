# SPDX-License-Identifier: GPL-2.0-or-later
"""The script dump of docs/trace-format.md, section "Script dump": what the CON compiler of the
1.5 EXE leaves in memory, table by table, read and compared."""
import struct
import zlib

MAGIC = 0x43534e44
WORDS = 20460  # MAXSCRIPTSIZE of 1.5
NAME_BYTES = 24
SCRIPT_WORD = 0x80000000

# (name, entries, bytes of an entry), in the order of the dump.
SECTIONS = (
    ("script", WORDS, 4),
    ("actorscrptr", 6144, 4),
    ("actortype", 6144, 1),
    ("volume_names", 4, 33),
    ("skill_names", 5, 33),
    ("level_names", 44, 33),
    ("level_file_names", 44, 128),
    ("partime", 44, 4),
    ("designertime", 44, 4),
    ("music_fn", 44, 13),
    ("env_music_fn", 4, 13),
    ("fta_quotes", 192, 64),
    ("sounds", 450, 14),
    ("soundps", 450, 2),
    ("soundpe", 450, 2),
    ("soundvo", 450, 2),
    ("soundm", 450, 1),
    ("soundpr", 450, 1),
    ("betaname", 1, 80),
    ("startup", 31, 4),
)
NAMES = tuple(s[0] for s in SECTIONS)
POINTERS = ("script", "actorscrptr")

# The startup section in the EXE: the address of addr/1.5.json, a byte offset, the bytes of the
# variable and whether it is signed; RECON: GAMEDEF.C:7601-7657 in that order, then labelcnt.
AMMO = tuple(("max_ammo_amount", 4 * k, 4, True) for k in (1, 2, 3, 4, 5, 6, 7, 8, 9, 11))
STARTUP = (
    ("const_visibility", 0, 4, True),
    ("impact_damage", 0, 4, True),
    ("max_player_health", 0, 4, True),
    ("max_armour_amount", 0, 4, True),
    ("respawnactortime", 0, 4, True),
    ("respawnitemtime", 0, 4, True),
    ("dukefriction", 0, 4, True),
    ("gc", 0, 4, True),
    ("rpgblastradius", 0, 4, True),
    ("pipebombblastradius", 0, 4, True),
    ("shrinkerblastradius", 0, 4, True),
    ("tripbombblastradius", 0, 4, True),
    ("morterblastradius", 0, 4, True),
    ("bouncemineblastradius", 0, 4, True),
    ("seenineblastradius", 0, 4, True),
) + AMMO + (
    ("camerashitable", 0, 1, False),
    ("numfreezebounces", 0, 4, True),
    ("freezerhurtowner", 0, 1, False),
    ("spriteqamount", 0, 2, True),
    ("lasermode", 0, 1, False),
    ("labelcnt", 0, 4, True),
)
INT = {(1, False): "<B", (2, True): "<h", (4, True): "<i"}


class DumpError(Exception):
    """A file that is not a whole dump."""


def section(name, data):
    """The bytes of one section of a dump."""
    return name.encode().ljust(NAME_BYTES, b"\0") + struct.pack("<I", len(data)) + data


def make(address, tables):
    """A dump: the header, then the sections of tables, {name: bytes}, in the order of SECTIONS."""
    head = struct.pack("<3I", MAGIC, address, WORDS)
    return head + b"".join(section(name, tables[name]) for name in NAMES)


def parse(data):
    """(address of script[], {name: bytes}) of a dump; DumpError if it is not one."""
    if len(data) < 12:
        raise DumpError("no header")
    magic, address, words = struct.unpack_from("<3I", data)
    if magic != MAGIC or words != WORDS:
        raise DumpError("not a 1.5 script dump")
    tables, at = {}, 12
    for name, entries, size in SECTIONS:
        head = data[at:at + NAME_BYTES + 4]
        if len(head) < NAME_BYTES + 4:
            raise DumpError("no section " + name)
        if head[:NAME_BYTES].rstrip(b"\0") != name.encode():
            raise DumpError("not the section " + name)
        length = struct.unpack_from("<I", head, NAME_BYTES)[0]
        at += NAME_BYTES + 4
        if length != entries * size or at + length > len(data):
            raise DumpError("section %s: not %d bytes" % (name, entries * size))
        tables[name], at = data[at:at + length], at + length
    if at != len(data):
        raise DumpError("bytes after the last section")
    return address, tables


def canon(address, tables):
    """tables with each word v of script and actorscrptr with address <= v < address + 4 *
    WORDS turned into SCRIPT_WORD | (v - address) >> 2; an address of 0 changes nothing."""
    out = dict(tables)
    if address == 0:
        return out
    for name in POINTERS:
        words = list(struct.unpack("<%dI" % (len(tables[name]) // 4), tables[name]))
        for i, v in enumerate(words):
            if address <= v < address + 4 * WORDS:
                words[i] = SCRIPT_WORD | (v - address) >> 2
        out[name] = struct.pack("<%dI" % len(words), *words)
    return out


def startup(read):
    """The startup section from read(name, offset, size), the bytes of a variable of the EXE."""
    values = []
    for name, offset, size, signed in STARTUP:
        values.append(struct.unpack(INT[size, signed], read(name, offset, size))[0])
    return struct.pack("<%di" % len(values), *values)


def crcs(tables):
    """[(name, CRC32 of its canonical bytes)] in the order of SECTIONS."""
    return [(name, zlib.crc32(tables[name])) for name in NAMES]


def ref_text(sums):
    """The text of a reference file: one line NAME CRC32 per section."""
    return "".join("%s %08x\n" % (name, crc) for name, crc in sums)


def parse_ref(text):
    """{name: CRC32} of a reference file; DumpError unless it has one line for each section."""
    sums = {}
    for line in text.splitlines():
        fields = line.split()
        if len(fields) != 2 or fields[0] not in NAMES or fields[0] in sums:
            raise DumpError("bad line: " + line)
        try:
            sums[fields[0]] = int(fields[1], 16)
        except ValueError:
            raise DumpError("bad line: " + line) from None
    if len(sums) != len(NAMES):
        raise DumpError("not %d sections" % len(NAMES))
    return sums


def differing(sums, ref):
    """Names of the sections whose CRC32 is not the reference's, in the order of SECTIONS."""
    return [name for name, crc in sums if ref[name] != crc]


def kind(port, exe):
    """What differs between two entries, in words that hold no byte of them."""
    at = [i for i in range(len(port)) if port[i] != exe[i]]
    if len(at) == 1 and (port[at[0]], exe[at[0]]) == (13, 0):
        return "a CR where the EXE ends the text"
    if len(at) == 1 and (port[at[0]], exe[at[0]]) == (0, 13):
        return "the text ends where the EXE has a CR"
    return "%d bytes" % len(at)


def diff(port, exe):
    """The lines of --diff for two canonical dumps, and the number of entries that differ."""
    lines, total = [], 0
    for name, entries, size in SECTIONS:
        rows = []
        for i in range(entries):
            a, b = port[name][i * size:(i + 1) * size], exe[name][i * size:(i + 1) * size]
            if a != b:
                rows.append("  %s index %d: %s" % (name, i, kind(a, b)))
        if rows:
            lines += ["%s %d %d" % (name, entries, len(rows))] + rows
        total += len(rows)
    return lines + ["differ: %d entries" % total], total
