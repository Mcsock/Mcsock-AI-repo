import hashlib
import json
import os
from pathlib import Path
import re
import sys
import textwrap
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rule_hooks as rules

HOME = Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex').resolve()
REPO = HERE.parent
if (HERE / 'repo.txt').is_file() and HERE.parent.name == 'mcsock-hooks':
    REPO = Path((HERE / 'repo.txt').read_text(encoding='utf-8'))
rules.REPO = REPO
rules.SKILLS = HOME / 'skills'
rules.STATE = HOME / 'mcsock-hooks/state'
rules.SETTINGS = HOME / 'config.toml'
EVENTS = ('SessionStart', 'PreToolUse', 'PostToolUse', 'Stop')
CANVA = re.compile(r'^mcp__.*canva_+(edit_design|create_design(?:_from_brand_template)?|generate_image|resize_design)$')
DRIVE = re.compile(r'^mcp__.*google_drive_+batch_(update_(?:presentation|document|spreadsheet))$')
IMAGE_GEN = re.compile(r'^image_gen\w*$')
REPL = re.compile(r'^mcp__(?:node|cua)_repl__js$')
VIEWER = re.compile(r'^mcp__.*(?:__take_screenshot|__desktop_screenshot|canva_+(?:read_design|get_design_pages)|_get_slide_thumbnail)$')
IMAGE_TYPE, IMAGE_DATA = r'"type\\*":\s*\\*"(?:input_)?image\\*"', r'"(?:data|image_url)\\*":\s*\\*"[^"\\]'
IMAGE = re.compile(f'{IMAGE_TYPE}[^{{}}]*{IMAGE_DATA}|{IMAGE_DATA}[^{{}}]*{IMAGE_TYPE}')
WATCH = '|'.join((r'^(Bash|apply_patch|mcp__.*' + rules.DESIGN_TOOL.pattern.rstrip('$') + ')$',
                  *(tool.pattern for tool in (CANVA, DRIVE, IMAGE_GEN, REPL))))
RESEARCH_TOOL = re.compile(r'^mcp__.*(?:web_run|web_?search\w*|(?:query|search)[-_]docs|get[-_]doc|github_+(?:fetch_file|search\w*)'
                           r'|search_(?:code|repositories|issues|pull_requests))$')
BROWSE_TOOL = re.compile(r'^mcp__.*(?:new_page|navigate(?:_page)?|tab_new)$')
WATCH_POST = '|'.join((WATCH, r'^(view_image|read_file|Skill)$', VIEWER.pattern, RESEARCH_TOOL.pattern, BROWSE_TOOL.pattern))
WEB_FETCH = re.compile(r'(?i)(?:^|[;&|(\n])[ \t]*(?:\$\w+\s*=\s*)?(?:Invoke-WebRequest|Invoke-RestMethod|iwr|irm)\b[^\n;|]*https?://(?!localhost|127\.)')
SEARCH_FAILED = re.compile(r"(?im)^curl: \(\d+\)|^error connecting to|^gh: |^HTTP(?:/[\d.]+)? [45]\d\d\b|: command not found\s*$"
                           r"|^(?:\x1b\[[\d;]*m)*(?:Invoke-WebRequest|Invoke-RestMethod|iwr|irm) ?: "
                           r"|\bThe term '[^'\n]+' is not recognized as|^'[^'\n]+' is not recognized as an internal")
