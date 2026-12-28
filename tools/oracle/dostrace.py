#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""DOS oracle: run an original DUKE3D.EXE under QEMU, stop at every domovethings() entry and
write one trace line per tic (tools/trace/tracelib.py). Guest RAM is a shared file read while the
VM is stopped; the gdb remote protocol is used only for run control.

  dostrace.py --version 1.5 --map E3L11.MAP --demo DEMO1.DMO --tics 300 --out T.trace

Inputs are read from $DN3D_GAMEFILES/VERSION/c-drive/DUKE3D and, for 1.5 and 1.4, the MODE1/2352
data track named by the .cue in $DN3D_GAMEFILES/VERSION/cd. The install is copied, with
duke3d.cfg beside this file as DUKE3D.CFG, the CD image and the boot floppy into one temporary
directory, which is deleted at exit. QEMU's own temporary files go there too (TMPDIR). Before it
makes the directory, the tool gives SIGTERM and SIGHUP a handler that raises SystemExit; SIGINT is
left to Python, which raises KeyboardInterrupt where the signal is not ignored. The exception is a
best effort to stop the emulator and delete the directory on the way out, and no guarantee. Python
can drop it (raised in a destructor or a callback: the tool goes on) or hang on it (raised inside a
lock of subprocess), and it can come while the directory or the emulator is set up or taken down,
while another signal is handled, or when the tool ends: what is left then, and the exit status, are
not claimed. selftest.sh sends one SIGHUP once the emulator's file ram is there and fails unless the
exit status is not 0, no trace is written and nothing is left. With
--grpcon, GAME.CON and USER.CON of the copy are replaced by the files of those names in its GRP.
With --replay, bytes 5 and 6 of the copy's demo, the volume and the level it plays counted from 0
(RECON: GAME.C:8537 and 8538), bytes 4 and 5 for 1.3D (EXE 1.3D 0x20747, 0x2075b), are set from
--map: E2L3.MAP gives 1 and 2. With --demo-file FILE,
FILE is copied into the copy as the file --demo names (1.3D: below); --demo-file with --replay is
a usage error. The EXE is started with /d and the name --demo gives, except 1.3D: its /d sets
one byte and reads no name (EXE 1.3D 0x1f7ca), and the first demo it plays is DEMO1.DMO (EXE
1.3D 0x206f0, 0x20b58). 1.3D is started with no switch, and the file --demo names, or FILE, is
copied over the copy's DEMO1.DMO; --replay then sets the bytes of that file.
With --script FILE (1.5 only), the script dump of tools/trace/scriptlib.py is written to FILE at
the first stop: the tables the CON compiler filled, read at the addresses of addr/1.5.json.
With --frames TIC,TIC,... and --frames-out FILE, which go together, the frame of each TIC is
taken as tools/oracle/frames.py says, and its line `TIC INDEXES PALETTE` written to FILE when the
run has ended, so a run that dies leaves none. Both are refused with --version 1.3d, and so is a
TIC not below --tics.
With --cfg FILE, FILE is copied as DUKE3D.CFG in place of the duke3d.cfg beside this file.

