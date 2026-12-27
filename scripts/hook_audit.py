from collections import Counter, defaultdict
from datetime import datetime
import json
from pathlib import Path
import re
import sys
import time

import claude_hooks
import codex_hooks
import rule_hooks as rules


def usable(row):
    lists = ('code', 'guess', 'changed', 'unseen', 'left', 'missing', 'diff', 'marks', 'files')
    texts = ('id', 'cwd', 'agent', 'session', 'call', 'tool', 'rule', 'decision', 'action', 'input', 'hook', 'git', 'transcript', 'dropped', 'research')
    return (isinstance(row.get('t'), int) and isinstance(row.get('event'), str) and isinstance(row.get('ms', 0), int)
            and all(isinstance(row.get(name, ''), str) for name in texts)
            and all(isinstance(row.get(name, []), list) and all(isinstance(item, str) for item in row.get(name, [])) for name in lists))


def load(days, wanted):
    events, broken, first = {}, 0, (time.time() - days * 86400) * 1000
    for file in rules.LOG.glob('*.jsonl'):
        for line in file.read_text(encoding='utf-8', errors='replace').split('\n'):
            if not line:
                continue
            try:
                row = json.loads(line)
                events.setdefault(row['id'], {}).update(row)
            except (ValueError, KeyError, TypeError):
                broken += 1
    whole = [row for row in events.values() if usable(row)]
    broken += len(events) - len(whole)
    found = [row for row in whole if row['t'] >= first]
    for row in found:
        cwd = Path(row.get('cwd') or '.')
        row['project'] = (rules.project_root(cwd) or cwd).as_posix()
    return sorted((row for row in found if wanted.lower() in row['project'].lower()), key=lambda row: row['t']), broken


def tool_calls(transcript):
    logs = [transcript, *(transcript.with_suffix('') / 'subagents').glob('*.jsonl')]
    calls, invalid = {}, set()
    for log in logs:
        if not log.is_file():
            continue
        with log.open('rb') as file:
            for line in file:
                if b'"tool_use"' not in line and b'tool_use_error' not in line:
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


def unhooked(rows):
    sessions, checked = defaultdict(list), set()
    for row in rows:
        if row.get('agent') == 'claude':
            sessions[row.get('session')].append(row)
        elif row['event'] == 'PreToolUse':
            checked.add((row.get('session'), row.get('call')))
        elif row['event'] == 'PostToolUse' and row.get('call') and re.search(codex_hooks.WATCH, row.get('tool') or ''):
            if (row.get('session'), row['call']) not in checked:
                yield row, 'NOHOOK', f'{row["tool"]} finished without a check before it: {row.get("action", "")}'
    for group in sessions.values():
        seen, path = {row.get('call') for row in group}, next((row['transcript'] for row in group if row.get('transcript')), None)
        for key, (when, name, action) in tool_calls(Path(path)).items() if path else ():
            if key not in seen and group[0]['t'] <= when <= group[-1]['t']:
                yield {**group[0], 't': when, 'tool': name}, 'NOHOOK', f'{name} ran without a hook record: {action}'


def plain(path):
    return str(path).replace('\\', '/').lower()


def suspects(rows):
    refused, streak, open_calls, planned, told, based = {}, Counter(), defaultdict(list), defaultdict(set), defaultdict(set), set()
    for row in rows:
        key, decision = (row.get('agent'), row.get('session')), row.get('decision')
        if row.get('error'):
            yield row, 'CRASH', f'{row["event"]} {row.get("tool", "")}: {row["error"]}'
        if 'end' not in row and time.time() * 1000 - row['t'] > 120_000:
            yield row, 'CUT', f'{row["event"]} {row.get("tool", "")} started and never finished: {row.get("action", "")}'
        if row.get('ms', 0) > 3000 and row['event'] != 'Stop' or row.get('ms', 0) > 20_000:
            yield row, 'SLOW', f'{row["event"]} took {row["ms"]} ms: {row.get("action", "")}'
        if row.get('blind') or row.get('snapshot') == 'failed' or row.get('git') == 'failed':
            yield row, 'BLIND', f'{row["event"]} could not check: {row.get("blind") or "git failed"}: {row.get("action", "")}'
        if row['event'] == 'PreToolUse':
            same = (*key, row.get('input'))
            if decision == 'refused':
                refused[same] = row
                streak[(*key, row.get('rule'))] += 1
                if streak[(*key, row.get('rule'))] == 3:
                    yield row, 'LOOP', f'refused 3 times in a row by {row.get("rule")}: {row.get("missing") or row.get("action")}'
            elif decision == 'passed':
                if row.get('code') or row.get('look'):
                    for name in [name for name in streak if name[:2] == key]:
                        del streak[name]
                if (before := refused.pop(same, None)) and before.get('rule') in ('request', 'comments'):
                    yield row, 'RESENT', f'passed when sent again after {before["rule"]}: {row.get("action", "")}'
                planned[key] |= {plain(path) for path in row.get('code') or []}
                if row.get('may_change') and not row.get('code'):
                    open_calls[key].append(row.get('action', ''))
        if row['event'] == 'PostToolUse' and row.get('ok'):
            planned[key] |= {plain(path) for path in row.get('code') or []}
        if row['event'] == 'Stop' and 'end' in row:
            root = rules.git_root(Path(row.get('cwd') or '.')) or Path(row.get('cwd') or '.')
            late = [name for name in row.get('changed') or [] if plain(root / name) not in planned[key] | told[key]]
            told[key] |= {plain(root / name) for name in late}
            if late:
                yield row, 'LATE', f'only Stop saw the edit of {", ".join(late[:5])}. Commands before it: {" || ".join(open_calls[key][-3:]) or "none"}'
            if planned[key] and row.get('git') == 'no snapshot' and key not in based:
                yield row, 'NOBASE', f'code was edited but Stop had no snapshot: {", ".join(sorted(planned[key])[:3])}'
            based.add(key)
            if row.get('dropped') in ('reminded before', 'limit') and (row.get('left') or not row.get('tested') or row.get('unseen')):
                yield row, 'OPEN', f'ended after a reminder ({row["dropped"]}) with checks open: {", ".join(row.get("left") or [])}; tested={row.get("tested")}, diff not seen={row.get("unseen")}'
            if decision != 'reminded':
                open_calls[key], planned[key], told[key] = [], set(), set()
                based.discard(key)


