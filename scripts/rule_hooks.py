import ast
from collections import Counter
import hashlib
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
import tokenize

REPO = Path(__file__).resolve().parent.parent
SKILLS = Path.home() / '.claude/skills'
STATE = Path.home() / '.local/state/mcsock-agent/hooks'
SETTINGS = Path.home() / '.claude/settings.json'
SHELVES = ('skills', 'design', 'mcp-servers', 'tools')
CODE_SKILLS = ('karpathy-guidelines', 'ponytail')
DESIGN_SKILLS = ('ui-ux-pro-max', 'impeccable', 'hallmark', 'design', 'design-system', 'ui-styling', 'banner-design', 'slides',
                 'pptx', 'dataviz')
LARGE = 50
LARGE_LINES = 5_000
SLASH = {'js', 'mjs', 'cjs', 'jsx', 'ts', 'tsx', 'go', 'rs', 'java', 'kt', 'c', 'h', 'cpp', 'hpp', 'cs', 'swift', 'php',
         'proto', 'prisma', 'dart', 'scala'}
CONFIG = {'yml', 'yaml', 'toml'}
BARE = {'dockerfile', 'makefile'}
HASH = {'ps1', 'psm1', 'sh', 'bash', 'rb', 'r', 'ex', 'exs', 'tf', 'hcl', 'graphql', 'gql'} | CONFIG | BARE
BATCH = {'bat', 'cmd'}
CODE = SLASH | HASH | BATCH | {'py', 'ipynb', 'css', 'scss', 'html', 'vue', 'svelte', 'lua', 'sql'}

EXT = '(?:' + '|'.join(sorted(CODE - BARE, key=len, reverse=True)) + r')(?![\w.])'
BARE_NAME = r'(?:Dockerfile|Makefile)(?![\w.])'
TARGET = (rf'''("[^"\n]*\.{EXT}"|'[^'\n]*\.{EXT}'|[^\s'"|;&<>()]+\.{EXT}'''
          rf'''|(?:[^\s'"|;&<>()]*[\\/])?(?<![\w.-]){BARE_NAME})''')
SHELL_WRITES = [re.compile(pattern + TARGET, re.I) for pattern in (
    r'(?<![\d&=-])>>?\s*', r'\btee\s+(?:-a\s+)?', r'\bsed\s[^|;&\n]*?-i[^|;&\n]*?\s',
    r'\b(?:Set-Content|Add-Content|Out-File)\b[^|;\n]*?\s', r'\bNew-Item\b(?=[^|;\n]*-Value)[^|;\n]*?\s')]
SHELL_WRITES.append(re.compile(r'(?:^|[;&|(\n])\s*(?:cp|mv|copy|move|Copy-Item|Move-Item)\s[^|;&\n]*?(?<=\s)' + TARGET
                               + r'(?=\s*(?:$|[;&|\n)]))', re.I))
PATCH = re.compile(r'(?:^|[;&|(\n])\s*(?:git\s+apply|patch)\b(?![^|;&\n]*--(?:check|stat|numstat|dry-run))([^|;&\n]*)')
SCRIPT_WRITE = re.compile(r'''\.write_(?:text|bytes)\(|\bopen\([^)\n]*,\s*['"][wa]|WriteAllText\(|writeFileSync\(''')
LITERAL_WRITE = re.compile(r'''(?:\bopen\(\s*(?=['"][^'"\n]*['"]\s*,\s*['"][wa])|\bPath\((?=[^)\n]*\)\.write_)'''
                           r'''|WriteAllText\(\s*|writeFileSync\(\s*)['"]([^'"\n]+)['"]''')
PATH_NAME = re.compile(r'''\b(\w+)\s*=\s*(?:pathlib\.)?Path\(\s*['"]([^'"\n]+)['"]\s*\)''')
VARIABLE_WRITE = re.compile(r'''\bopen\(\s*(\w+)\s*,\s*['"][wa]|(?:WriteAllText|writeFileSync)\(\s*\$?(\w+)\s*,''')
VARIABLE_VALUE = re.compile(r'''\b(\w+)\s*(?:\+=|=(?!=)[ \t]*(?:Join-Path\s+(?:\([^)\n]*\)|\S+)\s+)?'''
                            r'''(?:(['"])([^'"\n]+)\2[ \t]*(?=$|[;\r\n)]))?)''', re.M)
NAMED_CODE = re.compile(TARGET, re.I)

KEEP_HASH = re.compile(r'#(?:!|\s*(?:type:|noqa|pragma|pylint:|mypy:|ruff:|fmt:|isort:|nosec|-\*-|requires\b|shellcheck|region|endregion'
                       r'|syntax=|yaml-language-server))', re.I)
