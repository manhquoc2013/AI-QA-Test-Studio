# M-020 black-box UAT — chẩn đoán run `agent-105d4b73-0135-41a3-a6de-7dae61b135c9`

Campaign "M-020 black-box UAT — five journeys". Suite `docs/intel/_tests/suite.json` revision 10.
Cases: M020-BB-J1..J5 (coverage F-072.journey.2 / F-072.rule.1 / F-057.journey.1 / F-072.permission.1 / F-071.gui.1).
Bằng chứng gốc đã đọc: `docs/intel/_tests/_results/suite.json` (5 stamp), `docs/intel/_tests/_runs/agent-105d4b73-0135-41a3-a6de-7dae61b135c9.json`,
`docs/intel/_tests/_evidence/M020-BB-J1/2026-12-12T06-57-01-017Z-agent-105d4b73-0135-41a3-a6de-7dae61b135c9.json`,
`docs/intel/_tests/_evidence-receipts/suite/agent-105d4b73-0135-41a3-a6de-7dae61b135c9/ZTIxNTUxNWEtZjU2Ny00MGI1LTg2ZDctMDUxOTFjZjM0MjUx/M020-BB-J1.json`,
`docs/intel/_work/test-manager/m020-uat.md` §1.

Báo cáo này **không** sửa suite, không ghi stamp, không ghi `test` op:"diagnosis" (theo yêu cầu của phiếu).

## 0. Kết luận ngắn

| tc_id | Stamp | Nhánh | Nhãn | Vì sao |
|---|---|---|---|---|
| M020-BB-J1 | `error` | **test-defect** | không phải lỗi sản phẩm | Tiêu chí bước 3 là một câu gộp 4 sự kiện, trong đó chỉ 1 sự kiện có kênh kiểm tra; 2 sự kiện ARIA không có check kind nào → cổng bước không bao giờ đóng được. Cộng thêm bước 12 (`state:hidden` trên node đã bị gỡ = FAIL tuyệt đối) và bước 13 (`document.activeElement`) không có kênh đo. |
| M020-BB-J2/J3/J4/J5 | `skip` | *(chưa chạy — không có stamp để phân loại)* | — | Phiên cạn thời gian sau J1; đây là **hệ quả của J1**, không phải hành vi sản phẩm. |

Không có `product-defect` nào chứng minh được từ một bước đã chạy (mục 4).

## 1. M020-BB-J1 — vì sao cổng chặn ở bước 3, và harness có bao giờ thoả được không

### 1.1 Bằng chứng cổng chặn
Receipt của chính run ghi lại đúng tình trạng runner mô tả:
`oracle_checks` có **một** mục — `no: 1`, `expected: "Hộp thoại là modal: [role='dialog'][aria-modal='true'] có aria-labelledby='settings-title' và chứa h2#settings-title với chữ 'Cấu hình'."`,
`method: "browser.assert.checks"`, `step_call_id: chatcmpl-tool-9cde3a0167a135af` (dòng 13–21 của receipt).
`summary: {passed: 4, failed: 8, skipped: 5, total: 17}` (cùng receipt) → 17 tiêu chí máy, **5 bị skip** vì không có kênh.
`oracle_failures[0]`: `no: 3`, `expected: "{\"ref\":\"[role='dialog'][aria-modal='true'][aria-labelledby='settings-title']\",\"state\":\"hidden\"}"` → runner buộc phải diễn đạt “dialog đã biến mất” bằng `state: hidden`, và engine ghi nó là FAIL tuyệt đối khi node bị gỡ khỏi DOM.

Nghĩa là: assert văn bản đã PASS và có bind vào `step_call_id` của bước 3, nhưng **bản thân tiêu chí bước 3 còn 2 sự kiện không có check nào** → engine vẫn trả "tiêu chí của bước 3 'chưa có kiểm tra nào được ghi nhận là đạt'". Đây chính là "PASS nhưng không được ghi nhận" mà runner báo.

