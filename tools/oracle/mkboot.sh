#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later WITH LicenseRef-Project-linking-exception
# Build the FreeDOS boot floppy the oracle boots. Nothing of it is committed.
#   mkboot.sh OUT           download (pinned by sha256) and assemble OUT
#   mkboot.sh --check IMG   IMG lists the four files and both texts match
set -eu

BASE=https://www.ibiblio.org/pub/micro/pc-stuff/freedos/files
FLOPPY_URL=$BASE/distributions/1.3/official/FD13-FloppyEdition.zip
FLOPPY_SHA=75a4e11a7fce6f124e20927b3022b4b715a2a3f7324c5f5bfea42d90d80eb072
HIMEMX_SHA=ace5462192e2ad47a52bb118a73fdef6914043aa3c9f6cb322334d96715d77a0
UDVD2_SHA=de1890f21bf6622eb566a0b70e9776e9771861e61e55bf959fd5b79dc0850555
SHSUCDX_SHA=9e88aeafeb6ff008f3fb5f793c74197143ec0b1c48e772a631a744c51408b930

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
DL=$ROOT/build/dl

# BUFFERS=40: the 1.4 EXE dies on BUFFERS=20 (docs/evidence/README.md, 1e).
config_sys() {
    printf '%s\r\n' 'LASTDRIVE=Z' 'BUFFERS=40' 'FILES=40' 'DEVICE=\HIMEMX.EXE' \
        'DEVICE=\UDVD2.SYS /D:CDROM1' \
        'SHELL=\FREEDOS\BIN\COMMAND.COM \FREEDOS\BIN /E:1024 /P=\FDAUTO.BAT'
}

auto_bat() {
    printf '%s\r\n' '@echo off' '\SHSUCDX.COM /D:CDROM1' 'C:' 'cd \DUKE3D' 'DUKE3D.EXE'
}

# fetch NAME URL SHA: download into build/dl, refuse a hash mismatch.
fetch() {
    mkdir -p "$DL"
    [ -f "$DL/$1" ] || curl -fsSL -o "$DL/$1" "$2"
    got=$(sha256sum "$DL/$1" | cut -d' ' -f1)
    if [ "$got" != "$3" ]; then
        rm -f "$DL/$1"
        echo "mkboot: sha256 mismatch for $1: $got" >&2
        exit 1
    fi
}

# extract IMG NAME: copy a file out of the image into build/dl, print its path.
extract() {
    mkdir -p "$DL"
    mcopy -n -i "$1" "::/$2" "$DL/chk.$2"
    echo "$DL/chk.$2"
}

check() {
    list=$(mdir -b -i "$1" ::/ | tr a-z A-Z)
    for f in ::/HIMEMX.EXE ::/UDVD2.SYS ::/SHSUCDX.COM ::/FDCONFIG.SYS ::/FDAUTO.BAT; do
        echo "$list" | grep -qx "$f" || { echo "mkboot: $f missing" >&2; exit 1; }
    done
    got=$(extract "$1" FDCONFIG.SYS)
    config_sys | cmp -s - "$got" || { echo "mkboot: FDCONFIG.SYS differs" >&2; exit 1; }
    got=$(extract "$1" FDAUTO.BAT)
    auto_bat | cmp -s - "$got" || { echo "mkboot: FDAUTO.BAT differs" >&2; exit 1; }
    echo "mkboot: $1 ok"
}

if [ "${1:-}" = "--check" ] && [ $# -eq 2 ]; then
    check "$2"
    exit 0
fi
[ $# -eq 1 ] || { echo "usage: mkboot.sh OUT | --check IMG" >&2; exit 2; }
out=$1

fetch floppy.zip "$FLOPPY_URL" "$FLOPPY_SHA"
fetch himemx.zip "$BASE/repositories/1.3/base/himemx.zip" "$HIMEMX_SHA"
fetch udvd2.zip "$BASE/repositories/1.3/drivers/udvd2.zip" "$UDVD2_SHA"
fetch shsucdx.zip "$BASE/repositories/1.3/base/shsucdx.zip" "$SHSUCDX_SHA"

# 1.44 MB boot image, then the three programs and the two texts.
mkdir -p "$(dirname "$out")" "$DL/x"
unzip -p "$DL/floppy.zip" 144m/x86BOOT.img > "$out"
unzip -p "$DL/himemx.zip" BIN/HIMEMX.EXE > "$DL/x/HIMEMX.EXE"
unzip -p "$DL/udvd2.zip" BIN/UDVD2.SYS > "$DL/x/UDVD2.SYS"
unzip -p "$DL/shsucdx.zip" BIN/SHSUCDX.COM > "$DL/x/SHSUCDX.COM"
config_sys > "$DL/x/FDCONFIG.SYS"
auto_bat > "$DL/x/FDAUTO.BAT"
mcopy -o -i "$out" "$DL/x/HIMEMX.EXE" "$DL/x/UDVD2.SYS" "$DL/x/SHSUCDX.COM" \
    "$DL/x/FDCONFIG.SYS" "$DL/x/FDAUTO.BAT" ::/
echo "mkboot: wrote $out"
