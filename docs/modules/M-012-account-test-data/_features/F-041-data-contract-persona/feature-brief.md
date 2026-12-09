---
id: F-041
name: "Data Contract &amp; Persona"
slug: data-contract-persona
module-id: M-012
status: proposed
classification: local
priority: medium
created: "2026-12-08T12:05:33Z"
last-updated: "2026-12-09T08:20:00Z"
locked-fields: []
version: 2
consumed_by_modules: ["M-013"]
source-paths:
  - services/agent-orchestrator/app/schemas/test_data.py
  - services/agent-orchestrator/app/generator/case.py
  - services/agent-orchestrator/app/data/binding.py
  - services/agent-orchestrator/tests/test/test_data_contract.py
---

# Feature: Data Contract &amp; Persona

## Description

Mỗi case do M-011 sinh ra phải mang một **hợp đồng dữ liệu** (`data_contract`) nói rõ nó cần
dữ liệu gì: persona (`persona_ref`), nhà cung cấp dữ liệu (`provider`), họ dữ liệu
(`dataset_kind`), khoá seed (`seed_key`) và dataset đã cấp (nếu có). Hợp đồng là bản ghi có
schema đóng chứ không phải chuỗi tự do: danh sách trường và danh sách `provider` đều đóng, mọi
giá trị bí mật bên trong chỉ là `secret_ref`. Bước **bind** chạy trong luồng sinh case
(`app/generator/case.py` → `generate_cases`) trước khi case được render ra
`cases/case_set.json` hay ghi DB, nên không tồn tại case "chưa quyết định dữ liệu" ở đầu ra.

Persona là blueprint vai trò **không bí mật** (bảng `personas`, migration 3): nhóm người dùng,
tenant, quyền, môi trường — tham chiếu bằng natural key `persona_key` thay vì nhúng giá trị vào
kịch bản. Khi persona gắn với một account thật, bảng chỉ giữ `secret_ref`; giá trị thô sống ở
secret store (F-044).

## Business Intent

Điều kiện ra của P3 là "100% case có data binding"; một case thiếu ngữ cảnh dữ liệu chỉ là
skeleton — chạy được nhưng không chứng minh điều gì. Bằng cách buộc mọi case phải có một quyết
định dữ liệu (bind được, hoặc bị gắn cờ review), sản phẩm đổi "test trông như thật" thành "test
biết mình cần gì": reviewer nhìn thấy đúng chỗ cần bổ sung thay vì một ca kiểm thử bịa dữ liệu
rồi fail vì lý do sai, và dữ liệu không còn bị rải literal trong kịch bản.

## Flow Summary

**Luồng chính.** Case set từ M-011 → binding pass đi từng case → đọc `data_contract` → resolve
`persona_ref` trong `personas` → chọn `provider` theo hợp đồng (hoặc mặc định D3) → ghi lại
`data_contract` với `status = BOUND` và `review_flag` tương ứng → trả case set cho bước render /
persist. Tổng hợp theo status được ghi kèm case set để QA và reviewer đếm được.

**Luồng rẽ nhánh.** Hợp đồng không nêu `provider` → lấy mặc định D3 (`api_seed`; môi trường dev
là `db_fixture`). Hợp đồng nêu persona nhưng chưa cấp dataset → bind ở mức `CONTRACT_ONLY`;
việc provision để F-042 làm tại thời điểm chạy.

**Luồng lỗi.** Không có hợp đồng → `status = MISSING_CONTRACT` + `review_flag =
ASSUMPTION_NEEDS_REVIEW`, `test_data` chỉ còn khoá cấu trúc, **không** sinh giá trị mẫu.
`persona_ref` không tồn tại → `UnknownPersonaError`, cả case set bị từ chối (không gán ngầm
persona mặc định). Hợp đồng có trường lạ hoặc `provider` ngoài closed set →
`InvalidDataContractError`. Hợp đồng chứa literal trông như bí mật → `SecretLiteralRefusedError`.

## Acceptance Criteria

- AC-1 (Must): Given một case set sinh từ M-011, when binding pass chạy xong, then 100% case có
  `data_contract` khác null với `status ∈ {BOUND, CONTRACT_ONLY, MISSING_CONTRACT}`, số case
  không có quyết định dữ liệu = 0, và số đếm theo từng `status` có trong summary của case set.
  (nguồn: PLAN §2 P3 F-041 — "100% case bind contract"; "Điều kiện ra: 100% case có data binding")
- AC-2 (Must): Given một case có `data_contract.persona_ref` không tồn tại trong `personas`,
  when bind, then `UnknownPersonaError` được raise và không file hay hàng DB nào của case set
  được ghi (all-or-nothing). (nguồn: PLAN §2 P3 F-041 — "validate toàn bộ mẫu")
- AC-3 (Must): Given một case không có hợp đồng, when bind, then `data_contract.status =
  MISSING_CONTRACT`, `review_flag = ASSUMPTION_NEEDS_REVIEW`, `test_data` không chứa giá trị dữ
  liệu tự sinh nào (chỉ `scenario_id`/`flow_id`), và case vẫn nằm trong set để reviewer đếm được.
  (nguồn: PLAN §2 P3 F-041 — "thiếu contract → `review_flag`, không sinh mò")
