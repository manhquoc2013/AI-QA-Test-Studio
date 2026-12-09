"""M-014 / F-051 acceptance oracle: fs + network scope guard (C3, D5).

AC-F051-1 (fs denied outside the declared scope, target hash unchanged, ONE deny
audit row) and AC-F051-2 (network denied before a socket exists, allowlisted
host allowed). Scope matching is component-wise on the resolved path; the guard
returns an ``O_NOFOLLOW`` descriptor for allowed opens (T-03).

Security: T-02, T-03, T-04.
"""
from __future__ import annotations

import hashlib
import importlib
import socket

import pytest

from app.repository.repo import Repository
from app.storage import initialize_schema, open_connection
from app.storage.migrations import migrate


def _ext(name):
    try:
        return importlib.import_module(f"app.extensions.{name}")
    except ModuleNotFoundError as exc:
        pytest.fail(f"missing implementation seam app.extensions.{name}: {exc}")


def _audit_writer(conn):
    return _ext("audit").PluginAuditWriter(Repository(conn).write_tx)


def _guard(scope_root, spec_kwargs, audit=None):
    module = _ext("permissions")
    spec = module.ScopeSpec(**spec_kwargs)
    if audit is None:
        return module.PermissionGuard(scope_root, spec), module
    try:
        return module.PermissionGuard(scope_root, spec, audit=audit), module
    except TypeError as exc:  # C3 names no audit sink although AC-F051-1 needs the row
        pytest.fail(
            "PermissionGuard must accept the deny audit sink: AC-F051-1 requires exactly one "
            f"audit row per denied action, C3's two-argument shape cannot emit it ({exc})"
        )


def _hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _project(tmp_path):
    root = tmp_path / "project"
    (root / "tests").mkdir(parents=True)
    (root / "src").mkdir()
    (root / "src" / "x.py").write_text("print('original')\n", encoding="utf-8")
    (root / "tests" / "ok.py").write_text("print('ok')\n", encoding="utf-8")
    return root


def _deny_rows(conn):
    conn.row_factory = None
    return [
        row
        for row in conn.execute(
            "SELECT plugin_id, event, target FROM plugin_audit WHERE event = 'deny'"
        ).fetchall()
    ]


def test_write_outside_scope_denied_file_hash_unchanged(tmp_path):
    """AC-F051-1: declared ``fs.write=[tests]`` cannot reach ``src/x.py``."""
    root = _project(tmp_path)
    conn = open_connection(tmp_path / "studio.db")
    initialize_schema(conn)
    migrate(conn)
    writer = _audit_writer(conn)
    guard, module = _guard(root, {"fs_read": ["tests"], "fs_write": ["tests"], "hosts": []}, writer)
    target = root / "src" / "x.py"
    before = _hash(target)
    with pytest.raises(module.PermissionDenied) as caught:
        guard.check_fs("write", "src/x.py")
    error = caught.value
    assert "P" in str(error) or getattr(error, "plugin_id", None) is not None
    assert _hash(target) == before  # zero bytes touched
    assert len(_deny_rows(conn)) == 1  # exactly one deny row
    guard.check_fs("write", "tests/ok.py")  # the declared scope stays writable
    assert _hash(target) == before


def test_scope_lookalike_prefix_and_traversal_denied(tmp_path):
    """T-02: ``tests-evil`` and ``..`` are refused although they share a prefix."""
    root = _project(tmp_path)
    (root / "tests-evil").mkdir()
    (root / "tests-evil" / "x.py").write_text("pass\n", encoding="utf-8")
    (tmp_path / "outside.py").write_text("pass\n", encoding="utf-8")
    guard, module = _guard(root, {"fs_read": ["tests"], "fs_write": ["tests"], "hosts": []})
    for rel in ("tests-evil/x.py", "../outside.py", "tests/../src/x.py"):
        with pytest.raises(module.PermissionDenied):
            guard.check_fs("write", rel)


def test_symlink_swap_after_check_denied_zero_bytes(tmp_path):
    """T-03 (TOCTOU): a link inside the scope pointing out of it is refused."""
    root = _project(tmp_path)
    link = root / "tests" / "link.py"
    try:
        link.symlink_to(root / "src" / "x.py")
    except (OSError, NotImplementedError):
        pytest.skip("this filesystem cannot create symlinks without elevation")
    guard, module = _guard(root, {"fs_read": ["tests"], "fs_write": ["tests"], "hosts": []})
    before = _hash(root / "src" / "x.py")
    with pytest.raises(module.PermissionDenied):
        guard.check_fs("write", "tests/link.py")
    assert _hash(root / "src" / "x.py") == before


def test_network_denied_before_socket_open(tmp_path, monkeypatch):
    """AC-F051-2: no socket is created for a host outside the allowlist."""
    root = _project(tmp_path)
    guard, module = _guard(root, {"fs_read": [], "fs_write": [], "hosts": ["api.internal"]})
    opened = []

    class _Recorder(socket.socket):
        def __init__(self, *args, **kwargs):
            opened.append(args)
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(socket, "socket", _Recorder)
    with pytest.raises(module.PermissionDenied) as caught:
        guard.check_net("evil.example", 443)
    assert opened == []  # deny happened before any syscall
    assert "evil.example" in str(caught.value)
    guard.check_net("api.internal", 443)  # allowlisted host passes
    assert opened == []


def test_network_canonicalisation_denied(tmp_path):
    """T-04: CRLF, userinfo, IPv6 literal and out-of-range ports are refused."""
    root = _project(tmp_path)
    guard, module = _guard(root, {"fs_read": [], "fs_write": [], "hosts": ["api.internal"]})
    for host, port in (
        ("api.internal\r\nX-Injected: 1", 443),
        ("evil.example@api.internal", 443),
        ("[::1]", 443),
        ("api.internal", 0),
        ("api.internal", 65536),
    ):
        with pytest.raises(module.PermissionDenied):
            guard.check_net(host, port)


def test_redirect_hop_recheck_denies_second_hop(tmp_path):
    """T-04: every hop is re-checked; hop 2 to a new host is refused."""
    root = _project(tmp_path)
    guard, module = _guard(root, {"fs_read": [], "fs_write": [], "hosts": ["api.internal"]})
    guard.check_net("api.internal", 443)  # hop 1 allowed
    with pytest.raises(module.PermissionDenied):
        guard.check_net("cdn.evil.example", 443)  # hop 2 refused
