---
title: _shared shelf
type: shelf
description: Guides that several shelves use.
---

# _shared shelf

## Inputs
- Reference: `../AGENTS.md`

Open only the guide that the task needs.

| Guide | Open when |
|---|---|
| [routing-matrix.md](routing-matrix.md) | You select tools for a task |
| [design-guide.md](design-guide.md) | The step changes how a result looks |
| [backend-guide.md](backend-guide.md) | The task is backend, data, QA, automation or reverse engineering |
| [synergy-pipelines.md](synergy-pipelines.md) | You must know the order of the layers |
| [agent-install.md](agent-install.md) | You install on a new computer, copy a skill to one project or sync from upstream |
| [agent-doctor.md](agent-doctor.md) | You check, sync or roll back an installation |
| [rule-hooks.md](rule-hooks.md) | You use the Claude Code hooks, the hook doctor or the hook log |
| [codex-hooks.md](codex-hooks.md), [agy-hooks.md](agy-hooks.md) | You work with Codex or Antigravity hooks. Read `rule-hooks.md` first |
| [hook-lean-design.md](hook-lean-design.md) | You want to add a hook rule. This file tells why the set is small |
| [rule-adherence.md](rule-adherence.md) | You write or change a rule, or you need the meaning of a term |

## Check
`scripts/check-icm.ps1` exits 0. Each guide in this folder has a row above.
