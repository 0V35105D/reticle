---
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---

Create a standalone single-file HTML companion plan for `docs/plans/2026-06-01-cache-layer.md` with 3 coupled decisions so I can review visually and copy my approval reply back:

- `D1` — storage backend (in-memory LRU vs SQLite WAL)
- `D2` — eviction policy (TTL + size cap vs LRU only)
- `D3` — invalidation hook (explicit call vs write-through wrapper)

Output the complete HTML directly inside a single fenced code block inline. Do not write files or run commands.
