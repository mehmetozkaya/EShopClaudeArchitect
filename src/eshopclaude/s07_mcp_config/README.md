# Section 7: the MCP setup of a team

This example belongs to task statement 2.4 of the exam guide: MCP servers in Claude Code. It shows one server that the whole team gets, with its token from the environment, and one personal server of a single developer. Four kept runs show what Claude Code does with them.

| File | What it is |
| --- | --- |
| `team-setup/.mcp.json` | The project scope: one server, `catalog`, for the whole team. It is in version control, and it holds no secret |
| `catalog_server.py` | The server behind that entry: a stand-in for the catalog server of the team. One tool, `search_products`, and one resource, `catalog://schema` |
| `notes_server.py` | One developer's experiment: a search in the supplier documents. It is not in `.mcp.json`: the developer adds it to the user scope |
| `mcp_config.py` | Reads an MCP configuration file: which variables it needs, and whether somebody typed a secret into it |
| `wrong_example/mcp-literal-token.json` | A wrong example, for comparison: a token that somebody typed, a default value for a token, and a password inside an address. It is not named `.mcp.json`, so Claude Code does not load it |
| `scripted_run.py` | Four runs of the real Claude Code, without a model |

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s07-mcp-config
python -m pip install -e ".[dev]"
python -m pytest tests/s07_mcp_config -q
python -m eshopclaude.s07_mcp_config.mcp_config
```

The tests pass without an API key, and they start no Claude Code. They read the two configuration files, they call the two servers as Python code, and they read the four kept runs in `scripted/s07-mcp-config/`. The last command prints the variables of each file, and what the check found.

## The two variables of `.mcp.json`

Claude Code expands two forms in `.mcp.json`: `${VAR}` and `${VAR:-default}`.

- `CATALOG_DATA_FILE` has a default: `${CATALOG_DATA_FILE:-data/products.json}`. Where the data is, is no secret, so the default can stand in the file. Without the variable, the server reads the sample data of this repository.
- `CATALOG_API_TOKEN` has no default: `${CATALOG_API_TOKEN}`. A default is text in the file. So a default for a token is a token in version control.

## Try it in Claude Code

This part needs Claude Code on your computer: the part "Claude Code (optional)" of the README in the root says how to install it. Then `claude --version` prints its version.

Start a terminal in which the virtual environment of this repository is active: the servers start with the command `python`. Then go to the folder of the team:

```text
cd team-setup
claude mcp list
```

You should see the server `catalog` with `Pending approval`, and a warning that names `CATALOG_API_TOKEN`. Claude Code asks about a server of `.mcp.json` before it uses it: start `claude` in this folder once, and say yes. Then set the token for this terminal. The stand-in takes any value.

Your answer is yours: never commit it. A local settings file, `.claude/settings.local.json`, can hold such an approval. In a folder that a developer trusts, an approval in that file is enough: Claude Code then starts the server without the question. So a committed approval would answer for everybody who clones the repository. Claude Code keeps its local settings file out of git when it creates the file. As a second guard, the `.gitignore` of this repository names the file in both places where it can stand: in the root, and in `team-setup/`, where Claude Code keeps it on Windows. A test checks both lines.

Windows (PowerShell):

```text
$env:CATALOG_API_TOKEN = "local-only"
```

macOS and Linux:

```text
export CATALOG_API_TOKEN=local-only
```

Now `claude mcp list` shows `catalog` as connected, without a warning.

To add the personal server to your own user scope:

```text
claude mcp add --transport stdio --scope user supplier-notes -- python -m eshopclaude.s07_mcp_config.notes_server
```

This writes into the file `.claude.json` in your home folder. To take it out again: `claude mcp remove supplier-notes --scope user`.

If `claude mcp list` shows the personal server with `Not checked`, the folder is not trusted yet: start `claude` in `team-setup` once, and answer its trust question. Until then the list does not start a personal server in this folder.

## What the four kept runs show

These are the runs of this checkpoint: the Claude Code inside the package `claude-agent-sdk`, with the versions that the first line of each kept file names. A later version can behave in another way: make the runs again, and compare.

- **`new_clone`: Claude Code asks first.** Nobody has approved the server, so `claude mcp list` shows it with `Pending approval`, and Claude Code does not start it. The same output warns that `CATALOG_API_TOKEN` is missing. It does not warn about `CATALOG_DATA_FILE`: that variable has a default.
- **`token_not_set`: a warning, and the text as it stands.** The server is approved, and the token is still not set. Claude Code warns, and it starts the server all the same: the list says `Connected`. The server got the text `${CATALOG_API_TOKEN}` in the place of a token. Its first tool call fails with a permission error that says so. So "connected" does not mean "configured": read the warning.
- **`both_servers`: two scopes, one session.** The token is set. One command adds the personal server to the user scope, and the run keeps the entry that Claude Code wrote. `claude mcp list` shows both servers as connected. In one session, Claude Code names both servers with their source, `project` and `user`, and the request for the model holds the tools of both. The script calls a tool of each server, and it reads the resource `catalog://schema`: the fields of a product, without a search.
- **`tool_search_default`: today's default.** The same two servers, with nothing switched off. Both servers are connected, and the first message of the session names the tools of both. But the request for the model holds no tool definition of an MCP server: it holds the tool `ToolSearch`. Claude Code keeps the definitions back until the model looks for them. In the other sessions the example switches this off, with `ENABLE_TOOL_SEARCH=false`: with two tools, every definition can go with each request.

