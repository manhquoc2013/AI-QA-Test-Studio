---
module: M-012
stage: engineering-business-analyst
output: lean
verdict: Pass
source: reports/s-1468b6e3801b-c75424ccd80b/KE-HOACH-trien-khai-P1-P5-va-dang-ky-SDLC.md §2 P3 (dòng 91–105), §6 D3 (dòng 202–206); TRI-1796802201110-273c
features: F-041, F-042, F-043, F-044
---
# Lean Spec — M-012 Account & Test Data
**Mục tiêu:** tách dữ liệu khỏi kịch bản — persona/account/lease + 4 provider + secret ref (PLAN §2 P3).
## Phạm vi và non-goals
- **Trong phạm vi:** `data_contract` + `personas`; 4 data provider; account lease (acquire/TTL/crash/release); `secret_ref` + leak scan; migration 3.
- **Non-goals:** sinh kịch bản (M-011); chạy test + healing (M-013); UI (M-007); auth/role runtime (Q-04 — một người dùng local); secret store vật lý + rotation credential; mã hoá DB at rest; dữ liệu trên môi trường prod.
## Actors và luồng
- **Actors:** `operator` (chủ máy local: tạo persona/account/config), `worker` (tiến trình chạy case, tối đa 20 song song, là `holder` của lease), `case-generator` (M-011, nguồn case), `reviewer` (đọc case bị flag + receipt).
- **Main:** generate case → bind `data_contract` → provision dataset (idempotent theo `seed_key`) → acquire lease account → run → teardown dataset + release lease → scan → publish evidence.
- **Alternate:** hợp đồng không nêu provider → mặc định D3; dataset đã tồn tại → `reused = true`; case chưa chạy → bind mức `CONTRACT_ONLY`.
- **Error:** `UnknownPersonaError`, `InvalidDataContractError`, `SecretLiteralRefusedError`, `UnknownProviderError`, `ProviderNotAllowedError`, `LeakedDatasetError`, `NoLeaseAvailableError`, `LeaseLostError`, `NotLeaseHolderError`, `UnresolvableSecretRefError`, `SecretLeakDetectedError` — từ chối có tên, không fallback im lặng.
## Acceptance index
| Feature | AC (Must) | Cạnh unhappy-path |
|---|---|---|
| F-041 Data Contract & Persona | AC-1…AC-6 | empty-boundary AC-3; missing-input AC-2; invalid-schema AC-5; determinism AC-4; idempotency AC-6 |
| F-042 Data Providers | AC-7…AC-12 | duplicate/retry AC-8; teardown-failure AC-11; policy AC-10; secret-in-input AC-12 |
| F-043 Account Lease | AC-13…AC-18 | concurrency AC-13; exhaustion AC-14; expiry AC-15; crash AC-16; authorization AC-17; migration-ladder AC-18 |
| F-044 Secret Ref & Leak Scan | AC-19…AC-24 | leak-detect AC-19/AC-21; masking-gap AC-22; missing-input AC-23; serialization AC-24 |
**Truy vết:** văn bản AC chỉ sống trong 4 brief (`_features/F-04x-*/feature-brief.md`); mỗi AC mang câu nguồn verbatim của PLAN §2 P3, AC không có câu nguồn được đánh `[derived: …]`.
## Business rules và NFR
| ID | Rule |
|---|---|
| BR-1 | Mỗi `account_id` tối đa một lease `LEASED`, ràng buộc bằng partial unique index + write điều kiện trong single-writer (F-043) |
| BR-2 | Bí mật chỉ tồn tại dưới `secret_ref`; giá trị thô chỉ in-process, không vào DB/evidence/log/prompt (F-041/F-044) |
| BR-3 | `seed_key` tất định từ `(case_key, persona_ref, provider, dataset_kind)`; cùng input ⇒ cùng dataset, không wall-clock/RNG (F-041/F-042) |
| BR-4 | Provider chuẩn `api_seed`; `db_fixture` chỉ môi trường dev, sai môi trường là lỗi có tên (D3) |
| BR-5 | Thiếu `data_contract` không chặn sinh case nhưng buộc `review_flag = ASSUMPTION_NEEDS_REVIEW`, `status = MISSING_CONTRACT`, không sinh giá trị dữ liệu |
| BR-6 | Migration 3 (`personas/accounts/account_leases/datasets`) đi qua ladder `PRAGMA user_version`, một bước = một transaction, không `CREATE TABLE IF NOT EXISTS` (S-1/R-6) |
| NFR | Yêu cầu đo được | Nguồn |
|---|---|---|
| Performance | 20 worker `acquire` đồng thời trên pool ≥ 20 account: 0 cặp trùng account; p95 acquire < 250 ms khi pool còn account | PLAN §2 P3 F-043; ngưỡng p95 là mặc định của designer |
| Reliability | Lease TTL 900 s, heartbeat 60 s, grace 120 s; crash được thu hồi trong ≤ grace | PLAN §2 P3 "crash thu hồi lease"; số là mặc định của designer |
| Security | 0 khớp mẫu bí mật trên DB + evidence; masker chỉ dùng 5 placeholder chuẩn | PLAN §2 P3 F-044; MASTER_SPECIFICATION §7.1 / ADR-006 |
| Audit | Mỗi lease/dataset có `holder_id`, `created_at`, receipt teardown/scan để tái dựng | derived: P3 "teardown kiểm chứng được" |
## Ràng buộc và biên dữ liệu/quyền
- **Write path:** mọi write qua `Repository` + `SingleWriterQueue` (`services/agent-orchestrator/app/repository/repository.py:139`); `acquire` là conditional write trong transaction của writer, không tự mở transaction.
- **Migration:** `SCHEMA_VERSION = 2 → 3` (`app/storage/migrations.py:29`), thêm `3: _v3_account_data` vào `_LADDER` (`:189`); `migrate()` đòi connection idle.
- **Masker seam:** `mask` (`app/security/secret_masker.py:94`) / `mask_value` (`:103`) — mở rộng pattern, giữ nguyên 5 placeholder.
- **Schema seam:** `TestCaseArtifact` (`app/schemas/test_artifact.py`) hiện **không** có `data_contract` → F-041 thêm trường additive + bước bind trong `generate_cases` (`app/generator/case.py:127`); `test_data` đã có (`app/schemas/sop_models.py:43`) nên shape M-011 đã release không đổi.
- **Cờ review:** `review_flag` là Literal đóng `{VERIFIED, ASSUMPTION_NEEDS_REVIEW}` (`sop_models.py:41`) — không thêm literal; lý do cụ thể nằm ở `data_contract.status`/`missing_reason`.
- **Biên quyền:** một người dùng local (Q-04) ⇒ không role runtime; hàng rào là "holder của lease" và ranh giới process cho secret.
- **Test layout:** `services/agent-orchestrator/tests/test/`; cổng đặt sẵn trong route record: `test_account_lease.py`.
## Quyết định mở (owner)
| ID | Vấn đề | Mặc định đang dùng | Owner |
|---|---|---|---|
| OD-1 | Tên và ranh giới 4 provider (`static_fixture`, `generated`, `api_seed`, `db_fixture`) | 2 provider không side effect + 2 provider seeding, theo D3 | engineering-solution-designer + project owner |
| OD-2 | TTL/heartbeat/grace chính xác | 900 / 60 / 120 s | engineering-solution-designer |
| OD-3 | Store của ref: OS keyring hay biến môi trường | keyring cho local, `env://` cho CI | security design pass |
