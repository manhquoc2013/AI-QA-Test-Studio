---
module-id: M-029
module-name: "Model Usage & Cost Control"
slug: model-usage
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-19T02:56:17Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-004","M-009","M-015","M-016","M-017"]
metrics:
  features-in-scope: 4
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Model Usage & Cost Control

## Purpose

Sử dụng model & tài nguyên LLM: adapter đọc usage của provider hoặc đánh dấu ước lượng, đo latency và fallback; runtime ghi ledger llm_usage mỗi call (không lưu prompt/response); catalog giá token + capability và trần ngân sách token/cost mỗi run (mặc định null = không giới hạn); cooldown/circuit breaker cho provider sau 429/402/timeout/5xx với clock injectable. Một bước migration v7→v8 duy nhất do F-096 land; các module khác không chạm migrations.py.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-029 |
| Slug | model-usage |
| Primary service | `—` |
| Depends-on | M-004, M-009, M-015, M-016, M-017 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-096 | LLM Usage & Latency Ledger | planned |
| F-097 | Model Pricing Catalog & Budget Guard | planned |
| F-098 | Provider Cooldown & Quota Circuit Breaker | planned |
| F-126 | Usage & Cost Ledger by Routing Tier | planned |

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
