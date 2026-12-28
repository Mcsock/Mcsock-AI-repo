import concurrent.futures
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
HOME = Path.home()
LOCAL = HOME / '.local/bin'
NPM = Path(os.environ.get('APPDATA', HOME / 'AppData/Roaming')) / 'npm'
BASIC = {
    'adb.cmd': ('version', 'Android Debug Bridge'),
    'apktool.cmd': ('--version', r'\d+\.\d+'),
    'objdump.cmd': ('--version', 'GNU objdump'),
    'rizin.cmd': ('-v', 'rizin '),
    'rea.cmd': ('--version', r'\d+\.\d+'),
    'um.exe': ('--version', 'universal-modder'),
    'cli-hub.exe': ('--version', 'cli-hub'),
    'uv.exe': ('--version', 'uv '),
    'uvw.exe': ('--version', 'uv '),
    'uvx.exe': ('--version', 'uvx '),
    'chrome-devtools.cmd': ('--version', r'\d+\.\d+'),
    'chrome-devtools-mcp.cmd': ('--version', r'\d+\.\d+'),
    'ctx7.cmd': ('--version', r'\d+\.\d+'),
    'designmd.cmd': ('--version', r'\d+\.\d+')
}
EXERCISES = ('graphify.cmd', 'specify.exe', 'skillspector.exe', 'agent-reach.exe',
             'auto-ontology-mcp.exe', 'agent-desktop.cmd', 'design.md.cmd', 'uipro.cmd')
NPM_NAMES = {'agent-desktop.cmd', 'chrome-devtools-mcp.cmd', 'chrome-devtools.cmd',
             'ctx7.cmd', 'design.md.cmd', 'designmd.cmd', 'uipro.cmd'}
NPM_PACKAGES = {
    'chrome-devtools-mcp.cmd': 'chrome-devtools-mcp',
    'ctx7.cmd': 'ctx7',
    'designmd.cmd': '@google/design.md',
    'uipro.cmd': 'ui-ux-pro-max-cli',
    'agent-desktop.cmd': 'agent-desktop',
    'rea.cmd': 'rea-agents'
}
MANIFESTS = {
    'cli-hub.exe': 'tools/cli-anything/cli-hub/setup.py',
    'agent-reach.exe': 'tools/agent-reach/pyproject.toml',
    'chrome-devtools-mcp.cmd': 'mcp-servers/chrome-devtools/package.json',
    'ctx7.cmd': 'mcp-servers/context7/packages/cli/package.json',
    'designmd.cmd': 'tools/design-md/packages/cli/package.json',
    'uipro.cmd': 'skills/ui-ux-pro-max/skill.json',
    'agent-desktop.cmd': 'tools/agent-desktop/Cargo.toml',
    'rea.cmd': 'mcp-servers/rea/package.json',
    'graphify.cmd': 'tools/graphify/pyproject.toml',
    'specify.exe': 'skills/spec-kit/pyproject.toml',
    'skillspector.exe': 'tools/skillspector/pyproject.toml',
    'auto-ontology-mcp.exe': 'tools/auto-ontology/mcp/pyproject.toml',
    'um.exe': 'skills/universal-modder/pyproject.toml'
}


def expected(name):
    path = ROOT / MANIFESTS[name]
    text = path.read_text(encoding='utf-8-sig')
    if path.name == 'setup.py':
        match = re.search(r'version="([^"]+)"', text)
        require(match, 'no version in setup.py')
        return match.group(1)
    if path.suffix == '.json':
        return json.loads(text)['version']
    config = tomllib.loads(text)
    if path.name == 'Cargo.toml':
        return config['workspace']['package']['version']
    return config['project']['version']


