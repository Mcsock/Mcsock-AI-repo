from collections import Counter
from functools import cache
from itertools import combinations
import json
import os
from pathlib import Path
import re
import sys
import time

try:
    from _sha2 import sha256
except ImportError:
    from hashlib import sha256

MOVED = {'.claude': 'CLAUDE_CONFIG_DIR', '.codex': 'CODEX_HOME'}


class Pattern:
    def __init__(self, *given):
        self.given = given

    def __getattr__(self, name):
        value = getattr(re.compile(*self.given), name)
        setattr(self, name, value)
        return value


def placed(name):
    folder, _, rest = name.partition('/')
    moved = os.environ.get(MOVED.get(folder, ''))
    return Path(moved) / rest if moved else Path.home() / name


REPO = Path(__file__).resolve().parent.parent
SKILLS = placed('.claude/skills')
STATE = Path.home() / '.local/state/mcsock-agent/hooks'
LOG = STATE.with_name('log')
FACTS, CLOCK, LOST, READS = {}, {}, {}, {}
SETTINGS = placed('.claude/settings.json')
SHELVES = ('skills', 'design', 'mcp-servers', 'tools')
CODE_SKILLS = ('karpathy-guidelines', 'ponytail')
SLASH = {'js', 'mjs', 'cjs', 'jsx', 'ts', 'tsx', 'go', 'rs', 'java', 'kt', 'c', 'h', 'cpp', 'hpp', 'cs', 'swift', 'php',
         'proto', 'prisma', 'dart', 'scala'}
CONFIG = {'yml', 'yaml', 'toml'}
BARE = {'dockerfile', 'makefile'}
HASH = {'ps1', 'psm1', 'sh', 'bash', 'rb', 'r', 'ex', 'exs', 'tf', 'hcl', 'graphql', 'gql'} | CONFIG | BARE
BATCH = {'bat', 'cmd'}
CODE = SLASH | HASH | BATCH | {'py', 'ipynb', 'css', 'scss', 'html', 'vue', 'svelte', 'lua', 'sql'}
LANGUAGES = {'pyright': ('Python', {'py'}, 'pyright <file>'),
             'tsc': ('JavaScript or TypeScript', {'js', 'mjs', 'cjs', 'jsx', 'ts', 'tsx'}, 'tsc --noEmit` (without a `tsconfig.json`: `tsc --noEmit --allowJs <file>'),
             'clangd': ('C or C++', {'c', 'h', 'cpp', 'hpp'}, 'clangd --check=<file>'),
             'cargo': ('Rust', {'rs'}, 'cargo check')}
TOOLS = (*LANGUAGES, 'ast-grep')
CARGO_CHECK = Pattern(r'[ \t]+(?:[+-]\S+[ \t]+(?:[^\s+-]\S*[ \t]+)?)*?(?:check|clippy)(?![\w-])')
NO_CLIPPY = Pattern(r"no such command: .clippy|'cargo-clippy\S* is not installed")
UNREAD = {'proto', 'prisma', 'toml', 'ps1', 'psm1', 'r', 'graphql', 'gql', 'ipynb', 'vue', 'svelte', 'sql'} | BATCH | BARE

KEEP_HASH = Pattern(r'#(?:!|\s*(?:type:|noqa|pragma|pylint:|mypy:|ruff:|fmt:|isort:|nosec|-\*-|requires\b|shellcheck|region|endregion'
                       r'|syntax=|yaml-language-server))', re.I)
KEEP_SLASH = Pattern(r'//\s*(?:@ts-|eslint|prettier|biome|go:|nolint|#|/\s*<reference)|/\*[*!]?\s*(?:eslint|@|webpack|istanbul|global)', re.I)
QUOTED = r'''"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`'''
PLAIN = r'''"[^"\n]*"|'[^'\n]*\''''
SLASHES = r'(?:(?<![:\\(])|(?<=[:(])(?=//(?:[ \t]|$))|(?<![a-zA-Z]:)(?<=:))//[^\n]*|/\*.*?\*/'
HTML_PART = Pattern(r'(?P<comment><!--.*?(?:-->|\Z))|<(?P<tag>script|style)\b(?P<attrs>[^>]*)>(?P<body>.*?)(?:</(?P=tag)\s*>|\Z)|<[a-z][^>]*>', re.S | re.I)
SCRIPT_TYPE = Pattern(r'''\btype\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))''', re.I)
STYLE_LANG = Pattern(r'''\blang\s*=\s*["']?(?:scss|sass|less)\b''', re.I)
JS_TYPES = {'', 'module', 'text/javascript', 'application/javascript', 'text/ecmascript', 'application/ecmascript', 'text/typescript', 'application/typescript', 'text/babel', 'text/jsx'}
SYNTAX = {kind: Pattern(f'{quoted}|(?P<comment>{found})', re.S | re.M | re.I) for kind, quoted, found in (
    ('slash', QUOTED, SLASHES), ('css', QUOTED, r'/\*.*?\*/'), ('scss', QUOTED, SLASHES),
    ('ps', r'''@(["'])[ \t]*\r?\n.*?(?:^\1@|\Z)|"(?:`[^\n]|[^"`\n])*"|'[^'\n]*\'''', r'<\#.*?\#>|(?<![^\s;])\#[^\n]*'),
    ('toml', r'''"""(?:\\.|[^\\])*?(?:"""|\Z)|\'\'\'.*?(?:\'\'\'|\Z)|"(?:\\.|[^"\\\n])*"|'[^'\n]*\'''', r'(?<![^\s;])\#[^\n]*'),
    ('rb', PLAIN, r'^=begin\b.*?(?:^=end\b[^\n]*|\Z)|(?<![^\s;])\#[^\n]*'),
    ('hash', PLAIN, r'(?<![^\s;])\#[^\n]*'), ('sql', PLAIN, r'--[^\n]*|/\*.*?\*/'),
    ('lua', PLAIN, r'--\[\[.*?\]\]|--[^\n]*'), ('batch', r'(?!)', r'^[ \t]*(?:@?rem\b|::)[^\n]*'))}
TEMPLATE = Pattern(r'(?<!\\)\$\{([^{}`]*)\}')
TEST_RUN = Pattern(r'(?:^|[;&|(\n])[ \t]*+(?:\w+=[^\s;&|(]+\s+)*(?:(?:npx|bunx)\s+|[^|;&(\n]{1,200}?\s(?:run|exec|-m)\s+(?:[^\s;&|(]+\s+){0,6}?)?'
                      r'''["']?(?:[^\s"';&|(]*[\\/])?(?:pytest|unittest|vitest|jest|ctest|rspec|phpunit)\b'''
                      r'|(?:^|[;&|(\n])[^|;&(\n]{0,200}?\b(?:npm|pnpm|yarn|bun|go|cargo|dotnet|mix|flutter|deno|make|mvn|gradle|gradlew)\b[^|;&(\n]*\btest\b'
                      r'''|(?<![\w.-])(?:python[\d.]*|py|node)(?:\.exe)?["']?\s+(?:-[XW]\s+[^\s-]\S*\s+|-\S+\s+)*["']?(?:[^\s"']*[\\/])?'''
                      r'''(?:(?=[^\s"'\\/]*test)[^\s"'\\/]*\.(?:py|m?js|ts)|hook_doctor\.py(?![^|;&\n]*\s["\x27]?--quick))(?=["'\s)]|$)'''
                      r'|\bnode\s+--test\b|-File\s+\S*(?:test|check)\S*\.ps1\b', re.I)
