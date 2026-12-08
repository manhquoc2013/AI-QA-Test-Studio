---
module-id: M-014
module-name: "Extension Platform"
slug: extension-platform
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-08T12:05:32Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-011","M-013"]
metrics:
  features-in-scope: 4
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Extension Platform

## Purpose

Mở rộng sản phẩm bằng .qa/extensions/ (rules, skills, MCP registry) với thứ tự nạp builtin &lt; workspace &lt; project, permission fs/network và audit append-only; plugin sai schema bị từ chối trước khi vào pipeline.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-014 |
| Slug | extension-platform |
| Primary service | `—` |
| Depends-on | M-011, M-013 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-048 | Rule Engine | planned |
| F-049 | Skill Registry | planned |
| F-050 | MCP Registry | planned |
| F-051 | Permissions &amp; Audit | planned |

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
