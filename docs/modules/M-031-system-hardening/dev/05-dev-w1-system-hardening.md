# M-031 W1 dev report — system hardening (F-102, F-103, F-104) — rework after 08-review
## Work orders delivered
- WO-m031-f102-gate-parity → implemented; rework R2: header comment em dash replaced by ASCII hyphen (script stays ASCII-only for PS 5.1).
- WO-m031-f103-retention-prune → implemented; rework B1: `_running_campaign_ids` catches only `sqlite3.OperationalError`, returns `set()` solely on "no such table", else raises `EvidenceError` so `maintenance_run` emits `maintenance_error` exit 2 before any deletion (fail closed).
- WO-m031-f104-residual-readiness → implemented; rework R3: `_SHA256_PIN.fullmatch` rejects 64-hex + trailing newline before any network call; R4: register R-1 anchor now `main.rs:1060-1089` re-check block, `/healthz` factory path corrected to `app/llm/factory.py` (QA w2 note).
## Files changed (this rework)
services/agent-orchestrator/app/evidence/store.py (B1); app/mcp/provision.py (R3); scripts/test-all.ps1 (R2); docs/modules/M-031-system-hardening/issues/RESIDUAL-hardening-status.md (R4 + factory path); this report. Earlier work-order files unchanged.
## Checks run on current tree (all green)
- Exact-file pytest bundle (cwd services/agent-orchestrator) receipt run_call_02_ET_md6PAdg4SfkUVxgURIfp2502: 60 passed / 0 failed, exit 0.
- `python -m ruff check app tests` exit 0 (All checks passed); `python scripts/check_layers.py` exit 0 (196 files, imports clean).
- `cargo fmt --all -- --check` exit 0; `cargo clippy --workspace --all-targets -- -D warnings` exit 0; `cargo check --workspace --all-targets` exit 0.
- Scratch verify_b1.py exit 0: campaigns without `status` column → CLI exit 2 `maintenance_error`, evidence intact; absent campaigns table → candidates [`RUN-1`], `RUN-BAD-TS` skipped `invalid_timestamp`.
- Scratch verify_rework.py exit 0: test-all.ps1 ASCII-only; pins "", not-a-digest, 63/65 hex, 64-hex+newline, non-hex rejected with 0 urlopen and 0 `.part`.
## Data and contract changes
No migration: migrations.py 0 diff, SCHEMA_VERSION == 8. Additive `storage.retention.days` + `storage.retention.max_bundles_per_project` in SHIPPED_SETTING_KEYS (rollback: drop tuple and merge line). No DB rows deleted. Unchanged: `qa-studio maintenance prune` flags/exits, residual register rows.
## Method
OD-1..OD-6 as designed. B1 aligns the campaigns read with `skills_router._registered_roots` (tolerate only absent table; fail closed otherwise) so the `running_campaign` protection cannot be disabled by a schema/read error.
## Open risks
- R1 (recommendation): qa-engineer owns adding `invalid_layout`/`invalid_timestamp` oracle cases to test_retention_prune.py; production implements both (Reviewer R1).
- QA/test seat owns phase-2 `cargo test --workspace` (AC-11) and `scripts/test-all.ps1` on the final handoff.
