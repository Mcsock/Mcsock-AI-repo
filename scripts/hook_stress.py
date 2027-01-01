from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hook_doctor import *

CASES.clear()
NEEDS_SKILL = 'The hook MUST refuse an edit of a code file if the main session did not load `karpathy-guidelines` and `ponytail`'
ONLY_VERSION = 'A run that shows only the version or the help MUST NOT count.'
UPSTREAM = 'A file edit tool MUST NOT change an upstream folder.'
JSON_OUT = 'It MUST print the correct JSON for that agent, or nothing'
SPEED = 'The check before an edit MUST take less than 3 seconds when the computer does no other work'


def opened(a):
    ready(a)
    passes(a.ask_write('new.py', 'x = 1\n'))


def twin(a, sid=None):
    other = copy.copy(a)
    other.trace, other.sid = [], sid or uuid.uuid4().hex
    other.log = a.log.with_name(f'{other.sid}.jsonl')
    other.log.touch()
    other.begin()
    other.request()
    return other


def sound(a, reason=None):
    assert not a.box.problems, a.box.problems[0]
    return reason


def git_runs(a, *words):
    subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *words], cwd=a.project, env=a.box.env, check=True, capture_output=True, timeout=30)


@case(NEEDS_RESEARCH)
def gate_research_sessions_with_equal_start(a):
    opened(a)
    b = twin(a, a.sid[:8] + uuid.uuid4().hex[8:])
    refused(b.ask_write('new.py', 'x = 1\n'), 'ponytail', 'Nguồn cũ')
    opened(b)


@case(NOT_A_LOAD)
def gate_skill_failed_second_load(a):
    a.runs(f'curl.exe -fsSL {LINK}')
    a.opens(SKILLS[0])
    refused(a.ask_write('a.py', 'x = 2\n'), SKILLS[1])
    a.opens(SKILLS[1], ok=False)
    refused(a.ask_write('a.py', 'x = 2\n'), SKILLS[1])
    a.opens(SKILLS[1])
    passes(a.ask_write('a.py', 'x = 2\n'))


@case('After compaction, the session MUST load the two skills again, because they can be gone from the context.', agents=('claude', 'codex'))
def gate_skill_compact_one_reload(a):
    opened(a)
    a.start('compact')
    a.opens(SKILLS[0])
    reason = a.ask_write('a.py', 'x = 2\n')
    refused(reason, SKILLS[1])
    leaves_out(reason, SKILLS[0])
    a.opens(SKILLS[1])
    passes(a.ask_write('a.py', 'x = 2\n'))


@case(NEEDS_SKILL, agents=('claude', 'codex'))
def gate_skill_child_only(a):
    a.runs(f'curl.exe -fsSL {LINK}')
    a.opens(SKILLS[0])
    with a.inside():
        a.opens(SKILLS[1])
    refused(a.ask_write('a.py', 'x = 2\n'), SKILLS[1])
    a.opens(SKILLS[1])
    passes(a.ask_write('a.py', 'x = 2\n'))


@case(NEEDS_SKILL)
def gate_skill_two_sessions_in_one_project(a):
    opened(a)
    refused(twin(a).ask_write('new.py', 'x = 1\n'), 'ponytail', 'Nguồn cũ')
    passes(a.ask_write('new.py', 'x = 1\n'))


@case(NEEDS_TOOL, home='tools')
def gate_language_npx_local(a):
    edit = checking(a, 'tài liệu/cart view.tsx')
    a.finish(*a.shelling('npx --no-install tsc --noEmit "tài liệu/cart view.tsx"'), '', True)
    passes(a.send(edit))


@case('One use MUST be sufficient for all files of that language in the request.', home='tools')
def gate_language_ts_then_js(a):
    edit = checking(a)
    a.put('preview.mjs', 'export const price = 5\n')
    a.finish(*a.shelling('tsc --noEmit ui.ts'), '', True)
    passes(a.send(edit))
    passes(a.edits('preview.mjs', 'export const price = 5', 'export const price = 6'))


