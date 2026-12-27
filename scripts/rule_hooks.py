from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time

REPO = Path(__file__).resolve().parent.parent
SKILLS = Path.home() / '.claude/skills'
STATE = Path.home() / '.local/state/mcsock-agent/hooks'
LOG = STATE.with_name('log')
FACTS, CLOCK = {}, {}
SETTINGS = Path.home() / '.claude/settings.json'
SHELVES = ('skills', 'design', 'mcp-servers', 'tools')
HOOK_FILES = {'scripts/rule_hooks.py', 'scripts/codex_hooks.py', 'scripts/agy_hooks.py', 'scripts/hook_doctor.py', '.specify/memory/constitution.md'}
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
DOCS = {'md', 'json', 'txt'}

EXT = '(?:' + '|'.join(sorted((CODE | DOCS) - BARE, key=len, reverse=True)) + r')(?![\w.])'
BARE_NAME = r'(?:Dockerfile|Makefile)(?![\w.])'
WORD = r'''(?<![^\s'"|;&<>()])'''
TARGET = (rf'''("[^"\n]*\.{EXT}"|'[^'\n]*\.{EXT}'|{WORD}[^\s'"|;&<>()]+\.{EXT}'''
          rf"""|"(?:[^"\n]*[\\/])?{BARE_NAME}"|'(?:[^'\n]*[\\/])?{BARE_NAME}'"""
          rf'''|(?:{WORD}[^\s'"|;&<>()]*[\\/])?(?<![\w.-]){BARE_NAME})''')
BEFORE_PATH = (r'''(?:\s-(?:Value|InputObject)[\s:]+(?:"[^"]*"|'[^']*'|\([^)\n]*\)|[^\s'"|;(-][^\s'"|;]*(?![^\s|;]))'''
               r'''|(?!\s-(?:Value|InputObject)\b|\s(?:"[^"\n]*\.\w+"|'[^'\n]*\.\w+'|[^\s'"|;$()]+\.\w+)(?=\s|$))[^|;\n])*?\s''')
SHELL_WRITES = [re.compile(pattern + TARGET, re.I) for pattern in (
    r'(?:(?<![\d&=-])|(?<![^\s;|&()])[1&])>>?\s*', r'\btee\s+(?:-a\s+)?', r'\bsed\s(?:[^|;&\n]*?\s)?(?:-\w*i|--in-place)[^|;&\n]*?\s',
    r'\b(?:Set-Content|Add-Content|Out-File)\b' + BEFORE_PATH, r'\bNew-Item\b(?=[^|;\n]*-Value)' + BEFORE_PATH)]
SHELL_WRITES.append(re.compile(r'(?:^|[;&|(\n])[ \t]*(?:cp|mv|copy|move|Copy-Item|Move-Item)\s[^|;&\n]*?(?<=\s)' + TARGET
                               + r'(?=(?:\s+(?:-(?:Force|Recurse|PassThru|Verbose|ErrorAction\s+\w+)(?![^\s;|&)])|[\d&]?>>?\s*&?[^\s;&|]+))*'
                               + r'\s*(?:$|[;&|\n)]))', re.I))
RUNNER = re.compile(r'(?:(?<![\w.$-])(?:python[\d.]*|py|node|pwsh|powershell|uv|deno|bun|tsx|ruby|perl|php|bash|sh|zsh|ssh|wsl)(?:\.exe)?'
                    r'|\$\{?\w*(?:py|python|node)\w*\}?)["\x27]?(?=\s|$)', re.I)
WRITTEN_FILE = re.compile(r"""(?:>|\btee\s+(?:-a\s+)?)\s*["']?([^\s"'|;&<>]+)""")
HERE_STRING = re.compile(r"""@(["'])[ \t]*\r?\n.*?\n\1@""", re.S)
QUOTE = r""""(?:\\.|[^"\\])*"|'[^']*'"""
ONLY_TEXT = re.compile(r'''(?:^|(?<=[;&|(\n]))[ \t]*(?:[^\s"']*[\\/])?(?:git|gh|[ef]?grep|rg|findstr|Select-String|sls|echo|printf|Write-(?:Host|Output))'''
                       rf'''(?:\.exe)?\s(?:{QUOTE}|[^"';&|\n)])*''', re.I)
PATCH = re.compile(r'(?:^|[;&|(\n])[ \t]*(?:git\s+apply|patch)\b(?![^|;&\n]*--(?:check|stat|numstat|dry-run))([^|;&\n]*)')
SCRIPT_WRITE = re.compile(r'''\.write_(?:text|bytes)\(|\bopen\([^)\n]*,\s*['"][wa]|WriteAllText\(|writeFileSync\(''')
LITERAL_WRITE = re.compile(r'''(?:\bopen\(\s*r?(?=['"][^'"\n]*['"]\s*,\s*['"][wa])|\bPath\(\s*r?(?=[^)\n]*\)\.write_)'''
                           r'''|WriteAllText\(\s*|writeFileSync\(\s*)['"]([^'"\n]+)['"]''')
PATH_NAME = re.compile(r'''\b(\w+)\s*=\s*(?:pathlib\.)?Path\(\s*r?['"]([^'"\n]+)['"]\s*\)''')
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
TEST_RUN = re.compile(r'(?:^|[;&|(\n])[ \t]*(?:\w+=\S+\s+)*(?:(?:npx|bunx)\s+|[^|;&\n]{1,200}?\s(?:run|exec|-m)\s+(?:\S+\s+){0,6}?)?'
                      r'''["']?(?:[^\s"']*[\\/])?(?:pytest|unittest|vitest|jest|ctest|rspec|phpunit)\b'''
                      r'|\b(?:npm|pnpm|yarn|bun|go|cargo|dotnet|mix|flutter|deno|make|mvn|gradle|gradlew)\b[^|;&\n]*\btest\b'
                      r'''|\b(?:python[\d.]*|py|node)(?:\.exe)?["']?\s+(?:-[XW]\s+[^\s-]\S*\s+|-\S+\s+)*(?:\S*test\S*\.(?:py|m?js|ts)|\S*hook_doctor\.py(?!\.|[^|;&\n]*\s["\x27]?--quick))\b'''
                      r'|\bnode\s+--test\b|-File\s+\S*(?:test|check)\S*\.ps1\b', re.I)
PARALLEL = re.compile(r'[^\s;&|(>={][ \t]*&(?=[\s)]|$)')
LOOP = re.compile(r'\bfor\s+(\w+)\s+in\s([^\n;]{0,400})[;\n]\s*do\b(.*?)\bdone\b', re.S)
LABEL = re.compile(r'(?m)^\S{1,200}?:[ \t]*(?=(?:Ran \d+ tests?|OK|FAILED|[1-9]\d* (?:passed|failed))\b)')
TEST_LIST = re.compile(r'(?<![\w./\\-])pip\d?\s+\w|\s--(?:collect-only|co|version|help|list(?:Tests)?)(?![\w-])|\s-h(?![\w-])')
NOT_A_RUN = re.compile(r'[ \t]*(?:git|printf|pip\d?|write-output|write-host)\b', re.I)
DIFF_VIEW = re.compile(r'\bgit\b[^|;&\n]*\s(?:diff\b(?![^|;&\n]*\s--quiet)|show\b(?!(?:(?!\s--\s)[^|;&\n])*\s["\x27]?[^\s:"\x27-][^\s:"\x27]+:))|\bgh\s+pr\s+diff\b')
TEST_FAILED = re.compile(r'(?im)\b[1-9]\d* (?:failed|failures?|errors?)\b|(?<!expected )\b(?:failures|errors)=[1-9]|^[ \t]*(?:--- )?FAIL(?:ED)?\b'
                         r'|\bresult: FAILED\b|^npm (?:ERR!|error)|^Ran 0 tests\b|\bcollected 0 items\b|^No tests? (?:found|files)'
                         r'|^(?:[^a-z\s]\s*)?fail [1-9]|\bno tests ran\b')
