# Research: Correct the hook log and its audit

All results are from commit `0f84ad09c` and from the real log of this computer on 2026-12-28.

## R1. How a refusal names its steps

- **Decision**: A refusal by the gate writes only `missing`, the full list. It does not write `rule`. A refusal for an upstream file keeps `rule: upstream`, because no step is missing there.
- **Rationale**: Two fields for one fact can disagree. `missing` is already correct in the three agents.
- **Alternatives considered**: `rule` with all names in one text. Each reader must then divide the text. `rule` as a list. The audit then rejects the row, because it accepts only text in that field.

`ast-grep` and `grep` found one writer of `missing` and two writers of `rule` in the hooks. They found four readers in `hook_audit.py` and one in `hook_doctor.py`. `codex_hooks.py` and `agy_hooks.py` call the same gate. Thus they have the same defect. The real log shows it for the two agents.

## R2. How a reader gets the steps from each format

The log has four formats of a refusal:

| Format | `rule` | `missing` | Steps |
|---|---|---|---|
| New | none | all steps | `missing` |
| Before this feature | the first step | all steps | `missing` |
| Upstream | `upstream` | none | `upstream` |
| Older hook set, 2026-12-27 | `steps` or `request` | free text or none | the label in `rule` |

- **Decision**: If `rule` has a value that is not in `missing`, the step is that value. If not, the steps are `missing`.
- **Rationale**: This one rule is correct for the four formats. No log file must change.
- **Alternatives considered**: Convert the old files. The log is data of the owner, thus we do not change it.

The hook doctor used the free text of the older hook set. That text has the names of the two code skills. Thus the doctor reported that GATE-SKILL refused in a real session, and that was wrong. A reminder of the older hook set has no field `files`. The audit already uses that field for this purpose, and the doctor now does the same.

## R3. The sequence of a LOOP

- **Decision**: Count each step separately. A permitted code edit ends all sequences of the session. For `named`, a new request starts a new sequence.
- **Rationale**: GATE-NAMED is a check for one request. After an item starts, the hook does not refuse again in that request. Thus three requests with one refusal each are not a loop.
- **Alternatives considered**: End the sequence at each permitted edit. Then an edit of a document between two refusals for `research` hides a real loop.

## R4. The message after a failed write

- **Decision**: The writer keeps the error. After the hook has its answer, it adds a `systemMessage` for Claude Code and Codex. For Antigravity, it prints to stderr. A mark in the state folder limits the message to one for each session.
- **Rationale**: Claude Code documents `systemMessage` as a warning for the user in each event ([hooks](https://code.claude.com/docs/en/hooks)). In Codex, all events accept the same field ([schema.rs](https://github.com/openai/codex/blob/main/codex-rs/hooks/src/schema.rs)). Our failure message already uses these two ways.
- **Alternatives considered**: Exit code 1. This breaks SAFE-OUTPUT. A second log file in a different folder. The owner must then know about it.

If the state folder also fails, the message shows for each call. A lost mark must not hide a lost log.

## R5. A missing SessionStart

- **Decision**: For each session file in the time of the audit, find its first time. If the session started after the first log line of its agent, it must have a SessionStart line. If it has none, the audit shows NOSTART.
- **Rationale**: On the real data, this rule gives one result in 43 session files: a session of Antigravity on 2026-12-27 without any log line. It gives no false result.
- **Not included**: A subagent, because its lines are in the session of its parent. In Codex, its session file has `source.subagent`. A session that already has NOHOOK, because that line names the same gap.
- **Alternatives considered**: The first log line of each session must be SessionStart. This rule reports each session that was open during the installation.

## R6. A missing Stop

- **Decision**: Each line of `UserPromptSubmit` (or `PreInvocation` for Antigravity) needs a later Stop with the same `turn`. If there is none, the audit shows NOSTOP. The session must have a later request or no event for one hour.
- **Rationale**: Stop does not run after an interruption, in [Claude Code](https://code.claude.com/docs/en/hooks) and in [Codex](https://github.com/openai/codex/blob/main/codex-rs/core/src/tasks/mod.rs). Thus an interruption is normal, and the audit must not name it.
- **How to see an interruption**: Claude Code writes a user record with the text `[Request interrupted by user`. Its `promptId` is the `turn` of the log. Codex writes `turn_aborted` with the `turn_id`. We saw the two records in real session files. We know no such record for Antigravity.
- **Not included**: A request without a session file. Codex starts an internal session for its memory after a run. That session has no session file and no Stop.
- **Real data**: In 91 requests, two have no Stop. The owner interrupted one, and the other is the memory session of Codex. Thus the audit shows no new line now.

A message that the user sends while the agent works has the same `turn`. In the real log, one turn has more than one request line, and each such turn has its Stop.

## R7. Moved config folders

- **Decision**: The audit reads the usual folder and the folder of the variable. It ignores a second copy of the same folder.
- **Rationale**: The log is in the home folder for each config folder. Thus it can have sessions of the two. If the audit reads only one folder, the other sessions become UNREAD.
- **Alternatives considered**: The folder from `transcript` in the log. It does not find a session without hooks, and that session is the important one.

## R8. The project filter

A session can change its folder. Then its Stop can have a different project than its request. The audit now looks for suspects in all rows of the time and applies the filter to the result. Without this, R6 gives a false NOSTOP with a filter.

## Results on 2026-12-28

- The audit read the real log: 935 events in 60 days, with 0 unreadable lines. A direct count of the log lines gave the same numbers: 23 refusals, and the same steps for each project.
- The refusal of session `fa4fe33e` now counts for `named`, `icm-architect` and `asd-ste100`. Before the change, it counted only for `named`. The two refusals in `icm-live-sample` (Codex and Antigravity) now count for two steps each.
- One refusal has the new format. It is in a real session of Antigravity in a different project: `missing` has the two code skills, and there is no `rule`.
- The audit shows one NOSTART: session `66c07e17` of Antigravity on 2026-12-27, without a log line. It shows no LOOP and no NOSTOP.
- `GATE-SKILL` in Claude Code has no refusal in a real session with the current hook set. The doctor said the opposite before the change, because it counted the older hook set.
- One event with its two log lines takes 1.5 ms (median of 200) and 2.8 ms at maximum. A failed write takes 1.0 ms. The limit of SC-006 is 5 ms.
- The audit takes less than 3 seconds.
- `pyright` finds the same 188 errors as before the change.
- The hook doctor: 367 passed, 0 failed, and `LIVE-TRUST` waits for the owner. `--prove`: 470 passed, 0 failed. The five hook suites: 384 tests, 0 failed.
