# To do

This file lists the open work that the owner asked to record on 2026-12-27. When an item is complete, delete it and record the result in [PROGRESS.md](PROGRESS.md).

## ICM: three main defects

The defects come from an audit of commit `7fb9aedfe`.

- [ ] **`scripts/check-icm.ps1` accepts an incorrect structure.** Make it fail for each defect below. Add a test for each one.
  - `anti-claudex/CONTEXT.md` has no `## Check`.
  - A new folder has no `CONTEXT.md`.
  - A guide has no row in `_shared/CONTEXT.md`.
  - A feature has no row in `specs/CONTEXT.md`.
  - The constitution or `_shared/rule-hooks.md` is longer than 8,000 tokens.
  - A vendored repo is not in `scripts/sync-upstream.ps1`.
  - `AGENTS.md` has no row for the MCP servers.
  - An anchor in a link does not exist.
  - The number of vendored repos in a document is incorrect.
  - `CLAUDE.md` is a second copy of `AGENTS.md`.
- [ ] **Many steps are longer than the limit of 8,000 tokens.** The two skills for a new document use approximately 7,500 tokens. The routes to `graphify`, `rea`, `rembg` and `auto-ontology` are also too long. Proposal: do not count the mandatory skills, and write down each exception. The owner must approve the new limit.
- [ ] **The global rules use `links.py`, but it cannot pass at the root of this repo.** It stops with an error at a folder with the name `sitemap.md` in `tools/agent-desktop/`. Without that folder, it finds 139 broken links in the vendored repos. For this repo, tell the three agents to use `check-icm.ps1`.

## ICM: smaller work

- [ ] Write the steps to add a vendored repo. Include `scripts/sync-upstream.ps1`.
- [ ] Add two routes to `_shared/design-guide.md`: a small change to a page, and work on one image.
- [ ] Make sure that `GATE-ICM` refuses an edit in a real session of Codex and of Antigravity. It did this in Claude Code on 2026-12-27.

## Hook log: do Spec Kit again

- [ ] Start a new feature with `/speckit-specify`. Then do all the phases to `/speckit-converge`.
  - Defect: if an edit has more than one missing step, `rule` in the log shows only the first one. Thus a refusal by `GATE-ICM` can have the label `named`. The field `missing` is correct. The code is in `scripts/claude_hooks.py`, at `rules.FACTS.update(rule=missing[0], missing=missing)`.
  - Also find the effect on `scripts/hook_audit.py` and `scripts/hook_doctor.py`, because they read `rule`.
  - In `/speckit-clarify`, ask the owner if the feature must include the log defects in [PROGRESS.md](PROGRESS.md#known-defects).

## Possible new repo: demolab

- [ ] Examine [google-gemini/demolab](https://github.com/google-gemini/demolab) and tell the owner if this repo must include it. GitHub describes it as "Skills, prompts, and scripts used to build and reproduce Gemini model demos". Its license is Apache-2.0.
  - Find which skills it has, and if a vendored repo already does the same work.
  - Find its size, its dependencies and the date of its last change.
  - Examine its skills with `skillspector` before an installation.
  - If the answer is yes, find the correct shelf. Then use the steps to add a vendored repo.

## Possible new code tools

The owner did not decide on these tools yet. Ask the owner before you install one. No tool is installed.

- [ ] Language servers for Claude Code. The [plugins](https://code.claude.com/docs/en/plugins/code-intelligence.md) of Anthropic show errors after each edit and find symbols. A plugin does not include its server.
  - `pyright-lsp` for Python: install `pyright` with npm.
  - `typescript-lsp` for JavaScript and TypeScript: install `typescript-language-server` and `typescript` with npm.
  - `clangd-lsp` for C and C++: install `clangd`.
  - Add an error on purpose and make sure that Claude sees it in the desktop app. The guide tells only that the plugins operate in terminal sessions.
- [ ] [ast-grep](https://github.com/ast-grep/ast-grep): a CLI that finds and changes code by its structure. The three agents can use it. The npm package is `@ast-grep/cli`.
- [ ] [fast-anything](https://github.com/EL4CTEO/fast-anything): a CLI that finds slow code and measures a change. The npm package is `@el4cteo/fast-anything`. The project started in November 2026. Thus examine it again before an installation.
