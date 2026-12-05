#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Break one piece of code in a copy of the tree and see whether a command notices.

Copies the files git tracks (never gamefiles/) to a temporary directory and runs COMMAND there
with PYTHONDONTWRITEBYTECODE=1, in the copy of the directory the tool was started in: once on
the unchanged copy as a control, then after replacing the text OLD in FILE by NEW. Then deletes
the copy. The tool writes only in the copy:
- FILE, with its symbolic links resolved, must be a tracked file below the top directory of the
  checkout the tool runs in, resolved the same way.
- The directory the tool is started in, resolved, must be that top directory or below it. It is
  not when git reports a work tree elsewhere, as in a submodule's git directory.
- The file changed and the directory COMMAND runs in are checked to be the copy or below it,
  once resolved, just before they are used.
The git commands and COMMAND run without the variables `git rev-parse --local-env-vars` lists,
such as GIT_DIR, which git can export to hooks and to `rebase -x`.

Exit 0 and print `killed` if COMMAND fails on the changed copy, 1 and print `survived` if it
passes. Exit 2 with a message if OLD is empty, if NEW is equal to OLD, if OLD does not occur
exactly once in FILE, if COMMAND fails on the unchanged copy, and on every other error.

Usage: mutate.py FILE OLD NEW -- COMMAND...
       mutate.py --self-test
