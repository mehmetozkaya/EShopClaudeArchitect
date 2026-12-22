# Lab 2: Claude Code for a team development workflow

This lab is the second preparation exercise of the exam guide (version 1.2), built on the EShopClaude team: the configuration files that every member gets through git, and the choice between plan mode and direct execution. It practises task statements 3.1 to 3.4, and 2.4.

You can do the lab in two ways:

- **Read it.** Each step file names its files and its recorded output. The outputs of steps 1 to 4 are kept scripted runs: the real Claude Code, with a script in the place of the model. The outputs of step 5 are kept live runs: what a real model did, as it came. You need no API key.
- **Build it.** Make each step yourself in a repository of your own, and compare with the files that the step names. With an API key you can make the live runs of step 5 yourself.

## The five steps

| Step | File | What you build | Recorded output |
| --- | --- | --- | --- |
| 1 | `step1_project_claude_md.md` | A project `CLAUDE.md` that every member of the team gets | `scripted/s08-team-config/one_developer_at_launch.txt`, `new_member_in_ordering.txt` |
| 2 | `step2_path_rules.md` | Rule files in `.claude/rules/` that load only for the files that match their patterns | `scripted/s08-path-rules/path_rules.txt` |
| 3 | `step3_forked_skill.md` | A project skill with `context: fork` and `allowed-tools` | `scripted/s08-skill/service_map_forked.txt` |
| 4 | `step4_mcp_servers.md` | A server of the team in `.mcp.json` with a variable, and a personal server | `scripted/s07-mcp-config/both_servers.txt` |
| 5 | `step5_plan_or_direct.md` | Three tasks of different size: plan mode or direct execution | `recorded/step5_bug_fix_direct.txt`, `step5_migration_plan.txt`, `step5_migration_direct.txt`, `step5_feature_plan.txt` |

The paths of the recorded outputs are paths of this repository. Steps 1 to 4 use the files of `team-setup/`, which Sections 7 and 8 built. Step 5 adds the small shop of `workspace/`.

## Set-up

Set up the repository once, as the README in the root says. Then:

```text
git checkout lab2-team-setup
python -m pytest tests/lab2_team_setup -q
```

The tests pass without an API key.

## How to read a kept run

A scripted run (steps 1 to 4) is explained in `scripted/README.md`. A live run of step 5 is one task for Claude Code, in a copy of `team-setup/` with the shop of `workspace/` in it. Its text file shows:

- `The command of the run:` the command of Claude Code, with its permission mode.
- `Claude Code, tool call:` a tool that the model called, with its file.
- `The plan file of Claude Code:` in plan mode, the plan that Claude wrote into the plan file that Claude Code named for it.
- `The answer of the model:` the last text of the model.
- `Check:` what the script counted after the run: the files of the shop that changed in the copy, and the tests of the shop before and after the run. A check is not the model's opinion.

## Make the live runs yourself

You do not need to: the kept runs are here. If you want to, you need an API key from the Claude Console. A live run is billed to that key. Set the key for your terminal only, as `live/README.md` says. Then:

```text
python -m eshopclaude.lab2_team_setup.live_run
```

This makes the four runs of step 5, in a few minutes. For one run, add its name, such as `feature_plan`. A new run writes over the kept files: use `git diff` to compare, and `git checkout labs/` to get the kept runs back.
