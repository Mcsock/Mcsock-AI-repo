from functools import cache
import json
import os
from pathlib import Path
import re
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rule_hooks as rules

WATCHED = '^(Edit|Write|NotebookEdit)$'
READERS = rules.Pattern(r'^(?:Explore|Plan|web-fetch|claude-code-guide|statusline-setup)$|rescue')
LINTED = rules.Pattern(r':\d+:\d+ [a-z-]+: ')
AUTOMATIC = rules.Pattern(r'\s*<(?!cross-session|pasted_content)[a-z]')
READER = rules.Pattern(rules.CALL + r'(cat|type|sed|head|tail|rg|grep|Get-Content|gc|Select-String)(?:\.exe)?[ \t]+([^\n;|&]+)', re.I)
HTTP_STATUS = rules.Pattern(r'(?im)^HTTP(?:/[\d.]+)?[ \t]+(\d{3})\b')
LIBRARY = rules.Pattern(rules.LIBRARY.given[0] + r'|[\\/](?:(?:mini|ana)conda|miniforge)\d*[\\/](?:envs[\\/][^\\/]+[\\/])?lib[\\/]', re.I)
VARIABLE = rules.Pattern(r'\$(?:\([^(].*|\{?(?:env:)?\w+\}?)', re.I)
CLONE = rules.Pattern(rules.CALL + r'(?:gh(?:\.exe)?\s+repo\s+(?:view|clone)|git\s+clone)\s', re.I)
CLAIM = rules.Pattern(r'(?i)(?:nguồn cũ|prior source)\W{0,4}:?([^\n]+)')
SOURCE = rules.Pattern(r'''https?://[^\s)>\]`"'*]+|(?<![\w.:~@-])[\w.:~@-]*[\\/][\w.\\/:~@-]+''')
LABEL_LEAD = r'^[ \t]*(?:(?:>|#{1,6}|[-*+]|\d+\.|\|)[ \t]*){0,3}[*_`]{0,3}'
LABEL_TAIL = r'[*_`]{0,3}(?:[ \t]*\([^)\n]{1,40}\))?[*_`]{0,3}[ \t]*'
CLOSING = {'`Nguồn:` (what was reused or checked, and from where)': rules.Pattern(rf'{LABEL_LEAD}(?:nguồn(?: cũ)?|sources?){LABEL_TAIL}(?::|\||$)|\bnguồn(?: cũ)?{LABEL_TAIL}:', re.I | re.M),
           '`Edge case:` (which ones are known, and which test covers them)': rules.Pattern(rf'{LABEL_LEAD}edge[ -]?cases?{LABEL_TAIL}(?::|\||$)|\bedge[ -]?cases?{LABEL_TAIL}:', re.I | re.M)}
HOW = 'Load it with the `Skill` tool (skill: {skill})'
LIMIT = 9_500
LONGEST = 1_000
NO_SERVER = 'No LSP server available'
WHERE = ('installed library source or a repo already on this computer, Context7 or official docs, GitHub repos and issues (`gh search`), '
         'then Stack Overflow or other community sources')
STEPS = f'''The user's standing rules for code work. Hooks check them.
- Research before code: look for something to reuse and for known edge cases first. Order, stop when it is enough: this project's own code, {WHERE}. Check the license before copying code.
- Edits of code files are refused until something outside this project's own code was looked up for the request. If the request only continues earlier work, write a line `Nguồn cũ: <link or file you looked up in this session>` before the edit instead.
- Edits of existing Python, JavaScript, TypeScript, C, C++ and Rust files are refused until a language tool was used for that language in this request: the `LSP` tool, or `pyright`, `tsc`, `clangd` or `cargo check` if there is no language server. The same change in a third place needs a run of `ast-grep` first.
- After the last code change run the targeted tests. End the reply with `Nguồn:` (what was reused, from where) and `Edge case:` (which ones are known, which test covers them).
- No comments or docstrings in code. Put ponytail's `shortcut:` notes in the reply.'''


