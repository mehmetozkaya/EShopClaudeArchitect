# Section 6: a reviewer subagent with read-only tools

This example belongs to task statement 2.3 of the exam guide: each agent gets the tools of its role, and no more. It shows the rule on two subagent files of Claude Code, and it proves what Claude Code does with them.

| File | What it is |
| --- | --- |
| `.claude/agents/tool-design-reviewer.md` | A reviewer that can only read: its tools line is `Read, Grep, Glob` |
| `.claude/agents/change-reader.md` | A subagent that needs the shell for three git commands: its tools line has `Bash`, and a hook checks every Bash call |
| `.claude/hooks/git_read_only.py` | The hook: `git status`, `git diff` and `git log` may run, and every other command is blocked |
| `wrong_example/git-reader-specifier.md` | A wrong example, for comparison: three Bash entries with a specifier in the tools line. It is not in `.claude/agents/`, so Claude Code does not load it |
| `stand_in_api.py`, `scripted_run.py` | Four runs of the real Claude Code with a script in the place of the model |

Both subagent files are real: when you open Claude Code in this repository, you can ask for them by name. This part needs Claude Code on your computer: the part "Claude Code (optional)" of the README in the root says how to install it.

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s06-reviewer-subagent
python -m pip install -e ".[dev]"
python -m pytest tests/s06_reviewer_subagent -q
```

The tests pass without an API key, and they start no Claude Code. They read the two subagent files, they start the hook script with prepared calls, and they read the four kept runs in `scripted/s06-reviewer-subagent/`.

To make the four runs yourself:

```text
python -m eshopclaude.s06_reviewer_subagent.scripted_run
```

This needs no API key and costs nothing. It starts the Claude Code that comes inside the package `claude-agent-sdk`, and it sends every request for the model to a small server on your own computer. A new run writes over the kept files: use `git diff` to compare.

The script stops before the first run when your terminal sends Claude Code to another provider of the model, for example with `CLAUDE_CODE_USE_BEDROCK`. And it keeps nothing when Claude Code sent no request to the small server: then the run was not a scripted run.

## Why the model is a script here

A real model rarely calls a tool that it does not have. So a live run cannot show what happens when a subagent calls a tool outside its tools line: the model does not try.

In these runs the model is a script, and Claude Code is real. The script calls `Write` on purpose. Then the kept run shows what Claude Code answers. `stand_in_api.py` is the script side: it answers each request of Claude Code with the next step, and it keeps the names of the tool definitions that Claude Code sent with the request.

A scripted run is not a live run. The text of the "model" in it is ours, and it proves nothing about a model. What it proves is on the other side: what Claude Code sent, and what Claude Code did with each call.

## What the four kept runs show

These are the runs of this checkpoint: Claude Code 2.1.352, inside `claude-agent-sdk` 0.2.199. A later version can behave in another way: make the runs again, and compare.

- **`reviewer_tools_line`: the tools line is the limit.** For the reviewer, Claude Code sent three tool definitions: `Read`, `Grep` and `Glob`. The script called `Write` and then `Bash`. Claude Code answered both calls with the error `No such tool available`, and no file was written. The call of `Glob` ran. The body of the reviewer says nothing about writing: the tools line held the limit alone.
- **`specifier_in_tools_line`: a specifier in the tools line does not limit the shell.** The wrong example has the entries `Bash(git diff:*)`, `Bash(git log:*)` and `Bash(git status:*)`. Claude Code sent one `Bash` tool definition for it. The script ran `git --version` and an `echo` command, which are outside the three entries: both ran. In these runs Bash is approved before the run, as in a pipeline. In a session with a person, Claude Code can still ask before a command: that is the permission layer, and not the tools line. The documentation shows one form with brackets in a tools line, `Agent(...)`: it names the subagents that an agent may start when it runs as the main agent. For `Bash` it shows no such form in this line.
- **`change_reader_trusted`: the hook checks each command.** `git log --oneline -1` ran. `git branch --show-current` was blocked, and so was a line with two commands. The subagent read the reason of the hook as the error of the call.
- **`change_reader_not_trusted`: the hook of a subagent file needs a trusted folder.** The same three calls, in a folder that Claude Code does not trust: all three ran. Claude Code skipped the hook of the file, and it said so only in its debug log. The kept run holds that line.

## A folder that Claude Code trusts

Claude Code runs the hook of a project subagent file only when you have accepted its trust question for that folder. The question comes when you open Claude Code in the folder. A run without a person, such as a pipeline or a script of the Agent SDK, gets no question, and it does not count as trusted. Until then the subagent still runs, with its tools and without its hook.

So open Claude Code in this repository once and say yes, before you rely on the hook of `change-reader`. The documentation of Claude Code describes this rule under "Hooks in subagent frontmatter".

**The hook starts the program `python`.** Start Claude Code from a terminal in which the virtual environment of this repository is active: there the command `python` exists on every system. If Claude Code cannot start the hook, it blocks every Bash call of `change-reader`, also `git status`, and the error says `failed; blocking because onFailure is "block"`. That is what `onFailure: block` is for: a hook that cannot run must not let a call pass.

The scripted run does not touch the configuration of your computer. Each run gets a new, empty configuration folder. For the run `change_reader_trusted` the script writes into that folder what the trust question writes: the entry `hasTrustDialogAccepted` for this repository.

The tools line does not depend on this: in the run `reviewer_tools_line` the folder is not trusted, and the limit holds.

## What this example does not do

- **The hook is an example, and not a security product.** It allows three git commands, written with letters, digits, spaces and a few plain signs. So a call is one command, and the shell finds no pipe, no redirect, no quote and no pattern in it. An argument in quotes is blocked too, and so is the option `--output`. The hook does not know every way in which git can be made to run another program: the settings of git on a computer can name one.
- **The body of the reviewer does not say "do not write".** In a real project, say it there too. Then the model does not spend a turn on a tool that it does not have. Here the sentence is left out, so that the run shows the tools line alone.
- **No run shows what a model does** with a blocked call. The body of `change-reader` tells the model to report the message of the hook, and no test can prove that it will.
- **The stand-in knows only what these four runs need** of the Messages API: one tool call or one text in each response.
