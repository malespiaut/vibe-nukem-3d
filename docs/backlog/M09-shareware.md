# M9 Shareware 1.3D

Exit test: `sh -c 'sh tools/check/ci_green.sh shareware.yml && sh tools/check/ci_green.sh package.yml && sh tools/release/verify.sh latest'`

The port equals the shareware 1.3D EXE on its demos. GitHub's machines download the shareware at
run time and play those demos on Linux, macOS and Windows, in the build and from each release
package. The shareware is never stored: not in the repository, a cache, a log or an artefact.

Since 2026-12-13 the game files of the local machine hold shareware 1.3D as `1.3d-sw`
(`docs/evidence/README.md`, "Inputs in `gamefiles/`"). A run with `DN3D_GAMEFILES` set reads it
there and downloads nothing; the download of M9-01 is for machines that have no game files.

## M9-01 Fetch the shareware at run time

- Kind: non-simulation
- Depends: M1-10
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && ctest --test-dir build -L unit -R "^shareware_tools$" --no-tests=error --output-on-failure && python3 tools/shareware/fetch.py build/shareware && python3 tools/shareware/fetch.py --check build/shareware'`
- Runs on: any

Goal: a command that puts `DUKE3D.GRP` and `DUKE3D.EXE` of the shareware 1.3D into a directory, on
Linux, macOS and Windows, with nothing but Python 3 and its standard library, and keeps nothing
else: not the archive, not a listing, not a copy. M9-02 to M9-06 read the two files from the
directory the command fills. The tool is `tools/shareware/fetch.py`, not the `fetch.sh` the first
text of this issue names: see the point on unpacking under "Measured".

**What is known**, measured on 2026-12-13 with Python 3.14.10, curl and Info-ZIP unzip 6.00:

- The address of the evidence is the `URL` of the table below. It answers `302 Found`, and the file
  at `200` on a host named in the redirect (`dn710103.ca.archive.org` in two runs; it can
  change). `curl` without `-L` stops at the 302; Python's `urllib` follows it. The redirect has no
  query, token or cookie. Three downloads, at 11:23, 11:25 and 11:31 UTC, gave 5924374 bytes and
  the same sha256 each time, in 16, 9 and 12 seconds with `curl`; the tool alone took 3.1
  seconds. The item's metadata names `3D Realms` as creator and 2025-08-13 as the day of
  upload; the uploader's account is not 3D Realms's.

  | Name | Address |
  |---|---|
  | `URL` | `https://archive.org/download/3dduke13SW/Files/v1.3d%20%281998%20Repack%29/3dduke13SW.zip` |
  | second, same bytes | `https://rtcm.site/knowledge-base/downloads-rtcm/duke3d-shareware/3dduke13SW.zip` |
  | third, same bytes | `https://dosgames.com/files/3dduke13.zip` |

