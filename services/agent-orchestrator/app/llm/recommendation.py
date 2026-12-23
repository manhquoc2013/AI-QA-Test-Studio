"""Model recommendation engine (M-034 / F-113).

Reads the M-029/F-126 usage scorecard and the pricing catalog, and turns them
into at most one suggestion per role, in priority order ``error_rate`` >
``cost`` > ``catalog``. Null costs, null error rates and absent quality are
never treated as zero or as "best"; a missing quality signal disables the
quality comparison (same tier + error_rate not worse, BR-8).

``read_recommend_thresholds`` pins the five non-secret settings keys; the
engine itself does no I/O and has no side effects (GR-5) — it never writes a
setting, a binding or an audit row.
"""
from __future__ import annotations

from decimal import ROUND_HALF_EVEN, Decimal
from typing import Any, Mapping

from app.agents import catalog as role_catalog
from app.settings.registry import SettingKey, UnknownSettingKey

MIN_CALLS_KEY = "models.recommend.min_calls"
ERROR_RATE_KEY = "models.recommend.error_rate_threshold"
COST_KEY = "models.recommend.cost_usd_per_mtok_threshold"
MIN_SAVING_KEY = "models.recommend.min_saving_pct"
QUALITY_TOLERANCE_KEY = "models.recommend.quality_tolerance"

#: Short threshold name -> settings key.
THRESHOLD_KEYS: dict[str, str] = {
    "min_calls": MIN_CALLS_KEY,
    "error_rate_threshold": ERROR_RATE_KEY,
    "cost_usd_per_mtok_threshold": COST_KEY,
    "min_saving_pct": MIN_SAVING_KEY,
    "quality_tolerance": QUALITY_TOLERANCE_KEY,
}

DEFAULTS: dict[str, Any] = {
    "min_calls": 20,
    "error_rate_threshold": 0.10,
    "cost_usd_per_mtok_threshold": 5.0,
    "min_saving_pct": 25,
    "quality_tolerance": 0.05,
}

RECOMMEND_SETTING_KEYS: dict[str, SettingKey] = {
    MIN_CALLS_KEY: SettingKey(
        key=MIN_CALLS_KEY,
        type="int",
        default=20,
        minimum=1,
        description="Minimum calls for a (role, model) pair to be sufficient (F-113).",
    ),
    ERROR_RATE_KEY: SettingKey(
        key=ERROR_RATE_KEY,
        type="number",
        default=0.10,
        minimum=0,
        description="Error rate above which a cheaper/lower-error model is suggested.",
    ),
    COST_KEY: SettingKey(
        key=COST_KEY,
        type="number",
        default=5.0,
        minimum=0,
        description="Current cost per 1M tokens (USD) above which a cheaper model is suggested.",
    ),
    MIN_SAVING_KEY: SettingKey(
        key=MIN_SAVING_KEY,
        type="number",
        default=25,
        minimum=1,
        description="Minimum estimated saving percentage for a suggestion.",
    ),
    QUALITY_TOLERANCE_KEY: SettingKey(
        key=QUALITY_TOLERANCE_KEY,
        type="number",
        default=0.05,
        minimum=0,
        description="Allowed quality drop (0..1) for a suggested candidate model.",
    ),
}

_no_catalog: dict[str, Any] = {}


def read_recommend_thresholds(
    settings: Any, *, scope: str = "global", scope_id: str = ""
) -> dict[str, Any]:
    """The five recommendation thresholds; unknown/missing keys fall back to defaults."""
    values = dict(DEFAULTS)
    if settings is None:
        return values
    for short, full in THRESHOLD_KEYS.items():
        try:
            rv = settings.resolve(key=full, scope=scope, scope_id=scope_id)
        except UnknownSettingKey:
            continue
        value = getattr(rv, "value", None)
        if short == "min_calls":
            if isinstance(value, int) and not isinstance(value, bool):
                values[short] = value
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            values[short] = value
    return values