def load(session):
    try:
        return json.loads(rules.mark(session, 'turn').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def save(session, turn):
    rules.STATE.mkdir(parents=True, exist_ok=True)
    rules.mark(session, 'turn').write_text(json.dumps(turn), encoding='utf-8')


def context(event, text):
    return {'hookSpecificOutput': {'hookEventName': event, 'additionalContext': text}}


def skill_texts():
    found = {}
    for skill in rules.CODE_SKILLS:
        if rules.installed(skill):
            text = (rules.SKILLS / skill / 'SKILL.md').read_text(encoding='utf-8', errors='replace')
            found[skill] = re.sub(r'\A\ufeff?---\n.*?\n---\n', '', text, flags=re.S).strip()
    return found


def with_skills(text):
    skills = skill_texts()
    if absent := [skill for skill in rules.CODE_SKILLS if skill not in skills]:
        text += f'\n- Not installed on this computer: {", ".join(absent)}. Tell the user once.'
    if not skills:
        return text
    names = ' and '.join(skills)
    whole = f'{text}\n\nThe skills {names} are loaded below. Follow them for all code work; do not load them again.\n\n' + '\n\n'.join(skills.values())
    return whole if len(whole) <= LIMIT else f'{text}\n- Load the skills {names} before the first code edit.'


def notes(cwd):
    found, feature = [], rules.spec(cwd)
    if progress := next((folder for folder in (cwd, rules.git_root(cwd)) if folder and (folder / 'PROGRESS.md').is_file()), None):
        found.append(f'{"../" * len(cwd.relative_to(progress).parts)}PROGRESS.md holds the last checkpoint. Read its end if the next step is unclear.')
    if feature and rules.open_tasks(feature):
        found.append(rules.spec_note(feature))
    root = rules.project_root(cwd)
    if root and (root / 'graphify-out/graph.json').is_file():
        found.append('This project has a graphify graph: run `graphify query "<question>"` before broad searches.')
    if doc := rules.design_doc(cwd):
        found.append(f'{doc} holds the design rules of this project. Read it before changing how something looks.')
    return ''.join(f'\n- {note}' for note in found)


def forget(data):
    for skill in rules.CODE_SKILLS:
        rules.mark(data.get('session_id'), f'loaded|{skill}').unlink(missing_ok=True)


def start(data):
    rules.clean_state()
    if data.get('source') in ('compact', 'clear'):
        forget(data)
    skills = [skill for skill in rules.CODE_SKILLS if rules.installed(skill)]
    first = f'\n- Load the skills {" and ".join(skills)} before the first code edit, and again after a compaction. {how("<name>")}. A session without code edits does not need them.'
    return context('SessionStart', (STEPS + (first if skills else '') + notes(Path(data.get('cwd') or '.').resolve()))[:2000])


def agent(data):
    rules.FACTS['kind'] = str(data.get('agent_type'))
    if not READERS.search(str(data.get('agent_type'))):
        return context('SubagentStart', with_skills(STEPS))


def snapshot(cwd):
    begun, root = time.time_ns(), rules.git_root(Path(cwd or '.').resolve())
    state = rules.work_state(root) if root else None
    rules.FACTS['snapshot'] = 'no repo' if not root else 'new' if state else 'failed'
    files, code, documents, hashed = {}, 0, 0, 0
    for name in state[1] if state else ():
        path, watched, document = root / name, rules.watched(root, name), rules.own_document(root, name)
        code, documents = code + watched, documents + document
        info = rules.stamp(path)
        text = rules.file_text(path) if info and 0 < info[1] < 400_000 and (watched and code <= 40 or document and documents <= 200 or hashed < 200) else ''
        lines = [rules.digest(line) for line in rules.comments(text, rules.language(path)).elements()] if watched and code <= 40 else None
        if document and documents <= 200:
            lines = [rules.words(line) for line in text.splitlines()]
        hashed += bool(text)
        files[name] = [info, lines, rules.digest(text) if text else None]
    return {'root': str(root) if state else None, 'head': state[0] if state else '', 'time': begun - 20_000_000, 'files': files}


def items_in(data):
    return rules.named(str(data.get('prompt') or ''), Path(data.get('cwd') or '.').resolve())


def way(item, text):
    name, kinds = item['name'], item['kinds']
    if not item['here']:
        return f'not installed here, unless your own list of skills shows it. If you cannot start it, write the line `Chưa nạp: {name}, <reason>` now'
    if rules.AGENT == 'claude' and re.match(rf'\s*/{re.escape(name)}(?!\S)', text):
        return 'the command of the user already loads it, follow it'
    return ', or '.join(words for kind, words in (('skill', how(name, item['file'])), ('plugin', 'start a command, a skill or an agent of this plugin' + (f', or call the `LSP` tool on a file of this type: {" ".join(item["lsp"])}' if item.get('lsp') else '')),
                                                  ('entry', how(item['skill'], item['file']) if item.get('skill') else f'read all of {item["file"]} in one call, a part does not count' + (
                                                      f', or load the skill of this family that fits the step ({", ".join(item["family"])})' if item.get('family') else '')),
                                                  ('cli', f'run the command `{name}`'), ('mcp', 'call a tool of this MCP server'),
                                                  ('server', 'call a tool of the MCP server with this name')) if kind in kinds)


def told(items, text):
    if items:
        rules.FACTS['named'] = [item['name'] for item in items]
        return context('UserPromptSubmit', 'The user named these items. Start each one at the first step that needs it, not its steps by hand. If you do not start one, write the line '
                       '`Chưa nạp: <name>, <reason>` at once and in the last reply.\n' + '\n'.join(f'- {item["name"]}: {way(item, text)}.' for item in items))


def prompt(data):
    session, now, text = data.get('session_id'), time.time_ns(), str(data.get('prompt'))
    turn = load(session)
    automatic = turn and AUTOMATIC.match(text) and not rules.untagged(text).strip()
    items, before = items_in(data), turn.get('named') or []
    fresh = [item for item in items if item not in before]
    if turn.get('open') and (automatic or not turn.get('told')):
        if fresh:
            save(session, {**turn, 'named': before + fresh})
        return told(fresh, text)
    save(session, {**snapshot(data.get('cwd')), 'open': True, 'since': turn['since'] if automatic else now, 'named': before if automatic else items})
    return told(items, text)


def normal(word, cwd):
    return Path(os.path.normpath(rules.absolute(word, cwd)))


@cache
def reference(word, cwd, place=rules.resolve):
    word = word.strip('"\'')
    if not re.search(r'[\\/]', word):
        return False
    try:
        path = place(word, cwd)
    except (OSError, RuntimeError, ValueError):
        return False
    return path.name.lower() != 'skill.md' and bool(LIBRARY.search(f'{path}/') or rules.upstream(path / 'x') and (rules.upstream(path) or path.is_dir()))


def paths(reader, args):
    words = iter(rules.SHELL_WORD.findall(args))
    search = reader.lower() in ('rg', 'grep', 'select-string')
    pattern = search
    options = True
    for word in words:
        if options and search and word.startswith('-'):
            option = word.lower()
            if option == '--':
                options = False
            elif word in ('-e', '-f', '--regexp', '--file') or option == '-pattern':
                next(words, None)
                pattern = False
            elif option == '--files' or option.startswith(('--regexp=', '--file=', '-pattern:')) or word.startswith(('-e', '-f')):
                pattern = False
            elif option in ('-path', '-literalpath'):
                yield next(words, '').strip('"\'')
            elif word in ('-g', '-t', '-T', '-A', '-B', '-C', '--glob', '--type', '--exclude', '--include', '--context'):
                next(words, None)
            continue
        if pattern:
            pattern = False
            continue
        yield word.strip('"\'')


def http_error(text):
    statuses = HTTP_STATUS.findall(text) if isinstance(text, str) else []
    return bool(statuses and statuses[-1][0] in '45')


def looked_up(name, given, cwd, text):
    if not isinstance(given, dict):
        return False
    if rules.does(name, given, 'research', cwd):
        return True
    shown, folder, words = (), rules.resolve('.', cwd), [str(given.get('file_path') or given.get('path') or '')] if name in ('Read', 'Grep') else []
    if name in ('Bash', 'PowerShell'):
        command = rules.prepared(given.get('command'))
        if CLONE.search(command):
            return True
        known, named = rules.variables(command), [word for hit in READER.finditer(command) for word in paths(hit[1], hit[2])]
        words = [rules.expand(word, known) for word in named]
        if any(Path(word).name.lower() == '.venv' for word in words):
            return True
        ends = tuple(rules.plain_path(VARIABLE.split(word)[-1]) for word, full in zip(named, words) if full.startswith('$'))
        if ends and isinstance(text, str):
            shown = {word for word in SOURCE.findall(text) if len(word) <= LONGEST and rules.plain_path(word.rstrip(':')).endswith(ends)}
    return any(reference(word, cwd) for word in words) or any(reference(word, folder, normal) for word in shown)


def logs(data):
    main = Path(data.get('transcript_path') or '')
    return [main, *(main.with_suffix('') / 'subagents').glob('*.jsonl')] if main.is_file() else []


def replies(data, since):
    for log in logs(data):
        with log.open('rb') as file:
            for line in file:
                if b'"assistant"' in line and b'"text"' in line and rules.moment(line) >= since:
                    yield from (block.get('text') or '' for block in json.loads(line)['message']['content'])


def own(word, cwd):
    folder = rules.resolve('.', cwd)
    project = rules.git_root(folder) or folder
    for base in (folder, project):
        try:
            path = rules.resolve(re.sub(r'(?::\d+)+$', '', word), base)
            if path.exists() and rules.checkout(path, project) == (rules.above(path, '.git') or project) and not reference(str(path), cwd):
                return True
        except (OSError, RuntimeError, ValueError):
            pass
    return False


def claimed(text, cwd):
    folder = rules.resolve('.', cwd)
    project = re.sub(r'^(\w):', r'/?\1:?', re.escape((rules.git_root(folder) or folder).as_posix()))
    claims = [re.sub(r'(?i)file:/*(?=/\w|\w:)', '', claim.replace('\\', '/').replace('%20', ' ')) for claim in CLAIM.findall(text)]
    words = [word.partition('#')[0].rstrip('.,:/') for claim in claims for word in SOURCE.findall(re.sub(rf'(?i){project}(?:/|(?![\w.-]))', '', claim))]
    return [rules.plain_path(word) for word in words if len(word) > 5 and not own(word, cwd)]


def cited(source, text):
    return re.search(re.escape(source) + r'(?:\.git)?(?![\w-]|\.\w)', text)


def researched(data, since):
    earlier = []
    for log in logs(data):
        for name, given, cwd, _, text, when, _ in rules.finished_calls(log):
            if not http_error(text) and looked_up(str(name), given, cwd, text):
                if when >= since:
                    return 'lookup'
                earlier.append(rules.plain_path(json.dumps(given, ensure_ascii=False).replace('\\\\', '/') + text))
    sources = [source for reply in replies(data, since) for source in claimed(reply, data.get('cwd'))]
    return 'claim' if any(cited(source, text) for source in sources for text in earlier) else None


def blind(data):
    if not logs(data):
        rules.FACTS['blind'] = 'no transcript'
        return 'unknown'


def skill_of(name, given):
    return str(given.get('skill')).lstrip('/') if name == 'Skill' else ''


def loaded(data, skill):
    for log in logs(data):
        for name, given, *_ in rules.finished_calls(log):
            if rules.same(skill, skill_of(name, given)):
                return 'load'
    return blind(data)


def used(data, item, since):
    entry = Path(item['file']) if 'entry' in item['kinds'] and item['here'] and not item.get('skill') else None
    whole = rules.plain(rules.file_text(entry)) if entry else ''
    return any(any(rules.same(skill, skill_of(name, given)) for skill in (item.get('skill') or item['name'], *item.get('family', ()))) or when >= since and rules.operated(item, name, given) and not text.startswith(NO_SERVER)
               or whole and name in ('Read', 'Bash', 'PowerShell') and entry.name in str(given) and whole in rules.plain(text)
               for log in logs(data) for name, given, _, _, text, when, _ in rules.finished_calls(log))


def code_loads(data):
    return [(when, '' if name == 'compacted' else skill_of(name, given).rpartition(':')[2]) for log in logs(data)[:1]
            for name, given, *_, when, _ in rules.finished_calls(log) if name in ('Skill', 'compacted')]


def held(events, skill, when=float('inf')):
    return next((name == skill for at, name in reversed(events) if at <= when and name in ('', skill)), False)


def periods(data):
    for log in logs(data)[1:]:
        times = [when for line in log.open('rb') if (when := rules.moment(line))]
        if times:
            yield min(times), max(times) + 10**9


def research_done(data):
    session = data.get('session_id')
    since = load(session).get('since', 0)
    passed = rules.mark(session, f'researched|{since}')
    if passed.exists():
        return True
    if found := researched(data, since):
        rules.FACTS['research'] = found
        rules.set_mark(passed)
    return found


def skill_loaded(data, skill, search=True):
    passed = rules.mark(data.get('session_id'), f'loaded|{skill}')
    if passed.exists():
        return True
    if (found := loaded(data, skill) if search else False) == 'load':
        rules.set_mark(passed)
    return found


def code_skill_loaded(data, skill):
    passed = rules.mark(data.get('session_id'), f'loaded|{skill}' + (f'|{data["agent_id"]}' if data.get('agent_id') else ''))
    if passed.exists():
        return True
    if held(code_loads(data), skill):
        rules.set_mark(passed)
        return 'load'
    return blind(data)


def named_done(data):
    turn = load(data.get('session_id'))
    items = turn['named']
    passed = rules.mark(data.get('session_id'), f'named|{turn["since"]}|{len(items)}')
    if passed.exists():
        return True
    left = [item['name'] for item in items if not used(data, item, turn['since'])]
    rules.FACTS.update(named=[item['name'] for item in items], unloaded=left)
    said = [*replies(data, turn['since'])] if len(left) == len(items) else []
    if len(left) < len(items) or all(any(rules.declared(reply, name) for reply in said) for name in left):
        rules.set_mark(passed)
        return True
    return blind(data)


def tool_calls(data, tool, since):
    for log in logs(data):
        for name, given, cwd, _, text, when, ok in rules.finished_calls(log, True):
            if when < since:
                continue
            if name == 'LSP':
                path = rules.resolve(str(given.get('filePath') or ''), cwd)
                if rules.tool_of(path) == tool and path.exists():
                    yield when, 'server' if ok and not text.startswith(NO_SERVER) else 'no server'
            elif name in ('Bash', 'PowerShell') and (ok or text.startswith('Exit code')) and (ran := rules.tool_run(tool, str(given.get('command', '')), text)):
                yield when, ran


def tool_used(data, tool):
    since = load(data.get('session_id')).get('since', 0)
    passed = rules.mark(data.get('session_id'), f'tool|{since}|{tool}')
    if passed.exists():
        return True
    calls, alone = [kind for _, kind in sorted(tool_calls(data, tool, since))], not rules.has_server(tool)
    for kind in calls:
        if kind == 'server' or kind == 'run' and alone:
            rules.set_mark(passed)
            return 'use'
        alone = alone or kind == 'no server'
    import shutil
    if alone and ('not started' in calls or not shutil.which(tool)):
        rules.FACTS['absent'] = [*rules.FACTS.get('absent', []), tool]
        return 'absent'
    return blind(data)


def repeated(data, paths):
    file = rules.mark(data.get('session_id'), f'changes|{load(data.get("session_id")).get("since", 0)}')
    known = [json.loads(line) for line in rules.file_text(file).splitlines()]
    rows = [*known]
    for path, given in paths:
        if given.get('gone') or 'content' in given or not rules.grepped(path) or not path.exists():
            continue
        for old, new in given.get('changes') or [(given.get('old_string'), given.get('new_string'))]:
            found = rules.change(str(old), str(new or '')) if old is not None else None
            row = [rules.digest(json.dumps(found)), rules.digest(f'{path}|{old}')]
            if found and row not in rows:
                rows.append(row)
    fresh = rows[len(known):]
    return file, fresh, any(sum(kind == other for other, _ in rows) > 2 for kind, _ in fresh)


def adds_text(path, given):
    old, new = (rules.file_text(path), given['content']) if 'content' in given else (given.get('old_string'), given.get('new_string'))
    return rules.adds(rules.words(str(old or '')), rules.words(str(new or '')))


def skills_for(data, path, given):
    root = rules.git_root(path)
    if not root or path.suffix.lower() != '.md' or given.get('gone'):
        return []
    left = [skill for skill in rules.DOCUMENT_SKILLS if not (rules.installed(skill) and skill_loaded(data, skill, search=False) and logs(data))]
    found = [skill for skill, applies in ((rules.ICM, rules.ICM in left and rules.structure_files(root, 'HEAD', [path.relative_to(root).as_posix()])),
                                          (rules.STE, rules.STE in left and rules.is_document(path) and adds_text(path, given))) if applies]
    return found if found and rules.git(root, 'check-ignore', '-q', str(path)) is None else []


def how(skill, file=''):
    return HOW.replace('{file}', file or (rules.SKILLS / skill / 'SKILL.md').as_posix()).replace('{skill}', skill)


NOT_LOADED = (', and this session did not load the skill {skill} yet. The same call stays refused until it is loaded. '
              '{how}, follow it, then send the edit again. One load is enough for the session.')
STEPS_BEFORE = {
    'research': (
        'Research comes before code, and nothing was looked up for this request yet. The same call stays refused until it is done. '
        f'Find something to reuse and the known edge cases in {WHERE}. If this request only continues earlier work, write a line '
        '`Nguồn cũ: <link or file>` that names a source you looked up earlier in this session, not a file of this project, then send the edit again. '
        'The hook cannot see that line yet if it is in the same message as the edit. Then send the same edit again.'),
    rules.ICM: 'This `.md` file is not in the current commit, and it is a routing file, is in a new folder or is in the repo of these rules' + NOT_LOADED,
    rules.STE: 'A document must be in English that obeys ASD-STE100' + NOT_LOADED,
    **dict.fromkeys(rules.CODE_SKILLS, 'Code needs the skill {skill}, and this session did not load it, or a compaction removed it. The same call stays refused until it is loaded. '
                                       '{how}, follow it, then send the edit again.')}


def ask_tool(tool):
    language, _, command = rules.LANGUAGES[tool]
    run = f'run `{command}`. A run that finds errors also counts'
    if not rules.has_server(tool):
        return run
    return (f'call the `LSP` tool on an existing {language} file of the project, for example `findReferences` on the symbol that changes '
            f'(if the tool is not in the list, load it with `ToolSearch`). Only if that call fails, {run}')


def step_done(data, step):
    if step in rules.TOOLS:
        return tool_used(data, step)
    if step in ('research', 'named'):
        return research_done(data) if step == 'research' else named_done(data)
    return code_skill_loaded(data, step) if step in rules.CODE_SKILLS else skill_loaded(data, step)


def reason(data, step):
    if step in rules.LANGUAGES:
        return (f'This edit changes {rules.LANGUAGES[step][0]} code, and its language tool was not used in this request yet. The same call stays refused until it is: {ask_tool(step)}. '
                'Look at the uses of the code that changes, then send the edit again. One use is enough for this language in this request.')
    if step == 'ast-grep':
        return ('This is the third place with the same change in this request, and `ast-grep` was not run yet. The same call stays refused until it is. Find all places with '
                "`ast-grep run -p '<old code>' -l <language> <folder>` and read the matches. Then send the edit again, or change all places with `-r '<new code>' -U`. "
                'One run is enough for this request.')
    if step != 'named':
        return STEPS_BEFORE[step].replace('{how}', how(step)).replace('{skill}', step)
    return ('The user named items in this request, and none of them was started. The same call stays refused until one of them starts. If that is not possible, write for each one the line '
            '`Chưa nạp: <name>, <reason>`, then send the edit again.\n' + '\n'.join(f'- {item["name"]}: {way(item, "")}.' for item in load(data.get('session_id'))['named']))


def pre(data):
    given = data.get('tool_input') or {}
    return gate(data, [{**given, 'file_path': given.get('file_path') or given.get('notebook_path')}])


def gate(data, edits):
    paths = [(rules.resolve(given['file_path'], data.get('cwd')), given) for given in edits if given['file_path']]
    paths = [(path, given) for path, given in paths if not rules.upstream(path)]
    missing, needed = [], {skill for path, given in paths for skill in skills_for(data, path, given)}
    if code := [path for path, _ in paths if rules.is_code(path)]:
        rules.FACTS['code'] = code
        missing.append('research')
        if rules.AGENT == 'agy' or not data.get('agent_id'):
            needed.update(rules.CODE_SKILLS)
        missing += dict.fromkeys(tool for path, given in paths if (tool := rules.tool_of(path)) and path.exists() and not given.get('gone'))
    changes, fresh, third = repeated(data, paths)
    if third:
        missing.append('ast-grep')
    items = load(data.get('session_id')).get('named')
    if items and any(rules.git_root(path) and not rules.scratch(path) for path, _ in paths):
        missing.append('named')
    needed = [skill for skill in (*rules.CODE_SKILLS, *rules.DOCUMENT_SKILLS) if skill in needed]
    missing += [skill for skill in needed if rules.installed(skill)]
    if absent := [skill for skill in needed if skill not in missing]:
        rules.FACTS['absent'] = absent
    if missing and not logs(data):
        rules.FACTS['blind'] = 'no transcript'
        return
    for wait in (0, 0.5) if missing else ():
        time.sleep(wait)
        missing = [step for step in missing if not step_done(data, step)]
        if not missing:
            break
    if missing:
        rules.FACTS['missing'] = missing
        shown = [step for step in missing if step != 'named' or not any(item['name'] in missing and item['name'] in needed for item in items)]
        return {'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
                                       'permissionDecisionReason': '\n'.join(reason(data, step) for step in shown)}}
    for row in fresh:
        rules.STATE.mkdir(parents=True, exist_ok=True)
        rules.append(changes, row)
    if untold := [name for name in rules.FACTS.get('absent', []) if not rules.mark(data.get('session_id'), f'absent|{name}').exists()]:
        for name in untold:
            rules.set_mark(rules.mark(data.get('session_id'), f'absent|{name}'))
        listed = ' and '.join(f'the {"tool" if name in rules.TOOLS else "skill"} {name}' for name in untold)
        return {'systemMessage': f'Not installed on this computer, or it cannot start: {listed}. This edit passes without it.'}