KEEP_SLASH = re.compile(r'//\s*(?:@ts-|eslint|prettier|biome|go:|nolint|#|/\s*<reference)|/\*[*!]?\s*(?:eslint|@|webpack|istanbul|global)', re.I)
QUOTED = r'''"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`'''
PLAIN = r'''"[^"\n]*"|'[^'\n]*\''''
SLASHES = r'(?<![:\\(])//[^\n]*|/\*.*?\*/'
SYNTAX = {kind: re.compile(f'{quoted}|(?P<comment>{found})', re.S | re.M | re.I) for kind, quoted, found in (
    ('slash', QUOTED, SLASHES), ('css', QUOTED, r'/\*.*?\*/'), ('scss', QUOTED, SLASHES),
    ('hash', PLAIN, r'<\#.*?\#>|(?<![^\s;])\#[^\n]*'), ('sql', PLAIN, r'--[^\n]*|/\*.*?\*/'),
    ('lua', PLAIN, r'--\[\[.*?\]\]|--[^\n]*'), ('batch', r'(?!)', r'^[ \t]*(?:@?rem\b|::)[^\n]*'),
    ('html', r'(?!)', r'<!--.*?-->'))}
TEST_RUN = re.compile(r'(?:^|[;&|(\n])\s*(?:\w+=\S+\s+)*(?:(?:npx|bunx)\s+|[^|;&\n]{1,200}?\s(?:run|exec|-m)\s+(?:\S+\s+){0,6}?)?'
                      r'''["']?(?:[^\s"']*[\\/])?(?:pytest|unittest|vitest|jest|ctest|rspec|phpunit)\b'''
                      r'|\b(?:npm|pnpm|yarn|bun|go|cargo|dotnet|mix|flutter|deno|make|mvn|gradle|gradlew)\b[^|;&\n]*\btest\b'
                      r'''|\b(?:python[\d.]*|py|node)(?:\.exe)?["']?\s+(?:-\S+\s+)*\S*test\S*\.(?:py|m?js|ts)\b'''
                      r'|\bnode\s+--test\b|-File\s+\S*(?:test|check)\S*\.ps1\b', re.I)
DIFF_VIEW = re.compile(r'\bgit\b[^|;&\n]*\s(?:diff|show)\b|\bgh\s+pr\s+diff\b')
HEREDOC = re.compile(r"""<<-?\s*(['"]?)(\w+)\1([^\n]*)\n(.*?)^\s*\2[ \t]*$""", re.S | re.M)
ASSIGN = re.compile(r"""(?:^|[;&\s])(?:export\s+|\$)?(\w+)\s*=\s*("[^"\n]*"|'[^'\n]*'|[^\s;&]+)""")
MOVE = re.compile(r"""(?:^|[;&(\n])\s*(?:cd|Set-Location)\s+("[^"\n]*"|'[^'\n]*'|[^\s;&]+)""")
CALL = r'(?:^|[;&|(\n])\s*(?:\S*/)?'
SEARCH = re.compile(CALL + r'''(?:gh\s+search|gh\s+api\s+\S*(?:search|repos)|yt-dlp|opencli|mcporter|(?:npx\s+)?ctx7
    |agent-reach(?:\.exe)?\s+(?!doctor|install|-)|curl\s[^\n;|]*https?://(?!localhost|127\.))'''.replace('\n    ', ''))
GRAPH = re.compile(CALL + r'graphify(?:\.exe)?\s+(?!update|extract|install|hook|-)\w')
OUTSIDE = re.compile(r'https?://(?!localhost|127\.|\[::1\])')
LIBRARY = re.compile(r'[\\/](?:site-packages|node_modules|c?python[\w.-]*[\\/]lib|lib[\\/]python[\d.]+)[\\/]', re.I)
DESIGN_TOOL = re.compile(r'__(edit-design[\w-]*|create-design(?:-from-brand-template)?|generate-image|use_figma|html_to_figma'
                         r'|generate_(?:figma_design|diagram|image|vector_illustration)|update_(?:presentation|doc|spreadsheet))$')
TEXT_REQUEST = re.compile(r'insertText|deleteText|replaceAllText|deleteContentRange|findReplace|sortRange|trimWhitespace'
                          r'|updatePageElementAltText|deleteDuplicates|textToColumns|pasteData|randomizeRange|(?:insert|delete|append|move)(?:Dimension|Range)'
                          r'|\w*(?:NamedRange|DeveloperMetadata|ProtectedRange|FilterView|BasicFilter)')
CELL_REQUEST = ('updateCells', 'repeatCell', 'appendCells')
DOC_LIB = re.compile(r'''\b(?:from|import)\s+(?:pptx|docx|openpyxl\.(?:styles|chart)|reportlab|matplotlib|seaborn|plotly)\b'''
                     r'''|\bfrom\s+PIL\s+import\s[^\n]*\bImageDraw\b'''
                     r'''|(?:\b(?:require|import)\(|\bfrom\s+)['"](?:pptxgenjs|docx|pdfkit|jspdf|@oai/artifact-tool)['"]''')
DOC_STYLE = re.compile(r'\b(?:Inches|Pt|RGBColor|Font|PatternFill|Alignment|Border|TextRun)\(|\.(?:font|fill)\.'
                       r'|\.(?:slides|shapes|images|charts|tables)\.add\(|\.format\.(?:[\w.]+\s*=(?![=>])|autofit\w*\()'
                       r'|\.(?:add_(?:slide|shape|textbox|picture|chart|table|heading|trace)|add(?:Slide|Text|Shape|Image|Chart)'
                       r'|draw(?:String|Image)|set(?:Font|FillColor)|rectangle|ellipse|polygon|subplots|figure|bar|plot|scatter'
                       r'|pie|imshow|savefig|write_image|update_layout|heatmap|lineplot|barplot)\(')
