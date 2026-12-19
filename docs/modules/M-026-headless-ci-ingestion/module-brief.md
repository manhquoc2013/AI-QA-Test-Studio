---
module-id: M-026
module-name: "Headless CI & Multi-format Ingestion"
slug: headless-ci-ingestion
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-19T02:49:31Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-011","M-013","M-003","M-009"]
metrics:
  features-in-scope: 2
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Headless CI & Multi-format Ingestion

## Purpose

Chạy campaign headless cho CI bằng CLI `qa-studio campaign run --project --campaign --max-parallel --json` (exit 0/1/2, stdout mask secret, gọi RunnerHealer.run_campaign + campaign_report.write) và parse tài liệu đa định dạng docx/pdf/xlsx/csv/html/openapi → {kind, content} + breadcrumb đa cấp, fail-closed, size cap. Không có scheduler L3, không fetch URL, không outbound mạng.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-026 |
| Slug | headless-ci-ingestion |
| Primary service | `—` |
| Depends-on | M-011, M-013, M-003, M-009 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-089 | Headless Campaign CLI | planned |
| F-090 | Multi-format Document Ingestion | planned |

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
