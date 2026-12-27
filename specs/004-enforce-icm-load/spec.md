# Feature Specification: Load icm-architect before a new structure file

**Feature Branch**: `004-enforce-icm-load` (not created, the work is on `main`)

**Created**: 2026-12-27

**Status**: Draft

**Input**: User description: "Build the hooks for the codes GATE-ICM and STOP-ICM-LOAD of constitution 5.1.0. Do this for Claude Code, Codex and Antigravity. An agent must load the skill icm-architect before it creates a structure file. Use one mechanism for asd-ste100 and icm-architect. The four other codes without a hook are out of scope."

## Background

[Constitution](../../.specify/memory/constitution.md) 5.1.0 has six codes without a hook. This feature is about two of them: `GATE-ICM` and `STOP-ICM-LOAD`. The constitution defines "structure file", "load" and the permitted differences between the agents. This spec does not repeat the definitions.

[Spec 002](../002-load-named-skills/spec.md) described these two codes together with other codes. That spec stays open for the codes about a named item. This spec replaces its user story 2 and its requirements FR-008 to FR-012 and FR-014, but only for these two codes.

The logs of five days show that agents loaded `icm-architect` only after the owner complained. Three turns made documents without the skill. One turn used the file edit tool, and two turns used shell commands. Thus a refusal before the edit is not sufficient. The hook must also check at the end of the turn.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The agent loads the skill before it creates a structure file (Priority: P1)

An agent starts to create a routing file or a document in a new folder. The hook stops the edit and names the skill. The agent loads the skill and sends the edit again. After that, the hook does not stop a structure file in the same session.

**Why this priority**: This is the original request of the owner. A written rule in `AGENTS.md` was not sufficient.

**Independent Test**: In a new session, create an `.md` file in a new folder of a Git project. Load the skill. Send the same edit again.

**Acceptance Scenarios**:

1. **Given** the session did not load the skill, **When** the agent creates a structure file with an edit tool, **Then** the hook refuses. It names the skill.
2. **Given** a refused edit, **When** the agent sends the same edit again without a load, **Then** the hook refuses again.
3. **Given** `mkdir` made the folder before, **When** the agent creates the first `.md` file in it, **Then** the hook refuses.
4. **Given** a project with commits, **When** the agent creates a `CONTEXT.md` or an `AGENTS.md` in any folder, **Then** the hook refuses.
5. **Given** this repo, **When** the agent creates an `.md` file in any folder, **Then** the hook refuses.
6. **Given** the session loaded the skill, **When** the agent creates a structure file, **Then** the edit passes. This also applies to a later request of the same session.
7. **Given** the load failed, or the agent loaded a different skill, **When** the agent creates a structure file, **Then** the hook refuses.
8. **Given** the agent only read the `SKILL.md` in Claude Code, **When** it creates a structure file, **Then** the hook refuses.
9. **Given** Codex or Antigravity read the full `SKILL.md`, **When** the agent creates a structure file, **Then** the edit passes. If it read only a part, the hook refuses.
10. **Given** the owner typed the `/` command of the skill in Claude Code, **When** the agent creates a structure file, **Then** the edit passes.
11. **Given** the agent wrote a line `Chưa nạp: icm-architect, <reason>`, **When** it creates a structure file, **Then** the hook refuses.
12. **Given** the session loaded none of the two skills, **When** the agent creates a structure file, **Then** one refusal names `icm-architect` and `asd-ste100`. If the same call also changes code without research, the refusal also names research. Only Codex has such a call.

---

### User Story 2 - The hook finds a structure file at the end of the turn (Priority: P1)

An agent made a structure file with any method. At the end of the turn, the hook names the files one time, together with the other open items. The agent loads the skill and examines those files.

**Why this priority**: Two of the three real failures used shell commands. The first story does not see them.

**Independent Test**: Make a structure file with a shell command and end the turn. Do this again after a load.

**Acceptance Scenarios**:

1. **Given** the session did not load the skill, **When** the turn ends after a shell command made a structure file, **Then** the hook reminds. It names the file.
2. **Given** the agent committed the structure file during the turn, **When** the turn ends, **Then** the hook still reminds.
3. **Given** the agent moved a folder of documents to a new name, **When** the turn ends, **Then** the hook reminds. It names the files at the new location. This also applies if the agent committed the move.
4. **Given** a project with no commit, **When** the turn made an `.md` file in a subfolder and the turn ends, **Then** the hook reminds.
5. **Given** the session loaded the skill, **When** the turn made a structure file and ends, **Then** this code shows nothing.
6. **Given** the owner added a structure file between two requests, **When** the turn ends, **Then** the hook shows nothing.
7. **Given** the turn changed nothing, **When** the turn ends, **Then** the hook shows nothing.
8. **Given** other items are open, **When** the turn ends, **Then** one reminder contains all items. The hook does not remind again for the same request.

---

### User Story 3 - No interruption for other work (Priority: P2)

The agent edits a file that is not a structure file. The hook does not ask for `icm-architect`.

**Why this priority**: The owner removed an earlier hook set because it refused too much.

**Independent Test**: In a session without the skill, do each edit in the list below. The hook must not name `icm-architect` in a refusal or a reminder.

**Acceptance Scenarios**:

