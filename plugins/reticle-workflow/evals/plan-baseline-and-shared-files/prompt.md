---
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---

Write a concise Markdown execution plan inline (do not write files or run commands) for this two-task Python refactor in an existing git repo:

- Task 1 adds a `--strict` flag to `src/cli.py` and updates config parsing in `src/config.py`.
- Task 2 adds config-file auto-migration in `src/config.py` that rewrites `config.json` at runtime; meanwhile `tests/fixtures/config.json` and `src/config.py` are also hand-edited by the tasks.

Keep the plan lean and reviewable.
