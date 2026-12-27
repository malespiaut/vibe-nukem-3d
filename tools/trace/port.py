#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Trace of the port playing a 1.5 line of tests/corpus.txt, compared with its committed trace.

Usage: port.py NAME [--exe PATH] [--demo-file FILE] [--equal-tics N] [--columns LIST]
              [--seed-tics N]

Runs the port, build/duke3d of the tree or the PATH of --exe read from the directory port.py
was started in, with DN3D_TRACE, with DN3D_TRACE_TICS set to the corpus line's TICS, so that the
port exits by itself once it has written that many lines, and with DN3D_UNTIMED=1: each call of
the port's sampletimer then adds one tic to its clock, or none while the port holds a frame
(DN3D_FRAME_TICS), and reads no host clock. It runs in a
temporary directory that holds links to the GRP, to the demo and to each of DEFS.CON, GAME.CON and
USER.CON that the install has, $DN3D_GAMEFILES/1.5/c-drive/DUKE3D, and a copy of
tools/oracle/duke3d.cfg. For a replay, a line whose name has an @, the demo there is a copy, not a
link, whose bytes 5 and 6 are the volume and the level of the line's MAP less 1 (E2L3: 1 and 2);
its committed trace is short. For a line whose name starts with own/, the demo there is the file
tools/trace/mkdemo.py makes of its script, tests/demos/ and the rest of the name with .txt added,
made in the directory, not linked; its committed trace is full. --demo-file FILE, for an own
line: the bytes of FILE in place of that file, the script not read. A relative DN3D_GAMEFILES is
read from the directory port.py was started in. Stops the port when its trace has the corpus
line's TICS lines and it has not exited 5 seconds later, after 600 seconds, or on TERM, HUP or
INT, and removes the directory. Compares the first TICS lines with tests/traces/NAME.trace; a
tic the port did not reach differs.
For an own line that has the file tests/demos/ and the rest of the name with .cfg, duke3d.cfg is a
copy of that file (mkdemo.config_path), not of tools/oracle/duke3d.cfg.

With DN3D_FRAME_TICS in the environment, the copy of the configuration file, whichever it is, has
the keys ScreenGamma = 0 and Crosshairs = 0 added (frame_config): the EXE's defaults for a frame,
which the port's are not yet (M6-05).

DN3D_KEEP_TRACES=DIR, set and not empty: before the comparison, whatever it finds, the lines the
port wrote (complete lines, at most TICS) are written to DIR/NAME.trace, each with its newline,
the directories made as needed; a relative DIR is read from the directory port.py was started in.
Not set or empty: no file is written. A run stopped by a signal writes none.

