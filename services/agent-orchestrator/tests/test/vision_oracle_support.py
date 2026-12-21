"""Shared fixtures/helpers for the M-025 Vision Locator Fallback oracles.

Not a test module (name does not start with ``test_``). Everything here is
stdlib-only: a tiny RGB PNG encoder/decoder so the oracles can inspect the
pixels of the redacted image (AC-9/AC-10), a temp SQLite workspace with the
shipped v7 schema, an app/settings client, and tolerant symbol discovery for
``app.vision`` (the oracle contract is documented in each test module and in
``docs/modules/M-025-vision-fallback/qa/07-qa-report-w1.md``).
"""
from __future__ import annotations

import base64
import importlib
import inspect
import json
import random
import secrets
import sqlite3
import struct
import zlib
from pathlib import Path
from typing import Any

import pytest

PROJECT_ID = "proj-m025"
OTHER_PROJECT = "proj-m025-other"
RUN_ID = "run-m025"
CASE_ID = "TC-VISION"
STEP_NO = 1
WORKSPACE_PATH = "C:/ws/m025-vision"
VIEWPORT = (300, 200)
TOKEN = secrets.token_urlsafe(24)
HEADERS = {"Authorization": "Bearer " + TOKEN}

EXPECTED_KEYS: dict[str, tuple[str, Any]] = {
    "vision.enabled": ("bool", False),
    "vision.max_calls_per_step": ("int", 1),
    "vision.max_calls_per_run": ("int", 5),
    "vision.max_image_bytes": ("int", 262144),
    "vision.close_after_fail": ("int", 2),
    "vision.model_binding": ("string", ""),
}

OUTCOMES = (
    "RESOLVED",
    "REJECTED",
    "BUDGET_EXHAUSTED",
    "CIRCUIT_OPEN",
    "CAPTURE_FAILED",
    "REDACTION_FAILED",
    "IMAGE_TOO_LARGE",
    "MODEL_UNAVAILABLE",
    "ADAPTER_ERROR",
    "GUARD_ERROR",
)

FAILURE_GROUP = (
    "CAPTURE_FAILED",
    "REDACTION_FAILED",
    "IMAGE_TOO_LARGE",
    "ADAPTER_ERROR",
    "GUARD_ERROR",
)

SAVE_ELEMENT = {
    "bbox": [40, 80, 60, 30],
    "role": "button",
    "name": "Save",
    "selector": "button:has-text('Save')",
}
DELETE_ELEMENT = {
    "bbox": [40, 80, 60, 30],
    "role": "button",
    "name": "Delete",
    "selector": "button:has-text('Delete')",
}
#: bbox_norm whose centre (0.23*300, 0.47*200) = (69, 94) lands inside SAVE_ELEMENT.
SAVE_BBOX_NORM = [0.18, 0.42, 0.1, 0.1]


def _need(name: str):
    try:
        return importlib.import_module(name)
    except ImportError as exc:
        pytest.fail(
            f"{name} is not importable yet (expected-red pre-implementation): {exc}",
            pytrace=False,
        )


# --------------------------------------------------------------------------- PNG


def png_encode(w: int, h: int, rows: list[list[tuple[int, int, int]]]) -> bytes:
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for r, g, b in rows[y]:
            raw.extend((r, g, b))

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )


def png_decode(data: bytes) -> tuple[int, int, list[list[tuple[int, int, int]]]]:
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "output image is not a PNG"
    pos = 8
    idat = b""
    w = h = 0
    while pos < len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        tag = data[pos + 4 : pos + 8]
        payload = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            w, h, depth, ctype, _comp, _filt, inter = struct.unpack(">IIBBBBB", payload)
            assert depth == 8 and ctype == 2 and inter == 0, (
                f"oracle decodes 8-bit RGB non-interlaced PNG, got depth={depth} "
                f"ctype={ctype} interlace={inter}"
            )
        elif tag == b"IDAT":
            idat += payload
        elif tag == b"IEND":
            break
    assert w > 0 and h > 0, "PNG has no IHDR"
    raw = zlib.decompress(idat)
    stride = w * 3
    prev = bytearray(stride)
    rows: list[list[tuple[int, int, int]]] = []
    off = 0
    for _y in range(h):
        ft = raw[off]
        off += 1
        line = bytearray(raw[off : off + stride])
        off += stride
        if ft == 1:
            for i in range(3, stride):
                line[i] = (line[i] + line[i - 3]) & 0xFF
        elif ft == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ft == 3:
            for i in range(stride):
                left = line[i - 3] if i >= 3 else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ft == 4:
            for i in range(stride):
                a = line[i - 3] if i >= 3 else 0
                b = prev[i]
                c = prev[i - 3] if i >= 3 else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        else:
            assert ft == 0, f"unsupported PNG filter {ft}"
        rows.append(
            [(line[i * 3], line[i * 3 + 1], line[i * 3 + 2]) for i in range(w)]
        )
        prev = line
    return w, h, rows


