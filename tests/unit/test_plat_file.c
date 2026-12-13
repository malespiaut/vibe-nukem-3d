// SPDX-License-Identifier: GPL-2.0-or-later
// plat_file.c: each function against what it leaves on disk, in a directory made under the
// directory for temporary files (TEMP on Windows, TMPDIR elsewhere, /tmp without it). The
// directory is removed at the end, and also when an assertion fails, except on Windows where a
// file of the test is open at that assertion: the directory then stays with that file in it.
#define _POSIX_C_SOURCE 200809L // mkdtemp, rmdir

#include <fcntl.h>
#include <signal.h>
#include <string.h>
#include <unistd.h>

#include <plat_file.h>
#include <plat_types.h>

enum { PATH_BYTES = 4096, MAX_ENTRIES = 16 };

#ifdef _WIN32
// The mode stat gives a file made with 0640: Windows gives 0666.
enum { MADE_MODE = 0666 };
#else
enum { MADE_MODE = 0640 };
#endif

// The work directory, then the names made in it: a directory, a file, a stream.
static char top[PATH_BYTES];
static char dir_path[PATH_BYTES];
static char file_path[PATH_BYTES];
static char stream_path[PATH_BYTES];
static char missing_path[PATH_BYTES];
// Made and removed by test_binary and test_big_offset.
static char binary_path[PATH_BYTES];
static char big_path[PATH_BYTES];

// An offset that 32 bits do not hold.
static const i64 BIG_OFFSET = 4294967296;

// Removes what the test made. Run at the end and from SIGABRT, hence unlink and rmdir alone.
static void clean(void)
{
    unlink(file_path);
    unlink(stream_path);
    unlink(binary_path);
    unlink(big_path);
    rmdir(dir_path);
    rmdir(top);
}

// abort() ends the process once the handler returns.
static void on_abort(i32 signal_number)
{
    (void)signal_number;
    clean();
}

static void join(char *out, const char *name)
{
    i32 n = snprintf(out, PATH_BYTES, "%s/%s", top, name);
    assert(n > 0);
    assert(n < PATH_BYTES);
}

static void make_top(void)
{
#ifdef _WIN32
    const char *tmp = getenv("TEMP");
#else
    const char *tmp = getenv("TMPDIR");
#endif
    if (tmp == NULL) {
        tmp = "/tmp";
    }
    i32 n = snprintf(top, PATH_BYTES, "%s/plat_file.XXXXXX", tmp);
    assert(n > 0);
    assert(n < PATH_BYTES);
    assert(mkdtemp(top) != NULL);
    join(dir_path, "d");
    join(file_path, "a");
    join(stream_path, "s");
    join(missing_path, "missing");
    join(binary_path, "b");
    join(big_path, "big");
}

static void test_mkdir(void)
{
    struct stat st;

    assert(plat_mkdir(dir_path) == 0);
    assert(plat_stat(dir_path, &st) == 0);
    assert(S_ISDIR(st.st_mode));
    assert((st.st_mode & 07777) == 0777);
}

static void test_descriptor(void)
{
    struct stat st;
    char back[8] = {0};

    // Made with a mode, then opened with two arguments.
    i32 fd = plat_open(file_path, O_RDWR | O_CREAT | O_TRUNC, 0640);
    assert(fd >= 0);
    assert(plat_stat(file_path, &st) == 0);
    assert(S_ISREG(st.st_mode));
    assert((st.st_mode & 07777) == MADE_MODE);
    assert(plat_close(fd) == 0);
    assert(plat_close(fd) == -1);
    assert(plat_open(missing_path, O_RDONLY) == -1);
    fd = plat_open(file_path, O_RDWR);
    assert(fd >= 0);

    // Bytes written come back from the offset set; the end is the size.
    assert(plat_write(fd, "abcdef", 6) == 6);
    assert(plat_lseek(fd, 2, SEEK_SET) == 2);
    assert(plat_read(fd, back, 4) == 4);
    assert(memcmp(back, "cdef", 4) == 0);
    assert(plat_lseek(fd, 0, SEEK_END) == 6);
    assert(plat_fstat(fd, &st) == 0);
    assert(S_ISREG(st.st_mode));
    assert(st.st_size == 6);
    assert(plat_close(fd) == 0);
    assert(plat_close(fd) == -1);
    assert(plat_fstat(fd, &st) == -1);
}

static void write_stream(void)
{
    struct stat st;

    FILE *f = plat_fopen(stream_path, "w");
    assert(f != NULL);
    assert(plat_fwrite("xyz", 1, 3, f) == 3);
    assert(plat_fputs("line\n", f) >= 0);

    // Nothing on disk until the flush. The vfprintf of MinGW-w64 flushes the stream: after
    // plat_fprintf the size is asked elsewhere only.
    assert(plat_stat(stream_path, &st) == 0);
    assert(st.st_size == 0);
    assert(plat_fprintf(f, "%d\n", 42) == 3);
#ifndef _WIN32
    assert(plat_stat(stream_path, &st) == 0);
    assert(st.st_size == 0);
#endif
    assert(plat_fflush(f) == 0);
    assert(plat_stat(stream_path, &st) == 0);
    assert(st.st_size == 11);
    assert(plat_fclose(f) == 0);
}