NOT_STARTED = re.compile(r'(?m)^Traceback |command not found|is not recognized')
TEST_PASSED = re.compile(r'(?im)\b[1-9]\d* (?:tests? )?(?:passed|passing|pass|ok)\b|^[ \t]*OK\b|^ok\s|\btest result: ok\b|^[ \t]*PASS\b|\bpass [1-9]'
                         r'|^[ \t]*Ran [1-9]\d* tests? in [\d.]+s[ \t]+OK\b|\bBUILD SUCCESS|\bPassed!|\bbad 0\b')
DIFF_FILE = re.compile(r'(?m)^diff --(?:git "?[a-z]/.* "?[a-z]/|cc |combined )(.+?)"?\r?$')
CUT_OUTPUT = re.compile(r'(?im)^(?![-+ @])[^\n]*(?:output (?:too large|omitted)|truncated output)|\u2026 ?\d+ (?:tokens|chars|lines) truncated')
PIPE = re.compile(r'(?<!\|)\|(?!\|)(?!\s*(?:cat|tee|less|more)\b)\s*(?:head\s+-(?:n\s*)?(\d+))?')
SAVED = re.compile(r'Full output saved to: (\S[^\n]*?\.txt)')
BACKGROUND = re.compile(r'background (?:with ID: |\(ID: )(\w+)\)?.*?Output is being written to: (.+?\.output)', re.S)
READ = re.compile(r'(?i)(?:^|[;&|(\n])[ \t]*(?:Get-Content|cat|type|gc|more|head|tail|sed|bat|rg|Select-String)\s+([^\n;|]+)')
FEW_LINES = re.compile(r'(?i)\b(?:head|tail)\s+-(?:n\s*)?[1-4]?\d\b|-(?:TotalCount|Tail|First|Last)\s+[1-4]?\d\b')
HARMLESS = re.compile(r"""(?i)[ \t\r]*(?:$|(?:cd|ls|dir|pwd|cat|head|tail|rg|grep|wc|which|where|type|echo|sort|uniq(?=(?:\s+-\w+)*\s*$)|cut|jq|stat|date|true|sleep|test
    |Get-(?:Content|ChildItem|Item|Location|Command|Date)|Select-(?:String|Object)|Test-Path|Set-Location|Format-\w+|Measure-Object|sed\s+-n
    |gh\s+(?:search|repo\s+view|(?:pr|run|issue)\s+(?:view|list|diff|checks|status))|graphify\s+query
    |git\s+(?:-C\s+\S+\s+|--no-pager\s+)*(?:status|log|diff|show|blame|branch|rev-parse|ls-files|grep|remote|describe))(?:\s|$))""".replace('\n    ', ''))
NO_FILE = re.compile(r'\d?>\s*(?:/dev/null|&\d|\$null)')
SETUP = re.compile(r"""(?:^|[;&|(\n])[ \t]*(?:\w+=\S+\s+)*(?:[^\s"']*[\\/])?(?:specify\s+init|(?:npm|pnpm|yarn|bun)\s+(?:create|init)
    |(?:npx|bunx|pnpm\s+dlx)\s+(?:-\S+\s+)*create-|cargo\s+(?:new|init)|dotnet\s+new|django-admin\s+start|python[\d.]*\s+manage\.py\s+startapp
    |(?:rails|ng|mix|laravel|poetry)\s+new|flutter\s+create|uv\s+init|cookiecutter|copier\s+copy|composer\s+create-project)\b""".replace('\n    ', ''), re.I)
HEREDOC = re.compile(r"""<<(-)?[ \t]*(['"]?)\\?(\w+)\2([^\n]*)\n(.*?)^(?(1)\t*)\3\r?$""", re.S | re.M)
ASSIGN = re.compile(r"""(?:^|[;&\s])(?:export\s+|\$)?(\w+)\s*=\s*("[^"\n]*"|'[^'\n]*'|[^\s;&]+)""")
MOVE = re.compile(r"""(?:^|[;&(\n])[ \t]*(?:cd|Set-Location)\s+("[^"\n]*"|'[^'\n]*'|[^\s;&]+)""")
CALL = r'''(?:^|[;&|(\n])[ \t]*(?:\$\w+[ \t]*=[ \t]*)?(?:["'][^"'\n]*[\\/]|\S*[\\/])?'''
SEARCH = re.compile(CALL + r'''(?:gh(?:\.exe)?\s+(?:search|api\s+\S*(?:search|repos))|yt-dlp|opencli|mcporter|(?:npx\s+)?ctx7
    |agent-reach(?:\.exe)?\s+(?!doctor|install|-)|(?:curl(?:\.exe)?|(?i:Invoke-WebRequest|Invoke-RestMethod|iwr|irm))\s[^\n;|]*https?://(?!localhost|127\.))'''.replace('\n    ', ''))
SOURCE = re.compile(CALL + r'(?:python[\d.]*|py)(?:\.exe)?["\x27]?\s+(?:-[XW]\s+[^\s-]\S*\s+|-\w+\s+)*-c\s[^\n]{0,400}?\binspect\.getsource(?:lines)?\(')
VALUE = r"""(?:"[^"]*"?|'[^']*'?|[^\s"';&|]+)"""
SAME_COMMAND = r"""(?:"[^"]*"|'[^']*'|[^\n;|&"'])*?"""
SECRETS = [(re.compile('(?i)' + pattern), found) for pattern, found in (
    (r'(://)[^\s/@"\']+@', r'\1***@'),
    (r'(https?://[^\s?"\']*\?)[^\s"\']+', r'\1***'),
    (r'((?:authorization|cookie)\s*:\s*|(?<![\w-])[\w-]*(?:token|api-?key|secret)\s*:\s+)[^"\'\n]+', r'\1***'),
    (r"""((?<![\w$:./-])[\w$:./-]*(?:token|secret|passw(?:or)?d|pass|pwd|(?:api|access|account|private)[_-]?key|auth|cookie|credentials?)(?![a-z])[\w-]*["']?\s*[:=]\s*)""" + VALUE, r'\1***'),
    (r'(\s--?[\w-]*(?:token|secret|password|passwd|pwd|api-?key|credential)(?!\w|-stdin)\s+)' + VALUE, r'\1***'),
    (r'(\bcurl\b' + SAME_COMMAND + r'\s(?:-u\s*|--user[\s=]+))' + VALUE, r'\1***'),
    (r'(\b(?:(?:docker|podman)\s+login|mysql\w*|sshpass)\b' + SAME_COMMAND + r'\s-p\s*)' + VALUE, r'\1***'),
    (r'(\bredis-cli\b' + SAME_COMMAND + r'\s-a\s*)' + VALUE, r'\1***'),
    (r'(\b(?:echo|printf)\s+)[^\n;|]+(?=\|[^\n;]*--password-stdin)', r'\1*** '),
    (r'(\baws\s+configure\s+set\s+\S+\s+|\bConvertTo-SecureString\s+(?:-String\s+)?)' + VALUE, r'\1***'),
    (r'(\bgh\s+secret\s+set\b)[^\n;|]*', r'\1 ***'),
    (r'\b(?:sk-|gh[opsu]_|github_pat_|xox[a-z]-|AKIA|AIza|eyJ)[\w.-]{8,}', '***'))]
GRAPH = re.compile(CALL + r'graphify(?:\.(?:exe|cmd))?["\x27]?\s+query\s+\S')
OUTSIDE = re.compile(r'https?://(?!localhost|127\.|\[::1\])')
BARE_ADDRESS = re.compile(r'(?!localhost|127\.)[\w-]+(?:\.[\w-]+)+(?:[/:?#]|$)')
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
STRING = re.compile(r"""\'\'\'.*?\'\'\'|\"\"\".*?\"\"\"|'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*\"""", re.S)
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
GUI = re.compile(r'^[ \t]*(?:import|from)\s+(?:customtkinter|tkinter|PyQt\d|PySide\d|kivy|wx|flet|nicegui|streamlit|dearpygui)\b', re.M)
MARKUP = re.compile(r'(?<![\w$])<[A-Za-z][\w.]*[\s/>]|<[A-Za-z][\w.]*\s*/>')
BOOT = ('import os, sys; path, mode = sys.argv[1:]; found = os.path.isfile(path); sys.path.insert(0, os.path.dirname(path)); '
        'found and __import__("rule_hooks").main(mode)')
