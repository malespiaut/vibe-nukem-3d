# M5 Drawing and screens, 1.5 and 1.4

Exit test: `sh -c 'python3 tools/frame/status.py --all-equal && ctest --test-dir build -L "frames|exeframe|palettes" --output-on-failure'`

Every frame named in `tests/frames.txt` has the palette indexes and colours of the same frame of
the EXE: the 95 demo frames of 1.5 and the 14 of 1.4 measured in `docs/evidence/README.md` (1c, 1e),
the menus, the 2D screens. The start-up palettes come in the EXE's order. 320x200 only.

A frame dump is game data and is never stored. The repository holds one line per frame: its two
checksums.

## M5-01 Frame hashes of 1.5 from the EXE

- Kind: non-simulation
- Depends: M1-10
- Traces: unchanged: each run that captures has its trace compared with the committed one
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -R "^oracle_tools$" --no-tests=error --output-on-failure && ctest --test-dir build -R "^regen_test$" --no-tests=error --output-on-failure && sh tools/oracle/regen.sh --check --frames'`
- Runs on: data

Goal: for a list of frames of the three 1.5 demos, two checksums of what the DOS EXE draws, kept
in the repository and made again by one command: `tests/frames.txt`, `tests/frames/NAME.txt`,
`regen.sh --frames`. M5-02 holds the port's frames against these lines.

A drafting agent diagnosed this on `7caad98` with a spike, never pushed; the coordinator ran the
spike again on `a260d3c`, to which no file of `tools/oracle/` had changed. A spike proves a
design: the author writes the change from this text and runs its own commands. The text of
before asked for more in one issue: the 1.4 frames are M5-16, the screen with no demo is
M5-17, frames with keys come with the screens that need them (M5-13).

**What the tree has**, at `7caad98`, read by the drafting agent:

- `tools/tracespike/dostrace.py` takes a frame (`--frames PREFIX:TIC,...`, `--menu-frame`,
  `--frame-key`). At a listed tic it masks the timer interrupt, writes `totalclock`,
  `lastvisinc`, the cloud clock and the cloud panning, runs `domovethings()`, takes the second
  redraw with the state of `rand()` set to 1, and writes `0xa0000` (64000 bytes) and QEMU's
  screen dump to files. It has no list file and no checksum, and gets its palette from the screen
  dump, so it knows only the colours the picture uses.
- `tools/oracle/dostrace.py` writes traces and takes no frame. `tools/oracle/addr/1.5.json` and
  `1.4.json` hold every address a capture needs: `preflip`, `flipped`, `rand`, `totalclock`,
  `lockclock`, `lastvisinc`. `1.3d.json` holds them too, and lacks `cloudtotalclock` and
  `keydown`.
- `tests/frames.txt` and `tests/frames/` do not exist. `regen.sh` has `--check` and `--only`.
- The port (M2-04, `Platform/src/plat_frame.c`) writes `TIC INDEXES PALETTE`. INDEXES is the CRC32
  of 200 rows of 320 bytes; PALETTE is the CRC32 of 768 bytes, blue, green and red of each of the
  256 entries that `VBE_setPalette` last got, which hold 6-bit values (the comment at
  `Engine/src/display.c:540`). For a frame and a palette of zeros the lines are `7dc291ab` and
  `f5a0f415` (`tests/unit/test_plat_frame.c`). The drafting agent did not run the port.
- The tics of the 27 and 68 frames of the evidence (1c) are not kept: 1c names DEMO1 tics 1800
  and 2600 and says "one every 40 tics" for the 68. The list below has the same counts and its
  own tics.

**What the original does.**

- The frame loop is `playback()`. `RECON: GAME.C:8706` runs `domovethings()` while
  `totalclock >= lockclock+TICSPERFRAME`; `GAME.C:8731` takes the interpolation from
  `totalclock-lockclock`; `GAME.C:8789` calls `nextpage()`; `GAME.C:9352`, at the end of
  `domovethings()`, adds `TICSPERFRAME` to `lockclock`. No preprocessor block of another game
  holds these lines (the only block between 8600 and 9400 is `VOLUMEONE` at 8784, which holds
  the beta-version sprite). With `totalclock` set to `lockclock+TICSPERFRAME` at the entry of
  tic N and the timer masked, `domovethings()` leaves the two equal: interpolation 0, and no
  later tic is due.
- `EXE 1.5 0x239f6` is the call to `nextpage()` in `playback()` and `0x239fb`, 5 bytes on, is
  where it returns (`1.5.json`: `preflip` and `flipped`). The drafting agent saw `0xe8` (call) at
  the first, and the distance 5, in the guest of three runs at tic 20 (DEMO1, DEMO2, DEMO3).
- `RECON: GAME.C:3183`: while `totalclock < lastvisinc` the player's `visibility` moves a quarter
  of the way to its constant, otherwise it is set to it. The simulation sets
  `lastvisinc = totalclock+32` where a weapon flashes (`PLAYER.C:5182` and the lines like it
  in `processinput`).
  A frame depends on the frames before it, so the capture sets `lastvisinc` to 0. Evidence 1c
  says the first redraw settles `visibility` and that the second is the one to take.
- Drawing calls the C library `rand()` (`RECON: PLAYER.C:1933`, the chaingun's jitter). Its state
  is at `EXE 1.5 0xe25a4` (`1.5.json`: `rand`). The capture sets it to 1 before the redraw it
  takes (evidence 1c, cause 6).
- The palette the screen shows is the VGA DAC and nothing else: the game fades through a local
  array (`RECON: MENUES.C:3164-3182`, `palto`) that it gives to `setbrightness` and on to
  `VBE_setPalette`, and it keeps no copy. A frame taken in a fade has its colours only there.

**The change.** Line counts are the spike's.

1. `tools/oracle/frames.py`, new, 144 lines, SPDX `GPL-2.0-or-later`, standard library only.
   Its docstring is the description of the capture. It names the two files and their form and
   lists five steps: 1 "mask the timer interrupt at the interrupt controller and set totalclock
   to lockclock + 4: the tic that is about to run leaves the clock on a boundary, interpolation
   0, and no later tic is due however slow the emulator is (RECON: GAME.C:8706, 8731, 9352)";
   2 "lastvisinc = 0: no muzzle-flash fade left by earlier frames"; 3 "run domovethings() and
   the first redraw to the return of nextpage()"; 4 "state of the C library rand() = 1, then the
   second redraw to the call of nextpage() and its return; the first redraw settled
   `visibility`"; 5 "read the 64000 bytes at 0xa0000 and the DAC; unmask the interrupt". It
   then says that steps 1, 2 and 4 write guest memory (the clock, `lastvisinc`, the state of
   `rand()`), and ends with the sentence given under "Seen by its first review": where
   `domovethings()` reads the clock and `rand()`, and that no column of the trace shows
   either, which `regen.py` checks. The code: `Refused`; `read_list(path, names)` gives
   `{NAME: [TIC, ...]}` and refuses a line without two fields, a NAME the corpus lacks, a TIC
   that is not decimal digits and a TIC not above the one before it for its NAME;
   `line_of(tic, indexes, dac)` turns red, green, blue into blue, green, red and gives
   `TIC INDEXES PALETTE` with `zlib.crc32`; `Capture` has `hold(tic)` (steps 1 and 2),
   `redraw(tic)`, `vga()` (32 reads of 2048 bytes by the stub's `m` packet from `0xa0000`),
   `dac()` (`o /b 0x3c7 0`, then 768 times `i /b 0x3c9`) and `frame(tic)` (steps 3 to 5).
2. `tools/oracle/dostrace.py`, 44 lines changed: `--frames TIC,TIC,...` and `--frames-out
   FILE` go together; both are refused with `--version 1.3d` (no frame of it is in any list) and
   a tic not below `--tics` is refused; `trace_run` calls `Capture.hold(tic)` before the step
   over the entry of `domovethings()` and appends `Capture.frame(tic)` after it; the lines are
   written to FILE when the run has ended, so a run that dies leaves none. The docstring says
   so, and its sentence that those addresses "serve the frame capture of
   tools/tracespike/dostrace.py only" names `tools/oracle/frames.py` as well.
   `tools/tracespike/` is not touched.
3. `tools/oracle/regen.py`, 86 lines: `--frames` keeps the corpus lines that have frames in
   `tests/frames.txt` and starts them with `--frames TICS --frames-out`; it writes
   `tests/frames/NAME.txt` or, with `--check`, compares with it. It prints
   `NAME: frames identical: N`, or `NAME: frames: first difference at frame F, tic T: WHAT` (WHAT
   is `tic`, `indexes`, `palette`, joined by "and"), or `NAME: frames: equal for N frames, then
   lengths differ: A vs B`, or `NAME: no committed frames`; all but the first give status 1. A bad
   `tests/frames.txt` gives exit 2 and one line `regen.sh: tests/frames.txt:LINE: REASON`
   before any run. With `--frames` no trace is written, in either mode: the trace of each run
   is compared with the committed one, and a run whose trace differs gives the line of the
   trace's first divergence and `NAME: frames not taken: the trace differs`, status 1, and no
   file of frames. The spike wrote the trace in the writing mode ("Decided by the
   coordinator"). Its docstring gets the new usage.
4. `tools/oracle/regen_test.sh`, 79 lines: the tree it builds gets `frames.py`; the stand-in
   `dostrace.py` writes `TIC 0000000T 000000T3` for each tic of `--frames`; a case `frames`
   checks, with no emulator: which runs start and with which options, the files written, the
   lines of `--check`, a checksum changed, a line missing, four refused lists, a run whose
   trace differs in each mode (no frames file, the trace file untouched), and a run without
   `--frames` getting none of the options.
5. `tools/oracle/test_frames.py`, new, 92 lines, 9 tests: the list and its refusals; `line_of`
   (the `7dc291ab f5a0f415` of zeros, the blue-green-red order, one changed byte changing one
   checksum); the options `dostrace.py` refuses before it starts an emulator. `CMakeLists.txt`:
   a test `oracle_tools`, label `unit`, running
   `python3 -m unittest discover -s tools/oracle -p test_*.py`.
6. `tests/frames.txt`: two comment lines, `# NAME TIC: one frame of the DOS EXE,
   tests/frames/NAME.txt (tools/oracle/regen.sh --frames).` and `# TIC is the number of the
   trace line at whose domovethings() entry the frame is taken.`, then 94 lines `NAME TIC`:
   `1.5/demo1` at tics 20 + 40k for k = 0 to 67 and at 200, 600, 1000, 1400, 1800, 2000, 2600
   and 2680 (76 lines); `1.5/demo2` at 200, 600, 1000, 1400, 1800, 2200, 2600, 3000, 3400 and
   3800 (10); `1.5/demo3` at 200, 600, 1000, 1400, 1800, 2200, 2600 and 3000 (8). Every tic is
   below the corpus's 2706, 3936 and 3237. Tic 2200 of `1.5/demo1` was in the list and left it
   ("Settled after the author's report").
7. `tests/frames/1.5/demo1.txt`, `demo2.txt`, `demo3.txt`: 76, 10 and 8 lines, written by
   `sh tools/oracle/regen.sh --frames`. Checksums are not game data.
8. A third field (keys) is refused by the list. What a frame with keys is called is for M5-13 and
   M5-17. Nothing in `.github/` or `tools/ci-runner/` changes ("Not here").

**What M5-02 can rely on afterwards.** A line `TIC INDEXES PALETTE` in `tests/frames/NAME.txt`,
each 8 lowercase hex digits, the form `plat_frame.c` writes. TIC is the trace line number,
counted from 0, at whose entry the frame was taken: the frame shows the state after that tic's
`domovethings()`. The port counts the other way, tics begun from 1 (`Game/src/trace.c:430`,
`plat_frame_tic(tic)` after `tic++`), so its line for the same picture says TIC + 1; M5-02
writes TIC as this file does or maps (open question below). The 94 frames are drawn with the
clock on a boundary, `lastvisinc` 0, the second redraw, and the state of `rand()` 1 before it:
the port's side must do the same for the lines to be equal.

**Measured by the drafting agent**, 2026-12-13, QEMU TCG, other agents running, `nice -n 19`:

- Where the frame is. After the return of `nextpage()`, the 64000 bytes read at `0xa0000` with
  the stub's `m` command equal what QEMU's `pmemsave` writes, in 9 captures: DEMO1 tics 20 and
  300 (one run) and tic 20 of DEMO1, DEMO2 and DEMO3 (three runs) of 1.5, and tics 100, 800,
  1500 and 2100 of 1.4's DEMO2. Each of the 64000 pixels of QEMU's screen dump (640x400, the
  pixel at 2x, 2y) has the colour of the DAC entry of its index, 6 bits each: 0 pixels differ in
  each of the 9. The frames used 103 to 173 of the 256 entries. In the two captures checked for
  it (tic 20 of DEMO1 and DEMO2) the same 64000 bytes are in guest RAM once, at physical
  `0x18c8038`, the buffer the engine draws into (evidence 1c). So the page shown equals the
  buffer, and the palette checksum covers all 256 entries, as the port's does.
- A capture costs 0.03 to 0.24 s (stop at `flipped`, second redraw, VGA read, DAC read).
  `regen.sh --frames` on the three lines (9879 tics, 95 frames): 222 s, with the drafting
  agent's other commands running beside it. `regen.sh --check --frames`: 203 s alone, 195 s beside
  a plain DEMO2 run, and 216 s in each of two runs of the acceptance command with the build
  already made. `regen_test` takes 37 to 38 s in that command and took 61 s on `7caad98`.
- The same 95 lines in each of 5 runs of all three demos: the writing run, `--check --frames`
  alone, beside a plain DEMO2 run, and the acceptance command twice. DEMO2's 10 lines again in a
  run with 8 busy loops running beside it.
- Traces with capture against traces without. `identical: 2706 tics`, `3936` and `3237` in
  each of the 4 checking runs. A DEMO2 run with 1 frame, one with 10 frames under load, and two
  runs to tic 1300 with 3 frames and 1 frame, equal the committed trace (the last two for 1300
  lines). Three DEMO2 runs without capture equal it too. One run differed: the writing run, the
  first. Its DEMO2 trace gave `first divergence at tic 1152: spr differ`, `spr` alone, to the end
  (tests/traces/1.5/demo2.trace was rewritten and restored by `git checkout`). Its frame lines
  equal those of the later runs. It was not seen again in 11 later runs of DEMO2, 8 with capture
  (two of them to tic 1300) and 3 without, and the drafting agent had other commands running
  beside the first. The cause is not found.
  The author who sees it first learns whether a run without capture shows it too.
- 1.4: M5-16. 1.3D: with the refusal taken out in a copy of the tool, two runs of DEMO1 with
  frames at tics 100 and 120 gave equal lines and a trace equal to the committed one for 130
  tics. Nothing else of 1.3D was measured.

**By the coordinator**, 2026-12-20, QEMU TCG, with the game files, authors and a drafting agent
running beside:

- On `9d8050d`: `ctest --test-dir build -R "^oracle_tools$" --no-tests=error` exits 8, `No tests
  were found!!!`: the command fails at its third part.
- The spike put on `a260d3c` (its patch applies; `9d8050d` differs from that commit in
  `docs/` alone): the build; `oracle_tools` 1 of 1 in 1 second; `regen_test` 1 of 1 in 67
  seconds; `sh tools/oracle/regen.sh --check --frames` exit 0 in 207 seconds, printing
  `1.5/demo1: identical: 2706 tics`, `1.5/demo1: frames identical: 77`, `1.5/demo2: identical:
  3936 tics`, `1.5/demo2: frames identical: 10`, `1.5/demo3: identical: 3237 tics` and
  `1.5/demo3: frames identical: 8`. Nothing left in `TMPDIR`, `git status` clean.
- `style.py --check 9d8050d` exit 0, `licences.py` exit 0 (364 files), `ctest -L unit -j8` 35
  of 35.
- The rule of item 3 for a run whose trace differs is not in the spike: nobody has run it.
- `RECON: GAME.C:8706`, `8731`, `8789`, `9352` and `3183`, `PLAYER.C:2904`,
  `MENUES.C:3164-3182` and the six addresses of `1.5.json` and of `1.4.json`: read, each is
  what this text says. The coordinator had passed `PLAYER.C:1343` and `1694` too, reading
  the lines and not the blocks they lie in: the first review found both.

**Tested by the acceptance command**, each thing singly, with the change that breaks it (made
by the drafting agent on the spike, each seen to fail the command, each undone):

- The list and `line_of`, by `oracle_tools`: `len(fields) != 3` in `read_list` (2 errors);
  `<` for `<=` in the order check (`test_refused`); the blue-green-red reordering taken out
  (`test_checksums`); the palette checksum taken over the indexes (3 tests); `>` for `>=` in the
  check of a tic against `--tics` (`test_tic_too_late`).
- `--frames` of `regen.py`, by the case `frames` of `regen_test`: the comparison of frames taken
  out of the check (the stdout lacks the frames lines, three wrong exit statuses); the filter on
  lines that have frames taken out (a run for the line without frames, with options). The
  rule for a run whose trace differs is the author's to break, once each way: its frames
  written all the same; its trace written in the writing mode.
- The lines of the list: one checksum of `tests/frames/1.5/demo3.txt` changed, `1.5/demo3: frames:
  first difference at frame 2, tic 1000: indexes`, exit 1, 180 s; the tic 1400 of `1.5/demo3` in
  `tests/frames.txt` changed to 1401, `1.5/demo3: frames: first difference at frame 3, tic 1401:
  tic and indexes`, exit 1, 147 s.
- The steps of the capture, each left alone out in a wrapper that made one write skipped, on the
  77 and 10 frames of DEMO1 and DEMO2: the clock not held (the write of `totalclock` skipped and
  the timer unmasked at once): 77 of 77 and 10 of 10 differ, and the trace of the run is not the
  committed one either (first divergence at tics 61 and 201: the redraws let tics run that the
  tool does not stop at). The first redraw taken in place of the second: 20 of 77 DEMO1 frames
  differ, in indexes only. `lastvisinc` left alone: 14 of 77 DEMO1 frames differ, in indexes
  only; with the two cloud writes left out too, 14 of 77 and 1 of 10 DEMO2 frames. In the last
  three the traces were identical.

**Not tested by it:**

- The state of `rand()`. Left out, no frame of the 87 changes: no listed frame of the three
  1.5 demos draws with it. The step stays in because evidence 1c found it needed and M5-16's
  DEMO2 tic 2100 shows it (the 1.4 frame differs without it); M5-01's command does not.
- The cloud steps (cloud clock and cloud panning to 0 of the harness) are left out of the tool.
  The three maps have no sector with the cloud ceiling at tic 20 (0 of 253, 668 and 385
  sectors), and with the panning writes skipped no frame of DEMO1 changed. A list that gets a
  map with clouds adds both steps in its own pull request, with the frame that needs them.
- A frame in a fade. The DAC is read, so it should hold; the 95 lines have 18 distinct palette
  checksums, 55 of the lines one and 21 another, and the drafting agent did not find which are
  fades or tints.
- That the port writes the same bytes: not run. That `Engine/src/display.c` holds 6-bit values
  rests on its comment at line 540.
- A slower machine: all measured here. The hold of the clock does not depend on speed
  (the break shows it matters), the time limits of `regen.py` do.

**Not here:** the 1.4 frames (M5-16); the screen with no demo, menus and frames with keys
(M5-17, M5-13); 1.3D; the port's side and its `rand()` (M5-02);
`.github/workflows/oracle.yml`, which an issue of M1 must give a step after `regen.sh --check`:
`sh tools/oracle/regen.sh --check --frames`, three runs of about 200 s that need nothing new in
the runner image (`tools/ci-runner/` is the coordinator's).

**Decided by the coordinator.**

- TIC of a results line is the number of the trace line, from 0, as `tests/frames.txt`,
  `tests/corpus.txt` and `port.py` count tics. The port's `plat_frame` counts tics begun, one
  more; M5-02 writes or maps.
- These lists stand for the 27 and 68 frames of evidence 1c, whose tics were never kept.
  M5-02's "13 of the first 27 equal" names frames this list does not have and is measured
  again when M5-02 is brought to standard.
- A capturing run never writes a trace. In the drafting agent's first writing run the trace
  of `1.5/demo2` differed from the committed one and the tool wrote it over the committed
  file. A frame is only as good as the run it was taken in: where the trace differs, no
  frame of that run is kept and the command fails.
- The cloud steps of the old harness stay out, and the state of `rand()` stays in, for the
  reasons under "Not tested by it".
- The one run that differed is not explained, and this issue does not wait for it:
  it was the first capturing run of `1.5/demo2`. It was not seen again in the drafting
  agent's 11 later runs of that demo (8 with capture, two of those to tic 1300, and 3
  without), nor in 13 of the coordinator's with capture on 2026-12-20: twelve of the spike's
  `dostrace.py --frames` with the ten tics of the list, three at once in four rounds, 190 to
  196 seconds each, and the run of `regen.sh --check --frames` under "By the coordinator";
  authors and a drafting agent were building beside. Each gave the committed trace, 3936
  tics, and the same ten lines. With the rule above such a run fails the command and writes
  nothing. Who sees it again keeps that run's trace (`dostrace.py --out`) and says whether a
  run without capture shows it too.

**Settled after the author's report, before its pull request.** The list had 95 lines, 77 of
`1.5/demo1`, tic 2200 among them; the counts 95, 77 and 87 in the measured paragraphs above
are of that list. The author's writing run gave `2200 f83a3b2c` for that frame and its later
runs `2200 b689a111`. Measured by the author, 2026-12-20, each run of DEMO1 to tic 2200
with its trace equal to the committed one, at most two emulators of its own at once:

- The two pictures differ on row 159, columns 48 to 55, and nowhere else. With the sprites
  hidden one at a time, sprite 170 alone changes those pixels: a floor sprite, tile 1226,
  56 by 64, 3584 bytes.
- The EXE draws it with one texel read at byte 3584 + 45 from the start of the tile's data:
  past its end, in what the engine's cache placed after the tile. In the 9 runs that logged
  it the byte was 255 and the frame `b689a111`; the tile lay at different addresses, with
  one of two tiles after it. In 5 more the byte is taken to be 255: the checksum of the 512
  bytes after the tile is that of a logged run. In one run a third tile lay after it; its
  byte was not logged and its frame was `b689a111`.
- That byte set to each value from 0 to 255, the frame drawn again with the state of
  `rand()` held: 255 alone gives `b689a111`, nine values give `f83a3b2c`, the others 34
  further checksums. Of the eight columns after the tile, filled one at a time, the first
  alone changes a pixel, and in it byte 45 alone; the 1024 bytes before the tile, filled,
  change none.
- No clock and no count of frames decides it. In every run `visibility` was 32 and
  `lastvisinc` 8836 after both redraws and the state of `rand()` 1 before them; the map has
  no cloud ceiling. With no frame drawn between tics 2199 and 2200, 4 of 17 runs gave
  `f83a3b2c`; with tics 2198 to 2200 run back to back, 1 of 14; with several frames drawn,
  none of 2. Two runs with the same last picture before the tic gave the two results. The
  counts are the coordinator's, from the lines the author's probe wrote for each run; a run
  whose screen buffer was filled and one whose trace differed are left out.
- The other 94 lines: each equals its line of the writing run with no frame drawn between
  the tic before and the capture, and with three drawn (DEMO1's 76, DEMO2's 10, DEMO3's 8).
- Its reading of the source, not followed instruction by instruction: the tile is loaded at
  `KEN: ENGINE.C:3793`; a width that is no power of two is scaled to the next one
  (`3800-3806`); the span is drawn by `mhline` or `thline` (`4207`, `4210`; `KEN:
  A.ASM:1243`, `1365`), whose rounding at the edge reaches column 56 of 56.

This is cause 5 of evidence 1c (DEMO3 tic 2000, tile 672), which M5-07 owns, with one thing
new: two runs of the EXE itself give two pictures. Decided by the coordinator:

- Tic 2200 of `1.5/demo1` leaves the list: 94 lines. A frame the EXE does not repeat is no
  reference. It comes back in M5-07 with the pixels that depend on the read.
- The capture keeps its five steps. A step that wrote the byte would write into the data
  of the tile that lies after, which the frame may draw as well.
- The author takes the line out of `tests/frames.txt`, writes `tests/frames/1.5/demo1.txt`
  again with `regen.sh --frames`, shows that its 76 lines are the lines it had, and runs
  the acceptance command on that state. The probe it measured with is not committed.
- Not tested, and not asked here: that none of the 94 frames reads past a tile under
  another layout of the cache. Drawing more or fewer frames changed none of them, and the
  layout is not a matter of that alone. Whoever sees `regen.sh --check --frames` give
  another checksum for a listed frame in a run whose trace is identical keeps the line and
  reports it; such a frame leaves the list only with its pixels and its tile shown, as
  here.
- Not decided: which byte the runs that gave `f83a3b2c` held. No run that logged the byte
  gave that checksum: the link rests on the 256 values written, not on a run left alone.

**Seen by its first review** (pull request 223, rejected on row 13, one sentence),
2026-12-20, on the head `ebe9b3f`:

- The command: exit 8 on `base` at its third part; exit 0 twice on the head, the eight
  result lines the same. The fourteen breaks fail as the list says; "the clock not held" is
  one break of two lines, as the list words it. The three files written again by
  `regen.sh --frames`, one demo at a time, have the committed bytes.
- The sentence of the docstring of `tools/oracle/frames.py` that this text gave: "domovethings()
  reads the clock (RECON: PLAYER.C:1343, 2904, 6386, 6581) and, in the bots' input, the C
  library rand()". Read again by the coordinator, each line with its block and its callers:
  - `PLAYER.C:1343` is in `DoFire`, under `#ifdef WW2` (1303): not compiled for 1.5
    (`RECON: MAKEFILE:50-58`).
  - `PLAYER.C:6386` and `6581` are in `computergetinput` (6244), the bots' input, as its
    three `rand()` (6350, 6354, 6534). Its one call is `GAME.C:759`, in `faketimerhandler`,
    which `domovethings()` does not call.
  - `PLAYER.C:2904`, `if(totalclock > 1024)`, and `2908`, `if(rand()&1)` under `#ifndef WW2`,
    are in `doincrements` (2735). `processinput` (2959) calls it at 4283, and
    `domovethings()` calls `processinput` at `GAME.C:9447`. None of the four lies in a
    block the 1.5 build leaves out.
- The same slip stood twice in "What the original does": `PLAYER.C:1343` for the weapon
  flash is `PLAYER.C:5182` (in `processinput`, in the branch of the builds without `WW2`
  and `WW2WEAPON`), and `PLAYER.C:1694` for the chaingun is `1933` (1694 is the shotgun
  of `WW2WEPDISPLAY`). Both are corrected above.

The last two sentences of the docstring of `tools/oracle/frames.py`, word for word, their
lines broken as the file needs:

"Steps 1, 2 and 4 write guest memory: the clock, `lastvisinc`, the state of `rand()`.
domovethings() reads the clock (RECON: PLAYER.C:2904) and the C library rand() (RECON:
PLAYER.C:2908), both in doincrements(), which it reaches through processinput() (RECON:
GAME.C:9447, PLAYER.C:4283); no column of the trace shows either, so the trace of a run
that takes frames is compared with the committed one, which tools/oracle/regen.py checks."

The answer changes those sentences and nothing else, in that file alone.

Notes of that review, and what becomes of each:

- `tools/oracle/regen_test.sh`: four lines of the older cases `replay` and `own` gained
  `2>/dev/null` after `cat "$tmp"/up/*`. No assertion changes. They stay; the pull
  request's text says so and why.
- "Settled" asked the author to show that the 76 lines of `1.5/demo1` are the lines the
  file had. No commit holds the 77-line file, so no review can hold a run against it. The
  ask is dropped: the review's writing run gave the committed bytes, which shows more.
- The text's "written with `regen.sh --frames`, one line per run" does not parse: the
  author words it again.
- The 94 lines hold 17 distinct palette checksums; the 18 of the measured parts is of the
  95-line list.
- The head comment of `tools/oracle/regen.sh` gives two usages and does not name
  `--frames`. This change may not touch the file: M5-16 has the note.
- `dostrace.py` refuses a `--frames` that is no list of tics, and `regen.py` has `NAME:
  frames written: N`, `regen.sh: cannot read tests/frames.txt` and a refusal of a prefix
  with no listed frame, exit 2: beyond this text, each as its docstring says. They stay.

**Seen by its second review** (pull request 223, accepted and merged as `3872567`),
2026-12-20: nothing against the change. The two sentences are the issue's word for word,
and each clause holds against the source, its preprocessor blocks, its callers and the 1.5
EXE: `domovethings()` 0x24d10 calls the routine at 0x4fa60 once, at 0x2530d; that routine
calls 0x4f4a0 at 0x50667 and at 0x52311; the routine at 0x4f4a0 compares `totalclock`
with 1024 at 0x4f914 and calls `rand()` 0xaa3ef once, at 0x4f934.

- One sentence of this text was short: `processinput` calls `doincrements` at `RECON:
  PLAYER.C:4283` and at 3324 too, both compiled for 1.5. The docstring cites 4283, which
  is one of the two.
- The review's first verdict gave `domovethings()` of EXE 1.5 as 0x24d10 to 0x2514f; it
  ends at its last `ret`, 0x2538f. The reason of that verdict did not rest on it.
- The command by the coordinator on `master` at `3872567`: exit 0 in 246 seconds, the
  eight result lines, nothing left in `TMPDIR`, `git status` clean, no emulator left.

## M5-02 Frame test on the port against the EXE's frame lines

- Kind: non-simulation
- Depends: M5-01, M2-04
- Traces: unchanged: no committed trace changes, and the traces of the three 1.5 demos stay identical with the new variable set (the tests `exeframe_1.5/demoN` fail unless they are); `tests/frame-status.txt` is new
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -R "^plat_frame_(held|off)$" --no-tests=error --output-on-failure && ctest --test-dir build -R "^(frame_status|frame_tools)$" --no-tests=error --output-on-failure && ctest --test-dir build -L "^exeframe$" --no-tests=error --output-on-failure && ctest --test-dir build -L "retail|replay|own|unit" -j8 --no-tests=error --output-on-failure && ctest --test-dir build -L "^selfframes$" --no-tests=error --output-on-failure && python3 -B tools/trace/status.py --check && python3 -B tools/frame/status.py --check && git diff --quiet origin/master -- tests/selfframes tools/frame/selfframes.py'`
- Runs on: data

Goal: the port writes, for each of the 94 frames of `tests/frames.txt` (the three 1.5 demos), the
line `TIC INDEXES PALETTE` under the conditions the EXE's line of `tests/frames/NAME.txt` was
taken, and `tests/frame-status.txt` says for each frame whether the port equals the EXE's line or
which checksum differs. The port keeps its other way of writing frame lines, the one the self
frames use (`tests/selfframes/`, label `selfframes`), as it is. The EXE's `rand()` is M5-18,
which comes after this issue and changes no listed frame. This text replaces the paragraph
written before anything was measured.

This issue is for the author who has read AGENTS.md and this text and nothing else. Measured by
a drafting agent on 2026-12-20 on `50294ad` (pull request 237, M3-27, merged; it follows 232,
M3-21) and on two local commits on it, never pushed: the commit of this issue (`62d4050`) and,
on top of it, the commit of M5-18 (`89d8782`). The first round of the spike was on `2c7118b` and
the second on `f6ade41` (commits `7cabe5c` and `152928f`); what is said below of them is marked
with its commit. GCC 16.2.1, Clang 23.1.7, MinGW-w64 GCC 16.2.0 under Wine 11.23, the game files,
one emulator at a time. No byte of a game file is in this text: a value named here is a count, a
tic, an address or a status.

**What the tree has**, at `50294ad`.

- `Platform/src/plat_frame.c` writes `TIC INDEXES PALETTE` to `$DN3D_FRAME` at every call of
  `plat_frame_show`, which `Engine/src/display.c:658` makes at each `nextpage`; TIC is the last
  value `plat_frame_tic` was given, the count of tics begun, which `Game/src/trace.c:419` sets
  after `tic++`. The line of trace tic T says T + 1. Nothing holds the clock: the playback loop
  runs several tics for one picture (`display.c:976`, `totalclock += plat_clock_sample()`), and
  `lastvisinc` is not set. The files `tests/selfframes/1.5/demoN.txt` (901, 1311 and 1078
  lines, first tics 3, 6, 9, 12) are what that writes; `tools/frame/selfframes.py` compares with
  them; the tests `frames_NAME` (label `selfframes`) run it, in a host build only (`CMakeLists.txt`,
  inside `if(NOT CMAKE_CROSSCOMPILING)`).
- The listed tics are 20, 60, 100, 140, 200, ... (`tests/frames.txt`). The port's pictures fall
  at tics begun 3, 6, 9, ...: after the trace tics 2, 5, 8, ... For 34 of the 94 listed tics, T + 1
  is a multiple of 3 and the port writes a line with that number; for the other 60 it writes
  none, so no listed line can be held against the port's today. (Measured by the drafting agent
  on `2c7118b` with a line written to a file at each draw of `1.5/demo1`: 902 draws, `lockclock`
  12 higher at each, `totalclock - lockclock` 0 at the draw.)
- The configuration the port is played with is `tools/oracle/duke3d.cfg`, or for an own line that
  has one `tests/demos/NAME.cfg` (M3-27: `mkdemo.config_path`, which `main` of
  `tools/trace/port.py` passes to `run_port` as `config`; only `own/holster` has one, and none of
  the 94 frames is of an own line). `run_port` copies it into the directory of the run. The
  oracle's file names neither `ScreenGamma` nor `Crosshairs`, so the
  port keeps the defaults of `CONFIG_SetDefaults` (`Game/src/config.c:239` and `248`):
  `ud.brightness = 16` and `ud.crosshair = 1`. The EXE's are 0 and 0 (`RECON: CONFIG.C:290` for
  the crosshair; the function, `RECON: CONFIG.C:274-293`, does not set the brightness, and the
  EXE's palettes equal the port's when the port has `ScreenGamma = 0`). First round, `2c7118b`:
  with the file as it stood no frame of the 94 was equal and every PALETTE differed; with
  `ScreenGamma = 0` 8 were; with `Crosshairs = 0` as well, 33.

**What the original does** (what the line of `tests/frames/NAME.txt` was taken under:
`tools/oracle/frames.py`, steps 1 to 5 of its docstring).

- The timer interrupt is masked and `totalclock` is `lockclock + 4`: the tic about to run leaves
  the clock on a boundary, interpolation 0, and no later tic is due (`RECON: GAME.C:8706`,
  `8731`, `9352`).
- `lastvisinc` is 0, so `visibility` is set at once to `ud.const_visibility` at the first
  redraw (`RECON: GAME.C:3183-3188`).
- `domovethings()` and the first redraw run; the state of the C library's `rand()` is 1 (EXE 1.5
  0xe25a4: M5-18); the second redraw runs; then the 64000 bytes at 0xa0000 and the DAC are read.
  INDEXES is the CRC32 of the 200 rows of 320 indexes, PALETTE the CRC32 of the 768 bytes blue,
  green, red of the DAC. TIC is the number of the trace line, from 0, at whose entry the frame
  was taken.
- The configuration is the EXE's own defaults plus `tools/oracle/duke3d.cfg` (the line's own file
  for an own line): brightness 0 and no crosshair, as above.

**The change**, one commit (`62d4050`), 14 files, 869 lines added and 14 removed
(`git diff --stat 50294ad 62d4050`). In the order of the commit:

1. `Platform/src/plat_frame.h` and `plat_frame.c`. The port has two ways to write a line. Without
   `DN3D_FRAME_TICS` nothing changes: `plat_frame_tic` and `plat_frame_show` are as they were.
   With `DN3D_FRAME` and `DN3D_FRAME_TICS=TIC,TIC,...` (decimal digits, each above the one
   before, at most 256; anything else: `frame: DN3D_FRAME_TICS: not a list of tics: REST` on
   stderr and exit 1) two functions are new: `b32 plat_frame_hold(i32 tic)`, called with the
   number of the trace line about to run, returns 1 for the next tic of the list and starts a hold;
   `b32 plat_frame_holding(void)`. `plat_frame_show` writes nothing outside a hold and nothing at
   the first redraw of a held tic; at the second it appends `TIC INDEXES PALETTE` with the held
   TIC and ends the hold. The comments the change adds, word for word, one line to a row (a
   double backtick opens and closes a span that holds single ones):

   | File | Line of the comment, word for word |
   |---|---|
   | `plat_frame.c` | ``// A held tic shows two redraws: the first settles `visibility` (RECON: GAME.C:3183), the second`` |
   | `plat_frame.c` | `// is the frame.` |
   | `plat_frame.c` | `// The tics of DN3D_FRAME_TICS, in order, read at the first call; wanted_next is the first not` |
   | `plat_frame.c` | `// held yet. wanted_count is -1 until then, 0 when DN3D_FRAME or DN3D_FRAME_TICS is not set.` |
   | `plat_frame.c` | ``// DN3D_FRAME_TICS is `TIC,TIC,...`, decimal digits, each above the one before it. Without`` |
   | `plat_frame.c` | `// DN3D_FRAME, or without DN3D_FRAME_TICS, no tic is wanted.` |
   | `plat_frame.c`, in `plat_frame_show` | `// With DN3D_FRAME_TICS only the second redraw of a held tic is a frame; the first only` |
   | `plat_frame.c`, in `plat_frame_show` | `// passes.` |
   | `plat_frame.h`, first line, changed | `// Checksums of the frames the port shows, for tools/frame/selfframes.py and tools/frame/port.py.` |
   | `plat_frame.h`, before `plat_frame_hold` | `// tic is the number of the trace line, from 0, of the tic about to run. Returns 1 when it is in` |
   | `plat_frame.h` | `// the list DN3D_FRAME_TICS=TIC,TIC,... (which needs DN3D_FRAME): the clock is then held until its` |
   | `plat_frame.h` | `// frame is written. Returns 0 for any other tic, and for every tic without the two variables,` |
   | `plat_frame.h` | `// where plat_frame_show is as it was.` |
   | `plat_frame.h`, before `plat_frame_holding` | `// 1 from a tic that plat_frame_hold took until its frame is written.` |
   | `plat_frame.h`, end of the comment of `plat_frame_show` | `// With DN3D_FRAME_TICS it writes a line for a held tic only, at its second redraw, with the` |
   | `plat_frame.h` | `// number plat_frame_hold took: the first redraw writes nothing.` |

2. `Platform/src/plat_clock.c`: `plat_clock_sample()` returns 0 first thing while
   `plat_frame_holding()` (includes `plat_frame.h`), with the comment `// A frame is held: no
   tic is due until it is written.` So no tic runs between the two redraws, in the port's untimed
   playback (`DN3D_UNTIMED=1`) as in a timed one.
3. `Game/src/trace.c`, `trace_tic` (entry of `domovethings()`): after `plat_frame_tic(tic);`,
   `if (plat_frame_hold(this_tic)) { totalclock = lockclock + TICSPERFRAME; lastvisinc = 0; }`
   with the comment `// A frame is wanted at the entry of this tic: the clock on a tic boundary
   and no muzzle-flash` / `// fade left by earlier frames, as steps 1 and 2 of
   tools/oracle/frames.py have them.` and, before the first enum, `extern i32 lastvisinc;`
   (defined in `Game/src/player.c:1211`). `tests/unit/test_trace.c` gets
   `volatile i32 totalclock;`, `i32 lockclock, lastvisinc;` and `i32 g_iTicksPerFrame = 26,
   g_iTickRate = 120;` so that it links.
4. `tools/trace/port.py`: `frame_config(config)`, its docstring word for word: `config with the
   keys that give the EXE's defaults for a frame: ScreenGamma = 0 under` / `[Screen Setup] and
   Crosshairs = 0 under a [Misc] added at the end.` and, after a blank line, `The port's defaults
   are brightness 16 and a crosshair; the EXE's are brightness 0 (not set` / `by RECON:
   CONFIG.C:274-292; its palettes equal the port's with ScreenGamma = 0) and no` / `crosshair
   (RECON: CONFIG.C:290). The oracle's file has neither key, and the port's defaults` / `are not the
   source's yet.` `run_port(exe, install, demo, replay_map, made, config, tics, tmp)` (the `config`
   of M3-27) copies the file it is given as before, through `frame_config` when `DN3D_FRAME_TICS`
   is in the environment: the keys are added to whichever file that is, the oracle's or the own
   line's. The module docstring gets a paragraph after the first: `With DN3D_FRAME_TICS in the
   environment, the copy of the configuration file, whichever it is, has` / `the keys ScreenGamma
   = 0 and Crosshairs = 0 added (frame_config): the EXE's defaults for a frame,` / `which the
   port's are not yet (M6-05).` The oracle's file is not changed: it is the configuration of
   every corpus line and of the self frames, whose palettes are those of the port's defaults
   (measured on `62d4050` with `frame_config` applied to every run, which is the two keys in the
   file: `frames_1.5/demo1` fails at frame 0, tic 3, `indexes and palette`). The port's defaults
   are not the source's yet: M6-05 makes them so, takes `frame_config` out and writes the self
   frames again. `tools/trace/record.py` also takes
   `DN3D_FRAME_TICS` out of the environment of the port it records with (the line that takes out
   `DN3D_FRAME` and two others). `tools/trace/test_port.py` gets the class `FrameConfig`, test
   `test_keys`, comment `# The oracle's file plus two keys: the keys, and nothing else, are what
   a frame adds.`; and, in `Port`, the test `test_frame_keys`: a stand-in port that exits 1
   unless its `duke3d.cfg` is the own line's `tests/demos/t.cfg` (`[Screen Setup]` and
   `Messages = 0`) with the two keys added, run with `DN3D_FRAME_TICS=20`; `start` takes the
   variable out of the environment it passes on, and `frame_tics=` puts it back for this one.
5. `tools/frame/port.py NAME TIC [--exe PATH]`; its module docstring, word for word:

  """The port's frames of a demo of tests/frames.txt, held against the lines of the DOS EXE.

  Usage: port.py NAME TIC [--exe PATH]

  NAME TIC is a line of tests/frames.txt. Plays NAME once with tools/trace/port.py (--exe PATH
  passed on), with DN3D_FRAME set to a file in a temporary directory, removed on every way out, and
  DN3D_FRAME_TICS set to TIC. The port holds the clock at the entry of that tic of its trace and
  writes `TIC INDEXES PALETTE` for the second redraw (Platform/src/plat_frame.h). Compares that line
  with the line of TIC in tests/frames/NAME.txt: `NAME TIC: equal`, exit 0; or `NAME TIC: differs:
  WHAT`, WHAT being indexes, palette or both, exit 1. When tools/trace/port.py does not exit 0 its
  output is printed and its status is the exit status: a run whose trace differs from the
  committed one proves nothing about its frames. A run that wrote no line for TIC: `NAME TIC: no
  line from the port`, exit 1. A NAME TIC that tests/frames.txt does not list, or that
  tests/frames/NAME.txt has no line for: one line on stderr and exit 2.
  """

   It plays NAME once through `tools/trace/port.py`, with `DN3D_FRAME` a
   file in a temporary directory removed on every way out and `DN3D_FRAME_TICS=TIC`, then
   prints and exits: `NAME TIC: equal`, 0; `NAME TIC: differs: indexes`, `palette` or `both`, 1;
   `NAME TIC: no line from the port`, 1; the output and status of `tools/trace/port.py` when it
   does not exit 0 (a run whose trace differs from the committed one proves nothing about its
   frames), that status; exit 2 with one line on stderr for a NAME TIC `tests/frames.txt` does not
   list (`port.py: NAME TIC is not a line of tests/frames.txt`) or that `tests/frames/NAME.txt`
   has no line for (`port.py: tests/frames/NAME.txt has no line for tic TIC`). Functions
   `listed`, `exe_lines(name, tics)`, `play(name, tics, exe)` (docstring: `(status, stdout,
   stderr, {TIC: (INDEXES, PALETTE)}) of tools/trace/port.py playing name` / `with a frame held
   at each of tics. Only complete lines of the port's file count.`), `difference`, `main`.
6. `tools/frame/status.py`: `tests/frame-status.txt` and its modes. `status.py NAME [--exe PATH]`
   plays NAME once with all its frames held, prints `NAME: equal F of N frames` and exits 0 when
   each frame has in the file the status the play gave, else 1 and on stderr `status.py:
   tests/frame-status.txt has X for NAME TIC, the port gives Y` for the first that has another
   or none (a trace that differs, or a tic with no line from the port: its output or `status.py:
   no line from the port for NAME TIC`, and that status or 1); `--write [--exe PATH]` plays
   every NAME and writes the file once all were played; `--check` plays nothing (exit 0 when the
   file has exactly the lines of `tests/frames.txt`, in order, each `NAME TIC STATUS`, STATUS
   `equal`, `indexes`, `palette` or `both`; else 1 and the first wrong line); `--improved BASE`
   (see "How a later issue changes a line"); `--all-equal`. Exit 2 on a usage error. Its
   module docstring, word for word:

  """Where the port stands on each frame of tests/frames.txt: tests/frame-status.txt.

  Usage: status.py NAME [--exe PATH] | --write [--exe PATH] | --check | --improved BASE
         | --all-equal

  The file has one line for each line of tests/frames.txt, in its order: `NAME TIC STATUS`, STATUS
  being equal, or indexes, palette or both: which checksum of the frame differs from the line of
  tests/frames/NAME.txt.

  NAME: plays the demo once with the frames of NAME held (port.play of tools/frame/port.py, --exe
  passed on) and prints one line, `NAME: equal F of N frames`. Exit 0 when each frame has in the
  file the status the play gave; else 1 and, on stderr, the first frame that has another or none:
  `status.py: tests/frame-status.txt has X for NAME TIC, the port gives Y`. When tools/trace/port.py
  does not exit 0 its output is printed and its status is the exit status; so does a tic of
  NAME to which the port wrote no line, with a line on stderr.
  --write: plays every NAME of tests/frames.txt one after the other and writes the file once all
  were played; before that the file is not touched.
  --check: plays nothing. Exit 0 when the file has exactly the lines of tests/frames.txt, in its
  order, each with one of the four statuses; else 1 and the first wrong line on stderr.
  --improved BASE: plays nothing. Exit 0 when --check holds, no frame is worse than in
  `git show BASE:tests/frame-status.txt` and one is better: worse is equal that became another
  status, or a line of BASE gone; better is a status that became equal. Exit 2 when git gives no
  such file. Git runs after baseline.py's drop_git_variables.
  --all-equal: plays nothing. Exit 0 when --check holds and every line says equal.
  Exit 2 with one line on stderr on a usage error.
  """
7. `tests/frame-status.txt`: 94 lines, 33 `equal` and 61 `indexes` (table in "Measured").
8. `tools/frame/test_frames.py`: 10 tests in a copied tree with a stand-in for
   `tools/trace/port.py` (no game file, no build; 2.2 seconds): `test_judge`, `test_kinds`,
   `test_no_line_and_port_failure`, `test_unlisted`, `test_no_exe_line`, `test_missing_frame`,
   `test_name`, `test_check`, `test_improved`, `test_all_equal_and_write`. Its comments:
   `# Writes LINES to $DN3D_FRAME, its arguments and DN3D_FRAME_TICS to ARGS, prints OUT, exits`
   / `# STATUS.`; the module's docstring `port.py and status.py of tools/frame in a copied tree
   with a stand-in for tools/trace/port.py:` / `no game file, no build.` The existing
   `frame_tools` runs it.
9. `tests/unit/test_plat_frame.c`: the usage line becomes `Usage: test_plat_frame FILE
   [held|off]`; `held` and `off` are the two new cases, their comments word for word: `// A held
   tic: its clock is held from plat_frame_hold to the second redraw, which alone writes a line,
   with the held tic whatever plat_frame_tic said.`; `// Tic 0 is a tic like another: wanted,
   held, written as 0.`; `// A tic not in the list is not held; its redraws write nothing.`;
   `// DN3D_FRAME_TICS without DN3D_FRAME wants no tic.` The case with no argument but FILE is
   the old test, unchanged.
10. `CMakeLists.txt` (lines at the commit): 119-121, tests `plat_frame_held` and `plat_frame_off`
    (`test_plat_frame ... held|off`, label `unit`); 311-313, test `frame_status`
    (`python3 tools/frame/status.py --check`, label `unit`), in the block that is not built when
    cross-compiling; 348-355, inside the loop of the trace tests and outside the `if(NOT
    CMAKE_CROSSCOMPILING)` that holds `frames_NAME`, one test `exeframe_NAME` (`python3
    tools/frame/status.py NAME --exe ${DUKE3D_EXE}`, label `exeframe`) for each 1.5 line that has
    a file `tests/frames/NAME.txt`; its comment: `# The port's frames of tests/frames.txt against
    the lines of the EXE, tests/frames/NAME.txt,` / `# as tests/frame-status.txt says. Only a line
    with a file in tests/frames/ gets the test.` Nothing of the lines of `frames_NAME` or of its
    comment changes, nor the `if` around them. Names and label: `frames_NAME` and `selfframes`
    are taken, and `ctest -L frames` is a regular expression that matches `selfframes` as well;
    `exeframe` matches no `-L frames` and `-L frames` matches no `exeframe` (see "Which label").
11. Not changed: `tools/frame/selfframes.py`, `tools/frame/test_selfframes.py`, `tests/selfframes/`
    (`git diff --stat origin/master -- tests/selfframes tools/frame/selfframes.py` is empty:
    the last step of the command), the tests `frames_NAME` and their label, the oracle's
    `tools/oracle/duke3d.cfg`.

**Which label.** `ctest -L "frames|palettes"` (the exit test of M5 as it was) runs `selfframes`
and, in M5-12, `palettes`; it does not run `exeframe`. The exit test of M5 is now `-L
"frames|exeframe|palettes"`: the coordinator edited the introduction of
`docs/backlog/M05-drawing.md` when it filed this text. This issue does not edit that file.

**Why no trace can move.**

- Without `DN3D_FRAME_TICS` (every corpus, replay, own and self-frame run, `own/holster`
  among them): `plat_frame_hold`
  reads the variable once and returns 0 for every tic (`wanted_next == wanted_count == 0`), so
  `trace_tic` takes no branch it did not take; `plat_frame_holding()` is 0, so
  `plat_clock_sample()` is what it was; `plat_frame_show` takes the old path.
  `tools/trace/port.py` adds the two keys to its copy of the configuration only with the
  variable. The traces of the tests `trace_*` and the frames of `frames_NAME` are therefore
  those of `50294ad`: the command runs both, and the status file `tests/corpus-status.txt` by
  `trace/status.py --check`. The test that holds this for `own/holster` is `trace_own/holster`
  of the label list (`-L "retail|replay|own|unit"`), which plays that line with its own
  configuration and without the variable and passes only on its committed trace; `exeframe`
  does not play it (no frame of the 94 is of an own line).
- With it (the tests `exeframe_NAME`): the port plays the whole demo once with the clock held and
  `lastvisinc` cleared at the 76, 10 or 8 tics; `tools/trace/port.py` compares its trace with the
  committed one and `status.py` passes its status on, so each `exeframe_NAME` passes only if the
  trace of that run is identical: 2706, 3936 and 3237 tics, as the corpus line says. What a
  held clock can reach: `domovethings()` reads `totalclock` and `rand()` once each, in
  `doincrements`, to choose the knuckle sound (`RECON: PLAYER.C:2904-2910`: a call of
  `spritesound`, no simulation field); `lastvisinc` and `totalclock` set `p->visibility` at the
  redraw (`RECON: GAME.C:3183-3188`), a field the trace masks (`Game/src/trace.c:71`). So no
  column of the trace shows either, as `tools/oracle/frames.py` says of the EXE's capture; the
  identical trace of each `exeframe` run is the measure that the port's hold moves none.


**Measured by the drafting agent**, 2026-12-20, `nice -n 19`, other agents running, one emulator
at a time, on `50294ad` and the commit of this issue, `62d4050`. The numbers are from the logs of
the runs, kept in the drafting agent's directory, not from memory. Round two measured the same
change on `f6ade41` (`7cabe5c`); what is said of it is marked with that commit.

- The command on `50294ad` (a copy of its tree, `build` made): exit 8 after 1 second, at its
  first `ctest`: `No tests were found!!!` for `-R "^plat_frame_(held|off)$"`. That is the failing
  state the pull request shows.
- The command on `62d4050`, `build` already made: exit 0 twice, in 307 and 463 seconds (the
  machine was loaded). The steps print `100% tests passed out of 2` (`plat_frame_held`,
  `plat_frame_off`; 0.01 second), `out of 2` (`frame_status`, `frame_tools`; 3.27 and 3.55
  seconds), `out of 3` (`exeframe_1.5/demo1`, `demo2`, `demo3`; 39.08 and 38.98 seconds), `out of
  177` (`unit|retail|replay|own`; 229 and 377 seconds; 174 on `50294ad`: the three new unit
  tests), `out of 3` (`selfframes`; 34.90 and 41.71 seconds); `trace/status.py --check`,
  `frame/status.py --check` and `git diff --quiet` print nothing.
- `ctest -L "^selfframes$"` on `50294ad`: 3 of 3, exit 0, 36 seconds; on `62d4050`: 3 of 3 in 35
  and 42 seconds (the fifth step of the command). `git diff --stat 50294ad 62d4050 --
  tests/selfframes tools/frame/selfframes.py tools/oracle/duke3d.cfg` prints nothing.
- The label list on `50294ad`: 174 of 174, 213 seconds, exit 0. It holds `trace_own/holster` and
  `record_bytes_own/holster` (M3-27), which pass on `62d4050` with the other 175: that line
  plays with its own `tests/demos/holster.cfg` and without `DN3D_FRAME_TICS`.
- Status of the 94 frames (`tests/frame-status.txt`, the same file as on `7cabe5c`: `git diff
  7cabe5c 62d4050 -- tests/frame-status.txt` prints nothing): 33 `equal`, 61 `indexes`, no `palette`
  and no `both`. By demo: `1.5/demo1` 23 of 76 equal, `1.5/demo2` 7 of 10, `1.5/demo3` 3 of 8.
  Equal tics: demo1 180, 1000, 1020, 1300, 1340, 1380, 1400, 1420, 1500, 1620, 1660, 1700,
  1780, 1820, 1940, 2100, 2220, 2420, 2540, 2580, 2660, 2680, 2700; demo2 200, 600, 2200, 2600,
  3000, 3400, 3800; demo3 2200, 2600, 3000. Not equal: demo2 1000, 1400, 1800; demo3 200, 600,
  1000, 1400, 1800; demo1 the other 53, among them 1800 and 2600.
- Where they differ (first round, `2c7118b`, with the same capture): `1.5/demo1` 1800 and 2600
  in 5905 and 5800 pixels, all in x 128 to 319, y 106 to 165: the weapon, the read past
  `sintable[]` that M5-03 owns. The other frames, 1 to 14 isolated pixels each (demo1 60: 1
  pixel; demo2 1000: 1; demo3 200: 14); not attributed one by one. Not run again since.
- Compilers, `ctest -L "^exeframe$"` on `62d4050`: GCC 3 of 3 in 39 seconds, 8, 20 and 12 for
  the three demos; Clang (`build-clang`, `-DCMAKE_C_COMPILER=clang`), on `89d8782`, 3 of 3 in 25
  seconds; MinGW-w64 under Wine, 3 of 3 in 45 seconds on `62d4050` and 44 on `89d8782`. The
  lines of `1.5/demo1`, `demo2` and `demo3` from GCC, Clang and the unsigned-`char` build agreed
  in round one (94 lines each, `cmp`; `2c7118b`). `build-uchar` (`-funsigned-char`) on `89d8782`,
  the label list and `exeframe` and `selfframes`: 184 of 184, exit 0, 356 seconds.
- The label list `unit|retail|replay|own` under Wine (`build-mingw`, configured with
  `-DCMAKE_SYSTEM_NAME=Windows` and the two MinGW compilers, M3-21's line), on `62d4050`: 168 of
  168, exit 0, 244 seconds (166 on `7cabe5c`); `wineserver -k` under the prefix of the build
  directory afterwards (it found no server). `exeframe_NAME` is registered in a cross build, run
  through `build-mingw/duke3d-wine` as the trace tests are, and passes there; `plat_frame_held`
  and `plat_frame_off` are registered (C tests, run by the emulator); `frame_status` and
  `frame_tools` are not (they are in the block that a cross build leaves out: Python tools of
  the host that start no port).
- On `62d4050`: `style.py --check 50294ad` exit 0 ("not worse"), `layers.py` exit 0 (114 files),
  `licences.py` exit 0 (381 files), `baseline.py --check 50294ad` exit 0 ("not worse than
  50294ad": no warning count rises), `converge.py --check` exit 0 (the counts hold; this change
  touches none of the six files it compares). `tools/trace/test_port.py`: 17 tests, in the
  `trace_tools` test.

**Breaks**, each alone on `62d4050`, one rebuild each, with the part of the command that stops it
(the part was run, not the whole command); the first ten were run in this round:

- `totalclock = lockclock + TICSPERFRAME;` taken out of `trace_tic`: `-L "^exeframe$"`, exit 8 in
  44 seconds, 3 of 3 fail; `status.py: tests/frame-status.txt has equal for 1.5/demo1 180, the
  port gives indexes`.
- `return;` taken out of the `HOLD_SETTLE` branch (the first redraw is written): `-R
  "^plat_frame_held$"`, exit 8 in 0 seconds; `tests/unit/test_plat_frame.c:140: assertion
  failed: plat_frame_holding()`.
- The old path of `plat_frame_show` dropped (`wanted_count == 0` returns): `-L "^selfframes$"`,
  exit 8 in 53 seconds, 3 of 3 fail (`equal for 0 frames, then lengths differ`).
- `ScreenGamma = 0` out of `frame_config`: `-L "^exeframe$"`, exit 8 in 61 seconds, 3 of 3 fail;
  `... has indexes for 1.5/demo1 20, the port gives both`, and for demo2 200 `the port gives
  palette`.
- `Crosshairs = 0` out of `frame_config`: the same step, exit 8 in 54 seconds, 3 of 3 fail;
  `... has equal for 1.5/demo1 180, the port gives indexes`.
- `frame_config` applied to every run (`if True:` for the test of `DN3D_FRAME_TICS`):
  `-L "^selfframes$"`, exit 8 in 62 seconds, 3 of 3 fail; `1.5/demo1: first difference at frame
  0, tic 3: indexes and palette` (the same measure as the two keys in the oracle's file).
- `frame_config` never applied (`if False:`): `-R "^trace_tools$"`, exit 8 in 46 seconds;
  `FAIL: test_frame_keys`.
- `run_port` reads `tools/oracle/duke3d.cfg` and not `config`: the same step, exit 8 in 34
  seconds; `FAIL: test_frame_keys` and `FAIL: test_own_cfg` (M3-27's test).
- The status file with `1.5/demo1 20 indexes` written `equal`: `-R "^exeframe_1.5/demo1$"`, exit 8
  in 13 seconds; `status.py: tests/frame-status.txt has equal for 1.5/demo1 20, the port gives
  indexes`.
- `--improved` accepts a file that is no better (`if not better:` made `if False:`): `-R
  "^frame_tools$"`, exit 8 in 9 seconds; `FAIL: test_improved ... AssertionError: 0 != 1`.
- A file of `tests/selfframes/` changed (one line appended): the last step,
  `git diff --quiet origin/master -- tests/selfframes tools/frame/selfframes.py`, exit 1,
  no output.

Run in round two on `7cabe5c` (the same code before M3-27 was carried in; not run again):
`lastvisinc = 0;` taken out (`-L "^exeframe$"`, 2 of 3 fail, demo3 passes); the
`plat_frame_holding()` return taken out of `plat_clock_sample` (3 of 3 fail);
`plat_frame_hold(this_tic)` written `plat_frame_hold(tic)` (3 of 3 fail); `getenv("DN3D_FRAME")
== NULL ||` taken out of `read_wanted` (`-R "^plat_frame_(held|off)$"`: `test_plat_frame.c:166:
assertion failed: !plat_frame_hold(1)`); the line `1.5/demo1 60` deleted (`-R "^frame_status$"`:
`status.py: tests/frame-status.txt:2: 1.5/demo1 100 indexes, where tests/frames.txt has
1.5/demo1 60`); `status.py` ignoring the exit status of `tools/trace/port.py` (`-R
"^frame_tools$"`: `FAIL: test_all_equal_and_write`).

**Tested by the acceptance command**, each thing with the single change that breaks it and the
part that then fails ("Breaks" has the output of each):

- the clock is on a tic boundary at a held tic: `totalclock = lockclock + TICSPERFRAME;` out of
  `trace_tic` (`exeframe`);
- `lastvisinc` is cleared: `lastvisinc = 0;` out of `trace_tic` (`exeframe`, 2 of 3; round
  two);
- no tic runs between the two redraws: the `plat_frame_holding()` return out of
  `plat_clock_sample` (`exeframe`; round two);
- the held tic is the number of the trace line: `plat_frame_hold(this_tic)` written
  `plat_frame_hold(tic)` (`exeframe`; round two);
- the line is that of the second redraw: `return;` out of the `HOLD_SETTLE` branch
  (`plat_frame_held`);
- nothing is wanted without both variables: `getenv("DN3D_FRAME") == NULL ||` out of
  `read_wanted` (`plat_frame_off`; round two);
- without the variables the old path writes every redraw: the old path of `plat_frame_show`
  dropped (`selfframes`);
- the two keys are the EXE's defaults: `ScreenGamma = 0` out of `frame_config`; `Crosshairs =
  0` out of it (each `exeframe`);
- the keys go to a frame run alone: `frame_config` applied to every run (`selfframes`);
- the keys go to a frame run, whichever file it plays with: `frame_config` never applied;
  `run_port` reading the oracle's file (each `trace_tools`, test `test_frame_keys`);
- `tests/frame-status.txt` is what the port draws: one line `indexes` written `equal`
  (`exeframe_1.5/demo1`);
- its shape is the list's: the line `1.5/demo1 60` deleted (`frame_status`; round two);
- the tools judge and refuse as their docstrings say: `--improved` accepting a file that is no
  better; `status.py` ignoring the exit status of `tools/trace/port.py` (each `frame_tools`;
  the second in round two);
- the self frames and their tool are untouched: one line appended to a file of
  `tests/selfframes/` (the last step);
- no trace moves: the 127 trace tests of the label list, and `exeframe`, which fails unless
  the trace of its run is the committed one. No break was run for it.

**Not tested by it**:

- That the list of tics is refused when it is not `TIC,TIC,...` (the `fail` of `read_wanted`):
  no test starts the port with a bad list. Not tried.
- The check `wanted_count == 0 && tic == 0` of `plat_frame_show`: written `tic == 0` the tests
  still pass, because `frame_tic` is never 0 once `trace_tic` has called `plat_frame_tic`,
  which it does before `plat_frame_hold`; the two differ only if that order changed. A held tic
  0 is written as 0 (case `held`).
- That `status.py --write` writes what `status.py NAME` accepts, with the real port: only with
  the stand-in (`test_all_equal_and_write`); the file of this commit was made by `--write`
  from a GCC build and `exeframe_NAME` accepts it, which tests the pair once.
- The 1.4 and 1.3D frames; a frame drawn with `rand()` (M5-18's "Not here").
- That the 61 differences are the causes M5-03 to M5-06 name.
- `frame_config` for a configuration file that has a `[Misc]` section or no `[Screen Setup]`:
  its assertion stops the run; the oracle's file and `tests/demos/holster.cfg` have one
  `[Screen Setup]` and no `[Misc]`, which the assertion asks for.

**Not here**:

- Any change of drawing code or of `tests/selfframes/`.
- The oracle's `tools/oracle/duke3d.cfg`, and the defaults of `CONFIG_SetDefaults` against
  `RECON: CONFIG.C:274-293`: M6-05 owns the configuration. The port's defaults are not the
  source's yet (brightness 16 and crosshair 1 reach the frames; the volumes, `auto_run` and the
  others are not known to); `frame_config` stands in for them, and M6-05 makes them so, takes
  `frame_config` out of `tools/trace/port.py` and writes the self frames again.
- The pictures of a mismatch (`port.py` writes none); a status finer than the checksum (the
  count of differing pixels): a fix that reduces the differences without making a frame equal
  cannot use `--improved`, and has `port.py NAME TIC` and the pixel count of its own tool.
- The exit test of M5 and the `rand()` (M5-18).
- Moving `frames_NAME` out of the host-only `if` and the comment of that `if`: M3-21 left them,
  and a later issue does it once M5-18 has landed (M5-18's "Not here").
- A status finer than the checksum is decided against for this issue; M5-03 decides when it is
  brought to standard.

**Decided by the coordinator**, 2026-12-20, before this text:

- The two keys are added by `frame_config` of `tools/trace/port.py`, with `DN3D_FRAME_TICS`
  alone, and the oracle's file stays as it is: the committed self frames would change with the
  keys in it. The configuration of the port is M6-05's.
- The self frames stay; the new tests have names and a label of their own.
- The assertion of `frame_config` stays as the spike has it: no file of the tree has a
  `[Misc]` section, and M6-05 takes the function out.
- A two-line comment given above as one span is broken where the spike breaks it or anywhere
  under 100 columns: the words are the rule, not the break.

**Which open work moves what this text names**, on 2026-12-20: pull requests 232 (M3-21) and 237
(M3-27) are merged and this text is on them: the trace tests start `${DUKE3D_EXE}`,
`exeframe_NAME` stands in the same loop and uses the same variable, so `build-mingw` registers
it; `run_port` takes the `config` file of M3-27 and `frame_config` is applied to the text of
whichever it is. M3-25 changes the port's trace of `own/holster`, which plays without
`DN3D_FRAME_TICS`: nothing of this text. M5-03 to M5-06 change `tests/frame-status.txt` and
nothing else of this text; M5-18 changes the `plat_frame.c` branch of the first redraw and the
two self-frame files; M6-05 takes `frame_config` out.

**Read and measured by the coordinator**, 2026-12-20.

- Each `RECON:` line this text cites was read in the 1.5 text: `GAME.C:8706` (the loop of the
  tics due), `8731` (the interpolation), `9352` (`lockclock += TICSPERFRAME;`), `3183-3188`
  (the `if` on `lastvisinc` and its `else`), `PLAYER.C:2904-2910`, `CONFIG.C:274-293` (the
  function; `ud.crosshair = 0;` is line 290). The drafting agent's text had `3183-3187`,
  `2904-2909` and, once, `CONFIG.C:268-291`. The docstring of `frame_config` keeps `274-292`,
  the statements of the function.
- Each tree line was read at `50294ad`: `Engine/src/display.c:658` and `976`,
  `Game/src/trace.c:71` and `419`, `Game/src/config.c:239` and `248`, `Game/src/player.c:1211`.
  The counts: 94 frames in `tests/frames.txt` (76, 10 and 8), 901, 1311 and 1078 lines of self
  frames, 127 lines of `tests/corpus.txt` that start `1.5` or `own`; in the spike 33 `equal`
  and 61 `indexes` (23 of 76, 7 of 10, 3 of 8), 17 tests in `tools/trace/test_port.py`, 10 in
  `tools/frame/test_frames.py`, and the three ranges of `CMakeLists.txt`.
- Each comment and docstring given word for word above is in the spike with those words (a
  script held the 28 comment spans and the two module docstrings against the commit).
- The command, on the tree M3-25 leaves (pull request 239, in review when this was run) with
  the spike's commit carried onto it, GCC 16.2.1, `nice -n 19`, other agents running: on the
  base exit 8 in 1 second, `No tests were found!!!`; with the change exit 0 twice,
  in 621 seconds (with the build of the tree) and 465, load average 35 to 47,
  `100% tests passed out of` 2, 2, 3, 177 and 3 each time; `git status` clean and `TMPDIR`
  empty after each. M3-25 changes no file this issue changes.

**Sentences elsewhere that this text overtakes.** Texts written before this one say that M5-02
has the port's `rand()`, that it drops the self frames, or that it owns the failure of
`frames_1.5/demo1` in `build-clang`: in `docs/backlog/M01-oracle.md` (M1-13), `M02-platform.md`
(M2-07), `M03-simulation.md` (M3-01, M3-04, M3-17, M3-21), M5-01 and the old text of this issue.
They are records of their day and stay as written; the sentence of M3-14, which has not
started, and the one of `SKEPTIC.md` were corrected. What holds: the `rand()` is M5-18's;
the self frames stay; the five frames of `1.5/demo1` that Clang draws otherwise are M5-03's
(its text has the cause and the runs), and the pointers cut to 32 bits are M5-15's. `exeframe`
passes in `build-clang`: no frame of the 94 is drawn differently by the two compilers.

**Started on `9a46705`**, 2026-12-20, before pull request 239 (M3-25) was merged; the code of
that commit is the code of `50294ad`, whose line numbers this text has.

**Settled after the author's report, before its review** (pull request 243 on the head
`3a55536`), 2026-12-20:

- The head is the change, `903b8a2`, and after it a merge of `origin/master` at `3d62ae2`
  (pull request 239, merged while the author ran), which the author made so that its runs
  are on the tree a review merges. The base of the review is `3d62ae2`, and the pull request
  says so as its one departure. `git diff 3d62ae2 3a55536` is the diff of the drafting
  agent's spike, `git diff 50294ad 62d4050`, byte for byte apart from the `index` lines (the
  coordinator's `diff` of the two): 14 files, 869 lines added, 14 removed.
- Pull request 239 changed none of the 14 files (`git diff --stat 9a46705 3d62ae2` on them
  prints nothing), and the lines this text names in other files are at `3d62ae2` what they
  were: `Game/src/player.c:1211`, `Game/src/config.c:239` and `248` (read by the coordinator).
  Where this text shows a command with `50294ad` or `9a46705` as BASE, the pull request has
  `3d62ae2`; the failing state is shown on `9a46705`.
- `tests/frame-status.txt` of the head, written by the author on the merged tree, is the
  spike's file byte for byte: pull request 239 moved the status of no frame. The counts of
  tests are this text's: 2, 2, 3, 177 and 3 in the command (174 for the label list on
  `3d62ae2`), 168 under Wine.
- The author found one directory `test_frames-*` in its temporary directory after its first
  run of the command, with the test's copy of the tree and an empty `frames-*` in it; none
  after its two other runs nor after three runs of the test alone, and the coordinator's two
  runs left none. What the code says: the directory is the `tempfile.TemporaryDirectory` of
  `setUp` (`tools/frame/test_frames.py:35`), removed by `addCleanup`; the `frames-*` is the
  `mkdtemp` of `play` (`tools/frame/port.py:69`), made by a tool the test starts with
  `TMPDIR` inside that directory and removed in a `finally` (`:94`). A test that ends,
  passed or failed, removes both; a test killed while a tool plays leaves exactly this.
  `frame_tools` passed both times the command runs it (alone, and in the label list), so
  the process that left the directory was neither. The author stopped shells of its own at
  about that time and did not establish more; nor did the coordinator. "Removed on every
  way out" in this text is said of a tool that ends, not of one that is killed.
- The author ran 17 breaks, the 11 of "Breaks" among them and at least one for each thing
  of "Tested by the acceptance command" but the last ("no trace moves", for which this text
  gives none); each was stopped by the part this text names.

**After the first review** (pull request 243 on the head `3a55536`, rejected on 2026-12-27 by
row 13, six sentences). Everything else held: the command on the base and twice on the head,
the 127 traces the same bytes on both, 19 breaks with no survivor, the words this text gives,
its citations, the three other build directories. The cause of all six is this text: the diff
is its spike byte for byte; the spike carried twelve comments and docstrings for which this
text gave no words, two of them false; and step 2 changed what `DN3D_UNTIMED=1` does and gave
no words for the older sentences that state it. The answer changes comments and docstrings
and no code, in the six files of the reasons and in two that the verdict's notes name
(`Platform/src/plat_clock.h`, `Game/src/trace.h`): the change then has 16 files. Each line
of the table is word for word, a row to a line of the file, without its indentation.

| Place | Line, word for word |
|---|---|
| 1. `Platform/src/plat_clock.c`, the comment over `untimed`: two lines for its one | `// DN3D_UNTIMED=1: each sample gives one tic, or none while a frame is held, and reads no host` |
|  | `// clock. Any other value is as none.` |
| 2. `Platform/src/plat_clock.h`, the comment of `plat_clock_sample`: three lines for its two | `// 0 while a frame is held (plat_frame_holding of plat_frame.h). Else, with DN3D_UNTIMED=1 in the` |
|  | `// environment: 4, started or not, and no read of the host. Else the whole units since the start,` |
|  | `// less those that earlier samples gave, and 0 before a start.` |
| 3. `tools/trace/port.py`, the module docstring: the sentence after `with DN3D_UNTIMED=1:` becomes this one, broken into lines by the author, so the counts of the diff are theirs | `each call of the port's sampletimer then adds one tic to its clock, or none while the port holds a frame (DN3D_FRAME_TICS), and reads no host clock.` |
| 4. `tools/frame/status.py`, the docstring of `play`: three lines for its two | `"""(statuses, 0): {TIC: STATUS} of the frames of name. Where tools/trace/port.py does not exit` |
|  | `0: (None, its exit status), after printing what it printed. Where the port wrote no line for a` |
|  | `tic: (None, 1), after one line on stderr."""` |
| 5. `tools/trace/test_port.py`, in `start`: the line that takes the variable out, with its new comment | `env.pop("DN3D_FRAME_TICS", None)  # test_frame_keys puts it back with frame_tics=` |
| 6. `Game/src/trace.c`, in `trace_tic`, the comment before `i32 this_tic = tic;`: two lines for its one | `// plat_frame_tic gets the count of the tics of a demo that have begun, plat_frame_hold the` |
|  | `// number of this tic from 0, as a trace line gives it; both with or without DN3D_TRACE.` |
| 7. `tests/unit/test_trace.c`, the comment over the definitions | `// The game state trace.c reads or writes. trace_tic() is not called here.` |
| 8. `Game/src/trace.h`, the comment of `trace_tic`: seven lines for its five | `// Called at the top of domovethings(). While a demo plays (ud.recstat 2), gives the number of` |
|  | `// its tics begun to plat_frame_tic; where plat_frame_hold takes the tic, sets totalclock to` |
|  | `// lockclock + TICSPERFRAME and lastvisinc to 0; and with DN3D_TRACE=FILE in the environment` |
|  | `// appends one full trace line to FILE and flushes it; FILE is opened for appending at the first` |
|  | `// call and never truncated. Exits the game when FILE cannot be opened or written. With` |
|  | `// DN3D_TRACE_TICS=N as well, calls exit(EXIT_SUCCESS) once it has written N lines` |
|  | `// (trace_tics_limit).` |

What each says, held against the head by the coordinator: `plat_clock_sample` returns 0 while
`plat_frame_holding()`, then 4 when `DN3D_UNTIMED` is `1`, then 0 when no clock is started,
in that order (`Platform/src/plat_clock.c`); `sampletimer` adds what it returns to
`totalclock`; `play` of `status.py` returns `(None, status)` after writing the tool's two
outputs where `tools/trace/port.py` did not exit 0, `(None, 1)` after one line on stderr
where a tic has no line, else the statuses and 0; `frame_tics=` is passed by `test_frame_keys`
and by no other test; `trace_tic` gives `tic` after its increment to `plat_frame_tic` and the
value before it, which the trace line prints, to `plat_frame_hold`, both before it looks
whether `DN3D_TRACE` gave a file; `Game/src/trace.c` writes `totalclock` and `lastvisinc` and
reads neither.

The ten other comments and docstrings that the spike carried and this text did not give stay
as they are: the first review read each against the code and found none false. They are the
docstrings of `listed`, `exe_lines` and `difference` (`tools/frame/port.py`), of `parse`,
`read_status` and `wrong` (`tools/frame/status.py`), of `git_free_env` and of
`test_frame_keys`, the comment over `FRAME_CFG_FILE`, and the one in `play` of
`tools/frame/port.py` on TERM.

Not tested: no test reads a comment. The new lines move the line numbers the two assertions of
`Platform/src/plat_clock.c` print (lines 36 and 71 became 37 and 72), so its compiled code is not
the same bytes; the command is run again, twice, on the new head. (Corrected after the second
review: this sentence named `Game/src/trace.c` too, which has `_Static_assert` alone and compiles to
the same bytes on both heads.)

The head `3a55536` merges without conflict into `master` at `582a770`, which has pull
requests 241, 242 and 244 since the base of the review, and the command passes in that merge
(the coordinator's, local, never pushed): exit 0 in 265 seconds, `100% tests passed out of`
2, 2, 3, 177 and 3. Pull request 244, which changes `displayweapon`, moved the status of no
frame. The author does not merge `origin/master` into the branch for this answer.

Notes of that review that stay notes, for the issue that next changes the line:

- `Platform/src/plat_frame.h`, this text's words: "Returns 1 when it is in the list". It
  returns 1 for the next tic of the list not held yet, as step 1 says; the two are the same
  where the tics come in the order of the trace, each once.
- `Platform/src/plat_frame.c:2`, "one line per frame in $DN3D_FRAME": with the list, only the
  second redraw of a held tic is a frame.
- `tools/frame/port.py`, "removed on every way out": TERM sent to the tool while it plays
  leaves its `frames-*` directory; the tool handles no signal. INT leaves nothing.
- `DN3D_FRAME_TICS` exported by a caller makes `tools/frame/selfframes.py` fail at frame 0:
  `tools/trace/test_port.py` and `record.py` take the variable out, `selfframes.py` does not.
  No issue owns it yet.
- `read_wanted` loops with `for (;;)`, bounded inside by `MAX_TICS`, and the three new
  functions of `plat_frame.c` have no assertion (AGENTS.md section 9).
- `RECON: GAME.C:3183` names the `if`; the store that settles `visibility` is line 3188.
- `exe_lines` returns every line of the EXE's file; a NAME of `tests/frames.txt` without a
  file `tests/frames/NAME.txt` would end in a traceback. The tree has no such NAME.
- `tools/frame/status.py NAME` with a wrong argument prints its usage lines as `port.py: ...`: the
  parser is `tools/frame/port.py`'s.
- The list of functions this text gives for `tools/frame/port.py` leaves out `usage_error` and
  `Parser`, which the file has.
- `tools/trace/port.py` copies the configuration as text, not as bytes; the two configuration files
  of the tree come out with the same bytes.
- `Platform/src/plat_clock.h:12`, a line the change does not touch: "Samples give 0 until the next
  start." With `DN3D_UNTIMED=1` a sample after `plat_clock_stop` gives 4, on the base too (the
  second review, a probe linked with `build/libplat.a`).

**How a later issue changes a line of `tests/frame-status.txt`**: it makes a frame equal, then
`python3 -B tools/frame/status.py --write --exe build/duke3d` plays the three demos (about 40
seconds) and writes the file the port gives; the diff of the file is the claim, one line per frame
that became `equal`. `python3 -B tools/frame/status.py --improved origin/master` is the
proof: it exits 0 when the file has the shape of the list, no frame is worse than in the base
(an `equal` that became another status, or a line of the base that is gone) and one frame is
better (a status that became `equal`). Changes among `indexes`, `palette` and `both` are neither.
Runs, on `62d4050`, with `HEAD` as BASE and the file edited by hand (the six runs of round
two, run again):

- the file as committed: `status.py: no frame better than in HEAD` on stderr, exit 1;
- `1.5/demo1 20 indexes` made `equal`: no output, exit 0;
- that, and `1.5/demo1 180 equal` made `indexes`: `status.py: worse than HEAD: 1.5/demo1 180
  equal, now indexes`, exit 1;
- the line `1.5/demo1 60` deleted: `status.py: tests/frame-status.txt:2: 1.5/demo1 100 indexes,
  where tests/frames.txt has 1.5/demo1 60`, exit 1;
- BASE `50294ad`, which has no file: `status.py: git show: fatal: path
  'tests/frame-status.txt' exists on disk, but not in '50294ad'`, exit 2;
- `--all-equal`: `status.py: not equal: 1.5/demo1 20 indexes`, exit 1.

A pull request that claims a frame shows the `--improved` output with its exit status, the
changed lines of the file, the traces unchanged, and `status.py NAME` exit 0 for each demo it
touches (the file and the play agree).

**Seen by its second review** (pull request 243 on the head `6d97e16`, accepted and merged as
`ccf65f0`), 2026-12-27: nothing against the change. The command by the coordinator on `master` at
`ccf65f0`: exit 0 once, in 255 seconds, with `100% tests passed out of` 2, 2, 3, 177 and 3;
`git status` clean and `TMPDIR` empty after it.

- The answer changed comments and docstrings alone, in the eight files of "After the first review":
  the five C files are the same bytes on both heads with comments out, the three Python files the
  same syntax tree with docstrings out. Each of the 20 lines of the table stands in its file word
  for word.
- The six sentences, each held against a run: a probe linked with `build/libplat.a` and a host clock
  that counts its reads (with `DN3D_UNTIMED=1`, `DN3D_FRAME` and `DN3D_FRAME_TICS=0` a sample gives
  4, then 0 while the frame is held, 4 after its second redraw, and the host clock is read 0 times;
  without `DN3D_UNTIMED` 0 before a start, 120 after one second, 0 while held, 120 after, 0 after a
  stop); `play` of `tools/frame/status.py` with `port.play` replaced, its three cases; the one place
  that passes `frame_tics=`; the order of the two calls in `trace_tic`; the names under the comment
  of `tests/unit/test_trace.c`.
- Run by the review on `6d97e16`: the command twice (327 and 271 seconds) and in the merge with
  `master` (329 seconds), each exit 0 with 2, 2, 3, 177 and 3; the 127 traces the port writes, the
  same sha256 list as the base's; `build-clang` 177 of 177 and `exeframe` 3 of 3, `selfframes`
  stopping at frame 163 of `1.5/demo1` as on the base (M5-03); `build-uchar` 177 of 177, 3 of 3 and
  3 of 3; `build-mingw` under Wine 168 of 168 and 3 of 3. Four breaks made again, one for each file
  a break of round one changed and the answer changes (`Game/src/trace.c`,
  `Platform/src/plat_clock.c`, `tools/trace/port.py`, `tools/frame/status.py`): none survives. The
  six runs of "How a later issue changes a line", again: exits 1, 0, 1, 1, 2, 1.
- Not checked by the review: the real-port runs for the two module docstrings of `tools/frame/`, the
  tic-list probe and `status.py --write` were not made again, the code being the same; the frames of
  `1.5/demo1` after frame 163 with Clang; the EXE and its emulator; the lines of 1.4 and 1.3D.

## M5-03 The launcher line of player.c as the source

- Kind: drawing
- Depends: M5-02, M5-18
- Traces: unchanged: the line is in `displayweapon`, which draws; every line of `tests/corpus-status.txt` stays as it is, and the trace tests of the command pass
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py Game/src/player.c | grep -x "Game/src/player.c: 10 not allowed, 20 allowed" && grep -x "1.5/demo1 1800 equal" tests/frame-status.txt && grep -x "1.5/demo1 2600 equal" tests/frame-status.txt && cmake -B build-clang -S . -DCMAKE_C_COMPILER=clang && cmake --build build-clang -j8 && ctest --test-dir build-clang -L "^selfframes$" --no-tests=error --output-on-failure && python3 -B tools/check/converge.py --check && python3 -B tools/trace/status.py --check && python3 -B tools/frame/status.py --check && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `displayweapon` reads `sintable[]` for the launcher where the 1.5 source reads it, inside the
table. Two frames of the EXE that the port draws otherwise become equal, and the GCC build and the
Clang build draw the same frames of `1.5/demo1`. The count of `player.c` in
`tools/check/converge.json` falls from 11 to 10.

This issue is for the author who has read AGENTS.md and this text and nothing else.

**What the tree has**, at `883d150`, the commit that merged M3-31 (pull request 254); the line
numbers of `G/` and `E/` here are those of that commit. `G/` is `Game/src/`, `E/` is `Engine/src/`;
`RECON:` is `build/refs/recon` after `sh tools/check/fetch_refs.sh`.

- `G/player.c:1424`, in `displayweapon` (1291), under `case RPG_WEAPON:` (1418):
  `gun_pos += sintable[(768+(((*kb)<<7)&2047))]>>11;`. `kb` is `&p->kickback_pic` (1303).
  `((*kb)<<7)&2047` is a multiple of 128 from 0 to 1920, so the index is 768 to 2688: 2048 or more
  when the low four bits of `*kb` are 10 or more. `sintable` has 2048 entries (`E/build.h:159`). The
  read is then past the table: C does not define it, and its result is what the compiler and the
  linker put after the table.
- The GCC build and the Clang build read other numbers there. `tests/selfframes/1.5/demo1.txt` holds
  what the GCC build draws: `frames_1.5/demo1` (label `selfframes`) passes in `build` and fails in
  `build-clang` with `1.5/demo1: first difference at frame 163, tic 492: indexes`.
- `tests/frames.txt` names 76 tics of `1.5/demo1`, and `tests/frames/1.5/demo1.txt` holds the EXE's
  frame at each (M5-02). `tests/frame-status.txt` has `1.5/demo1 1800 indexes` and
  `1.5/demo1 2600 indexes`: at those two tics the launcher is drawn and the port's picture is not
  the EXE's. The file has 33 lines `equal` and 61 `indexes`;
  `python3 -B tools/frame/status.py 1.5/demo1 --exe build/duke3d` prints
  `1.5/demo1: equal 23 of 76 frames`.
- `converge.py Game/src/player.c` prints `11 not allowed, 20 allowed`, and `converge.json` holds 11.
  One of the 11 hunks is this line: `Game/src/player.c displayweapon 1d34e04cdde2e00e`.

**What the original does.** `RECON: PLAYER.C:1637` is
`gun_pos += sintable[(768+((*kb)<<7)&2047)]>>11;`, in no preprocessor block (`2003: PLAYER.C:1420`
has the same line). In C `+` binds before `&`: the index is `(768+((*kb)<<7))&2047`, always inside
the table. The line before it, `weapon_xoffset -= sintable[(768+((*kb)<<7))&2047]>>11;`
(`RECON: PLAYER.C:1636`, `G/player.c:1423`), reads the same entry and is equal in the tree. So the
original reads nothing after the table here. The source decides (AGENTS.md section 3): nothing of
the EXE is read for this issue but its two frames, which the tree already holds.

**The change.** Files: `G/player.c`, `tools/check/converge.json`, `tests/selfframes/1.5/demo1.txt`,
`tests/frame-status.txt`. No other file.

1. `G/player.c:1424`: the line becomes `gun_pos += sintable[(768+((*kb)<<7)&2047)]>>11;`, the five
   tabs before it kept. No other line of the file changes.
2. `tools/check/converge.json`: `python3 -B tools/check/converge.py --count`, run once: `player.c`
   11 to 10, no other count.
3. `tests/selfframes/1.5/demo1.txt`:
   `python3 -B tools/frame/selfframes.py 1.5/demo1 --exe build/duke3d --write` on the GCC build of
   the change. 23 of its 901 lines change, each in its INDEXES alone, at the tics 492, 495, 561,
   738, 741, 1197, 1200, 1290, 1293, 1797, 1800, 1839, 1842, 1875, 1878, 1905, 1908, 1944, 1947,
   2490, 2493, 2598 and 2601. `1.5/demo2` and `1.5/demo3` are not written: no line of theirs moves.
4. `tests/frame-status.txt`: `python3 -B tools/frame/status.py --write --exe build/duke3d`. The
   lines of `1.5/demo1 1800` and `1.5/demo1 2600` become `equal`, no other line changes: 35 `equal`,
   59 `indexes`.

**The proof** (AGENTS.md section 5, drawing code: the frame test on the frames named). The frames
are `1.5/demo1 1800` and `1.5/demo1 2600`. The pull request shows, with output and exit status:

- the acceptance command on its base (it fails) and on its head;
- `python3 -B tools/frame/status.py --improved BASE`, BASE being the base of the branch: no output,
  exit 0 (two frames better, none worse); `python3 -B tools/trace/status.py --improved BASE`:
  `status.py: no line better than in BASE`, exit 1;
- `python3 -B tools/frame/selfframes.py 1.5/demo1 --exe build-clang/duke3d --write` on the Clang
  build of the change, then `git status --porcelain`: nothing, the Clang build writes the file the
  GCC build wrote;
- `RECON: PLAYER.C:1636-1637` beside the changed line.

**The warnings** (AGENTS.md section 6: a line that an issue makes equal to the 1.5 source text may
bring the warnings that text has). `baseline.py --print` gives `Game/src/player.c warnings 199` on
`883d150` and 200 on the change. The one more is `-Wparentheses` on line 1424, column 65,
`warning: suggest parentheses around '+' in operand of '&' [-Wparentheses]`.
`baseline.py --check BASE` therefore prints `Game/src/player.c: warnings 199 -> 200` and
`baseline: worse than BASE`, exit 1, and no other line. The count of long functions stays 123.

**Measured** by the coordinator on 2026-12-27, GCC 16.2.1 and Clang 23.1.7, on the change as steps 1
to 4 give it, a commit of its own on `883d150`, never pushed, with other agents building and playing
on the machine.

- The acceptance command on `883d150`, in a tree already built: exit 1 in 4 s, at its first
  `grep -x` (`converge.py` prints `Game/src/player.c: 11 not allowed, 20 allowed` there).
- On the change, run twice, the second time on what the first left: exit 0 in 207 s and 200 s. Both
  print `Game/src/player.c: 10 not allowed, 20 allowed`, `100% tests passed out of 3` (the self
  frames of `build-clang`), `converge.py: the counts of tools/check/converge.json hold` and
  `100% tests passed out of 184`; entries left in the empty `TMPDIR` 0 and `git status` lines 0
  after each. The number of tests is the tree's, and other merges move it.
- Before step 3, on `c1107a3`, whose `player.c`, tests and frame tools are those of `883d150`:
  `selfframes.py 1.5/demo1 --exe build/duke3d` on the GCC build of the changed line gives
  `1.5/demo1: first difference at frame 163, tic 492: indexes`, exit 1;
  `1.5/demo2: identical: 1311 frames` and `1.5/demo3: identical: 1078 frames`, exit 0. `--write`
  then changes the 23 lines of step 3 and no other, and `--write` from the Clang build leaves the
  same bytes (`cmp` exit 0).
- On `883d150` the Clang build fails `frames_1.5/demo1` as the text above says
  (`ctest --test-dir build-clang -L "^selfframes$"` exits 8, 1 of 3 fails); on the change
  `build-clang` passes the three.
- `tools/frame/status.py 1.5/demo1 --exe build/duke3d` on the change:
  `1.5/demo1: equal 25 of 76 frames`, exit 0.
- `tools/frame/status.py --improved 883d150`: no output, exit 0.
  `tools/trace/status.py --improved 883d150`: `status.py: no line better than in 883d150`, exit 1.
  `tools/trace/status.py --check`, `tools/frame/status.py --check` and `converge.py --check`: exit
  0.
- `baseline.py --check 883d150`: the two lines of "The warnings", exit 1.
  `style.py --check 883d150`: exit 0. `licences.py` and `layers.py`: no finding, exit 0.
- `covered.py 883d150` and the change: exit 0 in 296 s, its 127 plays `identical`, no line listed: a
  play of the corpus runs line 1424.

**Tested by the acceptance command**, each thing singly. The parts: A the count line of
`converge.py Game/src/player.c` (`grep -x`), B the two `grep -x` of `tests/frame-status.txt`, C the
Clang build and its three tests of `selfframes`, D `converge.py --check`, E
`tools/trace/status.py --check` and `tools/frame/status.py --check`, F the build and the tests of
`build`. Each break is one change made alone on the change and undone; the coordinator made each on
2026-12-27.

- The line reads inside the table (step 1): the tree's line put back. A fails and prints
  `Game/src/player.c: 11 not allowed, 20 allowed`. Of F, run alone on that build: `frames_1.5/demo1`
  fails with `1.5/demo1: first difference at frame 163, tic 492: indexes` and `exeframe_1.5/demo1`
  with `status.py: tests/frame-status.txt has equal for 1.5/demo1 1800, the port gives indexes`. Of
  C: `frames_1.5/demo1` fails in `build-clang` with
  `1.5/demo1: first difference at frame 163, tic 492: indexes`.
- The two frames are `equal` in the file (step 4), one break per line: `1.5/demo1 1800 equal`
  written `indexes`, the first `grep -x` of B exits 1, and of F `exeframe_1.5/demo1` fails with
  `status.py: tests/frame-status.txt has indexes for 1.5/demo1 1800, the port gives equal`;
  `1.5/demo1 2600 equal` written `indexes`, the second `grep -x` exits 1, and `exeframe_1.5/demo1`
  fails with
  `status.py: tests/frame-status.txt has indexes for 1.5/demo1 2600, the port gives equal`.
- The self frames are those of the change (step 3): `tests/selfframes/1.5/demo1.txt` as `883d150`
  has it. Of F `frames_1.5/demo1` fails with
  `1.5/demo1: first difference at frame 163, tic 492: indexes`, and of C the same test fails in
  `build-clang` with `1.5/demo1: first difference at frame 163, tic 492: indexes`.
- The committed count (step 2): `converge.json` with `player.c` 11 for 10. A passes; D fails and
  prints `Game/src/player.c: 10 not allowed, committed 11`, exit 1.

**Not tested by it**:

- The frames between those the lists name: `tests/frames.txt` holds 76 tics of `1.5/demo1` against
  the EXE, and the self frames hold every third tic against the port itself. Of the 23 self frames
  that move, two tics have a frame of the EXE beside them (1800, and 2600 between 2598 and 2601).
- The warning: `baseline.py` is not in the command ("The warnings").
- E: `tools/trace/status.py --check` reads nothing this issue changes, and
  `tools/frame/status.py --check` holds the shape of `tests/frame-status.txt`, not its statuses: it
  passes with either line written `indexes`.
- `build-uchar` and `build-mingw`: the command builds neither. The 8 corpus lines of 1.4 and 1.3D:
  no tool of the tree plays them, and this text claims nothing of those EXEs.
- That no trace moves: the trace tests of F pass before and after, and no break of this text makes
  one fail: the line writes no state.
- `1.5/demo2` and `1.5/demo3`: no frame of theirs moves, so their tests tell nothing of this change.

**Not here**: the four lines of `displaymasks` that draw the scuba mask (`G/player.c:1227`, `1228`,
`1232`, `1233`), which also have parentheses the source has not: M5-20, which first needs a play
that draws the mask. `tiles[].dim.height` for `tilesizy[]` and the other hunks of `player.c`
(M3-20). The self frames in the cross build (M5-19).

**Decided by the coordinator**, 2026-12-27; the owner may overturn each.

- This issue had the launcher line and the four mask lines. It keeps the first, which two frames of
  the EXE prove; the mask lines are M5-20's, because no frame of the lists draws the mask.
- The command reads the two status lines with `grep -x` and does not run
  `tools/frame/status.py --improved origin/master`: that exits 1 once the change is on `master`. The
  pull request shows `--improved` with the base of its branch.
- The command makes `build-clang` (`cmake -B build-clang -S . -DCMAKE_C_COMPILER=clang`, as M3-01's
  command made it): that the two compilers draw the same is half of what the change is for.

**Sentences elsewhere it overtakes**: `docs/backlog/SKEPTIC.md` says that with Clang
`frames_1.5/demo1` stops at its first difference on `master` and that a review of drawing code says
so under "Not checked" until this issue is merged; M5-18 ("Which open work moves what this text
names") says this issue changes five lines of `demo1.txt`: it changes 23, and the five tics at which
the Clang build drew otherwise (492, 738, 1197, 1875, 2490) are among them.

**Started on the `master` that first holds this paragraph**, 2026-12-27; its files outside `docs/`
are those of `883d150`.

**Seen by its review** (pull request 258 on the head `362b1ea`, accepted and merged as `97763d7`),
2026-12-27: nothing against the change. The command by the coordinator on `master` at `97763d7`:
exit 0 once, in 223 seconds, with `Game/src/player.c: 10 not allowed, 20 allowed`,
`100% tests passed out of 3`, `converge.py: the counts of tools/check/converge.json hold` and
`100% tests passed out of 184`; `git status` clean and `TMPDIR` empty after it.

- Five breaks between two controls and one by hand from a clean tree, none survives, each with the
  line this text gives. For the first break the review ran the two tests of F that this text names,
  alone.
- On the base the command stops at its first `grep -x` (exit 1 in 35 s), `frames_1.5/demo1` fails in
  `build-clang` at frame 163, and `tools/frame/port.py 1.5/demo1 1800` and `2600` say
  `differs: indexes`. On the head: exit 0 in 304 s and 219 s, `1.5/demo1: equal 25 of 76 frames`,
  both frames `equal` with the GCC and with the Clang build, and `tools/frame/status.py --improved`
  on the base prints nothing and exits 0.
- The 127 traces the port writes are the same bytes on the base and on the head. `build-clang` and
  `build-uchar` 178 of 178 with `selfframes` and `exeframe` 3 of 3 each, `build-mingw` under Wine
  169 of 169 and `exeframe` 3 of 3. `covered.py`: exit 0, 127 plays, no line. `baseline.py --check`
  on the base: exit 1 with the one line this text gives; the one warning more is the `-Wparentheses`
  of `Game/src/player.c:1424:65`.
- `master` moved with code before the verdict (pull request 257): the review made the merged tree
  again and ran the command in it, exit 0 with 184 tests on each of the two.
- Two notes. The pull request's text says `Game/src/player.c` has no preprocessor line before 1424;
  line 29 is an `#include`, and no conditional line stands before 1424, which is what the claim
  needs. The docstring of `tools/check/covered.py` says its `BASE HEAD` form plays the shipped demos
  and "each replay that tests/corpus-status.txt calls equal": it plays the four `own/` lines the
  file calls `equal` too (127 plays, the number this text gives). The sentence is owned by nothing
  yet: the next issue that changes `tools/check/covered.py` takes it.
- Not checked by the review: the EXE and its emulator (the EXE's side of the two frames is
  `tests/frames/1.5/demo1.txt` as committed); the base in `build-uchar` and `build-mingw`; the
  frames between those the lists name.

## M5-04 Floor and ceiling spans as the assembly draws them

- Kind: drawing
- Depends: M5-02
- Traces: unchanged: `hlineasm4` writes pixels of the frame and nothing a tic reads; 129 traces of the port identical before and after on the drafting agent's spike
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && test "$(grep -cxF -e "1.5/demo1 1260 equal" -e "1.5/demo1 1460 equal" -e "1.5/demo1 1540 equal" -e "1.5/demo1 1580 equal" -e "1.5/demo1 1740 equal" -e "1.5/demo1 1860 equal" -e "1.5/demo1 1900 equal" -e "1.5/demo1 1980 equal" -e "1.5/demo1 2000 equal" -e "1.5/demo1 2020 equal" -e "1.5/demo1 2060 equal" -e "1.5/demo1 2140 equal" -e "1.5/demo1 2180 equal" -e "1.5/demo1 2260 equal" -e "1.5/demo1 2300 equal" -e "1.5/demo1 2340 equal" -e "1.5/demo1 2380 equal" -e "1.5/demo1 2500 equal" -e "1.5/demo2 1000 equal" -e "1.5/demo3 1800 equal" tests/frame-status.txt)" = 20 && python3 -B tools/trace/status.py --check && python3 -B tools/frame/status.py --check && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `hlineasm4` draws each floor and ceiling span as the assembly of the 1.5 EXE does: exact
texture coordinates for a span of 8 pixels or fewer and for the first pixels of a longer one, until
its address is 3 modulo 4; packed coordinates after them. Twenty frames of the corpus become equal
to the EXE's.

This issue is for the author who has read AGENTS.md and this text and nothing else. A drafting agent
read the routine, wrote a spike on `36d1981` and measured on 2026-12-27 and 28. The coordinator read
that code against `A.ASM` and the three EXEs, changed names, comments and three constants in it and
no value it computes, and ran the result on `36d1981` ("Measured by the coordinator"): the code of
"The change" is that result. `E/` is `Engine/src/`. A `RECON:` line of `A_MASM/A.ASM`, `ENGINE.C` or
`CACHE1D.C` is a line of `build/refs/recon-build` after `sh tools/check/fetch_refs.sh`. Line numbers
are those of `36d1981`.

**What the tree has**, at `36d1981`.

- `E/draw.c:55` is `hlineasm4`, under the comments of 53-54; the function ends at 85. It draws
  `numPixels+1` pixels from `dest` leftwards, each with exact coordinates: the texel index is
  `i5 >> (32-xbits)` followed by `ybits` bits of `i4` (the macro `shld`, `E/draw.c:19`), then
  `i5 -= asm1` and `i4 -= asm2`.
- `xbits`, `ybits` and the texture are `machxbits_al`, `bitsSetup` and `textureSetup`
  (`E/draw.c:41-43`), set by `sethlinesizes` (44) from `picsiz[]`, whose two halves are 1 to 15
  (`RECON: ENGINE.C:4240-4245`). The prototype is `E/draw.h:32`.
- Its callers: `hline` (`E/engine.c:680`), after `if (xl > xr) return;`, and `fillpolygon`
  (`E/engine.c:8344`), after `if (x1 > x2) continue;` and through a cast of an `int32_t`, the scope
  of M5-15. The count is 1 or more from both. Neither changes here.
- `frameplace` is declared in `E/display.h:29` and set at `E/display.c:128`, in `setviewtotile`
  (`E/tiles.c:42`) and in `setviewback` (`E/engine.c:9051`). `hline` passes
  `ylookup[yp]+xr+frameoffset`, and `frameoffset` is `frameplace+viewoffset` (`E/engine.c:2874`);
  `fillpolygon` passes `ylookup[y]+x2+frameplace` (`E/engine.c:8343`). So `dest - frameplace` is the
  pixel's offset in the buffer that is drawn to.

**What the original does.** `hlineasm4` of `A.ASM`: `RECON: A_MASM/A.ASM:140-367`, in each `IF` the
branch `LIBVER_BUILDREV GE 19960319`. `build/refs/recon-build/README.md:17` names the object that
1.4 and 1.5 link; the EXE decides the branch. The coordinator disassembled the routine, 128
instructions in 0x1e5 bytes, at EXE 1.5 0xb5720, EXE 1.4 0xb45b0 and EXE 1.3D 0xa9070 (registered):
they are the instructions of that branch, and the three listings are the same once the addresses
they name are masked. The drafting agent compared the whole of A.OBJ in the three EXEs with
relocated words masked: 0x1795 bytes are identical in 1.5 and 1.4; 1.3D's object ends after 0x1719
bytes, identical to the others, and lacks only the last block of `A.ASM` (2190-2246), which holds no
routine of this issue. The registers (`RECON: ENGINE.C:341`, `3499-3504`): `eax` the count less one,
`ebx` the second argument, `ecx` the shade, `edx` y, `esi` x, `edi` the address.

1. `lea ebp, [eax+1]` (143): the count. `cmp ebp, 8; jle shorthline` (149-150, EXE 1.5 0xb5724): a
   span of 8 pixels or fewer is drawn by `shorthline` (349-364, EXE 1.5 0xb58d4), exact throughout,
   as the tree draws every span: `shr eax, 32-xbits` then `shld eax, edx, ybits` make the index (the
   counts are patched by `sethlinesizes`, `A.ASM:34-56`), then `sub esi, _asm1` and
   `sub edx, _asm2`.
2. `test edi, 1; jnz skipthe1byte` (152-153, EXE 1.5 0xb572d): when the address is even, one exact
   pixel first (156-171, EXE 1.5 0xb5735). `test edi, 2; jnz skipthe2byte` (179-180, EXE 1.5
   0xb575a): when the address is then 1 modulo 4, two exact pixels (183-213), the first at the
   higher address. The next pixel is at 3 modulo 4, the last byte of a dword. So 0 to 3 pixels are
   exact: none for a span that starts at 3 modulo 4, three for one that starts at 2.
3. The packed set-up (222-252, EXE 1.5 0xb57ae): x becomes `x << xbits`, and the low byte of y is
   replaced by the low byte of `x >> (32-xbits)`, the integer bits of x (`mov dl, al`). With the top
   bit of `ebx` clear the steps are made now (237-249): `step_x = rol(asm1, xbits)`, and `step_y` is
   `asm2` with its low byte replaced by the low byte of `step_x`.
4. The loop (258-331, EXE 1.5 0xb5812): the index is `rol(y, ybits) & mask`, with
   `mask = 0xffffffff >> ((-xbits-ybits) & 31)` set by `sethlinesizes` (`A.ASM:69-76`); then
   `sub esi, step_x` and `sbb edx, step_y`: y takes the borrow of x. y and its step have lost their
   low 8 bits, and each borrow out of the low byte takes 256 from y.
5. The loop makes four pixels, then `sub ebp, 4; jnc prebeginhline64` (328-331): with 4 or more left
   before them it writes the four as one dword (256) and goes on; else it writes two and one of them
   by the two low bits of the count (334-344). It writes the count's pixels and no other, each once,
   and reads 1 to 4 texels more than it writes. No pixel depends on the order of the writes.
6. `ebx` (233-235, `add ebx, ebx; jc beginhline64`): with its top bit set the steps that
   `setuphlineasm4` made from its two arguments are kept (`A.ASM:117-128`: the same two values).
   `hline` passes 0 (`RECON: ENGINE.C:3499`). `fillpolygon` passes -1 (`10389`) after
   `setuphlineasm4(asm1,asm2)` (`10316`); `sethlinesizes` and the stores of `asm1` and `asm2` come
   before its call (`9840`, `9850-9851`, `9857`) and none between. Its second call (`10027`) has
   `globalpolytype` 1 or 2 (`9990`) and does not reach `hlineasm4` (`10342`). Both callers give the
   same steps; the tree has no second argument and needs none.

The address is the pixel's in the DOS frame buffer. For 1.5 at 320x200 the buffer is at 0x18c8038
(`docs/evidence/README.md`, 1c, "Pixel comparison", cause 2), a multiple of 4; 1.3D's is at 0x4ac038
there. The original passes the same sums as the tree (`RECON: ENGINE.C:3504`, `643`, `651`,
`10387`). A tile drawn to through `setviewtotile` (`RECON: ENGINE.C:10824`,
`frameplace = waloff[tilenume]`) is a cache block, at a multiple of 16 (`RECON: CACHE1D.C:98`,
`ENGINE.C:4235`), so its two low bits are those of the same offset from a multiple of 4.

**The change.** Files: `Engine/src/draw.c`, `tests/frame-status.txt`,
`tests/selfframes/1.5/demo1.txt`, `demo2.txt`, `demo3.txt`. No other file.

1. `E/draw.c:9`: after `#include "platform.h"` comes the new line `#include "plat_types.h"`.
2. `E/draw.c:53-85`, the two comment lines and the function, are replaced by the 128 lines below,
   word for word: each bullet is one line, with spaces and no tab. Line 86, empty, stays.

   - `// hlineasm4 of A.ASM (RECON: A_MASM/A.ASM:140-367, the branch LIBVER_BUILDREV GE 19960319;`
   - `// EXE 1.5 0xb5720, and the same instructions in 1.4 at 0xb45b0 and in 1.3D at 0xa9070).`
   - `// A span of up to 8 pixels is exact. A longer one is exact until its address is 3 modulo`
   - `// 4 (0 to 3 pixels); from there x keeps its integer bits in the low byte of y, so y and`
   - `// its step lose their low 8 bits and every borrow out of that byte takes 256 from y.`
   - (an empty line)
   - `// The frame buffer's address in the 1.5 EXE at 320x200 (docs/evidence/README.md, 1c,`
   - `// cause 2). A tile drawn to through setviewtotile starts at a multiple of 16 (RECON:`
   - `// CACHE1D.C:98, ENGINE.C:4235): its low two bits, all hlineasm4 reads, are these too.`
   - `#define DOS_FRAMEPLACE 0x18c8038u`
   - (an empty line)
   - `// The longest span that is exact throughout: cmp ebp, 8 (EXE 1.5 0xb5724).`
   - `#define HLINE_EXACT_MAX 8`
   - (an empty line)
   - `// The low byte of a register.`
   - `#define LOW_BYTE 0xffu`
   - (an empty line)
   - `extern u8 *frameplace;`
   - (an empty line)
   - `// The registers esi (x) and edx (y) of hlineasm4.`
   - `typedef struct {`
   - `    u32 x;`
   - `    u32 y;`
   - `} hline_pos;`
   - (an empty line)
   - `// rol of the EXE: the count is taken modulo 32, and 0 leaves the value.`
   - `static u32 rol32(u32 value, u32 count)`
   - `{`
   - `    u32 n = count & 31u;`
   - (an empty line)
   - `    if (n == 0) {`
   - `        return value;`
   - `    }`
   - `    return (value << n) | (value >> (32u - n));`
   - `}`
   - (an empty line)
   - `// The DOS address of a pixel: the EXE's frame buffer plus the pixel's offset in this one.`
   - `static u32 hline_dos_address(const u8 *pixel)`
   - `{`
   - `    i64 offset = pixel - frameplace;`
   - (an empty line)
   - `    assert(offset >= 0);`
   - `    assert(offset <= UINT32_MAX);`
   - `    return DOS_FRAMEPLACE + (u32)offset;`
   - `}`
   - (an empty line)
   - `// One pixel with exact coordinates: shr eax, 32-xbits then shld eax, edx, ybits`
   - `// (EXE 1.5 0xb5735). x and y then step by asm1 and asm2.`
   - `static void hline_exact(hline_pos *pos, u8 *pixel, u32 palette_row)`
   - `{`
   - `    u32 xbits = machxbits_al & 31u;`
   - `    u32 ybits = bitsSetup & 31u;`
   - `    u32 index = pos->x >> ((32u - xbits) & 31u);`
   - (an empty line)
   - `    // shld by 0 leaves eax as it is; a shift by 32 is not defined here.`
   - `    if (ybits != 0) {`
   - `        index = (index << ybits) | (pos->y >> (32u - ybits));`
   - `    }`
   - `    *pixel = globalpalwritten[palette_row | textureSetup[index]];`
   - (an empty line)
   - `    pos->x -= (u32)asm1;`
   - `    pos->y -= (u32)asm2;`
   - `}`
   - (an empty line)
   - `// The pixels from an address that is 3 modulo 4 leftwards (EXE 1.5 0xb57ae-0xb58d2).`
   - `// x keeps its fraction shifted up by xbits; its integer bits replace the low byte of y.`
   - `// The steps are built the same way, and y takes the borrow of x. The EXE writes four`
   - `// pixels at a time; the order of the writes changes no pixel, so they go one by one.`
   - `static void hline_packed(hline_pos pos, u8 *pixel, i32 count, u32 palette_row)`
   - `{`
   - `    u32 xbits = machxbits_al & 31u;`
   - `    u32 ybits = bitsSetup & 31u;`
   - `    u32 x = pos.x << xbits;`
   - `    u32 y = (pos.y & ~LOW_BYTE) | ((pos.x >> ((32u - xbits) & 31u)) & LOW_BYTE);`
   - `    u32 step_x = rol32((u32)asm1, xbits);`
   - `    u32 step_y = ((u32)asm2 & ~LOW_BYTE) | (step_x & LOW_BYTE);`
   - `    u32 mask = UINT32_MAX >> ((0u - xbits - ybits) & 31u);`
   - (an empty line)
   - `    for (i32 i = 0; i < count; i++) {`
   - `        u32 borrow = x < step_x;`
   - `        u32 index = rol32(y, ybits) & mask;`
   - (an empty line)
   - `        *(pixel - i) = globalpalwritten[palette_row | textureSetup[index]];`
   - `        x -= step_x;`
   - `        y = y - step_y - borrow;`
   - `    }`
   - `}`
   - (an empty line)
   - `// Draws count_less_1+1 pixels of a floor or ceiling row from dest leftwards. The EXE's`
   - `// second argument (ebx) is not taken: 0 from hline, -1 from fillpolygon, it only chooses`
   - `// whether the steps come from asm1 and asm2 now or from setuphlineasm4, which fillpolygon`
   - `// calls with the same asm1 and asm2 (RECON: ENGINE.C:3499, 10316, 10389).`
   - `void hlineasm4(i32 count_less_1, i32 shade, u32 y, u32 x, u8 *dest)`
   - `{`
   - `    hline_pos pos = {0};`
   - `    i32 count = count_less_1 + 1;`
   - `    u32 palette_row = (u32)shade & ~LOW_BYTE;`
   - (an empty line)
   - `    pos.x = x;`
   - `    pos.y = y;`
   - `    if (!RENDER_DRAW_CEILING_AND_FLOOR) {`
   - `        return;`
   - `    }`
   - (an empty line)
   - `    // A short span is exact throughout (EXE 1.5 0xb5724, 0xb58d4).`
   - `    if (count <= HLINE_EXACT_MAX) {`
   - `        for (i32 i = 0; i < count; i++) {`
   - `            hline_exact(&pos, dest - i, palette_row);`
   - `        }`
   - `        return;`
   - `    }`
   - (an empty line)
   - `    // One exact pixel when the DOS address is even, then two when it is 1 modulo 4`
   - `    // (EXE 1.5 0xb572d, 0xb575a): the next pixel is then 3 modulo 4.`
   - `    if ((hline_dos_address(dest) & 1u) == 0) {`
   - `        hline_exact(&pos, dest, palette_row);`
   - `        dest -= 1;`
   - `        count -= 1;`
   - `    }`
   - `    if ((hline_dos_address(dest) & 2u) == 0) {`
   - `        hline_exact(&pos, dest, palette_row);`
   - `        hline_exact(&pos, dest - 1, palette_row);`
   - `        dest -= 2;`
   - `        count -= 2;`
   - `    }`
   - (an empty line)
   - `    hline_packed(pos, dest, count, palette_row);`
   - `}`

3. After a build, `tests/frame-status.txt` is written by
   `python3 -B tools/frame/status.py --write --exe build/duke3d`, and the three self frame files by
   `python3 -B tools/frame/selfframes.py 1.5/demo1 --exe build/duke3d --write` and the same for
   `1.5/demo2` and `1.5/demo3`. In the first, 20 lines go from `indexes` to `equal`, the twenty of
   the command, and no other line changes; in the others 440, 147 and 382 lines change, in INDEXES
   alone.
4. Not changed: `E/draw.h` (the prototype of line 32 holds: `i32`, `u32` and `u8` are the types it
   names), `E/engine.c`, `sethlinesizes` and the other routines of `E/draw.c`, and the macros of
   `E/draw.c:18-19`, which the file uses further down.

**The proof** (AGENTS.md section 5, drawing code: the frame test on the frames named). The frames
are the twenty of the command: each line goes from `indexes` to `equal`, and no other line of
`tests/frame-status.txt` changes. The pull request shows, with output and exit status: the
acceptance command on its base (it fails at its `test`) and on its head;
`python3 -B tools/frame/status.py --improved BASE`;
`python3 -B tools/check/baseline.py --check BASE` and
`python3 -B tools/check/style.py --check BASE`; `git diff --stat BASE -- tests`; the traces of the
port on BASE and on HEAD, kept by `DN3D_KEEP_TRACES=DIR` in the environment of the command's
`ctest`, then `diff -r` of the two directories; the lines of `A.ASM` beside each step of the code;
the tests of `build-clang`, `build-uchar` and `build-mingw`, once each on the head.

**Measured by the drafting agent**, 2026-12-27 and 28, GCC 16.2.1 and Clang 23.1.7, the game files,
no emulator, `LC_ALL=C`, `nice -n 19`, other agents building and playing, on local commits of
`36d1981` that are never pushed. Its spike draws what the code of "The change" draws: the two differ
in names, comments and the three constants, and the test files they write are the same bytes
(coordinator).

- The command on `36d1981`, `build` made: exit 1 in 1 s; it stops at its `test`, the twenty lines
  being `indexes` there. On the spike: exit 0 in 171 s, `100% tests passed out of 194`.
- The trace tests: `ctest -L "retail|replay|own|unit|selfframes|exeframe"` with `DN3D_KEEP_TRACES`
  on `36d1981` and on the spike; `diff -r` of the two trace directories, 129 files each, exit 0.
- On the spike: `tools/frame/status.py --improved 36d1981` exit 0, no output;
  `style.py --check 36d1981`, `baseline.py --check 36d1981`, `layers.py` (118 files), `licences.py`
  (404 files), `converge.py --check` and `tools/backlog/check.py` exit 0.
- `build-clang` and `build-uchar` (`-DCMAKE_C_FLAGS=-funsigned-char`) on the spike:
  `ctest -L "unit|retail|replay|own"` exit 0, 187 of 187, in 139 s and 184 s; `-L "^exeframe$"` 4 of
  4 and `-L "^selfframes$"` 3 of 3 in each: Clang gives the self frames GCC wrote.
- The three routines of M5-04 to M5-06 tried one by one and together, by `status.py --write` on each
  local commit: of the 96 frames, 37 are equal on `36d1981`, 57 with this change, 92 with this and
  M5-05, 96 with the three; no frame is worse in any of the seven combinations (coordinator, on the
  agent's seven status files), and the twenty of this issue stay equal in each that holds it.
- Not run: `build-mingw`, `covered.py` (`E/draw.c` is no file of `tools/check/simfiles.txt`).

**Measured by the coordinator**, 2026-12-28, GCC 16.2.1 and Clang 23.1.7, the game files,
`LC_ALL=C`, `nice -n 19`, `TMPDIR` a plain path, a load average of 4 to 14, on `ff3ce28` (`master`,
whose files outside `docs/` are those of `36d1981`) and on a local commit of it, never pushed, that
holds the change as "The change" gives it.

- The command on `ff3ce28`, from a tree with no `build`: exit 1 in 31 s; it builds and stops at its
  `test`. On the trial: exit 0 in 226 s, `100% tests passed out of 194`; the tree clean and `TMPDIR`
  empty after it.
- `git diff --numstat` of the trial: `Engine/src/draw.c` 124 and 28, `tests/frame-status.txt` 20 and
  20, `tests/selfframes/1.5/demo1.txt` 440 and 440, `demo2.txt` 147 and 147, `demo3.txt` 382 and
  382. The four files under `tests` are the bytes the drafting agent's spike wrote: `git diff` of
  the two commits over `tests` prints nothing. `tests/frame-status.txt` has 57 lines `equal` there.
- On the trial, each exit 0: `tools/frame/status.py --improved ff3ce28`, no output;
  `style.py --check ff3ce28`, `style: not worse than` and the hash; `baseline.py --check ff3ce28`,
  `baseline: not worse than ff3ce28`; `layers.py`, `layers: no finding in 118 files`; `licences.py`,
  `licences: no finding in 404 files`. `baseline.py --print` gives `Engine/src/draw.c warnings 117`
  (122 on the base, by the drafting agent). `tools/trace/status.py --improved ff3ce28`: exit 1,
  `status.py: no line better than in ff3ce28`, as for every change that leaves the traces.
- GCC and Clang with `-std=c17 -Wall -Wextra -Wpedantic -Wconversion -fsyntax-only` on the trial's
  `E/draw.c`: no warning on its lines 54 to 181, the new ones.
- `covered.py ff3ce28 HEAD` on the trial: exit 0 in 294 s, 129 plays `identical`, no changed line
  named: `E/draw.c` is no file of `tools/check/simfiles.txt`, so the tool counts none of its lines.
- Not run by the coordinator: `build-clang`, `build-uchar`, `build-mingw`, the kept traces,
  `converge.py --check`.

**Tested by the acceptance command**, each break alone on the coordinator's trial, judged by the
seven frame tests of the command (`cmake --build build -j8`, then
`ctest --test-dir build -L "selfframes|exeframe" -j8 --no-tests=error --output-on-failure`) and
undone. The seven are `exeframe_1.5/demo1`, `demo2` and `demo3`, `exeframe_own/scuba`, and
`frames_1.5/demo1`, `demo2` and `demo3`; before the first break and after the last they pass,
`100% tests passed out of 7`. Each break is one change in `E/draw.c`:

| Break | Tests that fail, of 7 | Lines it prints |
|---|---|---|
| `HLINE_EXACT_MAX` 0 for 8 | 6: all but `exeframe_own/scuba` | the port stops early: `equal for 126 tics, then lengths differ: 2706 vs 126` and three like it; `status.py: tests/frame-status.txt has equal for 1.5/demo2 200, the port gives indexes`; `1.5/demo2: first difference at frame 1, tic 6: indexes` |
| `y = y - step_y;` for `y = y - step_y - borrow;` | 7 | `status.py: tests/frame-status.txt has equal for own/scuba 220, the port gives indexes`, the like for `1.5/demo1 180`, `1.5/demo3 1800` and `1.5/demo2 200`; `1.5/demo1: first difference at frame 7, tic 24: indexes`, `1.5/demo3` frame 0, tic 3, `1.5/demo2` frame 1, tic 6 |
| `i < (count & ~3)` for `i < count` in `hline_packed` | 7 | the same lines |
| `0u` for `(step_x & LOW_BYTE)` in `step_y` | 7 | the same, but `1.5/demo2` frame 2, tic 9 |
| the two calls of `hline_exact` of the second address test in the other order, `dest - 1` first | 7 | the same, but `own/scuba 250` |
| `== 2` for `== 0` in the first address test: no exact pixel at an even address | 3: the three `frames_` | `1.5/demo1: first difference at frame 8, tic 27: indexes`, `1.5/demo3` frame 51, tic 156, `1.5/demo2` frame 114, tic 345 |
| `== 1` for `== 0` in the second: no two exact pixels at 1 modulo 4 | 3: the three `frames_` | `1.5/demo1` frame 14, tic 45, `1.5/demo3` frame 51, tic 156, `1.5/demo2` frame 316, tic 951 |
| `DOS_FRAMEPLACE` 0x18c8039u | 3: the three `frames_` | as for the first address test |

**Not tested by it**:

- The alignment, the last three rows, is held by the port's own checksums alone: each fails the
  three `frames_` tests and none of the four `exeframe_` tests. With M5-05 and M5-06 applied too,
  `status.py --write` gives the same 96 lines `equal` with each of them, with `DOS_FRAMEPLACE`
  0x18c803a and with a short span of 7 (the drafting agent, on its trial of the three). No frame of
  `tests/frames.txt` decides the alignment; the reading of step 2 does, and M5-25 asks for a frame.
- The address taken from the host pointer, `return (u32)(uptr)pixel;`: the seven pass (tried). The
  host buffer has the two low bits of 0x18c8038 on this machine; the diff shows that the address is
  not read from it.
- The mask `& LOW_BYTE` on the integer bits of x in `hline_packed`: without it the seven pass
  (tried). It matters for `xbits` over 8, a texture wider than 256 pixels, which no frame of the
  corpus draws through this routine.
- The guard `if (ybits != 0)` taken away, the count written `(32u - ybits) & 31u`: the seven pass
  (tried); `picsiz[]` gives no 0. The like guard of `rol32`: not tried.
- The words of the comments, the names, and the two assertions, which no frame makes fail: read in
  the diff.
- The `ebx` argument: no frame can show it (step 6).
- Other screen sizes and other versions: the frames of `tests/frames.txt` are 1.5 at 320x200.

**Not here**:

- `vlineasm4`: M5-05. `qinterpolatedown16short`: M5-06. With this change alone 57 of the 96 frames
  are equal; with the three, all 96 (the drafting agent).
- The cast of `fillpolygon` (`E/engine.c:8344`): M5-15. The text of `hline` and of `fillpolygon`
  against the source: M5-23.
- A frame of the EXE that tells where a span starts in the frame buffer: M5-25.
- The frame buffer address of 1.4, and of every version at another screen size: no measurement holds
  them. `DOS_FRAMEPLACE` is read for its two low bits alone.
- The reads of the original past the pixels it writes (step 5), and an index past a tile: M5-07.

**Decided by the coordinator**, 2026-12-28; the owner may overturn each:

- The second argument of the EXE's routine (`ebx`) is not added: both callers give the steps it
  would choose between (step 6 of "What the original does").
- The two assertions of `hline_dos_address` stay. The function is the port's own, and they say where
  a host pointer lies in the host's buffer, which both callers make so; where one failed the port
  would have written outside its buffer already. AGENTS.md section 7 speaks of assertions in
  original code.
- The alignment is taken on the reading of `A.ASM` and of the EXE, the address of evidence 1c and
  the port's own self frames: no frame of `tests/frames.txt` decides it ("Not tested by it"). M5-25
  asks for frames that do.
- `frameplace` is declared in `E/draw.c` with `extern`, as `asm1` to `asm4` are (`E/draw.c:36-39`).
  `E/display.h`, which declares it, defines variables too and is not included.
- The parameters are named for what the EXE's registers hold (`count_less_1`, `y`, `x`); the
  prototype of `E/draw.h:32` names none. The 8 of `cmp ebp, 8` and the byte mask have names
  (`HLINE_EXACT_MAX`, `LOW_BYTE`).
- The guards for a rotation or a shift by 0 stay, though `picsiz[]` gives no such count: `shld` and
  `rol` by 0 leave the register, and a shift by 32 is not defined in C (AGENTS.md section 4,
  priority 4).

Started on the `master` that first holds this paragraph, 2026-12-28; its files outside `docs/` are
those of `36d1981`.

Settled from what its author raised (pull request 294), before its review: the first row of the
table of breaks lacked one line the break prints,
`1.5/demo2: first difference at frame 1, tic 6: indexes`; the row has it now.

**Seen by its review** (pull request 294 on the head `11d70c8`, accepted and merged as `ec2a072`),
2026-12-28: nothing against the change. The command by the coordinator on `master` at `ec2a072`:
exit 0 in 203 s, `100% tests passed out of 194`, 57 lines `equal` in `tests/frame-status.txt`, the
tree clean after it.

- By script: lines 54 to 181 of `Engine/src/draw.c` on the head are the 128 bullets of step 2 byte
  for byte; `tests/frame-status.txt` has the twenty frames `indexes` on the base and `equal` on the
  head, and no other line differs; each changed line of the three self frame files differs from the
  base's line of the same tic in INDEXES alone.
- `status.py --write --exe build/duke3d` and `selfframes.py 1.5/demoN --exe build/duke3d --write`
  for the three demos, on the head's build, leave `git status --porcelain` empty: the committed
  files are what the port gives.
- Eight breaks and no survivor, each with the count and the lines of the table; `y = y - step_y;`
  again by hand through the whole command (exit 8, 7 of 194 fail). The three changes marked
  "(tried)" pass the seven tests, as this text says.
- `A.ASM:140-367` read beside the 128 lines, with `sethlinesizes` (34-78) and `setuphlineasm4`
  (117-128), in each `IF` the branch `GE 19960319`. By `ledis.py`: 128 instructions in 0x1e5 bytes
  at EXE 1.5 0xb5720, 1.4 0xb45b0 and 1.3D 0xa9070, the three listings the same with the addresses
  masked.
- 129 traces kept on the base, on the head and in `merged`: the same bytes. `covered.py` with the
  base and the head: exit 0 in 434 s, no changed line named.
- In `merged` (the head on `198f2d1`) the command passes and `converge.py Engine/src/engine.c` ends
  `Engine/src/engine.c: 53 not allowed, 32 allowed`.
- Notes on this text and on the code it gives. The comment line `Engine/src/draw.c:120`, "The steps
  are built the same way", holds for the layout (the fraction shifted up by `xbits`, the integer
  bits in the low byte of the y step) and not for the operations: x is `pos.x << xbits` and its step
  is `rol32((u32)asm1, xbits)`, so the step keeps the integer bits of `asm1` in its low `xbits`
  bits, and for `xbits` under 8 the low byte of the y step also holds the lowest `8 - xbits` bits of
  `asm1`. With the step built as x is, 6 of the 7 frame tests fail: the code is right and the
  sentence is not. M5-05 gives the comment its words.
- The comment cites 0xb5735 for the exact pixel: that is the `mov eax, esi` that opens it, and the
  `shr` is at 0xb5737.
- The port reads each texel after it has written the pixels before it; the EXE reads two or four
  texels and then writes them. A pixel can differ only where the texture of a span is the tile being
  drawn to (`setviewtotile`); "the order of the writes changes no pixel" holds everywhere else. Not
  looked into: M5-07 has it.


## M5-05 Wall columns four at a time, aligned on the DOS address

- Kind: drawing
- Depends: M5-04
- Traces: unchanged: `vlineasm4` and the alignment of `wallscan` and `maskwallscan` choose pixels of the frame and nothing a tic reads; 129 traces of the port identical before and after on the coordinator's trial
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && test "$(grep -cxF -e "1.5/demo1 20 equal" -e "1.5/demo1 60 equal" -e "1.5/demo1 100 equal" -e "1.5/demo1 140 equal" -e "1.5/demo1 200 equal" -e "1.5/demo1 220 equal" -e "1.5/demo1 300 equal" -e "1.5/demo1 340 equal" -e "1.5/demo1 380 equal" -e "1.5/demo1 420 equal" -e "1.5/demo1 460 equal" -e "1.5/demo1 500 equal" -e "1.5/demo1 540 equal" -e "1.5/demo1 580 equal" -e "1.5/demo1 600 equal" -e "1.5/demo1 660 equal" -e "1.5/demo1 740 equal" -e "1.5/demo1 780 equal" -e "1.5/demo1 820 equal" -e "1.5/demo1 860 equal" -e "1.5/demo1 900 equal" -e "1.5/demo1 940 equal" -e "1.5/demo1 980 equal" -e "1.5/demo1 1060 equal" -e "1.5/demo1 1100 equal" -e "1.5/demo1 1140 equal" -e "1.5/demo1 1180 equal" -e "1.5/demo1 1220 equal" -e "1.5/demo1 2460 equal" -e "1.5/demo2 1400 equal" -e "1.5/demo2 1800 equal" -e "1.5/demo3 200 equal" -e "1.5/demo3 600 equal" -e "1.5/demo3 1000 equal" -e "1.5/demo3 1400 equal" tests/frame-status.txt)" = 35 && python3 -B tools/trace/status.py --check && python3 -B tools/frame/status.py --check && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `vlineasm4` draws four wall columns at a time as the assembly of the 1.5 EXE does: four
texture positions packed in three registers, columns 2 and 0 without the low 9 bits of position and
step, columns 3 and 1 with 16 bits of fraction that carry into 2 and 0, and `vplce[]` written back
from that form. `wallscan` and `maskwallscan` choose which columns go four at a time by the two low
bits of the pixel's DOS address, not of a host pointer. Thirty-five frames of the corpus become
equal to the EXE's. One read stays the tree's: the palette entry of a texel row of 256 or more
(M5-07).

This issue is for the author who has read AGENTS.md and this text and nothing else. A drafting agent
read the routine in `A.ASM` and in the three EXEs, wrote a spike on `ec2a072` (`master` after pull
request 294) and measured it there on 2026-12-28. The coordinator read the routine again in `A.ASM`
and in the 1.5 EXE, made the spike again from the steps of the draft by a script (the same bytes),
changed two things in it (the palette read of `vline_pixel` and the comment over `hline_packed`:
"Decided by the coordinator") and ran the result ("Measured by the coordinator"): the code of "The
change" is that result. `E/` is `Engine/src/`. A `RECON:` line of `A_MASM/A.ASM` or `ENGINE.C` is a
line of `build/refs/recon-build` after `sh tools/check/fetch_refs.sh`. Line numbers are those of
`e668caa`; the lines of `E/draw.c`, `E/draw.h` and `E/engine.c` named here have the same numbers in
`ec2a072`.

**What the tree has**, at `e668caa`.

- `E/draw.c:476-479` is `setupvlineasm`: `mach3_al = (i1&0x1f)`. `E/draw.c:481` is a comment and
  482-511 `vlineasm4(int32_t columnIndex, intptr_t framebuffer)`; 512 and 513 are empty. Each row it
  draws the four columns one by one, each exact: the texel is `bufplce[i][vplce[i] >> mach3_al]`,
  the pixel `palookupoffse[i][texel]`, then `vplce[i] += vince[i]`. Its loop runs while
  `(uint32_t)dest - bytesperline < (uint32_t)dest`, `dest` starting at `-ylookup[columnIndex]` cast
  to a pointer: `columnIndex` is the count of rows.
- The prototype is `E/draw.h:49`; `vplce`, `vince`, `bufplce` and `palookupoffse` are declared at
  `E/draw.h:25-27` and defined at `E/engine.c:198-201`. `bytesperline` is the static of
  `E/draw.c:288`, set by `setBytesPerLine` (289).
- Callers. `wallscan`: `setupvlineasm(globalshiftval)` (`E/engine.c:1261`), the columns before an
  address that is 0 modulo 4 drawn one by one (1268), then per group of four `bufplce[z]`,
  `vince[z]` and `vplce[z]` (1312-1324), `palookupoffse[]` (1330-1342), the tops by `prevlineasm1`
  (1360-1367), `vlineasm4(d4-u4+1, ...)` (1370) and the bottoms from the `vplce[]` that `vlineasm4`
  left (1372-1381). `dorotatesprite`: `setupvlineasm(24L)` (3977) for a tile of 256 rows or fewer
  (3974), and the same pattern with `vlineasm4` at 4044, its address `ylookup[u4]+p` with `p` the
  column `x` from `x1` by fours, no alignment.
- `E/engine.c:1268` is `for(; (x<=x2)&&((x+frameoffset-(uint8_t*)NULL)&3); x++)` and 1458, in
  `maskwallscan`, `for(; (x<=x2)&&((p-(uint8_t*)NULL)&3); x++,p++)`, `p` being `x+frameoffset`
  (1455): both take the two low bits of a host pointer. A search of `E/` for an alignment taken from
  a host pointer finds these two lines and no other (the drafting agent, on `ec2a072`).
- `hline_dos_address` (`E/draw.c:91`, static) gives the DOS address of a pixel from `DOS_FRAMEPLACE`
  (63) and `pixel - frameplace`; `hlineasm4` calls it at 168 and 173.

**What the original does.** `vlineasm4` and `setupvlineasm` of `A.ASM`:
`RECON: A_MASM/A.ASM:653-798` (the `ELSE` of `IF LIBVER_BUILDREV LT 19960319` at 571) and `371-404`
(the `ELSE` at 381); `build/refs/recon-build/MAKEFILE:55-58` assembles `A_MASM/A.ASM` with MASM for
the revisions before the late ones, and `README.md:17` names the 19960501 object that 1.4 and 1.5
link. The drafting agent disassembled `setupvlineasm` at EXE 1.5 0xb5910 (24 instructions) and
`vlineasm4` at EXE 1.5 0xb5b90 (113 instructions with the padding of `ALIGN 16`, to the `ret` at
0xb5d67): they are the instructions of that branch, and the listings at EXE 1.4 0xb47a0 and 0xb4a20
and EXE 1.3D 0xa9260 and 0xa94e0 (registered) are the same instructions of the same lengths once the
immediates and the addresses are masked. The registers (`RECON: ENGINE.C:375`): `ecx` the count,
`edi` the address.

1. `setupvlineasm` (EXE 1.5 0xb5910-0xb596a) patches the shift `al` (`globalshiftval`, 32 less the
   log2 of the tile's height, or 24) into the `shr` of columns 2 and 0 and the `shl` of the
   write-back (0xb5cc5, 0xb5cea, 0xb5d44, 0xb5d49); `-al` into the four `rol` and one `shr`
   (0xb5c22, 0xb5c25, 0xb5c8d, 0xb5c90, 0xb5d52); `al-16` into one `shl` (0xb5d57); and
   `(1 << (-al & 31)) - 1` into the two masks (0xb5cca, 0xb5cfe). The CPU takes each count modulo
   32. Only it writes these places (`A.ASM:373-401`).
2. The steps (`A.ASM:697-721`, EXE 1.5 0xb5bfd-0xb5c62): `vince[3]` and `vince[1]` rotated left by
   `-al`, so their integer bits come lowest; `edx` is the top half of the first plus the top half of
   the second shifted down by 16; `esi` is `vince[2] & 0xfffffe00` plus the low 9 bits of the first,
   `ebp` the same of `vince[0]` and the second. These are patched into the loop: `edx & 0xffff0000`
   (0xb5cd0), `esi` (0xb5cd6), `dl` and `dh` (0xb5d04, 0xb5d0d), `ebp` (0xb5d16). `bufplce[]` and
   `palookupoffse[]` are patched the same way (0xb5bb8-0xb5bf7), the address `ylookup[count] + edi`
   (0xb5b9a), and `edi` becomes `-ylookup[count]`.
3. The positions (`A.ASM:723-739`, EXE 1.5 0xb5c68-0xb5cad) are packed as the steps are.
4. The loop (`A.ASM:747-772`, EXE 1.5 0xb5cc3-0xb5d34). Column 2's index is `esi >> al`, column 3's
   `esi & mask`, column 0's `ebp >> al`, column 1's `ebp & mask`, each taken before the step. The
   step: `add edx` and `adc esi` (0xb5cce, 0xb5cd4), the carry out of column 3's fraction into
   `esi`; `add dl`, `adc dh`, `adc ebp` (0xb5d02, 0xb5d0b, 0xb5d14), a 16-bit add of column 1's
   fraction and its carry into `ebp`. A carry out of `esi` or of `ebp` is lost (the next `add`
   replaces it). The low 9 bits of `esi` and `ebp` hold columns 3 and 1, so a carry out of them goes
   into bit 9 of columns 2 and 0.
5. Each texel is read by `mov cl, [ecx+buf]` and its pixel by `mov cl, [ecx+pal]` (0xb5cda, 0xb5ceb,
   and the like for the other three): the palette is read at the texel plus the index without its
   low byte. For an index under 256 that is the texel alone.
6. The four pixels are one dword at `edi + ylookup[count] + edi0` (0xb5d26), column 0 at the lowest
   address; all four texels are read before it. `add edi, bytesperline` (0xb5d2c, patched by
   `setvlinebpl`, `A.ASM:90`) and `jae` (0xb5d34): the loop ends on the carry of that add, after
   `count` rows where `ylookup[count]` is `count*bytesperline`. A count of 0 would not end;
   `RECON: ENGINE.C:2567` and `9199` call it only when `d4 >= u4`.
7. The write-back (`A.ASM:782-795`, EXE 1.5 0xb5d36-0xb5d60): `vplce[2] = esi` and `vplce[0] = ebp`,
   with the low 9 bits of columns 3 and 1 in them; `vplce[3] = (esi << al) + (edx >> -al)`;
   `vplce[1] = (ebp << al) + ((edx & 0xffff) << (al - 16))`. The callers read them for the bottoms
   (`RECON: ENGINE.C:2570-2573`, `9202-9205`). The routine returns nothing that is read
   (`ENGINE.C:374-375`, `modify [eax ebx ecx edx esi edi]`).
8. No alignment is read by `vlineasm4`: `dorotatesprite` passes `ylookup[u4]+p` with
   `p = x+frameplace`, `x` from `x1` by fours (`RECON: ENGINE.C:9154`, `9178`, `9199`). `wallscan`
   aligns: `for(;(x<=x2)&&((x+frameoffset)&3);x++)` (`RECON: ENGINE.C:2500`, in the `#else` of
   `#if (LIBVER_BUILDREV < 19960427L)` at 2378), and `maskwallscan` `for(;(x<=x2)&&(p&3);x++,p++)`
   with `p = x+frameoffset` (2767-2769, the `#else` at 2763). `frameoffset` is the DOS address
   `frameplace+viewoffset`; for 1.5 at 320x200 `frameplace` is 0x18c8038 (`docs/evidence/README.md`,
   1c, "Pixel comparison", cause 2), and a tile drawn to through `setviewtotile` starts at a
   multiple of 16 (M5-04).

**The change.** Files: `Engine/src/draw.c`, `Engine/src/draw.h`, `Engine/src/engine.c`,
`tests/frame-status.txt`, `tests/selfframes/1.5/demo1.txt`, `demo2.txt`, `demo3.txt`. No other file.

1. `E/draw.c:62`: `all hlineasm4 reads` becomes `all that is read of it`; the line is
   `// CACHE1D.C:98, ENGINE.C:4235): its low two bits, all that is read of it, are these too.`
   `E/draw.c:119-121`, the last three lines of the comment over `hline_packed`, are replaced by the
   five lines

   - `// x is shifted up by xbits, and the low byte of y becomes that of x >> (32-xbits), x's`
   - `// integer bits (A.ASM:222-225). step_x is asm1 rotated left by xbits, its integer bits in`
   - `// its low xbits bits; the low byte of step_y is that of step_x, so under 8 xbits it holds`
   - `// fraction bits of asm1 too (A.ASM:237-245). y takes the borrow of x. The EXE writes four`
   - `// pixels at a time; the order of the writes changes no pixel, so they go one by one.`

2. `E/draw.c:91`, `static u32 hline_dos_address(const u8 *pixel)`, is replaced by the two lines
   - `// hlineasm4 here and wallscan and maskwallscan of engine.c read its low two bits.`
   - `u32 dos_frame_address(const u8 *pixel)`

   and at 168 and 173 `hline_dos_address(dest)` becomes `dos_frame_address(dest)`.
3. `E/draw.c:481-511`, the comment and the function, are replaced by the 121 lines below, word for
   word: each bullet is one line, with spaces and no tab. Lines 476-480 and 512 stay.

   - `// vlineasm4 of A.ASM (RECON: A_MASM/A.ASM:653-798, the branch LIBVER_BUILDREV GE 19960319;`
   - `// EXE 1.5 0xb5b90, and the same instructions in 1.4 at 0xb4a20 and in 1.3D at 0xa94e0).`
   - `// Four columns share three registers (A.ASM:689-695): columns 2 and 0 lose the low 9 bits`
   - `// of position and step, columns 3 and 1 keep 16 bits of fraction and carry into 2 and 0,`
   - `// and vplce[] is written back from that form.`
   - (an empty line)
   - `// The low bits of columns 2 and 0 that hold those of columns 3 and 1: and esi, 0fffffe00h`
   - `// (EXE 1.5 0xb5c14).`
   - `#define VLINE_LOW_BITS 0x1ffu`
   - (an empty line)
   - `// The halves of a register.`
   - `#define HIGH_HALF 0xffff0000u`
   - `#define LOW_HALF 0xffffu`
   - (an empty line)
   - `// The registers edx, esi and ebp of vlineasm4. edx: the top 16 fraction bits of columns 3`
   - `// and 1; esi: column 2 and the low 9 bits of column 3; ebp: column 0 and the low 9 bits of`
   - `// column 1. Columns 3 and 1 are rotated so that their integer bits come lowest.`
   - `typedef struct {`
   - `    u32 frac31;`
   - `    u32 col23;`
   - `    u32 col01;`
   - `} vline_regs;`
   - (an empty line)
   - `// Packs four positions or four steps (A.ASM:697-713 and 723-739, EXE 1.5 0xb5bfd and`
   - `// 0xb5c68): rol by 32-shift, then edx, esi and ebp as above.`
   - `static vline_regs vline_pack(const i32 value[4], u32 shift)`
   - `{`
   - `    vline_regs regs = {0};`
   - `    u32 rot3 = rol32((u32)value[3], 0u - shift);`
   - `    u32 rot1 = rol32((u32)value[1], 0u - shift);`
   - (an empty line)
   - `    regs.frac31 = (rot3 & HIGH_HALF) + (rot1 >> 16);`
   - `    regs.col23 = ((u32)value[2] & ~VLINE_LOW_BITS) + (rot3 & VLINE_LOW_BITS);`
   - `    regs.col01 = ((u32)value[0] & ~VLINE_LOW_BITS) + (rot1 & VLINE_LOW_BITS);`
   - `    return regs;`
   - `}`
   - (an empty line)
   - `// One texel and its palette entry (EXE 1.5 0xb5cda, 0xb5ceb). The EXE's mov cl, [ecx+pal]`
   - `// reads at the texel plus the index without its low byte: from texel row 256 on, a later`
   - `// row of the palette table or past its end. Here the texel alone is read.`
   - `static u8 vline_pixel(u32 index, i32 column)`
   - `{`
   - `    const u8 *texture = (const u8 *)bufplce[column];`
   - `    u8 texel = texture[index];`
   - (an empty line)
   - `    return palookupoffse[column][texel];`
   - `}`
   - (an empty line)
   - `// Steps the registers by one row (EXE 1.5 0xb5cce, 0xb5cd4, 0xb5d02-0xb5d14). add edx then`
   - `// adc esi carry out of the fraction of column 3; add dl, adc dh then adc ebp, a 16-bit add,`
   - `// out of that of column 1. A carry out of esi or ebp is lost.`
   - `static void vline_step(vline_regs *regs, const vline_regs *step)`
   - `{`
   - `    u32 high = regs->frac31 + (step->frac31 & HIGH_HALF);`
   - `    u32 carry_high = high < regs->frac31;`
   - `    u32 low = (regs->frac31 & LOW_HALF) + (step->frac31 & LOW_HALF);`
   - `    u32 carry_low = low >> 16;`
   - (an empty line)
   - `    regs->col23 = regs->col23 + step->col23 + carry_high;`
   - `    regs->col01 = regs->col01 + step->col01 + carry_low;`
   - `    regs->frac31 = (high & HIGH_HALF) | (low & LOW_HALF);`
   - `}`
   - (an empty line)
   - `// One row (EXE 1.5 0xb5cc3-0xb5d26): the four indexes are those before the step. All four`
   - `// texels are read before the dword write, as there, in case the texture is the buffer.`
   - `static void vline_row(vline_regs *regs, const vline_regs *step, u32 shift, u8 *pixel)`
   - `{`
   - `    u32 mask = (1u << ((0u - shift) & 31u)) - 1u;`
   - `    u8 col2 = vline_pixel(regs->col23 >> shift, 2);`
   - `    u8 col3 = vline_pixel(regs->col23 & mask, 3);`
   - `    u8 col0 = vline_pixel(regs->col01 >> shift, 0);`
   - `    u8 col1 = vline_pixel(regs->col01 & mask, 1);`
   - (an empty line)
   - `    vline_step(regs, step);`
   - `    pixel[0] = col0;`
   - `    pixel[1] = col1;`
   - `    pixel[2] = col2;`
   - `    pixel[3] = col3;`
   - `}`
   - (an empty line)
   - `// Writes vplce[] back (A.ASM:782-795, EXE 1.5 0xb5d36-0xb5d60): columns 2 and 0 as esi and`
   - `// ebp, with the low 9 bits of 3 and 1; column 3's bits under its 16 of fraction are the top`
   - `// bits of column 1's fraction; column 1's are 0.`
   - `static void vline_unpack(const vline_regs *regs, u32 shift)`
   - `{`
   - `    u32 col3 = (regs->col23 << shift) + (regs->frac31 >> ((0u - shift) & 31u));`
   - `    u32 col1 = (regs->col01 << shift) + ((regs->frac31 & LOW_HALF) << ((shift - 16u) & 31u));`
   - (an empty line)
   - `    vplce[2] = (i32)regs->col23;`
   - `    vplce[0] = (i32)regs->col01;`
   - `    vplce[3] = (i32)col3;`
   - `    vplce[1] = (i32)col1;`
   - `}`
   - (an empty line)
   - `// Draws rows of four wall columns down from framebuffer, the pixel of column 0 (RECON:`
   - `// ENGINE.C:2567, 9199). edi runs from -ylookup[count] up by bytesperline and the loop ends`
   - `// on the carry of add edi (EXE 1.5 0xb5b91-0xb5b9f, 0xb5d2c-0xb5d34): count rows where`
   - `// ylookup[count] is count*bytesperline. The callers pass a count of 1 or more.`
   - `void vlineasm4(i32 count, intptr_t framebuffer)`
   - `{`
   - `    u32 shift = mach3_al & 31u;`
   - `    vline_regs step = vline_pack(vince, shift);`
   - `    vline_regs regs = vline_pack(vplce, shift);`
   - `    u8 *pixel = (u8 *)framebuffer;`
   - `    u32 offset = 0u - (u32)ylookup[count];`
   - `    u32 carry = 0;`
   - (an empty line)
   - `    if (!RENDER_DRAW_WALL_INSIDE) {`
   - `        return;`
   - `    }`
   - (an empty line)
   - `    // Four pixels a row, then edi steps on; its carry ends the loop.`
   - `    while (carry == 0) {`
   - `        vline_row(&regs, &step, shift, pixel);`
   - `        pixel += bytesperline;`
   - `        carry = offset + (u32)bytesperline < offset;`
   - `        offset += (u32)bytesperline;`
   - `    }`
   - (an empty line)
   - `    vline_unpack(&regs, shift);`
   - `}`

4. `E/draw.h`: after line 11, `#include <inttypes.h>`, comes `#include "plat_types.h"`; after line
   32, the prototype of `hlineasm4`, comes `u32 dos_frame_address(const u8 *pixel);`. The prototype
   of `vlineasm4` (49) stays: `i32` is `int32_t`.
5. `E/engine.c:1268` becomes `    for(; (x<=x2)&&(dos_frame_address(x+frameoffset)&3); x++)` and
   1458 `    for(; (x<=x2)&&(dos_frame_address(p)&3); x++,p++)`. No other line of `E/engine.c`.
6. After a build, `tests/frame-status.txt` is written by
   `python3 -B tools/frame/status.py --write --exe build/duke3d`, and the three self frame files by
   `python3 -B tools/frame/selfframes.py 1.5/demo1 --exe build/duke3d --write` and the same for
   `1.5/demo2` and `1.5/demo3`. In the first, 35 lines go from `indexes` to `equal` (lines 1-4, 6,
   7, 9-17, 19, 21-27, 30-34, 68, 80, 81 and 87-90, the 35 of the command) and no other line
   changes; 92 of its 96 lines are then `equal`. In the others 415, 331 and 547 lines change, in
   INDEXES alone.
7. Not changed: `setupvlineasm`, `mvlineasm4` and the other routines of `E/draw.c`, the calls of
   `vlineasm4` and every other line of the callers, `rol32` of M5-04, which the new code
   uses.

**The proof** (AGENTS.md section 5, drawing code: the frame test on the frames named). The frames
are the 35 of the command: each line goes from `indexes` to `equal`, and no other line of
`tests/frame-status.txt` changes. The pull request shows, with output and exit status: the
acceptance command on its base (it fails at its `test`) and on its head;
`python3 -B tools/frame/status.py --improved BASE`;
`python3 -B tools/check/baseline.py --check BASE` and
`python3 -B tools/check/style.py --check BASE`; `python3 -B tools/check/covered.py BASE HEAD`
(`E/engine.c` is a file of `tools/check/simfiles.txt`);
`python3 -B tools/check/converge.py --check`; `git diff --stat BASE -- tests`; the traces of the
port on BASE and on HEAD, kept by `DN3D_KEEP_TRACES=DIR` in the environment of the command's
`ctest`, then `diff -r` of the two directories; the lines of `A.ASM` beside each step of the code;
the tests of `build-clang`, `build-uchar` and `build-mingw`, once each on the head.

**Measured by the drafting agent**, 2026-12-28, GCC 16.2.1 and Clang 23.1.7, the game files, no
emulator, `LC_ALL=C`, `TMPDIR` a plain path, `nice -n 19`, other agents building and playing, on
`ec2a072` and on local commits of it that are never pushed: `f0daffe` (`vlineasm4` and the four test
files) and `b687bfa` on it (steps 1, 2, 4 and 5). Together they are "The change" but for the two
things the coordinator changed after them: the spike read the palette as the EXE does, and had
the old comment over `hline_packed`.

- The command on `ec2a072`, `build` made: exit 1 in 4 s; it builds and stops at its `test`, the 35
  lines being `indexes` there. On `b687bfa`: exit 0 in 172 s, `100% tests passed out of 194`.
- `status.py --write --exe build/duke3d`: on `ec2a072` exit 0 in 28 s, the file unchanged (57 lines
  `equal`); on `f0daffe` exit 0 in 30 s, 35 lines `indexes` to `equal`, none the other way (92
  `equal`). `b687bfa` moves no frame: the seven frame tests pass on it with the files of `f0daffe`.
- The trace tests: `ctest -L "retail|replay|own|unit|selfframes|exeframe"` with `DN3D_KEEP_TRACES`
  on `ec2a072` (182 s) and on `b687bfa` (193 s), both `100% tests passed out of 194`; `diff -r` of
  the two trace directories, 129 files each, exit 0.
- On `b687bfa`, each exit 0: `tools/frame/status.py --improved ec2a072`, no output;
  `tools/frame/status.py --check`; `tools/trace/status.py --check`; `style.py --check ec2a072`,
  `style: not worse than` and the hash; `baseline.py --check ec2a072`,
  `baseline: not worse than ec2a072`; `layers.py`, `layers: no finding in 118 files`; `licences.py`,
  `licences: no finding in 404 files`; `converge.py --check`,
  `converge.py: the counts of tools/check/converge.json hold`; `tools/backlog/check.py`.
  `baseline.py --print` gives `Engine/src/draw.c warnings 111` (117 on `ec2a072`) and
  `Engine/src/engine.c warnings 271` on both.
- `covered.py ec2a072 HEAD` on `b687bfa`: exit 0 in 295 s,
  `Engine/src/engine.c: 4104 of 5493 lines`, no changed line named: lines 1268 and 1458 ran.
- GCC and Clang with `-std=c17 -Wall -Wextra -Wpedantic -Wconversion -fsyntax-only` on `b687bfa`: no
  warning on `E/draw.c` lines 54 to 184 and 482 to 602, nor on `E/engine.c:1268` and `1458` (111 and
  118 warnings in the rest of `E/draw.c`).
- `build-clang` and `build-uchar` (`-DCMAKE_C_FLAGS=-funsigned-char`) on `b687bfa`:
  `ctest -L "unit|retail|replay|own"` exit 0, 187 of 187, in 130 s and 199 s; `-L "^exeframe$"` 4 of
  4 and `-L "^selfframes$"` 3 of 3 in each: Clang gives the self frames GCC wrote.
- With counters added to a build of `b687bfa` (never committed), the 129 plays of `tests/corpus.txt`
  by `tools/trace/port.py`: 7945347576 texels read by `vlineasm4`, 100709396 of them at an index of
  256 or more, in 51 plays; none in `1.5/demo1`, `demo2` and `demo3`.
- Not run: `build-mingw`.

**Measured by the coordinator**, 2026-12-28, GCC 16.2.1, the game files, no emulator of its own,
`LC_ALL=C`, `TMPDIR` a plain path, `nice -n 19`, three emulators and two agents building and playing
beside it, on `f3436ed` (`master`; its files outside `docs/` are those of `fa5a344`) and on a local
commit of it that is never pushed and holds "The change" (`275d8d0`).

- Steps 1 to 5 of the draft, applied to `fa5a344` by a script from the draft's text: `E/draw.c` and
  `E/draw.h` are byte for byte those of the spike `b687bfa` (`cmp`), and the changed lines of
  `E/engine.c` those of its diff. Then the two changes of "Decided by the coordinator": four lines
  of `vline_pixel` and the comment over `hline_packed`. `git diff --numstat` of the trial: 126 and
  33 (`E/draw.c`), 2 and 0 (`E/draw.h`), 2 and 2 (`E/engine.c`), 35 and 35
  (`tests/frame-status.txt`), 415 and 415, 331 and 331, 547 and 547 (the self frames of `demo1`,
  `demo2`, `demo3`).
- The command on `f3436ed`, `build` not made yet: exit 1 in 27 s; it configures, builds and stops at
  its `test`. On the trial: exit 0 in 239 s, `100% tests passed out of 194`. After it
  `git status --porcelain` printed nothing and `TMPDIR` was empty.
- Step 6 on the trial: `status.py --write --exe build/duke3d` exit 0 in 37 s, the three
  `selfframes.py ... --write` exit 0 in 7, 16 and 11 s. The four files are byte for byte those of
  the spike `b687bfa` (`cmp`), though the spike read the palette as the EXE does; 92 lines of
  `tests/frame-status.txt` are `equal`.
- The traces: the six labels with `DN3D_KEEP_TRACES` on `f3436ed` (exit 0 in 212 s, 194 of 194) and,
  in the environment of the command, on the trial; `diff -r` of the two directories, 129 files each,
  exit 0.
- On the trial, each exit 0: `tools/frame/status.py --improved f3436ed`, no output;
  `tools/frame/status.py --check`; `tools/trace/status.py --check`; `style.py --check f3436ed`,
  `style: not worse than` and the hash; `baseline.py --check f3436ed`,
  `baseline: not worse than f3436ed`; `layers.py`, `layers: no finding in 118 files`; `licences.py`,
  `licences: no finding in 404 files`; `converge.py --check`,
  `converge.py: the counts of tools/check/converge.json hold`; `tools/backlog/check.py`.
  `baseline.py --print`: `Engine/src/draw.c warnings 111`, `Engine/src/engine.c warnings 271`,
  `total warnings 1953` (1959 on `f3436ed`), `total long functions 122`.
- `covered.py f3436ed HEAD` on the trial: exit 0 in 296 s,
  `Engine/src/engine.c: 4104 of 5493 lines`, no changed line named: the two lines of `E/engine.c`
  ran. `E/draw.c` is no file of `tools/check/simfiles.txt`: the tool counts none of its lines.
- The breaks of the table below and five more, each alone on the trial, 18 runs with the two
  controls in 411 s. The eleven rows of the table: the tests and the lines the table gives. The
  seven tests pass, `100% tests passed out of 7`, with `DOS_FRAMEPLACE` 0x18c803cu, with the EXE's
  palette read, with a loop of `count` rows, with each pixel written as it is read, and with the
  host pointer for the DOS address.
- EXE 1.5 read by the coordinator with `tools/tracespike/ledis.py`: `setupvlineasm` at
  0xb5910-0xb596a and `vlineasm4` at 0xb5b90-0xb5b9f, 0xb5bfd-0xb5c20 and 0xb5cc3-0xb5d67 are the
  instructions of `A.ASM:373-404`, `664-669`, `697-703` and `748-798`, with the addresses this text
  names.
- On `e668caa` (`master` with pull request 297, M3-40): the command exits 1 in 4 s at its `test`,
  `build` made; on the trial put on it by `git cherry-pick` (`13002f4`, never pushed) it exits 0 in
  182 s, `100% tests passed out of 194`. There `status.py --write` and the three
  `selfframes.py ... --write` change no file, and `tools/frame/status.py --improved e668caa`,
  `style.py --check e668caa`, `baseline.py --check e668caa`, `converge.py --check`, `layers.py` and
  `licences.py` exit 0; `baseline.py --print` gives the four lines above. The breaks, `covered.py`
  and the kept traces were not run again there: pull request 297 changes names alone.
- Not run by the coordinator: `build-clang`, `build-uchar` (the drafting agent ran both on its
  spike) and `build-mingw`; the listings of the 1.4 and 1.3D EXEs (the drafting agent compared
  them).

**Tested by the acceptance command**, each break alone on the coordinator's trial (the drafting
agent had the same rows on its spike), judged by the seven frame tests of the command
(`cmake --build build -j8`, then
`ctest --test-dir build -L "selfframes|exeframe" -j8 --no-tests=error --output-on-failure`) and
undone. The seven are `exeframe_1.5/demo1`, `demo2` and `demo3`, `exeframe_own/scuba`, and
`frames_1.5/demo1`, `demo2` and `demo3`; before the first break and after the last they pass,
`100% tests passed out of 7`. Each break is one change in `E/draw.c`:

| Break | Tests that fail, of 7 | Lines it prints |
|---|---|---|
| `regs->col23 = regs->col23 + step->col23;`, the carry out of column 3 dropped | 7 | `status.py: tests/frame-status.txt has equal for own/scuba 220, the port gives indexes`, the like for `1.5/demo1 20`, `1.5/demo3 200` and `1.5/demo2 200`; `1.5/demo1: first difference at frame 0, tic 3: indexes`, the like for `1.5/demo3` and `1.5/demo2` |
| `regs->col01 = regs->col01 + step->col01;`, the carry out of column 1 dropped | 7 | the same lines |
| `regs.col23 = (u32)value[2];` in `vline_pack` | 7 | the same lines |
| `regs.col01 = (u32)value[0];` in `vline_pack` | 7 | the same lines |
| `shift` for `0u - shift` in the two `rol32` of `vline_pack` | 7 | the same lines |
| `u32 mask = 0x1ffu;` in `vline_row` | 7 | the same lines |
| `pixel[0] = col1;` and `pixel[1] = col0;` | 7 | the same lines |
| the line `vline_unpack(&regs, shift);` taken out | 6: all but `exeframe_own/scuba` | `status.py: tests/frame-status.txt has equal for 1.5/demo1 60, the port gives indexes`, the like for `1.5/demo3 200` and `1.5/demo2 200`; `1.5/demo1: first difference at frame 7, tic 24: indexes`, `1.5/demo3` frame 0, tic 3, `1.5/demo2` frame 1, tic 6 |
| `u32 col3 = regs->col23 << shift;` in `vline_unpack` | 6: all but `exeframe_own/scuba` | `has equal for 1.5/demo1 100`, `1.5/demo3 600`, `1.5/demo2 200`; `1.5/demo1` frame 7, tic 24, `1.5/demo3` frame 48, tic 147, `1.5/demo2` frame 1, tic 6 |
| `(16u - shift)` for `(shift - 16u)` in `vline_unpack` | 6: all but `exeframe_own/scuba` | as for the line taken out |
| `DOS_FRAMEPLACE` 0x18c8039u | 6: all but `exeframe_own/scuba` | `has equal for 1.5/demo1 20`, `1.5/demo3 200`, `1.5/demo2 1400`; `1.5/demo1` frame 0, tic 3, `1.5/demo3` frame 3, tic 12, `1.5/demo2` frame 114, tic 345 |

**Not tested by it**. Each "(tried)" is the drafting agent's, on its spike; the coordinator tried
the loop of `count` rows, the pixels written as they are read, the host pointer and 0x18c803c again
on the trial ("Measured by the coordinator"):

- The palette read: with the EXE's read in its place,
  `return palookupoffse[column][(index & ~LOW_BYTE) | texel];`, the seven pass too (tried by the
  coordinator), since no compared frame draws a texel row of 256 or more through `vlineasm4`: the
  drafting agent counted, with counters added to a build of its spike and the corpus played,
  100709396 such texels in 51 of the 129 plays and none in `1.5/demo1`, `demo2` and `demo3`.
- The loop that ends on the carry of `edi`: a loop of `count` rows,
  `for (i32 row = 0; row < count; row++)`, passes the seven (tried). The two differ only where
  `ylookup[count]` is not `count*bytesperline`.
- The four texels read before the four writes: writing each pixel as it is read passes the seven
  (tried). It differs only where the texture is the buffer drawn to.
- The address taken from the host pointer, `return (u32)(uptr)pixel;` in `dos_frame_address`: the
  seven pass (tried). The host buffer has the two low bits of 0x18c8038 on this machine; the diff
  shows that the address is not read from it. With `DOS_FRAMEPLACE` 0x18c803a and 0x18c803b the same
  six fail as with 0x18c8039, and with 0x18c803c the seven pass (tried): the frames of the EXE
  decide the two low bits through `wallscan` once it reads them from `DOS_FRAMEPLACE`.
- The `& 31u` of the shift counts and a shift of 0: `globalshiftval` is 32 less the high half of
  `picsiz[]` (0 to 15), and `setupvlineasm` keeps it modulo 32, so a tile of one row gives 0. Not
  counted whether the corpus draws one through `vlineasm4`; not tried.
- The words of the comments and the names, which no frame makes fail: read in the diff.
- Other screen sizes and other versions: the frames of `tests/frames.txt` are 1.5 at 320x200.

**Not here**:

- `qinterpolatedown16short`: M5-06. With this change 92 of the 96 frames are equal; the four left
  are `1.5/demo1` 260, 620, 700 and 2620.
- The EXE's palette read for a texel row of 256 or more (step 5 of "What the original does"), and a
  read past a tile: M5-07. `vline_pixel` reads the palette at the texel alone, as the tree does
  today.
- `setviewtotile` (`E/tiles.c:52`), where `ylookup` steps by the tile's width and the source by
  `ysiz` (`RECON: ENGINE.C:10831`): M3-43.
- `mvlineasm4` and the other routines of `E/draw.c`: no issue yet. The text of `wallscan`,
  `maskwallscan` and `dorotatesprite` against the source: M5-23. The casts of `dorotatesprite`
  (`E/engine.c:4046`, `(int32_t)(intptr_t)`): M5-15.
- A frame of the EXE that tells where a span of `hlineasm4` starts: M5-25.
- The frame buffer address of 1.4, and of every version at another screen size: no measurement holds
  them.

**Decided by the coordinator**; the owner may overturn each in a line:

- The alignment is in this pull request: two lines of `E/engine.c`, and with them the frames of the
  EXE decide the two low bits of `DOS_FRAMEPLACE` (the last row of the table).
- `hline_dos_address` becomes `dos_frame_address`, without `static`, with its prototype in
  `E/draw.h`: `E/engine.c` needs it, and a copy there would define `DOS_FRAMEPLACE` twice. AGENTS.md
  section 8 asks that the issue say so before visibility widens: this line does.
- The palette is read at the texel alone, inside its row, as the tree reads it today and not as the
  EXE does (step 5). For a texel row of 256 or more the EXE reads a later row of the palette table,
  and for the last shades what lies behind the table in DOS memory. No measurement holds that
  memory, a host read past the table is not defined (AGENTS.md section 4, priority 4), and no
  compared frame draws such a row. M5-07 has both parts, with the drafting agent's counts.
- The loop ends on the carry of `edi`, as in the EXE, not after `count` rows. The two differ only
  where `ylookup[count]` is not `count*bytesperline`: today a tile that is not square, drawn to
  through `setviewtotile` (M3-43). The tree's present loop has the same form.
- The comment over `hline_packed` gets the words of step 1: the review of M5-04 (pull request 294)
  found its sentence on the steps inexact. A comment alone.
- The names `vline_regs`, `frac31`, `col23`, `col01`, `vline_pack`, `vline_pixel`, `vline_step`,
  `vline_row`, `vline_unpack` and the constants `VLINE_LOW_BITS`, `HIGH_HALF`, `LOW_HALF` are the
  drafting agent's, kept.
- The command names the 35 frames and pins no count of `equal` lines: M5-06 makes more of them
  equal.

Started on the `master` that first holds this paragraph, 2026-12-28; its files outside `docs/` are
those of `e668caa`.

**Seen by its review** (pull request 299 on the head `8b07e2c`, accepted and merged as `4f9aa18`),
2026-12-28: nothing against the change. The command by the coordinator on `master` at `4f9aa18`:
exit 0 in 255 s, `100% tests passed out of 194`, the tree clean after it.

- The review made `Engine/src/draw.c`, `Engine/src/draw.h` and `Engine/src/engine.c` again from the
  base's by a script that follows steps 1 to 5 of this text: the head's byte for byte. The four
  tools of step 6 write the committed bytes of the four files under `tests/`.
- The 35 frames are `indexes` on the base and `equal` on the head; 57 and 92 of the 96 lines are
  `equal`; the four left are `1.5/demo1` 260, 620, 700 and 2620.
- 129 traces kept on the base, on the head and in `merged` (the head on `9e625e3`): the same bytes.
  In `merged` the command passes, exit 0 in 296 s.
- Eleven breaks and no survivor, each with the count and the lines of the table; the first again by
  hand through the whole command: exit 8 in 244 s, `96% tests passed, 7 tests failed out of 194`.
  What "Not tested by it" gives as tried passes the seven tests, as it says.
- The three EXEs: `vlineasm4` is 113 instructions from 0xb5b90 to the `ret` at 0xb5d67 in 1.5, from
  0xb4a20 in 1.4 and from 0xa94e0 in 1.3D, `setupvlineasm` 24 instructions at 0xb5910, 0xb47a0 and
  0xa9260; with immediates and addresses masked the three listings are the same instructions of the
  same lengths (by a script of the review; the 1.4 and 1.3D listings were not read line by line).
- `covered.py` with the base and the head: exit 0 in 318 s, no changed line named. The other build
  directories: 187, 187 and 178 tests, and 4 and 3 frame tests in each.
- Notes on this text. The comment over `vline_pack` says "four positions or four steps" and cites
  `A.ASM:697-713` and 0xb5bfd first, which pack the steps, then `723-739` and 0xb5c68, the
  positions: read pair by pair the two are crossed. Two ranges the comments cite hold other
  instructions between the ones they name, which the EXE interleaves: 0xb5d02-0xb5d14 (`add dl`,
  `adc dh`, `adc ebp`, with the texel reads of two columns between) and 0xb5d2c-0xb5d34 (`add edi`,
  `jae`, with a `mov` between). "With 0x18c803a and 0x18c803b the same six fail" holds for the
  tests; the lines they print are other than those of 0x18c8039. The compile line of
  `build/compile_commands.json` cannot be given to Clang as it is: Clang refuses
  `-fno-aggressive-loop-optimizations`. On the head the two new blocks of `Engine/src/draw.c` are
  lines 54-186 and 484-604.
- For a later issue: `dos_frame_address` keeps its two assertions, and `wallscan` and `maskwallscan`
  run them since this change; M5-04 decided them for `hline` and `fillpolygon` (AGENTS.md section 7
  on an assertion in original code). None failed in a play of the four build directories. M5-07,
  which changes `vline_pixel` beside it, puts the citations of the comment over `vline_pack` in its
  sentence's order.

## M5-06 Edge arrays two columns per write, aligned on the DOS address

- Kind: drawing
- Depends: M5-05
- Traces: unchanged: `qinterpolatedown16short` writes `uwall`, `dwall`, `uplc` and `dplc` alone, which only drawing functions of `E/engine.c` read; 129 traces of the port identical before and after on the coordinator's trial
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && test "$(grep -cxF -e "1.5/demo1 260 equal" -e "1.5/demo1 620 equal" -e "1.5/demo1 700 equal" -e "1.5/demo1 2620 equal" tests/frame-status.txt)" = 4 && python3 -B tools/trace/status.py --check && python3 -B tools/frame/status.py --check && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `qinterpolatedown16short` fills the edge arrays as the pragma of the 1.5 build does: one
short first at a DOS address of 2 modulo 4, then two shorts per dword, the first value not masked,
so that a negative first value takes 1 from the second short; then the last short of an odd count.
The alignment is taken from the index and the DOS address of the array, which every caller passes,
never from a host pointer. The four frames of the corpus left unequal by M5-05 become equal: 96 of
the 96 lines of `tests/frame-status.txt`.

This issue is for the author who has read AGENTS.md and this text and nothing else. A drafting agent
read the pragma in `PRAGMAS.H`, its five places and the arrays in the three EXEs, wrote a spike on
`7bc3bbe` and measured it there on 2026-12-28. `7bc3bbe` is a local commit that is never pushed:
`f1ba0a9` with the change of pull request 300 (M3-41) on it. Pull request 300 merged as it was: the
files of `7bc3bbe` under `Engine`, `Game`, `Platform`, `tools/check`, `tools/frame` and
`tools/trace`, `CMakeLists.txt` and the frame files of `tests` are those of `a50920f` (`master`;
`git diff --quiet`). The coordinator read the pragma, its places and the arrays again, made the
spike again on `a50920f` from the steps of the draft by a script (the same bytes) and ran the result
("Measured by the coordinator"). Line numbers are those of `a50920f`. `E/` is `Engine/src/`, `G/` is
`Game/src/`. A `RECON:` line of `PRAGMAS.H` or `ENGINE.C` is a line of `build/refs/recon-build`
after `sh tools/check/fetch_refs.sh`; `KEN:` is `build/refs/ken/SRC`.

**What the tree has**, at `a50920f`.

- `E/fixedPoint_math.c:53-57` is `qinterpolatedown16short`, its parameters `int32_t* bufptr`,
  `int32_t num`, `int32_t val` and `int32_t add`: `sptr[i] = (short)(val>>16); val += add;` for
  each of `num` shorts, `sptr` being `bufptr` as `short *`. Line 58, the last of the file, is
  empty. Its prototype is `E/fixedPoint_math.h:163`; line 11 is `#include "platform.h" ` (with
  a space at its end).
- It differs from the pragma in one value: in each pair the EXE writes as one dword (below), when
  the first value is negative the second short is one less. The smallest inputs: a count of 2 at
  an even index, value -1, step 0: the tree writes -1 and -1, the EXE -1 and -2. A short that
  starts or ends the run, and the run's alignment, give no other difference: the tree's shorts are
  the pragma's but for that one.
- The six callers, in `E/engine.c`. In `owallmost` (1925):
  `qinterpolatedown16short((int32_t *)&mostbuf[ix1],ix2-ix1+1,y+(globalhoriz<<16),yinc);` at 2004,
  after the division by `ix2-ix1+1` at 2003. In `wallmost` (2015) the same line at 2175, after
  2174. In `dorotatesprite` (3677) `(int32_t *)(&uplc[dax1]),dax2-dax1` at 3827, under
  `if (dax2 > dax1)`, and `(int32_t *)(&dplc[dax2]),dax1-dax2` at 3832 in its `else`, both under
  `if (dax1 != dax2)`. In `drawsprite` (4714) `(int32_t *)(&uwall[dax1]),dax2-dax1` at 5456 and
  `(int32_t *)(&dwall[dax1]),dax2-dax1` at 5472, each under `if (dax2 > dax1)`.
- `mostbuf` is the first parameter of `owallmost` and `wallmost`, `short *`. `wallmost` passes it
  on to `owallmost` (2024, 2029, 2034). `drawalls` (2190) calls `wallmost` with `uplc` (2207),
  `dplc` (2208), `dwall` (2299) and `uwall` (2385); `drawmaskwall` (4519) with `uwall`, `uplc`,
  `dwall`, `dplc` (4543, 4544, 4549, 4550); `drawsprite` calls `owallmost` with `uwall` and
  `dwall` (5102, 5103). No other call of the two.
- `E/engine.c:169` is `short uplc[MAXXDIM+1], dplc[MAXXDIM+1];` and 170
  `static int16_t uwall[MAXXDIM+1], dwall[MAXXDIM+1];`. Outside the file no one names them (a
  search of `Engine/src` and `Game/src`). In it they are named by `ceilscan`, `florscan`,
  `grouscan`, `parascan`, `ceilspritescan`, `transmaskvline`, `transmaskvline2`, `drawalls`,
  `drawmaskwall`, `drawsprite` and `dorotatesprite`: no unit of `tools/check/engine-sim.txt`.
- `qinterpolatedown16` (`E/fixedPoint_math.c:47-51`), the 32-bit routine beside it, writes the
  pragma's values (`sar` of each); for a count of 0 the pragma (`RECON: PRAGMAS.H:3352-3371`,
  `shr ecx, 1` then `jz skipbegcalc`) writes one value and the tree none. Not this issue's.

**What the original does.** The pragma `qinterpolatedown16short` is
`RECON: PRAGMAS.H:3373-3405`, in the `#else` (1831) of `#if (LIBVER_BUILDREV < 19960531L)` (8);
`converge.py` and `build/refs/recon-build/MAKEFILE:16` give the 1.5 engine `LIBVER_BUILDREV`
19961112, so this is the text the 1.5 build compiles. The text of the other branch (1520-1552) and
`KEN: PRAGMAS.H:1539` are the same lines. Registers (`parm [eax][ecx][edx][esi]`): `eax` the
address, `ecx` the count, `edx` the value, `esi` the step; `modify exact [eax ebx ecx edx edi]`,
and no value is returned: no caller reads a register back.

1. `test ecx, ecx` and `jz endit` (EXE 1.5 0x6e6a8): a count of 0 writes nothing. The count is
   then taken as unsigned: a count under 0 runs on for more than 2^31 shorts.
2. `test al, 2` (0x6e6ac): at an address of 2 modulo 4, one short of the value shifted right by 16
   (`mov ebx, edx`, `sar ebx, 16`, `mov word ptr [eax], bx`, 0x6e6b0-0x6e6b5), `add edx, esi`,
   `add eax, 2`, `dec ecx` and, at a count of 0 left, the end (`jz endit`, 0x6e6be).
3. `sub ecx, 2` and `jc finishit` (0x6e6c0, 0x6e6c3), then the loop (0x6e6c5-0x6e6e0):
   `ebx = sar(edx, 16)` of the first value (0x6e6c9), `edx += esi`, `edi = edx & 0ffff0000h` of the
   second (0x6e6ce), `edx += esi`, `ebx += edi` (0x6e6d6), one dword at `eax` (0x6e6d8), `eax += 4`,
   `sub ecx, 2` and `jnc`. The low short is the first value's `>> 16`; the high short is the second
   value's plus the sign bits of the first: a negative first value takes 1 from it.
4. `test cl, 1` (0x6e6e2): after the loop `ecx` is -2 or -1; at -1 one last short (`finishit`,
   0x6e6e7-0x6e6ec). A count of 1 at an address of 0 modulo 4 goes there from `jc finishit`.
5. Watcom inlines the pragma at five places of each EXE. A search of object 1 for its 71 bytes
   (the drafting agent's script, the jump offsets left open) finds five copies in each, one byte
   string in all fifteen: the pragma holds no address to relocate. EXE 1.5 0x6e6a8 and 0x6e79a (in
   `drawsprite`, from its calls of `owallmost`), 0x77c07 (`dorotatesprite`), 0x7d7f7
   (`owallmost`, the function at 0x7d3f4) and 0x7e169 (`wallmost`, 0x7d8ab); EXE 1.4 0x6db99,
   0x6dc8b, 0x76e3e, 0x7cab8 (in 0x7c6b5), 0x7d42a (in 0x7cb6c); EXE 1.3D 0x6448a, 0x6457c,
   0x6da4f, 0x74a01 (in 0x745e1), 0x75401 (in 0x74ab5).
6. The address each place gets (twice the index, then `add eax, ARRAY` before the place, `add ebx`
   at 1.3D 0x6447c, or `mov eax, ARRAY` before a call of `owallmost` or `wallmost`, whose first
   parameter `eax` is `mostbuf`):

| Array | EXE 1.5 | EXE 1.4 | EXE 1.3D | Loaded at (1.5) |
|---|---|---|---|---|
| `uwall` | 0x1b3c64 | 0x194a44 | 0x172f80 | 0x6e69f; calls 0x6d507, 0x659bf, 0x6bd9b |
| `dwall` | 0x1bf3e4 | 0x19c784 | 0x180900 | 0x6e791; calls 0x6d520, 0x6551c, 0x6bdf3 |
| `uplc` | 0x1b9e64 | 0x19a1e4 | 0x17c380 | 0x77bd3 (then `jmp 0x77c07`); calls 0x650ab, 0x6bdad |
| `dplc` | 0x1b8564 | 0x1956c4 | 0x177880 | 0x77c02; calls 0x650cc, 0x6be08 |

   Each address is a multiple of 4 in the three EXEs. The calls of `wallmost` are those of the
   source (`RECON: ENGINE.C:1008`, `1009`, `1454`, `1609` in `drawalls`; `4986`, `4987`, `4989`,
   `4990` in `drawmaskwall`), of `owallmost` 5448 and 5449 in `drawsprite`, and `wallmost` passes
   its own `mostbuf` (`mov eax, [esp]` at 0x7d8e3 before the call at 0x7d8ea). The 1.4 and 1.3D
   calls carry the same arrays in the same order (1.4 0x6c9de, 0x6c9f7, 0x64a1d, 0x64a3e, 0x64e8e,
   0x65331, 0x6b212, 0x6b224, 0x6b26a, 0x6b27f; 1.3D 0x6325b, 0x63274, 0x599fb, 0x59a1b, 0x5ac0d,
   0x5b0d6, 0x61ab3, 0x61ac5, 0x61b0b, 0x61b20). So the DOS address of the first short is
   `ARRAY + 2*index`, and its low two bits are 2 exactly when the index is odd.
7. The callers in the source: `RECON: ENGINE.C:5756` (`&uwall[dax1]`) and `5771` (`&dwall[dax1]`)
   in `drawsprite`, each under `if (dax2 > dax1)` (5752, 5767); `9074` (`&uplc[dax1]`) and `9079`
   (`&dplc[dax2]`) in `dorotatesprite`, under `if (dax1 != dax2)` (9067) and `if (dax2 > dax1)`
   (9071); `11276` in `owallmost` and `11454` in `wallmost`, `&mostbuf[ix1]` and `ix2-ix1+1`, each
   after a division by `ix2-ix1+1` (11275, 11453). None lies in a conditional block. The arrays are
   `short uplc[MAXXDIM], dplc[MAXXDIM];` and `static short uwall[MAXXDIM], dwall[MAXXDIM];`
   (210-211).

**The change.** Files: `Engine/src/fixedPoint_math.c`, `Engine/src/fixedPoint_math.h`,
`Engine/src/engine.c`, `tools/check/style-allow.txt`, `tests/frame-status.txt`,
`tests/selfframes/1.5/demo1.txt`, `demo2.txt`, `demo3.txt`. No other file.

1. `E/fixedPoint_math.c:53-58`, the function and the empty last line, are replaced by the 66 lines
   below, word for word: each bullet is one line, with spaces and no tab; the file then ends with
   the last `}` and its newline. Lines 1-52 stay.

   - `// qinterpolatedown16short of PRAGMAS.H (RECON: PRAGMAS.H:3373-3405, the branch`
   - `// LIBVER_BUILDREV >= 19960531 at 1831; KEN: PRAGMAS.H:1539). Watcom inlines it at five`
   - `// places of each EXE, the same 71 bytes in the three (EXE 1.5 0x6e6a8, 0x6e79a, 0x77c07,`
   - `// 0x7d7f7, 0x7e169). It writes count shorts of value >> 16, value stepping by step, and`
   - `// from the first address that is 0 modulo 4 two shorts per dword write.`
   - (an empty line)
   - `// The low two bits of the DOS address of buffer[0]. Every caller passes uwall, dwall, uplc`
   - `// or dplc (RECON: ENGINE.C:5756, 5771, 9074, 9079, and mostbuf at 11276 and 11454): EXE`
   - `// 1.5 0x1b3c64, 0x1bf3e4, 0x1b9e64, 0x1b8564; 1.4 0x194a44, 0x19c784, 0x19a1e4, 0x1956c4;`
   - `// 1.3D 0x172f80, 0x180900, 0x17c380, 0x177880 (the add eax and mov eax before each place`
   - `// and call).`
   - `#define EDGE_DOS_LOW_BITS 0u`
   - (an empty line)
   - `// The high half of a register.`
   - `#define EDGE_HIGH_HALF 0xffff0000u`
   - (an empty line)
   - `// One short: mov ebx, edx, sar ebx, 16 and mov word ptr [eax], bx (EXE 1.5 0x6e6b0,`
   - `// 0x6e6e7).`
   - `static i16 edge_short(i32 value)`
   - `{`
   - `    return (i16)(value >> 16);`
   - `}`
   - (an empty line)
   - `// buffer[index] is the first short written. test ecx, ecx and jz endit: a count of 0`
   - `// writes nothing (EXE 1.5 0x6e6a8). The EXE takes a count under 0 as one over 2^31; here`
   - `// it writes nothing, as the tree's loop did.`
   - `void qinterpolatedown16short(i16 *buffer, i32 index, i32 count, i32 value, i32 step)`
   - `{`
   - `    u32 dos_address = EDGE_DOS_LOW_BITS + 2u * (u32)index;`
   - `    i32 left = count;`
   - `    i32 at = index;`
   - (an empty line)
   - `    if (left <= 0) {`
   - `        return;`
   - `    }`
   - (an empty line)
   - `    // test al, 2: at an address of 2 modulo 4, one short first (EXE 1.5 0x6e6ac-0x6e6be).`
   - `    if ((dos_address & 2u) != 0) {`
   - `        buffer[at] = edge_short(value);`
   - `        value += step;`
   - `        at++;`
   - `        left--;`
   - `    }`
   - (an empty line)
   - `    // The pairs, one dword each (EXE 1.5 0x6e6c0-0x6e6e0): sar ebx, 16 of the first`
   - `    // value, its sign in the high half (0x6e6c9), and add ebx, edi of the second without`
   - `    // its low half (0x6e6d6). The first is not masked: a negative first value takes 1`
   - `    // from the second short.`
   - `    while (left >= 2) {`
   - `        u32 first = (u32)(value >> 16);`
   - `        value += step;`
   - `        u32 second = (u32)value & EDGE_HIGH_HALF;`
   - `        value += step;`
   - `        u32 pair = first + second;`
   - (an empty line)
   - `        buffer[at] = (i16)(pair & 0xffffu);`
   - `        buffer[at + 1] = (i16)(pair >> 16);`
   - `        at += 2;`
   - `        left -= 2;`
   - `    }`
   - (an empty line)
   - `    // test cl, 1: the last short of an odd count (EXE 1.5 0x6e6e2-0x6e6ec).`
   - `    if (left == 1) {`
   - `        buffer[at] = edge_short(value);`
   - `    }`
   - `}`

2. `E/fixedPoint_math.h`: after line 11 comes `#include "plat_types.h"`, and line 163 becomes
   `void qinterpolatedown16short(i16 *buffer, i32 index, i32 count, i32 value, i32 step);`.
   `i16` and `i32` are `int16_t` and `int32_t`; the uses of `int32_t` and `short` there stay.
3. `E/engine.c`, six lines, each with its leading spaces kept:
   - 2004 and 2175: `qinterpolatedown16short(mostbuf,ix1,ix2-ix1+1,y+(globalhoriz<<16),yinc);`
   - 3827: `qinterpolatedown16short(uplc,dax1,dax2-dax1,yplc,yinc);`
   - 3832: `qinterpolatedown16short(dplc,dax2,dax1-dax2,yplc,yinc);`
   - 5456: `qinterpolatedown16short(uwall,dax1,dax2-dax1,y,yinc);`
   - 5472: `qinterpolatedown16short(dwall,dax1,dax2-dax1,y,yinc);`

   No other line of `E/engine.c`. Each passes the array whose DOS address `EDGE_DOS_LOW_BITS`
   describes and the index the source's `&ARRAY[index]` holds; the count, value and step are the
   source's. The four functions are no units of `tools/check/engine-sim.txt`: `converge.py --check`
   does not compare these lines, and they need no allowlist line.
4. `tools/check/style-allow.txt:2`: `Engine/src/engine.c type 1183 casts of the strict build,` ...
   becomes `Engine/src/engine.c type 1175 casts of the strict build,` ..., the words kept.
   `python3 -B tools/check/style.py --print` counts `Engine/src/engine.c type 1181` on `a50920f` and
   1175 after step 3: the six `(int32_t *)` casts go. The row stands 2 above the count since M3-41
   and M5-05 merged (M3-41, "Decided by the coordinator"); a row allows what the file has and no
   more (M3-40). The same tool counts `Engine/src/fixedPoint_math.c type` 37 before and 29 after,
   `Engine/src/fixedPoint_math.h type` 83 and 79; no row names either file.
5. After a build, `tests/frame-status.txt` is written by
   `python3 -B tools/frame/status.py --write --exe build/duke3d`, and the three self frame files by
   `python3 -B tools/frame/selfframes.py 1.5/demo1 --exe build/duke3d --write` and the same for
   `1.5/demo2` and `1.5/demo3`. In the first, lines 8, 18, 20 and 73 (`1.5/demo1` 260, 620, 700
   and 2620) go from `indexes` to `equal` and no other line changes: all 96 lines are then
   `equal`. In the others 32, 2 and 16 lines change, in INDEXES alone (TIC and PALETTE stay); the
   first changed tics are 153, 405 and 390.
6. Not changed: `qinterpolatedown16` and the other routines of `E/fixedPoint_math.c`, every other
   line of the callers, the declarations of the four arrays.

**The proof** (AGENTS.md section 5, drawing code: the frame test on the frames named). The frames
are `1.5/demo1` 260, 620, 700 and 2620: each line goes from `indexes` to `equal`, and no other line
of `tests/frame-status.txt` changes. The pull request shows, with output and exit status: the
acceptance command on its base (it fails at its `test`) and on its head;
`python3 -B tools/frame/status.py --improved BASE`;
`python3 -B tools/check/baseline.py --check BASE` and
`python3 -B tools/check/style.py --check BASE`, and the four lines of
`python3 -B tools/check/style.py --print` that name `Engine/src/engine.c`;
`python3 -B tools/check/covered.py BASE HEAD`
(`E/engine.c` and `E/fixedPoint_math.h` are files of `tools/check/simfiles.txt`);
`python3 -B tools/check/converge.py --check`; `git diff --stat BASE -- tests`; the traces of the
port on BASE and on HEAD, kept by `DN3D_KEEP_TRACES=DIR` in the environment of the command's
`ctest`, then `diff -r` of the two directories; the instructions of EXE 1.5 0x6e6a8-0x6e6ec beside
the steps of the code; the tests of `build-clang`, `build-uchar` and `build-mingw`, once each on the
head.

**Measured by the drafting agent**, 2026-12-28, GCC 16.2.1 and Clang 23.1.7, the game files, no
emulator, `LC_ALL=C`, `TMPDIR` a plain path, `nice -n 19`, other agents building and playing, on
`7bc3bbe` and on local commits of it that are never pushed: `d33f64d` and then `8ca4a88`, "The
change". The two differ only in the comments of the routine: the text section of
`E/fixedPoint_math.c` compiled by GCC at `-O2` is the same bytes for both, and `8ca4a88` wraps the
comments at 92 columns so that each fits a bullet. A first commit, `3059c8d`, had the prototype in
`int16_t` and `int32_t` (`style.py` counted one `type` more in `E/fixedPoint_math.h`).

- The command on `7bc3bbe`, `build` made: exit 1 in 4 s; it builds and stops at its `test`, the four
  lines being `indexes` there. On `8ca4a88`: exit 0 in 174 s, `100% tests passed out of 194`;
  after it `git status --porcelain` printed nothing and `TMPDIR` was empty. On `122fe00` (the code
  of `8ca4a88` with longer comment lines): exit 0 in 169 s, the same lines.
- `status.py --write --exe build/duke3d`: on `7bc3bbe` exit 0 in 28 s, the file unchanged (92 lines
  `equal`); on `d33f64d` exit 0 in 33 s, the four lines to `equal`, none the other way (96
  `equal`). The three `selfframes.py ... --write` on `d33f64d`: 6, 16 and 10 s, 32, 2 and 16
  lines changed. On `8ca4a88` the four tools write the committed bytes again.
- The trace tests: `ctest -L "retail|replay|own|unit|selfframes|exeframe"` with `DN3D_KEEP_TRACES`
  on `7bc3bbe` (183 s) and on `d33f64d` (169 s), both `100% tests passed out of 194`; `diff -r` of
  the two trace directories, 129 files each, exit 0.
- On `8ca4a88`, each exit 0: `tools/frame/status.py --improved 7bc3bbe`, no output;
  `tools/frame/status.py --check`; `tools/trace/status.py --check`; `style.py --check 7bc3bbe`,
  `style: not worse than` and the hash; `baseline.py --check 7bc3bbe`,
  `baseline: not worse than 7bc3bbe`; `layers.py`, `layers: no finding in 118 files`; `licences.py`,
  `licences: no finding in 404 files`; `converge.py --check`,
  `converge.py: the counts of tools/check/converge.json hold`; `tools/backlog/check.py`.
  `baseline.py --print` gives `Engine/src/fixedPoint_math.c warnings 2`,
  `Engine/src/engine.c warnings 269`, `total warnings 1951` and `total long functions 121`, on
  `7bc3bbe` and on `8ca4a88`.
- `covered.py 7bc3bbe HEAD` on `d33f64d`: exit 0 in 284 s,
  `Engine/src/engine.c: 4038 of 5426 lines`, `Engine/src/fixedPoint_math.h: 37 of 49 lines`, no
  changed line named: the six lines of `E/engine.c` ran. `E/fixedPoint_math.c` is no file of
  `tools/check/simfiles.txt`.
- GCC and Clang with `-std=c17 -Wall -Wextra -Wpedantic -Wconversion -fsyntax-only` on `8ca4a88`:
  no warning on `E/fixedPoint_math.c` lines 53 to 118 (the file's two others, at 20 and in
  `E/fixedPoint_math.h:49`, are the base's), nor on the six lines of `E/engine.c` (269 warnings in
  the rest of the file with GCC, 284 with Clang, on `d33f64d`).
- `build-clang` and `build-uchar` (`-DCMAKE_C_FLAGS=-funsigned-char`) on `122fe00`:
  `ctest -L "unit|retail|replay|own"` exit 0, 187 of 187, in 139 s and 194 s; `-L "^exeframe$"` 4 of
  4 and `-L "^selfframes$"` 3 of 3 in each: Clang gives the self frames GCC wrote.
- With counters added to a build of `122fe00` (never committed), the runs of the port that
  `ctest -L "retail|replay|own"` starts (142 processes, the 129 plays of `tests/corpus.txt` among
  them): 13661935 calls, none with a count of 0 or under, 6126088 at an odd index, 181851031 pairs,
  15233 of them with a negative first value. The four plays of `ctest -L "^exeframe$"`: 455037
  calls, none with a count of 0 or under, 214942 at an odd index, 5423963 pairs, 234 with a
  negative first value.
- The host arrays of `build/duke3d`, linked with `-no-pie` (`nm`): `uwall` 0x936fe0, `dwall`
  0x936340, `uplc` 0xad9380, `dplc` 0xa77080, each a multiple of 4.
- Not run: `build-mingw`.

**Measured by the coordinator**, 2026-12-28, GCC 16.2.1, the game files, no emulator of its own,
`LC_ALL=C`, `TMPDIR` a plain path, `nice -n 19`, one agent with an emulator beside it, on `a50920f`
(`master`; its files outside `docs/` are those of `164dac8`) and on a local commit of it that is
never pushed and holds "The change" (`2e7e491`).

- Steps 1 to 3 applied to `a50920f` by a script from the draft's text: `E/fixedPoint_math.c`,
  `E/fixedPoint_math.h` and `E/engine.c` are byte for byte those of the spike `8ca4a88` (`cmp`).
  Then steps 4 and 5. `git diff --numstat` of the trial: 6 and 6 (`E/engine.c`), 64 and 4
  (`E/fixedPoint_math.c`), 2 and 1 (`E/fixedPoint_math.h`), 4 and 4 (`tests/frame-status.txt`), 32
  and 32, 2 and 2, 16 and 16 (the self frames of `demo1`, `demo2`, `demo3`), 1 and 1
  (`tools/check/style-allow.txt`).
- The command on `a50920f`, `build` not made yet: exit 1 in 24 s; it configures, builds and stops at
  its `test`. On the trial: exit 0 in 154 s, `100% tests passed out of 194`. After it
  `git status --porcelain` printed nothing and `TMPDIR` was empty.
- Step 5 on the trial: `status.py --write --exe build/duke3d` exit 0 in 24 s, the three
  `selfframes.py ... --write` exit 0 in 4, 12 and 7 s. The four files are byte for byte those of the
  spike `8ca4a88` (`cmp`); 96 lines of `tests/frame-status.txt` are `equal`.
- The traces: the six labels with `DN3D_KEEP_TRACES` on `a50920f` (exit 0 in 187 s, 194 of 194) and,
  in the environment of the command, on the trial; `diff -r` of the two directories, 129 files each,
  exit 0.
- On the trial, each exit 0: `tools/frame/status.py --improved a50920f`, no output;
  `tools/frame/status.py --check`; `tools/trace/status.py --check`; `style.py --check a50920f`,
  `style: not worse than` and the hash, with the row at 1175 and again with the row left at 1183;
  `baseline.py --check a50920f`, `baseline: not worse than a50920f`; `layers.py`,
  `layers: no finding in 118 files`; `licences.py`, `licences: no finding in 463 files`;
  `converge.py --check`, `converge.py: the counts of tools/check/converge.json hold`;
  `tools/backlog/check.py`. `style.py --print`: `Engine/src/engine.c type 1175`,
  `Engine/src/engine.c column 279`, `Engine/src/engine.c brace 1028`. `baseline.py --print`:
  `Engine/src/fixedPoint_math.c warnings 2`, `Engine/src/engine.c warnings 269`,
  `total warnings 1951`, `total long functions 121`.
- `covered.py a50920f HEAD` on the trial: exit 0 in 263 s, 129 plays `identical`,
  `Engine/src/engine.c: 4038 of 5426 lines`, `Engine/src/fixedPoint_math.h: 37 of 49 lines`, no
  changed line named: the six lines of `E/engine.c` ran.
- The thirteen breaks of the table below and the two of "Not tested by it" that say "(tried)", each
  alone on the trial, 17 runs with the two controls in 260 s: the tests and the lines the table
  gives, and the seven pass with the two.
- The source, read by the coordinator: `RECON: PRAGMAS.H:3352-3405` line by line, with its block
  (line 8, the `#else` at 1831, no conditional open between 1845 and 3373); lines 1520-1552 are the
  same text (`diff`); `ENGINE.C:210`, `211`, `1008`, `1009`, `1454`, `1609`, `4986`, `4987`, `4989`,
  `4990`, `5448`, `5449`, `5752`, `5756`, `5767`, `5771`, `9067`, `9071`, `9074`, `9079`, `11275`,
  `11276`, `11453`, `11454` are as this text quotes them, each outside every conditional block; the
  source has no other call of `wallmost` or `owallmost` but the three of `wallmost` to `owallmost`
  (11296, 11301, 11306).
- The three EXEs, read by the coordinator with `tools/tracespike/ledis.py`: the 29 instructions at
  EXE 1.5 0x6e6a8-0x6e6ec are those of the pragma, at the addresses this text names; the fifteen
  places of "What the original does" hold the same instructions; before each place and each call it
  lists, the instruction that loads the array names the address of the table, in the three EXEs. Not
  read on its own: 0x77bd3 (`uplc` before `jmp 0x77c07`); the calls of `wallmost` give the same
  address for `uplc`.
- M3-42, in work beside this issue, takes one line out of `E/engine.c` (line 49) and changes none of
  the lines named here: its change applies on the trial (`git apply --check`, exit 0). If it merges
  first, the six callers are one line higher in the file: 2003, 2174, 3826, 3831, 5455, 5471.
- Not run by the coordinator: `build-clang`, `build-uchar` (the drafting agent ran both on its
  spike) and `build-mingw`; the counters of the drafting agent.

**Tested by the acceptance command**, each break alone on the coordinator's trial (the drafting
agent had the same tests and the same lines for the first twelve on `122fe00`, whose code is that of
`8ca4a88`), judged by the seven frame tests of the command (`cmake --build build -j8`, then
`ctest --test-dir build -L "selfframes|exeframe" -j8 --no-tests=error --output-on-failure`) and
undone. The seven are `exeframe_1.5/demo1`, `demo2` and `demo3`, `exeframe_own/scuba`, and
`frames_1.5/demo1`, `demo2` and `demo3`; before the first break and after the last they pass,
`100% tests passed out of 7`. Each break is one change in `E/fixedPoint_math.c` or, for the last
seven, in `E/engine.c`. "has equal for X" is the line
`status.py: tests/frame-status.txt has equal for X, the port gives indexes`; "X frame F, tic T" is
`X: first difference at frame F, tic T: indexes`.

| Break | Tests that fail, of 7 | Lines it prints |
|---|---|---|
| `if (0) {` for `if ((dos_address & 2u) != 0) {`: no short first, the pairs from the index | 4: `exeframe_1.5/demo1` and the three `frames_` | has equal for `1.5/demo1 600`; `1.5/demo1` frame 18, tic 57, `1.5/demo3` frame 131, tic 396, `1.5/demo2` frame 392, tic 1179 |
| `#define EDGE_DOS_LOW_BITS 2u`: the parity inverted | 4: the same | has equal for `1.5/demo1 260`; `1.5/demo1` frame 18, tic 57, `1.5/demo3` frame 129, tic 390, `1.5/demo2` frame 134, tic 405 |
| `buffer[at + 1] = (i16)(pair & 0xffffu);`: the second short of a pair is the first | 7 | has equal for `own/scuba 220`, `1.5/demo1 60`, `1.5/demo3 200`, `1.5/demo2 200`; `1.5/demo1` frame 7, tic 24, `1.5/demo3` frame 0, tic 3, `1.5/demo2` frame 0, tic 3 |
| the line `value += step;` after `u32 first = (u32)(value >> 16);` taken out: the second value not stepped | 7 | the same lines |
| `u32 pair = (first & 0xffffu) + second;`: the first value masked | 4: `exeframe_1.5/demo1` and the three `frames_` | has equal for `1.5/demo1 260`; `1.5/demo1` frame 50, tic 153, `1.5/demo3` frame 129, tic 390, `1.5/demo2` frame 134, tic 405 |
| `if (left == 2) {` for `if (left == 1) {`: no last short of an odd count | 7 | has equal for `own/scuba 220`, `1.5/demo1 20`, `1.5/demo3 200`, `1.5/demo2 200`; frame 0, tic 3 in each of the three demos |
| `mostbuf,ix1+1,` in the call of `owallmost` (2004) | 7 | has equal for `own/scuba 220`, `1.5/demo1 60`, `1.5/demo3 200`, `1.5/demo2 200`; `1.5/demo1` frame 7, tic 24, `1.5/demo3` frame 0, tic 3, `1.5/demo2` frame 0, tic 3 |
| `mostbuf,ix1+1,` in the call of `wallmost` (2175) | 6: all but `exeframe_own/scuba` | has equal for `1.5/demo1 60`, `1.5/demo3 2200`, `1.5/demo2 200`; `1.5/demo1` frame 7, tic 24, `1.5/demo3` frame 2, tic 9, `1.5/demo2` frame 1, tic 6 |
| `uplc,dax1+1,` (3827) | 7 | has equal for `own/scuba 220`, `1.5/demo1 20`, `1.5/demo3 200`, `1.5/demo2 200`; frame 0, tic 3 in each of the three demos |
| `dplc,dax2+1,` (3832) | 7 | the same lines |
| `uwall,dax1+1,` (5456) | 6: all but `exeframe_own/scuba` | has equal for `1.5/demo1 1180`, `1.5/demo3 600`, `1.5/demo2 1800`; `1.5/demo1` frame 95, tic 288, `1.5/demo3` frame 100, tic 303, `1.5/demo2` frame 90, tic 273 |
| `dwall,dax1+1,` (5472) | 6: all but `exeframe_own/scuba` | has equal for `1.5/demo1 940`, `1.5/demo3 1800`, `1.5/demo2 1800`; `1.5/demo1` frame 311, tic 936, `1.5/demo3` frame 107, tic 324, `1.5/demo2` frame 90, tic 273 |
| `uwall,dax1,` for `dwall,dax1,` (5472): the other array | 6: all but `exeframe_own/scuba` | has equal for `1.5/demo1 940`, `1.5/demo3 600`, `1.5/demo2 1800`; `1.5/demo1` frame 76, tic 231, `1.5/demo3` frame 101, tic 306, `1.5/demo2` frame 90, tic 273 |

**Not tested by it**. Each "(tried)" is the drafting agent's, on `122fe00`, and the coordinator's
again, on its trial:

- The count of 0: with `if (left < 0) {` for `if (left <= 0) {` the seven pass (tried). No call
  of the corpus has a count of 0 or under (counted, "Measured by the drafting agent"): the four
  calls of `dorotatesprite` and `drawsprite` stand under `dax2 > dax1` or `dax1 > dax2`, and the
  two of `mostbuf` divide by the count first. A count under 0 is not reproduced ("Decided by the
  coordinator").
- The address taken from the host pointer, `u32 dos_address = (u32)(uptr)&buffer[index];`: the
  seven pass (tried). The four host arrays lie at multiples of 4 in this build, as in the EXEs; the
  diff shows that the address is not read from them. The second row of the table shows that the
  frames see the alignment.
- One break for each caller's index, and one of an array (`uwall` for `dwall`, the last row). The
  index is also where the run is written: the index breaks move the run as well as its alignment.
  The other five arrays were not swapped.
- The words of the comments and the names, which no frame makes fail: read in the diff.
- Other screen sizes and other versions: the frames of `tests/frames.txt` are 1.5 at 320x200. The
  arrays' low bits and the 71 bytes are the same in 1.4 and 1.3D (steps 5 and 6 of "What the
  original does"); no frame of theirs is compared yet.

**Not here**:

- `qinterpolatedown16` and its count of 0 (one value written by the pragma, none by the tree; its
  one caller is `E/engine.c:4943`): M5-23 ("Known since M5-06 was brought to standard" there).
- The arrays' size, `MAXXDIM+1` in the tree and `MAXXDIM` in the source
  (`RECON: ENGINE.C:210-211`): M5-23, with the rest of the declarations of `E/engine.c`.
- The reads past a tile or table: M5-07. A frame of the EXE that tells where a span of `hlineasm4`
  starts: M5-25.
- Pointers held in 32 bits by the renderer: M5-15. This change takes six `(int32_t *)` casts out
  of `E/engine.c`; they cast between pointer types and are none of the casts M5-15 counts.

**Decided by the coordinator**; the owner may overturn each in a line:

- The index reaches the routine as a parameter beside the array (`buffer`, `index`), and the routine
  computes the DOS address as `EDGE_DOS_LOW_BITS + 2*index`: six lines of `E/engine.c`, none in a
  unit of `tools/check/engine-sim.txt`. Not taken: a helper in `E/engine.c` that maps the host
  pointer to its array and index. It keeps the six lines but compares a host pointer with four
  arrays (`uptr` casts, or a comparison of pointers into different arrays that C17 6.5.8 leaves
  undefined) and has `E/fixedPoint_math.c` call up into `E/engine.c`.
- `EDGE_DOS_LOW_BITS` is one constant for the four arrays and the three versions: each address is a
  multiple of 4 in each EXE (step 6 of "What the original does"). No version branch for the
  alignment.
- A count under 0 writes nothing, as the tree's loop did. The EXE would write on for more than 2^31
  shorts, through whatever lies behind the array in DOS memory: no measurement holds that, and a
  host write past the array is not defined (AGENTS.md section 4, priority 4). No call of the corpus
  passes a count of 0 or under (the drafting agent's counters); four of the six calls stand under a
  comparison that rules it out, and the two of `mostbuf` divide by the count first.
- The new routine has no assertion: the EXE guarantees nothing that one could state (AGENTS.md
  section 7), as `vlineasm4` of M5-05 has none.
- The names `EDGE_DOS_LOW_BITS`, `EDGE_HIGH_HALF`, `edge_short`, `buffer`, `index`, `count`,
  `value`, `step`, `left`, `at` are the drafting agent's, kept.
- The row `Engine/src/engine.c type` of `tools/check/style-allow.txt` falls to the count in this
  pull request (step 4), and with it the 2 that M3-41 and M5-05 left.
- The command names the four frames and pins no count of `equal` lines.
- Kind `drawing`, as M5-04 and M5-05, whose routines have the same callers. The routine is called
  only by `owallmost`, `wallmost`, `dorotatesprite` and `drawsprite`; what it writes is read by
  drawing alone, and the traces are the same bytes. A call graph by name (the drafting agent's
  script, not a tool of the tree) reaches them from `domovethings` in the tree through
  `displayrooms` at `G/game.c:9464`, in the branch of a multiplayer save: a line with a `FIX_00058`
  comment that `RECON: GAME.C:9307-9309` does not have, in the hunk
  `Game/src/game.c domovethings dd1b7513d85fdc9e`, which is M6-02's (M3-19, M3-40). In the source
  the same functions are reached through `saveplayer` and `loadplayer`.

Started on the `master` that first holds this paragraph, 2026-12-28; its files outside `docs/` are
those of `164dac8`.

Settled from what its author raised (pull request 301), before its review:
`python3 -B tools/check/style.py --print` has four lines that name `Engine/src/engine.c` (`column`,
`brace`, `goto` and `type`), where "The proof" said three; it says four now, and the pull request
gives the four. The command names the four frames; that no other line of `tests/frame-status.txt`
changes is what `git diff --stat BASE -- tests` and `tools/frame/status.py --improved BASE` show, as
"The proof" asks. The author's first run of the tests of `build-uchar` failed the test `start` while
a break stood in its worktree (the build holds what `git describe --dirty` prints); the test alone
and the run again on the clean tree passed. Nothing else was raised.

**Seen by its review** (pull request 301 on the head `2a292ae`, accepted and merged as `1f12909`),
2026-12-28: nothing against the change. The command by the coordinator on `master` at `1f12909`:
exit 0 in 169 s, `100% tests passed out of 194`, 96 of the 96 lines of `tests/frame-status.txt`
`equal`, `Engine/src/engine.c type 1175` as its row says, the six calls at 2003, 2174, 3826, 3831,
5455 and 5471 (M3-42 merged first), the tree clean after it.

- The command on the base: exit 1 in 25 s, at its `test` after the build. On the head: exit 0 in 236
  s and again in 169 s. `master` moved with code under the review (pull request 302, M3-42):
  `merged` on `2af3a11` exit 0 in 228 s, on `cf370ef` exit 0 in 217 s, 194 tests each; the tree of
  the squash is the tree of the second.
- The four lines `indexes` on the base and `equal` on the head, 96 of 96, no other line different;
  `tools/frame/status.py --improved` with the base: exit 0, no output; `status.py --write` and the
  three `selfframes.py ... --write` on the head's build leave nothing changed.
- By scripts of the review: the 66 bullets of step 1 in place of lines 53-58 give the head's
  `E/fixedPoint_math.c` byte for byte, and steps 2, 3 and 4 the three other files. The numstat and
  the changed lines of the self frames (32, 2 and 16, INDEXES alone, first tics 153, 405 and 390)
  are this text's.
- The source and the EXEs: `RECON: PRAGMAS.H:3373-3405` in the `#else` (1831) of the `#if` of line
  8; lines 1520-1552 and `KEN: PRAGMAS.H:1539-1571` the same bytes; the six calls of
  `RECON: ENGINE.C` in no conditional block; the 29 instructions at EXE 1.5 0x6e6a8-0x6e6ec are the
  pragma's, and each address a comment cites holds what the comment says; the 71 bytes stand five
  times in each EXE, at the fifteen addresses; the twelve array addresses are multiples of 4, each
  read in the instruction before each place and before each of the thirty calls. 0x77bd3, which
  "Measured by the coordinator" left unread, is `add eax, 0x1b9e64`, then `mov ecx, edi` and
  `jmp 0x77c07`.
- A model of the review: the head's routine against the pragma's instructions written out register
  by register, 400000 random calls (a count of 0 to 40, an index of 0 to 7, the twelve array
  addresses), with GCC and with Clang: the same shorts in every call. A count of 2 at an even index
  with the value -1 and the step 0 gives -1 and -2.
- 129 traces kept on the base, on the head and in each `merged`: the same bytes. `covered.py` with
  the base and the head: exit 0 in 287 s, no changed line named. The other build directories, on a
  clean tree: 187, 187 and 178 tests, and 4 and 3 frame tests in each.
- Thirteen breaks and no survivor, each with the count of tests and the lines its row gives; the two
  "(tried)" pass the seven. `u32 pair = (first & 0xffffu) + second;` again by hand through the whole
  command: exit 8 in 284 s, `98% tests passed, 4 tests failed out of 194`. The `test` of the
  command, which the table does not list, tried by the review: line 8 of `tests/frame-status.txt`
  set back to `indexes` makes the command exit 1 at its `test`, and `exeframe_1.5/demo1` alone exit
  8.
- Notes on this text: four sentences of the comments it gives word for word hold in one reading of
  two. "(the add eax and mov eax before each place and call)": in EXE 1.3D the address of `uwall`
  before the place 0x6448a stands in `add ebx, 0x172f80` (0x6447c), which step 6 of "What the
  original does" names and the comment does not. "It writes count shorts of value >> 16": the second
  short of a pair whose first value is negative is one less, as the comment over the loop says. "a
  count under 0 as one over 2^31": a count of -2^31 is 2^31 itself. "the last short of an odd
  count": the count is the one left when the pairs begin. The next issue that changes
  `E/fixedPoint_math.c` words them (M5-23, "Known since the review of M5-06").
- Not checked by the review: frames of 1.4 and 1.3D and other screen sizes (no test compares one);
  in the 1.4 and 1.3D EXEs the functions around the five places were not read whole; the counters of
  the drafting agent were not made again.

## M5-07 Reads past a tile or table

- Kind: drawing
- Depends: M5-04, M5-05, M5-06
- Traces: unchanged
- Acceptance: `python3 tools/frame/status.py --check`
- Runs on: data

On DOS a read past the end of a tile returns what the art cache holds there (evidence 1c, cause 5:
1.5 DEMO3 tic 2000, pixel (240,129), tile 672). The port makes each such read explicit and returns
a fixed value. `tests/frames/NAME.txt` may carry, after a frame's checksums, the list of pixels that
depend on such a read; the frame test compares all other pixels. The list for that frame holds that
one pixel. Adding a pixel to a list needs the EXE address of the read in the pull request.

Known since M5-01 (2026-12-20), measured by its author: 1.5 DEMO1 tic 2200, row 159, columns
48 to 55, depends on one byte read 45 bytes past the 3584 of tile 1226 (a floor sprite, 56
by 64, sprite 170). There two runs of the EXE itself gave two pictures; with the byte 255,
as every run that logged it had it, the frame's indexes are `b689a111`. The frame left the
list of M5-01 and comes back here with its pixels. For whoever brings this issue to standard:

- A checksum cannot leave pixels out: the list of pixels must change what both sides sum,
  the EXE's side in `tools/oracle/frames.py` and the port's in `plat_frame.c`.
- A way to find such a frame without waiting for two runs to differ: write the bytes after
  each tile the frame draws and take the frame again, as the author did for one tile.
- In the author's guest `waloff` was at linear 0x3e44a4 and `gotpic` + 70 at 0x3e21ea (its
  offsets of load: data 0x1ce000, code 0x1e7000); neither is in
  `tools/oracle/addr/1.5.json`.

Known since the review of M5-04 (pull request 294, 2026-12-28), read by the reviewer and not looked
into: `hline_packed` of `Engine/src/draw.c` reads each texel after it has written the pixels before
it; the EXE reads two or four texels and then writes them (the loop at EXE 1.5 0xb57ae-0xb58d2). A
pixel can differ only where the texture of a span is the tile being drawn to (`setviewtotile`, a
view drawn into a tile). This issue says whether a map can show such a span and, if one can, gives
the reads the EXE's order.

Known since M5-05 was brought to standard (2026-12-28), read by its drafting agent and again by the
coordinator in `RECON: A_MASM/A.ASM:748-768` and at EXE 1.5 0xb5cc3-0xb5d20: `vlineasm4` reads a
texel with `mov cl, [ecx+buf]`, `ecx` being the texel's row in its column, and its pixel with
`mov cl, [ecx+pal]` (0xb5cda, 0xb5ceb, and the like for the other three columns): the palette is
read at the texel plus the row without its low byte. For a row under 256 that is the texel alone.
For a row of 256 or more it is a later row of the palette table, and for the last shades it lies
behind the table. M5-05 leaves the read inside the row, as the tree had it: `vline_pixel` of
`Engine/src/draw.c` returns `palookupoffse[column][texel]`, and the EXE's read is
`palookupoffse[column][(index & ~LOW_BYTE) | texel]`. With counters added to a build and the corpus
played, the drafting agent counted 7945347576 texels read by `vlineasm4`, 100709396 of them at a row
of 256 or more, in 51 of the 129 plays, none in `1.5/demo1`, `demo2` and `demo3`: no frame of
`tests/frames.txt` shows the read. Not counted: how many of them lie behind the table. This issue
gives the read the EXE's address inside the table, says what the EXE reads behind it, and adds a
frame that shows a row of 256 or more.

Known since the review of M5-05 (pull request 299, 2026-12-28): the comment over `vline_pack` of
`Engine/src/draw.c` says "four positions or four steps" and cites the lines and the address of the
steps first (`A.ASM:697-713`, EXE 1.5 0xb5bfd), then those of the positions (`723-739`, 0xb5c68).
This issue puts the citations in the sentence's order.

## M5-08 Main menu with its seven entries

- Kind: drawing
- Depends: M5-02, M5-17
- Traces: unchanged
- Acceptance: `python3 tools/frame/status.py --improved origin/master`
- Runs on: data

The EXE's main menu has NEW GAME, PLAY ON TEN, OPTIONS, LOAD GAME, HELP, CREDITS, QUIT; the tree has
six on other rows (6423 pixels). Restore 2003 `MENUES.C`. Choosing PLAY ON TEN shows what the EXE
shows ("YOU MUST BE IN WINDOWS 95 TO PLAY ON TEN / PRESS ANY KEY..."); add that frame. The cursor
moves at every press as `probe` does (2003: `MENUES.C:747`), not after a release (`FIX_00060`,
`G/menues.c:826`).

## M5-09 The original options menus; xDuke's interface removed

- Kind: drawing
- Depends: M5-08
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/frame/status.py --improved origin/master && ! ls Game/src/console.c Game/src/cvars.c Game/src/cvar_defs.c 2>/dev/null'`
- Runs on: data

The options menu is xDuke's (27869 pixels). Restore the original options, sound, parental lock and
save menus from 2003 `MENUES.C` and add a frame of each to `tests/frames.txt`. Delete the console,
the cvars and the built-in key and video menus.

Found by M2-15, settled when this issue is brought to standard: the video size feeds the
simulation (`ps[p].loogiex[x] = TRAND%xdim;`, `RECON: ACTORS.C:2743-2744`, and both fields are in
the trace), and the video menu (`G/menues.c:3173`) is what changes it in a running game. Which
sizes are vanilla's no source decides: `RECON: GAMEDEFS.H:130-156` names 7 screen-buffer sizes and
13 VESA sizes that nothing else of RECON reads; what the 1.5 EXE takes from `DUKE3D.CFG` is read
from the EXE. Until then the port's list is the five sizes of M2-15.

Known since the review of pull request 227 (M3-12), 2026-12-20: after it the row AUTOAIM of
the options menu still changes `ud.auto_aim`, which no call of `aim` reads, and its comment
(`G/menues.c:2771` on `cc86199`, "Autoaim mode can now be toggled on/off from menu") says
otherwise. Both go with the menu.

## M5-10 The pixel counter

- Kind: drawing
- Depends: M5-02
- Traces: unchanged: the lines are in the drawing routines of `Engine/src/draw.c` and in `drawrooms`, which draw; every line of `tests/corpus-status.txt` stays as it is, and the trace tests of the command pass
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ! grep -rnE "pixelsAllowed|pixelRenderable|MAX_PIXEL_RENDERERED" Engine Game Platform && python3 -B tools/trace/status.py --check && python3 -B tools/frame/status.py --check && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: the drawing routines write every pixel they compute, as the engine's do. The tree counts the
pixels it writes and stops writing when a count runs out; the count and everything that serves it
alone go. No frame of the corpus changes.

This issue is for the author who has read AGENTS.md and this text and nothing else. `E/` is
`Engine/src/`. Line numbers are those of `45031b1`.

**What the tree has**, at `45031b1`.

- `E/draw.c:13` is `int32_t pixelsAllowed = 10000000000;`. The value does not fit in 32 bits; GCC
  stores its low 32 bits, 1410065408.
- 18 lines of `E/draw.c` are `if (pixelsAllowed-- > 0)`, each before the write of a pixel to the
  frame: 77, 131, 183, 223, 250, 283, 337, 348, 359, 386, 425, 462, 534, 594, 674, 746, 800, 906. At
  183 and 359 the guard has braces round two statements (184-187, 360-364); at 359 the second of
  them writes a second pixel and `pixelsAllowed--;` (363) counts it. The other sixteen guard one
  statement, the next line.
- `E/draw.c:452-453`: `mvlineasm4` returns when `pixelsAllowed <= 0`.
- `E/draw.h:79` is `#define MAX_PIXEL_RENDERERED ((1600*1200)+20000 )` and `80` is
  `extern int32_t pixelsAllowed;`. The `#if` of `E/draw.h:88` ends with the term
  `&& MAX_PIXEL_RENDERERED!=0`; with it true, as today, `CLEAR_FRAMEBUFFER` is 0 (89), else 1 (91),
  and `drawrooms` then calls `clear2dscreen()` first (`E/engine.c:2794-2795`).
- `E/engine.c:2777` is `int pixelRenderable = 0;`. `drawrooms` (`E/engine.c:2784`) adds 100 to it
  and sets it to 0 at `MAX_PIXEL_RENDERERED` or more (2807-2809), and nothing reads it but those
  lines; `2811` and `2813` are comments that name the counter; `2812` is
  `pixelsAllowed = 100000000;`, the only refill.
- No other line under `Engine`, `Game` and `Platform` holds one of the three names: the `grep` of
  the command prints 31 lines there, 21 of `E/draw.c`, 3 of `E/draw.h` and 7 of `E/engine.c`.
  `tools/tracespike/port-trace.patch` names `pixelsAllowed`; it is a patch of an older tree that no
  test applies, and it is not touched.

| Guard at `E/draw.c` | In (defined at) |
|---|---|
| 77 | `hlineasm4` (57) |
| 131 | `rhlineasm4` (105) |
| 183 | `rmhlineasm4` (155) |
| 223 | `prevlineasm1` (210) |
| 250 | `vlineasm1` (236) |
| 283 | `tvlineasm1` (261) |
| 337, 348, 359 | `tvlineasm2` (308) |
| 386 | `mvlineasm1` (375) |
| 425 | `vlineasm4` (403) |
| 462 | `mvlineasm4` (443) |
| 534 | `spritevline` (517) |
| 594 | `mspritevline` (574) |
| 674 | `DrawSpriteVerticalLine` (638) |
| 746 | `mhlineskipmodify` (733) |
| 800 | `thlineskipmodify` (783) |
| 906 | `slopevlin` (851) |

**What it does.** Each guarded write takes 1 from the counter. A call of `drawrooms` sets it to
100000000. While nothing calls `drawrooms`, which is every screen with no 3D view, the counter only
falls, and once it is 0 or less the 18 writes are not made and `mvlineasm4` returns: after 100000000
guarded writes since the last call, or after 1410065408 when there was none yet. Evidence 1c met it:
the frame of the main menu with no demo "came out black whenever the machine was busy", the title
loop having drawn enough frames (`docs/evidence/README.md:406-407`; also `53-55`, which counts about
22,000 full frames of 320x200 for the start value). No test of the tree shows it: each frame of
`tests/frames.txt` is a tic of a demo, drawn after a call of `drawrooms`.

**What the original does.** No reference holds one of the three names:
`grep -rIlE "pixelsAllowed|pixelRenderable|MAX_PIXEL_RENDERERED"` finds no file under
`build/refs/ken`, `build/refs/recon-build`, `build/refs/recon` and `build/refs/2003` (the
coordinator, 2026-12-27, after `sh tools/check/fetch_refs.sh`). The first statement of `drawrooms`
in the engine's source is `beforedrawrooms = 0;` (`build/refs/recon-build/ENGINE.C:547`, the
function at 541; `KEN: ENGINE.C:424`, the function at 418), which the tree has at `E/engine.c:2815`,
after the lines that go. The counter is the tree's own addition and goes (AGENTS.md section 2, rule
2: what the original does is not changed; section 3: this tree proves nothing).

**The change.** Files: `Engine/src/draw.c`, `Engine/src/draw.h`, `Engine/src/engine.c`. No other
file. `git diff --numstat` of the coordinator's trial: 19 added and 47 deleted in `draw.c`, 1 and 4
in `draw.h`, 0 and 9 in `engine.c`.

1. `E/draw.c:13-14`: the definition and the blank line after it go.
2. Each of the 18 guard lines goes. The statement it guarded stays and gets the white space the
   guard line had before `if`, byte for byte (tabs and spaces as they are there); nothing else of
   the statement changes. At 386 the statement (387) already has that white space and its line stays
   as it is. At 183 and 359 the two brace lines go as well and each statement between them gets the
   guard's white space; `pixelsAllowed--;` (363) goes.
3. `E/draw.c:452-454`: the `if`, its `return;` and the blank line after them go.
4. `E/draw.h:79-81`: the `#define`, the `extern` and the blank line after them go. Line 88 loses its
   last term, the 27 characters ` && MAX_PIXEL_RENDERERED!=0` from the space on, and then ends
   `&& RENDER_SLOPPED_CEILING_AND_FLOOR`; nothing else of it changes. With the `#define` gone and
   the term left, the name is not defined, the preprocessor reads it as 0, the `#if` is false and
   `CLEAR_FRAMEBUFFER` becomes 1: the build passes and `drawrooms` clears the frame at each call.
5. `E/engine.c:2777` goes. `E/engine.c:2807-2814` go: the three lines of `pixelRenderable`, the
   blank line, the comment, the refill, the comment and the blank line after it.
   `beforedrawrooms = 0;` then follows the blank line that 2806 is.
6. Not changed: the five switches of `E/draw.h:82-86`, the lines that test them and
   `CLEAR_FRAMEBUFFER` ("Not here"); every file under `tests/`; `tools/`.

**The proof** (AGENTS.md section 5, drawing code: the frame test on the frames named). The frames
are all those of `tests/frames.txt`: each keeps its line of `tests/frame-status.txt` (the tests
`exeframe_*`) and its line under `tests/selfframes/` (the tests `frames_*`, the port's own
checksums), and `git diff --stat BASE -- tests` prints nothing. The pull request shows, with output
and exit status: the acceptance command on its base (it fails) and on its head;
`python3 -B tools/frame/status.py --improved BASE` and
`python3 -B tools/trace/status.py --improved BASE`, each with its exit status 1 and not called
passed (no line gets better: the change shows in no frame of the corpus);
`python3 -B tools/check/baseline.py --check BASE` and
`python3 -B tools/check/style.py --check BASE`; the two lines of the engine's source beside the
lines of `drawrooms`; the tests of `build-clang`, `build-uchar` and `build-mingw`, once each on the
head.

**Measured by the coordinator**, 2026-12-27, GCC of the machine, the game files, no emulator,
`LC_ALL=C`, `nice -n 19`, other agents building and playing, on a local commit that is never pushed:
`eca9637`, this change on `45031b1`.

- The command on `45031b1`, `build` made: exit 1 in 5 s; its `grep` prints the 31 lines.
- The command on `eca9637`: exit 0 in 204 s, `100% tests passed out of 194`; again after the breaks,
  exit 0 in 192 s. `git diff --stat 45031b1 -- tests` prints nothing.
- On `eca9637`: `tools/frame/status.py --improved 45031b1` prints
  `status.py: no frame better than in 45031b1`, exit 1; `tools/trace/status.py --improved 45031b1`
  prints `status.py: no line better than in 45031b1`, exit 1; `style.py --check 45031b1`
  (`style: not worse than` and the commit), `baseline.py --check 45031b1`
  (`baseline: not worse than 45031b1`), `layers.py` (118 files), `licences.py` (402 files) and
  `converge.py --check` exit 0.
- `python3 -B tools/check/covered.py 45031b1 HEAD` on `eca9637`: exit 0 in 295 s, 129 plays
  `identical`, and it lists no changed line (the lines of `E/engine.c`, a file of
  `tools/check/simfiles.txt`, are deletions, and `E/draw.c` is no file of that list).
- A first trial took the `#define` out and left the `#if` of `E/draw.h` as it is (step 4): the build
  passed, and the seven frame tests passed with `CLEAR_FRAMEBUFFER` 1
  (`ctest -L "selfframes|exeframe"`, exit 0 in 20 s). The command stopped at its `grep`.
- Not run by the coordinator: `build-clang`, `build-uchar`, `build-mingw`.

**Tested by the acceptance command**, each broken alone on `eca9637`, judged by the whole command,
and undone; the command passed before the first and after the last:

- A name left: with the definition (`E/draw.c:13`) and the guard of `hlineasm4` (77) put back, exit
  1 in 4 s; the `grep` prints `Engine/src/draw.c:13:int32_t pixelsAllowed = 10000000000;` and
  `Engine/src/draw.c:77:` with the guard line.
- The term of the `#if` left with the `#define` gone (the first trial): exit 1 in 5 s; the `grep`
  prints the `#if` line, `Engine/src/draw.h:85:` before it.
- A write gone with its guard: the statement of `E/draw.c:78` made `;`: exit 8 in 196 s,
  `96% tests passed, 7 tests failed out of 194`. The four `exeframe_` tests print
  `status.py: tests/frame-status.txt has equal for 1.5/demo1 180, the port gives indexes` and the
  same for `1.5/demo2 200`, `1.5/demo3 2200` and `own/scuba 220`; the three `frames_` tests print
  `1.5/demo1: first difference at frame 7, tic 24: indexes`,
  `1.5/demo2: first difference at frame 1, tic 6: indexes` and
  `1.5/demo3: first difference at frame 0, tic 3: indexes`.
- Each of the 18 writes gone with its guard, in turn (both statements where the guard has braces),
  judged by the seven frame tests alone, `ctest -L "selfframes|exeframe"`: the table. Fourteen are
  seen, four are not.
- The `return;` of `mvlineasm4` left without its `if`: all of the seven frame tests fail.

| Guard at `E/draw.c` | In | Frame tests that fail, of 7 |
|---|---|---|
| 77 | `hlineasm4` | 7 |
| 131 | `rhlineasm4` | 0 |
| 183 | `rmhlineasm4` | 0 |
| 223 | `prevlineasm1` | 7 |
| 250 | `vlineasm1` | 7 |
| 283 | `tvlineasm1` | 5 (not `exeframe_1.5/demo2`, `exeframe_own/scuba`) |
| 337 | `tvlineasm2` | 6 |
| 348 | `tvlineasm2` | 6 |
| 359 | `tvlineasm2` | 6 |
| 386 | `mvlineasm1` | 7 |
| 425 | `vlineasm4` | 7 |
| 462 | `mvlineasm4` | 7 |
| 534 | `spritevline` | 0 |
| 594 | `mspritevline` | 0 |
| 674 | `DrawSpriteVerticalLine` | 3 (the three `frames_`) |
| 746 | `mhlineskipmodify` | 6 |
| 800 | `thlineskipmodify` | 1 (`frames_1.5/demo3`) |
| 906 | `slopevlin` | 6 |

**Not tested by it**:

- The writes of `rhlineasm4` (`E/draw.c:132`), `rmhlineasm4` (185-186), `spritevline` (535) and
  `mspritevline` (595): gone, the seven frame tests pass. No frame of `tests/frames.txt` is drawn
  through them; their edit is the edit of the fourteen others and is read in the diff.
- `CLEAR_FRAMEBUFFER`: at 1 it changes no frame of the corpus (the first trial); the `grep` alone
  holds the term of the `#if`.
- What a screen with no 3D view shows once the counter has run out, before and after: no test draws
  one ("Decided by the coordinator").
- The white space of the statements that moved: no test reads it; the diff shows it.

**Not here**:

- The renderer switches: `RENDER_DRAW_WALL_BORDERS`, `RENDER_DRAW_WALL_INSIDE`,
  `RENDER_DRAW_CEILING_AND_FLOOR`, `RENDER_DRAW_TOP_AND_BOTTOM_COLUMN` and
  `RENDER_SLOPPED_CEILING_AND_FLOOR` (`E/draw.h:82-86`, each 1), the early returns that test them
  (`E/draw.c:68`, `216`, `240`, `406`, `862`), `CLEAR_FRAMEBUFFER` (`E/draw.h:88-92`,
  `E/engine.c:2794-2795`, a comment at `E/display.c:662`) and the two comment lines above them
  (`E/draw.h:76-77`). No reference holds these names either; M5-11 has the note.
- The three drawing routines that differ from the assembly: M5-04, M5-05, M5-06. They change the
  same functions; this issue merges first, and their line numbers are read again after it.
- `docs/evidence/` and `docs/DIRECTION.md`, which describe the tree of their day.
- A frame of a screen with no 3D view: M5-17 (the EXE's side) and M5-13.

**Decided by the coordinator**:

- A statement that loses its guard moves to the guard's column. Left where it is, it would stand one
  level deeper than the code round it for no reason a reader can see.
- `MAX_PIXEL_RENDERERED` goes with the counter: nothing else reads it but the lines of
  `pixelRenderable` and the `#if`, where it is a constant that is never 0.
- No new test. What would show the fault is a screen with no 3D view held for 100000000 guarded
  writes, about 1,560 frames of 320x200; no harness of the tree draws such a screen yet.

Started on the `master` that first holds this paragraph, 2026-12-27; its files outside `docs/` are
those of `45031b1`.

**Settled before its review**, 2026-12-27, on the author's note. Step 4 gave the term 28 characters
where it has 27; the step's other words decided what goes (the line then ends
`&& RENDER_SLOPPED_CEILING_AND_FLOOR`), and the pull request names the count as its one departure.
The step says 27 since. The pull request calls `45031b1` its base: its branch starts from `0805569`,
whose files outside `docs/` are those of `45031b1`, and a run on either is a run of the same code.
`master` has gained M3-20 since (pull request 289): `Engine/src/engine.c` is then a row of
`tools/check/converge.txt` on the units of `tools/check/engine-sim.txt`; `drawrooms` is none of
them, and with both changes `python3 -B tools/check/converge.py --check` passes (the coordinator, on
its two trials together: `Engine/src/engine.c: 67 not allowed, 24 allowed`).

**Seen by its review** (pull request 290 on the head `2c57e53`, accepted and merged as `36d1981`),
2026-12-27: nothing against the change. The command by the coordinator on `master` at `36d1981`:
exit 0 in 169 s, `100% tests passed out of 194`, the tree clean after it.

- A script of the review made the three files of the head from the base's by steps 1 to 5: byte for
  byte the head's.
- 22 breaks and no survivor: the two the `grep` stops (in 1 s and 4 s); the write of `hlineasm4`
  through the whole command (exit 8, the seven lines of this text word for word); each of the 18
  writes, every count the table's; `return;` left in `mvlineasm4` (7 of 7); and the write of
  `tvlineasm1` again by hand from a clean tree (5 of 7).
- 129 traces kept on the base, in both runs on the head and in `merged`: the same bytes.
- In `merged` (the head with pull requests 278 and 289) the command passes, `converge.py --check`
  passes and `converge.py Engine/src/engine.c` ends
  `Engine/src/engine.c: 67 not allowed, 24 allowed`.
- Notes on this text. The third bullet of "Tested by the acceptance command" and the first of the 18
  writes are one edit (`hlineasm4`): one run serves both. It does not say whether a control is the
  whole command; the review ran the whole command. `master` had gained pull request 278 since the
  base as well as 289.


## M5-11 Converge the drawing and menu code

- Kind: drawing
- Depends: M5-09, M5-10, M3-36
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/check/converge.py Game/src/game.c Game/src/menues.c --zero && python3 tools/frame/status.py --check && ctest --test-dir build -L "retail|replay|own" --output-on-failure'`
- Runs on: data

The rest of `Game/src/game.c` and all of `Game/src/menues.c` against RECON built as 1.5, as M3-14:
in `tools/check/converge.txt` the `game.c` row loses its list and `Game/src/menues.c
build/refs/recon/MENUES.C` is added.
Two things stay out. `getpackets()` and the network menus are left as they are; M10 replaces them.
The CD check (`RECON: GAME.C:7950-7954`, `testcd`) asks the platform layer, which answers that the
disc is present: an allowlisted hunk with the reason "a call into the platform layer".

Found by M2-15 in `Engine/src`, owned by nothing yet, settled when this issue is brought to
standard: mode setting is not the engine's (`getvalidvesamodes` sets `vidoption = 1`,
`_setgamemode` returns 0 always, so the fallback of `G/game.c:8333-8341` never runs, and there is
no early return for an unchanged mode, `KEN: ENGINE.C:2080-2081`); `printext256` shows a frame in
the middle of drawing (`_updateScreenRect`, `E/engine.c:7725`, where `KEN: ENGINE.C:6165-6192`
has no such call).

Known since M5-10 was brought to standard (2026-12-27), not looked into; line numbers are those of
`45031b1`, and M5-10 takes 3 lines out of `E/draw.h` before 82, 2 out of `E/draw.c` before 68 and
more after it, and 1 out of `E/engine.c` before 2794. The tree has five renderer switches,
`RENDER_DRAW_WALL_BORDERS`, `RENDER_DRAW_WALL_INSIDE`, `RENDER_DRAW_CEILING_AND_FLOOR`,
`RENDER_DRAW_TOP_AND_BOTTOM_COLUMN` and `RENDER_SLOPPED_CEILING_AND_FLOOR` (`E/draw.h:82-86`), each
defined 1. A drawing routine returns at once when its switch is 0 (`E/draw.c:68`, `216`, `240`,
`406`, `862`), and `CLEAR_FRAMEBUFFER` (`E/draw.h:88-92`) is 1 when one of them is 0: `drawrooms`
then calls `clear2dscreen()` first (`E/engine.c:2794-2795`). No reference holds one of the six names
(`grep -rIl` under `build/refs/ken`, `recon-build`, `recon` and `2003`: no file). With the five at 1
none of it runs; whether they go, and with which proof, is for the issue that owns `E/draw.c`.

Known since M3-19 was brought to standard (2026-12-27), not looked into. Counts are those of
`converge.py` on `3ce7cdc` with a row that has no list: 351 hunks in 74 units, of which the 26 units
of `tools/check/game-sim.txt` hold 66.

- `cheats` has 28 hunks. It changes simulation state from the keyboard outside the tic and no demo
  runs it: this issue says which proof those hunks get, or gives them an issue of their own.
- The `(file)` unit has 10 hunks, declarations of drawing, network and menu code; `checksync`,
  `weapon_amounts`, `nonsharedkeys`, `main`, `Startup`, `checkcommandline`, `Logo`, `getnames` and
  `dobonus` are off the list too. `getpackets` (12) and `faketimerhandler` (6) are M10-06's.
- The field `fakeplayer` (`G/duke3d.h:487`) is read by `dispVersion` (`G/game.c:1152`) alone and
  goes with that reader; with it the 920 of the size check after `struct player_struct` changes.
- `binscreen()`: M3-36 leaves its hunk of `gameexit` not allowed until the original's text screen is
  drawn. `animatesprites` (`G/game.c:6097-6098`) has the pair of cases `FRAMEEFFECT1` and
  `FRAMEEFFECT1_13CON` that M8-08 has a note on.

Moved here from M3-19, where M3-18 left it (2026-12-27), not looked into. Line numbers are those of
`c05ebc6`; M3-18 adds 29 lines to `G/game.c` after line 1888, and the numbers beyond it move by 29.
Neither `CHECK_XDUKE_REV` nor `_DEBUG_NETWORKING_` is defined in the tree (`git grep`), so the
compiler does not see the blocks under them: in `getpackets` the `printf` of `G/game.c:457-459` and
the `case 131` of `722-726`; in `getnames` the blocks that start at `G/game.c:7833`, `7866` and
`7935`; in `G/duke3d.h:405-407` the field `rev`. M3-18 takes the two such blocks of `G/premap.c`
out, and with the lines round them the packet 132 that `enterlevel` sent and the only store of
`ud.mapCRC[myconnectindex]`. What the compiler still sees after it: the `case 132` of `getpackets`
stores `ud.mapCRC[other]` (`G/game.c:728-730`), and `G/game.c:1155` and `1202` read `ud.mapCRC`.
`RECON: GAME.C`, `PREMAP.C` and `DUKE3D.H` hold none of the names `mapCRC`, `CHECK_XDUKE_REV`,
`_DEBUG_NETWORKING_` and `ud.rev` (`grep -c`: 0 in each).

Known since M3-40 (pull request 297, 2026-12-28), found by its author and read by the coordinator:
in `displayrooms`, under `if(screencapt)`, the tree stores 254 in `walock[MAXTILES-1]` and, after
`setviewback()`, 1 (`G/game.c:3312` and `3446` on `fa5a344`). That is the 2003 release
(`2003: GAME.C:2817`, `2950`), the branch `APPVER_DN3DREV < AV_DR_DN3D15` of
`RECON: GAME.C:3019-3020` and `3160-3161`. The 1.5 build stores 199 (`RECON: GAME.C:3022`) and has
no second store (`RECON: GAME.C:3164-3166`, commented out); 1.4 and earlier store 255 and 190
(`RECON: GAME.C:3017-3018`, `3158-3159`). No trace holds `walock[]`; what the art cache does with
the tile differs. This issue makes the two lines the 1.5 text.

## M5-12 Start-up palettes and fades

- Kind: non-simulation
- Depends: M5-01
- Traces: unchanged
- Acceptance: `ctest --test-dir build -L palettes --output-on-failure`
- Runs on: data

From `tools/tracespike/palseq.py`: the oracle logs every palette the EXE writes to the VGA DAC from
start-up through the logos into DEMO1, 200 tics; `tests/palettes/1.5.txt` holds one checksum per
palette, repeats dropped. The port logs the palettes it sets (`DN3D_PALLOG`). CTest label
`palettes`: the two lists are equal from the first shared palette on. Known: 1.5 writes no palette
before its first frame, the tree writes one (evidence 1a); remove that for 1.5.

Found by M2-15, owned by nothing yet, settled when this issue is brought to standard: on DOS a
palette shows when it is written to the DAC (`KEN: VES2.H:706-732`), in the port with the next
shown frame; and `palto` (`G/menues.c:4142`) lacks the wait of one retrace before each step
(`RECON: MENUES.C:3179-3180`, `limitrate`). So a loop of fades shows no steps. This issue compares
the lists of palettes, not when they show.

## M5-13 The 2D screens not compared yet

- Kind: drawing
- Depends: M5-11
- Traces: unchanged
- Acceptance: `python3 tools/frame/status.py --improved origin/master`
- Runs on: data

Add frames of the logo and title screens, the bonus screens, the overhead map, the load and save
menus with one save present, the help and credits pages and the quit prompt to `tests/frames.txt`,
with their EXE checksums, and make the port equal on each. One pull request per screen that needs
a code change; screens that are already equal may share one.

Known since M3-07 was brought to standard (2026-12-13), not looked into: in the screen after
the last level of the first episode, `dobonus` reads `bossmove[t+2]` with `t` up to 30 on an
array of 30 (`RECON: GAME.C:9534` and `9579`; `Game/src/game.c` 9662 and 9707 on `7caad98`).
What lies after the array on the stack of `dobonus` in the 1.5 EXE was not read; the tree
reads past its own array there. `dobonus(0)` is called by `main` alone (`RECON:
GAME.C:8447`), so no trace shows it. The frame of that screen, which this issue adds, shows
it or does not; where it does, the read becomes explicit code that cites the EXE address,
as M3-07 did for `sprite[-1]`.

## M5-14 1.4 screens and start-up

- Kind: drawing
- Depends: M4-01, M5-12, M5-13, M5-16
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/frame/status.py --improved origin/master && ctest --test-dir build -L palettes --output-on-failure'`
- Runs on: data

The 1.4 code differs from 1.5 outside the simulation (`RECON:`, conditionals on `AV_DR_DN3D15` and
`AV_DR_DN3DGPLSRC`: `displayrooms` 8, `main` 7, `getnames` 6, `enterlevel` 5, `Startup` 3, `Logo` 2
and others; evidence 1e). Add each as a run-time branch citing the 1.4 EXE address. Add the 1.4
frames of the screens of M5-08, M5-09 and M5-13 and `tests/palettes/1.4.txt`.

Known since M3-33 was drafted (2026-12-27), not looked into: `getnames` is called in `main` after
`sendlogon` (`G/game.c:8273`), where the 1.4 build calls it (`RECON: GAME.C:8318-8319`); the 1.5
build calls it at the end of `Startup` (`7859-7861`). M3-33 leaves the call where it is. The 1.4
source has the same unbounded copies of the name and the same order of start-up as 1.5; where a name
of 32 characters or more lands in the 1.4 EXE was not read.

## M5-15 The renderer holds no pointer in 32 bits, and -no-pie goes

- Kind: drawing
- Depends: M3-09, M3-22, M5-04, M5-05, M5-06
- Traces: unchanged
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ! readelf -h build/duke3d | grep -q "EXEC " && ctest --test-dir build -L "unit|retail|replay|own|selfframes" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Filed on 2026-12-13, when M3-09 was brought to standard; to be brought to standard itself
before it starts. The program is linked with `-no-pie` because code keeps pointers in 32-bit
integers. M3-09 takes the CON words out of that and M3-22 SE 21; the renderer is left.
`FP_OFF` of `Engine/src/platform.h` is `((int32_t)(x))`; `Engine/src/engine.c` has 11 uses of
it and 26 casts `(int32_t)(intptr_t)` (`grep -c`, at `bd95553`). From the drafting agent of
M3-09: GCC counts 17 casts `of different size` in that file; a copy of the change of M3-09
linked without `-no-pie` ends at a segmentation fault at start in `clearbufbyte`, called by
`initfastcolorlookup`, and 129 of 159 tests fail; with that one cast moved by hand the stop
moved to the next. M2-20 gives the Windows program a fixed image base for the same reason.
The sentence of M1-05 that M3-09 removes `-no-pie` is this issue's.

To measure first: the casts by file once M5-04 to M5-06 have rewritten the drawers; which of
them the frame test reaches; the lines of `CMakeLists.txt` that carry `-no-pie` and the image
base of the Windows build; what a macOS build needs, where no address fits 32 bits.

## M5-16 Frame hashes of 1.4 from the EXE

- Kind: non-simulation
- Depends: M5-01
- Traces: unchanged: the check compares the three 1.4 traces of its runs with the committed ones.
- Acceptance: `sh tools/oracle/regen.sh --check --frames --only 1.4/`
- Runs on: data

Goal: the 14 frames of 1.4 that evidence 1e measured, from the 1.4 EXE, in the form of M5-01. The
tool does not change: the capture needs `preflip`, `flipped`, `rand`, `totalclock`, `lockclock` and
`lastvisinc`, which `tools/oracle/addr/1.4.json` has (`EXE 1.4 0x23586`, `0x2358b`, `0xe25e4`).

**The change:** `tests/frames.txt` gets 14 lines: `1.4/demo1` at 200, 600, 1000, 1800, 2600 and
3400; `1.4/demo2` at 100, 800, 1500 and 2100; `1.4/demo3` at 200, 600, 1000 and 1500. The tics
of DEMO2 are those of evidence 1e; the others are the drafting agent's. Then
`tests/frames/1.4/demo1.txt`, `demo2.txt`, `demo3.txt` of 6, 4 and 4 lines, written by
`sh tools/oracle/regen.sh --frames --only 1.4/`. No other file.

**Measured by the drafting agent**, on the spike over `7caad98`:

- On the tree of M5-01 the command exits 2 and prints `regen.sh: no line of tests/corpus.txt
  starts with 1.4/ and has frames in tests/frames.txt`.
- With the change it exits 0 in 167 s, printing `1.4/demo1: identical: 3808 tics`,
  `1.4/demo1: frames identical: 6`, `1.4/demo2: identical: 2162 tics`, `1.4/demo2: frames
  identical: 4`, `1.4/demo3: identical: 1657 tics` and `1.4/demo3: frames identical: 4`.
- The 14 lines of one set of three runs by hand (`dostrace.py --frames`, 183, 131 and 109 s, the
  three at once) equal those of a second set and those `regen.sh --frames --only 1.4/` wrote
  (167 s for its three). The three traces were `identical: 3808 tics`, `2162`, `1657`, and
  the write left `tests/traces/1.4/` as it was (`git status`).
- The DEMO2 captures were read with the check of M5-01: VGA memory equal to `pmemsave`, the
  colour of every pixel equal to the DAC, 0 pixels differ in each of the 4.
- With the `rand()` step left out of the capture, 13 of the 14 lines are the same and DEMO2 tic
  2100 differs (indexes `0f529dff` against `0f68bafa`, palette equal); its trace is the same.
  That is the chaingun frame of evidence 1e, and the proof that M5-01's step is needed.

**Tested by the acceptance command:** the 14 lines and the 3 traces of 1.4. A checksum of a
results file changed fails it as in M5-01 (not repeated on 1.4).

**Not tested by it:** the `rand()` step: no command breaks it, the author sees it by changing
the line of tic 2100 or by the wrapper above. A frame of 1.4 in a fade; the CD check of 1.4
(1e).

**Not here:** the port's 1.4 side (M5-14); 1.3D.

Known since the first review of pull request 223 (M5-01), 2026-12-20: the head comment of
`tools/oracle/regen.sh` gives two usages and "Exit 1 when a checked line is not identical";
it does not name `--frames`. This change gives it the usage with `--frames`.

## M5-17 The frame with no demo

- Kind: non-simulation
- Depends: M5-01
- Traces: unchanged
- Acceptance: `sh tools/oracle/regen.sh --check --frames`
- Runs on: data

Not brought to standard: nobody has tried it. This text says what is known and what is
measured first. The command is M5-01's, with the new line in `tests/frames.txt`; it is set
again when the issue is brought to standard.

Known from evidence 1c and from the harness (`tools/tracespike/dostrace.py --menu-frame
PREFIX:CLOCK`, read and not run): with no demo (`--args /dNONE.DMO`, 1.5) the game sits in the
main menu over its tiled background and no tic runs, so there is no `domovethings()` entry to stop
at. The harness stops at `flipped`, masks the timer, writes `totalclock` (1000 in 1c), and
redraws twice with the state of `rand()` set to 1. The port's frame of that screen differs by
6423 pixels (the menu's entries; 1c); the background is equal. A corpus line has TICS and a
demo, so this frame does not fit `tests/corpus.txt`: the author decides where it lives (a line
of `tests/frames.txt` whose NAME is no corpus line, or a mode of `frames.py`) and how
`regen.py` compares it.

The author measures first: that two runs give equal lines, alone and beside another emulator;
that the frame read is the page shown and the palette the DAC's (the check of M5-01); how a run
with no demo ends without the 3600 s limit. Menus with keys (`--frame-key`: one key marked
pressed in `KB_KeyDown[]` per redraw; `keydown` is in `1.5.json` and `1.4.json` and not in
`1.3d.json`) come with M5-13, which names those frames. A keyed frame ends its run, since the
menu stops the demo, and its trace is not compared.

**Not here:** the port's side; the other screens of M5-13.

## M5-18 The EXE's rand() in the port

- Kind: fix
- Depends: M5-02
- Traces: unchanged: no committed trace changes (the 127 traces of the command are identical, and none can show this fix: of the 18 sites of `rand()` three write simulation state, in the input of a bot, which a playback does not run, see "Why no demo shows it"); `tests/selfframes/1.5/demo2.txt` and `demo3.txt` are written again (20 and 19 lines change, demo1 none)
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && sh tools/check/fetch_refs.sh && ctest --test-dir build -R "^plat_rand$" --no-tests=error --output-on-failure && ctest --test-dir build -R "^plat_frame_held$" --no-tests=error --output-on-failure && ! nm build/duke3d | grep -qwE "rand|srand" && ctest --test-dir build -L "^selfframes$" --no-tests=error --output-on-failure && ctest --test-dir build -L "^exeframe$" --no-tests=error --output-on-failure && ctest --test-dir build -L "retail|replay|own|unit" -j8 --no-tests=error --output-on-failure && python3 -B tools/trace/status.py --check && python3 -B tools/frame/status.py --check && python3 -B tools/check/converge.py --check'`
- Runs on: data

Goal: every `rand()` of the game is the generator of the DOS EXE's C library, the project's copy
named by AGENTS.md section 7, with its state 1 before the second redraw of a held frame, as the
EXE's capture sets it; and the port never calls the host's `rand()` or `srand()`. This text
replaces the line of M5-02's old text that put the generator in `Game/src/crand.c`.

This issue is for the author who has read AGENTS.md and this text and nothing else. Measured by
the drafting agent on 2026-12-20: the commit of M5-18 (`89d8782`) on the commit of M5-02
(`62d4050`) on `50294ad`, local, never pushed; GCC 16.2.1, Clang 23.1.7, MinGW-w64 GCC 16.2.0
under Wine 11.23, the game files. No byte of a game file is in this text.

M5-02 was merged as `ccf65f0` on 2026-12-27; other pull requests merged before it moved lines of
`Game/src/player.c` and `Game/src/game.c`. The coordinator carried the change of `89d8782` onto
`ccf65f0` (its diff without the two self-frame files, which were written again there; a local
commit, never pushed) and measured again: "Measured by the coordinator", which is newer than
"Measured by the drafting agent" and decides between them. The line numbers of the tree under "What
the tree has", "What the original does" and "Why no demo shows it" are those of `ccf65f0`.

**What the tree has**, at `ccf65f0`.

- The host's `rand()`. The calls (`grep -nE "(^|[^_A-Za-z])(rand|srand) *\(" Game/src
  Engine/src Platform/src`, comments left out): `Game/src/sounds.c` 344, 345, 455, 456;
  `Game/src/player.c` 1528, 1542, 1545, 1551, 1695, 1696, 1741, 1742, 2197, 4077, 4081, 4261;
  `Game/src/game.c` 5658, 10003; `Game/src/premap.c` 1157; and `srand(plat_clock_ms())` at
  `Engine/src/display.c:292`. `Engine/src/multi.c:544` is a comment. `nm build/duke3d` lists
  `U rand` and `U srand` of the C library.
- The committed `tests/selfframes/1.5/demoN.txt` hold what glibc's numbers draw: with the
  EXE's generator 20 lines of demo2 and 19 of demo3 change (below). Which of the sites draws
  them was not looked into. None of the 94 frames of `tests/frames.txt` draws with `rand()`:
  a build with the host's generator and a build with `plat_rand` wrote the same status file
  (first round, `2c7118b`; not run again on `89d8782`).

**What the original does.**

- The three EXEs hold the same generator, `state = state * 0x41c64e6d + 0x3039`, the result
  `(state >> 16) & 0x7fff`, the state initially 1 in the LE data object. EXE 1.5: the routine at
  0xaa3ef (`push edx; call 0xaa3e9; test eax,eax; je; imul edx,[eax],0x41c64e6d; add edx,0x3039;
  mov [eax],edx; mov eax,edx; shr eax,0x10; and eax,0x7fff; pop edx; ret`), its getter at
  0xaa3e9 (`mov eax,0xe25a4; ret`). EXE 1.4: routine 0xa927f, getter 0xa9279, state 0xe25e4.
  EXE 1.3D: routine 0x9e875, getter 0x9e86f, state 0xd1898.
- No `srand` is called. In each EXE the only reference to the state's address is the `mov
  eax,imm32` of the getter (a scan of every fixup of the code object, and of the raw bytes of
  the code and of every data object, for the address: one fixup, none raw); the getter is
  called from two functions only: the generator, and the function that stores a value through
  it, the `srand` of the C library (`push edx; mov edx,eax; call getter; test eax,eax; je;
  mov [eax],edx; pop edx; ret`; EXE 1.5 0xaa413, EXE 1.4 0xa92a3, EXE 1.3D 0x9e899). A scan of
  the code for `E8 rel32` calls of that function, `E9` jumps to it, and fixups that name its
  address: none in the three EXEs.
- EXE 1.5 has 18 calls of the generator: 0x1dc48, 0x266ef, 0x4dca2, 0x4dd80, 0x4de16, 0x4deba,
  0x4e837, 0x4e849, 0x4eacd, 0x4eadf, 0x4f934, 0x53d93, 0x53db2, 0x54bde, 0x60364, 0x60374,
  0x607f4, 0x60807 (the scan: `E8` calls to 0xaa3ef); EXE 1.4 18, EXE 1.3D 15. `RECON:` has 18
  in the 1.5 source, each in a block that is compiled: `SOUNDS.C:376, 377, 487, 488` (pitch),
  `PLAYER.C:1933, 1947, 1950, 1956` (chaingun), `2231, 2232` (freezer), `2447, 2448` (shrinker),
  `2908` (the knuckle sound in `doincrements`), `6350, 6354, 6534` (the bots' input,
  `computergetinput`), `GAME.C:5416` (the viewscreen static) and `9925` (`dobonus`). The tree's
  sites are the same 18, at `player.c:4077`, `4081` and `4261` for the bots, `player.c:2197` for
  the knuckle sound, `game.c:10003` for `dobonus`, `game.c:5658` for the static.
- In blocks that 1.5 does not compile: `PLAYER.C:1694, 1825, 2286, 2287, 2362, 2363` (`#ifdef
  WW2WEPDISPLAY`, which `PLAYER.C:1-9` defines under `WW2` alone), `MMULTI.C:102, 274, 275`
  (`SIMULATEERRORS`, 0 at `MMULTI.C:23`), `GAMEDEF.C:10722` (`EDUKE`). `RECON: PREMAP.C` has no
  `rand()`: `premap.c:1157`, the bots' names, is the other port's and is M3-31's.

**Why no demo shows it.** The 18 sites, by what they write: `computergetinput` (the bots'
input, `player.c:4077`, `4081`, `4261`) writes `syn->bits` and the goal sector: simulation;
`doincrements` (`player.c:2197`) chooses which of two sounds plays, no simulation field;
`sounds.c` 344, 345, 455, 456 choose the pitch of a sound; `displayweapon` (`player.c:1528` to
`1742`, 8 sites) and `animatesprites` (`game.c:5658`) draw; `dobonus` (`game.c:10003`) draws the
bonus screen. `computergetinput` has one call, in `faketimerhandler` (`RECON: GAME.C:758-759`;
`Game/src/game.c:838-839`), after the line that returns when `ready2send` is 0 (`RECON:
GAME.C:720`; `game.c:775`). `playback` sets `ready2send` to 0 before its loop (`RECON:
GAME.C:8697`; `game.c:8757`; `enterlevel`, which sets it through `resettimevars`, `RECON:
PREMAP.C:1280`, runs before that line), and the stores of 1 in `GAME.C` test `ud.recstat != 2`
first (`RECON: GAME.C:2467-2469`, `2578-2580`, `6832`); the others are in `MENUES.C`, where a
key starts or loads a game. A demo plays the inputs it holds, a bot's among them, and makes
none: no playback, whatever the header of its demo, runs the three sites; they run in a live
game with bots alone. The drafting agent measured besides that the header of each of
`1.5/demo1`, `demo2` and `demo3` has one player and `playerai` 0 (the count at bytes 10 and
26), and that `tools/trace/mkdemo.py` allows one player (`HEADER`, `players`: 1 to 1). No
trace of the corpus holds a value that `rand()` made, and none moves with this change; what
proves the fix is the generator's code in the EXE, as AGENTS.md section 5 asks of a fix that
no demo reaches.

**What the pull request shows** (AGENTS.md section 5; `docs/backlog/SKEPTIC.md` rows 6 and 11),
and no more of the EXE than this: the disassembly of the generator (EXE 1.5 0xaa3ef), of its
getter (0xaa3e9) and of the store function (0xaa413), each with what it does as one line (the
instructions under "What the original does"); the list of the 18 call addresses of 0xaa3ef
beside the 18 lines of `RECON:` that call `rand()`: the two lists have the same length. Which
function each address lies in is not asked for: AGENTS.md section 7 names the routine and
the source names the calls. The same three addresses for EXE 1.4 and 1.3D only if the pull
request claims them. `python3 -B tools/trace/status.py --improved BASE`
for BASE the commit it is based on: on the status file that is the base's, as under `Traces:
unchanged`, the tool exits 1 with `no line better than` (measured below): that is not
SKEPTIC row 5, which asks for `worse than`.

**The change**, one commit (`89d8782`), 11 files, 116 lines added and 45 removed
(`git diff --stat 62d4050 89d8782`); the coordinator's commit of it on `ccf65f0` has the same 11
files and the same counts.

1. `Platform/src/plat_rand.h` and `plat_rand.c` (new, `GPL-2.0-or-later WITH
   AdditionRef-Build-linking-exception`): `i32 plat_rand(void)` and `void plat_rand_set(u32
   state)`; `static u32 rand_state = 1`. Comments word for word, both files: `// The C library's
   rand() of the DOS EXE, not the host's.`; in the header: `// EXE 1.5 0xaa3ef: state = state *
   0x41c64e6d + 0x3039; the result is (state >> 16) & 0x7fff.` and `// The state, 1 at start-up
   (EXE 1.5 0xe25a4).` The unsigned arithmetic is the `imul` low 32 bits and the logical `shr`.
   The generator is in the platform layer, which Engine and Game may call and which names
   neither (`layers.py`), so that `plat_frame.c` can set the state.
2. `Game/src/duke3d.h`, after `#define TRAND krand()`: `// The C library's rand() of the DOS EXE
   (plat_rand.h), not the host's, for every file that includes` / `// this one.`, `#include
   <plat_rand.h>`, `#define rand() plat_rand()`. The sources stay `rand()` (`converge.py` sees no
   hunk, and AGENTS.md section 7 asks for the project's copy). Every `.c` of `Game/src` that
   includes `duke3d.h` sees it: 19 of the 23 files, among them `sounds.c`, `premap.c`,
   `player.c` and `game.c`, which hold every call; the four that do not (`animlib.c`,
   `cvars.c`, `sound_off.c`, `version.c`) call no `rand()`. `Engine/src` and `Platform/src`
   call none; `Engine/src/multi.c:544` is a comment. The proof that no file reaches the host's
   is the link: `nm build/duke3d | grep -wE "rand|srand"` prints nothing (the command's step).
3. `Engine/src/display.c`: `_platform_init` loses the comment `// FIX_00061: "ERROR: Two players
   have the same random ID" too frequent cuz of internet windows times`, the line
   `srand(plat_clock_ms());` and the blank line after. It seeded the host's generator, which
   nothing reads once every `rand()` is `plat_rand()`; the EXE seeds nothing (above).
   `plat_clock_ms` has no caller left (`Platform/src/plat_clock.h:19`): left, not this issue's.
4. `Platform/src/plat_frame.c`: at the first redraw of a held tic, `plat_rand_set(1)`; the comment
   of the branch ends `passes, and the state of rand() is 1 after it, as the EXE has it.`
   `plat_frame.h`: the comment of `plat_frame_show` says so (`the first redraw writes nothing and
   sets the state of plat_rand` / `to 1.`).
5. `tests/unit/test_plat_rand.c` (new): the first five values from state 1 are 16838, 5758, 10113,
   17515, 31051 (the first is `(1 * 0x41c64e6d + 0x3039) >> 16`, which is 1103527590 >> 16 = 16838;
   the others follow by the same recurrence), and `plat_rand_set(1)` starts them again. Its two
   comments, word for word:
   `// plat_rand: the generator of the DOS EXE's C library (EXE 1.5 0xaa3ef) from state 1.` on the
   line after the SPDX line (`GPL-2.0-or-later`: a test), and
   `// The first five values from state 1, and the state set again.` over `main`.
   `tests/unit/test_plat_frame.c`, case `held`: `plat_rand_set(5)`, then after the first redraw
   `plat_rand() == 16838`; its comment:
   `// The first redraw leaves the state of plat_rand at 1: its first value is 16838.`
6. `CMakeLists.txt`: `Platform/src/plat_rand.c` joins `plat`; test `plat_rand` (label `unit`,
   `test_plat_rand`), comment `# The generator of the DOS EXE's C library.`
7. `tests/selfframes/1.5/demo2.txt` and `demo3.txt`, written again with `python3 -B
   tools/frame/selfframes.py 1.5/demoN --exe build/duke3d --write` (GCC): 20 and 19 lines
   change, in the indexes alone; no TIC and no PALETTE changes; `demo1.txt` is the same.
   The tics (the number of tics begun, as the file has them): demo2: 1047, 1053, 1056, 1059,
   1062, 1065, 1242, 1245, 1248, 1251, 1254, 1257, 1260, 1263, 1266, 1269, 1272, 1275, 1278,
   1281; demo3: 1689, 1695, 1731, 1734, 1737, 1740, 1887, 1890, 1893, 1896, 1971, 1974, 1977,
   1980, 2004, 2010, 2952, 2955, 2958.

**Measured by the drafting agent**, 2026-12-20, `nice -n 19`, other agents running, on `50294ad`,
`62d4050` and `89d8782`. Round two measured the same change on `f6ade41` (`7cabe5c`, `152928f`);
what is said of it is marked with its commit.

- The command on `62d4050` (the base of this issue), `build` already made: exit 8 after 7
  seconds, at its first `ctest`: `No tests were found!!!` for `-R "^plat_rand$"` (after
  `fetch_refs.sh`, which fetches the sources once). That is the failing state the pull request
  shows.
- The command on `89d8782`, `build` already made: exit 0 twice, in 396 and 309 seconds. Its
  steps print `100% tests passed out of 1` (`plat_rand`; 0.02 and 0.00 seconds), `out of 1`
  (`plat_frame_held`), nothing for `nm`, `out of 3` (`selfframes`; 46.45 and 44.15 seconds),
  `out of 3` (`exeframe`; 61.14 and 42.11), `out of 178` (`unit|retail|replay|own`; 280.92 and
  220.79; 177 on `62d4050`: `plat_rand`), and nothing for the three scripts.
- `nm build/duke3d | grep -wE "rand|srand"`: on `62d4050` `U rand@GLIBC_2.2.5` and
  `U srand@GLIBC_2.2.5`; on `89d8782` nothing (`plat_rand` is `T`, as is `plat_rand_set`).
  `grep -rnE "(^|[^_A-Za-z])(rand|srand) *\(" Game/src Engine/src Platform/src` on `89d8782`
  finds no `srand`, no call of `rand` outside `Game/src` (the one hit of `Engine/src` is the
  comment `multi.c:544`) and in `Game/src` the macro line of `duke3d.h` and the 19 calls of
  "What the tree has" (`sounds.c` 4, `player.c` 12, `game.c` 2, `premap.c` 1), which the macro
  turns into `plat_rand()`.
- `python3 -B tools/trace/status.py --improved 62d4050` on `89d8782`, whose status file is the
  base's: `status.py: no line better than in 62d4050` on stderr, exit 1. That is what a fix
  with `Traces: unchanged` prints; SKEPTIC row 5 is `worse than`, which it does not print.
- The self frames. Before the files are written again, `selfframes.py NAME --exe build/duke3d`
  (GCC) on `89d8782` with the files of `62d4050`: `1.5/demo1: identical: 901 frames` (8
  seconds), `1.5/demo2: first difference at frame 348, tic 1047: indexes` (21),
  `1.5/demo3: first difference at frame 562, tic 1689: indexes` (12): the same two places the
  review of M3-21 saw in a MinGW build under Wine. After `--write`: 901, 1311 and 1078 lines,
  as before, and no line differs from the files this commit commits, which are the files of
  `152928f` (round two): 0, 20 and 19 lines differ from the files of `62d4050`, in the indexes
  alone (the tics are listed under "The change"). `1.5/demo1` does not change.
- GCC, Clang and MinGW under Wine, each `--write` from its own build, on `89d8782`: GCC and
  Clang give the same files for `demo2` and `demo3` (`cmp` exit 0), and for `demo1` differ in 5
  lines, at the tics 492, 738, 1197, 1875 and 2490: the five that M5-03 names for `1.5/demo1`,
  which the weapon's read past `sintable[]` explains. GCC and MinGW under Wine give the same
  three files, 901, 1311 and 1078 lines, no line different. So with the EXE's generator the
  self frames of a host GCC build are what a Wine build draws; `build-clang` differs from them
  in the five lines of `demo1` until M5-03.
- Clang: `ctest -L "^exeframe$"`: 3 of 3, exit 0, 25 seconds. MinGW under Wine on `89d8782`,
  the label list `unit|retail|replay|own`: 169 of 169, exit 0, 218 seconds; `exeframe`: 3 of 3,
  exit 0, 44 seconds; `wineserver -k` under the prefix afterwards (it found no server).
  `build-uchar` (`-funsigned-char`), the label list, `exeframe` and `selfframes`: 184 of 184,
  exit 0, 356 seconds.
- On `89d8782`: `style.py --check 50294ad` exit 0, `layers.py` exit 0 (117 files),
  `licences.py` exit 0 (384 files), `baseline.py --check 50294ad` exit 0 ("not worse"),
  `converge.py --check` exit 0 (the counts hold: the macro makes no hunk).

**Measured by the coordinator**, 2026-12-27, GCC 16.2.1, `LC_ALL=C`, `nice -n 19`, an empty `TMPDIR`
for each run, while a review and an author's emulators ran on the machine: on `ccf65f0` and on the
change carried onto it.

- The command on `ccf65f0`, from a tree without `build`: exit 8 in 35 seconds, at its first `ctest`:
  `No tests were found!!!` for `-R "^plat_rand$"`. That is the failing state the pull request shows.
- The command on the change, twice, the second on what the first left: exit 0 in 253 and 241
  seconds. Each prints `100% tests passed out of` 1, 1, 3, 3 and 178 (the label list plays 177 on
  `ccf65f0`) and `converge.py: the counts of tools/check/converge.json hold`; `TMPDIR` was empty and
  `git status --porcelain` printed nothing after each.
- The self frames with the files of `ccf65f0`, before they are written again:
  `1.5/demo1: identical: 901 frames`, `1.5/demo2: first difference at frame 348, tic 1047: indexes`,
  `1.5/demo3: first difference at frame 562, tic 1689: indexes`. `--write` for `demo2` and `demo3`:
  `wrote 1311 frames` and `wrote 1078 frames`; `git diff --numstat` gives 20 lines of `demo2.txt`
  and 19 of `demo3.txt`; the two files are byte for byte those of `89d8782`, so the tics of step 7
  hold.
- `nm build/duke3d`: on `ccf65f0` `U rand@GLIBC_2.2.5` and `U srand@GLIBC_2.2.5`; on the change
  neither, and `T plat_rand` and `T plat_rand_set`.
- On the change: `baseline.py --check ccf65f0` exit 0 (`baseline: not worse than`),
  `style.py --check ccf65f0` exit 0, `licences.py` exit 0 (`licences: no finding in 384 files`),
  `layers.py` exit 0 (`layers: no finding in 117 files`), `tools/trace/status.py --improved ccf65f0`
  exit 1 (`status.py: no line better than in`), `tools/frame/status.py --improved ccf65f0` exit 1
  (`status.py: no frame better than in`): the two status files are the base's.
  `tools/frame/status.py --check`, a part of the command, passes on `ccf65f0` and on the change with
  the one status file: no frame of `tests/frames.txt` that the port plays changes with the
  generator.
- Not run by the coordinator: `build-clang`, `build-uchar` and `build-mingw`; the drafting agent's
  runs of them are on `89d8782`.

**Breaks**, each alone on `89d8782` by the drafting agent and again by the coordinator on its commit
on `ccf65f0`, 2026-12-27, with a control before the first and after the last; each with the part of
the command that stops it, and the output the coordinator saw:

- `plat_rand_set(1)` of the first redraw taken out of `plat_frame_show`: `-R "^plat_frame_held$"`,
  exit 8 in 0 seconds; `tests/unit/test_plat_frame.c:146: assertion failed: plat_rand() ==
  16838`.
- The multiplier written `0x41c64e6fu`: `-R "^plat_rand$"`, exit 8 in 0 seconds; `tests/unit/
  test_plat_rand.c:16: assertion failed: plat_rand() == first[i]`.
- `#define rand() plat_rand()` taken out of `duke3d.h`: the `nm` step, exit 1; the command stops
  there, with no output of its own (`nm build/duke3d` then lists `U rand@GLIBC_2.2.5`).
- `srand(plat_clock_ms());` put back in `_platform_init`: the same step, exit 1
  (`U srand@GLIBC_2.2.5`).
- A call written `plat_rand()` in place of `rand()` (`Game/src/player.c`, the line of
  `weapon_xoffset += 1-(rand()&3);`): `python3 -B tools/check/converge.py --check`, exit 1;
  `Game/src/player.c: 12 not allowed, committed 11`.
- The two files of the self frames left as `ccf65f0` has them: `-L "^selfframes$"`, exit 8 in 30
  seconds, 2 of 3 fail; `1.5/demo2: first difference at frame 348, tic 1047: indexes` and
  `1.5/demo3: first difference at frame 562, tic 1689: indexes`.

The mask of `plat_rand` written `0xffffu`: `-R "^plat_rand$"`, exit 8 in 0 seconds, the same line of
`test_plat_rand.c`.

**Tested by the acceptance command**, each thing with the single change that breaks it and the
part that then fails ("Breaks" has the output of each):

- the generator is the routine's, the five values and the restart: the multiplier written
  `0x41c64e6fu`; the mask written `0xffffu` (each `plat_rand`);
- the first redraw of a held frame sets the state to 1: `plat_rand_set(1)` out of
  `plat_frame_show` (`plat_frame_held`);
- no file of the program reaches the host's generator: `#define rand() plat_rand()` out of
  `duke3d.h`; `srand(plat_clock_ms());` back in `_platform_init` (each the `nm` step);
- `rand()` stays the source's text: a call written `plat_rand()` in `Game/src/player.c`
  (`converge.py --check`);
- the self frames are what the new generator draws: the two files left as the base has them
  (`selfframes`);
- no trace and no line of the EXE's frames moves: the 127 trace tests of the label list and
  `exeframe`. No break was run for it.

**Not tested by it**:

- That a frame that draws with `rand()` equals the EXE's: no frame of the 94 does. The state
  1 before the second redraw is checked by the unit test and by the EXE's capture side
  (`tools/oracle/frames.py`), not by a frame.
- That the generator is the EXE's at the three addresses: a test cannot read the EXE; the pull
  request shows the disassembly (above), and the unit test holds the values computed from the
  routine's formula.
- That the 1.4 and 1.3D EXEs' generators, which are the same routine, are what a later version
  branch needs: 1.3D has 15 calls, not 18.
- The 18 sites one by one: the call order at each site is the source's (the macro keeps the
  text), not tested.
- That the removed `srand` is not read by SDL: the SDL3 source of the build
  (`build/_deps/sdl3-src/src`) has no call of the C library's `rand`, `srand`, `random` or
  `srandom` outside comments and `SDL_rand*` (a `grep`); `nm` of the link shows no import.

**Not here**:

- `premap.c:1157`, `rand()%BOT_MAX_NAME` for the bots' names: not in `RECON:`, the other port's;
  M3-31 removes it, this issue does not change it. It calls `plat_rand()` through the macro like any
  other.
- Moving the `frames_NAME` tests out of the host-only `if(NOT CMAKE_CROSSCOMPILING)` of
  `CMakeLists.txt`, and its comment (`the rand() of another C library gives other numbers
  (M5-02)`): the self frames are measured equal under Wine now, so a later issue can; that
  comment names M5-02 where M5-18 is the issue, and stays until then.
- `plat_clock_ms` (no caller left), `Engine/src/multi.c:544` (a comment).
- A frame of the list that draws with `rand()`: a chaingun or shrinker frame in
  `tests/frames.txt` and a run of the EXE.

**Read by the coordinator**, 2026-12-20.

- The three EXEs, with `tools/tracespike/ledis.py`: the getter, the generator and the store
  function are at the addresses above and have those instructions in each; the scan for `E8`
  calls gives 18 callers of the generator in EXE 1.5 (the 18 addresses above), 18 in EXE 1.4
  and 15 in EXE 1.3D, none of the store function, and two of the getter (the generator and
  the store function); the state's initial value in the data object is 1 in each.
- The 18 lines of `RECON:` with the preprocessor block each lies in, and the 10 that 1.5 does
  not compile. The drafting agent's text had the three lines of `computergetinput` in
  `GAME.C`: they are `PLAYER.C:6350, 6354, 6534`.
- The lines of the tree at `50294ad`: the 19 calls, `Engine/src/display.c:292`,
  `Engine/src/multi.c:544`, `Game/src/game.c:775`, `838-839` and `8751`; 19 of the 23 `.c` files
  of `Game/src` include `duke3d.h`.
- The command was run by the coordinator on 2026-12-27, on the tree M5-02 left: "Measured by the
  coordinator".

**Decided by the coordinator.**

- The generator is `Platform/src/plat_rand.c`, not a file of `Game/src`: `plat_frame.c` sets
  its state, and the platform layer names neither Engine nor Game.
- M5-03 starts after this issue is merged: both may write lines of `tests/selfframes/`, and
  the second writes on what the first left.
- `plat_clock_ms` keeps its declaration; an issue of M2 or M6 that needs or removes it says
  so.

**Started on the `master` that first holds this paragraph**, 2026-12-27; its code is the code of
`ccf65f0`.

**Which open work moves what this text names**, on 2026-12-27: M3-30 (pull request 251, in review)
changes three `extern` lines of `Game/src/duke3d.h`, far from the macro, and no other file of this
change. M3-31 (not started) removes `premap.c:1157`, which this text names as a call that goes
through the macro: the calls of `Game/src` are then 18 and not 19. M5-03 changes the five lines of
`demo1.txt` that GCC and Clang draw differently; it starts after this issue is merged, and this text
writes no line of that file. M3-21's comment above stays.

**Seen by its review** (pull request 252 on the head `c49e2c4`, accepted and merged as `c1107a3`),
2026-12-27: nothing against the change. The command by the coordinator on `master` at `c1107a3`:
exit 0 once, in 593 seconds, with `100% tests passed out of` 1, 1, 3, 3 and 178 and
`converge.py: the counts of tools/check/converge.json hold`; `nm build/duke3d` names `plat_rand` and
`plat_rand_set` and neither `rand` nor `srand`; `git status` clean and `TMPDIR` empty after it.

- Nine breaks, none survives. Seven are those of "Breaks", each seen by the part and with the line
  this text gives. The last thing under "Tested by the acceptance command" names no change
  (`docs/backlog/SKEPTIC.md`, pull request 232); the review made two for it: the constant `krand()`
  adds, 2 for 1 (`trace_1.5/demo1` and `exeframe_1.5/demo1` fail at tic 0), and one digit of the
  INDEXES of tic 180 in `tests/frames/1.5/demo1.txt` (`exeframe_1.5/demo1` fails).
- The EXE, read by the review with the `capstone` of the system Python over
  `tools/tracespike/le.py`: the three routines hold the instructions this text gives; the dword at
  0xe25a4 is 1; the `E8` calls of 0xaa3ef are 18, at the 18 addresses of this text; from the state 1
  the formula gives 16838, 5758, 10113, 17515 and 31051.
- The 127 traces the port writes are the same bytes on the base and on the head. `build-clang` 178
  of 178 and `exeframe` 3 of 3; `selfframes` there fails `demo1` at frame 163 as on the base, and
  `demo2` and `demo3` pass with the files this change writes. `build-uchar` 178, 3 and 3.
  `build-mingw` under Wine 169 and `exeframe` 3 of 3. The merged tree: exit 0 with 178.
- The comment of `CMakeLists.txt:364-366` ("the rand() of another C library gives other numbers
  (M5-02)") is not true of the tree any more: no build calls a C library's `rand()`. "Not here" says
  it stays until the issue that moves the `frames_NAME` tests: that issue is M5-19 now, a stub.
- Notes the review left, none a reason: "Changed lines no demo covers: all of them" in the text of
  the pull request is true of the traces only (`plat_rand()` runs in the plays of `demo2` and
  `demo3`); the two functions of `Platform/src/plat_rand.c` have no assertion, as this text gave
  them (AGENTS.md section 9 asks two per function on average); `docs/evidence/README.md:384` and
  `docs/evidence/1a-departures.md:70` describe the tree before this change and are records of their
  day.
- Not checked by the review: a frame that draws with `rand()` against the EXE's (no frame of the 94
  does: the generator rests on the disassembly and the unit test, as "Not tested by it" says); the
  frames of `1.5/demo1` after frame 163 with Clang (M5-03).

## M5-19 The self frames in the cross build

- Kind: non-simulation
- Depends: M5-03, M5-18
- Traces: unchanged: the change is in `CMakeLists.txt` alone and compiles nothing differently; a host build registers the tests it had, and a cross build three more
- Acceptance: `sh -c 'cmake -B build -S . && cmake -B build-mingw -S . -DCMAKE_SYSTEM_NAME=Windows -DCMAKE_C_COMPILER=x86_64-w64-mingw32-gcc -DCMAKE_CXX_COMPILER=x86_64-w64-mingw32-g++ && cmake --build build-mingw -j8 && ctest --test-dir build -N -L "^selfframes$" | grep -o "frames_.*" > build-mingw/selfframes-host.txt && ctest --test-dir build-mingw -N -L "^selfframes$" | grep -o "frames_.*" | cmp - build-mingw/selfframes-host.txt && ! ctest --test-dir build-mingw -N -V -L "^selfframes$" | grep "Test command:" | grep -v -q "/build-mingw/duke3d-wine\"$" && ctest --test-dir build-mingw -L "^selfframes$" --no-tests=error --output-on-failure'`
- Runs on: data

Goal: the cross build registers the same tests `frames_NAME` (label `selfframes`) as a host build,
each starting the port through the build's emulator, and they pass under Wine; the comment above
them says nothing that is no longer true. A drafting agent measured on `e7d4f7a` and wrote the
change on a commit of its own; the coordinator carried that change onto `76418dd` and then, pull
request 253 having been merged, onto `0bd44ee`, and measured on both ("Measured"). The files outside
`docs/` of `e7d4f7a` and of `76418dd` are those of `97763d7`; those of `0bd44ee` are those of
`7cb60a0`. `CMakeLists.txt`, `tools/frame/`, `tools/trace/port.py` and `tests/selfframes/` are the
same bytes on all of them. Line numbers are those of `0bd44ee`. No byte of a game file is in this
text.

**What the tree has**, at `0bd44ee`.

- `CMakeLists.txt:364-372`, inside the loop over the 1.5 lines of the corpus (347-373): three
  comment lines,
  `# The port's frames against its own, tests/selfframes/NAME.txt. Not in a cross build: the file`,
  `# holds what a host build draws, and the rand() of another C library gives other numbers` and
  `# (M5-02).`; then `if(NOT CMAKE_CROSSCOMPILING)` (367), the `add_test(NAME frames_${NAME}` of
  three lines with `--exe ${DUKE3D_EXE}` (368-370), the `set_tests_properties` that gives the label
  `selfframes` (371) and `endif()` (372).
- The reason is gone since M5-18. In the two builds of `e7d4f7a`:
  `x86_64-w64-mingw32-nm build-mingw/duke3d.exe`, read for the words `rand`, `srand`, `plat_rand`
  and `plat_rand_set`, prints `T plat_rand` and `T plat_rand_set` alone;
  `x86_64-w64-mingw32-objdump -p build-mingw/duke3d.exe` names no import `rand` or `srand`;
  `nm build/duke3d` prints the same two `T` lines. No build calls the `rand()` of a C library. What
  stays true of the comment: the files hold what a host build drew (M2-04 wrote them, pull request
  177; M5-18 and M5-03 wrote lines of them again).
- `CMakeLists.txt:331-341` sets `DUKE3D_EXE`: in a cross build it is `build-mingw/duke3d-wine`, a
  script the configuration writes, which starts `duke3d.exe` under `CMAKE_CROSSCOMPILING_EMULATOR`
  (`CMakeLists.txt:19-27`: Wine without `DISPLAY` and `WAYLAND_DISPLAY`, with the prefix
  `build-mingw/wineprefix`). The tests `trace_NAME` (352-355) and `exeframe_NAME` (358-363) start
  the port that way already. `tools/frame/selfframes.py` hands its `--exe` to `tools/trace/port.py`
  (`run_port`, lines 67-72) and needs no change.
- `ctest --test-dir build -N -L "^selfframes$"` prints `Total Tests: 3`, and in `build-mingw`
  `Total Tests: 0`.

**The change.** One file, `CMakeLists.txt`: 5 lines added, 9 removed (`git diff --numstat`).

1. The three comment lines 364-366 become one line, word for word:
   `# The port's frames against its own, tests/selfframes/NAME.txt.`
2. `if(NOT CMAKE_CROSSCOMPILING)` (367) and its `endif()` (372) go. The four lines between them lose
   one level of indentation: `add_test(` and `set_tests_properties(` start at 4 spaces, the two
   continuation lines of `add_test` at 13, as the `trace_` test above them has them.

Nothing changes in `tools/frame/selfframes.py`, `tools/trace/port.py` or `tests/`. No change of
`docs/backlog/`.

**Decided by the coordinator**, 2026-12-27; the owner may overturn each.

- The command holds no list of names and no count: it compares the names the cross build registers
  under the label with those of the host build, and for that it configures `build` and builds
  nothing there. A written list would move with every 1.5 line the corpus gains.
- The command reads in the text of each test command that the port is started through
  `build-mingw/duke3d-wine`, before any test runs. The tests alone cannot show it on a machine where
  the kernel hands a `.exe` to Wine by itself (`binfmt_misc`; this machine has such an entry): the
  port would start in the user's own Wine prefix, without the settings the build gives its own, and
  the frames could still be equal.
- The comment keeps its first sentence and loses the rest: the sentence was true before and is true
  of both builds.
- After the merge the coordinator changes the sentence of `docs/backlog/SKEPTIC.md` step 4 on what
  `build-mingw` registers, and a review runs `ctest -L "^selfframes$"` there too.

**Measured** by the coordinator on 2026-12-27, GCC 16.2.1, MinGW-w64 GCC 16.2.0, Wine 11.23, CMake
4.5.2, `LC_ALL=C`, `nice -n 19`, an empty `TMPDIR`, `DN3D_GAMEFILES` set, other agents building and
playing on the machine. The change as a commit on each base, never pushed.

- From a tree with no build directory, on `76418dd`: the command exits 1 in 105 s, at the `cmp`,
  whose line is `cmp: EOF on '-' which is empty`; nothing is played. On the change there: exit 0 in
  116 s, and again on what that left: exit 0 in 52 s.
- On `0bd44ee`, in the same tree with its build directories: the command exits 1 in 17 s with the
  same line; on the change: exit 0 in 55 s and in 52 s.
- Each passing run prints `100% tests passed out of 3`; `git status --porcelain` prints nothing and
  `TMPDIR` is empty after each. The three tests under Wine take about 9, 20 and 13 seconds.
  `build-mingw/selfframes-host.txt` holds the three names `frames_1.5/demo1`, `frames_1.5/demo2` and
  `frames_1.5/demo3`.
- No frame differs under Wine: the three files of `tests/selfframes/1.5/` are what the cross-built
  port draws.
- A host build registers the same tests on both trees: the names and the commands that
  `ctest --test-dir build -N -V` lists on `76418dd` and on the change, the path of the tree aside,
  are the same 184. The cross build registers 172 before the change and 175 after it.
- `build-mingw` on the change,
  `ctest -L "unit|retail|replay|own|selfframes|exeframe" -j8 --no-tests=error`: on `76418dd` exit 0
  in 177 s, 175 of 175; on `0bd44ee` exit 0 in 201 s, 175 of 175.
- The drafting agent, on the same change on `e7d4f7a`: `build`, the six labels with `-j8`: 184 of
  184, exit 0, 212 s; `tools/trace/status.py --check`, `tools/frame/status.py --check`,
  `converge.py --check`, `layers.py`, `licences.py`, `style.py --check` and `baseline.py --check`
  against its base: exit 0 each.

**Tested by the acceptance command**, each thing singly. The parts: A the comparison of the two
lists of names (`cmp`), B the line that starts with `!`, C the last `ctest`. Each break is one
change made alone on the change and undone; the coordinator made each on 2026-12-27 on both bases
with the same lines, a control run with exit 0 before the first and after the last; the seconds are
those of `0bd44ee`.

- The cross build registers every `frames_NAME` test the host build has: with the two statements
  inside `if(NOT (CMAKE_CROSSCOMPILING AND NAME STREQUAL "1.5/demo2"))` and `endif()`, A fails, exit
  1 in 12 s, and prints `- build-mingw/selfframes-host.txt differ: char 33, line 2`. With
  `if(NOT CMAKE_CROSSCOMPILING)` and `endif()` put back, A fails and prints
  `cmp: EOF on '-' which is empty`.
- Each test starts the port through the emulator: with `--exe $<TARGET_FILE:duke3d>` for
  `--exe ${DUKE3D_EXE}` in the `frames_` test, B fails, exit 1 in 11 s, and prints nothing: the
  three `Test command:` lines of `ctest --test-dir build-mingw -N -V -L "^selfframes$"` then end in
  `/build-mingw/duke3d.exe"`. The command stops there and plays nothing. With this break in the tree
  never run `ctest` in `build-mingw` by hand: it would start the port outside the build's prefix.
- The frames the cross-built port draws are the lines of the files: with the first digit of the
  second field of line 1 of `tests/selfframes/1.5/demo2.txt` changed, C fails, exit 8 in 54 s,
  `frames_1.5/demo2` alone fails and prints
  `1.5/demo2: first difference at frame 0, tic 3: indexes`.

**Not tested by it.**

- The words of the comment and the indentation: read in the diff.
- That `build` plays its tests: the command configures `build` for the list of names and plays
  nothing there. The host's `selfframes` are step 3 of `docs/backlog/SKEPTIC.md`.
- B reads the last argument of each test command as this machine's `ctest -N -V` prints it. A
  `ctest` that printed no `Test command:` line would pass B without a line read.
- That the prefix of the emulator is the build's: B reads the name of the script, not its text
  (`CMakeLists.txt:335-337` writes it).
- A name both builds lack: the two lists come from the same loop.
- macOS, a real Windows, another Wine.

**Not here:**

- The comment of `CMakeLists.txt:331-332` ("The program the trace tests start."): the frame tests
  start it too, as the `exeframe` tests do; it stays.
- `demo_version` and the tests of the tools: host only, as before.
- `build-clang` and `build-uchar`: host builds, which register the tests already.

**Sentences elsewhere it overtakes**, which the coordinator changes after the merge:
`docs/backlog/SKEPTIC.md` step 4, "the tests of `selfframes`, `demo_version` and the tests of the
tools are not registered there, and those of `exeframe` are". Records of their day, which stay:
M5-02 in this file ("in a host build only"), M5-18's "Not here", M3-21's run ("the cross build has
no `selfframes`") and the command of M2-20, which refuses a test named `frames_` in `build-mingw`
and has not passed since M3-21 registered `trace_` there.

**The proof** (non-simulation code: traces unchanged, plus a test of its own). The pull request
shows the acceptance command on its base, failing at the `cmp` with exit 1, and on its head with
exit 0 and the three tests passing under Wine; `python3 -B tools/trace/status.py --check` with exit
0; that the names `ctest --test-dir build -N` lists are the same on base and head; and the label run
of `build-mingw` with the new tests among the others.

**Started on the `master` that first holds this paragraph**, 2026-12-27; its files outside `docs/`
are those of `7cb60a0`.

**Seen by its review** (pull request 261 on the head `dec17f8`, accepted and merged as `a0955f7`),
2026-12-27: nothing against the change. The command by the coordinator on `master` at `a0955f7`:
exit 0 once, in 58 seconds, with `100% tests passed out of 3` and the three names in
`build-mingw/selfframes-host.txt`; then the six labels in `build-mingw` with `-j8`: exit 0 in 183
seconds, `100% tests passed out of 175`; `git status` clean and `TMPDIR` empty after both.

- Four breaks, one for each change this text names, and the second thing's again by hand from a
  clean tree: none survives, each killed by the part and with the line given here. A host build
  lists the same 184 names and commands on the base and on the head; the cross build registers 172
  and 175, and each of the three new commands ends in `/build-mingw/duke3d-wine"`. The 127 traces
  the port writes are the same bytes on both trees. `build-clang` and `build-uchar` 178 of 178,
  `build-mingw` 175 of 175 with the six labels; the command passes in the merge with `3ce7cdc`.
- Notes on this text. It forbids a `ctest` by hand in `build-mingw` with the break of the second
  thing in the tree, and does not say whether a listing (`ctest -N`) counts: a listing starts
  nothing; the review read `build-mingw/CTestTestfile.cmake` instead. After that break is put back,
  `build-mingw` keeps the test file that names `duke3d.exe` until the next configure: the command
  configures first, so its next run is safe, and a `ctest` by hand right after the undo is not.
  `CMakeLists.txt:331-332`, "The program the trace tests start.", stays as "Not here" says: the
  tests of `selfframes` start it too, now in a cross build as well.
- Not checked by the review: the tests of `build-mingw` on the base, where the failing command made
  the directory and its tests were listed and not played; macOS, a real Windows, another Wine.
- `docs/backlog/SKEPTIC.md` step 4 names the tests of `selfframes` among those of `build-mingw`
  since the commit that holds this paragraph.

## M5-20 The scuba mask lines of player.c as the source

- Kind: drawing
- Depends: M5-03, M5-21
- Traces: unchanged: the four lines are in `displaymasks`, which draws; every line of `tests/corpus-status.txt` stays as it is, and the trace tests of the command pass
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && grep -x "own/scuba 220 equal" tests/frame-status.txt && grep -x "own/scuba 250 equal" tests/frame-status.txt && sh tools/check/fetch_refs.sh && python3 -B tools/check/converge.py --check && python3 -B tools/trace/status.py --check && python3 -B tools/frame/status.py --check && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `displaymasks` draws the scuba mask at the height the 1.5 source gives. Two frames of the
EXE in which the mask is drawn, `own/scuba 220` and `own/scuba 250` (M5-21), which the port
draws otherwise today, become equal.

This issue is for the author who has read AGENTS.md and this text and nothing else. Measured by
a drafting agent on 2026-12-27 on local commits on `c2f3e3a`, never pushed: `f3ed664` (M5-22),
`d77ceb2` (M5-21 on it) and `ddaa9dd`, this change on `d77ceb2`. GCC of the machine, the game
files, one emulator at a time. `G/player.c` is the same on `c2f3e3a` and `d77ceb2`; its line
numbers are theirs. `G/` is `Game/src/`; `RECON:` is `build/refs/recon` after
`sh tools/check/fetch_refs.sh`.

**What the tree has**, at `d77ceb2`.

- `displaymasks` (`G/player.c:1214`) draws the mask when `ps[snum].scuba_on`
  (`G/player.c:1223`), with four calls of `rotatesprite`: `G/player.c:1227` and `1228` when
  `ud.screen_size > 4` (1225), `1232` and `1233` else. Their second argument is
  `(200-8-((tiles[SCUBAMASK].dim.height)<<16))` (1227, 1228) and
  `(200-((tiles[SCUBAMASK].dim.height)<<16))` (1232, 1233); their first argument is
  `(43<<16)` (1227, 1232) and `((320-43)<<16)` (1228, 1233).
- `tests/frame-status.txt` has `own/scuba 220 indexes` and `own/scuba 250 indexes`: at those
  tics of `own/scuba` the mask is on (`scuba_on` is 1 from the entry of tic 212, M5-21) and the
  port's picture is not the EXE's.
- `converge.py Game/src/player.c` prints `Game/src/player.c: 10 not allowed, 20 allowed`; two of
  the ten are the two hunks of `displaymasks` (ids `8c896ba17e9b8368` and `0ff381be773a6ed6`,
  read on `8aeb277` in round one, and the same two on `9d01e3a`).
- `baseline.py --print`: `Game/src/player.c warnings 200` (round one, `8aeb277`; `--check
  d77ceb2` on `ddaa9dd` below gives the same 200).

**What the original does.** `RECON: PLAYER.C:1412-1413` are
`rotatesprite(43<<16,(200-8-(tilesizy[SCUBAMASK])<<16),...` and
`rotatesprite((320-43)<<16,(200-8-(tilesizy[SCUBAMASK])<<16),...`, and `1417-1418` the same
with `(200-(tilesizy[SCUBAMASK])<<16)`; the rest of each line is the tree's. They lie in no
preprocessor block (the `#ifdef WW2` before them ends at line 1396). In C `-` binds before
`<<`: the source shifts `200-8-height` (or `200-height`), the tree subtracts the shifted height
from 192 (or 200), which puts the mask at about minus its height in screen rows. The first
argument has the same value both ways. The source decides (AGENTS.md section 3); the EXE's word
is its two frames, which M5-21 committed.

**The change.** Files: `G/player.c`, `tests/frame-status.txt`. No other file.

1. `G/player.c:1227`, `1228`, `1232`, `1233`: each line becomes the source's line with
   `tiles[SCUBAMASK].dim.height` kept for `tilesizy[SCUBAMASK]` (M3-20 owns that name), the
   leading white space kept: `rotatesprite(43<<16,(200-8-(tiles[SCUBAMASK].dim.height)<<16),`
   for 1227, `rotatesprite((320-43)<<16,(200-8-(tiles[SCUBAMASK].dim.height)<<16),` for 1228,
   `rotatesprite(43<<16,(200-(tiles[SCUBAMASK].dim.height)<<16),` for 1232 and
   `rotatesprite((320-43)<<16,(200-(tiles[SCUBAMASK].dim.height)<<16),` for 1233, each followed
   by the rest of the line as it is. No other line of the file changes.
2. `tests/frame-status.txt`: the lines `own/scuba 220 indexes` and `own/scuba 250 indexes`
   become `own/scuba 220 equal` and `own/scuba 250 equal`; no other line changes.
   (`python3 -B tools/frame/status.py --write --exe build/duke3d` writes the same file; the
   drafting agent wrote the two lines by hand and checked them with `exeframe_own/scuba`.)
3. Not changed: `tools/check/converge.json` (the count of `player.c` stays 10: the two hunks of
   `displaymasks` stay not allowed, with the new ids `e04d764ca97f96af` and `1902b61f07ac5585`,
   for `tiles[].dim.height`); `tools/check/allowlist/player.c.txt`; no self frame
   (`tests/selfframes/`: the three shipped demos never set `scuba_on`, and their tests pass).

**The proof** (AGENTS.md section 5, drawing code: the frame test on the frames named). The frames
are `own/scuba 220` and `own/scuba 250`. The pull request shows, with output and exit status:
the acceptance command on its base (it fails) and on its head;
`python3 -B tools/frame/status.py --improved BASE`: no output, exit 0;
`python3 -B tools/trace/status.py --improved BASE`: `status.py: no line better than in BASE`,
exit 1; `RECON: PLAYER.C:1412-1413`, `1417-1418` beside the changed lines;
`python3 -B tools/check/baseline.py --check BASE` with its two lines and its exit status 1, not
called passed ("The warnings"); `python3 -B tools/check/covered.py BASE HEAD`, exit 1, with the two
lines it lists, which the text names as the changed lines no demo covers (AGENTS.md section 13);
the tests of `build-clang`, `build-uchar` and `build-mingw`, once each on the head.

**The warnings** (AGENTS.md section 6: a line made equal to the 1.5 source text may bring its
warnings). `baseline.py --print` gave `Game/src/player.c warnings 200` on `8aeb277` and 204 on
`fa94e07` in round one; `baseline.py --check d77ceb2` on `ddaa9dd` gives 200 -> 204. The four
are `-Wparentheses`, `suggest parentheses around '-' inside '<<'`, at
`G/player.c:1227:39`, `1228:45`, `1232:37` and `1233:43` (round one). `baseline.py --check BASE`
prints `Game/src/player.c: warnings 200 -> 204` and `baseline: worse than BASE`, exit 1. The
count of long functions does not move: 123 in round one, 122 before and after on `9d01e3a`.

**Measured by the drafting agent**, 2026-12-27.

- Before the change, on `8aeb277` (round one): `tools/frame/port.py own/scuba 220 --exe
  build/duke3d` and `250`: `differs: indexes`, exit 1 each. With the four lines (a scratch build
  of `1a4ddce` with only them): `own/scuba 220: equal`, `own/scuba 250: equal`, exit 0.
- The command on `d77ceb2`, `build` made: exit 1 in 2 s at its first `grep -x` (the line says
  `indexes`).
- The command on `ddaa9dd`: exit 0 in 179 s; `own/scuba 220 equal`, `own/scuba 250 equal`,
  `converge.py: the counts of tools/check/converge.json hold`, `100% tests passed out of 188`
  (`exeframe` 4 tests, `selfframes` 3, `own` 11, `retail` 7, `replay` 120, `unit` 43).
- On `ddaa9dd`: `tools/frame/status.py --improved d77ceb2` no output, exit 0;
  `tools/trace/status.py --improved d77ceb2` `status.py: no line better than in d77ceb2`, exit 1;
  `sh tools/oracle/regen.sh --check --only own/scuba` `own/scuba: identical: 258 tics`, exit 0,
  49 s; `converge.py Game/src/player.c` `Game/src/player.c: 10 not allowed, 20 allowed`;
  `style.py --check d77ceb2` exit 0; `baseline.py --check d77ceb2` the two lines of "The
  warnings", exit 1; `licences.py` (390 files), `layers.py` exit 0.
- `python3 -B tools/check/covered.py d77ceb2 HEAD` on `ddaa9dd`: exit 1 in 294 s, 128 plays
  `identical`; it lists `Game/src/player.c:1232` and `Game/src/player.c:1233` and no other line:
  1227 and 1228 run in a play of the corpus, 1232 and 1233 in none. AGENTS.md section 5 asks the
  frame test of drawing code, not coverage; the two lines are under "Not tested by it".

**Tested by the acceptance command**, each broken alone on `ddaa9dd` by the drafting agent,
judged by the whole command, and undone:

- Line 1227 as `d77ceb2` has it, alone: `exeframe_own/scuba` fails with
  `status.py: tests/frame-status.txt has equal for own/scuba 220, the port gives indexes`,
  `99% tests passed, 1 tests failed out of 188`, exit 8 in 191 s.
- Line 1228 as `d77ceb2` has it, alone (the mirrored half): the same failure and lines, exit 8
  in 181 s.
- `own/scuba 220 equal` written `indexes`: the first `grep -x` exits 1, in 3 s;
  `own/scuba 250 equal` written `indexes`: the second, in 2 s.
- Lines 1232 and 1233 as `d77ceb2` has them: exit 0 in 181 s, nothing fails. This is what
  "Not tested by it" says.
- Controls: the command on `ddaa9dd` before the first break, exit 0 in 179 s, and after the last,
  exit 0 in 201 s.
- The number of tests in these lines is the tree's: 191 on `9d01e3a`, where the same breaks print
  `99% tests passed, 1 tests failed out of 191`. The test alone,
  `ctest --test-dir build -R "^exeframe_own/scuba$"`, prints the `status.py:` line and
  `0% tests passed, 1 tests failed out of 1`, exit 8.

**Not tested by it**:

- Lines 1232 and 1233: no corpus line plays with `screen_size` 4 or less, so no frame draws them
  (M5-21, "Not tested by it"). They are changed on the source's word alone,
  `RECON: PLAYER.C:1417-1418`, in the same statement as 1412-1413 under the same
  `if(ps[snum].scuba_on)`. What would show them: a corpus line that plays with a screen size of 4
  or less and `scuba_on` set, with a frame of the EXE while it is set; no issue brings one.
- The warnings: `baseline.py` is not in the command ("The warnings").
- `build-clang`, `build-uchar`, `build-mingw`: not run by the drafting agent.

**Measured by the coordinator**, 2026-12-27, GCC of the machine, the game files, no emulator, on
local commits that are never pushed. `G/player.c` is the same file on `d77ceb2` and on `9d01e3a`:
the line numbers of this text are its lines there.

- On the tree of `9d01e3a` (made before the merge as `11f1df0`, `master` with pull request 275
  merged, the same files outside `docs/`): the command exits 1 in 3 s at its first `grep -x`;
  `tools/frame/port.py own/scuba 220 --exe build/duke3d` and `250` print `differs: indexes`;
  `converge.py Game/src/player.c` ends `Game/src/player.c: 10 not allowed, 20 allowed`;
  `baseline.py --print` gives `Game/src/player.c warnings 200` and 122 long functions.
- The change on it (`01955f2`, the four lines and the two status lines): the command exits 0 in 184
  s with `own/scuba 220 equal`, `own/scuba 250 equal`,
  `converge.py: the counts of tools/check/converge.json hold` and `100% tests passed out of 191`
  (`retail` 7, `replay` 120, `own` 13, `unit` 44, `selfframes` 3, `exeframe` 4); `port.py` says
  `equal` for both frames; the tree is clean and `TMPDIR` empty after it.
- Checks on `01955f2` against its base: `tools/frame/status.py --improved` no output, exit 0;
  `tools/trace/status.py --improved` `status.py: no line better than in 11f1df0`, exit 1;
  `converge.py Game/src/player.c` the same count line, the two hunks of `displaymasks` now
  `e04d764ca97f96af` and `1902b61f07ac5585`; `style.py --check` exit 0; `baseline.py --check` exit 1
  with `Game/src/player.c: warnings 200 -> 204` and no other file, the four at `1227:39`, `1228:45`,
  `1232:37` and `1233:43`, each `suggest parentheses around '-' inside '<<'`; 122 long functions;
  `licences.py` (399 files) and `layers.py` (118 files) exit 0; `git diff --stat` of `tests` shows
  `tests/frame-status.txt` alone, two lines.
- The breaks, on the same change carried onto `6b41bfa` with M5-21 (`01d76a7`), each alone and
  undone: line 1227 as the base has it, then line 1228: the test `exeframe_own/scuba` exits 8 with
  `status.py: tests/frame-status.txt has equal for own/scuba 220, the port gives indexes`; lines
  1232 and 1233 as the base has them: the whole command exits 0 in 229 s, 191 tests; a status line
  written `indexes`: its `grep -x` exits 1; the control after them exits 0 in 259 s.
- `covered.py` there: exit 1 in 315 s, 128 plays `identical`, `Game/src/player.c:1232` and
  `Game/src/player.c:1233` and no other line.
- `python3 -B tools/frame/status.py --write --exe build/duke3d` on `01955f2`: exit 0 in 36 s,
  `own/scuba: equal 2 of 2 frames` its last line, and the file it writes is the committed one
  (`git status --porcelain` prints nothing).
- `RECON: PLAYER.C:1412-1413` and `1417-1418` read: the four lines are what "What the original does"
  quotes; the `#ifdef WW2` before them is 1303-1396.
- Not run by the coordinator: `build-clang`, `build-uchar`, `build-mingw`; the oracle (the EXE's
  side of the two frames is `tests/frames/own/scuba.txt` as M5-21 committed it).

**Decided by the coordinator**, 2026-12-27; the owner may overturn each.

- The lines keep `tiles[SCUBAMASK].dim.height`: the two hunks stay not allowed, no allowlist line is
  added and no count of `tools/check/converge.json` moves. The name is M3-20's.
- Lines 1232 and 1233 change with 1227 and 1228 though no frame shows them: the four are one
  statement of the source, and a function left half as the tree has it would be a second issue for
  two lines. A review cannot break them through the command; "Not tested by it" says so.
- The four warnings are the source's (AGENTS.md section 6): this text names the file and its count
  before and after, and `baseline.py --check BASE` exits 1 with that one line.
- The two status lines may be written by hand or by `tools/frame/status.py --write`: the file is
  what counts, and `tools/frame/status.py --check` and the test `exeframe_own/scuba` judge it.
- The change adds no comment and no sentence.

**Not here**: `tiles[].dim.height` for `tilesizy[]` and the other hunks of `player.c` (M3-20);
a corpus line with the other screen size.

**Started on the `master` that first holds this paragraph**, 2026-12-27; its files outside `docs/`
are those of `9d01e3a`.

**Seen by its review** (pull request 277 on the head `242f51a`, accepted and merged as `45031b1`),
2026-12-27: nothing against the change. The command by the coordinator on `master` at `45031b1`:
exit 0 in 184 seconds, `own/scuba 220 equal`, `own/scuba 250 equal`,
`converge.py: the counts of tools/check/converge.json hold` and `100% tests passed out of 194`, the
tree clean and `TMPDIR` empty after it.

- The four lines of the head are the bytes of `RECON: PLAYER.C:1412-1413` and `1417-1418` with
  `tiles[SCUBAMASK].dim.height` for `tilesizy[SCUBAMASK]`, the carriage return aside, and the 23
  lines of `displaymasks` are `PLAYER.C:1399-1421` with that one name replaced (a script of the
  review).
- The four breaks, each with the line this text gives; line 1228 again by hand from a clean tree.
  Lines 1232 and 1233 as the base has them pass the whole command, as "Not tested by it" says.
- `python3 -B tools/frame/status.py --write --exe build/duke3d` on the head leaves the file as it
  is. `baseline.py --check` exits 1 with the two lines of "The warnings" and no other; the four
  warnings more are the four this text names.
- In `merged`, on `master` with pull request 274, the command has 194 tests.

## M5-21 A corpus line that dives with the scuba gear, and two frames of it

- Kind: non-simulation
- Depends: M5-02, M5-22
- Traces: unchanged: no committed trace changes; one is added, `tests/traces/own/scuba.trace` (258 lines, made by the EXE), and `tests/corpus-status.txt` gets `own/scuba equal`
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && python3 -B tools/trace/status.py own/scuba && sh tools/oracle/regen.sh --check --frames --only own/scuba && ctest --test-dir build -R "^exeframe_own/scuba$" --no-tests=error --output-on-failure && python3 -B tools/trace/status.py --check && python3 -B tools/frame/status.py --check && ctest --test-dir build -L "retail|replay|own|unit|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: one line of the corpus in which the player the screen shows has `scuba_on` set, and two
frames of the EXE taken while it is set, so that M5-20 (the four mask lines of `displaymasks`)
is proved by frames that differ before its change and are equal after it (AGENTS.md section 5,
drawing code), not by `RECON:` lines alone. The kind is that of M3-27, which added a corpus line
the same way: a demo of the project, its trace from the EXE and its tests; no C file changes.

This issue is for the author who has read AGENTS.md and this text and nothing else. Measured by
a drafting agent on 2026-12-27 on local commits never pushed: `f3ed664`, the change of M5-22 on
`c2f3e3a`, and `d77ceb2`, this change on it (round one measured the same files on `1a4ddce`,
where they are the same: `tests/` and `G/player.c` did not change from `1a4ddce` to `c2f3e3a`).
GCC of the machine, the game files, one emulator at a time, other agents building and running
emulators on the machine. No byte of a game file is in this text: the demo is made from a script
of the project, a map is named by its file name, and the trace and frame lines are checksums.
Line numbers are those of `6b41bfa`, the `master` that holds M5-22 and M3-35: the coordinator moved
them there on 2026-12-27. Of the files cited, `G/game.c`, `CMakeLists.txt` and `tests/corpus.txt`
had changed since `f3ed664`; a script held each cited line against the same line of `f3ed664`.

**What the tree has**, at `6b41bfa`.

- `tests/demos/scuba.txt`, the script of the line (23 lines, sha256
  `27f0611432ee719e17cb66915153ff4ee8312fdde53484dd779653bf25885924`), and the test
  `record_whole_scuba` that records it whole: both brought by M5-22, merged as `3e1ffc1`.
  Without M5-22 the test `record_bytes_own/scuba` that this line gets fails with
  `first difference at offset 0` (the port recorded 113 of the 258 tics; M5-22 measures why).
- `displaymasks` (`G/player.c:1214`) draws the mask only when `ps[snum].scuba_on`
  (`G/player.c:1223`, `RECON: PLAYER.C:1408`); with `ud.screen_size > 4` (`G/player.c:1225`)
  lines 1227-1228, else 1232-1233. `screen_size` is 8 (`G/config.c:236`, `RECON: CONFIG.C:284`)
  and `tools/oracle/duke3d.cfg` has no `ScreenSize`, so a corpus line draws 1227-1228 only.
  It is called from `G/game.c:2793` (`RECON: GAME.C:2502`).
- `scuba_on` becomes 1 at `G/player.c:2159-2164` (`RECON: PLAYER.C:2869-2873`): the player's
  sector has lotag 2 and `scuba_amount` is above 0, which only taking the scuba gear gives in a
  demo. It becomes 0 at `G/player.c:2179-2185`, `2770-2771` and `2784-2785`.
- M5-20 says, from `gcov` after the 127 plays of `tools/check/covered.py` on `883d150`: the line
  `if(ps[snum].scuba_on)` was never true, the four mask lines ran 0 times.
- The own lines are `own/walk`, `own/holo`, `own/crane`, `own/holster` and `own/name36`
  (`tests/corpus.txt:133-137`). The loop over own lines of `CMakeLists.txt` (lines 414-427) gives
  each `trace_NAME` and `record_bytes_NAME`; only the loop over the other 1.5 lines (360-382)
  gives `exeframe_NAME`, when `tests/frames/NAME.txt` exists, and `frames_NAME` (the self
  frames). So an own line can have frames in `tests/frames.txt` and `tests/frames/`
  (`regen.sh --frames` takes them, `tools/frame/port.py` and `status.py` play them) but no CTest
  test of them.

**The change.** Files: `CMakeLists.txt`, `tests/corpus.txt`, `tests/traces/own/scuba.trace`,
`tests/corpus-status.txt`, `tests/frames.txt`, `tests/frames/own/scuba.txt`,
`tests/frame-status.txt`. No other file.

1. `tests/corpus.txt`, at its end, after `own/name36`: `own/scuba 1.5 SCUBA.DMO E3L3 258`.
2. `tests/traces/own/scuba.trace`: `sh tools/oracle/regen.sh --only own/scuba` (one emulator,
   59 s on `8aeb277` in round one, exit 0, `own/scuba: written`); 258 lines, sha256
   `bf616ab15ed999ffb3e36bcc60e37f4f58f466dfb01822c630b98e87807db4af`.
3. `tests/corpus-status.txt`, at its end, after the line of `own/name36`: `own/scuba equal`.
4. `tests/frames.txt`, at the end: `own/scuba 220` and `own/scuba 250`.
5. `tests/frames/own/scuba.txt`: `sh tools/oracle/regen.sh --frames --only own/scuba`. Its two
   lines: `220 fe8c688a 19964dff` and `250 fd1f12a5 19964dff` (sha256 of the file
   `7904dcecc63b6246d3046f94adabfc140062346ffe1f8a8270cff98041c2fbb4`).
6. `tests/frame-status.txt`, at the end: `own/scuba 220 indexes` and `own/scuba 250 indexes`
   (what `tools/frame/port.py own/scuba TIC` gives on this change; M5-20 turns both to `equal`).
7. `CMakeLists.txt`, in the loop over own lines, after `set_tests_properties(record_bytes_...)`
   (line 426) and before its `endforeach()`, the comment
   `# Its frames against the EXE's, as for a 1.5 line above, when tests/frames/ has its file.`
   and the six lines of the `if(EXISTS ${CMAKE_SOURCE_DIR}/tests/frames/${NAME}.txt)` block of the
   1.5 loop (lines 371-376), unchanged, indented as they are there. Nothing else of the file: no
   `frames_NAME` for an own line (no own line has a file in `tests/selfframes/`).
   The block has no `if(NOT CMAKE_CROSSCOMPILING)`, as the one of the 1.5 loop has none: a cross
   build registers `exeframe_own/scuba` with `${DUKE3D_EXE}` its `duke3d-wine`, as it registers
   `exeframe_1.5/demoN` and, since M5-19, `frames_1.5/demoN`. No cross build was run.

**Measured by the drafting agent**, 2026-12-27.

- The play, in a scratch build of `1a4ddce` that prints `ps[0]` at the entry of each
  `domovethings` (round one, never committed): the gear is taken by tic 36 (`scuba_amount`
  6400), the player enters sector 141 (lotag 1, holding the transport sprite 271) at tic 177 and
  falls; the transport moves it at tic 211 into sector 138 (lotag 2), by its fall speed
  (`poszv > 2048`, `G/actors.c` `movetransports`), and `scuba_on` is 1 at the entry of tic 212
  to the end. Health stays 100. The door (sector 182, lotag 20) must be opened: with it shut
  nothing is taken.
- The command on `f3ed664`: exit 2 after 5 s, at `status.py own/scuba`:
  `port.py: no line of tests/corpus.txt: own/scuba`.
- The command on `d77ceb2`: exit 0 in 222 s. It prints `own/scuba equal`,
  `own/scuba: identical: 258 tics`, `own/scuba: frames identical: 2` (one emulator),
  `exeframe_own/scuba ... Passed`, then `100% tests passed out of 185` (`own` 11 tests with
  `trace_own/scuba` and `record_bytes_own/scuba`, `exeframe` 4, `retail` 7 with
  `record_whole_scuba`).
- On `d77ceb2`: `style.py --check f3ed664` `style: not worse than f3ed664...`, exit 0;
  `baseline.py --check f3ed664` `baseline: not worse than f3ed664`, exit 0; `licences.py`
  (390 files) and `layers.py` (117 files) `no finding`, exit 0; `converge.py --check` exit 0;
  `tools/frame/status.py --improved f3ed664` `status.py: no frame better than in f3ed664` and
  `tools/trace/status.py --improved f3ed664` `status.py: no line better than in f3ed664`,
  exit 1 each (lines added, none better).

**Tested by the acceptance command**, each broken alone by the drafting agent and undone. The
breaks of the parts before the last were judged on `8aeb277` in round one with the command up to
and with `tools/frame/status.py --check`, the emulator part only where named; the break of the
last part on `d77ceb2` with the whole command. Controls before the first break and after the
last: exit 0.

- The corpus line (step 1) taken away: `port.py: no line of tests/corpus.txt: own/scuba`, exit 2.
- The status line (step 3) written `own/scuba 100`: `status.py: tests/corpus-status.txt has
  own/scuba 100`, exit 1.
- The script, `avel=-128` written `avel=-127`: `status.py own/scuba` prints `own/scuba 6`,
  exit 1.
- The trace (step 2), one hex digit of the seed of its line 150: `own/scuba 149`, exit 1
  (`status.py` stops it before the emulator).
- The EXE's frame line (step 5), one hex digit of the INDEXES of tic 220, with the emulator:
  `own/scuba: frames: first difference at frame 0, tic 220: indexes`, exit 1, in 53 s.
- The frame status (step 6), `own/scuba 220 indexes` written `equal`: `exeframe_own/scuba` fails,
  `status.py: tests/frame-status.txt has equal for own/scuba 220, the port gives indexes`; the
  same for 250; the line of 250 taken away: `... has no line for own/scuba 250, the port gives
  indexes`.
- The block of step 7 taken away: `No tests were found!!!`, exit 8.
- The last part, on `d77ceb2`: the guard M5-22 adds to `faketimerhandler` taken away (its
  seven lines from `if (plat_script_on())`): every part before the last passes (one emulator),
  then `99% tests passed, 2 tests failed out of 185`, `record_whole_scuba` and
  `record_bytes_own/scuba`, each `first difference at offset 0`; exit 8 in 236 s. Control after
  it: exit 0 in 252 s.

**Not tested by it**:

- Lines 1232-1233 of `displaymasks`: the line plays with `screen_size` 8. A line with
  `ScreenSize = 4` needs a `tests/demos/NAME.cfg`, which `test_committed` of
  `tools/trace/test_mkdemo.py` refuses unless it is the oracle's file plus `Messages = 0` and the
  lines its table `TAIL` has under that name (M3-37): such a line is an issue of its own.
- That the INDEXES differ at 220 and 250 for the mask and nothing else: the status says which
  checksum differs, not where. M5-20 shows both become `equal` with the four lines alone.
- A cross build (`build-mingw`), `build-clang`, `build-uchar`: not run.

**Measured by the coordinator**, 2026-12-27, GCC, `LC_ALL=C`, `nice -n 19`, one emulator at a time,
other runs on the machine. `d77ceb2` carried onto `3e1ffc1`, the `master` that holds M5-22 (the
local commit `514b821`, not pushed): the two corpus files met the line of `own/name36`, which M3-37
added in the same place; both lines are kept, this one last. The command on `3e1ffc1`: exit 2 in 28
s, `port.py: no line of tests/corpus.txt: own/scuba`. On the change: exit 0 in 265 s with
`own/scuba equal`, `own/scuba: identical: 258 tics`, `own/scuba: frames identical: 2`,
`100% tests passed out of 1` and `100% tests passed out of 188`: `retail` 7, `replay` 120, `own` 13,
`unit` 44, `exeframe` 4 (the tree has three tests of `selfframes` more, which the list of the
command does not name). The tree clean, `TMPDIR` empty and no emulator left after it. The sha256 of
the trace, of the file of frame lines and of the script are those this text gives.
`style.py --check 3e1ffc1`, `baseline.py --check 3e1ffc1`, `licences.py` (399 files), `layers.py`
(118 files) and `converge.py --check`: exit 0 each; `tools/frame/status.py --improved 3e1ffc1` and
`tools/trace/status.py --improved 3e1ffc1`: exit 1 each, with the lines above.

Each break of the list above made again on `514b821`, alone and undone at once, each judged by the
one part of the command that fails: `status.py own/scuba` for the first four,
`regen.sh --check --frames --only own/scuba` for the EXE's frame line,
`ctest -R "^exeframe_own/scuba$"` for the frame status and, after `cmake -B build -S .`, for the
block; the last by the whole command. The lines and the exit statuses are those the list gives. A
break of the script or of the trace also prints
`status.py: tests/corpus-status.txt has own/scuba equal`. The break of the frame line, with the
emulator: exit 1 in 48 s. The last: exit 8 in 217 s, `99% tests passed, 2 tests failed out of 188`,
the two tests the list names, each with `first difference at offset 0`; the control after it: exit 0
in 242 s. The 185 of the list is the count of `d77ceb2`.

Then the same change carried onto `6b41bfa`, which holds M3-35 (the local commit `0ee20cc`, not
pushed; no conflict): M3-35 changes `G/game.c` from line 8593 on and three files of `tools/check/`,
no test and no file of this change. The command on `6b41bfa`: exit 2 in 4 s with the same line. On
the change: exit 0 in 219 s with the same five lines; the checkers and the two `--improved` as
above, against `6b41bfa`. The breaks were not made again there.

**Started on the `master` that first holds this paragraph**, 2026-12-27; its files outside `docs/`
are those of `6b41bfa`.

**Not here**: the four lines (M5-20); the recording (M5-22); a line with the other screen size.
A frame before the dive is not in `tests/frames.txt`: at tic 100 (no mask) the EXE gave
`100 e7680514 82addd76` (round one, on `1a4ddce`), and the port gives `differs: indexes` there
with and without the four lines of M5-20; no issue owns that cause yet. On `c2f3e3a` 59 of the 94
lines of `tests/frame-status.txt` are `indexes`.

**Seen by its review** (pull request 275 on the head `6e1f098`, accepted and merged as `9d01e3a`),
2026-12-27: nothing against the change. The command by the coordinator on `master` at `9d01e3a`:
exit 0 in 231 seconds, `own/scuba equal`, `own/scuba: identical: 258 tics`,
`own/scuba: frames identical: 2`, `100% tests passed out of 1` and `100% tests passed out of 188`,
the tree clean and `TMPDIR` empty after it.

- The review made the trace and the two frame lines again with the emulator: the bytes and the two
  sha256 of this text. Ten breaks, one for each thing under "Tested by the acceptance command", and
  one again by hand from a clean tree: none survives, each with the line this text gives. The digit
  of the seed that the break of the trace changes is not named here; the first and the last give the
  same line.
- `exeframe_own/scuba` passes while the port draws both frames otherwise than the EXE
  (`own/scuba: equal 0 of 2 frames`): the status `indexes` is what this text asks for, and M5-20
  turns both lines.
- The `if(EXISTS ...)` of the block of step 7 is read when the build is configured, as the one of
  the 1.5 loop is: with `tests/frames/own/scuba.txt` taken away in a built tree,
  `cmake --build build` does not configure again and the test stays registered. This text does not
  name it.
- The comment that heads the loop over own lines names the trace test alone; the loop gave each line
  a second test before this change and gives a line with frames a third now. Read in its place the
  comment stands.
- On the head the port writes 129 traces, 123 of 1.5 and 6 of `own/`.

## M5-22 A recording keeps every record of its script, whatever a frame costs

- Kind: non-simulation
- Depends: M3-11
- Traces: unchanged: playback reads no script, and the change acts only with `DN3D_INPUT`; measured byte for byte on the whole corpus, see below
- Acceptance: `sh -c 'cmake -B build -S . && cmake --build build -j8 && ctest --test-dir build -R "^record_whole_scuba$" --no-tests=error --output-on-failure && python3 -B tools/trace/status.py --check && python3 -B tools/frame/status.py --check && ctest --test-dir build -L "retail|replay|own|unit|selfframes|exeframe" -j8 --no-tests=error --output-on-failure'`
- Runs on: data

Goal: `tools/trace/record.py` makes the port record every record of a script of
`tools/trace/mkdemo.py`, however many times one frame samples the clock, so that a new own line
of the corpus (M5-21) passes its `record_bytes_` test. The change is in the project's test hook
alone; what the port does without `DN3D_INPUT` does not change (AGENTS.md section 2, rule 2).

This issue is for the author who has read AGENTS.md and this text and nothing else. Measured by
a drafting agent on 2026-12-27 on `c2f3e3a` and on a local commit on it, `f3ed664`, never
pushed; GCC of the machine, the game files of 1.5, other agents building and running emulators
on the machine. No byte of a game file is in this text; a map is named by its file name.

**The defect, measured.** A scratch build of `c2f3e3a` (never committed, deleted) printed to
stderr, at each record `plat_script_next` gave in `faketimerhandler` and at each move
`domovethings` took (`G/game.c:9499`, `movefifoplc++`), the record's number,
`movefifoend[myconnectindex]`, `movefifoplc`, `totalclock` and the record's bits. Recorded the way
`record.py` records, `DN3D_UNTIMED=1`, SDL's dummy drivers:

- `tests/demos/scuba.txt` (258 tics, brought by this issue): records 0 to 112 are read from clock
  12 to 472, while the level is entered; `domovethings` takes moves 0 to 112 at clock 472. Record
  113 is read at clock 476 into slot 113. Until `domovethings` takes move 113, at clock 1520, 259
  records are read in one pass of the main loop (`movefifoend` 113 to 372). The script ends at
  record 258 (clock 1056); from there `plat_script_next` gives the quit record
  (`Platform/src/plat_script.c:85-89`). Record 369, a quit record, is written at clock 1500 with
  `movefifoend` 369 and `movefifoplc` 113: slot 369 & 255 = 113, the slot of record 113, which
  `domovethings` had not taken. Move 113 then carries the quit bit, `domovethings` ends the
  recording (`G/game.c:9506-9510`), the port exits 0. 456 records read, 114 moves taken, a demo
  of 757 bytes where `mkdemo.py` makes 794; `record.py --same`: `first difference at offset 0`.
  87 records were written over a move not taken; the most moves waiting at a read was 341.
- `tests/demos/holster.txt`, which records whole: 131 records before the first move, the most
  moves waiting at a read 208, none written over one not taken; 424 records read, 261 moves.
- Why one pass reads so many: with `DN3D_UNTIMED=1` each `sampletimer` adds one tic to the clock
  (`Platform/src/plat_clock.c:58-60`); `getpackets` calls `sampletimer` (`G/game.c:441`), and
  `faketimerhandler` calls `getpackets` once the clock is a tic ahead (`G/game.c:775-783`), then
  reads a record (`G/game.c:794-806`). So each call of `faketimerhandler` while a frame is drawn
  (`E/tiles.c:149`, `160`, `165` for each tile loaded, 27 calls in `E/engine.c`) adds a move.
  The queue `inputfifo` holds `MOVEFIFOSIZ` 256 (`G/duke3d.h:125`, `RECON: DUKE3D.H:77`).

**What is the original's, what is the test mode's.**

- `RECON: GAME.C:708-997`, `faketimerhandler`, under no preprocessor block: it returns unless
  `totalclock >= ototalclock+TICSPERFRAME` and `ready2send` (line 720), adds `TICSPERFRAME` to
  `ototalclock` (721), calls `getpackets` and returns if its output circle holds 16 (723),
  returns if another player lags 200 moves (725-727), calls `getinput` (729) and writes one
  move. `getinput` (`RECON: PLAYER.C:2490`) fills `loc` and touches no queue index. `getpackets`
  (`RECON: GAME.C:432-706`) returns at once with one player (445); its block
  `#if (APPVER_DN3DREV < AV_DR_DN3D15)` (450-455) is not in 1.5. `moveloop` (8803-8821) takes
  every waiting move with one player (`bufferjitter` 0). `totalclock` is raised by
  `timerhandler` (174-177), which `inittimer` schedules `TICRATE` (120) times a second (179-183).
- So in the DOS game one move is added for each 4 units of a clock that runs in real time, 30 a
  second, and nothing in the source bounds the moves waiting against `MOVEFIFOSIZ`: a frame of
  more than 256/30 s would overwrite there too. That is the original's, with a real clock, and
  stays (AGENTS.md section 2, rule 2). The port with a real clock samples the host's clock
  (`Platform/src/plat_clock.c:61-76`) and keeps it.
- The tree's own: `sampletimer` in `getpackets` (`G/game.c:441`, from the xDuke import
  `ebe36c1`; the source has no `sampletimer`); the untimed clock, `DN3D_UNTIMED=1`, "each sample
  gives one tic, or none while a frame is held" (`Platform/src/plat_clock.c:24-25`), added by
  pull request 163 (M1-11, closes issue 11) and moved into the platform layer by pull request 183
  (M2-07, closes issue 23); the hook that reads `DN3D_INPUT` (`G/game.c:794-806`,
  `Platform/src/plat_script.c`), added by pull request 213 (M3-11, closes issue 39). Under the
  untimed clock a move costs no time, so the number of moves a frame adds is the number of
  times it calls `faketimerhandler`: this exists only in the project's test mode.
- Playback (`tools/trace/port.py`, `regen.sh`, the frame tests) is not touched: `ready2send` is 0
  there, `faketimerhandler` returns at line 775 before it reads input.

**Where to mend it.** Three places were weighed by the drafting agent.

1. The untimed clock: it gives a tic for each sample, and it sees neither the queue nor whether
   a script is read. To bound it, it would have to give at most some number of tics between two
   frames shown: a constant below 256 chosen by hand, a change to the playback of every corpus
   line (which runs on the same clock), and loops that wait on the clock without showing a frame
   (`G/game.c:384`, `9842`; `G/menues.c:4649` shows a frame each 10 units) would stop at the
   bound if they came after it. Not taken.
2. `tools/trace/record.py`: it cannot see the queue or the cost of a frame; it could only make
   scripts shorter or wait at their start, which moves the loss (round one: 80 tics of standing
   more moved it from tic 113 to tic 154). Not taken.
3. The hook in `faketimerhandler` (`G/game.c:794-806`, the project's lines, not the source's): it
   sees both indexes. With a script, it reads no record and adds no move while
   `movefifoend[myconnectindex]-movefifoplc` is `MOVEFIFOSIZ`; the clock goes on, the main loop
   draws the frame, `moveloop` takes the 256 moves, the next call reads the next record. It needs
   to know a script is read before it reads one: a function of `Platform/src/plat_script.c`.
   Without `DN3D_INPUT` the function gives 0 and the hook does what it does today. Taken.

`faketimerhandler` is not simulation code by AGENTS.md section 5 (`domovethings` does not run
it); `Game/src/game.c` is not compared by `tools/check/converge.py` (`tools/check/converge.txt`).

**The change.** Files: `Platform/src/plat_script.h`, `Platform/src/plat_script.c`,
`Game/src/game.c`, `tests/unit/test_plat_script.c`, `tests/demos/scuba.txt`, `CMakeLists.txt`.
No other file.

1. `Platform/src/plat_script.h`, after the declaration of `plat_script_next` and an empty line:
   `// 0 without DN3D_INPUT, else 1: before, during and after the records of FILE. Reads the` /
   `// variable, and opens FILE, if no earlier call did.` /
   `b32 plat_script_on(void);` and an empty line.
   The comment above `plat_script_next` becomes the four lines below: its sentence "The variable is
   read at the first call." holds no longer, since step 3 calls `plat_script_on` first, and becomes
   "The variable is read by the first call of this function or of plat_script_on."; the rest of the
   comment keeps its words. Until the first review this step gave no words for it, and the second
   line of the comment of `plat_script_on` ended "as plat_script_next does at its first call."

   | Line | Text |
   |---|---|
   | 22 | `// Without DN3D_INPUT: 0, *out not written. Else 1 and the next record of FILE; after the last,` |
   | 23 | `// for ever, a record that is 0 but for PLAT_SCRIPT_QUIT. The variable is read by the first` |
   | 24 | `// call of this function or of plat_script_on. A FILE that cannot be opened: one line on` |
   | 25 | `// stderr and exit status 1.` |

2. `Platform/src/plat_script.c`, after `plat_script_next`: `b32 plat_script_on(void)` whose body
   is `if (state == SCRIPT_UNREAD) {`, `open_file();`, `}` (the opening brace on the line of the
   `if`, as the file has it: this text first said "braces on their own lines", which the file does
   not have; corrected on 2026-12-27 after the author's report, before the review) and
   `return state != SCRIPT_NONE;`.
3. `Game/src/game.c`, in `faketimerhandler`, inside `if( !CONSOLE_IsActive())` and before the
   comment `// DN3D_INPUT: the next record of the file, in place of getinput`, indented 8:
   `// DN3D_INPUT: no record while the queue holds MOVEFIFOSIZ moves, or it would be written` /
   `// over the move domovethings takes next. Under DN3D_UNTIMED=1 each sample of the clock` /
   `// is a tic, and one frame can sample it more often than that.` /
   `if (plat_script_on())`, `{`, `if (movefifoend[myconnectindex]-movefifoplc >= MOVEFIFOSIZ)`,
   `{`, `return;`, `}`, `}` (braces on their own lines as the hook's), and an empty line. Eleven
   lines; nothing else of the file.
4. `tests/unit/test_plat_script.c`: its second line becomes
   `// plat_script_next, plat_script_key and plat_script_on. Usage: test_plat_script FILE | none`;
   `assert(plat_script_on() == 1);` at the end of `after_the_end`;
   `assert(plat_script_on() == 0);` after `unsetenv` in `none` and at its end.
   Until the first review this step put the first assertion after `setenv` in `main` as well: both
   forms then called `plat_script_on` before `plat_script_next`, and no test ran the read of the
   variable in `plat_script_next` any more. Now the form FILE reads it in `plat_script_next`, as on
   the base, and the form `none` in `plat_script_on`.
5. `tests/demos/scuba.txt`: the script, 23 lines, a line of the file to a row below, the comment of
   each `tic` line starting at column 41 (sha256
   `27f0611432ee719e17cb66915153ff4ee8312fdde53484dd779653bf25885924`). This text first pointed at a
   step of M5-21, whose text no longer holds the script: corrected on 2026-12-27 after the author's
   report, before the review. M5-21 then adds its corpus line and does not bring the file.

   | Line | Text |
   |---|---|
   | 1 | `# One player on E3L3, 258 tics: turns, opens the door behind the start, takes the scuba gear` |
   | 2 | `# (sprite 178), runs to the water of sector 141 and falls into it; the transport of sprite 271` |
   | 3 | `# puts the player under water, where scuba_on is 1 from tic 212. fvel and svel are the velocity` |
   | 4 | `# on the map's x and y axes.` |
   | 5 | `volume 2` |
   | 6 | `level 2` |
   | 7 | `skill 2` |
   | 8 | `name DUKE` |
   | 9 | `# ud.m_ffire starts as 1 (RECON: CONFIG.C:292) and the port has no switch for it, so a` |
   | 10 | `# recording says 1.` |
   | 11 | `ffire 1` |
   | 12 | empty |
   | 13 | `tic 5                                   # stand` |
   | 14 | `tic 4 avel=-128                         # turn to the door, angle 503` |
   | 15 | `tic 12 svel=1280                        # step back to the door` |
   | 16 | `tic 1 bits=0x20000000                   # open, bit 29` |
   | 17 | `tic 18                                  # stand: the gear is taken` |
   | 18 | `tic 40 svel=-2560                       # run north` |
   | 19 | `tic 20 fvel=-1000 svel=-2357            # run past the pillar of sector 217` |
   | 20 | `tic 30 svel=-2560                       # run north` |
   | 21 | `tic 30 fvel=2560                        # run east` |
   | 22 | `tic 18 svel=-2560                       # run into sector 141` |
   | 23 | `tic 80                                  # fall into the water, then stay under it` |

6. `CMakeLists.txt`, after the `endforeach()` of the loop over the 1.5 replays and an empty line:
   `# A script the port records whole whatever a frame costs: one of its frames samples the clock`
   / `# more often than the queue of moves holds (M5-22).` /
   `add_test(NAME record_whole_scuba` /
   `         COMMAND python3 tools/trace/record.py tests/demos/scuba.txt --same --exe ${DUKE3D_EXE}`
   / `         WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})` /
   `set_tests_properties(record_whole_scuba PROPERTIES LABELS retail)` and an empty line.

The test plays `tests/demos/scuba.txt` and not a smaller script: what overruns is the first
frame drawn after the 113 records read while the level is entered, at the place the script has
reached by then; a shorter script must hold the same first 80 tics and a stand past tic 113
(round one: the first six tic lines and 150 tics of standing lose records, the first five do
not), so it would be the same file cut, a second script of the same map. With the corpus line
of M5-21, `record_bytes_own/scuba` runs the same recording; this test is then one of two, and
stays until an issue says otherwise (AGENTS.md section 2, rule 3).

**Measured by the drafting agent**, 2026-12-27.

- On `c2f3e3a` with steps 5 and 6 alone (the test, no C change): `ctest -R
  "^record_whole_scuba$"` prints `first difference at offset 0`, `0% tests passed, 1 tests failed
  out of 1`, exit 8.
- On `f3ed664`: `record.py --same` of each script of `tests/demos/`, exit 0: `scuba` `the same
  bytes: 794`, `walk` 845, `holo` 762, `crane` 817, `holster` 771.
- The scratch build of `f3ed664`, same prints and a print where the hook returns: on `scuba.txt` the
  hook returns 3 times (clock 1500, 1504, 1512, `movefifoend` 369, `movefifoplc` 113), no record is
  written over a move not taken, the most moves waiting at a read 255 (256 at a call of
  `plat_script_on`), 453 records read, 259 moves taken (258 and the quit), 794 bytes. On
  `holster.txt` the hook never returns and the lines printed are those of `c2f3e3a`, byte for byte.
- The traces: `ctest -L "retail|replay|own|unit"` on `c2f3e3a` and
  `ctest -L "retail|replay|own|unit|selfframes|exeframe"` on `f3ed664`, each with
  `DN3D_KEEP_TRACES` set to a directory of its own: 127 trace files each, `diff -r` of the two
  prints nothing, exit 0. On `f3ed664` the run passes 185 of 185 in 174 s (unit 43, selfframes
  3, exeframe 3, `record_whole_scuba` among the retail 7). On `c2f3e3a` it passed 177 of 178:
  `regen_test` failed because the drafting agent's `TMPDIR` held `..`, and passes alone with the
  same path written without it.
- The checks on `f3ed664`: `style.py --check c2f3e3a` `style: not worse than c2f3e3a...`,
  `licences.py` `no finding in 388 files`, `layers.py` `no finding in 117 files`,
  `converge.py --check` `the counts of tools/check/converge.json hold`, `tools/trace/status.py
  --check` and `tools/frame/status.py --check`: exit 0 each; `baseline.py --check c2f3e3a`
  `baseline: not worse than c2f3e3a`, exit 0.
- The acceptance command on `c2f3e3a`: exit 8 in 3 s, `No tests were found!!!` at its first
  `ctest`. On `f3ed664`: exit 0 in 180 s, `100% tests passed out of 1`, then
  `100% tests passed out of 185`.

**Tested by the acceptance command**, each broken alone on `f3ed664` by the drafting agent and
undone, judged by the whole command; controls before the first and after the last: exit 0.

- The guard of step 3 taken away: `record_whole_scuba` prints `first difference at offset 0`,
  exit 8 in 5 s.
- `>= MOVEFIFOSIZ` written `> MOVEFIFOSIZ` (one move more, written over the next one): the same,
  exit 8 in 5 s.
- `plat_script_on` of step 2 returning `state == SCRIPT_RECORDS` (no guard once the quit record
  is given, which is what overwrote slot 113): the same, exit 8 in 4 s.
- `plat_script_on` returning 1 without `DN3D_INPUT`: `plat_script_none (Subprocess aborted)`,
  `test_plat_script.c:109: assertion failed: plat_script_on() == 0`, 184 of 185 pass, exit 8 in
  185 s.
- The test of step 6 taken away: `No tests were found!!!`, exit 8 in 3 s.
- `tests/demos/scuba.txt` taken away: `record.py: tests/demos/scuba.txt: No such file or
  directory`, exit 8 in 3 s.
- Control after the last: exit 0 in 186 s.
- Added on 2026-12-27 after the first review, by the coordinator on the answer, judged by
  `ctest --test-dir build -R "^plat_script"` (the two unit tests, which the label run of the command
  holds): the read of `plat_script_next` taken out (its three lines `if (state == SCRIPT_UNREAD) {`,
  `open_file();`, `}`): `plat_script (Subprocess aborted)`,
  `test_plat_script.c:68: assertion failed: got.avel == want[i].avel`, 1 of 2 pass, exit 8. On the
  head of the first review that break passed the whole command (the review's run). The fourth row
  again on the answer: `plat_script_none (Subprocess aborted)`,
  `test_plat_script.c:109: assertion failed: plat_script_on() == 0`, 1 of 2 pass, exit 8; the
  control after them, 2 of 2, exit 0.

**Not tested by it**:

- A script under a real clock (`DN3D_INPUT` without `DN3D_UNTIMED=1`): `record.py` always sets
  both; the hook acts the same there, no test runs it.
- A frame that calls `faketimerhandler` more than twice 256 times: the hook waits as often as
  needed; the longest wait measured is the 3 returns above.
- `build-clang`, `build-uchar`, `build-mingw`: not run.

**Measured by the coordinator**, 2026-12-27, `LC_ALL=C`, `nice -n 19`, other agents building and
playing. The six files of "The change" and the files this text cites have the same bytes on
`c2f3e3a` and on `5496703`, so the line numbers above are those of `5496703`; each cited line of the
tree and of `RECON:` was read there. `f3ed664` carried onto `5496703` (a commit of its own, not
pushed): the acceptance command exits 8 in 95 s on `5496703`, from a tree not yet built, with
`No tests were found!!!`; on the change it exits 0 in 240 s with `100% tests passed out of 1` and
`100% tests passed out of 185`; `tests/demos/scuba.txt` has the sha256 above;
`style.py --check 5496703`, `layers.py` and `licences.py` exit 0; `TMPDIR` empty and the tree clean
after it. The number of tests is the tree's, and other merges move it.

**Decided by the coordinator**, 2026-12-27; the owner may overturn each.

- The guard is in the hook, the third place weighed: the untimed clock and `record.py` stay as they
  are.
- It acts whenever `DN3D_INPUT` is set, under a real clock too: `DN3D_INPUT` is the project's test
  hook, and what the port does without it does not change (AGENTS.md section 2, rule 2).
- `plat_script_on` is visible to `G/game.c`, which calls it (AGENTS.md section 8 asks in the issue
  before visibility widens): granted. It is declared in `Platform/src/plat_script.h` beside the two
  functions the game calls already.
- `record_whole_scuba` and, after M5-21, `record_bytes_own/scuba` run the same recording, and both
  stay (AGENTS.md section 2, rule 3).
- The issue is in M5 because the line it serves, M5-21, is there for a frame.

**Seen by the first review** (pull request 272 on the head `d13cde0`, rejected), 2026-12-27. One
reason, row 13, and this text was its cause: step 3 puts `plat_script_on` before `plat_script_next`,
so the older sentence of `Platform/src/plat_script.h:23-24`, "The variable is read at the first
call.", is false for every caller the tree has; step 1 repeated it and no step gave it new words.
Nothing else stood against the change: the command twice on the head, exit 0 in 238 s and 198 s; 127
kept traces the same bytes on base and head; the six breaks with the lines this text gives and one
by hand from a clean tree; `build-clang`, `build-uchar` and `build-mingw`; the script's comments
held by a build that prints the player (sprite 178, sector 141, angle 503, `scuba_on` from tic 212).

**The answer** changes two files: `Platform/src/plat_script.h` (the two comments of step 1, no code)
and `tests/unit/test_plat_script.c` (one line less, in `main`: step 4). The four other files keep
the bytes of `d13cde0`. By the coordinator on `d13cde0` with the answer (the local commit `8b47606`,
not pushed), `LC_ALL=C`, `nice -n 19`: the acceptance command exits 0 in 258 s with
`100% tests passed out of 1` and `100% tests passed out of 185`; the tree as before it and `TMPDIR`
empty after it; the two breaks under "Tested by the acceptance command".

- The comment of the hook says "Under DN3D_UNTIMED=1 each sample of the clock is a tic";
  `Platform/src/plat_clock.c:24-25` adds "or none while a frame is held". It stays: a frame is held
  only while a demo plays, where `faketimerhandler` returns before the hook (the review's
  reading), so the sentence holds in its place.
- The text of the pull request quoted this issue with words it does not have ("in the file's style"
  for "as the file has it") and named the braces of step 2 under its departures, which are this
  text's: the new text quotes the issue as it stands.
- A break of the unit test is judged by its two tests alone where the label run of the command holds
  them: the whole command then fails in the same place.

**Seen by its second review** (pull request 272 on the head `f6721fb`, accepted and merged as
`3e1ffc1`), 2026-12-27: nothing against the change. The command by the coordinator on `master` at
`3e1ffc1`: exit 0 in 219 seconds, `100% tests passed out of 1` and `100% tests passed out of 188`,
the tree clean and `TMPDIR` empty after it. The 185 of this text is the count of the head: M3-37 and
M7-01, merged since, add tests.

- The new sentences of `Platform/src/plat_script.h` were held against each caller with a debugger on
  the read of the variable, which happens once in each: the hook (from `plat_script_on`), the unit
  test with a FILE (from `plat_script_next`) and the test `none` (from `plat_script_on`).
- The break this text added (the read of `plat_script_next` taken out): the whole command exits 8
  with `plat_script (Subprocess aborted)` and `test_plat_script.c:68`, in a scratch tree and by hand
  from a clean tree; on `d13cde0` it passed. The fourth row again: `test_plat_script.c:109`.
- Not run: a FILE that cannot be opened (read in `open_file`, which both functions call); the
  geometry behind the comments of `tests/demos/scuba.txt`; the other build directories in `merged`.

**Started on the `master` that first holds this paragraph**, 2026-12-27; its files outside `docs/`
are those of `956e69b`.

**Not here**: the corpus line of the script (M5-21); the four mask lines (M5-20); any change to
the untimed clock, to playback or to what the port does without `DN3D_INPUT`.


## M5-23 The rest of engine.c against the 1996-11-12 engine

- Kind: drawing
- Depends: M3-41, M5-10
- Traces: unchanged: expected, the units are those the tic does not run; to be measured
- Acceptance: `sh -c 'echo stand-in: the drafting agent of this issue writes the command; exit 1'`
- Runs on: data

Not brought to standard. Known, by the drafting agent of M3-20 and the coordinator on `131c786` with
the row of M3-20: without its list `Engine/src/engine.c` has 628 hunks against
`build/refs/recon-build/ENGINE.C` in 134 units; the 38 units of `tools/check/engine-sim.txt` hold 91
of them (M3-20, M3-38 to M3-41), and 537 are left: 20 in the `(file)` unit (declarations: stereo and
voxel state, drawing buffers, `pvWalls`, `pcxheader`, `slopalookup[16384]` for 2048,
`radarang2[MAXXDIM+1]`, `moustat`, which M3-42 has) and 517 in drawing, the 2D map, the editor,
video and mouse, and in functions the tree alone has (`_swap16`, `_swap32`, `write8`, `write16`,
`write32`). When they are done the row loses its list, as the row of `Game/src/game.c` does in
M5-11. This is more than one pull request: the draft cuts it.

Missing: the classes of the 537 and their counts; which hunks a frame of `tests/frames.txt` shows;
the proof for the units no frame reaches (the editor's, `saveboard`); the assembly routines that are
C in the tree (`E/draw.c`, `nsqrtasm` and `krecipasm` of `E/engine.c`: M5-04 to M5-06, M3-46), which
no text decides.

Known since M5-06 was brought to standard (2026-12-28), by its drafting agent on `7bc3bbe` and read
by the coordinator on `a50920f`: `qinterpolatedown16short` and `qinterpolatedown16` are C in
`E/fixedPoint_math.c`, which `converge.py` does not compare and `tools/check/simfiles.txt` does not
name; M5-06 makes the first the pragma's. The second, the 32-bit routine
(`E/fixedPoint_math.c:47-51`), writes the pragma's values but for a count of 0, where the pragma
(`RECON: PRAGMAS.H:3352-3371`, `shr ecx, 1` then `jz skipbegcalc`) writes one value and the tree
none. Its one caller is `E/engine.c:4943`, with the count `rx-lx+1`. Not counted: how often a call
passes 0, and what lies at `lwall[lx]` then. This issue has it, or cuts an issue for it.

Known since the review of M5-06 (pull request 301, 2026-12-28): four sentences of the comments over
`qinterpolatedown16short` in `E/fixedPoint_math.c` hold in one reading of two (M5-06, "Seen by its
review"). "(the add eax and mov eax before each place and call)" leaves out the `add ebx, 0x172f80`
of EXE 1.3D 0x6447c; "It writes count shorts of value >> 16" has its exception in the comment over
the loop; "a count under 0 as one over 2^31" is 2^31 itself for -2^31; "the last short of an odd
count" means the count left when the pairs begin. The issue that next changes that file words them
exactly.

## M5-24 regen_test holds its paths whatever the spelling of TMPDIR

- Kind: non-simulation
- Depends: M5-01
- Traces: unchanged: the change is in `tools/oracle/regen_test.sh`, a test of a tool; no file the port builds or a trace test reads changes
- Acceptance: `mkdir -p build/m524/a build/m524/b && TMPDIR=$PWD/build/m524/a/../b sh tools/oracle/regen_test.sh && rmdir build/m524/b build/m524/a build/m524`
- Runs on: any

Goal: `sh tools/oracle/regen_test.sh` gives the same ten `ok` lines whatever the spelling of
`TMPDIR` it is started with, and its cases still fail when `regen.sh` passes a wrong path to a run
or leaves a run behind (AGENTS.md section 2, rule 3). The change is one block of the test;
`tools/oracle/regen.sh` and `tools/oracle/regen.py` do not change.

This issue is for the author who has read AGENTS.md and this text and nothing else. Measured by a
drafting agent on 2026-12-28 on `a3f1770` and on a local commit on it, `14defe5`, never pushed;
Python 3.14, `/bin/sh` bash, `LC_ALL=C`, other agents building and running emulators on the
machine. `TMPDIR` is written below with `D` for a directory the agent made for the run, and `R` for
`D/b` written relative to the top of the tree. `D/b`, `D/a` and `D/real` exist, `D/link` is a
symbolic link to `real`, `D/lk` one to `c/x`, with `D/c/x` and `D/c/b`.

The coordinator read every cited line on `8a2222c` (`master` on 2026-12-28;
`git diff --stat a3f1770 8a2222c -- tools/oracle` prints nothing, so the line numbers hold there)
and ran the acceptance command there and on a trial commit of its own ("Measured by the
coordinator"). The drafting agent's commit and the coordinator's prove the text; the author writes
the change from the text and runs its own commands.

**What the tree has**, on `a3f1770`, read and run by the drafting agent:

- `tools/oracle/regen_test.sh:29`: `tmp=$(mktemp -d 2>/dev/null)`. `mktemp -d` prints `TMPDIR` as
  given, a `/` at its end taken away: for `D/a/../b` it printed `D/a/../b/tmp.XXXXXXXXXX`.
- The test starts the copy of `regen.sh` with `TMPDIR=$tmp/rtmp` (lines 190, 207, 229).
  `regen.py` makes its directory with `tempfile.mkdtemp(dir=os.environ.get("TMPDIR") or "/tmp")`
  (`tools/oracle/regen.py:408`), after `os.chdir(ROOT)` (line 417), and each run's paths are joined
  to it (lines 217-220, 228). `tempfile.mkdtemp` of Python 3.12 and later returns
  `os.path.abspath` of the name it made, which takes out `.`, `..` and a doubled `/` as text and
  leaves a symbolic link. Python 3.14 gave `D/b/tmpXXXXXXXX` for `dir=D/a/../b`, `D/./b` and
  `D//b`, `D/link/tmpXXXXXXXX` for `dir=D/link`.
- `regen_test.sh:543`, the case `frames`, holds each run's command line against
  `*" --frames ${tics%:*} --frames-out $tmp/rtmp/"*"/${t##*:}.frames"*`: `$tmp` in the spelling of
  `mktemp`, the run's path in that of `os.path.abspath`.
- `regen_test.sh:37`, `scan`, finds a process by `$tmp` in its command line. A stand-in's command
  line names the tree only by `--out` and `--frames-out`, in the spelling of `os.path.abspath`:
  with `..` in `TMPDIR`, `scan` does not see the stand-ins and their children. So `finish`
  (line 261) counts none left whatever is left, and `stop_all` does not kill them.

`sh tools/oracle/regen_test.sh` alone on `a3f1770`, once each:

| `TMPDIR` | Exit | `ok` | Seconds | `FAIL` lines |
|---|---|---|---|---|
| unset | 0 | 10 | 45 | none |
| `D/b` | 0 | 10 | 44 | none |
| `D/a/../b` | 1 | 9 | 44 | `FAIL frames: run of E1L1: ... --frames-out D/b/tmp.X/rtmp/tmpY/1.frames; run of E1L3: ...` |
| `D/./b` | 1 | 9 | 45 | the same, `D/b/tmp.X` in each run |
| `D//b` | 1 | 9 | 44 | the same, `D/b/tmp.X` in each run |
| `D/b/` | 0 | 10 | 44 | none: `mktemp` takes the `/` away |
| `D/link` | 0 | 10 | 43 | none: both sides keep the link |
| `R`, relative | 1 | 3 | 1037 | seven: `failing run`, `silent run`, `no corpus`, `check`, `replay`, `own`, `frames` |
| `D/lk/../b` | 1 | 3 | 1038 | the same seven |

- The relative path: `regen.py` reads it after `os.chdir(ROOT)` of the copy's tree, so its `mkdtemp`
  fails:
  `regen.sh: no temporary directory: [Errno 2] No such file or directory: 'TMP/rtmp/tmpXXXXXXXX'` in
  each case. `signal`, `early signal` and `late signal` pass because exit 1 is what they want;
  `late signal` waits 10 s for a mark in each of its 100 rounds.
- `D/lk/../b`: `mktemp` makes the directory in `D/c/b`, where the kernel goes; `os.path.abspath`
  names `D/b`, which is another directory. `regen.py` then fails at its import of `tracelib`
  (`ModuleNotFoundError`): its `ROOT` is `os.path.abspath(__file__)` (`regen.py:72`). The test's
  `snap` prints `cd: D/lk/../b/tmp.X/tree: No such file or directory` (line 176, bash).
- A `scan` that sees nothing, measured: with `os.killpg` of `regen.py:388` written `os.kill` (the
  stand-in killed, its child left), `TMPDIR` `D/b` gives
  `FAIL signal: 2 stand-ins or children left`,
  `FAIL early signal: 37 ms: 4 stand-ins or children left`, `failing run`, `silent run`, exit 1, six
  `ok`; `TMPDIR` `D/a/../b` gives seven `ok`: `signal` and `early signal` pass, and the children
  were left running after the test ended.
- `ctest --test-dir build -L unit --no-tests=error` on `a3f1770`: `TMPDIR` unset,
  `100% tests passed out of 44`, exit 0, 110 s; `TMPDIR` `D/a/../b`,
  `98% tests passed, 1 tests failed out of 44`, `regen_test` alone failed, exit 8, 105 s. Every
  other unit test makes its directories with `tempfile`, whose spelling is the one its children get.

**The change**, in `tools/oracle/regen_test.sh` alone, after line 63
(`trap 'exit 130' HUP INT TERM`) and its empty line 64: six lines come, the last empty. No line
goes.

- `# $tmp with no symbolic link and nothing os.path.abspath takes out (. or .., a doubled / but a`
- `# leading //): regen.py names what it makes under it by os.path.abspath (tempfile.mkdtemp). The`
- `# case frames holds the path of a run against $tmp, and scan looks for $tmp in command lines.`
- `tmp_real=$(cd -P "$tmp" && pwd -P) || exit 2`
- `tmp=$tmp_real`
- an empty line

The new lines come after the traps, so that `cleanup` removes the directory `mktemp` made when `cd`
fails; that failure is exit 2, a set-up that failed, which the head of the script already names.
`-P` is needed: `pwd` alone keeps a symbolic link, and `cd` without it refuses `D/lk/../b/q` under
dash and under bash started as `sh`, where bash started as `bash` goes to `D/c/b/q`; `cd -P` goes
there under the three. `cd -P` and `pwd -P` give a name with no link, no `.`, no `..` and no doubled
`/` but one: where `TMPDIR` begins with exactly two `/`, bash keeps the two and dash gives one
(three become one under both). `os.path.abspath` leaves such a name as it is, the two leading `/`
too, so `regen.py` then spells every path under `$tmp` as the test does.

**The proof**: the pull request shows the acceptance command on the base, exit 1 with
`FAIL frames: run of E1L1: ...` (the path in that line is the machine's: give its form, not the
path), and twice on its head, exit 0 with ten `ok`; `sh -n tools/oracle/regen_test.sh`;
`sh tools/oracle/regen_test.sh` once with the `TMPDIR` the author works with;
`ctest --test-dir build -L unit --no-tests=error` after a new `cmake -B build -S .` (the test
`start` holds the commit the build was configured on);
`python3 -B tools/check/style.py --check BASE`, `licences.py`, `layers.py`; the three breaks of
"Tested by the acceptance command" between two controls. No trace can change: no file the port
builds from, no corpus line and no trace test is touched, so no corpus run is asked.

**Measured by the drafting agent**, 2026-12-28, on `14defe5`, which is `a3f1770` with the change:

- `sh tools/oracle/regen_test.sh` alone, once each: exit 0, ten `ok`, 44 to 46 s, with `TMPDIR`
  unset, `D/b`, `D/a/../b`, `D/./b`, `D//b`, `D/b/`, `D/link`, `R`, `D/lk/../b` and
  `/D/b` (a leading `//`, not run on `a3f1770`). Each `TMPDIR` empty afterwards.
- `sh -n`: exit 0. `shellcheck -s sh`: exit 0, nothing printed, as on `a3f1770` (no test of the
  tree runs it). No line over 100 columns.
- `cmake -B build -S .` exit 0, `cmake --build build -j8` exit 0;
  `ctest --test-dir build -L unit --no-tests=error`: `100% tests passed out of 44`, exit 0, 99 s
  with `TMPDIR` unset, 90 s with `D/a/../b`. The first run after the commit, without a new
  `cmake -B`, failed `start` alone (`AssertionError: vibe-nukem-3d a3f1770`: the version is taken
  at configure time); after `cmake -B build -S .` it passed.
- `python3 -B tools/check/style.py --check a3f1770`: `style: not worse than a3f1770...`;
  `licences.py`: `no finding in 463 files`; `layers.py`: `no finding in 118 files`;
  `tools/backlog/check.py`: `12 milestones, 194 issues, 0 errors`; exit 0 each.
- The case is not weaker, each break alone in `tools/oracle/regen.py` and undone, with `TMPDIR`
  `D/b` and `D/a/../b`, exit 1 and nine `ok` in each unless said:
  - `"%d.frames"` written `"%d.frm"` at lines 220 and 368 (the tool works, the name is wrong):
    `FAIL frames: run of E1L1: ... --frames-out D/b/tmp.X/rtmp/tmpY/1.frm; run of E1L3: ...`;
  - `os.path.join(tmp, "%d.frames" % i)` written `os.path.join(ROOT, "build", "%d.frames" % i)`
    at lines 220 and 368 (the frames outside the run's directory):
    `FAIL frames: run of E1L1: ... --frames-out D/b/tmp.X/tree/build/1.frames; run of E1L3: ...`;
  - `"%d.frames"` written `"%d.frame"` at line 220 alone:
    `FAIL frames: exit 1, want 0; stdout: fr/a: identical: 5 tics|; run of E1L1: ...`;
  - `os.killpg` of line 388 written `os.kill`: six `ok`,
    `FAIL signal: 2 stand-ins or children left`,
    `FAIL early signal: 43 ms: 4 stand-ins or children left` (46 ms with `D/b`), `failing run` and
    `silent run`, under both spellings; on `a3f1770` the `..` spelling passed `signal` and
    `early signal` (above).
- Not run by the drafting agent: an acceptance command as a whole. The one it wrote made its
  directory with `mktemp -d` and ended with an `rm -rf` of a shell variable inside `sh -c`, which
  this machine's permission check refuses. The coordinator wrote the command above, which removes
  with `rmdir` alone.

**Measured by the coordinator**, 2026-12-28, `LC_ALL=C`, `nice -n 19`, Python 3.14, `/bin/sh` bash,
no game file and no emulator, one agent building beside it; on `8a2222c` and on a local commit of it
that is never pushed and holds "The change" (`4979715`). Each run is the acceptance command whole,
in a worktree with no `build` directory before the first.

- On `8a2222c`: exit 1 in 44 s, nine `ok`, `FAIL frames: run of E1L1: ...`. The test removed its own
  directory: `build/m524/b` is empty; `build/m524` stays, because the `rmdir` is not reached, and
  the next run takes it as it is (`mkdir -p`). `git status --porcelain` prints nothing: `build/` is
  ignored.
- The six lines put after line 64 by a script from the bullets of "The change": the file is byte for
  byte the drafting agent's (`cmp` with `14defe5`); `git diff --numstat`: 6 and 0; `sh -n`: exit 0.
- On `4979715`: exit 0 in 44 s, ten `ok`, and again exit 0 in 44 s. After each: no `build/m524`,
  nothing under the `TMPDIR` the run was started with, `git status --porcelain` empty, no process
  that names `build/m524`.
- `python3 -c` with `tempfile.mkdtemp(dir=...)` for `D/a/../b`, `D/./b` and `D//b`: each directory
  is made in `D/b` and named as its own `os.path.abspath`.
- Not run by the coordinator: `ctest -L unit`, the checkers, `shellcheck`, dash as `/bin/sh`, the
  test under the other spellings of the table (the drafting agent's, above).

**Tested by the acceptance command**, each break alone on the coordinator's trial and undone with
`git checkout`, judged by the whole command: its exit status and the `FAIL` lines of the test. A
control before the first and after the last: exit 0, ten `ok` (44 s and 38 s). After a break
`build/m524` stays, empty of files; the next run takes it.

- The line `tmp=$tmp_real` of the change taken away (`tools/oracle/regen_test.sh:69` on the head):
  exit 1 in 39 s, nine `ok`, `FAIL frames: run of E1L1: ...`. The six lines taken away give the
  same: it is the base.
- `"%d.frames"` written `"%d.frm"` at `tools/oracle/regen.py:220` and `368` (the tool works, the
  name it gives the run is wrong): exit 1 in 39 s, nine `ok`, `FAIL frames: run of E1L1: ...`.
- `os.killpg(` written `os.kill(` at `tools/oracle/regen.py:388` (the stand-in killed, its child
  left): exit 1 in 57 s, six `ok`, `FAIL signal: 2 stand-ins or children left`,
  `FAIL early signal: 30 ms: 4 stand-ins or children left` (the milliseconds vary), and
  `FAIL failing run: still running after 10 s; ...` and
  `FAIL silent run: still running after 10 s; ...`. On the base under this `TMPDIR` the first two
  passed (the drafting agent, above): `scan` saw nothing. The review of pull request 304 made the
  break three times: exit 1 each time, with five, six and five `ok`; with five,
  `FAIL late signal: N us: 2 stand-ins or children left` comes too: under this break `late signal`
  fails by chance.
- `rm -rf "$tmp"` of `tools/oracle/regen_test.sh:60` written `:` (the test leaves its directory):
  the test prints its ten `ok` and `rmdir` fails, first line
  `rmdir: failed to remove 'build/m524/b': Directory not empty`, exit 1 in 43 s. The directory left
  is then removed by hand. Shown here so that the author need not make it: the three breaks above
  are the author's.

**Not tested by it**: `-P` taken from `cd` and from `pwd` (tried by the coordinator: exit 0 in 40 s,
ten `ok`; the command's `TMPDIR` holds no symbolic link, and bash's `cd` and `pwd` take the `..` out
by themselves); a `TMPDIR` with a symbolic link, a relative one, `.`, a doubled `/` (each run once
by the drafting agent, above, not by the command); Python before 3.12, whose `mkdtemp` returns the
name unchanged, so that the case passed there whatever the spelling (read in the Python
documentation of `tempfile.mkdtemp`, not run); dash as `/bin/sh` (its `cd` read by one command,
`dash -c 'cd "$1" && pwd'`, not by a run of the test); a run that is killed before its `rmdir`:
`build/m524` then stays and is removed by hand.

**Not here**:

- `tools/oracle/roundtrip_test.sh:26` and `:115` and `tools/oracle/selftest.sh:76` find the
  processes of a run by the `mktemp -d` spelling (`roundtrip_test.sh:21`, `selftest.sh:31`) while
  the emulator's command line holds what `dostrace.py`'s `tempfile` gives: with `..` in `TMPDIR`
  their check of no process left would see nothing. Read, not run: both start an emulator. M5-26
  has them.
- `tools/check/gitenv_test.sh` exports its `mktemp -d` as `TMPDIR` and holds no path of it against
  a command line or a tool's output (read, lines 25-34 and its cases); not run, its first step is
  `fetch_refs.sh`, which downloads.
- `regen.py` with such a `TMPDIR` given by hand: a relative one is read after `os.chdir(ROOT)`
  (`regen.py:417`, `408`), and one with a symbolic link before `..` names another directory than
  the one `mkdtemp` made. Both are the tool's own; not changed here (AGENTS.md section 2, rule 6):
  M5-26 has them.
- M1-28 (`mkboot.sh --check` of two runs at once): its lines are `tools/oracle/mkboot.sh:45-47`
  and `regen.py:192`; this change touches neither.

**Decided by the coordinator**; the owner may overturn each in a line:

- The cut is the test's own directory made canonical with `cd -P` and `pwd -P`, after the traps. Not
  taken: the pattern of line 543 holding only `*"/rtmp/"*"/1.frames"*` (two lines changed; it stops
  testing that the frames lie under the test's directory, the break that puts them elsewhere would
  pass, and `scan` stays blind); `TMPDIR=$(cd -P ...)` in each `start` (three places for one, and
  the stand-ins `once` and `want_rp` keep the old spelling).
- `pwd -P` and not `pwd`: a plain `pwd` keeps a link that `regen.py` keeps too, but dash's `cd`
  refuses `D/lk/../b`. No test of the tree tells the two apart ("Not tested by it"); the `-P` stays.
- The acceptance command makes its two directories under `build/`, which the tree ignores, and
  removes them with `rmdir`, which is also its check that the test left nothing. It holds no
  `mktemp` and no `rm`: a command that removes a directory named by a variable is one this machine
  refuses to run. It runs the test once, with the `..` spelling; the plain spelling is the CTest
  test `regen_test` of every build.
- The scans of `roundtrip_test.sh` and `selftest.sh` and `regen.py` with a relative `TMPDIR` or a
  link before `..` are M5-26, not this issue: the first two need an emulator, the third is the tool.

Started on the `master` that first holds this paragraph, 2026-12-28; its files under `tools/oracle/`
are those of `a3f1770`.

Settled from what its author raised (pull request 304), before its review: the control before the
first break is the second run of the acceptance command on the head, made straight before that
break, and the text of the pull request says so: "between two controls" asks no third run.
`tools/backlog/check.py` printed 194 issues on the drafting agent's commit and prints 195 on the
base of the pull request, where M5-26 stands: a count of its day, which this issue does not hold.
Nothing else was raised.

Settled after the first review of pull request 304 (`REJECT` on the head `53db213`, one reason, row
13): the first comment line of the change said "no doubled /", and under bash, which is `/bin/sh` on
the machine of the review, a `TMPDIR` that begins with `//` leaves `$tmp` beginning with `//` (the
review: lines 1 to 69 of the head and one `printf`; the coordinator: `cd -P "//tmp" && pwd -P`
prints `//tmp` under `sh` and `bash` and `/tmp` under `dash`, and `os.path.abspath("//tmp/x")` is
`//tmp/x`). The words were this issue's: the cause is the issue. "The change" now gives the three
comment lines anew, and the paragraph under it says what `cd -P` and `pwd -P` give. The two code
lines and the empty line stay; the runs of this text were made with the former words of the three
lines and hold for the code, which does not change. The author answers with one commit that changes
those three lines of `tools/oracle/regen_test.sh` and nothing else, and replaces the text of the
pull request. Two more sentences of this text were corrected in place from the runs of the review:
the break of `os.killpg` gives five or six `ok`; and the `cd` that refuses a link before `..` is
dash's and that of bash started as `sh` (the coordinator ran `cd` and `cd -P` on `D/lk/../b/q` under
`sh`, `bash` and `dash`). Three notes of the review stay as they are. With `CDPATH` exported and a
relative `TMPDIR` that does not begin with `.`, `cd` prints the directory it found and `tmp_real`
holds two lines (the review, line 68 alone); line 20 of the file, older than this change, has the
same `cd`: M5-26 has it. The head of the file (lines 12-15) says what exit 2 means and does not name
the shell's own `cd:` line: it stays, the failure is a set-up that failed. The comment names no
Python version: "Not tested by it" does.

**Seen by its review** (pull request 304: `REJECT` on the head `53db213`, then `ACCEPT` on the head
`f7094a1`, merged as `1189815`), 2026-12-28. The command by the coordinator on `master` at
`d4c7197`, whose `tools/oracle/` is that of `1189815`: exit 0 in 44 s, ten `ok`; `build/m524` gone
and the tree clean after it.

- First round: one reason, row 13, settled above. Besides it: the command on the base exit 1 in 40 s
  with nine `ok` and `FAIL frames: run of E1L1:`; on the head exit 0 twice with ten; the four breaks
  fail; `tmp=$tmp_real` deleted: exit 1, nine `ok`.
- Second round, the same skeptic resumed on one commit of three comment lines: the file made again
  from the six bullets is the head's byte for byte, `git diff --numstat` against the base `6 0`.
  Lines 1 to 69 with one `printf` of `$tmp`, fifteen spellings of `TMPDIR` under `sh`, `bash` and
  `dash`: 45 runs, exit 0 each, `$tmp` its own `os.path.abspath` with no symbolic link in it. Where
  `TMPDIR` begins with exactly two `/`, `$tmp` begins with `//` under `sh` and `bash` and with one
  `/` under `dash`; with three, one under the three.
- The command on `f7094a1`: exit 0 in 42 s and 43 s, ten `ok`, the same bytes. In `merged`, made
  twice because `master` moved with code under the round (pull requests 317 and 318): exit 0 with
  ten `ok` on `e91c462` and on `bf8e9bd`. The test alone with nine spellings: exit 0 and ten `ok`
  each. The `cd` of line 68 made to fail, under `sh` and `dash`: exit 2, one line on stderr, nothing
  left.
- `ctest -L unit` on the head after a new `cmake -B`: 44 of 44. `style.py --check`, `licences.py`,
  `layers.py`, `tools/backlog/check.py`, the two `status.py --check` and `converge.py --check`: exit
  0 each. `shellcheck -s sh` of the file: exit 0, nothing printed.
- Note of the second verdict: the parenthesis of the comment, "(. or .., a doubled / but a leading
  //)", does not list all that `os.path.abspath` takes out: it also takes a `/` from the end of a
  name and makes three leading `/` one. `$tmp` has neither, the comment does not say the list is
  whole, and the clause before it holds. It stays.
- Not checked by the review: `TMPDIR` unset by a run of the test alone (it would write in the
  machine's `/tmp`); the breaks of `tools/oracle/regen.py` on the new head, which has the same
  bytes; a `/bin/sh` that is neither bash nor dash; the unit tests and the checkers in `merged`.

## M5-25 Frames of the EXE that tell where a span starts

- Kind: non-simulation
- Depends: M5-06
- Traces: unchanged
- Acceptance: `sh -c 'echo stand-in: the drafting agent of this issue writes the command; exit 1'`
- Runs on: data

Not brought to standard. Known, by the drafting agent of M5-04 on local commits of `36d1981`,
2026-12-27 and 28: no frame of `tests/frames.txt` tells whether `hlineasm4` draws its exact first
pixels at the right addresses. With M5-04, M5-05 and M5-06 applied, each of these leaves all 96
lines `equal` (`status.py --write`): the one pixel at an even address not drawn exact, the two at 1
modulo 4 not drawn exact, `DOS_FRAMEPLACE` 0x18c8039 or 0x18c803a, a short span of 7 for 8. The
port's own self frames change with each: with M5-04 alone the first differences are at tics 27, 345
and 156 of `1.5/demo1`, `demo2` and `demo3` for the one pixel and for the address, and at 45, 951
and 156 for the two pixels. A frame of the EXE at such a tic would tell.

Missing: the tics, one at least for each of these, with what the port gives there under each; the
frames of the EXE at them (the oracle's run); that each is `equal` on the `master` that holds M5-06;
the acceptance command.

Known since M5-06 was brought to standard (2026-12-28): the paragraph above was measured before
M5-05. Since M5-05, `wallscan` and `maskwallscan` read `DOS_FRAMEPLACE` too, and with 0x18c8039 six
of the seven frame tests fail (M5-05, the last row of its table): the frames of `tests/frames.txt`
tell the low two bits of the address now. The other three (the one pixel, the two pixels, the short
span of 7) and the tics (27, 345, 156; 45, 951, 156) were not measured again on a tree with M5-05
and M5-06.

## M5-26 Oracle tools and tests whatever the spelling of TMPDIR

- Kind: non-simulation
- Depends: M5-24
- Traces: unchanged
- Acceptance: `sh -c 'echo stand-in: the drafting agent of this issue writes the command; exit 1'`
- Runs on: data

Not brought to standard. Known, by the drafting agent of M5-24 on `a3f1770`, 2026-12-28, each line
read again by the coordinator on `8a2222c`:

- `tools/oracle/roundtrip_test.sh:26` and `:115` and `tools/oracle/selftest.sh:76` find the
  processes of a run by the name `mktemp -d` printed (`roundtrip_test.sh:21`, `selftest.sh:31`),
  while the emulator's command line holds what the `tempfile` of `dostrace.py` gives: with a `..` in
  `TMPDIR` their check that no process is left would see nothing. Read, not run: both start an
  emulator.
- `tools/oracle/regen.py:408` reads `TMPDIR` after `os.chdir(ROOT)` (line 417): a relative `TMPDIR`
  is taken from the top of the tree and not from where `regen.sh` was started, and the run stops
  with `regen.sh: no temporary directory: [Errno 2] No such file or directory`. With a symbolic link
  before a `..` in `TMPDIR`, `os.path.abspath` names another directory than the one `mkdtemp` made,
  and `ROOT` (`regen.py:72`, `os.path.abspath(__file__)`) another tree: the import of `tracelib`
  fails. Seen by the drafting agent through `regen_test.sh` on `a3f1770`: exit 1 and three `ok` in
  1037 s with either. Since M5-24 the test hands the tool a canonical directory and passes with
  both.

Known since the review of M5-24 (pull request 304), seen by its skeptic and not by the coordinator:
with `CDPATH` exported and a relative `TMPDIR` that does not begin with `.`, the `cd` of
`tools/oracle/regen_test.sh:68` prints the directory it found, and `tmp_real` then holds two lines;
line 20, `ROOT=$(cd ... && pwd)`, has the same `cd`. The whole test was not run so.

Missing: whether a relative `TMPDIR` is a fault of the tool or of its caller (the docstring of line
406 says "where mktemp -d puts it"); the change, in the tests' own directory names as M5-24 does it
or in the tools; a break that leaves a process and shows the scan sees it under a `..` spelling; the
acceptance command.

## M5-27 setviewtotile steps ylookup by the tile's height

- Kind: drawing
- Depends: M3-43
- Traces: unchanged: `ylookup` is drawing state, read by the drawing routines alone; to be measured
- Acceptance: `sh -c 'echo stand-in: the drafting agent of this issue writes the command; exit 1'`
- Runs on: data

Not brought to standard. Known, by the drafting agent of M3-43 on `390b0c2`: hunk
04ea627d123ff91a of `setviewtotile`, which is off the list of M3-43: `E/tiles.c:50-53` stores
`ylookup[i] = j; j += tileWidth;`, `build/refs/recon-build/ENGINE.C:10831` has
`j = 0; for(i=0;i<=xsiz;i++) { ylookup[i] = j, j += ysiz; }`. The view is `ysiz` wide
(`E/tiles.c:47`, `REF:10829`) and the line `ysiz` bytes (`E/tiles.c:54`, `REF:10832`): for a tile
that is not square the tree's rows overlap. The callers with such a tile: `G/game.c:3316` (100 by
160, the picture of a savegame) and `3326` (200 by 320 at full detail, 100 by 160 at low detail,
when `(tang&1023) == 0`); `xyzmirror` (`G/premap.c:337`) passes tiles 499 and 502, square in the
GRP of 1.5, 1.4, 1.3D and shareware 1.3D. In 129 plays (covered.py) `G/game.c:3316` and `3326`
did not run, `3328` (320 by 320) ran 47306 times: no frame of `tests/frames.txt` draws the case.
`RECON: CONFIG.C:622` reads `Detail` of `[Screen Setup]`, which `tools/oracle/duke3d.cfg` leaves
out (the port's default 1, `G/config.c:245`). M5-05 found the line ("Not here").

Missing: a frame of the EXE that draws a tile that is not square (an own demo with a
configuration of `Detail = 0`, or a tilt of 1024), and the frame test on it before and after;
whether `setviewback` (`E/engine.c:8943-8963`) needs anything (read: as `REF:10836-10859`).
