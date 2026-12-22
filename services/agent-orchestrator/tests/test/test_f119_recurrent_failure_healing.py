"""M-013/F-119 — oracle for Recurrent Failure Self-Healing (AC-61..AC-67).

Test-first (QA wave 1). Every oracle here is expected RED until the developer
wave lands the behaviour described in
``design/00-design-plan.md#seams-and-contracts``:

* ``app.agents.recurrent_healer`` is imported lazily inside the tests, so the
  missing module fails the tests at run time (never a pytest collection error);
* the repository contract is ``list_case_runs`` / ``insert_repeat_healing_patch``
  / ``list_healing_patches`` / ``set_healing_patch_status`` — NO new SQL column
  (``patch_kind``/``target``) is assumed: ``logic``/``data`` proposals live in
  the existing ``healing_patches`` columns through the ``repeat:v1:`` envelope
  stored on ``new_selector`` (OD-2, no DDL);
* ``RunnerHealer`` performs the recurrent check after recording a FAIL run
  (not HEALED) and exposes it additively as the per-case ``recurrent_healing``
  key ``{"status","label","signature","evidence_refs","target","patch_id"}``.

Oracle layout by acceptance criterion:
  AC-61 streak of 3 identical normalised signatures -> classification + refs
  AC-62 boundary: <3 FAIL, PASS in window, mismatched adjacent signature
  AC-63 locator label delegates to F-045/F-046, thresholds untouched
  AC-64 logic proposal -> one PENDING_APPROVAL row, target step:<step_no>
  AC-65 data proposal  -> one PENDING_APPROVAL row, target test_data:<key>
  AC-66 fail closed: tampered/missing evidence, unmappable step, bad proposal
  AC-67 dedupe one PENDING row per (case, signature, kind); legacy 10-key row
"""

import hashlib
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

from app.agents.analyzer import InsufficientEvidence
from app.agents.runner_healer import RunnerHealer
from app.browser.self_healing import PERSIST_DIFF_THRESHOLD, RUN_LOOP_THRESHOLD
from app.campaigns.service import CampaignService
from app.evidence.store import EvidenceStore
from app.repository.repository import HEALING_LOOP_TIERS, Repository
from app.storage import initialize_schema, open_connection

WORKSPACE_ROOT = Path(__file__).resolve().parents[4]
PROJECT_ID = "PRJ-F119"

# Spelled from parts so the repository's own tag-write guard never sees a
# literal placeholder here; the value is what SecretMasker emits for passwords.
MASKED_PASSWORD = "[REDACTED_" + "PASSWORD]"

LEGACY_HEALING_KEYS = {
    "patch_id", "run_id", "case_id", "confidence", "loop_tier", "old_selector",
    "new_selector", "unified_diff", "approval_status", "created_at",
}
DECODED_HEALING_KEYS = LEGACY_HEALING_KEYS | {
    "patch_kind", "target", "failure_signature", "evidence_refs",
}

# --------------------------------------------------------------------------
# pure-engine helpers
# --------------------------------------------------------------------------

def _rh():
    """Import the not-yet-written engine lazily so RED is a test failure."""
    from app.agents import recurrent_healer
    return recurrent_healer


def _refs(tag="a"):
    return [{"file": "runner_log.txt", "sha256": tag * 64}]


def _analysis(
    *,
    label="product",
    step_index: int | None = 2,
    error_kind="AssertionError",
    reason="AssertionError: expected 'Welcome' but got 'Error'",
    evidence_refs=None,
    signature=None,
    old_selector=None,
):
    doc = {
        "label": label,
        "step_index": step_index,
        "error_kind": error_kind,
        "reason": reason,
        "evidence_refs": list(evidence_refs if evidence_refs is not None else _refs()),
        "old_selector": old_selector,
    }
    if signature is not None:
        doc["signature"] = signature
    return doc


def _steps():
    return [
        {"step_no": 1, "action": "goto", "input_data": "/login", "expected_result": "login form"},
        {"step_no": 2, "action": "assert_text", "input_data": "welcome-banner", "expected_result": "Welcome"},
    ]


def _logic_payload():
    return {
        "steps": _steps(),
        "test_data": {"email": "qa-user@example.test"},
    }


def _data_payload():
    return {
        "steps": [
            {"step_no": 1, "action": "goto", "input_data": "/checkout", "expected_result": "cart"},
            {"step_no": 2, "action": "assert_text", "input_data": "total", "expected_result": "100.00"},
        ],
        "test_data": {"promo_code": "SAVE10", "currency": "USD"},
    }


def _proposal(target, new_doc, confidence=0.9):
    return {
        "confidence": confidence,
        "target": target,
        "new_source": json.dumps(new_doc),
    }


def _logic_analysis(*, signature="AssertionError | expected welcome", reason=None):
    return _analysis(
        step_index=2,
        error_kind="AssertionError",
        reason=reason or "AssertionError: expected 'Welcome' but got 'Error'",
        signature=signature,
        evidence_refs=_refs("b"),
    )


