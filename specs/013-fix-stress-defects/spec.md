# Feature Specification: Correct the defects of the stress cases

**Feature Branch**: `013-fix-stress-defects` (not created, the work is on `main`)

**Created**: 2026-12-31

**Status**: Complete

**Input**: User description: "Correct the 35 defects of the hooks that scripts/hook_stress.py shows (request of 2026-12-31)". The owner also decided that Codex (Astra 6.3) and Gemini (4 Neon) do the changes, and that Claude does the last check.

## Background

Codex, Gemini and Claude wrote 74 [stress cases](../../_shared/rule-hooks.md#stress-cases) on 2026-12-31. Each case quotes the constitution. 39 cases pass and 35 fail.

| Type | Cases | Effect |
|---|---|---|
| The hook misses an error | 23 | The agent does not do a step, and nobody sees it |
| The hook stops correct work | 12 | The agent does a step again, or learns to ignore the hook |

The constitution already has a rule for each of the 35 cases. Thus this feature changes no rule.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A step counts only if it happened (Priority: P1)

The agent must do research and use its code tools before an edit. A text that only contains the words of such a step does not open the edit.

**Why this priority**: A false pass makes the rule useless, and nobody sees it.

**Independent Test**: Play the cases of the research, language and pattern rules with text that only looks like the step.

**Acceptance Scenarios**:

1. **Given** no research, **When** the agent prints a text that contains a search command, **Then** the hook refuses the code edit.
2. **Given** no research, **When** the agent only reads or searches files of its own project, **Then** the hook refuses the code edit.
3. **Given** a web request that got an error page, **When** the agent edits code, **Then** the hook refuses the edit.
4. **Given** an earlier source, **When** the line `Nguồn cũ:` names a different source with an equal start, **Then** the hook refuses the edit.
5. **Given** no use of the language tool or of `ast-grep`, **When** the agent only prints that command, **Then** the hook refuses the edit.
6. **Given** an Antigravity edit with a list of changes, **When** a step is missing, **Then** the hook refuses it as a usual edit.

---

### User Story 2 - The end of the turn finds each open item (Priority: P1)

The agent ends a turn, and an item is open. Examples are a missing test, a failed document check, a new comment and a missing label. The hook reminds.

**Why this priority**: This check is the last one before the owner gets the work.

**Independent Test**: Play the cases of the end of the turn.

**Acceptance Scenarios**:

1. **Given** a test run that ran no test, **When** the turn ends, **Then** the hook reminds about the tests.
2. **Given** a passed test, **When** a deletion or a failed test command follows, **Then** the hook reminds about the tests.
3. **Given** a changed document or JSON file, **When** the agent commits it in the same turn, **Then** the document check still runs. This also applies to an extension with upper case letters.
4. **Given** a new comment, **When** it is in a script part of an HTML file or after a colon, **Then** the hook reminds about it.
5. **Given** a reply with the words "source" and "edge cases" only in its sentences, **When** the turn ends, **Then** the hook reminds.

---

### User Story 3 - Correct work continues (Priority: P1)

The agent did the step in a usual form of Windows, Markdown or its shell. The hook accepts the step.

**Why this priority**: An incorrect refusal costs time, and it teaches the agent to go around the hook.

**Independent Test**: Play the cases in which the hook must let the work pass.

**Acceptance Scenarios**:

1. **Given** a correct run of a tool through `cmd.exe`, with upper case letters or with an extension, **When** the agent edits code, **Then** the edit passes.
2. **Given** a full read of a skill with line numbers, **When** the agent edits code, **Then** the edit passes.
3. **Given** a search pattern that contains the text of a help option, **When** the agent makes the third equal change, **Then** the edit passes.
4. **Given** a line `Chưa nạp:` with Markdown around the name, **When** the agent edits a file, **Then** the edit passes.
5. **Given** a passed test with a space in its path, **When** the turn ends, **Then** the hook shows nothing about it. This also applies to text that only looks like a comment, and to Vietnamese text in quotes or in a link target.
6. **Given** a file that has the same content as before the turn, **When** the turn ends, **Then** the hook shows nothing about it.

---

### User Story 4 - The session start finds names and notes (Priority: P2)

The owner names an item or starts a session in a subfolder. The hook finds the item and the notes of the project.

**Why this priority**: Without it, the agent starts without the correct tool. But the owner can see this and repeat the name.

**Independent Test**: Play the cases of the session start and of the request.

**Acceptance Scenarios**:

1. **Given** a session in a subfolder, **When** it starts, **Then** the hook names the notes at the root of the project.
2. **Given** a request that names an item, **When** the name is a command with a dot, **Then** the hook names the item. This also applies to a name in Markdown underscores, and to a short form that starts with a common word.

---

### User Story 5 - The log has no known token (Priority: P1)

A command contains a token of a known service. The log shows only a mark in its place.

**Why this priority**: A token in the log can give access to an account of the owner.

**Independent Test**: Send commands with a made-up token of each known format and read the log.

**Acceptance Scenarios**:

1. **Given** a command with a token of a known service, **When** the hook writes the log, **Then** the log does not contain it. The services include GitLab, Hugging Face, npm, PyPI, Stripe, Google and AWS.

### Edge Cases

- Quotes in quotes, an escaped quote, and a quote that has no end.
- A real tool runs inside a quoted text, for example `bash -lc "tsc --noEmit"`.
- A test output that has one package without tests and one package with passed tests.
- An apostrophe in an English word before Vietnamese text, for example `the user's tài liệu`.
- An address with `//` in code, for example `https://example.com`.
- A name with underscores that is code, for example `__init__`.
- A project without Git, and a project folder below a different project.
- A reply that writes the two labels in bold, as a heading, in a list or in a table.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Each of the 35 cases that fail MUST pass for each of its agents.
- **FR-002**: Each case that passes now MUST still pass. This applies to the stress cases, the doctor cases and the tests.
- **FR-003**: No text of a case, an expected result or a rule of the constitution MUST change to get a pass.
- **FR-004**: Each corrected case MUST be in the hook doctor, with a break that it finds.
- **FR-005**: The new version MUST be compared with the old one on the real sessions of the three agents. Each difference in a decision MUST have a rule as its reason.
- **FR-006**: The hook MUST find a step in each usual form of a command that it found before.
- **FR-007**: The log MUST NOT show a token with one of the known formats in User Story 5.
- **FR-008**: The live hooks MUST NOT change before the new version passes its cases in a copy.
- **FR-009**: The hook guide MUST tell the limits that stay.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 74 of 74 stress cases pass. Before, 39 passed.
- **SC-002**: The hook doctor has no failure.
- **SC-003**: No difference in the replay of real sessions is a new false alarm.
- **SC-004**: The check before an edit takes less than 3 seconds. It is not slower than before by more than 10 percent.
- **SC-005**: The full doctor run takes 440 seconds or less. Before, it took 368 seconds.

## Assumptions

- The constitution stays at 11.0.0, because each case quotes a rule that exists.
- A hook reminds about work. It is not a security boundary. An agent that wants to go around it can still do so.
- The owner approves the Codex hooks again after the work, because the new copy has a new version.
- The changes of the local rules in the working tree belong to other work. This feature does not touch them.
