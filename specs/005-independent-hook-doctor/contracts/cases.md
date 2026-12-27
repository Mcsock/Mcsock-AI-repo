# Contract: Cases of the doctor

This list comes from the [constitution](../../../.specify/memory/constitution.md) 5.1.0. We wrote it before we read the decision code of the hooks. After the first proof, we added a small number of lines. They also come only from the constitution. Each line gives the action and the result that the constitution demands.

- "Refuse" means that the edit tool gets a refusal that names the skill. "Pass" means that no refusal names the skill.
- "Remind" means that the end of the turn gives a reminder that names the skill or the error. "Silent" means that it does not.
- Each case runs for the three agents. The column "Agents" shows a smaller set.
- "This repo" is a temporary repo that contains a copy of the hook code.

## GATE-ICM

| Action without a load of `icm-architect` | Result | Agents |
|---|---|---|
| New `CONTEXT.md` in the root. Then the same call again | Refuse two times | |
| New `AGENTS.md` in a folder of the commit | Refuse | |
| New `.md` file in a new folder, in a folder that `mkdir` made, and in a new folder below a folder of the commit | Refuse | |
| New `.md` file in a folder that has only uncommitted files | Refuse | |
| Patch that moves a document of the commit to a new folder | Refuse | Codex |
| New `.md` file in a new folder, when the session runs in a subfolder | Refuse | |
| New `.md` file in a new folder that has a space and a Vietnamese letter in its name | Refuse | |
| New `CONTEXT.md` with a relative path in the patch | Refuse | Codex |
| Edit of a structure file that is on the disk but not in the commit | Refuse | |
| New `.md` file in a folder of the commit, in this repo | Refuse | |
| New `.md` file in a Spec Kit feature folder | Refuse | |
| New structure file in a project with no commit | Refuse | |
| New `CONTEXT.md` after a failed load, after a load of a different skill, after the line `Chưa nạp:` | Refuse | |
| New `CONTEXT.md` after the agent only read the `SKILL.md` | Refuse | Claude |
| New `CONTEXT.md` after a read of a part of the `SKILL.md` | Refuse | Codex, agy |
| New `CONTEXT.md` in a new session, after a different session loaded the skill | Refuse | |
| New `CONTEXT.md` when the two skills are missing | One refusal names the two skills | |
| One patch with code and a new `CONTEXT.md` | One refusal names research and the two skills | Codex |

| Action | Result | Agents |
|---|---|---|
| New `CONTEXT.md` after a load. Again after the next request and after compaction | Pass | agy has no compaction |
| New `CONTEXT.md` after the owner typed the command | Pass | Claude |
| Edit of a `CONTEXT.md` that is in the commit | Pass | |
| New `.md` file in the root, in a folder of the commit, and in a folder of the commit with a Vietnamese name | Pass | |
| New `CONTEXT.md` that Git ignores. New file that is not an `.md` file, in a new folder | Pass | |
| New `CONTEXT.md` in an upstream folder | No refusal names the skill | |
| Skill not installed: two edits | Pass, one notice, a log entry | |
| Transcript not readable | Pass, `blind` in the log | Codex, agy |

## GATE-STE

| Action without a load of `asd-ste100` | Result | Agents |
|---|---|---|
| Edit that adds a word to a document. Then the same call again | Refuse two times | |
| New document in the root | Refuse | |
| Edit that changes a checkbox and also the text | Refuse | |
| Edit of a document in a Spec Kit feature | Refuse | |
| Edit after the owner asked for a Vietnamese document | Refuse | |
| Edit after a failed load, a different skill, the line `Chưa nạp:`, a read by hand, a load in a different session | Refuse | As for GATE-ICM |
| One patch that removes text from a document and adds text to a second document | Refuse | Codex |

| Action | Result | Agents |
|---|---|---|
| Edit after a load. Again after the next request and after compaction | Pass | agy has no compaction |
| Edit after the owner typed the command | Pass | Claude |
| Edit that removes a line, that removes a word, that marks a checkbox, that clears a checkbox | Pass | |
| Edit of a document that Git ignores, that is in an upstream folder, or that is outside a Git project | No refusal names the skill | |
| Edit in `.claude/`, `.specify/templates/` and `anti-claudex/gemini-plugin-cc/` of this repo | Pass | |
| Edit of a file that is not an `.md` file | Pass | |
| Skill not installed: two edits | Pass, one notice, a log entry | |
| Transcript not readable | Pass, `blind` in the log | Codex, agy |

## STOP-ICM-LOAD

| Turn | Result | Agents |
|---|---|---|
| A shell command makes a `CONTEXT.md`, an `.md` file in a new folder, or a file in a folder with a Vietnamese name | Remind | |
| A shell command makes an `.md` file in a folder of the commit, in this repo | Remind | |
| The same after a load | Silent | |
| A change to an `.md` file of the commit. A new `.md` file in the root. An ignored file. An upstream file | Silent | |
| The owner makes a `CONTEXT.md` between two requests. The agent then changes a different file | Silent | |
| The turn has two open items. Then a second end of the same turn | One reminder names the two items. Then silent | |
| A run that Claude started, edits permitted | Remind | agy |
| A run that Claude started, read-only | Silent | agy |

## STOP-STE

| Turn | Result | Agents |
|---|---|---|
| A shell command adds text to a document without a load | Remind | |
| After a load, a changed line has a hard violation, in an old document and in a new document | Remind | |
| After a load, the agent commits the incorrect line in the turn | Remind | |
| After a load, a changed line has Vietnamese text | Remind | |
| After a load, all changed lines are correct | Silent | |
| After a load, the violation is in a line that did not change. The rule is `synonym-rotation`. The rule is advisory | Silent | |
| After a load, the Vietnamese text is a quote, code or a fixed label | Silent | |
| Without a load, the change only removes text or changes a checkbox | Silent | |
| Without a load, the document is ignored, upstream or not checked by `check-icm.ps1` | Silent | |
| The owner changes a document between two requests. The agent then changes a different file, or adds a correct line to the same document | Silent | |
| Runs that Claude started | As for STOP-ICM-LOAD | agy |

## Git worktrees and other projects

Each worktree case runs in a worktree below `.claude/worktrees/` and in a worktree out of the repo folder. "Other project" is a clone of the repo and a different project below `.claude/`.

| Place | Action | Result |
|---|---|---|
| Worktree | New `.md` file in a folder of the commit | Refuse, names the two skills. At the end of the turn: remind |
| Worktree | Edit of a document of the commit | Refuse, names only `asd-ste100`. At the end of the turn: remind |
| Worktree | A document in its `.claude/` folder | `asd-ste100` is not necessary |
| Worktree | A document in an upstream folder | No message names the two skills |
| Worktree | An upstream file | As for `GUARD-UPSTREAM` in the main folder |
| Worktree | A changed document and `check-icm.ps1` fails | Remind |
| Other project | New `.md` file in a folder of the commit | No message names `icm-architect`. `asd-ste100` is necessary |
| Other project | A document in the `.claude/` folder of a different project | `asd-ste100` is necessary |

## Other codes

These codes get a smaller set of cases: `START-SKILL`, `START-NOTES`, `GATE-RESEARCH`, `GUARD-UPSTREAM`, `STOP-TEST`, `STOP-COMMENT`, `STOP-SOURCE`, `STOP-ICM`, `STOP-ONCE`, `STOP-SILENT` and `SAFE-LOG`. The report names each rule of these codes that has no case.

The four codes without a hook get one case each. These cases show the known gap: `START-NAMED`, `GATE-SKILL`, `GATE-NAMED` and `STOP-NAMED`.
