"""Headless ``maintenance prune`` command (M-031 / F-103, OD-2..OD-4).

``qa-studio maintenance prune (--dry-run | --apply) [--vacuum] [--json]``
reads the two ``storage.retention.*`` settings and prunes evidence bundles
through :func:`app.evidence.store.prune_evidence`. Exit codes: 0 success,
2 typed usage/config/IO error (never a traceback on stdout).
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Sequence

from app.cli.campaign_run import (
    CliError,
    _Parser,
    _database_path,
    _emit,
    _evidence_root,
)
from app.evidence.store import prune_evidence
from app.security.secret_masker import mask

_USAGE = "qa-studio maintenance prune (--dry-run | --apply) [--vacuum] [--json]"
DAYS_KEY = "storage.retention.days"
MAX_KEY = "storage.retention.max_bundles_per_project"


def _build_parser() -> _Parser:
    parser = _Parser(prog="qa-studio", add_help=False)
    commands = parser.add_subparsers(dest="command", parser_class=_Parser)
    maintenance = commands.add_parser("maintenance", add_help=False)
    actions = maintenance.add_subparsers(dest="action", parser_class=_Parser)
    prune = actions.add_parser("prune", add_help=False)
    prune.add_argument("--dry-run", dest="dry_run", action="store_true")
    prune.add_argument("--apply", dest="apply", action="store_true")
    prune.add_argument("--vacuum", dest="vacuum", action="store_true")
    prune.add_argument("--json", dest="as_json", action="store_true")
    return parser


def _parse_args(argv: Sequence[str]) -> tuple[bool, bool, bool]:
    args_list = list(argv)
    if not args_list or args_list[0] != "maintenance":
        args_list = ["maintenance", *args_list]
    args = _build_parser().parse_args(args_list)
    if getattr(args, "command", None) != "maintenance" or getattr(args, "action", None) != "prune":
        raise CliError("usage_error", f"usage: {_USAGE}")
    dry_run = bool(args.dry_run)
    apply = bool(args.apply)
    vacuum = bool(args.vacuum)
    if dry_run == apply:
        raise CliError(
            "usage_error",
            f"exactly one of --dry-run or --apply is required; usage: {_USAGE}",
        )
    if vacuum and not apply:
        raise CliError(
            "usage_error",
            f"--vacuum is only valid with --apply; usage: {_USAGE}",
        )
    return apply, vacuum, bool(args.as_json)


def _open_db(path: Path) -> Any:
    """Open the existing database; never creates, initializes or migrates it."""
    from app.storage.db import open_connection

    return open_connection(path)


def _read_threshold(conn: Any, key: str) -> int:
    from app.settings.registry import STORAGE_SETTING_KEYS, RegistryCatalog
    from app.settings.resolve import resolve

    catalog = RegistryCatalog(list(STORAGE_SETTING_KEYS))
    try:
        resolved = resolve(catalog, conn, key, "global", "")
    except Exception as exc:  # unreadable settings row refuses the run up front
        raise CliError("config_error", f"{key} could not be resolved: {type(exc).__name__}") from None
    value = resolved.value
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise CliError(
            "config_error",
            f"{key} must be an integer >= 0, got {value!r}",
        )
    return int(value)


def _run(apply: bool, vacuum: bool) -> dict[str, Any]:
    db_path = _database_path()
    if not db_path.is_file():
        raise CliError("config_error", "database file is missing (QA_DB_PATH)")
    evidence_root = _evidence_root()
    conn = _open_db(db_path)
    try:
        days = _read_threshold(conn, DAYS_KEY)
        max_bundles = _read_threshold(conn, MAX_KEY)
        result = prune_evidence(
            conn,
            evidence_root,
            days=days,
            max_bundles_per_project=max_bundles,
            apply=apply,
        )
        if apply and vacuum:
            conn.execute("VACUUM")
            conn.execute("ANALYZE")
    finally:
        conn.close()
    return {
        "mode": "apply" if apply else "dry-run",
        "days": days,
        "max_bundles_per_project": max_bundles,
        "candidates": result["candidates"],
        "deleted": int(result["deleted"]),
        "bytes_freed": int(result["bytes_freed"]),
        "skipped": result["skipped"],
    }


def _human(payload: dict[str, Any]) -> str:
    lines = [
        f"prune {payload['mode']}: days={payload['days']} "
        f"max_bundles_per_project={payload['max_bundles_per_project']} "
        f"candidates={len(payload['candidates'])} deleted={payload['deleted']} "
        f"bytes_freed={payload['bytes_freed']} skipped={len(payload['skipped'])}",
    ]
    for item in payload["candidates"]:
        lines.append(
            f"  candidate {item['project_id']}/{item['run_id']} ({item['bytes']} bytes)"
        )
    for item in payload["skipped"]:
        lines.append(
            f"  skipped {item['project_id']}/{item['run_id']}: {item['reason']}"
        )
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    try:
        apply, vacuum, as_json = _parse_args(sys.argv[1:] if argv is None else argv)
        payload = _run(apply, vacuum)
        if as_json:
            _emit(payload)
        else:
            sys.stdout.write(mask(_human(payload)) + "\n")
        return 0
    except CliError as exc:
        _emit({"error": {"code": exc.code, "message": exc.message}})
        return 2
    except Exception as exc:  # noqa: BLE001 - contract: never a traceback on stdout
        _emit(
            {
                "error": {
                    "code": "maintenance_error",
                    "message": mask(f"{type(exc).__name__}: {exc}")[:300],
                }
            }
        )
        return 2


if __name__ == "__main__":  # pragma: no cover - module entry
    raise SystemExit(main())


__all__ = ["DAYS_KEY", "MAX_KEY", "main"]
