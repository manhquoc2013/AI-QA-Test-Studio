---
module-id: M-021
module-name: "Mobile & Target Core"
slug: mobile-target-core
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-19T02:48:07Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-006","M-005","M-010","M-013","M-015"]
metrics:
  features-in-scope: 5
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Mobile & Target Core

## Purpose

Kiểm thử app di động thật qua Accessibility Tree: port TargetAdapter trong app/targets/ với envelope target-snapshot/1, ref @<sid>:eN và lỗi typed (INVALID_ARGS/STALE_REF/AMBIGUOUS_TARGET), adapter Android (adb + uiautomator dump) và iOS Simulator (axe/simctl, fail typed khi thiếu UDID/macOS), cộng evidence profile mobile (screenshot/log/ui_tree) và machine check UI (ui_contains/ui_not_contains/role_state/app_running). Không đổi IPC Rust, không vision, không Appium runtime; mọi adapter ngoài opt-in mặc định tắt (targets.enabled=false).

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-021 |
| Slug | mobile-target-core |
| Primary service | `—` |
| Depends-on | M-006, M-005, M-010, M-013, M-015 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-074 | Target Adapter Core | planned |
| F-075 | Android Device Adapter | planned |
| F-076 | iOS Simulator Adapter | planned |
| F-077 | Mobile Evidence & Machine Checks | planned |
| F-122 | Mobile E2E Context Scan & Suite | planned |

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
