"""F-046 acceptance oracles — failure triage: product vs locator (AC-47..AC-50).

Wave 1: authored before implementation; expected red until ``app.agents.analyzer``
ships.

Oracle contract pinned here (see ``qa/07-qa-report-w1.md``):

    from app.agents.analyzer import Analyzer, InsufficientEvidence

    Analyzer(evidence_store).analyze(project_id, run_id, case_id) -> {
        "label": "product" | "locator",     # closed set
        "step_index": int,
        "error_kind": str,
        "reason": str,                      # non-empty human reason
        "evidence_refs": [{"file": str, "sha256": str}, ...],
        "old_selector": str | None,         # extracted for locator failures only
    }

The bundle is the Q-07 evidence directory written by ``EvidenceStore``; the
failing step is the recorded ``log`` file ``error.log``. No bundle entry, a
missing file or a sha256 mismatch raises ``InsufficientEvidence`` whose
``.code`` is ``"insufficient_evidence"`` (BR-15/BR-16).
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from app.agents.analyzer import Analyzer, InsufficientEvidence
from app.evidence.store import EvidenceStore

PROJECT_ID = "proj-analyzer"
RUN_ID = "run-analyzer"

PRODUCT_MESSAGES = [
    ("AssertionError: expected text 'Welcome' but got 'Error 500'", 2),
    ("AssertionError: expected total 100.00 but got 99.99", 5),
    ("AssertionError: expected 3 rows in the order table but got 0", 4),
    ("AssertionError: page title expected 'Dashboard' but got 'Login'", 1),
    ("AssertionError: expected badge 'Approved' but got 'Rejected'", 6),
    ("AssertionError: expected currency USD but got EUR", 3),
    ("AssertionError: expected redirect to /orders but got /login", 2),
    ("AssertionError: expected 12 items in cart but got 11", 7),
    ("AssertionError: expected JSON field status='ok' but got 'error'", 2),
    ("AssertionError: expected error banner for an empty email but none appeared", 4),
]

LOCATOR_MESSAGES = [
    ("TimeoutError: Locator not found: selector=#login-submit after 5000ms", 1, "#login-submit"),
    ("TimeoutError: Locator not found: selector=[data-test=checkout] after 5000ms", 3, "[data-test=checkout]"),
    ("NoSuchElementException: Locator not found: selector=.cart-total", 5, ".cart-total"),
    ("TimeoutError: Locator not found: selector=button:has-text('Pay') after 5000ms", 6, "button:has-text('Pay')"),
    ("StaleElementReference: Locator not found: selector=#row-7", 4, "#row-7"),
    ("TimeoutError: Locator not found: selector=input[name=email] after 5000ms", 2, "input[name=email]"),
    ("NoSuchElementException: Locator not found: selector=.toast-success", 8, ".toast-success"),
    ("TimeoutError: Locator not found: selector=#modal-close after 5000ms", 3, "#modal-close"),
    ("StaleElementReference: Locator not found: selector=.sidebar > li:nth-child(2)", 7, ".sidebar > li:nth-child(2)"),
    ("TimeoutError: Locator not found: selector=text='Confirm order' after 5000ms", 9, "text='Confirm order'"),
]


def _log_text(step: int, message: str) -> str:
    return f"step={step} {message}\n"


@pytest.fixture()
def store(tmp_path):
    return EvidenceStore(tmp_path / "evidence")


def _record(store: EvidenceStore, case_id: str, text: str) -> Path:
    record = store.record_text(
        kind="log", filename="error.log", text=text,
        project_id=PROJECT_ID, run_id=RUN_ID, case_id=case_id,
    )
    return store.case_dir(PROJECT_ID, RUN_ID, case_id) / record.filename


def _analyzer(store):
    return Analyzer(store)


# --------------------------------------------------------------------------
# AC-47 — the 20-case labelled set, 20/20, deterministically
# --------------------------------------------------------------------------

def test_ac47_twenty_labelled_failures_are_classified_20_out_of_20(store):
    fixtures = [(f"TC-P{index:02d}", "product", step, message)
                for index, (message, step) in enumerate(PRODUCT_MESSAGES, start=1)]
    fixtures += [(f"TC-L{index:02d}", "locator", step, message)
                 for index, (message, step, _selector) in enumerate(LOCATOR_MESSAGES, start=1)]
    for case_id, _label, step, message in fixtures:
        _record(store, case_id, _log_text(step, message))

    labels = {}
    for case_id, _label, _step, _message in fixtures:
        result = _analyzer(store).analyze(PROJECT_ID, RUN_ID, case_id)
        assert result["label"] in {"product", "locator"}, f"{case_id}: label outside the closed set"
        labels[case_id] = result["label"]

    mismatched = [
        (case_id, expected, labels[case_id])
        for case_id, expected, _step, _message in fixtures
        if labels[case_id] != expected
    ]
    assert not mismatched, f"AC-47 requires 20/20, mismatches: {mismatched}"
    assert len(labels) == 20


def test_ac47_same_input_twice_gives_the_same_label(store):
    _record(store, "TC-DET", _log_text(3, LOCATOR_MESSAGES[0][0]))
    first = _analyzer(store).analyze(PROJECT_ID, RUN_ID, "TC-DET")
    second = _analyzer(store).analyze(PROJECT_ID, RUN_ID, "TC-DET")
    assert first == second


# --------------------------------------------------------------------------
# AC-48 — every label carries resolvable evidence; no evidence is a typed error
# --------------------------------------------------------------------------

def test_ac48_labels_point_at_evidence_whose_sha256_matches_the_file(store):
    path = _record(store, "TC-EV", _log_text(4, LOCATOR_MESSAGES[2][0]))
    result = _analyzer(store).analyze(PROJECT_ID, RUN_ID, "TC-EV")

    assert result["evidence_refs"], "a label without evidence_refs is not allowed"
    for ref in result["evidence_refs"]:
        assert ref["sha256"], "each evidence ref carries its sha256"
        target = path.parent / ref["file"]
        assert target.is_file(), f"evidence ref {ref['file']} does not resolve inside the bundle"
        assert hashlib.sha256(target.read_bytes()).hexdigest() == ref["sha256"]

    assert isinstance(result["step_index"], int) and result["step_index"] == 4
    assert result["error_kind"], "error_kind is required by the locator handoff to F-045"
    assert result["reason"].strip(), "a label needs a human-readable reason"


def test_ac48_bundle_without_evidence_raises_insufficient_evidence(store):
    with pytest.raises(InsufficientEvidence) as empty:
        _analyzer(store).analyze(PROJECT_ID, RUN_ID, "TC-EMPTY")
    assert empty.value.code == "insufficient_evidence"


def test_ac48_evidence_file_deleted_after_recording_is_insufficient(store):
    path = _record(store, "TC-GONE", _log_text(1, PRODUCT_MESSAGES[0][0]))
    path.unlink()

    with pytest.raises(InsufficientEvidence) as stale:
        _analyzer(store).analyze(PROJECT_ID, RUN_ID, "TC-GONE")
    assert stale.value.code == "insufficient_evidence", "a dangling manifest entry is not evidence"


# --------------------------------------------------------------------------
# AC-49 — the locator hand-off to F-045 is complete, and nothing is written
# --------------------------------------------------------------------------

def test_ac49_locator_result_carries_the_selector_and_writes_no_source(store, tmp_path):
    pom = tmp_path / "pom" / "checkout_page.py"
    pom.parent.mkdir()
    pom.write_text('PAY = "button:has-text(\'Pay now\')"\n', encoding="utf-8")
    before = hashlib.sha256(pom.read_bytes()).hexdigest()
    message, step, selector = LOCATOR_MESSAGES[3]
    _record(store, "TC-HANDOFF", _log_text(step, message))

    result = _analyzer(store).analyze(PROJECT_ID, RUN_ID, "TC-HANDOFF")

    assert result["label"] == "locator"
    assert result["step_index"] == step
    assert result["old_selector"] == selector
    assert result["error_kind"], "error_kind drives the healer's locator/timeout branch"
    assert hashlib.sha256(pom.read_bytes()).hexdigest() == before, "the Analyzer never edits source"


# --------------------------------------------------------------------------
# AC-50 — a product failure keeps its FAIL verdict and suggests no patch
# --------------------------------------------------------------------------

def test_ac50_product_failure_keeps_fail_and_creates_no_patch(store, tmp_path):
    from app.repository.repository import Repository
    from app.storage import initialize_schema, open_connection

    conn = open_connection(tmp_path / "qa.sqlite")
    initialize_schema(conn)
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (PROJECT_ID, "analyzer", "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
    )
    conn.execute(
        "INSERT INTO test_stories (id, project_id, code, title, created_at)"
        " VALUES ('S1', ?, 'S1', 'story', '2026-01-01T00:00:00Z')", (PROJECT_ID,),
    )
    conn.execute(
        "INSERT INTO test_scenarios (id, story_id, code, title, created_at)"
        " VALUES ('SC1', 'S1', 'SC1', 'scenario', '2026-01-01T00:00:00Z')"
    )
    conn.execute(
        "INSERT INTO test_cases (id, scenario_id, code, title, test_type, priority, payload_json,"
        " updated_at) VALUES ('TC-PROD', 'SC1', 'TC-PROD', 'case', 'e2e', 'P1', '{}',"
        " '2026-01-01T00:00:00Z')"
    )
    conn.execute(
        "INSERT INTO execution_runs (id, project_id, case_id, runner_type, status, exit_code,"
        " duration_ms, verdict, created_at) VALUES ('RUN-PROD', ?, 'TC-PROD', 'playwright',"
        " 'completed', 1, 10, 'FAIL', '2026-01-01T00:00:00Z')",
        (PROJECT_ID,),
    )
    conn.commit()
    repo = Repository(conn)

    _record(store, "TC-PROD", _log_text(2, PRODUCT_MESSAGES[0][0]))
    result = _analyzer(store).analyze(PROJECT_ID, RUN_ID, "TC-PROD")

    assert result["label"] == "product"
    assert result["old_selector"] is None, "a product failure proposes no selector"
    run = repo.get_execution_run("RUN-PROD")
    assert run["verdict"] == "FAIL", "the Analyzer never flips a product FAIL"
    assert conn.execute("SELECT COUNT(*) AS n FROM healing_patches").fetchone()["n"] == 0
    conn.close()
