# Feature Specification: Load the named skill, tool or plugin

**Feature Branch**: `002-load-named-skills` (not created, the work is on `main`)

**Created**: 2026-12-27

**Status**: Draft

**Input**: User description: "Chạy specify. Gọi ／speckit-specify cho cả năm mã mới, chưa sửa mã hook"

## Background

[Constitution](../../.specify/memory/constitution.md) 4.2.0 had five new codes without a hook: `START-NAMED`, `GATE-ICM`, `GATE-NAMED`, `STOP-ICM-LOAD`, `STOP-NAMED`. The constitution defines "load", "name" and "structure file". This spec does not repeat the definitions.

The logs of real Claude sessions from 2026-12-24 to 2026-12-27 show:

| Observation | Number | Meaning |
|---|---|---|
| Consecutive turns that made documents before a load of `icm-architect` | 3: one with the file edit tool, two with shell commands | A refusal before the edit is not sufficient. The hook must also check at the end of the turn |
| Spec Kit phases that the agent did by hand from a template | 2 | For `/speckit-specify`, the skill was not installed, and the agent did not say so |
| Requests that contain the name of a skill, tool or plugin | 18 of 76 | Only 10 name an item as the constitution defines it. The other 8 are agent names, common words or names in a link |
| New `.md` files that `GATE-ICM` would refuse | 2: `constitution.md` and `PROGRESS.md` | The first refusal is correct. The second file is a usual checkpoint file |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A named item is really started (Priority: P1)

The owner names a skill, tool or plugin in the request. The agent immediately knows the correct name and how to start it. It starts the item at the first step that needs it. Then it edits files. The agent does not read the document of the item and copy the steps by hand.

**Why this priority**: The owner had to report this error many times. Work by hand misses checks in the skill, and the owner does not see this.

**Independent Test**: Give a request with the name of a skill. Let the agent edit a file before it starts the skill. Then start the skill and edit again.

**Acceptance Scenarios**:

1. **Given** a request names an installed skill, **When** the agent starts the turn, **Then** it gets one line. The line has the correct name and how to start it, but not the content of the skill.
2. **Given** the agent did not start that skill, **When** it edits a file of the project, **Then** the hook refuses and names the skill. The same call sent again is also refused.
3. **Given** the agent only read the instruction file of the skill, **When** it edits a file in Claude Code, **Then** the hook still refuses.
4. **Given** the agent started the skill without an error, **When** it edits a file, **Then** the edit passes.
5. **Given** the owner typed the `/` command of the skill, **When** the agent edits a file, **Then** the edit passes without a second start.
6. **Given** a request names two skills, **When** the agent starts the first skill and edits a file, **Then** the edit passes. If the second skill is not started at the end of the turn, the hook reminds.
7. **Given** a request names a command line tool, **When** the agent runs that tool and then edits a file, **Then** the edit passes.

---

### User Story 2 - Load icm-architect before a new structure (Priority: P1)

The agent will create a document or a folder for documents, possibly in a Spec Kit phase. It must first load `icm-architect`, also if the owner does not name it.

**Why this priority**: This is the original request of the owner. Three consecutive turns ignored the pointer line in `AGENTS.md`.

**Independent Test**: Play the three failed turns again. The hook must refuse or remind in each turn.

**Acceptance Scenarios**:

1. **Given** the session did not load `icm-architect`, **When** the agent creates a structure file with an edit tool, **Then** the hook refuses and names the skill.
2. **Given** a shell command made the folder, **When** the agent creates the first `.md` file in it, **Then** the hook still refuses.
3. **Given** the agent created structure files with a shell command or a script, **When** the turn ends, **Then** the hook reminds. The agent must load the skill and examine those files.
4. **Given** the session loaded `icm-architect`, **When** the agent creates more structure files later, **Then** there is no refusal and no reminder.
5. **Given** a different project, **When** the agent edits an old `.md` file, **Then** the hook does not ask for `icm-architect`. The same applies to a usual new `.md` file in an old folder.

---

### User Story 3 - Tell the owner if a load is not possible (Priority: P2)

The named item is not installed, or only the owner can start it, or the owner only spoke about it. The agent writes one line `Chưa nạp: <name>, <reason>` and continues. The owner reads the line and decides.

**Why this priority**: Without this line, each wrongly found name stops the work. With it, an error costs only one line.

