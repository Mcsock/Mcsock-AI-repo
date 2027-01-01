from datetime import datetime
import json
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import claude_hooks as lean
import codex_hooks as codex
import rule_hooks as rules

HOME = (Path.home() / '.gemini/config').resolve()
rules.AGENT = 'agy'
rules.SKILLS, rules.STATE, rules.SETTINGS = HOME / 'skills', HOME / 'mcsock-hooks/state', HOME / 'hooks.json'
GROUP = 'mcsock-rules'
EXIT = rules.Pattern(r"\A(?:The tool's output was truncated [^\r\n]+\s+Here is a preview [^\r\n]+\r?\n)?"
                  r'(?:Duration: [^\r\n]+\r?\n)?Command exited with code (-?\d+)\.(?:\r?\n|\Z)')
OUTPUT_HEAD = rules.Pattern(r'\A\r?\n?Command output:\r?\n')


WATCH = '^(?:write_file|edit_file)$'
WATCH_POST = '^(?:run_command|read_file|search_web|read_url_content|call_mcp_tool|mcp_.+)$'
DELEGATED = '<run_permissions>'
STEPS = """The user's standing rules for code work. Hooks check them.
- Claude Code gave you this task and did the research. Reuse what the project already has.
- After the last code change run the targeted tests and show that they pass.
- No comments or docstrings in code. Put ponytail's `shortcut:` notes in the reply."""
READ_ONLY = rules.Pattern(r'<run_permissions>(?:(?!</run_permissions>).)*This run is read-only', re.S)


def edit_changes(raw):
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError:
            return []
    if not isinstance(raw, list):
        return []
    return [(str(item['Target']) if item.get('Target') is not None else None,
             str(item['Replacement']) if item.get('Replacement') is not None else None)
            for item in raw if isinstance(item, dict)]


def map_tool(name, args):
    if name == 'write_file' and not args.get('Append'):
        return 'Write', {'file_path': str(args.get('Path') or ''), 'content': str(args.get('Content') or '')}
    if name == 'write_file':
        return 'Edit', {'file_path': str(args.get('Path') or ''), 'old_string': '', 'new_string': str(args.get('Content') or '')}
    if name == 'edit_file' and (changes := edit_changes(args.get('Edits'))):
        return 'Edit', {'file_path': str(args.get('Path') or ''), 'old_string': '\n'.join(old or '' for old, _ in changes),
                        'new_string': '\n'.join(new or '' for _, new in changes), 'changes': changes}
    if name == 'edit_file':
        return 'Edit', {'file_path': str(args.get('Path') or ''), 'old_string': args.get('Target'), 'new_string': args.get('Replacement')}
    if name == 'run_command':
        return 'Bash', {'command': str(args.get('CommandLine') or '')}
    if name == 'read_file':
        return 'read_file', {'file_path': str(args.get('Path') or '')}
    if name in ('search_web', 'read_url_content'):
        return f'mcp__agy__{"web_search" if name == "search_web" else "navigate"}', args
    if name == 'call_mcp_tool':
        inner = args.get('Arguments') if isinstance(args.get('Arguments'), dict) else {}
        return f'mcp__{args.get("ServerName") or ""}__{args.get("ToolName") or ""}', inner
    return re.sub(r'^mcp_(?!_)', 'mcp__', name), args


def map_response(name, result, error):
    text = '' if result is None else str(result)
    if error:
        return {'isError': True, 'error': str(error), 'output': text}
    if name == 'run_command':
        match = EXIT.match(text)
        return {'exit_code': int(match[1]), 'output': OUTPUT_HEAD.sub('', text[match.end():])} if match else None
    return {'exit_code': 0, 'output': text}


def translate(raw):
    event, conv = raw.get('hookEventName') or '', raw.get('conversationId') or ''
    root = raw.get('rootConversationId') or conv
    call = raw.get('toolCall') if isinstance(raw.get('toolCall'), dict) else {}
    name, args = call.get('name') or '', call.get('args') if isinstance(call.get('args'), dict) else {}
    tool, given = map_tool(name, args)
    data = {'hook_event_name': event, 'session_id': root, 'cwd': raw.get('cwd') or '.',
            'prompt': str(raw.get('lastUserInput') or '').lstrip(), 'turn_id': rules.digest(str(raw.get('lastUserInput'))),
            'transcript_path': raw.get('transcriptPath'), 'stop_hook_active': bool(raw.get('continuationActive')),
            'tool_name': tool, 'tool_input': given, 'tool_use_id': call.get('id')}
    if conv and root and conv != root:
        data['agent_id'] = conv
    if event == 'PostToolUse':
        data['tool_response'] = map_response(name, raw.get('result'), raw.get('error'))
    return data


def translate_output(event, out):
    if not out:
        return {}
    inner = out.get('hookSpecificOutput') or {}
    if event == 'PreToolUse' and inner.get('permissionDecision') == 'deny':
        return {'decision': 'deny', 'reason': inner.get('permissionDecisionReason', '')}
    if event == 'PreToolUse' and out.get('systemMessage'):
        return {'decision': 'allow', 'reason': out['systemMessage']}
    if event in ('SessionStart', 'PreInvocation') and inner.get('additionalContext'):
        return {'injectSteps': [{'systemMessage': {'systemMessage': inner['additionalContext']}}]}
    if out.get('decision') == 'block':
        return {'decision': 'continue', 'reason': out.get('reason', '')}
    return {}


