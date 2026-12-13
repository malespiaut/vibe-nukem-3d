#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""fetch.py: put DUKE3D.GRP and DUKE3D.EXE of the shareware 1.3D into a directory.

  fetch.py DIR           both files there with the pinned sha256: nothing is downloaded. Else the
                         archive is read into memory and refused unless its size and sha256 are
                         the pinned ones; the two files are taken from its member DN3DSW13.SHR,
                         a zip, and refused unless each has its pinned sha256. Only then is DIR
                         written: what has the name DIR/NAME.part is removed, the file is made
                         anew under that name and renamed onto DIR/NAME.
  fetch.py --check DIR   one line for each of the two files that is missing or has another sha256.

Exit 0 done, 1 refused or failed, 2 usage. The lines ok and written go to standard output, the
others to standard error.
"""
import hashlib
import http.client
import io
import os
import signal
import sys
import urllib.request
import zipfile
import zlib
from collections import namedtuple

URL = "https://archive.org/download/3dduke13SW/Files/v1.3d%20%281998%20Repack%29/3dduke13SW.zip"
OUTER_MEMBER = "DN3DSW13.SHR"
TIMEOUT_S = 60
USAGE = "usage: fetch.py DIR | --check DIR"

Pins = namedtuple("Pins", "archive_size archive_sha256 files")
PINS = Pins(
    5924374,
    "c67efd179022bc6d9bde54f404c707cbcbdc15423c20be72e277bc2bdddf3d0e",
    (
        ("DUKE3D.GRP", "f943d0c2e2a0803a644a2107c81ea897dec87596d9dd1a6a432131ad6f5818d6"),
        ("DUKE3D.EXE", "6e6f5159f21e795302221622df8be89325ede968c099126d5421dbec589ab3be"),
    ),
)


class Refused(Exception):
    """The text of the one line printed for a refusal."""


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_url(url, size):
    # One byte more than size, so that a longer answer is seen and is not cut to size.
    with urllib.request.urlopen(url, timeout=TIMEOUT_S) as answer:
        return answer.read(size + 1)


def member(archive, name):
    if name not in archive.namelist():
        raise Refused("archive: no " + name)
    return archive.read(name)


def unpack(data, pins):
    """The bytes of each file of pins, from the archive's member OUTER_MEMBER."""
    try:
        outer = zipfile.ZipFile(io.BytesIO(data))
        inner = zipfile.ZipFile(io.BytesIO(member(outer, OUTER_MEMBER)))
        return {name: member(inner, name) for name, _ in pins.files}
    except (zipfile.BadZipFile, zlib.error, NotImplementedError, RuntimeError) as err:
        raise Refused("archive: %s" % err)


def download(url, pins):
    """The pinned files' bytes, or Refused. Reads the address into memory; writes no file."""
    try:
        data = read_url(url, pins.archive_size)
    except (OSError, http.client.HTTPException) as err:
        raise Refused("cannot read %s: %s" % (url, err))
    if len(data) != pins.archive_size:
        raise Refused("archive is not %d bytes" % pins.archive_size)
    got = sha256(data)
    if got != pins.archive_sha256:
        raise Refused("archive sha256 is %s, not %s" % (got, pins.archive_sha256))
    files = unpack(data, pins)
    for name, want in pins.files:
        got = sha256(files[name])
        if got != want:
            raise Refused("%s sha256 is %s, not %s" % (name, got, want))
    return files


def problems(dest, pins):
    """One line for each file of pins that is missing in dest or has another sha256."""
    lines = []
    for name, want in pins.files:
        try:
            with open(os.path.join(dest, name), "rb") as handle:
                got = sha256(handle.read())
        except FileNotFoundError:
            lines.append("%s: %s is missing" % (dest, name))
            continue
        if got != want:
            lines.append("%s: %s sha256 is %s, not %s" % (dest, name, got, want))
    return lines


def install(dest, files):
    """Remove what has the name NAME.part, make it a new file holding the bytes, then rename each
    onto NAME. On the way out remove the .part files, and dest if this call made it and did not
    finish and dest is empty."""
    created = not os.path.isdir(dest)
    done = False
    try:
        os.makedirs(dest, exist_ok=True)
        for name, data in files.items():
            part = os.path.join(dest, name + ".part")
            # A link under the .part name is removed, not followed; "x" makes a new file.
            try:
                os.remove(part)
            except FileNotFoundError:
                pass
            with open(part, "xb") as handle:
                handle.write(data)
        for name in files:
            os.replace(os.path.join(dest, name + ".part"), os.path.join(dest, name))
        done = True
    finally:
        for name in files:
            try:
                os.remove(os.path.join(dest, name + ".part"))
            except FileNotFoundError:
                pass
        if created and not done:
            try:
                os.rmdir(dest)
            except OSError:
                pass


def say(text, stream):
    print("fetch.py: " + text, file=stream)


def fetch(dest, url, pins):
    if not problems(dest, pins):
        say("%s ok" % dest, sys.stdout)
        return 0
    try:
        install(dest, download(url, pins))
    except Refused as err:
        say(str(err), sys.stderr)
        return 1
    say("%s written" % dest, sys.stdout)
    return 0


def check(dest, pins):
    lines = problems(dest, pins)
    for line in lines:
        say(line, sys.stderr)
    if not lines:
        say("%s ok" % dest, sys.stdout)
    return 1 if lines else 0


def stop(_signo, _frame):
    # SystemExit runs the finally of install when the signal comes inside its try.
    raise SystemExit(1)


def install_signal_handlers():
    for name in ("SIGHUP", "SIGINT", "SIGTERM"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), stop)


def main(argv):
    args = argv[1:]
    install_signal_handlers()
    try:
        if len(args) == 1 and args[0] and not args[0].startswith("-"):
            return fetch(args[0], URL, PINS)
        if len(args) == 2 and args[0] == "--check" and args[1] and not args[1].startswith("-"):
            return check(args[1], PINS)
    except OSError as err:
        say(str(err), sys.stderr)
        return 1
    say(USAGE, sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
