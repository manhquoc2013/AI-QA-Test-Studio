# Báo cáo chiến dịch UAT P9 — 6 mục tiêu tối ưu (18 lane đã release)

Ngày: 2026-12-24 · Campaign key: `p9-uat` · Routing record: `docs/intel/_intake/LANE-1798074205622-7703.json`
Suite: `docs/intel/_tests/suite.json` (revision 58, 127 case — 102 case UAT P9) · Kết quả: `docs/intel/_tests/_results/suite.json`
và lịch sử `docs/intel/_tests/_results/suite/` · Diagnosis: `docs/intel/_tests/_diagnoses/agent-5957ac3e-5815-4f00-982c-0980cbd143aa/`
· Snapshot: `docs/intel/_work/test-manager/p9-uat.md`.

## 1. Kết luận release-readiness: **KHÔNG ĐỦ ĐIỀU KIỆN RELEASE**

- Bộ case UAT P9 đã được thiết kế đầy đủ (102 case / 23 feature / 117 coverage item, 0 item mở) nhưng **chưa có
  case nào PASS**: 21 case Critical chọn cho Đợt 1 (P9 có 22 Critical) đều **BLOCKED do môi trường runner** (0 pass, 16 error, 5 skip);
  81 case còn lại (73 Major, 8 Normal/Minor) chưa chạy vì cùng nguyên nhân.
- **Không phát hiện product-defect** trong các quan sát thu được (healthz 200, token gate 401 đúng,
  UI hiển thị empty-state đúng). Các lỗi chặn release lần này là **năng lực môi trường UAT**, không phải lỗi sản phẩm.
- Điều kiện để chuyển sang CÓ đủ điều kiện: cấp token loopback cho runner, cho phép runner POST/PUT/PATCH/DELETE
  tới orchestrator, cấp quyền chạy Python/pytest (cho các case seam) và seed fixture (hoặc khai báo managed
  environment trong `docs/intel/_tests/environments.json`), rồi chạy lại Đợt 1 và chạy tiếp 81 case còn lại.

## 2. Phạm vi UAT — 6 luồng chính / 18 lane / 23 feature

| Luồng | Lane (module/feature) | Feature + tiêu chí chấp nhận (nguồn: feature-brief AC + `qa/acceptance-map.json`) | Tier |
|---|---|---|---|
| 1. TestSuite + assertion | M-032; M-002/F-106; M-020/F-121 | F-108 TestSuite entity & suite runs (AC-1..AC-6); F-109 Assertion library 11 kind (AC-7..AC-12); F-106 Suite storage v9→v10 (AC-20..AC-26); F-121 Suite & Assertion UI (AC-26..AC-32, gồm proof DOM/visual còn nợ: layout, focus traversal, drag-and-drop, contrast, ARIA, persistence sau refetch) | High ×4 |
| 2. Quét Web/App/Mobile | M-010/F-105; M-021/F-122; M-022/F-123; M-025/F-124 | F-105 Context-aware crawler (AC-6..AC-13); F-122 Mobile E2E scan & suite (AC-25..AC-31, gồm 16 KiB cap, opt-in 403, iOS 501); F-123 Desktop E2E scan (AC-13..AC-19); F-124 Vision-assisted scan (AC-22..AC-27) | High ×3, Medium ×1 |
| 3. Điều phối Agent + sinh test | M-011/F-107; M-004/F-117 | F-107 Coverage oracle generation (AC-31..AC-37); F-117 Dynamic agent planning + resume (AC-25..AC-31) | High ×2 |
| 4. Báo cáo + evidence + xuất tài liệu | M-033 (F-110, F-111); M-013/F-118; M-013/F-119 | F-110 Test document export 4 format ISO 29119 (AC-1..AC-6); F-111 Video report embedding + CSP (AC-7..AC-11); F-118 Video evidence capture (AC-55..AC-60); F-119 Recurrent failure healing (AC-61..AC-67) | High ×3, Medium ×1 |
| 5. Provider/model | M-034 (F-112, F-113); M-016/F-120; M-028/F-125; M-029/F-126 | F-112 Role-tier model router; F-113 Model recommendation & cost scoring; F-120 Tier routing factory (AC-1..AC-7); F-125 Role catalog tier inputs (AC-19..AC-20); F-126 Usage tier cost ledger (AC-19..AC-23) | High ×3, Medium ×2 |
| 6. Tự học/tự tối ưu | M-035 (F-114, F-115, F-116); M-030/F-127 | F-114 Coverage-gap case synthesis; F-115 Misunderstanding detector (AC-8, AC-10, AC-11); F-116 Recurrent failure optimizer; F-127 Cross-model evaluator (judge ≠ generator, review_flag, mask secret, không lưu text) | High ×3, Medium ×1 |

Ngoài phạm vi: regression các module trước P9; các AC kỹ thuật đã được oracle pytest/node của từng lane chứng minh
(đó là nguồn, không phải bước UAT); thay đổi mã nguồn.

## 3. Bộ case UAT đã tạo (authoring)

- **102 case UAT P9** trong `docs/intel/_tests/suite.json` (revision 58; tổng 127 case, giữ nguyên 25 case M-002/M-020),
  **117 coverage item** — 117/117 được case nhận (open 0; Critical/Major open 0; 8 nhãn `ci:` mồ côi có sẵn từ M-002,
  ngoài phạm vi P9).
- Phân bổ: 22 Critical, 73 Major, 7 Normal/Minor. Mỗi case có: `test_type: uat`, `oracle_confidence: spec`,
  `source` kiểu `document` trỏ feature-brief AC + `qa/acceptance-map.json` + QA report, văn xuôi tiếng Việt có dấu,
  expected trích nguyên văn AC Then + "Machine check", nhãn `ci:<item_id>`, `p9`, `uat`.
- Mọi feature High đều có: case e2e journey + case unhappy rẽ nhánh giữa luồng (kỳ vọng trạng thái SAU hành động) +
  case boundary/negative + permission/integration khi domain cần. Feature Medium có happy + invalid + boundary.
- Chi tiết thiết kế: `docs/intel/_work/test-author/p9-uat-partition-{a,b,c,d}.md` (+ `p9-uat-partition-a-landed.md`).
- **uat-seed**: đã gọi `ai-kit-uat-seed` cho cả 17 module: 16 module trả `MCP_E_NOT_FOUND` (acceptance-map chỉ gắn AC↔test
  kỹ thuật, không có Given/When/Then, không có collection map); M-002 trả `ok` nhưng seed 0 case (toàn bộ AC direct-unit,
  chỉ phủ F-005..F-007). Theo fix_hint của tool, designer (`test-author`) đã tự viết case từ acceptance criteria đóng băng
  trong feature-brief và giữ AC id từ acceptance-map làm provenance — không viết lại từ trí nhớ.

## 4. Môi trường & chiến dịch đã chạy

- Target dựng mới (scratch, không sửa mã nguồn tracked):
  - Orchestrator `http://127.0.0.1:8791` — PID 19976, `QA_ORCH_TOKEN=dev-local-token`, `QA_ORCH_ORIGINS=http://localhost:1420`,
    `QA_DB_PATH=C:\Users\quoctm\AppData\Local\Temp\ai-studio\p9-uat-studio.sqlite` (schema v10, DB trống, models unconfigured, 0 provider).
    `GET /healthz` → 200; `GET /projects` có token → 200, không token → 401.
  - UI Vite `http://localhost:1420` — PID 13120 (`.env.local` với `VITE_QA_ORCH_PORT=8791`, `VITE_QA_ORCH_TOKEN=dev-local-token`);
    `npm ci` ok; `npm run typecheck` exit 0.
- `test-environment list`: không có managed environment nào / không có `environments.json`.
- **Đợt 1 (Critical-first)**: campaign `agent-5957ac3e-5815-4f00-982c-0980cbd143aa` — "P9 UAT wave 1 — Critical cases (21)",
  target `web` base_url `http://localhost:1420`, 21 adaptive-agent case. Kết quả niêm phong: **0 pass, 16 error, 5 skip**.
  Đã dừng run sau khi đủ 21/21 bản ghi (một claim kẹt của P9-F123-UAT-R1 khiến run treo ở trạng thái running dù đủ 21/21).

## 5. Kết quả từng case Đợt 1 + evidence

Evidence chung: bản ghi từng case trong `docs/intel/_tests/_results/suite.json` (status mới nhất) và lịch sử
`docs/intel/_tests/_results/suite/` (file timestamp `2026-12-24T01:26..02:11Z`, `run_id=agent-5957ac3e-5815-4f00-982c-0980cbd143aa`);
nhận xét phân loại trong `docs/intel/_tests/_diagnoses/agent-5957ac3e-5815-4f00-982c-0980cbd143aa/<tc_id>.json`
(16 case error, branch `environment`); ảnh chụp trạng thái trong `docs/intel/_tests/_evidence/_frames/`
(vd. `cf1fba35…jpg` cho F108/F123-P1, `fa4d4f41…jpg` cho F122-G1). Không có trường hợp nào pass/fail sản phẩm.

| # | tc_id | Feature | Ưu tiên | Stamped | Phân loại | Lý do BLOCKED (tóm tắt) |
|---|---|---|---|---|---|---|
| 1 | P9-F105-UAT-P1 | F-105 | Critical | error | environment | Thiếu token + không gửi được POST/PUT; reviewer chọn không đủ điều kiện chạy |
| 2 | P9-F107-UAT-J1 | F-107 | Critical | error | environment | Case tầng Python (generate_constrained/evaluate_quota); runner không chạy Python, không có route HTTP |
| 3 | P9-F108-UAT-J1 | F-108 | Critical | error | environment | API /suites* trả 401 vì runner không có token; không thể đọc/tạo fixture proj-p9-a |
| 4 | P9-F109-UAT-J1 | F-109 | Critical | error | environment | Cần seam Python + DB fixture; runner không có token/Python |
| 5 | P9-F110-UAT-J1 | F-110 | Critical | skip | environment | Thiếu token (chỉ baseUrl) + DB trống, không có P1/ST-01/CASE-01; GET export không token trả 401 |
| 6 | P9-F111-UAT-J1 | F-111 | Critical | error | environment | Bundle video/route export không dựng được (thiếu token, fixture, Python) |
| 7 | P9-F113-UAT-J1 | F-113 | Critical | error | environment | /models/recommendations cần token + binding fixture; runner không có token/POST-PUT |
| 8 | P9-F114-UAT-J1 | F-114 | Critical | error | environment | POST /learning/coverage-gap cần token + cờ + project/fixture; runner không gửi được POST |
| 9 | P9-F115-UAT-J1 | F-115 | Critical | error | environment | Harness Python test_f115…; runner không chạy Python, không token, không fixture |
| 10 | P9-F117-UAT-J1 | F-117 | Critical | skip | environment | Case seam Python (planner/run); runner không chạy Python |
| 11 | P9-F117-UAT-B1 | F-117 | Critical | error | environment | Resume từ memory cần Python/fixture; không chạy được |
| 12 | P9-F119-UAT-J1 | F-119 | Critical | error | environment | Healing patch cần Python seam/fixture; runner không có Python/token |
| 13 | P9-F120-UAT-J1 | F-120 | Critical | error | environment | Factory route cần Python seam + llm_usage fixture; không chạy được |
| 14 | P9-F121-UAT-J1 | F-121 | Critical | skip | environment | UI 1420 trống (không có proj-p9-ui/S1/S2/TC-UI-*); không tạo được fixture (thiếu token, không POST/PUT) |
| 15 | P9-F122-UAT-G1 | F-122 | Critical | error | environment | Không gửi được HTTP tới 8791 (chỉ GET qua browser, không token, không POST/PUT) |
| 16 | P9-F122-UAT-P1 | F-122 | Critical | error | environment | Token gate 401 quan sát được qua GET nhưng không tạo được project/profile bằng POST |
| 17 | P9-F123-UAT-P1 | F-123 | Critical | skip | environment | Không gửi được POST/PUT (profiles/snapshot/settings); không có token; state không kiểm được |
| 18 | P9-F123-UAT-R1 | F-123 | Critical | error | environment | Không gửi được HTTP/POST-PUT tới orchestrator; không token |
| 19 | P9-F126-UAT-J1 | F-126 | Critical | error | environment | LedgeredClient/role_model_stats cần Python seam + fixture; không chạy được |
| 20 | P9-F127-UAT-J1 | F-127 | Critical | error | environment | POST /eval/cross-model cần token + 2 model binding scripted; runner không có token/POST |
| 21 | P9-F106-UAT-J1 | F-106 | Critical | skip | environment | Nâng cấp DB v9→v10 cần Python/DB fixture (file v9 thật, khởi động lại); runner không chạy Python, DB trống |

