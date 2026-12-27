# Reticle Workflow

Six skills that guide a coding agent from idea to verified change. The plugin contains only skills: no hooks, scripts, or background processes.

| Skill | Use it to |
|---|---|
| `discover` | Brainstorm openly, or settle design decisions through a batch of questions with recommended defaults. |
| `plan` | Write a spec and an execution plan in Markdown, with an optional HTML page for reviewing decisions. |
| `execute` | Carry out an approved plan with pre-flight checks, blind cross-model review and cold inspection, and at most two rounds of review fixes. |
| `tdd` | Write a failing test first, with side effects sandboxed, then make it pass and refactor. |
| `debug-verify` | Find a bug's root cause and check the fix through the path a user would take. |
| `architecture` | Design module boundaries, audit shallow wrappers, and record architecture decisions. |

## Use

Describe the task, or ask for a skill by name:

- "Grill me on this design before we plan it."
- "Use `plan` to write a spec and an HTML plan for this feature."
- "Use `debug-verify` to find out why this test is flaky."

In Claude Code you can also run a skill directly, for example `/reticle-workflow:discover`.

By default, `plan` saves specs in `docs/specs/` and plans in `docs/plans/` in your project.

## Setup

In Claude Code 2.1.275 or later:

```text
/plugin install reticle-workflow --marketplace 0V35105D/reticle
```

For older versions, Antigravity, or Codex CLI, follow the [installation steps](https://github.com/0V35105D/reticle#installation). The plugin needs no configuration.

## License

[MIT](https://github.com/0V35105D/reticle/blob/main/LICENSE)
