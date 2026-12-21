"""F-104 AC-12 / AC-15 / AC-16 — residual register and std-only constraint.

Wave 1, authored from ``ba/00-lean-spec.md`` (OD-5/OD-6, BR-9) and the F-104
feature brief. The register is ``docs/modules/M-031-system-hardening/issues/
RESIDUAL-hardening-status.md`` (OD-5) with one markdown table row per residual:
R-1, S-1, /healthz, R-I, R-J, H-10. Columns: id, origin, status, evidence,
owner, next_action. Stdlib + pytest only; no network, no sleeps.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
REGISTER = ROOT / "docs" / "modules" / "M-031-system-hardening" / "issues" / "RESIDUAL-hardening-status.md"
WORKSPACE_MCP = ROOT / "crates" / "qa-workspace-mcp"
CARGO_TOML = WORKSPACE_MCP / "Cargo.toml"
MAIN_RS = WORKSPACE_MCP / "src" / "main.rs"

# Frozen baseline blobs (Git blob sha1) — the M-031 branch must not edit these.
PINNED_M019_CARRIED = "b447f5dbacbe9305c85f6d8089b7c3054be6c491"
PINNED_M014_RISK = "727de9673ecf0e79eae20cb60a7298437c4d0945"
PINNED_TAURI_LIB = "d434e37f56aebf1bc4f2327ba6b9152c8aea4f4b"

M019_CARRIED = ROOT / "docs" / "modules" / "M-019-skill-packages" / "issues" / "CARRIED-findings-at-release.md"
M014_RISK = ROOT / "docs" / "modules" / "M-014-extension-platform" / "issues" / "RISK-open-residuals.md"
TAURI_LIB = ROOT / "apps" / "desktop-ui" / "src-tauri" / "src" / "lib.rs"


def _blob_sha1(path: Path) -> str:
    data = path.read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def _register_text() -> str:
    if not REGISTER.is_file():
        import pytest

        pytest.fail(
            f"residual register not found at {REGISTER.relative_to(ROOT)} "
            "(F-104 AC-12/AC-15/AC-16, OD-5); it must carry R-1, S-1, /healthz, R-I, R-J, H-10",
            pytrace=False,
        )
    return REGISTER.read_text(encoding="utf-8")


def _row(text: str, ident: str) -> str:
    """The markdown table row whose first cell is ``ident`` (case-insensitive)."""
    escaped = re.escape(ident)
    pattern = re.compile(
        rf"^\s*\|\s*`?{escaped}`?\s*\|.*$", re.IGNORECASE | re.MULTILINE
    )
    match = pattern.search(text)
    if not match:
        import pytest

        pytest.fail(
            f"residual register has no table row for {ident!r}; rows start with "
            "| id | origin | status | evidence | owner | next_action |",
            pytrace=False,
        )
    return match.group(0)


def _cells(row: str) -> list[str]:
    return [cell.strip() for cell in row.strip().strip("|").split("|")]


def _dependencies(toml_text: str, section: str) -> list[str]:
    lines = toml_text.splitlines()
    names: list[str] = []
    current = None
    for line in lines:
        header = re.match(r"^\s*\[([^\]]+)\]\s*$", line)
        if header:
            current = header.group(1).strip()
            continue
        if current != section:
            continue
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "=" in stripped:
            names.append(stripped.split("=", 1)[0].strip())
    return names


# -- AC-12 -------------------------------------------------------------------


def test_f104_ac12_std_only_constraint_and_r1_accepted_narrowed_tested() -> None:
    toml_text = CARGO_TOML.read_text(encoding="utf-8")
    deps = _dependencies(toml_text, "dependencies")
    assert deps == ["qa-core-py"], (
        f"crates/qa-workspace-mcp must stay std-only (+ qa-core-py path dep); got {deps}"
    )
    dev_deps = _dependencies(toml_text, "dev-dependencies")
    assert set(dev_deps) <= {"qa-core-py"}, f"no external dev-dependency allowed; got {dev_deps}"
    assert set(_dependencies(toml_text, "build-dependencies")) == set()

    source = MAIN_RS.read_text(encoding="utf-8")
    assert "#![forbid(unsafe_code)]" in source, (
        "crates/qa-workspace-mcp must keep #![forbid(unsafe_code)]"
    )
    assert re.search(r"\bunsafe\s*(?:\{|fn\b|impl\b)", source) is None, (
        "an unsafe block/function appeared despite #![forbid(unsafe_code)]"
    )

    text = _register_text()
    row = _row(text, "R-1")
    lower = row.lower()
    assert "accepted" in lower, (
        f"R-1 must be recorded as accepted (OD-6); row={row!r}"
    )
    assert "narrowed" in lower and "tested" in lower, (
        f"R-1 status must be 'accepted (narrowed + tested)'; row={row!r}"
    )
    assert "main.rs" in lower and ("write_atomic" in lower or re.search(r"main\.rs:\d+", lower)), (
        f"R-1 evidence must cite write_atomic at main.rs:line; row={row!r}"
    )
    assert "write_atomic_toctou" in lower or "checksum_mismatch" in lower, (
        f"R-1 evidence must cite the deterministic race test; row={row!r}"
    )
    assert any(token in lower for token in ("os lock", "flock", "lockfileex", "openat", "lock")), (
        f"R-1 next action must name the OS lock / openat path to closing it; row={row!r}"
    )
    cells = _cells(row)
    assert len(cells) >= 6 and cells[4] and cells[5], (
        f"R-1 row must carry owner and next_action cells; cells={cells}"
    )
    assert cells[2].strip("` ").lower() != "closed", (
        "R-1 must not be claimed closed (OD-6: accepted, not closed)"
    )

    for ident in ("S-1", "/healthz"):
        assert _row(text, ident), f"register missed the {ident} row in BR-9"


# -- AC-15 -------------------------------------------------------------------


def test_f104_ac15_m019_r_i_and_r_j_recorded_with_measured_status_and_m019_m014_untouched() -> None:
    assert _blob_sha1(M019_CARRIED) == PINNED_M019_CARRIED, (
        "docs/modules/M-019-skill-packages/issues/CARRIED-findings-at-release.md changed "
        f"during M-031 (AC-15 requires 0 diff; current blob={_blob_sha1(M019_CARRIED)})"
    )
    assert _blob_sha1(M014_RISK) == PINNED_M014_RISK, (
        "docs/modules/M-014-extension-platform/issues/RISK-open-residuals.md changed "
        f"during M-031 (AC-15 requires 0 diff; current blob={_blob_sha1(M014_RISK)})"
    )

    text = _register_text()
    ri = _row(text, "R-I")
    ri_lower = ri.lower()
    assert "open" in ri_lower or "chưa" in ri_lower or "mở" in ri_lower, (
        f"R-I must stay recorded as open (no rendered UI receipt); row={ri!r}"
    )
    assert "receipt" in ri_lower or "rendered" in ri_lower, (
        f"R-I evidence must name the missing rendered UI receipt; row={ri!r}"
    )
    ri_cells = _cells(ri)
    assert len(ri_cells) >= 6 and all(ri_cells[2:6]), (
        f"R-I row needs status, evidence, owner, next_action; cells={ri_cells}"
    )

    rj = _row(text, "R-J")
    rj_lower = rj.lower()
    assert "posix" in rj_lower and ("closed" in rj_lower or "đóng" in rj_lower), (
        f"R-J must record the measured POSIX-closed state; row={rj!r}"
    )
    assert any(
        token in rj_lower
        for token in ("win32", "junction", "dry_run", "rollback", "injected", "rolled_back")
    ), f"R-J must name the parts that remain open; row={rj!r}"
    rj_cells = _cells(rj)
    assert len(rj_cells) >= 6 and all(rj_cells[2:6]), (
        f"R-J row needs status, evidence, owner, next_action; cells={rj_cells}"
    )

    for ident in ("R-1", "S-1", "/healthz", "H-10"):
        assert _row(text, ident), f"register missed the {ident} row"


# -- AC-16 -------------------------------------------------------------------


def test_f104_ac16_h10_out_of_scope_pending_and_no_handshake_change() -> None:
    assert _blob_sha1(TAURI_LIB) == PINNED_TAURI_LIB, (
        "apps/desktop-ui/src-tauri/src/lib.rs changed during M-031 (AC-16 requires 0 "
        f"handshake diff; current blob={_blob_sha1(TAURI_LIB)})"
    )

    text = _register_text()
    row = _row(text, "H-10")
    lower = row.lower()
    assert "out-of-scope" in lower or "out of scope" in lower, (
        f"H-10 must be recorded out-of-scope in the residual register; row={row!r}"
    )
    assert "pending user approval" in lower or "chờ người dùng" in lower or "user approval" in lower, (
        f"H-10 must carry 'pending user approval'; row={row!r}"
    )
    assert "product owner" in lower, f"H-10 owner must be product owner; row={row!r}"

    # No H-10 challenge-response proposal/implementation landed in source or docs.
    search_roots = [
        ROOT / "apps" / "desktop-ui" / "src-tauri" / "src",
        ROOT / "apps" / "desktop-ui" / "src",
        ROOT / "crates",
        ROOT / "services" / "agent-orchestrator" / "app",
        ROOT / "docs" / "modules" / "M-031-system-hardening",
    ]
    offenders: list[str] = []
    for base in search_roots:
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix.lower() not in {".rs", ".py", ".ts", ".tsx", ".md", ".toml", ".json"}:
                continue
            name = path.name.lower()
            if "h10" in name or "challenge-response" in name or "challenge_response" in name:
                if path.resolve() != REGISTER.resolve():
                    offenders.append(str(path.relative_to(ROOT)))
    assert offenders == [], f"H-10 artifacts appeared despite out-of-scope: {offenders}"
    assert "challenge-response" not in TAURI_LIB.read_text(encoding="utf-8").lower(), (
        "apps/desktop-ui/src-tauri/src/lib.rs contains H-10 challenge-response code"
    )
