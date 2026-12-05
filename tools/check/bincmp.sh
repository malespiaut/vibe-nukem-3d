#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
#
# bincmp.sh BASE HEAD: exit 0 when the two commits compile to the same code, object by object.
# bincmp.sh --self-test: check this script on throwaway commits in a temporary clone.
#
# Exit status: 0 equal, 1 different, 2 usage or build error.

LC_ALL=C
export LC_ALL

usage() {
    echo "usage: sh tools/check/bincmp.sh BASE HEAD | --self-test" >&2
    exit 2
}

# Everything temporary lives under $tmp; worktrees of the caller's repository are listed in
# $own_wts so that they are removed on any exit.
tmp=$(mktemp -d) || exit 2
tmp=$(cd "$tmp" && pwd -P) || exit 2
own_repo=
own_wts=

# shellcheck disable=SC2329 # run by the EXIT trap
cleanup() {
    for wt in $own_wts; do
        git -C "$own_repo" worktree remove --force "$wt" >/dev/null 2>&1
    done
    rm -rf "$tmp"
    if [ -n "$own_repo" ]; then
        git -C "$own_repo" worktree prune
    fi
}
trap cleanup EXIT
trap 'exit 130' INT TERM HUP

# build_commit REPO SHA DIR: check SHA out in a worktree at DIR and build it there. A DIR that
# already holds a build is kept: the self-test builds each commit once.
build_commit() {
    if [ -d "$3/build" ]; then
        return 0
    fi
    if ! git -C "$1" worktree add -q --detach "$3" "$2"; then
        echo "bincmp: cannot check out $2" >&2
        return 2
    fi
    if [ "$1" = "$own_repo" ]; then
        own_wts="$own_wts $3"
    fi
    log="$3.log"
    if ! cmake -B "$3/build" -S "$3" -DCMAKE_C_FLAGS="-g0 -ffile-prefix-map=$3=." \
        >"$log" 2>&1 || ! cmake --build "$3/build" -j8 >>"$log" 2>&1; then
        tail -n 30 "$log" >&2
        echo "bincmp: build of $2 failed" >&2
        return 2
    fi
}

# describe OBJ: one line per compared property of the object file OBJ.
describe() {
    readelf -SW "$1" | sed -n 's/^ *\[ *[0-9]*\] //p' |
        awk '$1 ~ /^\.(text|rodata|data|bss)/ { print $1, $5 }' >"$tmp/sections" || return 2
    while read -r sec size; do
        echo "section $sec size 0x$size"
        case $sec in
        .bss*) continue ;;
        esac
        objcopy -O binary --only-section="$sec" "$1" "$tmp/bytes" || return 2
        od -A x -v -t x1 "$tmp/bytes" | sed "s/^/bytes $sec /"
    done <"$tmp/sections"

    # Offset, type, symbol index (Info without its low 32 bits) and addend; no symbol name.
    readelf -rW "$1" | awk '
        /^Relocation section/ { sec = $3; next }
        $1 ~ /^[0-9a-f]+$/ && $2 ~ /^[0-9a-f]+$/ && NF >= 3 {
            idx = substr($2, 1, length($2) - 8)
            add = ""
            if ($(NF - 1) == "+" || $(NF - 1) == "-") { add = $(NF - 1) $NF }
            else if (NF == 4) { add = $4 }
            print "reloc", sec, $1, $3, idx, add
        }'
}

# compare REPO BASE_SHA HEAD_SHA BASE_DIR HEAD_DIR: build both, print each object that differs.
compare() {
    build_commit "$1" "$2" "$4" || return 2
    build_commit "$1" "$3" "$5" || return 2
    (cd "$4/build" && find . -name '*.o' | sed 's|^\./||' | sort) >"$tmp/objs.base" || return 2
    (cd "$5/build" && find . -name '*.o' | sed 's|^\./||' | sort) >"$tmp/objs.head" || return 2
    sort -u "$tmp/objs.base" "$tmp/objs.head" >"$tmp/objs.all" || return 2
    differ=0
    while read -r obj; do
        if [ ! -f "$5/build/$obj" ]; then
            echo "$obj: only in BASE"
            differ=1
            continue
        fi
        if [ ! -f "$4/build/$obj" ]; then
            echo "$obj: only in HEAD"
            differ=1
            continue
        fi
        describe "$4/build/$obj" >"$tmp/desc.base" || return 2
        describe "$5/build/$obj" >"$tmp/desc.head" || return 2
        if cmp -s "$tmp/desc.base" "$tmp/desc.head"; then
            continue
        fi
        echo "$obj: differs (< BASE, > HEAD)"
        diff "$tmp/desc.base" "$tmp/desc.head" | grep '^[<>]' >"$tmp/diff"
        head -n 20 "$tmp/diff" | sed 's/^/    /'
        n=$(wc -l <"$tmp/diff")
        if [ "$n" -gt 20 ]; then
            echo "    ... $((n - 20)) more lines"
        fi
        differ=1
    done <"$tmp/objs.all"
    if [ "$differ" -ne 0 ]; then
        echo "assert and __LINE__ carry line numbers: a change that moves lines changes the code"
        return 1
    fi
    echo "bincmp: $(wc -l <"$tmp/objs.head") objects equal"
}

