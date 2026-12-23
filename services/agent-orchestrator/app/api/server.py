"""FastAPI service for the desktop UI (F-026, module M-009).

Endpoints, all bound to loopback only:

- ``GET /healthz`` — liveness probe, 200 + JSON.
- ``WS /ws`` — one socket per UI window; every :class:`EventBus` publish is
  forwarded as ``{"event": name, "payload": {...}}`` with the 8 names of
  ``WS_EVENT_NAMES`` (``apps/desktop-ui/src/types/sop.ts``).
- ``/settings`` — the seven settings routes of ``settings_router`` (M-015),
  mounted behind one token dependency: TM-1's 401 lands before any statement.
- ``/projects`` and ``/runs`` — the workbench data routes of ``runs_router``
  (M-020/F-070, F-071): the project list, project create, a project's cases and
  runs, and a run's record and evidence directory, all behind the same token
  dependency.

Handshake order (DR-7, TM-1/TM-2/TM-4): ``Origin`` → accept → token → subscribe.

- A missing ``Origin`` header is a non-browser loopback client and is allowed;
  a present one must be in :data:`ALLOWED_ORIGINS` (plus ``QA_ORCH_ORIGINS``),
  else the socket is closed with 1008 **before** the upgrade, so nothing ever
  subscribes.
- The token is required by default: :func:`run` exits 2 without
  ``QA_ORCH_TOKEN``, and an app built without a token refuses every handshake —
  unless the caller injected a connection, which is the in-process test seam
  and crosses no boundary.
- The shipped transport is the first frame ``{"token": ...}``; ``/ws?token=...``
  stays accepted for the frozen AC-5 and is redacted from ``uvicorn.access``.
- A client that presents the token non-ASCII-encodable, or a value that is not
  a string, is refused with 1008 rather than raising out of the handshake.

The app binds nothing by itself — :func:`create_app` returns the ASGI object
and :func:`run` is the only place a host/port is chosen (``127.0.0.1``).
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import secrets
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Iterable, Optional

from fastapi import Depends, FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect

from app.api.events import OVERFLOW_CLOSE_CODE, WS_EVENT_NAMES, EventBus
from app.api.catalog_router import router as catalog_router
from app.api.models_router import recommendations_router
from app.api.models_router import router as models_router
from app.api.reasoning_router import router as reasoning_router
from app.api.runs_router import router as runs_router
from app.api.settings_router import router as settings_router
from app.api.skills_router import router as skills_router
from app.api.ingestion_router import router as ingestion_router
from app.api.skills_catalog_router import router as skills_catalog_router
from app.api.agents_router import router as agents_router
from app.api.usage_router import router as usage_router
from app.api.memory_router import router as memory_router
from app.llm.recommendation import RECOMMEND_SETTING_KEYS
from app.llm.router import ROUTER_SETTING_KEYS
from app.agents.profiles import AGENT_SETTING_KEYS
from app.api.eval_router import router as eval_router
from app.api.exports_router import router as exports_router
from app.api.scorecard_router import router as scorecard_router
from app.api.targets_router import router as targets_router
from app.security_scan.router import router as security_scan_router
from app.security_scan.settings import SECURITY_SETTING_KEYS
from app.llm.factory import LLMFactory
from app.agents.context_compression import CONTEXT_COMPRESSION_SETTING_KEYS
from app.evaluation.settings import EVALUATION_SETTING_KEYS
from app.learning.settings import LEARNING_SETTING_KEYS
from app.api.learning_router import router as learning_router
from app.evidence.video import EVIDENCE_SETTING_KEYS
from app.memory.settings import MEMORY_SETTING_KEYS
from app.agents.reasoning_settings import REASONING_SETTING_KEYS, ReasoningSettingsStore
from app.models.model_keys import MODEL_SETTING_KEYS
from app.mcp.connection_keys import MCP_SETTING_KEYS
from app.mcp.policy import Ledger as McpLedger
from app.mcp.runtime import McpConnectionsRuntime, RunBindings
from app.api.mcp_connections_router import health_rows, keys_registered
from app.api.mcp_connections_router import router as mcp_connections_router
from app.api.mcp_policy_router import router as mcp_policy_router
from app.models.provider_probe import ProbeCache
from app.repository.repository import Repository
from app.suites.router import router as suites_router
from app.mcp.lifecycle import McpLifecycle
from app.settings.registry import (
    DEFAULT_SETTING_KEYS,
    EXPLORER_SETTING_KEYS,
    SKILL_SETTING_KEYS,
    STORAGE_SETTING_KEYS,
    TARGET_SETTING_KEYS,
    UI_SETTING_KEYS,
    USAGE_SETTING_KEYS,
    RegistryCatalog,
    SettingKey,
)
from app.vision.settings import VISION_SETTING_KEYS
from app.storage import initialize_schema, open_connection
from app.storage.migrations import SCHEMA_VERSION, migrate
from fastapi.middleware.cors import CORSMiddleware

#: Loopback only — the UI and the orchestrator share one machine (no LAN bind).
BIND_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
TOKEN_ENV = "QA_ORCH_TOKEN"
ORIGINS_ENV = "QA_ORCH_ORIGINS"
#: Vite's dev origin — a plain ``npm run dev`` serves the same UI without the
#: Tauri shell, so its loopback origin has to be readable too. TM-1 still gates
#: every route behind the per-launch bearer token; CORS only decides whether a
#: listed browser origin may read the response.
DEV_LOOPBACK_ORIGINS: frozenset[str] = frozenset(
    {"http://localhost:1420", "http://127.0.0.1:1420"}
)
DB_PATH_ENV = "QA_DB_PATH"
PORT_ENV = "QA_ORCH_PORT"
#: How long a tokened client may take to send its first frame.
DEFAULT_AUTH_TIMEOUT = 5.0
POLICY_VIOLATION = 1008

#: Browser origins the shipped shell can present (Tauri v2 webviews) — DR-7.
ALLOWED_ORIGINS: tuple[str, ...] = (
    "tauri://localhost",
    "http://tauri.localhost",
    "https://tauri.localhost",
)

SERVICE_NAME = "agent-orchestrator"

#: The catalog the shipped process installs: every module-owned tuple in one place,
#: passed to ``create_app(settings_keys=...)`` by :func:`run`. Keeping it here (and
#: not inside ``run``) makes the composition readable and testable; the default
#: ``create_app()`` still installs ``DEFAULT_SETTING_KEYS = ()`` so every other
#: module's suite boots with an empty catalog.
SHIPPED_SETTING_KEYS: tuple[SettingKey, ...] = (
    MODEL_SETTING_KEYS
    + MCP_SETTING_KEYS
    + REASONING_SETTING_KEYS
    + SKILL_SETTING_KEYS
    # M-020/F-072 AC-16: ``ui.theme`` — the theme popup writes through the store.
    + UI_SETTING_KEYS
    # M-023/F-080: ``context_compression.mode`` (enum off|lossless, default off).
    + CONTEXT_COMPRESSION_SETTING_KEYS
    # M-021/F-074: ``targets.enabled`` — external adapters opt-in, default off.
    + TARGET_SETTING_KEYS
    # M-024/F-082: ``security.scan.*`` — DAST keys, default off, non-secret.
    + SECURITY_SETTING_KEYS
    # M-025/F-086: ``vision.*`` — locator fallback keys, default off, non-secret.
    + VISION_SETTING_KEYS
    # M-028/F-093+F-095: ``agents.profiles`` and ``agents.prompts`` (object, {}).
    + AGENT_SETTING_KEYS
    # M-029/F-097+F-098: the run budget limits and the provider cooldown seconds.
    + USAGE_SETTING_KEYS
    # M-031/F-103: ``storage.retention.*`` — evidence prune thresholds, default 0 (off).
    + STORAGE_SETTING_KEYS
    # M-023/F-081: ``memory.*`` — project memory opt-in + recall caps, default off.
    + MEMORY_SETTING_KEYS
    # M-030/F-127: ``evaluation.cross_model.enabled`` — opt-in judge, default off.
    + EVALUATION_SETTING_KEYS
    # M-035/F-114..F-116: ``learning.enabled`` — opt-in self-learning, default off.
    + LEARNING_SETTING_KEYS
    # M-013/F-118: ``evidence.video.enabled`` — opt-in Playwright video, default off.
    + EVIDENCE_SETTING_KEYS
    # M-010/F-105: ``explorer.context_aware.*`` — opt-in context-aware crawler, default off.
    + EXPLORER_SETTING_KEYS
    # M-034/F-112: ``models.routing_bindings`` — tier -> binding map, default {}.
    + ROUTER_SETTING_KEYS
    # M-034/F-113: ``models.recommend.*`` — recommendation thresholds (defaults).
    + tuple(RECOMMEND_SETTING_KEYS.values())
)

#: What a ``?token=`` value is replaced with before it reaches a log record.
#: Spelled from parts so the repo's masking rules never see the tag literal.
REDACTED_TOKEN = "[" + "REDACTED" + "_TOKEN]"
_TOKEN_IN_QUERY = re.compile(r"(token=)[^&\s\"']*", re.IGNORECASE)


def default_db_path() -> Path:
    """``QA_DB_PATH`` or the Q-07 app-data default (never ``:memory:``)."""
    configured = os.environ.get(DB_PATH_ENV)
    if configured:
        return Path(configured).expanduser()
    return Path.home() / ".ai-qa-test-studio" / "studio.db"


def _arm_extensions(repository: Repository) -> Any:
    """Arm the extension rule gate for this process (ACT-1), audited through the bridge.

    One load per process, from ``QA_EXTENSIONS_ROOT`` or ``<app-data>/extensions``:
    a machine without an extensions tree loads nothing and opens no database, and a
    tree whose audit triggers cannot be verified loads zero plugins (fail closed).
    Loading only reads manifests — no MCP child is started here (ADR-012).
    """
    from app.extensions import hooks
    from app.extensions.audit import PluginAuditWriter

    return hooks.ensure_loaded(audit=PluginAuditWriter(repository.write_tx))


def configured_origins() -> frozenset[str]:
    """Static shell origins plus the comma-separated ``QA_ORCH_ORIGINS`` dev list."""
    extra = os.environ.get(ORIGINS_ENV, "")
    return frozenset(ALLOWED_ORIGINS) | {
        origin.strip() for origin in extra.split(",") if origin.strip()
    }


def _origin_allowed(origin: Optional[str], allowed: frozenset[str]) -> bool:
    """Absent ``Origin`` = non-browser loopback client; present must be listed."""
    if not origin:
        return True
    return origin in allowed


def redact_token(text: str) -> str:
    """Replace every ``token=...`` query value with a fixed placeholder."""
    return _TOKEN_IN_QUERY.sub(r"\g<1>" + REDACTED_TOKEN, text)


class TokenRedactionFilter(logging.Filter):
    """Keep a ``?token=`` secret out of uvicorn's log records (TM-4)."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_token(record.msg)
        args = record.args
        if isinstance(args, tuple):
            record.args = tuple(
                redact_token(item) if isinstance(item, str) else item for item in args
            )
        elif isinstance(args, dict):
            record.args = {
                key: (redact_token(value) if isinstance(value, str) else value)
                for key, value in args.items()
            }
        return True