### 1.2 Đúng field nào gây ra
1. `steps[2].expected` **và** `expected[no=1].expected` (cùng `checkpoint_no: 3`) — câu gộp: `role='dialog'` ∧ `aria-modal='true'` ∧ `aria-labelledby='settings-title'` ∧ `h2#settings-title` chứa "Cấu hình". Chỉ có `expected[no=1].checks[0] = {text:"Cấu hình", within:{role:"dialog", name:"Cấu hình"}}` → phủ 1/4 sự kiện. Hai sự kiện ARIA (`aria-modal`, `aria-labelledby`) **không có check kind** trong bộ kênh của runner (text, value, visible, enabled, request, cây a11y).
2. `expected[no=1].checks[0].within.name = "Cấu hình"` — scope theo accessible name; nếu tên dialog resolve khác "Cấu hình" thì scope trả 0 phần tử → UNDETERMINED. Kiểm nguồn: `apps/desktop-ui/src/components/settings/SettingsDialog.tsx:322-324` khai `role="dialog" aria-modal="true" aria-labelledby="settings-title"` — **hành vi đúng**, chỉ là kênh đo thiếu (xem 1.3).
3. `steps[3].expected` (`checkpoint_no: 4`) — "có đúng **BẢY** nút, **theo thứ tự**". Không có check kind cho số lượng/thứ tự; cây a11y lại bị giới hạn theo khung nhìn: đo tại 390×760 chỉ thấy 5 nút nav trong khung (`Giao diện, Nhà cung cấp model, Suy luận, MCP [active], Kỹ năng`) + "5 interactive node(s) outside the viewport are not shown". Ở 1440×900 có thể đủ 7, nhưng bước "đọc đúng bảy nhãn" phải scroll/locator từng nút, không đọc được bằng một snapshot.
4. `steps[11].expected` (`checkpoint_no: 12`) — "`[role='dialog']` **không còn** trong cây trang". Runner chỉ diễn đạt được bằng `state:"hidden"`, engine chấm FAIL tuyệt đối khi node bị gỡ (receipt `oracle_failures[0]`) → một bước *đúng hành vi* vẫn làm case đỏ vĩnh viễn.
5. `steps[12].expected` (`checkpoint_no: 13`) — `document.activeElement`. Page script bị từ chối; cây a11y có đánh dấu `[active]` (đúng như runner thấy nút rail `Cấu hình` được mark active) nhưng **không check kind nào bind được trạng thái đó** → về mặt máy là không đo được.
6. Precondition lệch: case ghi `1440×900` + "theme khởi đầu Sáng (`<html data-theme='light'>`)"; run thật khởi động **dark** và `<html>` không có `data-theme`. Đây là **environment/precondition**, không phải nguyên nhân cổng chặn, nhưng phải sửa trước khi chạy lại (mục 5).

### 1.3 Trả lời trực tiếp: harness có bao giờ thoả được không
| Sự kiện case đòi | Kênh có sẵn? | Kết luận |
|---|---|---|
| chữ "Cấu hình" trong dialog | `text` + `within{role,name}` | ✅ thoả được |
| `aria-modal`, `aria-labelledby`, `data-theme`, `aria-current` | không có check kind cho attribute | ❌ **không bao giờ**, phải hạ xuống ghi chú/evidence |
| "đúng 7 nút, theo thứ tự" | không có `count`/order check | ❌ phải đổi thành 7 check hiện diện |
| "dialog không còn" | chỉ `visible/hidden` → hidden trên node đã gỡ = FAIL | ❌ diễn đạt lại thành check khẳng định |
| `document.activeElement` | page script bị từ chối; a11y chỉ đọc, không bind | ❌ chuyển sang case người duyệt |
| PUT/GET store | `request` | ✅ thoả được |
| value của `select#settings-theme` | `value` (host only) | ✅ thoả được |
| hình học/hộp (J5) | không có kênh box/overflow | ❌ (xem mục 3, J5) |

**Nhãn: `test-defect`** — lỗi nằm ở cách phát biểu case (tiêu chí gộp + kênh không tồn tại) và ở thủ tục cổng bước, không ở ứng dụng. Mức độ: *Major* (chặn 5/5 hành trình UAT, không có stamp cho F-072.journey.2). Ưu tiên: *P0* (mọi lần chạy lại đều đỏ ở đúng bước 3).

Độ mạnh bằng chứng: **medium-cao** — hai nguồn độc lập (receipt engine + source `SettingsDialog.tsx:322-324`) và một phép thử đã chạy (replay dialog ở mục 2). Giả thuyết cạnh tranh còn lại: runner không khai `checkpoint` inline trên chính call `assert` nên check không bind. Phép thử phân biệt: một lần chạy lại với tiêu chí bước 3 chỉ còn **một** check text và call `assert` mang `checkpoint` inline — nếu vẫn bị chặn thì nguyên nhân là thủ tục cổng, không phải nội dung case.