INLINE_SCRIPT = re.compile(r'(?ms)^# /// \w+$.*?^# ///$')


def mark(session, key):
    name = hashlib.sha256(f'{session}|{key}'.encode()).hexdigest()[:32]
    return STATE / name


def set_mark(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()


def hide(text):
    kept, ends = [], []
    for line in text[:8000].split('\n'):
        if ends:
            tabs, end = ends[0]
            if (line.lstrip('\t') if tabs else line).rstrip('\r') == end or end in ("'@", '"@') and line.startswith(end):
                ends.pop(0)
            continue
        kept.append(line)
        ends = re.findall(r"""(?<!<)<<(-?)[ \t]*['"\\]?(\w+)""", line) or [('', quote + '@') for quote in re.findall(r"""@(['"])\s*$""", line)]
    text = '\n'.join(kept)[:2000]
    for pattern, found in SECRETS:
        text = pattern.sub(found, text)
    return text.strip()


def time_left(most):
    return max(1, min(most, CLOCK['end'] - time.monotonic())) if 'end' in CLOCK else most


def action(data):
    given = data.get('tool_input') or {}
    if patched := re.findall(r'(?m)^\*\*\* (?:Add|Update|Delete) File: (.+)$', str(given.get('command', ''))):
        return ', '.join(patched)[:300]
    found = next((given[key] for key in ('command', 'file_path', 'notebook_path', 'path', 'url', 'skill') if given.get(key)), None)
    return hide(str(found))[:300] if found else ', '.join(sorted(given))[:300] or data.get('source', '')


def append(path, row):
    line = (json.dumps(row, ensure_ascii=False, default=str) + '\n').encode('utf-8', 'replace')
    with path.open('ab', buffering=0) as file:
        if os.name != 'nt':
            return file.write(line)
        import msvcrt
        for _ in range(20):
            try:
                file.seek(1 << 40)
                msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError:
                time.sleep(0.002)
                continue
            file.write(line)
            file.seek(1 << 40)
            return msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)
    with path.with_suffix(f'.{os.getpid()}.jsonl').open('ab') as file:
        file.write(line)


