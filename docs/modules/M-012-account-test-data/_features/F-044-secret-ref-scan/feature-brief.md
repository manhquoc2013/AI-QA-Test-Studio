---
id: F-044
name: "Secret Ref &amp; Leak Scan"
slug: secret-ref-scan
module-id: M-012
status: proposed
classification: local
priority: medium
created: "2026-12-08T12:05:35Z"
last-updated: "2026-12-09T08:20:00Z"
locked-fields: []
version: 2
consumed_by_modules: ["M-013"]
source-paths:
  - services/agent-orchestrator/app/security/secrets.py
  - services/agent-orchestrator/app/data/secrets.py
  - services/agent-orchestrator/app/security/secret_masker.py
  - services/agent-orchestrator/tests/test/test_secret_ref_scan.py
---

# Feature: Secret Ref &amp; Leak Scan

## Description

Hai lớp bảo vệ cho cùng một cam kết "zero-leak". **Lớp thứ nhất — `secret_ref`:** cách duy nhất
để một bản ghi của M-012 tham chiếu bí mật là một chuỗi ref có scheme rõ ràng
(`keyring://<service>/<key>` cho máy local, `env://<VAR>` cho CI); giá trị thô chỉ được resolve
in-process tại thời điểm dùng, không bao giờ tuần tự hoá vào DB, evidence, log hay prompt. **Lớp
thứ hai — leak scan:** trước khi evidence/artifact được publish và như một cổng kiểm định, quét
mọi cột text của bốn bảng M-012 cùng `test_cases.payload_json` và mọi file dưới thư mục evidence;
gặp mẫu bí mật thì **từ chối** kèm vị trí (bảng/cột/hàng hoặc file/offset) chứ không ghi. Masker
sẵn có (9 nhóm mẫu → đúng 5 placeholder) được mở rộng để phủ mẫu mới của M-012 (cookie/session,
bearer token dài, connection string có password, API key header) mà vẫn giữ nguyên năm
placeholder chuẩn của `SecretMasker` — dạng `[REDACTED_<LOẠI>]` với `<LOẠI>` ∈ `API_KEY`, `JWT`,
`PASSWORD`, `CONN_STR`, `PRIVATE_KEY` — và không thêm tên placeholder mới.

## Business Intent

Zero-leak là cam kết sản phẩm (MASTER_SPECIFICATION §7.1 / ADR-006 / KB-006): mọi chuỗi đi ra
LLM hoặc vào log chia sẻ đều phải mask trước. M-012 là module đầu tiên cầm **credential thật**
của account test, nên nếu mật khẩu lọt vào DB hay evidence thì toàn bộ giá trị của cam kết đó
mất — và tệ hơn, mất một cách âm thầm. `secret_ref` khiến việc lưu bí mật trở thành bất khả thi
về mặt cấu trúc, còn leak scan biến "không được để lọt" thành một cổng đo được, chạy được trên
mẫu cố tình chèn.

## Flow Summary

**Luồng chính.** Khi tạo account/persona hoặc provision dataset → giá trị bí mật được ghi vào
secret store (keyring/env) → DB chỉ nhận `secret_ref` → khi cần dùng, `resolve_secret(ref)` trả
giá trị in-process cho đúng lời gọi đang chạy. Trước khi publish evidence/artifact → `scan_paths`
quét nội dung → sạch thì ghi, và receipt scan được lưu cùng bundle.

**Luồng rẽ nhánh.** Ref hợp lệ nhưng key chưa có trong store → `UnresolvableSecretRefError` tại
thời điểm resolve (không trả chuỗi rỗng, không fallback). Nội dung đã sạch sau mask → scan pass
và ghi receipt `clean`.

**Luồng lỗi.** Scan thấy mẫu bí mật → `SecretLeakDetectedError` mang danh sách vị trí, evidence
**không** được ghi và run bị đánh dấu thất bại. `mask`/`mask_value` gặp mẫu chưa phủ → test mẫu
mới đỏ (đây là negative control của feature). Ref sai scheme (ví dụ literal secret đặt vào cột
`secret_ref`) → `InvalidSecretRefError`. `model_dump`/`repr` của bản ghi chứa ref chỉ in ref.

## Acceptance Criteria

- AC-19 (Must): Given DB đã có dữ liệu của bốn bảng M-012 và các case đã lưu, when leak scan
  chạy, then 0 khớp mẫu bí mật trên mọi cột text; khi chèn cố ý một password, một JWT, một
  cookie và một connection string, then scan phát hiện đủ 4 với vị trí bảng/cột/hàng và không ghi
  gì thêm. (nguồn: PLAN §2 P3 F-044 — "0 secret trong DB/evidence"; "quét mẫu + test masker")
- AC-20 (Must): Given một account được tạo, when đọc hàng `accounts`, then cột credential là
  `secret_ref` khớp scheme hợp lệ và không chứa giá trị bí mật; `resolve_secret` chỉ trả giá trị
  khi được gọi trong process, còn `repr`/`model_dump` của bản ghi chỉ chứa ref.
  (nguồn: PLAN §2 P3 F-044 — "chỉ lưu ref")
