"""``@bin/`` resolution across the two places the launchers can live (F-048).

A packaged build vendors uv/Node into ``src-tauri/binaries``; the on-demand
provisioning job writes the same pieces into the per-user runtime root instead.
The manifest names neither, so resolution has to ask the disk — otherwise a
provisioned machine still fails every builtin server with ``command_missing``
pointing at the empty vendor directory.
"""
from __future__ import annotations

import importlib

import pytest


def _modules():
    try:
        registry = importlib.import_module("app.extensions.mcp.registry")
        provision = importlib.import_module("app.mcp.provision")
    except ModuleNotFoundError as exc:
        pytest.fail(f"missing implementation seam: {exc}")
    return registry, provision


def _root_with(tmp_path, name: str, *relative: str):
    """A launcher root named ``name`` holding one fake launcher at ``relative``."""
    root = tmp_path / name
    launcher = root.joinpath(*relative)
    launcher.parent.mkdir(parents=True, exist_ok=True)
    launcher.write_bytes(b"MZ")
    return root, launcher


def test_a_provisioned_launcher_resolves_against_the_runtime_root(tmp_path, monkeypatch):
    registry, provision = _modules()
    runtime, launcher = _root_with(tmp_path, "runtime", "uv", "uvx.exe")
    monkeypatch.delenv("QA_BINARIES_DIR", raising=False)
    monkeypatch.setattr(provision, "runtime_root", lambda: runtime)

    assert registry._resolve_binaries("@bin/uv/uvx.exe") == str(launcher)


def test_the_cache_argument_lands_in_the_same_root_as_the_launcher(tmp_path, monkeypatch):
    registry, provision = _modules()
    runtime, _launcher = _root_with(tmp_path, "runtime", "uv", "uvx.exe")
    (runtime / "uv-cache").mkdir()
    monkeypatch.delenv("QA_BINARIES_DIR", raising=False)
    monkeypatch.setattr(provision, "runtime_root", lambda: runtime)

    argv = [
        registry._resolve_binaries(part)
        for part in ("@bin/uv/uvx.exe", "--cache-dir", "@bin/uv-cache")
    ]
    assert argv == [str(runtime / "uv" / "uvx.exe"), "--cache-dir", str(runtime / "uv-cache")]


def test_an_explicit_root_wins_over_the_runtime_root(tmp_path, monkeypatch):
    registry, provision = _modules()
    runtime, _launcher = _root_with(tmp_path, "runtime", "uv", "uvx.exe")
    explicit, wanted = _root_with(tmp_path, "shipped", "uv", "uvx.exe")
    monkeypatch.setenv("QA_BINARIES_DIR", str(explicit))
    monkeypatch.setattr(provision, "runtime_root", lambda: runtime)

    assert registry._resolve_binaries("@bin/uv/uvx.exe") == str(wanted)


def test_a_missing_launcher_is_reported_as_one_path_not_a_token(tmp_path, monkeypatch):
    registry, provision = _modules()
    runtime = tmp_path / "runtime"
    runtime.mkdir()
    monkeypatch.delenv("QA_BINARIES_DIR", raising=False)
    monkeypatch.setattr(provision, "runtime_root", lambda: runtime)

    resolved = registry._resolve_binaries("@bin/uv/uvx.exe")
    assert "@bin/" not in resolved
    assert resolved.startswith(str(runtime))
