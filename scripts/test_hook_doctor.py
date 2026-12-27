from concurrent.futures import ThreadPoolExecutor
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

ALL = ('codex', 'agy')
FAULTS = [
    ('rule_hooks.py', "CODE_SKILLS = ('karpathy-guidelines', 'ponytail')", "CODE_SKILLS = ('ponytail',)", 'gate_skill', ALL),
    ('rule_hooks.py', "SHELVES = ('skills', 'design', 'mcp-servers', 'tools')", "SHELVES = ('skills', 'design', 'tools')", 'gate_upstream', ALL),
    ('rule_hooks.py', "| {'py', 'ipynb',", "| {'md', 'py', 'ipynb',", 'pass_doc', ALL),
    ('rule_hooks.py', "if not last or told.exists() or base['told'] > 2:", 'if not last:', 'stop_loop', ALL),
    ('rule_hooks.py', 'for pattern, found in SECRETS:', 'for pattern, found in ():', 'safe_log', ALL),
    ('rule_hooks.py', 'data = json.loads(sys.stdin.buffer.read())', 'data = json.loads(sys.stdin.buffer.read() or sys.exit(2))', 'safe_input', ALL),
    ('rule_hooks.py', "        if 'error' not in FACTS:\n", '        if False:\n', 'safe_input', ALL),
    ('rule_hooks.py', "    return direct + scripted, named", "    return [path for path in direct + scripted if path.suffix != '.md'], named", 'gate_upstream', ALL),
    ('rule_hooks.py', "'scripts/agy_hooks.py', ", '', 'stop_doctor', ALL),
    ('rule_hooks.py', '    if found := added_comments(', '    if found := [] and added_comments(', 'stop_hidden', ALL),
    ('rule_hooks.py', '    if changed and (steps := lacking()):', '    if steps := []:', 'stop_hidden', ALL),
    ('rule_hooks.py', '    if unseen:\n', '    if len(unseen) == len(changed):\n', 'stop_check', ALL),
    ('rule_hooks.py', 'NAMED_CODE.findall(script_text(command))', 'NAMED_CODE.findall(command)', 'pass_run', ALL),
    ('rule_hooks.py', 'NAMED_CODE.findall(script_text(command))', '[]', 'pass_run', ALL),
    ('rule_hooks.py', '    return STRING.sub(', '    return text or STRING.sub(', 'gate_design', ALL),
    ('rule_hooks.py', '    return STRING.sub(', '    return text or STRING.sub(', 'stop_look', ALL),
    ('rule_hooks.py', '    if together:\n', '    if False:\n', 'proof_test', ALL),
    ('rule_hooks.py', '    mark_features(session, root, changed)\n', '', 'stop_tasks', ALL),
    ('codex_hooks.py', "r'^(Bash|apply_patch|mcp__", "r'^(Bash|mcp__", 'gate_skill', ('codex',)),
    ('codex_hooks.py', " if '/'.join(word.split('/')[-2:]) not in absent)", ')', 'proof_failed', ('codex',)),
    ('agy_hooks.py', "{'decision': 'deny', 'reason'", "{'decision': 'block', 'reason'", 'gate_skill', ('agy',)),
    ('agy_hooks.py', "('research', 'graphify', 'design', 'repo')", "('graphify', 'design', 'repo')", 'agy_delegate', ('agy',)),
]


class DoctorTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def install(self, number, agent, file='', old='', new=''):
        folder = self.root / f'{number}-{agent}'
        source = folder / 'repo/scripts'
        source.mkdir(parents=True)
        for shelf in ('skills', 'design', 'mcp-servers', 'tools'):
            (source.parent / shelf / 'vendor').mkdir(parents=True)
        for name in ('rule_hooks.py', 'codex_hooks.py', 'agy_hooks.py'):
            text = (doctor.HERE / name).read_text(encoding='utf-8')
            if name == file:
                self.assertEqual(1, text.count(old), f'{file} no longer holds the text to break: {old}')
                text = text.replace(old, new)
            (source / name).write_text(text, encoding='utf-8')
        box = doctor.Box(agent, folder, source)
        box.live = box.setup('install')
        return box

    def examine(self, box, case):
        return doctor.attempt(case, box.agent, lambda: getattr(doctor, case)(doctor.AGENTS[box.agent](box, case)))

    def test_broken_hooks_are_found(self):
        self.break_hooks(0)

    def test_more_broken_hooks_are_found(self):
        self.break_hooks(1)

    def test_even_more_broken_hooks_are_found(self):
        self.break_hooks(2)

    def break_hooks(self, share):
        jobs = [(number, agent, case, file, old, new) for number, (file, old, new, case, agents) in enumerate(FAULTS) if number % 3 == share for agent in agents]
        with ThreadPoolExecutor(4) as pool:
            healthy = {agent: pool.submit(self.install, 'healthy', agent) for agent in ALL}
            broken = [pool.submit(lambda job=job: self.examine(self.install(*job[:2], *job[3:]), job[2])) for job in jobs]
            fine = [pool.submit(lambda agent=agent, case=case: self.examine(healthy[agent].result(), case))
                    for agent, case in dict.fromkeys(job[1:3] for job in jobs)]
        for job, found in zip(jobs, broken):
            with self.subTest(case=job[2], agent=job[1], change=job[5]):
                self.assertEqual('FAIL', found.result()[0])
        for found in fine:
            with self.subTest(case=found.result()[1], agent=found.result()[2]):
                self.assertEqual('PASS', found.result()[0], found.result())

    def test_constitution_and_cases_stay_in_step(self):
        doctor.coverage()
        text = doctor.CONSTITUTION.read_text(encoding='utf-8')
        for changed in (text.replace('**GATE-SKILL**', 'GATE-SKILL'), '- **GATE-NEW**: x\n' + text, '**STOP-NEW-VIEW**' + text, '**STOP-2**' + text,
                        text.replace(doctor.CLAUDE_PART, '')):
            other = self.root / 'constitution.md'
            other.write_text(changed, encoding='utf-8')
            with patch.object(doctor, 'CONSTITUTION', other), self.assertRaises(AssertionError):
                doctor.coverage()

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
                    copy = next(box.config.parent.glob('mcsock-hooks/*/rule_hooks.py'))
                    copy.write_text('x', encoding='utf-8')
                    self.assertRaisesRegex(AssertionError, 'differs from the source', doctor.live_match, agent, box)
            with patch.object(doctor, 'home_of', return_value=self.root / 'absent'):
                self.assertIn('not on this computer', doctor.live_match(agent, box))

    def test_only_the_owner_can_finish_a_waiting_item(self):
        def fail(error):
            raise error

        late, broken = AssertionError('runs an older version'), RuntimeError('no answer')
        for case, agent, error, wanted in (('live_match', 'codex', late, 'WAIT'), ('live_trust', 'codex', late, 'WAIT'), ('live_match', 'codex', broken, 'FAIL'),
                                           ('live_match', 'claude', late, 'FAIL'), ('live_match', 'agy', late, 'FAIL'), ('gate_skill', 'codex', late, 'FAIL')):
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
        events = ('sessionStart', 'preToolUse', 'postToolUse', 'stop')
        hooks = [{'eventName': event, 'command': 'ours', 'enabled': True, 'trustStatus': 'trusted'} for event in events]
        self.assertEqual([], doctor.untrusted(hooks, {'ours'}))
        self.assertEqual(['stop'], doctor.untrusted([*hooks[:3], {**hooks[3], 'command': 'theirs'}], {'ours'}))
        self.assertEqual(['stop'], doctor.untrusted([*hooks[:3], {**hooks[3], 'enabled': False}], {'ours'}))
        self.assertEqual(['stop'], doctor.untrusted([*hooks[:3], {**hooks[3], 'trustStatus': 'modified'}], {'ours'}))


if __name__ == '__main__':
    unittest.main()
