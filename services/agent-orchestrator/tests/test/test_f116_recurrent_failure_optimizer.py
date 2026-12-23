"""M-035 / F-116 acceptance oracles — Recurrent Failure Optimizer (AC-14..AC-20).

Wave 1, test-first: written from ``ba/00-lean-spec.md``, the frozen F-116 brief
and ``design/00-design-plan.md``. Expected red until ``app.learning.recurrent``,
``app.learning.guidance``, ``app.learning.hooks`` and the
``POST /learning/recurrent-failures/ingest`` route exist.

Seams pinned by the design plan:
- ``app.learning.recurrent.ingest_recurrent_failure(connection, settings,
  repository, *, project_id, outcome=None, patch_id=None) -> dict``
- ``ingest_project_recurrent_failures(connection, settings, repository, *, project_id)``
- ``app.learning.guidance.guidance_block`` / ``apply_guidance``
- ``app.learning.hooks.after_recurrent_heal`` / ``guided_heal_prompt``
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from learning_oracle_support import (
    API_KEY_SENTINEL,
    ENABLED_KEY,
    FIELD_ID,
    MASKED_API_KEY,
    OTHER_PROJECT_ID,
    PROJECT_ID,
    SEEDED_INPUT_TABLES,
    FakeFactory,
    all_text,
    case_row,
    enabled_app,
    flatten_values,
    fresh_db,
    gap_reply,
    harness_env,
    insert_case,
    insert_repeat_patch,
    insert_run,
    learning_rows,
    need_fn,
    parse_provenance,
    row_counts,
    seed_evidence,
    seed_project,
    seed_site_model,
    setting_spec,
    site_model,
    snapshot_counts,
    table_names,
)

RECURRENT_MODULE = "app.learning.recurrent"
GUIDANCE_MODULE = "app.learning.guidance"
HOOKS_MODULE = "app.learning.hooks"
ROUTE = "/learning/recurrent-failures/ingest"


class _FailWriteRepo:
    """Delegating repository whose write transaction explodes."""

    def __init__(self, inner: Any) -> None:
        self._inner = inner

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    def write_tx(self, fn: Any) -> Any:
        raise RuntimeError("store exploded")


def _ingest() -> Any:
    return need_fn(
        RECURRENT_MODULE,
        "ingest_recurrent_failure",
        hint="design: ingest_recurrent_failure(connection, settings, repository, "
        "*, project_id, outcome=None, patch_id=None) -> dict",
    )


def _ingest_project() -> Any:
    return need_fn(
        RECURRENT_MODULE,
        "ingest_project_recurrent_failures",
        hint="design: ingest_project_recurrent_failures(connection, settings, "
        "repository, *, project_id) -> dict",
    )


def _guidance_block() -> Any:
    return need_fn(
        GUIDANCE_MODULE,
        "guidance_block",
        hint="design: guidance_block(connection, settings, *, project_id, query, "
        "top_k=5, max_tokens=800) -> str",
    )


def _apply_guidance() -> Any:
    return need_fn(
        GUIDANCE_MODULE,
        "apply_guidance",
        hint="design: apply_guidance(baseline, block) -> str",
    )


def _hook_heal() -> Any:
    return need_fn(
        HOOKS_MODULE,
        "after_recurrent_heal",
        hint="design: after_recurrent_heal(connection, settings, repository, *, "
        "project_id, outcome=None, patch_id=None) -> dict",
    )


def _guided_prompt() -> Any:
    return need_fn(
        HOOKS_MODULE,
        "guided_heal_prompt",
        hint="design: guided_heal_prompt(baseline_prompt, connection, settings, "
        "*, project_id, query) -> str",
    )


def _outcome(
    case_id: str,
    run_id: str,
    evidence_refs: list[Any],
    *,
    kind: str | None = "logic",
    signature: str = "sig-outcome",
    target: str = "step:2",
    patch_id: str | None = "P-OUT",
    **extra: Any,
) -> dict[str, Any]:
    value: dict[str, Any] = {
        "evidence_refs": list(evidence_refs),
        "target": target,
        "case_id": case_id,
        "run_id": run_id,
        "patch_id": patch_id,
    }
    if kind is not None:
        value["label"] = kind
        value["patch_kind"] = kind
    value["signature"] = signature
    value["failure_signature"] = signature
    value.update(extra)
    return value


def _created(result: dict[str, Any]) -> bool:
    return bool(result.get("created"))


def _entry_id(result: dict[str, Any]) -> str:
    entry = result.get("entry")
    if isinstance(entry, dict):
        value = entry.get("id") or entry.get("memory_id")
        if isinstance(value, str) and value:
            return value
    return ""


def _rows(conn: Any, project_id: str = PROJECT_ID) -> list[dict[str, Any]]:
    return learning_rows(conn, project_id, source_kind="learning.recurrent_failure")


def _seed_case_run_evidence(
    tmp_path: Path,
    conn: Any,
    *,
    case_id: str = "TC-14",
    run_id: str = "RUN-14",
    project_id: str = PROJECT_ID,
    name: str = "evidence",
) -> tuple[Path, list[dict[str, str]]]:
    insert_case(
        conn,
        case_id=case_id,
        title=f"Checkout flow {case_id}",
        project_id=project_id,
        steps=[{"step_no": 1, "action": "open checkout", "expected_result": "cart opens"}],
    )
    evidence_dir = tmp_path / name
    ref = seed_evidence(evidence_dir, "runner_log.txt", f"log for {case_id}\n")
    insert_run(conn, run_id, case_id, project_id=project_id, evidence_dir=str(evidence_dir))
    return evidence_dir, [ref]


def _repeat_patch(
    conn: Any,
    *,
    patch_id: str,
    run_id: str,
    case_id: str,
    kind: str = "locator",
    signature: str = "sig-14",
    target: str = "#login",
    evidence_refs: list[Any],
) -> None:
    insert_repeat_patch(
        conn,
        patch_id=patch_id,
        run_id=run_id,
        case_id=case_id,
        kind=kind,
        signature=signature,
        target=target,
        evidence_refs=evidence_refs,
    )


# ------------------------------------------------------------------ AC-14


def test_ac14_ingests_outcome_and_repeat_patch_rows_into_mapped_masked_entries(tmp_path):
    """Outcome and repeat:v1 rows map to kind/source_kind, provenance, masked content."""
    conn = fresh_db(tmp_path, "ac14.sqlite")
    seed_project(conn, PROJECT_ID)
    seed_project(conn, OTHER_PROJECT_ID)
    app, _client, settings = enabled_app(conn)
    repo = app.state.repository

    _dir, refs = _seed_case_run_evidence(tmp_path, conn, name="ev14")

    # source 1: healing_patches repeat:v1 row (locator -> selector), secret in signature
    sig_secret = f"sig-14-{API_KEY_SENTINEL}"
    _repeat_patch(
        conn,
        patch_id="P-14",
        run_id="RUN-14",
        case_id="TC-14",
        kind="locator",
        signature=sig_secret,
        target="#login",
        evidence_refs=refs,
    )
    first = _ingest()(conn, settings, repo, project_id=PROJECT_ID, patch_id="P-14")
    assert _created(first), first
    rows = _rows(conn)
    assert len(rows) == 1, rows
    row = rows[0]
    assert row["id"] == _entry_id(first), (first, row)
    assert row["kind"] == "selector", row
    assert row["source_kind"] == "learning.recurrent_failure", row
    content = row["content"]
    assert content.startswith("[recurrent-failure]"), content
    assert "kind=locator" in content and "target=#login" in content, content
    assert "avoid:" in content.lower(), content
    assert API_KEY_SENTINEL not in content, "raw secret leaked into stored content"
    assert MASKED_API_KEY in content, "signature must be masked in stored content"
    provenance = parse_provenance(row)
    values = flatten_values(provenance)
    assert "TC-14" in values and "RUN-14" in values and "P-14" in values, provenance
    assert "locator" in values, provenance
    assert "runner_log.txt" in values, provenance
    assert API_KEY_SENTINEL not in json.dumps(provenance, ensure_ascii=False, default=str)
    assert any(MASKED_API_KEY in str(item) for item in values), provenance
    # no healing_patches row was created by the ingest
    assert len(repo.list_healing_patches()) == 1, repo.list_healing_patches()

    # source 2: outcome recurrent_healing (logic -> convention)
    outcome = _outcome(
        "TC-14",
        "RUN-14",
        refs,
        kind="logic",
        signature="sig-14-logic",
        target="step:2",
        patch_id="P-14-OUT",
    )
    second = _ingest()(conn, settings, repo, project_id=PROJECT_ID, outcome=outcome)
    assert _created(second), second
    rows = _rows(conn)
    assert len(rows) == 2, rows
    # MemoryStore.list orders by updated_at DESC, id ASC; rows written in the same
    # second share updated_at, so select by kind instead of relying on list order.
    logic_row = next((row for row in rows if row["kind"] == "convention"), None)
    assert logic_row is not None, rows
    assert logic_row["kind"] == "convention", logic_row
    assert "kind=logic" in logic_row["content"] and "target=step:2" in logic_row["content"]
    assert "sig-14-logic" in logic_row["content"]

    # source 3: project iteration ingests the remaining repeated patch (data -> fact) only
    _repeat_patch(
        conn,
        patch_id="P-14D",
        run_id="RUN-14",
        case_id="TC-14",
        kind="data",
        signature="sig-14-data",
        target="test_data:promo",
        evidence_refs=refs,
    )
    project_result = _ingest_project()(conn, settings, repo, project_id=PROJECT_ID)
    assert project_result.get("status") not in {"disabled", "error"}, project_result
    rows = _rows(conn)
    assert len(rows) == 3, [row["kind"] for row in rows]
    data_rows = [row for row in rows if row["kind"] == "fact"]
    assert len(data_rows) == 1, rows
    assert "kind=data" in data_rows[0]["content"]

    # a patch whose case belongs to another project is skipped, never ingested.
    # Seed its parents (case + run + evidence) in project B so the FK chain holds.
    _dead_dir, dead_refs = _seed_case_run_evidence(
        tmp_path,
        conn,
        case_id="TC-DEAD",
        run_id="RUN-14-DEAD",
        project_id=OTHER_PROJECT_ID,
        name="ev14dead",
    )
    _repeat_patch(
        conn,
        patch_id="P-14-DEAD",
        run_id="RUN-14-DEAD",
        case_id="TC-DEAD",
        kind="data",
        signature="sig-14-dead",
        target="test_data:x",
        evidence_refs=dead_refs,
    )
    skipped = _ingest()(conn, settings, repo, project_id=PROJECT_ID, patch_id="P-14-DEAD")
    assert not _created(skipped), skipped
    assert len(_rows(conn)) == 3

    # another project's row stays out of project A; ingesting it for B writes B only
    b_dir, b_refs = _seed_case_run_evidence(
        tmp_path,
        conn,
        case_id="TC-14B",
        run_id="RUN-14B",
        project_id=OTHER_PROJECT_ID,
        name="ev14b",
    )
    assert b_dir.exists()
    _repeat_patch(
        conn,
        patch_id="P-14B",
        run_id="RUN-14B",
        case_id="TC-14B",
        kind="logic",
        signature="sig-14-b",
        target="step:1",
        evidence_refs=b_refs,
    )
    assert _rows(conn, PROJECT_ID) and len(_rows(conn, OTHER_PROJECT_ID)) == 0
    b_result = _ingest()(conn, settings, repo, project_id=OTHER_PROJECT_ID, patch_id="P-14B")
    assert _created(b_result), b_result
    assert len(_rows(conn, OTHER_PROJECT_ID)) == 1
    assert len(_rows(conn, PROJECT_ID)) == 3


# ------------------------------------------------------------------ AC-15


def test_ac15_duplicate_recurrent_failures_do_not_create_duplicate_active_entries(tmp_path):
    """Same (project, patch_kind, failure_signature) -> created=false; new key -> new row."""
    conn = fresh_db(tmp_path, "ac15.sqlite")
    seed_project(conn, PROJECT_ID)
    app, _client, settings = enabled_app(conn)
    repo = app.state.repository
    _dir, refs = _seed_case_run_evidence(tmp_path, conn, name="ev15", run_id="RUN-15")
    _repeat_patch(
        conn,
        patch_id="P-15",
        run_id="RUN-15",
        case_id="TC-14",
        kind="logic",
        signature="sig-15",
        target="step:2",
        evidence_refs=refs,
    )

    first = _ingest()(conn, settings, repo, project_id=PROJECT_ID, patch_id="P-15")
    assert _created(first), first
    first_id = _entry_id(first)
    assert len(_rows(conn)) == 1

    again = _ingest()(conn, settings, repo, project_id=PROJECT_ID, patch_id="P-15")
    assert not _created(again), again
    assert _entry_id(again) == first_id, again
    assert len(_rows(conn)) == 1

    same_key_outcome = _ingest()(
        conn,
        settings,
        repo,
        project_id=PROJECT_ID,
        outcome=_outcome(
            "TC-14",
            "RUN-15",
            refs,
            kind="logic",
            signature="sig-15",
            target="step:2",
            patch_id="P-15-OUT",
        ),
    )
    assert not _created(same_key_outcome), same_key_outcome
    assert _entry_id(same_key_outcome) == first_id
    assert len(_rows(conn)) == 1

    new_signature = _ingest()(
        conn,
        settings,
        repo,
        project_id=PROJECT_ID,
        outcome=_outcome(
            "TC-14", "RUN-15", refs, kind="logic", signature="sig-15-new", patch_id="P-15-N"
        ),
    )
    assert _created(new_signature), new_signature
    assert len(_rows(conn)) == 2

    other_kind = _ingest()(
        conn,
        settings,
        repo,
        project_id=PROJECT_ID,
        outcome=_outcome(
            "TC-14", "RUN-15", refs, kind="locator", signature="sig-15", patch_id="P-15-L"
        ),
    )
    assert _created(other_kind), other_kind
    assert len(_rows(conn)) == 3

    # feedback / supersede / TTL semantics remain the untouched MemoryStore ones
    from app.memory.store import MemoryStore

    feedback = MemoryStore(conn, repository=repo).feedback(first_id, True)
    assert feedback["id"] == first_id
    assert len(_rows(conn)) == 3


# ------------------------------------------------------------------ AC-16


def _create_entry(
    conn: Any,
    repo: Any,
    *,
    project_id: str = PROJECT_ID,
    content: str,
    kind: str = "convention",
    signature: str = "sig-seed",
) -> str:
    from app.memory.store import MemoryStore

    row, created = MemoryStore(conn, repository=repo).create(
        project_id,
        kind,
        content,
        source_kind="learning.recurrent_failure",
        provenance={"failure_signature": signature, "patch_kind": "logic"},
    )
    assert created, row
    return row["id"]


def test_ac16_guidance_block_orders_limits_masks_and_never_writes(tmp_path):
    """Same-project active entries only, top_k/token budget, disabled -> "", apply_guidance contract."""
    conn = fresh_db(tmp_path, "ac16.sqlite")
    seed_project(conn, PROJECT_ID)
    seed_project(conn, OTHER_PROJECT_ID)
    app, _client, settings = enabled_app(conn)
    repo = app.state.repository

    for index in range(7):
        _create_entry(
            conn,
            repo,
            content=f"gtoken16 guidance entryA{index} keep this convention",
            signature=f"sig-16-{index}",
        )
    _create_entry(
        conn,
        repo,
        project_id=OTHER_PROJECT_ID,
        content="gtoken16 other-project-marker16 entryB0",
        signature="sig-16-b",
    )
    counts_before = snapshot_counts(conn)

    block_fn = _guidance_block()
    apply_fn = _apply_guidance()

    block = block_fn(
        conn, settings, project_id=PROJECT_ID, query="gtoken16"
    )
    assert block.startswith("## Learned guidance"), block
    assert "entryA" in block, block
    assert "other-project-marker16" not in block, "guidance leaked another project's entry"
    markers = [f"entryA{index}" for index in range(7) if f"entryA{index}" in block]
    assert 1 <= len(markers) <= 5, f"top_k=5 default must cap entries: {markers}"

    top2 = block_fn(conn, settings, project_id=PROJECT_ID, query="gtoken16", top_k=2)
    markers_top2 = [f"entryA{index}" for index in range(7) if f"entryA{index}" in top2]
    assert 1 <= len(markers_top2) <= 2, markers_top2

    # tiny budget drops whole entries instead of cutting them in half
    tiny = block_fn(
        conn, settings, project_id=PROJECT_ID, query="gtoken16", top_k=2, max_tokens=1
    )
    assert "entryA" not in tiny, tiny

    # no matching entry / empty query -> empty block
    assert block_fn(conn, settings, project_id=PROJECT_ID, query="no-such-token-16") == ""
    assert block_fn(conn, settings, project_id=PROJECT_ID, query="   ") == ""

    # apply_guidance contract
    baseline = "System prompt baseline"
    assert apply_fn(baseline, "") == baseline
    applied = apply_fn(baseline, block)
    assert applied == baseline + "\n\n" + block.strip()
    assert "entryA" in applied

    # masked content: a secret entry surfaces masked only
    from app.memory.store import MemoryStore

    secret_content = f"gtoken16 entryA-secret api_key: {API_KEY_SENTINEL}"
    secret_row, _created_row = MemoryStore(conn, repository=repo).create(
        PROJECT_ID,
        "convention",
        secret_content,
        source_kind="learning.recurrent_failure",
        provenance={"failure_signature": "sig-16-secret"},
    )
    assert secret_row["id"]
    masked_block = block_fn(conn, settings, project_id=PROJECT_ID, query="gtoken16", top_k=7)
    assert API_KEY_SENTINEL not in masked_block
    assert MASKED_API_KEY in masked_block

    # guidance is read-only: only the explicitly seeded secret row differs.
    # The FTS5 shadow tables (project_memories_fts*) are maintained by triggers when
    # the secret row is created, so compare everything except that index family.
    counts_after = snapshot_counts(conn)
    expected_counts = dict(counts_before)
    expected_counts["project_memories"] = expected_counts.get("project_memories", 0) + 1
    stable = {
        name: value
        for name, value in counts_after.items()
        if not name.startswith("project_memories_fts")
    }
    expected_stable = {
        name: value
        for name, value in expected_counts.items()
        if not name.startswith("project_memories_fts")
    }
    assert stable == expected_stable

    # disabled flag -> empty block, baseline untouched, 0 queries/writes
    conn_off = fresh_db(tmp_path, "ac16off.sqlite")
    seed_project(conn_off, PROJECT_ID)
    app_off, _client_off, settings_off = enabled_app(conn_off, enable=False)
    _create_entry(
        conn_off,
        app_off.state.repository,
        content="gtoken16 entryA0 present but flag is off",
    )
    off_counts = snapshot_counts(conn_off)
    assert block_fn(conn_off, settings_off, project_id=PROJECT_ID, query="gtoken16") == ""
    assert apply_fn(baseline, block_fn(conn_off, settings_off, project_id=PROJECT_ID, query="gtoken16")) == baseline
    assert snapshot_counts(conn_off) == off_counts

    # F-114 synthesis prompt carries the project's guidance block (and only its own)
    seed_site_model(conn, site_model(PROJECT_ID))
    seed_site_model(conn, site_model(OTHER_PROJECT_ID))
    _create_entry(
        conn,
        repo,
        content=f"{FIELD_ID} field_rule guidance-entry-C16 avoid missing required field",
        signature="sig-16-gap-a",
    )
    _create_entry(
        conn,
        repo,
        project_id=OTHER_PROJECT_ID,
        content=f"{FIELD_ID} field_rule guidance-other-project-C16",
        signature="sig-16-gap-b",
    )
    factory = FakeFactory(
        settings,
        {"test_architect": "gpt-4o-mini"},
        default_reply=json.dumps({"cases": []}),
        rules=[(FIELD_ID, gap_reply(FIELD_ID))],
    )
    need_fn("app.learning.coverage_gap", "synthesize_coverage_gaps")(
        conn, settings, repo, factory, project_id=PROJECT_ID, max_targets=1
    )
    texts = factory.call_texts()
    assert len(texts) == 1, texts
    prompt = texts[0]
    assert "## Learned guidance" in prompt, "F-114 prompt must include the guidance block"
    assert "guidance-entry-C16" in prompt
    assert "guidance-other-project-C16" not in prompt

    factory_b = FakeFactory(
        settings,
        {"test_architect": "gpt-4o-mini"},
        default_reply=json.dumps({"cases": []}),
        rules=[(FIELD_ID, gap_reply(FIELD_ID))],
    )
    need_fn("app.learning.coverage_gap", "synthesize_coverage_gaps")(
        conn, settings, repo, factory_b, project_id=OTHER_PROJECT_ID, max_targets=1
    )
    prompt_b = factory_b.call_texts()[0]
    assert "guidance-other-project-C16" in prompt_b
    assert "guidance-entry-C16" not in prompt_b


# ------------------------------------------------------------------ AC-17


def test_ac17_ingest_leaves_healing_patches_runs_and_case_payloads_untouched(tmp_path):
    """F-116 never changes healing_patches status, run verdicts, case payloads or F-045 thresholds."""
    conn = fresh_db(tmp_path, "ac17.sqlite")
    seed_project(conn, PROJECT_ID)
    app, _client, settings = enabled_app(conn)
    repo = app.state.repository
    _dir, refs = _seed_case_run_evidence(
        tmp_path, conn, case_id="TC-17", run_id="RUN-17", name="ev17"
    )
    # a legacy F-045 patch row and a repeat:v1 row must both survive byte-identical
    conn.execute(
        "INSERT INTO healing_patches (id, run_id, case_id, confidence, loop_tier,"
        " old_selector, new_selector, unified_diff, approval_status, created_at)"
        " VALUES ('P-17-LEGACY', 'RUN-17', 'TC-17', 0.9, '2', '#old', '#new',"
        " '--- a\n+++ b\n@@\n', 'PENDING_APPROVAL', '2026-12-22T00:00:00Z')"
    )
    conn.commit()
    _repeat_patch(
        conn,
        patch_id="P-17",
        run_id="RUN-17",
        case_id="TC-17",
        kind="data",
        signature="sig-17",
        target="test_data:promo",
        evidence_refs=refs,
    )

    patch_columns = ["id", "run_id", "case_id", "confidence", "loop_tier", "old_selector",
                     "new_selector", "unified_diff", "approval_status", "created_at"]
    def _rows_of(table: str, cols: list[str]) -> list[tuple[Any, ...]]:
        cursor = conn.execute(f'SELECT {", ".join(cols)} FROM "{table}" ORDER BY id')
        return [tuple(row) for row in cursor.fetchall()]

    patches_before = _rows_of("healing_patches", patch_columns)
    runs_before = _rows_of(
        "execution_runs",
        ["id", "project_id", "case_id", "status", "verdict", "summary_text", "evidence_dir"],
    )
    case_before = case_row(conn, "TC-17")
    tables_before = sorted(table_names(conn))

    from app.agents import recurrent_healer as rh
    from app.browser import self_healing as sh

    assert rh.STREAK_THRESHOLD == 3
    assert rh.ENVELOPE_PREFIX == "repeat:v1:"
    assert rh.PERSIST_DIFF_THRESHOLD == pytest.approx(0.85)
    assert sh.RUN_LOOP_THRESHOLD == pytest.approx(0.65)
    assert sh.PERSIST_DIFF_THRESHOLD == pytest.approx(0.85)

    first = _ingest()(conn, settings, repo, project_id=PROJECT_ID, patch_id="P-17")
    assert _created(first), first
    hook_result = _hook_heal()(
        conn,
        settings,
        repo,
        project_id=PROJECT_ID,
        outcome=_outcome(
            "TC-17", "RUN-17", refs, kind="logic", signature="sig-17-logic", patch_id="P-17-H"
        ),
    )
    assert hook_result.get("status") not in {"disabled", "error"}, hook_result
    assert len(_rows(conn)) == 2

    assert _rows_of("healing_patches", patch_columns) == patches_before
    assert _rows_of(
        "execution_runs",
        ["id", "project_id", "case_id", "status", "verdict", "summary_text", "evidence_dir"],
    ) == runs_before
    case_after = case_row(conn, "TC-17")
    assert case_after["payload_json"] == case_before["payload_json"]
    assert case_after["review_flag"] == case_before["review_flag"] == "VERIFIED"
    assert case_after["last_run_status"] == case_before["last_run_status"]
    assert case_after["script_path"] == case_before["script_path"]
    assert sorted(table_names(conn)) == tables_before, "F-116 must not add tables/DDL"
    assert "learning.recurrent_failure" in str(
        [row["source_kind"] for row in _rows(conn)]
    )
    assert all(
        item["approval_status"] in {"PENDING_APPROVAL"} for item in repo.list_healing_patches()
    ), repo.list_healing_patches()
    assert len(repo.list_healing_patches()) == 2
    assert len(repo.list_case_runs(PROJECT_ID, "TC-17")) == 1
    assert conn.execute("SELECT COUNT(*) FROM llm_usage").fetchone()[0] == 0, "F-116 makes no LLM call"


# ------------------------------------------------------------------ AC-18


def test_ac18_disabled_flag_blocks_ingest_guidance_and_hooks(tmp_path):
    """learning.enabled default false => disabled typed, 0 writes, prompt unchanged."""
    conn = fresh_db(tmp_path, "ac18.sqlite")
    seed_project(conn, PROJECT_ID)
    app, _client, settings = enabled_app(conn, enable=False)
    repo = app.state.repository
    _dir, refs = _seed_case_run_evidence(
        tmp_path, conn, case_id="TC-18", run_id="RUN-18", name="ev18"
    )
    _repeat_patch(
        conn,
        patch_id="P-18",
        run_id="RUN-18",
        case_id="TC-18",
        kind="locator",
        signature="sig-18",
        target="#login",
        evidence_refs=refs,
    )
    counts = snapshot_counts(conn)

    result = _ingest()(conn, settings, repo, project_id=PROJECT_ID, patch_id="P-18")
    assert result.get("status") == "disabled", result
    assert result.get("created") in (0, False) and result.get("entry") is None, result
    assert snapshot_counts(conn) == counts

    outcome = _outcome(
        "TC-18", "RUN-18", refs, kind="logic", signature="sig-18-out", patch_id="P-18-OUT"
    )
    seam_out = _ingest()(conn, settings, repo, project_id=PROJECT_ID, outcome=outcome)
    assert seam_out.get("status") == "disabled", seam_out
    project_out = _ingest_project()(conn, settings, repo, project_id=PROJECT_ID)
    assert project_out.get("status") == "disabled", project_out
    hook_out = _hook_heal()(
        conn, settings, repo, project_id=PROJECT_ID, outcome=outcome, patch_id="P-18"
    )
    assert hook_out.get("status") == "disabled", hook_out
    assert snapshot_counts(conn) == counts

    baseline = "Heal prompt baseline bytes"
    assert _guidance_block()(conn, settings, project_id=PROJECT_ID, query="sig-18") == ""
    guided = _guided_prompt()(
        baseline, conn, settings, project_id=PROJECT_ID, query="sig-18"
    )
    assert guided == baseline, guided

    assert _rows(conn) == []
    assert _rows(conn, OTHER_PROJECT_ID) == []


# ------------------------------------------------------------------ AC-19


def test_ac19_invalid_inputs_are_typed_and_store_errors_never_break_the_host(tmp_path):
    """Insufficient evidence is typed + 0 writes; store failures are advisory typed errors."""
    conn = fresh_db(tmp_path, "ac19.sqlite")
    seed_project(conn, PROJECT_ID)
    seed_project(conn, OTHER_PROJECT_ID)
    app, _client, settings = enabled_app(conn)
    repo = app.state.repository
    _dir, refs = _seed_case_run_evidence(
        tmp_path, conn, case_id="TC-19", run_id="RUN-19", name="ev19"
    )
    _repeat_patch(
        conn,
        patch_id="P-19",
        run_id="RUN-19",
        case_id="TC-19",
        kind="locator",
        signature="sig-19",
        target="#login",
        evidence_refs=refs,
    )
    counts = snapshot_counts(conn)
    ingest = _ingest()

    # unknown patch_id -> typed not_found / insufficient_evidence, no raise, 0 rows
    missing_patch = ingest(conn, settings, repo, project_id=PROJECT_ID, patch_id="P-NOPE")
    assert missing_patch.get("status") in {"not_found", "insufficient_evidence", "error"}, missing_patch
    assert missing_patch.get("status") != "ok" and not _created(missing_patch)
    assert snapshot_counts(conn) == counts

    # patch row whose case belongs to another project -> not_found, 0 rows
    _seed_case_run_evidence(
        tmp_path,
        conn,
        case_id="TC-19B",
        run_id="RUN-19B",
        project_id=OTHER_PROJECT_ID,
        name="ev19b",
    )
    _repeat_patch(
        conn,
        patch_id="P-19-B",
        run_id="RUN-19B",
        case_id="TC-19B",
        kind="logic",
        signature="sig-19-b",
        target="step:1",
        evidence_refs=refs,
    )
    foreign = ingest(conn, settings, repo, project_id=PROJECT_ID, patch_id="P-19-B")
    assert foreign.get("status") in {"not_found", "insufficient_evidence", "error"}, foreign
    assert not _created(foreign)
    assert len(_rows(conn, PROJECT_ID)) == 0 and len(_rows(conn, OTHER_PROJECT_ID)) == 0

    # insufficient evidence variants (no refs / malformed ref / unresolvable ref)
    bad_outcomes = [
        _outcome("TC-19", "RUN-19", [], kind="logic", signature="sig-19-e1"),
        _outcome("TC-19", "RUN-19", [{}], kind="logic", signature="sig-19-e2"),
        _outcome(
            "TC-19",
            "RUN-19",
            [{"file": "missing.log", "sha256": "0" * 64}],
            kind="logic",
            signature="sig-19-e3",
        ),
    ]
    for bad in bad_outcomes:
        result = ingest(conn, settings, repo, project_id=PROJECT_ID, outcome=bad)
        assert result.get("status") in {"insufficient_evidence", "not_found", "error"}, result
        assert result.get("status") != "ok" and not _created(result), result

    # missing classification -> typed error, no entry
    no_kind = _outcome(
        "TC-19", "RUN-19", refs, kind=None, signature="sig-19-nokind", target="step:1"
    )
    result = ingest(conn, settings, repo, project_id=PROJECT_ID, outcome=no_kind)
    assert result.get("status") in {"insufficient_evidence", "not_found", "error"}, result
    assert not _created(result)
    assert len(_rows(conn)) == 0, _rows(conn)

    # store failure inside the hook -> typed error dict, never raises, no partial rows
    failing = _FailWriteRepo(repo)
    hook = _hook_heal()
    stored_outcome = _outcome(
        "TC-19", "RUN-19", refs, kind="logic", signature="sig-19-store", patch_id="P-19-S"
    )
    hook_result = hook(
        conn, settings, failing, project_id=PROJECT_ID, outcome=stored_outcome, patch_id="P-19"
    )
    assert isinstance(hook_result, dict), hook_result
    assert hook_result.get("status") == "error", hook_result
    assert hook_result.get("error") or hook_result.get("code"), hook_result
    assert len(_rows(conn)) == 0
    patches_after = repo.list_healing_patches()
    assert len(patches_after) == 2 and all(
        item["approval_status"] == "PENDING_APPROVAL" for item in patches_after
    )

    # seam store failure must not leave partial rows either
    try:
        seam = ingest(
            conn, settings, failing, project_id=PROJECT_ID, outcome=stored_outcome
        )
    except Exception as exc:  # noqa: BLE001 - seam may raise; host hook is the safe entry
        seam = {"status": "error", "error": str(exc)}
    assert seam.get("status") == "error" or not _created(seam), seam
    assert len(_rows(conn)) == 0

    # guidance store failure inside the hook is advisory too (never raises)
    from app.memory.store import MemoryStore

    orig_list = MemoryStore.list

    def _broken_list(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("guidance store exploded")

    MemoryStore.list = _broken_list
    try:
        baseline = "Heal prompt baseline bytes"
        guided = _guided_prompt()(
            baseline, conn, settings, project_id=PROJECT_ID, query="sig-19"
        )
        assert guided == baseline or (
            isinstance(guided, dict) and guided.get("status") == "error"
        ), guided
    finally:
        MemoryStore.list = orig_list
    assert len(_rows(conn)) == 0
    assert conn.execute("SELECT COUNT(*) FROM llm_usage").fetchone()[0] == 0

    # after the failures, a valid run still works and re-running is idempotent
    good = ingest(conn, settings, repo, project_id=PROJECT_ID, patch_id="P-19")
    assert _created(good), good
    assert len(_rows(conn)) == 1
    rerun = ingest(conn, settings, repo, project_id=PROJECT_ID, patch_id="P-19")
    assert not _created(rerun), rerun
    assert len(_rows(conn)) == 1


# ------------------------------------------------------------------ AC-20


def test_ac20_route_token_gate_masking_project_scope_and_settings(tmp_path, monkeypatch):
    """Route: 401 before DB, 422 body extra, masked project-scoped entries, no LLM/usage, bool setting."""
    harness = harness_env(tmp_path, monkeypatch, "ac20")
    try:
        conn = harness.conn
        seed_project(conn, PROJECT_ID)
        seed_project(conn, OTHER_PROJECT_ID)

        # --- token gate on both routes before any DB read
        from app.memory.store import MemoryStore

        def _bomb(*args: Any, **kwargs: Any) -> Any:
            raise AssertionError("DB/read reached before the loopback token gate")

        orig_mem_list = MemoryStore.list
        orig_cases = harness.app.state.repository.list_project_test_cases
        MemoryStore.list = _bomb
        harness.app.state.repository.list_project_test_cases = _bomb
        try:
            r_no = harness.client.post(f"{ROUTE}", json={"project_id": PROJECT_ID})
            r_bad = harness.client.post(
                ROUTE,
                json={"project_id": PROJECT_ID},
                headers={"Authorization": "Bearer wrong-20"},
            )
            r_get = harness.client.get(f"/projects/{PROJECT_ID}/learning")
        finally:
            MemoryStore.list = orig_mem_list
            harness.app.state.repository.list_project_test_cases = orig_cases
        for resp in (r_no, r_bad, r_get):
            assert resp.status_code == 401, resp.text[:300]
            assert "bearer" in resp.headers.get("www-authenticate", "").lower(), resp.headers
        assert harness.net.count() == 0

        # --- schema key boolean/non-secret with 422 + audit contract
        spec = setting_spec(ENABLED_KEY)
        assert spec.type == "bool" and spec.default is False and spec.secret is False
        schema = harness.get("/settings/schema")
        assert schema.status_code == 200 and ENABLED_KEY in schema.text
        before = row_counts(conn)
        bad = harness.set_setting(ENABLED_KEY, "wrong-type")
        assert bad.status_code == 422, bad.text[:300]
        assert row_counts(conn) == before
        good = harness.put_setting_value(ENABLED_KEY, True)
        assert good.status_code == 200, good.text[:300]
        assert row_counts(conn) == (before[0] + 1, before[1] + 1)

        # --- data: project A patch (secret in signature), project B patch, other-project entry
        _dir, refs = _seed_case_run_evidence(
            tmp_path, conn, case_id="TC-20A", run_id="RUN-20A", name="ev20a"
        )
        _dir_b, refs_b = _seed_case_run_evidence(
            tmp_path,
            conn,
            case_id="TC-20B",
            run_id="RUN-20B",
            project_id=OTHER_PROJECT_ID,
            name="ev20b",
        )
        secret_sig = f"sig-20a-{API_KEY_SENTINEL}"
        _repeat_patch(
            conn,
            patch_id="P-20A",
            run_id="RUN-20A",
            case_id="TC-20A",
            kind="locator",
            signature=secret_sig,
            target="#checkout",
            evidence_refs=refs,
        )
        _repeat_patch(
            conn,
            patch_id="P-20B",
            run_id="RUN-20B",
            case_id="TC-20B",
            kind="logic",
            signature="sig-20b",
            target="step:1",
            evidence_refs=refs_b,
        )
        _repeat_patch(
            conn,
            patch_id="P-20C",
            run_id="RUN-20A",
            case_id="TC-20A",
            kind="data",
            signature="sig-20c",
            target="test_data:coupon",
            evidence_refs=refs,
        )
        other_entry, _created_other = MemoryStore(
            conn, repository=harness.app.state.repository
        ).create(
            OTHER_PROJECT_ID,
            "fact",
            "other-project-recurrent-marker-20",
            source_kind="learning.recurrent_failure",
            provenance={"failure_signature": "sig-other-20"},
        )

        # body extra field is rejected (extra="forbid")
        bad_body = harness.post(
            ROUTE,
            json={"project_id": PROJECT_ID, "patch_id": "P-20A", "unexpected": True},
        )
        assert bad_body.status_code == 422, bad_body.text[:300]

        # happy path with patch_id
        resp = harness.post(
            ROUTE, json={"project_id": PROJECT_ID, "patch_id": "P-20A"}
        )
        assert resp.status_code == 200, resp.text[:300]
        body = resp.json()
        assert _created(body), body
        assert API_KEY_SENTINEL not in resp.text, "raw sentinel echoed in the response"
        rows_a = _rows(conn, PROJECT_ID)
        assert len(rows_a) == 1, rows_a
        stored = rows_a[0]
        assert stored["kind"] == "selector", stored
        assert API_KEY_SENTINEL not in stored["content"]
        assert API_KEY_SENTINEL not in stored["provenance_json"]
        assert MASKED_API_KEY in stored["content"], stored["content"]
        assert body.get("entry", {}).get("id") == stored["id"] or _entry_id(body) == stored["id"]
        assert harness.usage_rows() == [], "F-116 must not write llm_usage rows"
        assert harness.net.count() == 0, "F-116 must not call any LLM"

        # cross-project patch id under project A -> typed 404/not_found, 0 cross-project writes
        cross = harness.post(
            ROUTE, json={"project_id": PROJECT_ID, "patch_id": "P-20B"}
        )
        assert cross.status_code in {404, 422}, cross.text[:300]
        assert [row["id"] for row in _rows(conn, OTHER_PROJECT_ID)] == [other_entry["id"]]
        assert len(_rows(conn, PROJECT_ID)) == 1

        # project B ingests its own patch only (its pre-seeded entry is untouched)
        resp_b = harness.post(
            ROUTE, json={"project_id": OTHER_PROJECT_ID, "patch_id": "P-20B"}
        )
        assert resp_b.status_code == 200, resp_b.text[:300]
        rows_b = _rows(conn, OTHER_PROJECT_ID)
        assert len(rows_b) == 2, rows_b
        assert other_entry["id"] in {row["id"] for row in rows_b}

        # body without patch_id iterates this project's remaining repeat rows only
        resp_all = harness.post(ROUTE, json={"project_id": PROJECT_ID})
        assert resp_all.status_code == 200, resp_all.text[:600]
        rows_a = _rows(conn, PROJECT_ID)
        assert len(rows_a) == 2, rows_a  # P-20A already ingested + P-20C
        assert any(row["kind"] == "fact" for row in rows_a)
        assert len(_rows(conn, OTHER_PROJECT_ID)) == 2

        # masking + project scope on the listing route
        listing = harness.get(f"/projects/{PROJECT_ID}/learning")
        assert listing.status_code == 200, listing.text[:300]
        text = listing.text
        assert API_KEY_SENTINEL not in text
        assert stored["id"] in text
        assert other_entry["id"] not in text
        assert "other-project-recurrent-marker-20" not in text

        # healing_patches status untouched by all route calls
        patches = harness.app.state.repository.list_healing_patches()
        assert len(patches) == 3
        assert all(item["approval_status"] == "PENDING_APPROVAL" for item in patches), patches

        # product DB rows carry no raw sentinel (seeded input rows are excluded).
        # healing_patches is a seeded read-only input fixture whose P-20A payload holds
        # the raw signature on purpose; F-116 must never rewrite it (asserted above).
        db_text = all_text(conn, skip=SEEDED_INPUT_TABLES + ("healing_patches",))
        assert API_KEY_SENTINEL not in db_text
    finally:
        harness.close()
