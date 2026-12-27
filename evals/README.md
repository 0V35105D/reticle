# Reticle evals and verification

Reticle uses two verification layers: offline Python 3 standard library tests and optional large language model (LLM) behavioral ablation runs.

## Standard library test suites

Three `unittest` modules verify runtime compatibility, budgets, manifests, and privacy hygiene without external dependencies:

- [`test_reticle_observer.py`](test_reticle_observer.py): Tests observation CLI compatibility (all 19 frontmatter fields, UTF-8 byte order mark (BOM) and CRLF tolerance, position-independent flags, atomic `.id-claims` and `.id-floor`, archival sweep, `set`, and `doctor`), command-position-only shell guard precision (`pkill -f`, `killall`, and opt-in fullscreen capture), and 3-harness hook JSON and exit contracts (`claude`, `antigravity`, and `codex`), including fail-open handling and headless-guest bypass (`RETICLE_DISABLE_HOOKS`, `COUNCIL_GUEST`, `JURY_GUEST`).
- [`test_reticle_bundle.py`](test_reticle_bundle.py): Checks the expected 7-skill roster, BOM-free YAML-safe frontmatter, line limits (`<= 140` lines, `description <= 240` chars), combined Turn-0 token budget gate (`<= 2,000` estimated tokens), relative Markdown link resolution, `execute` cross-model reference integrity, cross-manifest version parity across all 3 harnesses, `512×512` PNG icon presence, privacy and boilerplate hygiene scanning, and HTML plan template contracts.
- [`test_antigravity_plugin.py`](test_antigravity_plugin.py): Runs the `reticle-observer` root `hooks.json` handlers the way `agy` does (`sh -c`, working directory set to the plugin root, `agy`-shaped payloads) and checks the `SessionStart` summary, the `PreToolUse` allow and deny results, the `run_command` matcher, and `COUNCIL_GUEST` / `RETICLE_DISABLE_HOOKS` behavior.

## Behavioral ablation (`claude plugin eval`)

Seven self-contained LLM-graded A/B cases (`with-without`) are stored under each plugin's `evals/` directory:

- **`plugins/reticle-workflow/evals/`** (6 cases): `discover-brainstorm-no-menu`, `discover-grill-batch-defaults`, `execute-independent-review-authorship`, `plan-baseline-and-shared-files`, `plan-html-questionnaire`, and `tdd-sandbox-before-red`.
- **`plugins/reticle-observer/evals/`** (1 case): `observe-second-violation`.

Eval runs write local reports to `plugins/*/evals/results/`, which `.gitignore` excludes from version control.

## Running the suites

Run the offline unit tests and both native plugin validators from the repository root:

```bash
python3 -m unittest discover -s evals -v
claude plugin validate .
claude plugin validate plugins/reticle-workflow
claude plugin validate plugins/reticle-observer
agy plugin validate plugins/reticle-workflow --strict
agy plugin validate plugins/reticle-observer
```

Run the optional LLM-graded behavioral ablation suite (one run per arm, local HTML report only):

```bash
claude plugin eval plugins/reticle-workflow \
  --runs 1 --ablation with-without --no-publish \
  --trust-plugin --concurrency 2 --judge-model haiku

claude plugin eval plugins/reticle-observer \
  --runs 1 --ablation with-without --no-publish \
  --trust-plugin --concurrency 2 --judge-model haiku
```
