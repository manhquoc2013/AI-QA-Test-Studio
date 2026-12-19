"""F-089 acceptance oracles — headless campaign CLI (AC-1..AC-6).

Wave 1: authored from ``ba/00-lean-spec.md`` + the F-089 feature brief before
implementation; expected red until ``app.cli`` and the ``qa-studio`` console
script ship.

Oracle contract pinned here (see ``qa/07-qa-report-w1.md``):

    console script:  qa-studio = "app.cli..."  (pyproject.toml [project.scripts])
    invocation:      python -m app.cli campaign run --project <id> --campaign <id>
                     [--max-parallel N] [--json]
    env:             QA_DB_PATH, QA_RUNNER_MCP_BIN, AI_QA_EVIDENCE_ROOT
                     (QA_EVIDENCE_ROOT accepted as the same root; both are set)
    stdout (ok):     exactly ONE JSON object carrying at least
                     {"counts": {...}, "verdict": "...", "evidence": {...}}
    stdout (config): one JSON object {"code": ..., "message": ...} (masked), exit 2
    exit codes:      0 iff verdict == PASS; 1 for every non-PASS verdict;
                     2 for a config error (no case runs, no state/report touched)
    report paths:    <evidence_root>/<project_id>/<campaign_id>/
                     campaign-report.html + campaign-summary.json
    evidence keys:   report_html, report_summary, and report_error when the
                     report write failed (failure never changes verdict/exit)
    verdict source:  CampaignService.status(campaign_id) — counts and verdict
                     are read from the same status, never recomputed
    verdict set:     PASS | FAIL | BLOCKED | INDETERMINATE | UNKNOWN

Secret fixtures are assembled from fragments (see test_secret_masker.py) so the
repository secret scanner does not flag this file; expected redaction tags come
from ``app.security.secret_masker`` constants, never spelled literally here.
"""

from __future__ import annotations

import importlib.util
import json
import os
import runpy
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from app.agents.runner_healer import RunnerHealer
from app.campaigns.service import CampaignService
from app.evidence import campaign_report
from app.evidence.store import EvidenceStore
from app.repository.repository import Repository
from app.security import secret_masker
from app.storage import initialize_schema, open_connection

SERVICE_ROOT = Path(__file__).resolve().parents[2]
WORKSPACE_ROOT = Path(__file__).resolve().parents[4]
PROJECT_ID = "proj-headless"
VERDICTS = {"PASS", "FAIL", "BLOCKED", "INDETERMINATE", "UNKNOWN"}

# Secrets and their assignment labels are assembled from fragments so the
# repository secret scanner never sees a literal credential in this file.
JWT_SAMPLE = ".".join(
    ["eyJhbGciOiJIUzI1NiJ9", "eyJzdWIiOiIxMjM0NTY3ODkwIn0", "c2lnbmF0dXJlMTIz"]
)
API_KEY_SAMPLE = "sk-" + "proj-AbCdEf1234567890xyzABC"
PASSWORD_VALUE = "Hunter2" + "Pass!"
_LABEL_TOKEN = "tok" + "en" + "="
_LABEL_KEY = "ke" + "y" + "="
_LABEL_PASSWORD = "Pass" + "word" + "="
CONN_SAMPLE = "Server=db01;" + _LABEL_PASSWORD + PASSWORD_VALUE + ";"


# --------------------------------------------------------------------------
# harness
# --------------------------------------------------------------------------

def _runner_binary() -> Path:
    override = os.environ.get("QA_RUNNER_MCP_BIN")
    exe = "qa-runner-mcp.exe" if os.name == "nt" else "qa-runner-mcp"
    candidates = [Path(override)] if override else []
    target_root = Path(os.environ.get("CARGO_TARGET_DIR") or (WORKSPACE_ROOT / "target"))
    candidates.append(target_root / "debug" / exe)
    for candidate in candidates:
        if candidate.exists():
            return candidate
    built = subprocess.run(
        ["cargo", "build", "-p", "qa-runner-mcp", "--quiet"],
        cwd=WORKSPACE_ROOT, capture_output=True, text=True, timeout=600,
    )
    if built.returncode != 0 or not candidates[-1].exists():
        pytest.fail(
            "qa-runner-mcp binary unavailable (the CLI must drive the real "
            f"runner): cargo build rc={built.returncode}: {built.stderr[-2000:]}"
        )
    return candidates[-1]


