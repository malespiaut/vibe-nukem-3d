// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The file and directory functions of the C library. Without _WIN32 each calls the function of its
// name with the arguments it got and returns its result; plat_mkdir adds a mode and plat_fprintf
// calls vfprintf. plat_file.c has the Windows arms.
#ifndef PLAT_FILE_H
#define PLAT_FILE_H

#include <dirent.h>
#include <sys/stat.h>

#include <plat_types.h>

// Reads a third argument, the mode, only when flags has O_CREAT.
i32 plat_open(const char *name, i32 flags, ...);
size plat_read(i32 fd, void *buffer, usize count);
size plat_write(i32 fd, const void *buffer, usize count);
i32 plat_close(i32 fd);
i64 plat_lseek(i32 fd, i64 offset, i32 whence);
i32 plat_stat(const char *name, struct stat *out);
i32 plat_fstat(i32 fd, struct stat *out);
i32 plat_access(const char *name, i32 mode);
// mkdir with the mode 0777; with no mode under _WIN32.
i32 plat_mkdir(const char *name);
i32 plat_unlink(const char *name);

FILE *plat_fopen(const char *name, const char *mode);
i32 plat_fclose(FILE *file);
usize plat_fread(void *buffer, usize item_size, usize count, FILE *file);
usize plat_fwrite(const void *buffer, usize item_size, usize count, FILE *file);
i32 plat_fseek(FILE *file, i64 offset, i32 whence);
char *plat_fgets(char *line, i32 line_size, FILE *file);
i32 plat_fputs(const char *text, FILE *file);
i32 plat_fprintf(FILE *file, const char *format, ...) ATTR_PRINTF(2, 3);
i32 plat_fflush(FILE *file);

DIR *plat_opendir(const char *name);
struct dirent *plat_readdir(DIR *dir);
i32 plat_closedir(DIR *dir);

#endif
