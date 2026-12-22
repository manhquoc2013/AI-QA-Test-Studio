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
  features-in-scope: 7
  primary-service: ""
  total-entities-in-scope: 0
  total-rules-in-scope: 0
---

# Module Brief: Page Analysis &amp; SiteModel

> Nguồn: `ba/00-lean-spec.md` (authoritative — chép, không phân tích lại), plan §2 P1
> (`KE-HOACH-trien-khai-P1-P5-va-dang-ky-SDLC.md:55-71`) và các seam `app/storage/migrations.py:71`,
> `app/browser/playwright_binding.py:90`, `app/main.py:35`.
> Nhãn: `quoted` = nguyên văn nguồn; `derived` = suy luận có nêu căn cứ. Khối `metrics` ở frontmatter
> giữ nguyên theo yêu cầu (giá trị scaffold); con số thật nằm trong phần thân bên dưới.

## Purpose

Từ một URL/entry sinh SiteModel (page, element, flow, api op) làm đầu vào cho mọi sinh test, qua sáu feature của P1: adapter `@playwright/mcp` (F-030), crawler + page inventory (F-031), element/form model (F-032), API capture (F-033), flow graph (F-034) và SiteModel store round-trip có `schema_version` (F-035). `quoted` — plan §2 P1 (`:57`), `ba/00-lean-spec.md:11`.

## Business Intent

P1 tồn tại vì SiteModel là **source of truth** cho P2–P5: M-011 chỉ sinh được coverage/scenario/case/script nếu đọc lại SiteModel đúng như lúc ghi và không nhân đôi sau mỗi lần crawl, và các module sau (M-012..M-014) cũng tiêu thụ cùng mô hình đó. `quoted` — plan `:57`, `:76` ("M-010 `accepted` (SiteModel round-trip xanh)"); F-035 `Business Intent`.

| Điều kiện | Nội dung | Label | Evidence |
|---|---|---|---|
| Điều kiện vào | M-009 đã có bridge + project bền; môi trường chạy được Playwright | `quoted` | plan §2 P1 `:58` |
| Exit — hiệu năng | crawl 20 trang ≤ 120 s | `quoted` | plan `:59`; NFR-1 |
| Exit — phủ | 100% trang reachable có inventory | `quoted` | plan `:59`; BR-4 |
| Exit — API | HAR khớp (XHR/fetch bắt đủ, hợp nhất OpenAPI 3 nếu có, dedupe theo operation) | `quoted` | plan `:59`, F-033 `:66` |
| Exit — bền vững | SiteModel round-trip xanh (ghi rồi đọc lại bằng nhau từng trường) | `quoted` | plan `:59`, F-035 `:68` |
| Cổng chất lượng | mỗi AC có ≥ 1 negative control chạy trong suite; 0 `pytest.skip` | `quoted` | plan `:50`, `:77` (cổng kế thừa sang P2) |
| Rủi ro chính | SPA/auth/captcha ⇒ "record once" + vision fallback có kiểm soát — **không** thành AC của P1 (OD-1) | `quoted` + `derived` (OD-1 là quyết định của BA, không phải của plan) | plan `:71`; `ba/00-lean-spec.md:58` |

## Scope

| Dimension | Value |
|---|---|
| Module ID | M-010 |
| Slug | page-analysis |
| Primary service | `services/agent-orchestrator` (`app/browser/mcp_binding.py`, `app/explorer/*`, `app/storage/migrations.py`) |
| Depends-on | M-009 (hard) |
| Modules in scope | — |
| Platform surface | Web + Playwright only (D1): không app native, không vision fallback, không đăng nhập/captcha ngoài session "record once" `quoted` (`ba/00-lean-spec.md:12`, OD-1) |
| Out of scope | Sinh coverage/scenario/case và script test — thuộc M-011 `quoted` (`:12`) |

**Dependencies:**

