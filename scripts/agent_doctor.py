import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import tomllib
import uuid

ROOT = Path(__file__).resolve().parents[1]
RULES = {
    'personal-config/codex/AGENTS.md': '.codex/AGENTS.md',
    'personal-config/claude/CLAUDE.md': '.claude/CLAUDE.md',
    **{'personal-config/antigravity/rules/' + name: '.gemini/config/rules/' + name
       for name in ('icm-workspace-routing.md', 'pre-code-research-and-intake.md', 'coding-and-context.md')},
    'personal-config/opencli/clis/reddit/search.js': '.opencli/clis/reddit/search.js'
}
ORDER = 'ICM when applicable -> Global Rules -> Task Router -> Verification'
CLI = 'uv.exe uvx.exe uvw.exe auto-ontology-mcp.exe rea.cmd adb.cmd apktool.cmd rizin.cmd objdump.cmd graphify.cmd um.exe specify.exe skillspector.exe agent-reach.exe cli-hub.exe'.split()
STATE = '.local/state/mcsock-agent'
REPO_TOKEN = b'<MCSOCK_REPO>'
LOCAL_RULES = b'<!-- mcsock:local-rules -->'
INSTALLED_LABEL = re.compile(rb'`([^`\r\n]+)/personal-config/skills\.json`')
CLAUDE_PACK_SKILLS = {'ui-ux-pro-max', 'tdd', 'research', 'game-recon'}
SKIP = {'.git', '.venv', 'node_modules', '__pycache__'}


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, timeout=60).decode('utf-8').strip()


def at(base, key):
    parts = key.split('/')
    if any(not part or part in ('.', '..') or '\\' in part or ':' in part for part in parts):
        raise ValueError(f'Unsafe path {key}')
    path = base
    for part in parts:
        path /= part
        if path.is_symlink() or path.is_junction():
            raise ValueError(f'Linked path {path}')
    return path


def digest(data):
    return None if data is None else hashlib.sha256(data).hexdigest()


def normalized(data):
    return data if b'\0' in data else data.replace(b'\r\n', b'\n')


def blob(data):
    data = normalized(data)
    return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()


def read(path):
    return path.read_bytes() if path.exists() else None


def replace(path, data):
    if data is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        f.write(data)
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def registry():
    return json.loads((ROOT / 'personal-config/skills.json').read_text(encoding='utf-8'))


def catalog():
    cfg = registry()
    groups = {'core': cfg['core'], **{key: val['skills'] for key, val in cfg['packs'].items()}}
    seen = set()
    for pack, items in groups.items():
        if not re.fullmatch(r'core|pack-[a-z0-9-]+', pack):
            raise ValueError(pack)
        for name, src in items.items():
            if name in seen or not re.fullmatch(r'[a-z0-9-]+', name):
                raise ValueError(name)
            seen.add(name)
            if src and src.split('/')[0] not in ('tools', 'skills', 'mcp-servers', 'design'):
                raise ValueError(src)
            yield pack, name, src


def folders(pack, name):
    if pack == 'core':
        return [x + '/skills/' + name for x in ['.codex', '.agents', '.claude', '.gemini/config']]
    return [f'.codex/skills-vault/{pack}/{name}', f'.agents/skills-vault/{pack}/{name}',
            f'.claude/skills/{name}', f'.gemini/config/plugins/{pack}/skills/{name}']


def repo_label(home):
    try:
        return ('~/' + ROOT.relative_to(home).as_posix()).encode()
    except ValueError:
        return ROOT.as_posix().encode()


def render(key, data, home):
    return data.replace(REPO_TOKEN, repo_label(home)) if key in RULES else data


def untokenized(key, data, home):
    labels = {repo_label(home)}
    if key in RULES:
        labels.update(INSTALLED_LABEL.findall(data))
    return {data, *(data.replace(label, REPO_TOKEN) for label in labels)}


def split_local(dst, data):
    if data is None or dst not in RULES.values() or LOCAL_RULES not in data:
        return data, b''
    shared, mark, local = data.partition(LOCAL_RULES)
    return shared.rstrip() + b'\n', b'\n' + mark + local


def installable(home, pack, name, folder):
    if not at(home, folder.split('/')[0]).is_dir():
        return False
    if pack == 'core' or folder.startswith(('.codex/skills-vault/', '.gemini/config/plugins/')):
        return True
    return folder.startswith('.claude/') and name in CLAUDE_PACK_SKILLS


