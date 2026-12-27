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

    def test_every_agent_plays_every_rule(self):
        rules = {name for name in dir(base.ClaudeTests) if name.startswith('test_')}
        for script, missing in (('test_codex_hooks', {'test_stop_test_waits_for_a_background_run', 'test_safe_install_replaces_the_older_set', 'test_gate_ste_after_the_command_of_the_owner',
                                                      'test_gate_icm_after_the_command_of_the_owner'}),
                                ('test_agy_hooks', {'test_stop_test_waits_for_a_background_run', 'test_safe_install_replaces_the_older_set', 'test_gate_ste_after_the_command_of_the_owner',
                                                      'test_gate_icm_after_the_command_of_the_owner'})):
            played = {name.split('.')[1] for part in doctor.tests_in(f'{script}.py') for name in part}
            self.assertEqual(missing, rules - played)

    def test_a_broken_hook_fails_its_test(self):
        with patch.object(doctor, 'run_tests', side_effect=AssertionError('1 failed')), patch.object(doctor, 'tests_in', return_value=([], ['x'])):
            self.assertEqual({'FAIL'}, {row[0] for row in doctor.suites()})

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
            with patch.object(doctor, 'conformance', return_value=rows), contextlib.redirect_stdout(shown):
                self.assertEqual(code, doctor.main(True), statuses)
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


if __name__ == '__main__':
    unittest.main()