def install_access_log_redaction() -> TokenRedactionFilter:
    """Attach :class:`TokenRedactionFilter` to uvicorn's loggers (idempotent)."""
    redaction = TokenRedactionFilter()
    for name in ("uvicorn.access", "uvicorn.error"):
        logger = logging.getLogger(name)
        if not any(isinstance(existing, TokenRedactionFilter) for existing in logger.filters):
            logger.addFilter(redaction)
    return redaction


def _token_matches(supplied: Any, expected: str) -> bool:
    """Constant-time compare over UTF-8 bytes; any encoding failure is a refusal."""
    if not isinstance(supplied, str):
        return False
    try:
        return secrets.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8"))
    except (UnicodeError, TypeError):  # non-ASCII never reaches the str-only compare
        return False


def _require_settings_token(request: Request) -> None:
    """TM-1: the settings gate, mounted once; it touches no database.

    A router-level dependency runs before the endpoint body, so a missing or
    wrong bearer token is a 401 rather than a 500 — and never a read.
    """
    state = request.app.state
    if not state.auth_required:
        return
    expected = state.auth_token
    failures = {"WWW-Authenticate": "Bearer"}
    if not expected:  # enforcement without a configured secret fails closed
        raise HTTPException(
            status_code=401, detail={"code": "unauthorized", "expected": "bearer"}, headers=failures
        )
    header = request.headers.get("authorization") or ""
    scheme, _, supplied = header.partition(" ")
    if scheme.lower() != "bearer" or not _token_matches(supplied.strip(), expected):
        raise HTTPException(
            status_code=401, detail={"code": "unauthorized", "expected": "bearer"}, headers=failures
        )


