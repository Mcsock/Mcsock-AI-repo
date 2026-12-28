import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import claude_hooks as lean
import rule_hooks as rules

HOME = Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex').resolve()
REPO = HERE.parent
if (HERE / 'repo.txt').is_file() and HERE.parent.name == 'mcsock-hooks':
    REPO = Path((HERE / 'repo.txt').read_text(encoding='utf-8'))
rules.AGENT = 'codex'
rules.REPO = REPO
rules.SKILLS = HOME / 'skills'
rules.STATE = HOME / 'mcsock-hooks/state'
rules.SETTINGS = HOME / 'config.toml'
SCRIPTS = ('codex_hooks.py', 'claude_hooks.py', 'rule_hooks.py')
EVENTS = ('SessionStart', 'SubagentStart', 'UserPromptSubmit', 'PreToolUse', 'PostToolUse', 'Stop')
RESEARCH_TOOL = re.compile(r'^mcp__.*(?:web_run|web_?search\w*|(?:query|search)[-_]docs|get[-_]doc|github_+(?:fetch_file|search\w*)'
                           r'|search_(?:code|repositories|issues|pull_requests))$')
BROWSE_TOOL = re.compile(r'^mcp__.*(?:new_page|navigate(?:_page)?|tab_new)$')
WATCH = '^apply_patch$'
MATCHERS = {'PreToolUse': WATCH, 'PostToolUse': '^(?:Bash|apply_patch|read_file)$|^mcp__'}
WEB_FETCH = re.compile(r'(?i)(?:^|[;&|(\n])[ \t]*(?:\$\w+\s*=\s*)?(?:Invoke-WebRequest|Invoke-RestMethod|iwr|irm)\b[^\n;|]*https?://(?!localhost|127\.)')
SEARCH_FAILED = re.compile(r"(?im)^curl: \(\d+\)|^error connecting to|^gh: |^HTTP(?:/[\d.]+)? [45]\d\d\b|: command not found\s*$"
                           r"|^(?:\x1b\[[\d;]*m)*(?:Invoke-WebRequest|Invoke-RestMethod|iwr|irm) ?: "
                           r"|\bThe term '[^'\n]+' is not recognized as|^'[^'\n]+' is not recognized as an internal")
WEB_RECORD = re.compile(r'(?i)web.?search')
HEADER = re.compile(r'^\*\*\* (Add File|Update File|Delete File|Move to): (.+)$', re.M)
STATUS = re.compile(r'(?im)^(?:Process exited with code |Exit code:\s*)(-?\d+)\b')
SHELL_WORD = re.compile(r'''"[^"\n]*"|'[^'\n]*'|[^\s"']+''')
UPSTREAM = 'Vendored upstream files are read-only. Use the upstream sync workflow.'


def success(response):
    if response is None:
        return False
    if isinstance(response, str):
        try:
            response = json.loads(response)
        except ValueError:
            status = STATUS.search(response)
            return int(status[1]) == 0 if status else not response.lower().startswith(('error:', 'failed', 'apply_patch verification failed'))
    if isinstance(response, dict):
        if response.get('isError') or response.get('is_error') or response.get('error') or response.get('success') is False:
            return False
        if response.get('session_id') and response.get('exit_code') is None:
            return False
        for obj in (response, response.get('metadata') or {}):
            if isinstance(obj, dict) and 'exit_code' in obj:
                return obj['exit_code'] == 0
        if isinstance(response.get('output'), str):
            status = STATUS.search(response['output'])
            return not status or int(status[1]) == 0
    if isinstance(response, list):
        return all(success(item['text']) for item in response if isinstance(item, dict) and 'text' in item)
    return True


def output_text(response):
    if isinstance(response, dict):
        response = response.get('output')
    if isinstance(response, list):
        return '\n'.join(str(item.get('text', '')) for item in response if isinstance(item, dict))
    return response if isinstance(response, str) else ''


def evidence(session):
    return rules.mark(session, 'evidence').with_suffix('.jsonl')


def keep(session, kind, **row):
    rules.STATE.mkdir(parents=True, exist_ok=True)
    rules.append(evidence(session), {'t': time.time_ns(), 'kind': kind, **row})


