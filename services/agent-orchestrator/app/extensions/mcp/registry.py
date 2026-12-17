"""MCP server lifecycle registry (C8/D6, ADR-012).

``McpRegistry.start(specs, *, enabled)`` is the **only** spawn path in the
product. Nothing here reads ``.qa/extensions/enabled-mcp.json``: ``enabled`` is
the operator's own decision, resolved by the caller from a location that is not
version-controlled with the plugin manifests (T-05/T-06/T-14). A repo that ships
an enable file therefore still spawns nothing on a clean clone.
"""
from __future__ import annotations

import atexit
import os
import shutil
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional, Sequence

from .client import McpClientError, McpRpcError, StdioClient
from .process import child_env, clamp_backoff, clamp_restarts, kill_tree, spawn

STARTING = "starting"
HEALTHY = "healthy"
UNHEALTHY = "unhealthy"
RESTARTING = "restarting"
FAILED = "failed"
STOPPED = "stopped"
DECLARED = "declared"

#: ADR-012 §Decision amended 2026-12-14: the two-server bound is gone. Every
#: opted-in server is spawned, so a declared default is never unreachable; the
#: product handles load by starting them all and probing each on its own thread
#: instead of refusing the third one. The restart cap below still bounds a crash
#: loop, and an unaudited start still stops the whole set.
#: Two consecutive misses are "unhealthy" (NFR-2: detected inside 2 cycles).
MISS_LIMIT = 2

#: One install hint per launcher the builtin manifests use. A command that is not
#: on PATH is reported with the hint, never silently replaced by another binary.
INSTALL_HINTS: dict[str, str] = {
    "uvx": "cài uv (pip install uv) rồi bật lại",
    "npx": "cài Node.js (kèm npx) rồi bật lại",
    "python": "cài Python 3.12 và thêm vào PATH",
}

#: The MCP initialize handshake. A spec-compliant server answers this and stays
#: silent for anything sent before it, so the params are not optional.
INITIALIZE_PARAMS: dict[str, Any] = {
    "protocolVersion": "2024-11-05",
    "capabilities": {},
    "clientInfo": {"name": "ai-qa-test-studio", "version": "1.0.0"},
}

#: The actionable sentence for a spawn that was refused after the command
#: resolved. The exception's text never travels: only a fixed sentence per class.
SPAWN_HINTS: dict[str, str] = {
    "UnresolvableSecretRefError": (
        "không đọc được giá trị tham chiếu khóa của server này — "
        "kiểm tra biến môi trường hoặc kho credential"
    ),
    "FileNotFoundError": "không tìm thấy lệnh khởi động",
    "PermissionError": "không có quyền chạy lệnh khởi động",
}


def _missing_command(argv: Sequence[str]) -> Optional[str]:
    """The first token that does not resolve on PATH, or ``None`` when it does.

    A manifest that wraps a shell (`cmd /c npx …`) is left alone: the shell is
    what resolves the rest, and the manifests name it deliberately.
    """
    if not argv:
        return None
    first = str(argv[0])
    if first.lower() in {"cmd", "cmd.exe", "sh", "sh.exe", "/bin/sh"}:
        return None
    return None if shutil.which(first) is not None else first


def _bundled_binaries_dir() -> str:
    """Where a packaged build ships the launchers: installer resources, else checkout."""
    if getattr(sys, "frozen", False):
        return str(Path(sys.executable).resolve().parent)
    return str(
        Path(__file__).resolve().parents[5] / "apps/desktop-ui/src-tauri/binaries"
    )


def binaries_dirs() -> tuple[str, ...]:
    """Every root ``@bin/`` may resolve against, most preferred first (F-048).

    ``QA_BINARIES_DIR`` wins outright: it is the operator's answer, and the
    desktop shell passes it when it spawns the service. Otherwise the on-demand
    provisioning root comes first — that is where ``Provisioner`` actually wrote
    uv, Node and the two Python tools — and the bundled directory is the
    fallback for a packaged build or a checkout that ran ``vendor-mcp.mjs``.
    """
    configured = os.environ.get("QA_BINARIES_DIR")
    if configured:
        return (configured,)
    # Imported at call time: app.mcp.provision imports this module as it loads.
    from app.mcp.provision import runtime_root

    return (str(runtime_root()), _bundled_binaries_dir())


