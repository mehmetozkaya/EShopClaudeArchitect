# Step 5: plan mode or direct execution

**The guide's step:** try plan mode against direct execution on tasks of different size: a bug fix in one file, a library migration over several files, and a new feature with more than one valid way to build it. Observe when plan mode gives value.

**The code:** the small shop in `labs/lab2/workspace/`: a package `shop` and its tests. Five modules use an old helper, `shop.money_v1`, and the team moves to the money type in `shop.money`. One module, `shop/search.py`, has a bug: a product without a name breaks the search.

**The four runs** (`python -m eshopclaude.lab2_team_setup.live_run`): each one is one command of Claude Code, headless, in a copy of `team-setup/` with the shop in it.

| Run | The task | The mode | Why this mode |
| --- | --- | --- | --- |
| `bug_fix_direct` | The failing test, with its stack trace | `acceptEdits`: direct execution | One file, a clear cause, a clear check |
| `migration_plan` | Move five modules to `shop.money` | `plan`: Claude reads, and writes its plan into the plan file that Claude Code names; no file of the shop changes | Many files: see every place before the first edit |
| `migration_direct` | The plan file of the run before, carried out | `acceptEdits`: direct execution | The investigation is done: the plan is the scope |
| `feature_plan` | Save a basket, and come back to it on another device | `plan` | More than one valid way: choose before you build |

The second and the third run together are the guide's combination: plan mode for the investigation, then direct execution for the change.

**What to look at in each kept run** (`labs/lab2/recorded/`):

- `step5_bug_fix_direct.txt`: the files that changed, and the tests before and after.
- `step5_migration_plan.txt`: the plan file of Claude Code, the modules that the plan names, and the check that no file of the shop changed. In plan mode Claude Code tells the model to write its plan into a plan file of its configuration folder, the only file that it may write; the script keeps that file in the run.
- `step5_migration_direct.txt`: the files that changed, whether a module still imports `shop.money_v1`, and the tests before and after. The bug of `shop/search.py` is not part of this task, so one test still fails after the run, as before it.
- `step5_feature_plan.txt`: the plan file with the ways to build the feature, and the check that no file of the shop changed.

**What to remember:** plan mode when the change is large, has several valid approaches, or touches many files; direct execution for a small change with a clear scope. A plan can become the scope of a direct run.
