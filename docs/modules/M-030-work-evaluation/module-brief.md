---
module-id: M-030
module-name: "Work Evaluation & Reasoning Policy"
slug: work-evaluation
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-12-19T02:56:30Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-004","M-011","M-013","M-015","M-017","M-029"]
metrics:
  features-in-scope: 4
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Work Evaluation & Reasoning Policy

## Purpose

Đánh giá công việc & mức độ suy nghĩ: eval harness offline với fixture suite cho TestArchitect/BrowserCoder/Analyzer + scorecard variant; scorecard chất lượng campaign thuần tất định (verdict, pass_rate, heal, retry, tokens/cost, evidence); reasoning policy v2 nạp đủ 7 tín hiệu (context_items, required_tools, ambiguity_markers, artifact_kind), effort floor/ceiling theo profile, m017.2 tương thích ngược, calibration opt-in tắt mặc định. Không LLM phán verdict, không gọi mạng trong eval.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-030 |
| Slug | work-evaluation |
| Primary service | `—` |
| Depends-on | M-004, M-011, M-013, M-015, M-017, M-029 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-099 | Agent Output Evaluation Harness | planned |
| F-100 | Work Quality Scorecard | planned |
| F-101 | Reasoning Policy v2 | planned |
| F-127 | Cross-Model Evaluator for Misunderstanding Detection | planned |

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
