from collections import Counter, defaultdict
from datetime import datetime
from functools import cache
import json
import os
from pathlib import Path
import re
import sys
import time

import agy_hooks
import claude_hooks
import rule_hooks as rules

HOME = Path.home()
EDITS = re.compile('^(?:Edit|Write|NotebookEdit|apply_patch)$')
UNFINISHED = ('tests still running', 'a subagent or command still runs')


def usable(row):
    lists = ('code', 'left', 'missing', 'files')
    texts = ('id', 'cwd', 'agent', 'session', 'call', 'tool', 'rule', 'decision', 'action', 'input', 'hook', 'git', 'transcript', 'dropped', 'research')
    return (isinstance(row.get('t'), int) and isinstance(row.get('event') or row.get('error'), str) and isinstance(row.get('ms', 0), int)
            and all(isinstance(row.get(name, ''), str) for name in texts)
            and all(isinstance(row.get(name, []), list) and all(isinstance(item, str) for item in row.get(name, [])) for name in lists))


def load(folder=None):
    events, broken = {}, 0
    for file in (folder or rules.LOG).glob('*.jsonl'):
        for line in file.read_text(encoding='utf-8', errors='replace').split('\n'):
            if not line:
                continue
            try:
                row = json.loads(line)
                events.setdefault(row['id'], {}).update(row)
            except (ValueError, KeyError, TypeError):
                broken += 1
    whole = [{'event': '?', **row} for row in events.values() if usable(row)]
    return sorted(whole, key=lambda row: row['t']), broken + len(events) - len(whole)


def steps(row):
    found, rule = row.get('missing') or [], row.get('rule')
    return [rule] if rule and rule not in found else found


def homes(name):
    moved = os.environ.get(rules.MOVED[name])
    return dict.fromkeys(folder.resolve() for folder in (HOME / name, *([Path(moved)] if moved else [])))


@cache
def project_of(cwd):
    return (rules.project_root(Path(cwd)) or Path(cwd)).as_posix() if cwd else 'unknown project'


def tool_calls(transcript):
    logs = [transcript, *(transcript.with_suffix('') / 'subagents').glob('*.jsonl')]
    calls, invalid = {}, set()
    for log in logs:
        if not log.is_file():
            continue
        with log.open('rb') as file:
            for line in file:
                if b'"tool_use"' not in line and b'tool_use_error' not in line or not rules.moment(line):
                    continue
                try:
                    blocks = json.loads(line)['message']['content']
                except (ValueError, KeyError, TypeError):
                    continue
                for block in blocks if isinstance(blocks, list) else []:
                    if not isinstance(block, dict):
                        continue
                    if block.get('type') == 'tool_use' and block.get('id') and re.search(claude_hooks.WATCHED, str(block.get('name'))):
                        calls[block['id']] = rules.moment(line) // 10**6, block['name'], rules.action({'tool_input': block.get('input') if isinstance(block.get('input'), dict) else {}})
                    elif block.get('type') == 'tool_result' and 'tool_use_error' in str(block.get('content')):
                        invalid.add(block.get('tool_use_id'))
    return {key: call for key, call in calls.items() if key not in invalid}


def records(file, mark):
    with file.open('rb') as lines:
        for line in lines:
            if mark in line:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict):
                    yield row, rules.moment(line) // 10**6


def claude_edits(first):
    for file in (file for home in homes('.claude') for file in home.glob('projects/*/*.jsonl')):
        if max(log.stat().st_mtime for log in (file, *(file.with_suffix('') / 'subagents').glob('*.jsonl'))) * 1000 >= first:
            cwd = next((row['cwd'] for row, _ in records(file, b'"cwd"') if row.get('cwd')), None)
            began = next((when for _, when in records(file, b'"timestamp"') if when), None)
            yield file.stem, cwd, began, [(when, key, action) for key, (when, _, action) in tool_calls(file).items()]


def codex_edits(first):
    for file in (file for home in homes('.codex') for folder in ('sessions', 'archived_sessions') for file in home.glob(f'{folder}/**/*.jsonl')):
        if file.stat().st_mtime * 1000 >= first:
            meta, began = next(((row.get('payload') or {}, when) for row, when in records(file, b'"session_meta"')), ({}, None))
            items = [((row.get('payload') or {}).get('item') or {}, when) for row, when in records(file, b'"FileChange"')]
            yield meta.get('id') or file.stem, meta.get('cwd'), None if isinstance(meta.get('source'), dict) else began, [
                (when, item.get('id'), ', '.join(item.get('changes') or {})) for item, when in items if item.get('type') == 'FileChange' and item.get('status') == 'completed']


