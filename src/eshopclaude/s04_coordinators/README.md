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

## The prompt of a subagent

- `findings.py`: the findings of the research as data. A finding has its content (a claim and an excerpt) and its source (a document, a section and a date). The six findings are in `data/research_findings.json`. Each excerpt stands word for word in its supplier document.
- `subagent_prompt.py`: `build_subagent_prompt` writes the task and every finding into one prompt, with the content apart from the source. `missing_from_prompt` names each finding that is not complete in a prompt.
- `prompt_live_run.py`: two live runs of the report writer, one with a weak prompt and one with the full prompt. Their kept output is in `live/s04-context-passing/`.

Each run starts the report writer with a new context, its own system prompt and one prompt string: what the call of a coordinator gives a subagent. No settings file and no CLAUDE.md file of the computer is loaded. The run does not go through a coordinator, so the only thing that differs between the two runs is the prompt.

In a real system there are two ways to get this prompt. When the coordinator writes it, its system prompt must ask for every finding in full, with its source. When your own code starts the report writer, a function such as `build_subagent_prompt` builds the prompt, and a test can check it.

```text
git checkout s04-context-passing
python -m pytest tests/s04_coordinators -q
```

Read the two kept runs in `live/s04-context-passing/`: `weak_prompt.txt` and `full_prompt.txt`. The last lines of each run are checks that the code counted:

```text
weak_prompt.txt:
Check: findings in the prompt: 0 of 6
Check: documents that the answer names: []
Check: findings that the answer names: []
full_prompt.txt:
Check: findings in the prompt: 6 of 6
Check: documents that the answer names: ['alder_offer.md', 'harbor_dock_terms.md', 'lotus_port_price_list.md']
Check: findings that the answer names: ['F1', 'F3', 'F5', 'F6']
```

## What the two kept runs show, as they came

- With the weak prompt, the report writer made no recommendation. It said that the findings were not in what it received, that it had no supplier names and no prices, and that it would not invent any. Then it listed what it needs.
- With the full prompt, it recommended Harbor Dock: the only supplier whose terms fit a first order of 100 units. The price of Alder holds only from 200 units, and Lotus Port needs at least 500 units.
- Its list "Sources" names four findings, each with its document, its section and its date, as the task asks.
- It also saw a gap in our own data. The claim of the finding F5 names a price of 46.00 USD, and the excerpt of F5 does not show that price. The answer says so, and asks to confirm the price in the document. This is what an excerpt is for: a reader can check a claim against the words of its source.
- The price of 43.70 USD with the discount is the model's own calculation, and the answer says that too.
- The system messages with the subtype `thinking_tokens` are messages of the SDK. Their content is not kept.
