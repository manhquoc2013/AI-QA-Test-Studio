"""On-demand provisioning of the third-party MCP launchers (F-048).

A builtin manifest that calls `uvx` or `npx` only works where those tools exist.
Shipping two gigabytes of wheels and a browser inside the installer is the other
extreme: every upstream release would force a full re-release. This module is the
middle: one job, started from the MCP tab, that downloads the four pieces into
the app's own data directory and reports each step's state and byte count.

The job runs in a thread and is polled — the same shape as the rest of the app's
long work. Nothing here is a security boundary: the URLs are pinned constants,
the writes stay under ``runtime_root()`` and no manifest value is interpolated
into a command line.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import uuid
import zipfile
from pathlib import Path
from typing import Any, Callable, Optional

#: Pinned downloads. A version bump is a deliberate change, never "latest".
UV_VERSION = "0.13.14"
UV_URL = (
    "https://github.com/astral-sh/uv/releases/download/"
    f"{UV_VERSION}/uv-x86_64-pc-windows-msvc.zip"
)
NODE_VERSION = "22.14.0"
NODE_URL = f"https://nodejs.org/dist/v{NODE_VERSION}/node-v{NODE_VERSION}-win-x64.zip"
PY_TOOLS = ("markitdown-mcp", "browser-use")
NODE_PACKAGES = ("@upstash/context7-mcp", "@playwright/mcp")

#: (id, label) — the wire shape the panel renders, in the order it runs.
STEPS: tuple[tuple[str, str], ...] = (
    ("uv", "Bộ chạy uv"),
    ("python-tools", "Gói Python: markitdown, browser-use"),
    ("node", "Node.js và hai server MCP"),
    ("chromium", "Trình duyệt Chromium cho Playwright"),
)


def runtime_root() -> Path:
    """Where provisioned pieces live: the app's own directory, never the install."""
    configured = os.environ.get("QA_RUNTIME_DIR")
    if configured:
        return Path(configured)
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    return Path(base) / "ai-qa-test-studio" / "runtime"


class ProvisionError(RuntimeError):
    """One step failed; the message is the person-facing reason."""


def _download(url: str, target: Path, progress: Callable[[int, int], None]) -> None:
    """Fetch ``url`` to ``target``, reporting (done, total) as it goes."""
    attempts = 3
    for attempt in range(1, attempts + 1):
        try:
            _download_once(url, target, progress)
            return
        except Exception:
            if attempt == attempts:
                raise
            # A dropped connection is the normal failure on a slow link: wait,
            # then start the transfer again from zero rather than leave a stub.
            time.sleep(2 * attempt)


def _download_once(url: str, target: Path, progress: Callable[[int, int], None]) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix + ".part")
    with urllib.request.urlopen(url, timeout=60) as response:  # noqa: S310 - pinned https
        total = int(response.headers.get("Content-Length") or 0)
        done = 0
        with partial.open("wb") as handle:
            while True:
                chunk = response.read(262_144)
                if not chunk:
                    break
                handle.write(chunk)
                done += len(chunk)
                progress(done, total)
    partial.replace(target)


def _unzip(archive: Path, destination: Path, flatten: Optional[str] = None) -> None:
    """Extract a zip; with ``flatten`` drop that single top-level folder."""
    with zipfile.ZipFile(archive) as bundle:
        bundle.extractall(destination)
    if flatten:
        inner = destination / flatten
        if inner.is_dir():
            for child in inner.iterdir():
                target = destination / child.name
                if target.exists():
                    shutil.rmtree(target) if target.is_dir() else target.unlink()
                child.replace(target)
            inner.rmdir()


