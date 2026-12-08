"""Unit tests for M-003 ingestion: intent router (Q-01), chunker & D-04 keys, parsers."""
from __future__ import annotations

import pytest

from app.ingestion.chunker import (
    batch_key,
    chunk_markdown,
    estimate_tokens,
    plan_batches,
    step_key,
)
from app.ingestion.intent_router import IntentMode, ModeNotEnabledError, route
from app.ingestion.parsers import (
    UnsupportedSourceError,
    parse_markdown,
    parse_source,
    parse_text,
)


# --- Intent router (Q-01) ---

def test_intent_mode_enum_has_exactly_four_registered_modes():
    assert {m.value for m in IntentMode} == {
        "chat_quick_case",
        "doc_ingest_and_generate",
        "sync_and_automate",
        "execute_and_heal",
    }


@pytest.mark.parametrize(
    "mode",
    [IntentMode.CHAT_QUICK_CASE, "chat_quick_case",
     IntentMode.DOC_INGEST_AND_GENERATE, "doc_ingest_and_generate"],
)
def test_route_accepts_enabled_gd1_modes(mode):
    assert route(mode) in {IntentMode.CHAT_QUICK_CASE, IntentMode.DOC_INGEST_AND_GENERATE}


@pytest.mark.parametrize("mode", [IntentMode.SYNC_AND_AUTOMATE, IntentMode.EXECUTE_AND_HEAL])
def test_route_raises_not_enabled_naming_the_mode(mode):
    with pytest.raises(ModeNotEnabledError) as exc:
        route(mode)
    message = str(exc.value)
    assert "NOT_ENABLED" in message
    assert mode.value in message  # the error names the refused mode (Q-01)


def test_route_unknown_mode_raises_value_error():
    # AC-11: an unregistered string is an input error before any mode-specific work;
    # it must not degrade into a GĐ1 mode nor masquerade as a phase refusal.
    with pytest.raises(ValueError) as exc:
        route("not_a_registered_mode")
    assert not isinstance(exc.value, ModeNotEnabledError)


# --- Chunker: token estimate & heading chunking (§3 Bước 2) ---

def test_estimate_tokens_is_chars_over_four():
    assert estimate_tokens("12345678") == 2
    assert estimate_tokens("1234567") == 1
    assert estimate_tokens("") == 0


def test_chunk_markdown_splits_on_headings_with_section_paths():
    doc = (
        "preamble text\n"
        "# Tiêu đề\nintro\n"
        "## Mục 1\nbody one\n"
        "### Mục 1.1\nbody two\n"
        "## Mục 2\nbody three"
    )
    chunks = chunk_markdown(doc)
    assert [c.section_path for c in chunks] == [
        "", "# Tiêu đề", "## Mục 1", "### Mục 1.1", "## Mục 2"
    ]
    assert chunks[0].content == "preamble text"
    assert chunks[1].content == "# Tiêu đề\nintro"
    assert chunks[2].content == "## Mục 1\nbody one"
    assert chunks[3].content == "### Mục 1.1\nbody two"
    assert chunks[4].content == "## Mục 2\nbody three"
    assert all(c.token_estimate == estimate_tokens(c.content) for c in chunks)


def test_chunk_markdown_without_headings_returns_single_chunk():
    chunks = chunk_markdown("plain text only")
    assert len(chunks) == 1
    assert chunks[0].section_path == ""
    assert chunks[0].content == "plain text only"


def test_chunk_markdown_empty_returns_no_chunks():
    assert chunk_markdown("") == []
    assert chunk_markdown("   \n  ") == []


# --- Batch planning (§3 Bước 3: 15–25 cases/batch) ---

def test_plan_batches_small_input_single_batch():
    assert plan_batches(0) == []
    assert plan_batches(10) == [10]
    assert plan_batches(25) == [25]


def test_plan_batches_balanced_and_exact_max():
    assert plan_batches(40) == [20, 20]
    assert plan_batches(50) == [25, 25]


@pytest.mark.parametrize("n", range(26, 200, 7))
def test_plan_batches_never_exceeds_max_and_preserves_total(n):
    batches = plan_batches(n)
    assert batches
    assert sum(batches) == n  # total preserved
    assert all(b <= 25 for b in batches)  # hard ceiling


@pytest.mark.parametrize("n", range(30, 200, 5))
def test_plan_batches_respects_min_floor_when_ceiling_allows(n):
    assert all(b >= 15 for b in plan_batches(n))


