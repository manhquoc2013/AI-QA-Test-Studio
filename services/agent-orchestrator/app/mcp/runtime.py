"""Runtime half of M-018: server-bound runs, the spawn gate, the projection.

The gate is exactly ``enabled`` ∧ pinned digest == ``loaded[id].manifest_sha256``
∧ ``connection_condition_met`` (security F-1). A mismatch spawns nothing and is
reported as ``manifest_changed`` — the operator must opt in again.
"""
from __future__ import annotations

import logging
import threading
import uuid
from typing import Any, Iterable, Optional

from app.agents.catalog import normalize_role
from app.extensions.mcp import McpRegistry
from app.mcp.globs import STAR, split_target

logger = logging.getLogger(__name__)

REASON_OPT_IN = "opt_in_required"
REASON_MANIFEST_CHANGED = "manifest_changed"
REASON_CONDITION = "condition_unmet"
REASON_RESTART_CAP = "restart_cap"
REASON_NOT_STARTED = "not_started"
#: Registry refusals outside the record-reason vocabulary: "met but never started".
NOT_STARTED_DECISIONS = frozenset({"over_capacity", "duplicate_id", "unknown_server"})
#: ``reason`` is a closed set (F-066 entity / design L29). A gate decision is
#: projected onto it: a changed manifest is still ``opt_in_required`` and
#: ``manifest_changed`` survives only in ``rejected`` (security F-5); an id that
#: is bundled or gone from the load report never started, it is not a fifth reason.
REASON_PROJECTION: dict[str, Any] = {
    REASON_MANIFEST_CHANGED: REASON_OPT_IN,
    "not_loaded": REASON_NOT_STARTED,
    "bundled": REASON_NOT_STARTED,
    **{decision: REASON_NOT_STARTED for decision in NOT_STARTED_DECISIONS},
}
#: Bundled servers are owned by ``app.mcp.lifecycle``: never re-spawned here and
#: never counted against the custom cap (F-066-AC-7).
BUNDLED_IDS = frozenset({"qa-runner-mcp", "qa-workspace-mcp"})


def project_reason(decision: Any) -> Any:
    """Map one gate/registry decision onto the closed ``reason`` vocabulary."""
    return REASON_PROJECTION.get(decision, decision) if isinstance(decision, str) else decision


