"""Static JSON fixture suite loader with a closed shape (F-099 AC-3, SEC-M030-03).

A suite is a JSON document ``{"suite": "<name>", "cases": [...]}``. A suite name
is validated against a strict allowlist regex and resolved only inside the
fixtures root — a caller-supplied ``fixtures_dir`` is never honoured over HTTP,
and a suite name can never walk the filesystem.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.evaluation.metrics import METRICS

#: Strict suite-name allowlist: lowercase slug, no dots, no separators.
SUITE_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")

#: Preferred baseline suite shipped under ``app/evaluation/fixtures``.
DEFAULT_SUITE = "agent-baseline"

#: Environment override used ONLY by the CLI (never read by an HTTP route).
FIXTURES_DIR_ENV = "QA_EVAL_FIXTURES_DIR"

_DEFAULT_FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


class FixtureError(Exception):
    """A typed fixture failure; ``code`` is the stable wire identifier."""

    def __init__(self, code: str, message: str, *, status: int = 422) -> None:
        self.code = code
        self.message = message
        self.status = status
        super().__init__(message)


@dataclass(frozen=True)
class Suite:
    name: str
    cases: tuple[dict[str, Any], ...]
    prompt_version: str | None = None
    model_key: str | None = None
    version: int = 1


def fixtures_root() -> Path:
    """The shipped fixture root; an explicit CLI env override is honoured."""
    configured = os.environ.get(FIXTURES_DIR_ENV)
    if configured and configured.strip():
        return Path(configured.strip())
    return _DEFAULT_FIXTURES_DIR


def resolve_suite_path(name: str, root: Path | None = None) -> Path:
    """Resolve one suite file inside the fixture root, or refuse typed."""
    if not isinstance(name, str) or not SUITE_NAME_RE.match(name):
        raise FixtureError(
            "suite_not_found",
            f"unknown fixture suite {name!r}: suite names are lowercase slugs",
            status=404,
        )
    base = (Path(root) if root is not None else fixtures_root()).resolve()
    candidate = (base / f"{name}.json").resolve()
    try:
        candidate.relative_to(base)
    except ValueError:
        raise FixtureError(
            "suite_not_found", f"unknown fixture suite {name!r}", status=404
        ) from None
    if not candidate.is_file():
        raise FixtureError(
            "suite_not_found",
            f"unknown fixture suite {name!r}: no fixture file {name}.json",
            status=404,
        )
    return candidate


def _validate_case(name: str, index: int, case: Any) -> dict[str, Any]:
    if not isinstance(case, dict):
        raise FixtureError(
            "fixture_invalid", f"invalid fixture suite {name!r}: case #{index} is not an object"
        )
    case_id = case.get("case_id")
    if not isinstance(case_id, str) or not case_id.strip():
        raise FixtureError(
            "fixture_invalid", f"invalid fixture suite {name!r}: case #{index} has no case_id"
        )
    if not isinstance(case.get("agent"), str) or not case["agent"].strip():
        raise FixtureError(
            "fixture_invalid",
            f"invalid fixture suite {name!r}: case {case_id!r} has no agent",
        )
    if "expected" not in case:
        raise FixtureError(
            "fixture_invalid",
            f"invalid fixture suite {name!r}: case {case_id!r} is missing expected",
        )
    if "metrics" in case:
        metrics = case["metrics"]
        if isinstance(metrics, str):
            metrics = [metrics]
        if not isinstance(metrics, list) or not metrics:
            raise FixtureError(
                "fixture_invalid",
                f"invalid fixture suite {name!r}: case {case_id!r} has empty metrics",
            )
        for metric in metrics:
            if metric not in METRICS:
                raise FixtureError(
                    "fixture_invalid",
                    f"invalid fixture suite {name!r}: case {case_id!r} uses unknown metric {metric!r}",
                )
            if metric == "json_fields" and not isinstance(case["expected"], dict):
                raise FixtureError(
                    "fixture_invalid",
                    f"invalid fixture suite {name!r}: case {case_id!r} json_fields needs an object expected",
                )
            if metric == "contains" and not isinstance(case["expected"], str):
                raise FixtureError(
                    "fixture_invalid",
                    f"invalid fixture suite {name!r}: case {case_id!r} contains needs a string expected",
                )
    return case


def load_suite(name: str, root: Path | None = None) -> Suite:
    """Load and validate one static JSON fixture suite."""
    path = resolve_suite_path(name, root)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise FixtureError(
            "fixture_invalid",
            f"invalid fixture suite {name!r}: fixture JSON is malformed ({type(exc).__name__})",
        ) from None
    if not isinstance(data, dict):
        raise FixtureError(
            "fixture_invalid", f"invalid fixture suite {name!r}: top level must be an object"
        )
    declared = data.get("suite")
    if declared is not None and declared != name:
        raise FixtureError(
            "fixture_invalid",
            f"invalid fixture suite {name!r}: fixture declares suite {declared!r}",
        )
    raw_cases = data.get("cases")
    if not isinstance(raw_cases, list) or not raw_cases:
        raise FixtureError(
            "fixture_invalid", f"invalid fixture suite {name!r}: cases must be a non-empty list"
        )
    cases = tuple(_validate_case(name, index, case) for index, case in enumerate(raw_cases))
    prompt_version = data.get("prompt_version")
    model_key = data.get("model_key")
    raw_version = data.get("version", 1)
    if isinstance(raw_version, bool) or not isinstance(raw_version, int) or raw_version < 1:
        raise FixtureError(
            "fixture_invalid",
            f"invalid fixture suite {name!r}: version must be a positive integer",
        )
    return Suite(
        name=name,
        cases=cases,
        prompt_version=prompt_version if isinstance(prompt_version, str) else None,
        model_key=model_key if isinstance(model_key, str) else None,
        version=raw_version,
    )


__all__ = [
    "DEFAULT_SUITE",
    "FIXTURES_DIR_ENV",
    "FixtureError",
    "METRICS",
    "SUITE_NAME_RE",
    "Suite",
    "fixtures_root",
    "load_suite",
    "resolve_suite_path",
]