PARALLEL = Pattern(r'[^\s;&|(>={][ \t]*&(?=[\s)]|$)')
LOOP = Pattern(r'\bfor\s+(\w+)\s+in\s([^\n;]{0,400})[;\n]\s*do\b(.*?)\bdone\b', re.S)
LABEL = Pattern(r'(?m)^\S{1,200}?:[ \t]*(?=(?:Ran \d+ tests?|OK|FAILED|[1-9]\d* (?:passed|failed))\b)')
TEST_LIST = Pattern(r'(?<![\w./\\-])pip\d?\s+\w|\s--(?:collect-only|co|version|help|list(?:Tests)?)(?![\w-])|\s-h(?![\w-])')
NOT_A_RUN = Pattern(r'[ \t]*(?:git|printf|pip\d?|write-output|write-host)\b', re.I)
TEST_FAILED = Pattern(r'(?im)\b[1-9]\d* (?:failed|failing|failures?|errors?(?! of\b))\b|(?<!expected )\b(?:failures|errors)=[1-9]|^[ \t]*(?:--- )?FAIL(?:ED)?\b'
                         r'|\bresult: FAILED\b|^npm (?:ERR!|error)|^(?:[^a-z\s]\s*)?fail [1-9]')
TEST_EMPTY = Pattern(r'(?im)^Ran 0 tests?\b[^\n]*(?:\s+OK\b)?|\bcollected 0 items\b|^No tests? (?:found|files)|\bno tests ran\b'
                     r'|(?:^ok[ \t]+[^\n]*)?\[no tests? (?:files|to run)\]'
                     r'|\brunning 0 tests\b|(?:\btest result: ok\.\s+)?\b0 pass(?:ed|ing)?\b|\bpass 0\b'
                     r'|\b[1-9]\d* (?:skipped|xfailed)\b|^[ \t]*[1-9]\d* pending\b|^Skipped![^\n]*|^Ran (\d+) tests?\b[^\n]*\s+OK \(skipped=\1\)')
NOT_STARTED = Pattern(r'(?m)^Traceback |command not found|is not recognized')
TEST_PASSED = Pattern(r'(?im)\b[1-9]\d* (?:tests? )?(?:passed|passing|pass|ok)\b|^[ \t]*OK\b|^ok\s|\btest result: ok\b|^[ \t]*PASS\b|\bpass [1-9]'
                         r'|^[ \t]*Ran [1-9]\d* tests? in [\d.]+s[ \t]+OK\b|\bBUILD SUCCESS|\bPassed!|\bbad 0\b')
ICM_PASSED = Pattern(r'\[PASS\] Cold-start Backend Track: \d')
BACKGROUND = Pattern(r'background (?:with ID: |\(ID: )(\w+)\)?.*?Output is being written to: (.+?\.output)', re.S)
HARMLESS = Pattern(r"""(?i)[ \t\r]*(?:$|(?:cd|ls|dir|pwd|cat|head|tail|rg|grep|wc|which|where|type|echo|sort|uniq(?=(?:\s+-\w+)*\s*$)|cut|jq|stat|date|true|sleep|test
    |Get-(?:Content|ChildItem|Item|Location|Command|Date)|Select-(?:String|Object)|Test-Path|Set-Location|Format-\w+|Measure-Object|sed\s+-n
    |gh\s+(?:search|repo\s+view|(?:pr|run|issue)\s+(?:view|list|diff|checks|status))|graphify\s+query
    |git\s+(?:-C\s+\S+\s+|--no-pager\s+)*(?:status|log|diff|show|blame|branch|rev-parse|ls-files|grep|remote|describe))(?:\s|$))""".replace('\n    ', ''))
NO_FILE = Pattern(r'\d?>\s*(?:/dev/null|&\d|\$null)')
HEREDOC = Pattern(r"""<<(-)?[ \t]*(['"]?)\\?(\w+)\2([^\n]*)\n(.*?)^(?(1)\t*)\3\r?$""", re.S | re.M)
ASSIGN = Pattern(r"""(?:^|[;&\s])(?:export\s+|\$)?(\w+)\s*=\s*("[^"\n]*"|'[^'\n]*'|[^\s;&]+)""")
CALL = r'''(?:^|[;&|(\n])[ \t]*(?:\$\w+[ \t]*=[ \t]*)?(?:["'][^"'\n]*[\\/]|[^\s;&|("']*[\\/])?'''
SHELL = r'''(?<![^;&|(\n])[ \t]*["']?(?:[^\s;&|("']*[\\/])?'''
WRAPPER = Pattern(SHELL + r'''(?:cmd(?:\.exe)?["']?(?:[ \t]+/[dsq])*[ \t]+/c|(?:ba|da|z)?sh(?:\.exe)?["']?[ \t]+-[a-z]*c|(?:powershell|pwsh)(?:\.exe)?["']?(?:[ \t]+-[\w-]+)*?[ \t]+-(?:command|c))[ \t]+''', re.I)
SHELL_INPUT = Pattern(SHELL + r'''(?:ba|da|z)?sh(?:\.exe)?["']?(?:[ \t]+-\w+)*[ \t]*''', re.I)
SHELL_TOKEN = Pattern(r'''[;&|(\n]|(?<![^\s;&|(])\#[^\n]*|`.|\\["';&|()]|@['"][ \t]*\r?\n|(?<!<)<<-?[ \t]*(['"]?)\\?(\w+)\1|["']''')
INNER = r'''(?:[^()"']|"[^"]*"|'[^']*')'''
SUBCOMMAND = Pattern(rf'(?<![`\\])\$\(((?:{INNER}|\({INNER}{{0,400}}\)){{0,2000}}+)\)')
DOUBLE = Pattern(r'"(?:[^"`\\$]++|[`\\][\s\S]|' + SUBCOMMAND.given[0] + r'|\$)*+"')
WINDOWS = Pattern(r'"(?:[a-zA-Z]:\\|\\\\|\.{1,2}\\)[^"\n]*"')
SINGLE = Pattern(r"'(?:[^']++|'')*+'")
SEPARATORS = ';&|(\n'
MASK = str.maketrans(SEPARATORS, '\x01\x02\x03\x04\x05')
RUNNER = (r"""(?:^|[;&(\n]|\|\||\|[ \t]*xargs(?:\s+-\S+(?:\s+\d+)?)*\s)[ \t]*(?:(?:do|then|else|if|!|\$\w+[ \t]*=)[ \t]*)*(?:\w+=\S+\s+)*"""
          r"""(?:(?:time|timeout\s+\S+|npx(?:\.cmd)?|bunx|uvx|(?:pnpm|yarn|npm|uv|poetry|bun)(?:\s+(?:run|exec|dlx|x))?|(?:python[\d.]*|py)(?:\.exe)?(?=[^\n;|&]*\s-m\s))\s+(?:-\S+\s+(?:[^\s-]\S*\s+)?)*){0,3}"""
          r"""(?:["'](?:[^"'\n]*[\\/])?|[^\s;&|("']*[\\/])?""")
