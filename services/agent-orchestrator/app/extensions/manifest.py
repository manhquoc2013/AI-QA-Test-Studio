"""Manifest edge validation — one closed reason set, no raw ``json``/``pydantic`` leak.

C1 of the M-014 design plan (ADR-008). A manifest arrives as bytes from disk; this
module is the only door between that file and the rest of the runtime, so every
failure mode has to come out as ``ManifestInvalid`` with a ``reason_code`` from
``REASON_CODES`` — never ``KeyError``, ``TypeError``, ``RecursionError`` or a bare
``json.JSONDecodeError`` (T-01/T-14).

Check order matters and is pinned by the acceptance oracle:

1. extension  — only ``.json`` is a manifest (``.yaml``/YAML aliases are refused);
2. size       — the 64 KiB ceiling BEFORE ``json.loads`` so a huge file is never parsed;
3. encoding   — UTF-8 only (a BOM-less binary blob is ``encoding_invalid``);
4. JSON       — malformed text and pathological nesting both map to ``malformed_json``;
5. shape      — kind discriminator, then one strict pydantic model (``extra="forbid"``);
6. semantics  — secret-ref-only ``env``, bounded ``restart``, safe ``pattern``,
                relative-only permission scopes.

``detail`` is bounded to 512 characters and never echoes a secret value, so an
error can be logged and audited as-is.
"""
from __future__ import annotations

import json
import re
from typing import Any, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

#: Hard ceiling on a manifest file, applied before any parsing (C1).
MAX_MANIFEST_BYTES = 64 * 1024
#: ``pattern`` is a single-line matcher, not a document.
MAX_PATTERN_CHARS = 256
#: ``prompt``/``instructions`` ceiling (ADR-008).
MAX_PROMPT_CHARS = 8192
#: ``detail``/message ceiling, so a rejection can be audited verbatim (T-01).
MAX_DETAIL_CHARS = 512

#: The closed reason-code set of C1. Callers branch on these, never on prose.
REASON_CODES = frozenset(
    {
        "absolute_scope",
        "encoding_invalid",
        "env_literal",
        "file_too_large",
        "id_invalid",
        "kind_mismatch",
        "malformed_json",
        "over_capacity",
        "pattern_unsafe",
        "restart_out_of_range",
        "schema_invalid",
        "symlink_manifest",
        "unsupported_format",
    }
)

_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)*$")
#: A secret is addressed by ref only; the value never lives in the manifest.
_SECRET_REF_RE = re.compile(r"^(?:env|keyring)://[A-Za-z0-9_][A-Za-z0-9_./:-]*$")
#: A quantified group whose body is itself quantified — catastrophic backtracking.
_NESTED_QUANTIFIER_RE = re.compile(r"\([^()]*[*+][^()]*\)\s*(?:[*+]|\{\d)")
#: A backreference re-enters the matcher with captured state.
_BACKREFERENCE_RE = re.compile(r"\\[1-9]")
#: Absolute on POSIX, on a Windows drive, or a UNC share.
_ABSOLUTE_RE = re.compile(r"^(?:[A-Za-z]:|[\\/])")

_ALLOWED_KINDS = frozenset({"rule", "skill", "mcp"})

#: D-05 / F-091 AC-3 (OD-3): fields that would turn a skill into executable
#: code. A skill manifest or mapping entry carrying any of them is refused with
#: ``ManifestInvalid`` (``schema_invalid``) at the edge — nothing is spawned.
EXECUTABLE_FIELDS = frozenset(
    {"command", "script", "exec", "entrypoint", "args", "hooks"}
)


class ManifestInvalid(Exception):
    """A manifest the runtime refuses to load; ``reason_code`` is the branch key."""

    def __init__(self, reason_code: str, detail: str = "", *, field: str | None = None) -> None:
        if reason_code not in REASON_CODES:  # pragma: no cover - programmer error
            raise ValueError(f"reason_code {reason_code!r} is outside the closed set")
        self.reason_code = reason_code
        self.field = field
        self.detail = str(detail)[:MAX_DETAIL_CHARS]
        where = f" [{field}]" if field else ""
        super().__init__(f"{reason_code}{where}: {self.detail}"[:MAX_DETAIL_CHARS])


class _Base(BaseModel):
    # ``extra="forbid"`` is what turns a typo'd key into ``schema_invalid``
    # instead of a silently ignored field (C1).
    model_config = ConfigDict(extra="forbid", frozen=True)


class _FsScopes(_Base):
    read: list[str] = Field(default_factory=list)
    write: list[str] = Field(default_factory=list)


