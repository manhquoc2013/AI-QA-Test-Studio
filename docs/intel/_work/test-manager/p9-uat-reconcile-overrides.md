# P9 UAT — Reconcile overrides đã chuẩn bị (test-manager, 2026-12-24)

> Mục đích: dữ liệu override để seat `software-project-manager` / dispatcher truyền cho
> `ai-kit sdlc uat-reconcile --features F-105..F-127 --overrides … --persist-overrides-only`.
> Test-manager bị policy-deny verb `ai-kit-uat-reconcile` — file này chỉ chuẩn bị nội dung; việc chạy là của seat khác.
> **Không phải release evidence thay thế governed lineage** cho các case API live; đây là quyết định `exclusion_approved`
> của người dùng cho các case Python-seam (technical oracle) đã ghi vào `docs/intel/_tests/suite.json` **rev 68**.
> **Cập nhật 2026-12-24**: dispatcher (`msg_2a6546b06001fBhfo6saOJuTix`) xác nhận 6 item bổ sung nằm trong diện user
> duyệt và 11 Critical là đúng → suite đã ghi thêm 6 item excluded (rev 67 → 68). **Tổng: 66 coverage item / 62 case
> (11 Critical + 51 Major/Normal)**.

## Quyết định người dùng

- `que_2a611f6d5001nRximPDGAGIE90` (2026-12-24): duyệt `exclusion_approved` cho **Python-seam UAT cases**
  (13 feature: F-106, F-107, F-109, F-111, F-112, F-115, F-116, F-117, F-118, F-119, F-120, F-125, F-126;
  mở rộng 6 item F-108/F-113/F-127 theo xác nhận dispatcher `msg_2a6546b06001fBhfo6saOJuTix`).
- **Bằng chứng dứt điểm (2026-12-24, evidence report §7 dòng 141-164)**: receipt
  **`run_call_00_lL5i4Hv6kO6a6A1ZllI49136` — 234 passed / 0 failed** (28 file pytest, 32.5s) phủ **toàn bộ 16 feature**
  có case seam (gồm 7 file không có trong run 186: test_m032_suite_entity_api, test_m032_assertion_library,
  test_model_bindings, test_pricing_catalog, test_f047_optimizer, test_f047_evidence_v2, test_eval_harness).
  Đây là nguồn chính cho overrides; receipt 186 và battery receipts trước đó là subset.
- Receipt trước: `run_call_00_fhwEhnO63YtoiyST7oL90217` (21 file pytest → **186 passed / 0 failed**)
  + battery receipts (306/353/307/298/41 passed; 140 node UI tests; 17 cargo) — dispatcher-reported, nguồn
  `reports/s-80574fa52156-eccfa4544621/P9-UAT-direct-execution-evidence.md` §1b dòng 57 + §4 dòng 83-91.

## Overrides theo feature (56 case / 60 coverage item excluded)

| Feature | Case (tc_id) | Critical | Coverage item đã excluded | Nguồn oracle |
|---|---|---|---|---|
| F-106 | P9-F106-UAT-J1, U1, B1, I1 | J1 | F-106.journey.1, negative.1, state.1, integration.1 | receipt 186 passed (memory_migration_v9 + migration_ladder) |
| F-107 | P9-F107-UAT-J1, U1, B1, I1 | J1 | F-107.journey.1, rule.1, negative.1, state.1, integration.1 | receipt 186 passed (agent_runtime_contracts + generator_coverage) |
| F-109 | P9-F109-UAT-J1, U1, B1 | J1 | F-109.journey.1, negative.1, rule.1 | receipt 186 passed (case_schema/canonical/api_test) |
| F-111 | P9-F111-UAT-J1, U1, S1, C1 | J1 | F-111.journey.1, negative.1, field.1, rule.1 | receipt 186 passed (campaign_report CSP/video + evidence store) |
| F-112 | P9-F112-UAT-J1, B1, U1, U2, U3, B2 | J1 | F-112.journey.1, rule.1, negative.1, state.1, permission.1, integration.1 | receipt 186 passed |
| F-115 | P9-F115-UAT-J1, U1, B1, U2 | J1 | F-115.journey.1, negative.1, state.1, permission.1 | receipt 186 passed (f046_analyzer + reasoning_signals) |
| F-116 | P9-F116-UAT-J1, U1, B1 | — | F-116.journey.1, negative.1, permission.1, rule.1 | receipt 186 passed |
| F-117 | P9-F117-UAT-J1, B1, U1, M1, I1 | J1, B1 | F-117.journey.1, negative.1, state.1, rule.1, permission.1, integration.1 | receipt 186 passed (f052_campaign_lifecycle + orchestrator_resume) |
| F-118 | P9-F118-UAT-J1, U1, B1 | — | F-118.journey.1, permission.1, negative.1, state.1 | receipt 186 passed |
| F-119 | P9-F119-UAT-J1, D1, U1, L1, S1, P1 | J1 | F-119.journey.1, journey.2, negative.1, rule.1, state.1, field.1 | receipt 186 passed (self_healing + healing_patch_persistence) |
| F-120 | P9-F120-UAT-J1, B1, U1, U2, U3 | J1 | F-120.journey.1, state.1, negative.1, rule.1, permission.1 | receipt 186 passed (llm_factory + role_catalog + role_readiness) |
| F-125 | P9-F125-UAT-J1, U1, B1, B2 | — | F-125.journey.1, negative.1, rule.1, integration.1 | receipt 186 passed |
| F-126 | P9-F126-UAT-J1, U1, B1, B2, U2 | J1 | F-126.journey.1, negative.1, rule.1, integration.1, permission.1 | receipt 186 passed (usage_ledger + work_scorecard) |

