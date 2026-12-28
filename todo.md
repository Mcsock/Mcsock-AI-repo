# To do

This file lists the open work that the owner asked to record on 2026-12-27. When an item is complete, delete it and record the result in [PROGRESS.md](PROGRESS.md).

## Possible new repo: demolab

- [ ] Examine [google-gemini/demolab](https://github.com/google-gemini/demolab) and tell the owner if this repo must include it. GitHub describes it as "Skills, prompts, and scripts used to build and reproduce Gemini model demos". Its license is Apache-2.0.
  - Find which skills it has, and if a vendored repo already does the same work.
  - Find its size, its dependencies and the date of its last change.
  - Examine its skills with `skillspector` before an installation.
  - If the answer is yes, find the correct shelf. Then use the steps to add a vendored repo.

## Code tools: make the hooks require them

The owner asked for this on 2026-12-28 and decided that it is feature 009. [Spec 008](specs/008-examine-code-hooks/spec.md) examined the hooks for code work, and its evidence can help.

- [ ] Start feature 009 with `/speckit-specify`. Make the hooks require the code tools before a code edit: the language server of the language in use, and `ast-grep`. At this time, only the global rules ask for them, and no hook examines this.
  - Language server: `pyright-lsp` for Python, `typescript-lsp` for JavaScript and TypeScript, `clangd-lsp` for C and C++. Only the server of the edited file type is necessary.
  - Codex and Antigravity have no `LSP` tool. There, a run of `pyright`, `tsc` or `clangd` must count.
  - `ast-grep` is mandatory only for the same change in many places (decision of the owner).
  - Decide what occurs if a language has no server, if a tool is not installed, or if the file is new. The hook must not stop correct work.
  - This is a new rule. Thus the constitution must change first, and the owner must approve the text.
