#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
#
# regen_test.sh: tools/oracle/regen.sh stops every run on a signal, also on two signals in
# quick succession, reports a failing run and a missing corpus, and compares traces, in a tree
# of its own made in a temporary directory, with stand-ins for dostrace.py and mkboot.sh. No
# emulator, no game file, no network. The copy of regen.sh runs under the shell that runs this
# script. Prints one line per case, `ok NAME` or `FAIL NAME: what it saw`.
#
# Exit status: 0 every case ok, 1 a case failed, 2 the set-up failed (the top of the tree not
# found; no temporary directory, with one line on stderr; a directory, a copy or a committed
# trace not made), 130 on a signal.

LC_ALL=C
export LC_ALL

ROOT=$(cd "$(dirname "$0")/../.." && pwd) || exit 2

# The shell that runs this script: the first word of its command line.
set -f
# shellcheck disable=SC2046 # one word per field
set -- $(ps -p $$ -o args= 2>/dev/null)
SH=${1:-sh}
set +f

tmp=$(mktemp -d 2>/dev/null) || {
    echo "regen_test: no temporary directory" >&2
    exit 2
}

# scan: "PID ARGS" of each process whose command line names $tmp: the copy of regen.sh, its
# subshells, and the stand-ins, whose --out lies under $tmp.
scan() {
    ps -eo pid=,args= | MARK=$tmp awk -v me=$$ 'index($0, ENVIRON["MARK"]) && $1 != me'
}

# stop_all: kill what scan finds, until nothing is left.
stop_all() {
    n=0
    while [ "$n" -lt 50 ]; do
        pids=$(scan | awk '{ print $1 }')
        if [ -z "$pids" ]; then
            return 0
        fi
        # shellcheck disable=SC2086 # one pid per field
        kill -9 $pids 2>/dev/null
        sleep 0.1
        n=$((n + 1))
    done
}

# shellcheck disable=SC2329 # called by the EXIT trap
cleanup() {
    trap '' HUP INT TERM
    stop_all
    wait
    rm -rf "$tmp"
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM

# The tree: copies of regen.sh and tools/trace/, the stand-ins, an empty game directory.
tree=$tmp/tree
mkdir -p "$tree/tools/oracle" "$tree/tests/traces/check" "$tree/build" "$tmp/gamefiles" \
    "$tmp/rtmp" || exit 2
cp "$ROOT/tools/oracle/regen.sh" "$tree/tools/oracle/" || exit 2
cp -R "$ROOT/tools/trace" "$tree/tools/" || exit 2

# mkboot.sh: makes an empty floppy, passes every check.
cat >"$tree/tools/oracle/mkboot.sh" <<'EOF'
if [ "$1" != --check ]; then
    : >"$1"
fi
EOF

# dostrace.py: first makes a file named by its pid in $UP. It reads its options in pairs, as
# regen.sh passes them; --demo says what it does. SLEEP lasts 60 s; FAIL fails after 1 s with
# two lines on stderr; SILENT fails after 1 s with none; TRACE writes TICS lines to --out. On
# TERM it takes 1 s to end, as the real one does while it stops its emulator. QUICK lasts 60 s
# and ends at once on TERM.
cat >"$tree/tools/oracle/dostrace.py" <<'EOF'
import os, signal, sys, time
open(os.path.join(os.environ['UP'], str(os.getpid())), 'w').close()
arg = dict(zip(sys.argv[1::2], sys.argv[2::2]))
demo = arg['--demo']
def term(*_):
    time.sleep(1)
    sys.exit('dostrace: terminated')
if demo != 'QUICK':
    signal.signal(signal.SIGTERM, term)
if demo in ('SLEEP', 'QUICK'):
    time.sleep(60)
elif demo == 'FAIL':
    time.sleep(1)
    sys.exit('dostrace: first line\ndostrace: second line')
elif demo == 'SILENT':
    time.sleep(1)
    sys.exit(1)
elif demo == 'TRACE':
    with open(arg['--out'], 'w') as f:
        for i in range(int(arg['--tics'])):
            f.write('%d seed=%08x\n' % (i, i * 7))
EOF

# The committed traces of the case `check`.
for t in b:7 a:5; do
    UP=$tmp python3 "$tree/tools/oracle/dostrace.py" --demo TRACE --tics "${t#*:}" \
        --out "$tree/tests/traces/check/${t%:*}.trace" || exit 2
done

failed=0

# report NAME SEEN: print the line of a case; SEEN empty means ok.
report() {
    if [ -z "$2" ]; then
        echo "ok $1"
        return
    fi
    echo "FAIL $1:${2#;}"
    failed=1
}

# excerpt FILE: FILE on one line, | for each newline, $tmp written TMP, at most 200 bytes.
excerpt() {
    MARK=$tmp awk '{
        while ((i = index($0, ENVIRON["MARK"])) > 0) {
            $0 = substr($0, 1, i - 1) "TMP" substr($0, i + length(ENVIRON["MARK"]))
        }
        printf "%s|", $0
    }' "$1" | cut -c 1-200
}

# corpus LINE...: tests/corpus.txt holds these lines.
corpus() {
    printf '%s\n' "$@" >"$tree/tests/corpus.txt"
}

# snap: one line per file and directory under tests/, with its checksum.
snap() {
    (cd "$tree" && find tests -print | sort && find tests -type f -exec cksum {} + | sort)
}

