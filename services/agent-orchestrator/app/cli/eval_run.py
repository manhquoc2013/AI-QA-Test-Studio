"""Headless ``eval run`` command (M-030 / F-099, AC-1..AC-4).

``qa-studio eval run --suite <suite> --variant <variant> [--json]`` loads the
static JSON fixture suite, scores it offline (0 network, 0 LLM), persists one
``eval_scorecards`` row and exits 0 above the threshold gate, 1 below it, 2 on a
typed error. ``QA_EVAL_FIXTURES_DIR`` is the CLI-only fixture root override.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Sequence

from app.cli.campaign_run import CliError, _emit, _Parser
from app.security.secret_masker import mask

_USAGE = "qa-studio eval run --suite <suite> --variant <variant> [--json]"

#: CLI-only fixture root override (never taken from an HTTP request).
FIXTURES_DIR_ENV = "QA_EVAL_FIXTURES_DIR"


def _build_parser() -> _Parser:
    parser = _Parser(prog="qa-studio", add_help=False)
    commands = parser.add_subparsers(dest="command", parser_class=_Parser)
    eval_cmd = commands.add_parser("eval", add_help=False)
    actions = eval_cmd.add_subparsers(dest="action", parser_class=_Parser)
    run = actions.add_parser("run", add_help=False)
    run.add_argument("--suite", required=True)
    run.add_argument("--variant", default="baseline")
    run.add_argument("--json", dest="as_json", action="store_true")
    return parser


def _parse_args(argv: Sequence[str]) -> tuple[str, str, bool]:
    args_list = list(argv)
    if args_list and args_list[0] == "eval":
        args_list = args_list[1:]
    parser = _build_parser()
    if args_list and args_list[0] != "eval":
        args_list = ["eval", *args_list]
    args = parser.parse_args(args_list)
    if args.command != "eval" or getattr(args, "action", None) != "run":
        raise CliError("usage_error", f"usage: {_USAGE}")
    suite = args.suite
    variant = args.variant
    if not isinstance(suite, str) or not suite.strip():
        raise CliError("usage_error", "--suite must be a non-empty suite name")
    if not isinstance(variant, str) or not variant.strip():
        raise CliError("usage_error", "--variant must be a non-empty label")
    return suite.strip(), variant.strip(), bool(args.as_json)


def _database_path() -> Path:
    from app.api.server import default_db_path

    return default_db_path()


def _fixtures_root() -> Path | None:
    configured = os.environ.get(FIXTURES_DIR_ENV)
    if configured and configured.strip():
        return Path(configured.strip())
    return None


def _run(suite: str, variant: str) -> dict[str, Any]:
    from app.evaluation import run_eval, store_scorecard
    from app.repository.repository import Repository
    from app.storage import initialize_schema, open_connection
    from app.storage.migrations import migrate

    db_path = _database_path()
    if not db_path.is_file():
        raise CliError("config_error", f"database file not found: {db_path}")
    conn = open_connection(db_path)
    repo = Repository(conn)
    try:
        initialize_schema(conn)
        migrate(conn)
        result = run_eval(suite, variant=variant, fixtures_root=_fixtures_root())
        store_scorecard(repo, result["scorecard"])
        return {
            "scorecard": result["public"],
            "gate": result["gate"],
        }
    finally:
        repo.close()
        conn.close()


def main(argv: list[str] | None = None) -> int:
    as_json = True
    try:
        suite, variant, as_json = _parse_args(
            sys.argv[1:] if argv is None else argv
        )
        payload = _run(suite, variant)
        if as_json:
            _emit(payload)
        else:
            card = payload["scorecard"]
            sys.stdout.write(
                mask(
                    f"suite={card['suite']} variant={card['variant']} "
                    f"passed={card['passed']}/{card['total']} score={card['score']}"
                )
                + "\n"
            )
        return 0 if payload["gate"]["passed"] else 1
    except CliError as exc:
        if as_json:
            _emit({"error": {"code": exc.code, "message": mask(exc.message)[:300]}})
        else:
            sys.stdout.write(mask(f"error {exc.code}: {exc.message}") + "\n")
        return 2
    except Exception as exc:  # noqa: BLE001 - every failure is a typed, masked record
        code = getattr(exc, "code", None) or "eval_error"
        message = getattr(exc, "message", None) or f"{type(exc).__name__}: {exc}"
        if as_json:
            _emit({"error": {"code": code, "message": mask(str(message))[:300]}})
        else:
            sys.stdout.write(mask(f"error {code}: {message}") + "\n")
        return 2


if __name__ == "__main__":  # pragma: no cover - module entry
    raise SystemExit(main())


__all__ = ["FIXTURES_DIR_ENV", "main"]
