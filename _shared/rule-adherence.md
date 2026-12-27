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
Inferences from the research. Hooks now cover 3 and 5.
1. Size is not the problem: the three rule files are about 3 KB each.
2. `skill-autopilot` asks for a skill on any 1% match; the rules ask for the fewest skills. Remove one of the two.
3. "Start here" reads as a suggestion. Write the must-do steps as triggers: "Before editing code, load `karpathy-guidelines`".
4. Enforce at most one or two rules by hook. Leave the rest as guidance. The owner tried 32, then went back to a [lean set](rule-hooks.md) for Claude Code.
5. `check-icm.ps1` and the tests check that rule text exists, not that agents follow it. Measure from session logs: skill loaded before the first code edit.

## Check
`scripts/check-icm.ps1` passes.
