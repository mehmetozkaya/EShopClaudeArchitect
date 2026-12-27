# EShopClaudeArchitect

The code of the course **Claude Certified Architect Foundations (CCAR-F) in Practice** by Mehmet Ozkaya.

Each example shows one design decision of the exam guide (version 1.2) as code, on one case: EShopClaude, an online shop built as microservices.

## What is real, and what the course adds

- **The shop is real.** It has three services (Catalog, Basket, Ordering) and a storefront. Its code is in the repository [EShopClaude](https://github.com/mehmetozkaya/EShopClaude).
- **This repository does not run the shop.** It holds sample data in the shape of the shop's data, in `data/`.
- `data/products.json` holds the same eight products as the Catalog service. `data/orders.json` has the shape of an order of the Ordering service.
- **The course adds what the support case needs and the shop does not have:** `data/customers.json`, the fields `status`, `shippedAt` and `deliveredAt` of an order, and `data/refund_policy.md`.
- **The course also adds the research case:** three supplier documents in `data/suppliers/`, and six findings from them in `data/research_findings.json`. The suppliers are invented for this course.
- **The course also adds two support tools:** `process_refund` and `escalate_to_human` work on the sample data. No money moves, and no person is called.
- **The course also adds one customer without orders,** Lena Novak (`buyer-1006`), for the empty result of Section 6.
- **The course also adds supplier invoices** in `data/invoices/`. The suppliers, the invoices and their numbers are invented.
- **Lab 3 adds eight harder documents** in `labs/lab3/documents/`, and a program that writes 100 more. They are invented too.
- **The course also adds a long support case** in `data/long_case/`: a new customer with three orders, and a conversation of 40 messages. We wrote it.
- **The course also adds nine support messages** in `data/support_messages.json`, for the escalation rules. We wrote them, too.
- **The course also adds three web pages about suppliers** in `data/web_pages/`, and the claims of two subagents in `data/supplier_claims.json`. The pages and their publishers are invented.
- **The agents are examples.** In the tests the model is a script: prepared responses in the shape of the API. So the tests need no API key and no network.

## Set-up, once

You need Python 3.11 or newer, and Git. If you install Python now, take the newest version. Check both in a terminal.

Windows (PowerShell):

```text
git --version
py --version
```

macOS and Linux:

```text
git --version
python3 --version
```

If a command is not found, or Python shows a number below 3.11, install it from [git-scm.com](https://git-scm.com/downloads) or [python.org](https://www.python.org/downloads/), or on Linux with the package manager of your system, and open a new terminal. Then get the repository:

```text
git clone https://github.com/mehmetozkaya/EShopClaudeArchitect.git
cd EShopClaudeArchitect
```

Create a virtual environment for the repository, and install the packages into it.

Windows (PowerShell):

```text
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

macOS and Linux:

```text
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

One of the last lines starts with `Successfully installed`, and the terminal shows `(.venv)` at the start of the line.

If PowerShell blocks `Activate.ps1`, run `Set-ExecutionPolicy -Scope Process RemoteSigned` first. Activate the environment again in every new terminal, before you run a command of this repository.

## Run the tests

```text
python -m pytest -q
```

The last line says `1703 passed`. In a later state of the repository the number is higher, and at a checkpoint it is lower: the folder `test-runs/` holds the output of this command for every checkpoint, and for `main` in `main.txt`.

If you solve an exercise in the folder `exercises/`, some tests of the repository fail, because they expect the unsolved file. The README of the exercise says how to check your own answer.

## Claude Code (optional)

The tests and the kept runs do not need it, and the scripted runs start the Claude Code inside the package `claude-agent-sdk`. You need the command `claude` only where a README asks you to open Claude Code yourself: in Section 6 (the two subagents), in Section 7, and in the folder `team-setup/`.

Windows (PowerShell):

```text
irm https://claude.ai/install.ps1 | iex
```

macOS, Linux and WSL:

```text
curl -fsSL https://claude.ai/install.sh | bash
```

Open a new terminal, and check it with `claude --version`: you should see a version number and `(Claude Code)`. Claude Code needs a paid Claude plan or an account in the Claude Console. The page [Advanced setup](https://code.claude.com/docs/en/setup) of its documentation names the plans, and other ways to install it.

## Live runs (optional)

You do not need one, and you do not need to pay anything to follow the course: every live run is kept. If you want to, you can make each one yourself, with an API key. It is billed to that key: `live/README.md` says how, and what each of our runs cost. To use another model, set `ANTHROPIC_MODEL`.

## Checkpoints

A checkpoint is a git tag. A lecture names its tag, and `git checkout <tag>` gives you the code of that lecture. Git then says that you are in a "detached HEAD" state. That is normal: you look at an older state. To come back: `git checkout main`.

At a checkpoint the README files are older too. When a step there does not work, read the README on `main`, for example on GitHub.

| Tag | What it holds |
| --- | --- |
| `s00-start` | The starting point: the data files, an empty package and one test file |
| `s03-loop` | Section 3: the support loop on the Messages API, a wrong loop for comparison, and the model as a script |
| `s03-sdk-agent` | Section 3: the same support task as one agent of the Claude Agent SDK, with two custom tools and a kept live run |
| `s04-coordinator` | Section 4: a research coordinator with two subagents in the Claude Agent SDK, three research tools and a kept live run |
| `s04-context-passing` | Section 4: the prompt of a subagent with the complete findings and their sources, and two kept live runs |
| `s05-hooks` | Section 5: the refund rules as hooks of the Claude Agent SDK: a prerequisite gate, a limit that hands over to a person, one format for the tool results, and two kept live runs |
| `s06-tool-errors` | Section 6: the four support tools with full descriptions, and a structured error result for each kind of failure |
| `lab1-support-agent` | Lab 1: the support agent with escalation, as five written steps with their recorded outputs and eight kept live runs |
| `s06-reviewer-subagent` | Section 6: a reviewer subagent with read-only tools, a second subagent with a hook before its shell commands, and four kept scripted runs |
| `s07-mcp-config` | Section 7: the MCP setup of a team: one server in `.mcp.json` with its token from the environment, one personal server in the user scope, a check for secrets, and four kept scripted runs |
| `s08-team-config` | Section 8: the instruction and settings files of a team: a short root CLAUDE.md, a CLAUDE.md for each of two services with an import, three topic rules, a settings file with two deny rules and one hook, and six kept scripted runs |
| `s08-skill` | Section 8: a project skill with `context: fork`, `allowed-tools` and `argument-hint`, a command file of the older form, and two kept scripted runs |
| `s08-path-rules` | Section 8: two rule files with `paths`, stand-in test and tool files in two services, a wrong example, and two kept scripted runs |
| `s09-ci-review` | Section 9: a headless review job of the team: the pipeline file, its helper, the schema of a finding, `REVIEW.md`, three kept scripted runs and two kept live runs |
| `lab2-team-setup` | Lab 2: Claude Code for the team, as five written steps: four with the kept scripted runs of Sections 7 and 8, and plan mode against direct execution on a small shop, with four kept live runs |
| `s10-review-prompt` | Section 10: a review prompt before and after: two prompts on one change with two kept live runs, a label for every finding, and a count of the dismissed findings per category |
| `s11-invoice-schema` | Section 11: an extraction tool with a JSON schema for supplier invoices, with two settings and three kept live runs |
| `s11-validation-retry` | Section 11: the validation of a record with Pydantic, and a retry loop that knows when a retry cannot help |
| `s11-batch-plan` | Section 11: the plan of a batch, the match of its results by `custom_id`, and the documents that go out again |
| `lab3-extraction` | Lab 3: a data extraction pipeline on harder supplier documents, as four written steps: a schema with null, a retry loop, two examples and one real batch of 100 documents, with five kept live runs |
| `s12-case-facts` | Section 12: the context of a long support conversation: trimmed tool results, a block with the case facts, a summary and the latest messages, with two kept live runs |
| `s12-escalation-rules` | Section 12: the escalation rules of the support agent as one function, and the same rules with four examples as text for the system prompt |
| `s13-confidence-routing` | Section 13: 90 supplier documents read with a confidence for each value, the accuracy by kind and field, a limit for each cell, the way of every value, and one kept live run |
| `s13-claims-merge` | Section 13: claims as data, each with its source and its date, and a merge that keeps every source and both sides of a conflict |
| `lab4-research` | Lab 4: a multi-agent research pipeline, as five written steps: a coordinator with two subagents, two calls in one response, findings as data with a gate, a source that does not answer, and two sources with different numbers, with five kept live runs |

## Folders

| Folder | What it holds |
| --- | --- |
| `data/` | The sample data of the shop: products, customers, orders and the refund policy |
| `src/eshopclaude/` | The Python package of the examples. It grows with the sections of the course |
| `src/eshopclaude/settings.py` | The one place that names a model |
| `src/eshopclaude/s03_agentic_loops/` | Section 3: the agentic loop. Its own README says how to run it |
| `src/eshopclaude/s04_coordinators/` | Section 4: a coordinator and its subagents. Its own README says how to run it |
| `src/eshopclaude/s05_workflow_control/` | Section 5: the refund gate and the hooks. Its own README says how to run it |
| `src/eshopclaude/s06_tool_design/` | Section 6: tool descriptions and structured errors. Its own README says how to run it |
| `src/eshopclaude/s06_reviewer_subagent/` | Section 6: a reviewer subagent with read-only tools. Its own README says how to run it |
| `src/eshopclaude/s07_mcp_config/` | Section 7: the MCP setup of a team. Its own README says how to run it |
| `src/eshopclaude/s08_team_config/` | Section 8: the instruction and settings files of a team. Its own README says how to run it |
| `src/eshopclaude/s08_skill/` | Section 8: a project skill and a command file. Its own README says how to run it |
| `src/eshopclaude/s08_path_rules/` | Section 8: rule files that load by path. Its own README says how to run it |
| `src/eshopclaude/s09_ci_review/` | Section 9: the review job of a pull request, headless, with a schema and limits. Its own README says how to run it |
| `src/eshopclaude/s10_prompt_precision/` | Section 10: a vague and a precise review prompt, and the count of the dismissed findings. Its own README says how to run it |
| `src/eshopclaude/s11_structured_output/` | Section 11: data from supplier invoices: the extraction tool with its schema, the validation with its retry loop, and the batch plan. Its own README says how to run it |
| `src/eshopclaude/s12_context_escalation/` | Section 12: the context of a long conversation, with the case facts outside of the summary, and the rules for an escalation. Its own README says how to run it |
| `src/eshopclaude/s13_reliability/` | Section 13: which extracted values a person checks, and a report in which every claim keeps its source. Its own README says how to run it |
| `src/eshopclaude/lab1_support_agent/` | Lab 1: the messages of its runs and the script of its live runs |
| `src/eshopclaude/lab2_team_setup/` | Lab 2: the script of the live runs of step 5 |
| `src/eshopclaude/lab3_invoice_pipeline/` | Lab 3: the schema, the loop, the examples and the batch of the pipeline, the 100 documents of the batch, and the script of the live runs |
| `src/eshopclaude/lab4_research_pipeline/` | Lab 4: the coordinator and its subagents, the sources with their time limit, the format of a report with its gate, the checks that follow each claim, and the script of the live runs |
| `tests/` | The tests. Every test runs without an API key |
| `prompts/` | The prompts with which this repository was built with Claude Code |
| `test-runs/` | The output of the build command and the test command, one file per checkpoint |
| `exercises/` | The coding exercises of the course. Each folder holds the file of the student, the solution and the evaluation file |
| `labs/` | The labs of the course: written steps, the recorded output of every step, and a table that lets you build each step yourself. Lab 1 is the support agent with escalation, lab 2 the team setup of Claude Code, lab 3 a pipeline that reads supplier invoices, and lab 4 a research pipeline with several agents |
| `live/` | The kept output of every live run, with its date, its model and its command |
| `scripted/` | The kept output of every scripted run: the real Claude Code, with a script in the place of the model |
| `.claude/` | Files that Claude Code reads in this repository: two subagents in agents/, and one hook script in hooks/ |
| `team-setup/` | The folder that stands for the root of the repository of the team: its `.mcp.json`, its CLAUDE.md files and its `.claude/` folder. Its own README lists every file |

## How this repository was built

With Claude Code, one checkpoint at a time, from the prompt files in `prompts/`.
