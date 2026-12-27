# Reticle Observer

Keeps a local log of recurring agent friction so you can improve your skills from evidence. It has three parts:

- **`SessionStart` hook**: on startup or resume, tells the agent how many observations are open or parked and whether a review is due. After compaction, it gives only the open count.
- **`SubagentStart` hook (Codex only)**: gives each native Codex subagent the same startup summary. Codex runs `SubagentStart` instead of `SessionStart` for subagents.
- **`PreToolUse` hook**: blocks shell commands that run `pkill -f` or `killall`, which can kill the agent's own shell or unrelated processes. If the hook hits an internal error, it lets the command through.
- **`observe` skill**: logs observations, reviews open ones, and stages skill edits for your approval.

## Use

Ask the agent, for example:

- "Log this as an observation for the `plan` skill."
- "Review my open skill observations."

In Claude Code you can also run `/reticle-observer:observe`. The skill uses `scripts/reticle_obs.py`, which you can run yourself from the plugin folder:

```bash
python3 scripts/reticle_obs.py scan --brief
```

## Setup

1. Make sure `python3` is on your `PATH`. The scripts use only the standard library.
2. Install the plugin. In Claude Code 2.1.275 or later:

   ```text
   /plugin install reticle-observer --marketplace 0V35105D/reticle
   ```

   For older versions, Antigravity, or Codex CLI, follow the [installation steps](https://github.com/0V35105D/reticle#installation).
3. **Codex only:** run `/hooks`, then review and trust all three hooks. Codex skips them until you do, and asks again after an update that changes a hook or its script. After installing or updating, restart long-running Codex hosts (desktop app, IDE extension, `codex app-server`). A running host keeps the hook list it loaded at launch, so a new hook such as `SubagentStart` does nothing until you restart.

### Optional settings

Observations are stored in `skill-observations/` inside the workspace: `RETICLE_WORKSPACE` if set, otherwise `~/.claude` if it already contains that folder, otherwise `~/.reticle`.

To also block full-desktop screenshots taken with `spectacle`, `grim`, `import`, or `scrot`, or to change the review interval from 7 days, create `skill-observations/reticle-observer.json` in the workspace:

```json
{
  "guards": { "fullscreenCapture": true },
  "reviewIntervalDays": 7
}
```

Set `RETICLE_DISABLE_HOOKS=1` to suppress all hooks across every harness (including headless Antigravity runs, where CLI flags cannot disable plugin hooks); `RETICLE_DISABLE_HOOKS=1` takes precedence over guest variables. When `COUNCIL_GUEST=1` or `JURY_GUEST=1` is set and `RETICLE_DISABLE_HOOKS=1` is not set, `SessionStart` and `SubagentStart` stay silent while `PreToolUse` safety guards remain active.

## License

[MIT](https://github.com/0V35105D/reticle/blob/main/LICENSE)
