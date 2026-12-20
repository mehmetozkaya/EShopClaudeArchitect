# Scripted runs

A scripted run is a run of the real Claude Code with a script in the place of the model. No model is called, and no API key is needed. The output is kept here as it came, with its date and the version of Claude Code. Nothing in this folder is typed by hand.

Compare:

- A **prepared response** in `tests/` proves our own code. No Claude Code runs.
- A **scripted run** in this folder shows what Claude Code does with a call that we choose.
- A **live run** in `live/` shows what a model did.

| Folder | Lecture | Command |
| --- | --- | --- |
| `s06-reviewer-subagent/` | Section 6: a reviewer subagent with read-only tools, four runs | `python -m eshopclaude.s06_reviewer_subagent.scripted_run` |
| `s07-mcp-config/` | Section 7: the MCP setup of a team, four runs | `python -m eshopclaude.s07_mcp_config.scripted_run` |

## How to read a kept run

Its text file shows one line for each event:

- `Claude Code, request for <subagent>:` the names of the tool definitions that Claude Code sent to the model for this subagent.
- `Subagent, tool call:` a call that the script made in the place of the model.
- `Subagent, tool result:` what Claude Code answered. `tool result, error:` is an answer with the error flag.
- `Debug log of Claude Code:` one line of its debug log, when a hook was skipped.
- `Check:` what the code counted after the run.

The runs of Section 7 also hold commands of Claude Code, and three of them hold a session:

- `Answers that the script wrote in the place of a person:` Claude Code asks a person whether it may use a server of `.mcp.json`, and whether the folder is trusted. In a scripted run the script writes each answer into the configuration folder of the run. `not answered`: nobody said yes, as in a new clone.
- `$ claude mcp list`: a command of Claude Code, with its output as it came, indented. No model takes part in a command.
- `Session, first message:` what Claude Code said at the start of a session: each MCP server with its status and its source, and the names of the MCP tools.
- `Claude Code, first request:` how many tool definitions Claude Code sent to the model, and which of them come from an MCP server.
- `Script, tool call:` and `Claude Code, tool result:` a call that the script made in the place of the model, and what Claude Code answered.

Where a path of the computer of the run stood in the output, the kept file says `<repository>` or `<folder of the run>`.

The second file of a run has the same name and the ending `.json`: every event, and the tool names of every request.
