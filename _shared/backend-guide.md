---
title: Backend & Systems Combos Playbook
type: playbook
description: Dedicated Backend track combos (B1-B6) for planning, AST graphs, DB SQL ontology, QA/debt/security, CLI harnesses, and RE — isolated from design tools.
tags: [icm, l3, backend, architecture, database, qa, re]
---

# Backend & Systems Combos Playbook (Separated from Design)

## Inputs
- Reference: `../CONTEXT.md`
- Reference: `../skills/CONTEXT.md`
- Reference: `../mcp-servers/CONTEXT.md`
- Reference: `../tools/CONTEXT.md`

Do NOT load: `design/*` shelf repos, `ui-ux-pro-max`, `design-md`, or `figma-context-mcp` when working strictly on backend, database, CLI, or binary tasks.

## Combos (`B1`-`B6`)

| Combo | Sequence | Done Criteria |
|---|---|---|
| **B1. Planning & Specs** | Ambiguous scope: `grill-me` first -> large app: `spec-kit`; 1-3 file task: `to-spec` + `tdd` | Spec/plan clarifies edge cases and failing-then-passing tests exist. |
| **B2. Knowledge Sources** | Repo code: `graphify` \| DB schema/SQL: `auto-ontology` \| External SDK docs: `context7` \| Structured repo/vault: `icm-architect` | Queries cite real AST nodes, DB schema columns, or live official API docs. |
| **B3. Discipline, QA & Security** | Active rules (`karpathy-skills` + `fable-5`) -> PR/bug: `code-review` + `diagnosing-bugs` \| Repo debt: `ponytail` \| Untrusted skill/MCP: `skillspector` | Tests pass, code stays comment-free & scoped, security/debt checks clean. |
| **B4. Web Research & OS Auto** | Static web/Reddit/YT/GitHub: `agent-reach` -> HTTP/auth/cookies: `chrome-devtools` -> OS GUI: `agent-desktop` | Sources verified directly via CLI/browser capture. |
| **B5. CLI Harness & Testing** | With source: `cli-anything` (JSON + REPL + backend tests); binary-only: `rea` + `agent-desktop` | Real backend CLI commands return structured JSON and pass harness tests. |
| **B6. Reverse Engineering & Mod** | Playbook: `universal-modder` -> execution: `rea` MCP (Ghidra, Rizin, Frida, JEB, APKTool) | Static findings and runtime verification match observed binary behavior. |

## Check
Run project test suite (`pytest`, `vitest`, `cargo test`), confirm zero extraneous code changes, and log checkpoint results cleanly.