def score_pairs(
    stats: Any,
    *,
    quality_map: Mapping[tuple[str, str], Any] | None = None,
    min_calls: int = 20,
) -> list[dict[str, Any]]:
    """Score each (role, model) ledger pair; sorted by (role, model) (AC-7)."""
    scored: list[dict[str, Any]] = []
    for row in stats or ():
        if not isinstance(row, Mapping):
            continue
        role = row.get("role")
        model = row.get("model")
        if not isinstance(role, str) or not isinstance(model, str):
            continue
        calls = row.get("calls")
        calls_int = calls if isinstance(calls, int) and not isinstance(calls, bool) else 0
        quality = None
        if isinstance(quality_map, Mapping):
            quality = quality_map.get((role, model))
        cost = row.get("cost_per_token")
        error_rate = row.get("error_rate")
        scored.append(
            {
                "role": role,
                "model": model,
                "calls": calls_int,
                "cost_per_token": cost if cost is not None else None,
                "error_rate": error_rate if error_rate is not None else None,
                "quality": quality,
                "sufficient": bool(calls_int >= min_calls),
            }
        )
    scored.sort(key=lambda item: (item["role"], item["model"]))
    return scored


def _dec(value: Any) -> Decimal | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return Decimal(str(value))
    except Exception:  # noqa: BLE001 - a non-numeric signal stays uncomparable
        return None


def _saving_pct(current_cost: Any, candidate_cost: Any) -> float | None:
    cur = _dec(current_cost)
    cand = _dec(candidate_cost)
    if cur is None or cand is None or cur <= 0:
        return None
    pct = (cur - cand) / cur * Decimal(100)
    return float(pct.quantize(Decimal("0.1"), rounding=ROUND_HALF_EVEN))


def _sufficient(row: Mapping[str, Any], min_calls: Any) -> bool:
    if row.get("sufficient") is not True:
        return False
    calls = _dec(row.get("calls"))
    floor = _dec(min_calls)
    if calls is None or floor is None:
        return False
    return calls >= floor


def _tier_for(role: str, role_tiers: Mapping[str, Any] | None) -> int:
    if isinstance(role_tiers, Mapping) and isinstance(role_tiers.get(role), int):
        return int(role_tiers[role])
    catalog_tier = role_catalog.tier_for_role(role)
    return catalog_tier if isinstance(catalog_tier, int) else 2


def _capability_ok(model: str, tier: int, catalog_map: Mapping[str, Any]) -> bool:
    if tier != 4:
        return True
    entry = catalog_map.get(model)
    return bool(entry is not None and getattr(entry, "vision", False) is True)


def _quality_gate(
    current: Mapping[str, Any],
    candidate: Mapping[str, Any],
    model: str,
    tier: int,
    catalog_map: Mapping[str, Any],
    tolerance: Any,
) -> bool | None:
    """True = quality comparable, False = not comparable (accepted), None = reject."""
    if not _capability_ok(model, tier, catalog_map):
        return None
    current_quality = _dec(current.get("quality"))
    candidate_quality = _dec(candidate.get("quality"))
    if current_quality is not None and candidate_quality is not None:
        tol = _dec(tolerance) or Decimal(0)
        if candidate_quality + tol < current_quality:
            # AC-8(b): a quality regression beyond tolerance is rejected, not accepted.
            return None
        return True
    # BR-8: missing quality disables the comparison (not comparable, still accepted).
    return False


def _put(
    role: str,
    from_model: str,
    to_model: str,
    reason: str,
    current: Mapping[str, Any],
    candidate: Mapping[str, Any] | None,
    quality_comparable: bool | None,
) -> dict[str, Any]:
    if candidate is None:
        saving = None
        calls = 0
    else:
        saving = _saving_pct(current.get("cost_per_token"), candidate.get("cost_per_token"))
        calls = candidate.get("calls") if isinstance(candidate.get("calls"), int) else 0
    return {
        "role": role,
        "from_model": from_model,
        "to_model": to_model,
        "reason": reason,
        "estimated_saving_pct": saving,
        "quality_comparable": quality_comparable,
        "calls": calls,
    }


def _cost_rank(row: Mapping[str, Any]) -> tuple[int, Decimal, str]:
    cost = _dec(row.get("cost_per_token"))
    model = row.get("model")
    name = model if isinstance(model, str) else ""
    if cost is None:
        return (1, Decimal(0), name)
    return (0, cost, name)


