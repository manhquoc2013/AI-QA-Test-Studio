"""M-033/F-110 AC-2, AC-3 — ISO 29119 content/order/Unicode and execution results.

Wave-1 oracle driven through the export route; pre-dev failure is a clean 404
assertion, not a collection error.
"""
from __future__ import annotations

import hashlib
import re

from m033_oracle_support import (
    AUTH,
    FORMATS,
    append_manifest,
    assert_valid_document,
    client_for,
    fresh_db,
    manifest_entry,
    record_bundle,
    seed_case,
    seed_project,
    seed_run,
    seed_tree,
)


def _get(client, project_id: str, fmt: str):
    return client.get(f"/projects/{project_id}/exports/{fmt}", headers=AUTH)


def test_f110_ac2_iso29119_case_spec_content_order_unicode(tmp_path):
    conn, app = fresh_db(tmp_path)
    try:
        seed_tree(conn, "P1")
        with client_for(app) as client:
            for fmt in FORMATS:
                response = _get(client, "P1", fmt)
                assert response.status_code == 200, (fmt, response.status_code)
                text = assert_valid_document(fmt, response.content, "P1")
                # ISO 29119 Test Case Specification fields for CASE-01
                for marker in (
                    "CASE-01",
                    "TC-01",
                    "Đăng nhập hệ thống — mật khẩu sai",
                    "OBJ-C01",
                    "functional",
                    "P2",
                    "PRE-C01",
                    "STEP1-ACT-C01",
                    "STEP1-EXP-C01",
                    "STEP2-ACT-C01",
                    "STEP2-EXP-C01",
                    "POST-C01",
                    "OBJ-C02",
                    "OBJ-C03",
                ):
                    assert marker in text, f"{fmt}: missing marker {marker!r}"
                # stable story -> scenario -> case order with context titles
                p1 = text.find("TC-01")
                p2 = text.find("TC-02")
                p3 = text.find("TC-03")
                assert 0 <= p1 < p2 < p3, (fmt, p1, p2, p3)
                story1 = text.find("ST-01")
                assert 0 <= story1 < p1, f"{fmt}: story context must precede its cases"
                assert "Thanh toán" in text and "Thanh toán thẻ" in text, fmt
                assert text.find("ST-02") >= 0 and text.find("SC-03") >= 0
                # steps keep their order inside the first case block
                block = text[p1:p2] if p2 > p1 else text[p1:]
                seq = [
                    block.find(m)
                    for m in (
                        "STEP1-ACT-C01",
                        "STEP1-EXP-C01",
                        "STEP2-ACT-C01",
                        "STEP2-EXP-C01",
                    )
                ]
                assert all(pos >= 0 for pos in seq), (fmt, seq)
                assert seq == sorted(seq), (fmt, seq)
    finally:
        conn.close()


