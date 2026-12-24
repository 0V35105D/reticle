# Reticle Evals & Verification

Automated test suites (Python 3 stdlib only):

- [`test_reticle_observer.py`](test_reticle_observer.py) — Observation CLI compatibility (all 19 frontmatter fields, BOM/CRLF, position-independent flags, atomic `.id-claims`/`.id-floor`, archival sweep, `set`, `doctor`), command-position-only shell guard precision (`pkill -f`/`killall`, opt-in fullscreen capture), and 3-harness hook JSON/exit contracts (`claude`, `antigravity`, `codex`) including fail-open handling.
- [`test_reticle_bundle.py`](test_reticle_bundle.py) — Expected 7-skill roster, frontmatter/line limits (`<= 140` lines, `description <= 240` chars), combined Turn-0 token budget gate (`<= 2,000` estimated tokens), manifest consistency across all 3 harnesses, privacy/boilerplate hygiene scan, and HTML plan template contract checks.

## Run

```bash
python3 -m unittest discover -s evals -v
claude plugin validate .
claude plugin validate plugins/reticle-workflow
claude plugin validate plugins/reticle-observer
```