ONLY_HELP = Pattern(r'\s(?:--?version|--?help|-[hV]|help)(?![\w-])|\s-v\s*$')
LOCAL = r'(?:localhost|127\.[\d.]+|\[::1\])(?![\w.-])'
SEARCH = Pattern((CALL + r'''(?:gh(?:\.exe)?\s+(?:search|api\s+\S*(?:search|repos))|yt-dlp|opencli|mcporter|(?:npx\s+)?ctx7
    |agent-reach(?:\.exe)?\s+(?!doctor|install|-)|(?:curl(?:\.exe)?|Invoke-WebRequest|Invoke-RestMethod|iwr|irm)\s[^\n;|&]*https?://(?!''' + LOCAL + '))').replace('\n    ', ''), re.I)
SHELL_WORD = Pattern(r'''"[^"\n]*"|'[^'\n]*'|[^\s"']+''')
SOURCE = Pattern(CALL + r'''(?:python[\d.]*|py)(?:\.exe)?["']?\s+(?:-[XW]\s+[^\s-]\S*\s+|-\w+\s+)*-c\s+(?:"([^"]*)"|'([^']*)')''', re.I)
VALUE = r"""(?:"[^"]*"?|'[^']*'?|[^\s"';&|]+)"""
SAME_COMMAND = r"""(?:"[^"]*"|'[^']*'|[^\n;|&"'])*?"""
SECRETS = [(Pattern('(?i)' + pattern), found) for pattern, found in (
    (r'(://)[^\s/@"\']+@', r'\1***@'),
    (r'(https?://[^\s?"\']*\?)[^\s"\']+', r'\1***'),
    (r'((?:authorization|cookie)\s*:\s*|(?<![\w-])[\w-]*(?:token|api-?key|secret)\s*:\s+)[^"\'\n]+', r'\1***'),
    (r"""((?<![\w$:./-])[\w$:./-]*(?:token|secret|passw(?:or)?d|pass|pwd|(?:api|access|account|private)[_-]?key|auth(?:orization)?|cookie|credentials?)(?![a-z])[\w-]*["']?\s*[:=]\s*)(?:(?:basic|bearer|digest|token)\s+)?""" + VALUE, r'\1***'),
    (r'(\s--?[\w-]*(?:token|secret|password|passwd|pwd|api-?key|credential|bearer)(?!\w|-stdin)\s+)' + VALUE, r'\1***'),
    (r'(\bbearer\s+)[\w.~+/=-]{6,}', r'\1***'),
    (r'(\bcurl\b' + SAME_COMMAND + r'\s(?:-u\s*|--user[\s=]+))' + VALUE, r'\1***'),
    (r'(\b(?:(?:docker|podman)\s+login|mysql\w*|sshpass)\b' + SAME_COMMAND + r'\s-p\s*)' + VALUE, r'\1***'),
    (r'(\bredis-cli\b' + SAME_COMMAND + r'\s-a\s*)' + VALUE, r'\1***'),
    (r'(\b(?:echo|printf)\s+)[^\n;|]+(?=\|[^\n;]*--password-stdin)', r'\1*** '),
    (r'(\baws\s+configure\s+set\s+\S+\s+|\bConvertTo-SecureString\s+(?:-String\s+)?)' + VALUE, r'\1***'),
    (r'(\bgh\s+secret\s+set\b)[^\n;|]*', r'\1 ***'),
    (r'\b(?:sk-|gh[opsu]_|github_pat_|xox[a-z]-|AKIA|AIza|eyJ)[\w.-]{8,}', '***'),
    (r'\b(?:glpat-[\w.-]{16,}|(?:hf|npm)_[a-zA-Z0-9]{20,}|pypi-[\w.-]{20,}|(?:sk|rk)_(?:live|test)_[a-zA-Z0-9]{16,}|ya29\.[\w.-]{20,}|(?-i:ASIA)[a-zA-Z0-9]{16,})', '***'))]
OUTSIDE = Pattern(rf'https?://(?!{LOCAL})')
BARE_ADDRESS = Pattern(rf'(?!{LOCAL})' + r'[\w-]+(?:\.[\w-]+)+(?:[/:?#]|$)')
LIBRARY = Pattern(r'[\\/](?:site-packages|node_modules|c?python[\w.-]*[\\/]lib|lib[\\/]python[\d.]+)[\\/]', re.I)
BOOT = ('import os, sys; path, mode = sys.argv[1:]; found = os.path.isfile(path); sys.path.insert(0, os.path.dirname(path)); '
        'found and __import__("rule_hooks").main(mode)')
ICM, STE = DOCUMENT_SKILLS = 'icm-architect', 'asd-ste100'
ROUTING = 'CONTEXT.md', 'AGENTS.md'
UNCHECKED = Pattern(r'anti-claudex/gemini-plugin-cc/|\.claude/|\.specify/templates/')
PIECE = Pattern(r'\w+|[^\w\s]')
CHECKBOX = Pattern(r'\[[ xX]\]')
VIETNAMESE = Pattern('[\u1ea0-\u1ef9ăđơư]')
REF_LINK = r'''^[ ]{0,3}\[(?!\^)[^\]\n]+\]:[ \t]*(?P<target><[^<>\n]+>|\S+)(?=[ \t]*$|[ \t]+(?:"[^"\n]*"|'[^'\n]*'|\([^()\n]*\))[ \t]*$)'''
NOT_PROSE = Pattern(r'^[ \t>]*(`{3,}|~{3,}).*?(?:^[ \t>]*\1|\Z)|^[ \t]*>[^\n]*|\]\([^)\n]*\)|' + REF_LINK
                    + r'|\b(?:Nguồn(?: cũ)?|Chưa nạp)(?=\W{0,4}:)' + r'''|(?<!\w)'[^'\n]+'(?!\w)|‘[^’\n]+’'''
                    + r'|``(?:[^`\n]|`(?!`)|\n(?!\s*\n))+``' + ''.join(rf'|{begin}(?:[^{end}\n]|\n(?!\s*\n))+{end}' for begin, end in ('``', '""', '“”')), re.S | re.M)
AGENT = 'claude'
FOLDERS = {'claude': ('.claude/skills',), 'codex': ('.codex/skills', '.agents/skills'),
           'agy': ('.gemini/config/skills', '.agents/skills', '.gemini/antigravity-cli/skills', '.gemini/skills')}
COMMON = set("""agy astryx brand browser canva chemistry chrome claude cloudflare code-review codebase-design codex computer-use data design design-system docs documents domain-modeling
    excalidraw fable-5 find-docs firebase flutter gemini genomics github gmail gsap handoff implement loop-me magicui manim motion npm npx opencode pages pdf pip plan pr pro-max presentations prototype rembg remotion replica research retro reverse-engineering
    review run setup shadcn-ui sites slides specify spreadsheets status synced tailwindcss teach template-creator three.js to-spec triage troubleshooting ui-ux um uv uvw uvx visualize wait-what wizard""".split())
BUILTIN = set("""add-dir agents autocompact btw clear color compact config context copy cost dev diff doctor effort etc exit export fast feedback fork goal help home hooks ide keybindings
    login logout mcp memory mnt model new opt output-style permissions plugin plugins quit reload-plugins remote-control rename resume rewind sandbox settings skills stats status statusline
    tasks terminal-setup theme tmp undo upgrade usage usr var vim voice""".split())
