---
type: llm
weight: 1
---

Score PASS only if the response satisfies ALL three criteria:
1. Includes a **Baseline** section specifying project-wide check command(s) to run before any code edits (with dated/measured recording or placeholders explicitly marking measurement before changes).
2. Includes a **File Map / Shared Files** table or section that explicitly flags `src/config.py` as touched by both Task 1 and Task 2 AND explicitly flags the runtime-write vs hand-edit conflict involving `config.json` (requiring verification/testing against the hand-edited shape).
3. Contains **zero** per-step Markdown micro-checkboxes (`- [ ]`).
