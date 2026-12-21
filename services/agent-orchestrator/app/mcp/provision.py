"""On-demand provisioning of the third-party MCP launchers (F-048).

A builtin manifest that calls `uvx` or `npx` only works where those tools exist.
Shipping two gigabytes of wheels and a browser inside the installer is the other
extreme: every upstream release would force a full re-release. This module is the
middle: one job, started from the MCP tab, that downloads the four pieces into
the app's own data directory and reports each step's state and byte count.

The job runs in a thread and is polled — the same shape as the rest of the app's
long work. What makes a download trustworthy is not the URL alone but the
digest: every archive is checked against a pinned SHA-256 before it is
extracted, package names carry exact versions, and a "already present" shortcut
only holds while a stamp on disk matches both. Child processes get an
allowlisted environment, never the app's own (which may carry a credentialed
index URL), and a failure message is scrubbed before it reaches the panel.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import threading
import time
import urllib.request
import uuid
import zipfile
from pathlib import Path
from typing import Any, Callable, Optional

#: Pinned downloads. A version bump is a deliberate change, never "latest"; the
#: digest moves with it, published by upstream (uv's ``.sha256`` asset, Node's
#: ``SHASUMS256.txt``) for exactly these files.
UV_VERSION = "0.13.14"
UV_URL = (
    "https://github.com/astral-sh/uv/releases/download/"
    f"{UV_VERSION}/uv-x86_64-pc-windows-msvc.zip"
)
UV_SHA256 = "6590eab7ee7abf178b34ac8213e3b9ecff61c79c04a4f84cc381481cd0269113"
NODE_VERSION = "22.14.0"
NODE_URL = f"https://nodejs.org/dist/v{NODE_VERSION}/node-v{NODE_VERSION}-win-x64.zip"
NODE_SHA256 = "55b639295920b219bb2acbcfa00f90393a2789095b7323f79475c9f34795f217"

#: Exact versions. An unpinned name resolves to whatever upstream publishes that
#: day, which turns a reinstall into a silent dependency swap; these match the
#: versions whose MCP handshake was verified against this client.
PY_TOOLS = ("markitdown-mcp==0.0.1a9", "browser-use==1.0.12")
NODE_PACKAGES = ("@upstash/context7-mcp@4.9.9", "@playwright/mcp@0.0.87")

#: What a child process may inherit. The app's own environment can hold an index
#: URL with credentials; a downloader never needs it, so it never sees it.
CHILD_ENV_ALLOW = (
    "PATH",
    "SystemRoot",
    "SYSTEMROOT",
    "SystemDrive",
    "COMSPEC",
    "PATHEXT",
    "TEMP",
    "TMP",
    "USERPROFILE",
    "APPDATA",
    "LOCALAPPDATA",
    "HOMEDRIVE",
    "HOMEPATH",
    "HOME",
    "NUMBER_OF_PROCESSORS",
    "PROCESSOR_ARCHITECTURE",
)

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


_CREDENTIALS_IN_URL = re.compile(r"(://)[^/@\s]+@")
#: A secret is just as readable when it travels in a query string, an
#: Authorization header or a JSON body as when it sits in a URL's userinfo, and a
#: 401 page echoes all three back. Each shape gets the same redaction.
_SECRET_IN_QUERY = re.compile(
    r"(?i)([?&](?:token|access_token|id_token|api_key|apikey|key|sig|signature"
    r"|password|secret)=)[^&\s\"']+"
)
_AUTH_SCHEME = re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{8,}")
_SECRET_FIELD = re.compile(
    r"(?i)(\"?(?:token|access_token|id_token|api_key|apikey|secret|password|authorization)\"?"
    r"\s*[:=]\s*\"?)[^\"\s,}]{6,}"
)


def _safe(text: str) -> str:
    """One panel-safe line: no newlines, no credential in any shape it arrives."""
    collapsed = " ".join(str(text).split())
    redacted = _CREDENTIALS_IN_URL.sub(r"\1[REDACTED]@", collapsed)
    redacted = _SECRET_IN_QUERY.sub(r"\1[REDACTED]", redacted)
    redacted = _AUTH_SCHEME.sub(r"\1 [REDACTED]", redacted)
    redacted = _SECRET_FIELD.sub(r"\1[REDACTED]", redacted)
    return redacted[:300]


def _child_env(extra: dict[str, str]) -> dict[str, str]:
    """The environment a downloader may see: allowlist plus what this step adds."""
    env = {name: os.environ[name] for name in CHILD_ENV_ALLOW if name in os.environ}
    env.update(extra)
    return env


def _package_name(spec: str) -> str:
    """The name a spec installs under: ``pkg==1.0`` → ``pkg``, ``@s/n@1.0`` → ``@s/n``."""
    if "==" in spec:
        return spec.split("==", 1)[0]
    # A scoped npm package starts with '@', so only the LAST '@' introduces a version.
    at = spec.rfind("@")
    return spec[:at] if at > 0 else spec


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _stamp_path(root: Path, ident: str) -> Path:
    return root / "provisioned" / f"{ident}.json"


def _stamp_matches(root: Path, ident: str, payload: dict[str, Any]) -> bool:
    """True only when this machine's artifact came from exactly these pins."""
    try:
        return json.loads(_stamp_path(root, ident).read_text(encoding="utf-8")) == payload
    except (OSError, ValueError):
        return False


