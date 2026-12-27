#!/usr/bin/env python3
"""Antigravity wiring test: run the root hooks.json handlers the way `agy` runs them."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGIN_ROOT = REPO_ROOT / "plugins" / "reticle-observer"


def _run_handler(
    handler: dict,
    payload: dict,
    workspace: str,
    *,
    extra_env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run one handler as agy does: `sh -c <command>`, cwd = the folder holding hooks.json, JSON on stdin."""
    env = os.environ.copy()
    for key in ("RETICLE_DISABLE_HOOKS", "COUNCIL_GUEST", "JURY_GUEST"):
        env.pop(key, None)
    env.update({"RETICLE_WORKSPACE": workspace, "PLUGIN_ROOT": str(PLUGIN_ROOT)})
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        ["sh", "-c", handler["command"]],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=PLUGIN_ROOT,
        env=env,
        timeout=handler["timeout"],
        check=False,
    )


class TestAntigravityHooksManifest(unittest.TestCase):
    def test_root_hooks_json_runs_as_agy_runs_it(self) -> None:
        # agy reads hooks only from <plugin>/hooks.json: a named hook, flat SessionStart
        # handlers, and PreToolUse handlers grouped under a matcher for the run_command tool.
        hooks = json.loads((PLUGIN_ROOT / "hooks.json").read_text(encoding="utf-8"))["reticle-observer"]
        (session,) = hooks["SessionStart"]
        (group,) = hooks["PreToolUse"]
        self.assertEqual(group["matcher"], "run_command")
        (pre,) = group["hooks"]

        with tempfile.TemporaryDirectory() as ws:
            # Non-zero exit means the relative script path or interpreter is wrong; agy fails open on that.
            started = _run_handler(session, {"hookEventName": "SessionStart", "cwd": ws}, ws)
            self.assertEqual(started.returncode, 0, started.stderr)
            message = json.loads(started.stdout)["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("Reticle observer", message)

            def tool_call(command: str) -> dict:
                args = {"CommandLine": command}
                return {"hookEventName": "PreToolUse", "cwd": ws, "toolCall": {"name": "run_command", "args": args}}

            allowed = _run_handler(pre, tool_call("ls -la"), ws)
            self.assertEqual((allowed.returncode, allowed.stdout), (0, ""), allowed.stderr)

            denied = _run_handler(pre, tool_call("pkill -f server"), ws)
            self.assertEqual(denied.returncode, 0, denied.stderr)
            self.assertEqual(json.loads(denied.stdout)["decision"], "deny")

    def test_root_hooks_json_respects_guest_and_disable_env(self) -> None:
        hooks = json.loads((PLUGIN_ROOT / "hooks.json").read_text(encoding="utf-8"))["reticle-observer"]
        (session,) = hooks["SessionStart"]
        (group,) = hooks["PreToolUse"]
        (pre,) = group["hooks"]

        with tempfile.TemporaryDirectory() as ws:
            pre_payload = {
                "hookEventName": "PreToolUse",
                "cwd": ws,
                "toolCall": {"name": "run_command", "args": {"CommandLine": "pkill -f server"}},
            }
            sess_payload = {"hookEventName": "SessionStart", "cwd": ws}

            guest_sess = _run_handler(session, sess_payload, ws, extra_env={"COUNCIL_GUEST": "1"})
            self.assertEqual((guest_sess.returncode, guest_sess.stdout), (0, ""), guest_sess.stderr)

            guest_pre = _run_handler(pre, pre_payload, ws, extra_env={"COUNCIL_GUEST": "1"})
            self.assertEqual(guest_pre.returncode, 0, guest_pre.stderr)
            self.assertEqual(json.loads(guest_pre.stdout)["decision"], "deny")

            off_sess = _run_handler(session, sess_payload, ws, extra_env={"RETICLE_DISABLE_HOOKS": "1"})
            self.assertEqual((off_sess.returncode, off_sess.stdout), (0, ""), off_sess.stderr)

            off_pre = _run_handler(pre, pre_payload, ws, extra_env={"RETICLE_DISABLE_HOOKS": "1"})
            self.assertEqual((off_pre.returncode, off_pre.stdout), (0, ""), off_pre.stderr)


if __name__ == "__main__":
    unittest.main()