def sources(home, install=False):
    for key, dst in RULES.items():
        if at(home, dst.split('/')[0]).is_dir():
            yield key, [dst]
    items = list(catalog())
    roots = {src for pack, name, src in items if src}
    tree = collections.defaultdict(list)
    for key in git('ls-files', '-z', '--', *sorted(roots)).split('\0'):
        parts = key.split('/')
        if not key or SKIP.intersection(parts):
            continue
        for i in range(2, len(parts)):
            parent = '/'.join(parts[:i])
            if parent in roots:
                tree[parent].append(key)
                break
    absent = []
    external = []
    for pack, name, src in items:
        if not src:
            external.append(name)
            continue
        if src + '/SKILL.md' not in tree[src]:
            raise ValueError(f'Missing tracked entry for {name} in {src}')
        targets = [d for d in folders(pack, name)
                   if at(home, d).is_dir() or install and installable(home, pack, name, d)]
        if not targets:
            absent.append(name)
            continue
        for key in tree[src]:
            yield key, [d + key[len(src):] for d in targets]
    print('[INFO] External skills left untouched:', ', '.join(external))
    if absent:
        print('[INFO] No installed copy for', len(absent), 'skills')


def history(keys):
    known = collections.defaultdict(set)
    paths = sorted(keys)
    for i in range(0, len(paths), 90):
        lines = git('log', '--format=', '--raw', '--no-abbrev', '--no-renames', '--', *paths[i:i + 90])
        for line in lines.splitlines():
            if line.startswith(':'):
                meta, key = line.split('\t', 1)
                known[key].update(meta.split()[2:4])
    return known


def manifests(targets):
    for name, pack in registry()['packs'].items():
        folder = f'.gemini/config/plugins/{name}/'
        if any(dst.startswith(folder + 'skills/') for dst in targets):
            value = {'name': name, 'displayName': pack['displayName'], 'version': '1.0.0',
                     'description': pack['description'], 'disabled': True}
            yield folder + 'plugin.json', (json.dumps(value, indent=2) + '\n').encode()


def release_docs(home):
    package = '.local/share/codex-tools/rea/node_modules/rea-agents'
    manifest = at(home, package + '/package.json')
    if not manifest.is_file():
        return {}
    pin = registry()['reaClaudeRelease']
    for path in (manifest, ROOT / 'mcp-servers/rea/package.json'):
        if json.loads(path.read_text(encoding='utf-8-sig'))['version'] != pin['version']:
            return {}
    docs = {}
    for rel, expected in pin['files'].items():
        key = 'skills/reverse-engineer-anything/' + rel
        data = at(home, package + '/' + key).read_bytes()
        if digest(data) != expected:
            raise ValueError('Unexpected REA package content: ' + rel)
        docs['.claude/' + key] = data
    print('[INFO] Claude REA release docs verified:', len(docs))
    return docs


def plan(home, pairs):
    checked = 0
    changes = {}
    wanted = set()
    targets = set()
    releases = release_docs(home)
    for key, destinations in pairs:
        source = at(ROOT, key).read_bytes()
        for dst in destinations:
            targets.add(dst)
            data = releases.get(dst, render(key, source, home))
            installed = read(at(home, dst))
            old, local = split_local(dst, installed)
            checked += 1
            if old == data or dst not in releases and old is not None and normalized(old) == normalized(data):
                continue
            if dst in changes:
                raise ValueError(f'Duplicate target {dst}')
            changes[dst] = (key, installed, data + local)
            if old is not None:
                wanted.add(key)
    for dst, data in manifests(targets):
        checked += 1
        if not at(home, dst).exists():
            changes[dst] = ('personal-config/skills.json', None, data)
    known = history(wanted)
    packages = registry()['previousPackages']
    conflicts = []
    for dst, (key, installed, new) in changes.items():
        old = split_local(dst, installed)[0]
        if old is not None and not {blob(x) for x in untokenized(key, old, home)} & known[key]:
            if digest(normalized(old)) != packages.get(key, {}).get('sha256'):
                conflicts.append(dst)
    print(f'[INFO] Checked {checked} files, {len(changes)} differences, {len(conflicts)} protected')
    return changes, conflicts


def save_json(path, value):
    replace(path, json.dumps(value, indent=2).encode())


