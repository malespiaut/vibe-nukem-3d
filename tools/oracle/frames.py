# SPDX-License-Identifier: GPL-2.0-or-later
"""Frames of the DOS EXE: the list of frames to take and the capture of one frame.

tests/frames.txt lists the frames: `NAME TIC` per line, NAME a line of tests/corpus.txt, TIC the
number of the trace line, from 0, at whose domovethings() entry the frame is taken, rising for
each NAME; lines that are empty or start with # are skipped. tests/frames/NAME.txt holds one line
per frame, `TIC INDEXES PALETTE`, the form Platform/src/plat_frame.c writes: INDEXES the CRC32 of
the 64000 palette indexes, 200 rows of 320; PALETTE the CRC32 of the 768 bytes blue, green and
red of each of the 256 entries of the DAC, 6 bits each. Both are 8 lowercase hex digits.

At the entry of tic TIC, tools/oracle/dostrace.py takes the frame in five steps:
1. mask the timer interrupt at the interrupt controller and set totalclock to lockclock + 4: the
   tic that is about to run leaves the clock on a boundary, interpolation 0, and no later tic is
   due however slow the emulator is (RECON: GAME.C:8706, 8731, 9352);
2. lastvisinc = 0: no muzzle-flash fade left by earlier frames;
3. run domovethings() and the first redraw to the return of nextpage();
4. state of the C library rand() = 1, then the second redraw to the call of nextpage() and its
   return; the first redraw settled `visibility`;
5. read the 64000 bytes at 0xa0000 and the DAC; unmask the interrupt.
Steps 1, 2 and 4 write guest memory: the clock, `lastvisinc`, the state of `rand()`. domovethings()
reads the clock (RECON: PLAYER.C:2904) and the C library rand() (RECON: PLAYER.C:2908), both in
doincrements(), which it reaches through processinput() (RECON: GAME.C:9447, PLAYER.C:4283); no
column of the trace shows either, so the trace of a run that takes frames is compared with the
committed one, which tools/oracle/regen.py checks.
"""
import re
import struct
import zlib

LIST_FIELDS = 2
TICSPERFRAME = 4
VGA = 0xa0000
VGA_BYTES = 64000
READ_BYTES = 2048  # 32 reads of the stub's m packet, the last one past the frame
DAC_BYTES = 768
TIMER_IRQ = 1  # bit of IRQ 0 in the mask of the interrupt controller at port 0x21
RAND_HELD = struct.pack("<I", 1)
DIGITS = re.compile(r"[0-9]+")
PORT_VALUE = re.compile(r"= (0x[0-9a-f]+)")


class Refused(Exception):
    """A line of the list that is refused: line number and reason."""

    def __init__(self, lineno, reason):
        super().__init__("%d: %s" % (lineno, reason))
        self.lineno = lineno
        self.reason = reason


def read_list(path, names):
    """{NAME: [TIC, ...]} of the list at path; names are the corpus's. Raises Refused."""
    with open(path, encoding="utf-8", newline="") as f:
        lines = f.read().split("\n")
    frames = {}
    for lineno, line in enumerate(lines, 1):
        if line == "" or line.startswith("#"):
            continue
        fields = [f for f in line.replace("\t", " ").split(" ") if f]
        if len(fields) != LIST_FIELDS:
            raise Refused(lineno, "%d fields, expected %d" % (len(fields), LIST_FIELDS))
        name, tic = fields
        if name not in names:
            raise Refused(lineno, "no line of tests/corpus.txt is named " + name)
        if not DIGITS.fullmatch(tic):
            raise Refused(lineno, "TIC is not decimal digits: " + tic)
        tics = frames.setdefault(name, [])
        if tics and int(tic) <= tics[-1]:
            raise Refused(lineno, "TIC %s is not above %d, the one before it" % (tic, tics[-1]))
        tics.append(int(tic))
    return frames