> Đếm: 21 case gồm **16 error** (P9-F105-P1, F107-J1, F108-J1, F109-J1, F111-J1, F113-J1, F114-J1, F115-J1,
> F117-B1, F119-J1, F120-J1, F122-G1, F122-P1, F123-R1, F126-J1, F127-J1) và **5 skip** (P9-F106-J1, F110-J1,
> F117-J1, F121-J1, F123-P1). Tổng kết campaign lúc dừng hiển thị 17 failed/4 skipped do case P9-F123-UAT-P1 có
> 2 lần thử (error 01:58Z rồi skip 02:10Z, bản ghi mới nhất = skip).

### 81 case chưa chạy (BLOCKED cùng điều kiện)

- Partition A: F-108 (4: U1,B1,P1,I1), F-109 (2: U1,B1), F-106 (3: U1,B1,I1), F-121 (6: J2,J3,U1,U2,B1,A1).
- Partition B: F-105 (3: J1,S1,B1), F-122 (4: J1,U1,B1,I1), F-123 (4: J1,N1,F1,P1), F-124 (3: R1,J1,B1).
- Partition C: F-107 (3: N1,B1,I1), F-117 (3: U1,M1,I1), F-110 (3: R1,N1,S1), F-111 (3: U1,S1,C1), F-118 (3: J1,N1,B1), F-119 (5: D1,U1,L1,S1,P1).
- Partition D: F-112 (6: J1,B1,U1,U2,U3,B2), F-113 (3: U1,B1,U2), F-120 (4: U1,U2,B1,U3), F-125 (4: J1,U1,B1,B2),
  F-126 (4: U1,B1,B2,U2), F-114 (3: U1,U2,U3), F-115 (3: U1,B1,U2), F-116 (3: J1,U1,B1), F-127 (3: U1,B1,U2).

## 6. Phân loại nguyên nhân & defect

| Branch (failure analyst) | Số case | Ghi chú |
|---|---|---|
| environment | 21/21 (16 error có diagnosis + 5 skip) | Thiếu 4 năng lực runner (dưới) |
| product-defect | 0 | Không có 500/payload sai/nhãn a11y thiếu; 401/200/405/empty-state đúng hợp đồng |
| test-defect | 0 (đã ghi nhận nợ thiết kế) | F-121 dùng route mock + ID fixture cứng; case Python-harness vượt năng lực web-runner; fixture không có đường seed |
| flaky-suspected / unresolved | 0 | — |

**Blocker môi trường (chặn release, chủ sở hữu: workspace owner / Test Studio harness owner — `qa-engineer` theo routing):**
1. Runner không được cấp `QA_ORCH_TOKEN` (chỉ có `baseUrl`) → mọi API call 401.
2. Runner không gửi được POST/PUT/PATCH/DELETE tới orchestrator (chỉ GET qua browser).
3. Runner không có quyền chạy Python/pytest → không chạy được các case seam Python (F-106, F-107, F-111, F-114, F-115, F-117, F-119, F-120, F-126, F-127).
4. DB scratch trống, không có fixture/cơ chế seed (proj-p9-a, proj-p9-ui, P1, model bindings, flags learning/evaluation).

## 7. Issue/backflow về SDLC

- **Chưa backflow được**: `ai-kit sdlc uat-reconcile` bị từ chối với seat này (`ai-kit-uat-reconcile` không được cấp
  quyền). Cần dispatcher route sang seat giữ quyền đó (software-project-manager / orchestrator) sau khi có kết quả UAT thật.
- **Sai lệch nguồn cần owner xác nhận** (designer ghi trong báo cáo từng partition):
  1. F-121 AC-28 (`run_ids[0]` mở trong Runs) vs F-108 AC-4 trả `run_ids: []` — P9-F121-UAT-J1 đã mã hóa cả hai nhánh.
  2. `SETTINGS_TABS` hiện 9 tab (thêm "Phân vai model", "Gợi ý model") trong khi M020-BB-J1 / F-072 vẫn khẳng định 7 mục.
  3. F-120 AC-4 (429 không fallback) vs QA w2 R5 (FallbackClient coi 429 retryable).
  4. F-107 AC-32 còn marker `[CẦN BỔ SUNG]`; F-125 AC-20 bảng offset có marker `[CẦN BỔ SUNG]`.
  5. F-109 AC-8..AC-12 và một phần AC-7 (ValidationError) chỉ có ở seam; F-106 nâng cấp v9 chỉ kiểm được project/case/run cũ (bảng suite mới ở v10).

## 8. Việc còn lại & lộ trình mở khóa

1. Harness/workspace owner cấp cho governed runner: token loopback (hoặc biến `QA_ORCH_TOKEN`), quyền HTTP ghi, quyền
   chạy Python exact-file, và cơ chế seed fixture (hoặc khai báo managed environment trong
   `docs/intel/_tests/environments.json`).
2. Chạy lại Đợt 1 (`test-campaign start` với 21 tc_id Critical — case giữ nguyên, kế hoạch rev 58) và chạy tiếp 81 case
   Major/Normal/Minor; sau đó dispatch failure-analyst cho mọi case fail và `uat-reconcile` để backflow.
3. Với case test-defect (F-121 mock/ID cứng, case Python-harness nếu runner không bao giờ chạy được Python): hoặc cấp
   runner phù hợp, hoặc hạ các AC seam xuống technical oracle và ghi exclusion được duyệt.

## 9. Phụ lục — evidence paths

- Suite: `docs/intel/_tests/suite.json` (revision 58; 127 case; 117 item).
- Kết quả niêm phong: `docs/intel/_tests/_results/suite.json`; lịch sử: `docs/intel/_tests/_results/suite/`.
- Diagnosis: `docs/intel/_tests/_diagnoses/agent-5957ac3e-5815-4f00-982c-0980cbd143aa/` (16 file).
- Ảnh chụp: `docs/intel/_tests/_evidence/_frames/` (vd. `cf1fba35702c08d741e770f7e1787b24d591449dddfe8d9c0c05ae494ee468bf.jpg`,
  `fa4d4f410eb649e614cf9aa641b1fdc8c8748fe9479de2b66a0244eb7fe9cbe1.jpg`).
- Báo cáo thiết kế: `docs/intel/_work/test-author/p9-uat-partition-a.md`, `p9-uat-partition-a-landed.md`,
  `p9-uat-partition-b.md`, `p9-uat-partition-c.md`, `p9-uat-partition-d.md`.
- Target đang chạy (scratch): orchestrator PID 19976 (`127.0.0.1:8791`), Vite PID 13120 (`http://localhost:1420`);
  DB scratch `C:\Users\quoctm\AppData\Local\Temp\ai-studio\p9-uat-studio.sqlite` (không chạm `~/.ai-qa-test-studio`).

## 10. Nỗ lực mở khóa blocker (continuation 2026-12-24) — vẫn BLOCKED

Theo yêu cầu dispatcher, test-manager đã thử khai báo managed environment và nhờ seat harness/qa-engineer. Kết quả:
**vấp tường quyền + tường schema; không thể chạy lại Đợt 1/81 case** (chạy lại chỉ lặp lại lỗi môi trường).

**Từ chối nguyên văn:**
1. Ghi `docs/intel/_tests/environments.json`:
   `[PERMISSION] Blocked by this agent's permission rules ... Denied resource(s): docs/intel/_tests/environments.json.
   Effective denying pattern(s): docs/intel/**. Permitted edit patterns: docs/intel/_work/test-manager/*.md, <session scratch>/*`.
   Thông điệp engine: "This path is the workspace's Test Studio environment catalog ... not a suite or test result. The
   test tool and test-manager cannot author runtime startup commands. Ask the workspace owner to declare the required
   environment in this catalog, using the project's startup command and health check. ... Do not bypass this permission
   or rewrite suite/results to compensate."
2. Dispatch `task` tới `qa-engineer`:
   `[PERMISSION] ... Denied resource(s): qa-engineer. Effective denying pattern(s): *. Permitted task patterns: verify,
   test-runner, test-failure-analyst, test-author.` — không dispatch được qa-engineer / software-project-manager / general.

**Schema tìm được:** không có schema/example/validator nào cho `environments.json` trong `docs/intel/_tests/` (chỉ có
`suite.json` + các thư mục runtime `_claims/_diagnoses/_evidence/_exports/_proposals/_replays/_reports/_runs/_results`)
hay trong repo (grep 0 kết quả). Nguồn schema duy nhất là mô tả tool `test-environment`: catalog
`docs/intel/_tests/environments.json` gộp với Docker Compose tự phát hiện; environment from-source khai runtime
startup/processes, health checks, base_url template (`http://127.0.0.1:{{port:<process-id>}}/...`), tùy chọn
`service_set_id`, `isolation: per-runner`, `store_env`, `seed_studio_session{engine_process_id, copy_paths,
max_copy_bytes}` — và tool nói rõ: "The model cannot provide a command, Compose service, image, volume, executable,
debug endpoint, or capability"; "The workspace owner declares runtime startup commands and health checks in
environments.json; the test tool and test-manager do not author that catalog." Các năng lực runner đang thiếu
(token loopback, HTTP write POST/PUT/PATCH/DELETE, chạy Python exact-file) là quyền của seat/engine governed-runner,
không phải trường của catalog; seed fixture cũng không chạy được vì không có seat shell khả dụng trong roster.

**Trạng thái:** suite rev 58 giữ nguyên (102 case P9, 117/117 item); kết quả Đợt 1 giữ nguyên 0 pass / 16 error /
5 skip (tất cả environment); kết luận release-readiness vẫn **KHÔNG đủ điều kiện release**. Cần workspace owner
khai báo catalog (hoặc cấp quyền harness) và một seat giữ `ai-kit-uat-reconcile` để backflow sau khi có kết quả thật.

## 11. Probe `http_response` check + soạn catalog (continuation 2, 2026-12-24) — vẫn BLOCKED

Dispatcher yêu cầu re-author case API sang `check: http_response` (máy chứng nhận, không cần quyền browser-write),
case Python-seam sang candidate-replay hoặc exclusion có duyệt, và gửi JSON catalog `environments.json`.

**Schema đo thực tế (ghi/đọc lại trên case tạm `P9-PROBE-CHECK`, đã xóa; suite về 127 case / 102 P9, rev 66):**
- `http_response` chỉ nhận `{ "method": <str>, "url": <str>, "status": <int>, "json": [{"pointer", "equals"}] }`.
  Khóa lạ bị **âm thầm loại bỏ**: đã thử và bị strip `headers`, `header`, `request_headers`, `auth`,
  `authorization`, `bearer`, `token`, `body`, `payload`, `request_body`, `query`, object lồng
  `request/req/input/options`, và khóa sibling trên object check. `json` là mảng assertion trên response.
- Check quan sát `request` chỉ nhận `{ "method", "status", "url_contains" }` — ghim request đã xảy ra, không tự gửi.
- **Không có trường headers và không có trường body.** Bằng chứng: campaign probe
  `agent-d507c497-8305-4182-955e-d03576ce4960` (1 case `P9-PROBE-CHECK`, `http_response GET /healthz 200`) stamped
  `error`: *"Khong thuc hien duoc buoc 1: khong goi duoc endpoint http://127.0.0.1:8791/healthz tu phiên chay nay —
  cong cu goi HTTP truc tiep (http) khong kha dung voi seat chay kiem thu"*. Tức check **không tự thực thi phía
  server**; runner adaptive vẫn phải tự gọi request và seat của nó không có tool `http`.