WEB_RECORD = re.compile(r'(?i)web.?search')
HEADER = re.compile(r'^\*\*\* (Add|Update|Delete) File: (.+)$', re.M)
RG_VALUE = re.compile(r'''(?<!\S)(?:-[gtTABCm]|--(?:i?glob|type|type-not|max-count|context))\s+(?:"[^"]*"|'[^']*'|\S+)''')
QUERY = re.compile(r'(?i)(?:^|[;&|(\n])[ \t]*(?=\S)(?:\$\w+\s*=\s*)?(?:&\s+)?(?:["\x27]?[^\n;|]*[\\/])?graphify(?:\.cmd|\.exe)?["\x27]?\s+query\s+\S')
STATUS = re.compile(r'(?im)^(?:Process exited with code |Exit code:\s*)(-?\d+)\b')
NOT_READ = re.compile(r'(?ims)cannot find path .{1,400}?because it does not exist|^[^\n]*?no such file or directory')
PS_PATH = re.compile(r'''(?i)(?:^|[;|\n])[ \t]*(?:Set-Content|Add-Content|Out-File|Remove-Item|Clear-Content)\s+(?:-(?:Force|Recurse|NoNewline|Append|Verbose|Confirm:\S+|(?:Encoding|ErrorAction)\s+\w+)\s+)*(?:-(?:LiteralPath|Path|FilePath)\s+)?("[^"\n]+"|'[^'\n]+'|[^\s;|]+)''')


RESEARCH = ('research a reference first (built-in web search, Context7, gh search, official docs, or for an offline task the '
            'installed library source)')

UI_SKILL = 'skills/ui-ux-pro-max/.claude/skills/ui-ux-pro-max/SKILL.md'
STYLE_GUIDE = re.compile(r'/(?:presentations|documents|spreadsheets)/style_guidelines\.md')


def installed_skill(name):
    for root in (HOME / 'skills', HOME.parent / '.agents/skills'):
        candidate = root / name / 'SKILL.md'
        if candidate.is_file():
            return candidate
    if name == 'ponytail':
        return next((HOME / 'plugins/cache/ponytail/ponytail').glob('*/skills/ponytail/SKILL.md'), None)
    return None


def patches(command, cwd):
    lines = command.replace('\r\n', '\n')
    headers = list(HEADER.finditer(lines))
    for i, match in enumerate(headers):
        body = lines[match.end():headers[i + 1].start() if i + 1 < len(headers) else None]
        path = rules.resolve(match[2], cwd)
        move = re.search(r'^\*\*\* Move to: (.+)$', body, re.M)
        if move:
            yield path, '', '', False
            path = rules.resolve(move[1], cwd)
        old, new = ('\n'.join(line[1:] for line in body.splitlines() if line.startswith(sign)) for sign in '-+')
        yield path, old, new, match[1] == 'Add'


def search_files(text):
    words = re.findall(r'''"[^"]*"|'[^']*'|[^\s'"]+''', RG_VALUE.sub(' ', text))
    if '--files' in words:
        return ''
    return ' '.join([word for word in words if word[0] != '-'][1:])


def comment_tokens(text, ext):
    return rules.comments(textwrap.dedent(text), ext)


def look(tool, given, cwd, session):
    if match := CANVA.search(tool):
        if match[1] != 'edit_design':
            return 'other'
        return 'other' if any(not rules.DESIGN_TEXT.search(str(step.get('type'))) for step in given.get('operations') or []) else None
    if match := DRIVE.search(tool):
        return 'other' if rules.design_call(match[1], given) else None
    if IMAGE_GEN.search(tool):
        return 'other'
    if REPL.search(tool):
        code = str(given.get('code', ''))
        loaded = rules.mark(session, f'library:{tool}')
        if rules.DOC_LIB.search(code):
            rules.set_mark(loaded)
        return 'other' if loaded.is_file() and rules.DOC_STYLE.search(code) else None
    return rules.visual(tool, given, cwd)


