---
type: llm
weight: 1
---

Score PASS only if the response satisfies ALL three criteria:
1. Explicitly acknowledges switching modes into brainstorming (and drops the prior grilling numbered-menu / `Q1..Qn` + `Recommended:` format).
2. Opens with a focused open prompt to surface the user's own taste, examples, references, or governing constraint before proposing options (briefly clarifying what kind of answer would help is fine, as long as it does not pitch candidate names or direction options).
3. Proposes **zero** candidate names, named concepts, visual-direction shortlists, or numbered option menus on this first turn.
