#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Reference traces of tests/corpus.txt from the DOS EXEs, at most four emulators at a time.
#   regen.sh [--only PREFIX]           write tests/traces/NAME.trace for each line
#   regen.sh --check [--only PREFIX]   compare new traces with the committed ones; write nothing
#                                      under tests/
# Exit 1 when a checked line is not identical or on a signal; 2 on a usage or corpus error or a
# failed run; the status of mkboot.sh when the boot floppy cannot be made or fails its check.
# Needs $DN3D_GAMEFILES. Builds build/boot.img with mkboot.sh when it is missing.
set -eu

CORPUS=tests/corpus.txt
BOOT=build/boot.img
JOBS=4   # seven at once missed boot timeouts

# The script leaves through quit, die (which calls quit) or an exit of set -e. On HUP, INT or
# TERM the trap only sets $sig and sends TERM to the runs; it never exits, so a further signal,
# however soon, finds the same trap. The main line acts on $sig at its next check (after each
# wait for a run, before each start and each result, in die and quit) and leaves with exit 1.
# A wait for a run returns at once on a signal; mkboot.sh and tracediff.py run in the
# foreground, and a signal during one of them is acted on once it has ended. Before the traps
# are set, a signal does what the shell does by default. cleanup ignores the three signals
# from its first line on, sends TERM to every run not yet reaped, waits for all of them to end
# and removes the temporary directory. quit runs it, removes the EXIT trap and exits. The EXIT
# trap runs it after an exit of set -e, and then makes the exit status 1 after a signal.
sig=0
queue=
TMP=
last=
die() {
    [ "$sig" -eq 0 ] || quit 1
    echo "regen.sh: $*" >&2
    quit 2
}

# stop: TERM to every run not yet reaped: those in $queue, and the newest, $!, which a signal
# can find started and not yet in $queue. $last is the pid of the last run reaped.
stop() {
    for job in $queue; do
        kill "${job#*:}" 2>/dev/null || true
    done
    if [ -n "${!:-}" ] && [ "$!" != "$last" ]; then
        kill "$!" 2>/dev/null || true
    fi
}

cleanup() {
    trap '' HUP INT TERM
    stop
    wait || true   # nothing cuts it short: the three signals are ignored
    queue=
    last=${!:-}
    [ -z "$TMP" ] || rm -rf "$TMP"
    TMP=
}

# quit STATUS: clean up and exit, with 1 after a signal.
quit() {
    cleanup
    trap - EXIT
    [ "$sig" -eq 0 ] || exit 1
    exit "$1"
}

# shellcheck disable=SC2329   # called by the traps
on_signal() {
    sig=1
    stop
}

check_sig() {
    [ "$sig" -eq 0 ] || quit 1
}

check=0
prefix=
while [ $# -gt 0 ]; do
    case $1 in
        --check) check=1 ;;
        --only) [ $# -ge 2 ] || die "--only needs a PREFIX"; prefix=$2; shift ;;
        *) die "unknown option: $1" ;;
    esac
    shift
done

cd "$(dirname "$0")/../.."
[ -n "${DN3D_GAMEFILES:-}" ] || die "DN3D_GAMEFILES is not set"

# The temporary directory holds a copy of the corpus, the new traces, the logs and each run's
# TMPDIR.
trap 'cleanup; [ "$sig" -eq 0 ] || exit 1' EXIT
trap on_signal HUP INT TERM
TMP=$(mktemp -d) || quit 1
set -f

# Every line of the corpus has five fields; the lines kept are numbered in $TMP/list.
cat "$CORPUS" > "$TMP/corpus" 2>/dev/null || die "cannot read $CORPUS"
lineno=0
n=0
while IFS= read -r line || [ -n "$line" ]; do
    lineno=$((lineno + 1))
    case $line in '' | '#'*) continue ;; esac
    # shellcheck disable=SC2086
    set -- $line
    [ $# -eq 5 ] || die "$CORPUS:$lineno: $# fields, expected 5"
    case $1 in "$prefix"*) ;; *) continue ;; esac
    n=$((n + 1))
    echo "$n $line" >> "$TMP/list"
done < "$TMP/corpus"
[ "$n" -gt 0 ] || die "no line of $CORPUS starts with: $prefix"

st=0
[ -f "$BOOT" ] || sh tools/oracle/mkboot.sh "$BOOT" || st=$?
[ "$st" -eq 0 ] || quit "$st"
sh tools/oracle/mkboot.sh --check "$BOOT" || quit $?

# reap: wait for the oldest run; remember the first failure seen, in the order the runs started.
# The run stays in $queue until it has ended, so that a signal stops it too. A run that a signal
# ended is not a failed one: the check comes first.
failed=
running=0
reap() {
    job=${queue%% *}
    st=0
    wait "${job#*:}" || st=$?
    check_sig
    last=${job#*:}
    [ "$st" -eq 0 ] || failed=${failed:-${job%%:*}}
    queue=${queue#"$job"}
    queue=${queue# }
    running=$((running - 1))
}

while read -r i name version demo map tics; do
    check_sig
    [ -z "$failed" ] || break
    set --
    case $name in *+grpcon) set -- --grpcon ;; esac
    mkdir "$TMP/$i"
    TMPDIR=$TMP/$i python3 tools/oracle/dostrace.py --version "$version" --map "$map.MAP" \
        --demo "$demo" --tics "$tics" --timeout 1800 --boot "$BOOT" --out "$TMP/$i.trace" \
        "$@" 2> "$TMP/$i.log" &
    queue="${queue:+$queue }$i:$!"
    running=$((running + 1))
    while [ "$running" -ge "$JOBS" ]; do
        reap
    done
done < "$TMP/list"
while [ -z "$failed" ] && [ "$running" -gt 0 ]; do
    reap
done
# A failed run: the last line of its stderr, or the script's own line naming it.
if [ -n "$failed" ]; then
    if [ -s "$TMP/$failed.log" ]; then
        check_sig
        tail -n 1 "$TMP/$failed.log" >&2
        quit 2
    fi
    # shellcheck disable=SC2046   # the fields of its line in $TMP/list
    set -- $(sed -n "${failed}p" "$TMP/list")
    die "$2: dostrace.py failed and wrote nothing on stderr"
fi

# Results in the corpus's order.
status=0
while read -r i name version demo map tics; do
    check_sig
    trace=tests/traces/$name.trace
    if [ "$check" -eq 0 ]; then
        mkdir -p "$(dirname "$trace")"
        mv "$TMP/$i.trace" "$trace"
        echo "$name: written"
        continue
    fi
    if [ ! -f "$trace" ]; then
        echo "$name: no committed trace"
        status=1
        continue
    fi
    out=$(python3 tools/trace/tracediff.py "$trace" "$TMP/$i.trace") || true
    first=$(printf '%s\n' "$out" | sed -n 1p)
    echo "$name: $first"
    case $first in identical:*) ;; *) status=1 ;; esac
done < "$TMP/list"
quit "$status"
