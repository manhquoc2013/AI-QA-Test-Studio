---
id: F-104
name: "Residual & Readiness Hardening"
slug: residual-readiness-hardening
module-id: M-031
status: proposed
classification: local
priority: medium
created: "2026-12-19T02:57:00Z"
last-updated: "2026-12-21T06:00:00Z"
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - crates/qa-workspace-mcp/src/main.rs
  - crates/qa-workspace-mcp/tests/tools_contract.rs
  - services/agent-orchestrator/app/mcp/provision.py
  - services/agent-orchestrator/app/api/server.py
  - services/agent-orchestrator/app/llm/factory.py
  - services/agent-orchestrator/tests/test/test_provision_hash.py
  - services/agent-orchestrator/tests/test/test_healthz_provider_state.py
  - docs/modules/M-031-system-hardening/issues/RESIDUAL-hardening-status.md
---

# Feature: Residual & Readiness Hardening

## Description

F-104 đóng/đo các residual hardening còn mở và khoá bằng test hồi quy: (R-1) TOCTOU của `write_atomic` trong `crates/qa-workspace-mcp/src/main.rs` — giữ ràng buộc std-only + `#![forbid(unsafe_code)]`, khẳng định nhánh re-check trả lỗi typed `CHECKSUM_MISMATCH` khi target bị thay giữa chừng, file không corrupt, temp được dọn, test tất định bằng điểm cạnh tranh/đồng hồ tiêm, và ghi nhận residual ở trạng thái `accepted (narrowed + tested)`; (S-1) kiểm chứng provision `app/mcp/provision.py` pin `UV_SHA256`/`NODE_SHA256` và refuse trước khi giải nén/chạy khi digest lệch hoặc thiếu, xoá `.part`; (`/healthz`) kiểm chứng readiness báo `degraded` + `missing_roles` đúng khi provider bị xoá/disable, trở lại `ok` khi cấu hình lại; (M-019 R-I/R-J) đo và ghi trạng thái receipt/measurement còn thiếu; residual register của M-031 ghi trạng thái từng mục, còn H-10 ngoài scope tới khi người dùng duyệt.

## Business Intent

Các rủi ro kỹ thuật đã biết (TOCTOU ghi file, tải tool không kiểm hash, `/healthz` báo xanh sai khi provider mất, receipt UI/host chưa đo) nếu không có test hồi quy và trạng thái chính thức sẽ bị quên hoặc bị tuyên bố đóng thiếu bằng chứng. F-104 biến chúng thành hành vi được kiểm chứng (lỗi typed, refuse sớm, degraded đúng) và một bảng trạng thái trung thực để owner quyết định bước tiếp theo, không mở rộng scope sang H-10 khi chưa được duyệt.

## Flow Summary

- **Main:** `apply_patch` đọc target + hash → `write_atomic` ghi temp + fsync → re-check `expected_current` → rename; khi target đổi giữa chừng ⇒ `CHECKSUM_MISMATCH` typed, bytes writer kia nguyên vẹn, temp bị dọn. Provisioner tải archive uv/Node → so digest với `UV_SHA256`/`NODE_SHA256` → khớp mới giải nén/chạy và ghi stamp; lệch/thiếu pin ⇒ refuse typed trước extract/run + xoá `.part`. Provider bị xoá hoặc `enabled=false` ⇒ `LLMFactory.status()` báo role thiếu, `GET /healthz` trả `status: degraded`; bật lại ⇒ `ok`. Residual register ghi trạng thái R-1, S-1, `/healthz`, M-019 R-I/R-J, H-10 kèm evidence/owner/next action.
- **Alternate:** target không đổi ⇒ rename atomic như cũ (đọc thấy bản cũ hoặc bản mới trọn vẹn); digest khớp ⇒ cài bình thường, stamp chỉ hợp lệ khi pin/version khớp; provider còn lại hợp lệ nhưng thiếu một role ⇒ `degraded` với `missing_roles` chỉ role đó; không provider nào ⇒ `unconfigured` → `/healthz` vẫn `degraded`.
- **Error:** pin rỗng/sai định dạng hoặc digest lệch ⇒ provision refuse, 0 byte extract/execute, không còn file `.part`; mọi provider bị xoá/disable ⇒ `/healthz` không trả `ok`; residual chưa có receipt (R-I) hoặc thiếu host (R-J) ⇒ ghi trạng thái mở, không tuyên bố đóng; mọi thay đổi chạm H-10 ⇒ vi phạm out-of-scope (0 diff).

## Acceptance Criteria

- **AC-11 (Must):** Given `write_atomic` (`crates/qa-workspace-mcp/src/main.rs:1001-1099`) ghi temp + fsync + re-check target + rename, when target bị writer khác thay đổi giữa lúc patch được tính (đọc/hash) và lúc rename, then `apply_patch` trả lỗi typed `CHECKSUM_MISMATCH` (không OK, không panic), target giữ nguyên bytes của writer kia (không corrupt/trộn), temp file bị dọn (không còn file tạm); test tất định dùng điểm cạnh tranh/đồng hồ tiêm (không sleep flake) kích hoạt đúng nhánh re-check; khi target không đổi, then rename atomic như cũ. [nguồn: phu-luc-P8 §D F-104(1) "`write_atomic` khi file bị thay giữa chừng → lỗi typed, file không corrupt (test cạnh tranh/đồng hồ tiêm)"; docs/releases/v1.1.0.md:92-93; main.rs:996-1099]

