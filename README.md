# Reticle

A clean-room, multi-harness agent skill bundle built around three principles: **measured over claimed**, **structural hooks over louder prose**, and **strict Turn-0 token budgets**.

> **Status:** `v0.1.0` local build (all 7 skills, multi-harness hooks, CLI, HTML plan template, and automated eval checks implemented locally).

---

## Acknowledgments & Prior Art

Thank you first to the creators whose work shaped the workflows and observation patterns behind Reticle:

- **Jesse Vincent** — [obra/superpowers](https://github.com/obra/superpowers) (`MIT`): disciplined brainstorming, planning, execution, debugging, TDD, and verification loops.
- **Matt Pocock** — [mattpocock/skills](https://github.com/mattpocock/skills) (`MIT`): relentless grilling, deep-module design vocabulary, domain modeling, and seam-first testing.
- **Eoghan Henn & contributors** — [rebelytics/one-skill-to-rule-them-all](https://github.com/rebelytics/one-skill-to-rule-them-all) (`CC-BY-4.0`): session-driven continuous skill discovery, structured observation logs, and staged-update reviews.

Reticle is a **clean-room MIT** rewrite: no upstream prose or scripts are copied verbatim. It exists to eliminate Turn-0 gate collisions, duplicate skills, and excess prompt overhead when running multiple process skills across multiple coding harnesses.

---

## Two Independent Plugins (7 Skills Total)

| Plugin | Skill | Purpose |
|---|---|---|
| **`reticle-workflow`** | `discover` | Brainstorm (open-first) ↔ Grill (single-batch numbered defaults, rigor knob, non-code sizing). |
| | `plan` | Lean harness-neutral `docs/specs/` & `docs/plans/` with dated baselines, shared-file maps, and optional standalone HTML plan + `D1..Dn` questionnaire. |
| | `execute` | Solo or subagent-per-task execution, pre-flight conflict/symlink/tool checks, built-in review (max 2 fix rounds), merge check, and concise closeout. |
| | `tdd` | Seam-first red-green-refactor, anti-tautology rules, and side-effect sandboxing before RED. |
| | `debug-verify` | Root-cause debugging + 10-point empirical verification checklist (user path, isolated instance, target identity, scoped captures, neutral judging). |
| | `architecture` | Deep modules, seams, design-it-twice, `CONTEXT.md` / ADRs, and deepening audits. |
| **`reticle-observer`** | `observe` | Slim on-demand skill for logging, reviewing, and staging updates — paired with deterministic hooks + `scripts/reticle_obs.py`. |

### `reticle-observer` Hooks & CLI

- **`scripts/reticle_obs.py`** (Python 3 stdlib): `scan --brief | --entry <id> | --skill <name>`, `new` (atomic ID claims + `.id-floor` + stale archival sweep), `set`, `archive`, `doctor`. Global `--workspace` and `--json` work in any position.
- **`scripts/reticle_hook.py`** (Python 3 stdlib): thin `--agent claude|antigravity|codex` adapter providing:
  - `SessionStart`: compact summary + copy-ready commands (`startup|resume`) and 1-line post-compaction bookmark (`compact`) — zero forced Turn-0 skill loads.
  - `PreToolUse`: command-position-only `pkill -f` / `killall` guard (ignores quoted strings, heredocs, and commit messages) plus an opt-in fullscreen-capture guard (`guards.fullscreenCapture: true` in `<workspace>/skill-observations/reticle-observer.json`, off by default).

## Multi-Harness Layout

Each plugin shares **one `skills/` source of truth** across three harnesses:

- **Claude Code:** `.claude-plugin/marketplace.json` + `plugins/<name>/.claude-plugin/plugin.json` + `hooks/hooks.json`
- **Antigravity (`agy`):** `plugins/<name>/plugin.json` + root `hooks.json`
- **Codex CLI:** `plugins/<name>/.codex-plugin/plugin.json` + `.codex/hooks.json`

## Local Validation

```bash
python3 -m unittest discover -s evals -v
claude plugin validate .
claude plugin validate plugins/reticle-workflow
claude plugin validate plugins/reticle-observer
```

## License

[MIT](LICENSE) © 2026 0V35105D