def restore(home, folder, allowed, resume=False):
    records = json.loads(at(folder, 'journal.json').read_text(encoding='utf-8'))
    pending = []
    for i, record in enumerate(records):
        key, before, after = record
        if key not in allowed:
            raise ValueError(f'Unmanaged rollback path {key}')
        path = at(home, key)
        current = digest(read(path))
        if resume and current == before:
            continue
        if current != after:
            raise ValueError(f'Changed since sync: {key}')
        data = at(folder, str(i)).read_bytes() if before else None
        if digest(data) != before:
            raise ValueError(f'Backup integrity failed: {key}')
        pending.append((key, after, data))
    created = read(at(folder, 'dirs.json'))
    created = json.loads(created) if created else []
    for key in created:
        if not any(dst.startswith(key + '/') for dst in allowed):
            raise ValueError(f'Unmanaged rollback folder {key}')
    replace(folder / 'restoring', b'')
    for key, after, data in reversed(pending):
        path = at(home, key)
        if digest(read(path)) != after:
            raise ValueError(f'Concurrent edit: {key}')
        replace(path, data)
        if digest(read(path)) != digest(data):
            raise ValueError(f'Restore failed: {key}')
    for key in sorted(created, key=lambda k: k.count('/'), reverse=True):
        path = at(home, key)
        if path.is_dir() and not any(path.iterdir()):
            path.rmdir()
    replace(folder / 'restored', b'')
    print(f'[PASS] Restored {len(pending)} files from {folder.name}')


def latest(state):
    if state.exists():
        for path in sorted(state.iterdir(), reverse=True):
            if re.fullmatch('[0-9]+-[a-f0-9]+', path.name):
                folder = at(state, path.name)
                if (folder / 'journal.json').exists() and not (folder / 'restored').exists():
                    return folder


def missing_folders(home, keys):
    found = set()
    for key in keys:
        parts = key.split('/')[:-1]
        for i in range(1, len(parts) + 1):
            parent = '/'.join(parts[:i])
            if not at(home, parent).is_dir():
                found.add(parent)
    return sorted(found)


def deploy(home, state, changes):
    if not changes:
        print('[PASS] Already synchronized')
        return
    folder = state / f'{time.time_ns()}-{uuid.uuid4().hex[:8]}'
    folder.mkdir(parents=True)
    records = []
    for i, (dst, (key, old, data)) in enumerate(changes.items()):
        if old is not None:
            replace(folder / str(i), old)
            if digest((folder / str(i)).read_bytes()) != digest(old):
                raise ValueError(f'Backup failed: {dst}')
        records.append([dst, digest(old), digest(data)])
    save_json(folder / 'dirs.json', missing_folders(home, [k for k, v in changes.items() if v[2] is not None]))
    save_json(folder / 'journal.json', records)
    print('[INFO] Backup:', folder)
    try:
        for dst, (key, old, data) in changes.items():
            path = at(home, dst)
            if read(path) != old:
                raise ValueError(f'Concurrent edit: {dst}')
            replace(path, data)
            if read(path) != data:
                raise ValueError(f'Failed verification: {dst}')
        replace(folder / 'complete', b'')
    except BaseException:
        restore(home, folder, set(changes), True)
        raise
    print(f'[PASS] Applied and verified {len(changes)} files')