- **AC-12 (Must):** Given R-1 là khe TOCTOU giữa re-check và rename, không đóng tuyệt đối được bằng API std-only dưới `#![forbid(unsafe_code)]` (cần OS file lock/openat), when hoàn tất F-104, then `qa-workspace-mcp` vẫn std-only (0 crate mới, giữ `#![forbid(unsafe_code)]`); residual register M-031 ghi R-1 trạng thái `accepted (narrowed + tested)` kèm lý do kỹ thuật, file:line code, test hồi quy, owner và next action (OS lock nếu sau này cho phép) — không tuyên bố đã đóng. [nguồn: phu-luc-P8 §D F-104 "residual register cập nhật trạng thái"; docs/releases/v1.1.0.md:92-93; main.rs:1081-1083] [derived: trạng thái `accepted` thay vì `closed` vì ràng buộc std-only + `forbid(unsafe_code)`]

- **AC-13 (Must):** Given `Provisioner` tải archive uv/Node (`UV_SHA256`, `NODE_SHA256` pin 64 hex) và stamp shortcut, when digest tải về khớp pin, then cài bình thường và stamp ghi đúng pin/version; when digest lệch hoặc pin rỗng/sai định dạng, then provision refuse bằng lỗi typed trước khi giải nén/chạy (0 byte extract/execute), xoá file `.part`; stamp shortcut (uv/node/python-tools/node-packages/chromium) chỉ hợp lệ khi dữ liệu khớp stamp; test offline `test_provision_hash.py` (hoặc mở rộng `test_provision_integrity.py`) phủ cả nhánh khớp và lệch/thiếu, 0 network. [nguồn: phu-luc-P8 §D F-104(2) "provision nguồn thiếu/không khớp sha256 → refuse, không giải nén/chạy"; §C F-104; provision.py:38-46,264-270; test_provision_integrity.py]

- **AC-14 (Must):** Given provider bị xoá khỏi settings hoặc bị disable (`enabled=false`) trong khi binding role vẫn trỏ provider đó, when gọi `GET /healthz`, then `models.status` là `degraded` (còn provider hợp lệ khác) hoặc `unconfigured` (không còn provider), `missing_roles` chứa các role bị mất, và `status` tổng của `/healthz` là `degraded` (HTTP 200, không `ok`); khi provider được enable lại/binding hợp lệ, then `/healthz` trả `ok`; output chỉ có counts + role names, không lộ secret/base_url/provider-id; test hồi quy `test_healthz_provider_state.py` phủ deleted + disabled + khôi phục. [nguồn: phu-luc-P8 §D F-104(3) "/healthz với provider xoá/disable báo không-ready đúng contract + test hồi quy"; factory.py:468-507; server.py:256,444-464; docs/releases/v1.1.0.md:88-97]

- **AC-15 (Must):** Given M-019 residual R-I (chưa có rendered-UI receipt cho SkillsPanel; UI half mới là source-text contract) và R-J (win32 thiếu symlink privilege — chỉ nhánh junction; connection-injected app không boot extension loader; `rolled_back` production chỉ qua forced report; thiếu ca HTTP `dry_run:true`; POSIX half đã chứng minh 2026-12-14), when hoàn tất F-104, then residual register M-031 ghi cho từng mục trạng thái đo được + evidence hiện có + owner + next action (R-I vẫn mở nếu không có phiên desktop rendered — không tuyên bố đóng khi thiếu receipt; R-J ghi rõ phần POSIX đã đóng và phần còn mở); không sửa file của M-019/M-014. [nguồn: module-brief §Purpose "M-019 R-I/R-J"; docs/modules/M-019-skill-packages/issues/CARRIED-findings-at-release.md:48-95; docs/modules/M-014-extension-platform/issues/RISK-open-residuals.md; phu-luc-P8 §D F-104 "residual register cập nhật trạng thái"]

- **AC-16 (Must):** Given H-10 (Tauri challenge-response handshake) chưa được người dùng duyệt, when thực hiện M-031, then 0 thay đổi mã/đặc tả/hợp đồng cho H-10 (file đề xuất giữ nguyên trạng thái đề xuất, 0 diff liên quan handshake); residual register ghi H-10 `out-of-scope — pending user approval` kèm owner product owner. [nguồn: module-brief §Purpose "H-10 ngoài scope tới khi người dùng duyệt"; docs/MODULE_PLAN.md §1.4 P8 "H-10 challenge-response ngoài scope tới khi người dùng duyệt"; bo-sung-P8 §1/§5]

## In Scope

