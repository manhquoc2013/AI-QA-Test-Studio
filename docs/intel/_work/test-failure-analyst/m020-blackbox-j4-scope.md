# M020-BB-J4 — Phạm vi a11y của khối gate và ref CSS cho năm switch

**Case:** `M020-BB-J4` (suite revision 15) — run `agent-f35f521c-0bfb-4368-b9a2-fc28aeb763c0` (fail / `needs_confirmation`).
**Mục tiêu:** xác định bằng chứng a11y cho hai điểm không bind được của case: (a) năm check `visible`/`enabled` không nêu target, (b) check chữ `'Chưa chấp thuận'` đang scoped `within {role:'region', name:'MCP'}` — region đó không chứa badge.

## 0. Điều kiện đo

- App: `http://localhost:1420` (Vite dev của checkout này), API `http://127.0.0.1:8791` (bearer `dev-local-token`).
- Viewport: **1440×900** (renderer-css, DPR 1), đo qua `emulate` → observation `31662d7e-f5d7-4e9a-8cce-2c7dd7a8f702`, frame `65cc3b735eb217492b0cb890649625dc219bb1f3c719ac61a6fc1fcc11921fed`.
- Trạng thái: dialog **Cấu hình** đang mở, tab **MCP** đang active. Cây a11y đầy đủ lấy từ observation **`2b041012-c4bc-4d83-8d74-beb8733bee4a`**, frame `c1f3b6b5f6aeb8c56d57f71a91407b1c09b4aed6fd3411b06be67c908efa4b2e` (`interactive:false`, toàn bộ cây).
- Dữ liệu store tại thời điểm đo (khác baseline của case, xem §7): 4 dòng bị gate giữ lại; chỉ `MCP-CONTEXT7` mang quyết định `opt_in_required`, ba dòng còn lại `over_capacity`. Toàn bộ tài liệu chỉ có **đúng 1** lần xuất hiện chuỗi `Chưa chấp thuận`.

> Ghi chú: mọi ref `d1e…` dưới đây là ref của **một** snapshot và chỉ để dẫn chứng; check JSON đề xuất ở §8 không dùng ref a11y, chỉ dùng CSS ref và `within` role/name.

## 1. Chuỗi node bao quanh khối gate (snapshot 1440×900)

Trích nguyên văn cây a11y từ dialog xuống badge:

```text
- dialog "Cấu hình" [ref=d1e69]:
  - banner [ref=d1e70]:
    - heading "Cấu hình" [level=2] [ref=d1e71]
    - paragraph [ref=d1e72]: Thay đổi được lưu và áp dụng ngay cho phiên làm việc hiện tại.
    - button "Đóng cấu hình" [ref=d1e73] [cursor=pointer]: ×
  - generic [ref=d1e74]:
    - navigation "Mục cấu hình" [ref=d1e75]:
      ...
      - button "MCP" [active] [ref=d1e79] [cursor=pointer]
      ...
    - region "Nội dung cấu hình" [ref=d1e83]:
      - generic [ref=d1e98]:
        - generic [ref=d1e99]:
          ... heading "MCP" [level=3] ... button "Tải lại" [ref=d1e103]
        - paragraph [ref=d1e104]: Bật một kết nối là chấp thuận đúng manifest đang pin ...
        - table "Kết nối MCP" [ref=d1e105]:
          ...
        - generic [ref=d1e209]:
          - paragraph [ref=d1e210]: "Gate giữ lại 4 kết nối (chưa chạy):"
          - list [ref=d1e211]:
            - listitem [ref=d1e212]:
              - generic [ref=d1e213]: MCP-CONTEXT7
              - generic "opt_in_required" [ref=d1e214]:
                - generic [ref=d1e215]: Chưa chấp thuận
      - region "MCP" [ref=d1e228]:
        - heading "MCP" [level=3] [ref=d1e231]
        - paragraph [ref=d1e232]: Chính sách bật/tắt server MCP do store giữ.
        - generic [ref=d1e233]: ... textbox "mcp.connections" ... textbox "mcp.policy" ...
```

Bảng role / accessible name của từng node bao quanh badge:

