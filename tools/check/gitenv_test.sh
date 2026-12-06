#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
#
# gitenv_test.sh: baseline.py, bincmp.sh and fetch_refs.sh leave alone the repository that
# GIT_DIR and GIT_INDEX_FILE name, and fetch_refs.sh --check counts a failing git status as
# not ok. Prints one line per case, `ok NAME` or `FAIL NAME: what it saw`.
#
# Exit status: 0 every case ok, 1 a case failed, 2 cannot run.

LC_ALL=C
export LC_ALL

# Remove what `git rev-parse --local-env-vars` lists, such as GIT_DIR, before any other git
# command: only the three commands under test get GIT_DIR and GIT_INDEX_FILE.
git_vars=$(env -i PATH="$PATH" git rev-parse --local-env-vars 2>/dev/null) || {
    echo "gitenv_test: git rev-parse --local-env-vars failed" >&2
    exit 2
}
# shellcheck disable=SC2086 # one name per field
unset $git_vars

ROOT=$(cd "$(dirname "$0")/../.." && pwd) || exit 2
cd "$ROOT" || exit 2

# The script's temporary files, and those the tools make under TMPDIR, live under $tmp.
# fetch_refs.sh still unpacks into build/refs/.ken-check and removes it, as before.
tmp=$(mktemp -d 2>/dev/null) || {
    echo "gitenv_test: no temporary directory" >&2
    exit 2
}
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT TERM HUP
TMPDIR=$tmp
export TMPDIR

if ! sh tools/check/fetch_refs.sh >"$tmp/fetch.out" 2>&1; then
    echo "gitenv_test: sh tools/check/fetch_refs.sh failed" >&2
    exit 2
fi

repo=$tmp/repo
failed=0

# on_repo ARGS...: git on the throwaway, named by options and not by the environment.
on_repo() {
    git --git-dir="$repo/.git" --work-tree="$repo" "$@"
}

# make_repo: a new throwaway repository of one commit at $repo.
make_repo() {
    rm -rf "$repo"
    git -c init.defaultBranch=main init -q "$repo" || return 1
    echo throwaway >"$repo/file" || return 1
    on_repo add file || return 1
    on_repo -c user.name=t -c user.email=t@t -c commit.gpgsign=false commit -q -m t
}

# snap DIR: one file in DIR for each thing a case compares of the throwaway. The status does
# not refresh the index, so that this script itself does not write it.
snap() {
    mkdir "$1" || return 1
    on_repo rev-parse HEAD >"$1/HEAD" 2>&1
    on_repo symbolic-ref HEAD >"$1/symbolic-ref" 2>&1
    on_repo rev-list --all --count >"$1/commits" 2>&1
    on_repo worktree list >"$1/worktrees" 2>&1
    on_repo --no-optional-locks status --porcelain >"$1/status" 2>&1
    { sha256sum <"$repo/.git/index"; } >"$1/index" 2>&1
}

# report NAME SEEN: print the line of a case; SEEN empty means ok.
report() {
    if [ -z "$2" ]; then
        echo "ok $1"
        return
    fi
    echo "FAIL $1:$2"
    failed=1
}

# repo_case NAME COMMAND...: run COMMAND with GIT_DIR and GIT_INDEX_FILE naming a new
# throwaway. The case passes when COMMAND exits 0 and leaves the throwaway as it was.
repo_case() {
    name=$1
    shift
    rm -rf "$tmp/before" "$tmp/after"
    if ! make_repo >"$tmp/out" 2>&1 || ! snap "$tmp/before"; then
        report "$name" " cannot make the throwaway repository"
        return
    fi
    GIT_DIR="$repo/.git" GIT_INDEX_FILE="$repo/.git/index" "$@" >"$tmp/out" 2>&1
    got=$?
    snap "$tmp/after"
    seen=
    if [ "$got" -ne 0 ]; then
        seen=" exit $got"
    fi
    for item in HEAD symbolic-ref commits worktrees index; do
        if ! cmp -s "$tmp/before/$item" "$tmp/after/$item"; then
            seen="$seen $item changed"
        fi
    done
    if [ -s "$tmp/after/status" ]; then
        seen="$seen status not empty"
    fi
    report "$name" "$seen"
}

repo_case baseline.py python3 tools/check/baseline.py --self-test
repo_case bincmp.sh sh tools/check/bincmp.sh --self-test
repo_case fetch_refs.sh sh tools/check/fetch_refs.sh --check

# A git that fails on status, first in PATH: fetch_refs.sh --check must not take that for ok.
real_git=$(command -v git)
mkdir "$tmp/bin"
cat >"$tmp/bin/git" <<EOF
#!/bin/sh
for arg in "\$@"; do
    if [ "\$arg" = status ]; then
        exit 1
    fi
done
exec '$real_git' "\$@"
EOF
chmod +x "$tmp/bin/git"
PATH="$tmp/bin:$PATH" sh tools/check/fetch_refs.sh --check >"$tmp/out" 2>&1
got=$?
seen=
if [ "$got" -ne 1 ]; then
    seen=" exit $got, want 1"
fi
report "fetch_refs.sh status" "$seen"

exit "$failed"
