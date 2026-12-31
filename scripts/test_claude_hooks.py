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
ICM, STE = 'icm-architect', 'asd-ste100'
SKILL = '---\nname: x\ndescription: hidden\n---\n\nBody of {}\n'


class Steps:
    ready = True
    subagent = doctor.Agent.inside

    def begin(self):
        super().begin()
        self.put('a.py', 'x = 1\n')
        self.git()
        if self.ready:
            self.prepares()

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

    def editing(self, name, old, new):
        return 'Edit', {'file_path': str(self.project / name), 'old_string': old, 'new_string': new}

    def load(self, skill=STE, ok=True):
        self.finish('Skill', {'skill': skill}, f'Launching skill: {skill}', ok)

    def skim(self, skill=STE):
        self.read(self.skill(skill))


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

    def player(self, box=None, ready=True):
        player = type('Ready', (self.kind,), {'ready': ready})(box or self.box, self.id().split('.')[-1])
        self.addCleanup(lambda: self.assertEqual([], player.box.problems))
        return player

    def armed(self, ready=True):
        box = self.make(self.id().split('.')[-1])
        doctor.arm(box)
        a = self.player(box, ready)
        a.lookup()
        return a

    def left(self, a, after=0):
        return [step for row in self.rows(a)[after:] for step in row.get('left') or []]

    def fresh(self, box=None):
        return self.player(box, False)

    def writer(self, a=None, skills=(STE,)):
        a = a or self.player(self.make(self.id().split('.')[-1]))
        for skill in skills:
            shutil.copytree(doctor.REPO / 'skills' / skill, a.skill(skill).parent)
        return a

    def how(self, a, skill):
        return f'`Skill` tool (skill: {skill})' if self.agent == 'claude' else a.skill(skill).as_posix()

    def settle(self, a):
        a.stop()
        a.stop(again=True)
        a.request()

    def rows(self, a):
        files = (a.box.home / '.local/state/mcsock-agent/log').glob(f'*{a.sid[:8]}*')
        return [json.loads(line) for file in files for line in file.read_text(encoding='utf-8').splitlines()]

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

    def worktrees(self):
        a = self.writer(self.own_repo(), (ICM, STE))
        for name in ('docs/a.md', 'skills/up/README.md', '.claude/skills/s/SKILL.md'):
            a.put(name, 'x\n')
        a.git()
        main = a.project
        places = main / '.claude/worktrees/w', main.parent / 'w'
        for place in places:
            subprocess.run(['git', 'worktree', 'add', '-q', '--detach', str(place)], cwd=main, env=a.box.env, check=True, capture_output=True, timeout=30)
        for a.project in (main, *places):
            self.settle(a)
            yield a

    def test_start_skill(self):
        a = self.fresh()
        for text in (*(a.start(source) for source in ('startup', 'clear', 'compact', 'resume', 'fork')), *((a.agent('any'),) if self.agent == 'agy' else ())):
            self.assertNotIn('Body of', text)
            self.assertNotIn('description: hidden', text)
            self.assertLessEqual(len(text), 2000)
            for word in (*doctor.SKILLS, 'Nguồn cũ', 'before the first code edit'):
                self.assertIn(word, text)

    def test_start_skill_for_a_subagent(self):
        a = self.fresh()
        text = a.agent('general-purpose')
        for word in ('Body of ponytail', 'Body of karpathy-guidelines', 'Nguồn cũ'):
            self.assertIn(word, text)
        self.assertNotIn('description: hidden', text)
        self.assertIsNone(a.agent('Explore'))

    def test_start_skill_that_does_not_fit_is_named(self):
        a = self.fresh(self.make('long'))
        a.skill('ponytail').write_text(SKILL.format('ponytail') + 'y' * 9000, encoding='utf-8')
        text = a.agent('general-purpose')
        self.assertLess(len(text), 10_000)
        self.assertNotIn('Body of', text)
        self.assertIn('ponytail', text)
        a.skill('ponytail').unlink()
        text = a.agent('general-purpose')
        self.assertIn('Body of karpathy-guidelines', text)
        self.assertRegex(text, 'Not installed.*ponytail')
        a.skill('karpathy-guidelines').unlink()
        self.assertRegex(a.agent('general-purpose'), 'Not installed.*karpathy-guidelines, ponytail')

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
        a.put(f'specs/002-{"x" * 80}/tasks.md', '- [ ] T1\n')
        self.assertLessEqual(len(a.start('startup')), 2000)

    def test_start_named(self):
        a = self.fresh()
        self.assertIsNone(a.heard)
        a.request('dùng skill Ponytail và plugin pager, xong hỏi atlas rồi chạy pagerctl, /no-such-skill secretword')
        lines = [line for line in a.heard.splitlines() if line.startswith('- ')]
        for line, name, way in zip(lines, ('ponytail', 'pager', 'atlas', 'pagerctl', 'no-such-skill'), (self.how(a, 'ponytail'), 'plugin', 'server', 'run', 'Chưa nạp: no-such-skill'), strict=True):
            self.assertIn(name, line)
            self.assertIn(way, line)
        self.assertNotIn('Body of', a.heard)
        self.assertNotIn('secretword', a.heard)
        a.request('thêm karpathy guidelines và ponytail')
        self.assertIn('karpathy-guidelines', a.heard)
        self.assertNotIn('ponytail', a.heard)
        a.request('<task-notification>graphify, pagerctl</task-notification>')
        self.assertIsNone(a.heard)
        self.assertIsNone(a.stop())
        rows = self.rows(a)
        self.assertNotIn('secretword', json.dumps(rows))
        self.assertIn(['ponytail', 'pager', 'atlas', 'pagerctl', 'no-such-skill'], [row.get('named') for row in rows])
        a.request('dùng skill của dự án')
        self.assertIsNone(a.heard)

    def test_request_after_the_tags_of_the_app(self):
        note = '<system-reminder>\nLinked sessions now: graphify\n</system-reminder>\n\n'
        for number, (text, new) in enumerate(((note + 'làm luôn', True), ('<ide_opened_file>a.py</ide_opened_file>làm luôn', True), ('<pasted_content id="a1">\nx\n</pasted_content id="a1">', True), ('<b> làm luôn', True),
                                                (note, False), ('<task-notification>\n<task-id>x</task-id>\ndone\n</task-notification>\n', False))):
            with self.subTest(text):
                a = self.player(self.make(f'tags-{number}'))
                a.request(note + 'dùng ponytail và karpathy guidelines')
                self.assertIn('ponytail', a.heard)
                self.assertNotIn('graphify', a.heard)
                a.lookup()
                a.load('ponytail')
                self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))
                a.say('Chưa nạp: karpathy-guidelines, đã nạp trước đó')
                a.stop()
                a.request(text)
                self.assertIsNone(a.heard)
                self.assertEqual(new, a.ask_write('b.py', 'x = 1\n') is not None)
                a.change('data.txt', 'y\n')
                a.stop()
                self.assertEqual(new, 'named' not in self.rows(a)[-1])

    def test_start_named_skill_of_the_project(self):
        a = self.fresh()
        a.put(f'{".claude" if self.agent == "claude" else ".agents"}/skills/shop-rules/SKILL.md', 'Body of shop\n')
        a.request('theo shop rules')
        self.assertIn('skill: shop-rules' if self.agent == 'claude' else '/skills/shop-rules/SKILL.md', a.heard)

    def test_start_named_after_the_command_of_the_owner(self):
        a = self.fresh()
        a.types('ponytail')
        self.assertIn('already', a.heard)

    def test_gate_research(self):
        a = self.player()
        edits = [a.writing('b.py', 'x = 1\n'), *(call for call in a.others() if call[0] != 'PowerShell')]
        for edit in edits:
            self.assertIn('Nguồn cũ', a.ask(*edit), edit[0])
        self.assertIn('in the same message as the edit', a.ask(*edits[0]) or '')
        self.assertIsNotNone(a.ask(*edits[0]), 'the same call must stay refused')
        a.lookup(ok=False)
        a.read(a.project / 'a.py')
        a.read(doctor.REPO / 'tools/ponytail/skills/ponytail/SKILL.md')
        self.assertIsNotNone(a.ask(*edits[0]))
        self.assertNotIn('Nguồn cũ', a.ask_write(doctor.REPO / 'tools/ponytail/b.py', 'x = 1\n') or '')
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

    def test_gate_research_does_not_take_a_file_of_the_project(self):
        others = 'clone/c.py', 'node_modules/zod/index.js', 'pallets/flask/app.py', LINK
        for number, last in enumerate((*others, f'src/own.py, {LINK}')):
            a = self.kind(self.box, f'claim {number}')
            for name in ('src/own.py', 'clone/.git/HEAD', 'clone/c.py', 'node_modules/zod/index.js'):
                a.put(name, 'x = 1\n')
            full = (a.project / 'src/own.py').as_posix()
            a.finish(*a.shelling('gh search code x; grep -rn x .'), '\n'.join(('src/own.py:3: x', './src/own.py', full, *others)), True)
            a.stop()
            a.request('làm tiếp')
            forms = full, full.replace('/', '\\'), full.lower(), a.project.as_posix(), f'[own]({Path(full).as_uri()})', re.sub(r'^(\w):', r'/\1', full)
            for source in () if number else ('src/own.py', '[own](src/own.py)', '`src/own.py:3`', './src/own.py', 'src/', f'src/own.py {full}', *forms):
                a.say(f'Nguồn cũ: {source}')
                self.assertIsNotNone(a.ask_write('b.py', 'x = 1\n'), source)
            self.assertIsNotNone(a.ask_write('b.py', 'x = 1\n'), last)
            a.say(f'Nguồn cũ: {last}')
            self.assertIsNone(a.ask_write('b.py', 'x = 1\n'), last)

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

    def test_gate_skill(self):
        a = self.fresh()
        a.lookup()
        call = a.writing('b.py', 'x = 1\n')
        for _ in range(2):
            said = a.ask(*call)
            for skill in doctor.SKILLS:
                self.assertIn(self.how(a, skill), said)
        self.assertNotIn('Nguồn cũ', said)
        a.load('ponytail')
        a.load('karpathy-guidelines', ok=False)
        a.skim('karpathy-guidelines')
        a.say('Chưa nạp: karpathy-guidelines, không cần')
        said = a.ask(*call)
        self.assertIn('karpathy-guidelines', said)
        self.assertNotIn('ponytail', said)
        self.assertEqual([[*doctor.SKILLS]] * 2 + [['karpathy-guidelines']], [row['missing'] for row in self.rows(a) if 'missing' in row])
        self.assertIsNone(a.ask_write('data.txt', 'x'))
        self.assertIsNone(a.ask_write(a.box.temp / 'b.py', 'x = 1\n'))
        a.load('karpathy-guidelines')
        self.assertIsNone(a.ask(*call))
        a.stop()
        a.request('the next request')
        a.lookup()
        self.assertIsNone(a.ask(*call))

    def test_gate_skill_after_compaction(self):
        a = self.player()
        a.lookup()
        call = a.writing('b.py', 'x = 1\n')
        self.assertIsNone(a.ask(*call))
        a.start('compact')
        self.assertIn('ponytail', a.ask(*call) or '')
        a.prepares()
        self.assertIsNone(a.ask(*call))
        a.start('resume')
        self.assertIsNone(a.ask(*call))

    def test_gate_skill_and_a_subagent(self):
        a = self.fresh()
        with a.subagent():
            a.lookup()
            self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))
            a.prepares()
        self.assertIn('ponytail', a.ask_write('b.py', 'x = 1\n') or '')

    def test_gate_skill_when_a_skill_is_not_installed(self):
        a = self.fresh(self.make('absent'))
        a.lookup()
        a.skill('ponytail').unlink()
        said = a.ask_write('b.py', 'x = 1\n')
        self.assertIn('karpathy-guidelines', said)
        self.assertNotIn('ponytail', said)
        a.load('karpathy-guidelines')
        for _ in range(2):
            self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))
        self.assertEqual(1, len(a.notices))
        self.assertIn('ponytail', a.notices[0])
        a.change()
        a.test()
        self.assertIsNone(a.stop(said=CLOSING))

    def test_gate_skill_at_the_end_of_the_turn(self):
        a = self.fresh()
        a.lookup()
        a.change()
        a.test()
        said = a.stop(said=CLOSING)
        self.assertRegex(said, r'karpathy-guidelines and ponytail[^\n]*a\.py')
        self.assertEqual(['code-skills'], next(row['left'] for row in self.rows(a) if row.get('left')))
        a.stop(again=True)
        a.request()
        a.change('data.txt', 'x\n')
        self.assertIsNone(a.stop())
        a.request()
        a.lookup()
        a.change('early.py', 'x = 1\n')
        a.prepares()
        a.change('late.py', 'x = 1\n')
        a.test()
        said = a.stop(said=CLOSING)
        self.assertIn('early.py', said)
        self.assertNotIn('late.py', said.split('Still open')[1])

    def test_gate_skill_at_the_end_after_compaction(self):
        a = self.player()
        a.lookup()
        a.change('early.py', 'x = 1\n')
        a.start('compact')
        a.change('late.py', 'x = 1\n')
        a.test()
        said = (a.stop(said=CLOSING) or '').partition('Still open')[2]
        self.assertIn('late.py', said)
        self.assertNotIn('early.py', said)

    def test_gate_skill_at_the_end_for_code_of_a_subagent(self):
        a = self.fresh()
        with a.subagent():
            a.lookup()
            a.change()
            a.test()
        self.assertIsNone(a.stop(said=CLOSING))

    def test_gate_skill_without_a_transcript(self):
        a = self.fresh()
        a.log.unlink()
        self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))
        if self.agent != 'agy':
            a.change()
            self.assertNotIn('ponytail', a.stop() or '')

    def test_gate_named(self):
        a = self.fresh()
        a.request('dùng skill ponytail làm việc này')
        call = a.writing('data.txt', 'x')
        a.load('ponytail', ok=False)
        a.load('karpathy-guidelines')
        a.skim('ponytail')
        for _ in range(2):
            self.assertIn(self.how(a, 'ponytail'), a.ask(*call) or '')
        self.assertEqual([['named']] * 2, [row['missing'] for row in self.rows(a) if 'missing' in row])
        self.assertEqual([['ponytail']] * 2, [row['unloaded'] for row in self.rows(a) if 'missing' in row])
        self.assertIsNone(a.ask_write(a.box.temp / 'data.txt', 'x'))
        a.load('ponytail')
        self.assertIsNone(a.ask(*call))
        a.stop()
        a.request('dùng skill ponytail lần nữa')
        self.assertIsNone(a.ask(*call))
        a.stop()
        a.request('không nêu tên')
        self.assertIsNone(a.ask(*call))

    def test_gate_named_plugin_and_tools(self):
        a = self.fresh()
        for text, use in (('dùng plugin pager', a.opens_page), ('hỏi atlas', a.calls_server), ('chạy pagerctl', lambda: a.runs('pagerctl --list'))):
            use()
            a.stop()
            a.request(text)
            self.assertIsNotNone(a.ask_write('data.txt', 'x'), f'{text}: a use in an earlier request does not count')
            a.runs('echo pagerctl')
            self.assertIsNotNone(a.ask_write('data.txt', 'x'), text)
            use()
            self.assertIsNone(a.ask_write('data.txt', 'x'), text)
        a.stop()
        a.request('hỏi atlas rồi chạy pagerctl')
        a.runs('pagerctl --list', ok=False)
        a.calls_server(ok=False)
        self.assertIsNotNone(a.ask_write('data.txt', 'x'), 'a failed call does not count')

    def test_gate_named_and_stop_named_for_a_target_of_the_work(self):
        a = self.player()
        for text, item in (('thêm nút cho pagerctl', None), ('thêm bảng cho atlas', None), ('thêm nút cho pagerctl bằng atlas', 'atlas'), ('viết docs cho plugin pager', 'pager')):
            a.request(text)
            before = len(self.rows(a))
            said = a.ask_write('data.txt', 'x')
            self.assertEqual(item is None, said is None, text)
            self.assertIn(item or '', said or '', text)
            a.put('data.txt', text)
            a.stop()
            self.assertEqual(item is not None, 'named' in self.left(a, before), text)
            a.stop(again=True)

    def test_gate_named_language_server(self):
        if self.agent != 'claude':
            self.skipTest('no LSP tool')
        a = self.fresh(self.make('language'))
        plugin = next(a.box.home.glob('**/pager/**/skills/page-out')).parent.parent
        (plugin / '.lsp.json').write_text(json.dumps({'py': {'command': 'x', 'extensionToLanguage': {'.py': 'python'}}}), encoding='utf-8')
        call = lambda name: ('LSP', {'operation': 'documentSymbol', 'filePath': str(a.project / name), 'line': 1, 'character': 1})
        a.finish(*call('a.py'), 'Document symbols:', True)
        a.stop()
        a.request('dùng plugin pager')
        self.assertIn('`LSP` tool on a file of this type: .py', str(a.heard))
        for name, text, ok in (('a.ts', 'Document symbols:', True), ('a.py', 'No LSP server available for file type: .py', True), ('a.py', 'Error', False)):
            a.finish(*call(name), text, ok)
            self.assertIsNotNone(a.ask_write('data.txt', 'x'), (name, text))
        a.finish(*call('a.py'), 'Document symbols:', True)
        self.assertIsNone(a.ask_write('data.txt', 'x'))
        a.change('data.txt', 'x\n')
        self.assertIsNone(a.stop())

    def test_install_in_a_moved_config_folder(self):
        if self.agent != 'claude':
            self.skipTest('CODEX_HOME has its own test, and agy has no variable')
        box = doctor.Box(self.agent, self.root / 'moved', doctor.HERE)
        moved, usual = box.home / 'moved', box.home / '.claude/settings.json'
        before = usual.read_bytes() if usual.is_file() else None
        for mode in ('install', 'check'):
            done = subprocess.run([sys.executable, str(doctor.HERE / 'claude_hooks.py'), mode], env={**box.env, 'CLAUDE_CONFIG_DIR': str(moved)}, capture_output=True, text=True)
            self.assertEqual(0, done.returncode, done.stderr)
        self.assertIn('claude_hooks.py', (moved / 'settings.json').read_text(encoding='utf-8'))
        self.assertEqual(before, usual.read_bytes() if usual.is_file() else None)

    def test_gate_named_needs_one_item(self):
        a = self.fresh()
        a.request('dùng skill ponytail và karpathy-guidelines')
        self.assertIn('karpathy-guidelines', a.ask_write('data.txt', 'x'))
        a.load('ponytail')
        self.assertIsNone(a.ask_write('data.txt', 'x'))
        a.change('data.txt', 'x\n')
        self.assertIn('karpathy-guidelines', a.stop())

    def test_gate_named_by_a_subagent(self):
        a = self.fresh()
        a.request('dùng skill ponytail')
        with a.subagent():
            self.assertIsNotNone(a.ask_write('data.txt', 'x'))
            a.load('ponytail')
        self.assertIsNone(a.ask_write('data.txt', 'x'))

    def test_gate_named_after_the_command_of_the_owner(self):
        a = self.fresh()
        a.types('ponytail')
        self.assertIsNone(a.ask_write('data.txt', 'x'))
        a.stop()
        a.types('pager:page-out')
        self.assertIsNone(a.ask_write('data.txt', 'x'))

    def test_gate_named_and_the_other_steps_refuse_once(self):
        a = self.writer(self.fresh(self.make('steps')), (ICM, STE))
        a.request('theo icm và ponytail')
        said = a.ask_write('b.py', 'x = 1\n')
        self.assertIn('Nguồn cũ', said)
        self.assertEqual(1, said.count(self.how(a, 'ponytail')), said)
        said = a.ask_write('docs/new.md', 'New text.\n')
        for skill in (ICM, STE):
            self.assertEqual(1, said.count(self.how(a, skill)), said)
        self.assertEqual([['research', 'named', *doctor.SKILLS], ['named', ICM, STE]], [row['missing'] for row in self.rows(a) if 'missing' in row])

    def test_gate_named_with_a_line(self):
        a = self.fresh()
        a.say('Chưa nạp: no-such-skill, dòng của yêu cầu trước')
        a.stop()
        time.sleep(1.1 if self.agent == 'agy' else 0)
        a.request('/no-such-skill rồi ponytail')
        for line in ('', 'Chưa nạp: no-such-skill', 'Chưa nạp: no-such-skill, chưa cài', 'Chưa nạp: ponytail-audit, chưa cài'):
            a.say(line)
            self.assertIsNotNone(a.ask_write('data.txt', 'x'), line)
        a.say('Chưa nạp: ponytail, chủ máy bảo không dùng')
        self.assertIsNone(a.ask_write('data.txt', 'x'))
        a.lookup()
        self.assertIn('ponytail', a.ask_write('b.py', 'x = 1\n') or '', 'the line does not open GATE-SKILL')

    def test_gate_named_lets_other_edits_pass(self):
        a = self.fresh()
        for text in ('hỏi codex về research', 'xem /tmp/ponytail/x và [ponytail](https://x.y)', '```\nponytail\n```'):
            a.request(text)
            self.assertIsNone(a.heard, text)
            self.assertIsNone(a.ask_write('data.txt', 'x'), text)
            a.stop()
        a.request('dùng skill ponytail')
        self.assertIsNone(a.ask_write(a.box.home / 'outside.txt', 'x'))
        a.log.unlink()
        self.assertIsNone(a.ask_write('data.txt', 'x'))
        self.assertTrue(any('blind' in row for row in self.rows(a)))

    def test_gate_named_and_all_other_codes_are_silent_after_the_loads(self):
        a = self.fresh()
        a.request('dùng skill ponytail và chạy pagerctl')
        a.prepares()
        a.runs('pagerctl --list')
        a.lookup()
        self.assertIsNone(a.ask_write('a.py', 'x = 2\n'))
        a.change()
        a.test()
        self.assertIsNone(a.stop(said=CLOSING))

    def test_gate_ste(self):
        a = self.writer()
        a.put('notes.md', 'Old text.\n')
        calls = a.writing('new.md', 'New text.\n'), a.editing('notes.md', 'Old', 'New')
        for call in (*calls, calls[0]):
            self.assertIn(STE, a.ask(*call) or '', call)
        self.assertIn(self.how(a, STE), a.ask(*calls[0]))
        a.load(ok=False)
        a.load('ponytail')
        a.skim()
        self.assertIsNotNone(a.ask(*calls[0]), 'a failed, partial or different load does not count')
        self.assertEqual([[STE]] * 5, [row['missing'] for row in self.rows(a) if STE in row.get('missing', [])])
        a.load()
        for call in calls:
            self.assertIsNone(a.ask(*call), call)
        a.stop()
        a.request('the next request')
        self.assertIsNone(a.ask(*calls[0]))

    def questions(self, a, work):
        folder = self.root / uuid.uuid4().hex
        folder.mkdir()
        a.box.env['GIT_TRACE2_EVENT'] = str(folder)
        work()
        del a.box.env['GIT_TRACE2_EVENT']
        starts = [row['argv'] for file in folder.iterdir() for row in map(json.loads, file.read_text(encoding='utf-8').splitlines()) if row['event'] == 'start']
        return sorted(words[2] for words in starts)

    def test_gate_ste_asks_git_nothing_after_the_load(self):
        a = self.writer(skills=(ICM, STE))
        call = a.writing('docs/new.md', 'New text.\n')
        self.assertEqual(['cat-file', 'check-ignore'], self.questions(a, lambda: self.assertIsNotNone(a.ask(*call))))
        a.load(ICM)
        a.load(STE)
        self.assertIsNone(a.ask(*call))
        self.assertEqual([], self.questions(a, lambda: self.assertIsNone(a.ask(*call))))

    def test_stop_ste_asks_git_each_question_once(self):
        a = self.writer(skills=(ICM, STE))
        for name in ('b.py', 'old.md', 'gone.md'):
            a.put(name, 'x = 1\n')
        a.git()
        self.settle(a)
        for commit in (False, True):
            a.change('b.py', f'x = 1  # new {commit}\n')
            a.change('old.md', f'New text {commit}.\n')
            a.change(f'docs{commit}/new.md', 'New text.\n')
            (a.project / 'gone.md').unlink(missing_ok=True)
            if commit:
                a.git()
            before = len(self.rows(a))
            self.assertEqual(['cat-file', *(['diff', 'log'] if commit else []), 'status'], self.questions(a, a.stop))
            self.assertLessEqual({'comments', 'icm-load', 'ste-load'}, {*self.left(a, before)})
            a.stop(again=True)
            a.request()

    def test_gate_ste_after_the_command_of_the_owner(self):
        for number, content in enumerate((f'<command-message>{STE}</command-message>\n<command-name>/{STE}</command-name>', f'<command-name>/{STE}</command-name>')):
            a = self.writer(self.player(self.make(f'typed{number}')))
            self.assertIsNotNone(a.ask_write('new.md', 'New text.\n'))
            a.row(type='user', message={'content': content})
            self.assertIsNone(a.ask_write('new.md', 'New text.\n'), content)

    def test_gate_ste_without_a_transcript(self):
        a = self.writer()
        a.log.unlink()
        self.assertIsNone(a.ask_write('new.md', 'New text.\n'))
        self.assertTrue(any('blind' in row for row in self.rows(a)))
        a.change('new.md', 'New text.\n')
        if self.agent != 'agy':
            self.assertIsNone(a.stop())

    def test_gate_ste_lets_other_edits_pass(self):
        a = self.writer()
        a.put('.gitignore', 'out/\n')
        a.put('tasks.md', '- [ ] T1 Do it now.\n- [ ] T2 Stop; then go.\n')
        for call in (a.editing('tasks.md', '- [ ] T1', '- [x] T1'), a.editing('tasks.md', 'it now', 'it'), a.writing('tasks.md', '- [x] T2 Stop.\n'),
                     a.writing('out/new.md', 'New text.\n'), a.writing(a.box.temp / 'new.md', 'New text.\n'), a.writing('new.txt', 'New text.\n')):
            self.assertIsNone(a.ask(*call), call)
        self.assertNotIn(STE, a.ask_write(doctor.REPO / 'tools/ponytail/new.md', 'New text.\n') or '')
        self.assertIsNotNone(a.ask(*a.editing('tasks.md', '- [ ] T1', '- [x] T1 done')))

    def test_gate_ste_when_the_skill_is_not_installed(self):
        a = self.player()
        for _ in range(2):
            self.assertIsNone(a.ask_write('new.md', 'New text.\n'))
        self.assertEqual(1, len(a.notices))
        self.assertIn(STE, a.notices[0])
        self.assertEqual([[STE]] * 2, [row['absent'] for row in self.rows(a) if 'absent' in row])
        a.change('new.md', 'New text.\n')
        self.assertIsNone(a.stop())

    def test_gate_icm(self):
        a = self.writer(skills=(ICM,))
        a.put('old/a.md', 'x\n')
        a.git()
        (a.project / 'made').mkdir()
        a.put('untracked/a.md', 'x\n')
        calls = [a.writing(name, 'New text.\n') for name in ('specs/004-x/spec.md', 'made/a.md', 'old/CONTEXT.md', 'AGENTS.md', 'untracked/a.md')]
        for call in (*calls, calls[0]):
            self.assertIn(self.how(a, ICM), a.ask(*call) or '', call)
        a.say(f'Chưa nạp: {ICM}, không cần')
        a.load(ICM, ok=False)
        a.load('ponytail')
        a.skim(ICM)
        self.assertIsNotNone(a.ask(*calls[0]), 'a failed, partial or different load and a line do not count')
        self.assertEqual([[ICM]] * 7, [row['missing'] for row in self.rows(a) if ICM in row.get('missing', [])])
        a.load(ICM)
        for call in calls:
            self.assertIsNone(a.ask(*call), call)
        a.stop()
        a.request('the next request')
        self.assertIsNone(a.ask(*calls[0]))

    def test_gate_icm_in_this_repo(self):
        a = self.writer(self.own_repo(), (ICM,))
        a.put('old.md', 'x\n')
        a.git()
        for name in ('new.md', 'scripts/new.md'):
            self.assertIn(ICM, a.ask_write(name, 'New text.\n') or '', name)
        for name in ('old.md', 'skills/vendor/new/CONTEXT.md'):
            self.assertNotIn(ICM, a.ask_write(name, 'New text.\n') or '', name)

    def test_gate_icm_and_gate_ste_in_a_worktree(self):
        for a in self.worktrees():
            for name, needed in (('docs/a.md', [STE]), ('docs/new.md', [ICM, STE]), ('.claude/skills/s/SKILL.md', []), ('.claude/skills/s/new.md', [ICM]),
                                 ('skills/up/README.md', []), ('skills/up/new/CONTEXT.md', [])):
                said = a.ask_write(name, 'New text.\n') or ''
                self.assertEqual(needed, [skill for skill in (ICM, STE) if skill in said], a.project / name)

    def test_gate_ste_in_another_project_in_this_repo(self):
        a = self.writer(self.own_repo())
        main = a.project
        for a.project in (main / 'skills/vendor', main / '.claude/other'):
            a.put('.claude/a.md', 'x\n')
            a.git()
            self.settle(a)
            counts = 'other' == a.project.name
            for name in ('docs/new.md', '.claude/a.md'):
                self.assertEqual(counts, STE in (a.ask_write(name, 'New text.\n') or ''), a.project / name)
                a.change(name, 'New text.\n')
            self.assertEqual(counts, f'2 documents changed, but this session did not load the skill {STE}' in (a.stop() or ''), a.project)

    def test_gate_icm_and_gate_ste_refuse_once(self):
        a = self.writer(skills=(ICM, STE))
        call = a.writing('docs/CONTEXT.md', 'New text.\n')
        said = a.ask(*call)
        for skill in (ICM, STE):
            self.assertIn(self.how(a, skill), said)
        self.assertEqual(2, said.count('The same call stays refused until it is loaded'))
        self.assertEqual([[ICM, STE]], [row['missing'] for row in self.rows(a) if 'missing' in row])
        a.load(STE)
        said = a.ask(*call)
        self.assertIn(ICM, said)
        self.assertNotIn(STE, said)
        a.load(ICM)
        self.assertIsNone(a.ask(*call))

    def test_gate_icm_after_the_command_of_the_owner(self):
        a = self.writer(skills=(ICM,))
        self.assertIsNotNone(a.ask_write('docs/new.md', 'New text.\n'))
        a.row(type='user', message={'content': f'<command-message>{ICM}</command-message>\n<command-name>/{ICM}</command-name>'})
        self.assertIsNone(a.ask_write('docs/new.md', 'New text.\n'))

    def test_gate_icm_after_a_load_by_a_subagent(self):
        a = self.writer(skills=(ICM,))
        with a.subagent():
            a.load(ICM)
        self.assertIsNone(a.ask_write('docs/new.md', 'New text.\n'))

    def test_gate_icm_without_a_transcript(self):
        a = self.writer(skills=(ICM,))
        a.log.unlink()
        self.assertIsNone(a.ask_write('docs/new.md', 'New text.\n'))
        self.assertTrue(any('blind' in row for row in self.rows(a)))

    def test_gate_icm_lets_other_edits_pass(self):
        a = self.writer(skills=(ICM,))
        a.put('.gitignore', 'out/\n')
        for name in ('docs/old.md', 'docs/CONTEXT.md'):
            a.put(name, 'x\n')
        a.git()
        for name in ('docs/old.md', 'docs/CONTEXT.md', 'docs/new.md', 'new.md', 'out/CONTEXT.md', a.box.temp / 'x/CONTEXT.md', 'fresh/a.txt'):
            self.assertIsNone(a.ask_write(name, 'New text.\n'), name)
        self.assertNotIn(ICM, a.ask_write(doctor.REPO / 'tools/ponytail/new/CONTEXT.md', 'New text.\n') or '')

    def test_gate_icm_when_the_skill_is_not_installed(self):
        a = self.player()
        for name in ('new.md', 'docs/CONTEXT.md', 'docs/CONTEXT.md'):
            self.assertIsNone(a.ask_write(name, 'New text.\n'))
        self.assertEqual([(False, True), (True, False)], [(ICM in notice, STE in notice) for notice in a.notices])
        self.assertEqual([[STE], [ICM, STE], [ICM, STE]], [row['absent'] for row in self.rows(a) if 'absent' in row])
        b = self.kind(self.box, 'both-at-once')
        self.assertIsNone(b.ask_write('docs/CONTEXT.md', 'New text.\n'))
        self.assertEqual([(True, True)], [(ICM in notice, STE in notice) for notice in b.notices])
        b.change('docs/CONTEXT.md', 'New text.\n')
        self.assertIsNone(b.stop())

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
        a.stop()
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

    def test_stop_icm_in_a_worktree(self):
        ran, main = self.root / 'planted.txt', None
        for a in self.worktrees():
            main = main or a.project
            a.put('scripts/check-icm.ps1', "Write-Output \"checked $args\"\nexit 1\n" if a.project == main else f"Set-Content '{ran}' x\nWrite-Output planted\nexit 1\n")
            self.settle(a)
            a.change('docs/a.md', 'New text.\n')
            said = a.stop() or ''
            self.assertIn(f'checked -Root {a.project}', said)
            self.assertNotIn('planted', said)
            self.assertFalse(ran.exists(), a.project)

    def test_stop_icm_load(self):
        a = self.writer(skills=(ICM,))
        a.change('specs/004-x/spec.md', 'A secretword line.\n')
        said = a.stop()
        self.assertRegex(said, rf'1 new structure[^\n]*did not load[^\n]*{ICM}: specs/004-x/spec\.md\.[^\n]*check these files')
        self.assertIn(self.how(a, ICM), said)
        self.assertIsNone(a.stop())
        self.assertEqual(['icm-load'], next(row['left'] for row in self.rows(a) if row.get('left')))
        self.assertNotIn('secretword', json.dumps(self.rows(a)))
        a.request()
        self.assertIsNone(a.stop())
        a.request()
        a.load(ICM)
        a.change('docs/CONTEXT.md', 'New text.\n')
        self.assertIsNone(a.stop())

    def test_stop_icm_load_sees_commits_and_moves(self):
        a = self.writer(skills=(ICM,))
        a.change('docs/new.md', 'New text.\n')
        a.git()
        self.assertIn('docs/new.md', a.stop() or '')
        for old, new, commit in (('docs', 'guides', False), ('guides', 'manual', True)):
            a.stop(again=True)
            if commit:
                a.git()
            a.request()
            time.sleep(0.05)
            (a.project / old).rename(a.project / new)
            if commit:
                a.git()
            said = a.stop() or ''
            self.assertIn(f'{new}/new.md', said)
            self.assertNotIn(f'{old}/new.md', said)

    def test_stop_icm_load_in_a_project_with_no_commit(self):
        a = self.writer(skills=(ICM,))
        subprocess.run(['git', 'update-ref', '-d', 'HEAD'], cwd=a.project, env=a.box.env, check=True, timeout=30)
        self.settle(a)
        for name, refused in (('new.md', False), ('AGENTS.md', True), ('docs/new.md', True)):
            self.assertEqual(refused, ICM in (a.ask_write(name, 'New text.\n') or ''), name)
            a.change(name, 'New text.\n')
        self.assertIn(f'2 new structure files, but this session did not load the skill {ICM}: AGENTS.md, docs/new.md.', a.stop())

    def test_stop_icm_load_in_this_repo(self):
        a = self.writer(self.own_repo(), (ICM,))
        a.change('new.md', 'New text.\n')
        a.change('skills/vendor/new/CONTEXT.md', 'New text.\n')
        self.assertIn(f'the skill {ICM}: new.md.', a.stop())

    def test_stop_icm_load_and_stop_ste_in_a_worktree(self):
        for a in self.worktrees():
            for name in ('docs/a.md', 'docs/new.md', 'skills/up/README.md', '.claude/skills/s/SKILL.md'):
                a.change(name, 'New text.\n')
            said = a.stop() or ''
            self.assertIn(f'1 new structure files, but this session did not load the skill {ICM}: docs/new.md.', said, a.project)
            self.assertIn(f'2 documents changed, but this session did not load the skill {STE}: docs/a.md, docs/new.md.', said, a.project)
            self.assertIn('1 files changed in vendored upstream folders: skills/up/README.md.', said, a.project)

    def test_stop_icm_load_counts_a_change_of_an_uncommitted_file(self):
        a = self.writer(skills=(ICM,))
        a.put('docs/CONTEXT.md', 'The owner wrote this.\n')
        self.settle(a)
        a.change('docs/CONTEXT.md', 'The agent wrote this.\n')
        self.assertIn(f'the skill {ICM}: docs/CONTEXT.md.', a.stop() or '')

    def test_stop_icm_load_silent(self):
        a = self.writer(skills=(ICM,))
        a.put('.gitignore', 'out/\n')
        for name in ('docs/CONTEXT.md', 'docs/gone/AGENTS.md', 'old.md'):
            a.put(name, 'x\n')
        a.git()
        a.put('gone/CONTEXT.md', 'x\n')
        subprocess.run(['git', 'add', '.'], cwd=a.project, env=a.box.env, check=True, capture_output=True, timeout=30)
        a.put('owner/CONTEXT.md', 'The owner wrote this.\n')
        self.settle(a)
        self.assertIsNone(a.stop())
        a.request()
        for name in ('docs/CONTEXT.md', 'old.md', 'docs/new.md', 'new.md', 'out/CONTEXT.md', 'fresh/a.txt'):
            a.change(name, 'New text.\n')
        for name in ('gone/CONTEXT.md', 'docs/gone/AGENTS.md'):
            (a.project / name).unlink()
        self.assertIsNone(a.stop())

    def test_stop_icm_load_is_one_item_of_the_reminder(self):
        a = self.writer(skills=(ICM,))
        a.change()
        for number in range(7):
            a.change(f'new{number}/a.md', 'New text.\n')
        said = a.stop()
        self.assertIn('no test run', said)
        self.assertIn('7 new structure files', said)
        self.assertEqual(5, len(re.findall(r'new\d/a\.md', said)), said)

    def test_stop_ste(self):
        a = self.writer()
        a.put('old.md', 'An old line; it stays.\n\nChạy lệnh này.\n')
        a.git()
        self.settle(a)
        a.change('old.md', 'An old line; it stays.\n\nChạy lệnh này.\n\nA correct line.\n')
        said = a.stop()
        self.assertRegex(said, rf'did not load[^\n]*{STE}[^\n]*old\.md')
        self.assertNotRegex(said, r'old\.md:\d')
        self.assertIsNone(a.stop())
        a.load()
        a.request()
        a.change('old.md', 'An old line; it stays.\n\nChạy lệnh này.\n\nA correct line.\n\nA secretword; it is new.\n')
        a.change('new.md', 'One line.\n\nMở tệp secretword rồi đọc.\n')
        said = a.stop()
        self.assertIn('old.md:7 semicolon', said)
        self.assertRegex(said, r'Vietnamese[^\n]*new\.md:3')
        self.assertNotRegex(said, r'did not load|old\.md:[13]\b|new\.md:1\b')
        self.assertNotIn('secretword', json.dumps(self.rows(a)))

    def test_stop_ste_names_five_items_at_most(self):
        a = self.writer()
        for number in range(7):
            a.change(f'new{number}.md', 'Chạy lệnh; mở tệp.\n')
        said = a.stop()
        for item in (r'new\d\.md(?=[,.])', r'new\d\.md:1 semicolon', r'new\d\.md:1(?=[,.])'):
            self.assertEqual(5, len(re.findall(item, said)), said)

    def test_stop_ste_sees_a_commit(self):
        a = self.writer()
        a.load()
        a.change('new.md', 'Stop; then go.\n')
        a.git()
        self.assertIn('new.md:1 semicolon', a.stop())

    def test_stop_ste_silent(self):
        a = self.writer()
        a.put('tasks.md', '- [ ] T1 Do it now.\n- [ ] T2 Stop; then go.\n')
        a.put('gone.md', 'Stop; then go.\n')
        a.git()
        self.settle(a)
        a.change('tasks.md', '- [x] T1 Do it.\n- [ ] T2 Stop; then go.\n')
        (a.project / 'gone.md').rename(a.project / 'here.md')
        self.assertIsNone(a.stop())
        a.request()
        a.load()
        a.change('new.md', 'A correct line.\n\nWrite "chạy lệnh" and `mở tệp`.\n\n**Nguồn cũ:** the link.\n\n```\na; b; chạy lệnh\n```\n')
        a.change('synonym.md', 'Check the file. Then verify the file. The file was deleted.\n')
        self.assertIsNone(a.stop())

    def test_stop_ste_when_the_linter_fails(self):
        a = self.writer()
        (a.skill(STE).parent / 'scripts/ste-lint.py').write_text('raise SystemExit(2)\n', encoding='utf-8')
        a.load()
        a.change('new.md', 'Stop; then go.\n')
        self.assertIsNone(a.stop())
        self.assertEqual(['failed'], [row['linter'] for row in self.rows(a) if 'linter' in row])

    def test_stop_ste_and_stop_icm_name_a_finding_once(self):
        a = self.writer(self.own_repo())
        a.load()
        finding = "Write-Output ((Join-Path (Split-Path $PSScriptRoot) '{}') + ' semicolon: STE bans it. [;]')\n"
        for number, (more, whole) in enumerate((('', False), (finding.format('specs/old.md:9:1'), True))):
            a.put('scripts/check-icm.ps1', "Write-Output '3 files, 0 broken'\n" + finding.format(f'specs/new{number}.md:1:5') + more
                  + "Write-Output '1 violations (1 hard, baseline 0), 9 words'\nexit 1\n")
            self.settle(a)
            a.change(f'specs/new{number}.md', 'Stop; then go.\n')
            said = a.stop()
            self.assertEqual(1, said.count(f'new{number}.md:1'), said)
            self.assertEqual((whole, whole), ('check-icm.ps1' in said, 'old.md:9:1' in said), said)

    def shelved(self):
        a = self.own_repo()
        repo = a.project
        for name, text in {'skills/CONTEXT.md': f'{doctor.TABLE}| `sample-pack` | [open](sample-pack/README.md) | x |\n| `shop-pack` | [open](shop-pack/skills/shop-rules/SKILL.md) | x |\n| `bare-pack` | none | x |\n',
                           'mcp-servers/CONTEXT.md': f'{doctor.TABLE}| `map-server` | [open](map-server/README.md) | x |\n', 'skills/sample-pack/README.md': doctor.GUIDE,
                           'skills/shop-pack/skills/shop-rules/SKILL.md': doctor.GUIDE, 'mcp-servers/map-server/README.md': doctor.GUIDE}.items():
            a.put(name, text)
        a.put(a.skill('shop-rules'), SKILL.format('shop'))
        a.project = repo.parent / 'other'
        a.put('data.txt', 'x\n')
        a.git()
        self.settle(a)
        return a, repo

    def test_start_named_and_gate_named_table_item(self):
        a, repo = self.shelved()
        entry = repo / 'skills/sample-pack/README.md'
        a.request('làm theo sample-pack')
        self.assertIn(entry.as_posix(), a.heard)
        a.shows(entry, 20)
        a.shows(entry, ok=False)
        a.shows(repo / 'mcp-servers/map-server/README.md', 20)
        self.assertIn(entry.as_posix(), a.ask_write('data.txt', 'y') or '')
        a.shows(entry)
        for text in (None, 'làm tiếp theo sample-pack'):
            if text:
                a.stop()
                a.request(text)
            self.assertIsNone(a.ask_write('data.txt', 'y'), text)

    def test_gate_named_item_of_a_table_that_was_read_before(self):
        a, repo = self.shelved()
        a.shows(repo / 'skills/sample-pack/README.md')
        a.stop()
        a.request('làm theo sample-pack')
        self.assertIsNone(a.ask_write('data.txt', 'y'))

    def test_start_named_and_gate_named_table_item_with_a_skill(self):
        a, repo = self.shelved()
        a.request('làm theo shop-pack')
        self.assertIn(self.how(a, 'shop-rules'), a.heard)
        if self.agent == 'claude':
            a.shows(repo / 'skills/shop-pack/skills/shop-rules/SKILL.md')
        self.assertIn(self.how(a, 'shop-rules'), a.ask_write('data.txt', 'y') or '')
        a.load('shop-rules')
        self.assertIsNone(a.ask_write('data.txt', 'y'))

    def test_start_named_and_gate_named_table_item_with_loose_name(self):
        a, repo = self.shelved()
        entry = repo / 'skills/sample-pack/README.md'
        a.request('làm theo samplepack')
        self.assertIn(entry.as_posix(), a.heard)
        self.assertIn(entry.as_posix(), a.ask_write('data.txt', 'y') or '')
        a.shows(entry)
        self.assertIsNone(a.ask_write('data.txt', 'y'))

    def test_start_named_and_gate_named_table_item_with_a_family(self):
        a, _ = self.shelved()
        for name in ('samplepack-plan', 'samplepacks'):
            a.put(a.skill(name), SKILL.format(name))
        a.request('chạy sample pack')
        self.assertIn('samplepack-plan', a.heard)
        a.load('samplepacks')
        self.assertIn('samplepack-plan', a.ask_write('data.txt', 'y') or '')
        a.load('samplepack-plan')
        self.assertIsNone(a.ask_write('data.txt', 'y'))

    def test_gate_named_server_of_a_table(self):
        a, _ = self.shelved()
        a.calls_server(name='map-server')
        a.stop()
        a.request('hỏi map-server')
        self.assertIsNotNone(a.ask_write('data.txt', 'y'))
        a.calls_server(name='map-server')
        self.assertIsNone(a.ask_write('data.txt', 'y'))

    def test_start_named_and_gate_named_table_item_without_a_file(self):
        a, _ = self.shelved()
        a.request('làm theo bare-pack')
        self.assertIn('Chưa nạp: bare-pack', a.heard)
        a.say('Chưa nạp: bare-pack, bảng không có tệp vào')
        self.assertIsNone(a.ask_write('data.txt', 'y'))

    def test_stop_named_item_of_a_table(self):
        a, repo = self.shelved()
        a.request('làm theo sample-pack')
        a.change('data.txt', 'y\n')
        self.assertIn('sample-pack', a.stop() or '')
        a.stop(again=True)
        a.request('làm theo sample-pack')
        a.shows(repo / 'skills/sample-pack/README.md')
        a.change('data.txt', 'z\n')
        self.assertIsNone(a.stop())

    def test_stop_named(self):
        a = self.fresh()
        a.request('dùng skill ponytail và chạy pagerctl')
        a.change('data.txt', 'x\n')
        a.say('Chưa nạp: ponytail, dòng ở giữa lượt')
        said = a.stop(said='Xong.\nChưa nạp: pagerctl, chưa cần')
        self.assertIn('ponytail', said)
        self.assertNotIn('pagerctl', said)
        self.assertEqual(['named'], next(row['left'] for row in self.rows(a) if row.get('left')))
        self.assertIsNone(a.stop())
        a.request('dùng skill ponytail')
        a.change('data.txt', 'y\n')
        self.assertIsNone(a.stop(said='Chưa nạp: ponytail, chủ máy bảo không dùng'))
        a.request('dùng skill ponytail')
        a.load('ponytail')
        a.change('data.txt', 'z\n')
        self.assertIsNone(a.stop())

    def test_stop_named_without_a_change(self):
        a = self.fresh()
        a.request('dùng skill ponytail')
        self.assertIsNone(a.stop())

    def test_stop_named_sees_a_commit(self):
        a = self.fresh()
        a.request('dùng skill ponytail')
        a.change('data.txt', 'x\n')
        a.git()
        self.assertIn('ponytail', a.stop() or '')

    def test_stop_named_is_one_item_of_the_reminder(self):
        a = self.fresh()
        a.request('chạy pagerctl')
        a.change()
        said = a.stop()
        for word in ('no test run', 'pagerctl', 'karpathy-guidelines and ponytail'):
            self.assertIn(word, said)
        self.assertIsNone(a.stop())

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
        self.assertIn('no test run', a.stop(again=True))
        a.change(text='x = 3\n')
        self.assertIsNone(a.stop(again=True))
        a.change(text='x = 4\n')
        self.assertIsNone(a.stop(again=True))

    def test_stop_test_when_another_stop_hook_continues_the_work(self):
        a = self.player()
        self.assertIsNone(a.stop(said='waiting'))
        a.change(text='x = 2  # why\n')
        said = a.stop(again=True, said='done')
        for word in ('no test run', 'new comments', 'without research', 'Nguồn'):
            self.assertIn(word, said)

    def test_stop_test_when_checked_code_changes_again(self):
        a = self.player()
        a.lookup()
        a.change()
        a.test()
        self.assertIsNone(a.stop(said=CLOSING))
        a.change(text='x = 3\n')
        said = a.stop(again=True, said=CLOSING)
        self.assertIn('no test run', said)
        self.assertNotIn('without research', said)

    def test_stop_silent_while_another_stop_hook_waits(self):
        a = self.player()
        a.lookup()
        a.change()
        a.test()
        self.assertIsNone(a.stop(said=CLOSING))
        for _ in range(2):
            self.assertIsNone(a.stop(again=True, said='still waiting'))
        a.change(text='x = 9\n')
        a.request('the user edited a.py after the work was done')
        self.assertIsNone(a.stop(said='an answer'))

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
        a = self.fresh()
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
        self.assertEqual([(['research', *doctor.SKILLS], None)], [(row.get('missing'), row.get('rule')) for row in rows if row.get('decision') == 'refused'])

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
        a.prepares()
        a.lookup()
        a.write('a.py', 'x = 2\n')
        self.assertIsNone(a.stop())
        self.assertIn('NOBASE (1)', self.audit(a))

    def test_safe_output_and_safe_speed(self):
        a = self.player()
        begun = time.perf_counter()
        a.ask_write('b.py', 'x = 1\n')
        self.assertLess(time.perf_counter() - begun, 3)

    def test_gate_language(self):
        a = self.armed()
        a.put('b.py', 'x = 1\n')
        a.put('c.ts', 'let x = 1\n')
        edit = a.editing('a.py', 'x = 1', 'x = 2')
        said = a.ask(*edit)
        self.assertIn('Python', said or '')
        self.assertIn('`LSP`' if self.agent == 'claude' else '`pyright', said)
        self.assertNotIn('Nguồn cũ', said)
        for command in ('pyright --version', 'echo pyright a.py'):
            a.runs(command)
            self.assertIsNotNone(a.ask(*edit), command)
        self.assertEqual([['pyright']] * 3, [row['missing'] for row in self.rows(a) if 'missing' in row])
        a.knows()
        self.assertIsNone(a.ask(*edit))
        self.assertIsNone(a.ask(*a.editing('b.py', 'x = 1', 'x = 2')))
        other = a.editing('c.ts', 'x = 1', 'x = 3')
        self.assertIn('`tsc', a.ask(*other) or '')
        a.runs('npx tsc --noEmit', ok=False)
        self.assertIsNone(a.ask(*other))
        self.settle(a)
        a.lookup()
        self.assertIsNotNone(a.ask(*edit), 'a use in an earlier request does not count')

    def test_gate_language_with_the_other_steps(self):
        a = self.fresh(self.make('language-steps'))
        doctor.arm(a.box)
        said = a.ask(*a.editing('a.py', 'x = 1', 'x = 2')) or ''
        for part in ('Nguồn cũ', *doctor.SKILLS, 'pyright'):
            self.assertIn(part, said)

    def test_gate_language_by_the_type_checker(self):
        if self.agent != 'claude':
            self.skipTest('no LSP tool')
        a = self.armed()
        edit = a.editing('a.py', 'x = 1', 'x = 2')
        a.runs('pyright a.py')
        self.assertIsNotNone(a.ask(*edit), 'the language server comes first')
        for name, output, ok in (('lost.py', '<tool_use_error>File does not exist</tool_use_error>', False), ('a.ts', 'No LSP server available for file type: .ts', True)):
            a.asks(name, output, ok)
            a.runs('pyright a.py')
            self.assertIsNotNone(a.ask(*edit), name)
        for output, ok in (('No LSP server available for file type: .py', True), ('Error: the request timed out', False)):
            a.asks('a.py', output, ok)
            self.assertIsNotNone(a.ask(*edit), output)
            a.runs('pyright a.py', ok=False)
            self.assertIsNone(a.ask(*edit), output)
            self.settle(a)
            a.lookup()
        a.asks('a.py', 'No references found.')
        self.assertIsNone(a.ask(*edit))

    def test_gate_language_does_not_apply(self):
        a = self.armed()
        a.put('d.ps1', 'x\n')
        a.put('e.md', 'x\n')
        temp = a.box.temp / 'f.py'
        temp.write_text('x = 1\n', encoding='utf-8')
        for call in (a.writing('new.py', 'x = 1\n'), a.editing('d.ps1', 'x', 'y'), a.editing(temp, 'x = 1', 'x = 2')):
            self.assertIsNone(a.ask(*call), call)
        self.assertNotIn('pyright', a.ask(*a.editing(next((doctor.REPO / 'tools/graphify').rglob('*.py')), 'x', 'y')) or '')
        if self.agent == 'codex':
            self.assertIsNone(a.ask(*a.patch(f'*** Delete File: {a.project / "a.py"}')))
            a.put('g.ts', 'let x = 1\n')
            both = a.patch(f'*** Update File: {a.project / "a.py"}', '@@', '-x = 1', '+x = 2', f'*** Update File: {a.project / "g.ts"}', '@@', '-let x = 1', '+let x = 2')
            said = a.ask(*both) or ''
            self.assertIn('`pyright', said)
            self.assertIn('`tsc', said)

    def test_gate_language_when_the_tool_is_missing(self):
        a = self.player()
        a.lookup()
        edit = a.editing('a.py', 'x = 1', 'x = 2')
        for _ in range(2):
            self.assertIsNone(a.ask(*edit))
        self.assertEqual(1, len(a.notices))
        self.assertIn('the tool pyright', a.notices[0])
        self.assertEqual([['pyright']] * 2, [row['absent'] for row in self.rows(a) if row.get('absent')])
        a.change()
        a.test()
        self.assertIsNone(a.stop(said=CLOSING))

    def test_gate_language_when_the_tool_does_not_start(self):
        a = self.armed()
        if self.agent == 'claude':
            a.asks('a.py', 'Error: spawn x ENOENT', False)
        edit = a.editing('a.py', 'x = 1', 'x = 2')
        self.assertIsNotNone(a.ask(*edit))
        a.finish(*a.shelling('pyright a.py'), 'Process exited with code 127\nbash: pyright: command not found', False)
        self.assertIsNone(a.ask(*edit))
        self.assertIn('pyright', a.notices[0])

    def test_gate_language_by_a_subagent(self):
        a = self.armed()
        with a.subagent():
            a.knows()
        self.assertIsNone(a.ask(*a.editing('a.py', 'x = 1', 'x = 2')))

    def test_stop_language(self):
        a = self.armed()
        a.change()
        a.test()
        self.assertRegex(a.stop(said=CLOSING) or '', r'Python[^\n]*a\.py[^\n]*pyright')
        self.assertEqual(['language'], self.left(a))
        for name, wanted, use in (('a.py', False, 'before'), ('a.py', False, 'after'), ('new.py', True, ''), ('d.ps1', False, ''), ('new.py', False, 'deleted')):
            a.stop(again=True)
            a.request()
            a.lookup()
            if use == 'before':
                a.knows()
            if use == 'deleted':
                (a.project / name).unlink()
            else:
                a.change(name, f'x = "{name}{use}"\n')
            a.test()
            if use == 'after':
                a.knows()
            self.assertEqual(wanted, 'pyright' in (a.stop(said=CLOSING) or ''), (name, use))

    def test_gate_pattern(self):
        a = self.armed()
        a.knows()
        for name in 'bcdef':
            a.put(f'{name}.py', 'v = foo(1)\nw = [foo(name)]\nu()\n')
            a.put(f'{name}.ps1', 'foo 1\n')
        rename = lambda name, old='v = foo(1)', new='v = bar(1)': a.ask(*a.editing(f'{name}.py', old, new))
        self.assertIsNone(rename('b'))
        self.assertIsNone(rename('b', 'w = [foo(name)]', 'w = [bar(name)]'))
        self.assertIsNone(rename('b'), 'the same edit again is the same place')
        for command in ('ast-grep --version', 'echo ast-grep'):
            a.runs(command)
            self.assertIn('ast-grep', rename('c') or '', command)
        self.assertEqual([['ast-grep']] * 2, [row['missing'] for row in self.rows(a) if 'missing' in row])
        self.assertIsNone(rename('c', new='v = other(1)'))
        for name in 'bcd':
            self.assertIsNone(rename(name, 'u()', 'u[]'))
            self.assertIsNone(a.ask(*a.editing(f'{name}.ps1', 'foo 1', 'bar 1')))
            if self.agent != 'codex':
                self.assertIsNone(a.ask_write(f'{name}.py', 'v = bar(1)\n'))
        a.runs("ast-grep run -p 'foo($A)' -l py .", ok=False)
        for name in 'cdef':
            self.assertIsNone(rename(name))
        self.settle(a)
        a.lookup()
        a.knows()
        self.assertIsNone(rename('b'))
        self.assertIsNone(rename('c'))
        self.assertIsNotNone(rename('d'), 'the next request counts again')

    def test_gate_pattern_when_the_tool_is_missing(self):
        a = self.player()
        a.lookup()
        for name in 'bcd':
            a.put(f'{name}.py', 'v = foo(1)\n')
            self.assertIsNone(a.ask(*a.editing(f'{name}.py', 'v = foo(1)', 'v = bar(1)')))
        self.assertIn('the tool ast-grep', a.notices[-1])

    def test_every_code_has_a_test(self):
        written = {code.lower().replace('-', '_') for code in doctor.codes()}
        names = [name.removeprefix('test_') for name in dir(self) if name.startswith('test_')]
        covered = {code for code in written if any(name.startswith(code) for name in names)} | {'safe_speed', 'live_match', 'live_trust'}
        self.assertEqual(written, covered)
        self.assertEqual(28, len(written))
        for name in names if self.agent == 'claude' else ():
            if re.match(r'(?:start|gate|guard|stop|safe|live)_', name):
                self.assertTrue(any(name.startswith(code) for code in written), name)


if __name__ == '__main__':
    unittest.main()
