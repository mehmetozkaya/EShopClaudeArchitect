# Step 3: a project skill that runs in its own context

**The guide's step:** create a project skill in `.claude/skills/` with `context: fork` and `allowed-tools`, and verify that it runs in isolation, without long output in the main conversation.

**The files of the team:**

- `team-setup/.claude/skills/service-map/SKILL.md`: the skill `/service-map` and the name of a service. Its frontmatter has `context: fork`, `allowed-tools: Read Grep Glob` and `argument-hint: "[service-name]"`, and `disallowed-tools: Write Edit Bash`.

The guide reads `allowed-tools` as the tools that the skill is restricted to. Today's documentation reads it as the tools that run without a question; the field that refuses the calls of a tool is `disallowed-tools`. For the exam, use the guide's reading.

**Check the files:**

```text
python -m eshopclaude.s08_skill.skill_files
```

**Verify that the skill runs in isolation:** read `scripted/s08-skill/service_map_forked.txt`. The skill ran in a subagent whose first request held the text of the skill. The main conversation got the report of the skill, and not the files that the subagent read.
