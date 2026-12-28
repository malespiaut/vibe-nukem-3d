#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
#
# regen_test.sh: tools/oracle/regen.sh stops every run on a signal, reports a failing run and a
# missing corpus, passes --replay for a replay and writes its trace in short form, passes the demo
# made from its script for an own line or refuses the script, compares traces, and with --frames
# writes, compares or refuses frames, in a tree of its own made in a temporary directory, with
# stand-ins for dostrace.py and mkboot.sh. No emulator, no game file, no network. The copy of
# regen.sh runs under the shell that runs this script. Prints one line per case, `ok NAME` or
# `FAIL NAME: what it saw`.
#
# Exit status: 0 every case ok, 1 a case failed, 2 the set-up failed (the top of the tree not
# found; no temporary directory, with one line on stderr; a directory, a copy, a stand-in, a
# committed or an expected trace, a script or an expected demo not made), 130 on a signal. A
# missing regen.py is said on stderr and is no failure of the set-up.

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

# scan: "PID ARGS" of each process whose command line names $tmp: the copy of regen.sh, the
# launcher of `early signal`, and the stand-ins and their children, whose --out lies under $tmp.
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

# $tmp with no symbolic link and nothing os.path.abspath takes out (. or .., a doubled / but a
# leading //): regen.py names what it makes under it by os.path.abspath (tempfile.mkdtemp). The
# case frames holds the path of a run against $tmp, and scan looks for $tmp in command lines.
tmp_real=$(cd -P "$tmp" && pwd -P) || exit 2
tmp=$tmp_real

# The tree: copies of regen.sh, regen.py, frames.py and tools/trace/, the stand-ins, an empty game
# directory. A missing regen.py is said on stderr and not copied: the cases then show what
# regen.sh does without it.
tree=$tmp/tree
mkdir -p "$tree/tools/oracle" "$tree/tests/traces/check" "$tree/build" "$tmp/gamefiles" \
    "$tmp/rtmp" || exit 2
cp "$ROOT/tools/oracle/regen.sh" "$ROOT/tools/oracle/frames.py" "$ROOT/tools/oracle/duke3d.cfg" \
    "$tree/tools/oracle/" || exit 2
if [ -e "$ROOT/tools/oracle/regen.py" ]; then
    cp "$ROOT/tools/oracle/regen.py" "$tree/tools/oracle/" || exit 2
else
    echo "regen_test: tools/oracle/regen.py does not exist, not copied" >&2
fi
cp -R "$ROOT/tools/trace" "$tree/tools/" || exit 2

# mkboot.sh: makes an empty floppy, passes every check; touches $BOOTMARK when it is set, so
# that `late signal` knows the handler of regen.py is set.
cat >"$tree/tools/oracle/mkboot.sh" <<'EOF' || exit 2
if [ -n "${BOOTMARK:-}" ]; then
    : >"$BOOTMARK"
fi
if [ "$1" != --check ]; then
    : >"$1"
fi
EOF

# dostrace.py: puts a file in its TMPDIR, forks a child that stands for the emulator and stays
# in its process group, then makes a file named by its pid in $UP that holds its arguments. It
# reads its options in pairs, as regen.sh passes them, a last flag aside; --demo says what it
# does. SLEEP lasts 60 s, and it and its child ignore HUP, INT and TERM; WAIT lasts 60 s; FAIL
# fails after 1 s with two lines on stderr; SILENT fails after 1 s with none; TRACE writes TICS
# lines to --out and, with --frames, `TIC 0000000T 000000T3` for each tic to --frames-out. It
# copies the file of --demo-file, when given, to $UP.dmo and that of --cfg to $UP.cfg. Like
# dostrace.py
# with its emulator, it kills its child when it ends.
cat >"$tree/tools/oracle/dostrace.py" <<'EOF' || exit 2
import os, shutil, signal, sys, time
arg = dict(zip(sys.argv[1::2], sys.argv[2::2]))
demo = arg['--demo']
if '--demo-file' in arg:
    shutil.copyfile(arg['--demo-file'], os.environ['UP'] + '.dmo')
