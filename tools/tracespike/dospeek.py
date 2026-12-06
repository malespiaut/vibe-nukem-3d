#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Debug helper: boot the DOS VM, let it run, and at each listed second dump the
screen, key registers and where the krand signature sits in guest RAM.
Usage: dospeek.py BOOT.IMG CDRIVE_DIR 10,25,45 OUT_PREFIX"""
import mmap, os, re, struct, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dostrace import Rsp, KRAND_RE, LINK, DOMOVE_HEAD

boot, cdrive, secs, outppm = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3].split(',')], sys.argv[4]
ram_path = '/dev/shm/dn3d-peek-%d' % os.getpid()
q = subprocess.Popen([
    'qemu-system-i386', '-accel', 'tcg', '-m', '32',
    '-object', 'memory-backend-file,id=ram,size=32M,mem-path=%s,share=on' % ram_path,
    '-machine', 'pc,memory-backend=ram', '-display', 'none', '-serial', 'none', '-parallel', 'none',
    '-monitor', 'none', '-net', 'none', '-rtc', 'base=1996-12-11T12:00:00,clock=vm',
    '-drive', 'file=%s,format=raw,if=floppy,readonly=on' % boot,
    '-drive', 'file=fat:rw:%s,format=raw,if=ide' % cdrive, '-boot', 'a',
    *(['-drive', 'file=%s,media=cdrom,if=ide,index=2,readonly=on' % os.environ['DN3D_CDROM']] if os.environ.get('DN3D_CDROM') else []), '-S', '-gdb', 'tcp:127.0.0.1:27016'])
try:
    g = Rsp(27016)
    ram = mmap.mmap(os.open(ram_path, os.O_RDONLY), 0, prot=mmap.PROT_READ)
    g.cont()
    last = 0
    for s in secs:
        time.sleep(s - last)
        last = s
        g.interrupt()
        print('t=%ds' % s, g.monitor('screendump %s.%d.ppm' % (outppm, s)).strip())
        regs = g.monitor('info registers')
        print('  ' + ' | '.join(l.strip() for l in regs.splitlines() if re.match(r'\s*(EIP|CS |CR0)', l)))
        for m in KRAND_RE.finditer(ram):
            cd = m.start() - LINK['krand']
            op = struct.unpack('<I', m.group(1))[0]
            dm = LINK['domovethings'] + cd
            print('  krand sig at phys %#x operand %#x (data delta %#x) domove head ok=%s' % (
                m.start(), op, op - LINK['randomseed'], ram[dm:dm + 9] == DOMOVE_HEAD))
        g.cont()
finally:
    q.kill()
    q.wait()
    if os.path.exists(ram_path):
        os.unlink(ram_path)