# Self-test fixture: its own files and library, appended to the build, so that the test does not
# depend on names of the game that renames will change. noinline keeps the static function a
# symbol of its own; the call in b.c names one of two functions that b.c both calls; d.c names
# only one of the functions it could call, and no variable of another file.
write_fixture() {
    mkdir -p "$1/bincmp-fixture" || return 1
    cat >"$1/bincmp-fixture/a.c" <<'EOF'
int fixture_count;
int fixture_data = 7;
static const int fixture_table[4] = { 11, 22, 33, 44 };
static char fixture_buf[64];
static __attribute__((noinline)) int fixture_helper(int x) { return x * 3 + fixture_buf[x]; }
int fixture_one(int x) { return fixture_helper(x) + fixture_table[x & 3] + fixture_count; }
int fixture_two(int x) { fixture_buf[x] = 1; return fixture_helper(x + 1) + fixture_data; }
int fixture_three(int x) { return x - 3; }
int fixture_four(int x) { return x - 4; }
EOF
    cat >"$1/bincmp-fixture/b.c" <<'EOF'
extern int fixture_count;
int fixture_one(int x);
int fixture_two(int x);
int fixture_f(int x) { fixture_count++; return fixture_one(x); }
int fixture_g(int x) { return fixture_two(x); }
EOF
    cat >"$1/bincmp-fixture/d.c" <<'EOF'
int fixture_mine;
int fixture_three(int x);
int fixture_four(int x);
int fixture_h(int x) { return fixture_three(x) * 2 + fixture_mine; }
EOF
    echo 'int fixture_c(int x) { return x; }' >"$1/bincmp-fixture/c.c"
    printf '%s %s\n' 'add_library(bincmp_fixture STATIC bincmp-fixture/a.c' \
        'bincmp-fixture/d.c bincmp-fixture/b.c)' >>"$1/CMakeLists.txt"
}

# commit_case NAME SED_SCRIPT FILE...: from the fixture commit, edit FILEs and commit. Prints the
# new commit; fails when the edit changed nothing.
commit_case() {
    name=$1
    script=$2
    shift 2
    git -C "$clone" checkout -q --detach "$fixture" || return 1
    for f in "$@"; do
        sed "$script" "$clone/$f" >"$tmp/edit" && cp "$tmp/edit" "$clone/$f" || return 1
    done
    if git -C "$clone" diff --quiet; then
        echo "self-test: case '$name' changed nothing" >&2
        return 1
    fi
    git -C "$clone" -c user.name=bincmp -c user.email=bincmp@invalid commit -q -am "$name" ||
        return 1
    git -C "$clone" rev-parse HEAD
}

# run_case NAME WANT SED_SCRIPT FILE...: make the case, compare it with the fixture commit and
# check that the exit status is WANT (0 passes, 1 fails).
run_case() {
    name=$1
    want=$2
    shift 2
    sha=$(commit_case "$name" "$@") || return 1
    compare "$clone" "$fixture" "$sha" "$tmp/wt-$fixture" "$tmp/wt-$sha" >"$tmp/out" 2>&1
    got=$?
    if [ "$got" -eq 1 ] && ! grep -q '^assert and __LINE__ carry line numbers' "$tmp/out"; then
        got="1 without the closing line"
    fi
    if [ "$got" != "$want" ]; then
        cat "$tmp/out"
        echo "self-test: FAIL $name: exit $got, want $want"
        failed=1
        return 0
    fi
    echo "self-test: ok   $name: exit $got"
}

self_test() {
    top=$(git rev-parse --show-toplevel) || return 2
    clone="$tmp/clone"
    git clone -q --shared --no-checkout "$top" "$clone" || return 2
    git -C "$clone" checkout -q --detach "$(git -C "$top" rev-parse HEAD)" || return 2
    write_fixture "$clone" || return 2
    git -C "$clone" add bincmp-fixture CMakeLists.txt || return 2
    git -C "$clone" -c user.name=bincmp -c user.email=bincmp@invalid commit -q -m fixture ||
        return 2
    fixture=$(git -C "$clone" rev-parse HEAD) || return 2
    failed=0

    a=bincmp-fixture/a.c
    b=bincmp-fixture/b.c
    d=bincmp-fixture/d.c
    run_case "rename a static function" 0 's/fixture_helper/fixture_aide/g' $a || return 2
    run_case "rename a global variable two files use" 0 's/fixture_count/fixture_total/g' \
        $a $b || return 2
    run_case "change a constant in .text" 1 's/x \* 3/x * 5/' $a || return 2
    run_case "change a constant in .rodata" 1 's/33, 44/33, 45/' $a || return 2
    run_case "change a constant in .data" 1 's/fixture_data = 7/fixture_data = 8/' $a || return 2
    run_case "change a constant in .bss" 1 's/fixture_buf\[64\]/fixture_buf[128]/' $a ||
        return 2
    run_case "make a call go to another function" 1 \
        's/return fixture_one(x)/return fixture_two(x)/' $b || return 2
    run_case "add a source file to the build" 1 \
        's|bincmp-fixture/b.c)|bincmp-fixture/b.c bincmp-fixture/c.c)|' CMakeLists.txt || return 2
    run_case "make a call go to a function its file names nowhere else" 1 \
        's/return fixture_three(x)/return fixture_four(x)/' $d || return 2
    run_case "rename a variable onto a variable of another file" 1 \
        's/fixture_mine/fixture_count/g' $d || return 2
    if [ "$failed" -ne 0 ]; then
        echo "self-test: FAILED"
        return 1
    fi
    echo "self-test: passed"
}

if [ "$#" -eq 1 ] && [ "$1" = "--self-test" ]; then
    self_test
    exit $?
fi
if [ "$#" -ne 2 ]; then
    usage
fi
own_repo=$(git rev-parse --show-toplevel) || exit 2
base=$(git rev-parse --verify -q "$1^{commit}") || usage
head=$(git rev-parse --verify -q "$2^{commit}") || usage
compare "$own_repo" "$base" "$head" "$tmp/base" "$tmp/head"
exit $?