- Gate orchestrator chỉ đọc header `Authorization: Bearer` (`app/api/server.py:262-282`); `?token=` chỉ cho
  WebSocket (server.py:594); thiếu `QA_ORCH_TOKEN` thì không boot (server.py:688-696). Không có đường khác cấp token.
- Hệ quả: `http_response` chỉ chứng nhận được call không-auth, không-body (`GET /healthz` 200, GET thiếu token → 401);
  các luồng API có auth/body (POST/PUT/PATCH + token) **không thể** biểu diễn. DSL replay `op:"script"` chỉ có action
  trình duyệt (goto/click/fill/press/wait/expect_*/screenshot — không có HTTP/CLI/Python) nên Python-seam cũng không
  candidate-replay được; exclusion cần người dùng duyệt (`exclusion_approved` test-manager không ghi được).

**Catalog:** không có schema/example `environments.json` trong workspace; trường đọc từ contract `test-environment`:
processes/lệnh + health check + base_url template `http://127.0.0.1:{{port:<process-id>}}/...`, tùy chọn `store_env`,
`isolation: per-runner`, `seed_studio_session{engine_process_id, copy_paths, max_copy_bytes}`; engine kiểm/tra Docker
Desktop và "The model cannot provide a command, Compose service, image, volume, executable, debug endpoint, or
capability". Đã gửi JSON skeleton cho dispatcher (tên khóa là suy luận vì không có schema trên đĩa).

**Trạng thái:** suite rev 66 (127 case = 25 legacy + 102 P9, 117/117 item); chưa re-author case P9 nào vì gap schema;
kết quả Đợt 1 không đổi; release-readiness **KHÔNG đủ điều kiện release**.

**Xác nhận từ dispatcher (msg_2a5f4cf00001imqqHA1M1bftNT, 2026-12-24):** các gap đã đo là **engine-level, không cấu
hình được từ workspace này** — `test_studio.*` chỉ có knob cadence/capacity (không có runner tool roster);
`permissions` chỉ allow/deny tool hiện có (không cấp được tool `http` cho governed runner); guide
"testing-and-environments" chỉ mô tả catalog bằng văn xuôi, không có JSON key schema chính xác nên **giữ lại** việc
viết `docs/intel/_tests/environments.json` (viết đoán sẽ có rủi ro làm hỏng test tooling); thiếu headers/body trong
`http_response` và DSL replay chỉ trình duyệt là giới hạn của platform build. Chiến dịch **đóng băng ở suite rev 66**
— không chạy lại, không re-author case cho đến khi có chỉ đạo của người dùng (dispatcher tự chạy UAT / duyệt exclusion
/ chờ engine fix).

## 12. Bằng chứng thực thi trực tiếp của dispatcher cho các case Critical (22 Critical: 21 case Đợt 1 + P9-F112-UAT-J1) (2026-12-24) — KHÔNG phải kết quả stamped của governed runner

Nguồn: **dispatcher báo cáo** (message `msg_2a6040fa8001ITuvjxb589YRQm`) — thực thi trực tiếp ngoài governed
runner trên orchestrator scratch `127.0.0.1:8791` (token `dev-local-token`, project `P-c2ab94b620ae4aab8f4752fb2e6a130a`,
suite `SUITE-a82ab71d22f944c09a19ef18ecb1393b`); **không** phải stamped campaign lineage trong
`docs/intel/_tests/_results/suite.json`. Bản ghi stamped của governed runner vẫn giữ nguyên: Đợt 1
`agent-5957ac3e-5815-4f00-982c-0980cbd143aa` = 0 pass / 16 error / 5 skip (environment); suite giữ **rev 66**
(không re-run, không re-author). Test-manager chưa tự chạy lại bất kỳ bước nào trong số này (seat không có shell/http);
các kết quả dưới đây là bằng chứng do dispatcher báo cáo, chưa được niêm phong qua kênh campaign.

**LIVE HTTP — 10/10 Critical PASS (dispatcher reported):**

| tc_id | Kết quả | Nội dung đã quan sát (dispatcher) |
|---|---|---|
| P9-F105-UAT-P1 | PASS | PUT settings không token → 401; sai token → 401; GET → 200; giá trị không đổi sau các write bị từ chối |
| P9-F108-UAT-J1 | PASS | POST suites → 200; GET list → 200; không token → 401 |
| P9-F110-UAT-J1 | PASS | Exports md/docx/pdf/xlsx đều 200 (md có header ISO/IEC/IEEE 29119-3; docx/xlsx ZIP hợp lệ; pdf hợp lệ); format sai → 422 `invalid_format`; không token → 401 |
| P9-F113-UAT-J1 | PASS | `/models/recommendations` → 200, `suggestions []`, 5 threshold trên DB trống |
| P9-F114-UAT-J1 | PASS | coverage-gap → 200 fail-closed `status=disabled`; không token → 401; project lạ → 404 `project_not_found` |
| P9-F122-UAT-G1 | PASS | `/targets/scan|suites|profiles` không token → 401 |
| P9-F122-UAT-P1 | PASS | Tạo profiles: `kind=web` → typed `INVALID_ARGS` (cho phép android/ios/desktop); list → 200 |
| P9-F123-UAT-P1 | PASS | Chu trình CAS settings (GET revision null; PUT không token 401; PUT `if_revision:0` → 200 rev1; PUT `if_revision:999` → `stale_revision current 1`) |
| P9-F123-UAT-R1 | PASS | POST/PUT end-to-end hoạt động |
| P9-F127-UAT-J1 | PASS | cross-model → 200 fail-closed disabled + per-case status; không token → 401 |

**Browser — 1 Critical PASS (dispatcher reported):**

| tc_id | Kết quả | Nội dung đã quan sát |
|---|---|---|
| P9-F121-UAT-J1 | PASS (browser) | UI `localhost:1420` render; "Máy chủ: Đã kết nối"; 3 empty-state đúng; 0 console error (observation `e78a4885-b5cf-45e1-a560-5def911d0f48`). **AC-26..AC-32 deep visual checks (drag-drop, focus walk, contrast, ARIA, persistence) vẫn còn mở** — cần lượt visual-regression riêng |

**Technical oracle — 11 Critical (dispatcher reported, exclusion chờ người dùng duyệt `exclusion_approved`):**
Batch 21 file pytest → **186 passed / 0 failed**, receipt `run_call_00_fhwEhnO63YtoiyST7oL90217`, phủ
F-106, F-107, F-109, F-111 (campaign report CSP/video + evidence store), F-112 (role-tier router), F-115, F-117-J1/B1, F-119, F-120, F-126
(11 tc_id Critical: P9-F106-J1, F107-J1, F109-J1, F111-J1, F112-J1, F115-J1, F117-J1, F117-B1, F119-J1, F120-J1, F126-J1).
P9-F112-UAT-J1 không nằm trong Đợt 1 (grep Critical ban đầu bị cắt ở 21/22 case) nên không có stamped record.
**D-6:** `test_ac17` được re-verify PASS tại HEAD hiện tại (receipt `run_call_00_cQssh6dEMeJEhdiT1yId8435`); battery đỏ
trước đó là checkout cũ.

**Tổng hợp sau bằng chứng dispatcher:** 22/22 Critical có outcome (11 PASS live HTTP/browser + 11 phủ bởi technical
oracle, đang chờ exclusion được duyệt); **0 product-defect**. P9-F121 UAT-J1 chỉ chứng minh AC-26 một phần (empty
states/connection), **AC-26..AC-32 rendered DOM/visual proof vẫn nợ**. Còn lại: 81 case Major/Normal chưa chạy
(chờ quyết định người dùng) và backflow `uat-reconcile` vẫn cần seat `software-project-manager`.

**Kết luận release-readiness (giữ nguyên): KHÔNG đủ điều kiện release** cho tới khi 81 case + quyết định của người
dùng (exclusion cho AC seam, hướng xử lý 81 case) settle.

## 13. Bằng chứng thực thi trực tiếp Đợt 2 (Major/Normal) của dispatcher (2026-12-24) — dispatcher-reported, KHÔNG phải governed lineage

Nguồn: **dispatcher báo cáo** (message `msg_2a609a6e3001xWrtmk28Zq7FJY`), thực thi trực tiếp trên orchestrator scratch
`127.0.0.1:8791` (project `P-c2ab94b620ae4aab8f4752fb2e6a130a`, suite `SUITE-a82ab71d22f944c09a19ef18ecb1393b`).
Suite giữ **rev 66**; không re-run, không re-author; kết quả stamped của governed runner không đổi.

**LIVE HTTP — các case Major/Normal PASS (dispatcher-reported):**

| Feature / case | Kết quả | Nội dung đã quan sát |
|---|---|---|
| F-105 S1 / B1 / J1 | PASS | `explorer.context_aware.enabled` (mặc định false) + `max_interactions_per_page` (20) tồn tại; PUT sai type → 422 `invalid_type`; stale rev → 409 `stale_revision`; CAS hợp lệ → 200; state giữ nguyên |
| P9-F122-UAT-J1 (AC-30) | PASS | Profile android: `api_key` được mask ở POST + GET |
| P9-F122-UAT-I1 (AC-31) | PASS | `/targets/scan` 16105B → typed 404; 16905B → 413 `PAYLOAD_TOO_LARGE` (cap 16 KiB xác nhận trên mobile scan, **không** phải profiles — cap profiles là 256 KiB; 409 trước đó là đúng) |
| P9-F122-UAT-U1 / J1 | PASS | `/targets/suites` thiếu `site_hash` → typed 404 unknown target profile |
| P9-F123-UAT-J1 / N1 (AC-13) | PASS | `targets.enabled=false` + desktop snapshot → 403 `TARGET_DISABLED` (đúng chữ AC); bật lại → 503 `TOOL_UNAVAILABLE` (agent-desktop vắng); CRUD profile khi disabled ngoài phạm vi AC-13 (gate chỉ phủ scan/snapshot/act) |
| P9-F123-UAT-F1 (AC-18c) | PASS | Profile desktop: password + api_key được mask ở POST + GET |
| P9-F124-UAT-R1 (AC-21) | PASS | Schema có đúng 6 khóa `vision.*` với default đúng: `enabled=false`, `max_calls_per_step=1`, `max_calls_per_run=5`, `max_image_bytes=262144`, `close_after_fail=2`, `model_binding=""` |
| P9-F124-UAT-B1 / J1 | PASS | Chu trình CAS settings vision enable/bind/boundary/readback/restore đều 200 |
| F-108 Major | PASS | PATCH thiếu `project_id` → 422 typed; PATCH có `project_id` → 200; add case TC-1 → 422 `case_not_in_project`; run → 409 `empty_suite`; detail → 200 |
| F-110 Major | PASS | 4 format đúng MIME + `Content-Disposition` filename (gồm `filename*=UTF-8`) |
| P9-F114-UAT-S1 | PASS | misunderstanding-scan fail-closed disabled (`scanned=0`); không token → 401 |

**Case SEAM trong 81 case** (F-106, F-107, F-109, F-111, F-112, F-115, F-116, F-117, F-118, F-119, F-120, F-125,
F-126 variants): technical oracle receipt `run_call_00_fhwEhnO63YtoiyST7oL90217` (186 passed) + battery receipts —
từng scenario vẫn cần người dùng duyệt `exclusion_approved`.

**F-121 còn 6 case UI (dispatcher-reported):** blocked-on-fixture (không có HTTP route tạo case; TestArchitect agent không generate được
fixture khi chưa cấu hình model) — component oracle: **140 node UI tests xanh** (receipt
`run_call_00_Td6O639ErcfUT3arTbUu4309`) theo bằng chứng dispatcher đã đọc tại
`reports/s-80574fa52156-eccfa4544621/P9-UAT-direct-execution-evidence.md` §1b (dòng 59) và §6 (dòng 128) — test-manager
KHÔNG tự chạy lệnh này; **AC-26..AC-32 deep visual checks vẫn mở**.

