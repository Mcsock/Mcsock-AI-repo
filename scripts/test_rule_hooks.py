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
import unittest.mock

SCRIPT = Path(__file__).with_name('rule_hooks.py')
REPO = SCRIPT.parent.parent
sys.path.insert(0, str(SCRIPT.parent))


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


def event(name, output='x', error=False, **given):
    return {**row(name, **given), 'output': output, 'error': error}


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

    def repo(self, **files):
        for name, text in files.items():
            (self.project / name.replace('_', '.')).write_text(text, encoding='utf-8')
        for args in (['init', '-q'], ['add', '.'], ['-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'x']):
            subprocess.run(['git', *args], cwd=self.project, check=True, capture_output=True)

    def events(self, *items):
        out = []
        for number, item in enumerate(items):
            item, output, error = {**item}, item.get('output', 'x'), item.get('error', False)
            item['message']['content'][0]['id'] = f'toolu_{number}'
            stamp = datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
            out += [{'type': 'assistant', 'message': item['message'], 'timestamp': stamp},
                    {'type': 'user', 'timestamp': stamp, 'message': {'content': [
                        {'type': 'tool_result', 'tool_use_id': f'toolu_{number}', 'content': output, 'is_error': error}]}}]
        self.log.write_text(''.join(json.dumps(item) + '\n' for item in out), encoding='utf-8')

    def stopped(self, *items, **data):
        time.sleep(0.03)
        self.events(*READY, *items)
        return (self.hook('stop', **data) or {}).get('reason', '')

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

    def test_open_tasks_are_named_after_a_change_by_script(self):
        feature = self.project / 'specs/001-x'
        feature.mkdir(parents=True)
        (self.project / '.specify').mkdir()
        tasks = feature / 'tasks.md'
        tasks.write_text('- [ ] T1\n', encoding='utf-8')
        self.repo(a_py='x = 1\n')
        fix = event('Bash', command='python scripts/fix.py')
        self.assertIsNone(self.pre('Bash', command='python scripts/fix.py'))
        time.sleep(0.03)
        (self.project / 'a.py').write_text('x = 2\n', encoding='utf-8')
        time.sleep(0.03)
        tasks.write_text('- [X] T1\n- [ ] T2\n', encoding='utf-8')
        reason = self.stopped(fix)
        self.assertIn('no test run', reason)
        self.assertNotIn('tasks.md', reason)
        (self.project / 'a.py').write_text('x = 3\n', encoding='utf-8')
        time.sleep(0.03)
        checks = event('Bash', command='python test_a.py', output='OK'), event('Bash', command='git diff', output='diff --git a/a.py b/a.py\n+x = 3')
        self.assertEqual('', self.stopped(fix, *checks, stop_hook_active=True))
        self.assertIn('001-x/tasks.md', self.stopped(fix, *checks))
        self.assertEqual('', self.stopped(fix, *checks))

    def test_spec_and_tasks_are_both_read(self):
        (self.project / '.specify').mkdir()
        feature = self.project / 'specs/002-pay'
        feature.mkdir(parents=True)
        given = {'file_path': str(self.project / 'a.py'), 'content': 'x = 1\n'}
        self.load_skill()
        self.assertIsNone(self.pre('Write', **given))
        spec, plan, tasks = (feature / name for name in ('spec.md', 'plan.md', 'tasks.md'))
        spec.write_text('x', encoding='utf-8')
        plan.write_text('x', encoding='utf-8')
        typed = {'type': 'user', 'message': {'content': '<command-name>/speckit.implement</command-name>'}}
        self.write_log(*READY, typed, row('Skill', skill='speckit-implement'), row('Read', file_path=str(plan)))
        reason = self.pre('Write', **given)
        self.assertIn(spec.as_posix(), reason)
        self.assertNotIn('tasks.md', reason)
        read = [*READY, row('Bash', command='cat specs/002-pay/spec.md')]
        self.write_log(*read)
        self.assertIsNone(self.pre('Write', **given))
        tasks.write_text('- [ ] T1\n', encoding='utf-8')
        reason = self.pre('Write', **given)
        self.assertIn(tasks.as_posix(), reason)
        self.assertNotIn('spec.md', reason)
        read.append(row('Read', file_path=str(tasks)))
        self.write_log(*read)
        self.assertIsNone(self.pre('Write', **given))
        self.hook('start', source='compact')
        read += [{'type': 'system', 'subtype': 'compact_boundary'}, *READY[:2]]
        self.write_log(*read)
        reason = self.pre('Write', **given)
        self.assertIn('spec.md', reason)
        self.assertIn('tasks.md', reason)
        self.write_log(*read, row('Read', file_path=str(spec)), row('Read', file_path=str(tasks)))
        self.assertIsNone(self.pre('Write', **given))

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
            found = [path for path in sum(rule_hooks.script_targets(command), []) if not path.endswith('.md')]
            self.assertEqual(expected, bool(found), command)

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
        subprocess.run(['git', 'checkout', '-q', 'tools', 'README.md'], cwd=repo, check=True, capture_output=True)
        self.assertIsNone(stop('s4'))
        doctor = repo / 'scripts/hook_doctor.py'
        doctor.write_text("import sys\nprint('FAIL GATE-X', sys.argv[1:])\nsys.exit(1)\n", encoding='utf-8')
        reason = stop('s5')['reason']
        self.assertIn("hook_doctor.py failed:\nFAIL GATE-X ['--quick']", reason)
        self.assertNotIn('broken link', reason)
        self.assertIsNone(stop('s5'))
        doctor.write_text('x = 1\n', encoding='utf-8')
        self.assertIsNone(stop('s5'))

    def test_hook_change_that_is_already_committed_is_examined(self):
        import rule_hooks
        (self.project / '.specify/memory').mkdir(parents=True)
        rules = self.project / '.specify/memory/constitution.md'
        rules.write_text('a', encoding='utf-8')
        self.repo(a_py='x = 1\n')
        with (unittest.mock.patch.multiple(rule_hooks, STATE=self.home / 'state', REPO=self.project),
              unittest.mock.patch.dict(rule_hooks.FACTS, clear=True)):
            rule_hooks.keep_base('s', self.project)
            base = json.loads(rule_hooks.base_file('s', self.project).read_text(encoding='utf-8'))
            rules.write_text('changed', encoding='utf-8')
            subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qam', 'y'], cwd=self.project, check=True, capture_output=True)
            state = rule_hooks.work_state(self.project)
            self.assertEqual({}, rule_hooks.changed_code(self.project, base, state))
            bad = subprocess.CompletedProcess([], 1, stdout='FAIL GATE-X', stderr='')
            with unittest.mock.patch('subprocess.run', return_value=bad):
                self.assertIn('FAIL GATE-X', rule_hooks.repo_problems({'cwd': str(self.project), 'session_id': 's'}, state)[0])

    def test_hook_checks_are_separate_and_end(self):
        import rule_hooks
        runs = []

        def run(command, **_):
            runs.append(Path(next(part for part in command if 'check-icm' in part or 'hook_doctor' in part)).name)
            return subprocess.CompletedProcess([], 1, stdout='FAIL', stderr='')

        (self.project / 'scripts').mkdir()
        (self.project / 'scripts/agy_hooks.py').write_text('0', encoding='utf-8')
        (self.project / 'README.md').write_text('0', encoding='utf-8')
        state, data = ('head', {'scripts/agy_hooks.py': False, 'README.md': False}), {'cwd': str(self.project), 'session_id': 's', 'prompt_id': 'p'}
        with (unittest.mock.patch.multiple(rule_hooks, STATE=self.home / 'state', REPO=self.project),
              unittest.mock.patch.dict(rule_hooks.FACTS, clear=True), unittest.mock.patch('subprocess.run', run)):
            rule_hooks.repo_problems(data, state)
            self.assertEqual(['hook_doctor.py', 'check-icm.ps1'], runs)
            (self.project / 'README.md').write_text('changed', encoding='utf-8')
            rule_hooks.repo_problems(data, state)
            self.assertEqual(['hook_doctor.py', 'check-icm.ps1', 'check-icm.ps1'], runs)
            runs.clear()
            for number in range(5):
                (self.project / 'scripts/agy_hooks.py').write_text('x' * number, encoding='utf-8')
                os.utime(self.project / 'scripts/agy_hooks.py', (number + 1, number + 1))
                rule_hooks.repo_problems(data, state, True)
            self.assertEqual(['hook_doctor.py'] * 2, runs)
            rule_hooks.repo_problems({**data, 'prompt_id': 'q'}, state, True)
            self.assertEqual(['hook_doctor.py'] * 3, runs)

    def test_shell_writes_of_documents_are_seen(self):
        for command in ('printf x > tools/graphify/note.md', "cat > tools/graphify/a.json <<'E'\n{}\nE", "python -c \"open('tools/graphify/a.txt', 'w').write('x')\"",
                        'cp README.md tools/graphify/README.md', "Set-Content tools/graphify/a.md 'x'"):
            self.assertIn('upstream', self.pre('Bash', cwd=REPO, command=command) or '', command)
        for command in ('cat tools/graphify/README.md > notes.md', 'cp tools/graphify/README.md notes.md', 'git commit -m "x > tools/graphify/a.md"',
                        "Set-Content notes.md 'see tools/graphify/a.md'", "Set-Content -Path notes.md -Value 'tools/graphify/a.md'", "cat > notes.md <<'E'\nx > tools/graphify/a.md\nE",
                        "python -c \"open('notes.md', 'w').write('tools/graphify/a.md')\"", 'diff tools/graphify/README.md a.md > out.txt'):
            self.assertIsNone(self.pre('Bash', cwd=REPO, command=command), command)
        self.assertIn('icm-architect', self.pre('Bash', command='printf x > CONTEXT.md') or '')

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

    def test_installed_command_is_harmless_when_repo_moves(self):
        self.run_script('install')
        settings = json.loads((self.home / '.claude/settings.json').read_text(encoding='utf-8'))
        hook = settings['hooks']['PreToolUse'][0]['hooks'][0]
        data = {'session_id': 's', 'transcript_path': str(self.log), 'cwd': str(self.project), 'tool_name': 'Write',
                'tool_input': {'file_path': 'a.py', 'content': 'x = 1'}}
        env = {**os.environ, 'USERPROFILE': str(self.home), 'HOME': str(self.home)}
        live = subprocess.run([hook['command'], *hook['args']], input=json.dumps(data), text=True, capture_output=True, env=env)
        self.assertIn('deny', live.stdout)
        moved = [value.replace('/rule_hooks.py', '/gone.py') for value in hook['args']]
        gone = subprocess.run([hook['command'], *moved], input=json.dumps(data), text=True, capture_output=True, env=env)
        self.assertEqual((0, '', ''), (gone.returncode, gone.stdout, gone.stderr))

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

    def test_new_request_and_other_steps_are_refused_together(self):
        given = {'file_path': str(self.project / 'api.py'), 'content': 'x = 1\n'}
        human = {'type': 'user', 'origin': {'kind': 'human'}, 'message': {'content': 'do it'}}
        boundary = {'type': 'system', 'subtype': 'compact_boundary'}
        rows = [human, *READY]
        self.write_log(*rows)
        self.assertIsNone(self.pre('Write', extra={'prompt_id': 'p1'}, **given))
        self.hook('start', source='compact')
        rows += [boundary, human]
        self.write_log(*rows)
        reason = self.pre('Write', extra={'prompt_id': 'p2'}, **given)
        for word in ('karpathy-guidelines', 'ponytail', 'new request', 'research'):
            self.assertIn(word, reason)
        self.write_log(*rows, *READY)
        self.assertIsNone(self.pre('Write', extra={'prompt_id': 'p2'}, **given))

    def test_tests_and_diff_before_stop(self):
        edit = row('Write', file_path=str(self.project / 'api.py'), content='x = 1\n')
        tests, diff = row('Bash', command='python -m pytest -q'), row('Bash', command='git -C . diff --stat')
        fake = row('Bash', command='pip install pytest; grep -rn unittest .; cat tests/test_a.py')
        self.write_log(*READY)
        self.assertIsNone(self.pre('Write', file_path=str(self.project / 'api.py'), content='x = 1\n'))
        for number, (rows, wanted) in enumerate((((edit,), True), ((edit, tests), False), ((edit, diff, fake), True),
                                                 ((tests, diff, edit), True))):
            self.write_log(*READY, *rows)
            reason = (self.hook('stop') or {}).get('reason', '')
            self.assertEqual(wanted, 'no test run' in reason, (number, reason))
            self.assertNotIn('git diff', reason)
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


    def test_uninstall_keeps_other_hooks_in_the_same_group(self):
        path = self.home / '.claude/settings.json'
        self.run_script('install')
        settings = json.loads(path.read_text(encoding='utf-8'))
        mine = [{'type': 'command', 'command': 'echo keep'}, {'type': 'command', 'command': 'python D:/other/rule_hooks.py audit'}]
        old = {'type': 'command', 'command': '[ ! -f "C:/r/rule_hooks.py" ] || "C:/python.exe" "C:/r/rule_hooks.py" stop'}
        settings['hooks']['Stop'][0]['hooks'] += [*mine, old]
        path.write_text(json.dumps(settings), encoding='utf-8')
        self.run_script('uninstall')
        self.assertEqual({'Stop': [{'hooks': mine}]}, json.loads(path.read_text(encoding='utf-8'))['hooks'])

    def test_script_that_writes_upstream_is_refused(self):
        for code in ("Path('tools/vendor/a.py').write_text('x')", "Path( r'tools/vendor/a.py' ).write_text('x')",
                     "open('tools/vendor/a.py', 'w'); open(out, 'w')", "p = 'tools/vendor/a.py'\nopen(p, 'w')"):
            command = f"python - <<'E'\nfrom pathlib import Path\n{code}\nE"
            self.assertIn('vendored upstream', self.pre('Bash', cwd=REPO, command=command) or '', code)
        copy = "p = Path('tools/vendor/a.py'); t = p.read_text(); p = Path('out.py'); p.write_text(t)"
        self.assertNotIn('vendored upstream', self.pre('Bash', cwd=REPO, command=f'python -c "{copy}"') or '')

    def test_refused_edit_is_not_recorded(self):
        self.load_skill()
        self.write_log(*READY)
        feature = self.project / 'specs/001-login'
        feature.mkdir(parents=True)
        (self.project / '.specify').mkdir()
        (feature / 'tasks.md').write_text('- [ ] T1\n', encoding='utf-8')
        self.write_log(*READY, row('Read', file_path=str(feature / 'tasks.md')))
        self.assertIn('no comments', self.pre('Write', file_path=str(self.project / 'a.py'), content='x = 1 # c\n'))
        self.assertIsNone(self.hook('stop'))

    def test_bom_and_broken_python_comments(self):
        self.write_log(*READY)
        path = self.project / 'a.py'
        path.write_text('\ufeffx = 1\n', encoding='utf-8')
        self.assertIn('no comments', self.pre('Edit', file_path=str(path), old_string='x = 1', new_string='x = 2 # c') or '')

    def test_temp_folder_in_a_variable(self):
        outside = self.home / 'elsewhere'
        env = {'TEMP': str(outside), 'TMP': str(outside), 'TMPDIR': str(outside)}
        outside.mkdir()
        with unittest.mock.patch.dict(os.environ, env):
            for command in ('cd "$TEMP/a"; cat > b.py', 'echo x > "$TEMP/b.py"', 'Set-Content "$env:TEMP/b.py" x'):
                self.assertIsNone(self.pre('Bash', command=command), command)
        self.assertIn('karpathy', self.pre('Bash', command='echo x > b.py'))

    def test_what_counts_as_a_test_or_a_diff(self):
        import rule_hooks
        for command, tested in (('python -I -B -X utf8 scripts/test_a.py', True), ('pytest -q', True), ('pytest --collect-only', False),
                                ('pytest --version', False), ('pytest --co; pytest -q', True), ('npx jest --listTests', False),
                                ('python -X utf8 scripts/hook_doctor.py', True), ('python scripts/hook_doctor.py --quick', False), ('python scripts/hook_doctor.py "--quick"', False), ('python scripts/hook_doctor.py.bak', False)):
            self.assertEqual(tested, rule_hooks.ran_tests(command), command)
        for command, viewed in (('git diff', True), ('git diff -- C:/x/a.py', True), ('git diff --stat', True), ('git show HEAD', True),
                                ('git show HEAD:README.md', False), ('git show HEAD -- "C:/x/a.py"', True), ('git show "HEAD:a.md"', False), ('git diff --quiet', False)):
            self.assertEqual(viewed, bool(rule_hooks.DIFF_VIEW.search(command)), command)

    def test_project_size_is_counted_once_and_failure_is_not_small(self):
        import rule_hooks
        files = [self.project / f'{number}.py' for number in range(50)]
        (self.project / 'README.md').touch()
        with (unittest.mock.patch.multiple(rule_hooks, STATE=self.home / 'state', SKILLS=self.home / '.claude/skills'),
              unittest.mock.patch.object(rule_hooks, 'code_files', side_effect=[None, files]) as count):
            self.assertIsNone(rule_hooks.large(self.project, 's'))
            for _ in range(2):
                self.assertIn('graphify update .', rule_hooks.large(self.project, 's'))
            self.assertEqual(2, count.call_count)
        with unittest.mock.patch('subprocess.run', side_effect=FileNotFoundError):
            self.assertIsNone(rule_hooks.code_files(REPO))

    def test_long_words_do_not_stall(self):
        import rule_hooks
        begin = time.perf_counter()
        for text in ('a' * 40_000, 'a/' * 20_000):
            rule_hooks.shell_writes(f"open(p, 'w').write('{text}')", '.')
        self.assertLess(time.perf_counter() - begin, 2)

    def test_address_without_a_scheme_is_research(self):
        import rule_hooks
        for url, counts in (('docs.python.org/3', True), ('localhost:3000', False), ('127.0.0.1:80', False), ('back', False)):
            self.assertEqual(counts, rule_hooks.does('mcp__Claude_Browser__navigate', {'url': url}, 'research'), url)

    def test_check_that_cannot_run_is_reported(self):
        import rule_hooks
        status = subprocess.CompletedProcess([], 0, stdout=b'1 .M N... 100644 100644 100644 a b README.md\0', stderr=b'')
        with (unittest.mock.patch.object(rule_hooks, 'STATE', self.home / 'state'),
              unittest.mock.patch('subprocess.run', side_effect=[status, FileNotFoundError('powershell')])):
            self.assertIn('could not run', rule_hooks.repo_problems({'cwd': str(REPO), 'session_id': 's'})[0])


    def test_stop_sees_what_git_sees(self):
        self.repo(a_py='x = 1\n', b_py='y = 1\n')
        self.events(*READY)
        self.assertIsNone(self.pre('Bash', command='python scripts/fix.py'))
        (self.project / 'a.py').write_text('x = 2\n', encoding='utf-8')
        (self.project / 'b.py').write_text('y = 2  # why\n', encoding='utf-8')
        both = ''.join(f'diff --git a/{name} b/{name}\n+x\n' for name in ('a.py', 'b.py'))
        tests, diff = event('Bash', '5 passed', command='pytest -q'), event('Bash', both, command='git diff')
        reason = self.stopped()
        for text in ('no test run', 'a.py, b.py', '1 new comments', '# why'):
            self.assertIn(text, reason)
        self.assertEqual('', self.stopped(stop_hook_active=True))
        self.assertIsNone(self.pre('Bash', command='python scripts/fix.py'))
        (self.project / 'b.py').write_text('y = 3\n', encoding='utf-8')
        one = event('Bash', both.split('diff --git a/b.py')[0], command='git diff -- a.py')
        self.assertIn('no full diff was viewed of b.py', self.stopped(tests, one))
        self.assertIsNone(self.pre('Bash', command='python scripts/fix.py'))
        (self.project / 'b.py').write_text('y = 4\n', encoding='utf-8')
        self.assertEqual('', self.stopped(tests, diff))

    def test_reading_or_reverting_is_not_a_change(self):
        self.repo(a_py='x = 1\n')
        self.events(*READY)
        self.assertIsNone(self.pre('Bash', command='git status && rg x 2>/dev/null | head -5'))
        self.assertFalse(any((self.home / '.local/state/mcsock-agent/hooks').glob('*')))
        self.assertIsNone(self.pre('Bash', command='python scripts/fix.py'))
        self.assertEqual('', self.stopped())
        self.assertIsNone(self.pre('Bash', command='python scripts/fix.py'))
        (self.project / 'a.py').write_text('x = 2\n', encoding='utf-8')
        subprocess.run(['git', 'checkout', '-q', 'a.py'], cwd=self.project, check=True)
        self.assertEqual('', self.stopped())

    def test_earlier_changes_and_commits(self):
        self.repo(a_py='x = 1\n', b_py='y = 1\n')
        self.events(*READY)
        (self.project / 'a.py').write_text('x = 2  # old\n', encoding='utf-8')
        self.assertIsNone(self.pre('Bash', command='git commit -am x'))
        commit = ['git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qam', 'x']
        subprocess.run(commit, cwd=self.project, check=True)
        self.assertEqual('', self.stopped())
        self.assertIsNone(self.pre('Bash', command='python scripts/fix.py'))
        time.sleep(0.05)
        (self.project / 'b.py').write_text('y = 2\n', encoding='utf-8')
        subprocess.run(commit, cwd=self.project, check=True)
        reason = self.stopped()
        self.assertIn('b.py', reason)
        self.assertNotIn('a.py', reason)

    def test_reminders_end(self):
        self.repo(a_py='x = 1\n')
        self.events(*READY)
        self.assertIsNone(self.pre('Bash', command='python scripts/fix.py'))
        for number in range(3):
            (self.project / 'a.py').write_text(f'x = {number + 2}\n', encoding='utf-8')
            self.assertIn('no test run', self.stopped(stop_hook_active=bool(number)))
        (self.project / 'a.py').write_text('x = 9\n', encoding='utf-8')
        self.assertEqual('', self.stopped(stop_hook_active=True))
        self.assertEqual('', self.stopped())

    def test_code_written_without_the_steps(self):
        self.repo(a_py='x = 1\n')
        self.events(event('WebSearch', query='x'))
        self.assertIsNone(self.pre('Bash', command='python scripts/fix.py'))
        (self.project / 'a.py').write_text('x = 2\n', encoding='utf-8')
        self.log.write_text('', encoding='utf-8')
        self.events(event('WebSearch', query='x'))
        reason = self.hook('stop')['reason']
        self.assertIn('karpathy-guidelines', reason)
        self.assertNotIn('research', reason)

    def test_accepted_comment_is_not_reported_again(self):
        self.repo(a_py='x = 1\n')
        self.events(*READY)
        given = {'file_path': str(self.project / 'a.py'), 'content': 'x = 1  # keep\n'}
        self.assertIn('no comments', self.pre('Write', **given))
        self.assertIsNone(self.pre('Write', **given))
        (self.project / 'a.py').write_text(given['content'], encoding='utf-8')
        self.assertNotIn('new comments', self.stopped())

    def test_child_agent_work_is_seen(self):
        self.repo(a_py='x = 1\n')
        self.events(*READY)
        self.assertIsNone(self.pre('Bash', command='python scripts/fix.py'))
        (self.project / 'a.py').write_text('x = 2\n', encoding='utf-8')
        time.sleep(0.03)
        self.events(event('Bash', '3 passed', command='pytest'), event('Bash', 'diff --git a/a.py b/a.py\n', command='git diff'))
        folder = self.log.with_suffix('') / 'subagents'
        folder.mkdir(parents=True)
        shutil.move(self.log, folder / 'agent-1.jsonl')
        self.assertEqual('', self.stopped())

    def test_results_that_do_not_count(self):
        import rule_hooks
        for command, text, ok, wanted in (
                ('pytest -q', '3 passed', True, True), ('pytest -q', '', True, True), ('pytest | tail -1', 'done', True, None),
                ('pytest | tail -1', '3 passed', True, True), ('pytest > log.txt', '', True, None), ('pytest 2>&1', '', True, True),
                ('pytest | tail', '1 failed, 3 passed', True, False), ('pytest', 'INTERNALERROR', False, False),
                ('pytest; grep x y', '3 passed', False, None), ('git grep "npm test"', 'x', True, None), ('echo npm test', 'x', True, None),
                ('python -m pytest -h', 'x', True, None), ('python -m unittest', 'Ran 0 tests in 0.0s\n\nOK', True, False), ('cd a && npm test', '', True, True),
                ('bash -c "npm test"', '', True, True), ('pytest; claude', '3 passed\nclaude: command not found', True, True),
                ('pytest', 'pytest: command not found', True, False), ('ls', 'x', True, None)):
            self.assertIs(wanted, rule_hooks.test_result(command, text, ok), (command, text))
        full = 'diff --git a/x/a.py b/x/a.py\n-a\n+b\n'
        for command, text, wanted in (('git diff', full, ['x/a.py']), ('git diff | cat', full, ['x/a.py']), ('git diff | head -50', full, ['x/a.py']),
                                      ('git diff | head -2', full, []), ('git diff | grep a', full, []), ('git diff --stat', ' x/a.py | 2 +-', []), ('git diff --stat && git diff | head -1', full, []),
                                      ('git diff', full + 'Warning: truncated output (original 9)', []), ('git diff', full + '+ output too large', ['x/a.py']),
                                      ('git show HEAD', full, ['x/a.py']), ('git diff', 'diff --git "a/t\\303\\251.py" "b/t\\303\\251.py"', ['t\u00e9.py'])):
            self.assertEqual(wanted, rule_hooks.diff_files(command, text), command)

    def test_parallel_tests_count_when_every_suite_passes(self):
        import rule_hooks
        command = ('P="python -I -B"\nfor i in 0 1 2; do $P scripts/test_rule_hooks.py > "$O/r$i" 2>&1 & done\n'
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
            self.assertIs(wanted, rule_hooks.test_result(line, text), (line, text))

    def test_comments_of_a_setup_tool_are_not_reported(self):
        import rule_hooks
        self.repo(a_py='x = 1\n')
        self.events(*READY)

        def later(command, *names, number):
            time.sleep(0.03)
            for name in names:
                (self.project / name).write_text(f'# made by {number}\nx = 1\n', encoding='utf-8')
            time.sleep(0.03)
            kept = self.log.read_text(encoding='utf-8')
            self.events(event('Bash', command=command))
            self.log.write_text(kept + self.log.read_text(encoding='utf-8').replace('toolu_0', f'later_{number}'), encoding='utf-8')

        setup = 'PYTHONUTF8=1 specify init --here --force'
        self.assertIsNone(self.pre('Bash', command=setup))
        later(setup, 'made.py', 'kept.py', number=1)
        later('python scripts/fix.py', 'mine.py', 'kept.py', number=2)
        reason = self.hook('stop')['reason']
        self.assertIn('1 new comments', reason)
        self.assertIn('made by 2', reason)
        self.assertIn('no test run', reason)
        for name in ('mine.py', 'kept.py'):
            (self.project / name).unlink()
        reason = self.hook('stop')['reason']
        self.assertIn('no test run', reason)
        self.assertNotIn('new comments', reason)
        for command, wanted in (('specify init .', True), ('cd a && npm create vite@latest x', True), ('cargo new x', True), ('npx create-next-app@latest x', True),
                                ('echo "specify init"', False), ('git commit -m "cargo new x"', False), ('cargo build', False), ('npm install x', False),
                                ('cargo new x && printf "# a" > b.py', False), ("cat > a.md <<'E'\nspecify init\nE", False)):
            self.assertEqual(wanted, rule_hooks.sets_up('Bash', {'command': command}, str(self.project)), command)

    def test_background_run_counts_when_it_ends_well(self):
        import rule_hooks
        output = self.home / 'job.output'
        output.write_text('4 passed\n', encoding='utf-8')
        started = f'Command running in background with ID: b12. Output is being written to: {output}. You will be notified'
        for code, wanted in ((None, []), (0, [True]), (1, [False])):
            self.events(event('Bash', started, command='pytest'))
            if code is not None:
                note = f'<task-notification>\n<task-id>b12</task-id>\n<status>completed</status>\n<summary>done (exit code {code})</summary>'
                with self.log.open('a', encoding='utf-8') as file:
                    file.write(json.dumps({'type': 'user', 'message': {'content': note}}) + '\n')
            calls = list(rule_hooks.finished_calls(self.log, True))
            self.assertEqual(wanted, [call[-1] for call in calls])

    def test_documents_of_another_project_do_not_count(self):
        import rule_hooks
        need = 'design|C:/p/app|DESIGN.md'
        for name, given, counts in (('Read', {'file_path': 'C:\\p\\app\\DESIGN.md'}, True), ('Read', {'file_path': 'c:/p/app/design.md'}, True),
                                    ('Read', {'file_path': 'C:/q/DESIGN.md'}, False), ('Bash', {'command': 'cat DESIGN.md'}, True),
                                    ('Bash', {'command': 'cat ../DESIGN.md'}, True), ('Bash', {'command': 'cat /c/p/app/DESIGN.md'}, True),
                                    ('Bash', {'command': 'cat ../q/DESIGN.md'}, False), ('Bash', {'command': 'ls DESIGN.md'}, False),
                                    ('Read', {'file_path': 'C:/p/app/DESIGN.md.old'}, False), ('Read', {'file_path': 'C:/p/app/./DESIGN.md'}, True)):
            self.assertEqual(counts, rule_hooks.does(name, given, need), given)
        spec = 'spec|C:/p/app|specs/001-login'
        self.assertTrue(rule_hooks.does('Read', {'file_path': 'C:/p/app/specs/001-login/plan.md'}, spec))
        self.assertFalse(rule_hooks.does('Read', {'file_path': 'C:/q/specs/001-login/plan.md'}, spec))
        self.assertFalse(rule_hooks.does('Read', {'file_path': 'C:/x/ponytail/SKILL.md', 'limit': 5}, 'ponytail'))

    def test_harmless_commands(self):
        import rule_hooks
        for command, wanted in (('git status; ls | head', True), ('cat a.py 2>/dev/null', True), ('gh search code x', True), ('cd a && git -C b log', True),
                                ('cat a > b', False), ('python x.py', False), ('git checkout a.py', False), ('echo $(rm a)', False),
                                ('sed -i s/a/b/ x', False), ('git stash', False), ('sort a | uniq -c | head', True), ('sort -o a a', False), ('uniq a b', False), ('git diff --output=a.py', False), ('ls; npm run format', False)):
            self.assertEqual(wanted, rule_hooks.harmless(command), command)


    def test_first_commit_is_seen(self):
        subprocess.run(['git', 'init', '-q'], cwd=self.project, check=True)
        self.events(*READY)
        self.assertIsNone(self.pre('Bash', command='python scripts/fix.py'))
        (self.project / 'a.py').write_text('x = 1\n', encoding='utf-8')
        for args in (['add', '.'], ['-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'x']):
            subprocess.run(['git', *args], cwd=self.project, check=True)
        self.assertIn('no test run', self.stopped())

    def test_refused_call_keeps_the_last_result(self):
        self.repo(a_py='x = 1\n')
        self.events(*READY)
        self.assertIsNone(self.pre('Bash', command='python scripts/fix.py'))
        (self.project / 'a.py').write_text('x = 2\n', encoding='utf-8')
        passed = event('Bash', '3 passed', command='pytest'), event('Bash', 'diff --git a/a.py b/a.py\n', command='git diff')
        refused = event('Bash', 'PreToolUse:Bash hook error: no', error=True, command='pytest')
        self.assertIn('no test run', self.stopped(*passed, event('Bash', 'Exit code 1\n1 failed', error=True, command='pytest')))
        self.assertIsNone(self.pre('Bash', command='python scripts/fix.py'))
        (self.project / 'a.py').write_text('x = 3\n', encoding='utf-8')
        self.assertEqual('', self.stopped(*passed, refused))

    def test_every_pattern_is_fast(self):
        import codex_hooks
        import rule_hooks
        anchored = 'BARE_ADDRESS', 'TEXT_REQUEST', 'NOT_A_RUN', 'HARMLESS'
        texts = 'a' * 30_000, '\n' * 30_000, ' ' * 3_000, 'python ' + '-X ' * 40 + 'x.py', 'cat ' * 2_000, 'python ' + '-X a ' * 40 + 'x', 'Set-Content ' + '"a b.c ' * 2_000, 'New-Item -Value ' * 1_000, 'git "' * 2_000, "@'\n" * 2_000, '> "' * 2_000
        for name, pattern in [*vars(rule_hooks).items(), *vars(codex_hooks).items()]:
            for found in pattern if name == 'SHELL_WRITES' else [pattern] if isinstance(pattern, re.Pattern) else []:
                for text in texts:
                    begin = time.perf_counter()
                    (found.match if name in anchored else found.search)(text)
                    self.assertLess(time.perf_counter() - begin, 1, (name, text[:20]))


    def test_failed_background_run_cancels_a_pass(self):
        self.repo(a_py='x = 1\n')
        self.events(*READY)
        self.assertIsNone(self.pre('Bash', command='python scripts/fix.py'))
        (self.project / 'a.py').write_text('x = 2\n', encoding='utf-8')
        output = self.home / 'job.output'
        output.write_text('1 failed\n', encoding='utf-8')
        time.sleep(0.03)
        self.events(*READY, event('Bash', '3 passed', command='pytest'), event('Bash', 'diff --git a/a.py b/a.py\n', command='git diff'),
                    event('Bash', f'Command running in background with ID: b12. Output is being written to: {output}. x', command='pytest'))
        with self.log.open('a', encoding='utf-8') as file:
            file.write(json.dumps({'type': 'user', 'message': {'content': '<task-id>b12</task-id> failed with exit code 1'}}) + '\n')
        reason = self.hook('stop')['reason']
        self.assertIn('no test run', reason)
        self.assertNotIn('full diff', reason)

    def test_long_diff_read_from_its_saved_file(self):
        self.repo(a_py='x = 1\n')
        saved = self.home / 'saved.txt'
        saved.write_text('diff --git a/a.py b/a.py\n', encoding='utf-8')
        cut = event('Bash', f'<persisted-output>\nOutput too large (44KB). Full output saved to: {saved}\n\nPreview', command='git diff')
        for number, (extra, seen) in enumerate((((), False), ((event('Read', '1 diff', file_path=str(saved)),), True))):
            self.events(*READY)
            self.assertIsNone(self.pre('Bash', command='python scripts/fix.py'))
            (self.project / 'a.py').write_text(f'x = {number + 2}\n', encoding='utf-8')
            self.assertEqual(seen, 'full diff' not in self.stopped(event('Bash', '3 passed', command='pytest'), cut, *extra))

    def test_unreadable_history_is_not_a_clean_one(self):
        import rule_hooks
        self.repo(a_py='x = 1\n')
        base = {'head': '0' * 40, 'time': 5, 'files': {}}
        self.assertTrue(rule_hooks.changed_code(self.project, base, rule_hooks.work_state(self.project)))

    def test_same_content_after_a_merge_is_not_a_change(self):
        self.repo(a_py='x = 1\n', b_py='y = 1\n')
        run = lambda *args: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *args], cwd=self.project, check=True, capture_output=True)
        run('branch', 'trunk')
        self.events(*READY)
        for committed_first in (True, False):
            for name in 'ab':
                (self.project / f'{name}.py').write_text(f'{name} = {5 + committed_first}\n', encoding='utf-8')
            if committed_first:
                run('commit', '-qam', 'y')
            self.assertIsNone(self.pre('Bash', command='git switch trunk'))
            if not committed_first:
                run('commit', '-qam', 'z')
            work = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=self.project, capture_output=True, text=True).stdout.strip()
            time.sleep(0.05)
            run(*(('checkout', '-q', 'trunk') if committed_first else ('reset', '-q', '--hard', 'HEAD~1')))
            run('cherry-pick', work)
            self.assertEqual('', self.stopped(), committed_first)
        self.assertIsNone(self.pre('Bash', command='git switch trunk'))
        time.sleep(0.05)
        (self.project / 'a.py').write_text('a = 9\n', encoding='utf-8')
        run('commit', '-qam', 'w')
        self.assertIn('Code changed (a.py)', self.stopped())

    def test_printed_library_source_is_research(self):
        import rule_hooks
        for command, counts in (("python -c 'import inspect; from pathlib import Path; print(inspect.getsource(Path.read_text))'", True),
                                ('cd a; py -I -c "import inspect, json; print(inspect.getsourcelines(json))"', True),
                                ("grep -rn 'inspect.getsource(' .", False), ("python - <<'E'\nt = 'inspect.getsource(x)'\nE", False),
                                ("python -c 'import inspect, json; print(inspect.getsourcefile(json))'", False)):
            self.assertEqual(counts, rule_hooks.does('Bash', {'command': command}, 'research'), command)

    def logged(self):
        rows = {}
        for file in (self.home / '.local/state/mcsock-agent/log').glob('*.jsonl'):
            for line in file.read_text(encoding='utf-8').splitlines():
                rows.setdefault(json.loads(line)['id'], {}).update(json.loads(line))
        return sorted(rows.values(), key=lambda item: item['t'])

    def test_log_tells_what_the_hook_did(self):
        self.repo(a_py='x = 1\n')
        path = str(self.project / 'a.py')
        self.assertIn('karpathy', self.pre('Edit', file_path=path, old_string='1', new_string='2'))
        self.events(*READY)
        self.assertIsNone(self.pre('Bash', command='python fix.py --token abc123'))
        (self.project / 'a.py').write_text('x = 2\n', encoding='utf-8')
        self.stopped()
        first, second, last = self.logged()
        self.assertEqual(('claude', 's1', 'PreToolUse', 'Edit', 'refused', 'steps', path),
                         tuple(first[key] for key in ('agent', 'session', 'event', 'tool', 'decision', 'rule', 'action')))
        self.assertIn('ponytail', first['missing'])
        self.assertEqual(('passed', True, 'new', 'python fix.py --token ***'), tuple(second[key] for key in ('decision', 'may_change', 'snapshot', 'action')))
        self.assertEqual(('reminded', ['a.py'], ['tests', 'diff'], 'ok'), tuple(last[key] for key in ('decision', 'changed', 'left', 'git')))
        self.assertGreater(last['ms'], 0)

    def test_log_hides_secrets(self):
        import rule_hooks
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
            self.assertNotIn(secret, rule_hooks.hide(text), text)
        for text in ('pytest -q tests/test_token.py', 'python -u run.py', 'git push -u upstream main', 'git add -u src/', 'rg "token" src/', 'git credential fill',
                     'docker run -p 8080:80 web', 'git log --author=me', 'npm run test -- --max-tokens 5', 'mkdir -p a/b'):
            self.assertEqual(text, rule_hooks.hide(text))
        begin = time.perf_counter()
        for text in ('cat <<' + 'A' * 100 + '\n' + '\n' * 7900 + 'A' * 100 + '\n', "<<'E'\n" * 5000, 'curl -u ' * 9000, 'token' * 9000, 'pwd_' * 500, 'pass-' * 400, 'curl "' * 400):
            rule_hooks.hide(text)
            rule_hooks.HEREDOC.sub('', text[:8000])
        self.assertLess(time.perf_counter() - begin, 2)
        self.assertEqual("cat > a <<'E'\n\nls", rule_hooks.hide("cat > a <<'E'\nsome text\nE\n\nls"))

    def test_crash_is_logged_and_logging_never_breaks_a_hook(self):
        import rule_hooks
        folder = self.home / 'log'
        with unittest.mock.patch.object(rule_hooks, 'LOG', folder):
            with self.assertRaises(ZeroDivisionError):
                rule_hooks.logged('claude', 'Stop', {'session_id': 's'}, lambda: 1 / 0)
            rows = [json.loads(line) for line in next(folder.glob('*')).read_text(encoding='utf-8').splitlines()]
            self.assertIn('ZeroDivisionError', rows[1]['error'])
        with unittest.mock.patch.object(rule_hooks, 'LOG', self.log):
            self.assertEqual('x', rule_hooks.logged('claude', 'Stop', {'session_id': 's'}, lambda: 'x'))

    def test_broken_input_is_reported_and_never_blocks(self):
        for payload in ([], 1, None, 'x'):
            result = subprocess.run([sys.executable, str(SCRIPT), 'pre'], input=json.dumps(payload), text=True, capture_output=True,
                                    env={**os.environ, 'USERPROFILE': str(self.home), 'HOME': str(self.home)})
            self.assertEqual((0, ['systemMessage']), (result.returncode, [*json.loads(result.stdout)]))
            self.assertIn('checked nothing', result.stderr)
        rows = [json.loads(line) for file in (self.home / '.local/state/mcsock-agent/log').glob('*-None.jsonl') for line in file.read_text(encoding='utf-8').splitlines()]
        self.assertEqual(4, len([row for row in rows if row.get('decision') == 'error']))

    def test_parallel_hooks_lose_no_line(self):
        code = ('import sys; sys.path.insert(0, sys.argv[1]); import rule_hooks\n'
                'for number in range(60): rule_hooks.append(rule_hooks.Path(sys.argv[2]), {"id": number, "x": "y" * 300})')
        target = self.home / 'log.jsonl'
        jobs = [subprocess.Popen([sys.executable, '-c', code, str(SCRIPT.parent), str(target)]) for _ in range(5)]
        self.assertEqual([0] * 5, [job.wait() for job in jobs])
        lines = [line for file in self.home.glob('log*.jsonl') for line in file.read_text(encoding='utf-8').splitlines()]
        self.assertEqual(300, len([json.loads(line) for line in lines]))

    def test_audit_lists_what_slipped(self):
        self.repo(a_py='x = 1\n')
        self.events(*READY)
        self.assertIsNone(self.pre('Bash', extra={'tool_use_id': 'toolu_0'}, command='python fix.py'))
        (self.project / 'a.py').write_text('x = 2\n', encoding='utf-8')
        self.stopped()
        self.assertEqual('', self.stopped(event('Edit', file_path='x.md')))
        folder = self.home / '.local/state/mcsock-agent/log'
        cut = {'id': 'cut', 't': int(time.time() * 1000) - 600_000, 'agent': 'claude', 'session': 's1', 'event': 'Stop', 'cwd': str(self.project)}
        with next(folder.glob('*')).open('a', encoding='utf-8') as file:
            file.write(json.dumps(cut) + '\n' + json.dumps({**cut, 'id': 'crash', 'end': 1, 'error': 'KeyError x'}) + '\n{"torn')
        env = {**os.environ, 'USERPROFILE': str(self.home), 'HOME': str(self.home)}
        result = subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPT.with_name('hook_audit.py')), '7', 'my project'], capture_output=True, text=True, encoding='utf-8', env=env)
        self.assertEqual('', result.stderr)
        for text in ('my project', 'CRASH', 'KeyError x', 'CUT', 'LATE', 'python fix.py', 'OPEN', 'NOHOOK', '1 unreadable'):
            self.assertIn(text, result.stdout)

    def audit(self, *rows):
        import hook_audit
        found = []
        for number, item in enumerate(rows):
            base = {'id': str(number), 't': number, 'agent': 'codex', 'session': 's', 'event': 'PreToolUse', 'cwd': str(self.project), 'end': 1, 'decision': 'passed'}
            found.append({**base, **item})
        return [(kind, detail) for _, kind, detail in [*hook_audit.suspects(found), *hook_audit.unhooked(found)]]

    def test_audit_keeps_paths_until_the_check_ends(self):
        self.repo(a_py='x = 1\n')
        code = {'code': [str(self.project / 'src' / 'a.py')], 'call': 'c1'}
        self.assertEqual([], self.audit(code, {'event': 'Stop', 'decision': 'reminded', 'changed': ['src/a.py'], 'git': 'ok'},
                                        {'event': 'Stop', 'changed': ['src/a.py'], 'git': 'ok', 'again': True, 'left': []}))
        self.assertEqual(['LATE'], [kind for kind, _ in self.audit(code, {'event': 'Stop', 'decision': 'reminded', 'changed': ['a.py'], 'git': 'ok'},
                                                                   {'event': 'Stop', 'changed': ['a.py'], 'git': 'ok', 'left': []})])

    def test_audit_finds_a_codex_edit_without_a_check_before_it(self):
        after = {'event': 'PostToolUse', 'tool': 'apply_patch', 'call': 'c2', 'ok': True, 'code': [str(self.project / 'a.py')]}
        kinds = [kind for kind, _ in self.audit({'call': 'c1', 'tool': 'Bash'}, after, {'event': 'Stop', 'git': 'no snapshot'})]
        self.assertEqual({'NOHOOK', 'NOBASE'}, set(kinds))
        self.assertEqual([], self.audit({'call': 'c2', 'tool': 'apply_patch'}, after))
        held, again = {'event': 'Stop', 'git': 'no snapshot', 'decision': 'reminded'}, {'event': 'Stop', 'git': 'no snapshot', 'again': True}
        self.assertEqual(1, [kind for kind, _ in self.audit(after, held, again)].count('NOBASE'))
        self.assertNotIn('NOBASE', [kind for kind, _ in self.audit(after, {**held, 'git': 'ok'}, again)])

    def test_audit_survives_damaged_rows(self):
        import hook_audit
        import rule_hooks
        folder = self.home / 'log'
        folder.mkdir()
        now = int(time.time() * 1000)
        good = {'id': 'g', 't': now, 'event': 'PreToolUse', 'agent': 'claude', 'session': 's', 'cwd': str(self.project), 'action': 'a\u2028b', 'transcript': str(self.log)}
        self.log.write_text(json.dumps({'message': {'content': [None, {'type': 'tool_use', 'name': 'Bash'}, {'type': 'tool_use', 'name': 'Edit', 'id': 5}]}}) + '\n', encoding='utf-8')
        bad = [{'id': 'b', 't': now, 'end': 1}, {**good, 'id': 'c', 't': None}, {**good, 'id': 'd', 'ms': '125'}, {**good, 'id': 'e', 'cwd': 42}, {**good, 'id': 'f', 'code': 5},
               {**good, 'id': 'h', 'event': 'Stop', 'end': 1, 'changed': [None]}, {**good, 'id': 'i', 'session': ['s']}, [1], 'x']
        (folder / 'a.jsonl').write_text('\n'.join(json.dumps(item, ensure_ascii=False) for item in (good, *bad)) + '\n', encoding='utf-8')
        with unittest.mock.patch.object(rule_hooks, 'LOG', folder):
            rows, broken = hook_audit.load(1, '')
            hook_audit.main(1)
        self.assertEqual((['g'], 9), ([item['id'] for item in rows], broken))
        self.assertEqual([], list(hook_audit.unhooked(rows)))

    def test_stop_checks_share_one_time_limit(self):
        import rule_hooks
        with unittest.mock.patch.dict(rule_hooks.CLOCK, end=time.monotonic() + 5):
            self.assertLessEqual(rule_hooks.time_left(45), 5)
        with unittest.mock.patch.dict(rule_hooks.CLOCK, end=time.monotonic() - 5):
            self.assertEqual(1, rule_hooks.time_left(45))
        with unittest.mock.patch.dict(rule_hooks.CLOCK, clear=True):
            self.assertEqual(45, rule_hooks.time_left(45))

    def test_text_after_an_indented_marker_is_not_a_command(self):
        import rule_hooks
        self.assertFalse(rule_hooks.does('Bash', {'command': 'cat <<EOF\n  EOF\ngh search code x\nEOF'}, 'research'))
        self.assertTrue(rule_hooks.does('Bash', {'command': 'cat <<-EOF\n\tEOF\ngh search code x'}, 'research'))

    def test_log_keeps_check_output_out(self):
        import rule_hooks
        with unittest.mock.patch.object(rule_hooks, 'LOG', self.home / 'log'):
            rule_hooks.logged('claude', 'Stop', {'session_id': 's'}, lambda: {'decision': 'block', 'reason': 'a\nscripts/check-icm.ps1 failed:\nhunter22'})
        text = next((self.home / 'log').glob('*')).read_text(encoding='utf-8')
        self.assertNotIn('hunter22', text)
        self.assertIn('check-icm.ps1 failed', text)

    def targets(self, command, cwd='C:/work/app'):
        import rule_hooks
        base = Path(cwd).resolve()
        return [path.relative_to(base).as_posix() if path.is_relative_to(base) else path.as_posix()
                for path in rule_hooks.shell_writes(command, cwd)[0] if rule_hooks.language(path) in rule_hooks.CODE]

    def test_text_that_is_written_is_not_a_target(self):
        for command in ("Set-Content -Path README.md -Value 'tools/graphify/x.py'", "Set-Content notes.md 'fixed app.py'",
                        "Add-Content -Path notes.md -Value (Get-Content a.py)", "Set-Content -Path 'my notes.md' \"see app.py\"",
                        "New-Item -Path notes.md -Value 'see app.py'", 'Set-Content -Path a.md -Value "one\ntwo app.py"',
                        "sed -n '/x-id/p' src/app.py", 'Copy-Item a.py -Destination backup', 'Copy-Item a.py -Destination b.txt -Force'):
            self.assertEqual([], self.targets(command), command)
        for command in ("Set-Content -Path a.py -Value 'x'", "Set-Content -Value 'x' -Path a.py", "Set-Content -Value 'see b.md' a.py",
                        "'x' | Set-Content -Encoding utf8 -NoNewline a.py", "'x' | Out-File -FilePath a.py -Append", "Set-Content a.py 'see b.py'",
                        "New-Item -ItemType File -Path a.py -Value 'x'", "New-Item a.py -Value 'x'", 'Set-Content -Value "one\ntwo" -Path a.py',
                        "sed -Ei 's/a/b/' a.py", "sed -i.bak 's/a/b/' a.py", "sed --in-place 's/a/b/' a.py", "sed -n -i '1p' a.py",
                        'echo x 1> a.py', 'make &> a.py', 'make &>> a.py', 'Copy-Item b.py a.py -Force', 'Move-Item -Path b.py -Destination a.py -Force',
                        'cp b.py a.py 2>/dev/null || true', 'cp b.py a.py > log.txt 2>&1'):
            self.assertEqual(['a.py'], self.targets(command), command)
        self.assertEqual(['Dockerfile'], self.targets("echo 'FROM x' > \"Dockerfile\""))
        self.assertEqual(['sub/Makefile'], self.targets("cat > 'sub/Makefile' <<'E'\nall:\nE"))

    def test_only_text_that_runs_is_a_script(self):
        code = "open('a.py', 'w').write('x')"
        for command in (f"cat > notes.md <<'E'\nUse {code}\nE", f"cat > notes.md <<\\E\nUse {code}\nE", f"tee notes.md <<'E'\n{code}\nE\ngit add notes.md",
                        f'git commit -m "Use {code}"', f"git commit -F - <<'E'\n{code}\nE", f"Set-Content notes.md @'\n{code}\n'@"):
            self.assertEqual([], self.targets(command), command)
        for command in (f"python - <<'E'\n{code}\nE", f"cat <<'E' | python3 -\n{code}\nE", f'python -c "{code}"', f"C:/v/Scripts/python.exe - <<'E'\n{code}\nE",
                        f"\"$PY\" - <<'E'\n{code}\nE", f"cat > /tmp/fix.py <<'E'\n{code}\nE\npython /tmp/fix.py", f'git status; python -c "{code}"',
                        f"$code = @'\n{code}\n'@\n$code | python -"):
            self.assertIn('a.py', self.targets(command), command)
        self.load_skill()
        chart = 'import matplotlib.pyplot as plt\nplt.plot([1])'
        for command in (f"cat > README.md <<'E'\n{chart}\nE", f'git commit -m "{chart}"'):
            self.assertIsNone(self.pre('Bash', command=command), command)
        self.assertIn('craft-floor.md', self.pre('Bash', command=f"cat > {self.home.as_posix()}/c.txt <<'E'\n{chart}\nE\npython {self.home.as_posix()}/c.txt"))
        doc = "cat > notes.md <<'E'\nopen('tools/graphify/a.py', 'w')\nE"
        self.assertIsNone(self.pre('Bash', cwd=REPO, command=doc))

    def test_only_names_near_the_script_are_possible_targets(self):
        import rule_hooks
        script = "import sys\nopen(sys.argv[1], 'w').write('x')"

        def named(command):
            return [path.name for path in rule_hooks.shell_writes(command, 'C:/work/app')[1]]

        for command in (f"python - <<'E'\n{script}\nE\npython scripts/test_a.py; git diff src/b.py", f"python scripts/test_a.py > /tmp/o.txt\npython - /tmp/o.txt <<'E'\n{script}\nE",
                        f"for s in a b; do python scripts/test_$s.py; done\npython - <<'E'\n{script}\nE", f'python -c "{script}" /tmp/o.txt\npython scripts/test_a.py'):
            self.assertEqual([], named(command), command)
        for command in (f"python - src/a.py <<'E'\n{script}\nE", f"F=src/a.py; python - \"$F\" <<'E'\n{script}\nE", f"F=src/a.py\npython - $F <<'E'\n{script}\nE",
                        f"for f in src/a.py b.txt\ndo\npython - $f <<'E'\n{script}\nE\ndone", f"cat > /tmp/fix.py <<'E'\n{script}\nE\npython /tmp/fix.py src/a.py",
                        "python - <<'E'\nfor p in ['src/a.py']:\n    open(p, 'w').write('x')\nE", f"cat <<'E' | python3 - src/a.py\n{script}\nE",
                        f'python -c "{script}" src/a.py', f"$code = @'\n{script}\n'@\n$code | python - src/a.py", "$f = Pick 'src/a.py'\n[IO.File]::WriteAllText($f, 'x')"):
            self.assertIn('a.py', named(command), command)

    def test_slide_code_inside_text_is_not_a_look(self):
        import rule_hooks
        deck = 'from pptx import Presentation\nfrom pptx.util import Inches\nPresentation().slides.add_slide(1).shapes.add_textbox(Inches(1), 1, 1, 1)'
        folder = str(self.project)
        test = f"DECK = {deck!r}\nCASES = [('x', DECK)]\n"
        (self.project / 'check.py').write_text(test, encoding='utf-8')
        (self.project / 'deck.py').write_text(deck, encoding='utf-8')
        edits = f'from pathlib import Path\np = Path("check.py")\np.write_text(p.read_text() + r"""\n{test}""")'
        for tool, given in (('Write', {'file_path': f'{folder}/check.py', 'content': test}),
                            ('Edit', {'file_path': f'{folder}/check.py', 'old_string': 'CASES = []', 'new_string': "CASES = ['x.add_slide(1)']"}),
                            ('Bash', {'command': f"python - <<'E'\n{edits}\nE"}), ('Bash', {'command': f"cat > check.py <<'E'\n{test}\nE"}),
                            ('Bash', {'command': f"cat > /tmp/fix.py <<'E'\n{edits}\nloop = 'a; grep OK b'\nlast = 'c' + (1 and 'd')\nE\npython /tmp/fix.py"})):
            self.assertIsNone(rule_hooks.visual(tool, given, folder), given)
        node = "const P = require('pptxgenjs'); const d = new P(); d.addSlide().addText('x')"
        written = f"python - <<'E'\nopen('s.py', 'w').write('''{deck}''')\nE"
        patched = "python - <<'E'\nfrom pathlib import Path\np = Path('deck.py')\np.write_text(p.read_text().replace('x', 'y.add_slide(2)'))\nE"
        for tool, given in (('Write', {'file_path': f'{folder}/check.py', 'content': deck}), ('Edit', {'file_path': f'{folder}/deck.py', 'old_string': 'x', 'new_string': 'y.add_slide(2)'}),
                            ('Write', {'file_path': f'{folder}/s.js', 'content': node}), *(('Bash', {'command': command}) for command in (
                                f"python - <<'E'\n{deck}\nE", written, f"python - <<'E'\nopen('s.txt', 'w').write({deck!r})\nE", f'python -c "{deck}"', f"cat > s.py <<'E'\n{deck}\nE\npython s.py",
                                f"node - <<'E'\n{node}\nE", f'node -e "{node}"', f"printf '{deck}' > s.py", f"python - <<'E'\n{deck}\nif broken\nE", patched))):
            self.assertEqual('other', rule_hooks.visual(tool, given, folder), given)

    def test_quoted_arrow_is_not_a_redirect(self):
        for command in ('grep -n "x > a.py" b.txt', "rg '> tools/graphify/x.py' docs", 'cat b | grep.exe "> a.py"', 'git commit -m "x > a.py"',
                        "Select-String -Pattern 'x > a.py' b.txt", 'echo "see x > a.py" > notes.md', 'echo "one\ntwo > a.py"'):
            self.assertEqual([], self.targets(command), command)
        for command in ('echo "x > b.py" > a.py', 'echo "x" > "a.py"', 'grep "x" b.txt >> \'a.py\'', 'bash -c "echo x > a.py"', 'echo "echo x > a.py" | bash',
                        'echo "$(date > a.py)"', "powershell -Command 'echo x > a.py'", 'echo "x" | tee "a.py"', 'git show HEAD:b.py > "a.py"',
                        '''test "$(grep -c 'x' "b.txt")" = 4; echo 'x' > a.py; echo "y"''',
                        '''echo "open('a.py', 'w')" | python -'''):
            self.assertEqual(['a.py'], self.targets(command), command)

    def test_script_paths_follow_cd_and_variables(self):
        code = "open('a.py', 'w').write('x')"
        self.assertEqual(['a.py'], self.targets(f'python -c "{code}"; cd /tmp'))
        self.assertEqual(['sub/a.py'], self.targets(f'cd sub && python -c "{code}"; cd ..'))
        with unittest.mock.patch.dict(os.environ, USERPROFILE='C:/work/app', HOME='C:/work/app'):
            self.assertEqual(['x/a.py'], self.targets("$f = \"$env:USERPROFILE/x/a.py\"; [IO.File]::WriteAllText($f, 'x')"))
            self.assertEqual(['x/a.py'], self.targets('python -c "open(\'$HOME/x/a.py\', \'w\')"'))

    def test_new_look_is_seen_in_every_tool(self):
        import rule_hooks
        gui = "import tkinter as tk\ntk.Button(fg_color='red').pack()"
        folder = str(self.project)
        (self.project / 'app.py').write_text('x = 1\n', encoding='utf-8')
        view = {'file_path': f'{folder}/view.tsx', 'old_string': 'a'}
        for look, tool, given in (
                ('ui', 'Bash', {'command': f"cat > gui.py <<'E'\n{gui}\nE"}),
                ('ui', 'Edit', {'file_path': f'{folder}/app.py', 'old_string': 'x = 1', 'new_string': gui}),
                ('other', 'NotebookEdit', {'notebook_path': f'{folder}/c.ipynb', 'new_source': 'import matplotlib.pyplot as plt\nplt.plot([1])'}),
                (None, 'Edit', {**view, 'new_string': 'const [n, setN] = useState<number>(0)'}),
                (None, 'Edit', {**view, 'new_string': 'export async function load(): Promise<User> { return get<User>() }'}),
                ('ui', 'Edit', {**view, 'new_string': 'return <App/>'}), ('ui', 'Edit', {**view, 'new_string': 'Hello<br/>'}),
                ('ui', 'Edit', {**view, 'new_string': '  <div>'})):
            self.assertEqual(look, rule_hooks.visual(tool, given, folder), given)

    def test_design_doc_in_a_folder_without_a_project(self):
        doc = self.project / 'DESIGN.md'
        doc.write_text('x', encoding='utf-8')
        page = {'file_path': str(self.project / 'index.html'), 'content': '<h1>Hi</h1>'}
        self.write_log(*READY, row('Skill', skill='ui-ux-pro-max'))
        self.assertIn('DESIGN.md', self.pre('Write', **page) or '')
        self.write_log(*READY, row('Skill', skill='ui-ux-pro-max'), row('Read', file_path=str(doc)))
        self.assertIsNone(self.pre('Write', **page))

    def test_windows_names_of_research_and_graph_commands(self):
        import rule_hooks
        source = '-c "import inspect, json; print(inspect.getsource(json))"'
        for need, command in (('graphify', 'C:\\u\\bin\\graphify.exe query "a"'), ('graphify', 'graphify.cmd query "a"'),
                              ('graphify', '& "C:\\my bin\\graphify.exe" query "a"'), ('graphify', 'cd x; graphify query a'),
                              ('research', 'curl.exe https://docs.python.org/3/'), ('research', 'Invoke-WebRequest https://docs.python.org/3/'),
                              ('research', '$r = iwr -Uri https://docs.python.org/3/'), ('research', f'python -X utf8 {source}'),
                              ('research', f'C:\\Python314\\python.exe {source}'), ('research', 'gh.exe search code x')):
            self.assertTrue(rule_hooks.does('PowerShell', {'command': command}, need), command)
        for need, command in (('graphify', 'graphify.cmd update .'), ('graphify', 'graphify status'), ('graphify', '"C:\\bin\\graphify.exe" install'),
                              ('graphify', 'echo graphify query a'), ('research', 'iwr http://localhost:3000/'), ('research', 'echo curl.exe https://x.io')):
            self.assertFalse(rule_hooks.does('PowerShell', {'command': command}, need), command)

    def test_file_put_in_place_with_an_old_time_is_a_change(self):
        self.repo(a_py='x = 1\n')
        ready = self.home / 'ready.py'
        ready.write_text('x = 2\n', encoding='utf-8')
        os.utime(ready, (time.time() - 60,) * 2)
        self.events(*READY)
        self.assertIsNone(self.pre('Bash', command='python scripts/apply.py'))
        shutil.copy2(ready, self.project / 'a.py')
        self.assertIn('no test run', self.stopped())

    def test_undone_commit_is_not_a_change(self):
        self.repo(a_py='x = 1\n')
        (self.project / 'a.py').write_text('x = 2\n', encoding='utf-8')
        subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qam', 'y'], cwd=self.project, check=True)
        os.utime(self.project / 'a.py', (time.time() - 60,) * 2)
        self.events(*READY)
        self.assertIsNone(self.pre('Bash', command='python scripts/apply.py'))
        subprocess.run(['git', 'reset', '-q', '--soft', 'HEAD~1'], cwd=self.project, check=True)
        self.assertEqual('', self.stopped())

    def test_saved_diff_is_found_by_any_spelling(self):
        self.repo(a_py='x = 1\n')
        saved = self.home / 'saved.txt'
        saved.write_text('diff --git a/a.py b/a.py\n', encoding='utf-8')
        cut = event('Bash', f'<persisted-output>\nOutput too large (44KB). Full output saved to: {saved}\n\nPreview', command='git diff')
        posix = saved.as_posix()
        for number, reader in enumerate((event('Read', file_path=posix.lower()), event('Bash', command=f'cat /{posix[0].lower()}{posix[2:]}'))):
            self.events(*READY)
            self.assertIsNone(self.pre('Bash', command='python scripts/fix.py'))
            (self.project / 'a.py').write_text(f'x = {number + 2}\n', encoding='utf-8')
            self.assertNotIn('full diff', self.stopped(event('Bash', '3 passed', command='pytest'), cut, reader))

    def test_later_turn_without_git_is_not_blamed(self):
        given = {'file_path': str(self.project / 'a.py'), 'content': 'x = 1\n'}
        self.write_log(*READY)
        self.assertIsNone(self.pre('Write', **given))
        done = event('Write', **given), event('Bash', '3 passed', command='pytest -q')
        self.assertEqual('', self.stopped(*done))
        failed = event('Bash', 'Exit code 1\n1 failed', error=True, command='pytest slow')
        self.assertEqual('', self.stopped(*done, failed))
        self.assertIsNone(self.pre('Write', **given))
        self.assertIn('no test run', self.stopped(*done, failed, event('Write', **given)))

    def test_shortened_diff_and_installed_test_tool_do_not_count(self):
        import rule_hooks
        two = 'diff --git a/a.py b/a.py\nindex 1..2 100644'
        for command, text, names in (('git diff | head -2', two, []), ('git diff | head -3', two, ['a.py']), ('git diff | cat', two, ['a.py']),
                                     ("git diff | head -50 | grep '^diff '", two, []), ('git diff | cat | grep x', two, [])):
            self.assertEqual(names, rule_hooks.diff_files(command, text), command)
        for command, tested in (('python -m pip install pytest', None), ('uv run pip install pytest', None), ('python -m pip show pytest', None),
                                ('python -m pytest -q', True), ('uv run --with x pytest', True), ('coverage run -m pytest', True)):
            self.assertEqual(tested, rule_hooks.test_result(command, 'fine'), command)

    def test_escaped_heredoc_stays_out_of_the_log(self):
        import rule_hooks
        for start in ('<<\\EOF', '<<-\\EOF', '<< \\EOF'):
            self.assertNotIn('hunter22', rule_hooks.hide(f'cat > a.md {start}\nhunter22\nEOF\nls'))

    def test_design_is_checked_once_per_edit(self):
        import rule_hooks
        tool, move = 'mcp__0f__edit-design-v2', 'ops.push(move({locator_id:"a"}));'
        guide = row('Read', file_path='C:/r/design/impeccable/reference/craft-floor.md')
        self.write_log(guide)
        self.assertIsNone(self.pre(tool, code=move))
        self.write_log(guide, row(tool, code=move))
        self.assertIn('looked', self.hook('stop')['reason'])
        with unittest.mock.patch.object(rule_hooks, 'STATE', self.home / '.local/state/mcsock-agent/hooks'):
            self.assertFalse(rule_hooks.mark('s1', 'design edited').exists())
        self.assertIsNone(self.pre(tool, code=move))
        self.write_log(guide, row(tool, code=move), row(tool, code=move))
        self.assertIn('looked', self.hook('stop')['reason'])

    def test_checks_end_before_the_hook_is_killed(self):
        import rule_hooks
        with unittest.mock.patch.object(rule_hooks, 'LOG', self.home / 'log'), unittest.mock.patch.dict(rule_hooks.CLOCK):
            for name, most in (('PreToolUse', 15), ('SessionStart', 15), ('Stop', 50)):
                left = []
                rule_hooks.logged('claude', name, {'session_id': 's'}, lambda: left.append(rule_hooks.time_left(99)))
                self.assertTrue(most - 2 < left[0] <= most, (name, left))
        with unittest.mock.patch('subprocess.run', side_effect=subprocess.TimeoutExpired('git', 1)) as run:
            self.assertIsNone(rule_hooks.code_files(REPO))
            self.assertIn('timeout', run.call_args.kwargs)

    def test_agent_does_not_read_the_main_log_for_its_own_skills(self):
        import rule_hooks
        child = self.log.with_suffix('') / 'subagents/agent-a1.jsonl'
        child.parent.mkdir(parents=True)
        child.write_text('', encoding='utf-8')
        data = {'session_id': 's1', 'agent_id': 'a1', 'transcript_path': str(self.log)}
        with (unittest.mock.patch.object(rule_hooks, 'STATE', self.home / 'state'),
              unittest.mock.patch.object(rule_hooks, 'finished_calls', return_value=[]) as read):
            rule_hooks.missing(data, ['ponytail'])
            self.assertEqual([child], [call.args[0] for call in read.call_args_list])


if __name__ == '__main__':
    unittest.main()
