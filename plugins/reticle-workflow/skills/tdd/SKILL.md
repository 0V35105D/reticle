---
name: tdd
description: Use when implementing code changes or bugfixes with tests. Skip for throwaway spikes or pure prose edits. Enforces seam-first red-green-refactor, sandboxes side effects before RED, and rejects tautological tests.
license: MIT
metadata:
  author: 0V35105D
  tags: [workflow, testing, tdd, verification]
---

# Test-Driven Development

Write the failing test first, watch it fail for the right reason, write the smallest change to pass, then refactor cleanly while green.

**Prerequisites & runner:** Guidance-only skill (zero bundled scripts or configuration flags). Run each Red → Green → Refactor step with the project's existing test runner (for example `python3 -m unittest`, `pytest -q`, `npm test`, or `go test ./...`), targeting only the affected test file during the inner loop.

## 1. Agree on Seams First

A **seam** is the public boundary where behavior is observed without reaching inside a module (CLI flags, HTTP routes, exported functions, file formats).

- Confirm which critical seams are under test before writing a large suite.
- Let tests read like behavior specifications that survive internal refactors.

## 2. The Loop (Red → Green → Refactor)

1. **Red:** Write one focused failing test for the target behavior and **sandbox guarded side effects first** (below). Run it and confirm it fails because the behavior is missing or broken — not from a typo or import error.
2. **Green:** Write the minimal production code required to make the test pass. No speculative branches or extra options.
3. **Refactor:** Remove duplication and clarify names only while tests stay green. Re-run the affected suite after refactoring.

## 3. Sandbox Guarded Side Effects Before RED

A RED run executes the **old buggy code for real**. Whenever a test asserts that code *must not* perform a dangerous or external side effect (spawning a real CLI, writing outside a temp dir, deleting files, sending network requests):

- Stub or isolate the boundary **before** the first run (fake `PATH` bin dir, temp `HOME`/workspace, loopback/mock transport, subprocess stub).
- Copy this requirement explicitly into delegated subagent briefs.

## 4. Worked Examples & Trigger Variations

- **Feature with a guarded side effect** (*"Add `--dry-run` to `cleanup_stale_jobs` so it never invokes `systemctl`"*): sandbox `PATH` and a temp directory before the first RED run, then assert the boundary:

```python
def test_dry_run_leaves_jobs_and_skips_systemctl(tmp_path, monkeypatch):
    job_file = tmp_path / "stale.job"
    job_file.write_text("pending")
    log = tmp_path / "calls.log"
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    shim = fake_bin / "systemctl"
    shim.write_text(f"#!/bin/sh\necho \"$@\" >> \"{log}\"\n")
    shim.chmod(0o755)
    monkeypatch.setenv("PATH", f"{fake_bin}:{os.environ['PATH']}")

    cleanup_stale_jobs(state_dir=tmp_path, dry_run=True)

    assert job_file.read_text() == "pending"
    assert not log.exists()  # systemctl must never run
```

- **Bugfix regression at an API/parser seam** (*"Fix the bug where expired tokens return HTTP 500 instead of 401"*): write a failing test through the public request handler with a fixed past expiry timestamp (`assert resp.status == 401` and `resp.json["error"] == "token_expired"`), watch RED fail with `500`, fix the expiry branch minimally, then refactor while green.
- **Non-trigger / honest exception** (*"Tighten two headings in the onboarding guide"*): skip formal Red → Green and state the non-code exception in closeout.

## 5. Anti-Patterns to Reject

- **Implementation-coupled tests:** Mocking internal collaborators, calling private helpers, or asserting internal storage instead of the public interface.
- **Tautological tests:** Recomputing the expected result using the same formula/logic as production code, or asserting constants against themselves. Derive expected values independently. (Legitimate regression tests remain valid during review even if they do not map to a newly written spec sentence; reject only tests that blindly endorse whatever the implementation happens to do.)
- **Over-broad assertions:** Checking only exit code `0` or non-empty output when exact schema, state, or refusal behavior is the contract.

## 6. Honest Exceptions

Skip formal Red → Green only for throwaway spikes or pure non-code edits (docs, folder moves, formatting) — and state the exception plainly in the closeout line.
