"""F-105 context-aware crawler — QA wave-1 acceptance oracle (expected RED before dev).

Written from the frozen feature brief AC-6..AC-13, the lean spec and the F-105
design plan (00-design-plan.md §Seams). The seam pinned here is the design's:

  app.explorer.context_crawler.crawl_context_aware(port, store, config, *, enabled=False)
  app.explorer.context_crawler.ContextCrawlConfig / ContextCrawlResult
  app.explorer.context_crawler.sample_value(element)
  app.explorer.store.SiteModelStore.save(model, *, replace=False)
  app.settings.registry.EXPLORER_SETTING_KEYS + app.api.server.SHIPPED_SETTING_KEYS
"""

from __future__ import annotations

import ast
import copy
import importlib
import json
import re
import sys
import tomllib
from pathlib import Path
from typing import Any, Mapping

from app.explorer.crawler import CrawlConfig, crawl
from app.explorer.store import SiteModelStore
from app.storage import initialize_schema, open_connection
from app.storage.migrations import SCHEMA_VERSION, migrate

sys.path.insert(0, str(Path(__file__).resolve().parent))

from context_crawler_fixture import (  # noqa: E402
    ORIGIN,
    FakeContextPort,
    base_site,
    url,
)

TABLES = ("site_models", "pages", "elements", "flows", "flow_edges", "api_ops")
EMAIL_SAMPLE = "qa.crawler" + "@" + "example.com"


# -- helpers ----------------------------------------------------------------


def _api() -> Any:
    errors: list[str] = []
    for name in ("app.explorer.context_crawler", "app.explorer.crawler"):
        try:
            module = importlib.import_module(name)
        except ModuleNotFoundError as exc:
            errors.append(str(exc))
            continue
        if hasattr(module, "crawl_context_aware") and hasattr(module, "ContextCrawlConfig"):
            return module
    raise AssertionError(f"F-105 seam missing (crawl_context_aware/ContextCrawlConfig): {errors}")


def _config(entry_path: str = "/", project_id: str = "proj-1", **overrides: Any) -> Any:
    kwargs: dict[str, Any] = {
        "entry_url": url(entry_path),
        "project_id": project_id,
        "max_depth": 3,
        "max_pages": 50,
        "max_interactions_per_page": 10,
    }
    kwargs.update(overrides)
    return _api().ContextCrawlConfig(**kwargs)


def _crawl(
    port: Any,
    store: SiteModelStore,
    config: Any,
    *,
    enabled: bool = True,
    openapi: Any = None,
) -> Any:
    return _api().crawl_context_aware(port, store, config, enabled=enabled, openapi=openapi)


def _fresh_conn(
    tmp_path: Path,
    projects: tuple[str, ...] = ("proj-1",),
    name: str = "context.sqlite3",
) -> Any:
    conn = open_connection(tmp_path / name)
    initialize_schema(conn)
    assert migrate(conn) == SCHEMA_VERSION
    for project_id in projects:
        conn.execute(
            "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (project_id, project_id, "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
        )
    conn.commit()
    return conn


def _count(conn: Any, table: str) -> int:
    return int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])


def _counts(conn: Any) -> dict[str, int]:
    return {table: _count(conn, table) for table in TABLES}


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _typed(port: FakeContextPort, name: str) -> list[dict[str, Any]]:
    return [event for event in port.typed if event["name"] == name]


def _clicked(port: FakeContextPort, name: str) -> list[dict[str, Any]]:
    return [event for event in port.clicked if event["name"] == name]


def _element(rows: Any, page_path: str, name: str) -> Mapping[str, Any]:
    matches = [
        row
        for row in rows
        if row.get("page_url") == url(page_path) and row.get("name") == name
    ]
    assert matches, f"element {name!r} on {page_path} missing"
    return matches[0]


def _edges(rows: Any, from_path: str, to_path: str) -> list[Mapping[str, Any]]:
    return [
        row
        for row in rows
        if row.get("from_url") == url(from_path) and row.get("to_url") == url(to_path)
    ]


def _report(res: Any) -> dict[str, Any]:
    return dict(res.context_report)


def _package_dir(name: str) -> Path:
    module = importlib.import_module(name)
    return Path(getattr(module, "__file__")).resolve().parent


_PAGE_FIELDS = (
    "url",
    "canonical_url",
    "title",
    "depth",
    "state",
    "status_code",
    "content_hash",
    "duplicate_of",
    "parent_url",
    "l0_abstract",
    "l1_overview",
    "truncated_reason",
)
_ELEMENT_FIELDS = (
    "page_url",
    "ref",
    "ordinal",
    "role",
    "name",
    "name_source",
    "locators",
    "stable",
    "ambiguous",
    "review_flag",
    "required",
    "pattern",
    "maxlength",
    "input_type",
    "options",
)
_EDGE_FIELDS = ("flow_name", "from_url", "to_url", "trigger")
_API_FIELDS = (
    "method",
    "path_template",
    "statuses",
    "call_count",
    "request_schema",
    "response_schema",
    "source",
    "truncated",
)


