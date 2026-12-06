# mcp-servers - Vendored MCP Servers Shelf (3 Servers)

Enable only the MCP servers a project actually uses so tool schemas do not bloat idle context.

## Inputs
- Reference: `../_shared/routing-matrix.md`
- Reference: `../_shared/synergy-pipelines.md`

## Catalog

| Server | Docs / Skill | When to Enable |
|---|---|---|
| `context7` | [context7-mcp](context7/skills/context7-mcp/SKILL.md) | Need live official API docs for external libraries/frameworks. |
| `chrome-devtools` | [chrome-devtools](chrome-devtools/README.md) | Need live Chrome/Edge debugging, DOM/network inspection, LCP, cookies, a11y (`chrome-devtools/skills/`). |
| `rea` | [reverse-engineer-anything](rea/.agents/skills/reverse-engineer-anything/SKILL.md) | Need static/dynamic reverse engineering (Ghidra, Rizin, Frida, JEB, APKTool). |

## Minimal MCP Client Snippet

```json
{
  "mcpServers": {
    "context7": {
      "command": "npx",
      "args": ["-y", "@upstash/context7-mcp"]
    },
    "chrome-devtools": {
      "command": "npx",
      "args": ["-y", "chrome-devtools-mcp@latest"]
    }
  }
}
```

For local `rea` build instructions, see [rea/README.md](rea/README.md). Keep subfolder names unchanged for [sync-upstream.ps1](../scripts/sync-upstream.ps1).

## Check
Run `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1` from the repo root to verify all links resolve.
