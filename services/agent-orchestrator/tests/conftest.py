"""Bootstrap for M-002 acceptance tests: put the agent-orchestrator package on sys.path.

Collected by pytest for every test under tests/ (GLOB includes **/conftest.py).
"""
import shutil
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import pytest  # noqa: E402

from app.skills.selection import PROCESS_TRAIL  # noqa: E402


@pytest.fixture(autouse=True)
def _reset_process_selection_trail():
    """Each test starts with a fresh default trail store (no order-dependent rows)."""
    PROCESS_TRAIL.open_store()
    yield


@pytest.fixture(autouse=True)
def _clean_workspace_evidence_root():
    """Runner tests use fixed run ids under the worktree's evidence root.

    Clear the ignored worktree-local directory before each test so a second
    pytest run in the same checkout behaves like a fresh CI run.
    """
    shutil.rmtree(PROJECT_DIR / ".ai-qa-test-studio", ignore_errors=True)
    yield
