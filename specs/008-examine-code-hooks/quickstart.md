# Quickstart: check the corrected hooks

Run each command in the root folder of the repo.

1. Run the tests of the hooks. They can run at the same time:

   ```powershell
   python -X utf8 scripts/test_rule_hooks.py
   python -X utf8 scripts/test_claude_hooks.py
   python -X utf8 scripts/test_codex_hooks.py
   python -X utf8 scripts/test_agy_hooks.py
   ```

2. Run the doctor, alone, because it measures time: `python -X utf8 scripts/hook_doctor.py`. Then run it with `--prove`.
3. Run `python -X utf8 scripts/hook_audit.py 3`. There is no unreadable line.
4. Install the hooks for Codex again. The owner then approves the six hooks in `/hooks` of Codex.
5. In a session of Claude Code, read `tools/CONTEXT.md` and then edit a code file. The hook refuses the edit and names `research`.

The [contract](contracts/hook-decisions.md) shows the expected result of each case.