def kept(session, kind):
    for path in evidence(session).parent.glob(evidence(session).stem + '*.jsonl'):
        for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
            row = json.loads(line)
            if row['kind'] == kind:
                yield row


def records(log):
    with open(log, 'rb') as file:
        for line in file:
            if b'"session_meta"' not in line and b'item_completed' not in line and not re.search(rb'(?i)web.?search', line):
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and isinstance(row.get('payload'), dict):
                yield rules.moment(line), row


def transcript(data):
    log = data.get('transcript_path')
    return rules.once(Path(log), read_transcript) if isinstance(log, str) and Path(log).is_file() else (None, [], [])


def read_transcript(log):
    known, odd, found, said = False, False, [], []
    for when, row in records(log):
        payload = row['payload']
        item = payload.get('item') if isinstance(payload.get('item'), dict) else {}
        known = known or row.get('type') == 'session_meta'
        if payload.get('type') == 'item_completed' and item.get('type') == 'AgentMessage':
            said.append((when, ' '.join(str(part.get('text', '')) for part in item.get('content') or [] if isinstance(part, dict))))
        elif WEB_RECORD.search(f'{payload.get("type")} {payload.get("kind")} {item.get("type")} {item.get("kind")}') and payload.get('type') != 'item_started':
            exact = payload.get('type') == 'item_completed' and item.get('type') == 'Extension' and item.get('kind') == 'web.search'
            if not exact or not isinstance(item.get('results'), list):
                odd = True
            elif item['results']:
                found.append((when, json.dumps(item, ensure_ascii=False)))
    return known and not odd, found, said


def researched(data, since, read=transcript):
    looked = [(row['t'], row['text']) for row in kept(data['session_id'], 'research')]
    if any(when >= since for when, _ in looked):
        return 'lookup'
    known, found, said = read(data)
    if any(when >= since for when, _ in found):
        return 'lookup'
    earlier = [rules.plain_path(text.replace('\\\\', '/')) for _, text in looked + found]
    for when, text in said:
        for claim in lean.CLAIM.findall(text) if when >= since else ():
            for source in lean.SOURCE.findall(claim):
                source = rules.plain_path(source.rstrip('.,:'))
                if len(source) > 5 and any(source in text for text in earlier):
                    return 'claim'
    if not known:
        rules.FACTS['blind'] = 'no readable transcript'
        return 'unknown'


def blind(data, read=transcript):
    if not read(data)[0]:
        rules.FACTS['blind'] = 'no readable transcript'
        return 'unknown'


def opened(data, name):
    return any(rules.same(name, row['skill']) for row in kept(data['session_id'], 'load'))


def loaded(data, skill):
    return 'load' if opened(data, skill) else lean.blind(data)


def used(data, item, since):
    return any(opened(data, name) for name in (item['name'], item.get('skill'), item['file'], *item.get('family', ())) if name) or any(row['name'] == item['name'] and row['t'] >= since for row in kept(data['session_id'], 'named'))


def code_loads(data):
    rows = [row for kind in ('load', 'compact') for row in kept(data['session_id'], kind) if row.get('child', '') == (data.get('agent_id') or '')]
    return sorted((row['t'], row.get('skill', '')) for row in rows)


def periods(data):
    times = {}
    for row in kept(data['session_id'], 'child'):
        times.setdefault(row['child'], []).append(row['t'])
    return [(min(found), max(found) + 10**9) for found in times.values()]


def skill_paths(given):
    words = [str(given['file_path'])] if 'file_path' in given else [word.strip('"\'') for word in SHELL_WORD.findall(str(given.get('command') or ''))]
    return [word.replace('\\', '/') for word in words if word.endswith(('/SKILL.md', '\\SKILL.md'))]


def shown_skills(data, given, shown):
    files = {skill: rules.SKILLS / skill / 'SKILL.md' for skill in (*rules.CODE_SKILLS, *rules.DOCUMENT_SKILLS)}
    files.update({item['name']: Path(item['file']) for item in lean.load(data['session_id']).get('named') or [] if item['file']})
    files.update({path.as_posix(): path for path in rules.tables().values() if path and path.name in str(given)})
    for word in skill_paths(given):
        path = rules.resolve(word, data['cwd'])
        files.setdefault(path.parent.name, path)
    return [name for name, path in files.items() if (text := rules.plain(rules.file_text(path))) and text in shown]


