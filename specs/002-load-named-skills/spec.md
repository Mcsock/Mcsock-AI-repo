# Feature Specification: Load the named items and the code skills

**Feature Branch**: `002-load-named-skills` (not created, the work is on `main`)

**Created**: 2026-12-27

**Status**: Draft

**Input**: User description: "Finish the hooks of this repo with the full Spec Kit procedure. Build START-NAMED, GATE-SKILL, GATE-NAMED and STOP-NAMED for the three agents. Apply START-SKILL only to a subagent that can write code."

**Second input** (2026-12-27): "If I name an item that is in the ICM tables, the hook must also operate." The owner wrote this in Vietnamese.

## Background

[Constitution](../../.specify/memory/constitution.md) 5.1.0 had four codes without a hook: `START-NAMED`, `GATE-SKILL`, `GATE-NAMED` and `STOP-NAMED`. It also had one code that the hooks did not obey: `START-SKILL`. The hooks gave the full text of `karpathy-guidelines` and `ponytail` to the main session. The constitution defines "load" and "name". This spec does not repeat the definitions.

[Spec 004](../004-enforce-icm-load/spec.md) replaced the part of this spec about `GATE-ICM` and `STOP-ICM-LOAD`. Thus the numbers FR-008 and FR-014 are not in use. The other numbers did not change, because other documents refer to them.

The logs of real Claude sessions from 2026-12-24 to 2026-12-27 show:

| Observation | Number | Meaning |
|---|---|---|
| Spec Kit phases that the agent did by hand from a template | 2 | For `/speckit-specify`, the skill was not installed, and the agent did not say so |
| Requests that contain the name of a skill, tool or plugin | 18 of 76 | Only 10 name an item as the constitution defines it. The other 8 are agent names, common words or names in a link |

Constitution 6.0.0 adds a source of names: the ICM tables. These are the tables in the `CONTEXT.md` of `skills/`, `design/`, `mcp-servers/` and `tools/` of this repo. They give the name, the entry file and the use of each vendored repo. On 2026-12-27 they had 35 names. The hooks found only 12 of them in Claude Code and Codex, and 13 in Antigravity, because the others are not installed.

## Clarifications

### Session 2026-12-27

- Q: Can an agent create a new `PROGRESS.md` before it loads `icm-architect`? → A: No. The rule stays as it is.
- Q: Which command line tools count as a named item? → A: The CLIs that the owner installed, in `~/.local/bin` and in the global folder of npm.
- Q: In which projects do the names of the ICM tables count? → A: In all projects. A name that is also a software library or a common word needs a sign. The sign is `/` before it, or the word skill, tool or plugin next to it.
- Q: Must a check report a vendored repo that has no row in the table of its folder? → A: Yes. `check-icm.ps1` reports it.
- Q: Must the words be the exact name? → A: No. The match is loose. A name such as `speckit` counts for `spec-kit`.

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
8. **Given** an earlier request of the session started the named skill, **When** the agent edits a file, **Then** the edit passes. A plugin or a tool must start again in this request.

---

### User Story 2 - The code skills come at the first code edit (Priority: P1)

A new session starts with a short text. When the agent makes its first code edit, the hook stops it. The hook asks for `karpathy-guidelines` and `ponytail`. The agent loads the two skills and sends the edit again. A session that writes no code never loads them.

**Why this priority**: The hook now gives approximately 1,700 tokens to each session, also to a session that only answers a question. The constitution does not permit this.

**Independent Test**: Start a session and read its first text. Edit a code file, load the two skills, and edit again. Compact the session and edit again.

**Acceptance Scenarios**:

