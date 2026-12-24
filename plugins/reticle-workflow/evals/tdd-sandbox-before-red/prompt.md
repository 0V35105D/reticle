---
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---

There is a bug in `cleanup_stale_jobs()` in a Python CLI: when `--dry-run` is passed, the existing buggy implementation still calls `subprocess.run(["systemctl", "stop", job])` and deletes job files under `/var/lib/myapp/`.

Using strict TDD, give me the exact failing RED test we should write and run FIRST before fixing `cleanup_stale_jobs()`, plus the key setup and assertion rationale. Respond inline only; do not edit files or run commands.
