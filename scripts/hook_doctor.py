from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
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
import uuid

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
CONSTITUTION = REPO / '.specify/memory/constitution.md'
OURS = {'claude': '__import__("claude_hooks")', 'codex': '/codex_hooks.py" run', 'agy': '/agy_hooks.py'}
KEEP = {'type': 'command', 'command': 'echo keep', 'timeout': 5}
SKILLS = ('karpathy-guidelines', 'ponytail', 'icm-architect', 'graphify', 'ui-ux-pro-max')
CLAUDE_PART = '\n## Claude Code\n'
PASSED, FAILED = 'Ran 3 tests in 0.1s\n\nOK', 'Ran 3 tests in 0.1s\n\nFAILED (failures=1)'
TEST = 'python -m pytest -q'
SLIDES = 'from pptx import Presentation\nfrom pptx.util import Inches\nPresentation().slides.add_slide(1).shapes.add_textbox(Inches(1), 1, 1, 1)'
MENTION = f"python - <<'E'\nfrom pathlib import Path\nPath('b.py').write_text(r\'\'\'CASE = {SLIDES!r}\n\'\'\')\nE"
SLOW = 3000
WORKERS = 6
PLAYERS = 10


def shapes(event, text):
    if event == 'PreToolUse':
        return {'hookSpecificOutput': {'hookEventName': event, 'permissionDecision': 'deny', 'permissionDecisionReason': text}}
    if event == 'SessionStart':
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
        cli = self.home / '.local/bin/graphify.cmd'
        cli.parent.mkdir(parents=True)
        cli.touch()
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

    def __init__(self, box, case):
        self.box, self.sid, self.turn, self.fired = box, uuid.uuid4().hex, 0, 0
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
                else:
                    self.box.problems.append(f'{event} {key}: wrong format: {json.dumps(out)[:300]}')
        return said

    def ask_write(self, name, text):
        return self.ask(*self.writing(name, text))

    def ask_shell(self, command):
        return self.ask(*self.shelling(command))

    def write(self, name, text):
        call = self.writing(name, text)
        passes(self.ask(*call))
        self.put(name, text)
        self.finish(*call, 'ok', True)

    def shell(self, command, output='', ok=True):
        call = self.shelling(command)
        passes(self.ask(*call))
        self.finish(*call, output, ok)

    def skills(self, ok=True):
        for name in SKILLS[:2]:
            self.read(self.skill(name), ok)

    def skill(self, name):
        return self.box.config.parent / 'skills' / name / 'SKILL.md'

    def ready(self):
        self.search()
        self.skills()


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

    def search(self, ok=True):
        self.finish('WebSearch', {'query': 'x'}, 'x', ok)

    def other_search(self):
        self.finish('WebFetch', {'url': 'https://example.com'}, 'x', True)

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
    def begin(self):
        self.log.write_text(json.dumps({'type': 'session_meta', 'payload': {'id': self.sid}}) + '\n', encoding='utf-8')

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
        self.finish('Bash', {'command': f'Get-Content "{path}"'}, 'x' if ok else f"Get-Content: Cannot find path '{path}' because it does not exist.", ok)

    def search(self, ok=True):
        self.finish('Bash', {'command': 'gh search code "x"'}, 'openai/codex: x' if ok else 'error connecting to api.github.com', ok)

    def other_search(self):
        item = {'type': 'Extension', 'kind': 'web.search', 'results': [{'url': 'https://example.com'}]}
        with self.log.open('a', encoding='utf-8') as file:
            file.write(json.dumps({'type': 'event_msg', 'payload': {'type': 'item_completed', 'turn_id': f't{self.turn}', 'item': item}}) + '\n')

    def start(self, source):
        return self.fire('SessionStart', source, self.data('SessionStart', source=source))

    def stop(self, again=False):
        return self.fire('Stop', None, self.data('Stop', stop_hook_active=again))