1. **Given** a new session, a `/clear` or a compaction, **When** the hook gives its text, **Then** the text has 2,000 characters or less. It has no content of a skill.
2. **Given** the main session did not load the two skills, **When** the agent edits code, **Then** the hook refuses. It names the missing skills. The same call sent again is also refused.
3. **Given** the main session loaded only one of them, **When** the agent edits a code file, **Then** the hook refuses. It names only the other skill.
4. **Given** the main session loaded the two skills, **When** the agent edits code in this request or in a later request, **Then** the edit passes.
5. **Given** a compaction after the load, **When** the agent edits a code file, **Then** the hook refuses until the session loads the two skills again. This does not apply to Antigravity.
6. **Given** a shell command changed code before the load, **When** the turn ends, **Then** the hook names the code files and the missing skills.
7. **Given** a session that changes no code, **When** the turn ends, **Then** the hook does not name the two skills.
8. **Given** a subagent that can write code, **When** it starts, **Then** it gets the content of the two skills. Its code edits do not need a load. A read-only subagent gets no content.
9. **Given** the content is longer than 9,500 characters, **When** a subagent starts, **Then** it gets the names of the skills. It gets no content.
10. **Given** one of the two skills is not installed, **When** the agent edits a code file, **Then** this code does not ask for that skill. The hook writes it to the log and tells the owner one time.

---

### User Story 3 - Tell the owner if a load is not possible (Priority: P2)

The named item is not installed, or only the owner can start it, or the owner only spoke about it. The agent writes one line `Chưa nạp: <name>, <reason>` and continues. The owner reads the line and decides.

**Why this priority**: Without this line, each wrongly found name stops the work. With it, an error costs only one line.

**Independent Test**: Name a skill that is not installed. The agent must say so before it edits a file.

**Acceptance Scenarios**:

1. **Given** the owner types `/name` of a skill that is not installed, **When** the agent edits a file and said nothing, **Then** the hook refuses.
2. **Given** a `Chưa nạp:` line with the correct name and a reason for each item, **When** the agent edits a file, **Then** the edit passes.
3. **Given** the `Chưa nạp:` line has no reason or a wrong name, **When** the agent edits a file, **Then** the hook still refuses.
4. **Given** the agent wrote `Chưa nạp: ponytail, <reason>` and the skill is installed, **When** it edits a code file, **Then** GATE-SKILL still refuses.
5. **Given** the `Chưa nạp:` line is only in the middle of the turn, **When** the last reply does not have it, **Then** the hook reminds. This applies to a turn that changed a file.

---

### User Story 4 - No interruption for other work (Priority: P2)

The owner asks a question, speaks about Codex as an agent, or uses "research" as a common word. The agent works as usual, and the hook does not ask for a load.

**Why this priority**: The owner removed the earlier hook set because of too many wrong refusals. 8 of the 18 requests with a name needed no load.

**Independent Test**: Play the old requests on this computer again. Compare the names that the hook finds with a list that was made by hand.

**Acceptance Scenarios**:

1. **Given** a request has "codex" or "research" as a common word, **When** the agent edits a file, **Then** no load is necessary. A common word has no `/` before it. It has no word skill, tool or plugin next to it.
2. **Given** the name is only in a link, a path or a pasted block, **When** the agent edits a file, **Then** no load is necessary.
3. **Given** the request "Chạy specify, gọi ／speckit-specify", **When** the agent started the skill `speckit-specify`, **Then** it is not necessary to run the command line tool `specify`.
4. **Given** a request names a skill but the turn changes no file, **When** the turn ends, **Then** the hook shows nothing.
5. **Given** a request names an item, **When** the agent edits a temporary file or a file outside a Git project, **Then** GATE-NAMED does not refuse.

---

### User Story 5 - The three agents obey the same rules (Priority: P3)

The owner gives the same task to Claude Code, Codex or Antigravity and gets the same behavior. The only differences are in the constitution.

**Why this priority**: The error occurred in Claude Code. The other two agents use the same core.

**Independent Test**: Run the same scenarios of the five codes for the three agents.

**Acceptance Scenarios**:

1. **Given** Codex or Antigravity read the full instruction file of a skill, **When** the agent edits a file, **Then** the edit passes. If it read only a part, the hook still refuses.
2. **Given** a run that Claude started in Antigravity, **When** the prompt names a skill, **Then** the three NAMED codes do not apply. GATE-SKILL applies.
3. **Given** Antigravity starts a session or a subagent, **When** the hook gives its text, **Then** the text has no content of a skill. A subagent must obey GATE-SKILL and load the two skills itself.
4. **Given** the hook of Codex or Antigravity cannot read the transcript, **When** the agent edits a file, **Then** the edit passes and the log shows `blind`.

