#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Re-run only the port side of a demo and diff against the saved DOS trace. Usage: port-only.sh N
HERE=$(dirname "$(readlink -f "$0")")
S=${DN3D_WORK:?set DN3D_WORK to the scratch directory described in README.md}; N=$1
cd $S/port-run && rm -f raw$N.bin
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy BUILD_SDLJOYSTICK=none DN3D_TRACE=$S/port-run/raw$N.bin \
    timeout 300 $S/port-out/duke3d /ddemo$N.dmo > run$N.log 2>&1
echo "port exit=$?"
cd $HERE && python3 raw2trace.py $S/port-run/raw$N.bin $S/traces/port15-demo$N.trace
python3 $HERE/../trace/tracediff.py $S/traces/dos15-demo$N.trace $S/traces/port15-demo$N.trace