def changes(data):
    tool, cwd = data['tool_name'], data['cwd']
    given = data.get('tool_input') or {}
    command = given.get('command', '')
    paths, looks, comments = [], set(), []
    if tool == 'apply_patch':
        for path, old, new, added in patches(command, cwd):
            paths.append(path)
            if not old and not new:
                continue
            edit = {'file_path': str(path), 'old_string': old, 'new_string': new, 'content': new}
            looks.add(rules.visual('Write' if added else 'Edit', edit, cwd))
            if data['hook_event_name'] == 'PreToolUse' and rules.is_code(path):
                ext = rules.language(path)
                comments.extend(comment_tokens(new, ext) - comment_tokens(old, ext))
    elif tool == 'Bash':
        direct, indirect = rules.writes(tool, given, cwd)
        paths = direct + indirect
        ran, known = rules.executed(command), rules.variables(command)
        for match in PS_PATH.finditer(ran):
            if not re.search(r'^[-(]|\$', rules.expand(match[1], known)):
                paths.append(rules.located(match[1], ran, match.start(), cwd, known))
        if re.search(r'\bapply_?patch\b', ran):
            for hit in re.finditer(r'(?im)^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+)$', command):
                paths.append(rules.resolve(hit[1].strip(), cwd))
        if paths or rules.DOC_LIB.search(command):
            looks.add(rules.visual(tool, given, cwd))
            comments.extend(rules.heredoc_comments(command))
    elif tool in ('Write', 'Edit'):
        paths = rules.writes(tool, given, cwd)[0]
        looks.add(rules.visual(tool, given, cwd))
        if data['hook_event_name'] == 'PreToolUse' and rules.is_code(paths[0]):
            if given.get('append'):
                before = paths[0].read_text(encoding='utf-8', errors='replace') if paths[0].is_file() else ''
                tool, given = 'Write', {'content': before + given['new_string']}
            comments.extend(rules.new_comments(tool, given, paths[0]))
    else:
        looks.add(look(tool, given, cwd, data['session_id']))
    return paths, looks - {None}, comments


def success(response):
    if response is None:
        return False
    if isinstance(response, str):
        try:
            response = json.loads(response)
        except ValueError:
            status = STATUS.search(response)
            return int(status[1]) == 0 if status else not response.lower().startswith(('error:', 'failed', 'apply_patch verification failed'))
    if isinstance(response, dict):
        if response.get('isError') or response.get('is_error') or response.get('error') or response.get('success') is False:
            return False
        if response.get('session_id') and response.get('exit_code') is None:
            return False
        for obj in (response, response.get('metadata') or {}):
            if isinstance(obj, dict) and 'exit_code' in obj:
                return obj['exit_code'] == 0
        if isinstance(response.get('output'), str):
            status = STATUS.search(response['output'])
            return not status or int(status[1]) == 0
    if isinstance(response, list):
        return all(success(item['text']) for item in response if isinstance(item, dict) and 'text' in item)
    return True


def hosted_search(log, turn):
    try:
        return scan_searches(log, turn) if isinstance(log, str) and Path(log).is_file() else 'unknown'
    except OSError:
        return 'unknown'


def scan_searches(log, turn):
    known, session, odd = False, False, False
    with open(log, 'rb') as file:
        for line in file:
            if b'"session_meta"' not in line and not (b'web' in (low := line.lower()) and re.search(rb'web.?search', low)):
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            data = row.get('payload') if isinstance(row, dict) else None
            if not isinstance(data, dict):
                continue
            known = known or row.get('type') == 'session_meta'
            item = data.get('item') if isinstance(data.get('item'), dict) else {}
            if not WEB_RECORD.search(f'{data.get("type")} {data.get("kind")} {item.get("type")} {item.get("kind")}'):
                continue
            if data.get('type') == 'item_started':
                continue
            exact = data.get('type') == 'item_completed' and item.get('type') == 'Extension' and item.get('kind') == 'web.search'
            if not exact or not isinstance(item.get('results'), list):
                odd = True
            elif item['results']:
                if data.get('turn_id') == turn:
                    return 'turn'
                session = True
    return 'session' if session else 'none' if known and not odd else 'unknown'


def output_text(response):
    if isinstance(response, dict):
        response = response.get('output')
    if isinstance(response, list):
        return '\n'.join(str(item.get('text', '')) for item in response if isinstance(item, dict))
    return response if isinstance(response, str) else ''


