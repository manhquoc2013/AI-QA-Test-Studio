"""Gap tests (full-system-review-20261217): API body and precondition error paths.

Covers the workbench body parser with malformed/non-object JSON (must be 422
``invalid_body`` and write nothing) and the settings ``If-Match`` ETag parser
boundary matrix.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api.server import create_app
from app.api.settings_router import _parse_if_match
from app.storage.db import open_connection

HEADERS = {"Authorization": "Bearer s3cret"}


def test_create_project_rejects_malformed_and_non_object_bodies_as_422(tmp_path):
    conn = open_connection(tmp_path / "projects-body.db")
    app = create_app(connection=conn, token="s3cret")
    try:
        with TestClient(app) as client:
            cases = [
                {"content": b"{not json", "headers": {**HEADERS, "Content-Type": "application/json"}},
                {"content": b"[]", "headers": {**HEADERS, "Content-Type": "application/json"}},
                {"content": b'"name"', "headers": {**HEADERS, "Content-Type": "application/json"}},
                {"content": b"", "headers": {**HEADERS, "Content-Type": "application/json"}},
            ]
            for case in cases:
                refused = client.post("/projects", content=case["content"], headers=case["headers"])
                assert refused.status_code == 422, (case["content"], refused.text)
                detail = refused.json()["detail"]
                assert detail["code"] == "invalid_body"
                assert detail["field"] == "body"
            assert app.state.repository.list_projects() == []
    finally:
        conn.close()


def test_parse_if_match_accepts_only_the_contract_forms():
    assert _parse_if_match('"3"') == 3
    assert _parse_if_match('W/"3"') == 3
    assert _parse_if_match("3") == 3
    assert _parse_if_match("*") is None
    for bad in ("", '"abc"', '"1.5"', '"-1"', '"5"junk', "W/", "1.5", "-2"):
        with pytest.raises(ValueError):
            _parse_if_match(bad)


def test_parse_if_match_rejects_signed_and_doubled_quote_forms():
    # The contract is ``"<n>"`` / ``W/"<n>"`` / ``<n>`` / ``*``: a signed number or
    # doubled quotes is not an ETag and must not silently coerce to a revision.
    for loose in ("+5", '""5""', '" 5 "'):
        with pytest.raises(ValueError):
            _parse_if_match(loose)


def test_parse_if_match_rejects_zero_padding_and_lowercase_weak_prefix():
    for bad in ('w/"3"', '"03"', '"000"', "00", 'W/"03"', 'W/"000"'):
        with pytest.raises(ValueError):
            _parse_if_match(bad)
    assert _parse_if_match('"0"') == 0
    assert _parse_if_match('W/"0"') == 0
    assert _parse_if_match("0") == 0
