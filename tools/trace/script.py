#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""The tables the CON compiler fills, of the port and of the 1.5 EXE, against
tests/script/1.5.txt (docs/trace-format.md, section "Script dump").

Usage: script.py VERSION [--exe PATH] [--tail | --oracle [--write] | --diff]

Default: the port, build/duke3d of the tree or the PATH of --exe, plays the first tic of the
demo of the corpus line 1.5/demo1 as tools/trace/port.py plays it, with DN3D_SCRIPT set to a
file of a temporary directory; the CRC32 of each table of its dump is held against
tests/script/1.5.txt. Prints `equal: 20 tables` and exits 0, or one line `differ: NAME` for each
table that differs and exits 1; `differ: no dump` and exit 1 when the port wrote no whole dump
or one whose header is not the address `script` of tools/oracle/addr/1.5.json.
--tail: the same, the port reading a copy of the install's GAME.CON with ` 99` after its last
line. --oracle: the EXE under the emulator (tools/oracle/dostrace.py --script), stopped at the
domovethings() entry of tic 0, in place of the port; with --write, tests/script/1.5.txt is
written from it and `written: 20 tables` printed. --oracle builds build/boot.img with
tools/oracle/mkboot.sh when it is missing. --diff: the port and the EXE, entry by entry: for
each table that differs `NAME ENTRIES DIFFER`, then `  NAME index I: KIND` for each entry, then
`differ: N entries`; exit 0 when N is 0, else 1. No line holds a byte of a table.
Exit 2 with one line on stderr for 1.4 and 1.3d (the port does not play them), any other
version, a usage error, DN3D_GAMEFILES not set, a missing file or a failed oracle run.
The dumps and the copy of GAME.CON are game data: they are written in one temporary directory,
removed on every way out. TERM, HUP or INT: the port or the oracle is stopped, the directory
removed, exit 1 with nothing on stdout, as port.py does.
"""
import argparse
import json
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
import port  # noqa: E402
import scriptlib  # noqa: E402

LINE = "1.5/demo1"
REF = os.path.join("tests", "script", "1.5.txt")
ADDR = os.path.join("tools", "oracle", "addr", "1.5.json")
BOOT = os.path.join("build", "boot.img")
ORACLE_TIMEOUT_S = 600
POLL_S = 0.5
NOT_PLAYED = ("1.4", "1.3d")


class Failed(Exception):
    """An error that ends the run with exit 2."""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Failed(message)


def parse(argv):
    """The options; Failed on a usage error or a version that is not 1.5."""
    ap = Parser(add_help=False)
    ap.add_argument("version")
    ap.add_argument("--exe")
    ap.add_argument("--tail", action="store_true")
    ap.add_argument("--oracle", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--diff", action="store_true")
    a = ap.parse_args(argv)
    if a.version in NOT_PLAYED:
        raise Failed(a.version + ": the port does not play it")
    if a.version != "1.5":
        raise Failed("not a version: " + a.version)
    if a.write and not a.oracle:
        raise Failed("--write needs --oracle")
    if a.tail + a.oracle + a.diff > 1:
        raise Failed("--tail, --oracle and --diff exclude each other")
    return a


def read_dump(path, want=None):
    """The canonical tables of the dump at path, or None when it is not a whole dump or, with
    want, its header holds another address."""
    try:
        with open(path, "rb") as f:
            address, tables = scriptlib.parse(f.read())
    except (FileNotFoundError, scriptlib.DumpError):
        return None
    if want is not None and address != want:
        return None
    return scriptlib.canon(address, tables)


def script_address():
    """The address `script` of ADDR: the link address of script[] in the 1.5 EXE."""
    try:
        with open(os.path.join(ROOT, ADDR)) as f:
            return int(json.load(f)["script"], 16)
    except FileNotFoundError:
        raise Failed(ADDR + " is missing") from None
    except (KeyError, TypeError, ValueError):
        raise Failed(ADDR + ": no address script") from None


def tail_install(install, tmp):
    """A directory of links to the install's files, with a copy of GAME.CON that ends with ` 99`."""
    copy = os.path.join(tmp, "install")
    os.mkdir(copy)
    for name in os.listdir(install):
        if name.upper() != "GAME.CON":
            os.symlink(os.path.join(install, name), os.path.join(copy, name))
            continue
        with open(os.path.join(install, name), "rb") as f:
            text = f.read()
        with open(os.path.join(copy, name), "wb") as f:
            f.write(text + b" 99")
    return copy