**Independent Test**: Name a skill that is not installed. The agent must say so before it edits a file.

**Acceptance Scenarios**:

1. **Given** the owner types `/name` of a skill that is not installed, **When** the agent edits a file and said nothing, **Then** the hook refuses.
2. **Given** the agent wrote a `Chưa nạp:` line with the correct name and a reason, **When** it edits a file, **Then** the edit passes.
3. **Given** the `Chưa nạp:` line has no reason or a wrong name, **When** the agent edits a file, **Then** the hook still refuses.
4. **Given** the agent wrote `Chưa nạp: icm-architect` and the skill is installed, **When** it creates a structure file, **Then** the hook still refuses.
5. **Given** the `Chưa nạp:` line is only in the middle of the turn, **When** the last reply does not have it, **Then** the hook reminds. This applies to a turn that changed a file.

---

### User Story 4 - No interruption for other work (Priority: P2)

The owner asks a question, speaks about Codex as an agent, or uses "research" as a common word. The agent works as usual, and the hook does not ask for a load.

**Why this priority**: The owner removed the earlier hook set because of too many wrong refusals. 8 of the 18 requests with a name needed no load.

**Independent Test**: Play the 76 old requests again. Compare the names that the hook finds with the list that was made by hand.

**Acceptance Scenarios**:

1. **Given** a request has "codex" or "research" as a common word, **When** the agent edits a file, **Then** no load is necessary. A common word has no `/` before it. It has no word skill, tool or plugin next to it.
2. **Given** the name is only in a link, a path or a pasted block, **When** the agent edits a file, **Then** no load is necessary.
3. **Given** the request "Chạy specify, gọi ／speckit-specify", **When** the agent started the skill `speckit-specify`, **Then** it is not necessary to run the command line tool `specify`.
4. **Given** a request names a skill but the turn changes no file, **When** the turn ends, **Then** the hook shows nothing.

---

### User Story 5 - The three agents obey the same rules (Priority: P3)

The owner gives the same task to Claude Code, Codex or Antigravity and gets the same behavior. The only differences are in the constitution.

**Why this priority**: The error occurred in Claude Code. The other two agents use the same core and can get the change later.

**Independent Test**: Run the same scenarios of the five codes for the three agents.

**Acceptance Scenarios**:

1. **Given** Codex or Antigravity read the full instruction file of the named skill, **When** the agent edits a file, **Then** the edit passes. If it read only a part, the hook still refuses.
2. **Given** a run that Claude started in Antigravity, **When** the prompt names a skill, **Then** the three NAMED codes do not apply.

### Edge Cases

- **More than one missing step** (research, `icm-architect`, a named item): one refusal names all missing steps.
- **The start of a skill fails or is denied**: this is not a load.
- **The skill started, but the transcript is not updated yet**: the hook must not refuse.
- **The agent commits during the turn**: at the end of the turn, the hook must still see the structure files from that turn.
- **A project without a commit**: an `.md` file in the root counts only if it is `CONTEXT.md` or `AGENTS.md`.
- **A move of a document folder to a new name**: these are new structure files, because this is work for ICM.
- **The owner adds a file between two requests**: this does not count for the agent.
- **A name that contains another name** (`speckit-specify` and `specify`): only the longest name at that position counts.
- **A name with two types** (`graphify` is a skill and a CLI): one load of the two is sufficient.
- **The owner says not to use a skill**: the agent writes `Chưa nạp: <name>, the owner said not to use it`.
- **An automatic message** (end of background work, message from another session): this is not a new request. It does not add or remove names.
- **A session after compaction or resume**: a skill that was loaded before still counts.
- **A subagent**: a load in the main session or in its subagent counts.
- **`icm-architect` is not installed**: the edit passes, and the hook writes to the log.
- **The hook cannot read the transcript or the skill list**: the edit passes, and the hook writes to the log.

## Requirements *(mandatory)*

### Functional Requirements

**Find the names**

- **FR-001**: The system MUST take names from the words that the owner typed, also from the text after a `/` command. It MUST ignore pasted blocks, links, paths and text that the system added.
- **FR-002**: The name list MUST come from the items on the computer at that time: user skills, project skills, plugins, CLIs and MCP servers. If the user installs or removes a skill, a change to the hook MUST NOT be necessary.
- **FR-003**: The list of common words MUST contain `research`, `run`, `docs`, `specify` and `um` as a minimum. There MUST be one place to edit it for the three agents.
- **FR-004**: If names overlap, the system MUST count only the longest name at that position.
- **FR-005**: The command `/name` MUST count also if no item on the computer has that name.

