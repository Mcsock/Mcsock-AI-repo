import importlib.util
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location('doctor', Path(__file__).with_name('agent_doctor.py'))
doctor = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(doctor)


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
        self.new = (doctor.ROOT / self.key).read_bytes()
        self.batch = {self.dst: (self.key, self.old, self.new),
                      '.codex/skills/test/ref.md': ('example', None, b'data')}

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
            self.assertLess(len(doc), 8000)
            self.assertIn(doctor.ORDER.encode(), doc)
        table = matrix[matrix.index('| Goal'):].split('\n\n', 1)[0]
        for name in list(doctor.RULES)[:3]:
            text = (doctor.ROOT / name).read_text(encoding='utf-8')
            self.assertIn(table, text)
            self.assertTrue(text.split(table, 1)[1].lstrip().startswith('Reference budgets'))

    def test_registry_and_installed_copy_filter(self):
        catalog = list(doctor.catalog())
        self.assertEqual(len({p for p, n, s in catalog if p != 'core'}), 5)
        self.assertEqual(len([n for p, n, s in catalog if p == 'core']), 14)
        (self.home / '.codex/skills/graphify').mkdir(parents=True)
        pairs = dict(doctor.sources(self.home))
        self.assertEqual(pairs['tools/graphify/skills/graphify/SKILL.md'], ['.codex/skills/graphify/SKILL.md'])
        self.assertNotIn('.claude/CLAUDE.md', sum(pairs.values(), []))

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

    def test_wrapper_isolated_home(self):
        wrapper = Path(__file__).with_name('agent-doctor.ps1')
        for mode in ('DryRun', 'Sync', 'Check', 'Rollback'):
            if mode == 'DryRun':
                self.file.unlink()
            run = subprocess.run(['pwsh', '-NoProfile', '-File', str(wrapper), '-' + mode,
                                  '-HomeDir', str(self.home)], capture_output=True, timeout=90)
            self.assertEqual(run.returncode, 0, run.stdout[-600:] + run.stderr[-600:])
            self.assertEqual(self.file.exists(), mode in ('Sync', 'Check'))


if __name__ == '__main__':
    start = time.perf_counter()
    result = unittest.main(verbosity=2, exit=False)
    print(f'Offline checks in {time.perf_counter() - start:.2f}s. Seven routing cases. No model calls.')
    raise SystemExit(not result.result.wasSuccessful())
