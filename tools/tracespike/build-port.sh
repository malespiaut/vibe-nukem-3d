#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Build the scratch copy of the tree headless (stub SDL_mixer). Usage: build-port.sh SRCDIR OUTDIR [extra cflags]
set -e
SRC=$1; OUT=$2; shift 2
HERE=$(dirname "$(readlink -f "$0")")
mkdir -p "$OUT"
CF="-std=gnu99 -O0 -g -w -fno-strict-aliasing -fno-aggressive-loop-optimizations -fcommon -DPLATFORM_UNIX -I$HERE/mixstub $(pkg-config --cflags sdl) -I$SRC/Engine/src -I$SRC/Game/src $*"
G="dn3dtrace actors animlib config console control cvar_defs cvars dummy_audiolib game gamedef global keyboard menues player rts scriplib sector sounds premap"
A="fx_man dsl ll_man multivoc mv_mix mvreverb nodpmi pitch user usrhooks"
E="cache display draw dummy_multi engine filesystem fixedPoint_math mmulti network tiles"
objs=""; fail=0
for f in $G; do gcc $CF -c $SRC/Game/src/$f.c -o $OUT/g_$f.o 2>$OUT/g_$f.log || { echo "FAIL Game/src/$f.c"; fail=1; }; objs="$objs $OUT/g_$f.o"; done
for f in $A; do gcc $CF -c $SRC/Game/src/audiolib/$f.c -o $OUT/a_$f.o 2>$OUT/a_$f.log || { echo "FAIL audiolib/$f.c"; fail=1; }; objs="$objs $OUT/a_$f.o"; done
gcc $CF -c $SRC/Game/src/midi/sdl_midi.c -o $OUT/m_sdl_midi.o 2>$OUT/m_sdl_midi.log || { echo "FAIL midi/sdl_midi.c"; fail=1; }; objs="$objs $OUT/m_sdl_midi.o"
for f in $E; do gcc $CF -c $SRC/Engine/src/$f.c -o $OUT/e_$f.o 2>$OUT/e_$f.log || { echo "FAIL Engine/src/$f.c"; fail=1; }; objs="$objs $OUT/e_$f.o"; done
[ $fail = 0 ] || exit 1
# Link through archives in Makefile.am order: the tree relies on archive semantics to
# hide duplicate definitions (usrhooks.c vs sounds.c, dummy_multi.c vs mmulti.c).
rm -f $OUT/*.a
ar rcs $OUT/libGame.a $OUT/g_*.o; ar rcs $OUT/libaudio.a $OUT/a_*.o
ar rcs $OUT/libmidi.a $OUT/m_*.o; ar rcs $OUT/libEngine.a $OUT/e_*.o
gcc -no-pie -o $OUT/duke3d -Wl,-u,main $OUT/libGame.a $OUT/libaudio.a $OUT/libmidi.a $OUT/libEngine.a $OUT/libGame.a $(pkg-config --libs sdl) -lm 2>$OUT/link.log || { echo LINK FAIL; tail -30 $OUT/link.log; exit 1; }
echo built $OUT/duke3d
