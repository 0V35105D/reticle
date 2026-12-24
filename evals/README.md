# Reticle Evals & Verification

Automated test suites (Python 3 stdlib only):

- [`test_reticle_observer.py`](test_reticle_observer.py) — Observation CLI compatibility (all 19 frontmatter fields, BOM/CRLF, position-independent flags, atomic `.id-claims`/`.id-floor`, archival sweep, `set`, `doctor`), command-position-only shell guard precision (`pkill -f`/`killall`, opt-in fullscreen capture), and 3-harness hook JSON/exit contracts (`claude`, `antigravity`, `codex`) including fail-open handling.
- [`test_reticle_bundle.py`](test_reticle_bundle.py) — Expected 7-skill roster, frontmatter/line limits (`<= 140` lines, `description <= 240` chars), combined Turn-0 token budget gate (`<= 2,000` estimated tokens), manifest consistency across all 3 harnesses, privacy/boilerplate hygiene scan, and HTML plan template contract checks.

## Behavioral Ablation (`claude plugin eval`)

Six self-contained LLM-graded A/B cases (`with-without`) live beside each plugin:

- `plugins/reticle-workflow/evals/` (5 cases): `discover-brainstorm-no-menu`, `discover-grill-batch-defaults`, `plan-baseline-and-shared-files`, `plan-html-questionnaire`, `tdd-sandbox-before-red`.
- `plugins/reticle-observer/evals/` (1 case): `observe-second-violation`.

Run outputs write to `plugins/*/evals/results/` (gitignored).

## Run

```bash
python3 -m unittest discover -s evals -v
claude plugin validate .
claude plugin validate plugins/reticle-workflow
claude plugin validate plugins/reticle-observer

# Behavioral ablation (1 run per arm, local HTML report only)
claude plugin eval plugins/reticle-workflow --runs 1 --ablation with-without --no-publish --trust-plugin --concurrency 2 --judge-model haiku
claude plugin eval plugins/reticle-observer --runs 1 --ablation with-without --no-publish --trust-plugin --concurrency 2 --judge-model haiku
```