def test_f110_ac3_execution_results_latest_run_evidence_and_status_counts(tmp_path):
    root = tmp_path / "evidence"
    conn, app = fresh_db(tmp_path)
    try:
        # project P1: PASS with two runs + bundle, PENDING with no run, FAIL no bundle
        seed_project(conn, "P1", evidence_root_dir=str(root))
        conn.execute(
            "INSERT INTO test_stories (id, project_id, code, title, description, created_at)"
            " VALUES ('ST-R1', 'P1', 'ST-R1', 'Runs', 'runs', ?)",
            ("2026-01-01T00:00:00Z",),
        )
        conn.execute(
            "INSERT INTO test_scenarios (id, story_id, code, title, description, created_at)"
            " VALUES ('SC-R1', 'ST-R1', 'SC-R1', 'Runs', 'runs', ?)",
            ("2026-01-01T00:00:00Z",),
        )
        conn.commit()
        seed_case(
            conn,
            "P1",
            "CASE-01",
            scenario_id="SC-R1",
            code="TC-01",
            title="Passing case",
            objective="OBJ-1",
            last_run_status="PASS",
        )
        seed_case(
            conn,
            "P1",
            "CASE-02",
            scenario_id="SC-R1",
            code="TC-02",
            title="Never run case",
            objective="OBJ-2",
            last_run_status="PENDING",
        )
        seed_case(
            conn,
            "P1",
            "CASE-03",
            scenario_id="SC-R1",
            code="TC-03",
            title="Failing case",
            objective="OBJ-3",
            last_run_status="FAIL",
        )
        case_dir = record_bundle(
            root,
            "P1",
            "run-new",
            "CASE-01",
            [
                ("screenshot", "screen.png", b"png-bytes"),
                ("video", "clip.webm", b"webm-bytes"),
                ("trace", "trace.zip", b"trace-bytes"),
                ("log", "stdout.log", b"SECRET-LOG-BODY"),
            ],
        )
        # tampered entry: hash mismatch after recording
        (case_dir / "tampered.png").write_bytes(b"tampered-bytes")
        append_manifest(case_dir, manifest_entry("screenshot", "tampered.png", b"other-bytes"))
        # unsafe name and zero-byte video are never valid evidence entries
        (case_dir / "empty.webm").write_bytes(b"")
        append_manifest(case_dir, manifest_entry("video", "empty.webm", b""))
        append_manifest(
            case_dir,
            {
                "kind": "screenshot",
                "file": "../escape.png",
                "sha256": hashlib.sha256(b"png-bytes").hexdigest(),
                "size": len(b"png-bytes"),
            },
        )
        seed_run(
            conn,
            "P1",
            "run-old",
            "CASE-01",
            status="FAIL",
            created_at="2026-01-01T00:00:00Z",
            evidence_dir=str(root / "P1" / "run-old" / "CASE-01"),
        )
        seed_run(
            conn,
            "P1",
            "run-new",
            "CASE-01",
            status="PASS",
            created_at="2026-01-02T00:00:00Z",
            evidence_dir=str(case_dir),
            verdict="PASS",
        )
        seed_run(
            conn,
            "P1",
            "run-fail",
            "CASE-03",
            status="FAIL",
            created_at="2026-01-03T00:00:00Z",
            evidence_dir=str(root / "P1" / "run-fail" / "CASE-03"),
            verdict="FAIL",
        )

        # project P2: same-timestamp tie-break (later rowid wins)
        seed_project(conn, "P2")
        conn.execute(
            "INSERT INTO test_stories (id, project_id, code, title, description, created_at)"
            " VALUES ('ST-T2', 'P2', 'ST-T2', 'Tie', 'tie', ?)",
            ("2026-01-01T00:00:00Z",),
        )
        conn.execute(
            "INSERT INTO test_scenarios (id, story_id, code, title, description, created_at)"
            " VALUES ('SC-T2', 'ST-T2', 'SC-T2', 'Tie', 'tie', ?)",
            ("2026-01-01T00:00:00Z",),
        )
        conn.commit()
        seed_case(
            conn,
            "P2",
            "CASE-TIE",
            scenario_id="SC-T2",
            code="TC-TIE",
            title="Tie case",
            objective="OBJ-T",
            last_run_status="PASS",
        )
        seed_run(
            conn, "P2", "run-tie-early", "CASE-TIE", status="FAIL",
            created_at="2026-01-04T00:00:00Z",
        )
        seed_run(
            conn, "P2", "run-tie-late", "CASE-TIE", status="PASS",
            created_at="2026-01-04T00:00:00Z",
        )

        with client_for(app) as client:
            for fmt in FORMATS:
                response = _get(client, "P1", fmt)
                assert response.status_code == 200, (fmt, response.status_code)
                text = assert_valid_document(fmt, response.content, "P1")
                assert "run-new" in text and "2026-01-02" in text, fmt
                assert "run-old" not in text, f"{fmt}: latest run must win"
                assert "run-fail" in text and "2026-01-03" in text, fmt
                lower = text.lower()
                assert "no run" in lower, f"{fmt}: PENDING case must say no run"
                assert lower.count("no evidence") >= 2, fmt
                for name in ("screen.png", "clip.webm", "trace.zip", "stdout.log"):
                    assert name in text, f"{fmt}: verified evidence {name} missing"
                for forbidden in ("tampered.png", "escape.png", "empty.webm", "SECRET-LOG-BODY"):
                    assert forbidden not in text, f"{fmt}: leaked {forbidden}"
                assert str(tmp_path) not in text, f"{fmt}: absolute path leaked"
                # status counts: PASS 1, FAIL 1, NOT_RUN 1, total 3
                assert re.search(r"PASS\D{0,12}1", text), f"{fmt}: PASS count wrong"
                assert re.search(r"FAIL\D{0,12}1", text), f"{fmt}: FAIL count wrong"
                assert re.search(r"NOT[_ ]RUN\D{0,12}1", text), f"{fmt}: NOT_RUN count wrong"
                assert re.search(r"(?i)total\D{0,12}3", text), f"{fmt}: total wrong"

            tie = _get(client, "P2", "md")
            assert tie.status_code == 200, tie.status_code
            tie_text = tie.content.decode("utf-8")
            assert "run-tie-late" in tie_text and "run-tie-early" not in tie_text
    finally:
        conn.close()
