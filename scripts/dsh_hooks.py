import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import claude_hooks as lean
import codex_hooks as codex
import rule_hooks as rules

HOME = Path.home() / '.dsh'
rules.AGENT = 'claude'
rules.SKILLS = Path.home() / '.claude/skills'
rules.STATE = Path.home() / '.local/state/mcsock-agent/dsh'
rules.has_server = lambda tool: False
codex.adopt(lambda data: (True, [], []))
lean.HOW = 'Load it with the `skill` tool (name: {skill})'
lean.STEPS += '\n- In this harness the hooks cannot read your replies, so a `Nguồn cũ:` line does not count. Do one lookup for each request.'

EXIT = rules.Pattern(r'(?:^|\n)\[(?:exit code: (-?\d+)|timed out after \d+ms|stopped: [^\n]*|killed by signal: \w+|still running after [^\n]*)\]\s*\Z')
NAMES = {'read': 'Read', 'write': 'Write', 'edit': 'Edit', 'grep': 'Grep', 'glob': 'Glob', 'bash': 'Bash', 'pwsh': 'Bash',
         'skill': 'Skill', 'web_search': 'mcp__dsh__web_search', 'web_fetch': 'mcp__dsh__navigate'}


def translate(data):
    name = data.get('tool_name')
    if name is None:
        return data
    given = data.get('tool_input') or {}
    if name == 'apply_patch':
        given = {'command': given.get('input', '')}
    elif name == 'skill':
        given = {'skill': given.get('name', '')}
    data = {**data, 'tool_name': NAMES.get(name, name), 'tool_input': given}
    if 'tool_response' in data:
        text = str(data['tool_response'])
        status = EXIT.search(text) if data['tool_name'] == 'Bash' else None
        data['tool_response'] = {'exit_code': int(status[1] or 1) if status else 0, 'output': text, 'isError': text.startswith('Error:')}
    return data


def handle(data):
    if data['hook_event_name'] == 'PreToolUse' and data['tool_name'] not in ('Write', 'Edit', 'apply_patch'):
        return None
    if data.get('tool_name') == 'Skill' and data['hook_event_name'] == 'PostToolUse' and not data['tool_response']['isError']:
        codex.keep(data['session_id'], 'load', skill=data['tool_input']['skill'], child=data.get('agent_id') or '')
    return codex.handle(data)


def run(raw):
    data = translate(raw)
    return rules.logged('dsh', data.get('hook_event_name'), data, lambda: handle(data), HERE.name)


def command_line(python, script):
    python, script = (f'"{path}"' if ' ' in path else path for path in (python.as_posix(), script.as_posix()))
    return f'{"& " if os.name == "nt" and " " in python else ""}{python} -I -B -X utf8 {script}'


def install():
    command = command_line(Path(sys.executable), Path(__file__).resolve())
    hooks = {event: [{'hooks': [{'type': 'command', 'command': command, 'timeout': 60 if event == 'Stop' else 30}]}] for event in codex.EVENTS}
    target = HOME / 'mcsock-hooks.json'
    target.write_text(json.dumps({'hooks': hooks}, indent=2) + '\n', encoding='utf-8')
    print('Updated:', target)


if __name__ == '__main__':
    if sys.argv[1:] == ['install']:
        install()
    else:
        print(json.dumps(rules.answer('dsh', run, version=HERE.name) or {}))
