from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unicodedata
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import agy_hooks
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
        usual = patch.dict(os.environ)
        usual.start()
        self.addCleanup(usual.stop)
        for name in rules.MOVED.values():
            os.environ.pop(name, None)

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

    def computer(self):
        put = lambda name, text='x\n': ((self.home / name).parent.mkdir(parents=True, exist_ok=True), (self.home / name).write_text(text, encoding='utf-8'))
        for name in ('.claude/skills/icm-architect', '.claude/skills/ponytail', '.claude/skills/speckit-specify', '.claude/skills/research', '.claude/skills/code-review',
                     '.claude/skills/graphify', '.claude/skills/agent-desktop', '.codex/skills/ponytail', '.codex/skills/.system/imagegen', '.gemini/config/skills/ponytail',
                     '.gemini/config/plugins/flutter/skills/dart-run', 'my project/.claude/skills/shop-rules', 'my project/.agents/skills/cart-rules',
                     '.codex/plugins/cache/market/pager/1.0/skills/page-out', 'cache/codex/skills/codex-prompting', 'cache/off/skills/off-skill'):
            put(f'{name}/SKILL.md')
        for name in ('cache/codex/commands/review.md', '.claude/commands/ship.md', '.local/bin/specify.exe', '.local/bin/graphify.cmd', '.local/bin/rizin', 'AppData/Roaming/npm/ctx7.ps1',
                     'AppData/Roaming/npm/codex.cmd', 'AppData/Roaming/npm/codex.ps1'):
            put(name)
        put('.claude/plugins/installed_plugins.json', json.dumps({'plugins': {f'{name}@m': [{'installPath': str(self.home / 'cache' / name)}] for name in ('codex', 'off')}}))
        put('.claude/settings.json', json.dumps({'enabledPlugins': {'codex@m': True, 'off@m': False}}))
        put('.claude.json', json.dumps({'mcpServers': {'atlas': {}}}))
        put('my project/.mcp.json', json.dumps({'mcpServers': {'shop db': {}}}))
        put('.codex/config.toml', '[mcp_servers.rea]\ncommand = "x"\n[plugins."pager@market"]\nenabled = true\n')
        put('.gemini/config/mcp_config.json', json.dumps({'mcpServers': {'maps': {}}}))
        self.git('init', '-q')

    def tables(self):
        head = '# shelf\n\n| not | a row |\n\n| Name | Entry | Load when |\n|---|:--|---|\n'
        for name, text in {'skills/CONTEXT.md': head + '| `sample-pack` | [open](sample-pack/README.md) | x |\n| `ponytail` | [open](ponytail/README.md) | x |\n'
                                                       '| `flow-pack` | [open](flow-pack/skills/graphify/SKILL.md) | x |\n| plain-pack | none | x |\n| `gone-pack` | [open](gone/README.md) | x |\n'
                                                       '| `google-demo-lab` | [open](sample-pack/README.md) | x |\n| `karpathy-skills` | [open](sample-pack/README.md) | x |\n| `ui-ux-pro-max` | none | x |\n'
                                                       '| `red-pair-one` | none | x |\n| `red-pair-two` | none | x |\n| `spec-kit` | [open](sample-pack/README.md) | x |\n\n| `late` | x |\n',
                           'design/CONTEXT.md': head + '| `sample-pack` | [open](other.md) | x |\n| `scene.js` | [open](scene.js/llms.txt) | x |\n| `far-pack` | [open](../mcp-servers/map-server/README.md) | x |\n',
                           'mcp-servers/CONTEXT.md': head + '| `map-server` | [open](map-server/README.md) | x |\n| `rea` | [open](rea/README.md) | x |\n| `figma-context-mcp` | [open](rea/README.md) | x |\n',
                           **dict.fromkeys(('skills/sample-pack/README.md', 'skills/ponytail/README.md', 'skills/flow-pack/skills/graphify/SKILL.md', 'design/other.md', 'design/scene.js/llms.txt',
                                            'mcp-servers/map-server/README.md', 'mcp-servers/rea/README.md'), 'x\n')}.items():
            path = self.home / 'repo' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding='utf-8')

    def of(self, agent, repo=None):
        own = {'claude': '.claude/skills', 'codex': '.codex/skills', 'agy': '.gemini/config/skills'}
        return patch.multiple(rules, REPO=repo or self.home / 'repo', AGENT=agent, SKILLS=self.home / own[agent], SETTINGS=self.home / '.claude/settings.json')

    def names(self, text, agent='claude', repo=None):
        with patch.object(Path, 'home', return_value=self.home), self.of(agent, repo):
            return [item['name'] for item in rules.named(text, self.project)]

    def test_names_in_a_request(self):
        self.computer()
        for text, wanted in (('dùng skill icm-architect rồi ponytail', ['icm-architect', 'ponytail']), ('ICM Architect, PONYTAIL và ponytail', ['icm-architect', 'ponytail']),
                             ('theo icm nhé', ['icm-architect']), ('dùng agent desktop mở app', ['agent-desktop']), ('dùng `ponytail`, **graphify**.', ['ponytail', 'graphify']),
                             ('/ponytail sửa theo graphify', ['ponytail', 'graphify']), ('gọi ／speckit-specify', ['speckit-specify']), ('Chạy specify, gọi /speckit-specify', ['speckit-specify']),
                             ('/no-such-skill làm đi', ['no-such-skill']), ('/codex:review', ['codex:review']), ('chạy codex:codex-prompting', ['codex:codex-prompting']), ('dùng rizin và ctx7', ['rizin', 'ctx7']),
                             ('theo shop-rules và cart-rules', ['shop-rules', 'cart-rules']), ('/research', ['research']), ('dùng skill research', ['research']), ('`research` skill', ['research']),
                             ('plugin codex', ['codex']), ('dùng tool specify', ['specify']), ('hỏi atlas và shop db', ['atlas', 'shop db']), ('/ship', ['ship']), ('/code-review', ['code-review'])):
            self.assertEqual(wanted, self.names(unicodedata.normalize('NFD', text)), text)

    def test_names_that_do_not_count(self):
        self.computer()
        self.assertEqual([], [text for text in (
            'hỏi codex và claude về research', 'chạy lại git push', 'dùng python', 'review giúp tôi, rồi code review', 'speckit là gì', '/compact', '/tmp/x và /c/Users', 'a/ponytail/b', r'C:\x\ponytail',
            'https://github.com/x/ponytail', '[ponytail](https://x.y)', '[ponytail](https://x.y/a_(b))', '```\nponytail\n```', '~~~\nponytail\n~~~', '````\n```\nponytail\n````', '<pasted_content id="a1">\nponytail <b>\n</pasted_content id="a1">', 'mở ponytail.md và icm-architect.zip',
            'my-ponytail, ponytail-extra', '<task-notification>graphify</task-notification>', 'off-skill và off', 'skills/ponytail', '~/.claude/skills/ponytail', 'v1/ponytail',
            '<b>', 'pager và flutter', '') if self.names(text)])

    def test_a_tool_that_is_only_the_target_does_not_count(self):
        self.computer()
        self.tables()
        for text, wanted in (('thêm nút xóa cho rizin đi', []), ('set up cho cái rizin dùm mình', []), ('sửa giao diện của con app rizin', []), ('add a button for the `rizin`', []), ('fix the menu of my rizin', []), ('Cho Atlas thêm bảng', []),
                             ('dùng rizin cho việc này', ['rizin']), ('viết cho xong rồi chạy rizin', ['rizin']), ('thêm nút cho rizin rồi chạy rizin', ['rizin']), ('làm cho mình cái rizin', ['rizin']),
                             ('cho tool rizin chạy', ['rizin']), ('cho cái con bản rizin', ['rizin']), ('cho, rizin', ['rizin']), ('làm xong cho\nrizin', ['rizin']), ('coho rizin', ['rizin']), ('thêm nút cho /rizin', ['rizin']), ('viết test cho ctx7 bằng rizin', ['rizin']),
                             ('viết docs cho ponytail', ['ponytail']), ('sửa lỗi của graphify', ['graphify']), ('sửa cho plugin codex', ['codex']), ('thêm mục cho map-server', ['map-server']), ('of sample-pack', ['sample-pack'])):
            for form in ('NFC', 'NFD'):
                self.assertEqual(wanted, self.names(unicodedata.normalize(form, text)), text)

    def test_names_of_each_agent(self):
        self.computer()
        with patch.object(Path, 'home', return_value=self.home):
            for agent, name, kinds, here in (('claude', 'ponytail', ['skill'], True), ('claude', 'graphify', ['skill', 'cli'], True), ('claude', 'imagegen', ['skill'], False), ('claude', 'codex', ['plugin', 'cli'], True),
                                             ('codex', 'speckit-specify', ['skill'], False), ('codex', 'graphify', ['cli'], True), ('codex', 'pager', ['plugin'], True), ('codex', 'pager:page-out', ['skill'], True),
                                             ('codex', 'rea', ['mcp'], True), ('codex', 'imagegen', ['skill'], True), ('codex', 'cart-rules', ['skill'], True), ('codex', 'shop-rules', ['skill'], False),
                                             ('agy', 'flutter', ['plugin'], True), ('agy', 'flutter:dart-run', ['skill'], True), ('agy', 'maps', ['mcp'], True), ('agy', 'cart-rules', ['skill'], True)):
                with self.of(agent):
                    item = rules.catalog(self.project)[name]
                    self.assertEqual((kinds, here), (item['kinds'], item['here']), (agent, name))
                    self.assertEqual(here and 'skill' in kinds, Path(item['file']).name == 'SKILL.md', (agent, name))
            with self.of('codex'):
                self.assertFalse({'atlas', 'maps', 'flutter'} & {*rules.catalog(self.project)})

    def test_names_in_the_tables(self):
        self.computer()
        self.assertEqual([], self.names('theo sample-pack, map-server'), 'no table')
        self.tables()
        for agent in ('claude', 'codex', 'agy'):
            self.assertEqual(['sample-pack', 'map-server', 'plain-pack', 'gone-pack', 'scene.js', 'ponytail'],
                             self.names('theo Sample Pack, map-server, plain-pack, gone-pack, scene.js. rồi ponytail, late, not', agent), agent)
        self.assertEqual(['scene.js'], self.names('/scene.js'))
        self.assertEqual([], self.names('mở src/scene.js, ./scene.js, scene.json, my-scene.js và sample-pack.md'))
        with patch.object(rules, 'COMMON', {*rules.COMMON, 'scene.js'}):
            for text, wanted in (('viết cảnh bằng scene.js', []), ('dùng skill scene.js', ['scene.js']), ('/scene.js', ['scene.js'])):
                self.assertEqual(wanted, self.names(text), text)

    def test_loose_names(self):
        self.computer()
        self.tables()
        for text, wanted in (('chạy samplepack rồi agentdesktop', ['sample-pack', 'agent-desktop']), ('dùng pony tail và ICMArchitect', ['ponytail', 'icm-architect']), ('dùng Sample_Pack', ['sample-pack']),
                             ('dùng scene js', ['scene.js']), ('/samplepack làm đi', ['sample-pack']), ('/demo-lab', ['google-demo-lab']), ('/red-pair', ['red-pair']), ('dùng demo lab', ['google-demo-lab']), ('dùng google lab.', ['google-demo-lab']), ('theo figma mcp', ['figma-context-mcp']), ('theo figma context', ['figma-context-mcp']),
                             ('theo karpathy nhé', ['karpathy-skills']), ('dùng ponytial, ponytai, ponnytail, ponytall', ['ponytail']), ('dùng ponytails', ['ponytail']), ('dùng skill karpaty', ['karpathy-skills']),
                             ('dùng tool pair', []), ('dùng red pair', []), ('dùng red-pair-one', ['red-pair-one']), ('dùng ui ux', []), ('dùng skill ui ux', ['ui-ux-pro-max'])):
            self.assertEqual(wanted, self.names(text), text)

    def test_loose_names_that_do_not_count(self):
        self.computer()
        self.tables()
        self.assertEqual([], [text for text in (
            'demo', 'lab', 'google', 'context mcp', 'the context of the code', 'lab demo', 'demo. lab', 'demo, lab', 'demo\nlab', 'my-demo-lab', 'demo-lab-two', 'src/demo-lab/a', 'pack', 'mẫu demo và lab', 'architect',
            'agent desktops', 'rizim', 'sửa ui ux của trang', 'iPhone 15 Pro Max', 'ponyta', 'pony', 'ponytaiils', 'a db') if self.names(text)])

    def test_family_of_a_table_item(self):
        self.computer()
        self.tables()
        with patch.object(Path, 'home', return_value=self.home), self.of('claude'):
            found = rules.catalog(self.project)
            self.assertEqual(['speckit-specify'], found['spec-kit']['family'])
            self.assertNotIn('family', found['sample-pack'])

    def test_items_of_the_tables(self):
        self.computer()
        self.tables()
        repo = self.home / 'repo'
        flow = {'claude': (['entry'], True, self.home / '.claude/skills/graphify/SKILL.md', 'graphify')}
        with patch.object(Path, 'home', return_value=self.home):
            for agent in ('claude', 'codex', 'agy'):
                with self.of(agent):
                    found = rules.catalog(self.project)
                    for name, wanted in (('sample-pack', (['entry'], True, repo / 'skills/sample-pack/README.md', None)), ('flow-pack', flow.get(agent, (['entry'], True, repo / 'skills/flow-pack/skills/graphify/SKILL.md', None))),
                                         ('plain-pack', (['entry'], False, '', None)), ('gone-pack', (['entry'], False, '', None)), ('map-server', (['entry', 'server'], True, repo / 'mcp-servers/map-server/README.md', None)),
                                         ('far-pack', (['entry', 'server'], True, repo / 'mcp-servers/map-server/README.md', None)),
                                         ('rea', ([*(['mcp'] if agent == 'codex' else []), 'entry', 'server'], True, repo / 'mcp-servers/rea/README.md', None))):
                        item = found[name]
                        self.assertEqual(wanted, (item['kinds'], item['here'], item['file'] and Path(item['file']), item.get('skill')), (agent, name))
                    self.assertEqual(['skill'], found['ponytail']['kinds'], agent)

    def test_all_names_of_the_real_tables(self):
        self.computer()
        rows = [name for shelf in rules.SHELVES for name in re.findall(r'(?m)^\| `([^`]+)`', (rules.REPO / shelf / 'CONTEXT.md').read_text(encoding='utf-8'))]
        names, repo = [*dict.fromkeys(rows)], rules.REPO
        libraries = ['astryx', 'shadcn-ui', 'tailwindcss', 'magicui', 'motion', 'manim', 'three.js', 'excalidraw', 'rembg']
        self.assertGreaterEqual(len(names), 34)
        for agent in ('claude', 'codex', 'agy'):
            self.assertEqual(names, self.names(', '.join(f'skill {name}' for name in names), agent, repo), agent)
            self.assertEqual(names, self.names(', '.join(f'/{name}' for name in names), agent, repo), agent)
            self.assertEqual([name for name in names if name not in libraries], self.names('; '.join(names), agent, repo), agent)
            with patch.object(Path, 'home', return_value=self.home), self.of(agent, repo):
                found = rules.catalog(self.project)
                self.assertEqual([], [name for name in names if not found[name]['here'] or not Path(found[name]['file']).is_file()], agent)

    def test_names_when_a_list_cannot_be_read(self):
        self.computer()
        for name in ('.claude/plugins/installed_plugins.json', '.claude.json', 'my project/.mcp.json', '.codex/config.toml', '.gemini/config/mcp_config.json'):
            (self.home / name).write_text('[broken', encoding='utf-8')
        for agent in ('claude', 'codex', 'agy'):
            self.assertEqual(['ponytail', 'rizin', 'nothing-here'], self.names('ponytail, rizin, /nothing-here', agent), agent)

    def test_names_in_a_long_request(self):
        self.computer()
        self.tables()
        for text in ('<b>' * 60_000, '<b></b>' * 30_000, 'a/' * 90_000, '`' * 180_000, 'ponytai ' * 25_000, 'a' * 180_000, 'pony-' * 36_000, 'demo lab ' * 20_000):
            begun = time.perf_counter()
            self.names(text)
            self.assertLess(time.perf_counter() - begun, 2, text[:9])

    def test_line_for_an_item_that_is_not_loaded(self):
        for text, name, counts in (('Chưa nạp: ponytail, chưa cài', 'ponytail', True), ('**Chưa nạp:** `ponytail` - chưa cài', 'ponytail', True), ('- Chưa nạp: /codex:review, chỉ bạn gọi được', 'codex:review', True),
                                   ('chưa nạp: Agent Desktop: không có màn hình', 'agent-desktop', True), ('Chưa nạp: speckit, chỉ là ví dụ', 'spec-kit', True), (unicodedata.normalize('NFD', 'Chưa nạp: ponytail, chưa cài'), 'ponytail', True),
                                   ('Chưa nạp: ponytail', 'ponytail', False), ('Chưa nạp: ponytail,\nxong', 'ponytail', False), ('Chưa nạp ponytail, chưa cài', 'ponytail', False), ('Chưa nạp: ponytail-audit, x', 'ponytail', False),
                                   ('Chưa nạp: graphify, chưa cài', 'ponytail', False), ('Đã nạp: ponytail, xong', 'ponytail', False)):
            self.assertEqual(counts, rules.declared(text, name), text)

    def test_use_of_an_item(self):
        item = lambda name, *kinds: {'name': name, 'kinds': list(kinds)}
        for found, tool, given, counts in (
                (item('codex', 'plugin'), 'Skill', {'skill': 'codex:setup'}, True), (item('codex', 'plugin'), 'Agent', {'subagent_type': 'codex:codex-rescue'}, True), (item('codex', 'plugin'), 'Skill', {'skill': 'codex'}, False),
                (item('context7', 'plugin'), 'mcp__plugin_context7_context7__query-docs', {}, True), (item('shop db', 'mcp'), 'mcp__shop_db__list', {}, True), (item('shop', 'mcp'), 'mcp__shop_db__list', {}, False),
                (item('context7', 'entry', 'server'), 'mcp__plugin_context7_context7__query-docs', {}, True), (item('map-server', 'entry', 'server'), 'mcp__map-server__find', {}, True),
                (item('map-server', 'entry'), 'mcp__map-server__find', {}, False), (item('graphify', 'skill', 'cli'), 'Bash', {'command': 'cd x && graphify query "a"'}, True), (item('um', 'cli'), 'PowerShell', {'command': '& "C:/x/um.exe" fal'}, True), (item('ctx7', 'cli'), 'Bash', {'command': 'npx -y ctx7 docs'}, True), (item('um', 'cli'), 'Bash', {'command': 'time um fal'}, True), (item('um', 'cli'), 'Bash', {'command': 'A=1 timeout 30 um fal'}, True),
                (item('graphify', 'cli'), 'Bash', {'command': 'echo graphify'}, False), (item('graphify', 'cli'), 'Bash', {'command': 'cat > a <<E\ngraphify query\nE'}, False), (item('graphify', 'skill'), 'Bash', {'command': 'graphify query'}, False),
                ({**item('py-lsp', 'plugin'), 'lsp': ['.py', '.c']}, 'LSP', {'operation': 'hover', 'filePath': 'C:\\a b\\x.PY'}, True), ({**item('py-lsp', 'plugin'), 'lsp': ['.py']}, 'LSP', {'filePath': 'x.ts'}, False),
                ({**item('py-lsp', 'plugin'), 'lsp': ['.py']}, 'Read', {'filePath': 'x.py'}, False), (item('codex', 'plugin'), 'LSP', {'filePath': 'x.py'}, False), ({**item('py-lsp', 'plugin'), 'lsp': ['.py']}, 'LSP', {}, False),
                (item('um', 'cli'), 'Bash', {'command': 'umount x'}, False), (item('um', 'cli'), 'Bash', {'command': 'um-x'}, False)):
            with patch.object(rules, 'AGENT', 'claude'):
                self.assertEqual(counts, bool(rules.operated(found, tool, given)), (found, tool, given))
        for one, other, equal in (('ponytail', 'ponytail', True), ('codex:review', 'review', True), ('review', 'codex:review', True), ('codex:review', 'gemini:review', False), ('icm-architect', 'icm', False)):
            self.assertEqual(equal, rules.same(one, other), (one, other))

    def test_language_tool_of_a_file(self):
        for name, tool in (('a.py', 'pyright'), ('a.TSX', 'tsc'), ('a.cjs', 'tsc'), ('a.h', 'clangd'), ('a.cpp', 'clangd'),
                           ('a.rs', 'cargo'), ('a.ps1', None), ('Cargo.toml', None), ('a.md', None), ('py', None)):
            self.assertEqual(tool, rules.tool_of(rules.REPO / name), name)
        self.assertIsNone(rules.tool_of(Path(tempfile.gettempdir()).resolve() / 'a.py'))

    def test_run_of_a_tool(self):
        for tool, commands in {
            'pyright': ('pyright', 'pyright a.py 2>&1 | tail -3', 'cd x && pyright a.py', 'python -m pyright a.py', 'py -X utf8 -m pyright', 'uv run --with pyright pyright .', 'uvx pyright',
                        'C:/npm/pyright.cmd a.py', '& "C:/Program Files/npm/pyright.ps1" a.py', 'CI=1 pyright', '( pyright scripts > x.txt ) &', 'timeout 60 pyright', '$r = pyright a.py',
                        'for f in a b; do pyright $f.py; done', 'pyright --version; pyright a.py', 'pyright -v .venv a.py', 'cd x || pyright a.py', 'git ls-files | xargs -n 1 pyright', 'echo "$(pyright a.py | tail -1)"'),
            'tsc': ('npx tsc --noEmit', 'npx --yes -p typescript tsc --noEmit', 'pnpm exec tsc', 'yarn tsc -p .', './node_modules/.bin/tsc', 'tsc'),
            'clangd': ('clangd --check=a.c', 'clangd.exe --check=a.cpp --log=error'),
            'cargo': ('cargo check', 'cargo clippy --all-targets -- -D warnings', 'cd x && cargo +nightly --locked check -q 2>&1 | tail -3', 'C:/x/.cargo/bin/cargo.exe check', 'cargo check -v',
                      'cargo --color always check', 'cargo --version; cargo check'),
            'ast-grep': ("ast-grep run -p 'foo($A)' -l py .", "sg run -p 'foo'", "sg -p 'foo' -l ts", 'npx --package @ast-grep/cli ast-grep scan'),
        }.items():
            for command in commands:
                self.assertEqual('run', rules.tool_run(tool, command, 'a.py:1:1 - error: x\n1 error'), command)
        for tool, command in (('pyright', 'pyright --version'), ('pyright', 'pyright --help'), ('pyright', 'echo pyright a.py'), ('pyright', 'which pyright'), ('pyright', 'pip install pyright'),
                              ('pyright', 'grep pyright a.py'), ('pyright', 'pyright-langserver --stdio'), ('pyright', 'cat pyright.json'), ('pyright', "git grep -nE 'tsc|pyright|clangd' -- a.md"), ('pyright', "rg '(pyright|tsc) x'"), ('ast-grep', 'grep -n "LSP\\|ast-grep" a.md'), ('pyright', "cat > a.sh <<'E'\npyright a.py\nE"),
                              ('tsc', 'tsc -v'), ('tsc', 'tsc -h'), ('tsc', 'npx tsc --version'), ('tsc', 'pyright a.py'), ('clangd', 'clangd --version'), ('ast-grep', 'ast-grep help'),
                              ('ast-grep', 'sg docker -c ls'), ('ast-grep', 'ast-grep -V'),
                              ('cargo', 'cargo --version'), ('cargo', 'cargo check --help'), ('cargo', 'cargo help check'), ('cargo', 'cargo build'), ('cargo', 'cargo add check'), ('cargo', 'cargo run -- check'),
                              ('cargo', 'cargo'), ('cargo', 'cargo clippy -h'), ('cargo', 'cargo check-all')):
            self.assertIsNone(rules.tool_run(tool, command, 'x'), command)

    def test_run_of_a_tool_is_found_fast(self):
        for text in ('a' * 30_000, ' ' * 3_000, '\n' * 30_000, 'npx -a time ' * 400, 'uv run ' + '-a x ' * 2_000, 'do ' * 2_000, 'A=b ' * 2_000, 'python ' * 2_000, '| xargs -n 1 ' * 1_000, '"C:/' * 2_000, 'cargo ' + '-a x ' * 2_000, 'cargo ' + '+a ' * 2_000):
            for tool in rules.TOOLS:
                begin = time.perf_counter()
                rules.tool_run(tool, text, text)
                self.assertLess(time.perf_counter() - begin, 1, (tool, text[:20]))

    def test_run_of_a_tool_that_does_not_start(self):
        for tool, command, text in (
            ('pyright', 'pyright a.py', '/usr/bin/bash: line 1: pyright: command not found'), ('pyright', 'pyright a.py', 'sh: 1: pyright: not found'),
            ('pyright', 'pyright a.py', "pyright : The term 'pyright' is not recognized as the name of a cmdlet"), ('pyright', 'python -m pyright a.py', 'python.exe: No module named pyright'),
            ('tsc', 'npx tsc', '                This is not the tsc command you are looking for'), ('clangd', '/x/clangd --check=a.c', 'bash: /x/clangd: No such file or directory')):
            self.assertEqual('not started', rules.tool_run(tool, command, text), text)
        for text in ('error: rustup could not choose a version of cargo to run, because one wasn\'t specified explicitly, and no default is configured.', '/usr/bin/bash: line 1: cargo: command not found'):
            self.assertEqual('not started', rules.tool_run('cargo', 'cargo check', text), text)
        for text in ("error: 'cargo-clippy.exe' is not installed for the toolchain 'stable-x86_64-pc-windows-msvc'.", 'error: no such command: `clippy`'):
            self.assertIsNone(rules.tool_run('cargo', 'cargo clippy', text), text)
        self.assertEqual('run', rules.tool_run('pyright', 'pyright a.py; rg x', 'bash: rg: command not found\n1 error'))

    def test_words_of_a_change(self):
        same = [rules.change(*pair) for pair in (('v = foo(1)', 'v = bar(1)'), ('  return foo(a, b)', '  return bar(a, b)'), ('foo', 'bar'), ('x\nfoo\ny', 'x\nbar\ny'))]
        self.assertEqual([(['foo'], ['bar'])] * 4, same)
        self.assertEqual(([], ['os', 'import']), rules.change('import re', 'import os\nimport re'))
        for old, new in (('a', 'a'), ('a  b', 'a b'), ('f()', 'f[]'), ('a, b', 'a, b,'), ('foo(a)', 'foo[a]'), ("x = 'a'", 'x = "a"')):
            self.assertIsNone(rules.change(old, new), (old, new))

    def test_files_that_ast_grep_reads(self):
        read = {ext for ext in rules.CODE if rules.grepped(rules.REPO / f'a.{ext}')}
        self.assertEqual({'js', 'mjs', 'cjs', 'jsx', 'ts', 'tsx', 'go', 'rs', 'java', 'kt', 'c', 'h', 'cpp', 'hpp', 'cs', 'swift', 'php', 'dart', 'scala', 'yml', 'yaml', 'sh', 'bash', 'rb',
                          'ex', 'exs', 'tf', 'hcl', 'py', 'css', 'scss', 'html', 'lua'}, read)
        self.assertFalse(rules.grepped(rules.REPO / 'Dockerfile'))

    def test_language_servers_of_a_plugin(self):
        self.computer()
        server = lambda *ends: {'server': {'command': 'x', 'extensionToLanguage': dict.fromkeys(ends, 'x')}}
        listed, rows = self.home / '.claude/plugins/installed_plugins.json', {}
        for name, file, config, record in (
                ('file', '.lsp.json', server('.go'), {}), ('inline', '.claude-plugin/plugin.json', {'name': 'x', 'lspServers': server('.PY', '.pyi')}, {}), ('empty', '.claude-plugin/plugin.json', {'name': 'x'}, {}),
                ('path', '.claude-plugin/plugin.json', {'lspServers': ['./deep/lsp.json', server('.rs')]}, {}), ('record', 'README.md', {}, {'entryDeclarations': {'lspServers': server('.c')}}),
                ('broken', '.claude-plugin/plugin.json', {'lspServers': [5, './none.json', {'server': None, 'other': {'extensionToLanguage': 5}}]}, {'entryDeclarations': None})):
            folder = self.home / 'cache' / name
            (folder / file).parent.mkdir(parents=True, exist_ok=True)
            (folder / file).write_text(json.dumps(config), encoding='utf-8')
            rows[f'{name}@m'] = [{'installPath': str(folder), **record}]
        (self.home / 'cache/path/deep').mkdir()
        (self.home / 'cache/path/deep/lsp.json').write_text(json.dumps(server('.lua')), encoding='utf-8')
        listed.write_text(json.dumps({'plugins': rows}), encoding='utf-8')
        with patch.object(Path, 'home', return_value=self.home), self.of('claude'):
            found = rules.catalog(self.project)
        self.assertEqual({'file': ['.go'], 'inline': ['.py', '.pyi'], 'empty': None, 'path': ['.lua', '.rs'], 'record': ['.c'], 'broken': None}, {name.partition('@')[0]: found[name.partition('@')[0]].get('lsp') for name in rows})

    def test_moved_config_folder(self):
        self.computer()
        for name in ('.claude/skills/moved-skill/SKILL.md', '.claude/commands/moved-command.md', '.codex/skills/moved-codex/SKILL.md'):
            place = self.home / 'moved' / name
            place.parent.mkdir(parents=True)
            place.write_text('x', encoding='utf-8')
        moved = self.home / 'moved/.claude'
        for name, config in (('plugins/installed_plugins.json', {'plugins': {'moved-plugin@m': [{}]}}), ('settings.json', {}), ('.claude.json', {'mcpServers': {'moved-server': {}}})):
            (moved / name).parent.mkdir(exist_ok=True)
            (moved / name).write_text(json.dumps(config), encoding='utf-8')
        code = 'import json, sys; from pathlib import Path; Path.home = classmethod(lambda _: Path(sys.argv[1])); sys.path.insert(0, sys.argv[2]); import rule_hooks as rules; ' \
               'print(json.dumps([str(rules.SKILLS), str(rules.SETTINGS), str(rules.STATE), [name for name, item in rules.catalog(Path(sys.argv[3])).items() if item["here"]], [*rules.catalog(Path(sys.argv[3]))]]))'
        for given, claude in (({'CLAUDE_CONFIG_DIR': str(moved), 'CODEX_HOME': str(self.home / 'moved/.codex')}, moved), ({'CLAUDE_CONFIG_DIR': '', 'CODEX_HOME': ''}, self.home / '.claude'), ({}, self.home / '.claude')):
            env = {name: value for name, value in os.environ.items() if name not in ('CLAUDE_CONFIG_DIR', 'CODEX_HOME')} | given
            done = subprocess.run([sys.executable, '-c', code, str(self.home), str(HERE), str(self.project)], env=env, capture_output=True, text=True, encoding='utf-8')
            self.assertEqual('', done.stderr)
            skills, settings, state, here, known = json.loads(done.stdout)
            self.assertEqual([str(claude / 'skills'), str(claude / 'settings.json'), str(self.home / '.local/state/mcsock-agent/hooks')], [skills, settings, state])
            new, old = {'moved-skill', 'moved-command', 'moved-plugin', 'moved-server'}, {'speckit-specify', 'ship', 'codex:review', 'atlas'}
            self.assertEqual((new, set()) if claude == moved else (set(), old), (new & {*here}, old & {*here}), given)
            self.assertEqual((claude == moved, claude != moved), ('moved-codex' in known, 'imagegen' in known), given)
            self.assertIn('shop-rules', here)

    def test_research_in_long_output(self):
        found = lambda text, cwd=self.project: lean.looked_up('Bash', {'command': 'cat "$f"'}, str(cwd), text)
        paths = [f'src/m{number}/file{number}.py:{number}: x' for number in range(10_000)]
        for name, text, cwd in (('word', 'x' * 1_000_000, self.project), ('one path', 'a/' * 500_000, self.project), ('deep', 'a/' * 400, self.project), ('paths', '\n'.join(paths), self.project),
                                ('paths in a folder with the name of a shelf', '\n'.join(paths), self.home / 'tools')):
            begun = time.perf_counter()
            self.assertFalse(found(text, cwd), name)
            self.assertLess(time.perf_counter() - begun, 3, name)
        library, tools = 'C:\\Python312\\Lib\\_pydecimal.py', (rules.REPO / 'tools').as_posix()
        for text, cwd, counts in (('\n'.join([*paths, library]), self.project, True), ('x' * 100_000 + f' {library}', self.project, True), (f'({tools}/graphify/a.py:3)', self.project, True), ('graphify/a.py', tools, True),
                                  ('../tools/graphify/a.py', rules.REPO / 'scripts', True), (f'/c/{tools[3:]}/graphify/a.py', self.project, tools[:3].lower() == 'c:/'), ('../../a.py', f'{tools}/graphify', False),
                                  (f'{tools}/graphify/skills/x/SKILL.md', self.project, False), ('tools/graphify/a.py', self.project, False)):
            self.assertEqual(counts, found(text, Path(cwd)), text[-60:])

    def test_only_a_named_library_is_research(self):
        tools, library = (rules.REPO / 'tools').as_posix(), 'C:/Python312/Lib'
        shell = lambda command: ('Bash', {'command': command})
        error = f'  File "{library}/json/decoder.py", line 3'
        for call, text, counts in ((('Read', {'file_path': f'{tools}/CONTEXT.md'}), '', False), (shell('cat tools/CONTEXT.md'), '', False), (('Grep', {'path': tools}), '', False),
                                   (('Read', {'file_path': f'{tools}/graphify/README.md'}), '', True), (('Grep', {'path': f'{tools}/graphify'}), '', True), (shell('cat tools/graphify/README.md'), '', True),
                                   (shell('S=/tmp/w; cat > $S/a.py'), error, False), (shell('S=/tmp/w; cat $S/json/decoder.py'), error, False), (shell(f'S={library}; cat $S/json/decoder.py'), '', True),
                                   (shell(f'cat > $S/a.py <<E\n{library}/a.py\nE\npython $S/a.py'), error, False), (shell('cat $S/a.py'), error, False),
                                   (shell('cat $S/json/decoder.py'), error, True), (shell('S=$(python -c "x"); cat "$S/json/decoder.py"'), error, True), (shell('cat "$f"'), error, True),
                                   (shell('L=$(grep -n x a.py); sed -n "$L,$((L+2))p" a.py'), error, False), (shell('cat $(python -c "x")'), error, True)):
            self.assertEqual(counts, lean.looked_up(*call, str(rules.REPO), text), call)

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
        for url, counts in (('docs.python.org/3', True), ('localhost.example.com/docs', True), ('http://localhost.example.com', True), ('http://[::1]:80/', False), ('localhost:3000', False), ('127.0.0.1:80', False), ('back', False)):
            self.assertEqual(counts, rules.does('mcp__Claude_Browser__navigate', {'url': url}, 'research'), url)

    def test_printed_library_source_is_research(self):
        for command, counts in (("python -c 'import inspect; from pathlib import Path; print(inspect.getsource(Path.read_text))'", True),
                                ('cd a; py -I -c "import inspect, json; print(inspect.getsourcelines(json))"', True),
                                ("grep -rn 'inspect.getsource(' .", False), ("python - <<'E'\nt = 'inspect.getsource(x)'\nE", False),
                                ("python -c 'import inspect, json; print(inspect.getsourcefile(json))'", False)):
            self.assertEqual(counts, rules.does('Bash', {'command': command}, 'research'), command)
        for folder in ('lib', '.venv/Lib/site-packages'):
            (self.project / folder).mkdir(parents=True)
        (self.project / 'lib/helper.py').write_text('x = 1\n', encoding='utf-8')
        (self.project / '.venv/Lib/site-packages/dep.py').write_text('x = 1\n', encoding='utf-8')
        for folder, module, counts in (('lib', 'helper', False), ((self.project / 'lib').as_posix(), 'helper', False), ('.venv/Lib/site-packages', 'dep', True), ('a\\0b', 'json', True)):
            command = f"python -c 'import sys; sys.path.insert(0, \"{folder}\"); import inspect, {module}; print(inspect.getsource({module}))'"
            self.assertEqual(counts, rules.does('Bash', {'command': command}, 'research', self.project), command)

    def test_time_of_a_record(self):
        utc = rules.moment(b'{"timestamp": "2027-01-01T13:30:00.250Z"}')
        self.assertEqual(1798810200250 * 10**6, utc)
        for text in (b'2027-01-01T20:30:00.250+07:00', b'2027-01-01T08:00:00.250-05:30'):
            self.assertEqual(utc, rules.moment(b'{"timestamp":"' + text + b'"}'), text)
        self.assertEqual(0, rules.moment(b'{"timestamp": "soon"}'))

    def test_comments_in_every_language(self):
        for name, text in (('a.ts', 'const a = 1 // c\n'), ('b.ts', 'const a = 1 /* c */\n'), ('a.go', 'x := 1 // c\n'), ('a.sql', '-- c\nselect 1;\n'),
                           ('a.lua', 'x = 1 -- c\n'), ('a.css', '/* c */\na{}\n'), ('a.html', '<!-- c -->\n<p></p>\n'), ('a.sh', 'x=1 # c\n'), ('a.yml', 'a: 1 # c\n'),
                           ('a.bat', 'REM c\n'), ('a.ps1', '<# c #>\n'), ('a.py', '\ufeffx = 2 # c\n'), ('b.py', 'x = (  # c\n'), ('c.py', 'def f():\n    "c"\n'),
                           ('a.rb', '=begin\nc\n=end\nx = 1\n'), ('b.rb', 'x = 1 # c\n'), ('a.toml', 's = """\na\n"""\nx = 1 # c\n'), ('b.ps1', '$a = "x `" y" # c\n'),
                           ('c.ts', 'const s = `${foo /* c */} b`;\n')):
            self.assertTrue(rules.comments(text, rules.language(Path(name))), name)
        for name, text in (('s.ts', 'const u = "http://x.dev/*"\n'), ('s.sh', 'echo "# no" ${#x}\n'), ('s.sql', "select '--no';\n"), ('s.yml', "a: '# no'\n"),
                           ('s.css', 'a{b:url(//x.dev)}\n'), ('s.ps1', '$p = "C:\\dir\\" + "#no"\n'), ('d.ts', 'x() // eslint-disable-line\n'),
                           ('Dockerfile', '# syntax=docker/dockerfile:1\nFROM a\n'), ('b.py', '#!/usr/bin/env python\nx = "# no"\ny = 1  # noqa: E501\n'),
                           ('c.py', '# /// script\n# dependencies = ["a"]\n# ///\nx = 1\n'), ('d.py', 'x = """\n# Title\n"""\n'), ('e.ps1', '#Requires -Version 5\n$a = 1\n'),
                           ('a.toml', 's = """\n# no\n"""\n'), ('b.toml', "s = '''\n# no\n'''\n"), ('c.toml', 's = "a \\" # no"\n'), ('f.ps1', '$a = "x `" # no"\n'),
                           ('t.ts', 'const s = `/* no */ ${"// no"} // no`;\n'), ('t.go', 'x := `${a // no}`\n')):
            self.assertFalse(rules.comments(text, rules.language(Path(name))), name)

    def test_what_counts_as_a_test(self):
        for command, tested in (('python -I -B -X utf8 scripts/test_a.py', True), ('pytest -q', True), ('pytest --collect-only', None), ('pytest --version', None),
                                ('pytest --co; pytest -q', True), ('npx jest --listTests', None), ('python -X utf8 scripts/hook_doctor.py', True),
                                ('python scripts/hook_doctor.py --quick', None), ('python scripts/hook_doctor.py "--quick"', None), ('python scripts/hook_doctor.py.bak', None),
                                ('python -m pip install pytest', None), ('uv run pip install pytest', None), ('python -m pytest -q', True), ('uv run --with x pytest', True),
                                ('coverage run -m pytest', True)):
            self.assertIs(tested, rules.test_result(command, 'fine'), command)

    def test_a_run_where_no_test_passed(self):
        for command, text, wanted in (
                ('pytest -q', '1 skipped in 0.12s', False), ('pytest', '===== 2 xfailed in 0.10s =====', False), ('pytest', '3 passed, 1 skipped, 1 xfailed in 1s', True),
                ('npm test', 'Test Suites: 1 skipped, 0 of 1 total\nTests:       1 skipped, 1 total', False), ('npm test', 'Tests:       1 skipped, 4 passed, 5 total', True),
                ('npx vitest', ' Test Files  1 skipped (1)\n      Tests  2 skipped (2)', False), ('node --test a.js', '# pass 0\n# fail 0\n# skipped 1', False),
                ('python -m unittest', 'Ran 1 test in 0.001s\n\nOK (skipped=1)', False), ('python -m unittest', 'Ran 11 tests in 0.001s\n\nOK (skipped=1)', True),
                ('npm test', '  0 passing (1ms)\n  2 pending', False), ('npm test', '  3 passing (1ms)\n  2 pending', True),
                ('dotnet test', 'Skipped! - Failed: 0, Passed: 0, Skipped: 1, Total: 1', False), ('dotnet test', 'Passed! - Failed: 0, Passed: 4, Skipped: 1, Total: 5', True)):
            self.assertIs(wanted, rules.test_result(command, text), text)
        for ok in (True, False):
            self.assertIs(False, rules.test_result('npm test', '  1 passing (5ms)\n  1 failing\n', ok))
        self.assertIs(True, rules.test_result('npm test', '  1 passing (5ms)\n  0 failing\n'))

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

    def test_structure_check_next_to_a_suite(self):
        check = 'powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1'
        script = (rules.REPO / 'scripts/check-icm.ps1').read_text(encoding='utf-8')
        shown = [re.sub(r'\$\w+', '7', line) for line in re.findall(r'(?m)^Write-Output "(\[PASS\][^"]*)"', script)]
        self.assertRegex(script, r'\nWrite-Output "\[PASS\][^\n]*\n\s*exit 0\s*$')
        both, suite = f'(python test_a.py | tail -3) & ({check} | tail -4) & wait', 'Ran 33 tests in 9.1s\n\nOK\n'
        for command, text, wanted in ((both, suite + '\n'.join(shown), True), (both, suite + f'C:/t/icm.txt:{shown[-1]}', True), (both, suite + '\n'.join(shown[:-1]), None), (both, '\n'.join(shown), None),
                                      (both, suite + 'Write-Output "[PASS] Cold-start Backend Track: $tokens"', None), (both, 'FAILED (errors=1)\n' + shown[-1], False), (f'{check} | tail -4', '\n'.join(shown), None)):
            self.assertIs(wanted, rules.test_result(command, text), (command, text))

    def test_a_document_is_not_a_failure(self):
        for text, wanted in (('4 passed\n## R7. The 188 errors of the type checker', True), ('4 passed, 2 errors in 1.2s', False), ('4 passed\n1 error', False), ('4 passed\n3 failures of 7', False),
                             ('4 passed\n1 failed of 5', False)):
            self.assertIs(wanted, rules.test_result('node --test a.js; cat PROGRESS.md', text), text)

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

    def test_a_record_is_read_one_time_until_it_changes(self):
        stamp = datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
        call = lambda key, failed: ''.join(json.dumps({'timestamp': stamp, 'message': {'content': [part]}}) + '\n' for part in (
            {'type': 'tool_use', 'id': key, 'name': 'Read', 'input': {'file_path': key}}, {'type': 'tool_result', 'tool_use_id': key, 'content': 'x', 'is_error': failed}))
        codex = lambda word: json.dumps({'type': 'session_meta', 'payload': {'type': 'item_completed', 'item': {'type': 'AgentMessage', 'content': [{'text': word}]}}}) + '\n'
        agy = lambda word: json.dumps({'type': 'PLANNER_RESPONSE', 'content': word}) + '\n'
        given = {'transcript_path': str(self.log)}
        names = lambda failed=False: [found[1]['file_path'] for found in rules.finished_calls(self.log, failed)]
        for add, look, wanted in ((lambda key: call(key, key == 't2'), lambda: (names(), names(True)), [(['t1'], ['t1']), (['t1'], ['t1', 't2']), (['t1', 't3'], ['t1', 't2', 't3'])]),
                                  (codex, lambda: [text for _, text in codex_hooks.transcript(given)[2]], [['t1'], ['t1', 't2'], ['t1', 't2', 't3']]),
                                  (agy, lambda: [row['content'] for row in agy_hooks.replies(given)], [['t1'], ['t1', 't2'], ['t1', 't2', 't3']])):
            self.log.write_text('', encoding='utf-8')
            look()
            opened, real = [], io.open
            with self.log.open('a', encoding='utf-8', newline='') as writer, patch.object(io, 'open', side_effect=lambda file, *more, **named: opened.append(file) or real(file, *more, **named)), \
                    patch('builtins.open', side_effect=lambda file, *more, **named: opened.append(file) or real(file, *more, **named)):
                for number, key in enumerate(('t1', 't2', 't3')):
                    writer.write(add(key))
                    writer.flush()
                    self.assertEqual([wanted[number]] * 3, [look() for _ in range(3)])
                    self.assertEqual(number + 1, len(opened), key)

    def test_modules_that_only_some_runs_need(self):
        code = f'import sys; sys.path.insert(0, {str(HERE)!r}); import agy_hooks; print(*sys.modules)'
        done = subprocess.run([sys.executable, '-I', '-S', '-c', code], capture_output=True, text=True, check=True)
        self.assertEqual(set(), {'shutil', 'subprocess', 'tempfile', 'ast'} & {*done.stdout.split()})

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

    def test_a_document_that_moves_in_a_commit_is_seen(self):
        self.repo('a.py', 'a.md')
        base = self.base()
        self.git('mv', 'a.md', 'b.md')
        self.git('mv', 'a.py', 'b.py')
        self.git('commit', '-qm', 'y')
        state = rules.work_state(self.project)
        self.assertIn('b.md', rules.changed_code(self.project, base, state, lambda root, name: True))
        self.assertNotIn('b.py', rules.changed_code(self.project, base, state))
        self.assertEqual([], [*rules.added_lines(self.project, base, rules.changed_code(self.project, base, state, rules.own_document))])

    def test_a_failed_list_of_commits_is_asked_again(self):
        self.repo('a.py')
        base = self.base()
        for text in ('x = 2\n', 'x = 1\n'):
            self.put('a.py', text)
            self.put('b.py', text)
            self.git('add', '.')
            self.git('commit', '-qm', 'y')
        real, lost = rules.git, 'commits that git could not list'
        for broken, first in (('log', [lost]), ('diff', ['a.py', 'b.py']), (None, ['b.py'])):
            asked, state = [], rules.work_state(self.project)
            once = lambda root, *args, given=None: asked.append(args[0]) or (None if [args[0]] == [broken] * asked.count(args[0]) else real(root, *args, given=given))
            with patch.object(rules, 'git', once):
                answers = [sorted(rules.changed_code(self.project, base, state)) for _ in range(3)]
            self.assertEqual([first, ['b.py'], ['b.py']], answers, broken)
            self.assertEqual(4 if broken else 2, len(asked), asked)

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

    def test_what_counts_as_a_document(self):
        for name, counts in (('CONTEXT.md', True), ('skills/CONTEXT.md', True), ('specs/001-x/spec.md', True), ('README.MD', True), ('skills/a/SKILL.md', False),
                             ('.claude/skills/a/SKILL.md', False), ('.specify/templates/a.md', False), ('.specify/memory/constitution.md', True),
                             ('anti-claudex/gemini-plugin-cc/README.md', False), ('anti-claudex/CONTEXT.md', True), ('a.json', False)):
            self.assertEqual(counts, rules.is_document(rules.REPO / name), name)
        self.assertTrue(rules.is_document(self.project / '.claude/a.md'))
        unchecked = re.search(r"-notmatch '([^']+)'", (HERE / 'check-icm.ps1').read_text(encoding='utf-8'))[1].split('|^')
        self.assertEqual(sorted(unchecked[1:]), sorted(rules.UNCHECKED.pattern.split('|')))

    def structure(self, *names, root=None, head='HEAD'):
        return rules.structure_files(root or self.project, head, names)

    def test_what_counts_as_a_structure_file(self):
        names = ('CONTEXT.md', 'AGENTS.md', 'new.md', 'docs/CONTEXT.md', 'docs/new.md', 'fresh/new.md', 'docs/fresh/new.MD', 'tài liệu/new.md', 'tài liệu/b c.md',
                 'a file/new.md', 'fresh/a.txt', 'my-CONTEXT.md', 'docs/context.md')
        empty = ['CONTEXT.md', 'AGENTS.md', *names[3:-3], 'docs/context.md']
        self.git('init', '-q')
        self.assertEqual(empty, self.structure(*names))
        for name in ('docs/old.md', 'tài liệu/b c.md', 'a file'):
            (self.project / name).parent.mkdir(exist_ok=True)
            self.put(name, 'x\n')
        self.repo()
        self.git('commit', '-qm', 'x')
        (self.project / 'fresh').mkdir()
        self.assertEqual(['CONTEXT.md', 'AGENTS.md', 'docs/CONTEXT.md', 'fresh/new.md', 'docs/fresh/new.MD', 'a file/new.md'], self.structure(*names))
        self.assertEqual([], self.structure('docs/old.md'))
        self.assertEqual(empty, self.structure(*names, head='(initial)'))
        self.assertEqual([], self.structure())

    def test_structure_files_of_this_repo(self):
        with patch.object(rules, 'REPO', self.project):
            self.put('old.md', 'x\n')
            self.repo()
            self.git('commit', '-qm', 'x')
            self.assertEqual(['new.md', '.claude/new.md', 'skills/new.md'], self.structure('old.md', 'new.md', '.claude/new.md', 'skills/new.md', 'skills/vendor/new.md'))

    def test_worktrees_of_this_repo(self):
        self.put('old.md', 'x\n')
        self.repo()
        self.git('commit', '-qm', 'x')
        inside, outside, relative = self.project / '.claude/worktrees/w', self.home / 'w', self.home / 'r'
        for place in (inside, outside, relative):
            self.git('worktree', 'add', '-q', '--detach', str(place))
        (relative / '.git').unlink()
        (relative / '.git').write_text('gitdir: ../my project/.git/worktrees/r\n', encoding='utf-8')
        clone, nested, stale = self.home / 'clone', self.project / 'skills/nested', self.home / 'stale'
        for place in (clone, nested, inside / 'skills/nested', self.project / '.claude/other', inside / '.claude/other'):
            self.git('clone', '-q', str(self.project), str(place))
        stale.mkdir()
        (stale / '.git').write_text('gitdir: C:/gone/.git/worktrees/x\n', encoding='utf-8')
        for repo in (self.project, outside):
            with patch.object(rules, 'REPO', repo):
                for root in (self.project, inside, outside, relative):
                    self.assertEqual(['new.md', 'docs/new.md'], self.structure('old.md', 'new.md', 'docs/new.md', 'skills/a/new.md', root=root), root)
                    for name, document, vendored in (('docs/a.md', True, False), ('skills/a/b.md', False, True), ('skills/nested/b.md', False, True), ('skills/CONTEXT.md', True, False),
                                                     ('.claude/skills/s/SKILL.md', False, False), ('CLAUDE.md', True, False)):
                        self.assertEqual((document, vendored), (rules.is_document(root / name), rules.upstream(root / name)), root / name)
                for root in (clone, stale, self.project / '.claude/other', inside / '.claude/other'):
                    self.assertTrue(rules.is_document(root / '.claude/a.md'))
                    self.assertFalse(rules.upstream(root / 'skills/a/b.md'))
                self.assertEqual(['CONTEXT.md'], self.structure('new.md', 'CONTEXT.md', root=clone))

    def test_check_of_another_folder_runs_no_script_of_that_folder(self):
        self.repo()
        for name in ('scripts/check-icm.ps1', '_tools/links.py', 'skills/asd-ste100/scripts/ste-lint.py'):
            (self.project / name).parent.mkdir(parents=True)
            self.put(name, f"Set-Content '{self.home / 'ran'}' x" if name.endswith('ps1') else f"open(r'{self.home / 'ran'}', 'w')")
        self.put('skills/CONTEXT.md', '| Name | Entry |\n|---|---|\n| `asd-ste100` | x |\n')
        for text, found in (('Go to [it](missing.md).\n', 'missing.md'), ('Stop; then go.\n', f'{self.project / "a.md"}:1:'), ('Stop.\n', str(self.project / 'AGENTS.md'))):
            self.put('a.md', text)
            done = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(HERE / 'check-icm.ps1'), '-Root', str(self.project)],
                                  capture_output=True, text=True, errors='replace')
            said = ''.join((done.stdout + done.stderr).split())
            self.assertIn(''.join(found.split()), said)
            self.assertNotEqual(0, done.returncode)
        self.assertFalse((self.home / 'ran').exists())

    def test_check_of_a_vendored_repo_without_a_row(self):
        self.repo()
        for name in ('skills/known', 'skills/new-one', 'skills/.hidden', 'tools/bare'):
            (self.project / name).mkdir(parents=True)
        self.put('skills/CONTEXT.md', '| Name | Entry |\n|---|---|\n| `known` | [open](known/README.md) |\n\nThe text names new-one.\n')
        done = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(HERE / 'check-icm.ps1'), '-Root', str(self.project)], capture_output=True, text=True, errors='replace')
        self.assertEqual((1, ['skills/new-one: no row in skills/CONTEXT.md', 'tools/bare: no row in tools/CONTEXT.md']), (done.returncode, done.stdout.splitlines()))

    def test_structure_files_without_git(self):
        rules.FACTS.clear()
        self.assertEqual([], self.structure('docs/CONTEXT.md'))
        self.assertEqual('failed', rules.FACTS['git'])

    def test_what_adds_text(self):
        old = '- [ ] T1 Do the *first* step.\n- [X] T2 Stop, then go.\n'
        for new, adds in ((old, False), (old.replace('[ ]', '[x]').replace('[X]', '[ ]'), False), ('- [ ] T1 Do the step.\n', False), ('', False),
                          (old.replace('\n', '\r\n  '), False), (old + 'x', True), (old.replace('Stop, then go', 'Go, then stop'), True),
                          (old.replace('first', 'second'), True), (old.replace('[ ] T1', '[x] T1 done'), True),
                          (old.replace('then go.', 'then go!'), True), (old.replace(', then', '; then'), True), (old.replace('Stop, then', 'Stop then'), False)):
            self.assertEqual(adds, rules.adds(rules.words(old), rules.words(new)), new)
        self.assertTrue(rules.adds([], rules.words('\ud83d broken')))

    def test_vietnamese_text(self):
        for text, lines in (('Kết quả là đúng.', {1}), ('Good.\n\n- Mở tệp rồi đọc.', {3}), (unicodedata.normalize('NFD', 'Chạy lệnh này'), {1}), ('| a | giới hạn |', {1}),
                            ('A café, a naïve façade, Müller and Đorđe.', set()), ('Nguyễn Văn Đức wrote it.', set()), ('He said "chạy lệnh này\nngay bây giờ" to us.', set()),
                            ('Write `Chưa nạp: <tên>`.', set()), ('``a ` lệnh``', set()), ('```\nchạy lệnh\n```\nEnd.', set()), ('~~~\nchạy lệnh', set()), ('> chạy lệnh', set()),
                            ('**Nguồn:** a\nNguồn cũ: b\nChưa nạp: c', set()), ('Nguồn: đọc tệp', {1}), ('See [it](a.md#chạy-lệnh).', set()),
                            ('A 5" pipe.\n\nChạy lệnh này.\n\nA 6" pipe.', {3}), ('“chạy lệnh” and more', set()), ('```\nx\n```\nchạy lệnh', {4})):
            self.assertEqual(lines, rules.vietnamese(text), text)

    def test_lines_that_a_turn_adds(self):
        for name, text in (('a.md', 'One.\n\nTwo; old.\n'), ('b.md', 'Alpha line.\nBeta line.\n'), ('c.md', 'Gamma line.\nOne.\n'), ('d.md', 'Long text here.\n')):
            self.put(name, text)
        self.repo()
        self.git('commit', '-qm', 'x')
        self.put('a.md', 'One.\n\nTwo; old.\nThe owner wrote this.\n')
        base = self.base()
        self.put('a.md', 'New.\nOne.\n\nTwo; old.\nThe owner wrote this.\n')
        (self.project / 'b.md').rename(self.project / 'e.md')
        self.put('c.md', 'Gamma line.\nOne.\nOne.\n')
        self.put('d.md', 'Long text.\n')
        self.put('f.md', 'Fresh.\n')

        def added():
            changed = rules.changed_code(self.project, base, rules.work_state(self.project), rules.own_document)
            return rules.added_lines(self.project, base, changed)

        wanted = {'a.md': {1}, 'c.md': {3}, 'f.md': {1}}
        self.assertEqual(wanted, added())
        self.git('add', '.')
        self.git('commit', '-qm', 'y')
        self.assertEqual(wanted, added())
        base['files']['a.md'][1] = None
        self.assertEqual({'c.md': {3}, 'f.md': {1}}, added())

    def test_the_start_prepares_no_pattern_and_no_large_library(self):
        code = ("import re, sys; made, real = [], re.compile; "
                "re.compile = lambda *given: made.append((sys._getframe(1).f_globals['__name__'], given)) or real(*given); "
                f"sys.path.insert(0, {str(HERE)!r}); import agy_hooks, claude_hooks, codex_hooks, dsh_hooks, rule_hooks; "
                "print([row for row in made if row[0].endswith('_hooks')], [name for name in ('_hashlib', 'subprocess') if name in sys.modules])")
        done = subprocess.run([sys.executable, '-I', '-S', '-c', code], capture_output=True, text=True, timeout=30)
        self.assertEqual(('[] []\n', ''), (done.stdout, done.stderr))

    def test_a_late_pattern_is_the_same_pattern(self):
        for given in ((r'(a)b',), (r'(A)B', re.I)):
            late, usual = rules.Pattern(*given), re.compile(*given)
            for name, text in (('search', 'xab'), ('match', 'xab'), ('findall', 'abab'), ('fullmatch', 'ab')):
                found, wanted = getattr(late, name)(text), getattr(usual, name)(text)
                self.assertEqual(*(result.span() if isinstance(result, re.Match) else result for result in (found, wanted)))
            self.assertEqual((usual.sub('-', 'xab'), usual.pattern, usual.flags), (late.sub('-', 'xab'), late.pattern, late.flags))
            self.assertRaises(AttributeError, getattr, late, 'no_such_name')
        for module in (rules, lean, codex_hooks, agy_hooks):
            for pattern in [value for value in vars(module).values() if isinstance(value, rules.Pattern)]:
                self.assertEqual(re.compile(*pattern.given), re.compile(pattern.pattern, pattern.flags & ~re.U))

    def test_every_pattern_is_fast(self):
        anchored = 'BARE_ADDRESS', 'NOT_A_RUN', 'HARMLESS'
        texts = ('a' * 30_000, '\n' * 30_000, ' ' * 3_000, 'python ' + '-X ' * 40 + 'x.py', 'cat ' * 2_000, 'python ' + '-X a ' * 40 + 'x', 'git "' * 2_000, "@'\n" * 2_000, '> "' * 2_000)
        patterns = [(name, pattern) for name, pattern in [*vars(rules).items(), *vars(codex_hooks).items()] if isinstance(pattern, rules.Pattern)]
        self.assertGreater(len(patterns), 30)
        for name, pattern in patterns:
            for text in texts:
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
                             ('cat <<-EOF\n\t  EOF\nhunter22\n\tEOF', 'hunter22'),
                             ('export AUTHORIZATION=Bearer hunter22', 'hunter22'), ('PROXY_AUTHORIZATION=hunter22 curl x.io', 'hunter22'), ('export AUTH="Basic hunter22"', 'hunter22'),
                             ('AUTH=Basic hunter22', 'hunter22'), ("h = {'Authorization': 'Bearer hunter22'}", 'hunter22'), ("$h = @{'Authorization' = \"Basic hunter22\"}", 'hunter22'),
                             ('$h = @{Authorization="Bearer hunter22"}', 'hunter22'), ('curl --oauth2-bearer hunter22 https://x.io', 'hunter22'), ('curl --oauth2-bearer abc https://x.io', 'abc'), ('tool login Bearer hunter22', 'hunter22')):
            self.assertNotIn(secret, rules.hide(text), text)
        for text in ('pytest -q tests/test_token.py', 'python -u run.py', 'git push -u upstream main', 'git add -u src/', 'rg "token" src/', 'git credential fill',
                     'docker run -p 8080:80 web', 'git log --author=me', 'npm run test -- --max-tokens 5', 'mkdir -p a/b', 'git config author=me', 'rg "Bearer " src/', 'AUTHORITY=x pytest'):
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

    def answered(self, out, agent='claude', session='s', log=None, state=None):
        given, said = SimpleNamespace(buffer=io.BytesIO(json.dumps({'session_id': session}).encode())), io.StringIO()
        with patch.object(rules, 'LOG', log or self.log), patch.object(rules, 'STATE', state or self.home / 'state'), patch.object(sys, 'stdin', given), redirect_stderr(said):
            return rules.answer(agent, lambda data: rules.logged(agent, 'PreToolUse', data, lambda: out)), said.getvalue()

    def test_a_failed_log_write_is_told_once_for_each_session(self):
        deny = codex_hooks.deny('Research comes first')
        self.assertEqual(deny, self.answered(deny, log=self.home / 'good')[0])
        out = self.answered(deny)[0]
        self.assertIn(f'The claude rule hook could not write its log in {self.log}, so the audit misses this work: FileExistsError', out.pop('systemMessage'))
        self.assertEqual(deny, out)
        self.assertEqual(deny, self.answered(deny)[0])
        self.assertIn('systemMessage', self.answered(None, session='t')[0])
        self.assertTrue(self.answered({'systemMessage': 'Not installed'}, 'codex', 'u')[0]['systemMessage'].startswith('Not installed\nThe codex rule hook could not write its log'))
        out, said = self.answered({'decision': 'deny'}, 'agy', 'v')
        self.assertEqual({'decision': 'deny'}, out)
        self.assertIn('The agy rule hook could not write its log', said)
        self.assertEqual('', self.answered({'decision': 'deny'}, 'agy', 'v')[1])

    def test_a_lost_mark_does_not_hide_a_lost_log(self):
        for _ in range(2):
            self.assertIn('systemMessage', self.answered(None, state=self.log)[0])

    def test_a_failed_end_line_is_told_without_a_secret(self):
        with patch.object(rules, 'append', side_effect=[None, OSError('tool --password hunter22 go')]):
            said = self.answered(None, log=self.home / 'good')[0]['systemMessage']
        self.assertIn('OSError', said)
        self.assertNotIn('hunter22', said)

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
        return [kind for _, kind, _ in hook_audit.suspects(found)]

    def test_audit_lists_what_slipped(self):
        edit, after = {'call': 'c2', 'tool': 'apply_patch', 'code': ['a.py']}, {'event': 'PostToolUse', 'tool': 'apply_patch', 'call': 'c2', 'ok': True}
        blind, held = {'event': 'Stop', 'git': 'no snapshot'}, {'event': 'Stop', 'dropped': 'reminded before', 'left': ['tests']}
        refused = {'decision': 'refused', 'rule': 'research'}
        for rows, wanted in (((edit, after), ['NOSTOP']), ((edit, blind), ['NOBASE']), ((edit, {'event': 'Stop'}), ['NOBASE']),
                             ((edit, {**blind, 'git': 'ok', 'child': 'c'}), ['NOSTOP']), ((edit, {'event': 'Stop', 'dropped': 'a subagent or command still runs'}), ['NOSTOP']),
                             ((edit, {**edit, 't': int(time.time() * 1000)}), []), ((edit, {**blind, 'git': 'ok'}), []), ((held,), ['OPEN']),
                             ((refused,) * 3, ['LOOP']), (({'error': 'KeyError x'},), ['CRASH']), (({'blind': 'x'},), ['BLIND']), (({'ms': 4000},), ['SLOW'])):
            self.assertEqual(wanted, self.suspects(*rows), rows)
        cut = {'id': 'c', 't': 0, 'agent': 'agy', 'session': 's', 'event': 'Stop'}
        self.assertEqual(['CUT'], [kind for _, kind, _ in hook_audit.suspects([cut])])

    def test_a_loop_counts_each_step(self):
        no = lambda *steps, **more: {'decision': 'refused', 'missing': [*steps], **more}
        code, document = {'tool': 'Edit', 'code': ['a.py']}, {'tool': 'Edit'}
        base = {'agent': 'claude', 'session': 's', 'event': 'PreToolUse', 'end': 1, 'decision': 'passed', 'action': 'a.md', 'turn': 'a'}
        for rows, wanted in (((no('research', 'named'), no('named'), no('named')), ['named']),
                             ((no('named', 'icm-architect'),) * 5, ['named, icm-architect']),
                             ((no('named', 'asd-ste100'), no('named', 'asd-ste100'), no('asd-ste100')), ['asd-ste100']),
                             ([row for turn in 'abc' for row in (no('named', turn=turn), {**document, 'turn': turn})], []),
                             ([row for turn in 'abc' for row in (no('research', turn=turn), {**document, 'turn': turn})], ['research']),
                             ((no('research'), no('research'), code, no('research')), []),
                             (({**no(), 'rule': 'upstream'},) * 3, ['upstream'])):
            found = hook_audit.suspects([{**base, 'id': str(number), 't': number, **row} for number, row in enumerate(rows)])
            self.assertEqual([f'refused 3 times in a row by {steps}: a.md' for steps in wanted], [detail for _, kind, detail in found if kind == 'LOOP'], rows)

    def printed(self, rows, *args):
        folder, text = self.home / 'log', io.StringIO()
        folder.mkdir(exist_ok=True)
        base = {'t': int(time.time() * 1000), 'agent': 'claude', 'session': 's', 'event': 'PreToolUse', 'end': 1, 'cwd': str(self.project)}
        (folder / 'a.jsonl').write_text(''.join(json.dumps({**base, 'id': str(number), **row}) + '\n' for number, row in enumerate(rows)), encoding='utf-8')
        with patch.object(rules, 'LOG', folder), patch.object(hook_audit, 'HOME', self.home), redirect_stdout(text):
            hook_audit.main(1, *args)
        return text.getvalue()

    def test_audit_counts_each_missing_step_in_each_format(self):
        rows = [{'decision': 'refused', **row} for row in ({'missing': ['named', 'icm-architect', 'asd-ste100']}, {'rule': 'named', 'missing': ['named', 'asd-ste100']},
                                                           {'rule': 'upstream'}, {'rule': 'steps', 'missing': ['read ponytail/SKILL.md']}, {'rule': 'request'})]
        text = self.printed(rows)
        for wanted in ('refused 5,', 'refused:named 2,', 'refused:asd-ste100 2,', 'refused:icm-architect 1,', 'refused:upstream 1,', 'refused:steps 1,', 'refused:request 1\n'):
            self.assertIn(wanted, text)
        self.assertNotIn('ponytail', text)

    def test_audit_names_a_request_without_a_stop(self):
        now, log = int(time.time() * 1000), str(self.log)
        ask = {'event': 'UserPromptSubmit', 'decision': 'context', 'turn': 'a', 'transcript': log}
        stop, edit = {'event': 'Stop', 'turn': 'a', 'git': 'ok'}, {'tool': 'Edit', 'code': ['a.py'], 'turn': 'a'}
        for rows, wanted in (((ask,), ['NOSTOP']), (({**ask, 'event': 'PreInvocation'},), ['NOSTOP']), ((ask, stop), []), ((ask, ask, stop), []), ((ask, {**stop, 'child': 'c'}), ['NOSTOP']),
                             (({**ask, 't': now},), []), (({**ask, 't': now - 2000}, {**ask, 't': now, 'turn': 'b'}), ['NOSTOP']), ((ask, {**stop, 'turn': 'b'}), ['NOSTOP']),
                             (({**ask, 'transcript': None},), []), (({**ask, 'transcript': log + 'x'},), []), (({**ask, 'child': 'c'},), []), ((ask, edit), ['NOSTOP']),
                             ((ask, {**ask, 'turn': 'b'}, {**edit, 'turn': 'b'}), ['NOSTOP'] * 2)):
            self.assertEqual(wanted, self.suspects(*rows), rows)

    def test_audit_does_not_name_an_interrupted_request(self):
        mark, ask = '[Request interrupted by user for tool use]', {'event': 'UserPromptSubmit', 'turn': 'a', 'transcript': str(self.log)}
        for row, wanted in (({'type': 'user', 'promptId': 'a', 'message': {'content': [{'type': 'text', 'text': mark}]}}, []), ({'type': 'user', 'promptId': 'a', 'message': {'content': mark}}, []),
                            ({'type': 'user', 'promptId': 'b', 'message': {'content': mark}}, ['NOSTOP']), ({'type': 'user', 'promptId': 'a', 'message': None, 'x': mark}, ['NOSTOP']), ({'type': 'user', 'promptId': 'a', 'message': {'content': 5}, 'x': mark}, ['NOSTOP']),
                            ({'type': 'user', 'promptId': 'a', 'message': {'content': [None, {'type': 'tool_result', 'content': mark}]}}, ['NOSTOP']),
                            ({'type': 'event_msg', 'payload': {'type': 'turn_aborted', 'turn_id': 'a'}}, []), ({'type': 'event_msg', 'payload': {'type': 'turn_aborted', 'turn_id': 'b'}}, ['NOSTOP'])):
            self.log.write_text(json.dumps(row) + '\n', encoding='utf-8')
            self.assertEqual(wanted, self.suspects(ask), row)

    def test_a_project_filter_makes_no_false_suspect(self):
        now = int(time.time() * 1000) - 7_200_000
        ask = {'event': 'UserPromptSubmit', 'turn': 'a', 'transcript': str(self.log), 't': now}
        stop = {'event': 'Stop', 'turn': 'a', 'cwd': str(self.home / 'other'), 't': now + 1}
        self.assertNotIn('NOSTOP', self.printed([ask, stop], 'my project'))
        self.assertIn('NOSTOP (1)', self.printed([ask, {**stop, 'turn': 'b'}], 'my project'))
        self.assertNotIn('CRASH', self.printed([ask, {**stop, 'error': 'KeyError x'}], 'my project'))
        self.assertIn('CRASH (1)', self.printed([ask, {**stop, 'error': 'KeyError x'}], 'other'))

    def test_audit_survives_damaged_rows(self):
        folder = self.home / 'log'
        folder.mkdir()
        now = int(time.time() * 1000)
        good = {'id': 'g', 't': now, 'event': 'PreToolUse', 'agent': 'claude', 'session': 's', 'cwd': str(self.project), 'action': 'a\u2028b', 'transcript': str(self.log)}
        self.log.write_text(json.dumps({'message': {'content': [None, {'type': 'tool_use', 'name': 'Bash'}, {'type': 'tool_use', 'name': 'Edit', 'id': 5}]}}) + '\n', encoding='utf-8')
        bad = [{'id': 'b', 't': now, 'end': 1}, {**good, 'id': 'c', 't': None}, {**good, 'id': 'd', 'ms': '125'}, {**good, 'id': 'e', 'cwd': 42}, {**good, 'id': 'f', 'code': 5},
               {**good, 'id': 'h', 'event': 'Stop', 'end': 1, 'files': [None]}, {**good, 'id': 'i', 'session': ['s']}, [1], 'x']
        (folder / 'a.jsonl').write_text('\n'.join(json.dumps(item, ensure_ascii=False) for item in (good, *bad)) + '\n', encoding='utf-8')
        with patch.object(rules, 'LOG', folder), patch.object(hook_audit, 'HOME', self.home):
            rows, broken = hook_audit.load()
            hook_audit.main(1)
        self.assertEqual((['g'], 9), ([item['id'] for item in rows], broken))

    def records(self, path, *rows):
        path = self.home / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(''.join(json.dumps(row) + '\n' for row in rows) + 'torn {"tool_use"\n', encoding='utf-8')

    def sessions(self):
        stamp, cwd = '2026-12-27T07:00:00.000Z', str(self.project)
        edit = lambda key: {'timestamp': stamp, 'cwd': cwd, 'message': {'content': [{'type': 'tool_use', 'name': 'Edit', 'id': key, 'input': {'file_path': f'{key}.py'}}]}}
        copy = {'type': 'api-request-blob', 'message': {'content': [block for key in ('c1', 'c2') for block in edit(key)['message']['content']]}}
        self.records('.claude/projects/p/one.jsonl', edit('c1'), edit('c2'), copy, edit('bad'), {'message': {'content': [None, 5]}},
                     {'timestamp': stamp, 'message': {'content': [{'type': 'tool_result', 'tool_use_id': 'bad', 'content': '<tool_use_error>x'}]}})
        self.records('.claude/projects/p/fork.jsonl', edit('c1'))
        os.utime(self.home / '.claude/projects/p/one.jsonl', (0, 0))
        self.records('.claude/projects/p/one/subagents/agent-a.jsonl', edit('c3'))
        change = lambda key, status='completed': {'timestamp': stamp, 'type': 'event_msg', 'payload': {
            'type': 'item_completed', 'item': {'type': 'FileChange', 'id': key, 'status': status, 'changes': {f'{key}.py': {}}}}}
        meta = {'timestamp': stamp, 'type': 'session_meta', 'payload': {'id': 'two', 'cwd': cwd}}
        self.records('.codex/archived_sessions/rollout-two.jsonl', meta, change('x1'), change('x2'), change('x3', 'failed'))
        call = lambda name: {'created_at': '2026-12-27T07:00:00Z', 'type': 'PLANNER_RESPONSE', 'tool_calls': [
            {'name': 'edit_file', 'args': {'Path': json.dumps(f'C:\\w\\{name}')}}, {'name': 'read_file', 'args': {}}]}
        self.records('.gemini/antigravity-cli/brain/three/.system_generated/logs/transcript.jsonl', call('g.py'), call('h.py'), call('h.py'))
        return 1798354800000

    def row(self, agent, session, when, call, **more):
        return {'id': f'{agent}{when}{call}', 't': when, 'agent': agent, 'session': session, 'event': 'PreToolUse', 'tool': 'Edit', 'call': call,
                'decision': 'passed', 'cwd': str(self.project), **more}

    def compare(self, rows, first, last=None):
        with patch.object(hook_audit, 'HOME', self.home):
            return {agent: [(kind, detail) for _, kind, detail in hook_audit.unlogged(rows, agent, first, last or first + 10**9)[1]] for agent in ('claude', 'codex', 'agy')}

    def logged(self, now, *left_out):
        rows = [self.row('claude', 'one', now, 'c1'), self.row('claude', 'one', now, 'c2'), self.row('claude', 'one', now, 'c3', child='a'),
                self.row('codex', 'two', now, 'x1'), self.row('codex', 'parent', now, 'x2', child='two'),
                self.row('agy', 'three', now, 'g1', action='C:\\w\\g.py'), self.row('agy', 'root', now, 'g2', child='three', action='c:/w/h.py'),
                self.row('agy', 'three', now, 'g4', action='C:\\w\\h.py')]
        begin = [{**self.row(agent, name, now - 60_000, 'z'), 'event': 'SessionStart'} for agent, *names in (('claude', 'zero', 'one', 'fork'), ('codex', 'zero', 'two'), ('agy', 'zero', 'three')) for name in names]
        return [*begin, *(row for row in rows if row['call'] not in left_out)]

    def test_audit_finds_edits_that_no_hook_logged(self):
        now = self.sessions()
        self.assertEqual({'claude': [], 'codex': [], 'agy': []}, self.compare(self.logged(now), now - 120_000))
        found = self.compare(self.logged(now, 'c2', 'x2', 'g1'), now - 120_000)
        self.assertEqual({'claude': 'c2.py', 'codex': 'x2.py', 'agy': 'C:\\w\\g.py'}, {agent: items[0][1].split('first: ')[1] for agent, items in found.items()})
        self.assertEqual([['NOHOOK']] * 3, [[kind for kind, _ in items] for items in found.values()])

    def test_audit_reads_the_app_and_the_cli_of_antigravity(self):
        now = self.sessions()
        brain = self.home / '.gemini/antigravity-cli/brain'
        app = self.home / '.gemini/antigravity/brain'
        app.mkdir(parents=True)
        (brain / 'three').rename(app / 'three')
        self.assertEqual([], self.compare(self.logged(now), now - 120_000)['agy'])
        self.assertEqual('NOHOOK', self.compare(self.logged(now, 'g1'), now - 120_000)['agy'][0][0])

    def test_audit_names_a_session_without_a_start(self):
        now, cwd = self.sessions(), str(self.project)
        quiet = lambda day: {'timestamp': f'2026-12-{day}T07:00:00.000Z', 'cwd': cwd, 'message': {'content': 'hi'}}
        self.records('.claude/projects/p/quiet.jsonl', {'type': 'summary'}, quiet(27))
        self.records('.claude/projects/p/older.jsonl', quiet(26), quiet(27))
        self.records('.codex/sessions/rollout-guard.jsonl', {'timestamp': '2026-12-27T07:00:00.000Z', 'type': 'session_meta', 'payload': {'id': 'guard', 'cwd': cwd, 'source': {'subagent': {'other': 'guardian'}}}})
        self.records('.gemini/antigravity-cli/brain/kid/.system_generated/logs/transcript.jsonl', {'created_at': '2026-12-27T07:00:00Z', 'type': 'USER_INPUT'})
        rows = self.logged(now)
        kid = {**self.row('agy', 'three', now, 'k', child='kid'), 'event': 'SessionStart'}
        self.assertEqual({'claude': [('NOSTART', 'no SessionStart in the log, no log lines')], 'codex': [], 'agy': []}, self.compare([*rows, kid], now - 120_000))
        self.assertEqual([('NOSTART', 'no SessionStart in the log, no log lines')], self.compare(rows, now - 120_000)['agy'])
        late = [row for row in rows if not (row['event'] == 'SessionStart' and row['session'] == 'two')]
        self.assertEqual([('NOSTART', 'no SessionStart in the log, 2 log lines')], self.compare(late, now - 120_000)['codex'])
        self.assertEqual(['NOHOOK'], [kind for kind, _ in self.compare([row for row in late if row['call'] != 'x1'], now - 120_000)['codex']])
        self.assertEqual([], self.compare([row for row in rows if row['agent'] != 'claude'], now + 1)['claude'])

    def test_audit_reads_moved_and_usual_folders(self):
        now = self.sessions()
        shutil.copytree(self.home / '.claude', self.home / 'moved')
        self.records('moved/projects/p/far.jsonl', {'timestamp': '2026-12-27T07:00:00.000Z', 'message': {'content': [{'type': 'tool_use', 'name': 'Edit', 'id': 'c9', 'input': {'file_path': 'far.py'}}]}})
        self.records('moved-codex/sessions/rollout-far.jsonl', {'timestamp': '2026-12-27T07:00:00.000Z', 'type': 'session_meta', 'payload': {'id': 'far'}})
        self.assertEqual([], self.compare(self.logged(now), now - 120_000)['claude'])
        with patch.dict(os.environ, CLAUDE_CONFIG_DIR=str(self.home / 'moved'), CODEX_HOME=str(self.home / 'moved-codex')):
            found = self.compare(self.logged(now), now - 120_000)
            self.assertEqual([('NOHOOK', '1 edits without a hook record, first: far.py')], found['claude'])
            self.assertEqual(['NOSTART'], [kind for kind, _ in found['codex']])
            with patch.object(hook_audit, 'HOME', self.home):
                self.assertIn('claude: 4 edits in ', hook_audit.unlogged(self.logged(now), 'claude', now - 120_000, now + 1)[0])
        with patch.dict(os.environ, CODEX_HOME=str(self.home / '.codex')):
            late = [row for row in self.logged(now) if not (row['event'] == 'SessionStart' and row['session'] == 'two')]
            self.assertEqual(['NOSTART'], [kind for kind, _ in self.compare(late, now - 120_000)['codex']])

    def test_audit_is_not_fooled_by_an_extra_or_unnamed_record(self):
        now = self.sessions()
        twice = self.row('agy', 'three', now + 1, 'g3', action='C:\\w\\g.py')
        self.assertIn('1 edits without a hook record, first: C:\\w\\h.py', self.compare([*self.logged(now, 'g2'), twice], now - 120_000)['agy'][0][1])
        unnamed = {key: value for key, value in self.row('codex', 'two', now, 'x').items() if key != 'call'}
        self.assertEqual('NOHOOK', self.compare([*self.logged(now, 'x2'), unnamed], now - 120_000)['codex'][0][0])

    def test_audit_counts_the_copies_of_a_fork_once(self):
        now = self.sessions()
        with patch.object(hook_audit, 'HOME', self.home):
            self.assertIn('claude: 3 edits in ', hook_audit.unlogged(self.logged(now), 'claude', now - 120_000, now + 1)[0])

    def test_audit_names_edits_from_before_the_first_log_line(self):
        now = self.sessions()
        late = [{**self.row(agent, 'later', now + 60_000, 'z'), 'event': 'SessionStart'} for agent in ('claude', 'codex', 'agy')]
        found = self.compare(late, now - 120_000)
        self.assertEqual([['EARLY']] * 3, [[kind for kind, _ in items] for items in found.values()])
        self.assertIn('3 edits', found['claude'][0][1])

    def test_audit_has_no_false_alarm_at_the_edges_of_the_window(self):
        now = self.sessions()
        rows = [{**row, 't': row['t'] - 50} for row in self.logged(now)]
        self.assertEqual({'claude': [], 'codex': [], 'agy': []}, self.compare(rows, now - 10))
        self.assertEqual({'claude': [], 'codex': [], 'agy': []}, self.compare(self.logged(now, 'c2', 'x2', 'g1', 'g2', 'g4'), now - 120_000, now - 1))

    def test_audit_names_logged_edits_that_no_session_file_shows(self):
        now = self.sessions()
        for agent in ('claude', 'codex', 'agy'):
            gone = self.row(agent, 'gone', now, 'q', action='q.py')
            self.assertEqual(['UNREAD'], [kind for kind, _ in self.compare([*self.logged(now), gone], now - 120_000)[agent]])
            self.assertEqual([], self.compare([*self.logged(now), {**gone, 'decision': 'refused'}], now - 120_000)[agent])

    def test_audit_reports_a_session_without_any_log(self):
        self.sessions()
        text = io.StringIO()
        with patch.object(rules, 'LOG', self.home / 'none'), patch.object(hook_audit, 'HOME', self.home), patch.object(hook_audit.time, 'time', lambda: 1798355000), redirect_stdout(text):
            hook_audit.main(1)
        self.assertRegex(text.getvalue(), r'(?s)No hook events.*claude: 3 edits in \d sessions, 3 without a hook record.*NOHOOK \(4\)')

    def test_audit_leaves_out_edits_of_the_last_minute(self):
        self.sessions()
        text = io.StringIO()
        with patch.object(rules, 'LOG', self.home / 'none'), patch.object(hook_audit, 'HOME', self.home), patch.object(hook_audit.time, 'time', lambda: 1798354830), redirect_stdout(text):
            hook_audit.main(1)
        self.assertIn('claude: 0 edits', text.getvalue())

    def test_audit_shows_a_crash_without_an_event_and_damaged_lines(self):
        folder, text, now = self.home / 'log', io.StringIO(), int(time.time() * 1000)
        folder.mkdir()
        (folder / 'a.jsonl').write_text(json.dumps({'id': 'a', 't': now, 'agent': 'codex', 'session': 'None', 'end': 1, 'error': 'ValueError at x', 'decision': 'error'}) + '\ntorn\n', encoding='utf-8')
        with patch.object(rules, 'LOG', folder), patch.object(hook_audit, 'HOME', self.home), redirect_stdout(text):
            hook_audit.main(1)
        self.assertRegex(text.getvalue(), r'(?s)1 unreadable lines.*CRASH \(1\)')
        (folder / 'a.jsonl').write_text('torn\n', encoding='utf-8')
        with patch.object(rules, 'LOG', folder), patch.object(hook_audit, 'HOME', self.home), redirect_stdout(text):
            hook_audit.main(1)
        self.assertNotIn('No suspects', text.getvalue())

    def test_audit_pairs_each_reminder_with_its_own_turn(self):
        stop = lambda turn, left, decision='passed', **more: {'agent': 'codex', 'session': 's', 'turn': turn, 'event': 'Stop', 'end': 1, 'files': [], 'left': left, 'decision': decision, **more}
        rows = [stop('a', ['tests'], 'reminded'), stop('a', []), stop('b', ['source'], 'reminded'), stop('b', ['tests', 'source'], dropped='reminded before'),
                stop('b', ['source'], dropped='reminded before'), stop('c', ['tests'], 'reminded'), stop('d', [])]
        text = '\n'.join(hook_audit.outcomes(rows, 'codex'))
        self.assertIn('tests: reminded 2, still open after it 0, settled 1, never checked again 1', text)
        self.assertIn('source: reminded 1, still open after it 1, settled 0, never checked again 0', text)
        crashed = stop('a', [], 'error', error='ValueError at x')
        for more, wanted in (((), 'settled 0, never checked again 1'), ((stop('a', []),), 'settled 1, never checked again 0')):
            self.assertIn(wanted, '\n'.join(hook_audit.outcomes([rows[0], crashed, *more], 'codex')))

    def test_a_crash_without_a_folder_is_shown_for_each_project(self):
        text = self.printed([{'cwd': '', 'error': 'ValueError at x', 'decision': 'error'}], 'my project')
        self.assertRegex(text, r'(?s)CRASH \(1\).*unknown project')

    def test_audit_shows_every_way_through_the_research_gate(self):
        edit = lambda turn, **more: {'agent': 'agy', 'session': 's', 'turn': turn, 'event': 'PreToolUse', 'end': 1, 'decision': 'passed', **more}
        no, first = {'decision': 'refused', 'missing': ['research', 'named']}, {'decision': 'refused', 'rule': 'research', 'missing': ['research']}
        rows = [edit('a', **no), edit('a', **first), edit('a', research='claim'), edit('b', **no), edit('c', research='delegated')]
        self.assertIn('edits refused 3, let through by a lookup 0, by `Nguồn cũ` 1, delegated 1; requests with a refusal 2', '\n'.join(hook_audit.outcomes(rows, 'agy')))


if __name__ == '__main__':
    unittest.main()