DESIGN_LINK = re.compile(r'canva\.com/design|figma\.com/(?:design|file|board|slides)/'
                         r'|docs\.google\.com/(?:presentation|document|spreadsheets)/')
DESIGN_CALL = re.compile(r'\b([a-z]+(?:_[a-z]+)*)\(\s*\{')
DESIGN_TEXT = re.compile(r'replace_text$|note|title')
DESIGN_GUIDE = re.compile(r'/(?:impeccable|hallmark|ui-ux-pro-max)/[^"\s]*\.md')
CRAFT = 'design/impeccable/.agents/skills/impeccable/reference/craft-floor.md'
THEME = re.compile(r'(?:theme|tokens)[\w.-]*\.json$', re.I)
STYLE = re.compile(r'\b(?:fg|bg|text|hover|border|button)_color\s*=|\.(?:grid|pack|place|geometry|setStyleSheet)\('
                   r'|\b(?:className|class|style|corner_radius|font|pad[xy]|sticky|background|foreground)\s*='
                   r'|\bstyle\.(?:configure|map)\(')
GUI = re.compile(r'^\s*(?:import|from)\s+(?:customtkinter|tkinter|PyQt\d|PySide\d|kivy|wx|flet|nicegui|streamlit|dearpygui)\b', re.M)
MARKUP = re.compile(r'<[A-Za-z][\w.]*[\s/>]')
INLINE_SCRIPT = re.compile(r'(?ms)^# /// \w+$.*?^# ///$')


def mark(session, key):
    name = hashlib.sha256(f'{session}|{key}'.encode()).hexdigest()[:32]
    return STATE / name


