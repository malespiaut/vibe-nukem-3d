#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Fetch the pinned reference sources (AGENTS.md section 3) into build/refs.
# They are read, never built and never run. Nothing of them is committed.
#   fetch_refs.sh           fetch every directory that is missing or not at its pin
#   fetch_refs.sh --check   exit 1 when a directory is missing or not at its pin
set -euf

KEN_URL=https://advsys.net/ken/buildsrc/kenbuild.zip
KEN_SHA=704a5eee1b722ed5f452d3fb1aff197f0d201ff9737839846268c6b1e07f8e1f

# One line per git directory: name, repository, commit. Split on blanks, never globbed.
GIT_REFS='
2003 https://github.com/videogamepreservation/dukenukem3d ef609159bd352985a0c63734a11241d86c873fe5
recon https://github.com/gamesrc-ver-recreation/duke3d fdb214ceea671341aa03d54d09fb7fe47940d3b7
recon-build https://github.com/gamesrc-ver-recreation/build 88ffca1bdb8d93c731f6d02e62ae5119393bc73b
r13 https://github.com/abedegno/duke3d-1.3d 69037cb710a2017f55da983754fc72e225789cc0
'

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
REFS=$ROOT/build/refs

# Keep git on the fetched repositories, away from this checkout, and never prompting: remove
# what `git rev-parse --local-env-vars` lists, such as GIT_DIR and GIT_INDEX_FILE.
git_vars=$(env -i PATH="$PATH" git rev-parse --local-env-vars)
# shellcheck disable=SC2086 # one name per field
unset $git_vars
export GIT_TERMINAL_PROMPT=0

# git_ok DIR SHA: DIR is its own repository, HEAD is SHA, and git status succeeds and finds no
# file that differs from it.
git_ok() {
    [ -d "$1/.git" ] || return 1
    [ "$(git -C "$1" rev-parse HEAD 2>/dev/null)" = "$2" ] || return 1
    changes=$(git -C "$1" status --porcelain --untracked-files=all) || return 1
    [ -z "$changes" ]
}

# git_get DIR URL SHA: shallow fetch of the one pinned commit.
git_get() {
    rm -rf "$1"
    git init -q "$1"
    git -C "$1" fetch -q --depth 1 "$2" "$3"
    git -C "$1" -c advice.detachedHead=false checkout -q FETCH_HEAD
}

# ken_zip_ok: the cached archive has the pinned sha256.
ken_zip_ok() {
    [ -f "$REFS/kenbuild.zip" ] || return 1
    [ "$(sha256sum "$REFS/kenbuild.zip" | cut -d' ' -f1)" = "$KEN_SHA" ]
}

# ken_unpack DEST: the archive, and its SRC.ZIP into DEST/SRC so that KEN: citations open as files.
ken_unpack() {
    unzip -q "$REFS/kenbuild.zip" -d "$1"
    unzip -q "$1/SRC.ZIP" -d "$1/SRC"
}

# ken_ok: build/refs/ken holds exactly what ken_unpack makes of the pinned archive.
ken_ok() {
    [ -d "$REFS/ken" ] || return 1
    ken_zip_ok || return 1
    rm -rf "$REFS/.ken-check"
    ken_unpack "$REFS/.ken-check"
    status=0
    diff -r "$REFS/.ken-check" "$REFS/ken" >/dev/null 2>&1 || status=1
    rm -rf "$REFS/.ken-check"
    return "$status"
}

# ken_get: download, refuse a hash mismatch, then unpack.
ken_get() {
    if ! ken_zip_ok; then
        curl -fsSL -o "$REFS/kenbuild.zip.part" "$KEN_URL"
        mv "$REFS/kenbuild.zip.part" "$REFS/kenbuild.zip"
    fi
    if ! ken_zip_ok; then
        rm -f "$REFS/kenbuild.zip"
        echo "fetch_refs: sha256 mismatch for kenbuild.zip" >&2
        exit 1
    fi
    rm -rf "$REFS/ken"
    ken_unpack "$REFS/ken"
}

# report NAME OK: print one line per directory; count the failures.
bad=0
report() {
    if [ "$2" = 0 ]; then
        echo "ok      $1"
        return
    fi
    echo "not ok  $1" >&2
    bad=$((bad + 1))
}

check() {
    # shellcheck disable=SC2086 # split into fields on purpose
    set -- $GIT_REFS
    while [ $# -ge 3 ]; do
        st=0
        git_ok "$REFS/$1" "$3" || st=1
        report "$1" "$st"
        shift 3
    done
    st=0
    ken_ok || st=1
    report ken "$st"
    [ "$bad" = 0 ] || exit 1
}

fetch() {
    # shellcheck disable=SC2086 # split into fields on purpose
    set -- $GIT_REFS
    while [ $# -ge 3 ]; do
        if ! git_ok "$REFS/$1" "$3"; then
            echo "fetch   $1 $3"
            git_get "$REFS/$1" "$2" "$3"
            git_ok "$REFS/$1" "$3" || { echo "fetch_refs: $1 not at $3" >&2; exit 1; }
        fi
        shift 3
    done
    ken_ok && return
    echo "fetch   ken $KEN_SHA"
    ken_get
}

mkdir -p "$REFS"
case "${1-}" in
    '') fetch ;;
    --check) check ;;
    *) echo "usage: fetch_refs.sh [--check]" >&2; exit 2 ;;
esac
