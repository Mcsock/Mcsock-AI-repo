import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hook_doctor as doctor
import test_claude_hooks as base

ALL = ('codex', 'agy')


class DoctorTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        usual = patch.dict('os.environ')
        usual.start()
        self.addCleanup(usual.stop)

    def test_every_agent_plays_every_rule(self):
        rules = {name for name in dir(base.ClaudeTests) if name.startswith('test_')}
        for script, missing in (('test_codex_hooks', {'test_stop_test_waits_for_a_background_run', 'test_safe_install_replaces_the_older_set', 'test_gate_ste_after_the_command_of_the_owner',
                                                      'test_gate_icm_after_the_command_of_the_owner',
                                                      'test_gate_named_after_the_command_of_the_owner', 'test_start_named_after_the_command_of_the_owner'}),
                                ('test_agy_hooks', {'test_stop_test_waits_for_a_background_run', 'test_safe_install_replaces_the_older_set', 'test_gate_ste_after_the_command_of_the_owner',
                                                      'test_gate_icm_after_the_command_of_the_owner',
                                                      'test_gate_named_after_the_command_of_the_owner', 'test_start_named_after_the_command_of_the_owner',
                                                      'test_start_skill_for_a_subagent', 'test_start_skill_that_does_not_fit_is_named', 'test_gate_skill_after_compaction',
                                                      'test_gate_skill_at_the_end_after_compaction'})):
            played = {name.split('.')[1] for part in doctor.tests_in(f'{script}.py') for name in part}
            self.assertEqual(missing, rules - played)

    def test_a_broken_hook_fails_its_test(self):
        with patch.object(doctor, 'run_tests', side_effect=AssertionError('1 failed')), patch.object(doctor, 'tests_in', return_value=([], ['x'])):
            self.assertEqual({'FAIL'}, {row[0] for row in doctor.suites()})

    def test_a_suite_that_cannot_be_imported_fails_alone(self):
        for name, text in (('suite_import', 'import no_such_module\n'), ('suite_syntax', 'def broken(:\n')):
            (self.root / f'{name}.py').write_text(text, encoding='utf-8')
        real, swap = doctor.tests_in, {'test_rule_hooks.py': 'suite_import.py', 'test_agy_hooks.py': 'suite_syntax.py'}
        with patch.object(sys, 'path', [str(self.root), *sys.path]), patch.object(doctor, 'tests_in', side_effect=lambda script: real(swap[script]) if script in swap else ([], ['x'])), \
                patch.object(doctor, 'run_tests', return_value=''), patch.object(doctor, 'coverage'):
            rows = doctor.suites()
        self.assertEqual({'test_rule_hooks.py': 'no_such_module', 'test_agy_hooks.py': 'invalid syntax'}, {row[2]: word for row in rows for word in ('no_such_module', 'invalid syntax') if row[0] == 'FAIL' and word in row[3]})
        self.assertEqual({'test_hook_doctor.py', 'test_claude_hooks.py', 'test_codex_hooks.py', 'test_dsh_hooks.py'}, {row[2] for row in rows if row[0] == 'PASS'})

    def test_config_folder_that_the_owner_moved(self):
        for agent, name in (('claude', 'CLAUDE_CONFIG_DIR'), ('codex', 'CODEX_HOME')):
            with patch.dict('os.environ', {name: str(self.root)}):
                self.assertEqual(self.root, doctor.home_of(agent))
                self.assertNotIn(name, doctor.Box(agent, self.root / agent).env)
            with patch.dict('os.environ', {name: ''}):
                self.assertEqual(Path.home() / f'.{agent}', doctor.home_of(agent))
        file = self.root / 'projects/p/one.jsonl'
        file.parent.mkdir(parents=True)
        file.touch()
        with patch.dict('os.environ', {'CLAUDE_CONFIG_DIR': str(self.root)}):
            self.assertEqual([file], doctor.session_files('claude'))

    def test_sessions_of_the_app_and_the_cli_of_antigravity(self):
        files = [self.root / f'.gemini/{name}/brain/one/.system_generated/logs/transcript.jsonl' for name in ('antigravity', 'antigravity-cli')]
        for file in files:
            file.parent.mkdir(parents=True)
            file.touch()
        with patch.object(doctor.Path, 'home', return_value=self.root):
            self.assertEqual(files, sorted(doctor.session_files('agy')))

    def test_live_settings_that_differ_are_found(self):
        for agent in ('claude', *ALL):
            box = doctor.Box(agent, self.root / agent)
            box.live = box.setup('install')
            with self.subTest(agent=agent), patch.object(doctor, 'home_of', return_value=box.config.parent):
                self.assertIsNone(doctor.live_match(agent, box))
                text = box.config.read_text(encoding='utf-8')
                box.config.write_text(text.replace('"timeout": 60', '"timeout": 6'), encoding='utf-8')
                self.assertRaisesRegex(AssertionError, 'older or different', doctor.live_match, agent, box)
                box.config.write_text(json.dumps({}), encoding='utf-8')
                self.assertRaisesRegex(AssertionError, 'no hook is registered', doctor.live_match, agent, box)
                box.config.write_text(text, encoding='utf-8')
                command = box.config.read_text(encoding='utf-8')
                box.config.write_text(command.replace(Path(sys.executable).name, 'cmd.exe'), encoding='utf-8')
                self.assertRaises(AssertionError, doctor.live_match, agent, box)
                box.config.write_text(text, encoding='utf-8')
                if agent == 'claude':
                    old = {'type': 'command', 'command': 'python', 'args': ['-c', '__import__("rule_hooks").main(mode)', 'x', 'pre']}
                    for change, words in (({'disableAllHooks': True}, 'disableAllHooks'),
                                          ({'hooks': {**box.live['hooks'], 'PostToolUse': [{'hooks': [old]}]}}, 'older hook set')):
                        box.config.write_text(json.dumps({**box.live, **change}), encoding='utf-8')
                        self.assertRaisesRegex(AssertionError, words, doctor.live_match, agent, box)
                if agent == 'codex':
                    where = next(box.config.parent.glob('mcsock-hooks/*/repo.txt'))
                    kept = where.read_bytes()
                    where.write_text('C:/other', encoding='utf-8')
                    self.assertRaisesRegex(AssertionError, 'differs from the source', doctor.live_match, agent, box)
                    where.write_bytes(kept)
                    for name in ('rule_hooks.py', 'claude_hooks.py'):
                        copy = next(box.config.parent.glob(f'mcsock-hooks/*/{name}'))
                        kept = copy.read_bytes()
                        copy.write_text('x', encoding='utf-8')
                        self.assertRaisesRegex(AssertionError, 'differs from the source', doctor.live_match, agent, box)
                        copy.write_bytes(kept)
            with patch.object(doctor, 'home_of', return_value=self.root / 'absent'):
                self.assertIn('not on this computer', doctor.live_match(agent, box))

    def test_only_the_owner_can_finish_a_waiting_item(self):
        def fail(error):
            raise error

        late, broken = AssertionError('runs an older version'), RuntimeError('no answer')
        for case, agent, error, wanted in (('live_match', 'codex', late, 'WAIT'), ('live_trust', 'codex', late, 'WAIT'), ('live_match', 'codex', broken, 'FAIL'),
                                           ('live_match', 'claude', late, 'FAIL'), ('live_match', 'agy', late, 'FAIL'), ('safe_input', 'codex', late, 'FAIL')):
            self.assertEqual(wanted, doctor.attempt(case, agent, lambda: fail(error))[0], (case, agent))
        for statuses, code in ((('PASS', 'WAIT'), 0), (('PASS', 'SKIP'), 0), (('WAIT', 'FAIL'), 1)):
            shown = io.StringIO()
            rows = [(status, 'LIVE-MATCH', 'codex', 'run install') for status in statuses]
            with patch.object(doctor, 'conformance', return_value=rows), patch.object(doctor, 'play_all', return_value=[]), \
                    patch.object(doctor, 'compare_events', return_value=[]), contextlib.redirect_stdout(shown):
                self.assertEqual(code, doctor.main(['--quick']), statuses)
            self.assertEqual('WAIT' in statuses, 'WAIT LIVE-MATCH [codex]: run install' in shown.getvalue())
            self.assertIn(f'{statuses.count("WAIT")} waiting', shown.getvalue())

    def test_only_our_own_approved_hooks_count(self):
        self.assertEqual([], doctor.registered({'hooks': {'Stop': [{'hooks': [{'command': 'python D:/other/rule_hooks.py audit'}]}]}}, 'claude'))
        self.assertEqual(Path('C:/Program Files/Python/python.exe'), doctor.split({'command': 'C:/Program Files/Python/python.exe', 'args': ['-c', 'x']})[0])
        events = ('sessionStart', 'subagentStart', 'userPromptSubmit', 'preToolUse', 'postToolUse', 'stop')
        hooks = [{'eventName': event, 'command': 'ours', 'enabled': True, 'trustStatus': 'trusted'} for event in events]
        self.assertEqual([], doctor.untrusted(hooks, {'ours'}))
        self.assertEqual(['stop'], doctor.untrusted([*hooks[:5], {**hooks[5], 'command': 'theirs'}], {'ours'}))
        self.assertEqual(['stop'], doctor.untrusted([*hooks[:5], {**hooks[5], 'enabled': False}], {'ours'}))
        self.assertEqual(['stop'], doctor.untrusted([*hooks[:5], {**hooks[5], 'trustStatus': 'modified'}], {'ours'}))

    def test_a_broken_hook_is_found_without_its_suite(self):
        for code in ('GATE-ICM', 'GATE-STE', 'STOP-ICM-LOAD', 'STOP-STE', 'START-NAMED', 'GATE-SKILL', 'GATE-NAMED', 'STOP-NAMED'):
            source, found = self.root / code, next(item for item in doctor.BREAKS if doctor.code_of(item[0][0]) == code)
            doctor.copy_hooks(source)
            doctor.apply(found, source)
            rows = doctor.play_all(self.root / f'{code}-play', [name for name in found[0] if doctor.code_of(name) == code], source=source)
            with self.subTest(code=code), patch.object(doctor, 'suites', return_value=[('PASS', 'TESTS', script, '') for script in ('test_claude_hooks.py',)]):
                self.assertEqual({(code, agent) for agent in doctor.AGENTS}, {(row[1], row[2]) for row in rows if row[0] == 'FAIL'})
                shown = io.StringIO()
                with patch.object(doctor, 'conformance', return_value=[]), patch.object(doctor, 'play_all', return_value=rows), patch.object(doctor, 'compare_events', return_value=[]), patch.object(doctor, 'run_program'), \
                        contextlib.redirect_stdout(shown):
                    self.assertEqual(1, doctor.main([]))
                self.assertIn(f'FAIL {code} [codex]', shown.getvalue())

    def one(self, play, *quotes, name='gate_ste_made_up', agent='claude'):
        with patch.dict(doctor.CASES, {name: (play, quotes or ('One load MUST be sufficient for the full session',), doctor.ALL, 'full')}):
            return doctor.play_all(self.root / f'{name}-{len(list(self.root.iterdir()))}', [name], [agent])[0]

    def test_a_case_reports_how_to_repeat_it(self):
        status, code, agent, detail = self.one(lambda a: doctor.refused(None, 'asd-ste100'))
        self.assertEqual(('FAIL', 'GATE-STE', 'claude'), (status, code, agent))
        for words in ('expected a refusal', 'got no refusal', 'Rule: "One load MUST', '--case gate_ste_made_up claude'):
            self.assertIn(words, detail)
        self.assertEqual('FAIL', self.one(lambda a: a.problems.append('wrong format'))[0])
        self.assertIn('not in the constitution', self.one(lambda a: None, 'Hooks are optional')[3])
        self.assertEqual('PASS', self.one(lambda a: None)[0])

    def test_one_case_shows_its_events(self):
        for args, code, words in ((['--case', 'gate_ste_added_text', 'codex'], 0, ('PreToolUse apply_patch', 'PASS GATE-STE [codex]')),
                                  (['--case', 'gate_skill_missing', 'agy'], 0, ('PreToolUse', 'PASS GATE-SKILL [agy]'))):
            shown = io.StringIO()
            with contextlib.redirect_stdout(shown):
                self.assertEqual(code, doctor.main(args), shown.getvalue())
            for part in words:
                self.assertIn(part, shown.getvalue())

    def test_each_rule_of_the_new_codes_has_a_case(self):
        for owner in ('GATE-ICM', 'GATE-STE', 'STOP-ICM-LOAD', 'STOP-STE', 'START-SKILL', 'START-NAMED', 'GATE-SKILL', 'GATE-NAMED', 'STOP-NAMED', 'GATE-LANGUAGE', 'GATE-PATTERN', 'STOP-LANGUAGE', 'Language tool', 'Same change', 'Structure file', 'Document', 'Load', 'Name'):
            self.assertTrue([rule for rule in doctor.rules() if rule[0] == owner], owner)
            self.assertEqual([], [text for found, text in doctor.uncovered() if found == owner])
        text = doctor.CONSTITUTION.read_text(encoding='utf-8')
        copy = self.root / 'constitution.md'
        copy.write_text(text.replace('- **GATE-STE**: ', '- **GATE-STE**: The hook MUST say please. '), encoding='utf-8')
        with patch.object(doctor, 'CONSTITUTION', copy):
            self.assertIn(('GATE-STE', 'The hook MUST say please.'), doctor.uncovered())

    @patch.object(doctor, 'NO_HOOK', ('GATE-SKILL',))
    def test_a_code_without_a_hook_is_a_gap(self):
        def fail(a):
            raise AssertionError('expected x, got y')

        self.assertEqual('GAP', self.one(fail, name='gate_skill_made_up')[0])
        status, _, _, detail = self.one(lambda a: None, name='gate_skill_made_up')
        self.assertEqual('FAIL', status)
        self.assertIn('NO_HOOK', detail)
        self.assertEqual('FAIL', self.one(lambda a: 1 / 0, name='gate_skill_made_up')[0])
        for statuses, code in ((('PASS', 'GAP'), 2), (('GAP', 'FAIL'), 1), (('PASS', 'WAIT'), 0)):
            with patch.object(doctor, 'conformance', return_value=[(status, 'GATE-SKILL', 'codex', 'x') for status in statuses]), patch.object(doctor, 'play_all', return_value=[]), \
                    patch.object(doctor, 'compare_events', return_value=[]), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(code, doctor.main(['--quick']), statuses)

    @patch.object(doctor, 'NO_HOOK', ('START-NAMED', 'GATE-SKILL', 'GATE-NAMED'))
    def test_only_the_known_codes_excuse_the_coverage_test(self):
        def run(names):
            text = "AssertionError: Items in the first set but not the second:\n" + '\n'.join(repr(name) for name in names) + '\nRan 1 test'
            done = type('Done', (), {'returncode': 1, 'stderr': text, 'stdout': ''})()
            with patch.object(doctor.subprocess, 'run', return_value=done):
                return doctor.coverage('test_codex_hooks.py')[0]

        known = [code.lower().replace('-', '_') for code in doctor.NO_HOOK]
        self.assertEqual('GAP', run(known))
        self.assertEqual('FAIL', run([*known, 'gate_ste']))
        self.assertEqual('FAIL', run(known[:2]))
        with patch.object(doctor, 'NO_HOOK', ()):
            self.assertEqual('FAIL', run([]))

    def test_a_break_that_no_case_finds_is_a_failure(self):
        name, texts = 'gate_ste_added_text', ('rule_hooks.py', 'import json\n', 'import json \n')
        with patch.object(doctor, 'BREAKS', [((name,), *texts, ('claude',)), ((name,), 'rule_hooks.py', 'text that is not there', '', ('claude',)),
                                             ((name,), 'rule_hooks.py', "return (path.suffix.lower() == '.md' and not", 'return (no_such_name and not', ('claude',))]):
            lost, old, stopped = doctor.prove(self.root / 'prove')
        self.assertEqual(('FAIL', 'FAIL', 'FAIL'), (lost[0], old[0], stopped[0]))
        self.assertIn('stops the hook with NameError', stopped[3])
        self.assertIn('does not find this break', lost[3])
        self.assertIn('does not fit', old[3])
        self.assertEqual([], [*(self.root / 'prove').iterdir()])

    def test_a_break_that_ends_the_hook_is_a_failure(self):
        for start in ('os._exit(3)', 'raise SystemExit(1)'):
            row = ('gate_ste_added_text',), 'rule_hooks.py', 'def answer(agent, handle, event=None, version=None):\n', f'def answer(agent, handle, event=None, version=None):\n    {start}\n', ('claude',)
            for fast in (False, True):
                with self.mode(fast), patch.object(doctor, 'BREAKS', [row]):
                    found = doctor.prove(self.root / 'prove')
                self.assertEqual(['FAIL'], [status for status, *_ in found], (start, fast))
                self.assertIn('stops the hook', found[0][3])

    def test_a_skipped_test_is_shown(self):
        text = 'import unittest\nclass T(unittest.TestCase):\n    @unittest.skip("no")\n    def test_a(self): pass\n    def test_b(self): pass\nunittest.main()\n'
        (self.root / 'sample.py').write_text(text, encoding='utf-8')
        with patch.object(doctor, 'HERE', self.root):
            self.assertEqual('1 skipped', doctor.run_program('sample.py'))
            self.assertEqual('1 skipped', doctor.run_tests('sample.py', ['T.test_a', 'T.test_b']))
            self.assertIsNone(doctor.run_tests('sample.py', ['T.test_b']))

    def test_a_break_in_the_shared_code_plays_for_one_agent(self):
        shared, own, moved = 'gate_ste_added_text', 'gate_ste_added_text', 'gate_icm_moved_file'
        self.assertNotIn('claude', doctor.CASES[moved][2])
        for file, name, given, wanted in ((doctor.RULES, shared, (), ['claude']), (doctor.CORE, shared, (), ['claude']), (doctor.CODEX, own, (), ['claude', 'codex', 'agy']), (doctor.AGY, own, (), ['claude', 'codex', 'agy']),
                                          (doctor.RULES, moved, (), ['codex']), (doctor.RULES, shared, (('codex', 'agy'),), ['codex', 'agy']), (doctor.RULES, moved, (('codex', 'agy'),), ['codex'])):
            self.assertEqual(wanted, sorted(doctor.players(((name,), file, '', '', *given), name), key=doctor.ALL.index), (file, name, given))
        for found in doctor.BREAKS:
            for name in found[0]:
                self.assertTrue(doctor.players(found, name), (name, found[2]))

    def test_a_break_that_stops_the_installation_is_a_failure(self):
        broken = ('gate_ste_added_text', 'gate_icm_this_repo'), 'claude_hooks.py', "if __name__ == '__main__':", "if __name__ == '__main__':\n    sys.exit('no')", ('claude',)
        with patch.object(doctor, 'BREAKS', [broken]):
            rows = doctor.prove(self.root / 'prove')
        self.assertEqual([('FAIL', 'GATE-STE')], [row[:2] for row in rows])
        self.assertIn('stops the installation', rows[0][3])
        self.assertEqual([], [*(self.root / 'prove').iterdir()])

    def test_the_folders_of_the_cases_go_away(self):
        for name in ('claude-full/home/work/one/.git/x', 'claude-full/home/.claude/settings.json', 'gate_icm_worktree-agy/repo/a.md'):
            file = self.root / name
            file.parent.mkdir(parents=True)
            file.write_text('x', encoding='utf-8')
            file.chmod(0o400)
        doctor.clear(self.root)
        self.assertEqual([], [*self.root.iterdir()])

    def test_simulated_fields_are_compared_with_real_ones(self):
        real = {('tool', 'Write'): {'file_path', 'content', 'secret-looking'}}
        seen = lambda sent: doctor.differences('claude', sent, real)
        self.assertEqual(('PASS', []), seen({('tool', 'Write'): {'file_path', 'content'}})[::2])
        status, detail, _ = seen({('tool', 'Write'): {'path', 'content'}})
        self.assertEqual('FAIL', status)
        self.assertIn('path', detail)
        self.assertNotIn('secret-looking', detail)
        self.assertEqual(('PASS', ['tool Skill']), seen({('tool', 'Skill'): {'skill'}, ('tool', 'Write'): {'content'}})[::2])
        self.assertEqual('SKIP', doctor.differences('claude', {('tool', 'Write'): {'content'}}, {})[0])

    def test_codes_that_no_real_session_showed(self):
        rows = [{'agent': 'claude', 'event': 'PreToolUse', 'decision': 'refused', 'missing': ['asd-ste100']}, {'agent': 'agy', 'event': 'Stop', 'decision': 'reminded', 'files': [], 'left': ['tests']}]
        self.assertNotIn('GATE-STE', doctor.unseen(rows, 'claude'))
        self.assertIn('GATE-ICM', doctor.unseen(rows, 'claude'))
        self.assertNotIn('STOP-TEST', doctor.unseen(rows, 'agy'))
        self.assertIn('GATE-STE', doctor.unseen(rows, 'agy'))

    def test_the_older_hook_set_does_not_count_as_seen(self):
        old = [{'agent': 'claude', 'event': 'PreToolUse', 'decision': 'refused', 'rule': 'steps', 'missing': ['ponytail']}, {'agent': 'claude', 'event': 'Stop', 'decision': 'reminded', 'left': ['tests']}]
        self.assertEqual([*doctor.KINDS], doctor.unseen(old, 'claude'))
        first = {'agent': 'claude', 'event': 'PreToolUse', 'decision': 'refused', 'rule': 'named', 'missing': ['named', 'icm-architect']}
        self.assertEqual({'GATE-NAMED', 'GATE-ICM'}, {*doctor.KINDS} - {*doctor.unseen([first], 'claude')})
        self.assertNotIn('GUARD-UPSTREAM', doctor.unseen([{**first, 'rule': 'upstream', 'missing': []}], 'claude'))

    def test_projects_with_the_same_files_share_the_work_of_git(self):
        box, real, begun = doctor.Box('claude', self.root), doctor.subprocess.run, []
        box.live = {}
        with patch.dict(doctor.SAVED, clear=True), patch.object(doctor.subprocess, 'run', side_effect=lambda command, *more, **named: begun.append(command) or real(command, *more, **named)):
            one, two = (doctor.Claude(box, name, doctor.FILES) for name in ('one', 'two'))
            self.assertEqual(3, len(begun))
            other = doctor.Claude(box, 'other', {**doctor.FILES, 'a.py': 'x = 2\n'})
            self.assertEqual(6, len(begun))
        git = lambda a, *args: real(['git', *args], cwd=a.project, capture_output=True, text=True, check=True).stdout
        self.assertEqual(['', '', ''], [git(a, 'status', '--porcelain') for a in (one, two, other)])
        self.assertEqual(git(one, 'rev-parse', 'HEAD'), git(two, 'rev-parse', 'HEAD'))
        two.put('a.py', 'x = 3\n')
        two.git()
        self.assertEqual(['1', '2'], [git(a, 'rev-list', '--count', 'HEAD').strip() for a in (one, two)])
        self.assertEqual(('x = 1\n', 'x = 3\n', 'x = 2\n'), tuple(git(a, 'show', 'HEAD:a.py') for a in (one, two, other)))
        self.assertEqual('', git(one, 'status', '--porcelain') + git(one, 'fsck'))

    def mode(self, fast):
        kept = {key: value for key, value in doctor.os.environ.items() if key != doctor.FAST}
        return patch.dict('os.environ', {**kept, **({doctor.FAST: '1'} if fast else {})}, clear=True)

    def shown(self, args):
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            return doctor.main(args), text.getvalue()

    def test_only_the_checks_of_the_named_rules_run(self):
        played, tested = [], []

        def play(name, agent, homes, tell=None):
            played.append((homes.source == doctor.HERE, name, agent))
            return 'PASS' if homes.source == doctor.HERE else 'FAIL', doctor.code_of(name), agent, ''

        for given, codes, parts, others in ((['STOP-ICM'], {'STOP-ICM'}, ('stop_icm',), 'stop_icm_load'), (['gate-ste', 'STOP-ICM-LOAD'], {'GATE-STE', 'STOP-ICM-LOAD'}, ('gate_ste', 'stop_icm_load'), 'none')):
            played.clear()
            tested.clear()
            with patch.object(doctor, 'play', side_effect=play), patch.object(doctor, 'run_tests', side_effect=lambda script, names, measured=False: tested.extend((script, name.split('.')[1]) for name in names)):
                code, text = self.shown(['--only', *given])
            self.assertEqual(0, code, text)
            self.assertIn('Run the doctor without an option before a commit', text)
            fits = lambda name: doctor.code_of(name) in codes
            self.assertEqual(sorted((True, name, agent) for name, row in doctor.CASES.items() if fits(name) for agent in row[2]), sorted(row for row in played if row[0]))
            self.assertEqual(sorted((False, name, agent) for found in doctor.BREAKS for name in found[0] if fits(name) for agent in doctor.players(found, name)),
                             sorted(row for row in played if not row[0]))
            self.assertEqual({name for name in dir(base.ClaudeTests) if any(part in name.replace(others, '') for part in parts)}, {name for script, name in tested if script == 'test_claude_hooks.py'})
            self.assertEqual({'test_claude_hooks.py', 'test_codex_hooks.py', 'test_agy_hooks.py'}, {script for script, _ in tested})
            self.assertEqual(len(tested), len({*tested}))

    def test_a_rule_that_only_the_first_checks_cover(self):
        rows = [('PASS', 'SAFE-INPUT', 'claude', ''), ('FAIL', 'LIVE-MATCH', 'claude', 'older')]
        with patch.object(doctor, 'conformance', return_value=rows), patch.object(doctor, 'run_tests', return_value=''):
            self.assertEqual(0, self.shown(['--only', 'SAFE-INPUT'])[0])
            code, text = self.shown(['--only', 'LIVE-MATCH'])
        self.assertEqual(1, code)
        self.assertIn('FAIL LIVE-MATCH [claude]: older', text)

    def test_a_failed_installation_is_not_hidden(self):
        rows = [('FAIL', 'INSTALL', 'claude', 'install failed'), ('PASS', 'LIVE-MATCH', 'codex', ''), ('FAIL', 'SAFE-SPEED', 'codex', 'slow')]
        with patch.object(doctor, 'conformance', return_value=rows), patch.object(doctor, 'run_tests', return_value=''):
            code, text = self.shown(['--only', 'LIVE-MATCH'])
        self.assertEqual(1, code)
        self.assertIn('FAIL INSTALL [claude]: install failed', text)
        self.assertNotIn('SAFE-SPEED', text)

    def test_a_test_runs_for_each_rule_in_its_name(self):
        for name, rules in (('stop_ste_and_stop_icm_name_a_finding_once', ['STOP-STE', 'STOP-ICM']), ('stop_icm_load_silent', ['STOP-ICM-LOAD']), ('safe_output_and_safe_speed', ['SAFE-OUTPUT', 'SAFE-SPEED']),
                            ('start_named_and_gate_named_table_item', ['START-NAMED', 'GATE-NAMED']), ('names_in_a_request', [])):
            self.assertEqual({*rules}, {rule for rule in doctor.codes() if doctor.belongs(name, {rule})}, name)
            self.assertTrue(name == 'names_in_a_request' or hasattr(base.ClaudeTests, f'test_{name}'), name)

    def test_a_wrong_name_shows_the_names_of_the_rules(self):
        for args in (['--only'], ['--only', 'GATE-NOPE'], ['--only', 'GATE-STE', 'x']):
            self.assertRaisesRegex(SystemExit, 'GATE-STE, .*STOP-ICM-LOAD', doctor.main, args)

    def test_the_run_without_an_option_does_every_check(self):
        seen = {}

        def cases(*_):
            seen['cases'] = doctor.FAST in doctor.os.environ
            return []

        def tests(script, names, measured=False):
            seen[script] = doctor.FAST in doctor.os.environ
            assert script != 'test_agy_hooks.py', 'one test failed'

        def program(name):
            seen[name] = True
            assert name != 'test_icm_structure.py', 'one program failed'

        with self.mode(True), patch.object(doctor, 'conformance', return_value=[]), patch.object(doctor, 'play_all', side_effect=cases), patch.object(doctor, 'compare_events', return_value=[]), \
                patch.object(doctor, 'run_tests', side_effect=tests), patch.object(doctor, 'coverage', return_value=('PASS', 'TESTS', 'x', '')), patch.object(doctor, 'run_program', side_effect=program), \
                patch.object(doctor, 'breaks', return_value=[lambda: [('FAIL', 'GATE-STE', 'claude', 'one break is not found')]]):
            code, text = self.shown([])
            self.assertFalse(doctor.FAST in doctor.os.environ)
        self.assertEqual(1, code)
        self.assertEqual({'cases': False, **dict.fromkeys(('test_rule_hooks.py', 'test_hook_doctor.py', 'test_claude_hooks.py', 'test_codex_hooks.py', 'test_agy_hooks.py', 'test_dsh_hooks.py', 'test_agent_doctor.py', 'test_icm_structure.py', 'hook_stress.py', 'check-icm.ps1'), True)}, seen)
        for words in ('one test failed', 'one program failed', 'one break is not found'):
            self.assertIn(words, text)

    def test_a_defect_in_a_list_or_a_document_stops_the_run_first(self):
        broken = (('gate_ste_added_text',), 'rule_hooks.py', 'text that is not there', '', ('claude',))
        good = doctor.BREAKS[0]
        long = AssertionError('the long checks started')
        for texts, names, program in ((('does not fit',), [good, broken], None), (('The hook MUST say please.',), [good], None), (('one broken link',), [good], AssertionError('one broken link')),
                                      (('does not fit', 'The hook MUST say please.', 'one broken link'), [good, broken], AssertionError('one broken link'))):
            lost = [('GATE-STE', 'The hook MUST say please.')] if 'The hook MUST say please.' in texts else []
            with self.mode(False), patch.object(doctor, 'conformance', side_effect=long), patch.object(doctor, 'suites', side_effect=long), patch.object(doctor, 'play_all', side_effect=long), \
                    patch.object(doctor, 'BREAKS', names), patch.object(doctor, 'uncovered', return_value=lost), patch.object(doctor, 'run_program', side_effect=program, return_value=None):
                code, text = self.shown([])
            self.assertEqual(1, code)
            self.assertIn(f'{len(texts)} failed', text)
            self.assertIn('did not start', text)
            for words in texts:
                self.assertIn(words, text)

    def test_a_program_that_fails_is_a_failure(self):
        for name, text, fits in (('good.py', 'import sys\nprint("Ran 2 tests in 1s", file=sys.stderr)\n', True), ('good.ps1', "Write-Output 'fine'\n", True), ('bad.py', 'raise SystemExit("two links")\n', False),
                                 ('empty.py', 'import sys\nprint("two links Ran 0 tests in 1s")\n', False), ('bad.ps1', "Write-Output 'two links'; exit 1\n", False)):
            (self.root / name).write_text(text, encoding='utf-8')
            with patch.object(doctor, 'HERE', self.root):
                if fits:
                    self.assertIsNone(doctor.run_program(name))
                else:
                    self.assertRaisesRegex(AssertionError, 'two links', doctor.run_program, name)

    def test_the_proof_run_uses_open_programs(self):
        with self.mode(False), patch.object(doctor, 'prove', side_effect=lambda folder: [('PASS' if doctor.FAST in doctor.os.environ else 'FAIL', 'x', 'x', 'x')]):
            self.assertEqual(0, self.shown(['--prove'])[0])

    def test_fast_mode_gives_the_answers_of_a_real_start(self):
        for agent in doctor.ALL:
            box, found = doctor.Box(agent, self.root / agent), []
            box.live = box.setup('install')
            for name, fast in (('real', False), ('fast', True), ('again', True)):
                with self.mode(fast), patch.object(doctor, 'warm', wraps=doctor.warm) as warm:
                    a = doctor.AGENTS[agent](box, name, doctor.FILES)
                    refused = a.ask_write('b.py', 'x = 1\n')
                    a.shell('a.py', 'x = 2\n')
                    found.append((refused, a.end('Xong.'), [line.partition(' ')[0] for line in a.trace]))
                    self.assertEqual(warm.call_count, a.fired if fast else 0)
            self.assertEqual([], box.problems)
            self.assertTrue(found[0][0] and found[0][1], agent)
            self.assertEqual([found[0]] * 2, found[1:], agent)

    def test_fast_mode_keeps_the_events_apart(self):
        script = self.root / 'my hook.py'
        script.write_text('import os, sys, time\nfrom pathlib import Path\nprint(os.environ.get("MARK"), Path.cwd().name, sys.argv[1:], hasattr(os, "left"), "rule_hooks" in sys.modules, sys.stdin.read())\n'
                          'sys.modules["rule_hooks"] = os.left = 1\ndel os.left\nask = os.environ.get("MARK")\nif ask == "stop":\n    sys.exit("no")\nif ask == "crash":\n    1 / 0\nif ask == "code":\n    sys.exit(3)\nif ask in ("end 0", "end 3"):\n    os._exit(int(ask[-1]))\n'
                          'if ask == "wait":\n    time.sleep(60)\n', encoding='utf-8')
        item = {'command': f'"{Path(sys.executable).as_posix()}" -I -X utf8 "{script.as_posix()}" run', 'timeout': 5}
        usual = {key: value for key, value in doctor.os.environ.items() if key != 'MARK'}
        for name in ('a', 'b'):
            (self.root / name).mkdir()
        for mark, folder in (('x', 'a'), (None, 'b'), ('stop', 'a'), ('crash', 'b'), ('code', 'a'), ('end 0', 'b'), ('end 3', 'a'), ('é', 'b')):
            given = item, 'giỏ'.encode(), {**usual, **({'MARK': mark} if mark else {})}, self.root / folder
            with self.mode(False):
                real = doctor.execute(*given)
            with self.mode(True):
                fast = doctor.execute(*given)
            self.assertEqual((real.returncode, real.stdout), (fast.returncode, fast.stdout), mark)
            self.assertEqual(real.stderr.splitlines()[-1:], fast.stderr.splitlines()[-1:], mark)
        with self.mode(True):
            with self.assertRaises(doctor.subprocess.TimeoutExpired):
                doctor.execute({**item, 'timeout': 0.5}, b'', {**usual, 'MARK': 'wait'}, self.root)
            self.assertEqual(0, doctor.execute(item, b'', usual, self.root).returncode)

    def test_fast_mode_starts_real_programs_for_the_tests_that_measure(self):
        seen = []
        with self.mode(True), patch.object(doctor, 'tests_in', return_value=(['timed'], ['x'] * 8)), patch.object(doctor, 'coverage'), \
                patch.object(doctor.subprocess, 'run', side_effect=lambda command, **named: seen.append((command[-1], doctor.FAST in named['env'])) or doctor.subprocess.CompletedProcess(command, 0, '', f'Ran {len(command) - 6} tests in 1s')):
            rows = doctor.suites()
        self.assertEqual({'PASS'}, {row[0] for row in rows if row})
        self.assertEqual({('timed', False), ('x', True)}, {*seen})


if __name__ == '__main__':
    unittest.main()