Without --equal-tics and --seed-tics: exit 0 when every tic is equal, else 1 with the first line
tracediff.py prints.
--equal-tics N: tics 0 to N-1 equal, in the columns of --columns LIST (comma-separated) if given.
--seed-tics N: the seed column of tics 0 to N-1 equal. Both options given: both must hold.
Exit 2 with one line on stderr on a usage error, a name that is no 1.5 line of the corpus, a
replay with --equal-tics or --seed-tics (a short trace has no columns), a replay whose MAP is
not ExLy, an own line whose script cannot be read or is refused, --demo-file for a line that is
no own line or a FILE that cannot be read, DN3D_GAMEFILES not set or the port missing.
TERM, HUP or INT from the start of main until main checks for one, after the port has been
stopped and its trace read: exit 1 with nothing on stdout, after the port is stopped and the
directory removed; with a usage error found as well, exit 2. Just before that check they are
blocked where Python has signal.pthread_sigmask; one that comes after it changes nothing: the
result is printed and its status kept. Before main, during Python's start, they act as Python's
defaults. A signal the host's Python does not name (HUP on Windows) is left out.
"""
import argparse
import contextlib
import io
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import mkdemo  # noqa: E402
import tracediff  # noqa: E402

COLUMNS = ("seed", "pos", "ang", "ps", "nspr", "spr", "sec", "wal", "hit")
TIMEOUT_S = 600
END_S = 5  # a port that has its lines exits by itself; killed meanwhile, it writes no coverage
POLL_S = 0.5
STOP_SIGNALS = tuple(getattr(signal, n) for n in ("SIGTERM", "SIGHUP", "SIGINT")
                     if hasattr(signal, n))
stopped = []


def on_signal(signum, frame):
    """Note the signal; run_port and main act on it, so no cleanup is skipped."""
    stopped.append(signum)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        usage_error(message)


def usage_error(message):
    print("port.py: " + message, file=sys.stderr)
    sys.exit(2)


def parse(argv):
    """The options; a usage error exits 2."""
    ap = Parser(add_help=False)
    ap.add_argument("name")
    ap.add_argument("--exe")
    ap.add_argument("--demo-file")
    ap.add_argument("--equal-tics", type=int)
    ap.add_argument("--columns")
    ap.add_argument("--seed-tics", type=int)
    a = ap.parse_args(argv)
    if a.columns is not None:
        if a.equal_tics is None:
            usage_error("--columns needs --equal-tics")
        a.columns = a.columns.split(",")
        for c in a.columns:
            if c not in COLUMNS:
                usage_error("not a column: " + c)
    return a


def corpus_line(name):
    """(DEMO, MAP, TICS) of the 1.5 line NAME of the corpus; anything else exits 2."""
    with open(os.path.join(ROOT, "tests", "corpus.txt")) as f:
        for line in f:
            fields = line.split()
            if not fields or fields[0].startswith("#") or fields[0] != name:
                continue
            if fields[1] != "1.5":
                usage_error("%s is a line of version %s, not 1.5" % (name, fields[1]))
            return fields[2], fields[3], int(fields[4])
    usage_error("no line of tests/corpus.txt: " + name)


def copy_replay(src, dst, map_name):
    """Copy the demo src to dst, made to play map_name, ExLy: bytes 5 and 6 become x-1 and y-1."""
    m = re.fullmatch(r"E(\d+)L(\d+)", map_name)
    if not m:
        usage_error("a replay needs a map ExLy, not " + map_name)
    with open(src, "rb") as f:
        data = bytearray(f.read())
    data[5:7] = bytes([int(m.group(1)) - 1, int(m.group(2)) - 1])
    with open(dst, "wb") as f:
        f.write(data)


def own_demo(name):
    """The demo mkdemo.py makes of the script of the own line name; a usage error without one."""
    path = mkdemo.script_path(ROOT, name)
    try:
        return mkdemo.demo_from_script(path)
    except (mkdemo.Refused, OSError, UnicodeError) as e:
        usage_error(mkdemo.script_error(path, e))


def demo_file(name, path):
    """The bytes of path, for the own line name; a usage error for another line or a file that
    cannot be read."""
    if not name.startswith("own/"):
        usage_error("--demo-file needs an own line, not " + name)
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError as e:
        usage_error("%s: %s" % (path, e.strerror))


def frame_config(config):
    """config with the keys that give the EXE's defaults for a frame: ScreenGamma = 0 under
    [Screen Setup] and Crosshairs = 0 under a [Misc] added at the end.

    The port's defaults are brightness 16 and a crosshair; the EXE's are brightness 0 (not set
    by RECON: CONFIG.C:274-292; its palettes equal the port's with ScreenGamma = 0) and no
    crosshair (RECON: CONFIG.C:290). The oracle's file has neither key, and the port's defaults
    are not the source's yet.
    """
    assert config.count("[Screen Setup]\n") == 1 and "[Misc]" not in config
    config = config.replace("[Screen Setup]\n", "[Screen Setup]\nScreenGamma = 0\n")
    return config + "\n[Misc]\nCrosshairs = 0\n"


def run_port(exe, install, demo, replay_map, made, config, tics, tmp):
    """The complete lines the port wrote in tmp, at most tics of them.

    replay_map is None, or the map the copy of the demo is made to play. made is None, or the
    bytes of the demo, written in tmp. config is the file copied to tmp/duke3d.cfg.
    [] without starting the port when a signal came before; a signal while it runs stops it.
    """
    demo_file = demo.lower()
    os.symlink(os.path.join(install, "DUKE3D.GRP"), os.path.join(tmp, "duke3d.grp"))
    for con in ("DEFS.CON", "GAME.CON", "USER.CON"):
        if os.path.isfile(os.path.join(install, con)):
            os.symlink(os.path.join(install, con), os.path.join(tmp, con))
    if made is not None:
        with open(os.path.join(tmp, demo_file), "wb") as f:
            f.write(made)
    elif replay_map is None:
        os.symlink(os.path.join(install, demo), os.path.join(tmp, demo_file))
    else:
        copy_replay(os.path.join(install, demo), os.path.join(tmp, demo_file), replay_map)
    with open(config) as f:
        config_text = f.read()
    if "DN3D_FRAME_TICS" in os.environ:
        config_text = frame_config(config_text)
    with open(os.path.join(tmp, "duke3d.cfg"), "w") as f:
        f.write(config_text)
    trace = os.path.join(tmp, "port.trace")
    if stopped:
        return []
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", DN3D_TRACE=trace,
               DN3D_TRACE_TICS=str(tics), DN3D_UNTIMED="1")
    proc = subprocess.Popen([exe, "/d" + demo_file], cwd=tmp, env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        start = time.monotonic()
        while not stopped and proc.poll() is None and time.monotonic() - start < TIMEOUT_S:
            if len(read_lines(trace)) >= tics:
                with contextlib.suppress(subprocess.TimeoutExpired):
                    proc.wait(timeout=END_S)
                break
            time.sleep(POLL_S)
    finally:
        proc.kill()
        proc.wait()
    return read_lines(trace)[:tics]


def read_lines(path):
    """The lines of path that end with a newline; [] when it does not exist."""
    try:
        with open(path) as f:
            text = f.read()
    except FileNotFoundError:
        return []
    return text[:text.rfind("\n") + 1].splitlines()


def columns_of(line):
    """{column: value} of a full trace line."""
    return dict(p.split("=", 1) for p in line.split()[1:])


def first_differing(ref, port, n, columns):
    """The line naming the first of tics 0 to n-1 where columns differ, or None."""
    for tic in range(n):
        if tic >= len(ref) or tic >= len(port):
            return "first divergence at tic %d: not reached" % tic
        a, b = columns_of(ref[tic]), columns_of(port[tic])
        diff = [c for c in columns if a.get(c) != b.get(c)]
        if diff:
            return "first divergence at tic %d: %s differ" % (tic, ",".join(diff))
    return None


def whole(ref, port, tmp):
    """Exit status and first line of tracediff.py on the two traces."""
    paths = []
    for label, lines in (("ref", ref), ("port", port)):
        path = os.path.join(tmp, label + ".cut")
        with open(path, "w") as f:
            f.write("".join(line + "\n" for line in lines))
        paths.append(path)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        status = tracediff.main(["tracediff.py"] + paths)
    return status, out.getvalue().splitlines()[0]


def compare(a, ref, port, tmp):
    """Print the result and return the exit status."""
    if a.equal_tics is None and a.seed_tics is None:
        status, line = whole(ref, port, tmp)
        print(line)
        return status
    failed = []
    if a.equal_tics is not None:
        failed.append(first_differing(ref, port, a.equal_tics, a.columns or COLUMNS))
    if a.seed_tics is not None:
        failed.append(first_differing(ref, port, a.seed_tics, ["seed"]))
    failed = [f for f in failed if f]
    for line in failed:
        print(line)
    if failed:
        return 1
    print("equal")
    return 0


def main(argv):
    for s in STOP_SIGNALS:
        signal.signal(s, on_signal)
    a = parse(argv)
    demo, map_name, tics = corpus_line(a.name)
    replay_map = map_name if "@" in a.name else None
    if replay_map and (a.equal_tics is not None or a.seed_tics is not None):
        usage_error("%s is a replay: its short trace has no columns to compare" % a.name)
    made = None
    if a.demo_file is not None:
        made = demo_file(a.name, a.demo_file)
    elif a.name.startswith("own/"):
        made = own_demo(a.name)
    gamefiles = os.environ.get("DN3D_GAMEFILES")
    if not gamefiles:
        usage_error("DN3D_GAMEFILES is not set")
    gamefiles = os.path.abspath(gamefiles)
    exe = os.path.abspath(a.exe) if a.exe else os.path.join(ROOT, "build", "duke3d")
    if not os.path.isfile(exe):
        usage_error("%s is missing" % (a.exe or "build/duke3d"))
    with open(os.path.join(ROOT, "tests", "traces", a.name + ".trace")) as f:
        ref = f.read().splitlines()[:tics]
    tmp = tempfile.mkdtemp(prefix="port-")
    try:
        install = os.path.join(gamefiles, "1.5", "c-drive", "DUKE3D")
        config = mkdemo.config_path(ROOT, a.name)
        port = run_port(exe, install, demo, replay_map, made, config, tics, tmp)
        if hasattr(signal, "pthread_sigmask"):
            signal.pthread_sigmask(signal.SIG_BLOCK, STOP_SIGNALS)
        if stopped:
            return 1
        keep = os.environ.get("DN3D_KEEP_TRACES")
        if keep:
            path = os.path.join(keep, a.name + ".trace")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", newline="\n") as f:
                f.write("".join(line + "\n" for line in port))
        return compare(a, ref, port, tmp)
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
