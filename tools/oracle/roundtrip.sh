#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
#
# roundtrip.sh VERSION NAME: the port records the script of the own line NAME of tests/corpus.txt
# (tools/trace/record.py), the DOS EXE plays that file (dostrace.py --demo-file), the port plays it
# (port.py NAME --demo-file), and tracediff.py compares the DOS trace with the port's. TICS, DEMO
# and MAP come from the corpus line. Prints the line of mkboot.sh --check, one line for each of the
# three steps, the last its tool printed, then what tracediff.py prints. Makes build/boot.img with
# mkboot.sh when it is missing, which prints a line of its own first. The EXE and the port play
# with the same configuration: tests/demos/ and the rest of NAME with .cfg when that file exists,
# else tools/oracle/duke3d.cfg.
#
# Exit 0 when the two traces are identical and each step succeeds; 1 when they differ or a step
# fails, port.py failing also where the port's trace is not tests/traces/NAME.trace; 2 with one line
# on stderr for a usage error, a VERSION other than 1.5, a NAME that is no own line of the corpus,
# DN3D_GAMEFILES not set or empty, or build/duke3d missing. The recorded demo, the traces and the
# files of the steps are made in a directory of mktemp -d, which is TMPDIR for the steps. The traps
# are set once that directory is made. From then on an exit sends TERM to the step that runs, waits
# for it and removes the directory, and HUP, INT or TERM makes the tool exit 1: at once while a step
# runs, once it has ended while tracediff.py runs. A TERM that reaches a step before the shell's
# child has started the step's program can be lost: the tool then exits 1 once the step has ended by
# itself. Before the traps are set (the checks, mkboot.sh, mktemp) a signal acts as the shell's
# default; during the removal at exit it is ignored. In the commands next to either edge the
# directory can stay. A signal ignored when the shell starts stays ignored.
set -eu

ROOT=$(cd "$(dirname "$0")/../.." && pwd)

refuse() {
    echo "roundtrip: $*" >&2
    exit 2
}

[ "$#" -eq 2 ] || refuse "usage: roundtrip.sh VERSION NAME"
VERSION=$1
NAME=$2
[ "$VERSION" = 1.5 ] || refuse "version $VERSION: only 1.5"
LINE=$(awk -v v="$VERSION" -v n="$NAME" \
    'index(n, "own/") == 1 && $1 == n && $2 == v { print $3, $4, $5 }' "$ROOT/tests/corpus.txt")
[ -n "$LINE" ] || refuse "no own line of tests/corpus.txt: $NAME"
# shellcheck disable=SC2086 # one field per word
set -- $LINE
DEMO=$1
MAP=$2
TICS=$3
[ -n "${DN3D_GAMEFILES:-}" ] || refuse "DN3D_GAMEFILES is not set"
[ -f "$ROOT/build/duke3d" ] || refuse "build/duke3d is missing"

# The file port.py copies for this line (mkdemo.config_path): the EXE gets the same.
CFG=$ROOT/tests/demos/${NAME#own/}.cfg
[ -f "$CFG" ] || CFG=$ROOT/tools/oracle/duke3d.cfg

(
    cd "$ROOT"
    [ -f build/boot.img ] || sh tools/oracle/mkboot.sh build/boot.img
    sh tools/oracle/mkboot.sh --check build/boot.img
)

TMP=$(mktemp -d)
# The EXIT trap reads $!, which the shell sets as it starts a step: a variable assigned after the
# start would be empty for a signal between the two. waited is the step whose wait has returned.
waited=
# shellcheck disable=SC2329 # called by the EXIT trap
cleanup() {
    trap '' HUP INT TERM
    if [ "${!:-}" != "$waited" ]; then
        kill "$!" 2> /dev/null || true
        wait "$!" 2> /dev/null || true
    fi
    rm -rf "$TMP"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
TMPDIR=$TMP
export TMPDIR

# step LABEL COMMAND...: COMMAND in the background, so that a signal reaches the trap while it
# runs, its output in LABEL.log; prints LABEL: and the last line of it, $TMP/ cut off; the
# status of COMMAND.
step() {
    label=$1
    shift
    "$@" > "$TMP/$label.log" 2>&1 &
    status=0
    wait "$!" || status=$?
    waited=$!
    last=$(tail -n 1 "$TMP/$label.log")
    echo "$label: ${last#"$TMP"/}"
    return "$status"
}

step record python3 -B "$ROOT/tools/trace/record.py" "$ROOT/tests/demos/${NAME#own/}.txt" \
    "$TMP/demo.dmo" || exit 1
step dos python3 -B "$ROOT/tools/oracle/dostrace.py" --version "$VERSION" --map "$MAP.MAP" \
    --demo "$DEMO" --demo-file "$TMP/demo.dmo" --cfg "$CFG" --tics "$TICS" --timeout 1800 \
    --boot "$ROOT/build/boot.img" --out "$TMP/dos.trace" || exit 1
port_status=0
step port env DN3D_KEEP_TRACES="$TMP/keep" python3 -B "$ROOT/tools/trace/port.py" "$NAME" \
    --demo-file "$TMP/demo.dmo" || port_status=1
[ -f "$TMP/keep/$NAME.trace" ] || exit 1
python3 -B "$ROOT/tools/trace/tracediff.py" "$TMP/dos.trace" "$TMP/keep/$NAME.trace" || exit 1
exit "$port_status"