@case(ONLY_VERSION, home='tools')
def gate_language_tsc_short_version(a):
    edit = checking(a)
    a.finish(*a.shelling('tsc -v && echo done'), 'Version 5.8.3\ndone', True)
    refused(a.send(edit), 'tsc')


@case('A run that finds errors in the code MUST count.', home='tools')
def gate_language_python_module(a):
    ready(a)
    if a.box.agent == 'claude':
        a.asks('a.py', NO_LSP)
    edit = a.changing('a.py', 'x = 1', 'x = 2')
    refused(a.send(edit), 'pyright')
    a.finish(*a.shelling('py -3 -m pyright a.py'), 'a.py:1:10 - error: Type "str" is not assignable to "int"\n1 error, 0 warnings', False)
    passes(a.send(edit))


@case(ONLY_VERSION, home='tools')
def gate_language_rust_help(a):
    ready(a)
    a.put('main.rs', 'fn main() {}\n')
    edit = a.changing('main.rs', 'fn main() {}', 'fn main() { println!("ready"); }')
    a.finish(*a.shelling('cargo +stable clippy --help'), 'Checks a package to catch common mistakes.', True)
    refused(a.send(edit), 'cargo')
    a.runs('cargo +stable clippy --all-targets')
    passes(a.send(edit))


@case(NEEDS_TOOL, agents=('codex',), home='tools')
def gate_language_mixed_patch(a):
    edit = checking(a)
    a.opens(STE)
    a.knows()
    patch = a.patch('*** Update File: README.md', '@@', '-# Sample', '+# Cart', '*** Update File: a.py', '@@', '-x = 1', '+x = 2',
                    '*** Update File: ui.ts', '@@', '-export const count = 1', '+export const count = 2')
    refused(a.send(patch), 'tsc')
    a.runs('tsc --noEmit ui.ts')
    passes(a.send(edit))
    passes(a.send(patch))


@case('One edit that replaces all matches in a file is one place.', agents=('claude',), home='tools')
def gate_pattern_replace_all_and_two_files(a):
    ready(a)
    a.knows()
    a.put('cart.py', 'a = price(x)\nb = price(y)\nc = price(z)\n')
    tool, given = a.changing('cart.py', 'price(', 'cost(')
    passes(a.applies((tool, {**given, 'replace_all': True}), 'cart.py', 'a = cost(x)\nb = cost(y)\nc = cost(z)\n'))
    for name in ('order.py', 'preview.py'):
        a.put(name, f'{PRICE}\n')
    passes(a.edits('order.py', PRICE, COST))
    refused(a.edits('preview.py', PRICE, COST), 'ast-grep')


@case('The same edit sent again is the same place.', agents=('codex',), home='tools')
def gate_pattern_same_place_in_other_forms(a):
    ready(a)
    a.knows()
    for name in ('one.py', 'two.py', 'three.py'):
        a.put(name, f'{PRICE}\n')
    lines = ['@@', f'-{PRICE}', f'+{COST}']
    tool, edit = a.patch('*** Update File: ./one.py', *lines)
    passes(a.ask(tool, edit))
    passes(a.ask(tool, {'command': edit['command'].replace('\n', '\r\n')}))
    passes(a.send(a.changing('one.py', PRICE, COST)))
    passes(a.send(a.patch('*** Update File: two.py', *lines)))
    refused(a.send(a.patch('*** Update File: three.py', *lines)), 'ast-grep')


@case(UPSTREAM, agents=('codex', 'agy'), home='repo')
def guard_upstream_other_spellings(a):
    ready(a)
    passes(a.ask_write('skills/vendor/../../local.py', 'x = 2\n'))
    for name in ('skills/vendor/tool.py', 'SKILLS/Vendor/TOOL.py', 'docs/../skills/vendor/tính giá.py'):
        refused(a.ask_write(name, 'x = 2\n'), 'upstream')


