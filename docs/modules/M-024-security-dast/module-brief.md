---
module-id: M-024
module-name: "Web Security Testing (DAST)"
slug: security-dast
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-19T02:49:19Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-010","M-013","M-015","M-009","M-003"]
metrics:
  features-in-scope: 4
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Web Security Testing (DAST)

## Purpose

Kiểm thử bảo mật web (DAST) thụ động trước: scan scopes include/exclude + opt-in, engine finding thụ động trên api_ops/network (severity × confidence, dedupe), cổng verdict theo fail_on + evidence scan_report, adapter active opt-in kép khoá tới P7.4. Không nhúng proxy MITM/engine, không copy Open Suite (AGPL — chỉ học mẫu D-10); mặc định security.scan.enabled=false, security.scan.active_enabled=false.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-024 |
| Slug | security-dast |
| Primary service | `—` |
| Depends-on | M-010, M-013, M-015, M-009, M-003 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-082 | Scan Scope & Opt-in | planned |
| F-083 | Passive Finding Engine | planned |
| F-084 | Finding Gate & Evidence | planned |
| F-085 | Active Scan Adapter | planned |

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
