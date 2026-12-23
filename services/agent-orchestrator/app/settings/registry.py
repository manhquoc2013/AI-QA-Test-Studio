"""Typed settings registry (M-015 / F-054): the one place a key is declared.

A key carries a closed type, an optional literal default and the scopes it may
be written at. ``RegistryCatalog`` refuses a duplicate, an untyped key and —
TM-3 — a secret key whose default is a literal rather than a ref, so no
credential-shaped string can reach a response through ``schema()``. The module
opens no connection and imports no storage: the resolve ladder and the store
import it, never the reverse.
"""
from __future__ import annotations

import math

import json
from dataclasses import dataclass
from typing import Any, Iterable, Iterator

from app.security.secret_masker import mask_value
from app.security.secrets import (
    InvalidSecretRefError,
    SecretLeakDetectedError,
    assert_clean_text,
    parse_secret_ref,
)

#: F-054-AC-1: the closed type set — nothing outside it may be declared.
SETTING_TYPES: tuple[str, ...] = (
    "string",
    "int",
    "number",
    "bool",
    "enum",
    "object",
    "list",
    "secret",
)
#: The three layers of the resolve ladder (F-055), widest first.
SETTING_SCOPES: tuple[str, ...] = ("global", "workspace", "project")
#: Ceiling for one canonical value: keeps a row, and its audit copy, small.
MAX_VALUE_BYTES = 64 * 1024


class RegistryError(ValueError):
    """A key definition the catalog refuses at boot (F-054-AC-2 / AC-3)."""


class DuplicateSettingKey(RegistryError):
    """The same key was declared twice — refused, never last-wins."""

    def __init__(self, key: str) -> None:
        self.key = key
        super().__init__(f"duplicate settings key {key!r}")


class UntypedSettingKey(RegistryError):
    """A key without a type, with an open type, or an ``enum`` with no members."""

    def __init__(self, key: str, problem: str) -> None:
        self.key = key
        super().__init__(f"{key}: {problem}")


class SecretDefaultNotAllowed(RegistryError):
    """TM-3: a secret key may default to a ref, never to a literal."""

    def __init__(self, key: str, problem: str) -> None:
        self.key = key
        super().__init__(f"{key}: {problem}")


class UnknownSettingKey(RegistryError):
    """A key no catalog declares (the wire code is ``unknown_key``)."""

    def __init__(self, key: str) -> None:
        self.key = key
        super().__init__(f"unknown settings key {key!r}")


class SettingValueError(ValueError):
    """A value or scope refused before any write; ``code`` is the wire code."""

    def __init__(
        self,
        code: str,
        message: str = "",
        *,
        key: str | None = None,
        field: str | None = None,
        scope: str | None = None,
        expected: Any = None,
        allowed: Iterable[Any] | None = None,
    ) -> None:
        super().__init__(message or code)
        self.code = code
        self.key = key
        self.field = field
        self.scope = scope
        self.expected = expected
        self.allowed = list(allowed) if allowed is not None else None

    def as_dict(self) -> dict[str, Any]:
        body: dict[str, Any] = {"code": self.code}
        for name in ("key", "field", "scope", "expected", "allowed"):
            value = getattr(self, name)
            if value is not None:
                body[name] = value
        return body


def mask_ref(value: Any) -> Any:
    """The only shape a secret leaves in: scheme kept, key and value gone."""
    if value is None:
        return None
    ref = value.get("$secret") if isinstance(value, dict) else value
    scheme = "ref"
    if isinstance(ref, str) and "://" in ref:
        scheme = ref.split("://", 1)[0].strip() or "ref"
    return {"$secret": f"{scheme}://***", "is_set": True}


def canonical_json(value: Any) -> str:
    """``sort_keys`` + compact separators, so an equal value keeps its bytes."""
    try:
        text = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        raise SettingValueError(
            "invalid_type",
            f"expected json, got {_show(value)} ({exc})",
            field="value",
            expected="json",
        ) from None
    size = len(text.encode("utf-8"))
    if size > MAX_VALUE_BYTES:
        raise SettingValueError(
            "value_too_large",
            f"expected <= {MAX_VALUE_BYTES} bytes, got {size}",
            field="value",
            expected=f"<= {MAX_VALUE_BYTES} bytes",
        )
    return text