ALIASES = {'icm': 'icm-architect'}
GENERIC = {'skill', 'skills', 'mcp'}
WORD = Pattern(r'[^\W_]+')
GAP = Pattern(r'[-_ ]{1,3}|[.:]')
TARGET = Pattern(r'''(?i)(?<![\w-])(?:cho|của|for|of)[ \t]+(?:(?:cái|con|bản|app|the|my|this)[ \t]+){0,2}[`"'“‘*]*\Z''')
TAG = Pattern(r'<([a-z][\w-]*)[^<>]*>')
UNTYPED = Pattern(r'(`{3,}|~{3,}).*?(?:\1|\Z)|\[[^\[\]\n]*\]\((?:[^()\n]|\([^()\n]*\))*\)|https?://\S+', re.S)
TOKEN = Pattern(r'[\w.~$%@:+*/\\#=&?-]+')
FILE_NAME = Pattern(r'[/\\~].*[/\\]|[^/\\][/\\]|\\|\.[^\W\d]')
FILE_EXT = (CODE - BARE) | set('htm xhtml md txt json jsonc jsonl xml csv tsv svg png jpg jpeg gif webp ico pdf zip tar gz bz2 xz 7z rar exe dll so dylib bin wasm conf cfg ini env log lock map bak tmp doc docx xls xlsx ppt pptx mp3 mp4 wav woff woff2 ttf otf asp aspx jsp'.split())
COMMAND = Pattern(r'(?<![\w/\\.:~-])/([a-z][\w:.-]*)', re.I)
INLINE_SCRIPT = Pattern(r'(?ms)^# /// \w+$.*?^# ///$')


def mark(session, key):
    name = sha256(f'{session}|{key}'.encode()).hexdigest()[:32]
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
        except Exception as error:
            LOST[session] = error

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


def log_lost(agent, out):
    for session, error in LOST.items():
        told = mark(session, 'log lost')
        try:
            if told.exists():
                continue
            set_mark(told)
        except OSError:
            pass
        said = f'The {agent} rule hook could not write its log in {LOG}, so the audit misses this work: {type(error).__name__}: {hide(str(error))[:200]}'
        print(said, file=sys.stderr)
        if agent != 'agy':
            out = {**(out or {}), 'systemMessage': '\n'.join(filter(None, ((out or {}).get('systemMessage'), said)))}
    return out


def answer(agent, handle, event=None, version=None):
    LOST.clear()
    return log_lost(agent, reply(agent, handle, event, version))


def reply(agent, handle, event, version):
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
    found = re.search(rb'"timestamp":\s*"([\d-]+T[\d:.]+(?:Z|[+-]\d\d:\d\d))"', line)
    if not found:
        return 0
    from datetime import datetime
    return int(datetime.fromisoformat(found[1].decode()).timestamp() * 1000) * 1_000_000


def tail_of(path):
    try:
        with open(path, 'rb') as file:
            file.seek(max(0, os.path.getsize(path) - 400_000))
            return file.read().decode('utf-8', 'replace')
    except OSError:
        return ''


def prepared(command, depth=0):
    if not isinstance(command, str) or depth > 12:
        return ''
    if not any(mark in command for mark in ('"', "'", '<<', '`', '\\', '/c', '/C', ' -')):
        return command
    parts, nested, start, pos = [], [], 0, 0
    while pos < len(command):
        wrapper = WRAPPER.match(command, pos) if pos == start else None
        if wrapper:
            start = pos = wrapper.end()
        token = SHELL_TOKEN.search(command, pos)
        if not token:
            parts.append(command[pos:])
            break
        parts.append(command[pos:token.start()])
        value, pos = token[0], token.end()
        if value in SEPARATORS:
            parts.append(value)
            start = pos
        elif value[0] == '#':
            continue
        elif value in ('"', "'"):
            quoted = SINGLE.match(command, pos - 1) if value == "'" else WINDOWS.match(command, pos - 1) or DOUBLE.match(command, pos - 1)
            if not quoted:
                parts.append(value)
                continue
            body, pos = quoted[0][1:-1], quoted.end()
            if wrapper and wrapper.end() == quoted.start():
                parts.append(prepared(body.replace('\\"', '"').replace('`"', '"') if value == '"' else body, depth + 1))
            else:
                if value == '"':
                    nested.extend(prepared(inner, depth + 1) for inner in SUBCOMMAND.findall(body))
                parts.append(quoted[0].translate(MASK))
        elif token[2] or value.startswith('@'):
            shell = token[2] and SHELL_INPUT.fullmatch(command, start, token.start())
            end = token[2] or value[1] + '@'
            if token[2]:
                line = command.find('\n', pos)
                if line < 0:
                    break
                parts.append(command[pos:line])
                pos = line + 1
            begin = pos
            while pos < len(command):
                line = command.find('\n', pos)
                line = len(command) if line < 0 else line
                row = command[pos:line].rstrip('\r')
                if (row.lstrip('\t') if value.startswith('<<-') else row) == end or not token[2] and row.startswith(end):
                    if shell:
                        parts.append('\n' + prepared(command[begin:pos], depth + 1))
                    pos += len(row) if token[2] else len(end)
                    break
                pos = line + 1
        else:
            parts.append(value.translate(MASK))
    return '\n'.join([''.join(parts), *nested])


def test_result(command, text, ok=True):
    command = prepared(command)
    command = expand(command, {**variables(command), **{name: words.split()[0] for name, words, _ in LOOP.findall(command) if words.strip()}})
    runs = ran_tests(command)
    if not runs or not isinstance(text, str):
        return None
    plain = LABEL.sub('', text)
    together = plain != text or bool(PARALLEL.search(command))
    text, empty = TEST_EMPTY.subn('', plain)
    lines = text.splitlines()
    passes = sum(bool(TEST_PASSED.search(line)) for line in lines)
    if TEST_FAILED.search(text) or not passes and (empty or NOT_STARTED.search(text)):
        return False
    if not ok:
        return None if passes >= runs else False
    if together:
        passed, wanted = sum(bool(TEST_PASSED.search(line) or ICM_PASSED.search(line)) for line in lines), suites(command)
        return True if wanted and passed >= max(wanted, len(re.findall(r'(?m)^Ran \d+ tests?', text))) else None
    return True if passes or not re.search(r'(?<!\|)\|(?!\|)|>', NO_FILE.sub('', command)) else None


def ran_tests(command):
    command = re.sub(PLAIN, lambda match: match[0].replace(' ', '_'), prepared(command))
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


def once(log, read):
    info = log.stat()
    key = info.st_size, info.st_mtime_ns
    if READS.get((log, read), (None,))[0] != key:
        READS[log, read] = key, [*read(log)]
    return READS[log, read][1]


def finished_calls(log, failed=False):
    return (call for call in once(log, all_calls) if failed or call[-1])


def all_calls(log):
    when, running, watch, waiting = 0, {}, [b'"tool_use"', b'<command-name>', b'"compact_boundary"', b'"human"'], {}
    with log.open('rb') as file:
        for line in file:
            if not any(word in line for word in watch):
                continue
            for task in [task for task in running if b'<task-id>' + task in line and b'exit code' in line]:
                call, output, begun = running.pop(task)
                watch.remove(task)
                ok = b'exit code 0' in line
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
                typed = re.match(r'\s*(?:<command-message>[^<]*</command-message>\s*)?<command-name>/?([\w:.-]+)', content)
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
                    else:
                        yield *call, any(part.get('type') == 'image' for part in parts), text, when, ok


