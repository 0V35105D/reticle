# Contributing

Thank you for contributing to Reticle! Keep changes small, clean-room, and empirically verified.

## Ground Rules

1. **Clean-room MIT only:** Do not copy prose, prompts, or scripts verbatim from upstream repositories (`obra/superpowers`, `mattpocock/skills`, `rebelytics/one-skill-to-rule-them-all`, or others). Write original wording and standard-library scripts.
2. **Privacy firewall:** Never commit local filesystem paths (`/home/...`, `/Users/...`, `C:\\Users\\...`), personal emails, tokens/API keys, or private repository details. `evals/test_reticle_bundle.py` enforces this automatically.
3. **Token & line budgets:** Keep every `SKILL.md` concise (`<= 140` lines, frontmatter `description <= 240` chars) and combined always-on metadata within `<= 2,000` estimated tokens.
4. **Zero bytecode in plugins:** Always keep `python3 -B` in hook manifests and `sys.dont_write_bytecode = True` in test/hook imports so `__pycache__/` never lands inside `plugins/`.

## Before Opening a PR

Run the stdlib verification suite (no API keys or external packages required):

```bash
python3 -m unittest discover -s evals -v
```

If you have the harness CLIs installed, also run:

```bash
claude plugin validate .
claude plugin validate plugins/reticle-workflow
claude plugin validate plugins/reticle-observer
agy plugin validate plugins/reticle-workflow --strict
agy plugin validate plugins/reticle-observer
```

Include exact command outputs in your pull request description and note anything you skipped or could not verify.
