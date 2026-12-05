#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Check the backlog in docs/backlog/M*.md. Exit 0 if it is well formed.

Every milestone has an exit test. Every issue has a kind, dependencies, a trace statement, where it
runs and an acceptance command. Dependencies exist, never point to a later milestone and have no
cycle. Every refactor or rename depends on the trace gate.

Usage: check.py [DIR]      (default docs/backlog)
       check.py --self-test
"""
import glob
import os
import re
import sys

KINDS = {'refactor', 'fix', 'non-simulation', 'rename', 'drawing'}
MAY_CHANGE_TRACES = {'fix'}          # every other kind must leave traces unchanged (AGENTS.md, section 5)
NEEDS_GATE = {'refactor', 'rename'}  # nothing is refactored before trace comparison exists
RUNS_ON = {'any', 'data'}            # data: needs $DN3D_GAMEFILES
FIELDS = ('Kind', 'Depends', 'Traces', 'Acceptance', 'Runs on')
TITLE_MAX = 70

MILESTONE_RE = re.compile(r'^# M(\d+) (.+)$')
ISSUE_RE = re.compile(r'^## (M(\d+)-(\d+)) (.+)$')
FIELD_RE = re.compile(r'^- ([A-Z][a-z ]+): (.*)$')
COMMAND_RE = re.compile(r'^`([^`]+)`$')
EXIT_RE = re.compile(r'^Exit test: `([^`]+)`$')
GATE_RE = re.compile(r'^Trace gate: (M\d+-\d+)$')


def parse(texts):
    """texts: list of (name, text). Returns (milestones, issues, gate, errors)."""
    milestones, issues, errors, gate = {}, {}, [], None

    for name, text in texts:
        number, issue = None, None

        for line in text.split('\n'):
            m = MILESTONE_RE.match(line)
            if m:
                number = int(m.group(1))
                milestones[number] = {'title': m.group(2), 'exit': None, 'gate': None, 'file': name, 'text': []}
                continue

            m = EXIT_RE.match(line)
            if m and number is not None and issue is None:
                milestones[number]['exit'] = m.group(1)
                continue

            m = GATE_RE.match(line)
            if m and number is not None and issue is None:
                gate = m.group(1)
                milestones[number]['gate'] = gate
                continue

            m = ISSUE_RE.match(line)
            if m:
                ident = m.group(1)
                if ident in issues:
                    errors.append('%s: defined twice' % ident)
                if number is None or int(m.group(2)) != number:
                    errors.append('%s: not inside milestone M%s of %s' % (ident, m.group(2), name))
                issue = {'id': ident, 'milestone': int(m.group(2)), 'seq': int(m.group(3)),
                         'title': m.group(4), 'fields': {}, 'body': 0, 'text': []}
                issues[ident] = issue
                continue

            if issue is None:
                if number is not None:
                    milestones[number]['text'].append(line)
                continue

            m = FIELD_RE.match(line)
            if m and m.group(1) in FIELDS:
                issue['fields'][m.group(1)] = m.group(2).strip()
                continue

            issue['text'].append(line)
            if line.strip():
                issue['body'] += 1

    return milestones, issues, gate, errors


def depends_of(issue):
    text = issue['fields'].get('Depends', '')
    return [] if text == 'none' else [d.strip() for d in text.split(',')]


def check_issue(issue, issues, errors):
    ident, fields = issue['id'], issue['fields']

    for name in FIELDS:
        if name not in fields:
            errors.append('%s: no "%s" field' % (ident, name))
    if len(issue['title']) > TITLE_MAX:
        errors.append('%s: title longer than %d characters' % (ident, TITLE_MAX))
    if issue['body'] == 0:
        errors.append('%s: no text' % ident)

    kind = fields.get('Kind')
    if kind is not None and kind not in KINDS:
        errors.append('%s: unknown kind "%s"' % (ident, kind))

    if 'Acceptance' in fields and not COMMAND_RE.match(fields['Acceptance']):
        errors.append('%s: acceptance is not one command in backticks' % ident)
    if 'Runs on' in fields and fields['Runs on'] not in RUNS_ON:
        errors.append('%s: "Runs on" must be any or data' % ident)

    # Traces: "unchanged", "unchanged: why" or "may change: why".
    traces = fields.get('Traces')
    if traces is not None:
        may_change = traces.startswith('may change: ') and len(traces) > len('may change: ')
        unchanged = traces == 'unchanged' or (traces.startswith('unchanged: ') and len(traces) > len('unchanged: '))
        if not may_change and not unchanged:
            errors.append('%s: traces must be "unchanged" or "may change: <why>"' % ident)
        if may_change and kind in KINDS and kind not in MAY_CHANGE_TRACES:
            errors.append('%s: kind %s must leave traces unchanged' % (ident, kind))
        if kind == 'fix' and traces == 'unchanged':
            errors.append('%s: a fix that leaves traces unchanged must say why' % ident)

    for dep in depends_of(issue):
        if dep not in issues:
            errors.append('%s: depends on unknown %s' % (ident, dep))
        elif issues[dep]['milestone'] > issue['milestone']:
            errors.append('%s: depends on %s of a later milestone' % (ident, dep))
        elif dep == ident:
            errors.append('%s: depends on itself' % ident)


def closure(ident, issues, seen):
    """All issues ident depends on, directly or not."""
    for dep in depends_of(issues[ident]):
        if dep in issues and dep not in seen:
            seen.add(dep)
            closure(dep, issues, seen)
    return seen


def check(texts):
    milestones, issues, gate, errors = parse(texts)

    for number in sorted(milestones):
        if milestones[number]['exit'] is None:
            errors.append('M%d: no exit test' % number)
        seqs = sorted(i['seq'] for i in issues.values() if i['milestone'] == number)
        if not seqs:
            errors.append('M%d: no issue' % number)
        elif seqs != list(range(1, len(seqs) + 1)):
            errors.append('M%d: issue numbers are not 1..%d' % (number, len(seqs)))

    for ident in sorted(issues):
        check_issue(issues[ident], issues, errors)

    if gate is None or gate not in issues:
        errors.append('no "Trace gate: Mn-nn" line naming an existing issue')
        return milestones, issues, errors

    for ident in sorted(issues):
        before = closure(ident, issues, set())
        if ident in before:
            errors.append('%s: dependency cycle' % ident)
        if issues[ident]['fields'].get('Kind') in NEEDS_GATE and gate not in before:
            errors.append('%s: a %s that does not depend on the trace gate %s' % (ident, issues[ident]['fields']['Kind'], gate))

    return milestones, issues, errors


def self_test():
    good = ('# M1 First\nExit test: `true`\nTrace gate: M1-01\n'
            '## M1-01 Gate\n- Kind: non-simulation\n- Depends: none\n- Traces: unchanged\n- Acceptance: `true`\n- Runs on: any\nText.\n'
            '## M1-02 Tidy\n- Kind: refactor\n- Depends: M1-01\n- Traces: unchanged\n- Acceptance: `true`\n- Runs on: data\nText.\n')
    assert check([('good', good)])[2] == [], check([('good', good)])[2]

    broken = {
        'no acceptance': good.replace('- Acceptance: `true`\n- Runs on: any', '- Runs on: any'),
        'acceptance without a command': good.replace('- Acceptance: `true`\n- Runs on: any', '- Acceptance: run the tests\n- Runs on: any'),
        'cycle': good.replace('- Depends: none', '- Depends: M1-02'),
        'refactor before the gate': good.replace('- Depends: M1-01', '- Depends: none'),
        'refactor that changes traces': good.replace('- Depends: M1-01\n- Traces: unchanged', '- Depends: M1-01\n- Traces: may change: it does'),
        'unknown dependency': good.replace('- Depends: M1-01', '- Depends: M1-01, M1-09'),
        'no exit test': good.replace('Exit test: `true`\n', ''),
        'no text': good.replace('Text.\n## M1-02', '## M1-02'),
        'later milestone': good.replace('- Depends: none', '- Depends: M2-01') +
                           '# M2 Second\nExit test: `true`\n## M2-01 Late\n- Kind: non-simulation\n- Depends: none\n'
                           '- Traces: unchanged\n- Acceptance: `true`\n- Runs on: any\nText.\n',
    }
    for name, text in broken.items():
        assert check([(name, text)])[2], 'not rejected: ' + name
    print('self-test: 1 good backlog accepted, %d broken ones rejected' % len(broken))


def main():
    if sys.argv[1:] == ['--self-test']:
        self_test()
        return 0

    directory = sys.argv[1] if len(sys.argv) > 1 else 'docs/backlog'
    paths = sorted(glob.glob(os.path.join(directory, 'M*.md')))
    texts = [(os.path.basename(p), open(p, encoding='utf-8').read()) for p in paths]
    milestones, issues, errors = check(texts)

    for error in errors:
        print('FAIL ' + error)
    print('%d milestones, %d issues, %d errors' % (len(milestones), len(issues), len(errors)))
    return 1 if errors or not issues else 0


if __name__ == '__main__':
    sys.exit(main())
