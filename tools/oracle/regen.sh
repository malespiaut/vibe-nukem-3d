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

die() {
    echo "regen.sh: $*" >&2
    exit 2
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
# TMPDIR. On HUP, INT or TERM the script exits 1 without waiting for a run to end by itself:
# at once while it waits for a run, else once its command in the foreground (mkboot.sh,
# tracediff.py) has ended. On every exit, cleanup ignores these signals from then on, sends
# TERM to each run still in $queue, the one being waited for included, waits for them to end
# and removes the directory.
queue=
TMP=
# shellcheck disable=SC2329   # called by the EXIT trap
cleanup() {
    trap '' HUP INT TERM
    for job in $queue; do
        kill "${job#*:}" 2>/dev/null || true
    done
    wait
    [ -z "$TMP" ] || rm -rf "$TMP"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
TMP=$(mktemp -d)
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

[ -f "$BOOT" ] || sh tools/oracle/mkboot.sh "$BOOT"
sh tools/oracle/mkboot.sh --check "$BOOT"

# reap: wait for the oldest run; remember the first failure seen, in the order the runs started.
# The run stays in $queue until it has ended, so that cleanup stops it too.
failed=
running=0
reap() {
    job=${queue%% *}
    wait "${job#*:}" || failed=${failed:-${job%%:*}}
    queue=${queue#"$job"}
    queue=${queue# }
    running=$((running - 1))
}

while read -r i name version demo map tics; do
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
        tail -n 1 "$TMP/$failed.log" >&2
        exit 2
    fi
    # shellcheck disable=SC2046   # the fields of its line in $TMP/list
    set -- $(sed -n "${failed}p" "$TMP/list")
    die "$2: dostrace.py failed and wrote nothing on stderr"
fi

# Results in the corpus's order.
status=0
while read -r i name version demo map tics; do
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
exit "$status"
