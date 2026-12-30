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

    def test_session_start_gives_the_rules(self):
        self.assertIn('Research before code', self.hook('SessionStart', source='startup')['hookSpecificOutput']['additionalContext'])


if __name__ == '__main__':
    unittest.main()