@case(UPSTREAM, agents=('codex',), home='repo')
def guard_upstream_move_and_delete(a):
    ready(a)
    edit = ['@@', '-x = 1', '+x = 2']
    passes(a.send(a.patch('*** Update File: a.py', '*** Move to: local.py', *edit)))
    refused(a.send(a.patch('*** Update File: a.py', '*** Move to: skills/vendor/local.py', *edit)), 'upstream')
    refused(a.send(a.patch('*** Update File: a.py', *edit, '*** Delete File: skills/vendor/tool.py')), 'upstream')


@case('They count only with `/` before them, or with the word skill, tool or plugin next to them', home='repo')
def start_named_punctuation_and_plurals(a):
    a.request('xem qua motion cho trang')
    silent(a.heard)
    a.request('dùng các skills "motion", (ponytail) và hỏi atlas.')
    refused(a.heard, 'motion', 'ponytail', 'atlas')


@case(NOT_LOADED)
def gate_named_two_items_partial(a):
    a.request('dùng ponytail và hỏi atlas')
    refused(a.adds('data.txt', 'x\n'), 'ponytail', 'atlas')
    a.say('Chưa nạp: ponytail, không cần')
    refused(a.adds('data.txt', 'x\n'), 'ponytail', 'atlas')
    a.say('Chưa nạp: atlas, không cần')
    passes(a.adds('data.txt', 'x\n'))


@case('If a named item is not loaded and the last reply has no `Chưa nạp:` line for it, the hook MUST remind')
def stop_named_one_of_two_unloaded(a):
    a.request('dùng ponytail và hỏi atlas')
    a.opens('ponytail')
    passes(a.adds('data.txt', 'x\n'))
    said = a.end('Xong.')
    reminded(said, 'atlas')
    leaves_out(said, 'ponytail')


@case(SMALL)
def gate_ste_crlf_small_edits(a):
    (a.project / 'docs/crlf.md').write_bytes(b'# Guide\r\n\r\nOpen the file.\r\n\r\n- [ ] T001 Step\r\n')
    a.git()
    a.next()
    refused(a.edits('docs/crlf.md', 'Open the file.', 'Open the new file.'), STE)
    passes(a.edits('docs/crlf.md', '- [ ] T001 Step', '- [x] T001 Step'))
    passes(a.edits('docs/crlf.md', 'Open the file.', 'Open file.'))


@case('The linter `ste-lint.py` of that skill finds a hard violation in a changed line')
def stop_ste_moved_line_and_table(a):
    a.opens(STE)
    a.shell('docs/guide.md', FILES['docs/guide.md'].replace('Old text; it has a semicolon.\n\n', ''))
    a.append('README.md', 'Old text; it has a semicolon.')
    silent(a.end())
    a.next()
    a.append('README.md', '| Rule | Open the file; read it |')
    reminded(a.end())


@case(NEW_AT_STOP)
def stop_icm_load_committed_file(a):
    a.opens(STE)
    a.shell('docs/new.md', ENTRY, commit=True)
    silent(a.end())
    a.next()
    a.shell('new/a.md', ENTRY, commit=True)
    reminded(a.end(), ICM)


@case(UNTESTED)
def stop_test_common_runners(a):
    a.prepares()
    for number, (command, output) in enumerate((('npm test', 'Tests: 3 passed, 3 total'), ('pytest -k test_add', '2 passed in 0.04s'), ('python -m unittest', PASSED),
                                                ('go test ./...', 'ok  \texample.com/pkg\t0.12s'), ('pytest -q && git status', '3 passed in 0.05s\nnothing to commit'))):
        next_code(a, 'a.py', f'x = {number + 2}\n')
        a.finish(*a.shelling(command), output, True)
        silent(a.end())


