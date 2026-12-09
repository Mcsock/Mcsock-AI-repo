# Global Rules

## No Comments in Code
- Never write comments in source code (no inline `//`, `#`, `--`, `/* ... */`, HTML/XML comments, or docstrings/JSDoc) when creating or editing code.
- Write self-explanatory identifiers and clean structure instead of comments.
- Only keep or emit a comment-like directive when strictly required by a tool/runtime/compiler to execute (for example, a shebang `#!/usr/bin/env ...` or a required pragma explicitly requested by the user).
- Do not add explanatory narration comments describing what code does or what you changed.

## Workspace Architecture (ICM)
- When asked to design a multi-step workflow workspace, build a knowledge bundle/context map/system map, or audit and restructure an existing folder, repo documentation tree, or vault into an agent-ready workspace, read and follow `~/.claude/skills/icm-architect/SKILL.md`.
- Keep ICM scoped to its guardrails: do not over-structure simple one-off tasks, and do not reorganize standard application framework source trees.
- Validate restructured or scaffolded ICM workspaces with the bundled scripts under `~/.claude/skills/icm-architect/scripts/` (`links.py`, `index.py`, `quotes.py`, `viz.py`).

## Selective Skill & Tool Loading (Per-Project)
- Evaluate each project's stack, goals, and current stage before activating or installing skills/tools; load **only** what the project actually needs and skip everything not needed yet.
- When provisioning a project workspace (`.agents/skills/`, `.claude/skills/`, or MCP config), never bulk-copy all global skills; start with a lean core (`karpathy-guidelines` + relevant `fable-5` discipline skills) and add domain skills/tools strictly on demand.
- During a session, read only the specific `SKILL.md` or L2/L3 `CONTEXT.md` required for the current step (keep loaded context lean, targeting under ~8,000 tokens per step).

## Pre-Code Research & User Knowledge Intake
- Applies to every new project, feature, automation, integration, or non-trivial problem (skip only for trivial local edits or already-settled follow-ups).
- **Ask the user what they already know first:** Before designing or writing code, ask concisely what the user already knows about the target system, hidden mechanics, exact thresholds/triggers, rules/tiers, workflow sequence, priority order, and edge cases, then wait and lock those facts into the plan.
- **Search prior art across public sources first:** Before writing code from scratch, search **GitHub, Reddit, Stack Overflow, YouTube, Bilibili**, and technical forums/docs to check existing implementations and community findings; review reference code and documented pitfalls first, and briefly summarize what was found (or confirm none exists) before coding.