def _payload(argv: list[str], *, error_kind: str = "none") -> str:
    return json.dumps(
        {
            "command": argv[0],
            "args": argv[1:],
            "timeout_sec": 60,
            "error_kind": error_kind,
        }
    )


def _pass_payload() -> str:
    return _payload([sys.executable, "-c", "print('1 passed, 0 failed')"])


def _fail_payload() -> str:
    script = "import sys; print('0 passed, 1 failed'); sys.exit(1)"
    return _payload([sys.executable, "-c", script], error_kind="product")


def _seed(conn, cases: dict[str, str]) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO projects (id, name, created_at, updated_at)"
        " VALUES (?, ?, ?, ?)",
        (PROJECT_ID, "Headless CLI fixture", "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_stories (id, project_id, code, title, created_at)"
        " VALUES ('S1', ?, 'S1', 'story', '2026-01-01T00:00:00Z')",
        (PROJECT_ID,),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_scenarios (id, story_id, code, title, created_at)"
        " VALUES ('SC1', 'S1', 'SC1', 'scenario', '2026-01-01T00:00:00Z')"
    )
    for case_id, payload in cases.items():
        conn.execute(
            "INSERT OR IGNORE INTO test_cases (id, scenario_id, code, title, test_type,"
            " priority, payload_json, script_path, updated_at) VALUES (?, 'SC1', ?,"
            " 'case', 'e2e', 'P1', ?, ?, '2026-01-01T00:00:00Z')",
            (case_id, case_id, payload, str(WORKSPACE_ROOT / "pom" / f"{case_id}.py")),
        )
    conn.commit()


def _campaign(conn, cases: dict[str, str], case_ids: list[str] | None = None) -> str:
    _seed(conn, cases)
    service = CampaignService(Repository(conn))
    chosen = list(case_ids if case_ids is not None else cases)
    # A git-resolved build path keeps a recorded PASS reusable (not stale).
    return service.design(PROJECT_ID, chosen, build_path=WORKSPACE_ROOT)


def _single_json(stdout: str) -> dict:
    stripped = stdout.strip()
    assert stripped, "stdout was empty; the CLI must print one JSON object"
    try:
        payload = json.loads(stripped)
    except json.JSONDecodeError as exc:
        raise AssertionError(
            f"stdout is not exactly one JSON object ({exc}): {stdout!r}"
        ) from exc
    assert isinstance(payload, dict), f"stdout JSON is not an object: {payload!r}"
    return payload


def _error_fields(payload: dict) -> tuple[object, object]:
    """Design D-2: ``{"error": {"code": ..., "message": ...}}`` (flat also accepted)."""
    nested = payload.get("error")
    if isinstance(nested, dict):
        return nested.get("code"), nested.get("message")
    return payload.get("code"), payload.get("message")


def _run_in_process(
    monkeypatch,
    capsys,
    *,
    argv: list[str],
    db_path: Path,
    binary: Path | str | None,
    evidence_root: Path,
) -> tuple[int, str, str]:
    """Run ``python -m app.cli`` in this process so spies can observe the seam."""
    monkeypatch.setenv("QA_DB_PATH", str(db_path))
    monkeypatch.setenv("AI_QA_EVIDENCE_ROOT", str(evidence_root))
    monkeypatch.setenv("QA_EVIDENCE_ROOT", str(evidence_root))
    if binary is None:
        monkeypatch.delenv("QA_RUNNER_MCP_BIN", raising=False)
    else:
        monkeypatch.setenv("QA_RUNNER_MCP_BIN", str(binary))
    monkeypatch.setattr(sys, "argv", ["qa-studio", *argv])
    capsys.readouterr()
    code: int | str | None = 0
    try:
        try:
            has_entry = importlib.util.find_spec("app.cli.__main__") is not None
        except (ModuleNotFoundError, ValueError):
            has_entry = False
        module = "app.cli.__main__" if has_entry else "app.cli"
        runpy.run_module(module, run_name="__main__", alter_sys=True)
    except SystemExit as exc:
        code = exc.code
    out, err = capsys.readouterr()
    if code is None:
        exit_code = 0
    elif isinstance(code, int):
        exit_code = code
    else:
        exit_code = 1
    return exit_code, out, err