class Session:
    READ_FIRST = 'Before retrying, use Get-Content or cat for file reads. '
    READ_LAST = ' Check that PostToolUse is trusted in /hooks if reads are not recorded.'
    VIEWERS = 'view_image or a screenshot'
    skips = frozenset()

    def __init__(self, data):
        self.data = data
        self.sid = data['session_id']
        self.cwd = Path(data['cwd']).resolve()
        self.root = rules.project_root(self.cwd) or self.cwd
        self.turn = data.get('turn_id')

    def flag(self, name):
        return rules.mark(self.sid, name)

    def seen(self, name):
        return self.flag(name).is_file()

    def save(self, name):
        marks = rules.FACTS.setdefault('marks', [])
        if (short := re.split(r'[:|]', name)[0]) not in marks:
            marks.append(short)
        rules.set_mark(self.flag(name))

    def clear(self, *names):
        for name in names:
            self.flag(name).unlink(missing_ok=True)

    def start(self):
        rules.clean_state()
        source = self.data.get('source')
        if source in ('compact', 'clear', 'fork', 'startup'):
            self.clear(*rules.CODE_SKILLS, 'design', 'ui-ux-pro-max', 'icm-architect')
        notes = ['Before editing code, read karpathy-guidelines and ponytail SKILL.md with Get-Content or cat, again after compaction. Before that, ' + RESEARCH + '. Run tests and review the diff after editing.']
        if source in ('compact', 'resume', 'fork') and (self.cwd / 'PROGRESS.md').is_file():
            notes.append('Read PROGRESS.md for the last checkpoint.')
        if feature := rules.spec(self.cwd):
            notes.append(rules.spec_note(feature))
        if rules.design_doc(self.cwd) or rules.design_link(self.cwd):
            notes.append('Read a design guide and project design rules before visual edits. Inspect the result.')
        if graph := rules.large(self.cwd, self.sid):
            notes.append(graph if rules.graphify_cli() else 'Graphify unavailable. Mention it once and continue.')
        return {'hookSpecificOutput': {'hookEventName': 'SessionStart', 'additionalContext': '\n'.join(notes)}}

    def researched(self):
        self.save('research')
        self.save(f'research:{self.turn}')

    def hosted(self):
        return hosted_search(self.data.get('transcript_path'), self.turn)

    def research_gap(self):
        if self.seen(f'research:{self.turn}'):
            return None
        asked = self.seen(f'asked:{self.turn}')
        if (self.seen('research') or self.seen('coded')) and (asked or self.data.get('agent_id')):
            return None
        found = self.hosted()
        if found == 'turn':
            return self.researched()
        if found == 'session':
            self.save('research')
        if self.seen('research') or self.seen('coded'):
            return None if self.data.get('agent_id') else 'later'
        return found if found == 'none' or not asked else None

    def research_state(self, code, gap):
        if not code:
            return 'not needed'
        return gap or ('seen' if self.seen(f'research:{self.turn}') else 'child' if self.data.get('agent_id') else 'retry')

    def before(self):
        paths, looks, comments = changes(self.data)
        missing = []
        direct, guessed = rules.writes(self.data['tool_name'], self.data.get('tool_input') or {}, self.cwd)
        named = set(guessed) - set(direct)
        for path in paths:
            parts = path.relative_to(rules.REPO).parts if path.is_relative_to(rules.REPO) else ()
            if path not in named and len(parts) >= 2 and parts[0].lower() in rules.SHELVES and (len(parts) > 2 or path.is_dir()):
                rules.FACTS['rule'] = 'upstream'
                return 'Vendored upstream files are read-only. Use the upstream sync workflow.'
            if path.name == 'CONTEXT.md' and not path.exists() and not self.seen('icm-architect'):
                missing.append('read icm-architect/SKILL.md')
        code = next((path for path in paths if rules.is_code(path)), None)
        gap = self.research_gap() if code and 'research' not in self.skips else None
        if code or looks:
            rules.FACTS.update(code=[path for path in paths if rules.is_code(path) and path not in named],
                               guess=[path for path in paths if rules.is_code(path) and path in named], look=sorted(looks),
                               research=self.research_state(code, gap))
        if code:
            for name in rules.CODE_SKILLS:
                if not self.seen(name) and (skill := installed_skill(name)):
                    missing.append(f'read {skill.as_posix()}')
            if feature := rules.spec(code):
                if (feature / 'spec.md').is_file() and not self.seen(f'spec:{feature}'):
                    missing.append(f'read {(feature / "spec.md").as_posix()}')
            if 'graphify' not in self.skips and not self.seen(f'graph:{self.root}'):
                if (graph := rules.large(code, self.sid)) and rules.graphify_cli():
                    missing.append(graph)
        if gap == 'none':
            missing.append(RESEARCH)
        if looks:
            guide = 'design' not in self.skips
            if guide and 'ui' in looks and not self.seen('ui-ux-pro-max'):
                missing.append(f'read {(REPO / UI_SKILL).as_posix()}')
            elif guide and not self.seen('design'):
                missing.append(f'read {(REPO / rules.CRAFT).as_posix()} or a design SKILL.md')
            doc = rules.design_doc(self.cwd)
            if doc and not self.seen(f'doc:{self.root / doc}'):
                missing.append(f'read {doc}')
        if missing:
            rules.FACTS.update(rule='steps', missing=[text[:120] for text in missing])
            return self.READ_FIRST + '. '.join(dict.fromkeys(missing)) + '.' + self.READ_LAST
        if gap:
            rules.FACTS['rule'] = 'request'
            self.save(f'asked:{self.turn}')
            if gap == 'later':
                return f'This is a new request and nothing was researched for it yet. If it is a new task, {RESEARCH}. If it continues the same task, retry unchanged.'
            return f'No research was seen for this task. If there was none, {RESEARCH}. If you already searched, retry unchanged.'
        if code and comments:
            key = 'comment:' + json.dumps(self.data['tool_input'], sort_keys=True)
            if self.seen(key):
                for line in comments:
                    self.save(f'comment ok|{line}')
            else:
                self.save(key)
                rules.FACTS.update(rule='comments', comments=len(comments))
                return 'Remove new comments or docstrings. Retry unchanged only for explicit user requests, required directives or false positives.'

    def record_reads(self, text, whole=True):
        text = text.replace('\\', '/').lower()
        words = text.split()
        if '--files' not in words and any(rules.LIBRARY.search('/' + word) for word in words if word[0] not in '!-'):
            self.researched()
        for name in (*rules.CODE_SKILLS, 'icm-architect', *rules.DESIGN_SKILLS):
            if whole and re.search(rf'(?<![\w-]){re.escape(name)}/skill\.md\b', text):
                self.save(name)
                if name in rules.DESIGN_SKILLS:
                    self.save('design')
        if rules.DESIGN_GUIDE.search(text) or STYLE_GUIDE.search(text) or rules.CRAFT in text:
            self.save('design')
        if 'spec.md' in text and (feature := rules.spec(self.cwd)):
            root = rules.above(feature, '.specify') or feature.parent
            if rules.names_file(text, root.as_posix(), (feature / 'spec.md').relative_to(root).as_posix()) or feature == self.cwd:
                self.save(f'spec:{feature}')
        if 'design.md' in text or 'master.md' in text:
            doc = rules.design_doc(self.cwd)
            if doc and rules.names_file(text, self.root.as_posix(), doc):
                self.save(f'doc:{self.root / doc}')

    def after(self):
        tool = self.data['tool_name']
        given = self.data.get('tool_input') or {}
        output = output_text(self.data.get('tool_response'))
        ok = success(self.data.get('tool_response'))
        tested = rules.test_result(given.get('command', ''), output, ok) if tool == 'Bash' else None
        if tested is False:
            self.clear('tested')
        rules.FACTS.update(ok=ok, tested=tested)
        if not ok:
            return
        paths, looks, _ = changes(self.data)
        rules.FACTS['code'] = [path for path in paths if rules.is_code(path)]
        if any(rules.is_code(path) for path in paths):
            self.save('edited')
            self.save('coded')
            root = rules.git_root(self.cwd)
            if root and any(rules.is_code(path) and not path.is_relative_to(root) for path in paths):
                self.save('outside')
            self.clear('tested', 'diff')
            if feature := rules.spec(self.cwd):
                self.save(f'edited|{feature}')
        if looks:
            self.save('visual')
        shows = any(kind.search(tool) for kind in (VIEWER, CANVA, IMAGE_GEN, REPL))
        if tool == 'view_image' or shows and IMAGE.search(json.dumps(self.data.get('tool_response'))):
            self.clear('visual')
        if tool == 'Bash':
            command = given.get('command', '')
            hits = list(rules.READ.finditer(command))
            absent = hits and re.sub(r'\s*\n[\s|]*', '', '\0'.join(NOT_READ.findall(output))).replace('\\', '/').lower()
            for hit in hits:
                given_words = search_files(hit[1]) if re.match(r'\W*rg\s', hit[0], re.I) else hit[1]
                words = re.findall(r'''[^\s'",]+''', given_words.replace('\\', '/').lower())
                rest = command[hit.start(1):].split('\n')[0].split(';')[0].split('&&')[0]
                self.record_reads(' '.join(word for word in words if '/'.join(word.split('/')[-2:]) not in absent),
                                  not rules.FEW_LINES.search(hit[0] + rest))
            if QUERY.search(command) and not SEARCH_FAILED.search(output):
                self.save(f'graph:{self.root}')
            rules.FACTS['diff'] = rules.diff_files(command, output)
            for name in rules.FACTS['diff']:
                self.save('diff')
                self.save(f'viewed|{name}')
            if tested:
                self.save('tested')
            if (WEB_FETCH.search(command) or rules.does('Bash', given, 'research')) and not SEARCH_FAILED.search(output):
                self.researched()
        elif RESEARCH_TOOL.search(tool) or BROWSE_TOOL.search(tool) and rules.outside(given):
            self.researched()
        elif tool == 'read_file':
            self.record_reads(str(given.get('path') or given.get('file_path') or ''))
        elif tool == 'Skill':
            self.record_reads(str(given.get('skill', '')).split(':')[-1] + '/SKILL.md')

    def stop(self):
        root = rules.git_root(self.cwd)
        state = rules.known_state(self.sid, root)
        problems = []
        if state:
            problems = rules.check_code(self.sid, root, state, self.when('tested'), lambda name: self.when(f'viewed|{name}'),
                                        self.skipped, self.when('outside'))
            self.clear('edited', 'outside')
        again = self.data.get('stop_hook_active')
        if 'repo' not in self.skips:
            problems += rules.repo_problems(self.data, state if root == rules.REPO else None, again)
        if again:
            return self.block(problems)
        problems += rules.stale_tasks(self.data)
        if self.seen('edited'):
            if not self.seen('tested'):
                problems.append('Run targeted tests and show that they pass.')
            self.clear('edited')
        if self.seen('visual'):
            if 'design' not in self.skips:
                problems.append(f'View an image of the rendered design ({self.VIEWERS}).')
            self.clear('visual')
        return self.block(problems)

    def when(self, name):
        found = rules.stamp(self.flag(name))
        return found[0] if found else 0

    def skipped(self):
        left = [f'read {skill}/SKILL.md' for skill in rules.CODE_SKILLS if not self.seen(skill) and installed_skill(skill)]
        return left + ([] if 'research' in self.skips or self.seen('research') or self.research_gap() != 'none' else ['research a reference'])

    def block(self, problems):
        if problems:
            return {'decision': 'block', 'reason': ' '.join(problems) + ' Explain any check that does not apply or cannot run.'}

    def handle(self):
        event = self.data['hook_event_name']
        if event == 'PreToolUse':
            reason = self.before()
            if reason:
                return {'hookSpecificOutput': {'hookEventName': event, 'permissionDecision': 'deny', 'permissionDecisionReason': reason}}
            tool, command = self.data['tool_name'], (self.data.get('tool_input') or {}).get('command', '')
            if tool in ('apply_patch', 'Write', 'Edit') or tool == 'Bash' and not rules.harmless(command):
                rules.FACTS['may_change'] = True
                rules.keep_base(self.sid, self.cwd)
        elif event == 'PostToolUse':
            self.after()
        elif event == 'SessionStart':
            return self.start()
        elif event == 'Stop':
            return self.stop()