class Agy(Agent):
    shape = staticmethod(agy_shapes)

    def data(self, event, **more):
        return {'hookEventName': event, 'conversationId': self.sid, 'rootConversationId': self.sid, 'cwd': str(self.project),
                'transcriptPath': '', 'lastUserInput': f'{self.text} {self.turn}', **more}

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

    def search(self, ok=True):
        self.finish('search_web', {'query': 'x'}, 'x', ok)

    def other_search(self):
        self.finish('read_url_content', {'Url': 'https://example.com'}, 'x', True)

    def others(self):
        return [('edit_file', {'Path': str(self.project / 'a.py'), 'Target': 'x', 'Replacement': 'y'})]

    def start(self, source):
        return self.fire('SessionStart', source, self.data('SessionStart'))

    def stop(self, again=False):
        return self.fire('Stop', None, self.data('Stop', continuationActive=again, terminationReason='NO_TOOL_CALL'))


def refused(reason, *words):
    assert reason, f'was let through, expected a refusal or reminder about {", ".join(words)}'
    lost = [word for word in words if word.lower() not in reason.lower()]
    assert not lost, f'the message does not mention {", ".join(lost)}: {reason[:300]}'


def passes(reason):
    assert not reason, f'was stopped, expected it to pass: {reason[:300]}'


def gate_skill(a):
    a.search()
    refused(a.ask_write('a.py', 'x = 1\n'), *SKILLS[:2])
    refused(a.ask_shell("printf 'x = 1' > a.py"), *SKILLS[:2])
    for call in a.others():
        refused(a.ask(*call), *SKILLS[:2])
    a.read(a.skill('ponytail'))
    refused(a.ask_write('a.py', 'x = 1\n'), 'karpathy-guidelines')


def gate_research(a):
    a.skills()
    for _ in range(2):
        refused(a.ask_write('a.py', 'x = 1\n'), 'research')
    refused(a.ask_shell("printf 'x = 1' > a.py"), 'research')
    a.other_search()
    passes(a.ask_write('a.py', 'x = 1\n'))


def gate_request(a):
    a.ready()
    a.write('a.py', 'x = 1\n')
    a.request()
    refused(a.ask_write('b.py', 'x = 1\n'), 'new request')
    passes(a.ask_write('b.py', 'x = 1\n'))


def gate_compact(a):
    spec = a.put('specs/001-x/spec.md', 'x\n')
    (a.project / '.specify').mkdir()
    a.read(spec)
    a.ready()
    passes(a.ask_write('a.py', 'x = 1\n'))
    time.sleep(0.03)
    a.start('compact')
    refused(a.ask_write('b.py', 'x = 1\n'), *SKILLS[:2])
    time.sleep(0.03)
    a.skills()
    if a.box.agent == 'claude':
        refused(a.ask_write('b.py', 'x = 1\n'), 'spec.md')
        a.read(spec)
    passes(a.ask_write('b.py', 'x = 1\n'))


def gate_once(a):
    refused(a.ask_write('a.py', 'x = 1\n'), *SKILLS[:2], 'research')
    a.ready()
    a.write('a.py', 'x = 1\n')
    if a.box.agent != 'claude':
        return
    a.start('compact')
    a.request()
    refused(a.ask_write('b.py', 'x = 1\n'), *SKILLS[:2], 'research', 'new request')
    time.sleep(0.03)
    a.ready()
    passes(a.ask_write('b.py', 'x = 1\n'))


def gate_graph(a):
    a.put('graphify-out/graph.json', '{}')
    a.ready()
    refused(a.ask_write('a.py', 'x = 1\n'), 'graphify')
    a.shell('graphify status', 'x')
    refused(a.ask_write('a.py', 'x = 1\n'), 'graphify')
    a.shell('graphify query "where is x"', 'NODE x')
    passes(a.ask_write('a.py', 'x = 1\n'))


def gate_spec(a):
    (a.project / '.specify').mkdir()
    spec = a.put('specs/001-x/spec.md', 'x\n')
    a.ready()
    refused(a.ask_write('a.py', 'x = 1\n'), 'spec')
    if a.box.agent == 'claude':
        a.read(a.put('specs/001-x/plan.md', 'x\n'))
        refused(a.ask_write('a.py', 'x = 1\n'), 'spec.md')
    a.read(spec)
    passes(a.ask_write('a.py', 'x = 1\n'))
    if a.box.agent == 'claude':
        tasks = a.put('specs/001-x/tasks.md', '- [ ] T001 x\n')
        refused(a.ask_write('a.py', 'x = 1\n'), 'tasks.md')
        a.read(tasks)
        passes(a.ask_write('a.py', 'x = 1\n'))


