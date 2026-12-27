#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
#
# bincmp.sh BASE HEAD: exit 0 when the two commits compile to the same code, object by object
# and program by program.
# bincmp.sh --self-test: check this script on throwaway commits in a temporary clone.
#
# Two objects of the same path are equal when their .text*, .rodata*, .data*, .tdata*, .bss* and
# .tbss* sections have the same sizes, the first four the same bytes, their relocations the same
# offset, type, symbol index and addend, and their symbols, paired by index, the same value, size,
# type, binding, visibility and section index. Names of GLOBAL and WEAK symbols, paired over all
# objects whose symbol tables match, must be a one-to-one renaming, and a name no object of its
# build defines keeps its name. LOCAL names are not compared.
#
# Programs are the executable ELF files of the build outside CMakeFiles directories. Two programs
# of the same path are equal when their dynamic symbols have the same type, binding, visibility,
# name with version and UND or not, in any order: a rename onto a name that a shared library
# defines binds the two. The bytes of a program are not compared.
#
# Exit status: 0 equal, 1 different, 2 usage, build or tool error.

LC_ALL=C
export LC_ALL

# Remove what `git rev-parse --local-env-vars` lists, such as GIT_DIR: git exports them to hooks,
# and a git command that inherits them works on the repository they name.
git_vars=$(env -i PATH="$PATH" git rev-parse --local-env-vars) || exit 2
# shellcheck disable=SC2086 # one name per field
unset $git_vars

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
    # The build finds no git repository, so that it holds the version "unknown" and not the id of
    # its commit (Platform/src/plat_version.cmake): no two commits would compile to the same code.
    if ! cmake -B "$3/build" -S "$3" -DCMAKE_C_FLAGS="-g0 -ffile-prefix-map=$3=." \
        >"$log" 2>&1 ||
        ! GIT_DIR="$tmp/no-repository" cmake --build "$3/build" -j8 >>"$log" 2>&1; then
        tail -n 30 "$log" >&2
        echo "bincmp: build of $2 failed" >&2
        return 2
    fi
}

# read_obj OBJ SIDE: describe OBJ into $tmp/desc.SIDE and list its globals in $tmp/glob.SIDE.
read_obj() {
    readelf -W -S -r -s "$1" >"$tmp/readelf" || return 2
    describe "$1" >"$tmp/desc.$2" || return 2
    globals >"$tmp/glob.$2"
}

# describe OBJ: one line per compared property of the object file OBJ, whose sections,
# relocations and symbols are in $tmp/readelf.
describe() {
    sed -n 's/^ *\[ *[0-9]*\] //p' "$tmp/readelf" |
        awk '$1 ~ /^\.(text|rodata|data|bss|tdata|tbss)/ { print $1, $5 }' >"$tmp/sections" ||
        return 2
    while read -r sec size; do
        echo "section $sec size 0x$size"
        case $sec in
        .bss* | .tbss*) continue ;;
        esac
        objcopy -O binary --only-section="$sec" "$1" "$tmp/bytes" || return 2
        od -A x -v -t x1 "$tmp/bytes" >"$tmp/od" || return 2
        sed "s/^/bytes $sec /" "$tmp/od"
    done <"$tmp/sections"

    # Offset, type, symbol index (Info without its low 32 bits) and addend; no symbol name.
    awk '
        /^Relocation section/ { sec = $3; next }
        $1 ~ /^[0-9a-f]+$/ && $2 ~ /^[0-9a-f]+$/ && NF >= 3 {
            idx = substr($2, 1, length($2) - 8)
            add = ""
            if ($(NF - 1) == "+" || $(NF - 1) == "-") { add = $(NF - 1) $NF }
            else if (NF == 4) { add = $4 }
            print "reloc", sec, $1, $3, idx, add
        }' "$tmp/readelf"

    # Index, value, size, type, binding, visibility and section index; no name.
    awk '$1 ~ /^[0-9]+:$/ { print "symbol", $1, $2, $3, $4, $5, $6, $7 }' "$tmp/readelf"
}

# programs DIR: each file under DIR, outside directories named CMakeFiles, that is executable
# and starts with the four bytes of an ELF file.
programs() {
    (cd "$1" && find . -name CMakeFiles -prune -o -type f -perm -u+x -print) >"$tmp/exe" ||
        return 2
    sed 's|^\./||' "$tmp/exe" | sort >"$tmp/exe.sorted" || return 2
    while read -r f; do
        od -A n -t x1 -N 4 "$1/$f" >"$tmp/magic" || return 2
        if [ "$(tr -d ' \n' <"$tmp/magic")" = 7f454c46 ]; then
            echo "$f"
        fi
    done <"$tmp/exe.sorted"
}

# dynsyms PROG: type, binding, visibility, UND or defined, and name with version of each
# dynamic symbol of PROG, sorted.
dynsyms() {
    readelf --dyn-syms -W "$1" >"$tmp/readelf" || return 2
    awk '$1 ~ /^[0-9]+:$/ { print "dynsym", $4, $5, $6, ($7 == "UND" ? "UND" : "defined"), $8 }' \
        "$tmp/readelf" >"$tmp/dynsyms" || return 2
    sort "$tmp/dynsyms"
}

