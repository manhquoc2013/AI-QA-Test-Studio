"""F-057 acceptance oracle — provider records over the M-015 settings store.

Wave-1 red oracle for M-016/F-057 (F-057-AC-1..AC-7) plus the TM-1 mount gate for
every ``/models`` route. Each check drives the real ASGI app through ``TestClient``
and then reads the database the app wrote, so a critical claim has two oracles:
the HTTP answer and the persisted row / audit count.

Contracts pinned here (the test is the oracle; a change is a contract change):

* ``app.models.registry.MODEL_SETTING_KEYS`` — the two ``SettingKey`` records for
  ``models.providers`` (type ``list``) and ``models.bindings`` (type ``object``),
  passed to ``create_app(settings_keys=...)``.
* ``GET/PUT/DELETE /models/providers[/{id}]`` with ``if_revision``; 200 carries
  ``revision``; refusals are 422 with a wire ``code``; a stale write is 409 with
  ``current_revision``.
* A provider record: ``id, kind, name, base_url, model, secret_ref, timeout,
  retry, headers, enabled``.
"""
from __future__ import annotations

import hashlib
import importlib
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.storage import open_connection

#: Derived, not spelled: the fixture value is a bearer credential for the
#: loopback endpoint, never a real one.
BEARER = "qa-oracle-" + hashlib.md5(b"m016-oracle").hexdigest()[:6]
ENV_REF = "env://QA_STUDIO_MODEL"
RAW_SECRET = "s" + "k-qaoracle-6e1f0c2a"

PROVIDER_KEYS = ("models.providers", "models.bindings")
KINDS = ("openai", "anthropic", "google", "azure", "openrouter", "ollama", "custom")


# -- seams -------------------------------------------------------------------


def _module(name: str) -> Any:
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        pytest.fail(f"missing implementation seam {name} ({exc})", pytrace=False)


def setting_keys() -> list[Any]:
    module = _module("app.models.registry")
    keys = getattr(module, "MODEL_SETTING_KEYS", None)
    if keys is None:
        pytest.fail("app.models.registry must export MODEL_SETTING_KEYS", pytrace=False)
    return list(keys)


def make_app(tmp_path: Any, *, token: str | None = None) -> tuple[Any, Any, Any]:
    from app.api.server import create_app

    conn = open_connection(tmp_path / "models.sqlite")
    try:
        app = create_app(connection=conn, settings_keys=setting_keys(), token=token)
    except TypeError as exc:
        pytest.fail(f"create_app refuses the M-016 wiring ({exc})", pytrace=False)
    _PROV_REV["n"] = 0  # CAS cursor: one models.providers revision stream per app
    return app, conn, TestClient(app)


def provider(**over: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "kind": "openai",
        "name": "Oracle provider",
        "base_url": "https://api.example.com/v1",
        "model": "gpt-4o-mini",
        "secret_ref": ENV_REF,
        "timeout": 60,
        "retry": 0,
        "headers": {},
        "enabled": True,
    }
    body.update(over)
    return body


def code_of(response: Any) -> str | None:
    """The wire code of a refusal (FastAPI ``detail`` object or flat body)."""
    try:
        body = response.json()
    except ValueError:
        return None
    detail = body.get("detail") if isinstance(body, dict) else None
    if isinstance(detail, dict):
        return detail.get("code")
    if isinstance(body, dict):
        return body.get("code")
    return None


def rows(conn: Any, table: str) -> int:
    return conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]


def audit_rows(conn: Any) -> int:
    return rows(conn, "app_settings_audit")


def stored_value(conn: Any, key: str = "models.providers") -> Any:
    import json

    row = conn.execute(
        "SELECT value_json FROM app_settings WHERE key = ? ORDER BY revision DESC LIMIT 1",
        (key,),
    ).fetchone()
    return None if row is None else json.loads(row[0])


#: the ``models.providers`` key revision this app has reached (CAS cursor)
_PROV_REV = {"n": 0}


def put(client: Any, provider_id: str, body: dict[str, Any]) -> Any:
    """PUT one provider, carrying the revision the previous accepted write returned.

    ``if_revision`` in ``body`` wins when a test wants a deliberate stale write;
    otherwise the cursor supplies the current revision, so a 409 in these tests is
    always the test's own intent and never an accident of sequencing.
    """
    payload = dict(body)
    payload["if_revision"] = payload.pop("if_revision", _PROV_REV["n"])
    response = client.put(f"/models/providers/{provider_id}", json=payload)
    if response.status_code == 200:
        _PROV_REV["n"] = response.json()["revision"]
    return response


