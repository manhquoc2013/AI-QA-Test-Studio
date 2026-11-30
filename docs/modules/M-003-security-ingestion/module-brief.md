---
module-id: M-003
module-name: "Security & Document Ingestion"
slug: security-ingestion
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-11-30T03:09:43Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-002"]
metrics:
  features-in-scope: 4
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Security & Document Ingestion

## Purpose

Zero-leak outbound security (SecretMasker §7.1) và pipeline tiếp nhận đầu vào đa nguồn: IntentRouter 4 mode (Q-01), Chunker + Auto-Continuation 15–25 cases/batch, và các parser tài liệu (.md/.docx/.pdf/.xlsx/.csv/OpenAPI/code/image).

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-003 |
| Slug | security-ingestion |
| Primary service | `—` |
| Depends-on | M-002 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-008 | SecretMasker (Zero-Leak Outbound) | planned |
| F-009 | IntentRouter (4 Intent Modes) | planned |
| F-010 | Chunker & Auto-Continuation Batch Loop | planned |
| F-011 | Document Parsers (md/docx/pdf/xlsx/openapi/code/image) | planned |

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