if '--cfg' in arg:
    shutil.copyfile(arg['--cfg'], os.environ['UP'] + '.cfg')
if demo == 'SLEEP':
    for s in (signal.SIGHUP, signal.SIGINT, signal.SIGTERM):
        signal.signal(s, signal.SIG_IGN)
open(os.path.join(os.environ['TMPDIR'], 'standin'), 'w').close()
child = os.fork()
if child == 0:
    time.sleep(60)
    os._exit(0)
with open(os.path.join(os.environ['UP'], str(os.getpid())), 'w') as f:
    f.write(' '.join(sys.argv[1:]) + '\n')
try:
    if demo in ('SLEEP', 'WAIT'):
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
        if '--frames' in arg:
            with open(arg['--frames-out'], 'w') as f:
                for t in arg['--frames'].split(','):
                    f.write('%s %08d %07d3\n' % (t, int(t), int(t)))
finally:
    os.kill(child, signal.SIGKILL)
    os.waitpid(child, 0)
EOF

# The committed traces of the case `check`.
mkdir "$tmp/once" || exit 2
for t in b:7 a:5; do
    UP=$tmp/once TMPDIR=$tmp/once python3 "$tree/tools/oracle/dostrace.py" --demo TRACE \
        --tics "${t#*:}" --out "$tree/tests/traces/check/${t%:*}.trace" || exit 2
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

# fresh: no pid, no status, an empty $tmp/up.
fresh() {
    rm -rf "$tmp/pid" "$tmp/status" "$tmp/up"
    mkdir "$tmp/up"
}