# -- F-057-AC-1 --------------------------------------------------------------


def test_the_models_keys_are_declared_once_with_the_spec_types(tmp_path: Any) -> None:
    app, conn, client = make_app(tmp_path)
    schema = client.get("/settings/schema")
    assert schema.status_code == 200, schema.text
    items = schema.json()["items"]
    by_key: dict[str, Any] = {}
    for item in items:
        by_key.setdefault(item["key"], []).append(item)
    assert set(PROVIDER_KEYS) <= set(by_key)
    for key in PROVIDER_KEYS:
        assert len(by_key[key]) == 1, f"{key} is served more than once"
    providers = by_key["models.providers"][0]
    assert providers["type"] == "list"
    assert providers["secret"] is False
    assert providers["allowed_scopes"] == ["global", "workspace", "project"]
    assert by_key["models.bindings"][0]["type"] == "object"
    assert app.state.connection is conn


# -- F-057-AC-2 --------------------------------------------------------------


@pytest.mark.parametrize(
    ("base_url", "expected"),
    [
        ("https://api.example.com/v1", 200),
        ("http://localhost:11434/v1", 200),
        ("http://127.0.0.1:11434/v1", 200),
        ("http://[::1]:11434/v1", 200),
        ("http://gateway.local/v1", 200),
        ("http://api.example.com/v1", 422),  # http off-box
        ("https://user:pw@api.example.com/v1", 422),  # userinfo
        ("https://api.example.com/v1?key=1", 422),  # query
        ("https://api.example.com/v1#frag", 422),  # fragment
        ("https://api.example.com", 422),  # no API path
        ("https://api.example.com/", 422),  # empty path is not an API path
    ],
)
def test_base_url_boundary_matrix(tmp_path: Any, base_url: str, expected: int) -> None:
    _, conn, client = make_app(tmp_path)
    before = rows(conn, "app_settings")
    response = put(client, "p1", provider(base_url=base_url))
    assert response.status_code == expected, response.text
    if expected == 200:
        assert response.json()["revision"] >= 1
        assert stored_value(conn)[0]["base_url"] == base_url
    else:
        assert code_of(response) == "invalid_base_url"
        assert rows(conn, "app_settings") == before
        assert stored_value(conn) is None
        assert audit_rows(conn) == 0


# -- F-057-AC-3 --------------------------------------------------------------


def test_a_credential_in_the_url_is_refused_without_echoing_it(tmp_path: Any) -> None:
    _, conn, client = make_app(tmp_path)
    secret_url = f"https://oracle:{RAW_SECRET}@api.example.com/v1"
    response = put(client, "p1", provider(base_url=secret_url))
    assert response.status_code == 422, response.text
    assert code_of(response) == "invalid_base_url"
    assert RAW_SECRET not in response.text
    assert stored_value(conn) is None
    assert audit_rows(conn) == 0


# -- F-057-AC-4 --------------------------------------------------------------


def test_only_allowlisted_headers_are_stored_and_authorization_is_refused(tmp_path: Any) -> None:
    _, conn, client = make_app(tmp_path)
    ok = put(client, "p1", provider(headers={"x-tenant": "acme"}))
    assert ok.status_code == 200, ok.text
    assert stored_value(conn)[0]["headers"] == {"x-tenant": "acme"}

    for bad in (
        {"authorization": "Bearer x"},
        {"host": "evil.example.com"},
        {"content-length": "10"},
        {"x-evil": "1"},
    ):
        before_rows = rows(conn, "app_settings")
        before_audit = audit_rows(conn)
        response = put(client, "p2", provider(headers=bad))
        assert response.status_code == 422, (bad, response.text)
        assert code_of(response) == "header_not_allowed", bad
        assert rows(conn, "app_settings") == before_rows
        assert audit_rows(conn) == before_audit

    literal = put(
        client, "p3", provider(headers={"x-tenant": "Bearer " + RAW_SECRET})
    )
    assert literal.status_code == 422, literal.text
    assert RAW_SECRET not in literal.text
    # `models` joined the closed shape when one provider learned to carry several
    # model ids; `model` stays as the default (first) spelling.
    assert stored_value(conn)[0].keys() == {"id", "kind", "name", "base_url", "model",
                                            "models", "secret_ref", "secret_hint", "timeout",
                                            "retry", "headers", "enabled"}


# -- F-057-AC-5 --------------------------------------------------------------