def operated(item, tool, given):
    folder = f'/{item["name"]}/'.lower()
    return rules.operated(item, tool, given) or 'plugin' in item['kinds'] and any(folder in path.lower().partition('/plugins')[2] for path in skill_paths(given))


def test_time(data, since):
    tested = 0
    for row in sorted(kept(data['session_id'], 'test'), key=lambda row: row['t']):
        tested = row['t'] if row['ok'] else 0
    return tested


def tool_calls(data, tool, since):
    return [(row['t'], row['ran']) for row in kept(data['session_id'], 'tool') if row['name'] == tool and row['t'] >= since]


def looked_up(tool, given, cwd, output):
    if tool in ('Bash', 'Read'):
        return bool(tool == 'Bash' and WEB_FETCH.search(given.get('command', ''))) or lean.looked_up(tool, given, cwd, output)
    return bool(RESEARCH_TOOL.search(tool) or BROWSE_TOOL.search(tool) and rules.outside(given))


def after(data):
    tool, given, response = data['tool_name'], data.get('tool_input') or {}, data.get('tool_response')
    if tool == 'read_file':
        tool, given = 'Read', {'file_path': str(given.get('path') or given.get('file_path') or '')}
    output, ok = output_text(response), success(response)
    tested = rules.test_result(given.get('command', ''), output, ok) if tool == 'Bash' else None
    if tested is not None:
        keep(data['session_id'], 'test', ok=tested)
    for name in rules.TOOLS if tool == 'Bash' else ():
        if ran := rules.tool_run(name, given.get('command', ''), output):
            keep(data['session_id'], 'tool', name=name, ran=ran)
    words = ' '.join(word for word in output[:50_000].split() if len(word) < 500)
    found = ok and not SEARCH_FAILED.search(output) and looked_up(tool, given, data['cwd'], words)
    if found:
        sources = ' '.join(dict.fromkeys(lean.SOURCE.findall(words)))[:4000]
        keep(data['session_id'], 'research', text=rules.hide(f'{json.dumps(given, ensure_ascii=False)} {sources}'))
    shown = rules.plain(output) if ok and tool in ('Bash', 'Read') else ''
    for skill in shown_skills(data, given, shown) if shown else ():
        keep(data['session_id'], 'load', skill=skill, child=data.get('agent_id') or '')
    for item in (lean.load(data['session_id']).get('named') or []) if ok else ():
        if operated(item, tool, given):
            keep(data['session_id'], 'named', name=item['name'])
    rules.FACTS.update(ok=ok, tested=tested, **({'research': 'recorded'} if found else {}))


def edits(data):
    if data['tool_name'] != 'apply_patch':
        return [data['tool_input']]
    found, old, new, changes, near = [], [], [], [], []
    for line in str((data.get('tool_input') or {}).get('command', '')).replace('\r\n', '\n').split('\n'):
        if header := HEADER.match(line):
            old, new, changes, near = [], [], [], []
            if header[1] == 'Move to' and found:
                found[-1][3] = True
            found.append([header[2], old, new, header[1] == 'Delete File', changes])
        elif line[:1] in (' ', '-', '+'):
            for side in (old, new) if line[0] == ' ' else (old,) if line[0] == '-' else (new,):
                side.append(line[1:])
        if line[:1] in ('-', '+'):
            if near is not None:
                changes.append(([*near[-3:]], [*near[-3:]]))
                near = None
            changes[-1][line[0] == '+'].append(line[1:])
        elif line[:1] in (' ', '@'):
            near = [*(near or []), line[1:]]
    return [{'file_path': name, 'old_string': '\n'.join(old), 'new_string': '\n'.join(new), 'gone': gone,
             'changes': [('\n'.join(before), '\n'.join(after)) for before, after in changes]} for name, old, new, gone, changes in found]


def deny(reason):
    return {'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny', 'permissionDecisionReason': reason}}


def before(data):
    changes = edits(data)
    if any(rules.upstream(rules.resolve(given['file_path'], data['cwd'])) for given in changes):
        rules.FACTS['rule'] = 'upstream'
        return deny(UPSTREAM)
    return lean.gate(data, changes)