def agy_edits(first):
    for file in (HOME / '.gemini').glob('antigravity*/brain/*/.system_generated/logs/transcript.jsonl'):
        if file.stat().st_mtime * 1000 >= first:
            began = next((agy_hooks.written(row) // 10**6 for row, _ in records(file, b'"created_at"')), None)
            yield file.parents[2].name, None, began, [
                (agy_hooks.written(row) // 10**6, None, unquoted((call.get('args') or {}).get('Path')))
                for row, _ in records(file, b'"tool_calls"') for call in row.get('tool_calls') or [] if re.search(agy_hooks.WATCH, str(call.get('name')))]


def unquoted(path):
    try:
        return str(json.loads(path))
    except (ValueError, TypeError):
        return str(path)


def unlogged(rows, agent, first, last):
    own = [row for row in rows if row.get('agent') == agent]
    begin = own[0]['t'] if own else first
    checked = [row for row in own if row['event'] == 'PreToolUse' and EDITS.search(row.get('tool') or '')]
    calls, seen, shown, early = {row['call'] for row in checked if row.get('call')}, set(), set(), []
    lines = Counter(name for row in own for name in {row.get('session'), row.get('child')})
    started = {name for row in own if row['event'] == 'SessionStart' for name in (row.get('session'), row.get('child'))}
    sessions, total, missed, found = 0, 0, 0, []

    def report(kind, when, session, cwd, detail):
        found.append(({'id': '-', 't': when, 'agent': agent, 'session': session, 'project': project_of(cwd)}, kind, detail))

    for session, cwd, began, edits in {'claude': claude_edits, 'codex': codex_edits, 'agy': agy_edits}[agent](first):
        shown |= {session} if edits else set()
        edits = [edit for edit in edits if first <= edit[0] <= last and edit[1] not in seen]
        seen |= {edit[1] for edit in edits if edit[1]}
        early += [edit for edit in edits if edit[0] < begin]
        edits = [edit for edit in edits if edit[0] >= begin]
        if agent == 'agy':
            mine = [row for row in checked if (row.get('child') or row.get('session')) == session and row['t'] >= first - 2000]
            cwd, left, missing = next((row.get('cwd') for row in mine), None), Counter(plain(row.get('action')) for row in mine), []
            for edit in edits:
                missing += [] if left[plain(edit[2])] > 0 else [edit]
                left[plain(edit[2])] -= 1
        else:
            missing = [edit for edit in edits if edit[1] not in calls]
        sessions, total, missed = sessions + bool(edits), total + len(edits), missed + len(missing)
        if missing:
            report('NOHOOK', missing[0][0], session, cwd, f'{len(missing)} edits without a hook record, first: {missing[0][2]}')
        elif own and began and max(first, begin) <= began <= last and session not in started:
            report('NOSTART', began, session, cwd, f'no SessionStart in the log, {lines[session] or "no"} log lines')
    if early:
        report('EARLY', min(early)[0], '', None, f'{len(early)} edits before the first log line of {agent}')
    unread = {row['session']: row for row in checked if row.get('decision') == 'passed' and first <= row['t'] <= last and not {row.get('session'), row.get('child')} & shown}
    for session, row in unread.items():
        report('UNREAD', row['t'], session, row.get('cwd'), f'the log has edits, but no session file shows them: {row.get("action", "")}')
    since = f'{datetime.fromtimestamp(max(first, begin) / 1000):%m-%d %H:%M}'
    return f'{agent}: {total} edits in {sessions} sessions, {missed} without a hook record, compared from {since}', found


def plain(path):
    return str(path).replace('\\', '/').lower()


def interrupted(log, turn):
    for row, _ in records(log, b'[Request interrupted by user'):
        said = row['message'].get('content') if isinstance(row.get('message'), dict) else None
        texts = [said] if isinstance(said, str) else [part.get('text') for part in (said if isinstance(said, list) else []) if isinstance(part, dict)]
        if row.get('promptId') == turn and any(str(text).startswith('[Request interrupted by user') for text in texts):
            return True
    return any(isinstance(row.get('payload'), dict) and (row['payload'].get('type'), row['payload'].get('turn_id')) == ('turn_aborted', turn) for row, _ in records(log, b'"turn_aborted"'))


def suspects(rows):
    streak, planned, based, latest, asked, newest = Counter(), defaultdict(set), set(), {}, {}, {}
    for row in rows:
        key, decision = (row.get('agent'), row.get('session')), row.get('decision')
        latest[key] = row
        if row.get('error'):
            yield row, 'CRASH', f'{row["event"]} {row.get("tool", "")}: {row["error"]}'
        if 'end' not in row and time.time() * 1000 - row['t'] > 120_000:
            yield row, 'CUT', f'{row["event"]} {row.get("tool", "")} started and never finished: {row.get("action", "")}'
        if row.get('ms', 0) > 3000 and row['event'] != 'Stop' or row.get('ms', 0) > 20_000:
            yield row, 'SLOW', f'{row["event"]} took {row["ms"]} ms: {row.get("action", "")}'
        if row.get('blind') or row.get('snapshot') == 'failed' or row.get('git') == 'failed':
            yield row, 'BLIND', f'{row["event"]} could not check: {row.get("blind") or "git failed"}: {row.get("action", "")}'
        if row['event'] == 'PreToolUse':
            if decision == 'refused':
                counted = {step: (*key, step, row.get('turn') if step == 'named' else None) for step in steps(row)}
                streak.update(counted.values())
                if stuck := [step for step, name in counted.items() if streak[name] == 3]:
                    yield row, 'LOOP', f'refused 3 times in a row by {", ".join(stuck)}: {row.get("action")}'
            elif decision == 'passed':
                if row.get('code'):
                    for name in [name for name in streak if name[:2] == key]:
                        del streak[name]
                planned[key] |= {plain(path) for path in row.get('code') or []}
        if row['event'] in ('UserPromptSubmit', 'PreInvocation') and not row.get('child'):
            asked[key, row.get('turn')], newest[key] = row, row.get('turn')
        if row['event'] == 'Stop' and not row.get('child'):
            asked.pop((key, row.get('turn')), None)
        if row['event'] == 'Stop' and 'end' in row and not row.get('child') and row.get('dropped') not in UNFINISHED:
            if planned[key] and row.get('git', 'no snapshot') == 'no snapshot' and key not in based:
                yield row, 'NOBASE', f'code was edited but Stop had no snapshot: {", ".join(sorted(planned[key])[:3])}'
            based.add(key)
            if row.get('dropped') == 'reminded before' and row.get('left'):
                yield row, 'OPEN', f'ended after a reminder with checks open: {", ".join(row["left"])}'
            if decision != 'reminded':
                planned[key] = set()
                based.discard(key)
    quiet = {key for key, row in latest.items() if time.time() * 1000 - row['t'] > 3_600_000}
    for key, names in planned.items():
        if names and key in quiet:
            asked.pop((key, latest[key].get('turn')), None)
            yield latest[key], 'NOSTOP', f'code was edited, but no Stop came after it: {", ".join(sorted(names)[:3])}'
    for (key, turn), row in asked.items():
        log = Path(row.get('transcript') or '')
        if (key in quiet or newest[key] != turn) and log.is_file() and not interrupted(log, turn):
            yield row, 'NOSTOP', 'no Stop came after this request'


def outcomes(rows, agent):
    reminded, still, settled, gate, held, refused = Counter(), Counter(), Counter(), Counter(), {}, set()
    for row in (row for row in rows if row.get('agent') == agent):
        turn = row.get('session'), row.get('turn')
        if row['event'] == 'Stop' and 'files' in row and row.get('decision') != 'error':
            if row.get('decision') == 'reminded':
                held[turn] = row.get('left') or []
                reminded.update(held[turn])
            elif turn in held:
                for code in held.pop(turn):
                    (still if code in (row.get('left') or []) else settled)[code] += 1
        if row['event'] == 'PreToolUse' and 'research' in steps(row):
            gate['refused'] += 1
            refused.add(turn)
        elif row['event'] == 'PreToolUse' and row.get('research'):
            gate[row['research']] += 1
    if reminded or gate:
        yield f'{agent}: what came of each rule. These are counts, not a verdict: read the reminders before calling a rule wrong.'
    for code, count in reminded.most_common():
        yield (f'  {code}: reminded {count}, still open after it {still[code]}, settled {settled[code]}, '
               f'never checked again {count - still[code] - settled[code]}')
    if gate:
        others = ''.join(f', {name} {count}' for name, count in gate.items() if name not in ('refused', 'lookup', 'claim'))
        yield (f'  research gate: edits refused {gate["refused"]}, let through by a lookup {gate["lookup"]}, by `Nguồn cũ` {gate["claim"]}{others}; '
               f'requests with a refusal {len(refused)}')


def main(days=14, wanted=''):
    now = time.time() * 1000
    first, (every, broken) = now - float(days) * 86_400_000, load()
    recent = [{**row, 'project': project_of(row.get('cwd'))} for row in every if row['t'] >= first]
    rows = [row for row in recent if wanted.lower() in row['project'].lower()]
    if not rows:
        print(f'No hook events in {rules.LOG} for the last {days} days')
    projects = defaultdict(list)
    for row in rows:
        projects[row['project'], row.get('agent')].append(row)
    print(f'{len(rows)} hook events in the last {days} days, {broken} unreadable lines, log: {rules.LOG}')
    for (project, agent), group in projects.items():
        times = sorted(row['ms'] for row in group if 'ms' in row) or [0]
        said = Counter(row['decision'] for row in group if row.get('decision') not in ('passed', None))
        said.update(f'refused:{step}' for row in group if row.get('decision') == 'refused' for step in steps(row))
        said.update(f'open at Stop:{code}' for row in group for code in row.get('left') or [])
        print(f'\n{project} [{agent}] {len({row.get("session") for row in group})} sessions, {len(group)} events, '
              f'median {times[len(times) // 2]} ms, max {times[-1]} ms, versions {len({row.get("hook") for row in group})}')
        print('  ' + (', '.join(f'{name} {count}' for name, count in said.most_common()) or 'nothing refused or reminded'))
    print('', *(line for agent in ('claude', 'codex', 'agy') for line in outcomes(rows, agent)), sep='\n')
    found = defaultdict(list)
    for row, kind, detail in suspects(recent):
        if wanted.lower() in row['project'].lower() or row['project'] == 'unknown project':
            found[kind].append((row, detail))
    print('\nEdits in the session records of each agent, compared with the log:')
    for agent in ('claude', 'codex', 'agy'):
        summary, missing = unlogged(every, agent, first, now - 60_000)
        print(f'  {summary}')
        for row, kind, detail in missing:
            if wanted.lower() in row['project'].lower() or row['project'] == 'unknown project':
                found[kind].append((row, detail))
    found = {kind: items for kind, items in found.items() if items}
    print('\nSuspects to check by hand:' if found else f'\n{broken} log lines could not be read' if broken else '\nNo suspects')
    for kind, items in sorted(found.items(), key=lambda item: ORDER.index(item[0])):
        print(f'\n{kind} ({len(items)}): {MEANING[kind]}')
        for row, detail in items[-12:]:
            print(f'  {datetime.fromtimestamp(row["t"] / 1000):%m-%d %H:%M:%S} {Path(row["project"]).name} [{row.get("agent")} {str(row.get("session"))[:8]}] {row["id"]}\n    {detail[:500]}')


MEANING = {
    'CRASH': 'the hook failed, so the call was not checked',
    'CUT': 'the hook was stopped before it finished, perhaps by a timeout, so the call was not checked',
    'NOHOOK': 'the session record shows edits that no hook logged: the hooks were off, skipped or the log was lost',
    'NOSTART': 'the session began while the hooks were installed, but no hook ran at its start',
    'UNREAD': 'a session file was moved or deleted, or its format changed, so this session cannot be compared',
    'EARLY': 'made before the hooks were installed, or older log files are gone',
    'BLIND': 'the hook ran without the evidence it needs',
    'NOBASE': 'Stop could not compare the code',
    'NOSTOP': 'the turn was interrupted or the Stop hook did not run, so its end was not checked',
    'OPEN': 'the agent ended the turn with checks still open; read its last reply for the reason',
    'LOOP': 'the agent was stuck, perhaps on a false refusal',
    'SLOW': 'slow hook',
}
ORDER = [*MEANING]

if __name__ == '__main__':
    main(*sys.argv[1:3])
