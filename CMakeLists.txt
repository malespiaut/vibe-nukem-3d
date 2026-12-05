# SPDX-License-Identifier: GPL-2.0-or-later
cmake_minimum_required(VERSION 3.16)
project(duke3d C)

find_package(PkgConfig REQUIRED)
pkg_check_modules(SDL12 REQUIRED IMPORTED_TARGET sdl)

# -no-pie: CON code keeps pointers in 32-bit slots. -fpermissive: HEAD has 143 errors under
# GCC 14. M2 removes both flags.
add_compile_options(-std=gnu17 -O2 -w -fwrapv -fno-strict-aliasing
                    -fno-aggressive-loop-optimizations
                    -fcommon -fpermissive)
add_compile_definitions(PLATFORM_UNIX)
include_directories(Engine/src Game/src tools/tracespike/mixstub)

set(G actors animlib config console control cvar_defs cvars dummy_audiolib game gamedef global
    keyboard menues player rts scriplib sector sounds)
set(A fx_man dsl ll_man multivoc mv_mix mvreverb nodpmi pitch user usrhooks)
set(E cache display draw dummy_multi engine filesystem fixedPoint_math mmulti network tiles)
list(TRANSFORM G PREPEND Game/src/ OUTPUT_VARIABLE G_SRC)
list(TRANSFORM G_SRC APPEND .c)
list(TRANSFORM A PREPEND Game/src/audiolib/ OUTPUT_VARIABLE A_SRC)
list(TRANSFORM A_SRC APPEND .c)
list(TRANSFORM E PREPEND Engine/src/ OUTPUT_VARIABLE E_SRC)
list(TRANSFORM E_SRC APPEND .c)

# premap.c crashes a new game when optimised (Game/src/Makefile.am).
set_source_files_properties(Game/src/premap.c PROPERTIES COMPILE_OPTIONS -O0)

add_library(Game STATIC ${G_SRC} Game/src/premap.c)
add_library(audio STATIC ${A_SRC})
add_library(midi STATIC Game/src/midi/sdl_midi.c)
add_library(Engine STATIC ${E_SRC})
foreach(t Game audio midi Engine)
  target_link_libraries(${t} PRIVATE PkgConfig::SDL12)
endforeach()

# The tree relies on archive semantics to hide duplicate definitions (usrhooks.c vs sounds.c,
# dummy_multi.c vs mmulti.c), so the link order is the one of Makefile.am, Game twice.
file(WRITE ${CMAKE_BINARY_DIR}/main.c "")
add_executable(duke3d ${CMAKE_BINARY_DIR}/main.c)
target_link_options(duke3d PRIVATE -no-pie -Wl,-u,main)
target_link_libraries(duke3d PRIVATE Game audio midi Engine Game PkgConfig::SDL12 m)
