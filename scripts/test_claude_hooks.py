import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hook_doctor as doctor

LINK = 'https://example.com/docs/cart'
CLOSING = f'Xong.\n\n**Nguồn:** {LINK}\n**Edge case:** giỏ rỗng, có test.'
SKILL = '---\nname: x\ndescription: hidden\n---\n\nBody of {}\n'


class Steps:
    def begin(self):
        super().begin()
        self.put('a.py', 'x = 1\n')
        self.git()

    def change(self, name='a.py', text='x = 2\n'):
        time.sleep(0.03)
        self.put(name, text)
        time.sleep(0.03)

    def test(self, output=doctor.PASSED, ok=True):
        time.sleep(0.03)
        self.finish(*self.shelling(doctor.TEST), output, ok)
        time.sleep(0.03)

    def lookup(self, ok=True):
        self.fetch(LINK, ok)


class Player(Steps, doctor.Claude):
    def agent(self, kind):
        return self.fire('SubagentStart', kind, self.data('SubagentStart', agent_id='a1', agent_type=kind))


class ClaudeTests(unittest.TestCase):
    agent, kind, copied, hooks = 'claude', Player, ('claude_hooks.py', 'rule_hooks.py'), 5
    here = (('Read', {'file_path': 'C:/py/Lib/site-packages/requests/api.py'}), ('Bash', {'command': 'sed -n 1,40p node_modules/zod/index.js'}),
            ('Grep', {'path': str(doctor.REPO / 'tools/graphify'), 'pattern': 'x'}), ('Bash', {'command': 'gh repo clone a/b'}),
            ('Read', {'file_path': 'C:/Users/x/miniconda3/Lib/_pydecimal.py'}))

    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name).resolve()
        cls.box = cls.make('box')

    @classmethod
    def make(cls, name, source=doctor.HERE):
        box = doctor.Box(cls.agent, cls.root / name, source)
        for skill in doctor.SKILLS[:2]:
            (box.config.parent / 'skills' / skill / 'SKILL.md').write_text(SKILL.format(skill), encoding='utf-8')
        box.live = box.setup('install')
        return box

    def player(self, box=None):
        player = self.kind(box or self.box, self.id().split('.')[-1])
        self.addCleanup(lambda: self.assertEqual([], player.box.problems))
        return player

    def own_repo(self):
        source = self.root / self.id().split('.')[-1] / 'repo/scripts'
        source.mkdir(parents=True)
        for name in self.copied:
            shutil.copy(doctor.HERE / name, source)
        (source / 'check-icm.ps1').write_text("Write-Output 'a.md: missing.md'\nexit 1\n", encoding='utf-8')
        (source.parent / 'skills/vendor').mkdir(parents=True)
        (source.parent / 'skills/vendor/tool.py').write_text('x = 1\n', encoding='utf-8')
        a = self.player(self.make(f'{source.parent.parent.name}/box', source))
        a.project = source.parent
        a.git()
        a.stop()
        a.request()
        return a

    def test_start_skill(self):
        a = self.player()
        for source, given in (('startup', True), ('clear', True), ('compact', True), ('resume', False), ('fork', False)):
            text = a.start(source)
            for skill in doctor.SKILLS[:2]:
                self.assertEqual(given, f'Body of {skill}' in text, source)
            self.assertNotIn('description: hidden', text)
            self.assertIn('Nguồn cũ', text)
        self.assertIn('Body of ponytail', a.agent('general-purpose'))
        self.assertIsNone(a.agent('Explore'))

    def test_start_skill_that_does_not_fit_is_named(self):
        box = self.make('long')
        a = self.player(box)
        a.skill('ponytail').write_text(SKILL.format('ponytail') + 'y' * 9000, encoding='utf-8')
        text = a.start('startup')
        self.assertLess(len(text), 10_000)
        self.assertNotIn('Body of', text)
        self.assertIn('ponytail', text)
        a.skill('ponytail').unlink()
        text = a.start('startup')
        self.assertIn('Body of karpathy-guidelines', text)
        self.assertRegex(text, 'Not installed.*ponytail')
        a.skill('karpathy-guidelines').unlink()
        self.assertRegex(a.start('startup'), 'Not installed.*karpathy-guidelines, ponytail')

    def test_start_notes(self):
        a = self.player()
        words = ('PROGRESS.md', 'DESIGN.md', '001-x', 'graphify query')
        text = a.start('startup')
        for word in words:
            self.assertNotIn(word, text)
        for name, content in (('PROGRESS.md', 'x'), ('DESIGN.md', 'x'), ('.specify/x', ''), ('specs/001-x/tasks.md', '- [ ] T1\n'), ('graphify-out/graph.json', '{}')):
            a.put(name, content)
        text = a.start('resume')
        for word in words:
            self.assertIn(word, text)

    def test_gate_research(self):
        a = self.player()
        edits = [a.writing('b.py', 'x = 1\n'), *(call for call in a.others() if call[0] != 'PowerShell')]
        for edit in edits:
            self.assertIn('Nguồn cũ', a.ask(*edit), edit[0])
        self.assertIsNotNone(a.ask(*edits[0]), 'the same call must stay refused')
        a.lookup(ok=False)
        a.read(a.project / 'a.py')
        a.read(doctor.REPO / 'tools/ponytail/skills/ponytail/SKILL.md')
        self.assertIsNotNone(a.ask(*edits[0]))
        self.assertIsNone(a.ask_write('notes.md', 'x'))
        self.assertIsNone(a.ask_write(a.box.temp / 'b.py', 'x = 1\n'))
        a.lookup()
        self.assertIsNone(a.ask(*edits[0]))

    def test_gate_research_counts_code_that_is_already_here(self):
        for number, call in enumerate(self.here):
            a = self.kind(self.box, f'here{number}')
            self.assertIsNotNone(a.ask_write('b.py', 'x = 1\n'))
            a.finish(*call, 'x', True)
            self.assertIsNone(a.ask_write('b.py', 'x = 1\n'), call)
        for name, printed, passes in (('library', 'C:\\Python312\\Lib\\_pydecimal.py\n12: x', True), ('own', 'C:\\work\\shop\\a.py\n12: x', False)):
            a = self.kind(self.box, f'variable-{name}')
            a.finish(*a.shelling('f=$(python -c "import m; print(m.__file__)"); echo "$f"; grep -n x "$f"'), printed, True)
            self.assertEqual(passes, a.ask_write('b.py', 'x = 1\n') is None, name)

    def test_gate_research_for_the_next_request(self):
        a = self.player()
        a.lookup()
        self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))
        a.request('a word while the turn is open')
        self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))
        a.stop()
        a.request('<task-notification>done</task-notification>')
        self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))
        a.stop()
        a.request('làm luôn')
        self.assertIsNotNone(a.ask_write('b.py', 'x = 1\n'))
        for claim in ('Nguồn cũ: đã tra rồi', 'Nguồn cũ: https://example.com/never/seen'):
            a.say(claim)
            self.assertIsNotNone(a.ask_write('b.py', 'x = 1\n'), claim)
        a.say(f'Làm tiếp.\n**Nguồn cũ:** [cart]({LINK}).')
        self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))

    def test_gate_research_by_a_subagent(self):
        a = self.player()
        main, a.log = a.log, a.log.with_suffix('') / 'subagents/agent-a1.jsonl'
        a.log.parent.mkdir(parents=True)
        a.lookup()
        a.log = main
        self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))

    def test_gate_research_without_a_transcript(self):
        a = self.player()
        a.log.unlink()
        self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))

    def test_stop_source(self):
        a = self.player()
        a.change()
        a.test()
        said = a.stop(said=CLOSING)
        self.assertIn('Nguồn cũ', said)
        self.assertNotIn('test', said.split('\n')[1])
        for missing, closing in (('Edge case', f'Nguồn: {LINK}'), ('Nguồn', 'Edge case: giỏ rỗng')):
            a.stop(again=True)
            a.request()
            a.lookup()
            a.change(text=f'x = {len(missing)}\n')
            a.test()
            self.assertIn(missing, a.stop(said=closing))
        a.stop(again=True)
        a.request()
        a.lookup()
        a.change(text='x = 100\n')
        a.test()
        self.assertIsNone(a.stop(said=CLOSING))

    def test_guard_upstream(self):
        rules = json.loads((doctor.REPO / '.claude/settings.json').read_text(encoding='utf-8'))['permissions']['deny']
        for shelf in ('skills', 'design', 'mcp-servers', 'tools'):
            self.assertIn(f'Edit(/{shelf}/*/**)', rules)
        a = self.own_repo()
        a.change('skills/vendor/tool.py')
        self.assertIn('skills/vendor/tool.py', a.stop(said=CLOSING))

    def test_stop_test(self):
        a = self.player()
        a.lookup()
        a.change()
        self.assertIn('no test run', a.stop(said=CLOSING))
        for number, steps in enumerate(('test edit', 'edit fail', 'edit test fail')):
            a.stop(again=True)
            a.request()
            a.lookup()
            for step in steps.split():
                {'test': a.test, 'fail': lambda: a.test(doctor.FAILED, False), 'edit': lambda: a.change(text=f'y = {number}\n')}[step]()
            self.assertIn('no test run', a.stop(said=CLOSING), number)
        a.stop(again=True)
        a.request()
        a.lookup()
        a.change(text='z = 1\n')
        a.test()
        self.assertIsNone(a.stop(said=CLOSING))

    def test_stop_test_waits_for_a_background_run(self):
        a = self.player()
        a.lookup()
        a.change()
        self.assertIsNone(a.stop(said=CLOSING, background_tasks=[{'id': 'b1', 'command': doctor.TEST}]))
        self.assertIn('no test run', a.stop(said=CLOSING, background_tasks=[{'id': 'b2', 'command': 'npm run dev'}]))

    def test_stop_comment(self):
        a = self.player()
        a.put('old.py', '# kept\nx = 1\n')
        a.stop(again=True)
        a.request()
        a.lookup()
        a.change('old.py', '# kept\nx = 2\n')
        a.change('new.py', 'def f():\n    """Added."""\n    return 1  # why\n')
        a.test()
        said = a.stop(said=CLOSING)
        self.assertIn('2 new comments', said)
        self.assertNotIn('kept', said)

    def test_stop_icm(self):
        a = self.own_repo()
        a.change('notes.md', 'x')
        said = a.stop()
        self.assertIn('a.md: missing.md', said)
        self.assertNotIn('no test run', said)
        b = self.player()
        b.change('notes.md', 'x')
        self.assertIsNone(b.stop())

    def test_stop_once(self):
        a = self.player()
        a.change(text='x = 2  # why\n')
        said = a.stop()
        for word in ('no test run', 'new comments', 'Nguồn'):
            self.assertIn(word, said)
        self.assertIsNone(a.stop())
        self.assertIsNone(a.stop(again=True))
        a.request()
        self.assertIsNone(a.stop())

    def test_stop_once_for_each_request(self):
        a = self.player()
        a.change()
        self.assertIsNotNone(a.stop())
        a.request('the user interrupted after the reminder')
        a.change(text='x = 3\n')
        self.assertIsNotNone(a.stop())

    def test_stop_once_with_another_stop_hook(self):
        a = self.player()
        a.change()
        self.assertIsNone(a.stop(again=True))

    def test_stop_silent(self):
        a = self.player()
        self.assertIsNone(a.stop())
        a.change(text='x = 5\n')
        a.request('the user edited a.py between two requests')
        self.assertIsNone(a.stop())
        a.request('an interrupted turn does not hide a change')
        a.change('b.py', 'x = 1\n')
        a.request('go on')
        self.assertIn('b.py', a.stop())

    def test_safe_input(self):
        a = self.player()
        doctor.safe_input(a)
        self.assertEqual(self.hooks, len(doctor.registered(self.box.live, self.agent)))

    def test_safe_install(self):
        doctor.safe_install('claude', self.root / 'install')

    def test_safe_install_replaces_the_older_set(self):
        box = doctor.Box('claude', self.root / 'replace')
        old = {'type': 'command', 'command': 'python', 'args': ['-c', 'found and __import__("rule_hooks").main(mode)', 'x', 'pre'], 'timeout': 20}
        box.config.write_text(json.dumps({'hooks': {'PreToolUse': [{'matcher': 'Bash', 'hooks': [old, doctor.KEEP]}]}}), encoding='utf-8')
        text = json.dumps(box.setup('install'))
        self.assertNotIn('rule_hooks', text)
        self.assertIn('echo keep', text)
        box.setup('check')
        box.config.write_text(box.config.read_text(encoding='utf-8').replace('"timeout": 60', '"timeout": 6'), encoding='utf-8')
        self.assertRaises(AssertionError, box.setup, 'check')
        box.config.write_text(json.dumps({**box.setup('install'), 'disableAllHooks': True}), encoding='utf-8')
        self.assertRaisesRegex(AssertionError, 'disableAllHooks', box.setup, 'check')

    def test_safe_log(self):
        a = self.player()
        a.start('startup')
        a.request('a prompt with secretword')
        a.ask_write('b.py', 'x = 1  # secretword\n')
        a.change(text='x = 1  # secretword\n')
        self.assertIn('secretword', a.stop())
        files = list((a.box.home / '.local/state/mcsock-agent/log').glob(f'*{a.sid[:8]}*'))
        text = '\n'.join(file.read_text(encoding='utf-8') for file in files)
        rows = [json.loads(line) for line in text.splitlines()]
        begun, ended = ({row['id'] for row in rows if ('end' in row) == end} for end in (False, True))
        self.assertEqual((a.fired, begun), (len(begun), ended))
        self.assertNotIn('secretword', text)
        self.assertEqual({'refused', 'reminded'}, {row['decision'] for row in rows if 'end' in row} - {'passed', 'context'})

    def audit(self, a):
        done = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(doctor.HERE / 'hook_audit.py'), '1', a.project.name],
                              env=a.box.env, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual('', done.stderr)
        return done.stdout

    def test_audit_says_what_came_of_each_rule(self):
        a = self.player()
        self.assertIsNotNone(a.ask_write('b.py', 'x = 1\n'))
        a.change()
        a.stop(said=CLOSING)
        a.test()
        a.stop(again=True, said=CLOSING)
        a.request()
        a.lookup()
        self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))
        a.stop(said=CLOSING)
        a.request()
        a.say(f'Nguồn cũ: {LINK}')
        self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))
        a.agent('Explore')
        text = self.audit(a)
        self.assertRegex(text, r'tests: reminded 1, still open after it 0')
        self.assertRegex(text, r'research: reminded 1, still open after it 1')
        self.assertRegex(text, r'edits refused 1, let through by a lookup 1, by `Nguồn cũ` 1')
        self.assertRegex(text, r'OPEN \(1\)[^\n]*\n[^\n]*\n[^\n]*research')
        self.assertNotRegex(text, 'NOBASE|NOHOOK|LATE|CUT|CRASH')

    def test_audit_names_a_turn_without_a_snapshot(self):
        a = self.player()
        a.sid = uuid.uuid4().hex
        a.lookup()
        a.write('a.py', 'x = 2\n')
        self.assertIsNone(a.stop())
        self.assertIn('NOBASE (1)', self.audit(a))

    def test_safe_output_and_speed(self):
        a = self.player()
        begun = time.perf_counter()
        a.ask_write('b.py', 'x = 1\n')
        self.assertLess(time.perf_counter() - begun, 3)

    def test_every_code_has_a_test(self):
        written = {code.lower().replace('-', '_') for code in doctor.codes()}
        names = [name.removeprefix('test_') for name in dir(self) if name.startswith('test_')]
        covered = {code for code in written if any(name.startswith(code) for name in names)} | {'safe_speed', 'live_match', 'live_trust'}
        self.assertEqual(written, covered)
        self.assertEqual(17, len(written))
        for name in names if self.agent == 'claude' else ():
            if re.match(r'(?:start|gate|guard|stop|safe|live)_', name):
                self.assertTrue(any(name.startswith(code) for code in written), name)


if __name__ == '__main__':
    unittest.main()