| Node | Role (a11y) | Accessible name | Ghi chú |
|---|---|---|---|
| `dialog "Cấu hình"` | dialog | `Cấu hình` (`aria-labelledby="settings-title"`, `aria-modal="true"`) | gốc của popup |
| `banner` d1e70 | banner | — | header dialog (heading + nút đóng) |
| `generic` d1e74 | generic | — | `div.settings-dialog__body` |
| `region "Nội dung cấu hình"` d1e83 | region | `Nội dung cấu hình` | `section.settings-content aria-label` — **tổ tiên có tên gần nhất** |
| `generic` d1e98 | generic | — | `div.settings-stack` (bọc tab `tools`) |
| `generic` d1e209 | generic | — | `div.ui-stack` **= chính khối gate**, không có tên |
| `paragraph` d1e210 | paragraph | — | `p.settings-note` "Gate giữ lại 4 kết nối (chưa chạy):" |
| `list` d1e211 | list | **không có** | `ul.ui-list`, `li` con là `ui-list__item` |
| `listitem` d1e212 | listitem | không có | dòng `MCP-CONTEXT7` |
| `generic "opt_in_required"` d1e214 | generic | `opt_in_required` | `span.ui-badge` lấy tên từ `title` |
| `generic` d1e215 | generic | — | `span.ui-badge__label`, chữ hiển thị |

Chuỗi DOM thật (đo bằng `evaluate`, cùng trạng thái) — cây a11y rút gọn mất một `div` lồng:

```text
p.settings-note  (Gate giữ lại …)
  ↑ div.ui-stack
  ↑ div.settings-stack        (McpConnections root)
  ↑ div.settings-stack        (SettingsDialog.tsx:557 — bọc tab "tools")
  ↑ section.settings-content [aria-label="Nội dung cấu hình"]  (SettingsDialog.tsx:556-568; dialog ở :321-327)
  ↑ div.settings-dialog__body
  ↑ div.settings-dialog [role="dialog"]
```

**Kết luận §1:** giữa badge và dialog **không có** node nào có role + tên; node có tên duy nhất trên đường đi là `region "Nội dung cấu hình"`, và nó bọc **cả bảng** `table "Kết nối MCP"` (bảng cũng render `reasonBadge`, xem §7). `region "MCP"` (d1e228) là **anh em** của khối gate, chứa `mcp.connections` / `mcp.policy` — đúng như brief: nó **không** chứa badge.

## 2. Mọi node list / listitem / table / row / cell đang hiển thị

Đo hai nguồn độc lập — `find` trên cây a11y và `querySelectorAll` trên DOM:

- `find role=list` → **1** khớp (không truncated): `list` d1e211 = `ul.ui-list` của khối gate.
- `find role=listitem` → **5** khớp: `listitem` d1e61 (Agent Stream) + d1e212, d1e216, d1e220, d1e224 (khối gate).
- DOM: `ul,ol,[role=list]` → 2 phần tử, nhưng phần tử đầu là `ul.ui-list` của Agent Stream với **`role="log"`**, nên không phải `list`.

| Node (a11y) | Role | Accessible name | Text ngắn | Nguồn |
|---|---|---|---|---|
| `list` d1e211 | list | — | `MCP-CONTEXT7Chưa chấp thuậnMCP-LOCAL-FIXTUREĐã đủ server đang chạyMCP-MARKITDOWNĐã đủ server đang chạyMCP-PLAYWRIGHTĐã đủ server đang chạy` | gate |
| `listitem` d1e61 | listitem | — | `Chưa có hoạt động của agent trong phiên này.` (`role=status` bên trong) | Agent Stream, ngoài dialog, `log [ref=d1e60]` |
| `listitem` d1e212 | listitem | — | `MCP-CONTEXT7Chưa chấp thuận` | gate |
| `listitem` d1e216 | listitem | — | `MCP-LOCAL-FIXTUREĐã đủ server đang chạy` | gate |
| `listitem` d1e220 | listitem | — | `MCP-MARKITDOWNĐã đủ server đang chạy` | gate |
| `listitem` d1e224 | listitem | — | `MCP-PLAYWRIGHTĐã đủ server đang chạy` | gate |
| `table "Kết nối MCP"` d1e105 | table | `Kết nối MCP` | 1 `rowgroup` header + 1 `rowgroup` dữ liệu | tab MCP |
| `row` d1e107 | row | `Server Trạng thái Công cụ Chạy` | 4 `columnheader`: `Server`, `Trạng thái`, `Công cụ`, `Chạy` | header |
| `row` (MCP-BROWSER-USE) | row | `MCP-BROWSER-USE MCP-BROWSER-USE builtin` … | `Lỗi` / `Khởi động thất bại` / `FileNotFoundError` / `0` | dữ liệu |
| `row` (MCP-CONTEXT7) | row | `MCP-CONTEXT7 MCP-CONTEXT7 builtin` … | `Lỗi` / `Đạt giới hạn khởi động lại` / `0` / `2 lần khởi động lại` | dữ liệu |
| `row` (MCP-LOCAL-FIXTURE / -MARKITDOWN / -PLAYWRIGHT) | row | `<id> <id> builtin` … | `Chưa chạy` / `Chưa khởi động` / `0` | dữ liệu |