def test_time(data, since):
    calls = [call for log in logs(data) for call in rules.finished_calls(log, True) if call[5] >= since]
    tested = 0
    for name, given, _, _, text, when, ok in sorted(calls, key=lambda call: call[5]):
        command = given.get('command', '') if name in ('Bash', 'PowerShell') else ''
        result = rules.test_result(command, text, ok) if ok or text.startswith('Exit code') else None
        if result is not None:
            tested = when if result else 0
    return tested


def check_links(root, seen):
    import subprocess
    script = rules.REPO / 'scripts/check-icm.ps1'
    try:
        done = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(script), '-Root', str(root)],
                              capture_output=True, text=True, errors='replace', timeout=rules.time_left(20))
    except (OSError, subprocess.TimeoutExpired) as error:
        return f'scripts/check-icm.ps1 could not run: {error}'
    lines = [line for line in (done.stdout + done.stderr).splitlines() if line and '[PASS]' not in line]
    known = tuple(f'{root.as_posix()}/{name}:{line}:'.lower() for name, line, _ in seen)
    left = [line for line in lines if not line.replace('\\', '/').lower().startswith(known)]
    if len(left) < len(lines) and not any(LINTED.search(line) for line in left):
        return None
    lines = left
    return 'scripts/check-icm.ps1 failed:\n' + '\n'.join(lines[-8:])[:1200] if done.returncode else None


