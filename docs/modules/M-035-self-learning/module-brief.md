---
module-id: M-035
module-name: "Self-Learning Harness"
slug: self-learning
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-22T08:58:53Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-011","M-013","M-030"]
metrics:
  features-in-scope: 3
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Self-Learning Harness

## Purpose

Harness tự học/tự tối ưu: đóng vòng coverage MISSING → tự sinh case bù; phát hiện hiểu sai vấn đề bằng Evaluator dùng model khác model sinh; tối ưu lỗi lặp (locator/logic/data) — đóng khoảng trống mục tiêu 6.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-035 |
| Slug | self-learning |
| Primary service | `—` |
| Depends-on | M-011, M-013, M-030 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-114 | Coverage-Gap Case Synthesis | planned |
| F-115 | Misunderstanding Detection Evaluator | planned |
| F-116 | Recurrent Failure Optimizer | planned |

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
