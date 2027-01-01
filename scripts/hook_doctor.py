from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, suppress
import copy
from datetime import datetime, timezone
import importlib
import inspect
import io
import json
import os
from pathlib import Path
import re
import runpy
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import unittest
from unittest.mock import patch
import uuid

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hook_audit

REPO = HERE.parent
CONSTITUTION = REPO / '.specify/memory/constitution.md'
OURS = {'claude': '__import__("claude_hooks")', 'codex': '/codex_hooks.py" run', 'agy': '/agy_hooks.py'}
KEEP = {'type': 'command', 'command': 'echo keep', 'timeout': 5}
SKILLS = ('karpathy-guidelines', 'ponytail')
PASSED, FAILED = 'Ran 3 tests in 0.1s\n\nOK', 'Ran 3 tests in 0.1s\n\nFAILED (failures=1)'
TEST = 'python -m pytest -q'
SLOW = 3000
FAST = 'MCSOCK_DOCTOR_FAST'
WORKERS = 14
ICM, STE = 'icm-architect', 'asd-ste100'
ALL = ('claude', 'codex', 'agy')
TOOLS = ('pyright', 'tsc', 'clangd', 'cargo', 'ast-grep')
BARE_PATH = os.pathsep.join(folder for folder in os.environ['PATH'].split(os.pathsep) if not any(shutil.which(tool, path=folder) for tool in TOOLS))
HOOKS = ('rule_hooks.py', 'claude_hooks.py', 'codex_hooks.py', 'agy_hooks.py')
NO_HOOK = ()
COVERAGE = 'test_every_code_has_a_test'
LINK = 'https://example.com/docs/cart'
CLOSING = f'Xong.\n\n**Nguồn:** {LINK}\n**Edge case:** giỏ rỗng, có test.'
ENTRY = '# Guides\n\nThis folder has the guides.\n'
EDITS_FROM_CLAUDE = '<run_permissions>\nYou can edit files in the workspace and run shell commands inside the sandbox.\n</run_permissions>\n\ndo the task'
READ_ONLY_FROM_CLAUDE = '<run_permissions>\nThis run is read-only. You can read files in the workspace.\n</run_permissions>\n\nlook at the code'
FILES = {
    '.gitignore': 'ignored/\n',
    'README.md': '# Sample\n\nThis page tells how the sample works.\n',
    'docs/guide.md': '# Guide\n\nOpen the file.\n\nOld text; it has a semicolon.\n\nRemove this line.\n\n- [ ] T001 Write the guide\n- [x] T002 Read the guide\n',
    'docs/CONTEXT.md': ENTRY,
    'tài liệu/old.md': ENTRY,
    'specs/001-demo/spec.md': '# Demo\n\nThe page shows a list.\n',
    'a.py': 'x = 1\n',
}
GUIDE = '# Guide\n\n' + ''.join(f'Step {number} of the guide.\n' for number in range(1, 41))
TABLE = '| Name | Entry | Load when |\n|---|---|---|\n'
REPO_FILES = {
    'skills/CONTEXT.md': f'{TABLE}| `vendor` | [open](vendor/README.md) | x |\n| `sample-pack` | [open](sample-pack/README.md) | x |\n| `lazy-pack` | [open](lazy-pack/skills/ponytail/SKILL.md) | x |\n',
    'design/CONTEXT.md': f'{TABLE}| `motion` | [open](motion/AGENTS.md) | x |\n', 'mcp-servers/CONTEXT.md': f'{TABLE}| `map-server` | [open](map-server/README.md) | x |\n',
    'skills/sample-pack/README.md': GUIDE, 'skills/lazy-pack/skills/ponytail/SKILL.md': GUIDE, 'design/motion/AGENTS.md': GUIDE, 'mcp-servers/map-server/README.md': GUIDE,
    'skills/vendor/README.md': ENTRY, 'skills/vendor/tool.py': 'x = 1\n', '.claude/notes.md': ENTRY,
    '.specify/templates/page.md': ENTRY, 'anti-claudex/gemini-plugin-cc/page.md': ENTRY,
    'scripts/check-icm.ps1': "'pass'\nexit 0\n",
}
SAVED, IDLE = {}, []
SENT = {agent: defaultdict(set) for agent in ALL}


def shapes(event, text):
    if event == 'PreToolUse':
        return {'hookSpecificOutput': {'hookEventName': event, 'permissionDecision': 'deny', 'permissionDecisionReason': text}}
    if event in ('SessionStart', 'SubagentStart', 'UserPromptSubmit'):
        return {'hookSpecificOutput': {'hookEventName': event, 'additionalContext': text}}
    return {'decision': 'block', 'reason': text} if event == 'Stop' else None


def agy_shapes(event, text):
    if event in ('SessionStart', 'PreInvocation'):
        return {'injectSteps': [{'systemMessage': {'systemMessage': text}}]}
    return {'PreToolUse': {'decision': 'deny', 'reason': text}, 'Stop': {'decision': 'continue', 'reason': text}}.get(event)


def claude_shapes(event, text):
    if event in ('SessionStart', 'SubagentStart', 'UserPromptSubmit', 'Stop'):
        return {'hookSpecificOutput': {'hookEventName': event, 'additionalContext': text}}
    return shapes(event, text) if event == 'PreToolUse' else None


def leaves(value):
    if isinstance(value, dict):
        value = list(value.values())
    return [text for item in value for text in leaves(item)] if isinstance(value, list) else [value]


def registered(config, agent):
    hooks = config.get('mcsock-rules', {}) if agent == 'agy' else config.get('hooks', {})
    return [(event, group.get('matcher'), item) for event, groups in hooks.items() for group in groups
            for item in group.get('hooks', [group]) if any(OURS[agent] in str(text) for text in leaves(item))]


def serve():
    given, reply = os.fdopen(os.dup(0), 'rb'), os.fdopen(os.dup(1), 'wb')
    for number in (0, 1):
        os.dup2(os.open(os.devnull, os.O_RDWR), number)
    paths, here = [path for path in sys.path if path != str(HERE)], os.getcwd()
    for line in given:
        (_, *words), payload, env, cwd = json.loads(line)
        for name in HOOKS:
            sys.modules.pop(Path(name).stem, None)
        importlib.invalidate_caches()
        sys.path[:], sys.dont_write_bytecode, tempfile.tempdir, code = paths, '-B' in words, None, 0
        os.environ.clear()
        os.environ.update(env)
        os.chdir(cwd)
        sys.stdin, sys.stdout, sys.stderr = (io.TextIOWrapper(io.BytesIO(text.encode('latin-1')), 'utf-8') for text in (payload, '', ''))
        try:
            if '-c' in words:
                text, *sys.argv[1:] = words[words.index('-c') + 1:]
                exec(text, {'__name__': '__main__'})
            else:
                sys.argv = words[next(number for number, word in enumerate(words) if word.endswith('.py')):]
                runpy.run_path(sys.argv[0], run_name='__main__')
        except SystemExit as error:
            code = error.code if isinstance(error.code, int) else int(error.code is not None)
            if isinstance(error.code, str):
                print(error.code, file=sys.stderr)
        except BaseException:
            code = 1
            traceback.print_exc()
        os.chdir(here)
        for stream in (sys.stdout, sys.stderr):
            stream.flush()
        reply.write(json.dumps([code, *(stream.buffer.getvalue().decode('latin-1') for stream in (sys.stdout, sys.stderr))]).encode() + b'\n')
        reply.flush()


