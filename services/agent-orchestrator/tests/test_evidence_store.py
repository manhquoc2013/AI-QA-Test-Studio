"""F-022 acceptance: evidence store layout, manifest and path safety (spec §6.3, §13 Q-07)."""

import json

import pytest

from app.evidence.store import EvidenceError, EvidenceStore


def test_case_dir_follows_q07_layout(tmp_path):
    store = EvidenceStore(tmp_path)
    directory = store.case_dir("proj-web-portal", "run-001", "TC-AUTH-005")
    assert directory == tmp_path.resolve() / "proj-web-portal" / "run-001" / "TC-AUTH-005"
    assert directory.is_dir()


@pytest.mark.parametrize("bad", ["../escape", "a/b", "", ".", "..", "with space"])
def test_unsafe_path_segments_are_rejected(tmp_path, bad):
    store = EvidenceStore(tmp_path)
    with pytest.raises(EvidenceError):
        store.case_dir("proj", "run", bad)


def test_record_writes_file_and_manifest_entry(tmp_path):
    store = EvidenceStore(tmp_path)
    record = store.record(
        project_id="proj",
        run_id="run-1",
        case_id="TC-1",
        kind="screenshot",
        filename="step-1.png",
        data=b"\x89PNG\r\n",
    )
    assert record.size == 6
    assert len(record.sha256) == 64
    assert record.relative_path == "proj/run-1/TC-1/step-1.png"

    entries = store.list_evidence(project_id="proj", run_id="run-1", case_id="TC-1")
    assert len(entries) == 1
    assert entries[0]["kind"] == "screenshot"
    assert entries[0]["sha256"] == record.sha256
    assert "created_at" in entries[0]


def test_manifest_accumulates_entries(tmp_path):
    store = EvidenceStore(tmp_path)
    for index in range(3):
        store.record_text(
            project_id="proj",
            run_id="run-2",
            case_id="TC-2",
            kind="log",
            filename=f"step-{index}.log",
            text=f"line {index}",
        )
    entries = store.list_evidence(project_id="proj", run_id="run-2", case_id="TC-2")
    assert [entry["file"] for entry in entries] == ["step-0.log", "step-1.log", "step-2.log"]


def test_list_without_manifest_returns_empty(tmp_path):
    store = EvidenceStore(tmp_path)
    assert store.list_evidence(project_id="proj", run_id="run-x", case_id="TC-X") == []


def test_manifest_is_valid_json_on_disk(tmp_path):
    store = EvidenceStore(tmp_path)
    store.record_text(
        project_id="proj",
        run_id="run-3",
        case_id="TC-3",
        kind="a11y",
        filename="snapshot.txt",
        text="[e1] button",
    )
    manifest = store.case_dir("proj", "run-3", "TC-3") / "manifest.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    assert isinstance(data, list) and data[0]["file"] == "snapshot.txt"
