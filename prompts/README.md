# Prompts

This repository was built with Claude Code, one checkpoint at a time. Each file in this folder is the prompt of one checkpoint. A checkpoint is a git tag.

| File | Checkpoint (tag) | What it builds |
| --- | --- | --- |
| `01_s00-start.md` | `s00-start` | The starting point: the data files, an empty package, one test file |
| `02_s03-loop.md` | `s03-loop` | Section 3: the support loop on the Messages API, a wrong loop for comparison, and the model as a script |
| `03_ce01-support-loop.md` | none | The coding exercise CE01, Run the support loop: the file of the student, the solution and the evaluation file |
| `04_s03-sdk-agent.md` | `s03-sdk-agent` | Section 3: the same support task as one agent of the Claude Agent SDK, with two custom tools and a kept live run |
| `05_s04-coordinator.md` | `s04-coordinator` | Section 4: a research coordinator with two subagents, three research tools and a kept live run |
| `06_s04-context-passing.md` | `s04-context-passing` | Section 4: the findings as data, the prompt of a subagent with every finding and its source, and two kept live runs |
| `07_ce02-subagent-prompt.md` | none | The coding exercise CE02, Write the subagent's prompt: the file of the student, the solution and the evaluation file |
| `08_s05-hooks.md` | `s05-hooks` | Section 5: the refund gate, the limit hook, the handoff summary, one format for the tool results, and two kept live runs |
| `09_ce03-refund-gate.md` | none | The coding exercise CE03, The refund gate: the file of the student, the solution and the evaluation file |
| `10_s06-tool-errors.md` | `s06-tool-errors` | Section 6: full tool descriptions, one error builder, four kinds of failure and the empty result |
| `11_ce05-four-kinds-of-failure.md` | none | The coding exercise CE05, Four kinds of failure: the file of the student, the solution and the evaluation file |
| `12_lab1-support-agent.md` | `lab1-support-agent` | Lab 1: five written steps, the script of the live runs, eight kept live runs and their tests |
| `13_s06-reviewer-subagent.md` | `s06-reviewer-subagent` | Section 6: two subagent files, a hook before the shell commands of one of them, and four kept scripted runs with their tests |
| `14_s07-mcp-config.md` | `s07-mcp-config` | Section 7: `team-setup/.mcp.json` with two variables, two small MCP servers, a check for secrets, and four kept scripted runs with their tests |
| `15_s08-team-config.md` | `s08-team-config` | Section 8: the CLAUDE.md files, the topic rules and the settings file of the team in `team-setup/`, a check of them, and six kept scripted runs with their tests |
| `16_s08-skill.md` | `s08-skill` | Section 8: the skill `service-map` and the command `service-summary` in `team-setup/.claude/`, a check of them, and two kept scripted runs with their tests |
| `17_s08-path-rules.md` | `s08-path-rules` | Section 8: two rule files with `paths` in `team-setup/.claude/rules/`, the files that they match, and two kept scripted runs with their tests |
| `18_s09-ci-review.md` | `s09-ci-review` | Section 9: the review job of the team in `team-setup/`, its helper and its schema, three kept scripted runs and two kept live runs, with their tests |
| `19_ce06-second-review-run.md` | none | The coding exercise CE06, The second review run: the file of the student, the solution and the evaluation file |
| `20_lab2-team-setup.md` | `lab2-team-setup` | Lab 2: five written steps, the small shop of step 5, the script of its live runs, four kept live runs and their tests |
| `21_main-exercises.md` | none | On `main`: the five coding exercises leave the decision to the student, and every message of a failed test fits its fault |
| `22_main-own-loop.md` | none | On `main`: one file names the model, and one kept live run of our own loop on the Messages API |
| `23_main-readme-and-labs.md` | none | On `main`: the set-up in the root README, the tables "Build it yourself" of the two labs with their test, and repairs in the other README files |
| `24_s10-review-prompt.md` | `s10-review-prompt` | Section 10: two review prompts, the change that they review, two kept live runs with their labels, and the count of the dismissed findings, with their tests |
| `25_ce07-which-category.md` | none | The coding exercise CE07, Which category do we switch off?: the file of the student, the solution and the evaluation file |
| `26_s11-invoice-schema.md` | `s11-invoice-schema` | Section 11: the extraction tool for supplier invoices, its schema, two settings of the request and three kept live runs, with their tests |
| `27_s11-validation-retry.md` | `s11-validation-retry` | Section 11: three more fields for the checks, the validation with Pydantic, and the retry loop with prepared answers, with their tests |
| `28_s11-batch-plan.md` | `s11-batch-plan` | Section 11: the plan of a batch, its requests, the match by `custom_id`, and what goes out again, with their tests |
| `29_ce08-ce09-ce10.md` | none | Three coding exercises: CE08, The invoice schema check, CE09, The validation and retry loop, and CE10, The batch window: for each one the file of the student, the solution and the evaluation file |
| `30_lab3-extraction.md` | `lab3-extraction` | Lab 3: eight harder supplier documents, the pipeline in four written steps, a program that writes the 100 documents of a batch, the script of the live runs, five kept live runs and their tests |
| `31_s12-case-facts.md` | `s12-case-facts` | Section 12: a long support case as data, the trim of an order, the case facts, the builder of the context and two kept live runs, with their tests |
| `32_s12-escalation-rules.md` | `s12-escalation-rules` | Section 12: nine support messages, four escalation rules in one list, the text for the system prompt and a table with two bad signs, with their tests |
| `33_ce12-ce11.md` | none | Two coding exercises: CE12, Escalate or resolve, and CE11, The case facts block: for each one the file of the student, the solution and the evaluation file |
| `34_s13-confidence-routing.md` | `s13-confidence-routing` | Section 13: 90 documents with their papers, a tool with a confidence for each value, the accuracy table, the limits, the router, the sample and one kept live run, with their tests, and what every live run of the course cost |
| `35_s13-claims-merge.md` | `s13-claims-merge` | Section 13: three web pages, the claims of two subagents, the merge that never picks a value, and the report in four parts, with their tests |
| `36_ce13-ce14.md` | none | Two coding exercises: CE13, Route by confidence, and CE14, Merge the claims: for each one the file of the student, the solution and the evaluation file |
| `37_lab4-research.md` | `lab4-research` | Lab 4: a research pipeline in five written steps, with two subagents that report data, a gate for a claim without its source, a time limit for each source, a subagent that writes the report, the script of the live runs, five kept live runs and their tests |
| `38_lab4-readme.md` | none | On `main`: two sentences in the README of lab 4, on the reason for a lost empty search |

How a prompt was used: Claude Code was opened in the root of the repository, and was told: "Read prompts/<file> and follow it step by step."
