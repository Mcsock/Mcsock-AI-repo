# Research: Independent hook doctor

## R1. Source of the expected result

**Decision**: Each case quotes the constitution. We wrote the [list of cases](contracts/cases.md) before we read the decision code of the hooks.

**Rationale**: A test that repeats the current implementation repeats its errors. The authors of an [industrial study of mutation testing](https://arxiv.org/pdf/2103.08480) also say that tests must follow the specification.

**Alternatives considered**: A second review of the suites. It depends on the attention of a person and nothing repeats it.

## R2. Relation between an answer and a code

**Decision**: A case looks at the visible answer. A refusal of `GATE-ICM` names `icm-architect`, and a refusal of `GATE-STE` names `asd-ste100`. The constitution demands these names. For a lint or language error, the case compares a turn with the error and the same turn without it.

**Rationale**: The case does not depend on the words of the message or on the log of the hook. The log is used only where the constitution demands a log entry.

## R3. Proof that a case can fail

**Decision**: A short list of breaks. Each break replaces one text in a copy of the hook code. Each break names the cases that must find it. The slower option plays these cases against that copy.

**Rationale**: Usual tools change each operator and give many breaks. Each break needs several processes here, thus the run would take hours. They also give [equivalent mutants](https://arxiv.org/pdf/2404.09952), which a person must examine. A list with one break for each condition gives the answer that the owner needs.

**Alternatives considered**: `mutmut` and `cosmic-ray`. They need a new dependency and tests in the same process. A break of only the output, for example "always pass". It does not show that a case finds one incorrect condition.

**Findings**: The first proof found four weak cases:

- An upstream file that a shell command changes.
- The label `Chưa nạp:`.
- A folder with only uncommitted files.
- A document that the owner changed.

We made these cases stronger from the text of the constitution. After that, each named case found its break.

**Edge case**: The hook code changes and a break does not fit. Then the option reports a failure. A break can also stop the hook with an error. That is no proof, thus the option reports a failure.

## R4. Real events

**Decision**: Compare field names from three sources: the simulated events, the session files and the hook log. A failure needs a real record of the same type.

**Findings**:

| Agent | Session files show | Hook log shows |
|---|---|---|
| Claude | Tool names, tool inputs, results, requests, `Skill` loads | Events, tool names, and that the session, turn, call and transcript were in the input |
| Codex | Replies and turn numbers. The commands have a different form from the hook input | The same, with `Bash` and `apply_patch` |
| agy | Tool names, tool arguments, replies | The same. The hook changes the tool names before it writes them |

The full hook input is not in a file. The official pages of [Claude Code](https://code.claude.com/docs/en/hooks) and [Antigravity](https://antigravity.google/docs/hooks), and the [schemas of Codex](https://github.com/openai/codex/tree/main/codex-rs/hooks/schema/generated), list the same fields that the doctor sends. We compared them by hand on 2026-12-27.

**Finding**: In real Codex patches, 29 of 99 file headers have a relative path. The simulation has only full paths. The new cases include a relative path.

**Finding**: The simulated `SessionStart` of Codex had a `turn_id`. No real `SessionStart` has it. We removed it from the simulation. No hook uses it there.

**Edge case**: Claude Code writes its transcript with a delay. The doctor ignores a line that is not complete.

## R5. Codes without a hook

**Decision**: The status `GAP` and the end status 2. Each of the four codes has one case that must fail.

**Rationale**: A fixed list alone becomes old. The case shows when a hook does the work.

## R6. Time

**Decision**: The cases run in parallel, as the suites do. The proof is behind an option.

**Findings**: The first full run took 152 seconds. With 10 workers and 8 parts for each large suite, it took 124 seconds. The proof took 61 seconds and one case took less than 3 seconds. The worktree cases and new tests of the hooks made the run longer. With 14 workers, it takes 126 to 129 seconds.

## R7. Points that the constitution does not settle

There is no case for these points. The owner can decide them.

1. The owner types the command of a skill in Codex or agy. The section "Load" accepts the command. Section VI does not name a difference, but the hooks of these agents do not see it.
2. `GATE-ICM` and `GATE-STE` in Claude Code when the transcript is not readable. Section VI names only Codex and agy.
3. `STOP-STE` and `STOP-ICM-LOAD` when the skill is not installed.
4. `STOP-ICM-LOAD` when the agent commits the new file in the same turn. The definition of a structure file uses the current commit.
5. `STOP-STE` when a document only gets a new name.

## R8. Git worktrees and other projects

**Decision**: A worktree of this repo is this repo. Its paths count from the root of the worktree. A clone and a different project are not this repo, also if the folder is in this repo. The exclusion list of this repo does not apply to them.

**Rationale**: The constitution tells "in this repo". A worktree has the same repo and the same files. In an earlier version, this was an open point. The session that started this work decided that it is a defect of the hooks.

**Findings**: In a worktree, the hooks let documents, new structure files and upstream files pass. They also did not run `check-icm.ps1`. The cause was the same: the hooks compared each path with the main folder only. A different project below `.claude/` got the exclusion list of this repo. The hook code is now corrected, and the cases pass for the three agents.

**Result, not method**: The constitution does not tell which copy of `check-icm.ps1` the hook runs. Thus the case accepts the copy of the main folder and the copy of the worktree. It only demands a report about the worktree.

**Edge cases**: A worktree below `.claude/worktrees/`, a worktree out of the repo folder, a clone, and a different project below `.claude/`.
