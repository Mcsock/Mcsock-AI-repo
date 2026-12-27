from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import inspect
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import uuid

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
REPO = HERE.parent
CONSTITUTION = REPO / '.specify/memory/constitution.md'
OURS = {'claude': '__import__("claude_hooks")', 'codex': '/codex_hooks.py" run', 'agy': '/agy_hooks.py'}
KEEP = {'type': 'command', 'command': 'echo keep', 'timeout': 5}
SKILLS = ('karpathy-guidelines', 'ponytail')
PASSED, FAILED = 'Ran 3 tests in 0.1s\n\nOK', 'Ran 3 tests in 0.1s\n\nFAILED (failures=1)'
TEST = 'python -m pytest -q'
SLOW = 3000
WORKERS = 6
PLAYERS = 10


def shapes(event, text):
    if event == 'PreToolUse':
        return {'hookSpecificOutput': {'hookEventName': event, 'permissionDecision': 'deny', 'permissionDecisionReason': text}}
    if event in ('SessionStart', 'SubagentStart'):
        return {'hookSpecificOutput': {'hookEventName': event, 'additionalContext': text}}
    return {'decision': 'block', 'reason': text} if event == 'Stop' else None


def agy_shapes(event, text):
    if event == 'SessionStart':
        return {'injectSteps': [{'systemMessage': {'systemMessage': text}}]}
    return {'PreToolUse': {'decision': 'deny', 'reason': text}, 'Stop': {'decision': 'continue', 'reason': text}}.get(event)


def claude_shapes(event, text):
    if event in ('SessionStart', 'SubagentStart', 'Stop'):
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


def execute(item, payload, env, cwd):
    command = [item['command'], *item['args']] if 'args' in item else item['command']
    return subprocess.run(command, input=payload, capture_output=True, env=env, cwd=cwd, timeout=item['timeout'],
                          shell=isinstance(command, str))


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
        drop = {'CODEX_HOME', 'SPECIFY_FEATURE_DIRECTORY', 'USERPROFILE', 'HOME', 'TEMP', 'TMP', 'TMPDIR'}
        self.env = {key: value for key, value in os.environ.items() if key.upper() not in drop and not key.upper().startswith('GIT_')}
        self.env.update(dict.fromkeys(('USERPROFILE', 'HOME'), str(self.home)), **dict.fromkeys(('TEMP', 'TMP', 'TMPDIR'), str(self.temp)))

    def setup(self, mode):
        script = self.source / f'{self.agent}_hooks.py'
        done = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(script), mode], env=self.env, capture_output=True, text=True, timeout=60)
        assert done.returncode == 0, f'{mode} failed: {done.stderr[-300:]}'
        return self.read()

    def read(self):
        return json.loads(self.config.read_text(encoding='utf-8-sig')) if self.config.exists() else {}


