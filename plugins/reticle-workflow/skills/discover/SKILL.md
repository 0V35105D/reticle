---
name: discover
description: Use before building, when asked to brainstorm, or when grilling design decisions. Separates open-first brainstorming from single-batch grilling with recommended defaults and non-code sizing.
license: MIT
metadata:
  author: 0V35105D
  tags: [workflow, brainstorming, discovery, design]
---

# Discover

Find out what the user actually wants — and why — before writing specs, plans, or code. Keep ideation and decision-making in separate modes so neither pollutes the other.

## 1. Pick the Right Mode

- **Brainstorm (divergent):** Generating ideas, exploring options, naming, or shaping something new.
- **Grill (convergent):** Stress-testing a plan, locking trade-offs, and resolving concrete design decisions.

**Mode-switch rule:** If a session starts in Grill and the user asks to brainstorm (or vice versa), **switch modes explicitly**. Never carry Grill's numbered-menu format into Brainstorm.

## 2. Brainstorm Mode (Open First)

1. Start with **one open question** that surfaces the user's own examples, taste, or governing constraint — do not propose candidate names, directions, or a numbered shortlist yet.
2. Only after the user gives at least one anchor or says *"give me options"*, offer **3–5 crisp directions** with honest trade-offs — not a 10-item menu.
3. Once ideas converge, announce the switch to **Grill** (or `plan`) to lock the remaining choices.

## 3. Grill Mode (Batch Defaults)

Ask the **whole current frontier round at once** as numbered questions (`Q1..Qn`), each carrying a minimal, tightly scoped **`Recommended:`** default so the user can reply concisely (*"go with recommendations except Q3"*):

```markdown
1. **Short question title?** — One-line trade-off.
   *Recommended:* minimal default choice.
```

- **Keep recommendations tight.** Users often bulk-approve defaults; never pad a recommendation with speculative scope or extra abstractions.
- **Two-tier decisions:** Separate **costly-to-reverse decisions** (state recommendation plus the *cost of guessing wrong*) from cheap reversible defaults (batch cleanly or leave to the builder).
- **Rigor knob** (state or honor user override):
  - `minimal` — 1 short round (2–4 blockers only), then build or commit.
  - `standard` *(default)* — 1–2 rounds covering scope, interfaces, failure modes, and verification.
  - `thorough` — full decision tree until zero material ambiguity remains.
- **Exit gate:** Close each round with a clear choice (*"Anything else to grill, or ready to move to `plan` / execute?"*). Stop interrogating as soon as remaining choices are reversible builder defaults.

## 4. Host-Safe Fact-Finding

Look up repository, config, and environment facts *before* asking the user anything answerable from disk.

- **Batch assumptions ledger:** After reading the codebase and docs, present discovered assumptions once as a numbered batch with source paths or links (*"Confirm or correct in one pass; unmarked items are treated as confirmed"*) instead of dripping assumptions out one by one.
- **Subagent fallback:** Use a read-only subagent to gather facts **only** when the current host allows spawning subagents unasked. Otherwise, inspect the facts inline before asking the round — and disclose in one line if the round waited on lookups.

## 5. Size the Work & Hand Off

| Shape | Next step |
|---|---|
| Clear 1-file edit or tiny question | Do it directly and report what changed. |
| **Non-code deliverable** (docs vault, folder reorg, config scaffold, prose) where the written structure *is* the deliverable | Do **not** force code-TDD specs. State explicitly whether the approved chat summary + compact move/layout map suffices, or write a lightweight `plan` (`Move map` + baseline). |
| Multi-file feature, bug with unknown design, or architecture change | Hand off to **`plan`** (`docs/specs/` + `docs/plans/`). |

Wait for explicit user sign-off on the open decisions before editing production files.

## 6. Quick Examples & Edge Cases

- **Brainstorm trigger** (*"Pause grilling — help me name a config linter"*):
  > Switching to Brainstorm mode. Before I propose directions, what feeling or existing tool should this linter remind you of — and are there any styles or words you want to rule out?
- **Grill trigger** (*"Grill me on a SQLite backup verifier before planning"*):
  > 1. **Verify only or also create backups?** — Creating backups adds ground truth but doubles surface area. *Recommended:* verify only.
  > 2. **Exit behavior on corruption?** — Returning non-zero simplifies CI checks. *Recommended:* exit `0` clean, `1` corrupt, `2` unreadable.
  > Anything else to grill, or ready to move to `plan`?

- **Mid-round mode switch:** Announce the switch immediately and drop the previous mode's formatting (no leftover numbered menus in Brainstorm).
- **Fact-finding blocked or unavailable:** Disclose the gap in one line and state explicit assumptions before asking the round.
- **Multiple user overrides contradict each other:** Flag the coupled conflict in one short follow-up round instead of planning an inconsistent design.