def binaries_dir() -> str:
    """The preferred ``@bin/`` root, for a caller that needs a single path."""
    return binaries_dirs()[0]


def _confined_parts(relative: str) -> Optional[tuple[str, ...]]:
    """Normalise a ``@bin/`` suffix to safe relative segments, or refuse it.

    Absolute paths, drive/UNC prefixes and any ``..`` that would escape the
    binaries root are refused (M-20); in-root ``sub/../x`` normalises cleanly.
    """
    if not relative or "\x00" in relative:
        return None
    text = relative.replace("\\", "/")
    if text.startswith("/") or (
        len(text) >= 2 and text[1] == ":" and text[0].isalpha()
    ):
        return None
    parts: list[str] = []
    for part in text.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if not parts:
                return None
            parts.pop()
            continue
        if ":" in part:
            return None
        parts.append(part)
    return tuple(parts) or None


def _inside_root(root: str, candidate: Path) -> bool:
    try:
        root_real = os.path.normcase(os.path.realpath(root))
        candidate_real = os.path.normcase(os.path.realpath(str(candidate)))
        return os.path.commonpath([root_real, candidate_real]) == root_real
    except (OSError, ValueError):
        return False


def _resolve_binaries(value: str) -> str:
    """Expand ``@bin/`` with the first root that really holds the payload.

    Provisioning runs in another process, so the root cannot be decided when
    that job finishes: it is decided here, against the disk, per value. The
    first candidate is used even when nothing exists, so a missing launcher is
    reported as the path the manifest names rather than a stray token. A suffix
    that escapes its binaries root is left unexpanded (M-20).
    """
    text = str(value)
    token = "@bin/"
    if token not in text:
        return text
    roots = binaries_dirs()
    head, _, tail = text.partition(token)
    relative = tail.replace(token, "")
    parts = _confined_parts(relative)
    if parts is None:
        return text
    for root in roots:
        candidate = Path(root).joinpath(*parts)
        if not _inside_root(root, candidate):
            continue
        if candidate.exists():
            return head + str(candidate)
    fallback = Path(roots[0]).joinpath(*parts)
    if not _inside_root(roots[0], fallback):
        return text
    return head + str(fallback)


@dataclass
class ServerSpec:
    """One ``mcp`` manifest, normalised — dict input is what the loader hands over."""

    id: str
    argv: tuple[str, ...]
    env: dict[str, str] = field(default_factory=dict)
    #: The manifest's own level (``builtin``/``workspace``/``project``) when the
    #: caller carried one; ``None`` is the audit writer's neutral value.
    level: Optional[str] = None
    timeout_ms: int = 2000
    interval_ms: int = 5000
    health_tool: str = "initialize"
    max_restarts: int = 0
    backoff_ms: int = 500

    @property
    def timeout_s(self) -> float:
        return max(float(self.timeout_ms), 1.0) / 1000.0

    @property
    def interval_s(self) -> float:
        return max(float(self.interval_ms), 10.0) / 1000.0

    @property
    def restarts(self) -> int:
        return clamp_restarts(self.max_restarts)

    @property
    def backoff(self) -> int:
        return clamp_backoff(self.backoff_ms)


def _get(source: Any, name: str, default: Any = None) -> Any:
    if isinstance(source, Mapping):
        return source.get(name, default)
    return getattr(source, name, default)


def _argv_of(spec: Any) -> tuple[str, ...]:
    argv = _get(spec, "argv")
    if argv:
        return tuple(str(part) for part in argv)
    command = _get(spec, "command")
    args = tuple(str(part) for part in (_get(spec, "args") or ()))
    if isinstance(command, str):
        return (command, *args)
    if command:
        return (*[str(part) for part in command], *args)
    return ()


