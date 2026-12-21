---
id: F-102
name: Verification Gate Parity & PR CI
slug: gate-parity-pr-ci
module-id: M-031
status: proposed
classification: local
priority: high
created: 2026-12-19T02:56:58Z
last-updated: 2026-12-21T06:00:00Z
locked-fields: []
version: 2
consumed_by_modules: []
source-paths:
  - scripts/test-all.ps1
  - .github/workflows/ci.yml
  - services/agent-orchestrator/tests/test/test_gate_parity.py
---
# Feature: Verification Gate Parity & PR CI

## Description

F-102 đồng bộ cổng kiểm chứng cục bộ với CI và mở rộng CI chạy trên mỗi pull_request + push nhánh. Hiện `scripts/test-all.ps1` chạy 6 tầng (pytest, ruff, check_layers, cargo test, node --test, tsc) nhưng thiếu `cargo fmt --all -- --check` và `cargo clippy --workspace --all-targets -- -D warnings` dù CI đã có; ngược lại `.github/workflows/ci.yml` chỉ trigger `push.tags` SemVer + `workflow_dispatch`, job `desktop-ui` thiếu `node --test`. F-102 bổ sung hai tầng Rust còn thiếu vào bảng tổng kết của `test-all.ps1` (đủ 8 tầng, exit 1 khi bất kỳ tầng đỏ), thêm trigger `pull_request` + `push.branches` với `paths` filter, giữ nguyên tag job, đặt concurrency chỉ huỷ run cũ trên PR, và thêm `node --test` vào CI; một test tĩnh `test_gate_parity.py` khoá hợp đồng parity giữa script và workflow.

## Business Intent

Cổng cục bộ và CI đang lệch nhau: lỗi định dạng Rust (fmt) hoặc clippy chỉ lộ ra ở lượt push tag release, còn pull_request không được kiểm tra gì nên lỗi bị merge sớm. F-102 kéo lỗi fmt/clippy/node test về đúng máy dev và về PR, giữ tag job release không bị huỷ giữa chừng, tránh đốt phút Actions cho thay đổi chỉ ở tài liệu, và khẳng định parity bằng test để hai nơi không lệch lại.

## Flow Summary

- **Main:** developer chạy `powershell -NoProfile -File scripts/test-all.ps1` → script chạy đủ 8 tầng (pytest, ruff, check_layers, cargo fmt, clippy, cargo test, node --test, tsc) → in bảng `TONG KET` từng tầng PASS/FAIL → exit 0 khi mọi tầng xanh, exit 1 khi có tầng đỏ. Mở/cập nhật pull_request hoặc push nhánh → GitHub Actions chạy đủ job rust (`fmt`, `clippy`, `check`, `test`), python (`ruff`, `pytest`), invariants (`check_layers`), desktop-ui (`typecheck`, `node --test`, `build`) nếu path filter khớp.
- **Alternate:** `-SkipRust` bỏ cả `cargo fmt`, `clippy`, `cargo test`; `-SkipPython`/`-SkipUi`/`-WithBuild` giữ nguyên hành vi hiện có; PR mới push lên cùng nhánh → run cũ cùng nhóm concurrency bị huỷ; push tag `v1.2.3` → tag job chạy đầy đủ không bị huỷ; workflow_dispatch vẫn chạy tay được.
- **Error:** cố tình làm hỏng `cargo fmt`, `clippy` hoặc `node --test` → tầng đó in FAIL, bảng vẫn in đủ và script exit 1; chỉ thay đổi `docs/**` → PR/branch push không trigger CI checks; thiếu step/trigger trong YAML hoặc script → `test_gate_parity.py` fail (test tĩnh, 0 network).

## Acceptance Criteria

- **AC-1 (Must):** Given `scripts/test-all.ps1` hiện có 6 tầng (pytest, ruff, check_layers, cargo test, node --test, tsc) và thiếu `cargo fmt`/`clippy`, when chạy script, then bảng `TONG KET` in đủ 8 tầng `pytest`, `ruff`, `check_layers`, `cargo fmt`, `clippy`, `cargo test`, `node --test`, `tsc`; `-SkipRust` bỏ cả `cargo fmt`, `clippy`, `cargo test`; khi cố tình làm hỏng `cargo fmt`, `clippy` hoặc `node --test` thì tầng đó in `FAIL` và script exit 1; khi mọi tầng xanh exit 0. [nguồn: phu-luc-P8 §D F-102(1) "`scripts/test-all.ps1` in bảng đủ tầng (pytest, ruff, check_layers, cargo fmt, clippy, cargo test, node test, tsc) và exit 1 khi cố tình làm hỏng fmt/clippy/node test"; §C F-102; scripts/test-all.ps1:130-179]

- **AC-2 (Must):** Given `.github/workflows/ci.yml` hiện chỉ trigger `push.tags` + `workflow_dispatch` và job `desktop-ui` thiếu `node --test`, when đọc workflow sau F-102, then có `pull_request` và `push.branches` (kèm `paths` filter) bên cạnh `push.tags` hiện có; job `rust` chứa `cargo fmt --all -- --check`, `cargo clippy --workspace --all-targets -- -D warnings`, `cargo test --workspace`; job `python` chứa `ruff` + `pytest`; job `invariants` chứa `check_layers`; job `desktop-ui` chứa `tsc --noEmit`, `node --test` (cùng danh sách `apps/desktop-ui/tests/**/*.test.ts` như script) và `build`; test tĩnh `test_gate_parity.py` khẳng định cả script lẫn YAML chứa đủ lệnh/tầng. [nguồn: phu-luc-P8 §D F-102(2) "YAML CI có `pull_request` + `push: branches` và chứa `cargo fmt --check`, `clippy`, `node --test`"; §C F-102 "đủ 7 tầng parity"; ci.yml:15-109]