def test_kind_timeout_retry_enabled_and_unknown_field_boundaries(tmp_path: Any) -> None:
    _, conn, client = make_app(tmp_path)
    for kind in KINDS:
        assert put(client, f"k-{kind}", provider(kind=kind)).status_code == 200, kind
    assert put(client, "k-bad", provider(kind="cohere")).status_code == 422
    assert code_of(put(client, "k-bad2", provider(kind="cohere"))) in {
        "invalid_kind",
        "enum_violation",
        "invalid_type",
    }

    for timeout, expected in ((0, 422), (1, 200), (120, 200), (121, 422)):
        assert put(client, f"t-{timeout}", provider(timeout=timeout)).status_code == expected, timeout
    for retry, expected in ((0, 200), (3, 200), (4, 422), (-1, 422)):
        assert put(client, f"r-{retry}", provider(retry=retry)).status_code == expected, retry

    assert put(client, "bad-bool", provider(enabled="true")).status_code == 422
    unknown = put(client, "unknown-field", provider(model_registry="x"))
    assert unknown.status_code == 422
    assert code_of(unknown) == "unknown_field"

    dup = put(client, "k-openai", provider(kind="azure"))
    assert dup.status_code == 200  # same id, next revision: an upsert, not a duplicate
    stored = stored_value(conn)
    ids = [record["id"] for record in stored]
    assert len(ids) == len(set(ids)), ids


# -- F-057-AC-6 --------------------------------------------------------------


def test_a_disabled_provider_cannot_be_bound_or_resolved(tmp_path: Any) -> None:
    _, conn, client = make_app(tmp_path)
    assert put(client, "off", provider(enabled=False)).status_code == 200
    assert stored_value(conn)[-1]["enabled"] is False

    binding = {
        "bindings": {
            "analyzer": {
                "provider_id": "off",
                "model": "gpt-4o-mini",
                "max_tokens": 1024,
                "fallback": None,
            }
        },
        "if_revision": 0,
    }
    response = client.put("/models/bindings", json=binding)
    assert response.status_code == 422, response.text
    assert code_of(response) == "provider_disabled"

    from app.llm.factory import LLMFactory

    factory = LLMFactory(client.app.state.settings)
    with pytest.raises(Exception) as raised:  # typed: ModelNotConfigured
        factory.runtime_for("analyzer")
    assert "analyzer" in str(raised.value)


# -- F-057-AC-7 --------------------------------------------------------------


def test_a_stale_provider_write_is_409_and_leaves_no_row_or_audit(tmp_path: Any) -> None:
    _, conn, client = make_app(tmp_path)
    first = put(client, "p1", provider())
    assert first.status_code == 200
    revision = first.json()["revision"]
    value = stored_value(conn)
    audit_before = audit_rows(conn)

    stale = put(client, "p1", provider(name="stale", if_revision=revision - 1))
    assert stale.status_code == 409, stale.text
    assert stale.json()["detail"]["current_revision"] == revision
    assert stored_value(conn) == value
    assert audit_rows(conn) == audit_before

    ok = put(client, "p1", provider(name="fresh", if_revision=revision))
    assert ok.status_code == 200
    assert stored_value(conn)[0]["name"] == "fresh"
    assert audit_rows(conn) == audit_before + 1

    missing = client.delete("/models/providers/does-not-exist?if_revision=0")
    assert missing.status_code == 404


# -- TM-1 (BR-F056-7 equivalent for /models) --------------------------------


def test_every_models_route_is_401_before_any_statement(tmp_path: Any) -> None:
    app, conn, client = make_app(tmp_path, token=BEARER)
    statements: list[str] = []
    conn.set_trace_callback(statements.append)

    routes = [
        ("get", "/models/providers"),
        ("put", "/models/providers/p1"),
        ("delete", "/models/providers/p1"),
        ("post", "/models/providers/p1/test"),
        ("get", "/models/bindings"),
        ("put", "/models/bindings"),
    ]
    for verb, path in routes:
        for headers in ({}, {"Authorization": "Bearer wrong"},
                        {"Authorization": f"Bearer {BEARER}"}):
            statements.clear()
            call = getattr(client, verb)
            kwargs: dict[str, Any] = {"headers": headers}
            if verb in {"put", "post"}:
                kwargs["json"] = provider() if "providers/p1" in path else {"bindings": {}, "if_revision": 0}
            response = call(path, **kwargs)
            if headers.get("Authorization") == f"Bearer {BEARER}":
                assert response.status_code != 401, (verb, path, response.text)
            else:
                assert response.status_code == 401, (verb, path, headers, response.text)
                assert response.headers.get("www-authenticate") == "Bearer"
                assert statements == [], (verb, path, statements[:3])
    conn.set_trace_callback(None)


