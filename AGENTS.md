# Rules for agents

Read this file and your issue. Nothing else is assumed. The reasons are in `docs/DIRECTION.md`, the
measurements in `docs/evidence/README.md`.

## 1. The project

A source port of Duke Nukem 3D whose behaviour is identical to the original DOS game, bugs
included, for registered v1.3D, shareware v1.3D, v1.4 and Atomic v1.5. The original `DUKE3D.EXE` files
are the specification. The port is 64-bit, C17, builds with CMake on Linux, macOS and Windows, and
uses SDL3 alone. Only AI agents write the code; every change is proven by a command, not by argument.

## 2. Never

1. Never put game data in a commit, pull request, issue, log, CI artefact or cache: no GRP, CON,
   ART, MAP, EXE, no demo shipped with the game or derived from one, and no RAM or frame dump of
   the game. Retail data lives only in `gamefiles/` (gitignored), which you read and never modify.
   CI downloads shareware 1.3D at run time. Two things are not game data and are committed: demos
   the project makes itself, and trace files.
2. Never change what the original does. No bug fixes, no new options, not even off by default.
3. Never make a check pass by weakening it: no new trace mask, skipped demo, loosened comparison or
   deleted test, unless your issue asks for it and says why the field is not simulation state.
4. Never use another port as evidence or as a source of code: EDuke32, xDuke, JFDuke3D, Rednukem,
   and the `FIX_000nn` comments of this tree. Chocolate Doom is a design reference for networking
   only; its code is not copied.
5. Never add a dependency. SDL3 is the only library the build fetches. No SDL_mixer, SDL_net or
   ENet. The source named in section 12 (Nuked OPL3, the Apogee sound code) is part of the tree.
6. Never work outside your issue. If something else is wrong, report it; do not fix it.
7. Never merge your own pull request, push to `master`, or rewrite pushed history. One exception:
   the coordinator (`docs/backlog/README.md`) pushes commits that change only rules and backlog.

## 3. Sources of truth

Higher decides. Cite one of these for every claim about original behaviour.

| Source | How to cite |
|---|---|
| The DOS EXE of that version | `EXE 1.5 0x2c598`, `EXE 1.4 0x248a0`, `EXE 1.3D 0x47770`: link-time address, LE object 1 based at 0x10000 |
| 3D Realms source release, 2003, its `source/` directory | `2003: ACTORS.C:1455` |
| Ken Silverman's Build release | `KEN: ENGINE.C:4210` |
| gamesrc-ver-recreation (rebuilds the 1.4 and 1.5 EXEs) | `RECON: path:line` |

`sh tools/check/fetch_refs.sh` puts the source releases and `R13:` under `build/refs/`. The EXEs
are in `$DN3D_GAMEFILES`.

For 1.4 and 1.5, read the `RECON:` source first: it rebuilds those EXEs. Disassemble only what
no source shows: a library that comes without source (MACT), a result that depends on the
compiled layout (an unset local, an alignment), and 1.3D.

This tree is the running baseline, cited as `G/` (`Game/src/`) and `E/` (`Engine/src/`). What it
does proves nothing.

Every 1.3D behaviour is read from the 1.3D EXE. A reconstruction of its game code,
abedegno/duke3d-1.3d, is cited as `R13: path:line`. It is a guide to where the EXE differs and is
not evidence: its rebuild cannot be repeated. A claim about 1.3D cites the EXE address; `R13:` may
stand beside it. Its code is not copied.

## 4. Priorities

Higher wins.

1. Per-tic simulation state equals the DOS EXE of that version, bugs and undefined-behaviour
   results included.
2. Files the original reads and writes: demos both ways, savegames, config, CON parsing quirks.
3. What the player sees and hears at 320x200.
4. Defined behaviour on 64-bit: an original bug is reproduced by explicit, named code that cites
   the EXE address, never by luck of compiler or memory layout.
5. Readability: sections 7 to 11.
6. Performance.

## 5. Proof

Words used below:

- **Trace:** one line per game tic with the random seed and checksums of the players, live sprites,
  sectors, walls and `hittype[]`, taken at the entry of `domovethings()`. The DOS EXE produces the
  reference trace under an emulator; the port produces its own.
- **Corpus:** the demos every trace test replays: the shipped demos of each version, their input
  streams replayed on other maps (derived at test time, not stored), and demos the project adds to
  reach lines no other demo executes (committed). Reference traces are committed; the oracle job
  on the local runner regenerates them and fails if they differ.
