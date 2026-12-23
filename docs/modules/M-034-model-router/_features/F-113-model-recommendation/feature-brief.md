---
id: F-113
name: Model Recommendation & Cost Scoring
slug: model-recommendation
module-id: M-034
status: proposed
classification: local
priority: medium
created: 2026-12-22T09:01:51Z
last-updated: 2026-12-23T04:47:31Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/llm/recommendation.py
  - services/agent-orchestrator/app/api/recommendations_router.py
  - services/agent-orchestrator/app/api/models_router.py
  - services/agent-orchestrator/app/api/settings_router.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/tests/test/test_model_recommendation.py
---
# Feature: Model Recommendation & Cost Scoring

## Description

Engine chấm điểm mỗi cặp (role, model) theo ba chỉ số có sẵn: `cost_per_token` và `error_rate` từ usage ledger M-029/F-126 (`role_model_stats`), `quality` (0..1) từ M-030 khi có (tùy chọn, thiếu ⇒ null), rồi xếp hạng và sinh gợi ý đổi model khi vượt ngưỡng: chi phí vượt ngưỡng nhưng có ứng viên rẻ hơn cùng tầng chất lượng, tỷ lệ lỗi cao, hoặc model trong pricing catalog rẻ hơn/thoả capability bắt buộc của tầng (tier 4 cần vision). Gợi ý chỉ mang tính cố vấn, hiển thị ở Configuration Center (M-020/F-121) qua `GET /models/recommendations` để người dùng duyệt một cú click (PUT bindings hiện có); engine không tự ghi settings/bindings và không gọi LLM.

## Business Intent

Giúp người dùng giảm chi phí model và giảm tỷ lệ lỗi parse/verdict mà không phải tự theo dõi số liệu: hệ thống chỉ ra cặp (role, model) nào đang tốn kém hoặc lỗi nhiều, đề xuất model thay thế kèm mức tiết kiệm dự kiến và bằng chứng số lần gọi, để người dùng quyết định một cú click. Mặc định không đủ dữ liệu thì không gợi ý, tránh đổi model dựa trên nhiễu.

## Flow Summary

Luồng chính: (1) client có token gọi `GET /models/recommendations` (lọc tùy chọn `project_id`, `run_id`, `role`); (2) engine đọc `role_model_stats` (F-126) theo cặp (role, model) và bản đồ quality tùy chọn từ M-030; (3) chấm điểm từng cặp (calls, cost_per_token, error_rate, quality, sufficient); (4) áp bộ ngưỡng settings (`models.recommend.*`) để sinh tối đa 1 gợi ý/role kèm lý do và mức tiết kiệm; (5) trả `{suggestions, thresholds}` read-only; UI hiển thị câu "Gợi ý: chuyển <Role> từ <X> sang <Y> — tiết kiệm ~<Z>%, chất lượng tương đương" và nút duyệt gọi `PUT /models/bindings` hiện có (F-059). Luồng phụ: DB rỗng hoặc mọi cặp dưới `min_calls` ⇒ `suggestions=[]` 200; không có ứng viên tốt hơn ⇒ không gợi ý. Luồng lỗi: không token ⇒ 401 trước khi đọc; query sai ⇒ 422 typed; write ngưỡng sai ⇒ 422 typed, 0 row settings + 0 audit row, ngưỡng cũ còn nguyên.

## Acceptance Criteria