def validate(spec: SettingKey, value: Any) -> Any:
    """Return the canonical form of ``value`` or raise ``SettingValueError``."""
    if spec.secret:
        if not (isinstance(value, dict) and set(value) == {"$secret"}):
            raise SettingValueError(
                "invalid_secret_ref",
                f'{spec.key}: expected {{"$secret": "<env|keyring>://<key>"}}',
                key=spec.key,
                field="value",
                expected="secret_ref",
            )
        try:
            locator = parse_secret_ref(value["$secret"])
        except InvalidSecretRefError as exc:
            raise SettingValueError(
                "invalid_secret_ref",
                f"{spec.key}: {exc}",
                key=spec.key,
                field="value",
                expected="secret_ref",
            ) from None
        normalized: Any = {"$secret": f"{locator.scheme}://{locator.key}"}
        _refuse_literal(spec, normalized)
        return normalized
    if isinstance(value, dict) and "$secret" in value:
        raise SettingValueError(
            "invalid_secret_ref",
            f"{spec.key}: is not a secret key, so a ref object is refused",
            key=spec.key,
            field="value",
            expected=spec.type,
        )
    normalized = _coerce(spec, value)
    _refuse_literal(spec, normalized)
    return normalized


def _coerce(spec: SettingKey, value: Any) -> Any:
    kind = spec.type
    # M-029 / F-097: a nullable numeric key (``default=None``) accepts null.
    if value is None and spec.default is None and kind in ("int", "number"):
        return None
    if kind == "string":
        return value if isinstance(value, str) else _mismatch(spec, value, "string")
    if kind == "int":
        if isinstance(value, bool) or not isinstance(value, int):
            raise _mismatch(spec, value, "int")
        if spec.minimum is not None and value < spec.minimum:
            raise SettingValueError(
                "out_of_range",
                f"{spec.key}: expected >= {spec.minimum}, got {value}",
                key=spec.key,
                field="value",
                expected=f">= {spec.minimum}",
            )
        return value
    if kind == "number":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise _mismatch(spec, value, "number")
        # M-029 / F-097 AC-11: NaN/inf never pass validation.
        if not math.isfinite(float(value)):
            raise SettingValueError(
                "not_finite",
                f"{spec.key}: expected a finite number, got {value!r}",
                key=spec.key,
                field="value",
                expected="finite number",
            )
        if spec.minimum is not None and value < spec.minimum:
            raise SettingValueError(
                "out_of_range",
                f"{spec.key}: expected >= {spec.minimum}, got {value}",
                key=spec.key,
                field="value",
                expected=f">= {spec.minimum}",
            )
        return value
    if kind == "bool":
        return value if isinstance(value, bool) else _mismatch(spec, value, "bool")
    if kind == "enum":
        if value not in spec.enum:
            raise SettingValueError(
                "enum_violation",
                f"{spec.key}: {_show(value)} is not one of {list(spec.enum)}",
                key=spec.key,
                field="value",
                expected="enum",
                allowed=list(spec.enum),
            )
        return value
    if kind == "object":
        return value if isinstance(value, dict) else _mismatch(spec, value, "object")
    if kind == "list":
        return value if isinstance(value, list) else _mismatch(spec, value, "list")
    raise _mismatch(spec, value, kind)


def _mismatch(spec: SettingKey, value: Any, expected: str) -> SettingValueError:
    return SettingValueError(
        "invalid_type",
        f"{spec.key}: expected {expected}, got {_show(value)}",
        key=spec.key,
        field="value",
        expected=expected,
    )


def _show(value: Any) -> str:
    """Echo a refused value for the operator through the masker (ADR-006)."""
    return str(mask_value(value))


def _refuse_literal(spec: SettingKey, normalized: Any) -> None:
    """BR-F056-1: a credential literal is refused before it reaches a row."""
    expected = "secret_ref" if spec.secret else spec.type
    if mask_value(normalized) != normalized:
        raise SettingValueError(
            "secret_literal",
            f"{spec.key}: the value looks like a credential literal; store a ref",
            key=spec.key,
            field="value",
            expected=expected,
        )
    try:
        assert_clean_text(canonical_json(normalized), f"settings.{spec.key}")
    except SecretLeakDetectedError:
        raise SettingValueError(
            "secret_literal",
            f"{spec.key}: the value looks like a credential literal; store a ref",
            key=spec.key,
            field="value",
            expected=expected,
        ) from None


@dataclass(frozen=True)
class SettingKey:
    """One declared setting: type, default, scopes, and whether it is a ref."""

    key: str
    type: str
    default: Any = None
    allowed_scopes: tuple[str, ...] = SETTING_SCOPES
    secret: bool = False
    restart: bool = False
    enum: tuple[str, ...] = ()
    description: str = ""
    minimum: int | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "enum", tuple(self.enum or ()))
        object.__setattr__(self, "allowed_scopes", tuple(self.allowed_scopes or ()))