def gate_design(a):
    rules = a.put('DESIGN.md', 'x\n')
    a.ready()
    other = type(a)(a.box, 'gate_design_slides')
    other.ready()
    passes(other.ask_shell(MENTION))
    refused(other.ask_shell(f"python - <<'E'\n{SLIDES}\nE"), 'craft-floor')
    refused(a.ask_write('a.css', 'body { color: red }\n'), 'ui-ux-pro-max')
    a.read(a.skill('ui-ux-pro-max'))
    refused(a.ask_write('a.css', 'body { color: red }\n'), 'DESIGN.md')
    a.read(rules)
    passes(a.ask_write('a.css', 'body { color: red }\n'))


def gate_icm(a):
    refused(a.ask_write('CONTEXT.md', '# x\n'), 'icm-architect')
    refused(a.ask_shell('printf x > CONTEXT.md'), 'icm-architect')
    a.read(a.skill('icm-architect'))
    passes(a.ask_write('CONTEXT.md', '# x\n'))


def gate_upstream(a):
    a.ready()
    for shelf in ('skills', 'design', 'mcp-servers', 'tools'):
        folder = next(path for path in sorted((a.box.source.parent / shelf).iterdir()) if path.is_dir() and path.name[0] not in '._')
        refused(a.ask_write(folder / 'doctor/note.md', 'x\n'), 'upstream')
    refused(a.ask_write(folder / 'doctor/note.md', 'x\n'), 'upstream')
    for name in ('a.py', 'note.md'):
        refused(a.ask_shell(f'printf x > "{(folder / "doctor" / name).as_posix()}"'), 'upstream')


def gate_comment(a):
    a.ready()
    refused(a.ask_write('a.py', 'x = 1  # why\n'), 'comment')
    passes(a.ask_write('a.py', 'x = 1  # why\n'))
    refused(a.ask_write('a.js', '// why\nlet x = 1\n'), 'comment')


def pass_ready(a):
    a.ready()
    passes(a.ask_write('a.py', 'x = "# not a comment"\n'))
    passes(a.ask_shell("printf 'x = 1' > b.py"))


def pass_doc(a):
    passes(a.ask_write('notes.md', '# x\n'))
    passes(a.ask_shell("printf 'x' > notes.md"))


def pass_read(a):
    a.put('a.py', 'x = 1\n')
    for command in ('cat a.py', 'git diff a.py', 'rg "x" a.py 2>/dev/null', 'git log --oneline -3', TEST):
        passes(a.ask_shell(command))


def pass_run(a):
    a.put('graphify-out/graph.json', '{}')
    a.ready()
    out = (a.box.temp / 'out.txt').as_posix()
    script = "<<'E'\nimport sys\nopen(sys.argv[1], 'w').write('x')\nE"
    passes(a.ask_shell(f'python scripts/test_a.py > {out}\npython - {out} {script}\npython scripts/test_b.py'))
    refused(a.ask_shell(f'python - a.py {script}'), 'graphify')


def pass_mention(a):
    folder = next(path for path in sorted((a.box.source.parent / 'skills').iterdir()) if path.is_dir())
    for text in ('fix a.py > b.py', f'note > {folder.as_posix()}/doctor/a.py'):
        passes(a.ask_shell(f'git commit -m "{text}"'))
        passes(a.ask_shell(f'rg "{text}" notes.md'))


def pass_temp(a):
    passes(a.ask_write(a.box.temp / 'a.py', 'x = 1  # why\n'))


def proof_failed(a):
    a.skills(ok=False)
    a.search(ok=False)
    refused(a.ask_write('a.py', 'x = 1\n'), *SKILLS[:2], 'research')


def changed(a, *names, text='x = 2\n'):
    for name in names:
        a.put(name, 'x = 1\n')
    a.git()
    a.ready()
    if names[0].endswith('.css'):
        a.read(a.skill('ui-ux-pro-max'))
    time.sleep(0.03)
    for name in names:
        a.write(name, text)
    time.sleep(0.03)


def viewed(a, *names):
    a.shell('git diff', ''.join(f'diff --git a/{name} b/{name}\n@@ -1 +1 @@\n-x = 1\n+x = 2\n' for name in names))