def build_suggestions(
    scored: Any,
    *,
    thresholds: Mapping[str, Any],
    current_models: Mapping[str, Any],
    catalog: Mapping[str, Any] | None = None,
    role_tiers: Mapping[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """At most one suggestion per role, priority error_rate > cost > catalog."""
    catalog_map: Mapping[str, Any] = catalog if isinstance(catalog, Mapping) else _no_catalog
    current_binding = current_models if isinstance(current_models, Mapping) else {}
    by_role: dict[str, dict[str, Mapping[str, Any]]] = {}
    for row in scored or ():
        if not isinstance(row, Mapping):
            continue
        role = row.get("role")
        model = row.get("model")
        if not isinstance(role, str) or not isinstance(model, str):
            continue
        by_role.setdefault(role, {})[model] = row

    error_threshold = _dec(thresholds.get("error_rate_threshold"))
    cost_threshold = _dec(thresholds.get("cost_usd_per_mtok_threshold"))
    min_saving = _dec(thresholds.get("min_saving_pct"))
    tolerance = thresholds.get("quality_tolerance")
    min_calls = thresholds.get("min_calls", 20)

    suggestions: list[dict[str, Any]] = []
    for role in sorted(current_binding):
        current_model = current_binding.get(role)
        if not isinstance(current_model, str) or not current_model:
            continue
        rows = by_role.get(role, {})
        current = rows.get(current_model)
        if current is None or not _sufficient(current, min_calls):
            continue
        tier = _tier_for(role, role_tiers)

        picked = _pick_error_rate(
            role,
            current,
            current_model,
            rows,
            tier,
            catalog_map,
            tolerance,
            error_threshold,
            min_calls,
        )
        if picked is None:
            picked = _pick_cost(
                role,
                current,
                current_model,
                rows,
                tier,
                catalog_map,
                tolerance,
                cost_threshold,
                min_saving,
                min_calls,
            )
        if picked is None:
            picked = _pick_catalog(
                role, current, current_model, rows, tier, catalog_map
            )
        if picked is not None:
            suggestions.append(picked)
    return suggestions


def _pick_error_rate(
    role: str,
    current: Mapping[str, Any],
    current_model: str,
    rows: Mapping[str, Mapping[str, Any]],
    tier: int,
    catalog_map: Mapping[str, Any],
    tolerance: Any,
    error_threshold: Decimal | None,
    min_calls: Any,
) -> dict[str, Any] | None:
    current_error = _dec(current.get("error_rate"))
    if current_error is None or error_threshold is None:
        return None
    if current_error <= error_threshold:
        return None
    candidates: list[tuple[tuple[int, Decimal, str], Mapping[str, Any], bool]] = []
    for model, row in rows.items():
        if model == current_model or not _sufficient(row, min_calls):
            continue
        candidate_error = _dec(row.get("error_rate"))
        if candidate_error is None or candidate_error >= current_error:
            continue
        # AC-8(a): only a lower error_rate is required; quality is reported, not gated.
        comparable = bool(
            current.get("quality") is not None and row.get("quality") is not None
        )
        candidates.append((_cost_rank(row), row, comparable))
    if not candidates:
        return None
    _, row, gate = min(candidates, key=lambda item: item[0])
    return _put(role, current_model, row["model"], "error_rate", current, row, gate)


def _pick_cost(
    role: str,
    current: Mapping[str, Any],
    current_model: str,
    rows: Mapping[str, Mapping[str, Any]],
    tier: int,
    catalog_map: Mapping[str, Any],
    tolerance: Any,
    cost_threshold: Decimal | None,
    min_saving: Decimal | None,
    min_calls: Any,
) -> dict[str, Any] | None:
    current_cost = _dec(current.get("cost_per_token"))
    current_error = _dec(current.get("error_rate"))
    if current_cost is None or cost_threshold is None or current_error is None:
        return None
    if current_cost * Decimal(1_000_000) <= cost_threshold:
        return None
    candidates: list[tuple[tuple[int, Decimal, str], Mapping[str, Any], bool]] = []
    for model, row in rows.items():
        if model == current_model or not _sufficient(row, min_calls):
            continue
        candidate_cost = _dec(row.get("cost_per_token"))
        candidate_error = _dec(row.get("error_rate"))
        if candidate_cost is None or candidate_error is None:
            continue
        if candidate_error > current_error:
            continue
        saving = _saving_pct(current_cost, candidate_cost)
        saving_dec = _dec(saving)
        if saving is None or saving_dec is None:
            continue
        if min_saving is not None and saving_dec < min_saving:
            continue
        gate = _quality_gate(current, row, model, tier, catalog_map, tolerance)
        if gate is None:
            continue
        candidates.append((_cost_rank(row), row, gate))
    if not candidates:
        return None
    _, row, gate = min(candidates, key=lambda item: item[0])
    return _put(role, current_model, row["model"], "cost", current, row, gate)


def _current_mtok(
    current: Mapping[str, Any], current_model: str, catalog_map: Mapping[str, Any]
) -> Decimal | None:
    observed = _dec(current.get("cost_per_token"))
    if observed is not None:
        return observed * Decimal(1_000_000)
    entry = catalog_map.get(current_model)
    price = getattr(entry, "input_usd_per_mtok", None) if entry is not None else None
    return _dec(price)


def _pick_catalog(
    role: str,
    current: Mapping[str, Any],
    current_model: str,
    rows: Mapping[str, Mapping[str, Any]],
    tier: int,
    catalog_map: Mapping[str, Any],
) -> dict[str, Any] | None:
    if not catalog_map:
        return None
    current_price = _current_mtok(current, current_model, catalog_map)
    if current_price is None or current_price <= 0:
        return None
    observed = set(rows)
    candidates: list[tuple[Decimal, str]] = []
    for model_id, entry in catalog_map.items():
        if not isinstance(model_id, str) or model_id == current_model:
            continue
        if model_id in observed:
            continue
        price_raw = getattr(entry, "input_usd_per_mtok", None)
        price = _dec(price_raw)
        if price is None or price >= current_price:
            continue
        if tier == 4 and getattr(entry, "vision", False) is not True:
            continue
        candidates.append((price, model_id))
    if not candidates:
        return None
    price, model_id = min(candidates, key=lambda item: (item[0], item[1]))
    pct = (current_price - price) / current_price * Decimal(100)
    saving = float(pct.quantize(Decimal("0.1"), rounding=ROUND_HALF_EVEN))
    return {
        "role": role,
        "from_model": current_model,
        "to_model": model_id,
        "reason": "catalog",
        "estimated_saving_pct": saving,
        "quality_comparable": None,
        "calls": 0,
    }


def recommend(
    conn: Any,
    settings: Any,
    *,
    scope: str = "global",
    scope_id: str = "",
    project_id: str | None = None,
    run_id: str | None = None,
    role: str | None = None,
    quality_map: Mapping[tuple[str, str], Any] | None = None,
    catalog: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Read-only recommendation pass for the current bindings (AC-10..AC-12)."""
    from app.llm.usage import role_model_stats
    from app.models.bindings import read_bindings
    from app.models.pricing_catalog import PRICING_CATALOG

    catalog_price_map: Mapping[str, Any] = (
        catalog if isinstance(catalog, Mapping) else PRICING_CATALOG
    )
    canonical: str | None = None
    if role is not None:
        canonical = role_catalog.normalize_role(role)
        if canonical is None:
            raise ValueError(f"unknown role {role!r}")
    if project_id is not None:
        # Design seams line 31: project-scope ladder when a project filter is given.
        scope, scope_id = "project", project_id
    thresholds = read_recommend_thresholds(settings, scope=scope, scope_id=scope_id)
    stats = role_model_stats(
        conn, project_id=project_id, run_id=run_id, role=canonical
    )
    scored = score_pairs(
        stats, quality_map=quality_map, min_calls=thresholds["min_calls"]
    )
    try:
        bindings, _ = read_bindings(settings, scope=scope, scope_id=scope_id)
    except UnknownSettingKey:
        bindings = {}
    current_models: dict[str, str] = {}
    for name, entry in bindings.items() if isinstance(bindings, Mapping) else ():
        if canonical is not None and name != canonical:
            continue
        if isinstance(entry, Mapping) and isinstance(entry.get("model"), str) and entry["model"]:
            current_models[name] = entry["model"]
    role_tiers = {
        name: (role_catalog.tier_for_role(name) or 2) for name in current_models
    }
    suggestions = build_suggestions(
        scored,
        thresholds=thresholds,
        current_models=current_models,
        catalog=catalog_price_map,
        role_tiers=role_tiers,
    )
    return {"suggestions": suggestions, "thresholds": thresholds}


__all__ = [
    "DEFAULTS",
    "RECOMMEND_SETTING_KEYS",
    "THRESHOLD_KEYS",
    "build_suggestions",
    "read_recommend_thresholds",
    "recommend",
    "score_pairs",
]