def not_loaded(data, skill, key, what, names):
    if not names or not rules.installed(skill) or skill_loaded(data, skill):
        return {}
    return {key: f'{len(names)} {what}, but this session did not load the skill {skill}: {", ".join([*names][:5])}. {how(skill)}, then check these files against it'}


def late_code(data, code):
    skills = [skill for skill in rules.CODE_SKILLS if rules.installed(skill)]
    if not skills or blind(data):
        return {}
    events, work, now, base = code_loads(data), [*periods(data)], time.time_ns(), load(data.get('session_id'))['time']
    times = {name: now if when == base else when for name, (when, _) in code.items()}
    times = {name: when for name, when in times.items() if not any(begun <= when <= ended for begun, ended in work)}
    lacking = [skill for skill in skills if not all(held(events, skill, when) for when in times.values())]
    late = [name for name, when in times.items() if not all(held(events, skill, when) for skill in skills)]
    return {'code-skills': f'code changed without the skill {" and ".join(lacking)} in this session: {", ".join(late[:5])}. '
                           f'Load what is missing now ({how("<name>")}), then check these files against it'} if late else {}


def language_problems(data, root, code):
    names = {}
    for name in code:
        if (tool := rules.tool_of(root / name)) and (root / name).exists():
            names.setdefault(tool, []).append(name)
    left = [f'{rules.LANGUAGES[tool][0]} code changed without its language tool in this request: {", ".join(found[:5])}. Now {ask_tool(tool)}'
            for tool, found in names.items() if not tool_used(data, tool)]
    return {'language': '; '.join(left)} if left else {}


