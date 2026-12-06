#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Run on the local runner before any job that needs the original game files:
# the files are the expected ones, they cannot be modified, and the emulator is present.
set -eu
G=${DN3D_GAMEFILES:?DN3D_GAMEFILES is not set: this job must run on the dn3d-data runner}
fail=0

check() { # check SHA1 RELATIVE_PATH
    actual=$(sha1sum "$G/$2" 2>/dev/null | cut -d' ' -f1)
    if [ "$actual" = "$1" ]; then echo "ok   $2"; else echo "FAIL $2"; fail=1; fi
}
check a64cc5b61cba728427cfcc537aa2f74438ea4c65 1.3d/c-drive/DUKE3D/DUKE3D.EXE
check 3d508eaf3360605b0204301c259bd898717cf468 1.3d/c-drive/DUKE3D/DUKE3D.GRP
check 772d922b16f7b0b11305f1aa7a3fcbb534f884d1 1.4/c-drive/DUKE3D/DUKE3D.EXE
check 61e70f883df9552395406bf3d64f887f3c709438 1.4/c-drive/DUKE3D/DUKE3D.GRP
# The 1.4 install has CON files beside the EXE that are not the GRP's, and the EXE reads them first.
check 9321e62fcece9835f74c81322279daa225b1f175 1.4/c-drive/DUKE3D/GAME.CON
check 0d6b7adc786709bdea6dff7d21ed2f2a49487a20 1.4/c-drive/DUKE3D/USER.CON
check f0dc7f1ca810aa517fcad544a3bf5af623a3e44e 1.5/c-drive/DUKE3D/DUKE3D.EXE
check 4fdef8559e2d35b1727fe92f021df9c148cf696c 1.5/c-drive/DUKE3D/DUKE3D.GRP

if touch "$G/.write-test" 2>/dev/null; then
    rm -f "$G/.write-test"; echo "FAIL game files are writable"; fail=1
else
    echo "ok   game files are read-only"
fi
if command -v qemu-system-i386 >/dev/null; then echo "ok   qemu-system-i386"; else echo "FAIL qemu-system-i386 missing"; fail=1; fi
if [ "$(id -u)" != 0 ]; then echo "ok   not root"; else echo "FAIL running as root"; fail=1; fi
exit $fail