"""
import functools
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


@functools.cache
def git_variables():
    """What `git rev-parse --local-env-vars` lists: GIT_DIR, GIT_INDEX_FILE and others."""
    # PATH alone: the inherited variables are what this call is to find out
    env = {'PATH': os.environ.get('PATH', os.defpath)}
    out = subprocess.run(['git', 'rev-parse', '--local-env-vars'], capture_output=True,
                         check=True, text=True, env=env)
    return out.stdout.split()


def clean_env(**extra):
    """os.environ without git_variables(), plus extra: the environment of every child process
    but the one git_variables() starts. An exported GIT_DIR would otherwise make git work on the
    repository it names."""
    env = {k: v for k, v in os.environ.items() if k not in git_variables()}
    env.update(extra)
    return env


def git_files(top):
    """The tracked paths of the checkout at top, as git lists them (work tree contents)."""
    out = subprocess.run(['git', 'ls-files', '-z'], cwd=top, capture_output=True, check=True,
                         env=clean_env())
    names = [n for n in os.fsdecode(out.stdout).split('\0') if n]
    return [n for n in names if not n.startswith(NEVER_COPIED)]


def copy_tracked(top, dest):
    for name in git_files(top):
        src = os.path.join(top, name)
        if not os.path.islink(src) and not os.path.isfile(src):
            continue  # neither file nor link: a submodule, a file deleted from the work tree
        os.makedirs(os.path.dirname(os.path.join(dest, name)), exist_ok=True)
        shutil.copy2(src, os.path.join(dest, name), follow_symlinks=False)


def inside(path, root):
    """Whether path, its symbolic links resolved, is root or below it. root is resolved."""
    return os.path.commonpath([os.path.realpath(path), root]) == root


def in_copy(path, copy):
    """path, after checking that it is the copy or below it. Exit 2 otherwise."""
    if not inside(path, os.path.realpath(copy)):
        fail('%s is outside the copy %s' % (os.path.realpath(path), copy))
    return path


def replace_once(path, old, new):
    """Replace the single occurrence of old in path. Exit 2 unless there is exactly one."""
    with open(path, 'rb') as f:
        text = f.read()
    at = text.find(old)
    if at < 0:
        fail('OLD does not occur in FILE')
    if text.find(old, at + 1) >= 0:
        fail('OLD occurs more than once in FILE')
    with open(path, 'wb') as f:
        f.write(text[:at] + new + text[at + len(old):])


def tracked_target(top, file):
    """FILE as a path relative to top. Exit 2 unless it is a tracked file below top."""
    real = os.path.realpath(file)
    if real == top or not inside(real, top):
        fail('FILE is not below the top directory of this checkout: ' + real)
    target = os.path.relpath(real, top)
    if target.replace(os.sep, '/') not in git_files(top):
        fail('FILE is not a tracked file: ' + target)
    return target


def run(command, cwd, env, copy):
    """The exit status of command, run in cwd. Exit 2 unless cwd is in the copy."""
    in_copy(cwd, copy)
    try:
        return subprocess.run(command, cwd=cwd, env=env).returncode
    except OSError as e:
        fail('cannot run %s: %s' % (command[0], e))


def mutate(file, old, new, command):
    """Return 0 (killed) or 1 (survived)."""
    if old == '':
        fail('OLD is empty')
    if new == old:
        fail('NEW is equal to OLD')
    try:
        top = subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True,
                             check=True, text=True, env=clean_env()).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        fail('not inside a git checkout')
    top = os.path.realpath(top)
    start = os.path.realpath(os.getcwd())
    if not inside(start, top):
        fail('started in %s, which is not in the work tree %s' % (start, top))
    here = os.path.relpath(start, top)
    target = tracked_target(top, file)
    env = clean_env(PYTHONDONTWRITEBYTECODE='1')
    with tempfile.TemporaryDirectory(prefix='mutate-') as copy:
        copy_tracked(top, copy)
        cwd = in_copy(os.path.join(copy, here), copy)
        os.makedirs(cwd, exist_ok=True)
        if run(command, cwd, env, copy) != 0:
            fail('COMMAND fails on the unchanged copy; does it need a file git does not track?')
        path = in_copy(os.path.join(copy, target), copy)
        replace_once(path, os.fsencode(old), os.fsencode(new))
        status = run(command, cwd, env, copy)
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
        self.assertNotIn('GIT_DIR', os.environ)
'''


def run_case(cwd, tmp, file, old, new, command, extra):
    """Run this script on file from cwd, extra added to its environment; return (exit status,
    last word printed, what it printed on stderr)."""
    env = clean_env(**dict({'TMPDIR': tmp}, **extra))
    env.pop('PYTHONDONTWRITEBYTECODE', None)
    r = subprocess.run([sys.executable, os.path.abspath(__file__), file, old, new, '--']
                       + command, cwd=cwd, env=env, capture_output=True, text=True)
    words = r.stdout.split()
    return r.returncode, words[-1] if words else '', r.stderr


def make_tree(root, name, files, forced, init=()):
    """Write files under root/name, a new git checkout with forced in its index, made by git
    init with the arguments init."""
    repo = os.path.join(root, name)
    for path, text in files.items():
        os.makedirs(os.path.dirname(os.path.join(repo, path)), exist_ok=True)
        with open(os.path.join(repo, path), 'w') as f:
            f.write(text)
    git = ['git', '-c', 'init.defaultBranch=master']
    subprocess.run(git + ['init', '-q'] + list(init), cwd=repo, check=True, env=clean_env())
    subprocess.run(git + ['add', '-f'] + forced, cwd=repo, check=True, env=clean_env())
    return repo


def git_state(repo):
    """What git status and git ls-files print in repo."""
    return [subprocess.run(['git'] + args, cwd=repo, capture_output=True, env=clean_env()).stdout
            for args in (['status', '--short'], ['ls-files'])]


def unchanged(path):
    with open(path) as f:
        return f.read() == SELF_TEST_LIB


def self_test():
    """Build git trees with one test and check each outcome. Return the exit status."""
    errors = 0
    with tempfile.TemporaryDirectory(prefix='mutate-self-') as root:
        # gamefiles/ is forced into the index so that only the tool's own rule keeps it out
        repo = make_tree(root, 'repo', {'lib.py': SELF_TEST_LIB, 'test_lib.py': SELF_TEST_TEST,
                                        'empty.py': '', 'gamefiles/DUKE3D.GRP': '',
                                        'untracked.py': ''},
                         ['lib.py', 'test_lib.py', 'empty.py', 'gamefiles'])
        other = make_tree(root, 'other', {'lib.py': SELF_TEST_LIB}, ['lib.py'])
        os.symlink(repo, os.path.join(root, 'link'))
        # the repository that GIT_DIR and GIT_INDEX_FILE name must be left as it was
        victim = make_tree(root, 'victim', {'keep.txt': ''}, ['keep.txt'])
        before = git_state(victim)
        named = {'GIT_DIR': os.path.join(victim, '.git'),
                 'GIT_INDEX_FILE': os.path.join(victim, '.git', 'index')}
        # a git directory whose core.worktree names its work tree, as a submodule's does
        sepgit = os.path.join(root, 'sepgit')
        sepwt = make_tree(root, 'sepwt', {'lib.py': SELF_TEST_LIB, 'test_lib.py': SELF_TEST_TEST},
                          ['lib.py', 'test_lib.py'], ['--separate-git-dir', sepgit])
        subprocess.run(['git', 'config', 'core.worktree', sepwt], cwd=sepgit, check=True,
                       env=clean_env())
        empty = os.path.join(root, 'empty')
        os.makedirs(empty)
        ran = os.path.join(root, 'ran')
        mark = [sys.executable, '-c', 'open(%r, "w").close()' % ran]
        # copies go beside the trees, where a FILE path with .. would reach them
        tmp = root
        unit = [sys.executable, '-m', 'unittest', '-q', 'test_lib']
        false = [sys.executable, '-c', 'raise SystemExit(1)']
        link = os.path.join(root, 'link', 'lib.py')
        cases = [
            (repo, 'lib.py', 'VALUE = 1', 'VALUE = 9', unit, {}, 0, 'killed'),  # a test reads it
            (repo, 'lib.py', 'UNUSED = 2', 'UNUSED = 9', unit, {}, 1, 'survived'),  # no test
            (repo, 'lib.py', 'MISSING', 'X', unit, {}, 2, ''),                  # occurs nowhere
            (repo, 'lib.py', 'TWICE = 3', 'X', unit, {}, 2, ''),                # occurs twice
            (repo, 'empty.py', '', 'X', unit, {}, 2, ''),                       # empty OLD
            (repo, 'lib.py', 'VALUE = 1', 'VALUE = 1', unit, {}, 2, ''),        # NEW is OLD
            (repo, link, 'VALUE = 1', 'VALUE = 9', unit, {}, 0, 'killed'),
            (repo, os.path.join(other, 'lib.py'), 'VALUE = 1', 'VALUE = 9', unit, {}, 2, ''),
            (repo, 'lib.py', 'VALUE = 1', 'VALUE = 9', false, {}, 2, ''),       # control fails
            (repo, 'lib.py', 'VALUE = 1', 'VALUE = 9', unit, named, 0, 'killed'),  # as first
            (sepgit, os.path.join(sepwt, 'lib.py'), 'VALUE = 1', 'VALUE = 9', mark,
             {'TMPDIR': empty}, 2, ''),                     # started outside the work tree
        ]
        # the first test, not the check of the copy behind it, must be what stops these cases
        said = {os.path.join(other, 'lib.py'): 'mutate.py: FILE is not below the top',
                os.path.join(sepwt, 'lib.py'): 'mutate.py: started in '}
        for cwd, file, old, new, command, extra, want_status, want_word in cases:
            status, word, err = run_case(cwd, tmp, file, old, new, command, extra)
            left = [n for n in os.listdir(tmp) if n.startswith('mutate-')] + os.listdir(empty)
            ok = status == want_status and word == want_word and not left
            ok = ok and not os.path.exists(ran) and said.get(file, '') in err
            for path in (repo, other, sepwt):
                ok = ok and unchanged(os.path.join(path, 'lib.py'))
            ok = ok and git_state(victim) == before
            print('%s %s%s %r -> %r%s: exit %d %r, copies left %r' % (
                'ok  ' if ok else 'FAIL', '' if cwd == repo else 'from %s, ' % os.path.relpath(
                    cwd, repo), os.path.relpath(file, repo) if os.path.isabs(file) else file,
                old, new, ' with ' + ', '.join(sorted(extra)) if extra else '',
                status, word, left))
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
    try:
        sys.exit(main(sys.argv[1:]))
    except (Exception, KeyboardInterrupt) as e:  # every other error exits 2, without a traceback
        fail('%s: %s' % (type(e).__name__, e))
