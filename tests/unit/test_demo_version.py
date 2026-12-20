#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""The port plays a demo whose version byte is 117 and no other.

Usage: test_demo_version.py DUKE3D

The demo tools/trace/mkdemo.py makes of tests/demos/walk.txt, with byte 4, the version, set to
117, 27, 28, 116, 118 and 119 in turn. Each is played by DUKE3D in a new directory under
TMPDIR that holds links to the GRP and the CON files of $DN3D_GAMEFILES/1.5/c-drive/DUKE3D and
a copy of tools/oracle/duke3d.cfg, with DN3D_TRACE, DN3D_TRACE_TICS=1, DN3D_UNTIMED=1 and SDL's
dummy drivers. 117: one trace line, and the port exits by itself within PLAY_S. Each other
version: no trace line in REFUSED_S, then the port is killed. Prints `demo_version ok` and
exits 0 when each gives what it should; else an assertion fails.

TERM, HUP or INT, those the host's Python names, while a play runs: the port is killed, the
directory under TMPDIR removed and the status is 1, with nothing on stderr and no
`demo_version ok`. The handler main sets first only notes the signal, and main looks for one
after each play. At another moment a noted signal cuts the next play short and is seen after
it; where no play follows it changes nothing. Before main, during Python's start, they act
as Python's defaults. While Python ends, its handlers gone, one kills the test: its
directory is removed and its lines are printed by then.
"""
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "trace"))
import mkdemo  # noqa: E402

VERSION_AT = 4
PLAYED = 117
REFUSED = (27, 28, 116, 118, 119)
PLAY_S = 120
REFUSED_S = 6
POLL_S = 0.1
STOP_SIGNALS = tuple(getattr(signal, n) for n in ("SIGTERM", "SIGHUP", "SIGINT")
                     if hasattr(signal, n))
stopped = []


def on_signal(signum, frame):
    """Note the signal; play and main act on it, so no cleanup is skipped."""
    stopped.append(signum)


def play(exe, install, demo, top):
    """(trace lines, exited by itself) of exe playing demo in a new directory under top.

    A signal ends the wait as the limit does: exe is killed.
    """
    tmp = tempfile.mkdtemp(dir=top)
    os.symlink(os.path.join(install, "DUKE3D.GRP"), os.path.join(tmp, "duke3d.grp"))
    for con in ("DEFS.CON", "GAME.CON", "USER.CON"):
        if os.path.isfile(os.path.join(install, con)):
            os.symlink(os.path.join(install, con), os.path.join(tmp, con))
    shutil.copyfile(os.path.join(ROOT, "tools", "oracle", "duke3d.cfg"),
                    os.path.join(tmp, "duke3d.cfg"))
    with open(os.path.join(tmp, "walk.dmo"), "wb") as f:
        f.write(demo)
    trace = os.path.join(tmp, "port.trace")
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", DN3D_TRACE=trace,
               DN3D_TRACE_TICS="1", DN3D_UNTIMED="1")
    env.pop("DN3D_INPUT", None)
    limit = PLAY_S if demo[VERSION_AT] == PLAYED else REFUSED_S
    proc = subprocess.Popen([exe, "/dwalk.dmo"], cwd=tmp, env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        start = time.monotonic()
        while not stopped and proc.poll() is None and time.monotonic() - start < limit:
            time.sleep(POLL_S)
        exited = proc.poll() is not None
    finally:
        proc.kill()
        proc.wait()
    try:
        with open(trace) as f:
            lines = f.read().splitlines()
    except FileNotFoundError:
        lines = []
    return lines, exited


def main(argv):
    for s in STOP_SIGNALS:
        signal.signal(s, on_signal)
    assert len(argv) == 1, __doc__
    exe = os.path.abspath(argv[0])
    gamefiles = os.environ.get("DN3D_GAMEFILES")
    assert gamefiles, "DN3D_GAMEFILES is not set"
    install = os.path.join(os.path.abspath(gamefiles), "1.5", "c-drive", "DUKE3D")
    walk = mkdemo.demo_from_script(os.path.join(ROOT, "tests", "demos", "walk.txt"))
    top = tempfile.mkdtemp(prefix="demo_version.")
    results = {}
    try:
        for version in (PLAYED,) + REFUSED:
            demo = bytearray(walk)
            demo[VERSION_AT] = version
            results[version] = play(exe, install, bytes(demo), top)
            if stopped:
                return 1
            lines, exited = results[version]
            print("version %d: %d trace lines, %s" % (
                version, len(lines), "exited" if exited else "killed"))
    finally:
        shutil.rmtree(top)
    lines, exited = results[PLAYED]
    assert len(lines) == 1, lines
    assert exited, "the port did not exit"
    for version in REFUSED:
        assert results[version][0] == [], (version, results[version])
    print("demo_version ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