def play_port(a, install, demo, tmp):
    """The canonical tables the port dumps, or None."""
    exe = os.path.abspath(a.exe) if a.exe else os.path.join(ROOT, "build", "duke3d")
    if not os.path.isfile(exe):
        raise Failed("%s is missing" % (a.exe or "build/duke3d"))
    want = script_address()
    if a.tail:
        install = tail_install(install, tmp)
    run = os.path.join(tmp, "port")
    os.mkdir(run)
    dump = os.path.join(tmp, "port.dump")
    os.environ["DN3D_SCRIPT"] = dump
    config = os.path.join(ROOT, "tools", "oracle", "duke3d.cfg")
    port.run_port(exe, install, demo, None, None, config, 1, run)
    return read_dump(dump, want)


def mkboot(args):
    done = subprocess.run(["sh", "tools/oracle/mkboot.sh"] + args, cwd=ROOT,
                          stdout=subprocess.DEVNULL)
    if done.returncode != 0:
        raise Failed("tools/oracle/mkboot.sh %s: exit %d" % (" ".join(args), done.returncode))


def boot():
    """Make build/boot.img when it is missing, then check it."""
    if not os.path.isfile(os.path.join(ROOT, BOOT)):
        mkboot([BOOT])
    mkboot(["--check", BOOT])


def play_exe(demo, map_name, tmp):
    """The canonical tables the EXE dumps, or None when a signal stopped it."""
    boot()
    dump, log = os.path.join(tmp, "exe.dump"), os.path.join(tmp, "oracle.log")
    cmd = [sys.executable, "-B", os.path.join(ROOT, "tools", "oracle", "dostrace.py"),
           "--version", "1.5", "--map", map_name + ".MAP", "--demo", demo, "--tics", "1",
           "--out", os.path.join(tmp, "exe.trace"), "--script", dump,
           "--boot", os.path.join(ROOT, BOOT), "--timeout", str(ORACLE_TIMEOUT_S)]
    with open(log, "w") as err:
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=err)
        try:
            while not port.stopped and proc.poll() is None:
                time.sleep(POLL_S)
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait()
    if port.stopped:
        return None
    tables = read_dump(dump)
    if proc.returncode != 0 or tables is None:
        with open(log) as f:
            last = (f.read().strip().splitlines() or ["no message"])[-1]
        raise Failed("the oracle failed: " + last)
    return tables


def read_ref():
    try:
        with open(os.path.join(ROOT, REF)) as f:
            return scriptlib.parse_ref(f.read())
    except FileNotFoundError:
        raise Failed(REF + " is missing") from None
    except scriptlib.DumpError as e:
        raise Failed("%s: %s" % (REF, e)) from None


def against_ref(tables, ref):
    """The lines and the status of one dump held against the reference."""
    if tables is None:
        return ["differ: no dump"], 1
    names = scriptlib.differing(scriptlib.crcs(tables), ref)
    if names:
        return ["differ: " + name for name in names], 1
    return ["equal: %d tables" % len(scriptlib.NAMES)], 0


def run(a, tmp):
    """The lines to print and the exit status; None when a signal came."""
    gamefiles = os.environ.get("DN3D_GAMEFILES")
    if not gamefiles:
        raise Failed("DN3D_GAMEFILES is not set")
    install = os.path.join(os.path.abspath(gamefiles), "1.5", "c-drive", "DUKE3D")
    demo, map_name, _ = port.corpus_line(LINE)
    for name in ("DUKE3D.GRP", "GAME.CON", demo):
        if not os.path.isfile(os.path.join(install, name)):
            raise Failed(os.path.join(install, name) + " is missing")
    ref = None if a.write or a.diff else read_ref()
    if a.oracle:
        tables = play_exe(demo, map_name, tmp)
    else:
        tables = play_port(a, install, demo, tmp)
    if a.diff and tables is not None and not port.stopped:
        exe = play_exe(demo, map_name, tmp)
        if exe is None:
            return None
        lines, total = scriptlib.diff(tables, exe)
        return lines, 1 if total else 0
    if port.stopped:
        return None
    if a.write:
        os.makedirs(os.path.join(ROOT, os.path.dirname(REF)), exist_ok=True)
        with open(os.path.join(ROOT, REF), "w") as f:
            f.write(scriptlib.ref_text(scriptlib.crcs(tables)))
        return ["written: %d tables" % len(scriptlib.NAMES)], 0
    return against_ref(tables, ref)


def main(argv):
    for s in port.STOP_SIGNALS:
        signal.signal(s, port.on_signal)
    tmp = tempfile.mkdtemp(prefix="script-")
    try:
        result = run(parse(argv), tmp)
        if hasattr(signal, "pthread_sigmask"):
            signal.pthread_sigmask(signal.SIG_BLOCK, port.STOP_SIGNALS)
        if result is None or port.stopped:
            return 1
    except Failed as e:
        print("script.py: %s" % e, file=sys.stderr)
        return 2
    finally:
        shutil.rmtree(tmp)
    lines, status = result
    for line in lines:
        print(line)
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