def set_mark(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()


def finished_calls(log):
    watch, waiting = [b'"tool_use"', b'<command-name>', b'"compact_boundary"', b'"human"'], {}
    with log.open('rb') as file:
        for line in file:
            if not any(word in line for word in watch):
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if not isinstance(row, dict):
                continue
            if row.get('subtype') == 'compact_boundary':
                yield 'compacted', {}, None, False
            if isinstance(row.get('origin'), dict) and row['origin'].get('kind') == 'human':
                yield 'request', {}, None, False
            message = row.get('message')
            content = message.get('content') if isinstance(message, dict) else None
            if isinstance(content, str):
                typed = re.match(r'\s*<command-name>/?([\w:.-]+)', content)
                if typed and row.get('type') == 'user':
                    yield 'Skill', {'skill': typed[1]}, row.get('cwd'), False
            for block in content if isinstance(content, list) else []:
                kind = block.get('type') if isinstance(block, dict) else None
                if kind == 'tool_use':
                    waiting[block.get('id')] = block.get('name'), block.get('input') or {}, row.get('cwd')
                    watch.append(str(block.get('id')).encode())
                elif kind == 'tool_result' and block.get('tool_use_id') in waiting:
                    call = waiting.pop(block['tool_use_id'])
                    watch.remove(block['tool_use_id'].encode())
                    if not block.get('is_error'):
                        parts = block.get('content') if isinstance(block.get('content'), list) else []
                        yield *call, any(isinstance(part, dict) and part.get('type') == 'image' for part in parts)


def does(name, given, need):
    name, text = str(name), json.dumps(given, ensure_ascii=False).replace('\\\\', '/')
    skill = str(given.get('skill', '')).split(':')[-1] if name == 'Skill' else ''
    command = HEREDOC.sub('', given.get('command', '')) if name in ('Bash', 'PowerShell') else ''
    if need == 'research':
        return bool(re.search(r'^Web(Search|Fetch)$|__(query-docs|search_docs|get_doc)$', name) or SEARCH.search(command)
                    or name == 'Agent' and given.get('subagent_type') == 'web-fetch'
                    or name in ('Read', 'Grep') and LIBRARY.search(str(given.get('file_path') or given.get('path')))
                    or re.search('browser|chrome', name, re.I) and OUTSIDE.search(text))
    if need == 'graphify':
        return skill == need or bool(GRAPH.search(command))
    if need == 'design':
        return skill in DESIGN_SKILLS or name in ('Read', 'Bash', 'PowerShell') and bool(DESIGN_GUIDE.search(text))
    if need.startswith('design:'):
        return name in ('Read', 'Bash', 'PowerShell') and need[7:] in text
    if need.startswith('spec:'):
        return skill.startswith('speckit') or bool(re.search(re.escape(need[5:]) + r'/(spec|plan|tasks)\.md', text))
    return skill == need or name == 'Read' and f'/{need}/SKILL.md' in text


def compaction(session):
    last = mark(session, 'compacted')
    return last.stat().st_mtime_ns if last.exists() else 0


def new_request(data):
    session, prompt, log = data.get('session_id'), data.get('prompt_id'), Path(data.get('transcript_path') or '')
    checked = mark(session, f'prompt|{prompt}')
    if not prompt or data.get('agent_id') or checked.exists() or not log.is_file():
        return None
    set_mark(checked)
    requests, researched = 0, False
    for name, given, *_ in finished_calls(log):
        if name == 'request':
            requests, researched = requests + 1, False
        researched = researched or does(name, given, 'research')
    told = mark(session, f'request|{requests}')
    if researched or requests < 2 or told.exists():
        return None
    set_mark(told)
    return ('This is a new request from the user and nothing was researched for it yet. If it is a new task, research a '
            'reference for it first (web, Context7, gh search, installed library source), then retry. If it only continues '
            'the task already researched, resend the same call and it will pass.')


def missing(data, needs):
    main, agent = Path(data.get('transcript_path') or ''), data.get('agent_id')
    log = main.with_suffix('') / 'subagents' / f'agent-{agent}.jsonl' if agent else main
    if not log.is_file():
        return []
    session = data.get('session_id')
    seen = {need: mark(session, f'{agent}|{need}' + (f'|{compaction(session)}' if need in CODE_SKILLS else '')) for need in needs}
    left = [need for need in needs if not seen[need].exists()]
    for source in dict.fromkeys((log, main)):
        if not left or not source.is_file():
            break
        shared = [need for need in left if source == log or need not in CODE_SKILLS and not need.startswith('design')]
        found = set()
        for name, given, *_ in finished_calls(source):
            if name == 'compacted':
                found -= set(CODE_SKILLS)
            found |= {need for need in shared if need not in found and does(name, given, need)}
        for need in found:
            set_mark(seen[need])
            left.remove(need)
    return left


def installed(skill):
    return (SKILLS / skill / 'SKILL.md').is_file()


def graphify_cli():
    return shutil.which('graphify') or any((Path.home() / '.local/bin' / name).is_file()
                                           for name in ('graphify', 'graphify.cmd', 'graphify.exe'))


def above(path, name):
    return next((folder for folder in (path, *path.parents) if (folder / name).exists()), None)


def project_root(path):
    root = next((root for name in ('.git', 'graphify-out', '.specify', 'README.md') if (root := above(path, name))), None)
    return None if root and Path.home().is_relative_to(root) else root


def code_files(root):
    command = ['git', 'ls-files', '-z']
    if not above(root, '.git'):
        empty = STATE / 'empty.git'
        if not empty.exists():
            subprocess.run(['git', 'init', '-q', '--bare', str(empty)], capture_output=True)
        command = ['git', f'--git-dir={empty}', '--work-tree=.', 'ls-files', '-z', '-o', '--exclude-standard',
                   '-x', '.*', '-x', 'node_modules', '-x', 'venv']
    listing = subprocess.run(command, cwd=root, capture_output=True, text=True, encoding='utf-8')
    return [root / name for name in listing.stdout.split('\0')
            if language(Path(name)) in CODE - CONFIG and not upstream(root / name)]


def many_lines(files):
    total = 0
    for file in files:
        try:
            total += file.read_bytes().count(b'\n') if file.stat().st_size < 1_000_000 else 0
        except OSError:
            continue
        if total >= LARGE_LINES:
            return True
    return False


def large(path, session):
    root = project_root(path)
    if not root or not installed('graphify'):
        return None
    ask = 'run `graphify query "<question>"` before broad searches'
    if (root / 'graphify-out/graph.json').is_file():
        return f'this project has a graphify graph: {ask}'
    small = mark(session, f'small|{root}')
    if small.exists():
        return None
    files = code_files(root)
    if len(files) < LARGE and not many_lines(files):
        set_mark(small)
        return None
    return f'large project ({len(files)} code files): build the graph with `graphify update .` (no LLM), then {ask}'


def spec(path):
    root = above(path, '.specify')
    if not root:
        return None
    try:
        state = json.loads((root / '.specify/feature.json').read_text(encoding='utf-8-sig'))['feature_directory']
    except (OSError, ValueError, KeyError, TypeError):
        state = None
    chosen = os.environ.get('SPECIFY_FEATURE_DIRECTORY') or state
    if chosen:
        return root / chosen
    return max((folder for folder in (root / 'specs').glob('*/')), key=lambda folder: folder.stat().st_mtime, default=None)


def open_tasks(feature):
    tasks = feature / 'tasks.md'
    return len(re.findall(r'(?m)^\s*[-*] \[ \]', tasks.read_text(encoding='utf-8', errors='replace'))) if tasks.is_file() else 0


def spec_note(feature):
    return (f'Spec Kit is in use, feature {feature.name}, {open_tasks(feature)} open tasks: read its spec.md, plan.md '
            'or tasks.md before coding and tick finished tasks in tasks.md')


def resolve(raw, cwd):
    raw = re.sub(r'^/([a-zA-Z])(?=/|$)', r'\1:', raw.strip('\'"'))
    raw = re.sub(r'^/tmp(?=/|$)', lambda _: tempfile.gettempdir(), raw)
    return (Path(cwd or '.') / Path(raw).expanduser()).resolve()


def expand(text, known):
    return re.sub(r'\$\{?(\w+)\}?', lambda match: known.get(match[1], match[0]), text)


def shell_writes(command, cwd):
    shell, known = HEREDOC.sub(lambda match: match[3], command), {}
    for match in ASSIGN.finditer(shell):
        known[match[1]] = expand(match[2].strip('\'"'), known)
    shell = expand(shell, known)
    moves = [(match.start(), match[1]) for match in MOVE.finditer(shell)]

    def located(raw, position):
        folder = cwd
        for start, target in moves:
            if start < position:
                folder = resolve(target, folder)
        return resolve(raw, folder)

    direct = [located(match[1], match.start(1)) for pattern in SHELL_WRITES for match in pattern.finditer(shell)
              if '$' not in match[1]]
    for match in PATCH.finditer(shell):
        for word in re.findall(r'[^\s<>\'"]+', match[1]):
            patch = located(word, match.start())
            if not word.startswith('-') and patch.is_file():
                found = re.findall(r'(?m)^\+\+\+ (?:b/)?([^\t\n]+)', patch.read_text(encoding='utf-8', errors='replace'))
                direct += [located(name.strip(), match.start()) for name in found if name != '/dev/null']
    return direct, [located(raw, len(shell)) for raw in script_targets(command) if not re.search(r'[$*`]|://', raw)]


def script_targets(command):
    total = len(SCRIPT_WRITE.findall(command))
    if not total:
        return []
    literal = LITERAL_WRITE.findall(command)
    for name, path in PATH_NAME.findall(command):
        literal += [path] * len(re.findall(rf'\b{name}\.write_(?:text|bytes)\(', command))
    resolved, values = len(literal), {}
    for name, _, value in VARIABLE_VALUE.findall(command):
        values.setdefault(name.lower(), []).append(value if '$' not in value or re.search(r'\.\w+$', value) else '')
    for names in VARIABLE_WRITE.findall(command):
        found = values.get((names[0] or names[1]).lower(), [])
        if found and all(found):
            literal += found
            resolved += 1
    if resolved >= total:
        return [path for path in literal if language(Path(path)) in CODE]
    return NAMED_CODE.findall(command)


def writes(tool, given, cwd):
    if tool in ('Edit', 'Write', 'NotebookEdit'):
        return [resolve(given.get('file_path') or given.get('notebook_path', ''), cwd)], []
    if tool in ('Bash', 'PowerShell'):
        return shell_writes(given.get('command', ''), cwd)
    return [], []


def scratch(path):
    folders = (Path(tempfile.gettempdir()).resolve(), SETTINGS.parent / 'projects')
    return any(path.is_relative_to(folder) for folder in folders)


def language(path):
    name = path.name.lower()
    return name if name in BARE else path.suffix[1:].lower()


def is_code(path):
    return language(path) in CODE and not scratch(path)


def changed_lines(tool, given):
    if tool != 'Edit':
        return given.get('content') or given.get('command') or ''
    old, new = (Counter(str(given.get(key, '')).splitlines()) for key in ('old_string', 'new_string'))
    return '\n'.join([*(old - new), *(new - old)])


def design_call(tool, given):
    if tool.startswith('edit-design'):
        return any(not DESIGN_TEXT.search(name) for name in DESIGN_CALL.findall(given.get('code') or ''))
    if not tool.startswith('update_'):
        return True
    return any(not TEXT_REQUEST.fullmatch(kind) and (kind not in CELL_REQUEST or 'userEnteredFormat' in json.dumps(body)
                                                     or body.get('fields') == '*')
               for request in given.get('requests') or [] for kind, body in request.items())


def visual(tool, given, cwd):
    design = DESIGN_TOOL.search(str(tool))
    if design:
        return 'other' if design_call(design[1], given) else None
    command = given.get('command', '') if tool in ('Bash', 'PowerShell') else ''
    if DOC_LIB.search(command) and DOC_STYLE.search(command):
        return 'other'
    direct, named = writes(tool, given, cwd)
    for path in direct + [path for path in named if path.is_file()]:
        ext = path.suffix[1:].lower()
        if path.name.startswith('test_') or ext not in CODE and ext != 'svg' and not THEME.search(path.name):
            continue
        before = path.read_text(encoding='utf-8', errors='replace') if path.is_file() else ''
        content = given.get('content', '') if tool == 'Write' else ''
        if DOC_LIB.search(f'{before}\n{changed_lines(tool, given)}') and DOC_STYLE.search(changed_lines(tool, given)):
            return 'other'
        if scratch(path):
            continue
        if ext == 'svg':
            return 'other'
        if ext == 'py' and not GUI.search(before) and not GUI.search(content):
            continue
        if ext in ('css', 'scss', 'html', 'json') or STYLE.search(changed_lines(tool, given)):
            return 'ui'
        if ext in ('jsx', 'tsx', 'vue', 'svelte') and MARKUP.search(changed_lines(tool, given)):
            return 'ui'
    return None


def design_doc(path):
    root = project_root(path) or path
    found = [root / 'DESIGN.md', *sorted(root.glob('design-system/**/MASTER.md'))]
    return next((file.relative_to(root).as_posix() for file in found if file.is_file()), None)


def design_needs(path, other):
    needs = {'design': f'read {(REPO / CRAFT).as_posix()}' if other else 'load the ui-ux-pro-max skill'}
    doc = design_doc(path)
    if doc:
        needs[f'design:{doc}'] = f'read {doc}, the design rules of this project, and keep to them'
    return needs


def unseen_design(data):
    session, log = data.get('session_id'), Path(data.get('transcript_path') or '')
    if not mark(session, 'design edited').exists() or not log.is_file():
        return []
    edits, seen = 0, True
    for name, given, cwd, image in finished_calls(log):
        if visual(name, given, cwd):
            edits, seen = edits + 1, False
        seen = seen or image
    told = mark(session, f'unseen|{edits}')
    if seen or told.exists():
        return []
    set_mark(told)
    return ['The design changed, but you have not looked at the result since. Render it and view an image of each changed '
            'page or state (screenshot, thumbnail, export), fix what is wrong, or tell the user it was not checked by eye.']


def unchecked_code(data):
    session, log = data.get('session_id'), Path(data.get('transcript_path') or '')
    if not mark(session, 'code edited').exists() or not log.is_file():
        return []
    edits, tested, viewed = 0, True, True
    for name, given, cwd, _ in finished_calls(log):
        if any(is_code(path) for path in sum(writes(name, given, cwd), [])):
            edits, tested, viewed = edits + 1, False, False
        command = HEREDOC.sub('', given.get('command', '')) if name in ('Bash', 'PowerShell') else ''
        tested = tested or bool(TEST_RUN.search(command))
        viewed = viewed or bool(DIFF_VIEW.search(command))
    told = mark(session, f'unchecked|{edits}')
    if tested and viewed or told.exists():
        return []
    set_mark(told)
    left = [text for done, text in ((tested, 'no tests passed: run the targeted tests'),
                                    (viewed, 'no diff was viewed: review it with `git diff`')) if not done]
    return [f'Code changed, and after the last edit {" and ".join(left)}. Do it now, or tell the user why it does not apply.']


def upstream(path):
    if not path.is_relative_to(REPO):
        return False
    parts = path.relative_to(REPO).parts
    return len(parts) > 2 and parts[0] in SHELVES


def comments(text, ext):
    if ext == 'py':
        text = INLINE_SCRIPT.sub('', text)
        try:
            found = [token.string for token in tokenize.generate_tokens(io.StringIO(text).readline)
                     if token.type == tokenize.COMMENT]
            nodes = [node for node in ast.walk(ast.parse(text))
                     if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))]
        except (SyntaxError, tokenize.TokenError):
            return Counter()
        found += [f'"""{doc}"""' for doc in map(ast.get_docstring, nodes) if doc]
        return Counter(line for line in found if not KEEP_HASH.match(line))
    kinds = {'hash': HASH, 'slash': SLASH, 'batch': BATCH, 'html': {'html', 'vue', 'svelte'}}
    kind = next((kind for kind, members in kinds.items() if ext in members), ext if ext in SYNTAX else None)
    if not kind:
        return Counter()
    found = [match['comment'].strip() for match in SYNTAX[kind].finditer(text) if match['comment']]
    if ext in ('vue', 'svelte'):
        found += [line.strip() for line in text.splitlines() if line.strip().startswith(('//', '/*'))]
    keep = KEEP_HASH if kind == 'hash' else KEEP_SLASH
    return Counter(comment for comment in found if not keep.match(comment))


