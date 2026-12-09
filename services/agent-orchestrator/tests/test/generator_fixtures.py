"""SiteModel fixture in the exact ``SiteModelStore.load()`` dict shape (M-010 seam).

``build_site_model(flows=10)`` returns what ``app.explorer.store.SiteModelStore
.load()`` returns: identity columns plus ``pages``, ``elements``, ``flows``,
``flow_edges`` and ``api_ops``, each element carrying the explorer fields and
each edge carrying only the ``{page_url, role, name}`` trigger projection.

Every flow is a 6-edge path whose trigger element exists on its source page, so
the fixture satisfies the ">= 5 cases per flow" generation contract (AC-17).
"""
from __future__ import annotations

import hashlib
from typing import Any

ENTRY_URL = "https://example.test/"
EDGES_PER_FLOW = 5


def _page(url: str, *, depth: int, parent: str | None) -> dict[str, Any]:
    return {
        "url": url,
        "canonical_url": url,
        "title": f"Trang {url.rsplit('/', 1)[-1]}",
        "depth": depth,
        "state": "ok",
        "status_code": 200,
        "content_hash": "hash-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:10],
        "duplicate_of": None,
        "parent_url": parent,
        "l0_abstract": "",
        "l1_overview": "",
        "truncated_reason": None,
    }


def _element(
    page_url: str,
    *,
    ordinal: int,
    role: str,
    name: str,
) -> dict[str, Any]:
    return {
        "page_url": page_url,
        "ref": f"e{ordinal}",
        "ordinal": ordinal,
        "role": role,
        "name": name,
        "name_source": "aria",
        "locators": [{"selector": f"#{role}-{ordinal}"}],
        "stable": True,
        "ambiguous": False,
        "review_flag": False,
        "required": ordinal % 2 == 0,
        "pattern": r"^\d{3}$" if ordinal == 1 else None,
        "maxlength": 32 if ordinal == 2 else None,
        "input_type": "email" if ordinal == 3 else None,
        "options": ["chờ", "đã xác nhận"] if ordinal == 4 else None,
    }


def build_site_model(flows: int = 10) -> dict[str, Any]:
    """Build one SiteModel with ``flows`` independent multi-step flows."""
    count = max(1, int(flows))
    pages: list[dict[str, Any]] = [_page(ENTRY_URL, depth=0, parent=None)]
    elements: list[dict[str, Any]] = []
    flow_rows: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    api_ops: list[dict[str, Any]] = []

    for index in range(count):
        name = f"flow_{index:02d}_checkout"
        urls = [
            ENTRY_URL if step == 0 else f"https://example.test/{name}/p{step}"
            for step in range(EDGES_PER_FLOW + 1)
        ]
        for step in range(1, len(urls)):
            pages.append(_page(urls[step], depth=1, parent=urls[step - 1]))
        flow_rows.append({"name": name, "entry_url": ENTRY_URL})
        for step in range(EDGES_PER_FLOW):
            from_url, to_url = urls[step], urls[step + 1]
            role = "button" if step % 2 == 0 else "link"
            label = f"Bước {step} của {name}"
            elements.append(
                _element(from_url, ordinal=step, role=role, name=label)
            )
            edges.append(
                {
                    "flow_name": name,
                    "from_url": from_url,
                    "to_url": to_url,
                    "trigger_element_id": None,
                    "trigger": {"page_url": from_url, "role": role, "name": label},
                    "external": False,
                }
            )
        api_ops.append(
            {
                "method": "POST",
                "path_template": f"/api/{name}/submit",
                "path": f"/api/{name}/submit",
                "statuses": [200],
                "call_count": 1,
                "request_schema": None,
                "response_schema": {
                    "type": "object",
                    "properties": {"ok": {"type": "boolean"}},
                    "required": ["ok"],
                },
                "source": "har",
                "truncated": False,
            }
        )

    return {
        "id": f"site-model-fixture-{count}",
        "project_id": "project-1",
        "entry_url": ENTRY_URL,
        "schema_version": 2,
        "site_hash": f"fixture-site-hash-{count}",
        "created_at": "2026-12-09T00:00:00Z",
        "pages": pages,
        "elements": elements,
        "flows": flow_rows,
        "flow_edges": edges,
        "api_ops": api_ops,
    }