def configure(install):
    target = HOME / 'hooks.json'
    original = target.read_bytes() if target.exists() else None
    config = json.loads(original) if original is not None else {}
    hooks = config.setdefault('hooks', {})
    group_command = ''
    if install:
        import py_compile
        files = {name: (HERE / name).read_bytes() for name in ('codex_hooks.py', 'rule_hooks.py')}
        files['repo.txt'] = str(REPO).encode()
        version = hashlib.sha256(b'\0'.join(files.values())).hexdigest()[:16]
        folder = HOME / 'mcsock-hooks' / version
        folder.mkdir(parents=True, exist_ok=True)
        for name, content in files.items():
            path = folder / name
            if path.exists():
                if path.read_bytes() != content:
                    raise ValueError(f'Unexpected file at {path}')
            else:
                path.write_bytes(content)
        py_compile.compile(str(folder / 'rule_hooks.py'))
        python = Path(sys.executable).as_posix()
        executable = f'"{python}"' if ' ' in python else python
        group_command = f'{executable} -I -B -X utf8 "{(folder / "codex_hooks.py").as_posix()}" run'
    for event in EVENTS:
        groups = hooks.get(event, [])
        for group in list(groups):
            items = group['hooks']
            kept = [item for item in items if not re.search(r'/mcsock-hooks/[0-9a-f]{16}/codex_hooks\.py" run$', item.get('command', ''))]
            if len(kept) != len(items):
                if kept:
                    group['hooks'] = kept
                else:
                    groups.remove(group)
        if install:
            group = {'hooks': [{'type': 'command', 'command': group_command, 'timeout': 60 if event == 'Stop' else 30}]}
            if event in ('PreToolUse', 'PostToolUse'):
                group['matcher'] = WATCH_POST if event == 'PostToolUse' else WATCH
            groups.append(group)
        if groups:
            hooks[event] = groups
        else:
            hooks.pop(event, None)
    if not install and original is None:
        return
    content = (json.dumps(config, indent=2, ensure_ascii=False) + '\n').encode()
    if content == original or not install and json.loads(original) == config:
        print('No changes')
        return
    if original is not None:
        backup = HOME / f'hooks.json.{time.time_ns()}.bak'
        backup.write_bytes(original)
        print('Backup:', backup)
    rules.replace_file(target, original, content)
    print('Updated:', target)
    if install:
        print('Review SessionStart, PreToolUse, PostToolUse and Stop with /hooks in Codex.')


if __name__ == '__main__':
    if sys.argv[1:] == ['run']:
        print(json.dumps(rules.answer('codex', lambda given: rules.logged('codex', given.get('hook_event_name'), given, lambda: Session(given).handle(), HERE.name), version=HERE.name) or {}))
    elif sys.argv[1:] in (['install'], ['uninstall']):
        configure(sys.argv[1] == 'install')
    else:
        sys.exit('Expected install, uninstall or run')
