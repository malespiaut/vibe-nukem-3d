#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Trace one shipped 1.5 demo on the DOS EXE (QEMU) and on the scratch port build, then diff.
# Usage: demo-compare.sh N MAPNAME TICS      e.g. demo-compare.sh 2 E4L11.MAP 3936
HERE=$(dirname "$(readlink -f "$0")")
S=${DN3D_WORK:?set DN3D_WORK to the scratch directory described in README.md}
N=$1; MAP=$2; TICS=$3
cd $S/dos && DN3D_CDROM=$S/dos/atomic.iso python3 $HERE/dostrace.py --boot boot.img --cdrive c15 --map $MAP \
    --args "/dDEMO$N.DMO" --out $S/dos/dos15-demo$N.raw --tics $TICS 2>&1 | tail -2
cd $S/port-run && rm -f raw$N.bin
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy BUILD_SDLJOYSTICK=none DN3D_TRACE=$S/port-run/raw$N.bin \
    timeout 300 $S/port-out/duke3d /ddemo$N.dmo > run$N.log 2>&1
echo "port exit=$?"
cd $HERE
python3 raw2trace.py $S/dos/dos15-demo$N.raw $S/traces/dos15-demo$N.trace &
python3 raw2trace.py $S/port-run/raw$N.bin $S/traces/port15-demo$N.trace
wait
python3 $HERE/../trace/tracediff.py $S/traces/dos15-demo$N.trace $S/traces/port15-demo$N.trace
