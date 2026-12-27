import json
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import codex_hooks as codex
import rule_hooks as rules

HOME = (Path.home() / '.gemini/config').resolve()
codex.HOME = HOME
rules.SKILLS, rules.STATE, rules.SETTINGS = HOME / 'skills', HOME / 'mcsock-hooks/state', HOME / 'hooks.json'
GROUP = 'mcsock-rules'
IMAGE_EXT = {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp', '.heic', '.heif'}
EXIT = re.compile(r'\A(?:Duration: [^\r\n]+\r?\n)?Command exited with code (-?\d+)\.(?:\r?\n|\Z)')
OUTPUT_HEAD = re.compile(r'\A\r?\n?Command output:\r?\n')


def bare(pattern, start='^mcp__'):
    return pattern.pattern.removeprefix(start).rstrip('$')


DESIGN = bare(rules.DESIGN_TOOL, '__')
TOOL_TAIL = re.compile(rf'^mcp_(.+)_(take_screenshot|desktop_screenshot|js|{DESIGN})$')
SCREENSHOT = re.compile(r'^mcp__.*__(?:take|desktop)_screenshot$')
CHANGES = f'write_file|edit_file|run_command|generate_image|call_mcp_tool|mcp_(?:.*_{DESIGN}|{bare(codex.CANVA)}|{bare(codex.DRIVE)}|(?:node|cua)_repl_js)'
WATCH = f'^(?:{CHANGES}|invoke_subagent)$'
WATCH_POST = (f'^(?:{CHANGES}|read_file|search_web|read_url_content|mcp_(?:.*_(?:(?:take|desktop)_screenshot|get_slide_thumbnail)|.*canva_+(?:read_design|get_design_pages)'
              f'|{bare(codex.RESEARCH_TOOL)}|{bare(codex.BROWSE_TOOL)}))$')
READ_ONLY = re.compile(r'<run_permissions>(?:(?!</run_permissions>).)*This run is read-only', re.S)


def map_tool(name, args):
    if name == 'write_file':
        content = str(args.get('Content') or '')
        if args.get('Append'):
            return 'Edit', {'file_path': str(args.get('Path') or ''), 'old_string': '', 'new_string': content, 'content': content, 'append': True}
        return 'Write', {'file_path': str(args.get('Path') or ''), 'content': content}
    if name == 'edit_file':
        return 'Edit', {'file_path': str(args.get('Path') or ''), 'old_string': str(args.get('Target') or ''),
                        'new_string': str(args.get('Replacement') or ''), 'replace_all': True}
    if name == 'run_command':
        return 'Bash', {'command': str(args.get('CommandLine') or '')}
    if name == 'read_file':
        return 'read_file', {'file_path': str(args.get('Path') or ''), **{k: args[k] for k in ('StartLine', 'EndLine') if args.get(k) is not None}}
    if name in ('search_web', 'generate_image'):
        return ('mcp__agy__web_search' if name == 'search_web' else 'image_gen'), args
    if name == 'read_url_content':
        return 'mcp__agy__navigate', args
    if name == 'call_mcp_tool':
        inner = args.get('Arguments') if isinstance(args.get('Arguments'), dict) else {}
        return f'mcp__{args.get("ServerName") or ""}__{args.get("ToolName") or ""}', inner
    if name.startswith('mcp_') and not name.startswith('mcp__'):
        hit = TOOL_TAIL.match(name)
        return (f'mcp__{hit[1]}__{hit[2]}' if hit else 'mcp__' + name[4:]), args
    return name, args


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
            'turn_id': rules.digest(str(raw['lastUserInput'])) if raw.get('lastUserInput') else None,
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
    if event == 'SessionStart' and inner.get('additionalContext'):
        return {'injectSteps': [{'systemMessage': {'systemMessage': inner['additionalContext']}}]}
    if event == 'Stop' and out.get('decision') == 'block':
        return {'decision': 'continue', 'reason': out.get('reason', '')}
    return {}


class AgySession(codex.Session):
    READ_FIRST = 'Before retrying, use read_file for file reads. '
    READ_LAST = ''
    VIEWERS = 'read_file on an image or a screenshot'

    def __init__(self, raw, data):
        super().__init__(data)
        self.reason, prompt = raw.get('terminationReason'), str(raw.get('lastUserInput') or '').lstrip()
        if not data.get('agent_id'):
            for name, found in (('delegated', prompt.startswith('<run_permissions>')), ('read only', READ_ONLY.match(prompt))):
                if found:
                    rules.set_mark(self.flag(name))
                else:
                    self.clear(name)
        self.delegated = self.seen('delegated')
        if self.delegated:
            self.skips = frozenset(('research', 'graphify', 'design', 'repo'))

    def stop(self):
        if self.data.get('agent_id'):
            return None
        out = super().stop() if self.reason == 'NO_TOOL_CALL' and not self.seen('read only') else None
        if not out:
            self.clear('research:None')
        return out

    def hosted(self):
        return 'none'

    def research_gap(self):
        if not self.data.get('agent_id') and self.seen('research:None'):
            self.researched()
        return super().research_gap()

    def research_state(self, code, gap):
        return 'delegated' if code and self.delegated else super().research_state(code, gap)

    def start(self):
        rules.clean_state()
        lead = 'Before editing code, read karpathy-guidelines and ponytail SKILL.md with read_file.'
        notes = [lead + ('' if self.delegated else ' Before that, ' + codex.RESEARCH + '.') + ' Run tests and review the diff after editing.']
        if not self.delegated and (self.cwd / 'PROGRESS.md').is_file():
            notes.append('Read PROGRESS.md for the last checkpoint.')
        if feature := rules.spec(self.cwd):
            notes.append(rules.spec_note(feature))
        doc = rules.design_doc(self.cwd)
        if self.delegated and doc:
            notes.append(f'Read {doc} before visual edits.')
        elif not self.delegated:
            if doc or rules.design_link(self.cwd):
                notes.append('Read a design guide and project design rules before visual edits. Inspect the result.')
            if graph := rules.large(self.cwd, self.sid):
                notes.append(graph if rules.graphify_cli() else 'Graphify unavailable. Mention it once and continue.')
        return {'hookSpecificOutput': {'hookEventName': 'SessionStart', 'additionalContext': '\n'.join(notes)}}

    def after(self):
        if self.data['tool_response'] is None:
            return
        if self.data['tool_name'] == 'read_file':
            ok = codex.success(self.data.get('tool_response'))
            rules.FACTS.update(ok=ok, tested=None)
            if ok:
                given = self.data['tool_input']
                end, start = given.get('EndLine'), given.get('StartLine') or 1
                self.record_reads(given['file_path'], end is None or end - start + 1 >= 50)
                if Path(given['file_path']).suffix.lower() in IMAGE_EXT:
                    self.clear('visual')
            return
        super().after()
        if codex.success(self.data.get('tool_response')) and SCREENSHOT.search(self.data['tool_name']):
            self.clear('visual')


def handle_raw(raw):
    data = translate(raw)
    event = data['hook_event_name']
    return translate_output(event, rules.logged('agy', event, data, lambda: AgySession(raw, data).handle()))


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
                         'SessionStart': [run], 'Stop': [{**run, 'timeout': 60}]}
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
        print(json.dumps(handle_raw(json.load(sys.stdin.buffer))))
    elif sys.argv[1:] in (['install'], ['uninstall']):
        configure(sys.argv[1] == 'install')
    else:
        sys.exit('Expected install, uninstall or run')
