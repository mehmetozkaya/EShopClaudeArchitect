# Step 1: a project CLAUDE.md for every member

**The guide's step:** create a project-level `CLAUDE.md` with universal coding standards and testing conventions, and verify that every member of the team gets it.

**What you build:** a `CLAUDE.md` in the root of the repository, in git. Keep it short: what holds for every task. A personal preference goes into `~/.claude/CLAUDE.md`, which stays on one computer.

**The files of the team:**

- `team-setup/CLAUDE.md`: four lines for everybody. The last line says where the topic rules are.
- `team-setup/services/ordering/CLAUDE.md` and `team-setup/services/catalog/CLAUDE.md`: the directory level, each with one import.

**Check the files:**

```text
python -m eshopclaude.s08_team_config.instruction_files
```

It names each instruction file, and when Claude Code loads it, and it ends with `Findings: 0`.

**Verify that every member gets it:** read the two kept runs.

- `scripted/s08-team-config/one_developer_at_launch.txt`: a developer with a personal file. At launch Claude Code loaded the project file and the personal file.
- `scripted/s08-team-config/new_member_in_ordering.txt`: a new member with no personal file. The project file loaded at launch all the same, and the file of the Ordering service came when Claude read a file there.

**What to remember:** an instruction for the team goes into the project file, because the user file is not in git.