def named_problems(data, root, turn, state):
    items, said = turn.get('named') or [], data.get('last_assistant_message')
    if not items or said is None or not rules.changed_code(root, turn, state, lambda *_: True) or blind(data):
        return {}
    unloaded = [item['name'] for item in items if not used(data, item, turn['since'])]
    rules.FACTS.update(named=[item['name'] for item in items], unloaded=unloaded)
    left = [name for name in unloaded if not rules.declared(said, name)]
    return {'named': f'the user named {", ".join(left)}, but it was not started: start it now and use it, or write the line `Chưa nạp: <name>, <reason>` in the reply for each one'} if left else {}


def document_problems(data, root, turn, state):
    added = rules.added_lines(root, turn, rules.changed_code(root, turn, state, rules.own_document))
    if not added:
        return {}, []
    left = not_loaded(data, rules.STE, 'ste-load', 'documents changed', added)
    found = rules.lint(root, added) if rules.installed(rules.STE) else []
    foreign = [f'{name}:{line}' for name, lines in added.items() for line in sorted(lines & rules.vietnamese(rules.file_text(root / name)))]
    if found:
        left['ste-lint'] = (f'{len(found)} hard ASD-STE100 violations in changed lines: '
                            f'{", ".join(f"{name}:{line} {rule}" for name, line, rule in found[:5])}. Correct them')
    if foreign:
        left['ste-language'] = (f'Vietnamese text in {len(foreign)} changed lines: {", ".join(foreign[:5])}. Write documents in English. '
                                'If the user named another language for this document, say so in the reply')
    return left, found


