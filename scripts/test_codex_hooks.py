import json
from pathlib import Path
import re
import sys
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import codex_hooks
import hook_doctor as doctor
import test_claude_hooks as base


class Player(base.Steps, doctor.Codex):
    def agent(self, kind):
        return self.fire('SubagentStart', kind, self.data('SubagentStart', agent_id='a1', agent_type=kind))

    def editing(self, name, old, new):
        return 'apply_patch', {'command': f'*** Begin Patch\n*** Update File: {self.project / name}\n@@\n-{old}\n+{new}\n*** End Patch'}

    def load(self, skill=base.STE, ok=True):
        text = self.skill(skill).read_bytes().decode('cp1252', 'replace')
        self.finish('Bash', {'command': f'Get-Content "{self.skill(skill)}"'}, text if ok else f'Exit code: 1\n{text}', ok)

    def skim(self, skill=base.STE):
        text = self.skill(skill).read_text(encoding='utf-8')
        self.finish('Bash', {'command': f'Get-Content "{self.skill(skill)}"'}, f'{text[:len(text) // 3]}…900 tokens truncated…{text[-len(text) // 3:]}', True)


class CodexTests(base.ClaudeTests):
    agent, kind, copied, hooks = 'codex', Player, ('codex_hooks.py', 'claude_hooks.py', 'rule_hooks.py'), 6
    here = tuple(('Bash', {'command': command}) for command in (
        'Get-Content C:/py/Lib/site-packages/requests/api.py', 'sed -n 1,40p node_modules/zod/index.js',
        f'rg x "{(doctor.REPO / "tools/graphify").as_posix()}"', 'gh repo clone a/b', 'gh search code x', "$r = Invoke-WebRequest https://example.com"))
    test_stop_test_waits_for_a_background_run = None
    test_gate_ste_after_the_command_of_the_owner = None
    test_gate_icm_after_the_command_of_the_owner = None
    test_gate_named_after_the_command_of_the_owner = None
    test_start_named_after_the_command_of_the_owner = None
    test_safe_install_replaces_the_older_set = None

    def test_safe_install(self):
        doctor.safe_install(self.agent, self.root / 'install')
        box = doctor.Box(self.agent, self.root / 'broken')
        box.config.write_text('{broken', encoding='utf-8')
        self.assertRaises(AssertionError, box.setup, 'install')
        self.assertEqual('{broken', box.config.read_text(encoding='utf-8'))

    def test_guard_upstream_before_the_edit(self):
        a = self.player()
        a.lookup()
        for shelf in ('skills', 'design', 'mcp-servers', 'tools'):
            folder = next(path for path in sorted((doctor.REPO / shelf).iterdir()) if path.is_dir() and path.name[0] not in '._')
            for name in ('doctor/a.py', 'doctor/note.md'):
                self.assertIn('upstream', a.ask_write(folder / name, 'x\n') or '', folder)
        self.assertIsNone(a.ask_write(doctor.REPO / 'tools/CONTEXT.md', 'x\n'))

    def test_guard_upstream_with_its_own_git_folder(self):
        a = self.own_repo()
        main = a.project
        a.project = main / 'skills/vendor'
        a.git()
        for a.project in (main, main / 'skills/vendor'):
            for name in ('tool.py', 'docs/new.md'):
                self.assertIn('upstream', a.ask_write(main / 'skills/vendor' / name, 'x\n') or '', name)

    def test_gate_research_by_a_subagent(self):
        a = self.player()
        plain = a.data
        a.data = lambda event, **more: plain(event, agent_id='a1', **more)
        a.lookup()
        a.data = plain
        self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))

    def test_gate_research_in_another_session(self):
        a, b = self.player(), self.kind(self.box, 'other-session')
        a.lookup()
        self.assertIsNotNone(b.ask_write('b.py', 'x = 1\n'))