# -- TM-2: a header value is a ref or a mask-clean literal, never a credential --


def test_tm2_a_bare_credential_shaped_header_value_is_422_with_zero_rows(
    tmp_path: Any,
) -> None:
    import json

    from app.security.secrets import scan_db

    _, conn, client = make_app(tmp_path)
    shaped = [
        "Bearer " + BEARER,
        "sk-" + hashlib.md5(b"m016-tm2").hexdigest()[:20],
        "abcdef0123456789abcdef0123456789",  # 32 hex characters: the shape rule
    ]
    codes: set[str] = set()
    for value in shaped:
        refused = put(client, "p1", provider(headers={"x-tenant": value}))
        assert refused.status_code == 422, (value, refused.text)
        code = code_of(refused)
        # a recognised credential literal -> secret_literal; a credential-shaped
        # bare string the masker cannot vouch for -> invalid_secret_ref
        assert code in ("secret_literal", "invalid_secret_ref"), (value, refused.text)
        codes.add(code or "")
        assert value not in refused.text, "the refused value was echoed"
    assert "invalid_secret_ref" in codes, "the header shape rule did not fire"

    assert rows(conn, "app_settings") == 0
    assert audit_rows(conn) == 0
    assert scan_db(conn, raise_on_findings=False).clean is True

    # the supported spelling is a $secret ref: stored canonically, masked on read
    accepted = put(client, "p1", provider(headers={"x-tenant": {"$secret": ENV_REF}}))
    assert accepted.status_code == 200, accepted.text
    stored = stored_value(conn)
    assert stored[0]["headers"]["x-tenant"] == {"$secret": ENV_REF}, stored
    listed = client.get("/models/providers")
    item = listed.json()["items"][0]
    assert "$secret" in json.dumps(item["headers"]), item
    assert ENV_REF not in json.dumps(item), "a read republished the ref verbatim"


# -- reviewer blocker 2: a global provider is visible and testable at project ---


def test_a_provider_stored_at_global_is_listed_and_probed_from_project_scope(
    tmp_path: Any,
) -> None:
    from fastapi.testclient import TestClient

    conn = open_connection(tmp_path / "models.sqlite")
    app, conn, client = make_app(tmp_path)
    # the app schema is created by create_app; project scope needs a registered project
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at, workspace_path)"
        " VALUES (?, ?, ?, ?, ?)",
        ("P1", "P1", "2026-12-10T00:00:00Z", "2026-12-10T00:00:00Z", "d:/ws/P1"),
    )
    conn.commit()
    client = TestClient(app)
    _PROV_REV["n"] = 0

    assert put(client, "p1", provider(base_url="http://127.0.0.1:9/v1")).status_code == 200

    params = {"scope": "project", "scope_id": "P1"}
    listed = client.get("/models/providers", params=params)
    assert listed.status_code == 200, listed.text
    assert [item["id"] for item in listed.json()["items"]] == ["p1"], listed.text
    assert listed.json()["revision"] == 0, "the layer's CAS cursor, not the global row's"

    probed = client.post("/models/providers/p1/test", params=params)
    assert probed.status_code == 200, probed.text
    assert probed.json().get("code") != "not_found", probed.text


# -- the settings UI's save path: PUT then a fresh GET reads the record back ----


def test_a_saved_provider_is_read_back_masked_and_the_id_stays_in_the_path(
    tmp_path: Any,
) -> None:
    """M-020 config flow: what the form saves is what the next open lists.

    The second half pins the refusal the form actually hit: the record id is the
    path key, so a body that repeats it is an unknown field (422), and the client
    must strip it before sending.
    """
    _, _, client = make_app(tmp_path)
    saved = put(client, "p-gateway-qa", provider(name="Gateway QA"))
    assert saved.status_code == 200, saved.text
    assert saved.json()["provider"]["secret_ref"] == {
        "$secret": "env://***",
        "is_set": True,
    }, "the read-back carries the reference, never the resolved value"

    listed = client.get("/models/providers")
    assert listed.status_code == 200, listed.text
    items = listed.json()["items"]
    assert [item["id"] for item in items] == ["p-gateway-qa"], listed.text
    assert items[0]["name"] == "Gateway QA"
    assert items[0]["model"] == "gpt-4o-mini"

    with_id = put(client, "p-gateway-qa", provider(id="p-gateway-qa"))
    assert with_id.status_code == 422, with_id.text
    assert code_of(with_id) == "unknown_field"


