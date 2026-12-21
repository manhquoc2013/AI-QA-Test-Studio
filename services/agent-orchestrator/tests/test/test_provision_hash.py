"""F-104 AC-13 — provision pins are 64-hex and refuse bytes before extract/run.

Verify-only / regression oracle for the S-1/S-2 provisioning hardening already in
main (UV_SHA256 / NODE_SHA256 pins, digest check before extract, typed
ProvisionError, .part cleanup, sha-bound stamp shortcut). Offline: the HTTP
transport is a fake response and no socket is opened; time.sleep is stubbed so
the 3-attempt retry loop adds no delay.
"""
from __future__ import annotations

import hashlib
import json
import re
import socket
from pathlib import Path
from typing import Any

import pytest


class _FakeResponse:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload
        self._pos = 0
        self.headers = {"Content-Length": str(len(payload))}

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, *exc: Any) -> bool:
        return False

    def read(self, size: int = -1) -> bytes:
        if self._pos >= len(self._payload):
            return b""
        limit = 7 if size is None or size < 0 else min(size, 7)
        chunk = self._payload[self._pos : self._pos + limit]
        self._pos += len(chunk)
        return chunk


def _patch_transport(monkeypatch: pytest.MonkeyPatch, provision: Any, payload: bytes) -> list[str]:
    calls: list[str] = []

    def fake_urlopen(url: str, timeout: int = 60) -> _FakeResponse:
        calls.append(url)
        return _FakeResponse(payload)

    def no_network(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("provision attempted a real socket connection")

    monkeypatch.setattr(provision.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(socket, "create_connection", no_network)
    monkeypatch.setattr(provision.time, "sleep", lambda *_: None)
    return calls


def _step() -> dict[str, Any]:
    return {"id": "uv", "label": "uv", "state": "pending", "detail": None, "done": 0, "total": 0}


def test_f104_ac13_pins_are_hex_and_download_refuses_bad_digest_without_extract(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.mcp import provision

    for name in ("UV_SHA256", "NODE_SHA256"):
        value = getattr(provision, name)
        assert isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value), (
            f"{name} must be a 64-char lowercase hex digest; got {value!r}"
        )

    payload = b"oracle-uv-archive-bytes"
    good_sha = hashlib.sha256(payload).hexdigest()

    # (a) matching pin (case-insensitive) installs the bytes and leaves no .part.
    calls = _patch_transport(monkeypatch, provision, payload)
    target = tmp_path / "downloaded.zip"
    provision._download("https://example.invalid/uv.zip", target, lambda *_: None, expected_sha256=good_sha.upper())
    assert target.read_bytes() == payload
    assert not target.with_suffix(target.suffix + ".part").exists()
    assert calls == ["https://example.invalid/uv.zip"]

    # (b) mismatched pin, (c) empty pin, (d) malformed pin: typed refusal, no artifact.
    for bad_pin in ("0" * 64, "", "not-a-digest"):
        _patch_transport(monkeypatch, provision, payload)
        bad_target = tmp_path / f"bad-{len(bad_pin)}.zip"
        with pytest.raises(provision.ProvisionError) as raised:
            provision._download(
                "https://example.invalid/uv.zip", bad_target, lambda *_: None, expected_sha256=bad_pin
            )
        assert "SHA-256" in str(raised.value), str(raised.value)
        assert not bad_target.exists(), f"mismatched pin {bad_pin!r} left the target file"
        assert not bad_target.with_suffix(bad_target.suffix + ".part").exists(), (
            f"mismatched pin {bad_pin!r} left a .part file"
        )

    # (e) _uv with a mismatched download: 0 unzip calls, 0 uv.exe, no .part, no stamp.
    unzip_calls: list[Any] = []
    monkeypatch.setattr(provision, "_unzip", lambda *a, **k: unzip_calls.append((a, k)))
    _patch_transport(monkeypatch, provision, payload)
    root = tmp_path / "uv-root"
    root.mkdir()
    with pytest.raises(provision.ProvisionError):
        provision.Provisioner()._uv(root, _step())
    assert unzip_calls == [], "_uv unzipped bytes that failed the SHA-256 pin"
    assert not (root / "uv" / "uv.exe").exists()
    archive = root / "downloads" / f"uv-{provision.UV_VERSION}.zip"
    assert not archive.exists() and not archive.with_suffix(archive.suffix + ".part").exists()
    assert not (root / "provisioned" / "uv.json").exists(), "a failing uv step wrote a stamp"

    # (f) _node with a mismatched download: 0 unzip calls, 0 node.exe, no .part, no stamp.
    unzip_calls.clear()
    node_root = tmp_path / "node-root"
    node_root.mkdir()
    with pytest.raises(provision.ProvisionError):
        provision.Provisioner()._node(node_root, _step())
    assert unzip_calls == [], "_node unzipped bytes that failed the SHA-256 pin"
    assert not (node_root / "node" / "node.exe").exists()
    node_archive = node_root / "downloads" / f"node-v{provision.NODE_VERSION}-win-x64.zip"
    assert not node_archive.exists()
    assert not node_archive.with_suffix(node_archive.suffix + ".part").exists()
    assert not (node_root / "provisioned" / "node.json").exists()


def test_f104_ac13_stamp_shortcut_only_valid_when_pin_matches(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.mcp import provision

    root = tmp_path / "stamp-root"
    (root / "uv").mkdir(parents=True)
    (root / "uv" / "uv.exe").write_bytes(b"uv-bin")
    stamp_path = root / "provisioned" / "uv.json"

    downloads: list[str] = []

    def stop_download(*args: Any, **kwargs: Any) -> None:
        downloads.append(str(args[0] if args else kwargs.get("url")))
        raise provision.ProvisionError("stop-before-download")

    monkeypatch.setattr(provision, "_download", stop_download)
    step = _step()

    # no stamp -> shortcut refused, download attempted
    with pytest.raises(provision.ProvisionError):
        provision.Provisioner()._uv(root, step)
    assert len(downloads) == 1

    # stamp with a different sha256 -> shortcut refused
    stamp_path.parent.mkdir(parents=True, exist_ok=True)
    stamp_path.write_text(
        json.dumps({"version": provision.UV_VERSION, "sha256": "f" * 64}), encoding="utf-8"
    )
    with pytest.raises(provision.ProvisionError):
        provision.Provisioner()._uv(root, step)
    assert len(downloads) == 2

    # stamp bound to the current pin -> shortcut accepted, no download
    stamp_path.write_text(
        json.dumps({"version": provision.UV_VERSION, "sha256": provision.UV_SHA256}),
        encoding="utf-8",
    )
    step2 = _step()
    provision.Provisioner()._uv(root, step2)
    assert len(downloads) == 2, "matching stamp must skip the download"
    assert step2["detail"], "shortcut should report the existing artifact"
