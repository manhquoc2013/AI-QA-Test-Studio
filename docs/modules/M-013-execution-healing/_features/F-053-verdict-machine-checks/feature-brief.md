---
id: F-053
name: Verdict & Machine-Certified Checks
slug: verdict-machine-checks
module-id: M-013
status: proposed
classification: local
priority: high
created: 2026-12-08T12:20:39Z
last-updated: 2026-12-09T10:21:03Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/campaigns/verdict.py
  - crates/qa-runner-mcp/src/main.rs
  - services/agent-orchestrator/tests/test/test_f053_verdict_rules.py
  - crates/qa-runner-mcp/tests/checks_http_response.rs
---
# Feature: Verdict & Machine-Certified Checks

## Description

**Verdict** là phán quyết của máy về một case hoặc cả campaign, trong bộ từ vựng đóng `PASS`, `FAIL`,
`BLOCKED`, `INDETERMINATE`, `UNKNOWN`. `derive_verdict` áp **7 luật theo đúng thứ tự** — thứ tự chính
là hợp đồng: chính sách chặn (`policy_blocked`) là `BLOCKED` chứ không phải `FAIL` (sản phẩm không bị
kết tội), run timeout là `INDETERMINATE`, output không parse được là `UNKNOWN` (exit code không phải
sự thật của sản phẩm), và **chỉ-skip không phải PASS**. `aggregate_verdict` tổng hợp theo thứ tự ưu
tiên cố định.

**Machine check** là phần chứng nhận không thể ngụy biện bằng văn xuôi: client gửi `checks[]` trong
`run_tests`; `qa-runner-mcp` tự mở HTTP tới endpoint, so `expected_status` và các JSON Pointer trên
body, rồi trả `check_results[]` với `source: "machine"`. Không có model nào đọc kết quả này để "đánh
giá lại".

## Business Intent

Verdict phải là thứ kiểm toán được: cùng input ⇒ cùng kết luận, và mỗi kết luận chỉ ra *vì sao*
(`BLOCKED` khác `FAIL` khác `INDETERMINATE`). Check do máy chứng nhận bịt lỗ "test xanh nhưng endpoint
hỏng" — điều một script chỉ `echo "ok"` không bắt được. Tách verdict khỏi `exit_code` là điều kiện để
một campaign có kết luận trung thực thay vì kết luận theo mã trả về của tiến trình.

## Flow Summary

Main: `run_tests(command, args, checks?)` → spawn tiến trình → chờ kết thúc (giữ timeout + kill cây
tiến trình) → với mỗi check: parse URL ⇒ kiểm loopback ⇒ `TcpStream` (connect + read ≤ 10 s) ⇒ gửi
`METHOD path HTTP/1.1` + `Host` + `Connection: close` ⇒ đọc tới EOF ⇒ parse status line + body
(`Content-Length`) ⇒ so status + JSON Pointer ⇒ entry `{index, kind, source:"machine", status, detail,
observed_status?}` → `content.check_results`; sau đó `derive_verdict` + `aggregate_verdict` tính verdict
cho case và campaign.

Alternate: không gửi `checks` ⇒ **không** có `check_results`, hình dạng response cũ giữ nguyên.

Error: `checks` sai hình dạng ⇒ `-32602`; `https://` ⇒ `UNSUPPORTED` (TLS không có trong runner
zero-dep); host không loopback ⇒ `UNSUPPORTED` nêu `QA_CHECKS_ALLOW_REMOTE=1`; connect/read lỗi ⇒
`ERROR` (không phải `FAIL` — chưa quan sát được sản phẩm).

## Acceptance Criteria

Dãy id giữ nguyên từ nguồn M-008 (module-brief trên nhánh `ai-studio/session/ses_dab92c942ffe0LsEeSV1agQ3QF/session`,
commit `2924a5a08`, `4a4885640`); nội dung viết lại theo định dạng tiêu chí của M-013.

