# Quickstart: Correct the defects of the stress cases

Start each command from the root of this repo. Do not run other heavy commands at the same time.

1. Run `python -X utf8 scripts/hook_stress.py`. All 39 cases pass (SC-001).
2. Run `python -X utf8 scripts/hook_doctor.py`. The result has no `FAIL` (SC-002). It includes the 35 corrected cases and their breaks (SC-001). The time is 440 seconds or less (SC-005).
3. Compare the answers of the hooks before and after for the recorded sessions. Read each difference and find its rule (SC-003).
4. Measure the check before an edit with the earlier and the new version (SC-004).
5. Install the Codex copy with `python -I -B -X utf8 scripts/codex_hooks.py install`. Then the owner approves the six hooks in `/hooks`.

The [research](research.md#results) has the measured results.
