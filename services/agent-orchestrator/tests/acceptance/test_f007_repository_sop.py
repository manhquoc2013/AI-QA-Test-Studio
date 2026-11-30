"""F-007 acceptance oracles — repository layer & SOP Pydantic models (§3, §4.2, §4.3, §11, §12).

Wave 1: authored from the spec before implementation; expected red until app.models/app.repository ship.
"""
import json

import pytest
from pydantic import ValidationError

from app.models.sop import SopArtifact, TestCase
from app.repository.fts import rebuild_fts
from app.repository.repo import Repository
from app.storage import initialize_schema, open_connection
from spec_data import EXAMPLE_ARTIFACT_42, make_artifact, make_case, seed_project


def _save(conn, artifact_dict):
    Repository(conn).save_artifact(SopArtifact.model_validate(artifact_dict))


def test_ac13_save_artifact_links_and_unbound_status(tmp_path):
    conn = open_connection(tmp_path / "ac13.db")
    initialize_schema(conn)
    seed_project(conn, "proj-web-portal")
    _save(conn, EXAMPLE_ARTIFACT_42)

    story = conn.execute("SELECT id, code, title, project_id FROM test_stories").fetchone()
    assert story == (
        "ST-AUTH-01",
        "ST-AUTH-01",
        "Đăng nhập hệ thống bằng tài khoản và xác thực OTP",
        "proj-web-portal",
    )
    scenario = conn.execute("SELECT id, story_id, code FROM test_scenarios").fetchone()
    assert scenario == ("SC-AUTH-01-02", "ST-AUTH-01", "SC-AUTH-01-02")
    case = conn.execute("SELECT id, scenario_id, binding_status, payload_json FROM test_cases").fetchone()
    assert case[0] == "TC-AUTH-005" and case[1] == "SC-AUTH-01-02" and case[2] == "UNBOUND"
    payload = json.loads(case[3])
    for key in ("preconditions", "steps", "test_data", "postconditions"):
        assert key in payload

    # a case submitted with binding_status='BOUND' must still persist as 'UNBOUND' (§3, §11 GĐ1)
    bound = make_artifact("proj-web-portal", [("ST-B", [("SC-B", ["TC-BOUND-1"])])])
    bound["stories"][0]["scenarios"][0]["test_cases"][0]["binding_status"] = "BOUND"
    _save(conn, bound)
    assert conn.execute(
        "SELECT binding_status FROM test_cases WHERE id='TC-BOUND-1'"
    ).fetchone()[0] == "UNBOUND"


def test_ac14_invalid_case_missing_steps_or_bad_test_type_rejected_nothing_written(tmp_path):
    conn = open_connection(tmp_path / "ac14.db")
    initialize_schema(conn)

    missing_steps = make_case("TC-NO-STEPS")
    missing_steps.pop("steps")
    with pytest.raises(ValidationError):
        TestCase.model_validate(missing_steps)

    with pytest.raises(ValidationError):
        TestCase.model_validate(make_case("TC-BAD-TYPE", test_type="smoke"))  # outside §3 Step-4 list

    assert conn.execute("SELECT COUNT(*) FROM test_cases").fetchone()[0] == 0


def test_ac15_example_artifact_roundtrip_preserves_all_fields():
    dumped = SopArtifact.model_validate(EXAMPLE_ARTIFACT_42).model_dump(mode="json")
    source = EXAMPLE_ARTIFACT_42["stories"][0]["scenarios"][0]["test_cases"][0]
    case = dumped["stories"][0]["scenarios"][0]["test_cases"][0]
    assert case["preconditions"] == source["preconditions"]
    assert case["test_data"] == source["test_data"]
    assert case["steps"] == source["steps"]
    assert case["postconditions"] == source["postconditions"]
    assert case["automation_ref"] == source["automation_ref"]
    assert case["title"] == source["title"] and case["objective"] == source["objective"]
    assert case["test_type"] == "negative" and case["priority"] == "High"