@case(UNTESTED)
def stop_test_two_sessions_do_not_share_a_pass(a):
    b = twin(a)
    a.shell('a.py', 'x = 2\n')
    a.tested()
    b.shell('a.py', 'x = 3\n')
    reminded(b.end(), 'test')


@case(UNTESTED, JSON_OUT)
def stop_test_file_with_other_encoding(a):
    opened(a)
    (a.project / 'old.py').write_bytes('x = "tiếng Việt"\n'.encode('utf-16'))
    (a.project / 'bin.py').write_bytes(bytes(range(256)) * 20)
    reminded(sound(a, a.end()), 'test')


@case(UNTESTED, JSON_OUT)
def stop_test_git_is_busy_or_broken(a):
    opened(a)
    a.shell('a.py', 'x = 2\n')
    (a.project / '.git/index.lock').touch()
    reminded(sound(a, a.end()), 'test')
    a.end(again=True)
    (a.project / '.git/HEAD').write_text('broken\n', encoding='utf-8')
    a.request('next')
    sound(a, a.ask_write('new.py', 'x = 1\n'))
    sound(a, a.end())


@case(UNSOURCED)
def stop_source_markdown_formats(a):
    a.prepares()
    for number, said in enumerate((f'Xong.\n\n**Nguồn**: {LINK}\n**Edge case**: rỗng', f'Xong.\n\n## Nguồn\n- {LINK}\n\n## Edge cases\n- rỗng', f'Xong.\n- **Nguồn:** {LINK}\n- **Edge case:** rỗng')):
        next_code(a, 'a.py', f'x = {number + 2}\n')
        a.tested()
        silent(a.end(said))


@case('If the agent did not use its language tool in this request, the hook MUST remind', home='tools')
def stop_language_two_languages(a):
    ready(a)
    a.shell('a.py', 'x = 2\n')
    a.shell('app.ts', 'const x = 1;\n')
    a.tested()
    a.knows('a.py')
    said = a.end()
    reminded(said, 'app.ts', 'tsc')
    leaves_out(said, 'pyright')


@case(QUIET)
def stop_silent_git_moves_work_of_the_owner(a):
    git_runs(a, 'branch', 'other')
    for steps in ([['switch', 'other'], ['switch', '-']], [['stash'], ['stash', 'pop']], [['commit', '-am', 'y']]):
        a.end()
        a.end(again=True)
        if steps[0][0] == 'stash':
            a.put('a.py', 'x = 2\n')
        a.request('look at the branch')
        for words in steps:
            git_runs(a, *words)
            a.runs(f'git {" ".join(words)}')
        silent(a.end('Xong.'))


@case(JSON_OUT)
def safe_output_state_file_is_cut(a):
    opened(a)
    for text in ('', '{"open": tr'):
        held = [path for folder in (a.box.home / STORE, a.box.config.parent / 'mcsock-hooks/state') for path in folder.rglob('*')
                if path.is_file() and path.parent.name != 'log' and path.suffix != '.jsonl' and path.stat().st_size]
        assert held, 'the case is wrong: no state file'
        for path in held:
            path.write_text(text, encoding='utf-8')
        sound(a, a.ask_write('new.py', 'x = 1\n'))
        sound(a, a.stop(said=CLOSING))
        a.request(f'next {text}')


@case(JSON_OUT)
def safe_output_transcript_is_broken(a):
    opened(a)
    for extra in (b'{"timestamp": "2026-12-31T00:00', b'\n\xff\xfe\x00\x80 broken\n', b'\nnull\n[]\n"text"\n17\n', b'\n{"type": null, "payload": 3, "message": []}\n',
                  b'\n{"type": "assistant", "message": {"content": [null, 4, {"type": "tool_use"}]}}\n', b'\n{"type": "event_msg", "payload": {"type": "item_completed", "item": null}}\n'):
        with a.log.open('ab') as file:
            file.write(extra)
        passes(sound(a, a.ask_write('new.py', 'x = 1\n')))