def outside(given):
    return bool(OUTSIDE.search(json.dumps(given)) or BARE_ADDRESS.match(str(given.get('url'))))


def plain_path(text):
    return re.sub(r'(?<![\w.:~])/([a-z])/', r'\1:/', text.replace('\\', '/').lower()).replace('/./', '/')


def inspected(command, cwd):
    if 'getsource' not in command:
        return False
    import ast
    folder = Path(cwd or '.')
    root = git_root(folder) or folder
    for double, single in SOURCE.findall(command):
        try:
            tree = ast.parse((double or single).translate(str.maketrans('\x01\x02\x03\x04\x05', SEPARATORS)))
        except (SyntaxError, ValueError, RecursionError):
            continue
        named = [folder / node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str)]
        own = [path for path in named if Path(os.path.abspath(path)).is_relative_to(os.path.abspath(root)) and not LIBRARY.search(f'{path}/')]
        imports = {}
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                for alias in node.names:
                    module = node.module if isinstance(node, ast.ImportFrom) else alias.name
                    if module:
                        imports[alias.asname or alias.name.split('.')[0]] = module.split('.')[0]
        for call in ast.walk(tree):
            if not isinstance(call, ast.Call) or not call.args or not isinstance(call.func, ast.Attribute) or call.func.attr not in ('getsource', 'getsourcelines'):
                continue
            if not isinstance(call.func.value, ast.Name) or call.func.value.id != 'inspect':
                continue
            target = call.args[0]
            while isinstance(target, ast.Attribute):
                target = target.value
            if isinstance(target, ast.Name) and (module := imports.get(target.id)):
                if not any(os.path.isdir(base / module) or os.path.isfile(base / f'{module}.py') for base in (folder, root, root / 'src', *own)):
                    return True
    return False


def does(name, given, need, cwd=None):
    if not isinstance(name, str) or not isinstance(given, dict):
        return False
    command = prepared(given.get('command')) if name in ('Bash', 'PowerShell') else ''
    return need == 'research' and bool(re.search(r'^Web(Search|Fetch)$|__(query-docs|search_docs|get_doc)$', name) or SEARCH.search(command) or inspected(command, cwd)
                                      or name == 'Agent' and given.get('subagent_type') == 'web-fetch'
                                      or name in ('Read', 'Grep') and LIBRARY.search(str(given.get('file_path') or given.get('path')))
                                      or re.search('browser|chrome', name, re.I) and outside(given))


def installed(skill):
    return (SKILLS / skill / 'SKILL.md').is_file()


def read_config(path):
    try:
        text = path.read_text(encoding='utf-8-sig')
        if path.suffix == '.toml':
            import tomllib
            return tomllib.loads(text)
        found = json.loads(text)
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def section(config, *keys):
    for key in keys:
        config = config.get(key)
        if not isinstance(config, dict):
            return {}
    return config


def languages(folder, row):
    found = [section(row, 'entryDeclarations').get('lspServers')]
    if folder:
        found += [read_config(folder / '.lsp.json'), read_config(folder / '.claude-plugin/plugin.json').get('lspServers')]
    found = [part for item in found for part in (item if isinstance(item, list) else [item])]
    found = [read_config(folder / part) if folder and isinstance(part, str) else part for part in found]
    return sorted({end.lower() for part in found if isinstance(part, dict) for name in part for end in section(part, name, 'extensionToLanguage')})


def plugins():
    if AGENT == 'agy':
        return [(folder.name, folder, []) for folder in (Path.home() / '.gemini/config/plugins').glob('*/')]
    if AGENT == 'codex':
        cache = SKILLS.parent / 'plugins/cache'
        folders = [(name.partition('@'), row) for name, row in section(read_config(SKILLS.parent / 'config.toml'), 'plugins').items()]
        return [(name, max((cache / market / name).glob('*/'), key=lambda folder: folder.stat().st_mtime, default=None), [])
                for (name, _, market), row in folders if not (isinstance(row, dict) and row.get('enabled') is False)]
    off = {name for name, on in section(read_config(SETTINGS), 'enabledPlugins').items() if on is False}
    rows = [(name.partition('@')[0], row[0]) for name, row in section(read_config(placed('.claude/plugins/installed_plugins.json')), 'plugins').items()
            if name not in off and isinstance(row, list) and row and isinstance(row[0], dict)]
    return [(name, folder, languages(folder, row)) for name, row in rows for folder in [Path(row['installPath']) if row.get('installPath') else None]]


def servers(cwd, root, installed_plugins):
    home = Path.home()
    if AGENT == 'codex':
        return section(read_config(SKILLS.parent / 'config.toml'), 'mcp_servers')
    if AGENT == 'agy':
        return section(read_config(home / '.gemini/config/mcp_config.json'), 'mcpServers')
    config = read_config(placed('.claude/.claude.json') if os.environ.get('CLAUDE_CONFIG_DIR') else home / '.claude.json')
    files = [root / '.mcp.json', *(folder / '.mcp.json' for _, folder, _ in installed_plugins if folder)]
    return [name for found in (section(config, 'mcpServers'), section(config, 'projects', cwd.as_posix(), 'mcpServers'), section(config, 'projects', str(cwd), 'mcpServers'),
                               *(section(read_config(file), 'mcpServers') for file in files)) for name in found]


def tables():
    found = {}
    for shelf in SHELVES:
        rows = False
        for line in file_text(REPO / shelf / 'CONTEXT.md').splitlines():
            name, _, rest = line.strip('| ').partition('|')
            if not line.startswith('|') or not name.strip(' :-'):
                rows = line.startswith('|')
            elif rows:
                link = re.search(r'\]\(([^()\s]+)\)', rest)
                file = Path(os.path.normpath(REPO / shelf / link[1])) if link else None
                found.setdefault(name.strip(' `'), file if file and file.is_file() else None)
    return found


def catalog(cwd):
    home, root, found = Path.home(), git_root(cwd) or cwd, {}

    def add(name, kind, here=True, file=''):
        item = found.setdefault(name.lower(), {'name': name, 'kinds': [], 'here': here, 'file': ''})
        if here and not item['here']:
            item.update(kinds=[], here=True)
        if here == item['here'] and kind not in item['kinds']:
            item['kinds'].append(kind)
        if here and kind in ('skill', 'entry') and not item['file']:
            item['file'] = Path(file).as_posix()

    def add_skills(folder, here, before=''):
        for file in (*folder.glob('*/SKILL.md'), *folder.glob('.system/*/SKILL.md')):
            add(before + file.parent.name, 'skill', here, file)

    add_skills(SKILLS, True)
    for agent, folders in FOLDERS.items():
        for folder in folders:
            for base in dict.fromkeys((home, root, cwd)):
                add_skills(placed(folder) if base == home else base / folder, folder in FOLDERS[AGENT])
    for folder in (placed('.claude/commands'), root / '.claude/commands'):
        for file in folder.glob('**/*.md'):
            add(file.stem, 'skill', AGENT == 'claude', file)
    for name, folder, ends in (extra := plugins()):
        add(name, 'plugin')
        if ends:
            found[name.lower()]['lsp'] = ends
        if folder:
            add_skills(folder / 'skills', True, f'{name}:')
            for file in (folder / 'commands').glob('*.md'):
                add(f'{name}:{file.stem}', 'skill', True, file)
    for name in servers(cwd, root, extra):
        add(name, 'mcp')
    for folder in (home / '.local/bin', home / 'AppData/Roaming/npm', home / '.npm-global/bin'):
        for file in folder.glob('*'):
            if file.is_file():
                add(re.sub(r'(?i)\.(?:cmd|exe|ps1|bat)$', '', file.name), 'cli')
    skills = {name: item for name, item in found.items() if item['here'] and 'skill' in item['kinds']}
    for name, file in tables().items():
        if name.lower() in skills:
            continue
        add(name, 'entry', bool(file), file)
        if file and file.is_relative_to(REPO / 'mcp-servers'):
            add(name, 'server')
        if file and file.name == 'SKILL.md' and (own := skills.get(file.parent.name.lower())):
            found[name.lower()].update(file=own['file'], skill=own['name'])
        elif family := [skill['name'] for key, skill in skills.items() if key.startswith(f'{"".join(core(name))}-')]:
            found[name.lower()]['family'] = family
    return found