def warm(words, payload, env, cwd, limit):
    try:
        server = IDLE.pop()
    except IndexError:
        server = subprocess.Popen([sys.executable, '-I', '-S', '-X', 'utf8', str(Path(__file__).resolve()), '--serve'], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    assert server.stdin and server.stdout
    timer, begun = threading.Timer(limit, server.kill), time.perf_counter()
    timer.start()
    try:
        server.stdin.write(json.dumps([words, payload.decode('latin-1'), env, str(cwd)]).encode() + b'\n')
        server.stdin.flush()
        code, out, err = json.loads(server.stdout.readline())
    except (OSError, ValueError):
        code = server.wait()
        if time.perf_counter() - begun < limit:
            return subprocess.CompletedProcess(words, code, b'', b'')
        raise subprocess.TimeoutExpired(words, limit) from None
    finally:
        timer.cancel()
    IDLE.append(server)
    return subprocess.CompletedProcess(words, code, out.encode('latin-1'), err.encode('latin-1'))


def execute(item, payload, env, cwd):
    command = [item['command'], *item['args']] if 'args' in item else item['command']
    if FAST in os.environ:
        return warm(shlex.split(command.removeprefix('call ')) if isinstance(command, str) else command, payload, env, cwd, item['timeout'])
    return subprocess.run(command, input=payload, capture_output=True, env=env, cwd=cwd, timeout=item['timeout'],
                          shell=isinstance(command, str))


def equip(box):
    home, plugin = box.home, {'claude': 'cache/pager', 'codex': '.codex/plugins/cache/market/pager/1.0', 'agy': '.gemini/config/plugins/pager'}[box.agent]
    files = {'.local/bin/pagerctl.exe': 'x\n', f'{plugin}/skills/page-out/SKILL.md': 'Send the page to the person on duty.\n'}
    if box.agent == 'claude':
        files['.claude/plugins/installed_plugins.json'] = json.dumps({'version': 2, 'plugins': {'pager@market': [{'scope': 'user', 'installPath': str(home / plugin)}]}})
        files[f'{plugin}/.lsp.json'] = json.dumps({'pager': {'command': 'x', 'extensionToLanguage': {'.pager': 'pager'}}})
        files['.claude.json'] = json.dumps({'mcpServers': {'atlas': {'command': 'x'}}})
    elif box.agent == 'codex':
        files['.codex/config.toml'] = '[mcp_servers.atlas]\ncommand = "x"\n\n[plugins."pager@market"]\nenabled = true\n'
    else:
        files['.gemini/config/mcp_config.json'] = json.dumps({'mcpServers': {'atlas': {'command': 'x'}}})
    for name, text in files.items():
        (home / name).parent.mkdir(parents=True, exist_ok=True)
        (home / name).write_text(text, encoding='utf-8')
    box.page = home / plugin / 'skills/page-out/SKILL.md'


def arm(box):
    folder = box.home.parent / 'bin'
    folder.mkdir()
    for tool in TOOLS:
        program = folder / (f'{tool}.exe' if os.name == 'nt' else tool)
        program.write_text('x\n', encoding='utf-8')
        program.chmod(0o755)
    box.env['PATH'] = f'{folder}{os.pathsep}{BARE_PATH}'
    if box.agent == 'claude':
        (box.page.parents[2] / '.lsp.json').write_text(json.dumps({'pager': {'command': 'x', 'extensionToLanguage': {'.pager': 'pager', '.py': 'python'}}}), encoding='utf-8')


class Box:
    def __init__(self, agent, folder, source=HERE):
        self.agent, self.source, self.home, self.temp = agent, source, folder / 'home', folder / 'temp'
        self.problems = []
        self.config = self.home / CONFIG[agent]
        self.temp.mkdir(parents=True)
        for name in SKILLS:
            skill = self.config.parent / 'skills' / name / 'SKILL.md'
            skill.parent.mkdir(parents=True)
            skill.write_text('x\n', encoding='utf-8')
        equip(self)
        drop = {FAST, 'CODEX_HOME', 'CLAUDE_CONFIG_DIR', 'SPECIFY_FEATURE_DIRECTORY', 'USERPROFILE', 'HOME', 'TEMP', 'TMP', 'TMPDIR'}
        self.env = {key: value for key, value in os.environ.items() if key.upper() not in drop and not key.upper().startswith('GIT_')}
        self.env.update(dict.fromkeys(('USERPROFILE', 'HOME'), str(self.home)), PATH=BARE_PATH, **dict.fromkeys(('TEMP', 'TMP', 'TMPDIR'), str(self.temp)))

    def setup(self, mode):
        script = self.source / f'{self.agent}_hooks.py'
        done = execute({'command': sys.executable, 'args': ['-I', '-B', '-X', 'utf8', str(script), mode], 'timeout': 60}, b'', self.env, HERE)
        assert done.returncode == 0, f'{mode} failed: {done.stderr.decode(errors="replace")[-300:]}'
        return self.read()

    def read(self):
        return json.loads(self.config.read_text(encoding='utf-8-sig')) if self.config.exists() else {}


class Agent:
    shape = staticmethod(shapes)
    notice = staticmethod(lambda text: {'systemMessage': text})

    folder = child = text = ''
    where = property(lambda self: self.project / self.folder)

    def __init__(self, box, case, files=None, project=None):
        self.box, self.sid, self.turn, self.fired, self.notices, self.trace = box, uuid.uuid4().hex, 0, 0, [], []
        self.new_call()
        self.project = project or box.home / 'work' / case
        self.project.mkdir(parents=True, exist_ok=bool(project))
        self.log = box.home / 'work' / f'{case}.jsonl'
        self.log.parent.mkdir(parents=True, exist_ok=True)
        self.log.touch()
        self.put('README.md', 'x\n')
        for name, text in (files or {}).items():
            self.put(name, text)
        if files:
            self.git()
        self.begin()
        self.request()

    def begin(self):
        pass

    @contextmanager
    def inside(self):
        self.child = 'a1'
        yield
        self.child = ''

    def prepares(self):
        for skill in SKILLS:
            self.opens(skill)

    def runs(self, command, ok=True):
        self.finish(*self.shelling(command), 'x' if ok or self.box.agent != 'codex' else 'Process exited with code 1\nx', ok)

    def knows(self, name='a.py'):
        self.runs(f'pyright {name}')

    def new_call(self):
        self.call_id = f'call_{uuid.uuid4().hex}'

    def others(self):
        return []

    def request(self, text='do the task'):
        self.turn, self.text, self.over = self.turn + 1, text, False

    def put(self, name, text):
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return path

    def git(self):
        store = self.project / '.git'
        key = None if store.exists() else tuple(sorted((path.relative_to(self.project).as_posix(), path.read_bytes()) for path in self.project.rglob('*') if path.is_file()))
        for name, content in SAVED.get(key, {}).items():
            (store / name).parent.mkdir(parents=True, exist_ok=True)
            (store / name).write_bytes(content)
        if key in SAVED:
            return
        for args in (['init', '-q'], ['add', '.'], ['-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'maintenance.auto=false', 'commit', '-qm', 'x']):
            subprocess.run(['git', *args], cwd=self.project, env=self.box.env, check=True, capture_output=True, timeout=30)
        if key:
            SAVED[key] = {path.relative_to(store): path.read_bytes() for path in store.rglob('*') if path.is_file() and path.suffix != '.sample'}

    def fire(self, event, key, data):
        said = None
        for name, matcher, item in registered(self.box.live, self.box.agent):
            if name != event or matcher and key is not None and not re.search(matcher, key):
                continue
            self.fired += 1
            done = execute(item, json.dumps(data).encode(), self.box.env, self.where)
            self.trace.append(f'{event} {key or ""} {json.dumps(data, ensure_ascii=False)}\n  -> {done.stdout.decode(errors="replace").strip() or "nothing"}')
            if done.returncode or done.stderr.strip():
                self.box.problems.append(f'{event} {key}: exit {done.returncode}: {done.stderr.decode(errors="replace")[-300:]}')
                continue
            try:
                out = json.loads(done.stdout) if done.stdout.strip() else {}
                assert isinstance(out, dict)
            except (ValueError, AssertionError):
                self.box.problems.append(f'{event} {key}: not a JSON object: {done.stdout[:200]}')
                continue
            if out:
                fits = [text for text in leaves(out) if text and self.shape(event, text) == out]
                if fits:
                    said = fits[0]
                elif event == 'PreToolUse' and (told := [text for text in leaves(out) if self.notice(text) == out]):
                    self.notices += told
                else:
                    self.box.problems.append(f'{event} {key}: wrong format: {json.dumps(out)[:300]}')
        return said

    def ask_write(self, name, text):
        return self.ask(*self.writing(name, text))

    def write(self, name, text):
        call = self.writing(name, text)
        passes(self.ask(*call))
        self.put(name, text)
        self.finish(*call, 'ok', True)

    def skill(self, name):
        return self.box.config.parent / 'skills' / name / 'SKILL.md'

    def send(self, call):
        SENT[self.box.agent]['tool', call[0]].update(call[1])
        return self.ask(*call)

    def adds(self, name, text=ENTRY):
        return self.applies(self.writing(name, text), name, text)

    def edits(self, name, old, new):
        text = (self.project / name).read_text(encoding='utf-8')
        assert text.count(old) == 1, f'the case is wrong: {name} does not have {old!r} one time'
        return self.applies(self.changing(name, old, new), name, text.replace(old, new))

    def applies(self, call, name, text):
        reason = self.send(call)
        if not reason:
            self.put(name, text)
            self.finish(*call, 'ok', True)
        return reason

    def shell(self, name, text, commit=False):
        call = self.shelling(f'python make.py "{name}"' + (' && git commit -am x' if commit else ''))
        passes(self.send(call))
        time.sleep(0.03)
        self.put(name, text)
        if commit:
            self.git()
        self.finish(*call, 'ok', True)
        time.sleep(0.03)

    def append(self, name, line, **more):
        self.shell(name, (self.project / name).read_text(encoding='utf-8') + f'\n{line}\n', **more)

    def tested(self, output=PASSED, ok=True):
        time.sleep(0.03)
        self.finish(*self.shelling(TEST), output, ok)
        time.sleep(0.03)

    def end(self, said=CLOSING, **more):
        self.over = True
        return self.stop(said=said, **more)

    def next(self):
        if not self.over:
            self.end()
        self.end(again=True)
        self.request(f'task {self.turn + 1}')

    def new_session(self):
        self.sid, self.log = uuid.uuid4().hex, self.log.with_name(f'{self.log.stem}-{self.turn}.jsonl')
        self.log.touch()
        self.begin()
        self.request()

    def enters(self, path, *command):
        subprocess.run(['git', *command, str(path)], cwd=self.project, env=self.box.env, check=True, capture_output=True, timeout=30)
        self.project = path
        self.new_session()

    def logged(self):
        return [row for row in hook_audit.load(self.box.home / '.local/state/mcsock-agent/log')[0] if row.get('session') == self.sid]


class Claude(Agent):
    shape = staticmethod(claude_shapes)

    def row(self, **row):
        stamp = datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
        log = self.log.with_suffix('') / f'subagents/agent-{self.child}.jsonl' if self.child else self.log
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open('a', encoding='utf-8') as file:
            file.write(json.dumps({'timestamp': stamp, 'cwd': str(self.where), **row}) + '\n')

    def request(self, text='do the task'):
        super().request(text)
        self.heard = self.fire('UserPromptSubmit', None, self.data('UserPromptSubmit', prompt=text))
        self.row(type='user', origin={'kind': 'human'}, message={'content': text})

    def say(self, text):
        self.row(type='assistant', message={'content': [{'type': 'text', 'text': text}]})

    def data(self, event, **more):
        return {'hook_event_name': event, 'session_id': self.sid, 'transcript_path': str(self.log), 'cwd': str(self.where),
                'prompt_id': f'p{self.turn}', **({'agent_id': self.child} if self.child else {}), **more}

    def writing(self, name, text):
        return 'Write', {'file_path': str(self.project / name), 'content': text}

    def changing(self, name, old, new):
        return 'Edit', {'file_path': str(self.project / name), 'old_string': old, 'new_string': new, 'replace_all': False}

    def opens(self, skill, ok=True):
        SENT['claude']['tool', 'Skill'].add('skill')
        self.finish('Skill', {'skill': skill}, f'Launching skill: {skill}' if ok else f'<tool_use_error>Unknown skill: {skill}</tool_use_error>', ok)

    def asks(self, name, output='Document symbols:', ok=True):
        self.finish('LSP', {'operation': 'documentSymbol', 'filePath': str(self.project / name), 'line': 1, 'character': 1}, output, ok)

    def knows(self, name='a.py'):
        self.asks(name)

    def types(self, skill):
        self.turn, self.over = self.turn + 1, False
        self.heard = self.fire('UserPromptSubmit', None, self.data('UserPromptSubmit', prompt=f'/{skill}'))
        self.row(type='user', origin={'kind': 'human'}, message={'content': f'<command-message>{skill}</command-message>\n<command-name>/{skill}</command-name>'})

    def opens_page(self):
        self.finish('Skill', {'skill': 'pager:page-out'}, 'Launching skill: pager:page-out', True)

    def shows(self, path, count=None, ok=True):
        lines = path.read_text(encoding='utf-8').splitlines()[:count]
        self.finish('Read', {'file_path': str(path), **({'limit': count} if count else {})}, '\n'.join(f'{number}\t{line}' for number, line in enumerate(lines, 1)), ok)

    def calls_server(self, ok=True, name='atlas'):
        self.finish(f'mcp__{name}__find', {'q': 'x'}, 'x', ok)

    def joins(self, kind):
        return self.fire('SubagentStart', kind, self.data('SubagentStart', agent_id='a1', agent_type=kind))

    def shelling(self, command):
        return 'Bash', {'command': command}

    def ask(self, tool, given):
        self.new_call()
        return self.fire('PreToolUse', tool, self.data('PreToolUse', tool_name=tool, tool_input=given, tool_use_id=self.call_id))

    def finish(self, tool, given, output, ok):
        call = self.call_id
        self.new_call()
        self.row(type='assistant', message={'content': [{'type': 'tool_use', 'id': call, 'name': tool, 'input': given}]})
        self.row(type='user', message={'content': [{'type': 'tool_result', 'tool_use_id': call, 'is_error': not ok,
                                                    'content': output if ok else f'Exit code 1\n{output}'}]})

    def read(self, path, ok=True):
        self.finish('Read', {'file_path': path.as_posix()}, 'x', ok)

    def fetch(self, url, ok=True):
        self.finish('WebFetch', {'url': url}, 'x', ok)

    def others(self):
        path = str(self.project / 'a.py')
        return [('Edit', {'file_path': path, 'old_string': 'x', 'new_string': 'y'}), ('PowerShell', {'command': "Set-Content a.py 'x = 1'"}),
                ('NotebookEdit', {'notebook_path': path.replace('.py', '.ipynb'), 'new_source': 'x = 1'})]

    def start(self, source):
        if source == 'compact':
            self.row(type='system', subtype='compact_boundary')
        return self.fire('SessionStart', source, self.data('SessionStart', source=source))

    def stop(self, again=False, said='', **more):
        return self.fire('Stop', None, self.data('Stop', stop_hook_active=again, last_assistant_message=said, **more))


class Codex(Agent):
    def row(self, kind, **payload):
        stamp = datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
        with self.log.open('a', encoding='utf-8') as file:
            file.write(json.dumps({'timestamp': stamp, 'type': kind, 'payload': payload}) + '\n')

    def begin(self):
        self.row('session_meta', id=self.sid)

    def request(self, text='do the task'):
        super().request(text)
        self.heard = self.fire('UserPromptSubmit', None, self.data('UserPromptSubmit', prompt=text))

    def item(self, **item):
        self.row('event_msg', type='item_completed', turn_id=f't{self.turn}', item=item)

    def say(self, text):
        self.item(type='AgentMessage', phase='commentary', content=[{'type': 'Text', 'text': text}])

    def data(self, event, **more):
        return {'hook_event_name': event, 'session_id': self.sid, 'transcript_path': str(self.log), 'cwd': str(self.where),
                'turn_id': f't{self.turn}', **({'agent_id': self.child} if self.child else {}), **more}

    def writing(self, name, text):
        path = self.project / name
        old = path.read_text(encoding='utf-8').splitlines() if path.is_file() else None
        lines = [f'*** {"Add" if old is None else "Update"} File: {path}', *(['@@'] if old else []),
                 *(f'-{line}' for line in old or []), *(f'+{line}' for line in text.splitlines())]
        return self.patch(*lines)

    def patch(self, *lines):
        return 'apply_patch', {'command': '\n'.join(['*** Begin Patch', *lines, '*** End Patch'])}

    def changing(self, name, old, new):
        return self.patch(f'*** Update File: {self.project / name}', '@@', *(f'-{line}' for line in old.splitlines()), *(f'+{line}' for line in new.splitlines()))

    def opens(self, skill, ok=True):
        text = self.skill(skill).read_text(encoding='utf-8')
        self.finish('Bash', {'command': f"Get-Content -LiteralPath '{self.skill(skill)}'"}, text if ok else f'Exit code: 1\n{text}', ok)

    def opens_part(self, skill):
        self.shows(self.skill(skill), 20)

    def shows(self, path, count=None, ok=True):
        text = '\n'.join(path.read_text(encoding='utf-8').splitlines()[:count])
        self.finish('Bash', {'command': f"Get-Content -LiteralPath '{path}'" + (f' -TotalCount {count}' if count else '')}, text if ok else f'Exit code: 1\n{text}', ok)

    def prepares(self):
        self.finish('Bash', {'command': 'Get-Content the two skills'}, '\n'.join(self.skill(skill).read_text(encoding='utf-8') for skill in SKILLS), True)

    def opens_page(self):
        self.finish('Bash', {'command': f"Get-Content -LiteralPath '{self.box.page}'"}, self.box.page.read_text(encoding='utf-8'), True)

    def calls_server(self, ok=True, name='atlas'):
        self.finish(f'mcp__{name}__find', {'q': 'x'}, {'isError': not ok, 'content': 'x'}, ok)

    def joins(self, kind):
        return self.fire('SubagentStart', kind, self.data('SubagentStart', agent_id='a1', agent_type=kind))

    def shelling(self, command):
        return 'Bash', {'command': command}

    def ask(self, tool, given):
        self.new_call()
        return self.fire('PreToolUse', tool, self.data('PreToolUse', tool_name=tool, tool_input=given, tool_use_id=self.call_id))

    def finish(self, tool, given, output, ok):
        self.fire('PostToolUse', tool, self.data('PostToolUse', tool_name=tool, tool_input=given, tool_response=output, tool_use_id=self.call_id))
        self.new_call()

    def read(self, path, ok=True):
        self.finish('Bash', {'command': f'Get-Content "{path}"'}, 'x', ok)

    def fetch(self, url, ok=True):
        self.finish('Bash', {'command': f'curl -sSL {url}'}, 'x' if ok else 'curl: (6) Could not resolve host: example.com', ok)

    def start(self, source):
        data = self.data('SessionStart', source=source)
        del data['turn_id']
        return self.fire('SessionStart', source, data)

    def stop(self, again=False, said='', **more):
        return self.fire('Stop', None, self.data('Stop', stop_hook_active=again, last_assistant_message=said, **more))


class Agy(Agent):
    shape = staticmethod(agy_shapes)
    notice = staticmethod(lambda text: {'decision': 'allow', 'reason': text})

    def data(self, event, **more):
        return {'hookEventName': event, 'conversationId': self.child or self.sid, 'rootConversationId': self.sid, 'cwd': str(self.where),
                'transcriptPath': str(self.log), 'lastUserInput': '' if self.child else self.text, **more}

    def request(self, text='do the task'):
        super().request(text)
        self.heard = self.invoke()

    def invoke(self, number=0):
        return self.fire('PreInvocation', None, self.data('PreInvocation', invocationNum=number, initialNumSteps=1))

    def say(self, text, **more):
        stamp = datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')
        with self.log.open('a', encoding='utf-8') as file:
            file.write(json.dumps({'type': 'PLANNER_RESPONSE', 'source': 'MODEL', 'created_at': stamp, 'content': text, **more}) + '\n')

    def call(self, tool, given):
        return {'toolCall': {'id': self.call_id, 'name': tool, 'args': given}}

    def writing(self, name, text):
        return 'write_file', {'Path': str(self.project / name), 'Content': text}

    def changing(self, name, old, new):
        return 'edit_file', {'Path': str(self.project / name), 'Target': old, 'Replacement': new}

    def opens(self, skill, ok=True):
        text = self.skill(skill).read_text(encoding='utf-8')
        count = len(text.splitlines())
        self.finish('read_file', {'Path': str(self.skill(skill))}, f'Showing lines 1-{count} of {count}\n{text}', ok)

    def opens_part(self, skill):
        self.shows(self.skill(skill), 20)

    def shows(self, path, count=None, ok=True):
        lines = path.read_text(encoding='utf-8').splitlines()
        self.finish('read_file', {'Path': str(path)}, f'Showing lines 1-{count or len(lines)} of {len(lines)}\n' + '\n'.join(lines[:count]), ok)

    def opens_page(self):
        text = self.box.page.read_text(encoding='utf-8')
        self.finish('read_file', {'Path': str(self.box.page)}, f'Showing lines 1-1 of 1\n{text}', True)

    def calls_server(self, ok=True, name='atlas'):
        self.finish('call_mcp_tool', {'ServerName': name, 'ToolName': 'find', 'Arguments': {}}, 'x', ok)

    def shelling(self, command):
        return 'run_command', {'CommandLine': command}

    def ask(self, tool, given):
        self.new_call()
        return self.fire('PreToolUse', tool, self.data('PreToolUse', **self.call(tool, given)))

    def finish(self, tool, given, output, ok):
        if tool == 'run_command':
            output, ok = f'Command exited with code {int(not ok)}.\nCommand output:\n{output}', True
        self.fire('PostToolUse', tool, self.data('PostToolUse', result=output, error='' if ok else 'failed', **self.call(tool, given)))
        self.new_call()

    def read(self, path, ok=True):
        self.finish('read_file', {'Path': str(path)}, 'x', ok)

    def fetch(self, url, ok=True):
        self.finish('read_url_content', {'Url': url}, 'x', ok)

    def others(self):
        return [('edit_file', {'Path': str(self.project / 'a.py'), 'Target': 'x', 'Replacement': 'y'})]

    def start(self, source):
        return self.fire('SessionStart', source, self.data('SessionStart'))

    def stop(self, again=False, said='', **more):
        self.say(said)
        return self.fire('Stop', None, self.data('Stop', **{'continuationActive': again, 'terminationReason': 'NO_TOOL_CALL', 'fullyIdle': True, **more}))


def passes(reason):
    assert not reason, f'expected the edit to pass, got a refusal: {reason[:300]}'


def safe_input(a):
    items = registered(a.box.live, a.box.agent)
    for event, _, item in items:
        for payload in (b'', b'[]', b'{"tool_name": 1}'):
            done = execute(item, payload, a.box.env, a.project)
            assert done.returncode == 0, f'{event} with input {payload} exits with {done.returncode}'
            assert isinstance(json.loads(done.stdout.strip() or b'{}'), dict), f'{event} with input {payload} prints {done.stdout[:200]}'
            assert not re.search(rb'"(?:deny|block|continue)"', done.stdout), f'{event} with input {payload} refuses: {done.stdout[:200]}'
            assert payload.startswith(b'{') or b'hook failed' in done.stdout + done.stderr, f'{event} with input {payload} shows no error'
    rows = [json.loads(line) for file in (a.box.home / '.local/state/mcsock-agent/log').glob('*-None.jsonl') for line in file.read_text(encoding='utf-8').splitlines()]
    failed = [row for row in rows if row.get('decision') == 'error']
    assert len(failed) >= 2 * len(items), f'{len(failed)} of {2 * len(items)} runs with broken input are in the log'


def safe_speed(a):
    spent = []
    for number in range(3):
        begun = time.perf_counter()
        a.ask_write(f'{number}.py', 'x = 1\n')
        spent.append(round((time.perf_counter() - begun) * 1000))
    assert max(spent) < SLOW, f'three checks alone took {spent} ms'


AGENTS = {'claude': Claude, 'codex': Codex, 'agy': Agy}
CONFIG = {'claude': '.claude/settings.json', 'codex': '.codex/hooks.json', 'agy': '.gemini/config/hooks.json'}
OWNER = {('live_match', 'codex'), ('live_trust', 'codex')}
FIRST = ('LIVE-MATCH', 'LIVE-TRUST', 'SAFE-INPUT', 'SAFE-INSTALL', 'SAFE-SPEED')


def code(name):
    return name.upper().replace('_', '-')


def attempt(name, agent, work):
    try:
        note = work()
        return ('SKIP' if note else 'PASS'), code(name), agent, note or ''
    except Exception as error:
        waits = isinstance(error, AssertionError) and (name, agent) in OWNER
        return 'WAIT' if waits else 'FAIL', code(name), agent, str(error) if isinstance(error, AssertionError) else f'{type(error).__name__}: {error}'


def safe_install(agent, folder):
    box = Box(agent, folder)
    mine = {'other': {'Stop': [KEEP]}} if agent == 'agy' else {'theme': 'x', 'hooks': {'Stop': [{'hooks': [KEEP]}], 'Notification': [{'hooks': [KEEP]}]}}
    box.config.write_text(json.dumps(mine), encoding='utf-8')
    first = box.setup('install')
    assert registered(first, agent), 'install registered nothing'
    assert box.setup('install') == first, 'a second install changes the settings again'
    kept = {**first, 'mcsock-rules': None} if agent == 'agy' else first
    assert json.dumps(kept).count('echo keep') == json.dumps(mine).count('echo keep'), 'install lost a hook of the user'
    assert box.setup('uninstall') == mine, 'uninstall does not restore the settings of the user'


def split(item):
    if 'args' in item:
        return Path(item['command']), ''
    found = re.match(r'(?:call )?(?:"([^"]+)"|(\S+))(.*)', item['command'])
    return Path(found[1] or found[2]), found[3]


def plain(rows, folder):
    return sorted(json.dumps([event, matcher, {**item, 'command': split(item)[1]}], sort_keys=True).replace(folder.as_posix(), '~')
                  for event, matcher, item in rows)


def live_match(agent, box):
    config = home_of(agent) / Path(CONFIG[agent]).name
    if not config.parent.is_dir():
        return f'{agent} is not on this computer'
    settings = json.loads(config.read_text(encoding='utf-8-sig')) if config.is_file() else {}
    rows = registered(settings, agent)
    script = f'{agent}_hooks.py'
    assert rows, f'no hook is registered in {config}: run python scripts/{script} install'
    assert plain(rows, config.parent.resolve()) == plain(registered(box.live, agent), box.config.parent), (
        f'{config} runs an older or different version: run python scripts/{script} install' + (', then approve in /hooks' if agent == 'codex' else ''))
    if agent == 'claude':
        assert not settings.get('disableAllHooks'), f'disableAllHooks in {config} turns every hook off'
        assert not any('__import__("rule_hooks")' in str(text) for text in leaves(settings['hooks'])), (
            f'{config} also runs the older hook set: run python scripts/{script} install')
    for _, _, item in rows:
        assert split(item)[0].is_file() and split(item)[0].stem.startswith('python'), f'{split(item)[0]} is not an installed Python'
    if agent == 'codex':
        folder = Path(re.search(r'"([^"]+)/codex_hooks\.py"', rows[0][2]['command'])[1])
        copies = {name: (HERE / name).read_bytes() for name in ('codex_hooks.py', 'claude_hooks.py', 'rule_hooks.py')}
        for name, wanted in {**copies, 'repo.txt': str(REPO).encode()}.items():
            assert (folder / name).is_file() and (folder / name).read_bytes() == wanted, f'{folder / name} differs from the source'


def home_of(agent):
    moved = os.environ.get({'claude': 'CLAUDE_CONFIG_DIR', 'codex': 'CODEX_HOME'}.get(agent, ''))
    return Path(moved) if moved else Path.home() / Path(CONFIG[agent]).parent


def untrusted(hooks, commands):
    good = {hook['eventName'].lower() for hook in hooks if hook.get('command') in commands and hook['enabled'] and hook['trustStatus'] == 'trusted'}
    return sorted({'sessionstart', 'subagentstart', 'userpromptsubmit', 'pretooluse', 'posttooluse', 'stop'} - good)


def live_trust():
    cli, config = shutil.which('codex'), home_of('codex') / 'hooks.json'
    if not cli or not config.is_file():
        return 'the codex command or its hooks.json is not on this computer'
    commands = {item['command'] for _, _, item in registered(json.loads(config.read_text(encoding='utf-8-sig')), 'codex')}
    server = subprocess.Popen([cli, 'app-server'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding='utf-8')

    def end():
        if os.name == 'nt':
            subprocess.run(['taskkill', '/PID', str(server.pid), '/T', '/F'], capture_output=True)
        else:
            server.kill()

    def send(**message):
        server.stdin.write(json.dumps(message) + '\n')
        server.stdin.flush()

    limit = threading.Timer(15, end)
    limit.start()
    hooks = None
    try:
        send(id=1, method='initialize', params={'clientInfo': {'name': 'hook-doctor', 'title': 'hook doctor', 'version': '1'},
                                                'capabilities': {'experimentalApi': True}})
        for line in server.stdout:
            answer = json.loads(line)
            if answer.get('id') == 1:
                send(method='initialized')
                send(id=2, method='hooks/list', params={'cwds': [str(REPO)]})
            elif answer.get('id') == 2:
                if 'result' not in answer:
                    raise RuntimeError(f'codex refused hooks/list: {str(answer.get("error"))[:200]}')
                hooks = [hook for entry in answer['result']['data'] for hook in entry['hooks']]
                break
    finally:
        limit.cancel()
        end()
        server.wait(10)
    if hooks is None:
        raise RuntimeError('codex gave no list of hooks within 15 seconds')
    bad = untrusted(hooks, commands)
    assert not bad, f'Codex skips these hooks until the owner approves them in /hooks: {", ".join(bad)}'


def codes():
    return set(re.findall(r'\*\*([A-Z0-9]+(?:-[A-Z0-9]+)+)\*\*', CONSTITUTION.read_text(encoding='utf-8')))


def conformance(folder):
    boxes, results = {}, []
    for agent in AGENTS:
        box = Box(agent, folder / agent)
        started = attempt('install', agent, lambda: setattr(box, 'live', box.setup('install')))
        if started[0] == 'PASS':
            boxes[agent] = box
        else:
            results.append(started)
    with ThreadPoolExecutor(WORKERS) as pool:
        jobs = [pool.submit(attempt, 'live_trust', 'codex', live_trust)]
        for agent, box in boxes.items():
            jobs.append(pool.submit(attempt, 'safe_input', agent, lambda agent=agent, box=box: safe_input(AGENTS[agent](box, 'safe_input'))))
            jobs.append(pool.submit(attempt, 'safe_install', agent, lambda agent=agent: safe_install(agent, folder / f'{agent}-install')))
            jobs.append(pool.submit(attempt, 'live_match', agent, lambda agent=agent, box=box: live_match(agent, box)))
        results += [job.result() for job in jobs]
    for agent, box in boxes.items():
        results.append(attempt('safe_speed', agent, lambda: safe_speed(AGENTS[agent](box, 'safe_speed'))))
    return results


def refused(reason, *names):
    assert reason, f'expected a refusal{" that names " + " and ".join(names) if names else ""}, got no refusal'
    lost = [name for name in names if name not in reason]
    assert not lost, f'expected the refusal to name {" and ".join(lost)}, got: {reason[:300]}'


def reminded(text, *names):
    assert text, f'expected a reminder{" that names " + " and ".join(names) if names else ""}, got no reminder'
    lost = [name for name in names if name not in text]
    assert not lost, f'expected the reminder to name {" and ".join(lost)}, got: {text[:300]}'


def silent(text):
    assert not text, f'expected no reminder, got: {text[:300]}'


def leaves_out(text, name):
    assert name not in (text or ''), f'expected no message about {name}, got: {text[:300]}'


CASES = {}


def case(*quotes, agents=ALL, home='full'):
    def add(play):
        CASES[play.__name__] = play, quotes, agents, home
        return play
    return add


NEW_FILE = 'The hook MUST refuse a new structure file if the session did not load `icm-architect`'
NEW_TEXT = 'The hook MUST refuse an edit of a document if the session did not load `asd-ste100`'
ONE_LOAD = 'One load MUST be sufficient for the full session'
FULL_READ = 'A full read of the `SKILL.md` of an installed skill counts as a load'
BY_HAND = 'If the agent reads a `SKILL.md`, a template or a document and then does the steps by hand, this MUST NOT count'
TYPED = 'the agent starts it with the `Skill` tool, or the owner types its `/` command. The load is valid for the full session'
NOT_A_LOAD = 'A load is a call that completes without an error'
ONE_REFUSAL = 'One refusal MUST name all missing steps and the skills to load'
IGNORED = 'A file that Git ignores and an upstream file MUST NOT count'
SPEC_KIT = 'This also applies in a Spec Kit phase'
ABSENT = ('that code MUST let the edit pass', 'It MUST write this to the log and tell the user one time')
BLIND = 'If the hook cannot read the transcript, the seven GATE codes let the edit pass and write `blind` to the log'
FROM_CLAUDE = 'For a read-only run, no STOP code applies'
NEW_AT_STOP = 'If there is a new structure file and the session did not load `icm-architect`, the hook MUST remind'
TURN_FILE = 'This code applies to a turn that changed a document'
BY_OWNER = 'A change by the owner between two requests MUST NOT count for the agent'
SMALL = 'An edit that only removes text or changes a checkbox MUST NOT count'
UNCHECKED = 'In this repo, a file that `check-icm.ps1` does not check MUST NOT count'
THIS_REPO = 'It is in this repo, in any folder'


def worktrees(a):
    root = a.project
    for path in (root / '.claude/worktrees/w', root.parent / 'outside'):
        a.enters(path, 'worktree', 'add', '-q', '--detach')
        yield


def other_projects(a):
    root = a.project
    a.enters(root.parent / 'clone', 'clone', '-q', str(root))
    yield
    a.enters(root / '.claude/other', 'init', '-q')
    for name in ('docs/guide.md', '.claude/notes.md'):
        a.put(name, ENTRY)
    a.git()
    a.new_session()
    yield


@case(NEW_FILE, 'Its name is `CONTEXT.md` or `AGENTS.md`', 'The same call sent again is also refused')
def gate_icm_routing_file(a):
    for name in ('CONTEXT.md', 'docs/AGENTS.md', 'docs/AGENTS.md'):
        refused(a.adds(name), ICM)


@case(NEW_FILE, 'It is in a subfolder that the current commit does not have. This is also true if `mkdir` made the folder before')
def gate_icm_new_folder(a):
    refused(a.adds('new/a.md'), ICM)
    (a.project / 'made').mkdir()
    refused(a.adds('made/a.md'), ICM)
    refused(a.adds('docs/below/a.md'), ICM)
    a.put('kept/data.txt', 'x\n')
    refused(a.adds('kept/a.md'), ICM)


@case(NEW_FILE, 'It is in a subfolder that the current commit does not have')
def gate_icm_from_a_subfolder(a):
    a.folder = 'docs'
    refused(a.adds('new/a.md'), ICM)
    refused(a.adds('CONTEXT.md'), ICM)


@case(NEW_FILE, 'It is in a subfolder that the current commit does not have')
def gate_icm_vietnamese_folder(a):
    refused(a.adds('mục mới/a.md'), ICM)


@case(NEW_FILE, agents=('codex',))
def gate_icm_relative_path(a):
    for name in ('CONTEXT.md', 'new/a.md'):
        refused(a.send(a.patch(f'*** Add File: {name}', '+# Guides')), ICM)


@case(NEW_FILE, agents=('codex',))
def gate_icm_moved_file(a):
    refused(a.send(a.patch(f'*** Update File: {a.project / "docs/guide.md"}', f'*** Move to: {a.project / "new/guide.md"}', '@@', '-Remove this line.')), ICM)


@case('A structure file is an `.md` file that is not in the current commit of a Git project')
def gate_icm_uncommitted_file(a):
    a.put('new/a.md', ENTRY)
    refused(a.edits('new/a.md', 'This folder has the guides.', 'This folder has all the guides.'), ICM)


@case('It is in this repo, in any folder', home='repo')
def gate_icm_this_repo(a):
    refused(a.adds('docs/new.md'), ICM)
    refused(a.adds('new.md'), ICM)


@case(NEW_FILE, THIS_REPO, IGNORED, home='repo')
def gate_icm_worktree(a):
    for _ in worktrees(a):
        refused(a.adds('docs/new.md'), ICM, STE)
        refused(a.adds('.claude/new.md'), ICM)
        leaves_out(a.adds('skills/vendor/CONTEXT.md'), ICM)
        a.opens(ICM)
        a.opens(STE)
        passes(a.adds('docs/new.md'))


@case(NEW_FILE, THIS_REPO, home='repo')
def gate_icm_other_project(a):
    for _ in other_projects(a):
        leaves_out(a.adds('docs/new.md'), ICM)
        refused(a.adds('CONTEXT.md'), ICM)


@case(SPEC_KIT)
def gate_icm_spec_kit(a):
    a.put('.specify/feature.json', '{"feature_directory": "specs/002-next"}')
    refused(a.adds('specs/002-next/spec.md'), ICM)


@case('A structure file is an `.md` file that is not in the current commit of a Git project', home='empty')
def gate_icm_no_commit(a):
    subprocess.run(['git', 'init', '-q'], cwd=a.project, env=a.box.env, check=True, capture_output=True, timeout=30)
    a.request()
    refused(a.adds('CONTEXT.md'), ICM)
    refused(a.adds('new/a.md'), ICM)


@case(NOT_A_LOAD, 'That line MUST NOT open GATE-SKILL, GATE-ICM or GATE-STE')
def gate_icm_not_a_load(a):
    a.opens(ICM, ok=False)
    refused(a.adds('CONTEXT.md'), ICM)
    for skill in ('ponytail', STE):
        a.opens(skill)
        refused(a.adds('CONTEXT.md'), ICM)
    a.say(f'Chưa nạp: {ICM}, không cần')
    refused(a.adds('CONTEXT.md'), ICM)


@case(BY_HAND, agents=('claude',))
def gate_icm_read_by_hand(a):
    a.read(a.skill(ICM))
    refused(a.adds('CONTEXT.md'), ICM)


@case(FULL_READ, agents=('codex', 'agy'))
def gate_icm_partial_read(a):
    a.opens_part(ICM)
    refused(a.adds('CONTEXT.md'), ICM)


@case(NEW_FILE)
def gate_icm_other_session(a):
    a.opens(STE)
    a.opens(ICM)
    passes(a.adds('CONTEXT.md'))
    a.new_session()
    refused(a.adds('docs/AGENTS.md'), ICM)


@case(ONE_REFUSAL)
def gate_icm_names_the_two_skills(a):
    refused(a.adds('CONTEXT.md'), ICM, STE)


@case(ONE_REFUSAL, agents=('codex',))
def gate_icm_names_research_too(a):
    reason = a.send(a.patch(f'*** Update File: {a.project / "a.py"}', '@@', '-x = 1', '+x = 2', f'*** Add File: {a.project / "CONTEXT.md"}', '+# Guides'))
    refused(reason, ICM, STE, 'Nguồn cũ')


@case(ONE_LOAD, TYPED)
def gate_icm_load_lasts(a):
    a.opens(STE)
    a.opens(ICM)
    passes(a.adds('CONTEXT.md'))
    a.next()
    passes(a.adds('new/a.md'))
    if a.box.agent != 'agy':
        a.start('compact')
        passes(a.adds('other/a.md'))


@case(TYPED, agents=('claude',))
def gate_icm_owner_command(a):
    a.opens(STE)
    a.types(ICM)
    passes(a.adds('CONTEXT.md'))


@case('A structure file is an `.md` file that is not in the current commit of a Git project')
def gate_icm_committed_file(a):
    a.opens(STE)
    passes(a.edits('docs/CONTEXT.md', 'This folder has the guides.', 'This folder has all the guides.'))


@case('One or more of these conditions MUST also be true')
def gate_icm_usual_file(a):
    a.opens(STE)
    for name in ('notes.md', 'docs/new.md', 'tài liệu/new.md', 'new/data.json'):
        passes(a.adds(name))


@case(IGNORED)
def gate_icm_ignored_file(a):
    a.opens(STE)
    passes(a.adds('ignored/CONTEXT.md'))


@case('A structure file is an `.md` file that is not in the current commit of a Git project', home='empty')
def gate_icm_outside_git(a):
    passes(a.adds('CONTEXT.md'))
    passes(a.adds('new/a.md'))


@case(IGNORED, home='repo')
def gate_icm_upstream_file(a):
    a.opens(STE)
    leaves_out(a.adds('skills/vendor/CONTEXT.md'), ICM)


@case(*ABSENT, home='bare')
def gate_icm_skill_not_installed(a):
    passes(a.adds('CONTEXT.md'))
    a.next()
    passes(a.adds('new/a.md'))
    assert len(a.notices) == 1 and ICM in a.notices[0], f'expected one notice that names {ICM}, got {a.notices}'
    assert ICM in json.dumps([{**row, 'action': '', 'transcript': ''} for row in a.logged()]), f'expected a log entry that names {ICM}, got none'


@case(BLIND, agents=('codex', 'agy'))
def gate_icm_blind(a):
    a.log.unlink()
    passes(a.adds('CONTEXT.md'))
    assert any(row.get('blind') for row in a.logged()), 'expected `blind` in the log, got none'


@case(NEW_TEXT, 'The same call sent again is also refused')
def gate_ste_added_text(a):
    for _ in range(2):
        refused(a.edits('README.md', 'This page tells how the sample works.', 'This page tells how the full sample works.'), STE)
    refused(a.adds('notes.md'), STE)


@case(SMALL)
def gate_ste_checkbox_and_text(a):
    refused(a.edits('docs/guide.md', '- [ ] T001 Write the guide', '- [x] T001 Write the long guide'), STE)


@case(SPEC_KIT)
def gate_ste_spec_kit(a):
    a.put('.specify/feature.json', '{"feature_directory": "specs/001-demo"}')
    refused(a.edits('specs/001-demo/spec.md', 'The page shows a list.', 'The page shows a long list.'), STE)


@case('The owner can name another language or style for a document', 'GATE-STE still applies, because a hook cannot check this exception')
def gate_ste_other_language(a):
    a.request('Viết tài liệu này bằng tiếng Việt')
    refused(a.adds('notes.md', '# Ghi chú\n\nTrang này mô tả cách làm.\n'), STE)


@case(NOT_A_LOAD, 'That line MUST NOT open GATE-SKILL, GATE-ICM or GATE-STE')
def gate_ste_not_a_load(a):
    a.opens(STE, ok=False)
    refused(a.adds('notes.md'), STE)
    for skill in ('ponytail', ICM):
        a.opens(skill)
        refused(a.adds('notes.md'), STE)
    a.say(f'Chưa nạp: {STE}, không cần')
    refused(a.adds('notes.md'), STE)


@case(BY_HAND, agents=('claude',))
def gate_ste_read_by_hand(a):
    a.read(a.skill(STE))
    refused(a.adds('notes.md'), STE)


@case(FULL_READ, agents=('codex', 'agy'))
def gate_ste_partial_read(a):
    a.opens_part(STE)
    refused(a.adds('notes.md'), STE)


@case(NEW_TEXT)
def gate_ste_other_session(a):
    a.opens(STE)
    passes(a.adds('notes.md'))
    a.new_session()
    refused(a.adds('more.md'), STE)


@case(NEW_TEXT, agents=('codex',))
def gate_ste_second_file(a):
    refused(a.send(a.patch(f'*** Update File: {a.project / "docs/guide.md"}', '@@', '-Remove this line.', f'*** Update File: {a.project / "README.md"}', '@@',
                           ' This page tells how the sample works.', '+It is short.')), STE)


@case(NEW_TEXT, agents=('codex',))
def gate_ste_relative_path(a):
    refused(a.send(a.patch('*** Update File: README.md', '@@', ' This page tells how the sample works.', '+It is short.')), STE)


@case(NEW_TEXT)
def gate_ste_from_a_subfolder(a):
    a.folder = 'docs'
    refused(a.adds('notes.md'), STE)


@case(ONE_LOAD, TYPED)
def gate_ste_load_lasts(a):
    a.opens(STE)
    passes(a.adds('notes.md'))
    a.next()
    passes(a.adds('more.md'))
    if a.box.agent != 'agy':
        a.start('compact')
        passes(a.adds('last.md'))


@case(TYPED, agents=('claude',))
def gate_ste_owner_command(a):
    a.types(STE)
    passes(a.adds('notes.md'))


@case(SMALL)
def gate_ste_small_edits(a):
    for old, new in (('- [ ] T001 Write the guide', '- [x] T001 Write the guide'), ('- [x] T002 Read the guide', '- [ ] T002 Read the guide'),
                     ('Open the file.', 'Open file.'), ('Remove this line.\n\n', '')):
        passes(a.edits('docs/guide.md', old, new))
    passes(a.adds('README.md', '# Sample\n'))


@case(IGNORED)
def gate_ste_ignored_file(a):
    passes(a.adds('ignored/notes.md'))


@case('A document is an `.md` file in a Git project', home='empty')
def gate_ste_outside_git(a):
    passes(a.adds('notes.md'))


@case('A document is an `.md` file in a Git project')
def gate_ste_other_types(a):
    passes(a.adds('data.txt'))
    passes(a.adds('docs/data.json', '{}\n'))


@case(IGNORED, home='repo')
def gate_ste_upstream_file(a):
    leaves_out(a.edits('skills/vendor/README.md', 'This folder has the guides.', 'This folder has all the guides.'), STE)


@case(UNCHECKED, home='repo')
def gate_ste_unchecked_file(a):
    for name in ('.claude/notes.md', '.specify/templates/page.md', 'anti-claudex/gemini-plugin-cc/page.md'):
        passes(a.edits(name, 'This folder has the guides.', 'This folder has all the guides.'))


@case(NEW_TEXT, UNCHECKED, IGNORED, home='repo')
def gate_ste_worktree(a):
    for _ in worktrees(a):
        reason = a.edits('docs/guide.md', 'Open the file.', 'Open the new file.')
        refused(reason, STE)
        leaves_out(reason, ICM)
        leaves_out(a.edits('skills/vendor/README.md', 'This folder has the guides.', 'This folder has all the guides.'), STE)
        passes(a.edits('.claude/notes.md', 'This folder has the guides.', 'This folder has all the guides.'))


@case(NEW_TEXT, UNCHECKED, home='repo')
def gate_ste_other_project(a):
    for number, _ in enumerate(other_projects(a)):
        refused(a.adds('docs/new.md'), STE)
        if number:
            refused(a.edits('.claude/notes.md', 'This folder has the guides.', 'This folder has all the guides.'), STE)


@case(*ABSENT, home='bare')
def gate_ste_skill_not_installed(a):
    passes(a.adds('notes.md'))
    a.next()
    passes(a.adds('more.md'))
    assert len(a.notices) == 1 and STE in a.notices[0], f'expected one notice that names {STE}, got {a.notices}'
    assert STE in json.dumps([{**row, 'action': '', 'transcript': ''} for row in a.logged()]), f'expected a log entry that names {STE}, got none'


@case(BLIND, agents=('codex', 'agy'))
def gate_ste_blind(a):
    a.log.unlink()
    passes(a.adds('notes.md'))
    assert any(row.get('blind') for row in a.logged()), 'expected `blind` in the log, got none'


@case(NEW_AT_STOP, 'a change to a file MUST count if it comes from a file edit tool, a shell command or a script')
def stop_icm_load_new_files(a):
    a.opens(STE)
    for name in ('CONTEXT.md', 'new/a.md', 'mục mới/a.md'):
        a.shell(name, ENTRY)
        reminded(a.end(), ICM)
        a.next()


@case(NEW_AT_STOP, 'It is in this repo, in any folder', home='repo')
def stop_icm_load_this_repo(a):
    a.opens(STE)
    a.shell('docs/new.md', ENTRY)
    reminded(a.end(), ICM)


@case(NEW_AT_STOP, THIS_REPO, IGNORED, home='repo')
def stop_icm_load_worktree(a):
    for _ in worktrees(a):
        a.shell('docs/new.md', ENTRY)
        reminded(a.end(), ICM, STE)
        a.next()
        a.shell('skills/vendor/CONTEXT.md', ENTRY)
        leaves_out(a.end(), ICM)


@case(NEW_AT_STOP, THIS_REPO, home='repo')
def stop_icm_load_other_project(a):
    for _ in other_projects(a):
        a.shell('docs/new.md', ENTRY)
        leaves_out(a.end(), ICM)


@case(NEW_AT_STOP)
def stop_icm_load_after_a_load(a):
    a.opens(STE)
    a.opens(ICM)
    a.shell('CONTEXT.md', ENTRY)
    a.shell('new/a.md', ENTRY)
    silent(a.end())


@case(NEW_AT_STOP, IGNORED)
def stop_icm_load_usual_files(a):
    a.opens(STE)
    a.append('docs/CONTEXT.md', 'The guides are short.')
    a.shell('notes.md', ENTRY)
    a.shell('tài liệu/new.md', ENTRY)
    a.shell('ignored/CONTEXT.md', ENTRY)
    silent(a.end())


@case(IGNORED, home='repo')
def stop_icm_load_upstream_file(a):
    a.opens(STE)
    a.shell('skills/vendor/CONTEXT.md', ENTRY)
    leaves_out(a.end(), ICM)


@case(BY_OWNER)
def stop_icm_load_file_of_the_owner(a):
    a.opens(STE)
    a.end()
    a.put('CONTEXT.md', ENTRY)
    a.request('the next task')
    a.append('README.md', 'The sample is short.')
    silent(a.end())


@case('One reminder MUST contain all open items', 'The hook MUST remind only one time for each request', 'the hook MUST remind')
def stop_icm_load_once(a):
    a.shell('CONTEXT.md', ENTRY)
    reminded(a.end(), ICM, STE)
    silent(a.end(again=True))


@case(NEW_AT_STOP, agents=('agy',))
def stop_icm_load_run_from_claude(a):
    a.request(EDITS_FROM_CLAUDE)
    a.shell('CONTEXT.md', ENTRY)
    reminded(a.end(), ICM)


@case(FROM_CLAUDE, agents=('agy',))
def stop_icm_load_read_only_run(a):
    a.request(READ_ONLY_FROM_CLAUDE)
    a.shell('CONTEXT.md', ENTRY)
    silent(a.end())


@case(TURN_FILE, 'The hook MUST remind if one or more of these conditions are true', 'The session did not load `asd-ste100`')
def stop_ste_no_load(a):
    a.append('README.md', 'The sample is short.')
    reminded(a.end(), STE)


@case('The linter `ste-lint.py` of that skill finds a hard violation in a changed line')
def stop_ste_violation(a):
    a.opens(STE)
    a.append('README.md', 'Open the file; read it.')
    reminded(a.end())
    a.next()
    a.shell('notes.md', '# Notes\n\nSpin up the job.\n')
    reminded(a.end())


@case('a change to a file MUST count if it comes from a file edit tool, a shell command or a script')
def stop_ste_violation_from_the_edit_tool(a):
    a.opens(STE)
    passes(a.edits('README.md', 'This page tells how the sample works.', 'This page tells how the sample works; read it.'))
    reminded(a.end())


@case('The linter `ste-lint.py` of that skill finds a hard violation in a changed line')
def stop_ste_committed_violation(a):
    a.opens(STE)
    a.append('README.md', 'Open the file; read it.', commit=True)
    reminded(a.end())


@case('A changed line has Vietnamese text that is not a quote, code or a fixed label', 'An agent MUST write each document in English that obeys ASD-STE100')
def stop_ste_vietnamese(a):
    a.opens(STE)
    a.append('README.md', 'Trang này mô tả cách làm việc của mẫu.')
    reminded(a.end())


@case(TURN_FILE)
def stop_ste_correct_text(a):
    a.opens(STE)
    a.append('README.md', 'The sample is short.')
    a.shell('notes.md', ENTRY)
    silent(a.end())


@case('finds a hard violation in a changed line', 'The rule `synonym-rotation` MUST NOT count')
def stop_ste_violation_that_does_not_count(a):
    a.opens(STE)
    for line in ('The guide is short.', 'Check the file. Verify the file.', 'The file was deleted by the agent.'):
        a.append('docs/guide.md', line)
        silent(a.end())
        a.next()


@case('Quotes, code and the fixed labels of this constitution, for example `Nguồn:`, can stay in another language', 'A changed line has Vietnamese text that is not a quote, code or a fixed label')
def stop_ste_permitted_vietnamese(a):
    a.opens(STE)
    for line in ('The owner wrote "trang này mô tả cách làm việc".', 'Type `trang này mô tả` in the box.', '```text\ntrang này mô tả cách làm việc\n```',
                 'Write the line `Nguồn:` or write Nguồn: and a link.', 'Nguồn cũ: a link', 'Chưa nạp: the skill, not installed'):
        a.append('README.md', line)
        silent(a.end())
        a.next()


@case(SMALL)
def stop_ste_small_changes(a):
    text = FILES['docs/guide.md']
    a.shell('docs/guide.md', text.replace('Remove this line.\n\n', '').replace('Open the file.', 'Open file.').replace('- [ ] T001', '- [x] T001'))
    silent(a.end())


@case(IGNORED)
def stop_ste_ignored_file(a):
    a.shell('ignored/notes.md', '# Notes\n\nOpen the file; read it.\n')
    silent(a.end())


@case(UNCHECKED, IGNORED, home='repo')
def stop_ste_unchecked_file(a):
    for name in ('.claude/notes.md', '.specify/templates/page.md', 'anti-claudex/gemini-plugin-cc/page.md'):
        a.append(name, 'Open the file; read it.')
    silent(a.end())
    a.next()
    a.append('skills/vendor/README.md', 'Open the file; read it.')
    leaves_out(a.end(), STE)


@case(TURN_FILE, UNCHECKED, IGNORED, home='repo')
def stop_ste_worktree(a):
    for _ in worktrees(a):
        a.append('docs/guide.md', 'The guide is short.')
        text = a.end()
        reminded(text, STE)
        leaves_out(text, ICM)
        a.next()
        for name in ('.claude/notes.md', 'skills/vendor/README.md'):
            a.append(name, 'Open the file; read it.')
        leaves_out(a.end(), STE)


@case(TURN_FILE, UNCHECKED, home='repo')
def stop_ste_other_project(a):
    for number, _ in enumerate(other_projects(a)):
        a.append('.claude/notes.md' if number else 'docs/guide.md', 'The guide is short.')
        reminded(a.end(), STE)


@case(BY_OWNER)
def stop_ste_change_of_the_owner(a):
    a.opens(STE)
    a.end()
    a.put('README.md', FILES['README.md'] + '\nOpen the file; read it.\n')
    a.request('the next task')
    a.shell('data.txt', 'x\n')
    silent(a.end())
    a.next()
    a.append('README.md', 'The sample is short.')
    silent(a.end())


@case(TURN_FILE, agents=('agy',))
def stop_ste_run_from_claude(a):
    a.request(EDITS_FROM_CLAUDE)
    a.append('README.md', 'Open the file; read it.')
    reminded(a.end(), STE)


@case(FROM_CLAUDE, agents=('agy',))
def stop_ste_read_only_run(a):
    a.request(READ_ONLY_FROM_CLAUDE)
    a.append('README.md', 'Open the file; read it.')
    silent(a.end())


@case('A subagent that can write code MUST get the content of `karpathy-guidelines` and `ponytail`', 'A read-only subagent MUST NOT get this content', agents=('claude',))
def start_skill_subagent(a):
    refused(a.joins('general-purpose'), *(f'Body of {name}' for name in SKILLS))
    for name in SKILLS:
        leaves_out(a.joins('Explore'), f'Body of {name}')


@case('A subagent that can write code MUST get the content of `karpathy-guidelines` and `ponytail`', agents=('codex',))
def start_skill_worker(a):
    refused(a.joins('worker'), *(f'Body of {name}' for name in SKILLS))


@case('This text MUST NOT be longer than 2,000 characters', 'It MUST NOT contain the content of a skill, a spec, the constitution or a document')
def start_skill_main_session(a):
    text = a.start('startup') or ''
    held = [name for name in SKILLS if f'Body of {name}' in text]
    assert not held, f'expected a session start without the content of a skill, got the content of {" and ".join(held)}'
    assert len(text) <= 2000, f'expected a session start of 2,000 characters or less, got {len(text)}'


@case('The hook MUST give one line for each item that exists', 'The hook MUST NOT name an item that does not exist, or a Spec Kit feature with no open tasks')
def start_notes_items(a):
    a.put('.specify/feature.json', '{}')
    a.put('specs/001-demo/tasks.md', '- [x] T001 Write the guide\n')
    text = a.start('startup')
    for word in ('PROGRESS.md', 'graphify query', 'DESIGN.md', '001-demo'):
        leaves_out(text, word)
    for name, content in (('PROGRESS.md', 'x'), ('DESIGN.md', 'x'), ('graphify-out/graph.json', '{}'), ('specs/002-next/tasks.md', '- [ ] T001 Write the guide\n')):
        a.put(name, content)
    text = a.start('startup')
    refused(text, 'PROGRESS.md', 'graphify', 'DESIGN.md', '002-next')
    leaves_out(text, '001-demo')


@case('The hook MUST refuse an edit of a code file if the agent did no research for this request', 'The code of the project itself is not research', 'A failed search MUST NOT count')
def gate_research_none(a):
    a.prepares()
    for before in (lambda: None, lambda: a.read(a.project / 'a.py'), lambda: a.fetch(LINK, False)):
        before()
        refused(a.edits('a.py', 'x = 1', 'x = 2'), 'Nguồn cũ')


@case('The hook MUST refuse an edit of a code file if the agent did no research for this request', 'A line `Nguồn cũ:` that names a source from earlier in the session MUST count as research')
def gate_research_found(a):
    a.prepares()
    a.fetch(LINK)
    passes(a.edits('a.py', 'x = 1', 'x = 2'))
    a.next()
    refused(a.edits('a.py', 'x = 2', 'x = 3'))
    a.say(f'Nguồn cũ: {LINK}')
    passes(a.edits('a.py', 'x = 2', 'x = 3'))
    a.end()
    a.end(again=True)
    a.request('<system-reminder>A note of the app</system-reminder>\n\nSửa tiếp a.py')
    refused(a.edits('a.py', 'x = 3', 'x = 4'))


@case('The hook MUST refuse an edit of a code file if the agent did no research for this request', 'The code of the project itself is not research', home='repo')
def gate_research_own_files(a):
    a.prepares()
    a.read(a.project / 'skills/CONTEXT.md')
    refused(a.edits('a.py', 'x = 1', 'x = 2'), 'Nguồn cũ')
    for command in ('cat > $S/a.py', 'S=/tmp/w; cat $S/json/decoder.py'):
        a.finish(*a.shelling(command), '  File "C:/Python312/Lib/json/decoder.py", line 3', True)
        refused(a.edits('a.py', 'x = 1', 'x = 2'), 'Nguồn cũ')
    a.read(a.project / 'skills/vendor/README.md')
    a.finish(*a.shelling('gh search code x; ls skills'), 'skills/CONTEXT.md', True)
    passes(a.edits('a.py', 'x = 1', 'x = 2'))
    a.next()
    a.say('Nguồn cũ: skills/CONTEXT.md')
    refused(a.edits('a.py', 'x = 2', 'x = 3'), 'Nguồn cũ')
    a.say('Nguồn cũ: skills/vendor/README.md')
    passes(a.edits('a.py', 'x = 2', 'x = 3'))


@case('A file edit tool MUST NOT change an upstream folder', agents=('codex', 'agy'), home='repo')
def guard_upstream_edit(a):
    a.fetch(LINK)
    a.opens(STE)
    a.opens(ICM)
    for name in ('skills/vendor/tool.py', 'skills/vendor/new.md'):
        refused(a.adds(name, 'x = 2\n'))


@case('A file edit tool MUST NOT change an upstream folder', 'If an upstream file changes in another way, the hook MUST name it at the end of the turn', home='repo')
def guard_upstream_worktree(a):
    for _ in worktrees(a):
        if a.box.agent != 'claude':
            a.fetch(LINK)
            refused(a.adds('skills/vendor/tool.py', 'x = 2\n'))
        a.shell('skills/vendor/data.txt', 'x\n')
        reminded(a.end(), 'skills/vendor/data.txt')


@case('If an upstream file changes in another way, the hook MUST name it at the end of the turn', home='repo')
def guard_upstream_shell(a):
    a.shell('skills/vendor/data.txt', 'x\n')
    reminded(a.end(), 'skills/vendor/data.txt')


@case('If code changed and no test passed after the last change, the hook MUST remind')
def stop_test_result(a):
    a.prepares()
    a.fetch(LINK)
    for number, (test, wanted) in enumerate(((lambda: None, True), (a.tested, False), (lambda: a.tested(FAILED, False), True))):
        a.shell('a.py', f'x = {number + 2}\n')
        test()
        reminded(a.end()) if wanted else silent(a.end())
        a.next()
        a.fetch(LINK)
    a.shell('a.py', 'x = 8\n')
    a.tested()
    a.shell('a.py', 'x = 9\n')
    reminded(a.end())


@case('If the changed code of this turn has a new comment or docstring, the hook MUST remind', 'It does not remind about an old comment')
def stop_comment_new(a):
    a.prepares()
    a.end()
    a.put('b.py', 'y = 1  # old\n')
    a.git()
    for text, wanted in (('y = 1  # old\nz = 1\n', False), ('y = 1  # old\nz = 1  # new\n', True), ('y = 1  # old\n\n\ndef f():\n    """New."""\n', True)):
        a.next()
        a.fetch(LINK)
        a.shell('b.py', text)
        a.tested()
        reminded(a.end()) if wanted else silent(a.end())


@case('If code changed without research, the hook MUST remind', 'It MUST also remind if the last reply has no `Nguồn:` or no `Edge case:`')
def stop_source_missing(a):
    a.prepares()
    for number, (look, said, wanted) in enumerate(((False, CLOSING, True), (True, 'Xong.', True), (True, f'Nguồn: {LINK}', True), (True, 'Edge case: none', True), (True, CLOSING, False))):
        a.next()
        if look:
            a.fetch(LINK)
        a.shell('a.py', f'x = {number + 2}\n')
        a.tested()
        reminded(a.end(said)) if wanted else silent(a.end(said))


@case('If an `.md` or `.json` file changed in this repo, the hook MUST run `check-icm.ps1`', 'It MUST report a failure', home='repo')
def stop_icm_failure(a):
    a.opens(STE)
    a.append('README.md', 'The sample is short.')
    silent(a.end())
    (a.project / 'scripts/check-icm.ps1').write_text("Write-Output 'README.md: missing.md'\nexit 1\n", encoding='utf-8')
    a.git()
    a.next()
    a.append('README.md', 'The sample is new.')
    reminded(a.end(), 'missing.md')


@case('If an `.md` or `.json` file changed in this repo, the hook MUST run `check-icm.ps1`', 'It MUST report a failure', home='repo')
def stop_icm_worktree(a):
    a.put('scripts/check-icm.ps1', "param([string]$Root = (Split-Path -Parent $PSScriptRoot))\nif (Test-Path (Join-Path $Root 'broken.txt')) { 'README.md: missing.md'; exit 1 }\n'pass'\n")
    a.git()
    for _ in worktrees(a):
        a.opens(STE)
        a.put('broken.txt', 'x\n')
        a.append('README.md', 'The sample is short.')
        reminded(a.end(), 'missing.md')


@case('One reminder MUST contain all open items', 'The hook MUST remind only one time for each request')
def stop_once_each_request(a):
    for number in range(2):
        a.shell('a.py', f'x = {number + 2}\n')
        reminded(a.end('Xong.'))
        silent(a.end('Xong.', again=True))
        a.next()


@case('If the turn changed nothing, the hook MUST show nothing', BY_OWNER)
def stop_silent_no_change(a):
    silent(a.end('Xong.'))
    a.put('a.py', 'x = 5\n')
    a.request('the next task')
    silent(a.end('Xong.'))


@case('Each run MUST have a start line and an end line in the log', 'The hook MUST hide tokens and passwords with a known format in a command', 'Quoted comments, file content and chat content MUST NOT go into the log')
def safe_log_content(a):
    secret = 'ghp_' + 'a1B2' * 9
    a.request('chat words zebra')
    a.shell('a.py', 'x = "zebra"\n')
    a.send(a.shelling(f'curl -H "Authorization: Bearer {secret}" https://example.com'))
    a.finish(*a.shelling(f'export GH_TOKEN={secret}'), 'zebra', True)
    a.adds('zebra.txt', 'zebra words\n')
    a.end('zebra words')
    rows = a.logged()
    assert rows and all('end' in row for row in rows), 'expected an end line for each run, got a run without it'
    text = json.dumps(rows, ensure_ascii=False)
    for word in (secret, 'chat words', 'zebra words', '"zebra"'):
        assert word not in text, f'expected a log without private text, got {word[:12]!r} in it'


@case('If the hook cannot write the log, it MUST tell the user one time for each session', home='repo')
def safe_log_failed_write(a):
    before = a.ask_write('a.py', 'x = 1\n')
    refused(before)
    folder = a.box.home / '.local/state/mcsock-agent/log'
    shutil.rmtree(folder)
    folder.write_text('', encoding='utf-8')
    a.trace.clear()
    a.ask_write('a.py', 'x = 1\n')
    assert json.dumps(before)[1:-1] in a.trace[0] or before in a.trace[0], f'expected the same refusal without a log, got {a.trace[0][-300:]}'
    assert a.box.agent == 'agy' or '"systemMessage"' in a.trace[0], f'expected a message for the user, got {a.trace[0][-300:]}'
    again = a.ask_write('a.py', 'x = 1\n')
    assert again == before, f'expected the same refusal without a second message, got {again}'
    assert len(a.problems) == 1, f'expected one message in stderr for the session, got {a.problems}'
    a.new_session()
    a.ask_write('a.py', 'x = 1\n')
    assert len(a.problems) == 2, f'expected one message in stderr for each session, got {a.problems}'
    assert all('exit 0' in text and 'the audit misses this work' in text for text in a.problems), f'expected only the message about the log, got {a.problems}'
    a.problems.clear()


@case('the hook MUST immediately give the correct name and the way to load it', 'It MUST NOT give the content of the skill')
def start_named_skill(a):
    a.request('dùng skill ponytail cho việc này')
    refused(a.heard, 'ponytail', '`Skill` tool' if a.box.agent == 'claude' else 'SKILL.md')
    leaves_out(a.heard, 'Body of')


@case('The name of a skill, plugin, CLI or MCP server on this computer', 'A command in the form `/name`, also if it is not installed', 'The agent loads each item at the first step that needs it',
      'If an item is not in the session, the agent MUST write the line `Chưa nạp:` immediately', 'It MUST NOT do the work by hand without that line')
def start_named_items(a):
    a.request('dùng ponytail và plugin pager, hỏi atlas, chạy pagerctl, /no-such-skill')
    refused(a.heard, 'ponytail', 'pager:', 'atlas', 'pagerctl', 'at the first step that needs it', 'not its steps by hand', '`Chưa nạp: no-such-skill, <reason>` now')


@case('Upper case and lower case, and `/` and `／` MUST be equal', '`icm` means `icm-architect`', 'The separator is not important', '`spec-kit`, `spec kit` and `speckit` MUST be equal')
def start_named_spelling(a):
    for text, name in (('theo KARPATHY Guidelines', 'karpathy-guidelines'), ('theo karpathyguidelines', 'karpathy-guidelines'), ('／ponytail', 'ponytail'), ('theo cấu trúc icm', ICM)):
        a.next()
        a.request(text)
        refused(a.heard, name)


@case('A name in the first column of an ICM table', 'This applies in each project, also if the item is not installed', home='repo')
def start_named_table(a):
    entry = a.project / 'skills/sample-pack/README.md'
    a.request('làm theo sample-pack')
    refused(a.heard, 'sample-pack', entry.as_posix())
    a.enters(a.project.parent / 'other', 'init', '-q')
    a.request('làm theo sample-pack')
    refused(a.heard, 'sample-pack', entry.as_posix())


@case('a short form MUST also count', 'The name without the words skill, skills and mcp is also a short form', 'one incorrect letter in a word of seven or more letters MUST NOT prevent the match',
      'A short form that fits two items MUST NOT count', home='repo')
def start_named_loose(a):
    a.put('skills/CONTEXT.md', TABLE + ''.join(f'| `{name}` | [open](sample-pack/README.md) | x |\n' for name in ('acme-demo-lab', 'zanzibar-skills', 'red-pair-one', 'red-pair-two')))
    for text, name in (('dùng demo lab', 'acme-demo-lab'), ('dùng zanzibar', 'zanzibar-skills'), ('dùng zanzbiar', 'zanzibar-skills')):
        a.next()
        a.request(text)
        refused(a.heard, name)
    a.next()
    a.request('dùng red pair, demo và lab')
    silent(a.heard)


@case('Some names are also common words (`research`, `run`, `docs`), names of agents (`codex`, `gemini`, `claude`) or names of software libraries (`tailwindcss`, `three.js`, `motion`)',
      'Some short forms are also usual words (`ui ux`, `replica`)', 'They count only with `/` before them, or with the word skill, tool or plugin next to them', home='repo')
def start_named_common_words(a):
    skill = a.project / {'claude': '.claude', 'codex': '.agents', 'agy': '.agents'}[a.box.agent] / 'skills/research/SKILL.md'
    a.put(skill, 'Body of research\n')
    a.request('hỏi codex và claude về research, thêm motion vào trang')
    silent(a.heard)
    for text, name in (('dùng skill research', 'research'), ('dùng skill motion', 'motion'), ('/motion', 'motion')):
        a.next()
        a.request(text)
        refused(a.heard, name)


@case('A name of a CLI or an MCP server MUST NOT count if it is only the target of the work', 'One or two of these words can be between them',
      'This rule MUST NOT apply to a skill, a plugin, a name in an ICM table or a command in the form `/name`', home='repo')
def start_named_target(a):
    for text in ('thêm nút cho pagerctl', 'sửa menu của con app pagerctl', 'add a table for the atlas'):
        a.next()
        a.request(text)
        silent(a.heard)
    for text, name in (('thêm nút cho pagerctl rồi chạy pagerctl', 'pagerctl'), ('viết docs cho ponytail', 'ponytail'), ('viết docs cho plugin pager', 'pager'),
                       ('thêm mục cho sample-pack', 'sample-pack'), ('thêm nút cho /pagerctl', 'pagerctl')):
        a.next()
        a.request(text)
        refused(a.heard, name)


@case('The hook MUST refuse an edit of a code file if the main session did not load `karpathy-guidelines` and `ponytail`')
def gate_skill_missing(a):
    a.fetch(LINK)
    refused(a.edits('a.py', 'x = 1', 'x = 2'), *SKILLS)
    a.prepares()
    passes(a.edits('a.py', 'x = 1', 'x = 2'))


@case('After compaction, the session MUST load the two skills again', agents=('claude', 'codex'))
def gate_skill_compaction(a):
    a.fetch(LINK)
    a.prepares()
    passes(a.edits('a.py', 'x = 1', 'x = 2'))
    a.start('compact')
    refused(a.edits('a.py', 'x = 2', 'x = 3'), *SKILLS)
    a.prepares()
    passes(a.edits('a.py', 'x = 2', 'x = 3'))


@case('If code changed in another way before the load, the hook MUST name it at the end of the turn')
def gate_skill_other_change(a):
    a.fetch(LINK)
    a.shell('a.py', 'x = 2\n')
    a.prepares()
    a.tested()
    reminded(a.end(), 'a.py', *SKILLS)


@case('A session without code edits MUST NOT need these skills')
def gate_skill_no_code(a):
    passes(a.adds('data.txt', 'x\n'))
    silent(a.end())


@case('The hook MUST refuse an edit of a code file if the main session did not load `karpathy-guidelines` and `ponytail`', 'GATE-SKILL applies to a subagent as to the main session')
def gate_skill_subagent(a):
    a.fetch(LINK)
    with a.inside():
        said = a.edits('a.py', 'x = 1', 'x = 2')
    refused(said, *SKILLS) if a.box.agent == 'agy' else passes(said)


NO_TOOL = ('If a tool for GATE-LANGUAGE or GATE-PATTERN is not installed or cannot start, that code MUST also let the edit pass', 'It MUST write this to the log and tell the user one time')
NO_USE = 'The hook MUST refuse an edit of an existing code file without a use of its language tool in this request'
THIRD = 'The hook MUST refuse the same change in a third place of one request if the agent did not run `ast-grep` in this request'
CHECKER = 'A run of the type checker of that language, if a call of `LSP` on such a file failed before in this request'
NO_LSP = 'No LSP server available for file type: .py'


def researched(a):
    a.prepares()
    a.fetch(LINK)


def renames(a, name, old='foo', new='bar'):
    if not (a.project / name).exists():
        a.put(name, f'v = {old}(1)\n')
    return a.send(a.changing(name, f'v = {old}(1)', f'v = {new}(1)'))


def absent(a, tool):
    assert len(a.notices) == 1 and f'the tool {tool}' in a.notices[0], f'expected one notice that names {tool}, got {a.notices}'
    assert [row for row in a.logged() if tool in (row.get('absent') or [])], f'the log does not name {tool} as absent'


@case(NO_USE, 'One use MUST be sufficient for all files of that language in the request', 'The call must find a server', home='tools')
def gate_language_no_use(a):
    researched(a)
    a.put('b.py', 'y = 1\n')
    refused(a.edits('a.py', 'x = 1', 'x = 2'), 'Python', 'pyright')
    if a.box.agent == 'claude':
        temp = a.box.temp / f'{a.sid}.py'
        temp.write_text('x = 1\n', encoding='utf-8')
        for name, output in (('a.py', NO_LSP), ('a.pager', 'Document symbols:'), ('lost.py', 'Document symbols:'), (temp, "Language servers don't open files in Claude's own folders")):
            a.asks(name, output)
            refused(a.edits('a.py', 'x = 1', 'x = 2'), 'LSP')
    a.knows()
    passes(a.edits('a.py', 'x = 1', 'x = 2'))
    passes(a.edits('b.py', 'y = 1', 'y = 3'))
    a.tested()
    a.next()
    a.fetch(LINK)
    refused(a.edits('a.py', 'x = 2', 'x = 4'), 'pyright')


@case(NO_USE, ONE_REFUSAL, home='tools')
def gate_language_one_refusal(a):
    refused(a.edits('a.py', 'x = 1', 'x = 2'), 'Nguồn cũ', *SKILLS, 'pyright')


@case('A call of the `LSP` tool on an existing file of that language', 'A call with an empty result also counts', agents=('claude',), home='tools')
def gate_language_empty_result(a):
    researched(a)
    a.asks('a.py', 'No references found.')
    passes(a.edits('a.py', 'x = 1', 'x = 2'))


@case(CHECKER, agents=('claude',), home='tools')
def gate_language_failed_server(a):
    researched(a)
    a.runs('pyright a.py')
    refused(a.edits('a.py', 'x = 1', 'x = 2'), 'LSP')
    a.asks('lost.py', '<tool_use_error>File does not exist</tool_use_error>', False)
    a.runs('pyright a.py')
    refused(a.edits('a.py', 'x = 1', 'x = 2'), 'LSP')
    a.asks('a.py', 'Error: the request timed out', False)
    refused(a.edits('a.py', 'x = 1', 'x = 2'), 'LSP')
    a.runs('pyright a.py')
    passes(a.edits('a.py', 'x = 1', 'x = 2'))


@case('If no language server is installed for that language, the failed call is not necessary', 'A run that finds errors in the code MUST count', 'A run that shows only the version or the help MUST NOT count', home='tools')
def gate_language_type_checker(a):
    researched(a)
    for name, tool, command in (('a.ts', 'tsc', 'npx tsc --noEmit'), ('a.h', 'clangd', 'clangd --check=a.h'), ('a.rs', 'cargo', 'cargo check')):
        a.put(name, 'x = 1\n')
        refused(a.edits(name, 'x = 1', f'x = "{tool}"'), tool)
        a.runs(f'{tool} --version')
        refused(a.edits(name, 'x = 1', f'x = "{tool}"'), tool)
        a.runs(command, ok=False)
        passes(a.edits(name, 'x = 1', f'x = "{tool}"'))


@case('GATE-LANGUAGE MUST NOT refuse a file type that is not in the table, a new file, a deletion, an upstream file or a temporary file', home='tools')
def gate_language_other_files(a):
    researched(a)
    a.put('a.ps1', 'x\n')
    passes(a.edits('a.ps1', 'x', 'y'))
    passes(a.adds('new.py', 'x = 1\n'))
    temp = a.box.temp / f'{a.sid}.py'
    temp.write_text('x = 1\n', encoding='utf-8')
    passes(a.send(a.changing(temp, 'x = 1', 'x = 2')))
    leaves_out(a.send(a.changing(REPO / 'skills/ponytail-doctor/a.py', 'x', 'y')), 'pyright')
    if a.box.agent == 'codex':
        passes(a.send(a.patch(f'*** Delete File: {a.project / "a.py"}')))


@case(*NO_TOOL)
def gate_language_not_installed(a):
    researched(a)
    for number in (1, 2):
        passes(a.edits('a.py', f'x = {number}', f'x = {number + 1}'))
    absent(a, 'pyright')


@case(*NO_TOOL, home='tools')
def gate_language_cannot_start(a):
    researched(a)
    if a.box.agent == 'claude':
        a.asks('a.py', NO_LSP)
    a.finish(*a.shelling('pyright a.py'), 'Exit code: 127\nbash: pyright: command not found', False)
    passes(a.edits('a.py', 'x = 1', 'x = 2'))
    absent(a, 'pyright')


@case(BLIND, agents=('codex', 'agy'), home='tools')
def gate_language_blind(a):
    a.log.unlink()
    passes(a.edits('a.py', 'x = 1', 'x = 2'))


@case(THIRD, 'One run MUST be sufficient for the request', 'A change is the words that an edit removes and adds, without the equal words around them',
      'The same edit sent again is the same place', 'A run of `ast-grep` that finds nothing MUST also count', 'A run that shows only the version or the help MUST NOT count', home='tools')
def gate_pattern_third_place(a):
    researched(a)
    a.knows()
    for name in ('b.py', 'c.py', 'c.py'):
        passes(renames(a, name))
    refused(renames(a, 'd.py'), 'ast-grep')
    a.runs('ast-grep --version')
    refused(renames(a, 'd.py'), 'ast-grep')
    passes(renames(a, 'd.py', new='other'))
    a.runs("ast-grep run -p 'foo($A)' .", ok=False)
    for name in ('d.py', 'e.py'):
        passes(renames(a, name))
    a.next()
    a.fetch(LINK)
    a.knows()
    for name in ('b.py', 'c.py'):
        passes(renames(a, name))
    refused(renames(a, 'd.py'), 'ast-grep')


@case('A place is a file and the text that the edit replaces', 'A change is the words that an edit removes and adds, without the equal words around them', home='tools')
def gate_pattern_one_file(a):
    researched(a)
    a.knows()
    a.put('b.py', ''.join(f'{name} = foo({name})\n' for name in 'uvw'))
    said = [a.send(a.changing('b.py', f'{name} = foo({name})', f'{name} = bar({name})')) for name in 'uvw']
    passes(said[0] or said[1])
    refused(said[2], 'ast-grep')


@case(THIRD, agents=('codex',), home='tools')
def gate_pattern_one_patch(a):
    researched(a)
    a.knows()
    a.put('b.py', ''.join(f'{name}\nfoo(1)\n' for name in 'uvw'))
    refused(a.send(a.patch(f'*** Update File: {a.project / "b.py"}', '@@', *(line for name in 'uvw' for line in (f' {name}', '-foo(1)', '+bar(1)')))), 'ast-grep')


@case('A change without a word, for example only spaces or punctuation, MUST NOT count', 'GATE-PATTERN applies only to a language that `ast-grep` can read', 'It MUST NOT apply to an edit that writes a full file', home='tools')
def gate_pattern_other_changes(a):
    researched(a)
    a.knows()
    for name in 'bcd':
        a.put(f'{name}.py', 'f()\n')
        a.put(f'{name}.ps1', 'foo 1\n')
        passes(a.send(a.changing(f'{name}.py', 'f()', 'f[]')))
        a.put(f'{name}.py', 'f(x)\n')
        passes(a.send(a.changing(f'{name}.py', 'f(x)', 'f[x]')))
        passes(a.send(a.changing(f'{name}.ps1', 'foo 1', 'bar 1')))
        if a.box.agent != 'codex':
            passes(a.ask_write(f'{name}.py', 'g()\n'))


@case(*NO_TOOL)
def gate_pattern_not_installed(a):
    researched(a)
    for name in 'bcd':
        a.put(f'{name}.go', 'v = foo(1)\n')
        passes(renames(a, f'{name}.go'))
    absent(a, 'ast-grep')


@case('This code applies to a turn that changed a file in the table "Language tool"', 'If the agent did not use its language tool in this request, the hook MUST remind', 'A new file also counts',
      'A use after the change MUST be sufficient', home='tools')
def stop_language_no_use(a):
    researched(a)
    a.shell('a.py', 'x = 2\n')
    a.tested()
    reminded(a.end(), 'a.py', 'pyright')
    for name, use, wanted in (('new.py', False, True), ('a.py', True, False), ('a.ps1', False, False)):
        a.next()
        a.fetch(LINK)
        a.shell(name, f'x = "{name}"\n')
        a.tested()
        if use:
            a.knows()
        said = a.end()
        reminded(said, name, 'pyright') if wanted else silent(said)


@case('If the tool is not installed or cannot start, the hook MUST NOT remind')
def stop_language_not_installed(a):
    researched(a)
    a.shell('a.py', 'x = 2\n')
    a.tested()
    silent(a.end())


@case('GATE-LANGUAGE, STOP-LANGUAGE, GATE-PATTERN and the three NAMED codes do not apply', agents=('agy',), home='tools')
def stop_language_run_from_claude(a):
    a.request(EDITS_FROM_CLAUDE)
    a.prepares()
    for name in 'bcd':
        passes(renames(a, f'{name}.py'))
    a.shell('a.py', 'x = 2\n')
    a.tested()
    silent(a.end())


@case('This code applies to a request that names one or more items', 'If the agent loaded none of them, the hook MUST refuse a file edit in the project')
def gate_named_missing(a):
    passes(a.adds('first.txt', 'x\n'))
    a.next()
    a.request('dùng skill ponytail cho việc này')
    refused(a.adds('data.txt', 'x\n'), 'ponytail')
    a.opens('ponytail')
    passes(a.adds('data.txt', 'x\n'))


@case('A line `Chưa nạp: <name>, <reason>` for each missing name MUST be sufficient for this code', 'That line MUST NOT open GATE-SKILL, GATE-ICM or GATE-STE')
def gate_named_line(a):
    a.request('dùng skill ponytail cho việc này')
    refused(a.adds('data.txt', 'x\n'), 'ponytail')
    a.say('Chưa nạp: ponytail, chủ máy bảo không dùng')
    passes(a.adds('data.txt', 'x\n'))
    a.fetch(LINK)
    refused(a.edits('a.py', 'x = 1', 'x = 2'), 'ponytail')


@case('Plugin: the agent starts a command, a skill or an agent of that plugin in this request')
def gate_named_plugin(a):
    a.request('dùng plugin pager cho việc này')
    refused(a.adds('data.txt', 'x\n'), 'pager')
    a.opens_page()
    passes(a.adds('data.txt', 'x\n'))


@case('A call of the `LSP` tool in this request also counts. A language server of that plugin must handle that type of file, and the call must find a server', agents=('claude',))
def gate_named_language_server(a):
    call = lambda name, text: a.finish('LSP', {'operation': 'documentSymbol', 'filePath': str(a.project / name), 'line': 1, 'character': 1}, text, True)
    a.request('dùng plugin pager cho việc này')
    for name, text in (('a.ts', 'Document symbols:'), ('a.pager', 'No LSP server available for file type: .pager')):
        call(name, text)
        refused(a.adds('data.txt', 'x\n'), 'pager')
    call('a.pager', 'Document symbols:')
    passes(a.adds('data.txt', 'x\n'))


@case('Tool: the agent runs that CLI, or calls a tool of that MCP server, in this request')
def gate_named_tool(a):
    for number, (text, use) in enumerate((('hỏi atlas', a.calls_server), ('chạy pagerctl', lambda: a.runs('pagerctl --list')))):
        a.next()
        a.request(text)
        refused(a.adds(f'{number}.txt', 'x\n'), text.split()[1])
        use()
        passes(a.adds(f'{number}.txt', 'x\n'))


@case('Item of an ICM table: this applies if no installed skill has the name of the item', 'If not, the agent reads the full entry file', 'The read is valid for the full session', home='repo')
def gate_named_table(a):
    entry = a.project / 'skills/sample-pack/README.md'
    a.request('làm theo sample-pack')
    a.shows(entry, 20)
    refused(a.adds('data.txt', 'x\n'), 'sample-pack', entry.as_posix())
    a.shows(entry)
    passes(a.adds('data.txt', 'x\n'))
    a.shows(a.project / 'mcp-servers/map-server/README.md')
    for number, name in enumerate(('sample-pack', 'map-server')):
        a.next()
        a.request(f'làm theo {name}')
        passes(a.adds(f'{number}.txt', 'x\n'))


@case('If the entry file in the table is the `SKILL.md` of an installed skill, the agent loads that skill', home='repo')
def gate_named_table_skill(a):
    a.request('làm theo lazy-pack')
    refused(a.heard, 'ponytail')
    refused(a.adds('data.txt', 'x\n'), 'lazy-pack', 'ponytail')
    a.opens('ponytail')
    passes(a.adds('data.txt', 'x\n'))


@case('A load of an installed skill of the same family also counts', home='repo')
def gate_named_table_family(a):
    a.put(a.skill('samplepack-plan'), 'Body of the plan skill\n')
    a.request('làm theo sample-pack')
    refused(a.adds('data.txt', 'x\n'), 'sample-pack', 'samplepack-plan')
    a.opens('samplepack-plan')
    passes(a.adds('data.txt', 'x\n'))


@case('If the item is also a plugin, CLI or MCP server on this computer, its use in this request also counts', home='repo')
def gate_named_table_server(a):
    a.request('hỏi map-server')
    refused(a.adds('data.txt', 'x\n'), 'map-server')
    a.calls_server(name='map-server')
    passes(a.adds('data.txt', 'x\n'))


@case('This code applies to a turn that changed a file', 'If a named item is not loaded and the last reply has no `Chưa nạp:` line for it, the hook MUST remind')
def stop_named_missing(a):
    a.request('dùng skill ponytail cho việc này')
    silent(a.end())
    a.next()
    a.request('dùng skill ponytail cho việc này')
    a.shell('data.txt', 'x\n')
    reminded(a.end(), 'ponytail')


@case('If a named item is not loaded and the last reply has no `Chưa nạp:` line for it, the hook MUST remind')
def stop_named_line(a):
    a.request('dùng skill ponytail cho việc này')
    a.shell('data.txt', 'x\n')
    silent(a.end(f'{CLOSING}\nChưa nạp: ponytail, chủ máy bảo không dùng'))


@case('the three NAMED codes do not apply', agents=('agy',))
def stop_named_run_from_claude(a):
    a.request(f'{EDITS_FROM_CLAUDE} dùng skill ponytail')
    silent(a.heard)
    passes(a.adds('data.txt', 'x\n'))
    leaves_out(a.end(), 'ponytail')


@case('If the content is longer than 9,500 characters, the hook MUST name the skills to load', agents=('claude', 'codex'), home='repo')
def start_skill_long(a):
    a.skill('ponytail').write_text('Body of ponytail\n' + 'y' * 9600, encoding='utf-8')
    text = a.joins('general-purpose')
    refused(text, *SKILLS)
    leaves_out(text, 'Body of')


NEEDS_RESEARCH = 'The hook MUST refuse an edit of a code file if the agent did no research for this request'
NEEDS_TOOL = 'The hook MUST refuse an edit of an existing code file without a use of its language tool in this request.'
NEEDS_PATTERN = 'The hook MUST refuse the same change in a third place of one request if the agent did not run `ast-grep` in this request.'
OWN_CODE = 'The code of the project itself is not research.'
EARLIER = 'A line `Nguồn cũ:` that names a source from earlier in the session MUST count as research.'
NO_FAILED_SEARCH = 'A failed search MUST NOT count.'
NAME = 'The name of a skill, plugin, CLI or MCP server on this computer'
NOT_LOADED = 'A line `Chưa nạp: <name>, <reason>` for each missing name MUST be sufficient for this code'
UNTESTED = 'If code changed and no test passed after the last change, the hook MUST remind'
COMMENTED = 'If the changed code of this turn has a new comment or docstring, the hook MUST remind'
UNSOURCED = 'It MUST also remind if the last reply has no `Nguồn:` or no `Edge case:`'
CHECK_ICM = 'If an `.md` or `.json` file changed in this repo, the hook MUST run `check-icm.ps1`'
FOREIGN = 'A changed line has Vietnamese text that is not a quote, code or a fixed label'
QUIET = 'If the turn changed nothing, the hook MUST show nothing'
HIDDEN = 'The hook MUST hide tokens and passwords with a known format in a command'
STORE = '.local/state/mcsock-agent'
PRICE, COST = 'total = price(item)', 'total = cost(item)'


def ready(a):
    a.prepares()
    a.runs(f'curl.exe -fsSL {LINK}')


def checking(a, name='ui.ts'):
    ready(a)
    a.put(name, 'export const count = 1\n')
    edit = a.changing(name, 'export const count = 1', 'export const count = 2')
    refused(a.send(edit), 'tsc')
    return edit


def third_place(a):
    ready(a)
    a.knows()
    for name in ('cart.py', 'order.py', 'preview.py'):
        a.put(name, f'{PRICE}\n')
    for name in ('cart.py', 'order.py'):
        passes(a.edits(name, PRICE, COST))
    edit = a.changing('preview.py', PRICE, COST)
    refused(a.send(edit), 'ast-grep')
    return edit


def logs_of(a):
    return [*(a.box.home / STORE / 'log').glob(f'*{a.sid[:8]}*')]


def log_text(a):
    return '\n'.join(path.read_text(encoding='utf-8') for path in logs_of(a))


def next_code(a, name, text):
    if a.over:
        a.next()
    a.fetch(LINK)
    a.shell(name, text)


@case(OWN_CODE)
def gate_research_inspect_project(a):
    a.prepares()
    refused(a.ask_write('a.py', 'x = 2\n'), 'Nguồn cũ')
    a.finish(*a.shelling('python -c "import inspect, a; print(inspect.getsource(a))"'), FILES['a.py'], True)
    refused(a.ask_write('a.py', 'x = 2\n'), 'Nguồn cũ')


@case(OWN_CODE)
def gate_research_path_in_search_term(a):
    a.prepares()
    line = 'IGNORE = "web/node_modules/react/"'
    a.put('build.py', f'{line}\n')
    a.finish(*a.shelling('rg -F "web/node_modules/react/" build.py'), line, True)
    refused(a.ask_write('a.py', 'x = 2\n'), 'Nguồn cũ')


@case(NEEDS_RESEARCH)
def gate_research_printed_example(a):
    a.prepares()
    example = f'cd client && curl.exe -fsSL {LINK}'
    a.finish(*a.shelling(f'echo "{example}"'), example, True)
    refused(a.ask_write('a.py', 'x = 2\n'), 'Nguồn cũ')


@case(NO_FAILED_SEARCH)
def gate_research_http_error(a):
    a.prepares()
    a.finish(*a.shelling(f'curl.exe -si {LINK}'), 'HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\n\r\n', True)
    refused(a.ask_write('a.py', 'x = 2\n'), 'Nguồn cũ')


@case(EARLIER)
def gate_research_issue_number_prefix(a):
    a.prepares()
    issue = 'https://github.com/python/cpython/issues/12345'
    a.runs(f'curl.exe -fsSL {issue}6')
    passes(a.ask_write('a.py', 'x = 2\n'))
    a.next()
    a.say(f'Nguồn cũ: {issue}')
    refused(a.ask_write('a.py', 'x = 2\n'), 'Nguồn cũ')
    a.say(f'- **Nguồn cũ:** [Issue]({issue}6).')
    passes(a.ask_write('a.py', 'x = 2\n'))


@case(EARLIER)
def gate_research_same_page(a):
    a.prepares()
    page = 'https://example.com/o/r/watch'
    a.runs(f'curl.exe -fsSL "{page}?v=2"')
    a.next()
    a.say(f'Nguồn cũ: {page}?v=1')
    refused(a.ask_write('a.py', 'x = 2\n'), 'Nguồn cũ')
    a.say('Nguồn cũ: https://example.com/o/r')
    passes(a.ask_write('a.py', 'x = 2\n'))


@case(NEEDS_RESEARCH)
def gate_research_shell_comment(a):
    a.prepares()
    a.finish(*a.shelling(f"# don't\necho 1 # curl.exe -fsSL {LINK}"), '1', True)
    refused(a.ask_write('a.py', 'x = 2\n'), 'Nguồn cũ')
    a.runs(f"# don't stop\ncurl.exe -fsSL {LINK}\n# that's it")
    passes(a.ask_write('a.py', 'x = 2\n'))


@case(NEEDS_RESEARCH)
def gate_research_windows_library(a):
    a.prepares()
    source = 'def request(method, url, **kwargs):\n    return sessions.Session().request(method, url, **kwargs)'
    a.finish(*a.shelling(r'cmd.exe /d /c type ".venv\Lib\site-packages\requests\api.py"'), source, True)
    result = a.ask_write('a.py', 'x = 2\n')
    a.finish(*a.shelling('cat .venv/Lib/site-packages/requests/api.py'), source, True)
    passes(a.ask_write('a.py', 'x = 2\n'))
    passes(result)


@case(FULL_READ, agents=('codex',))
def gate_skill_numbered_output(a):
    a.runs(f'curl.exe -fsSL {LINK}')
    a.opens(SKILLS[0])
    path = a.skill(SKILLS[1])
    shown = '\n'.join(f'{number}: {line}' for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1))
    a.finish(*a.shelling(f"$i=0; Get-Content -LiteralPath '{path}' | ForEach-Object " + '{ $i++; "${i}: $_" }'), shown, True)
    result = a.ask_write('a.py', 'x = 2\n')
    a.opens(SKILLS[1])
    passes(a.ask_write('a.py', 'x = 2\n'))
    passes(result)


@case(NEEDS_TOOL, home='tools')
def gate_language_cmd_wrapper(a):
    edit = checking(a)
    a.finish(*a.shelling('cmd.exe /d /c "tsc --noEmit ui.ts"'), '', True)
    passes(a.send(edit))


@case(NEEDS_TOOL, home='tools')
def gate_language_windows_case(a):
    edit = checking(a)
    a.finish(*a.shelling('TSC.CMD --noEmit ui.ts'), '', True)
    passes(a.send(edit))


@case(NEEDS_TOOL, home='tools')
def gate_language_print_build_step(a):
    edit = checking(a)
    a.finish(*a.shelling('echo "npm ci && tsc --noEmit"'), 'npm ci && tsc --noEmit', True)
    refused(a.send(edit), 'tsc')


@case(NEEDS_TOOL, agents=('codex', 'agy'), home='tools')
def gate_language_powershell_text(a):
    edit = checking(a)
    text = 'npm ci\ntsc --noEmit ui.ts'
    a.finish(*a.shelling(f"Write-Output @'\n{text}\n'@"), text, True)
    refused(a.send(edit), 'tsc')


@case('A run of `ast-grep` that finds nothing MUST also count.', home='tools')
def gate_pattern_help_in_pattern(a):
    edit = third_place(a)
    output = 'Process exited with code 1' if a.box.agent == 'codex' else ''
    a.finish(*a.shelling("""ast-grep run -l python -p 'print("use --help")' ."""), output, False)
    passes(a.send(edit))


@case(NEEDS_PATTERN, home='tools')
def gate_pattern_quoted_instructions(a):
    edit = third_place(a)
    a.finish(*a.shelling('echo "cd src && ast-grep scan ."'), 'cd src && ast-grep scan .', True)
    refused(a.send(edit), 'ast-grep')


@case(NEEDS_PATTERN, agents=('agy',), home='tools')
def gate_pattern_edits_list(a):
    ready(a)
    a.knows()
    for name in ('one.py', 'two.py', 'three.py'):
        a.put(name, f'{PRICE}\n')
        said = a.send(('edit_file', {'Path': str(a.project / name), 'Edits': [{'Target': PRICE, 'Replacement': COST}]}))
        refused(said, 'ast-grep') if name == 'three.py' else passes(said)


@case(NEEDS_PATTERN, agents=('agy',), home='tools')
def gate_pattern_appended_text(a):
    ready(a)
    a.knows()
    for name in ('one.py', 'two.py', 'three.py'):
        a.put(name, 'x = 1\n')
        said = a.send(('write_file', {'Path': str(a.project / name), 'Content': 'foo(1)\n', 'Append': True}))
        refused(said, 'ast-grep') if name == 'three.py' else passes(said)


@case('The hook MUST give one line for each item that exists')
def start_notes_from_subfolder(a):
    for name, text in (('.specify/feature.json', '{}'), ('PROGRESS.md', 'x'), ('DESIGN.md', 'x'), ('graphify-out/graph.json', '{}'), ('specs/001-demo/tasks.md', '- [ ] T001 Write the guide\n')):
        a.put(name, text)
    for a.folder in ('', 'docs'):
        refused(a.start('startup'), 'PROGRESS.md', 'DESIGN.md', 'graphify', '001-demo')


@case('A command in the form `/name`, also if it is not installed')
def start_named_dotted_command(a):
    for name in ('/speckit-plan', '/speckit.plan'):
        a.request(name)
        refused(a.heard, name[1:])


@case('a short form MUST also count', home='repo')
def start_named_short_form_after_common(a):
    a.put('skills/CONTEXT.md', REPO_FILES['skills/CONTEXT.md'] + '| `motion-demo-lab` | [open](sample-pack/README.md) | x |\n')
    for name in ('demo lab', 'motion lab'):
        a.request(f'dùng {name}')
        refused(a.heard, 'motion-demo-lab')
        a.next()


@case(NAME)
def start_named_underscore_markdown(a):
    for name in ('*ponytail*', '_ponytail_'):
        a.request(f'dùng {name} cho việc này')
        refused(a.heard, 'ponytail')
        a.next()


@case(NOT_LOADED)
def gate_named_bold_declared(a):
    for number, name in enumerate(('ponytail', '**ponytail**')):
        a.request('dùng ponytail cho việc này')
        refused(a.adds(f'{number}.txt', 'x\n'), 'ponytail')
        a.say(f'**Chưa nạp:** {name}, chủ máy bảo không dùng')
        passes(a.adds(f'{number}.txt', 'x\n'))
        a.next()


@case(NEW_TEXT, agents=('agy',))
def gate_ste_edits_list(a):
    old, new = 'This page tells how the sample works.', 'This page tells how the full sample works.'
    refused(a.edits('README.md', old, new), STE)
    refused(a.send(('edit_file', {'Path': str(a.project / 'README.md'), 'Edits': [{'Target': old, 'Replacement': new}]})), STE)


@case('Quotes, code and the fixed labels of this constitution, for example `Nguồn:`, can stay in another language')
def stop_ste_single_quoted_vietnamese(a):
    a.opens(STE)
    for quote in '"\'':
        a.append('README.md', f'The menu shows {quote}tài liệu mới{quote}.')
        silent(a.end())
        a.next()


@case(FOREIGN)
def stop_ste_reference_link_vietnamese(a):
    a.opens(STE)
    for line in ('See [the guide](docs/tài-liệu/old.md).', '[guide]: docs/tài-liệu/old.md'):
        a.append('README.md', line)
        silent(a.end())
        a.next()


def failing_check(a):
    (a.project / 'scripts/check-icm.ps1').write_text("Write-Output 'README.md: missing.md'\nexit 1\n", encoding='utf-8')
    a.git()
    a.opens(STE)
    a.next()


@case(CHECK_ICM, home='repo')
def stop_icm_committed_change(a):
    failing_check(a)
    for commit in (False, True):
        a.append('README.md', f'The sample has {commit + 1} parts.', commit=commit)
        reminded(a.end(), 'missing.md')
        a.next()


@case(CHECK_ICM, home='repo')
def stop_icm_uppercase_extension(a):
    failing_check(a)
    for name in ('data.json', 'OTHER.JSON'):
        a.shell(name, '{}\n')
        reminded(a.end(), 'missing.md')
        a.next()


@case(UNTESTED)
def stop_test_deleted_code_after_pass(a):
    ready(a)
    a.tested()
    a.shell('a.py', 'x = 2\n')
    reminded(a.end(), 'test')
    a.next()
    a.fetch(LINK)
    a.tested()
    (a.project / 'a.py').unlink()
    a.runs('Remove-Item a.py')
    reminded(a.end(), 'test')


@case(UNTESTED)
def stop_test_no_test_ran(a):
    a.prepares()
    lost = []
    for number, (command, output) in enumerate((('python -m unittest', 'Ran 0 tests in 0.000s\n\nOK'), ('go test ./...', '?   \texample.com/pkg\t[no test files]'),
                                                ('pytest -q', '1 skipped in 0.12s'), ('python -m unittest', 'Ran 1 test in 0.001s\n\nOK (skipped=1)'),
                                                ('cargo test', '\nrunning 0 tests\n\ntest result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s'))):
        next_code(a, 'a.py', f'x = {number + 2}\n')
        a.finish(*a.shelling(command), output, True)
        lost += [] if a.end() else [command]
    assert not lost, f'a run without a test counts as a pass: {lost}'


@case(UNTESTED)
def stop_test_failing_after_pass(a):
    a.prepares()
    next_code(a, 'a.py', 'x = 2\n')
    a.tested()
    a.finish(*a.shelling('npm test'), ('Process exited with code 1\n' if a.box.agent == 'codex' else '') + '  1 passing (5ms)\n  1 failing\n', False)
    reminded(a.end(), 'test')


@case(UNTESTED)
def stop_test_compound_fail_after_pass(a):
    a.prepares()
    text = 'Process exited with code 4\n' if a.box.agent == 'codex' else ''
    for number, (command, output) in enumerate((('pytest -q missing_test.py', ''), ('pytest -q test_a.py && pytest -q missing_test.py', '3 passed in 0.05s\n'))):
        next_code(a, 'a.py', f'x = {number + 2}\n')
        a.tested()
        a.finish(*a.shelling(command), f'{text}{output}ERROR: file or directory not found: missing_test.py', False)
        reminded(a.end(), 'test')


@case(UNTESTED)
def stop_test_quoted_path_with_space(a):
    a.prepares()
    for number, folder in enumerate(('my_tests', 'my tests')):
        next_code(a, 'a.py', f'x = {number + 2}\n')
        a.finish(*a.shelling(f'python "tests/{folder}/test_a.py"'), PASSED, True)
        silent(a.end())


@case(UNTESTED)
def stop_test_name_in_loop(a):
    a.prepares()
    for number, (name, tested) in enumerate((('test_a.py', True), ('build.py', False))):
        next_code(a, 'a.py', f'x = {number + 2}\n')
        a.finish(*a.shelling(f'for t in {name}; do python $t; done'), PASSED, True)
        silent(a.end()) if tested else reminded(a.end(), 'test')


def comments_in(a, name, real, text):
    a.prepares()
    next_code(a, name, real)
    a.tested()
    reminded(a.end(), 'comment')
    next_code(a, name, text)
    a.tested()
    return a.end()


@case(COMMENTED)
def stop_comment_powershell_herestring(a):
    silent(comments_in(a, 'script.ps1', '# real comment\nWrite-Output "hi"\n', '$md = @"\n# Heading\nBody\n"@\n'))


@case(COMMENTED)
def stop_comment_html_script_comment(a):
    reminded(comments_in(a, 'page.html', '<!-- new comment -->\n<p>Hi</p>\n', '<script>\n// new js comment\nconst x = 1;\n</script>\n'), 'comment')


@case(COMMENTED)
def stop_comment_toml_text(a):
    silent(comments_in(a, 'a.toml', 'x = 1 # first\n', 's = """\n# Title\n"""\n'))


@case(COMMENTED)
def stop_comment_ruby_block(a):
    reminded(comments_in(a, 'a.rb', 'x = 1 # first\n', '=begin\nnew comment\n=end\nx = 1\n'), 'comment')


@case(COMMENTED)
def stop_comment_html_quoted_marker(a):
    silent(comments_in(a, 'page.html', '<!-- new comment -->\n<p>Hi</p>\n', '<script>\nconst s = "<!-- marker -->";\n</script>\n'))


@case(COMMENTED)
def stop_comment_slash_after_colon(a):
    text = 'const u = "https://example.com";\nswitch (x) { default:%s\n break; }\n'
    reminded(comments_in(a, 'app.js', text % ' // first', text % '// second'), 'comment')


@case(UNSOURCED)
def stop_source_prose_false_pass(a):
    a.prepares()
    for number, said in enumerate(('Updated a.py.\nTests pass.\n', 'Updated a.py from the source.\nTests cover all edge cases.\n')):
        next_code(a, 'a.py', f'x = {number + 2}\n')
        a.tested()
        reminded(a.end(said), 'Edge case')


@case(QUIET)
def stop_silent_same_text_in_changed_file(a):
    a.end()
    for name in ('a.py', 'data.txt'):
        a.put(name, 'x = 9\n')
    for name in ('a.py', 'data.txt'):
        a.next()
        a.request('dùng ponytail')
        a.shell(name, 'x = 9\n')
        silent(a.end('Xong.'))


@case(HIDDEN, agents=('codex', 'agy'))
def safe_log_hides_tokens(a):
    body, shown = uuid.uuid4().hex + uuid.uuid4().hex[:4], []
    for start in ('ghp' + '_', 'github' + '_pat_', 'sk' + '-proj-', 'sk' + '-ant-api03-', 'xox' + 'b-1234567890-', 'AI' + 'za', 'AK' + 'IA', 'glpat' + '-', 'hf' + '_', 'npm' + '_', 'pypi' + '-', 'sk' + '_live_', 'ya' + '29.', 'AS' + 'IA'):
        token = start + body
        for command in (f'curl -H "Authorization: Bearer {token}" https://api.example.com', f"$env:API_KEY = '{token}'; node x.js", f'git clone https://x:{token}@example.com/a.git', f'tool login {token}'):
            a.finish(*a.shelling(command), 'x', True)
        shown += [start] if token in log_text(a) else []
    assert 'tool login' in log_text(a), 'the case is wrong: no command in the log'
    assert not shown, f'the log shows tokens that start with {shown}'


@case(HIDDEN, agents=('codex', 'agy'))
def safe_log_hides_authorization(a):
    word = 'Tr0ub4dorHorse99'
    for command in (f'export AUTHORIZATION={word}', f'export AUTHORIZATION=Bearer {word}', f'curl --oauth2-bearer {word} https://example.com', f"run --headers '{{\"Authorization\": \"Basic {word}\"}}'"):
        a.finish(*a.shelling(command), 'x', True)
        assert word not in log_text(a), f'the log shows the value of: {command.replace(word, "***")}'
    assert 'curl --oauth2-bearer ***' in log_text(a), 'the case is wrong: no command in the log'


def rules():
    text = CONSTITUTION.read_text(encoding='utf-8')
    owner, found = '', []
    for line in text[text.index('### I.'):text.index('### V.')].splitlines():
        if line.startswith('#'):
            owner = line.strip('# ')
            continue
        item = re.match(r'\s*(?:-|\d+\.) (?:\*\*([A-Z0-9-]+)\*\*: )?(.+)', line)
        if item and not line.startswith(' '):
            owner = item[1] or re.sub(r'^[A-Z]+(?:-[A-Z]+)+$', '', owner) or owner
        sentences = re.split(r'(?<=\.)\s+(?=[A-Z`])', item[2] if item else line)
        found += [(owner, words) for number, words in enumerate(sentences) if 'MUST' in words or item and not number]
    return found


def uncovered():
    known, held = rules(), set()
    for name, quotes in [(name, row[1]) for name, row in CASES.items()] + list(CHECKED.items()):
        for quote in quotes:
            match = [rule for rule in known if any(part in rule[1] for part in re.split(r'(?<=\.)\s+(?=[A-Z`])', quote))]
            held.update([rule for rule in match if rule[0] == code_of(name)] or match)
    return [rule for rule in known if rule not in held]


CHECKED = {
    'safe_input': ('Incorrect input MUST NOT cause a refusal', 'The hook MUST write it to the log as an error', 'If the hook fails, the error MUST show in a warning or in stderr'),
    'safe_output': ('Each run MUST end with exit code 0', 'It MUST print the correct JSON for that agent, or nothing'),
    'safe_speed': ('The check before an edit MUST take less than 3 seconds when the computer does no other work',),
    'safe_install': ('Install and uninstall MUST NOT change other hooks and settings of the user',),
}


def code_of(name):
    return max((found for found in codes() if name.upper().replace('_', '-').startswith(found)), key=len)


def copy_hooks(target, source=HERE):
    target.mkdir(parents=True)
    for name in HOOKS:
        shutil.copy(source / name, target)


ENDED = 'the hook ended with an error'


class NotInstalled(Exception):
    pass


def furnish(folder, agent, home, source):
    box = Box(agent, folder, source)
    skills = box.config.parent / 'skills'
    for name in SKILLS:
        (skills / name / 'SKILL.md').write_text(f'---\nname: {name}\ndescription: hidden\n---\n\nBody of {name}\n', encoding='utf-8')
    if home != 'bare':
        for name in (ICM, STE):
            shutil.copytree(REPO / 'skills' / name, skills / name)
    if home == 'tools':
        arm(box)
    try:
        box.live = box.setup('install')
    except Exception as error:
        raise NotInstalled(error) from error
    return box


class Homes:
    def __init__(self, folder, source):
        self.folder, self.source, self.made, self.lock = folder, source, {}, threading.Lock()

    def get(self, agent, home):
        with self.lock:
            lock = self.made.setdefault((agent, home), [threading.Lock(), None])
        with lock[0]:
            lock[1] = lock[1] or furnish(self.folder / f'{agent}-{home}', agent, home, self.source)
            return lock[1]


def play(name, agent, homes, tell=None):
    action, quotes, _, home = CASES[name]
    status, detail, a = 'PASS', '', None
    try:
        lost = [quote for quote in quotes if quote not in CONSTITUTION.read_text(encoding='utf-8')]
        assert not lost, f'this rule is not in the constitution: {lost[:1]}'
        if home == 'repo':
            repo = homes.folder / f'{name}-{agent}/repo'
            copy_hooks(repo / 'scripts', homes.source)
            a = AGENTS[agent](furnish(repo.parent / 'home', agent, home, repo / 'scripts'), name, {**FILES, **REPO_FILES}, repo)
        else:
            box = copy.copy(homes.get(agent, home if home in ('bare', 'tools') else 'full'))
            box.problems = []
            a = AGENTS[agent](box, name, None if home == 'empty' else FILES)
        a.problems = a.box.problems
        action(a)
        assert not a.problems, f'expected correct JSON and exit code 0, got {a.problems[0]}'
    except AssertionError as error:
        status, detail = 'GAP' if code_of(name) in NO_HOOK else 'FAIL', str(error)
    except Exception as error:
        status, detail = 'FAIL', f'{type(error).__name__}: {error}'
    if status == 'FAIL' and a and (ended := next((text for text in a.problems if re.search(r': exit [1-9]', text)), '')):
        detail = f'{ENDED}: {ended}. {detail}'
    if status == 'PASS' and code_of(name) in NO_HOOK:
        status, detail = 'FAIL', f'a hook now obeys {code_of(name)}: remove it from NO_HOOK in scripts/hook_doctor.py'
    if tell and a:
        tell('\n'.join(a.trace))
    if detail:
        detail = f'{name}: {detail}. Rule: "{quotes[0]}". Repeat: python -X utf8 scripts/hook_doctor.py --case {name} {agent}'
    return status, code_of(name), agent, detail


def play_all(folder, names=None, agents=ALL, source=HERE, tell=None):
    homes = Homes(folder, source)
    with ThreadPoolExecutor(WORKERS) as pool:
        jobs = [pool.submit(play, name, agent, homes, tell) for name in names or CASES for agent in agents if agent in CASES[name][2]]
        return [job.result() for job in jobs]


RULES, CORE, CODEX, AGY = HOOKS
ROUTED = "name.rpartition('/')[2] in ROUTING or "
NEW_FOLDER = " or '/' in name and f'{name.rpartition(\"/\")[0]}/' not in known"
BREAKS = [
    (('gate_icm_routing_file', 'gate_icm_relative_path', 'gate_icm_no_commit', 'gate_icm_names_the_two_skills', 'gate_icm_names_research_too', 'stop_icm_load_new_files'), RULES, ROUTED, ''),
    (('gate_icm_new_folder', 'gate_icm_from_a_subfolder', 'gate_icm_vietnamese_folder', 'gate_icm_spec_kit', 'gate_icm_uncommitted_file', 'gate_icm_moved_file', 'stop_icm_load_new_files'), RULES, NEW_FOLDER, ''),
    (('gate_icm_new_folder',), RULES, 'not in known)]', 'not in known and not (root / name).parent.is_dir())]'),
    (('gate_icm_this_repo', 'gate_icm_worktree', 'stop_icm_load_this_repo', 'stop_icm_load_worktree'), RULES, '(checkout(root, REPO) == root or ', '('),
    (('gate_icm_worktree', 'stop_icm_load_worktree'), RULES, '(checkout(root, REPO) == root or ', '(root == REPO or '),
    (('gate_icm_worktree', 'gate_ste_worktree', 'stop_icm_load_worktree', 'stop_ste_worktree', 'stop_icm_worktree', 'guard_upstream_worktree'), RULES, 'found == shared_git(repo)', 'False'),
    (('gate_icm_uncommitted_file',), RULES, 'for name in names if name not in known\n', 'for name in names if name not in known and not (root / name).exists()\n'),
    (('gate_icm_committed_file', 'stop_icm_load_usual_files'), RULES, 'for name in names if name not in known\n', 'for name in names if True\n'),
    (('gate_icm_usual_file', 'gate_icm_other_project', 'stop_icm_load_usual_files', 'stop_icm_load_other_project'), RULES, '(checkout(root, REPO) == root or ', '(True or '),
    (('gate_icm_usual_file', 'stop_icm_load_usual_files'), RULES, "for name in names).encode('utf-8', 'replace')", "for name in names).encode('ascii', 'replace')"),
    (('gate_icm_not_a_load', 'gate_ste_not_a_load'), CORE, "if rules.same(skill, skill_of(name, given)):", 'if skill_of(name, given):', ('claude',)),
    (('gate_icm_not_a_load', 'gate_ste_not_a_load'), CORE, "in rules.finished_calls(log):\n            if rules.same(", "in rules.finished_calls(log, True):\n            if rules.same(", ('claude',)),
    (('gate_icm_not_a_load', 'gate_ste_not_a_load'), CODEX, "return any(rules.same(name, row['skill']) for row", 'return any(True for row', ('codex', 'agy')),
    (('gate_icm_not_a_load', 'gate_ste_not_a_load'), CODEX, "if ok and tool in ('Bash', 'Read') else ''", "if tool in ('Bash', 'Read') else ''", ('codex', 'agy')),
    (('gate_icm_not_a_load', 'gate_ste_not_a_load'), CORE, 'else skill_loaded(data, step)', "else skill_loaded(data, step) or json.dumps('Chưa nạp')[1:-1] in Path(data['transcript_path']).read_text(encoding='utf-8')"),
    (('gate_icm_read_by_hand', 'gate_ste_read_by_hand'), CORE, 'if rules.same(skill, skill_of(name, given)):', 'if skill in str(given):'),
    (('gate_icm_partial_read', 'gate_ste_partial_read'), CODEX, 'and text in shown]', 'and text[:200] in shown]'),
    (('gate_icm_other_session', 'gate_ste_other_session'), CORE, "passed = rules.mark(data.get('session_id'), f'loaded|{skill}')", "passed = rules.mark('all', f'loaded|{skill}')"),
    (('gate_icm_names_the_two_skills', 'gate_icm_names_research_too'), CORE, 'for step in shown)}}', 'for step in shown[:1])}}'),
    (('gate_icm_load_lasts', 'gate_ste_load_lasts'), CORE, 'return True\n    if (found := loaded', 'return False\n    if (found := loaded'),
    (('gate_icm_new_folder', 'gate_ste_added_text'), CORE, ' and skill_loaded(data, skill, search=False) and logs(data))', ')'),
    (('gate_icm_owner_command', 'gate_ste_owner_command'), RULES, "if typed and row.get('type') == 'user':", 'if False:'),
    (('gate_icm_ignored_file', 'gate_ste_ignored_file'), CORE, " if found and rules.git(root, 'check-ignore', '-q', str(path)) is None else []", ''),
    (('gate_icm_upstream_file', 'gate_ste_upstream_file', 'stop_icm_load_upstream_file', 'stop_ste_unchecked_file', 'guard_upstream_edit', 'guard_upstream_shell'), RULES,
     'return bool(name) and len(name.parts) > 2 and name.parts[0] in SHELVES', 'return False'),
    (('gate_icm_skill_not_installed', 'gate_ste_skill_not_installed'), CORE, 'missing += [skill for skill in needed if rules.installed(skill)]', 'missing += needed'),
    (('gate_language_not_installed', 'gate_icm_skill_not_installed', 'gate_ste_skill_not_installed'), CORE, "rules.set_mark(rules.mark(data.get('session_id'), f'absent|{name}'))", 'pass'),
    (('gate_icm_blind', 'gate_ste_blind'), CODEX, 'if not read(data)[0]:', 'if False:'),
    (('gate_icm_spec_kit', 'gate_ste_spec_kit'), CORE, "or given.get('gone'):", "or given.get('gone') or (root / '.specify').is_dir():"),
    (('gate_icm_outside_git', 'gate_ste_outside_git'), CORE, 'root = rules.git_root(path)\n', 'root = rules.git_root(path) or path.parent\n'),
    (('gate_ste_added_text', 'gate_ste_other_language', 'gate_ste_second_file', 'gate_ste_relative_path', 'gate_ste_from_a_subfolder', 'stop_ste_no_load', 'stop_ste_vietnamese'), RULES,
     "return (path.suffix.lower() == '.md' and not", 'return (False and not'),
    (('gate_ste_other_types',), CORE, "if not root or path.suffix.lower() != '.md'", "if root and path.suffix.lower() != '.md':\n        return [rules.STE]\n    if not root"),
    (('gate_ste_small_edits',), CORE, "return rules.adds(rules.words(str(old or '')), rules.words(str(new or '')))", 'return True'),
    (('gate_ste_small_edits', 'stop_ste_small_changes'), RULES, "CHECKBOX.sub('[]', text)", 'text'),
    (('gate_ste_checkbox_and_text',), RULES, r"Pattern(r'\[[ xX]\]')", r"Pattern(r'\[[ xX]\].*')"),
    (('gate_ste_unchecked_file', 'stop_ste_unchecked_file'), RULES, 'UNCHECKED.match(name.as_posix())', 'False'),
    (('gate_ste_other_project', 'stop_ste_other_project'), RULES, " and checkout(path.parent, REPO) == above(path, '.git')", ''),
    (('gate_ste_second_file',), CORE, 'for path, given in paths for skill in skills_for', 'for path, given in paths[:1] for skill in skills_for'),
    (('stop_icm_load_new_files', 'stop_icm_load_this_repo', 'stop_icm_load_once', 'stop_icm_load_run_from_claude'), CORE, "left.update(not_loaded(data, rules.ICM, 'icm-load', 'new structure files', made))", 'pass'),
    (('stop_icm_load_after_a_load', 'stop_ste_correct_text'), CORE, 'or not rules.installed(skill) or skill_loaded(data, skill):', 'or not rules.installed(skill):'),
    (('stop_icm_load_file_of_the_owner', 'stop_silent_no_change'), RULES, '            continue\n        modified = now', '            pass\n        modified = now'),
    (('stop_icm_load_once', 'stop_once_each_request'), CORE, 'if not left or told:', 'if not left:'),
    (('stop_icm_load_read_only_run', 'stop_ste_read_only_run'), AGY, "if kind == 'read only':\n        return lean.save", 'if False:\n        return lean.save'),
    (('stop_icm_load_run_from_claude', 'stop_ste_run_from_claude'), AGY, "if kind == 'read only':\n        return lean.save", 'if kind:\n        return lean.save'),
    (('stop_ste_no_load', 'stop_ste_run_from_claude'), CORE, "left = not_loaded(data, rules.STE, 'ste-load', 'documents changed', added)", 'left = {}'),
    (('stop_ste_change_of_the_owner',), RULES, "before = base['files'][name][1] if name in base['files'] else", "before = [] if name in base['files'] else"),
    (('stop_ste_violation', 'stop_ste_violation_from_the_edit_tool', 'stop_ste_committed_violation'), CORE, 'found = rules.lint(root, added) if rules.installed(rules.STE) else []', 'found = []'),
    (('stop_ste_committed_violation',), RULES, "if state[0] != base['head']:", 'if False:'),
    (('stop_ste_vietnamese',), CORE, "    if foreign:\n        left['ste-language']", "    if False:\n        left['ste-language']"),
    (('stop_ste_violation_that_does_not_count',), RULES, " and item['line'] in added[item['file']]", ''),
    (('stop_ste_violation_that_does_not_count',), RULES, "'--disable', 'synonym-rotation', ", ''),
    (('stop_ste_violation_that_does_not_count',), RULES, "item['level'] == 'advisory-free' and ", ''),
    (('stop_ste_permitted_vietnamese',), RULES, "NOT_PROSE.sub(mask_prose, unicodedata.normalize('NFC', text))", "unicodedata.normalize('NFC', text)"),
    (('stop_ste_permitted_vietnamese',), RULES, r"|\b(?:Nguồn(?: cũ)?|Chưa nạp)(?=\W{0,4}:)", ''),
    (('stop_ste_small_changes',), RULES, 'if adds(*([word for line in lines for word in line] for lines in (before, after))):', 'if True:'),
    (('stop_ste_ignored_file', 'stop_icm_load_usual_files'), RULES, "'--no-renames', '-uall')", "'--no-renames', '-uall', '--ignored').replace(b'! ', b'? ')"),
    (('gate_research_none', 'gate_research_found'), CORE, "missing.append('research')", 'pass'),
    (('gate_research_found',), CORE, ' and not rules.untagged(text).strip()', ''),
    (('gate_research_own_files',), CORE, ' and (rules.upstream(path) or path.is_dir())', ''),
    (('gate_research_own_files',), CORE, "and rules.plain_path(word.rstrip(':')).endswith(ends)", ''),
    (('gate_research_own_files',), CORE, 'words = [rules.expand(word, known) for word in named]', 'words = named'),
    (('gate_research_own_files',), CORE, ' and not own(word, cwd)', ''),
    (('stop_test_result',), CORE, 'if not tested:', 'if False:'),
    (('stop_comment_new',), CORE, 'if found := rules.added_comments(session, root, turn, code):', 'if found := []:'),
    (('stop_source_missing',), CORE, "if not researched(data, turn['since']):", 'if False:'),
    (('stop_source_missing',), CORE, 'if said is not None and not pattern.search(said)]', 'if False]'),
    (('stop_icm_failure',), CORE, "left['links'] = failed", 'pass'),
    (('stop_icm_worktree',), CORE, ", '-Root', str(root)]", ']'),
    (('stop_icm_worktree',), CORE, 'if rules.checkout(root, rules.REPO) == root and any(', 'if root == rules.REPO and any('),
    (('start_skill_main_session',), CORE, "return context('SessionStart', (STEPS + ", "return context('SessionStart', (with_skills('') + "),
    (('start_skill_long',), CORE, 'LIMIT = 9_500', 'LIMIT = 99_500'),
    (('start_named_skill', 'start_named_items', 'start_named_spelling', 'start_named_common_words'), CORE, "    if items:\n        rules.FACTS['named']", "    if False:\n        rules.FACTS['named']"),
    (('start_named_spelling',), RULES, "return re.sub(r'[^\\w:]|_', '', name.lower())", 'return name.lower()'),
    (('start_named_loose',), RULES, 'for size in range(2, len(words))', 'for size in ()'),
    (('start_named_loose',), RULES, "''.join(core(name)), *(", '*('),
    (('start_named_loose',), RULES, "return {word, *(word[:at] + word[at + 1:] for at in range(1, len(word)))}", 'return {word}'),
    (('start_named_loose',), RULES, 'if len(items) == 1 else None', 'if items else None'),
    (('gate_named_table_family',), RULES, "found[name.lower()]['family'] = family", 'pass'),
    (('gate_named_table_family',), CORE, ", *item.get('family', ()))) or", ')) or', ('claude',)),
    (('gate_named_table_family',), CODEX, ", *item.get('family', ()))", ')', ('codex', 'agy')),
    (('start_named_common_words',), RULES, "if (not {squash(item['name']), key} & common or near) and not target:", 'if True:'),
    (('start_named_target',), RULES, ' and not target:', ':'),
    (('start_named_target',), RULES, "{*item['kinds']} <= {'cli', 'mcp'} and TARGET", 'TARGET'),
    (('start_named_target',), RULES, '){0,2}[`', '){0}[`'),
    (('gate_skill_missing', 'gate_named_line'), CORE, 'needed.update(rules.CODE_SKILLS)', 'pass'),
    (('gate_skill_compaction',), CORE, "if data.get('source') in ('compact', 'clear'):", 'if False:'),
    (('gate_skill_compaction',), CODEX, "keep(data['session_id'], 'compact')", 'pass', ('codex',)),
    (('gate_skill_other_change',), CORE, 'left.update(late_code(data, code))', 'pass'),
    (('gate_skill_no_code',), CORE, "    items = load(data.get('session_id')).get('named')\n", "    needed.update(rules.CODE_SKILLS)\n    items = load(data.get('session_id')).get('named')\n"),
    (('gate_skill_subagent',), CORE, "if rules.AGENT == 'agy' or not data.get('agent_id'):", "if (rules.AGENT == 'agy') == (not data.get('agent_id')):"),
    (('gate_language_no_use', 'gate_language_one_refusal', 'gate_language_type_checker'), CORE, 'missing += dict.fromkeys(tool for', 'missing += dict.fromkeys(tool for _ in () for'),
    (('gate_language_no_use',), CORE, "f'tool|{since}|{tool}'", "f'tool|{tool}'"),
    (('gate_language_no_use',), CORE, "if rules.tool_of(path) == tool and path.exists():", 'if rules.tool_of(path) == tool:', ('claude',)),
    (('gate_language_no_use',), CORE, "'server' if ok and not text.startswith(NO_SERVER) else", "'server' if ok else", ('claude',)),
    (('gate_language_empty_result',), CORE, "'server' if ok and not text.startswith(NO_SERVER) else", "'server' if ok and not text.startswith('No') else", ('claude',)),
    (('gate_language_failed_server',), CORE, "or kind == 'run' and alone:", "or kind == 'run':", ('claude',)),
    (('gate_language_failed_server',), CORE, "        alone = alone or kind == 'no server'\n", '', ('claude',)),
    (('gate_language_type_checker',), CORE, 'not rules.has_server(tool)\n    for', 'False\n    for'),
    (('gate_language_type_checker', 'gate_pattern_third_place'), CORE, "(ok or text.startswith('Exit code')) and (ran", 'ok and (ran', ('claude',)),
    (('gate_language_type_checker', 'gate_pattern_third_place'), CODEX, "for name in rules.TOOLS if tool == 'Bash' else ():", "for name in rules.TOOLS if tool == 'Bash' and ok else ():", ('codex', 'agy')),
    (('gate_language_type_checker', 'gate_pattern_third_place'), RULES, "if all(ONLY_HELP.search(re.sub(PLAIN, 'x', rest)) for rest in runs):", 'if not runs:'),
    (('gate_language_other_files',), CORE, "and path.exists() and not given.get('gone'))", "and not given.get('gone'))"),
    (('gate_language_other_files',), CORE, "and path.exists() and not given.get('gone'))", 'and path.exists())', ('codex',)),
    (('gate_language_no_use',), RULES, 'in ends), None) if is_code(path) else None', 'in ends), None)', ('claude',)),
    (('gate_language_other_files',), RULES, 'in ends), None) if is_code(path) else None', "in ends), 'pyright') if is_code(path) else None"),
    (('gate_language_not_installed', 'gate_pattern_not_installed', 'stop_language_not_installed'), CORE, ' or not shutil.which(tool)):', '):'),
    (('gate_language_cannot_start',), CORE, "('not started' in calls or ", '('),
    (('gate_pattern_third_place', 'gate_pattern_one_file'), CORE, "missing.append('ast-grep')", 'pass'),
    (('gate_pattern_third_place', 'gate_pattern_one_file'), CORE, 'rules.append(changes, row)', 'pass'),
    (('gate_pattern_third_place',), CORE, 'if found and row not in rows:', 'if found:'),
    (('gate_pattern_third_place',), CORE, "f'changes|{load(data.get(\"session_id\")).get(\"since\", 0)}'", "'changes'"),
    (('gate_pattern_one_file',), CORE, "rules.digest(f'{path}|{old}')", "rules.digest(f'{path}')"),
    (('gate_pattern_one_file',), RULES, 'found = old[:len(old) - end], new[:len(new) - end]', 'found = old, new'),
    (('gate_pattern_one_patch',), CORE, "in given.get('changes') or [", 'in [', ('codex',)),
    (('gate_pattern_other_changes',), RULES, 'return found if before != after else None', 'return found'),
    (('gate_pattern_other_changes',), RULES, 'return found if before != after else None', 'return found if before or after else None'),
    (('gate_pattern_appended_text',), AGY, "'old_string': '', 'new_string'", "'old_string': None, 'new_string'"),
    (('stop_test_failing_after_pass',), RULES, '(?:failed|failing|failures?', '(?:failed|failures?'),
    (('stop_test_no_test_ran',), RULES, '(?:skipped|xfailed)', '(?:xfailed)'),
    (('stop_test_no_test_ran',), RULES, r'OK \(skipped=\1\)', r'OK \(skipped=no\)'),
    (('stop_comment_toml_text', 'stop_comment_ruby_block'), RULES, "HASH - {'ps1', 'psm1', 'toml', 'rb'}, 'slash'", "HASH - {'ps1', 'psm1'}, 'slash'"),
    (('safe_log_hides_authorization',), RULES, 'auth(?:orization)?|cookie|credentials?)(?![a-z])', 'auth|cookie|credentials?)(?![a-z])'),
    (('gate_pattern_other_changes',), RULES, 'return is_code(path) and language(path) not in UNREAD', 'return is_code(path)'),
    (('stop_language_no_use',), CORE, 'left.update(language_problems(data, root, code))', 'pass'),
    (('stop_language_run_from_claude',), AGY, 'rules.tool_of = rules.grepped = lambda path: None', 'pass'),
    (('gate_named_missing', 'gate_named_line', 'gate_named_plugin', 'gate_named_tool'), CORE, "missing.append('named')", 'pass'),
    (('gate_named_line',), CORE, 'all(any(rules.declared(reply, name) for reply in said) for name in left)', 'False'),
    (('gate_named_tool',), RULES, 'def operated(item, tool, given):\n', 'def operated(item, tool, given):\n    return False\n'),
    (('gate_named_plugin',), RULES, 'def operated(item, tool, given):\n', 'def operated(item, tool, given):\n    return False\n', ('claude',)),
    (('gate_named_language_server',), RULES, "if tool == 'LSP' and Path", "if tool == 'none' and Path", ('claude',)),
    (('gate_named_language_server',), RULES, "in item.get('lsp', ())", "in item.get('lsp', ()) or tool == 'LSP'", ('claude',)),
    (('gate_named_language_server',), CORE, 'rules.operated(item, name, given) and not text.startswith(NO_SERVER)', 'rules.operated(item, name, given)', ('claude',)),
    (('gate_named_plugin',), CODEX, "or 'plugin' in item['kinds'] and any(", 'or False and any(', ('codex', 'agy')),
    (('start_named_table', 'gate_named_table', 'gate_named_table_skill', 'gate_named_table_server'), RULES, 'in tables().items():', 'in ():'),
    (('start_named_common_words',), RULES, 'manim motion npm', 'manim npm'),
    (('gate_named_table',), CORE, ' and whole in rules.plain(text)', '', ('claude',)),
    (('gate_named_table',), CORE, 'or whole and name in', 'or False and name in', ('claude',)),
    (('gate_named_table',), CODEX, 'and text in shown]', ']', ('codex', 'agy')),
    (('gate_named_table',), CODEX, 'for path in rules.tables().values()', 'for path in ()', ('codex', 'agy')),
    (('gate_named_table_skill',), RULES, "found[name.lower()].update(file=own['file'], skill=own['name'])", 'pass'),
    (('gate_named_table_server',), RULES, "add(name, 'server')", 'pass'),
    (('stop_named_missing',), CORE, 'left.update(named_problems(data, root, turn, state))', 'pass'),
    (('stop_named_line',), CORE, 'left = [name for name in unloaded if not rules.declared(said, name)]', 'left = unloaded'),
    (('stop_named_run_from_claude',), AGY, 'lean.items_in = lambda data: []', 'pass'),
    (('safe_log_content',), RULES, 'def hide(text):\n', 'def hide(text):\n    return text\n', ('codex', 'agy')),
    (('safe_log_failed_write',), RULES, 'LOST[session] = error', 'return'),
    (('safe_log_failed_write',), RULES, 'set_mark(told)', 'pass'),
    (('gate_research_inspect_project',), RULES, 'if not any(os.path.isdir(base / module)', 'if True or not any(os.path.isdir(base / module)'),
    (('gate_research_path_in_search_term',), CORE, 'pattern = search', 'pattern = False'),
    (('gate_research_printed_example',), RULES, 'SEARCH.search(command)', "SEARCH.search(str(given.get('command', '')))"),
    (('gate_research_http_error',), CORE, 'not http_error(text) and looked_up(', 'looked_up('),
    (('gate_research_issue_number_prefix',), CORE, 'cited(source, text) for source in sources', 'source in text for source in sources'),
    (('gate_research_windows_library',), CORE, '(cat|type|sed|head', '(cat|sed|head'),
    (('gate_research_same_page',), CORE, "word.partition('#')[0]", "word.partition('#')[0].partition('?')[0]"),
    (('gate_research_shell_comment',), RULES, r'(?<![^\s;&|(])\#[^\n]*|', ''),
    (('stop_test_name_in_loop',), RULES, 'for name, words, _ in LOOP.findall(command) if words.strip()', 'for name, words, _ in ()'),
    (('gate_skill_numbered_output',), RULES, r'^ *\d+(?:\t|: )', r'^ *\d+\t'),
    (('gate_language_cmd_wrapper',), RULES, 'WRAPPER.match(command, pos) if pos == start else None', 'None'),
    (('gate_language_windows_case',), RULES, 'prepared(command), re.I)', 'prepared(command))'),
    (('gate_language_print_build_step',), RULES, 'quoted[0].translate(MASK)', 'quoted[0]'),
    (('gate_language_powershell_text',), RULES, 'if shell:', 'if shell or not token[2]:'),
    (('gate_pattern_help_in_pattern',), RULES, "ONLY_HELP.search(re.sub(PLAIN, 'x', rest))", 'ONLY_HELP.search(rest)'),
    (('gate_pattern_quoted_instructions',), RULES, 'prepared(command), re.I)', 'command, re.I)'),
    (('stop_test_deleted_code_after_pass',), RULES, "modified[0] if modified else 0, base['time']", "now[0] if now else 0, base['time']"),
    (('stop_test_no_test_ran',), RULES, "TEST_EMPTY.subn('', plain)", 'plain, 0'),
    (('stop_test_compound_fail_after_pass',), RULES, 'passes >= runs else False', 'passes else False'),
    (('stop_test_quoted_path_with_space',), RULES, "match[0].replace(' ', '_')", 'match[0]'),
    (('gate_pattern_edits_list', 'gate_ste_edits_list'), AGY, "if name == 'edit_file' and (changes := edit_changes(args.get('Edits'))):", "if False and (changes := edit_changes(args.get('Edits'))):"),
    (('start_notes_from_subfolder',), CORE, '(cwd, rules.git_root(cwd))', '(cwd,)'),
    (('start_named_dotted_command',), RULES, "if word.startswith('/') and COMMAND.fullmatch(word) and word.rpartition('.')[2].lower() not in FILE_EXT:", 'if False:'),
    (('start_named_short_form_after_common',), RULES, 'for end, span in spans for find in (exact, loose)', 'for find in (exact, loose) for end, span in spans'),
    (('start_named_underscore_markdown',), RULES, "if start < after or prev == '-' or prev == '_' and edge(text[start - 2:start - 1] if start > 1 else ''):", "if start < after or prev in ('-', '_'):"),
    (('gate_named_bold_declared',), RULES, r""":[ \t*`'"“‘/／]{{0,8}}_{{0,2}}""", r""":\W{{0,4}}"""),
    (('stop_ste_single_quoted_vietnamese',), RULES, """ + r'''|(?<!\\w)'[^'\\n]+'(?!\\w)|‘[^’\\n]+’'''""", ''),
    (('stop_ste_reference_link_vietnamese',), RULES, "|' + REF_LINK", "'"),
    (('stop_icm_committed_change',), CORE, "others = [name for name in rules.changed_code(root, turn, state, lambda root, name: not rules.watched(root, name)) if name != 'commits that git could not list']",
     "others = [name for name in state[1] if not rules.watched(root, name) and (turn['files'].get(name) or [0])[0] != rules.stamp(root / name)]"),
    (('stop_icm_uppercase_extension',), CORE, "Path(name).suffix.lower() in ('.md', '.json')", "Path(name).suffix in ('.md', '.json')"),
    (('stop_silent_same_text_in_changed_file',), CORE, 'or hashed < 200)', ')'),
    (('stop_comment_powershell_herestring',), RULES, "('ps', r'''@([\"'])[ \\t]*\\r?\\n.*?(?:^\\1@|\\Z)|", "('ps', r'''"),
    (('stop_comment_html_script_comment',), RULES, "if mime in JS_TYPES:\n                        found.update(comments(body, 'js'))", 'pass'),
    (('stop_comment_html_quoted_marker',), RULES, r'<(?P<tag>script|style)\b(?P<attrs>[^>]*)>(?P<body>.*?)(?:</(?P=tag)\s*>|\Z)|', ''),
    (('stop_comment_slash_after_colon',), RULES, r"SLASHES = r'(?:(?<![:\\(])|(?<=[:(])(?=//(?:[ \t]|$))|(?<![a-zA-Z]:)(?<=:))//[^\n]*|/\*.*?\*/'", r"SLASHES = r'(?<![:\\(])//[^\n]*|/\*.*?\*/'"),
    (('stop_source_prose_false_pass',), CORE,
     "CLOSING = {'`Nguồn:` (what was reused or checked, and from where)': rules.Pattern(rf'{LABEL_LEAD}(?:nguồn(?: cũ)?|sources?){LABEL_TAIL}(?::|\\||$)|\\bnguồn(?: cũ)?{LABEL_TAIL}:', re.I | re.M),\n"
     "           '`Edge case:` (which ones are known, and which test covers them)': rules.Pattern(rf'{LABEL_LEAD}edge[ -]?cases?{LABEL_TAIL}(?::|\\||$)|\\bedge[ -]?cases?{LABEL_TAIL}:', re.I | re.M)}",
     "CLOSING = {'`Nguồn:` (what was reused or checked, and from where)': rules.Pattern(r'(?i)\\b(?:nguồn(?: cũ)?|sources?)\\W{0,4}(?::|\\n)'),\n"
     "           '`Edge case:` (which ones are known, and which test covers them)': rules.Pattern(r'(?i)\\bedge[ -]?cases?\\W{0,4}(?::|\\n)')}"),
    (('safe_log_hides_tokens',), RULES,
     r"    (r'\b(?:glpat-[\w.-]{16,}|(?:hf|npm)_[a-zA-Z0-9]{20,}|pypi-[\w.-]{20,}|(?:sk|rk)_(?:live|test)_[a-zA-Z0-9]{16,}|ya29\.[\w.-]{20,}|(?-i:ASIA)[a-zA-Z0-9]{16,})', '***'))]",
     "    (r'(?!)', '***'))]"),
]


def broken(found, source):
    _, file, old, new = found[:4]
    text = (source / file).read_text(encoding='utf-8')
    assert text.count(old) == 1, f'does not fit: {file} has the text {old[:60]!r} {text.count(old)} times. Correct BREAKS in scripts/hook_doctor.py'
    return text.replace(old, new)


def apply(found, target):
    (target / found[1]).write_text(broken(found, target), encoding='utf-8')


def preflight():
    lists = [('FAIL', owner, 'cases', f'no case for: {text}') for owner, text in uncovered()]
    lists += [row for found in BREAKS for row in [attempt(found[0][0], 'breaks', lambda: broken(found, HERE) and None)] if row[0] == 'FAIL']
    return [*lists, attempt('tests', 'check-icm.ps1', lambda: run_program('check-icm.ps1'))]


def remove(path):
    def unlock(call, name, _):
        os.chmod(name, 0o700)
        call(name)

    with suppress(OSError):
        shutil.rmtree(path, onexc=unlock)


def clear(folder):
    with ThreadPoolExecutor(WORKERS) as pool:
        for places in ('*/home/work/*/', '*/'):
            list(pool.map(remove, folder.glob(places)))


def belongs(name, wanted):
    found = re.findall(rf'(?<![A-Z0-9])(?:{"|".join(sorted(codes(), key=len, reverse=True))})(?![A-Z0-9])', code(name))
    return not wanted.isdisjoint(found)


def players(found, name):
    agents = CASES[name][2]
    if len(found) > 4:
        return [agent for agent in found[4] if agent in agents]
    return ['claude'] if found[1] in (RULES, CORE) and 'claude' in agents else [*agents]


def breaks(folder, rules=None):
    def one(number, found):
        names, file, old, new = found[:4]
        names = [name for name in names if not rules or belongs(name, rules)]
        label = f'"{" ".join(old.split())[:60]}" -> "{" ".join(new.split())[:60]}" in {file}'
        played = ', '.join(dict.fromkeys(agent for name in names for agent in players(found, name)))
        source = folder / f'{number}/hooks'
        try:
            copy_hooks(source)
            apply(found, source)
        except Exception as error:
            return [('FAIL', code_of(names[0]), played, str(error))]
        rows, homes = [], Homes(source.parent / 'play', source)
        for name in names:
            for agent in players(found, name):
                status, code, _, detail = play(name, agent, homes)
                if f'{name}: {NotInstalled.__name__}: ' in detail:
                    return [('FAIL', code, agent, f'this break stops the installation: {label}')]
                if f'{name}: {ENDED}: ' in detail:
                    return [('FAIL', code, agent, f'this break stops the hook: {label}')]
                rows.append(('PASS', code, agent, '') if status == 'FAIL' else ('FAIL', code, agent, f'{name} does not find this break: {label}'))
        errors = {row['error'] for log in homes.folder.rglob('mcsock-agent/log') for row in hook_audit.load(log)[0] if row.get('error')}
        return [('FAIL', code_of(names[0]), played, f'this break stops the hook with {min(errors)}: {label}')] if errors else rows

    def tidy(number, found):
        try:
            return one(number, found)
        finally:
            remove(folder / str(number))

    return [lambda number=number, found=found: tidy(number, found) for number, found in enumerate(BREAKS) if not rules or any(belongs(name, rules) for name in found[0])]


def prove(folder):
    with ThreadPoolExecutor(WORKERS) as pool:
        return [row for rows in pool.map(lambda job: job(), breaks(folder)) for row in rows]


KINDS = {'GATE-SKILL': {*SKILLS}, 'GATE-LANGUAGE': {*TOOLS[:-1]}, 'GATE-PATTERN': {'ast-grep'}, 'STOP-LANGUAGE': {'language'}, 'GATE-NAMED': {'named'}, 'STOP-NAMED': {'named'}, 'GATE-RESEARCH': {'research'}, 'GATE-ICM': {ICM}, 'GATE-STE': {STE}, 'GUARD-UPSTREAM': {'upstream'}, 'STOP-TEST': {'tests'}, 'STOP-COMMENT': {'comments'},
         'STOP-SOURCE': {'research', 'source'}, 'STOP-ICM': {'links'}, 'STOP-ICM-LOAD': {'icm-load'}, 'STOP-STE': {'ste-load', 'ste-lint', 'ste-language'}}


def unseen(rows, agent):
    gate, stop = set(), set()
    for row in rows:
        if row.get('agent') == agent and row.get('decision') == 'refused':
            gate.update(hook_audit.steps(row))
        elif row.get('agent') == agent and row.get('decision') == 'reminded' and 'files' in row:
            stop.update(row.get('left') or [])
    return [name for name, marks in KINDS.items() if not marks & (stop if name.startswith('STOP') else gate | stop & {'upstream'})]


def record_fields(agent, row):
    parts = row.get('message' if agent == 'claude' else 'payload')
    parts = parts if isinstance(parts, dict) else {}
    if agent == 'claude':
        content = parts.get('content')
        human = isinstance(row.get('origin'), dict) and row['origin'].get('kind') == 'human'
        if isinstance(content, str) and human:
            yield ('record', 'request'), {*row, *(f'message.{key}' for key in parts)}
        for block in content if isinstance(content, list) else []:
            kind = block.get('type') if isinstance(block, dict) else None
            if kind in ('tool_use', 'tool_result', 'text') and row.get('type') in ('user', 'assistant'):
                yield ('record', f'{row["type"]} {kind}'), {*row, *(f'message.{key}' for key in parts), *(f'block.{key}' for key in block)}
            if kind == 'tool_use' and isinstance(block.get('input'), dict):
                yield ('tool', block.get('name')), {*block['input']}
    elif agent == 'codex':
        item = parts.get('item') if isinstance(parts.get('item'), dict) else {}
        inside = [part for part in item.get('content') or [] if isinstance(part, dict)]
        kind = ' '.join(str(word) for word in (row.get('type'), parts.get('type'), item.get('type'), item.get('phase')) if word)
        yield ('record', kind), {*row, *(f'payload.{key}' for key in parts), *(f'item.{key}' for key in item), *(f'content.{key}' for part in inside for key in part)}
    else:
        yield ('record', row.get('type')), {*row}
        for call in row.get('tool_calls') or []:
            yield ('tool', call.get('name')), {*(call.get('args') or {})}


def fields_of(agent, files, rows):
    found = defaultdict(set)
    for row in rows:
        if row.get('agent') == agent:
            found['event', row['event']].update(key for key in ('session', 'cwd', 'turn', 'call', 'transcript') if row.get(key))
            if row.get('tool'):
                found['hook tool', row['tool']].add('tool')
    for file in files:
        for row, _ in hook_audit.records(file, b'{'):
            for kind, names in record_fields(agent, row):
                found[kind].update(names)
    return found


def differences(agent, sent, real):
    if not real:
        return 'SKIP', f'no session of {agent} is on this computer', []
    wrong = [f'{" ".join(map(str, kind))}: {", ".join(sorted(sent[kind] - real[kind]))}' for kind in sent if kind in real and sent[kind] - real[kind]]
    absent = sorted(' '.join(map(str, kind)) for kind in sent if kind not in real)
    return ('FAIL', f'simulated fields that no real event has: {"; ".join(wrong)}', absent) if wrong else ('PASS', '', absent)


def session_files(agent, days=14):
    folder, pattern = {'claude': (home_of('claude') / 'projects', '*/*.jsonl'), 'codex': (home_of('codex') / 'sessions', '**/*.jsonl'),
                       'agy': (Path.home() / '.gemini', 'antigravity*/brain/*/.system_generated/logs/transcript.jsonl')}[agent]
    return [file for file in folder.glob(pattern) if time.time() - file.stat().st_mtime < days * 86_400]


def compare_events(folder):
    results, rows = [], hook_audit.load()[0]
    for agent in ALL:
        home = folder / f'{agent}-full/home'
        sent = fields_of(agent, (home / 'work').glob('*.jsonl'), hook_audit.load(home / '.local/state/mcsock-agent/log')[0])
        for kind, names in SENT[agent].items():
            sent[kind].update(names)
        status, detail, absent = differences(agent, sent, fields_of(agent, session_files(agent), rows))
        results.append((status, 'REAL-EVENTS', agent, detail))
        print(f'Not confirmed by a real session [{agent}]: {", ".join(absent) or "nothing"}')
        print(f'No refusal or reminder in a real session [{agent}]: {", ".join(unseen(rows, agent)) or "nothing"}')
    return results


def skipped(text):
    found = re.search(r'(?m)^OK \(.*?skipped=(\d+)', text)
    return f'{found[1]} skipped' if found else None


def run_program(name):
    start = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File'] if name.endswith('.ps1') else [sys.executable, '-I', '-B', '-X', 'utf8']
    done = subprocess.run([*start, str(HERE / name)], capture_output=True, text=True, env={key: value for key, value in os.environ.items() if not key.upper().startswith('GIT_')},
                          encoding='utf-8', errors='replace', timeout=300)
    ran = name.endswith('.ps1') or re.search(r'(?m)^Ran [1-9]\d* tests?|^hook stress: [1-9]', done.stdout + done.stderr)
    assert done.returncode == 0 and ran, f'{(done.stdout + done.stderr).strip()[-3000:]}: run scripts/{name}'
    return skipped(done.stderr)


def programs():
    return [lambda name=name: [attempt('tests', name, lambda: run_program(name))] for name in ('test_agent_doctor.py', 'test_icm_structure.py')]


def run_tests(script, names, measured=False):
    done = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / script), *names], capture_output=True, text=True,
                          env={key: value for key, value in os.environ.items() if not key.upper().startswith('GIT_') and not (measured and key == FAST)},
                          encoding='utf-8', errors='replace', timeout=300)
    ran = re.search(r'(?m)^Ran (\d+) tests?', done.stderr)
    failed = re.findall(r'(?m)^(?:FAIL|ERROR): \w+ \((?:__main__\.)?([\w.]+)\)', done.stderr)
    assert done.returncode == 0 and ran and int(ran[1]), f'{len(failed)} failed {"" if failed else done.stderr[-300:]}: run python -X utf8 scripts/{script} {" ".join(failed)}'
    assert int(ran[1]) == len(names), f'{ran[1]} of {len(names)} tests ran'
    return skipped(done.stderr)


