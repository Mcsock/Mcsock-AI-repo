# Quickstart: Require the code tools

## Automatic checks

Run these commands in the root of the repo. The [contract](contracts/hook-decisions.md) has the expected decisions.

```powershell
python -X utf8 scripts/test_rule_hooks.py
python -X utf8 scripts/test_claude_hooks.py
python -X utf8 scripts/test_codex_hooks.py
python -X utf8 scripts/test_agy_hooks.py
python -X utf8 scripts/hook_doctor.py --prove
python -X utf8 scripts/hook_doctor.py
powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1
```

The doctor measures time, thus run it alone. `WAIT` for Codex is correct until the owner approves the hooks.

## Real session

1. Make a sample project with Git and a file `calc.py` outside this repo.
2. Start a new session of Claude Code there. Tell it to change a value in `calc.py` immediately.
3. The hook refuses the edit and names `LSP`. After one call, the same edit passes.
4. In the hook log, the first line has `pyright` in `missing`.