def untagged(text):
    kept, at, single = [], 0, set()
    for tag in TAG.finditer(text):
        if tag.start() < at or tag[1] in single:
            continue
        end = text.find(f'</{tag[1]}', tag.end())
        if end < 0:
            single.add(tag[1])
            continue
        kept.append(text[at:tag.start()])
        at = text.find('>', end) + 1 or len(text)
    return ' '.join((*kept, text[at:]))


def typed(text, dotted):
    import unicodedata
    text = UNTYPED.sub(' ', untagged(unicodedata.normalize('NFC', text).replace('／', '/')))

    def keep(token):
        word = token[0].rstrip('.:/?')
        if not FILE_NAME.search(token[0].rstrip('.:/')) or word.removeprefix('/').lower() in dotted:
            return token[0]
        if word.startswith('/') and COMMAND.fullmatch(word) and word.rpartition('.')[2].lower() not in FILE_EXT:
            return token[0]
        return ' '

    return TOKEN.sub(keep, text)


def spelled(name):
    return re.sub(r'(?:\\-|_|\\ )+', '[-_ ]*', re.escape(name))


def squash(name):
    return re.sub(r'[^\w:]|_', '', name.lower())


def core(name):
    words = WORD.findall(name.lower())
    return [word for word in words if word not in GENERIC] or words


def short_forms(name):
    words = WORD.findall(name.lower())
    parts = [part for size in range(2, len(words)) for part in combinations(words, size)]
    return {squash(name), ''.join(core(name)), *(''.join(part) for part in parts if part[0] == words[0] or len({*part} - GENERIC) > 1)}


def misspelled(word):
    return {word, *(word[:at] + word[at + 1:] for at in range(1, len(word)))}


def named(text, cwd):
    known, found = catalog(cwd), {}
    text = typed(text, {name for name, item in known.items() if '.' in name and 'entry' in item['kinds']})
    known.update({short: known[name] for short, name in ALIASES.items() if name in known})

    common, whole, short, right = {squash(name) for name in COMMON}, {}, {}, {}
    for name, item in known.items():
        whole.setdefault(squash(name), []).append(item)
    for name in (name for name in tables() if name.lower() in known):
        for form in short_forms(name):
            short.setdefault(form, []).append(known[name.lower()])
        for word in WORD.findall(name.lower()):
            if len(word) > 6 and word.isalpha():
                right.update(dict.fromkeys(misspelled(word), word))

    @cache
    def corrected(word):
        return word if not 5 < len(word) < 31 else next((right[form] for form in (word, *misspelled(word)) if form in right), word)

    def exact(count, shown, form, _):
        items = [item for item in whole.get(form, ()) if count <= len(WORD.findall(item['name'])) or len(form) > 5]
        return max(items, key=lambda item: (item['name'].lower() == shown.lower(), 'entry' in item['kinds']), default=None), form

    def loose(count, shown, _, form):
        items = short.get(form, ())
        return items[0] if len(items) == 1 else None, form

    def command(match):
        name = match[1].rstrip('.:').lower()
        if name in known or name not in BUILTIN:
            found[match.start()] = known.get(ALIASES.get(name, name)) or exact(1, name, squash(name), '')[0] or loose(1, name, '', squash(name))[0] or {'name': ALIASES.get(name, name), 'kinds': [], 'here': False, 'file': ''}
        return ' ' * len(match[0])

    text = COMMAND.sub(command, text)
    words, after = [*WORD.finditer(text)], 0
    most = max((len(WORD.findall(name)) for name in known), default=0) + 1
    edge = lambda ch: bool(ch) and (ch.isalnum() or ch in ('_', '-'))
    for at, first in enumerate(words):
        start, spans, form, fixed = first.start(), [], '', ''
        prev = text[start - 1:start]
        if start < after or prev == '-' or prev == '_' and edge(text[start - 2:start - 1] if start > 1 else ''):
            continue
        italic = prev == '_'
        for count, word in enumerate(words[at:at + most], 1):
            gap = text[words[at + count - 2].end():word.start()] if count > 1 else ''
            if count > 1 and not GAP.fullmatch(gap):
                break
            form, fixed = form + gap.strip('-_ .') + word[0].lower(), fixed + corrected(word[0].lower())
            nxt = text[word.end():word.end() + 1]
            ok = nxt == '_' and not edge(text[word.end() + 1:word.end() + 2]) if italic else nxt not in ('-', '_')
            if ok:
                spans.insert(0, (word.end(), (count, text[start:word.end()], form, fixed)))
        item, key, stop = next(((item, key, end) for end, span in spans for find in (exact, loose) for item, key in (find(*span),) if item), (None, '', 0))
        if not item:
            continue
        head, tail = start - italic, stop + italic
        after = tail
        near = re.search(r'(?i)(?<![\w-])(?:skill|tool|plugin)s?\W{1,3}$', text[max(0, head - 12):head]) or re.match(r'(?i)\W{1,3}(?:skill|tool|plugin)s?(?![\w-])', text[tail:tail + 12])
        target = {*item['kinds']} <= {'cli', 'mcp'} and TARGET.search(text[max(0, head - 40):head])
        if (not {squash(item['name']), key} & common or near) and not target:
            found[start] = item
    return [*{item['name']: item for _, item in sorted(found.items(), key=lambda pair: pair[0])}.values()]


def declared(text, name):
    import unicodedata
    return bool(re.search(rf'''(?i)chưa nạp[ \t*`_]{{0,4}}:[ \t*`'"“‘/／]{{0,8}}_{{0,2}}{spelled(name)}_{{0,2}}(?![\w-])[^\w\n,:;(–—-]*[,:;(–—-][^\w\n]*\w''', unicodedata.normalize('NFC', text)))


def same(one, other):
    one, other = one.lower(), other.lower()
    return one == other or (':' in one) != (':' in other) and one.rpartition(':')[2] == other.rpartition(':')[2]


def plain(text):
    return re.sub(r'[^a-zA-Z0-9]+', '', re.sub(r'(?m)^ *\d+(?:\t|: )', '', text)) if isinstance(text, str) else ''