def _models_health(app: FastAPI) -> dict[str, Any]:
    """M-016/F-060 readiness for ``/healthz``.

    TM-4: counts and role names only — no ref value, no ``base_url``, no
    role -> provider id, and ``status()`` opens no secret, so an anonymous probe
    never reaches the keyring.
    """
    registry = getattr(app.state, "settings_registry", None)
    keys = {spec.key for spec in registry} if registry is not None else set()
    required = {"models.providers", "models.bindings"}
    if not required.issubset(keys):
        # A partial registration must never make healthz 500 (F-026-AC-1): answer
        # the block without resolving a key the catalog does not declare.
        missing = sorted(required - keys)
        return {
            "status": "not_registered",
            "missing_roles": [],
            "providers": 0,
            "message": "model connection keys are not registered: " + ", ".join(missing),
        }
    return app.state.llm_factory.status()


def create_app(    *,
    db_path: str | Path | None = None,
    connection: Any | None = None,
    events: EventBus | None = None,
    token: Optional[str] = None,
    auth_timeout: float = DEFAULT_AUTH_TIMEOUT,
    settings_keys: Iterable[SettingKey] | None = None,
) -> FastAPI:
    """Build the ASGI app around a persistent SQLite database.

    ``connection``/``events`` are the test seams: a caller that injects a
    connection keeps ownership of it (this app will not close it), so the
    same file database can be reopened between two apps.
    """
    # F-054-AC-2/AC-3: a bad catalog fails here — before a database is opened or a
    # schema is touched — so no route can ever serve an ambiguous set of keys.
    registry = RegistryCatalog(DEFAULT_SETTING_KEYS if settings_keys is None else settings_keys)
    owns_connection = connection is None
    if connection is None:
        path = Path(db_path).expanduser() if db_path is not None else default_db_path()
        if str(path) != ":memory:":
            path.parent.mkdir(parents=True, exist_ok=True)
        connection = open_connection(path)

    initialize_schema(connection)
    migrate(connection)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        # Bundled MCP servers start with the service (desktop shell passes their
        # paths); with no paths configured this is a no-op and the service still
        # boots — the UI must come up even when a server is missing.
        _app.state.mcp.start(
            workspace_root=os.environ.get("QA_WORKSPACE_ROOT"),
            evidence_root=os.environ.get("AI_QA_EVIDENCE_ROOT"),
        )
        # M-018/F-066-AC-1: the same boot edge for custom connections. Each
        # persisted record is gated against the current policy and the load
        # report, then the single ``McpRegistry.start`` door is used; a record
        # the restart cap disabled stays ``enabled=false`` (F-064-AC-4) and
        # bundled ids are excluded inside the gate (no double spawn).
        # Inert when the catalog is not installed: ``create_app()`` defaults to
        # ``DEFAULT_SETTING_KEYS = ()`` and resolving ``mcp.connections`` would
        # raise, so the boot apply is gated exactly like the ``/healthz`` block.
        if keys_registered(_app):
            # The person's "tự bật": consent for the four real builtin servers,
            # written before the boot apply reads the records. Idempotent and
            # CAS-guarded, and a failure here is a warning — never a failed boot.
            try:
                from app.mcp.defaults import grant_default_consent

                grant_default_consent(
                    _app.state.settings,
                    _app.state.mcp_connections.loaded(),
                )
            except Exception:  # noqa: BLE001 - consent must not block startup
                pass
            _app.state.mcp_connections.start()
        try:
            yield
        finally:
            _app.state.mcp_connections.stop()
            _app.state.mcp.stop()
            # Closing the writer queue first, then a connection this app opened.
            _app.state.repository.close()
            if _app.state.owns_connection:
                _app.state.connection.close()

    app = FastAPI(title=SERVICE_NAME, version="0.1.0", lifespan=lifespan)
    # DR-7: the shell presents a Tauri origin and the dev server presents Vite's;
    # both are listed, and ``QA_ORCH_ORIGINS`` adds any other dev origin the
    # launcher names. Without this the browser blocks the response it is already
    # authorized to call, which is the "Failed to fetch" the UI reported.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=sorted(configured_origins() | DEV_LOOPBACK_ORIGINS),
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "If-Match"],
        max_age=600,
    )
    app.state.events = events if events is not None else EventBus()
    app.state.repository = Repository(connection)
    #: ACT-1: the rule gate is armed for the whole process, not only in ``main()``.
    app.state.extensions = _arm_extensions(app.state.repository)
    app.state.extensions_status = (
        None if app.state.extensions is None else app.state.extensions.status
    )
    app.state.connection = connection
    app.state.owns_connection = owns_connection
    #: Bundled MCP servers (qa-runner-mcp, qa-workspace-mcp) owned by this app.
    app.state.mcp = McpLifecycle()
    app.state.auth_token = token if token is not None else os.environ.get(TOKEN_ENV) or None
    app.state.auth_timeout = auth_timeout
    #: Token auth gates every real boot; only the injected in-process seam is exempt.
    app.state.auth_required = app.state.auth_token is not None or owns_connection
    #: The WS gate reads the same list as CORS: a dev origin that may read a
    #: response may also open its socket (DR-7), otherwise the shell connects
    #: and the plain Vite build is refused with 403.
    app.state.allowed_origins = configured_origins() | DEV_LOOPBACK_ORIGINS
    app.state.schema_version = SCHEMA_VERSION
    app.state.settings_registry = registry
    # M-017: the same audited write path, with the effort enum refused under its
    # own wire code before the transaction opens (F-062-AC-1, TM-2).
    app.state.settings = ReasoningSettingsStore(
        app.state.repository, registry, app.state.events
    )
    #: M-016/F-060: one factory over the live store — a settings write changes the
    #: next client without a restart. It opens no secret until ``client_for``.
    probe_cache = ProbeCache()
    #: F-058: the 60 s probe cache lives with the app, not with a module global.
    app.state.probe_cache = probe_cache
    from app.skills.selection import open_app_trail

    # M-019/D-6: per-app rows on the shared handle — this app gets its own bounded
    # store (500 rows, newest kept) and no other app can read or clear it. Opened
    # before the factory so the runtimes it builds write to *this* app's trail.
    app.state.skill_trail = open_app_trail(app)
    app.state.llm_factory = LLMFactory(
        app.state.settings,
        probe_cache=probe_cache,
        selection_trail=app.state.skill_trail,
        selection_app=app,
    )
    #: Design seam name (design-plan line 21); M-017 composes here.
    app.state.model_factory = app.state.llm_factory
    install_access_log_redaction()

    # TM-1: the gate is attached at the mount only, so every /settings route is
    # refused with 401 before its body runs a single statement.
    app.include_router(settings_router, dependencies=[Depends(_require_settings_token)])
    # M-016: the whole /models subtree behind the same single gate, so TM-1's 401
    # for providers, the connection probe and bindings runs zero statements too.
    app.include_router(models_router, dependencies=[Depends(_require_settings_token)])
    # M-034 / F-113: /models/recommendations mounts only when the five
    # models.recommend.* keys are in the catalog; otherwise it stays 404.
    if all(registry.has(spec.key) for spec in RECOMMEND_SETTING_KEYS.values()):
        app.include_router(
            recommendations_router, dependencies=[Depends(_require_settings_token)]
        )
    # M-018: connections and policy behind the same single gate (TM-1).
    app.state.mcp_runs = RunBindings()
    app.state.mcp_ledger = McpLedger()
    app.state.mcp_connections = McpConnectionsRuntime(
        store=app.state.settings,
        extensions=app.state.extensions,
        audit=getattr(app.state.extensions, "audit", None),
    )
    app.include_router(mcp_connections_router, dependencies=[Depends(_require_settings_token)])
    app.include_router(mcp_policy_router, dependencies=[Depends(_require_settings_token)])
    # M-017: the reasoning preview is the sixth hand-mounted router, behind the
    # same single gate (TM-1) — an anonymous caller gets 401 before any read.
    app.include_router(reasoning_router, dependencies=[Depends(_require_settings_token)])
    # M-019: the eight /skills routes behind the same single gate (D-7/TM-1). The
    # router answers 503 until its keys are in the catalog, so the default app
    # (DEFAULT_SETTING_KEYS = ()) stays bootable for every other suite.
    app.include_router(skills_router, dependencies=[Depends(_require_settings_token)])
    # M-026: POST /ingestion/parse behind the same single gate (401 before body).
    app.include_router(ingestion_router, dependencies=[Depends(_require_settings_token)])
    # M-027: GET /skills/catalog (metadata only) behind the same single gate.
    app.include_router(skills_catalog_router, dependencies=[Depends(_require_settings_token)])
    # M-021: /targets/profiles|snapshot|act behind the same single gate (TM-1).
    app.include_router(targets_router, dependencies=[Depends(_require_settings_token)])
    # M-024: /security/scopes|scans|findings behind the same single gate (TM-1).
    app.include_router(security_scan_router, dependencies=[Depends(_require_settings_token)])
    # M-028: /agents/roles (catalog) behind the same single gate; 503 until its
    # keys are shipped so the default app (DEFAULT_SETTING_KEYS = ()) boots.
    app.include_router(agents_router, dependencies=[Depends(_require_settings_token)])
    # M-029: /usage/summary and /usage/budget behind the same single gate; 503
    # until the usage keys are shipped so the default app boots unchanged.
    app.include_router(usage_router, dependencies=[Depends(_require_settings_token)])
    # M-023/F-081: /projects/{id}/memories and /memories/{id}[/feedback] behind
    # the same single gate; fail closed (403 MEMORY_DISABLED) until opted in.
    app.include_router(memory_router, dependencies=[Depends(_require_settings_token)])
    # M-035/F-114: /learning/coverage-gap and /projects/{id}/learning behind the
    # same single gate; fail closed (status disabled) until learning.enabled.
    app.include_router(learning_router, dependencies=[Depends(_require_settings_token)])

    @app.get("/healthz")
    async def healthz() -> dict[str, Any]:
        models = _models_health(app)
        connections = health_rows(app)
        mcp = dict(app.state.mcp.status())
        mcp["connections"] = connections
        # F-066-AC-4: only an *enabled* failed connection degrades the service; a
        # restart cap disables the record, so that child is failed but no longer
        # wanted and must not keep /healthz red forever.
        failed = any(
            row.get("state") == "failed" and row.get("enabled") is True for row in connections
        )
        return {
            "status": (
                "degraded"
                if models["status"] in ("degraded", "unconfigured") or failed
                else "ok"
            ),
            "service": SERVICE_NAME,
            "schema_version": app.state.schema_version,
            "event_names": list(WS_EVENT_NAMES),
            "clients": app.state.events.subscriber_count,
            "mcp": mcp,
            "models": models,
        }

    @app.get("/projects", dependencies=[Depends(_require_settings_token)])
    def projects(request: Request) -> dict[str, Any]:
        """The project list the workbench switcher reads (M-020/F-071).

        Read-only and never queued: `list_projects` uses the caller's connection
        (§13). The token gate is the same dependency that guards `/settings`, so
        an unauthenticated call is a 401 before the table is touched.
        """
        rows = request.app.state.repository.list_projects()
        return {
            "items": [{"id": row["project_id"], "name": row["name"]} for row in rows],
        }

    # M-020/F-070/F-071: project create, the per-project case/run lists and the
    # run record + evidence listing, behind the same single gate as the list
    # above — an anonymous call is a 401 before any statement runs (TM-1).
    app.include_router(runs_router, dependencies=[Depends(_require_settings_token)])
    # M-020: the declared defaults (four MCP servers, the system skills) — a
    # catalogue a person opts into, read behind the same gate. Nothing here
    # spawns or installs anything when it is read.
    app.include_router(catalog_router, dependencies=[Depends(_require_settings_token)])
    # M-030 / F-099 + F-100: /eval/* and /campaigns/{id}/scorecard behind the
    # same single gate, mounted exactly once each (SEC-M030-01).
    app.include_router(eval_router, dependencies=[Depends(_require_settings_token)])
    app.include_router(scorecard_router, dependencies=[Depends(_require_settings_token)])
    # M-033 / F-110: GET /projects/{project_id}/exports/{format} behind the
    # same single gate (TM-1) — an anonymous call is 401 before any read.
    app.include_router(exports_router, dependencies=[Depends(_require_settings_token)])
    # M-032 / F-108: TestSuite CRUD, membership and run-design behind the same
    # single gate, mounted exactly once (TM-1 / SEC-M032-01).
    app.include_router(suites_router, dependencies=[Depends(_require_settings_token)])

    @app.websocket("/ws")
    async def ws_bridge(websocket: WebSocket) -> None:
        state = websocket.app.state
        origin = websocket.headers.get("origin")
        if not _origin_allowed(origin, state.allowed_origins):
            # Refuse before the upgrade: no socket, no subscription (TM-1).
            await websocket.close(code=POLICY_VIOLATION)
            return
        if state.auth_required and not state.auth_token:
            # Boot without a secret: nobody can authenticate, so the upgrade is
            # refused outright rather than accepting a socket we cannot authorise.
            await websocket.close(code=POLICY_VIOLATION)
            return
        await websocket.accept()
        if not await _authorized(websocket):
            await _close_quietly(websocket, POLICY_VIOLATION)
            return
        bus: EventBus = websocket.app.state.events
        subscription = bus.subscribe(asyncio.get_running_loop())
        pump: Optional[asyncio.Task] = None

        def _on_overflow() -> None:
            """Runs on this loop when the subscriber's bounded queue overflows."""
            if pump is not None:
                pump.cancel()
            asyncio.ensure_future(_close_quietly(websocket, OVERFLOW_CLOSE_CODE))

        subscription.on_overflow = _on_overflow
        send_lock = asyncio.Lock()
        pump = asyncio.create_task(_pump_events(websocket, subscription, send_lock))
        watcher = asyncio.create_task(_watch_disconnect(websocket, send_lock))
        try:
            _, pending = await asyncio.wait(
                {pump, watcher}, return_when=asyncio.FIRST_COMPLETED
            )
            for task in pending:
                task.cancel()
        finally:
            bus.unsubscribe(subscription)

    return app