static void test_stream(void)
{
    char line[16] = {0};

    write_stream();
    assert(plat_fopen(missing_path, "r") == NULL);
    FILE *f = plat_fopen(stream_path, "r");
    assert(f != NULL);
    assert(plat_fread(line, 1, 3, f) == 3);
    assert(memcmp(line, "xyz", 3) == 0);
    assert(plat_fgets(line, (i32)sizeof line, f) == line);
    assert(strcmp(line, "line\n") == 0);
    assert(plat_fseek(f, 8, SEEK_SET) == 0);
    assert(plat_fgets(line, (i32)sizeof line, f) == line);
    assert(strcmp(line, "42\n") == 0);
    assert(plat_fgets(line, (i32)sizeof line, f) == NULL);
    assert(plat_fclose(f) == 0);
}

// The C library of Windows reads and writes in text mode unless asked: LF written becomes CR LF,
// and a read ends at Ctrl-Z. Bytes go to and from the file as they are.
static void test_binary(void)
{
    static const char BYTES[8] = {'x', '\r', '\n', 'y', 0x1a, 'z', '\r', '\n'};
    struct stat st;
    char back[16] = {0};

    // Four bytes, two of them LF, by a stream opened "w".
    FILE *f = plat_fopen(binary_path, "w");
    assert(f != NULL);
    assert(plat_fwrite("a\nb\n", 1, 4, f) == 4);
    assert(plat_fclose(f) == 0);
    assert(plat_stat(binary_path, &st) == 0);
    assert(st.st_size == 4);

    // CR, LF and Ctrl-Z written, then read by a stream opened "r" and by a descriptor.
    f = plat_fopen(binary_path, "wb");
    assert(f != NULL);
    assert(plat_fwrite(BYTES, 1, sizeof BYTES, f) == sizeof BYTES);
    assert(plat_fclose(f) == 0);
    f = plat_fopen(binary_path, "r");
    assert(f != NULL);
    assert(plat_fread(back, 1, sizeof back, f) == sizeof BYTES);
    assert(memcmp(back, BYTES, sizeof BYTES) == 0);
    assert(plat_fclose(f) == 0);
    memset(back, 0, sizeof back);
    i32 fd = plat_open(binary_path, O_RDONLY);
    assert(fd >= 0);
    assert(plat_read(fd, back, sizeof back) == (size)sizeof BYTES);
    assert(memcmp(back, BYTES, sizeof BYTES) == 0);
    assert(plat_close(fd) == 0);
    assert(plat_unlink(binary_path) == 0);
}

// A byte written at an offset over 32 bits, by a descriptor and by a stream: a sparse file of
// 4 GiB. st_size is not read: the struct stat of MinGW-w64 holds a long.
static void test_big_offset(void)
{
    i32 fd = plat_open(big_path, O_RDWR | O_CREAT | O_TRUNC, 0666);
    assert(fd >= 0);
    assert(plat_lseek(fd, BIG_OFFSET, SEEK_SET) == BIG_OFFSET);
    assert(plat_write(fd, "\n", 1) == 1);
    assert(plat_lseek(fd, 0, SEEK_END) == BIG_OFFSET + 1);
    assert(plat_close(fd) == 0);
    assert(plat_unlink(big_path) == 0);

    FILE *f = plat_fopen(big_path, "wb");
    assert(f != NULL);
    assert(plat_fseek(f, BIG_OFFSET, SEEK_SET) == 0);
    assert(plat_fwrite("\n", 1, 1, f) == 1);
    assert(plat_fclose(f) == 0);
    fd = plat_open(big_path, O_RDONLY);
    assert(fd >= 0);
    assert(plat_lseek(fd, 0, SEEK_END) == BIG_OFFSET + 1);
    assert(plat_close(fd) == 0);
    assert(plat_unlink(big_path) == 0);
}

// The three names made, once each, and no other but . and ..
static void test_dir(void)
{
    i32 seen[3] = {0};
    const char *names[3] = {"d", "a", "s"};

    DIR *dir = plat_opendir(top);
    assert(dir != NULL);
    for (i32 i = 0; i < MAX_ENTRIES; i++) {
        const struct dirent *entry = plat_readdir(dir);
        if (entry == NULL) {
            break;
        }
        if (strcmp(entry->d_name, ".") == 0 || strcmp(entry->d_name, "..") == 0) {
            continue;
        }
        i32 k = 0;
        while (k < 3 && strcmp(entry->d_name, names[k]) != 0) {
            k++;
        }
        assert(k < 3);
        seen[k]++;
    }
    for (i32 k = 0; k < 3; k++) {
        assert(seen[k] == 1);
    }
    assert(plat_closedir(dir) == 0);
    assert(plat_opendir(missing_path) == NULL);
}

static void test_access(void)
{
    assert(plat_access(file_path, F_OK) == 0);
    assert(plat_access(missing_path, F_OK) == -1);
}

static void test_unlink(void)
{
    assert(plat_unlink(file_path) == 0);
    assert(plat_unlink(file_path) == -1);
    assert(plat_unlink(stream_path) == 0);
}

i32 main(void)
{
    umask(0);
    signal(SIGABRT, on_abort);
    make_top();
    test_mkdir();
    test_descriptor();
    test_stream();
    test_binary();
    test_big_offset();
    test_dir();
    test_access();
    test_unlink();
    clean();
    assert(plat_stat(top, &(struct stat){0}) == -1);
    return 0;
}
