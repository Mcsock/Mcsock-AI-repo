import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name('rule_hooks.py')
REPO = SCRIPT.parent.parent


def row(name, **given):
    return {'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'name': name, 'input': given}]}}


def lines(items, error=False):
    out = []
    for number, item in enumerate(json.loads(json.dumps(items))):
        out.append(item)
        if item['type'] == 'assistant':
            item['message']['content'][0]['id'] = f'toolu_{number}'
            result = {'type': 'tool_result', 'tool_use_id': f'toolu_{number}', 'content': 'x', 'is_error': error}
            out.append({'type': 'user', 'message': {'content': [result]}})
    return ''.join(json.dumps(item) + '\n' for item in out)


READY = (row('Skill', skill='karpathy-guidelines'), row('Skill', skill='ponytail'), row('WebSearch', query='x'))


class HookTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=Path.home())
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.project = self.home / 'my project'
        self.project.mkdir()
        for name in ('karpathy-guidelines', 'icm-architect', 'ponytail', 'graphify'):
            folder = self.home / '.claude/skills' / name
            folder.mkdir(parents=True)
            (folder / 'SKILL.md').write_text('x', encoding='utf-8')
        cli = self.home / '.local/bin/graphify.cmd'
        cli.parent.mkdir(parents=True)
        cli.touch()
        self.path = os.pathsep.join(folder for folder in os.environ['PATH'].split(os.pathsep)
                                    if not shutil.which('graphify', path=folder))
        self.log = self.home / 'session.jsonl'
        self.write_log()

    def write_log(self, *rows, error=False):
        self.log.write_text(lines(rows, error), encoding='utf-8')

    def run_script(self, *args, data=None):
        env = {**os.environ, 'USERPROFILE': str(self.home), 'HOME': str(self.home), 'PATH': self.path}
        return subprocess.run([sys.executable, str(SCRIPT), *args], input=json.dumps(data or {}), text=True,
                              encoding='utf-8', capture_output=True, env=env)

    def hook(self, mode, **data):
        base = {'session_id': 's1', 'transcript_path': str(self.log), 'cwd': str(self.project)}
        result = self.run_script(mode, data={**base, **data})
        self.assertEqual((0, ''), (result.returncode, result.stderr))
        return json.loads(result.stdout) if result.stdout else None

    def pre(self, tool, cwd=None, extra=None, **given):
        out = self.hook('pre', tool_name=tool, tool_input=given, cwd=str(cwd or self.project), **(extra or {}))
        if out is None:
            return None
        self.assertEqual('deny', out['hookSpecificOutput']['permissionDecision'])
        return out['hookSpecificOutput']['permissionDecisionReason']

    def load_skill(self):
        self.write_log(*READY)

    def test_code_edit_needs_skill(self):
        given = {'file_path': str(self.project / 'a.py'), 'content': 'x = 1\n'}
        reason = self.pre('Write', **given)
        for need in ('karpathy-guidelines', 'ponytail', 'GitHub'):
            self.assertIn(need, reason)
        self.assertNotIn('graphify', reason)
        self.write_log(*READY[:2])
        reason = self.pre('Write', **given)
        self.assertIn('GitHub', reason)
        self.assertNotIn('ponytail', reason)
        self.load_skill()
        self.assertIsNone(self.pre('Write', **given))
        self.write_log()
        self.assertIsNone(self.pre('Write', **given))

    def test_skill_can_be_read_or_typed(self):
        given = {'file_path': str(self.project / 'a.py'), 'content': 'x = 1\n'}
        typed = {'type': 'user', 'message': {'content': '<command-name>/karpathy-guidelines</command-name>'}}
        read = row('Read', file_path='C:\\u\\.claude\\skills\\karpathy-guidelines\\SKILL.md')
        for number, item in enumerate((typed, read)):
            self.write_log(item, *READY[1:])
            self.assertIsNone(self.pre('Write', extra={'session_id': f'n{number}'}, **given))

    def test_repeated_refusal_is_short(self):
        given = {'file_path': str(self.project / 'a.py'), 'content': 'x = 1\n'}
        full, short = self.pre('Write', **given), self.pre('Write', **given)
        self.assertLess(len(short), 200)
        for need in ('karpathy-guidelines', 'ponytail', 'research'):
            self.assertIn(need, short)
        self.assertEqual(full, self.pre('Write', extra={'session_id': 'other'}, **given))

    def test_failed_steps_do_not_count(self):
        given = {'file_path': str(self.project / 'a.py'), 'content': 'x = 1\n'}
        self.write_log(*READY, error=True)
        reason = self.pre('Write', **given)
        for need in ('karpathy-guidelines', 'ponytail', 'GitHub'):
            self.assertIn(need, reason)

    def test_mention_of_skill_is_not_a_load(self):
        self.write_log({'type': 'user', 'message': {'content': 'use karpathy-guidelines'}},
                       row('Bash', command='ls karpathy-guidelines/SKILL.md'))
        self.assertIsNotNone(self.pre('Write', file_path=str(self.project / 'a.py'), content='x = 1\n'))

    def test_missing_skill_or_log_never_blocks(self):
        given = {'file_path': str(self.project / 'a.py'), 'content': 'x = 1\n'}
        self.assertIsNone(self.pre('Write', extra={'transcript_path': str(self.home / 'none')}, **given))
        shutil.rmtree(self.home / '.claude/skills')
        self.write_log(READY[2])
        self.assertIsNone(self.pre('Write', **given))

    def test_subagent_uses_its_own_log(self):
        self.load_skill()
        given = {'file_path': str(self.project / 'a.py'), 'content': 'x = 1\n'}
        folder = self.home / 'session/subagents'
        folder.mkdir(parents=True)
        (folder / 'agent-a1.jsonl').write_text('', encoding='utf-8')
        self.assertIsNotNone(self.pre('Write', extra={'agent_id': 'a1'}, **given))

    def test_subagent_may_use_research_of_parent(self):
        self.write_log(READY[2])
        folder = self.home / 'session/subagents'
        folder.mkdir(parents=True)
        (folder / 'agent-a1.jsonl').write_text(lines(READY[:2]), encoding='utf-8')
        self.assertIsNone(self.pre('Write', extra={'agent_id': 'a1'}, file_path=str(self.project / 'a.py'), content='x = 1'))

    def test_what_counts_as_research(self):
        given = {'file_path': str(self.project / 'a.py'), 'content': 'x = 1\n'}
        yes = (row('WebFetch', url='https://a.b'), row('mcp__plugin_context7_context7__query-docs', query='x'),
               row('Agent', subagent_type='web-fetch', prompt='x'), row('Bash', command='gh search repos hooks'),
               row('Bash', command='cd x && yt-dlp --dump-json u'), row('PowerShell', command='agent-reach read u'),
               row('mcp__Claude_Browser__navigate', url='https://stackoverflow.com/q/1'),
               row('Read', file_path='C:\\Python314\\Lib\\argparse.py'),
               row('Read', file_path='C:\\u\\uv\\python\\cpython-3.13.18-windows-x86_64-none\\Lib\\argparse.py'),
               row('Grep', pattern='x', path='/usr/lib/python3.12/re/__init__.py'),
               row('Read', file_path='D:/app/node_modules/zod/README.md'))
        no = (row('Read', file_path='C:/app/lib/a.py'), row('Bash', command='echo gh search'), row('Bash', command='agent-reach doctor'),
              row('mcp__Claude_Browser__navigate', url='http://localhost:3000'), row('Agent', subagent_type='Explore'))
        for number, item in enumerate(yes + no):
            self.write_log(*READY[:2], item)
            reason = self.pre('Write', extra={'session_id': f'r{number}'}, **given)
            self.assertEqual(item in no, reason is not None, item)

    def make_large(self, count):
        for number in range(count):
            (self.project / f'm{number}.py').write_text('', encoding='utf-8')
        subprocess.run(['git', 'init', '-q'], cwd=self.project, check=True)
        subprocess.run(['git', 'add', '.'], cwd=self.project, check=True, capture_output=True)

    def test_large_project_needs_graphify(self):
        self.load_skill()
        self.make_large(50)
        given = {'file_path': str(self.project / 'a.py'), 'content': 'x = 1\n'}
        self.assertIn('graphify update .', self.pre('Write', **given))
        (self.project / 'graphify-out').mkdir()
        (self.project / 'graphify-out/graph.json').write_text('{}', encoding='utf-8')
        self.assertNotIn('graphify update .', self.pre('Write', **given))
        self.write_log(*READY, row('Bash', command='graphify update .'))
        self.assertIsNotNone(self.pre('Write', **given))
        self.write_log(*READY, row('Bash', command='graphify query "where is x"'))
        self.assertIsNone(self.pre('Write', **given))
        self.assertIn('graphify query', self.hook('start', source='startup')['hookSpecificOutput']['additionalContext'])

    def test_large_project_without_git(self):
        self.load_skill()
        given = {'file_path': str(self.project / 'src/a.py'), 'content': 'x = 1\n'}
        (self.project / 'README.md').write_text('x', encoding='utf-8')
        (self.project / '.gitignore').write_text('profile/\n', encoding='utf-8')
        for folder in ('profile', 'node_modules', 'src'):
            (self.project / folder).mkdir()
        for folder in ('profile', 'node_modules'):
            (self.project / folder / 'big.js').write_text('x\n' * 30_000, encoding='utf-8')
        self.assertIsNone(self.pre('Write', **given))
        (self.project / 'src/big.py').write_text('x\n' * 5_000, encoding='utf-8')
        self.assertIn('graphify update .', self.pre('Write', extra={'session_id': 'lines'}, **given))
        self.assertFalse((self.project / '.git').exists())
        empty = self.home / '.local/state/mcsock-agent/hooks/empty.git'
        os.utime(empty, (0, 0))
        self.assertIsNotNone(self.hook('start', source='startup'))
        self.assertTrue(empty.is_dir())

    def test_small_project_with_a_graph_uses_it(self):
        self.load_skill()
        (self.project / 'graphify-out').mkdir()
        (self.project / 'graphify-out/graph.json').write_text('{}', encoding='utf-8')
        self.assertIn('graphify query', self.pre('Write', file_path=str(self.project / 'a.py'), content='x = 1'))

    def test_missing_graphify_command_never_blocks(self):
        (self.project / 'graphify-out').mkdir()
        (self.project / 'graphify-out/graph.json').write_text('{}', encoding='utf-8')
        given = {'file_path': str(self.project / 'a.py'), 'content': 'x = 1'}
        self.load_skill()
        self.assertIn('graphify query', self.pre('Write', **given))
        (self.home / '.local/bin/graphify.cmd').unlink()
        self.assertIsNone(self.pre('Write', **given))
        note = self.hook('start', source='startup')['hookSpecificOutput']['additionalContext']
        self.assertIn('graphify command is not installed', note)
        self.assertNotIn('graphify query', note)

    def test_small_project_skips_graphify(self):
        self.load_skill()
        self.make_large(49)
        self.assertIsNone(self.pre('Write', file_path=str(self.project / 'a.py'), content='x = 1\n'))
        self.assertNotIn('graphify', self.hook('start', source='startup')['hookSpecificOutput']['additionalContext'])

    def test_spec_kit_is_remembered(self):
        self.load_skill()
        given = {'file_path': str(self.project / 'src/a.py'), 'content': 'x = 1\n'}
        (self.project / '.specify').mkdir()
        self.assertIsNone(self.pre('Write', **given))
        feature = self.project / 'specs/001-login'
        feature.mkdir(parents=True)
        tasks = feature / 'tasks.md'
        tasks.write_text('- [X] T1\n- [ ] T2\n', encoding='utf-8')
        (self.project / '.specify/feature.json').write_text('{"feature_directory": "specs/001-login"}', encoding='utf-8')
        self.assertIn('001-login', self.hook('start', source='startup')['hookSpecificOutput']['additionalContext'])
        self.assertIn('001-login', self.pre('Write', **given))
        self.assertIsNone(self.hook('stop'))
        self.write_log(*READY, row('Read', file_path=str(tasks)))
        self.assertIsNone(self.pre('Write', **given))
        os.utime(tasks, (1, 1))
        self.assertIn('tasks.md', self.hook('stop')['reason'])
        self.assertIsNone(self.hook('stop'))
        self.assertIsNone(self.pre('Write', **given))
        tasks.write_text('- [X] T1\n- [X] T2\n', encoding='utf-8')
        self.assertIsNone(self.hook('stop'))

    def test_spec_kit_command_counts(self):
        self.write_log(*READY, {'type': 'user', 'message': {'content': '<command-name>/speckit.implement</command-name>'}})
        (self.project / '.specify').mkdir()
        (self.project / 'specs/002-pay').mkdir(parents=True)
        given = {'file_path': str(self.project / 'a.py'), 'content': 'x = 1\n'}
        self.assertIsNone(self.pre('Write', **given))
        self.load_skill()
        self.assertIn('002-pay', self.pre('Write', extra={'session_id': 's2'}, **given))

    def test_shell_edits(self):
        for command in ('sed -i s/a/b/ src/a.py', "cat > a.py <<'E'\nx\nE", 'echo x | tee -a a.js',
                        "python - <<'E'\nfrom pathlib import Path\nPath('a.py').write_text('x')\nE",
                        "Set-Content -Path 'my dir/a.ps1' -Value x", "echo x > 'my dir/a.ts'"):
            self.assertIsNotNone(self.pre('Bash', command=command), command)
        for command in ('python a.py > out.txt', 'cat a.py', 'grep -n x a.py 2>/dev/null', 'git diff -- a.py',
                        'python -m unittest a.py 2>&1', 'echo x > notes.md'):
            self.assertIsNone(self.pre('Bash', command=command), command)

    def test_shell_paths_follow_cd_and_variables(self):
        temp = Path(tempfile.gettempdir()).as_posix()
        for command in (f'cd "{temp}"; cat > a.py <<\'E\'\nx\nE', f'S="{temp}"; cat > "$S/a.py" <<E\nx\nE',
                        f'S="{temp}"\ncd "$S" && echo x > a.py', 'cd /tmp; echo x > a.py', 'echo x > "$UNKNOWN/a.py"',
                        f'S="{temp}"; cat > "$S/a.py" <<\'E\'\nS = input()\nopen(S, "w").write("http://x.vn/a.html")\nE',
                        "cat > notes.md <<'E'\necho x > a.py\nE"):
            self.assertIsNone(self.pre('Bash', command=command), command)
        project = self.project.as_posix()
        self.assertIsNotNone(self.pre('Bash', command=f'cd "{temp}"; cd "{project}"; echo x > a.py'))
        self.assertIsNotNone(self.pre('Bash', command=f'P="{project}"; echo x > "$P/a.py"'))

    def test_script_that_names_upstream_file_passes(self):
        self.load_skill()
        command = "python - <<'E'\nopen('a.txt', 'w').write(open('tools/graphify/x.py').read())\nE"
        self.assertIsNone(self.pre('Bash', cwd=REPO, command=command))

    def test_docs_and_temp_files_pass(self):
        self.assertIsNone(self.pre('Write', file_path=str(self.project / 'a.md'), content='x'))
        self.assertIsNone(self.pre('Write', file_path=str(Path(tempfile.gettempdir()) / 'a.py'), content='x = 1'))

    def test_new_context_file_needs_icm(self):
        path = self.project / 'CONTEXT.md'
        self.assertIn('icm-architect', self.pre('Write', file_path=str(path), content='x'))
        path.write_text('x', encoding='utf-8')
        self.assertIsNone(self.pre('Write', file_path=str(path), content='y'))

    def test_upstream_folders(self):
        self.load_skill()
        self.assertIn('upstream', self.pre('Edit', file_path=str(REPO / 'tools/graphify/README.md'),
                                           old_string='a', new_string='b'))
        self.assertIn('upstream', self.pre('Bash', cwd=REPO, command='sed -i s/a/b/ tools/graphify/x.py'))
        self.assertIsNone(self.pre('Edit', file_path=str(REPO / 'tools/CONTEXT.md'), old_string='a', new_string='b'))

    def test_new_comments_are_refused_once(self):
        self.load_skill()
        path = self.project / 'a.py'
        given = {'file_path': str(path), 'content': 'x = 1  # one\n'}
        reason = self.pre('Write', **given)
        self.assertIn('# one', reason)
        self.assertIn('user asked', reason)
        self.assertIsNone(self.pre('Write', **given))
        self.assertIsNotNone(self.pre('Write', file_path=str(path), content='def f():\n    """Doc."""\n'))
        self.assertIsNotNone(self.pre('Write', file_path=str(self.project / 'a.ts'), content='// note\nlet a = 1\n'))

    def test_allowed_comments(self):
        self.load_skill()
        path = self.project / 'a.py'
        path.write_text('# old\nx = 1\n', encoding='utf-8')
        self.assertIsNone(self.pre('Edit', file_path=str(path), old_string='x = 1', new_string='x = 2'))
        for name, content in (('b.py', '#!/usr/bin/env python\nx = "# no"\ny = 1  # noqa: E501\n'),
                              ('c.py', '# /// script\n# dependencies = ["a"]\n# ///\nx = 1\n'),
                              ('d.py', 'x = """\n# Title\n"""\n'), ('e.ps1', '#Requires -Version 5\n$a = 1\n'),
                              ('f.ts', '// @ts-expect-error\nlet a = "http://x"\n')):
            self.assertIsNone(self.pre('Write', file_path=str(self.project / name), content=content), name)

    def test_script_targets_follow_variables(self):
        sys.path.insert(0, str(SCRIPT.parent))
        self.addCleanup(sys.path.remove, str(SCRIPT.parent))
        import rule_hooks
        for command, expected in (
                ("$f = 'a.md'\n[IO.File]::WriteAllText($f, 'see x.py')", False),
                ("$f = Join-Path $PWD 'a.md'\n[IO.File]::WriteAllText($f, 'see x.py')", False),
                ("p = 'a.md'\nopen(p, 'w').write('see x.py')", False),
                ("const p = 'a.md';\nfs.writeFileSync(p, 'see x.py')", False),
                ("$f = 'x.py'\n[IO.File]::WriteAllText($f, 'a')", True),
                ("p = 'x.py'\nopen(p, 'w').write('a')", True),
                ("p = 'a.md'\np = 'x.py'\nopen(p, 'w').write('a')", True),
                ("p = 'a.md'\np = pick('x.py')\nopen(p, 'w').write('a')", True),
                ("p = 'x'\np += '.py'\nopen(p, 'w').write('x.py')", True),
                ("p = 'a.md'\nopen(p, 'w').write('a')\nopen(q, 'w').write('x.py')", True),
                ("$t='scripts/x.py'; $f=\"$t\"; [IO.File]::WriteAllText($f,'x')", True),
                ("$f=\"$PWD/a.md\"; [IO.File]::WriteAllText($f,'see x.py')", False),
                ("$file='note.md'; $File='x.py'; [IO.File]::WriteAllText($file,'x')", True),
                ("open(sys.argv[1], 'w').write('x.py')", True)):
            self.assertEqual(expected, bool(rule_hooks.script_targets(command)), command)

    def test_start_points_to_checkpoint(self):
        (self.project / 'PROGRESS.md').write_text('x', encoding='utf-8')
        first = self.hook('start', source='startup')['hookSpecificOutput']['additionalContext']
        self.assertIn('ponytail', first)
        self.assertNotIn('PROGRESS.md', first)
        for source in ('compact', 'resume', 'fork'):
            out = self.hook('start', source=source)['hookSpecificOutput']
            self.assertEqual('SessionStart', out['hookEventName'])
            self.assertIn('PROGRESS.md', out['additionalContext'], source)

    def test_install_watches_every_session_source(self):
        self.run_script('install')
        settings = json.loads((self.home / '.claude/settings.json').read_text(encoding='utf-8'))
        self.assertEqual({'startup', 'resume', 'clear', 'compact', 'fork'},
                         set(settings['hooks']['SessionStart'][0]['matcher'].split('|')))

    def test_stop(self):
        repo = self.home / 'repo'
        (repo / 'scripts').mkdir(parents=True)
        (repo / 'tools/up').mkdir(parents=True)
        shutil.copy(SCRIPT, repo / 'scripts')
        check = repo / 'scripts/check-icm.ps1'
        check.write_text("Write-Output '[FAIL] broken link'\nexit 1\n", encoding='utf-8')
        (repo / 'tools/up/a.md').write_text('a', encoding='utf-8')
        (repo / 'README.md').write_text('a', encoding='utf-8')
        for args in (['init', '-q'], ['add', '.'],
                     ['-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'x']):
            subprocess.run(['git', *args], cwd=repo, check=True, capture_output=True)

        def stop(session='s1', **data):
            env = {**os.environ, 'USERPROFILE': str(self.home), 'HOME': str(self.home)}
            data = {'session_id': session, 'cwd': str(repo), **data}
            result = subprocess.run([sys.executable, str(repo / 'scripts/rule_hooks.py'), 'stop'], text=True,
                                    input=json.dumps(data), capture_output=True, env=env)
            self.assertEqual((0, ''), (result.returncode, result.stderr))
            return json.loads(result.stdout) if result.stdout else None

        self.assertIsNone(stop())
        (repo / 'README.md').write_text('changed', encoding='utf-8')
        self.assertIsNone(stop(stop_hook_active=True))
        self.assertIsNone(stop(cwd=str(self.project)))
        out = stop()
        self.assertEqual('block', out['decision'])
        self.assertIn('broken link', out['reason'])
        self.assertIsNone(stop())
        check.write_text('exit 0\n', encoding='utf-8')
        self.assertIsNone(stop('s2'))
        (repo / 'tools/up/a.md').write_text('changed', encoding='utf-8')
        self.assertIn('tools/up/a.md', stop('s3')['reason'])

    def test_install_keeps_other_settings(self):
        path = self.home / '.claude/settings.json'
        other = {'matcher': 'Bash', 'hooks': [{'type': 'command', 'command': 'echo hi'}]}
        before = {'model': 'opus', 'hooks': {'PreToolUse': [other]}}
        path.write_text(json.dumps(before), encoding='utf-8')
        for _ in range(2):
            self.assertEqual(0, self.run_script('install').returncode)
        after = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual('opus', after['model'])
        self.assertEqual(2, len(after['hooks']['PreToolUse']))
        self.assertEqual({'PreToolUse', 'SessionStart', 'Stop'}, set(after['hooks']))
        self.assertEqual(0, self.run_script('uninstall').returncode)
        self.assertEqual(before, json.loads(path.read_text(encoding='utf-8')))

    def test_install_refuses_broken_settings(self):
        path = self.home / '.claude/settings.json'
        path.write_text('{broken', encoding='utf-8')
        self.assertNotEqual(0, self.run_script('install').returncode)
        self.assertEqual('{broken', path.read_text(encoding='utf-8'))

    @unittest.skipUnless(shutil.which('bash'), 'needs bash')
    def test_installed_command_is_harmless_when_repo_moves(self):
        self.run_script('install')
        settings = json.loads((self.home / '.claude/settings.json').read_text(encoding='utf-8'))
        command = settings['hooks']['PreToolUse'][0]['hooks'][0]['command']
        found = [folder / 'bin/bash.exe' for folder in Path(shutil.which('git')).parents]
        shell = next((str(path) for path in found if path.exists()), 'bash')
        data = {'session_id': 's', 'transcript_path': str(self.log), 'cwd': str(self.project), 'tool_name': 'Write',
                'tool_input': {'file_path': 'a.py', 'content': 'x = 1'}}
        env = {**os.environ, 'USERPROFILE': str(self.home), 'HOME': str(self.home)}
        live = subprocess.run([shell, '-c', command], input=json.dumps(data), text=True, capture_output=True, env=env)
        self.assertIn('deny', live.stdout)
        moved = command.replace('rule_hooks.py', 'gone.py')
        gone = subprocess.run([shell, '-c', moved], input=json.dumps(data), text=True, capture_output=True, env=env)
        self.assertEqual((0, ''), (gone.returncode, gone.stdout))

    def test_report(self):
        folder = self.home / '.claude/projects/p'
        folder.mkdir(parents=True)
        edit = row('Write', file_path=str(self.project / 'a.py'), content='x')
        for name, rows in (('good', (*READY, edit)), ('bad', (edit, edit)),
                           ('none', (row('Read', file_path='a.py'),))):
            (folder / f'{name}.jsonl').write_text(lines(rows), encoding='utf-8')
        result = self.run_script('report')
        self.assertEqual(3, result.stdout.count('1/2'), result.stdout)

    def test_design_edit_needs_a_guide(self):
        self.load_skill()
        style = {'file_path': str(self.project / 'app.css'), 'content': 'a { color: red }'}
        self.assertIn('ui-ux-pro-max', self.pre('Write', **style))
        for number, item in enumerate((row('Skill', skill='ui-ux-pro-max'),
                                       row('Read', file_path='C:\\r\\design\\hallmark\\skills\\hallmark\\SKILL.md'))):
            self.write_log(*READY, item)
            self.assertIsNone(self.pre('Write', extra={'session_id': f'd{number}'}, **style))

    def test_design_only_when_the_look_changes(self):
        self.load_skill()
        gui = str(self.project / 'gui.py')
        Path(gui).write_text('import customtkinter as ctk\n', encoding='utf-8')
        logic = {'file_path': gui, 'old_string': 'x = 1\nb = Button(fg_color="red")', 'new_string': 'x = 2\nb = Button(fg_color="red")'}
        self.assertIsNone(self.pre('Edit', **logic))
        self.assertIsNone(self.pre('Write', file_path=str(self.project / 'view.tsx'), content='export const a: number = 1'))
        self.assertIn('ui-ux-pro-max', self.pre('Edit', **{**logic, 'new_string': 'x = 1\nb = Button(fg_color="blue")'}))
        self.assertIn('ui-ux-pro-max', self.pre('Write', extra={'session_id': 'tsx'}, file_path=str(self.project / 'view.tsx'),
                                                content='export const A = () => <Card title="x" />'))
        self.assertIn('ui-ux-pro-max', self.pre('Write', extra={'session_id': 'json'},
                                                file_path=str(self.project / 'assets/tracker-theme.json'), content='{}'))

    def test_design_words_in_other_scripts_are_ignored(self):
        self.load_skill()
        (self.project / 'tool.py').write_text('import re\n', encoding='utf-8')
        code = "from pathlib import Path\nPath('tool.py').write_text('fg_color=1')\nname = 'app.css'"
        self.assertIsNone(self.pre('Bash', command=f"python - <<'E'\n{code}\nE"))
        self.assertIsNone(self.pre('Write', file_path=str(self.project / 'tool.py'), content='x = "font=1"'))
        (self.project / 'gui.py').write_text('from tkinter import ttk\n', encoding='utf-8')
        self.assertIn('ui-ux-pro-max', self.pre('Bash', command=f"python - <<'E'\n{code.replace('tool', 'gui')}\nE"))

    def test_design_doc_of_the_project_is_read(self):
        doc = self.project / 'design-system/shop/MASTER.md'
        doc.parent.mkdir(parents=True)
        doc.write_text('x', encoding='utf-8')
        (self.project / 'README.md').write_text('x', encoding='utf-8')
        style = {'file_path': str(self.project / 'src/app.css'), 'content': 'a { color: red }'}
        self.write_log(*READY, row('Skill', skill='ui-ux-pro-max'))
        self.assertIn('design-system/shop/MASTER.md', self.pre('Write', **style))
        self.assertIn('MASTER.md', self.hook('start', source='startup')['hookSpecificOutput']['additionalContext'])
        self.write_log(*READY, row('Skill', skill='ui-ux-pro-max'), row('Read', file_path=str(doc)))
        self.assertIsNone(self.pre('Write', **style))

    def test_canva_edit(self):
        tool = 'mcp__0f__edit-design-v2'
        words = 'ops.push(find_and_replace_text({locator_id:"a"})); ops.push(replace_text({locator_id:"b"}));'
        self.assertIsNone(self.pre(tool, code=words))
        self.assertIsNone(self.pre(tool, finalize='commit'))
        reason = self.pre(tool, code=words + 'ops.push(move({locator_id:"a",top:1}));')
        self.assertIn('craft-floor.md', reason)
        self.assertNotIn('karpathy', reason)
        self.assertNotIn('ui-ux-pro-max', reason)
        self.assertNotIn('Design', self.hook('start', source='startup')['hookSpecificOutput']['additionalContext'])
        (self.project / 'PROGRESS.md').write_text('https://www.canva.com/design/x/edit', encoding='utf-8')
        self.assertIn('craft-floor.md', self.hook('start', source='startup')['hookSpecificOutput']['additionalContext'])

    def test_other_design_tools(self):
        cell = {'repeatCell': {'cell': {'userEnteredValue': {'stringValue': 'a'}}, 'fields': 'userEnteredValue'}}
        for tool, given in (('update_presentation', {'requests': [{'insertText': {}}, {'replaceAllText': {}}]}),
                            ('update_spreadsheet', {'requests': [cell, {'sortRange': {}}]}),
                            ('get_screenshot', {})):
            self.assertIsNone(self.pre(f'mcp__0f__{tool}', **given), tool)
        bold = {'repeatCell': {'cell': {'userEnteredFormat': {}}, 'fields': 'userEnteredFormat'}}
        for number, (tool, given) in enumerate((('use_figma', {'code': 'x'}), ('create-design', {'brief': 'x'}),
                                                ('update_presentation', {'requests': [{'createSlide': {}}]}),
                                                ('update_doc', {'requests': [{'updateTextStyle': {}}]}),
                                                ('update_spreadsheet', {'requests': [bold]}))):
            reason = self.pre(f'mcp__0f__{tool}', extra={'session_id': f'o{number}'}, **given)
            self.assertIn('craft-floor.md', reason, tool)

    def test_documents_made_by_a_script(self):
        self.load_skill()
        deck = 'from pptx import Presentation\np = Presentation()\np.slides.add_slide(p.slide_layouts[0])\n'
        read = 'import docx\nprint([p.text for p in docx.Document("a.docx").paragraphs])\n'
        self.assertIsNone(self.pre('Bash', command=f"python - <<'E'\n{read}E"))
        self.assertIn('craft-floor.md', self.pre('Bash', command=f"python - <<'E'\n{deck}E"))
        for number, path in enumerate((self.project / 'deck.py', Path(tempfile.gettempdir()) / 'deck.py',
                                       self.project / 'logo.svg')):
            reason = self.pre('Write', extra={'session_id': f'f{number}'}, file_path=str(path), content=deck)
            self.assertIn('craft-floor.md', reason, path)

    def test_install_watches_design_tools(self):
        self.run_script('install')
        settings = json.loads((self.home / '.claude/settings.json').read_text(encoding='utf-8'))
        watched = re.compile(settings['hooks']['PreToolUse'][0]['matcher'])
        for tool in ('Edit', 'mcp__a__use_figma', 'mcp__a__edit-design-v2', 'mcp__a__update_presentation'):
            self.assertTrue(watched.search(tool), tool)
        for tool in ('mcp__a__get_screenshot', 'mcp__a__get-create-design-async-job', 'mcp__a__update_document_x'):
            self.assertFalse(watched.search(tool), tool)

    def test_backend_files_are_gated(self):
        for number, name in enumerate(('Dockerfile', 'compose.yml', 'main.tf', 'schema.prisma', 'api.proto', 's.graphql',
                                       'app.dart', 'a.scala', 'a.ex', 'run.bat', 'a.r', 'Makefile', 'pyproject.toml')):
            reason = self.pre('Write', extra={'session_id': f'b{number}'}, file_path=str(self.project / name), content='x')
            self.assertIn('karpathy', reason or '', name)
        self.assertIn('karpathy', self.pre('NotebookEdit', notebook_path=str(self.project / 'n.ipynb'), new_source='x = 1'))

    def test_shell_copies_and_patches_are_gated(self):
        (self.project / 'fix.patch').write_text('--- a/api.py\n+++ b/api.py\n', encoding='utf-8')
        for number, command in enumerate(('cp tmpl.txt api.py', 'mv b.txt api.py', 'git apply fix.patch',
                                          "New-Item api.py -Value 'x=1'", 'Copy-Item t.txt -Destination api.py')):
            self.assertIn('karpathy', self.pre('Bash', extra={'session_id': f'c{number}'}, command=command) or '', command)
        for number, command in enumerate(('cp api.py backup.txt', 'git apply --check fix.patch',
                                          'python -c "open(\'n.md\',\'w\').write(\'see api.py\')"',
                                          'python -c "p = Path(\'n.md\'); p.write_text(\'see api.py\')"')):
            self.assertIsNone(self.pre('Bash', extra={'session_id': f'n{number}'}, command=command), command)

    def test_comments_in_every_language(self):
        self.write_log(*READY, row('Skill', skill='ui-ux-pro-max'))
        for name, content in (('a.ts', 'const a = 1 // c\n'), ('b.ts', 'const a = 1 /* c */\n'), ('a.go', 'x := 1 // c\n'),
                              ('a.sql', '-- c\nselect 1;\n'), ('a.lua', 'x = 1 -- c\n'), ('a.css', '/* c */\na{}\n'),
                              ('a.html', '<!-- c -->\n<p></p>\n'), ('a.sh', 'x=1 # c\n'), ('a.yml', 'a: 1 # c\n'),
                              ('a.bat', 'REM c\n'), ('a.ps1', '<# c #>\n')):
            self.assertIn('no comments', self.pre('Write', file_path=str(self.project / name), content=content) or '', name)
        for name, content in (('s.ts', 'const u = "http://x.dev/*"\n'), ('s.sh', 'echo "# no" ${#x}\n'),
                              ('s.sql', "select '--no';\n"), ('s.yml', "a: '# no'\n"), ('s.css', 'a{b:url(//x.dev)}\n'),
                              ('s.ps1', '$p = "C:\\dir\\" + "#no"\n'), ('d.ts', 'x() // eslint-disable-line\n'),
                              ('Dockerfile', '# syntax=docker/dockerfile:1\nFROM a\n')):
            self.assertIsNone(self.pre('Write', file_path=str(self.project / name), content=content), name)
        for command in ("cat > z.py <<'E'\n# c\nx = 1\nE", "cat <<'E' > z.sql\nselect 1; -- c\nE"):
            self.assertIn('no comments', self.pre('Bash', command=command) or '', command)

    def test_skills_are_loaded_again_after_compaction(self):
        given = {'file_path': str(self.project / 'api.py'), 'content': 'x = 1\n'}
        boundary = {'type': 'system', 'subtype': 'compact_boundary'}
        self.write_log(*READY)
        self.assertIsNone(self.pre('Write', **given))
        self.write_log(*READY, boundary)
        note = self.hook('start', source='compact')['hookSpecificOutput']['additionalContext']
        self.assertIn('compacted', note)
        reason = self.pre('Write', **given)
        self.assertIn('load the karpathy-guidelines', reason)
        self.assertIn('load the ponytail', reason)
        self.assertNotIn('research', reason)
        self.write_log(*READY, boundary, *READY[:2])
        self.assertIsNone(self.pre('Write', **given))
        self.hook('start', source='compact')
        self.write_log(*READY, boundary, *READY[:2], boundary)
        self.assertIn('load the ponytail', self.pre('Write', **given))

    def test_new_request_asks_for_research_once(self):
        given = {'file_path': str(self.project / 'api.py'), 'content': 'x = 1\n'}
        human = {'type': 'user', 'origin': {'kind': 'human'}, 'message': {'content': 'do it'}}
        notice = {'type': 'user', 'origin': {'kind': 'task-notification'}, 'message': {'content': 'done'}}

        def edit(prompt, *rows, **extra):
            self.write_log(*rows)
            return self.pre('Write', extra={'prompt_id': prompt, **extra}, **given)

        first = (human, *READY)
        self.assertIsNone(edit('p1', *first))
        self.assertIn('new request', edit('p2', *first, human))
        self.assertIsNone(edit('p2', *first, human))
        self.assertIsNone(edit('p3', *first, human, notice))
        self.assertIsNone(edit('p4', *first, human, notice, human, READY[2]))
        self.assertIn('new request', edit('p5', *first, human, notice, human, READY[2], human))
        self.assertIsNone(self.pre('Write', extra={'prompt_id': 'p6'}, file_path=str(self.project / 'a.md'), content='x'))

    def test_tests_and_diff_before_stop(self):
        edit = row('Write', file_path=str(self.project / 'api.py'), content='x = 1\n')
        tests, diff = row('Bash', command='python -m pytest -q'), row('Bash', command='git -C . diff --stat')
        fake = row('Bash', command='pip install pytest; grep -rn unittest .; cat tests/test_a.py')
        self.write_log(*READY)
        self.assertIsNone(self.pre('Write', file_path=str(self.project / 'api.py'), content='x = 1\n'))
        for number, (rows, wanted) in enumerate((((edit,), ('tests', 'diff')), ((edit, tests), ('diff',)),
                                                 ((edit, diff, fake), ('tests',)),
                                                 ((tests, diff, edit), ('tests', 'diff')))):
            self.write_log(*READY, *rows)
            reason = (self.hook('stop') or {}).get('reason', '')
            for word in ('tests', 'diff'):
                self.assertEqual(word in wanted, f'no {word}' in reason, (number, word, reason))
            for told in (self.home / '.local/state/mcsock-agent/hooks').iterdir():
                told.unlink()
            self.pre('Write', file_path=str(self.project / 'api.py'), content='x = 1\n')
        self.write_log(*READY, edit, tests, diff)
        self.assertIsNone(self.hook('stop'))

    def test_design_is_looked_at_before_stop(self):
        tool, move = 'mcp__0f__edit-design-v2', 'ops.push(move({locator_id:"a"}));'
        guide = row('Read', file_path='C:/r/design/impeccable/reference/craft-floor.md')
        self.write_log(guide)
        self.assertIsNone(self.pre(tool, code=move))
        self.write_log(guide, row(tool, code=move))
        self.assertIn('looked', self.hook('stop')['reason'])
        self.assertIsNone(self.hook('stop'))
        shown = lines([guide, row(tool, code=move), row(tool, code=move), row('Read', file_path='a.png')]).splitlines()
        last = json.loads(shown[-1])
        last['message']['content'][0]['content'] = [{'type': 'image', 'source': {}}]
        self.log.write_text('\n'.join([*shown[:-1], json.dumps(last)]), encoding='utf-8')
        self.assertIsNone(self.hook('stop'))


if __name__ == '__main__':
    unittest.main()