def execute(cmd, cwd, extra=None, accepted=(0,)):
    env = dict(os.environ, NO_COLOR='1', PYTHONUTF8='1', PYTHONIOENCODING='utf-8',
               CI='1', DO_NOT_TRACK='1', NO_UPDATE_NOTIFIER='1', GIT_TERMINAL_PROMPT='0')
    result = subprocess.run(cmd, cwd=cwd, env={**env, **(extra or {})}, timeout=50,
                            stdin=subprocess.DEVNULL, capture_output=True,
                            encoding='utf-8', errors='replace')
    if result.returncode not in accepted:
        raise ValueError(f'exit {result.returncode}')
    return re.sub(r'\x1b\[[0-9;]*m', '', result.stdout).strip()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def desktop_state(home, response):
    cfg = tomllib.loads((home / '.codex/config.toml').read_text(encoding='utf-8-sig'))
    folder = cfg['mcp_servers']['agent-desktop'].get('env', {}).get('AGENT_DESKTOP_HOME')
    require(folder and Path(folder).is_absolute(), 'missing explicit Codex AGENT_DESKTOP_HOME')
    if response is not None:
        data = response['data']
        require(response['ok'] and data['state_root_privacy']['ok'], 'state directory privacy failed')
        require(Path(data['state_root']) == Path(folder), 'state directory mismatch')
        require(data['permissions']['accessibility']['state'] == 'granted', 'UI Automation unavailable')
    return folder


def exercise(name, exe, tmp):
    def call(*args):
        return execute([exe, *args], tmp)

    if name in BASIC:
        arg, pattern = BASIC[name]
        result = call(arg)
        require(re.search(pattern, result, re.I), 'unexpected command output')
        return result
    if name == 'agent-reach.exe':
        result = json.loads(call('channels'))
        require(result['ok'] and result['channels'], 'empty channel catalog')
        return json.loads(call('doctor'))['result']['version']
    if name == 'graphify.cmd':
        (tmp / 'sample.py').write_text('def tool_probe(value):\n    return value + 1\n', encoding='utf-8')
        call('update', '.', '--no-cluster')
        require('sample.py' in call('def', 'tool_probe'), 'symbol lookup failed')
    elif name == 'specify.exe':
        require('ready to use' in call('check').lower(), 'toolchain check failed')
        return call('version')
    elif name == 'skillspector.exe':
        (tmp / 'SKILL.md').write_text('---\nname: probe\ndescription: Add two numbers.\n---\nReturn their sum.\n',
                                     encoding='utf-8')
        report = json.loads(call('scan', '.', '--format', 'json', '--no-llm'))
        require('risk_assessment' in report, 'missing local scan result')
    elif name == 'design.md.cmd':
        shutil.copyfile(ROOT / 'tools/design-md/examples/paws-and-paths/DESIGN.md', tmp / 'DESIGN.md')
        require(json.loads(call('lint', 'DESIGN.md'))['summary']['errors'] == 0, 'lint errors')
        require(':root' in call('export', 'DESIGN.md', '--format', 'css-vars'), 'CSS export failed')
        return ''
    elif name == 'agent-desktop.cmd':
        folder = desktop_state(HOME, None)
        response = execute([exe, 'status'], tmp, {'AGENT_DESKTOP_HOME': folder})
        desktop_state(HOME, json.loads(response))
    elif name == 'auto-ontology-mcp.exe':
        tools = Path(execute([LOCAL / 'uv.exe', 'tool', 'dir'], tmp))
        interpreter = tools / 'auto-ontology-mcp/Scripts/python.exe'
        program = (
            'import asyncio\n'
            'from auto_ontology_mcp import get_version\n'
            'from auto_ontology_mcp.config import load_settings\n'
            'from auto_ontology_mcp.server import build_server\n'
            'server, _ = build_server(load_settings())\n'
            'print(get_version(), len(asyncio.run(server.list_tools())))'
        )
        result = execute([interpreter, '-I', '-c', program], tmp,
                         {'PYTHON_DOTENV_DISABLED': '1', 'AUTO_ONTOLOGY_API_URL': 'http://127.0.0.1:1'})
        require(int(result.split()[-1]) > 0, 'empty MCP catalog')
        return result
    elif name == 'uipro.cmd':
        call('init', '--offline', '--ai', 'codex')
        require(any(tmp.glob('.*/skills/*/SKILL.md')), 'missing bundled skills')
    else:
        raise ValueError('no probe defined')
    return call('--version')


def npm_latest(package):
    url = 'https://registry.npmjs.org/' + urllib.parse.quote(package, safe='@') + '/latest'
    with urllib.request.urlopen(url, timeout=8) as response:
        data = json.loads(response.read(512 * 1024))
    require(isinstance(data, dict) and data.get('name') == package, 'unexpected npm package')
    version = data.get('version')
    require(isinstance(version, str) and re.fullmatch(r'\d+\.\d+\.\d+(?:-[\w.-]+)?(?:\+[\w.-]+)?', version),
            'invalid npm version')
    return version