1. **Given** the skill is not loaded, **When** the agent edits an `.md` file that is in the current commit, **Then** this code does not apply. A `CONTEXT.md` in the commit is included.
2. **Given** a different project, **When** the agent creates a usual `.md` file in its root, **Then** this code does not apply. The same applies to a folder that is in the current commit.
3. **Given** an ignored file, an upstream file or a file outside a Git project, **When** the agent creates it, **Then** this code does not apply.
4. **Given** a file that is not an `.md` file, **When** the agent creates it in a new folder, **Then** this code does not apply.
5. **Given** the skill is not installed, **When** the agent creates a structure file, **Then** the edit passes. The hook writes this to the log and tells the user one time.
6. **Given** the agent deletes an `.md` file, **When** the edit runs or the turn ends, **Then** this code does not apply.

### Edge Cases

- **A project with no commit**: an `.md` file in the root counts only if its name is `CONTEXT.md` or `AGENTS.md`. Each subfolder is new.
- **A file that is on the disk but not in the current commit**: it stays a structure file until a commit contains it. The definition in the constitution uses the commit, not the disk.
- **A file name with a space or a Vietnamese letter**: the hook finds it in the commit.
- **The two skills are not installed**: one notice names the two skills.
- **The hook cannot read the transcript**: the edit passes, and the log shows `blind`.
- **Git cannot read the commit**: these two codes do not apply, and the log shows the failure.
- **A run that Claude started in Antigravity**: the two codes apply if the run can edit files. In a read-only run, no STOP code applies.
- **A subagent loaded the skill**: this is a load in the session.
- **More than five new structure files**: the reminder gives the number and the first five names.

## Requirements *(mandatory)*

### Functional Requirements

**Before a file edit (`GATE-ICM`)**

- **FR-001**: The system MUST refuse an edit of a structure file if the session did not load `icm-architect`. The same call sent again MUST also be refused.
- **FR-002**: One load MUST be sufficient for the full session. A failed load, a partial read and a `Chưa nạp:` line MUST NOT count.
- **FR-003**: One refusal MUST name all missing steps of the call: `icm-architect`, `asd-ste100` and research. For each skill, it MUST tell how to load it in that agent.
- **FR-004**: The system MUST compare the file and its folder with the current commit. It MUST NOT use the folders on the disk.
- **FR-005**: These files MUST NOT count: a file that Git ignores, an upstream file, a file outside a Git project and a deleted file.
- **FR-006**: If the skill is not installed, the edit MUST pass. The hook MUST write this to the log and tell the user one time in each session.

**End of the turn (`STOP-ICM-LOAD`)**

- **FR-007**: The system MUST find each structure file that the turn made or changed, with any method. It MUST include a commit and a move. It MUST compare with the commit at the start of the turn.
- **FR-008**: If there is such a file and the session did not load the skill, the hook MUST remind. The reminder MUST name a maximum of five files and tell the agent to examine them.
- **FR-009**: This item MUST be part of the one reminder of the turn.

**General**

- **FR-010**: The two codes MUST operate in Claude Code, Codex and Antigravity with the same scenarios. The only differences are the lines in section VI of the constitution.
- **FR-011**: The codes for `asd-ste100` and `icm-architect` MUST use the same functions for the load, the refusal, the notice and the log. There MUST NOT be a second copy.
- **FR-012**: The log MUST show which code refused or reminded, and which skill is not installed. It MUST NOT contain text of a file.
- **FR-013**: The current codes MUST keep their behavior. Hook failures MUST NOT stop the work.
- **FR-014**: The hook guides MUST describe the two codes and their known limits.

### Key Entities

- **Structure file**: the path, and its relation to a commit. The constitution gives the conditions.
- **Load**: the session and the skill. It is valid for the full session.
- **Missing step**: research or one of the two skills. A refusal has one or more missing steps.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Each acceptance scenario has a test for each agent, except for the differences in the constitution.
- **SC-002**: If one new behavior is broken on purpose, a minimum of one test fails. This is true for 100% of the new behaviors.
- **SC-003**: The hook finds the three types of real failure: one with a refusal, and two with a reminder at the end of the turn.
- **SC-004**: A session that loads the skill at the start gets 0 refusals and 0 reminders from the two codes.
- **SC-005**: The check before an edit takes less than 3 seconds.
- **SC-006**: The check that each code has a test names only the four codes that are out of scope.

## Assumptions

- `PROGRESS.md` gets no exemption. The owner did not answer FR-012 of spec 002, thus the constitution applies as written. A new `PROGRESS.md` in this repo needs the skill. The current `PROGRESS.md` is in the commit, thus an edit of it does not need the skill.
- An edit of an uncommitted structure file also needs the skill, also if it only changes a checkbox. The constitution permits such small edits only for a document.
- If the skill is not installed, `STOP-ICM-LOAD` does not remind, because a load is not possible. `STOP-STE` does the same.
- "This repo" is the Git repository that contains the hook source. This includes each of its worktrees, in any folder on the disk. A clone is a different project.
- The file names `CONTEXT.md` and `AGENTS.md` count only in upper case, as the constitution writes them.
- The two codes do not need `/speckit-clarify`. The constitution and the points above answer each question about the scope.

**Dependencies**

- Codex runs an installed copy of the hooks. After the work, the owner must install it again and approve it in `/hooks`.
- The work of [spec 003](../003-enforce-ste-documents/spec.md) is in the working tree, but not in a commit. This feature changes the same files.

**Out of scope**

- The codes START-NAMED, GATE-SKILL, GATE-NAMED and STOP-NAMED.
- A change to the constitution or to the skill.
- A check that the agent obeyed the skill after the load.
