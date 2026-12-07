"""M-001 module acceptance tests (WO-F003-invariant, seam contract).

Plain pytest, stdlib only. Repo-root paths are resolved relative to this
file (docs/modules/M-001-foundation/test/ -> 4 levels up). Never run the
check_layers script by importing it: it is executed as a subprocess from
the repo root, exactly as AGENTS.md prescribes.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

# docs/modules/M-001-foundation/test/test_m001_acceptance.py -> repo root
REPO_ROOT = Path(__file__).resolve().parents[4]

OLD_SPEC_NAME = "AI QA TEST STUDIO (PYTHON + RUST)"


def test_adr_007_exists_and_states_no_autogen() -> None:
    """AC-F002-5/6: ADR-007 exists and records the no-AutoGen decision."""
    adr_path = REPO_ROOT / "docs" / "adr" / "ADR-007-no-autogen.md"
    assert adr_path.is_file(), f"missing ADR: {adr_path}"
    text = adr_path.read_text(encoding="utf-8")
    # The no-AutoGen decision itself (Q-02 / D-02), not a passing mention.
    assert "Không dùng AutoGen" in text
    # The internal runtime replaces the framework.
    assert "AgentRuntime" in text and "nội bộ" in text
    # The ADR is accepted, not draft.
    assert "Status:** Accepted" in text


def test_no_old_spec_name_in_referencing_docs() -> None:
    """AC-F001-1..3: the Q-08 old name string is gone from the 4 docs."""
    docs = [
        REPO_ROOT / "AGENTS.md",
        REPO_ROOT / "docs" / "MODULE_PLAN.md",
        REPO_ROOT / "INDEX.md",
        REPO_ROOT / "KNOWLEDGE_BASE.md",
    ]
    offenders = []
    for doc in docs:
        assert doc.is_file(), f"missing doc: {doc}"
        if OLD_SPEC_NAME in doc.read_text(encoding="utf-8"):
            offenders.append(str(doc.relative_to(REPO_ROOT)))
    assert not offenders, f"old Q-08 name still present in: {offenders}"


def test_check_layers_exits_zero() -> None:
    """AC-F003-10: clean tree — check_layers.py exits 0 with an OK line."""
    # The script prints "OK — N file(s) scanned…"; on Windows the child's
    # default stdout encoding is the console codepage, not UTF-8, so pin it.
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    result = subprocess.run(
        [sys.executable, "scripts/check_layers.py"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=60,
    )
    assert result.returncode == 0, (
        f"check_layers failed ({result.returncode}):\n"
        f"stdout: {result.stdout}\nstderr: {result.stderr}"
    )
    assert "OK" in result.stdout