| Dependency | Type | Why it is a dependency | Label | Evidence |
|---|---|---|---|---|
| M-009 Runtime Platform | Hard — blocking | Cung cấp WS/HTTP bridge, project bền (migration ladder) và tool `snapshot` IPC mà F-030 dùng; M-010 không tự dựng lại | `quoted` | plan `:58`; `_state.md` `depends-on: [M-009]`; `ba/00-lean-spec.md:7` |
| M-008 migration ladder (F-027) | Seam — owner of the mechanism | M-010 chỉ **append** bước 2 vào ladder `PRAGMA user_version`, không sở hữu cơ chế | `quoted` | `ba/00-lean-spec.md:53`; `migrations.py:71` |
| `@playwright/mcp` | External provider | F-030 ánh xạ navigate/click/type/snapshot/network qua provider này | `quoted` | plan `:63`; `ba/00-lean-spec.md:15` |
| M-011 Artifact Generation | Downstream consumer — **not** a dependency of M-010 | M-011 đọc SiteModel theo `site_hash`; M-010 không sinh test | `quoted` | plan `:76`; `ba/00-lean-spec.md:12,15` |
| M-012..M-014 | Downstream, out of scope | Account/test data, execution/healing, extension platform | `quoted` | `ba/00-lean-spec.md:12` |

## Features in scope

| ID | Feature | Status |
|---|---|---|
| F-030 | Playwright MCP Adapter | planned |
| F-031 | Crawler &amp; Page Inventory | planned |
| F-032 | Element &amp; Form Model | planned |
| F-033 | API Capture | planned |
| F-034 | Flow Graph | planned |
| F-035 | SiteModel Store | planned |
| F-105 | Context-aware Crawler & Generated Test Suite | planned |

## Business Rules (scoped)

Chép nguyên văn BR-1..BR-6 của `ba/00-lean-spec.md:31-38`. `Severity` = Must cho cả sáu (mọi rule đều là cổng của P1): `derived` từ "Cổng phải fail được" (plan `:50`) và việc mỗi rule được một AC/negative control tham chiếu trong Acceptance Index (`ba/00-lean-spec.md:21-28`).

| ID | Rule | Type | Applies-to | Severity | Source |
|---|---|---|---|---|---|
| BR-1 | Không HTML/DOM thô vào LLM; chỉ node a11y rút gọn, `SecretMasker` trước mọi lời gọi LLM | Policy / security | `app/browser/mcp_binding.py`, prompt assembly | Must | ADR-003, KB-006, plan §2 nguyên tắc chung (`:51`) |
| BR-2 | Schema tiến hoá duy nhất qua ladder `PRAGMA user_version` (`migrations.py:71`), bước 2 append, không `CREATE TABLE IF NOT EXISTS`; `migrate` chạy sau `initialize_schema` (`main.py:34-35`) | Architecture invariant | `app/storage/migrations.py`, `app/main.py` | Must | PHU-LUC-2 §D (S-1/R-6); `migrations.py:71`; `main.py:35` |
| BR-3 | SiteModel idempotent theo `site_hash`; `schema_version` lưu kèm và version không hỗ trợ bị từ chối | Data integrity | SiteModel repository (F-035) | Must | plan §2 P1 F-035 (`:68`) |
| BR-4 | Trang/API lỗi ≥400 vẫn được ghi với trạng thái thật; không che giấu lỗi, không làm sập crawl | Error handling / audit | `app/explorer/crawler.py`, `app/explorer/api_capture.py` | Must | negative control P1 (`:70`) |
| BR-5 | `snapshot(url, include_iframes) -> {"nodes","truncated"}` và tool IPC hiện có giữ nguyên — thay đổi chỉ additive | Interface contract | `app/browser/playwright_binding.py`, IPC tool set của M-005 | Must | `playwright_binding.py:90`; plan §2 nguyên tắc chung (`:52`) |
| BR-6 | Mọi cổng phải fail được: mỗi AC có ít nhất một negative control chạy trong suite | Quality gate | `tests/browser`, `tests/explorer` | Must | KB-122, plan §2 nguyên tắc chung (`:50`) |

## Entities + Relationships (scoped)

Entity block của BA (`_features/F-035-site-model-store/feature-brief.md:61-66`), đối chiếu ràng buộc ở `ba/00-lean-spec.md:16-18,53`. Thuộc tính `state`/`status_code`/`duplicate_of`/`content_hash`/`depth`/`call_count` là `quoted` từ luồng chính/alternate/error của lean spec.

