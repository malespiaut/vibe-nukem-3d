# M5 Drawing and screens, 1.5 and 1.4

Exit test: `sh -c 'python3 tools/frame/status.py --all-equal && ctest --test-dir build -L "frames|palettes" --output-on-failure'`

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

## M5-02 Frame test on the port, and the EXE's rand()

- Kind: non-simulation
- Depends: M5-01, M2-04
- Traces: unchanged
- Acceptance: `sh -c 'ctest --test-dir build -L unit --output-on-failure && python3 tools/frame/status.py --check'`
- Runs on: data

- `Game/src/crand.c`: the EXE's C library generator, `state = state * 1103515245 + 12345`, result
  `(state >> 16) & 0x7fff` (EXE 1.5 0xaa3ef). Every `rand()` call of the game goes to it, where it
  stands. Unit test: the first five values from state 1.
- The capture of M2-04 holds that state as the oracle does and writes the two checksums.
- Reported by the drafting agent of M3-21, 2026-12-20, not checked by the coordinator: in a
  MinGW build played under Wine the port's own frames of `1.5/demo2` and `1.5/demo3` differ
  from the Linux build's, first at frame 348, tic 1047, in the indexes, and with every
  `rand()` of `game.c` and `player.c` made 0 the two builds gave the same 1311 lines for
  `1.5/demo2`: the host's `rand()` is the cause, which this issue takes away.
- `tools/frame/port.py NAME TIC`: exit 0 when the port's line equals the EXE's. On a mismatch it may
  write both pictures to a temporary directory for the developer; never into the repository or a log.
- `tools/frame/status.py`: `tests/frame-status.txt`, `--check`, `--improved BASE`, `--all-equal`, as
  `tools/trace/status.py`. Expected at first: 13 of the first 27 equal (evidence 1c).
- CTest label `frames`: one test per frame that `tests/frame-status.txt` calls equal.
- `tests/selfframes.txt` and its label go.

Known since M5-01 was brought to standard (2026-12-20). The lists of `tests/frames.txt` are
M5-01's own, 76, 10 and 8 frames of the three demos: the tics of the 27 and 68 frames of
evidence 1c were never kept, so "13 of the first 27 equal" names frames that list does not
have and is measured again when this issue is brought to standard. TIC in
`tests/frames/NAME.txt` is the number of the trace line, from 0; `plat_frame` writes tics
begun, one more, for the same picture: this issue writes or maps. The EXE's frames are taken
with the clock on a tic boundary, `lastvisinc` 0, the second redraw, and the state of
`rand()` 1 before it; the port's side does the same. Nobody has run the port against a line
of M5-01.

Known since the review of pull request 198 (M3-01), not looked into. The port built by Clang
draws 5 of the 901 frames of `1.5/demo1` otherwise than the port built by GCC, in the indexes
alone, at tics 492, 738, 1197, 1875 and 2490; the frames of `1.5/demo2` and `1.5/demo3` and the
traces of the 124 lines are the same. It follows one object: the Clang build linked with
`engine.c.o` of the GCC build draws the frames of `tests/selfframes/1.5/demo1.txt`, which were
written from a GCC build; `engine.c` compiled by Clang at `-O0` and at `-O1` draws as its
`-O2` build. A lead of the review, not tested: pointers cut to 32 bits, through `FP_OFF`
at `E/engine.c` 1866, 3062, 3108, 4777 and 8941 and by a cast of `globalpalwritten` to
`int32_t` at 694 (lines of `14966bc`). Which of the two builds draws
those frames as the EXE does is not known: no frame of the port is held against the EXE yet.
This issue's frame test runs on both builds, `build` and `build-clang`; a frame that the two
draw differently is not called equal before both equal the EXE, and the cause is found here
or in the issue of M5-04 to M5-07 whose frame shows it.

The cause for `1.5/demo1`, measured by the coordinator on `2115f3f`, 2026-12-20 (M5-03 has
the runs): the read past `sintable[]` in `displayweapon`. With that one line as the source
has it, the GCC and the Clang build draw the same 901 frames, and 23 of them are not those of
`tests/selfframes/1.5/demo1.txt`. `sintable[]` is an object of `engine.c`: what lies after it
is the compiler's choice, which is what the linking above showed. The lead on pointers cut to
32 bits is not the cause of this difference; it stays not tested.

## M5-03 Weapon and mask lines of player.c as the source

- Kind: drawing
- Depends: M5-02
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/frame/port.py 1.5/demo1 1800 && python3 tools/frame/port.py 1.5/demo1 2600 && python3 tools/frame/status.py --improved origin/master'`
- Runs on: data

Not brought to standard. Three places of `G/player.c` have parentheses the source does not
have, and compute another number. Found by the drafting agent of M3-15; read by the
coordinator on `8cd199a`, 2026-12-20. The text of this issue before that day said the
reverse of the first.

