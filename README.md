# Reticle

A clean-room, multi-harness agent skill bundle built around three principles: **measured over claimed**, **structural hooks over louder prose**, and **strict Turn-0 token budgets**.

> **Status:** `v0.1.0` — ready for public release (`7/7` skills Grade **A** on static quality, `16/16` stdlib tests passing, zero external runtime dependencies).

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

![Reticle interactive HTML plan and decision questionnaire](docs/assets/html-plan-preview.png)

### Which Plugin Should I Install?

- **Install `reticle-workflow`** if you want disciplined discovery, planning (plus offline HTML decision plans), execution, TDD, debugging, and architecture skills with **zero hooks** and minimal Turn-0 cost.
- **Install `reticle-observer`** if you want deterministic `SessionStart` observation-log awareness, command-position `pkill -f` / `killall` protection, and an on-demand continuous-improvement CLI (`scripts/reticle_obs.py`).
- Both plugins are independent and work standalone or together (`~363` estimated Turn-0 tokens combined across all 7 skills).

### Migrating from `task-observer`

`reticle-observer` reads and writes the same **19-field observation-log schema** (`BOM`/`CRLF` tolerant, atomic `.id-claims/` + `.id-floor`, stale archival sweep). When `RETICLE_WORKSPACE` is unset, `scripts/reticle_obs.py` automatically detects an existing `skill-observations/` directory under your Claude config directory (otherwise falling back to `~/.reticle`). No migration script is required.

### `reticle-observer` Hooks & CLI

- **`scripts/reticle_obs.py`** (Python 3 stdlib): `scan --brief | --entry <id> | --skill <name>`, `new`, `set`, `archive`, `doctor`. Global `--workspace` and `--json` work in any position.
- **`scripts/reticle_hook.py`** (Python 3 stdlib, invoked with `python3 -B` and `sys.dont_write_bytecode = True`): thin `--agent claude|antigravity|codex` adapter providing:
  - `SessionStart`: compact summary + copy-ready commands (`startup|resume`) and 1-line post-compaction bookmark (`compact`) — zero forced Turn-0 skill loads.
  - `PreToolUse`: command-position-only `pkill -f` / `killall` guard (ignores quoted strings, heredocs, and commit messages) plus an opt-in fullscreen-capture guard (`guards.fullscreenCapture: true` in `<workspace>/skill-observations/reticle-observer.json`, off by default).

---

## Installation

### Claude Code

```text
/plugin marketplace add 0V35105D/reticle
/plugin install reticle-workflow@reticle
/plugin install reticle-observer@reticle
```

### Antigravity (`agy`)

Clone this repository and install either or both plugins (or place them under `.agents/plugins/` or `~/.gemini/config/plugins/`):

```bash
agy plugin install ./plugins/reticle-workflow
agy plugin install ./plugins/reticle-observer
```

### Codex CLI

```bash
codex plugin marketplace add 0V35105D/reticle --ref main
codex plugin add reticle-workflow@reticle
codex plugin add reticle-observer@reticle
```

---

## Multi-Harness Layout

Each plugin shares **one `skills/` source of truth** across three harnesses:

- **Claude Code:** `.claude-plugin/marketplace.json` + `plugins/<name>/.claude-plugin/plugin.json` + `hooks/hooks.json`
- **Antigravity (`agy`):** `plugins/<name>/plugin.json` + root `hooks.json`
- **Codex CLI:** `plugins/<name>/.codex-plugin/plugin.json` + `.codex/hooks.json`

---

## Verification & Evaluation Scores (measured 2026-12-24)

> [!NOTE]
> **SkillEvaluator Tier 3 live agent evaluation has not been completed yet** (deferred after an initial smoke test hit `nvidia/nemotron-3.5-lightning-30b-a3b` judge timeouts under Docker and Arch Linux `bwrap` CA-mount limits in local mode). Static checks, manifest validators, and `quality-check` below reflect the current tree after quick wins; live LLM checks (`rubric-eval`, Tier 2, and `claude plugin eval`) were captured at commit `2144c0e` prior to adding icons, `metadata.author`/`tags`, CI, and docs.

### Suite Summary

