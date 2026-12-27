import json
from pathlib import Path
import re
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rule_hooks as rules

WATCHED = '^(Edit|Write|NotebookEdit)$'
READERS = re.compile(r'^(?:Explore|Plan|web-fetch|claude-code-guide|statusline-setup)$|rescue')
AUTOMATIC = re.compile(r'\s*<(?!cross-session)[a-z]')
READER = re.compile(r'(?i)(?:^|[;&|(\n])[ \t]*(?:cat|sed|head|tail|rg|grep|Get-Content|gc|Select-String)\s+([^\n;|]+)')
LIBRARY = re.compile(rules.LIBRARY.pattern + r'|[\\/](?:(?:mini|ana)conda|miniforge)\d*[\\/](?:envs[\\/][^\\/]+[\\/])?lib[\\/]', re.I)
CLONE = re.compile(rules.CALL + r'(?:gh(?:\.exe)?\s+repo\s+(?:view|clone)|git\s+clone)\s')
CLAIM = re.compile(r'(?i)(?:nguồn cũ|prior source)\W{0,4}:?([^\n]+)')
SOURCE = re.compile(r'''https?://[^\s)>\]`"'*]+|[\w.:~@-]*[\\/][\w.\\/:@-]+''')
CLOSING = {'`Nguồn:` (what was reused or checked, and from where)': re.compile(r'(?i)\b(?:nguồn(?: cũ)?|sources?)\W{0,4}(?::|\n)'),
           '`Edge case:` (which ones are known, and which test covers them)': re.compile(r'(?i)\bedge[ -]?cases?\W{0,4}(?::|\n)')}
LIMIT = 9_500
WHERE = ('installed library source or a repo already on this computer, Context7 or official docs, GitHub repos and issues (`gh search`), '
         'then Stack Overflow or other community sources')
STEPS = f'''The user's standing rules for code work. Hooks check them.
- Research before code: look for something to reuse and for known edge cases first. Order, stop when it is enough: this project's own code, {WHERE}. Check the license before copying code.
- Edits of code files are refused until something outside this project's own code was looked up for the request. If the request only continues earlier work, write a line `Nguồn cũ: <link or file you looked up in this session>` before the edit instead.
- After the last code change run the targeted tests. End the reply with `Nguồn:` (what was reused, from where) and `Edge case:` (which ones are known, which test covers them).
- No comments or docstrings in code. Put ponytail's `shortcut:` notes in the reply.'''


