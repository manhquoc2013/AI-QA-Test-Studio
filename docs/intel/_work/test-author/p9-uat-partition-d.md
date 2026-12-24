# P9 UAT — Designer Partition D (Flow 5+6)

Ngày: 2026-12-24 · Worktree: turn-worktree/65f58541eaa7/s-80574fa52156
Phạm vi: F-112, F-113, F-120, F-125, F-126, F-114, F-115, F-116, F-127 (Flow 5+6).
Chỉ tác giả test case + coverage_items qua `test` op:write; không sửa app code, docs module hay chạy chiến dịch.

## 1. Nguồn đã đọc

- `docs/modules/M-034-model-router/_features/F-112-role-tier-router/feature-brief.md`, `F-113-model-recommendation/feature-brief.md`, `docs/modules/M-034-model-router/qa/acceptance-map.json`, `07-qa-report-w1.md`, `07-qa-report-w2.md`
- `docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/feature-brief.md`, `qa/acceptance-map.json`, `qa/07-qa-report-w2.md`
- `docs/modules/M-028-agent-profiles/_features/F-125-role-catalog-tier-inputs/feature-brief.md`, `qa/acceptance-map.json`, `qa/07-qa-report-w2.md`
- `docs/modules/M-029-model-usage/_features/F-126-usage-tier-cost-ledger/feature-brief.md`, `qa/acceptance-map.json`, `qa/07-qa-report-w2.md`
- `docs/modules/M-035-self-learning/_features/F-114-coverage-gap-synthesis/feature-brief.md`, `F-115-misunderstanding-detector/feature-brief.md`, `F-116-recurrent-failure-optimizer/feature-brief.md`, `docs/modules/M-035-self-learning/qa/acceptance-map.json`, `qa/07-qa-report-w2.md`
- `docs/modules/M-030-work-evaluation/_features/F-127-evaluator-cross-model/feature-brief.md`, `qa/acceptance-map.json`, `qa/07-qa-report-w2.md`
- Code/contract: `app/llm/router.py`, `recommendation.py`, `usage.py`, `factory.py`; `app/agents/catalog.py`, `profiles.py`; `app/api/{recommendations_router,learning_router,agents_router,settings_router,learning_recurrent_router,model_providers_router,server}.py`; `app/learning/{coverage_gap,misunderstanding,recurrent,guidance,settings,store}.py`; `app/evaluation/cross_model.py`, `settings.py`; `apps/desktop-ui/src/components/settings/{ModelRecommendations.tsx,SettingsDialog.tsx}`.
- Lưu ý: `ai-kit-uat-seed` bị từ chối `MCP_E_NOT_FOUND` (qa/acceptance-map.json không có collection map Given/When/Then); case soạn trực tiếp từ AC đóng băng trong feature-brief + AC id trong acceptance-map.

## 2. Kết quả suite

- Tổng case P9 do partition D thêm: **39** UAT case (tc_id tiền tố `P9-`), **40** coverage_items (tất cả status `open`, đã được claim bởi 39 case; `F-116-U1` claim 2 item `F-116.negative.1` + `F-116.permission.1` mỗi item có expected line riêng).
- `oracle_confidence`: toàn bộ `spec`; `source.kind`: `document` (feature-brief + qa/acceptance-map + qa report; thêm file UI `ModelRecommendations.tsx` cho F-113).
- Case M002-/M020- cũ và các partition khác không bị đụng tới (provenance ghi preserved).
- Ghi đồng thời: nhiều partition khác ghi cùng `docs/intel/_tests/suite.json`, nên gặp stale-revision vài lần; mọi write cuối cùng đều áp dụng đúng expected_revision. Revision cuối cùng đọc thấy ngay sau lần ghi cuối trong `docs/intel/_tests/suite.json` (`"revision"` — xem envelope báo cáo).
- Không xoá/sửa case nào khác; không dùng literal token, chỉ nói "token loopback từ biến môi trường QA_ORCH_TOKEN".

## 3. AC ↔ tc_id ↔ coverage item