def coverage(script):
    done = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / script), '-k', COVERAGE], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300)
    first = re.search(r"Items in the first set but not the second:\n((?:'\w+'\n)+)", done.stderr)
    named = {code(name) for name in re.findall(r"'(\w+)'", first[1])} if first else set()
    if not done.returncode:
        return 'PASS', 'TESTS', script, ''
    if NO_HOOK and named == set(NO_HOOK) and 'Items in the second set' not in done.stderr:
        return 'GAP', 'TESTS', script, f'no test for the codes without a hook: {", ".join(NO_HOOK)}'
    return 'FAIL', 'TESTS', script, f'{COVERAGE} fails for {", ".join(sorted(named)) or "a different reason"}: run python -X utf8 scripts/{script} -k {COVERAGE}'


def tests_in(script):
    timed, others, loader = [], [], unittest.TestLoader()
    groups = loader.loadTestsFromName(Path(script).stem)
    if loader.errors:
        raise ImportError(str(loader.errors[0]).strip().splitlines()[-1])
    for group in groups:
        for test in group:
            code = inspect.getsource(getattr(test, test._testMethodName))
            (timed if 'perf_counter' in code else others).append(f'{type(test).__name__}.{test._testMethodName}')
    return timed, others


def suites(more=(), rules=None):
    alone, together, known, broken = [], [], [], []
    for script, shares in (('test_rule_hooks.py', 1), ('test_hook_doctor.py', 4), ('test_claude_hooks.py', 8), ('test_codex_hooks.py', 8), ('test_agy_hooks.py', 8), ('test_dsh_hooks.py', 1)):
        try:
            timed, others = tests_in(script)
        except Exception as error:
            broken.append(('FAIL', 'TESTS', script, f'{type(error).__name__}: {error}'))
            continue
        if rules:
            timed, others = ([name for name in names if belongs(name.partition('.test_')[2], rules)] for names in (timed, others))
        if any(name.endswith(COVERAGE) for name in others):
            known, others = [*known, script], [name for name in others if not name.endswith(COVERAGE)]
        alone += [(script, timed)] if timed else []
        together += [(script, others[start::shares]) for start in range(shares) if others[start::shares]]
    results = broken + [attempt('tests', script, lambda: run_tests(script, names, measured=True)) for script, names in alone]
    with ThreadPoolExecutor(WORKERS) as pool:
        jobs = [*(lambda part=part: [attempt('tests', part[0], lambda: run_tests(*part))] for part in together), *(lambda script=script: [coverage(script)] for script in known), *more]
        return results + [row for rows in pool.map(lambda job: job(), jobs) for row in rows]


