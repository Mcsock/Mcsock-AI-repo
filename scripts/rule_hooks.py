import ast
from collections import Counter
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import tokenize

REPO = Path(__file__).resolve().parent.parent
SKILLS = Path.home() / '.claude/skills'
STATE = Path.home() / '.local/state/mcsock-agent/hooks'
SETTINGS = Path.home() / '.claude/settings.json'
SHELVES = ('skills', 'design', 'mcp-servers', 'tools')
CODE_SKILLS = ('karpathy-guidelines', 'ponytail')
LARGE = 50
LARGE_LINES = 5_000
SLASH = {'js', 'mjs', 'cjs', 'jsx', 'ts', 'tsx', 'go', 'rs', 'java', 'kt', 'c', 'h', 'cpp', 'hpp', 'cs', 'swift', 'php'}
HASH = {'ps1', 'psm1', 'sh', 'bash', 'rb'}
CODE = SLASH | HASH | {'py', 'css', 'scss', 'html', 'vue', 'svelte', 'lua', 'sql'}

EXT = '(?:' + '|'.join(sorted(CODE, key=len, reverse=True)) + r')(?![\w.])'
TARGET = rf'''("[^"\n]*\.{EXT}"|'[^'\n]*\.{EXT}'|[^\s'"|;&<>()]+\.{EXT})'''
SHELL_WRITES = [re.compile(pattern + TARGET, re.I) for pattern in (
    r'(?<![\d&=-])>>?\s*', r'\btee\s+(?:-a\s+)?', r'\bsed\s[^|;&\n]*?-i[^|;&\n]*?\s',
    r'\b(?:Set-Content|Add-Content|Out-File)\b[^|;\n]*?\s')]
SCRIPT_WRITE = re.compile(r'''\.write_(?:text|bytes)\(|\bopen\([^)\n]*,\s*['"][wa]|WriteAllText\(|writeFileSync\(''')
NAMED_CODE = re.compile(TARGET, re.I)

KEEP_HASH = re.compile(r'#(?:!|\s*(?:type:|noqa|pragma|pylint:|mypy:|ruff:|fmt:|isort:|nosec|-\*-|requires\b|shellcheck|region|endregion))', re.I)
KEEP_SLASH = re.compile(r'//\s*(?:@ts-|eslint|prettier|biome|go:|nolint|#|/\s*<reference)|/\*[*!]?\s*(?:eslint|@|webpack|istanbul|global)', re.I)
HEREDOC = re.compile(r"""<<-?\s*(['"]?)(\w+)\1([^\n]*)\n.*?^\s*\2[ \t]*$""", re.S | re.M)
ASSIGN = re.compile(r"""(?:^|[;&\s])(?:export\s+|\$)?(\w+)\s*=\s*("[^"\n]*"|'[^'\n]*'|[^\s;&]+)""")
MOVE = re.compile(r"""(?:^|[;&(\n])\s*(?:cd|Set-Location)\s+("[^"\n]*"|'[^'\n]*'|[^\s;&]+)""")
CALL = r'(?:^|[;&|(\n])\s*(?:\S*/)?'
SEARCH = re.compile(CALL + r'''(?:gh\s+search|gh\s+api\s+\S*(?:search|repos)|yt-dlp|opencli|mcporter|(?:npx\s+)?ctx7
    |agent-reach(?:\.exe)?\s+(?!doctor|install|-)|curl\s[^\n;|]*https?://(?!localhost|127\.))'''.replace('\n    ', ''))
GRAPH = re.compile(CALL + r'graphify(?:\.exe)?\s+(?!update|extract|install|hook|-)\w')
OUTSIDE = re.compile(r'https?://(?!localhost|127\.|\[::1\])')
LIBRARY = re.compile(r'[\\/](?:site-packages|node_modules|c?python[\w.-]*[\\/]lib|lib[\\/]python[\d.]+)[\\/]', re.I)
INLINE_SCRIPT = re.compile(r'(?ms)^# /// \w+$.*?^# ///$')


def mark(session, key):
    name = hashlib.sha256(f'{session}|{key}'.encode()).hexdigest()[:32]
    return STATE / name