def version_result(name, version, online):
    target = expected(name)
    detail = f'installed {version}, repo {target} ({MANIFESTS[name]})'
    if online and name in NPM_PACKAGES:
        package = NPM_PACKAGES[name]
        try:
            target = npm_latest(package)
        except (OSError, HTTPException, ValueError) as error:
            return 'WARN', name, f'{detail}, npm {package}@latest unavailable ({type(error).__name__})'
        detail += f', npm {package}@latest {target}'
    return ('PASS' if version == target else 'WARN'), name, detail


def probe(name, online=False):
    exe = (NPM if name in NPM_NAMES else LOCAL) / name
    if not exe.is_file():
        exe = exe.with_suffix('.exe')
    if not exe.is_file():
        return 'FAIL', name, 'not installed'
    try:
        with tempfile.TemporaryDirectory(prefix='mcsock-probe-') as directory:
            output = exercise(name, exe, Path(directory))
        if name in MANIFESTS:
            match = re.search(r'\b(?:v)?(\d+\.\d+\.\d+(?:\.dev\d+)?(?:-[\w.-]+)?(?:\+[\w.-]+)?)\b', output)
            require(match, 'no version returned')
            return version_result(name, match.group(1), online)
        return 'PASS', name, ''
    except subprocess.TimeoutExpired:
        return 'FAIL', name, 'timeout'
    except (OSError, KeyError, TypeError, ValueError, IndexError) as error:
        detail = str(error) if type(error) is ValueError else type(error).__name__
        return 'FAIL', name, detail


def reach_json(*args):
    with tempfile.TemporaryDirectory(prefix='mcsock-channel-') as cwd:
        return json.loads(execute([LOCAL / 'agent-reach.exe', *args], cwd, accepted=(0, 1)))


def channel_probe(channel):
    try:
        data = reach_json('check', channel)
        rows = data['results']
        require(rows and all(r['channel'] == channel for r in rows), 'invalid channel result')
        passed = {r['action'] for r in rows if r['passed']}
        failures = {}
        degraded = set()
        for row in rows:
            if row['passed']:
                continue
            action = row['action']
            if action in passed:
                degraded.add(action)
            else:
                failures.setdefault(action, set()).add((row.get('error') or {}).get('code') or 'FAILED')
        notes = [f'{action} passed via another backend' for action in sorted(degraded)]
        if channel == 'bilibili' and 'NOT_FOUND' in failures.get('read', set()):
            search = reach_json('bilibili', 'search', 'Python', '--limit', '3')
            for item in search.get('items', [])[:3]:
                match = re.search(r'BV[A-Za-z0-9]{10}', item.get('url') or '')
                if match and reach_json('bilibili', 'read', match.group())['ok']:
                    del failures['read']
                    notes.append('read passed on a current result, original fixture unavailable')
                    if 'subtitle' in failures:
                        sub = reach_json('bilibili', 'subtitle', match.group())
                        if sub['ok']:
                            del failures['subtitle']
                        else:
                            failures['subtitle'] = {(sub.get('error') or {}).get('code') or 'FAILED'}
                    break
        detail = [f"{action}={','.join(sorted(codes))}" for action, codes in failures.items()]
        status = 'WARN' if notes or failures else 'PASS'
        if any(codes - {'NEED_LOGIN'} for codes in failures.values()):
            status = 'FAIL'
        return status, 'agent-reach/' + channel, ', '.join(notes + detail)
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError, AttributeError) as error:
        return 'FAIL', 'agent-reach/' + channel, type(error).__name__


def main():
    if sys.platform != 'win32':
        raise SystemExit('The installed-tool probes require Windows.')
    online = '--online' in sys.argv[1:]
    registry = online or '--registry' in sys.argv[1:]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(lambda name: probe(name, registry), [*BASIC, *EXERCISES]))
    if online:
        for channel in ('github', 'web', 'youtube', 'bilibili', 'v2ex'):
            results.append(channel_probe(channel))
    for status, name, detail in results:
        print(f'[{status}] {name} {detail}'.rstrip())
    failures = sum(status == 'FAIL' for status, _, _ in results)
    warnings = sum(status == 'WARN' for status, _, _ in results)
    print(f'{len(results)} probes, {failures} failures, {warnings} warnings')
    return int(bool(failures))


if __name__ == '__main__':
    sys.exit(main())