**0 product-defect trong Đợt 2.**

**Danh sách open-item cập nhật (tính đến cả §12 + §13):**
1. Duplicate-attempt noise trên P9-F123-UAT-P1 (error 01:58Z → skip 02:10Z) — bản ghi stamped vẫn là skip/environment; quy ước outcome dispatcher-reported tách khỏi stamped record.
2. `exclusion_approved` cho các AC seam (technical oracle) — **chờ quyết định người dùng**.
3. F-121: 6 case UI blocked-on-fixture + **AC-26..AC-32 deep visual proof** (drag-drop, focus walk, contrast, ARIA, persistence) — cần lượt visual-regression riêng (140 node tests chỉ là component oracle).
4. 81 case Major/Normal: đã có dispatcher-reported direct-execution cho phần lớn live HTTP + technical oracle; chưa có stamped lineage; các case còn lại chưa chạy/thống nhất danh sách pass/fail từng tc_id cần bảng đối chiếu đầy đủ.
5. `uat-reconcile` backflow vẫn cần seat `software-project-manager` (test-manager bị policy-deny `ai-kit-uat-reconcile`).
6. Release-readiness: **KHÔNG đủ điều kiện release** cho tới khi các mục 2–4 settle (user decision + visual proof + stamped/approved lineage).

## 14. Tham chiếu bảng tally 102 case (dispatcher-reported, 2026-12-24) — KHÔNG phải governed lineage

Nguồn: dispatcher message `msg_2a60cd253001scY7aePed9W9YS`, tham chiếu bảng tally §6 của
`reports/s-80574fa52156-eccfa4544621/P9-UAT-direct-execution-evidence.md` (đã đọc và đối chiếu: nguồn tc_id lấy từ
`docs/intel/_tests/suite.json` feature_groups → sections → test_cases; 102 case P9, suite rev 66).

**Tóm tắt tally (dispatcher-reported):** **102/102 case** được ánh xạ —
- **22/22 Critical**: 11 live-PASS (10 HTTP + 1 browser F-121-J1) + 11 technical-oracle-PASS (F-106, F-107, F-109,
  F-111, F-112, F-115, F-117-J1/B1, F-119, F-120, F-126); 0 fail.
- **80 Major/Normal**: ~25 live-PASS, ~49 oracle-PASS, **6 F-121 blocked-fixture** (J2/J3/U1/U2/B1/A1 — không có HTTP
  route tạo case, chưa cấu hình model cho TestArchitect sinh fixture; component oracle 140 node UI tests xanh, receipt
  `run_call_00_Td6O639ErcfUT3arTbUu4309`, theo dispatcher-reported evidence report §1b/§6); 0 fail.
- **0 product-defect** trên toàn bộ tally. 2 nghi vấn ban đầu đã loại trừ (422-no-token do JSON hỏng từ harness
  PowerShell; 404 suite do probe truyền tên project thay vì id).

**Điểm cần lưu ý (duy trì tính chính xác):** đây vẫn là **dispatcher-reported direct-execution / technical-oracle
tally**, không phải stamped lineage trong `docs/intel/_tests/_results/suite.json` (stamped Đợt 1 giữ nguyên 0 pass /
16 error / 5 skip); per-scenario oracle-PASS cần người dùng duyệt `exclusion_approved`; phiếu tally ghi 22 Critical
(khớp suite: 22 Critical, 73 Major, 7 Normal/Minor). Đã sửa lại phân bổ Critical từ 21 → 22 trong §1/§3/§12 (Đợt 1
chọn 21/22 Critical, thiếu P9-F112-UAT-J1 do grep Critical ban đầu bị cắt).

**Cập nhật open-item:**
1. ~~Tally 102 tc_id~~ — **đã đóng** bằng bảng tally §6 (tham chiếu §14).
2. `exclusion_approved` cho các AC seam (per-scenario oracle) — **chờ quyết định người dùng**.
3. F-121: **6 case UI blocked-fixture** + **AC-26..AC-32 deep visual proof** (drag-drop, focus walk, contrast ≥4.5:1,
   ARIA, persistence sau refetch) — cần lượt visual-regression riêng.
4. `uat-reconcile`: dispatcher **đã dispatch** sang seat `software-project-manager` (work_stream `uat/p9-reconcile`) —
   không cần hành động thêm từ test-manager.
5. Duplicate-attempt noise P9-F123-UAT-P1 trong stamped history (error 01:58Z → skip 02:10Z).
6. **Release-readiness giữ nguyên: KHÔNG đủ điều kiện release** cho tới khi mục 2–3 settle (user duyệt exclusion +
   F-121 visual proof + stamped/approved lineage).

## 15. Blocker `UAT_UNVERIFIED_LINEAGE` + quyết định người dùng "Chờ engine fix" (2026-12-24)

**Nguồn:** routing record `docs/intel/_intake/LANE-1798082570132-27c1.json` (từ reconcile pass của
software-project-manager) + quyết định người dùng `que_2a5f4ef15001uAtJYYh4ysNIC3` = **"Chờ engine fix"** (dispatcher
chuyển tiếp trong `msg_2a6136d67001yAy5inm8MzXw0r`).

**Sự thật từ reconcile (theo routing record):** `ai-kit sdlc uat-reconcile --features F-105..F-127` ghi 23 báo cáo
feature ở trạng thái pending nhưng **cấp 0/102 case P9** — verb pull-based, chỉ đọc `docs/intel/_tests/suite.json` +
`docs/intel/_tests/_results/suite.json`; pointer kết quả chỉ có run `agent-d507c497…` (build_identity `external-…`,
unverified). Verb ghi chú: "target was not built from this workspace… outcomes cannot be release evidence. Re-run the
UAT campaign against a from-source or desktop environment, or a packaged build." Bằng chứng dispatcher thực thi trực
tiếp **không bao giờ tính** — campaign phải chạy qua governed runner trên target from-source.

**Quyết định người dùng (áp dụng):** chờ engine fix cho governed runner; giữ release; **không** đuổi exclusion;
**không** burn chu kỳ chạy lặp.

**Đã làm trong lane này:**
- Soạn catalog from-source JSON (orchestrator `python -m app.api.server`, cwd `services/agent-orchestrator`, env
  `QA_ORCH_TOKEN=dev-local-token` / `QA_ORCH_ORIGINS=http://localhost:1420` / `QA_ORCH_PORT=8791`, health
  `http://127.0.0.1:{{port:orchestrator}}/healthz` 200; UI `apps/desktop-ui`, `npm run dev -- --port {{port:ui}}
  --strictPort`, health `http://localhost:{{port:ui}}/` 200; `isolation: per-runner`; `store_env`
  `{"orchestrator": ["QA_DB_PATH"]}`; `seed_studio_session{engine_process_id:"orchestrator", copy_paths:[],
  max_copy_bytes:1048576}`; `target.base_url` `http://localhost:{{port:ui}}/`; endpoint api
  `http://127.0.0.1:{{port:orchestrator}}/`) và **gửi dispatcher** (`msg_2a614c178001Og1q2FddlyBNPL`, kind=ask) để
  workspace owner ghi `docs/intel/_tests/environments.json`. Caveat đã ghi rõ: workspace không có schema/example
  `environments.json`; tên khóa chỉ theo thuật ngữ contract (`processes`, `command`/`args`, `health`, `{{port:…}}`,
  `isolation`, `store_env`, `seed_studio_session{engine_process_id, copy_paths, max_copy_bytes}`) — dispatcher đối
  chiếu guide khi ghi; tôi sẽ chạy `test-environment list` xác nhận sau khi file có trên đĩa.
- `test-environment list` hiện vẫn: "No managed test environments are declared or safely discovered" (file chưa ghi).
- **Probe plan khi file lên đĩa:** `test-environment list` → start (hoặc derive per-runner) → chạy 1 case probe
  `http_response GET <orchestrator>/healthz 200` qua `test-campaign` trên target from-source để xem machine-executor
  path có tự chạy check không. Bằng chứng cũ: run `agent-d507c497-8305-4182-955e-d03576ce4960` (adaptive-agent) lỗi
  "công cụ gọi HTTP trực tiếp (http) không khả dụng với seat chạy kiểm thử" — check không tự thực thi trong run đó.
  Nếu from-source + machine executor chạy được → chạy lại 21 Critical rồi 81 case còn lại; nếu vẫn gặp gap
  (`http` tool / thiếu headers-body trong check) → **DỪNG** và báo gap chính xác kèm probe evidence làm input cho
  engine fix.
