# M12 Setup tool

Exit test: `sh -c 'ctest --test-dir build -L setup --output-on-failure && sh tools/check/ci_green.sh package.yml'`

A separate program that writes `DUKE3D.CFG` in the original format, so the game needs no menu the
original did not have. It replaces `SETUP.EXE`; it does not imitate its screens.

## M12-01 Setup core, driven by a script

- Kind: non-simulation
- Depends: M6-05
- Traces: unchanged
- Acceptance: `ctest --test-dir build -L setup --output-on-failure`
- Runs on: data

`Setup/src`, program `duke3d-setup`, using the game's config reader and writer. `--script FILE`
applies a list of `key = value` choices with no window and writes the file. Test, label `setup`: a
script that changes one setting of each group (a key, the mouse, the sound volumes, the screen
size); the port reads the result, and the DOS EXE started with it holds the same settings in memory
(the oracle of M6-05).

## M12-02 Screens

- Kind: non-simulation
- Depends: M12-01, M2-06
- Traces: unchanged
- Acceptance: `ctest --test-dir build -L setup --output-on-failure`
- Runs on: data

An SDL3 window with keyboard-driven lists: keys, mouse and joystick, sound and music volumes, screen
size from vanilla's list, network game (host, join, master address). Each screen changes the same
values the script does. Test: synthetic key events through the platform layer walk every screen and
the written file equals the expected one. No pixel proof.

## M12-03 In the packages

- Kind: non-simulation
- Depends: M12-02, M7-04
- Traces: unchanged
- Acceptance: `sh tools/check/ci_green.sh package.yml`
- Runs on: any

Packages gain `duke3d-setup`; `check_package.py` expects it; the `smoke` job runs it with a script
and checks the file it writes.