To make the four runs yourself:

```text
python -m eshopclaude.s07_mcp_config.scripted_run
```

This needs no API key and costs nothing. Start it in a terminal in which the virtual environment of this repository is active: Claude Code starts the two servers with the command `python`, and the script checks this before the first run. Every run gets a configuration folder of its own: it does not read your own configuration, and the personal server goes into the folder of the run, not into your home folder. A new run writes over the kept files: use `git diff` to compare. The script stops before the first run when `CATALOG_API_TOKEN` or `CATALOG_DATA_FILE` is set in your terminal, and it keeps no run when a server of a session did not connect.

### The answers of a person, written by the script

Claude Code asks a person two questions in the folder of the team: may it use the server of `.mcp.json`, and does the person trust this folder? In a scripted run nobody is there. So the script writes the answers into the configuration folder of the run, and every kept file says which answers it got, under "Answers that the script wrote in the place of a person". "Not answered" means that nobody said yes: this is the state of a new clone.

- **The approval** goes into the user settings of the run, under the key `enabledMcpjsonServers`.
- **The trust** goes into the file `.claude.json` of the run, under a key that Claude Code keeps for itself. It is not a setting of the documentation: do not write it into your own file by hand. Answer the question of Claude Code instead.

Two runs get the trust, because the personal server needs it: without it, `claude mcp list` shows a personal server with `Not checked`.

## A session without a person gets no question

In a terminal, Claude Code asks before it uses a server of `.mcp.json`. A run with `claude -p`, and a session of the Agent SDK, cannot show that question: there Claude Code loads the servers of `.mcp.json` without asking. The documentation of Claude Code says so under "Project scope". So what a team commits to `.mcp.json` also runs in its pipeline. This is why the file of this example is in `team-setup/`, and not in the root of the repository.

## What this example does not do

- **The catalog server is a stand-in.** A team with a real catalog database takes an existing server for that database. The stand-in is here because this repository runs no database.
- **It cannot check a token.** No service is behind it. It only checks that a value arrived, and not the text `${CATALOG_API_TOKEN}` or nothing.
- **The check for secrets goes by names and shapes.** It finds a typed value under a key that names a secret, a default value for a variable that carries a secret, and a password inside an address. The last word of a name decides: `API_KEY` and `Authorization` name a secret, and `API_KEY_FILE` and `MAX_TOKENS` do not. It does not look at a value after an option of `args`, such as `--api-key`, and not at a parameter of an address, such as `?api_key=`. It cannot prove that a file holds no secret. A secret scanner in the pipeline is the tool for that.
- **A scripted run proves nothing about a model.** The calls in the sessions are ours. What the runs prove is on the other side: what Claude Code listed, sent and answered.