def load(session):
    try:
        return json.loads(rules.mark(session, 'turn').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def save(session, turn):
    rules.STATE.mkdir(parents=True, exist_ok=True)
    rules.mark(session, 'turn').write_text(json.dumps(turn), encoding='utf-8')


def context(event, text):
    return {'hookSpecificOutput': {'hookEventName': event, 'additionalContext': text}}


def skill_texts():
    found = {}
    for skill in rules.CODE_SKILLS:
        if rules.installed(skill):
            text = (rules.SKILLS / skill / 'SKILL.md').read_text(encoding='utf-8', errors='replace')
            found[skill] = re.sub(r'\A\ufeff?---\n.*?\n---\n', '', text, flags=re.S).strip()
    return found


def with_skills(text):
    skills = skill_texts()
    if absent := [skill for skill in rules.CODE_SKILLS if skill not in skills]:
        text += f'\n- Not installed on this computer: {", ".join(absent)}. Tell the user once.'
    if not skills:
        return text
    names = ' and '.join(skills)
    whole = f'{text}\n\nThe skills {names} are loaded below. Follow them for all code work; do not load them again.\n\n' + '\n\n'.join(skills.values())
    return whole if len(whole) <= LIMIT else f'{text}\n- Load the skills {names} before the first code edit.'


def notes(cwd):
    found, feature = [], rules.spec(cwd)
    if (cwd / 'PROGRESS.md').is_file():
        found.append('PROGRESS.md holds the last checkpoint. Read its end if the next step is unclear.')
    if feature and rules.open_tasks(feature):
        found.append(rules.spec_note(feature))
    root = rules.project_root(cwd)
    if root and (root / 'graphify-out/graph.json').is_file():
        found.append('This project has a graphify graph: run `graphify query "<question>"` before broad searches.')
    if doc := rules.design_doc(cwd):
        found.append(f'{doc} holds the design rules of this project. Read it before changing how something looks.')
    return ''.join(f'\n- {note}' for note in found)


def start(data):
    rules.clean_state()
    text = STEPS + notes(Path(data.get('cwd') or '.').resolve())
    return context('SessionStart', text if data.get('source') in ('resume', 'fork') else with_skills(text))


def agent(data):
    rules.FACTS['kind'] = str(data.get('agent_type'))
    if not READERS.search(str(data.get('agent_type'))):
        return context('SubagentStart', with_skills(STEPS))


def snapshot(cwd):
    begun, root = time.time_ns(), rules.git_root(Path(cwd or '.').resolve())
    state = rules.work_state(root) if root else None
    rules.FACTS['snapshot'] = 'no repo' if not root else 'new' if state else 'failed'
    files, code = {}, 0
    for name in state[1] if state else ():
        path, watched = root / name, rules.watched(root, name)
        code += watched
        comments = [rules.digest(line) for line in rules.file_comments(path).elements()] if watched and code <= 40 else None
        files[name] = [rules.stamp(path), comments, rules.digest(rules.file_text(path)) if watched else None]
    return {'root': str(root) if state else None, 'head': state[0] if state else '', 'time': begun - 20_000_000, 'files': files}


def prompt(data):
    session, now = data.get('session_id'), time.time_ns()
    turn = load(session)
    automatic = turn and AUTOMATIC.match(str(data.get('prompt')))
    if turn.get('open') and (automatic or not turn.get('told')):
        return
    save(session, {**snapshot(data.get('cwd')), 'open': True, 'since': turn['since'] if automatic else now})


def reference(word, cwd):
    word = word.strip('"\'')
    if not re.search(r'[\\/]', word):
        return False
    try:
        path = rules.resolve(word, cwd)
    except (OSError, RuntimeError, ValueError):
        return False
    return path.name.lower() != 'skill.md' and bool(LIBRARY.search(f'{path}/') or rules.upstream(path / 'x'))


def looked_up(name, given, cwd, text):
    if rules.does(name, given, 'research'):
        return True
    words = [str(given.get('file_path') or given.get('path') or '')] if name in ('Read', 'Grep') else []
    if name in ('Bash', 'PowerShell'):
        command = rules.HEREDOC.sub('', str(given.get('command', '')))
        if CLONE.search(command):
            return True
        words = [word for hit in READER.finditer(command) for word in hit[1].split()]
        if any(word.strip('"\'').startswith('$') for word in words):
            words += SOURCE.findall(text)
    return any(reference(word, cwd) for word in words)


def logs(data):
    main = Path(data.get('transcript_path') or '')
    return [main, *(main.with_suffix('') / 'subagents').glob('*.jsonl')] if main.is_file() else []


def claims(log, since):
    with log.open('rb') as file:
        for line in file:
            if b'"assistant"' in line and b'"text"' in line and rules.moment(line) >= since:
                for block in json.loads(line)['message']['content']:
                    for claim in CLAIM.findall(block.get('text') or ''):
                        yield from (found.rstrip('.,:') for found in SOURCE.findall(claim))


def researched(data, since):
    earlier = []
    for log in logs(data):
        for name, given, cwd, _, text, when, _ in rules.finished_calls(log):
            if looked_up(str(name), given, cwd, text):
                if when >= since:
                    return 'lookup'
                earlier.append(rules.plain_path(json.dumps(given, ensure_ascii=False).replace('\\\\', '/') + text))
    return 'claim' if any(len(source) > 5 and rules.plain_path(source) in text
                          for log in logs(data) for source in claims(log, since) for text in earlier) else None


def pre(data):
    given = data.get('tool_input') or {}
    name = given.get('file_path') or given.get('notebook_path')
    path = rules.resolve(name, data.get('cwd')) if name else None
    if not path or not rules.is_code(path) or rules.upstream(path):
        return
    rules.FACTS['code'] = [path]
    session = data.get('session_id')
    since = load(session).get('since', 0)
    passed = rules.mark(session, f'researched|{since}')
    if passed.exists():
        return
    if not logs(data):
        rules.FACTS['blind'] = 'no transcript'
        return
    for wait in (0, 0.5):
        time.sleep(wait)
        if found := researched(data, since):
            rules.FACTS['research'] = found
            return rules.set_mark(passed)
    rules.FACTS.update(rule='research', missing=['research'])
    return {'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny', 'permissionDecisionReason': (
        'Research comes before code, and nothing was looked up for this request yet. The same call stays refused until it is done. '
        f'Find something to reuse and the known edge cases in {WHERE}. If this request only continues earlier work, write a line '
        '`Nguồn cũ: <link or file>` that names a source you looked up earlier in this session, then send the edit again.')}}


