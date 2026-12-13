// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// File names written for DOS, whose file system ignores case, on a file system that does not.
#define _POSIX_C_SOURCE 200809L // access, opendir, strcasecmp

#include <dirent.h>
#include <string.h>
#include <strings.h>
#include <unistd.h>

#include <plat_path.h>
#include <plat_types.h>

// The entries read in one directory at most: the bound of the loop of find_entry.
enum { MAX_ENTRIES = 1 << 20 };

// Writes over component the first entry of the directory dir_name equal to it under
// strcasecmp, among the first MAX_ENTRIES. Returns 0 when the directory cannot be opened or
// none of those entries is such.
static b32 find_entry(const char *dir_name, char *component)
{
    assert(dir_name[0] != '\0');

    DIR *dir = opendir(dir_name);
    if (dir == NULL) {
        return 0;
    }

    b32 found = 0;
    for (i32 i = 0; i < MAX_ENTRIES; i++) {
        const struct dirent *entry = readdir(dir);
        if (entry == NULL) {
            break;
        }
        if (strcasecmp(entry->d_name, component) != 0) {
            continue;
        }

        // Equal under strcasecmp, so of the same length.
        assert(strlen(entry->d_name) == strlen(component));
        strcpy(component, entry->d_name);
        found = 1;
        break;
    }
    closedir(dir);
    return found;
}

// Looks up the component of name from start to end, end excluded, in the directory the name
// before it gives: `./` for the first component, `/` for the first after a leading separator.
static b32 fix_component(char *name, usize start, usize end)
{
    assert(start <= end);
    assert(name[end] == '/' || name[end] == '\0');

    // The component ends the string while it is looked up.
    char held = name[end];
    name[end] = '\0';

    b32 found = 0;
    if (start == 0) {
        found = find_entry("./", name);
    } else if (start == 1) {
        found = find_entry("/", name + 1);
    } else {
        // The separator before the component ends the directory's name.
        name[start - 1] = '\0';
        found = find_entry(name, name + start);
        name[start - 1] = '/';
    }

    name[end] = held;
    return found;
}

void plat_path_fix(char *name)
{
    if (name == NULL) {
        return;
    }
    if (name[0] == '\0') {
        return;
    }
    if (access(name, F_OK) == 0) {
        return;
    }

    // Each component, from the left; i reaches the terminating zero.
    usize length = strlen(name);
    usize start = 0;
    for (usize i = 0; i <= length; i++) {
        if (name[i] == '\\') {
            name[i] = '/';
        }
        if (name[i] != '/' && name[i] != '\0') {
            continue;
        }
        if (name[i] == '/' && name[i + 1] == '\0') {
            return;
        }

        // A leading separator: the first component is looked up in `/`.
        if (i == 0) {
            start = 1;
            continue;
        }
        assert(start <= i);
        if (!fix_component(name, start, i)) {
            return;
        }
        start = i + 1;
    }
    assert(start == length + 1);
}
