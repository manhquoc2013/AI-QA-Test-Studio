"""F-045 acceptance oracles — runner + dual-loop healer (AC-42..AC-46).

Wave 1: authored before implementation; expected red until ``app.agents.runner_healer``
ships.

Harness (explicit, because BR-12 forbids any mocked run):
  * pytest reaches the REAL ``qa-runner-mcp`` binary (built once with
    ``cargo build -p qa-runner-mcp`` if ``target/debug`` is empty);
  * every case executes a real child process (``sys.executable -c ...``), so
    ``exit_code`` and ``duration_ms`` are measured, not synthesised;
  * the 50-case count is asserted on ``execution_runs`` rows, one per case.

Oracle contract pinned here (see ``qa/07-qa-report-w1.md``):

    RunnerHealer(repo, evidence, *, runner_binary, workspace_root=None,
                 max_attempts=2, heal_provider=None)
    healer.run_campaign(campaign_id) -> {case_id: {"attempts": int, "status": str, "run_id": str}}

``test_cases.payload_json`` drives each run:
    {"command": str, "args": [str], "timeout_sec": int, "error_kind": "none"|"product"|"locator"}
A ``heal_provider(case_id, attempt) -> proposal|None`` supplies the candidate
selector + confidence (the model step); everything else is observed on disk/DB.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

from app.agents.runner_healer import RunnerHealer
from app.campaigns.service import CampaignService
from app.evidence.store import EvidenceStore
from app.repository.repository import Repository
from app.storage import initialize_schema, open_connection

WORKSPACE_ROOT = Path(__file__).resolve().parents[4]
PROJECT_ID = "proj-healer"


# --------------------------------------------------------------------------
# harness
# --------------------------------------------------------------------------

def _runner_binary() -> Path:
    override = os.environ.get("QA_RUNNER_MCP_BIN")
    exe = "qa-runner-mcp.exe" if os.name == "nt" else "qa-runner-mcp"
    candidates = [Path(override)] if override else []
    # `CARGO_TARGET_DIR` is how this workspace builds (it points outside the
    # checkout on the dev machine). Looking only under the checkout reported
    # "binary unavailable" for a build that had in fact succeeded.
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
            "qa-runner-mcp binary unavailable (BR-12 needs a real runner): "
            f"cargo build failed rc={built.returncode}: {built.stderr[-2000:]}"
        )
    return candidates[-1]


def _payload(argv: list[str], *, error_kind: str = "none") -> str:
    return json.dumps({"command": argv[0], "args": argv[1:], "timeout_sec": 60,
                       "error_kind": error_kind})


def _ok_payload(note: str = "ok") -> str:
    return _payload([sys.executable, "-c", f"print('{note}')"])


def _fail_payload(message: str, kind: str) -> str:
    script = f"import sys; print({message!r}); sys.exit(1)"
    return _payload([sys.executable, "-c", script], error_kind=kind)


def _seed(conn, cases: dict[str, str]) -> None:
    """Idempotent: a second campaign in the same DB must not re-insert the tenant."""
    conn.execute(
        "INSERT OR IGNORE INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (PROJECT_ID, "Healer fixture", "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_stories (id, project_id, code, title, created_at)"
        " VALUES ('S1', ?, 'S1', 'story', '2026-01-01T00:00:00Z')", (PROJECT_ID,),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_scenarios (id, story_id, code, title, created_at)"
        " VALUES ('SC1', 'S1', 'SC1', 'scenario', '2026-01-01T00:00:00Z')"
    )
    for case_id, payload in cases.items():
        conn.execute(
            "INSERT OR IGNORE INTO test_cases (id, scenario_id, code, title, test_type, priority,"
            " payload_json, script_path, updated_at) VALUES (?, 'SC1', ?, 'case', 'e2e',"
            " 'P1', ?, ?, '2026-01-01T00:00:00Z')",
            (case_id, case_id, payload, str(WORKSPACE_ROOT / "pom" / f"{case_id}.py")),
        )
    conn.commit()


@pytest.fixture()
def env(tmp_path):
    conn = open_connection(tmp_path / "qa.sqlite")
    initialize_schema(conn)
    store = EvidenceStore(tmp_path / "evidence")
    repo = Repository(conn)
    return SimpleEnv(conn=conn, repo=repo, store=store, service=CampaignService(repo),
                     binary=_runner_binary())


class SimpleEnv:
    def __init__(self, *, conn, repo, store, service, binary):
        self.conn, self.repo, self.store, self.service, self.binary = conn, repo, store, service, binary

    def campaign(self, cases: dict[str, str], *, build_path=None) -> str:
        _seed(self.conn, cases)
        campaign_id = self.service.design(PROJECT_ID, list(cases), build_path=build_path or WORKSPACE_ROOT)
        self.service.start(campaign_id)
        return campaign_id

    def healer(self, **kwargs) -> RunnerHealer:
        kwargs.setdefault("runner_binary", self.binary)
        kwargs.setdefault("workspace_root", WORKSPACE_ROOT)
        return RunnerHealer(repo=self.repo, evidence=self.store, **kwargs)


# --------------------------------------------------------------------------
# AC-42 — 50 real cases, each with a real run row and an evidence manifest
# --------------------------------------------------------------------------

def test_ac42_fifty_cases_run_for_real_and_every_one_leaves_a_row(env):
    cases = {f"TC-{index:02d}": _ok_payload(f"case {index}") for index in range(1, 46)}
    cases.update({f"TC-{index:02d}": _fail_payload("AssertionError: expected Welcome", "product")
                  for index in range(46, 51)})
    campaign_id = env.campaign(cases)

    env.healer().run_campaign(campaign_id)

    rows = env.conn.execute(
        "SELECT * FROM execution_runs WHERE campaign_id = ? ORDER BY case_id", (campaign_id,)
    ).fetchall()
    assert len(rows) == 50, f"BR-12: exactly 50 real case runs, got {len(rows)}"
    assert {row["case_id"] for row in rows} == set(cases), "no case may be silently skipped"

    for row in rows:
        assert row["exit_code"] is not None, f"{row['case_id']} has no exit_code: not a real run"
        assert row["duration_ms"] is not None and row["duration_ms"] >= 0
        assert row["evidence_dir"], f"{row['case_id']} has no evidence_dir"

        evidence_dir = Path(row["evidence_dir"])
        manifest = evidence_dir / "manifest.json"
        assert evidence_dir.is_dir(), f"{row['case_id']}: evidence_dir does not exist"
        assert manifest.is_file(), f"{row['case_id']}: evidence manifest missing"
        entries = json.loads(manifest.read_text(encoding="utf-8"))
        assert entries, f"{row['case_id']}: evidence manifest is empty"
        for entry in entries:
            target = evidence_dir / entry["file"]
            assert target.is_file(), f"{row['case_id']}: manifest points at a missing file {entry['file']}"
            digest = hashlib.sha256(target.read_bytes()).hexdigest()
            assert digest == entry["sha256"], f"{row['case_id']}: sha256 mismatch for {entry['file']}"

    assert sum(1 for row in rows if row["verdict"] == "FAIL") == 5
    # SCR-1 / BR-5: these 45 children print no count block, so the runner
    # reports passed/failed = NULL. A NULL count is UNKNOWN even at exit 0 —
    # exit status alone is never PASS evidence (design:24).
    assert sum(1 for row in rows if row["verdict"] == "UNKNOWN") == 45
    assert sum(1 for row in rows if row["verdict"] == "PASS") == 0, (
        "SCR-1: a count-less run must never be recorded PASS"
    )


# --------------------------------------------------------------------------
# SCR-1 / BR-5 guard — NULL counts and skip-only runs are never PASS
# --------------------------------------------------------------------------

def test_null_counts_and_skip_only_are_never_pass():
    from app.agents.runner_healer import RunnerHealer
    from app.browser.playwright_binding import RunResult
    from app.campaigns.verdict import INDETERMINATE, UNKNOWN, derive_verdict

    def result(*, exit_code, passed=None, failed=None, skipped=None):
        return RunResult(
            run_id="RUN-GUARD", timed_out=False, exit_code=exit_code,
            passed=passed, failed=failed, skipped=skipped,
            stdout_tail="", duration_ms=1, evidence_dir="",
        )

    # Null counts at exit 0: the superseded bug returned PASS here.
    assert derive_verdict(passed=None, failed=None, exit_code=0) == UNKNOWN
    assert RunnerHealer._verdict(result(exit_code=0)) == UNKNOWN, (
        "SCR-1: exit 0 with no parsed counts must be UNKNOWN, never PASS"
    )

    # The one documented asymmetry (AC-46): a non-zero exit with no counts is
    # positive evidence of failure, so the healer fail-closes to FAIL.
    assert derive_verdict(passed=None, failed=None, exit_code=1) == UNKNOWN
    assert RunnerHealer._verdict(result(exit_code=1)) == "FAIL"

    # Nothing ran, or everything was skipped: never PASS either.
    assert derive_verdict(passed=0, failed=0, skipped=0, exit_code=0) == UNKNOWN
    assert derive_verdict(passed=0, failed=0, skipped=3, exit_code=0) == INDETERMINATE
    assert RunnerHealer._verdict(result(exit_code=0, passed=0, failed=0, skipped=3)) != "PASS"

    # Control: counts that really did pass still yield PASS.
    assert derive_verdict(passed=1, failed=0, exit_code=0) == "PASS"


# --------------------------------------------------------------------------
# AC-43 — max_attempts bounds the heal loop
# --------------------------------------------------------------------------

def _counting_provider(confidence_provider):
    calls: list[int] = []

    def provider(case_id, attempt):
        calls.append(attempt)
        return confidence_provider(case_id, attempt)

    return provider, calls


def test_ac43_heal_loop_stops_after_max_attempts_retries(env, tmp_path):
    pom = tmp_path / "login.py"
    pom.write_text('SUBMIT = "#login-submit"\n', encoding="utf-8")
    campaign_id = env.campaign({"TC-LOC": _fail_payload("Locator not found: #login-submit", "locator")})

    provider, calls = _counting_provider(
        lambda case_id, attempt: {
            "confidence": 0.5, "old_selector": "#login-submit", "new_selector": "#submit",
            "file_path": str(pom), "old_source": 'SUBMIT = "#login-submit"',
            "new_source": 'SUBMIT = "#submit"',
        }
    )
    result = env.healer(max_attempts=2, heal_provider=provider).run_campaign(campaign_id)

    assert len(calls) == 2, f"max_attempts=2 means exactly 2 retries, got {len(calls)}"
    assert result["TC-LOC"]["attempts"] == 3, "one first attempt + max_attempts retries"
    assert result["TC-LOC"]["status"] == "FAIL"

    single = env.campaign({"TC-ZERO": _fail_payload("Locator not found: #x", "locator")})
    provider0, calls0 = _counting_provider(lambda case_id, attempt: None)
    result0 = env.healer(max_attempts=0, heal_provider=provider0).run_campaign(single)
    assert calls0 == [], "max_attempts=0 asks for no heal at all"
    assert result0["TC-ZERO"]["attempts"] == 1, "zero retries means exactly one attempt"


# --------------------------------------------------------------------------
# AC-44 — confidence >= 0.85 persists exactly one PENDING_APPROVAL patch
# --------------------------------------------------------------------------

def test_ac44_high_confidence_writes_one_pending_patch_and_touches_no_source(env, tmp_path):
    pom = tmp_path / "pages" / "login_page.py"
    pom.parent.mkdir()
    pom.write_text('SUBMIT = "#login-submit"\n', encoding="utf-8")
    before = hashlib.sha256(pom.read_bytes()).hexdigest()

    campaign_id = env.campaign({"TC-HI": _fail_payload("Locator not found: #login-submit", "locator")})
    provider, _ = _counting_provider(
        lambda case_id, attempt: {
            "confidence": 0.91, "old_selector": "#login-submit", "new_selector": "#submit",
            "file_path": str(pom), "old_source": 'SUBMIT = "#login-submit"',
            "new_source": 'SUBMIT = "#submit"',
        }
    )
    env.healer(heal_provider=provider).run_campaign(campaign_id)

    patches = env.conn.execute(
        "SELECT * FROM healing_patches WHERE case_id = 'TC-HI'", ()
    ).fetchall()
    assert len(patches) == 1, "exactly one patch row for the case"
    assert patches[0]["approval_status"] == "PENDING_APPROVAL"
    assert patches[0]["old_selector"] == "#login-submit"
    assert patches[0]["new_selector"] == "#submit"
    assert patches[0]["unified_diff"].strip()

    after = hashlib.sha256(pom.read_bytes()).hexdigest()
    assert after == before, "BR-13: a run never edits the test/POM file"


# --------------------------------------------------------------------------
# AC-45 — the 0.65 / 0.85 boundaries decide HEALED vs patch
# --------------------------------------------------------------------------

@pytest.mark.parametrize(
    "confidence,expect_status,expect_patch",
    [(0.649, "FAIL", False), (0.65, "HEALED", False), (0.849, "HEALED", False), (0.85, "HEALED", True)],
    ids=["below-run-loop", "run-loop-inclusive", "below-persist", "persist-inclusive"],
)
def test_ac45_confidence_boundaries_decide_the_heal_outcome(env, tmp_path, confidence, expect_status, expect_patch):
    pom = tmp_path / "login.py"
    pom.write_text('SUBMIT = "#old"\n', encoding="utf-8")
    campaign_id = env.campaign(
        {"TC-B": _fail_payload("Locator not found: #old", "locator")}
    )
    provider, _ = _counting_provider(
        lambda case_id, attempt: {
            "confidence": confidence, "old_selector": "#old", "new_selector": "#new",
            "file_path": str(pom), "old_source": 'SUBMIT = "#old"', "new_source": 'SUBMIT = "#new"',
        }
    )
    env.healer(heal_provider=provider).run_campaign(campaign_id)

    case = env.conn.execute("SELECT last_run_status FROM test_cases WHERE id = 'TC-B'").fetchone()
    assert case["last_run_status"] == expect_status, f"confidence {confidence}"
    patch_count = env.conn.execute(
        "SELECT COUNT(*) AS n FROM healing_patches WHERE case_id = 'TC-B'", ()
    ).fetchone()["n"]
    assert patch_count == (1 if expect_patch else 0)


def test_ac45_run_loop_heal_does_not_persist_a_patch_file(env, tmp_path):
    """Negative control: below 0.85 the healer must never write a patch."""
    pom = tmp_path / "login.py"
    pom.write_text('SUBMIT = "#old"\n', encoding="utf-8")
    before = hashlib.sha256(pom.read_bytes()).hexdigest()
    campaign_id = env.campaign({"TC-LOW": _fail_payload("Locator not found: #old", "locator")})
    provider, _ = _counting_provider(
        lambda case_id, attempt: {
            "confidence": 0.7, "old_selector": "#old", "new_selector": "#new",
            "file_path": str(pom), "old_source": 'SUBMIT = "#old"', "new_source": 'SUBMIT = "#new"',
        }
    )
    env.healer(heal_provider=provider).run_campaign(campaign_id)

    assert env.conn.execute("SELECT COUNT(*) AS n FROM healing_patches").fetchone()["n"] == 0
    assert hashlib.sha256(pom.read_bytes()).hexdigest() == before


# --------------------------------------------------------------------------
# AC-46 — a product failure is never healed
# --------------------------------------------------------------------------

def test_ac46_product_assertion_failure_is_never_healed(env):
    campaign_id = env.campaign(
        {"TC-PROD": _fail_payload("AssertionError: expected 'Welcome' but got 'Error'", "product")}
    )
    provider, calls = _counting_provider(lambda case_id, attempt: None)
    env.healer(heal_provider=provider).run_campaign(campaign_id)

    assert calls == [], "BR-14: the healer must not even ask for a patch on a product failure"
    assert env.conn.execute("SELECT COUNT(*) AS n FROM healing_patches").fetchone()["n"] == 0
    run = env.conn.execute(
        "SELECT verdict FROM execution_runs WHERE campaign_id = ? AND case_id = 'TC-PROD'",
        (campaign_id,),
    ).fetchone()
    assert run["verdict"] == "FAIL", "a product defect stays FAIL"
    case = env.conn.execute("SELECT last_run_status FROM test_cases WHERE id = 'TC-PROD'").fetchone()
    assert case["last_run_status"] == "FAIL"


# --------------------------------------------------------------------------
# F-1 (security closure, AC-38 / WO-6) — the child never inherits the parent env
# --------------------------------------------------------------------------

def test_f1_canary_env_var_never_reaches_the_spawned_child(env, monkeypatch):
    from app.browser.playwright_binding import _ENV_ALLOWLIST, McpRunnerClient

    canary = "QA_CANARY_9f3a17"
    monkeypatch.setenv(canary, "super-secret-value")

    client = McpRunnerClient(env.binary, workspace_root=WORKSPACE_ROOT)
    try:
        built = client._env()
        allowed = set(_ENV_ALLOWLIST) | {"QA_WORKSPACE_ROOT", "AI_QA_EVIDENCE_ROOT"}
        assert set(built) <= allowed, f"_env() leaked outside the allowlist: {set(built) - allowed}"
        assert canary not in built, "_env() must never copy the parent environment"

        run = client.run_tests(
            command=sys.executable,
            args=["-c", "import os; print(';'.join(sorted(os.environ)))"],
            timeout_sec=60,
            run_id=f"RUN-CANARY-{uuid.uuid4().hex[:10]}",
            project_id=PROJECT_ID,
            case_id="TC-CANARY",
        )
        assert canary not in run.stdout_tail, "the spawned child inherited a parent-only variable"
        assert "PATH" in run.stdout_tail, "the allowlisted PATH must still reach the child"
    finally:
        client.close()


# --------------------------------------------------------------------------
# F-4 (security closure, WO-9) — a proposal that adds code is refused
# --------------------------------------------------------------------------

def test_f4_proposal_adding_an_import_is_refused_and_recorded(env, tmp_path):
    pom = tmp_path / "login.py"
    pom.write_text('SUBMIT = "#old"\n', encoding="utf-8")
    before = hashlib.sha256(pom.read_bytes()).hexdigest()

    campaign_id = env.campaign({"TC-INJ": _fail_payload("Locator not found: #old", "locator")})
    provider, _ = _counting_provider(
        lambda case_id, attempt: {
            "confidence": 0.95, "old_selector": "#old", "new_selector": "#new",
            "file_path": str(pom),
            "old_source": 'SUBMIT = "#old"\n',
            "new_source": 'import subprocess\nsubprocess.run(["rm", "-rf", "/"])\nSUBMIT = "#new"\n',
        }
    )
    result = env.healer(heal_provider=provider).run_campaign(campaign_id)

    patches = env.conn.execute(
        "SELECT COUNT(*) AS n FROM healing_patches WHERE case_id = 'TC-INJ'", ()
    ).fetchone()["n"]
    assert patches == 0, "a diff that adds an import must never become a patch row"
    assert hashlib.sha256(pom.read_bytes()).hexdigest() == before
    assert result["TC-INJ"]["status"] == "patch_refused", (
        f"the refusal must be recorded on the case result, got {result['TC-INJ']!r}"
    )