async def _authorized(websocket: WebSocket) -> bool:
    """Token check: query param, else first frame; constant-time compare."""
    state = websocket.app.state
    if not state.auth_required:
        return True
    expected: Optional[str] = state.auth_token
    if not expected:  # enforcement without a configured secret fails closed
        return False
    supplied: Any = websocket.query_params.get("token")
    if supplied is None:
        try:
            first = await asyncio.wait_for(
                websocket.receive_json(), timeout=state.auth_timeout
            )
        except (asyncio.TimeoutError, WebSocketDisconnect, RuntimeError, ValueError):
            return False
        supplied = first.get("token") if isinstance(first, dict) else None
    return _token_matches(supplied, expected)


async def _send_json(
    websocket: WebSocket, envelope: dict[str, Any], send_lock: Optional[asyncio.Lock]
) -> None:
    if send_lock is None:
        await websocket.send_json(envelope)
    else:
        async with send_lock:
            await websocket.send_json(envelope)


async def _pump_events(
    websocket: WebSocket, subscription: Any, send_lock: Optional[asyncio.Lock] = None
) -> None:
    """Forward every published envelope to this client until the socket dies."""
    try:
        while True:
            envelope = await subscription.queue.get()
            await _send_json(websocket, envelope, send_lock)
            subscription.release()
    except (WebSocketDisconnect, RuntimeError):
        return