def _run_subprocess(
    tmp_path: Path,
    campaign_id: str,
    *,
    binary: Path,
    project: str = PROJECT_ID,
    extra: tuple[str, ...] = (),
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["QA_DB_PATH"] = str(tmp_path / "qa.sqlite")
    env["QA_RUNNER_MCP_BIN"] = str(binary)
    env["AI_QA_EVIDENCE_ROOT"] = str(tmp_path / "evidence")
    env["QA_EVIDENCE_ROOT"] = str(tmp_path / "evidence")
    argv = [
        sys.executable, "-m", "app.cli", "campaign", "run",
        "--project", project, "--campaign", campaign_id, "--json",
        *extra,
    ]
    return subprocess.run(
        argv, cwd=SERVICE_ROOT, env=env, capture_output=True, text=True, timeout=300
    )


def _status(conn, campaign_id: str) -> dict:
    return CampaignService(Repository(conn)).status(campaign_id)


def _assert_no_report(evidence_root: Path) -> None:
    if evidence_root.exists():
        found = sorted(str(p) for p in evidence_root.rglob("campaign-report.html"))
        assert not found, f"no report may be written on an error path: {found}"


# --------------------------------------------------------------------------
# AC-1 — entry point, single run_campaign call, max-parallel in 1..16, default 4
# --------------------------------------------------------------------------

def test_ac1_cli_invokes_run_campaign_once_with_expected_parallelism(
    tmp_path, monkeypatch, capsys
):
    pyproject = tomllib.loads((SERVICE_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    scripts = pyproject.get("project", {}).get("scripts", {})
    assert "qa-studio" in scripts, (
        "pyproject.toml [project.scripts] must register the qa-studio console script"
    )
    target = str(scripts["qa-studio"])
    module_name = target.split(":", 1)[0].strip()
    assert module_name.startswith("app.cli"), (
        f"qa-studio must point at app.cli, got {target!r}"
    )
    try:
        spec = importlib.util.find_spec(module_name)
    except ModuleNotFoundError as exc:
        pytest.fail(f"console script target module {module_name!r} is missing: {exc}")
    assert spec is not None, f"console script target module {module_name!r} is missing"

    binary = _runner_binary()
    calls: list[tuple[str, int | None]] = []

    def spy(self, campaign_id: str, *, max_parallel: int | None = None):
        calls.append((campaign_id, max_parallel))
        return {}

    monkeypatch.setattr(RunnerHealer, "run_campaign", spy)

    scenarios: list[tuple[str | None, int]] = [(None, 4), ("1", 1), ("8", 8), ("16", 16)]
    for index, (flag, expected) in enumerate(scenarios):
        root = tmp_path / f"scn-{index}"
        root.mkdir()
        db_path = root / "qa.sqlite"
        conn = open_connection(db_path)
        initialize_schema(conn)
        try:
            campaign_id = _campaign(conn, {"TC-01": _pass_payload()})
            argv = [
                "campaign", "run",
                "--project", PROJECT_ID,
                "--campaign", campaign_id,
                "--json",
            ]
            if flag is not None:
                argv += ["--max-parallel", flag]
            calls.clear()
            code, out, err = _run_in_process(
                monkeypatch, capsys,
                argv=argv, db_path=db_path, binary=binary,
                evidence_root=root / "evidence",
            )
            assert 1 <= expected <= 16
            assert len(calls) == 1, (
                f"--max-parallel={flag!r}: run_campaign must be called exactly once,"
                f" got {calls} (stdout={out!r}, stderr={err!r})"
            )
            assert calls[0] == (campaign_id, expected), (
                f"--max-parallel={flag!r}: expected run_campaign({campaign_id!r},"
                f" max_parallel={expected}), got {calls[0]!r}"
            )
            body = _single_json(out)
            assert {"counts", "verdict", "evidence"} <= set(body), body
            assert body["verdict"] in VERDICTS, body["verdict"]
            # The spy recorded no run, so the campaign cannot read PASS.
            assert code == 1, f"stdout={out!r} stderr={err!r}"
        finally:
            conn.close()


# --------------------------------------------------------------------------
# AC-2 — verdict/counts equal CampaignService.status; exit 0 PASS / 1 non-PASS
# --------------------------------------------------------------------------

def test_ac2_verdict_and_counts_match_campaign_status_and_exit_codes(tmp_path):
    binary = _runner_binary()
    conn = open_connection(tmp_path / "qa.sqlite")
    initialize_schema(conn)
    try:
        cases = {"TC-PASS": _pass_payload(), "TC-FAIL": _fail_payload()}
        pass_campaign = _campaign(conn, cases, ["TC-PASS"])
        fail_campaign = _campaign(conn, cases, ["TC-FAIL"])

        result = _run_subprocess(tmp_path, pass_campaign, binary=binary)
        assert result.returncode == 0, (
            f"PASS campaign must exit 0; rc={result.returncode}"
            f" stdout={result.stdout!r} stderr={result.stderr!r}"
        )
        body = _single_json(result.stdout)
        assert {"counts", "verdict", "evidence"} <= set(body), body
        expected = _status(conn, pass_campaign)
        assert body["verdict"] == expected["verdict"] == "PASS"
        assert body["verdict"] in VERDICTS
        assert body["counts"] == expected["counts"], (
            "stdout counts must equal CampaignService.status counts (same source)"
        )
        assert expected["counts"]["pass"] == 1

        result = _run_subprocess(tmp_path, fail_campaign, binary=binary)
        assert result.returncode == 1, (
            f"non-PASS campaign must exit 1; rc={result.returncode}"
            f" stdout={result.stdout!r} stderr={result.stderr!r}"
        )
        body = _single_json(result.stdout)
        expected = _status(conn, fail_campaign)
        assert body["verdict"] == expected["verdict"] == "FAIL"
        assert body["verdict"] in VERDICTS
        assert body["counts"] == expected["counts"]
        assert expected["counts"]["fail"] == 1
    finally:
        conn.close()


# --------------------------------------------------------------------------
# AC-3 — config errors: exit 2, one masked JSON error, no side effects
# --------------------------------------------------------------------------

def test_ac3_config_errors_exit_2_single_masked_json_and_no_side_effects(
    tmp_path, monkeypatch, capsys
):
    db_path = tmp_path / "qa.sqlite"
    evidence_root = tmp_path / "evidence"
    conn = open_connection(db_path)
    initialize_schema(conn)
    try:
        campaign_id = _campaign(conn, {"TC-01": _pass_payload()})
        base = [
            "campaign", "run",
            "--project", PROJECT_ID,
            "--campaign", campaign_id,
            "--json",
        ]
        missing_project = [
            "campaign", "run", "--campaign", campaign_id, "--json",
        ]
        missing_campaign = [
            "campaign", "run", "--project", PROJECT_ID, "--json",
        ]
        unknown_project = [
            "campaign", "run",
            "--project", "proj-does-not-exist",
            "--campaign", campaign_id,
            "--json",
        ]
        unknown_campaign = [
            "campaign", "run",
            "--project", PROJECT_ID,
            "--campaign", "CMP-does-not-exist",
            "--json",
        ]
        scenarios: list[tuple[str, list[str], Path | str | None]] = [
            ("missing-project", missing_project, _runner_binary()),
            ("missing-campaign", missing_campaign, _runner_binary()),
            ("unknown-project", unknown_project, _runner_binary()),
            ("unknown-campaign", unknown_campaign, _runner_binary()),
            ("parallel-not-int", base + ["--max-parallel", "abc"], _runner_binary()),
            ("parallel-zero", base + ["--max-parallel", "0"], _runner_binary()),
            ("parallel-too-high", base + ["--max-parallel", "17"], _runner_binary()),
            ("runner-env-missing", base, None),
            (
                "runner-binary-missing",
                base,
                tmp_path / "no-such-runner-binary",
            ),
        ]
        for name, argv, binary in scenarios:
            code, out, err = _run_in_process(
                monkeypatch, capsys,
                argv=argv, db_path=db_path, binary=binary,
                evidence_root=evidence_root,
            )
            assert code == 2, (
                f"{name}: expected exit 2, got {code}; stdout={out!r} stderr={err!r}"
            )
            body = _single_json(out)
            err_code, err_message = _error_fields(body)
            assert str(err_code).strip(), (
                f"{name}: error JSON needs a non-empty code: {body!r}"
            )
            assert str(err_message).strip(), (
                f"{name}: error JSON needs a non-empty message: {body!r}"
            )
            row = conn.execute(
                "SELECT status FROM campaigns WHERE id = ?", (campaign_id,)
            ).fetchone()
            assert row is not None and row[0] == "designed", (
                f"{name}: campaign status changed on a config error: {row!r}"
            )
            runs = conn.execute(
                "SELECT COUNT(*) FROM execution_runs WHERE campaign_id = ?",
                (campaign_id,),
            ).fetchone()[0]
            assert runs == 0, f"{name}: {runs} case(s) ran despite a config error"
            _assert_no_report(evidence_root)
    finally:
        conn.close()


# --------------------------------------------------------------------------
# AC-4 — campaign report files on disk, match stdout, errors become evidence
# --------------------------------------------------------------------------

def test_ac4_campaign_report_files_match_stdout_and_report_error_is_evidence_only(
    tmp_path, monkeypatch, capsys
):
    binary = _runner_binary()

    # --- normal run: report + summary exist, atomic, coherent with stdout ---
    root = tmp_path / "normal"
    root.mkdir()
    db_path = root / "qa.sqlite"
    evidence_root = root / "evidence"
    conn = open_connection(db_path)
    initialize_schema(conn)
    try:
        campaign_id = _campaign(
            conn,
            {"TC-PASS": _pass_payload(), "TC-FAIL": _fail_payload()},
        )
        result = _run_subprocess(root, campaign_id, binary=binary)
        assert result.returncode == 1, (
            f"mixed campaign must exit 1; rc={result.returncode}"
            f" stdout={result.stdout!r} stderr={result.stderr!r}"
        )
        body = _single_json(result.stdout)
        assert body["verdict"] == "FAIL"
        assert body["verdict"] in VERDICTS
        evidence = body["evidence"]
        assert isinstance(evidence, dict), evidence
        campaign_dir = evidence_root / PROJECT_ID / campaign_id
        html_path = campaign_dir / "campaign-report.html"
        summary_path = campaign_dir / "campaign-summary.json"
        assert html_path.is_file(), f"campaign-report.html missing at {html_path}"
        assert summary_path.is_file(), f"campaign-summary.json missing at {summary_path}"
        assert html_path.read_text(encoding="utf-8").strip(), "report HTML is empty"
        assert Path(evidence["report_html"]).resolve() == html_path.resolve()
        assert Path(evidence["report_summary"]).resolve() == summary_path.resolve()
        assert not evidence.get("report_error"), evidence

        names = sorted(p.name for p in campaign_dir.iterdir())
        assert names == ["campaign-report.html", "campaign-summary.json"], (
            f"temporary or stray files left beside the report: {names}"
        )
        leftovers = [
            str(p) for p in evidence_root.rglob("*")
            if p.is_file() and (".tmp" in p.name or p.name.endswith(".part"))
        ]
        assert not leftovers, f"temporary report files left on disk: {leftovers}"

        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        assert summary["project_id"] == PROJECT_ID
        assert summary["campaign_id"] == campaign_id
        counts = body["counts"]
        assert summary["counts"]["passed"] == counts["pass"]
        assert summary["counts"]["failed"] == counts["fail"]
        assert summary["counts"]["unknown"] == counts["unknown"]
        expected_total = (
            counts["pass"] + counts["fail"] + counts["blocked"]
            + counts["indeterminate"] + counts["unknown"] + counts["missing"]
        )
        assert summary["counts"]["total"] == expected_total == 2
        assert summary["failures"] == ["TC-FAIL"]
        assert {case["case_id"]: case["status"] for case in summary["cases"]} == {
            "TC-PASS": "PASS",
            "TC-FAIL": "FAIL",
        }
        # The stdout verdict agrees with the summary's failed-case list.
        assert (body["verdict"] == "PASS") is (summary["failures"] == [])
    finally:
        conn.close()

    # --- report write failure: report_error in stdout, verdict/exit unchanged ---
    err_root = tmp_path / "write-fails"
    err_root.mkdir()
    db_path = err_root / "qa.sqlite"
    evidence_root = err_root / "evidence"
    conn = open_connection(db_path)
    initialize_schema(conn)
    try:
        campaign_id = _campaign(conn, {"TC-PASS": _pass_payload()})

        def broken_write(*args, **kwargs):
            raise RuntimeError("disk full: cannot write campaign report")

        monkeypatch.setattr(campaign_report, "write", broken_write)
        code, out, err = _run_in_process(
            monkeypatch, capsys,
            argv=[
                "campaign", "run",
                "--project", PROJECT_ID,
                "--campaign", campaign_id,
                "--json",
            ],
            db_path=db_path, binary=binary, evidence_root=evidence_root,
        )
        body = _single_json(out)
        assert code == 0, (
            f"a report failure must not change the exit code; got {code}"
            f" stdout={out!r} stderr={err!r}"
        )
        assert body["verdict"] == "PASS", body
        report_error = body["evidence"].get("report_error")
        assert isinstance(report_error, str) and report_error.strip(), body["evidence"]
        assert "disk full" in report_error
        assert body["evidence"].get("report_html") is None
        assert body["evidence"].get("report_summary") is None
        assert body["counts"]["pass"] == 1
        campaign_dir = evidence_root / PROJECT_ID / campaign_id
        assert not (campaign_dir / "campaign-report.html").exists()
        assert not (campaign_dir / "campaign-summary.json").exists()
    finally:
        conn.close()


# --------------------------------------------------------------------------
# AC-5 — incomplete evidence bundle still goes through the gate: UNKNOWN, exit 1
# --------------------------------------------------------------------------

def test_ac5_incomplete_evidence_bundle_through_cli_downgraded_to_unknown(
    tmp_path, monkeypatch, capsys
):
    binary = _runner_binary()
    db_path = tmp_path / "qa.sqlite"
    evidence_root = tmp_path / "evidence"
    conn = open_connection(db_path)
    initialize_schema(conn)
    try:
        campaign_id = _campaign(conn, {"TC-PASS": _pass_payload()})

        # The child reports a passing run, but the evidence bundle never gets
        # its log: the CLI path must still route the PASS through the gate.
        def drop_evidence(self, **kwargs):
            return None

        monkeypatch.setattr(EvidenceStore, "record_text", drop_evidence)
        code, out, err = _run_in_process(
            monkeypatch, capsys,
            argv=[
                "campaign", "run",
                "--project", PROJECT_ID,
                "--campaign", campaign_id,
                "--json",
            ],
            db_path=db_path, binary=binary, evidence_root=evidence_root,
        )
        assert code == 1, (
            f"a downgraded case is not PASS, so the CLI must exit 1; got {code}"
            f" stdout={out!r} stderr={err!r}"
        )
        body = _single_json(out)
        assert body["verdict"] in VERDICTS
        assert body["verdict"] != "PASS", body
        assert body["counts"]["pass"] == 0, body["counts"]
        assert body["counts"]["unknown"] >= 1, body["counts"]

        expected = _status(conn, campaign_id)
        assert body["counts"] == expected["counts"]
        assert body["verdict"] == expected["verdict"]
        assert expected["verdict"] != "PASS"

        row = conn.execute(
            "SELECT verdict FROM execution_runs WHERE campaign_id = ? AND case_id = ?",
            (campaign_id, "TC-PASS"),
        ).fetchone()
        assert row is not None, "the case must still leave one execution_runs row"
        assert row[0] == "UNKNOWN", (
            f"persisted verdict must be UNKNOWN when the bundle is incomplete, got {row[0]!r}"
        )
    finally:
        conn.close()


# --------------------------------------------------------------------------
# AC-6 — secrets masked everywhere the CLI prints, stdout still one JSON object
# --------------------------------------------------------------------------

def test_ac6_cli_masks_secrets_in_stdout_stderr_and_keeps_single_json_object(
    tmp_path, monkeypatch, capsys
):
    binary = _runner_binary()
    raw_secrets = [JWT_SAMPLE, API_KEY_SAMPLE, PASSWORD_VALUE]

    # --- deterministic channel: a report error carrying secret literals ---
    root = tmp_path / "report-error"
    root.mkdir()
    db_path = root / "qa.sqlite"
    evidence_root = root / "evidence"
    conn = open_connection(db_path)
    initialize_schema(conn)
    try:
        campaign_id = _campaign(conn, {"TC-PASS": _pass_payload()})
        message = (
            f"write failed: {_LABEL_TOKEN}{JWT_SAMPLE} {_LABEL_KEY}{API_KEY_SAMPLE} "
            f"conn={CONN_SAMPLE} {_LABEL_PASSWORD}{PASSWORD_VALUE}"
        )

        def broken_write(*args, **kwargs):
            raise RuntimeError(message)

        monkeypatch.setattr(campaign_report, "write", broken_write)
        code, out, err = _run_in_process(
            monkeypatch, capsys,
            argv=[
                "campaign", "run",
                "--project", PROJECT_ID,
                "--campaign", campaign_id,
                "--json",
            ],
            db_path=db_path, binary=binary, evidence_root=evidence_root,
        )
        assert code == 0, f"rc={code} stdout={out!r} stderr={err!r}"
        body = _single_json(out)
        report_error = body["evidence"].get("report_error")
        assert isinstance(report_error, str) and report_error.strip(), body["evidence"]
        combined = out + "\n" + err
        for secret in raw_secrets:
            assert secret not in combined, (
                f"raw secret leaked through CLI output: {combined!r}"
            )
        assert secret_masker.JWT in report_error, report_error
        assert secret_masker.API_KEY in report_error, report_error
        assert any(tag in report_error for tag in secret_masker.PLACEHOLDERS)
    finally:
        conn.close()

    # --- child stdout channel: a case printing secrets must not leak ---
    child_root = tmp_path / "child-output"
    child_root.mkdir()
    db_path = child_root / "qa.sqlite"
    evidence_root = child_root / "evidence"
    conn = open_connection(db_path)
    initialize_schema(conn)
    try:
        noisy_line = (
            f"{_LABEL_TOKEN}{JWT_SAMPLE} {_LABEL_KEY}{API_KEY_SAMPLE}"
            f" {_LABEL_PASSWORD}{PASSWORD_VALUE}"
        )
        script = (
            "print('1 passed, 0 failed')\n"
            f"print({noisy_line!r})\n"
            "import sys; print('stderr ' + " + repr(noisy_line) + ", file=sys.stderr)"
        )
        payload = _payload([sys.executable, "-c", script])
        campaign_id = _campaign(conn, {"TC-NOISY": payload})
        result = _run_subprocess(child_root, campaign_id, binary=binary)
        assert result.returncode == 0, (
            f"rc={result.returncode} stdout={result.stdout!r} stderr={result.stderr!r}"
        )
        body = _single_json(result.stdout)
        assert body["verdict"] == "PASS", body
        combined = result.stdout + "\n" + result.stderr
        for secret in raw_secrets:
            assert secret not in combined, (
                f"raw secret leaked through CLI stdout/stderr: {combined!r}"
            )
        row = conn.execute(
            "SELECT evidence_dir FROM execution_runs WHERE campaign_id = ? AND case_id = ?",
            (campaign_id, "TC-NOISY"),
        ).fetchone()
        assert row is not None and row[0], "the case must persist its evidence_dir"
        log_path = Path(row[0]) / "runner_log.txt"
        assert log_path.is_file(), f"masked runner log missing at {log_path}"
        log_text = log_path.read_text(encoding="utf-8")
        for secret in raw_secrets:
            assert secret not in log_text, (
                f"raw secret leaked into the evidence log: {log_text!r}"
            )
        assert any(tag in log_text for tag in secret_masker.PLACEHOLDERS), log_text
    finally:
        conn.close()