**Start of the turn (`START-NAMED`)**

- **FR-006**: If the request names items, the agent MUST get one line for each name. The line has the correct name and how to load it. If the item is not installed, the line says so. If there are no names, the hook MUST show nothing.

**Before a file edit (`GATE-NAMED`, `GATE-ICM`)**

- **FR-007**: This applies to a request that names items. If no named item is loaded or has a `Chưa nạp:` line, the system MUST refuse an edit of a project file. All file types count, not only code.
- **FR-008**: If the session did not load `icm-architect`, the system MUST refuse a new structure file.
- **FR-009**: One refusal MUST name all missing steps, also research, and how to do each step.
- **FR-010**: A `Chưa nạp:` line MUST have the correct name and a reason. If not, it does not count. It MUST NOT open `GATE-ICM`.
- **FR-011**: These two codes MUST NOT refuse a temporary file or a file outside a Git project.
- **FR-012**: In this repo, a new `PROGRESS.md` file [NEEDS CLARIFICATION: is `PROGRESS.md` exempt from `GATE-ICM` and `STOP-ICM-LOAD`? The constitution counts it as a structure file].

**End of the turn (`STOP-NAMED`, `STOP-ICM-LOAD`)**

- **FR-013**: This applies to a turn that changed a file. If a name is not loaded and the last reply has no line for it, the hook MUST remind and give the names.
- **FR-014**: A structure file can come from any method in the turn, also in a commit. If the session did not load `icm-architect`, the hook MUST remind and name the files.
- **FR-015**: These two reminders MUST be part of the one reminder of the turn. They MUST NOT cause a second reminder.

**General**

- **FR-016**: The five codes MUST operate in Claude Code, Codex and Antigravity. The only differences are the lines in the constitution.
- **FR-017**: The log MUST show which code reminded or refused, which names were found and which names are missing. The log MUST NOT contain the text of the request.
- **FR-018**: The current codes MUST keep their behavior. One exception: a refusal of `GATE-RESEARCH` can contain more missing steps.
- **FR-019**: The hook guides of the three agents MUST describe the five new codes and the known limit. The hook knows that a skill was started. It does not know that the agent did each step of the skill.

### Key Entities

- **Named item**: the correct name, the type (skill, plugin, tool), and if it is installed. It belongs to one request.
- **Load**: the name, the time, and if there was an error. A skill is valid for the full session. A plugin or tool is valid only for the request.
- **`Chưa nạp:` line**: the name and the reason. It belongs to one request.
- **New structure file**: the path, and the turn in which it appeared.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Play the three failed turns again. The hook finds all 3: 1 refusal and 2 reminders at the end of the turn.
- **SC-002**: For the 76 old requests, the system finds all 10 requests that name an item. It finds no name in the other 66 requests.
- **SC-003**: A turn that loaded all items at the start gets 0 refusals and 0 reminders from the five codes.
- **SC-004**: Each code has a minimum of one scenario for each agent. If a code is broken on purpose, the tests find it in 100% of the cases.
- **SC-005**: The check at the start of the turn and the check before a file edit each take less than 3 seconds.
- **SC-006**: Each agent has one real sample session. It shows one correct refusal, and then an edit that passes after a load.
- **SC-007**: After one week, a code is removed if more than half of its reminders are wrong, as the constitution says.

## Assumptions

- The rules apply to all projects on the computer. Only the condition "each new `.md` file" is for this repo alone.
- The name of a skill family (`speckit` alone) does not count, because it does not identify one skill.
- Codex and Antigravity load a skill when they read its instruction file. The Codex logs on this computer agree with this. For Antigravity, this comes only from the way the hook sees file reads. Check it again in the plan phase.
- The 76 old requests are only for a measurement on this computer. The test scenarios in the repo use new sentences. They do not copy the log.
- The hook does not refuse a shell command that writes a file. The constitution already decided this. The check is at the end of the turn.

**Dependencies**

- If `PROGRESS.md` becomes exempt, the constitution must change before the hook code.
- The Codex hook runs copies. After the work, the owner must install again and approve in `/hooks`.

**Out of scope**

- A check that the agent did each step of a skill after the load.
- The automatic installation of a missing skill.