addr/VERSION.json holds the link-time addresses of each EXE, found by disassembly (LE object
bases: code 0x10000; data 0xd0000 / 0xc0000). head is the first bytes of domovethings(),
head_operand the data address that follows them. preflip and flipped are playback()'s call to
nextpage() and where it returns; rand is the state of the C library rand() (EXE 1.5 0xaa3ef,
EXE 1.4 0xa927f, EXE 1.3D 0x9e875); keydown is KB_KeyDown[]. Those four, the clocks and
lastvisinc serve the frame capture of tools/tracespike/dostrace.py and tools/oracle/frames.py
only. 1.3D has no separate cloud clock and no KB_KeyDown[] entry. The 40 addresses from
actorscrptr to labelcnt in addr/1.5.json are those of the tables of the script dump;
docs/trace-format.md, section "Script dump", names for each the instruction of the EXE whose
operand it is.
"""
import argparse, json, mmap, os, re, shutil, signal, socket, struct, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'trace'))
from tracelib import MAXSPRITES, HIT_MAGICS, HIT_SIZE, canon_ps, trace_line
from scriptlib import SECTIONS, make, startup
from frames import Capture

VERSIONS = ('1.5', '1.4', '1.3d')
CD_VERSIONS = ('1.5', '1.4')   # 1.5 checks for the Atomic CD, 1.4 for either disc
KRAND_RE = re.compile(rb'\x69\x05(....)\x6d\xe8\xa4\x01\x40\xa3\1\xc1\xe8\x10\xc3', re.S)
SECTOR_SIZE, RAW_SECTOR, RAW_DATA = 40, 2352, 16   # ISO: bytes 16..2063 of each 2352-byte sector
CODE_KEYS = ('krand', 'domovethings', 'preflip', 'flipped')
FIRST_DEMO = {'1.3d': 'DEMO1.DMO'}   # the file a version plays first; it reads no name after /d


def load_addr(version):
    with open(os.path.join(HERE, 'addr', version + '.json')) as f:
        t = json.load(f)
    return {k: int(v, 0) if k != 'head' and isinstance(v, str) else v for k, v in t.items()}


class Rsp:
    """gdb remote serial protocol client, no-ack mode."""

    def __init__(self, port):
        for _ in range(100):
            try:
                self.s = socket.create_connection(('127.0.0.1', port))
                break
            except OSError:
                time.sleep(0.1)
        else:
            raise SystemExit('cannot connect to qemu gdbstub')
        self.buf = b''
        self.cmd(b'QStartNoAckMode')
        self.s.sendall(b'+')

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

    def ok(self, data):
        if self.cmd(data) != b'OK':
            raise SystemExit('gdbstub refused %r' % data)

    def monitor(self, text):
        self.send(b'qRcmd,' + text.encode().hex().encode())
        out = b''
        while True:
            r = self.recv(30)
            if r.startswith(b'O') and r != b'OK':
                out += bytes.fromhex(r[1:].decode())
            else:
                return out.decode(errors='replace')

    def interrupt(self):
        self.s.sendall(b'\x03')
        return self.recv(30)


def grp_file(grp_path, name):
    with open(grp_path, 'rb') as f:
        d = f.read()
    if d[:12] != b'KenSilverman':
        raise SystemExit('%s: not a GRP' % grp_path)
    n = struct.unpack_from('<I', d, 12)[0]
    off = 16 + 16 * n
    for i in range(n):
        nm = d[16 + 16 * i: 28 + 16 * i].rstrip(b'\0').decode()
        size = struct.unpack_from('<I', d, 28 + 16 * i)[0]
        if nm.upper() == name.upper():
            return d[off:off + size]
        off += size
    raise SystemExit('%s not in GRP' % name)


def set_map(demo_path, map_name, version):
    """Make the demo at demo_path play map_name, ExLy.MAP: bytes 5 and 6 become x-1 and y-1,
    bytes 4 and 5 for version 1.3d, whose header has no version byte."""
    m = re.fullmatch(r'E(\d+)L(\d+)\.MAP', map_name, re.I)
    if not m:
        raise SystemExit('--replay: %s is not ExLy.MAP' % map_name)
    with open(demo_path, 'r+b') as f:
        f.seek(4 if version == '1.3d' else 5)   # EXE 1.3D 0x20747: the volume is byte 4
        f.write(bytes([int(m.group(1)) - 1, int(m.group(2)) - 1]))


def map_counts(m):
    numsectors = struct.unpack_from('<H', m, 20)[0]
    numwalls = struct.unpack_from('<H', m, 22 + numsectors * SECTOR_SIZE)[0]
    return numsectors, numwalls


def data_track(cd_dir):
    """The .bin file of the MODE1/2352 track in the one .cue of cd_dir."""
    cues = [n for n in os.listdir(cd_dir) if n.lower().endswith('.cue')]
    if len(cues) != 1:
        raise SystemExit('%s: expected one .cue, found %d' % (cd_dir, len(cues)))
    current = None
    with open(os.path.join(cd_dir, cues[0]), errors='replace') as f:
        for line in f:
            m = re.match(r'\s*FILE\s+"(.+)"', line)
            if m:
                current = m.group(1)
            if re.match(r'\s*TRACK\s+\d+\s+MODE1/2352', line) and current:
                return os.path.join(cd_dir, current)
    raise SystemExit('%s: no MODE1/2352 track' % cues[0])


def make_iso(bin_path, iso_path):
    with open(bin_path, 'rb') as src, open(iso_path, 'wb') as dst:
        while True:
            block = src.read(RAW_SECTOR * 512)
            if not block:
                break
            if len(block) % RAW_SECTOR:
                raise SystemExit('%s: not whole 2352-byte sectors' % bin_path)
            dst.write(b''.join(block[o + RAW_DATA:o + RAW_DATA + 2048]
                               for o in range(0, len(block), RAW_SECTOR)))


def make_boot(boot, dst, demo):
    """Private copy of the floppy whose FDAUTO.BAT passes /dDEMO to DUKE3D.EXE, or no switch
    when demo is None."""
    shutil.copyfile(boot, dst)
    bat = subprocess.run(['mtype', '-i', dst, '::FDAUTO.BAT'], capture_output=True,
                         check=True).stdout
    if bat.count(b'DUKE3D.EXE') != 1:
        raise SystemExit('%s: FDAUTO.BAT does not start DUKE3D.EXE once' % boot)
    if demo is not None:
        bat = bat.replace(b'DUKE3D.EXE', b'DUKE3D.EXE /d' + demo.encode())
    subprocess.run(['mcopy', '-o', '-i', dst, '-', '::FDAUTO.BAT'], input=bat, check=True)


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def find_game(g, ram, link, deadline):
    """Run until the EXE is loaded and relocated; return (code delta, data delta)."""
    head = bytes.fromhex(link['head'])
    g.send(b'c')
    while time.time() < deadline:
        time.sleep(2)
        g.interrupt()
        m = KRAND_RE.search(ram)
        if m:
            code_delta = m.start() - link['krand']
            data_delta = struct.unpack('<I', m.group(1))[0] - link['randomseed']
            dm = link['domovethings'] + code_delta
            # Loaded but not yet fixed up looks the same except for operands: require that
            # domovethings' first operand agrees with krand's data delta.
            operand = struct.unpack_from('<I', ram, dm + len(head))[0]
            if (ram[dm:dm + len(head)] == head and data_delta > 0
                    and operand == link['head_operand'] + data_delta):
                return code_delta, data_delta
        g.send(b'c')
    raise SystemExit('game code not found in guest RAM before the timeout')


def write_script(ram, A, path):
    """Write the script dump of the guest's memory to path."""
    def read(name, offset, size):
        return ram[A[name] + offset:A[name] + offset + size]
    tables = {name: read(name, 0, entries * size) for name, entries, size in SECTIONS
              if name != 'startup'}
    tables['startup'] = startup(read)
    with open(path, 'wb') as f:
        f.write(make(A['script'], tables))