def test_time(data, since):
    calls = [call for log in logs(data) for call in rules.finished_calls(log, True) if call[5] >= since]
    tested = 0
    for name, given, _, _, text, when, ok in sorted(calls, key=lambda call: call[5]):
        command = given.get('command', '') if name in ('Bash', 'PowerShell') else ''
        result = rules.test_result(command, text, ok) if ok or text.startswith('Exit code') else None
        if result is not None:
            tested = when if result else 0
    return tested


def check_links():
    script = rules.REPO / 'scripts/check-icm.ps1'
    try:
        done = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(script)],
                              capture_output=True, text=True, errors='replace', timeout=rules.time_left(20))
    except (OSError, subprocess.TimeoutExpired) as error:
        return f'scripts/check-icm.ps1 could not run: {error}'
    lines = [line for line in (done.stdout + done.stderr).splitlines() if line and '[PASS]' not in line]
    return 'scripts/check-icm.ps1 failed:\n' + '\n'.join(lines[-8:])[:1200] if done.returncode else None


def open_problems(data, root, turn, state):
    left, session = {}, data.get('session_id')
    code = rules.changed_code(root, turn, state)
    others = [name for name in state[1] if not rules.watched(root, name) and (turn['files'].get(name) or [0])[0] != rules.stamp(root / name)]
    foreign = [name for name in others if rules.upstream(root / name)]
    rules.FACTS['files'] = [*code, *others][:60]
    if code:
        tested = test_time(data, turn['since']) >= max(when for when, _ in code.values())
        rules.FACTS['tested'] = tested
        if not tested:
            left['tests'] = 'no test run is seen to pass after the last code change: run the targeted tests and show their result'
        if found := rules.added_comments(session, root, turn, code):
            left['comments'] = (f'{len(found)} new comments or docstrings: {"; ".join(line[:60] for line in found[:3])}. '
                                'Remove them unless the user asked for them or the runtime needs them')
        if not researched(data, turn['since']):
            left['research'] = ('the code was changed without research: look for a reference now and correct the code, or name the earlier source '
                                'in a line `Nguồn cũ: <link or file>`')
        said = data.get('last_assistant_message')
        if lacking := [words for words, pattern in CLOSING.items() if said is not None and not pattern.search(said)]:
            left['source'] = f'the final reply lacks {" and ".join(lacking)}'
    if foreign:
        left['upstream'] = (f'{len(foreign)} files changed in vendored upstream folders: {", ".join(foreign[:5])}. Undo only your own change; '
                            'leave what the user or an upstream sync did')
    if root == rules.REPO and any(Path(name).suffix in ('.md', '.json') and name not in foreign for name in others) and (failed := check_links()):
        left['links'] = failed
    return left, [*code][:6]


def testing(data):
    return any(isinstance(value, str) and rules.ran_tests(value) for task in data.get('background_tasks') or [] if isinstance(task, dict) for value in task.values())