def written(row):
    found = re.match(r'[\d-]+T[\d:.]+(?:Z|[+-]\d\d:\d\d)', str(row.get('created_at')))
    return int(datetime.fromisoformat(found[0]).timestamp() + 1) * 10**9 if found else 0


def replies(data):
    log = Path(data.get('transcript_path') or '')
    return rules.once(log, read_replies) if log.is_file() else []


def read_replies(log):
    for line in log.read_text(encoding='utf-8', errors='replace').split('\n'):
        if '"PLANNER_RESPONSE"' in line:
            try:
                yield json.loads(line)
            except ValueError:
                continue


def transcript(data):
    return Path(data.get('transcript_path') or '').is_file(), [], [(written(row), str(row.get('content') or '')) for row in replies(data)]


def last_reply(data):
    for wait in (0, 0.5):
        time.sleep(wait)
        rows = [*replies(data)]
        if rows and not rows[-1].get('tool_calls'):
            return str(rows[-1].get('content') or '')


def run_type(data):
    if not data.get('agent_id'):
        kind = 'read only' if READ_ONLY.match(data['prompt']) else 'delegated' if data['prompt'].startswith(DELEGATED) else ''
        for name in ('read only', 'delegated'):
            mark = rules.mark(data['session_id'], name)
            rules.set_mark(mark) if name == kind else mark.unlink(missing_ok=True)
        return kind
    return next((name for name in ('read only', 'delegated') if rules.mark(data['session_id'], name).is_file()), '')


def prompt(data):
    session = data['session_id']
    turn = lean.load(session)
    if data.get('agent_id') or turn.get('open') and turn.get('input') == data['turn_id']:
        return
    said = lean.prompt({**data, 'prompt': data['prompt'].removeprefix(DELEGATED)})
    lean.save(session, {**lean.load(session), 'input': data['turn_id']})
    return said


def stop(raw, data, kind):
    if data.get('agent_id') or raw.get('terminationReason') != 'NO_TOOL_CALL':
        return None
    if raw.get('fullyIdle') is False:
        rules.FACTS['dropped'] = 'a subagent or command still runs'
        return None
    if kind == 'read only':
        return lean.save(data['session_id'], {**lean.load(data['session_id']), 'open': False})
    return codex.stop({**data, 'last_assistant_message': None if kind else last_reply(data)})


def handle(raw, data):
    event, kind = data['hook_event_name'], run_type(data)
    codex.seen(data)
    if kind:
        lean.items_in = lambda data: []
        lean.STEPS = STEPS
        lean.researched = lambda data, since: 'delegated'
        lean.check_links = lambda *_: None
        rules.tool_of = rules.grepped = lambda path: None
    return {'SessionStart': lambda: lean.start(data), 'PreInvocation': lambda: prompt(data), 'PreToolUse': lambda: codex.before(data),
            'PostToolUse': lambda: codex.after(data) if data['tool_response'] else None, 'Stop': lambda: stop(raw, data, kind)}[event]()


def handle_raw(raw):
    if raw.get('hookEventName') == 'PreInvocation' and raw.get('invocationNum'):
        return {}
    data = translate(raw)
    event = data['hook_event_name']
    version = rules.digest(''.join((HERE / name).read_text(encoding='utf-8') for name in ('agy_hooks.py', *codex.SCRIPTS)))
    return translate_output(event, rules.logged('agy', event, data, lambda: handle(raw, data), version))


def command_line(python, script):
    python, script = (f'"{path}"' if ' ' in path else path for path in (python.as_posix(), script.as_posix()))
    return f'{"call " if " " in python else ""}{python} -I -X utf8 {script} run'


def configure(install):
    target = HOME / 'hooks.json'
    original = target.read_bytes() if target.exists() else None
    config = json.loads(original.decode('utf-8-sig')) if original is not None else {}
    if install:
        run = {'type': 'command', 'command': command_line(Path(sys.executable), Path(__file__).resolve()), 'timeout': 30}
        config[GROUP] = {'PreToolUse': [{'matcher': WATCH, 'hooks': [run]}], 'PostToolUse': [{'matcher': WATCH_POST, 'hooks': [run]}],
                         'SessionStart': [run], 'PreInvocation': [run], 'Stop': [{**run, 'timeout': 60}]}
    else:
        config.pop(GROUP, None)
    content = (json.dumps(config, indent=2, ensure_ascii=False) + '\n').encode()
    if (not install and original is None) or content == original or (original is not None and json.loads(original.decode('utf-8-sig')) == config):
        return print('No changes')
    target.parent.mkdir(parents=True, exist_ok=True)
    if original is not None:
        backup = HOME / f'hooks.json.{time.time_ns()}.bak'
        backup.write_bytes(original)
        print('Backup:', backup)
    rules.replace_file(target, original, content)
    print('Updated:', target)


if __name__ == '__main__':
    if sys.argv[1:] == ['run']:
        codex.adopt(transcript)
        print(json.dumps(rules.answer('agy', handle_raw) or {}))
    elif sys.argv[1:] in (['install'], ['uninstall']):
        configure(sys.argv[1] == 'install')
    else:
        sys.exit('Expected install, uninstall or run')
