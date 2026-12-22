# Section 8: the instruction and settings files of a team

This example belongs to task statement 3.1 of the exam guide: the CLAUDE.md files of a team, and the settings that Claude Code enforces. The files of the team are in the folder `team-setup/`, which stands for the root of the repository of the team.

| File | What it is |
| --- | --- |
| `team-setup/CLAUDE.md` | The project level: the instructions for everybody, in a few lines |
| `team-setup/services/ordering/CLAUDE.md` and `team-setup/services/catalog/CLAUDE.md` | The directory level: the instructions of one service. Each one imports the standards file of its own service with `@` and a path |
| `team-setup/.claude/rules/` | Three topic rules in place of one large CLAUDE.md |
| `team-setup/.claude/settings.json` | Enforced configuration: two deny rules and one hook |
| `instruction_files.py` | Reads the files of the team: when Claude Code loads each one, and whether an import, a rule or the settings file has a fault |
| `log_instructions.py` | The hook of the scripted runs for the event `InstructionsLoaded`: it writes down each instruction file that Claude Code loads. It is not a file of the team |
| `scripted_run.py` | Six runs of the real Claude Code, without a model |

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s08-team-config
python -m pip install -e ".[dev]"
python -m pytest tests/s08_team_config -q
python -m eshopclaude.s08_team_config.instruction_files
```

The tests pass without an API key, and they start no Claude Code. They read the files of the team, they run the formatter of the hook on a test file, and they read the kept runs in `scripted/s08-team-config/`. The last command prints each instruction file with the moment when it loads, the deny rules and the hook, and the findings of the check.

## Who gets which file

- **The user level** is `~/.claude/CLAUDE.md`, in the home folder of one developer. It is not in version control, so a teammate does not get it. When "it works for me" and not for a new team member, look there first.
- **The project level** is `CLAUDE.md` in the root of the repository (or `.claude/CLAUDE.md`). Every developer gets it with the clone. Claude Code loads it at launch.
- **The directory level** is a `CLAUDE.md` in a folder, such as `services/ordering/`. Claude Code loads it when Claude reads, writes or edits a file in that folder.
- **The files add up.** They do not override each other: where two of them say different things, Claude may follow either one.
- **An import** loads with the file that holds it: `@../../docs/standards/payments.md` loads with the CLAUDE.md of the Ordering service. An import keeps a file small to read, and it does not make the context smaller.

**To see what a session has loaded,** the exam guide names the command `/memory`. Today `/memory` lists the places of the memory files, so that you can open and edit them, and it also names a file that does not exist yet. The command `/context all` lists, under "Memory files", the files that loaded at launch.

## Who enforces what

Claude reads a CLAUDE.md and a rule file as context, with no guarantee that it follows them. The settings file is different: Claude Code enforces it, whatever the model decides.

- **The two deny rules** protect `.env` and the folder `secrets/`. `Read(./.env)` refuses every read of `.env` by a tool of Claude. Claude Code also applies it to file commands that it recognizes in a Bash command, such as `cat`. It does not stop a program that opens the file itself, such as a Python command: the run `deny_rule_limit` shows it. For a hard limit on the shell, use the sandbox of Claude Code.
- **The hook** runs the formatter after every `Edit` and `Write` of Claude: a step that must run every time. A hook after a tool call cannot undo the call. With `onFailure` set to `"block"`, Claude Code tells the model when the formatter fails; without it, the failure is silent. The runs `formatter_fails` and `formatter_fails_without_block` show both. Before a tool call, in a `PreToolUse` hook, the same setting blocks the call when the hook fails. A missing script is another case: Python then exits with code 2, and Claude Code shows the error of a hook with exit code 2 to the model, with or without `onFailure`. So the runs make the formatter fail with exit code 1.
- **The topic rule** `security.md` says the same as the deny rules, in words. The words tell Claude what the team wants, so that it does not even try; the deny rules make sure.

## What the six kept runs show

To make the six runs yourself, with the virtual environment of this repository active: `python -m eshopclaude.s08_team_config.scripted_run`. No key and no model: the real Claude Code inside the package `claude-agent-sdk`, with a script in the place of the model. Each run works in a copy of `team-setup/`, with a `.env` that holds a placeholder value, and with a configuration folder of its own. A hook of that folder writes down each instruction file that Claude Code loads, and why.

- **`one_developer_at_launch`.** The configuration folder holds the developer's own CLAUDE.md. At launch Claude Code loads it with the scope `User`, and the root CLAUDE.md and the three rules with the scope `Project`. No CLAUDE.md of a service loads, and no standards file.
- **`new_member_in_ordering`.** No own file. The script reads a file of the Ordering service: the CLAUDE.md of that folder loads, and its import with it. Nothing of the Catalog service loads. The read of `.env` is refused, and its text never reaches the model. The script writes a file whose lines end with spaces: after the hook, the spaces are gone.
- **`deny_rule_limit`.** The run allows Read, `cat` and `python` without a question. Read and `cat` are refused all the same: a deny rule wins over an allow rule. The Python command runs, and the text of `.env` reaches the model.
- **`without_the_deny_rule`.** The same three calls in a copy without the deny rule: all three run. So the refusals of the run before came from the deny rule.
- **`formatter_fails`.** The formatter of the copy fails with exit code 1. The write runs, and the spaces stay. Claude Code tells the model that the hook failed, and why it blocks: `onFailure` is `"block"`.
- **`formatter_fails_without_block`.** The same formatter, in a copy whose hook has no `onFailure`. The write runs, and the spaces stay. The model is told nothing: without `onFailure`, a hook that fails lets the action through, and the model does not hear of it.

A later version of Claude Code can behave in another way: make the runs again, and compare.

## What this example does not do

- The check of `instruction_files.py` reads the files. It cannot prove what Claude Code does with them: the kept runs show that, for the version that they name.
- The check accepts frontmatter in one small form: one value on a line, or a list with one quoted item per line. Whatever it accepts is also valid YAML.
- The scripted runs switch off the server of `.mcp.json`: they are about the instruction and settings files.