# print_diff NAME: print NAME and the lines in which $tmp/desc.base and $tmp/desc.head differ.
print_diff() {
    echo "$1: differs (< BASE, > HEAD)"
    diff "$tmp/desc.base" "$tmp/desc.head" | grep '^[<>]' >"$tmp/diff"
    head -n 20 "$tmp/diff" | sed 's/^/    /'
    n=$(wc -l <"$tmp/diff")
    if [ "$n" -gt 20 ]; then
        echo "    ... $((n - 20)) more lines"
    fi
}

# compare_progs BASE_DIR HEAD_DIR: print each program that differs. Return 1 when one does, 2
# when a tool fails.
compare_progs() {
    programs "$1/build" >"$tmp/progs.base" || return 2
    programs "$2/build" >"$tmp/progs.head" || return 2
    sort -u "$tmp/progs.base" "$tmp/progs.head" >"$tmp/progs.all" || return 2
    pdiffer=0
    while read -r prog; do
        if ! grep -qxF "$prog" "$tmp/progs.head"; then
            echo "$prog: only in BASE"
            pdiffer=1
            continue
        fi
        if ! grep -qxF "$prog" "$tmp/progs.base"; then
            echo "$prog: only in HEAD"
            pdiffer=1
            continue
        fi
        if ! dynsyms "$1/build/$prog" >"$tmp/desc.base" ||
            ! dynsyms "$2/build/$prog" >"$tmp/desc.head"; then
            echo "bincmp: cannot read $prog" >&2
            return 2
        fi
        if ! cmp -s "$tmp/desc.base" "$tmp/desc.head"; then
            print_diff "$prog"
            pdiffer=1
        fi
    done <"$tmp/progs.all"
    return "$pdiffer"
}

# globals: index, section index and name of each GLOBAL or WEAK symbol in $tmp/readelf.
globals() {
    awk '$1 ~ /^[0-9]+:$/ && ($5 == "GLOBAL" || $5 == "WEAK") { print $1, $7, $8 }' \
        "$tmp/readelf"
}

# bad_names: each pair of global names, BASE and HEAD, that is not part of a one-to-one renaming
# of names the builds define, with the objects that hold the pair and why it is rejected.
bad_names() {
    awk '
        FILENAME == ARGV[1] { defb[$1] = 1; next }
        FILENAME == ARGV[2] { defh[$1] = 1; next }
        {
            pair = $2 " " $3
            objs[pair] = objs[pair] " " $1
            if (!(pair in seen)) { seen[pair] = 1; nb[$2]++; nh[$3]++ }
        }
        END {
            for (pair in seen) {
                split(pair, n, " ")
                why = ""
                if (nb[n[1]] > 1) { why = why "; BASE " n[1] " has more than one HEAD name" }
                if (nh[n[2]] > 1) { why = why "; HEAD " n[2] " has more than one BASE name" }
                undef = !(n[1] in defb) || !(n[2] in defh)
                if (n[1] != n[2] && undef) { why = why "; a name no object defines changes" }
                if (why != "") { print "symbol " n[1] " -> " n[2] " in" objs[pair] why }
            }
        }' "$tmp/defs.base" "$tmp/defs.head" "$tmp/pairs" >"$tmp/names.raw" || return 2
    sort "$tmp/names.raw"
}

# compare REPO BASE_SHA HEAD_SHA BASE_DIR HEAD_DIR: build both, print each object and program
# that differs.
compare() {
    build_commit "$1" "$2" "$4" || return 2
    build_commit "$1" "$3" "$5" || return 2
    (cd "$4/build" && find . -name '*.o' | sed 's|^\./||' | sort) >"$tmp/objs.base" || return 2
    (cd "$5/build" && find . -name '*.o' | sed 's|^\./||' | sort) >"$tmp/objs.head" || return 2
    sort -u "$tmp/objs.base" "$tmp/objs.head" >"$tmp/objs.all" || return 2
    : >"$tmp/defs.base"
    : >"$tmp/defs.head"
    : >"$tmp/pairs"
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
        if ! read_obj "$4/build/$obj" base || ! read_obj "$5/build/$obj" head; then
            echo "bincmp: cannot read $obj" >&2
            return 2
        fi
        awk '$2 != "UND" { print $3 }' "$tmp/glob.base" >>"$tmp/defs.base"
        awk '$2 != "UND" { print $3 }' "$tmp/glob.head" >>"$tmp/defs.head"

        # Symbol tables equal but for names have the same indexes: line by line, names pair.
        grep '^symbol' "$tmp/desc.base" >"$tmp/syms.base"
        grep '^symbol' "$tmp/desc.head" >"$tmp/syms.head"
        if cmp -s "$tmp/syms.base" "$tmp/syms.head"; then
            paste -d ' ' "$tmp/glob.base" "$tmp/glob.head" |
                awk -v obj="$obj" '{ print obj, $3, $6 }' >>"$tmp/pairs"
        fi
        if cmp -s "$tmp/desc.base" "$tmp/desc.head"; then
            continue
        fi
        print_diff "$obj"
        differ=1
    done <"$tmp/objs.all"
    compare_progs "$4" "$5"
    case $? in
    0) ;;
    1) differ=1 ;;
    *) return 2 ;;
    esac
    bad_names >"$tmp/names" || return 2
    if [ -s "$tmp/names" ]; then
        cat "$tmp/names"
        differ=1
    fi
    if [ "$differ" -ne 0 ]; then
        echo "assert and __LINE__ carry line numbers: a change that moves lines changes the code"
        return 1
    fi
    echo "bincmp: $(wc -l <"$tmp/objs.head") objects equal"
}