class RegistryCatalog:
    """An immutable key set; a bad set never finishes building (fails at boot)."""

    def __init__(self, keys: Iterable[SettingKey] = ()) -> None:
        self._keys: dict[str, SettingKey] = {}
        for spec in keys:
            self._check(spec)
            self._keys[spec.key] = spec

    def _check(self, spec: SettingKey) -> None:
        key = str(getattr(spec, "key", "") or "")
        if not key:
            raise RegistryError(f"a settings key needs a non-empty name (got {key!r})")
        if spec.type not in SETTING_TYPES:
            raise UntypedSettingKey(
                key, f"unknown type {spec.type!r}; expected one of {list(SETTING_TYPES)}"
            )
        if spec.type == "enum" and not spec.enum:
            raise UntypedSettingKey(key, "type 'enum' needs a non-empty enum")
        scopes = tuple(spec.allowed_scopes)
        if not scopes or any(scope not in SETTING_SCOPES for scope in scopes):
            raise RegistryError(
                f"{key}: allowed_scopes must be a non-empty subset of"
                f" {list(SETTING_SCOPES)} (got {list(scopes)})"
            )
        if spec.secret and spec.default is not None:
            ref = spec.default.get("$secret") if isinstance(spec.default, dict) else spec.default
            try:
                parse_secret_ref(ref)
            except InvalidSecretRefError as exc:
                raise SecretDefaultNotAllowed(
                    key, f"a secret default must be a legal ref, not a literal ({exc})"
                ) from None
        if key in self._keys:
            raise DuplicateSettingKey(key)

    def get(self, key: str) -> SettingKey:
        try:
            return self._keys[key]
        except KeyError:
            raise UnknownSettingKey(key) from None

    def has(self, key: str) -> bool:
        return key in self._keys

    def keys(self) -> tuple[str, ...]:
        return tuple(self._keys)

    def schema(self) -> list[dict[str, Any]]:
        """F-054-AC-1: every key once, with its type, default and scopes."""
        items: list[dict[str, Any]] = []
        for spec in self._keys.values():
            items.append(
                {
                    "key": spec.key,
                    "type": spec.type,
                    "enum": list(spec.enum),
                    "default": mask_ref(spec.default) if spec.secret else spec.default,
                    "allowed_scopes": list(spec.allowed_scopes),
                    "secret": spec.secret,
                    "restart": spec.restart,
                    "description": spec.description,
                }
            )
        return items

    def __iter__(self) -> Iterator[SettingKey]:
        return iter(self._keys.values())

    def __len__(self) -> int:
        return len(self._keys)


#: What the service ships with: the registry is a code artifact, not a table.
DEFAULT_SETTING_KEYS: tuple[SettingKey, ...] = ()


#: M-019 / D-2 and D-4: the three keys the skills surface resolves. They stay out
#: of ``DEFAULT_SETTING_KEYS`` so every other module's suite boots with ``()`` and
#: the skills router is inert until ``create_app(settings_keys=...)`` installs them.
SKILL_SETTING_KEYS: tuple[SettingKey, ...] = (
    SettingKey(
        key="skills.limits",
        type="object",
        default={"max_bytes": 8 * 1024 * 1024, "max_entries": 2_000},
        description="Giới hạn khi cài: số byte và số mục, tính cả hai đầu.",
    ),
    SettingKey(
        key="skills.pins",
        type="object",
        default={},
        description='Kỹ năng đã ghim: {"<skill_id>": {"version": "<semver>"}}.',
    ),
    SettingKey(
        key="skills.selection",
        type="object",
        default={"enabled": True, "auto": True, "default_token_budget": 10_000},
        description=(
            "Bật/tắt việc chọn kỹ năng, tự chọn theo yêu cầu khi bước không nêu tên "
            "kỹ năng nào (`auto`), và ngân sách mặc định còn lại cho mỗi bước."
        ),
    ),
)


#: M-020 / F-072 AC-16 (OD-1): the single key the UI surface stores. It is owned by
#: the workbench UX, not by the service: the theme popup writes it and
#: ``shell/theme.ts`` reads it, so it stays out of ``DEFAULT_SETTING_KEYS`` for the
#: same reason the skills tuple does — every other module's suite boots with ``()``
#: and a bare ``create_app()`` declares no UI key. ``create_app(settings_keys=...)``
#: installs it, which is what turns ``PUT /settings/ui.theme`` into a typed write
#: instead of the ``localStorage`` fallback. ``enum`` is the registry's closed-set
#: type: a value outside ``system | light | dark`` is a 422 ``enum_violation``, and
#: ``secret=False`` keeps the choice in plain text (it is not a credential).
UI_SETTING_KEYS: tuple[SettingKey, ...] = (
    SettingKey(
        key="ui.theme",
        type="enum",
        default="system",
        enum=("system", "light", "dark"),
        description="Giao diện áp dụng cho toàn bộ ứng dụng: theo hệ thống, sáng hoặc tối.",
    ),
)

