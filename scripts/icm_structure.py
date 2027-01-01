from collections import Counter
from pathlib import Path
from urllib.parse import unquote
import re
import subprocess
import sys

LIMIT = 8000
SHELVES = ('skills', 'design', 'mcp-servers', 'tools')
SYNC = 'scripts/sync-upstream.ps1'
FENCE = re.compile(r'(?ms)^ {0,3}(`{3,}|~{3,}).*?(?:^ {0,3}\1[`~]*[ \t]*$|\Z)')
CODE = re.compile(r'(?s)(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)')


def folders(path):
    return sorted(item.name for item in path.iterdir() if item.is_dir() and not item.name.startswith('.')) if path.is_dir() else []


def anchors(text):
    seen, found = Counter(), set(re.findall(r'<\w+[^>]*?\s(?:id|name)=["\']([^"\']+)', text))
    for title in re.findall(r'(?m)^ {0,3}#{1,6}[ \t]+(.*?)[ \t#]*$', FENCE.sub('', text)):
        slug = re.sub(r'[^\w\- ]', '', re.sub(r'!?\[([^]]*)\]\([^)]*\)', r'\1', title).lower()).replace(' ', '-')
        found.add(f'{slug}-{seen[slug]}' if seen[slug] else slug)
        seen[slug] += 1
    return found


def problems(root, docs):
    def read(name):
        path = root / name
        return path.read_text(encoding='utf-8-sig', errors='replace') if path.is_file() else ''

    def tokens(*names):
        return round(sum(len((root / name).read_bytes().replace(b'\r\n', b'\n')) for name in names if (root / name).is_file()) / 4)

    def rows(name):
        return '\n'.join(line for line in read(name).splitlines() if line.startswith('|'))

    top = folders(root)
    ignored = subprocess.run(['git', '-C', str(root), 'check-ignore', '-z', '--stdin'], input='\0'.join(top).encode(), capture_output=True).stdout.decode().split('\0')
    contracts = [f'{name}/CONTEXT.md' for name in top if name not in ignored]
    for name in ('CONTEXT.md', *contracts):
        text = read(name)
        if not text:
            yield f'{name}: missing'
            continue
        if not text.startswith('---'):
            yield f'{name}: no frontmatter'
        for part in ('## Inputs', '## Check'):
            if not re.search(rf'(?m)^{part}\b', text):
                yield f'{name}: no {part}'
        if f']({name})' not in read('AGENTS.md') + ('' if name == 'mcp-servers/CONTEXT.md' else read('CONTEXT.md')) and '/' in name:
            yield f'AGENTS.md: no link to {name}'

    guides = [path.name for path in sorted((root / '_shared').glob('*.md')) if path.name != 'CONTEXT.md']
    for guide in guides:
        if f']({guide})' not in rows('_shared/CONTEXT.md'):
            yield f'_shared/{guide}: no row in _shared/CONTEXT.md'
    for feature in folders(root / 'specs'):
        if f']({feature}/' not in rows('specs/CONTEXT.md'):
            yield f'specs/{feature}: no row in specs/CONTEXT.md'
    for name in ('.specify/memory/constitution.md', *(f'_shared/{guide}' for guide in guides)):
        if tokens(name) > LIMIT:
            yield f'{name}: {tokens(name)} tokens, the limit is {LIMIT}'

    synced = {f'{shelf}/{name}' for shelf, name in re.findall(r'Cat = "([^"]+)";\s*Name = "([^"]+)"', read(SYNC))}
    vendored = {f'{shelf}/{name}' for shelf in SHELVES for name in folders(root / shelf)}
    for name in sorted(vendored - synced):
        yield f'{name}: not in {SYNC}'
    for name in sorted(synced - vendored):
        yield f'{name}: in {SYNC} but not on the disk'

    counts = [(name, number, len(vendored), '') for name in ('AGENTS.md', 'README.md') for number in re.findall(r'(\d+)\W{0,4}(?:vendored|upstream)\b', read(name))]
    for shelf in SHELVES:
        there = len(folders(root / shelf))
        counts += [('README.md', number, there, f' in {shelf}') for number in re.findall(rf'\]\(\./{shelf}/CONTEXT\.md\) \((\d+)\)', read('README.md'))]
        counts += [(f'{shelf}/CONTEXT.md', number, there, f' in {shelf}') for number in re.findall(r'(\d+) vendored\b', read(f'{shelf}/CONTEXT.md'))]
    for name, number, there, where in counts:
        if int(number) != there:
            yield f'{name}: {number} vendored repos, but there are {there}{where}'

    for name in ('CLAUDE.md', 'GEMINI.md'):
        if read(name).strip() not in ('@AGENTS.md', '@./AGENTS.md'):
            yield f'{name}: must contain only @AGENTS.md'

    known = {}
    for doc in docs:
        for target, anchor in re.findall(r'\]\(<?([^()\s<>#]*)#([^()\s<>]+)>?(?:\s+"[^"]*")?\)', CODE.sub('', FENCE.sub('', read(doc)))):
            path = (root / doc).parent / unquote(target) if target else root / doc
            if '://' in target or path.suffix.lower() != '.md' or not path.is_file():
                continue
            path = path.resolve()
            if path not in known:
                known[path] = anchors(read(path))
            if unquote(anchor) not in known[path]:
                yield f'{(root / doc).resolve().relative_to(root).as_posix()}: no heading for {target}#{anchor}'

    for shelf in SHELVES:
        contract = f'{shelf}/CONTEXT.md'
        excused = set(re.findall(r'(?m)^- `([^`]+)`: \S', read(contract).partition('\n## Broken on purpose')[2].partition('\n## ')[0]))
        for name, entry in re.findall(r'(?m)^\|\s*`([^`]+)`\s*\|\s*\[[^]]*\]\(([^)\s]+)\)', read(contract)):
            size = tokens('AGENTS.md', contract, f'{shelf}/{entry}')
            if size > LIMIT and name not in excused:
                yield f'{contract}: the route to {name} has {size} tokens. Record it under "Broken on purpose"'
            excused -= {name} if size > LIMIT else set()
        for name in sorted(excused):
            yield f'{contract}: the exception for {name} is not necessary'


if __name__ == '__main__':
    found = list(problems(Path(sys.argv[1]).resolve(), sys.argv[2:]))
    text = '\n'.join(found) or '[PASS] Structure: contracts, rows, sizes, sync list, routes, anchors and numbers'
    sys.stdout.buffer.write(f'{text}\n'.encode())
    sys.exit(bool(found))
