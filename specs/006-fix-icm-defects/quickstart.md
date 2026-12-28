# Quickstart: prove that the feature operates

You need Git, Python 3.12 or later and Windows PowerShell 5.1. Run the commands in the root of the repo.

1. The repo is correct. Expected: exit code 0 and no error line.

   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1
   ```

2. The check finds each error, and the hooks count the `LSP` tool. Expected: `OK`.

   ```powershell
   python -X utf8 scripts/test_icm_structure.py
   python -X utf8 scripts/test_rule_hooks.py
   ```

3. The three hook sets, their suites and the live installation. Expected: `0 failed`. `WAIT` for Codex is permitted until the owner approves the hooks.

   ```powershell
   python -X utf8 scripts/hook_doctor.py
   ```

4. The rules on this computer are the same as the repo. Expected: `0 differences`.

   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts/agent-doctor.ps1 -Check
   ```

5. A real session: ask Claude Code to use `pyright-lsp` for a small change to a `.py` file. Expected: after a call of `LSP`, the hook does not name `pyright-lsp`.

The texts of the errors are in [the contract](contracts/repo-check.md).
