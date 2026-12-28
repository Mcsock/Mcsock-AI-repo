# Quickstart: Faster work on the hooks

Run each command from the root of the repo. Do no other heavy work at the same time.

1. Check one rule during a change:

   ```powershell
   python -X utf8 scripts/hook_doctor.py --only GATE-STE
   ```

   Correct result: `0 failed` in approximately 60 seconds or less. The last lines tell that a full run is still necessary.

2. Do the complete check one time before a commit:

   ```powershell
   python -X utf8 scripts/hook_doctor.py
   ```

   Correct result: `0 failed` in approximately 7 minutes. It contains the cases, the breaks, all Python tests in `scripts/` and the check of this repo.

3. Compare the earlier and the new version on the recorded sessions, as in [the research](research.md#equal-answers). Correct result: no difference.
