---
name: debug-verify
description: Use when investigating bugs, flaky tests, or verifying fixes before closeout. Skip for greenfield design or pure prose edits. Enforces root-cause probes, isolated test instances, and empirical checks.
license: MIT
metadata:
  author: 0V35105D
  tags: [workflow, debugging, verification, testing]
---

# Debug & Verify

Find the root cause before patching, and prove behavior through reality rather than assumptions or internal status flags.

## 1. Root-Cause Debugging

1. **Reproduce first:** Capture the exact command, inputs, error output, and failing state.
2. **Measure before attributing:** Check baseline health and recent diffs before blaming a change.
3. **One hypothesis at a time:** State a falsifiable cause, inspect evidence or run the smallest probe, then decide. Never stack speculative symptom patches.
4. **Stop rule for side defects:** If an unrelated defect takes a 2nd failed hypothesis, pause, log a crisp problem report (or `reticle-observer` observation), and report back instead of flailing.

## 2. Ten-Point Empirical Verification Checklist

Apply every item relevant to the surface you are verifying:

1. **Verify through the user's real path.** An internal readiness flag or in-process screenshot proves only that code ran — check rendered output, compositor/browser view, or end-to-end client behavior. Feed real upstream producer output (not only hand-written samples), compare old vs new implementations on identical inputs when replacing code, and inspect both tracked diffs (`--no-renames`) and untracked files before calling a change clean.
2. **Check idle/edge states & log noise.** Always-on hooks, overlays, or pollers must guard missing state (startup, empty input, teardown). Count unexpected exceptions in logs — high noise hides real bugs.
3. **Read back state after mutations.** Treat unknown-command, not-found, or parse errors as failures. Read back the resulting flag, file, field, or API response rather than assuming the command worked.
4. **Prove build identity on reused processes.** When reusing a running server or app across rebuilds, trigger a verified reload or check reported build ID/version/hash against disk. Prefer fresh launches when bisecting.
5. **Confirm target identity before trusting any scan.** Before accepting a clean localhost/port result, verify page title, known marker string, or listener working directory — never trust conventional port numbers blindly.
6. **Use isolated throwaway instances for mutating tests.** Spin up a separate port and temp DB/state dir instead of touching live user data. Stop servers by verified PID (`ss -ltnp | grep :<port>` → `ps -o args -p <pid>` → `kill <pid>`), never `pkill -f`.
7. **Scope captures strictly to the target.** Screenshot only the target window or specific monitor — never fall back to full-desktop capture modes. If scoped capture fails, stop and report.
8. **Check launch preconditions & measure stalls.** Before unattended or live-env runs, verify git remotes/auth, resource/GPU/port/DB locks, running updaters, non-interactive `sudo`/credential readiness, and session lock/login state; surface any blocker before launching. If a launcher looks stalled, sample CPU and I/O deltas twice before killing (never kill an updater mid-flight), and re-check build ID after auto-launch.
9. **Be honest about auth-gated targets.** Never mint, steal, or inject real credentials to bypass sign-in. Ask for a demo instance or user-supplied session state; otherwise run static checks only and mark end-to-end paths unverified.
10. **Ask judging/evaluation tools neutrally.** Do not feed your expected plan/checklist into a visual, audio, or LLM evaluator. Request an open, structured description (including defects/repetitions) first, then compare externally.

## 3. Worked Example (Probe, Isolate, Verify)

```bash
# Reproduce against an isolated temp state dir + throwaway port (never live data)
APP_STATE_DIR="$(mktemp -d)" PORT=18765 python3 -m app.server > /tmp/app-probe.log 2>&1 &
curl -sf http://127.0.0.1:18765/health | grep -q '"build":"abc123"'
grep -c "Traceback" /tmp/app-probe.log   # verify unexpected exception count

# Stop cleanly by verified PID (never pkill -f)
ss -ltnp | grep :18765
ps -o args -p <pid>
kill <pid>
```

Example closeout:

```markdown
- Verified: `curl -sf http://127.0.0.1:18765/health` returned `build=abc123`; `0` tracebacks in log.
- Tests: `python3 -m unittest -v` → 12/12 PASS (0.8s).
- Artifact: `docs/reports/probe-2026-06-01.log` (durable copy).
- Skipped/unverified: auth-gated admin route (no demo session supplied).
```

## 4. Closeout Format

Report: exact verification command(s) run, pass/fail counts, durable artifact paths, and **one explicit line** naming anything skipped or not verified.
