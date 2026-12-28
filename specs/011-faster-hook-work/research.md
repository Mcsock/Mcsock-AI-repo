# Research: Faster work on the hooks

We measured on 2026-12-28 on the computer of the owner (6 cores, 12 threads, Windows 11, Python 3.14, Git 2.56). No other heavy command ran during a time measurement. The counts of program starts come from runs in parallel, because a count does not change with the load.

## Where the time of one piece of work goes

The numbers come from the time data of the recorded sessions. A check is a run of the doctor, a hook test file, `check-icm.ps1`, `agent-doctor.ps1` or `pyright`.

| Part | Spec 008 | Spec 009 | Spec 010 |
|---|---|---|---|
| Full session | 62 min | 68 min | 134 min |
| A check runs | 34 min | 40 min | 53 min |
| No tool runs | 15 min | 13 min | 25 min |
| Wait for the owner | 9 min | 3 min | 8 min |
| Hooks of the session | 25 s | 27 s | 41 s |

In spec 008, all hook tests ran before the change, during the change, in the doctor, and again after the doctor. These four waits took 30 minutes. In spec 009, the hook tests ran in five long commands. In the two sessions, the agent wrote its own script to run only the cases of one rule.

## Program starts

| Check | Python starts | Git starts |
|---|---|---|
| `test_claude_hooks.py`, 105 tests | 850 | 1,097 |
| `test_codex_hooks.py`, 115 tests | 1,146 | 1,059 |
| `test_agy_hooks.py`, 114 tests | 1,271 | 1,133 |
| Doctor, one case of three (122 results) | 713 | 590 by the hooks and 95 by the sample projects |

The Codex and Antigravity files are short because they use the tests of the Claude file with their own events. This is not double work. Each agent has its own adapter, and the constitution needs the same scenarios for each agent.

Each hook event starts Git this many times:

| Event | Git starts | Question |
|---|---|---|
| Start of a request | 1 | `status` |
| Edit of a document | 2 | `cat-file` and `check-ignore`, also after the load of the skill |
| Edit of code | 0 | |
| End of a turn | 1 to 3 | `status`, and `cat-file` one or two times |
| End of a turn after a commit | 10 | The same `log` and `diff` three times each, and `cat-file` three times |
| Other events | 0 | |

## Cost of one start

| Program | Alone | Processor time, 14 programs at the same time |
|---|---|---|
| Empty Python | 30 ms | 72 ms |
| Python with the hook code | 83 ms | 199 ms |
| `git --version` | 61 ms | 199 ms |
| `git status` in a small project | 71 ms | 213 ms |
| The same through `cmd\git.exe` | 85 ms | 251 ms |

Thus 61 of 71 ms are the start of Git and not its work. Other start options and an empty configuration gave no gain. Only fewer starts help.

## Profiles

`fast-anything` profiled one doctor case and one test of each agent file. It copies the folder that it measures, thus it ran in a small copy of this repo. It found that the Python code of the checks uses less than 7% of the time. The rest is in child programs, which it does not open. It did not profile the full doctor and `check-icm.ps1`. For the child programs we used the profiler of Python and the trace of Git (`GIT_TRACE2_EVENT`).

In a program that stays open, one hook event uses approximately 30 ms of Python work. Each refusal also waits 0.5 seconds for a late record. This wait stays.

## Decision 1: A check for one rule

**Decision**: `--only <code>` plays the cases of the rule, runs its tests and applies its breaks, all in open programs.

**Rationale**: The names of the cases and tests start with the code of the rule. Thus no new list is necessary.

**Alternatives considered**: A tool that finds the tests of a changed line, for example `pytest-testmon`, needs `pytest` and a stored database. The hooks also run in separate programs, which it does not see.

## Decision 2: One complete check

**Decision**: The doctor without an option does the cases, the breaks, all Python tests in `scripts/` and `check-icm.ps1`. Only the cases start each hook as a separate program. The owner approved this on 2026-12-28.

**Rationale**: The agent repeated checks because no command contained all of them. The cases already prove that each registered command starts. For a sample of 34 breaks, the open programs gave the same 180 results in 32 seconds instead of 48 seconds.

**Alternatives considered**: A stored result of the last run can prevent a repeated run. But the constitution permits the doctor to write only to its temporary folder.

## Decision 3: Ask Git each question one time

