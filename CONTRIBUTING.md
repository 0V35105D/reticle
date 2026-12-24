# Contributing

Keep your contributions small, clean-room, and empirically verified.

## Ground rules

Every pull request must follow four repository rules:

1. **Clean-room MIT only**: Do not copy prose, prompts, or scripts verbatim from upstream repositories (`obra/superpowers`, `mattpocock/skills`, `rebelytics/one-skill-to-rule-them-all`, or others). Write original wording and standard library scripts.
2. **Privacy firewall**: Never commit local filesystem paths (Linux, macOS, or Windows home-directory paths), personal emails, tokens, API keys, or private repository details. `evals/test_reticle_bundle.py` enforces this check automatically.
3. **Token and line budgets**: Keep every `SKILL.md` concise (`<= 140` lines, frontmatter `description <= 240` chars) and keep combined always-on metadata within `<= 2,000` estimated tokens.
4. **Zero bytecode in plugins**: Keep `python3 -B` in hook manifests and `sys.dont_write_bytecode = True` in test and hook imports so `__pycache__/` never appears inside `plugins/`.

## Before opening a pull request

Run the offline Python standard library suite (no API keys or external packages required):

```bash
python3 -m unittest discover -s evals -v
```

If you have the Claude Code or Antigravity command-line interfaces (CLIs) installed, validate the marketplace and both plugins:

```bash
claude plugin validate .
claude plugin validate plugins/reticle-workflow
claude plugin validate plugins/reticle-observer
agy plugin validate plugins/reticle-workflow --strict
agy plugin validate plugins/reticle-observer
```

Include exact command outputs in your pull request description, and note any check you skipped or could not verify.
