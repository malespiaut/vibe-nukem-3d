vibe-nukem-3d
=============

A source port of Duke Nukem 3D whose behaviour is to be identical to the original DOS game, bugs
included, for registered v1.3D, shareware v1.3D, v1.4 and Atomic v1.5. It is 64-bit C17, builds
with CMake and uses SDL3 alone. It is not finished.

It ships no game data. To play, use the game files of a copy you own.

Build
=====

GCC or Clang, the two compilers that build the tree today, CMake 3.24 or later, and network access at
the first configure, which fetches SDL3. On Linux, SDL3 also needs these packages (Ubuntu names):
`libx11-dev libxext-dev libxcursor-dev libxi-dev libxfixes-dev libxrandr-dev libxss-dev
libxtst-dev`.

```
cmake -B build -S .
cmake --build build
```

Licences
========

* `Engine/`: Ken Silverman's Build licence, `Engine/BUILDLIC.TXT`:

  ```
         // "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
         // Ken Silverman's official web site: "http://www.advsys.net/ken"
         // See the included license file "BUILDLIC.TXT" for license info.
  ```

  Works derived from it may be distributed over the Internet only, and free of charge.
* `Game/`: GPL v2 or later, `LICENSES/GPL-2.0-or-later.txt`.
* `Platform/`: GPL v2 or later with the exception of `LICENSES/Build-linking-exception.txt`.
* `tools/` and `tests/`: GPL v2 or later.

Origin
======

The tree started from Chocolate Duke3D, by Fabien Sanglard (project initiator), Juan Manuel
Borges Caño (Linux integration) and darealshinji (Autoconf build system).