def open_problems(data, root, turn, state):
    left, session = {}, data.get('session_id')
    code = rules.changed_code(root, turn, state)
    others = [name for name in rules.changed_code(root, turn, state, lambda root, name: not rules.watched(root, name)) if name != 'commits that git could not list']
    foreign = [name for name in others if rules.upstream(root / name)]
    rules.FACTS['files'] = [*code, *others][:60]
    notes = rules.changed_code(root, turn, state, lambda root, name: rules.language(root / name) == 'md' and not rules.upstream(root / name))
    if len(notes) <= 60:
        rules.committed(root, turn['head'], [*[name for name in code if name not in turn['files']][:60], *(path for name in notes for path in (name, f'{name.rpartition("/")[0]}/'))])
    if code:
        tested = test_time(data, turn['since']) >= max(when for when, _ in code.values())
        rules.FACTS['tested'] = tested
        if not tested:
            left['tests'] = 'no test run is seen to pass after the last code change: run the targeted tests and show their result'
        if found := rules.added_comments(session, root, turn, code):
            left['comments'] = (f'{len(found)} new comments or docstrings: {"; ".join(line[:60] for line in found[:3])}. '
                                'Remove them unless the user asked for them or the runtime needs them')
        if not researched(data, turn['since']):
            left['research'] = ('the code was changed without research: look for a reference now and correct the code, or name the earlier source '
                                'in a line `Nguồn cũ: <link or file>`')
        said = data.get('last_assistant_message')
        if lacking := [words for words, pattern in CLOSING.items() if said is not None and not pattern.search(said)]:
            left['source'] = f'the final reply lacks {" and ".join(lacking)}'
        left.update(late_code(data, code))
        left.update(language_problems(data, root, code))
    left.update(named_problems(data, root, turn, state))
    if foreign:
        left['upstream'] = (f'{len(foreign)} files changed in vendored upstream folders: {", ".join(foreign[:5])}. Undo only your own change; '
                            'leave what the user or an upstream sync did')
    made = rules.structure_files(root, turn['head'], sorted(rules.changed_code(root, turn, state, rules.own_note)))
    left.update(not_loaded(data, rules.ICM, 'icm-load', 'new structure files', made))
    documents, seen = document_problems(data, root, turn, state)
    left.update(documents)
    if rules.checkout(root, rules.REPO) == root and any(Path(name).suffix.lower() in ('.md', '.json') and name not in foreign for name in others) and (failed := check_links(root, seen)):
        left['links'] = failed
    return left, [*code][:6]


