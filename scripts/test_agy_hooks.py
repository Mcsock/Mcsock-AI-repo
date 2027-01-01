from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agy_hooks
import claude_hooks as lean
import hook_doctor as doctor
import rule_hooks as rules
import test_claude_hooks as base
import test_codex_hooks as codex

DELEGATED = '<run_permissions>You may edit files.</run_permissions> do the task'
CUT = ("The tool's output was truncated due to being too long. You can find the full output in a file at file:///C:/x/steps/347/output.txt.\n\n"
       'Here is a preview with the middle of the output truncated:\n')
READ_ONLY = '<run_permissions>This run is read-only.</run_permissions> look at the code'


class Player(base.Steps, doctor.Agy):
    def agent(self, kind):
        self.child = 'child'
        text = self.start('startup')
        self.child = ''
        return text

    def editing(self, name, old, new):
        return 'edit_file', {'Path': str(self.project / name), 'Target': old, 'Replacement': new}

    def load(self, skill=base.STE, ok=True):
        path = self.skill(skill)
        text = path.read_text(encoding='utf-8')
        self.finish('read_file', {'Path': str(path)}, f'Showing lines 1-{len(text.splitlines())} of {len(text.splitlines())}\n{text}', ok)

    def skim(self, skill=base.STE):
        text = self.skill(skill).read_text(encoding='utf-8')
        self.finish('read_file', {'Path': str(self.skill(skill)), 'EndLine': 60}, text[:min(len(text) - 2, 3000)], True)


class AgyTests(codex.CodexTests):
    agent, kind, hooks = 'agy', Player, 5
    copied = ('agy_hooks.py', *codex.CodexTests.copied)
    here = (*(('run_command', call[1]['command']) for call in codex.CodexTests.here), ('read_file', 'C:/py/Lib/site-packages/requests/api.py'), ('search_web', 'x'))
    here = tuple((name, {{'run_command': 'CommandLine', 'read_file': 'Path', 'search_web': 'query'}[name]: value}) for name, value in here)

    test_start_skill_for_a_subagent = None
    test_start_skill_that_does_not_fit_is_named = None
    test_gate_skill_after_compaction = None
    test_gate_skill_at_the_end_after_compaction = None

    def test_gate_skill_and_a_subagent(self):
        a = self.player()
        a.lookup()
        self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))
        with a.subagent():
            self.assertIn('ponytail', a.ask_write('b.py', 'x = 1\n') or '')
            a.prepares()
            self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))
        b = self.fresh(self.make('second'))
        b.lookup()
        with b.subagent():
            b.prepares()
        self.assertIn('ponytail', b.ask_write('b.py', 'x = 1\n') or '')

    def test_gate_skill_has_no_compaction(self):
        a = self.player()
        a.lookup()
        a.start('compact')
        self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))

    def test_a_long_output_that_was_cut_still_counts(self):
        a = self.armed()
        tool, given = a.shelling('pyright a.py')
        edit = a.editing('a.py', 'x = 1', 'x = 2')
        for output, refused in (('Command is running in the background', True), (CUT + 'Command exited with code 1.\n\nCommand output:\n3 errors, 0 warnings', False)):
            a.fire('PostToolUse', tool, a.data('PostToolUse', result=output, error='', **a.call(tool, given)))
            a.new_call()
            self.assertEqual(refused, a.ask(*edit) is not None, output)


