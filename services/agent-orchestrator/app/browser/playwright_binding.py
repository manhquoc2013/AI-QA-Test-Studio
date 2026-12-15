"""Browser binding seam for M-006/F-020 (WO-browser-coder, design D2).

Three pieces live here, and the coder above them never sees a subprocess:

- ``BrowserBinding`` — the Protocol ``BrowserCoderAgent`` depends on: an a11y
  snapshot for a URL, one test run, and the evidence list of a run.
- ``McpRunnerClient`` — JSON-RPC 2.0 over stdio with newline-delimited frames,
  verified at the definition site (``crates/qa-runner-mcp/src/main.rs:70-157``:
  methods ``initialize``/``tools/list``/``tools/call``, framing separator ``\\n``;
  ``crates/qa-core-py/contracts/ipc.schema.json``: ``run_tests{command,
  timeout_sec}`` → ``{timed_out, duration_ms, passed, failed, exit_code,
  stdout_tail, stderr_tail, evidence_dir}``, ``collect_evidence{run_id}`` →
  ``{run_id, artifact_paths}``). ``is_error: true``, ``-32601`` and ``-32602``
  all become ``McpToolError`` so the caller fails closed. The two roots are
  configured the way the server reads them — env ``QA_WORKSPACE_ROOT`` and
  ``AI_QA_EVIDENCE_ROOT`` (main.rs:79, main.rs:896); the server takes no CLI
  arguments.
- ``FakeBrowserBinding`` — scripted, no subprocess: the test/sandbox binding.

``record_run_evidence`` writes the four AC-26 artifacts and masks the runner log
through ``secret_masker.mask`` before it touches disk (NFR-2).

Rejected (D2): the PyPI ``mcp`` SDK (pyproject pins pydantic only) and editing
qa-runner-mcp's tool contract (M-005 owns it). Reversal: when @playwright/mcp
exists, add another client behind the same Protocol.
"""

from __future__ import annotations

import json
import os
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Protocol, runtime_checkable
from urllib.parse import urlsplit

from app.browser.a11y_snapshot import DEFAULT_MAX_NODES, flatten_snapshot
from app.evidence.store import EvidenceStore
from app.security.secret_masker import mask

# JSON-RPC 2.0 reserved codes the server returns for a bad method / bad params.
ERROR_METHOD_NOT_FOUND = -32601
ERROR_INVALID_PARAMS = -32602

DEFAULT_TIMEOUT_SEC = 60

#: F-1: the runner child gets exactly these parent names, never ``os.environ``.
#: Anything else (a token, a proxy password, a cloud key) never crosses the seam.
_ENV_ALLOWLIST: tuple[str, ...] = (
    "PATH",
    "SYSTEMROOT",
    "SYSTEMDRIVE",
    "PATHEXT",
    "COMSPEC",
    "TEMP",
    "TMP",
    "HOME",
    "USERPROFILE",
    "LANG",
    "LC_ALL",
    "PYTHONIOENCODING",
)

#: Runner log lines: one ``key=value`` per fact so a grep finds the run.
_LOG_KIND = "runner_log"


class McpToolError(RuntimeError):
    """A qa-runner-mcp call failed (``is_error``, -32601 or -32602).

    ``code`` is the JSON-RPC error code when the server answered with one, so a
    caller can tell "wrong tool/params" (programming error) from a tool that ran
    and refused (runtime condition).
    """

    def __init__(self, message: str, *, code: int | None = None, tool: str | None = None) -> None:
        self.code = code
        self.tool = tool
        super().__init__(message)


class McpTransportError(McpToolError):
    """The provider child is gone (closed stdout, broken pipe, no process)."""


_ALLOWED_HTTP_SCHEMES = frozenset({"http", "https"})


def _require_http_url(url: str) -> str:
    """Validate an http(s) URL before it reaches the provider."""
    if not isinstance(url, str) or not url.strip():
        raise ValueError(f"snapshot needs a non-empty url, got {url!r}")
    candidate = url.strip()
    parts = urlsplit(candidate)
    if parts.scheme.lower() not in _ALLOWED_HTTP_SCHEMES or not parts.netloc:
        raise ValueError(
            f"refusing {parts.scheme or '<none>'} target {candidate!r}: only http(s) is allowed"
        )
    return candidate


