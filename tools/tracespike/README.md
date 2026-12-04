# Trace-comparison spike (throwaway)

Proof for step 1c of the port plan: the original DOS `DUKE3D.EXE` and this tree can both write the
simulation state once per tic, and the two streams can be diffed. Results are in
`docs/evidence/README.md`. This directory is evidence, not port code. Milestone 1 replaces it.

Nothing here contains game data. The DOS side needs files you must supply yourself.

## What each file does

| File | Role |
|---|---|
| `dostrace.py` | Boots FreeDOS in QEMU (TCG), runs the original EXE, stops at every `domovethings()` entry through the gdb stub and writes the raw state. Guest RAM is a shared file read while the VM is stopped. Address table per EXE version (`VERSIONS`). |
| `port-trace.patch` | Scratch changes to this tree (HEAD `e1143cf`): the `DN3D_TRACE` dump in the same byte layout, the `DN3D_FRAME` frame dump (`DN3D_FRAME_KEY=SCANCODE` presses a key first), the behaviour fixes found by the trace comparisons, and register-exact models of three drawing routines found by the pixel comparison. Apply with `patch -p1` to a copy, never to the repo. |
| `port-evalorder.patch` | Applied after `port-trace.patch`: forces right-to-left evaluation of the arguments of `EGS` and `cansee`, which makes a clang build match the DOS traces. Evidence only; the port will hoist the calls into locals instead. |
| `build-port.sh` | Builds that copy headless with a stub `SDL_mixer.h`. Needs `-fpermissive` with GCC 14+. |
| `raw2trace.py`, `tracelib.py`, `psfields.py` | Turn a raw stream into one text line per tic (CRC32 of players, live sprites, sectors, walls and `hittype[]`, plus the random seed). Masks the fields listed in `tracelib.py`. |
| `tracediff.py` | Exit 0 if two traces are equal, else print the first divergent tic. |
| `dumpdiff.py` | Field-level diff of one tic. |
| `framediff.py` | Compares one 320x200 frame of the EXE (`dostrace.py --frames`, with `--frame-key 1` for the menu) with the same frame of the scratch build (`DN3D_FRAME=PREFIX:TIC,...`): palette indexes pixel by pixel, then the colours in use. |
| `demo-compare.sh`, `port-only.sh` | Glue for one 1.5 demo. |
| `le.py`, `ledis.py`, `dospeek.py` | LE executable reader, disassembly helper, VM debug helper. |

## Scratch directory layout (`$DN3D_WORK`)

```
dos/boot.img      FreeDOS 1.3 boot floppy (see below)
dos/c15/DUKE3D/   copy of the 1.5 install + DUKE3D.CFG (sound off, 320x200)
dos/c13/DUKE3D/   copy of the 1.3D install + the same DUKE3D.CFG
dos/atomic.iso    the Atomic CD data track as ISO (the 1.5 EXE checks for the CD)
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
```

Requires `qemu-system-i386`, `mtools`, Python 3 with `capstone` (for `ledis.py` only), GCC, SDL 1.2 headers.

## Known limits

- Hashes players, live sprites, sectors, walls, the seed and `hittype[]` of live sprites. Other globals are not compared.
- A run without `--tics` does not stop at the end of the demo and writes about 0.5 MB per tic. Always pass `--tics`.
- The 1.3D player struct (1362 bytes) is not decoded: its bytes are hashed raw, with `visibility` (offset 616) zeroed.
- `--frame-key` exists for 1.5 only (the address of `KB_KeyDown[]`). QEMU drops `sendkey` while the guest is stopped at a breakpoint.
- Works only when the DOS extender leaves paging off (true with HIMEMX and no EMM386).
- Raw streams are 170 to 350 KB per tic. Keep them out of the repo.