def set_mark(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()


def finished_calls(log):
    watch, waiting = [b'"tool_use"', b'<command-name>'], {}
    with log.open('rb') as file:
        for line in file:
            if not any(word in line for word in watch):
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            message = row.get('message') if isinstance(row, dict) else None
            content = message.get('content') if isinstance(message, dict) else None
            if isinstance(content, str):
                typed = re.match(r'\s*<command-name>/?([\w:.-]+)', content)
                if typed and row.get('type') == 'user':
                    yield 'Skill', {'skill': typed[1]}, row.get('cwd')
            for block in content if isinstance(content, list) else []:
                kind = block.get('type') if isinstance(block, dict) else None
                if kind == 'tool_use':
                    waiting[block.get('id')] = block.get('name'), block.get('input') or {}, row.get('cwd')
                    watch.append(str(block.get('id')).encode())
                elif kind == 'tool_result' and block.get('tool_use_id') in waiting:
                    call = waiting.pop(block['tool_use_id'])
                    watch.remove(block['tool_use_id'].encode())
                    if not block.get('is_error'):
                        yield call


def does(name, given, need):
    name, text = str(name), json.dumps(given, ensure_ascii=False).replace('\\\\', '/')
    skill = str(given.get('skill', '')).split(':')[-1] if name == 'Skill' else ''
    command = HEREDOC.sub('', given.get('command', '')) if name in ('Bash', 'PowerShell') else ''
    if need == 'research':
        return bool(re.search(r'^Web(Search|Fetch)$|__(query-docs|search_docs|get_doc)$', name) or SEARCH.search(command)
                    or name == 'Agent' and given.get('subagent_type') == 'web-fetch'
                    or name in ('Read', 'Grep') and LIBRARY.search(str(given.get('file_path') or given.get('path')))
                    or re.search('browser|chrome', name, re.I) and OUTSIDE.search(text))
    if need == 'graphify':
        return skill == need or bool(GRAPH.search(command))
    if need.startswith('spec:'):
        return skill.startswith('speckit') or bool(re.search(re.escape(need[5:]) + r'/(spec|plan|tasks)\.md', text))
    return skill == need or name == 'Read' and f'/{need}/SKILL.md' in text


def missing(data, needs):
    main, agent = Path(data.get('transcript_path') or ''), data.get('agent_id')
    log = main.with_suffix('') / 'subagents' / f'agent-{agent}.jsonl' if agent else main
    if not log.is_file():
        return []
    seen = {need: mark(data.get('session_id'), f'{agent}|{need}') for need in needs}
    left = [need for need in needs if not seen[need].exists()]
    for source in dict.fromkeys((log, main)):
        if not left or not source.is_file():
            break
        shared = [need for need in left if source == log or need not in CODE_SKILLS]
        for name, given, _ in finished_calls(source):
            for need in [need for need in shared if does(name, given, need)]:
                set_mark(seen[need])
                shared.remove(need)
                left.remove(need)
    return left


def installed(skill):
    return (SKILLS / skill / 'SKILL.md').is_file()


def above(path, name):
    return next((folder for folder in (path, *path.parents) if (folder / name).exists()), None)


def project_root(path):
    root = next((root for name in ('.git', 'graphify-out', '.specify', 'README.md') if (root := above(path, name))), None)
    return None if root and Path.home().is_relative_to(root) else root


def code_files(root):
    command = ['git', 'ls-files', '-z']
    if not above(root, '.git'):
        empty = STATE / 'empty.git'
        if not empty.exists():
            subprocess.run(['git', 'init', '-q', '--bare', str(empty)], capture_output=True)
        command = ['git', f'--git-dir={empty}', '--work-tree=.', 'ls-files', '-z', '-o', '--exclude-standard',
                   '-x', '.*', '-x', 'node_modules', '-x', 'venv']
    listing = subprocess.run(command, cwd=root, capture_output=True, text=True, encoding='utf-8')
    return [root / name for name in listing.stdout.split('\0')
            if Path(name).suffix[1:].lower() in CODE and not upstream(root / name)]


def many_lines(files):
    total = 0
    for file in files:
        try:
            total += file.read_bytes().count(b'\n') if file.stat().st_size < 1_000_000 else 0
        except OSError:
            continue
        if total >= LARGE_LINES:
            return True
    return False


def large(path, session):
    root = project_root(path)
    if not root or not installed('graphify'):
        return None
    ask = 'run `graphify query "<question>"` before broad searches'
    if (root / 'graphify-out/graph.json').is_file():
        return f'this project has a graphify graph: {ask}'
    small = mark(session, f'small|{root}')
    if small.exists():
        return None
    files = code_files(root)
    if len(files) < LARGE and not many_lines(files):
        set_mark(small)
        return None
    return f'large project ({len(files)} code files): build the graph with `graphify update .` (no LLM), then {ask}'


def spec(path):
    root = above(path, '.specify')
    if not root:
        return None
    try:
        state = json.loads((root / '.specify/feature.json').read_text(encoding='utf-8-sig'))['feature_directory']
    except (OSError, ValueError, KeyError, TypeError):
        state = None
    chosen = os.environ.get('SPECIFY_FEATURE_DIRECTORY') or state
    if chosen:
        return root / chosen
    return max((folder for folder in (root / 'specs').glob('*/')), key=lambda folder: folder.stat().st_mtime, default=None)


def open_tasks(feature):
    tasks = feature / 'tasks.md'
    return len(re.findall(r'(?m)^\s*[-*] \[ \]', tasks.read_text(encoding='utf-8', errors='replace'))) if tasks.is_file() else 0


def spec_note(feature):
    return (f'Spec Kit is in use, feature {feature.name}, {open_tasks(feature)} open tasks: read its spec.md, plan.md '
            'or tasks.md before coding and tick finished tasks in tasks.md')


def resolve(raw, cwd):
    raw = re.sub(r'^/([a-zA-Z])(?=/|$)', r'\1:', raw.strip('\'"'))
    raw = re.sub(r'^/tmp(?=/|$)', lambda _: tempfile.gettempdir(), raw)
    return (Path(cwd or '.') / Path(raw).expanduser()).resolve()


def expand(text, known):
    return re.sub(r'\$\{?(\w+)\}?', lambda match: known.get(match[1], match[0]), text)


def shell_writes(command, cwd):
    shell, known = HEREDOC.sub(lambda match: match[3], command), {}
    for match in ASSIGN.finditer(shell):
        known[match[1]] = expand(match[2].strip('\'"'), known)
    shell = expand(shell, known)
    moves = [(match.start(), match[1]) for match in MOVE.finditer(shell)]

    def located(raw, position):
        folder = cwd
        for start, target in moves:
            if start < position:
                folder = resolve(target, folder)
        return resolve(raw, folder)

    direct = [located(match[1], match.start()) for pattern in SHELL_WRITES for match in pattern.finditer(shell)
              if '$' not in match[1]]
    named = NAMED_CODE.findall(command) if SCRIPT_WRITE.search(command) else []
    return direct, [located(raw, len(shell)) for raw in named if not re.search(r'[$*`]|://', raw)]


def writes(tool, given, cwd):
    if tool in ('Edit', 'Write'):
        return [resolve(given.get('file_path', ''), cwd)], []
    if tool in ('Bash', 'PowerShell'):
        return shell_writes(given.get('command', ''), cwd)
    return [], []


def is_code(path):
    scratch = (Path(tempfile.gettempdir()).resolve(), SETTINGS.parent / 'projects')
    return path.suffix[1:].lower() in CODE and not any(path.is_relative_to(folder) for folder in scratch)


def upstream(path):
    if not path.is_relative_to(REPO):
        return False
    parts = path.relative_to(REPO).parts
    return len(parts) > 2 and parts[0] in SHELVES


def comments(text, ext):
    if ext == 'py':
        text = INLINE_SCRIPT.sub('', text)
        try:
            found = [token.string for token in tokenize.generate_tokens(io.StringIO(text).readline)
                     if token.type == tokenize.COMMENT]
            nodes = [node for node in ast.walk(ast.parse(text))
                     if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))]
        except (SyntaxError, tokenize.TokenError):
            return Counter()
        found += [f'"""{doc}"""' for doc in map(ast.get_docstring, nodes) if doc]
        return Counter(line for line in found if not KEEP_HASH.match(line))
    lines = [line.strip() for line in text.splitlines()]
    if ext in HASH:
        return Counter(line for line in lines if line.startswith(('#', '<#')) and not KEEP_HASH.match(line))
    if ext in SLASH:
        return Counter(line for line in lines if line.startswith(('//', '/*')) and not KEEP_SLASH.match(line))
    return Counter()


