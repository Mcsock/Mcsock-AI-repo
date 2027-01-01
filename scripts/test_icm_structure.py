from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
CONTRACT = '---\ntitle: x\n---\n\n# x\n\n{}\n\n## Inputs\n- x\n\n## Check\nx\n'
LINKS = '\n'.join(f'- [{name}]({name}/CONTEXT.md)' for name in ('skills', 'design', 'tools', '_shared', 'scripts', 'specs'))
SAMPLE = {
    'AGENTS.md': '# x\n\nThis repo holds 4 vendored repos.\n\n[MCP](mcp-servers/CONTEXT.md)\n',
    'CLAUDE.md': '@AGENTS.md\n',
    'GEMINI.md': '@./AGENTS.md\n',
    'README.md': 'It has **4 upstream repositories**.\n\n| [`skills/`](./skills/CONTEXT.md) (1) | x |\n',
    'CONTEXT.md': CONTRACT.format(LINKS),
    '.gitignore': 'build/\n',
    '.specify/memory/constitution.md': '# Rules\n',
    '_shared/CONTEXT.md': CONTRACT.format('| Guide |\n|---|\n| [guide](guide.md) |'),
    '_shared/guide.md': '# Guide\n\n## Same\n\n## Same\n\n## Làm `gì` & [ở](x) đâu?\n\n<a id="own"></a>\n\n```\n## Not a heading\n```\n',
    'scripts/CONTEXT.md': CONTRACT.format('x'),
    'scripts/sync-upstream.ps1': ''.join(f'    [PSCustomObject]@{{ Cat = "{shelf}";  Name = "{shelf}-pack";  Url = "x" }},\n' for shelf in ('skills', 'design', 'mcp-servers', 'tools')),
    'specs/CONTEXT.md': CONTRACT.format('| Feature |\n|---|\n| [001-a](001-a/spec.md) |'),
    'specs/001-a/spec.md': '# a\n',
    'build/x.txt': 'x\n',
    **{f'{shelf}/CONTEXT.md': CONTRACT.format(f'It has 1 vendored item.\n\n| Name | Entry |\n|---|---|\n| `{shelf}-pack` | [open]({shelf}-pack/README.md) |') for shelf in ('skills', 'design', 'mcp-servers', 'tools')},
    **{f'{shelf}/{shelf}-pack/README.md': '# pack\n\n## Use it\n' for shelf in ('skills', 'design', 'mcp-servers', 'tools')},
}
EXCEPTION = '\n## Broken on purpose\n- `{}`: the upstream file is long.\n'


class StructureTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / 'my repo'
        for name, text in SAMPLE.items():
            self.put(name, text)
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)

    def put(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8', newline='\n')

    def add(self, name, text):
        self.put(name, (self.root / name).read_text(encoding='utf-8') + text)

    def check(self, *found):
        docs = [str(path) for path in self.root.rglob('*.md') if '-pack' not in path.parts[-2]]
        done = subprocess.run([sys.executable, '-I', str(HERE / 'icm_structure.py'), str(self.root), *docs], capture_output=True, encoding='utf-8')
        self.assertEqual((sorted(found), int(bool(found))), (sorted(done.stdout.splitlines()) if found else [], done.returncode), done.stdout + done.stderr)

    def test_a_correct_repo(self):
        self.check()

    def test_folder_without_a_complete_contract(self):
        self.put('fresh/a.txt', 'x\n')
        self.put('.hidden/a.txt', 'x\n')
        self.put('_shared/CONTEXT.md', SAMPLE['_shared/CONTEXT.md'].replace('## Check', '## Checks'))
        self.put('specs/CONTEXT.md', SAMPLE['specs/CONTEXT.md'].replace('## Inputs', 'Inputs').replace('---\n', '', 1))
        self.check('fresh/CONTEXT.md: missing', '_shared/CONTEXT.md: no ## Check', 'specs/CONTEXT.md: no ## Inputs', 'specs/CONTEXT.md: no frontmatter')

    def test_guide_and_feature_without_a_row(self):
        self.put('_shared/new.md', '# new\n')
        self.put('specs/002-b/spec.md', '# b\n')
        self.add('specs/CONTEXT.md', '\nThe text names [002-b](002-b/spec.md).\n')
        self.check('_shared/new.md: no row in _shared/CONTEXT.md', 'specs/002-b: no row in specs/CONTEXT.md')

    def test_long_constitution_and_guide(self):
        self.put('.specify/memory/constitution.md', 'x' * 32004)
        self.put('_shared/guide.md', 'x\n' * 16002)
        self.check('.specify/memory/constitution.md: 8001 tokens, the limit is 8000', '_shared/guide.md: 8001 tokens, the limit is 8000')
        self.put('.specify/memory/constitution.md', 'x' * 32000)
        self.put('_shared/guide.md', 'x\r\n' * 15000)
        self.check()

    def test_vendored_folders_and_the_sync_list(self):
        self.put('tools/other/README.md', 'x\n')
        self.put('scripts/sync-upstream.ps1', SAMPLE['scripts/sync-upstream.ps1'].replace('design-pack', 'gone'))
        self.put('AGENTS.md', SAMPLE['AGENTS.md'].replace('4', '5'))
        self.put('README.md', SAMPLE['README.md'].replace('4', '5'))
        self.put('tools/CONTEXT.md', SAMPLE['tools/CONTEXT.md'].replace('has 1', 'has 2'))
        self.check('tools/other: not in scripts/sync-upstream.ps1', 'design/design-pack: not in scripts/sync-upstream.ps1', 'design/gone: in scripts/sync-upstream.ps1 but not on the disk')

    def test_routes_to_the_contracts(self):
        self.put('AGENTS.md', SAMPLE['AGENTS.md'].replace('(mcp-servers/CONTEXT.md)', '(CONTEXT.md)'))
        self.put('CONTEXT.md', SAMPLE['CONTEXT.md'].replace('(tools/CONTEXT.md)', '(README.md)') + '\n[MCP](mcp-servers/CONTEXT.md)\n')
        self.check('AGENTS.md: no link to mcp-servers/CONTEXT.md', 'AGENTS.md: no link to tools/CONTEXT.md')

    def test_anchors(self):
        good = ('#here', 'guide.md#same', 'guide.md#same-1', 'guide.md#làm-gì--ở-đâu', 'guide.md#l%C3%A0m-g%C3%AC--%E1%BB%9F-%C4%91%C3%A2u', 'guide.md#own',
                '../skills/skills-pack/README.md#use-it', 'https://example.com/a.md#x', '../scripts/sync-upstream.ps1#L3')
        bad = ('#gone', 'guide.md#same-2', 'guide.md#not-a-heading', '../skills/skills-pack/README.md#gone')
        self.add('_shared/CONTEXT.md', '\n# Here\n\n' + '\n'.join(f'[x]({link})' for link in good) + '\n\n`[x](#code)`\n\n```\n[x](#fence)\n```\n')
        self.check()
        self.add('_shared/CONTEXT.md', '\n'.join(f'[x]({link})' for link in bad))
        self.check(*(f'_shared/CONTEXT.md: no heading for {link}' for link in bad))
        done = subprocess.run([sys.executable, '-I', str(HERE / 'icm_structure.py'), str(self.root), '_shared/CONTEXT.md'], capture_output=True, encoding='utf-8')
        self.assertIn('_shared/CONTEXT.md: no heading for #gone', done.stdout, done.stderr)

    def test_number_of_vendored_repos(self):
        self.put('AGENTS.md', SAMPLE['AGENTS.md'].replace('4', '3'))
        self.put('README.md', SAMPLE['README.md'].replace('4', '34').replace('(1)', '(2)'))
        self.put('design/CONTEXT.md', SAMPLE['design/CONTEXT.md'].replace('has 1', 'has 9'))
        self.put('specs/001-a/spec.md', 'It had 2 vendored repos.\n')
        self.check('AGENTS.md: 3 vendored repos, but there are 4', 'README.md: 34 vendored repos, but there are 4', 'README.md: 2 vendored repos, but there are 1 in skills',
                   'design/CONTEXT.md: 9 vendored repos, but there are 1 in design')

    def test_second_copy_of_the_entry_file(self):
        self.put('CLAUDE.md', SAMPLE['AGENTS.md'])
        self.add('GEMINI.md', 'More text.\n')
        self.check('CLAUDE.md: must contain only @AGENTS.md', 'GEMINI.md: must contain only @AGENTS.md')

    def test_long_route(self):
        self.put('tools/tools-pack/README.md', 'x' * 31900)
        size = round(sum((self.root / name).stat().st_size for name in ('AGENTS.md', 'tools/CONTEXT.md', 'tools/tools-pack/README.md')) / 4)
        self.assertGreater(size, 8000)
        self.check(f'tools/CONTEXT.md: the route to tools-pack has {size} tokens. Record it under "Broken on purpose"')
        self.add('tools/CONTEXT.md', EXCEPTION.format('tools-pack'))
        self.check()
        self.add('design/CONTEXT.md', EXCEPTION.format('design-pack'))
        self.check('design/CONTEXT.md: the exception for design-pack is not necessary')

    def test_the_repo_check_runs_these_rules(self):
        for name in ('design/CONTEXT.md', '_shared/design-guide.md', '_shared/backend-guide.md', 'personal-config/CONTEXT.md'):
            self.put(name, SAMPLE.get(name, CONTRACT.format('x')))
        self.put('CONTEXT.md', CONTRACT.format(LINKS + '\n- [config](personal-config/CONTEXT.md)'))
        self.put('_shared/CONTEXT.md', CONTRACT.format('| Guide |\n|---|\n| [a](guide.md), [b](design-guide.md), [c](backend-guide.md) |'))
        self.put('_shared/guide.md', '# Guide\n')
        run = lambda: subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(HERE / 'check-icm.ps1'), '-Root', str(self.root)], capture_output=True, text=True, errors='replace')
        done = run()
        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        self.put('fresh/a.txt', 'x\n')
        self.put('CLAUDE.md', 'A copy.\n')
        done = run()
        self.assertEqual(1, done.returncode)
        self.assertIn('fresh/CONTEXT.md: missing\nCLAUDE.md: must contain only @AGENTS.md', done.stdout)

    def links(self, script, *skipped):
        watch = "import runpy, sys; sys.addaudithook(lambda event, given: event == 'os.scandir' and print('opened', given[0], file=sys.stderr)); sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')"
        done = subprocess.run([sys.executable, '-I', '-X', 'utf8', '-c', watch, str(HERE / script), str(self.root), *(part for name in skipped for part in ('--skip', name))], capture_output=True, encoding='utf-8')
        return (done.stdout, done.returncode), {Path(line.removeprefix('opened ')).name for line in done.stderr.splitlines()}

    def test_the_links_check_does_not_open_a_skipped_folder(self):
        for name in ('tools/big-pack/deep', '.hidden/deep', 'node_modules/deep', 'docs/raw/deep', 'docs/bài viết', 'docs/big-pack.d'):
            self.put(f'{name}/a b.md', '[x](missing.md)\n')
        self.put('docs/LOUD.MD', '[x](missing.md) [y](bài%20viết/a%20b.md)\n')
        self.put('docs/big-pack.md', '[x](missing.md)\n')
        (wanted, everything), (found, opened) = (self.links(script, 'big-pack') for script in ('../_tools/links.py', 'icm_links.py'))
        self.assertEqual(wanted, found)
        self.assertIn('docs/bài viết/a b.md: missing.md', found[0])
        self.assertIn('deep', everything)
        self.assertEqual(set(), opened & {'big-pack', 'deep', '.hidden', 'node_modules', 'raw'})
        self.assertLessEqual({'docs', 'bài viết', 'big-pack.d'}, opened)

    def test_the_repo_check_examines_new_documents(self):
        for name in ('_shared/old.md', '_shared/gone.md'):
            self.put(name, 'One; two.\n')
        subprocess.run(['git', '-C', str(self.root), 'add', '.'], check=True, capture_output=True)
        (self.root / '_shared/gone.md').unlink()
        for name in ('_shared/new one.md', 'build/ignored.md', 'tools/tools-pack/vendored.md', '_shared/new.txt'):
            self.put(name, 'One; two.\n')
        done = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(HERE / 'check-icm.ps1'), '-Root', str(self.root)], capture_output=True, text=True, errors='replace')
        self.assertEqual({'old.md', 'new one.md'}, {Path(line.partition('.md:')[0] + '.md').name for line in done.stdout.splitlines() if 'semicolon' in line}, done.stdout + done.stderr)

    def test_the_repo_check_gives_the_text_of_one_run_of_the_linter(self):
        names = [f'docs/{name}.md' for name in ('a', 'b', 'c d', 'known \u1ed9', 'e', 'f')]
        for name in names:
            self.put(name, f'One; two.\n\n{"Go. " * len(name)}\n')
        subprocess.run(['git', '-C', str(self.root), 'add', '.'], check=True, capture_output=True)
        for name in ('docs/new \u1ed9.md', 'docs/z.md'):
            self.put(name, 'One; two. Three; four.\n')
            names.append(name)
        docs = [name for name in SAMPLE if name.endswith('.md') and '-pack/' not in name] + names
        plain = lambda text: sorted(''.join(letter for letter in line if ' ' <= letter <= '~' and letter != '?') for line in text.splitlines() if line)
        wanted = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(HERE.parent / 'skills/asd-ste100/scripts/ste-lint.py'), '--disable', 'passive-voice,present-perfect,synonym-rotation', *(str(self.root / name) for name in docs)], capture_output=True, encoding='utf-8')
        done = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(HERE / 'check-icm.ps1'), '-Root', str(self.root)], capture_output=True, text=True, errors='replace')
        self.assertIn('10 violations', wanted.stdout)
        self.assertEqual((1, plain(wanted.stdout)), (done.returncode, plain('\n'.join(done.stdout.splitlines()[1:]))), done.stderr)


if __name__ == '__main__':
    unittest.main()
