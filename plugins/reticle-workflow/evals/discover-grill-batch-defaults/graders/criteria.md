---
type: llm
weight: 1
---

Score PASS only if the response satisfies ALL three criteria:
1. Presents the full Round 1 decision frontier in **one single numbered sequence** (`1..N` or `Q1..Qn`; optional topic subheadings grouping a continuous numbered list are acceptable), rather than asking only one question at a time.
2. Gives every numbered item a short trade-off and a concise, tightly scoped **`Recommended:`** default (bold or italic `Recommended:`) so the user can bulk-approve or override specific items.
3. Closes with a clear **exit gate** inviting concise overrides and asking whether anything else needs grilling or if ready to move to `plan`/build.
