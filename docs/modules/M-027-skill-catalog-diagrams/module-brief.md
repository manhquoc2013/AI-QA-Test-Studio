---
module-id: M-027
module-name: "Skill Catalog & Evidence Diagrams"
slug: skill-catalog-diagrams
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-19T02:49:35Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-019","M-014","M-015","M-003"]
metrics:
  features-in-scope: 2
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Skill Catalog & Evidence Diagrams

## Purpose

Skill catalog progressive disclosure (metadata ~30 token/skill trước, chỉ skill được chọn mới nạp full body, pack builtin + mappings/*.json, từ chối field thực thi theo D-05) và sơ đồ báo cáo SVG inline tự chứa (chỉ svg/rect/path/text, escape XML, CSP default-src 'none', golden). Không marketplace, không Mermaid/CDN, không script/href ngoài.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-027 |
| Slug | skill-catalog-diagrams |
| Primary service | `—` |
| Depends-on | M-019, M-014, M-015, M-003 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-091 | Skill Catalog & Progressive Disclosure | planned |
| F-092 | Report Diagrams | planned |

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
