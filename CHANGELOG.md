# Changelog

This file documents notable changes to Reticle.

## [Unreleased]

## [0.2.1] - 2027-01-01

### Added

- Static bundle contract test (`test_live_env_and_wave_preflight_guidance`) in `evals/test_reticle_bundle.py` covering live-environment and opening subagent-wave preflight rules (#11, #12).

### Changed

- Added a 1-line live-environment and opening subagent-wave preflight check in `execute` (§1 item 6 and §2 dispatch reminder) and broadened launch precondition checks in `debug-verify` (§2 item 8) covering git remotes/auth, clean base commits, busy locks/resources/updaters, non-interactive `sudo`/secret readiness, session lock/login state, and provider/quota headroom (#11, #12).

## [0.2.0] - 2026-12-27

### Added

- Cross-model review and multi-harness isolation guide at `plugins/reticle-workflow/skills/execute/references/cross-model-review.md` (tool-enforced boundaries, Claude/Codex/Antigravity sandboxing caveats, structured review schema, snapshot binding, and staging copy-in `realpath` safety), loaded on demand with zero Turn-0 token overhead.
- Headless-guest hook bypass in `reticle-observer`: `RETICLE_DISABLE_HOOKS=1` suppresses all hooks across every harness, while `COUNCIL_GUEST=1` / `JURY_GUEST=1` suppress `SessionStart` and `SubagentStart` context injection and keep `PreToolUse` safety guards active.
- Static bundle tests for UTF-8 BOM rejection, YAML-safe frontmatter scalars, relative Markdown link resolution, and `execute` cross-model reference coverage, plus behavioral ablation case `execute-independent-review-authorship`.
- Acknowledged Chase AI (`chaseai-yt/council`, `MIT`) in `README.md`.

### Changed

- Upgraded `execute` with blind Round-1 review, builder/inspector separation and user-approved coordinator takeover re-inspection, structured verdict arbitration, superseded-passage plan sweeps with re-approval, anonymous `"A"`/`"B"` technical tie-breaks, staging copy-in verification, and trailing command-wildcard warnings.
- Refined `discover` (batch assumptions ledger, two-tier costly vs reversible decisions), `plan` (substantive-edit approval invalidation with mutable `Status:` exempted, superseded-passage sweeps with re-approval, real-output and old-vs-new proof checks), `tdd` (legitimate regression vs tautological tests), `debug-verify` (real upstream output, A/B replacement comparisons, `--no-renames` plus untracked diff checks), `architecture` (strict domain-only `CONTEXT.md` with `Not:` bans and 3-part ADR gate), and `observe` (headless-guest controls and trailing-wildcard allowlist hygiene).

## [0.1.1] - 2026-12-24

### Added

- Documented how to link Reticle into isolated Antigravity profiles in T3 Code and added a regression test for the Antigravity hook configuration (#6, #8).

### Fixed

- Native Codex subagents now receive the observer summary through `SubagentStart` (#5, #7). Review and trust all three hooks with `/hooks`, then restart running Codex hosts to load the new hook.
- Removed the unused `reticle-observer` `.codex/hooks.json`. Codex loads `hooks/hooks.json`, and the README now says so and tells Codex users to review and trust the hooks with `/hooks`.

## [0.1.0] - 2026-12-24

Initial public release of the clean-room MIT, multi-harness Reticle plugin bundle.

### Added

- **`reticle-workflow` plugin** (6 skills):
  - `discover`: open-first brainstorming and single-batch grilling with recommended defaults, rigor knob, and non-code sizing.
  - `plan`: harness-neutral `docs/specs/` and `docs/plans/` contracts with dated baselines, shared-file maps, and optional self-contained HTML decision questionnaires (`references/html-plan-template.html`).
  - `execute`: solo or subagent execution, pre-flight conflict, symlink, and tool checks, 2-round review cap, and concise closeouts.
  - `tdd`: seam-first red-green-refactor with side-effect sandboxing before RED.
  - `debug-verify`: root-cause debugging and 10-point empirical verification checklist.
  - `architecture`: deep modules, seams, design-it-twice, `CONTEXT.md`, Architecture Decision Records (ADRs), and deepening audits.
- **`reticle-observer` plugin** (`observe` skill plus Python standard library CLI and hooks):
  - `scripts/reticle_obs.py`: 19-field observation-log compatible CLI (`scan`, `new`, `set`, `archive`, `doctor`) with UTF-8 byte order mark (BOM) and CRLF handling, atomic ID claims, `.id-floor`, and stale archival sweep.
  - `scripts/reticle_hook.py`: fail-open adapter for Claude Code, Antigravity, and Codex (`SessionStart` compact awareness, command-position-only `pkill -f` and `killall` guard, and opt-in fullscreen capture guard), invoked with `python3 -B` and `sys.dont_write_bytecode = True`.
- **Multi-harness manifests and icons**: `.claude-plugin/`, `.codex-plugin/`, and root Antigravity `plugin.json` and `hooks.json` with `512×512` PNG icons for both plugins.
- **Verification and continuous integration (CI)**: Python standard library test suite (`evals/`), 6-case `claude plugin eval` behavioral ablation suite, keyless GitHub Actions workflow (`.github/workflows/ci.yml`), and HTML plan preview asset (`docs/assets/html-plan-preview.png`).
