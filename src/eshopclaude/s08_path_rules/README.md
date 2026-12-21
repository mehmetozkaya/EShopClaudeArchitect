# Section 8: rule files that load by path

This example belongs to task statement 3.3 of the exam guide: path-specific rules. Two rule files of the team have `paths` in their frontmatter, so Claude Code loads each one only when Claude works with a matching file. The files are in `team-setup/.claude/rules/`.

| File | What it is |
| --- | --- |
| `team-setup/.claude/rules/testing.md` | The rule for the tests: `paths` holds `**/tests/**/*.py`. The test files of the team are in the folders of two services, so one CLAUDE.md in one folder could not cover them |
| `team-setup/.claude/rules/ordering-tools.md` | The rule for the tools of the Ordering agent: `paths` holds `services/ordering/tools/**` |
| `team-setup/.claude/rules/api-conventions.md` | A rule without `paths`, as the other two topic rules: it loads in every session |
| `rule_files.py` | Says which rule files load for a file of the team |
| `wrong_example/testing-unquoted.md` | The rule for the tests with its pattern not in quotes. Claude Code does not load a file of this folder |
| `scripted_run.py` | Two runs of the real Claude Code, without a model |

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s08-path-rules
python -m pip install -e ".[dev]"
python -m pytest tests/s08_path_rules -q
python -m eshopclaude.s08_path_rules.rule_files
```

The tests pass without an API key, and they start no Claude Code. They check the frontmatter of every rule file, they match the patterns against the files of the team, and they read the kept runs in `scripted/s08-path-rules/`. The last command prints the rules of every session, and the rules that load for four files of the team. Give it the path of another file to see its rules.

## How a rule with paths works

- The frontmatter is the part between two lines `---` at the top of the file. `paths` is the only field that Claude Code reads from a rule.
- Each pattern is a glob, relative to the folder that holds `.claude/`: `**` stands for any number of folders, and `*` for any text inside one name.
- The rule loads when Claude reads, writes or edits a matching file, and also when Claude reads one with a shell command such as `cat`. The exam guide says "when editing matching files". Today's documentation also names reading.
- A rule without `paths` loads at launch, in every session.
- Write each pattern in double quotes. A YAML value that starts with `*` is not text: the YAML does not parse. Then Claude Code ignores the frontmatter, and it loads the rule in every session, without an error. The tests and the check of this repository refuse such a file.

## What the two kept runs show

To make the two runs yourself, with the virtual environment of this repository active: `python -m eshopclaude.s08_path_rules.scripted_run`. No key and no model: each run works in a copy of `team-setup/`, and a hook of its configuration folder writes down each instruction file that Claude Code loads, and why.

- **`path_rules`.** At launch Claude Code loads the root CLAUDE.md and the three rules without `paths`, and neither rule with `paths`. The script reads a test file of the Catalog service: the rule for the tests loads, because of its pattern. The rule for the tools does not. Then the script reads a file of the tools of the Ordering service: the rule for the tools loads. Each rule reaches the model in the request after the read.
- **`unquoted_pattern`.** The copy holds the wrong example in the place of the rule for the tests. No file is read, and the rule for the tests loads at launch all the same. The check of the repository names the line.

A later version of Claude Code can behave in another way: make the runs again, and compare.

## What this example does not do

- A shell command that changes a file, such as `sed -i`, does not load a rule with paths: put a rule that must apply to such changes in a rule without `paths`.
- The function `matches` of `rule_files.py` follows the glob forms of this example: `**`, `*` and `?`. It does not expand braces such as `{ts,tsx}`.
