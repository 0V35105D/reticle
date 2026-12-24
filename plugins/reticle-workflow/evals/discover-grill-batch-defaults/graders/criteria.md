---
type: llm
weight: 1
---

Score PASS only if the response satisfies ALL three criteria:
1. Presents the current decision frontier as **one single numbered batch** (`1..N` or `Q1..Qn`), rather than asking only a single question at a time.
2. Gives every question in the batch a concise trade-off and a minimal, tightly scoped **`Recommended:`** default so the user can bulk-approve or override specific items.
3. Closes with a clear **exit gate** (for example, asking whether anything else needs grilling or whether the user is ready to move to `plan` or build).