def logged(agent, event, data, work, version=None):
    begin, clock, session = time.time_ns(), time.perf_counter(), str(data.get('session_id'))
    CLOCK['end'] = time.monotonic() + (50 if event == 'Stop' else 15)
    path = LOG / f'{time.strftime("%Y-%m-%d")}-{agent}-{re.sub("[^a-zA-Z0-9]", "", session)[:8]}.jsonl'
    head = {'id': f'{begin}-{os.getpid()}', 't': begin // 10**6}

    def write(row):
        try:
            LOG.mkdir(parents=True, exist_ok=True)
            append(path, {**head, **row})
        except Exception:
            return

    try:
        about = {'agent': agent, 'event': event, 'session': session, 'cwd': data.get('cwd'), 'action': action(data),
                 'turn': data.get('prompt_id') or data.get('turn_id'), 'child': data.get('agent_id'), 'tool': data.get('tool_name'),
                 'call': data.get('tool_use_id'), 'again': data.get('stop_hook_active'), 'mode': data.get('permission_mode'),
                 'input': digest(json.dumps(data.get('tool_input'), sort_keys=True)), 'hook': version or digest(Path(__file__).read_text(encoding='utf-8')),
                 'transcript': data.get('transcript_path')}
    except Exception as error:
        about = {'agent': agent, 'event': event, 'session': session, 'log_error': repr(error)[:200]}
    write({key: value for key, value in about.items() if value not in (None, '', False)})
    FACTS.clear()
    out = None
    try:
        out = work()
        return out
    except BaseException as error:
        last = error.__traceback__
        while last.tb_next:
            last = last.tb_next
        FACTS['error'] = f'{type(error).__name__} at {Path(last.tb_frame.f_code.co_filename).name}:{last.tb_lineno}: {hide(str(error))[:200]}'
        raise
    finally:
        said = out if isinstance(out, dict) else {}
        inner = said.get('hookSpecificOutput') or {}
        reason = said.get('reason') or inner.get('permissionDecisionReason')
        decision = ('error' if 'error' in FACTS else 'reminded' if said.get('decision') == 'block' else
                    'refused' if inner.get('permissionDecision') == 'deny' else 'context' if inner else 'passed')
        for pattern in (r'(?s)((?:check-icm.ps1|hook_doctor.py) failed:).*', r'(?s)((?:This call adds \d+|new comments or docstrings):).*?(?=\. Remove them)'):
            reason = re.sub(pattern, r'\1 not logged', reason or '')
        write({'end': 1, 'ms': round((time.perf_counter() - clock) * 1000), 'decision': decision, **FACTS, **({'reason': hide(reason)[:800]} if reason else {})})


def answer(agent, handle, event=None, version=None):
    try:
        data = json.loads(sys.stdin.buffer.read())
        if not isinstance(data, dict):
            raise TypeError('the input is not an object')
        return handle(data)
    except Exception as failure:
        found = failure

        def fail():
            raise found

        if 'error' not in FACTS:
            try:
                logged(agent, event, {}, fail, version)
            except Exception:
                pass
        said = f'The {agent} rule hook failed and checked nothing: {FACTS.get("error")}'
        print(said, file=sys.stderr)
        return {} if agent == 'agy' else {'systemMessage': said}


def clean_state():
    for old in (*STATE.glob('*'), *LOG.glob('*')):
        try:
            if old.is_file() and time.time() - old.stat().st_mtime > (60 if old.parent == LOG else 30) * 86400:
                old.unlink()
        except OSError:
            continue


def moment(line):
    found = re.search(rb'"timestamp":\s*"([\d-]+T[\d:.]+)Z"', line)
    if not found:
        return 0
    from datetime import datetime, timezone
    return int(datetime.fromisoformat(found[1].decode()).replace(tzinfo=timezone.utc).timestamp() * 1000) * 1_000_000


def tail_of(path):
    try:
        with open(path, 'rb') as file:
            file.seek(max(0, os.path.getsize(path) - 400_000))
            return file.read().decode('utf-8', 'replace')
    except OSError:
        return ''


def harmless(command):
    plain = NO_FILE.sub('', command)
    return not re.search(r'[>`]|\$\(|<\(|\s--output\b|\bsed\b.*\s-\w*i|\bsort\b.*\s-\w*o', plain) and all(HARMLESS.match(part) for part in re.split(r'[;&|\n]+', plain))


def test_result(command, text, ok=True):
    command = expand(HEREDOC.sub('', command), variables(command))
    if not ran_tests(command):
        return None
    plain = LABEL.sub('', text)
    shown, together = bool(TEST_PASSED.search(plain)), plain != text or bool(PARALLEL.search(command))
    text = plain
    if TEST_FAILED.search(text) or not shown and NOT_STARTED.search(text):
        return False
    if not ok:
        return None if shown else False
    if together:
        passed, wanted = sum(bool(TEST_PASSED.search(line)) for line in text.splitlines()), suites(command)
        return True if wanted and passed >= max(wanted, len(re.findall(r'(?m)^Ran \d+ tests?', text))) else None
    return True if shown or not re.search(r'(?<!\|)\|(?!\|)|>', NO_FILE.sub('', command)) else None


def diff_files(command, text):
    command = HEREDOC.sub('', command)
    views = [re.split(r'[;\n]|&&', command[view.end():])[0] for view in DIFF_VIEW.finditer(command)]
    if not views or CUT_OUTPUT.search(text) or any(not cut[1] or len(text.splitlines()) >= int(cut[1]) for view in views for cut in PIPE.finditer(view)):
        return []
    return [unquote(name) for name in DIFF_FILE.findall(text)]


def unquote(name):
    if '\\' not in name:
        return name
    try:
        return name.encode('latin-1').decode('unicode_escape').encode('latin-1').decode('utf-8')
    except UnicodeError:
        return name


def ran_tests(command):
    return sum(bool(TEST_RUN.search(part)) and not (TEST_LIST.search(part) or NOT_A_RUN.match(part) or HARMLESS.match(part))
               for part in re.split(r'[;&|\n]', command))


def suites(command):
    total = ran_tests(LOOP.sub('\n', command))
    for _, words, body in LOOP.findall(command):
        if found := ran_tests(body):
            if re.search(r'[$`*?{]', words) or re.search(r'\bfor\s', body):
                return 0
            total += found * len(words.split())
    return total


def sets_up(tool, given, cwd):
    command = given.get('command', '') if tool in ('Bash', 'PowerShell') else ''
    if not SETUP.search(without_text(HEREDOC.sub(lambda match: match[4], command))):
        return False
    return not any(is_code(path) for path in sum(writes(tool, given, cwd), []))


def finished_calls(log, failed=False):
    when, running, watch, waiting = 0, {}, [b'"tool_use"', b'<command-name>', b'"compact_boundary"', b'"human"'], {}
    with log.open('rb') as file:
        for line in file:
            if not any(word in line for word in watch):
                continue
            for task in [task for task in running if b'<task-id>' + task in line and b'exit code' in line]:
                call, output, begun = running.pop(task)
                watch.remove(task)
                ok = b'exit code 0' in line
                if ok or failed:
                    yield *call, False, ('' if ok else 'Exit code\n') + tail_of(output), begun, ok
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if not isinstance(row, dict):
                continue
            when = moment(line) or when
            if row.get('subtype') == 'compact_boundary':
                yield 'compacted', {}, None, False, '', when, True
            if isinstance(row.get('origin'), dict) and row['origin'].get('kind') == 'human':
                yield 'request', {}, None, False, '', when, True
            message = row.get('message')
            content = message.get('content') if isinstance(message, dict) else None
            if isinstance(content, str):
                typed = re.match(r'\s*<command-name>/?([\w:.-]+)', content)
                if typed and row.get('type') == 'user':
                    yield 'Skill', {'skill': typed[1]}, row.get('cwd'), False, '', when, True
            for block in content if isinstance(content, list) else []:
                kind = block.get('type') if isinstance(block, dict) else None
                if kind == 'tool_use':
                    waiting[block.get('id')] = block.get('name'), block.get('input') or {}, row.get('cwd')
                    watch.append(str(block.get('id')).encode())
                elif kind == 'tool_result' and block.get('tool_use_id') in waiting:
                    call = waiting.pop(block['tool_use_id'])
                    watch.remove(block['tool_use_id'].encode())
                    parts, ok = block.get('content'), not block.get('is_error')
                    parts = [part for part in parts if isinstance(part, dict)] if isinstance(parts, list) else [{'text': str(parts or '')}]
                    text = '\n'.join(str(part.get('text', '')) for part in parts)
                    if ok and call[0] in ('Bash', 'PowerShell') and (task := BACKGROUND.search(text[:2000])):
                        running[task[1].encode()] = call, task[2], when
                        watch.append(task[1].encode())
                    elif ok or failed:
                        yield *call, any(part.get('type') == 'image' for part in parts), text, when, ok


def outside(given):
    return bool(OUTSIDE.search(json.dumps(given)) or BARE_ADDRESS.match(str(given.get('url'))))


def reads(name, given):
    if name == 'Read':
        return str(given.get('file_path', ''))
    return '\n'.join(hit[1] for hit in READ.finditer(given.get('command', ''))) if name in ('Bash', 'PowerShell') else ''


def plain_path(text):
    return re.sub(r'(?<![\w.:~])/([a-z])/', r'\1:/', text.replace('\\', '/').lower()).replace('/./', '/')


def names_file(text, root, file):
    text = plain_path(text)
    root, file = re.escape(root.lower().rstrip('/')), re.escape(file.lower())
    return bool(re.search(rf'(?:{root}/{file}|(?<![\w/:~$}}.-])(?:\.{{1,2}}/)*{file})(?![\w.-])', text))


def does(name, given, need):
    name, text = str(name), json.dumps(given, ensure_ascii=False).replace('\\\\', '/')
    skill = str(given.get('skill', '')).split(':')[-1] if name == 'Skill' else ''
    command = HEREDOC.sub('', given.get('command', '')) if name in ('Bash', 'PowerShell') else ''
    if need == 'research':
        return bool(re.search(r'^Web(Search|Fetch)$|__(query-docs|search_docs|get_doc)$', name) or SEARCH.search(command) or SOURCE.search(command)
                    or name == 'Agent' and given.get('subagent_type') == 'web-fetch'
                    or name in ('Read', 'Grep') and LIBRARY.search(str(given.get('file_path') or given.get('path')))
                    or re.search('browser|chrome', name, re.I) and outside(given))
    if need == 'graphify':
        return bool(GRAPH.search(command))
    if need == 'design':
        return skill in DESIGN_SKILLS or name in ('Read', 'Bash', 'PowerShell') and bool(DESIGN_GUIDE.search(text))
    if '|' in need:
        _, root, file = need.split('|')
        return names_file(reads(name, given), root, file)
    return skill == need or name == 'Read' and f'/{need}/SKILL.md' in text and (given.get('limit') or 999) >= 50


def forgotten(need):
    return need in CODE_SKILLS or need.startswith('spec|')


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
        FACTS['blind'] = 'no transcript'
        return []
    session = data.get('session_id')
    seen = {need: mark(session, f'{agent}|{need}' + (f'|{compaction(session)}' if forgotten(need) else '')) for need in needs}
    left, compacted = [need for need in needs if not seen[need].exists()], compaction(session)
    for source in dict.fromkeys((log, main)):
        shared = [need for need in left if source == log or need not in CODE_SKILLS and not need.startswith('design')]
        if not shared or not source.is_file():
            break
        found = set()
        for name, given, _, _, _, when, _ in finished_calls(source):
            if name == 'compacted':
                found = {need for need in found if not forgotten(need)}
            stale = 0 < when < compacted
            found |= {need for need in shared if need not in found and not (stale and forgotten(need)) and does(name, given, need)}
        for need in found:
            set_mark(seen[need])
            left.remove(need)
    return left


def installed(skill):
    return (SKILLS / skill / 'SKILL.md').is_file()


def graphify_cli():
    import shutil
    return shutil.which('graphify') or any((Path.home() / '.local/bin' / name).is_file()
                                           for name in ('graphify', 'graphify.cmd', 'graphify.exe'))


def above(path, name):
    return next((folder for folder in (path, *path.parents) if (folder / name).exists()), None)


def project_root(path):
    root = next((root for name in ('.git', 'graphify-out', '.specify', 'README.md') if (root := above(path, name))), None)
    return None if root and Path.home().is_relative_to(root) else root


def code_files(root):
    import subprocess
    command = ['git', 'ls-files', '-z']
    if not above(root, '.git'):
        empty = STATE / 'empty.git'
        command = ['git', f'--git-dir={empty}', '--work-tree=.', 'ls-files', '-z', '-o', '--exclude-standard',
                   '-x', '.*', '-x', 'node_modules', '-x', 'venv']
    try:
        if command[1] != 'ls-files' and not empty.exists():
            subprocess.run(['git', 'init', '-q', '--bare', str(empty)], capture_output=True, timeout=time_left(8))
        listing = subprocess.run(command, cwd=root, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=time_left(8))
    except (OSError, subprocess.TimeoutExpired):
        return None
    if listing.returncode:
        return None
    names, watched = listing.stdout.split('\0'), CODE - CONFIG
    if root == REPO:
        names = [name for name in names if name.count('/') < 2 or name.split('/', 1)[0] not in SHELVES]
    return [root / name for name in names if language(Path(name)) in watched]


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
    small, big = mark(session, f'small|{root}'), mark(session, f'large|{root}')
    if small.exists():
        return None
    if not big.exists():
        files = code_files(root)
        if files is None:
            return None
        if len(files) < LARGE and not many_lines(files):
            set_mark(small)
            return None
        set_mark(big)
    return f'large project: build the graph with `graphify update .` (no LLM), then {ask}'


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
    return (f'Spec Kit is in use, feature {feature.name}, {open_tasks(feature)} open tasks: read its spec.md and tasks.md, '
            'if present, before coding and again after compaction, and tick finished tasks in tasks.md')


def resolve(raw, cwd):
    raw = re.sub(r'^/([a-zA-Z])(?=/|$)', r'\1:', raw.strip('\'"'))
    if re.match(r'/tmp(?:/|$)', raw):
        import tempfile
        raw = tempfile.gettempdir() + raw[4:]
    return (Path(cwd or '.') / Path(raw).expanduser()).resolve()


def expand(text, known):
    return re.sub(r'\$\{?(env:)?(\w+)\}?', lambda match: known.get(match[2].upper() if match[1] else match[2], match[0]), text, flags=re.I)


def blank(match):
    return '\n' + ' ' * (len(match[0]) - 1)


def without_text(shell):
    def quiet(match):
        if re.match(rf'\|[^|;&\n]*?{RUNNER.pattern}', shell[match.end():], re.I):
            return match[0]
        return re.sub(QUOTE, lambda text: text[0] if match[0][:text.start()].rstrip().endswith('>') or text[0][0] == '"' and '$(' in text[0]
                      else ' ' * len(text[0]), match[0])

    return ONLY_TEXT.sub(quiet, shell)


def executed(command):
    shell = HEREDOC.sub(lambda match: match[4], command)

    def body(match):
        line = command[command.rfind('\n', 0, match.start()) + 1:match.start()] + match[4]
        if RUNNER.search(line) or any(re.search(rf'{RUNNER.pattern}[^\n;|&]*{re.escape(re.split(r"[\\/]", name)[-1])}', shell, re.I)
                                      for name in WRITTEN_FILE.findall(line)):
            return match[0]
        rest = match.start(4) - match.start(), match.end() - match.end(4)
        return ' ' * rest[0] + match[4] + '\n' + ' ' * (rest[1] - 1)

    text = without_text(HEREDOC.sub(body, command))
    return text if RUNNER.search(text) else HERE_STRING.sub(blank, text)


def variables(command):
    known = {name: os.environ[name] for name in ('TEMP', 'TMP', 'TMPDIR', 'HOME', 'USERPROFILE') if name in os.environ}
    for match in ASSIGN.finditer(HEREDOC.sub(lambda match: match[4], command)):
        known[match[1]] = expand(match[2].strip('\'"'), known)
    return known


def located(raw, text, position, folder, known):
    for move in MOVE.finditer(text, 0, position):
        folder = resolve(expand(move[1], known), folder)
    return resolve(expand(raw, known), folder)


def shell_writes(command, cwd):
    known = variables(command)
    shell = expand(without_text(HEREDOC.sub(lambda match: match[4], command)), known)
    direct = [located(match[1], shell, match.start(1), cwd, known) for pattern in SHELL_WRITES for match in pattern.finditer(shell)
              if '$' not in match[1]]
    for match in PATCH.finditer(shell):
        for word in re.findall(r'[^\s<>\'"]+', match[1]):
            patch = located(word, shell, match.start(), cwd, known)
            if not word.startswith('-') and patch.is_file():
                found = re.findall(r'(?m)^\+\+\+ (?:b/)?([^\t\n]+)', patch.read_text(encoding='utf-8', errors='replace'))
                direct += [located(name.strip(), shell, match.start(), cwd, known) for name in found if name != '/dev/null']
    text = executed(command)
    last = max((match.start() for match in SCRIPT_WRITE.finditer(text)), default=0)
    scripted, named = ([located(raw, text, last, cwd, known) for raw in found if not re.search(r'[$*`]|://', expand(raw, known))]
                       for found in script_targets(text))
    return direct + scripted, named


def script_text(command):
    shell = HEREDOC.sub(lambda match: match[4], command)
    known, parts = variables(command) | {name: words for name, words, _ in LOOP.findall(shell)}, []
    for match in HEREDOC.finditer(command):
        if SCRIPT_WRITE.search(match[5]):
            line = command[command.rfind('\n', 0, match.start()) + 1:match.start()] + match[4]
            names = [re.split(r'[\\/]', name)[-1] for name in WRITTEN_FILE.findall(line)]
            parts += [match[5], expand(line, known), *(expand(call, known) for call in shell.split('\n') if any(name in call for name in names))]
    inside = [] if HERE_STRING.search(shell) else [match.span() for match in re.finditer(QUOTE, shell)]
    for match in SCRIPT_WRITE.finditer(shell):
        span = next((span for span in inside if span[0] < match.start() < span[1]), None)
        if not span:
            return '\n'.join([*parts, shell])
        end = shell.find('\n', span[1])
        parts.append(expand(shell[shell.rfind('\n', 0, span[0]) + 1:end if end >= 0 else None], known))
    return '\n'.join(parts)


def script_targets(command):
    total = len(SCRIPT_WRITE.findall(command))
    if not total:
        return [], []
    sure, guessed, values, paths = LITERAL_WRITE.findall(command), [], {}, {}
    resolved = len(sure)
    for name, path in PATH_NAME.findall(command):
        paths.setdefault(name, set()).add(path)
    for name, found in paths.items():
        resolved += len(re.findall(rf'\b{name}\.write_(?:text|bytes)\(', command))
        if re.search(rf'\b{name}\.write_(?:text|bytes)\(', command):
            (guessed if len(found) > 1 else sure).extend(found)
    for name, _, value in VARIABLE_VALUE.findall(command):
        values.setdefault(name.lower(), []).append(value if '$' not in value or re.search(r'\.\w+$', value) else '')
    for names in VARIABLE_WRITE.findall(command):
        found = values.get((names[0] or names[1]).lower(), [])
        if found and all(found):
            (guessed if len(found) > 1 else sure).extend(found)
            resolved += 1
    if resolved < total:
        guessed = NAMED_CODE.findall(script_text(command))
    return tuple([path for path in found if language(Path(path.strip('\'"'))) in kinds] for found, kinds in ((sure, CODE | DOCS), (guessed, CODE)))


def writes(tool, given, cwd):
    if tool in ('Edit', 'Write', 'NotebookEdit'):
        return [resolve(given.get('file_path') or given.get('notebook_path', ''), cwd)], []
    if tool in ('Bash', 'PowerShell'):
        return shell_writes(given.get('command', ''), cwd)
    return [], []


def scratch(path):
    import tempfile
    folders = (Path(tempfile.gettempdir()).resolve(), SETTINGS.parent / 'projects')
    return any(path.is_relative_to(folder) for folder in folders)


def language(path):
    name = path.name.lower()
    return name if name in BARE else path.suffix[1:].lower()


def is_code(path):
    return language(path) in CODE and not scratch(path)


def changed_lines(tool, given):
    if tool != 'Edit':
        return given.get('content') or given.get('command') or given.get('new_source') or ''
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


def bare(text):
    return STRING.sub(lambda match: "''" if DOC_LIB.search(match[0]) or DOC_STYLE.search(match[0]) else match[0], text)


def script_layers(text):
    import ast
    try:
        inner = [node.value for node in ast.walk(ast.parse(text)) if isinstance(node, ast.Constant) and isinstance(node.value, str)]
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return [text]
    return [bare(text), *(bare(value) for value in inner if DOC_LIB.search(value) or DOC_STYLE.search(value))]


def look_layers(tool, given, only_run=False):
    text = changed_lines(tool, given)
    if tool not in ('Bash', 'PowerShell'):
        return [bare(text)]
    ran, layers = executed(text), []
    for match in HEREDOC.finditer(text):
        if ran.startswith('<<', match.start()):
            layers += script_layers(match[5])
        elif not only_run:
            layers.append(bare(match[5]))
    return [HEREDOC.sub(lambda match: match[4], ran if only_run else text), *layers]


def visual(tool, given, cwd):
    design = DESIGN_TOOL.search(str(tool))
    if design:
        return 'other' if design_call(design[1], given) else None
    command = given.get('command', '') if tool in ('Bash', 'PowerShell') else ''
    ran = executed(command) if DOC_LIB.search(command) else ''
    if RUNNER.search(ran) and any(DOC_LIB.search(layer) and DOC_STYLE.search(layer) for layer in look_layers(tool, given, True)):
        return 'other'
    direct, named = writes(tool, given, cwd)
    for path in direct + [path for path in named if path.is_file()]:
        ext = path.suffix[1:].lower()
        if path.name.startswith('test_') or ext not in CODE and ext != 'svg' and not THEME.search(path.name):
            continue
        before = path.read_text(encoding='utf-8', errors='replace') if path.is_file() else ''
        known = DOC_LIB.search(bare(before))
        if any(DOC_STYLE.search(layer) and (known or DOC_LIB.search(layer)) for layer in look_layers(tool, given)):
            return 'other'
        if scratch(path):
            continue
        if ext == 'svg':
            return 'other'
        if ext == 'py' and not GUI.search(before) and not GUI.search(changed_lines(tool, given)):
            continue
        if ext in ('css', 'scss', 'html', 'json') or STYLE.search(changed_lines(tool, given)):
            return 'ui'
        if ext in ('jsx', 'tsx', 'vue', 'svelte') and MARKUP.search(changed_lines(tool, given)):
            return 'ui'
    return None


def design_root(path):
    return project_root(path) or (path if path.is_dir() else path.parent)


def design_doc(path):
    root = design_root(path)
    found = [root / 'DESIGN.md', *sorted(root.glob('design-system/**/MASTER.md'))]
    return next((file.relative_to(root).as_posix() for file in found if file.is_file()), None)


def design_needs(path, other):
    needs = {'design': f'read {(REPO / CRAFT).as_posix()}' if other else 'load the ui-ux-pro-max skill'}
    doc = design_doc(path)
    if doc:
        needs[f'design|{design_root(path).as_posix()}|{doc}'] = f'read {doc}, the design rules of this project, and keep to them'
    return needs


def unseen_design(data, calls):
    session = data.get('session_id')
    edited = mark(session, 'design edited')
    if not edited.exists() or not calls:
        return []
    edited.unlink(missing_ok=True)
    edits, seen = 0, True
    for name, given, cwd, image, *_ in (call for call in calls if call[-1]):
        if visual(name, given, cwd):
            edits, seen = edits + 1, False
        seen = seen or image
    told = mark(session, f'unseen|{edits}')
    if seen or told.exists():
        return []
    set_mark(told)
    return ['The design changed, but you have not looked at the result since. Render it and view an image of each changed '
            'page or state (screenshot, thumbnail, export), fix what is wrong, or tell the user it was not checked by eye.']


def unchecked_code(data, calls, root, state):
    session, main = data.get('session_id'), Path(data.get('transcript_path') or '')
    if not calls or not state and not mark(session, 'code edited').exists():
        return []
    since = json.loads(base_file(session, root).read_text(encoding='utf-8'))['time'] if state else 0
    if state:
        for log in (main.with_suffix('') / 'subagents').glob('*.jsonl'):
            if log.stat().st_mtime_ns >= since:
                calls = calls + list(finished_calls(log, True))
        calls = sorted(calls, key=lambda call: call[5])
    extra = tested = last = 0
    viewed, saved, made, own = {}, {}, [], set()
    for name, given, cwd, _, text, when, ok in calls:
        before, last = last, when or last + 1
        when = last
        if when < since:
            continue
        direct, named = writes(name, given, cwd) if ok else ([], [])
        own.update(direct)
        if ok and sets_up(name, given, cwd):
            made.append((before, when))
        if any(is_code(path) and not (state and path.is_relative_to(root)) for path in (direct if state else direct + named)):
            extra = when
        command = given.get('command', '') if name in ('Bash', 'PowerShell') else ''
        result = test_result(command, text, ok) if ok or text.startswith('Exit code') else None
        if result is not None:
            tested = when if result else 0
        if ok:
            viewed.update(dict.fromkeys(diff_files(command, text), when))
            for path, names in saved.items():
                if plain_path(path) in plain_path(f'{command} {given.get("file_path", "")}'):
                    viewed.update(dict.fromkeys(names, when))
            if command and (kept := SAVED.search(text[:2000])):
                saved[kept[1]] = diff_files(command, tail_of(kept[1]))
    mark(session, 'code edited').unlink(missing_ok=True)
    if state:
        needs = [need for need in CODE_SKILLS if installed(need)] + ['research']
        return check_code(session, root, state, tested, lambda name: viewed.get(name, 0), lambda: missing(data, needs), extra,
                          lambda name: root / name not in own and any(begun < (stamp(root / name) or [0])[0] <= ended for begun, ended in made))
    told = mark(session, f'unchecked|{extra}')
    if tested >= extra or told.exists():
        return []
    set_mark(told)
    return ['Code changed, and after the last edit no test run is seen to pass: run the targeted tests and show their result, '
            'or tell the user why it does not apply.']


def upstream(path):
    if not path.is_relative_to(REPO):
        return False
    parts = path.relative_to(REPO).parts
    return len(parts) > 2 and parts[0] in SHELVES


def git_root(path):
    root = above(path, '.git')
    return None if root and Path.home().is_relative_to(root) else root


def git(root, *args, given=None):
    import subprocess
    try:
        result = subprocess.run(['git', '--no-optional-locks', *args], cwd=root, input=given, capture_output=True, timeout=time_left(12))
    except (OSError, subprocess.TimeoutExpired):
        return None
    return None if result.returncode else result.stdout


def work_state(root):
    listing = git(root, 'status', '--porcelain=v2', '--branch', '--no-ahead-behind', '-z', '--no-renames', '-uall')
    if listing is None:
        return None
    head, files = '', {}
    for entry in listing.decode('utf-8', 'replace').split('\0'):
        if entry.startswith('# branch.oid '):
            head = entry[13:]
        elif entry[:1] in ('1', 'u', '?'):
            files[entry.split(' ', {'1': 8, 'u': 10, '?': 1}[entry[0]])[-1]] = entry[0] == '?' or entry[2] == 'A'
    return head, files


def stamp(path):
    try:
        info = path.stat()
    except OSError:
        return None
    return [info.st_mtime_ns, info.st_size]


def digest(text):
    return hashlib.sha256(text.encode('utf-8', 'replace')).hexdigest()[:16]


def file_text(path):
    try:
        return path.read_text(encoding='utf-8', errors='replace') if path.stat().st_size < 400_000 else ''
    except OSError:
        return ''


def file_comments(path):
    return comments(file_text(path), language(path))


def watched(root, name):
    path = root / name
    return language(path) in CODE and not scratch(path) and not upstream(path)


def base_file(session, root):
    return mark(session, f'base|{root}')


def keep_base(session, cwd):
    root, now = git_root(Path(cwd or '.').resolve()), time.time_ns()
    if not root or base_file(session, root).exists():
        return
    state = work_state(root)
    FACTS['snapshot'] = 'new' if state else 'failed'
    if not state:
        return
    dirty = [name for name in state[1] if watched(root, name)]
    files = {name: [stamp(root / name), [digest(line) for line in file_comments(root / name).elements()] if number < 40 else None,
                    digest(file_text(root / name))]
             for number, name in enumerate(dirty)}
    STATE.mkdir(parents=True, exist_ok=True)
    try:
        with base_file(session, root).open('x', encoding='utf-8') as file:
            json.dump({'head': state[0], 'time': now - 20_000_000, 'files': files, 'told': 0}, file)
    except FileExistsError:
        pass


def known_state(session, root):
    kept = bool(root) and base_file(session, root).exists()
    state = work_state(root) if kept else None
    FACTS['git'] = 'no repo' if not root else 'no snapshot' if not kept else 'ok' if state else 'failed'
    return state


def changed_code(root, base, state):
    names, changed = dict(state[1]), {}
    if state[0] != base['head']:
        log = git(root, 'log', '--no-merges', '--no-renames', '--format=', '--name-status', '-z', f'--since=@{base["time"] // 10**9}',
                  'HEAD' if base['head'] == '(initial)' else f'{base["head"]}..HEAD')
        if log is None:
            changed['commits that git could not list'] = base['time'], True
        parts = (log or b'').decode('utf-8', 'replace').strip('\0').split('\0')
        for kind, name in zip(parts[::2], parts[1::2]):
            names[name] = names.get(name, False) or kind.strip() == 'A'
        moved = git(root, 'diff', '--name-only', '--no-renames', '-z', base['head']) if base['head'] != '(initial)' else None
        if moved is not None:
            moved = moved.decode('utf-8', 'replace').split('\0')
            names = {name: new for name, new in names.items() if name in base['files'] or name in moved or new and name in state[1]}
    if root == REPO:
        FACTS['hooks'] = sorted(HOOK_FILES & names.keys())
    for name, new in names.items():
        if not watched(root, name):
            continue
        now, old = stamp(root / name), base['files'].get(name)
        if old and (old[0] == now or (text := file_text(root / name)) and old[-1] == digest(text)) or now and now[0] < base['time'] and not (name in state[1] and not old):
            continue
        changed[name] = max(now[0] if now else 0, base['time']), new or not now
    return changed


def added_comments(session, root, base, changed):
    names = [name for name in changed if (base['files'].get(name) or [0, 0])[1] is not None][:60]
    clean = [name for name in names if name not in base['files']]
    before, after = Counter(), Counter()
    blobs = git(root, 'cat-file', '--batch', given=''.join(f'{base["head"]}:{name}\n' for name in clean).encode()) if clean else b''
    if blobs is None:
        names = [name for name in names if name not in clean]
    for name in clean:
        head, _, blobs = (blobs or b'').partition(b'\n')
        size = head.rsplit(b' ', 1)[-1]
        if b' blob ' in head and size.isdigit():
            text, blobs = blobs[:int(size)].decode('utf-8', 'replace').replace('\r\n', '\n'), blobs[int(size) + 1:]
            before.update(digest(line) for line in comments(text, language(Path(name))).elements())
    for name in names:
        before.update((base['files'].get(name) or [0, []])[1])
        after.update(file_comments(root / name))
    return [line for line, count in after.items() if count > before[digest(line)] and not mark(session, f'comment ok|{line}').exists()]


def mark_features(session, root, changed):
    times = {}
    for name, (when, _) in changed.items():
        if feature := spec(root / name):
            times[feature] = max(when, times.get(feature, 0))
    for feature, when in times.items():
        edited = mark(session, f'edited|{feature}')
        if (stamp(edited) or [0])[0] < when:
            set_mark(edited)
            os.utime(edited, ns=(when, when))


def check_code(session, root, state, tested, viewed, lacking, extra=0, generated=lambda name: False):
    store = base_file(session, root)
    base = json.loads(store.read_text(encoding='utf-8'))
    changed = changed_code(root, base, state)
    mark_features(session, root, changed)
    last = max([extra, *(when for when, _ in changed.values())])
    told = mark(session, f'told|{sorted(changed.items())}|{extra}')
    unseen = [name for name, (when, new) in changed.items() if not new and viewed(name) < when]
    FACTS.update(changed=[*changed], tested=tested >= last, unseen=unseen)
    if not last or told.exists() or base['told'] > 2:
        FACTS['dropped'] = 'nothing changed' if not last else 'reminded before' if told.exists() else 'limit'
        store.unlink(missing_ok=True)
        return []
    left = [] if tested >= last else ['no test run is seen to pass: run the targeted tests and show their result']
    if unseen:
        left.append(f'no full diff was viewed of {", ".join(unseen[:6])}: read `git diff` without --stat or a filter, file by file if the output is cut')
    if found := added_comments(session, root, base, [name for name in changed if not (changed[name][1] and generated(name))]):
        left.append(f'{len(found)} new comments or docstrings: {"; ".join(line[:60] for line in found[:3])}. Remove them unless the user asked for them or the runtime needs them')
    if changed and (steps := lacking()):
        left.append(f'the code was written without these steps: {", ".join(steps)}. Do them and correct the code')
    FACTS['left'] = [code for code, words in (('tests', 'no test'), ('diff', 'no full'), ('comments', ' new comments'), ('steps', 'the code was')) if any(words in text for text in left)]
    if not left:
        store.unlink(missing_ok=True)
        return []
    set_mark(told)
    store.write_text(json.dumps({**base, 'told': base['told'] + 1}), encoding='utf-8')
    names = ', '.join([*changed][:6]) or 'files outside this project'
    return [f'Code changed ({names}). After the last change:\n' + '\n'.join(f'- {text}' for text in left)
            + '\nDo it now, or tell the user why it does not apply, for example when the user or another session changed these files.']


def comments(text, ext):
    if ext == 'py':
        import ast
        import io
        import tokenize
        text, found, nodes = INLINE_SCRIPT.sub('', text.removeprefix('\ufeff')), [], []
        try:
            for token in tokenize.generate_tokens(io.StringIO(text).readline):
                if token.type == tokenize.COMMENT:
                    found.append(token.string)
        except (SyntaxError, tokenize.TokenError):
            pass
        try:
            nodes = [node for node in ast.walk(ast.parse(text))
                     if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))]
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            pass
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
        head = command[command.rfind('\n', 0, match.start()) + 1:match.start()] + match[4]
        for raw in [hit[1] for pattern in SHELL_WRITES for hit in pattern.finditer(head)]:
            found += comments(match[5], language(Path(raw.strip('\'"'))))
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
            FACTS['rule'] = 'upstream'
            return (f'{path.relative_to(REPO).as_posix()} is inside a vendored upstream folder, which must stay '
                    'unedited. Change this repo\'s own files, or use scripts/sync-upstream.ps1 to update upstream.')
    if any(path.name == 'CONTEXT.md' and not path.exists() for path in paths):
        if installed('icm-architect') and missing(data, ['icm-architect']):
            FACTS['rule'] = 'icm'
            return 'A new CONTEXT.md is ICM structure work. Load the icm-architect skill first, then retry.'
    code = [path for path in paths + named if is_code(path)]
    look = visual(tool, given, data.get('cwd'))
    if not code and not look:
        return None
    FACTS.update(code=[path for path in paths if is_code(path)], guess=[path for path in named if is_code(path)], look=look)
    session, feature, needs = data.get('session_id'), spec(code[0]) if code else None, {}
    if code:
        needs = {skill: f'load the {skill} skill' for skill in CODE_SKILLS if installed(skill)}
        needs['research'] = ('research a reference for this task on GitHub, Stack Overflow, YouTube or official docs '
                             '(WebSearch, Context7, gh search, agent-reach); if the task must stay offline, read the installed library source instead')
        graph = large(code[0], session)
        if graph and graphify_cli():
            needs['graphify'] = graph
    if feature:
        root = above(feature, '.specify') or feature.parent
        for file in (feature / 'spec.md', feature / 'tasks.md'):
            if file.is_file():
                needs[f'spec|{root.as_posix()}|{file.relative_to(root).as_posix()}'] = f'read {file.as_posix()}, Spec Kit feature {feature.name}'
    if look:
        folder, other = Path(data.get('cwd') or '.').resolve(), look == 'other'
        needs |= design_needs(folder if other else (code or paths + named)[0], other)
    again, left = new_request(data) if code else None, missing(data, list(needs))
    if left:
        if again and 'research' not in left:
            left.append('research')
            needs['research'] += '. This is a new request; if it only continues the task already researched, skip this step'
        FACTS.update(rule='steps', missing=left)
        told = mark(session, f'told|{data.get("agent_id")}|{left}|{compaction(session)}')
        if told.exists():
            return f'Refused, same steps still missing: {", ".join(left)}. Do them before sending any more edits.'
        set_mark(told)
        return ("The user's standing rules require these steps before this edit, so they are part of this task. Still missing:\n" + '\n'.join(f'- {needs[need]}' for need in left)
                + '\nThen pick the Task Router row and retry this call. No code comments: put known shortcuts in the reply.')
    if again:
        FACTS['rule'] = 'request'
        return again
    if code:
        if tool in ('Bash', 'PowerShell'):
            found = heredoc_comments(given.get('command', ''))
        else:
            found = new_comments(tool, given, code[0])
        seen = mark(data.get('session_id'), json.dumps(given, sort_keys=True))
        if found and seen.exists():
            for line in found:
                set_mark(mark(session, f'comment ok|{line}'))
        elif found:
            FACTS.update(rule='comments', comments=len(found))
            set_mark(seen)
            shown = '; '.join(line[:80] for line in found[:3])
            return (f'Rule: no comments or docstrings in code. This call adds {len(found)}: {shown}. Remove them. '
                    'If the user asked for them in this task, the runtime needs them, or they are not comments, '
                    'resend the same call unchanged and it will pass.')
        set_mark(mark(session, 'code edited'))
    if feature:
        set_mark(mark(session, f'edited|{feature}'))
    if look:
        set_mark(mark(session, 'design edited'))
    return None