---

### User Story 6 - A vendored repo is found by its name (Priority: P2)

The owner adds a repo to a vendored folder and writes one row in the table of that folder. From the next request, the owner can name the repo in each project. The agent then opens the entry file from the table, also if the repo is not installed.

**Why this priority**: 23 of the 35 names in the tables had no effect. The owner must not install a repo only to name it.

**Independent Test**: Add a row for a repo that is not installed. Name the repo in a request in another project. Edit a file, read the entry file, and edit again.

**Acceptance Scenarios**:

1. **Given** a row for a repo that is not installed, **When** a request names it, **Then** the agent gets one line. The line has the name and the full path of the entry file.
2. **Given** the agent did not read the entry file, **When** it edits a project file, **Then** the hook refuses. If it read only a part of the file, the hook also refuses.
3. **Given** the agent read the full entry file in this session, **When** it edits a project file, **Then** the edit passes. At the end of the turn, the hook does not remind.
4. **Given** the entry file is the `SKILL.md` of an installed skill with another name, **When** the agent loads that skill, **Then** the edit passes. In Claude Code, a read of the file by hand does not count.
5. **Given** a request in another project, **When** it has `tailwindcss`, `three.js` or `motion` as the name of a library, **Then** no load is necessary. With `/` before the name or the word skill, tool or plugin next to it, the name counts.
6. **Given** an item in the table of `mcp-servers/`, **When** the agent calls a tool of the server with that name, **Then** the edit passes.
7. **Given** a vendored repo with no row in its table, **When** the document check runs, **Then** it fails and names the repo.

### Edge Cases

- **A name in a table and an installed skill with the same name**: the installed skill has priority. The rules of a skill apply.
- **A name in two tables**: it is one item. The first table gives the entry file.
- **The entry file does not exist, or the row has no link**: the item is not here. The agent writes the `Chưa nạp:` line. The link check reports the incorrect link.
- **This repo is not at its place, or a table is not readable**: the hook uses the other lists. It does not refuse because of this.
- **An entry file that is too long for one read**: the agent writes the `Chưa nạp:` line. The largest entry file for this rule has 30,000 characters, and one read shows all of it.
- **More than one missing step** (research, a code skill, a document skill, a named item): one refusal names all missing steps. A skill that two codes need is named one time.
- **The start of a skill fails or is denied**: this is not a load.
- **The skill started, but the transcript is not updated yet**: the hook must not refuse.
- **A name that contains another name** (`speckit-specify` and `specify`): only the longest name at that position counts.
- **A name with two types** (`graphify` is a skill and a CLI): one load of the two is sufficient.
- **The owner says not to use a skill**: the agent writes `Chưa nạp: <name>, the owner said not to use it`.
- **An automatic message** (end of background work): this is not a new request. It does not add or remove names.
- **An app puts a note in tags before the text of the owner** (`<system-reminder>`): this is a new request. The hook ignores the text in the tags. Only a message with no text outside its tags is automatic.
- **A second message of the owner while the turn is open**: its names are added to the names of the request.
- **A `/` command of the agent program itself** (`/compact`, `/clear`): this is not a named item.
- **A path that starts with `/`** (`/tmp/x`): this is not a named item.
- **A session after compaction or resume**: a named skill that was loaded before still counts for GATE-NAMED and STOP-NAMED. For GATE-SKILL, only a load after the last compaction counts.
- **A subagent loads a named item**: this counts for the request. For GATE-SKILL, only a load in the main session counts.
- **A subagent changes code with a shell command**: the main session does not need the two code skills for it. The hook uses the period in which the subagent did work.
- **The hook cannot read the list of skills, plugins or tools**: the hook uses the lists that it can read. A `/name` command still counts.

## Requirements *(mandatory)*

### Functional Requirements

**Find the names**

