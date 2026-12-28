# Contract: the repo check

`powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1 [-Root <folder>]`

- Exit code 0: no error. Each line starts with `[PASS]`, except the summary of the links.
- Exit code 1: one or more errors.
- The order is: rows of the vendored repos, links, linter, size of `AGENTS.md`, structure, size of the two tracks. A part with an error stops the subsequent parts.
- The structure part shows all its errors in one run.

| Error of FR-001 | Text |
|---|---|
| 1 | `<folder>/CONTEXT.md: missing` or `<file>: no <part>` |
| 2 | `_shared/<guide>: no row in _shared/CONTEXT.md` |
| 3 | `specs/<feature>: no row in specs/CONTEXT.md` |
| 4 | `<file>: <number> tokens, the limit is 8000` |
| 5 | `<shelf>/<name>: not in scripts/sync-upstream.ps1` or `<shelf>/<name>: in scripts/sync-upstream.ps1 but not on the disk` |
| 6 | `AGENTS.md: no link to <folder>/CONTEXT.md` |
| 7 | `<file>: no heading for <link>` |
| 8 | `<file>: <number> vendored repos, but there are <number>`, with ` in <shelf>` for one shelf |
| 9 | `<file>: must contain only @AGENTS.md` |
| FR-006 | `<shelf>/CONTEXT.md: the route to <name> has <number> tokens. Record it under "Broken on purpose"` or `<shelf>/CONTEXT.md: the exception for <name> is not necessary` |
