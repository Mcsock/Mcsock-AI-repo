# To do

This file lists the open work that the owner asked to record on 2026-12-27. When an item is complete, delete it and record the result in [PROGRESS.md](PROGRESS.md).

## Possible new repo: demolab

- [ ] Examine [google-gemini/demolab](https://github.com/google-gemini/demolab) and tell the owner if this repo must include it. GitHub describes it as "Skills, prompts, and scripts used to build and reproduce Gemini model demos". Its license is Apache-2.0.
  - Find which skills it has, and if a vendored repo already does the same work.
  - Find its size, its dependencies and the date of its last change.
  - Examine its skills with `skillspector` before an installation.
  - If the answer is yes, find the correct shelf. Then use the steps to add a vendored repo.

## Rust: add rust-anything and move the hooks to Rust

The owner asked for this on 2026-12-28. Start after feature 009, because that feature changes the same hook code.

- [ ] Add [rust-anything](https://github.com/erkamyaman/rust-anything) to `tools/`. It records what a program does and compares a Rust port with that record. Its license is MIT. Use the [steps to add a vendored repo](_shared/agent-install.md#add-a-vendored-repo).
  - The full repo has 4,165 files and 65 MB. Remove `demo/`, `website/` and `docs/assets/` with `Prune`. Use a clone with depth 1, because GitHub gives a size of 1.7 GB for the repo.
  - Examine its skill and its plugin with `skillspector` before an installation.
- [ ] Install the Rust tools. This computer has no `rustc`, `cargo` or `rust-analyzer`.
  - On Windows, `rust-anything` needs the stable MSVC toolchain and the MSVC linker.
  - Its Claude Code plugin cannot start the npm version on Windows. Use Cargo or Scoop.
- [ ] Add the language server for Rust. Anthropic has the official plugin `rust-analyzer-lsp` for `.rs` files.
  - Run `rustup component add rust-analyzer`. Then run `claude plugin install rust-analyzer-lsp@claude-plugins-official`.
  - Add it to [Code tools](_shared/agent-install.md#code-tools), to the global rules and to the rule of feature 009. For Codex and Antigravity, `cargo check` can count.
- [ ] Move the hooks to Rust with Spec Kit, `rust-anything` and `fast-anything`.
  - Measure first with `fast-anything` and `rust-anything worth-it`. A first measurement on 2026-12-28 shows that an empty Python start takes 29 ms and `git status` takes 785 ms in this repo. In the log, the median of Stop in Claude Code is 491 ms, and 5% of the runs take more than 15 seconds. Thus Rust can possibly give only a small gain, because `git` and the linter stay.
  - Give the owner the numbers before the port. Compare the port with a smaller correction: fewer or faster `git` calls in Python.
  - If the owner continues, move one part at a time. The Rust hook must give the same decision as the Python hook for the same event. Use the hook doctor and the recorded events as the check.
  - Decide how each computer gets the binary, and how a hook works if the binary is missing. Codex needs a new approval of the six hooks.
