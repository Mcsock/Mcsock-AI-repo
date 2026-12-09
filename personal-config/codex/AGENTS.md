# Global Rules

## No Comments in Code
- Never write comments in source code (no inline `//`, `#`, `--`, `/* ... */`, HTML/XML comments, or docstrings/JSDoc) when creating or editing code.
- Write self-explanatory identifiers and clean structure instead of comments.
- Only keep or emit a comment-like directive when strictly required by a tool/runtime/compiler to execute (for example, a shebang `#!/usr/bin/env ...` or a required license/pragma header explicitly requested by the user).
- Do not add explanatory narration comments describing what code does or what you changed.

## Context Hygiene
- Keep `model_auto_compact_token_limit = 400000` in `~/.codex/config.toml`; verify the actual setting before claiming it is configured.
- Exclude `.venv` and `node_modules` from routine searches, recursive inventories, and bulk reads. Inspect a specific dependency file only when needed to answer a concrete question or diagnose an observed failure; read only the relevant portion.
- Keep tool output bounded. Prefer targeted `rg` searches, selected fields, and evidence references over full logs, generated bundles, or repeated file reads.

## Major-Step Checkpoints
- After each major step, append a concise checkpoint to the task's existing progress or handoff document. If none exists, create `PROGRESS.md` in the task directory; reuse it rather than creating a new report for every command.
- Record what changed or was investigated, the observed result, verification and evidence paths, material uncertainty, and the next action. Include relevant running process or session identifiers when work is still in progress.
- Update the current status before compaction, handoff, or ending a long work session. Distinguish completed work from plans and hypotheses; exclude credentials, tokens, and large raw logs.

## Workspace Architecture (ICM)
- When asked to design a multi-step workflow workspace, build a knowledge bundle/context map/system map, or audit and restructure an existing folder, repo documentation tree, or vault into an agent-ready workspace, read and follow `~/.codex/skills/icm-architect/SKILL.md`.
- Keep ICM scoped to its guardrails: do not over-structure simple one-off tasks, and do not reorganize standard application framework source trees.
- Validate restructured or scaffolded ICM workspaces with the bundled scripts under `~/.codex/skills/icm-architect/scripts/` (`links.py`, `index.py`, `quotes.py`, `viz.py`).

## Selective Skill & Tool Loading (Per-Project)
- Evaluate each project's stack, goals, and current stage before activating or installing skills/tools; load **only** what the project actually needs and skip everything not needed yet.
- When provisioning a project workspace (`.agents/skills/`, `.claude/skills/`, or MCP config), never bulk-copy all global skills; start with a lean core (`karpathy-guidelines` + relevant `fable-5` discipline skills) and add domain skills/tools strictly on demand.
- During a session, read only the specific `SKILL.md` or L2/L3 `CONTEXT.md` required for the current step (keep loaded context lean, targeting under ~8,000 tokens per step).

## Pre-Code Research & User Knowledge Intake
- Applies to every new project, feature, automation, integration, or non-trivial problem (skip only for trivial local edits or already-settled follow-ups).
- **Ask the user what they already know first:** Before designing or writing code, ask concisely what the user already knows about the target system, hidden mechanics, exact thresholds/triggers, rules/tiers, workflow sequence, priority order, and edge cases, then wait and lock those facts into the plan.
- **Search prior art across public sources first:** Before writing code from scratch, search **GitHub, Reddit, Stack Overflow, YouTube, Bilibili**, and technical forums/docs to check existing implementations and community findings; review reference code and documented pitfalls first, and briefly summarize what was found (or confirm none exists) before coding.

