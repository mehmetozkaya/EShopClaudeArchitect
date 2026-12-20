# The team setup

This folder stands for the root of the repository of the EShopClaude team. It holds the files of Claude Code that the whole team gets through version control.

| File | What it is |
| --- | --- |
| `.mcp.json` | The MCP servers of the team: the project scope of Claude Code. One server, `catalog`, with its token from the environment |

Claude Code reads `.mcp.json` when you start it in this folder. A session that you start in the root of this repository does not get the server: so the examples of the other sections run as before.

How to try it, and what you should see: `src/eshopclaude/s07_mcp_config/README.md`.