def new_comments(tool, given, path):
    before = path.read_text(encoding='utf-8', errors='replace') if path.is_file() else ''
    if tool == 'Write':
        after = given.get('content', '')
    else:
        old = given.get('old_string', '').replace('\r\n', '\n')
        after = before.replace(old, given.get('new_string', ''), -1 if given.get('replace_all') else 1)
    ext = path.suffix[1:].lower()
    return list(comments(after, ext) - comments(before, ext))


def refusal(data):
    tool, given = data.get('tool_name'), data.get('tool_input') or {}
    paths, named = writes(tool, given, data.get('cwd'))
    for path in paths:
        if upstream(path):
            return (f'{path.relative_to(REPO).as_posix()} is inside a vendored upstream folder, which must stay '
                    'unedited. Change this repo\'s own files, or use scripts/sync-upstream.ps1 to update upstream.')
    if tool == 'Write' and paths[0].name == 'CONTEXT.md' and not paths[0].exists():
        if installed('icm-architect') and missing(data, ['icm-architect']):
            return 'A new CONTEXT.md is ICM structure work. Load the icm-architect skill first, then retry.'
    code = [path for path in paths + named if is_code(path)]
    if not code:
        return None
    session, feature = data.get('session_id'), spec(code[0])
    needs = {skill: f'load the {skill} skill' for skill in CODE_SKILLS if installed(skill)}
    needs['research'] = ('research a reference for this task on GitHub, Stack Overflow, YouTube or official docs '
                         '(WebSearch, Context7, gh search, agent-reach); if the task must stay offline, read the installed library source instead')
    graph = large(code[0], session)
    if graph:
        needs['graphify'] = graph
    if feature:
        needs[f'spec:{feature.name}'] = spec_note(feature)
    left = missing(data, list(needs))
    if left:
        told = mark(session, f'told|{data.get("agent_id")}|{left}')
        if told.exists():
            return f'Refused, same steps still missing: {", ".join(left)}. Do them before sending any more edits.'
        set_mark(told)
        return ("The user's standing rules require these steps before any code edit, so they are part of this task. Still missing:\n" + '\n'.join(f'- {needs[need]}' for need in left)
                + '\nThen pick the Task Router row and retry this call. No code comments: put known shortcuts in the reply.')
    if feature:
        set_mark(mark(session, f'edited|{feature}'))
    if tool in ('Edit', 'Write'):
        found = new_comments(tool, given, code[0])
        seen = mark(data.get('session_id'), json.dumps(given, sort_keys=True))
        if found and not seen.exists():
            set_mark(seen)
            shown = '; '.join(line[:80] for line in found[:3])
            return (f'Rule: no comments or docstrings in code. This call adds {len(found)}: {shown}. Remove them. '
                    'If the user asked for them in this task, the runtime needs them, or they are not comments, '
                    'resend the same call unchanged and it will pass.')
    return None


