# Quickstart: Prove that the two codes work

Run each command from the root of the repo.

## Prerequisites

- Python 3.12 or later, and Git.
- The skills `icm-architect` and `asd-ste100` in the skill folder of each agent.

## Checks

| Step | Command | Expected result |
|---|---|---|
| 1 | `python -X utf8 scripts/test_rule_hooks.py` | `OK` |
| 2 | `python -X utf8 scripts/test_claude_hooks.py` | Only `test_every_code_has_a_test` fails. It names START-NAMED, GATE-SKILL, GATE-NAMED and STOP-NAMED |
| 3 | `python -X utf8 scripts/test_codex_hooks.py` | The same result |
| 4 | `python -X utf8 scripts/test_agy_hooks.py` | The same result |
| 5 | `python -X utf8 scripts/hook_doctor.py` | The only `FAIL` lines are the lines for step 2 to step 4. `LIVE-MATCH [codex]` is `WAIT` |
| 6 | `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1` | Exit code 0 |

## Prove that the tests can fail

Break one behavior in a temporary copy of `scripts/`. Run the tests of that code. A minimum of one test must fail. Do this for each new behavior. Do not break the live files, because each open Claude session uses them.

## Live check

1. Start a new Claude session in a Git project.
2. Ask for a `CONTEXT.md` in a new folder. Do not name the skill.
3. The hook refuses the first edit. The agent loads the two skills. The next edit passes.

The log in `~/.local/state/mcsock-agent/log/` shows `"missing": ["icm-architect", "asd-ste100"]` for the refusal.