# start ARGS...: run the copy of regen.sh in the background, its pid in $tmp/pid, its exit
# status in $tmp/status once it has ended.
start() {
    fresh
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

# start_term MS: as start without arguments, and one TERM to the script MS milliseconds after
# it is started; its exit status is 128 + N when signal N ended it. The `|| true` keeps the
# subshell from becoming the launcher, so that bash says nothing when stop_all kills it.
start_term() {
    fresh
    (
        UP=$tmp/up TMPDIR=$tmp/rtmp DN3D_GAMEFILES=$tmp/gamefiles python3 -c '
import os, signal, subprocess, sys, time
sh, script, ms, tmp = sys.argv[1:]
with open(tmp + "/out", "w") as out, open(tmp + "/err", "w") as err:
    p = subprocess.Popen([sh, script], stdout=out, stderr=err)
time.sleep(int(ms) / 1000)
os.kill(p.pid, signal.SIGTERM)
st = p.wait()
with open(tmp + "/status.new", "w") as f:
    f.write("%d\n" % (128 - st if st < 0 else st))
os.rename(tmp + "/status.new", tmp + "/status")
' "$SH" "$tree/tools/oracle/regen.sh" "$1" "$tmp" || true
    ) 2>/dev/null &
    sub=$!
}

# start_late GAP_US: as start without arguments, with $BOOTMARK set; TERM to the script once the
# mark is there and a second TERM GAP_US microseconds later; exit status as start_term gives it.
start_late() {
    fresh
    rm -f "$tmp/mark"
    (
        UP=$tmp/up TMPDIR=$tmp/rtmp DN3D_GAMEFILES=$tmp/gamefiles BOOTMARK=$tmp/mark python3 -c '
import os, signal, subprocess, sys, time
sh, script, gap, tmp = sys.argv[1:]
with open(tmp + "/out", "w") as out, open(tmp + "/err", "w") as err:
    p = subprocess.Popen([sh, script], stdout=out, stderr=err)
t = time.monotonic()
while not os.path.exists(tmp + "/mark") and time.monotonic() - t < 10:
    pass
os.kill(p.pid, signal.SIGTERM)
t = time.perf_counter()
while time.perf_counter() - t < int(gap) / 1e6:
    pass
os.kill(p.pid, signal.SIGTERM)
st = p.wait()
with open(tmp + "/status.new", "w") as f:
    f.write("%d\n" % (128 - st if st < 0 else st))
os.rename(tmp + "/status.new", tmp + "/status")
' "$SH" "$tree/tools/oracle/regen.sh" "$1" "$tmp" || true
    ) 2>/dev/null &
    sub=$!
}

# finish WANT [ALSO]: give the script 10 s, then stop what is left. Sets seen to what differs
# from: exit status WANT (or ALSO), no stand-in or child left, the script's temporary directory
# gone.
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
    elif [ "$ended" != "$1" ] && [ "$ended" != "${2:-$1}" ]; then
        seen=" exit $ended, want $1"
    fi
    if [ "$left" -ne 0 ]; then
        seen="$seen; $left stand-ins or children left"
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

# signal: two runs of 60 s that ignore TERM; two TERM to the script, 200 microseconds apart,
# while it waits for the first run.
corpus "sig/one 1.5 SLEEP E1L1 10" "sig/two 1.5 SLEEP E1L1 10"
start
await 2 0.5
python3 -c 'import os, sys, time
pid = int(sys.argv[1])
os.kill(pid, 15)
t = time.perf_counter()
while time.perf_counter() - t < 200e-6:
    pass
os.kill(pid, 15)' "$(cat "$tmp/pid")" 2>/dev/null
finish 1
report signal "$seen"

# early signal: 100 rounds of four runs of 60 s that ignore TERM; one TERM to the script D ms
# after it is started, D from 0 to 99. Exit 1, or 143 when TERM came before the handler was
# set. The first round that ends otherwise fails the case.
corpus "e/1 1.5 SLEEP E1L1 10" "e/2 1.5 SLEEP E1L1 10" "e/3 1.5 SLEEP E1L1 10" \
    "e/4 1.5 SLEEP E1L1 10"
seen=
d=0
while [ "$d" -lt 100 ]; do
    start_term "$d"
    finish 1 143
    if [ -n "$seen" ]; then
        seen=" $d ms:${seen#;}"
        break
    fi
    d=$((d + 1))
done
report "early signal" "$seen"

# late signal: 100 rounds of two runs of 60 s that ignore TERM; TERM to the script once
# mkboot.sh has left its mark, and a second TERM GAP microseconds later, GAP from 0 to 2970 in
# steps of 30. Exit 1 only. The first round that ends otherwise fails the case.
corpus "l/1 1.5 SLEEP E1L1 10" "l/2 1.5 SLEEP E1L1 10"
seen=
r=0
while [ "$r" -lt 100 ]; do
    gap=$((r * 30))
    start_late "$gap"
    finish 1
    if [ -n "$seen" ]; then
        seen=" $gap us:${seen#;}"
        break
    fi
    r=$((r + 1))
done
report "late signal" "$seen"

# failing_case NAME MODE: three runs, the first fails after 1 s, the others would last 60 s.
# Sets seen as finish does, plus what differs from: no NAME: line on stdout, tests/ unchanged.
failing_case() {
    corpus "$1/one 1.5 $2 E1L1 10" "$1/two 1.5 WAIT E1L1 10" "$1/three 1.5 WAIT E1L1 10"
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

# replay: a corpus of two lines, the second a replay. Without --check the replay's run gets
# --replay and the other's does not; the replay's trace is the short form of what its stand-in
# wrote, the other's is what it wrote. Then --check: two identical lines.
corpus "rp/a 1.5 TRACE E1L1 5" "rp/a@E2L3 1.5 TRACE E2L3 7"
start
finish 0
args_a=$(cat "$tmp"/up/* 2>/dev/null | grep -e '--map E1L1.MAP')
args_r=$(cat "$tmp"/up/* 2>/dev/null | grep -e '--map E2L3.MAP')
case $args_a in
    *--replay*) seen="$seen; --replay passed to rp/a" ;;
esac
case $args_r in
    *--replay) ;;
    *) seen="$seen; no --replay passed to rp/a@E2L3" ;;
esac
mkdir "$tmp/want_rp" || exit 2
UP=$tmp/want_rp TMPDIR=$tmp/want_rp python3 "$tree/tools/oracle/dostrace.py" --demo TRACE \
    --tics 5 --out "$tmp/want_rp/a" || exit 2
UP=$tmp/want_rp TMPDIR=$tmp/want_rp python3 "$tree/tools/oracle/dostrace.py" --demo TRACE \
    --tics 7 --out "$tmp/want_rp/full" || exit 2
python3 -c 'import sys, zlib
for line in open(sys.argv[1]).read().splitlines():
    print("%08x" % zlib.crc32(line.encode()))' "$tmp/want_rp/full" >"$tmp/want_rp/r" || exit 2
if ! cmp -s "$tmp/want_rp/a" "$tree/tests/traces/rp/a.trace"; then
    seen="$seen; rp/a.trace is not what its stand-in wrote"
fi
if ! cmp -s "$tmp/want_rp/r" "$tree/tests/traces/rp/a@E2L3.trace"; then
    seen="$seen; rp/a@E2L3.trace is not the short form of what its stand-in wrote"
fi
written=$seen
start --check
finish 0
seen="$written$seen"
printf '%s\n' "rp/a: identical: 5 tics" "rp/a@E2L3: identical: 7 tics" >"$tmp/want"
if ! cmp -s "$tmp/want" "$tmp/out"; then
    seen="$seen; stdout: $(excerpt "$tmp/out")"
fi
report replay "$seen"

# own: a corpus of two lines, the first made from tests/demos/t.txt. Its run gets --demo-file
# with the bytes mkdemo.py makes of the script and no --replay, the other run neither; its trace
# is what its stand-in wrote. Its run gets --cfg with tools/oracle/duke3d.cfg and, started again
# alone once tests/demos/t.cfg exists, with that file. Then the script `tic 0`: exit 2 and one
# line naming it.
mkdir -p "$tree/tests/demos" || exit 2
printf 'skill 2\ntic 5 fvel=3\n' >"$tree/tests/demos/t.txt" || exit 2
python3 "$tree/tools/trace/mkdemo.py" "$tree/tests/demos/t.txt" "$tmp/want_own.dmo" \
    >/dev/null || exit 2
corpus "own/t 1.5 TRACE E1L1 5" "ow/b 1.5 TRACE E1L1 7"
rm -f "$tmp/up.dmo" "$tmp/up.cfg"
start --only o
finish 0
args_o=$(cat "$tmp"/up/* 2>/dev/null | grep -e '--tics 5 ')
args_b=$(cat "$tmp"/up/* 2>/dev/null | grep -e '--tics 7 ')
case $args_o in
    *--replay*) seen="$seen; --replay passed to own/t" ;;
esac
case $args_o in
    *--demo-file*) ;;
    *) seen="$seen; no --demo-file passed to own/t" ;;
esac
case $args_b in
    *--replay* | *--demo-file*) seen="$seen; --replay or --demo-file passed to ow/b" ;;
esac
if ! cmp -s "$tmp/want_own.dmo" "$tmp/up.dmo"; then
    seen="$seen; the file of --demo-file is not what mkdemo.py makes"
fi
if ! cmp -s "$tmp/want_rp/a" "$tree/tests/traces/own/t.trace"; then
    seen="$seen; own/t.trace is not what its stand-in wrote"
fi
if ! cmp -s "$tmp/up.cfg" "$tree/tools/oracle/duke3d.cfg"; then
    seen="$seen; own/t without t.cfg: --cfg is not tools/oracle/duke3d.cfg"
fi
written=$seen
printf 'Messages = 0\n' >"$tree/tests/demos/t.cfg" || exit 2
rm -f "$tmp/up.cfg"
start --only own/t
finish 0
seen="$written$seen"
if ! cmp -s "$tmp/up.cfg" "$tree/tests/demos/t.cfg"; then
    seen="$seen; own/t with t.cfg: --cfg is not tests/demos/t.cfg"
fi
rm -f "$tree/tests/demos/t.cfg"
written=$seen
printf 'tic 0\n' >"$tree/tests/demos/t.txt" || exit 2
start --only own/
finish 2
seen="$written$seen"
lines=$(($(wc -l <"$tmp/err")))
case $lines:$(cat "$tmp/err") in
    1:"regen.sh: "*tests/demos/t.txt:1:\ *) ;;
    *) seen="$seen; stderr: $(excerpt "$tmp/err")" ;;
esac
if [ -n "$(ls -A "$tmp/up")" ]; then
    seen="$seen; a run started for a refused script"
fi
report own "$seen"

# frames: three lines, frames for the first and the third. Each mode starts two runs, with
# --frames TICS --frames-out, writes or compares the frames and no trace; a checksum changed, a
# line missing and a file missing fail --check; four refused lists start no run; a run whose
# trace differs writes no frames in either mode and leaves the trace alone; --check without
# --frames passes neither option.
corpus "fr/a 1.5 TRACE E1L1 5" "fr/b 1.5 TRACE E1L2 7" "fr/c 1.5 TRACE E1L3 6"
mkdir -p "$tree/tests/traces/fr" "$tree/tests/frames/fr" || exit 2
for t in a:5 b:7 c:6; do
    UP=$tmp/once TMPDIR=$tmp/once python3 "$tree/tools/oracle/dostrace.py" --demo TRACE \
        --tics "${t#*:}" --out "$tree/tests/traces/fr/${t%:*}.trace" || exit 2
done
printf '# a comment\n\nfr/a 1\nfr/c 2\nfr/a 3\n' >"$tree/tests/frames.txt" || exit 2
fa=$tree/tests/frames/fr/a.txt
fc=$tree/tests/frames/fr/c.txt
traces() {
    cksum "$tree"/tests/traces/fr/*
}
traces >"$tmp/traces"
seen=

# finish_kept WANT: finish WANT, with what seen held before it kept.
finish_kept() {
    kept=$seen
    finish "$1"
    seen="$kept$seen"
}

# frames_out WANT LINE...: exit status WANT, stdout the LINEs, the traces untouched.
frames_out() {
    want=$1
    shift
    finish_kept "$want"
    printf '%s\n' "$@" >"$tmp/want"
    if ! cmp -s "$tmp/want" "$tmp/out"; then
        seen="$seen; stdout: $(excerpt "$tmp/out")"
    fi
    traces >"$tmp/traces.now"
    if ! cmp -s "$tmp/traces" "$tmp/traces.now"; then
        seen="$seen; a trace changed"
    fi
}

start --frames
frames_out 0 "fr/a: identical: 5 tics" "fr/a: frames written: 2" \
    "fr/c: identical: 6 tics" "fr/c: frames written: 1"
if [ "$(cat "$tmp"/up/* 2>/dev/null | wc -l)" -ne 2 ] || grep -q E1L2 "$tmp"/up/* 2>/dev/null; then
    seen="$seen; runs: $(cat "$tmp"/up/* 2>/dev/null | tr '\n' '|')"
fi
for t in "E1L1:1,3:1" "E1L3:2:2"; do
    run=$(cat "$tmp"/up/* 2>/dev/null | grep -e "--map ${t%%:*}.MAP")
    tics=${t#*:}
    case $run in
        *" --frames ${tics%:*} --frames-out $tmp/rtmp/"*"/${t##*:}.frames"*) ;;
        *) seen="$seen; run of ${t%%:*}: $run" ;;
    esac
done
printf '1 00000001 00000013\n3 00000003 00000033\n' >"$tmp/want"
cmp -s "$tmp/want" "$fa" || seen="$seen; fr/a.txt: $(excerpt "$fa" 2>/dev/null)"
printf '2 00000002 00000023\n' >"$tmp/want"
cmp -s "$tmp/want" "$fc" || seen="$seen; fr/c.txt: $(excerpt "$fc" 2>/dev/null)"
if [ -e "$tree/tests/frames/fr/b.txt" ]; then
    seen="$seen; fr/b.txt written"
fi

start --check --frames
frames_out 0 "fr/a: identical: 5 tics" "fr/a: frames identical: 2" \
    "fr/c: identical: 6 tics" "fr/c: frames identical: 1"

printf '1 00000001 00000013\n3 00000004 00000033\n' >"$fa"
start --frames --check
frames_out 1 "fr/a: identical: 5 tics" "fr/a: frames: first difference at frame 1, tic 3: indexes" \
    "fr/c: identical: 6 tics" "fr/c: frames identical: 1"
printf '1 00000001 00000013\n' >"$fa"
rm -f "$fc"
start --check --frames
frames_out 1 "fr/a: identical: 5 tics" \
    "fr/a: frames: equal for 1 frames, then lengths differ: 1 vs 2" \
    "fr/c: identical: 6 tics" "fr/c: no committed frames"
printf '1 00000001 00000013\n3 00000003 00000033\n' >"$fa" || exit 2

# Four refused lists: exit 2, one line naming the line of the list, no run.
cp "$tree/tests/frames.txt" "$tmp/list" || exit 2
for bad in "fr/a 1 9:3 fields, expected 2" "fr/x 1:no line of tests/corpus.txt is named fr/x" \
    "fr/a 1x:TIC is not decimal digits: 1x" "fr/a 3:TIC 3 is not above 3, the one before it"; do
    cp "$tmp/list" "$tree/tests/frames.txt" || exit 2
    printf '%s\n' "${bad%%:*}" >>"$tree/tests/frames.txt" || exit 2
    start --check --frames
    finish_kept 2
    if [ "$(cat "$tmp/err")" != "regen.sh: tests/frames.txt:6: ${bad#*:}" ]; then
        seen="$seen; stderr: $(excerpt "$tmp/err")"
    fi
    if [ -n "$(ls -A "$tmp/up")" ]; then
        seen="$seen; a run started for a refused list"
    fi
done
cp "$tmp/list" "$tree/tests/frames.txt" || exit 2

# A trace that differs, in each mode: no frames written, the committed trace left alone.
sed 's/^2 seed=.*/2 seed=ffffffff/' "$tree/tests/traces/fr/a.trace" >"$tmp/a.trace" || exit 2
cp "$tmp/a.trace" "$tree/tests/traces/fr/a.trace" || exit 2
traces >"$tmp/traces"
rm -f "$fa"
for mode in --frames:written --check:identical; do
    start --frames "${mode%:*}"
    frames_out 1 "fr/a: first divergence at tic 2: seed differ" \
        "fr/a: frames not taken: the trace differs" "fr/c: identical: 6 tics" \
        "fr/c: frames ${mode#*:}: 1"
    if [ -e "$fa" ]; then
        seen="$seen; fr/a.txt written by ${mode%:*}"
    fi
done

# --check without --frames: three runs, neither option.
start --check
finish_kept 1
case $(cat "$tmp"/up/* 2>/dev/null | wc -l):$(cat "$tmp"/up/* 2>/dev/null) in
    3:*--frames*) seen="$seen; --frames passed without --frames" ;;
    3:*) ;;
    *) seen="$seen; runs: $(cat "$tmp"/up/* 2>/dev/null)" ;;
esac
report frames "$seen"

exit "$failed"