def stop(data):
    session, turn = data.get('session_id'), load(data.get('session_id'))
    if not turn.get('open'):
        if not turn:
            rules.FACTS['git'] = 'no snapshot'
        return
    closed, root = {'open': False, 'since': turn['since']}, Path(turn['root']) if turn['root'] else None
    if not root:
        rules.FACTS['git'] = 'no repo'
        return save(session, closed)
    state = rules.work_state(root)
    rules.FACTS['git'] = 'ok' if state else 'failed'
    if not state:
        save(session, closed)
        return {'systemMessage': 'Rule hook: git status failed, so the changes of this turn were not checked.'}
    left, code = open_problems(data, root, turn, state)
    rules.FACTS['left'] = [*left]
    told = turn.get('told') or data.get('stop_hook_active')
    if 'tests' in left and not told and testing(data):
        rules.FACTS['dropped'] = 'tests still running'
        return
    if not left or told:
        if left:
            rules.FACTS['dropped'] = 'reminded before'
        return save(session, closed)
    save(session, {**turn, 'told': True})
    rules.FACTS['decision'] = 'reminded'
    return context('Stop', f'Checks before the turn ends{f", code changed: {chr(44).join(code)}" if code else ""}. Still open:\n'
                   + '\n'.join(f'- {text}' for text in left.values())
                   + '\nDo it now, or say in the reply why it does not apply. This reminder comes once.')


EVENTS = {'start': ('SessionStart', start, None, 20), 'agent': ('SubagentStart', agent, None, 20), 'prompt': ('UserPromptSubmit', prompt, None, 20),
          'pre': ('PreToolUse', pre, WATCHED, 20), 'stop': ('Stop', stop, None, 60)}


def mine(item):
    return any('__import__("claude_hooks")' in str(value) for value in item.get('args') or [])


def wanted():
    script, python, groups = Path(__file__).resolve().as_posix(), Path(sys.executable).as_posix(), {}
    boot = rules.BOOT.replace('"rule_hooks"', '"claude_hooks"')
    for mode, (event, _, matcher, seconds) in EVENTS.items():
        group = {'hooks': [{'type': 'command', 'command': python, 'args': ['-I', '-S', '-c', boot, script, mode], 'timeout': seconds}]}
        groups[event] = {'matcher': matcher, **group} if matcher else group
    return groups


def read_settings():
    target = rules.SETTINGS.resolve()
    original = target.read_bytes() if target.exists() else None
    return target, original, json.loads(original.decode('utf-8-sig')) if original is not None else {}


def configure(add):
    target, original, settings = read_settings()
    hooks = {}
    for event, groups in settings.pop('hooks', {}).items():
        kept = [{**group, 'hooks': [item for item in group['hooks'] if not (mine(item) or rules.ours(item))]} for group in groups]
        if kept := [group for group in kept if group['hooks']]:
            hooks[event] = kept
    for event, group in wanted().items() if add else ():
        hooks.setdefault(event, []).append(group)
    if hooks:
        settings['hooks'] = hooks
    target.parent.mkdir(parents=True, exist_ok=True)
    if original is not None:
        backup = rules.SETTINGS.with_name(f'settings.json.{time.time_ns()}.bak')
        backup.write_bytes(original)
        print(f'backup: {backup}')
    rules.replace_file(target, original, (json.dumps(settings, indent=2, ensure_ascii=False) + '\n').encode())
    print(f'{"installed in" if add else "removed from"} {rules.SETTINGS}')


def check():
    settings = read_settings()[2]
    if settings.get('disableAllHooks'):
        sys.exit(f'disableAllHooks in {rules.SETTINGS} turns every hook off')
    found = [(event, group) for event, groups in settings.get('hooks', {}).items() for group in groups
             if any(mine(item) or rules.ours(item) for item in group['hooks'])]
    if sorted(found, key=str) != sorted(wanted().items(), key=str):
        sys.exit(f'{rules.SETTINGS} runs an older or different version: run python scripts/claude_hooks.py install')
    print('the installed hooks match the source')


def main(mode):
    if mode in ('install', 'uninstall'):
        return configure(mode == 'install')
    if mode == 'check':
        return check()
    event, work = EVENTS[mode][:2]
    version = rules.digest(''.join(Path(module).read_text(encoding='utf-8') for module in (__file__, rules.__file__)))
    out = rules.answer('claude', lambda data: rules.logged('claude', event, data, lambda: work(data), version), event, version)
    if out:
        print(json.dumps(out))


if __name__ == '__main__':
    main(sys.argv[1])
