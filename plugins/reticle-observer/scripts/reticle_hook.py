#!/usr/bin/env python3
"""reticle_hook.py — Multi-harness hook adapter for reticle-observer.

Supports:
  --agent claude | antigravity | codex
  --event session-start | subagent-start | pre-tool-use

Fail-open by design: internal errors exit 0 with empty output so a hook issue
never blocks a session. Zero external dependencies (Python 3 stdlib only).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import reticle_obs  # noqa: E402

HEREDOC_OPEN_RE = re.compile(r"<<-?\s*(?:'([^']+)'|\"([^\"]+)\"|\\?([A-Za-z_][A-Za-z0-9_-]*))")
ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
SHORT_FLAGS_RE = re.compile(r"^-[A-Za-z0-9]+$")
SHELL_WRAPPERS = frozenset({"sh", "bash", "zsh", "dash", "fish"})
TRUTHY_VALUES = frozenset({"1", "true", "yes", "on"})
GUEST_ENV_VARS = ("COUNCIL_GUEST", "JURY_GUEST")

# Options that consume the next token as their argument (avoids mistaking values for flags).
PKILL_ARG_OPTS = frozenset(
    {"-u", "-U", "-g", "-G", "-P", "-s", "-t", "-F", "--signal", "--ns", "--nslist", "--euid", "--uid", "--gid", "--pgroup", "--parent", "--session", "--terminal", "--pidfile"}
)
SUDO_ARG_OPTS = frozenset({"-u", "-g", "-C", "-D", "-h", "-p", "-r", "-t", "-T", "-U"})
ENV_ARG_OPTS = frozenset({"-u", "-C", "-S"})
SPECTACLE_ARG_OPTS = frozenset({"-o", "--output", "-d", "--delay", "--include-pointer"})
GRIM_ARG_OPTS = frozenset({"-s", "-t", "-l", "-c", "-T"})
SCROT_ARG_OPTS = frozenset({"-d", "--delay", "-e", "--exec", "-q", "--quality", "-l", "--line", "-D", "--display", "-C", "--class", "-F", "--file", "-n", "--note"})

PKILL_REASON = (
    "reticle-observer blocked pattern-based process kill (`pkill -f` / `killall`), "
    "which can self-terminate the agent shell or hit sibling processes. "
    "Use: ss -ltnp | grep :<port> -> ps -o args -p <pid> -> kill <pid>"
)
CAPTURE_REASON = (
    "reticle-observer blocked full-desktop capture (opt-in privacy guard enabled). "
    "Scope capture to a single window, region, or monitor instead "
    "(e.g., spectacle -a/-r, grim -o <output> / -g <geom>, import -window <id>, scrot -u/-s)."
)


def _strip_heredocs(cmd: str) -> str:
    """Remove heredoc bodies while preserving the command line before `<<EOF`."""
    lines = cmd.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    pending_delims: list[str] = []
    for line in lines:
        if pending_delims:
            target = pending_delims[0]
            if line.strip() == target:
                pending_delims.pop(0)
            continue
        out.append(line)
        # Only detect heredocs outside quotes on this line.
        in_sq = False
        in_dq = False
        escaped = False
        i = 0
        while i < len(line):
            ch = line[i]
            if escaped:
                escaped = False
                i += 1
                continue
            if in_dq:
                if ch == "\\":
                    escaped = True
                elif ch == '"':
                    in_dq = False
                i += 1
                continue
            if in_sq:
                if ch == "'":
                    in_sq = False
                i += 1
                continue
            if ch == "\\":
                escaped = True
                i += 1
                continue
            if ch == "'":
                in_sq = True
                i += 1
                continue
            if ch == '"':
                in_dq = True
                i += 1
                continue
            if ch == "<" and i + 1 < len(line) and line[i + 1] == "<":
                # Ignore here-strings (`<<<`).
                if i + 2 < len(line) and line[i + 2] == "<":
                    i += 3
                    continue
                m = HEREDOC_OPEN_RE.match(line, i)
                if m:
                    delim = m.group(1) or m.group(2) or m.group(3)
                    if delim:
                        pending_delims.append(delim)
                    i = m.end()
                    continue
            i += 1
    return "\n".join(out)


def _find_matching_paren(text: str, open_idx: int) -> int:
    depth = 0
    in_sq = False
    in_dq = False
    escaped = False
    i = open_idx
    while i < len(text):
        ch = text[i]
        if escaped:
            escaped = False
            i += 1
            continue
        if in_sq:
            if ch == "'":
                in_sq = False
        elif in_dq:
            if ch == "\\":
                escaped = True
            elif ch == '"':
                in_dq = False
            elif ch == "$" and i + 1 < len(text) and text[i + 1] == "(":
                depth += 1
                i += 1
        else:
            if ch == "\\":
                escaped = True
            elif ch == "'":
                in_sq = True
            elif ch == '"':
                in_dq = True
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    return i
        i += 1
    return len(text)


def _split_simple_commands(cmd: str) -> tuple[list[list[str]], list[str]]:
    """Split shell text into argv lists and extracted command substitutions."""
    commands: list[list[str]] = []
    substitutions: list[str] = []
    cur_cmd: list[str] = []
    cur_tok: list[str] = []
    tok_started = False
    in_sq = False
    in_dq = False
    escaped = False

    def flush_tok() -> None:
        nonlocal tok_started
        if tok_started:
            cur_cmd.append("".join(cur_tok))
            cur_tok.clear()
            tok_started = False

    def flush_cmd() -> None:
        flush_tok()
        if cur_cmd:
            commands.append(list(cur_cmd))
            cur_cmd.clear()

    i = 0
    n = len(cmd)
    while i < n:
        ch = cmd[i]
        if escaped:
            cur_tok.append(ch)
            tok_started = True
            escaped = False
            i += 1
            continue
        if in_sq:
            if ch == "'":
                in_sq = False
            else:
                cur_tok.append(ch)
                tok_started = True
            i += 1
            continue
        if in_dq:
            if ch == "\\":
                escaped = True
                i += 1
                continue
            if ch == '"':
                in_dq = False
                i += 1
                continue
            if ch == "$" and i + 1 < n and cmd[i + 1] == "(":
                end = _find_matching_paren(cmd, i + 1)
                substitutions.append(cmd[i + 2 : end])
                cur_tok.append("$(...)")
                tok_started = True
                i = end + 1
                continue
            if ch == "`":
                end = cmd.find("`", i + 1)
                if end != -1:
                    substitutions.append(cmd[i + 1 : end])
                    cur_tok.append("`...`")
                    tok_started = True
                    i = end + 1
                    continue
            cur_tok.append(ch)
            tok_started = True
            i += 1
            continue

        # Outside quotes.
        if ch == "\\":
            escaped = True
            i += 1
            continue
        if ch == "'":
            in_sq = True
            tok_started = True
            i += 1
            continue
        if ch == '"':
            in_dq = True
            tok_started = True
            i += 1
            continue
        if ch == "#" and not tok_started:
            nl = cmd.find("\n", i)
            if nl == -1:
                break
            i = nl
            continue
        if ch == "$" and i + 1 < n and cmd[i + 1] == "(":
            end = _find_matching_paren(cmd, i + 1)
            substitutions.append(cmd[i + 2 : end])
            cur_tok.append("$(...)")
            tok_started = True
            i = end + 1
            continue
        if ch == "`":
            end = cmd.find("`", i + 1)
            if end != -1:
                substitutions.append(cmd[i + 1 : end])
                cur_tok.append("`...`")
                tok_started = True
                i = end + 1
                continue
        if ch in (";", "\n", "(", ")"):
            flush_cmd()
            i += 1
            continue
        if ch in ("|", "&"):
            flush_cmd()
            if i + 1 < n and cmd[i + 1] in ("|", "&"):
                i += 2
            else:
                i += 1
            continue
        if ch.isspace():
            flush_tok()
            i += 1
            continue
        cur_tok.append(ch)
        tok_started = True
        i += 1

    flush_cmd()
    return commands, substitutions


def _unwrap_prefixes(argv: list[str]) -> list[str]:
    """Strip leading VAR=val assignments and wrapper commands to expose the real executable."""
    idx = 0
    n = len(argv)
    while idx < n:
        tok = argv[idx]
        if ASSIGN_RE.match(tok):
            idx += 1
            continue
        base = os.path.basename(tok)
        if base == "sudo":
            idx += 1
            while idx < n and argv[idx].startswith("-"):
                opt = argv[idx]
                if opt == "--":
                    idx += 1
                    break
                idx += 2 if opt in SUDO_ARG_OPTS else 1
            continue
        if base == "env":
            idx += 1
            while idx < n and argv[idx].startswith("-"):
                opt = argv[idx]
                if opt == "--":
                    idx += 1
                    break
                idx += 2 if opt in ENV_ARG_OPTS else 1
            continue
        if base == "command":
            # `command -v` / `-V` only queries lookup, never executes.
            j = idx + 1
            lookup_only = False
            while j < n and argv[j].startswith("-"):
                opt = argv[j]
                if opt == "--":
                    j += 1
                    break
                if "v" in opt[1:] or "V" in opt[1:]:
                    lookup_only = True
                    break
                j += 1
            if lookup_only:
                return argv[idx:]
            idx = j
            continue
        if base in ("nohup", "exec", "time"):
            idx += 1
            while idx < n and argv[idx].startswith("-"):
                if argv[idx] == "--":
                    idx += 1
                    break
                idx += 1
            continue
        if base == "nice":
            idx += 1
            while idx < n and argv[idx].startswith("-"):
                opt = argv[idx]
                if opt == "--":
                    idx += 1
                    break
                idx += 2 if opt == "-n" else 1
            continue
        if base == "timeout":
            idx += 1
            while idx < n and argv[idx].startswith("-"):
                opt = argv[idx]
                if opt == "--":
                    idx += 1
                    break
                idx += 2 if opt in ("-s", "-k", "--signal", "--kill-after") else 1
            # Skip duration positional argument.
            if idx < n:
                idx += 1
            continue
        break
    return argv[idx:]


def _has_short_flag(args: list[str], flag_char: str, arg_opts: frozenset[str], long_flags: frozenset[str] = frozenset()) -> bool:
    i = 0
    while i < len(args):
        tok = args[i]
        if tok == "--":
            return False
        if tok in long_flags:
            return True
        if tok in arg_opts:
            i += 2
            continue
        if tok.startswith("--") and "=" in tok and tok.split("=", 1)[0] in arg_opts:
            i += 1
            continue
        if SHORT_FLAGS_RE.match(tok):
            if flag_char in tok[1:]:
                return True
        i += 1
    return False


def _has_any_flag(args: list[str], flags: frozenset[str], short_chars: str, arg_opts: frozenset[str]) -> bool:
    i = 0
    while i < len(args):
        tok = args[i]
        if tok == "--":
            return False
        if tok in flags:
            return True
        if tok.startswith("--") and "=" in tok and tok.split("=", 1)[0] in flags:
            return True
        if SHORT_FLAGS_RE.match(tok):
            if any(c in tok[1:] for c in short_chars):
                return True
            if tok in arg_opts:
                i += 2
                continue
        if tok in arg_opts:
            i += 2
            continue
        i += 1
    return False


def _check_single_argv(argv: list[str], *, guard_fullscreen: bool, depth: int) -> str | None:
    real = _unwrap_prefixes(argv)
    if not real:
        return None
    prog = os.path.basename(real[0])
    args = real[1:]

    # Recurse into `<shell> -c "<inner>"`.
    if prog in SHELL_WRAPPERS and depth < 3:
        for i, tok in enumerate(args):
            if tok == "--":
                break
            if tok == "-c" or (SHORT_FLAGS_RE.match(tok) and "c" in tok[1:]):
                if i + 1 < len(args):
                    hit = inspect_shell_command(
                        args[i + 1], guard_fullscreen=guard_fullscreen, _depth=depth + 1
                    )
                    if hit:
                        return hit
                break

    if prog == "killall":
        return PKILL_REASON
    if prog == "pkill":
        if _has_short_flag(args, "f", PKILL_ARG_OPTS, frozenset({"--full"})):
            return PKILL_REASON

    if guard_fullscreen:
        if prog == "spectacle":
            if _has_short_flag(args, "f", SPECTACLE_ARG_OPTS, frozenset({"--fullscreen"})):
                return CAPTURE_REASON
        elif prog == "grim":
            scoped = _has_any_flag(args, frozenset({"-o", "-g"}), "og", GRIM_ARG_OPTS)
            if not scoped:
                return CAPTURE_REASON
        elif prog == "import":
            i = 0
            while i < len(args):
                if args[i] == "-window" and i + 1 < len(args) and args[i + 1] == "root":
                    return CAPTURE_REASON
                i += 1
        elif prog == "scrot":
            scoped = _has_any_flag(
                args,
                frozenset({"-u", "--focused", "-s", "--select", "-a", "--autoselect"}),
                "usa",
                SCROT_ARG_OPTS,
            )
            if not scoped:
                return CAPTURE_REASON

    return None


def inspect_shell_command(cmd: str, *, guard_fullscreen: bool = False, _depth: int = 0) -> str | None:
    """Inspect a shell command string in command position only. Return deny reason or None."""
    if not cmd or _depth > 3:
        return None
    stripped = _strip_heredocs(cmd)
    commands, substitutions = _split_simple_commands(stripped)
    for argv in commands:
        hit = _check_single_argv(argv, guard_fullscreen=guard_fullscreen, depth=_depth)
        if hit:
            return hit
    for sub_cmd in substitutions:
        hit = inspect_shell_command(sub_cmd, guard_fullscreen=guard_fullscreen, _depth=_depth + 1)
        if hit:
            return hit
    return None


def _fullscreen_guard_enabled(workspace: Path) -> bool:
    if os.environ.get("RETICLE_GUARD_FULLSCREEN_CAPTURE", "").strip() == "1":
        return True
    cfg, _ = reticle_obs.load_config(workspace)
    return bool(cfg.get("guards", {}).get("fullscreenCapture", False))


def _drain_stdin() -> str:
    try:
        return sys.stdin.read()
    except Exception:
        return ""


def _parse_stdin_json(raw: str) -> dict:
    if not raw.strip():
        return {}
    try:
        data = json.loads(raw)
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _read_stdin_json() -> dict:
    return _parse_stdin_json(_drain_stdin())


def _emit_session_start(agent: str, msg: str, event_name: str = "SessionStart") -> None:
    if agent == "antigravity":
        payload = {"injectSteps": [{"systemMessage": {"systemMessage": msg}}]}
    else:
        payload = {"hookSpecificOutput": {"hookEventName": event_name, "additionalContext": msg}}
    sys.stdout.write(json.dumps(payload) + "\n")


def _handle_session_start(agent: str, payload: dict, workspace: Path, event_name: str = "SessionStart") -> int:
    # SubagentStart carries no `source`; ignore any stray value so subagents always get the full summary.
    source = str(payload.get("source") or "").strip().lower() if event_name == "SessionStart" else ""
    summary = reticle_obs.scan_summary(workspace)
    c = summary["counts"]
    script = SCRIPT_DIR / "reticle_obs.py"

    if source == "compact":
        msg = (
            f"Reticle observer (post-compaction): {c['open']} open observation(s) in {workspace}. "
            f'Run `python3 "{script}" scan --brief` or load `observe` only when logging/reviewing.'
        )
    else:
        due = " (review due)" if summary["review_due"] else ""
        staged = f", {summary['staged_count']} staged" if summary["staged_count"] else ""
        msg = (
            f"Reticle observer: {c['open']} open, {c['parked']} parked, last review {summary['last_review']}{due}{staged}.\n"
            f'Log/review on demand (no Turn-0 skill load needed): `python3 "{script}" scan --brief | scan --entry <id> | scan --skill <name> | new | set <id> | doctor`'
        )
    _emit_session_start(agent, msg, event_name)
    return 0


def _extract_command(agent: str, payload: dict) -> str:
    if agent == "antigravity":
        tc = payload.get("toolCall")
        if isinstance(tc, dict):
            args = tc.get("args")
            if isinstance(args, dict):
                val = args.get("CommandLine")
                if isinstance(val, str):
                    return val
        return ""
    ti = payload.get("tool_input")
    if isinstance(ti, dict):
        val = ti.get("command")
        if isinstance(val, str):
            return val
    return ""


def _handle_pre_tool_use(agent: str, payload: dict, workspace: Path) -> int:
    cmd = _extract_command(agent, payload)
    if not cmd:
        return 0
    reason = inspect_shell_command(cmd, guard_fullscreen=_fullscreen_guard_enabled(workspace))
    if not reason:
        return 0
    if agent == "antigravity":
        sys.stdout.write(json.dumps({"decision": "deny", "reason": reason}) + "\n")
        return 0
    sys.stderr.write(reason + "\n")
    return 2


def _env_truthy(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in TRUTHY_VALUES


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Multi-harness hook adapter for reticle-observer.")
    parser.add_argument("--agent", required=True, choices=("claude", "antigravity", "codex"))
    parser.add_argument("--event", required=True, choices=("session-start", "subagent-start", "pre-tool-use"))
    parser.add_argument("--workspace", default=None)
    args = parser.parse_args(argv)

    try:
        raw = _drain_stdin()
        if _env_truthy("RETICLE_DISABLE_HOOKS"):
            return 0
        if args.event in ("session-start", "subagent-start") and any(_env_truthy(k) for k in GUEST_ENV_VARS):
            return 0
        payload = _parse_stdin_json(raw)
        workspace = reticle_obs.resolve_workspace(args.workspace)
        if args.event == "session-start":
            return _handle_session_start(args.agent, payload, workspace)
        if args.event == "subagent-start":
            return _handle_session_start(args.agent, payload, workspace, "SubagentStart")
        return _handle_pre_tool_use(args.agent, payload, workspace)
    except Exception:
        # Fail open so a hook defect never blocks an agent session.
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