- AC-4 (Must): Given cùng input (case set + `personas`), when sinh và bind hai lần, then
  `cases/case_set.json` byte-identical và `data_contract` (gồm `seed_key`) giống nhau; kết quả
  không phụ thuộc wall-clock, thứ tự dict hay RNG không seed.
  [derived: M-011 F-038 giữ tất định byte-identical; trường thêm vào không được phá tính chất đó]
- AC-5 (Must): Given hợp đồng có trường ngoài schema, `provider` ngoài closed set, `persona_ref`
  rỗng, hoặc literal mật khẩu/token/connection string, when validate, then bị từ chối với lỗi có
  tên (`InvalidDataContractError` / `SecretLiteralRefusedError`) và không ghi gì.
  [derived: P3 "validate toàn bộ mẫu" + F-044 AC-20 "chỉ lưu ref"]
- AC-6 (Must): Given bảng `personas`, when upsert cùng `persona_key` hai lần với cùng nội dung,
  then chỉ một hàng tồn tại (natural key unique), `version` không tăng khi nội dung không đổi, và
  bản ghi trả qua API không chứa bí mật thô — chỉ `secret_ref`.
  [derived: idempotency của nguồn dữ liệu + BR-2 của module]

## In Scope

- Schema `data_contract` (closed field set, closed `provider` set, `status` enum) trong
  `app/schemas/test_data.py`; trường `data_contract` thêm additive vào `TestCaseArtifact`.
- Bước bind trong `app/generator/case.py` (`generate_cases`): gán `data_contract`, quyết định
  `review_flag`, dựng `seed_key` tất định từ `(case_key, data_contract)`.
- Bảng `personas` (migration 3) + upsert theo `persona_key`, đọc theo `persona_ref`.
- Từ chối có tên cho 3 lỗi ở Flow Summary; summary đếm theo status.

## Out of Scope

- Sinh scenario/kịch bản và `requirement_ref` — thuộc M-011 (F-037/F-038), không sửa hợp đồng đó.
- Provision/teardown dữ liệu thật — F-042; cấp account/lease — F-043.
- Kho secret vật lý và quét rò rỉ — F-044 (F-041 chỉ từ chối literal bí mật ở đầu vào).
- UI xem/sửa persona, màn hình review — M-007.
- Suy luận hợp đồng từ SiteModel hoặc từ LLM — không làm ở P3.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator | owner | Tạo/sửa `personas` trên máy local; là người duy nhất sửa dữ liệu tham chiếu |
| reviewer | read | Đọc case có `review_flag = ASSUMPTION_NEEDS_REVIEW` và `data_contract.status` |
| worker (tiến trình chạy case) | none | Read-only trên `personas`; không được tạo persona lúc chạy |

## Entities

```yaml
personas:            # migration 3
  persona_key: TEXT UNIQUE        # natural key, ổn định qua các lần chạy
  display_name: TEXT NOT NULL
  tenant: TEXT
  environment: TEXT               # dev|staging|prod của hệ thống dưới test
  roles: JSON                     # danh sách quyền, không bí mật
  secret_ref: TEXT NULL           # chỉ tham chiếu, không bao giờ là giá trị thô
  version: INTEGER NOT NULL
  created_at, updated_at: TEXT
data_contract:       # giá trị JSON trên case, không phải bảng riêng
  persona_ref: str
  provider: str                   # closed set do F-042 đăng ký
  dataset_kind: str
  seed_key: str                   # suy ra tất định từ case_key + contract
  dataset_key: str | null
  status: BOUND | CONTRACT_ONLY | MISSING_CONTRACT
  missing_reason: str | null
```

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F041-1 | Mọi case ở đầu ra của generator có `data_contract` khác null; giá trị `status` chỉ trong 3 literal đã định | `generate_cases` | PLAN §2 P3 F-041 "100% case bind contract" |
| BR-F041-2 | `seed_key = sha256(case_key \| persona_ref \| provider \| dataset_kind)` — không dùng thời gian hay RNG | binding pass | derived: AC-4 |
| BR-F041-3 | Thiếu hợp đồng thì gắn cờ, không bịa dữ liệu và không loại case khỏi set | binding pass | PLAN §2 P3 F-041 "không sinh mò" |
| BR-F041-4 | `persona_ref` không resolve được là lỗi, không phải cảnh báo; không có persona mặc định ngầm | binding pass | derived: AC-2 |
| BR-F041-5 | Hợp đồng chỉ mang `secret_ref`; literal bí mật bị từ chối tại validate | schema `test_data` | MASTER_SPECIFICATION §7.1 / ADR-006 |

## Testing Strategy

QA wave 1 sở hữu tên test và oracle; cổng dự kiến của feature:
`python -m pytest services/agent-orchestrator/tests/test/test_data_contract.py -q`.
Negative control: (a) một case bị xoá `data_contract` phải xuất hiện dưới dạng
`MISSING_CONTRACT` + `review_flag`, không biến mất khỏi set; (b) một hợp đồng bị sửa tay thành
literal password phải làm cổng đỏ ở AC-5; (c) chạy bind hai lần phải ra cùng bytes (AC-4).
