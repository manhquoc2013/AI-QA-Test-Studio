---
module-id: M-025
module-name: "Vision Locator Fallback"
slug: vision-fallback
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-19T02:49:27Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-006","M-003","M-004","M-013","M-015"]
metrics:
  features-in-scope: 4
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Vision Locator Fallback

## Purpose

Fallback định vị phần tử bằng thị giác: policy + kill switch + trần gọi (vision.enabled=false mặc định, max_calls_per_run/step), chụp ảnh đã redact + adapter multimodal (content-list [text,image_url], downscale/bytes cap), guard bbox → hit-test → element → selector qua selector_matches; sai kỳ vọng REJECTED, không tạo healing_patches từ ảnh. Không thay a11y, không persist diff từ ảnh; ngoại lệ ADR-003 có kiểm soát.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-025 |
| Slug | vision-fallback |
| Primary service | `—` |
| Depends-on | M-006, M-003, M-004, M-013, M-015 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-086 | Vision Policy & Budget | planned |
| F-087 | Redacted Capture & Multimodal Adapter | planned |
| F-088 | Vision Grounding Guard | planned |
| F-124 | Vision-Assisted Target Scan | planned |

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
