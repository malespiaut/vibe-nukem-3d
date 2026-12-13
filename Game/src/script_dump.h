// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The script dump of docs/trace-format.md, section "Script dump", written by the port.
#ifndef SCRIPT_DUMP_H
#define SCRIPT_DUMP_H

// Called at the top of domovethings(). At its first call, with DN3D_SCRIPT=FILE in the
// environment, writes the tables the CON compiler filled to FILE, in the 1.5 EXE's layout, with
// script addresses on SCRIPT_BASE (script_word.h). Does nothing at a later call or without
// DN3D_SCRIPT. Exits the game when FILE cannot be opened or written.
void script_dump(void);

#endif
