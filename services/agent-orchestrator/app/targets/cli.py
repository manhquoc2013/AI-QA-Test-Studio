"""CLI over the target core (M-021 / F-074, AC-7): snapshot, act, profiles."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from app.targets.errors import TargetError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.targets.cli",
        description="Mobile & target adapter CLI (profiles, snapshot, act).",
    )
    parser.add_argument("--db", default=None, help="SQLite database path")
    sub = parser.add_subparsers(dest="command", required=True)

    profiles = sub.add_parser("profiles", help="list or create target profiles")
    profiles.add_argument("--project", required=True)
    profiles.add_argument("--kind", default=None, choices=("android", "ios", "desktop"))
    profiles.add_argument("--name", default=None)
    profiles.add_argument("--config", default="{}")

    snapshot = sub.add_parser("snapshot", help="capture a target snapshot")
    snapshot.add_argument("--project", required=True)
    snapshot.add_argument("--kind", default="web")
    snapshot.add_argument("--profile", default=None)
    snapshot.add_argument("--tree", default=None, help="fixture JSON file path")

    act = sub.add_parser("act", help="act on a snapshot ref")
    act.add_argument("--project", required=True)
    act.add_argument("--snapshot-id", required=True)
    act.add_argument("--ref", required=True)
    act.add_argument("--action", required=True, help="action JSON object")
    return parser


def _open(db_path: str | None) -> Any:
    from app.api.server import default_db_path
    from app.storage import initialize_schema, open_connection
    from app.storage.migrations import migrate

    path = Path(db_path).expanduser() if db_path else default_db_path()
    conn = open_connection(path)
    initialize_schema(conn)
    migrate(conn)
    return conn


def _core(conn: Any) -> Any:
    from app.targets.core import TargetCore

    return TargetCore(conn)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    conn = None
    try:
        conn = _open(args.db)
        core = _core(conn)
        if args.command == "profiles":
            if args.kind:
                config = json.loads(args.config)
                payload = core.create_profile(
                    args.project, args.kind, args.name, config
                )
            else:
                payload = {"profiles": core.list_profiles(args.project)}
        elif args.command == "snapshot":
            raw_tree: Any = None
            if args.tree:
                raw_tree = json.loads(Path(args.tree).read_text(encoding="utf-8"))
            payload = core.snapshot(
                args.project,
                target_kind=args.kind,
                profile_id=args.profile,
                raw_tree=raw_tree,
            )
        else:
            payload = core.act(
                args.snapshot_id,
                args.ref,
                json.loads(args.action),
                project_id=args.project,
            )
        print(json.dumps(payload, ensure_ascii=False))
        return 0
    except TargetError as exc:
        print(json.dumps({"error": exc.as_dict()}, ensure_ascii=False))
        return 2
    finally:
        if conn is not None:
            conn.close()


if __name__ == "__main__":  # pragma: no cover - module entry point
    sys.exit(main())