| Check | Result | Notes |
|---|---|---|
| Stdlib unit & contract tests (`evals/`) | **16/16 PASS** | Roster, line/token budgets (`~363` est. Turn-0 tokens), manifest consistency, privacy firewall, HTML template, CLI, and 3-harness hook contracts. |
| `claude plugin validate` | **3/3 PASS (0 warnings)** | Marketplace + both plugins pass with zero `ICON_MISSING` warnings. |
| `agy plugin validate` | **PASS** | `reticle-workflow --strict` exits `0` (`0` warnings); `reticle-observer` exits `0` (1 expected note that Claude's `hooks/hooks.json` is ignored in favor of root `hooks.json`). |
| `skillevaluator pii-scan` | **PASS** | `7/7` workflow checks, `2/2` observer checks. |
| `skillevaluator harness-check` | **7/7 harnesses load** | `claude-code`, `codex`, `copilot-cli`, `hermes`, `openclaw`, `opencode`, `pi` across all 7 skills. |
| `skillevaluator lint-scripts` | **PASS** | `6/6` workflow checks, `1/1` observer check. |
| `skillevaluator validate --tiers 1` | **0 failed** (`workflow`) · **1 failed** (`observer`) | `reticle-workflow`: `44/50` passed, `0` failed, `6` incomplete prose example filenames. `reticle-observer`: `14/16` passed; remaining item is unmodeled hook waiver on `hooks/hooks.json`. Tier 1 LLM security (`2144c0e`): `0` findings on `reticle-workflow`. |
| `skillevaluator` **Tier 2** (`dedup-scan` + `similarity-check`, `2144c0e`) | **PASS (0 failures)** | `0` intra-skill redundancies (`discover` 1 cluster `0.811` → `RELATED_BUT_DISTINCT`); `0` description pairs `>= 0.75`; `3` non-blocking full-body advisories (`0.750–0.763`: `execute↔plan`, `debug-verify↔execute`, `execute↔tdd`). |
| `claude plugin eval` A/B (`--runs 1`, `haiku`, `2144c0e`) | **5/6 PASS** | `4/6` beat baseline by **Δ `+1.00`** (`discover-grill`, `plan-baseline`, `plan-html`, `observe-second-violation`); `tdd-sandbox` tied `1.00 / 1.00`; `discover-brainstorm` switched modes without a menu but tripped strict single-question haiku judge phrasing. |
| `skillevaluator` **Tier 3** | **Not done yet** | Deferred for a future pass using a faster model and `--timeout-multiplier 2`. |

### Per-Skill Scores

| Plugin | Skill | Tier 1 Static Quality (post-quick-wins) | Tier 1 LLM Rubric (`2144c0e`, pass ≥ 70 & all ≥ 7) |
|---|---|---:|---:|
| `reticle-workflow` | `debug-verify` | **95.0 / 100 (A)** | **79.5 / 100 (PASS)** |
| `reticle-workflow` | `discover` | **95.0 / 100 (A)** | **83.2 / 100 (PASS)** |
| `reticle-workflow` | `execute` | **93.8 / 100 (A)** | **77.7 / 100 (PASS)** |
| `reticle-workflow` | `architecture` | **93.0 / 100 (A)** | 75.5 / 100 *(1 criterion = 6)* |
| `reticle-workflow` | `plan` | **92.5 / 100 (A)** | 75.9 / 100 *(1 criterion = 5)* |
| `reticle-workflow` | `tdd` | **91.2 / 100 (A)** | 78.6 / 100 *(1 criterion = 6)* |
| `reticle-observer` | `observe` | **92.5 / 100 (A)** | **81.8 / 100 (PASS)** |
| **Average** | **All 7 skills** | **93.3 / 100 (A)** *(workflow `93.4`)* | **78.9 / 100** *(`4/7` full PASS)* |

---

## Local Validation

```bash
python3 -m unittest discover -s evals -v
claude plugin validate .
claude plugin validate plugins/reticle-workflow
claude plugin validate plugins/reticle-observer
agy plugin validate plugins/reticle-workflow --strict
agy plugin validate plugins/reticle-observer
```

See [evals/README.md](evals/README.md) for behavioral ablation commands, [CHANGELOG.md](CHANGELOG.md) for release notes, and [CONTRIBUTING.md](CONTRIBUTING.md) for contribution rules.

## License

[MIT](LICENSE) © 2026 0V35105D
