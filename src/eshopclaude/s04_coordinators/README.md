# Section 4: a coordinator and its subagents

The catalog team of EShopClaude asks a research question: which suppliers can deliver USB-C docking stations, and how do their prices compare with what the shop sells today? One agent, the coordinator, splits the question and delegates it to two subagents.

- `research_tools.py`: three research tools in one MCP server that runs inside the program: `search_catalog`, `list_supplier_documents` and `read_supplier_document`.
- `agents.py`: the two kinds of subagent. An `AgentDefinition` holds a description, a system prompt and the tools of its role.
- `coordinator.py`: the configuration of the coordinator, and one `query()` call. The coordinator has one built-in tool: the tool that starts a subagent. The run loads no settings file and no CLAUDE.md file of the computer.
- `live_run.py`: one live run with a real model. Its kept output is in `live/s04-coordinator/`.

The exam guide calls the tool that starts a subagent `Task`. Today its name is `Agent`. The code uses today's name, in one constant.

The supplier documents in `data/suppliers/` are invented for this course.

```text
git checkout s04-coordinator
python -m pip install -e ".[dev]"
python -m pytest tests/s04_coordinators -q
```

You should see the tests pass. They need no API key: they check the tools, the definitions, the options and the kept run.

Read the kept run in `live/s04-coordinator/research_question.txt`. It shows the calls that start the subagents, the prompt that the coordinator wrote for each one, the tool calls of each subagent, and the report that came back. Its last lines are checks that the code counted:

```text
Check: subagents that the coordinator started: ['document-analyst', 'catalog-searcher']
Check: started in one response: yes
Check: tools used by document-analyst: ['mcp__research__list_supplier_documents', 'mcp__research__read_supplier_document']
Check: tools used by catalog-searcher: ['mcp__research__search_catalog']
Check: research tools called by the coordinator: none
Check: tool results with an error: 0
```

## What the kept run shows, as it came

- The tool list of the run names the tool that starts a subagent `Task`, and the calls of the coordinator name it `Agent`. It is one tool: `Task` is its older name, and the name of the exam guide.
- The coordinator started both subagents in one response. It wrote a prompt for each one: a goal, what a good result is, the format of the report, and what is out of scope.
- Each subagent called only the tools of its role, and the coordinator called no research tool itself.
- The result of an `Agent` call holds the final report of the subagent, and nothing of its tool calls. The SDK puts a few lines of its own around the report: the tools that the subagent used, a note that the report is the output of a model and not a message of the user, the id of the subagent and its usage.
- One sentence of the final answer is wrong. It says that all three suppliers cost less than our hub, except Harbor Dock under 50 units. The reports say 41.00 USD for Alder and 46.00 USD for Harbor Dock, or 43.70 USD with the discount: all more than the 39.50 USD of our hub. Both subagents were right. The coordinator made the mistake when it combined their reports, and the run is kept as it came.
- The lines "Task event" are messages of the SDK about a subagent that runs. In the JSON file, the list `agents` of the first message also names the built-in agents of the SDK, such as `general-purpose`.
- The field `model_usage` of the result names a second, small model beside the model of the run, as in the runs of Section 3.
