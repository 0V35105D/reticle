#!/usr/bin/env python3
"""Unit and contract tests for reticle-observer (CLI, guards, 3-harness hooks)."""

from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "plugins" / "reticle-observer" / "scripts"
OBS_SCRIPT = SCRIPTS_DIR / "reticle_obs.py"
HOOK_SCRIPT = SCRIPTS_DIR / "reticle_hook.py"

sys.path.insert(0, str(SCRIPTS_DIR))
import reticle_hook  # noqa: E402
import reticle_obs  # noqa: E402


def _hook_env(env: dict[str, str] | None = None) -> dict[str, str]:
    merged_env = os.environ.copy()
    for key in ("RETICLE_DISABLE_HOOKS", "COUNCIL_GUEST", "JURY_GUEST"):
        merged_env.pop(key, None)
    if env:
        merged_env.update(env)
    return merged_env


def _run(cmd: list[str], *, stdin: str = "", env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, input=stdin, capture_output=True, text=True, env=_hook_env(env), check=False)


def _run_strict_stdin(cmd: list[str], *, stdin: str, env: dict[str, str] | None = None) -> tuple[int, str, str]:
    data = stdin.encode("utf-8")
    view = memoryview(data)
    with subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        bufsize=0,
        env=_hook_env(env),
    ) as proc:
        assert proc.stdin is not None and proc.stdout is not None and proc.stderr is not None
        try:
            written = 0
            while written < len(view):
                chunk = proc.stdin.write(view[written:])
                assert chunk and chunk > 0, "short zero-byte write to hook stdin"
                written += chunk
            proc.stdin.close()
            out = proc.stdout.read().decode("utf-8")
            err = proc.stderr.read().decode("utf-8")
            rc = proc.wait(timeout=10)
            return (rc, out, err)
        except BaseException:
            proc.kill()
            proc.wait(timeout=10)
            raise