def trace_run(g, ram, a, link, deltas, counts, raw):
    """Stop at domovethings() a.tics times; return the trace lines."""
    A = {k: v + (deltas[0] if k in CODE_KEYS else deltas[1])
         for k, v in link.items() if k not in ('head', 'ps_size', 'magic')}
    numsectors, numwalls = counts
    words = HIT_MAGICS[link['magic']]
    entry = A['domovethings']
    if ram[entry] != 0x53:   # push ebx
        raise SystemExit('domovethings() does not start with push ebx')
    # Two alternating hardware breakpoints: A at the entry, B one instruction later (the entry is a
    # 1-byte push). Resuming on A by single-stepping is wrong: when an interrupt is pending the
    # step lands in its handler, the handler returns to A and the same tic is recorded twice.
    bp_a, bp_b = b'%x' % entry, b'%x' % (entry + 1)

    def stop_at(addr, tic):
        if time.time() > a.deadline:
            raise SystemExit('timeout at tic %d' % tic)
        g.send(b'c')
        g.recv(120)
        eip = struct.unpack_from('<I', bytes.fromhex(g.cmd(b'g')[64:72].decode()))[0]
        if eip != addr:
            raise SystemExit('stopped at %#x, expected %#x (tic %d)' % (eip, addr, tic))

    lines = []
    capture = Capture(g, ram, A, stop_at)
    g.ok(b'Z1,' + bp_a + b',1')
    for tic in range(a.tics):
        stop_at(entry, tic)
        if tic == 0 and a.script:
            write_script(ram, A, a.script)
        seed = struct.unpack_from('<I', ram, A['randomseed'])[0]
        ps = ram[A['ps']:A['ps'] + link['ps_size']]
        spr = ram[A['sprite']:A['sprite'] + MAXSPRITES * 44]
        sec = ram[A['sector']:A['sector'] + numsectors * SECTOR_SIZE]
        wal = ram[A['wall']:A['wall'] + numwalls * 32]
        hit = ram[A['hittype']:A['hittype'] + MAXSPRITES * HIT_SIZE]
        lines.append(trace_line(tic, seed, [canon_ps(ps)], spr, sec, wal, hit, A['script'], words))
        if raw:   # the record of tools/tracespike/raw2trace.py
            raw.write(struct.pack('<7I', link['magic'], seed, numsectors, numwalls, 1,
                                  a.tics - tic - 1, A['script']))
            raw.write(ps + spr + sec + wal + hit)
        if tic in a.frames:
            capture.hold(tic)
        g.ok(b'z1,' + bp_a + b',1')
        g.ok(b'Z1,' + bp_b + b',1')
        stop_at(entry + 1, tic)
        g.ok(b'z1,' + bp_b + b',1')
        g.ok(b'Z1,' + bp_a + b',1')
        if tic in a.frames:
            a.frame_lines.append(capture.frame(tic))
        if tic % 100 == 99:
            print('tic %d' % (tic + 1), file=sys.stderr)
    return lines


