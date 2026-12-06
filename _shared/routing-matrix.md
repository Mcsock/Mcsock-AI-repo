# Task Routing Matrix & Selective Loading

Pick the minimum set of skills/tools needed for the project or task, then open only the target `SKILL.md` or `README.md`.

## 1. Selective Project Loading Guide (Per Project)

| Project Profile | Load Now | Skip Until Needed |
|---|---|---|
| **Quick script / small bugfix (1-3 files)** | `karpathy-guidelines` + `no-gold-plating` | `spec-kit`, `icm-architect`, `replica-skills`, `ui-ux-pro-max` |
| **Web Frontend / Design System** | `karpathy-guidelines`, `ui-ux-pro-max`, `design-md`, `chrome-devtools`, `context7` | `rea`, `universal-modder`, `auto-ontology`, `icm-architect` |
| **Backend / API / Database** | `karpathy-guidelines`, `tdd`, `context7` (+ `auto-ontology` if large DB schema) | `ui-ux-pro-max`, `design-md`, `replica-skills`, `agent-desktop` |
| **Large Existing Codebase Onboarding** | `graphify` (+ `karpathy-guidelines`, `codebase-design`) | `spec-kit`, `replica-skills` |
| **New App from Scratch (multi-phase)** | `grill-me`, `spec-kit`, `karpathy-guidelines`, `tdd` | `replica-skills`, `universal-modder` |
| **Clone Existing App End-to-End** | `replica-skills`, `design-md`, `chrome-devtools` | `spec-kit` |
| **Workflow Workspace / Research Bundle / Vault** | `icm-architect` (plus its `scripts/` as needed) | `spec-kit`, framework-specific skills |
| **Reverse Engineering / Binary / Modding** | `rea`, `universal-modder` (+ `cli-anything` / `agent-desktop` if automating) | `ui-ux-pro-max`, `spec-kit` |

## 2. Task-to-Weapon Routing Matrix (All 20 Weapons)

| Task / Intent | Weapon | Entrypoint |
|---|---|---|
| Code discipline, surgical edits, no bloat | `karpathy-skills` + `fable-5-skills` | [`karpathy-guidelines`](../skills/karpathy-skills/skills/karpathy-guidelines/SKILL.md) / [`fable-5`](../skills/fable-5-skills/SKILL.md) |
| Auto-route and chain multi-skill tasks | `skill-autopilot` | [`skill-autopilot/SKILL.md`](../tools/skill-autopilot/skill-autopilot/SKILL.md) |
| Plan new complex app (Spec -> Plan -> Tasks) | `spec-kit` | [`spec-kit/README.md`](../skills/spec-kit/README.md) |
| UI/UX design tokens, color, typography | `ui-ux-pro-max` | [`ui-ux-pro-max/SKILL.md`](../skills/ui-ux-pro-max/.claude/skills/ui-ux-pro-max/SKILL.md) |
| Lock `DESIGN.md` WCAG contrast & export Tailwind | `design-md` | [`design-md/README.md`](../tools/design-md/README.md) |
| Recon -> architect -> build app clone | `replica-skills` | [`replica-skills/README.md`](../skills/replica-skills/README.md) |
| TypeScript, React, TDD, Grill-me, Code Review | `mattpocock-skills` | [`mattpocock-skills/README.md`](../skills/mattpocock-skills/README.md) |
| Design/restructure workflow workspace or vault (ICM) | `icm-architect` | [`icm-architect/SKILL.md`](../skills/icm-architect/SKILL.md) |
| Understand large codebase via AST graph | `graphify` | [`graphify/skill.md`](../tools/graphify/graphify/skill.md) |
| Understand large DB schema & Text-to-SQL | `auto-ontology` | [`auto-ontology/README.md`](../tools/auto-ontology/README.md) |
| Fetch live official library/framework docs | `context7` | [`context7-mcp/SKILL.md`](../mcp-servers/context7/skills/context7-mcp/SKILL.md) |
| Debug Chrome/Edge DOM, network, LCP, cookies, a11y | `chrome-devtools` | [`chrome-devtools/README.md`](../mcp-servers/chrome-devtools/README.md) |
| Build JSON + REPL CLI harness from app source | `cli-anything` | [`cli-anything/SKILL.md`](../tools/cli-anything/codex-skill/SKILL.md) / [`HARNESS.md`](../tools/cli-anything/cli-anything-plugin/HARNESS.md) |
| Control Windows/desktop GUI (click, type, accessibility tree) | `agent-desktop` | [`agent-desktop/SKILL.md`](../tools/agent-desktop/skills/agent-desktop/SKILL.md) |
| Extract Web, YouTube, Reddit, X, GitHub content | `agent-reach` | [`agent_reach/SKILL.md`](../tools/agent-reach/agent_reach/skill/SKILL.md) |
| Reverse engineer APK, EXE, DLL, firmware, web bundle | `rea` + `universal-modder` | [`rea/SKILL.md`](../mcp-servers/rea/.agents/skills/reverse-engineer-anything/SKILL.md) / [`universal-modder`](../skills/universal-modder/README.md) |
| Audit tech debt, review code, bloat audit | `ponytail` | [`ponytail/README.md`](../tools/ponytail/README.md) |
| Security-scan untrusted skills or MCP servers | `skillspector` | [`skill-inspector/SKILL.md`](../tools/skillspector/skills/skill-inspector/SKILL.md) |
