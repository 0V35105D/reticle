# Reticle

Reticle is a clean-room, MIT-licensed agent skill bundle for Claude Code, Antigravity, and Codex CLI. It follows three design principles: measured results over claims, structural hooks over louder prose, and strict Turn-0 token budgets.

> **Reticle v0.2.1** adds a 1-line live-environment and opening subagent-wave preflight check to `execute` and broadens launch preconditions in `debug-verify`, building on `v0.2.0`'s cross-model review protocol ([`execute/references/cross-model-review.md`](plugins/reticle-workflow/skills/execute/references/cross-model-review.md)) and headless-guest hook controls (`COUNCIL_GUEST`/`JURY_GUEST` and `RETICLE_DISABLE_HOOKS=1`). All 25 offline automated tests pass. Both plugins use only the Python standard library.

## Acknowledgments and prior art

Thank you to the creators whose work shaped the workflows and observation patterns behind Reticle:

- **Jesse Vincent**: [obra/superpowers](https://github.com/obra/superpowers) (`MIT`) for disciplined brainstorming, planning, execution, debugging, test-driven development (TDD), and verification loops.
- **Matt Pocock**: [mattpocock/skills](https://github.com/mattpocock/skills) (`MIT`) for relentless grilling, deep-module design vocabulary, domain modeling, and seam-first testing.
- **Eoghan Henn and contributors**: [rebelytics/one-skill-to-rule-them-all](https://github.com/rebelytics/one-skill-to-rule-them-all) (`CC-BY-4.0`) for session-driven continuous skill discovery, structured observation logs, and staged-update reviews.
- **Chase AI**: [chaseai-yt/council](https://github.com/chaseai-yt/council) (`MIT`) for cross-model blind review, builder/inspector separation, empirical multi-harness sandboxing findings across Claude Code, Codex, and Antigravity, and headless guest conventions.

Reticle is a clean-room MIT rewrite that copies no upstream prose or scripts. It eliminates Turn-0 gate collisions, duplicate skills, and excess prompt overhead when you run process skills across multiple coding harnesses.

## Plugins and skills

Reticle ships two independent plugins containing seven skills total, with `~363` estimated Turn-0 tokens combined.

| Plugin | Skill | Purpose |
|---|---|---|
| `reticle-workflow` | `discover` | Brainstorm (open-first) and grill (single-batch numbered defaults, rigor knob, non-code sizing). |
| `reticle-workflow` | `plan` | Lean harness-neutral `docs/specs/` and `docs/plans/` with dated baselines, shared-file maps, and optional standalone HTML plan plus `D1`–`Dn` questionnaire. |
| `reticle-workflow` | `execute` | Solo or subagent-per-task execution, pre-flight conflict, symlink, and tool checks, built-in review (max 2 fix rounds), merge check, and concise closeout. |
| `reticle-workflow` | `tdd` | Seam-first red-green-refactor, anti-tautology rules, and side-effect sandboxing before RED. |
| `reticle-workflow` | `debug-verify` | Root-cause debugging and 10-point empirical verification checklist (user path, isolated instance, target identity, scoped captures, neutral judging). |
| `reticle-workflow` | `architecture` | Deep modules, seams, design-it-twice, `CONTEXT.md`, Architecture Decision Records (ADRs), and deepening audits. |
| `reticle-observer` | `observe` | Slim on-demand skill for logging, reviewing, and staging updates, paired with deterministic hooks and `scripts/reticle_obs.py`. |

The `plan` skill includes a self-contained HTML decision plan template, shown below.

![Reticle interactive HTML plan and decision questionnaire](docs/assets/html-plan-preview.png)

### Choosing a plugin

Both plugins operate standalone or together across all seven skills (`~363` estimated Turn-0 tokens combined):

- **`reticle-workflow`**: Install this plugin for discovery, planning (including offline HTML decision plans), execution, TDD, debugging, and architecture skills with zero hooks and minimal Turn-0 cost.
- **`reticle-observer`**: Install this plugin for deterministic `SessionStart` observation-log awareness, command-position `pkill -f` and `killall` protection, and the on-demand continuous-improvement command-line interface (CLI) in `scripts/reticle_obs.py`.

### Migrating from `task-observer`

`reticle-observer` reads and writes the same 19-field observation-log schema, with UTF-8 byte order mark (BOM) and CRLF tolerance, atomic `.id-claims/` and `.id-floor`, and stale archival sweeps. When `RETICLE_WORKSPACE` is unset, `scripts/reticle_obs.py` detects an existing `skill-observations/` directory under your Claude config directory and otherwise falls back to `~/.reticle`. You do not need a migration script.

### `reticle-observer` hooks and CLI

`reticle-observer` pairs one on-demand skill with two Python 3 standard library scripts:

- **`scripts/reticle_obs.py`**: Supports `scan --brief | --entry id | --skill name`, `new`, `set`, `archive`, and `doctor`. Global `--workspace` and `--json` flags work in any position.
- **`scripts/reticle_hook.py`**: Thin `--agent claude|antigravity|codex` adapter invoked with `python3 -B` and `sys.dont_write_bytecode = True`:
  - `SessionStart`: Outputs a compact summary and copy-ready commands (`startup|resume`), plus a 1-line post-compaction bookmark (`compact`), with zero forced Turn-0 skill loads.
  - `PreToolUse`: Runs a command-position-only `pkill -f` and `killall` guard (ignoring quoted strings, heredocs, and commit messages) plus an opt-in fullscreen-capture guard controlled by `guards.fullscreenCapture: true` in `skill-observations/reticle-observer.json` inside your observer workspace (off by default).
  - Headless-guest interop: Set `RETICLE_DISABLE_HOOKS=1` to suppress all observer hooks across every harness (including headless Antigravity, where CLI flags cannot disable plugin hooks); `RETICLE_DISABLE_HOOKS=1` takes precedence over guest variables. When `COUNCIL_GUEST=1` or `JURY_GUEST=1` is set and `RETICLE_DISABLE_HOOKS=1` is not set, `SessionStart` and `SubagentStart` stay silent while `PreToolUse` safety guards remain active.

## Installation

Install either or both plugins using the native workflow for your harness.

### Claude Code

Add the Reticle marketplace and install the plugins inside Claude Code:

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

#### Antigravity hosts with their own profile (T3 Code)

`agy plugin list` only reports `~/.gemini/config/plugins/`. A host that starts `agy acp --gemini-dir <profile>` loads plugins from `<profile>/config/plugins/` instead, so Reticle's skills, `SessionStart` hook, and `PreToolUse` guard are all missing there even while `agy plugin list` shows both plugins enabled. T3 Code does this: it keeps one profile per Antigravity provider instance under `~/.t3/userdata/providers/antigravity/`, links your skills, rules, `AGENTS.md`, `GEMINI.md`, and `mcp_config.json` into it, and leaves `config/plugins/` empty. `agy plugin` commands act on `~/.gemini` (`agy plugin list` ignores `GEMINI_HOME`), so installing with them never reaches a host profile.

Check the profile your host uses (an empty or missing Reticle entry means that host cannot see the plugin):

```bash
ls ~/.t3/userdata/providers/antigravity/*/config/plugins
```

Until the host loads plugins from its profile, symlink the plugin folders into that directory, then start a new thread so a fresh `agy acp` process picks them up. A plugin with no entry in the profile's `config/config.json` is enabled by default.

```bash
profile=$(echo ~/.t3/userdata/providers/antigravity/*/)   # one match per provider instance
ln -s "$PWD/plugins/reticle-workflow" "$profile/config/plugins/reticle-workflow"
ln -s "$PWD/plugins/reticle-observer" "$profile/config/plugins/reticle-observer"
```

Verified with `agy` 1.6.4 over ACP against a scratch profile laid out like T3 Code's: with `config/plugins/` empty no Reticle skill is offered, and with the symlinks in place the six workflow skills plus `observe` are offered and both hooks run (`SessionStart` on the first prompt, `PreToolUse` before `run_command`). The hooks exit `0` and fail open, so a host that cannot see the plugin shows no error, only missing behavior.

### Codex CLI

Add the marketplace from GitHub and install the plugins with the Codex CLI:

```bash
codex plugin marketplace add 0V35105D/reticle --ref main
codex plugin add reticle-workflow@reticle
codex plugin add reticle-observer@reticle
```

If you installed `reticle-observer`, start Codex and run `/hooks` to review and trust its `SessionStart`, `SubagentStart`, and `PreToolUse` hooks. Codex skips untrusted plugin hooks, so the startup summary and command guard stay inactive until you do. Restart any long-running Codex host (desktop app, IDE extension, or a standalone `codex app-server`) after installing or updating the plugin: a running host keeps the hook list it loaded at launch and will not run a newly added hook, such as `SubagentStart`.

## Multi-harness layout

Each plugin shares one `skills/` source of truth across three harness manifest layouts:

- **Claude Code**: `.claude-plugin/marketplace.json`, `plugins/plugin_name/.claude-plugin/plugin.json`, and `hooks/hooks.json`
- **Antigravity (`agy`)**: `plugins/plugin_name/plugin.json` and root `hooks.json`
- **Codex CLI**: `plugins/plugin_name/.codex-plugin/plugin.json` and `hooks/hooks.json` (shared with Claude Code). For `reticle-observer`, the manifest's `hooks` list also loads `hooks/codex-subagent-hooks.json`, which adds the Codex-only `SubagentStart` hook.

## Verification and evaluation scores

Unit tests, native plugin validators, `claude plugin eval`, and `skillevaluator 1.5.0` Tiers 1–3 below were measured on `2026-12-27` against `v0.2.0` (`e17fbb6`, with `tdd` static quality, `rubric-eval`, and Tier 2 refreshed after adding trigger variations and runner guidance). Live multi-harness hook smoke checks in the note below were last verified on `v0.1.1` (`2026-12-24`).

> [!NOTE]
Live checks passed on Claude, Gemini in T3 Code, and a native Codex subagent on a fresh Codex 0.180.0 server (`v0.1.1`). Each received the observer summary, loaded `debug-verify`, allowed `printf`, and blocked `killall --help` before execution. The guard checks the command name even for help requests.

> Tier 1 LLM checks (`validate --tiers 1 --llm` and `rubric-eval`) ran via NVIDIA Build (`nvidia/nemotron-3.5-lightning-30b-a3b`). Because NVIDIA Build's default embedding model (`nvidia/nemotron-3.5-embed-1b`) returned HTTP 400 degraded on `2026-12-27`, Tier 2 (`dedup-scan`, `similarity-check`) and provisional Tier 3 live agent runs (`docker` + `opencode 1.19.5`) ran via `openai-compatible` on NanoGPT (`text-embedding-3-small` + `openai/gpt-5.4-mini`). Tier 3 was staged on `tmpfs` to work around an upstream `skillevaluator 1.5.0` Btrfs staging verification issue and used 1 unreviewed autopilot starter case × 1 attempt per skill; authored multi-case Tier 3 datasets remain future work.

### Suite summary

This table summarizes every verification suite run against `reticle-workflow` and `reticle-observer`.

| Check | Result | Notes |
|---|---|---|
| Standard library unit and contract tests (`evals/`) | **25/25 PASS** | Roster, line and token budgets (`~363` estimated Turn-0 tokens), YAML-safe frontmatter, relative Markdown link resolution, live-env/subagent-wave preflight contracts, manifest consistency, privacy firewall, HTML template, CLI, and 3-harness hook contracts (including headless-guest bypass). |
| `claude plugin validate` | **3/3 PASS (0 warnings)** | Marketplace and both plugins pass with zero `ICON_MISSING` warnings. |
| `agy plugin validate` | **PASS** | `reticle-workflow --strict` exits `0` (`0` warnings); `reticle-observer` exits `0` (1 expected note that Claude's `hooks/hooks.json` is ignored in favor of root `hooks.json`). |
| `skillevaluator pii-scan` | **PASS** | Scans for personally identifiable information (PII): `7/7` workflow checks, `2/2` observer checks. |
| `skillevaluator harness-check` | **PASS (advisory, exit 0)** | `claude-code`, `codex`, and `copilot-cli` load cleanly; `openclaw` degraded; `hermes`, `opencode`, and `pi` do not load this plugin manifest format (reported by `skillevaluator 1.5.0`). |
| `skillevaluator lint-scripts` | **PASS** | `6/6` workflow checks, `1/1` observer check. |
| `skillevaluator validate --tiers 1` | **0 failed** (`workflow`), **1 failed** (`observer`) | `reticle-workflow`: `45/51` passed (`110` sub-checks), `0` failed, `6` incomplete (`SkillSpector` unresolved prose example filenames), plugin score `98.8/100 (A)`, plugin-level LLM security scan (`nv_build`): `0` critical/high findings. `reticle-observer`: `15/17` passed, `1` failed (expected unmodeled hook waiver on `hooks/hooks.json`), `1` incomplete. |
| `skillevaluator` Tier 2 (`dedup-scan` and `similarity-check`) | **PASS (6/6, 0 failures)** | `dedup-scan`: `7/7` workflow (`0` intra-skill redundancies; `discover` 1 cluster `0.811` → `RELATED_BUT_DISTINCT`, conf `0.88`), `2/2` observer (`0` clusters). `similarity-check` (`text-embedding-3-small`): `0` description pairs `>= 0.75` across workflow (6) and all 7 skills; `3` non-blocking full-body advisories (`execute↔plan` `0.789`, `execute↔tdd` `0.772`, `debug-verify↔execute` `0.759`, zero overlap with `observe`). |
| `claude plugin eval` A/B (`--runs 1`, `haiku`) | **7/7 PASS** | `reticle-workflow`: `6/6` PASS (mean Δ `+0.83`; `5/6` beat baseline by `+1.00`, including new `execute-independent-review-authorship`, while `tdd-sandbox-before-red` tied `1.00 / 1.00`); `reticle-observer`: `1/1` PASS (`observe-second-violation`, Δ `+1.00`). |
| `skillevaluator` Tier 3 (`docker` + `opencode 1.19.5`, provisional 1-case autopilot starter) | **7/7 executed (0 errors)** | Mean quality `0.67` with skill vs `0.59` without skill (`Δ +0.09`); `6/7` triggered (`discoverability 0.75–1.00`; `execute` did not activate on its generic starter prompt); `7/7` scored `1.00` security with skill (vs `0.86` baseline); `plan` passed `100%` vs `0%` (`0.96` vs `0.62`, `Δ +0.34`, `HELPS`). |

### Per-skill scores

The table below compares Tier 1 static quality, Tier 1 LLM rubric (`nv_build`), and provisional Tier 3 live agent scores (`docker` + `opencode 1.19.5` on NanoGPT, 1-case starter) measured on `v0.2.0` (`e17fbb6`, `2026-12-27`).

| Plugin | Skill | Tier 1 static quality (`v0.2.0`) | Tier 1 LLM rubric (`v0.2.0`, pass >= 70 and all >= 7) | Tier 3 quality (`with / w/o`) |
|---|---|---:|---:|---:|
| `reticle-workflow` | `debug-verify` | **95.0 / 100 (A)** | **85.0 / 100 (PASS)** | 0.51 / 0.64 |
| `reticle-workflow` | `discover` | **95.0 / 100 (A)** | **80.5 / 100 (PASS)** | 0.77 / 0.96 |
| `reticle-workflow` | `execute` | **93.8 / 100 (A)** | **80.0 / 100 (PASS)** | 0.53 / 0.24 *(not triggered)* |
| `reticle-workflow` | `architecture` | **93.0 / 100 (A)** | **76.4 / 100 (PASS)** | 0.66 / 0.57 |
| `reticle-workflow` | `plan` | **92.5 / 100 (A)** | **77.7 / 100 (PASS)** | **0.96 / 0.62 (HELPS)** |
| `reticle-workflow` | `tdd` | **91.2 / 100 (A)** | **81.4 / 100 (PASS)** | 0.64 / 0.44 |
| `reticle-observer` | `observe` | **92.5 / 100 (A)** | **77.3 / 100 (PASS)** | 0.64 / 0.64 |
| Average | All 7 skills | **93.3 / 100 (A)** *(workflow `93.4`)* | **79.8 / 100** *(`7/7` full PASS)* | **0.67 / 0.59** *(Δ `+0.09`)* |

## Local validation

Run the standard library tests and both native plugin validators from the repository root:

```bash
python3 -m unittest discover -s evals -v
claude plugin validate .
claude plugin validate plugins/reticle-workflow
claude plugin validate plugins/reticle-observer
agy plugin validate plugins/reticle-workflow --strict
agy plugin validate plugins/reticle-observer
```

Read [evals/README.md](evals/README.md) for behavioral ablation commands, [CHANGELOG.md](CHANGELOG.md) for release notes, and [CONTRIBUTING.md](CONTRIBUTING.md) for contribution rules.

## License

Reticle uses the [MIT License](LICENSE) © 2026 0V35105D.
