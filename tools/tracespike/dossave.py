#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Make the DOS game write a savegame: boot it into a level, press F2, Enter, a name, Enter, and leave GAME0.SAV on
# the disk image. The guest runs freely (no breakpoints), so QEMU accepts the keys.
# Usage: dossave.py BOOT.IMG DISK.IMG CDROM.ISO|- SHOT_PREFIX "/v1 /l1"
#
# The disk must be an image: QEMU's directory-backed drive (fat:rw:) aborts when the guest creates a file.
#   truncate -s 128M c15.img && printf 'label: dos\nstart=63, type=e, bootable\n' | sfdisk -q c15.img
#   mformat -i c15.img@@32256 -T 262080 -h 16 -s 63 -H 63 :: && mmd -i c15.img@@32256 ::DUKE3D
#   mcopy -i c15.img@@32256 c15/DUKE3D/* ::DUKE3D/        # afterwards: mcopy -i c15.img@@32256 ::DUKE3D/GAME0.SAV .
import json, os, socket, subprocess, sys, time

# Seconds to wait, then a key (QEMU key name) or "shot" for a screen dump to check the step by eye.
STEPS = '66:f2,3:shot,1:ret,3:shot,1:a,2:shot,1:ret,8:shot'
KEY_HOLD_MS = 300   # the game samples the keyboard once per frame

def main():
    boot_src, disk, cdrom, prefix, args = sys.argv[1:6]

    # Private copy of the floppy whose FDAUTO.BAT passes the arguments.
    boot = '/dev/shm/dn3d-boot-%d.img' % os.getpid()
    open(boot, 'wb').write(open(boot_src, 'rb').read())
    bat = subprocess.run(['mtype', '-i', boot, '::FDAUTO.BAT'], capture_output=True, check=True).stdout
    bat = bat.replace(b'DUKE3D.EXE', b'DUKE3D.EXE ' + args.encode())
    subprocess.run(['mcopy', '-o', '-i', boot, '-', '::FDAUTO.BAT'], input=bat, check=True)

    sock = prefix + '.qmp'
    q = subprocess.Popen([
        'qemu-system-i386', '-accel', 'tcg', '-m', '32', '-display', 'none', '-serial', 'none', '-parallel', 'none',
        '-monitor', 'none', '-net', 'none', '-rtc', 'base=1996-12-11T12:00:00,clock=vm',
        '-drive', 'file=%s,format=raw,if=floppy,readonly=on' % boot,
        '-drive', 'file=%s,format=raw,if=ide' % disk, '-boot', 'a',
        *(['-drive', 'file=%s,media=cdrom,if=ide,index=2,readonly=on' % cdrom] if cdrom != '-' else []),
        '-qmp', 'unix:%s,server=on,wait=off' % sock])
    try:
        for _ in range(100):
            if os.path.exists(sock):
                break
            time.sleep(0.1)
        s = socket.socket(socket.AF_UNIX); s.connect(sock); f = s.makefile('rw')

        def qmp(cmd, **kw):
            f.write(json.dumps({'execute': cmd, 'arguments': kw} if kw else {'execute': cmd}) + '\n'); f.flush()
            while True:   # skip asynchronous events
                r = json.loads(f.readline())
                if 'error' in r:
                    sys.exit('%s: %s' % (cmd, r['error']))
                if 'return' in r:
                    return r

        f.readline(); qmp('qmp_capabilities')
        for n, step in enumerate(os.environ.get('STEPS', STEPS).split(',')):
            wait, key = step.split(':')
            time.sleep(float(wait))
            if key == 'shot':
                qmp('screendump', filename='%s.%d.ppm' % (prefix, n))
            else:
                qmp('send-key', **{'keys': [{'type': 'qcode', 'data': key}], 'hold-time': KEY_HOLD_MS})
        time.sleep(3)   # let DOS finish writing
        qmp('quit')
        q.wait(20)
    finally:
        q.kill(); os.remove(boot)
        if os.path.exists(sock):
            os.remove(sock)

if __name__ == '__main__':
    main()