@case(JSON_OUT)
def safe_output_special_file_names(a):
    opened(a)
    for name in ('có dấu cách/tệp mới.py', "it's/a (1) [x].py", '-dash.py', '#hash;semi&amp.py', '日本/テスト.py', 'emoji😀.py', ('d' * 60 + '/') * 3 + 'long.py'):
        passes(sound(a, a.ask_write(name, 'x = 1\n')))
        a.shell(name, 'x = 1\n')
    reminded(sound(a, a.end()), 'test')


@case('Incorrect input MUST NOT cause a refusal')
def safe_input_strange_tool_input(a):
    tool = {'claude': 'Write', 'codex': 'apply_patch', 'agy': 'write_file'}[a.box.agent]
    for given in ({}, None, [], 'x', *(dict.fromkeys(('file_path', 'Path', 'command'), value) for value in (None, 7, '', str(a.project)))):
        data = a.data('PreToolUse', toolCall={'id': 'x', 'name': tool, 'args': given}) if a.box.agent == 'agy' else a.data('PreToolUse', tool_name=tool, tool_input=given, tool_use_id='x')
        said = a.fire('PreToolUse', tool, data)
        assert not said, f'input {given!r} is refused: {said[:200]}'
        a.box.problems[:] = [text for text in a.box.problems if 'hook failed' not in text]


@case('Each run MUST have a start line and an end line in the log')
def safe_log_ten_checks_at_the_same_time(a):
    opened(a)
    before = len(a.logged())
    with ThreadPoolExecutor(10) as pool:
        said = [*pool.map(lambda number: copy.copy(a).ask_write(f'n{number}.py', 'x = 1\n'), range(10))]
    rows = a.logged()[before:]
    assert said == [None] * 10 and len(rows) == 10 and all(row.get('decision') for row in rows), f'{said}, {len(rows)} rows'


@case(HIDDEN, agents=('codex', 'agy'))
def safe_log_hides_passwords(a):
    word = 'Tr0ub4dorHorse99'
    for command in (f'mysql -u root --password={word} -e "select 1"', f'mysql -u root --password {word}', f'PGPASSWORD={word} psql -h x', f"$env:DB_PASSWORD = '{word}'", f'set DB_PASSWORD={word}&& run',
                    f'psql postgres://admin:{word}@db.example.com/x', f'curl -u admin:{word} https://example.com', f'sshpass -p {word} ssh x', f'mysql -uroot -p{word}', f'docker login -u me -p {word}',
                    f"""curl -d '{{"password": "{word}"}}' https://example.com""", f'curl "https://example.com/?api_key={word}"', f'redis-cli -a {word} ping', f'export CLIENT_SECRET="{word}"'):
        a.finish(*a.shelling(command), 'x', True)
        assert word not in log_text(a), f'the log shows the password of: {command.replace(word, "***")}'
    assert 'redis-cli -a *** ping' in log_text(a), 'the case is wrong: no command in the log'


@case('Quoted comments, file content and chat content MUST NOT go into the log')
def safe_log_no_content(a):
    marks = [f'MARK{number}{uuid.uuid4().hex[:6]}' for number in range(6)]
    a.request(f'please write {marks[0]} into the file')
    a.ask_write('new.py', f'x = "{marks[1]}"\n')
    ready(a)
    a.say(f'I will add {marks[2]}')
    a.write('new.py', f'x = "{marks[3]}"  # {marks[4]}\n')
    a.end(f'Done {marks[5]}')
    assert log_text(a).count('"end"') > 3, 'the case is wrong: no log'
    shown = [mark[:5] for mark in marks if mark in log_text(a)]
    assert not shown, f'the log contains {shown} of request, refused text, message, new text, comment and reply'