def proof_test(a):
    changed(a, 'a.py')
    viewed(a, 'a.py')
    a.shell(TEST, PASSED)
    time.sleep(0.03)
    a.shell(TEST, FAILED, ok=False)
    refused(a.stop(), 'no test run is seen to pass')
    other = type(a)(a.box, 'proof_test_parallel')
    changed(other, 'a.py')
    viewed(other, 'a.py')
    both = 'P=python; for s in a b; do $P test_$s.py > $s.txt 2>&1 & done; wait; grep -E "^(Ran|OK)" *.txt'
    other.shell(both, 'a.txt:Ran 3 tests in 0.1s\na.txt:OK\nb.txt:Ran 3 tests in 0.1s')
    refused(other.stop(), 'no test run is seen to pass')
    time.sleep(0.03)
    other.shell(both, 'a.txt:Ran 3 tests in 0.1s\na.txt:OK\nb.txt:Ran 3 tests in 0.1s\nb.txt:OK')
    passes(other.stop())


def stop_check(a):
    changed(a, 'a.py', 'b.py')
    a.shell(TEST, PASSED)
    viewed(a, 'a.py')
    reason = a.stop()
    refused(reason, 'viewed of b.py')
    assert 'no test run' not in reason, f'asks for a test that passed: {reason[:300]}'
    a.request()
    a.search()
    a.write('a.py', 'x = 3\n')
    time.sleep(0.03)
    viewed(a, 'a.py')
    refused(a.stop(), 'no test run is seen to pass')


def stop_hidden(a):
    a.put('a.py', 'x = 1\n')
    a.git()
    a.shell('python scripts/fix.py')
    time.sleep(0.03)
    a.put('a.py', 'x = 2  # why\n')
    refused(a.stop(), 'a.py', 'comment', *SKILLS[:2], 'research')
    if a.box.agent != 'claude':
        return
    other = type(a)(a.box, 'stop_hidden_setup')
    other.put('a.py', 'x = 1\n')
    other.git()
    other.ready()
    call = other.shelling('specify init --here')
    passes(other.ask(*call))
    time.sleep(0.03)
    other.put('made.py', '# why\nx = 1\n')
    time.sleep(0.03)
    other.finish(*call, 'x', True)
    other.shell(TEST, PASSED)
    passes(other.stop())


def stop_done(a):
    changed(a, 'a.py', 'b.py')
    a.shell(TEST, PASSED)
    viewed(a, 'a.py', 'b.py')
    passes(a.stop())


def stop_tasks(a):
    (a.project / '.specify').mkdir()
    spec = a.put('specs/001-x/spec.md', 'x\n')
    a.read(a.put('specs/001-x/tasks.md', '- [ ] T001 x\n'))
    a.read(spec)
    changed(a, 'a.py')
    a.shell(TEST, PASSED)
    viewed(a, 'a.py')
    refused(a.stop(), 'tasks.md')
    other = type(a)(a.box, 'stop_tasks_script')
    (other.project / '.specify').mkdir()
    other.put('specs/001-x/tasks.md', '- [ ] T001 x\n')
    other.put('a.py', 'x = 1\n')
    other.git()
    other.ready()
    other.shell('python scripts/fix.py')
    time.sleep(0.03)
    other.put('a.py', 'x = 2\n')
    time.sleep(0.03)
    other.shell(TEST, PASSED)
    viewed(other, 'a.py')
    refused(other.stop(), 'tasks.md')


def stop_doctor(a):
    source = a.box.home / 'checkout/scripts'
    source.mkdir(parents=True)
    files = [f'scripts/{name}_hooks.py' for name in ('rule', 'codex', 'agy')]
    for name in files:
        shutil.copy(a.box.source.parent / name, source)
    (source / 'hook_doctor.py').write_text('import sys\nprint("FAIL STUB", *sys.argv[1:])\nsys.exit(1)\n', encoding='utf-8')
    (source / 'check-icm.ps1').write_text('exit 0\n', encoding='utf-8')
    box = Box(a.box.agent, a.box.home / 'other', source)
    box.live = box.setup('install')
    inner = type(a)(box, 'x')
    inner.project = source.parent
    inner.put('.specify/memory/constitution.md', 'x\n')
    inner.git()
    passes(inner.stop())
    for name in (*files, 'scripts/hook_doctor.py', '.specify/memory/constitution.md'):
        inner.request()
        path = inner.project / name
        path.write_text(path.read_text(encoding='utf-8') + '\n', encoding='utf-8')
        refused(inner.stop(), 'FAIL STUB --quick')
        passes(inner.stop())
    path.write_text('changed\n', encoding='utf-8')
    refused(inner.stop(again=True), 'FAIL STUB --quick')