# --- D-04 deterministic idempotency keys ---

def test_batch_key_deterministic_and_content_sensitive():
    k1 = batch_key("doc-1", 0, "nội dung A")
    k2 = batch_key("doc-1", 0, "nội dung A")
    k3 = batch_key("doc-1", 0, "nội dung B")
    k4 = batch_key("doc-1", 1, "nội dung A")
    assert k1 == k2  # same input -> same key
    assert k1 != k3 and k1 != k4
    assert len(k1) == 64 and all(c in "0123456789abcdef" for c in k1)


def test_step_key_deterministic_and_chained_from_batch_key():
    bk = batch_key("doc-1", 2, "content")
    assert step_key(bk, 0, "generate_cases") == step_key(bk, 0, "generate_cases")
    assert step_key(bk, 0, "generate_cases") != step_key(bk, 1, "generate_cases")
    assert step_key(batch_key("doc-1", 2, "content"), 0, "generate_cases") == step_key(
        bk, 0, "generate_cases"
    )


# --- Minimal parsers ---

def test_parse_text_minimal_contract():
    assert parse_text("abc") == {"kind": "text", "content": "abc"}


def test_parse_markdown_minimal_contract():
    assert parse_markdown("# t") == {"kind": "markdown", "content": "# t"}


def test_parse_then_chunk_yields_same_section_paths():
    # AC-23: parsing must not disturb what the chunker sees — chunking the parsed
    # content yields the same sections as chunking the raw document.
    doc = (
        "preface line\n"
        "# Heading A\nalpha\n"
        "## Heading B\nbeta\n"
        "### Heading C\ngamma"
    )
    parsed = parse_markdown(doc)
    assert parsed["kind"] == "markdown"
    raw_chunks = chunk_markdown(doc)
    parsed_chunks = chunk_markdown(parsed["content"])
    assert [c.section_path for c in parsed_chunks] == [c.section_path for c in raw_chunks]
    assert [c.content for c in parsed_chunks] == [c.content for c in raw_chunks]


def test_parse_source_refuses_unsupported_formats():
    # AC-22: a source_type outside the GĐ1 parser set is refused as unsupported and never
    # degraded to {"kind": "text"}; the two GĐ1 sources still dispatch to their parsers.
    for source_type in ("docx", "pdf", "xlsx", "csv", "openapi", "code", "image"):
        with pytest.raises(UnsupportedSourceError) as exc:
            parse_source(source_type, "raw bytes")
        assert exc.value.source_type == source_type  # the refusal names the refused value
    assert parse_source("markdown", "# t") == {"kind": "markdown", "content": "# t"}
    assert parse_source("chat", "hi") == {"kind": "text", "content": "hi"}


# --- AC-24 (Must, owned by M-002 F-006): the persisted closed set ---------------

@pytest.mark.xfail(
    strict=True,
    reason="AC-24 unmet in persistence: source_documents.source_type has no closed-set "
    "CHECK (M-002 F-006) and the repository forwards the caller's value. When the "
    "constraint lands this test must pass and the marker must be deleted.",
)
def test_ac24_persisted_source_type_enforces_closed_set(tmp_path):
    """AC-24: a source_type outside the §4.1 set is refused when the row is written."""
    import sqlite3

    from app.repository.repo import Repository
    from app.storage import initialize_schema, open_connection

    conn = open_connection(tmp_path / "ac24.db")
    initialize_schema(conn)
    try:
        ddl = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='source_documents'"
        ).fetchone()[0]
        assert "CHECK" in ddl.upper(), "no closed-set CHECK on source_documents"

        conn.execute(
            "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
            ("P1", "P1", "2026-11-30T00:00:00Z", "2026-11-30T00:00:00Z"),
        )
        conn.commit()
        repo = Repository(conn)
        try:
            repo.add_document_chunks(
                {"id": "D-BAD", "project_id": "P1", "title": "t", "source_type": "yaml"}, []
            )
        except sqlite3.IntegrityError:
            pass  # the closed-set constraint rejected the row
        else:
            leaked = conn.execute(
                "SELECT COUNT(*) FROM source_documents WHERE source_type = 'yaml'"
            ).fetchone()[0]
            assert leaked == 0, "an out-of-set source_type reached persistence"
    finally:
        conn.close()
