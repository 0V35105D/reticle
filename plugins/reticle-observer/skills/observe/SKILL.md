---
name: observe
description: Log recurring agent friction, review open skill observations, or stage updates. Load on demand only — SessionStart handles startup awareness.
license: MIT
metadata:
  author: 0V35105D
  tags: [observer, skills, hooks, telemetry]
---

# Observe

On-demand skill for continuous, evidence-backed skill improvement. The `SessionStart` hook already injects open counts, review-due status, and copy-ready commands — **do not load this skill at Turn 0**.

## 1. What Counts (and What Does Not)

Log an observation when a session reveals:
- **Reusable friction or failure** (wrong tool assumption, silent drift, repeated retry, unguarded side effect).
- **A user correction that generalizes** beyond the current task.
- **A broken documented rule** — especially a **2nd violation** of the same rule.

**Do NOT log:** one-off task details, preferences already enforced in a skill, unrelated upstream bugs, or any secret/token/credential (describe only its shape, never its value).

**Second-violation rule:** Once a documented rule breaks a second time without an intervening fix, stop proposing clearer wording. Propose a **structural barrier** instead (a hook, CLI flag, lint check, or safe default).

## 2. CLI Commands (`reticle_obs.py`)

`--workspace <path>` and `--json` work **in any position** (before or after the subcommand). Default workspace resolves `RETICLE_WORKSPACE` → `~/.claude` (if `skill-observations/` exists) → `~/.reticle`.

```bash
# Compact summary (counts, review-due, up to 5 open items)
python3 "<scripts>/reticle_obs.py" scan --brief

# Check existing entries for a skill before logging (avoid duplicates)
python3 "<scripts>/reticle_obs.py" scan --skill <name>

# Read one full observation body before judging, editing, or resolving
python3 "<scripts>/reticle_obs.py" scan --entry <id>

# Create a new observation (atomic ID claim + .id-floor + stale archival sweep)
python3 "<scripts>/reticle_obs.py" new \
  --title "Short one-line finding" \
  --skill <skill-name> \
  --area "Section or rule" \
  --context "Anonymized task shape" \
  --issue "Specific evidence and what failed" \
  --improvement "Concrete change (barrier if 2nd violation)" \
  --principle "General takeaway"

# Update status / append evidence (preserves body and untouched fields)
python3 "<scripts>/reticle_obs.py" set <id> --status actioned --resolved YYYY-MM-DD --resolution "What changed"
python3 "<scripts>/reticle_obs.py" set <id> --status parked --parked-until "Concrete unpark condition"
python3 "<scripts>/reticle_obs.py" set <id> --add-evidence "YYYY-MM-DD used — short context"

# Sweep resolved entries older than today into archive/ and audit log integrity
python3 "<scripts>/reticle_obs.py" archive
python3 "<scripts>/reticle_obs.py" doctor
```

## 3. Logging Rules

1. **Deduplicate first:** Run `scan --skill <name>` before `new`. If the finding restates an open entry, append evidence with `set <id> --add-evidence ...` instead of minting a duplicate.
2. **Keep `open-source` principles clean:** Strip private repo names, local paths, personal emails, and hardware specifics from `--principle` (and `--context` when possible).
3. **Verify claims:** Record commands actually run in `--commands-verified` (`"run: ..."` or `"none"`). Never cite `/tmp` files as durable evidence.
4. **No manual prose checkpoints:** Do not waste turns maintaining manual prose checkpoint logs; `reticle_obs.py` and the `SessionStart` hook track counts and review triggers deterministically.

## 4. Reviewing & Staging Updates

1. **Read full bodies** (`scan --entry <id>`) — do not triage, resolve, or dismiss from titles alone.
2. **Stage, never edit live skills silently:** Write proposed skill edits as staged copies under `<workspace>/skill-updates/<YYYY-MM-DD>/` with a short summary for user approval. Check `realpath` before branching any git checkout that live installs symlink into (use a `git worktree` if linked).
3. **Update status in the same turn** you apply, decline, park, or supersede an observation.
4. **Surface briefly:** Group open observations by target skill with one line each, default to log-and-defer, and keep recommendations minimal.

```bash
# 1. Check whether the live install symlinks into a git checkout
realpath "<installed-skill-path>"
# If linked, branch in a separate worktree instead of switching in place:
git worktree add ../skill-fix -b fix/<slug>

# 2. Write a staged copy for user approval (never overwrite live skills silently)
mkdir -p "<workspace>/skill-updates/YYYY-MM-DD"
cp "<repo-skill>/SKILL.md" "<workspace>/skill-updates/YYYY-MM-DD/<skill>-SKILL.md"

# 3. After user approves and applies the change, close the observation in the same turn:
python3 "<scripts>/reticle_obs.py" set <id> --status actioned --resolved YYYY-MM-DD --resolution "Applied staged update"
```

## 5. Opt-In Shell Guard Config

Command-position `pkill -f` / `killall` protection is enabled by default whenever observer hooks are active. To enable the optional full-desktop capture guard, create `<workspace>/skill-observations/reticle-observer.json`:

```json
{
  "guards": { "fullscreenCapture": true },
  "reviewIntervalDays": 7
}
```

Verify config loading with `python3 -B "<scripts>/reticle_hook.py" --agent claude --event pre-tool-use` (sample JSON on stdin) or `python3 "<scripts>/reticle_obs.py" doctor`. If the config file is absent or malformed, the optional guard stays off (fail-open).

- **Headless guests & disabling hooks:** Set `RETICLE_DISABLE_HOOKS=1` to suppress all observer hooks across every harness (including headless Antigravity, where CLI flags cannot disable plugin hooks); `RETICLE_DISABLE_HOOKS=1` takes precedence over guest variables. When `COUNCIL_GUEST=1` or `JURY_GUEST=1` is set and `RETICLE_DISABLE_HOOKS=1` is not set, `SessionStart` and `SubagentStart` stay silent while `PreToolUse` safety guards remain active.
- **Shell allowlist hygiene:** Avoid trailing wildcards like `Bash(python3 .../reticle_obs.py*)`, which also approve mutating subcommands (`new`, `set`, `archive`) and arbitrary arguments. Allowlist only narrow read-only subcommands (e.g., `... scan *`).
