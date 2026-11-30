---
module-id: M-006
module-name: "Browser Automation & Self-Healing"
slug: browser-self-healing
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-11-30T03:10:55Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: []
metrics:
  features-in-scope: 4
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Browser Automation & Self-Healing

## Purpose

Tự động hoá trình duyệt qua @playwright/mcp với Accessibility Tree rút gọn (max_nodes ≤ 150), BrowserCoderAgent ánh xạ UNBOUND→BOUND + sinh POM, Dual-Loop Self-Healing (0.65/0.85) và evidence store (§6).

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-006 |
| Slug | browser-self-healing |
| Primary service | `—` |
| Depends-on | none |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-019 | Accessibility Snapshot (max_nodes ≤ 150) | planned |
| F-020 | BrowserCoderAgent & POM Codegen | planned |
| F-021 | Dual-Loop Self-Healing (0.65 / 0.85) | planned |
| F-022 | Evidence Store (screenshot/log/a11y/diff) | planned |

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
