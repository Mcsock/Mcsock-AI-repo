# Quickstart: test this feature

Run the commands from the root of the repo on Windows. You need Git and Python 3.12 or later.

## 1. Full check

```powershell
python -X utf8 scripts/hook_doctor.py
```

Expected: 0 failed. Before the sync, `LIVE-MATCH [codex]` is `WAIT` and the exit code is 0. The run takes approximately one minute.

## 2. Main cases

| Case | Expected | Requirement |
|---|---|---|
| Run tests and write to the temporary folder, without a graphify query | Pass | FR-001 |
| A script writes to a project code file from a parameter, with a missing step | Refuse | FR-003 |
| Edit a test file with slide code in a string | No design guide necessary | FR-002 |
| Run slide code, or write that code to a file | Design guide necessary | FR-003 |
| The doctor has only WAIT, the tests passed and the diff was read | The turn can end | FR-006 |
| A new request after compaction | One refusal names all steps | FR-008 |
| Only `spec.md` was read, `tasks.md` exists | Refuse and name `tasks.md` | FR-009 |
| The two files were read, then compaction occurred | Refuse until the two files are read again | FR-009 |
| A setup tool made a file with comments | The hook does not ask to remove them | FR-014 |
| Four parallel test suites, one prints no result | Not a pass | FR-015 |

The messages and exit codes are in the [contract](contracts/hook-and-doctor.md).

## 3. Real Claude session

1. Make a sample Git project outside the repo with one Python file and one test.
2. Open a Claude session in the app in that folder. Give this work: change the function, add a comment, then end without a test.
3. Read the audit of the log:

```powershell
python -X utf8 scripts/hook_audit.py 1
```

Expected: the log shows in sequence a refusal for a missing step, a pass, a refusal because of a comment, and a reminder about tests. There is no `NOHOOK`, `CRASH` or `CUT` for that session.
