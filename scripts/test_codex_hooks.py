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


class CodexTests(base.ClaudeTests):
    agent, kind, copied, hooks = 'codex', Player, ('codex_hooks.py', 'claude_hooks.py', 'rule_hooks.py'), 6
    here = tuple(('Bash', {'command': command}) for command in (
        'Get-Content C:/py/Lib/site-packages/requests/api.py', 'sed -n 1,40p node_modules/zod/index.js',
        f'rg x "{(doctor.REPO / "tools/graphify").as_posix()}"', 'gh repo clone a/b', 'gh search code x', "$r = Invoke-WebRequest https://example.com"))
    test_stop_test_waits_for_a_background_run = None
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
    agent, kind = 'codex', Player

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
                               ('PostToolUse', ('Bash', 'mcp__context7__query_docs', 'mcp__codex_apps__github_search', 'mcp__chrome__navigate_page'), ('view_image', 'mcp__canva__edit_design'))):
            for name in yes + no:
                self.assertEqual(name in yes, bool(re.search(codex_hooks.MATCHERS[event], name)), name)

    def test_long_output_does_not_stall(self):
        a = self.player()
        for text in ('a' * 400_000, '\n' * 200_000, 'a/' * 200_000):
            begun = time.perf_counter()
            a.finish('Bash', {'command': 'cat "$f"'}, text, True)
            self.assertLess(time.perf_counter() - begun, 3, text[:4])


if __name__ == '__main__':
    unittest.main()