class AgyOnlyTests(unittest.TestCase):
    setUpClass, make, player = classmethod(AgyTests.setUpClass.__func__), classmethod(AgyTests.make.__func__), AgyTests.player
    agent, kind, writer, own_repo, copied, fresh = 'agy', Player, AgyTests.writer, AgyTests.own_repo, AgyTests.copied, AgyTests.fresh

    def test_delegated_run_without_the_code_tools(self):
        box = self.make('tools')
        doctor.arm(box)
        a = self.fresh(box)
        a.request(DELEGATED)
        a.prepares()
        for name in 'abcd':
            a.put(f'{name}.py', 'x = 1\n')
            self.assertIsNone(a.ask(*a.editing(f'{name}.py', 'x = 1', 'x = 2')))
        a.change()
        a.test()
        self.assertIsNone(a.stop(said='xong'))

    def test_delegated_run(self):
        a = self.fresh()
        a.request(f'{DELEGATED} theo skill karpathy-guidelines')
        self.assertIsNone(a.heard)
        text = a.start('startup')
        self.assertNotIn('Nguồn', text)
        self.assertNotIn('Body of', text)
        self.assertIn('ponytail', text)
        self.assertIsNone(a.ask_write('data.txt', 'x'))
        said = a.ask_write('b.py', 'x = 1\n')
        self.assertIn('ponytail', said)
        self.assertNotIn('Nguồn cũ', said)
        a.prepares()
        self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))
        self.assertIn('upstream', a.ask_write(doctor.REPO / 'tools/ponytail/a.md', 'x\n'))
        a.child = 'child'
        a.prepares()
        self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))
        a.child = ''
        a.change(text='x = 2  # why\n')
        said = a.stop()
        for word in ('no test run', 'new comments'):
            self.assertIn(word, said)
        for word in ('Nguồn', 'Edge case', 'research', 'karpathy'):
            self.assertNotIn(word, said)
        a.stop(again=True)
        a.request('a normal request in the same session')
        self.assertIn('Nguồn cũ', a.ask_write('b.py', 'x = 1\n'))
        a.child = 'child'
        self.assertIn('Nguồn cũ', a.ask_write('b.py', 'x = 1\n'))

    def test_read_only_run(self):
        a = self.player()
        a.request(READ_ONLY)
        a.change()
        self.assertIsNone(a.stop())

    def test_documents_in_a_run_from_claude(self):
        a = self.writer()
        a.request(DELEGATED)
        self.assertIn(base.STE, a.ask_write('new.md', 'New text.\n'))
        a.change('new.md', 'Stop; then go.\n')
        said = a.stop()
        self.assertIn('did not load', said)
        self.assertIn('new.md:1 semicolon', said)
        a.stop(again=True)
        a.request(READ_ONLY)
        self.assertIn(base.STE, a.ask_write('b.md', 'New text.\n'))
        a.change('b.md', 'Stop; then go.\n')
        self.assertIsNone(a.stop())

    def test_structure_files_in_a_run_from_claude(self):
        a = self.writer(skills=(base.ICM,))
        a.request(DELEGATED)
        self.assertIn(base.ICM, a.ask_write('docs/new.md', 'New text.\n') or '')
        a.change('docs/new.md', 'New text.\n')
        self.assertIn(f'{base.ICM}: docs/new.md', a.stop() or '')
        a.stop(again=True)
        a.request(READ_ONLY)
        self.assertIn(base.ICM, a.ask_write('more/b.md', 'New text.\n') or '')
        a.change('more/b.md', 'New text.\n')
        self.assertIsNone(a.stop())

    def test_a_run_from_claude_skips_the_check_of_this_repo(self):
        a = self.own_repo()
        a.request(DELEGATED)
        a.change('notes.md', 'New text.\n')
        self.assertIsNone(a.stop())

    def test_text_that_is_added_to_the_end_of_a_document(self):
        a = self.writer()
        a.put('notes.md', 'Old text.\n')
        for more, passes in (({}, True), ({'Append': True}, False)):
            said = a.ask('write_file', {'Path': str(a.project / 'notes.md'), 'Content': 'Old text.\n', **more})
            self.assertEqual(passes, said is None, more)

    def test_the_same_text_at_the_end_of_three_files(self):
        calls = [agy_hooks.map_tool('write_file', {'Path': name, 'Append': True, 'Content': 'foo(1)\n'})[1] for name in ('b.py', 'b.py', 'c.py', 'd.py')]
        with tempfile.TemporaryDirectory() as folder, patch.object(rules, 'STATE', Path(folder) / 'state'), patch.object(rules, 'scratch', lambda path: False):
            found = []
            for given in calls:
                path = Path(folder) / given['file_path']
                path.write_text('x = 1\n', encoding='utf-8')
                file, fresh, third = lean.repeated({'session_id': 's'}, [(path, given)])
                found.append(third)
                for row in fresh:
                    file.parent.mkdir(exist_ok=True)
                    rules.append(file, row)
        self.assertEqual([False, False, False, True], found)

    def test_time_of_a_reply(self):
        utc = agy_hooks.written({'created_at': '2027-01-01T13:30:00Z'})
        self.assertEqual((1798810201 * 10**9, utc, 0), (utc, agy_hooks.written({'created_at': '2027-01-01T20:30:00+07:00'}), agy_hooks.written({})))

    def test_only_a_finished_turn_is_checked(self):
        a = self.player()
        a.change()
        self.assertIsNone(a.stop(terminationReason='USER_CANCELED'))
        self.assertIsNone(a.stop(fullyIdle=False))
        a.child = 'child'
        self.assertIsNone(a.stop())
        a.child = ''
        self.assertIsNone(a.invoke())
        self.assertIsNone(a.invoke(1))
        self.assertIn('no test run', a.stop())

    def test_waking_after_the_reminder_keeps_the_turn(self):
        a = self.player()
        a.change()
        self.assertIsNotNone(a.stop())
        a.invoke()
        a.change(text='x = 9\n')
        self.assertIsNone(a.stop())

    def test_same_words_in_a_new_request(self):
        a = self.player()
        a.lookup()
        self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))
        a.stop()
        a.request()
        self.assertIsNotNone(a.ask_write('b.py', 'x = 1\n'))

    def test_reply_that_is_not_in_the_transcript_yet(self):
        a = self.player()
        a.lookup()
        a.change()
        a.test()
        a.say('working', tool_calls=[{'name': 'run_command'}])
        self.assertIsNone(a.fire('Stop', None, a.data('Stop', terminationReason='NO_TOOL_CALL', fullyIdle=True)))

    def test_exit_code_in_the_output(self):
        for text, wanted in (('Command exited with code 1.\nCommand output:\nx', {'exit_code': 1, 'output': 'x'}), ('Command exited with code 0.\n', {'exit_code': 0, 'output': ''}),
                             ('Duration: 2s\nCommand exited with code 0.\nCommand output:\nOK', {'exit_code': 0, 'output': 'OK'}), ('Command is running in the background', None),
                             (CUT + 'Command exited with code 1.\n\nCommand output:\nx', {'exit_code': 1, 'output': 'x'}), (CUT + 'Tool is running as a background task', None),
                             ('note\n' + CUT + 'Command exited with code 0.\n', None)):
            self.assertEqual(wanted, agy_hooks.map_response('run_command', text, ''))

    def test_local_page_is_not_research(self):
        a = self.player()
        a.fetch('http://localhost:3000/')
        a.fetch('https://example.com', False)
        self.assertIsNotNone(a.ask_write('b.py', 'x = 1\n'))
        a.finish('call_mcp_tool', {'ServerName': 'context7', 'ToolName': 'query-docs', 'Arguments': {'query': 'x'}}, 'x', True)
        self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))

    def test_matchers(self):
        for matcher, yes, no in ((agy_hooks.WATCH, ('write_file', 'edit_file'), ('run_command', 'read_file')),
                                 (agy_hooks.WATCH_POST, ('run_command', 'read_file', 'search_web', 'mcp_context7_query-docs', 'mcp_canva_edit-design', 'call_mcp_tool'), ('write_file', 'list_dir'))):
            for name in yes + no:
                self.assertEqual(name in yes, bool(re.search(matcher, name)), name)

    def test_command_line_with_spaces(self):
        with tempfile.TemporaryDirectory() as folder:
            shim, script = Path(folder) / 'py dir/run py.cmd', Path(folder) / 'script dir/echo args.py'
            for path, text in ((shim, f'@"{Path(sys.executable).as_posix()}" %*\r\n'), (script, 'import sys; print(sys.argv[1:])\n')):
                path.parent.mkdir()
                path.write_text(text, encoding='utf-8')
            done = subprocess.run(f'cmd.exe /c {agy_hooks.command_line(shim, script)}', capture_output=True, text=True, timeout=15)
            self.assertEqual((0, "['run']"), (done.returncode, done.stdout.strip()), done.stderr)


if __name__ == '__main__':
    unittest.main()