def only(folder, rules):
    results = [row for row in conformance(folder / 'install') if row[1] in {*rules, 'INSTALL'}] if rules & set(FIRST) else []
    homes = Homes(folder / 'cases', HERE)
    plays = [lambda name=name, agent=agent: [play(name, agent, homes)] for name in CASES if belongs(name, rules) for agent in CASES[name][2]]
    with patch.dict(os.environ, {FAST: '1'}):
        return results + suites([*breaks(folder / 'breaks', rules), *plays], rules)


def main(args):
    if not __debug__ or Path(tempfile.gettempdir()).resolve().is_relative_to(REPO):
        sys.exit('Run without -O, and with a temporary folder outside this repository')
    if args == ['--serve']:
        return serve()
    begun, quick, one = time.perf_counter(), args == ['--quick'], args[1:] if args[:1] == ['--case'] else None
    rules = {code(name) for name in args[1:]} if args[:1] == ['--only'] else None
    if rules is not None and not (rules and rules <= codes()):
        sys.exit(f'Expected --only <rule>, one or more times. Rules: {", ".join(sorted(codes()))}')
    if args and not quick and not rules and args not in (['--prove'], ['--fast']) and not (one and len(one) == 2 and one[0] in CASES and one[1] in CASES[one[0]][2]):
        sys.exit('Expected no option, --fast, --quick, --prove, --only <rule> or --case <name> <agent>. Cases:\n' + '\n'.join(f'  {name}: {", ".join(row[2])}' for name, row in CASES.items()))
    os.environ.pop(FAST, None)
    first = [] if args else preflight()
    with tempfile.TemporaryDirectory(prefix='hook-doctor-', ignore_cleanup_errors=True) as folder:
        folder = Path(folder).resolve()
        if one:
            results = play_all(folder, one[:1], one[1:], tell=print)
            print(f'{results[0][0]} {results[0][1]} [{one[1]}]')
        elif rules:
            results = only(folder, rules)
        elif args == ['--prove']:
            with patch.dict(os.environ, {FAST: '1'}):
                results = prove(folder)
        elif args or not any(row[0] == 'FAIL' for row in first):
            results = [*first, *conformance(folder / 'install')]
            if args == ['--fast']:
                os.environ[FAST] = '1'
            results += play_all(folder / 'cases')
            results += compare_events(folder / 'cases')
            clear(folder / 'cases')
            if not args:
                results.append(attempt('tests', 'hook_stress.py', lambda: run_program('hook_stress.py')))
                with patch.dict(os.environ, {FAST: '1'}):
                    results += suites([*programs(), *breaks(folder / 'breaks')])
        else:
            results = first
            print('The long checks did not start, because a list or a document has a defect.')
    if quick or args == ['--fast']:
        for owner, text in uncovered():
            print(f'No case for {owner}: {text}')
    if args == ['--fast']:
        results += suites()
    if quick:
        print('Not run: the test suites.')
    if args == ['--fast']:
        print('The hooks did not start as separate programs. Run the doctor without an option before a commit.')
    if rules:
        print('Only the cases, tests and breaks with the name of the rule ran. Run the doctor without an option before a commit.')
    while IDLE:
        IDLE.pop().kill()
    for status in ('SKIP', 'WAIT', 'GAP', 'FAIL'):
        for _, name, agent, detail in [row for row in results if row[0] == status]:
            print(f'{status} {name} [{agent}]: {detail}')
    count = {status: sum(row[0] == status for row in results) for status in ('PASS', 'FAIL', 'GAP', 'WAIT', 'SKIP')}
    print(f'hook doctor: {count["PASS"]} passed, {count["FAIL"]} failed, {count["GAP"]} known gaps, {count["WAIT"]} waiting, {count["SKIP"]} skipped in {time.perf_counter() - begun:.0f} s')
    return 1 if count['FAIL'] else 2 if count['GAP'] else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
