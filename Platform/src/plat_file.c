// SPDX-License-Identifier: GPL-2.0-or-later WITH AdditionRef-Build-linking-exception
// The file and directory functions of the C library for the code outside the platform layer
// (AGENTS.md section 11).
#define _POSIX_C_SOURCE 200809L // open, read, write, close, lseek, mkdir, unlink, opendir, access

#include <fcntl.h>
#include <limits.h>
#include <stdarg.h>
#include <string.h>
#include <unistd.h>

#include <plat_file.h>
#include <plat_types.h>

// The C library of Windows reads and writes in text mode unless asked: LF written becomes CR LF,
// and a read ends at Ctrl-Z. Its read and write take a count of 32 bits.
#ifdef _WIN32
#define HOST_BINARY _O_BINARY
#define HOST_COUNT(count) ((unsigned)((count) > INT_MAX ? INT_MAX : (count)))
#else
#define HOST_BINARY 0
#define HOST_COUNT(count) (count)
#endif

i32 plat_open(const char *name, i32 flags, ...)
{
    if ((flags & O_CREAT) == 0) {
        return open(name, flags | HOST_BINARY);
    }
    va_list args;
    va_start(args, flags);
    u32 mode = va_arg(args, u32);
    va_end(args);
    return open(name, flags | HOST_BINARY, (mode_t)mode);
}

size plat_read(i32 fd, void *buffer, usize count)
{
    return read(fd, buffer, HOST_COUNT(count));
}

size plat_write(i32 fd, const void *buffer, usize count)
{
    return write(fd, buffer, HOST_COUNT(count));
}

i32 plat_close(i32 fd)
{
    return close(fd);
}

i64 plat_lseek(i32 fd, i64 offset, i32 whence)
{
#ifdef _WIN32
    return _lseeki64(fd, offset, whence);
#else
    return lseek(fd, (off_t)offset, whence);
#endif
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
#ifdef _WIN32
    return mkdir(name);
#else
    return mkdir(name, 0777);
#endif
}

i32 plat_unlink(const char *name)
{
    return unlink(name);
}

FILE *plat_fopen(const char *name, const char *mode)
{
#ifdef _WIN32
    // A b after the mode when it has none, for the binary mode of HOST_BINARY.
    char host_mode[8] = {0};
    usize n = strlen(mode);
    assert(n < 7);
    memcpy(host_mode, mode, n);
    if (strchr(mode, 'b') == NULL) {
        host_mode[n] = 'b';
    }
    return fopen(name, host_mode);
#else
    return fopen(name, mode);
#endif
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
#ifdef _WIN32
    return _fseeki64(file, offset, whence);
#else
    return fseek(file, offset, whence);
#endif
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