## 2. Đo J2–J5 (không stamp — quan sát, không phải verdict)

Môi trường lúc đo: app `http://localhost:1420` (Vite dev), API `http://127.0.0.1:8791` bearer `dev-local-token`, Chromium host, emulate **390×760** (phiên này **không** dựng lại 1440×900 vì J1 đã có stamp; ghi rõ để người sửa case biết độ phân giải).

| tc_id | Đường đi | Đọc được | Giá trị đo |
|---|---|---|---|
| **J2** | `GET /settings` | 200 | `ui.theme = "dark"`, `revision 27`, `source {scope:"global"}`; `models.providers = [{id:"p-live", name:"Live", kind:"openai", model:"gpt-4o-mini", secret_ref:"env://QA_LIVE_KEY", revision:2}]`; `mcp.connections = []` (revision 0, default) |
| **J2** | paint runtime (inspect `nav[aria-label='Điều hướng chính']`) | — | chữ `rgb(232,236,241)` trên nền `rgb(20,24,29)`, contrast 15.02:1 → theme tối **đang được áp dụng thật** ở tầng vẽ; attribute `data-theme` không đọc được (page script bị từ chối) |
| **J3** | `GET /settings` | 200 | danh sách nhà cung cấp **đã có 1 bản ghi "Live"** (`p-live`) ⇒ nhánh `StateView 'Chưa có nhà cung cấp nào được lưu'` của case không phải nhánh sống; bước lưu/gỡ **chưa chạy** (sẽ ghi store — xem mục 5) |
| **J4** | Cấu hình → nav `MCP` (click thật, selector `nav[aria-label='Mục cấu hình'] button:has-text('MCP')`) | bảng render | **đúng 5 dòng**: `MCP-BROWSER-USE`, `MCP-CONTEXT7`, `MCP-LOCAL-FIXTURE`, `MCP-MARKITDOWN`, `MCP-PLAYWRIGHT`; mỗi dòng `builtin`, `Chưa chạy`, `Chưa chấp thuận`, đếm `0`; 5 switch tên `Chạy MCP-<id>` đều tắt; `find "Chưa chấp thuận"` trả **26** node (row + cell + generic + list + listitem) |
| **J5** | 390×760, `inspect nav[aria-label='Điều hướng chính']` | hộp | **x 0, y 48, 390×44 CSS px**, `display:flex`, `gap 8px`, `overflow: auto hidden`, visible, in-viewport → rail là **thanh icon ngang** phủ hết bề ngang, mép trên nằm dưới topbar (48px), không tràn ngang. Bị che ở tâm bởi `header.settings-dialog__head` **chỉ vì** dialog đang mở (đúng kỳ vọng) |
| **J1 (replay)** | click thật `button.app-rail__btn[aria-label='Cấu hình']` tại 390×760 | dialog | heading `Cấu hình`, `navigation "Mục cấu hình"` hiện; 5 nút nav trong khung, `MCP [active]`; các node còn lại "outside the viewport" |
| **J1 (replay, Esc)** | 1 lần `press Escape` | cây trang sau Esc | dialog đã đóng: `h2#settings-title` và `nav[aria-label='Mục cấu hình']` **không còn** trong cây; `main` + 3 tab còn; nút rail `Cấu hình` mang trạng thái **`[active]`** |

Chưa đo được (deferred, có công thức chạy lại):
- J5: hộp **từng** nút rail (cần `inspect` cho mỗi `button.app-rail__btn` — phiên này chỉ kịp một lệnh `inspect`).
- J2: vòng PUT light → GET light → PUT dark (sẽ đổi store; xem mục 5 — cố ý không chạy để không để lại theme sáng).
- J3: lưu/liệt kê/reload/gỡ một provider (sẽ ghi store).

## 3. Sửa field-level để mỗi hành trình stamp được trong một phiên ngắn

Nguyên tắc: mỗi bước **một** click-và-đọc; mỗi tiêu chí **một** check thuộc {text, value, visible, enabled, request}; mọi sự kiện ARIA/hình học/script hạ xuống `note`/evidence (không chặn cổng).

