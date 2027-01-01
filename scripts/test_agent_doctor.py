import importlib.util
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location('doctor', Path(__file__).with_name('agent_doctor.py'))
doctor = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(doctor)
PROBE_SPEC = importlib.util.spec_from_file_location('probes', Path(__file__).with_name('probe_tools.py'))
probes = importlib.util.module_from_spec(PROBE_SPEC)
PROBE_SPEC.loader.exec_module(probes)
SHELL = shutil.which('pwsh') or 'powershell'


class DoctorTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.state = self.home / doctor.STATE
        self.key = 'personal-config/codex/AGENTS.md'
        self.dst = doctor.RULES[self.key]
        self.file = self.home / self.dst
        self.file.parent.mkdir()
        self.old = b'previous version\n'
        self.file.write_bytes(self.old)
        self.new = doctor.render(self.key, (doctor.ROOT / self.key).read_bytes(), self.home)
        self.batch = {self.dst: (self.key, self.old, self.new),
                      '.codex/skills/test/ref.md': ('example', None, b'data')}

    def test_rollback_removes_created_folders(self):
        doctor.deploy(self.home, self.state, self.batch)
        doctor.restore(self.home, doctor.latest(self.state), self.batch)
        self.assertFalse((self.home / '.codex/skills').exists())
        self.assertTrue((self.home / '.codex').is_dir())

    def test_rollback_keeps_folders_with_user_files(self):
        doctor.deploy(self.home, self.state, self.batch)
        extra = self.home / '.codex/skills/test/mine.md'
        extra.write_bytes(b'mine')
        doctor.restore(self.home, doctor.latest(self.state), self.batch)
        self.assertEqual(extra.read_bytes(), b'mine')

    def test_moved_repo_updates_unedited_rules(self):
        source = (doctor.ROOT / self.key).read_bytes()
        installed = source.replace(doctor.REPO_TOKEN, b'D:/old/repo')
        with patch.object(doctor, 'history', return_value={self.key: {doctor.blob(source)}}):
            self.file.write_bytes(installed)
            self.assertEqual(doctor.plan(self.home, [(self.key, [self.dst])])[1], [])
            self.file.write_bytes(installed + b'local edit')
            self.assertEqual(doctor.plan(self.home, [(self.key, [self.dst])])[1], [self.dst])

    def test_antigravity_rule_has_uninstalled_skill_fallback(self):
        rule = (doctor.ROOT / 'personal-config/antigravity/rules/icm-workspace-routing.md').read_text(encoding='utf-8')
        self.assertIn('`<MCSOCK_REPO>/<path>/SKILL.md`', rule)

    def test_mcp_template_expands_repo_token(self):
        repo = self.home / 'moved repo'
        (repo / 'scripts').mkdir(parents=True)
        script = repo / 'scripts/sync-personal-config.ps1'
        shutil.copy(doctor.ROOT / 'scripts/sync-personal-config.ps1', script)
        template = repo / 'personal-config/antigravity/mcp_config.template.json'
        template.parent.mkdir(parents=True)
        template.write_text('{"mcpServers":{"x":{"command":"<MCSOCK_REPO>\\\\tools"}}}', encoding='utf-8')
        home = self.home / 'user'
        home.mkdir()
        subprocess.run([SHELL, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(script), '-Mode', 'Apply',
                        '-HomeDir', str(home), '-IncludeTemplates'], capture_output=True, check=True, timeout=40)
        config = doctor.json.loads((home / '.gemini/config/mcp_config.json').read_text(encoding='utf-8'))
        self.assertEqual(config['mcpServers']['x']['command'], str(repo / 'tools'))

    def test_protect_local_edit(self):
        changes, conflicts = doctor.plan(self.home, [(self.key, [self.dst])])
        self.assertEqual(conflicts, [self.dst])
        self.assertEqual(len(changes), 1)
        self.assertEqual(self.file.read_bytes(), self.old)
        self.assertFalse(self.state.exists())

    def test_known_version_and_crlf(self):
        self.file.write_bytes(self.old.replace(b'\n', b'\r\n'))
        with patch.object(doctor, 'history', return_value={self.key: {doctor.blob(self.old)}}):
            self.assertEqual(doctor.plan(self.home, [(self.key, [self.dst])])[1], [])
        self.file.write_bytes(self.new.replace(b'\n', b'\r\n'))
        self.assertEqual(doctor.plan(self.home, [(self.key, [self.dst])]), ({}, []))

    def test_sync_keeps_local_rules(self):
        local = doctor.LOCAL_RULES + b'\r\n## Only here\nno final newline'
        pairs = [(self.key, [self.dst])]
        for gap in (b'', b'\n', b'\r\n\r\n'):
            with self.subTest(gap=gap):
                self.file.write_bytes(self.new.rstrip() + b'\n' + gap + local)
                self.assertEqual(doctor.plan(self.home, pairs), ({}, []))
        before = self.old + b'\n' + local
        self.file.write_bytes(before)
        with patch.object(doctor, 'history', return_value={self.key: {doctor.blob(self.old)}}):
            changes, conflicts = doctor.plan(self.home, pairs)
        self.assertEqual(conflicts, [])
        doctor.deploy(self.home, self.state, changes)
        self.assertEqual(self.file.read_bytes(), self.new + b'\n' + local)
        self.assertEqual(doctor.plan(self.home, pairs), ({}, []))
        doctor.restore(self.home, doctor.latest(self.state), changes)
        self.assertEqual(self.file.read_bytes(), before)

    def test_local_rules_do_not_hide_an_edit_above_them(self):
        self.file.write_bytes(self.new + b'edit\n\n' + doctor.LOCAL_RULES + b'\nmine\n')
        self.assertEqual(doctor.plan(self.home, [(self.key, [self.dst])])[1], [self.dst])

    def test_personal_config_keeps_local_rules_out_of_the_repo(self):
        repo = self.home / 'repo'
        (repo / 'scripts').mkdir(parents=True)
        script = repo / 'scripts/sync-personal-config.ps1'
        shutil.copy(doctor.ROOT / 'scripts/sync-personal-config.ps1', script)
        shared = repo / self.key
        local = doctor.LOCAL_RULES + b'\n## Only here\nsecret path\n'

        def run(mode):
            subprocess.run([SHELL, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(script), '-Mode', mode,
                            '-HomeDir', str(self.home)], capture_output=True, check=True, timeout=40)

        self.file.write_bytes(b'shared\n\n' + local)
        run('Export')
        self.assertEqual(shared.read_bytes(), b'shared\n')
        shared.write_bytes(b'newer\n')
        run('Apply')
        self.assertEqual(self.file.read_bytes(), b'newer\n\n' + local)

    def test_apply_repeat_and_rollback(self):
        doctor.deploy(self.home, self.state, self.batch)
        self.assertEqual(self.file.read_bytes(), self.new)
        backup = doctor.latest(self.state)
        doctor.deploy(self.home, self.state, {})
        self.assertEqual(doctor.latest(self.state), backup)
        doctor.restore(self.home, backup, self.batch)
        self.assertEqual(self.file.read_bytes(), self.old)
        self.assertFalse((self.home / '.codex/skills/test/ref.md').exists())
        self.assertIsNone(doctor.latest(self.state))

    def test_rollback_protects_new_edits(self):
        doctor.deploy(self.home, self.state, self.batch)
        self.file.write_bytes(b'new user edit')
        with self.assertRaisesRegex(ValueError, 'Changed since'):
            doctor.restore(self.home, doctor.latest(self.state), self.batch)
        self.assertEqual(self.file.read_bytes(), b'new user edit')
        self.assertEqual((self.home / '.codex/skills/test/ref.md').read_bytes(), b'data')

    def test_corrupt_backup(self):
        doctor.deploy(self.home, self.state, self.batch)
        backup = doctor.latest(self.state)
        (backup / '0').write_bytes(b'damaged')
        with self.assertRaisesRegex(ValueError, 'integrity'):
            doctor.restore(self.home, backup, self.batch)
        self.assertEqual(self.file.read_bytes(), self.new)

    def test_partial_write(self):
        original = doctor.replace

        def fail(path, data):
            if data == b'data':
                raise OSError('simulated interruption')
            original(path, data)

        with patch.object(doctor, 'replace', side_effect=fail), self.assertRaises(OSError):
            doctor.deploy(self.home, self.state, self.batch)
        self.assertEqual(self.file.read_bytes(), self.old)
        self.assertIsNone(doctor.latest(self.state))

    def test_reject_traversal(self):
        for key in ('../target', '/outside', 'foo/../bar', 'C:/tmp', 'a\\b', 'a:stream'):
            with self.assertRaises(ValueError):
                doctor.at(self.home, key)

    def test_profiles_and_budget(self):
        matrix = (doctor.ROOT / '_shared/routing-matrix.md').read_text(encoding='utf-8')
        for profile, skill in [('Quick fix', 'karpathy-guidelines'), ('Design', 'ui-ux-pro-max'),
                               ('Backend', 'tdd'), ('Code performance', 'diagnosing-bugs'),
                               ('Game & RE', 'game-recon'), ('Research', 'research'),
                               ('Desktop automation', 'agent-desktop-windows')]:
            rows = [row for row in matrix.splitlines() if row.startswith('| ' + profile + ' |')]
            self.assertEqual(len(rows), 1)
            self.assertIn(skill, rows[0])
        for name in list(doctor.RULES)[:3]:
            doc = (doctor.ROOT / name).read_bytes()
            self.assertLess(len(doc), 32 * 1024)
            self.assertIn(doctor.ORDER.encode(), doc)
        table = matrix[matrix.index('| Goal'):].split('\n\n', 1)[0]
        for name in list(doctor.RULES)[:3]:
            text = (doctor.ROOT / name).read_text(encoding='utf-8')
            self.assertIn(table, text)
            self.assertTrue(text.split(table, 1)[1].lstrip().startswith('Reference budgets'))

    def test_registry_and_installed_copy_filter(self):
        catalog = list(doctor.catalog())
        self.assertEqual(len({p for p, n, s in catalog if p != 'core'}), 5)
        self.assertEqual(len([n for p, n, s in catalog if p == 'core']), 18)
        (self.home / '.codex/skills/graphify').mkdir(parents=True)
        pairs = dict(doctor.sources(self.home))
        self.assertEqual(pairs['tools/graphify/skills/graphify/SKILL.md'], ['.codex/skills/graphify/SKILL.md'])
        self.assertNotIn('.claude/CLAUDE.md', sum(pairs.values(), []))

    def test_rules_render_repo_path(self):
        data = doctor.render(self.key, b'<MCSOCK_REPO>/design', self.home)
        self.assertNotIn(doctor.REPO_TOKEN, data)
        self.assertTrue(data.startswith(doctor.repo_label(self.home)))
        self.assertEqual(doctor.render('skills/x', doctor.REPO_TOKEN, self.home), doctor.REPO_TOKEN)

    def test_install_targets_only_present_agents(self):
        (self.home / '.claude').mkdir()
        dests = sum(dict(doctor.sources(self.home, True)).values(), [])
        self.assertIn('.claude/skills/tdd/SKILL.md', dests)
        self.assertIn('.codex/skills/icm-architect/SKILL.md', dests)
        self.assertFalse([d for d in dests if d.startswith(('.gemini', '.agents'))])
        self.assertNotIn('.claude/skills/brand/SKILL.md', dests)
        self.assertNotIn('.claude/skills/tdd/SKILL.md', sum(dict(doctor.sources(self.home)).values(), []))

    def test_install_fills_antigravity_packs(self):
        (self.home / '.gemini').mkdir()
        kept = self.home / '.gemini/config/plugins/pack-design/plugin.json'
        kept.parent.mkdir(parents=True)
        kept.write_text('{"disabled": false}', encoding='utf-8')
        pairs = list(doctor.sources(self.home, True))
        dests = {dst for key, items in pairs for dst in items}
        packs = doctor.registry()['packs']
        for pack, cfg in packs.items():
            for name in [name for name, src in cfg['skills'].items() if src]:
                self.assertIn(f'.gemini/config/plugins/{pack}/skills/{name}/SKILL.md', dests)
        made = [(key, [dst for dst in items if '/plugins/' in dst]) for key, items in pairs]
        changes, conflicts = doctor.plan(self.home, made)
        self.assertEqual(conflicts, [])
        self.assertNotIn('.gemini/config/plugins/pack-design/plugin.json', changes)
        written = {pack: changes[f'.gemini/config/plugins/{pack}/plugin.json'][2] for pack in packs if pack != 'pack-design'}
        for pack, data in written.items():
            value = doctor.json.loads(data)
            self.assertEqual((pack, True), (value['name'], value['disabled']))
        doctor.deploy(self.home, self.state, changes)
        self.assertEqual(doctor.plan(self.home, made)[0], {})
        with patch.object(doctor.sys, 'argv', ['doctor', 'rollback', '--home', str(self.home)]):
            self.assertEqual(doctor.main(), 0)
        self.assertEqual([kept], [path for path in (self.home / '.gemini').rglob('*') if path.is_file()])

    def test_graphify_version_is_checked_for_pip_and_uv(self):
        version = doctor.tomllib.loads((doctor.ROOT / 'tools/graphify/pyproject.toml').read_text(encoding='utf-8'))['project']['version']
        for folder in ('Python/Python314/site-packages', 'uv/tools/graphifyy/Lib/site-packages'):
            for installed, warnings in (('0.0.1', 1), (version, 0)):
                info = self.home / 'AppData/Roaming' / folder / f'graphifyy-{installed}.dist-info'
                info.mkdir(parents=True)
                with self.subTest(folder=folder, installed=installed), patch('builtins.print') as shown:
                    doctor.check_versions(self.home)
                    self.assertEqual(warnings, shown.call_count)
                info.rmdir()

    def test_release_docs_are_pinned_and_scoped(self):
        root = self.home / '.local/share/codex-tools/rea/node_modules/rea-agents'
        key = 'skills/reverse-engineer-anything/SKILL.md'
        path = root / key
        path.parent.mkdir(parents=True)
        path.write_bytes(b'release')
        version = doctor.json.loads((doctor.ROOT / 'mcp-servers/rea/package.json').read_text(encoding='utf-8'))['version']
        (root / 'package.json').write_text(doctor.json.dumps({'version': version}), encoding='utf-8')
        pin = {'version': version, 'files': {'SKILL.md': doctor.digest(b'release')}}
        with patch.object(doctor, 'registry', return_value={'reaClaudeRelease': pin}):
            self.assertEqual(doctor.release_docs(self.home), {'.claude/' + key: b'release'})
            path.write_bytes(b'unexpected')
            with self.assertRaisesRegex(ValueError, 'Unexpected REA'):
                doctor.release_docs(self.home)

    def test_export_keeps_credentials_out_of_the_repo(self):
        repo, home = self.home / 'repo', self.home / 'user'
        script = repo / 'scripts/sync-personal-config.ps1'
        for folder in (script.parent, home / '.codex', home / '.gemini/config'):
            folder.mkdir(parents=True)
        shutil.copy(doctor.ROOT / 'scripts/sync-personal-config.ps1', script)
        toml, mcp = 'personal-config/codex/config.template.toml', 'personal-config/antigravity/mcp_config.template.json'
        plain = (doctor.ROOT / toml).read_text(encoding='utf-8')
        secret = '\n'.join(('api_key = "S3CRET"', 'bearer_token = \'S3CRET\'', 'http_headers = { Authorization = "Bearer S3CRET", X-Org = "S3CRET" }', 'env = { GITHUB_TOKEN = "S3CRET", MY_PAT = "S3CRET", GOOD_HOME = \'C:\\tools\' }',
                            'url = "https://me:S3CRET@x.io/mcp?api_key=S3CRET&b=S3CRET"', 'args = ["-y", "--api-key", "S3CRET", "--token=S3CRET", "--header", "Authorization: Bearer S3CRET", "sk-S3CRETS3CRET"]')) + '\n'
        source = plain.replace('[mcp_servers.context7]\nurl = "https://mcp.context7.com/mcp"\n', f'[mcp_servers.context7]\n{secret}').replace('[mcp_servers.rea.env]\n', '[mcp_servers.rea.env]\nMY_PAT = "S3CRET"\n')
        (home / '.codex/config.toml').write_text(source, encoding='utf-8')
        servers = doctor.json.loads((doctor.ROOT / mcp).read_text(encoding='utf-8'))
        servers['mcpServers']['x'] = {'env': {'GITHUB_PERSONAL_ACCESS_TOKEN': 'S3CRET', 'MY_PAT': 'S3CRET', 'GOOD_HOME': 'C:\\tools'}, 'headers': {'Authorization': 'Bearer S3CRET', 'X-Org': 'S3CRET'}, 'apiKey': 'S3CRET',
                                      'serverUrl': 'https://me:S3CRET@x.io/mcp?api_key=S3CRET', 'args': ['-y', '--api-key', 'S3CRET', '--token=S3CRET', 'Authorization: Bearer S3CRET', 'sk-S3CRETS3CRET']}
        (home / '.gemini/config/mcp_config.json').write_text(doctor.json.dumps(servers), encoding='utf-8')
        subprocess.run([SHELL, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(script), '-Mode', 'Export', '-HomeDir', str(home)], capture_output=True, check=True, timeout=40)
        shown = (repo / toml).read_text(encoding='utf-8')
        self.assertNotIn('S3CRET', shown)
        config, old = doctor.tomllib.loads(shown), doctor.tomllib.loads(plain)
        self.assertEqual(config['mcp_servers']['context7']['env']['GOOD_HOME'], 'C:\\tools')
        del config['mcp_servers']['rea']['env']['MY_PAT']
        for name in ('rea', 'chrome-devtools', 'agent-desktop', 'fast-anything'):
            self.assertEqual(config['mcp_servers'][name], old['mcp_servers'][name])
        shown = (repo / mcp).read_text(encoding='utf-8')
        self.assertNotIn('S3CRET', shown)
        found = doctor.json.loads(shown)['mcpServers']
        self.assertEqual(('C:\\tools', '-y'), (found['x']['env']['GOOD_HOME'], found['x']['args'][0]))
        for name in ('context7', 'chrome-devtools', 'agent-desktop'):
            self.assertEqual(found[name], servers['mcpServers'][name])

    def test_budget_script_loses_no_file(self):
        home = self.home / 'small home'
        roots = ('.gemini/config', '.codex', '.agents')
        for root in roots:
            (home / root / 'skills/agent-desktop-linux').mkdir(parents=True)
            (home / root / 'skills/agent-desktop-linux/mine.txt').write_text(root, encoding='utf-8')
        pack = home / '.gemini/config/plugins/pack-game-re/mcp_config.json'
        pack.parent.mkdir(parents=True)
        pack.write_text('{"mcpServers": {"mine": {"command": "x"}}}', encoding='utf-8')
        (home / '.gemini/config/mcp_config.json').write_text('{"mcpServers": {"rea": {"command": "rea"}, "other": {"command": "y"}}}', encoding='utf-8')
        (home / '.codex/config.toml').write_text('[mcp_servers.rea]\nenabled = true # mine\n', encoding='utf-8')
        script = doctor.ROOT / 'scripts/optimize-agent-budget.ps1'
        subprocess.run([SHELL, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(script), '-HomeDir', str(home)], capture_output=True, check=True, timeout=60)
        for root in roots:
            self.assertFalse((home / root / 'skills/agent-desktop-linux').exists())
            self.assertEqual([root], [file.read_text(encoding='utf-8') for file in (home / root).glob('skills-removed/*/agent-desktop-linux/mine.txt')])
        self.assertEqual({'mine', 'rea'}, set(doctor.json.loads(pack.read_text(encoding='utf-8'))['mcpServers']))
        self.assertEqual('[mcp_servers.rea]\nenabled = false # mine\n', (home / '.codex/config.toml').read_text(encoding='utf-8'))

    def test_upstream_sync_refuses_an_unknown_name(self):
        script = doctor.ROOT / 'scripts/sync-upstream.ps1'
        done = subprocess.run([SHELL, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(script), '-Only', 'no-such-repo'], capture_output=True, text=True, timeout=60)
        self.assertNotEqual(0, done.returncode)
        self.assertIn('no-such-repo', done.stdout + done.stderr)

    def test_windows_template_restore_preserves_existing_configs(self):
        home = self.home / 'Windows User'
        home.mkdir()
        script = doctor.ROOT / 'scripts/sync-personal-config.ps1'
        cmd = [SHELL, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(script), '-Mode', 'Apply',
               '-HomeDir', str(home), '-IncludeTemplates']
        subprocess.run(cmd, capture_output=True, check=True, timeout=40)
        codex = home / '.codex/config.toml'
        gemini = home / '.gemini/config/mcp_config.json'
        config = doctor.tomllib.loads(codex.read_text(encoding='utf-8'))
        servers = config['mcp_servers']
        self.assertFalse(servers['rea']['enabled'])
        self.assertTrue(servers['chrome-devtools']['args'][0].startswith(home.as_posix() + '/'))
        folder = str(home / 'AppData/Local/AgentDesktop/state-1.4')
        self.assertEqual(servers['agent-desktop']['env']['AGENT_DESKTOP_HOME'], folder)
        agy = doctor.json.loads(gemini.read_text(encoding='utf-8'))
        self.assertEqual(agy['mcpServers']['agent-desktop']['env']['AGENT_DESKTOP_HOME'], folder)
        originals = {path: path.read_bytes() for path in (codex, gemini)}
        for path in originals:
            path.write_bytes(b'local content')
        subprocess.run(cmd, capture_output=True, check=True, timeout=40)
        for path, original in originals.items():
            self.assertEqual(path.read_bytes(), b'local content')
            self.assertEqual(path.with_name(path.name + '.from-repo').read_bytes(), original)

    def test_probe_coverage_and_failure_reporting(self):
        names = [*probes.BASIC, *probes.EXERCISES]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(set(doctor.CLI), set(names) - probes.NPM_NAMES)
        for name in probes.MANIFESTS:
            self.assertTrue(probes.expected(name))
        with tempfile.TemporaryDirectory() as folder, patch.object(probes, 'ROOT', Path(folder)), patch.object(probes, 'exercise', return_value='1.0.0'), \
                patch.object(probes, 'LOCAL', self.home):
            (self.home / 'cli-hub.exe').touch()
            path = Path(folder) / probes.MANIFESTS['cli-hub.exe']
            path.parent.mkdir(parents=True)
            path.write_text('setup(version=VERSION)', encoding='utf-8')
            status, _, detail = probes.probe('cli-hub.exe')
            self.assertEqual(('FAIL', 'no version in setup.py'), (status, detail))
        with patch.object(probes, 'LOCAL', self.home):
            self.assertEqual(probes.probe('adb.cmd')[0], 'FAIL')
            (self.home / 'adb.cmd').touch()
            with patch.object(probes, 'execute', return_value=''):
                self.assertEqual(probes.probe('adb.cmd')[0], 'FAIL')
            with patch.object(probes, 'execute', side_effect=subprocess.TimeoutExpired('adb', 1)):
                self.assertEqual(probes.probe('adb.cmd'), ('FAIL', 'adb.cmd', 'timeout'))
            with patch.object(probes, 'execute', return_value='Android Debug Bridge version 1.0'):
                self.assertEqual(probes.probe('adb.cmd')[0], 'PASS')

    def test_cmd_tools_also_count_as_exe(self):
        folder = self.home / '.local/bin'
        folder.mkdir(parents=True)
        for name, found in (('graphify.txt', False), ('graphify.exe', True), ('graphify.cmd', True)):
            file = folder / name
            file.touch()
            with self.subTest(name=name), patch('builtins.print') as shown:
                doctor.checks(self.home, False)
                line = next(call.args for call in shown.call_args_list if 'CLI files' in call.args)
                self.assertEqual(found, 'graphify.cmd' not in line[-1])
            with self.subTest(probe=name), patch.object(probes, 'LOCAL', folder), \
                    patch.object(probes, 'exercise', return_value=probes.expected('graphify.cmd')) as run:
                self.assertEqual('PASS' if found else 'FAIL', probes.probe('graphify.cmd')[0])
                if found:
                    self.assertEqual(file, run.call_args.args[1])
            file.unlink()

    def test_uipro_offline_uses_skill_manifest(self):
        folder = self.home / 'skills/ui-ux-pro-max'
        (folder / 'cli').mkdir(parents=True)
        (folder / 'skill.json').write_text('{"version":"2.15.0"}', encoding='utf-8')
        (folder / 'cli/package.json').write_text('{"version":"2.5.0"}', encoding='utf-8')
        (self.home / 'uipro.cmd').touch()
        with patch.object(probes, 'ROOT', self.home), patch.object(probes, 'NPM', self.home), \
                patch.object(probes, 'exercise', return_value='2.15.0'), patch('urllib.request.urlopen') as fetch:
            status, _, detail = probes.probe('uipro.cmd')
            self.assertEqual(status, 'PASS')
            self.assertIn('skill.json', detail)
            fetch.assert_not_called()

    def test_npm_lookup_uses_scoped_name_and_validates_response(self):
        with patch('urllib.request.urlopen') as fetch:
            response = fetch.return_value.__enter__.return_value
            response.read.return_value = b'{"name":"@google/design.md","version":"0.5.0"}'
            self.assertEqual(probes.npm_latest('@google/design.md'), '0.5.0')
            self.assertEqual(fetch.call_args.args[0], 'https://registry.npmjs.org/@google%2Fdesign.md/latest')
            self.assertGreater(fetch.call_args.kwargs['timeout'], 0)
            for payload in (b'{}', b'[]', b'{"name":"other","version":"0.5.0"}',
                            b'{"name":"@google/design.md","version":"bad"}', b'not json'):
                response.read.return_value = payload
                with self.assertRaises(ValueError):
                    probes.npm_latest('@google/design.md')

    def test_npm_online_distinguishes_repo_and_published_versions(self):
        with patch.object(probes, 'expected', return_value='7.0.0'), \
                patch.object(probes, 'npm_latest', return_value='7.1.0') as lookup:
            status, _, detail = probes.version_result('rea.cmd', '7.0.0', True)
            lookup.assert_called_once_with('rea-agents')
            self.assertEqual(status, 'WARN')
            self.assertIn('7.1.0', detail)
            self.assertIn('7.0.0', detail)
            self.assertEqual(probes.version_result('rea.cmd', '7.1.0', True)[0], 'PASS')
            self.assertEqual(probes.version_result('rea.cmd', '7.2.0', True)[0], 'WARN')

    def test_registry_unavailable_warns_and_reports_fallback(self):
        with patch.object(probes, 'expected', return_value='2.15.0'):
            for error in (TimeoutError(), ValueError(), OSError()):
                with patch.object(probes, 'npm_latest', side_effect=error):
                    status, _, detail = probes.version_result('uipro.cmd', '2.14.0', True)
                    self.assertEqual(status, 'WARN')
                    for part in ('unavailable', 'skill.json', '2.14.0', '2.15.0'):
                        self.assertIn(part, detail)

    def test_source_installs_never_query_npm(self):
        with patch.object(probes, 'npm_latest') as lookup:
            for name in ('agent-reach.exe', 'specify.exe', 'skillspector.exe', 'graphify.cmd',
                         'auto-ontology-mcp.exe', 'cli-hub.exe', 'um.exe'):
                actual = probes.expected(name)
                status, _, detail = probes.version_result(name, actual, True)
                self.assertEqual(status, 'PASS')
                self.assertIn(probes.MANIFESTS[name], detail)
                self.assertEqual(probes.version_result(name, '0.0.0', True)[0], 'WARN')
            lookup.assert_not_called()

    def test_probe_detects_private_state_permission_denial(self):
        folder = self.home / 'private'
        config = {'mcp_servers': {'agent-desktop': {'env': {'AGENT_DESKTOP_HOME': str(folder)}}}}
        response = {'ok': True, 'data': {'state_root': str(folder), 'state_root_privacy': {'ok': False}}}
        with patch.object(probes.tomllib, 'loads', return_value=config):
            (self.home / '.codex/config.toml').touch()
            with self.assertRaisesRegex(ValueError, 'privacy'):
                probes.desktop_state(self.home, response)

    def test_channel_status_by_action(self):
        failed = dict(channel='web', action='read', passed=False, error={'code': 'PLATFORM_BLOCKED'})
        ok = dict(failed, passed=True, error=None)
        for rows, expected in [([ok], 'PASS'), ([failed], 'FAIL'), ([failed, ok], 'WARN'),
                               ([ok, failed], 'WARN'), ([ok, dict(failed, action='search')], 'FAIL')]:
            with patch.object(probes, 'reach_json', return_value={'results': rows}):
                self.assertEqual(probes.channel_probe('web')[0], expected)

    def test_missing_video_does_not_imply_channel_is_down(self):
        row = dict(channel='bilibili', action='read', passed=False, error={'code': 'NOT_FOUND'})
        results = [row, dict(row, error={'code': 'UPSTREAM_BROKEN'}), dict(row, action='subtitle')]
        replies = [{'results': results}, {'items': [{'url': '/video/BV0000000000'}]},
                   {'ok': True}, {'ok': False, 'error': {'code': 'NEED_LOGIN'}}]
        with patch.object(probes, 'reach_json', side_effect=replies):
            status, _, detail = probes.channel_probe('bilibili')
        self.assertEqual(status, 'WARN')
        self.assertIn('NEED_LOGIN', detail)
        self.assertIn('original fixture unavailable', detail)

    @unittest.skipUnless(shutil.which('node'), 'Node.js is required for the OpenCLI adapter tests')
    def test_reddit_search_cards(self):
        subprocess.run(['node', str(Path(__file__).with_name('test_reddit_search.mjs'))],
                       check=True, timeout=20)

    def test_reddit_override_protects_existing_edits(self):
        key = 'personal-config/opencli/clis/reddit/search.js'
        dst = '.opencli/clis/reddit/search.js'
        self.assertNotIn(key, dict(doctor.sources(self.home)))
        target = self.home / dst
        target.parent.mkdir(parents=True)
        target.write_bytes(b'personal customization')
        pairs = dict(doctor.sources(self.home))
        self.assertEqual(pairs[key], [dst])
        _, conflicts = doctor.plan(self.home, [(key, pairs[key])])
        self.assertEqual(conflicts, [dst])
        self.assertEqual(target.read_bytes(), b'personal customization')

    def test_wrapper_isolated_home(self):
        (self.home / '.opencli').mkdir()
        adapter = self.home / '.opencli/clis/reddit/search.js'
        wrapper = Path(__file__).with_name('agent-doctor.ps1')
        for mode in ('DryRun', 'Sync', 'Check', 'Rollback'):
            if mode == 'DryRun':
                self.file.unlink()
            run = subprocess.run([SHELL, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(wrapper), '-' + mode,
                                  '-HomeDir', str(self.home)], capture_output=True, timeout=90)
            self.assertEqual(run.returncode, 0, run.stdout[-600:] + run.stderr[-600:])
            self.assertEqual(self.file.exists(), mode in ('Sync', 'Check'))
            self.assertEqual(adapter.exists(), mode in ('Sync', 'Check'))
            if adapter.exists():
                self.assertEqual(adapter.read_bytes(), (doctor.ROOT / 'personal-config/opencli/clis/reddit/search.js').read_bytes())


if __name__ == '__main__':
    start = time.perf_counter()
    result = unittest.main(verbosity=2, exit=False)
    print(f'Offline checks in {time.perf_counter() - start:.2f}s. Seven routing cases. No model calls.')
    raise SystemExit(not result.result.wasSuccessful())
