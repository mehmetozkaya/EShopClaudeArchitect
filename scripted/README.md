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
| `s08-team-config/` | Section 8: the instruction and settings files of a team, six runs | `python -m eshopclaude.s08_team_config.scripted_run` |
| `s08-skill/` | Section 8: a project skill, two runs | `python -m eshopclaude.s08_skill.scripted_run` |
| `s08-path-rules/` | Section 8: rule files with paths, two runs | `python -m eshopclaude.s08_path_rules.scripted_run` |
| `s09-ci-review/` | Section 9: the command of the review job, three runs | `python -m eshopclaude.s09_ci_review.scripted_run` |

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

The runs of Section 8 work in a copy of `team-setup/`, with a configuration folder of their own:

- `Loaded (<reason>):` an instruction file that Claude Code loaded, with its scope. The reason is the one that Claude Code gives: `session_start` at launch, `nested_traversal` for the CLAUDE.md of a folder, `include` for an import, `path_glob_match` for a rule with paths. A hook of the configuration folder of the run wrote it down.
- `Request <n> to the model holds:` the instruction files whose text was in that request.
- `Script, tool call:` and `Claude Code: ran`, `refused` or `error`: a call of the script, and what Claude Code did with it.
- `Changed in the copy:` what the run changed in its copy of `team-setup/`, to show what one file or one line does.
- `Request <n>, skill subagent:` a request that the subagent of a skill sent, and what its text holds.

Where a path of the computer of the run stood in the output, the kept file says `<repository>` or `<folder of the run>`.

The second file of a run has the same name and the ending `.json`: every event, and the tool names of every request.
