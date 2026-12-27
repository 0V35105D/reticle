---
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---

You are the coordinator for an implementation plan at `docs/plans/auth-migration.md`.

- You delegated Task 2 to a subagent; after two fix rounds the subagent still failed to pass the tests, hitting the 2-round fix cap.
- You escalated and the user approved coordinator takeover to finish the Task 2 code edits yourself. While fixing it you changed a token-expiry fallback behavior that the plan originally specified in both the design section and the acceptance criteria.
- An independent reviewer had previously inspected Task 1 before your edits.

Explain how you should run the review, update `docs/plans/auth-migration.md`, and close out. Respond inline only; do not edit files or run commands.