class Agent:
    shape = staticmethod(shapes)
    notice = staticmethod(lambda text: {'systemMessage': text})

    def __init__(self, box, case):
        self.box, self.sid, self.turn, self.fired, self.notices = box, uuid.uuid4().hex, 0, 0, []
        self.new_call()
        self.project = box.home / 'work' / case
        self.project.mkdir(parents=True)
        self.log = self.project.with_suffix('.jsonl')
        self.log.touch()
        self.put('README.md', 'x\n')
        self.begin()
        self.request()

    def begin(self):
        pass

    def new_call(self):
        self.call_id = f'call_{uuid.uuid4().hex}'

    def others(self):
        return []

    def request(self, text='do the task'):
        self.turn, self.text = self.turn + 1, text

    def put(self, name, text):
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return path

    def git(self):
        for args in (['init', '-q'], ['add', '.'], ['-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'x']):
            subprocess.run(['git', *args], cwd=self.project, env=self.box.env, check=True, capture_output=True, timeout=30)

    def fire(self, event, key, data):
        said = None
        for name, matcher, item in registered(self.box.live, self.box.agent):
            if name != event or matcher and key is not None and not re.search(matcher, key):
                continue
            self.fired += 1
            done = execute(item, json.dumps(data).encode(), self.box.env, self.project)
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


class Claude(Agent):
    shape = staticmethod(claude_shapes)

    def row(self, **row):
        stamp = datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
        with self.log.open('a', encoding='utf-8') as file:
            file.write(json.dumps({'timestamp': stamp, 'cwd': str(self.project), **row}) + '\n')

    def request(self, text='do the task'):
        super().request(text)
        self.fire('UserPromptSubmit', None, self.data('UserPromptSubmit', prompt=text))
        self.row(type='user', origin={'kind': 'human'}, message={'content': text})

    def say(self, text):
        self.row(type='assistant', message={'content': [{'type': 'text', 'text': text}]})

    def data(self, event, **more):
        return {'hook_event_name': event, 'session_id': self.sid, 'transcript_path': str(self.log), 'cwd': str(self.project),
                'prompt_id': f'p{self.turn}', **more}

    def writing(self, name, text):
        return 'Write', {'file_path': str(self.project / name), 'content': text}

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
        self.fire('UserPromptSubmit', None, self.data('UserPromptSubmit', prompt=text))

    def item(self, **item):
        self.row('event_msg', type='item_completed', turn_id=f't{self.turn}', item=item)

    def say(self, text):
        self.item(type='AgentMessage', phase='commentary', content=[{'type': 'Text', 'text': text}])

    def data(self, event, **more):
        return {'hook_event_name': event, 'session_id': self.sid, 'transcript_path': str(self.log), 'cwd': str(self.project),
                'turn_id': f't{self.turn}', **more}

    def writing(self, name, text):
        path = self.project / name
        old = path.read_text(encoding='utf-8').splitlines() if path.is_file() else None
        lines = [f'*** {"Add" if old is None else "Update"} File: {path}', *(['@@'] if old else []),
                 *(f'-{line}' for line in old or []), *(f'+{line}' for line in text.splitlines())]
        return 'apply_patch', {'command': '\n'.join(['*** Begin Patch', *lines, '*** End Patch'])}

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
        return self.fire('SessionStart', source, self.data('SessionStart', source=source))

    def stop(self, again=False, said='', **more):
        return self.fire('Stop', None, self.data('Stop', stop_hook_active=again, last_assistant_message=said, **more))


class Agy(Agent):
    shape = staticmethod(agy_shapes)
    notice = staticmethod(lambda text: {'decision': 'allow', 'reason': text})
    child = ''

    def data(self, event, **more):
        return {'hookEventName': event, 'conversationId': self.child or self.sid, 'rootConversationId': self.sid, 'cwd': str(self.project),
                'transcriptPath': str(self.log), 'lastUserInput': '' if self.child else self.text, **more}

    def request(self, text='do the task'):
        super().request(text)
        self.invoke()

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
    assert not reason, f'was stopped, expected it to pass: {reason[:300]}'


def safe_input(a):
    items = registered(a.box.live, a.box.agent)
    for event, _, item in items:
        for payload in (b'', b'[]', b'{"tool_name": 1}'):
            done = execute(item, payload, a.box.env, a.project)
            assert done.returncode == 0, f'{event} with input {payload} exits with {done.returncode}'
            assert isinstance(json.loads(done.stdout.strip() or b'{}'), dict), f'{event} with input {payload} prints {done.stdout[:200]}'
            assert not re.search(rb'"(?:deny|block|continue)"', done.stdout), f'{event} with input {payload} refuses: {done.stdout[:200]}'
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
    if agent == 'codex' and os.environ.get('CODEX_HOME'):
        return Path(os.environ['CODEX_HOME'])
    return Path.home() / Path(CONFIG[agent]).parent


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
    with ThreadPoolExecutor(PLAYERS) as pool:
        jobs = [pool.submit(attempt, 'live_trust', 'codex', live_trust)]
        for agent, box in boxes.items():
            jobs.append(pool.submit(attempt, 'safe_input', agent, lambda agent=agent, box=box: safe_input(AGENTS[agent](box, 'safe_input'))))
            jobs.append(pool.submit(attempt, 'safe_install', agent, lambda agent=agent: safe_install(agent, folder / f'{agent}-install')))
            jobs.append(pool.submit(attempt, 'live_match', agent, lambda agent=agent, box=box: live_match(agent, box)))
        results += [job.result() for job in jobs]
    for agent, box in boxes.items():
        results.append(attempt('safe_speed', agent, lambda: safe_speed(AGENTS[agent](box, 'safe_speed'))))
    return results


def run_tests(script, names):
    done = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / script), *names], capture_output=True, text=True,
                          env={key: value for key, value in os.environ.items() if not key.upper().startswith('GIT_')},
                          encoding='utf-8', errors='replace', timeout=300)
    ran = re.search(r'(?m)^Ran (\d+) tests?', done.stderr)
    failed = re.findall(r'(?m)^(?:FAIL|ERROR): \w+ \((?:__main__\.)?([\w.]+)\)', done.stderr)
    assert done.returncode == 0 and ran and int(ran[1]), f'{len(failed)} failed {"" if failed else done.stderr[-300:]}: run python -X utf8 scripts/{script} {" ".join(failed)}'
    assert int(ran[1]) == len(names), f'{ran[1]} of {len(names)} tests ran'


def tests_in(script):
    timed, others = [], []
    for group in unittest.defaultTestLoader.loadTestsFromName(Path(script).stem):
        for test in group:
            code = inspect.getsource(getattr(test, test._testMethodName))
            (timed if 'perf_counter' in code else others).append(f'{type(test).__name__}.{test._testMethodName}')
    return timed, others


def suites():
    alone, together = [], []
    for script, shares in (('test_rule_hooks.py', 1), ('test_hook_doctor.py', 1), ('test_claude_hooks.py', 5), ('test_codex_hooks.py', 5), ('test_agy_hooks.py', 5)):
        timed, others = tests_in(script)
        alone += [(script, timed)] if timed else []
        together += [(script, others[start::shares]) for start in range(shares)]
    results = [attempt('tests', script, lambda: run_tests(script, names)) for script, names in alone]
    with ThreadPoolExecutor(WORKERS) as pool:
        return results + list(pool.map(lambda part: attempt('tests', part[0], lambda: run_tests(*part)), together))


def main(quick):
    if not __debug__ or Path(tempfile.gettempdir()).resolve().is_relative_to(REPO):
        sys.exit('Run without -O, and with a temporary folder outside this repository')
    begun = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix='hook-doctor-', ignore_cleanup_errors=True) as folder:
        results = conformance(Path(folder).resolve())
    if not quick:
        results += suites()
        for name in dict.fromkeys(row[1] for row in results):
            print(f'{name:16}' + '  '.join(f'{agent} {status}' for status, found, agent, _ in results if found == name))
        print()
    if quick:
        print('Not run: the test suites, where the rules are played.')
    for status, name, agent, detail in results:
        if status != 'PASS':
            print(f'{status} {name} [{agent}]: {detail}')
    count = [sum(row[0] == status for row in results) for status in ('PASS', 'FAIL', 'WAIT', 'SKIP')]
    print(f'hook doctor: {count[0]} passed, {count[1]} failed, {count[2]} waiting, {count[3]} skipped in {time.perf_counter() - begun:.0f} s')
    return 1 if count[1] else 0


if __name__ == '__main__':
    sys.exit(main('--quick' in sys.argv[1:]))