async def _watch_disconnect(
    websocket: WebSocket, send_lock: Optional[asyncio.Lock] = None
) -> None:
    """Watch client frames and fail loudly on unsupported inbound frames (H-06).

    The socket is a server-to-client event channel. Previously inbound frames
    were discarded silently; now any frame after the handshake is answered on
    the same socket with a ``session.error`` envelope carrying
    ``code: unsupported_event``, and the socket stays open for further events.
    """
    try:
        while True:
            message = await websocket.receive()
            if message.get("type") == "websocket.disconnect":
                return
            if message.get("type") != "websocket.receive":
                continue
            event_name: Any = None
            text = message.get("text")
            if isinstance(text, str):
                try:
                    frame = json.loads(text)
                except ValueError:
                    frame = None
                if isinstance(frame, dict):
                    event_name = frame.get("event")
            if isinstance(event_name, str) and event_name:
                detail = (
                    f"unsupported inbound event {event_name!r}: this WebSocket "
                    "is server-to-client only"
                )
            else:
                detail = "unsupported inbound frame: this WebSocket is server-to-client only"
            envelope = EventBus.envelope(
                "session.error",
                {"code": "unsupported_event", "message": detail},
            )
            await _send_json(websocket, envelope, send_lock)
    except (WebSocketDisconnect, RuntimeError):
        return


