# Trace-comparison spike (throwaway)

Proof for step 1c of the port plan: the original DOS `DUKE3D.EXE` and this tree can both write the
simulation state once per tic, and the two streams can be diffed. Results are in
`docs/evidence/README.md`. This directory is evidence, not port code. Milestone 1 replaces it.

Nothing here contains game data. The DOS side needs files you must supply yourself.

## What each file does

| File | Role |
|---|---|
| `dostrace.py` | Boots FreeDOS in QEMU (TCG), runs the original EXE, stops at every `domovethings()` entry through the gdb stub and writes the raw state. Guest RAM is a shared file read while the VM is stopped. Address table per EXE version (`VERSIONS`). |
| `port-trace.patch` | Scratch changes to this tree (HEAD `e1143cf`): the `DN3D_TRACE` dump in the same byte layout, the `DN3D_FRAME` frame dump (`DN3D_FRAME_KEY=SCANCODE,...` presses one key per redraw first; a negative number releases the key), `DN3D_MENU_FRAME=PREFIX:CLOCK` for a run with no demo, `DN3D_PALLOG=FILE` (every palette given to the video layer), the behaviour fixes found by the trace and frame comparisons, and register-exact models of three drawing routines found by the pixel comparison. Apply with `patch -p1` to a copy, never to the repo. |
| `port-evalorder.patch` | Applied after `port-trace.patch`: forces right-to-left evaluation of the arguments of `EGS` and `cansee`, which makes a clang build match the DOS traces. Evidence only; the port will hoist the calls into locals instead. |
| `build-port.sh` | Builds that copy headless with a stub `SDL_mixer.h`. Needs `-fpermissive` with GCC 14+. |
| `raw2trace.py` (`tracelib.py`, `psfields.py` are in `tools/trace/`) | Turn a raw stream into one text line per tic (CRC32 of players, live sprites, sectors, walls and `hittype[]`, plus the random seed). Masks the fields listed in `tracelib.py`. |
| `tracediff.py` (now `tools/trace/`) | Exit 0 if two traces are equal, else print the first divergent tic. |
| `dumpdiff.py` (now `tools/trace/`) | Field-level diff of one tic. |
| `framediff.py` | Compares one 320x200 frame of the EXE (`dostrace.py --frames`, with `--frame-key 1` for the menu, or `--menu-frame` with no demo) with the same frame of the scratch build (`DN3D_FRAME=PREFIX:TIC,...`): palette indexes pixel by pixel, then the colours in use. |
| `palseq.py` | Fades: the palettes the EXE wrote to the VGA DAC against those the scratch build set, in order. |
| `dossave.py` | Makes the EXE write a savegame through its menu, with keys sent to a free-running guest. |
| `savdec.py` | Decodes a savegame (Ken's `dfwrite` chunks) and checks where its script block sits and what it holds against a RAM snapshot of the EXE. |
| `demo-compare.sh`, `port-only.sh` | Glue for one 1.5 demo. |
| `le.py`, `ledis.py`, `dospeek.py` | LE executable reader, disassembly helper, VM debug helper. |
| `xferaddr.py` | Carries the address table of the 1.5 EXE over to another EXE built from nearly the same source. Gave the 1.4 table. |

## Scratch directory layout (`$DN3D_WORK`)

```
dos/boot.img      FreeDOS 1.3 boot floppy (see below)
dos/c15/DUKE3D/   copy of the 1.5 install + DUKE3D.CFG (sound off, 320x200)
dos/c13/DUKE3D/   copy of the 1.3D install + the same DUKE3D.CFG
dos/atomic.iso    the Atomic CD data track as ISO (the 1.5 EXE checks for the CD)
dos/c14/DUKE3D/   copy of the 1.4 install, its CON files included, + the same DUKE3D.CFG
dos/plutonium.iso the Plutonium Pak CD data track as ISO (the 1.4 EXE accepts either disc)
port-build/       git archive of Engine/ and Game/ with port-trace.patch applied
port-out/         build output
port-run/         duke3d.grp, duke3d.cfg for the port run
traces/
```

Boot floppy: FreeDOS 1.3 Floppy Edition boot image plus `HIMEMX.EXE`, `UDVD2.SYS` and `SHSUCDX.COM`
from the FreeDOS package repository on ibiblio.

```
FDCONFIG.SYS                          FDAUTO.BAT
LASTDRIVE=Z                           @echo off
BUFFERS=20                            \SHSUCDX.COM /D:CDROM1
FILES=40                              C:
DEVICE=\HIMEMX.EXE                    cd \DUKE3D
DEVICE=\UDVD2.SYS /D:CDROM1           DUKE3D.EXE
SHELL=\FREEDOS\BIN\COMMAND.COM \FREEDOS\BIN /E:1024 /P=\FDAUTO.BAT
```

The 1.4 EXE dies with "Invalid Opcode" on this floppy; with `BUFFERS=40` it runs (`docs/evidence/README.md`, 1e).

`DUKE3D.CFG` must set `FXDevice = 13`, `MusicDevice = 13`, `ScreenMode = 2`, 320x200, `ControllerType = 0`.
Sound must be off on both sides: the sound state reaches the simulation (CON `ifsound`).

ISO from a MODE1/2352 `.bin` track: keep bytes 16..2063 of every 2352-byte sector.

## Run

```
export DN3D_WORK=/path/to/scratch
sh build-port.sh $DN3D_WORK/port-build $DN3D_WORK/port-out -fpermissive
sh demo-compare.sh 1 E3L11.MAP 2706        # 1.5 DEMO1
python3 dostrace.py --version 1.3d --boot boot.img --cdrive c13 --map E2L8.MAP \
        --out dos13-demo1.raw --tics 7031   # 1.3D, DOS side only
DN3D_CDROM=plutonium.iso python3 dostrace.py --version 1.4 --boot boot-buffers40.img --cdrive c14 --map E3L11.MAP \
        --args /dDEMO1.DMO --out dos14-demo1.raw --tics 3808
# Scratch build on 1.4: duke3d.grp is the 1.4 GRP, the install's GAME.CON, USER.CON and DEFS.CON sit beside it,
# and the tree's question about CON versions is answered on standard input.
printf 'n\n' | DN3D_TRACE=port14-demo1.raw duke3d /ddemo1.dmo
```

Menu screens, the screen with no demo, fades and a savegame (paths shortened):

```
# Escape, Up, Up, Enter over DEMO1 at tic 300: the credits. The tree needs each key released before the next.
python3 dostrace.py --boot boot.img --cdrive c15 --map E3L11.MAP --args /dDEMO1.DMO --tics 301 --out /dev/null \
        --frames dos-credits:300 --frame-key 1,72,72,28
DN3D_TRACE=/dev/null DN3D_FRAME=port-credits:300 DN3D_FRAME_KEY=1,72,-72,72,-72,28 duke3d /ddemo1.dmo
python3 framediff.py dos-credits.300 port-credits.300.frame out.png

# No demo: the main menu over its background, totalclock held at 1000. 1.3D needs a drive without DEMO*.DMO.
python3 dostrace.py --boot boot.img --cdrive c15 --map E3L11.MAP --args /dNONE.DMO --tics 1 --out /dev/null \
        --menu-frame dos-nd:1000
DN3D_MENU_FRAME=port-nd:1000 duke3d /dnone.dmo
python3 framediff.py dos-nd.menu port-nd.menu.frame out.png

# Fades from start-up into the demo.
python3 dostrace.py ... --tics 200 --out /dev/null --qemu-args "-trace vga_std_write_io -D dos-pal.log"
DN3D_TRACE=/dev/null DN3D_PALLOG=port-pal.bin duke3d /ddemo1.dmo        # 1 KB per palette set, about 50 MB
python3 palseq.py dos-pal.log port-pal.bin

# Savegame: see the head of dossave.py for the disk image, then
python3 dossave.py boot.img c15.img atomic.iso shot "/v1 /l1"
python3 dostrace.py ... --tics 601 --out /dev/null --snapshot 600:ram.bin
python3 savdec.py GAME0.SAV ram.bin
```

Requires `qemu-system-i386`, `mtools`, Python 3 with `capstone` (for `ledis.py` only), GCC, SDL 1.2 headers; `sfdisk` for the disk image of `dossave.py`.

## Known limits

- Hashes players, live sprites, sectors, walls, the seed and `hittype[]` of live sprites. Other globals are not compared.
- A run without `--tics` does not stop at the end of the demo and writes about 0.5 MB per tic. Always pass `--tics`.
- The 1.3D player struct (1362 bytes) is not decoded: its bytes are hashed raw, with `visibility` (offset 616) zeroed.
- `--frame-key` exists for 1.5 and 1.4 only (the address of `KB_KeyDown[]`). QEMU drops `sendkey` while the guest is stopped at a breakpoint.
- A savegame made by `dossave.py` is not reproducible byte for byte: the guest runs freely, so the tic at which it saves varies.
- QEMU's directory-backed drive aborts when the guest creates a file. Anything that makes the game write needs a disk image.
- Works only when the DOS extender leaves paging off (true with HIMEMX and no EMM386).
- Raw streams are 170 to 350 KB per tic. Keep them out of the repo.
- A frame capture sets the EXE's C library `rand()` state to 1 before each redraw, and the scratch build replaces the host's
  `rand()` with the EXE's generator and does the same. Outside a capture the two sequences are unrelated.
- Several emulators at once can make a run miss its boot timeout (seen with seven). Run three or four.
