# Reticle

A clean-room, multi-harness agent skill bundle built around three principles: **measured over claimed**, **structural hooks over louder prose**, and **strict Turn-0 token budgets**.

> **Status:** `v0.1.0-alpha` local scaffold. Skills and hook contracts are currently being authored from empirical session audits before the first tagged release.

---

## Acknowledgments & Prior Art

Thank you first to the creators whose work shaped the workflows and observation patterns behind Reticle:

- **Jesse Vincent** — [obra/superpowers](https://github.com/obra/superpowers) (`MIT`): disciplined brainstorming, planning, execution, debugging, TDD, and verification loops.
- **Matt Pocock** — [mattpocock/skills](https://github.com/mattpocock/skills) (`MIT`): relentless grilling, deep-module design vocabulary, domain modeling, and seam-first testing.
- **Eoghan Henn & contributors** — [rebelytics/one-skill-to-rule-them-all](https://github.com/rebelytics/one-skill-to-rule-them-all) (`CC-BY-4.0`): session-driven continuous skill discovery, structured observation logs, and staged-update reviews.

Reticle is a **clean-room MIT** rewrite: no upstream prose or scripts are copied verbatim. It exists to eliminate Turn-0 gate collisions, duplicate skills, and excess prompt overhead when running multiple process skills across multiple coding harnesses.

---

## Architecture: Two Independent Plugins

| Plugin | Purpose | Path |
|---|---|---|
| **`reticle-workflow`** | Lean engineering workflow & architecture skills (discovery, grilling, planning with optional HTML decision questionnaires, execution, seam-first TDD, debugging, verification). | [`plugins/reticle-workflow/`](plugins/reticle-workflow/) |
| **`reticle-observer`** | Hook-driven continuous skill improvement: deterministic `SessionStart` context injection, `PreToolUse` safety guards, and a slim on-demand logging/review skill. | [`plugins/reticle-observer/`](plugins/reticle-observer/) |

Keeping the two layers separate lets non-coding sessions use `reticle-observer` without pulling in coding workflow ceremony, and lets users install either plugin alone.

## Multi-Harness Layout

Each plugin shares **one `skills/` source of truth** across three harnesses:

- **Claude Code:** `.claude-plugin/marketplace.json` + `plugins/<name>/.claude-plugin/plugin.json` + `hooks/hooks.json`
- **Antigravity (`agy`):** `plugins/<name>/plugin.json` + root `hooks.json`
- **Codex CLI:** `plugins/<name>/.codex-plugin/plugin.json` + `.codex/hooks.json`

Hook scripts share core logic in `plugins/reticle-observer/scripts/` with a thin `--agent claude|antigravity|codex` I/O adapter translating between Claude/Codex `snake_case` payloads and Antigravity `camelCase` protojson payloads.

## License

[MIT](LICENSE) © 2026 0V35105D