class _NetworkScopes(_Base):
    hosts: list[str] = Field(default_factory=list)


class PluginPermissions(_Base):
    """Flat scopes (canonical) plus the nested ADR-008 shape, both accepted."""

    fs_read: list[str] = Field(default_factory=list)
    fs_write: list[str] = Field(default_factory=list)
    hosts: list[str] = Field(default_factory=list)
    fs: _FsScopes | None = None
    network: _NetworkScopes | None = None

    @property
    def read_paths(self) -> tuple[str, ...]:
        nested = tuple(self.fs.read) if self.fs is not None else ()
        return tuple(self.fs_read) + nested

    @property
    def write_paths(self) -> tuple[str, ...]:
        nested = tuple(self.fs.write) if self.fs is not None else ()
        return tuple(self.fs_write) + nested

    @property
    def allowed_hosts(self) -> tuple[str, ...]:
        nested = tuple(self.network.hosts) if self.network is not None else ()
        return tuple(self.hosts) + nested


class PluginEnvelope(_Base):
    """Fields every manifest kind shares (ADR-008 envelope)."""

    schema_version: int = Field(default=1, ge=1, le=1)
    id: str = Field(min_length=1, max_length=64)
    kind: str
    name: str = Field(min_length=1, max_length=200)
    version: str = Field(default="0.0.0", min_length=1, max_length=64)
    requires: dict[str, list[str]] = Field(default_factory=dict)
    permissions: PluginPermissions = Field(default_factory=PluginPermissions)

    @model_validator(mode="after")
    def _check_id(self) -> "PluginEnvelope":
        if not _ID_RE.match(self.id):
            raise ValueError(f"id {self.id!r} is not a stable plugin id")
        return self


def _single_kind(model: PluginEnvelope, expected: str) -> Any:
    """Each kind model pins its own discriminator (declared as ``str`` on the base
    so the three narrowing overrides stay type-compatible)."""
    if model.kind != expected:  # pragma: no cover - dispatch already guarantees it
        raise ValueError(f"kind must be {expected!r}")
    return model


class RuleManifest(PluginEnvelope):
    trigger: str = Field(min_length=1, max_length=64)
    severity: Literal["block", "warn"] = "block"
    pattern: str = Field(min_length=1, max_length=MAX_PATTERN_CHARS)
    #: Glob selectors the rule applies to. ``selectors`` is the ADR-008 name and
    #: is kept as an accepted alias; ``paths`` is the canonical field.
    paths: list[str] = Field(default_factory=lambda: ["**/*"])
    selectors: list[str] | None = None

    @model_validator(mode="before")
    @classmethod
    def _paths_from_selectors(cls, data: Any) -> Any:
        """Honor ``selectors`` when ``paths`` was not explicitly supplied.

        ``paths: []`` is kept verbatim so an explicit empty selector list matches
        nothing instead of falling through to the default ``**/*`` (H-03).
        """
        if isinstance(data, dict) and "paths" not in data:
            selectors = data.get("selectors")
            if selectors is not None:
                return {**data, "paths": selectors}
        return data

    @model_validator(mode="after")
    def _rule_kind(self) -> "RuleManifest":
        return _single_kind(self, "rule")


class WhenCondition(_Base):
    """M-019 / F-069: closed set of execution conditions on a skill.

    A key that is not here is ``schema_invalid`` (``extra="forbid"``), and an
    empty object matches nothing — a ``when`` that declares no condition can
    never be satisfied, so it fails closed instead of running everywhere.
    """

    intent: list[str] = Field(default_factory=list)
    step: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)

    def declared(self) -> tuple[str, ...]:
        return tuple(name for name in ("intent", "step", "tags") if getattr(self, name))


class SkillManifest(PluginEnvelope):
    prompt: str | None = Field(default=None, max_length=MAX_PROMPT_CHARS)
    instructions: str | None = Field(default=None, max_length=MAX_PROMPT_CHARS)
    token_budget: int = Field(ge=1, le=200_000)
    description: str | None = Field(default=None, max_length=500)
    when: WhenCondition | None = None

    @model_validator(mode="after")
    def _body(self) -> "SkillManifest":
        _single_kind(self, "skill")
        if not (self.prompt or self.instructions):
            raise ValueError("a skill needs prompt or instructions")
        return self