def heredoc_comments(command):
    found = []
    for match in HEREDOC.finditer(command):
        head = command[command.rfind('\n', 0, match.start()) + 1:match.start()] + match[3]
        for raw in [hit[1] for pattern in SHELL_WRITES for hit in pattern.finditer(head)]:
            found += comments(match[4], language(Path(raw.strip('\'"'))))
    return found


def new_comments(tool, given, path):
    if tool == 'NotebookEdit':
        return list(comments(given.get('new_source', ''), 'py')) if given.get('cell_type') != 'markdown' else []
    before = path.read_text(encoding='utf-8', errors='replace') if path.is_file() else ''
    if tool == 'Write':
        after = given.get('content', '')
    else:
        old = given.get('old_string', '').replace('\r\n', '\n')
        after = before.replace(old, given.get('new_string', ''), -1 if given.get('replace_all') else 1)
    ext = language(path)
    return list(comments(after, ext) - comments(before, ext))


def refusal(data):
    tool, given = data.get('tool_name'), data.get('tool_input') or {}
    paths, named = writes(tool, given, data.get('cwd'))
    for path in paths:
        if upstream(path):
            return (f'{path.relative_to(REPO).as_posix()} is inside a vendored upstream folder, which must stay '
                    'unedited. Change this repo\'s own files, or use scripts/sync-upstream.ps1 to update upstream.')
    if tool == 'Write' and paths[0].name == 'CONTEXT.md' and not paths[0].exists():
        if installed('icm-architect') and missing(data, ['icm-architect']):
            return 'A new CONTEXT.md is ICM structure work. Load the icm-architect skill first, then retry.'
    code = [path for path in paths + named if is_code(path)]
    look = visual(tool, given, data.get('cwd'))
    if not code and not look:
        return None
    session, feature, needs = data.get('session_id'), spec(code[0]) if code else None, {}
    if code:
        needs = {skill: f'load the {skill} skill' for skill in CODE_SKILLS if installed(skill)}
        needs['research'] = ('research a reference for this task on GitHub, Stack Overflow, YouTube or official docs '
                             '(WebSearch, Context7, gh search, agent-reach); if the task must stay offline, read the installed library source instead')
        graph = large(code[0], session) if graphify_cli() else None
        if graph:
            needs['graphify'] = graph
    if feature:
        needs[f'spec:{feature.name}'] = spec_note(feature)
    if look:
        folder, other = Path(data.get('cwd') or '.').resolve(), look == 'other'
        needs |= design_needs(folder if other else (paths + named)[0], other)
    left = missing(data, list(needs))
    if left:
        told = mark(session, f'told|{data.get("agent_id")}|{left}|{compaction(session)}')
        if told.exists():
            return f'Refused, same steps still missing: {", ".join(left)}. Do them before sending any more edits.'
        set_mark(told)
        return ("The user's standing rules require these steps before this edit, so they are part of this task. Still missing:\n" + '\n'.join(f'- {needs[need]}' for need in left)
                + '\nThen pick the Task Router row and retry this call. No code comments: put known shortcuts in the reply.')
    again = new_request(data) if code else None
    if again:
        return again
    if feature:
        set_mark(mark(session, f'edited|{feature}'))
    if look:
        set_mark(mark(session, 'design edited'))
    if code:
        set_mark(mark(session, 'code edited'))
        if tool in ('Bash', 'PowerShell'):
            found = heredoc_comments(given.get('command', ''))
        else:
            found = new_comments(tool, given, code[0])
        seen = mark(data.get('session_id'), json.dumps(given, sort_keys=True))
        if found and not seen.exists():
            set_mark(seen)
            shown = '; '.join(line[:80] for line in found[:3])
            return (f'Rule: no comments or docstrings in code. This call adds {len(found)}: {shown}. Remove them. '
                    'If the user asked for them in this task, the runtime needs them, or they are not comments, '
                    'resend the same call unchanged and it will pass.')
    return None


