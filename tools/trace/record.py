#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""The demo file the port records from a script of tools/trace/mkdemo.py.

Usage: record.py SCRIPT OUT [--exe PATH] | record.py SCRIPT --same [--exe PATH]

Reads SCRIPT with mkdemo.parse_script and writes the records of its tic lines, 10 bytes each,
to a file in a temporary directory that also holds links to the GRP and to each of DEFS.CON,
GAME.CON and USER.CON that the install has, $DN3D_GAMEFILES/1.5/c-drive/DUKE3D, and a copy of
tools/oracle/duke3d.cfg with PlayerName = "NAME", RunMode and GameMouseAiming of the script's
name, auto_run and aim_mode. Runs the port there, build/duke3d of the tree or the PATH of
--exe, with /vN /lN (volume and level from 1), /sN and /r, with DN3D_INPUT naming that file,
DN3D_UNTIMED=1 and SDL's dummy drivers. The port ends the recording at the quit record that
follows the last record of the file and writes demo1.dmo. A relative DN3D_GAMEFILES is read
from the directory record.py was started in.

OUT: the port's file is written to OUT. --same: it is compared with what mkdemo.py makes of
SCRIPT; prints `the same bytes: N`, or `first difference at offset K`.

Refused, as what the port cannot be given: a skill above 3 and a level above 10, of which the
port records another header (it reads /sN modulo 5 and records respawn_monsters 1 where that is
4, and reads /lN less 1 modulo 11); an ffire other than 1; coop, monsters_off,
respawn_monsters, respawn_items, respawn_inventory or playerai other than 0 (players other than
1 mkdemo.parse_script refuses); a script whose tics are a multiple of 2520, of which the port's
file keeps the count 0; a script with no name, of which the port records XDUKE, or whose name
has a lower-case letter, more than 10 characters or a `"`, which the port does not record as it
stands.

Exit 0. Exit 2 with one line on stderr on a usage error, a script that cannot be read or is
refused, DN3D_GAMEFILES not set or the port missing. Exit 1 with one line when the port exits
with a status other than 0, runs for more than TIMEOUT_S, leaves no demo1.dmo, OUT cannot be
written, or --same finds a difference.
TERM, HUP or INT from the start of main until main checks for one, after the port has been
stopped and its file read: exit 1 with nothing on stdout, after the port is stopped and the
directory removed; with a usage error found as well, exit 2. Just before that check they are
blocked where Python has signal.pthread_sigmask; one that comes after it changes nothing. Before
main, during Python's start, they act as Python's defaults. A signal the host's Python does not
name (HUP on Windows) is left out.
"""
import argparse
import os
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

# shortcut: the scripts of tests/demos record in seconds; a script of hours needs a larger one.
TIMEOUT_S = 120
POLL_S = 0.05
DEMO_FILE = "demo1.dmo"  # RECON: GAME.C:8571
INPUT_FILE = "input.bin"
NAME_MAX = 10  # the port keeps 10 characters of the name
SKILL_MAX = 3
LEVEL_MAX = 10
# The values the port records for these fields. A script must have these values.
PORT_FIELDS = {"ffire": 1, "coop": 0, "monsters_off": 0, "respawn_monsters": 0,
               "respawn_items": 0, "respawn_inventory": 0, "playerai": 0}
STOP_SIGNALS = tuple(getattr(signal, n) for n in ("SIGTERM", "SIGHUP", "SIGINT")
                     if hasattr(signal, n))
stopped = []


class Failed(Exception):
    """Raised by record where the port runs past TIMEOUT_S, exits with a status other than 0 or
    leaves no demo1.dmo. main then exits 1, with its text on stderr unless a signal came."""


def on_signal(signum, frame):
    """Note the signal; record and main act on it, so no cleanup is skipped."""
    stopped.append(signum)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        usage_error(message)


def usage_error(message):
    print("record.py: " + message, file=sys.stderr)
    sys.exit(2)


def parse(argv):
    """The options; a usage error exits 2."""
    ap = Parser(add_help=False)
    ap.add_argument("script")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--same", action="store_true")
    ap.add_argument("--exe")
    a = ap.parse_args(argv)
    if (a.out is None) == (not a.same):
        usage_error("give OUT or --same, not both")
    return a


def read_script(path):
    """(fields, runs) of the script at path; a usage error when it is refused."""
    try:
        with open(path, encoding="ascii", newline="") as f:
            fields, runs = mkdemo.parse_script(f.read())
    except (mkdemo.Refused, OSError, UnicodeError) as e:
        usage_error(mkdemo.script_error(path, e))
    skill = fields.get("skill", 0)
    if skill > SKILL_MAX:
        usage_error("%s: skill %d: above %d, the port reads /s%d modulo 5"
                    % (path, skill, SKILL_MAX, skill))
    level = fields.get("level", 0)
    if level > LEVEL_MAX:
        usage_error("%s: level %d: above %d, the port reads /l%d less 1 modulo 11"
                    % (path, level, LEVEL_MAX, level + 1))
    for field, value in PORT_FIELDS.items():
        given = fields.get(field, mkdemo.DEFAULTS.get(field, 0))
        if given != value:
            usage_error("%s: %s %d: the port records %d" % (path, field, given, value))
    tics = sum(count for count, _ in runs)
    if tics % mkdemo.RECSYNCBUFSIZ == 0:
        usage_error("%s: %d tics, a multiple of %d: the port's file keeps the count 0"
                    % (path, tics, mkdemo.RECSYNCBUFSIZ))
    check_name(path, fields.get("name"))
    return fields, runs


def check_name(path, name):
    """A usage error for a name the port does not record as it stands (G/game.c, the copy of
    myname into ud.user_name: upper case, 10 characters; myname is XDUKE, G/global.c, where
    the configuration has no PlayerName)."""
    if name is None:
        usage_error("%s: no name: the port records XDUKE" % path)
    if name != name.upper():
        usage_error("%s: name %s: a lower-case letter, the port records upper case" % (path, name))
    if len(name) > NAME_MAX:
        usage_error("%s: name %s: %d characters, more than %d" % (path, name, len(name), NAME_MAX))
    if '"' in name:
        usage_error('%s: name %s: a ", which PlayerName = "NAME" cannot hold' % (path, name))


def config(fields):
    """The text of duke3d.cfg: the oracle's, with the name, the run mode and the aim mode."""
    with open(os.path.join(ROOT, "tools", "oracle", "duke3d.cfg")) as f:
        text = f.read()
    aim = "[Controls]\nGameMouseAiming = %d\n" % fields.get("aim_mode", 0)
    assert text.count("[Controls]\n") == 1
    text = text.replace("[Controls]\n", aim)
    text += "\n[Misc]\nRunMode = %d\n" % fields.get("auto_run", 0)
    if "name" in fields:
        text += '\n[Comm Setup]\nPlayerName = "%s"\n' % fields["name"]
    return text


