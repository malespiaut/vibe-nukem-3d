#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""File the backlog of docs/backlog/M*.md as GitHub issues, and keep filed issues in step with it.

The files stay the source. An issue is found again by the id that starts its title, so a second run
creates nothing twice: it creates what is missing and edits what differs.

Usage: file.py              print what would change
       file.py --apply      change it (needs gh, logged in with write access)
       file.py --self-test
"""
import glob
import json
import os
import re
import subprocess
import sys
import time

import check

REPO = 'repos/{owner}/{repo}'  # gh fills both in from the checkout
PAUSE_S = 1.0                  # GitHub allows 80 content-creating requests per minute
RETRIES = 5
RETRY_WAIT_S = 60
JSON_LINES = '.[] | @json'    # one JSON object per line, whatever the number of pages

KIND_COLOUR = {'refactor': '5319e7', 'fix': 'd73a4a', 'non-simulation': '0e8a16',
               'rename': 'fbca04', 'drawing': '1d76db'}
RUNS_COLOUR = {'data': 'b60205', 'any': 'c5def5'}
REPEATABLE = 'repeatable'
REPEATABLE_RE = re.compile(r'\(filed once per \w+')

ID_RE = re.compile(r'\bM\d+-\d+\b')
CODE_RE = re.compile(r'(`[^`\n]*`)')
STARTER_RE = re.compile(r'\s*(- |\d+\. |\||#)')
FOOTER = ('Read `AGENTS.md` before anything else. One issue, one pull request, reviewed as '
          '`docs/backlog/SKEPTIC.md` says.\n\n'
          'Before you hand in: read this issue again; run the acceptance command on the committed '
          'state and paste its output and exit status; break each thing the issue says is tested, '
          'once, in a scratch copy, and see a test fail; say where you departed from the issue.\n\n'
          'This text is generated from `docs/backlog/%s`: change it there.')


def gh(args, payload=None):
    """Run gh and return its output. A change is retried when GitHub says to slow down."""
    for _ in range(RETRIES):
        done = subprocess.run(['gh'] + args, input=payload, capture_output=True, text=True)
        if done.returncode == 0:
            return done.stdout
        if 'rate limit' not in done.stderr.lower():
            raise RuntimeError('gh %s: %s' % (' '.join(args[:3]), done.stderr.strip()))
        time.sleep(RETRY_WAIT_S)
    raise RuntimeError('gh %s: still rate limited' % ' '.join(args[:3]))


def send(method, path, fields):
    """One change through the REST API, then the pause that keeps us under the rate limit."""
    out = gh(['api', '-X', method, REPO + path, '--input', '-'], json.dumps(fields))
    time.sleep(PAUSE_S)
    return json.loads(out) if out.strip() else {}


def unwrap(lines):
    """Join wrapped lines: GitHub shows every newline of an issue as a line break."""
    out = []
    for line in lines:
        joins = out and out[-1].strip() and line.strip() and not STARTER_RE.match(line)
        if joins:
            out[-1] += ' ' + line.strip()
        else:
            out.append(line.rstrip())
    return '\n'.join(out).strip()


def outside_code(text):
    return ''.join(CODE_RE.split(text)[0::2])


def link_ids(text, numbers, own):
    """M1-09 becomes M1-09 (#9) outside code spans, for every filed issue but this one."""
    def link(match):
        ident = match.group(0)
        known = ident in numbers and ident != own
        return '%s (#%d)' % (ident, numbers[ident]) if known else ident

    parts = CODE_RE.split(text)
    parts[0::2] = [ID_RE.sub(link, part) for part in parts[0::2]]
    return ''.join(parts)


def render(issue, milestone, numbers):
    """The GitHub body of one issue. numbers: id -> issue number, for the ids filed so far."""
    fields = issue['fields']
    depends = ', '.join('#%d (%s)' % (numbers[d], d) if d in numbers else d
                        for d in check.depends_of(issue))

    head = ['- Kind: ' + fields['Kind'],
            '- Depends: ' + (depends or 'none'),
            '- Traces: ' + fields['Traces'],
            '- Acceptance: ' + fields['Acceptance'],
            '- Runs on: ' + fields['Runs on']]
    text = unwrap(issue['text'])
    about = '**Milestone M%d, %s.** %s\n\nIts exit test: `%s`' % (
        issue['milestone'], milestone['title'], unwrap(milestone['text']), milestone['exit'])

    # A bare @name would notify a stranger, a bare #n would link a wrong issue.
    for part in (text, about):
        assert '@' not in outside_code(part), issue['id'] + ': @ outside a code span'
        assert not re.search(r'#\d', outside_code(part)), issue['id'] + ': #n outside a code span'
        assert '```' not in part, issue['id'] + ': fenced block'

    # The dependency line is linked already; link the ids in the prose.
    prose = link_ids(text + '\n\n---\n\n' + about, numbers, issue['id'])
    return '\n'.join(head) + '\n\n' + prose + '\n\n' + FOOTER % milestone['file']


def labels_of(issue):
    labels = ['kind: ' + issue['fields']['Kind'], 'runs on: ' + issue['fields']['Runs on']]
    if REPEATABLE_RE.search(issue['title']):
        labels.append(REPEATABLE)
    return labels


def load(directory):
    paths = sorted(glob.glob(os.path.join(directory, 'M*.md')))
    texts = [(os.path.basename(p), open(p, encoding='utf-8').read()) for p in paths]
    milestones, issues, errors = check.check(texts)
    if errors or not issues:
        sys.exit('the backlog does not pass tools/backlog/check.py')
    return milestones, issues


def fetch():
    """What GitHub holds: issues by backlog id, milestone numbers by title, stray titles."""
    filed, strays = {}, []
    lines = gh(['api', '--paginate', REPO + '/issues?state=all&per_page=100', '--jq', JSON_LINES])
    for line in lines.splitlines():
        item = json.loads(line)
        if 'pull_request' in item:
            continue
        match = ID_RE.match(item['title'])
        if not match:
            strays.append('#%d %s' % (item['number'], item['title']))
            continue
        filed[match.group(0)] = {
            'number': item['number'], 'id': item['id'], 'title': item['title'],
            'body': item['body'] or '',
            'labels': sorted(label['name'] for label in item['labels']),
            'milestone': item['milestone']['number'] if item['milestone'] else None}

    path = REPO + '/milestones?state=all&per_page=100'
    lines = gh(['api', '--paginate', path, '--jq', JSON_LINES])
    by_title = {}
    for line in lines.splitlines():
        item = json.loads(line)
        by_title[item['title']] = {'number': item['number'],
                                   'description': item['description'] or ''}
    return filed, by_title, strays


def sync_labels(apply):
    wanted = [('kind: ' + k, c, 'Kind of change, AGENTS.md section 5')
              for k, c in KIND_COLOUR.items()]
    wanted += [('runs on: ' + r, c, 'data: needs the original game files')
               for r, c in RUNS_COLOUR.items()]
    wanted.append((REPEATABLE, 'bfd4f2', 'Filed once per function or file; this is the pattern'))
    if not apply:
        return
    for name, colour, description in wanted:
        gh(['label', 'create', name, '--color', colour, '--description', description, '--force'])


def sync_milestones(milestones, by_title, apply):
    """Returns milestone number in the backlog -> milestone number on GitHub."""
    numbers, changes = {}, 0
    for number in sorted(milestones):
        milestone = milestones[number]
        title = 'M%d %s' % (number, milestone['title'])
        description = 'Exit test: `%s`\n\n%s' % (milestone['exit'], unwrap(milestone['text']))
        have = by_title.get(title)
        if have and have['description'] == description:
            numbers[number] = have['number']
            continue

        changes += 1
        print('%s milestone %s' % ('edit' if have else 'create', title))
        if not apply:
            numbers[number] = have['number'] if have else None
            continue
        path = '/milestones/%d' % have['number'] if have else '/milestones'
        made = send('PATCH' if have else 'POST', path, {'title': title, 'description': description})
        numbers[number] = made['number']
    return numbers, changes


def sync_issues(milestones, issues, filed, milestone_numbers, apply):
    """Create what is missing, then edit what differs: a body may link issues filed after it."""
    order = sorted(issues, key=lambda ident: (issues[ident]['milestone'], issues[ident]['seq']))
    numbers = {ident: item['number'] for ident, item in filed.items()}
    changes = 0

    for ident in order:
        if ident in filed:
            continue
        changes += 1
        issue = issues[ident]
        print('create %s %s' % (ident, issue['title']))
        if not apply:
            continue
        fields = {'title': '%s %s' % (ident, issue['title']),
                  'body': render(issue, milestones[issue['milestone']], numbers),
                  'labels': labels_of(issue), 'milestone': milestone_numbers[issue['milestone']]}
        made = send('POST', '/issues', fields)
        filed[ident] = {'number': made['number'], 'id': made['id'], 'title': fields['title'],
                        'body': fields['body'], 'labels': sorted(fields['labels']),
                        'milestone': fields['milestone']}
        numbers[ident] = made['number']

    ours = {'kind: ' + k for k in KIND_COLOUR} | {'runs on: ' + r for r in RUNS_COLOUR}
    ours.add(REPEATABLE)
    for ident in order:
        if ident not in filed:
            continue
        issue, have = issues[ident], filed[ident]
        labels = sorted((set(have['labels']) - ours) | set(labels_of(issue)))
        want = {'title': '%s %s' % (ident, issue['title']),
                'body': render(issue, milestones[issue['milestone']], numbers),
                'labels': labels, 'milestone': milestone_numbers[issue['milestone']]}
        differs = [key for key in want if want[key] != have[key]]
        if not differs:
            continue
        changes += 1
        print('edit #%d %s: %s' % (have['number'], ident, ', '.join(differs)))
        if apply:
            send('PATCH', '/issues/%d' % have['number'], want)
    return changes


def sync_blocks(issues, filed, apply):
    """GitHub's own "blocked by" links, so the site shows which issues are ready."""
    add = []
    drop = []
    for ident in sorted(filed, key=lambda i: filed[i]['number']):
        if ident not in issues:
            continue
        path = '/issues/%d/dependencies/blocked_by' % filed[ident]['number']
        try:
            lines = gh(['api', '--paginate', REPO + path + '?per_page=100', '--jq', JSON_LINES])
        except RuntimeError as error:
            print('no "blocked by" links, the body still names them: %s' % error)
            return 0
        have = {json.loads(line)['id'] for line in lines.splitlines()}
        want = {filed[d]['id'] for d in check.depends_of(issues[ident]) if d in filed}
        add += [(path, issue_id) for issue_id in sorted(want - have)]
        drop += [(path, issue_id) for issue_id in sorted(have - want)]

    # Every stale link goes first: GitHub refuses a link that closes a cycle with one.
    if apply:
        for path, issue_id in drop:
            send('DELETE', '%s/%d' % (path, issue_id), {})
        for path, issue_id in add:
            send('POST', path, {'issue_id': issue_id})
    return len(add) + len(drop)


def self_test():
    numbers = {'M1-01': 7, 'M1-02': 8}
    assert link_ids('as M1-01 and `M1-01` and M1-02, not M9-09', numbers, 'M1-02') == \
        'as M1-01 (#7) and `M1-01` and M1-02, not M9-09'
    assert unwrap(['One', 'two.', '', '- item', '  more', '- next', '1. first', '   rest']) == \
        'One two.\n\n- item more\n- next\n1. first rest'
    assert outside_code('a `b@c` d') == 'a  d'

    issue = {'id': 'M1-02', 'milestone': 1, 'seq': 2, 'title': 'Tidy (filed once per file)',
             'text': ['Do', 'it.'],
             'fields': {'Kind': 'refactor', 'Depends': 'M1-01, M1-03', 'Traces': 'unchanged',
                        'Acceptance': '`true`', 'Runs on': 'data'}}
    milestone = {'title': 'First', 'exit': 'true', 'file': 'M01.md', 'text': ['About', 'it.']}
    body = render(issue, milestone, numbers)
    assert '- Depends: #7 (M1-01), M1-03\n' in body, body
    assert '\n\nDo it.\n\n---\n\n**Milestone M1, First.** About it.' in body, body
    assert labels_of(issue) == ['kind: refactor', 'runs on: data', REPEATABLE]

    issue['text'] = ['ask @someone']
    try:
        render(issue, milestone, numbers)
    except AssertionError:
        print('self-test: links, unwrapping, body and labels as expected; a bare @ is refused')
        return
    raise AssertionError('a bare @ was not refused')


def main():
    if sys.argv[1:] == ['--self-test']:
        self_test()
        return 0
    apply = sys.argv[1:] == ['--apply']
    if sys.argv[1:] and not apply:
        sys.exit(__doc__)

    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
    milestones, issues = load(os.path.join(root, 'docs', 'backlog'))
    filed, by_title, strays = fetch()

    sync_labels(apply)
    milestone_numbers, changes = sync_milestones(milestones, by_title, apply)
    changes += sync_issues(milestones, issues, filed, milestone_numbers, apply)
    changes += sync_blocks(issues, filed, apply)

    for ident in sorted(set(filed) - set(issues)):
        gone = filed[ident]
        print('filed but no longer in the backlog, close it by hand: #%d %s'
              % (gone['number'], gone['title']))
    for stray in strays:
        print('not from the backlog: ' + stray)
    print('%d issues in the backlog, %d filed, %d changes %s' % (
        len(issues), len(filed), changes, 'made' if apply else 'to make (--apply)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