- Suite giữ **rev 66**; lịch sử stamped Đợt 1 giữ nguyên; không chạy `uat-reconcile` (policy-denied).
- **Catalog đã được workspace owner ghi** (`docs/intel/_tests/environments.json`, commit `26d7ef93d`, 1 environment / 2 processes). `test-environment list` lần đầu trả lỗi validate nguyên văn: *"The environment catalog at docs\\intel\\_tests\\environments.json does not match schema version 1.0. schema_version: expected \"1.0\" | \"1.1\""* — file đang ghi `"schema_version": 1` (số). Đã gửi dispatcher yêu cầu sửa đúng thành `"schema_version": "1.0"` (string) (`msg_2a616bc5c001J4eNTqvkuLGjuo`); chờ patch rồi chạy lại `test-environment list` và báo lỗi validate kế tiếp nếu có.
- Sau khi sửa `schema_version` (commit `9b138a498`), `test-environment list` trả lỗi kế tiếp nguyên văn: *"environments.0.kind: key is not declared by the schema"* — đã gửi dispatcher yêu cầu xóa khóa `kind` khỏi `environments[0]` (`msg_2a6174588001IiHtl0OkB3otha`), giữ nguyên các khóa còn lại; chờ patch rồi validate tiếp.
- Sau khi xóa `kind` (commit `99c35610a`), lỗi kế tiếp nguyên văn: *"environments.0.isolation: key is not declared by the schema"* — đã gửi dispatcher yêu cầu xóa khóa `isolation` khỏi `environments[0]` (`msg_2a617e0e10010ePuqPjLwTaJts`); engine báo khóa undeclared theo thứ tự tài liệu, nên vòng validate→patch sẽ tiếp tục cho tới khi catalog qua schema (hoặc tới khóa bắt buộc đầu tiên engine nêu tên).
- Sau khi xóa `isolation` (commit `7aea5e565`), lỗi kế tiếp nguyên văn: *"environments.0.processes: key is not declared by the schema"* — tên khóa process-list của schema không phải `processes`. Đã gửi dispatcher (`msg_2a6186ee700107jY6G0SkQBgtQ`) chuyển sang **schema discovery bằng validator**: ghi bản probe tối giản `{"schema_version":"1.0","environments":[{"id":"p9-uat-scratch","name":"..."}]}` để engine nêu tên khóa bắt buộc còn thiếu, add lần lượt theo thứ tự engine gọi tên, rồi dựng lại catalog đầy đủ orchestrator+UI với tên khóa đã xác nhận (proposal đầy đủ lưu ở `msg_2a614c178001Og1q2FddlyBNPL` + §15).
- Probe tối giản (commit `7e015d223`) cho kết quả nguyên văn: *"environments.0.target: required key is missing"* → **`target` là khóa bắt buộc** của environment object (id/name hợp lệ). Đã gửi dispatcher (`msg_2a618eb34001iDOThy7w2CLZ1S`) thêm `"target": {}` để engine nêu tiếp khóa con bắt buộc/kiểu dữ liệu của `target`; tiếp tục discovery tới khi environment object hợp lệ rồi dựng lại catalog đầy đủ.
- Với `target: {}` (commit `2ce2c44cc`), engine trả nguyên văn: *"environments.0.target: expected { kind: \"web\", ... } | { kind: \"desktop\", ... }"* → `target` là union phân biệt theo `kind` (`web`|`desktop`). Thread cũ chạm trần 12 message nên đã mở **fresh handoff** `msg_2a6198ecc001pIf6XxUn2JH7o2`: yêu cầu dispatcher ghi probe `target: {"kind":"web"}` để lộ khóa con bắt buộc kế tiếp (vd. `base_url`); log discovery tóm tắt: `schema_version` string; env object từ chối `kind`/`isolation`/`processes`; `target` bắt buộc + union `{kind:"web"|"desktop"}`; `id`/`name` hợp lệ. Tiếp tục tới khi environment object validate → tìm khóa process-list → dựng lại catalog orchestrator+UI.
- Dispatcher đã ghi `target: {"kind":"web"}` (commit `2aa1315f9`); `test-environment list` trả lỗi nguyên văn: *"environments.0.target.base_url: required key is missing"* → đã gửi dispatcher (`msg_2a619f259001mm0UD1q6No0TaQ`) thêm `target.base_url` = `http://localhost:1420/` (scratch UI) để lộ khóa kế tiếp.
- Với `target: {"kind":"web","base_url":"http://localhost:1420/"}` (commit `f3d899a58`), `target` qua validate; lỗi kế tiếp nguyên văn: *"environments.0.provisioner: required key is missing"* → `provisioner` là khóa bắt buộc kế tiếp. Đã gửi dispatcher thêm `"provisioner": {}` để lộ dạng của nó (nhiều khả năng union `kind: "from-source" | …` như `target`).
- Với `provisioner: {}` (commit `50b3754e2`), engine trả nguyên văn: *"environments.0.provisioner: expected { kind: \"external\", ... } | { kind: \"docker-compose\", ... } | { kind: \"ai-studio-desktop\", ... } | { kind: \"from-source\", ... }"* → `provisioner` là union phân biệt 4 loại: `external` | `docker-compose` | `ai-studio-desktop` | `from-source`. Đã gửi dispatcher probe `provisioner: {"kind":"from-source"}` để lộ các khóa con bắt buộc (process list, health check… nơi catalog orchestrator+UI sẽ được lắp vào).
- Với `provisioner: {"kind":"from-source"}` (commit `c747f4723`), lỗi kế tiếp nguyên văn: *"environments.0.provisioner.processes: required key is missing"* → **`processes` nằm BÊN TRONG `provisioner`** (không phải khóa gốc của environment). Qua đó xác nhận `provisioner` là nơi khai process list + health checks. Đã gửi dispatcher probe `provisioner: {"kind":"from-source","processes":[]}` để xem mảng rỗng có qua và khóa sibling bắt buộc kế tiếp là gì; kế tiếp sẽ probe 1 process object để lộ khóa bắt buộc của process, rồi dựng catalog orchestrator+UI đầy đủ.
- Với `processes: []` (commit `8c968b666`): **schema JSON đã qua** (environment object hợp lệ về cấu trúc), engine trả lỗi ngữ nghĩa nguyên văn: *"From-source environment p9-uat-scratch must declare at least one process."* → cần ≥1 process object. Thread cũ sắp chạm trần nên đã mở **fresh thread** (msg mới) yêu cầu dispatcher ghi probe 1 process tối giản `{"id":"orchestrator"}` để lộ các khóa bắt buộc của process (command/args/cwd/health, cú pháp template port) rồi dựng catalog orchestrator+UI đầy đủ.
- Với 1 process `{"id":"orchestrator"}` (commit `89be25018`), lỗi kế tiếp nguyên văn: *"environments.0.provisioner.processes.0.command: required key is missing"* → process object cần `command` (và `id` hợp lệ). Đã gửi dispatcher probe thêm `"command": "python"` để xem kiểu dữ liệu có phải string không và khóa bắt buộc kế tiếp (args/cwd/health).
- Với `"command": "python"` (commit `271ba4ddb`): command dạng string được chấp nhận; lỗi kế tiếp nguyên văn: *"environments.0.provisioner.processes.0.health_check: required key is missing"* → process object cũng bắt buộc `health_check`. Đã gửi dispatcher probe `"health_check": {}` để lộ các khóa con bắt buộc/kiểu dữ liệu của health_check.
- Với `health_check: {}` (commit `636dd6ede`), lỗi kế tiếp nguyên văn: *"environments.0.provisioner.processes.0.health_check.url: required key is missing"* → `health_check.url` bắt buộc. Đã gửi dispatcher probe `health_check.url = "http://127.0.0.1:{{port:orchestrator}}/healthz"` (đồng thời kiểm cú pháp template `{{port:<process-id>}}` ở đây) để lộ khóa kế tiếp (có thể status/expected code).
- Với `health_check.url` template (commit `945e8745c`): **tầng JSON-schema đã qua hoàn toàn** (không còn lỗi "key not declared"). Engine trả luật ngữ nghĩa nguyên văn: *"From-source environment p9-uat-scratch's target.base_url must be a loopback URL templated as http://127.0.0.1:{{port:<process-id>}} on one of its declared process ids."* → `target.base_url` phải là `http://127.0.0.1:{{port:<process-id>}}` trỏ tới một process đã khai. Đã gửi dispatcher bản catalog đầy đủ orchestrator+UI (thêm process `ui`, target.base_url `http://127.0.0.1:{{port:ui}}/`, thử các khóa `args`/`cwd`/`env` với template port) để validator nêu tên khóa undeclared nếu có.
- Với catalog đầy đủ 2 process (commit `72b5c2f1d`), engine trả nguyên văn: *"environments.0.provisioner.processes.0.cwd: key is not declared by the schema"* → `args` hợp lệ (đứng trước `cwd` theo thứ tự tài liệu), nhưng **`cwd` không phải khóa schema**. Đã gửi dispatcher yêu cầu xóa `cwd` khỏi cả 2 process để validate tiếp (kiểm `env` + template port trong env value), đồng thời nêu kế hoạch probe tên khóa working-directory (`working_dir`|`working_directory`|`workdir`|`dir`|`cwd_path`) bằng chính validator.
- Với `cwd` đã xóa (commit `e7323ebcb`): **schema qua hoàn toàn** (env + template `{{port:<id>}}` trong env value được chấp nhận). Engine trả luật ngữ nghĩa nguyên văn: *"Process orchestrator references port 'ui' before it is declared — a process may reference only its OWN id or an earlier process's."* → thứ tự khai process quan trọng; `orchestrator` (đứng trước) tham chiếu `{{port:ui}}` là không hợp lệ. Phụ thuộc chéo 2 chiều (orchestrator cần origin của ui qua `QA_ORCH_ORIGINS`; ui cần port orchestrator qua `VITE_QA_ORCH_PORT`) nên đã gửi dispatcher catalog đảo thứ tự: `ui` trước (tự tham chiếu `{{port:ui}}` trong args `npm --prefix apps/desktop-ui run dev -- --port {{port:ui}} --strictPort` + health_check), `orchestrator` sau (pin port literal `8791` qua `QA_ORCH_PORT`, `health_check.url http://127.0.0.1:8791/healthz`, `VITE_QA_ORCH_PORT "8791"`, `QA_ORCH_ORIGINS http://127.0.0.1:{{port:ui}}`, `PYTHONPATH services/agent-orchestrator` thay `cwd`). Căn cứ code: `DEV_LOOPBACK_ORIGINS` chỉ gồm cổng 1420 (`server.py:115-117`), `configured_origins()` (`server.py:203-208`), CORS (`server.py:383`), WS gate (`server.py:406`), UI đọc `VITE_QA_ORCH_PORT` (`src/runtime.ts:42`). Probe này kiểm: (a) `health_check.url` literal có được nhận không, (b) template trong `args` có được thay không, (c) thứ tự ui-trước có qua luật forward-reference không.
- Với catalog ui-trước + orchestrator pin literal 8791 (commit `b66af606e`), engine trả nguyên văn: *"Process orchestrator health_check.url must be a loopback URL templated as http://127.0.0.1:{{port:<process-id>}}."* → `health_check.url` literal bị từ chối; mọi process phải nghe trên port engine cấp (orchestrator dùng `QA_ORCH_PORT={{port:orchestrator}}`), nên chu trình phụ thuộc chéo là thật. Đã gửi dispatcher probe khóa pin port trên process `"port": 8791` (kèm health_check về template, `QA_ORCH_PORT={{port:orchestrator}}`) để xem schema có khóa này không: nếu bị "key is not declared" thì thử tên khác (listen_port / fixed_port / ports) hoặc kết luận schema hiện không phá được chu trình (gap cho engine fix).
- Với `"port": 8791` trên process orchestrator (commit `e4056ed96`), engine trả nguyên văn: *"environments.0.provisioner.processes.1.port: key is not declared by the schema"* → **`port` không phải khóa schema**; không có cách khai port cố định (engine luôn cấp port, `health_check.url` phải template). Đã gửi dispatcher yêu cầu chỉ xóa dòng `"port": 8791,` (giữ nguyên phần còn lại: ui trước literal `VITE_QA_ORCH_PORT "8791"`, orchestrator sau template `QA_ORCH_PORT`/health_check + `QA_ORCH_ORIGINS {{port:ui}}`) để xem catalog có validate trọn không; dự kiến probe kế tiếp đổi `VITE_QA_ORCH_PORT` của ui thành `"{{port:orchestrator}}"` để lấy nguyên văn lỗi forward-reference → bằng chứng chu trình 2 chiều không biểu diễn được bằng schema hiện tại (đầu vào cho engine fix), kèm rủi ro runtime literal 8791 lệch port engine cấp cho orchestrator.
- **CATALOG VALIDATE** (commit `c4bc3159d`, dòng `"port"` đã xóa): `test-environment list` trả về **`p9-uat-scratch (web, from-source)`** — không còn lỗi validate. Schema from-source đã khám phá xong: `schema_version` `"1.0"`; environment `{id, name, target{kind:"web", base_url:"http://127.0.0.1:{{port:ui}}/"}, provisioner{kind:"from-source", processes:[{id, command, args, env, health_check{url}}]}}`; tham chiếu `{{port:<id>}}` chỉ được dùng id của chính process hoặc process khai TRƯỚC; `health_check.url` + `target.base_url` bắt buộc loopback template `{{port:<process-id>}}`; schema bác `kind`/`isolation`/`processes` (root), `cwd`, `port`; env value nhận literal (`VITE_QA_ORCH_PORT "8791"`).
  - **Residual trung thực (không start-ready chức năng)**: chu trình port 2 process chưa biểu diễn được bằng schema hiện tại — orchestrator nghe port engine cấp (`QA_ORCH_PORT={{port:orchestrator}}`, health_check cùng template) nên port thật của nó chưa biết khi `ui` khai trước; `ui` phải dùng literal `VITE_QA_ORCH_PORT "8791"` → UI gọi 8791 trong khi orchestrator nghe port engine cấp (lệch trừ khi engine cấp đúng 8791). Đảo thứ tự bị luật forward-reference từ chối. Cần engine fix: cho phép tham chiếu `{{port:<id>}}` của process khai SAU trong env/args, hoặc khóa khai port cố định, hoặc inject mọi port đã cấp vào env của mọi process.
  - Probe kế tiếp (bằng chứng engine-fix): đổi `ui.env.VITE_QA_ORCH_PORT` thành `"{{port:orchestrator}}"`, validate để ghi nguyên văn lỗi forward-reference, rồi khôi phục lại `c4bc3159d` và xác nhận validate lại. **Không** start env / không re-run (quyết định "Chờ engine fix").
