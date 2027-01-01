import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parent / 'dsh_hooks.py'


class DshHooksTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        for skill in ('karpathy-guidelines', 'ponytail'):
            folder = self.home / '.claude/skills' / skill
            folder.mkdir(parents=True)
            (folder / 'SKILL.md').write_text(f'---\nname: {skill}\n---\nRule of {skill}.\n', encoding='utf-8')
        self.project = self.home / 'project'
        self.project.mkdir()
        self.scratch = self.home / 'tmp'
        self.scratch.mkdir()

    def hook(self, event, **data):
        payload = {'hook_event_name': event, 'session_id': 's1', 'cwd': str(self.project), 'transcript_path': '', **data}
        env = {**os.environ, 'HOME': str(self.home), 'USERPROFILE': str(self.home),
               'TEMP': str(self.scratch), 'TMP': str(self.scratch), 'TMPDIR': str(self.scratch)}
        done = subprocess.run([sys.executable, '-I', str(SCRIPT)], input=json.dumps(payload).encode(), env=env,
                              capture_output=True, timeout=60, check=True)
        return json.loads(done.stdout)

    def used(self, name, given, response='ok'):
        return self.hook('PostToolUse', tool_name=name, tool_input=given, tool_response=response)

    def write(self):
        return self.hook('PreToolUse', tool_name='write', tool_input={'file_path': 'app.py', 'content': 'x = 1\n'})

    def test_code_write_is_refused_then_allowed_after_the_steps(self):
        self.hook('UserPromptSubmit', prompt='add app.py')
        reason = self.write()['hookSpecificOutput']['permissionDecisionReason']
        for wanted in ('Research comes before code', 'karpathy-guidelines', 'ponytail', '`skill` tool'):
            self.assertIn(wanted, reason)
        self.used('web_search', {'query': 'python constant'}, 'https://docs.python.org/3/')
        self.used('skill', {'name': 'karpathy-guidelines'})
        self.used('skill', {'name': 'ponytail'})
        self.assertEqual(self.write(), {})

    def test_failed_skill_load_does_not_count(self):
        self.hook('UserPromptSubmit', prompt='add app.py')
        self.used('skill', {'name': 'ponytail'}, 'Error: unknown skill')
        self.assertIn('ponytail', self.write()['hookSpecificOutput']['permissionDecisionReason'])

    def test_other_tools_pass_without_an_error(self):
        self.hook('UserPromptSubmit', prompt='add app.py')
        for name, given in (('skill', {'name': 'ponytail'}), ('bash', {'command': 'python app.py'}), ('pwsh', {'command': 'ls'}), ('read', {'file_path': 'app.py'}),
                            ('grep', {'pattern': 'x'}), ('web_fetch', {'url': 'https://docs.python.org/3/'}), ('todo', {})):
            with self.subTest(name):
                self.assertEqual({}, self.hook('PreToolUse', tool_name=name, tool_input=given))
        rows = [json.loads(line) for log in (self.home / '.local/state/mcsock-agent/log').glob('*.jsonl') for line in log.read_text(encoding='utf-8').splitlines()]
        self.assertEqual([], [row['error'] for row in rows if row.get('error')])

    def test_each_edit_tool_is_refused(self):
        self.hook('UserPromptSubmit', prompt='add app.py')
        for name, given in (('write', {'file_path': 'app.py', 'content': 'x = 1\n'}), ('edit', {'file_path': 'app.py', 'old_string': 'x', 'new_string': 'y'}),
                            ('apply_patch', {'input': '*** Begin Patch\n*** Add File: app.py\n+x = 1\n*** End Patch'})):
            with self.subTest(name):
                self.assertIn('Research comes before code', json.dumps(self.hook('PreToolUse', tool_name=name, tool_input=given)))

    def test_only_a_finished_command_is_a_success(self):
        program = ('import json, sys; sys.path.insert(0, sys.argv[1]); import dsh_hooks, codex_hooks; '
                   'print(json.dumps([codex_hooks.success(dsh_hooks.translate({"tool_name": "bash", "tool_input": {}, "tool_response": text})["tool_response"]) for text in json.load(sys.stdin)]))')
        good = ('ok', '(no output)', 'the log says [exit code: 1]\n3 passed', '[killed by signal: SIGTERM]\n3 passed')
        bad = ('x\n[exit code: 2]', '[exit code: 0]\n[exit code: 3]\n', '(no output)\n[timed out after 30000ms]\n[killed by signal: SIGTERM]', 'x\n[timed out after 5ms]',
               'x\n[stopped: the user stopped it]', '[still running after 9000ms; moved to background job j1]', 'Error: no shell')
        done = subprocess.run([sys.executable, '-I', '-B', '-c', program, str(SCRIPT.parent)], input=json.dumps(good + bad), capture_output=True, text=True, timeout=60, check=True)
        self.assertEqual([True] * len(good) + [False] * len(bad), json.loads(done.stdout))

    @unittest.skipUnless(os.name == 'nt', 'DSH uses PowerShell only on Windows')
    def test_installed_command_starts_from_a_folder_with_a_space(self):
        shim, script = self.home / 'py dir/run py.cmd', self.home / 'script dir/echo args.py'
        for path, text in ((shim, f'@"{Path(sys.executable).as_posix()}" %*\r\n'), (script, 'print("started")\n')):
            path.parent.mkdir()
            path.write_text(text, encoding='utf-8')
        program = 'import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); import dsh_hooks; print(dsh_hooks.command_line(*map(Path, sys.argv[2:])))'
        made = lambda *paths: subprocess.run([sys.executable, '-I', '-B', '-c', program, str(SCRIPT.parent), *map(str, paths)], capture_output=True, text=True, timeout=60, check=True).stdout.strip()
        done = subprocess.run(['powershell', '-NoProfile', '-Command', made(shim, script)], capture_output=True, text=True, timeout=60)
        self.assertEqual((0, 'started'), (done.returncode, done.stdout.strip()), done.stderr)
        self.assertEqual('C:/py/python.exe -I -B -X utf8 C:/a/b.py', made('C:/py/python.exe', 'C:/a/b.py'))

    def test_session_start_gives_the_rules(self):
        self.assertIn('Research before code', self.hook('SessionStart', source='startup')['hookSpecificOutput']['additionalContext'])


if __name__ == '__main__':
    unittest.main()