def _write_stamp(root: Path, ident: str, payload: dict[str, Any]) -> None:
    path = _stamp_path(root, ident)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")


def _tree_size(root: Path) -> int:
    return sum(child.stat().st_size for child in root.rglob("*") if child.is_file())


def _installed_tool(installed: Path, spec: str) -> Optional[dict[str, Any]]:
    """What uv actually left on disk for one pinned spec, or ``None`` if nothing.

    The stamp records this measured identity instead of the requested spec, so a
    directory from a different version — or left behind by an install that exited
    before writing the package — cannot satisfy the "already present" shortcut.
    """
    root = installed / _package_name(spec)
    if not root.is_dir():
        return None
    # The tool's own dist-info, not the first one alphabetically: a tool venv also
    # carries its dependencies' metadata, and annotated_types must not stand in
    # for markitdown_mcp as the measured identity.
    wanted = _package_name(spec).split("/")[-1].replace("-", "_").lower()
    dist = sorted(
        (
            child
            for child in root.glob("Lib/site-packages/*.dist-info")
            if child.name.lower().startswith(wanted)
        ),
        key=lambda child: child.name,
    )
    return {"dir": root.name, "dist": dist[0].name if dist else "", "size": _tree_size(root)}


def _node_versions(node_dir: Path) -> dict[str, str]:
    """The versions npm resolved on disk, keyed by package name; "" when absent."""
    versions: dict[str, str] = {}
    for spec in NODE_PACKAGES:
        name = _package_name(spec)
        try:
            body = json.loads(
                (node_dir / "node_modules" / name / "package.json").read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            versions[name] = ""
            continue
        versions[name] = str(body.get("version") or "")
    return versions


def _chromium_artifact(root: Path) -> Optional[dict[str, Any]]:
    """Identity of the Chromium build actually on disk: revision-named dir + exe size."""
    for candidate in sorted((root / "pw-browsers").glob("chromium-*")):
        # Playwright has shipped this as chrome-win and, since 1.49, chrome-win64.
        for exe in sorted(candidate.glob("*/chrome.exe")):
            return {
                "browser": candidate.name,
                "exe": exe.parent.name,
                "exe_size": exe.stat().st_size,
            }
    return None


#: S-1 / F-104 AC-13: a pin is exactly 64 hex characters; anything else is a
#: configuration bug refused before any network call or ``.part`` file exists.
_SHA256_PIN = re.compile(r"[0-9a-fA-F]{64}")


def _download(
    url: str,
    target: Path,
    progress: Callable[[int, int], None],
    *,
    expected_sha256: str,
) -> None:
    """Fetch ``url`` to ``target``, reporting (done, total) as it goes."""
    if not isinstance(expected_sha256, str) or not _SHA256_PIN.fullmatch(expected_sha256):
        raise ProvisionError(
            "mã băm SHA-256 pin không hợp lệ: cần đúng 64 ký tự hex"
        )
    attempts = 3
    for attempt in range(1, attempts + 1):
        try:
            _download_once(url, target, progress, expected_sha256)
            return
        except ProvisionError:
            # A bad digest (or an invalid archive) is deterministic — retrying
            # the same bytes cannot fix it and would only hide the refusal.
            raise
        except Exception:
            if attempt == attempts:
                raise
            # A dropped connection is the normal failure on a slow link: wait,
            # then start the transfer again from zero rather than leave a stub.
            time.sleep(2 * attempt)


def _download_once(
    url: str,
    target: Path,
    progress: Callable[[int, int], None],
    expected_sha256: str,
) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix + ".part")
    try:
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
        # Verify the finished bytes before the rename: a mismatched download never
        # becomes the artifact we later extract and execute.
        actual = _sha256(partial)
        if actual.lower() != expected_sha256.lower():
            raise ProvisionError(
                "tệp tải về không khớp mã băm SHA-256 "
                f"(mong {expected_sha256[:12]}…, nhận {actual[:12]}…) — đã xoá"
            )
        partial.replace(target)
    except BaseException:
        # Any failure — dropped link, digest mismatch, replace error — removes
        # the ``.part`` stub so a later attempt never resumes a corrupt stub.
        partial.unlink(missing_ok=True)
        raise


