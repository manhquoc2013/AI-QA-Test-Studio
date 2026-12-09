---
feature-id: M-012
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-09
reviewed-revision: 428532f80db92eaf845de20e0e9165894aa81bb8
restamped-from: 7816ffd022671b3696bc45b778c8cd05978e8cc1
supersedes: 06-security-review.md @ c0aea76c / 06-security-review.md (round 1: Changes-requested)
---
## Scope
**Surface at 7816ffd0** (code identical at 428532f80 — see the restamp note below). Re-judged: `app/evidence/store.py:75-111` (new gate), `app/security/{secrets,secret_masker}.py` (chunked scan, ref namespace, catalogue), `app/data/providers/__init__.py` (fail-closed env gate, key-aware row scan, `mask_value` persistence, `teardown_receipt`), `app/schemas/test_data.py:62-73` (length-prefixed seed key), `app/repository/lease_repository.py`, `app/data/lease.py:100-160`, `app/storage/migrations.py:202-237` (LOCKED/REVOKED/`teardown_receipt`). Oracles read: `tests/test/test_scan_chunks.py` (**5 nodes, not the 7 my brief named**), `tests/test/test_account_revoke.py:93-125`, `tests/test/test_secret_ref_scan.py:318-353`, `tests/test_evidence_store.py`.
**Restamp note (428532f80).** `git diff 7816ffd0..HEAD -- services/` → **1 file, +8/-0: `services/agent-orchestrator/tests/test/test_secret_ref_scan.py` [14.1] lines 333-346**. No `app/` file changed (the lanes' claim holds for product code; the diff is not literally empty). The single hunk adds a node asserting a DSN pasted into the ref position is redacted (`"TopSecret-Pw-77" not in str(dsn_ref.value)`), which narrows D7 to its remaining half — the shape-less literal still echoed at `:334`. No verdict, residual or owner changes.
**Checklist.** ASVS 5.0 **L2** — V1/V2/V7/V8/V10/V12/V15/V16 (V4 N/A: one local OS user, Q-04). OWASP Top 10:2025 coverage check A01/A02/A03/A04/A08/A09. OWASP GenAI **LLM Top 10 2026** (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/): no LLM call in M-012; LLM02 residual only once `datasets.rows_json` reaches an M-004 prompt (out of this module's scope). Canonical intel not named in the brief ⇒ intel-drift N/A.
**Trust boundaries re-traced.** TB-1 provider/target row → `provision` → `datasets.rows_json`; TB-2 `secret_ref` → `parse_secret_ref`/`resolve_secret` → store; TB-3 `acquire`/`renew`/`revoke` → `write_tx` → `one_live_lease`; TB-4 evidence bytes → `EvidenceStore.record` → reviewer/LLM. All four now carry a control on the path.
**Out of scope.** M-013 run pipeline (no consumer of `resolve_secret` yet), M-006 store internals beyond the gate, M-011 generator, secret-store admin/rotation, dependency advisories (no feed held) and git-history secret scan (no shell in this seat: **not checked**).
## Findings — R1-R8 re-judged
| ID | Boundary | Status at 7816ffd0 | Evidence (file:line) | Residual |
|---|---|---|---|---|
| R1 | TB-4 | **Closed** | Gate before the write: `store.py:88-99` calls `assert_clean_text(text, relative)` then `write_bytes`; `secrets.py:254-258`; oracle `test_account_revoke.py:93-105` asserts the raise **and** `list_evidence(...) == []` (no manifest, no file) | fail-open on undecodable bytes (`store.py:90-93`) — D5 |
| R2 | TB-1 | **Closed** | `_DB_URI_RE` now `redis\|rediss\|mssql\|amqp\|amqps` and no left `\b` (`secret_masker.py:57-63`); `_KEY_PLACEHOLDER` 21 keys incl. `refresh_token`/`client_secret`/`session`/`sessionid`/`authorization`/`cookie`/`access_token` (`:96-118`); rows refused key-aware (`providers/__init__.py:64-71`) and persisted through `mask_value` (`:142-149`); oracle `test_account_revoke.py:118-123` | `provision` ignores a caller `dataset_key` — D3 |
| R3 | TB-2 | **Closed for `env://`, open for `keyring://`** | `ENV_KEY_PREFIXES`/`ENV_KEY_DENY` reject `QA_ORCH_TOKEN` (`secrets.py:27-28,95-99,108-109`); oracle `test_account_revoke.py:128`. No keyring allowlist: `parse_secret_ref` accepts any `keyring://…` (`secrets.py:93-100`) | D2 |
| R4 | TB-4 | **Closed** | `_scan_file` 1 MiB chunks, 512 B carry, `base` accounting (`secrets.py:213-245`); `test_scan_chunks.py` 5 nodes: 2 MiB glued tail, 5 MiB tail, boundary straddle, short final chunk, clean bundle | literals >512 B straddling a boundary — D6; offset drift on non-UTF-8 (`:225`) |
| R5 | TB-1 | **Closed** | `if environment not in allowed: raise ProviderNotAllowedError` (`providers/__init__.py:111-114`) — empty set now fails closed | none |
| R6 | TB-2 | **Closed for credential shapes, open for bare literals** | `_echo = mask(str(value))` on all five raise sites (`secrets.py:78,84,90,94,97,103-105`), so Bearer/JWT/DSN literals are redacted; the new `[14.1]` node pins the DSN case | a shape-less literal (`hunter2`) is still echoed; the AC-23 oracle asserts the echo (`test_secret_ref_scan.py:334`) — D7 |
| R7 | TB-3 | **Open (unchanged, Low)** | `_current` still compares a caller-supplied `holder_id` (`lease.py:132-140`); no minting site | D1 |
| R8 | TB-1 | **Closed** | Length-prefixed fields (`test_data.py:66-73`), so no `"\|"` boundary shift | none |
| CR | TB-3 | Schema items from the code review verified fixed | `accounts.status` includes `LOCKED` (`migrations.py:207`); `account_leases` `RELEASED/EXPIRED/REVOKED` (`:214`); `datasets.teardown_receipt` persisted (`:233`, written at `providers/__init__.py:194,211`) | none (code-reviewer's lane) |
## Residual risks (no AC anchor; owner + oracle)
| ID | Residual | Severity | Owner | Closure oracle |
|---|---|---|---|---|
| D1 | `holder_id` is caller-asserted, not issued — a run that learns another's id can renew/release it (CWE-639) | Low (`AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:L/VA:N`) — same-OS-user DB read already grants full control (Q-04) and the API is loopback-only (`server.py:288`) | backend-developer | `assert not hasattr(LeaseService, "_issue")` → a minted `holder_id` (run_id + 128-bit random) lands in `lease.holder_id`; a guessed id still yields `NotLeaseHolderError` |
| D2 | `keyring://` namespace unbounded: `keyring://GitHub/user` still opens a host secret (`data/secrets.py:52-54`) | Low — no consumer of `resolve_secret` in `app/` yet (grep: definitions only) | backend-developer, before M-013 wires provider login | `parse_secret_ref("keyring://Chrome/Default")` → `InvalidSecretRefError`; `keyring://qa/…` still resolves (matches `test_secret_ref_scan.py:351`, was `:343`) |
| D3 | `provision` derives its own key and silently ignores `contract.dataset_key` (`providers/__init__.py:117`) | Low — fail-safe direction (a caller cannot hijack another case's dataset), but the contract field is inert | backend-developer + business-analyst | either the field is removed from the closed schema or `normalise_contract` refuses a non-matching `dataset_key` |
| D4 | `ENV_KEY_PREFIXES = ("QA_","TEST_","E2E_")` is broad — any future `QA_*` host secret is openable unless it also matches `ENV_KEY_DENY` | Low | backend-developer | an explicit `QA_TD_*` prefix plus the existing deny list; `env://QA_APP_FOO` and `env://QA_ORCH_TOKEN` both refused |
| D5 | The pre-write gate is skipped for a payload that is not valid UTF-8 (`store.py:90-93`) and for true binary blobs | Low — the gated path is the JSON/text bundle; triggering needs one invalid byte **and** a credential in the same file | backend-developer | `record(data=b'\xff' + b'authorization: Bearer eyJ…')` raises `SecretLeakDetectedError`; `record` of a PNG still succeeds |
| D6 | Literals longer than `CHUNK_OVERLAP` (512 B) split exactly on a 1 MiB boundary are missed — a PEM key is the real case | Low — needs that exact alignment | backend-developer | `test_scan_chunks.py`: PEM straddling `1 MiB - len/2` raises; carry becomes `max(512, 4096)` |
| D7 | `_echo` redacts only recognisable shapes, so a bare password in `secret_ref` is echoed into the error and its `__cause__` chain; the AC-23 oracle pins that echo (`test_secret_ref_scan.py:334`) — the DSN case is now covered by `[14.1]`, the shape-less literal is not | Low (CWE-532) | backend-developer + qa-engineer | error names the shape/offset only ("not a ref: no scheme://"); oracle updated in the same change |
## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| `api_seed` writing real data at `prod` (design S4) | AC-10 mandates it ("`api_seed` vẫn được phép ở mọi môi trường"); the conflict with F-042:103 is a requirement question, already escalated and unchanged by this revision | `F-042/feature-brief.md:77-79,103`; `test_data_providers.py:294-299` |
| SQL/DDL injection in the new stores | Parameterised DML, closed column tuples; `scan_db`'s built identifiers come from `PRAGMA table_info` on our own single-writer file | `lease_repository.py:30-83`; `providers/__init__.py:151-169`; `secrets.py:147-190` |
| Masker corrupting a `secret_ref` into a placeholder | No key/pattern matches `env://`/`keyring://`; AC-24 round-trip stays green, and the new clean-bundle node asserts it at 2 MiB | `secret_masker.py:57-118`; `test_scan_chunks.py:53-57`; `test_account_revoke.py:107-115` |
## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| none | — | No Critical or High open; R1-R6 and R8 closed with code plus oracle, SCHEMA closed. Residuals D1-D7 are Low with owners and oracles above. |