#: M-021 / F-074 (D-4): external target adapters are opt-in — default off.
TARGET_SETTING_KEYS: tuple[SettingKey, ...] = (
    SettingKey(
        key="targets.enabled",
        type="bool",
        default=False,
        description="Cho phép adapter target ngoài (Android/iOS) chạy — mặc định tắt.",
    ),
)


#: M-010 / F-105 (OD-1): context-aware crawler is opt-in — default off.
EXPLORER_SETTING_KEYS: tuple[SettingKey, ...] = (
    SettingKey(
        key="explorer.context_aware.enabled",
        type="bool",
        default=False,
        description="Bật crawler có ngữ cảnh (tự điền form, ghi edge/api_op) — mặc định tắt.",
    ),
    SettingKey(
        key="explorer.context_aware.max_interactions_per_page",
        type="int",
        default=20,
        minimum=0,
        description="Ngân sách tương tác (type/click) tối đa cho mỗi trang.",
    ),
)


#: M-029 / F-097 + F-098: the three budget/cooldown keys (non-secret, global ->
#: workspace -> project). Limits default to ``null`` (unlimited); the cooldown
#: defaults to 60 seconds and never takes a negative value.
USAGE_SETTING_KEYS: tuple[SettingKey, ...] = (
    SettingKey(
        key="usage.budget.max_tokens_per_run",
        type="int",
        default=None,
        minimum=0,
        description="Ngân sách token tối đa cho mỗi run (null = không giới hạn).",
    ),
    SettingKey(
        key="usage.budget.max_cost_usd_per_run",
        type="number",
        default=None,
        minimum=0,
        description="Ngân sách chi phí USD tối đa cho mỗi run (null = không giới hạn).",
    ),
    SettingKey(
        key="models.cooldown_seconds",
        type="int",
        default=60,
        minimum=0,
        description="Thời gian cooldown của nhà cung cấp sau khi circuit breaker mở (giây).",
    ),
)

#: M-031 / F-103 (OD-2, OD-3): evidence/DB retention thresholds for the
#: ``qa-studio maintenance prune`` command. Both are int >= 0, default ``0``
#: (= disabled, so a database with no settings row is a strict no-op), and
#: non-secret. Writable at every scope (global -> workspace -> project).
STORAGE_SETTING_KEYS: tuple[SettingKey, ...] = (
    SettingKey(
        key="storage.retention.days",
        type="int",
        default=0,
        minimum=0,
        secret=False,
        restart=False,
        description=(
            "Xoá evidence của các run cũ hơn N ngày (0 = tắt; mặc định không xoá)."
        ),
    ),
    SettingKey(
        key="storage.retention.max_bundles_per_project",
        type="int",
        default=0,
        minimum=0,
        secret=False,
        restart=False,
        description=(
            "Giữ tối đa N bundle evidence mới nhất mỗi project (0 = tắt; mặc định không xoá)."
        ),
    ),
)

#: M-030 / F-101 (AC-13): opt-in calibration of the reasoning band thresholds
#: from the latest eval scorecard. Default false; not secret; not restart-bound.
CALIBRATED_SETTING_KEY: SettingKey = SettingKey(
    key="reasoning.calibrated",
    type="bool",
    default=False,
    secret=False,
    restart=False,
    description=(
        "Bật hiệu chỉnh ngưỡng band reasoning từ scorecard eval mới nhất. "
        "Mặc định tắt — tắt/thiếu dữ liệu dùng ngưỡng m017."
    ),
)

#: M-030 / F-127 (AC-18): opt-in cross-model judge. Default false so a
#: database with no settings row stays disabled; not secret; not restart-bound
#: — the route resolves it on every call through the scope ladder.
CROSS_MODEL_EVALUATION_SETTING_KEY: SettingKey = SettingKey(
    key="evaluation.cross_model.enabled",
    type="bool",
    default=False,
    secret=False,
    restart=False,
    description=(
        "Bật judge cross-model cho evaluation (F-127). "
        "Mặc định tắt — tắt/thiếu dữ liệu trả status disabled."
    ),
)
