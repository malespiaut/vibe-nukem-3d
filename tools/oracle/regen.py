#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Reference traces of tests/corpus.txt from the DOS EXEs, at most four emulators at a time.

Run through tools/oracle/regen.sh, which names itself in the messages:
  regen.sh [--only PREFIX]           write tests/traces/NAME.trace for each line
  regen.sh --check [--only PREFIX]   compare new traces with the committed ones; write nothing
                                     under tests/
Each line kept is a run of tools/oracle/dostrace.py in a session of its own, with its TMPDIR
inside the script's temporary directory, and with --replay for a replay: a line whose name has
an @, whose trace is written in the short form of docs/trace-format.md. For a line whose name
starts with own/, the demo is made before any run starts, by demo_from_script of
tools/trace/mkdemo.py from the file SCRIPT, tests/demos/ and the rest of the name with .txt
added, into the script's temporary directory, and passed with --demo-file; its trace is written
in full form, as for a line with no @. A SCRIPT that cannot be read or is refused gives exit 2
and one line, `regen.sh: SCRIPT:LINE: REASON` or `regen.sh: SCRIPT: ` and the system's text.
The script waits for the runs in the order it started them and learns that one failed when it
waits for that one; from then on no run is started.
Exit 1 when a checked line is not identical or on a signal noted before the signals are blocked
at the end; 2 on a usage or corpus error or a failed run, with one line on stderr; the status of
mkboot.sh when the boot floppy cannot be made or fails its check. Needs $DN3D_GAMEFILES. Builds
build/boot.img with mkboot.sh when it is missing.