class Provisioner:
    """Runs one provisioning job at a time; a second start returns the live one."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._jobs: dict[str, dict[str, Any]] = {}
        self._active: Optional[str] = None

    # -- public seam -------------------------------------------------------

    def start(self) -> dict[str, Any]:
        with self._lock:
            live = self._jobs.get(self._active or "")
            if live is not None and live["state"] == "running":
                return live
            job = {
                "id": f"prov-{uuid.uuid4().hex[:12]}",
                "state": "running",
                "root": str(runtime_root()),
                "steps": [
                    {"id": ident, "label": label, "state": "pending", "detail": None,
                     "done": 0, "total": 0}
                    for ident, label in STEPS
                ],
                "started_at": time.time(),
            }
            self._jobs[job["id"]] = job
            self._active = job["id"]
        threading.Thread(target=self._run, args=(job,), name="mcp-provision", daemon=True).start()
        return job

    def retry(self, job_id: str) -> Optional[dict[str, Any]]:
        """Run again after a failure. Finished steps are skipped by artifact."""
        previous = self.get(job_id)
        if previous is None:
            return None
        if previous["state"] == "running":
            return previous
        return self.start()

    def get(self, job_id: str) -> Optional[dict[str, Any]]:
        with self._lock:
            return self._jobs.get(job_id)

    def latest(self) -> Optional[dict[str, Any]]:
        with self._lock:
            return self._jobs.get(self._active or "")

    # -- steps -------------------------------------------------------------

    def _run(self, job: dict[str, Any]) -> None:
        root = Path(job["root"])
        root.mkdir(parents=True, exist_ok=True)
        handlers = {
            "uv": self._uv,
            "python-tools": self._python_tools,
            "node": self._node,
            "chromium": self._chromium,
        }
        for index, (ident, _label) in enumerate(STEPS):
            step = job["steps"][index]
            step["state"] = "running"
            try:
                handlers[ident](root, step)
            except Exception as exc:  # one failed step stops the job; the rest stay pending
                step["state"] = "failed"
                step["detail"] = f"{type(exc).__name__}: {exc}"[:400]
                job["state"] = "failed"
                return
            step["state"] = "done"
        job["state"] = "done"

    def _progress(self, step: dict[str, Any]) -> Callable[[int, int], None]:
        def report(done: int, total: int) -> None:
            step["done"] = done
            step["total"] = total

        return report

    def _uv(self, root: Path, step: dict[str, Any]) -> None:
        uv_exe = root / "uv" / "uv.exe"
        if uv_exe.exists():
            step["detail"] = f"đã có sẵn {uv_exe}"
            step["done"] = step["total"] = uv_exe.stat().st_size
            return
        archive = root / "downloads" / f"uv-{UV_VERSION}.zip"
        _download(UV_URL, archive, self._progress(step))
        _unzip(archive, root / "uv")
        archive.unlink(missing_ok=True)
        if not uv_exe.exists():
            raise ProvisionError("gói uv không chứa uv.exe")

    def _python_tools(self, root: Path, step: dict[str, Any]) -> None:
        uv_exe = root / "uv" / "uv.exe"
        if not uv_exe.exists():
            raise ProvisionError("thiếu uv — bước trước chưa xong")
        installed = root / "uv-tools"
        missing = [name for name in PY_TOOLS if not (installed / name).is_dir()]
        if not missing:
            step["detail"] = "đã có sẵn cả hai gói"
            return
        env = {
            **os.environ,
            "UV_CACHE_DIR": str(root / "uv-cache"),
            "UV_TOOL_DIR": str(root / "uv-tools"),
            "UV_TOOL_BIN_DIR": str(root / "uv-bin"),
            "UV_LINK_MODE": "copy",
        }
        for package in missing:
            step["detail"] = f"đang cài {package}"
            result = self._run_with_retry(
                [str(uv_exe), "tool", "install", package],
                env=env,
            )
            if result.returncode != 0:
                raise ProvisionError(f"uv không cài được {package}: {result.stderr[-300:]}")

    def _node(self, root: Path, step: dict[str, Any]) -> None:
        node_dir = root / "node"
        node_exe = node_dir / "node.exe"
        if not node_exe.exists():
            archive = root / "downloads" / f"node-v{NODE_VERSION}-win-x64.zip"
            _download(NODE_URL, archive, self._progress(step))
            _unzip(archive, node_dir, flatten=f"node-v{NODE_VERSION}-win-x64")
            archive.unlink(missing_ok=True)
        if not node_exe.exists():
            raise ProvisionError("gói Node.js không chứa node.exe")
        npm = node_dir / "node_modules" / "npm" / "bin" / "npm-cli.js"
        if (node_dir / "node_modules" / "@playwright" / "mcp").is_dir():
            step["detail"] = "đã có sẵn hai server Node"
            return
        step["detail"] = "đang cài hai server Node"
        result = self._run_with_retry(
            [str(node_exe), str(npm), "install", "--prefix", str(node_dir),
             "--omit=dev", "--no-audit", "--no-fund", *NODE_PACKAGES],
        )
        if result.returncode != 0:
            raise ProvisionError(f"npm thất bại: {result.stderr[-300:]}")

    def _chromium(self, root: Path, step: dict[str, Any]) -> None:
        node_exe = root / "node" / "node.exe"
        cli = root / "node" / "node_modules" / "playwright" / "cli.js"
        if not node_exe.exists() or not cli.exists():
            raise ProvisionError("thiếu Playwright — bước Node chưa xong")
        if any((root / "pw-browsers").glob("chromium-*")):
            step["detail"] = "Chromium đã có sẵn"
            return
        step["detail"] = "đang tải Chromium"
        result = self._run_with_retry(
            [str(node_exe), str(cli), "install", "chromium"],
            env={**os.environ, "PLAYWRIGHT_BROWSERS_PATH": str(root / "pw-browsers")},
        )
        if result.returncode != 0:
            raise ProvisionError(f"Playwright không tải được Chromium: {result.stderr[-300:]}")

    @staticmethod
    def _run_with_retry(command: list[str], *, env: Optional[dict[str, str]] = None,
                        attempts: int = 3) -> subprocess.CompletedProcess[str]:
        """Run a downloader/installer, retrying the transient failures only."""
        last: Optional[subprocess.CompletedProcess[str]] = None
        for attempt in range(1, attempts + 1):
            last = subprocess.run(
                command, env=env, capture_output=True, text=True, timeout=1800, check=False
            )
            if last.returncode == 0:
                return last
            if attempt < attempts:
                time.sleep(2 * attempt)
        assert last is not None
        return last

    # -- read model --------------------------------------------------------

    @staticmethod
    def summary(job: Optional[dict[str, Any]]) -> dict[str, Any]:
        """The wire body: ids, labels, states, byte counters — no local paths."""
        if job is None:
            return {"job": None, "steps": [], "state": "idle"}
        return {
            "job": job["id"],
            "state": job["state"],
            "steps": [
                {
                    "id": step["id"],
                    "label": step["label"],
                    "state": step["state"],
                    "detail": step["detail"],
                    "done": step["done"],
                    "total": step["total"],
                }
                for step in job["steps"]
            ],
        }


def runtime_env(root: Optional[Path] = None) -> dict[str, str]:
    """Environment that makes the builtin manifests find the provisioned pieces.

    The manifests name ``@bin/uv/uv.exe`` and friends; pointing ``QA_BINARIES_DIR``
    at the runtime root is what makes that token resolve after a provisioning run.
    """
    return {"QA_BINARIES_DIR": str(root or runtime_root())}


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


__all__ = [
    "NODE_PACKAGES",
    "NODE_URL",
    "NODE_VERSION",
    "PY_TOOLS",
    "ProvisionError",
    "Provisioner",
    "STEPS",
    "UV_URL",
    "runtime_env",
    "runtime_root",
]


# ``sys`` is imported for the frozen-build branch other modules share; keep the
# reference so a lint pass does not drop it as unused.
_ = sys