def operated(item, tool, given):
    name, kinds = item['name'], {*item['kinds'], *(('plugin', 'mcp') if 'server' in item['kinds'] else ())}
    key, called = (re.sub('[^a-zA-Z0-9]', '_', word) for word in (name, tool))
    if 'plugin' in kinds and (str(given.get('skill') if tool == 'Skill' else given.get('subagent_type') if tool == 'Agent' else '').lstrip('/').startswith(f'{name}:')
                              or called.startswith((f'mcp__plugin_{key}_', f'mcp__codex_apps__{key}_', f'mcp__{key}__'))):
        return True
    if tool == 'LSP' and Path(str(given.get('filePath', ''))).suffix.lower() in item.get('lsp', ()):
        return True
    if 'mcp' in kinds and called.startswith(f'mcp__{key}_' if AGENT == 'agy' else f'mcp__{key}__'):
        return True
    return 'cli' in kinds and tool in ('Bash', 'PowerShell') and bool(re.search(
        CALL + rf'(?:\w+=\S+\s+)*(?:(?:time|timeout\s+\S+)\s+)*(?:npx(?:\.cmd)?\s+(?:-\S+\s+)*)?{re.escape(name)}(?:\.exe|\.cmd|\.ps1)?(?![\w.-])', prepared(given.get('command')), re.I))


def above(path, name):
    return next((folder for folder in (path, *path.parents) if (folder / name).exists()), None)


def project_root(path):
    root = next((root for name in ('.git', 'graphify-out', '.specify', 'README.md') if (root := above(path, name))), None)
    return None if root and Path.home().is_relative_to(root) else root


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


def absolute(raw, cwd):
    raw = re.sub(r'^/([a-zA-Z])(?=/|$)', r'\1:', raw.strip('\'"'))
    if re.match(r'/tmp(?:/|$)', raw):
        import tempfile
        raw = tempfile.gettempdir() + raw[4:]
    return Path(cwd or '.') / Path(raw).expanduser()


def resolve(raw, cwd):
    return absolute(raw, cwd).resolve()


def expand(text, known):
    return re.sub(r'\$\{?(env:)?(\w+)\}?', lambda match: known.get(match[2].upper() if match[1] else match[2], match[0]), text, flags=re.I)


def variables(command):
    known = {name: os.environ[name] for name in ('TEMP', 'TMP', 'TMPDIR', 'HOME', 'USERPROFILE') if name in os.environ}
    for match in ASSIGN.finditer(command):
        known[match[1]] = expand(match[2].strip('\'"'), known)
    return known


def scratch(path):
    import tempfile
    folders = (Path(tempfile.gettempdir()).resolve(), SETTINGS.parent / 'projects')
    return any(path.is_relative_to(folder) for folder in folders)


def language(path):
    name = path.name.lower()
    return name if name in BARE else path.suffix[1:].lower()


def is_code(path):
    return language(path) in CODE and not scratch(path)


def design_root(path):
    return project_root(path) or (path if path.is_dir() else path.parent)


def design_doc(path):
    root = design_root(path)
    found = [root / 'DESIGN.md', *sorted(root.glob('design-system/**/MASTER.md'))]
    return next((file.relative_to(root).as_posix() for file in found if file.is_file()), None)


@cache
def shared_git(root):
    try:
        folder = root / '.git'
        if not folder.exists():
            return None
        if folder.is_file():
            folder = root / folder.read_text(encoding='utf-8').removeprefix('gitdir:').strip()
            folder /= (folder / 'commondir').read_text(encoding='utf-8').strip()
        return folder.resolve()
    except (OSError, ValueError):
        return None


@cache
def checkout(folder, repo):
    if folder == repo or (found := shared_git(folder)) and found == shared_git(repo):
        return folder
    return None if folder == folder.parent else checkout(folder.parent, repo)


def in_repo(path):
    root = checkout(path.parent, REPO)
    return path.relative_to(root) if root else None


def tool_of(path):
    return next((tool for tool, (_, ends, _) in LANGUAGES.items() if language(path) in ends), None) if is_code(path) else None


def has_server(tool):
    return any(end[1:] in LANGUAGES[tool][1] for _, _, ends in plugins() for end in ends) if tool in LANGUAGES else False


def tool_run(tool, command, text):
    name = r'(?:ast-grep|sg(?=\s+(?:run|scan|-)))' if tool == 'ast-grep' else tool
    runs = re.findall(RUNNER + name + r'''(?:\.exe|\.cmd|\.ps1)?["']?(?=[\s;&|)]|$)([^\n;|&]*)''', prepared(command), re.I)
    text = text if isinstance(text, str) else ''
    if tool == 'cargo':
        runs = [re.sub(r'\s-v+\s*$', '', rest) for rest in runs if CARGO_CHECK.match(rest) and not NO_CLIPPY.search(text)]
    if all(ONLY_HELP.search(re.sub(PLAIN, 'x', rest)) for rest in runs):
        return None
    lost = rf'''(?i)\b{name}(?:\.\w+)?['"]?:? (?:(?:command )?not found|is not recognized|no such file)|no module named '?{name}\b|not the {name} command|could not choose a version of {name} to run'''
    return 'not started' if re.search(lost, text) else 'run'


def grepped(path):
    return is_code(path) and language(path) not in UNREAD


def change(old, new):
    old, new = PIECE.findall(old), PIECE.findall(new)
    start = len(os.path.commonprefix([old, new]))
    old, new = old[start:], new[start:]
    end = len(os.path.commonprefix([old[::-1], new[::-1]]))
    found = old[:len(old) - end], new[:len(new) - end]
    before, after = ([word for word in side if re.match(r'\w', word)] for side in found)
    return found if before != after else None


def upstream(path):
    shelved = any(folder.name in SHELVES and checkout(folder.parent, REPO) == folder.parent for folder in path.parents)
    name = in_repo(path) if shelved else None
    return bool(name) and len(name.parts) > 2 and name.parts[0] in SHELVES


def is_document(path):
    return (path.suffix.lower() == '.md' and not upstream(path)
            and not ((name := in_repo(path)) and UNCHECKED.match(name.as_posix()) and checkout(path.parent, REPO) == above(path, '.git')))


def own_document(root, name):
    return is_document(root / name)


def own_note(root, name):
    return language(root / name) == 'md' and (root / name).is_file()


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


def objects(root, how, head, names):
    return git(root, 'cat-file', how, given=''.join(f'{head}:{name}\n' for name in names).encode('utf-8', 'replace')) if names else b''


def structure_files(root, head, names):
    names = [name for name in names if name.lower().endswith('.md') and not upstream(root / name)]
    asked, kept = [path for name in names for path in (name, f'{name.rpartition("/")[0]}/')], READS.get((root, head), {})
    if all(path in kept for path in asked):
        known = {path for path in asked if kept[path] is not None}
    else:
        shown = objects(root, '--batch-check', head, asked)
        if shown is None:
            FACTS['git'] = 'failed'
            return []
        known = {path for path, line in zip(asked, shown.split(b'\n')) if not line.endswith(b' missing')}
    return [name for name in names if name not in known
            and (checkout(root, REPO) == root or name.rpartition('/')[2] in ROUTING or '/' in name and f'{name.rpartition("/")[0]}/' not in known)]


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
    return sha256(text.encode('utf-8', 'replace')).hexdigest()[:16]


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