def outcomes(rows):
    reminded, still, gate = Counter(), Counter(), Counter()
    for row in rows:
        if row.get('agent') == 'claude' and row['event'] == 'Stop' and 'files' in row:
            reminded.update(row.get('left') if row.get('decision') == 'reminded' else ())
            still.update(row.get('left') if row.get('dropped') == 'reminded before' else ())
        if row['event'] == 'PreToolUse' and (row.get('research') or row.get('rule') == 'research'):
            gate[row.get('research') or 'refused'] += 1
    if reminded or gate:
        yield 'Claude Code, lean set: what came of each rule. Open after most reminders means a likely false rule.'
    for code, count in reminded.most_common():
        yield f'  {code}: reminded {count}, still open after it {still[code]}'
    if gate:
        yield f'  research gate: edits refused {gate["refused"]}, let through by a lookup {gate["lookup"]}, by `Nguồn cũ` {gate["claim"]}'


def main(days=14, wanted=''):
    rows, broken = load(float(days), wanted)
    if not rows:
        return print(f'No hook events in {rules.LOG} for the last {days} days')
    projects = defaultdict(list)
    for row in rows:
        projects[row['project'], row.get('agent')].append(row)
    print(f'{len(rows)} hook events in the last {days} days, {broken} unreadable lines, log: {rules.LOG}')
    for (project, agent), group in projects.items():
        times = sorted(row['ms'] for row in group if 'ms' in row) or [0]
        said = Counter(f'{row.get("decision")}{":" + row["rule"] if row.get("rule") else ""}' for row in group if row.get('decision') not in ('passed', None))
        said.update(f'open at Stop:{code}' for row in group for code in row.get('left') or [])
        print(f'\n{project} [{agent}] {len({row.get("session") for row in group})} sessions, {len(group)} events, '
              f'median {times[len(times) // 2]} ms, max {times[-1]} ms, versions {len({row.get("hook") for row in group})}')
        print('  ' + (', '.join(f'{name} {count}' for name, count in said.most_common()) or 'nothing refused or reminded'))
    print('', *outcomes(rows), sep='\n')
    found = defaultdict(list)
    for row, kind, detail in [*suspects(rows), *unhooked(rows)]:
        found[kind].append((row, detail))
    print('\nSuspects to check by hand:' if found else '\nNo suspects')
    for kind, items in sorted(found.items(), key=lambda item: ORDER.index(item[0])):
        print(f'\n{kind} ({len(items)}): {MEANING[kind]}')
        for row, detail in items[-12:]:
            print(f'  {datetime.fromtimestamp(row["t"] / 1000):%m-%d %H:%M:%S} {Path(row["project"]).name} [{row.get("agent")} {str(row.get("session"))[:8]}] {row["id"]}\n    {detail[:500]}')


MEANING = {
    'CRASH': 'the hook failed, so the call was not checked',
    'CUT': 'the hook was stopped before it finished, perhaps by a timeout, so the call was not checked',
    'NOHOOK': 'the transcript shows a watched call that no hook logged',
    'BLIND': 'the hook ran without the evidence it needs',
    'NOBASE': 'Stop could not compare the code',
    'LATE': 'the edit passed the check before it; the pattern list may need this command',
    'OPEN': 'the agent ended the turn with checks still open; read its last reply for the reason',
    'LOOP': 'the agent was stuck, perhaps on a false refusal',
    'RESENT': 'allowed on the second try; check that the reason was valid',
    'SLOW': 'slow hook',
}
ORDER = [*MEANING]

if __name__ == '__main__':
    main(*sys.argv[1:3])
