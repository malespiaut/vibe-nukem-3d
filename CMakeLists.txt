# SPDX-License-Identifier: GPL-2.0-or-later
cmake_minimum_required(VERSION 3.16)
project(duke3d C)

find_package(PkgConfig REQUIRED)
pkg_check_modules(SDL12 REQUIRED sdl)

# -no-pie: CON code keeps pointers in 32-bit slots. -fpermissive: HEAD has 143 errors under
# GCC 14. M3-09 removes -no-pie, M2-02 removes -fpermissive.
add_compile_options(-std=gnu17 -O2 -w -fwrapv -fno-strict-aliasing
                    -fno-aggressive-loop-optimizations
                    -fcommon -no-pie -fpermissive)
add_compile_definitions(PLATFORM_UNIX)
add_compile_options(${SDL12_CFLAGS_OTHER})
include_directories(Engine/src Game/src tools/tracespike/mixstub ${SDL12_INCLUDE_DIRS})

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

# Game/src/Makefile.am builds premap.c at -O0: a new game crashes when it is optimised.
set_source_files_properties(Game/src/premap.c PROPERTIES COMPILE_OPTIONS -O0)

add_library(Game STATIC ${G_SRC} Game/src/premap.c)
add_library(audio STATIC ${A_SRC})
add_library(midi STATIC Game/src/midi/sdl_midi.c)
add_library(Engine STATIC ${E_SRC})

# New C files (AGENTS.md section 6) replace the options above with their own. The headers of
# the original files they include are system headers, so that their warnings stay out, and
# define variables, hence -fcommon as above.
set(NEW_C_OPTIONS -std=c17 -O2 -Wall -Wextra -Wpedantic -Wconversion -Werror -fwrapv
    -fno-strict-aliasing -fcommon ${SDL12_CFLAGS_OTHER})
set(NEW_C_INCLUDES Engine/src Game/src tools/tracespike/mixstub ${SDL12_INCLUDE_DIRS})
add_library(trace STATIC Game/src/trace.c)
set_target_properties(trace PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_include_directories(trace SYSTEM PRIVATE ${NEW_C_INCLUDES})

# Archives keep the link from failing on symbols defined twice (usrhooks.c and sounds.c,
# dummy_multi.c and mmulti.c). Link line of tools/tracespike/build-port.sh.
# CMake wants a source for the executable; written once, so a rebuild does not relink.
if(NOT EXISTS ${CMAKE_BINARY_DIR}/main.c)
    file(WRITE ${CMAKE_BINARY_DIR}/main.c "")
endif()
add_executable(duke3d ${CMAKE_BINARY_DIR}/main.c)
target_link_options(duke3d PRIVATE -no-pie -Wl,-u,main)
target_link_libraries(duke3d PRIVATE Game trace audio midi Engine Game ${SDL12_LINK_LIBRARIES} m)

enable_testing()
add_executable(test_trace tests/unit/test_trace.c)
set_target_properties(test_trace PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_include_directories(test_trace SYSTEM PRIVATE ${NEW_C_INCLUDES})
target_link_libraries(test_trace PRIVATE trace)
add_test(NAME test_trace COMMAND test_trace)
set_tests_properties(test_trace PROPERTIES LABELS unit)

# The gate rests on port.py and tracediff.py, and on regen.sh, whose tests these are.
add_test(NAME regen_test COMMAND sh tools/oracle/regen_test.sh
         WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
add_test(NAME trace_tools COMMAND python3 -m unittest discover -s tools/trace -p test_*.py
         WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
set_tests_properties(regen_test trace_tools PROPERTIES LABELS unit)

# One trace test per 1.5 line of the corpus that is no replay (no @ in its name), playing the
# duke3d of this build directory.
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS tests/corpus.txt)
file(STRINGS tests/corpus.txt CORPUS REGEX "^[^#@ ]+ 1\\.5 ")
foreach(LINE IN LISTS CORPUS)
    string(REGEX MATCH "^[^ ]+" NAME "${LINE}")
    add_test(NAME trace_${NAME}
             COMMAND python3 tools/trace/port.py ${NAME} --exe $<TARGET_FILE:duke3d>
             WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
    set_tests_properties(trace_${NAME} PROPERTIES LABELS retail)
endforeach()
