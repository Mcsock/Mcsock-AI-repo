import contextlib
import io
import itertools
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agy_hooks as hooks
import hook_audit
import rule_hooks as rules


class AgyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.home = self.root / '.gemini/config'
        self.cwd = self.root / 'project'
        self.cwd.mkdir()
        (self.cwd / 'README.md').touch()
        self.repo = self.root / 'repo'
        self.repo.mkdir()
        self.enterContext(patch.object(hooks, 'HOME', self.home))
        self.enterContext(patch.multiple(hooks.rules, STATE=self.home / 'mcsock-hooks/state', LOG=self.home / 'log',
                                         SKILLS=self.home / 'skills', SETTINGS=self.home / 'hooks.json', REPO=self.repo))
        self.enterContext(patch.object(hooks.codex, 'REPO', self.repo))
        self.enterContext(patch.object(hooks.rules, 'scratch', return_value=False))
        self.large = self.enterContext(patch.object(hooks.rules, 'large', return_value=None))
        self.enterContext(patch.object(hooks.rules, 'graphify_cli', return_value=True))
        for name in ('karpathy-guidelines', 'ponytail'):
            folder = self.home / 'skills' / name
            folder.mkdir(parents=True)
            (folder / 'SKILL.md').touch()
        self.counter = 0

    def payload(self, event, name='', args=None, result='', error='', **kw):
        self.counter += 1
        data = dict(hookEventName=event, conversationId='main', rootConversationId='main', cwd=str(self.cwd),
                    workspacePaths=[str(self.cwd)], transcriptPath='', lastUserInput='do task', modelName='m')
        if name:
            data['toolCall'] = {'id': f'call_{self.counter}', 'name': name, 'args': args or {}}
        if event == 'PostToolUse':
            data.update(result=result, error=error)
        elif event == 'Stop':
            data.setdefault('continuationActive', False)
            data.setdefault('terminationReason', 'NO_TOOL_CALL')
            data.setdefault('fullyIdle', True)
            data.setdefault('error', '')
        data.update(kw)
        return data

    def send(self, event, name='', args=None, result='', error='', **kw):
        return hooks.handle_raw(self.payload(event, name, args, result, error, **kw))

    def deny(self, name, args, **kw):
        out = self.send('PreToolUse', name, args, **kw)
        self.assertEqual('deny', out['decision'], out)
        return out['reason']

    def post(self, name, args, result='', error='', **kw):
        self.assertEqual({}, self.send('PostToolUse', name, args, result, error, **kw))

    def write(self, path='src/a.py', content='x = 1\n', **extra):
        return {'Path': str(self.cwd / path), 'Content': content, **extra}

    def edit(self, path='src/a.py', target='x = 1', replacement='x = 2'):
        return {'Path': str(self.cwd / path), 'Target': target, 'Replacement': replacement}

    def ready(self, **kw):
        for name in ('karpathy-guidelines', 'ponytail'):
            self.post('read_file', {'Path': str(self.home / 'skills' / name / 'SKILL.md')}, **kw)
        self.post('search_web', {'query': 'python docs'}, result='ok', **kw)

    def skills(self, **kw):
        for name in ('karpathy-guidelines', 'ponytail'):
            self.post('read_file', {'Path': str(self.home / 'skills' / name / 'SKILL.md')}, **kw)

    def init_git(self):
        for args in (['init', '-q'], ['add', '.'], ['-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'init']):
            subprocess.run(['git', *args], cwd=self.cwd, check=True, capture_output=True)

    def test_start_note_and_resume_keeps_reads(self):
        (self.cwd / 'PROGRESS.md').touch()
        note = self.send('SessionStart')['injectSteps'][0]['systemMessage']['systemMessage']
        self.assertIn('read_file', note)
        self.assertIn('research', note.lower())
        self.assertIn('PROGRESS.md', note)
        self.ready()
        self.assertEqual({}, self.send('PreToolUse', 'write_file', self.write()))
        self.send('SessionStart')
        self.assertEqual({}, self.send('PreToolUse', 'write_file', self.write()))

    def test_delegated_start_note_omits_unavailable_steps(self):
        (self.cwd / 'DESIGN.md').touch()
        self.large.return_value = 'large project: run graphify query'
        prompt = '<run_permissions>\nNo network.\n</run_permissions>\nEdit main.css'
        note = self.send('SessionStart', lastUserInput=prompt)['injectSteps'][0]['systemMessage']['systemMessage']
        self.assertIn('karpathy-guidelines', note)
        self.assertIn('DESIGN.md', note)
        for word in ('research', 'graphify', 'design guide', 'inspect'):
            self.assertNotIn(word, note.lower())

    def test_refusal_text_uses_agy_tools_and_enforces_rules(self):
        reason = self.deny('write_file', self.write())
        self.assertIn('read_file', reason)
        self.assertIn('karpathy-guidelines', reason)
        self.assertIn('ponytail', reason)
        for bad in ('Get-Content', '/hooks', 'view_image'):
            self.assertNotIn(bad, reason)
        self.skills()
        self.assertIn('research', self.deny('write_file', self.write()))
        self.post('search_web', {'query': 'x'}, error='network down')
        self.assertIn('research', self.deny('write_file', self.write()))
        self.post('search_web', {'query': 'x'}, result='found')
        self.assertEqual({}, self.send('PreToolUse', 'write_file', self.write()))
        self.post('write_file', self.write())
        self.assertIn('new request', self.deny('write_file', self.write(), lastUserInput='second task'))
        self.post('search_web', {'query': 'y'}, result='found', lastUserInput='second task')
        self.assertEqual({}, self.send('PreToolUse', 'write_file', self.write(), lastUserInput='second task'))

    def test_mapping_and_subagent_state(self):
        self.ready()
        mapped = hooks.translate(self.payload('PreToolUse', 'run_command', {'CommandLine': 'pytest'}, conversationId='child'))
        self.assertEqual(('main', 'child', 'Bash', {'command': 'pytest'}),
                         (mapped['session_id'], mapped['agent_id'], mapped['tool_name'], mapped['tool_input']))
        self.assertEqual(rules.digest('do task'), mapped['turn_id'])
        self.assertNotIn('agent_id', hooks.translate(self.payload('PreToolUse', 'write_file', self.write())))
        self.assertEqual({}, self.send('PreToolUse', 'write_file', self.write(), conversationId='child', lastUserInput='sub'))
        eager = hooks.translate(self.payload('PostToolUse', 'mcp_gemini-api_gemini-api-docs_gemini_search_docs', {'query': 'x'}))
        self.assertRegex(eager['tool_name'], hooks.codex.RESEARCH_TOOL)
        lazy = hooks.translate(self.payload('PostToolUse', 'call_mcp_tool',
                                            {'ServerName': 'context7', 'ToolName': 'query-docs', 'Arguments': {'q': 'x'}}))
        self.assertEqual('mcp__context7__query-docs', lazy['tool_name'])
        self.assertRegex(lazy['tool_name'], hooks.codex.RESEARCH_TOOL)
        self.assertEqual({}, self.send('PreToolUse', 'write_file', self.write()))
        self.assertEqual('mcp__agy__web_search', hooks.map_tool('search_web', {'query': 'a'})[0])
        self.assertEqual('image_gen', hooks.map_tool('generate_image', {'Prompt': 'p'})[0])

    def test_partial_read_file_and_failed_read(self):
        self.post('search_web', {'query': 'x'}, result='ok')
        skill = str(self.home / 'skills/ponytail/SKILL.md')
        for args in ({'Path': skill, 'EndLine': 49}, {'Path': skill, 'StartLine': 10, 'EndLine': 58}):
            self.post('read_file', args)
            self.assertIn('ponytail', self.deny('write_file', self.write()))
        self.post('read_file', {'Path': skill, 'EndLine': 50}, error='permission denied')
        self.assertIn('ponytail', self.deny('write_file', self.write()))
        self.post('read_file', {'Path': skill, 'StartLine': 10, 'EndLine': 59})
        self.post('read_file', {'Path': str(self.home / 'skills/karpathy-guidelines/SKILL.md'), 'StartLine': 5})
        self.assertEqual({}, self.send('PreToolUse', 'write_file', self.write()))

    def test_append_comment_and_edit_retry(self):
        self.ready()
        target = self.cwd / 'src/a.py'
        target.parent.mkdir()
        target.write_text('x = 1 # keep\n', encoding='utf-8')
        self.assertEqual({}, self.send('PreToolUse', 'write_file', self.write(content='x = 1 # keep\n')))
        dup = self.write(content='y = 2 # keep\n', Append=True)
        self.assertIn('comment', self.deny('write_file', dup))
        self.assertEqual({}, self.send('PreToolUse', 'write_file', dup))
        self.assertEqual({}, self.send('PreToolUse', 'write_file', self.write(content='z = 3\n', Append=True)))
        ed = self.edit(target='x = 1', replacement='x = 2  # why')
        self.assertIn('comment', self.deny('edit_file', ed))
        self.assertEqual({}, self.send('PreToolUse', 'edit_file', ed))
        self.assertEqual({}, self.send('PreToolUse', 'edit_file', self.edit()))

    def test_upstream_graphify_and_spec(self):
        self.ready()
        up = self.repo / 'tools/vendor/a.py'
        up.parent.mkdir(parents=True)
        up.write_text('x = 1\n', encoding='utf-8')
        self.assertIn('upstream', self.deny('edit_file', {'Path': str(up), 'Target': 'x = 1', 'Replacement': 'x = 2'}))
        self.assertIn('upstream', self.deny('write_file', {'Path': str(up), 'Content': 'x = 2\n'}))
        self.large.return_value = 'graphify query'
        self.assertIn('graphify', self.deny('write_file', self.write()))
        self.post('run_command', {'CommandLine': 'graphify query "x"'}, result='Command exited with code 0.\n\nCommand output:\nnode a')
        self.assertEqual({}, self.send('PreToolUse', 'write_file', self.write()))
        (self.cwd / '.specify').mkdir()
        feature = self.cwd / 'specs/001-a'
        feature.mkdir(parents=True)
        (feature / 'spec.md').touch()
        (feature / 'tasks.md').write_text('- [ ] Do it\n', encoding='utf-8')
        self.assertIn('spec.md', self.deny('write_file', self.write()))
        self.post('read_file', {'Path': str(feature / 'spec.md')})
        self.assertEqual({}, self.send('PreToolUse', 'write_file', self.write()))
        self.post('write_file', self.write())
        self.assertIn('tasks.md', self.send('Stop')['reason'])

    def test_run_command_exit_code_and_stop(self):
        self.init_git()
        a = self.cwd / 'a.py'
        a.write_text('x = 1\n', encoding='utf-8')
        subprocess.run(['git', 'add', 'a.py'], cwd=self.cwd, check=True)
        subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'a'], cwd=self.cwd, check=True)
        self.ready()
        self.assertEqual({}, self.send('PreToolUse', 'edit_file', self.edit('a.py', 'x = 1', 'x = 2')))
        a.write_text('x = 2\n', encoding='utf-8')
        time.sleep(0.03)
        self.post('edit_file', self.edit('a.py', 'x = 1', 'x = 2'))
        self.post('run_command', {'CommandLine': 'pytest'}, result='Duration: 9s\nCommand exited with code 0.\n\nCommand output:\n3 passed')
        self.post('run_command', {'CommandLine': 'pytest'}, result='Command is running in background.')
        self.post('run_command', {'CommandLine': 'git diff'}, result='Command exited with code 0.\n\nCommand output:\ndiff --git a/a.py b/a.py\n+x = 2\n')
        self.assertEqual({}, self.send('Stop'))
        self.assertEqual({}, self.send('PreToolUse', 'edit_file', self.edit('a.py', 'x = 2', 'x = 3')))
        a.write_text('x = 3\n', encoding='utf-8')
        time.sleep(0.03)
        self.post('edit_file', self.edit('a.py', 'x = 2', 'x = 3'))
        self.post('run_command', {'CommandLine': 'pytest'}, result='Duration: 2s\nCommand exited with code 1.\n\nCommand output:\n1 failed', error='')
        self.post('run_command', {'CommandLine': 'git diff --stat'}, result='Command exited with code 0.\n\nCommand output:\n a.py | 2 +-')
        out = self.send('Stop')
        self.assertEqual('continue', out['decision'])
        self.assertIn('no test run', out['reason'])
        self.assertIn('no full diff was viewed of a.py', out['reason'])

    def test_run_command_zero_exit_with_failure_output_and_termination_reasons(self):
        self.ready()
        self.post('write_file', self.write())
        self.post('run_command', {'CommandLine': 'pytest'}, result='Command exited with code 0.\n\nCommand output:\n1 failed, 2 passed')
        for reason in ('ERROR', 'USER_CANCELED', 'MAX_INVOCATIONS', ''):
            self.assertEqual({}, self.send('Stop', terminationReason=reason))
        self.assertEqual('continue', self.send('Stop')['decision'])
        self.post('write_file', self.write())
        self.assertEqual({}, self.send('Stop', continuationActive=True))

    def test_design_viewing_with_read_file_and_screenshots(self):
        self.ready()
        (self.cwd / 'DESIGN.md').touch()
        css = self.write('main.css', 'a { color: red; }\n')
        self.assertIn('ui-ux-pro-max', self.deny('write_file', css))
        self.post('read_file', {'Path': str(self.repo / 'skills/ui-ux-pro-max/.claude/skills/ui-ux-pro-max/SKILL.md')})
        self.assertIn('DESIGN.md', self.deny('write_file', css))
        self.post('read_file', {'Path': str(self.cwd / 'DESIGN.md')})
        self.assertEqual({}, self.send('PreToolUse', 'write_file', css))
        self.post('write_file', css)
        stop = self.send('Stop')
        self.assertIn('read_file on an image or a screenshot', stop['reason'])
        self.assertNotIn('view_image', stop['reason'])
        for tool, args, result, error, clears in (
            ('read_file', {'Path': str(self.cwd / 'shot.png')}, 'image', '', True),
            ('read_file', {'Path': str(self.cwd / 'shot.png')}, '', 'missing', False),
            ('mcp_chrome-devtools_take_screenshot', {}, 'Saved screenshot to shot.png', '', True),
            ('mcp_chrome-devtools_take_screenshot', {}, '', 'no tab', False),
            ('call_mcp_tool', {'ServerName': 'agent-desktop', 'ToolName': 'desktop_screenshot', 'Arguments': {}}, 'ok', '', True),
            ('call_mcp_tool', {'ServerName': 'canva', 'ToolName': 'read_design', 'Arguments': {}}, '{"thumbnail_urls": ["https://x/a.png"]}', '', False),
        ):
            with self.subTest(tool=tool, error=error):
                self.post('write_file', css)
                self.post('run_command', {'CommandLine': 'pytest'}, result='Command exited with code 0.\n\nCommand output:\n1 passed')
                self.post(tool, args, result=result, error=error)
                self.assertEqual(clears, self.send('Stop') == {})

    def test_delegated_run_and_read_only(self):
        prompt = '<run_permissions>\nNo network.\n</run_permissions>\nThis run is read-only outside the block.'
        self.large.return_value = 'graphify query'
        (self.cwd / 'DESIGN.md').touch()
        (self.cwd / '.specify').mkdir()
        feature = self.cwd / 'specs/001-a'
        feature.mkdir(parents=True)
        (feature / 'spec.md').touch()
        (feature / 'tasks.md').write_text('- [ ] Task\n', encoding='utf-8')
        self.assertIn('karpathy-guidelines', self.deny('write_file', self.write(), lastUserInput=prompt))
        self.skills(lastUserInput=prompt)
        self.assertIn('spec.md', self.deny('write_file', self.write(), lastUserInput=prompt))
        self.post('read_file', {'Path': str(feature / 'spec.md')}, lastUserInput=prompt)
        self.assertEqual({}, self.send('PreToolUse', 'write_file', self.write(), lastUserInput=prompt))
        self.assertIn('comment', self.deny('write_file', self.write(content='# c\n'), lastUserInput=prompt))
        self.assertEqual({}, self.send('PreToolUse', 'write_file', self.write(content='# c\n'), lastUserInput=prompt))
        up = self.repo / 'tools/v/a.py'
        up.parent.mkdir(parents=True)
        up.touch()
        self.assertIn('upstream', self.deny('write_file', {'Path': str(up), 'Content': 'x = 1\n'}, lastUserInput=prompt))
        css = self.write('main.css', 'a { color: red; }\n')
        reason = self.deny('write_file', css, lastUserInput=prompt)
        self.assertIn('DESIGN.md', reason)
        self.assertNotIn('ui-ux-pro-max', reason)
        self.post('read_file', {'Path': str(self.cwd / 'DESIGN.md')}, lastUserInput=prompt)
        self.assertEqual({}, self.send('PreToolUse', 'write_file', css, lastUserInput=prompt))
        self.post('write_file', css, lastUserInput=prompt)
        self.post('write_file', self.write(), lastUserInput=prompt)
        with patch.object(hooks.rules, 'repo_problems', side_effect=AssertionError('repo_problems must not run')):
            stop = self.send('Stop', lastUserInput=prompt)
        self.assertIn('tests', stop['reason'])
        self.assertIn('tasks.md', stop['reason'])
        self.assertNotIn('image', stop['reason'])
        self.assertNotIn('research', stop['reason'])
        ro = '<run_permissions>\nThis run is read-only.\n</run_permissions>\nInspect'
        self.post('write_file', self.write(), lastUserInput=ro)
        self.assertEqual({}, self.send('Stop', lastUserInput=ro))

    def test_subagent_of_delegated_run(self):
        prompt = '<run_permissions>\nNo network.\n</run_permissions>\nStyle'
        child = {'conversationId': 'child', 'lastUserInput': ''}
        self.send('SessionStart', lastUserInput=prompt)
        note = self.send('SessionStart', **child)['injectSteps'][0]['systemMessage']['systemMessage']
        self.assertNotIn('research', note)
        self.skills(**child)
        self.assertEqual({}, self.send('PreToolUse', 'write_file', self.write(), **child))
        self.post('write_file', self.write(), **child)
        self.assertEqual({}, self.send('Stop', **child))
        self.assertIn('tests', self.send('Stop', lastUserInput=prompt)['reason'])
        self.send('SessionStart', lastUserInput='typed by the user')
        self.assertIn('research', self.deny('write_file', self.write(), lastUserInput='typed by the user'))

    def test_research_is_required_until_something_was_searched(self):
        self.skills()
        self.post('search_web', {'query': 'x'}, error='network down')
        for _ in range(2):
            self.assertIn('research', self.deny('write_file', self.write()))
        self.post('search_web', {'query': 'x'}, result='ok')
        self.assertEqual({}, self.send('PreToolUse', 'write_file', self.write()))

    def test_research_by_a_subagent_counts_for_the_request(self):
        child = {'conversationId': 'child', 'lastUserInput': ''}
        self.skills()
        self.send('PreToolUse', 'invoke_subagent', {'Subagents': []})
        self.post('search_web', {'query': 'x'}, result='ok', **child)
        self.assertEqual({}, self.send('PreToolUse', 'write_file', self.write()))

        self.send('Stop')
        self.assertIn('new request', self.deny('write_file', self.write(), lastUserInput='another task'))

    def test_reading_a_web_page_counts_as_research(self):
        self.skills()
        self.post('read_url_content', {'Url': 'http://localhost:3000/'}, result='ok')
        self.assertIn('research', self.deny('write_file', self.write()))
        self.post('read_url_content', {'Url': 'https://docs.python.org/3/'}, result='ok')
        self.assertEqual({}, self.send('PreToolUse', 'write_file', self.write()))

    def test_append_is_checked_at_the_end_of_the_file(self):
        self.ready()
        (self.cwd / 'a.py').write_text('y = 1\n', encoding='utf-8')
        doc = self.write('a.py', 'def f():\n    """doc"""\n    return 2\n', Append=True)
        self.assertIn('docstring', self.deny('write_file', doc))
        self.assertEqual({}, self.send('PreToolUse', 'write_file', self.write('a.py', '"""text"""\n', Append=True)))
        asked = self.write('a.py', 'x = 2  # requested', Append=True)
        self.assertIn('comment', self.deny('write_file', asked))
        self.assertEqual({}, self.send('PreToolUse', 'write_file', asked))
        self.assertTrue(rules.mark('main', 'comment ok|# requested').is_file())

    def test_resumed_session_refreshes_the_run_type_before_a_subagent(self):
        prompt = '<run_permissions>\nNo network.\n</run_permissions>\nTask'
        child = {'conversationId': 'child', 'lastUserInput': ''}
        self.assertRegex('invoke_subagent', hooks.WATCH)
        self.skills()
        self.send('SessionStart', lastUserInput=prompt)
        self.send('PreToolUse', 'invoke_subagent', {'Subagents': []}, lastUserInput='typed by the user')
        self.assertIn('research', self.deny('write_file', self.write(), **child))
        self.send('PreToolUse', 'invoke_subagent', {'Subagents': []}, lastUserInput=prompt)
        self.assertEqual({}, self.send('PreToolUse', 'write_file', self.write(), **child))

    def test_matchers_are_narrow(self):
        for tool in ('write_file', 'edit_file', 'run_command', 'generate_image', 'call_mcp_tool',
                     'mcp_figma_use_figma', 'mcp_canva_edit_design', 'mcp_google_drive_batch_update_presentation', 'mcp_node_repl_js'):
            self.assertRegex(tool, hooks.WATCH)
            self.assertRegex(tool, hooks.WATCH_POST)
        for tool in ('read_file', 'search_web', 'read_url_content', 'mcp_context7_query-docs', 'mcp_gemini-api_gemini-api-docs_gemini_search_docs',
                     'mcp_gemini-api_gemini-api-docs_gemini_get_doc', 'mcp_chrome-devtools_take_screenshot',
                     'mcp_agent-desktop_desktop_screenshot', 'mcp_chrome-devtools_navigate_page', 'mcp_canva_read_design'):
            self.assertNotRegex(tool, hooks.WATCH)
            self.assertRegex(tool, hooks.WATCH_POST)
        for tool in ('ask_question', 'list_dir', 'grep_search', 'update_steps', 'send_message',
                     'mcp_context7_resolve-library-id', 'mcp_chrome-devtools_click', 'mcp_agent-desktop_desktop_click'):
            self.assertNotRegex(tool, hooks.WATCH)
            self.assertNotRegex(tool, hooks.WATCH_POST)

    def test_hook_audit_reads_agy_logs(self):
        clock = itertools.count(time.time_ns(), 10**6)
        with patch.object(hook_audit.rules.time, 'time_ns', lambda: next(clock)):
            self.send('SessionStart')
            self.send('PreToolUse', 'write_file', self.write())
            self.ready()
            self.send('PreToolUse', 'write_file', self.write())
            self.post('write_file', self.write())
            self.send('Stop')
        rows, broken = hook_audit.load(1, '')
        self.assertEqual(0, broken)
        self.assertTrue(rows)
        self.assertEqual({'agy'}, {row['agent'] for row in rows})
        decisions = {row['event']: row['decision'] for row in rows}
        self.assertEqual('context', decisions['SessionStart'])
        self.assertEqual('reminded', decisions['Stop'])
        self.assertIn('refused', {row['decision'] for row in rows if row['event'] == 'PreToolUse'})
        self.assertEqual([], list(hook_audit.unhooked(rows)))
        self.assertEqual([], [item for item in hook_audit.suspects(rows) if item[1] in ('CRASH', 'BLIND')])

    def test_install_uninstall_and_cmd_quoting(self):
        target = self.home / 'hooks.json'
        self.home.mkdir(parents=True, exist_ok=True)
        other = {'other-group': {'Stop': [{'type': 'command', 'command': 'echo keep', 'timeout': 5}]}}
        target.write_text(json.dumps(other), encoding='utf-8')
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            hooks.configure(True)
        once = target.read_bytes()
        self.assertTrue(list(self.home.glob('hooks.json.*.bak')))
        cfg = json.loads(once)
        self.assertEqual(other['other-group'], cfg['other-group'])
        group = cfg[hooks.GROUP]
        self.assertEqual(set(hooks.codex.EVENTS), set(group))
        self.assertEqual('command', group['SessionStart'][0]['type'])
        self.assertEqual(60, group['Stop'][0]['timeout'])
        self.assertEqual(hooks.WATCH, group['PreToolUse'][0]['matcher'])
        self.assertEqual(hooks.WATCH_POST, group['PostToolUse'][0]['matcher'])
        cmd = group['SessionStart'][0]['command']
        self.assertIn(' -I -X utf8 ', cmd)
        self.assertTrue(cmd.endswith(' run'))
        self.assertNotIn('\\', cmd)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            hooks.configure(True)
        self.assertEqual('No changes\n', buf.getvalue())
        self.assertEqual(once, target.read_bytes())
        result = subprocess.run(f'cmd.exe /c {cmd}', input=json.dumps(self.payload('SessionStart')), text=True,
                                cwd=self.cwd, capture_output=True, timeout=15, env={**os.environ, 'USERPROFILE': str(self.root)})
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertTrue(list((self.root / '.local/state/mcsock-agent/log').glob('*-agy-main.jsonl')))
        self.assertIn('karpathy-guidelines', json.loads(result.stdout)['injectSteps'][0]['systemMessage']['systemMessage'])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            hooks.configure(False)
        self.assertEqual(other, json.loads(target.read_bytes()))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            hooks.configure(False)
        self.assertEqual('No changes\n', buf.getvalue())

    def test_uninstall_missing_and_invalid_json_and_space_paths(self):
        target = self.home / 'hooks.json'
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            hooks.configure(False)
        self.assertEqual('No changes\n', buf.getvalue())
        self.home.mkdir(parents=True, exist_ok=True)
        target.write_text('{', encoding='utf-8')
        with self.assertRaises(ValueError):
            hooks.configure(True)
        self.assertEqual('{', target.read_text(encoding='utf-8'))
        py_dir, script_dir = self.root / 'py dir', self.root / 'script dir'
        py_dir.mkdir()
        script_dir.mkdir()
        shim = py_dir / 'run py.cmd'
        shim.write_text(f'@"{Path(sys.executable).as_posix()}" %*\r\n', encoding='utf-8')
        script = script_dir / 'echo args.py'
        script.write_text('import sys; print(sys.argv[1:])\n', encoding='utf-8')
        spaced = hooks.command_line(shim, script)
        res = subprocess.run(f'cmd.exe /c {spaced}', capture_output=True, text=True, timeout=15)
        self.assertEqual(0, res.returncode, res.stderr)
        self.assertEqual("['run']", res.stdout.strip())


if __name__ == '__main__':
    unittest.main()