def make_png(w: int = 300, h: int = 200, fill=(255, 255, 255)) -> bytes:
    rows = [[fill for _x in range(w)] for _y in range(h)]
    return png_encode(w, h, rows)


def make_pattern_png(
    w: int = 300,
    h: int = 200,
    regions: list[tuple[list[int], tuple[int, int, int], tuple[int, int, int]]] | None = None,
) -> bytes:
    """White PNG with checkerboard patterns painted inside each ``bbox`` region."""
    rows = [[(255, 255, 255) for _x in range(w)] for _y in range(h)]
    for bbox, color_a, color_b in regions or []:
        x0, y0, rw, rh = bbox
        for y in range(max(0, y0), min(h, y0 + rh)):
            for x in range(max(0, x0), min(w, x0 + rw)):
                rows[y][x] = color_a if ((x + y) % 2 == 0) else color_b
    return png_encode(w, h, rows)


def make_noise_png(w: int = 600, h: int = 600, seed: int = 7) -> bytes:
    rng = random.Random(seed)
    rows = [
        [(rng.randrange(256), rng.randrange(256), rng.randrange(256)) for _x in range(w)]
        for _y in range(h)
    ]
    return png_encode(w, h, rows)


def region_pixels(
    rows: list[list[tuple[int, int, int]]], bbox: list[int]
) -> list[tuple[int, int, int]]:
    x0, y0, w, h = bbox
    out: list[tuple[int, int, int]] = []
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            out.append(rows[y][x])
    return out


def decode_data_uri(url: str) -> tuple[str, bytes]:
    assert url.startswith("data:image/") and ";base64," in url, f"not an image data URI: {url[:40]}"
    header, b64 = url.split(";base64,", 1)
    return header.split(":", 1)[1], base64.b64decode(b64)


def image_part(content: list[dict[str, Any]]) -> dict[str, Any]:
    for part in content:
        if isinstance(part, dict) and part.get("type") == "image_url":
            return part
    pytest.fail(f"content-list has no image_url part: {content!r}")


def text_part(content: list[dict[str, Any]]) -> str:
    for part in content:
        if isinstance(part, dict) and part.get("type") == "text":
            return str(part.get("text", ""))
    pytest.fail(f"content-list has no text part: {content!r}")


# --------------------------------------------------------------------- fixtures


def secret_fixture() -> dict[str, str]:
    """Secrets/PII built by concatenation so the repo secret scanner stays quiet."""
    api = "sk-" + "Q7w8E9r0T1y2U3i4O5p6"
    bearer = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6"
    jwt = "eyJ" + "hbGciOiJIUzI1NiJ9.eyJzdWIiOiJ1MSJ9.c2lnbmF0dXJlX2RlbW8"
    conn_str = "postgres://" + "appuser:S3cretPw@db.local:5432/app"
    password = "hunter2-S3cret"
    pem_body = (
        "MIIBOgIBAAJBAKj34GkxFhD90vcNLYLInFEX6Ppy1tPf9Cnzj4p4WGeKLs1Pt8Qu"
        "KUpRKfFLfRYC9AIKjbJTWit+CqvjWYzvQwECAwEAAQ=="
    )
    pem = (
        "-----BEGIN " + "PRIVATE KEY-----\n" + pem_body + "\n-----END " + "PRIVATE KEY-----"
    )
    email = "alice.smith@example.com"
    phone = "+84 912 345 678"
    card = "4111 1111 1111 1111"
    text = (
        "HTTP 401. api_key=" + api + "; password=" + password + "; "
        "Authorization: Bearer " + bearer + "; db=" + conn_str + "; "
        "session " + jwt + "; note=" + pem + "; email=" + email + "; "
        "phone=" + phone + "; card=" + card + "; "
        + "Submit form. " * 6
    )
    return {
        "api": api,
        "bearer": bearer,
        "jwt": jwt,
        "conn": conn_str,
        "password": password,
        "pem": pem,
        "email": email,
        "phone": phone,
        "card": card,
        "text": text,
    }


