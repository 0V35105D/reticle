#!/usr/bin/env python3
"""Bundle integrity, token-budget, manifest, privacy, and HTML template checks for Reticle."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
EXPECTED_SKILLS = {
    "reticle-workflow": {"discover", "plan", "execute", "tdd", "debug-verify", "architecture"},
    "reticle-observer": {"observe"},
}
MAX_DESC_CHARS = 240
MAX_SKILL_LINES = 140
MAX_COMBINED_ALWAYS_ON_TOKENS = 2000

FORBIDDEN_PATTERNS = (
    ("local Linux path", re.compile(r"/home/[A-Za-z0-9._-]+")),
    ("local macOS path", re.compile(r"/Users/[A-Za-z0-9._-]+")),
    ("local Windows path", re.compile(r"C:\\\\Users\\\\")),
    ("vestigial superpowers boilerplate", re.compile(r"REQUIRED SUB-SKILL")),
    ("superpowers docs path", re.compile(r"docs/superpowers/")),
    ("personal gmail", re.compile(r"@gmail\.com", re.I)),
    ("API key prefix", re.compile(r"\b(sk-|gho_|fal_sk_)")),
)


YAML_INDICATOR_PREFIXES = ("[", "]", "{", "}", ",", "*", "&", "!", "|", ">", "%", "@", "`")
YAML_SIMPLE_ESCAPES = set('0abtnvfre "/\\N_LP\t')
YAML_HEX_ESCAPE_WIDTHS = {"x": 2, "u": 4, "U": 8}
HEX_DIGITS = set("0123456789abcdefABCDEF")


def _extract_markdown_links(text: str) -> list[str]:
    cleaned = re.sub(r"```.*?```", "", text, flags=re.S)
    cleaned = re.sub(r"`[^`]*`", "", cleaned)
    return re.findall(r"\[[^\]]*\]\(([^)]+)\)", cleaned)


def _validate_yaml_scalar(raw_val: str, context: str) -> None:
    assert raw_val, f"{context}: empty scalar"
    if raw_val[0] in ("'", '"'):
        quote = raw_val[0]
        assert len(raw_val) >= 2 and raw_val[-1] == quote, f"{context}: unmatched quote"
        inner = raw_val[1:-1]
        if quote == '"':
            i = 0
            while i < len(inner):
                ch = inner[i]
                if ch == "\\":
                    assert i + 1 < len(inner), f"{context}: trailing escape in quoted string"
                    esc = inner[i + 1]
                    if esc in YAML_HEX_ESCAPE_WIDTHS:
                        width = YAML_HEX_ESCAPE_WIDTHS[esc]
                        hex_part = inner[i + 2 : i + 2 + width]
                        assert len(hex_part) == width and all(c in HEX_DIGITS for c in hex_part), (
                            f"{context}: invalid \\{esc} escape in quoted string"
                        )
                        i += 2 + width
                        continue
                    assert esc in YAML_SIMPLE_ESCAPES, f"{context}: invalid escape \\{esc} in quoted string"
                    i += 2
                    continue
                assert ch != '"', f"{context}: unescaped inner double quote"
                i += 1
        else:
            i = 0
            while i < len(inner):
                if inner[i] == "'":
                    assert i + 1 < len(inner) and inner[i + 1] == "'", f"{context}: unescaped inner single quote"
                    i += 2
                    continue
                i += 1
        return
    assert "\t" not in raw_val, f"{context}: unquoted description contains tab"
    assert ": " not in raw_val, f"{context}: unquoted description contains ': '"
    assert not raw_val.endswith(":"), f"{context}: unquoted description ends with ':'"
    assert " #" not in raw_val, f"{context}: unquoted description contains ' #' comment delimiter"
    assert not raw_val.startswith(("#", "- ", "? ")) and raw_val not in ("-", "?"), (
        f"{context}: unquoted description starts with YAML indicator sequence"
    )
    assert not raw_val.startswith(YAML_INDICATOR_PREFIXES), (
        f"{context}: unquoted description starts with YAML indicator char"
    )


def _parse_frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    assert not text.startswith("\ufeff"), f"{path}: unexpected UTF-8 BOM"
    assert text.startswith("---\n"), f"{path}: missing opening ---"
    parts = text.split("---\n", 2)
    assert len(parts) >= 3, f"{path}: missing closing ---"
    fm: dict[str, str] = {}
    for line in parts[1].splitlines():
        if ":" in line and not line.startswith((" ", "\t")):
            k, v = line.split(":", 1)
            key = k.strip()
            raw_val = v.strip()
            if key == "description" and raw_val:
                _validate_yaml_scalar(raw_val, str(path))
            fm[key] = raw_val.strip('"').strip("'")
    return fm


class TestReticleBundle(unittest.TestCase):
    def test_expected_skill_roster_and_budgets(self) -> None:
        total_desc_chars = 0
        for plugin, expected in EXPECTED_SKILLS.items():
            skills_dir = REPO_ROOT / "plugins" / plugin / "skills"
            found = {p.parent.name for p in skills_dir.glob("*/SKILL.md")}
            self.assertEqual(found, expected, f"skill mismatch in {plugin}")
            for skill_name in sorted(found):
                sm = skills_dir / skill_name / "SKILL.md"
                txt = sm.read_text(encoding="utf-8")
                lines = txt.count("\n") + 1
                self.assertLessEqual(lines, MAX_SKILL_LINES, f"{sm} too long: {lines} lines")
                fm = _parse_frontmatter(sm)
                self.assertEqual(fm.get("name"), skill_name, f"{sm}: name != folder")
                desc = fm.get("description", "")
                self.assertTrue(desc, f"{sm}: empty description")
                self.assertLessEqual(len(desc), MAX_DESC_CHARS, f"{sm}: desc too long ({len(desc)} chars)")
                self.assertEqual(fm.get("license"), "MIT", f"{sm}: license must be MIT")
                total_desc_chars += len(skill_name) + len(desc) + 8

        est_tokens = total_desc_chars // 4
        self.assertLessEqual(
            est_tokens,
            MAX_COMBINED_ALWAYS_ON_TOKENS,
            f"combined always-on estimate {est_tokens} exceeds {MAX_COMBINED_ALWAYS_ON_TOKENS}",
        )

    def test_manifest_consistency_and_valid_json(self) -> None:
        json_files = sorted(REPO_ROOT.rglob("*.json"))
        self.assertGreaterEqual(len(json_files), 9)
        for jf in json_files:
            if ".git" in jf.parts or ("docs" in jf.parts and "research" in jf.parts):
                continue
            if "evals" in jf.parts and "results" in jf.parts:
                continue
            with self.subTest(file=str(jf.relative_to(REPO_ROOT))):
                json.loads(jf.read_text(encoding="utf-8"))

        mp = json.loads((REPO_ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        mp_plugins = {p["name"]: p for p in mp["plugins"]}
        self.assertEqual(set(mp_plugins.keys()), set(EXPECTED_SKILLS.keys()))

        for plugin, entry in mp_plugins.items():
            pdir = REPO_ROOT / "plugins" / plugin
            cc = json.loads((pdir / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
            cx = json.loads((pdir / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))
            ag = json.loads((pdir / "plugin.json").read_text(encoding="utf-8"))
            self.assertEqual(cc["name"], plugin)
            self.assertEqual(cx["name"], plugin)
            self.assertEqual(ag["name"], plugin)
            self.assertEqual(cc["version"], entry["version"])
            self.assertEqual(cx["version"], entry["version"])
            self.assertEqual(ag["version"], entry["version"])
            self.assertEqual(cc["license"], "MIT")
            self.assertEqual(cx["license"], "MIT")
            self.assertTrue((pdir / "assets" / "icon.png").is_file(), f"missing icon in {plugin}")

    def test_codex_manifest_hooks_cover_subagents(self) -> None:
        pdir = REPO_ROOT / "plugins" / "reticle-observer"
        cx = json.loads((pdir / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))
        hook_paths = cx["hooks"]
        # A manifest `hooks` entry replaces Codex's default hooks/hooks.json, so list it too.
        self.assertIn("./hooks/hooks.json", hook_paths)
        commands: dict[str, list[str]] = {}
        for rel in hook_paths:
            self.assertTrue(rel.startswith("./") and ".." not in rel, rel)
            hook_file = pdir / rel
            self.assertTrue(hook_file.is_file(), rel)
            for event, groups in json.loads(hook_file.read_text(encoding="utf-8"))["hooks"].items():
                for group in groups:
                    commands.setdefault(event, []).extend(h["command"] for h in group["hooks"])
        self.assertEqual(set(commands), {"SessionStart", "PreToolUse", "SubagentStart"})
        self.assertEqual(len(commands["SubagentStart"]), 1)
        self.assertIn("--event subagent-start", commands["SubagentStart"][0])

    def test_privacy_and_boilerplate_hygiene(self) -> None:
        targets: list[Path] = [
            REPO_ROOT / "README.md",
            REPO_ROOT / "LICENSE",
            REPO_ROOT / "evals" / "README.md",
        ]
        binary_suffixes = {".pyc", ".png", ".jpg", ".jpeg", ".webp", ".ico"}
        for sub in (".claude-plugin", "plugins"):
            targets.extend(
                p for p in (REPO_ROOT / sub).rglob("*")
                if p.is_file()
                and "__pycache__" not in p.parts
                and p.suffix.lower() not in binary_suffixes
                and not ("evals" in p.parts and "results" in p.parts)
            )

        for path in sorted(targets):
            text = path.read_text(encoding="utf-8")
            rel = path.relative_to(REPO_ROOT)
            for label, pat in FORBIDDEN_PATTERNS:
                with self.subTest(file=str(rel), check=label):
                    self.assertIsNone(pat.search(text), f"{rel} matched forbidden {label}")

    def test_html_plan_template_contract(self) -> None:
        tpl = REPO_ROOT / "plugins" / "reticle-workflow" / "skills" / "plan" / "references" / "html-plan-template.html"
        self.assertTrue(tpl.is_file())
        html = tpl.read_text(encoding="utf-8")
        self.assertIn("<!doctype html>", html.lower())
        self.assertNotRegex(html, r'<script[^>]+src=["\']https?://')
        self.assertNotRegex(html, r'<link[^>]+href=["\']https?://')
        self.assertIn('id="decisions"', html)
        self.assertIn('name="D1"', html)
        self.assertIn('name="D2"', html)
        self.assertIn("checked", html)
        self.assertIn(":has(input:checked)", html)
        self.assertIn("navigator.clipboard.writeText", html)
        self.assertIn("execCommand", html)
        self.assertIn("aria-pressed", html)

    def test_relative_markdown_links_resolve(self) -> None:
        md_files: list[Path] = [REPO_ROOT / "README.md", REPO_ROOT / "evals" / "README.md"]
        md_files.extend(
            p for p in (REPO_ROOT / "plugins").rglob("*.md")
            if not ("evals" in p.parts and "results" in p.parts)
        )
        skip_re = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:|#")
        for path in sorted(md_files):
            text = path.read_text(encoding="utf-8")
            for link in _extract_markdown_links(text):
                if skip_re.match(link):
                    continue
                target = link.split("#", 1)[0]
                if not target:
                    continue
                with self.subTest(file=str(path.relative_to(REPO_ROOT)), link=link):
                    self.assertTrue(
                        (path.parent / target).exists(),
                        f"{path.relative_to(REPO_ROOT)}: broken relative link {link}",
                    )

    def test_frontmatter_yaml_safety_rejects_invalid_scalars(self) -> None:
        invalid = (
            "Use when X #1 thing",
            "- foo",
            "? foo",
            "foo:",
            "# comment",
            '"a" b "c"',
            '"unterminated',
            "'unterminated",
            "foo: bar",
            "[list]",
            ",foo",
            "]foo",
            "}foo",
            "foo\tbar",
            "foo\t# bar",
            "foo:\tbar",
            "'it's bad'",
            '"bad\\',
            '"bad\\q"',
            '"bad\\u12"',
            '"bad\\xZZ"',
        )
        for sample in invalid:
            with self.subTest(invalid=sample):
                with self.assertRaises(AssertionError):
                    _validate_yaml_scalar(sample, "fixture")

        valid = (
            "Use when X.",
            '"Has: colon and # hash"',
            "'It''s fine'",
            '"Escaped \\"quote\\" inside"',
            '"ok \\n \\u0041 \\x41 \\\\"',
        )
        for sample in valid:
            with self.subTest(valid=sample):
                _validate_yaml_scalar(sample, "fixture")

    def test_execute_cross_model_reference_exists(self) -> None:
        skill = REPO_ROOT / "plugins" / "reticle-workflow" / "skills" / "execute" / "SKILL.md"
        targets = {
            link.strip().split()[0].split("#", 1)[0]
            for link in _extract_markdown_links(skill.read_text(encoding="utf-8"))
            if link.strip()
        }
        self.assertIn("references/cross-model-review.md", targets)
        ref = REPO_ROOT / "plugins" / "reticle-workflow" / "skills" / "execute" / "references" / "cross-model-review.md"
        self.assertTrue(ref.is_file(), f"missing reference: {ref}")
        text = ref.read_text(encoding="utf-8")
        for term in ("claude", "codex", "agy", "Antigravity", "--disallowedTools", "write_file(*)", "mcp(*)", "APPROVED", "REVISE", "BLOCKED", "realpath"):
            with self.subTest(term=term):
                self.assertIn(term, text)

    def test_live_env_and_wave_preflight_guidance(self) -> None:
        skills = REPO_ROOT / "plugins" / "reticle-workflow" / "skills"
        execute = (skills / "execute" / "SKILL.md").read_text(encoding="utf-8")
        debug = (skills / "debug-verify" / "SKILL.md").read_text(encoding="utf-8")

        def line_starting(text: str, prefix: str) -> str:
            matches = [line for line in text.splitlines() if line.strip().startswith(prefix)]
            self.assertEqual(len(matches), 1, f"expected exactly one line starting with {prefix!r}")
            return matches[0]

        contracts = (
            (
                "execute preflight",
                line_starting(execute, "6. **Live-env & subagent-wave preflight:**"),
                ("opening subagent wave", "live-environment", "git remotes/auth", "clean base commit", "locks", "GPU/VRAM", "ports", "updaters", "non-interactive `sudo`/secret", "provider/quota headroom", "stop and surface"),
            ),
            (
                "execute dispatch reminder",
                line_starting(execute, "- Independent multi-task plans:"),
                ("preflight", "before dispatching the opening wave"),
            ),
            (
                "debug-verify launch preconditions",
                line_starting(debug, "8. **Check launch preconditions & measure stalls.**"),
                ("live-env", "git remotes/auth", "GPU", "port", "DB locks", "running updaters", "non-interactive `sudo`/credential readiness", "session lock/login state", "sample CPU and I/O deltas twice", "never kill an updater mid-flight", "re-check build ID"),
            ),
        )
        for name, line, terms in contracts:
            for term in terms:
                with self.subTest(contract=name, term=term):
                    self.assertIn(term, line)


if __name__ == "__main__":
    unittest.main()