def qemu_cmd(tmp, boot, cdrive, iso, port):
    cmd = ['qemu-system-i386', '-accel', 'tcg', '-m', '32',
           '-object', 'memory-backend-file,id=ram,size=32M,mem-path=%s,share=on'
           % os.path.join(tmp, 'ram'),
           '-machine', 'pc,memory-backend=ram', '-display', 'none', '-serial', 'none',
           '-parallel', 'none', '-monitor', 'none', '-net', 'none',
           '-rtc', 'base=1996-12-11T12:00:00,clock=vm',
           '-drive', 'file=%s,format=raw,if=floppy,readonly=on' % boot,
           '-drive', 'file=fat:rw:%s,format=raw,if=ide' % cdrive, '-boot', 'a']
    if iso:
        cmd += ['-drive', 'file=%s,media=cdrom,if=ide,index=2,readonly=on' % iso]
    return cmd + ['-S', '-gdb', 'tcp:127.0.0.1:%d' % port]


def prepare(a, tmp):
    """Copy the inputs into tmp; return (boot, cdrive, iso, sector and wall counts)."""
    src = os.path.join(a.gamefiles, a.version, 'c-drive', 'DUKE3D')
    cdrive = os.path.join(tmp, 'c')
    shutil.copytree(src, os.path.join(cdrive, 'DUKE3D'))
    shutil.copyfile(a.cfg, os.path.join(cdrive, 'DUKE3D', 'DUKE3D.CFG'))
    if a.grpcon:   # the EXE reads GAME.CON and USER.CON beside it before the GRP's own
        for name in ('GAME.CON', 'USER.CON'):
            with open(os.path.join(cdrive, 'DUKE3D', name), 'wb') as f:
                f.write(grp_file(os.path.join(cdrive, 'DUKE3D', 'DUKE3D.GRP'), name))
    played = FIRST_DEMO.get(a.version, a.demo)
    if a.demo_file:
        shutil.copyfile(a.demo_file, os.path.join(cdrive, 'DUKE3D', played))
    elif played.upper() != a.demo.upper():
        shutil.copyfile(os.path.join(src, a.demo), os.path.join(cdrive, 'DUKE3D', played))
    if a.replay:
        set_map(os.path.join(cdrive, 'DUKE3D', played), a.map, a.version)
    counts = map_counts(grp_file(os.path.join(src, 'DUKE3D.GRP'), a.map))
    boot = os.path.join(tmp, 'boot.img')
    make_boot(a.boot, boot, None if a.version in FIRST_DEMO else a.demo)
    iso = None
    if a.version in CD_VERSIONS:
        iso = os.path.join(tmp, 'cd.iso')
        make_iso(data_track(os.path.join(a.gamefiles, a.version, 'cd')), iso)
    return boot, cdrive, iso, counts


def run(a, tmp, raw):
    link = load_addr(a.version)
    boot, cdrive, iso, counts = prepare(a, tmp)
    port = free_port()
    env = dict(os.environ, TMPDIR=tmp)
    q = subprocess.Popen(qemu_cmd(tmp, boot, cdrive, iso, port), env=env)
    try:
        g = Rsp(port)
        fd = os.open(os.path.join(tmp, 'ram'), os.O_RDONLY)
        ram = mmap.mmap(fd, 0, prot=mmap.PROT_READ)
        os.close(fd)
        t0 = time.time()
        deltas = find_game(g, ram, link, min(a.deadline, t0 + a.boot_timeout))
        cr0 = re.search(r'CR0=([0-9a-f]+)', g.monitor('info registers'))
        if not cr0 or int(cr0.group(1), 16) & 0x80000000:
            raise SystemExit('paging is on or CR0 unreadable: linear != physical')
        print('found after %.0fs: code delta %#x data delta %#x sectors=%d walls=%d' % (
            time.time() - t0, deltas[0], deltas[1], counts[0], counts[1]), file=sys.stderr)
        t1 = time.time()
        lines = trace_run(g, ram, a, link, deltas, counts, raw)
        print('%d tics in %.0fs' % (len(lines), time.time() - t1), file=sys.stderr)
        ram.close()
        return lines
    finally:
        q.kill()
        q.wait()


