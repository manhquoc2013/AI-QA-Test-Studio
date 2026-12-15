"""Element & form model -- M-010 / F-032 (WO-explorer-element-model).

Every visible interactive node becomes one element with its role, its accessible
name, and a locator ladder ordered ``role > label > testid > id > css`` (design
plan §Seams, OD-2): a locator is ``unique`` when exactly one element on the page
matches it and ``stable`` when it is unique *and* re-resolves to the same field
in the reload snapshot. ``css`` is emitted but can never be stable.

A locator that matches two same-role/same-name fields marks both elements
``ambiguous`` with ``review_flag`` set and no stable locator -- the model never
picks one of a pair silently. Hidden fields (``type=hidden``, ``display:none``,
``aria-hidden``) never enter the model.

Accept both call shapes:

* ``build_element_model(page_url, nodes, attributes, reload_nodes)`` -- design
* ``build_element_model(page_url, {"nodes": [...]})``          -- QA wave-1 oracle
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Iterable

#: Roles that carry user interaction; QA wave-1 oracle pins this exact set.
INTERACTIVE_ROLES = frozenset(
    {
        "textbox",
        "combobox",
        "checkbox",
        "radio",
        "slider",
        "file",
        "button",
        "link",
        "searchbox",
        "spinbutton",
    }
)

_ATTR_LOCATORS = (("label", "label", 2), ("testid", "data-testid", 3), ("id", "id", 4))


@dataclass
class ElementModel:
    page_url: str
    elements: list[dict[str, Any]] = field(default_factory=list)

    def to_payload(self) -> dict[str, Any]:
        return {"page_url": self.page_url, "elements": [dict(el) for el in self.elements]}


def build_element_model(
    page_url: str,
    nodes: Any,
    attributes: Mapping[str, Mapping[str, Any]] | None = None,
    reload_nodes: Any = None,
) -> ElementModel:
    """Build the element model for ``page_url`` from a (reduced) a11y snapshot."""
    node_list = _node_list(nodes)
    candidates = _candidates(node_list, attributes)
    reload_attributes = attributes
    if isinstance(reload_nodes, Mapping) and isinstance(reload_nodes.get("attributes"), Mapping):
        reload_attributes = reload_nodes["attributes"]
    reload_candidates = (
        _candidates(_node_list(reload_nodes), reload_attributes)
        if reload_nodes is not None
        else None
    )

    role_counts: dict[tuple[str, str], int] = {}
    for candidate in candidates:
        key = (candidate["role"].lower(), candidate["name"])
        role_counts[key] = role_counts.get(key, 0) + 1

    attr_counts: dict[tuple[str, str], int] = {}
    for candidate in candidates:
        for _, attr_key, _ in _ATTR_LOCATORS:
            value = candidate["attributes"].get(attr_key)
            if value:
                key = (attr_key, str(value))
                attr_counts[key] = attr_counts.get(key, 0) + 1

    reload_index = _ReloadIndex(reload_candidates) if reload_candidates is not None else None

    elements: list[dict[str, Any]] = []
    for ordinal, candidate in enumerate(candidates):
        role = candidate["role"]
        name = candidate["name"]
        ambiguous = role_counts.get((role.lower(), name), 0) > 1
        locators = _locators_for(candidate, ordinal, role_counts, attr_counts, reload_index)
        stable = any(locator["stable"] for locator in locators)
        elements.append(
            {
                "page_url": page_url,
                "ref": candidate["ref"],
                "ordinal": ordinal,
                "role": role,
                "name": name,
                "name_source": candidate["name_source"],
                "locators": locators,
                "stable": bool(stable),
                "ambiguous": bool(ambiguous),
                "review_flag": bool(ambiguous or not stable),
                "required": _as_bool(candidate["attributes"].get("required")),
                "pattern": _text_or_none(candidate["attributes"].get("pattern")),
                "maxlength": _as_int(candidate["attributes"].get("maxlength")),
                "input_type": _text_or_none(candidate["attributes"].get("type")),
                "options": _options(candidate["attributes"].get("options")),
            }
        )
    return ElementModel(page_url=page_url, elements=elements)


# -- candidates ------------------------------------------------------------


def _node_list(nodes: Any) -> list[Mapping[str, Any]]:
    if isinstance(nodes, Mapping):
        inner = nodes.get("nodes")
        return [node for node in inner or [] if isinstance(node, Mapping)]
    if nodes is None:
        return []
    return [node for node in nodes if isinstance(node, Mapping)]


def _candidates(
    node_list: Iterable[Mapping[str, Any]],
    attributes: Mapping[str, Mapping[str, Any]] | None,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for node in node_list:
        role = str(node.get("role") or node.get("type") or "").strip()
        if role.lower() not in INTERACTIVE_ROLES:
            continue
        attrs = dict(node.get("attributes") or {})
        ref = node.get("ref")
        if attributes and ref is not None:
            attrs.update(attributes.get(str(ref), {}) or {})
        if _is_hidden(node, attrs):
            continue
        name, name_source = _name_of(node, attrs)
        if not name:
            continue
        out.append(
            {"ref": ref, "role": role, "name": name, "name_source": name_source, "attributes": attrs}
        )
    return out


def _is_hidden(node: Mapping[str, Any], attrs: Mapping[str, Any]) -> bool:
    if node.get("hidden") is True or attrs.get("hidden") is True:
        return True
    if str(attrs.get("type") or "").strip().lower() == "hidden":
        return True
    if str(attrs.get("display") or "").strip().lower() == "none":
        return True
    if str(attrs.get("visibility") or "").strip().lower() in {"hidden", "collapse"}:
        return True
    return str(attrs.get("aria-hidden") or "").strip().lower() in {"true", "1"}


def _name_of(node: Mapping[str, Any], attrs: Mapping[str, Any]) -> tuple[str, str]:
    explicit = str(node.get("name") or "").strip()
    if explicit:
        return explicit, "aria"
    for key, source in (
        ("label", "label"),
        ("aria-label", "aria-label"),
        ("placeholder", "placeholder"),
        ("data-testid", "testid"),
        ("id", "id"),
    ):
        value = str(attrs.get(key) or "").strip()
        if value:
            return value, source
    return "", "none"


# -- locators --------------------------------------------------------------


def _locators_for(
    candidate: Mapping[str, Any],
    ordinal: int,
    role_counts: Mapping[tuple[str, str], int],
    attr_counts: Mapping[tuple[str, str], int],
    reload_index: "_ReloadIndex | None",
) -> list[dict[str, Any]]:
    role = candidate["role"]
    name = candidate["name"]
    attrs = candidate["attributes"]
    locators: list[dict[str, Any]] = [
        {
            "strategy": "role",
            "value": f"{role}[name='{name}']",
            "unique": role_counts.get((role.lower(), name), 0) == 1,
            "stable": False,
            "priority": 1,
        }
    ]
    for strategy, attr_key, priority in _ATTR_LOCATORS:
        value = attrs.get(attr_key)
        if not value:
            continue
        locators.append(
            {
                "strategy": strategy,
                "value": str(value),
                "unique": attr_counts.get((attr_key, str(value)), 0) == 1,
                "stable": False,
                "priority": priority,
            }
        )
    locators.append(
        {
            "strategy": "css",
            "value": f"{role}:nth-of-type({ordinal + 1})",
            "unique": False,
            "stable": False,
            "priority": 5,
        }
    )

    for locator in locators:
        if not locator["unique"] or locator["strategy"] == "css":
            locator["stable"] = False
            continue
        if reload_index is None:
            locator["stable"] = True
        else:
            locator["stable"] = reload_index.resolves(
                locator["strategy"], role, name, locator["value"]
            )
    return locators


class _ReloadIndex:
    """Lookup of the re-rendered page, keyed like each locator ladder rung."""

    def __init__(self, candidates: list[dict[str, Any]]) -> None:
        self._by_role: dict[tuple[str, str], list[tuple[str, str]]] = {}
        self._by_attr: dict[tuple[str, str], list[tuple[str, str]]] = {}
        for candidate in candidates:
            key = (candidate["role"].lower(), candidate["name"])
            self._by_role.setdefault(key, []).append((candidate["role"], candidate["name"]))
            for _, attr_key, _ in _ATTR_LOCATORS:
                value = candidate["attributes"].get(attr_key)
                if value:
                    self._by_attr.setdefault((attr_key, str(value)), []).append(
                        (candidate["role"], candidate["name"])
                    )

    def resolves(self, strategy: str, role: str, name: str, value: str | None = None) -> bool:
        if strategy == "role":
            matches = self._by_role.get((role.lower(), name), [])
        else:
            attr_key = {"label": "label", "testid": "data-testid", "id": "id"}.get(strategy, strategy)
            lookup = name if value is None else value
            matches = self._by_attr.get((attr_key, str(lookup)), [])
        return len(matches) == 1 and matches[0] == (role, name)


# -- coercion --------------------------------------------------------------


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return False


def _as_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return None


def _text_or_none(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _options(value: Any) -> list[Any] | None:
    if value is None:
        return None
    if isinstance(value, list):
        return list(value)
    if isinstance(value, tuple):
        return list(value)
    return None