- **Bằng chứng chu trình (commit `4cddffaa8`)**: với `ui.env.VITE_QA_ORCH_PORT = "{{port:orchestrator}}"`, engine trả nguyên văn: *"Process ui references port 'orchestrator' before it is declared — a process may reference only its OWN id or an earlier process's."* → luật forward-reference đối xứng ở cả hai thứ tự (orchestrator→ui trước đây, ui→orchestrator ở đây), nên không thứ tự nào biểu diễn được phụ thuộc port 2 chiều dưới schema hiện tại; không có khóa pin port (`port` bị bác); `health_check.url`/`target.base_url` buộc dùng `{{port:<process-id>}}`. Đã gửi dispatcher yêu cầu khôi phục lại đúng nội dung `c4bc3159d` (literal `"8791"`) và sẽ validate lại để chốt trạng thái catalog đã qua; sau đó dừng chờ engine fix (không start env, không re-run).
- **Khôi phục xong (commit `f707250c8`)**: `test-environment list` trả lại **`p9-uat-scratch (web, from-source)`** — catalog hợp lệ trở lại. Trạng thái cuối: catalog from-source hợp lệ (2 process: `ui` trước với `--port {{port:ui}} --strictPort`, `VITE_QA_ORCH_PORT "8791"` literal; `orchestrator` sau với `QA_ORCH_PORT {{port:orchestrator}}`, `QA_ORCH_ORIGINS http://127.0.0.1:{{port:ui}}`, `PYTHONPATH services/agent-orchestrator`, health_check template). Bằng chứng engine-fix cho chu trình port 2 process (nguyên văn, đối xứng 2 chiều):
  1. orchestrator khai trước, tham chiếu `{{port:ui}}` trong `QA_ORCH_ORIGINS`: *"Process orchestrator references port 'ui' before it is declared — a process may reference only its OWN id or an earlier process's."* (commit `e7323ebcb`)
  2. `ui` khai trước, tham chiếu `{{port:orchestrator}}` trong `VITE_QA_ORCH_PORT`: *"Process ui references port 'orchestrator' before it is declared — a process may reference only its OWN id or an earlier process's."* (commit `4cddffaa8`)
  - Kèm: `port` không phải khóa schema (commit `e4056ed96`: *"environments.0.provisioner.processes.1.port: key is not declared by the schema"*); `health_check.url` literal bị bác (commit `b66af606e`: *"Process orchestrator health_check.url must be a loopback URL templated as http://127.0.0.1:{{port:<process-id>}}."*).
  - Đề nghị engine fix: cho phép tham chiếu `{{port:<id>}}` của process khai SAU trong `env`/`args`; hoặc khóa pin port cố định trên process; hoặc inject toàn bộ port đã cấp vào env của mọi process.
- **Đang chờ engine fix** (quyết định người dùng "Chờ engine fix"): không start environment, không re-run governed campaign, không reconcile, không exclusion. Suite giữ rev 66; stamped Đợt 1 giữ nguyên. **Release-readiness: KHÔNG đủ điều kiện release.**

## 16. Quyết định người dùng `que_2a611f6d5001nRximPDGAGIE90`: duyệt exclusion seam Python + F-121 seed/visual (2026-12-24)

**Nguồn:** dispatcher message `msg_2a650bfab001PfoctfnLvVAs7x` (quyết định `que_2a611f6d5001nRximPDGAGIE90`) + đọc trực tiếp
`reports/s-80574fa52156-eccfa4544621/P9-UAT-direct-execution-evidence.md` §1b (dòng 41-59) và §4 (dòng 81-98).

### 16.1 Exclusion đã ghi vào suite — rev 66 → **rev 67**

- `test` op:write (expected_revision 66) đặt `status: "excluded"` + `excluded_reason` cho **60 coverage_items** thuộc
  **56 case** Python-seam trong 13 feature người dùng liệt kê: F-106, F-107, F-109, F-111, F-112, F-115, F-116, F-117,
  F-118, F-119, F-120, F-125, F-126.
