# Step 4: a server of the team and a personal server

**The guide's step:** configure an MCP server in `.mcp.json` with environment variable expansion for its credentials, add a personal experimental server in `~/.claude.json`, and verify that both are available at the same time.

**The files:**

- `team-setup/.mcp.json`: the server `catalog`, in git. Its token is `${CATALOG_API_TOKEN}`: the file holds the name of the variable, and every member sets the value in their own environment.
- The personal server `supplier-notes`: in the user scope, in `~/.claude.json` of one developer. It is not in the repository.

**Check the files:**

```text
python -m eshopclaude.s07_mcp_config.mcp_config
```

It names the variables of `.mcp.json`, and for the file of the team it prints `secrets found: 0`. Its second part is a wrong example with three secrets.

**Verify that both are available:** read `scripted/s07-mcp-config/both_servers.txt`. Claude Code listed both servers as connected, the server of the team from the project scope and the personal server from the user scope, and the session called a tool of each.