def main():
    ap = argparse.ArgumentParser(description='Trace an original DUKE3D.EXE playing a demo.')
    ap.add_argument('--version', default='1.5', choices=VERSIONS)
    ap.add_argument('--map', required=True, help='map the demo plays, e.g. E3L11.MAP')
    ap.add_argument('--demo', required=True, help='demo file in the install, e.g. DEMO1.DMO')
    ap.add_argument('--tics', type=int, required=True, help='number of tics to trace')
    ap.add_argument('--out', required=True, help='trace file to write')
    ap.add_argument('--grpcon', action='store_true',
                    help="replace GAME.CON and USER.CON of the install's copy by the GRP's own")
    ap.add_argument('--replay', action='store_true',
                    help="make the copy's demo play --map: bytes 5 and 6 (1.3D: 4 and 5) set "
                         "from it")
    ap.add_argument('--cfg', default=os.path.join(HERE, 'duke3d.cfg'),
                    help="file copied into the install's copy as DUKE3D.CFG")
    ap.add_argument('--demo-file',
                    help="file copied into the install's copy as the file --demo names "
                         "(1.3D: as DEMO1.DMO)")
    ap.add_argument('--script', help='write the script dump of the first stop here (1.5 only)')
    ap.add_argument('--frames',
                    help='take the frame at the entry of each of these tics, TIC,TIC,...')
    ap.add_argument('--frames-out', help='file the lines of --frames are written to')
    ap.add_argument('--raw', help='also write the raw state stream here (large; for debugging)')
    ap.add_argument('--boot', default=os.path.join(HERE, '..', '..', 'build', 'boot.img'),
                    help='boot floppy of tools/oracle/mkboot.sh (default build/boot.img)')
    ap.add_argument('--gamefiles', default=os.environ.get('DN3D_GAMEFILES'),
                    help='default $DN3D_GAMEFILES')
    ap.add_argument('--boot-timeout', type=int, default=240, help='seconds until the game runs')
    ap.add_argument('--timeout', type=int, default=3600, help='seconds for the whole run')
    a = ap.parse_args()
    if not a.gamefiles:
        ap.error('DN3D_GAMEFILES is not set and --gamefiles is not given')
    if a.tics < 1:
        ap.error('--tics must be at least 1')
    if a.demo_file and a.replay:
        ap.error('--demo-file and --replay exclude each other')
    if a.script and a.version != '1.5':
        ap.error('--script needs --version 1.5')
    if (a.frames is None) != (a.frames_out is None):
        ap.error('--frames and --frames-out go together')
    if a.frames is not None and a.version == '1.3d':
        ap.error('--frames needs --version 1.5 or 1.4')
    if a.frames is not None and not re.fullmatch('[0-9]+(,[0-9]+)*', a.frames):
        ap.error('--frames: not a list of tics: %s' % a.frames)
    a.frames = {int(t) for t in a.frames.split(',')} if a.frames else set()
    if a.frames and max(a.frames) >= a.tics:
        ap.error('--frames: tic %d is not below --tics' % max(a.frames))
    a.frame_lines = []
    a.deadline = time.time() + a.timeout
    for sig in (signal.SIGTERM, signal.SIGHUP):   # still clean up
        signal.signal(sig, lambda *_: sys.exit('dostrace: terminated'))
    with tempfile.TemporaryDirectory(prefix='dn3d-oracle-') as tmp:
        raw = open(a.raw, 'wb') if a.raw else None
        try:
            lines = run(a, tmp, raw)
        finally:
            if raw:
                raw.close()
    with open(a.out, 'w') as f:
        f.write(''.join(line + '\n' for line in lines))
    if a.frames_out is not None:
        with open(a.frames_out, 'w') as f:
            f.write(''.join(line + '\n' for line in a.frame_lines))


if __name__ == '__main__':
    main()
