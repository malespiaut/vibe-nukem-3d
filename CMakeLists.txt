# SPDX-License-Identifier: GPL-2.0-or-later
cmake_minimum_required(VERSION 3.24)
project(duke3d C)

# SDL3, static, fetched before the tree's options so that they do not reach its files.
include(FetchContent)
set(SDL_STATIC ON CACHE BOOL "")
set(SDL_SHARED OFF CACHE BOOL "")
set(SDL_TEST_LIBRARY OFF CACHE BOOL "")
FetchContent_Declare(SDL3
    URL https://github.com/libsdl-org/SDL/releases/download/release-3.4.22/SDL3-3.4.22.tar.gz
    URL_HASH SHA256=60311d7eb782ba4db8dcf29c01c25e04071973a464a31dd96016dcdbe3ec9427
    DOWNLOAD_EXTRACT_TIMESTAMP TRUE)
FetchContent_MakeAvailable(SDL3)

# A cross build runs its programs under Wine, in a prefix of its own made here. Wine takes
# SDL_VIDEODRIVER and SDL_AUDIODRIVER out of the environment of a Windows program; the values
# of HKEY_CURRENT_USER\Environment in the prefix reach it.
if(CMAKE_CROSSCOMPILING)
    set(CMAKE_CROSSCOMPILING_EMULATOR env -u DISPLAY -u WAYLAND_DISPLAY
        WINEPREFIX=${CMAKE_BINARY_DIR}/wineprefix WINEDEBUG=-all wine)
    file(WRITE ${CMAKE_BINARY_DIR}/wine-env.reg "REGEDIT4\n\n[HKEY_CURRENT_USER\\Environment]\n"
         "\"SDL_VIDEODRIVER\"=\"dummy\"\n\"SDL_AUDIODRIVER\"=\"dummy\"\n")
    file(REMOVE_RECURSE ${CMAKE_BINARY_DIR}/wineprefix)
    execute_process(COMMAND ${CMAKE_CROSSCOMPILING_EMULATOR} regedit /S
                    ${CMAKE_BINARY_DIR}/wine-env.reg COMMAND_ERROR_IS_FATAL ANY)
endif()

# DN3D_COVERAGE: the tree's files, not SDL3's, compiled and linked with --coverage, at -O0 so
# that gcov counts every line (tools/check/covered.py).
option(DN3D_COVERAGE "Compile and link with --coverage, -O0 in place of -O2" OFF)
set(OPT -O2)
if(DN3D_COVERAGE)
    set(OPT -O0 --coverage)
    add_link_options(--coverage)
endif()

# -no-pie: the renderer and SE 21 keep pointers in 32-bit slots (M5-15, M3-22).
add_compile_options(-std=c17 -Wpedantic -D_DEFAULT_SOURCE ${OPT} -fwrapv -fno-strict-aliasing
                    $<$<C_COMPILER_ID:GNU>:-fno-aggressive-loop-optimizations>
                    -fcommon -no-pie)
add_compile_definitions(PLATFORM_UNIX)
include_directories(Engine/src Game/src Platform/src)

set(G actors animlib config console control cvar_defs cvars game gamedef global
    keyboard menues player rts scriplib sector sounds)
set(E cache display draw dummy_multi engine filesystem fixedPoint_math network tiles)
list(TRANSFORM G PREPEND Game/src/ OUTPUT_VARIABLE G_SRC)
list(TRANSFORM G_SRC APPEND .c)
list(TRANSFORM E PREPEND Engine/src/ OUTPUT_VARIABLE E_SRC)
list(TRANSFORM E_SRC APPEND .c)

# The build file the tree came with built premap.c at -O0: a new game crashes when it is optimised.
set_source_files_properties(Game/src/premap.c PROPERTIES COMPILE_OPTIONS -O0)

add_library(Game STATIC ${G_SRC} Game/src/premap.c)
add_library(Engine STATIC ${E_SRC})

# New C files (AGENTS.md section 6) replace the options above with their own. The headers of
# the original files they include are system headers, so that their warnings stay out, and
# define variables, hence -fcommon as above.
set(NEW_C_OPTIONS -std=c17 ${OPT} -Wall -Wextra -Wpedantic -Wconversion -Werror -fwrapv
    -fno-strict-aliasing -fcommon)