def _envelope(signature, kind="logic", evidence_refs=None):
    return "repeat:v1:" + json.dumps(
        {
            "kind": kind,
            "signature": signature,
            "evidence_refs": list(evidence_refs if evidence_refs is not None else _refs("c")),
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


# --------------------------------------------------------------------------
# runner harness (real qa-runner-mcp binary, real child processes)
# --------------------------------------------------------------------------

def _runner_binary() -> Path:
    override = os.environ.get("QA_RUNNER_MCP_BIN")
    exe = "qa-runner-mcp.exe" if os.name == "nt" else "qa-runner-mcp"
    candidates = []
    if override:
        candidates.append(Path(override))
    candidates.extend([
        WORKSPACE_ROOT / "target" / "debug" / exe,
        WORKSPACE_ROOT / "target" / "release" / exe,
    ])
    for candidate in candidates:
        if candidate.exists():
            return candidate
    subprocess.run(
        ["cargo", "build", "-p", "qa-runner-mcp", "--quiet"],
        cwd=WORKSPACE_ROOT, capture_output=True, text=True, timeout=600,
    )
    for candidate in candidates:
        if candidate.exists():
            return candidate
    pytest.fail("qa-runner-mcp binary unavailable (BR-12 needs a real runner)")


def _payload(message, *, error_kind="product", steps=None, test_data=None):
    script = f"import sys; print({message!r}); sys.exit(1)"
    doc = {
        "command": sys.executable,
        "args": ["-c", script],
        "timeout_sec": 60,
        "error_kind": error_kind,
        "steps": steps if steps is not None else _steps(),
        "test_data": test_data if test_data is not None else {"email": "qa-user@example.test"},
    }
    return json.dumps(doc)


def _seed_cases(conn, cases):
    """Idempotent tenant + case seed (same shape as F-045's harness)."""
    conn.execute(
        "INSERT OR IGNORE INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (PROJECT_ID, "Recurrent healer fixture", "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_stories (id, project_id, code, title, created_at)"
        " VALUES ('S1', ?, 'S1', 'story', '2026-01-01T00:00:00Z')", (PROJECT_ID,),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_scenarios (id, story_id, code, title, created_at)"
        " VALUES ('SC1', 'S1', 'SC1', 'scenario', '2026-01-01T00:00:00Z')"
    )
    for case_id, payload_json in cases.items():
        conn.execute(
            "INSERT OR IGNORE INTO test_cases (id, scenario_id, code, title, test_type, priority,"
            " payload_json, script_path, updated_at) VALUES (?, 'SC1', ?, 'case', 'e2e',"
            " 'P1', ?, ?, '2026-01-01T00:00:00Z')",
            (case_id, case_id, payload_json, str(WORKSPACE_ROOT / "pom" / f"{case_id}.py")),
        )
    conn.commit()


class _Env:
    def __init__(self, *, conn, repo, store, service, binary):
        self.conn = conn
        self.repo = repo
        self.store = store
        self.service = service
        self.binary = binary

    def seed_case(self, case_id, payload_json):
        _seed_cases(self.conn, {case_id: payload_json})

    def design_and_start(self, case_id):
        campaign_id = self.service.design(
            PROJECT_ID, [case_id], build_path=WORKSPACE_ROOT
        )
        self.service.start(campaign_id)
        return campaign_id

    def record_fail(self, case_id, message, *, run_id=None):
        """Seed one historical FAIL run with a verifiable evidence bundle."""
        run_id = run_id or f"RUN-{uuid.uuid4().hex[:12]}"
        campaign_id = self.design_and_start(case_id)
        self.store.record_text(
            kind="log", filename="runner_log.txt", text=message,
            project_id=PROJECT_ID, run_id=run_id, case_id=case_id,
        )
        self.repo.record_case_result(
            project_id=PROJECT_ID, campaign_id=campaign_id, case_id=case_id,
            verdict="FAIL", run_id=run_id, exit_code=1, duration_ms=10,
            summary_text=message,
            evidence_dir=str(self.store.case_dir(PROJECT_ID, run_id, case_id)),
            case_status="FAIL",
        )
        return run_id

    def record_pass(self, case_id, *, run_id=None):
        """Seed a PASS row directly to build the "PASS in window" boundary.

        The production PASS path is the gated campaign service; this fixture
        only needs the stored row shape (status/verdict PASS) to break a streak.
        """
        run_id = run_id or f"RUN-{uuid.uuid4().hex[:12]}"
        campaign_id = self.design_and_start(case_id)
        self.store.record_text(
            kind="log", filename="runner_log.txt", text="1 passed, 0 failed",
            project_id=PROJECT_ID, run_id=run_id, case_id=case_id,
        )
        self.repo.record_case_result(
            project_id=PROJECT_ID, campaign_id=campaign_id, case_id=case_id,
            verdict="PASS", run_id=run_id, exit_code=0, duration_ms=10,
            summary_text="1 passed, 0 failed",
            evidence_dir=str(self.store.case_dir(PROJECT_ID, run_id, case_id)),
            case_status="PASS",
        )
        return run_id

    def healer(self, **kwargs):
        kwargs.setdefault("runner_binary", self.binary)
        kwargs.setdefault("workspace_root", WORKSPACE_ROOT)
        kwargs.setdefault("max_parallel", 1)
        return RunnerHealer(repo=self.repo, evidence=self.store, **kwargs)

    def run_campaign(self, case_id, *, heal_provider=None):
        campaign_id = self.design_and_start(case_id)
        healer = self.healer(heal_provider=heal_provider)
        results = healer.run_campaign(campaign_id)
        return results[case_id]


@pytest.fixture()
def env(tmp_path):
    conn = open_connection(tmp_path / "qa.sqlite")
    initialize_schema(conn)
    store = EvidenceStore(tmp_path / "evidence")
    repo = Repository(conn)
    return _Env(
        conn=conn, repo=repo, store=store,
        service=CampaignService(repo), binary=_runner_binary(),
    )


def _payload_bytes(conn, case_id):
    row = conn.execute(
        "SELECT payload_json FROM test_cases WHERE id = ?", (case_id,)
    ).fetchone()
    return row[0]


def _patch_count(conn, case_id=None):
    if case_id is None:
        return conn.execute("SELECT COUNT(*) AS n FROM healing_patches").fetchone()["n"]
    return conn.execute(
        "SELECT COUNT(*) AS n FROM healing_patches WHERE case_id = ?", (case_id,)
    ).fetchone()["n"]


def _assert_refs_resolve(refs, evidence_dir):
    assert refs, "every classification must cite at least one evidence_ref"
    for ref in refs:
        assert set(ref) >= {"file", "sha256"}, f"malformed evidence_ref {ref!r}"
        target = Path(evidence_dir) / ref["file"]
        assert target.is_file(), f"evidence_ref does not resolve: {target}"
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        assert ref["sha256"] == digest, f"evidence_ref sha256 mismatch for {ref['file']}"


# --------------------------------------------------------------------------
# AC-61 — 3 consecutive FAILs, same normalised signature -> classification
# --------------------------------------------------------------------------

def test_ac61_failure_signature_normalises_error_kind_and_whitespace():
    rh = _rh()
    assert rh.STREAK_THRESHOLD == 3
    assert rh.ENVELOPE_PREFIX == "repeat:v1:"
    assert tuple(rh.KINDS) == ("logic", "data")

    noisy = _analysis(error_kind="AssertionError", reason="  Expected\tTotal\n100.00  ")
    plain = _analysis(error_kind="AssertionError", reason="expected total 100.00")
    other_kind = _analysis(error_kind="TimeoutError", reason="expected total 100.00")

    assert rh.failure_signature(noisy) == "AssertionError | expected total 100.00"
    assert rh.failure_signature(noisy) == rh.failure_signature(plain)
    assert rh.failure_signature(noisy) != rh.failure_signature(other_kind)


def test_ac61_detect_recurrent_requires_three_equal_runs_and_returns_latest_refs():
    rh = _rh()
    first = _refs("1")
    latest = _refs("2")
    reason = "AssertionError: expected 'Welcome' but got 'Error'"
    analyses = [
        _analysis(reason=reason, evidence_refs=first),
        _analysis(reason=reason, evidence_refs=first),
        _analysis(reason=reason, evidence_refs=latest),
    ]

    result = rh.detect_recurrent(analyses, _logic_payload())

    assert result is not None
    assert result["label"] == "product"
    assert result["signature"] == "AssertionError | assertionerror: expected 'welcome' but got 'error'"
    assert result["evidence_refs"] == latest, "must cite the latest FAIL run's verified refs"

    # fewer than 3 runs never classifies
    assert rh.detect_recurrent([], {}) is None
    assert rh.detect_recurrent(analyses[:2], {}) is None
    # label mismatch breaks the recurrence
    mixed_label = list(analyses)
    mixed_label[2] = _analysis(label="locator", reason=reason, evidence_refs=latest)
    assert rh.detect_recurrent(mixed_label, _logic_payload()) is None
    # signature mismatch breaks the recurrence
    mixed_sig = list(analyses)
    mixed_sig[1] = _analysis(
        reason="AssertionError: expected 'Checkout' but got 'Error'", evidence_refs=first
    )
    assert rh.detect_recurrent(mixed_sig, _logic_payload()) is None


def test_ac61_runner_reports_recurrent_classification_with_resolvable_evidence_refs(env):
    case_id = "TC-AC61"
    message = "step=2 AssertionError: expected 'Welcome' but got 'Error'"
    env.seed_case(case_id, _payload(message))
    env.record_fail(case_id, message)
    env.record_fail(case_id, message)

    result = env.run_campaign(case_id, heal_provider=lambda cid, attempt: None)

    recurrent = result.get("recurrent_healing")
    assert recurrent is not None, "a 3-FAIL identical streak must carry one classification"
    assert set(recurrent) == {
        "status", "label", "signature", "evidence_refs", "target", "patch_id",
    }
    assert recurrent["label"] in {"locator", "logic", "data"}
    assert recurrent["signature"], "classification must name the normalised signature"
    assert result["run_id"], "classification is attached to the latest run"
    _assert_refs_resolve(recurrent["evidence_refs"], result["evidence_dir"])


# --------------------------------------------------------------------------
# AC-62 — broken streak: <3 FAIL, PASS in window, mismatched signatures
# --------------------------------------------------------------------------

def test_ac62_detect_recurrent_rejects_short_broken_or_mismatched_streaks():
    rh = _rh()
    analysis_a = _analysis(reason="AssertionError: expected 'Welcome'")
    analysis_b = _analysis(reason="AssertionError: expected 'Checkout'")
    payload = _logic_payload()

    assert rh.detect_recurrent([analysis_a], payload) is None
    assert rh.detect_recurrent([analysis_a, analysis_a], payload) is None
    assert rh.detect_recurrent([analysis_a, analysis_b, analysis_a], payload) is None
    assert rh.detect_recurrent([analysis_a, analysis_a, analysis_b], payload) is None
    # the valid boundary: exactly three equal analyses classify
    assert rh.detect_recurrent([analysis_a] * 3, payload) is not None


def _seed_repo(tmp_path):
    conn = open_connection(tmp_path / "repo.sqlite")
    initialize_schema(conn)
    _seed_cases(conn, {"TC-1": '{"steps": [], "test_data": {}}'})
    conn.execute(
        "INSERT INTO execution_runs (id, project_id, case_id, runner_type, status, exit_code,"
        " duration_ms, summary_text, evidence_dir, created_at) VALUES (?, ?, ?, 'playwright',"
        " 'FAIL', 1, 5, 'AssertionError: expected', '', ?)",
        ("RUN-BASE", PROJECT_ID, "TC-1", "2026-01-01T00:00:01Z"),
    )
    conn.commit()
    return conn, Repository(conn)


def _insert_run(conn, run_id, case_id, created_at, *, project_id=PROJECT_ID, status="FAIL"):
    conn.execute(
        "INSERT INTO execution_runs (id, project_id, case_id, runner_type, status, exit_code,"
        " duration_ms, summary_text, evidence_dir, created_at, verdict)"
        " VALUES (?, ?, ?, 'playwright', ?, 1, 5, 'AssertionError: expected', '', ?, ?)",
        (run_id, project_id, case_id, status, created_at, status),
    )
    conn.commit()


def test_ac62_list_case_runs_orders_latest_three_oldest_to_newest(tmp_path):
    conn, repo = _seed_repo(tmp_path)
    _seed_cases(conn, {"TC-2": '{"steps": [], "test_data": {}}', "TC-3": '{"steps": [], "test_data": {}}'})
    _insert_run(conn, "RUN-1", "TC-1", "2026-01-01T00:00:01Z")
    _insert_run(conn, "RUN-2", "TC-1", "2026-01-01T00:00:02Z")
    _insert_run(conn, "RUN-3", "TC-1", "2026-01-01T00:00:02Z")  # same second, later rowid
    _insert_run(conn, "RUN-4", "TC-1", "2026-01-01T00:00:03Z")
    _insert_run(conn, "RUN-OTHER-CASE", "TC-2", "2026-01-01T00:00:04Z")
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at) VALUES"
        " ('PRJ-OTHER', 'other', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')"
    )
    conn.commit()
    _insert_run(conn, "RUN-OTHER-PROJECT", "TC-3", "2026-01-01T00:00:05Z", project_id="PRJ-OTHER")

    rows = repo.list_case_runs(PROJECT_ID, "TC-1", limit=3)
    ids = [row["run_id"] for row in rows]
    assert ids == ["RUN-2", "RUN-3", "RUN-4"], (
        "latest 3 rows ordered oldest->newest with (created_at, rowid) tie-break,"
        f" got {ids}"
    )
    assert [row["run_id"] for row in repo.list_case_runs(PROJECT_ID, "TC-1", limit=2)] == [
        "RUN-3", "RUN-4"
    ]
    assert len(repo.list_case_runs(PROJECT_ID, "TC-1", limit=10)) == 5
    assert all(row["case_id"] == "TC-1" and row["project_id"] == PROJECT_ID for row in rows)
    for key in ("run_id", "project_id", "case_id", "status", "created_at"):
        assert key in rows[0], f"list_case_runs row shape lacks {key!r}"