def _pages(rows: Any) -> list[dict[str, Any]]:
    projected = [{key: row.get(key) for key in _PAGE_FIELDS} for row in rows]
    return sorted(projected, key=lambda row: (row["depth"] or 0, row["url"] or ""))


def _elements(rows: Any) -> list[dict[str, Any]]:
    projected = [{key: row.get(key) for key in _ELEMENT_FIELDS} for row in rows]
    return sorted(
        projected,
        key=lambda row: (
            row["page_url"] or "",
            row["ordinal"] if row["ordinal"] is not None else 0,
            row["role"] or "",
            row["name"] or "",
            row["ref"] or "",
        ),
    )


def _flow_edges(rows: Any) -> list[dict[str, Any]]:
    projected = []
    for row in rows:
        trigger = row.get("trigger")
        item = {}
        for key in _EDGE_FIELDS:
            if key == "trigger" and isinstance(trigger, Mapping):
                item[key] = dict(trigger)
            else:
                item[key] = row.get(key)
        projected.append(item)
    return sorted(
        projected,
        key=lambda row: (
            row["from_url"] or "",
            row["to_url"] or "",
            (row["trigger"] or {}).get("page_url") or "",
            (row["trigger"] or {}).get("role") or "",
            (row["trigger"] or {}).get("name") or "",
            row["flow_name"] or "",
        ),
    )


def _api_ops(rows: Any) -> list[dict[str, Any]]:
    projected = [{key: row.get(key) for key in _API_FIELDS} for row in rows]
    return sorted(projected, key=lambda row: (row["path_template"] or "", row["method"] or ""))


def _seeded_model(store: SiteModelStore) -> tuple[dict[str, Any], str]:
    """A static F-031 crawl enriched with context-only old facts on /stay."""
    probe = FakeContextPort(base_site())
    legacy = crawl(CrawlConfig(entry_url=url("/")), probe)
    seeded = {
        "project_id": "proj-1",
        "entry_url": url("/"),
        "pages": [row.as_payload() for row in legacy.rows],
        "elements": [
            {
                "page_url": url("/stay"),
                "ref": "[e9]",
                "ordinal": 0,
                "role": "textbox",
                "name": "Ô cũ",
                "name_source": "aria",
                "locators": [
                    {
                        "strategy": "role",
                        "value": "textbox[name='Ô cũ']",
                        "unique": True,
                        "stable": True,
                        "priority": 1,
                    }
                ],
                "stable": True,
                "ambiguous": False,
                "review_flag": False,
                "required": True,
                "pattern": None,
                "maxlength": 8,
                "input_type": "text",
                "options": None,
            },
            {
                "page_url": url("/stay"),
                "ref": "[e1]",
                "ordinal": 1,
                "role": "button",
                "name": "Lọc",
                "name_source": "aria",
                "locators": [
                    {
                        "strategy": "role",
                        "value": "button[name='Lọc']",
                        "unique": True,
                        "stable": True,
                        "priority": 1,
                    }
                ],
                "stable": True,
                "ambiguous": False,
                "review_flag": False,
                "required": False,
                "pattern": None,
                "maxlength": None,
                "input_type": None,
                "options": None,
            },
        ],
        "flows": [{"name": "flow-00", "entry_url": url("/stay")}],
        "flow_edges": [
            {
                "flow_name": "flow-00",
                "from_url": url("/stay"),
                "to_url": url("/form"),
                "trigger": {"page_url": url("/stay"), "role": "button", "name": "Lọc"},
            }
        ],
        "api_ops": [
            {
                "method": "DELETE",
                "path_template": "/api/legacy/{id}",
                "statuses": [204],
                "call_count": 2,
                "request_schema": None,
                "response_schema": None,
                "source": "har",
                "truncated": False,
            }
        ],
    }
    return seeded, store.save(seeded)


# -- AC-6: context reuse, merge, idempotency, site changes ------------------


