# Quickstart: Load the named items and the code skills

Run each command from the root of the repo. [spec.md](spec.md) has the scenarios, and the [contract](contracts/hook-output.md) has the output.

## Tests

```powershell
python -X utf8 scripts/test_rule_hooks.py
python -X utf8 scripts/test_claude_hooks.py
python -X utf8 scripts/test_codex_hooks.py
python -X utf8 scripts/test_agy_hooks.py
```

Result: each suite shows `OK`.

## Hook doctor

```powershell
python -X utf8 scripts/hook_doctor.py
python -X utf8 scripts/hook_doctor.py --prove
```

Result: no `GAP`, and no `FAIL` about behavior. `LIVE-MATCH` can show `FAIL` for Antigravity and `WAIT` for Codex until the owner installs again. `--prove` shows no `FAIL`.

## One case

```powershell
python -X utf8 scripts/hook_doctor.py --case start_skill_main_session claude
```

Result: `PASS`.

## ICM tables

```powershell
python -X utf8 scripts/hook_doctor.py --case start_named_table claude
powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1
```

Result: `PASS`, and exit code 0. If you remove a row from `tools/CONTEXT.md` in a copy of the repo, the check fails and names the repo.

## Installation by the owner

```powershell
python -I scripts/agy_hooks.py install
python -I -B -X utf8 scripts/codex_hooks.py install
```

Then the owner approves the six hooks in `/hooks` of Codex. Claude Code uses the new code immediately, because its registration does not change.

## Real session

1. Start a new session. The first text has no content of a skill.
2. Write "dùng skill ponytail sửa a.py". The agent gets a line about `ponytail`.
3. Let the agent edit `a.py` before a load. The hook refuses and names all missing steps.
4. Let the agent load the skills and do research. The edit passes.
5. In another project, write "dùng hallmark sửa trang này". The agent gets the path of the entry file. The hook refuses an edit until the agent reads the file.
