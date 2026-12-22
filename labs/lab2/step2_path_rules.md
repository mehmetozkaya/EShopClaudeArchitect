# Step 2: rule files that load by path

**The guide's step:** create files in `.claude/rules/` with glob patterns in their frontmatter for different areas of the code, and test that each rule loads only when Claude works with a matching file. The guide's examples are `paths: ["src/api/**/*"]` for API conventions and `paths: ["**/*.test.*"]` for testing conventions.

**The files of the team:**

- `team-setup/.claude/rules/testing.md`: `paths` holds `"**/tests/**/*.py"`, so the rule reaches every test file, in any service.
- `team-setup/.claude/rules/ordering-tools.md`: `paths` holds `"services/ordering/tools/**"`, the files of one folder.
- Three topic rules without `paths`: they load in every session.

Put a pattern in double quotes. A pattern that starts with a star and has no quotes breaks the YAML, and then Claude Code loads the rule in every session, without an error.

**Check the files:**

```text
python -m eshopclaude.s08_path_rules.rule_files
```

It prints which rule each file of the team loads.

**Verify that each rule loads only for its files:** read `scripted/s08-path-rules/path_rules.txt`. At launch no rule with `paths` loaded. The rule for the tests came with the read of a test file, and the rule for the tools with the read of a file of the tools.