- The archive, sha256 `c67efd179022bc6d9bde54f404c707cbcbdc15423c20be72e277bc2bdddf3d0e`, sha1
  `72b832734d72c829cecaffd8d8ae0eb38995aeb3` (the evidence's), has four members, all deflate:

  | Member | Size | Packed | Date |
  |---|---|---|---|
  | `LICENSE.TXT` | 9108 | 3931 | 1996-04-24 13:30 |
  | `INSTALL.EXE` | 142342 | 73260 | 1996-04-24 13:30 |
  | `DN3DSW13.SHR` | 5848108 | 5845941 | 1996-04-24 13:30 |
  | `FILE_ID.DIZ` | 496 | 354 | 1996-04-24 13:30 |

  `INSTALL.EXE` is a DOS installer (an `MZ` file with the PKWARE library in it). It is never run,
  not here and not under an emulator: nothing needs it.
- `DN3DSW13.SHR` (sha256 `a6c010e735a8f8d910807d41985f16379583cd9d81f14a1e4634f30d04b881e4`) starts
  with `MZ`, a DOS self-extractor, and ends with a zip. Python's `zipfile` and Info-ZIP `unzip`
  both read it as a zip, with no warning, and `unzip -t` says `No errors detected`. Its 17
  members, all deflate, all dated 1996-04-24 13:30 but `LICENSE.TXT`:

  | Member | Size | Packed |
  |---|---|---|
  | `LICENSE.TXT` (1998-07-16 15:56) | 9108 | 3931 |
  | `COMMIT.EXE` | 25942 | 25284 |
  | `DEFS.CON` | 28893 | 7589 |
  | `DEMO1.DMO` | 6226 | 6071 |
  | `DEMO2.DMO` | 9701 | 9461 |
  | `DEMO3.DMO` | 3759 | 3702 |
  | `DN3DHELP.EXE` | 73594 | 72452 |
  | `DUKE.RTS` | 188954 | 156584 |
  | `DUKE3D.EXE` | 1178963 | 591624 |
  | `DUKE3D.GRP` | 11035779 | 4806752 |
  | `GAME.CON` | 99639 | 15524 |
  | `MODEM.PCK` | 4125 | 1476 |
  | `README.DOC` | 2760 | 1396 |
  | `SETMAIN.EXE` | 95177 | 91323 |
  | `SETUP.EXE` | 27153 | 26349 |
  | `ULTRAMID.INI` | 6871 | 2111 |
  | `USER.CON` | 36960 | 9450 |

- The two files the tool leaves (the evidence's sha1 and sizes hold):

  | File | Size | sha1 | sha256 |
  |---|---|---|---|
  | `DUKE3D.GRP` | 11035779 | `a58bdbfaf28416528a0d9a4452f896f46774a806` | `f943d0c2e2a0803a644a2107c81ea897dec87596d9dd1a6a432131ad6f5818d6` |
  | `DUKE3D.EXE` | 1178963 | `8f3d99cfcbdef212a02c471eadfe8683f673dd15` | `6e6f5159f21e795302221622df8be89325ede968c099126d5421dbec589ab3be` |

- The same bytes, measured the same day: the second address (no redirect) and the third give the
  archive with the same sha256. A different package, `duke3d1.3D.exe` on `rtcm.site` (5989558
  bytes, an `MZ` file that Python reads as a zip, with `License.doc` of 9402 bytes and the
  members `Duke3d.grp` and `Duke3d.exe`), holds two files with the sha256 above. So the digests
  of the two files do not identify this archive; the digest of the archive does. Nothing here
  uses that package.
- The archive is not the 1996 package: its `LICENSE.TXT`, byte for byte that of the zip inside,
  is dated 1998-07-16 in the inner zip and carries the version line `[V.7.16.98]`. Whether 3D
  Realms made this package itself is not shown by anything in the archive: `FILE_ID.DIZ` says
  "by 3D Realms Entertainment"; the page of `rtcm.site` says 3D Realms changed this installer
  archive in 2012; the uploader of `archive.org` writes that the timestamps claim 1996 and the
  license text is of 1998. The 1996 original, with the same two files, was not found at a public
  address that answers (`ftp.3drealms.com` and `legacy.3drealms.com` do not resolve).
- The file that states who may distribute the shareware is `LICENSE.TXT`, paragraphs `[3][B]` and
  `[3][C]` (the conditions: the complete set of files, unmodified), `[3][D]` (what needs written
  permission), `[5]` (the grant ends 30 days after notice) and `[7][D]` (no change, no
  disassembly of the Game). The owner reads the sentences in the pull request, where the author
  quotes `[3][B]`, `[3][C]`, `[5]` and `[7][D]` word for word from the file the tool unpacks
  and names the address: "For the owner". This issue draws no conclusion from them.

**The tool.** `python3 tools/shareware/fetch.py DIR` and `python3 tools/shareware/fetch.py --check
DIR`; standard library only; new file, SPDX line `GPL-2.0-or-later`, 100 columns, names under 30
characters. In the file, as module names, are `URL` (the address above, as written there),
`PINS` (a `namedtuple` `Pins(archive_size, archive_sha256, files)`, with 5924374, the archive's
sha256 above, and the pairs `("DUKE3D.GRP", sha256)` and `("DUKE3D.EXE", sha256)` above) and
`OUTER_MEMBER = "DN3DSW13.SHR"`. The functions `fetch(dest, url, pins)` and `check(dest, pins)`
take the address and the pins as arguments, and `main(argv)` is the only caller that passes
`URL` and `PINS`. The command line has no way to give another address or other pins.

`fetch.py DIR`, in this order:

1. If `DIR/DUKE3D.GRP` and `DIR/DUKE3D.EXE` both exist and have the pinned sha256: print
   `fetch.py: DIR ok` and exit 0. Nothing is downloaded.
2. Else read `URL` into memory, with `urllib.request.urlopen(URL, timeout=60)` and at most 5924375
   bytes. Other than 5924374 bytes is refused. Another sha256 is refused. Nothing has been
   unpacked or written until the archive passed both.
3. Take `DN3DSW13.SHR` from the archive and `DUKE3D.GRP` and `DUKE3D.EXE` from it, by exact name
   (the case of the letters of the pins). A missing member, or a zip that Python cannot read, is
   refused. Each of the two files with another sha256 is refused.
4. Create `DIR` (and its parents) if it is missing. For each file, remove what has the name
   `DIR/NAME.part` (`os.remove`; nothing there is no error), then make that name as a new file
   (`open` with mode `xb`) and write it. Rename the two onto `DIR/DUKE3D.GRP` and
   `DIR/DUKE3D.EXE`, replacing what is there. Print `fetch.py: DIR written`, exit 0. Other
   files of `DIR` are not touched.

`fetch.py --check DIR`: no network. For `DUKE3D.GRP` and then `DUKE3D.EXE`, one line if the file
is missing or has another sha256; with no line, `fetch.py: DIR ok`, exit 0.

Each line is printed once. DIR is as the command line gave it. `WANT` and `GOT` are 64 lower
case hex digits. Exit 1 for each line on standard error. ADDRESS is `URL`. REASON is the text
Python gives for the error (`str` of the exception), which this issue does not fix: for no
network it is `<urlopen error [Errno 101] Network is unreachable>` here.

| Case | Standard output | Standard error | Exit |
|---|---|---|---|
| fetch, `DIR` missing, both files then right | `fetch.py: DIR written` | | 0 |
| fetch, both files there and right | `fetch.py: DIR ok` | | 0 |
| fetch, a file wrong or missing, archive right | `fetch.py: DIR written` | | 0 |
| no answer, a timeout, or an HTTP error | | `fetch.py: cannot read ADDRESS: REASON` | 1 |
| archive not 5924374 bytes | | `fetch.py: archive is not 5924374 bytes` | 1 |
| archive sha256 `GOT` is not the pin | | `fetch.py: archive sha256 is GOT, not WANT` | 1 |
| not a zip, or cannot be read | | `fetch.py: archive: REASON` | 1 |
| `DN3DSW13.SHR` not in the archive | | `fetch.py: archive: no DN3DSW13.SHR` | 1 |
| `NAME` not in `DN3DSW13.SHR` | | `fetch.py: archive: no NAME` | 1 |
| a file's sha256 `GOT` is not its pin | | `fetch.py: NAME sha256 is GOT, not WANT` | 1 |
| `DIR` cannot be made or written, or is a file | | `fetch.py: REASON` | 1 |
| check, both right | `fetch.py: DIR ok` | | 0 |
| check, `NAME` missing | | `fetch.py: DIR: NAME is missing` | 1 |
| check, `NAME` wrong | | `fetch.py: DIR: NAME sha256 is GOT, not WANT` | 1 |
| no argument, one option, a `DIR` that is empty or starts with `-`, three arguments | | `fetch.py: usage: fetch.py DIR | --check DIR` | 2 |

`NAME` in a refusal is `DUKE3D.GRP` or `DUKE3D.EXE`, the first one that fails, in that order. In
`--check` both files are tried and a line is printed for each that fails, `DUKE3D.GRP` first.

What is left in `DIR` after a refusal that is not a failed write (all rows of exit 1 but the one
for `DIR`): what was there before. A wrong or missing file stays so; no `.part` file; a `DIR` the
call would have created does not exist. After a `HUP`, `INT` or `TERM` sent at the one moment
the test uses, when both `.part` files exist, the handlers end the program with exit 1 and no
line, through the code that removes the `.part` files and a `DIR` this call created. The same
code runs for a signal at another moment; no other moment was tried. After `KILL`, or a power
loss, a `.part` file can stay, and the next call overwrites it. Parents of `DIR` the call
created stay (measured with `TERM`). If the rename of the second file fails after the first,
the first is new and the second old; the next call sees it. The program writes to no place but
`DIR`: no temporary directory, no cache, no cookie. It prints no byte of the archive, no member
list, no progress.

A link under one of the four names `DIR/NAME.part` and `DIR/NAME` is removed or replaced and
never followed: a symbolic link or a hard link at `DIR/NAME.part` is removed before the file is
made, and the rename replaces a link at `DIR/NAME`. The file such a link named keeps its bytes,
and a file it named that did not exist is not made. `DIR`, or a directory above it, may be a
link: the two files are then written where it leads, which is the `DIR` the caller named. A
directory at `DIR/NAME.part` is the row "`DIR` cannot be made or written" (on Linux
`fetch.py: [Errno 21] Is a directory: 'DIR/NAME.part'`, exit 1, the directory stays).

**The test**, `tools/shareware/test_fetch.py`, standard library only, no network: `unittest`, one
class for each of the groups below. It builds archives itself with `zipfile` (deflate, a fixed date
and no comment): an outer zip with `LICENSE.TXT` (4 bytes `text`), `INSTALL.EXE` (4 bytes `inst`)
and `DN3DSW13.SHR`, the bytes of an inner zip with `DEMO1.DMO` (1 byte `d`), `DUKE3D.GRP` (the 10
bytes 0 to 9, sha256 `1f825aa2f0020ef7cf91dfa30da4668d791c5d4824fc8e41354b89ec05795ab3`) and
`DUKE3D.EXE` (the 6 bytes `MZ-exe`, sha256
`dc09dd06b7c81f29c9e0a791de966967eedceaab19e59e9b21190ab3fe5c8a6c`). The archive's pins are the
test's own, the size and sha256 of the archive it made, computed by `hashlib` in the test; the two
files' pins are the literals above. An archive is given to the code by a `file:` address of a file
holding it, and goes through the same `read_url`, `download`, `unpack` and `install` as the real
one; only `URL` and `PINS` differ. How: the functions take them as arguments (above). What it
costs: the real `URL` and the real pins are read by no offline run of `fetch`; the test compares
them with literals it holds (a value copied twice: a wrong digit in both places passes, and only
the run that downloads shows it), and one test runs `main` with `urlopen` replaced by a function
that returns the test's archive, to show that `main` asks `URL` with `timeout=60` and refuses
other bytes with the real size. The test imports the module, and a Python caller could pass other
pins; no command line, file or variable of the environment does.

- `Fetch.test_new_dir`: `DIR` does not exist. Exit 0, standard output
  `fetch.py: DIR written`, empty standard error; `DIR` holds exactly `DUKE3D.EXE` and `DUKE3D.GRP`,
  with the bytes of the test.
- `Fetch.test_up_to_date`: both files there and right, the address `file:///no/such/archive`. Exit
  0, `fetch.py: DIR ok`: the address is never read.
- `Fetch.test_wrong_file_replaced`: `DUKE3D.GRP` is `bad` (3 bytes), `DUKE3D.EXE` right, a file
  `NOTES` of 4 bytes. Exit 0, `written`; `DIR` holds the three; `DUKE3D.GRP` is the 10 bytes.
- `Fetch.test_other_bytes`: the archive with byte 100 xor 1. Exit 1, standard output empty,
  standard error the line `archive sha256 is GOT, not WANT` with both digests; `DIR` holds
  only the `DUKE3D.GRP` of `bad` that was put there, still `bad`.
- `Fetch.test_size`: the archive plus one byte, and the archive less one byte. Exit 1,
  `archive is not N bytes` with N the size of the archive; the same state of `DIR`.
- `Fetch.test_not_a_zip`: ten bytes `0123456789` with their own pins. Exit 1,
  `fetch.py: archive: File is not a zip file`.
- `Fetch.test_outer_member_missing`: the outer member is named `DN3DSW13.ZIP`. Exit 1,
  `fetch.py: archive: no DN3DSW13.SHR`.
- `Fetch.test_inner_member_missing`: the inner zip has only `DUKE3D.GRP`: `fetch.py: archive: no
  DUKE3D.EXE`; the inner zip has `duke3d.grp` and `DUKE3D.EXE`: `fetch.py: archive: no DUKE3D.GRP`.
- `Fetch.test_file_sha256`: the archive's pins right, the pin of `DUKE3D.GRP` set to the sha256 of
  `DUKE3D.EXE` (and, in a second run, the pin of `DUKE3D.EXE` set to that of `DUKE3D.GRP`). Exit 1,
  `fetch.py: DUKE3D.GRP sha256 is GOT, not WANT` (and `DUKE3D.EXE`), nothing written.
- `Fetch.test_no_answer`: an address on 127.0.0.1 whose port is listening and never answers, the
  timeout set to 0.3 seconds. Exit 1, one line that starts `fetch.py: cannot read ADDRESS: `; `DIR`
  does not exist.
- `Command.test_dest_is_a_file`: `DIR` is a file of one byte, run as the real command, with
  `DIR` and with `--check DIR`. Exit 1, one line that starts `fetch.py: `, no network used.
- `Check`: both right: `fetch.py: DIR ok`, exit 0; `DUKE3D.EXE` missing: the one line
  `fetch.py: DIR: DUKE3D.EXE is missing`; `DUKE3D.GRP` of `bad`: the line `fetch.py: DIR:
  DUKE3D.GRP sha256 is GOT, not WANT` with the sha256 of the 3 bytes and the pin; `DIR` missing:
  the two `is missing` lines, `DUKE3D.GRP` first. Exit 1 for each of the three.
- `Command.test_usage`, the real command as a child process: no argument, `a b`, `--check`,
  `--check a b`, `--bogus a`, `-x`, an empty argument, `--check` and an empty argument, `--check
  -x`. Each exits 2, empty standard output, standard error the usage line.
- `Command.test_check_real_pins`: `--check` of a missing `DIR` with the real pins: exit 1, two
  `is missing` lines.
- `Command.test_real_address_and_pins`: `URL` and `PINS` equal the literals of this text.
- `Command.test_main_real_address_pins`: as above: `urlopen` is asked `URL` and `timeout=60`
  once; exit 1; `fetch.py: archive is not 5924374 bytes`; `DIR` does not exist. In it
  `install_signal_handlers` is replaced by a mock, which `main` called once with no argument:
  the test's process keeps its own handlers.
- `Signals` (not on Windows: `os.kill` there ends the process): a child process runs `fetch` with
  the handlers installed, a new `DIR`, the test's archive, and `os.replace` replaced by a function
  that sends the signal to its own process when both `.part` files exist. For `HUP`, `INT` and
  `TERM`: exit 1, empty output, `DIR` does not exist. And with a file `NOTES` already in `DIR`,
  for `TERM`: `DIR` holds only `NOTES`. And `Signals.test_signal_keeps_empty_dir`: `DIR` is
  there and empty, `TERM`: exit 1, empty output, `DIR` is there and holds nothing.
- `Links` (not on Windows: a symbolic link there needs a privilege). `DIR` is made by the test;
  `outside` is a path beside `DIR`, not in it. Each case: exit 0, `fetch.py: DIR written`, empty
  standard error, `DIR` holds exactly the two files with the test's bytes and neither is a link.
  - `test_part_is_a_link`: `outside` holds 18 bytes `x`, `DIR/DUKE3D.GRP.part` is a symbolic
    link to it: `outside` still holds them.
  - `test_part_is_a_dangling_link`: `DIR/DUKE3D.EXE.part` is a symbolic link to `outside`,
    which does not exist: it still does not.
  - `test_part_is_a_hard_link`: `DIR/DUKE3D.GRP.part` is a hard link of `outside` (18 bytes
    `x`): `outside` still holds them.
  - `test_final_is_a_link`: `DIR/DUKE3D.GRP` is a symbolic link to `outside` (18 bytes `x`):
    `outside` still holds them. This one passes without the change of step 4: the rename
    replaces the link.

Registered in `CMakeLists.txt`: `add_test(NAME shareware_tools COMMAND python3 -m unittest discover
-s tools/shareware -p test_*.py WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})`, after the line of
`frame_tools`, with the label `unit`: the line that sets the labels of `regen_test`, `trace_tools`
and `frame_tools` names it too. Nothing else of the file changes; the label `unit` holds one test
more. It prints, in `ctest`, `shareware_tools` and `Passed`; run by `unittest`, `Ran 26 tests` and
`OK`.

**Measured** by the drafting agent on 2026-12-13, Python 3.14.10, with the change in a scratch
tree on `f500d8f`. Its command was the test, the fetch and the check without CMake:
`python3 -m unittest discover -s tools/shareware -p "test_*.py"`, then the two calls of
`fetch.py`. The acceptance command above is measured under "By the coordinator".

- That command before the change exits 1 at its first part, 0.1 seconds in:
  `ImportError: Start directory is not importable: 'tools/shareware'`.
- With it, `build/shareware` missing, twice: exit 0 in 4.08 and 4.43 seconds, standard output
  `Ran 21 tests ... OK`, then `fetch.py: build/shareware written`, then `fetch.py: build/shareware
  ok`. With both files there and right the command is offline and takes 2 seconds: the test only.
  Without the network (`unshare -rn`), a missing `DIR`: the test passes, then `fetch.py: cannot
  read URL: <urlopen error [Errno 101] Network is unreachable>` with the address written out,
  exit 1, `DIR` not made. A server that answers 404: `fetch.py: cannot read ADDRESS: HTTP Error
  404: File not found`, exit 1. The test alone: `python3 -m unittest discover -s tools/shareware
  -p "test_*.py"`, 21 tests, 1.1 to 2.5 seconds.
- Each case of the table was run with the real address on a built `DIR` (a byte of the GRP
  changed, the EXE moved away, no network) and gave the line and the status above. An answer of
  other bytes, made by replacing `urlopen` with a function returning the real archive with one
  byte changed, gives `archive sha256 is 3f9c7bbd...49126b, not c67efd17...3ddd0e` with the full
  digests, exit 1, and no `DIR`; an HTML page of 26 bytes gives `archive is not 5924374 bytes`.
- `python3 tools/check/licences.py`: `licences: no finding in 337 files`, exit 0.
  `python3 tools/check/style.py --check f500d8f`: `style: not worse than ...`, exit 0 (it needs no
  build). `python3 tools/check/baseline.py --check f500d8f`: `baseline: not worse than f500d8f`,
  exit 0, 43 seconds, no build of the game. `python3 tools/backlog/check.py` exits 0 with this
  text in place of the old one.
- The registration, in a scratch `CMakeLists.txt` of its own that holds only the new
  `add_test` and its label: `ctest -N -L unit` lists `shareware_tools`, and `ctest -R
  shareware_tools` passes in 3.1 seconds. The whole `CMakeLists.txt` was not configured: it
  fetches SDL3.
- Python's `zipfile` reads both zips, every member of method 8 (deflate, the only method in
  either), and `unzip` does too. Read in the lists of installed software that GitHub publishes
  for its images (`actions/runner-images`, the readme of Ubuntu 24.04, macOS 15 and Windows
  2025, read on 2026-12-13, not measured on those systems): Python 3 is listed on all three
  (3.12.3, 3.14.7, 3.12.10). `curl` is listed on Ubuntu (8.5.0) and macOS (8.21.0), not on
  Windows; `unzip` on Ubuntu only; `sha256sum` (coreutils) on Ubuntu only; `shasum` on none;
  Windows lists Git 2.56.1 and 7zip. The only tool of the five that is on all three is Python;
  `fetch_refs.sh` and `mkboot.sh` use `curl`, `unzip` and `sha256sum`. That decides the language.
- 38 breaks of the tool, one each (the table is in the notes), each killed by at least one test;
  one, `GRP` left out of the loop that checks the files' pins, survived the first version of
  the test and is the reason for the second run of `test_file_sha256`.

**Tested by the acceptance command** (the author breaks each once and sees `test_fetch.py` fail):

- That the test is registered under the name `shareware_tools` with the label `unit`: without
  either, `ctest` finds no test and `--no-tests=error` stops the command.
- Each pinned value: a digit of the archive's sha256, of `DUKE3D.GRP`'s, of `DUKE3D.EXE`'s; the
  size 5924374; a character of `URL`; `timeout=60` (changed to 61, or not passed).
- The archive checks: its size (and `read(size + 1)`), its sha256; each member by exact name (a
  case-insensitive match; the check removed; the outer name changed to `INSTALL.EXE`; the two
  inner names swapped; the file checks of `GRP` or of `EXE` left out); a zip error not caught.
- What is written: the early return when both files are right (removed); a wrong file kept when
  the other is right; a file left out; the write straight to the final names; the removal of
  the `.part` files; the removal of a `DIR` made by the call; the flag that says it was made
  (inverted; and true whatever was there); the removal of what has a `.part` name before the
  write (left out); each of the three signals (its name left out of the names
  `install_signal_handlers` goes through; `TERM` alone in them; a handler that exits 0); the
  call of `install_signal_handlers` in `main` (left out).
- The check: a wrong sha256 ignored, a missing file ignored, only the first problem reported,
  exit 0 on a problem.
- The command line: the usage status; an empty `DIR`; a `DIR` that starts with `-`; an `OSError`
  not caught in `main`; a download error not caught.
- The output: the `written` line printed as `ok`; the archive's digest printed on success.

**Not tested by it:**

- The real archive, the real address and the real digests in a run that downloads. The acceptance
  command does it once, when `build/shareware` has not both files: it needs the network, and
  passes without it only when both files are there. The test compares the pins with literals.
- That `https` works on the other two systems (certificates, a proxy), and that `python3` is the
  name of Python there. Nothing was run on macOS or Windows, and no Python
  but 3.14.10 on Linux (the images have 3.12).
- `KILL`, a full disk, a power loss, and a failure of the second rename; `INT` as the signal of a
  shell job that started with it ignored (the handler is set again, and the test sends it).
- The timeout bounds each wait, not the whole download: a host that sends a byte a minute is not
  stopped before the 5924375 bytes. Redirects to another host or to `http` are followed and
  nothing checks the host: the pins decide.
- A zip with a member of another compression method, an encrypted member or a damaged one with
  the right archive digest: the code catches `BadZipFile`, `zlib.error`, `NotImplementedError`
  and `RuntimeError` and one test reaches only `BadZipFile`.
- That the files in `DIR` are what M9-02 to M9-06 want. They work from what their own texts say.
- The mode `xb` of step 4: after the removal no case has anything under a `.part` name, and
  with `wb` there the test passes. It is for a link made between the removal and the `open`.
- That the parents of `DIR` are made: with `os.mkdir` in place of `os.makedirs` the test
  passes (the first review, which saw two missing parents made by hand).
- A zip that `zipfile` answers with an exception outside the four: the first review saw
  `ValueError: negative seek value` from 18 of 2451 archives of the test's making with one bit
  changed and pins of their own, a traceback where the table has `fetch.py: archive: REASON`.
  The real pins refuse such bytes before anything is unpacked.

**Not here:**

- A second address. Two serve the same bytes (above) and the tool has one: see "Decided by the
  coordinator".
- The workflow, the cache and artifact rules (M9-04: no step may see `DIR`), the choice of `DIR`,
  and `python3` against `python` in a workflow.
- Unpacking more than the two files, a listing, or keeping the archive. What the other issues
  of the milestone need beyond the two files is not said by their texts: M9-02 names the demos
  that are in the GRP and the EXE; M9-03 the GRP; M9-04 only the directory; M9-05 and M9-06 the
  demos "of the shareware". Whether the loose `DEMO1.DMO` to `DEMO3.DMO`, `GAME.CON`, `DEFS.CON`,
  `USER.CON` or `DUKE.RTS` of the archive are needed, the one that needs them decides.
- Running `INSTALL.EXE` or `DN3DSW13.SHR` as programs, under any emulator.
- A retry, a progress bar, a proxy option, a mirror list, a way to give another address.

**For the owner**, before a workflow uses the tool:

- The address to approve is `URL` of the table under "What is known", the Internet Archive, in an
  item uploaded on 2025-08-13 by an account that is not 3D Realms's. The Internet Archive is a
  free online service; whether this item stays is not in the hands of the project.
- The terms: the author quotes `[3][B]`, `[3][C]`, `[5]` and `[7][D]` of `LICENSE.TXT` word for
  word in the pull request, from the file the tool unpacks. The owner decides whether a test
  machine that downloads the archive, unpacks two files and deletes them is inside them. The
  notes of the draft hold the same quotes.
- That the grant ends 30 days after a notice (`[5]`), and that the evidence's rule stands: the
  shareware is fetched at run time, never stored.

**Decided by the coordinator.**

- Python, not `sh`: of `curl`, `unzip`, `sha256sum`, `shasum` and `python3`, GitHub lists Python
  alone on its three images (above, read and not measured). The first text of this issue named
  `tools/shareware/fetch.sh`.
- One address. A second one is one more site for the owner to approve and three more cases,
  for a download that the local machine no longer needs (below).
- The test has the label `unit`: it needs no network and no game file, and the jobs of GitHub's
  machines run it.
- The acceptance command goes through `ctest`, so that the registration is tested. It configures
  the tree (the SDL3 release is fetched once, about 30 seconds) and builds nothing.
- `fetch.py DIR` is never given a directory under `gamefiles/`: the tool writes, and the game
  files are read only. `fetch.py --check DIR` writes nothing and may be given one.
- Since 2026-12-13 `$DN3D_GAMEFILES/1.3d-sw/c-drive/DUKE3D` holds the two files (the introduction
  of this milestone). Which directory a test of M9-02 to M9-06 reads, that one or the one this
  tool fills, is theirs to say; this tool does not look at `DN3D_GAMEFILES`.
- The owner has not yet approved the address for a workflow ("For the owner"). The acceptance
  command downloads from it on the machine of whoever runs it; the owner had the same archive
  fetched from there on 2026-12-13.

**By the coordinator**, 2026-12-13, Python 3.14.10, CMake 4.5.1, `nice -n 19`, on the drafting
agent's commit merged with `16e36fb` in a scratch tree:

- Before the change, in a tree of `6e294ab` that has a build directory:
  `ctest --test-dir build -R "^shareware_tools$" --no-tests=error` exits 8 with
  `No tests were found!!!`: the command stops at its second part.
- With the change, no `build/` there: the acceptance command exits 0 in 61 seconds:
  `100% tests passed out of 1`, `fetch.py: build/shareware written`, `fetch.py: build/shareware
  ok`. Again on what that left: exit 0 in 3 seconds, `100% tests passed out of 1` and
  `fetch.py: build/shareware ok` twice. `git status --porcelain` prints nothing after each.
- `fetch.py --check` on `1.3d-sw/c-drive/DUKE3D` of the game files: `ok`, exit 0. On
  `1.1-sw/c-drive/DUKE3D`: two lines `sha256 is ..., not ...`, exit 1.
- Not run by the coordinator: the test's cases one by one, the breaks, the run without the
  network. The tool's code was read: it writes to `DIR` alone.

Settled from what its author raised (pull request 201):

- Where this text is silent the author kept the draft's choices: the constants `TIMEOUT_S` (60)
  and `USAGE`; the exception `Refused` for a refusal; `http.client.HTTPException` caught with
  `OSError` as an error of reading the address; in the test a class `Base` with no test of its
  own, the names of the tests of `Check` and `Signals`, and `socket.setdefaulttimeout(10)` in
  `test_no_answer`. None of them is a rule of this issue.
- `os.makedirs` stands inside the `try` whose `finally` removes the `.part` files and a `DIR`
  the call made. A signal between the line that notes whether `DIR` was there and that `try`,
  or during the removal, can leave a `DIR`: no such moment is tested, as "The tool" says.
- The comment the draft put above the test in `CMakeLists.txt` is not there: the file gains the
  `add_test` and the name on the line of the labels, as "The test" says.
- The branch holds a merge of `d75a7e1` (M3-08), which landed first.
- The author's numbers on `be5b241`, to be compared with the review's: the command exits 0 in
  28.1 seconds from a tree with no `build/` (`100% tests passed out of 1`, `written`, `ok`)
  and in 2.3 on what that left (`ok` twice); on `551c017` it exits 8 after 22 seconds with
  `No tests were found!!!`. The test alone: 21 tests, 1.5 seconds. 41 breaks, each killed: 38 of
  the code, run without the network, and 3 of the registration.

Changed after the first review (pull request 201, rejected on `be5b241`), 2026-12-13:

- The review made `DIR/DUKE3D.GRP.part` a symbolic link to a file outside `DIR`: the tool
  exits 0 with `fetch.py: DIR written`, the outside file holds the bytes of the GRP and
  `DIR/DUKE3D.GRP` is left a link to it. A hard link there is overwritten the same way, and a
  dangling link at `DIR/DUKE3D.EXE.part` makes a new file outside `DIR`. This text shared the
  cause: its step 4 asked for a plain write of `DIR/NAME.part`, said that nothing is written
  outside `DIR` and described no link. Step 4, the paragraph on links after it, the class
  `Links`, `test_signal_keeps_empty_dir`, the mock in `test_main_real_address_pins`, the
  count of 26 tests and the two lists are the answer.
- The docstring of `download` said "Reads only memory; writes nothing." and its first statement
  reads the address. It says what the function reads: the address, into memory.
- The comment at `socket.setdefaulttimeout(10)` in `test_no_answer` said that a read with no
  timeout of its own "fails here". It does not: with the timeout not passed that test passes
  after 10 seconds, and `test_main_real_address_pins` is the one that fails. The comment says
  what the 10 seconds are for and claims no failure.
- The quotation of `LICENSE.TXT` in the pull request's text holds the four paragraphs and
  their blank lines, and no other line: no heading line of `[7]`, and no line `...` that the
  file does not have. What is left out is said outside the quotation.
- The measured sentences of this text that count 21 tests are those of the commits they name.

**By the coordinator**, 2026-12-13, Python 3.14.10, on a copy of the two files of `be5b241`
outside the tree, with the change of step 4 and the six new cases written by the coordinator
(not kept): `Ran 26 tests`, `OK`, in 1.4 seconds. On the tool of `be5b241` the three cases of
`Links` with a `.part` name fail and no other. With the removal left out the same three end in
an error. With the flag always true `test_signal_keeps_empty_dir` fails and no other; with the
call left out of `main`, `test_main_real_address_pins` and no other. With `wb` for `xb`: 26
tests, `OK`.

Settled from what its author raised in its answer (pull request 201, head `1c427f0`):

- One commit on `be5b241`, in `tools/shareware/fetch.py` and `tools/shareware/test_fetch.py`
  alone. The branch holds no merge of a later `origin/master`; it merges into `68f3c3c`.
- Besides the two texts above the author reworded three: the first docstring of the file and
  the docstring of `install`, which now say what is removed, made and renamed, and the comment
  of the handler, which said "Unwinds through install's finally" and now says that
  `SystemExit` runs that `finally` when the signal comes inside its `try`. The docstring of
  `download` says "Reads the address into memory; writes no file."
- The rows of the table that the author ran by hand with the real archive, and `--check` on
  the game files, were run on `b96c7c7` and not again on `1c427f0`, to spare the address
  another download. The pull request's text says which commit each ran on. The review may
  run them again.
- The author's numbers on `1c427f0`, to be compared with the review's: the new test on the
  tool of `be5b241` exits 1 with `Ran 26 tests` and three failures, the cases of `Links` with
  a `.part` name; on `1c427f0` `Ran 26 tests`, `OK`, in 1.5 seconds. The command exits 0 in
  5.2 seconds with `build/` there and `build/shareware` not (`written`, then `ok`) and in 2.6
  on what that left (`ok` twice). 44 breaks of the code, each killed, with the loopback up
  in a namespace without the network; the 3 of the registration are those made on `b96c7c7`.
  Of the signals: with `SIGTERM` out of the names the three cases of `Signals` fail, with
  `SIGHUP` or `SIGINT` out `test_signal_leaves_nothing` alone.

Seen by its second review, left as it is (pull request 201, accepted, merged as `fa00aa0`):

- The numbers: on `d75a7e1` the command exits 8, `No tests were found!!!`; on `1c427f0` it
  exits 0 in 26 seconds from a clean tree (`written`, `ok`) and in 3 on what that left (`ok`
  twice), and 0 in the merged trees of `cb6f7f2` and of `0b04f22`; 9 and 120 trace tests on
  each of the four trees; `ctest -L unit` 23 of 23 with the game files unset. 45 breaks, one
  for each listed thing, each killed. The new test on the tool of `be5b241`: three failures,
  the cases of `Links` with a `.part` name. By the coordinator on `fa00aa0`, with a `build`
  already there: exit 0 in 8 seconds, `100% tests passed out of 1`, `written`, `ok`; the two
  files it fetched were deleted after.
- "The program writes to no place but `DIR`" and "`--check` writes nothing" speak of the
  tool's own writes. What the interpreter writes for a variable of its own is not among
  them: with `SSLKEYLOGFILE=F` exported, `fetch.py DIR` makes `F` (54 bytes) when `urllib`
  builds its opener, and with `PYTHONPYCACHEPREFIX=X` any Python program leaves `.pyc`
  files under `X`. The review took that reading; it is the issue's.
- A link at `DIR/NAME` is read through at step 1: with both final names links to right files
  outside `DIR` the tool says `ok` and the links stay. "Removed or replaced and never
  followed" is said of the writes.
- `DIR` a dangling link: `fetch.py: [Errno 17] File exists: 'DIR'`, exit 1, after the address
  was read; nothing is made. A signal at the second rename leaves a `DIR` the call made with
  `DUKE3D.GRP` alone, inside the limit "no other moment was tried".
- Single changes that pass the test and that no list names: `RuntimeError` out of the four
  exceptions caught, `http.client.HTTPException` out of those of the read, the variable that
  says the call finished never set. "The write straight to the final names" is killed by the
  cases of `Signals` alone.
- The pull request's text says "the four classes of the issue" where there are five, names
  the lines left out between `[5]` and `[7][D]` and not those between `[3][C]` and `[5]`,
  and holds a part "Answer to the first review".
- Not run by anyone: macOS, Windows, Python 3.12, which GitHub's images have (M9-04). The
  review asked the address four times.

## M9-02 Oracle on the shareware EXE

- Kind: non-simulation
- Depends: M9-01, M8-02
- Traces: unchanged
- Acceptance: `sh tools/oracle/regen.sh --check --only 1.3d-sw`
- Runs on: data

`tools/oracle/addr/1.3d-sw.json`, carried over from the registered 1.3D table with
`tools/tracespike/xferaddr.py` (move it to `tools/oracle/`) and checked by two identical runs.
Corpus lines `1.3d-sw/NAME` for every demo in the shareware GRP and their replays on its maps; DOS
traces committed. Report the size of the player record and of `hittype[]` in this EXE.

## M9-03 The shareware branch (filed once per function)

- Kind: fix
- Depends: M9-02, M8-06
- Traces: may change: `1.3d-sw` lines only
- Acceptance: `sh -c 'python3 tools/trace/status.py --improved origin/master && ctest --test-dir build -L "retail|retail14|retail13" --output-on-failure'`
- Runs on: data

`version.c` knows the shareware GRP. First pull request: the port plays the `1.3d-sw` lines and
their status is recorded, with `python3 tools/trace/script.py 1.3d-sw` equal. Then M8-06's steps for
each divergence. The 2003 source marks shareware code with `VOLUMEONE` (39 places); that is a guide
to where, the shareware EXE decides.

Known since M3-30 was brought to standard: the names of the episodes and the skills, where the
shareware EXE holds them in its data and its CON does not define them, are a branch of this issue;
M8-03 has the note for 1.3D.

## M9-04 Shareware trace test on GitHub's machines

- Kind: non-simulation
- Depends: M9-03, M2-12
- Traces: unchanged
- Acceptance: `sh tools/check/ci_green.sh shareware.yml`
- Runs on: any

`.github/workflows/shareware.yml`, hosted, on pull requests and pushes, for the four builds of
`build.yml`: fetch, build, `ctest -L shareware` (the `1.3d-sw` lines). No cache step and no upload
step may see the shareware directory.

Known since the reviews of pull request 201 (M9-01): `tools/shareware/fetch.py` was run
with Python 3.14.10 on Linux alone; GitHub's images have 3.12. The first run of this
issue's job is the first run of the tool there. The owner has not yet approved the address
for a workflow (M9-01, "For the owner").

## M9-05 Shareware screens

- Kind: drawing
- Depends: M9-03, M8-09
- Traces: unchanged
- Acceptance: `python3 tools/frame/status.py --improved origin/master`
- Runs on: data

Frames of the shareware's own screens (the ordering pages, the refusal of episodes 2 and 3, the
quit screens) and every 100th tic of its demos, with the EXE's checksums; the port equals them.

## M9-06 Release packages play a shareware demo

- Kind: non-simulation
- Depends: M9-04, M7-04
- Traces: unchanged
- Acceptance: `sh tools/check/ci_green.sh package.yml`
- Runs on: any

The `smoke` job of `package.yml` now also fetches the shareware and runs the packaged binary on one
shareware demo with `tools/trace/port.py --binary`. The trace equals the committed one, on all
three systems.