### M020-BB-J1 (giữ 5 bước, tách phần còn lại)
- `expected[no=1].checks`: giữ `{text:"Cấu hình", within:{role:"dialog", name:"Cấu hình"}}`, thêm `{text:"Giao diện", within:{role:"navigation", name:"Mục cấu hình"}}`. **Xoá** khỏi `expected` các mệnh đề `aria-modal`, `aria-labelledby`, `h2#settings-title` → chuyển nguyên văn vào `note` (ghi chú có ảnh).
- `steps[2].expected`: đặt **cùng một câu** với tiêu chí máy ở trên (một câu = một check), để cổng chỉ có một tiêu chí.
- `steps[3].expected` (`checkpoint_no: 4`): bỏ "đúng BẢY … theo thứ tự"; đổi thành 7 check `text` với `within {role:"navigation", name:"Mục cấu hình"}` (Giao diện / Nhà cung cấp model / Suy luận / MCP / Kỹ năng / Nâng cao / Nhật ký), mỗi check kèm scroll nếu nhãn ngoài khung; "đúng thứ tự" → ghi chú.
- `steps[11].expected` (`checkpoint_no: 12`): bỏ dạng "`[role='dialog']` không còn" và mọi `state:hidden` trên ref dialog. Thay bằng check khẳng định: `visible` trên `main` và `text` "Test Case (ISO 29119)" còn hiện; việc dialog đã đóng ghi bằng ảnh + note.
- `steps[12].expected` (`checkpoint_no: 13`): **xoá** `document.activeElement`. Kênh thiếu: *focus/active element*. Nếu vẫn muốn giữ AC-10, tách thành một case riêng `oracle_confidence: "observed"` cho người duyệt ký, đừng để nó nằm trong case máy.
- Tách 7 mục nội dung (bước 5–11 hiện tại) thành các case nhỏ ≤4 bước, mỗi case: mở Cấu hình → click một mục → 2–3 check text. Như vậy J1 = 5 bước (mở, modal, 7 nhãn, Esc, biên bản).

### M020-BB-J2
- Mọi tiêu chí dạng "`<html data-theme=…` theo store" → **thay** bằng hai kênh có thật: (a) `request` GET `http://127.0.0.1:8791/settings` → `ui.theme` = `"light"` (và `"dark"` ở lượt sau); (b) `value` trên `select#settings-theme` = `light` (host-only, đo trong dialog).
- Thêm check `request` cho `PUT /settings/ui.theme` → trạng thái 200.
- Precondition: theme phải ở **Sáng** trước bước 1 (hiện store là `dark`, revision 27). Nếu không muốn phụ thuộc, chạy vòng **light → dark → light** và kết thúc ở đúng giá trị đầu (5 bước: GET baseline, mở dialog+Giao diện, chọn Sáng, check PUT/GET, chọn Tối + GET lại).
- **Câu hỏi cho chủ feature (unresolved, không phải defect):** `apps/desktop-ui/src/shell/theme.ts:4-9` ghi "The preference lives in the browser's local store on purpose" và `theme.ts:63` chỉ set `root.dataset.theme` từ lựa chọn cục bộ. Case J2 lại kỳ vọng `data-theme` **theo settings store** (`ui.theme`). Hai nguồn này chỉ khớp nếu có cầu nối `ui.theme` → `data-theme`; cần chủ F-072 xác nhận trước khi sửa oracle, nếu không case sẽ đỏ dù app đúng.

### M020-BB-J3
- Precondition **bắt buộc**: `models.providers` hiện có 1 bản ghi `Live` (`p-live`, revision 2). Case phải ghi rõ "danh sách có thể đã có bản ghi — ghi lại baseline" và bước 1 là `request` GET đếm baseline, hoặc phải reset store trước run và khôi phục sau.
- Tách đôi: **J3a lưu + liệt kê** (fill 5 trường → click `Thêm nhà cung cấp` → `text` tên trong `ul[aria-label='Đã thêm']` → `request` GET thấy bản ghi) và **J3b reload + gỡ** (reload → click `Xoá` → `request` GET không còn). Mỗi case ≤5 bước.
- `env://QA_UAT_KEY` giữ ở dạng tham chiếu trong bước, **không** inline giá trị; thêm vào `variables` (không secret).
- Bỏ mọi tiêu chí "Badge `{n} đã thêm` đúng bằng n" (không có count channel) → check text của chính badge sau khi biết baseline.

