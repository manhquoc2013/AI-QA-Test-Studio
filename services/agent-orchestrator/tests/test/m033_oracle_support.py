"""Shared harness for the M-033 acceptance oracles (F-110, F-111).

Kept beside the four oracle test files; imports only public product seams that
exist on the current revision plus the design-pinned `app.export` route/model
(lazy so the suite collects while the feature is still red).
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import zipfile
import zlib
from html.parser import HTMLParser
from pathlib import Path
import xml.etree.ElementTree as ET

from fastapi.testclient import TestClient

from app.api.server import create_app
from app.evidence.store import EvidenceStore
from app.storage.db import open_connection

TOKEN = "m033-token"
AUTH = {"Authorization": f"Bearer {TOKEN}"}
STAMP = "2026-01-01T00:00:00Z"

FORMATS = {
    "md": (".md", "text/markdown"),
    "docx": (
        ".docx",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ),
    "xlsx": (".xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    "pdf": (".pdf", "application/pdf"),
}


def fresh_db(tmp_path: Path, name: str = "m033.db"):
    conn = open_connection(tmp_path / name)
    app = create_app(connection=conn, token=TOKEN)
    return conn, app


def client_for(app) -> TestClient:
    return TestClient(app)


def seed_project(conn, project_id: str, *, evidence_root_dir: str | None = None) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO projects (id, name, created_at, updated_at,"
        " evidence_root_dir) VALUES (?, ?, ?, ?, ?)",
        (project_id, project_id, STAMP, STAMP, evidence_root_dir),
    )
    conn.commit()


def seed_tree(conn, project_id: str) -> None:
    """Three cases across two stories/scenarios with unique field markers."""
    seed_project(conn, project_id)
    conn.execute(
        "INSERT OR IGNORE INTO test_stories (id, project_id, code, title, description,"
        " created_at) VALUES ('ST-01', ?, 'ST-01', 'Thanh toán', 'story one', ?)",
        (project_id, STAMP),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_stories (id, project_id, code, title, description,"
        " created_at) VALUES ('ST-02', ?, 'ST-02', 'Quản trị', 'story two', ?)",
        (project_id, STAMP),
    )
    scenarios = (
        ("SC-01", "ST-01", "SC-01", "Thanh toán thẻ"),
        ("SC-02", "ST-01", "SC-02", "Thanh toán ví"),
        ("SC-03", "ST-02", "SC-03", "Quản trị người dùng"),
    )
    for sid, story, code, title in scenarios:
        conn.execute(
            "INSERT OR IGNORE INTO test_scenarios (id, story_id, code, title, description,"
            " created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (sid, story, code, title, f"desc-{sid}", STAMP),
        )
    cases = (
        ("CASE-01", "SC-01", "TC-01", "Đăng nhập hệ thống — mật khẩu sai", "OBJ-C01"),
        ("CASE-02", "SC-02", "TC-02", "Thanh toán thiếu số dư", "OBJ-C02"),
        ("CASE-03", "SC-03", "TC-03", "Tạo người dùng mới", "OBJ-C03"),
    )
    for case_id, scenario_id, code, title, objective in cases:
        tag = objective.replace("OBJ-", "")
        payload = {
            "preconditions": [f"PRE-{tag}"],
            "steps": [
                {
                    "step_no": 1,
                    "action": f"STEP1-ACT-{tag}",
                    "input_data": {},
                    "expected_result": f"STEP1-EXP-{tag}",
                },
                {
                    "step_no": 2,
                    "action": f"STEP2-ACT-{tag}",
                    "input_data": {},
                    "expected_result": f"STEP2-EXP-{tag}",
                },
            ],
            "postconditions": [f"POST-{tag}"],
        }
        conn.execute(
            "INSERT OR IGNORE INTO test_cases (id, scenario_id, code, title, objective,"
            " test_type, priority, payload_json, last_run_status, updated_at)"
            " VALUES (?, ?, ?, ?, ?, 'functional', 'P2', ?, 'PENDING', ?)",
            (case_id, scenario_id, code, title, objective, json.dumps(payload), STAMP),
        )
    conn.commit()


def seed_case(
    conn,
    project_id: str,
    case_id: str,
    *,
    scenario_id: str,
    code: str,
    title: str,
    objective: str = "",
    payload: dict | None = None,
    last_run_status: str = "PENDING",
) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO test_cases (id, scenario_id, code, title, objective,"
        " test_type, priority, payload_json, last_run_status, updated_at)"
        " VALUES (?, ?, ?, ?, ?, 'functional', 'P1', ?, ?, ?)",
        (
            case_id,
            scenario_id,
            code,
            title,
            objective,
            json.dumps(payload or {}),
            last_run_status,
            STAMP,
        ),
    )
    conn.commit()


def seed_run(
    conn,
    project_id: str,
    run_id: str,
    case_id: str,
    *,
    status: str,
    created_at: str,
    evidence_dir: str = "",
    verdict: str = "UNKNOWN",
) -> None:
    conn.execute(
        "INSERT INTO execution_runs (id, project_id, case_id, runner_type, status,"
        " exit_code, duration_ms, summary_text, evidence_dir, created_at, verdict)"
        " VALUES (?, ?, ?, 'playwright-python', ?, 0, 100, '', ?, ?, ?)",
        (run_id, project_id, case_id, status, evidence_dir, created_at, verdict),
    )
    conn.commit()


def record_bundle(
    root: Path,
    project_id: str,
    run_id: str,
    case_id: str,
    files: list[tuple[str, str, bytes]],
) -> Path:
    """Record verified entries via the public EvidenceStore; returns case dir."""
    store = EvidenceStore(root)
    for kind, filename, data in files:
        store.record(
            kind=kind,
            filename=filename,
            data=data,
            project_id=project_id,
            run_id=run_id,
            case_id=case_id,
        )
    return store.case_dir(project_id, run_id, case_id)


def append_manifest(case_dir: Path, entry: dict) -> None:
    manifest = case_dir / "manifest.json"
    existing = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else []
    existing.append({**entry, "created_at": STAMP})
    manifest.write_text(json.dumps(existing), encoding="utf-8")


def manifest_entry(kind: str, filename: str, data: bytes) -> dict:
    return {
        "kind": kind,
        "file": filename,
        "sha256": hashlib.sha256(data).hexdigest(),
        "size": len(data),
    }


# --------------------------------------------------------------- extraction
def assert_valid_document(fmt: str, body: bytes, project_id: str) -> str:
    """AC-1/NFR-3 structural oracle; returns extracted text for content checks."""
    assert body, f"{fmt}: empty export body"
    if fmt == "md":
        text = body.decode("utf-8")
        assert project_id in text
        return text
    if fmt in ("docx", "xlsx"):
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            assert archive.testzip() is None, f"{fmt}: corrupt zip member"
            names = set(archive.namelist())
            assert "[Content_Types].xml" in names
            assert "_rels/.rels" in names
            if fmt == "docx":
                assert "word/document.xml" in names
            else:
                assert "xl/workbook.xml" in names
            for name in names:
                if name.endswith(".xml") or name.endswith(".rels"):
                    ET.fromstring(archive.read(name))
            if fmt == "docx":
                root = ET.fromstring(archive.read("word/document.xml"))
                return "".join(root.itertext())
            return "".join(_xlsx_sheets(archive))
    assert body.startswith(b"%PDF-"), "pdf: missing %PDF- header"
    return pdf_text(body)


def _xlsx_sheets(archive: zipfile.ZipFile) -> list[str]:
    texts: list[str] = []
    sheets = sorted(
        name
        for name in archive.namelist()
        if name.startswith("xl/worksheets/sheet") and name.endswith(".xml")
    )
    assert sheets, "xlsx: no worksheet parts"
    for name in sheets:
        root = ET.fromstring(archive.read(name))
        for node in root.iter():
            local = node.tag.rsplit("}", 1)[-1]
            if local in ("t", "v") and node.text:
                texts.append(node.text)
    return texts


def pdf_text(body: bytes) -> str:
    """Minimal PDF text extractor for the design's /ToUnicode + <CID> Tj output."""
    raw = body.decode("latin-1")
    cmap: dict[int, str] = {}
    for block in re.findall(r"beginbfchar(.*?)endbfchar", raw, re.S):
        for src, dst in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", block):
            cmap[int(src, 16)] = bytes.fromhex(dst).decode("utf-16-be", "replace")
    for block in re.findall(r"beginbfrange(.*?)endbfrange", raw, re.S):
        for lo, hi, dst in re.findall(
            r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", block
        ):
            start = int(lo, 16)
            end = int(hi, 16)
            base = int(dst, 16)
            for offset, cid in enumerate(range(start, end + 1)):
                cmap[cid] = chr(base + offset)
    assert cmap, "pdf: no /ToUnicode CMap found (Vietnamese text must be extractable)"
    out: list[str] = []
    for token in re.findall(r"<([0-9A-Fa-f]+)>\s*Tj", raw):
        cids = [int(token[i : i + 4], 16) for i in range(0, len(token), 4)]
        out.append("".join(cmap.get(cid, "") for cid in cids))
    assert out, "pdf: no <CID> Tj text operators found"
    decoded = "\n".join(out)
    # Uncompressed streams are expected by the design; fall back to zlib if not.
    if not any(ch.isalnum() for ch in decoded):
        for blob in re.findall(rb"stream\r?\n(.*?)\r?\nendstream", body, re.S):
            try:
                text = zlib.decompress(blob).decode("latin-1")
            except zlib.error:
                continue
            decoded += "\n" + text
    return decoded


class _AttrCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.attrs: list[tuple[str, str]] = []

    def handle_starttag(self, tag, attrs) -> None:
        for name, value in attrs:
            if name in ("href", "src") and value is not None:
                self.attrs.append((name, value))


def collect_attrs(html: str) -> list[tuple[str, str]]:
    parser = _AttrCollector()
    parser.feed(html)
    parser.close()
    return parser.attrs


def csp_directives(html: str) -> dict[str, str]:
    match = re.search(
        r'<meta http-equiv="Content-Security-Policy" content="([^"]*)">', html
    )
    assert match, "CSP meta tag is missing"
    directives: dict[str, str] = {}
    for part in match.group(1).split(";"):
        part = part.strip()
        if not part:
            continue
        name, _, value = part.partition(" ")
        directives[name.strip()] = value.strip()
    return directives