class RunBindings:
    """``begin_run(role) -> run_id``: the only way a role enters the gateway.

    In-process only; no HTTP route mints a run, so a wire ``role`` can never
    assert an identity of its own (security F-2).
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._runs: dict[str, str] = {}

    def begin_run(self, role: str) -> str:
        # M-028 / F-094: the run stores the canonical catalog role; the legacy
        # alias ``browser_coder`` binds the same identity as ``optimizer``.
        canonical = normalize_role(role)
        if canonical is None:
            raise ValueError(f"unknown role: {role!r}")
        run_id = f"run-{uuid.uuid4().hex}"
        with self._lock:
            self._runs[run_id] = canonical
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
    """``when.role`` names a catalog role (alias included) and ``connection`` covers id."""
    if not isinstance(when, dict):
        return True
    roles = when.get("role")
    if roles is not None and not any(
        isinstance(role, str) and normalize_role(role) is not None for role in roles
    ):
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
    child is spawned. A declared policy with no ``allow`` rule covering the
    connection declares no satisfiable ``when`` for it either (M-028 /
    F-094-AC-10, design L25's ∃-allow formula), so nothing spawns for it; only a
    policy that declares no rule at all leaves the gate alone (M-018 F-066: there
    is no ``when`` to violate).
    """
    declared = list(rules)
    covering = [rule for rule in declared if _covers_connection(rule, connection_id)]
    if not covering:
        return not declared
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

    # -- the gate ----------------------------------------------------------

    def gate(self, records: Iterable[dict[str, Any]], policy_rules: Iterable[dict]) -> tuple[list[str], list[dict]]:
        loaded = self.loaded()
        rules = list(policy_rules)
        spawn: list[str] = []
        rejected: list[dict] = []
        for record in records:
            rid = str(record.get("id"))
            entry = loaded.get(rid)
            if rid in BUNDLED_IDS:
                rejected.append({"id": rid, "decision": "bundled"})
                continue
            if entry is None:
                rejected.append({"id": rid, "decision": "not_loaded"})
                continue
            if record.get("enabled") is not True:
                rejected.append({"id": rid, "decision": REASON_OPT_IN})
                continue
            current = self.digest_of(entry)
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
        # argv comes from the load report and nowhere else (security M18-1): a
        # caller-supplied manifest can never become a spawn source.
        specs = [spec_of(loaded[rid]) for rid in spawn if rid in loaded]
        with self._lock:
            self.stop()
            self.rejected = list(rejected)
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

    def spawn_input(self) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """The spawn set is computed from the global layer only (security M18-3).

        A write at a narrower scope materialises an inherited record there; if the
        gate read that layer instead, a project-scope write would spawn a child
        that ``/healthz`` and the durable disable (always global) cannot see.
        """
        from app.mcp.connection_keys import POLICY_KEY
        from app.mcp.policy import rules_of

        rv = self.store.resolve(key=POLICY_KEY, scope="global", scope_id="")
        rules = rules_of(rv.value if isinstance(rv.value, dict) else {})
        return read_self(self.store)[0], rules

    def start(self) -> None:
        """Boot: gate the persisted records, then the one spawn door (F-066-AC-1).

        Nothing persisted ⇒ nothing to apply: no registry, no child, no audit row.
        A record the cap disabled is read back as ``enabled=false``, so the opt-in
        is not resumed after a restart (F-064-AC-4).
        """
        records, _revision = read_self(self.store)
        if not records:
            return
        self.apply(*self.spawn_input())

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
                carried = {"id": row.get("id"), "decision": row.get("decision")}
                # The registry's sentence for the decision rides along: the wire
                # ``reason`` is a closed set, so the explanation has this channel.
                if row.get("message"):
                    carried["message"] = row["message"]
                rejected.append(carried)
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
        """Durable disable: one CAS write of ``enabled=false`` after the cap (F-066-AC-2).

        Only ``StaleRevision`` is a lost-CAS race and retried; any other store
        failure is surfaced in ``last_error`` and logged, never mistaken for a
        retryable race (M-07). A successful write clears the prior error.
        """
        from app.mcp.connection_keys import CONNECTIONS_KEY, find
        from app.settings.store import StaleRevision

        try:
            records, revision = read_self(self.store)
            index = find(records, connection_id)
            if index < 0:
                return
            updated = [dict(item) for item in records]
            updated[index]["enabled"] = False
            for attempt in range(3):
                try:
                    self.store.put(
                        key=CONNECTIONS_KEY,
                        scope="global",
                        scope_id="",
                        value=updated,
                        if_revision=revision,
                    )
                    self.last_error.pop(connection_id, None)
                    return
                except StaleRevision as exc:
                    if attempt == 2:
                        raise
                    self.last_error[connection_id] = type(exc).__name__
                    records, revision = read_self(self.store)
                    index = find(records, connection_id)
                    if index < 0:
                        return
                    updated = [dict(item) for item in records]
                    updated[index]["enabled"] = False
                except Exception as exc:  # noqa: BLE001 - surfaced, not retried
                    self.last_error[connection_id] = type(exc).__name__
                    logger.warning(
                        "restart-cap durable disable failed for %s: %s",
                        connection_id,
                        type(exc).__name__,
                    )
                    return
        except Exception as exc:  # a crash-time write may lose the durable flag
            self.last_error[connection_id] = type(exc).__name__
            logger.warning(
                "restart-cap durable disable could not be written for %s: %s",
                connection_id,
                type(exc).__name__,
            )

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