def line_of(tic, indexes, dac):
    """`TIC INDEXES PALETTE` of the 64000 indexes and the 768 bytes red, green, blue of the DAC."""
    assert len(indexes) == VGA_BYTES and len(dac) == DAC_BYTES
    bgr = bytearray(DAC_BYTES)
    bgr[0::3] = dac[2::3]
    bgr[1::3] = dac[1::3]
    bgr[2::3] = dac[0::3]
    return "%d %08x %08x" % (tic, zlib.crc32(indexes), zlib.crc32(bytes(bgr)))


class Capture:
    """The frame capture on a stopped guest. g is the stub (dostrace.Rsp), ram the guest's RAM,
    A the addresses, stop_at(addr, tic) runs the guest to the hardware breakpoint at addr."""

    def __init__(self, g, ram, A, stop_at):
        self.g, self.ram, self.A, self.stop_at = g, ram, A, stop_at
        self.imr = None

    def poke(self, addr, data):
        self.g.ok(b"M%x,%x:%s" % (addr, len(data), data.hex().encode()))

    def port(self, text):
        """The value a monitor command `i /b PORT` prints."""
        m = PORT_VALUE.search(self.g.monitor(text))
        if not m:
            raise SystemExit("monitor: no value for " + text)
        return int(m.group(1), 16)

    def hold(self, tic):
        """Steps 1 and 2, at the entry of tic, before domovethings() runs."""
        self.imr = self.port("i /b 0x21")
        self.g.monitor("o /b 0x21 %#x" % (self.imr | TIMER_IRQ))
        lockclock = struct.unpack_from("<i", self.ram, self.A["lockclock"])[0]
        self.poke(self.A["totalclock"], struct.pack("<i", lockclock + TICSPERFRAME))
        self.poke(self.A["lastvisinc"], bytes(4))

    def redraw(self, tic):
        """From the return of nextpage() to its call and its next return."""
        preflip, flipped = b"%x" % self.A["preflip"], b"%x" % self.A["flipped"]
        self.g.ok(b"z1," + flipped + b",1")
        self.g.ok(b"Z1," + preflip + b",1")
        self.stop_at(self.A["preflip"], tic)
        self.g.ok(b"z1," + preflip + b",1")
        self.g.ok(b"Z1," + flipped + b",1")
        self.stop_at(self.A["flipped"], tic)

    def vga(self):
        """The 64000 bytes at 0xa0000, read through the stub in 32 reads of 2048 bytes."""
        data = b""
        for addr in range(VGA, VGA + VGA_BYTES, READ_BYTES):
            reply = self.g.cmd(b"m%x,%x" % (addr, READ_BYTES))
            if len(reply) != 2 * READ_BYTES:
                raise SystemExit("gdbstub: no VGA memory at %#x: %r" % (addr, reply[:8]))
            data += bytes.fromhex(reply.decode())
        return data[:VGA_BYTES]

    def dac(self):
        """The 768 bytes of the DAC, red, green and blue of each entry."""
        self.g.monitor("o /b 0x3c7 0")
        return bytes(self.port("i /b 0x3c9") for _ in range(DAC_BYTES))

    def frame(self, tic):
        """Steps 3 to 5, at the instruction after the entry of tic; the line of the frame.
        Expects the breakpoint at the entry set and leaves it set again."""
        entry, flipped = b"%x" % self.A["domovethings"], b"%x" % self.A["flipped"]
        self.g.ok(b"z1," + entry + b",1")
        self.g.ok(b"Z1," + flipped + b",1")
        self.stop_at(self.A["flipped"], tic)
        self.poke(self.A["rand"], RAND_HELD)
        self.redraw(tic)
        line = line_of(tic, self.vga(), self.dac())
        self.g.monitor("o /b 0x21 %#x" % self.imr)
        self.g.ok(b"z1," + flipped + b",1")
        self.g.ok(b"Z1," + entry + b",1")
        return line
