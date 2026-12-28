# Quickstart: check the hook log

Run each command in the root folder of the repo.

1. Run the tests of the writer, the audit and the doctor:

   ```powershell
   python -X utf8 scripts/test_rule_hooks.py
   python -X utf8 scripts/test_hook_doctor.py
   ```

2. Run `python -X utf8 scripts/hook_audit.py 2`. Compare these items with the files in `~/.local/state/mcsock-agent/log/`:
   - The number after `refused` is the number of lines with `"decision": "refused"`.
   - The refusal of session `fa4fe33e` counts for `named`, `icm-architect` and `asd-ste100`.
   - NOSTART names the session `66c07e17` of Antigravity.
   - There is no LOOP and no new NOSTOP.
3. Run the message in a temporary home folder: `python -X utf8 scripts/hook_doctor.py --case safe_log_failed_write claude`. Do this also for `codex` and `agy`.
4. Run the doctor, alone: `python -X utf8 scripts/hook_doctor.py`. Then run it with `--prove`.
5. Install the hooks for Codex again. The owner then approves the six hooks in `/hooks` of Codex.

The [contract](contracts/log-and-audit.md) shows the expected text.
