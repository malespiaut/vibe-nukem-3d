#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Build the FreeDOS boot floppy the oracle boots. Nothing of it is committed.
#   mkboot.sh OUT           download (pinned by sha256) and assemble OUT
#   mkboot.sh --check IMG   IMG is 1474560 bytes and six files have the pinned sha256
set -eu

BASE=https://www.ibiblio.org/pub/micro/pc-stuff/freedos/files
FLOPPY_URL=$BASE/distributions/1.3/official/FD13-FloppyEdition.zip
FLOPPY_SHA=75a4e11a7fce6f124e20927b3022b4b715a2a3f7324c5f5bfea42d90d80eb072
HIMEMX_SHA=ace5462192e2ad47a52bb118a73fdef6914043aa3c9f6cb322334d96715d77a0
UDVD2_SHA=de1890f21bf6622eb566a0b70e9776e9771861e61e55bf959fd5b79dc0850555
SHSUCDX_SHA=9e88aeafeb6ff008f3fb5f793c74197143ec0b1c48e772a631a744c51408b930

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
DL=$ROOT/build/dl

# BUFFERS=50: with its CD attached the 1.4 EXE dies at 20 (docs/evidence/README.md, 1e) and
# 30, the 1.5 EXE at 40 and 60. Both run at 50. 1.3D, which needs no CD, runs at 40 and 50.
config_sys() {
    printf '%s\r\n' 'LASTDRIVE=Z' 'BUFFERS=50' 'FILES=40' 'DEVICE=\HIMEMX.EXE' \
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
    rm -f "$DL/chk.$2"
    mcopy -n -i "$1" "::/$2" "$DL/chk.$2" || return 1
    echo "$DL/chk.$2"
}

# The issue's values: those of the image the evidence runs booted from, except FDCONFIG.SYS,
# changed to BUFFERS=50 by M1-03. The two texts are pinned here too, not taken from config_sys
# and auto_bat, so a wrong text fails its check.
check() {
    [ -f "$1" ] || { echo "mkboot: no image $1" >&2; exit 1; }
    bytes=$(wc -c < "$1")
    [ "$bytes" -eq 1474560 ] || { echo "mkboot: image is $bytes bytes" >&2; exit 1; }
    for pair in \
        KERNEL.SYS=f34a7483c575fcf2709d9a7d0bc3db81c6211c279530f9e1bf78576b9233924d \
        HIMEMX.EXE=abd7a5f5cae2a3a34e577e20097076062dd9177bb754058b35d754537d32fbbd \
        UDVD2.SYS=748a22d72e4245eb176ba6f6dd264a2ba571634d320fff19297791d5d1a57b5e \
        SHSUCDX.COM=9db5ccd8cb731a731b953a5ca4b04537cbc2d772d392de4a7ea173080e6d6488 \
        FDCONFIG.SYS=ff8d9fcd25e6f9a188812cf67a638449a196b8e1d955ac79f86b7511b742cb10 \
        FDAUTO.BAT=35f7313ce37ea62478f481046de356731629b48213599ee567a4321e3d20b679; do
        name=${pair%%=*}
        got=$(extract "$1" "$name") || { echo "mkboot: $name missing" >&2; exit 1; }
        sha=$(sha256sum "$got" | cut -d' ' -f1)
        [ "$sha" = "${pair#*=}" ] || { echo "mkboot: $name sha256 differs" >&2; exit 1; }
    done
    echo "mkboot: $1 ok"
}

if [ "${1:-}" = "--check" ] && [ $# -eq 2 ]; then
    check "$2"
    exit 0
fi
if [ $# -ne 1 ] || [ -z "$1" ] || [ "${1#-}" != "$1" ]; then
    echo "usage: mkboot.sh OUT | --check IMG" >&2
    exit 2
fi
out=$1

# A build that fails leaves no OUT behind.
trap 'rm -f "$out"' EXIT
trap 'exit 1' HUP INT TERM

fetch floppy.zip "$FLOPPY_URL" "$FLOPPY_SHA"
fetch himemx.zip "$BASE/repositories/1.3/base/himemx.zip" "$HIMEMX_SHA"
fetch udvd2.zip "$BASE/repositories/1.3/drivers/udvd2.zip" "$UDVD2_SHA"
fetch shsucdx.zip "$BASE/repositories/1.3/base/shsucdx.zip" "$SHSUCDX_SHA"

# 1.44 MB boot image, then the three programs and the two texts.
rm -rf "$DL/x"
mkdir -p "$(dirname "$out")" "$DL/x"
unzip -p "$DL/floppy.zip" 144m/x86BOOT.img > "$out"
unzip -p "$DL/himemx.zip" BIN/HIMEMX.EXE > "$DL/x/HIMEMX.EXE"
unzip -p "$DL/udvd2.zip" BIN/UDVD2.SYS > "$DL/x/UDVD2.SYS"
unzip -p "$DL/shsucdx.zip" BIN/SHSUCDX.COM > "$DL/x/SHSUCDX.COM"
config_sys > "$DL/x/FDCONFIG.SYS"
auto_bat > "$DL/x/FDAUTO.BAT"
mcopy -o -i "$out" "$DL/x/HIMEMX.EXE" "$DL/x/UDVD2.SYS" "$DL/x/SHSUCDX.COM" \
    "$DL/x/FDCONFIG.SYS" "$DL/x/FDAUTO.BAT" ::/
trap - EXIT
echo "mkboot: wrote $out"