# start ARGS...: run the copy of regen.sh in the background, its pid in $tmp/pid, its exit
# status in $tmp/status once it has ended.
start() {
    rm -rf "$tmp/pid" "$tmp/status" "$tmp/up"
    mkdir "$tmp/up"
    (
        UP=$tmp/up TMPDIR=$tmp/rtmp DN3D_GAMEFILES=$tmp/gamefiles \
            "$SH" "$tree/tools/oracle/regen.sh" "$@" >"$tmp/out" 2>"$tmp/err" &
        echo $! >"$tmp/pid.new"
        mv "$tmp/pid.new" "$tmp/pid"
        wait $!
        echo $? >"$tmp/status.new"
        mv "$tmp/status.new" "$tmp/status"
    ) 2>/dev/null &
    sub=$!
}

# finish WANT: give the script 10 s, then stop what is left. Sets seen to what differs from:
# exit status WANT, no stand-in left, the script's temporary directory gone.
finish() {
    n=0
    while [ ! -f "$tmp/status" ] && [ "$n" -lt 500 ]; do
        sleep 0.02
        n=$((n + 1))
    done
    ended=$(cat "$tmp/status" 2>/dev/null)
    left=$(scan | grep -c dostrace.py)
    stop_all
    wait "$sub"
    seen=
    if [ -z "$ended" ]; then
        seen=" still running after 10 s"
    elif [ "$ended" != "$1" ]; then
        seen=" exit $ended, want $1"
    fi
    if [ "$left" -ne 0 ]; then
        seen="$seen; $left stand-ins left"
    fi
    if [ -n "$(ls -A "$tmp/rtmp")" ]; then
        seen="$seen; temporary directory left"
        rm -rf "$tmp/rtmp"
        mkdir "$tmp/rtmp"
    fi
}

# await N SECONDS: wait up to 10 s until N stand-ins have started, then SECONDS more, so that
# the script waits for the first run.
await() {
    n=0
    while [ "$(find "$tmp/up" -type f | wc -l)" -lt "$1" ] && [ "$n" -lt 500 ]; do
        sleep 0.02
        n=$((n + 1))
    done
    sleep "$2"
}

# signal_case NAME TERMS: two runs of 60 s; TERMS signals, 0.2 s apart, while the script waits
# for the first run.
signal_case() {
    corpus "sig/one 1.5 SLEEP E1L1 10" "sig/two 1.5 SLEEP E1L1 10"
    start
    await 2 0.5
    i=0
    while [ "$i" -lt "$2" ]; do
        if [ "$i" -gt 0 ]; then
            sleep 0.2
        fi
        kill -TERM "$(cat "$tmp/pid")" 2>/dev/null
        i=$((i + 1))
    done
    finish 1
    report "$1" "$seen"
}

# failing_case NAME MODE: three runs, the first fails after 1 s, the others would last 60 s.
# Sets seen as finish does, plus what differs from: no NAME: line on stdout, tests/ unchanged.
failing_case() {
    corpus "$1/one 1.5 $2 E1L1 10" "$1/two 1.5 SLEEP E1L1 10" "$1/three 1.5 SLEEP E1L1 10"
    snap >"$tmp/before"
    start
    finish 2
    if grep -q "^$1/" "$tmp/out"; then
        seen="$seen; a NAME: line on stdout"
    fi
    snap >"$tmp/after"
    if ! cmp -s "$tmp/before" "$tmp/after"; then
        seen="$seen; tests/ changed"
    fi
}

signal_case signal 1
signal_case "second signal" 2

# quick signals: 204 rounds of four runs of 60 s that end at once on TERM; two TERM to the
# script while it waits for the first run, GAP microseconds apart, 50 to 300 in steps of 5, four
# times. The first round that ends wrong fails the case.
seen=
r=0
while [ "$r" -lt 204 ]; do
    gap=$((50 + r % 51 * 5))
    r=$((r + 1))
    corpus "q/1 1.5 QUICK E1L1 10" "q/2 1.5 QUICK E1L1 10" "q/3 1.5 QUICK E1L1 10" \
        "q/4 1.5 QUICK E1L1 10"
    start
    await 4 0.05
    python3 -c 'import os, sys, time
pid, gap = int(sys.argv[1]), int(sys.argv[2]) / 1e6
os.kill(pid, 15)
t = time.perf_counter()
while time.perf_counter() - t < gap:
    pass
os.kill(pid, 15)' "$(cat "$tmp/pid")" "$gap" 2>/dev/null
    finish 1
    if [ -n "$seen" ]; then
        seen=" $gap us:${seen#;}"
        break
    fi
done
report "quick signals" "$seen"

failing_case failing FAIL
if [ "$(cat "$tmp/err")" != "dostrace: second line" ]; then
    seen="$seen; stderr: $(excerpt "$tmp/err")"
fi
report "failing run" "$seen"

failing_case silent SILENT
lines=$(($(wc -l <"$tmp/err")))
first=$(head -n 1 "$tmp/err")
case $lines:$first in
    1:"regen.sh: "*silent/one*) ;;
    *) seen="$seen; stderr: $(excerpt "$tmp/err")" ;;
esac
report "silent run" "$seen"

rm -f "$tree/tests/corpus.txt"
start
finish 2
lines=$(($(wc -l <"$tmp/err")))
first=$(head -n 1 "$tmp/err")
case $lines:$first in
    1:"regen.sh: "*) ;;
    *) seen="$seen; stderr: $(excerpt "$tmp/err")" ;;
esac
report "no corpus" "$seen"

corpus "check/b 1.5 TRACE E1L1 7" "check/a 1.5 TRACE E1L1 5"
start --check
finish 0
printf '%s\n' "check/b: identical: 7 tics" "check/a: identical: 5 tics" >"$tmp/want"
if ! cmp -s "$tmp/want" "$tmp/out"; then
    seen="$seen; stdout: $(excerpt "$tmp/out")"
fi
report check "$seen"

exit "$failed"
