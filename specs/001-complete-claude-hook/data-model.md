# Data Model: Complete the Claude Code hook

There is no database. These are the data that the hook and the doctor use for a decision.

## Missing step

| Field | Meaning | Rule |
|---|---|---|
| name | skill, research, graphify, design, or a file to read | Each file of the feature is a separate step |
| done | the transcript has a successful call | A failed call does not count |
| message | the work to do | All missing steps are in one refusal |

A file of a feature has three states: **does not exist** (not necessary) → **not read** (refuse) → **read** (pass). When `tasks.md` is made, it moves from the first state to the second. After compaction, a **read** file becomes **not read** again.

## Write target of a command

| Type | Source | If a step is missing |
|---|---|---|
| sure | file edit tool, redirection, a clear target in the script | Refuse |
| possible | a code file name in the script or on its start line, if the write target is unknown | Refuse |
| only mentioned | a name in another part of the command | Pass. `Stop` checks again |

## Result of a doctor item

| State | Meaning | Effect on the exit code |
|---|---|---|
| PASS | correct | none |
| SKIP | the agent is not on the computer | none |
| WAIT | only the owner can do it. Used only for LIVE-MATCH and LIVE-TRUST of Codex | none |
| FAIL | wrong behavior, or the check itself failed | exit code 1 |

## Result of a test run

| Result | Condition |
|---|---|
| passed | There is a sign of a pass and no sign of a failure. For labeled results, all suites are there |
| failed | There is a sign of a failure. This removes an earlier pass |
| unknown | The result is hidden, a suite is missing, or the suites cannot be counted. The earlier result does not change |

## Generated file

This is a new file with a write time in the period of a successful project setup command. That command itself does not write a code file. Only the comment rule does not apply to it. When Claude edits the file later, the write time changes and the exemption ends.
