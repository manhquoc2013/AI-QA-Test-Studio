"""Headless ``campaign run`` command (M-026 / F-089, design D-1..D-4).

``qa-studio campaign run --project <id> --campaign <id> [--max-parallel N] [--json]``
runs one designed campaign offline through the existing :class:`RunnerHealer`,
reads the authoritative status from :class:`CampaignService`, writes the campaign
report through ``campaign_report.write`` and prints exactly one masked JSON object
on stdout.

Exit codes: ``0`` iff verdict is ``PASS``, ``1`` for every other verdict, ``2`` for
a usage/config error (no case runs, no report written). Every stdout byte passes
through :func:`SecretMasker.mask_value`; no traceback ever reaches the console.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Sequence

from app.evidence.store import EvidenceStore
from app.security.secret_masker import mask, mask_value

DEFAULT_MAX_PARALLEL = 4
MIN_MAX_PARALLEL = 1
MAX_MAX_PARALLEL = 16
_DECIMAL_RE = re.compile(r"^[+-]?\d+$")
_USAGE = (
    "qa-studio campaign run --project <project_id> --campaign <campaign_id>"
    " [--max-parallel N] [--json]"
)
_EVIDENCE_ENV_ROOTS = ("AI_QA_EVIDENCE_ROOT", "QA_EVIDENCE_ROOT")


class CliError(Exception):
    """A refused invocation; carries the stable error code emitted in the JSON."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


class _Parser(argparse.ArgumentParser):
    """argparse that raises instead of printing usage and exiting (D-1).

    Keeping usage text off stdout preserves the "stdout is always one JSON object"
    contract for machine readers, including missing-argument errors.
    """

    def error(self, message: str) -> None:  # type: ignore[override]
        raise CliError("usage_error", message)


def _build_parser() -> _Parser:
    parser = _Parser(prog="qa-studio", add_help=False)
    commands = parser.add_subparsers(dest="command", parser_class=_Parser)
    campaign = commands.add_parser("campaign", add_help=False)
    actions = campaign.add_subparsers(dest="action", parser_class=_Parser)
    run = actions.add_parser("run", add_help=False)
    run.add_argument("--project", required=True)
    run.add_argument("--campaign", required=True)
    run.add_argument("--max-parallel", dest="max_parallel", default=None)
    run.add_argument("--json", dest="as_json", action="store_true")
    return parser


def _parse_max_parallel(raw: str | None) -> int:
    if raw is None:
        return DEFAULT_MAX_PARALLEL
    text = raw.strip() if isinstance(raw, str) else ""
    if not _DECIMAL_RE.match(text):
        raise CliError(
            "invalid_max_parallel",
            f"--max-parallel must be a base-10 integer in 1..16, got {raw!r}",
        )
    value = int(text, 10)
    if value < MIN_MAX_PARALLEL or value > MAX_MAX_PARALLEL:
        raise CliError(
            "invalid_max_parallel",
            f"--max-parallel must be within 1..16, got {value}",
        )
    return value


def _parse_args(argv: Sequence[str]) -> tuple[str, str, int]:
    parser = _build_parser()
    args = parser.parse_args(list(argv))
    if args.command != "campaign" or getattr(args, "action", None) != "run":
        raise CliError("usage_error", f"usage: {_USAGE}")
    project_id = args.project
    campaign_id = args.campaign
    if not isinstance(project_id, str) or not project_id.strip():
        raise CliError("usage_error", "--project must be a non-empty id")
    if not isinstance(campaign_id, str) or not campaign_id.strip():
        raise CliError("usage_error", "--campaign must be a non-empty id")
    return project_id, campaign_id, _parse_max_parallel(args.max_parallel)


def _database_path() -> Path:
    # Same resolution the server uses: QA_DB_PATH else ~/.ai-qa-test-studio/studio.db.
    from app.api.server import default_db_path

    return default_db_path()


def _runner_binary() -> Path:
    raw = os.environ.get("QA_RUNNER_MCP_BIN")
    if raw is None or not raw.strip():
        raise CliError("config_error", "QA_RUNNER_MCP_BIN is required")
    binary = Path(raw)
    if not binary.is_absolute():
        raise CliError("config_error", f"QA_RUNNER_MCP_BIN must be an absolute path: {raw}")
    if not binary.is_file():
        raise CliError(
            "config_error", f"QA_RUNNER_MCP_BIN does not name an existing file: {raw}"
        )
    return binary


def _evidence_root() -> Path:
    for name in _EVIDENCE_ENV_ROOTS:
        if name in os.environ:
            value = os.environ[name]
            if not value.strip():
                raise CliError("config_error", f"{name} is set but blank")
            return Path(value).expanduser()
    return Path.home() / ".ai-qa-test-studio" / "evidence"


def _build_summary(
    repo: Any, project_id: str, campaign_id: str, status: dict[str, Any]
) -> dict[str, Any]:
    """The authoritative report summary (design D-3), coherent with stdout."""
    case_ids = repo.list_campaign_case_ids(campaign_id)
    latest: dict[str, dict[str, Any]] = {}
    for run in repo.list_campaign_runs(project_id, campaign_id):
        latest[run["case_id"]] = run
    counts = status["counts"]
    summary_counts = {
        "total": len(case_ids),
        "passed": counts["pass"],
        "failed": counts["fail"],
        "unknown": (
            counts["blocked"]
            + counts["indeterminate"]
            + counts["unknown"]
            + counts["missing"]
        ),
        "skipped": 0,
    }
    cases: list[dict[str, Any]] = []
    for case_id in case_ids:
        run = latest.get(case_id)
        if run is None:
            cases.append(
                {
                    "case_id": case_id,
                    "run_id": None,
                    "status": "MISSING",
                    "duration_ms": 0,
                    "evidence_dir": None,
                }
            )
            continue
        cases.append(
            {
                "case_id": case_id,
                "run_id": run.get("run_id"),
                "status": run.get("verdict") or "UNKNOWN",
                "duration_ms": run.get("duration_ms") or 0,
                "evidence_dir": run.get("evidence_dir"),
            }
        )
    campaign = status.get("campaign") or {}
    return {
        "started_at": campaign.get("started_at"),
        "finished_at": campaign.get("ended_at"),
        "counts": summary_counts,
        "cases": cases,
    }


