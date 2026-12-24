#!/usr/bin/env python3
"""reticle_obs.py — Local observation log CLI for reticle-observer.

Python 3 standard library only. Compatible with the observation-log/NNNN-slug.md
frontmatter layout (19 fields, archive/.id-floor, archive/.id-claims/,
last-review-date.txt, and sibling skill-updates/).

Global flags (--workspace PATH, --json) are accepted in any position.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

FIELD_ORDER: tuple[str, ...] = (
    "id",
    "title",
    "status",
    "type",
    "skill",
    "proposes_skill",
    "target_file",
    "siblings_checked",
    "area",
    "date",
    "session_context",
    "parked_until",
    "resolved",
    "resolution",
    "reference",
    "commands_verified",
    "next_actor",
    "use_evidence",
    "escalated",
)

LIST_FIELDS: frozenset[str] = frozenset(
    {"skill", "proposes_skill", "target_file", "use_evidence", "escalated"}
)
BLOCK_LIST_FIELDS: frozenset[str] = frozenset({"use_evidence", "escalated"})
VALID_STATUSES: frozenset[str] = frozenset(
    {"open", "parked", "actioned", "declined", "superseded"}
)
ARCHIVABLE_STATUSES: frozenset[str] = frozenset({"actioned", "declined", "superseded"})
VALID_TYPES: frozenset[str] = frozenset({"open-source", "internal"})
REQUIRED_FIELDS: tuple[str, ...] = ("id", "title", "status", "siblings_checked")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PREFIX_ID_RE = re.compile(r"^(\d+)")
KEY_VAL_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*):(.*)$")
DEFAULT_CONFIG: dict[str, Any] = {
    "guards": {"fullscreenCapture": False},
    "reviewIntervalDays": 7,
}


def resolve_workspace(explicit: str | None = None) -> Path:
    """Resolve workspace root: --workspace > RETICLE_WORKSPACE > ~/.claude > ~/.reticle."""
    if explicit:
        return Path(explicit).expanduser().resolve()
    env = os.environ.get("RETICLE_WORKSPACE", "").strip()
    if env:
        return Path(env).expanduser().resolve()
    claude_dir = Path.home() / ".claude"
    if (claude_dir / "skill-observations").is_dir():
        return claude_dir.resolve()
    return (Path.home() / ".reticle").resolve()


def obs_paths(workspace: Path) -> dict[str, Path]:
    base = workspace / "skill-observations"
    log_dir = base / "observation-log"
    archive_dir = log_dir / "archive"
    return {
        "workspace": workspace,
        "base": base,
        "log": log_dir,
        "archive": archive_dir,
        "floor": archive_dir / ".id-floor",
        "claims": archive_dir / ".id-claims",
        "last_review": base / "last-review-date.txt",
        "config": base / "reticle-observer.json",
        "staged": workspace / "skill-updates",
    }


def load_config(workspace: Path) -> tuple[dict[str, Any], str | None]:
    """Load optional reticle-observer.json; return (config, error_or_none)."""
    cfg: dict[str, Any] = {
        "guards": {"fullscreenCapture": False},
        "reviewIntervalDays": 7,
    }
    cfg_path = obs_paths(workspace)["config"]
    if not cfg_path.exists():
        return cfg, None
    try:
        raw = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        return cfg, f"invalid JSON in {cfg_path}: {exc}"
    if not isinstance(raw, dict):
        return cfg, f"config in {cfg_path} must be a JSON object"
    guards = raw.get("guards")
    if isinstance(guards, dict) and isinstance(guards.get("fullscreenCapture"), bool):
        cfg["guards"]["fullscreenCapture"] = guards["fullscreenCapture"]
    interval = raw.get("reviewIntervalDays")
    if isinstance(interval, int) and not isinstance(interval, bool) and interval >= 1:
        cfg["reviewIntervalDays"] = interval
    return cfg, None


def normalize_skill(name: str) -> str:
    """Normalize plugin:skill and bare skill names to lowercase bare name."""
    s = name.strip().strip('"').strip("'").lower()
    if ":" in s:
        s = s.rsplit(":", 1)[1]
    return s


def _strip_inline_comment(val: str) -> str:
    """Strip unquoted YAML inline comments (` # ...`)."""
    in_single = False
    in_double = False
    escaped = False
    for i, ch in enumerate(val):
        if escaped:
            escaped = False
            continue
        if in_double:
            if ch == "\\":
                escaped = True
            elif ch == '"':
                in_double = False
        elif in_single:
            if ch == "'":
                in_single = False
        else:
            if ch == '"':
                in_double = True
            elif ch == "'":
                in_single = True
            elif ch == "#" and (i == 0 or val[i - 1].isspace()):
                return val[:i].rstrip()
    return val.rstrip()


def _unquote(val: str) -> str:
    s = val.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        inner = s[1:-1]
        out: list[str] = []
        i = 0
        while i < len(inner):
            ch = inner[i]
            if ch == "\\" and i + 1 < len(inner):
                nxt = inner[i + 1]
                if nxt == "n":
                    out.append("\n")
                elif nxt == "t":
                    out.append("\t")
                elif nxt in ('"', "\\"):
                    out.append(nxt)
                else:
                    out.append(ch + nxt)
                i += 2
            else:
                out.append(ch)
                i += 1
        return "".join(out)
    if len(s) >= 2 and s[0] == "'" and s[-1] == "'":
        return s[1:-1].replace("''", "'")
    return s


def _parse_inline_list(val: str) -> list[str]:
    inner = val.strip()[1:-1].strip()
    if not inner:
        return []
    items: list[str] = []
    buf: list[str] = []
    in_single = False
    in_double = False
    escaped = False
    for ch in inner:
        if escaped:
            buf.append(ch)
            escaped = False
            continue
        if in_double:
            buf.append(ch)
            if ch == "\\":
                escaped = True
            elif ch == '"':
                in_double = False
        elif in_single:
            buf.append(ch)
            if ch == "'":
                in_single = False
        else:
            if ch == '"':
                in_double = True
                buf.append(ch)
            elif ch == "'":
                in_single = True
                buf.append(ch)
            elif ch == ",":
                token = _unquote("".join(buf).strip())
                if token:
                    items.append(token)
                buf = []
            else:
                buf.append(ch)
    tail = _unquote("".join(buf).strip())
    if tail:
        items.append(tail)
    return items


def _yaml_quote(val: str) -> str:
    escaped = val.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{escaped}"'


def _format_inline_list(items: list[str]) -> str:
    if not items:
        return "[]"
    rendered: list[str] = []
    for item in items:
        if any(c in item for c in (":", ",", "[", "]", '"', "'", "#")) or item.strip() != item:
            rendered.append(_yaml_quote(item))
        else:
            rendered.append(item)
    return "[" + ", ".join(rendered) + "]"


def _format_field(key: str, val: Any) -> list[str]:
    if key == "id":
        return [f"id: {int(val)}"]
    if key in ("status", "type", "date", "resolved"):
        s = "" if val is None else str(val).strip()
        return [f"{key}: {s}" if s else f"{key}:"]
    if key in BLOCK_LIST_FIELDS:
        items = [str(x) for x in (val or [])]
        if not items:
            return [f"{key}:"]
        return [f"{key}:"] + [f"  - {item}" for item in items]
    if key in LIST_FIELDS:
        items = [str(x) for x in (val or [])]
        return [f"{key}: {_format_inline_list(items)}"]
    s = "" if val is None else str(val)
    if not s:
        return [f"{key}:"]
    if key == "next_actor" and re.fullmatch(r"[A-Za-z0-9_-]+", s):
        return [f"{key}: {s}"]
    return [f"{key}: {_yaml_quote(s)}"]


def parse_observation_text(text: str) -> tuple[dict[str, Any], list[str], str, str | None]:
    """Parse YAML frontmatter and body. Returns (fields, key_order, body, error)."""
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return {}, [], text, "missing opening frontmatter delimiter '---'"
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return {}, [], text, "missing closing frontmatter delimiter '---'"

    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :])
    fields: dict[str, Any] = {}
    order: list[str] = []
    current_list_key: str | None = None

    for raw_line in fm_lines:
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if raw_line.startswith((" ", "\t")) and stripped.startswith("- "):
            if current_list_key is not None:
                item_val = _unquote(stripped[2:].strip())
                if not isinstance(fields.get(current_list_key), list):
                    fields[current_list_key] = []
                fields[current_list_key].append(item_val)
            continue
        m = KEY_VAL_RE.match(raw_line)
        if not m:
            return {}, [], body, f"malformed frontmatter line: {raw_line!r}"
        key = m.group(1)
        val_raw = _strip_inline_comment(m.group(2)).strip()
        if key not in order:
            order.append(key)
        current_list_key = None

        if val_raw == "":
            fields[key] = [] if key in BLOCK_LIST_FIELDS else ""
            if key in BLOCK_LIST_FIELDS:
                current_list_key = key
        elif val_raw.startswith("[") and val_raw.endswith("]"):
            fields[key] = _parse_inline_list(val_raw)
        elif key == "id":
            try:
                fields[key] = int(_unquote(val_raw))
            except ValueError:
                return {}, [], body, f"invalid integer id: {val_raw!r}"
        else:
            unq = _unquote(val_raw)
            fields[key] = [unq] if key in LIST_FIELDS else unq

    return fields, order, body, None


def parse_observation(path: Path) -> dict[str, Any]:
    try:
        raw = path.read_text(encoding="utf-8")
    except Exception as exc:
        return {"path": str(path), "name": path.name, "fields": {}, "order": [], "body": "", "error": str(exc)}
    fields, order, body, err = parse_observation_text(raw)
    return {"path": str(path), "name": path.name, "fields": fields, "order": order, "body": body, "error": err}


def render_observation(fields: dict[str, Any], order: list[str], body: str) -> str:
    seen: list[str] = []
    for k in list(order) + list(FIELD_ORDER) + list(fields.keys()):
        if k in fields and k not in seen:
            seen.append(k)
    out = ["---"]
    for k in seen:
        out.extend(_format_field(k, fields[k]))
    out.append("---")
    if body:
        if not body.startswith("\n"):
            out.append("")
        out.append(body.rstrip("\n"))
    return "\n".join(out) + "\n"


def _atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def _parse_prefix_id(name: str) -> int | None:
    m = PREFIX_ID_RE.match(name)
    return int(m.group(1)) if m else None


def _read_floor(floor_path: Path) -> int:
    if not floor_path.is_file():
        return 0
    txt = floor_path.read_text(encoding="utf-8-sig", errors="replace")
    first = txt.splitlines()[0] if txt.splitlines() else ""
    digits = re.sub(r"[^0-9]", "", first)
    return int(digits) if digits else 0


def _list_md_files(directory: Path) -> list[Path]:
    if not directory.is_dir():
        return []
    return sorted(
        p for p in directory.iterdir()
        if p.is_file() and p.suffix == ".md" and PREFIX_ID_RE.match(p.name)
    )


def _list_claim_ids(claims_dir: Path) -> list[int]:
    if not claims_dir.is_dir():
        return []
    ids: list[int] = []
    for p in claims_dir.iterdir():
        if p.is_file():
            pid = _parse_prefix_id(p.name)
            if pid is not None:
                ids.append(pid)
    return ids


def highest_id(paths: dict[str, Path]) -> tuple[int, int]:
    """Return (max_id_including_floor_and_claims, floor)."""
    floor = _read_floor(paths["floor"])
    candidates = [floor]
    for p in _list_md_files(paths["log"]) + _list_md_files(paths["archive"]):
        pid = _parse_prefix_id(p.name)
        if pid is not None:
            candidates.append(pid)
    candidates.extend(_list_claim_ids(paths["claims"]))
    return max(candidates), floor


def _read_last_review(last_review_path: Path) -> str:
    if not last_review_path.is_file():
        return "never"
    txt = last_review_path.read_text(encoding="utf-8-sig", errors="replace").strip()
    return txt.splitlines()[0].strip() if txt else "never"


def _list_staged(staged_dir: Path) -> list[str]:
    if not staged_dir.is_dir():
        return []
    out: list[str] = []
    for p in sorted(staged_dir.iterdir()):
        if p.name.startswith(".") or p.name == "PENDING.md":
            continue
        out.append(p.name)
    return out


def _today_date(explicit: str | None = None) -> _dt.date:
    if explicit:
        return _dt.date.fromisoformat(explicit)
    return _dt.date.today()


def _parse_iso_date(val: str) -> _dt.date | None:
    if not ISO_DATE_RE.match(val):
        return None
    try:
        return _dt.date.fromisoformat(val)
    except ValueError:
        return None


def scan_summary(
    workspace: Path,
    *,
    include_archived: bool = False,
    today: _dt.date | None = None,
) -> dict[str, Any]:
    paths = obs_paths(workspace)
    cfg, cfg_err = load_config(workspace)
    today_dt = today or _dt.date.today()
    interval = int(cfg["reviewIntervalDays"])

    active_records = [parse_observation(p) for p in _list_md_files(paths["log"])]
    archived_records = [parse_observation(p) for p in _list_md_files(paths["archive"])] if include_archived else []

    counts: dict[str, int] = {s: 0 for s in ("open", "parked", "actioned", "declined", "superseded")}
    errors: list[str] = []
    if cfg_err:
        errors.append(cfg_err)

    entries: list[dict[str, Any]] = []
    for rec in active_records:
        if rec["error"]:
            errors.append(f"{rec['name']}: {rec['error']}")
            continue
        f = rec["fields"]
        status = str(f.get("status") or "open").strip().lower()
        if status not in VALID_STATUSES:
            status = "open"
        counts[status] += 1
        entries.append(
            {
                "id": f.get("id"),
                "name": rec["name"],
                "path": rec["path"],
                "archived": False,
                "status": status,
                "date": str(f.get("date") or ""),
                "title": str(f.get("title") or ""),
                "skill": list(f.get("skill") or []),
                "proposes_skill": list(f.get("proposes_skill") or []),
                "target_file": list(f.get("target_file") or []),
            }
        )

    for rec in archived_records:
        if rec["error"]:
            errors.append(f"archive/{rec['name']}: {rec['error']}")
            continue
        f = rec["fields"]
        status = str(f.get("status") or "actioned").strip().lower()
        entries.append(
            {
                "id": f.get("id"),
                "name": rec["name"],
                "path": rec["path"],
                "archived": True,
                "status": status,
                "date": str(f.get("date") or ""),
                "title": str(f.get("title") or ""),
                "skill": list(f.get("skill") or []),
                "proposes_skill": list(f.get("proposes_skill") or []),
                "target_file": list(f.get("target_file") or []),
            }
        )

    last_review = _read_last_review(paths["last_review"])
    last_dt = _parse_iso_date(last_review)
    review_due = False
    if counts["open"] > 0:
        if last_review == "never" or last_dt is None:
            review_due = True
        elif (today_dt - last_dt).days >= interval:
            review_due = True

    staged = _list_staged(paths["staged"])
    hi, floor = highest_id(paths)
    return {
        "workspace": str(workspace),
        "initialized": paths["log"].is_dir(),
        "counts": counts,
        "active_total": len(active_records),
        "archived_total": len(_list_md_files(paths["archive"])),
        "last_review": last_review,
        "review_interval_days": interval,
        "review_due": review_due,
        "staged": staged,
        "staged_count": len(staged),
        "floor": floor,
        "next_id": hi + 1,
        "entries": entries,
        "errors": errors,
    }


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if len(slug) > 48:
        slug = slug[:48].rstrip("-")
    return slug or "observation"


def _split_csv_list(values: list[str] | None) -> list[str]:
    out: list[str] = []
    for v in values or []:
        for part in v.split(","):
            s = part.strip()
            if s:
                out.append(s)
    return out


def archive_stale(workspace: Path, *, today: _dt.date | None = None) -> tuple[list[str], list[str]]:
    """Move resolved entries with resolved < today to archive/. Returns (moved, skipped)."""
    paths = obs_paths(workspace)
    today_dt = today or _dt.date.today()
    moved: list[str] = []
    skipped: list[str] = []
    if not paths["log"].is_dir():
        return moved, skipped
    paths["archive"].mkdir(parents=True, exist_ok=True)
    for p in _list_md_files(paths["log"]):
        rec = parse_observation(p)
        if rec["error"]:
            continue
        f = rec["fields"]
        status = str(f.get("status") or "").strip().lower()
        resolved_str = str(f.get("resolved") or "").strip()
        resolved_dt = _parse_iso_date(resolved_str)
        if status in ARCHIVABLE_STATUSES and resolved_dt is not None and resolved_dt < today_dt:
            dest = paths["archive"] / p.name
            if dest.exists():
                skipped.append(f"{p.name} (already exists in archive/)")
                continue
            shutil.move(str(p), str(dest))
            moved.append(str(dest))
    return moved, skipped


def _find_entry(paths: dict[str, Path], raw_id: str) -> Path | None:
    digits = re.sub(r"[^0-9]", "", raw_id)
    if not digits:
        return None
    target = int(digits)
    for directory in (paths["log"], paths["archive"]):
        for p in _list_md_files(directory):
            pid = _parse_prefix_id(p.name)
            if pid == target:
                return p
    return None


def _extract_global_flags(argv: list[str]) -> tuple[str | None, bool, list[str]]:
    """Extract --workspace and --json from any position (before `--`)."""
    workspace: str | None = None
    as_json = False
    rest: list[str] = []
    i = 0
    after_dd = False
    while i < len(argv):
        tok = argv[i]
        if after_dd:
            rest.append(tok)
            i += 1
            continue
        if tok == "--":
            after_dd = True
            rest.append(tok)
            i += 1
            continue
        if tok == "--json":
            as_json = True
            i += 1
            continue
        if tok == "--workspace":
            if i + 1 >= len(argv):
                raise SystemExit("error: --workspace requires a path")
            workspace = argv[i + 1]
            i += 2
            continue
        if tok.startswith("--workspace="):
            workspace = tok.split("=", 1)[1]
            i += 1
            continue
        rest.append(tok)
        i += 1
    return workspace, as_json, rest


def _cmd_scan(args: argparse.Namespace, workspace: Path, as_json: bool) -> int:
    paths = obs_paths(workspace)
    if args.entry is not None:
        hit = _find_entry(paths, args.entry)
        if hit is None:
            msg = f"observation {args.entry} not found in {workspace}"
            if as_json:
                print(json.dumps({"error": msg}, indent=2))
            else:
                print(msg, file=sys.stderr)
            return 1
        content = hit.read_text(encoding="utf-8")
        if as_json:
            rec = parse_observation(hit)
            print(json.dumps({"path": str(hit), "fields": rec["fields"], "content": content}, indent=2))
        else:
            sys.stdout.write(content)
            if not content.endswith("\n"):
                sys.stdout.write("\n")
        return 0

    summary = scan_summary(workspace, include_archived=args.include_archived)

    if args.skill:
        want = normalize_skill(args.skill)
        matched = [
            e for e in summary["entries"]
            if any(normalize_skill(s) == want for s in e["skill"])
        ]
        if as_json:
            out = dict(summary)
            out["filter_skill"] = args.skill
            out["entries"] = matched
            print(json.dumps(out, indent=2))
        else:
            if not matched:
                print(f"No observations matching skill '{args.skill}' in {workspace}")
            else:
                for e in matched:
                    arch = " [archived]" if e["archived"] else ""
                    print(f"#{int(e['id'] or 0):04d} [{e['status']}{arch}] {e['date']} {e['title']}")
        return 0

    if as_json:
        print(json.dumps(summary, indent=2))
        return 0

    script = Path(__file__).resolve()
    c = summary["counts"]
    due = " (review due)" if summary["review_due"] else ""
    staged_txt = f", {summary['staged_count']} staged" if summary["staged_count"] else ""
    if args.brief:
        lines = [
            f"reticle-observer: {c['open']} open, {c['parked']} parked, {c['actioned']} actioned (active), last review {summary['last_review']}{due}{staged_txt}, next id #{summary['next_id']:04d}."
        ]
        open_entries = [e for e in summary["entries"] if not e["archived"] and e["status"] == "open"]
        for e in open_entries[:5]:
            lines.append(f"  #{int(e['id'] or 0):04d} {e['date']} {e['title']}")
        if len(open_entries) > 5:
            lines.append(f"  ... +{len(open_entries) - 5} more open (run scan without --brief)")
        lines.append(f"Commands: python3 \"{script}\" scan --entry <id> | scan --skill <name> | new | set <id> | doctor")
        print("\n".join(lines[:5] if len(lines) > 5 else lines))
        return 0

    print(f"Workspace: {summary['workspace']}")
    print(
        f"Counts: open={c['open']} parked={c['parked']} actioned={c['actioned']} "
        f"declined={c['declined']} superseded={c['superseded']} archived={summary['archived_total']}"
    )
    print(f"Last review: {summary['last_review']}{due} | Staged: {summary['staged_count']} | Next ID: {summary['next_id']}")
    for e in summary["entries"]:
        arch = " [archived]" if e["archived"] else ""
        skills = ",".join(e["skill"])
        print(f"  #{int(e['id'] or 0):04d} [{e['status']}{arch}] {e['date']} ({skills or '-'}) {e['title']}")
    if summary["errors"]:
        print("Errors:")
        for err in summary["errors"]:
            print(f"  - {err}")
    return 0


def _cmd_new(args: argparse.Namespace, workspace: Path, as_json: bool) -> int:
    if args.type not in VALID_TYPES:
        print(f"error: --type must be one of {sorted(VALID_TYPES)}", file=sys.stderr)
        return 1
    today_dt = _today_date(args.date)
    today_str = today_dt.isoformat()
    paths = obs_paths(workspace)
    paths["log"].mkdir(parents=True, exist_ok=True)
    paths["archive"].mkdir(parents=True, exist_ok=True)
    paths["claims"].mkdir(parents=True, exist_ok=True)
    if not paths["last_review"].exists():
        _atomic_write_text(paths["last_review"], "never\n")

    moved, skipped = archive_stale(workspace, today=today_dt)
    hi, _ = highest_id(paths)
    candidate = hi + 1

    # Atomically claim a unique ID in archive/.id-claims/NNNN.
    while True:
        claim_path = paths["claims"] / f"{candidate:04d}"
        try:
            fd = os.open(str(claim_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
            os.close(fd)
            break
        except FileExistsError:
            candidate += 1

    slug = _slugify(args.title)
    target_path = paths["log"] / f"{candidate:04d}-{slug}.md"
    fields: dict[str, Any] = {
        "id": candidate,
        "title": args.title.strip(),
        "status": "open",
        "type": args.type,
        "skill": _split_csv_list(args.skill),
        "proposes_skill": _split_csv_list(args.proposes_skill),
        "target_file": _split_csv_list(args.target_file),
        "siblings_checked": args.siblings.strip() or "none",
        "area": args.area.strip(),
        "date": today_str,
        "session_context": args.context.strip(),
        "parked_until": "",
        "resolved": "",
        "resolution": "",
        "reference": args.reference.strip(),
        "commands_verified": args.commands_verified.strip() or "none",
        "next_actor": args.next_actor.strip(),
        "use_evidence": [],
        "escalated": [],
    }
    body = (
        f"**Issue:** {args.issue.strip()}\n\n"
        f"**Suggested improvement:** {args.improvement.strip()}\n\n"
        f"**Principle:** {args.principle.strip()}\n"
    )
    content = render_observation(fields, list(FIELD_ORDER), body)

    try:
        fd = os.open(str(target_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
    except Exception:
        # Remove empty claim only if file creation failed before writing.
        try:
            claim_path.unlink()
        except OSError:
            pass
        raise

    new_floor = max(_read_floor(paths["floor"]), candidate)
    _atomic_write_text(paths["floor"], f"{new_floor}\n")

    if as_json:
        print(
            json.dumps(
                {
                    "id": candidate,
                    "path": str(target_path),
                    "floor": new_floor,
                    "archived": moved,
                    "archive_skipped": skipped,
                },
                indent=2,
            )
        )
    else:
        print(str(target_path))
    return 0


def _cmd_set(args: argparse.Namespace, workspace: Path, as_json: bool) -> int:
    paths = obs_paths(workspace)
    hit = _find_entry(paths, args.entry_id)
    if hit is None:
        print(f"error: observation {args.entry_id} not found in {workspace}", file=sys.stderr)
        return 1
    rec = parse_observation(hit)
    if rec["error"]:
        print(f"error: cannot parse {hit}: {rec['error']}", file=sys.stderr)
        return 1
    fields = dict(rec["fields"])
    order = list(rec["order"])

    if args.status is not None:
        if args.status not in VALID_STATUSES:
            print(f"error: --status must be one of {sorted(VALID_STATUSES)}", file=sys.stderr)
            return 1
        fields["status"] = args.status
    if args.resolved is not None:
        if args.resolved and _parse_iso_date(args.resolved) is None:
            print(f"error: --resolved must be YYYY-MM-DD (got {args.resolved!r})", file=sys.stderr)
            return 1
        fields["resolved"] = args.resolved
    if args.resolution is not None:
        fields["resolution"] = args.resolution
    if args.parked_until is not None:
        fields["parked_until"] = args.parked_until
    if args.next_actor is not None:
        fields["next_actor"] = args.next_actor
    if args.add_evidence:
        ev = list(fields.get("use_evidence") or [])
        ev.extend(args.add_evidence)
        fields["use_evidence"] = ev
    if args.add_escalated:
        esc = list(fields.get("escalated") or [])
        esc.extend(args.add_escalated)
        fields["escalated"] = esc

    if fields.get("status") == "parked" and not str(fields.get("parked_until") or "").strip():
        print("error: status=parked requires a non-empty --parked-until condition", file=sys.stderr)
        return 1

    updated = render_observation(fields, order, rec["body"])
    _atomic_write_text(hit, updated)

    if as_json:
        print(json.dumps({"path": str(hit), "fields": fields}, indent=2))
    else:
        print(f"Updated {hit}")
    return 0


def _cmd_archive(args: argparse.Namespace, workspace: Path, as_json: bool) -> int:
    today_dt = _today_date(args.date)
    moved, skipped = archive_stale(workspace, today=today_dt)
    if as_json:
        print(json.dumps({"moved": moved, "skipped": skipped}, indent=2))
    else:
        print(f"Archived {len(moved)} observation(s).")
        for m in moved:
            print(f"  -> {m}")
        for s in skipped:
            print(f"  skipped: {s}")
    return 0


def _cmd_doctor(args: argparse.Namespace, workspace: Path, as_json: bool) -> int:
    paths = obs_paths(workspace)
    cfg, cfg_err = load_config(workspace)
    checks: list[dict[str, str]] = []
    has_error = False

    def add(name: str, status: str, detail: str) -> None:
        nonlocal has_error
        if status == "FAIL":
            has_error = True
        checks.append({"check": name, "status": status, "detail": detail})

    if paths["log"].is_dir():
        add("observation-log", "PASS", str(paths["log"]))
    else:
        add("observation-log", "FAIL", f"missing directory: {paths['log']}")

    if paths["archive"].is_dir():
        add("archive", "PASS", str(paths["archive"]))
    else:
        add("archive", "WARN", f"missing directory: {paths['archive']}")

    if cfg_err:
        add("config", "FAIL", cfg_err)
    else:
        fc = cfg["guards"]["fullscreenCapture"]
        add("config", "PASS", f"fullscreenCapture={fc}, reviewIntervalDays={cfg['reviewIntervalDays']}")

    if paths["last_review"].is_file():
        lr = _read_last_review(paths["last_review"])
        if lr == "never" or _parse_iso_date(lr) is not None:
            add("last-review-date", "PASS", lr)
        else:
            add("last-review-date", "FAIL", f"invalid date in {paths['last_review']}: {lr!r}")
    else:
        add("last-review-date", "WARN", f"missing {paths['last_review']} (treated as 'never')")

    floor = _read_floor(paths["floor"])
    file_ids: list[int] = []
    seen_ids: dict[int, str] = {}
    parse_errors: list[str] = []
    missing_fields: list[str] = []
    for label, directory in (("active", paths["log"]), ("archive", paths["archive"])):
        for p in _list_md_files(directory):
            pid = _parse_prefix_id(p.name)
            if pid is not None:
                file_ids.append(pid)
                if pid in seen_ids:
                    parse_errors.append(f"duplicate id {pid:04d}: {seen_ids[pid]} and {label}/{p.name}")
                else:
                    seen_ids[pid] = f"{label}/{p.name}"
            rec = parse_observation(p)
            if rec["error"]:
                parse_errors.append(f"{label}/{p.name}: {rec['error']}")
                continue
            f = rec["fields"]
            for req in REQUIRED_FIELDS:
                val = f.get(req)
                if val is None or (isinstance(val, str) and not val.strip()):
                    missing_fields.append(f"{label}/{p.name}: missing {req}")
            if f.get("status") not in VALID_STATUSES:
                missing_fields.append(f"{label}/{p.name}: invalid status {f.get('status')!r}")
            if f.get("status") == "parked" and not str(f.get("parked_until") or "").strip():
                missing_fields.append(f"{label}/{p.name}: parked without parked_until")

    claim_ids = _list_claim_ids(paths["claims"])
    max_file_id = max(file_ids) if file_ids else 0
    if floor >= max_file_id:
        add("id-floor", "PASS", f"floor={floor}, max_file_id={max_file_id}, claims={len(claim_ids)}")
    else:
        add("id-floor", "FAIL", f"floor={floor} is below max_file_id={max_file_id}")

    if parse_errors:
        add("frontmatter-parse", "FAIL", "; ".join(parse_errors[:5]))
    else:
        add("frontmatter-parse", "PASS", f"{len(file_ids)} file(s) parsed cleanly")

    if missing_fields:
        add("required-fields", "FAIL", "; ".join(missing_fields[:5]))
    else:
        add("required-fields", "PASS", "all required fields valid")

    if as_json:
        print(json.dumps({"workspace": str(workspace), "ok": not has_error, "checks": checks}, indent=2))
    else:
        for c in checks:
            print(f"[{c['status']}] {c['check']}: {c['detail']}")
    return 1 if has_error else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="reticle_obs.py",
        description="Manage reticle-observer skill observations (global --workspace and --json work in any position).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_scan = sub.add_parser("scan", help="Inspect observation counts, open items, or one entry.")
    p_scan.add_argument("--brief", action="store_true", help="Compact summary (<=5 lines).")
    p_scan.add_argument("--entry", help="Print full content of one observation by ID.")
    p_scan.add_argument("--skill", help="Filter observations matching a skill name (bare or plugin:skill).")
    p_scan.add_argument("--include-archived", action="store_true", help="Include archived entries.")

    p_new = sub.add_parser("new", help="Create a new observation with atomic ID claim.")
    p_new.add_argument("--title", required=True)
    p_new.add_argument("--issue", required=True)
    p_new.add_argument("--improvement", required=True)
    p_new.add_argument("--principle", required=True)
    p_new.add_argument("--skill", action="append", help="Target skill(s), comma-separated or repeatable.")
    p_new.add_argument("--proposes-skill", action="append", help="Proposed new skill(s).")
    p_new.add_argument("--target-file", action="append", help="Non-skill target file path(s).")
    p_new.add_argument("--area", default="")
    p_new.add_argument("--context", default="")
    p_new.add_argument("--siblings", default="none")
    p_new.add_argument("--commands-verified", default="none")
    p_new.add_argument("--type", default="open-source", choices=sorted(VALID_TYPES))
    p_new.add_argument("--reference", default="")
    p_new.add_argument("--next-actor", default="")
    p_new.add_argument("--date", default=None, help="Override date (YYYY-MM-DD).")

    p_set = sub.add_parser("set", help="Update selected frontmatter fields on an existing observation.")
    p_set.add_argument("entry_id", help="Observation ID (e.g. 19 or 0019).")
    p_set.add_argument("--status", default=None)
    p_set.add_argument("--resolved", default=None)
    p_set.add_argument("--resolution", default=None)
    p_set.add_argument("--parked-until", default=None)
    p_set.add_argument("--next-actor", default=None)
    p_set.add_argument("--add-evidence", action="append", default=None)
    p_set.add_argument("--add-escalated", action="append", default=None)

    p_arch = sub.add_parser("archive", help="Move stale resolved entries into archive/.")
    p_arch.add_argument("--date", default=None, help="Reference today date (YYYY-MM-DD).")

    sub.add_parser("doctor", help="Validate observation log layout, ID floor, config, and frontmatter.")
    return parser


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    ws_flag, as_json, cleaned = _extract_global_flags(raw_argv)
    workspace = resolve_workspace(ws_flag)
    parser = build_parser()
    args = parser.parse_args(cleaned)
    dispatch = {
        "scan": _cmd_scan,
        "new": _cmd_new,
        "set": _cmd_set,
        "archive": _cmd_archive,
        "doctor": _cmd_doctor,
    }
    return dispatch[args.command](args, workspace, as_json)


if __name__ == "__main__":
    raise SystemExit(main())
