#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""The port's start-up with and without a GRP (M7-01).

Usage: test_start.py SOURCE DUKE3D [EMULATOR...]

In a new directory under TMPDIR: a copy of DUKE3D in bin/ and an empty working directory cwd/.
The copy is started in cwd, through EMULATOR when it is given, with SDL's dummy drivers, a pipe
on standard input that is held open and never written to, and a kill after 20 seconds. Its
standard output is read:

- no GRP: exit 2; the first line is `vibe-nukem-3d VERSION`, VERSION being what
  `git describe --tags --always --dirty` prints in SOURCE, or `unknown` when it fails, and the
  second is empty; one scanning line for `./`, one for bin/ and the refusal; no video
  driver line; cwd stays empty;
- a GRP in bin/ alone: exit 2 and the line of unknown data with its path in bin/;
- a GRP in cwd/ and another in bin/: the one of cwd/, and one scanning line.

The GRPs hold no file: `KenSilverman`, four zero bytes, and for the one of bin/ a fifth zero
byte, so that their SHA-1 tell them apart. Prints `start ok` and exits 0 when each case gives
what it should; else an assertion fails.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

GRP_CWD = b"KenSilverman" + bytes(4)
GRP_BIN = GRP_CWD + bytes(1)
KILL_S = 20
SCAN = "Scanning directory '%s' for a GRP file like 'duke3d*.grp'."
REFUSAL = "No game data: no GRP file like 'duke3d*.grp' could be opened in those directories."
UNKNOWN = "Unknown game data: %s has SHA-1 %s."


def git_version(source):
    """What the build should have taken from git in source, or `unknown`."""
    try:
        done = subprocess.run(["git", "describe", "--tags", "--always", "--dirty"], cwd=source,
                              capture_output=True, text=True)
    except OSError:
        return "unknown"
    if done.returncode != 0 or done.stdout.strip() == "":
        return "unknown"
    return done.stdout.strip()


def run(command, cwd):
    """(exit status, lines of standard output) of command started in cwd; -9 when killed.
    Standard error is printed, not returned: Wine writes its own lines there."""
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    env.pop("DISPLAY", None)
    env.pop("WAYLAND_DISPLAY", None)
    out_path = os.path.join(os.path.dirname(cwd), "out.txt")
    err_path = os.path.join(os.path.dirname(cwd), "err.txt")
    with open(out_path, "wb") as out, open(err_path, "wb") as err:
        proc = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=out,
                                stderr=err)
    try:
        proc.wait(timeout=KILL_S)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
    finally:
        proc.stdin.close()
    with open(err_path, "rb") as f:
        print(f.read().decode("latin-1"))
    with open(out_path, "rb") as f:
        text = f.read().decode("latin-1")
    print(text)
    return proc.returncode, text.replace("\r\n", "\n").split("\n")


def program_dir(lines):
    """The directory of the second scanning line, which the port took for its own."""
    scans = [line for line in lines if line.startswith("Scanning directory '")]
    assert len(scans) == 2, scans
    return scans[1][len("Scanning directory '"):].split("'")[0]


def write(path, data):
    with open(path, "wb") as f:
        f.write(data)


def case_none(command, cwd, version):
    status, lines = run(command, cwd)
    assert status == 2, status
    assert lines[0] == "vibe-nukem-3d " + version, lines[0]
    assert lines[1] == "", lines[1]
    assert lines.count(SCAN % "./") == 1, lines
    where = program_dir(lines)
    assert where.rstrip("/\\").endswith("bin"), where
    assert REFUSAL in lines, lines
    assert not any(line.startswith("Video Driver") for line in lines), lines
    assert os.listdir(cwd) == [], os.listdir(cwd)


def case_beside(command, cwd, bin_dir):
    write(os.path.join(bin_dir, "duke3d.grp"), GRP_BIN)
    status, lines = run(command, cwd)
    assert status == 2, status
    path = program_dir(lines) + "duke3d.grp"
    assert UNKNOWN % (path, hashlib.sha1(GRP_BIN).hexdigest()) in lines, lines


def case_both(command, cwd):
    write(os.path.join(cwd, "duke3d.grp"), GRP_CWD)
    status, lines = run(command, cwd)
    assert status == 2, status
    assert UNKNOWN % ("duke3d.grp", hashlib.sha1(GRP_CWD).hexdigest()) in lines, lines
    assert [line for line in lines if line.startswith("Scanning")] == [SCAN % "./"], lines


def main(argv):
    assert len(argv) >= 2, __doc__
    source = os.path.abspath(argv[0])
    exe = os.path.abspath(argv[1])
    top = tempfile.mkdtemp(prefix="start.")
    try:
        bin_dir = os.path.join(top, "bin")
        cwd = os.path.join(top, "cwd")
        os.mkdir(bin_dir)
        os.mkdir(cwd)
        copy = os.path.join(bin_dir, os.path.basename(exe))
        shutil.copy2(exe, copy)
        command = argv[2:] + [copy]

        case_none(command, cwd, git_version(source))
        case_beside(command, cwd, bin_dir)
        case_both(command, cwd)
    finally:
        shutil.rmtree(top)
    print("start ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