def to_spec(source: Any) -> ServerSpec:
    """Accept a dict (loader report / hand-built) or an ``McpManifest``."""
    health = _get(source, "health") or {}
    restart = _get(source, "restart") or {}
    level = _get(source, "level")
    return ServerSpec(
        id=str(_get(source, "id")),
        argv=_argv_of(source),
        env=dict(_get(source, "env") or {}),
        level=str(level) if level else None,
        timeout_ms=int(_get(health, "timeout_ms", 2000) or 2000),
        interval_ms=int(_get(health, "interval_ms", 5000) or 5000),
        health_tool=str(_get(health, "tool", "initialize") or "initialize"),
        max_restarts=int(_get(restart, "max_restarts", 0) or 0),
        backoff_ms=int(_get(restart, "backoff_ms", 500) or 500),
    )


@dataclass
class ServerRecord:
    """What ``list_servers()`` exposes; plain fields, no locking needed to read."""

    id: str
    state: str = DECLARED
    pid: Optional[int] = None
    started: bool = False
    restarts: int = 0
    misses: int = 0
    detail: dict[str, Any] = field(default_factory=dict)
    tools: tuple[str, ...] = ()


class McpRegistry:
    """Owns the children of one load: starts opted-in servers, watches, stops."""

    def __init__(self, audit: Any = None, *, on_restart_cap: Any = None) -> None:
        self._audit = audit
        #: F-066-AC-2: called with the id once the restart cap is reached, so the
        #: opt-in can be made durable (``enabled=false``) outside the registry.
        self._on_restart_cap = on_restart_cap
        self.audit_errors: list[str] = []
        self._lock = threading.RLock()
        self._records: dict[str, ServerRecord] = {}
        #: The last sentence a probe produced per server. It survives a restart,
        #: which is what the failing row needs: a respawn used to erase it.
        self._probe_errors: dict[str, str] = {}
        self._clients: dict[str, StdioClient] = {}
        self._threads: dict[str, threading.Thread] = {}
        self._stop = threading.Event()
        self.loaded: dict[str, dict[str, Any]] = {}
        self.rejected: list[dict[str, Any]] = []
        self._atexit_registered = False

    # -- public seam ------------------------------------------------------

    def __enter__(self) -> "McpRegistry":
        return self

    def __exit__(self, *_exc: object) -> None:
        self.stop()

    def start(
        self,
        specs: Iterable[Any] = (),
        *,
        enabled: Iterable[str] = frozenset(),
    ) -> "McpRegistry":
        """Spawn every opted-in server (never the others), then probe each.

        ``enabled`` is operator consent: an id absent from it is recorded with
        ``{"started": false}`` and produces no child process.
        """
        self._stop.clear()
        wanted = {str(item) for item in enabled}
        normalised: list[ServerSpec] = []
        #: Every id this call's ``specs`` declared, accepted or refused. A repeat
        #: is refused (AC-F050-5, F-064-AC-5: refused, never merged) and an id the
        #: caller did hand over is never *also* reported ``unknown_server``.
        declared: set[str] = set()
        with self._lock:
            self.loaded = {}
            self.rejected = []
            for raw in specs:
                spec = to_spec(raw)
                # ``_records`` holds ids of earlier calls only (it is filled after
                # this loop), so a repeat inside this call is caught by ``declared``.
                first_seen = spec.id not in declared
                declared.add(spec.id)
                if spec.id in self._records or not first_seen:
                    self.rejected.append({"id": spec.id, "decision": "duplicate_id"})
                    continue
                normalised.append(spec)

        for ident in sorted(wanted - declared):
            self.rejected.append({"id": ident, "decision": "unknown_server"})

        opted_in = [spec for spec in normalised if spec.id in wanted]

        with self._lock:
            for spec in normalised:
                record = ServerRecord(id=spec.id)
                self._records.setdefault(spec.id, record)
                if spec.id not in wanted:
                    self.loaded[spec.id] = {"started": False, "reason": "opt_in_required"}

        # Spawn every opted-in server first: the lifetimes must overlap (AC-F050-1),
        # and since the bound is gone nothing is queued behind another server.
        for spec in opted_in:
            try:
                self._spawn(spec)
            except Exception:  # an unaudited start is refused, never half-served
                self.stop()
                raise
        for spec in opted_in:
            thread = threading.Thread(
                target=self._monitor, args=(spec,), name=f"mcp-{spec.id}", daemon=True
            )
            self._threads[spec.id] = thread
            thread.start()

        if not self._atexit_registered:
            atexit.register(self.stop)
            self._atexit_registered = True
        try:
            self._audit_row("loaded", None, ", ".join(sorted(self.loaded)), "loaded")
        except Exception:  # no audited load ⇒ no running children (BR-6)
            self.stop()
            raise
        return self

    def stop(self) -> None:
        """Tree-kill every child; idempotent, and the monitor threads never respawn."""
        self._stop.set()
        with self._lock:
            clients = list(self._clients.items())
            threads = list(self._threads.values())
            self._clients.clear()
            self._threads.clear()
        for ident, client in clients:
            kill_tree(client.pid)
            client.close()
            record = self._records.get(ident)
            if record is not None:
                record.state = STOPPED
                record.pid = None
                record.tools = ()
                record.started = False
        for thread in threads:
            if thread.is_alive() and thread is not threading.current_thread():
                thread.join(timeout=2.0)

    def list_servers(self) -> list[ServerRecord]:
        with self._lock:
            return list(self._records.values())

    def live_client(self, ident: str) -> Any:
        """The JSON-RPC client of a running server, or ``None`` (tool calling needs it)."""
        with self._lock:
            return self._clients.get(ident)

    def server(self, ident: str) -> Optional[ServerRecord]:
        with self._lock:
            return self._records.get(ident)

    def list_tools(self) -> list[str]:
        """Namespaced tool names of healthy servers only; a failed server drops its tools."""
        with self._lock:
            names: list[str] = []
            for record in self._records.values():
                if record.state == HEALTHY:
                    names.extend(record.tools)
            return names

    def client(self, ident: str) -> Optional[StdioClient]:
        """The live client of ``ident`` (``None`` when nothing is running for it)."""
        with self._lock:
            return self._clients.get(ident)

    # -- lifecycle --------------------------------------------------------

    def _spawn(self, spec: ServerSpec) -> None:
        record = self._records[spec.id]
        record.state = STARTING
        # A command that is not on PATH is a different failure from a refused
        # spawn, and the person can act on it: name the binary and one hint
        # instead of surfacing the interpreter's FileNotFoundError (the builtin
        # browser-use / markitdown servers run through `uvx`, which a machine
        # without `uv` does not have).
        missing = _missing_command([_resolve_binaries(arg) for arg in spec.argv])
        if missing is not None:
            hint = INSTALL_HINTS.get(missing, f"cài `{missing}` rồi bật lại server")
            record.state = FAILED
            record.detail = {"reason": "command_missing", "error": missing, "hint": hint}
            self.loaded[spec.id] = {
                "started": False,
                "reason": "command_missing",
                "message": f"thiếu lệnh `{missing}` — {hint}",
            }
            try:
                self._audit_row("failed", spec.id, None, "command_missing", spec.level)
            except Exception:  # nothing runs: the refusal is already complete
                pass
            return
        try:
            env = {name: _resolve_binaries(value) for name, value in child_env(spec.env).items()}
            proc = spawn([_resolve_binaries(arg) for arg in spec.argv], env)
        except Exception as exc:  # unresolvable secret, bad argv, spawn refused
            record.state = FAILED
            # The class name alone is not actionable, and the raw exception text is
            # not allowed on the wire: map the known failures to one sentence each.
            record.detail = {
                "reason": "spawn_failed",
                "error": type(exc).__name__,
                "hint": SPAWN_HINTS.get(
                    type(exc).__name__,
                    "không khởi động được tiến trình — xem nhật ký của server",
                ),
            }
            self.loaded[spec.id] = {"started": False, "reason": "spawn_failed"}
            try:
                self._audit_row("failed", spec.id, None, "spawn_failed", spec.level)
            except Exception:  # nothing runs: the refusal is already complete
                pass
            return
        client = StdioClient(proc)
        with self._lock:
            self._clients[spec.id] = client
            record.pid = client.pid
            record.started = True
            record.misses = 0
        self.loaded[spec.id] = {"started": True, "pid": client.pid}
        try:
            # ``loaded`` is the closed-enum event for a successful start; the
            # level is the manifest's own or the writer's neutral ``None``.
            self._audit_row("loaded", spec.id, "spawn", "started", spec.level)
        except Exception:  # an unaudited child is not allowed to keep running
            self._refuse(spec, client, "audit_failed")
            raise

    def _probe(self, spec: ServerSpec, client: StdioClient) -> bool:
        method = spec.health_tool
        # MCP requires the initialize handshake to carry the protocol version and
        # the client identity; an empty ``params`` makes a spec-compliant server
        # wait instead of answering, which is what the packaged servers did.
        params = INITIALIZE_PARAMS if method == "initialize" else {}
        try:
            client.request(method, params, timeout=spec.timeout_s)
        except McpClientError:
            return False
        if method == "initialize":
            try:
                client.notify("notifications/initialized")
            except McpClientError:
                return False
        return True

    def _refresh_tools(self, spec: ServerSpec, client: StdioClient) -> None:
        record = self._records[spec.id]
        try:
            result = client.request("tools/list", {}, timeout=spec.timeout_s)
        except McpRpcError:
            record.tools = ()
            return
        except McpClientError:
            record.tools = ()
            return
        names = []
        for tool in result.get("tools") or ():
            name = _get(tool, "name")
            if name:
                # AC-F050-5: two servers may both expose "ping"; namespace per server.
                names.append(f"{spec.id}:{name}")
        record.tools = tuple(names)

    def _monitor(self, spec: ServerSpec) -> None:
        client = self._clients.get(spec.id)
        if client is None:
            return
        record = self._records[spec.id]
        while not self._stop.is_set():
            if client.alive() and self._probe(spec, client):
                record.misses = 0
                if record.state != HEALTHY:
                    record.state = HEALTHY
                    self._refresh_tools(spec, client)
            else:
                record.misses += 1
                if not record.detail:
                    # The row used to read "unhealthy" with reason, last_error and
                    # message all null: a person could not tell a dead child from a
                    # mute one, and the packaged servers were exactly that. Record
                    # the sentence the panel shows; ``reason`` keeps its closed set.
                    sentence = (
                        "tiến trình con đã thoát"
                        if not client.alive()
                        else f"không trả lời initialize trong {spec.timeout_s:.0f}s"
                    )
                    self._probe_errors[spec.id] = sentence
                    record.detail = {"error": sentence}
                if record.misses == 1:
                    record.state = UNHEALTHY
                if record.misses >= MISS_LIMIT:
                    client = self._restart_or_fail(spec, client)
                    if client is None:
                        return
            if self._stop.wait(spec.interval_s):
                return
        record.state = STOPPED

    def _restart_or_fail(self, spec: ServerSpec, client: StdioClient) -> Optional[StdioClient]:
        record = self._records[spec.id]
        if record.restarts >= spec.restarts:
            # ``_fail`` marks the record failed before it appends, so the state
            # already forbids a respawn; an unwritten ``failed`` row is not
            # swallowed here — it reaches the caller (S-4).
            self._fail(spec, client)
            return None
        record.restarts += 1
        record.state = RESTARTING
        record.tools = ()
        kill_tree(client.pid)
        client.close()
        with self._lock:
            self._clients.pop(spec.id, None)
        try:
            # BR-6 fail-closed: a restart is a per-action fact and always
            # appends (``append``, never ``append_once``); no row ⇒ no restart.
            self._audit_row(
                "restart", spec.id, f"attempt={record.restarts}", "restart", spec.level
            )
        except Exception:  # unwritten restart: refuse it, drop the tools
            self._refuse(spec, client, "audit_failed")
            return None
        if self._stop.wait(spec.backoff / 1000.0):
            return None
        try:
            self._spawn(spec)
        except Exception:  # the respawn was refused closed by ``_spawn``
            return None
        fresh = self._clients.get(spec.id)
        if fresh is None:
            return None
        record.misses = 0
        return fresh

    def _fail(self, spec: ServerSpec, client: StdioClient) -> None:
        """Close the record out in the order the audit trail requires (S-4).

        1. ``FAILED`` + tools dropped, so no caller can use a dying child;
        2. append the ``failed`` row (the refusal must be on disk before the
           child dies, or a crash in between loses it);
        3. kill/close the child and forget the client.

        A row that cannot be written still kills the child (nothing unaudited
        survives) and the error propagates to the caller.
        """
        record = self._records[spec.id]
        record.state = FAILED
        record.tools = ()
        # Keep the sentence the monitor captured (a dead or mute child) and add
        # the closed reason on top: the panel shows ``last_error`` from here, and
        # dropping it left the row with nothing a person could act on.
        record.detail = {"reason": "restart_cap"}
        if self._probe_errors.get(spec.id):
            record.detail["error"] = self._probe_errors[spec.id]
        self.loaded[spec.id] = {"started": False, "reason": "restart_cap"}
        try:
            # ADR-012:26 — dropping the tools is the observable side of fail-closed.
            self._audit_row("failed", spec.id, "restart_cap", "failed", spec.level)
            if self._on_restart_cap is not None:
                try:
                    self._on_restart_cap(spec.id)
                except Exception as exc:  # the durable flag must never mask the cap
                    self.audit_errors.append(f"{type(exc).__name__}: {exc}")
        except BaseException:
            self._stop_child(spec, client)
            raise
        self._stop_child(spec, client)

    def _stop_child(self, spec: ServerSpec, client: StdioClient) -> None:
        """Kill the child, drop its handle and forget the client (idempotent)."""
        try:
            kill_tree(client.pid)
            client.close()
        except Exception:  # the child is already gone; fail closed regardless
            pass
        finally:
            with self._lock:
                self._clients.pop(spec.id, None)
            record = self._records[spec.id]
            record.pid = None
            record.started = False

    def _refuse(self, spec: ServerSpec, client: StdioClient, reason: str) -> None:
        """Fail closed: no unaudited child survives, and its tools are gone."""
        record = self._records[spec.id]
        try:
            kill_tree(client.pid)
            client.close()
        except Exception:  # the child is already gone; fail closed regardless
            pass
        with self._lock:
            self._clients.pop(spec.id, None)
        record.state = FAILED
        record.pid = None
        record.started = False
        record.tools = ()
        self.loaded[spec.id] = {"started": False, "reason": reason}

    def _audit_row(
        self,
        event: str,
        plugin_id: Optional[str],
        target: Optional[str],
        decision: str,
        level: Optional[str] = None,
        *,
        detail: Any = None,
    ) -> None:
        """Append exactly one row; a failure propagates to the caller.

        ``event`` is the closed-enum audit event (``loaded``/``restart``/
        ``failed``) and ``level`` is the manifest's own level or ``None`` — the
        writer's neutral value. A state word in the ``level`` slot is not a
        level (``audit.py`` rejects it outside ``LEVELS``), which is why the
        caller — not this helper — decides what an unwritten row means.
        """
        if self._audit is None:
            return
        try:
            self._audit.append(
                event,
                level,
                "mcp",
                plugin_id,
                target,
                decision,
                detail=detail,
            )
        except Exception as exc:  # recorded for the operator, then refused
            self.audit_errors.append(f"{type(exc).__name__}: {exc}")
            raise


def start_servers(
    specs: Sequence[Any], enabled: Iterable[str], *, audit: Any = None
) -> McpRegistry:
    """Convenience for callers that want the registry started in one expression."""
    registry = McpRegistry(audit=audit)
    return registry.start(specs, enabled=enabled)


def now() -> float:
    return time.monotonic()