def raw_secret_needles(fix: dict[str, str]) -> list[str]:
    return [
        fix["api"],
        fix["bearer"],
        fix["jwt"],
        fix["conn"],
        fix["password"],
        fix["pem"].splitlines()[1],
        fix["email"],
        fix["phone"],
        fix["card"],
    ]


# ------------------------------------------------------------------- SQLite/app


def fresh_conn(tmp_path: Path, *, project_id: str = PROJECT_ID) -> sqlite3.Connection:
    from app.storage import initialize_schema, migrations, open_connection

    tmp_path.mkdir(parents=True, exist_ok=True)
    conn = open_connection(tmp_path / "m025.db")
    initialize_schema(conn)
    migrations.migrate(conn)
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at, workspace_path)"
        " VALUES (?, ?, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z', ?)",
        (project_id, project_id, WORKSPACE_PATH),
    )
    conn.commit()
    return conn


def make_app(conn: sqlite3.Connection, keys: Any = "shipped"):
    from fastapi.testclient import TestClient

    server = _need("app.api.server")
    selected = server.SHIPPED_SETTING_KEYS if keys == "shipped" else keys
    app = server.create_app(connection=conn, token=TOKEN, settings_keys=selected)
    return app, TestClient(app)


def rows_as_dicts(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> list[dict[str, Any]]:
    cur = conn.execute(sql, params)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in cur.fetchall()]