def pre(data):
    reason = refusal(data)
    if reason:
        return {'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
                                       'permissionDecisionReason': reason}}


def design_link(folder):
    return any(DESIGN_LINK.search(file.read_text(encoding='utf-8', errors='replace'))
               for name in ('PROGRESS.md', 'README.md', 'CLAUDE.md') if (file := folder / name).is_file())


def start(data):
    if STATE.is_dir():
        for old in STATE.iterdir():
            if old.is_file() and time.time() - old.stat().st_mtime > 30 * 86400:
                old.unlink(missing_ok=True)
    cwd, notes = Path(data.get('cwd') or '.').resolve(), []
    skills = ' and '.join(skill for skill in CODE_SKILLS if installed(skill))
    notes.append(f'Before the first code edit in a session: {f"load {skills}, and " if skills else ""}research a reference '
                 '(web, GitHub, Stack Overflow, YouTube or official docs; for an offline task, read the installed library source). '
                 'Finish these and any step below before you write an edit: an early edit is refused and must be sent again.')
    if data.get('source') == 'compact':
        set_mark(mark(data.get('session_id'), 'compacted'))
        if skills:
            notes.append(f'The conversation was compacted: load {skills} again before the next code edit, even if they were loaded before.')
    if data.get('source') in ('compact', 'resume', 'fork') and (cwd / 'PROGRESS.md').is_file():
        notes.append('PROGRESS.md holds the last checkpoint. Read its end if the next step is unclear.')
    graph, feature = large(cwd, data.get('session_id')), spec(cwd)
    if graph:
        notes.append(graph if graphify_cli() else 'This is a large project, but the graphify command is not installed here. '
                     'Tell the user once, search without it, and do not install it unasked.')
    notes += [spec_note(feature)] if feature else []
    if design_doc(cwd):
        notes.append('Before the first code edit that changes how the UI looks: ' + '; '.join(design_needs(cwd, False).values()))
    if design_link(cwd):
        notes.append('Canva, Figma, slide or document work here is not code, so the steps above do not apply to it. Before '
                     'the first such edit that changes the look: ' + '; '.join(design_needs(cwd, True).values()) + '. Text-only edits need nothing.')
    return {'hookSpecificOutput': {'hookEventName': 'SessionStart', 'additionalContext': '\n'.join(notes)}}