def stop(data):
    said = lean.stop(data)
    text = ((said or {}).get('hookSpecificOutput') or {}).get('additionalContext')
    return {'decision': 'block', 'reason': text} if text else said


def seen(data):
    if data.get('agent_id'):
        keep(data['session_id'], 'child', child=data['agent_id'])


def handle(data):
    event = data['hook_event_name']
    seen(data)
    if event == 'SessionStart' and data.get('source') == 'compact':
        keep(data['session_id'], 'compact')
    if event == 'UserPromptSubmit' and data.get('agent_id'):
        return None
    return {'SessionStart': lean.start, 'SubagentStart': lean.agent, 'UserPromptSubmit': lean.prompt,
            'PreToolUse': before, 'PostToolUse': after, 'Stop': stop}[event](data)


def adopt(read=transcript):
    lean.logs = lambda data: [data]
    lean.researched = lambda data, since: researched(data, since, read)
    lean.blind = lambda data: blind(data, read)
    lean.replies = lambda data, since: [text for when, text in read(data)[2] if when >= since]
    lean.loaded, lean.used, lean.code_loads, lean.periods, lean.test_time, lean.tool_calls = loaded, used, code_loads, periods, test_time, tool_calls
    lean.HOW = 'Read all of {file} with one command (a shortened output does not count)'


def configure(install):
    target = HOME / 'hooks.json'
    original = target.read_bytes() if target.exists() else None
    config = json.loads(original) if original is not None else {}
    hooks = config.setdefault('hooks', {})
    group_command = ''
    if install:
        import py_compile
        files = {name: (HERE / name).read_bytes() for name in SCRIPTS}
        files['repo.txt'] = str(REPO).encode()
        version = hashlib.sha256(b'\0'.join(files.values())).hexdigest()[:16]
        folder = HOME / 'mcsock-hooks' / version
        folder.mkdir(parents=True, exist_ok=True)
        for name, content in files.items():
            path = folder / name
            if path.exists():
                if path.read_bytes() != content:
                    raise ValueError(f'Unexpected file at {path}')
            else:
                path.write_bytes(content)
        for name in SCRIPTS[1:]:
            py_compile.compile(str(folder / name))
        python = Path(sys.executable).as_posix()
        executable = f'"{python}"' if ' ' in python else python
        group_command = f'{executable} -I -B -X utf8 "{(folder / "codex_hooks.py").as_posix()}" run'
    for event in EVENTS:
        groups = hooks.get(event, [])
        for group in list(groups):
            items = group['hooks']
            kept = [item for item in items if not re.search(r'/mcsock-hooks/[0-9a-f]{16}/codex_hooks\.py" run$', item.get('command', ''))]
            if len(kept) != len(items):
                if kept:
                    group['hooks'] = kept
                else:
                    groups.remove(group)
        if install:
            group = {'hooks': [{'type': 'command', 'command': group_command, 'timeout': 60 if event == 'Stop' else 30}]}
            if event in MATCHERS:
                group['matcher'] = MATCHERS[event]
            groups.append(group)
        if groups:
            hooks[event] = groups
        else:
            hooks.pop(event, None)
    if not install and original is None:
        return
    content = (json.dumps(config, indent=2, ensure_ascii=False) + '\n').encode()
    if content == original or not install and json.loads(original) == config:
        print('No changes')
        return
    if original is not None:
        backup = HOME / f'hooks.json.{time.time_ns()}.bak'
        backup.write_bytes(original)
        print('Backup:', backup)
    rules.replace_file(target, original, content)
    print('Updated:', target)
    if install:
        print(f'Review {", ".join(EVENTS)} with /hooks in Codex.')


if __name__ == '__main__':
    if sys.argv[1:] == ['run']:
        adopt()
        print(json.dumps(rules.answer('codex', lambda given: rules.logged('codex', given.get('hook_event_name'), given, lambda: handle(given), HERE.name), version=HERE.name) or {}))
    elif sys.argv[1:] in (['install'], ['uninstall']):
        configure(sys.argv[1] == 'install')
    else:
        sys.exit('Expected install, uninstall or run')