- AC-7 (Must): Given `role_model_stats` của M-029/F-126 (theo cặp (role, model): calls, error_rate, tokens, cost_per_token) và bản đồ quality (0..1) tùy chọn theo cặp (role, model) từ M-030, when engine chấm điểm, then mỗi cặp trả `{role, model, calls, cost_per_token, error_rate, quality|null, sufficient}`; cặp có `calls` < `models.recommend.min_calls` ⇒ `sufficient=false` và không sinh gợi ý; `cost_per_token=null` hoặc `quality=null` không bao giờ bị thay bằng 0 hay coi là tốt nhất; thứ tự tất định; 0 network/LLM. (giả định: quality theo cặp (role, model) là input map tùy chọn do M-030 cung cấp khi có, vì M-030 chưa lưu tổng hợp quality theo model; thiếu ⇒ null; owner có thể đổi: BA + solution designer, OD-3) [nguồn: "chấm điểm mỗi cặp (role, model) theo 3 chỉ số có sẵn: `cost_per_token` (M-029 ledger), `error_rate` (parse fail/verdict fail), `quality` (verdict từ M-030) → xếp hạng"]
- AC-8 (Must): Given các cặp đã chấm điểm với `sufficient=true` và bộ ngưỡng settings, when sinh gợi ý theo lỗi/chi phí, then: (a) `error_rate` > `models.recommend.error_rate_threshold` và có ứng viên cùng role có `error_rate` thấp hơn ⇒ gợi ý `reason="error_rate"`; (b) `cost_per_token` vượt `models.recommend.cost_usd_per_mtok_threshold` và có ứng viên cùng role rẻ hơn ≥ `models.recommend.min_saving_pct`% với `quality` không kém hơn (`quality_candidate` ≥ `quality_current` − `models.recommend.quality_tolerance`, hoặc cùng tầng khi một trong hai quality null) và `error_rate` không tệ hơn ⇒ gợi ý `reason="cost"`; mỗi gợi ý gồm `{role, from_model, to_model, reason, estimated_saving_pct, quality_comparable, calls}` với `from_model` là model binding hiện tại của role; (giả định ngưỡng mặc định: min_calls=20, error_rate_threshold=0.10, cost_usd_per_mtok_threshold=5.0, min_saving_pct=25, quality_tolerance=0.05; product owner có thể đổi, OD-2) [nguồn: "sinh **gợi ý** khi: chi phí vượt ngưỡng (gợi ý model rẻ hơn cùng tầng chất lượng), tỷ lệ lỗi cao (gợi ý model mạnh hơn)"]
- AC-9 (Must): Given model hiện tại của role và pricing catalog M-029/F-097, when sinh gợi ý theo catalog, then model trong pricing catalog chưa được quan sát, có giá thấp hơn model hiện tại và thoả capability bắt buộc của tầng (tier 4 ⇒ `vision=true`) ⇒ gợi ý `reason="catalog"`, `calls=0`, `quality_comparable=null`; tối đa 1 gợi ý mỗi role (ưu tiên `error_rate` > `cost` > `catalog`; hoà ⇒ `to_model` nhỏ hơn theo thứ tự chữ); ứng viên rỗng hoặc không có candidate tốt hơn ⇒ không gợi ý (0 gợi ý cho role đó); cùng snapshot dữ liệu + ngưỡng ⇒ cùng danh sách và cùng thứ tự. [derived: quy tắc ưu tiên/dedup và shape gợi ý do nhà thiết kế tinh chỉnh] [nguồn: "hoặc model mới xuất hiện trong catalog rẻ/tốt hơn."]
- AC-10 (Must): Given một gợi ý đã sinh, when chạy engine hoặc duyệt gợi ý, then engine không tự ghi settings/bindings, không gọi LLM/network và không tạo audit row; duyệt gợi ý là hành vi tường minh của operator gọi `PUT /models/bindings` hiện có (F-059, `if_revision`) nên binding chỉ đổi sau thao tác đó; gọi lặp trên cùng snapshot không đổi trạng thái nào. [derived: tách soạn gợi ý khỏi áp dụng] [nguồn: "Gợi ý hiển thị ở Configuration Center (M-020) để người dùng duyệt một cú click."]
- AC-11 (Must): Given orchestrator đã mount route, when gọi `GET /models/recommendations` với query tùy chọn `project_id`, `run_id`, `role`, then không có token loopback ⇒ 401 trước khi đọc dữ liệu; có token ⇒ 200 `{suggestions: [...], thresholds: {...}}` read-only; query sai kiểu/giá trị ⇒ 422 typed; DB rỗng hoặc không có cặp đủ điều kiện ⇒ 200 `suggestions=[]` (không 500); route không đăng ký khi app dựng không kèm settings key. [derived: route HTTP cho UI M-020/F-121] [nguồn: "Gợi ý hiển thị ở Configuration Center (M-020) để người dùng duyệt một cú click."]
- AC-12 (Must): Given các settings key ngưỡng non-secret trên ladder M-015 (`models.recommend.min_calls`, `models.recommend.error_rate_threshold`, `models.recommend.cost_usd_per_mtok_threshold`, `models.recommend.min_saving_pct`, `models.recommend.quality_tolerance`), when ghi giá trị sai kiểu/sai miền, then 422 typed, 0 row settings + 0 audit row, ngưỡng cũ còn nguyên; write hợp lệ ⇒ 1 row settings + 1 audit row, hiệu lực từ lần đọc kế tiếp; key vắng ⇒ dùng mặc định; payload gợi ý/API không chứa prompt, response hay secret; 0 migration/DDL, 0 dependency runtime mới; test usage/models hiện có vẫn xanh. [derived: tên key và miền hợp lệ do nhà thiết kế chốt] [nguồn: "Đề xuất định kỳ: engine chấm điểm (cost, error_rate, quality) → sinh gợi ý đổi model khi vượt ngưỡng"]

