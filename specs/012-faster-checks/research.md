# Research: Faster hooks, doctor and tests, third round

We measured on 2026-12-31 on the computer of the owner (6 cores, 12 threads, Windows 11, Python 3.14). No other heavy command ran during a time measurement.

## Where the time of the complete check goes

| Part | Time | Processor time | Programs |
|---|---|---|---|
| First checks of the installation | 14 s | 11 s | 122 |
| Cases, each event with a real program | 120 s | 869 s | 6,878 |
| Comparison with real sessions | 4 s | 3 s | 0 |
| Tests, breaks and other checks | 280 s | 1,625 s | 6,899 |
| Removal of the temporary folder, one file at a time | 34 s | Not measured | 0 |
| Total | 454 s | 2,545 s | 13,900 |

One event in an open program uses 47 ms of Git, 44 ms of Python in the hook and 13 ms in the check itself. A real program for the event uses 150 to 170 ms, and Git 71 ms for each start.

During a check, the two antivirus programs use approximately two of the 12 threads. This feature does not change them.

## Where the time of a real hook goes

The log of the last three days has these times. They do not include the start of the program.

| Event | Median | Longest |
|---|---|---|
| Request | 70 ms | 1.8 s |
| Refused edit | 0.6 s | 1.1 s |
| Permitted edit | 38 ms | 0.3 s |
| End of a turn, no changed document in this repo | 9 ms | 0.5 s |
| End of a turn, a changed document in this repo | 5.0 s | 5.3 s |

The two Stop hooks of 21 to 23 seconds on 2026-12-28 did not occur again. The log has no data about their cause.

## Decision 1: Remove temporary files during the work

**Decision**: Each break removes its folder when it ends. The homes of the cases go away with the sample projects, in parallel.

**Rationale**: The doctor removed all folders at the end, one file after the other. That took 34 s. In a sample of 5,000 files, one thread took 1.36 s and 14 threads took 0.35 s.

**Alternatives considered**: A folder that stays for Windows to clean is faster. But it fills the disk with 5,000 files for each 44 plays.

## Decision 2: Examine lists and documents first

**Decision**: The run without an option first examines the cases for each sentence of the constitution, the text of each break and `check-icm.ps1`. If one of them fails, it shows all these defects and stops.

**Rationale**: On 2026-12-30, a complete check of 7 minutes failed only for defects of this type. Such a defect always makes a second run necessary. This replaces a part of scenario 2 of user story 2 in spec 011. There, the other parts also ran after such a defect.

**Alternatives considered**: A stored list of passed results makes the second run shorter. But the doctor writes only to its own temporary folder.

## Decision 3: Three document checks at the same time

**Decision**: `check-icm.ps1` starts the checks of links, structure and text at the same time. It divides the documents for the text check into four parts. It gives the vendored folders to Git as an exclusion.

**Rationale**: The text check takes 2.1 of the 3.8 s. For 132 documents it takes 2.01 s in one part and 0.84 s in three parts. It takes 0.78 s in four parts and 0.65 s in six parts. The checks of links and structure take 376 and 308 ms. Git lists 6,465 documents, and only 132 of them are ours. PowerShell examined each name (371 ms, or 102 ms with the exclusion).

**Alternatives considered**: One Python program for the three checks starts fewer programs. But two of them are exact copies of upstream files and stop the program when they end.

## Decision 4: Prepare a search pattern at its first use

**Decision**: The hooks keep the text of each pattern. Python compiles the pattern at the first use. The digest uses the small module of Python and not OpenSSL.

**Rationale**: Each start compiled 63 patterns, and an event uses only some of them. The median start of 30 runs was 86 ms before. It was 74 ms with the late patterns, and 67 ms also without OpenSSL. The files `ftplib.py` and `random.py` of Python use the same two methods.

**Alternatives considered**: The `lazy import` of Python 3.15 is not in Python 3.14.

## Methods that do not help

| Method | Result |
|---|---|
| 20 or 28 checks at the same time, not 14 | Cases: 38.5 and 36.7 s, not 37.4 and 39.0 s. Breaks: 26.9 and 29.1 s, not 28.2 and 25.7 s |
| A shorter wait before a refusal in the checks | The wait uses no processor time, and the processor is the limit. It also makes the tests of a late record less reliable |
| A cache for the names of the rules | One read takes 0.2 ms |
| `git status` with an exclusion of the vendored folders | 1.06 s, not 0.37 s. With the exclusion, Git does not use its stored list of new files |

## Results

We measured the final code on 2026-12-31. The complete check ran one time.

| Goal | Before | After |
|---|---|---|
| Complete check (SC-001: 390 s or less) | 434 to 454 s | 386 s |
| Defect in a list or a document (SC-002: 15 s or less) | 434 s or more | 4 s |
| Document check (SC-003: 2.5 s or less) | 3.88 s | 1.87 s |
| Start of a hook, Claude Code (SC-004: 70 ms or less) | 85 ms | 65 ms |
| Start of a hook, Codex | 89 ms | 67 ms |
| Start of a hook, Antigravity | 92 ms | 69 ms |

- The complete check gives 1003 passed, 0 failed and 1 that waits for the owner (Codex). The number of results is the same as before (SC-005). It left no new temporary folder.
- The arguments of all 64 patterns are the same as before.
- We played events from the 30 newest sessions of Claude Code with the earlier and the new hooks. There were 201 requests and edits and 2,781 shell commands. All answers were equal, and 402 log lines had the same facts. 36 of the answers were refusals. The log line keeps a code of the hook version, and only that code and the identifier are different.
- For Codex and Antigravity, we did not play recorded sessions. The cases and tests of the complete check cover them.
- The earlier and the new document check gave the same output for 11 types of repo, 9 of them with a defect.

## A defect that the work found

A document with a letter that is not ASCII in its name stopped the earlier document check with the error "Illegal characters in path". Git puts such a name in quotation marks. The new check tells Git to show the usual name. A test includes such a name.

## Methods that check less

The owner approved method A on 2026-12-31. The other rows are not applied. The gain is an estimate for the complete check of 386 s. It comes from a measurement of a sample.

| Method | Measurement | Gain | Risk | Recommendation |
|---|---|---|---|---|
| A. Make a break in the shared code for one agent, not for three | One fifth of the breaks: 42 s with three agents, 13 s with one | Approximately 80 s | Low. All cases still run for the three agents. But a case that is blind for only one agent does not show | Applied |
| B. Play the cases in open programs. Keep one real start for each registered command | One quarter of the cases: 39 s with real programs, 24 s with open programs | Approximately 45 s | Medium. A defect that occurs only in the real start of one event can stay hidden. The owner decided against this in spec 011 | Do not apply now |
| C. Run only the own tests of Codex and Antigravity, not the shared tests again | Own tests: 35 of 233 tests, 63 s of processor thread time. All tests: 1,130 s | Approximately 75 s | High. The shared tests are the only tests of many details for these two agents | Do not apply |
| D. Exclude the temporary folder from the antivirus | Two antivirus programs use approximately 2 of the 12 threads | Not measured | High. Malware frequently uses this folder | Do not apply |

### Result of method A

- The complete check takes 319 s in one run, not 386 s. The gain is 67 s, less than the estimate.
- The 138 breaks stay. They play 244 times, not 584 times. Thus the complete check gives 663 passed, not 1003. There are 0 failures, and 1 result waits for the owner (Codex).
- A case that does not exist for Claude Code plays its breaks for its own agents. This applies to 10 combinations of a break and a case. A break with a list of agents in `BREAKS` keeps that list. A break in the code of only Codex or Antigravity plays for each agent of the case.