def test_f105_ac6_seeded_context_merges_old_and_new_facts_and_reports_reuse(tmp_path):
    conn = _fresh_conn(tmp_path)
    store = SiteModelStore(conn)
    seeded, seed_hash = _seeded_model(store)
    row = conn.execute(
        "SELECT id, created_at FROM site_models WHERE site_hash = ?", (seed_hash,)
    ).fetchone()
    assert row is not None
    seed_id, seed_created = str(row[0]), str(row[1])

    port = FakeContextPort(base_site())
    res = _crawl(port, store, _config())

    assert res.save_error is None
    assert res.site_hash == seed_hash
    report = _report(res)
    assert report["reused"] > 0
    assert report["total"] >= report["reused"]

    payload = res.payload
    elements = payload["elements"]
    edges = payload["flow_edges"]
    ops = payload["api_ops"]

    # Old context-only facts survive the merge.
    old_element = _element(elements, "/stay", "Ô cũ")
    assert old_element["required"] is True and old_element["maxlength"] == 8
    assert [
        item for item in edges
        if item["from_url"] == url("/stay")
        and item["to_url"] == url("/form")
        and item["trigger"]["name"] == "Lọc"
    ]
    assert [
        item for item in ops
        if item["method"] == "DELETE" and item["path_template"] == "/api/legacy/{id}"
    ]

    # New facts discovered in this run are present too.
    order = _element(elements, "/form", "Mã đơn")
    assert order["pattern"] == r"^[A-Z]{2}-\d{4}$" and order["maxlength"] == 7
    assert _edges(edges, "/", "/form")
    assert _edges(edges, "/form", "/done")
    assert [
        item for item in ops
        if item["method"] == "GET" and item["path_template"] == "/api/orders/{id}"
    ]

    # replace=True kept the site_models row identity.
    loaded = store.load(seed_hash, project_id="proj-1")
    assert loaded["id"] == seed_id
    assert loaded["created_at"] == seed_created
    assert _count(conn, "site_models") == 1
    assert _count(conn, "api_ops") == len(ops)
    assert _count(conn, "flow_edges") == len(edges)

    # A second run on the same site is idempotent and refills nothing.
    before = _counts(conn)
    port2 = FakeContextPort(base_site())
    res2 = _crawl(port2, store, _config())
    assert res2.site_hash == res.site_hash
    assert res2.save_error is None
    assert _report(res2)["reused"] > 0
    assert port2.typed == []
    assert [
        event
        for event in port2.clicked
        if event["page"] in {url("/"), url("/form"), url("/stay"), url("/spa")}
    ] == []
    assert _canonical(res2.payload) == _canonical(payload)
    assert _counts(conn) == before


def test_f105_ac6_changed_site_adds_a_new_site_hash_and_keeps_the_old_row(tmp_path):
    conn = _fresh_conn(tmp_path)
    store = SiteModelStore(conn)
    first = _crawl(FakeContextPort(base_site()), store, _config())
    assert first.save_error is None
    first_id = str(
        conn.execute(
            "SELECT id FROM site_models WHERE site_hash = ?", (first.site_hash,)
        ).fetchone()[0]
    )
    old_pages = _count(conn, "pages")
    old_rows = _count(conn, "site_models")

    changed = base_site()
    changed["/form"]["content"] = "form-v2"
    second = _crawl(FakeContextPort(changed), store, _config())

    assert second.save_error is None
    assert second.site_hash != first.site_hash
    assert _count(conn, "site_models") == old_rows + 1
    old = store.load(first.site_hash, project_id="proj-1")
    assert old["id"] == first_id
    old_form = [page for page in old["pages"] if page["url"] == url("/form")][0]
    new_form = [page for page in second.payload["pages"] if page["url"] == url("/form")][0]
    assert old_form["content_hash"] != new_form["content_hash"]
    assert _count(conn, "pages") >= old_pages


def test_f105_ac6_context_is_scoped_to_the_project(tmp_path):
    conn = _fresh_conn(tmp_path, projects=("proj-1", "proj-2"))
    store = SiteModelStore(conn)
    other = _crawl(FakeContextPort(base_site()), store, _config(project_id="proj-2"))
    assert other.save_error is None

    port = FakeContextPort(base_site())
    mine = _crawl(port, store, _config(project_id="proj-1"))
    assert mine.save_error is None
    assert _report(mine)["reused"] == 0
    assert _typed(port, "Mã đơn"), "proj-1 must not reuse proj-2's context"
    rows = dict(
        conn.execute("SELECT project_id, COUNT(*) FROM site_models GROUP BY project_id").fetchall()
    )
    assert rows == {"proj-1": 1, "proj-2": 1}
    latest_1 = store.latest("proj-1")
    latest_2 = store.latest("proj-2")
    assert latest_1 is not None and latest_1["project_id"] == "proj-1"
    assert latest_2 is not None and latest_2["site_hash"] == other.site_hash


# -- AC-7: form constraints recorded, deterministic samples, hidden/password -


