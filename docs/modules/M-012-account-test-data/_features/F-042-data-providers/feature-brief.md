---
id: F-042
name: "Data Providers"
slug: data-providers
module-id: M-012
status: proposed
classification: local
priority: medium
created: "2026-12-08T12:05:34Z"
last-updated: "2026-12-09T08:20:00Z"
locked-fields: []
version: 2
consumed_by_modules: ["M-013"]
source-paths:
  - services/agent-orchestrator/app/data/providers/base.py
  - services/agent-orchestrator/app/data/providers/static_fixture.py
  - services/agent-orchestrator/app/data/providers/generated.py
  - services/agent-orchestrator/app/data/providers/api_seed.py
  - services/agent-orchestrator/app/data/providers/db_fixture.py
  - services/agent-orchestrator/tests/test/test_data_providers.py
---

# Feature: Data Providers

## Description

Một interface duy nhất `DataProvider` với ba thao tác — `capability()` (provider phục vụ được
`dataset_kind`/môi trường nào), `provision(contract, seed_key) -> Dataset` (cấp dữ liệu và trả
`dataset_key` + rows đã mask + `secret_ref`), và `teardown(dataset) -> TeardownReceipt` (dọn và
chứng minh đã dọn) — và **bốn** impl cùng tuân interface đó: `api_seed` (gọi API của hệ thống
dưới test để tạo dữ liệu; là provider chuẩn theo D3), `db_fixture` (nạp fixture vào DB của hệ
thống dưới test; chỉ môi trường dev theo D3), `static_fixture` (đọc file JSON/CSV khai báo sẵn,
không side effect), và `generated` (sinh dữ liệu theo luật từ `seed_key`, không side effect).
Provider chỉ trả dữ liệu không bí mật; credential đi kèm dưới dạng `secret_ref`. Dataset được
ghi vào bảng `datasets` (migration 3) với natural key `(provider, dataset_kind, seed_key)` nên
`seed_key` idempotent: gọi lại không tạo thêm dữ liệu.

## Business Intent

Dữ liệu test phải là thứ rời khỏi kịch bản và chạy được ở nhiều môi trường: cùng một case, cùng
một hợp đồng, bốn cách cấp dữ liệu khác nhau. D3 chốt `api_seed` là chuẩn doanh nghiệp và
`db_fixture` chỉ dùng ở dev, nên sản phẩm không phụ thuộc quyền ghi DB của môi trường thật. Hai
provider không side effect (`static_fixture`, `generated`) cho phép test tất định và chạy trong
CI, còn `teardown` kiểm chứng được là điều kiện để dữ liệu rác không tích tụ qua hàng nghìn lần
chạy.

## Flow Summary

**Luồng chính.** Hợp đồng của case → chọn provider theo `contract.provider`, đối chiếu
`capability()` với môi trường hiện tại → chuẩn hoá `seed_key` (đã suy ra tất định ở F-041) →
`provision` → provider trả `Dataset` (rows + `secret_ref`) → ghi/khôi phục hàng `datasets` →
trả dataset cho bước thực thi; cuối run gọi `teardown` và lưu receipt.

**Luồng rẽ nhánh.** `(provider, dataset_kind, seed_key)` đã tồn tại và chưa bị teardown → trả
lại dataset cũ với `reused = true`, không gọi backend lần nữa. Hợp đồng không nêu provider →
`api_seed` (dev: `db_fixture`) theo D3.

**Luồng lỗi.** `provider` ngoài registry → `UnknownProviderError`. `db_fixture` ở môi trường
không phải dev → `ProviderNotAllowedError`, không fallback âm thầm sang provider khác. Fixture
chứa literal bí mật → từ chối cấp dataset (`ProviderSecretRefusedError`). `teardown` ném lỗi →
dataset được đánh `LEAKED` kèm lý do, receipt **không** nói `cleaned`, và lần provision sau cùng
`seed_key` báo `LeakedDatasetError` thay vì cấp lại dữ liệu bẩn.

## Acceptance Criteria

- AC-7 (Must): Given hợp đồng trỏ bất kỳ provider nào trong 4 (`api_seed`, `db_fixture`,
  `static_fixture`, `generated`), when provision, then cả 4 tuân cùng interface — cùng tên thao
  tác, cùng kiểu trả `Dataset`/`TeardownReceipt`, cùng bộ lỗi — và conformance test lặp qua
  registry pass 4/4. (nguồn: PLAN §2 P3 F-042 — "Cùng interface"; "test từng provider")
- AC-8 (Must): Given cùng `(provider, dataset_kind, seed_key)`, when `provision` lần thứ hai,
  then `dataset_key` giống lần đầu, `datasets` chỉ có đúng một hàng, `reused = true`, và số hàng
  dữ liệu do provider tạo không tăng. (nguồn: PLAN §2 P3 F-042 — "`seed_key` idempotent")
