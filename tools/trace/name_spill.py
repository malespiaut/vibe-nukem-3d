#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""The name of 80 characters the port records: every one of them, in upper case.

Usage: name_spill.py [--exe PATH]

Records 5 tics as record.py does, with PlayerName set to 80 lower-case letters, the longest name
the 1.5 EXE's SCRIPT_GetString takes (EXE 1.5 0xa349c). Past the 32 bytes of myname the name
runs on into max_ammo_amount, which the CON has set before (RECON: GAME.C:7801-7804), and
getnames reads it back from there (RECON: GAME.C:7878-7881). Prints `80 characters` and exits 0
where the 512 bytes of ud.user_name in the header hold the name in upper case, then zero bytes,
and the duke3d.cfg the port leaves has the PlayerName line it was given (CONFIG_WriteSetup writes
none, RECON: CONFIG.C:722-766); else prints the offset of the first byte that differs or
`duke3d.cfg: another PlayerName`, or on stderr why the port failed, and exits 1. Exit 2 on a
usage error.
"""
import argparse
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkdemo  # noqa: E402
import record  # noqa: E402

LENGTH = 80
NAMES_AT = 30  # RECON: GAME.C:8598, after the 30 bytes of the header before it
NAMES_SIZE = 512  # ud.user_name, 16 names of 32 bytes (RECON: DUKE3D.H:311)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", default=os.path.join(record.ROOT, "build", "duke3d"))
    a = ap.parse_args(argv)
    gamefiles = os.environ.get("DN3D_GAMEFILES")
    if not gamefiles:
        print("name_spill.py: DN3D_GAMEFILES is not set", file=sys.stderr)
        return 2
    install = os.path.join(os.path.abspath(gamefiles), "1.5", "c-drive", "DUKE3D")
    name = "".join(chr(ord("a") + i % 26) for i in range(LENGTH))
    fields, runs = mkdemo.parse_script("ffire 1\ntic 5\n")
    fields["name"] = name
    with tempfile.TemporaryDirectory(prefix="name_spill-") as tmp:
        try:
            got = record.record(os.path.abspath(a.exe), install, fields, runs, tmp)
        except record.Failed as e:
            print("name_spill.py: %s" % e, file=sys.stderr)
            return 1
        with open(os.path.join(tmp, "duke3d.cfg"), "rb") as f:
            kept = b'PlayerName = "%s"' % name.encode("ascii") in f.read().splitlines()
    want = name.upper().encode("ascii").ljust(NAMES_SIZE, b"\0")
    names = got[NAMES_AT:NAMES_AT + NAMES_SIZE]
    if names != want:
        k = next((i for i, (x, y) in enumerate(zip(names, want)) if x != y), len(names))
        print("first difference at offset %d of ud.user_name" % k)
        return 1
    if not kept:
        print("duke3d.cfg: another PlayerName")
        return 1
    print("%d characters" % LENGTH)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