# -- SEC-R1 / TM-1: the generic settings route runs the record's validator -----


def test_a_generic_settings_put_refuses_a_provider_the_route_would_refuse(
    tmp_path: Any,
) -> None:
    """`PUT /settings/models.providers` must not accept what `PUT /models/providers/{id}` refuses.

    Before the fix the store's "list of objects" check was the only gate on the
    generic route, so a credential literal or an off-box http endpoint could be
    persisted without ever reaching ``providers.validate_provider``.
    """
    _, conn, client = make_app(tmp_path)
    audit_before = audit_rows(conn)

    literal = [provider(id="p-smuggle", secret_ref=RAW_SECRET)]
    refused = client.put(
        "/settings/models.providers", json={"value": literal, "if_revision": 0}
    )
    assert refused.status_code == 422, refused.text
    assert code_of(refused) == "secret_literal", refused.text
    assert '"value[0]' in refused.text, "the refusal names the record"

    off_box = [provider(id="p-plain", base_url="http://10.0.0.5/v1")]
    refused_http = client.put(
        "/settings/models.providers", json={"value": off_box, "if_revision": 0}
    )
    assert refused_http.status_code == 422, refused_http.text
    assert code_of(refused_http) == "invalid_base_url", refused_http.text

    assert stored_value(conn) is None, "a refused value writes no row"
    assert audit_rows(conn) == audit_before, "and leaves no audit entry"

    accepted = client.put(
        "/settings/models.providers",
        json={"value": [provider(id="p-good")], "if_revision": 0},
    )
    assert accepted.status_code == 200, accepted.text
    stored = stored_value(conn)
    assert [item["id"] for item in stored] == ["p-good"], stored


# -- editing an existing record (the form cannot echo a credential back) ------


def test_editing_without_a_credential_keeps_the_stored_ref(tmp_path: Any) -> None:
    _, conn, client = make_app(tmp_path)
    created = put(client, "p1", provider(secret_ref="keyring://ai-qa-test-studio/p1"))
    assert created.status_code == 200, created.text

    # A reopened form only knows the ref's scheme, so it sends the field empty.
    edited = put(
        client,
        "p1",
        provider(name="Kilo", secret_ref="", model="kilo-auto/free"),
    )
    assert edited.status_code == 200, edited.text

    row = stored_value(conn)[0]
    assert row["name"] == "Kilo"
    assert row["secret_ref"] == "keyring://ai-qa-test-studio/p1", "the stored ref is kept"
    assert row["models"] == ["kilo-auto/free"], "and the model list follows the edit"


def test_a_new_provider_without_a_credential_is_still_refused(tmp_path: Any) -> None:
    _, conn, client = make_app(tmp_path)

    refused = put(client, "p2", provider(secret_ref=""))

    assert refused.status_code == 422, refused.text
    assert stored_value(conn) is None


def test_provider_list_reports_whether_each_key_opens(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``secret_ready`` is the yes/no only: the value never reaches the wire."""
    _, _, client = make_app(tmp_path)
    assert put(client, "p1", provider()).status_code == 200

    monkeypatch.setenv("QA_STUDIO_MODEL", RAW_SECRET)
    ready = client.get("/models/providers").json()["items"][0]
    assert ready["secret_ready"] is True
    assert RAW_SECRET not in str(ready)

    monkeypatch.delenv("QA_STUDIO_MODEL", raising=False)
    unready = client.get("/models/providers").json()["items"][0]
    assert unready["secret_ready"] is False


def test_secret_hint_is_server_derived_and_never_writable(tmp_path: Any) -> None:
    """The masked preview (first 3 … last 3) is the only key form a record holds.

    A client cannot write it: it is derived at write time from the keyring value,
    and sending it in a PUT body is refused like any other closed-shape field.
    """
    from app.models.providers import mask_key_preview, validate_provider

    assert mask_key_preview("sk-live-example") == "sk-…ple"
    assert "live" not in mask_key_preview("sk-live-example")
    assert mask_key_preview("short") == "•••"

    body = provider(secret_ref="keyring://ai-qa-test-studio/p1")
    body.pop("secret_hint", None)
    hint = mask_key_preview("sk-live-example")
    record = validate_provider("p1", body, secret_hint=hint)
    assert record["secret_hint"] == hint

    _, conn, client = make_app(tmp_path)
    forged = put(client, "p1", provider(secret_ref="env://QA_STUDIO_MODEL", secret_hint="abc…xyz"))
    assert forged.status_code == 422, forged.text
    assert stored_value(conn) is None
