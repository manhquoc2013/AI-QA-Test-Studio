---
module-id: M-004
module-name: "Agent Runtime & TestArchitect"
slug: agent-runtime
canonical-source: docs/intel/_snapshot.md
generated-at: "2026-11-30T03:10:07Z"
generator-version: "v1-mcp"
scope:
  modules: []
  features: []
  depends-on: ["M-002","M-003"]
metrics:
  features-in-scope: 5
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Agent Runtime & TestArchitect

## Purpose

Multi-agent runtime nội bộ (không AutoGen): AgentRuntime với pre/post-call hooks (D-05), idempotency batch_key/step_key (D-04), adapter OpenAI-compatible (Q-03), và TestArchitectAgent sinh Story→Scenario→TestCase chuẩn ISO/IEEE 29119.

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-004 |
| Slug | agent-runtime |
| Primary service | `—` |
| Depends-on | M-002, M-003 |
| Modules in scope | — |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-012 | AgentRuntime Pre/Post-Call Hooks (D-05) | planned |
| F-013 | Batch/Step Idempotency Keys (D-04) | planned |
| F-014 | OpenAI-Compatible LLM Adapter (Q-03) | planned |
| F-015 | TestArchitectAgent (ISO/IEEE 29119) | planned |
| F-117 | Dynamic Agent Planning (Orchestrator) | planned |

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
