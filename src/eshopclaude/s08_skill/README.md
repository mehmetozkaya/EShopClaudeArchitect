# Section 8: a project skill and a command file

This example belongs to task statement 3.2 of the exam guide: custom slash commands and skills. The team has one project skill and one command file, in the folder `team-setup/`, which stands for the root of the repository of the team.

| File | What it is |
| --- | --- |
| `team-setup/.claude/skills/service-map/SKILL.md` | The skill `/service-map`: it maps one service for a new developer. Every developer gets it through version control |
| `team-setup/.claude/commands/service-summary.md` | The command `/service-summary`: a short summary of one service. A file in `.claude/commands/` is the older form, and it still works |
| `skill_files.py` | Reads the skills and the command files of the team: their fields, what each field does, and the faults that it finds |
| `scripted_run.py` | Two runs of the real Claude Code with the skill, without a model |

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s08-skill
python -m pip install -e ".[dev]"
python -m pytest tests/s08_skill -q
python -m eshopclaude.s08_skill.skill_files
```

The tests pass without an API key, and they start no Claude Code. They read the skill and the command, and the kept runs in `scripted/s08-skill/`. The last command prints each field of the skill with what it does.

## The fields of the skill

- **`description`**: what the skill does, and when Claude should use it. Claude reads it in a list of the skills, and chooses the skill by it.
- **`argument-hint`** (the guide): the hint that autocomplete shows, here `[service-name]`. The text of the skill gets the argument where it says `$ARGUMENTS`. The value is in double quotes, because a value that starts with `[` is a list in YAML.
- **`context: fork`** (the guide): the skill runs in a subagent of its own. The subagent does not see the conversation, and its long output stays out of it: the main conversation gets only its report.
- **`allowed-tools`** (the guide): the exam guide teaches it as the tools to which a skill is restricted. Today's documentation says that these tools run without a question while the skill is active, and that Claude can still call another tool, under the permission settings. For the exam, use the guide's meaning.
- **`disallowed-tools`** (today's documentation): the tools whose calls Claude Code refuses while the skill is active. This is the field that keeps our skill from changing a file.

A personal variant of a team skill goes into `~/.claude/skills/` with another name, so that no teammate is affected. When a skill and a command file have the same name, the skill runs: so our command has a name of its own.

## What the two kept runs show

To make the two runs yourself, with the virtual environment of this repository active: `python -m eshopclaude.s08_skill.scripted_run`. No key and no model. Each run is one session with two messages: `/service-map ordering`, and then "What did the map say?". The run allows Write without a question, so a refusal of Write comes from the skill. A Read of a file in the folder of the session needs no approval.

- **`service_map_forked`.** The skill runs in a subagent: its first request holds the text of the skill, with `ordering` in the place of `$ARGUMENTS`. The subagent reads the README.md and the CLAUDE.md of the service. Its call of Write is refused, although the run allows Write: the field `disallowed-tools` did it. The main conversation gets the report of the skill, and not the text of the file that the subagent read.
- **`without_disallowed_tools`.** The same session, in a copy whose skill has no field `disallowed-tools`: the Write runs, and the file is there. So the refusal of the run before came from the field.

In both runs the request of the subagent still holds a definition of Write: the field refuses the call, it does not take the tool away. A later version of Claude Code can behave in another way: make the runs again, and compare.

## Glob and Grep, by platform

On Windows, a session of Claude Code has the tools Glob and Grep. On macOS, Linux and WSL it has neither by default: there Claude searches with `find` and `grep` through the Bash tool. This skill refuses Bash, so there it maps a service from its README.md and the files that the README names. The runs do not name Glob and Grep as allowed tools: naming them would bring them back, and a run would then show a session that a student on macOS or Linux does not have. So the subagent of the runs uses Read only, on every platform.

## What this example does not do

- The check of `skill_files.py` reads the files. It cannot prove what Claude Code does with them: the kept runs show that, for the version that they name.
- The command file has no kept run: it runs in the main conversation, as any message does.
