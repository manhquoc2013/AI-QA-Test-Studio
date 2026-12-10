"""Runtime half of M-018: server-bound runs, the spawn gate, the projection.

The gate is exactly ``enabled`` ∧ pinned digest == ``loaded[id].manifest_sha256``
∧ ``connection_condition_met`` (security F-1). A mismatch spawns nothing and is
reported as ``manifest_changed`` — the operator must opt in again.
"""
from __future__ import annotations

import threading
import uuid
from typing import Any, Iterable, Optional

from app.extensions.mcp import McpRegistry
from app.mcp.globs import STAR, split_target
from app.models.bindings import ROLES

REASON_OPT_IN = "opt_in_required"
REASON_MANIFEST_CHANGED = "manifest_changed"
REASON_CONDITION = "condition_unmet"
REASON_RESTART_CAP = "restart_cap"
#: Registry refusals outside the record-reason vocabulary: "met but never started".
NOT_STARTED_DECISIONS = frozenset({"over_capacity", "duplicate_id", "unknown_server"})
#: Bundled servers are owned by ``app.mcp.lifecycle``: never re-spawned here and
#: never counted against the custom cap (F-066-AC-7).
BUNDLED_IDS = frozenset({"qa-runner-mcp", "qa-workspace-mcp"})


class RunBindings:
    """``begin_run(role) -> run_id``: the only way a role enters the gateway.

    In-process only; no HTTP route mints a run, so a wire ``role`` can never
    assert an identity of its own (security F-2).
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._runs: dict[str, str] = {}

    def begin_run(self, role: str) -> str:
        if role not in ROLES:
            raise ValueError(f"unknown role: {role!r}")
        run_id = f"run-{uuid.uuid4().hex}"
        with self._lock:
            self._runs[run_id] = role
        return run_id

    def role_for(self, run_id: Any) -> Optional[str]:
        if not isinstance(run_id, str):
            return None
        with self._lock:
            return self._runs.get(run_id)

    def end_run(self, run_id: str) -> None:
        with self._lock:
            self._runs.pop(run_id, None)

    def clear(self) -> None:
        with self._lock:
            self._runs.clear()


def _covers_connection(rule: dict[str, Any], connection_id: str) -> bool:
    """An ``allow`` rule whose glob names this connection (``*`` or the id)."""
    if rule.get("then") != "allow":
        return False
    for pattern in rule.get("tools") or ():
        split = split_target(pattern)
        if split is not None and split[0] in (STAR, connection_id):
            return True
    return False


def _when_satisfiable(when: Any, connection_id: str) -> bool:
    """``when.role ⊆ ROLES`` and ``when.connection ∪ {*} ∋ id`` (design §gate)."""
    if not isinstance(when, dict):
        return True
    roles = when.get("role")
    if roles is not None and not any(role in ROLES for role in roles if isinstance(role, str)):
        return False
    named = when.get("connection")
    if named is not None and connection_id not in named and STAR not in named:
        return False
    return True


def connection_condition_met(rules: Iterable[dict[str, Any]], connection_id: str) -> bool:
    """F-066-AC-1: is there an ``allow`` rule that can actually authorise this id?

    Met when at least one ``allow`` rule covering the connection has a satisfiable
    ``when``. A policy that names the connection only through an unsatisfiable
    ``when`` (a role no run binds, a foreign connection) can never use it, so no
    child is spawned. A policy with no covering ``allow`` rule at all leaves the
    spawn gate alone: there is no ``when`` to violate, and F-065's default-deny is
    enforced by ``policy.evaluate`` at call time, not by refusing to spawn.
    """
    covering = [rule for rule in rules if _covers_connection(rule, connection_id)]
    if not covering:
        return True
    return any(_when_satisfiable(rule.get("when"), connection_id) for rule in covering)


def manifest_of(loaded: Any) -> Any:
    """The ``McpManifest`` behind a loader entry, or the entry itself."""
    return getattr(loaded, "manifest", loaded)


def spec_of(loaded: Any) -> dict[str, Any]:
    """One loader entry as the dict ``McpRegistry.to_spec`` accepts."""
    manifest = manifest_of(loaded)
    get = manifest.get if isinstance(manifest, dict) else lambda k, d=None: getattr(manifest, k, d)
    return {
        "id": str(getattr(loaded, "id", None) or get("id")),
        "command": get("command"),
        "args": list(get("args") or ()),
        "env": dict(get("env") or {}),
        "health": dict(get("health") or {}),
        "restart": dict(get("restart") or {}),
        "level": getattr(loaded, "level", None),
    }


class McpConnectionsRuntime:
    """Projects records + the load report into one registry, and answers health."""

    def __init__(
        self,
        *,
        store: Any,
        extensions: Any,
        audit: Any = None,
        registry_factory: Any = McpRegistry,
    ) -> None:
        self.store = store
        self.extensions = extensions
        self.audit = audit
        self._factory = registry_factory
        self._lock = threading.Lock()
        self.registry: Optional[McpRegistry] = None
        self.rejected: list[dict[str, Any]] = []
        self.last_error: dict[str, str] = {}
        #: One-write overrides: a validated body manifest is the spec *and* the pin
        #: for this ``apply`` only (the digest is computed here, never accepted).
        self.overrides: dict[str, dict[str, Any]] = {}

    # -- the load report ---------------------------------------------------

    def loaded(self) -> dict[str, Any]:
        report = getattr(self.extensions, "report", None)
        entries = getattr(report, "loaded", ()) or ()
        return {
            str(getattr(entry, "id", "")): entry
            for entry in entries
            if getattr(entry, "kind", "mcp") in (None, "", "mcp")
            and getattr(entry, "id", None)
        }

    def digest_of(self, loaded: Any) -> str:
        digest = getattr(loaded, "manifest_sha256", None)
        if isinstance(digest, str) and digest:
            return digest
        return ""

    def set_override(self, connection_id: str, *, digest: str, spec: dict[str, Any]) -> None:
        self.overrides[connection_id] = {"digest": digest, "spec": spec}

    # -- the gate ----------------------------------------------------------

    def gate(self, records: Iterable[dict[str, Any]], policy_rules: Iterable[dict]) -> tuple[list[str], list[dict]]:
        loaded = self.loaded()
        rules = list(policy_rules)
        spawn: list[str] = []
        rejected: list[dict] = []
        for record in records:
            rid = str(record.get("id"))
            entry = loaded.get(rid)
            override = self.overrides.get(rid)
            if rid in BUNDLED_IDS:
                rejected.append({"id": rid, "decision": "bundled"})
                continue
            if entry is None and override is None:
                rejected.append({"id": rid, "decision": "not_loaded"})
                continue
            if record.get("enabled") is not True:
                rejected.append({"id": rid, "decision": REASON_OPT_IN})
                continue
            current = override["digest"] if override is not None else self.digest_of(entry)
            if not current or current != record.get("manifest_sha256"):
                rejected.append({"id": rid, "decision": REASON_MANIFEST_CHANGED})
                continue
            if not connection_condition_met(rules, rid):
                rejected.append({"id": rid, "decision": REASON_CONDITION})
                continue
            spawn.append(rid)
        return spawn, rejected

    # -- lifecycle ---------------------------------------------------------

    def apply(self, records: Iterable[dict[str, Any]], policy_rules: Iterable[dict]) -> list[str]:
        """Stop the old children, start exactly what the gate allows."""
        loaded = self.loaded()
        spawn, rejected = self.gate(records, policy_rules)
        specs = [
            self.overrides[rid]["spec"] if rid in self.overrides else spec_of(loaded[rid])
            for rid in spawn
            if rid in loaded or rid in self.overrides
        ]
        with self._lock:
            self.stop()
            self.rejected = list(rejected)
            self.overrides = {}
            registry = self._factory(audit=self.audit, on_restart_cap=self._on_restart_cap)
            self.registry = registry
            try:
                registry.start(specs, enabled=spawn)
            except Exception as exc:  # spawn refused closed: keep the registry, no raise
                self.last_error["spawn"] = f"{type(exc).__name__}: {exc}"
            # ``rejected`` is gate refusals ∪ registry refusals (design §rejected):
            # the cap turning a gated id away must be visible, not silent.
            for row in getattr(registry, "rejected", ()) or ():
                if not any(seen.get("id") == row.get("id") for seen in self.rejected):
                    self.rejected.append(dict(row))
        return spawn

    def refusals(
        self, records: Iterable[dict[str, Any]], policy_rules: Iterable[dict]
    ) -> tuple[list[str], list[dict]]:
        """``gate`` plus the live registry's own refusals, one row per id.

        A gated-out id never reaches the registry, so the gate's decision wins;
        an id the registry turned away (``over_capacity``) keeps its refusal.
        """
        spawn, rejected = self.gate(records, policy_rules)
        seen = {row.get("id") for row in rejected}
        registry = self.registry
        for row in getattr(registry, "rejected", ()) if registry is not None else ():
            if row.get("id") not in seen:
                rejected.append({"id": row.get("id"), "decision": row.get("decision")})
                seen.add(row.get("id"))
        return spawn, rejected

    def stop(self) -> None:
        registry, self.registry = self.registry, None
        if registry is not None:
            try:
                registry.stop()
            except Exception:  # shutdown must not raise
                pass

    def _on_restart_cap(self, connection_id: str) -> None:
        """Durable disable: one CAS write of ``enabled=false`` after the cap (F-066-AC-2)."""
        try:
            from app.mcp.connection_keys import CONNECTIONS_KEY, find

            records, revision = read_self(self.store)
            index = find(records, connection_id)
            if index < 0:
                return
            updated = [dict(item) for item in records]
            updated[index]["enabled"] = False
            self.store.put(
                key=CONNECTIONS_KEY, scope="global", scope_id="", value=updated, if_revision=revision
            )
        except Exception as exc:  # a crash-time write may lose the durable flag
            self.last_error[connection_id] = type(exc).__name__

    # -- views --------------------------------------------------------------

    def clients(self) -> dict[str, Any]:
        registry = self.registry
        if registry is None:
            return {}
        out: dict[str, Any] = {}
        for record in registry.list_servers():
            client = registry.client(record.id)
            if client is not None:
                out[record.id] = client
        return out

    def health(self) -> list[dict[str, Any]]:
        registry = self.registry
        if registry is None:
            return []
        return [
            {"id": record.id, "state": record.state, "restarts": record.restarts}
            for record in registry.list_servers()
        ]

    def running(self) -> bool:
        return self.registry is not None


def read_self(store: Any) -> tuple[list[dict[str, Any]], int]:
    from app.mcp.connection_keys import CONNECTIONS_KEY

    rv = store.resolve(key=CONNECTIONS_KEY, scope="global", scope_id="")
    value = rv.value if isinstance(rv.value, list) else []
    return [item for item in value if isinstance(item, dict)], int(rv.revision or 0)