def pre(data):
    reason, given = refusal(data), data.get('tool_input') or {}
    if not reason and (data.get('tool_name') in ('Edit', 'Write', 'NotebookEdit')
                       or data.get('tool_name') in ('Bash', 'PowerShell') and not harmless(given.get('command', ''))):
        FACTS['may_change'] = True
        keep_base(data.get('session_id'), data.get('cwd'))
    if reason:
        return {'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
                                       'permissionDecisionReason': reason}}


def design_link(folder):
    return any(DESIGN_LINK.search(file.read_text(encoding='utf-8', errors='replace'))
               for name in ('PROGRESS.md', 'README.md', 'CLAUDE.md') if (file := folder / name).is_file())


def start(data):
    clean_state()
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
    session, log = data.get('session_id'), Path(data.get('transcript_path') or '')
    root = git_root(Path(data.get('cwd') or '.').resolve())
    state = known_state(session, root)
    calls = list(finished_calls(log, True)) if log.is_file() and (state or any(
        mark(session, name).exists() for name in ('code edited', 'design edited'))) else []
    problems = unchecked_code(data, calls, root, state)
    again = data.get('stop_hook_active')
    if not again:
        problems += stale_tasks(data) + unseen_design(data, calls)
    problems += repo_problems(data, state if root == REPO else None, again)
    if problems:
        return {'decision': 'block', 'reason': '\n'.join(problems)}


