---
trigger: always_on
description: "Route workspace design/restructuring to icm-architect and enforce per-project selective skill & tool loading."
---

# Workspace Architecture (ICM)

- When asked to design a multi-step workflow workspace, build a knowledge bundle/context map/system map, or audit and restructure an existing folder, repo documentation tree, or vault into an agent-ready workspace, read and follow `~/.gemini/config/skills/icm-architect/SKILL.md`.
- Keep ICM scoped to its guardrails: do not over-structure simple one-off tasks, and do not reorganize standard application framework source trees (keep framework layouts under `spec-kit`, `karpathy-guidelines`, and `graphify`).
- For automated workspace checks after scaffolding or restructuring, use the bundled scripts under `~/.gemini/config/skills/icm-architect/scripts/` (`links.py`, `index.py`, `quotes.py`, `viz.py`).

## Selective Skill & Tool Loading (Per-Project)
- Evaluate each project's stack, goals, and current stage before activating or installing skills/tools; load **only** what the project actually needs and skip everything not needed yet.
- When provisioning a project workspace (`.agents/skills/`, `.claude/skills/`, or MCP config), never bulk-copy all global skills; start with a lean core (`karpathy-guidelines` + relevant `fable-5` discipline skills) and add domain skills/tools strictly on demand.
- During a session, read only the specific `SKILL.md` or L2/L3 `CONTEXT.md` required for the current step (keep loaded context lean, targeting under ~8,000 tokens per step).