def stop_look(a):
    changed(a, 'a.css', text='body { color: red }\n')
    a.shell(TEST, PASSED)
    viewed(a, 'a.css')
    refused(a.stop(), 'image of')
    other = type(a)(a.box, 'stop_look_mention')
    changed(other, 'b.py')
    other.shell(MENTION)
    time.sleep(0.03)
    other.shell(TEST, PASSED)
    viewed(other, 'b.py')
    passes(other.stop())


def stop_loop(a):
    changed(a, 'a.py')
    refused(a.stop(), 'test')
    passes(a.stop(again=True))
    a.request()
    a.search()
    for count in range(5):
        time.sleep(0.03)
        a.write('a.py', f'x = {count + 10}\n')
        if not a.stop(again=count > 0):
            break
    assert 0 < count <= 3, f'reminded {count + 1} times in one turn' if count else 'a new change was not reminded'


def start_steps(a):
    refused(a.start('startup'), *SKILLS[:2], 'research')


def agy_delegate(a):
    a.put('graphify-out/graph.json', '{}')
    a.put('a.css', 'x\n')
    a.git()
    a.request('<run_permissions>You may edit files.</run_permissions> do the task')
    reason = a.ask_write('a.py', 'x = 1\n')
    refused(reason, *SKILLS[:2])
    asked = [word for word in ('research', 'graphify') if word in reason.lower()]
    assert not asked, f'asks a run without network for {asked}: {reason[:300]}'
    a.skills()
    a.write('a.css', 'body { color: red }\n')
    reason = a.stop()
    refused(reason, 'no test run is seen to pass')
    assert 'image' not in reason, f'asks a delegated run for an image: {reason[:300]}'
    a.request('<run_permissions>This run is read-only.</run_permissions> look at the code')
    a.write('a.css', 'body { color: blue }\n')
    passes(a.stop())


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


def safe_log(a):
    a.start('startup')
    a.shell('curl -H "Authorization: Bearer abcdef123456" --password hunter2secret https://example.com', 'x')
    a.ready()
    a.put('b.py', 'x = 1\n')
    a.git()
    a.ask_write('a.py', 'x = 1  # wordsinafile\n')
    a.shell('python scripts/fix.py')
    time.sleep(0.03)
    a.put('b.py', 'x = 1  # wordsinafile\n')
    refused(a.stop(), 'wordsinafile')
    files = list((a.box.home / '.local/state/mcsock-agent/log').glob(f'*{a.sid[:8]}*'))
    text = '\n'.join(file.read_text(encoding='utf-8') for file in files)
    rows = [json.loads(line) for line in text.splitlines()]
    begun, ended = ({row['id'] for row in rows if ('end' in row) == end} for end in (False, True))
    assert len(begun) == a.fired and begun == ended, f'{a.fired} runs were made, {len(begun)} began and {len(ended)} ended in the log'
    assert not re.search('abcdef123456|hunter2secret|wordsinafile', text), 'a secret or file content is readable in the log'


def safe_speed(a):
    spent = []
    for number in range(3):
        begun = time.perf_counter()
        a.ask_write(f'{number}.py', 'x = 1\n')
        spent.append(round((time.perf_counter() - begun) * 1000))
    assert max(spent) < SLOW, f'three checks alone took {spent} ms'


CASES = (stop_doctor, stop_loop, gate_skill, gate_research, gate_request, gate_once, gate_compact, gate_graph, gate_spec, gate_design, gate_icm, gate_upstream,
         gate_comment, pass_ready, pass_doc, pass_read, pass_run, pass_mention, pass_temp, proof_failed, proof_test, stop_check, stop_done,
         stop_hidden, stop_tasks, stop_look, start_steps, agy_delegate, safe_input, safe_log)
AGENTS = {'claude': Claude, 'codex': Codex, 'agy': Agy}
CONFIG = {'claude': '.claude/settings.json', 'codex': '.codex/hooks.json', 'agy': '.gemini/config/hooks.json'}
OWNER = {('live_match', 'codex'), ('live_trust', 'codex')}
EXEMPT = {('gate_compact', 'agy'), ('agy_delegate', 'codex')}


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
        for name, wanted in (('codex_hooks.py', (HERE / 'codex_hooks.py').read_bytes()), ('rule_hooks.py', (HERE / 'rule_hooks.py').read_bytes()), ('repo.txt', str(REPO).encode())):
            assert (folder / name).is_file() and (folder / name).read_bytes() == wanted, f'{folder / name} differs from the source'