- R-1: `crates/qa-workspace-mcp/src/main.rs` `write_atomic` (giữ std-only, `#![forbid(unsafe_code)]`) — thêm seam test tất định cho nhánh re-check `CHECKSUM_MISMATCH` + test trong `crates/qa-workspace-mcp/tests/`.
- S-1: kiểm chứng/hardening `app/mcp/provision.py` (pin `UV_SHA256`/`NODE_SHA256`, refuse trước extract/run, xoá `.part`, stamp shortcut) + test `test_provision_hash.py` (hoặc mở rộng `test_provision_integrity.py`).
- Readiness: kiểm chứng `LLMFactory.status()` (`app/llm/factory.py:468-507`) + `/healthz` (`app/api/server.py:444-464`) + test `test_healthz_provider_state.py` (deleted/disabled/recovered).
- Residual register M-031 (`docs/modules/M-031-system-hardening/issues/RESIDUAL-hardening-status.md` theo OD-5): trạng thái R-1, S-1, `/healthz`, M-019 R-I/R-J, H-10 kèm evidence/owner/next action.

## Out of Scope

- Không làm H-10 (challenge-response Tauri) tới khi người dùng duyệt.
- Không đổi dependency Rust (crate vẫn std + `qa-core-py`, 0 crate ngoài), không bỏ `#![forbid(unsafe_code)]`, không dùng `unsafe`.
- Không sửa file residual của M-019/M-014 (chỉ tham chiếu); không sửa module khác; không đổi contract `/healthz` sang HTTP 503 hay thêm endpoint; không đổi format báo cáo chung của provision.
- Không sửa `docs/intel/**`, `_gates.json`, `_state.md`, `docs/JOURNAL.md`, mã/test ở stage BA; không copy mã `knowledges/` (D-10).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| `qa-workspace-mcp` (`apply_patch`) | write confined | Re-check target + rename atomic; lỗi typed `CHECKSUM_MISMATCH`; không corrupt file |
| Provisioner | download/verify | Chỉ giải nén/chạy sau khi sha256 pin khớp; refuse + xoá `.part` |
| `/healthz` probe (loopback, không token) | read | Trả counts + role names; `degraded` khi provider xoá/disable |
| `LLMFactory.status` | readiness source | Chỉ đọc settings, không mở secret (TM-4) |
| Residual register M-031 | record | Ghi trạng thái R-1/S-1/`/healthz`/R-I/R-J/H-10; chỉ tham chiếu module khác |
| product owner | decision | Duyệt H-10 / chấp nhận rủi ro R-1 |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| `write_atomic` | Temp + fsync + re-check `expected_current` + rename; re-check lệch ⇒ `CHECKSUM_MISMATCH`; TOCTOU còn lại chấp nhận (std-only) |
| `UV_SHA256` / `NODE_SHA256` | Digest SHA-256 64 hex pin cho archive uv/Node; lệch/thiếu ⇒ refuse trước extract/run |
| Provision stamp | File stamp (`version`, `sha256`, artifact identity cho chromium/node-packages) kiểm shortcut |
| `/healthz` + `LLMFactory.status` | `status: ok|degraded`, `models.status` (`ok|degraded|unconfigured`), `missing_roles` (counts + role names, 0 secret) |
| Residual register | Bảng `id, origin, status, evidence, owner, next_action` cho R-1, S-1, `/healthz`, M-019 R-I, M-019 R-J, H-10 (OD-5) |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-6 | R-1 giữ std-only + `#![forbid(unsafe_code)]`, 0 crate mới; nhánh re-check trả `CHECKSUM_MISMATCH` typed, file không corrupt, temp dọn; residual ghi `accepted (narrowed + tested)` — không tuyên bố đóng hoàn toàn | `write_atomic` | phu-luc-P8 §D F-104(1), main.rs:1001-1099, v1.1.0:92-93 |
| BR-7 | S-1: uv/Node pin `UV_SHA256`/`NODE_SHA256` (64 hex) kiểm trước khi giải nén/chạy; lệch/thiếu ⇒ refuse typed + xoá `.part`; stamp shortcut chỉ hợp lệ khi pin khớp; test offline (0 network); Chromium/npm dùng stamp/version pin hiện có (ghi accepted) | provision | phu-luc-P8 §D F-104(2), provision.py:38-46,264-270, test_provision_integrity.py |
| BR-8 | `/healthz`: provider bị xoá/disable ⇒ `models.status` `degraded`/`unconfigured`, `missing_roles` liệt kê role, `/healthz` trả `status: degraded`; cấu hình lại ⇒ `ok`; chỉ counts + role names, 0 secret/base_url/provider-id | `/healthz` + factory | phu-luc-P8 §D F-104(3), server.py:256,444-464, factory.py:468-507, v1.1.0:88-97 |
| BR-9 | Residual register M-031 là nguồn trạng thái duy nhất cho R-1, S-1, `/healthz`, M-019 R-I/R-J, H-10; chỉ tham chiếu M-019/M-014, không sửa module khác; H-10 `out-of-scope` tới khi người dùng duyệt | residual register | module-brief, CARRIED:48-95, M-014 RISK, bo-sung-P8 §1 |

## Testing Strategy

(populated by qa stage)
