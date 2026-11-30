#!/usr/bin/env python3
"""Layer invariant check (AGENTS.md): every import inside services/agent-orchestrator/app/
must resolve to `app.*`, a relative import, the stdlib, or an installed third-party
package. Forbidden: `knowledges/` (D-10) and any cross-import out of app/ (tests/,
scripts/, services/…). Exit 0 = clean; exit 1 = violations printed.

Run from the repo root:  python scripts/check_layers.py
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
APP_DIR = REPO_ROOT / "services" / "agent-orchestrator" / "app"


def _local_repo_roots() -> set[str]:
    """Module-name first segments that resolve to THIS repo but outside app/.

    Any of these imported from app/ code is a cross-layer import: the repo's own
    top-level directories plus the sibling packages of app/ inside agent-orchestrator.
    """
    roots = {path.name for path in REPO_ROOT.iterdir() if path.is_dir()}
    service_dir = REPO_ROOT / "services" / "agent-orchestrator"
    if service_dir.is_dir():
        roots |= {path.name for path in service_dir.iterdir() if path.is_dir()}
    roots.discard("app")  # app.* is the one allowed local root
    roots.discard(".git")
    return roots


def _violations_in(path: Path, local_roots: set[str]) -> list[str]:
    violations: list[str] = []
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root in local_roots:
                    violations.append(
                        f"{path.relative_to(REPO_ROOT)}:{node.lineno}: "
                        f"imports local module {root!r} outside app/"
                    )
        elif isinstance(node, ast.ImportFrom):
            if node.level > 0 or node.module is None:
                continue  # relative imports stay inside the package
            root = node.module.split(".")[0]
            if root in local_roots:
                violations.append(
                    f"{path.relative_to(REPO_ROOT)}:{node.lineno}: "
                    f"imports local module {root!r} outside app/"
                )
    return violations


def main() -> int:
    if not APP_DIR.is_dir():
        print(f"check_layers: FAIL — app directory not found: {APP_DIR}")
        return 1
    files = sorted(APP_DIR.rglob("*.py"))
    local_roots = _local_repo_roots()
    violations: list[str] = []
    for path in files:
        violations.extend(_violations_in(path, local_roots))
    if violations:
        for violation in violations:
            print(violation)
        print(f"check_layers: FAIL — {len(violations)} violation(s)")
        return 1
    print(f"check_layers: OK — {len(files)} file(s) scanned, imports clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