def checks(home, online):
    matrix = (ROOT / '_shared/routing-matrix.md').read_text(encoding='utf-8')
    section = matrix.split('## Task Router\n', 1)[1].split('\n## ', 1)[0]
    table = section[section.index('| Goal'):].split('\n\n', 1)[0]
    if len(table.splitlines()) != 9:
        raise ValueError('Expected seven task profiles')
    for name in ['AGENTS.md', '_shared/routing-matrix.md', *list(RULES)[:3]]:
        text = (ROOT / name).read_text(encoding='utf-8')
        if ORDER not in text or name != 'AGENTS.md' and table not in text:
            raise ValueError('Routing mismatch: ' + name)
    print('[PASS] Common priority and seven task profiles')
    head = git('rev-parse', 'HEAD')
    if git('status', '--porcelain', '--untracked-files=normal'):
        print('[INFO] Local changes present. HEAD comparison excludes these changes.')
    if online:
        branch = git('branch', '--show-current')
        if not branch:
            raise ValueError('No active branch')
        remote = git('ls-remote', '--exit-code', 'origin', f'refs/heads/{branch}').split()[0]
        print('[PASS]' if head == remote else '[WARN]', 'origin/' + branch, remote[:12], 'HEAD', head[:12])
    else:
        print('[INFO] Local HEAD', head[:12], 'use -Online for remote comparison')
    cfg = home / '.codex/config.toml'
    if cfg.is_file():
        values = tomllib.loads(cfg.read_text(encoding='utf-8-sig'))
        compact = values.get('model_auto_compact_token_limit')
        print('[PASS]' if compact == 400000 else '[WARN]', 'Auto compact', compact)
        servers = values.get('mcp_servers', {})
        missing = {'context7', 'chrome-devtools', 'agent-desktop'} - {k for k, v in servers.items() if v.get('enabled', True)}
        desktop = servers.get('agent-desktop', {}).get('env', {}).get('AGENT_DESKTOP_HOME')
        if not desktop:
            print('[WARN] Agent Desktop has no explicit state directory. Test the active MCP permissions.')
        disabled = servers.get('rea', {}).get('enabled') is False
        print('[PASS]' if not missing and disabled else '[WARN]', 'MCP config, REA disabled:', disabled, 'missing:', sorted(missing))
    else:
        print('[WARN] No Codex config')
    missing = [c for c in CLI if not any((home / '.local/bin' / name).is_file() for name in (c, Path(c).stem + '.exe'))]
    print('[WARN]' if missing else '[PASS]', 'CLI files', len(CLI) - len(missing), '/', len(CLI), ', '.join(missing))


def check_versions(home):
    for label, package, source in [
        ('REA', '.local/share/codex-tools/rea/node_modules/rea-agents/package.json', 'mcp-servers/rea/package.json'),
        ('agent-desktop', 'AppData/Roaming/npm/node_modules/agent-desktop/package.json', 'tools/agent-desktop/Cargo.toml')]:
        path = home / package
        if path.is_file():
            installed = json.loads(path.read_text(encoding='utf-8-sig'))['version']
            data = (ROOT / source).read_text(encoding='utf-8')
            expected = json.loads(data)['version'] if source.endswith('json') else tomllib.loads(data)['workspace']['package']['version']
            if installed != expected:
                print('[WARN]', label, 'installed', installed, 'repo', expected, 'verify CLI flags')
    version = tomllib.loads((ROOT / 'tools/graphify/pyproject.toml').read_text(encoding='utf-8'))['project']['version']
    for folder in ('Python/Python*/site-packages', 'uv/tools/graphifyy/Lib/site-packages'):
        for info in (home / 'AppData/Roaming').glob(folder + '/graphifyy-*.dist-info'):
            installed = info.name.removeprefix('graphifyy-').removesuffix('.dist-info')
            if version != installed:
                print('[WARN] graphify package', installed, 'repo', version, 'verify CLI flags')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['check', 'dryrun', 'sync', 'rollback'])
    parser.add_argument('--home', type=Path, default=Path.home())
    parser.add_argument('--online', action='store_true')
    parser.add_argument('--install', action='store_true')
    args = parser.parse_args()
    home = args.home.resolve(strict=True)
    state = at(home, STATE)
    previous = latest(state)
    if args.mode == 'rollback':
        if not previous:
            raise ValueError('No pending backup')
        allowed = {dst for key, dests in sources(home, True) for dst in dests}
        allowed.update(dst for dst, data in manifests(allowed))
        restore(home, previous, allowed, not (previous / 'complete').exists() or (previous / 'restoring').exists())
        return 0
    if previous and (not (previous / 'complete').exists() or (previous / 'restoring').exists()):
        raise ValueError('Incomplete deployment. Run -Rollback before continuing.')
    checks(home, args.online)
    check_versions(home)
    changes, conflicts = plan(home, sources(home, args.install))
    for dst in conflicts:
        print('[PROTECTED]', dst)
    if args.mode == 'dryrun':
        print('[INFO] Counts include installed copies across agents')
        for key, count in sorted(collections.Counter(row[0] for row in changes.values()).items()):
            print('[DIFF]', count, key)
    if args.mode == 'sync':
        if conflicts:
            raise ValueError('Resolve protected files before sync. No writes made.')
        deploy(home, state, changes)
    return 2 if changes and args.mode == 'check' else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print('[FAIL]', error, file=sys.stderr)
        sys.exit(1)
