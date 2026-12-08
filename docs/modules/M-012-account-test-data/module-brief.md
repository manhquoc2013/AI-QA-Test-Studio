---
module-id: M-012
module-name: "Account &amp; Test Data"
slug: account-test-data
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-08T12:05:05Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-011"]
metrics:
  features-in-scope: 4
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Account &amp; Test Data

## Purpose

Tách dữ liệu khỏi kịch bản: persona/account/lease và 4 provider dữ liệu chuẩn hoá, kèm secret-ref để DB và evidence không bao giờ chứa bí mật thô; 20 worker song song không cấp trùng lease.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-012 |
| Slug | account-test-data |
| Primary service | `—` |
| Depends-on | M-011 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-041 | Data Contract &amp; Persona | planned |
| F-042 | Data Providers | planned |
| F-043 | Account Lease | planned |
| F-044 | Secret Ref &amp; Leak Scan | planned |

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
