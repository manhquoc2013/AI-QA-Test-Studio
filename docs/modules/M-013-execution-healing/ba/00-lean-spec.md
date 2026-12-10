---
module: M-013
stage: engineering-business-analyst
output: lean
source: KE-HOACH-trien-khai-P1-P5-va-dang-ky-SDLC.md §2 "P4 — M-013 Execution & Healing" + "P4 (gộp) — F-052, F-053"; M-008 module-brief + F-024/F-025 briefs trên nhánh ai-studio/session/ses_dab92c942ffe0LsEeSV1agQ3QF/session (commit 2924a5a08, 4a4885640) — BR-1..BR-11, AC-29..AC-41; M-013 _state.md clarification-notes; owner-stated acceptance targets
features: F-045, F-046, F-047, F-052, F-053
depends-on: M-012 (F-052/F-053 chỉ phụ thuộc dữ liệu M-002)
---
## Scope & Non-Goals
In: nối vòng chạy thật 50 case qua `qa-runner-mcp`; heal có giới hạn, patch chỉ `PENDING_APPROVAL`; phân nhãn product/locator kèm bằng chứng; evidence bundle v2 (trace/video/screenshot + `sha256` + HTML tự chứa) + Optimizer; campaign lifecycle ghim build + tập case; verdict tách khỏi exit code + check `http_response` do máy chứng nhận.
Out: áp patch sau duyệt (UI M-007); nhãn cho lỗi hạ tầng; check ngoài `http_response`; TLS/redirect/proxy; `failure_branch` (chỉ chừa cột); UI campaign; tái dùng kết quả không phải `PASS`.
## Actors & Flows
Actors: kỹ sư QA (owner), `RunnerHealer`, `Analyzer`, `EvidenceStore`/`Optimizer`, `CampaignService`, `qa-runner-mcp` (execute, `source:"machine"`); Model/LLM chỉ đề xuất, không phán verdict.
Main: `design` (ghim `build_sha` + `case_set_hash`) → `start` → `run_tests` từng case (timeout + kill cây tiến trình) → evidence v2 + manifest `sha256` → `record_case_result` (`verdict` theo F-053, `check_results_json`) → Analyzer gán nhãn → healer chỉ heal lỗi locator → `status` trả counts + verdict tổng + `report.html`.
Alternate: không gửi `checks` ⇒ response giữ hình dạng cũ, không `check_results`; `resume` tái dùng `PASS` cùng build + `case_set_hash`, phần còn lại chạy lại; confidence `0.65..<0.85` ⇒ `HEALED` không patch.
Error: `policy_blocked`→BLOCKED, timeout→INDETERMINATE, skip-only→INDETERMINATE, `passed`/`failed` NULL (kể cả `exit_code=0`)→UNKNOWN — không PASS nào suy từ exit code (BR-5); bundle thiếu artefact **thuộc profile** ⇒ `incomplete`, case ghi `UNKNOWN`; `checks` sai shape ⇒ `-32602`; `https://`/host ngoài loopback ⇒ UNSUPPORTED.
## Acceptance Index
| Feature | AC (priority) | Tệp chạm | Cổng | Unhappy-path · edge |
|---|---|---|---|---|
| F-045 Runner Healer | AC-42..AC-46 (Must) | `app/agents/runner_healer.py`, `app/browser/self_healing.py`, `app/evidence/store.py` | 50 case chạy thật trên fixture; hash file test/POM không đổi | partial-failure (retry vượt cap ⇒ FAIL), assertion-product (không heal) |
| F-046 Failure Analyzer | AC-47..AC-50 (Must) | `app/agents/analyzer.py` | bộ 20 lỗi gán nhãn 20/20; `evidence_refs` resolve | empty/absent (thiếu bằng chứng ⇒ `insufficient_evidence`) |
| F-047 Evidence v2 & Optimizer | AC-51..AC-54 (Must) | `app/evidence/store.py`, `app/agents/optimizer.py` | kiểm manifest `sha256`; mở `report.html` offline | partial-failure (bundle `incomplete`), empty (không lịch sử ⇒ toàn bộ `selected`) |
| F-052 Campaign Lifecycle | AC-29..AC-35 (Must) | `app/campaigns/service.py`, `storage/db.py`, `storage/migrations.py`, `repository/repository.py` | lifecycle + migration idempotent trên DB legacy | boundary (build unresolved), duplicate (`start` hai lần), re-order (hash bất biến) |
| F-053 Verdict & Machine Checks | AC-36..AC-41 (Must) | `app/campaigns/verdict.py`, `crates/qa-runner-mcp/src/main.rs`, `crates/qa-core-py/contracts/ipc.schema.json` | `test_campaign_verdict.py` + `checks_http_response.rs` xanh; `tools_contract.rs` không sửa | unsupported-input (`https://`), invalid-link (pointer không resolve), ambiguity (exit 0 + `failed>0`) |
## Cross-Feature Business Rules
| ID | Rule | Source |
|---|---|---|
| BR-1 | `build_identity` ∈ resolved/caller_supplied/unresolved; `build_sha=NULL` chỉ hợp lệ với `unresolved` | §4.1 |
| BR-2 | `case_set_hash` = `sha256` các dòng `case_id@version` đã sort — bất biến theo thứ tự tham số | §4.1 |
| BR-3 | `PASS` chỉ tái dùng khi cùng `build_sha` + `case_set_hash`; build NULL/unresolved ⇒ không tái dùng | §11 GĐ3 |
| BR-4 | `policy_blocked`⇒BLOCKED (không phải FAIL); `timed_out`⇒INDETERMINATE | §11 |
| BR-5 | Không verdict nào được suy từ `exit_code` khi thiếu count block: `passed`/`failed` NULL **luôn** ⇒ UNKNOWN (kể cả `exit_code=0`); PASS chỉ khi `passed>0 ∧ failed=0 ∧ exit_code=0`; lượt chạy không có count protocol phải được adapter khai báo count hoặc ghi UNKNOWN | §11; SCR-1 · oracle `test/test_f045_runner_healer.py:170` phải đổi |
| BR-6 | `failed>0` ∨ `exit_code∉{0,None}` ⇒ FAIL | §11 |
| BR-7 | `passed==0 ∧ skipped>0` ⇒ INDETERMINATE — chỉ-skip không phải PASS | §11 |
| BR-8 | Tổng hợp: FAIL > BLOCKED/`missing_required` > INDETERMINATE/UNKNOWN > PASS; rỗng ⇒ UNKNOWN | §11 |
| BR-9 | `check_results` chỉ có khi gửi `checks`; sai shape ⇒ `-32602`; mỗi entry `source:"machine"` | §6, §11 |
| BR-10 | Check chỉ loopback (`127.0.0.1`, `localhost`, `[::1]`) trừ `QA_CHECKS_ALLOW_REMOTE=1`; không redirect, không log query string | §7.1, §11 |
| BR-11 | Migration additive/idempotent qua `PRAGMA table_info` + `ALTER TABLE ADD COLUMN`, không mất dữ liệu cũ | §4.1 |
| BR-12 | Nghiệm thu chỉ đạt khi 50 case chạy thật; không dòng `execution_runs` nào ghi khống | plan §2 P4 |
| BR-13 | Patch chỉ sinh khi confidence ≥ 0.85 và luôn `PENDING_APPROVAL`; lượt chạy không sửa file test/POM | plan §2 P4; §11 GĐ3 |
| BR-14 | Lỗi sản phẩm không bao giờ bị heal thành xanh; healer chỉ chạm locator/timeout | plan §2 P4 (negative control) |
| BR-15 | Mỗi nhãn Analyzer phải kèm `evidence_refs` tồn tại; không bằng chứng ⇒ `insufficient_evidence`, không đoán | plan §2 P4 F-046 |
| BR-16 | Bundle v2 mở offline: manifest có `screenshot`/`trace`/`video` + `sha256`, báo cáo HTML tự chứa | plan §2 P4 F-047 |
## NFRs
| ID | Requirement | Target | Source |
|---|---|---|---|
| NFR-1 | Determinism | Cùng input ⇒ cùng `verdict`, cùng nhãn, cùng `{selected, deferred}` | spec §11 |
| NFR-2 | Isolation/Reliability | Một case treo không làm treo campaign: mỗi case có timeout, runner kill cây tiến trình | spec §2, §6 |
| NFR-3 | Evidence integrity | 100% entry manifest khớp `sha256`; thiếu/hỏng artefact **thuộc profile** của case (`browser` = screenshot+trace+video+log, `process` = log) ⇒ `incomplete` và case ghi `UNKNOWN`, không giữ `PASS` | plan §2 P4; SCR-2 · oracle `test/test_f047_evidence_v2.py:118` |
| NFR-4 | Security / zero-leak | Check chỉ loopback; `detail`/log không chứa query string; `SecretMasker` chạy trước mọi lời gọi LLM | spec §7.1; ADR-006 |
## Constraints & Data / Permission Boundaries
- Single-writer: mọi ghi DB qua `repository.py` (`self._queue.submit`), một transaction mỗi thao tác; SQLite WAL, `foreign_keys=ON`, `busy_timeout=5000`.
- Model/LLM không phán verdict và không "đánh giá lại" `check_results`; evidence ghi dưới `<app_data_dir>/evidence/<project_id>/<run_id>/<case_id>/` (Q-07), đoạn path không an toàn bị từ chối.
- `qa-runner-mcp` giữ zero external dependency; `crates/qa-core-py/contracts/ipc.schema.json` là nguồn hợp đồng duy nhất giữa Rust và Python.
## Open Decisions
| ID | Question | Default taken | Owner |
|---|---|---|---|
| OD-1 | `max_attempts` mỗi bước heal là bao nhiêu? | 2 retry (AC-43) | engineering-solution-designer |
| OD-2 | Định nghĩa "suite tối thiểu" của Optimizer? | Mọi case verdict ≠ PASS + case chưa chạy; case PASS cùng build được `deferred` (AC-53) | engineering-solution-designer |
| OD-3 | Bước ladder cho `campaigns` + 5 cột `execution_runs`? | Bước kế tiếp sau `SCHEMA_VERSION=2`, additive | engineering-solution-designer |
