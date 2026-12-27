import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import codex_hooks as hooks


class CodexTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.home = self.root / 'profile'
        self.cwd = self.root / 'project'
        self.cwd.mkdir()
        (self.cwd / 'README.md').touch()
        self.enterContext(patch.object(hooks, 'HOME', self.home))
        self.enterContext(patch.multiple(hooks.rules, STATE=self.home / 'state', LOG=self.home / 'log', SKILLS=self.home / 'skills', REPO=self.root / 'repo'))
        self.enterContext(patch.object(hooks.rules, 'scratch', return_value=False))
        self.large = self.enterContext(patch.object(hooks.rules, 'large', return_value=None))
        self.enterContext(patch.object(hooks.rules, 'graphify_cli', return_value=True))
        for name in ('skills/karpathy-guidelines', 'plugins/cache/ponytail/ponytail/5.4/skills/ponytail'):
            folder = self.home / name
            folder.mkdir(parents=True)
            (folder / 'SKILL.md').touch()
        self.edit = '*** Begin Patch\n*** Add File: src/a.py\n+x = 1\n*** End Patch'

    def call(self, event, command='', tool='Bash', response=None, **kw):
        data = dict(cwd=str(self.cwd), session_id='case', hook_event_name=event, tool_name=tool,
                    tool_input={'command': command}, tool_response=response if response is not None else {'exit_code': 0})
        return hooks.Session({**data, **kw}).handle()

    def deny(self, command, tool='apply_patch', **kw):
        result = self.call('PreToolUse', command, tool, **kw)['hookSpecificOutput']
        self.assertEqual(result['permissionDecision'], 'deny')
        return result['permissionDecisionReason']

    def post(self, *args, **kw):
        self.call('PostToolUse', *args, **kw)

    def ready(self):
        self.post(r'Get-Content "$HOME\.codex\skills\karpathy-guidelines\SKILL.md", "$HOME/.codex/plugins/cache/ponytail/ponytail/5.4/skills/ponytail/SKILL.md"')
        self.post('gh search code "x"', response='openai/codex: x')

    def skills(self):
        self.post('cat x/karpathy-guidelines/SKILL.md x/ponytail/SKILL.md')

    def transcript(self, *searches, meta=True, **extra):
        rows = [{'type': 'session_meta', 'payload': {'id': 'case'}}] if meta else []
        for turn, item in searches:
            rows.append({'type': 'event_msg', 'payload': {'type': 'item_completed', 'turn_id': turn, 'item': item}})
        rows += extra.get('rows', [])
        path = self.root / 'rollout.jsonl'
        path.write_text('\n'.join(map(json.dumps, rows)), encoding='utf-8')
        return str(path)

    def test_start_note_and_reload(self):
        (self.cwd / 'PROGRESS.md').touch()
        note = self.call('SessionStart', source='fork')['hookSpecificOutput']['additionalContext']
        self.assertIn('PROGRESS.md', note)
        self.assertIn('research', note.lower())
        self.assertIn('ponytail', self.deny(self.edit))
        self.ready()
        self.assertIsNone(self.call('PreToolUse', self.edit, 'apply_patch'))
        self.call('SessionStart', source='compact')
        self.assertIn('karpathy', self.deny(self.edit))
        self.assertIn('ponytail', self.deny(self.edit))

    def test_failed_reads_and_isolation(self):
        self.post('cat a/ponytail/SKILL.md', response='Process exited with code 1\n')
        self.post('echo a/ponytail/SKILL.md')
        self.assertIn('ponytail', self.deny(self.edit))
        self.ready()
        self.assertIn('ponytail', self.deny(self.edit, session_id='different'))

    def test_upstream_move_delete_and_multiple_files(self):
        self.ready()
        for line in ('*** Delete File: ../repo/tools/foo/doc.md','*** Move to: ../repo/design/foo/bar.txt',
                     '*** Add File: ../repo/skills/foo/note.md'):
            command = '*** Begin Patch\n*** Update File: a.py\n' + line + '\n*** End Patch'
            self.assertIn('upstream', self.deny(command))
        self.assertIn('upstream', self.deny('Set-Content ../repo/tools/vendor/a.py x', 'Bash'))
        self.assertIn('upstream', self.deny("Set-Content -LiteralPath '../repo/TOOLS/foo a/doc.md' x", 'Bash'))
        self.assertIsNone(self.call('PreToolUse', 'Get-Content ../repo/tools/foo/doc.md', 'Bash'))

    def test_partial_python_patch(self):
        self.ready()
        change = '*** Begin Patch\n*** Update File: a.py\n@@\n+def f():  # explanation\n*** End Patch'
        self.assertIn('comment', self.deny(change))

    def test_command_results(self):
        for response in ('Exit code: 1\n', {'metadata': {'exit_code': 2}}, {'session_id': 17},
                         [{'text': 'Process exited with code 1'}], {'output': 'Exit code: 3'}, {'isError': True}):
            self.assertFalse(hooks.success(response))
        for response in ('Exit code: 0\n', {'metadata': {'exit_code': 0}}, '{"exit_code": 0}'):
            self.assertTrue(hooks.success(response))

    def test_post_edit_resets_verification(self):
        self.post('pytest')
        self.post('git diff')
        self.post(self.edit, 'apply_patch', {'success': False})
        self.assertIsNone(self.call('Stop'))
        self.post(self.edit, 'apply_patch')
        self.assertIn('tests', self.call('Stop')['reason'])

    def test_comment_retry(self):
        self.ready()
        for code in ('# extra', '"""doc"""', 'x = 1  # extra'):
            command = self.edit.replace('x = 1', code)
            self.assertIn('comment', self.deny(command))
            self.assertIsNone(self.call('PreToolUse', command, 'apply_patch'))
        clean = self.edit.replace('x = 1', 'print("# ok")')
        self.assertIsNone(self.call('PreToolUse', clean, 'apply_patch'))

    def test_large_project_and_graphify_missing(self):
        self.ready()
        self.large.return_value = 'graphify query'
        self.assertIn('graphify', self.deny('Set-Content src/a.py value', 'Bash'))
        with patch.object(hooks.rules, 'graphify_cli', return_value=False):
            self.assertIsNone(self.call('PreToolUse', self.edit, 'apply_patch'))
        self.post('graphify.cmd query "find callers"')
        self.assertIsNone(self.call('PreToolUse', self.edit, 'apply_patch'))

    def test_tasks(self):
        self.ready()
        (self.cwd / '.specify').mkdir()
        feature = self.cwd / 'specs/001-a'
        feature.mkdir(parents=True)
        (feature / 'spec.md').touch()
        (feature / 'tasks.md').write_text('- [ ] Run')
        self.assertIn('spec.md', self.deny(self.edit))
        self.post('cat specs/001-a/spec.md')
        self.assertIsNone(self.call('PreToolUse', self.edit, 'apply_patch'))
        self.post(self.edit, 'apply_patch')
        self.assertIn('tasks.md', self.call('Stop')['reason'])

    def test_failed_test_is_not_credit_and_no_stop_loop(self):
        self.post(self.edit, 'apply_patch')
        self.post('pytest', response={'exit_code': 1})
        self.post('git diff')
        why = self.call('Stop')['reason']
        self.assertIn('tests', why)
        self.assertNotIn('diff', why)
        self.assertIsNone(self.call('Stop'))
        self.post(self.edit, 'apply_patch')
        self.assertIsNone(self.call('Stop', stop_hook_active=True))
        self.post('python -I scripts/test_x.py')
        self.post('git diff --stat')
        self.assertIsNone(self.call('Stop'))

    def test_failure_without_exit_code(self):
        for output in ('===== 1 failed, 3 passed in 0.12s =====', 'Ran 2 tests in 0.1s\n\nFAILED (failures=1)', '--- FAIL: TestA (0.00s)\nFAIL',
                       'test result: FAILED. 1 passed; 1 failed;', 'Tests:       2 failed, 5 total', 'pytest: command not found',
                       'not ok 1 - bad\n# fail 1', '\u2139 pass 2\n\u2139 fail 1', 'no tests ran in 0.01s',
                       "npm error Missing script: test", 'Traceback (most recent call last):\n  File "a.py"\nValueError: x'):
            self.post(self.edit, 'apply_patch')
            self.post('pytest; git diff', response=output)
            reason = self.call('Stop')['reason']
            self.assertIn('tests', reason, output)
            self.assertNotIn('diff', reason, output)
        for output in ('5 passed, 1 xfailed in 0.10s', 'Ran 46 tests in 9.1s\n\nOK', 'test result: ok. 3 passed; 0 failed;', '',
                       'Ran 3 tests in 0.1s\n\nOK (expected failures=1)', '# pass 3\n# fail 0'):
            self.post(self.edit, 'apply_patch')
            self.post('pytest; git diff', response=output)
            self.assertIsNone(self.call('Stop'), output)

    def test_missing_skill_file_is_not_a_read(self):
        self.post('gh search code "x"', response='openai/codex: x')
        for output in ("Get-Content: Cannot find path 'C:\\x\\ponytail\\SKILL.md' because it does not exist.",
                       'cat: x/ponytail/SKILL.md: No such file or directory'):
            self.post('cat x/ponytail/SKILL.md x/karpathy-guidelines/SKILL.md', response=output)
            reason = self.deny(self.edit)
            self.assertIn('ponytail', reason)
            self.assertNotIn('karpathy', reason)
        self.post('cat x/ponytail/SKILL.md x/karpathy-guidelines/SKILL.md missing.txt',
                  response='name: ponytail\nAn error: 1 failed test\ncat: missing.txt: No such file or directory')
        self.assertIsNone(self.call('PreToolUse', self.edit, 'apply_patch'))

    def test_markdown_through_a_variable_is_not_code(self):
        write = "$file = Join-Path (Get-Location) '{}'\n$content = @'\nsee scripts/x.py\n'@\n[System.IO.File]::WriteAllText($file, $content)"
        self.assertIsNone(self.call('PreToolUse', write.format('_shared/a.md')))
        self.assertIn('ponytail', self.deny(write.format('src/a.py'), 'Bash'))

    def test_research_is_required_when_the_transcript_shows_none(self):
        self.skills()
        log = self.transcript()
        for _ in range(2):
            self.assertIn('research', self.deny(self.edit, turn_id='t1', transcript_path=log))
        self.assertIsNone(self.call('PreToolUse', self.edit.replace('a.py', 'a.md'), 'apply_patch', turn_id='t1', transcript_path=log))

    def test_research_sources(self):
        log = self.transcript()
        library = 'Get-Content C:/Python314/Lib/site-packages/requests/api.py'
        outside, local = {'url': 'https://docs.python.org/3/'}, {'url': 'http://localhost:3000'}
        cases = [('Bash', {'command': command}, 'text', True) for command in
                 ('gh search code "x"', 'curl -s https://docs.python.org/3/', 'Invoke-WebRequest https://docs.python.org/3/', library,
                  'Get-Content node_modules/pkg/index.js', 'rg -n retry .venv/Lib/site-packages/requests',
                  'Get-Content node_modules/pkg/*.js')]
        cases += [(tool, given, {'content': [{'type': 'text', 'text': 'x'}]}, True) for tool, given in (
            ('mcp__codex_apps__search_service_web_run', {'search_query': [{'q': 'x'}]}), ('mcp__context7__query_docs', {}),
            ('mcp__context7__query-docs', {}), ('mcp__codex_apps__github_search_repositories', {}),
            ('mcp__codex_apps__github_search', {}), ('mcp__codex_apps__github__fetch_file', {}), ('mcp__codex_apps__github__search_commits', {}), ('mcp__codex_apps__github_search_prs', {}),
            ('mcp__chrome_devtools__navigate_page', outside), ('mcp__chrome_devtools__new_page', outside))]
        page = {'command': 'curl -si https://docs.python.org/3/'}
        cases += [('Bash', page, text, True) for text in (
            'HTTP/2 200\n\nA name that is not recognized raises an error.', 'If you see "command not found", check PATH.',
            'npm could not resolve the dependency tree', 'It says the remote server returned an error when offline.')]
        cases += [('Bash', page, text, False) for text in (
            'HTTP/2 404\n\nmissing', 'HTTP/1.1 503 Service Unavailable', 'bash: line 1: curl: command not found',
            "curl : The term 'curl' is not recognized as the name of a cmdlet", "'curl' is not recognized as an internal or external command,",
            'Invoke-WebRequest: Response status code does not indicate success: 404 (Not Found).')]
        cases += [('mcp__context7__query_docs', {}, {'isError': True}, False), ('mcp__chrome_devtools__navigate_page', local, {}, False),
                  ('mcp__context7__resolve_library_id', {}, {}, False), ('Bash', {'command': 'echo gh search'}, 'text', False),
                  ('Bash', {'command': "rg -g '!**/node_modules/**' TODO src"}, 'src/a.py: TODO', False),
                  ('Bash', {'command': 'rg --files node_modules/pkg'}, 'node_modules/pkg/index.js', False),
                  ('Bash', {'command': 'Invoke-WebRequest https://example.org/x'},
                   'Invoke-WebRequest : The remote server returned an error: (404) Not Found.', False),
                  ('Bash', {'command': 'curl -s https://example.org/x'}, {'output': 'curl: (22) The requested URL returned error: 404'}, False),
                  ('Bash', {'command': 'curl -s https://docs.python.org/3/'}, 'curl: (6) Could not resolve host: docs.python.org', False),
                  ('Bash', {'command': 'gh search code "x"'}, 'error connecting to api.github.com', False),
                  ('Bash', {'command': library}, "Cannot find path 'C:/Python314/Lib/site-packages/requests/api.py' because it does not exist.", False)]
        for number, (tool, given, response, counts) in enumerate(cases):
            with self.subTest(tool=tool, given=given, response=response):
                about = {'session_id': f's{number}', 'turn_id': 't1', 'transcript_path': log}
                self.post('cat x/karpathy-guidelines/SKILL.md x/ponytail/SKILL.md', **about)
                if counts:
                    self.assertRegex(tool, hooks.WATCH_POST)
                self.call('PostToolUse', tool=tool, response=response, **{**about, 'tool_input': given})
                result = self.call('PreToolUse', self.edit, 'apply_patch', **about)
                self.assertEqual(counts, result is None)

    def test_hosted_search_in_the_transcript_counts(self):
        self.skills()
        found = {'type': 'Extension', 'kind': 'web.search', 'action': {'type': 'search', 'query': 'x'}, 'results': [{'title': 'x'}]}
        empty = {**found, 'results': []}
        self.assertIn('research', self.deny(self.edit, turn_id='t1', transcript_path=self.transcript(('t1', empty))))
        log = self.transcript(('t1', found))
        self.assertIsNone(self.call('PreToolUse', self.edit, 'apply_patch', turn_id='t1', transcript_path=log))
        self.assertIn('new request', self.deny(self.edit, turn_id='t2', transcript_path=log))
        self.assertIsNone(self.call('PreToolUse', self.edit, 'apply_patch', turn_id='t2', transcript_path=log))
        log = self.transcript(('t1', found), ('t3', found))
        self.assertIsNone(self.call('PreToolUse', self.edit, 'apply_patch', turn_id='t3', transcript_path=log))
        self.assertIsNone(self.call('PreToolUse', self.edit, 'apply_patch', turn_id='t4', transcript_path=log, agent_id='a'))

    def test_quoted_search_record_is_not_research(self):
        self.skills()
        quoted = json.dumps({'type': 'item_completed', 'item': {'type': 'Extension', 'kind': 'web.search', 'results': [1]}})
        log = self.transcript(rows=[{'type': 'response_item', 'payload': {'type': 'message', 'content': [{'text': quoted}]}}])
        for _ in range(2):
            self.assertIn('research', self.deny(self.edit, turn_id='t1', transcript_path=log))

    def test_unknown_transcript_refuses_once(self):
        odd = {'type': 'event_msg', 'payload': {'type': 'web_search_finished_v9'}}
        flat = {'type': 'event_msg', 'payload': {'type': 'item_completed', 'kind': 'web.search', 'results': [1]}}
        old = {'type': 'WebSearch', 'query': 'x', 'action': {'type': 'search'}}
        logs = (lambda: None, lambda: str(self.root / 'gone.jsonl'), lambda: {'filepath': 'x'}, lambda: str(self.root),
                lambda: self.transcript(meta=False), lambda: self.transcript(rows=[odd]), lambda: self.transcript(rows=[flat]), lambda: self.transcript(('t1', old)),
                lambda: self.transcript(('t1', {'type': 'Extension', 'kind': 'web.search'})),
                lambda: self.transcript(('t1', {'type': 'Other', 'kind': 'web.search', 'results': [1]})))
        for number, make in enumerate(logs):
            log = make()
            about = {'session_id': f'u{number}', 'turn_id': 't1', 'transcript_path': log}
            self.post('cat x/karpathy-guidelines/SKILL.md x/ponytail/SKILL.md', **about)
            self.assertIn('research', self.deny(self.edit, **about))
            self.assertIsNone(self.call('PreToolUse', self.edit, 'apply_patch', **about))

    def changed(self, command, cwd='C:/work/app'):
        data = {'tool_name': 'Bash', 'cwd': cwd, 'tool_input': {'command': command}, 'session_id': 's1', 'hook_event_name': 'PreToolUse'}
        return sorted({path.relative_to(Path(cwd)).as_posix() for path in hooks.changes(data)[0] if path.is_relative_to(Path(cwd))})

    def test_text_that_names_a_write_is_not_a_write(self):
        patch = '*** Begin Patch\n*** Update File: a.py\n@@\n-a\n+b\n*** End Patch'
        for command in ("cat > notes.md <<'E'\nSet-Content a.py 1\nE", f"cat > notes.md <<'E'\n{patch}\nE", f'git commit -m "x\n{patch}"',
                        'git commit -m "x\nRemove-Item a.py"', 'rg "x > a.py" docs'):
            self.assertNotIn('a.py', self.changed(command), command)
        for text in ('Remove-Item a.py', patch):
            self.assertEqual(['notes.md'], self.changed(f"Set-Content notes.md @'\n{text}\n'@"), text)
        for command in (f"apply_patch <<'E'\n{patch}\nE", f"@'\n{patch}\n'@ | apply_patch", f"cat <<'E' | apply_patch\n{patch}\nE",
                        'Remove-Item a.py', 'Remove-Item -Force a.py', 'Remove-Item -Recurse -Force -LiteralPath "a.py"', 'Clear-Content -Path a.py',
                        "Set-Content -Encoding utf8 -NoNewline a.py 'x'", '$d = "C:/work/app"; Remove-Item "$d/a.py"'):
            self.assertEqual(['a.py'], self.changed(command), command)

    def test_powershell_paths_follow_the_folder(self):
        self.assertEqual(['sub/a.py'], self.changed('Set-Location sub; Set-Content a.py 1'))
        self.assertEqual(['sub/a.md'], self.changed('cd sub; Remove-Item a.md; cd ..'))
        self.assertEqual([], self.changed('Remove-Item "$env:TEMP/a.py"'))

    def test_graph_query_kept_in_a_variable_counts(self):
        for command, counts in (('$r = graphify query "a"', True), ('graphify.cmd query a', True), ('echo graphify query a', False)):
            self.assertEqual(counts, bool(hooks.QUERY.search(command)), command)

    def test_unreadable_transcript_refuses_once(self):
        self.skills()
        log = self.transcript()
        with patch('builtins.open', side_effect=PermissionError):
            self.assertEqual('unknown', hooks.hosted_search(log, 't1'))

    def test_later_turn_never_blocks_for_good(self):
        self.skills()
        self.assertIn('research', self.deny(self.edit, turn_id='t1'))
        self.assertIsNone(self.call('PreToolUse', self.edit, 'apply_patch', turn_id='t1'))
        self.post(self.edit, 'apply_patch', turn_id='t1')
        self.call('Stop')
        log = self.transcript()
        self.assertIsNone(self.call('PreToolUse', self.edit, 'apply_patch', turn_id='s1', transcript_path=log, agent_id='a'))
        self.assertIn('new request', self.deny(self.edit, turn_id='t2', transcript_path=log))
        self.assertIsNone(self.call('PreToolUse', self.edit, 'apply_patch', turn_id='t2', transcript_path=log))

    def test_icm(self):
        create = self.edit.replace('src/a.py', 'CONTEXT.md')
        self.assertIn('icm-architect', self.deny(create))
        self.post('cat skills/icm-architect/SKILL.md')
        self.assertIsNone(self.call('PreToolUse', create, 'apply_patch'))

    def test_design(self):
        self.ready()
        (self.cwd / 'DESIGN.md').touch()
        css = self.edit.replace('src/a.py', 'main.css')
        self.assertIn('ui-ux-pro-max', self.deny(css))
        self.post('cat pack-design/ui-ux-pro-max/SKILL.md')
        self.assertIn('DESIGN.md', self.deny(css))
        self.post('Get-Content DESIGN.md')
        self.assertIsNone(self.call('PreToolUse', css, 'apply_patch'))
        self.post(css, 'apply_patch')
        self.assertIn('view_image', self.call('Stop')['reason'])

    def test_design_mcp(self):
        name = 'mcp__figma__use_figma'
        self.assertRegex(name, hooks.WATCH)
        self.assertIn('craft-floor', self.deny('', name))
        self.post('cat design/impeccable/.agents/skills/impeccable/reference/craft-floor.md')
        self.assertIsNone(self.call('PreToolUse', tool=name))
        self.post(tool=name)
        self.post(tool='view_image')
        self.assertIsNone(self.call('Stop'))

    def given(self, event, tool, given, response=None):
        return self.call(event, tool=tool, response=response, tool_input=given)

    def test_design_connectors(self):
        canva, drive = 'mcp__codex_apps__canva_', 'mcp__codex_apps__google_drive_batch_update_'
        move = {'operations': [{'type': 'replace_text'}, {'type': 'position_element'}]}
        style = {'requests': [{'insertText': {}}, {'updateParagraphStyle': {}}]}
        looks = [(canva + 'edit_design', move), (canva + 'create_design', {'brief': 'x'}), (canva + 'generate_image', {}),
                 (canva + 'resize_design', {}), ('mcp__codex_apps__canva__edit_design', move), ('image_genimagegen', {'prompt': 'x'}),
                 (drive + 'presentation', style), (drive + 'document', style),
                 ('mcp__codex_apps__google_drive__batch_update_presentation', style),
                 (drive + 'spreadsheet', {'requests': [{'repeatCell': {'fields': '*'}}]})]
        text = [(canva + 'edit_design', {'operations': [{'type': 'replace_text'}, {'type': 'replace_speaker_notes'}]}),
                (canva + 'edit_design', {'finalize': 'commit'}), (drive + 'document', {'requests': [{'insertText': {}}]}),
                (drive + 'presentation', {'requests': [{'updatePageElementAltText': {'title': 'Cat'}}]})]
        for tool, given in looks + text:
            with self.subTest(tool=tool, given=given):
                self.assertRegex(tool, hooks.WATCH)
                self.assertRegex(tool, hooks.WATCH_POST)
                result = self.given('PreToolUse', tool, given)
                if (tool, given) in text:
                    self.assertIsNone(result)
                else:
                    self.assertIn('craft-floor', result['hookSpecificOutput']['permissionDecisionReason'])
        self.assertNotRegex(canva + 'read_design', hooks.WATCH)

    def test_artifact_tool_is_design(self):
        load = "const { Presentation } = await import('@oai/artifact-tool');"
        for tool in ('mcp__node_repl__js', 'mcp__cua_repl__js'):
            self.assertRegex(tool, hooks.WATCH)
            self.assertIsNone(self.given('PreToolUse', tool, {'code': "await page.click('a')"}))
            self.assertIsNone(self.given('PreToolUse', tool, {'code': load + ' await workbook.render({scale: 2})'}))
            reason = self.given('PreToolUse', tool, {'code': load + ' deck.slides.add()'})
            self.assertIn('craft-floor', reason['hookSpecificOutput']['permissionDecisionReason'])
            self.assertIsNone(self.given('PreToolUse', tool, {'code': load + ' console.log(range.format.columnWidth)'}))
            later = self.given('PreToolUse', tool, {'code': 'deck.slides.add()'})
            self.assertIn('craft-floor', later['hookSpecificOutput']['permissionDecisionReason'])
        self.assertIsNone(self.call('PreToolUse', tool=tool, session_id='other', tool_input={'code': 'deck.slides.add()'}))
        self.ready()
        (self.cwd / 'build.mjs').write_text('const x = 1\n')
        patch_text = ("*** Begin Patch\n*** Update File: build.mjs\n@@\n+import { Workbook } from '@oai/artifact-tool'\n"
                      '+sheet.getRange("A1").format.columnWidth = 20\n*** End Patch')
        self.assertIn('craft-floor', self.deny(patch_text))
        self.post('Get-Content C:/x/skills/spreadsheets/style_guidelines.md')
        self.assertIsNone(self.call('PreToolUse', patch_text, 'apply_patch'))

    def test_only_a_returned_image_counts_as_viewing(self):
        image = {'type': 'image', 'data': 'AA', 'mimeType': 'image/png'}
        wrapped = {'content': [{'type': 'text', 'text': json.dumps({'content': [image]})}]}
        link = {'content': [{'type': 'text', 'text': '{"thumbnail_urls": ["https://x/a.png"]}'}]}
        quoted = {'content': [{'type': 'text', 'text': '{"type": "image"}'}]}
        ordered = {'content': [dict(sorted(image.items()))]}
        edit = 'mcp__codex_apps__canva_edit_design'
        move = {'operations': [{'type': 'position_element'}]}
        shots = ('mcp__chrome_devtools__take_screenshot', 'mcp__agent_desktop__desktop_screenshot', 'mcp__node_repl__js',
                 'mcp__cua_repl__js', 'mcp__codex_apps__canva_read_design', 'mcp__codex_apps__canva__get_design_pages',
                 'mcp__codex_apps__google_drive_get_slide_thumbnail', edit)
        for tool in shots:
            for response, seen in ((link, False), (quoted, False), (ordered, True), ({**wrapped, 'isError': True}, False), (wrapped, True), ({'content': [image]}, True)):
                with self.subTest(tool=tool, seen=seen):
                    self.assertRegex(tool, hooks.WATCH_POST)
                    self.given('PostToolUse', edit, move, link)
                    self.given('PostToolUse', tool, {}, response)
                    self.assertEqual(seen, self.call('Stop') is None)
        self.given('PostToolUse', edit, move, link)
        self.post('cat log.json', response=json.dumps(image))
        self.assertIn('view_image', self.call('Stop')['reason'])
        self.given('PostToolUse', 'image_genimagegen', {}, [{'type': 'input_image', 'image_url': 'data:image/png;base64,AA'}])
        self.assertIsNone(self.call('Stop'))

    def test_ui_refusal_names_the_skill_file(self):
        self.ready()
        self.assertIn('skills/ui-ux-pro-max/.claude/skills/ui-ux-pro-max/SKILL.md', self.deny(self.edit.replace('src/a.py', 'main.css')))

    def test_install_preserves_existing_and_runs(self):
        file = self.home / 'hooks.json'
        original = {'hooks': {'Stop': [{'hooks': [{'type': 'command', 'command': 'echo existing'}]}]}, 'description': 'other'}
        file.write_text(json.dumps(original))
        hooks.configure(True)
        once = file.read_bytes()
        hooks.configure(True)
        self.assertEqual(once, file.read_bytes())
        config = json.loads(once)['hooks']
        self.assertEqual(set(config), set(hooks.EVENTS))
        self.assertEqual(2, len(config['Stop']))
        self.assertTrue(re.fullmatch(config['PreToolUse'][0]['matcher'], 'apply_patch'))
        command = config['SessionStart'][0]['hooks'][0]['command']
        payload = dict(hook_event_name='SessionStart', session_id='test', cwd=str(self.cwd), source='startup')
        result = subprocess.run(command if os.name == 'nt' else shlex.split(command),
                                input=json.dumps(payload), text=True, cwd=self.cwd, timeout=15, capture_output=True,
                                env=dict(os.environ, CODEX_HOME=str(self.home), USERPROFILE=str(self.root), HOME=str(self.root)))
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn('karpathy', json.loads(result.stdout)['hookSpecificOutput']['additionalContext'])
        hooks.configure(False)
        self.assertEqual(original, json.loads(file.read_bytes()))

    def test_invalid_settings(self):
        path = self.home / 'hooks.json'
        path.write_text('{')
        with self.assertRaises(ValueError):
            hooks.configure(True)
        self.assertEqual('{', path.read_text())


    def test_long_output_does_not_stall(self):
        begin = time.perf_counter()
        self.post('Get-Content bundle.js', response='a' * 110_000)
        self.post('pytest', response='\n' * 110_000)
        self.assertLess(time.perf_counter() - begin, 3)

    def test_failed_query_is_not_credit(self):
        self.ready()
        self.large.return_value = 'run graphify query'
        self.post('graphify query "x"', response="graphify : The term 'graphify' is not recognized as the name of a cmdlet")
        self.assertIn('graphify query', self.deny(self.edit))
        self.post('graphify query "x"', response='node a')
        self.assertIsNone(self.call('PreToolUse', self.edit, 'apply_patch'))

    def test_library_name_in_a_search_pattern_is_not_research(self):
        self.skills()
        log = self.transcript()
        for command in ('rg -n "node_modules/pkg/index.js" README.md', "rg -g '*.md' 'node_modules/pkg/index.js' README.md", "rg ','"):
            self.post(command, response='1:x')
        self.assertIn('research', self.deny(self.edit, transcript_path=log))
        self.post('rg -n main node_modules/pkg/index.js', response='1:x')
        self.assertIsNone(self.call('PreToolUse', self.edit, 'apply_patch', transcript_path=log))

    def test_address_without_a_scheme_is_research(self):
        self.skills()
        self.given('PostToolUse', 'mcp__chrome_devtools__navigate_page', {'url': 'docs.python.org/3'})
        self.assertIsNone(self.call('PreToolUse', self.edit, 'apply_patch', transcript_path=self.transcript()))

    def test_script_that_only_names_upstream_passes(self):
        self.ready()
        folder = hooks.rules.REPO / 'tools/up'
        folder.mkdir(parents=True)
        (folder / 'a.py').touch()
        source = (folder / 'a.py').as_posix()
        self.assertIsNone(self.call('PreToolUse', f"python -c \"t = open('{source}').read(); open(out, 'w').write(t)\""))
        for code in (f"open('{source}', 'w').write('x')", f"open('{source}', 'w'); open(out, 'w')", f"Path(r'{source}').write_text('x')"):
            self.assertIn('upstream', self.deny(f'python -c "{code}"', 'Bash'), code)

    def test_cleanup_survives_a_file_removed_by_another_session(self):
        self.skills()
        stat, lost = Path.stat, []

        def gone(path, **kw):
            if path.parent == hooks.rules.STATE:
                lost.append(path)
                raise FileNotFoundError
            return stat(path, **kw)

        with patch.object(Path, 'stat', gone), patch.object(Path, 'is_file', return_value=True):
            hooks.rules.clean_state()
        self.assertTrue(lost)

    def test_settings_changed_during_backup_are_kept(self):
        file = self.home / 'hooks.json'
        file.write_text('{}')
        write = Path.write_bytes

        def racing(path, content):
            if path.suffix == '.bak':
                file.write_text('{"new": 1}')
            return write(path, content)

        with patch.object(Path, 'write_bytes', racing), self.assertRaises(ValueError):
            hooks.configure(True)
        self.assertEqual('{"new": 1}', file.read_text())


    def test_stop_sees_what_git_sees(self):
        for args in (['init', '-q'], ['add', '.'], ['-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'x']):
            subprocess.run(['git', *args], cwd=self.cwd, check=True, capture_output=True)
        (self.cwd / 'a.py').write_text('x = 1\n')
        subprocess.run(['git', 'add', 'a.py'], cwd=self.cwd, check=True)
        subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'y'], cwd=self.cwd, check=True)
        full = 'diff --git a/a.py b/a.py\n+x = 2\n'
        self.ready()
        self.call('PreToolUse', 'python scripts/fix.py')
        (self.cwd / 'a.py').write_text('x = 2 # c\n')
        time.sleep(0.03)
        self.post('git diff --stat', response=' a.py | 2 +-')
        reason = self.call('Stop')['reason']
        for text in ('no test run', 'no full diff was viewed of a.py', '# c'):
            self.assertIn(text, reason)
        self.assertIsNone(self.call('Stop', stop_hook_active=True))
        self.call('PreToolUse', 'python scripts/fix.py')
        (self.cwd / 'a.py').write_text('x = 3\n')
        time.sleep(0.03)
        self.post('pytest', response='3 passed')
        self.post('git diff', response=full)
        self.post('pytest tests/b', response='1 failed')
        self.assertIn('no test run', self.call('Stop')['reason'])
        self.post('pytest', response='3 passed')
        self.assertIsNone(self.call('Stop'))

    def test_short_read_of_a_skill_does_not_count(self):
        self.post('gh search code "x"', response='openai/codex: x')
        self.post('head -5 x/karpathy-guidelines/SKILL.md; cat x/ponytail/SKILL.md | head -n 3; rg --files x/ponytail/SKILL.md')
        for name in ('karpathy', 'ponytail'):
            self.assertIn(name, self.deny(self.edit))


    def test_edit_outside_the_repository_needs_a_test(self):
        subprocess.run(['git', 'init', '-q'], cwd=self.cwd, check=True)
        edit = self.edit.replace('src/a.py', '../other/app.py')
        self.ready()
        self.call('PreToolUse', edit, 'apply_patch')
        self.post(edit, 'apply_patch')
        self.assertIn('no test run', self.call('Stop')['reason'])

    def test_log_shows_evidence(self):
        with patch.object(hooks.rules, 'LOG', self.home / 'log'):
            data = dict(cwd=str(self.cwd), session_id='case', hook_event_name='PostToolUse', tool_name='Bash',
                        tool_input={'command': 'pytest -q'}, tool_response='3 passed', tool_use_id='call_1', turn_id='t1')
            hooks.rules.logged('codex', 'PostToolUse', data, hooks.Session(data).handle)
            hooks.rules.logged('codex', 'PreToolUse', data, lambda: self.call('PreToolUse', self.edit, 'apply_patch'))
            rows = [json.loads(line) for line in next((self.home / 'log').glob('*')).read_text(encoding='utf-8').splitlines()]
        self.assertEqual(('codex', 'call_1', 't1', 'pytest -q'), tuple(rows[0][key] for key in ('agent', 'call', 'turn', 'action')))
        self.assertEqual((True, True, ['tested']), tuple(rows[1][key] for key in ('ok', 'tested', 'marks')))
        self.assertEqual(('refused', 'steps', 1), (rows[3]['decision'], rows[3]['rule'], len(rows[3]['code'])))

    def test_log_tells_a_retry_from_research(self):
        self.skills()
        states = []
        for step in (None, None, 'gh search code "x"'):
            if step:
                self.post(step, response='openai/codex: x', turn_id='t')
            hooks.rules.FACTS.clear()
            self.call('PreToolUse', self.edit, 'apply_patch', turn_id='t')
            states.append(hooks.rules.FACTS['research'])
        self.assertEqual(['unknown', 'retry', 'seen'], states)


if __name__ == '__main__':
    unittest.main()