- `displayweapon`, `case RPG_WEAPON` (`G/player.c:1428`): the tree has
  `sintable[(768+(((*kb)<<7)&2047))]`, the source `sintable[(768+((*kb)<<7)&2047)]` (`RECON:
  PLAYER.C:1637`; 2003: `PLAYER.C:1420`). In C `+` binds before `&`: the source's index is
  `(768+((*kb)<<7))&2047`, inside the table. The tree's is 768 plus a number up to 2047: it
  reads past the 2048 entries of `sintable[]` (`E/build.h:159`) when `((*kb)<<7)&2047` is 1280
  or more. The original has no read past the table there, and nothing of the EXE is needed.
- `displaymasks` (`G/player.c:1226`, `1227`, `1231`, `1232`): the tree has
  `(200-8-((tiles[SCUBAMASK].dim.height)<<16))` and `(200-((tiles[SCUBAMASK].dim.height)<<16))`,
  the source `(200-8-(tilesizy[SCUBAMASK])<<16)` and `(200-(tilesizy[SCUBAMASK])<<16)` (`RECON:
  PLAYER.C:1412-1413`, `1417-1418`). `-` binds before `<<`: the source shifts the difference.

Reported by the drafting agent of M3-15 and measured by the coordinator on `2115f3f`,
2026-12-20, GCC 16.2.1 and Clang 23.1.7, with the first place alone as the source has it
(`Game/src/player.c` 1428, one line, in a tree of its own, never pushed):

- `python3 -B tools/frame/selfframes.py 1.5/demo1 --exe` of the GCC build and of the Clang
  build each print `1.5/demo1: first difference at frame 163, tic 492: indexes` and exit 1:
  the place where the Clang build of the tree stops today.
- `--write` from each build gives the same file of 901 lines (`cmp` exit 0). 23 lines of
  `tests/selfframes/1.5/demo1.txt` change, at the tics 492, 495, 561, 738, 741, 1197, 1200,
  1290, 1293, 1797, 1800, 1839, 1842, 1875, 1878, 1905, 1908, 1944, 1947, 2490, 2493, 2598
  and 2601: the five tics of M5-02's note are among them.
- So what lies after `sintable[]` differs between the two builds, and the committed file
  holds what the GCC build reads there. The pull request of this issue writes that file anew,
  and `frames_1.5/demo1` then passes in `build-clang`.
- Not run: `1.5/demo2`, `1.5/demo3`, the trace tests of that tree, the second place.

The change: the three places as the source has them. They are rows 7, 8 and 11 of the table
the draft of M3-15 holds, and M3-15 leaves them; `tiles[].dim.height` for `tilesizy[]` stays
(M3-20). Before an author starts: the frames are named (those where the launcher fires, and
a play that wears the scuba gear: a corpus line that draws the mask, or a demo of the
project), the acceptance command names them, and the count of `player.c` in
`tools/check/converge.json` and its warnings (`-Wparentheses`) are measured.

## M5-04 Floor and ceiling spans as the assembly draws them

- Kind: drawing
- Depends: M5-02
- Traces: unchanged
- Acceptance: `python3 tools/frame/status.py --improved origin/master`
- Runs on: data

`hlineasm4` (`E/draw.c:57`; `KEN: A.ASM:169-316`): exact texture coordinates only for spans of 8
pixels or fewer and for the 1 to 3 pixels before a 4-byte aligned address; after that the x integer
bits ride in the low byte of the y register (evidence 1c, cause 2). The alignment is that of the
pixel's address in the DOS frame buffer (1.5: 0x18c8038), computed from that address and the index,
never from a host pointer. `tools/tracespike/port-trace.patch` has a register-exact model that
proves the cause; write the port's own.

## M5-05 Wall columns four at a time

- Kind: drawing
- Depends: M5-02
- Traces: unchanged
- Acceptance: `python3 tools/frame/status.py --improved origin/master`
- Runs on: data

`vlineasm4` (`E/draw.c:403`; `KEN: A.ASM:600-745`): four texture positions packed in three
registers; columns 0 and 2 lose the low 9 bits of position and step, columns 1 and 3 keep 16
fraction bits, and `vplce[]` is written back in that form (evidence 1c, cause 3).

## M5-06 Edge arrays two columns per write

- Kind: drawing
- Depends: M5-02
- Traces: unchanged
- Acceptance: `python3 tools/frame/status.py --improved origin/master`
- Runs on: data

`qinterpolatedown16short` (`E/fixedPoint_math.c:49`; `KEN: PRAGMAS.H:1539`; EXE 1.5 0x6e6a8): two
columns per 32-bit write, the first value not masked, so a negative first value takes 1 from the
second. Pairs start at 4-byte aligned DOS addresses: `uplc` 0x1b9e64, `dplc` 0x1b8564, `uwall`
0x1b3c64, `dwall` 0x1bf3e4 (evidence 1c, cause 4). Alignment from those addresses and the index.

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
- Traces: unchanged
- Acceptance: `sh -c 'python3 tools/frame/status.py --check && ! grep -n pixelsAllowed Engine/src/*.c'`
- Runs on: data

`E/draw.c:13`: every pixel drawn decrements `pixelsAllowed`, refilled only by `drawrooms()`
(`E/engine.c:2811`), so a screen with no 3D view goes black after about 22,000 frames. Not in Ken's
source. Remove it.

## M5-11 Converge the drawing and menu code

- Kind: drawing
- Depends: M5-09, M5-10, M3-19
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
