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
- Acceptance: `sh -c 'sh tools/shareware/fetch.sh build/shareware && sh tools/shareware/fetch.sh --check build/shareware'`
- Runs on: any

`tools/shareware/fetch.sh DIR`: download the unmodified shareware 1.3D archive, check its sha256,
unpack `DUKE3D.GRP` and `DUKE3D.EXE` into DIR. Find a public site the shareware's own vendor text
allows to offer it; quote that text and name the URL in the pull request, for the owner to approve.
Pin the sha256 of the archive and of both files. How the archive unpacks is not known; if its
installer needs DOS, run it under the oracle's emulator. `--check` verifies the two files.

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

## M9-04 Shareware trace test on GitHub's machines

- Kind: non-simulation
- Depends: M9-03, M2-12
- Traces: unchanged
- Acceptance: `sh tools/check/ci_green.sh shareware.yml`
- Runs on: any

`.github/workflows/shareware.yml`, hosted, on pull requests and pushes, for the four builds of
`build.yml`: fetch, build, `ctest -L shareware` (the `1.3d-sw` lines). No cache step and no upload
step may see the shareware directory.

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