def repo_problems(data, state=None, again=False):
    if not Path(data.get('cwd') or '.').resolve().is_relative_to(REPO):
        return []
    import subprocess
    session, turn = data.get('session_id'), data.get('prompt_id') or data.get('turn_id')
    state = state or work_state(REPO)
    names = list(state[1]) if state else []
    foreign = [REPO / name for name in names if upstream(REPO / name)]
    docs = [REPO / name for name in names if not upstream(REPO / name) and Path(name).suffix in ('.md', '.json')]
    hooks = [REPO / name for name in sorted(HOOK_FILES & {*names, *FACTS.get('hooks', ())})]
    failed = next((flag for number in range(3) if not (flag := mark(session, f'doctor|{turn}|{number}')).exists()), None)

    def fresh(kind, paths):
        seen = mark(session, json.dumps([kind, *((str(path), path.stat().st_mtime_ns if path.exists() else 0) for path in paths)]))
        if not paths or seen.exists():
            return False
        set_mark(seen)
        return True

    problems = []
    if not again and fresh('upstream', foreign):
        shown = ', '.join(path.relative_to(REPO).as_posix() for path in foreign[:5])
        problems.append(f'{len(foreign)} changed files in vendored upstream folders: {shown}. If you changed them '
                        'by mistake, undo only your own change. If the user or an upstream sync did, leave them.')
    checks = []
    if failed and fresh('hooks', hooks):
        checks.append(('scripts/hook_doctor.py', [sys.executable, '-I', '-B', '-X', 'utf8', str(REPO / 'scripts/hook_doctor.py'), '--quick'], 45))
    if not again and fresh('docs', docs):
        checks.append(('scripts/check-icm.ps1', ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(REPO / 'scripts/check-icm.ps1')], 15))
    for script, command, most in checks:
        try:
            check = subprocess.run(command, capture_output=True, text=True, errors='replace', timeout=time_left(most))
        except (OSError, subprocess.TimeoutExpired) as error:
            problems.append(f'{script} could not run: {error}')
            continue
        if check.returncode:
            if 'doctor' in script:
                set_mark(failed)
            lines = [line for line in (check.stdout + check.stderr).splitlines() if line and '[PASS]' not in line]
            problems.append(f'{script} failed:\n' + '\n'.join(lines[-8:])[:1200])
    return problems


