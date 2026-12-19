---
module-id: M-031
module-name: "System Hardening & Resource Hygiene"
slug: system-hardening
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-19T02:56:53Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-001","M-009","M-013","M-014"]
metrics:
  features-in-scope: 3
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: System Hardening & Resource Hygiene

## Purpose

Tối ưu hệ thống & tài nguyên: test-all.ps1 thêm cargo fmt --check/clippy/node --test, CI chạy trên pull_request + push nhánh (giữ tag job, cancel PR); retention evidence/DB qua CLI qa-studio maintenance prune --dry-run/--apply (mặc định 0=off, không xoá campaign RUNNING/latest PASS) + index idx_runs_case_created; đóng residual R-1 TOCTOU write_atomic, S-1 sha256 provision, /healthz đúng khi provider xoá/disable, M-019 R-I/R-J. H-10 ngoài scope tới khi người dùng duyệt.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-031 |
| Slug | system-hardening |
| Primary service | `—` |
| Depends-on | M-001, M-009, M-013, M-014 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-102 | Verification Gate Parity & PR CI | planned |
| F-103 | Evidence & Storage Retention | planned |
| F-104 | Residual & Readiness Hardening | planned |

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