Signals: main first sets one handler for HUP, INT and TERM that only notes the signal. The main
line looks at the note before it starts a run, every 0.2 s while it waits for one, and after
mkboot.sh and after each comparison, which run in the foreground. Every way out of main first
blocks the three signals; a signal noted by then gives exit 1, whatever else happened (an
exception gives Python's traceback and exit 1 in any case). A signal that comes after the block
is never delivered and changes nothing, the exit status included, neither during the clean-up
nor while Python ends. Then the one clean-up: KILL to the process group of each run not yet
reaped, reap those runs, wait at most 10 s in all for those groups to be empty (an emulator is a
member of its run's group, not a child of the script), remove the temporary directory if it was
made. No other signal is sent to a run.

Limits. Before main has set the handler, during the shell's exec and Python's start, a signal
does what the shell and Python do with it by default. TERM and HUP end the script: nothing is
started yet, nothing is left, and the status is not 1. INT can do the same, or give Python's
traceback and exit 1, or be lost in Python's start, and the script then runs on as if it had not
come. KILL to the script leaves its runs and its directory. A signal while a command runs in the
foreground is acted on when that command ends. A group that is not empty after the 10 s is left,
and the directory is removed all the same. A run that ended by itself is reaped and no longer
among the runs the clean-up kills, so a process it left in its group stays.
"""
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "trace"))
from tracelib import short_line  # noqa: E402
import mkdemo  # noqa: E402

CORPUS = "tests/corpus.txt"
BOOT = "build/boot.img"
JOBS = 4  # seven at once missed boot timeouts
POLL_S = 0.2
GROUPS_S = 10
SIGNALS = (signal.SIGHUP, signal.SIGINT, signal.SIGTERM)
noted = []


class Quit(Exception):
    """Leave main with this exit status."""

    def __init__(self, status):
        super().__init__(status)
        self.status = status


def on_signal(signum, frame):
    """Note the signal and nothing else: the main line acts on it."""
    noted.append(signum)


def check():
    """Exit 1 once a signal is noted."""
    if noted:
        raise Quit(1)


def die(message):
    """One line on stderr and exit 2; exit 1 without it once a signal is noted."""
    check()
    print("regen.sh: " + message, file=sys.stderr)
    raise Quit(2)


def parse(argv):
    """(check_mode, prefix) of the options."""
    check_mode = False
    prefix = ""
    i = 0
    while i < len(argv):
        if argv[i] == "--check":
            check_mode = True
        elif argv[i] == "--only":
            if i + 1 >= len(argv):
                die("--only needs a PREFIX")
            i += 1
            prefix = argv[i]
        else:
            die("unknown option: " + argv[i])
        i += 1
    return check_mode, prefix


def read_corpus(prefix):
    """The fields of the corpus lines whose name starts with prefix; every line has five."""
    try:
        with open(CORPUS, encoding="utf-8", newline="") as f:
            text = f.read()
    except (OSError, UnicodeError):
        die("cannot read " + CORPUS)
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()

    # Fields are split at spaces and tabs, as sh splits them on its default IFS.
    kept = []
    for lineno, line in enumerate(lines, 1):
        if line == "" or line.startswith("#"):
            continue
        fields = [f for f in line.replace("\t", " ").split(" ") if f]
        if len(fields) != 5:
            die("%s:%d: %d fields, expected 5" % (CORPUS, lineno, len(fields)))
        if fields[0].startswith(prefix):
            kept.append(fields)
    if not kept:
        die("no line of %s starts with: %s" % (CORPUS, prefix))
    return kept


def foreground(args):
    """Exit status of a command, as sh gives it, once it has ended; exit 1 after a signal."""
    st = subprocess.run(args).returncode
    check()
    return st if st >= 0 else 128 - st


def boot():
    """Make the boot floppy when it is missing, then check it; exit with mkboot.sh's status."""
    if not os.path.isfile(BOOT):
        st = foreground(["sh", "tools/oracle/mkboot.sh", BOOT])
        if st != 0:
            raise Quit(st)
    st = foreground(["sh", "tools/oracle/mkboot.sh", "--check", BOOT])
    if st != 0:
        raise Quit(st)


def own_demos(tmp, kept):
    """Write tmp/i.dmo for each line i of kept whose name starts with own/, from its script."""
    for i, fields in enumerate(kept, 1):
        if not fields[0].startswith("own/"):
            continue
        path = os.path.relpath(mkdemo.script_path(ROOT, fields[0]), ROOT)
        try:
            demo = mkdemo.demo_from_script(path)
        except (mkdemo.Refused, OSError, UnicodeError) as e:
            die(mkdemo.script_error(path, e))
        with open(os.path.join(tmp, "%d.dmo" % i), "wb") as f:
            f.write(demo)


def start(tmp, i, fields):
    """Start run i in a session of its own: TMPDIR tmp/i, stderr tmp/i.log, trace tmp/i.trace."""
    name, version, demo, map_name, tics = fields
    args = ["python3", "tools/oracle/dostrace.py", "--version", version,
            "--map", map_name + ".MAP", "--demo", demo, "--tics", tics, "--timeout", "1800",
            "--boot", BOOT, "--out", os.path.join(tmp, "%d.trace" % i)]
    if name.startswith("own/"):
        args += ["--demo-file", os.path.join(tmp, "%d.dmo" % i)]
    if name.endswith("+grpcon"):
        args.append("--grpcon")
    if "@" in name:
        args.append("--replay")
    run_tmp = os.path.join(tmp, str(i))
    os.mkdir(run_tmp)
    with open(os.path.join(tmp, "%d.log" % i), "wb") as err:
        return subprocess.Popen(args, env=dict(os.environ, TMPDIR=run_tmp),
                                stdin=subprocess.DEVNULL, stderr=err, start_new_session=True)


def reap(runs, failed):
    """Wait for the oldest run; the first failure seen, in the order the runs started.

    The run stays in runs until it is reaped, so that the clean-up kills its group. A run that
    a signal ended is not a failed one: the check comes first.
    """
    i, proc = runs[0]
    while True:
        check()
        try:
            st = proc.wait(POLL_S)
            break
        except subprocess.TimeoutExpired:
            pass
    runs.pop(0)
    check()
    if failed is None and st != 0:
        return i
    return failed


def supervise(tmp, kept, runs):
    """Start the runs, JOBS at a time; the number of the first failed one, or None."""
    failed = None
    for i, fields in enumerate(kept, 1):
        check()
        if failed is not None:
            break
        runs.append((i, start(tmp, i, fields)))
        while len(runs) >= JOBS:
            failed = reap(runs, failed)
    while failed is None and runs:
        failed = reap(runs, failed)
    return failed


def report_failure(tmp, kept, i):
    """Exit 2 with the last line of run i's stderr, or the script's own line naming it."""
    with open(os.path.join(tmp, "%d.log" % i), "rb") as f:
        data = f.read()
    if data:
        check()
        body = data[:-1] if data.endswith(b"\n") else data
        sys.stderr.buffer.write(data[body.rfind(b"\n") + 1:])
        sys.stderr.flush()
        raise Quit(2)
    die(kept[i - 1][0] + ": dostrace.py failed and wrote nothing on stderr")


def write_short(full, trace):
    """Write the short form of the trace full to trace."""
    with open(full) as f:
        lines = f.read().splitlines()
    with open(trace, "w") as f:
        f.write("".join(short_line(line) + "\n" for line in lines))


def results(tmp, kept, check_mode):
    """Write or compare each trace, in the corpus's order; 1 when a checked line differs."""
    status = 0
    for i, fields in enumerate(kept, 1):
        check()
        name = fields[0]
        trace = os.path.join("tests", "traces", name + ".trace")
        new = os.path.join(tmp, "%d.trace" % i)
        if not check_mode:
            os.makedirs(os.path.dirname(trace), exist_ok=True)
            if "@" in name:
                write_short(new, trace)
            else:
                shutil.move(new, trace)
            print(name + ": written", flush=True)
            continue
        if not os.path.isfile(trace):
            print(name + ": no committed trace", flush=True)
            status = 1
            continue

        # The first line tracediff.py prints.
        out = subprocess.run(["python3", "tools/trace/tracediff.py", trace, new],
                             stdout=subprocess.PIPE, text=True).stdout
        check()
        first = out.split("\n", 1)[0]
        print("%s: %s" % (name, first), flush=True)
        if not first.startswith("identical:"):
            status = 1
    return status


def alive(group):
    """True while process group `group` has a member, a zombie included."""
    try:
        os.killpg(group, 0)
    except ProcessLookupError:
        return False
    return True


def clean(runs, tmp):
    """KILL the group of each run not yet reaped, reap them, wait for the groups, remove tmp.

    tmp holds the temporary directory once it is made.
    """
    for _, proc in runs:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            pass
    for _, proc in runs:
        proc.wait()

    # Members of a group outlive its leader: wait for them, at most GROUPS_S in all.
    groups = [proc.pid for _, proc in runs]
    deadline = time.monotonic() + GROUPS_S
    while groups and time.monotonic() < deadline:
        groups = [g for g in groups if alive(g)]
        if groups:
            time.sleep(0.01)
    for path in tmp:
        shutil.rmtree(path, ignore_errors=True)


def make_tmp():
    """The temporary directory, where mktemp -d puts it: $TMPDIR, else /tmp. Exit 1 without."""
    try:
        return tempfile.mkdtemp(dir=os.environ.get("TMPDIR") or "/tmp")
    except OSError as e:
        print("regen.sh: no temporary directory: %s" % e, file=sys.stderr)
        raise Quit(1)


def regen(argv, runs, tmp):
    """Everything after the handler is set; the exit status. tmp gets the temporary directory."""
    check_mode, prefix = parse(argv)
    os.chdir(ROOT)
    if not os.environ.get("DN3D_GAMEFILES"):
        die("DN3D_GAMEFILES is not set")

    # The temporary directory holds the new traces, the logs and each run's TMPDIR.
    tmp.append(make_tmp())
    kept = read_corpus(prefix)
    own_demos(tmp[0], kept)
    boot()
    failed = supervise(tmp[0], kept, runs)
    if failed is not None:
        report_failure(tmp[0], kept, failed)
    return results(tmp[0], kept, check_mode)


def main(argv):
    for signum in SIGNALS:
        signal.signal(signum, on_signal)
    runs = []
    tmp = []
    try:
        status = regen(argv, runs, tmp)
    except Quit as q:
        status = q.status
    except BaseException:
        signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
        clean(runs, tmp)
        raise

    # Every way out: block the signals, so that none is delivered from here on, while Python
    # ends included; look at the note once more; clean up.
    signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
    if noted:
        status = 1
    clean(runs, tmp)
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