Tổng: **1 table, 6 row (1 header + 5 dữ liệu), 24 cell** (`th`/`td`, gồm 4 `columnheader`); `table` có accessible name, các `cell` lấy tên từ nội dung.

**Trả lời câu hỏi trọng tâm:** với dialog đang mở, scope chỉ có role `{"role":"list"}` là **DUY NHẤT**, không nhập nhằng — vì danh sách nền duy nhất của workbench (Agent Stream) mang `role="log"` (`AgentStreamPanel.tsx:52-55`), không phải `list`. `{"role":"listitem"}` thì **nhập nhằng** (5 khớp, gồm 1 ngoài dialog). Nếu sau này có panel khác render `role=list`, scope role-only sẽ thành nhiều khớp và kênh check trả `UNDETERMINED` — khi đó phải dùng CSS ref (§5) làm check phụ.

## 3. `within` chính xác cho check chữ `'Chưa chấp thuận'`

**Không tồn tại cặp role + name nào cô lập được khối gate.** Lý do: khối gate là `div.ui-stack` → `generic`, không có accessible name; node có tên gần nhất là `region "Nội dung cấu hình"`, nhưng nó bọc cả `table "Kết nối MCP"` — bảng dùng cùng `reasonBadge()` nên khi một dòng bảng có quyết định `opt_in_required` thì chuỗi `Chưa chấp thuận` cũng xuất hiện **trong bảng**, và check scoped region sẽ pass nhờ bảng chứ không chứng minh badge nằm trong khối gate.

Đã kiểm bằng assert thật trên app đang chạy:

| Điều kiện | Kết quả |
|---|---|
| `{"text":"Chưa chấp thuận","within":{"role":"region","name":"MCP"}}` | **FAIL** — `text "Chưa chấp thuận" is absent from the region "MCP"` |
| `{"text":"Chưa chấp thuận","within":{"role":"region","name":"Nội dung cấu hình"}}` | PASS (nhưng phạm vi quá rộng — xem trên) |
| `{"text":"Chưa chấp thuận","within":{"role":"list"}}` | **PASS** — `text "Chưa chấp thuận" is present inside the list` |

**Khuyến nghị chính:** dùng scope role-only **`{"role":"list"}`** (bỏ trống `name`; schema cho phép `name` optional). Đây là object duy nhất vừa cô lập đúng khối gate vừa không phụ thuộc thứ tự dòng. Kèm một check phụ bám badge bằng CSS ref (§5, §8) để miễn nhiễm với rủi ro "list thứ hai" ở §2.

Phương án dự phòng nếu người duyệt không nhận scope role-only: giữ `{"role":"region","name":"Nội dung cấu hình"}` **nhưng** phải đổi oracle thành một chuỗi chỉ tồn tại trong khối gate — hiện có sẵn `Gate giữ lại` (`p.settings-note`), và check badge phải chuyển sang CSS ref. Không dùng `{"role":"region","name":"MCP"}`.

## 4. `within` có nhận CSS `ref` không?

**Không.** Đã thử trực tiếp trên kênh assert của phiên này:

```text
browser.assert  {"text":"Chưa chấp thuận","within":{"ref":"ul.ui-list"}}
→ Invalid tool input: Expected no excess property at ["condition"]["within"]["ref"]
   REJECTED BEFORE EXECUTION.
```

Schema của `within` chỉ có `role` (bắt buộc, enum có `list`, `listitem`, …) và `name` (tuỳ chọn); `additionalProperties: false`. CSS `ref` là trường của check **`state`** / **`value`** (bằng chứng trong lịch sử run: `{"state":{"ref":"nav[aria-label='Điều hướng chính']","state":"visible"}}`, run `agent-1c97b52e…`). Với kênh check của campaign runner, mọi `within` trong suite/run đều chỉ có `{role, name}`; tôi không có schema runner trong repo nên mức kết luận là: **đã chứng minh cho kênh assert tương ứng, suy luận (inference) cho runner campaign** — cùng hình dạng, cùng ngữ nghĩa "một phần tử / nhiều phần tử ⇒ UNDETERMINED".

Lưu ý: ví dụ `{"ref":"ul.ui-list"}` **cũng không unique** kể cả khi dùng làm CSS ref — `ul.ui-list` khớp **2** phần tử (Agent Stream + gate). Nếu cần CSS scope cho khối gate, dùng `ul.ui-list:not([role='log'])` hoặc `section[aria-label="Nội dung cấu hình"] ul.ui-list` (mỗi cái khớp đúng 1).