| Feature | Risk | Case (priority, technique) | coverage_items | AC bao phủ |
|---|---|---|---|---|
| F-112 | High | P9-F112-UAT-J1 (Critical, state-transition) · B1 (Major, boundary) · U1 (Major, equivalence) · U2 (Major, state-transition) · U3 (Major, decision-table) · B2 (Major, state-transition) | F-112.journey.1, F-112.rule.1, F-112.negative.1, F-112.state.1, F-112.permission.1, F-112.integration.1 | AC-1, AC-2, AC-3, AC-4, AC-5, AC-6 |
| F-113 | Medium | P9-F113-UAT-J1 (Critical, state-transition) · U1 (Major, equivalence) · B1 (Major, boundary) · U2 (Major, state-transition) | F-113.journey.1, F-113.negative.1, F-113.rule.1, F-113.state.1 | AC-7, AC-8, AC-9, AC-10, AC-11, AC-12 |
| F-120 | High | P9-F120-UAT-J1 (Critical, state-transition) · U1 (Major, state-transition) · U2 (Major, decision-table) · B1 (Major, boundary) · U3 (Major, decision-table) | F-120.journey.1, F-120.state.1, F-120.negative.1, F-120.rule.1, F-120.permission.1 | F-120-AC-1..7 |
| F-125 | Medium | P9-F125-UAT-J1 (Major, state-transition) · U1 (Normal, equivalence) · B1 (Normal, boundary) · B2 (Normal, equivalence) | F-125.journey.1, F-125.negative.1, F-125.rule.1, F-125.integration.1 | AC-19, AC-20, AC-21, AC-22 |
| F-126 | High | P9-F126-UAT-J1 (Critical, state-transition) · U1 (Major, error-guessing) · B1 (Major, boundary) · B2 (Major, equivalence) · U2 (Major, decision-table) | F-126.journey.1, F-126.negative.1, F-126.rule.1, F-126.integration.1, F-126.permission.1 | AC-19, AC-20, AC-21, AC-22, AC-23, AC-24 |
| F-114 | High | P9-F114-UAT-J1 (Critical, state-transition) · U1 (Major, equivalence) · U2 (Major, error-guessing) · U3 (Major, decision-table) | F-114.journey.1, F-114.negative.1, F-114.state.1, F-114.permission.1 | AC-1..AC-7 |
| F-115 | High | P9-F115-UAT-J1 (Critical, state-transition) · U1 (Major, decision-table) · B1 (Major, boundary) · U2 (Major, decision-table) | F-115.journey.1, F-115.negative.1, F-115.state.1, F-115.permission.1 | AC-8..AC-13 |
| F-116 | Medium | P9-F116-UAT-J1 (Major, state-transition) · U1 (Normal, equivalence; claims 2 items) · B1 (Normal, boundary) | F-116.journey.1, F-116.negative.1, F-116.permission.1, F-116.rule.1 | AC-14..AC-20 |
| F-127 | High | P9-F127-UAT-J1 (Critical, state-transition) · U1 (Major, decision-table) · B1 (Major, boundary) · U2 (Major, decision-table) | F-127.journey.1, F-127.negative.1, F-127.rule.1, F-127.permission.1 | AC-14..AC-20 |

Mỗi High feature có ít nhất 1 case Critical/Major (thực tế Critical) + cặp e2e/unhappy + boundary + permission/negative.

## 4. item_id đầy đủ (40)

F-112.journey.1, F-112.rule.1, F-112.negative.1, F-112.state.1, F-112.permission.1, F-112.integration.1,
F-113.journey.1, F-113.negative.1, F-113.rule.1, F-113.state.1,
F-120.journey.1, F-120.state.1, F-120.negative.1, F-120.rule.1, F-120.permission.1,
F-125.journey.1, F-125.negative.1, F-125.rule.1, F-125.integration.1,
F-126.journey.1, F-126.negative.1, F-126.rule.1, F-126.integration.1, F-126.permission.1,
F-114.journey.1, F-114.negative.1, F-114.state.1, F-114.permission.1,
F-115.journey.1, F-115.negative.1, F-115.state.1, F-115.permission.1,
F-116.journey.1, F-116.negative.1, F-116.permission.1, F-116.rule.1,
F-127.journey.1, F-127.negative.1, F-127.rule.1, F-127.permission.1.

## 5. AC chưa/khó chạm qua UI/HTTP trên target tươi & cách xử lý

