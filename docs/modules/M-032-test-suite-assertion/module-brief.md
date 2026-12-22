---
module-id: M-032
module-name: "Test Suite & Assertion Library"
slug: test-suite-assertion
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-22T08:58:41Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-002","M-011","M-020"]
metrics:
  features-in-scope: 2
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Test Suite & Assertion Library

## Purpose

Thực thể TestSuite hạng nhất (bảng test_suites + suite_cases, CRUD, chạy suite thành campaign) và thư viện assertion tái dùng (mở rộng Assertion/AssertionKind trong schemas/test_artifact.py và generator case/script/api_test) — đóng khoảng trống mục tiêu 1 trong báo cáo rà soát 2026-12-22.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-032 |
| Slug | test-suite-assertion |
| Primary service | `—` |
| Depends-on | M-002, M-011, M-020 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-108 | TestSuite Entity & Suite Runs | planned |
| F-109 | Reusable Assertion Library | planned |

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
