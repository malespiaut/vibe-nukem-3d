#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Reference traces of tests/corpus.txt from the DOS EXEs, at most four emulators at a time.
#   regen.sh [--only PREFIX]           write tests/traces/NAME.trace for each line
#   regen.sh --check [--only PREFIX]   compare new traces with the committed ones; write nothing
#                                      under tests/
# Exit 1 when a checked line is not identical or on a signal regen.py has noted (its docstring
# gives the limits); 2 on a usage or corpus error or a failed run; the status of mkboot.sh when
# the boot floppy cannot be made or fails its check.
# Needs $DN3D_GAMEFILES. Builds build/boot.img with mkboot.sh when it is missing.
exec python3 -B "$(dirname "$0")/regen.py" "$@"
