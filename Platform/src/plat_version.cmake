# SPDX-License-Identifier: GPL-2.0-or-later
# cmake -DSRC=DIR -DOUT=FILE -P plat_version.cmake: writes FILE, the C file that defines
# plat_version (plat_version.h), from `git describe --tags --always --dirty` run in DIR, or
# "unknown" when that fails. FILE is written only when its text changes: the same version
# rebuilds nothing.
execute_process(COMMAND git describe --tags --always --dirty WORKING_DIRECTORY ${SRC}
                OUTPUT_VARIABLE version OUTPUT_STRIP_TRAILING_WHITESPACE
                RESULT_VARIABLE status ERROR_QUIET)
if(NOT status EQUAL 0 OR version STREQUAL "")
    set(version unknown)
endif()
string(CONCAT text "// Written by Platform/src/plat_version.cmake.\n#include <plat_version.h>\n\n"
         "const char plat_version[] = \"${version}\";\n")
set(old "")
if(EXISTS ${OUT})
    file(READ ${OUT} old)
endif()
if(NOT old STREQUAL text)
    file(WRITE ${OUT} "${text}")
endif()
