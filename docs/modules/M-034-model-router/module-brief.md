---
module-id: M-034
module-name: "Model Router"
slug: model-router
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-22T08:58:50Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-004","M-016","M-028","M-029"]
metrics:
  features-in-scope: 2
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Model Router

## Purpose

Engine model router theo tầng cho từng role (normalize_role + complexity + role catalog + usage/cost ledger) và engine đề xuất chấm điểm cost/error_rate/quality để gợi ý cấu hình model — đóng khoảng trống mục tiêu 5.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-034 |
| Slug | model-router |
| Primary service | `—` |
| Depends-on | M-004, M-016, M-028, M-029 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-112 | Role-Tier Model Router | planned |
| F-113 | Model Recommendation & Cost Scoring | planned |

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