### M020-BB-J4
- Bỏ "bảng **đúng 5 dòng**" (không có count channel). Thay: 5 check `visible` trên switch `Chạy MCP-BROWSER-USE / -CONTEXT7 / -LOCAL-FIXTURE / -MARKITDOWN / -PLAYWRIGHT`, mỗi check `enabled` (đo được `enabled`), cộng **một** `text` `Chưa chấp thuận` với `within {role:"region", name:"MCP"}` (vì `find` trả 26 node trùng chuỗi — phải scope, nếu không sẽ mơ hồ).
- Bước: mở Cấu hình → click `MCP` → ảnh → checks (3 bước).
- Precondition đo được: 5 dòng builtin, `mcp.connections = []`, tất cả `Chưa chạy` / `Chưa chấp thuận`.

### M020-BB-J5
- Revision 10 đã chuyển sang bounding box + a11y; nhưng **kênh hộp/hình học không tồn tại** trong bộ check của runner (page script và computed style bị từ chối). Vì vậy J5 chỉ stamp được phần đo bằng kênh có thật: `visible` trên `nav[aria-label='Điều hướng chính']`, `visible` trên 5 `button.app-rail__btn`, và mở/đóng Cấu hình (`text` heading `Cấu hình` → sau Esc `visible` trên `main`).
- Ba mệnh đề "rộng 390 / không tràn ngang / các icon cùng y-centre" → giữ ở `note` + ảnh (đo được bằng `inspect`: x 0, y 48, 390×44 — như trên), **không** đặt làm tiêu chí máy. Kênh thiếu: *geometry/overflow (scrollWidth)*.

## 4. Product defect quan sát được

**Không có.** Không mệnh đề nào dưới đây được báo là defect:
- `role="dialog"/aria-modal/aria-labelledby` có trong nguồn (`SettingsDialog.tsx:322-324`) nhưng cây a11y tại 390×760 không hiện node `dialog` → đây là giới hạn kênh đọc, không phải hành vi sai.
- Theme khởi động **dark** trong khi precondition ghi **Sáng**, `<html>` không có `data-theme` → **precondition/environment** (mục 5), chưa phải defect vì case chưa chạy tới bước kiểm theme (J2 never executed).
- Rail tại 390×760 rộng đúng 390 và nằm ngang → **khớp** kỳ vọng J5, không có lỗi.

## 5. Precondition cho lần chạy lại, và trạng thái store sau khi đo

Phải sửa trước khi chạy lại (đo lúc chẩn đoán):
1. **Theme khởi đầu**: `ui.theme = "dark"`, revision **27**, scope global. J1 ghi precondition "Sáng"; J2 cần biết giá trị đầu. Phải đặt về `light` (hoặc sửa precondition thành "ghi lại giá trị đầu và kết thúc đúng giá trị đó").
2. **Provider tồn tại**: `models.providers` chứa `p-live` ("Live", `gpt-4o-mini`, `env://QA_LIVE_KEY`, revision 2). J3 phải baseline/khôi phục hoặc reset.
3. **MCP**: `mcp.connections = []` (default, revision 0) nhưng loader built-in render **5 dòng** (BROWSER-USE, CONTEXT7, LOCAL-FIXTURE, MARKITDOWN, PLAYWRIGHT) — con số 5 là pre-observation đúng, J4 nên ghi thành precondition.
4. **Khung nhìn**: J1 cần 1440×900; các case J2–J5 nên khai rõ 1440×900 (J5 là 390×760).

Trạng thái store sau khi đo: **sạch**. Phiên này chỉ đọc: 1 `GET /settings`, các lệnh `browser` open/emulate/reload/click/inspect/find/press Escape. Không PUT/POST/DELETE, không tạo provider, không đổi theme (vẫn `dark`, revision 27), dialog đã đóng lại bằng Escape. Không ghi stamp, không ghi diagnosis note.

## 6. Việc nên làm tiếp (thứ tự)
1. Sửa J1 theo mục 3 (chặn toàn bộ campaign) — ưu tiên P0.
2. Sửa J2 (kênh `data-theme` → `request` + `value`) và xin chủ F-072 xác nhận cầu nối `ui.theme` → `data-theme`.
3. Sửa J3 precondition + tách J3a/J3b; J4 thay "đúng 5 dòng" bằng 5 check `visible` + 1 text có scope.
4. J5: chấp nhận stamp phần đo được, phần hình học ghi bằng ảnh.
5. Chạy lại từng case một phiên ngắn (≤5 bước/case) thay vì một phiên 5 hành trình.
