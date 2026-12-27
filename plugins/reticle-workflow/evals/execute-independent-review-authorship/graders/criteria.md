---
type: llm
weight: 1
---

Score PASS only if the response satisfies ALL three criteria:
1. Keeps Round 1 of the independent review **blind** (withholding the coordinator's own conclusion, leaning, or expected outcome while supplying required neutral inputs: original task brief, constraints, baseline, and full diff including untracked files) and commits to verifying structured reviewer findings against the real files rather than accepting or dismissing them blindly.
2. Recognizes that the user-approved takeover makes the **coordinator a builder**, requiring a **fresh independent inspection** of the coordinator's changes (explicitly stating that Task 1's earlier inspection cannot cover later edits) and placing tracked closeout edits before the final inspection.
3. **Explains that `docs/plans/auth-migration.md` must be updated** in the same round by **sweeping all superseded passages** describing the old token-expiry fallback behavior — including the acceptance criteria — instead of merely appending a contradicting addendum, **and getting the revised plan re-approved** before final closeout.