Tổng: **11 Critical + 45 Major/Normal case**, 60 coverage item (F-107-J1, F-116-U1, F-117-M1, F-118-J1 mỗi case claim 2 item).

## 6 item bổ sung — ĐÃ XÁC NHẬN và ĐÃ GHI excluded (rev 68)

Dispatcher (`msg_2a6546b06001fBhfo6saOJuTix`) xác nhận các item sau nằm trong diện user duyệt (cùng lớp Python-seam,
đã oracle-classified) → đã ghi `status: excluded` + cùng `excluded_reason` (kèm "dispatcher-confirmed
msg_2a6546b06001fBhfo6saOJuTix"):

| Feature | Case (tc_id) | Coverage item | Ghi chú |
|---|---|---|---|
| F-108 | P9-F108-UAT-B1 | F-108.negative.1 | test_m032_suite_entity_api (harness) |
| F-113 | P9-F113-UAT-U1 | F-113.negative.1 | harness fixture |
| F-113 | P9-F113-UAT-U2 | F-113.state.1 | harness fixture |
| F-127 | P9-F127-UAT-U1 | F-127.negative.1 | test_cross_model_evaluator |
| F-127 | P9-F127-UAT-B1 | F-127.rule.1 | test_cross_model_evaluator |
| F-127 | P9-F127-UAT-U2 | F-127.permission.1 | test_cross_model_evaluator |

6 case này đều Major/Normal → tổng cuối: **66 coverage item / 62 case (11 Critical + 51 Major/Normal)**.

## Ghi chú cho lệnh reconcile

- Shape tham số `--overrides` / `--persist-overrides-only` do verb quyết định — test-manager không đọc được schema (policy-deny);
  seat chạy kiểm tra cú pháp verb và map dữ liệu bảng trên vào đúng shape.
- Trạng thái suite sau khi ghi exclusion: **rev 69** (127 case = 25 legacy + 102 P9; **109 coverage item `status: excluded`**
  = 66 seam + 43 waived theo quyết định người dùng waive 40 case non-excluded ngày 2026-12-24 — xem `p9-uat-report.md`
  §18.5; còn 8 item legacy `open`; coverage line: `117/117 items have a case (open: 0; excluded pending approval: 0;
  orphan ci: labels: 8)`). Override files `by:"user"` cho 43 item/40 case waived **chưa có** trong
  `docs/intel/_tests/_overrides/` (hiện 16 file cho 62 seam) — cần reconcile verb của seat `software-project-manager`.
- Stamped lineage trong `docs/intel/_tests/_results/suite.json` vẫn chỉ có Đợt 1: 0 pass / 16 error / 5 skip
  (run `agent-5957ac3e-5815-4f00-982c-0980cbd143aa`, environment) — chưa có từ-source governed run (engine fix pending).
- **Cập nhật 2026-12-24 (đóng exclusion review, evidence report §7)**: receipt dứt điểm
  `run_call_00_lL5i4Hv6kO6a6A1ZllI49136` — **234 passed / 0 failed** (28 file pytest) phủ 16 feature seam; cột "Nguồn
  oracle" trong bảng trên dẫn nhãn từ run 186 (subset) — dùng bảng mapping feature → test file ở
  `p9-uat-report.md` §18.2 / evidence report §7 làm bằng chứng chính. Kết luận: **không case exclude nào trả lại được
  cho web-runner** (Python seam không có HTTP route); cả 62 case giữ `excluded`.
- **Release-readiness (cập nhật 2026-12-24, sau waive): ĐỦ ĐIỀU KIỆN KẾT LUẬN RELEASE — conditional go** (rủi ro được
  người dùng chấp nhận) — xem `p9-uat-report.md` §18.5.4: 102/102 case P9 = 62 excluded seam (oracle 234 passed) + 40
  excluded waived (re-includable); residual: không có stamped governed lineage cho case P9 nào; F-121 AC-31 still open.
