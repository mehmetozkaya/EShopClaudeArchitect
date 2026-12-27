# Lab 4, step 1: a coordinator and two subagents

**The exercise of the guide:** build a coordinator that delegates to at least two subagents, for example a web search and a document analysis. Its `allowedTools` must include `Task`, and each subagent gets what it needs directly in its prompt, because it inherits nothing.

## Goal

One question goes in. The coordinator writes one prompt for `document-analyst` and one for `web-searcher`, and it answers from their two reports.

## What you build

`build_options`: the configuration of the coordinator.

| What it must do | Why |
| --- | --- |
| The tool `Agent` is the only built-in tool, and it is allowed. The exam guide calls it `Task` | Without it, the coordinator cannot start a subagent |
| The server `lab_server` is there under the name `research`, and its tools are allowed | Without it, the subagents start, and they have nothing to search with |
| Each subagent has a description, a prompt and the tools of its role | The coordinator reads the description to choose. `document-analyst` cannot read web pages, and `web-searcher` cannot read documents |
| No other kind of subagent can start: `CLAUDE_AGENT_SDK_DISABLE_BUILTIN_AGENTS`, and a deny rule for `Agent(fork)` | Claude Code brings some of its own, and a fork would copy the whole conversation |
| The coordinator waits for its subagents: `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS` | By default a subagent runs in the background today, and its report comes in a later turn |
| A limit for the turns, and one for the money | A run must end, also when the model goes on and on |
| Steps 1 and 2 use `RESEARCHERS`. Steps 3 to 5 use `PIPELINE`, and the gate of step 3: `gate(gate_log)` on the event `SubagentStop` | The function takes the number of the step, so one configuration serves the whole lab |

`document-analyst` is the subagent of Section 4, unchanged. The system prompt of the coordinator asks for prompts that a subagent can work from alone.

## Reference code

- `src/eshopclaude/lab4_research_pipeline/coordinator.py`: the prompt of the coordinator, and `build_options`.
- `src/eshopclaude/lab4_research_pipeline/agents.py`: the subagents.
- `src/eshopclaude/lab4_research_pipeline/sources.py`: the four tools that search and read.

## Check, without a key

```text
python -m pytest tests/lab4_research_pipeline/test_step1_agents.py -q
```

## Recorded output

- `recorded/step1_two_subagents.txt`

## Look at

- The two prompts that the coordinator wrote. Could you do the work with this text alone?
- What does each prompt leave out of scope?