def pre(data):
    reason = refusal(data)
    if reason:
        return {'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
                                       'permissionDecisionReason': reason}}


def start(data):
    if STATE.is_dir():
        for old in STATE.iterdir():
            if old.is_file() and time.time() - old.stat().st_mtime > 30 * 86400:
                old.unlink(missing_ok=True)
    cwd, notes = Path(data.get('cwd') or '.').resolve(), []
    skills = ' and '.join(skill for skill in CODE_SKILLS if installed(skill))
    notes.append(f'Before the first code edit in a session: {f"load {skills}, and " if skills else ""}research a reference '
                 '(web, GitHub, Stack Overflow, YouTube or official docs; for an offline task, read the installed library source). '
                 'Finish these and any step below before you write an edit: an early edit is refused and must be sent again.')
    if data.get('source') in ('compact', 'resume') and (cwd / 'PROGRESS.md').is_file():
        notes.append('PROGRESS.md holds the last checkpoint. Read its end if the next step is unclear.')
    graph, feature = large(cwd, data.get('session_id')), spec(cwd)
    notes += [graph] if graph else []
    notes += [spec_note(feature)] if feature else []
    return {'hookSpecificOutput': {'hookEventName': 'SessionStart', 'additionalContext': '\n'.join(notes)}}


def stale_tasks(data):
    feature = spec(Path(data.get('cwd') or '.').resolve())
    edited = mark(data.get('session_id'), f'edited|{feature}')
    if not feature or not edited.exists() or not open_tasks(feature):
        return []
    changed = edited.stat().st_mtime_ns
    told = mark(data.get('session_id'), f'told|{feature}|{changed}')
    if told.exists() or (feature / 'tasks.md').stat().st_mtime_ns > changed:
        return []
    set_mark(told)
    return [f'Code changed, but {feature.name}/tasks.md was not updated. Tick the tasks that are done, or say why none is.']


