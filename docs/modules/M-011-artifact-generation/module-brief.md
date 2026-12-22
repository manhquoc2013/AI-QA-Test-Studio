---
module-id: M-011
module-name: "Artifact Generation"
slug: artifact-generation
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-08T12:04:48Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-010"]
metrics:
  features-in-scope: 6
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Artifact Generation

## Purpose

Từ SiteModel + tài liệu sinh bộ artifact kiểm thử chạy được: coverage matrix, scenario Gherkin, case JSON có assertion, script Playwright thật (0 pytest.skip cho case BOUND) và test API truy vết được về yêu cầu.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-011 |
| Slug | artifact-generation |
| Primary service | `—` |
| Depends-on | M-010 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-036 | Coverage Matrix | planned |
| F-037 | Scenario Generator | planned |
| F-038 | Case Generator | planned |
| F-039 | Script Codegen v2 | planned |
| F-040 | API Test &amp; Traceability | planned |
| F-107 | Coverage Oracle Constrained Generation | planned |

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
