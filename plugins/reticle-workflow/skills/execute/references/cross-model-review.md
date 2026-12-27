# Cross-Model Review & Isolation Reference

On-demand companion for `execute` §3 (*Built-In Review Gate*). Use these mechanics whenever you delegate a review, cold inspection, or build to another model family or headless CLI session.

## 1. Tool-Enforced Boundaries (Never Prose-Only)

Do not rely on prompt instructions like "do not edit files" to keep a reviewer read-only or confine a builder to one directory. Enforce boundaries with each CLI's own switches, permission files, and sandboxes so an unexpected tool call is blocked by the harness itself.

Keep automated approvals strict: avoid trailing wildcards such as `Bash(python3 .../script.py*)`, which approve arbitrary arguments, mutating subcommands, and adjacent filenames. Prefer narrow subcommand allowlists (e.g., `... scan *`) instead.

## 2. Per-Harness Isolation Realities

| Harness | Read-only review | Write confinement & hooks |
|---|---|---|
| **Claude Code (`claude -p`)** | Pass `--setting-sources ""`, `--strict-mcp-config`, `--tools Read,Glob,Grep`, `--disallowedTools "mcp__*"` (`--strict-mcp-config` still allows built-in MCP servers), and a per-run settings file with `disableAllHooks: true` (or `--safe-mode`). Without those flags, user settings and hooks still execute, and enterprise/managed hooks can still survive `disableAllHooks`. | Scope `Edit(path)` / `Write(path)` rules to the target folder and omit shell tools unless explicitly authorized. Allow-rules alone are not a hard OS sandbox — pair with an isolated worktree or OS sandbox when strict write confinement is required. |
| **Codex (`codex exec`)** | `-s read-only` only sandboxes shell commands — connectors, MCP servers, plugins, hooks, and saved always-allow rules still load. Add `--ignore-user-config --ignore-rules --disable apps --disable plugins --disable hooks`, inspect the effective enabled MCP servers (since `--ignore-user-config` ignores only the user config file, not project-level `.codex/config.toml` or other config layers), and disable any server exposing unauthorized actions (or refuse to run if uncontrolled project MCP config is present). On `exec resume`, `-s` is not accepted; force read-only again with `-c sandbox_mode="read-only"`. | For builds, keep `--ignore-rules`, disable unused apps/plugins/hooks, and disable enabled MCP servers individually unless the user explicitly opted in. |
| **Antigravity (`agy`)** | Workspace file writes are allowed by default and terminal sandboxing can be stepped around by unsandboxed commands. In read-only reviews, explicitly deny `write_file(*)`, `command(*)`, and `mcp(*)` via a per-run `--settings` file (or run against an isolated read-only boundary). Supply explicit full file paths and inline diffs/command outputs in the brief so the reviewer never needs shell listing or git. | Inside a trusted workspace or git repo, `write_file` allow-rules do not confine writes to a single subfolder. Confine builds by running from a folder outside every trusted project with explicit `write_file` deny rules on read folders. `agy` reads raw text from stdin only when no `-p` prompt is supplied (when `-p` is passed, stdin is ignored; `--input-format stream-json` reads NDJSON on stdin). For large or sensitive prompts, pass a brief file path rather than inline CLI arguments. CLI flags cannot disable plugin hooks; set `RETICLE_DISABLE_HOOKS=1` (or `COUNCIL_GUEST=1` to drop startup context only) when `reticle-observer` is installed. |

## 3. Structured Review Contract & Snapshot Binding

Require every formal review or cold inspection to return structured evidence:

```json
{
  "verdict": "APPROVED | REVISE | BLOCKED",
  "summary": "Short overall assessment.",
  "findings": [
    {
      "id": "F1",
      "severity": "high | medium | low",
      "path": "relative/path.py:42",
      "evidence": "Concrete observed defect or counterexample.",
      "fix": "Minimal actionable change."
    }
  ],
  "coverage": ["Files or requirements actually inspected"],
  "limitations": ["Missing evidence, skipped paths, or environment gaps"]
}
```

Validation and integrity rules:

- **`APPROVED`** forbids any unresolved `high` or `medium` finding. Zero findings is valid — never enforce a minimum finding count, which rewards fabricated objections.
- **`REVISE`** requires at least one concrete finding with `id`, `severity` (`high`, `medium`, or `low`), `path`, `evidence`, and `fix`.
- **`BLOCKED`** requires explicit `limitations` explaining what could not be verified.
- Never infer approval from exit code `0`, a session-start message, or non-empty stdout alone.
- **Exact binding:** Plan approvals bind to the approved scope and contract text (exempting mutable `Status:` metadata, or keeping status outside the plan in `STATUS.md`). Any substantive edit invalidates prior approval and requires renewed plan approval. Code inspections bind to the full working-tree snapshot against the baseline commit — tracked diffs with `--no-renames`, staged changes, deletions, binary assets, and untracked files. Place tracked closeout/doc edits before the final inspection so no later tracked edit invalidates it.
- **Model provenance:** Report the requested model and the model actually observed in CLI output separately. Never fall back silently to another provider or model on error, auth failure, or quota exhaustion — surface the failure and let the user choose.
- **Same-family disclosure:** If only one model family is available, a fresh session is a second look rather than an independent cross-family check. Disclose shared blind spots explicitly.

## 4. Delegated Staging Copy-In Safety

When a builder writes into a staging directory or separate worktree:

1. Record the baseline commit and working-tree status before delegating. Do not stash or discard unrelated edits.
2. Inspect every changed file before integrating: tracked diffs with `--no-renames` (so renames still expose deleted old paths), staged changes, deletions, and untracked files (`git status` / `git ls-files --others --exclude-standard`). Never rely on the builder's summary or `git diff` alone.
3. Copy reviewed files by **explicit filename only** — never copy a staging folder wholesale.
4. Before copying each file, resolve `realpath` for both source and destination to confirm the source stays inside the staging folder and the destination stays inside the repo (blocking symlink or junction escapes).
5. Confirm destination files have not changed since the recorded baseline before overwriting.