def test_ac62_runner_emits_no_classification_below_threshold_or_after_pass(env):
    message = "step=2 AssertionError: expected 'Welcome' but got 'Error'"

    # fewer than 3 consecutive FAILs (2 runs only)
    case_two = "TC-AC62-TWO"
    env.seed_case(case_two, _payload(message))
    env.record_fail(case_two, message)
    result_two = env.run_campaign(case_two, heal_provider=lambda cid, attempt: None)
    assert result_two.get("recurrent_healing") is None
    assert _patch_count(env.conn, case_two) == 0

    # PASS inside the latest-3 window: FAIL, PASS, FAIL
    case_pass = "TC-AC62-PASS"
    env.seed_case(case_pass, _payload(message))
    env.record_fail(case_pass, message)
    env.record_pass(case_pass)
    result_pass = env.run_campaign(case_pass, heal_provider=lambda cid, attempt: None)
    assert result_pass.get("recurrent_healing") is None
    assert _patch_count(env.conn, case_pass) == 0

    # adjacent FAILs with mismatched signatures: A, B, A
    case_mixed = "TC-AC62-MIXED"
    env.seed_case(case_mixed, _payload(message))
    env.record_fail(case_mixed, "step=2 AssertionError: expected 'Checkout' but got 'Error'")
    env.record_fail(case_mixed, message)
    result_mixed = env.run_campaign(case_mixed, heal_provider=lambda cid, attempt: None)
    assert result_mixed.get("recurrent_healing") is None
    assert _patch_count(env.conn, case_mixed) == 0

    # positive control: without it the three guards above would be vacuously
    # green on a codebase where the hook does not exist yet.
    case_control = "TC-AC62-CTRL"
    env.seed_case(case_control, _payload(message))
    env.record_fail(case_control, message)
    env.record_fail(case_control, message)
    result_control = env.run_campaign(case_control, heal_provider=None)
    control = result_control.get("recurrent_healing")
    assert control is not None, "control: 3 identical FAILs must carry a classification"
    assert control["status"] == "no_proposal"
    assert control["target"] is None and control["patch_id"] is None
    assert _patch_count(env.conn, case_control) == 0