- **F-112**: AC-1/AC-2 (decide_route thuần) và AC-4 (CallContext.tier → llm_usage.tier) không có route HTTP riêng; case B1/B2 chạy tại seam `app.llm.router` / harness `test_model_router.py` với precondition ghi cụ thể (surface 16 cột mô phỏng bằng ALTER TABLE trên DB harness). AC-2/AC-3/AC-5/AC-6 kiểm qua PUT/GET `/settings/models.routing_bindings` + `/models/bindings/resolve` + `route_role`.
- **F-113**: B1/B2/U2 (scoring, duyệt gợi ý) cần dữ liệu `llm_usage` nhiều tháng; DB tươi 0 provider không tạo được — precondition ghi fixture `tests/test/test_model_recommendation.py`/DB seed. J1/U1 chạy hoàn toàn trên target tươi (GET `/models/recommendations`, tab Cấu hình → "Gợi ý model", PUT settings).
- **F-120**: các case chạy tại seam LLMFactory với scripted transport (`tests/test/test_llm_tier_routing.py`) do target tươi chưa có provider; U3 thêm phần HTTP `/healthz` + `/models/bindings/resolve`.
- **F-125**: B1 chạy tại seam `app.agents.catalog`; J1/U1/B2 dùng HTTP `/agents/profiles`, `/agents/roles`, `/models/bindings` (tier không phơi ở `/agents/roles` theo out-of-scope của brief, nên J1 kiểm qua GET `/agents/profiles` + seam effective_tier).
- **F-126**: AC-19..23 không có bề mặt HTTP mới (`role_model_stats` là seam in-process; DB tươi 15 cột). Các case dùng seam `app/llm/usage.py` + harness `test_usage_tier_ledger.py`; B2/U2 kiểm thêm `/usage/summary`, `/usage/budget`.
- **F-114/F-115/F-116/F-127**: cần LLM judge/architect thật hoặc fixture; target tươi 0 provider nên precondition nêu cụ thể: harness app HTTP của file test tương ứng (`test_f114_coverage_gap_synthesis.py`, `test_f115_misunderstanding_detector.py`, `test_f116_recurrent_failure_optimizer.py`, `test_cross_model_evaluator.py`) + scripted transport + seed SiteModel/chunks/healing_patches, hoặc provider loopback mock + `env://` ref. Các cờ `learning.enabled`, `evaluation.cross_model.enabled` ghi qua PUT `/settings/<key>`.

## 6. Điểm lệch nguồn (source discrepancies)

1. **F-120 AC-4 vs QA w2 (R5) — mã 429**: AC đóng băng ghi "when provider chính trả 401/403/404/429, then không fallback", nhưng QA w2 ghi FallbackClient hiện xử lý 429 là retryable (oracle assert no-fallback trên {400,401,403,404}). Case `P9-F120-UAT-U1` giữ nguyên AC verbatim và gắn `[CẦN XÁC NHẬN]` cho 429; owner xác nhận là BA/QA M-016.
2. **F-112 Roles/Permissions**: brief ghi ghép body (v4) "Roles + Permissions token loopback"; qa report w2 nói "Không có route HTTP mới" nhưng `/settings/models.routing_bindings` dùng route settings hiện có (401 ở mount), khớp cách viết P9-F112-U3.
3. **F-113 UI**: brief F-113 không mô tả UI; tab "Gợi ý model" thuộc F-121 (M-020) và component `ModelRecommendations.tsx` đọc `GET /models/recommendations` khi mount. Case J1/U2 dùng UI này và ghi nguồn cả file component; copy hiển thị chính xác của empty state không được trích trong oracle (tránh bịa chữ), chỉ kiểm hành vi: không thẻ gợi ý, không nút Duyệt, chỉ request GET.
4. **F-114/F-115/F-116/F-127 mã lỗi chi tiết** (ví dụ `judge_failed` 502, `case_not_found` 404, `cross_model_unavailable` 409, `learning_not_found` 404): lấy từ code/QA report vì brief AC chỉ nói "typed refusal"; expected giữ câu AC verbatim + Machine check nêu mã cụ thể từ code (`oracle-from-code` một phần cho mã lỗi — cần QA xác nhận khi chạy thật).
5. **Special F-114 J1/J2 checkpoint**: `P9-F114-U1` có 2 expected cùng checkpoint 2 cho hai nhóm lỗi khác nhau (status vs 422) — hợp lệ, cùng đánh giá tại bước 2.
6. **F-114 AC-4 status names** ("no_site_model", "no_targets", "no_gaps") và **F-115** ("no_cases") lấy từ `learning_router.py`/service; AC brief mô tả bằng lời.

## 7. [CẦN XÁC NHẬN] còn mở

- `assumption:` F-120 AC-4 mã 429 không fallback hay retryable (FallbackClient) — BA/QA M-016 xác nhận.
- `assumption:` F-113/OĐ-2 & OĐ-3 ngưỡng mặc định và nguồn quality map là giả định đã ghi trong AC đóng băng — Product Owner + BA M-034 xác nhận.
- `assumption:` F-125 AC-20 "bảng ánh xạ level → độ lệch tầng chính thức" ([CẦN BỔ SUNG] trong brief) — BA M-028 chốt; case đang dùng đúng 4 giá trị offset ghi trong AC (minimal −1, low 0, medium 0, high +1).
- `assumption:` mã lỗi HTTP cụ thể (409/422/502/404) cho F-114/115/116/127 khớp code hiện tại — QA M-035/M-030 xác nhận khi chạy.

## 8. Trạng thái

Plan chờ duyệt trong Test Studio panel (AI Studio → Test Studio). Không chạy case, không mở chiến dịch, không sửa mã/docs module.