**Decision**: At the end of a turn, the hook reads all necessary objects with one `cat-file`. It asks for the commits of the turn one time. Before an edit of a document, it does not ask Git if the skill is already loaded.

**Rationale**: The answers cannot change the decision, or they are in memory.

**Alternatives considered**: One Git program that stays open for a run (`cat-file --batch-command`) needs protection against a blocked pipe. It gives no more gain than one list.

## Decision 4: Sample projects without the maintenance of Git

**Decision**: The doctor makes the commit of a sample project with `maintenance.auto=false`.

**Rationale**: Each commit starts `git maintenance` as one more program. A new project with one commit does not need it.

## Results

We measured on 2026-12-28. No other heavy command ran. The run of 439 s is the only one with the corrections of T015 to T021.

| Check | Before | After | Goal |
|---|---|---|---|
| One rule, `--only` | No such command | 13 to 61 s. `GATE-ICM` takes 53 s. `STOP-STE` takes 58, 60 and 61 s in three runs | SC-002, less than 60 s: `STOP-STE` is at the limit and did not meet it in two of three runs. All other measured rules met it |
| Complete check | 373 s, and 199 s more for the breaks. The other tests were not included | 401 s and 427 s in two runs, for all of them. 439 s for the final code, while other light commands ran | SC-003: the owner accepted 401 to 427 s on 2026-12-28 |
| Number of results | 413, and 569 for the breaks and first checks | 990 in one run, 0 failed | SC-004: met |

The run of 401 s had 7 failures in the new test and break. They did not change its time. A timeline shows that the 14 threads are busy during the full run. Thus a different order gives no more gain. Only less work can make it shorter.

For one piece of work on one rule, four partial checks and one complete check take approximately 11 minutes. Before, the checks took 34 to 53 minutes. The 11 minutes are an estimate. No such work was measured after the change. A second complete check adds 7 minutes, and then SC-001 (15 minutes) is not met.

## Git starts after the change

| Check | Before | After |
|---|---|---|
| `test_claude_hooks.py` | 1,097 with 105 tests | 905 with 107 tests |
| `test_codex_hooks.py` | 1,059 with 115 tests | 879 with 117 tests |
| `test_agy_hooks.py` | 1,133 with 114 tests | 934 with 116 tests |
| Doctor, one case of three, started by the hooks | 590 | 513 |

| Event | Before | After |
|---|---|---|
| Edit of a document after the load of the skill | 2 | 0 |
| End of a turn | 1 to 3 | 1 or 2 |
| End of a turn after a commit | 10 | 4 |
| Other events | No change | No change |

## Equal answers

We played the same events with the hook files of commit `37f49944e` and with the new files, on the recorded sessions of this computer. The sample had 24 sessions of Claude Code, 13 of Codex and 17 of Antigravity. The events were edits of code, documents and structure files, before and after a load. They also were the end of a turn, after zero to six commits.

We compared the full answer and the facts of the log line. All 801 answers were equal, and 705 of them had a refusal, a reminder or another text. This was before the correction of T015, and before the owner let old test chats of Codex and Antigravity be deleted. Thus nobody can repeat it with the same sessions.

After the correction, we compared the final code again: 396 answers of Claude Code, 207 of Codex and 216 of Antigravity. All 819 were equal. For Antigravity, only one chat remained. Thus we used 16 parts of it with different lengths. This sample is less varied than the first one. An earlier try showed 3 different answers, because the chats were deleted during the run.

The recorded sessions contain no failure of Git. Astra 6.3 (Codex) examined the change and found cases where one Git call fails. We reproduced three of them:

- `git log` fails one time after a commit. The first new version then lost the reminders to load `icm-architect` and `asd-ste100`. This was a defect. Task T015 corrected it on 2026-12-28, and `test_a_failed_list_of_commits_is_asked_again` finds it.
- The first `cat-file --batch` or `--batch-check` fails. The new version then gives a correct reminder that the earlier version did not give.

In that sample, the Git starts at the end of a turn decreased:

| Agent | `cat-file` | `log` and `diff` |
|---|---|---|
| Claude Code | 393 to 158 | 222 to 66 |
| Codex | 176 to 86 | 110 to 32 |
| Antigravity | 212 to 104 | 132 to 38 |

The number for `cat-file` includes the edits.