- **Frame test:** one 320x200 frame of the EXE against the same frame of the port, palette indexes
  and colours, with the game clock held at a tic boundary.

Each issue names its kind. The pull request must carry that kind's proof.

| Kind of change | Proof |
|---|---|
| Refactor of simulation code | Traces identical on the whole corpus, and every changed line executed by at least one corpus demo. If a line is not covered, add a demo that reaches it first, in its own pull request. |
| Fix toward vanilla | A corpus demo that diverged from DOS before the change and matches after. If no demo can reach the code: for 1.4 and 1.5 the `RECON:` lines; where no source decides (section 3), and for 1.3D, the EXE address and its disassembly, in the pull request. |
| Non-simulation code | Traces unchanged, plus a test of its own. |
| Rename-only or format-only | Byte-identical compiled code before and after. |
| Drawing code | The frame test on the frames named in the issue. |

Simulation code is everything `domovethings()` runs, the engine functions it calls, the CON
compiler and interpreter, and map, demo and savegame loading.

A simulation file is first made equal to the 1.5 source text (`RECON:`). It has converged when its
diff against that text holds only hunks on the committed allowlist, each with one of these reasons:
fixed-width type spelling, 64-bit pointer storage, explicit reproduction of an original bug, a call
into the platform layer, a 1.3D or 1.4 branch. Until then it is not refactored and its names do not
change. 1.3D and 1.4 behaviour is a run-time branch on the version inside the shared file, citing
the EXE address of that version, added only after the file has converged.

Once `tools/check/converge.py` exists, a change to a file it compares keeps `converge.py --check`
passing: a new hunk goes on the allowlist with its reason and citation, and a count that fell is
committed with `--count`.

Every issue states an acceptance command that exits 0, and whether traces must stay unchanged or
may change and why. Run the command. Paste its output and exit status in the pull request. If you
could not run it, say so; do not describe what it would print.

Retail data exists only on the local runner (label `dn3d-data`, game files at `$DN3D_GAMEFILES`)
and in a local checkout's `gamefiles/`. GitHub-hosted runners have shareware 1.3D only.
`tools/tracespike/` is the throwaway harness that produced the evidence; do not extend it unless
your issue says so.

## 6. Toolchain

- C17: `-std=c17 -Wpedantic`. The only extensions are two GNU attributes, printf format checking
  and must-use result, behind macros in one platform header.
- GCC and Clang only, always with `-fwrapv -fno-strict-aliasing`. On Windows that means MinGW-w64.
  MSVC, 32-bit hosts and big-endian hosts are refused at compile time.
- New files compile with `-Wall -Wextra -Wpedantic -Wconversion -Werror`. Original files have a
  warning count per file that may only fall, measured against the base commit. One exception: a
  line that an issue makes equal to the 1.5 source text (section 5) may bring the warnings that
  text has, when the issue names the file and its count before and after.
- CMake. SDL3 is pinned by hash, built from source and linked statically.
- This is the state M2 reaches. Until then the original files build as issue M1-05 says.
- Tools and tests outside C: Python 3 with the standard library only, or POSIX `sh`. Formatting:
  `clang-format`.

## 7. Faithfulness rules for code

| Rule | Reason |
|---|---|
| One simulation side effect per statement. Calls to `krand()`, and to anything else that changes simulation state, go into locals first, in the EXE's order. | C leaves argument order open; clang and gcc disagree, and the trace diverges. |
| Plain `char` is for text only. Original `char` data is `u8`. | Watcom's `char` is unsigned. |
| No floating point in simulation code. | Results must not vary by CPU or compiler. |
| `rand()` is the project's copy of the EXE's C library generator (EXE 1.5 0xaa3ef), called exactly where the EXE calls it. It is never the host's, and never `krand()`. | Weapon jitter, sound pitch and a few drawing choices use it; the frame test sets its state. |
| A struct read or written as raw bytes has a compile-time size check. | Map, demo, savegame and packet formats. |
| An original bug or undefined read is explicit code with a comment citing the EXE address. | Priority 4. |
| Where the EXE's result depends on the alignment of an address (span loops on the frame buffer, edge arrays stored two columns at a time), compute the alignment from the DOS address and the index, never from a host pointer. | A host buffer is aligned by the compiler and the allocator. |
| No assertion in original code states more than the EXE guarantees. | An assertion firing where DOS carried on changes behaviour. |
| Simulation state, files and packets use fixed-width types only. | They must not vary by platform. |

## 8. Types