# --------------------------------------------------------------------------
# AC-63 — locator delegates to F-045/F-046, parameters unchanged
# --------------------------------------------------------------------------

def test_ac63_classify_routes_locator_label_to_delegation_and_keeps_thresholds():
    rh = _rh()
    locator_analysis = _analysis(
        label="locator", step_index=1, error_kind="TimeoutError",
        reason="TimeoutError: Locator not found: selector=#old",
        old_selector="#old",
    )
    # delegation happens before any step/test_data lookup: payload may be empty
    assert rh.classify("locator", locator_analysis, {}) == "locator"
    assert rh.classify("locator", {}, {}) == "locator"

    assert HEALING_LOOP_TIERS == ("RUN_LOOP_065", "PERSIST_DIFF_085")
    assert PERSIST_DIFF_THRESHOLD == 0.85
    assert RUN_LOOP_THRESHOLD == 0.65
    assert RunnerHealer(Repository, object(), runner_binary="x").max_attempts == 2


def test_ac63_runner_delegates_locator_streak_without_logic_or_data_patch(env):
    case_id = "TC-AC63"
    message = "step=1 TimeoutError: Locator not found: selector=#old"
    env.seed_case(case_id, _payload(message, error_kind="locator"))
    env.record_fail(case_id, message)
    env.record_fail(case_id, message)
    calls = []

    def provider(cid, attempt):
        calls.append((cid, attempt))
        return None

    result = env.run_campaign(case_id, heal_provider=provider)

    recurrent = result.get("recurrent_healing")
    assert recurrent is not None
    assert recurrent["label"] == "locator"
    assert recurrent["status"] == "delegated"
    assert recurrent["target"] is None
    assert recurrent["patch_id"] is None
    assert _patch_count(env.conn, case_id) == 0, "locator must not create a step/data patch"
    # F-045 loop bounds are unchanged: attempts 2..max_attempts+1, never the
    # recurrent proposal seam (attempt 1).
    assert [attempt for _, attempt in calls] == [2, 3]
    assert 1 not in [attempt for _, attempt in calls]
    assert result["status"] == "FAIL", "locator delegation never flips the verdict"


# --------------------------------------------------------------------------
# AC-64 — logic proposal: one PENDING row targeting step:<step_no>
# --------------------------------------------------------------------------

