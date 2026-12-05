#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Break one piece of code in a copy of the tree and see whether a command notices.

Copies the files git tracks (never gamefiles/) to a temporary directory, replaces the text OLD
in FILE by NEW there, runs COMMAND in the copy with PYTHONDONTWRITEBYTECODE=1, from the copy of
the current directory, then deletes the copy. The checkout itself is never written.

Exit 0 and print `killed` if COMMAND fails, 1 and print `survived` if it passes, 2 if OLD does
not occur exactly once in FILE or on any other error.

Usage: mutate.py FILE OLD NEW -- COMMAND...
       mutate.py --self-test
"""
import os
import shutil
import subprocess
import sys
import tempfile

USAGE = 'usage: mutate.py FILE OLD NEW -- COMMAND...\n       mutate.py --self-test'
NEVER_COPIED = 'gamefiles/'  # retail data, never leaves its directory (AGENTS.md, 2.1)


def fail(message):
    print('mutate.py: ' + message, file=sys.stderr)
    sys.exit(2)


def git_files(top):
    """The tracked paths of the checkout at top, as git lists them (work tree contents)."""
    out = subprocess.run(['git', 'ls-files', '-z'], cwd=top, capture_output=True, check=True)
    names = [n for n in os.fsdecode(out.stdout).split('\0') if n]
    return [n for n in names if not n.startswith(NEVER_COPIED)]


def copy_tracked(top, dest):
    for name in git_files(top):
        src = os.path.join(top, name)
        if not os.path.islink(src) and not os.path.isfile(src):
            continue  # deleted in the work tree, or a submodule
        os.makedirs(os.path.dirname(os.path.join(dest, name)), exist_ok=True)
        shutil.copy2(src, os.path.join(dest, name), follow_symlinks=False)


def replace_once(path, old, new):
    """Replace the single occurrence of old in path. Exit 2 unless there is exactly one."""
    try:
        with open(path, 'rb') as f:
            text = f.read()
    except OSError:
        fail('FILE is not a tracked file')
    at = text.find(old)
    if at < 0:
        fail('OLD does not occur in FILE')
    if text.find(old, at + 1) >= 0:
        fail('OLD occurs more than once in FILE')
    with open(path, 'wb') as f:
        f.write(text[:at] + new + text[at + len(old):])


def mutate(file, old, new, command):
    """Return 0 (killed) or 1 (survived)."""
    try:
        top = subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True,
                             check=True, text=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        fail('not inside a git checkout')
    here = os.path.relpath(os.getcwd(), top)
    target = os.path.relpath(os.path.abspath(file), top)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    with tempfile.TemporaryDirectory(prefix='mutate-') as copy:
        copy_tracked(top, copy)
        replace_once(os.path.join(copy, target), os.fsencode(old), os.fsencode(new))
        cwd = os.path.join(copy, here)
        os.makedirs(cwd, exist_ok=True)
        try:
            status = subprocess.run(command, cwd=cwd, env=env).returncode
        except OSError as e:
            fail('cannot run %s: %s' % (command[0], e))
    print('killed' if status != 0 else 'survived')
    return 0 if status != 0 else 1


SELF_TEST_LIB = 'VALUE = 1\nUNUSED = 2\nTWICE = 3\nTWICE = 3\n'
SELF_TEST_TEST = '''import os
import unittest

import lib


class T(unittest.TestCase):
    def test(self):
        self.assertEqual(lib.VALUE, 1)
        self.assertEqual(os.environ.get('PYTHONDONTWRITEBYTECODE'), '1')
        self.assertFalse(os.path.exists('gamefiles'))
        self.assertFalse(os.path.exists('untracked.py'))
'''


def run_case(repo, tmp, file, old, new, command):
    """Run this script on file from repo; return (exit status, last word printed)."""
    env = dict(os.environ, TMPDIR=tmp)
    env.pop('PYTHONDONTWRITEBYTECODE', None)
    r = subprocess.run([sys.executable, os.path.abspath(__file__), file, old, new, '--']
                       + command, cwd=repo, env=env, capture_output=True, text=True)
    words = r.stdout.split()
    return r.returncode, words[-1] if words else ''


def make_tree(root, name, files, forced):
    """Write files under root/name, a new git checkout with forced in its index."""
    repo = os.path.join(root, name)
    for path, text in files.items():
        os.makedirs(os.path.dirname(os.path.join(repo, path)), exist_ok=True)
        with open(os.path.join(repo, path), 'w') as f:
            f.write(text)
    git = ['git', '-c', 'init.defaultBranch=master']
    subprocess.run(git + ['init', '-q'], cwd=repo, check=True)
    subprocess.run(git + ['add', '-f'] + forced, cwd=repo, check=True)
    return repo


def unchanged(path):
    with open(path) as f:
        return f.read() == SELF_TEST_LIB


def self_test():
    """Build git trees with one test and check each outcome. Return the exit status."""
    errors = 0
    with tempfile.TemporaryDirectory(prefix='mutate-self-') as root:
        # gamefiles/ is forced into the index so that only the tool's own rule keeps it out
        repo = make_tree(root, 'repo', {'lib.py': SELF_TEST_LIB, 'test_lib.py': SELF_TEST_TEST,
                                        'gamefiles/DUKE3D.GRP': '', 'untracked.py': ''},
                         ['lib.py', 'test_lib.py', 'gamefiles'])
        other = make_tree(root, 'other', {'lib.py': SELF_TEST_LIB}, ['lib.py'])
        os.symlink(repo, os.path.join(root, 'link'))
        # copies go beside the trees, where a FILE path with .. would reach them
        tmp = root
        unit = [sys.executable, '-m', 'unittest', '-q', 'test_lib']
        false = [sys.executable, '-c', 'raise SystemExit(1)']
        cases = [
            ('lib.py', 'VALUE = 1', 'VALUE = 9', unit, 0, 'killed'),     # the test reads it
            ('lib.py', 'UNUSED = 2', 'UNUSED = 9', unit, 1, 'survived'),  # no test reads it
            ('lib.py', 'MISSING', 'X', unit, 2, ''),                      # occurs nowhere
            ('lib.py', 'TWICE = 3', 'X', unit, 2, ''),                    # occurs twice
            (os.path.join(root, 'link', 'lib.py'), 'VALUE = 1', 'VALUE = 9', unit, 0, 'killed'),
            (os.path.join(other, 'lib.py'), 'VALUE = 1', 'VALUE = 9', unit, 2, ''),
            ('lib.py', 'VALUE = 1', 'VALUE = 9', false, 2, ''),           # control run fails
        ]
        for file, old, new, command, want_status, want_word in cases:
            status, word = run_case(repo, tmp, file, old, new, command)
            left = [n for n in os.listdir(tmp) if n.startswith('mutate-')]
            ok = status == want_status and word == want_word and not left
            ok = ok and unchanged(os.path.join(repo, 'lib.py'))
            ok = ok and unchanged(os.path.join(other, 'lib.py'))
            print('%s %s %r -> %r: exit %d %r, copies left %r' % (
                'ok  ' if ok else 'FAIL', os.path.relpath(file, repo) if os.path.isabs(file)
                else file, old, new, status, word, left))
            errors += not ok
    print('self-test: %s' % ('passed' if errors == 0 else '%d failed' % errors))
    return 0 if errors == 0 else 1


def main(argv):
    if argv == ['--self-test']:
        return self_test()
    if len(argv) < 5 or argv[3] != '--':
        fail(USAGE)
    return mutate(argv[0], argv[1], argv[2], argv[4:])


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