@dataclass(frozen=True)
class RunResult:
    """One test run, as the runner reported it (never inferred locally)."""

    run_id: str
    timed_out: bool
    exit_code: int | None
    passed: int | None
    failed: int | None
    stdout_tail: str
    duration_ms: int
    evidence_dir: str
    stderr_tail: str = ""
    skipped: int | None = None
    check_results: list[dict[str, Any]] | None = None

    @property
    def green(self) -> bool:
        """True when the run finished, did not time out and exited 0."""
        return not self.timed_out and self.exit_code == 0


@runtime_checkable
class BrowserBinding(Protocol):
    """What the coder needs from a browser: a snapshot, a run, the evidence."""

    def snapshot(self, url: str, include_iframes: bool = False) -> dict[str, Any]:
        """Reduced a11y tree for ``url``: ``{"nodes": [...], "truncated": bool}``."""
        ...

    def run_tests(
        self,
        *,
        command: str,
        args: list[str] | tuple[str, ...] = (),
        cwd: str | None = None,
        timeout_sec: int = DEFAULT_TIMEOUT_SEC,
        run_id: str | None = None,
        project_id: str | None = None,
        case_id: str | None = None,
    ) -> RunResult: ...

    def collect_evidence(self, run_id: str) -> list[str]: ...


class McpRunnerClient:
    """JSON-RPC 2.0 stdio client for the ``qa-runner-mcp`` server.

    The process is spawned lazily on the first call and re-spawned if it died;
    every frame is one line of JSON, written and read under a lock because stdio
    is a single request/response channel.
    """

    def __init__(
        self,
        binary_path: str | Path,
        workspace_root: str | Path | None = None,
        evidence_root: str | Path | None = None,
        *,
        timeout_sec: int = DEFAULT_TIMEOUT_SEC,
    ) -> None:
        self._binary_path = str(binary_path)
        self._workspace_root = str(workspace_root) if workspace_root else None
        self._evidence_root = str(evidence_root) if evidence_root else None
        self._timeout_sec = int(timeout_sec)
        self._proc: subprocess.Popen[bytes] | None = None
        self._lock = threading.RLock()
        self._state_lock = threading.RLock()
        self._next_id = 0

    # -- lifecycle ---------------------------------------------------------

    def _env(self) -> dict[str, str]:
        env = {name: os.environ[name] for name in _ENV_ALLOWLIST if name in os.environ}
        if self._workspace_root:
            env["QA_WORKSPACE_ROOT"] = self._workspace_root
        if self._evidence_root:
            env["AI_QA_EVIDENCE_ROOT"] = self._evidence_root
        return env

    def _ensure_process(self) -> subprocess.Popen[bytes]:
        with self._state_lock:
            proc = self._proc
        if proc is not None and proc.poll() is None:
            return proc
        with self._state_lock:
            proc = self._proc
            if proc is not None and proc.poll() is None:
                return proc
            try:
                proc = subprocess.Popen(
                    [self._binary_path],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    env=self._env(),
                )
            except OSError as exc:  # missing binary, permission, ...
                raise McpTransportError(f"cannot spawn qa-runner-mcp: {exc}") from exc
            self._proc = proc
        # MCP handshake: the server answers `initialize` with its identity and
        # needs no `notifications/initialized` (main.rs:205-215).
        self._request("initialize", {})
        return proc

    def close(self) -> None:
        """Close stdin and stop the server; a dead process is not an error."""
        with self._lock:
            with self._state_lock:
                proc, self._proc = self._proc, None
        if proc is None:
            return
        try:
            if proc.stdin is not None:
                proc.stdin.close()
            proc.wait(timeout=5)
        except (OSError, subprocess.TimeoutExpired):  # pragma: no cover - best effort
            try:
                proc.kill()
            except OSError:
                pass

    def kill(self) -> None:
        """Kill the child without taking the framing lock (deadline overrun)."""
        with self._state_lock:
            proc, self._proc = self._proc, None
        if proc is None:
            return
        try:
            proc.kill()
        except OSError:  # pragma: no cover - already dead
            pass

    # -- framing -----------------------------------------------------------

    def _send(self, payload: dict[str, Any]) -> subprocess.Popen[bytes]:
        proc = self._ensure_process()
        assert proc.stdin is not None  # noqa: S101 - Popen always gets PIPE above
        try:
            proc.stdin.write((json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8"))
            proc.stdin.flush()
        except (BrokenPipeError, OSError) as exc:
            raise McpTransportError(
                f"qa-runner-mcp pipe closed while writing: {exc}"
            ) from exc
        return proc

    def _read_frame(self, proc: subprocess.Popen[bytes] | None = None) -> dict[str, Any]:
        if proc is None:
            with self._state_lock:
                proc = self._proc
        if proc is None or proc.stdout is None:  # pragma: no cover - defensive
            raise McpTransportError("qa-runner-mcp is not running")
        line = proc.stdout.readline()
        if not line:
            raise McpTransportError("qa-runner-mcp closed its stdout before answering")
        text = line.decode("utf-8", "replace").strip()
        try:
            frame = json.loads(text)
        except json.JSONDecodeError as exc:
            raise McpToolError(f"qa-runner-mcp sent a non-JSON frame: {exc}") from exc
        if not isinstance(frame, dict):
            raise McpToolError("qa-runner-mcp sent a frame that is not an object")
        return frame

    def _request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        # SIMPLIFICATION: no client-side read deadline. Ceiling: the server owns
        # the hard test timeout (it kills the child tree itself), so a well-behaved
        # server always answers. Upgrade path: a select-based deadline here once a
        # real browser binding (which can hang) sits behind this seam.
        with self._lock:
            self._next_id += 1
            request_id = f"req-{self._next_id}"
            proc = self._send(
                {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
            )
            for _ in range(64):  # bounded: skip frames that are not our answer
                # Read from the exact child we sent to: a timed-out worker from
                # an earlier attempt can never steal a respawned child's frame.
                frame = self._read_frame(proc)
                if frame.get("id") == request_id:
                    return frame
            raise McpToolError("qa-runner-mcp answered 64 foreign frames in a row")

    def call(self, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """One ``tools/call``; the tool's ``content`` object, or ``McpToolError``."""
        response = self._request("tools/call", {"name": tool, "arguments": dict(arguments)})
        error = response.get("error")
        if isinstance(error, dict):
            code = error.get("code")
            raise McpToolError(
                str(error.get("message") or "tool call failed"),
                code=int(code) if isinstance(code, int) else None,
                tool=tool,
            )
        result = response.get("result") or {}
        if result.get("is_error"):
            content = result.get("content")
            message = content.get("error") if isinstance(content, dict) else content
            raise McpToolError(str(message or "tool reported is_error"), tool=tool)
        content = result.get("content")
        return content if isinstance(content, dict) else {}

    # -- BrowserBinding ----------------------------------------------------

    def snapshot(self, url: str, include_iframes: bool = False) -> dict[str, Any]:
        """Reduced accessibility tree for ``url`` via the ``snapshot`` IPC tool.

        F-029 added ``snapshot`` as the additive 7th tool: the server answers
        ``{"nodes": [...], "meta": {...}}`` capped at 150 nodes, or a tool error
        when no browser backend is configured. A tool error surfaces as
        ``McpToolError`` — raw HTML never crosses this seam (ADR-003).
        """
        target = _require_http_url(url)
        return self.call(
            "snapshot", {"url": target, "include_iframes": bool(include_iframes)}
        )

    def run_tests(
        self,
        *,
        command: str,
        args: list[str] | tuple[str, ...] = (),
        cwd: str | None = None,
        timeout_sec: int = DEFAULT_TIMEOUT_SEC,
        run_id: str | None = None,
        project_id: str | None = None,
        case_id: str | None = None,
        checks: list[dict[str, Any]] | None = None,
    ) -> RunResult:
        arguments: dict[str, Any] = {"command": command, "timeout_sec": int(timeout_sec)}
        if args:
            arguments["args"] = [str(a) for a in args]
        if cwd:
            arguments["cwd"] = str(cwd)
        if checks is not None:
            arguments["checks"] = checks
        for key, value in (("run_id", run_id), ("project_id", project_id), ("case_id", case_id)):
            if value:
                arguments[key] = str(value)
        content = self.call("run_tests", arguments)
        # run_id: prefer the server's echo, fall back to the caller's id. When
        # neither exists the run has no key for evidence/patches, so it fails
        # closed — never a silent RunResult(run_id="") and never a locally
        # minted id (RunResult reports the runner, nothing inferred here).
        run_identifier = str(content.get("run_id") or "").strip() or str(run_id or "").strip()
        if not run_identifier:
            raise McpToolError(
                "run_tests returned no run_id and none was supplied; without a"
                " run_id the run's evidence could never be collected"
            )
        return RunResult(
            run_id=run_identifier,
            timed_out=bool(content.get("timed_out", False)),
            exit_code=_as_int(content.get("exit_code")),
            passed=_as_int(content.get("passed")),
            failed=_as_int(content.get("failed")),
            stdout_tail=str(content.get("stdout_tail") or ""),
            duration_ms=_as_int(content.get("duration_ms")) or 0,
            evidence_dir=str(content.get("evidence_dir") or ""),
            stderr_tail=str(content.get("stderr_tail") or ""),
            skipped=_as_int(content.get("skipped")),
            check_results=(
                content.get("check_results")
                if isinstance(content.get("check_results"), list)
                else None
            ),
        )

    def collect_evidence(self, run_id: str) -> list[str]:
        content = self.call("collect_evidence", {"run_id": str(run_id)})
        paths = content.get("artifact_paths")
        if not isinstance(paths, list):
            return []
        return [str(p) for p in paths]


class FakeBrowserBinding:
    """Scripted binding for tests and the sandbox: no subprocess, no browser.

    ``snapshot`` returns the scripted reduced tree, ``run_tests`` the scripted
    ``RunResult`` (or whatever a callable returns), ``collect_evidence`` the
    scripted artifact list. Every call is appended to ``calls`` so a test can
    assert the seam was actually reached.
    """

    def __init__(
        self,
        *,
        snapshot: dict[str, Any] | None = None,
        run: RunResult | Callable[..., RunResult] | None = None,
        evidence: list[str] | None = None,
    ) -> None:
        self._snapshot = (
            dict(snapshot) if snapshot is not None else {"nodes": [], "truncated": False}
        )
        self._run = run
        self._evidence = list(evidence or [])
        self.calls: list[dict[str, Any]] = []
        self.snapshot_calls: list[tuple[str, bool]] = []
        self.run_calls: list[dict[str, Any]] = []

    def snapshot(self, url: str, include_iframes: bool = False) -> dict[str, Any]:
        self.snapshot_calls.append((url, include_iframes))
        self.calls.append({"tool": "snapshot", "url": url, "include_iframes": include_iframes})
        return dict(self._snapshot)

    def run_tests(
        self,
        *,
        command: str,
        args: list[str] | tuple[str, ...] = (),
        cwd: str | None = None,
        timeout_sec: int = DEFAULT_TIMEOUT_SEC,
        run_id: str | None = None,
        project_id: str | None = None,
        case_id: str | None = None,
    ) -> RunResult:
        recorded = {
            "command": command,
            "args": list(args),
            "cwd": cwd,
            "timeout_sec": timeout_sec,
            "run_id": run_id,
            "project_id": project_id,
            "case_id": case_id,
        }
        self.run_calls.append(recorded)
        self.calls.append({"tool": "run_tests", **recorded})
        if callable(self._run):
            return self._run(**recorded)
        if isinstance(self._run, RunResult):
            return self._run
        return RunResult(
            run_id=str(run_id or "fake-run"),
            timed_out=False,
            exit_code=0,
            passed=0,
            failed=0,
            stdout_tail="",
            duration_ms=0,
            evidence_dir="",
        )

    def collect_evidence(self, run_id: str) -> list[str]:
        self.calls.append({"tool": "collect_evidence", "run_id": run_id})
        return list(self._evidence)


#: M-28: the only a11y node keys allowed to cross the evidence boundary. Raw
#: HTML and arbitrary element attributes never persist (ADR-003); ``test_id``
#: and ``placeholder`` are the bounded locator hints BrowserCoderAgent reads.
A11Y_NODE_KEYS: tuple[str, ...] = (
    "ref",
    "role",
    "name",
    "value",
    "depth",
    "parent_ref",
    "test_id",
    "placeholder",
)


def sanitize_a11y_node(node: Any) -> dict[str, Any] | None:
    """Keep only whitelisted scalar a11y keys from one node (M-28)."""
    if not isinstance(node, dict):
        return None
    entry: dict[str, Any] = {}
    for key in A11Y_NODE_KEYS:
        if key not in node:
            continue
        value = node[key]
        if isinstance(value, (dict, list, tuple, set, bytes)):
            continue
        if key == "depth":
            try:
                entry[key] = int(value)
            except (TypeError, ValueError):
                continue
        elif key == "parent_ref":
            entry[key] = None if value is None else str(value)
        else:
            entry[key] = "" if value is None else str(value)
    return entry


def reduced_a11y_tree(raw: Any, *, max_nodes: int = DEFAULT_MAX_NODES) -> dict[str, Any]:
    """Whitelist-reduce an a11y tree to ``{nodes, truncated}`` for persistence."""
    if isinstance(raw, dict) and isinstance(raw.get("nodes"), list):
        nodes = raw["nodes"]
        truncated = bool(raw.get("truncated"))
    else:
        flat = flatten_snapshot(raw, max_nodes=max_nodes)
        nodes = flat.get("nodes") if isinstance(flat, dict) else []
        truncated = bool(flat.get("truncated")) if isinstance(flat, dict) else False
    cleaned = [
        entry
        for entry in (sanitize_a11y_node(node) for node in (nodes or []))
        if entry is not None
    ]
    if len(cleaned) > max_nodes:
        cleaned = cleaned[:max_nodes]
        truncated = True
    return {"nodes": cleaned, "truncated": truncated}


def record_run_evidence(
    store: EvidenceStore,
    *,
    project_id: str,
    run_id: str,
    case_id: str,
    run: RunResult,
    a11y_raw: dict[str, Any] | None = None,
    screenshot: bytes | Path | None = None,
    patch_diff: str | None = None,
    max_nodes: int = DEFAULT_MAX_NODES,
) -> list[str]:
    """Persist the four AC-26 artifacts; returns their relative paths in order.

    The runner log is masked before it is written (NFR-2): stdout/stderr of a
    failed login flow is exactly where a credential shows up. ``a11y_raw`` may be
    a raw a11y tree (flattened here) or an already-reduced ``{"nodes": [...]}``
    snapshot; both pass the reduced-key whitelist before write (M-28). Missing
    inputs are skipped, so a run without a screenshot still records the log.
    """
    ids = {"project_id": project_id, "run_id": run_id, "case_id": case_id}
    recorded: list[str] = []

    log_lines = [
        f"run_id={run.run_id}",
        f"timed_out={run.timed_out}",
        f"exit_code={run.exit_code}",
        f"passed={run.passed}",
        f"failed={run.failed}",
        f"duration_ms={run.duration_ms}",
        f"evidence_dir={run.evidence_dir}",
        "--- stdout_tail ---",
        run.stdout_tail,
        "--- stderr_tail ---",
        run.stderr_tail,
    ]
    record = store.record_text(
        kind=_LOG_KIND, filename="runner_log.txt", text=mask("\n".join(log_lines)), **ids
    )
    recorded.append(record.relative_path)

    if a11y_raw is not None:
        tree = reduced_a11y_tree(a11y_raw, max_nodes=max_nodes)
        record = store.record_text(
            kind="a11y_snapshot",
            filename="a11y_snapshot.json",
            text=json.dumps(tree, ensure_ascii=False, indent=2),
            **ids,
        )
        recorded.append(record.relative_path)

    if screenshot is not None:
        data = screenshot.read_bytes() if isinstance(screenshot, Path) else bytes(screenshot)
        record = store.record(kind="screenshot", filename="screenshot.png", data=data, **ids)
        recorded.append(record.relative_path)

    if patch_diff:
        record = store.record_text(kind="patch", filename="patch.diff", text=patch_diff, **ids)
        recorded.append(record.relative_path)

    return recorded


def _as_int(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return None