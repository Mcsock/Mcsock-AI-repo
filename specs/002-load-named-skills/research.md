# Research: Load the named items and the code skills

The date of each finding is 2026-12-27. The versions are Claude Code in the desktop app, Codex CLI 0.180.0 and agy 1.6.4.

## R1. How Antigravity loads a skill

**Decision**: A full read of `SKILL.md` with `read_file` or a command is the load in Antigravity. This is the rule that spec 003 and spec 004 use.

**Rationale**: The [documentation of Google](https://antigravity.google/docs/skills) tells that the agent reads the full `SKILL.md` when a skill is useful. It names no tool for a load. The real transcripts on this computer agree: the agent read `karpathy-guidelines` and `ponytail` with `read_file`. There is no other type of skill record.

**Limit**: The CLI makes a `/` command from each skill. The documentation does not tell what this command puts in the context, and no transcript shows it. Thus the hook does not count a typed command as a load in Antigravity.

## R2. How to give text at the start of a request

**Decision**: Claude Code and Codex get `hookSpecificOutput.additionalContext` for `UserPromptSubmit`. Antigravity gets `injectSteps` with a `systemMessage` for `PreInvocation`.

**Rationale**: The [hook documentation of Antigravity](https://antigravity.google/docs/hooks) permits `injectSteps` in `PreInvocation`. The text stays in the history. Thus the hook must send it only for a new request. The [output schema of Codex](https://github.com/openai/codex/tree/main/codex-rs/hooks/schema/generated) has `additionalContext` for `UserPromptSubmit`.

## R3. Compaction

**Decision**: A load of a code skill ends at a compaction. Claude Code writes the record `compact_boundary` in the transcript. Codex sends `SessionStart` with the source `compact`, and the hook keeps the time. Antigravity has no such event.

**Alternatives considered**: One mark for the session, as for `icm-architect`. The constitution does not permit it for the code skills.

## R4. Subagents

**Decision**: In Claude Code and Codex, an edit with `agent_id` does not need GATE-SKILL. In Antigravity, each conversation must load the two skills itself.

**Rationale**: The input schema of Codex has `agent_id` and `agent_type` for `PreToolUse` and `PostToolUse`. The hook log of this computer shows a different conversation id for each subagent of Antigravity. A subagent has its own context. Thus a load in the main session does not help it.

**Which subagents are read-only**: In Claude Code, the hook has a list of the types that cannot write code. Codex has the types `default`, `worker` and `explorer`. OpenAI does not tell that one of them is read-only, and each one gets the sandbox of the main session. Thus all of them get the content.

**Code that a subagent changed with a shell command**: The hook cannot see who wrote a file. It compares the time of the change with the period in which a subagent did work. A change in that period does not count for the main session.

## R5. Where the names come from

**Decision**: The hook reads folders and settings at each new request. It keeps the found items in the state of the turn.

| Item | Claude Code | Codex | Antigravity |
|---|---|---|---|
| User skill | `~/.claude/skills` | `~/.codex/skills`, `~/.agents/skills` | `~/.gemini/config/skills`, `~/.agents/skills` |
| Project skill | `.claude/skills` | `.agents/skills` | `.agents/skills` |
| Plugin | `installed_plugins.json` | `[plugins]` in `config.toml` and the plugin cache | `~/.gemini/config/plugins` |
| MCP server | `~/.claude.json`, `.mcp.json` | `[mcp_servers]` in `config.toml` | `mcp_config.json` |
| CLI | `~/.local/bin` and the global folder of npm | the same | the same |

A user skill of a different agent also counts as a name. The line at the start then tells that this agent does not have it. Plugins and MCP servers of a different agent do not count, because many of them are product names, for example `flutter`.

**Common words**: The list is `COMMON` in `rule_hooks.py`. It has the names on this computer that people also use as usual words, for example `design`, `implement`, `code-review` and `pdf`.

**Commands of the agent program**: `/compact`, `/hooks` and similar commands are in the list `BUILTIN`. They are not named items.

## R6. How to find a tool that ran

**Decision**: A CLI counts if a command of the shell tool starts with its name. An MCP server counts if the tool name has the server name. The call must complete without an error in this request.

**Result for the tool filters**: The `PostToolUse` filter of Codex and Antigravity now includes all MCP tools. Before, it included only the tools for research. Thus Antigravity also needs a new installation.

## R7. What the hook keeps

**Decision**: The state of the turn has the names, the types, the way to load and the path of `SKILL.md`. It has no text of the request. For Codex and Antigravity, the evidence file gets the new kinds `compact`, `child` and `named`.

## R8. Known problems

- The clock of the transcript and the clock of the hook can be different by some milliseconds. This has no effect on a skill command that the owner typed, because a load of a skill counts for the full session.
- A moved file keeps its old time. For such a file, the hook uses the end of the turn as the time of the change.
- `~/.local/bin` has `.cmd`, `.exe` and `.ps1` files with one name. They are one item.
- Claude Code changes a server name for the tool name: each character that is not a letter, a digit, `_` or `-` becomes `_`.

## R9. Result for the old requests (SC-002)

- **Data**: 92 different requests that the owner typed, from the session files of Claude Code on this computer (2026-12-27).
- **List by hand**: The agent read each request and made the list. The owner did not check this list.
- **Result**: 5 requests name an item, and the search finds the 5. It finds no name in the other 87 requests.
- **Items**: `icm-architect` in 1 request, the plugin `codex` in 3 and `agent-desktop` in 1.
- **Known limit**: The 3 requests about the plugin `codex` ask about it. They do not ask the agent to use it. The rule "Name" still counts them, thus the agent must write the line `Chưa nạp:` there.
- **Time**: One search takes approximately 0.05 seconds.

## R10. The names in the ICM tables

**Decision**: At each new request, the hook also reads the `CONTEXT.md` of the four vendored folders. The first column gives the name, and the first link of the row gives the entry file.

**Rationale**: On 2026-12-27 the tables had 35 different names, and each vendored repo had a row. The owner already writes a row for each new repo. Thus the hook needs no second list.

**Which repo**: The hook knows the path of this repo. Claude Code and Antigravity run the source from it. The copies of Codex have the path in `repo.txt`. Thus the names operate in each project.

**Entry files**: Of the 35 files, 20 are a `SKILL.md`. The others are a `README.md`, an `AGENTS.md` or a `llms.txt`. The largest file that an agent must read by hand is the `README.md` of `rembg` with 29,700 characters. One call of the read tool shows all of it.

**A full read**: In the transcripts of Claude Code, each line of a read starts with its number and a tab. The hook removes the numbers. Then it compares only letters and digits, as it already does for Codex.

**Library names**: `tailwindcss`, `three.js` and other names are also libraries that a project uses. The owner decided that these names need a sign ([spec.md](spec.md), Clarifications).

**MCP servers**: The desktop app of Claude can add a server that no config file shows, for example `context7`. Thus a tool call with the name of the server is sufficient evidence for an item of the table `mcp-servers/`.

**Alternatives considered**: The names of the vendored folders and `skills.json`. The tables are better, because they also give the entry file, and one row is sufficient.

## R11. Loose names

**Decision**: The hook compares the names without separators. For the names of the ICM tables, it also accepts short forms and one incorrect letter.

**Method**: Symmetric delete, from [SymSpell](https://github.com/wolfgarbe/SymSpell) (MIT). The hook compares words after it removes one letter from each. Thus it needs no dependency and no list of errors. The code is our own.

**Rationale**: On 2026-12-27, there were 102 different old requests on this computer. The new search finds one more name, `speckit`, and it is correct. It finds no incorrect name.

**Alternatives considered**: Short forms for all skills. In the old requests, "claude code" was then a short form of `git-guardrails-claude-code` 10 times. `difflib` with a ratio of 0.8 found only incorrect names, for example "option" for `motion`.

**Limits**: The first letter must be correct, and the word must have seven or more letters. A word with a digit must be correct, because "context" is not `context7`.

**Time**: A request with 200,000 characters takes less than one second. A usual request takes approximately 0.05 seconds.