- **Bổ sung sau xác nhận dispatcher (`msg_2a6546b06001fBhfo6saOJuTix`)**: 6 coverage item seam còn lại được user duyệt
  bao gồm → ghi thêm `status: "excluded"` (rev 67 → **rev 68**; `excluded_reason` thêm "dispatcher-confirmed
  msg_2a6546b06001fBhfo6saOJuTix"): F-108.negative.1 (P9-F108-UAT-B1), F-113.negative.1 + F-113.state.1
  (P9-F113-UAT-U1/U2), F-127.negative.1 + F-127.rule.1 + F-127.permission.1 (P9-F127-UAT-U1/B1/U2).
  → **Tổng cuối: 66 coverage_items / 62 case (11 Critical + 51 Major/Normal)**. Dispatcher cũng xác nhận **11 Critical
  là đúng** (F-117 có J1 + B1).
- `excluded_reason` (mỗi item): *"User exclusion_approved (que_2a611f6d5001nRximPDGAGIE90): Python-seam UAT case; technical
  oracle receipt run_call_00_fhwEhnO63YtoiyST7oL90217 (186 passed) + battery receipts; governed from-source lineage pending
  engine fix."*
- Phân bổ: **11 Critical + 45 Major/Normal case**. Quan hệ item↔case: 60 item / 56 case (F-107-J1, F-116-U1, F-117-M1,
  F-118-J1 mỗi case claim 2 item).
- Đã kiểm chứng: grep `"status": "excluded"` trong `docs/intel/_tests/suite.json` = **66**; `"revision": 68`.
  `test` op:write lần 2 trả coverage line: `117/117 items have a case (open: 0, of which Critical/Major: 0; excluded
  pending approval: 0; orphan ci: labels: 8)`. Test-manager không ghi được `exclusion_approved` (contract của tool);
  66 item đã `status: excluded`; engine báo 0 item đang chờ duyệt.
- Không start environment, không re-run, không gọi `uat-reconcile` (policy-denied cho test-manager).

### 16.2 Reconcile overrides đã chuẩn bị

- File: **`docs/intel/_work/test-manager/p9-uat-reconcile-overrides.md`** — bảng feature → case (tc_id) → Critical →
  coverage item đã excluded → nguồn oracle (receipt 186 passed + battery), cộng phần "chưa đưa vào override".
- Seat chạy: `software-project-manager` / dispatcher — truyền bảng này vào `ai-kit sdlc uat-reconcile --features
  F-105..F-127 --overrides … --persist-overrides-only` (shape tham số do verb quyết định; test-manager không đọc được vì
  policy-deny).

### 16.3 Điểm dispatcher đã xác nhận (`msg_2a6546b06001fBhfo6saOJuTix`)

- **ĐÃ XÁC NHẬN**: 6 coverage item oracle/seam ngoài 13 feature được liệt kê nằm trong diện user duyệt → đã ghi
  `excluded` (rev 68): F-108.negative.1, F-113.negative.1, F-113.state.1, F-127.negative.1, F-127.rule.1,
  F-127.permission.1.
- **ĐÃ XÁC NHẬN**: số Critical trong diện exclusion = **11** (F-117 có J1 + B1); "10" trước đó là miscount.
- Reconcile `--overrides --persist-overrides-only` đang được dispatcher route sang seat `software-project-manager`,
  kèm file overrides này + 6 item bổ sung.

### 16.4 F-121 seed + visual (dispatcher-reported; đã đọc §1b dòng 59)

- Seed trực tiếp DB scratch: story ST-01 → scenario SC-01 → case TC-UI-01, link suite "Bo mot (sua 2)"; chọn project
  proj-p9-a → Test Explorer 1/1 (case TC-UI-01 uat High UNBOUND), "Bộ test" + nút Run Suite + nhóm thêm test case bằng
  bàn phím (2 combobox).
- Click case → form ISO 29119 populate đầy đủ (Case ID/Objective/type/priority/binding/review flag/test data/last
  run/assertion empty-state).
- **Contrast nút chính 5.47:1 (WCAG AA ≥4.5:1)**; layout sạch, không overflow/scrollbar; a11y tree đủ landmark; **0 console
  error**. Screenshot observations: `3ccfc4a8-1bd0-424c-88bf-ef3d44fd93a0` (populated list),
  `c1cd851d-e1de-4d14-bbbc-4b50cc76da69` (form).
- **Còn nợ F-121**: focus-walk từng control (số hoá), drag-and-drop reorder (AC-28..AC-30 sâu), ARIA name từng control,
  persistence sau refetch.
- Lưu ý: seed trực tiếp DB + browser check là **dispatcher-reported**, không phải governed campaign → không phải release
  evidence.

### 16.5 Open-item cập nhật (sau 16.1–16.4)

1. ~~`exclusion_approved` cho AC seam~~ — **đã ghi 66 item / 62 case excluded** (13 feature + 6 item bổ sung, rev 68);
   dispatcher đã xác nhận cả 6 item và 11 Critical (F-117-B1) — **đóng**.
2. `uat-reconcile` backflow: overrides đã chuẩn bị tại `docs/intel/_work/test-manager/p9-uat-reconcile-overrides.md`; seat
   `software-project-manager`/dispatcher chạy `--overrides … --persist-overrides-only` (test-manager policy-denied).
3. F-121: seed + visual **xong một phần** (dispatcher-reported: Test Explorer populated, form ISO 29119, contrast 5.47:1,
   0 console error) — **còn nợ**: focus-walk từng control, drag-and-drop reorder, ARIA name từng control, persistence sau
   refetch; vẫn không phải governed lineage.
4. Duplicate-attempt noise P9-F123-UAT-P1 trong stamped history (error 01:58Z → skip 02:10Z).
5. Engine fix (http tool + headers/body + chu trình port 2 process) — chờ; catalog from-source đã validate
   (`p9-uat-scratch (web, from-source)`, commit `f707250c8`) nhưng residual chưa start-ready chức năng (§15).
6. From-source governed re-run cho các case API còn lại sau engine fix (21 Critical + 81 remaining) → stamped lineage →
   báo dispatcher để reconcile lại.
7. **Release-readiness: KHÔNG đủ điều kiện release** — chưa có stamped lineage từ governed campaign; exclusion + technical
   oracle + dispatcher-reported không thay được governed lineage cho phần API.

## 17. Hai blocker từ reconcile #2 (routing `LANE-1798087175631-0cd7`) — 2026-12-24

### 17.1 `GOVERNED_LINEAGE_PENDING` — trạng thái chính xác

- reconcile #2 đã persist **62-case exclusion overrides** tại `docs/intel/_tests/_overrides/` (`by: "user"`); suite **rev 68**.
- **40 case P9 không-excluded** (10 feature) chưa có governed from-source lineage; `_results/suite.json` vẫn trỏ run
  `agent-d507c497-8305-4182-955e-d03576ce4960` (external/unverified). **Tất cả 23 feature vẫn pending /
  journey_ready:blocked.**
- Danh sách 40 case (**11 Critical + 29 Major/Normal**):

| Feature | Case (tc_id) — Critical in đậm | Số | Ghi chú |
|---|---|---|---|
| F-105 | **P9-F105-UAT-P1**, J1, S1, B1 | 4 | 1C + 3M |
| F-108 | **P9-F108-UAT-J1**, U1, P1, I1 | 4 | 1C + 3M (B1 đã excluded rev 68) |
| F-110 | **P9-F110-UAT-J1**, R1, N1, S1 | 4 | 1C + 3M |
| F-113 | **P9-F113-UAT-J1**, B1 | 2 | 1C + 1M (U1/U2 đã excluded) |
| F-114 | **P9-F114-UAT-J1**, U1, U2, U3 | 4 | 1C + 3M |
| F-121 | **P9-F121-UAT-J1**, J2, J3, U1, U2, B1, A1 | 7 | 1C + 6M (UI; fixture seed dispatcher, xem §17.3) |
| F-122 | **P9-F122-UAT-G1**, **P9-F122-UAT-P1**, J1, U1, B1, I1 | 6 | 2C + 4M |
| F-123 | **P9-F123-UAT-R1**, **P9-F123-UAT-P1**, J1, N1, F1 | 5 | 2C + 3M |
| F-124 | P9-F124-UAT-R1, J1, B1 | 3 | 0C + 3M |
| F-127 | **P9-F127-UAT-J1** | 1 | 1C (U1/B1/U2 đã excluded) |
| ^Tổng | | **40** | **11 Critical + 29 Major/Normal** |

- **Không** start environment, **không** re-run, **không** gọi reconcile (đúng quyết định "Chờ engine fix").
- Đối chiếu suite: 102 case P9 = 62 excluded (66 coverage item) + 40 non-excluded; 22 Critical P9 = 11 excluded + 11
  non-excluded; 80 Major/Normal = 51 excluded + 29 non-excluded.

### 17.2 Kế hoạch from-source campaign — ready-to-fire khi engine fix

1. **Điều kiện bắt buộc (kiểm trước khi fire)**: engine fix đã landed — (a) governed runner có `http` tool +
   `http_response` check mang được headers/body; (b) chu trình port 2 process được xử lý (cho phép `{{port:<id>}}` của
   process khai sau trong env/args, hoặc khóa pin port cố định, hoặc inject mọi port đã cấp vào env mọi process).
2. **Catalog**: `docs/intel/_tests/environments.json` (commit `f707250c8`, workspace owner ghi, test-manager chỉ
   đọc/validate) đang validate thành `p9-uat-scratch (web, from-source)`. **Trước khi start** phải xử lý residual đã ghi
   §15: `ui` (khai trước) dùng literal `VITE_QA_ORCH_PORT "8791"` trong khi orchestrator nghe `{{port:orchestrator}}` —
   nếu engine fix cho phép forward ref / pin port thì cập nhật catalog trước rồi validate lại.
3. **Dọn port**: dừng PIDs scratch 19976 (orchestrator 8791) và 13120 (vite 1420) nếu còn giữ port (verify seat); kiểm
   `test-environment list` lại.
4. **Đăng ký + start**: `test-environment list` → `op:"start"` (hoặc `op:"derive"` isolation per-runner) cho
   `p9-uat-scratch`.
5. **Probe machine-executor**: 1 case probe tạm `http_response GET http://127.0.0.1:{{port:orchestrator}}/healthz 200`
   qua `test-campaign` trên target from-source; nếu vẫn lỗi thiếu `http` tool / không chạy server-side → **DỪNG**, ghi
   nguyên văn lỗi làm bằng chứng engine fix.
6. **Governed campaign**: `test-campaign` trên **40 tc_id** — đợt 1: **11 Critical trước** (F-105 P1, F-108 J1, F-110 J1,
   F-113 J1, F-114 J1, F-121 J1, F-122 G1/P1, F-123 R1/P1, F-127 J1), đợt 2: 29 Major/Normal. Với 6 case UI F-121 (J2,
   J3, U1, U2, B1, A1): cần fixture (story ST-01 → scenario SC-01 → case TC-UI-01, link suite) trong DB của env
   from-source — seed qua engine hoặc bước setup trước khi chạy; nếu không seed được thì ghi skip có lý do.
7. **Sau khi có stamped results**: báo ngược dispatcher (stamped pass/fail/error/skip + run_id + session_id) → dispatcher
   chạy `ai-kit sdlc uat-reconcile --features F-105..F-127` (test-manager policy-denied) để cấp verified lineage.
8. **Chưa fire bây giờ** — chỉ ghi kế hoạch; mọi bước trên chờ engine fix.

### 17.3 `F121_VISUAL_PROOF_OPEN` — bảng bằng chứng AC-26..AC-32

Nguồn dispatcher: `reports/s-80574fa52156-eccfa4544621/P9-UAT-direct-execution-evidence.md` §1b (dòng 59) — đã đọc trực
tiếp; seed DB scratch ST-01 → SC-01 → TC-UI-01, link suite "Bo mot (sua 2)"; Test Explorer 1/1; form ISO 29119 populate;
contrast nút chính 5.47:1 (WCAG AA); 0 console error; screenshots `3ccfc4a8-1bd0-424c-88bf-ef3d44fd93a0` (list) và
`c1cd851d-e1de-4d14-bbbc-4b50cc76da69` (form). AC theo `docs/modules/M-020-workbench-ux/_features/F-121-suite-assertion-ui/feature-brief.md`.

| AC | Yêu cầu (tóm tắt) | Bằng chứng dispatcher | Trạng thái |
|---|---|---|---|
| AC-26 | Node "Bộ test" liệt kê suite của project (tên + số case), mở suite thấy case theo `order_no`; dự án không suite → rỗng + hướng dẫn; lỗi → `StateView` + "Thử lại" | Test Explorer 1/1: suite "Bo mot (sua 2)" + case TC-UI-01 (uat High UNBOUND) hiển thị; suite hiện số case ("1 bộ test", "2 case"); GET suite detail `order_no:1/2`, DB `suite_cases` order_no 1/2 | **PARTIAL — dispatcher** (populated listing + số case + `order_no` đã có; còn OPEN: dự án không suite → empty state + hướng dẫn, error StateView + "Thử lại") |
| AC-27 | Kéo-thả case vào suite (hoặc control bàn phím "Thêm vào bộ test") → `POST /suites/{id}/cases`; 4xx/5xx: case không xuất hiện + lỗi + thử lại | Đường bàn phím tương đương (F-073 AC-23): combobox "Thêm test case vào bộ test bằng bàn phím" chọn suite "Bo mot (sua 2)" + "TC-UI-02 — Gui form dang nhap" → "Thêm vào bộ test" → suite "2 case" (obs `6f66a9f2`); DB `suite_cases` TC-p9-ui-1 order_no=1, TC-p9-ui-2 order_no=2; reload giữ nguyên (obs `b868f475`, `77ef0806`) | **ĐÓNG — dispatcher** (deep-visual §1b dòng 62-63; nhánh 4xx/5xx + nút thử lại không có trong browser evidence — dựa vào component oracle 140 node UI tests, dispatcher-reported; thao tác kéo-thả vật lý không thực hiện, đi đường bàn phím theo AC) |
| AC-28 | "Run Suite" → `POST /suites/{id}/run`; nút disable/đang chạy (không gửi trùng); mở đúng campaign ở Runs; suite rỗng disable; lỗi + thử lại | Click "Run Suite" (obs `c0ed76a9`) → campaign `CMP-0a3a4a6c…` (designed, `campaign_cases` = TC-p9-ui-1 + TC-p9-ui-2); UI điều hướng sang "Lượt chạy" (empty-state đúng vì campaign "designed" chưa có run) | **ĐÓNG — dispatcher** (deep-visual §1b dòng 64; nhánh disable/đang chạy, suite rỗng disable, lỗi + thử lại dựa vào component oracle 140 node UI tests, dispatcher-reported) |
| AC-29 | Badge assertion theo kind + số lượng từ `payload_json.assertions` (gồm kind mới F-109); không assertion → "Chưa có assertion"; đổi theo case chọn | Empty-state "Assertion: Chưa có assertion" (payload `{}`, obs `9dc01bd8`); sau seed `payload_json.assertions` = visible×2 + status_code×1 → badge "Hiển thị ×2" + "status_code ×1" (kind mới fallback raw name, obs `3a3a93f6`) | **ĐÓNG — dispatcher** (deep-visual §1b dòng 65) |
| AC-30 | Mục "Gợi ý model" gọi `GET /models/recommendations`, render câu gợi ý + lý do; rỗng; lỗi/401 + "Thử lại" | "Cấu hình" → "Gợi ý model" (obs `5c0ceda0`): heading + mô tả + nút "Tải lại" + empty-state "Chưa có gợi ý model nào — dịch vụ cần thêm lần gọi thật để đủ ngưỡng đề xuất." — khớp backend 200 `{suggestions:[], thresholds:{min_calls:20,…}}` | **ĐÓNG — dispatcher** (deep-visual §1b dòng 66; nhánh render gợi ý có dữ liệu + lỗi/401 + "Thử lại" dựa vào component oracle, dispatcher-reported) |
| AC-31 | Bấm duyệt gợi ý → `PUT /models/bindings` kèm `if_revision`; thành công báo cập nhật + làm mới; 409/422 báo lỗi, không hiện đã áp dụng | — | **VẪN MỞ — phụ thuộc dữ liệu** (deep-visual §1b dòng 67: backend cần ≥20 lần gọi thật — `min_calls:20` — để sinh gợi ý; không có gợi ý để duyệt. Không phải lỗi UI) |
| AC-32 | `StateView` cho loading/empty/error; control từ `src/ui`; không literal màu; node Bộ test, kéo-thả, Gợi ý model bàn phím được; nhãn tiếng Việt | Contrast nút chính 5.47:1 (WCAG AA); layout không overflow; a11y tree đủ landmark; 0 console error; nhãn tiếng Việt đầy đủ ("Thêm test case vào bộ test bằng bàn phím", "kéo để thêm sang bộ test khác", "Run Suite", "Gợi ý model", "Chưa có assertion"); tab-list Workspace; dialog Cấu hình 9 mục; combobox "reasoning.override" + textbox "reasoning.calibrated"; focus-walk qua tab-list + button/combobox focus-able (obs `8c06062f…`, `02eda5d3…`) | **ĐÓNG phần ARIA/keyboard — dispatcher** (deep-visual §1b dòng 68-69). **Watch-item CORS**: 1 fetch `GET /reasoning/status` (origin `http://localhost:1420` → `http://127.0.0.1:8791`) bị CORS block khi mở dialog Cấu hình lần đầu, KHÔNG tái diễn; server-side CORS xác minh đúng mọi kịch bản — ghi watch, không chặn. `StateView`/`src/ui`/không literal màu dựa vào component oracle 140 node UI tests, dispatcher-reported |

- **Còn nợ F-121**: chỉ còn **AC-31** (phụ thuộc dữ liệu: cần ≥20 lần gọi thật để sinh gợi ý) + **AC-26** phần empty
  state/error StateView + retry (chưa có browser evidence); watch-item CORS transient (không tái diễn). Focus-walk và
  persistence-after-refetch đã phủ (deep-visual §1b dòng 61-69). Thao tác kéo-thả vật lý không thực hiện — AC-27 đi
  đường bàn phím tương đương theo F-073 AC-23.
- **6 case UI F-121** (P9-F121-UAT-J2, J3, U1, U2, B1, A1 — trước blocked-on-fixture): fixture seed đã có trong DB
  scratch (dispatcher: ST-01 → SC-01 → TC-UI-01/TC-UI-02); vẫn **chưa có governed stamped result** — chạy trong
  from-source campaign sau engine fix (§17.2).
- Bằng chứng dispatcher ở bảng trên là browser check trực tiếp (deep-visual §1b), **không phải governed lineage** →
  không thay thế stamped result cho release.

### 17.4 Open-item list (cập nhật §17)

1. `GOVERNED_LINEAGE_PENDING`: 40 case non-excluded (11 Critical + 29 Major/Normal) — **đã được người dùng waive ngày
   2026-12-24 (xem §18.5)**; kế hoạch from-source re-run §17.2 giữ lại làm điều kiện tái-kích-hoạt sau engine fix.
   `_results/suite.json` vẫn trỏ run external/unverified; 23 feature pending.
   Tài liệu bàn giao release-blocker cho đội build (dispatcher tạo):
   `reports/s-80574fa52156-eccfa4544621/P9-engine-gap-handoff.md` — 3 gap (thiếu tool `http`, `http_response` strip
   headers/body, chu trình port 2 process) kèm bằng chứng nguyên văn + commit ref + đề nghị fix + bảng 40 case bị chặn.
2. `F121_VISUAL_PROOF_OPEN`: deep-visual dispatcher hoàn tất — AC-27, AC-28, AC-29, AC-30 ĐÓNG; AC-32 ĐÓNG phần
   ARIA/keyboard (watch-item CORS transient `GET /reasoning/status` lần đầu, không tái diễn); AC-26 PARTIAL (còn empty
   state + error StateView/retry); AC-31 VẪN MỞ do phụ thuộc dữ liệu (cần ≥20 lần gọi thật để sinh gợi ý); focus-walk
   + persistence-after-refetch đã phủ.
3. Reconcile #2 overrides: `docs/intel/_tests/_overrides/` (by "user") — không do test-manager ghi; 62 case excluded.
4. **Release-readiness: KHÔNG đủ điều kiện release.**

## 18. Đóng exclusion review — technical oracle đầy đủ 234 passed (2026-12-24)

**Nguồn:** dispatcher `msg_2a6aa3cde001H47s2pNpmowTRs` (user instruction "những cái đang exclude, xử lý luôn") +
evidence report §7 (dòng 141-164) — đã đọc trực tiếp.

### 18.1 Receipt dứt điểm

- **`run_call_00_lL5i4Hv6kO6a6A1ZllI49136` — 234 passed / 0 failed** (28 file pytest, 32.5s), phủ toàn bộ 16 feature có
  case seam (gồm 7 file không có trong run 186 trước: `test_m032_suite_entity_api`, `test_m032_assertion_library`,
  `test_model_bindings`, `test_pricing_catalog`, `test_f047_optimizer`, `test_f047_evidence_v2`, `test_eval_harness`).
- Receipt trước `run_call_00_fhwEhnO63YtoiyST7oL90217` (186 passed / 21 file) là subset; **234-pass là bằng chứng dứt
  điểm** cho 62 exclusion.
- Dispatcher-reported — test-manager không tự chạy pytest (đọc trực tiếp §7 dòng 141-164).

### 18.2 Mapping feature → test file (từ §7)

| Feature | Case excluded (Major/Normal) | Test file (passed) |
|---|---|---|
| F-106 | 3 | test_memory_migration_v9 (5) + test_migration_ladder_projects (5) |
| F-107 | 3 | test_agent_runtime_contracts (4) + test_generator_coverage (6) |
| F-108 | 1 | test_m032_suite_entity_api (6) |
| F-109 | 2 | test_m032_assertion_library (6) + test_generator_case_schema (7) + test_generator_canonical (7) + test_generator_api_test (5) |
| F-111 | 3 | test_campaign_report (5) + test_campaign_evidence_root_binding (6) + test_evidence_store (11) |
| F-112 | 5 | test_role_catalog (5) + test_role_readiness (1) + test_llm_factory (11) + test_model_bindings (10) |
| F-113 | 2 | test_model_bindings (10) + test_pricing_catalog (7) |
| F-115 | 3 | test_f046_analyzer (7) + test_reasoning_signals (12) |
| F-116 | 3 | test_f047_optimizer (5) + test_f047_evidence_v2 (8) |
| F-117 | 3 | test_f052_campaign_lifecycle (21) + test_orchestrator_resume (8) |
| F-118 | 3 | test_evidence_store (11) + test_campaign_report (5) |
| F-119 | 5 | test_self_healing (14) + test_healing_patch_persistence (15) |
| F-120 | 4 | test_llm_factory (11) + test_role_catalog (5) |
| F-125 | 4 | test_role_catalog (5) + test_model_bindings (10) |
| F-126 | 4 | test_usage_ledger (26) + test_work_scorecard (5) |
| F-127 | 3 | test_eval_harness (6) |

- Cột "Case excluded" của §7 đếm case Major/Normal (tổng 51); cộng **11 case Critical excluded** (F-106 J1, F-107 J1,
  F-109 J1, F-111 J1, F-112 J1, F-115 J1, F-117 J1 + B1, F-119 J1, F-120 J1, F-126 J1) = **62 case** — ứng với
  **66 coverage item** excluded (suite rev 68). Kiểm: 51 + 11 = 62.
- 16 feature = 13 feature chính + F-108 (B1), F-113 (U1/U2), F-127 (U1/B1/U2).

### 18.3 Kết luận xử lý exclusion

- **Không case exclude nào trả lại được cho web-runner**: cả 62 case là Python seam, **không có HTTP route** — governed
  runner web không thực thi được kể cả sau engine fix. Tất cả giữ `excluded` (suite rev 68; 66 coverage item) với lý do
  đúng + bằng chứng oracle xanh trọn vẹn (receipt 234-pass + map §18.2 / report §7).
- 40 case non-excluded là HTTP/UI — chờ engine fix để chạy governed có lineage (§17.2).
- **Suite `excluded_reason` vẫn dẫn receipt 186** (`run_call_00_fhwEhnO63YtoiyST7oL90217`) — **không sửa** vì theo
  contract của tool, đổi `excluded_reason` sẽ xoá approval đã ghi; receipt 234 + map ghi tại §18/§7 và trong overrides
  file (đã cập nhật citation).
- **Release-readiness: KHÔNG đủ điều kiện release.**

### 18.4 Open-item list (cập nhật sau §18)

1. `GOVERNED_LINEAGE_PENDING`: 40 case non-excluded (11 Critical + 29 Major/Normal) — **đã được người dùng waive ngày
   2026-12-24** → xem §18.5; kế hoạch tái-kích-hoạt + from-source run §17.2.
2. `F121_VISUAL_PROOF_OPEN`: deep-visual dispatcher hoàn tất (§17.3) — AC-27/28/29/30 ĐÓNG; AC-32 ĐÓNG phần
   ARIA/keyboard (watch-item CORS transient `GET /reasoning/status` lần đầu); AC-26 PARTIAL (empty state + error
   StateView/retry); AC-31 VẪN MỞ do phụ thuộc dữ liệu (≥20 lần gọi thật để sinh gợi ý); focus-walk + persistence
   đã phủ.
3. Exclusion review: **ĐÓNG** — 62 case giữ `excluded`, oracle **234 passed** (receipt
   `run_call_00_lL5i4Hv6kO6a6A1ZllI49136`), map feature→test file §18.2/§7; không case nào trả lại execution scope.
4. Reconcile #2 overrides: `docs/intel/_tests/_overrides/` (by "user", 16 file); overrides file test-manager đã cập nhật
   citation receipt 234.
5. Waive 40 case non-excluded: xem §18.5.
6. **Release-readiness: ĐỦ ĐIỀU KIỆN KẾT LUẬN RELEASE (conditional go — rủi ro được người dùng chấp nhận)** — xem §18.5.4.

### 18.5 Quyết định người dùng (2026-12-24): waive 40 case non-excluded vì engine gap

**Nguồn:** dispatcher `msg_2a72451150011wW4SQwVhaOee7` (quyết định người dùng 2026-12-24) — user chấp nhận rủi ro và
bỏ qua 40 case non-excluded thay vì chờ engine fix (3 gap: thiếu tool `http` · `http_response` strip headers/body ·
chu trình port 2 process; handoff `reports/s-80574fa52156-eccfa4544621/P9-engine-gap-handoff.md`).

#### 18.5.1 Đã thực hiện (test-manager, qua `test` op:write — expected_revision 68 → **current_revision 69**)

- 43 coverage item còn `open` (ứng với 40 case non-excluded) được ghi `status: "excluded"` với `excluded_reason`:
  *"waived 2026-12-24 — engine gap (governed runner thiếu tool http / http_response strip headers-body / 2-process port
  cycle); xem P9-engine-gap-handoff.md; TÁI-KÍCH-HOẠT sau khi engine fix"*.
