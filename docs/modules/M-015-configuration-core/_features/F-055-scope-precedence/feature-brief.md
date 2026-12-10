---
id: F-055
name: Scope & Precedence
slug: scope-precedence
module-id: M-015
status: proposed
classification: local
priority: medium
created: 2026-12-10T05:48:26Z
last-updated: 2026-12-10T07:14:39Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/settings/resolve.py
  - services/agent-orchestrator/tests/test/test_settings_resolve.py
---
# Feature: Scope & Precedence

## Description

F-055 định nghĩa **ba lớp** của một giá trị cấu hình và **thứ tự thắng** giữa chúng: `global` (`scope_id` rỗng) < `workspace` < `project`. Một key có thể có row ở một, hai hoặc ba lớp; giá trị hiệu lực là row ở lớp cao nhất đang tồn tại, và khi không lớp nào có row thì rơi về `default` của registry (F-054). Feature này cũng là nơi bắt buộc **giải thích được**: `explain()` phải liệt kê từng lớp theo đúng thứ tự ladder, nói lớp nào đang thắng và giá trị nào bị che, để người vận hành trả lời được câu "vì sao giá trị này lại như vậy" mà không phải mở DB. Cuối cùng, ladder chỉ đáng tin nếu dữ liệu của project này không rò sang project khác: mọi truy vấn bị giới hạn trong đúng `scope_id` được hỏi, kể cả khi hai project dùng chung một workspace.

## Business Intent

Nhu cầu cấu hình luôn có ba tầng: giá trị mặc định của sản phẩm, giá trị chung cho một workspace (nhiều project cùng thư mục làm việc), và giá trị riêng của từng project. Không có ladder, người dùng phải sửa từng project hoặc không hiểu vì sao hai project cùng cấu hình lại chạy khác nhau; có ladder nhưng không giải thích được thì cũng không kiểm chứng được, và một lần rò rỉ giá trị giữa hai project là một lỗi tin cậy nghiêm trọng hơn nhiều so với việc thiếu tính năng. Vì vậy F-055 chuẩn hoá ba cấp, hành vi xoá-override-trả-về-kế-thừa, `explain()` và ranh giới cách ly giữa các project.

## Flow Summary

`resolve(key, scope, scope_id)` → xác định workspace của project đang xét (khi `scope=project`, lấy `workspace_path` của project đó) → đọc row ở ba lớp theo thứ tự `global` (`scope_id=''`), `workspace` (`scope_id=<workspace chuẩn hoá>`), `project` (`scope_id=<project id>`) → lớp cao nhất **có row** thắng và trở thành `source` → không lớp nào có ⇒ `default` của registry (`source: "default"`), không có default ⇒ `source: "none"`, `value: null` → `explain()` trả đủ ba mục theo thứ tự ladder với `present`, `value` (che nếu secret), `set_at`, và đúng một mục `effective: true` → `DELETE` một lớp ⇒ row mất, lần đọc sau tự rơi về lớp kế tiếp → mọi truy vấn chỉ đọc row trong đúng `scope_id` được hỏi, không fallback sang project khác.

## Acceptance Criteria

- **F-055-AC-1** (Must): Given cùng key `k` có row ở `global` (giá trị `g`, revision 3), ở workspace của `P` (giá trị `w`, revision 2) và ở project `P` (giá trị `p`, revision 1), when resolve `k` tại `scope=project&scope_id=P`, then giá trị hiệu lực là `p` với `source={"scope":"project","scope_id":"P"}`; xoá row project thì giá trị là `w`; xoá tiếp row workspace thì là `g`; kết quả không phụ thuộc thứ tự tạo row. (nguồn: "Precedence global < workspace < project")
- **F-055-AC-2** (Must): Given ba lớp như AC-1, when gọi `GET /settings/explain/{k}?scope=project&scope_id=P`, then trả đúng ba mục theo thứ tự `global`, `workspace`, `project`; mỗi mục có `scope`, `scope_id`, `present`, `value` (che nếu key secret), `set_at`; đúng một mục `effective: true` và nó khớp `source` mà `GET /settings` trả cho cùng key; lớp không có row có `present=false`, `value=null`. (nguồn: "explain() lists each layer and where the effective value comes from")
- **F-055-AC-3** (Must): Given project `P` đang override key `k` (workspace có giá trị `w`, global có `g`), when `DELETE /settings/{k}?scope=project&scope_id=P` với `If-Match` đúng, then row project biến mất và lần `GET` kế tiếp trả `w` + `source={"scope":"workspace",…}`; xoá nốt row global của key có `default` thì `GET` trả `default` + `source="default"`; mỗi lần xoá để lại đúng một audit row. (nguồn: "deleting an override returns the inherited value")
- **F-055-AC-4** (Must): Given project `P1` và `P2` đều có override key `k` với giá trị khác nhau, when đọc hoặc ghi tại `P1`, then giá trị hiệu lực và `explain()` của `P1` chỉ chứa row `scope_id=P1` (0 mục `scope_id=P2`); ghi `P2` không đổi giá trị, `revision` hay ETag của `P1`; `GET /settings` tại `P1` không trả giá trị nào chỉ tồn tại ở `P2`. (nguồn: "no leaking of another project's values")
- **F-055-AC-5** (Must, boundary — scope identity): Given scope không thuộc `{global,workspace,project}`, hoặc `scope=global` kèm `scope_id` khác rỗng, hoặc `scope=project|workspace` với `scope_id` rỗng/không trỏ tới record tồn tại (`projects.id` cho project, `projects.workspace_path` cho workspace), when gọi API, then 422 nêu `scope`/`scope_id` (`unknown_scope_id` hoặc `invalid_scope_id`) và 0 row được ghi; đồng thời `INSERT` trực tiếp vi phạm CHECK của bảng bị SQLite từ chối bằng `sqlite3.IntegrityError`. (nguồn: "scope CHECK IN ('global','workspace','project')" / "CHECK((scope='global')=(scope_id=''))")
- **F-055-AC-6** (Must): Given key `k` khai `allowed_scopes=["global"]`, when `PUT /settings/{k}` với `scope=project`, then 422 `scope_not_allowed` nêu `key` và scope bị từ chối, 0 row và 0 audit; cùng giá trị đó ghi ở `scope=global` trả 200. (nguồn: "every key declares schema/type/default/allowed scopes")
- **F-055-AC-7** (Must): Given key `k` khai `default=null` và không có row ở lớp nào, when `GET /settings` và `explain()` tại một project, then trả `value=null`, `source="none"`, cả ba mục `present=false`, không exception, và không có giá trị bịa nào được trả thay cho "chưa đặt". [derived: contract chỉ nói "deleting an override returns the inherited value"; trường hợp không còn giá trị kế thừa cần một quy ước để oracle kiểm được]