- AC-36 (Must): Given `derive_verdict`, when áp 7 luật đúng thứ tự, then `policy_blocked→BLOCKED`,
  `timed_out→INDETERMINATE`, `passed|failed is None→UNKNOWN`, `failed>0 ∨ exit_code∉{0,None}→FAIL`,
  `passed==0 ∧ skipped>0→INDETERMINATE`, `exit_code==0 ∧ passed>0→PASS`, còn lại→`UNKNOWN`. Nguồn:
  M-008 AC-36; spec §11.
- AC-37 (Must): Given `aggregate_verdict(verdicts, missing_required)`, when tổng hợp, then FAIL >
  BLOCKED/`missing_required>0` > INDETERMINATE/UNKNOWN > PASS; danh sách rỗng ⇒ UNKNOWN. Nguồn: M-008
  AC-37; spec §11.
- AC-38 (Must): Given `run_tests` có `checks`, when tiến trình kết thúc, then `content.check_results[]`
  gồm `index`, `kind`, `source:"machine"`, `status`, `detail`, `observed_status` (vắng khi không quan
  sát); không gửi `checks` ⇒ response giữ nguyên hình dạng cũ; sai hình dạng ⇒ `-32602`. Nguồn: M-008
  AC-38; spec §6, §11.
- AC-39 (Must): Given check `http_response`, when response khớp `expected_status` và mọi JSON Pointer
  (RFC 6901, `~0`/`~1`, index mảng) bằng `==` trên `JsonValue`, then `PASS`; lệch status, pointer không
  resolve hoặc sai kiểu ⇒ `FAIL` kèm `detail` nêu pointer; không theo redirect. Nguồn: M-008 AC-39;
  spec §6.
- AC-40 (Must): Given `https://` hoặc host không loopback (khi chưa đặt `QA_CHECKS_ALLOW_REMOTE=1`),
  when đánh giá, then `UNSUPPORTED` (không phải FAIL), `detail` nói rõ TLS không có trong runner
  zero-dep / nêu tên biến môi trường mở rộng; không gửi header ngoài `Host`/`Connection`, không log
  query string. Nguồn: M-008 AC-40; spec §7.1, §11.
- AC-41 (Must): Given hai bộ test `services/agent-orchestrator/tests/test_campaign_verdict.py` và
  `crates/qa-runner-mcp/tests/checks_http_response.rs`, when chạy, then pass toàn bộ;
  `crates/qa-runner-mcp/tests/tools_contract.rs` không bị sửa và vẫn xanh. Nguồn: M-008 AC-41;
  [derived: oracle thực thi].

## In Scope

- `services/agent-orchestrator/app/campaigns/verdict.py` (mới): `derive_verdict`, `aggregate_verdict`.
- `crates/qa-core-py/contracts/ipc.schema.json`: thêm tham số `checks` (additive) cho `run_tests`.
- `crates/qa-runner-mcp/src/main.rs`: đánh giá `checks` loại `http_response`, trả `check_results`.
- `crates/qa-runner-mcp/tests/checks_http_response.rs` (mới): spawn binary thật + `TcpListener`
  `127.0.0.1:0` trả JSON cố định — PASS (status + pointer), FAIL (pointer sai), PASS (chỉ status),
  UNSUPPORTED (`https://`, host ngoài loopback), vắng `check_results` khi không gửi `checks`,
  `-32602` khi shape sai.

## Out of Scope

- Loại check ngoài `http_response` (vd. DB check, DOM check) — chỉ `http_response` trong phạm vi này.
- TLS/HTTPS, redirect, auth header, proxy — runner giữ zero external dependency.
- UI hiển thị verdict (M-007); heal (F-045) và phân nhãn (F-046).
- Sửa `tools_contract.rs` — nó là oracle hình dạng cũ, phải giữ nguyên.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Kỹ sư QA (người dùng) | owner | Gửi `checks` khi chạy, đọc verdict + `check_results` |
| `qa-runner-mcp` | execute | Chứng nhận check bằng máy; trả `source:"machine"` |
| `CampaignService` | write | Lưu `verdict` và `check_results_json` lên `execution_runs` |
| Model/LLM | none | **Không** tham gia phán verdict, không "đánh giá lại" `check_results` |

