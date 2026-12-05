# M7 First release

Exit test: `sh tools/release/verify.sh latest`

A git tag makes GitHub build, package and attach binaries for Linux, macOS and Windows. Each
package starts on a machine with nothing installed, and the Linux package plays the 1.5 and 1.4
demos on the local runner with traces equal to DOS. No package holds game data.

The owner pushes tags. Agents do not. Until M9 no hosted machine has data the port can play, so
the hosted check is only that the program starts.

## M7-01 Start-up without data

- Kind: non-simulation
- Depends: M2-08, M3-10
- Traces: unchanged
- Acceptance: `sh -c 'cmake --build build -j && ctest --test-dir build -L "unit|retail" --output-on-failure'`
- Runs on: data

The port looks for the GRP in the working directory, then beside the executable, through the
platform layer. Its first line of output is its own version, taken from `git describe` at build
time. With no GRP it names what it looked for and exits with status 2, before any window opens.
Unit test: the binary in an empty temporary directory gives status 2 and both lines.

## M7-02 Packages

- Kind: non-simulation
- Depends: M2-10, M2-12
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/release/check_package.py --self-test && sh tools/release/package.sh build/dist && python3 tools/release/check_package.py build/dist/*'`
- Runs on: any

`tools/release/package.sh DIR` builds a release configuration and writes one archive:
`vibe-nukem-3d-VERSION-linux-x86_64.tar.gz`, `-macos-arm64.zip` or `-windows-x86_64.zip`. Inside:
the binary, `README.txt` (which game files are needed and where they go), the GPL v2 text, the
linking exception, `BUILDLIC.TXT`, SDL's licence, and the LGPL text once Nuked OPL3 is in the tree.
`README.txt` repeats Ken Silverman's condition: not sold, not put on physical media.

`tools/release/check_package.py ARCHIVE...` exits 1 when a listed file is missing, when the binary
needs a shared library outside the system's own (`ldd`, `otool -L`, `objdump -p`), or when any
member has a game data extension (GRP, CON, ART, MAP, DMO, RTS, VOC, MID, ANM, SAV).

Not built: an Intel macOS package, code signing, notarisation, installers.

## M7-03 Package workflow

- Kind: non-simulation
- Depends: M7-01, M7-02
- Traces: unchanged
- Acceptance: `sh tools/check/ci_green.sh package.yml`
- Runs on: any

`.github/workflows/package.yml`, hosted runners, on pull requests and on `workflow_call`. Per
system: job `package` builds and runs `package.sh` and `check_package.py`, then uploads the archive;
job `smoke` runs on a fresh runner with no checkout of the source and no compiler step: it
downloads the archive, unpacks it in an empty directory, runs the binary and expects status 2 and
the version line.

## M7-04 Release on tag

- Kind: non-simulation
- Depends: M7-03, M4-01
- Traces: unchanged
- Acceptance: `sh tools/release/verify.sh v0.0.0-rc1`
- Runs on: any

`.github/workflows/release.yml`, on tags `v*` only:

1. calls `package.yml`;
2. job `retail` on `[self-hosted, dn3d-data]`: preflight, download the Linux archive, unpack, and
   run `python3 tools/trace/port.py --binary PATH NAME` for the six shipped demos of 1.5 and 1.4
   (`port.py` gains `--binary`);
3. job `publish`, after both: create the release of that tag with the three archives and a
   `SHA256SUMS` file. A tag with a `-` in it is a pre-release. Only this job may write.

`tools/release/verify.sh TAG`: download the release with `gh`, check the sums, run
`check_package.py` on each archive, and check that the workflow run of that tag is green in every
job. `latest` means the newest release that is not a pre-release.

Ask the owner in the pull request to push `v0.0.0-rc1` on your branch head. Do not push it.