def testing(data):
    return any(isinstance(value, str) and rules.ran_tests(value) for task in data.get('background_tasks') or [] if isinstance(task, dict) for value in task.values())


def stop(data):
    session, turn = data.get('session_id'), load(data.get('session_id'))
    if not turn.get('open') and 'files' not in turn:
        if not turn:
            rules.FACTS['git'] = 'no snapshot'
        return
    closed, root = {**turn, 'open': False}, Path(turn['root']) if turn['root'] else None
    if not root:
        rules.FACTS['git'] = 'no repo'
        return save(session, closed)
    state = rules.work_state(root)
    rules.FACTS['git'] = 'ok' if state else 'failed'
    if not state:
        save(session, closed)
        return {'systemMessage': 'Rule hook: git status failed, so the changes of this turn were not checked.'}
    closed['seen'] = rules.digest(json.dumps([state[0], *([name, rules.stamp(root / name)] for name in state[1])]))
    if turn.get('seen') == closed['seen']:
        return
    left, code = open_problems(data, root, turn, state)
    rules.FACTS['left'] = [*left]
    told = turn.get('told')
    if 'tests' in left and not told and testing(data):
        rules.FACTS['dropped'] = 'tests still running'
        return
    if not left or told:
        if left:
            rules.FACTS['dropped'] = 'reminded before'
        return save(session, closed)
    save(session, {**turn, 'told': True})
    rules.FACTS['decision'] = 'reminded'
    return context('Stop', f'Checks before the turn ends{f", code changed: {chr(44).join(code)}" if code else ""}. Still open:\n'
                   + '\n'.join(f'- {text}' for text in left.values())
                   + '\nDo it now, or say in the reply why it does not apply. This reminder comes once.')


