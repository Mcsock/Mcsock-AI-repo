# Sync list for Codex and agy

> Stopped: Claude changed to the [lean set of 15 codes](../../_shared/hook-lean-design.md). Codex and agy changed to that set on 2026-12-27. Thus this list is only for reference.

Status on 2026-12-27. "At installation" means that the code is already in `scripts/rule_hooks.py`. Codex gets it after `python -I -B -X utf8 scripts/codex_hooks.py install` and the approval of the owner in `/hooks`.

| Changed behavior | Code | Claude | Codex | agy |
|---|---|---|---|---|
| Examine only code file names in the script or on its start line | PASS-RUN | Yes | At installation | Yes |
| Slide code in a string does not need the design guide | GATE-DESIGN, STOP-LOOK | Yes | At installation | Yes |
| Parallel tests pass only with all suites | PROOF-TEST | Yes | At installation | Yes |
| Remind about `tasks.md` also if a script changed code | STOP-TASKS | Yes | At installation | Yes |
| Read `spec.md` and `tasks.md` | GATE-SPEC | Yes | No, code necessary | No, code necessary |
| Read the feature documents again after compaction | GATE-COMPACT | Yes | No, code necessary | Does not apply, agy has no compaction event |
| Put research for a new request in the one refusal | GATE-ONCE | Yes | No, code necessary | No, code necessary |
| Ignore comments in files from a setup command | STOP-HIDDEN | Yes | No, code necessary | No, code necessary |
| An item for the owner is `WAIT`, not `FAIL` | LIVE-MATCH, LIVE-TRUST | Does not apply | Yes, in the doctor | Does not apply |

## Work for the sync

1. Write the four "No" behaviors in `scripts/codex_hooks.py`. agy inherits them from there.
2. Remove the related lines from the exception table of the constitution. Remove the branches for Claude only from `scripts/hook_doctor.py`.
3. Install the Codex hook again one time. The owner approves it in `/hooks`.