def test_f105_ac7_constraints_are_recorded_and_samples_respect_them(tmp_path):
    conn = _fresh_conn(tmp_path)
    store = SiteModelStore(conn)
    port = FakeContextPort(base_site())
    res = _crawl(port, store, _config())
    assert res.save_error is None
    elements = res.payload["elements"]

    order = _element(elements, "/form", "Mã đơn")
    assert (order["required"], order["pattern"], order["maxlength"], order["input_type"]) == (
        True,
        r"^[A-Z]{2}-\d{4}$",
        7,
        "text",
    )
    email = _element(elements, "/form", "Email")
    assert email["input_type"] == "email" and email["maxlength"] == 40
    assert email["required"] is True
    age = _element(elements, "/form", "Tuổi")
    assert age["input_type"] == "number" and age["maxlength"] == 3
    country = _element(elements, "/form", "Quốc gia")
    assert country["options"] == ["VN", "US", "JP"]
    note = _element(elements, "/form", "Ghi chú")
    assert note["required"] is False
    assert note["pattern"] is None and note["maxlength"] is None
    assert note["input_type"] is None and not note["options"]
    password = _element(elements, "/login", "Mật khẩu")
    assert password["input_type"] == "password" and password["required"] is True
    assert [row for row in elements if row["name"] == "Token ẩn"] == []

    typed_order = _typed(port, "Mã đơn")
    assert len(typed_order) == 1
    value = typed_order[0]["text"]
    assert re.fullmatch(r"^[A-Z]{2}-\d{4}$", value) and len(value) <= 7
    email_text = _typed(port, "Email")[0]["text"]
    assert email_text == EMAIL_SAMPLE
    email_local, email_at, email_domain = email_text.partition("@")
    assert email_at == "@" and email_local and "." in email_domain
    assert len(email_text) <= email["maxlength"]
    assert _typed(port, "Tuổi")[0]["text"] == "1"
    assert _typed(port, "Quốc gia")[0]["text"] == "VN"
    assert _typed(port, "Ghi chú")[0]["text"] == "sample"
    assert _typed(port, "Token ẩn") == []
    assert _typed(port, "Mật khẩu") == []


def test_f105_ac7_sample_value_is_pure_deterministic_and_constraint_driven():
    module = _api()
    sample_value = getattr(module, "sample_value", None)
    assert callable(sample_value), "sample_value(element) helper is missing"

    patterned = {
        "role": "textbox",
        "name": "Mã",
        "required": True,
        "pattern": r"^[A-Z]{2}-\d{4}$",
        "maxlength": 7,
        "input_type": "text",
        "options": None,
    }
    first = sample_value(patterned)
    assert isinstance(first, str) and re.fullmatch(patterned["pattern"], first)
    assert len(first) <= 7
    assert sample_value(patterned) == first

    trimmed = {
        "role": "textbox",
        "name": "Biển",
        "required": True,
        "pattern": "^[A-Za-z]+$",
        "maxlength": 5,
        "input_type": "text",
        "options": None,
    }
    trimmed_value = sample_value(trimmed)
    assert isinstance(trimmed_value, str) and len(trimmed_value) <= 5
    assert re.fullmatch(trimmed["pattern"], trimmed_value)

    assert sample_value({"options": ["VN", "US", "JP"]}) == "VN"
    expectations = {
        "email": EMAIL_SAMPLE,
        "number": "1",
        "date": "2026-01-01",
        "url": "https://example.com/",
        "tel": "0123456789",
    }
    for input_type, expected in expectations.items():
        element = {
            "role": "textbox",
            "name": "x",
            "required": False,
            "pattern": None,
            "maxlength": None,
            "input_type": input_type,
            "options": None,
        }
        sampled_value = sample_value(element)
        assert isinstance(sampled_value, str)
        assert sampled_value == expected
        if input_type == "email":
            sample_local, sample_at, sample_domain = sampled_value.partition("@")
            assert sample_at == "@" and sample_local and "." in sample_domain
    assert (
        sample_value(
            {
                "role": "textbox",
                "name": "x",
                "required": False,
                "pattern": None,
                "maxlength": None,
                "input_type": None,
                "options": None,
            }
        )
        == "sample"
    )
    impossible = {
        "role": "textbox",
        "name": "Mã lạ",
        "required": True,
        "pattern": "^[A-Z]{5}$",
        "maxlength": 2,
        "input_type": "text",
        "options": None,
    }
    try:
        sampled = sample_value(impossible)
    except (ValueError, LookupError):
        sampled = None
    assert not sampled, "an unsatisfiable pattern+maxlength pair must not produce a sample"


# -- AC-8: edges only on URL change (full load and SPA) ---------------------


def test_f105_ac8_edges_follow_url_change_full_load_spa_and_no_change(tmp_path):
    conn = _fresh_conn(tmp_path)
    store = SiteModelStore(conn)
    res = _crawl(FakeContextPort(base_site()), store, _config())
    assert res.save_error is None
    edges = res.payload["flow_edges"]
    elements = res.payload["elements"]

    full = _edges(edges, "/", "/form")
    assert full and full[0]["trigger"] == {
        "page_url": url("/"),
        "role": "link",
        "name": "Mở form",
    }
    submit = _edges(edges, "/form", "/done")
    assert submit and submit[0]["trigger"]["name"] == "Gửi đơn"
    spa = _edges(edges, "/spa", "/spa/step2")
    assert spa and spa[0]["trigger"]["name"] == "Sang bước 2"
    assert _edges(edges, "/stay", "/"), "same-origin link from /stay must record an edge"

    # Unchanged-URL action produces no edge.
    assert not [edge for edge in edges if edge["trigger"].get("name") == "Lọc"]
    assert not [edge for edge in edges if edge["from_url"] == edge["to_url"]]

    # Every edge trigger resolves to a captured element on its from_url.
    for edge in edges:
        trigger = edge["trigger"]
        matches = [
            row
            for row in elements
            if row["page_url"] == trigger["page_url"]
            and row["role"] == trigger["role"]
            and row["name"] == trigger["name"]
        ]
        assert matches, f"edge trigger does not resolve: {edge}"


