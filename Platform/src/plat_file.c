// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The file and directory functions of the C library for the code outside the platform layer
// (AGENTS.md section 11).
#define _POSIX_C_SOURCE 200809L // open, read, write, close, lseek, mkdir, unlink, opendir, access

#include <fcntl.h>
#include <stdarg.h>
#include <unistd.h>

#include <plat_file.h>
#include <plat_types.h>

i32 plat_open(const char *name, i32 flags, ...)
{
    if ((flags & O_CREAT) == 0) {
        return open(name, flags);
    }
    va_list args;
    va_start(args, flags);
    u32 mode = va_arg(args, u32);
    va_end(args);
    return open(name, flags, (mode_t)mode);
}

size plat_read(i32 fd, void *buffer, usize count)
{
    return read(fd, buffer, count);
}

size plat_write(i32 fd, const void *buffer, usize count)
{
    return write(fd, buffer, count);
}

i32 plat_close(i32 fd)
{
    return close(fd);
}

i64 plat_lseek(i32 fd, i64 offset, i32 whence)
{
    return lseek(fd, (off_t)offset, whence);
}

i32 plat_stat(const char *name, struct stat *out)
{
    return stat(name, out);
}

i32 plat_fstat(i32 fd, struct stat *out)
{
    return fstat(fd, out);
}

i32 plat_access(const char *name, i32 mode)
{
    return access(name, mode);
}

i32 plat_mkdir(const char *name)
{
    return mkdir(name, 0777);
}

i32 plat_unlink(const char *name)
{
    return unlink(name);
}

FILE *plat_fopen(const char *name, const char *mode)
{
    return fopen(name, mode);
}

i32 plat_fclose(FILE *file)
{
    return fclose(file);
}

usize plat_fread(void *buffer, usize item_size, usize count, FILE *file)
{
    return fread(buffer, item_size, count, file);
}

usize plat_fwrite(const void *buffer, usize item_size, usize count, FILE *file)
{
    return fwrite(buffer, item_size, count, file);
}

i32 plat_fseek(FILE *file, i64 offset, i32 whence)
{
    return fseek(file, offset, whence);
}

char *plat_fgets(char *line, i32 line_size, FILE *file)
{
    return fgets(line, line_size, file);
}

i32 plat_fputs(const char *text, FILE *file)
{
    return fputs(text, file);
}

i32 plat_fprintf(FILE *file, const char *format, ...)
{
    va_list args;
    va_start(args, format);
    i32 n = vfprintf(file, format, args);
    va_end(args);
    return n;
}

i32 plat_fflush(FILE *file)
{
    return fflush(file);
}

DIR *plat_opendir(const char *name)
{
    return opendir(name);
}

struct dirent *plat_readdir(DIR *dir)
{
    return readdir(dir);
}

i32 plat_closedir(DIR *dir)
{
    return closedir(dir);
}