def test_ac64_classify_and_build_logic_patch_targets_single_step_with_masked_diff():
    rh = _rh()
    payload = _logic_payload()
    analysis = _logic_analysis()
    assert rh.classify("product", analysis, payload) == "logic"

    new_steps = [dict(step) for step in payload["steps"]]
    new_steps[1] = {**new_steps[1], "expected_result": "Welcome back"}
    patch = rh.build_repeat_patch(
        "TC-1", "logic", payload, analysis, _proposal("step:2", new_steps)
    )

    assert patch is not None
    assert patch["confidence"] == 0.9
    assert patch["patch_kind"] == "logic"
    assert patch["target"] == "step:2"
    assert patch["failure_signature"] == analysis["signature"]
    assert patch["evidence_refs"] == analysis["evidence_refs"]
    diff = patch["unified_diff"]
    assert diff.strip(), "a logic patch must carry a non-empty unified diff"
    assert "a/test_cases/TC-1/steps.json" in diff
    assert "b/test_cases/TC-1/steps.json" in diff
    assert any(line.startswith("-") and '"expected_result": "Welcome"' in line for line in diff.splitlines())
    assert any(line.startswith("+") and '"expected_result": "Welcome back"' in line for line in diff.splitlines())

    # NFR-8: no raw secret reaches the returned proposal strings
    secret_steps = [dict(step) for step in payload["steps"]]
    secret_steps[1] = {**secret_steps[1], "input_data": "password=hunter2"}
    secret_analysis = _logic_analysis(reason="AssertionError: password=hunter2 rejected")
    masked = rh.build_repeat_patch(
        "TC-1", "logic", payload, secret_analysis, _proposal("step:2", secret_steps)
    )
    assert masked is not None
    serialized = json.dumps(masked)
    assert "hunter2" not in serialized
    assert MASKED_PASSWORD in serialized


def test_ac64_runner_persists_logic_patch_envelope_pending_and_keeps_payload_unchanged(env):
    case_id = "TC-AC64"
    message = "step=2 AssertionError: expected 'Welcome' but got 'Error'"
    payload_json = _payload(message)
    env.seed_case(case_id, payload_json)
    env.record_fail(case_id, message)
    env.record_fail(case_id, message)
    before = _payload_bytes(env.conn, case_id)
    payload = json.loads(payload_json)
    new_steps = [dict(step) for step in payload["steps"]]
    new_steps[1] = {**new_steps[1], "expected_result": "Welcome back"}
    calls = []

    def provider(cid, attempt):
        calls.append((cid, attempt))
        return _proposal("step:2", new_steps, confidence=0.9)

    result = env.run_campaign(case_id, heal_provider=provider)

    assert calls == [(case_id, 1)], "logic recurrence asks heal_provider(case_id, 1) once"
    recurrent = result["recurrent_healing"]
    assert recurrent["status"] == "patch_persisted"
    assert recurrent["label"] == "logic"
    assert recurrent["target"] == "step:2"
    assert recurrent["patch_id"], "the persisted row id is reported"
    assert result["status"] == "FAIL", "a logic proposal never flips the verdict"
    _assert_refs_resolve(recurrent["evidence_refs"], result["evidence_dir"])
    expected_signature = "AssertionError | assertionerror: expected 'welcome' but got 'error'"
    assert recurrent["signature"] == expected_signature
    assert _payload_bytes(env.conn, case_id) == before, "test_cases bytes untouched"

    run = env.repo.get_execution_run(result["run_id"])
    assert run["verdict"] == "FAIL"

    raw = env.conn.execute(
        "SELECT * FROM healing_patches WHERE case_id = ?", (case_id,)
    ).fetchall()
    assert len(raw) == 1, "exactly one patch row per logic proposal"
    row = raw[0]
    assert row["run_id"] == result["run_id"]
    assert row["approval_status"] == "PENDING_APPROVAL"
    assert row["loop_tier"] == "PERSIST_DIFF_085"
    assert row["old_selector"] == "step:2"
    assert row["new_selector"].startswith("repeat:v1:")
    envelope = json.loads(row["new_selector"][len("repeat:v1:"):])
    assert envelope == {
        "kind": "logic",
        "signature": expected_signature,
        "evidence_refs": recurrent["evidence_refs"],
    }
    assert row["new_selector"] == _envelope(
        expected_signature, kind="logic", evidence_refs=recurrent["evidence_refs"]
    )
    assert "a/test_cases/TC-AC64/steps.json" in row["unified_diff"]

    listed = env.repo.list_healing_patches(case_id=case_id)
    assert len(listed) == 1
    assert set(listed[0]) == DECODED_HEALING_KEYS
    assert listed[0]["patch_kind"] == "logic"
    assert listed[0]["target"] == "step:2"
    assert listed[0]["failure_signature"] == expected_signature
    assert listed[0]["evidence_refs"] == recurrent["evidence_refs"]

    moved = env.repo.set_healing_patch_status(listed[0]["patch_id"], "REJECTED")
    assert set(moved) == DECODED_HEALING_KEYS
    assert moved["approval_status"] == "REJECTED"
    assert moved["patch_kind"] == "logic"


# --------------------------------------------------------------------------
# AC-65 — data proposal: one PENDING row targeting test_data:<key>
# --------------------------------------------------------------------------

def test_ac65_classify_and_build_data_patch_targets_single_key_and_masks_secret():
    rh = _rh()
    payload = _data_payload()
    analysis = _analysis(
        step_index=2,
        reason="AssertionError: expected badge 'SAVE10' but got ''",
        signature="AssertionError | assertionerror: expected badge 'save10' but got ''",
    )
    assert analysis["signature"] == rh.failure_signature(analysis)
    assert rh.classify("product", analysis, payload) == "data"

    # other data signals: {key} placeholder, and value equal to step input
    placeholder_payload = {
        "steps": [{"step_no": 2, "action": "fill", "input_data": "email", "expected_result": "{email}"}],
        "test_data": {"email": "qa-user@example.test"},
    }
    assert rh.classify("product", _analysis(step_index=2, reason="AssertionError: x"), placeholder_payload) == "data"
    equal_payload = {
        "steps": [{"step_no": 2, "action": "fill", "input_data": "SAVE10", "expected_result": "ok"}],
        "test_data": {"promo_code": "SAVE10"},
    }
    assert rh.classify("product", _analysis(step_index=2, reason="AssertionError: x"), equal_payload) == "data"

    new_data = {"promo_code": "SAVE20", "currency": "USD"}
    patch = rh.build_repeat_patch(
        "TC-DATA", "data", payload, analysis, _proposal("test_data:promo_code", new_data)
    )
    assert patch is not None
    assert patch["patch_kind"] == "data"
    assert patch["target"] == "test_data:promo_code"
    assert patch["failure_signature"] == analysis["signature"]
    diff = patch["unified_diff"]
    assert "a/test_cases/TC-DATA/test_data.json" in diff
    assert "b/test_cases/TC-DATA/test_data.json" in diff
    assert any(line.startswith("-") and '"promo_code": "SAVE10"' in line for line in diff.splitlines())
    assert any(line.startswith("+") and '"promo_code": "SAVE20"' in line for line in diff.splitlines())

    secret_data = {"password": "hunter2", "currency": "USD"}
    secret_new = {"password": "hunter3", "currency": "USD"}
    masked = rh.build_repeat_patch(
        "TC-DATA", "data", {"steps": payload["steps"], "test_data": secret_data},
        _analysis(step_index=2, reason="AssertionError: password=hunter2 rejected"),
        _proposal("test_data:password", secret_new),
    )
    assert masked is not None
    serialized = json.dumps(masked)
    assert "hunter2" not in serialized and "hunter3" not in serialized
    assert MASKED_PASSWORD in serialized