class CodexOnlyTests(unittest.TestCase):
    setUpClass, make, player = classmethod(CodexTests.setUpClass.__func__), classmethod(CodexTests.make.__func__), CodexTests.player
    agent, kind, writer = 'codex', Player, CodexTests.writer

    def test_gate_pattern_in_one_patch(self):
        box = self.make('patch')
        doctor.arm(box)
        a = self.player(box)
        a.lookup()
        a.knows()
        places = [line for name in 'abc' for line in (f' def {name}():', '-    foo(1)', '+    bar(1)')]
        a.put('a.py', ''.join(f'def {name}():\n    foo(1)\n' for name in 'abc'))
        head = f'*** Update File: {a.project / "a.py"}'
        self.assertIsNone(a.ask(*a.patch(head, '@@', *places[:6])))
        self.assertIn('ast-grep', a.ask(*a.patch(head, '@@', *places)) or '')
        self.assertIsNone(a.ask(*a.patch(f'*** Add File: {a.project / "z.py"}', *[f'+{line[1:]}' for line in places])))

    def test_hosted_search_in_the_transcript(self):
        a = self.player()
        found = {'type': 'Extension', 'kind': 'web.search', 'results': [{'url': base.LINK}]}
        a.item(**{**found, 'results': []})
        a.row('response_item', type='message', content=[{'text': json.dumps({'type': 'item_completed', 'item': found})}])
        self.assertIsNotNone(a.ask_write('b.py', 'x = 1\n'))
        a.item(**found)
        self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))
        a.stop()
        a.request('go on')
        self.assertIsNotNone(a.ask_write('b.py', 'x = 1\n'))
        a.say(f'Nguồn cũ: {base.LINK}')
        self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))

    def test_unknown_search_record_does_not_block(self):
        a = self.player()
        a.item(type='WebSearchV2', hits=1)
        self.assertIsNone(a.ask_write('b.py', 'x = 1\n'))

    def test_every_file_of_a_patch_is_checked(self):
        a = self.player()
        folder = (doctor.REPO / 'tools/ponytail').as_posix()
        for header, word in (('*** Add File: notes.md\n+x\n*** Update File: b.py\n@@\n-x\n+y', 'Nguồn cũ'), ('*** Update File: notes.md\n*** Move to: b.py\n@@\n-x\n+y', 'Nguồn cũ'),
                             (f'*** Delete File: {folder}/a.md', 'upstream'), (f'*** Update File: a.md\r\n*** Move to: {folder}/a.md', 'upstream')):
            self.assertIn(word, a.ask('apply_patch', {'command': f'*** Begin Patch\n{header}\n*** End Patch'}) or '', header)

    def test_one_refusal_names_research_and_the_skill(self):
        a = self.writer()
        patch = '*** Begin Patch\n*** Add File: b.py\n+x = 1\n*** Add File: new.md\n+New text.\n*** End Patch'
        said = a.ask('apply_patch', {'command': patch})
        for word in ('Nguồn cũ', base.STE):
            self.assertIn(word, said)
        a.lookup()
        said = a.ask('apply_patch', {'command': patch})
        self.assertNotIn('Nguồn cũ', said)
        self.assertIn(base.STE, said)
        a.load()
        self.assertIsNone(a.ask('apply_patch', {'command': patch}))

    def test_one_refusal_names_research_and_the_two_skills(self):
        a = self.writer(skills=(base.ICM, base.STE))
        patch = {'command': '*** Begin Patch\n*** Add File: b.py\n+x = 1\n*** Add File: docs/new.md\n+New text.\n*** End Patch'}
        said = a.ask('apply_patch', patch)
        for word in ('Nguồn cũ', a.skill(base.ICM).as_posix(), a.skill(base.STE).as_posix()):
            self.assertIn(word, said)
        a.lookup()
        said = a.ask('apply_patch', patch)
        self.assertNotIn('Nguồn cũ', said)
        a.finish('Bash', {'command': 'Get-Content the two skills'}, '\n'.join(a.skill(skill).read_text(encoding='utf-8') for skill in (base.ICM, base.STE)), True)
        self.assertIsNone(a.ask('apply_patch', patch))

    def test_a_patch_that_removes_a_structure_file(self):
        a = self.writer(skills=(base.ICM,))
        a.put('docs/CONTEXT.md', 'x\n')
        for body, passes in (('*** Delete File: docs/CONTEXT.md', True), ('*** Update File: docs/CONTEXT.md\n*** Move to: notes.md', True),
                             ('*** Update File: a.md\n*** Move to: docs/a.md', False), ('*** Delete File: docs/CONTEXT.md\n*** Add File: docs/b.md\n+x', False)):
            said = a.ask('apply_patch', {'command': f'*** Begin Patch\n{body}\n*** End Patch'})
            self.assertEqual(passes, said is None, body)

    def test_a_patch_that_moves_a_document_adds_no_text(self):
        a = self.writer()
        for body, passes in (('', True), ('@@\n one\n-two\n', True), ('@@\n one\n-two\n+three\n', False)):
            said = a.ask('apply_patch', {'command': f'*** Begin Patch\n*** Update File: a.md\n*** Move to: docs/a.md\n{body}*** End Patch'})
            self.assertEqual(passes, said is None, body)

    def test_results(self):
        for response, ok in ((None, False), ('Process exited with code 1\nx', False), ('Exit code: 0\nx', True), ('fine', True), ('failed to apply', False),
                             ({'exit_code': 1}, False), ({'metadata': {'exit_code': 0}}, True), ({'isError': True}, False), ({'session_id': 5, 'output': 'x'}, False),
                             ({'output': 'Process exited with code 2'}, False), ([{'text': 'Exit code: 3'}], False), ('{"exit_code": 0, "output": "x"}', True)):
            self.assertEqual(ok, codex_hooks.success(response), response)

    def test_failed_search_is_not_research(self):
        a = self.player()
        for output in ('error connecting to api.github.com', "gh : The term 'gh' is not recognized as the name of a cmdlet", 'gh: Not Found (HTTP 404)'):
            a.finish('Bash', {'command': 'gh search code x'}, output, True)
        self.assertIsNotNone(a.ask_write('b.py', 'x = 1\n'))

    def test_evidence_hides_secrets(self):
        a = self.player()
        a.finish('Bash', {'command': 'curl -H "Authorization: Bearer abcdef123456" https://example.com'}, 'x', True)
        kept = [path.read_text(encoding='utf-8') for path in (self.box.config.parent / 'mcsock-hooks/state').glob('*.jsonl')]
        self.assertTrue(any('https://example.com' in text for text in kept))
        self.assertNotIn('abcdef123456', ''.join(kept))

    def test_matchers(self):
        for event, yes, no in (('PreToolUse', ('apply_patch',), ('Bash', 'apply_patch_x')),
                               ('PostToolUse', ('Bash', 'mcp__context7__query_docs', 'mcp__canva__edit_design'), ('view_image', 'Bash_x'))):
            for name in yes + no:
                self.assertEqual(name in yes, bool(re.search(codex_hooks.MATCHERS[event], name)), name)

    def test_long_output_does_not_stall(self):
        a = self.player()
        for text in ('a' * 400_000, '\n' * 200_000, ' ' * 400_000, '1' * 400_000, 'a/' * 200_000):
            begun = time.perf_counter()
            a.finish('Bash', {'command': 'cat "$f"'}, text, True)
            self.assertLess(time.perf_counter() - begun, 3, text[:4])


if __name__ == '__main__':
    unittest.main()
