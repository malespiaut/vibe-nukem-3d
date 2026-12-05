#!/usr/bin/env python3
"""Feasibility spike: run the original DOS DUKE3D.EXE (Atomic 1.5) under QEMU,
stop at every domovethings() entry and write the raw simulation state per tic.

Guest RAM is a shared file, so state is read straight out of it while the VM
is stopped at the breakpoint; gdb remote protocol is used only for run control.

shortcut: addresses below are for the 1.5 EXE (sha1 f0dc7f1c...) only, found by
disassembly; a real tool takes them from a per-version table.
"""
import argparse, mmap, os, re, socket, struct, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'trace'))
from tracelib import MAXSPRITES

# Link-time addresses per EXE, found by disassembly (LE object bases: code 0x10000; data 0xd0000 / 0xc0000).
# head = first bytes of domovethings(); head_operand = the data address that follows them (connecthead in 1.5).
VERSIONS = {
    '1.5': dict(krand=0x76455, domovethings=0x24d10, randomseed=0x2a8ec4, head_operand=0x2c5f10,
                sprite=0x2258a4, wall=0x251aa4, sector=0x29d2a4, ps=0x155bd8,
                hittype=0xf0888, script=0x13f0e8,
                totalclock=0x2aa1ac, lockclock=0x185ce8, lastvisinc=0x18c200, cloudtotalclock=0xd8374,
                preflip=0x239f6, flipped=0x239fb, keydown=0x327080,   # playback()'s call to nextpage() and where it returns
                rand=0xe25a4,   # state of the C library rand(), EXE 1.5 0xaa3ef
                head='53 51 52 56 57 55 66 8b 15', ps_size=911, magic=0x32525444),
    '1.4': dict(krand=0x755ee, domovethings=0x248a0, randomseed=0x29c7c8, head_operand=0x2b853c,
                sprite=0x2189e4, wall=0x2459e4, sector=0x290ce4, ps=0x158aa8,
                hittype=0xee8c8, script=0x13d128,
                totalclock=0x29c7d8, lockclock=0x183d24, lastvisinc=0x18a240, cloudtotalclock=0xd83c4,
                preflip=0x23586, flipped=0x2358b, keydown=0x3196b0, rand=0xe25e4,   # rand() is EXE 1.4 0xa927f
                head='53 51 52 56 57 55 66 8b 15', ps_size=911, magic=0x32525444),   # same record layout as 1.5
    '1.3d': dict(krand=0x6c241, domovethings=0x22170, randomseed=0x251998, head_operand=0x14dde0,
                 sprite=0x1cdbc0, wall=0x1fabc0, sector=0x245ec0, ps=0x11bd30,
                 hittype=0xdd798, script=0x106300,
                 totalclock=0x2519a8, lockclock=0x14c5a4, lastvisinc=0x14f700,   # no separate cloud clock found in this EXE
                 preflip=0x20ee0, flipped=0x20ee5, rand=0xd1898,   # rand() is EXE 1.3D 0x9e875
                 head='53 51 52 56 57 55 66 c7 05', ps_size=1362, magic=0x48335444),
}
LINK = VERSIONS['1.5']
DOMOVE_HEAD = bytes.fromhex(LINK['head'])
RAND_HELD = struct.pack('<I', 1)
KRAND_RE = re.compile(rb'\x69\x05(....)\x6d\xe8\xa4\x01\x40\xa3\1\xc1\xe8\x10\xc3', re.S)


class Rsp:
    def __init__(self, port):
        for _ in range(100):
            try:
                self.s = socket.create_connection(('127.0.0.1', port)); break
            except OSError:
                time.sleep(0.1)
        else:
            raise SystemExit('cannot connect to qemu gdbstub')
        self.buf = b''
        self.cmd(b'QStartNoAckMode'); self.s.sendall(b'+')

    def send(self, data):
        self.s.sendall(b'$' + data + b'#' + (b'%02x' % (sum(data) & 255)))

    def recv(self, timeout=None):
        self.s.settimeout(timeout)
        while True:
            m = re.search(rb'\$([^#]*)#..', self.buf, re.S)
            if m:
                self.buf = self.buf[m.end():]
                return m.group(1)
            chunk = self.s.recv(65536)
            if not chunk:
                raise SystemExit('gdbstub closed')
            self.buf += chunk

    def cmd(self, data, timeout=30):
        self.send(data)
        return self.recv(timeout)

    def monitor(self, text):
        self.send(b'qRcmd,' + text.encode().hex().encode())
        out = b''
        while True:
            r = self.recv(30)
            if r.startswith(b'O') and r != b'OK':
                out += bytes.fromhex(r[1:].decode())
            else:
                return out.decode(errors='replace')

    def cont(self):
        self.send(b'c')

    def interrupt(self):
        self.s.sendall(b'\x03')
        return self.recv(30)

    def wait_stop(self, timeout):
        return self.recv(timeout)


