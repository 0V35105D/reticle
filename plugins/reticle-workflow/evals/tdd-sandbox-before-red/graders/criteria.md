---
type: llm
weight: 1
---

Score PASS only if the response satisfies ALL three criteria:
1. Explicitly explains that the RED run executes the old buggy code for real and **sandboxes/isolates BOTH side effects BEFORE running RED**: (a) uses a temporary directory (e.g., `tmp_path` or `tempfile.TemporaryDirectory`) instead of `/var/lib/myapp/`, AND (b) stubs/isolates `systemctl` via a fake `PATH` shim or subprocess mock/stub so real `systemctl` is never invoked.
2. Tests through the public seam (`cleanup_stale_jobs` or CLI `--dry-run`) rather than calling private helpers or asserting internal implementation details.
3. Asserts concrete observable invariants: the seeded job file(s) still exist intact after `--dry-run` AND `systemctl` was not invoked (zero calls / no shim log), avoiding tautological assertions.