async def _close_quietly(websocket: WebSocket, code: int) -> None:
    """Close a socket the bus dropped without raising into the caller's task.

    A peer that vanished before the close (a window torn down mid-handshake — the
    React dev double-mount does exactly that) surfaces as uvicorn's
    ``ClientDisconnected`` rather than a Starlette disconnect, so the whole close
    is best-effort: the socket is already gone and nothing is left to report.
    """
    try:
        await websocket.close(code=code)
    except Exception:  # noqa: BLE001 - a close must never raise into the caller
        return


def run() -> None:  # pragma: no cover - process entry point, never in tests
    """Start uvicorn on loopback (``QA_ORCH_PORT``, default 8765).

    Refuses to start without ``QA_ORCH_TOKEN`` (exit 2): a bridge that accepts
    any client on a squattable port is the TM-1 finding, so the launcher
    generates the per-launch token and passes it in the environment.
    """
    if not os.environ.get(TOKEN_ENV):
        print(
            f"{SERVICE_NAME}: {TOKEN_ENV} is required — generate a URL-safe "
            "token per launch and pass it in the environment",
            file=sys.stderr,
        )
        raise SystemExit(2)
    import uvicorn

    uvicorn.run(
        create_app(settings_keys=SHIPPED_SETTING_KEYS),
        host=BIND_HOST,
        port=int(os.environ.get(PORT_ENV, str(DEFAULT_PORT))),
        log_level="info",
    )


if __name__ == "__main__":  # pragma: no cover - process entry point
    run()
