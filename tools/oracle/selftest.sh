#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Oracle self-test: trace 1.5 DEMO1 for 300 tics twice, at the same time, on the DOS EXE.
# Pass when the two traces are equal, tic 0 and tic 299 are the lines below, and each run
# leaves no file but its trace (no raw stream, no copy of the install, no ISO).
# Then a third run, alone: sent HUP once the emulator's file ram is in its TMPDIR, it must exit
# non-zero and leave nothing: its TMPDIR empty, no process naming it, no trace.
# Needs $DN3D_GAMEFILES. Builds build/boot.img with mkboot.sh when it is missing.
set -eu

TIC0='0 seed=c35b31c2 pos=-52885,25963,-24896 ang=1768 ps=6ad59aa9 nspr=499'
TIC0="$TIC0 spr=2920a75a sec=beba61e5 wal=78bccc45 hit=82199477"
TIC299='299 seed=f511532d pos=3806,21327,57376 ang=37 ps=5ebffb7a nspr=488'
TIC299="$TIC299 spr=52aafd9f sec=b9f4756e wal=30cbed6b hit=7be420e6"
TICS=300

cd "$(dirname "$0")/../.."
: "${DN3D_GAMEFILES:?selftest: DN3D_GAMEFILES is not set}"
BOOT=build/boot.img
OUT=build/oracle-selftest

fail() {
    echo "selftest: FAIL: $*" >&2
    exit 1
}

[ -f "$BOOT" ] || sh tools/oracle/mkboot.sh "$BOOT"
sh tools/oracle/mkboot.sh --check "$BOOT"

# Each run gets its own empty output directory and its own TMPDIR, checked afterwards.
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
trap 'exit 1' HUP INT TERM
rm -rf "$OUT"
mkdir -p "$OUT/run1" "$OUT/run2" "$TMP/run1" "$TMP/run2"

start=$(date +%s)
for n in 1 2; do
    TMPDIR=$TMP/run$n python3 tools/oracle/dostrace.py --version 1.5 \
        --map E3L11.MAP --demo DEMO1.DMO --tics $TICS --boot "$BOOT" --timeout 1800 \
        --out "$OUT/run$n/demo1.trace" 2> "$OUT/run$n.log" &
    eval "pid$n=\$!"
done
status=0
wait "$pid1" || status=1
wait "$pid2" || status=1
echo "selftest: two runs in $(($(date +%s) - start))s"
[ "$status" -eq 0 ] || { tail -n 5 "$OUT/run1.log" "$OUT/run2.log" >&2; fail "a run failed"; }

# No file but the trace: nothing left in either TMPDIR, only the trace in each output directory.
for n in 1 2; do
    left=$(ls -A "$TMP/run$n")
    [ -z "$left" ] || fail "run $n left in its TMPDIR: $left"
    files=$(ls -A "$OUT/run$n")
    [ "$files" = demo1.trace ] || fail "run $n wrote: $files"
done

T1=$OUT/run1/demo1.trace
T2=$OUT/run2/demo1.trace
cmp -s "$T1" "$T2" || fail "the two traces differ"
lines=$(wc -l < "$T1")
[ "$lines" -eq $TICS ] || fail "$lines lines, expected $TICS"
[ "$(sed -n 1p "$T1")" = "$TIC0" ] || fail "tic 0 is: $(sed -n 1p "$T1")"
[ "$(sed -n ${TICS}p "$T1")" = "$TIC299" ] || fail "tic 299 is: $(sed -n ${TICS}p "$T1")"

# Third run: HUP to the tool alone while the emulator runs.
R3=$TMP/run3
mkdir -p "$OUT/run3" "$R3"
TMPDIR=$R3 python3 tools/oracle/dostrace.py --version 1.5 \
    --map E3L11.MAP --demo DEMO1.DMO --tics 100000 --boot "$BOOT" --timeout 300 \
    --out "$OUT/run3/demo1.trace" 2> "$OUT/run3.log" &
pid3=$!

# scan3: the processes whose command line names R3 (ps and awk do not).
scan3() {
    ps -eo pid=,args= | MARK=$R3/ awk 'index($0, ENVIRON["MARK"]) { print $1 }'
}

n=0
until ls "$R3"/*/ram > /dev/null 2>&1; do
    if [ "$n" -ge 240 ]; then
        kill -9 "$pid3" 2> /dev/null || true
        wait "$pid3" || true
        # shellcheck disable=SC2046 # one pid per field
        kill -9 $(scan3) 2> /dev/null || true
        fail "run 3: no file ram in its TMPDIR after 240s"
    fi
    sleep 1
    n=$((n + 1))
done
kill -HUP "$pid3"
status=0
wait "$pid3" || status=$?
left_procs=$(scan3)
# shellcheck disable=SC2086 # one pid per field
[ -z "$left_procs" ] || kill -9 $left_procs 2> /dev/null || true
[ "$status" -ne 0 ] || fail "run 3 exited 0 after HUP"
left=$(ls -A "$R3")
[ -z "$left" ] || fail "run 3 left in its TMPDIR: $left${left_procs:+; processes: $left_procs}"
[ -z "$left_procs" ] || fail "run 3 left processes: $left_procs"
files=$(ls -A "$OUT/run3")
[ -z "$files" ] || fail "run 3 wrote: $files"
echo "selftest: a run stopped by HUP left nothing"
echo "selftest: ok, $TICS tics, tic 0 and tic 299 as expected, both runs equal"