```yaml
entities:
  - name: SiteModel
    table: site_models
    fields: [id, project_id, entry_url, schema_version, site_hash, created_at]
    constraints: [site_hash UNIQUE, FK project_id -> projects]
    label: quoted
    evidence: F-035 feature-brief:63,66
  - name: Page
    table: pages
    fields: [id, site_model_id, url, title, l0_abstract, l1_overview, state, status_code, content_hash, depth, duplicate_of]
    constraints: ["UNIQUE (site_model_id, url)", "FK site_model_id -> site_models", "state in {ok, error, duplicate}"]
    label: quoted (state/status_code/duplicate_of/content_hash/depth) + derived (state enum là tập đóng, suy từ hai giá trị được nêu)
    evidence: F-035 feature-brief:64,66; 00-lean-spec.md:16-17
  - name: Element
    table: elements
    fields: [id, page_id, role, name, locator_json, stable, required, pattern, maxlength]
    constraints: ["FK page_id -> pages", "role + name + >= 1 locator ổn định"]
    label: quoted
    evidence: F-035 feature-brief:64; plan:65 (required/pattern/maxlength)
  - name: Flow
    table: flows
    fields: [id, site_model_id, name, entry_page_id]
    constraints: ["FK site_model_id -> site_models", "FK entry_page_id -> pages"]
    label: quoted
    evidence: F-035 feature-brief:65
  - name: FlowEdge
    table: flow_edges
    fields: [id, flow_id, from_page_id, to_page_id, trigger_element_id]
    constraints: ["FK flow_id -> flows", "FK from_page_id -> pages", "FK trigger_element_id -> elements", "to_page_id nullable (edge ra ngoài phạm vi)"]
    label: quoted
    evidence: F-035 feature-brief:65; 00-lean-spec.md:53
  - name: ApiOp
    table: api_ops
    fields: [id, site_model_id, method, path, request_schema, response_schema, source, call_count]
    constraints: ["FK site_model_id -> site_models", "dedupe theo operation; gọi lặp chỉ tăng call_count"]
    label: quoted
    evidence: F-035 feature-brief:65; 00-lean-spec.md:16-17,27

relationships:
  - { from: SiteModel, to: Page, cardinality: "1..N", via: site_model_id, label: quoted }
  - { from: Page, to: Element, cardinality: "1..N", via: page_id, label: quoted }
  - { from: Page, to: Page, cardinality: "0..1", via: duplicate_of, label: quoted, evidence: 00-lean-spec.md:17 }
  - { from: SiteModel, to: Flow, cardinality: "1..N", via: site_model_id, label: quoted }
  - { from: Flow, to: FlowEdge, cardinality: "1..N", via: flow_id, label: quoted }
  - { from: FlowEdge, to: Element, cardinality: "0..1", via: trigger_element_id, label: quoted }
  - { from: SiteModel, to: ApiOp, cardinality: "1..N", via: site_model_id, label: quoted }
  - { from: SiteModel, to: Project, cardinality: "N..1", via: project_id, label: quoted }

state-machines:
  - entity: Page
    field: state
    states: [ok, error, duplicate]
    transitions:
      - { from: ok, to: error, trigger: "HTTP >= 400 hoặc lỗi mạng", effect: "ghi status_code, crawl đi tiếp", label: quoted, evidence: 00-lean-spec.md:18 }
      - { from: ok, to: duplicate, trigger: "trùng nội dung (content_hash) với trang đã crawl", effect: "ghi duplicate_of, không crawl link của trang này", label: quoted, evidence: 00-lean-spec.md:17 }
    invariants:
      - "error và duplicate vẫn là dòng inventory — không bị xoá, không làm sập crawl"   # quoted: 00-lean-spec.md:18; plan:70
      - "error là trạng thái cuối của lượt crawl đó: không retry vô hạn trong cùng lượt"  # derived: 00-lean-spec.md:18 "adapter timeout/retry có giới hạn"
  - entity: SiteModel
    field: site_hash
    states: [new, same_hash, changed_hash]
    transitions:
      - { from: new, to: same_hash, trigger: "crawl lại, nội dung chuẩn hoá không đổi", effect: "upsert tại chỗ: id giữ nguyên, số dòng con không tăng", label: quoted, evidence: 00-lean-spec.md:17; F-035 feature-brief:34 }
      - { from: new, to: changed_hash, trigger: "site đổi nội dung ⇒ site_hash mới", effect: "thêm dòng site_models mới, giữ dòng cũ làm lịch sử (OD-3)", label: quoted, evidence: 00-lean-spec.md:60; F-035 feature-brief:20 }
```