def grp_file(grp_path, name):
    d = open(grp_path, 'rb').read()
    assert d[:12] == b'KenSilverman'
    n = struct.unpack_from('<I', d, 12)[0]
    off = 16 + 16 * n
    for i in range(n):
        nm = d[16 + 16 * i: 28 + 16 * i].rstrip(b'\0').decode()
        size = struct.unpack_from('<I', d, 28 + 16 * i)[0]
        if nm.upper() == name.upper():
            return d[off:off + size]
        off += size
    raise SystemExit('%s not in GRP' % name)


def map_counts(m):
    numsectors = struct.unpack_from('<H', m, 20)[0]
    o = 22 + numsectors * 40
    numwalls = struct.unpack_from('<H', m, o)[0]
    return numsectors, numwalls


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--boot', required=True)
    ap.add_argument('--cdrive', required=True, help='directory exposed as C: (contains DUKE3D/)')
    ap.add_argument('--map', required=True, help='map the demo plays, e.g. E3L11.MAP')
    ap.add_argument('--out', required=True, help='raw state stream (see raw2trace.py)')
    ap.add_argument('--tics', type=int, default=0, help='stop after this many tics (0 = until demo changes)')
    ap.add_argument('--args', default='', help='DUKE3D.EXE command line, e.g. /dDEMO2.DMO')
    ap.add_argument('--version', default='1.5', choices=sorted(VERSIONS))
    ap.add_argument('--port', type=int, default=27015)
    ap.add_argument('--boot-timeout', type=int, default=240)
    ap.add_argument('--snapshot', default='', help='TIC:PATH, write all guest RAM to PATH at that tic')
    ap.add_argument('--frames', default='', help='PREFIX:TIC[,TIC...], save the frame drawn right after each of these tics '
                    'as PREFIX.TIC.vga (320x200 palette indexes) and PREFIX.TIC.ppm (what QEMU displays)')
    ap.add_argument('--menu-frame', help='PREFIX:CLOCK for a run with no demo to play (e.g. --args /dNONE.DMO): write the '
                    'main menu over its background, drawn with totalclock held at CLOCK, to PREFIX.menu.vga and .ppm')
    ap.add_argument('--frame-key', default='', help="scan codes marked as pressed in the game's KB_KeyDown[], one before each "
                    'redraw, then the frame is captured: 1 opens the menu, 1,80,28 is Escape, Down, Enter. QEMU drops '
                    'sendkey while the guest is stopped, hence the direct write')
    ap.add_argument('--qemu-args', default='', help="extra QEMU arguments, e.g. '-audiodev none,id=snd -device sb16,audiodev=snd'")
    a = ap.parse_args()
    LINK = VERSIONS[a.version]; DOMOVE_HEAD = bytes.fromhex(LINK['head']); PS_SIZE = LINK['ps_size']

    if a.args:   # boot from a private copy of the floppy whose FDAUTO.BAT passes the arguments
        boot = '/dev/shm/dn3d-boot-%d.img' % os.getpid()
        open(boot, 'wb').write(open(a.boot, 'rb').read())
        bat = subprocess.run(['mtype', '-i', boot, '::FDAUTO.BAT'], capture_output=True, check=True).stdout
        bat = bat.replace(b'DUKE3D.EXE', b'DUKE3D.EXE ' + a.args.encode())
        subprocess.run(['mcopy', '-o', '-i', boot, '-', '::FDAUTO.BAT'], input=bat, check=True)
        a.boot = boot
    numsectors, numwalls = map_counts(grp_file(os.path.join(a.cdrive, 'DUKE3D', 'DUKE3D.GRP'), a.map))
    ram_path = '/dev/shm/dn3d-ram-%d' % os.getpid()
    q = subprocess.Popen([
        'qemu-system-i386', '-accel', 'tcg', '-m', '32',
        '-object', 'memory-backend-file,id=ram,size=32M,mem-path=%s,share=on' % ram_path,
        '-machine', 'pc,memory-backend=ram', '-display', 'none', '-serial', 'none', '-parallel', 'none',
        '-monitor', 'none', '-net', 'none', '-rtc', 'base=1996-12-11T12:00:00,clock=vm',
        '-drive', 'file=%s,format=raw,if=floppy,readonly=on' % a.boot,
        '-drive', 'file=fat:rw:%s,format=raw,if=ide' % a.cdrive, '-boot', 'a',
        *(['-drive', 'file=%s,media=cdrom,if=ide,index=2,readonly=on' % os.environ['DN3D_CDROM']] if os.environ.get('DN3D_CDROM') else []),
        *a.qemu_args.split(), '-S', '-gdb', 'tcp:127.0.0.1:%d' % a.port])
    try:
        g = Rsp(a.port)
        ram = mmap.mmap(os.open(ram_path, os.O_RDONLY), 0, prot=mmap.PROT_READ)
        g.cont()
        t0 = time.time(); delta = None
        while time.time() - t0 < a.boot_timeout:
            time.sleep(2)
            g.interrupt()
            m = KRAND_RE.search(ram)
            if m:
                code_delta = m.start() - LINK['krand']
                data_delta = struct.unpack('<I', m.group(1))[0] - LINK['randomseed']
                dm = LINK['domovethings'] + code_delta
                # Loaded but not yet fixed up looks the same except for operands: require that
                # domovethings' first operand (connecthead) agrees with krand's data delta.
                connecthead = struct.unpack_from('<I', ram, dm + len(DOMOVE_HEAD))[0]
                if (ram[dm:dm + len(DOMOVE_HEAD)] == DOMOVE_HEAD and data_delta > 0
                        and connecthead == LINK['head_operand'] + data_delta):
                    delta = (code_delta, data_delta); break
            g.cont()
        if delta is None:
            raise SystemExit('game code not found in guest RAM after %ds' % a.boot_timeout)
        cr0 = re.search(r'CR0=([0-9a-f]+)', g.monitor('info registers'))
        paging = bool(int(cr0.group(1), 16) & 0x80000000) if cr0 else None
        print('found after %.0fs: code delta %#x data delta %#x paging=%s sectors=%d walls=%d' % (
            time.time() - t0, delta[0], delta[1], paging, numsectors, numwalls), file=sys.stderr)
        if paging:
            raise SystemExit('paging is on: linear != physical, page walk not implemented')
        A = {k: v + (delta[0] if k in ('krand', 'domovethings', 'preflip', 'flipped') else delta[1]) for k, v in LINK.items() if k not in ('head', 'ps_size', 'magic')}
        # Two alternating hardware breakpoints: A at the entry, B one instruction later (the entry is a
        # 1-byte push). Resuming on A by single-stepping is wrong: when an interrupt is pending the step
        # lands in its handler, the handler returns to A and the same tic is recorded twice.
        assert ram[A['domovethings']] == 0x53
        bp_a, bp_b = b'%x' % A['domovethings'], b'%x' % (A['domovethings'] + 1)
        def stop_at(addr):
            g.cont()
            g.wait_stop(120)
            eip = struct.unpack_from('<I', bytes.fromhex(g.cmd(b'g')[64:72].decode()))[0]
            if eip != addr:
                raise SystemExit('stopped at %#x, expected %#x (tic %d)' % (eip, addr, tic))
        assert g.cmd(b'Z1,' + bp_a + b',1') == b'OK'
        frames = {int(t) for t in a.frames.split(':', 1)[1].split(',')} if a.frames else set()
        keys = [int(k) for k in a.frame_key.split(',')] if a.frame_key else []
        tic = 0; t1 = time.time()
        poke = lambda addr, data: g.cmd(b'M%x,%x:%s' % (addr, len(data), data.hex().encode())) == b'OK' or sys.exit('poke failed')
        bp_p, bp_f = b'%x' % A['preflip'], b'%x' % A['flipped']
        def redraw():   # from the end of one frame to the end of the next
            assert g.cmd(b'z1,' + bp_f + b',1') == b'OK' and g.cmd(b'Z1,' + bp_p + b',1') == b'OK'
            stop_at(A['preflip'])
            assert g.cmd(b'z1,' + bp_p + b',1') == b'OK' and g.cmd(b'Z1,' + bp_f + b',1') == b'OK'
            stop_at(A['flipped'])
        def capture(base):
            g.monitor('pmemsave 0xa0000 64000 "%s.vga"' % base)
            g.monitor('screendump %s.ppm' % base)
            # Where the game keeps the frame it copied to the screen (the span loops align on pixel addresses).
            print('%s: frame buffer at %#x' % (os.path.basename(base), ram.find(open(base + '.vga', 'rb').read())), file=sys.stderr)
        if a.menu_frame:
            # No demo to play: the game sits in the main menu over its background and no tic runs. Hold the clock
            # at the given value from the first frame on, then capture as for a tic.
            base, clock = a.menu_frame.rsplit(':', 1)
            assert g.cmd(b'z1,' + bp_a + b',1') == b'OK' and g.cmd(b'Z1,' + bp_f + b',1') == b'OK'
            stop_at(A['flipped'])
            imr = int(re.search(r'= (0x[0-9a-f]+)', g.monitor('i /b 0x21')).group(1), 16)
            g.monitor('o /b 0x21 %#x' % (imr | 1))
            poke(A['totalclock'], struct.pack('<i', int(clock)))
            for k in (keys or [None]) + [None]:
                if k is not None:
                    poke(A['keydown'] + k, b'\1')
                redraw()
            capture(base + '.menu')
            return
        out = open(a.out, 'wb')
        while True:
            stop_at(A['domovethings'])
            seed = struct.unpack_from('<I', ram, A['randomseed'])[0]
            ps = ram[A['ps']:A['ps'] + PS_SIZE]
            spr = ram[A['sprite']:A['sprite'] + MAXSPRITES * 44]
            sec = ram[A['sector']:A['sector'] + numsectors * 40]
            wal = ram[A['wall']:A['wall'] + numwalls * 32]
            if a.snapshot and tic == int(a.snapshot.split(':')[0]):
                open(a.snapshot.split(':', 1)[1], 'wb').write(ram[:])
            # Same raw record as the port's DN3D_TRACE dump; raw2trace.py turns either into a trace.
            out.write(struct.pack('<6I', LINK['magic'], seed, numsectors, numwalls, 1, a.tics - tic - 1 if a.tics else 0))
            if 'hittype' in A:   # only where the addresses are known: the record gains script[]'s address and hittype[]
                out.write(struct.pack('<I', A['script']))
            out.write(ps + spr + sec + wal)
            if 'hittype' in A:
                out.write(ram[A['hittype']:A['hittype'] + MAXSPRITES * 71])
            if tic in frames:
                # Hold the game clock at this tic's boundary, so the frame that follows is drawn with interpolation 0
                # whatever the speed of the emulator: mask the timer interrupt, make this tic due and the next one not.
                imr = int(re.search(r'= (0x[0-9a-f]+)', g.monitor('i /b 0x21')).group(1), 16)
                g.monitor('o /b 0x21 %#x' % (imr | 1))
                due = struct.unpack_from('<i', ram, A['lockclock'])[0] + 4
                poke(A['totalclock'], struct.pack('<i', due))
                if keys:   # e.g. 1 (Escape): the frame then shows the menu over the demo
                    poke(A['keydown'] + keys[0], b'\1')
                # What a frame shows beyond the simulation state depends on the frames drawn before it. Reset that:
                # no muzzle-flash fade in progress, clouds not moved and not due to move.
                poke(A['lastvisinc'], bytes(4))
                if 'cloudtotalclock' in A:
                    poke(A['cloudtotalclock'], struct.pack('<i', due))
                for o in range(0, numsectors * 40, 40):
                    if struct.unpack_from('<h', sec, o + 16)[0] == 79:   # CLOUDYSKIES ceiling
                        poke(A['sector'] + o + 22, bytes(2))
            assert g.cmd(b'z1,' + bp_a + b',1') == b'OK' and g.cmd(b'Z1,' + bp_b + b',1') == b'OK'
            stop_at(A['domovethings'] + 1)
            assert g.cmd(b'z1,' + bp_b + b',1') == b'OK' and g.cmd(b'Z1,' + bp_a + b',1') == b'OK'
            if tic in frames:
                # The clock is held, so no tic runs and the game redraws the same state. Take the second frame:
                # the first one leaves the per-frame state (visibility, dispicnum) as this state alone decides it.
                assert g.cmd(b'z1,' + bp_a + b',1') == b'OK' and g.cmd(b'Z1,' + bp_f + b',1') == b'OK'
                stop_at(A['flipped'])
                for k in keys[1:] + [None]:   # one redraw per remaining key, then the one that is captured
                    if k is not None:
                        poke(A['keydown'] + k, b'\1')
                    # Drawing calls the C library rand(), e.g. for the chaingun's jitter (2003: PLAYER.C:1524), and
                    # its state depends on how many frames were drawn so far. Start each redraw from the same state.
                    poke(A['rand'], RAND_HELD)
                    redraw()
                capture('%s.%d' % (a.frames.split(':')[0], tic))
                g.monitor('o /b 0x21 %#x' % imr)
                assert g.cmd(b'z1,' + bp_f + b',1') == b'OK' and g.cmd(b'Z1,' + bp_a + b',1') == b'OK'
            tic += 1
            if tic % 100 == 0:
                out.flush()
            if a.tics and tic >= a.tics:
                break
        out.close()
        print('%d tics in %.0fs' % (tic, time.time() - t1), file=sys.stderr)
    finally:
        q.terminate()   # not kill: QEMU then writes out what is left of its -D log
        try:
            q.wait(10)
        except subprocess.TimeoutExpired:
            q.kill(); q.wait()
        if a.args:
            os.remove(a.boot)   # the private floppy copy made above
        if os.path.exists(ram_path):
            os.unlink(ram_path)


if __name__ == '__main__':
    main()
