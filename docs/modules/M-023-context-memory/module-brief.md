---
module-id: M-023
module-name: "Context Compression & Project Memory"
slug: context-memory
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-19T02:49:14Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-002","M-003","M-004","M-015"]
metrics:
  features-in-scope: 2
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Context Compression & Project Memory

## Purpose

Nén context trước mỗi lượt gọi LLM (lossless sau SecretMasker, mode off|lossless, metrics tokens_before/after/saved, không sửa placeholder [REDACTED_*]) và bộ nhớ dự án bền trong SQLite+FTS5 (kind fact/convention/flaky/timing/selector/decision, dedupe sha256 active unique, TTL, supersede, provenance, recall có trần token, API CRUD). Không dùng ML/vector DB, không đổi M-017; opt-in memory.enabled=false và context_compression.mode=off mặc định.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-023 |
| Slug | context-memory |
| Primary service | `—` |
| Depends-on | M-002, M-003, M-004, M-015 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-080 | Context Compression | planned |
| F-081 | Project Memory | planned |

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