## In Scope

- Ladder ba cấp `global` < `workspace` < `project` và quy tắc "lớp cao nhất có row thắng".
- `resolve()` trả giá trị hiệu lực kèm `source` (scope + scope_id, `"default"` hoặc `"none"`).
- `GET /settings?scope=&scope_id=` (danh sách giá trị hiệu lực) và `GET /settings/explain/{key}` (từng lớp).
- Ngữ nghĩa xoá override: row mất ⇒ giá trị kế thừa trở lại.
- Cách ly giữa các project (kể cả hai project chung một workspace).
- Ràng buộc `scope`/`scope_id` ở cả API và CHECK của bảng; kiểm `allowed_scopes` của registry.

## Out of Scope

- Ghi/đọc ETag, audit append-only, chống ghi đè cũ và phát WS (F-056).
- Kiểu dữ liệu, `default` mặc định và fail-fast registry (F-054).
- Hiển thị chuỗi nguồn trên UI Configuration Center (M-020/F-072) — F-055 chỉ định nghĩa payload.
- Nhiều hơn ba cấp kế thừa (nhóm/tổ chức/máy chủ), đồng bộ cấu hình giữa nhiều máy.
- Kế thừa giá trị từ file `.env` hay `settings.json` cũ; di trú cấu hình hiện có.
- Quyết định cách một workspace được định danh — xem OD-1 trong `ba/00-lean-spec.md`.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Operator/QA | writer theo scope | Ghi/xoá ở `global` hoặc ở project mình quản lý; không đọc được giá trị riêng của project khác. |
| Settings store (in-process) | resolver | Tính giá trị hiệu lực; không cache qua thay đổi (F-056 phát event sau commit). |
| M-020 (Configuration Center) | reader | Đọc `source`/`explain` để hiển thị "giá trị này đến từ đâu". |
| M-002 (projects) | dependency | Nguồn `projects.id` và `projects.workspace_path` để kiểm `scope_id` và suy ra lớp workspace. |
| `Repository` (M-009) | dependency | Đọc/ghi DB; F-055 không mở kết nối riêng. |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `ScopeLayer` | Một lớp của ladder: `global` (`scope_id=''`), `workspace` (`scope_id=workspace chuẩn hoá`), `project` (`scope_id=project id`). |
| `ResolvedValue` | `key`, `value` (hoặc `null`), `source` (`{"scope","scope_id"}` \| `"default"` \| `"none"`), `revision` (`null` khi không có row), `etag`. |
| `ExplainEntry` | `scope`, `scope_id`, `present: bool`, `value` (che nếu secret), `set_at`, `effective: bool`. |
| `ScopeRef` | Cặp `(scope, scope_id)` hợp lệ theo invariant `(scope='global') ⇔ (scope_id='')` và tồn tại trong dữ liệu tham chiếu. |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-F055-1 | Thứ tự ladder cố định `global` < `workspace` < `project`; không lớp nào được cấu hình để "thắng" ngoài thứ tự này. | resolve | "Precedence global < workspace < project" |
| BR-F055-2 | "Không có row" là một trạng thái hợp lệ: đọc phải rơi xuống lớp kế tiếp, không được trả giá trị cũ đã bị xoá và không được tạo row ngầm. | resolve/delete | AC-F055-3, AC-F055-7 |
| BR-F055-3 | Truy vấn bị giới hạn trong đúng `scope_id` được hỏi; không có đường fallback sang project khác khi thiếu `scope_id`. | isolation | "no leaking of another project's values" |
| BR-F055-4 | `(scope='global') = (scope_id='')` là bất biến kép: ép ở API (422) **và** ở CHECK của bảng (`sqlite3.IntegrityError`). | schema/API | "CHECK((scope='global')=(scope_id=''))" |
| BR-F055-5 | `scope_id` phải trỏ tới record tồn tại vì bảng không có FK (đánh đổi đã ghi ở phụ lục §E); validator là lớp bù duy nhất. | API | phụ lục §E "mất ràng buộc FK/SQL; bù bằng validator" |
| BR-F055-6 | `allowed_scopes` của registry giới hạn nơi được ghi: ngoài danh sách ⇒ 422, kể cả khi scope đó hợp lệ toàn cục. | write path | "every key declares schema/type/default/allowed scopes" |
| BR-F055-7 | Workspace của một project được suy từ `projects.workspace_path` chuẩn hoá (dấu `/`, không phân biệt hoa-thường trên Windows); hai project cùng đường dẫn chia sẻ nguyên lớp workspace. | resolve | OD-1 (`ba/00-lean-spec.md`), `app/storage/db.py:21-24` |

## Testing Strategy

(populated by qa stage)
