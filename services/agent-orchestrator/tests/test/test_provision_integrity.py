"""S-1/S-2 (M-020 reopen, security review): the provisioner must not trust bytes.

The download steps fetch archives and then extract and execute them, so the
digest check is the only thing between a compromised mirror and code running as
the user. These tests pin the four behaviours the refactor introduced:

* an archive whose SHA-256 differs is refused and its ``.part`` removed;
* a failure message is scrubbed of credentials before it reaches the panel;
* a child process never inherits the app's credentialed environment;
* an "already present" shortcut only holds while the on-disk stamp matches the
  pins, so a planted artifact is re-provisioned instead of trusted forever.
"""
from __future__ import annotations

import hashlib
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import SimpleNamespace
from typing import Iterator

import pytest

from app.mcp import provision


class _Handler(BaseHTTPRequestHandler):
    payload = b""

    def do_GET(self) -> None:  # noqa: N802 - http.server API
        self.send_response(200)
        self.send_header("Content-Length", str(len(self.payload)))
        self.end_headers()
        self.wfile.write(self.payload)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        """Silence the request log; the test asserts on the client, not the wire."""


@pytest.fixture()
def serve(tmp_path: Path) -> Iterator[tuple[str, bytes]]:
    payload = b"uv-bytes" * 1024
    _Handler.payload = payload
    server = HTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/uv.zip", payload
    finally:
        server.shutdown()
        server.server_close()


def test_a_matching_digest_lands_the_file(tmp_path: Path, serve: tuple[str, bytes]) -> None:
    url, payload = serve
    target = tmp_path / "uv.zip"
    provision._download(
        url, target, lambda done, total: None, expected_sha256=hashlib.sha256(payload).hexdigest()
    )
    assert target.read_bytes() == payload
    assert not target.with_suffix(target.suffix + ".part").exists()


def test_a_mismatched_digest_is_refused_and_leaves_no_file(
    tmp_path: Path, serve: tuple[str, bytes]
) -> None:
    url, _payload = serve
    target = tmp_path / "uv.zip"
    with pytest.raises(provision.ProvisionError, match="không khớp mã băm SHA-256"):
        provision._download(url, target, lambda done, total: None, expected_sha256="0" * 64)
    assert not target.exists()
    assert not target.with_suffix(target.suffix + ".part").exists()