class SkillMetadata(_Base):
    """Metadata-only skill entry of a ``mappings/*.json`` pack (F-091, OD-2).

    Carries every catalog field and no body; ``extra="forbid"`` plus the
    explicit :data:`EXECUTABLE_FIELDS` check refuse anything else at the edge.
    """

    schema_version: int = Field(default=1, ge=1, le=1)
    id: str = Field(min_length=1, max_length=64)
    kind: str = "skill"
    name: str = Field(min_length=1, max_length=200)
    version: str = Field(default="0.0.0", min_length=1, max_length=64)
    description: str | None = Field(default=None, max_length=500)
    token_budget: int = Field(ge=1, le=200_000)
    requires: dict[str, list[str]] = Field(default_factory=dict)
    when: WhenCondition | None = None

    @model_validator(mode="after")
    def _metadata(self) -> "SkillMetadata":
        if not _ID_RE.match(self.id):
            raise ValueError(f"id {self.id!r} is not a stable plugin id")
        if self.kind != "skill":
            raise ValueError("kind must be 'skill'")
        return self


class HealthSpec(_Base):
    timeout_ms: int = Field(default=2000, ge=1, le=600_000)
    interval_ms: int = Field(default=5000, ge=100, le=3_600_000)
    tool: str = Field(default="initialize", min_length=1, max_length=64)


class RestartSpec(_Base):
    # Range is checked by ``parse_manifest`` so an out-of-range restart keeps its
    # own reason code instead of collapsing into ``schema_invalid`` (C1).
    max_restarts: int = 0
    backoff_ms: int = 500


class McpManifest(PluginEnvelope):
    transport: Literal["stdio"] = "stdio"
    command: Union[str, list[str]]
    args: list[str] = Field(default_factory=list)
    env: dict[str, str] = Field(default_factory=dict)
    health: HealthSpec = Field(default_factory=HealthSpec)
    restart: RestartSpec = Field(default_factory=RestartSpec)

    @model_validator(mode="after")
    def _mcp_kind(self) -> "McpManifest":
        return _single_kind(self, "mcp")

    @property
    def argv(self) -> tuple[str, ...]:
        """``command`` as an argv list; a string form is one program name."""
        if isinstance(self.command, str):
            return (self.command, *self.args)
        return (*self.command, *self.args)


#: C1's declared return type: the concrete model is always one of the three kinds.
ManifestModel = Union[RuleManifest, SkillManifest, McpManifest]


def _decode(raw: bytes) -> str:
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ManifestInvalid(
            "encoding_invalid", f"manifest is not UTF-8 ({exc.reason} at byte {exc.start})"
        ) from None


def _parse_json(text: str) -> Any:
    try:
        return json.loads(text)
    except (json.JSONDecodeError, RecursionError) as exc:
        # Pathological nesting exhausts the C decoder's stack; both are the same
        # defect from the loader's point of view: the bytes are not a document.
        kind = "nesting" if isinstance(exc, RecursionError) else "json"
        raise ManifestInvalid("malformed_json", f"manifest is not valid JSON ({kind})") from None


def _check_scope_entries(entries: tuple[str, ...], field_name: str) -> None:
    for entry in entries:
        if not isinstance(entry, str) or not entry.strip():
            raise ManifestInvalid("schema_invalid", "scope entry must be a non-empty string", field=field_name)
        normalized = entry.replace("\\", "/")
        if _ABSOLUTE_RE.match(entry) or ".." in normalized.split("/"):
            # ADR-010: a scope entry is a project-relative prefix, never a path
            # that escapes the workspace by construction.
            raise ManifestInvalid(
                "absolute_scope",
                "scope entries must be relative and may not contain '..'",
                field=field_name,
            )


def unsafe_pattern_reason(pattern: str) -> str | None:
    """Why a rule ``pattern`` may not be compiled, or ``None`` when it is safe.

    One policy, two callers: ``_check_pattern`` refuses such a manifest at the
    edge (``pattern_unsafe``) and ``rules.pattern.compile_pattern`` refuses it
    again before ``re.compile`` (defence in depth, T-09).
    """
    if _BACKREFERENCE_RE.search(pattern):
        return "backreferences are not allowed in a rule pattern"
    if _NESTED_QUANTIFIER_RE.search(pattern):
        return "nested quantifier would backtrack catastrophically"
    return None


def _check_pattern(pattern: str) -> None:
    reason = unsafe_pattern_reason(pattern)
    if reason is not None:
        raise ManifestInvalid("pattern_unsafe", reason, field="pattern")