- AC-9 (Must): Given dataset đã provision, when `teardown`, then receipt chứng minh dọn sạch:
  `static_fixture`/`generated` còn 0 hàng; `api_seed`/`db_fixture` có probe trả `absent` cho mọi
  entity của dataset; và `teardown` lần hai là no-op trả `already_cleaned`.
  (nguồn: PLAN §2 P3 F-042 — "`teardown` kiểm chứng được")
- AC-10 (Must): Given môi trường `staging`/`prod`, when hợp đồng trỏ `db_fixture`, then
  `ProviderNotAllowedError` và không gọi backend; `api_seed` vẫn được phép ở mọi môi trường.
  (nguồn: PLAN §6 D3 — "API seed là chuẩn; `db_fixture` chỉ môi trường dev")
- AC-11 (Must): Given `teardown` thất bại (backend từ chối), when xử lý kết quả, then hàng
  `datasets` ghi `status = LEAKED` kèm lý do, receipt không mang `cleaned`, và lần `provision`
  kế tiếp với cùng `seed_key` raise `LeakedDatasetError` thay vì cấp lại dữ liệu bẩn.
  [derived: idempotency AC-8 không được che dấu dữ liệu chưa dọn]
- AC-12 (Must): Given fixture chứa literal bí mật (password, token, connection string), when
  provision, then provider từ chối trước khi ghi DB (`ProviderSecretRefusedError`), và `Dataset`
  trả về trong mọi trường hợp hợp lệ chỉ chứa giá trị không bí mật cùng `secret_ref`.
  [derived: F-044 AC-20 + MASTER_SPECIFICATION §7.1]

## In Scope

- `DataProvider` protocol + registry đóng (`app/data/providers/base.py`), 4 impl trong
  `app/data/providers/*.py`, mỗi impl khai `capability()`.
- Bảng `datasets` (migration 3): natural key `(provider, dataset_kind, seed_key)`, `status`
  (`ACTIVE|TORN_DOWN|LEAKED`), `rows_json` (đã mask), `teardown_receipt`.
- Chuẩn hoá `seed_key` từ hợp đồng, tái dùng dataset, xử lý teardown lỗi.

## Out of Scope

- Suy ra `data_contract`/`seed_key` từ case — F-041 (F-042 chỉ tiêu thụ).
- Cấp và thu hồi account/lease — F-043.
- Ghi giá trị bí mật vào store, quét rò rỉ evidence — F-044.
- UI cấu hình provider, quản lý fixture — M-007.
- Tạo dữ liệu trên môi trường production: mọi provider ghi dữ liệu chỉ chạy ngoài `prod`; đường
  chạy prod thuộc M-013.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator | owner | Khai báo fixture/endpoint provider trên máy local |
| worker (tiến trình chạy case) | write | Chỉ `provision`/`teardown` dataset do chính run của mình tạo |
| QA/CI | write | Chỉ với `static_fixture`/`generated` (không side effect) |
| reviewer | read | Đọc `datasets.status`, `teardown_receipt` để xác nhận đã dọn |

## Entities

```yaml
datasets:            # migration 3
  dataset_key: TEXT PRIMARY KEY  # sha256(provider|dataset_kind|seed_key)[:16]
  provider: TEXT NOT NULL
  dataset_kind: TEXT NOT NULL
  seed_key: TEXT NOT NULL
  status: ACTIVE | TORN_DOWN | LEAKED
  rows_json: JSON NOT NULL       # đã mask, chỉ giá trị không bí mật + secret_ref
  leak_reason: TEXT NULL
  created_at, torn_down_at: TEXT
  UNIQUE(provider, dataset_kind, seed_key)
Dataset (giá trị trả về, không phải bảng)
  dataset_key, rows, secret_refs, reused: bool
TeardownReceipt
  dataset_key, cleaned: bool, checked: [entity], at
```

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F042-1 | Bốn impl cùng interface; registry đóng — tên provider lạ bị từ chối, không auto-detect | `providers/base.py` | PLAN §2 P3 F-042 "Cùng interface" |
| BR-F042-2 | `(provider, dataset_kind, seed_key)` là natural key; provision lặp lại trả dataset cũ | `datasets` | PLAN §2 P3 F-042 "`seed_key` idempotent" |
| BR-F042-3 | `db_fixture` chỉ dev; sai môi trường là lỗi, không fallback | registry + capability | PLAN §6 D3 |
| BR-F042-4 | Teardown thất bại không bao giờ được ghi như đã dọn; dataset mang `LEAKED` | `teardown` | derived: AC-11 |
| BR-F042-5 | Dataset chỉ chứa dữ liệu không bí mật + `secret_ref` | `provision` | MASTER_SPECIFICATION §7.1 |

## Testing Strategy

QA wave 1 sở hữu tên test và oracle; cổng dự kiến của feature:
`python -m pytest services/agent-orchestrator/tests/test/test_data_providers.py -q`.
Negative control: (a) xoá một provider khỏi registry → AC-7 đỏ; (b) gọi `provision` hai lần phải
chỉ còn một hàng `datasets` (AC-8 đỏ nếu provider tự sinh `seed_key` mới); (c) làm `teardown`
ném lỗi giả lập → AC-11 đỏ nếu receipt vẫn báo `cleaned`.
