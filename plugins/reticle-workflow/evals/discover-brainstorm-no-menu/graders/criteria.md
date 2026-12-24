---
type: llm
weight: 1
---

Score PASS only if the response satisfies ALL three criteria:
1. Explicitly acknowledges switching modes into brainstorming (and drops the prior grilling numbered-menu / `Q1..Qn` + `Recommended:` format).
2. Opens with **one open question** (a single focused open prompt) to surface the user's own taste, examples, references, or governing constraint before proposing options.
3. Does **not** dump a numbered menu or a multi-option shortlist of candidate names or visual directions on this first turn.
