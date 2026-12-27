---
title: Rule adherence
type: reference
description: What makes coding agents follow rules at low token cost.
---

# Rule adherence

## Inputs
- Reference: `../CONTEXT.md`

Researched 2026-12-26.

## Sources read
| Claim | Source |
|---|---|
| Rule files are guidance, not enforcement. Block an action with a `PreToolUse` hook. | [Claude Code memory](https://code.claude.com/docs/en/memory) |
| Keep each file under 200 lines. Concrete, checkable wording is followed more. Conflicting rules may be picked arbitrarily. | [Claude Code memory](https://code.claude.com/docs/en/memory) |
| A rule still missed after adding emphasis belongs in a hook. Procedures belong in skills. | [Claude Code best practices](https://code.claude.com/docs/en/best-practices) |
| Context files did not significantly improve task success and raised cost by over 20%. Agents did follow them. Keep only what the repo does not already say. Python tasks only. | [Gloaguen et al., arXiv 2602.11988](https://arxiv.org/html/2602.11988v3) |

## Search summaries only, not opened
- Follow rates fall as instructions pile up, partly from conflicts: [arXiv 2608.02639](https://arxiv.org/html/2608.02639), [arXiv 2507.11538](https://arxiv.org/pdf/2507.11538). Synthetic tasks.
- Codex stops adding `AGENTS.md` content at 32 KiB by default: [Codex docs](https://developers.openai.com/codex/guides/agents-md).

## Applied to this repo
These points are our conclusions from the research.
1. `skill-autopilot` tells the agent to load a skill for a 1% match. The global rules tell it to use the minimum number of skills. The global rules have priority.
2. Write a necessary step as a condition and an action: "Before you edit code, load `karpathy-guidelines`".
3. Use a hook only for a rule that agents continue to break. The owner tried 32 hook rules and then used a [lean set](rule-hooks.md).
4. `check-icm.ps1` makes sure that links and contracts are correct. It does not show that agents obey a rule. Use the session logs for that.

## Terms
Load [asd-ste100](../skills/asd-ste100/SKILL.md) for the writing rules. Use Strict mode for rules, instructions and specs. Use STE-flavored mode for the README. Keep code, paths, commands and the names of skills as they are.

Use these terms, and only with these meanings:

| Term | Meaning |
|---|---|
| user | The person who writes the request |
| owner | The user who owns this repo. Only the owner approves Codex hooks and changes to the constitution |
| load a skill | Start it with the `Skill` tool or its `/` command. In Codex and Antigravity: read the full `SKILL.md` |
| upstream folder | A vendored repo in `skills/`, `design/`, `mcp-servers/` or `tools/` |
| refuse | A hook stops an edit before it occurs |
| remind | A hook shows open items at the end of a turn, one time for each request |

## Check
`scripts/check-icm.ps1` exits 0. Read each changed rule and look for a second meaning.