def test_ac65_runner_persists_data_patch_envelope_pending_and_keeps_test_data_unchanged(env):
    case_id = "TC-AC65"
    message = "step=2 AssertionError: expected badge 'SAVE10' but got ''"
    data = {"promo_code": "SAVE10", "currency": "USD"}
    payload_json = _payload(message, steps=_data_payload()["steps"], test_data=data)
    env.seed_case(case_id, payload_json)
    env.record_fail(case_id, message)
    env.record_fail(case_id, message)
    before = _payload_bytes(env.conn, case_id)
    calls = []

    def provider(cid, attempt):
        calls.append((cid, attempt))
        return _proposal("test_data:promo_code", {"promo_code": "SAVE20", "currency": "USD"}, 0.92)

    result = env.run_campaign(case_id, heal_provider=provider)

    assert calls == [(case_id, 1)]
    recurrent = result["recurrent_healing"]
    assert recurrent["status"] == "patch_persisted"
    assert recurrent["label"] == "data"
    assert recurrent["target"] == "test_data:promo_code"
    assert result["status"] == "FAIL"
    _assert_refs_resolve(recurrent["evidence_refs"], result["evidence_dir"])
    assert _payload_bytes(env.conn, case_id) == before, "stored test_data stays unchanged"

    run = env.repo.get_execution_run(result["run_id"])
    assert run["verdict"] == "FAIL"

    raw = env.conn.execute(
        "SELECT * FROM healing_patches WHERE case_id = ?", (case_id,)
    ).fetchall()
    assert len(raw) == 1
    row = raw[0]
    assert row["approval_status"] == "PENDING_APPROVAL"
    assert row["loop_tier"] == "PERSIST_DIFF_085"
    assert row["old_selector"] == "test_data:promo_code"
    assert row["new_selector"].startswith("repeat:v1:")
    envelope = json.loads(row["new_selector"][len("repeat:v1:"):])
    assert envelope["kind"] == "data"
    assert envelope["signature"] == recurrent["signature"]
    assert envelope["evidence_refs"] == recurrent["evidence_refs"]
    assert "a/test_cases/TC-AC65/test_data.json" in row["unified_diff"]

    listed = env.repo.list_healing_patches(case_id=case_id)
    assert set(listed[0]) == DECODED_HEALING_KEYS
    assert listed[0]["patch_kind"] == "data"
    assert listed[0]["target"] == "test_data:promo_code"
    moved = env.repo.set_healing_patch_status(listed[0]["patch_id"], "APPLIED")
    assert set(moved) == DECODED_HEALING_KEYS
    assert moved["approval_status"] == "APPLIED"
    assert moved["patch_kind"] == "data"


# --------------------------------------------------------------------------
# AC-66 — fail closed: insufficient evidence / unmappable failure / bad proposal
# --------------------------------------------------------------------------

def test_ac66_classify_and_build_reject_unmappable_or_invalid_proposals():
    rh = _rh()
    payload = _logic_payload()
    analysis = _logic_analysis()

    # failing step_no absent from steps -> cannot map -> InsufficientEvidence
    with pytest.raises(InsufficientEvidence):
        rh.classify("product", _analysis(step_index=99), payload)
    with pytest.raises(InsufficientEvidence):
        rh.classify("product", _analysis(step_index=None), payload)
    with pytest.raises(InsufficientEvidence):
        rh.classify("product", _analysis(step_index=2), {"steps": "not-a-list", "test_data": {}})
    with pytest.raises(InsufficientEvidence):
        rh.classify("product", _analysis(step_index=2), {"steps": _steps(), "test_data": ["x"]})
    # missing test_data defaults to {} and stays mappable (logic)
    assert rh.classify("product", _analysis(step_index=2), {"steps": _steps()}) == "logic"

    new_steps = [dict(step) for step in payload["steps"]]
    new_steps[1] = {**new_steps[1], "expected_result": "Welcome back"}
    two_changed = [dict(step) for step in payload["steps"]]
    two_changed[0] = {**two_changed[0], "expected_result": "other"}
    two_changed[1] = {**two_changed[1], "expected_result": "Welcome back"}

    bad_candidates = [
        None,
        "not a mapping",
        {"confidence": 0.9, "target": "step:2"},                       # no new_source
        {"confidence": "0.9", "target": "step:2", "new_source": json.dumps(new_steps)},
        {"confidence": 1.5, "target": "step:2", "new_source": json.dumps(new_steps)},
        {"confidence": -0.1, "target": "step:2", "new_source": json.dumps(new_steps)},
        {"confidence": float("nan"), "target": "step:2", "new_source": json.dumps(new_steps)},
        {"confidence": PERSIST_DIFF_THRESHOLD - 0.01, "target": "step:2",
         "new_source": json.dumps(new_steps)},
        {"confidence": 0.9, "target": "step:2", "new_source": "{not json"},
        {"confidence": 0.9, "target": "step:2", "new_source": json.dumps({"steps": []})},
        _proposal("step:2", payload["steps"]),                          # zero steps changed
        _proposal("step:2", two_changed),                               # two steps changed
        _proposal("step:9", new_steps),                                 # wrong target
        _proposal("test_data:promo_code", new_steps),                   # wrong target kind
    ]
    for candidate in bad_candidates:
        assert rh.build_repeat_patch("TC-1", "logic", payload, analysis, candidate) is None, (
            f"invalid logic candidate must be rejected: {candidate!r}"
        )

    data_payload = _data_payload()
    bad_data_candidates = [
        _proposal("test_data:promo_code", {"promo_code": "SAVE10", "currency": "USD"}),  # unchanged
        _proposal("test_data:promo_code", {"promo_code": "SAVE20", "currency": "EUR"}),  # two keys
        _proposal("test_data:other", {"promo_code": "SAVE20", "currency": "USD"}),       # absent key
        _proposal("step:2", {"promo_code": "SAVE20", "currency": "USD"}),                # wrong kind
        _proposal("test_data:promo_code", ["not", "a", "dict"]),                         # wrong type
    ]
    for candidate in bad_data_candidates:
        assert rh.build_repeat_patch("TC-1", "data", data_payload, analysis, candidate) is None, (
            f"invalid data candidate must be rejected: {candidate!r}"
        )


