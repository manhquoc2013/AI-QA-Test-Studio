"""R4 rework oracle: `scan_paths` must see every chunk of a large bundle.

The AC-21 oracle's fixtures are sub-kilobyte, so a tail-only credential was invisible
(defect AC21_LARGE_BUNDLE_SCAN_BYPASS). These nodes place the literal past the first
chunk and exactly across a chunk boundary.
"""
from __future__ import annotations

import pytest

from app.security.secrets import SecretLeakDetectedError, scan_paths

DSN = "postgres://user" + ":" + "db-pass-991@host:5432/app"
MIB = 1024 * 1024
CHUNK = MIB
FILLER = "a"


def _findings(path):
    with pytest.raises(SecretLeakDetectedError) as caught:
        scan_paths([path])
    return list(caught.value.findings)


def test_credential_at_the_tail_of_a_two_mib_bundle_is_found(tmp_path):
    path = tmp_path / "big-2mib.json"
    # QA's reproduction: the literal glued to filler text, no delimiter before it.
    path.write_text(FILLER * (2 * MIB) + DSN, encoding="utf-8")
    findings = _findings(path)
    assert findings, "a credential in the tail must be reported"
    assert "#" in findings[0].location and findings[0].location.rstrip("0123456789").endswith("#")


def test_credential_at_the_tail_of_a_five_mib_bundle_is_found(tmp_path):
    path = tmp_path / "big-5mib.json"
    path.write_text(FILLER * (5 * MIB) + " " + DSN, encoding="utf-8")
    assert _findings(path), "the scan must reach the fifth chunk"


def test_credential_straddling_a_chunk_boundary_is_found(tmp_path):
    path = tmp_path / "edge.json"
    head = FILLER * (CHUNK - len(DSN) // 2)
    path.write_text(head + DSN + FILLER * 32, encoding="utf-8")
    assert _findings(path), "a literal split by the chunk boundary must still be found"


def test_short_final_chunk_carrying_the_credential_is_found(tmp_path):
    path = tmp_path / "short-tail.json"
    path.write_text(FILLER * CHUNK + DSN, encoding="utf-8")
    assert _findings(path), "the short final chunk must be scanned"


def test_a_clean_large_bundle_still_passes(tmp_path):
    path = tmp_path / "clean-2mib.json"
    path.write_text(FILLER * (2 * MIB) + ' {"account": "env://QA_ACC_00_PASSWORD"}', encoding="utf-8")
    receipt = scan_paths([path])
    assert receipt.clean is True and receipt.findings == []