set(NEW_C_INCLUDES Engine/src Game/src)
add_library(trace STATIC Game/src/trace.c Game/src/script_dump.c Game/src/script_word.c)
set_target_properties(trace PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_include_directories(trace SYSTEM PRIVATE ${NEW_C_INCLUDES})
# The platform layer names nothing of the engine or the game.
add_library(plat STATIC Platform/src/plat_frame.c Platform/src/plat_rand.c
            Platform/src/plat_file.c Platform/src/plat_path.c
            Platform/src/plat_clock.c Platform/src/plat_input.c Platform/src/plat_video.c
            Platform/src/plat_sha1.c Platform/src/plat_script.c
            ${CMAKE_BINARY_DIR}/plat_version.c)
set_target_properties(plat PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
# plat_version.c, from git describe at each build (Platform/src/plat_version.cmake).
add_custom_target(plat_version_c BYPRODUCTS ${CMAKE_BINARY_DIR}/plat_version.c
    COMMAND ${CMAKE_COMMAND} -DSRC=${CMAKE_SOURCE_DIR} -DOUT=${CMAKE_BINARY_DIR}/plat_version.c
            -P ${CMAKE_SOURCE_DIR}/Platform/src/plat_version.cmake)
add_dependencies(plat plat_version_c)
# The platform layer's calls of SDL. plat names no SDL.
add_library(plat_sdl STATIC Platform/src/plat_host_sdl.c)
set_target_properties(plat_sdl PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_link_libraries(plat_sdl PUBLIC SDL3::SDL3-static)

# The version of the game data (Game/src/version.h). Not named version: under the build for
# Windows SDL3 links a system library of that name.
add_library(game_version STATIC Game/src/version.c)
set_target_properties(game_version PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_include_directories(game_version PRIVATE Game/src Platform/src)

# The calls the game makes into the audio library, each doing nothing. Platform/src is not
# SYSTEM, so that a warning in plat_types.h stops the build.
add_library(sound_off STATIC Game/src/sound_off.c)
set_target_properties(sound_off PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_include_directories(sound_off PRIVATE Platform/src)
target_include_directories(sound_off SYSTEM PRIVATE ${NEW_C_INCLUDES})

# Link line of tools/tracespike/build-port.sh, with trace added and sound_off in place of
# audio and midi. No symbol is defined twice.
# CMake wants a source for the executable; written once, so a rebuild does not relink.
if(NOT EXISTS ${CMAKE_BINARY_DIR}/main.c)
    file(WRITE ${CMAKE_BINARY_DIR}/main.c "")
endif()
add_executable(duke3d ${CMAKE_BINARY_DIR}/main.c)
target_link_options(duke3d PRIVATE -no-pie -Wl,-u,main)
# As -no-pie on Linux: the image stays where 32 bits hold its addresses. The default image base
# of Windows, 0x140000000, does not fit them.
if(WIN32)
    target_link_options(duke3d PRIVATE -Wl,--image-base=0x400000)
endif()
target_link_libraries(duke3d PRIVATE Game trace sound_off Engine Game game_version plat plat_sdl m)

enable_testing()
add_executable(test_trace tests/unit/test_trace.c)
set_target_properties(test_trace PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_include_directories(test_trace SYSTEM PRIVATE ${NEW_C_INCLUDES})
target_link_libraries(test_trace PRIVATE trace plat)
add_test(NAME test_trace COMMAND test_trace)
set_tests_properties(test_trace PROPERTIES LABELS unit)

add_executable(test_plat_frame tests/unit/test_plat_frame.c)
set_target_properties(test_plat_frame PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_link_libraries(test_plat_frame PRIVATE plat)
add_test(NAME plat_frame COMMAND test_plat_frame ${CMAKE_BINARY_DIR}/plat_frame.txt)
set_tests_properties(plat_frame PROPERTIES LABELS unit)
add_test(NAME plat_frame_held COMMAND test_plat_frame ${CMAKE_BINARY_DIR}/plat_frame_held.txt held)
add_test(NAME plat_frame_off COMMAND test_plat_frame ${CMAKE_BINARY_DIR}/plat_frame_off.txt off)
set_tests_properties(plat_frame_held plat_frame_off PROPERTIES LABELS unit)

# The generator of the DOS EXE's C library.
add_executable(test_plat_rand tests/unit/test_plat_rand.c)
set_target_properties(test_plat_rand PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_link_libraries(test_plat_rand PRIVATE plat)
add_test(NAME plat_rand COMMAND test_plat_rand)
set_tests_properties(plat_rand PROPERTIES LABELS unit)

# DN3D_INPUT: a file of records the test makes, then no variable.
add_executable(test_plat_script tests/unit/test_plat_script.c)
set_target_properties(test_plat_script PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_link_libraries(test_plat_script PRIVATE plat)
add_test(NAME plat_script COMMAND test_plat_script ${CMAKE_BINARY_DIR}/plat_script.bin)
add_test(NAME plat_script_none COMMAND test_plat_script none)
set_tests_properties(plat_script plat_script_none PROPERTIES LABELS unit)

add_executable(test_plat_file tests/unit/test_plat_file.c)
set_target_properties(test_plat_file PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_link_libraries(test_plat_file PRIVATE plat)
add_test(NAME plat_file COMMAND test_plat_file)
set_tests_properties(plat_file PROPERTIES LABELS unit)

add_executable(test_plat_path tests/unit/test_plat_path.c)
set_target_properties(test_plat_path PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_link_libraries(test_plat_path PRIVATE plat)
add_test(NAME plat_path COMMAND test_plat_path)
set_tests_properties(plat_path PROPERTIES LABELS unit)

# The test defines the two host functions itself: plat without plat_sdl.
add_executable(test_plat_clock tests/unit/test_plat_clock.c)
set_target_properties(test_plat_clock PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_link_libraries(test_plat_clock PRIVATE plat)
add_test(NAME plat_clock COMMAND test_plat_clock)
add_test(NAME plat_clock_untimed COMMAND test_plat_clock untimed)
set_tests_properties(plat_clock PROPERTIES LABELS unit ENVIRONMENT "DN3D_UNTIMED=0")
set_tests_properties(plat_clock_untimed PROPERTIES LABELS unit ENVIRONMENT "DN3D_UNTIMED=1")

# The test defines the host functions of plat_input.h itself: plat without plat_sdl.
add_executable(test_input tests/unit/test_input.c)
set_target_properties(test_input PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_include_directories(test_input SYSTEM PRIVATE ${NEW_C_INCLUDES})
target_link_libraries(test_input PRIVATE plat)
add_test(NAME input COMMAND test_input)
set_tests_properties(input PROPERTIES LABELS unit)

# plat_host_sdl.c against SDL3. SDL3's headers come with plat_sdl.
add_executable(test_input_sdl tests/unit/test_input_sdl.c)
set_target_properties(test_input_sdl PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_link_libraries(test_input_sdl PRIVATE plat plat_sdl)
add_test(NAME input_sdl COMMAND test_input_sdl)
add_test(NAME input_sdl_no_stick COMMAND test_input_sdl no_stick)
set_tests_properties(input_sdl PROPERTIES LABELS unit
                     ENVIRONMENT "BUILD_SDLJOYSTICK=plat test stick")
set_tests_properties(input_sdl_no_stick PROPERTIES LABELS unit
                     ENVIRONMENT "BUILD_SDLJOYSTICK=none")

# The test defines the host functions of plat_video.h itself: plat without plat_sdl.
add_executable(test_plat_video tests/unit/test_plat_video.c)
set_target_properties(test_plat_video PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_link_libraries(test_plat_video PRIVATE plat)
add_test(NAME plat_video COMMAND test_plat_video)
set_tests_properties(plat_video PROPERTIES LABELS unit)

# The video of plat_host_sdl.c under SDL3's dummy driver. SDL3's headers come with plat_sdl.
add_executable(test_plat_video_sdl tests/unit/test_plat_video_sdl.c)
set_target_properties(test_plat_video_sdl PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_link_libraries(test_plat_video_sdl PRIVATE plat plat_sdl)
add_test(NAME plat_video_sdl COMMAND test_plat_video_sdl ${CMAKE_BINARY_DIR}/plat_video_sdl.bmp)
set_tests_properties(plat_video_sdl PROPERTIES LABELS unit
                     ENVIRONMENT "SDL_VIDEODRIVER=dummy;SDL_AUDIODRIVER=dummy")

# plat_sha1.c and version.c. version_grps reads the GRPs of $DN3D_GAMEFILES and is skipped
# without it.
add_executable(test_version tests/unit/test_version.c)
set_target_properties(test_version PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_include_directories(test_version PRIVATE Game/src Platform/src)
target_link_libraries(test_version PRIVATE game_version plat)
add_test(NAME version COMMAND test_version version)
add_test(NAME version_messages COMMAND test_version messages)
add_test(NAME version_grps COMMAND test_version grps)
set(VERSIONS "The versions are 1\\.3d, 1\\.4 and 1\\.5\\.")
set_tests_properties(version_messages PROPERTIES PASS_REGULAR_EXPRESSION
    "Unknown game data: [^\n]*/abc\\.grp has SHA-1 a9993e364706816aba3e25717850c26c9cd0d89d\\.\n\
${VERSIONS} To play it as one of them, give /y and its name, as /y1\\.5\\.\n\
/y1\\.6 is not a game version\\. ${VERSIONS}\n\
/y is not a game version\\. ${VERSIONS}\n\
Game version 1\\.4, as /y says\\.\n\
Cannot read the game data file [^\n]*/abc\\.grp\\.\n\
Game version 1\\.3d, as /y says\\.\n\
messages ok\n")
set_tests_properties(version_grps PROPERTIES SKIP_RETURN_CODE 77)
set_tests_properties(version version_messages PROPERTIES LABELS unit)
set_tests_properties(version_grps PROPERTIES LABELS retail)

add_executable(test_sound_off tests/unit/test_sound_off.c)
set_target_properties(test_sound_off PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_include_directories(test_sound_off PRIVATE Platform/src)
target_include_directories(test_sound_off SYSTEM PRIVATE ${NEW_C_INCLUDES})
target_link_libraries(test_sound_off PRIVATE sound_off)
add_test(NAME sound_off COMMAND test_sound_off)
set_tests_properties(sound_off PROPERTIES LABELS unit)

# Plain char as the flags of this build directory leave it: unsigned when CMAKE_C_FLAGS has
# -funsigned-char, as in build-uchar, signed otherwise.
add_executable(test_char_sign tests/unit/test_char_sign.c)
set_target_properties(test_char_sign PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_include_directories(test_char_sign PRIVATE Platform/src)
if(CMAKE_C_FLAGS MATCHES "-funsigned-char")
    set(CHAR_SIGN unsigned)
else()
    set(CHAR_SIGN signed)
endif()
add_test(NAME char_sign COMMAND test_char_sign ${CHAR_SIGN})
set_tests_properties(char_sign PROPERTIES LABELS unit)

# ksqrt of Engine/src/engine.c against the pragma nsqrtasm over every input of 32 bits. The
# engine is linked without the game; the test defines the six names it takes from the game.
add_executable(test_nsqrt tests/unit/test_nsqrt.c)
set_target_properties(test_nsqrt PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_include_directories(test_nsqrt PRIVATE Platform/src)
target_link_libraries(test_nsqrt PRIVATE Engine plat plat_sdl m)
add_test(NAME nsqrt COMMAND test_nsqrt)
set_tests_properties(nsqrt PROPERTIES LABELS unit)

# Platform/src/plat_types.h. Not SYSTEM, so that a warning in the header stops the build.
# NDEBUG shows that assert ignores it.
add_executable(test_types tests/unit/test_types.c)
set_target_properties(test_types PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_compile_definitions(test_types PRIVATE NDEBUG)
target_include_directories(test_types PRIVATE Platform/src)
add_test(NAME types_sizes COMMAND test_types)
add_test(NAME types_assert COMMAND test_types assert)
set_tests_properties(types_assert PROPERTIES PASS_REGULAR_EXPRESSION
    "test_types\\.c:108: assertion failed: argc == 1\naborted")

# The compiler on test_types.c: each refusal, then each attribute. The regular expressions
# match the header's messages and the names of warning options, not the compiler's words.
set(TYPES_CC ${CMAKE_C_COMPILER} -std=c17 -I${CMAKE_SOURCE_DIR}/Platform/src)
set(TYPES_C ${CMAKE_SOURCE_DIR}/tests/unit/test_types.c)
add_test(NAME types_msvc COMMAND ${TYPES_CC} -fsyntax-only -D_MSC_VER=1900 ${TYPES_C})
add_test(NAME types_32bit COMMAND ${TYPES_CC} -fsyntax-only -D__SIZEOF_POINTER__=4 ${TYPES_C})
add_test(NAME types_big_endian
         COMMAND ${TYPES_CC} -fsyntax-only -D__BYTE_ORDER__=__ORDER_BIG_ENDIAN__ ${TYPES_C})
# No -Werror, which renames the option, and -c: GCC drops -Wunused-result under -fsyntax-only.
add_test(NAME types_must_use COMMAND ${TYPES_CC} -c -Wall -Wextra -DTYPES_TEST_DROP_RESULT
         ${TYPES_C} -o ${CMAKE_BINARY_DIR}/types_must_use.o)
add_test(NAME types_printf COMMAND ${TYPES_CC} -c -Wall -Wextra -DTYPES_TEST_BAD_FORMAT
         ${TYPES_C} -o ${CMAKE_BINARY_DIR}/types_printf.o)
set_tests_properties(types_msvc PROPERTIES PASS_REGULAR_EXPRESSION "plat_types\\.h refuses MSVC")
set_tests_properties(types_32bit PROPERTIES PASS_REGULAR_EXPRESSION
    "plat_types\\.h refuses a pointer size other than 8 bytes")
set_tests_properties(types_big_endian PROPERTIES PASS_REGULAR_EXPRESSION
    "plat_types\\.h refuses a big-endian target")
set_tests_properties(types_must_use PROPERTIES PASS_REGULAR_EXPRESSION "-Wunused-result")
set_tests_properties(types_printf PROPERTIES PASS_REGULAR_EXPRESSION "-Wformat")
set_tests_properties(types_sizes types_assert types_msvc types_32bit types_big_endian
                     types_must_use types_printf PROPERTIES LABELS unit)

# Game/src/script_word.c. Each script_word_* test passes when the line of the assertion that
# stops its call is printed.
add_executable(test_script_word tests/unit/test_script_word.c)
set_target_properties(test_script_word PROPERTIES COMPILE_OPTIONS "${NEW_C_OPTIONS}")
target_include_directories(test_script_word SYSTEM PRIVATE ${NEW_C_INCLUDES})
target_link_libraries(test_script_word PRIVATE trace)
add_test(NAME script_word COMMAND test_script_word)
foreach(CASE low high zero odd read_low read_high)
    add_test(NAME script_word_${CASE} COMMAND test_script_word ${CASE})
endforeach()
set(SCRIPT_WORD_C "script_word\\.c")
set_tests_properties(script_word_low script_word_zero PROPERTIES PASS_REGULAR_EXPRESSION
    "${SCRIPT_WORD_C}:33: assertion failed: word >= SCRIPT_BASE")
set_tests_properties(script_word_high PROPERTIES PASS_REGULAR_EXPRESSION
    "${SCRIPT_WORD_C}:34: assertion failed: word < SCRIPT_END")
set_tests_properties(script_word_odd PROPERTIES PASS_REGULAR_EXPRESSION
    "${SCRIPT_WORD_C}:35: assertion failed: word % 4 == 0")
set_tests_properties(script_word_read_low PROPERTIES PASS_REGULAR_EXPRESSION
    "${SCRIPT_WORD_C}:25: assertion failed: word >= SCRIPT_BASE")
set_tests_properties(script_word_read_high PROPERTIES PASS_REGULAR_EXPRESSION
    "${SCRIPT_WORD_C}:26: assertion failed: word <= SCRIPT_END - 4")

# The compiler on gamedef.c and game.c, with the definitions and include directories the build
# gives them: a cast between a pointer and an integer of another size is an error.
set(PTRCAST_CC ${CMAKE_C_COMPILER} -std=c17 -fsyntax-only -D_DEFAULT_SOURCE -DPLATFORM_UNIX
    -I${CMAKE_SOURCE_DIR}/Engine/src -I${CMAKE_SOURCE_DIR}/Game/src
    -I${CMAKE_SOURCE_DIR}/Platform/src
    -Werror=pointer-to-int-cast -Werror=int-to-pointer-cast)
add_test(NAME ptrcast_con COMMAND ${PTRCAST_CC} ${CMAKE_SOURCE_DIR}/Game/src/gamedef.c
         ${CMAKE_SOURCE_DIR}/Game/src/game.c)
set_tests_properties(script_word script_word_low script_word_high script_word_zero
                     script_word_odd script_word_read_low script_word_read_high ptrcast_con
                     PROPERTIES LABELS unit)

# The port without a GRP, with one beside it and with one in the working directory; in a cross
# build through its emulator.
add_test(NAME start
         COMMAND python3 ${CMAKE_SOURCE_DIR}/tests/unit/test_start.py ${CMAKE_SOURCE_DIR}
                 $<TARGET_FILE:duke3d> ${CMAKE_CROSSCOMPILING_EMULATOR})
set_tests_properties(start PROPERTIES LABELS unit)

# The tests below run on the host: a cross build leaves them out.
if(NOT CMAKE_CROSSCOMPILING)
# The gate rests on port.py and tracediff.py, and on regen.sh, whose tests these are.
add_test(NAME regen_test COMMAND sh tools/oracle/regen_test.sh
         WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
add_test(NAME trace_tools COMMAND python3 -m unittest discover -s tools/trace -p test_*.py
         WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
add_test(NAME oracle_tools COMMAND python3 -m unittest discover -s tools/oracle -p test_*.py
         WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
add_test(NAME frame_tools COMMAND python3 -m unittest discover -s tools/frame -p test_*.py
         WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
add_test(NAME shareware_tools COMMAND python3 -m unittest discover -s tools/shareware -p test_*.py
         WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
add_test(NAME frame_status COMMAND python3 tools/frame/status.py --check
         WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
set_tests_properties(frame_status PROPERTIES LABELS unit)
set_tests_properties(regen_test trace_tools oracle_tools frame_tools shareware_tools
                     PROPERTIES LABELS unit)

# The port of the host on a GRP no row of Game/src/version.c names.
add_test(NAME version_port
         COMMAND python3 ${CMAKE_SOURCE_DIR}/tests/unit/test_version_port.py $<TARGET_FILE:duke3d>)
set_tests_properties(version_port PROPERTIES LABELS unit)
endif()

# The program the trace tests start. A cross build starts it through its emulator: port.py takes
# one path, so a script of the build directory holds the command.
if(CMAKE_CROSSCOMPILING)
    list(JOIN CMAKE_CROSSCOMPILING_EMULATOR " " EMULATOR_COMMAND)
    file(GENERATE OUTPUT ${CMAKE_BINARY_DIR}/duke3d-wine
         CONTENT "#!/bin/sh\nexec ${EMULATOR_COMMAND} $<TARGET_FILE:duke3d> \"$@\"\n"
         FILE_PERMISSIONS OWNER_READ OWNER_WRITE OWNER_EXECUTE)
    set(DUKE3D_EXE ${CMAKE_BINARY_DIR}/duke3d-wine)
else()
    set(DUKE3D_EXE $<TARGET_FILE:duke3d>)
endif()

# One trace test per 1.5 line of the corpus that is no replay (no @ in its name) and no own line
# (no own/ at its start), playing the duke3d of this build directory.
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS tests/corpus.txt)
file(STRINGS tests/corpus.txt CORPUS REGEX "^[^#@ ]+ 1\\.5 ")
foreach(LINE IN LISTS CORPUS)
    string(REGEX MATCH "^[^ ]+" NAME "${LINE}")
    if(NAME MATCHES "^own/")
        continue()
    endif()
    add_test(NAME trace_${NAME}
             COMMAND python3 tools/trace/port.py ${NAME} --exe ${DUKE3D_EXE}
             WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
    set_tests_properties(trace_${NAME} PROPERTIES LABELS retail)
    # The port's frames of tests/frames.txt against the lines of the EXE, tests/frames/NAME.txt,
    # as tests/frame-status.txt says. Only a line with a file in tests/frames/ gets the test.
    if(EXISTS ${CMAKE_SOURCE_DIR}/tests/frames/${NAME}.txt)
        add_test(NAME exeframe_${NAME}
                 COMMAND python3 tools/frame/status.py ${NAME} --exe ${DUKE3D_EXE}
                 WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
        set_tests_properties(exeframe_${NAME} PROPERTIES LABELS exeframe)
    endif()
    # The port's frames against its own, tests/selfframes/NAME.txt.
    add_test(NAME frames_${NAME}
             COMMAND python3 tools/frame/selfframes.py ${NAME} --exe ${DUKE3D_EXE}
             WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
    set_tests_properties(frames_${NAME} PROPERTIES LABELS selfframes)
endforeach()

# The tables of the CON compiler of the duke3d of this build directory against
# tests/script/1.5.txt, and the same with ` 99` after the last line of GAME.CON.
add_test(NAME script_1.5 COMMAND python3 tools/trace/script.py 1.5 --exe ${DUKE3D_EXE}
         WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
add_test(NAME script_1.5_tail
         COMMAND python3 tools/trace/script.py 1.5 --tail --exe ${DUKE3D_EXE}
         WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
set_tests_properties(script_1.5 script_1.5_tail PROPERTIES LABELS retail)

# One test per 1.5 replay of the corpus (an @ in its name): status.py plays it with the duke3d
# of this build directory and fails unless tests/corpus-status.txt has the line it gives.
file(STRINGS tests/corpus.txt REPLAYS REGEX "^[^# ]*@[^# ]* 1\\.5 ")
foreach(LINE IN LISTS REPLAYS)
    string(REGEX MATCH "^[^ ]+" NAME "${LINE}")
    add_test(NAME trace_${NAME}
             COMMAND python3 tools/trace/status.py ${NAME} --exe ${DUKE3D_EXE}
             WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
    set_tests_properties(trace_${NAME} PROPERTIES LABELS replay)
endforeach()

# A script the port records whole whatever a frame costs: one of its frames samples the clock
# more often than the queue of moves holds (M5-22).
add_test(NAME record_whole_scuba
         COMMAND python3 tools/trace/record.py tests/demos/scuba.txt --same --exe ${DUKE3D_EXE}
         WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
set_tests_properties(record_whole_scuba PROPERTIES LABELS retail)

# One test per 1.5 own line of the corpus (own/ at the start of its name, a demo made from
# tests/demos/): status.py plays it as it plays a replay.
file(STRINGS tests/corpus.txt OWN REGEX "^own/[^# ]* 1\\.5 ")
foreach(LINE IN LISTS OWN)
    string(REGEX MATCH "^[^ ]+" NAME "${LINE}")
    add_test(NAME trace_${NAME}
             COMMAND python3 tools/trace/status.py ${NAME} --exe ${DUKE3D_EXE}
             WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
    set_tests_properties(trace_${NAME} PROPERTIES LABELS own)
    # The file the port records from the script is the file mkdemo.py makes of it.
    string(REGEX REPLACE "^own/" "" SCRIPT "${NAME}")
    add_test(NAME record_bytes_${NAME}
             COMMAND python3 tools/trace/record.py tests/demos/${SCRIPT}.txt --same
                     --exe ${DUKE3D_EXE}
             WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
    set_tests_properties(record_bytes_${NAME} PROPERTIES LABELS own)
    # Its frames against the EXE's, as for a 1.5 line above, when tests/frames/ has its file.
    if(EXISTS ${CMAKE_SOURCE_DIR}/tests/frames/${NAME}.txt)
        add_test(NAME exeframe_${NAME}
                 COMMAND python3 tools/frame/status.py ${NAME} --exe ${DUKE3D_EXE}
                 WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
        set_tests_properties(exeframe_${NAME} PROPERTIES LABELS exeframe)
    endif()
endforeach()

# The name the port records: none without PlayerName, and every character of a long one.
foreach(NAME none long)
    add_test(NAME record_name_${NAME}
             COMMAND python3 tools/trace/record.py tests/names/${NAME}.txt --same
                     --exe ${DUKE3D_EXE}
             WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
    set_tests_properties(record_name_${NAME} PROPERTIES LABELS own)
endforeach()
add_test(NAME record_name_spill COMMAND python3 tools/trace/name_spill.py --exe ${DUKE3D_EXE}
         WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
set_tests_properties(record_name_spill PROPERTIES LABELS own)

if(NOT CMAKE_CROSSCOMPILING)
# The port plays a demo of version 117 and no other.
add_test(NAME demo_version
         COMMAND python3 tests/unit/test_demo_version.py $<TARGET_FILE:duke3d>
         WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
set_tests_properties(demo_version PROPERTIES LABELS own)
# That test, stopped by a signal, leaves no port and no directory: a stand-in, no game file.
add_test(NAME demo_version_signal COMMAND python3 tests/unit/test_demo_version_signal.py
         WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
set_tests_properties(demo_version_signal PROPERTIES LABELS unit)
endif()
