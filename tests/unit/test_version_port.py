#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""The port on a GRP no row of the version table names.

Usage: test_version_port.py DUKE3D

In a new directory under TMPDIR, a duke3d.grp of the 16 bytes KenSilverman and four zero
bytes. DUKE3D is started there three times with SDL's dummy drivers, a pipe on standard input
that is held open and never written to, and a kill after 20 seconds: with no argument, with
/y1.6 and with /y1.5. Prints `version_port ok` and exits 0 when each gives what it should; else
an assertion fails.
"""
import os
import shutil
import subprocess
import sys
import tempfile

GRP = b"KenSilverman" + bytes(4)
GRP_SHA1 = "3121a752b7623b6f78757a32ac7b10e3179abcd0"
KILL_S = 20
VERSIONS = "The versions are 1.3d, 1.4 and 1.5."


def run(exe, cwd, args):
    """(exit status, standard output) of exe started in cwd with args; -9 when killed."""
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    out_path = os.path.join(cwd, "out.txt")
    with open(out_path, "wb") as out:
        proc = subprocess.Popen([exe] + args, cwd=cwd, env=env, stdin=subprocess.PIPE,
                                stdout=out, stderr=subprocess.STDOUT)
    try:
        proc.wait(timeout=KILL_S)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
    finally:
        proc.stdin.close()
    with open(out_path, "rb") as f:
        return proc.returncode, f.read().decode("latin-1")


def main(argv):
    assert len(argv) == 1, __doc__
    exe = os.path.abspath(argv[0])
    top = tempfile.mkdtemp(prefix="version_port.")
    try:
        with open(os.path.join(top, "duke3d.grp"), "wb") as f:
            f.write(GRP)

        status, out = run(exe, top, [])
        print(out)
        assert status == 2, status
        assert ("Unknown game data: duke3d.grp has SHA-1 %s.\n" % GRP_SHA1
                + VERSIONS + " To play it as one of them, give /y and its name, as /y1.5.\n"
                in out)

        status, out = run(exe, top, ["/y1.6"])
        print(out)
        assert status == 2, status
        assert "/y1.6 is not a game version. %s\n" % VERSIONS in out

        status, out = run(exe, top, ["/y1.5"])
        print(out)
        assert "Game version 1.5, as /y says.\n" in out
        assert "Unknown game data" not in out
    finally:
        shutil.rmtree(top)
    print("version_port ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