def _write_report(
    campaign_report: Any,
    store: EvidenceStore,
    project_id: str,
    campaign_id: str,
    summary: dict[str, Any],
) -> dict[str, Any]:
    """Write the report; a write failure becomes ``evidence.report_error`` only."""
    try:
        html_path = campaign_report.write(
            store.root,
            project_id=project_id,
            campaign_id=campaign_id,
            summary=summary,
        )
        target = Path(html_path).resolve()
        return {
            "report_html": str(target),
            "report_summary": str(target.parent / "campaign-summary.json"),
        }
    except Exception as exc:  # noqa: BLE001 - a report failure is evidence, never a gate
        return {
            "report_html": None,
            "report_summary": None,
            "report_error": mask(f"{type(exc).__name__}: {exc}")[:300],
        }


def _run(project_id: str, campaign_id: str, max_parallel: int) -> dict[str, Any]:
    from app.agents.runner_healer import RunnerHealer
    from app.campaigns.service import CampaignService
    from app.evidence import campaign_report
    from app.evidence.video import EVIDENCE_SETTING_KEYS
    from app.repository.repository import Repository
    from app.settings.registry import RegistryCatalog
    from app.settings.store import SettingsStore
    from app.storage import initialize_schema, open_connection
    from app.storage.migrations import migrate

    db_path = _database_path()
    binary = _runner_binary()
    evidence_root = _evidence_root()
    if not db_path.is_file():
        raise CliError("config_error", f"database file not found: {db_path}")

    conn = open_connection(db_path)
    repo = Repository(conn)
    try:
        initialize_schema(conn)
        migrate(conn)
        project = repo.get_project(project_id)
        if not project:
            raise CliError("project_not_found", f"unknown project_id {project_id!r}")
        has_campaigns = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='campaigns'"
        ).fetchone()
        if has_campaigns is None:
            raise CliError(
                "campaign_not_found", f"unknown campaign_id {campaign_id!r}"
            )
        try:
            repo.get_campaign(project_id, campaign_id)
        except KeyError as exc:
            raise CliError(
                "campaign_not_found",
                f"unknown campaign_id {campaign_id!r} for project {project_id!r}",
            ) from exc

        store = EvidenceStore(evidence_root)
        settings = SettingsStore(repo, RegistryCatalog(EVIDENCE_SETTING_KEYS))
        healer = RunnerHealer(
            repo,
            store,
            runner_binary=binary,
            workspace_root=project.get("workspace_path") or None,
            max_parallel=max_parallel,
            settings=settings,
        )
        try:
            healer.run_campaign(campaign_id, max_parallel=max_parallel)
        except ValueError as exc:
            raise CliError(
                "config_error", mask(f"{type(exc).__name__}: {exc}")[:300]
            ) from exc

        service = CampaignService(repo, evidence_root=store.root, settings=settings)
        status = service.status(campaign_id)
        counts = dict(status["counts"])
        verdict = status["verdict"]
        summary = _build_summary(repo, project_id, campaign_id, status)
        # M-030 / F-100: compute + upsert the deterministic scorecard and carry
        # its block into the campaign report (existing summary fields untouched).
        from app.campaigns.scorecard import compute_scorecard, store_scorecard

        scorecard_summary = compute_scorecard(conn, campaign_id)
        stored_scorecard = store_scorecard(repo, campaign_id, scorecard_summary)
        summary["scorecard"] = scorecard_summary
        evidence = _write_report(campaign_report, store, project_id, campaign_id, summary)
        return {
            "counts": counts,
            "verdict": verdict,
            "evidence": evidence,
            "scorecard": stored_scorecard,
        }
    finally:
        repo.close()
        conn.close()


def _emit(payload: dict[str, Any]) -> None:
    """The single stdout choke point: mask recursively, then one JSON write."""
    masked = mask_value(payload)
    try:
        sys.stdout.write(json.dumps(masked, ensure_ascii=False) + "\n")
    except UnicodeEncodeError:
        # A non-UTF-8 stdout pipe (e.g. cp1252 on Windows) still gets valid JSON.
        sys.stdout.write(json.dumps(masked, ensure_ascii=True) + "\n")


def _exit_code(verdict: Any) -> int:
    return 0 if verdict == "PASS" else 1


def main(argv: list[str] | None = None) -> int:
    try:
        project_id, campaign_id, max_parallel = _parse_args(
            sys.argv[1:] if argv is None else argv
        )
        payload = _run(project_id, campaign_id, max_parallel)
        _emit(payload)
        return _exit_code(payload.get("verdict"))
    except CliError as exc:
        _emit({"error": {"code": exc.code, "message": exc.message}})
        return 2
    except Exception as exc:  # noqa: BLE001 - contract: never a traceback on stdout
        _emit(
            {
                "error": {
                    "code": "run_error",
                    "message": mask(f"{type(exc).__name__}: {exc}")[:300],
                }
            }
        )
        return 2