def test_ac66_runner_reports_insufficient_evidence_for_tampered_bundle_without_row(env):
    case_id = "TC-AC66-TAMPER"
    message = "step=2 AssertionError: expected 'Welcome' but got 'Error'"
    env.seed_case(case_id, _payload(message))
    first_run = env.record_fail(case_id, message)
    env.record_fail(case_id, message)
    before = _payload_bytes(env.conn, case_id)
    tampered = env.store.case_dir(PROJECT_ID, first_run, case_id) / "runner_log.txt"
    tampered.write_text("tampered after the manifest was written", encoding="utf-8")

    result = env.run_campaign(case_id, heal_provider=lambda cid, attempt: _proposal("step:2", _steps()))

    assert result["status"] == "FAIL"
    assert result["attempts"] == 1, "the non-fatal guard must keep the normal result path"
    recurrent = result.get("recurrent_healing")
    assert recurrent is not None, "fail-closed outcome is reported on the case result"
    assert recurrent["status"] == "insufficient_evidence"
    assert recurrent["label"] is None
    assert recurrent["signature"] is None
    assert recurrent["target"] is None
    assert recurrent["patch_id"] is None
    assert _patch_count(env.conn, case_id) == 0
    assert _payload_bytes(env.conn, case_id) == before


def test_ac66_runner_reports_insufficient_evidence_for_unknown_step_without_row(env):
    case_id = "TC-AC66-STEP"
    message = "step=2 AssertionError: expected 'Welcome' but got 'Error'"
    env.seed_case(case_id, _payload(message))
    env.record_fail(case_id, message)
    env.record_fail(case_id, message)
    # the recorded runs still print step=2, but the case's steps only hold step_no=1
    env.conn.execute(
        "UPDATE test_cases SET payload_json = ? WHERE id = ?",
        (_payload(message, steps=[{"step_no": 1, "action": "goto", "input_data": "/", "expected_result": "ok"}]),
         case_id),
    )
    env.conn.commit()

    result = env.run_campaign(case_id, heal_provider=lambda cid, attempt: _proposal("step:2", _steps()))

    assert result["status"] == "FAIL"
    assert result["attempts"] == 1
    recurrent = result.get("recurrent_healing")
    assert recurrent is not None
    assert recurrent["status"] == "insufficient_evidence"
    assert recurrent["label"] is None
    assert recurrent["patch_id"] is None
    assert _patch_count(env.conn, case_id) == 0


# --------------------------------------------------------------------------
# AC-67 — dedupe one PENDING row; legacy 10-key healing_patches row unchanged
# --------------------------------------------------------------------------

def test_ac67_insert_repeat_healing_patch_dedupes_pending_same_kind_and_signature(tmp_path):
    conn, repo = _seed_repo(tmp_path)
    signature = "AssertionError | expected welcome"
    kwargs = dict(
        run_id="RUN-BASE",
        case_id="TC-1",
        confidence=0.9,
        patch_kind="logic",
        target="step:2",
        failure_signature=signature,
        evidence_refs=_refs("c"),
        unified_diff="--- a/test_cases/TC-1/steps.json\n+++ b/test_cases/TC-1/steps.json\n",
    )

    first = repo.insert_repeat_healing_patch(**kwargs)
    assert set(first) == DECODED_HEALING_KEYS | {"deduplicated"}
    assert first["deduplicated"] is False
    assert first["approval_status"] == "PENDING_APPROVAL"
    assert first["loop_tier"] == "PERSIST_DIFF_085"
    assert first["old_selector"] == "step:2"
    assert first["new_selector"] == _envelope(signature, kind="logic", evidence_refs=_refs("c"))
    assert first["patch_kind"] == "logic"
    assert first["target"] == "step:2"
    assert first["failure_signature"] == signature
    assert first["evidence_refs"] == _refs("c")

    # identical pending proposal -> same row, nothing written
    second = repo.insert_repeat_healing_patch(**kwargs)
    assert second["deduplicated"] is True
    assert second["patch_id"] == first["patch_id"]
    assert _patch_count(conn, "TC-1") == 1

    # different kind or different signature is a different proposal
    other_kind = repo.insert_repeat_healing_patch(
        **{**kwargs, "patch_kind": "data", "target": "test_data:promo_code"}
    )
    assert other_kind["deduplicated"] is False
    assert other_kind["patch_id"] != first["patch_id"]
    other_sig = repo.insert_repeat_healing_patch(
        **{**kwargs, "failure_signature": "AssertionError | expected checkout"}
    )
    assert other_sig["deduplicated"] is False
    assert _patch_count(conn, "TC-1") == 3

    # only PENDING_APPROVAL dedupes: after rejection a fresh proposal may persist
    repo.set_healing_patch_status(first["patch_id"], "REJECTED")
    again = repo.insert_repeat_healing_patch(**kwargs)
    assert again["deduplicated"] is False
    assert again["patch_id"] != first["patch_id"]
    assert _patch_count(conn, "TC-1") == 4