def _check_env(env: dict[str, str]) -> None:
    for name, value in env.items():
        if isinstance(value, str) and _SECRET_REF_RE.match(value):
            continue
        # The value is deliberately NOT echoed — a manifest may hold a live key.
        raise ManifestInvalid(
            "env_literal",
            f"env value for {name} must be an env:// or keyring:// ref",
            field=f"env.{name}",
        )


def _check_restart(restart: RestartSpec) -> None:
    if not 0 <= restart.max_restarts <= 3:
        raise ManifestInvalid(
            "restart_out_of_range",
            f"max_restarts must be 0..3, got {restart.max_restarts}",
            field="restart.max_restarts",
        )
    if not 500 <= restart.backoff_ms <= 30_000:
        raise ManifestInvalid(
            "restart_out_of_range",
            f"backoff_ms must be 500..30000, got {restart.backoff_ms}",
            field="restart.backoff_ms",
        )


def _refuse_executable_fields(payload: dict[str, Any], *, kind: str) -> None:
    """D-05: refuse an executable field before any model or process is built."""
    for name in sorted(payload):
        if name in EXECUTABLE_FIELDS:
            raise ManifestInvalid(
                "schema_invalid",
                f"executable field {name!r} is not allowed on a {kind} manifest (D-05)",
                field=str(name),
            )


def parse_skill_metadata(payload: Any) -> SkillMetadata:
    """Validate one metadata-only mapping entry; raises ``ManifestInvalid``."""
    if not isinstance(payload, dict):
        raise ManifestInvalid("schema_invalid", "skill metadata must be a JSON object")
    _refuse_executable_fields(payload, kind="skill")
    try:
        return SkillMetadata.model_validate(payload)
    except ValidationError as exc:
        first = exc.errors()[0] if exc.errors() else {}
        location = ".".join(str(part) for part in first.get("loc", ())) or "skill"
        message = str(first.get("msg", "invalid skill metadata"))
        raise ManifestInvalid("schema_invalid", message, field=location) from None


def _build(payload: dict[str, Any], kind: str) -> ManifestModel:
    model = {"rule": RuleManifest, "skill": SkillManifest, "mcp": McpManifest}[kind]
    try:
        return model.model_validate(payload)  # type: ignore[return-value]
    except ValidationError as exc:
        first = exc.errors()[0] if exc.errors() else {}
        location = ".".join(str(part) for part in first.get("loc", ())) or kind
        message = str(first.get("msg", "invalid manifest"))
        raise ManifestInvalid("schema_invalid", message, field=location) from None


def parse_manifest(raw: bytes, *, suffix: str = ".json") -> PluginEnvelope:
    """Validate one manifest file's bytes; raises ``ManifestInvalid`` on refusal.

    ``suffix`` is the file extension the caller found on disk: only ``.json`` is a
    manifest, so a stray ``.yaml`` becomes ``unsupported_format`` here rather than
    a parse attempt (C2 passes the real suffix through).
    """
    if suffix.lower() != ".json":
        raise ManifestInvalid(
            "unsupported_format", f"manifest suffix {suffix!r} is not supported; use .json"
        )
    if not isinstance(raw, (bytes, bytearray)):
        raise ManifestInvalid("malformed_json", "manifest must be read as bytes")
    if len(raw) > MAX_MANIFEST_BYTES:
        raise ManifestInvalid(
            "file_too_large",
            f"manifest is {len(raw)} bytes; the ceiling is {MAX_MANIFEST_BYTES}",
        )
    text = _decode(bytes(raw))
    payload = _parse_json(text)
    if not isinstance(payload, dict):
        raise ManifestInvalid("schema_invalid", "manifest must be a JSON object")

    kind = payload.get("kind")
    if not isinstance(kind, str) or kind not in _ALLOWED_KINDS:
        raise ManifestInvalid(
            "kind_mismatch", "kind must be one of rule, skill or mcp", field="kind"
        )

    if kind == "skill":
        _refuse_executable_fields(payload, kind="skill")

    manifest = _build(payload, kind)

    for name, entries in (
        ("permissions.fs_read", manifest.permissions.read_paths),
        ("permissions.fs_write", manifest.permissions.write_paths),
    ):
        _check_scope_entries(entries, name)

    if isinstance(manifest, RuleManifest):
        _check_pattern(manifest.pattern)
    elif isinstance(manifest, McpManifest):
        _check_env(manifest.env)
        _check_restart(manifest.restart)

    return manifest


def manifest_sha256(raw: bytes) -> str:
    """The digest of the exact bytes that were validated (evidence, not trust)."""
    import hashlib

    return hashlib.sha256(raw).hexdigest()