## 5. CSS `ref` chính xác

Đếm bằng `querySelectorAll` ở 1440×900, dialog mở, tab MCP:

| Đích | CSS ref | Số khớp | Trạng thái đo được |
|---|---|---|---|
| switch BROWSER-USE | `button.ui-switch[aria-label='Chạy MCP-BROWSER-USE']` | 1 | visible, enabled, `aria-checked="true"` (311–343px) |
| switch CONTEXT7 | `button.ui-switch[aria-label='Chạy MCP-CONTEXT7']` | 1 | visible, enabled, `aria-checked="false"` (400–432px) |
| switch LOCAL-FIXTURE | `button.ui-switch[aria-label='Chạy MCP-LOCAL-FIXTURE']` | 1 | visible, enabled, `aria-checked="true"` (490–522px) |
| switch MARKITDOWN | `button.ui-switch[aria-label='Chạy MCP-MARKITDOWN']` | 1 | visible, enabled, `aria-checked="true"` (579–611px) |
| switch PLAYWRIGHT | `button.ui-switch[aria-label='Chạy MCP-PLAYWRIGHT']` | 1 | visible, enabled, `aria-checked="true"` (669–701px) |
| hàng gate của MCP-CONTEXT7 | `li.ui-list__item:has(span.ui-badge[title='opt_in_required'])` | 1 | visible (812–841px), chứa `MCP-CONTEXT7` + badge `Chưa chấp thuận` |
| badge trong hàng đó | `span.ui-badge[title='opt_in_required']` | 1 | visible (816–836px) |
| dialog (step 1) | `[role='dialog'][aria-modal='true'][aria-labelledby='settings-title']` | 1 | visible |

Đã chạy assert thật: `{"state":{"ref":"button.ui-switch[aria-label='Chạy MCP-BROWSER-USE']","state":"enabled"}}` → PASS; `{"state":{"ref":"li.ui-list__item:has(span.ui-badge[title='opt_in_required'])","state":"visible"}}` → PASS; `{"state":{"ref":"[role='dialog'][aria-modal='true'][aria-labelledby='settings-title']","state":"visible"}}` → PASS.

Không dùng `li.ui-list__item:first-child` (khớp 1 nhưng **phụ thuộc thứ tự** API trả về; hôm nay CONTEXT7 đứng đầu, đổi store là sai). Cũng không dùng `ul.ui-list` trần (2 khớp).

## 6. Badge có accessible name không?

`Badge` (`apps/desktop-ui/src/ui/Badge.tsx:30-35`) render `<span class="ui-badge …" title={title}>` + `<span class="ui-badge__label">{children}</span>`, **không** có `aria-label`.

- Hàng gate truyền `title={row.decision}` (`McpConnections.tsx:445`) → accessible name của badge là **`opt_in_required`** (đúng như cây a11y: `generic "opt_in_required" [ref=d1e214]`); `aria-label` = `null`.
- Chữ hiển thị (rendered text) là **`Chưa chấp thuận`** (nhãn của `REASON_BADGE.opt_in_required`, `McpConnections.tsx:113`), nằm trong `span.ui-badge__label`; `innerText` của badge = `Chưa chấp thuận`.
- Vì vậy check chữ phải nhắm **text hiển thị** (`Chưa chấp thuận`), còn nếu muốn bám node bằng ref thì dùng CSS `title='opt_in_required'` — hai giá trị này **khác nhau**, đừng lẫn.

## 7. Hệ quả cho case (designer cần sửa oracle)

1. `expected[no=3]` đang ghi `"Vùng 'MCP' hiển thị chữ 'Chưa chấp thuận'."` — **sai phạm vi**: region `MCP` là section của ConfigurationCenter (`mcp.connections` / `mcp.policy`), badge nằm ngoài nó. Câu đúng nên là "khối 'Gate giữ lại …' hiển thị badge 'Chưa chấp thuận' cạnh `MCP-CONTEXT7`".
2. Năm check `visible` (bước 2) và `enabled` (bước 3) đang là `{"state":{"state":"…"}}` **không có `ref`** → không có target; thêm ref theo §5.
3. Baseline dữ liệu: hôm nay gate giữ **4** dòng (`MCP-BROWSER-USE` đang bật), không phải 5; và bảng cũng render `reasonBadge` trong cột `Trạng thái`. Nếu store về `[]` và cả 5 dòng đều `opt_in_required`, chuỗi `Chưa chấp thuận` sẽ xuất hiện **6 lần** (5 trong bảng + 1 trong gate) → check scoped `region "Nội dung cấu hình"` sẽ pass mà không chứng minh gì; check scoped `list` vẫn đúng.
4. Nếu `heldBack` rỗng (mọi kết nối đã bật/không bị từ chối) thì khối gate không render và bước 4 fail vì lý do dữ liệu, không phải vì sản phẩm — case cần chốt precondition "store rỗng + chưa chấp thuận".

