#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
#
# roundtrip_test.sh: tools/oracle/roundtrip.sh refuses what it cannot run, and a run sent HUP
# while its emulator runs leaves nothing. Prints one line per case, `ok NAME` or `FAIL NAME: what
# it saw`.
#
# The refusals run a copy of roundtrip.sh in a tree of its own, which holds tests/corpus.txt and
# no build/duke3d: each must exit 2 with one line on stderr that names the reason, nothing on
# stdout and its TMPDIR empty. The signal runs the tool of this tree on own/walk, with
# $DN3D_GAMEFILES and build/duke3d: once the emulator's file ram is under its TMPDIR, at most
# 240 seconds after the start, it is sent HUP, and must exit 1, the status of its trap, leave
# its TMPDIR empty and leave no process whose command line names that directory.
#
# Exit status: 0 every case ok, 1 a case failed, 2 no temporary directory or no copy made.

LC_ALL=C
export LC_ALL

ROOT=$(cd "$(dirname "$0")/../.." && pwd) || exit 2
tmp=$(mktemp -d) || exit 2

# shellcheck disable=SC2329 # called by cleanup
# scan: the pids of the processes whose command line names $tmp/.
scan() {
    ps -eo pid=,args= | MARK=$tmp/ awk 'index($0, ENVIRON["MARK"]) { print $1 }'
}

# shellcheck disable=SC2329 # called by the EXIT trap
cleanup() {
    trap '' HUP INT TERM
    # shellcheck disable=SC2046 # one pid per field
    kill -9 $(scan) 2> /dev/null
    rm -rf "$tmp"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM

failed=0

# report NAME SEEN: print the line of a case; SEEN empty means ok.
report() {
    if [ -z "$2" ]; then
        echo "ok $1"
        return
    fi
    echo "FAIL $1: $2"
    failed=1
}

tree=$tmp/tree
mkdir -p "$tree/tools/oracle" "$tree/tests" "$tmp/rtmp" || exit 2
cp "$ROOT/tools/oracle/roundtrip.sh" "$tree/tools/oracle/" || exit 2
cp "$ROOT/tests/corpus.txt" "$tree/tests/" || exit 2

# refused NAME REASON GAMEFILES ARGS...: the copy run with ARGS and DN3D_GAMEFILES=GAMEFILES
# (unset where it is -), reported as NAME; its line on stderr must hold REASON.
refused() {
    name=$1
    reason=$2
    gamefiles=$3
    shift 3
    if [ "$gamefiles" = - ]; then
        (unset DN3D_GAMEFILES && TMPDIR=$tmp/rtmp sh "$tree/tools/oracle/roundtrip.sh" "$@") \
            > "$tmp/out" 2> "$tmp/err"
    else
        DN3D_GAMEFILES=$gamefiles TMPDIR=$tmp/rtmp sh "$tree/tools/oracle/roundtrip.sh" "$@" \
            > "$tmp/out" 2> "$tmp/err"
    fi
    status=$?
    seen=
    [ "$status" -eq 2 ] || seen="$seen exit $status, want 2;"
    [ ! -s "$tmp/out" ] || seen="$seen a line on stdout;"
    [ "$(wc -l < "$tmp/err")" -eq 1 ] || seen="$seen not one line on stderr;"
    case $(cat "$tmp/err") in
        *"$reason"*) ;;
        *) seen="$seen stderr: $(head -c 200 "$tmp/err");" ;;
    esac
    [ -z "$(ls -A "$tmp/rtmp")" ] || seen="$seen its TMPDIR not empty;"
    report "$name" "$seen"
}

refused usage "usage: roundtrip.sh VERSION NAME" "$tmp" 1.5
refused version "version 1.4: only 1.5" "$tmp" 1.4 own/walk
refused "shipped line" "no own line of tests/corpus.txt: 1.5/demo1" "$tmp" 1.5 1.5/demo1
refused "no line" "no own line of tests/corpus.txt: own/none" "$tmp" 1.5 own/none
refused "no gamefiles" "DN3D_GAMEFILES is not set" - 1.5 own/walk
refused "empty gamefiles" "DN3D_GAMEFILES is not set" "" 1.5 own/walk
refused "no port" "build/duke3d is missing" "$tmp" 1.5 own/walk

# signal: HUP once the emulator's file ram is there.
run=$tmp/run
mkdir "$run" || exit 2
TMPDIR=$run sh "$ROOT/tools/oracle/roundtrip.sh" 1.5 own/walk > "$tmp/out" 2> "$tmp/err" &
pid=$!
seen=
n=0
until ls "$run"/*/*/ram > /dev/null 2>&1; do
    if [ "$n" -ge 240 ]; then
        seen=" no file ram under its TMPDIR after 240 s;"
        break
    fi
    if ! kill -0 "$pid" 2> /dev/null; then
        seen=" ended before the file ram was there;"
        break
    fi
    sleep 1
    n=$((n + 1))
done
kill -HUP "$pid" 2> /dev/null
status=0
wait "$pid" || status=$?
[ "$status" -eq 1 ] || seen="$seen exit $status after HUP, want 1;"
[ -z "$(ls -A "$run")" ] || seen="$seen its TMPDIR not empty: $(ls -A "$run");"
left=$(ps -eo pid=,args= | MARK=$run/ awk 'index($0, ENVIRON["MARK"]) { printf " %s", $1 }')
[ -z "$left" ] || seen="$seen processes left:$left;"
report signal "$seen"

exit "$failed"
