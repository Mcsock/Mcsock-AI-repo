# Research: Faster hooks

We measured on 2026-12-28 on the computer of the owner (6 cores, 12 threads, Windows 11, Python 3.14). The hooks ran in a clean copy of this repo. The session record had 18.8 MB. No other tool ran during a measurement.

## Decision 1: Keep Python

**Decision**: Make small corrections and do not port the hooks to Rust. The owner selected this on 2026-12-28.

**Rationale**: Most of the time is in other programs and in repeated work, not in the speed of the language.

| Part | Python | Rust |
|---|---|---|
| Start of an empty program | 27 ms | 9 ms |
| Start with the hook code | 107 ms | Not measured, because there is no port |
| One read of the session record | 230 ms | 61 ms |
| `git status` in this repo | 340 to 390 ms | The same, because it is Git |
| Check of this repo | 6.3 to 8.9 s | The same, because it is a different program |

`rust-anything worth-it` calculated a maximum gain of 1.26 times for the end of a turn, if all lines of our Python code took no time. The corrections of this feature gave 1.9 times in a prototype.

**Alternatives considered**: A full port has approximately 2,300 dense lines, and Rust has no standard replacement for the Python parser that finds comments. A port of only the record reader needs a second program for three agents. Both need a build on each computer.

## Decision 2: Read a record one time in each run

**Decision**: Keep the calls of a record in memory, together with its size and its time of change. Read the record again if one of them changed.

**Rationale**: The first edit of a request read the same record 18 times (1.8 s of 3.3 s). A new line changes the size. Thus the second look after the wait of 0.5 s still finds a late step.

**Alternatives considered**: A stored cache between runs is faster. But it adds a file with session content and a new cause of defects.

## Decision 3: Skip folders before opening them

**Decision**: The new script `scripts/icm_links.py` starts `_tools/links.py` with a different list of files. It does not enter a folder that `links.py` ignores.

**Rationale**: The earlier code listed all files of the vendored folders and then ignored them. The walk took 2,094 ms before and 9 ms after.

**Alternatives considered**: A change in `_tools/links.py` is shorter. But that file must stay an exact copy of the upstream file, and nobody edits the upstream file.

## Decision 4: List the documents with two Git commands

**Decision**: `check-icm.ps1` takes the known documents from `git ls-files` and the new ones from `git status`.

**Rationale**: `git ls-files -co` took 1.2 to 1.3 s. `git status` took 352 ms. With the path filter `*.md` it took 832 ms. Format 2 of `git status` writes a name with a space in the same way as `git ls-files`.

**Alternatives considered**: The file system monitor of Git made `git status` slower (971 ms).

## Decision 5: The hook doctor

**Decision**: Keep a real program start for each event. Decrease the work around it.

**Rationale**: The full run took 450 s. The 361 cases took 166 s, and the tests took 249 s. The removal of the sample projects took 17 s. The processor was busy for 99% of the time of the cases, thus more parallel work does not help. For one sample of 53 cases, the antivirus program used 22% of the processor time.

One start uses this processor time when 14 programs run at the same time:

| Program | Processor time |
|---|---|
| Empty Python | 70 to 80 ms |
| Python with the hook code | 245 to 325 ms |
| Python with the hook code, without `shutil` and `subprocess` | 200 to 240 ms |
| Git | 200 ms |

Each sample project starts Git three times. A copy of the Git data is cheaper.

**Alternatives considered**: More work at the same time does not help, because the processor is already busy. A port of the doctor to Rust does not help either. The doctor itself used only 2% of the processor time of the sample.

## Decision 7: The fast mode of the doctor

**Decision**: The option `--fast` keeps some Python programs open. Each program plays one event at a time. Before each event it sets the variables and the folder, and it removes the hook modules. The full run stays the default.

**Rationale**: Python and the hook code use more than half of the processor time of an event. The owner selected this mode on 2026-12-28 for the time of a change.

**Alternatives considered**: One program for all events needs a lock, because the folder and the variables belong to the full program.

## Decision 6: The report of the log

**Decision**: Find the project of a folder one time.

**Rationale**: 1.3 s of 2.3 s was in 13,957 searches for the same project folders.

## Results

We measured the earlier and the new version in the same conditions on 2026-12-28.

| Work | Before | After | Goal |
|---|---|---|---|
| End of a turn, one code file and one document changed | 9.5 to 9.7 s | 4.7 to 4.9 s | SC-001: met |
| Check of this repo alone | 6.8 s | 3.7 s | No goal |
| First edit, refused, record of 18.8 MB | 3.4 s | 1.1 s | SC-002: met |
| Same edit again, refused | 2.4 s | 0.9 s | No goal |
| Report of the log for 7 days | 1.8 s | 0.9 s | SC-005: met |
| Full hook doctor | 450 s | 374 s | SC-006: met |
| Hook doctor with `--fast` | No such mode | 249 s | SC-007: met after a change of the goal |

- SC-003: All tests pass, and no expected result changed. The doctor has 412 passed results and 1 that waits for the owner, as before. `--prove` has 569 passed results, as before.
- SC-004: 915 answers from 33 sessions of Claude Code, 25 of Codex and 47 of Antigravity are equal. The text of the log report is equal for 7 and 14 days.
- SC-007: The fast mode takes 67% of the time of the full run, and the first goal was less than 50%. The owner accepted this time on 2026-12-28. The other time is Git. In a sample of 93 cases, Git used more than half of the time of the hooks.
- For the first two rows and the edits, both versions used the same documents. A broken link stops the check early, and then the earlier version looks faster than it is.
- The full doctor ran one time before and one time after the change.
- The times of the edits do not include the start of the program, approximately 0.1 s.

## Edge cases that we found

- `git status` in format 1 puts quotation marks around a name with a space. Format 2 does not.
- A search with `*.md` also finds `*.MD` on Windows. The new walk must do the same.
- The data of Git has files that only permit reading. The copy does not need this property.
