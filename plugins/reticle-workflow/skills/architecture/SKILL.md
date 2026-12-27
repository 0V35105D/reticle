---
name: architecture
description: Use when designing module boundaries, auditing codebases for shallow wrappers, or recording ADRs. Skip for routine bugfixes or single-function edits. Focuses on deep modules, seams, and domain vocabulary.
license: MIT
metadata:
  author: 0V35105D
  tags: [workflow, architecture, modules, adr]
---

# Architecture

Reduce cognitive load by putting more capability behind smaller, clearer interfaces — and keep the vocabulary stable across code, tests, and docs.

## 1. Core Vocabulary

- **Module:** A unit of code with a public interface and hidden implementation.
- **Deep module:** Small, stable interface hiding substantial complexity. Optimizes **leverage** (value per concept callers learn) and **locality** (changes, bugs, and tests live in one place).
- **Shallow module:** Interface nearly as complex as its implementation (pass-through wrappers, fragmented helpers). Candidate for merging or deletion.
- **Seam:** Public boundary where behavior is observed or dependencies are swapped without reaching inside.
- **Adapter:** Concrete implementation filling a role at a seam (name adapters by *role*, not internal vendor detail).

## 2. Design It Twice

Before locking a significant module or boundary:
1. Sketch **two genuinely distinct** interface shapes (different ownership, data flow, or caller ergonomics).
2. Compare them on caller simplicity, locality of change, failure handling, and testability at the seam.
3. Choose the deeper, smaller shape — reject speculative abstractions with only one caller and no real boundary need.

## 3. Domain Modeling & ADRs

- **`CONTEXT.md`** (project-level glossary): Admit only domain terms (exclude generic programming terms like `retry`, `handler`, or `cache`), include an explicit `Not:` synonym-ban line per term, and create lazily on the first settled term. For multi-context repos, add a root `CONTEXT-MAP.md` pointing to each context's folder and `CONTEXT.md`. Link from specs/plans instead of redefining terms everywhere.
- **ADRs (`docs/adr/NNNN-slug.md`):** Write one only when all three criteria hold: (1) reversal is expensive, (2) a future reader would be puzzled, and (3) a genuine trade-off was made. One crisp paragraph (situation, decision, reason) is a complete ADR; add `Alternatives` or `Consequences` only when they earn their bytes.

## 4. Deepening Audit

When asked to review or improve codebase architecture:
1. Map modules by responsibility, size, callers, and change coupling (read-only first).
2. Flag shallow wrappers, scattered validation/state, leaky abstractions, and untestable seams.
3. Prioritize **3–5 concrete deepening refactors**, each showing:
   - Current seam problem (with exact paths)
   - Proposed deeper interface (before / after)
   - Risk, migration slice, and seam test strategy.
4. For multi-option refactors, optionally emit a companion standalone HTML review + `D1..Dn` decision questionnaire using `plan`'s template before editing code.

## 5. Worked Example & Failure Modes

Shallow wrappers exposing internal dict state → one deep seam:

```python
# Before (shallow — every caller parses dicts and handles retries)
raw = load_raw_json(path)
data = validate_schema_dict(raw)
write_atomic_dict(path, migrate_v1_to_v2(data))

# After (deep — one seam hides migration, validation, and atomic write)
result = load_config(path)  # returns typed Config or raises ConfigError
```

- **Speculative abstraction (1 caller, no boundary need):** Reject and inline until a second caller or swap seam exists.
- **Leaky seam forcing internal mocks in tests:** Widen or reshape the public boundary so tests assert observable output rather than private helper calls.
- **Risky refactor without a migration slice:** Break into (1) backward-compatible adapter, (2) caller switch, and (3) old-path removal, keeping tests green at each slice.