def stop(data):
    if data.get('stop_hook_active'):
        return None
    problems = stale_tasks(data) + repo_problems(data)
    if problems:
        return {'decision': 'block', 'reason': '\n'.join(problems)}


def repo_problems(data):
    if not Path(data.get('cwd') or '.').resolve().is_relative_to(REPO):
        return []
    listing = subprocess.run(['git', '-c', 'core.quotepath=off', 'status', '--porcelain', '-z', '--no-renames'],
                             cwd=REPO, capture_output=True, text=True, encoding='utf-8').stdout
    changed = [REPO / entry[3:] for entry in listing.split('\0') if entry]
    foreign = [path for path in changed if upstream(path)]
    docs = [path for path in changed if not upstream(path) and path.suffix in ('.md', '.json')]
    if not foreign and not docs:
        return []
    stamp = [(str(path), path.stat().st_mtime_ns if path.exists() else 0) for path in foreign + docs]
    seen = mark(data.get('session_id'), json.dumps(stamp))
    if seen.exists():
        return []
    set_mark(seen)
    problems = []
    if foreign:
        names = ', '.join(path.relative_to(REPO).as_posix() for path in foreign[:5])
        problems.append(f'{len(foreign)} changed files in vendored upstream folders: {names}. If you changed them '
                        'by mistake, undo only your own change. If the user or an upstream sync did, leave them.')
    if docs:
        check = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                                str(REPO / 'scripts/check-icm.ps1')], capture_output=True, text=True, errors='replace')
        if check.returncode:
            lines = [line for line in (check.stdout + check.stderr).splitlines() if line and '[PASS]' not in line]
            problems.append('scripts/check-icm.ps1 failed:\n' + '\n'.join(lines[-8:])[:1200])
    return problems


def configure(add):
    settings = json.loads(SETTINGS.read_text(encoding='utf-8-sig')) if SETTINGS.exists() else {}
    hooks = settings.get('hooks', {})
    for event in list(hooks):
        hooks[event] = [group for group in hooks[event] if 'rule_hooks.py' not in json.dumps(group)]
        if not hooks[event]:
            del hooks[event]
    if add:
        script, python = Path(__file__).resolve().as_posix(), Path(sys.executable).as_posix()
        for event, mode, matcher, seconds in (('PreToolUse', 'pre', 'Edit|Write|Bash|PowerShell', 20),
                                              ('SessionStart', 'start', 'startup|clear|compact|resume', 20),
                                              ('Stop', 'stop', None, 60)):
            command = f'[ ! -f "{script}" ] || "{python}" "{script}" {mode}'
            group = {'hooks': [{'type': 'command', 'shell': 'bash', 'command': command, 'timeout': seconds}]}
            hooks.setdefault(event, []).append({'matcher': matcher, **group} if matcher else group)
    settings.pop('hooks', None)
    if hooks:
        settings['hooks'] = hooks
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    if SETTINGS.exists():
        backup = SETTINGS.with_name(f'settings.json.{time.time_ns()}.bak')
        backup.write_bytes(SETTINGS.read_bytes())
        print(f'backup: {backup}')
    SETTINGS.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'{"installed in" if add else "removed from"} {SETTINGS}')


def report():
    good, total = Counter(), 0
    needs = (*CODE_SKILLS, 'research')
    for log in sorted((SETTINGS.parent / 'projects').glob('*/*.jsonl')):
        done, first, edits = set(), None, 0
        for name, given, cwd in finished_calls(log):
            done |= {need for need in needs if need not in done and does(name, given, need)}
            if any(is_code(path) for path in sum(writes(name, given, cwd), [])):
                edits += 1
                first = set(done) if first is None else first
        if edits:
            total += 1
            good.update(first)
            print(f'{log.parent.name[-30:]}/{log.stem[:8]}: {edits} code edits, before the first: {", ".join(sorted(first)) or "nothing"}')
    for need in needs:
        print(f'{need} before the first code edit: {good[need]}/{total} sessions')


def main(mode):
    if mode in ('install', 'uninstall'):
        return configure(mode == 'install')
    if mode == 'report':
        return report()
    out = {'pre': pre, 'start': start, 'stop': stop}[mode](json.loads(sys.stdin.buffer.read()))
    if out:
        print(json.dumps(out))


if __name__ == '__main__':
    main(sys.argv[1])