def scalar(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> int:
    row = conn.execute(sql, params).fetchone()
    return int(row[0]) if row else 0


def trace_rows(conn: sqlite3.Connection, **where: Any) -> list[dict[str, Any]]:
    clauses = []
    params: list[Any] = []
    for key, value in where.items():
        clauses.append(f"{key} = ?")
        params.append(value)
    sql = "SELECT * FROM vision_traces"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY rowid"
    return rows_as_dicts(conn, sql, tuple(params))


def insert_trace(
    conn: sqlite3.Connection,
    trace_id: str,
    *,
    project_id: str = PROJECT_ID,
    run_id: str = RUN_ID,
    case_id: str = CASE_ID,
    step_no: int = STEP_NO,
    outcome: str = "RESOLVED",
    provider: str = "stub",
    model: str = "vision-model",
    image_hash: str | None = None,
    redacted: int = 1,
    reason: str = "seed",
) -> None:
    conn.execute(
        "INSERT INTO vision_traces (id, project_id, run_id, case_id, step_no, provider,"
        " model, image_hash, redacted, outcome, reason, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '2026-01-01T00:00:00Z')",
        (
            trace_id,
            project_id,
            run_id,
            case_id,
            step_no,
            provider,
            model,
            image_hash,
            redacted,
            outcome,
            reason,
        ),
    )
    conn.commit()


def scan_conn_for(conn: sqlite3.Connection, needles: list[str]) -> list[str]:
    """Return every needle found in any text cell of any table."""
    hits: list[str] = []
    tables = [
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    ]
    lowered = [n.lower() for n in needles if n]
    for table in tables:
        try:
            cur = conn.execute(f'SELECT * FROM "{table}"')
        except sqlite3.Error:
            continue
        for row in cur.fetchall():
            for cell in row:
                if cell is None:
                    continue
                text = cell if isinstance(cell, str) else str(cell)
                low = text.lower()
                for needle, needle_low in zip(needles, lowered):
                    if needle_low in low and needle not in hits:
                        hits.append(needle)
    return hits


# ------------------------------------------------------------- settings client


def _find_int(body: Any, key: str) -> int | None:
    if isinstance(body, dict):
        if isinstance(body.get(key), int) and not isinstance(body.get(key), bool):
            return body[key]
        for value in body.values():
            found = _find_int(value, key)
            if found is not None:
                return found
    elif isinstance(body, list):
        for item in body:
            found = _find_int(item, key)
            if found is not None:
                return found
    return None


def error_code(resp: Any) -> str | None:
    try:
        body = resp.json()
    except Exception:
        return None
    detail = body.get("detail") if isinstance(body, dict) else None
    if isinstance(detail, dict):
        return detail.get("code")
    if isinstance(body, dict):
        return body.get("code")
    return None


class SettingsClient:
    """PUT wrapper that carries the CAS revision returned by the previous write."""

    def __init__(self, client: Any) -> None:
        self.client = client
        self.rev: dict[tuple[str, str, str], int] = {}

    def put(self, key: str, value: Any, scope: str = "project", scope_id: str | None = None):
        sid = PROJECT_ID if scope_id is None and scope == "project" else (scope_id or "")
        rev = self.rev.get((key, scope, sid), 0)
        resp = self.client.put(
            f"/settings/{key}",
            headers=HEADERS,
            json={"scope": scope, "scope_id": sid, "value": value, "if_revision": rev},
        )
        if resp.status_code == 200:
            new = _find_int(resp.json(), "revision")
            self.rev[(key, scope, sid)] = new if new is not None else rev + 1
        return resp

    def ok(self, key: str, value: Any, scope: str = "project", scope_id: str | None = None):
        resp = self.put(key, value, scope, scope_id)
        assert resp.status_code == 200, f"PUT {key}={value!r} -> {resp.status_code}: {resp.text[:300]}"
        return resp

    def enable_vision(self, binding: str = "stub:vision-model") -> None:
        self.ok("vision.enabled", True)
        self.ok("vision.model_binding", binding)


def schema_items(client: Any) -> list[dict[str, Any]]:
    resp = client.get("/settings/schema", headers=HEADERS)
    assert resp.status_code == 200, resp.text[:300]
    body = resp.json()
    if isinstance(body, list):
        return body
    if isinstance(body, dict):
        for key in ("items", "schema", "keys"):
            if isinstance(body.get(key), list):
                return body[key]
    pytest.fail(f"unexpected /settings/schema shape: {body!r}")


# ------------------------------------------------------------- vision symbols


def vision_modules() -> list[Any]:
    root = _need("app.vision")
    mods = [root]
    for sub in ("policy", "capture", "grounding", "pipeline"):
        try:
            mods.append(importlib.import_module(f"app.vision.{sub}"))
        except ImportError:
            pass
    return mods


def vision_symbol(*names: str):
    mods = vision_modules()
    for name in names:
        for mod in mods:
            if hasattr(mod, name):
                return getattr(mod, name)
    pytest.fail(
        "app.vision package must expose one of "
        + ", ".join(names)
        + " (expected-red pre-implementation; see qa/07-qa-report-w1.md oracle contract)",
        pytrace=False,
    )


def attr(obj: Any, *names: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        for name in names:
            if name in obj:
                return obj[name]
    for name in names:
        if hasattr(obj, name):
            return getattr(obj, name)
    return default


def make_policy(conn: sqlite3.Connection, settings: Any):
    cls = vision_symbol("VisionPolicy")
    try:
        return cls(conn, settings)
    except TypeError:
        return cls(connection=conn, settings=settings)


def eval_policy(
    policy: Any,
    *,
    project_id: str = PROJECT_ID,
    run_id: str = RUN_ID,
    case_id: str = CASE_ID,
    step_no: int = STEP_NO,
):
    return policy.evaluate(
        project_id=project_id, run_id=run_id, case_id=case_id, step_no=step_no
    )


def decision_code(decision: Any) -> str:
    return str(attr(decision, "code", "outcome", default=""))


def decision_allowed(decision: Any) -> bool:
    got = attr(decision, "allowed")
    if got is None:
        return decision_code(decision) == "OK"
    return bool(got)


class RaisingLLM:
    """Client whose ``chat`` always raises, counting outbound calls."""

    def __init__(self, exc: Exception | None = None) -> None:
        self.calls = 0
        self.exc = exc if exc is not None else RuntimeError("vision adapter boom")

    def chat(self, **kwargs: Any):
        self.calls += 1
        raise self.exc


def run_fallback(conn: sqlite3.Connection, settings: Any, **overrides: Any):
    fn = vision_symbol("run_vision_fallback", "run_fallback")
    kwargs: dict[str, Any] = {
        "project_id": PROJECT_ID,
        "run_id": RUN_ID,
        "case_id": CASE_ID,
        "step_no": STEP_NO,
        "capture": lambda: make_png(),
        "elements": [],
        "text": "",
        "system": "",
        "viewport": VIEWPORT,
        "expected_role": None,
        "expected_name": None,
        "hit_test": None,
        "client": None,
        "provider": "stub",
        "model": "vision-model",
        "compressor": None,
        "budget_gate": None,
    }
    kwargs.update(overrides)
    return fn(conn, settings, **kwargs)


def capture_redacted(capture: Any, **overrides: Any):
    fn = vision_symbol("capture_redacted", "capture_vision_image")
    kwargs: dict[str, Any] = {
        "elements": [],
        "text": "",
        "max_image_bytes": 262144,
        "viewport": VIEWPORT,
    }
    kwargs.update(overrides)
    return fn(capture, **kwargs)


def resolve_locator(a11y_matches: list[dict[str, Any]], *, vision: Any = None):
    fn = vision_symbol("resolve_locator")
    return fn(a11y_matches, vision=vision)


def make_guard(hit_test: Any, viewport: tuple[int, int] = VIEWPORT):
    cls = vision_symbol("GroundingGuard", "Guard")
    try:
        return cls(hit_test=hit_test, viewport=viewport)
    except TypeError:
        return cls(hit_test, viewport)


def guard_eval(guard: Any, response: str, *, expected_role: str | None = None,
               expected_name: str | None = None):
    return guard.evaluate(
        response, expected_role=expected_role, expected_name=expected_name
    )


class FakeVisionResult:
    """Minimal VisionResult-shaped object for resolve_locator binary tests."""

    def __init__(
        self,
        outcome: str = "REJECTED",
        candidate: dict[str, Any] | None = None,
        reason: str = "stub",
    ) -> None:
        self.outcome = outcome
        self.candidate = candidate
        self.reason = reason
        self.selector = candidate.get("selector") if candidate else None
        self.image_hash = None
        self.redacted = False
        self.payload = None
        self.trace_id = None


class CapturingOpener:
    """Transport seam for OpenAICompatibleClient: records payload, answers 200."""

    def __init__(self, reply_content: str = '{"bbox_norm":[0.18,0.42,0.1,0.1]}') -> None:
        self.payloads: list[dict[str, Any]] = []
        self.reply_content = reply_content

    def open(self, request: Any, timeout: float = 0.0):
        self.payloads.append(json.loads(request.data.decode("utf-8")))
        payload = json.dumps(
            {"choices": [{"message": {"content": self.reply_content}}]}
        ).encode("utf-8")

        class _Resp:
            def __enter__(self_inner):
                return self_inner

            def __exit__(self_inner, *args):
                return False

            def read(self_inner):
                return payload

        return _Resp()


def build_vision_messages(text: str, image: bytes, *, system: str = "", mime: str = "image/png"):
    try:
        from app.llm import adapter
    except ImportError as exc:  # pragma: no cover
        pytest.fail(f"app.llm.adapter not importable: {exc}", pytrace=False)
    builder = getattr(adapter, "build_vision_messages", None)
    if builder is None:
        pytest.fail(
            "app.llm.adapter.build_vision_messages(...) is missing "
            "(expected-red pre-implementation: ADR-019 #5 content-list contract)",
            pytrace=False,
        )
    params = inspect.signature(builder).parameters
    kwargs: dict[str, Any] = {}
    if "text" in params:
        kwargs["text"] = text
    if "image" in params:
        kwargs["image"] = image
    elif "image_bytes" in params:
        kwargs["image_bytes"] = image
    elif "png" in params:
        kwargs["png"] = image
    else:
        kwargs["image"] = image
    if "mime" in params:
        kwargs["mime"] = mime
    if "system" in params:
        kwargs["system"] = system
    return builder(**kwargs)


def user_content(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    for row in reversed(messages):
        if row.get("role") == "user" and isinstance(row.get("content"), list):
            return row["content"]
    pytest.fail(f"no user content-list message in {messages!r}")