- **AC-3 (Must):** Given workflow concurrency hiện `group: ci-${{ github.ref }}` với `cancel-in-progress: false`, when event là `pull_request`, then `cancel-in-progress` đánh giá `true` (push mới trên cùng PR huỷ run cũ); when event là `push` nhánh hoặc `push` tag `v*`, then `cancel-in-progress` đánh giá `false` và tag job chạy đủ bộ job như trước F-102, không bị PR/branch run huỷ. [nguồn: phu-luc-P8 §D F-102(3) "`cancel-in-progress: true` chỉ cho PR, tag job giữ `false`"; §C F-102 "giữ tag job"; module-brief §Purpose "CI chạy trên pull_request + push nhánh (giữ tag job, cancel PR)"]

- **AC-4 (Must):** Given `paths` filter trên `pull_request`/`push.branches`, when chỉ `docs/**` thay đổi, then CI checks không chạy; when `crates/**`, `services/**`, `apps/**`, `scripts/**`, `Cargo.toml`, `Cargo.lock` hoặc `.github/workflows/**` thay đổi, then CI checks chạy; danh sách path/branch mặc định ghi ở OD-1 và được `test_gate_parity.py` khẳng định. [nguồn: §C F-102 "CI thêm `pull_request` + push nhánh (path filter, cancel PR), giữ tag job"] [derived: seed nêu path filter nhưng không liệt kê path cụ thể — mặc định theo cấu trúc monorepo AGENTS.md, owner solution designer]

## In Scope

- `scripts/test-all.ps1`: thêm tầng `cargo fmt --all -- --check` và `cargo clippy --workspace --all-targets -- -D warnings` trong nhánh `-SkipRust`, giữ nguyên bảng tổng kết + exit code + các switch hiện có.
- `.github/workflows/ci.yml`: thêm trigger `pull_request` + `push.branches` có `paths` filter; concurrency `cancel-in-progress` chỉ `true` với `pull_request`; giữ `push.tags` + `workflow_dispatch`; thêm step `node --test` vào job `desktop-ui`; cập nhật ghi chú header về quyền sở hữu (đăng ký P8).
- Test hợp đồng tĩnh `services/agent-orchestrator/tests/test/test_gate_parity.py` (đọc script + YAML bằng stdlib, 0 network) khẳng định đủ tầng, trigger, step, concurrency.

## Out of Scope

- Không thêm dependency runtime/test mới (không cài PyYAML/GitHub Actions runner); test CI là test tĩnh trên nội dung file.
- Không đổi ma trận OS hiện có (`macos-latest`, `windows-latest`, `invariants` trên `ubuntu-latest`), không đổi lệnh build/pytest/ruff/cargo test hiện có, không thêm job release/deploy mới.
- Không chạm retention/prune (F-103) hay residual/readiness (F-104); không sửa module khác, `docs/intel/**`, `_gates.json`, `_state.md`, `docs/JOURNAL.md`, mã/test ở stage BA; không copy mã `knowledges/` (D-10).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| developer / CI runner | execute | Chạy `powershell -NoProfile -File scripts/test-all.ps1`; đọc bảng tổng kết + exit code |
| GitHub Actions (`ci` workflow) | trigger/execute | Chạy trên PR, push nhánh (path filter), push tag `v*`, workflow_dispatch |
| solution designer / implementation | edit | Sửa `scripts/test-all.ps1`, `.github/workflows/ci.yml`, viết `test_gate_parity.py` |
| operator release | observe | Tag `v*` vẫn chạy tag job không bị cancel-in-progress |

## Entities

| Entity | Shape / Ý nghĩa |
|---|---|
| Gate tier | 8 tầng cục bộ: `pytest`, `ruff`, `check_layers`, `cargo fmt`, `clippy`, `cargo test`, `node --test`, `tsc`; mỗi tầng có exit code, gộp thành exit 0/1 |
| Workflow trigger | `on.pull_request`, `on.push.branches` + `on.push.paths`, `on.push.tags` (`v[0-9]+.[0-9]+.[0-9]+`), `workflow_dispatch` |
| Concurrency | `group` phân biệt workflow+event+ref; `cancel-in-progress: ${{ github.event_name == 'pull_request' }}` (OD-1) |
| `test_gate_parity.py` | Test tĩnh đọc `scripts/test-all.ps1` + `.github/workflows/ci.yml` và khẳng định parity (OD-1) |

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| BR-1 | `test-all.ps1` là cổng đủ tầng cục bộ: pytest, ruff, check_layers, cargo fmt, clippy, cargo test, node --test, tsc; skip flag từng tầng; exit 1 khi có tầng đỏ, exit 0 khi xanh; `test_gate_parity.py` khẳng định script + YAML chứa đủ lệnh | `scripts/test-all.ps1` | phu-luc-P8 §D F-102(1), §C F-102, scripts/test-all.ps1 |
| BR-2 | CI trigger `pull_request` + `push.branches` (path filter), giữ `push.tags` + `workflow_dispatch`; `cancel-in-progress` true chỉ với PR, false với tag/branch push; tag job giữ nguyên; job có fmt/clippy/node --test | `.github/workflows/ci.yml` | phu-luc-P8 §D F-102(2)(3), §C F-102, .github/workflows/ci.yml |

## Testing Strategy

(populated by qa stage)