class TestReticleObs(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self._tmp.name)
        self.paths = reticle_obs.obs_paths(self.ws)
        self.paths["log"].mkdir(parents=True)
        self.paths["archive"].mkdir(parents=True)
        self.paths["claims"].mkdir(parents=True)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_parse_all_19_fields_with_bom_crlf(self) -> None:
        sample = (
            "\ufeff---\r\n"
            "id: 7\r\n"
            'title: "Handle colons: properly"\r\n'
            "status: open\r\n"
            "type: open-source\r\n"
            'skill: [alpha, "plugin:beta"]\r\n'
            "proposes_skill: []\r\n"
            "target_file: []\r\n"
            'siblings_checked: "none"\r\n'
            'area: "section: 2"\r\n'
            "date: 2026-12-01\r\n"
            'session_context: "unit test"\r\n'
            "parked_until:\r\n"
            "resolved:\r\n"
            "resolution:\r\n"
            "reference:\r\n"
            'commands_verified: "none"\r\n'
            "next_actor: review\r\n"
            "use_evidence:\r\n"
            "  - 2026-12-02 used — first case\r\n"
            "  - 2026-12-03 used — second case\r\n"
            "escalated:\r\n"
            "  - 2026-12-10 asked user\r\n"
            "---\r\n"
            "**Issue:** Something broke.\r\n\r\n"
            "**Suggested improvement:** Add a hook.\r\n\r\n"
            "**Principle:** Structural barriers beat prose.\r\n"
        )
        p = self.paths["log"] / "0007-sample.md"
        p.write_bytes(sample.encode("utf-8"))
        rec = reticle_obs.parse_observation(p)
        self.assertIsNone(rec["error"])
        f = rec["fields"]
        self.assertEqual(len(rec["order"]), 19)
        self.assertEqual(f["id"], 7)
        self.assertEqual(f["title"], "Handle colons: properly")
        self.assertEqual(f["skill"], ["alpha", "plugin:beta"])
        self.assertEqual(len(f["use_evidence"]), 2)
        self.assertEqual(f["escalated"], ["2026-12-10 asked user"])
        self.assertIn("**Principle:** Structural barriers beat prose.", rec["body"])

    def test_position_independent_flags(self) -> None:
        self.paths["last_review"].write_text("2026-12-20\n", encoding="utf-8")
        res1 = _run([sys.executable, str(OBS_SCRIPT), "--workspace", str(self.ws), "--json", "scan", "--brief"])
        res2 = _run([sys.executable, str(OBS_SCRIPT), "scan", "--workspace", str(self.ws), "--brief", "--json"])
        res3 = _run([sys.executable, str(OBS_SCRIPT), "scan", "--brief", "--json", f"--workspace={self.ws}"])
        for res in (res1, res2, res3):
            self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads(res1.stdout), json.loads(res2.stdout))
        self.assertEqual(json.loads(res2.stdout), json.loads(res3.stdout))

    def test_new_atomic_id_floor_claim_and_archival_sweep(self) -> None:
        # Seed floor=10, one stale resolved active file, and one collision in archive/.
        self.paths["floor"].write_text("10\n", encoding="utf-8")
        stale = self.paths["log"] / "0005-old.md"
        stale.write_text(
            '---\nid: 5\ntitle: "Old"\nstatus: actioned\ntype: open-source\nskill: [tdd]\n'
            'siblings_checked: "none"\ndate: 2026-12-01\nresolved: 2026-12-02\n---\n\n**Issue:** x\n',
            encoding="utf-8",
        )
        colliding = self.paths["log"] / "0006-dup.md"
        colliding.write_text(
            '---\nid: 6\ntitle: "Dup"\nstatus: actioned\ntype: open-source\nskill: [tdd]\n'
            'siblings_checked: "none"\ndate: 2026-12-01\nresolved: 2026-12-02\n---\n\n**Issue:** x\n',
            encoding="utf-8",
        )
        (self.paths["archive"] / "0006-dup.md").write_text("existing archive\n", encoding="utf-8")

        res = _run(
            [
                sys.executable, str(OBS_SCRIPT), "new", "--workspace", str(self.ws), "--json",
                "--title", "Avoid blind scans",
                "--skill", "verify,plugin:debug-verify",
                "--area", "scanning",
                "--context", "test",
                "--issue", "Forgot marker check.",
                "--improvement", "Confirm target identity.",
                "--principle", "Verify target before trusting clean scan.",
                "--date", "2026-12-24",
            ]
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual(data["id"], 11)
        self.assertEqual(data["floor"], 11)
        self.assertTrue((self.paths["claims"] / "0011").is_file())
        self.assertTrue(Path(data["path"]).is_file())
        # Stale entry 0005 moved to archive; 0006 NOT clobbered.
        self.assertFalse(stale.exists())
        self.assertTrue((self.paths["archive"] / "0005-old.md").is_file())
        self.assertTrue(colliding.exists())
        self.assertEqual((self.paths["archive"] / "0006-dup.md").read_text(encoding="utf-8"), "existing archive\n")

    def test_set_preserves_body_and_enforces_parked_until(self) -> None:
        create = _run(
            [
                sys.executable, str(OBS_SCRIPT), "new", "--workspace", str(self.ws), "--json",
                "--title", "Park check", "--skill", "plan",
                "--issue", "Issue text stays.", "--improvement", "Fix it.", "--principle", "Keep body intact.",
            ]
        )
        oid = json.loads(create.stdout)["id"]
        # Parking without parked_until must fail.
        bad = _run([sys.executable, str(OBS_SCRIPT), "set", str(oid), "--status", "parked", "--workspace", str(self.ws)])
        self.assertNotEqual(bad.returncode, 0)
        # Parking with parked_until succeeds and preserves body.
        good = _run(
            [
                sys.executable, str(OBS_SCRIPT), "set", str(oid),
                "--status", "parked", "--parked-until", "upstream release",
                "--add-evidence", "2026-12-24 used — verified",
                "--workspace", str(self.ws),
            ]
        )
        self.assertEqual(good.returncode, 0, good.stderr)
        entry = _run([sys.executable, str(OBS_SCRIPT), "scan", "--entry", str(oid), "--workspace", str(self.ws), "--json"])
        payload = json.loads(entry.stdout)
        self.assertEqual(payload["fields"]["status"], "parked")
        self.assertEqual(payload["fields"]["parked_until"], "upstream release")
        self.assertEqual(payload["fields"]["use_evidence"], ["2026-12-24 used — verified"])
        self.assertIn("**Issue:** Issue text stays.", payload["content"])

    def test_skill_normalization_review_due_and_doctor(self) -> None:
        _run(
            [
                sys.executable, str(OBS_SCRIPT), "new", "--workspace", str(self.ws),
                "--title", "Skill norm test", "--skill", "myplugin:verify",
                "--issue", "i", "--improvement", "m", "--principle", "p",
            ]
        )
        hit = _run([sys.executable, str(OBS_SCRIPT), "scan", "--skill", "verify", "--workspace", str(self.ws), "--json"])
        self.assertEqual(hit.returncode, 0)
        self.assertEqual(len(json.loads(hit.stdout)["entries"]), 1)

        # review_due checks.
        self.paths["last_review"].write_text("never\n", encoding="utf-8")
        self.assertTrue(reticle_obs.scan_summary(self.ws, today=dt.date(2026, 12, 24))["review_due"])
        self.paths["last_review"].write_text("2026-12-20\n", encoding="utf-8")
        self.assertFalse(reticle_obs.scan_summary(self.ws, today=dt.date(2026, 12, 24))["review_due"])
        self.paths["last_review"].write_text("2026-12-10\n", encoding="utf-8")
        self.assertTrue(reticle_obs.scan_summary(self.ws, today=dt.date(2026, 12, 24))["review_due"])

        doc = _run([sys.executable, str(OBS_SCRIPT), "doctor", "--workspace", str(self.ws), "--json"])
        self.assertEqual(doc.returncode, 0, doc.stdout)
        self.assertTrue(json.loads(doc.stdout)["ok"])

        # Corrupt floor -> doctor fails cleanly.
        self.paths["floor"].write_text("0\n", encoding="utf-8")
        doc_bad = _run([sys.executable, str(OBS_SCRIPT), "doctor", "--workspace", str(self.ws), "--json"])
        self.assertEqual(doc_bad.returncode, 1)
        self.assertFalse(json.loads(doc_bad.stdout)["ok"])


class TestShellGuards(unittest.TestCase):
    def test_pkill_f_and_killall_denied(self) -> None:
        must_deny = [
            "pkill -f foo",
            "pkill -ef foo",
            'pkill -9f "PORT=3101"',
            "pkill --full bar",
            "killall vite",
            "ls | head; pkill -f foo",
            "sudo env A=1 pkill -f foo",
            "bash -c 'pkill -f foo'",
            "$(killall node)",
            'echo "$(pkill -f server)"',
            "nohup timeout 5 pkill -f app",
        ]
        for cmd in must_deny:
            with self.subTest(cmd=cmd):
                self.assertIsNotNone(reticle_hook.inspect_shell_command(cmd, guard_fullscreen=False))

    def test_safe_commands_and_mentions_allowed(self) -> None:
        must_allow = [
            "pkill vite",
            "pkill -x node",
            "pkill -u fred node",
            "kill 12345",
            'echo "avoid pkill -f and killall"',
            'git commit -m "block pkill -f"',
            'grep -n "pkill -f" script.sh',
            "command -v killall",
            "cat <<'EOF'\npkill -f foo\nkillall bar\nEOF",
            "ls -la | head -20; bash scripts/session-start-scan.sh",
            'printf "%s\\n" "spectacle -f"',
        ]
        for cmd in must_allow:
            with self.subTest(cmd=cmd):
                self.assertIsNone(reticle_hook.inspect_shell_command(cmd, guard_fullscreen=False))

    def test_fullscreen_guard_default_off_and_opt_in_on(self) -> None:
        # Default OFF allows fullscreen capture tools.
        for cmd in ("spectacle -f", "grim out.png", "import -window root out.png", "scrot out.png"):
            self.assertIsNone(reticle_hook.inspect_shell_command(cmd, guard_fullscreen=False))

        must_deny = [
            "spectacle -f",
            "spectacle --fullscreen",
            "grim out.png",
            "import -window root out.png",
            "scrot out.png",
        ]
        for cmd in must_deny:
            with self.subTest(deny=cmd):
                self.assertIsNotNone(reticle_hook.inspect_shell_command(cmd, guard_fullscreen=True))

        must_allow = [
            "spectacle -a -o shot.png",
            "spectacle -r",
            "grim -o DP-1 out.png",
            'grim -g "0,0 100x100" out.png',
            "import -window 0x12345 out.png",
            "scrot -u out.png",
            'echo "never run spectacle -f"',
        ]
        for cmd in must_allow:
            with self.subTest(allow=cmd):
                self.assertIsNone(reticle_hook.inspect_shell_command(cmd, guard_fullscreen=True))


class TestMultiHarnessHooks(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self._tmp.name)
        p = reticle_obs.obs_paths(self.ws)
        p["log"].mkdir(parents=True)
        p["archive"].mkdir(parents=True)
        p["last_review"].write_text("2026-12-24\n", encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_session_start_schemas(self) -> None:
        for agent in ("claude", "codex"):
            for src in ("startup", "resume", "compact"):
                res = _run(
                    [sys.executable, str(HOOK_SCRIPT), "--agent", agent, "--event", "session-start", "--workspace", str(self.ws)],
                    stdin=json.dumps({"source": src}),
                )
                self.assertEqual(res.returncode, 0)
                data = json.loads(res.stdout)
                self.assertEqual(data["hookSpecificOutput"]["hookEventName"], "SessionStart")
                self.assertIn("Reticle observer", data["hookSpecificOutput"]["additionalContext"])
                if src == "compact":
                    self.assertIn("post-compaction", data["hookSpecificOutput"]["additionalContext"])

        res_ag = _run(
            [sys.executable, str(HOOK_SCRIPT), "--agent", "antigravity", "--event", "session-start", "--workspace", str(self.ws)],
            stdin=json.dumps({"conversationId": "c1"}),
        )
        self.assertEqual(res_ag.returncode, 0)
        data_ag = json.loads(res_ag.stdout)
        self.assertIn("Reticle observer", data_ag["injectSteps"][0]["systemMessage"]["systemMessage"])

    def test_subagent_start_emits_subagent_context(self) -> None:
        # Codex runs SubagentStart, not SessionStart, when it spawns a native subagent.
        for src in ("", "compact"):
            res = _run(
                [sys.executable, str(HOOK_SCRIPT), "--agent", "codex", "--event", "subagent-start", "--workspace", str(self.ws)],
                stdin=json.dumps({"hook_event_name": "SubagentStart", "agent_id": "a1", "agent_type": "default", "source": src}),
            )
            self.assertEqual(res.returncode, 0)
            out = json.loads(res.stdout)["hookSpecificOutput"]
            self.assertEqual(out["hookEventName"], "SubagentStart")
            self.assertIn("Reticle observer: 0 open", out["additionalContext"])
            self.assertNotIn("post-compaction", out["additionalContext"])

    def test_pre_tool_use_allow_and_deny_per_agent(self) -> None:
        for agent in ("claude", "codex"):
            allow = _run(
                [sys.executable, str(HOOK_SCRIPT), "--agent", agent, "--event", "pre-tool-use", "--workspace", str(self.ws)],
                stdin=json.dumps({"tool_input": {"command": "ls -la"}}),
            )
            self.assertEqual(allow.returncode, 0)
            self.assertEqual(allow.stdout, "")

            deny = _run(
                [sys.executable, str(HOOK_SCRIPT), "--agent", agent, "--event", "pre-tool-use", "--workspace", str(self.ws)],
                stdin=json.dumps({"tool_input": {"command": "pkill -f server"}}),
            )
            self.assertEqual(deny.returncode, 2)
            self.assertIn("pkill -f", deny.stderr)

        allow_ag = _run(
            [sys.executable, str(HOOK_SCRIPT), "--agent", "antigravity", "--event", "pre-tool-use", "--workspace", str(self.ws)],
            stdin=json.dumps({"toolCall": {"args": {"CommandLine": "ls -la"}}}),
        )
        self.assertEqual(allow_ag.returncode, 0)
        self.assertEqual(allow_ag.stdout, "")

        deny_ag = _run(
            [sys.executable, str(HOOK_SCRIPT), "--agent", "antigravity", "--event", "pre-tool-use", "--workspace", str(self.ws)],
            stdin=json.dumps({"toolCall": {"args": {"CommandLine": "killall node"}}}),
        )
        self.assertEqual(deny_ag.returncode, 0)
        out = json.loads(deny_ag.stdout)
        self.assertEqual(out["decision"], "deny")
        self.assertIn("killall", out["reason"])

    def test_opt_in_fullscreen_guard_via_config_and_env(self) -> None:
        # Config file opt-in.
        cfg = reticle_obs.obs_paths(self.ws)["config"]
        cfg.write_text(json.dumps({"guards": {"fullscreenCapture": True}}), encoding="utf-8")
        res = _run(
            [sys.executable, str(HOOK_SCRIPT), "--agent", "claude", "--event", "pre-tool-use", "--workspace", str(self.ws)],
            stdin=json.dumps({"tool_input": {"command": "spectacle -f"}}),
        )
        self.assertEqual(res.returncode, 2)

        # Env var opt-in without config file.
        cfg.unlink()
        res_env = _run(
            [sys.executable, str(HOOK_SCRIPT), "--agent", "antigravity", "--event", "pre-tool-use", "--workspace", str(self.ws)],
            stdin=json.dumps({"toolCall": {"args": {"CommandLine": "grim /tmp/shot.png"}}}),
            env={"RETICLE_GUARD_FULLSCREEN_CAPTURE": "1"},
        )
        self.assertEqual(res_env.returncode, 0)
        self.assertEqual(json.loads(res_env.stdout)["decision"], "deny")

    def test_fail_open_on_bad_stdin_and_missing_workspace(self) -> None:
        missing = self.ws / "does-not-exist"
        for stdin in ("", "{not json"):
            res = _run(
                [sys.executable, str(HOOK_SCRIPT), "--agent", "claude", "--event", "pre-tool-use", "--workspace", str(missing)],
                stdin=stdin,
            )
            self.assertEqual(res.returncode, 0)
            self.assertEqual(res.stdout, "")
            res_s = _run(
                [sys.executable, str(HOOK_SCRIPT), "--agent", "antigravity", "--event", "session-start", "--workspace", str(missing)],
                stdin=stdin,
            )
            self.assertEqual(res_s.returncode, 0)
            self.assertIn("injectSteps", res_s.stdout)

    def test_headless_guest_and_disable_env_bypass(self) -> None:
        for val in ("1", "true"):
            disable_env = {"RETICLE_DISABLE_HOOKS": val}
            for agent in ("claude", "antigravity", "codex"):
                with self.subTest(mode="disable", val=val, agent=agent, event="session-start"):
                    res = _run(
                        [sys.executable, str(HOOK_SCRIPT), "--agent", agent, "--event", "session-start", "--workspace", str(self.ws)],
                        stdin=json.dumps({"source": "startup"}),
                        env=disable_env,
                    )
                    self.assertEqual((res.returncode, res.stdout, res.stderr), (0, "", ""))

                pre_stdin = (
                    json.dumps({"toolCall": {"args": {"CommandLine": "pkill -f server"}}})
                    if agent == "antigravity"
                    else json.dumps({"tool_input": {"command": "pkill -f server"}})
                )
                with self.subTest(mode="disable", val=val, agent=agent, event="pre-tool-use"):
                    res = _run(
                        [sys.executable, str(HOOK_SCRIPT), "--agent", agent, "--event", "pre-tool-use", "--workspace", str(self.ws)],
                        stdin=pre_stdin,
                        env=disable_env,
                    )
                    self.assertEqual((res.returncode, res.stdout, res.stderr), (0, "", ""))

            with self.subTest(mode="disable", val=val, agent="codex", event="subagent-start"):
                res = _run(
                    [sys.executable, str(HOOK_SCRIPT), "--agent", "codex", "--event", "subagent-start", "--workspace", str(self.ws)],
                    stdin=json.dumps({"hook_event_name": "SubagentStart"}),
                    env=disable_env,
                )
                self.assertEqual((res.returncode, res.stdout, res.stderr), (0, "", ""))

        for guest_var in ("COUNCIL_GUEST", "JURY_GUEST"):
            guest_env = {guest_var: "1"}
            for agent in ("claude", "antigravity", "codex"):
                with self.subTest(guest_var=guest_var, agent=agent, event="session-start"):
                    res = _run(
                        [sys.executable, str(HOOK_SCRIPT), "--agent", agent, "--event", "session-start", "--workspace", str(self.ws)],
                        stdin=json.dumps({"source": "startup"}),
                        env=guest_env,
                    )
                    self.assertEqual((res.returncode, res.stdout), (0, ""))

                pre_stdin = (
                    json.dumps({"toolCall": {"args": {"CommandLine": "pkill -f server"}}})
                    if agent == "antigravity"
                    else json.dumps({"tool_input": {"command": "pkill -f server"}})
                )
                with self.subTest(guest_var=guest_var, agent=agent, event="pre-tool-use"):
                    res = _run(
                        [sys.executable, str(HOOK_SCRIPT), "--agent", agent, "--event", "pre-tool-use", "--workspace", str(self.ws)],
                        stdin=pre_stdin,
                        env=guest_env,
                    )
                    if agent == "antigravity":
                        self.assertEqual(res.returncode, 0)
                        self.assertEqual(json.loads(res.stdout)["decision"], "deny")
                    else:
                        self.assertEqual(res.returncode, 2)
                        self.assertIn("pkill -f", res.stderr)

            with self.subTest(guest_var=guest_var, agent="codex", event="subagent-start"):
                res = _run(
                    [sys.executable, str(HOOK_SCRIPT), "--agent", "codex", "--event", "subagent-start", "--workspace", str(self.ws)],
                    stdin=json.dumps({"hook_event_name": "SubagentStart"}),
                    env=guest_env,
                )
                self.assertEqual((res.returncode, res.stdout), (0, ""))

        falsey_env = {"RETICLE_DISABLE_HOOKS": "0", "COUNCIL_GUEST": "false"}
        res_normal = _run(
            [sys.executable, str(HOOK_SCRIPT), "--agent", "claude", "--event", "session-start", "--workspace", str(self.ws)],
            stdin=json.dumps({"source": "startup"}),
            env=falsey_env,
        )
        self.assertEqual(res_normal.returncode, 0)
        self.assertIn("Reticle observer", json.loads(res_normal.stdout)["hookSpecificOutput"]["additionalContext"])

        res_guard = _run(
            [sys.executable, str(HOOK_SCRIPT), "--agent", "codex", "--event", "pre-tool-use", "--workspace", str(self.ws)],
            stdin=json.dumps({"tool_input": {"command": "pkill -f server"}}),
            env=falsey_env,
        )
        self.assertEqual(res_guard.returncode, 2)
        self.assertIn("pkill -f", res_guard.stderr)

        # Large (~300 KB) payloads must drain cleanly instead of triggering BrokenPipeError.
        large_payload = json.dumps({"tool_input": {"command": "echo " + ("x" * 300_000)}})
        with self.subTest(mode="large-payload-disable"):
            res_large_off = _run_strict_stdin(
                [sys.executable, str(HOOK_SCRIPT), "--agent", "claude", "--event", "pre-tool-use", "--workspace", str(self.ws)],
                stdin=large_payload,
                env={"RETICLE_DISABLE_HOOKS": "1"},
            )
            self.assertEqual(res_large_off, (0, "", ""))

        with self.subTest(mode="large-payload-guest"):
            res_large_guest = _run_strict_stdin(
                [sys.executable, str(HOOK_SCRIPT), "--agent", "codex", "--event", "session-start", "--workspace", str(self.ws)],
                stdin=large_payload,
                env={"COUNCIL_GUEST": "1"},
            )
            self.assertEqual(res_large_guest, (0, "", ""))


if __name__ == "__main__":
    unittest.main()