## Entities

| Thực thể | Khoá | Trường quyết định |
|---|---|---|
| `Verdict` | — | `PASS`, `FAIL`, `BLOCKED`, `INDETERMINATE`, `UNKNOWN` |
| `check` (request) | `index` | `kind`, `url`, `method`, `expected_status`, `json_pointers` |
| `check_result` | `index` | `kind`, `source`, `status`, `detail`, `observed_status` |
| `execution_runs` | `id` | `verdict`, `check_results_json` |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-4 | `policy_blocked` ⇒ BLOCKED (không phải FAIL); `timed_out` ⇒ INDETERMINATE | AC-36 | M-008 BR-4; spec §11 |
| BR-5 | `passed`/`failed` NULL ⇒ UNKNOWN — exit code không phải sự thật của sản phẩm | AC-36 | M-008 BR-5; spec §11 |
| BR-6 | `failed > 0` hoặc `exit_code ∉ {0, None}` ⇒ FAIL | AC-36 | M-008 BR-6; spec §11 |
| BR-7 | `passed == 0` và `skipped > 0` ⇒ INDETERMINATE — chỉ-skip không phải PASS | AC-36 | M-008 BR-7; spec §11 |
| BR-8 | Tổng hợp: FAIL > (BLOCKED ∨ `missing_required > 0`) > (INDETERMINATE ∨ UNKNOWN) > PASS; rỗng ⇒ UNKNOWN | AC-37 | M-008 BR-8; spec §11 |
| BR-9 | `check_results` chỉ xuất hiện khi client gửi `checks`; sai hình dạng ⇒ `-32602`; mỗi entry `source:"machine"` | AC-38 | M-008 BR-9; spec §6, §11 |
| BR-10 | Check chỉ loopback (`127.0.0.1`, `localhost`, `[::1]`) trừ khi `QA_CHECKS_ALLOW_REMOTE=1`; `https://` ⇒ UNSUPPORTED; không theo redirect, không header ngoài `Host`/`Connection`, không log query string | AC-39, AC-40 | M-008 BR-10; spec §7.1, §11 |

## Non-functional

- Runner `qa-runner-mcp` giữ **zero external dependency**; check chỉ dùng `std::net`.
- Mỗi check tối đa 10 s (connect + read), tối đa 5 MiB response.
- `detail` không chứa query string (tránh rò token) — chỉ method/host/path.
- `counts.stale`/`counts.missing` cần tập case thiết kế: `campaigns` chỉ lưu hash, nên
  `status(campaign_id, case_ids=...)` mới tính được; gọi không có `case_ids` ⇒ hai count = 0.

## Testing Strategy

`crates/qa-runner-mcp/tests/checks_http_response.rs` spawn binary thật với `TcpListener` 127.0.0.1:0:
PASS khi status + pointer khớp; FAIL khi pointer sai (kèm pointer trong `detail`); UNSUPPORTED cho
`https://` và host ngoài loopback; response không có `check_results` khi không gửi `checks`; `-32602`
khi shape sai. `tests/tools_contract.rs` giữ nguyên làm oracle hình dạng cũ.
`services/agent-orchestrator/tests/test_campaign_verdict.py` phủ 7 luật `derive_verdict` theo thứ tự
(bảng case cho từng nhánh, gồm tổ hợp `exit_code=0` + `failed>0`, skip-only, `policy_blocked`) và thứ
tự ưu tiên của `aggregate_verdict`. Negative control: chỉ-skip phải ra `INDETERMINATE`, không được PASS.