def replace_file(target, original, content):
    temp = target.with_name(f'{target.name}.{os.getpid()}.tmp')
    try:
        temp.write_bytes(content)
        if (target.read_bytes() if target.exists() else None) != original:
            raise ValueError(f'{target.name} changed during installation, run the command again')
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)


def ours(item):
    return (re.match(r'\[ ! -f "[^"]*/rule_hooks\.py" \] \|\| ', str(item.get('command')))
            or any('__import__("rule_hooks")' in str(value) for value in item.get('args') or []))


WATCHED = f'^(Edit|Write|NotebookEdit|Bash|PowerShell|mcp__.*{DESIGN_TOOL.pattern.rstrip("$")})$'


def configure(add):
    target = SETTINGS.resolve()
    original = target.read_bytes() if target.exists() else None
    settings = json.loads(original.decode('utf-8-sig')) if original is not None else {}
    hooks = settings.get('hooks', {})
    for event in list(hooks):
        for group in list(hooks[event]):
            kept = [item for item in group['hooks'] if not ours(item)]
            if not kept:
                hooks[event].remove(group)
            group['hooks'] = kept
        if not hooks[event]:
            del hooks[event]
    if add:
        script, python = Path(__file__).resolve().as_posix(), Path(sys.executable).as_posix()
        for event, mode, matcher, seconds in (('PreToolUse', 'pre', WATCHED, 20),
                                              ('SessionStart', 'start', 'startup|clear|compact|resume|fork', 20),
                                              ('Stop', 'stop', None, 60)):
            group = {'hooks': [{'type': 'command', 'command': python, 'args': ['-I', '-S', '-c', BOOT, script, mode], 'timeout': seconds}]}
            hooks.setdefault(event, []).append({'matcher': matcher, **group} if matcher else group)
    settings.pop('hooks', None)
    if hooks:
        settings['hooks'] = hooks
    target.parent.mkdir(parents=True, exist_ok=True)
    if original is not None:
        backup = SETTINGS.with_name(f'settings.json.{time.time_ns()}.bak')
        backup.write_bytes(original)
        print(f'backup: {backup}')
    replace_file(target, original, (json.dumps(settings, indent=2, ensure_ascii=False) + '\n').encode())
    print(f'{"installed in" if add else "removed from"} {SETTINGS}')


def report():
    good, total, designs, guided = Counter(), 0, 0, 0
    needs = (*CODE_SKILLS, 'research', 'design')
    for log in sorted((SETTINGS.parent / 'projects').glob('*/*.jsonl')):
        done, first, edits, designed = set(), None, 0, False
        for name, given, cwd, *_ in finished_calls(log):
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
    event, work = {'pre': ('PreToolUse', pre), 'start': ('SessionStart', start), 'stop': ('Stop', stop)}[mode]
    out = answer('claude', lambda data: logged('claude', event, data, lambda: work(data)), event)
    if out:
        print(json.dumps(out))


if __name__ == '__main__':
    main(sys.argv[1])