# Self-test fixture: its own files and library, appended to the build, so that the test does not
# depend on names of the game that renames will change. noinline keeps the static function a
# symbol of its own; b.c calls fixture_one twice and fixture_two once. d.c calls fixture_three
# and only declares fixture_four, so its object holds no symbol of the second; it names no
# variable of another file; it declares two functions that no object defines. main.c is a
# program that calls into the library, so that b.c and a.c are linked into a program. a.c
# defines opterr, a variable of the C library: renamed to optopt, another, only a name of the
# program's dynamic symbols changes.
write_fixture() {
    mkdir -p "$1/bincmp-fixture" || return 1
    cat >"$1/bincmp-fixture/a.c" <<'EOF'
int fixture_count;
int opterr;
int fixture_data = 7;
_Thread_local int fixture_tls = 1;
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
int fixture_m(int x) { return fixture_one(x + 1) - 1; }
EOF
    cat >"$1/bincmp-fixture/d.c" <<'EOF'
int fixture_mine;
int fixture_arr[10];
int fixture_three(int x);
int fixture_four(int x);
int fixture_ext(int x);
int fixture_out(int x);
int fixture_h(int x) { return fixture_three(x) * 2 + fixture_mine; }
int fixture_k(int x) { return fixture_ext(x) * 2; }
EOF
    echo 'int fixture_c(int x) { return x; }' >"$1/bincmp-fixture/c.c"
    printf '%s %s\n' 'add_library(bincmp_fixture STATIC bincmp-fixture/a.c' \
        'bincmp-fixture/d.c bincmp-fixture/b.c)' >>"$1/CMakeLists.txt"
    cat >"$1/bincmp-fixture/main.c" <<'EOF'
int fixture_f(int x);
int main(void) { return fixture_f(0); }
EOF
    printf '%s\n%s\n' 'add_executable(bincmp_fixture_prog bincmp-fixture/main.c)' \
        'target_link_libraries(bincmp_fixture_prog bincmp_fixture)' >>"$1/CMakeLists.txt"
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
    report "$name" "$want" "$?"
}

# report NAME WANT GOT: print the result of a case whose output is in $tmp/out.
report() {
    name=$1
    want=$2
    got=$3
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
    run_case "make a call go to another function no object defines" 1 \
        's/return fixture_ext(x)/return fixture_out(x)/' $d || return 2
    run_case "grow a common array from 10 to 20 elements" 1 \
        's/fixture_arr\[10\]/fixture_arr[20]/' $d || return 2
    run_case "rename a function that another file calls" 0 's/fixture_one/fixture_first/g' \
        $a $b || return 2
    run_case "rename a function where it is defined, not where it is called" 1 \
        's/int fixture_three(int x) {/int fixture_tri(int x) {/' $a || return 2
    run_case "change the initial value of a thread-local variable" 1 \
        's/fixture_tls = 1/fixture_tls = 2/' $a || return 2
    run_case "make the second of two calls go to the other function" 1 \
        's/return fixture_one(x + 1)/return fixture_two(x + 1)/' $b || return 2
    run_case "make a function weak" 1 \
        's/^int fixture_four(int x) {/__attribute__((weak)) &/' $a || return 2
    run_case "hide a function" 1 \
        's/^int fixture_three(int x) {/__attribute__((visibility("hidden"))) &/' $a || return 2
    run_case "rename a variable to optind" 1 's/fixture_count/optind/g' $a $b || return 2
    run_case "rename a variable from opterr to optopt" 1 's/opterr/optopt/g' $a || return 2

    # A readelf that fails, first in PATH, on two commits already built.
    mkdir "$tmp/bin" && printf '#!/bin/sh\nexit 1\n' >"$tmp/bin/readelf" || return 2
    chmod +x "$tmp/bin/readelf" || return 2
    (
        PATH="$tmp/bin:$PATH"
        compare "$clone" "$fixture" "$fixture" "$tmp/wt-$fixture" "$tmp/wt-$fixture"
    ) >"$tmp/out" 2>&1
    report "a readelf that exits 1" 2 "$?"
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
