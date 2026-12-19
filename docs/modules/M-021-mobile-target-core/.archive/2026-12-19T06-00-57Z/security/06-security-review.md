---
feature-id: M-021
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-19T06:05:00Z
module: M-021 Mobile & Target Core
covers: F-074..F-077 (AC-1..AC-25), threat model rev 2 TM-1..TM-8
---

# Security review — M-021 Mobile & Target Core

## Scope
Surface (realized at `2a1d43239`): `app/targets/{errors,envelope,core,store,web,android,ios,mobile_evidence,cli}.py`, `app/api/targets_router.py` (mounted `server.py:414` behind `_require_settings_token`), `TARGET_SETTING_KEYS` (`settings/registry.py:391-397`, default false), v7 migration (`migrations.py:36,413-515`), `evidence/store.py:154,228-252`, `campaigns/service.py:297-311,444-469`. Checklist: **OWASP ASVS 5.0 Level 2** (V2, V4, V5, V8, V13, V14, V15, V16); OWASP Top 10:2025 coverage check; GenAI LLM Top 10 2026 (no model call; data path reaches LLM02/LLM06/LLM10 only).
Boundaries traced: TB-1 loopback → `/targets/*` → core → SQLite/evidence; TB-2 device/UI content → parser → envelope → evidence; TB-3 orchestrator → `adb`/`axe`/`xcrun simctl`; TB-4 v6→v7 migration; TB-5 evidence write → filesystem.
Method/evidence: source-read of the realized files above + QA wave-2 receipts on `2a1d43239` (four target files 26 passed `run_call_01_SCvMN4L6y9K048aTlHID5005`; 22-file sweep 207 passed `run_call_04_1RsaE5BDWltXLUAq2Ssr5914`; white-box gate pass). This seat executed nothing (no shell); confidence ceiling medium. Out of scope: `adb`/`axe`/`simctl` binaries, frozen `a11y_snapshot.py`/`secret_masker.py`, pre-existing MCP lifespan spawn, M-022/M-023/M-027, pre-existing prompt builder. Intel: none listed — `intel-drift: n/a`.
Threat-model reconciliation: TM-1..TM-6 closed in source (body cap 413 pre-parse `targets_router.py:50-73`; config masked at rest `store.py:104`; project-scoped profile lookup `store.py:67-71`,`core.py:127-130`; `_SERIAL_RE`/`_APP_REF_RE`/`_SHELL_META` `android.py:24-28,61-64`, `ios.py:24-27`; `_XML_DECL_GUARD` `android.py:27`). TM-8 closed: shared `app.state.target_snapshots` (`targets_router.py:76-85`), cap 128 + eviction (`core.py:18,178-195`), project check on act (`core.py:260-263`). TM-7 memory half closed: streaming `Popen` + `_read_bounded` kill at 1 MiB (`android.py:198-277`, `ios.py:171-250`); its timeout half is open as SEC-R-1.

## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Path, preconditions and compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| SEC-R-1 | TB-3 | **TM-7 residual: the 15 s timeout never fires during the blocking read** — `_read_bounded` calls `stream.read(65536)` synchronously with no deadline, stdout drained to EOF before stderr (`android.py:259-269`, `ios.py:232-242`); `proc.wait(timeout=15)` runs only afterwards, so a hung tool/device (or stderr-pipe deadlock) blocks forever. Route handlers are `async def` calling the sync adapter on the event loop (`targets_router.py:110-143`), so a hung tool stalls every orchestrator route. (CWE-400, CWE-833) | `AV:L/AC:L/AT:P/PR:L/UI:N/VC:N/VI:N/VA:L/SC:N/SI:N/SA:N` — **Low, open** | Path: opt-in enabled → `/targets/snapshot` or `act` → `Popen` → blocking `read`. Preconditions: `targets.enabled=true` (default false), device/tool present and unresponsive/hostile. Compensating: 1 MiB byte cap + child kill proven (`test_ac12`/`test_ac18`); opt-in default off; stderr masked/truncated. Downgrade record: cap and opt-in proven, timeout gap is the unmitigated part. | Run the adapter call off the event loop (`run_in_threadpool`) and bound the read with a monotonic deadline (reader thread/select + kill at expiry, drain stdout and stderr concurrently); keep the 1 MiB cap. | backend-developer (WO-F075/F-076) |
| SEC-R-2 | TB-1 | **Project binding on `act` is skipped when the body omits `project_id`** — `core.py:260-263` compares `owner != project_id` only when `project_id is not None`; `targets_router.py:138` passes `body.get("project_id")`, optional, so `POST /targets/act {snapshot_id, ref, action}` (design D-3 shape) can act on a snapshot registered by another project. (CWE-639) | `AV:L/AC:H/AT:P/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N` — **Low, open** | Path: holder of the per-launch bearer token with a known 64-bit `snapshot_id` (128-entry registry) acts across projects. Preconditions: same single local-user token (no privilege boundary, scoping integrity only), unguessable 16-hex id. Compensating: one token per launch = one user; random ids; D-3 body has no `project_id`. | Derive the acting project from the snapshot entry/profile, or make `project_id` required on `/targets/act` (D-3 contract note) and reject mismatch with `STALE_REF`. | backend-developer (WO-F074) |

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| Cross-project IDOR / privilege escalation on `profile_id`, `snapshot_id`, `case_id` | One bearer `app.state.auth_token` per launch gates `/targets/*`: every token holder is the same local user; `snapshot_id` is an identifier, not a credential. Scoping integrity handled in SEC-R-2. | `server.py:213-229,414`; `targets_router.py:76-85`; `core.py:254-273` |
| Path traversal via `run_id`/`case_id`/`evidence_path` on `/targets/snapshot` | `evidence_path` is computed by `_persist_snapshot`, never taken from body; `EvidenceStore.case_dir` validates all three segments with `_segment` and resolves under root; leaf symlink/reparse refused; `assert_clean_text` gates text. Unknown body keys are ignored, not trusted. | `core.py:218-243`; `store.py:64-67,161-179,191-214`; `targets_router.py:110-127` |
| XXE / XML entity expansion via `uiautomator` XML or web `raw_tree` | `_XML_DECL_GUARD` (case-insensitive DOCTYPE/ENTITY/ELEMENT/ATTLIST) refuses before `ET.fromstring`; web passes through frozen `flatten_snapshot`; body capped at 1 MiB. | `android.py:27,85-94`; `web.py:28-53`; `targets_router.py:24,50-73`; `test_ac3`/`test_ac9` |
| Secret leakage in snapshot/API/evidence/profile | `clean_scalar` = `mask_value(strip_markup(x))` on every node name/value/app_ref/device_ref; profile config masked before insert; log written through `record_masked_text` → frozen `SecretMasker.mask`; `assert_clean_text` gate. `role` is a derived short class/type token and is not masked — no secret channel. | `envelope.py:37-51,66-97`; `store.py:104-105,228-252`; `test_ac8/ac14/ac19/ac23` |
| Prompt injection from snapshot content into a model | M-021 composes no prompt and calls no model; envelope is markup-stripped, masked a11y data; pre-existing consumer unchanged. | `a11y_snapshot.py:133-143`; `envelope.py:37-51` |
| iOS `_UDID_RE` allows a leading `-` (`^[0-9A-Fa-f-]{8,}$`) | UDID is always the value after `--udid` (`axe`) or a positional after `launch`; no `simctl` option is constructible from `[0-9A-Fa-f-]` alone; `_APP_REF_RE` refuses leading `-`. Hardening: add `(?!-)` as `_SERIAL_RE` does. | `ios.py:24-25,314,367`; `android.py:24` |
| Campaign machine-check read of `evidence_dir/ui_tree.json` before gate validation | `evidence_dir` is internal runner input (not an HTTP client value); a failed check can only lower the verdict to FAIL; specs come from the case payload, never an LLM; missing/tampered `ui_tree` → incomplete, never PASS. | `campaigns/service.py:297-311,382-386,458-469`; `store.py:371-427`; `test_ac21/ac22/ac24` |
| Extra/missing fields on action body; snapshot body shape | Handlers read named keys only (`project_id`, `profile_id`, `run_id`, `case_id`, `root_ref`, `snapshot_id`, `ref`, `action`); `act` validates ref/action/kind; unknown keys ignored. | `targets_router.py:89-143`; `core.py:246-273` |

## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| — | — | No Critical/High/Medium open; nothing blocks release. SEC-R-1/SEC-R-2 are Low open with owners and oracles below. |

## Notes (key_findings)
- `note (SEC-R-1 closure oracle):` `test_target_android.py::test_ac12_*` and `test_target_ios.py::test_ac18_*` extended: fake `Popen` whose `stdout.read` blocks past the deadline must be killed and raise `TargetError("TARGET_ERROR")` within the deadline; a concurrent `/healthz` request completes while a slow snapshot runs (no event-loop stall).
- `note (SEC-R-2 closure oracle):` `test_target_adapter_core.py::test_ac7_*` extended: `POST /targets/act` without `project_id` either returns `INVALID_ARGS`/`STALE_REF` for a foreign snapshot or resolves the snapshot's own project and rejects mismatch.
- `note:` TM-1..TM-6 and TM-8 verified closed against source at `2a1d43239`; TM-7 memory cap verified closed, timeout residual tracked as SEC-R-1 (threat model rev 2 should record TM-7 partially closed).
- `gap:` no advisory feed is held (supply chain not audited); no shell in this seat, so `git diff` for `pyproject.toml`/`crates/qa-core-py/contracts/ipc.schema.json` relies on upstream receipts (QA wave-2: `IPC_SCHEMA_IDENTICAL`; dev report: no new dependency, `V2_KINDS` unchanged). `intel-drift: n/a`.
- `note (out-of-security, for code reviewer):` `evidence/store.py` defines `V2_KINDS`/`PROCESS_EVIDENCE_KINDS` twice (`:125-130` and `:145-150`); `record_masked_text` rewrites the manifest as `{"entries": ...}` after appending a list (shape shim); `TargetCore.snapshot` accepts an invalid `run_id`/`case_id` that surfaces as an unhandled `EvidenceError` 500 on `/targets/snapshot`.
