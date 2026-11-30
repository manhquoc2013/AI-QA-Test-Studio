"""Bootstrap for M-002 acceptance tests: put the agent-orchestrator package on sys.path.

Collected by pytest for every test under tests/ (GLOB includes **/conftest.py).
"""
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))