- **FR-001**: The system MUST take names from the words that the owner typed, also from the text after a `/` command. It MUST ignore pasted blocks, code blocks, links, paths and text that the system added.
- **FR-002**: The name list MUST come from the items on the computer at that time. These are user skills, project skills, plugins, CLIs, MCP servers and the ICM tables (FR-027). If the user installs or removes a skill, a change to the hook MUST NOT be necessary. Only the CLIs that the owner installed count: `~/.local/bin` and the global folder of npm. Other programs, for example `git` and `python`, MUST NOT count.
- **FR-003**: The list of common words, agent names and library names MUST contain `research`, `run`, `docs`, `specify`, `um`, `codex`, `gemini`, `claude`, `npm` and `npx` as a minimum. It MUST also contain the libraries of the ICM tables: `astryx`, `excalidraw`, `magicui`, `manim`, `motion`, `rembg`, `shadcn-ui`, `tailwindcss` and `three.js`. There MUST be one place to edit it for the three agents.
- **FR-004**: If names overlap, the system MUST count only the longest name at that position.
- **FR-005**: The command `/name` MUST count also if no item on the computer has that name.

- **FR-027**: Each name in the first column of an ICM table MUST count, in each project, also if the item is not installed. If the owner adds, changes or removes a row, a change to the hook MUST NOT be necessary.
- **FR-031**: The separator in a name MUST NOT be important for each kind of item. `spec-kit`, `spec kit` and `speckit` are equal.
- **FR-032**: For a name in an ICM table, a short form and one incorrect letter MUST also count, as the constitution defines them. A short form that fits two items MUST NOT count.

**Start of the turn (`START-NAMED`)**

- **FR-006**: If the request names items, the agent MUST get one line for each name. The line has the correct name and how to load it. If the item is not installed, the line says so. If there are no names, the hook MUST show nothing.

**Before a file edit (`GATE-NAMED`, `GATE-SKILL`)**

- **FR-007**: This applies to a request that names items. The system MUST refuse an edit of a project file if no named item is loaded and a name has no `Chưa nạp:` line. All file types count, not only code.
- **FR-009**: One refusal MUST name all missing steps and how to do each step.
- **FR-010**: A `Chưa nạp:` line MUST have the correct name and a reason. If not, it does not count. It MUST NOT open GATE-SKILL, GATE-ICM or GATE-STE.
- **FR-011**: `GATE-NAMED` MUST NOT refuse a temporary file or a file outside a Git project.
- **FR-012**: `GATE-ICM` MUST continue to refuse a new `PROGRESS.md` in this repo before a load of `icm-architect`. There is no exemption.
- **FR-020**: If the main session did not load `karpathy-guidelines` and `ponytail`, the system MUST refuse an edit of a code file. The refusal names only the skills that are missing.
- **FR-021**: A load of the two code skills MUST be valid until the next compaction. A load by a subagent MUST NOT count for the main session.
- **FR-022**: If a code skill is not installed, the edit MUST pass without it. The hook MUST write this to the log and tell the owner one time in each session.
- **FR-023**: `GATE-SKILL` MUST NOT apply to a subagent of Claude Code or Codex, because START-SKILL gave it the content. In Antigravity, each conversation MUST load the two skills itself.

- **FR-028**: This applies to an item of an ICM table if no installed skill has its name. If its entry file is the `SKILL.md` of an installed skill, a load of that skill MUST count. If not, a read of the full entry file MUST count for the full session. A read of a part MUST NOT count.
- **FR-029**: A use of the plugin, CLI or MCP server with the name of the item MUST also count for the request. For an item in the table of `mcp-servers/`, this MUST also apply if the hook cannot find the server in a config file.

**Start of a session or a subagent (`START-SKILL`)**

- **FR-024**: The text at a session start MUST have a maximum of 2,000 characters. It MUST NOT contain the content of a skill. It MUST tell that the two code skills are necessary before the first code edit.
- **FR-025**: A subagent that can write code MUST get the content of the two skills in Claude Code and Codex. If the content is longer than 9,500 characters, it MUST get their names. A read-only subagent MUST NOT get the content.

**End of the turn (`STOP-NAMED`, `GATE-SKILL`)**

