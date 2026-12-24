# Reticle Evals & Verification

Planned automated checks before tagging `v0.1.0`:

1. **Turn-0 Token Budget (`claude plugin details`):** Combined always-on catalog cost for `reticle-workflow` + `reticle-observer` must stay `<= 2,500` tokens (target: `1,500–2,200`, compared to `~12K+` stacked before Reticle).
2. **Skill Routing & Behavior Evals (`claude plugin eval`):** Prompt + grader suites confirming clean handoffs (e.g., divergent brainstorm vs. convergent grill, lightweight non-code planning, shared-file conflict checks, seam-first TDD).
3. **Hook Contract Tests:** Deterministic stdin/stdout unit tests verifying each hook script across `--agent claude`, `--agent antigravity`, and `--agent codex` (fail-open exit `0`, schema-valid JSON, idempotency).
