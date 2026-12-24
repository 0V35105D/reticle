# Changelog

This file documents notable changes to Reticle.

## [Unreleased]

### Fixed

- `reticle-observer` now adds a Codex-only `SubagentStart` hook (`hooks/codex-subagent-hooks.json`, listed in `.codex-plugin/plugin.json`) so native Codex subagents get the startup summary. Codex runs `SubagentStart` instead of `SessionStart` for them. Review and trust the new hook with `/hooks`, then restart any running Codex app or app server, which does not load newly added hooks until it restarts. Whether `PreToolUse` guards run inside native subagents is not yet verified.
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