def test_a_failure_message_cannot_carry_a_credential(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PIP_INDEX_URL", "https://user:s3cret@index.example/simple")
    message = provision._safe(
        "ERROR\n  pip failed at https://user:s3cret@index.example/simple while fetching"
    )
    assert "\n" not in message
    assert "s3cret" not in message
    assert "[REDACTED]@" in message


def test_the_child_environment_is_an_allowlist(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PIP_INDEX_URL", "https://user:s3cret@index.example/simple")
    monkeypatch.setenv("UV_CACHE_DIR", str(Path("should-not-cross")))
    env = provision._child_env({"UV_TOOL_DIR": "explicit"})
    assert "PIP_INDEX_URL" not in env
    assert "UV_CACHE_DIR" not in env
    assert env["UV_TOOL_DIR"] == "explicit"


def test_a_pinned_spec_reports_the_directory_it_creates() -> None:
    assert provision._package_name("markitdown-mcp==0.0.1a9") == "markitdown-mcp"
    assert provision._package_name("@playwright/mcp@0.0.87") == "@playwright/mcp"


def test_a_shortcut_holds_only_while_the_stamp_matches(tmp_path: Path) -> None:
    pins = {"version": provision.UV_VERSION, "sha256": provision.UV_SHA256}
    assert provision._stamp_matches(tmp_path, "uv", pins) is False  # never provisioned
    provision._write_stamp(tmp_path, "uv", pins)
    assert provision._stamp_matches(tmp_path, "uv", pins) is True
    # A different version (or digest) means the artifact on disk is not the one
    # these pins describe, so the step must run again rather than trust it.
    assert provision._stamp_matches(tmp_path, "uv", {"version": "0.0.1"}) is False


def test_a_failure_message_cannot_carry_a_bare_token() -> None:
    cases = {
        "GET https://api.example.com/v1/x?token=s3cr3tvalue123&page=2 failed": "s3cr3tvalue123",
        "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.payload.sig": "eyJhbGciOiJIUzI1NiJ9",
        '{"error":"unauthorized","access_token":"abc123def456ghi"}': "abc123def456ghi",
    }
    for raw, secret in cases.items():
        cleaned = provision._safe(raw)
        assert secret not in cleaned, cleaned
        assert "[REDACTED]" in cleaned, cleaned


def _fake_tool(root: Path, spec: str, version: str = "0.0.1") -> None:
    base = root / "uv-tools" / provision._package_name(spec) / "Lib" / "site-packages"
    base.mkdir(parents=True)
    name = provision._package_name(spec).split("/")[-1].replace("-", "_")
    (base / f"{name}-{version}.dist-info").mkdir()
    (base / f"{name}.py").write_text("x", encoding="utf-8")


def test_python_tools_stamp_records_what_the_install_left_on_disk(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "uv").mkdir()
    (tmp_path / "uv" / "uv.exe").write_bytes(b"stub")
    monkeypatch.setattr(
        provision.Provisioner,
        "_run_with_retry",
        staticmethod(lambda *args, **kwargs: SimpleNamespace(returncode=0, stderr="")),
    )
    step: dict[str, object] = {"detail": None, "done": 0, "total": 0}
    # uv exits 0 but installs nothing: a stamp now would be a claim about an
    # artifact that does not exist, so the step must fail instead.
    with pytest.raises(provision.ProvisionError, match="thiếu gói"):
        provision.Provisioner()._python_tools(tmp_path, step)
    assert not (tmp_path / "provisioned" / "python-tools.json").exists()

    for spec in provision.PY_TOOLS:
        _fake_tool(tmp_path, spec)
    provision.Provisioner()._python_tools(tmp_path, step)
    assert (tmp_path / "provisioned" / "python-tools.json").exists()
    # Second run: the stamp matches the measured identity, so nothing is installed.
    provision.Provisioner()._python_tools(tmp_path, step)
    assert step["detail"] == "đã có sẵn cả hai gói"


def test_node_stamp_binds_the_versions_npm_resolved(tmp_path: Path) -> None:
    versions = {"@upstash/context7-mcp@4.9.9": "4.9.9", "@playwright/mcp@0.0.87": "0.0.87"}
    for spec, version in versions.items():
        package = tmp_path / "node" / "node_modules" / provision._package_name(spec)
        package.mkdir(parents=True)
        (package / "package.json").write_text(json.dumps({"version": version}), encoding="utf-8")
    resolved = provision._node_versions(tmp_path / "node")
    assert resolved == {"@upstash/context7-mcp": "4.9.9", "@playwright/mcp": "0.0.87"}
    provision._write_stamp(
        tmp_path, "node-packages", {"node": provision.NODE_VERSION, "resolved": resolved}
    )
    package = tmp_path / "node" / "node_modules" / "@playwright" / "mcp" / "package.json"
    package.write_text(json.dumps({"version": "0.0.99"}), encoding="utf-8")
    # A reinstall that resolved a different version is not the stamped artifact.
    assert (
        provision._stamp_matches(
            tmp_path,
            "node-packages",
            {"node": provision.NODE_VERSION, "resolved": provision._node_versions(tmp_path / "node")},
        )
        is False
    )


def test_chromium_stamp_binds_the_browser_on_disk(tmp_path: Path) -> None:
    assert provision._chromium_artifact(tmp_path) is None
    # Playwright >= 1.49 extracts into chrome-win64, older builds into chrome-win.
    exe = tmp_path / "pw-browsers" / "chromium-1200" / "chrome-win64" / "chrome.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"MZ" * 1024)
    artifact = provision._chromium_artifact(tmp_path)
    assert artifact == {"browser": "chromium-1200", "exe": "chrome-win64", "exe_size": 2048}
    provision._write_stamp(
        tmp_path, "chromium", {"node": provision.NODE_VERSION, "artifact": artifact}
    )
    matches = lambda: provision._stamp_matches(  # noqa: E731 - one-line probe
        tmp_path,
        "chromium",
        {"node": provision.NODE_VERSION, "artifact": provision._chromium_artifact(tmp_path)},
    )
    assert matches() is True
    exe.write_bytes(b"MZ" * 2048)  # a different build replaces the bytes
    assert matches() is False