def _checked_member_target(destination: Path, name: str) -> Path:
    """Reject absolute, drive-qualified or ``..`` zip members before any write."""
    normalized = name.replace("\\", "/")
    if (
        not normalized
        or normalized.startswith("/")
        or re.match(r"^[A-Za-z]:", normalized)
        or any(part == ".." for part in normalized.split("/"))
    ):
        raise ProvisionError(f"tệp nén chứa đường dẫn không hợp lệ: {name!r}")
    base = destination.resolve()
    target = (base / normalized).resolve()
    if not target.is_relative_to(base):
        raise ProvisionError(f"tệp nén vượt ra ngoài thư mục đích: {name!r}")
    return target


def _unzip(archive: Path, destination: Path, flatten: Optional[str] = None) -> None:
    """Extract a zip; with ``flatten`` drop that single top-level folder.

    Every member is validated before extraction: no absolute path, no ``..``
    component and no symlink may escape ``destination`` (M-08).
    """
    with zipfile.ZipFile(archive) as bundle:
        members = bundle.infolist()
        for info in members:
            mode = (info.external_attr >> 16) & 0o170000
            if mode == stat.S_IFLNK:
                raise ProvisionError(f"tệp nén chứa liên kết không được phép: {info.filename!r}")
            _checked_member_target(destination, info.filename)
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
                step["detail"] = _safe(f"{type(exc).__name__}: {exc}")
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
        stamp = {"version": UV_VERSION, "sha256": UV_SHA256}
        if uv_exe.exists() and _stamp_matches(root, "uv", stamp):
            step["detail"] = f"đã có sẵn {uv_exe}"
            step["done"] = step["total"] = uv_exe.stat().st_size
            return
        archive = root / "downloads" / f"uv-{UV_VERSION}.zip"
        _download(UV_URL, archive, self._progress(step), expected_sha256=UV_SHA256)
        _unzip(archive, root / "uv")
        archive.unlink(missing_ok=True)
        if not uv_exe.exists():
            raise ProvisionError("gói uv không chứa uv.exe")
        _write_stamp(root, "uv", stamp)

    def _python_tools(self, root: Path, step: dict[str, Any]) -> None:
        uv_exe = root / "uv" / "uv.exe"
        if not uv_exe.exists():
            raise ProvisionError("thiếu uv — bước trước chưa xong")
        installed = root / "uv-tools"
        present = {spec: _installed_tool(installed, spec) for spec in PY_TOOLS}
        stamp = {"uv": UV_VERSION, "measured": present}
        if all(present.values()) and _stamp_matches(root, "python-tools", stamp):
            step["detail"] = "đã có sẵn cả hai gói"
            return
        env = _child_env({
            "UV_CACHE_DIR": str(root / "uv-cache"),
            "UV_TOOL_DIR": str(root / "uv-tools"),
            "UV_TOOL_BIN_DIR": str(root / "uv-bin"),
            "UV_LINK_MODE": "copy",
        })
        for package in PY_TOOLS:
            measured = present[package]
            if measured is not None and measured["dist"]:
                continue
            step["detail"] = f"đang cài {_package_name(package)}"
            result = self._run_with_retry(
                [str(uv_exe), "tool", "install", package],
                env=env,
            )
            if result.returncode != 0:
                raise ProvisionError(
                    _safe(f"uv không cài được {_package_name(package)}: {result.stderr}")
                )
        # A stamp is a claim about the disk, so it is written from what the install
        # measured — never from what was requested. uv exiting 0 while the tool
        # directory stays empty is exactly the case a stamp must not hide.
        resolved = {spec: _installed_tool(installed, spec) for spec in PY_TOOLS}
        absent = [
            _package_name(spec)
            for spec, value in resolved.items()
            if not value or not value["dist"]
        ]
        if absent:
            raise ProvisionError(_safe("uv báo xong nhưng thiếu gói: " + ", ".join(absent)))
        _write_stamp(root, "python-tools", {"uv": UV_VERSION, "measured": resolved})

    def _node(self, root: Path, step: dict[str, Any]) -> None:
        node_dir = root / "node"
        node_exe = node_dir / "node.exe"
        node_stamp = {"version": NODE_VERSION, "sha256": NODE_SHA256}
        if not (node_exe.exists() and _stamp_matches(root, "node", node_stamp)):
            archive = root / "downloads" / f"node-v{NODE_VERSION}-win-x64.zip"
            _download(NODE_URL, archive, self._progress(step), expected_sha256=NODE_SHA256)
            _unzip(archive, node_dir, flatten=f"node-v{NODE_VERSION}-win-x64")
            archive.unlink(missing_ok=True)
            _write_stamp(root, "node", node_stamp)
        if not node_exe.exists():
            raise ProvisionError("gói Node.js không chứa node.exe")
        packages_stamp = {"node": NODE_VERSION, "resolved": _node_versions(node_dir)}
        if (
            (node_dir / "node_modules" / "@playwright" / "mcp").is_dir()
            and all(packages_stamp["resolved"].values())
            and _stamp_matches(root, "node-packages", packages_stamp)
        ):
            step["detail"] = "đã có sẵn hai server Node"
            return
        npm = node_dir / "node_modules" / "npm" / "bin" / "npm-cli.js"
        if not npm.exists():
            # ``npm install --prefix <dir>`` rewrites node_modules from that
            # directory's package.json, so the first package install deletes the
            # npm the Node archive shipped in. A re-provision therefore has no npm
            # to run; restore it from the pinned archive instead of failing.
            archive = root / "downloads" / f"node-v{NODE_VERSION}-win-x64.zip"
            _download(NODE_URL, archive, self._progress(step), expected_sha256=NODE_SHA256)
            _unzip(archive, node_dir, flatten=f"node-v{NODE_VERSION}-win-x64")
            archive.unlink(missing_ok=True)
        if not npm.exists():
            raise ProvisionError("gói Node.js không chứa npm")
        step["detail"] = "đang cài hai server Node"
        result = self._run_with_retry(
            [str(node_exe), str(npm), "install", "--prefix", str(node_dir),
             "--omit=dev", "--no-audit", "--no-fund", *NODE_PACKAGES],
            env=_child_env({}),
        )
        if result.returncode != 0:
            raise ProvisionError(_safe(f"npm thất bại: {result.stderr}"))
        # Bind the stamp to the versions npm resolved, not to the requested specs:
        # a reinstall that silently swapped a dependency then fails the next check.
        resolved = _node_versions(node_dir)
        absent = [name for name, version in resolved.items() if not version]
        if absent:
            raise ProvisionError(_safe("npm báo xong nhưng thiếu server: " + ", ".join(absent)))
        _write_stamp(root, "node-packages", {"node": NODE_VERSION, "resolved": resolved})

    def _chromium(self, root: Path, step: dict[str, Any]) -> None:
        node_exe = root / "node" / "node.exe"
        cli = root / "node" / "node_modules" / "playwright" / "cli.js"
        if not node_exe.exists() or not cli.exists():
            raise ProvisionError("thiếu Playwright — bước Node chưa xong")
        artifact = _chromium_artifact(root)
        chromium_stamp = {"node": NODE_VERSION, "artifact": artifact}
        if artifact is not None and _stamp_matches(root, "chromium", chromium_stamp):
            step["detail"] = "Chromium đã có sẵn"
            return
        step["detail"] = "đang tải Chromium"
        result = self._run_with_retry(
            [str(node_exe), str(cli), "install", "chromium"],
            env=_child_env({"PLAYWRIGHT_BROWSERS_PATH": str(root / "pw-browsers")}),
        )
        if result.returncode != 0:
            raise ProvisionError(_safe(f"Playwright không tải được Chromium: {result.stderr}"))
        installed_artifact = _chromium_artifact(root)
        if installed_artifact is None:
            raise ProvisionError("Playwright báo xong nhưng không có chrome.exe")
        _write_stamp(root, "chromium", {"node": NODE_VERSION, "artifact": installed_artifact})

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
