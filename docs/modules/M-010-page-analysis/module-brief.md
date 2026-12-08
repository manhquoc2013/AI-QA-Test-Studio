---
module-id: M-010
module-name: "Page Analysis &amp; SiteModel"
slug: page-analysis
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-08T12:00:45Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-009"]
metrics:
  features-in-scope: 6
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Page Analysis &amp; SiteModel

## Purpose

Từ một URL/entry sinh SiteModel (page, element, flow, api op) làm đầu vào cho mọi sinh test: adapter @playwright/mcp, crawler + inventory, element/form model, API capture, flow graph và store SiteModel round-trip có schema_version.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-010 |
| Slug | page-analysis |
| Primary service | `—` |
| Depends-on | M-009 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-030 | Playwright MCP Adapter | planned |
| F-031 | Crawler &amp; Page Inventory | planned |
| F-032 | Element &amp; Form Model | planned |
| F-033 | API Capture | planned |
| F-034 | Flow Graph | planned |
| F-035 | SiteModel Store | planned |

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