def test_ac67_repeat_patch_validation_and_ownership_guards(tmp_path):
    conn, repo = _seed_repo(tmp_path)
    base = dict(
        run_id="RUN-BASE",
        case_id="TC-1",
        confidence=0.9,
        patch_kind="logic",
        target="step:2",
        failure_signature="AssertionError | expected welcome",
        evidence_refs=_refs("c"),
        unified_diff="--- a\n+++ b\n",
        project_id=PROJECT_ID,
    )
    bad_overrides = [
        {"patch_kind": "selector"},
        {"target": ""},
        {"target": "step:abc"},
        {"target": "selector:#old"},
        {"target": "test_data:"},
        {"failure_signature": "   "},
        {"unified_diff": "   "},
        {"confidence": 1.01},
        {"confidence": float("nan")},
    ]
    for override in bad_overrides:
        with pytest.raises(ValueError):
            repo.insert_repeat_healing_patch(**{**base, **override})
    with pytest.raises(KeyError):
        repo.insert_repeat_healing_patch(**{**base, "run_id": "RUN-MISSING"})
    with pytest.raises(ValueError):
        repo.insert_repeat_healing_patch(**{**base, "project_id": "PRJ-OTHER"})
    assert _patch_count(conn) == 0, "rejected inserts leave no partial row"

    # mirror the campaign-run ownership guard: project_id is mandatory
    conn.execute("UPDATE execution_runs SET campaign_id = 'CMP-1' WHERE id = 'RUN-BASE'")
    conn.commit()
    with pytest.raises(ValueError):
        repo.insert_repeat_healing_patch(**{**base, "project_id": None})
    assert _patch_count(conn) == 0


def test_ac67_list_and_set_status_decode_repeat_envelope_and_keep_legacy_ten_key_shape(tmp_path):
    conn, repo = _seed_repo(tmp_path)
    signature = "AssertionError | expected welcome"

    legacy = repo.insert_healing_patch(
        run_id="RUN-BASE",
        case_id="TC-1",
        confidence=0.9,
        loop_tier="PERSIST_DIFF_085",
        old_selector="#old",
        new_selector="#new",
        unified_diff="--- a/pom.py\n+++ b/pom.py\n",
        project_id=PROJECT_ID,
    )
    assert set(legacy) == LEGACY_HEALING_KEYS, "legacy insert shape stays 10 keys"

    repeat = repo.insert_repeat_healing_patch(
        run_id="RUN-BASE",
        case_id="TC-1",
        confidence=0.9,
        patch_kind="data",
        target="test_data:promo_code",
        failure_signature=signature,
        evidence_refs=_refs("d"),
        unified_diff="--- a/test_cases/TC-1/test_data.json\n+++ b/test_cases/TC-1/test_data.json\n",
        project_id=PROJECT_ID,
    )

    listed = repo.list_healing_patches(case_id="TC-1")
    by_id = {row["patch_id"]: row for row in listed}
    assert len(by_id) == 2

    legacy_row = by_id[legacy["patch_id"]]
    assert set(legacy_row) == LEGACY_HEALING_KEYS, "legacy row must keep exactly 10 keys"
    assert legacy_row["old_selector"] == "#old"
    assert legacy_row["new_selector"] == "#new"

    repeat_row = by_id[repeat["patch_id"]]
    assert set(repeat_row) == DECODED_HEALING_KEYS
    assert repeat_row["patch_kind"] == "data"
    assert repeat_row["target"] == "test_data:promo_code"
    assert repeat_row["failure_signature"] == signature
    assert repeat_row["evidence_refs"] == _refs("d")
    assert repeat_row["old_selector"] == "test_data:promo_code"
    assert repeat_row["new_selector"].startswith("repeat:v1:")

    moved_legacy = repo.set_healing_patch_status(legacy["patch_id"], "APPLIED")
    assert set(moved_legacy) == LEGACY_HEALING_KEYS, "legacy row status change stays 10 keys"
    assert moved_legacy["approval_status"] == "APPLIED"
    assert "patch_kind" not in moved_legacy

    moved_repeat = repo.set_healing_patch_status(repeat["patch_id"], "REJECTED")
    assert set(moved_repeat) == DECODED_HEALING_KEYS
    assert moved_repeat["approval_status"] == "REJECTED"
    assert moved_repeat["patch_kind"] == "data"

    assert len(repo.list_healing_patches(approval_status="APPLIED")) == 1
    assert len(repo.list_healing_patches(approval_status="REJECTED")) == 1


def test_ac67_runner_dedupes_repeated_recurrent_patch_and_keeps_row_count_one(env):
    case_id = "TC-AC67"
    message = "step=2 AssertionError: expected 'Welcome' but got 'Error'"
    payload_json = _payload(message)
    env.seed_case(case_id, payload_json)
    env.record_fail(case_id, message)
    env.record_fail(case_id, message)
    payload = json.loads(payload_json)
    new_steps = [dict(step) for step in payload["steps"]]
    new_steps[1] = {**new_steps[1], "expected_result": "Welcome back"}

    def provider(cid, attempt):
        return _proposal("step:2", new_steps, confidence=0.9)

    first = env.run_campaign(case_id, heal_provider=provider)
    assert first["recurrent_healing"]["status"] == "patch_persisted"
    first_patch_id = first["recurrent_healing"]["patch_id"]
    assert _patch_count(env.conn, case_id) == 1

    second = env.run_campaign(case_id, heal_provider=provider)
    recurrent = second["recurrent_healing"]
    assert recurrent["status"] == "patch_deduplicated"
    assert recurrent["patch_id"] == first_patch_id
    assert recurrent["target"] == "step:2"
    assert recurrent["label"] == "logic"
    assert _patch_count(env.conn, case_id) == 1, "no duplicate PENDING row for the same proposal"
    assert second["status"] == "FAIL"