- AC-21 (Must): Given một evidence bundle sắp publish có chứa literal secret (mẫu cố tình), when
  scan, then `SecretLeakDetectedError` mang đường dẫn file + offset, bundle không được ghi, và run
  bị đánh dấu failed. (nguồn: PLAN §2 P3 F-044 — "0 secret trong evidence")
- AC-22 (Must): Given bộ mẫu mới của M-012 (cookie/session, bearer token dài, connection string,
  API key header), when `mask`/`mask_value` chạy, then mọi mẫu được thay bằng đúng một trong năm
  placeholder chuẩn (`[REDACTED_<LOẠI>]`, `<LOẠI>` ∈ `API_KEY`/`JWT`/`PASSWORD`/`CONN_STR`/
  `PRIVATE_KEY`), không sinh placeholder mới, và mask lần hai không đổi kết quả.
  (nguồn: PLAN §2 P3 F-044 — "masker phủ mẫu mới"; negative control "secret mẫu bị masker bắt")
- AC-23 (Must): Given một ref trỏ key không tồn tại hoặc sai scheme, when resolve, then
  `UnresolvableSecretRefError` / `InvalidSecretRefError`, không trả rỗng/None, không fallback, và
  thông điệp lỗi chỉ chứa ref chứ không chứa giá trị. [derived: cạnh missing-input của AC-20]
- AC-24 (Must): Given một dataset hoặc lease mang `secret_ref`, when tuần tự hoá sang JSON
  evidence, then chuỗi giá trị bí mật gốc (lấy trực tiếp từ store để so) không xuất hiện ở bất kỳ
  đâu trong output, còn ref giữ nguyên. [derived: AC-20 + zero-leak outbound của ADR-006]

## In Scope

- Định nghĩa `secret_ref` (scheme, parse, validate) và `resolve_secret` trong
  `app/security/secrets.py`; cầu nối store trong `app/data/secrets.py`.
- `scan_db` (bốn bảng M-012 + `test_cases.payload_json`) và `scan_paths` (evidence/artifact) với
  báo cáo vị trí; receipt scan gắn vào bundle.
- Mở rộng pattern của `SecretMasker` (`mask` / `mask_value`) cho mẫu mới, giữ nguyên 5 placeholder.

## Out of Scope

- Dựng/quản lý secret store vật lý (keyring của OS, biến môi trường của CI) — chỉ tiêu thụ.
- Thay đổi cam kết zero-leak toàn cục hoặc bộ placeholder chuẩn — thuộc M-002 / ADR-006.
- Quét mã nguồn repo, quét dependency, secret scanning của CI — việc của CI, không phải runtime.
- Xoay vòng (rotation) credential, hết hạn mật khẩu — không làm ở P3.
- Mã hoá DB at rest — ngoài phạm vi P3 (ghi nhận ở risk của module).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| operator | owner | Ghi/xoá giá trị trong secret store; không đọc được giá trị thô qua API của app |
| worker (tiến trình chạy case) | read (in-process) | Chỉ `resolve_secret(ref)` cho ref của lease/dataset mình đang dùng |
| reviewer | none | Chỉ thấy ref, receipt scan và vị trí leak — không thấy giá trị |

## Entities

```yaml
SecretRef (giá trị, không phải bảng)
  scheme: keyring | env
  raw: str        # "keyring://qa/account-01/password", "env://QA_ACC01_PASSWORD"
secret store (ngoài DB)
  key → value     # keyring của OS hoặc biến môi trường; app chỉ giữ ref
leak_finding (giá trị báo cáo)
  where: db | file
  location: "<table>.<column>[@rowid]" | "<path>#offset"
  pattern: api_key | jwt | password | conn_str | private_key | cookie | bearer
```

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F044-1 | Không cột DB và không file evidence nào chứa giá trị bí mật thô; chỉ `secret_ref` | `accounts`, `personas`, `datasets`, `account_leases`, evidence | PLAN §2 P3 F-044 "0 secret trong DB/evidence" |
| BR-F044-2 | Giá trị thô chỉ tồn tại trong bộ nhớ của lời gọi resolve; không vào log/prompt/JSON | `resolve_secret` | MASTER_SPECIFICATION §7.1 / ADR-006 |
| BR-F044-3 | Masker chỉ dùng đúng 5 placeholder chuẩn; mẫu mới phải map vào một trong 5, không thêm tên | `secret_masker.py` | ADR-006 / KB-006 |
| BR-F044-4 | Scan phát hiện leak thì từ chối publish, không "ghi rồi cảnh báo" | `scan_paths` | derived: AC-21 |
| BR-F044-5 | Ref không resolve được là lỗi chặn, không trả rỗng và không fallback giá trị mặc định | `secrets.py` | derived: AC-23 |

## Testing Strategy

QA wave 1 sở hữu tên test và oracle; cổng dự kiến của feature:
`python -m pytest services/agent-orchestrator/tests/test/test_secret_ref_scan.py -q`.
Negative control (bắt buộc, theo P3): chèn một mẫu secret thật vào một hàng `accounts` và một
file evidence → cả hai phải bị scan bắt (cổng đỏ khi bỏ sót); chạy bộ mẫu mới qua `mask` → mọi
mẫu phải thành placeholder chuẩn, không còn chuỗi gốc.