## In Scope

- Engine chấm điểm cặp (role, model) và sinh gợi ý theo bộ ngưỡng (đề xuất `app/llm/recommendation.py`, tên do nhà thiết kế chốt).
- Bộ settings key ngưỡng non-secret trên ladder M-015.
- Route read-only `GET /models/recommendations` sau loopback token gate cho M-020/F-121.
- Câu hiển thị gợi ý dạng "Gợi ý: chuyển <Role> từ <X> sang <Y> — tiết kiệm ~<Z>%, chất lượng tương đương" (trường dữ liệu để UI dựng).

## Out of Scope

- Tự động đổi binding/model hoặc ghi settings khi có gợi ý (chỉ operator duyệt qua `PUT /models/bindings`).
- Scheduler nền / job định kỳ (giả định tính theo yêu cầu tại lần đọc; product owner có thể thêm chu kỳ nền, OD-5).
- Lưu quality per (role, model) vào DB (M-030/F-127 sở hữu); nguồn quality hiện chưa có ⇒ default null.
- Chấm điểm chất lượng bằng LLM judge, UI Configuration Center (M-020/F-121), thay đổi pricing catalog (M-029/F-097).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|

| Operator (người dùng cục bộ, loopback token) | read + write | Đọc gợi ý; ghi settings ngưỡng (M-015); duyệt gợi ý = `PUT /models/bindings` (F-059) |
| Configuration Center (M-020/F-121) | read-only | Gọi `GET /models/recommendations`; 401 nếu thiếu token |
| Reviewer / anonymous | none | Route nằm sau loopback token gate của `app.api.server` |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|

| `ScoredPair` | `{role, model, calls, cost_per_token: number \| null, error_rate: number \| null, quality: number \| null, sufficient: bool}` |
| `Suggestion` | `{role, from_model, to_model, reason: "cost" \| "error_rate" \| "catalog", estimated_saving_pct: number \| null, quality_comparable: bool \| null, calls: int}` |
| Settings `models.recommend.*` | 5 key non-secret: `min_calls` (int ≥ 1), `error_rate_threshold` (0..1), `cost_usd_per_mtok_threshold` (≥ 0), `min_saving_pct` (1..100), `quality_tolerance` (0..1) |
| `GET /models/recommendations` | `200 {suggestions: [Suggestion], thresholds: {...}}`; `401`; `422` typed |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|

| BR-5 | `null` không bị coi là 0/tốt nhất; `calls < min_calls` ⇒ không gợi ý; tối đa 1 gợi ý/role | AC-7, AC-8, AC-9 | derived |
| BR-6 | Gợi ý chỉ cố vấn; không tự ghi settings/bindings; duyệt = PUT bindings hiện có | AC-10 | report §5 |
| BR-7 | Ngưỡng là settings non-secret (M-015): 1 audit row/write, 422 ⇒ 0 row + 0 audit | AC-12 | M-015 |
| BR-8 | Thiếu quality ⇒ không so sánh quality (cùng tầng + error_rate không tệ hơn); gợi ý catalog luôn `calls=0` | AC-8, AC-9 | report §4.5 |

## Testing Strategy

(populated by qa stage)