# -- AC-9: HTTP errors kept, static resources ignored, OpenAPI matched -------


def test_f105_ac9_api_ops_keep_http_errors_drop_static_and_match_openapi(tmp_path):
    conn = _fresh_conn(tmp_path)
    store = SiteModelStore(conn)
    openapi = {
        "paths": {
            "/api/orders/{id}": {
                "get": {
                    "responses": {
                        "200": {
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"id": {"type": "integer"}},
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    res = _crawl(FakeContextPort(base_site()), store, _config(), openapi=openapi)
    assert res.save_error is None
    ops = {row["path_template"]: row for row in res.payload["api_ops"]}

    orders = ops.get("/api/orders/{id}")
    assert orders is not None
    assert orders["method"] == "GET" and orders["call_count"] == 3
    assert orders["statuses"] == [200]
    assert orders["source"] == "merged"
    assert isinstance(orders["response_schema"], Mapping)
    assert "properties" in json.dumps(orders["response_schema"])

    post = ops.get("/api/orders")
    assert post is not None
    assert post["method"] == "POST" and post["call_count"] == 2
    assert sorted(post["statuses"]) == [400, 500]

    dumped = json.dumps(res.payload["api_ops"], ensure_ascii=False)
    for static_suffix in (
        "/img/banner.png",
        "/css/theme.css",
        "/fonts/inter.woff2",
        "/img/logo.png",
        "/css/app.css",
    ):
        assert static_suffix not in dumped

    pages = {page["url"]: page for page in res.payload["pages"]}
    assert pages[url("/server-error")]["state"] == "error"
    assert pages[url("/server-error")]["status_code"] == 500
    assert pages[url("/missing")]["state"] == "error"
    assert pages[url("/missing")]["status_code"] == 404


# -- AC-10: round trip through SiteModelStore -> coverage -> generate_all ----


def test_f105_ac10_store_round_trip_coverage_and_generation_handoff(tmp_path):
    from app.generator.coverage import api_item_id, edge_item_id, field_rule_ids

    conn = _fresh_conn(tmp_path)
    store = SiteModelStore(conn)
    artifacts = tmp_path / "artifacts"
    port = FakeContextPort(base_site())
    res = _crawl(port, store, _config(artifact_root=artifacts))
    assert res.save_error is None
    assert isinstance(res.site_hash, str) and len(res.site_hash) == 64
    assert res.coverage is not None
    assert res.generation is not None

    loaded = store.load(res.site_hash, project_id="proj-1")
    payload = res.payload
    assert _pages(loaded["pages"]) == _pages(payload["pages"])
    assert _elements(loaded["elements"]) == _elements(payload["elements"])
    assert _flow_edges(loaded["flow_edges"]) == _flow_edges(payload["flow_edges"])
    assert _api_ops(loaded["api_ops"]) == _api_ops(payload["api_ops"])
    round_order = _element(loaded["elements"], "/form", "Mã đơn")
    assert round_order["pattern"] == r"^[A-Z]{2}-\d{4}$"
    assert round_order["maxlength"] == 7 and round_order["required"] is True

    expected: set[tuple[str, str]] = set()
    for element in payload["elements"]:
        for item_id in field_rule_ids(element):
            expected.add(("field_rule", item_id))
    for flow in payload["flows"]:
        expected.add(("flow_rule", flow["name"]))
    for edge in payload["flow_edges"]:
        expected.add(("edge", edge_item_id(edge)))
    for op in payload["api_ops"]:
        expected.add(("api_op", api_item_id(op)))

    kinds = {row.kind for row in res.coverage.rows}
    assert kinds >= {"field_rule", "flow_rule", "edge", "api_op"}
    assert {row.row_key for row in res.coverage.rows} == expected
    assert res.coverage.duplicate_targets_dropped == 0
    assert res.coverage.missing() == []

    generated_keys = {row.row_key for row in res.generation.coverage.rows}
    assert generated_keys == expected
    assert res.generation.coverage.duplicate_targets_dropped == 0
    edge_rows = [row for row in res.generation.coverage.rows if row.kind == "edge"]
    assert edge_rows
    for row in edge_rows:
        assert row.reason != "element_missing", row

    assert res.generation.project_id == "proj-1"
    assert res.generation.site_hash == res.site_hash
    written = list(res.generation.written)
    assert any(item.endswith(".feature") for item in written), written
    assert any(item.endswith("case_set.json") for item in written), written
    assert any(item.lower().endswith(".py") and "api" in item.lower() for item in written), written
    assert any(item.endswith(".py") for item in written), written
    assert (artifacts / "coverage.json").is_file()
    assert list(artifacts.rglob("*.feature"))
    assert list(artifacts.rglob("case_set.json"))

    # The generator package itself was not taught about the context crawler.
    generator_dir = _package_dir("app.generator")
    for path in sorted(generator_dir.glob("*.py")):
        text = path.read_text(encoding="utf-8")
        assert "context_aware" not in text and "crawl_context_aware" not in text, path


# -- AC-11: errors, budget, ambiguous/invalid forms, rollback ----------------


def test_f105_ac11_action_timeout_and_500_are_isolated(tmp_path):
    conn = _fresh_conn(tmp_path)
    store = SiteModelStore(conn)
    port = FakeContextPort(
        base_site(),
        raise_on={
            ("type", "Ghi chú"): TimeoutError("type timed out"),
            ("click", "Gửi đơn"): TimeoutError("click timed out"),
        },
    )
    res = _crawl(port, store, _config())
    assert res.save_error is None
    assert res.site_hash is not None
    elements = res.payload["elements"]
    assert _element(elements, "/form", "Ghi chú")["review_flag"] is True
    assert _element(elements, "/form", "Gửi đơn")["review_flag"] is True

    assert _typed(port, "Mã đơn") and _typed(port, "Email")
    assert _clicked(port, "Gửi lỗi"), "later triggers on the page must still run"
    pages = {page["url"]: page for page in res.payload["pages"]}
    assert pages[url("/server-error")]["state"] == "error"
    assert pages[url("/server-error")]["status_code"] == 500
    assert not _edges(res.payload["flow_edges"], "/form", "/done")


def test_f105_ac11_network_failure_is_non_fatal(tmp_path):
    conn = _fresh_conn(tmp_path)
    store = SiteModelStore(conn)
    port = FakeContextPort(base_site(), network_raises=True)
    res = _crawl(port, store, _config())
    assert res.save_error is None
    assert res.site_hash is not None
    assert res.payload["api_ops"] == []
    assert _typed(port, "Mã đơn")
    assert _edges(res.payload["flow_edges"], "/", "/form")


def test_f105_ac11_store_failure_is_reported_and_replace_rolls_back(tmp_path):
    conn = _fresh_conn(tmp_path)
    store = SiteModelStore(conn)
    original_save = store.save

    def failing_save(*args: Any, **kwargs: Any) -> str:
        raise RuntimeError("disk save failed")

    store.save = failing_save  # type: ignore[method-assign]
    res = _crawl(FakeContextPort(base_site()), store, _config())
    assert res.save_error and "disk save failed" in res.save_error
    assert res.site_hash is None
    assert res.payload is not None
    assert all(_count(conn, table) == 0 for table in TABLES)
    store.save = original_save  # type: ignore[method-assign]

    good = {
        "project_id": "proj-1",
        "entry_url": url("/"),
        "site_hash": "fixed-hash",
        "pages": [
            {
                "url": url("/"),
                "canonical_url": url("/"),
                "title": "Home",
                "depth": 0,
                "state": "ok",
                "status_code": 200,
                "content_hash": "h0",
            }
        ],
        "elements": [],
        "flows": [],
        "flow_edges": [],
        "api_ops": [],
    }
    assert store.save(good) == "fixed-hash"
    row = conn.execute(
        "SELECT id, created_at FROM site_models WHERE site_hash = ?", ("fixed-hash",)
    ).fetchone()
    before = _counts(conn)
    bad = copy.deepcopy(good)
    bad["pages"] = [dict(good["pages"][0], title="Đổi")]
    bad["elements"] = [
        {
            "page_url": url("/unknown-page"),
            "ref": "[e1]",
            "ordinal": 0,
            "role": "textbox",
            "name": "Lạc",
            "name_source": "aria",
            "locators": [],
            "stable": True,
            "ambiguous": False,
            "review_flag": False,
            "required": False,
            "pattern": None,
            "maxlength": None,
            "input_type": None,
            "options": None,
        }
    ]
    try:
        store.save(bad, replace=True)
    except Exception:
        pass
    else:
        raise AssertionError("replace=True must surface an invalid child instead of saving it")
    assert _counts(conn) == before, "failed replace must roll back every table"
    after = conn.execute(
        "SELECT id, created_at FROM site_models WHERE site_hash = ?", ("fixed-hash",)
    ).fetchone()
    assert tuple(after) == tuple(row)

    # replace=False keeps F-035 idempotent behavior (no growth, no overwrite).
    other = copy.deepcopy(good)
    other["pages"] = [dict(good["pages"][0], title="Khác")]
    assert store.save(other) == "fixed-hash"
    assert _counts(conn) == before
    assert store.load("fixed-hash", project_id="proj-1")["pages"][0]["title"] == "Home"

    # replace=True replaces children and keeps the row identity.
    updated = copy.deepcopy(good)
    updated["pages"] = [dict(good["pages"][0], title="Mới")]
    assert store.save(updated, replace=True) == "fixed-hash"
    row_after = conn.execute(
        "SELECT id, created_at FROM site_models WHERE site_hash = ?", ("fixed-hash",)
    ).fetchone()
    assert tuple(row_after) == tuple(row)
    assert store.load("fixed-hash", project_id="proj-1")["pages"][0]["title"] == "Mới"


def test_f105_ac11_budget_cap_ambiguous_and_invalid_fields_are_handled(tmp_path):
    conn = _fresh_conn(tmp_path)
    store = SiteModelStore(conn)
    port = FakeContextPort(base_site())
    res = _crawl(port, store, _config(max_interactions_per_page=2))
    assert res.save_error is None
    assert res.truncated_reason == "max_interactions limit reached"
    form_typed = [event for event in port.typed if event["page"] == url("/form")]
    assert len(form_typed) == 2
    assert [event["name"] for event in form_typed] == ["Mã đơn", "Email"]
    assert [event for event in port.clicked if event["page"] == url("/form")] == []

    conn2 = _fresh_conn(tmp_path, name="cap.sqlite3")
    store2 = SiteModelStore(conn2)
    cap = _crawl(FakeContextPort(base_site()), store2, _config(max_pages=1))
    assert cap.save_error is None
    assert len(cap.payload["pages"]) == 1
    assert cap.truncated_reason

    conn3 = _fresh_conn(tmp_path, name="skip.sqlite3")
    store3 = SiteModelStore(conn3)
    port3 = FakeContextPort(base_site())
    full = _crawl(port3, store3, _config())
    assert full.save_error is None
    ambiguous = [
        row
        for row in full.payload["elements"]
        if row["page_url"] == url("/ambig") and row["name"] == "Mã giảm giá"
    ]
    assert len(ambiguous) == 2
    assert all(row["ambiguous"] and row["review_flag"] for row in ambiguous)
    assert _typed(port3, "Mã giảm giá") == []
    invalid = _element(full.payload["elements"], "/invalid", "Mã lạ")
    assert invalid["review_flag"] is True
    assert _typed(port3, "Mã lạ") == []
    assert _edges(full.payload["flow_edges"], "/", "/form")


# -- AC-12: opt-in default off, legacy unchanged, no schema/dependency drift -


def test_f105_ac12_flag_off_keeps_legacy_behavior_and_settings_default_false(tmp_path):
    from app.api.server import SHIPPED_SETTING_KEYS
    from app.settings import registry

    shipped = {spec.key: spec for spec in SHIPPED_SETTING_KEYS}
    enabled = shipped.get("explorer.context_aware.enabled")
    assert enabled is not None, "explorer.context_aware.enabled must ship in SHIPPED_SETTING_KEYS"
    assert enabled.type == "bool" and enabled.default is False
    limit = shipped.get("explorer.context_aware.max_interactions_per_page")
    assert limit is not None
    assert limit.type == "int" and limit.default == 20 and limit.minimum == 0
    assert registry.DEFAULT_SETTING_KEYS == ()
    assert hasattr(registry, "EXPLORER_SETTING_KEYS")
    assert {spec.key for spec in registry.EXPLORER_SETTING_KEYS} == {
        "explorer.context_aware.enabled",
        "explorer.context_aware.max_interactions_per_page",
    }

    module = _api()
    defaults = module.ContextCrawlConfig(entry_url=url("/"), project_id="proj-1")
    assert (defaults.max_depth, defaults.max_pages, defaults.timeout_ms) == (3, 100, 30_000)
    assert defaults.max_interactions_per_page == 20
    assert defaults.include_iframes is False and defaults.same_origin is True
    assert defaults.artifact_root is None

    conn = _fresh_conn(tmp_path, name="off.sqlite3")
    store = SiteModelStore(conn)
    port = FakeContextPort(base_site())
    offline = _crawl(port, store, _config(), enabled=False)
    assert offline.payload is None and offline.site_hash is None
    assert offline.coverage is None and offline.generation is None
    assert offline.legacy is not None
    assert port.typed == [] and port.clicked == [] and port.network_calls == 0
    assert all(_count(conn, table) == 0 for table in TABLES)
    direct = crawl(CrawlConfig(entry_url=url("/")), FakeContextPort(base_site()))
    assert [row.as_payload() for row in offline.legacy.rows] == [
        row.as_payload() for row in direct.rows
    ]
    assert offline.legacy.truncated_reason == direct.truncated_reason


def test_f105_ac12_no_new_migration_dependency_or_route(tmp_path):
    from app.api.server import create_app
    from app.storage import migrations

    ddl = migrations._SITE_MODEL_V2
    creates = [
        statement.strip()
        for statement in ddl
        if statement.strip().upper().startswith("CREATE TABLE")
    ]
    names = []
    for statement in creates:
        found = re.search(r"CREATE TABLE\s+(\w+)", statement, re.I)
        assert found is not None, statement
        names.append(found.group(1))
    names.sort()
    assert names == ["api_ops", "elements", "flow_edges", "flows", "pages", "site_models"]
    assert set(migrations._LADDER) == set(range(1, migrations.SCHEMA_VERSION + 1))
    assert migrations._LADDER[2] is migrations._v2_site_model

    conn = open_connection(tmp_path / "schema.sqlite3")
    initialize_schema(conn)
    migrate(conn)
    tables = {
        row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    }
    assert {"site_models", "pages", "elements", "flows", "flow_edges", "api_ops"} <= tables

    explorer_dir = _package_dir("app.explorer")
    for path in sorted(explorer_dir.glob("*.py")):
        upper = path.read_text(encoding="utf-8").upper()
        assert "CREATE TABLE" not in upper and "ALTER TABLE" not in upper
        assert "DROP TABLE" not in upper and "_LADDER" not in upper

    manifest = _package_dir("app").parent / "pyproject.toml"
    declared = tomllib.loads(manifest.read_text(encoding="utf-8"))
    assert declared["project"]["dependencies"] == [
        "pydantic>=2.7,<3",
        "fastapi>=0.115,<1",
        "uvicorn[standard]>=0.30,<1",
    ]

    routes = create_app().openapi()["paths"]
    assert not [route for route in routes if "context" in route.lower() or "crawl" in route.lower()]


# -- AC-13: determinism, no LLM, no secrets, guards ---------------------------


def test_f105_ac13_two_runs_are_deterministic_and_the_crawl_imports_no_llm(tmp_path):
    outputs = []
    for name in ("det-a.sqlite3", "det-b.sqlite3"):
        conn = _fresh_conn(tmp_path, name=name)
        store = SiteModelStore(conn)
        before_llm = {key for key in sys.modules if key.startswith("app.llm")}
        res = _crawl(FakeContextPort(base_site()), store, _config())
        after_llm = {key for key in sys.modules if key.startswith("app.llm")}
        assert after_llm == before_llm, "crawl imported an LLM module"
        assert res.save_error is None
        outputs.append((_canonical(res.payload), res.site_hash))
    assert outputs[0][0] == outputs[1][0]
    assert outputs[0][1] == outputs[1][1]

    forbidden = ("app.llm", "openai", "anthropic")
    explorer_dir = _package_dir("app.explorer")
    for path in sorted(explorer_dir.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                assert not any(
                    node.module == root or node.module.startswith(root + ".")
                    for root in forbidden
                ), path
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    assert not any(
                        alias.name == root or alias.name.startswith(root + ".")
                        for root in forbidden
                    ), path


def test_f105_ac13_password_hidden_captcha_cross_origin_and_secrets_are_guarded(tmp_path):
    conn = _fresh_conn(tmp_path)
    store = SiteModelStore(conn)
    port = FakeContextPort(base_site())
    res = _crawl(port, store, _config())
    assert res.save_error is None

    assert _typed(port, "Mật khẩu") == []
    assert _typed(port, "Token ẩn") == []
    assert _clicked(port, "Đăng nhập") == []
    assert _clicked(port, "Xác minh captcha") == []
    assert not [row for row in res.payload["elements"] if row["name"] == "Token ẩn"]

    # Cross-origin result: no edge, crawler restores the page it came from.
    external = "https://external.example"
    assert all(edge["to_url"].startswith(ORIGIN) for edge in res.payload["flow_edges"])
    assert external not in json.dumps(res.payload, ensure_ascii=False)
    out_click_index = next(
        index
        for index, (kind, value) in enumerate(port.trace)
        if kind == "click" and value == f"{url('/out')}#button:Ra ngoài"
    )
    restored = [
        value
        for kind, value in port.trace[out_click_index + 1:]
        if kind == "navigate" and value == url("/out")
    ]
    assert restored, "crawler must navigate back after a refused cross-origin action"
    assert port.navigations
    assert all(value.startswith(ORIGIN) for value in port.navigations)

    # No secret or credential-shaped value was ever typed.
    sent = [event["text"] for event in port.typed]
    assert EMAIL_SAMPLE in sent
    for value in sent:
        lowered = value.lower()
        for marker in ("password", "bearer", "sk-", "ghp_", "secret", "token"):
            assert marker not in lowered, value
