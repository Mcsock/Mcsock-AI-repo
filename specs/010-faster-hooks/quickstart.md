# Quickstart: Faster hooks

## Automatic checks

Run these commands in the root of the repo. Run the doctor alone, because it measures time.

```powershell
python -X utf8 scripts/test_rule_hooks.py
python -X utf8 scripts/test_hook_doctor.py
python -X utf8 scripts/hook_doctor.py
python -X utf8 scripts/hook_doctor.py --prove
powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1
```

`WAIT` for Codex is correct until the owner approves the hooks.

## Compare with the earlier version

1. Make a copy of the repo at the commit before this feature.
2. Run `hook_audit.py 7` of the two versions with the same log. The text is the same.
3. Play the recorded sessions with the two versions of the hooks. The decisions and the messages are the same.
4. Compare the times with [research.md](research.md).
