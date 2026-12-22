---
module-id: M-022
module-name: "Desktop App Target"
slug: desktop-target
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-19T03:04:18Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-021","M-006","M-013","M-015"]
metrics:
  features-in-scope: 3
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Desktop App Target

## Purpose

Kiểm thử ứng dụng desktop (Windows/macOS/Linux) qua Accessibility Tree bằng agent-desktop CLI/MCP với cùng hợp đồng target-snapshot/1 của M-021: DesktopTargetAdapter đọc snapshot/act headless, ref snapshot-qualified, pass-through mã lỗi typed STALE_REF/AMBIGUOUS_TARGET (3 window → AMBIGUOUS_TARGET kèm candidate ids), evidence profile desktop (screenshot/log/ui_tree) và machine check UI (ui_contains/ui_not_contains/role_state/app_running). Không tự viết UI Automation bằng Rust, không vision, không đổi IPC Rust; adapter ngoài opt-in mặc định tắt (targets.enabled=false).

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-022 |
| Slug | desktop-target |
| Primary service | `—` |
| Depends-on | M-021, M-006, M-013, M-015 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-078 | Desktop Target Adapter | planned |
| F-079 | Desktop Evidence & Checks | planned |
| F-123 | Desktop Accessibility Scan & Suite | planned |

## Business Rules (scoped)

| ID | Rule | Type | Applies-to | Severity | Source |
|---|---|---|---|---|---|

## Entities + Relationships (scoped)

```yaml
entities: []
relationships: []
state-machines: []
```

## NFRs Applicable

| Area | Requirement | Target | Source |
|---|---|---|---|
| Performance | | | |
| Security | | | |
| Reliability | | | |
| Audit/Logging | | | |