@case('If the hook cannot write the log, it MUST tell the user one time for each session', home='repo')
def safe_log_folder_is_a_file(a):
    folder = a.box.home / STORE / 'log'
    folder.rename(folder.with_name('log-kept'))
    folder.write_text('x', encoding='utf-8')
    for number in (1, 2):
        a.ask_write('new.py', 'x = 1\n')
        shown = a.trace[-1].partition('\n  -> ')[2] + ' '.join(a.box.problems)
        assert '"deny"' in shown, f'check {number} does not refuse: {shown[:300]}'
        assert ('audit misses' in shown) == (number == 1), f'check {number}: {shown[:300]}'
        a.box.problems.clear()


@case(SPEED)
def safe_speed_large_transcript(a):
    opened(a)
    with a.log.open('a', encoding='utf-8') as file:
        for number in range(3000):
            file.write(json.dumps({'timestamp': '2026-12-31T00:00:00.000Z', 'type': 'user', 'message': {'content': [{'type': 'tool_result', 'tool_use_id': f'z{number}', 'content': 'line of output\n' * 700}]}}) + '\n')
    begun = time.perf_counter()
    passes(sound(a, a.ask_write('new.py', 'x = 1\n')))
    assert time.perf_counter() - begun < 3, f'{time.perf_counter() - begun:.1f} s with a transcript of 32 MB'


@case(SPEED)
def safe_speed_large_file(a):
    opened(a)
    begun = time.perf_counter()
    passes(sound(a, a.ask_write('new.py', 'value = [1, 2, 3]\n' * 150000)))
    assert time.perf_counter() - begun < 3, f'{time.perf_counter() - begun:.1f} s for a file of 2.7 MB'


@case('Install and uninstall MUST NOT change other hooks and settings of the user')
def safe_install_unusual_settings(a):
    for number, text in enumerate(('\ufeff{\r\n  "theme": "tối",\r\n  "hooks": {}\r\n}\r\n', '{"theme": "x", // note\n "hooks": {}}', '{"theme": ', '[]')):
        box = Box(a.box.agent, a.box.home.parent / f'install-{number}')
        box.config.write_bytes(text.encode())
        with suppress(AssertionError, ValueError):
            box.setup('install')
        if number:
            assert box.config.read_bytes() == text.encode(), f'install changed settings that it cannot read: {text!r}'
        else:
            assert box.read()['theme'] == 'tối' and registered(box.read(), a.box.agent), 'the setting or the hooks are missing'


def stress(names):
    if lost := set(names) - set(CASES):
        sys.exit(f'Unknown: {", ".join(sorted(lost))}. Cases:\n' + '\n'.join(CASES))
    os.environ[FAST], begun = '1', time.perf_counter()
    jobs = sorted(((name, agent) for name in names or CASES for agent in CASES[name][2]), key=lambda job: 'speed' in job[0])
    alone = sum('speed' in name for name, _ in jobs)
    with tempfile.TemporaryDirectory(prefix='hook-stress-', ignore_cleanup_errors=True) as folder:
        homes = Homes(Path(folder).resolve(), HERE)
        run = lambda job: play(job[0], job[1], homes, print if names else None)
        with ThreadPoolExecutor(8) as pool:
            rows = [*pool.map(run, jobs[:len(jobs) - alone])]
        rows += [run(job) for job in jobs[len(jobs) - alone:]]
    while IDLE:
        IDLE.pop().kill()
    failed = defaultdict(list)
    for (name, agent), (status, _, _, detail) in zip(jobs, rows):
        if status != 'PASS':
            failed[name].append((agent, detail.partition(': ')[2].split('. Rule: ')[0]))
    for name, found in failed.items():
        print(f'FAIL {name} [{", ".join(agent for agent, _ in found)}]: {" ".join(found[0][1].split())[:200]}')
    print(f'hook stress: {len({name for name, _ in jobs}) - len(failed)} cases passed, {len(failed)} failed, {len(jobs)} runs in {time.perf_counter() - begun:.0f} s')
    return int(bool(failed))


if __name__ == '__main__':
    sys.exit(stress(sys.argv[1:]))
