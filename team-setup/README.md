# The team setup

This folder stands for the root of the repository of the EShopClaude team. It holds the files of Claude Code that the whole team gets through version control. The folders `services/` and `docs/` hold small stand-in files: no code of the shop runs here.

| File | What it is |
| --- | --- |
| `.mcp.json` | The MCP servers of the team: the project scope of Claude Code. One server, `catalog`, with its token from the environment |
| `CLAUDE.md` | The instructions for everybody, in a few lines. Claude Code loads it at launch |
| `services/ordering/CLAUDE.md` | The instructions of the Ordering service. Claude Code loads it when Claude works on a file in that folder. It imports `docs/standards/payments.md` |
| `services/catalog/CLAUDE.md` | The instructions of the Catalog service. It imports `docs/standards/catalog-data.md` |
| `docs/standards/` | Two standards files. Each one loads with the CLAUDE.md that imports it, and not before |
| `.claude/rules/` | Three topic rules: API conventions, deployment and security. They have no `paths`, so Claude Code loads them at launch |
| `.claude/rules/testing.md` | The rule for the tests. Its `paths` holds `**/tests/**/*.py`, so it loads when Claude reads or edits a test file, in any folder |
| `.claude/rules/ordering-tools.md` | The rule for the tools of the Ordering agent. Its `paths` holds `services/ordering/tools/**` |
| `.claude/settings.json` | The settings of the team. Two deny rules: no tool of Claude may read `.env` or a file in `secrets/`. One hook: the formatter runs after every edit |
| `.claude/hooks/format_after_edit.py` | The formatter of the hook: it removes the spaces at the line ends of the file that Claude edited |
| `.claude/skills/service-map/SKILL.md` | A project skill: `/service-map` and the name of a service. It runs in a subagent of its own (`context: fork`). It may read, and it cannot write, edit or run a command |
| `.claude/commands/service-summary.md` | A command file, the older form: `/service-summary` and the name of a service. It runs in the main conversation |
| `REVIEW.md` | The instructions for the review of a pull request, and for nothing else: what is important, what to always check, what not to report |
| `.github/workflows/claude-review.yml` | The review job of the team: Claude Code reviews each push to a pull request, headless, and posts its findings as inline comments. Here it is an example: no pipeline runs it |
| `ci/review_job.py` and `ci/review-finding.schema.json` | The helper of the review job, and the schema of a finding |

To open Claude Code in this folder, you need Claude Code on your computer: the part "Claude Code (optional)" of the README in the root says how to install it.

Start Claude Code in this folder to work as the team works: Claude Code reads `.claude/settings.json` only from the folder where it starts. A session that starts in the root of this repository gets none of these files at launch. When Claude reads or writes a file in this folder, Claude Code still loads the CLAUDE.md files and the rules of this folder at that moment, but the deny rules and the hook of its settings file do not apply. The examples of the other sections do not work with the files of this folder, so they run as before.

The hook starts the command `python`. Start Claude Code here with the virtual environment of this repository active: in a terminal that has only `python3`, as often on macOS and Linux, the hook fails after every edit, and Claude sees the error.

What each file is for, how to check them, and what the kept runs show: `src/eshopclaude/s08_team_config/README.md` for the instruction and settings files, `src/eshopclaude/s08_skill/README.md` for the skill and the command, and `src/eshopclaude/s08_path_rules/README.md` for the rules with paths, and `src/eshopclaude/s09_ci_review/README.md` for the review job.
