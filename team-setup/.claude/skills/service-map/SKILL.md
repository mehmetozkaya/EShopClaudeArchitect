---
description: Maps one service of the shop for a new developer, with its entry points, the files behind them and its tests. Use it when someone asks how a service works or where to start.
argument-hint: "[service-name]"
context: fork
allowed-tools: Read Grep Glob
disallowed-tools: Write Edit Bash
---

# Skill: map one service

Map the $ARGUMENTS service of this repository for a new developer.

1. Find the folder of the service under `services/`. If there is no such folder, say so and stop.
2. Read its README.md and its CLAUDE.md.
3. Find its entry points and its tests: with Glob and Grep where this session has them, and otherwise from the files that its README.md names. Read only these files.
4. Report in at most ten lines: each entry point with its file, the files behind it, and the tests.

Do not change any file.
