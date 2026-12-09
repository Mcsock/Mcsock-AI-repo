# mcp-servers - Vendored MCP Servers Shelf (4 Servers)

Enable only the MCP servers the active project track actually uses (`figma-context-mcp` & `chrome-devtools` for Design/Frontend; `context7`, `chrome-devtools` & `rea` for Backend/API/RE) so tool schemas do not bloat idle context.

## Inputs
- Reference: `../_shared/routing-matrix.md`
- Reference: `../_shared/design-guide.md`
- Reference: `../_shared/backend-guide.md`

## Catalog

| Server | Docs / Skill | Track | When to Enable |
|---|---|---|---|
| `figma-context-mcp` | [figma-context-mcp](figma-context-mcp/README.md) | **Design** | Extract exact Figma layout, tokens & components for Figma-to-Code builds. |
| `chrome-devtools` | [chrome-devtools](chrome-devtools/README.md) | **Design + Web QA** | Live Chrome/Edge DOM & CSS debugging, network/cookies, LCP, a11y audit (`chrome-devtools/skills/`). |
| `context7` | [context7-mcp](context7/skills/context7-mcp/SKILL.md) | **Backend + UI Libs** | Live official API docs for external libraries/frameworks (`npm`/`pip`/Rust/Go). |
| `rea` | [reverse-engineer-anything](rea/.agents/skills/reverse-engineer-anything/SKILL.md) | **Backend / RE** | Static & dynamic reverse engineering (Ghidra, Rizin, Frida, JEB, APKTool). |

## Minimal MCP Client Snippets

### Backend / Web Engineering Baseline (`context7` + `chrome-devtools`)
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

### Design / Figma Track Addition (`figma-context-mcp`)
```json
{
  "mcpServers": {
    "figma-context-mcp": {
      "command": "npx",
      "args": ["-y", "figma-developer-mcp", "--figma-api-key=<FIGMA_API_KEY>", "--stdio"]
    }
  }
}
```

For local `rea` build instructions, see [rea/README.md](rea/README.md). Keep subfolder names unchanged for [sync-upstream.ps1](../scripts/sync-upstream.ps1).

## Check
Run `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1` from the repo root to verify all links resolve.
