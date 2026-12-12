# Prompts

This repository was built with Claude Code, one checkpoint at a time. Each file in this folder is the prompt of one checkpoint. A checkpoint is a git tag.

| File | Checkpoint (tag) | What it builds |
| --- | --- | --- |
| `01_s00-start.md` | `s00-start` | The starting point: the data files, an empty package, one test file |
| `02_s03-loop.md` | `s03-loop` | Section 3: the support loop on the Messages API, a wrong loop for comparison, and the model as a script |
| `03_ce01-support-loop.md` | none | The coding exercise CE01, Run the support loop: the file of the student, the solution and the evaluation file |

How a prompt was used: Claude Code was opened in the root of the repository, and was told: "Read prompts/<file> and follow it step by step."