- Kiểm chứng: grep `"status": "excluded"` = **109** (66 seam + 43 waived); `"status": "open"` = **8** (chỉ còn 8 item
  legacy M-002/M-020); `"revision": 69`; coverage line `117/117 items have a case (open: 0; excluded pending approval: 0;
  orphan ci: labels: 8)`.
- **Phân biệt rõ**: 62 case seam (66 item) = excluded vĩnh viễn (Python seam, không HTTP route, oracle 234-pass §18);
  40 case waived (43 item) = **excluded tạm thời, by:"user", re-includable** — không phải defect, là rủi ro được
  người dùng chấp nhận.

#### 18.5.2 Bảng tally cuối 102 case P9

| Feature | Waived cases (tc_id) | Critical | Major/Normal | Item waived |
|---|---|---|---|---|
| F-105 | **P9-F105-UAT-P1**, J1, S1, B1 | 1 | 3 | 5 |
| F-108 | **P9-F108-UAT-J1**, U1, P1, I1 | 1 | 3 | 4 (B1 seam đã excluded) |
| F-110 | **P9-F110-UAT-J1**, R1, N1, S1 | 1 | 3 | 5 |
| F-113 | **P9-F113-UAT-J1**, B1 | 1 | 1 | 2 (U1/U2 seam đã excluded) |
| F-114 | **P9-F114-UAT-J1**, U1, U2, U3 | 1 | 3 | 4 |
| F-121 | **P9-F121-UAT-J1**, J2, J3, U1, U2, B1, A1 | 1 | 6 | 8 |
| F-122 | **P9-F122-UAT-G1**, **P9-F122-UAT-P1**, J1, U1, B1, I1 | 2 | 4 | 6 |
| F-123 | **P9-F123-UAT-R1**, **P9-F123-UAT-P1**, J1, N1, F1 | 2 | 3 | 5 |
| F-124 | P9-F124-UAT-R1, J1, B1 | 0 | 3 | 3 |
| F-127 | **P9-F127-UAT-J1** | 1 | 0 | 1 (U1/B1/U2 seam đã excluded) |
| **Tổng waived** | **40 case** | **11** | **29** | **43** |

**Tổng cả P9 (102 case):** 62 excluded seam (11 Critical + 51 Major/Normal; §16–§18) + 40 excluded waived
(11 Critical + 29 Major/Normal) = **102/102 excluded** → **0 case P9 `not_run`/pending**. (25 case legacy M-002/M-020
ngoài phạm vi P9 giữ nguyên.)

#### 18.5.3 Rủi ro & điều kiện tái-kích-hoạt

- **Rủi ro chấp nhận (waived-by-user)**: 40 case HTTP/UI (gồm 6 case UI F-121) **chưa từng có governed stamped
  lineage** từ campaign from-source; coverage của chúng dựa trên dispatcher-reported browser/HTTP evidence (§1–§7
  evidence report) và component oracle 140 node UI tests, không phải stamped campaign lineage. 3 engine gap được ghi
  tại `P9-engine-gap-handoff.md`.
- **Điều kiện tái-kích-hoạt**: khi engine fix landed (http tool + `http_response` mang headers/body + phá chu trình
  port 2 process) → gỡ `excluded` cho 43 item waived (hoặc override mới) → chạy from-source governed campaign theo
  kế hoạch §17.2: **11 Critical trước** (F-105 P1, F-108 J1, F-110 J1, F-113 J1, F-114 J1, F-121 J1, F-122 G1/P1,
  F-123 R1/P1, F-127 J1), rồi 29 Major/Normal → stamped lineage → dispatcher `uat-reconcile`.
- F-121 còn nợ không thuộc engine gap: AC-31 (phụ thuộc dữ liệu ≥20 lần gọi thật để sinh gợi ý), AC-26 empty/error
  states, watch-item CORS transient `GET /reasoning/status` (§17.3).
- **Override files `docs/intel/_tests/_overrides/` cho 40 case waived**: hiện chỉ có 16 file của 62 seam (reconcile #2).
  Test-manager bị policy-deny `ai-kit uat-reconcile` và không ghi được `docs/intel/_tests/**` ngoài `suite.json` →
  cần seat `software-project-manager`/dispatcher chạy `ai-kit sdlc uat-reconcile --features F-105..F-127 --overrides …
  --persist-overrides-only` để persist override `by:"user"` cho 40 case và đưa reconcile về sạch (không còn pending /
  not_run).

#### 18.5.4 Kết luận release-readiness (cập nhật 2026-12-24)

- **ĐỦ ĐIỀU KIỆN KẾT LUẬN RELEASE (conditional go — rủi ro được người dùng chấp nhận)**: 102/102 case P9 đã có kết
  luận — 62 excluded seam kèm technical oracle **234 passed / 0 failed**; 40 case waived-by-user (re-includable) kèm
  handoff engine-gap; **0 product defect** ghi nhận; không còn case P9 `not_run`.
- Residual risk phải nêu trong release note: (1) không có stamped lineage từ governed from-source campaign cho bất kỳ
  case P9 nào; (2) 40 case waived chưa được kiểm bằng governed runner (rủi ro do người dùng chấp nhận); (3) F-121
  AC-31 data-dependent + AC-26 phần empty/error + CORS watch-item; (4) override files cho 40 waived cần reconcile verb
  của seat khác persist.
- Điều kiện giữ nguyên: engine fix landed → tái-kích-hoạt 40 case theo §18.5.3.