## 8. Check JSON đề xuất

Quy ước đang lưu trong case: `checkpoint_no` = số bước (1-based), `no` = chỉ số bước 0-based (bước 1 → `checkpoint_no: 1`, `no: 0`; khớp với các entry hiện có `checkpoint_no: 4 / no: 3`).

**Bước 1 — dialog mở (bổ sung expected còn thiếu; bước này hôm nay là Given, chưa có entry):**

```json
{
  "checkpoint_no": 1,
  "no": 0,
  "expected": "Popup 'Cấu hình' đang mở (modal) với heading 'Cấu hình'.",
  "checks": [
    {
      "state": {
        "ref": "[role='dialog'][aria-modal='true'][aria-labelledby='settings-title']",
        "state": "visible"
      }
    },
    {
      "text": "Cấu hình",
      "within": { "role": "dialog", "name": "Cấu hình" }
    }
  ]
}
```

**Bước 2 — năm switch hiển thị:**

```json
{
  "checkpoint_no": 2,
  "no": 1,
  "expected": "Năm switch 'Chạy MCP-BROWSER-USE', 'Chạy MCP-CONTEXT7', 'Chạy MCP-LOCAL-FIXTURE', 'Chạy MCP-MARKITDOWN', 'Chạy MCP-PLAYWRIGHT' đều hiển thị.",
  "checks": [
    { "state": { "ref": "button.ui-switch[aria-label='Chạy MCP-BROWSER-USE']", "state": "visible" } },
    { "state": { "ref": "button.ui-switch[aria-label='Chạy MCP-CONTEXT7']", "state": "visible" } },
    { "state": { "ref": "button.ui-switch[aria-label='Chạy MCP-LOCAL-FIXTURE']", "state": "visible" } },
    { "state": { "ref": "button.ui-switch[aria-label='Chạy MCP-MARKITDOWN']", "state": "visible" } },
    { "state": { "ref": "button.ui-switch[aria-label='Chạy MCP-PLAYWRIGHT']", "state": "visible" } }
  ]
}
```

**Bước 3 — năm switch enabled:**

```json
{
  "checkpoint_no": 3,
  "no": 2,
  "expected": "Năm switch 'Chạy MCP-*' đều enabled (không bị disable trong lúc chờ).",
  "checks": [
    { "state": { "ref": "button.ui-switch[aria-label='Chạy MCP-BROWSER-USE']", "state": "enabled" } },
    { "state": { "ref": "button.ui-switch[aria-label='Chạy MCP-CONTEXT7']", "state": "enabled" } },
    { "state": { "ref": "button.ui-switch[aria-label='Chạy MCP-LOCAL-FIXTURE']", "state": "enabled" } },
    { "state": { "ref": "button.ui-switch[aria-label='Chạy MCP-MARKITDOWN']", "state": "enabled" } },
    { "state": { "ref": "button.ui-switch[aria-label='Chạy MCP-PLAYWRIGHT']", "state": "enabled" } }
  ]
}
```

**Bước 4 — badge trong khối gate:**

```json
{
  "checkpoint_no": 4,
  "no": 3,
  "expected": "Khối 'Gate giữ lại …' hiển thị badge 'Chưa chấp thuận' cạnh MCP-CONTEXT7.",
  "checks": [
    {
      "text": "Chưa chấp thuận",
      "within": { "role": "list" }
    },
    {
      "state": {
        "ref": "li.ui-list__item:has(span.ui-badge[title='opt_in_required'])",
        "state": "visible"
      }
    }
  ]
}
```

Ghi chú cho người duyệt: check chữ dùng scope role-only `{"role":"list"}` (không có `name` vì `ul.ui-list` không có accessible name); check `state` thứ hai là dây neo độc lập, bám đúng mã quyết định `opt_in_required` thay vì thứ tự dòng. Nếu muốn một dây neo duy nhất, bỏ check chữ và giữ check `state` — nhưng khi đó oracle phải nói rõ "badge có `title='opt_in_required'`" thay vì "chữ 'Chưa chấp thuận'".
