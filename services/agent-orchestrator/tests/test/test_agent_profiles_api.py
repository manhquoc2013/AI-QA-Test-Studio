"""M-028 / F-093 acceptance oracles — profile HTTP routes & token gate (AC-4, AC-12).

Wave 1, test-first. Contract pinned from ``design/00-design-plan.md``:
- ``GET /agents/profiles?scope=&scope_id=`` → ``{profiles, roles, revision, etag, scope, scope_id}``;
- ``PUT /agents/profiles`` body ``{profiles, if_revision, scope, scope_id}``:
  whole-map write at that layer, CAS 409 ``stale_revision``, one audit row per write;
- both routes sit behind the single settings token gate (401 before any read/write)
  and answer 503 ``not_registered`` on the bare ``DEFAULT_SETTING_KEYS == ()`` app.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from agent_profile_oracle_support import (
    LLM_ROLES,
    OTHER_PROJECT_ID,
    OTHER_WORKSPACE_PATH,
    PROJECT_ID,
    PROFILES_KEY,
    SAME_WORKSPACE_PROJECT_ID,
    WORKSPACE_PATH,
    error_code,
    fresh_db,
    get_profiles,
    make_app,
    need_module,
    profile_entry,
    put_profiles,
    revision_of,
    row_counts,
)


def test_f093_ac4_scope_ladder_whole_map_audit_and_cas(tmp_path: Path) -> None:
    """AC-4: the ladder global→workspace→project resolves the deepest layer whole-map,
    each accepted PUT writes one audit row and bumps the revision, and a stale
    if_revision is refused 409 without touching a row."""
    need_module("app.agents.profiles")
    need_module("app.api.agents_router")
    conn = fresh_db(
        tmp_path,
        projects=(
            (PROJECT_ID, WORKSPACE_PATH),
            (OTHER_PROJECT_ID, OTHER_WORKSPACE_PATH),
            (SAME_WORKSPACE_PROJECT_ID, WORKSPACE_PATH),
        ),
    )
    _, client = make_app(conn, keys="shipped")

    # global layer write: one audit row, revision 1
    rows = row_counts(conn)
    resp = put_profiles(
        client,
        {"optimizer": profile_entry("optimizer", temperature=0.2, budget_tokens=9000)},
        scope="global",
        scope_id="",
        if_revision=0,
    )
    assert resp.status_code == 200, resp.text[:400]
    body = resp.json()
    assert {"profiles", "revision", "etag", "roles"} <= set(body)
    assert body["revision"] == 1
    assert body["etag"]
    assert row_counts(conn) == (rows[0] + 1, rows[1] + 1), "an accepted PUT must write exactly one audit row"
    audit = conn.execute("SELECT key, scope, scope_id FROM app_settings_audit ORDER BY id DESC LIMIT 1").fetchone()
    assert tuple(audit) == (PROFILES_KEY, "global", "")

    # project layer inherits global until it writes its own row
    inherited = get_profiles(client, scope="project", scope_id=PROJECT_ID)
    assert inherited.status_code == 200, inherited.text[:300]
    assert inherited.json()["profiles"]["optimizer"]["temperature"] == 0.2
    assert inherited.json()["profiles"]["optimizer"]["budget_tokens"] == 9000

    # workspace layer write (the workspace is the one project P-M028 uses)
    ws = put_profiles(
        client,
        {"optimizer": profile_entry("optimizer", temperature=0.4)},
        scope="workspace",
        scope_id=WORKSPACE_PATH,
        if_revision=0,
    )
    assert ws.status_code == 200, ws.text[:400]

    # a project on that workspace without its own row sees the workspace layer
    via_ws = get_profiles(client, scope="project", scope_id=SAME_WORKSPACE_PROJECT_ID)
    assert via_ws.status_code == 200, via_ws.text[:300]
    assert via_ws.json()["profiles"]["optimizer"]["temperature"] == 0.4

    # project P-M028 writes its own whole map: deepest layer wins, defaults fill gaps
    proj = put_profiles(
        client,
        {"optimizer": profile_entry("optimizer", temperature=0.5)},
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=0,
    )
    assert proj.status_code == 200, proj.text[:400]
    proj_body = proj.json()
    assert proj_body["revision"] == 1
    assert proj_body["profiles"]["optimizer"]["temperature"] == 0.5
    # whole-map layer: the project map does not inherit global budget_tokens
    assert proj_body["profiles"]["optimizer"]["budget_tokens"] is None
    # the other LLM role not named in the map falls back to its defaults
    assert proj_body["profiles"]["test_architect"]["temperature"] == 0.0
    assert proj_body["profiles"]["test_architect"]["prompt_id"] == "test_architect"

    # other project (different workspace) still sees only the global layer
    other = get_profiles(client, scope="project", scope_id=OTHER_PROJECT_ID)
    assert other.json()["profiles"]["optimizer"]["temperature"] == 0.2
    assert other.json()["profiles"]["optimizer"]["budget_tokens"] == 9000

    # GET does not write and does not move the revision/audit
    counts_before_read = row_counts(conn)
    rev_before_read = revision_of(get_profiles(client, scope="project", scope_id=PROJECT_ID).json())
    for _ in range(3):
        again = get_profiles(client, scope="project", scope_id=PROJECT_ID)
        assert again.status_code == 200
        assert again.json()["revision"] == rev_before_read
    assert row_counts(conn) == counts_before_read

    # stale if_revision ⇒ 409 stale_revision, no row, no audit
    stale = put_profiles(
        client,
        {"optimizer": profile_entry("optimizer", temperature=0.9)},
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=0,
    )
    assert stale.status_code == 409, stale.text[:300]
    assert error_code(stale) in {"stale_revision", "revision_conflict"}, stale.text[:300]
    assert row_counts(conn) == counts_before_read
    still = get_profiles(client, scope="project", scope_id=PROJECT_ID).json()
    assert still["profiles"]["optimizer"]["temperature"] == 0.5
    assert still["revision"] == 1

    # current if_revision ⇒ 200, revision + 1, one more audit row, etag moves
    etag_before = still["etag"]
    fresh = put_profiles(
        client,
        {"optimizer": profile_entry("optimizer", temperature=0.6)},
        scope="project",
        scope_id=PROJECT_ID,
        if_revision=1,
    )
    assert fresh.status_code == 200, fresh.text[:400]
    fresh_body = fresh.json()
    assert fresh_body["revision"] == 2
    assert fresh_body["etag"] != etag_before
    assert fresh_body["profiles"]["optimizer"]["temperature"] == 0.6
    # an UPDATE of the layer row rewrites the same app_settings row (no new row) and
    # appends exactly one audit row
    assert row_counts(conn) == (counts_before_read[0], counts_before_read[1] + 1)

    # audit records one row per accepted write (4 accepted writes so far)
    audit_rows = conn.execute("SELECT COUNT(*) FROM app_settings_audit WHERE key = ?", (PROFILES_KEY,)).fetchone()[0]
    assert audit_rows == 4, f"expected one audit row per accepted PUT, got {audit_rows}"

    # token gate: 401 before any read or write, on every profile/role route
    rows_gated = row_counts(conn)
    put_body: dict[str, Any] = {"profiles": {}, "scope": "global", "scope_id": "", "if_revision": 9}
    for method, path in (
        ("GET", "/agents/profiles"),
        ("PUT", "/agents/profiles"),
        ("GET", "/agents/roles"),
    ):
        if method == "PUT":
            resp_unauth = client.put(path, headers={"Authorization": ""}, json=put_body)
            resp_wrong = client.put(path, headers={"Authorization": "Bearer wrong-token"}, json=put_body)
        else:
            resp_unauth = client.get(path, headers={"Authorization": ""})
            resp_wrong = client.get(path, headers={"Authorization": "Bearer wrong-token"})
        assert resp_unauth.status_code == 401, f"{method} {path} without token -> {resp_unauth.status_code}"
        assert resp_wrong.status_code == 401, f"{method} {path} with wrong token -> {resp_wrong.status_code}"
    assert row_counts(conn) == rows_gated, "an unauthenticated call wrote a row"

    assert LLM_ROLES == ("test_architect", "optimizer")