def stale_tasks(data):
    feature = spec(Path(data.get('cwd') or '.').resolve())
    edited = mark(data.get('session_id'), f'edited|{feature}')
    if not feature or not edited.exists() or not open_tasks(feature):
        return []
    changed = edited.stat().st_mtime_ns
    told = mark(data.get('session_id'), f'told|{feature}|{changed}')
    if told.exists() or (feature / 'tasks.md').stat().st_mtime_ns > changed:
        return []
    set_mark(told)
    return [f'Code changed, but {feature.name}/tasks.md was not updated. Tick the tasks that are done, or say why none is.']


def stop(data):
    if data.get('stop_hook_active'):
        return None
    problems = stale_tasks(data) + unchecked_code(data) + unseen_design(data) + repo_problems(data)
    if problems:
        return {'decision': 'block', 'reason': '\n'.join(problems)}


def repo_problems(data):
    if not Path(data.get('cwd') or '.').resolve().is_relative_to(REPO):
        return []
    listing = subprocess.run(['git', '-c', 'core.quotepath=off', 'status', '--porcelain', '-z', '--no-renames'],
                             cwd=REPO, capture_output=True, text=True, encoding='utf-8').stdout
    changed = [REPO / entry[3:] for entry in listing.split('\0') if entry]
    foreign = [path for path in changed if upstream(path)]
    docs = [path for path in changed if not upstream(path) and path.suffix in ('.md', '.json')]
    if not foreign and not docs:
        return []
    stamp = [(str(path), path.stat().st_mtime_ns if path.exists() else 0) for path in foreign + docs]
    seen = mark(data.get('session_id'), json.dumps(stamp))
    if seen.exists():
        return []
    set_mark(seen)
    problems = []
    if foreign:
        names = ', '.join(path.relative_to(REPO).as_posix() for path in foreign[:5])
        problems.append(f'{len(foreign)} changed files in vendored upstream folders: {names}. If you changed them '
                        'by mistake, undo only your own change. If the user or an upstream sync did, leave them.')
    if docs:
        check = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                                str(REPO / 'scripts/check-icm.ps1')], capture_output=True, text=True, errors='replace')
        if check.returncode:
            lines = [line for line in (check.stdout + check.stderr).splitlines() if line and '[PASS]' not in line]
            problems.append('scripts/check-icm.ps1 failed:\n' + '\n'.join(lines[-8:])[:1200])
    return problems