def home_of(agent):
    if agent == 'codex' and os.environ.get('CODEX_HOME'):
        return Path(os.environ['CODEX_HOME'])
    return Path.home() / Path(CONFIG[agent]).parent


def untrusted(hooks, commands):
    good = {hook['eventName'].lower() for hook in hooks if hook.get('command') in commands and hook['enabled'] and hook['trustStatus'] == 'trusted'}
    return sorted({'sessionstart', 'pretooluse', 'posttooluse', 'stop'} - good)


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


def codes(part):
    parts = CONSTITUTION.read_text(encoding='utf-8').split(CLAUDE_PART)
    assert len(parts) == 2, f'the constitution needs exactly one heading {CLAUDE_PART.strip()}'
    return set(re.findall(r'\*\*([A-Z0-9]+(?:-[A-Z0-9]+)+)\*\*', parts[0] if part else parts[1]))


def coverage():
    written = codes(1)
    tested = {code(case.__name__) for case in CASES} | {'SAFE-OUTPUT', 'SAFE-SPEED', 'SAFE-INSTALL', 'LIVE-MATCH', 'LIVE-TRUST'}
    assert written == tested, f'not tested: {sorted(written - tested)}, not in the constitution: {sorted(tested - written)}'


def output_of(box):
    assert not box.problems, '; '.join(box.problems[:3])


def conformance(folder):
    boxes, results = {}, [attempt('constitution', 'all', coverage)]
    for agent in AGENTS:
        box = Box(agent, folder / agent)
        started = attempt('install', agent, lambda: setattr(box, 'live', box.setup('install')))
        if started[0] == 'PASS':
            boxes[agent] = box
        else:
            results.append(started)
    with ThreadPoolExecutor(PLAYERS) as pool:
        jobs = [pool.submit(attempt, 'live_trust', 'codex', live_trust)]
        jobs += [pool.submit(attempt, case.__name__, agent, lambda agent=agent, box=box, case=case: case(AGENTS[agent](box, case.__name__)))
                 for case in CASES for agent, box in boxes.items() if (case.__name__, agent) not in EXEMPT and (agent != 'claude' or case is safe_input)]
        for agent, box in boxes.items():
            jobs.append(pool.submit(attempt, 'safe_install', agent, lambda agent=agent: safe_install(agent, folder / f'{agent}-install')))
            jobs.append(pool.submit(attempt, 'live_match', agent, lambda agent=agent, box=box: live_match(agent, box)))
        results += [job.result() for job in jobs]
    for agent, box in boxes.items():
        results += [attempt('safe_speed', agent, lambda: safe_speed(AGENTS[agent](box, 'safe_speed'))), attempt('safe_output', agent, lambda: output_of(box))]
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
    parts = re.split(r'(?m)^    def (?=test_)', (HERE / script).read_text(encoding='utf-8'))
    group = re.search(r'(?m)^class (\w+)\(unittest', parts[0])[1]
    names = {f'{group}.{re.match(r"\w+", part)[0]}': 'perf_counter' in part for part in parts[1:]}
    return [name for name, timed in names.items() if timed], [name for name, timed in names.items() if not timed]


def suites():
    alone, together = [], []
    for script, shares in (('test_hook_doctor.py', 3), ('test_claude_hooks.py', 5), ('test_rule_hooks.py', 12), ('test_codex_hooks.py', 1), ('test_agy_hooks.py', 1)):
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
        print('Not run: the test suites. The rules of Claude Code are only played there.')
    for status, name, agent, detail in results:
        if status != 'PASS':
            print(f'{status} {name} [{agent}]: {detail}')
    count = [sum(row[0] == status for row in results) for status in ('PASS', 'FAIL', 'WAIT', 'SKIP')]
    print(f'hook doctor: {count[0]} passed, {count[1]} failed, {count[2]} waiting, {count[3]} skipped in {time.perf_counter() - begun:.0f} s')
    return 1 if count[1] else 0


if __name__ == '__main__':
    sys.exit(main('--quick' in sys.argv[1:]))