## NFRs Applicable

Chép nguyên văn NFR-1..NFR-5 của `ba/00-lean-spec.md:41-47`; cột `Area` ánh xạ sang bốn nhóm của template.

| ID | Area | Requirement | Target | Label | Source |
|---|---|---|---|---|---|
| NFR-1 | Performance | Crawl fixture site 20 trang | ≤ 120 s wall-clock | `quoted` | plan §2 P1 điều kiện ra (`:59`) |
| NFR-2 | Determinism / Reliability | Cùng input → cùng inventory thứ tự và cùng `site_hash` | 2 lần chạy khớp từng phần tử | `quoted` | plan §2 P1 F-031 (`:64`) |
| NFR-3 | Reliability | Lỗi một trang/API không dừng crawl; lỗi typed, không traceback ra caller | crawl kết thúc, `state=error` được ghi | `quoted` | negative control P1 (`:70`) |
| NFR-4 | Storage / Audit | Migration v1→v2 không mất dữ liệu, ghi nguyên tử, `foreign_keys=ON` | `user_version=2`, rollback khi lỗi | `quoted` | `migrations.py:71`; AGENTS.md |
| NFR-5 | Quality gate | Không test nào bị skip trong suite M-010 | 0 `pytest.skip` | `quoted` | plan §2 P1 (`:77`, cổng kế thừa sang P2) |

## Module gates

Từ Acceptance Index của lean spec (`:21-28`); lệnh là cổng của chính module, không phải AC mới.

| Feature | Cổng (lệnh / fixture) | Negative control |
|---|---|---|
| F-030 | `tests/browser/test_mcp_binding_adapter.py`; fixture server cục bộ + stub JSON-RPC | tắt fixture server (AC-5); kill subprocess (AC-4); DOM lớn (AC-3) |
| F-031 | `pytest tests/explorer/test_crawler_fixture.py`; site 20 trang, 1 trang 500 | trang 500 (AC-5); `max_pages=5` (AC-4); URL alias (AC-3) |
| F-032 | `tests/explorer/test_element_form_fixture.py`; 3 fixture form | hai field cùng role+name (AC-3); form rỗng / input ẩn (AC-5); reload (AC-4) |
| F-033 | `tests/explorer/test_api_capture_har.py`; `site.har` + `openapi.json` | HAR thiếu/thừa operation (AC-1); endpoint 500 (AC-5); 5 id khác nhau (AC-3) |
| F-034 | `tests/explorer/test_flow_graph_samples.py`; 3 luồng mẫu + 1 vòng A→B→A | chu trình A→B→A (AC-2); edge mồ côi (AC-1); link ngoài phạm vi (AC-5) |
| F-035 | `pytest tests/explorer/test_site_model_store.py`; DB v0→2, DB v1→2 | ghi hai lần cùng hash (AC-3); version 3 (AC-2); page mồ côi (AC-5) |

## Constraints & boundaries

- Single local user, không auth/RBAC (Q-04); dữ liệu SiteModel thuộc một `project_id`, không rời máy; bằng chứng ghi ra `~/.ai-qa-test-studio/evidence/` (D-12). `quoted` — `ba/00-lean-spec.md:50`
- Chỉ ghi trong `services/agent-orchestrator` (`app/browser/mcp_binding.py`, `app/explorer/*`, `app/storage/migrations.py`, `tests/browser`, `tests/explorer`); không sửa `docs/intel/**`, `_state.md`, `_evidence.json`. `quoted` — `:51`
- Crawl chỉ theo link cùng origin `entry_url`; không đăng nhập, không vượt captcha, không tải tài nguyên ngoài site. `quoted` — `:52`
- Migration 2 do M-010 append vào ladder M-008 sở hữu; `to_page_id` nullable cho edge ra ngoài phạm vi; FK tới `projects`/`site_models`/`pages`/`flows`. `quoted` — `:53`