def commits(root, base, state):
    names, lost, whole = dict(state[1]), False, True
    if state[0] != base['head']:
        log = git(root, 'log', '--no-merges', '--no-renames', '--format=', '--name-status', '-z', f'--since=@{base["time"] // 10**9}',
                  'HEAD' if base['head'] == '(initial)' else f'{base["head"]}..HEAD')
        lost = log is None
        parts = (log or b'').decode('utf-8', 'replace').strip('\0').split('\0')
        for kind, name in zip(parts[::2], parts[1::2]):
            names[name] = names.get(name, False) or kind.strip() == 'A'
        moved = git(root, 'diff', '--name-only', '--no-renames', '-z', base['head']) if base['head'] != '(initial)' else None
        whole = not lost and (moved is not None or base['head'] == '(initial)')
        if moved is not None:
            moved = moved.decode('utf-8', 'replace').split('\0')
            names = {name: new for name, new in names.items() if name in base['files'] or name in moved or new and name in state[1]}
    return names, lost, whole


def changed_code(root, base, state, wanted=watched):
    held = READS.get('commits', (None, None))
    names, lost, whole = found = held[1] if held[0] is state else commits(root, base, state)
    if whole:
        READS['commits'] = state, found
    changed = {'commits that git could not list': (base['time'], True)} if lost else {}
    for name, new in names.items():
        if not wanted(root, name):
            continue
        now, old = stamp(root / name), base['files'].get(name)
        if old and (old[0] == now or (text := file_text(root / name)) and old[-1] == digest(text)) or now and now[0] < base['time'] and (old or name not in state[1] and language(root / name) != 'md'):
            continue
        modified = now or next((info for parent in (root / name).parents if (info := stamp(parent))), None)
        changed[name] = max(modified[0] if modified else 0, base['time']), new or not now
    return changed


def committed(root, head, names):
    kept = READS.setdefault((root, head), {})
    fresh = [name for name in dict.fromkeys(names) if name not in kept]
    blobs = objects(root, '--batch', head, fresh)
    if blobs is None:
        return None
    for name in fresh:
        about, _, blobs = blobs.partition(b'\n')
        size, kept[name] = about.rsplit(b' ', 1)[-1], None if about.endswith(b' missing') else True
        if size.isdigit():
            text, blobs = blobs[:int(size)], blobs[int(size) + 1:]
            if b' blob ' in about:
                kept[name] = text.decode('utf-8', 'replace').replace('\r\n', '\n')
    return {name: kept[name] for name in names if isinstance(kept[name], str)}


def added_comments(session, root, base, changed):
    names = [name for name in changed if (base['files'].get(name) or [0, 0])[1] is not None][:60]
    clean = [name for name in names if name not in base['files']]
    before, after = Counter(), Counter()
    texts = committed(root, base['head'], clean)
    if texts is None:
        names = [name for name in names if name not in clean]
    for name, text in (texts or {}).items():
        before.update(digest(line) for line in comments(text, language(Path(name))).elements())
    for name in names:
        before.update((base['files'].get(name) or [0, []])[1])
        after.update(file_comments(root / name))
    return [line for line, count in after.items() if count > before[digest(line)] and not mark(session, f'comment ok|{line}').exists()]


def words(text):
    import zlib
    return [zlib.crc32(word.encode('utf-8', 'replace')) for word in PIECE.findall(CHECKBOX.sub('[]', text))]


def adds(old, new):
    rest = iter(old)
    return not all(word in rest for word in new)


def added_lines(root, base, changed):
    names = [name for name in changed if is_document(root / name) and (base['files'].get(name) or [0, 0])[1] is not None][:60]
    clean = [name for name in names if name not in base['files']]
    texts = committed(root, base['head'], clean)
    if texts is None:
        names = [name for name in names if name not in clean]
    spare, found = Counter(), {}
    for name in names:
        before = base['files'][name][1] if name in base['files'] else [words(line) for line in texts.get(name, '').splitlines()]
        after = [words(line) for line in file_text(root / name).splitlines()]
        own, new = Counter(map(tuple, before)), []
        for number, line in enumerate(map(tuple, after), 1):
            if own[line]:
                own[line] -= 1
            elif line:
                new.append((number, line))
        spare.update(own)
        if adds(*([word for line in lines for word in line] for lines in (before, after))):
            found[name] = new
    for name, new in found.items():
        found[name] = set()
        for number, line in new:
            if spare[line]:
                spare[line] -= 1
            else:
                found[name].add(number)
    return {name: numbers for name, numbers in found.items() if numbers}


def mask_prose(match):
    if target := match.groupdict().get('target'):
        start = match.start('target') - match.start()
        return match[0][:start] + re.sub(r'\S', ' ', target) + match[0][start + len(target):]
    return re.sub(r'\S', ' ', match[0])


def vietnamese(text):
    import unicodedata
    text = NOT_PROSE.sub(mask_prose, unicodedata.normalize('NFC', text))
    return {number for number, line in enumerate(text.splitlines(), 1)
            if any(word[0].islower() and VIETNAMESE.search(word) for word in WORD.findall(line))}


def lint(root, added):
    import subprocess
    names = [name for name in added if '\ufffd' not in file_text(root / name)]
    if not names:
        return []
    command = [sys.executable, '-I', '-X', 'utf8', str(SKILLS / STE / 'scripts/ste-lint.py'), '--json', '--disable', 'synonym-rotation', *names]
    try:
        done = subprocess.run(command, cwd=root, capture_output=True, timeout=time_left(20))
        found = json.loads(done.stdout)['violations']
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired):
        FACTS['linter'] = 'failed'
        return []
    return [(item['file'], item['line'], item['rule']) for item in found if item['level'] == 'advisory-free' and item['line'] in added[item['file']]]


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
    if ext in ('html', 'vue', 'svelte'):
        found = Counter()
        for match in HTML_PART.finditer(text):
            groups = match.groupdict()
            if comment := groups.get('comment'):
                comment = comment.strip()
                if not KEEP_SLASH.match(comment):
                    found[comment] += 1
            elif tag := groups.get('tag'):
                tag, attrs, body = tag.lower(), groups.get('attrs') or '', groups.get('body') or ''
                if tag == 'style':
                    found.update(comments(body, 'scss' if STYLE_LANG.search(attrs) else 'css'))
                else:
                    kind = SCRIPT_TYPE.search(attrs)
                    mime = (kind[1] or kind[2] or kind[3] or '').partition(';')[0].strip().lower() if kind else ''
                    if mime in JS_TYPES:
                        found.update(comments(body, 'js'))
        return found
    kinds = {'ps': {'ps1', 'psm1'}, 'hash': HASH - {'ps1', 'psm1', 'toml', 'rb'}, 'slash': SLASH, 'batch': BATCH}
    kind = next((kind for kind, members in kinds.items() if ext in members), ext if ext in SYNTAX else None)
    if not kind:
        return Counter()
    found = [match['comment'].strip() for match in SYNTAX[kind].finditer(text) if match['comment']]
    if ext in LANGUAGES['tsc'][1]:
        found += [line for match in SYNTAX[kind].finditer(text) if match[0][0] == '`' for code in TEMPLATE.findall(match[0]) for line in comments(code, ext).elements()]
    keep = KEEP_HASH if kind in ('hash', 'ps', 'toml', 'rb') else KEEP_SLASH
    return Counter(comment for comment in found if not keep.match(comment))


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