def prepare(install, fields, runs, tmp):
    """The links, the configuration and the file of records in tmp."""
    os.symlink(os.path.join(install, "DUKE3D.GRP"), os.path.join(tmp, "duke3d.grp"))
    for con in ("DEFS.CON", "GAME.CON", "USER.CON"):
        if os.path.isfile(os.path.join(install, con)):
            os.symlink(os.path.join(install, con), os.path.join(tmp, con))
    with open(os.path.join(tmp, "duke3d.cfg"), "w") as f:
        f.write(config(fields))
    with open(os.path.join(tmp, INPUT_FILE), "wb") as f:
        f.write(b"".join(mkdemo.RECORD.pack(*record) * count for count, record in runs))


def record(exe, install, fields, runs, tmp):
    """The bytes of the file the port recorded in tmp, or Failed.

    None without starting the port when a signal came before; a signal while it runs stops it.
    """
    prepare(install, fields, runs, tmp)
    if stopped:
        return None
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
               DN3D_INPUT=os.path.join(tmp, INPUT_FILE), DN3D_UNTIMED="1")
    for name in ("DN3D_TRACE", "DN3D_TRACE_TICS", "DN3D_FRAME", "DN3D_FRAME_TICS"):
        env.pop(name, None)
    args = ["/v%d" % (fields.get("volume", 0) + 1), "/l%d" % (fields.get("level", 0) + 1),
            "/s%d" % fields.get("skill", 0), "/r"]
    proc = subprocess.Popen([exe] + args, cwd=tmp, env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        start = time.monotonic()
        while not stopped and proc.poll() is None and time.monotonic() - start < TIMEOUT_S:
            time.sleep(POLL_S)
        ran_out = proc.poll() is None
    finally:
        proc.kill()
        proc.wait()
    if stopped:
        return None
    if ran_out:
        raise Failed("the port ran for more than %d s" % TIMEOUT_S)
    if proc.returncode != 0:
        raise Failed("the port exited with status %d" % proc.returncode)
    try:
        with open(os.path.join(tmp, DEMO_FILE), "rb") as f:
            return f.read()
    except FileNotFoundError:
        raise Failed("the port left no " + DEMO_FILE)


def result(a, fields, runs, got):
    """Write OUT or compare with mkdemo.py's file; the exit status."""
    if not a.same:
        try:
            with open(a.out, "wb") as f:
                f.write(got)
        except OSError as e:
            print("record.py: %s: %s" % (a.out, e.strerror), file=sys.stderr)
            return 1
        print("%s: %d bytes" % (a.out, len(got)))
        return 0
    made = mkdemo.make_demo(fields, runs)
    if got == made:
        print("the same bytes: %d" % len(got))
        return 0
    k = next((i for i, (x, y) in enumerate(zip(got, made)) if x != y), min(len(got), len(made)))
    print("first difference at offset %d" % k)
    return 1


def main(argv):
    for s in STOP_SIGNALS:
        signal.signal(s, on_signal)
    a = parse(argv)
    fields, runs = read_script(a.script)
    gamefiles = os.environ.get("DN3D_GAMEFILES")
    if not gamefiles:
        usage_error("DN3D_GAMEFILES is not set")
    install = os.path.join(os.path.abspath(gamefiles), "1.5", "c-drive", "DUKE3D")
    exe = os.path.abspath(a.exe) if a.exe else os.path.join(ROOT, "build", "duke3d")
    if not os.path.isfile(exe):
        usage_error("%s is missing" % (a.exe or "build/duke3d"))
    tmp = tempfile.mkdtemp(prefix="record-")
    try:
        try:
            got = record(exe, install, fields, runs, tmp)
        except Failed as e:
            got = e
        if hasattr(signal, "pthread_sigmask"):
            signal.pthread_sigmask(signal.SIG_BLOCK, STOP_SIGNALS)
        if stopped:
            return 1
        if isinstance(got, Failed):
            print("record.py: %s" % got, file=sys.stderr)
            return 1
        return result(a, fields, runs, got)
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