EVENTS = {'start': ('SessionStart', start, None, 20), 'agent': ('SubagentStart', agent, None, 20), 'prompt': ('UserPromptSubmit', prompt, None, 20),
          'pre': ('PreToolUse', pre, WATCHED, 20), 'stop': ('Stop', stop, None, 60)}


def mine(item):
    return any('__import__("claude_hooks")' in str(value) for value in item.get('args') or [])


def wanted():
    script, python, groups = Path(__file__).resolve().as_posix(), Path(sys.executable).as_posix(), {}
    boot = rules.BOOT.replace('"rule_hooks"', '"claude_hooks"')
    for mode, (event, _, matcher, seconds) in EVENTS.items():
        group = {'hooks': [{'type': 'command', 'command': python, 'args': ['-I', '-S', '-c', boot, script, mode], 'timeout': seconds}]}
        groups[event] = {'matcher': matcher, **group} if matcher else group
    return groups


def read_settings():
    target = rules.SETTINGS.resolve()
    original = target.read_bytes() if target.exists() else None
    return target, original, json.loads(original.decode('utf-8-sig')) if original is not None else {}


def configure(add):
    target, original, settings = read_settings()
    hooks = {}
    for event, groups in settings.pop('hooks', {}).items():
        kept = [{**group, 'hooks': [item for item in group['hooks'] if not (mine(item) or rules.ours(item))]} for group in groups]
        if kept := [group for group in kept if group['hooks']]:
            hooks[event] = kept
    for event, group in wanted().items() if add else ():
        hooks.setdefault(event, []).append(group)
    if hooks:
        settings['hooks'] = hooks
    target.parent.mkdir(parents=True, exist_ok=True)
    if original is not None:
        backup = rules.SETTINGS.with_name(f'settings.json.{time.time_ns()}.bak')
        backup.write_bytes(original)
        print(f'backup: {backup}')
    rules.replace_file(target, original, (json.dumps(settings, indent=2, ensure_ascii=False) + '\n').encode())
    print(f'{"installed in" if add else "removed from"} {rules.SETTINGS}')


def check():
    settings = read_settings()[2]
    if settings.get('disableAllHooks'):
        sys.exit(f'disableAllHooks in {rules.SETTINGS} turns every hook off')
    found = [(event, group) for event, groups in settings.get('hooks', {}).items() for group in groups
             if any(mine(item) or rules.ours(item) for item in group['hooks'])]
    if sorted(found, key=str) != sorted(wanted().items(), key=str):
        sys.exit(f'{rules.SETTINGS} runs an older or different version: run python scripts/claude_hooks.py install')
    print('the installed hooks match the source')


def main(mode):
    if mode in ('install', 'uninstall'):
        return configure(mode == 'install')
    if mode == 'check':
        return check()
    event, work = EVENTS[mode][:2]
    version = rules.digest(''.join(Path(module).read_text(encoding='utf-8') for module in (__file__, rules.__file__)))
    out = rules.answer('claude', lambda data: rules.logged('claude', event, data, lambda: work(data), version), event, version)
    if out:
        print(json.dumps(out))


if __name__ == '__main__':
    main(sys.argv[1])
