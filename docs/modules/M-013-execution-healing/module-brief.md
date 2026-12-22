---
module-id: M-013
module-name: "Execution &amp; Healing"
slug: execution-healing
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-08T12:05:18Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-012"]
metrics:
  features-in-scope: 7
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Execution &amp; Healing

## Purpose

Nối vòng chạy thật: RunnerHealer chạy suite và chỉ đề xuất patch sau approval, Analyzer tách lỗi sản phẩm khỏi lỗi locator kèm bằng chứng, evidence bundle v2 có trace/video/screenshot và báo cáo HTML tự chứa.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-013 |
| Slug | execution-healing |
| Primary service | `—` |
| Depends-on | M-012 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-045 | Runner Healer | planned |
| F-046 | Failure Analyzer | planned |
| F-047 | Evidence v2 &amp; Optimizer | planned |
| F-052 | Campaign Lifecycle | planned |
| F-053 | Verdict &amp; Machine-Certified Checks | planned |
| F-118 | Video Evidence Capture | planned |
| F-119 | Recurrent Failure Self-Healing | planned |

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
