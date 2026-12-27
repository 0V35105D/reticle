---
name: plan
description: Use after requirements are clear to author implementation specs and execution plans (Markdown plus optional HTML decision questionnaires). Skip for 1-file edits or unrelated end-user docs.
license: MIT
metadata:
  author: 0V35105D
  tags: [workflow, planning, specs, html]
---

# Plan

Write crisp specs and execution plans that survive across harnesses and sessions. Keep agent-facing detail in Markdown and optionally pair high-decision plans with a self-contained HTML review companion.

## 1. Paths & Right-Sizing

Store committed docs in harness-neutral locations:
- Spec: `docs/specs/YYYY-MM-DD-<slug>-design.md` (~60–150 lines)
- Plan: `docs/plans/YYYY-MM-DD-<slug>.md` (~80–250 lines; split into independent sub-plans if >350 lines)

**Non-code / mechanical moves:** Skip TDD and interface blocks. Write a compact plan (~30–60 lines) with a **Move map table**, a dated **Baseline** check, and ordered tasks.

## 2. Spec Contract (`docs/specs/`)

1. **Header:** Date, `Status` (`draft | approved YYYY-MM-DD | superseded by ...`), linked plan, and legend: `[call]` marks an agent-decided default the owner can override.
2. **Why / Works when:** 3–5 lines stating intent and the observable outcome.
3. **Goals / Non-goals / Anti-goals:** `Anti-goals` name outcomes that fail even if the code technically works.
4. **Approaches considered:** Short table (`Approach | Trade-off | Outcome`) recording why rejected options lost.
5. **Design / Contract:** Behavior, data shapes, ownership boundaries, error/refusal contract, and any pre-planning probe results.
6. **Verification strategy:** What automated and manual checks prove success — no pasted implementations. Verify against the upstream producer's real output (not only hand-written samples), and when replacing existing code, compare old vs new behavior on identical inputs.
7. **Left to the builder:** Explicit implementation freedom boundary so the plan does not over-specify.

## 3. Plan Contract (`docs/plans/`)

1. **Header:** `Status`, `Goal` (1–2 lines), `Architecture` (3–5 lines), `Stack` (pinned versions with measurement date), `Spec` link.
2. **Baseline (dated, before any change):** Run every project-wide check command (test, typecheck, build, lint) *and* state invariant once against the current tree. Record exact commands, pass counts, runtime, and known pre-existing failures (marked out of scope). Only per-task RED tests for unwritten code are exempt.
3. **Global Constraints:** Hard invariants, offline/temp-dir/fake-`PATH` isolation rules, refusal format, and git/branch rule (omit commit steps if the directory is not a git repo). Plan approval binds to the approved scope and contract text (exempting mutable `Status:` metadata, or keeping status outside the plan in `STATUS.md`). Any substantive edit invalidates prior approval — sweep every superseded passage (including acceptance criteria) in the same round and get the revised plan re-approved rather than appending a contradicting addendum.
4. **Review Focus:** 3–5 concrete edge cases or failure modes, each pinned to a named test or gate.
5. **File Map & Shared Files:** Table with `Path | Action ([NEW|MODIFY|DELETE]) | Written by (hand / generated) | Task | Responsibility`. Explicitly list every file touched by 2+ tasks and flag any file that code writes at runtime while another task edits it by hand (require a test against the hand-edited shape).
6. **Tasks:** Ordered, reviewable increments containing:
   - `[NEW|MODIFY|DELETE]` file list (repo-relative paths inside committed docs).
   - `Interfaces` (`Consumes` / `Produces`).
   - Concise behavior and test assertions (signatures/schemas only — avoid pasting full source files).
   - Exact verify command(s).
   - **No per-step `- [ ]` micro-checkboxes.** Track live progress in the harness's native plan/todo tool and record completion in `Status:` / `STATUS.md`.
7. **User Review Required:** Optional GFM `> [!IMPORTANT]` callout listing only irreversible, external, credential, or visual sign-off gates.

## 4. Durable Doc Hygiene

- **One source of truth:** Route readers via a short `README.md` doc map → `STATUS.md` (mutable status only), `HANDOFF.md` (<80-line delta for next session), and `MODLOG.md` (append-only dated history). Link instead of copying status across files.
- **Dated evidence:** Record volatile versions, counts, and benchmarks as `<value>, measured YYYY-MM-DD by <command>`.
- **No ephemeral citations:** Never link temporary scratch directories in durable docs; copy approved artifacts or key evidence lines into a durable repo path in the same turn.

## 5. Optional Mode: HTML Plan + Decision Questionnaire

**Opt-in only** (default stays Markdown). Generate a companion `<plan>.html` beside `<plan>.md` when the user asks for an HTML/visual plan **or** when `>= 3` coupled decisions benefit from visual comparison:

1. Start from [`references/html-plan-template.html`](references/html-plan-template.html) — single self-contained file, zero external JS or font dependencies, adaptive `color-scheme: light dark`.
2. Keep `<plan>.md` authoritative for execution; `<plan>.html` focuses on fast human review:
   - Quick-nav anchor pills (when `>= 4` sections) + Hero header (`Status` badge, 2-line summary citing `<plan>.md`, baseline chips).
   - Explicit decision-ask / guardrails strip.
   - KPI strip + inline SVG architecture/route diagram + comparison/proof table (optional track/severity filters using `aria-pressed`).
   - Optional UI/diff preview tabs synced to decision radios where helpful.
   - `#decisions` 2-column grid (1-column `<= 820px`): `D1..Dn` cards with `<label>`-wrapped radios, recommended option pre-selected (`checked` + `Recommended` badge), 1-line trade-off per choice, `:has(input:checked)` highlight, `44px` mobile touch targets.
   - **Reply Generator footer:** readonly monospace `<textarea>`, custom-notes `<input>`, and `Copy reply` button (`navigator.clipboard.writeText` with `out.select(); document.execCommand("copy")` fallback) emitting:
     `Approved <plan>.md with decisions: D1=<val>, D2=<val>, ...`
3. **Inline renderer vs standalone file:** For compact summaries/diagrams (`<= ~1200px` tall) inside a host that supports inline HTML rendering, use host CSS theme variables with **no** outer background/card/border/side padding and **no** `vh`/`height: 100%` (preview desktop + mobile widths first). For full roadmaps and `D1..Dn` questionnaires, prefer a standalone `.html` file.
4. After writing `<plan>.md` and `<plan>.html`, link both files without restating the full HTML in chat, and wait for the pasted decision reply before implementing.

## 6. Compact Example & Failure Modes

Sample Baseline + Shared-Files rows inside a Markdown plan:

```markdown
**Baseline (measured 2026-06-01):** `python3 -m unittest -v` → 18/18 PASS (0.9s); 1 known pre-existing skip (out of scope).

| Path | Action | Written by | Task | Note |
| --- | --- | --- | --- | --- |
| src/config.py | MODIFY | hand | T1, T2 | Shared by both tasks — sequence T1 before T2 |
| config.json | MODIFY | runtime + hand | T2 | Runtime auto-migration rewrites hand-edited fixture shape; add round-trip test |
```

Sample HTML questionnaire approval reply: `Approved <plan>.md with decisions: D1=sqlite, D2=ttl.`

- **Pre-existing baseline failure:** Record the exact command and failure verbatim, mark out of scope, and never silently ignore it.
- **Blocking ambiguity found mid-plan:** Stop drafting and route back to `discover` instead of guessing an unapproved design choice.
- **Plan exceeds 350 lines:** Split into independent sub-plans with separate verification gates before handing off to `execute`.