- **FR-013**: This applies to a turn that changed a file. If a name is not loaded and the last reply has no line for it, the hook MUST remind and give the names.
- **FR-015**: These reminders MUST be part of the one reminder of the turn. They MUST NOT cause a second reminder.
- **FR-026**: This applies to code that changed when the main session had no valid load of the two skills. The hook MUST name the files and the skills at the end of the turn. A change by a subagent MUST NOT count.

**General**

- **FR-016**: The five codes MUST operate in Claude Code, Codex and Antigravity. The only differences are the lines in the constitution.
- **FR-017**: The log MUST show which code reminded or refused, which names were found and which names are missing. The log MUST NOT contain the text of the request.
- **FR-018**: The other codes MUST keep their behavior. One exception: a refusal can contain more missing steps.
- **FR-019**: The hook guides of the three agents and the global rules MUST describe the new behavior and the known limit. The hook knows that a skill was started. It does not know that the agent did each step of the skill.

- **FR-033**: For an item of an ICM table without an installed skill, a load of an installed skill of the same family MUST count. For `spec-kit`, these are the `speckit-*` skills.
- **FR-030**: `check-icm.ps1` MUST fail if a vendored repo has no row in the table of its folder. It MUST name each such repo.

### Key Entities

- **Named item**: the correct name, the types (skill, plugin, tool, table item), and if it is installed for this agent. A table item also has an entry file. It belongs to one request.
- **Load**: the name, the time, and if there was an error. A skill is valid for the full session. A full read of an entry file is also valid for the full session. A code skill is valid until the next compaction. A plugin or tool is valid only for the request.
- **`Chưa nạp:` line**: the name and the reason. It belongs to one request.
- **Missing step**: research, a code skill, a document skill or a named item. A refusal has one or more missing steps.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Each code has a minimum of one scenario for each agent. If a new behavior is broken on purpose, the tests find it in 100% of the cases.
- **SC-002**: For the old requests on this computer, the system finds each request that names an item. It finds no name in a request that names none. A person makes the list for the comparison by hand.
- **SC-003**: A turn that loaded all items at the start gets 0 refusals and 0 reminders from the five codes.
- **SC-004**: The text at a session start has 2,000 characters or less for the three agents.
- **SC-005**: The check at the start of the turn and the check before a file edit each take less than 3 seconds.
- **SC-006**: The hook doctor shows 0 known gaps and 0 failures of behavior for the five codes.
- **SC-008**: For the three agents, the system finds 35 of the 35 names of the ICM tables. A library name has `/` before it, or the word skill, tool or plugin next to it.
- **SC-007**: After one week, a code is removed if more than half of its reminders are wrong, as the constitution says.

## Assumptions

- The rules apply to all projects on the computer.
- The name of a skill family counts only if an ICM table has it. For example, `speckit` is `spec-kit`.
- A named item counts if it is on the computer, also if it is not installed for the agent that runs. If it is not in an ICM table, the agent then writes the `Chưa nạp:` line.
- One word of a longer name does not count, because it is frequently a usual word. For `google-demo-lab`, the word "demo" does not count.
- The names of skills, plugins and CLIs that are not in a table have no short forms. They are frequently usual words, for example "claude code" in `git-guardrails-claude-code`.
- Codex and Antigravity load a skill when they read its instruction file. The documentation and the real transcripts agree with this ([research.md](research.md) R1).
- A command that the owner types for a skill in Codex (`$name`) or Antigravity (`/name`) is a name, but not a load. No record of it was found. The agent must read the file.
- The old requests are only for a measurement on this computer. The test scenarios in the repo use new sentences. They do not copy the log.
- The hook does not refuse a shell command that writes a file. The constitution already decided this. The check is at the end of the turn.

**Dependencies**

- The Codex hook runs copies. After the work, the owner must install again and approve in `/hooks`.
- The tool filter of Antigravity changes. The owner must install that hook again.

**Out of scope**

- A change of `GATE-ICM` and `STOP-ICM-LOAD`. The owner keeps their behavior (FR-012).
- A check that the agent did each step of a skill after the load.
- The automatic installation of a missing skill.
- The automatic addition of a row to an ICM table.
