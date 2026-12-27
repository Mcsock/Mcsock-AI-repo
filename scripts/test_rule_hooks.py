from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import claude_hooks as lean
import codex_hooks
import hook_audit
import rule_hooks as rules


class RuleTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.project = self.home / 'my project'
        self.project.mkdir()
        self.log = self.home / 'session.jsonl'
        self.log.touch()

    def git(self, *args):
        return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *args], cwd=self.project, check=True, capture_output=True, text=True).stdout.strip()

    def put(self, name, text):
        (self.project / name).write_text(text, encoding='utf-8')

    def repo(self, *names):
        for name in names:
            self.put(name, 'x = 1\n')
        self.git('init', '-q')
        self.git('add', '.')
        if names:
            self.git('commit', '-qm', 'x')
        seen = patch.object(rules, 'scratch', lambda path: False)
        seen.start()
        self.addCleanup(seen.stop)

    def base(self):
        time.sleep(0.05)
        return lean.snapshot(self.project)

    def changed(self, base):
        return sorted(rules.changed_code(self.project, base, rules.work_state(self.project)))

    def test_what_counts_as_research(self):
        yes = (('WebFetch', {'url': 'https://a.b'}), ('mcp__plugin_context7_context7__query-docs', {'query': 'x'}), ('Agent', {'subagent_type': 'web-fetch'}),
               ('Bash', {'command': 'gh search repos hooks'}), ('Bash', {'command': 'cd x && yt-dlp --dump-json u'}), ('PowerShell', {'command': 'agent-reach read u'}),
               ('mcp__Claude_Browser__navigate', {'url': 'https://stackoverflow.com/q/1'}), ('Read', {'file_path': 'C:\\Python314\\Lib\\argparse.py'}),
               ('Read', {'file_path': 'C:\\u\\uv\\python\\cpython-3.13.18-windows-x86_64-none\\Lib\\argparse.py'}),
               ('Grep', {'pattern': 'x', 'path': '/usr/lib/python3.12/re/__init__.py'}), ('Read', {'file_path': 'D:/app/node_modules/zod/README.md'}))
        no = (('Read', {'file_path': 'C:/app/lib/a.py'}), ('Bash', {'command': 'echo gh search'}), ('Bash', {'command': 'agent-reach doctor'}),
              ('mcp__Claude_Browser__navigate', {'url': 'http://localhost:3000'}), ('Agent', {'subagent_type': 'Explore'}))
        for call in yes + no:
            self.assertEqual(call in yes, rules.does(*call, 'research'), call)

    def test_address_without_a_scheme_is_research(self):
        for url, counts in (('docs.python.org/3', True), ('localhost:3000', False), ('127.0.0.1:80', False), ('back', False)):
            self.assertEqual(counts, rules.does('mcp__Claude_Browser__navigate', {'url': url}, 'research'), url)

    def test_printed_library_source_is_research(self):
        for command, counts in (("python -c 'import inspect; from pathlib import Path; print(inspect.getsource(Path.read_text))'", True),
                                ('cd a; py -I -c "import inspect, json; print(inspect.getsourcelines(json))"', True),
                                ("grep -rn 'inspect.getsource(' .", False), ("python - <<'E'\nt = 'inspect.getsource(x)'\nE", False),
                                ("python -c 'import inspect, json; print(inspect.getsourcefile(json))'", False)):
            self.assertEqual(counts, rules.does('Bash', {'command': command}, 'research'), command)

    def test_comments_in_every_language(self):
        for name, text in (('a.ts', 'const a = 1 // c\n'), ('b.ts', 'const a = 1 /* c */\n'), ('a.go', 'x := 1 // c\n'), ('a.sql', '-- c\nselect 1;\n'),
                           ('a.lua', 'x = 1 -- c\n'), ('a.css', '/* c */\na{}\n'), ('a.html', '<!-- c -->\n<p></p>\n'), ('a.sh', 'x=1 # c\n'), ('a.yml', 'a: 1 # c\n'),
                           ('a.bat', 'REM c\n'), ('a.ps1', '<# c #>\n'), ('a.py', '\ufeffx = 2 # c\n'), ('b.py', 'x = (  # c\n'), ('c.py', 'def f():\n    "c"\n')):
            self.assertTrue(rules.comments(text, rules.language(Path(name))), name)
        for name, text in (('s.ts', 'const u = "http://x.dev/*"\n'), ('s.sh', 'echo "# no" ${#x}\n'), ('s.sql', "select '--no';\n"), ('s.yml', "a: '# no'\n"),
                           ('s.css', 'a{b:url(//x.dev)}\n'), ('s.ps1', '$p = "C:\\dir\\" + "#no"\n'), ('d.ts', 'x() // eslint-disable-line\n'),
                           ('Dockerfile', '# syntax=docker/dockerfile:1\nFROM a\n'), ('b.py', '#!/usr/bin/env python\nx = "# no"\ny = 1  # noqa: E501\n'),
                           ('c.py', '# /// script\n# dependencies = ["a"]\n# ///\nx = 1\n'), ('d.py', 'x = """\n# Title\n"""\n'), ('e.ps1', '#Requires -Version 5\n$a = 1\n')):
            self.assertFalse(rules.comments(text, rules.language(Path(name))), name)

    def test_what_counts_as_a_test(self):
        for command, tested in (('python -I -B -X utf8 scripts/test_a.py', True), ('pytest -q', True), ('pytest --collect-only', None), ('pytest --version', None),
                                ('pytest --co; pytest -q', True), ('npx jest --listTests', None), ('python -X utf8 scripts/hook_doctor.py', True),
                                ('python scripts/hook_doctor.py --quick', None), ('python scripts/hook_doctor.py "--quick"', None), ('python scripts/hook_doctor.py.bak', None),
                                ('python -m pip install pytest', None), ('uv run pip install pytest', None), ('python -m pytest -q', True), ('uv run --with x pytest', True),
                                ('coverage run -m pytest', True)):
            self.assertIs(tested, rules.test_result(command, 'fine'), command)

    def test_parallel_tests_count_when_every_suite_passes(self):
        command = ('P="python -I -B"\nfor i in 0 1 2; do $P scripts/test_rules.py > "$O/r$i" 2>&1 & done\n'
                   '$P scripts/test_agy_hooks.py > "$O/agy" 2>&1 &\nwait\ngrep -E "^(Ran|OK|FAILED)" "$O"/*')
        good = ''.join(f'C:/t/{name}:Ran 5 tests in 1s\nC:/t/{name}:OK\n' for name in ('r0', 'r1', 'r2', 'agy'))
        plain = 'Ran 5 tests in 1s\n\nOK\n'
        loop = 'for s in a b; do python scripts/test_$s.py > $s.txt 2>&1; done; grep OK *.txt'
        for line, text, wanted in (
                (command, good, True), (command, good.replace('C:/t/agy:OK\n', ''), None), (command, good[:good.index('C:/t/agy')], None),
                (command, good.replace('agy:OK', 'agy:FAILED (errors=1)'), False), (command, plain * 4, True), (command, plain * 3, None), (command, '', None),
                (command.replace('0 1 2', '$(seq 3)'), good, None), (command.replace('0 1 2', '{0..2}'), good, None),
                (loop, 'a.txt:OK\nb.txt:OK\n', True), (loop, 'a.txt:OK\n', None), (loop, 'a: Ran 5 tests in 1.2s OK \nb: Ran 5 tests in 1.2s OK \n', True), (loop, 'a: Ran 5 tests in 1.2s OK \nb: Ran 5 tests in 1.2s \n', None), ('$P = "python"; & $P scripts/test_a.py', '', True), ('& python scripts/test_a.py', '', True),
                ('pytest a & pytest b & wait', '3 passed in 1s\n2 passed in 1s\n', True), ('pytest a & pytest b & wait', '3 passed in 1s\n', None)):
            self.assertIs(wanted, rules.test_result(line, text), (line, text))

    def test_background_run_counts_when_it_ends(self):
        output = self.home / 'job.output'
        output.write_text('4 passed\n', encoding='utf-8')
        started = f'Command running in background with ID: b12. Output is being written to: {output}. You will be notified'
        stamp = datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
        call = [{'timestamp': stamp, 'message': {'content': [{'type': 'tool_use', 'id': 't1', 'name': 'Bash', 'input': {'command': 'pytest'}}]}},
                {'timestamp': stamp, 'message': {'content': [{'type': 'tool_result', 'tool_use_id': 't1', 'content': started}]}}]
        for code, wanted in ((None, []), (0, [True]), (1, [False])):
            note = [{'type': 'user', 'message': {'content': f'<task-id>b12</task-id> done (exit code {code})'}}] if code is not None else []
            self.log.write_text(''.join(json.dumps(row) + '\n' for row in call + note), encoding='utf-8')
            self.assertEqual(wanted, [found[-1] for found in rules.finished_calls(self.log, True)])

    def test_changes_that_git_shows(self):
        self.repo('a.py', 'b.py')
        self.put('a.py', 'x = 2\n')
        base = self.base()
        self.git('commit', '-qam', 'x')
        self.assertEqual([], self.changed(base))
        base = self.base()
        self.put('b.py', 'y = 2\n')
        self.git('commit', '-qam', 'x')
        self.assertEqual(['b.py'], self.changed(base))
        base = self.base()
        ready = self.home / 'ready.py'
        ready.write_text('x = 3\n', encoding='utf-8')
        os.utime(ready, (time.time() - 60,) * 2)
        shutil.copy2(ready, self.project / 'a.py')
        self.assertEqual(['a.py'], self.changed(base))

    def test_first_commit_is_seen(self):
        self.repo()
        base = self.base()
        self.put('a.py', 'x = 1\n')
        self.git('add', '.')
        self.git('commit', '-qm', 'x')
        self.assertEqual(['a.py'], self.changed(base))

    def test_moved_commits_are_not_changes(self):
        self.repo('a.py')
        self.git('branch', 'trunk')
        self.put('a.py', 'x = 5\n')
        self.git('commit', '-qam', 'y')
        work = self.git('rev-parse', 'HEAD')
        os.utime(self.project / 'a.py', (time.time() - 60,) * 2)
        base = self.base()
        self.git('checkout', '-q', 'trunk')
        self.git('cherry-pick', work)
        self.assertEqual([], self.changed(base))
        os.utime(self.project / 'a.py', (time.time() - 60,) * 2)
        base = self.base()
        self.git('reset', '-q', '--soft', 'HEAD~1')
        self.assertEqual([], self.changed(base))

    def test_every_pattern_is_fast(self):
        anchored = 'BARE_ADDRESS', 'NOT_A_RUN', 'HARMLESS'
        texts = ('a' * 30_000, '\n' * 30_000, ' ' * 3_000, 'python ' + '-X ' * 40 + 'x.py', 'cat ' * 2_000, 'python ' + '-X a ' * 40 + 'x', 'git "' * 2_000, "@'\n" * 2_000, '> "' * 2_000)
        for name, pattern in [*vars(rules).items(), *vars(codex_hooks).items()]:
            for text in texts if isinstance(pattern, re.Pattern) else ():
                begin = time.perf_counter()
                (pattern.match if name in anchored else pattern.search)(text)
                self.assertLess(time.perf_counter() - begin, 1, (name, text[:20]))

    def test_log_hides_secrets(self):
        for text, secret in (('curl -H "Authorization: Bearer abc.def" https://x.io', 'abc.def'), ('X_API_KEY=hunter22 python a.py', 'hunter22'),
                             ("$env:DB_PASSWORD = 'hun ter'; ls", 'hun ter'), ('git clone https://me:hunter22@x.io/a', 'hunter22'),
                             ('curl "https://x.io/a?key=hunter22&b=1"', 'hunter22'), ('echo ghp_abcdefghijklmnop1234', 'ghp_abc'),
                             ("cat > a <<'E'\nhunter22\nE\nls", 'hunter22'), ('curl -u me:hunter22 https://x.io', 'hunter22'),
                             ('tool --password hunter22 go', 'hunter22'), ("cat > a <<'E'\nhunter22", 'hunter22'),
                             ('git clone https://me:hunter22@x.io/r.git?a=1', 'hunter22'), ('curl -H "Authorization: Token hunter22" https://x.io', 'hunter22'),
                             ('curl -H "Cookie: a=1; sid=hunter22" https://x.io', 'hunter22'), ('curl --user=me:hunter22 https://x.io', 'hunter22'),
                             ('docker login -u me -p hunter22 x.io', 'hunter22'), ('echo hunter22 | docker login -u me --password-stdin x.io', 'hunter22'),
                             ('npm config set //registry.npmjs.org/:_auth=hunter22', 'hunter22'), ('export DB_PASS=hunter22', 'hunter22'),
                             ("$env:TOKEN = 'hunter22'", 'hunter22'), ("$env:DB = 'Server=db;Pwd=hunter22;'", 'hunter22'), ('mysql -u me -phunter22 db', 'hunter22'),
                             ("$env:AZURE_STORAGE_CONNECTION_STRING='AccountKey=hunter22;'", 'hunter22'), ('aws configure set aws_secret_access_key hunter22', 'hunter22'),
                             ("ConvertTo-SecureString 'hunter22' -AsPlainText", 'hunter22'), ('gh secret set NAME --body hunter22', 'hunter22'),
                             ('psql "postgres://me:hunter22@x.io/db"', 'hunter22'), ("Set-Content a.txt @'\nhunter22\n'@", 'hunter22'), ('tool --api-key=hunter22', 'hunter22'), ('redis-cli -h x.io -a hunter22 ping', 'hunter22'),
                             ('curl -H "Authorization:Bearer hunter22" https://x.io', 'hunter22'), ('curl --user-agent demo -u me:hunter22 https://x.io', 'hunter22'),
                             ('curl -H "Accept: a; b" -u me:hunter22 https://x.io', 'hunter22'), ('cat <<EOF\n  EOF\nhunter22\nEOF', 'hunter22'),
                             ('cat <<-EOF\n\t  EOF\nhunter22\n\tEOF', 'hunter22')):
            self.assertNotIn(secret, rules.hide(text), text)
        for text in ('pytest -q tests/test_token.py', 'python -u run.py', 'git push -u upstream main', 'git add -u src/', 'rg "token" src/', 'git credential fill',
                     'docker run -p 8080:80 web', 'git log --author=me', 'npm run test -- --max-tokens 5', 'mkdir -p a/b'):
            self.assertEqual(text, rules.hide(text))
        begin = time.perf_counter()
        for text in ('cat <<' + 'A' * 100 + '\n' + '\n' * 7900 + 'A' * 100 + '\n', "<<'E'\n" * 5000, 'curl -u ' * 9000, 'token' * 9000, 'pwd_' * 500, 'pass-' * 400, 'curl "' * 400):
            rules.hide(text)
            rules.HEREDOC.sub('', text[:8000])
        self.assertLess(time.perf_counter() - begin, 2)
        self.assertEqual("cat > a <<'E'\n\nls", rules.hide("cat > a <<'E'\nsome text\nE\n\nls"))

    def test_escaped_heredoc_stays_out_of_the_log(self):
        for start in ('<<\\EOF', '<<-\\EOF', '<< \\EOF'):
            self.assertNotIn('hunter22', rules.hide(f'cat > a.md {start}\nhunter22\nEOF\nls'))

    def test_crash_is_logged_and_logging_never_breaks_a_hook(self):
        folder = self.home / 'log'
        with patch.object(rules, 'LOG', folder):
            with self.assertRaises(ZeroDivisionError):
                rules.logged('claude', 'Stop', {'session_id': 's'}, lambda: 1 / 0)
            rows = [json.loads(line) for line in next(folder.glob('*')).read_text(encoding='utf-8').splitlines()]
            self.assertIn('ZeroDivisionError', rows[1]['error'])
        with patch.object(rules, 'LOG', self.log):
            self.assertEqual('x', rules.logged('claude', 'Stop', {'session_id': 's'}, lambda: 'x'))

    def test_parallel_hooks_lose_no_line(self):
        code = ('import sys; sys.path.insert(0, sys.argv[1]); import rule_hooks\n'
                'for number in range(60): rule_hooks.append(rule_hooks.Path(sys.argv[2]), {"id": number, "x": "y" * 300})')
        target = self.home / 'log.jsonl'
        jobs = [subprocess.Popen([sys.executable, '-c', code, str(HERE), str(target)]) for _ in range(5)]
        self.assertEqual([0] * 5, [job.wait() for job in jobs])
        lines = [line for file in self.home.glob('log*.jsonl') for line in file.read_text(encoding='utf-8').splitlines()]
        self.assertEqual(300, len([json.loads(line) for line in lines]))

    def suspects(self, *rows):
        base = {'agent': 'codex', 'session': 's', 'event': 'PreToolUse', 'cwd': str(self.project), 'end': 1, 'decision': 'passed'}
        found = [{**base, 'id': str(number), 't': number, **row} for number, row in enumerate(rows)]
        return [kind for _, kind, _ in [*hook_audit.suspects(found), *hook_audit.unhooked(found)]]

    def test_audit_lists_what_slipped(self):
        edit, after = {'call': 'c2', 'tool': 'apply_patch', 'code': ['a.py']}, {'event': 'PostToolUse', 'tool': 'apply_patch', 'call': 'c2', 'ok': True}
        blind, held = {'event': 'Stop', 'git': 'no snapshot'}, {'event': 'Stop', 'dropped': 'reminded before', 'left': ['tests']}
        refused = {'decision': 'refused', 'rule': 'research'}
        for rows, wanted in (((edit, after), []), ((after,), ['NOHOOK']), ((edit, blind), ['NOBASE']), ((edit, {**blind, 'git': 'ok'}), []), ((held,), ['OPEN']),
                             ((refused,) * 3, ['LOOP']), (({'error': 'KeyError x'},), ['CRASH']), (({'blind': 'x'},), ['BLIND']), (({'ms': 4000},), ['SLOW'])):
            self.assertEqual(wanted, self.suspects(*rows), rows)
        cut = {'id': 'c', 't': 0, 'agent': 'agy', 'session': 's', 'event': 'Stop'}
        self.assertEqual(['CUT'], [kind for _, kind, _ in hook_audit.suspects([cut])])

    def test_audit_survives_damaged_rows(self):
        folder = self.home / 'log'
        folder.mkdir()
        now = int(time.time() * 1000)
        good = {'id': 'g', 't': now, 'event': 'PreToolUse', 'agent': 'claude', 'session': 's', 'cwd': str(self.project), 'action': 'a\u2028b', 'transcript': str(self.log)}
        self.log.write_text(json.dumps({'message': {'content': [None, {'type': 'tool_use', 'name': 'Bash'}, {'type': 'tool_use', 'name': 'Edit', 'id': 5}]}}) + '\n', encoding='utf-8')
        bad = [{'id': 'b', 't': now, 'end': 1}, {**good, 'id': 'c', 't': None}, {**good, 'id': 'd', 'ms': '125'}, {**good, 'id': 'e', 'cwd': 42}, {**good, 'id': 'f', 'code': 5},
               {**good, 'id': 'h', 'event': 'Stop', 'end': 1, 'files': [None]}, {**good, 'id': 'i', 'session': ['s']}, [1], 'x']
        (folder / 'a.jsonl').write_text('\n'.join(json.dumps(item, ensure_ascii=False) for item in (good, *bad)) + '\n', encoding='utf-8')
        with patch.object(rules, 'LOG', folder):
            rows, broken = hook_audit.load(1, '')
            hook_audit.main(1)
        self.assertEqual((['g'], 9), ([item['id'] for item in rows], broken))
        self.assertEqual([], list(hook_audit.unhooked(rows)))


if __name__ == '__main__':
    unittest.main()
