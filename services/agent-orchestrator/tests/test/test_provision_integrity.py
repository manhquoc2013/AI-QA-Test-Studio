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
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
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