def test_ac16_review_flag_persists_verified_and_assumption_needs_review(tmp_path):
    conn = open_connection(tmp_path / "ac16.db")
    initialize_schema(conn)
    seed_project(conn, "P")

    ambiguous = make_artifact("P", [("ST-A", [("SC-A", ["TC-AMB-1"])])])
    ambiguous["stories"][0]["scenarios"][0]["test_cases"][0]["review_flag"] = "ASSUMPTION_NEEDS_REVIEW"
    _save(conn, ambiguous)

    explicit = make_artifact("P", [("ST-B", [("SC-B", ["TC-CLR-1"])])])
    explicit["stories"][0]["scenarios"][0]["test_cases"][0]["review_flag"] = "VERIFIED"
    _save(conn, explicit)

    stored = dict(conn.execute("SELECT id, review_flag FROM test_cases").fetchall())
    assert stored == {"TC-AMB-1": "ASSUMPTION_NEEDS_REVIEW", "TC-CLR-1": "VERIFIED"}


def test_ac17_fts5_match_rank_and_diacritic_insensitive(tmp_path):
    conn = open_connection(tmp_path / "ac17.db")
    initialize_schema(conn)
    seed_project(conn, "P")
    conn.execute(
        "INSERT INTO source_documents (id, project_id, title, source_type, created_at)"
        " VALUES ('D1','P','Doc','markdown','2026-11-30T00:00:00Z')"
    )
    conn.execute(
        "INSERT INTO document_chunks (id, doc_id, project_id, section_path, content)"
        " VALUES ('C1','D1','P','/login','Tài khoản hợp lệ đang ở bước nhập mã OTP 6 chữ số')"
    )
    conn.execute(
        "INSERT INTO document_chunks_fts (chunk_id, project_id, section_path, content)"
        " VALUES ('C1','P','/login','Tài khoản hợp lệ đang ở bước nhập mã OTP 6 chữ số')"
    )
    conn.commit()
    rebuild_fts(conn)

    repo = Repository(conn)
    hits = repo.search_chunks("P", "tai khoan", limit=10)  # no diacritics vs indexed 'Tài khoản'
    assert any(hit["chunk_id"] == "C1" for hit in hits)
    matching = next(hit for hit in hits if hit["chunk_id"] == "C1")
    assert matching["rank"] is not None
    assert repo.search_chunks("P", "zzznoterm", limit=10) == []


def test_ac18_load_tree_reconstructs_hierarchy_exactly(tmp_path):
    conn = open_connection(tmp_path / "ac18.db")
    initialize_schema(conn)
    seed_project(conn, "P")
    spec = [
        ("ST-A", [("SC-A1", ["TC-A11", "TC-A12"]), ("SC-A2", ["TC-A21"])]),
        ("ST-B", [("SC-B1", ["TC-B11", "TC-B12", "TC-B13"])]),
    ]
    _save(conn, make_artifact("P", spec))

    tree = Repository(conn).load_tree("P")
    stories = {story["id"]: story for story in tree["stories"]}
    assert set(stories) == {"ST-A", "ST-B"}

    scenarios_a = {scn["id"]: scn for scn in stories["ST-A"]["scenarios"]}
    assert set(scenarios_a) == {"SC-A1", "SC-A2"}
    assert all(scn["story_id"] == "ST-A" for scn in scenarios_a.values())
    assert {c["id"] for c in scenarios_a["SC-A1"]["cases"]} == {"TC-A11", "TC-A12"}
    assert all(c["scenario_id"] == "SC-A1" for c in scenarios_a["SC-A1"]["cases"])
    assert {c["id"] for c in scenarios_a["SC-A2"]["cases"]} == {"TC-A21"}

    scenarios_b = stories["ST-B"]["scenarios"]
    assert len(scenarios_b) == 1 and scenarios_b[0]["story_id"] == "ST-B"
    assert {c["id"] for c in scenarios_b[0]["cases"]} == {"TC-B11", "TC-B12", "TC-B13"}
    assert all(c["scenario_id"] == "SC-B1" for c in scenarios_b[0]["cases"])


def test_ac19_binding_status_and_review_flag_enums_and_defaults():
    assert TestCase.model_validate(make_case("TC-ENUM")).binding_status == "UNBOUND"  # default

    for status in ("UNBOUND", "BOUND"):
        assert TestCase.model_validate(make_case("TC-S", binding_status=status)).binding_status == status
    with pytest.raises(ValidationError):
        TestCase.model_validate(make_case("TC-S", binding_status="STUCK"))

    for flag in ("VERIFIED", "ASSUMPTION_NEEDS_REVIEW"):
        assert TestCase.model_validate(make_case("TC-F", review_flag=flag)).review_flag == flag
    with pytest.raises(ValidationError):
        TestCase.model_validate(make_case("TC-F", review_flag="MAYBE"))