def configure(add):
    settings = json.loads(SETTINGS.read_text(encoding='utf-8-sig')) if SETTINGS.exists() else {}
    hooks = settings.get('hooks', {})
    for event in list(hooks):
        hooks[event] = [group for group in hooks[event] if 'rule_hooks.py' not in json.dumps(group)]
        if not hooks[event]:
            del hooks[event]
    if add:
        script, python = Path(__file__).resolve().as_posix(), Path(sys.executable).as_posix()
        watched = f'^(Edit|Write|NotebookEdit|Bash|PowerShell|mcp__.*{DESIGN_TOOL.pattern.rstrip("$")})$'
        for event, mode, matcher, seconds in (('PreToolUse', 'pre', watched, 20),
                                              ('SessionStart', 'start', 'startup|clear|compact|resume|fork', 20),
                                              ('Stop', 'stop', None, 60)):
            command = f'[ ! -f "{script}" ] || "{python}" "{script}" {mode}'
            group = {'hooks': [{'type': 'command', 'shell': 'bash', 'command': command, 'timeout': seconds}]}
            hooks.setdefault(event, []).append({'matcher': matcher, **group} if matcher else group)
    settings.pop('hooks', None)
    if hooks:
        settings['hooks'] = hooks
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    if SETTINGS.exists():
        backup = SETTINGS.with_name(f'settings.json.{time.time_ns()}.bak')
        backup.write_bytes(SETTINGS.read_bytes())
        print(f'backup: {backup}')
    SETTINGS.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'{"installed in" if add else "removed from"} {SETTINGS}')


def report():
    good, total, designs, guided = Counter(), 0, 0, 0
    needs = (*CODE_SKILLS, 'research', 'design')
    for log in sorted((SETTINGS.parent / 'projects').glob('*/*.jsonl')):
        done, first, edits, designed = set(), None, 0, False
        for name, given, cwd, _ in finished_calls(log):
            done |= {need for need in needs if need not in done and does(name, given, need)}
            if any(is_code(path) for path in sum(writes(name, given, cwd), [])):
                edits += 1
                first = set(done) if first is None else first
            if not designed and visual(name, given, cwd):
                designed = True
                designs += 1
                guided += 'design' in done
        if edits:
            total += 1
            good.update(first)
            print(f'{log.parent.name[-30:]}/{log.stem[:8]}: {edits} code edits, before the first: {", ".join(sorted(first)) or "nothing"}')
    for need in needs[:-1]:
        print(f'{need} before the first code edit: {good[need]}/{total} sessions')
    print(f'design guide before the first design edit: {guided}/{designs} sessions')


def main(mode):
    if mode in ('install', 'uninstall'):
        return configure(mode == 'install')
    if mode == 'report':
        return report()
    out = {'pre': pre, 'start': start, 'stop': stop}[mode](json.loads(sys.stdin.buffer.read()))
    if out:
        print(json.dumps(out))


if __name__ == '__main__':
    main(sys.argv[1])