- `u8 i8 u16 i16 u32 i32 u64 i64 f32 f64`, and `countof`.
- `size`, `usize`, `uptr` only where libc or SDL requires them.
- `b32` in new code only. Original flags keep their stored width.
- `static` unless another file needs it. Ask in the issue before widening visibility.
- `const` is used: a `const` pointer shows that a helper writes no state.
- A function that can fail returns a struct with an `ok` field if it fits in 16 bytes. Larger
  results are filled through a pointer.
- Zero-initialise, then assign. No initialiser list whose elements have side effects.
- `assert` is the project's own macro: always on, prints file and line, aborts.

## 9. Style

The owner's conventions come first, then Tiger Style as adapted here.

- Functions: at most 70 lines in new code. In original code the number of longer functions may only
  fall. Names under 30 characters.
- Early return and `continue` instead of nesting. Split compound conditions.
- Always `{}`, even on a one-line `if`.
- An enum instead of a boolean parameter: `render(VIS_HIDDEN)`, not `render(1)`.
- Constants for values that recur or come from a specification. One-off self-evident values inline.
- Blank lines between logical blocks, each with a short comment saying what it does and why.
- 100 columns, 4 spaces, `snake_case`, units and qualifiers last (`timeout_ms`).
- Loops have a fixed upper bound. Variables have the smallest scope.
- Every error is handled; must-use results enforce it.
- No allocation after start-up. No recursion and no `goto` in new code; original ones stay until
  their function is split.
- Input is sampled once per tic. No callback touches game state.
- Two assertions per function on average in new code; see section 7 for original code.
- Comments, commit messages and pull requests: as few words as possible. No praise, no superlatives.

## 10. Names

Rename by default, with two exceptions:

1. The name is data the game reads: CON keywords, config keys, file names, command-line switches.
2. Its file has not converged on the 1.5 source yet (section 5).

After convergence a rename is a rename-only change, and the old name goes into the rename table so
citations of the 2003 source stay searchable.

## 11. Layers

Simulation code never calls SDL, sockets, the file system or the clock directly. It goes through
the platform layer. Each layer talks only to the one below it. Engine files stay in a directory of
their own.

## 12. Licences

| Code | Licence |
|---|---|
| Files derived from Ken Silverman's Build engine | his licence, notice kept, own directory |
| Game code from the 2003 release, the Apogee sound code | GPL v2 or later |
| New code | GPL v2 or later with the project's linking exception |
| Nuked OPL3 | LGPL 2.1 or later, one separate unmodified file |
| SDL3 | zlib |

Every new source file (C, CMake, Python, shell) starts with an SPDX line, after a `#!` line if
there is one: `GPL-2.0-or-later WITH AdditionRef-Build-linking-exception` for new C code linked
into the game, `GPL-2.0-or-later` for everything else (build files, tools, tests). Data files
carry none. Do not move code between these groups.

## 13. Commits and pull requests

- One issue, one pull request.
- A bug fix starts with a failing test or a diverging trace. Show it failing, then passing.
- Commit subject: imperative, capitalised, no period, at most 50 characters (72 is the hard limit).
  Blank line. Body wrapped at 72, saying what and why, not how.
- The pull request title is at most 64 characters: the squash commit's subject is the title
  followed by ` (#N)`.
- The pull request states: the issue, the kind of change, the acceptance command with its output
  and exit status, whether traces changed and why, the changed lines no demo covers, and what was
  not checked.

## 14. Review

A second agent, the skeptic, re-runs your acceptance command and the traces itself and reads the
diff without your reasoning. Write the pull request so it stands on its commands. Its protocol,
with the evidence that makes it reject, is `docs/backlog/SKEPTIC.md`. The skeptic merges what it
accepts; nobody else merges.

## 15. Out of scope

Do not build, and do not leave hooks for:

- Play with DOS machines; more than 8 players.
- Shareware 1.1, NAM, WW2GI.
- OpenGL, true colour, widescreen, video sizes outside vanilla's list.
- Music other than OPL.
- What xDuke added: console, cvars, built-in key and video menus.
- EDuke CON extensions, hi-res packs, other ports' demos, savegames or netplay.
- The shipped tools (`BUILD.EXE`, `EDITART.EXE`, `SETUP.EXE`). A setup tool is the last milestone.
- Performance work; mobile, console and web builds.

## 16. When you are stuck

- If the evidence does not decide a behaviour, stop and say what is missing. Do not guess what the
  EXE does.
- If the acceptance command cannot pass without breaking a rule here, stop and report it.
- If this file and your issue disagree, this file wins; report the disagreement.
