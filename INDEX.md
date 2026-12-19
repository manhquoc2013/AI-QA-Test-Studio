# INDEX — AI QA Test Studio — Chỉ mục Tri thức

> Chỉ mục trung tâm cho con người và AI Agent (RAG / FTS5 / MCP).
> Cặp tài liệu: `INDEX.md` (điều hướng + tra cứu + thuật ngữ) ↔ `KNOWLEDGE_BASE.md` (module chi tiết, mã `KB-xxx`).
> Sinh ngày 2026-11-28 từ dữ liệu thực tế trong workspace (git commit `69fafa7ad`, "Initial commit").
> **Nguồn đặc tả uy quyền:** `docs/MASTER_SPECIFICATION.md` v2.0.0-DETAILED (585 dòng). Tài liệu v1.0 (373 dòng) là bản sơ khai trước đó, còn lưu lại để đối chiếu.

---

## 1. Bản đồ kiến trúc (System Map)

```text
AI-QA-Test-Studio/  (workspace — repo nghiên cứu & đặc tả, chưa có code triển khai)
│
├── INDEX.md  ◄── bạn đang ở đây (chỉ mục tổng)
├── KNOWLEDGE_BASE.md  (module chi tiết: KB-001..KB-016 dự án; KB-101..KB-136 kho tham khảo)
│
├── docs/
│   ├── MASTER_SPECIFICATION.md (v2.0.0-DETAILED)  ◄── NGUỒN UY QUYỀN
│   │     └── Rust (Tauri v2 shell + supervisor) + Python (FastAPI + AgentRuntime nội bộ, 4 vai + TaskStep DAG, SOP JSON Artifact — Q-02 / ADR-007)
│   │         + SQLite WAL/FTS5 + MCP layer; 6 bất biến kiến trúc; 9 bảng DB; 4 intent mode
│   └── AI QA Test Studio — Tài Liệu Thiết Kế & Triển Khai Chi Tiết (Python + Rust).markdown
│         └── Đặc tả v1.0 (bản trước, ít chi tiết hơn — đã bị v2.0 thay thế về nội dung)
│
├── knowledges/  (kho tham khảo — 37 repo, vendored nguyên bản; không track git)
│   ├── agent/
│   │   ├── hermes-agent-main/        ── desktop AI agent (CLI/gateway/TUI/Electron, memory+skills)
│   │   ├── agency-agents-main/       ── bộ sưu tập định nghĩa agent AI chuyên biệt (roster)
│   │   └── agent-desktop/            ── computer use qua Accessibility Tree (CLI, ref)
│   ├── AutoGen/                      ── multi-agent framework (ARCHIVED) — chỉ tham khảo, KHÔNG phải runtime (Q-02 / ADR-007)
│   ├── Meta GPT/                     ── multi-agent theo SOP ("Code = SOP(Team)") — nguồn khái niệm SOP
│   ├── markitdown/                   ── chuyển file (docx/pdf/xlsx…) → Markdown — cho doc ingestion
│   ├── skyvern/                      ── browser automation bằng LLM+CV (Forge) — đối chiếu vision vs POM
│   ├── testsigma-dev/                ── test automation codeless GenAI (5 agent: Generator/Runner/Analyzer/Healer/Optimizer)
│   ├── vibe Kanban/                  ── kanban cho coding agent (Rust+React) — đang SUNSET
│   ├── OpenViking/                   ── context database (filesystem ảo) cho agent
│   ├── awesome-harness-engineering/  ── danh mục harness/pattern cho agent
│   ├── browser-use/                  ── hạ tầng browser agent (Python)
│   ├── mobile-agent-testers/         ── 20 tester AI trên 20 điện thoại (GitHub Actions)
│   ├── FreeHand/                     ── agent harness tối giản (một tool bash)
│   ├── open-suite/                   ── kiểm thử bảo mật web (proxy + ZAP)
│   ├── playwright-cli/               ── CLI Playwright + SKILLS cho coding agent
│   ├── agent-reach/                  ── CLI đọc/tìm nền tảng agent thường không với tới
│   └── skills/                       (20 dự án kỹ thuật/runtime/skills)
│       ├── ai-memory/                ── bộ nhớ dài hạn xuyên agent (handoff typed, wiki markdown)
│       ├── agentmemory/              ── bộ nhớ bền vững xuyên agent (MCP)
│       ├── anthropic-cybersecurity-skills/ ── skill an ninh mạng
│       ├── agent-skills/             ── skill kỹ thuật production (Addy Osmani)
│       ├── anthropics-skills/        ── skill mẫu chính thức Anthropic
│       ├── mattpocock-skills/        ── skill kỹ thuật nhỏ, ghép được
│       ├── automa/                   ── browser automation extension (block workflow)
│       ├── diagram-design/           ── skill vẽ diagram HTML+SVG
│       ├── dify/                     ── nền tảng LLM ops (RAG, workflow engine)
│       ├── ECC/                      ── AI coding plugin: 71 agents, 311 skills, 97 commands
│       ├── Fabric/                   ── framework "patterns" dùng AI cho con người
│       ├── freellmapi/               ── router OpenAI-compatible tự host
│       ├── headroom/                 ── nén ngữ cảnh (context compression) cho agent
│       ├── langgraph/                ── graph-based orchestration stateful (checkpoint)
│       ├── loop-engineering/         ── vòng lặp kỹ thuật cho agent (loop/audit/gate/swarm)
│       ├── midscene/                 ── AI vision E2E testing (web/mobile/desktop)
│       ├── open-webui/               ── self-hosted AI chat UI
│       ├── orca/                     ── điều phối coding agent song song (worktree/remote)
│       ├── ruflo/                    ── agent meta-harness Claude Code/Codex (MCP, swarm, v3)
│       └── scientific-agent-skills/  ── skill khoa học + CSDL
│
├── .ai-kit/
│   └── memory.db                    ── bộ nhớ xuyên phiên của AI Studio (SQLite, ~100 KB)
└── .codegraph/                      ── DB đồ thị mã sinh tự động (codegraph.db ~1.9 GB — không chỉnh tay)
```

---

## 2. Bảng tra cứu nhanh (Master Lookup Table)

| Mã / Chủ đề | Đường dẫn file | Tóm tắt 1 dòng (Core Purpose) | Từ khóa truy xuất | Phụ thuộc |
|---|---|---|---|---|
| INDEX.md | `INDEX.md` | Chỉ mục điều hướng trung tâm của toàn bộ tri thức workspace | `index map glossary conventions` | — |
| KNOWLEDGE_BASE.md | `KNOWLEDGE_BASE.md` | Module chi tiết chuẩn hóa để chunking cho Vector DB/FTS5 | `knowledge-base modules kb-0xx kb-1xx` | INDEX.md |
| MASTER SPECIFICATION v2.0 | `docs/MASTER_SPECIFICATION.md` | Đặc tả kiến trúc v2.0.0-DETAILED: 6 bất biến, 9 bảng SQLite, 4 agent, 4 intent mode, Dual-Loop Self-Healing | `master-spec architecture tauri autogen mcp iso29119 self-healing secret-masker fts5 sqlite` | — |
| TK v1.0 (bản trước) | `docs/AI QA Test Studio — Tài Liệu Thiết Kế & Triển Khai Chi Tiết (Python + Rust).markdown` | Đặc tả v1.0 sơ khai — đã bị v2.0 thay thế về nội dung, giữ để đối chiếu lịch sử | `v1.0 legacy design` | MASTER SPEC |
| KB-001..KB-016 | `KNOWLEDGE_BASE.md#phần-a` | Phân rã MASTER SPEC v2.0 thành 16 module đọc hiểu | `kb-001 … kb-016` | MASTER SPEC v2.0 |
| KB-101..KB-136 | `KNOWLEDGE_BASE.md#phần-b` | Phân rã dự án tham khảo trong `knowledges/` (trừ `freellmapi`, chưa có KB) | `kb-101 … kb-136 reference vendored` | kho `knowledges/` |
| Bộ nhớ AI Studio | `.ai-kit/memory.db` | Bộ nhớ xuyên phiên của AI Studio (workspace) — không phải tài liệu dự án | `ai-kit memory sqlite` | — |
| Code graph (sinh tự động) | `.codegraph/codegraph.db` | DB đồ thị mã do công cụ sinh — artifact lớn, không đọc thủ công | `codegraph generated db` | — |
| KB-101 — Skyvern | `knowledges/skyvern/` | Tự động hóa trình duyệt bằng LLM + Computer Vision (Forge, workflow) | `skyvern browser-automation llm-agent forge vision` | (chi tiết KB-101) |
| KB-102 — Hermes Agent | `knowledges/agent/hermes-agent-main/` | Desktop AI agent: CLI/gateway(~20 nền tảng)/TUI/Electron, memory+skills, FTS5 search | `hermes desktop-agent memory skills gateway` | (chi tiết KB-102) |
| KB-103 — Agency Agents | `knowledges/agent/agency-agents-main/` | Bộ sưu tập định nghĩa agent AI chuyên biệt (roster) cài vào Claude Code/Cursor/Codex… | `agency roster agents integrations` | (chi tiết KB-103) |
| KB-104 — AutoGen | `knowledges/AutoGen/` | Multi-agent framework sự kiện-điều khiển (Python/.NET) — ARCHIVED; KHÔNG được chọn làm orchestrator (Q-02 / ADR-007: `AgentRuntime` nội bộ) | `autogen actor-model agentchat mcp archived` | (chi tiết KB-104) |
| KB-105 — MetaGPT | `knowledges/Meta GPT/` | Multi-agent theo SOP, "Code = SOP(Team)" — nguồn khái niệm SOP Artifacts | `metagpt sop role action team` | (chi tiết KB-105) |
| KB-106 — MarkItDown | `knowledges/markitdown/` | Chuyển file (docx/pdf/xlsx/…) → Markdown + MCP server | `markitdown conversion mcp docx pdf xlsx` | (chi tiết KB-106) |
| KB-107 — RUFLO | `knowledges/skills/ruflo/` | Agent meta-harness cho Claude Code/Codex (MCP, swarm, v3, plugins) | `ruflo agent-harness mcp swarm plugins` | (chi tiết KB-107) |
| KB-108 — Orca | `knowledges/skills/orca/` | Điều phối nhiều coding agent song song, mỗi agent một worktree (chat/terminal/cloud) | `orca orchestrator parallel-agents worktree remote` | (chi tiết KB-108) |
| KB-109 — Dify | `knowledges/skills/dify/` | Nền tảng LLM ops: workflow engine, RAG, agents, observability | `dify workflow rag llm-platform` | (chi tiết KB-109) |
| KB-110 — ECC | `knowledges/skills/ECC/` | AI coding plugin: 71 agents, 311 skills, 97 commands, hooks (TDD ≥80%) | `ecc coding-plugin agents skills tdd` | (chi tiết KB-110) |
| KB-111 — Fabric | `knowledges/skills/Fabric/` | Framework "patterns" crowdsourced dùng AI cho con người | `fabric patterns prompts ai` | (chi tiết KB-111) |
| KB-112 — Midscene | `knowledges/skills/midscene/` | AI vision E2E testing bằng ngôn ngữ tự nhiên (web/mobile/desktop) | `midscene ai-testing ui-automation vision yaml` | (chi tiết KB-112) |
| KB-113 — Headroom | `knowledges/skills/headroom/` | Lớp nén ngữ cảnh cho AI agent (giảm token đầu vào) | `headroom context-compression token-saving` | (chi tiết KB-113) |
| KB-114 — Loop Engineering | `knowledges/skills/loop-engineering/` | Vòng lặp kỹ thuật cho agent (loop, goal, gate, swarm…) | `loop goal gate audit worktree` | (chi tiết KB-114) |
| KB-115 — LangGraph | `knowledges/skills/langgraph/` | Graph-based orchestration stateful + checkpointing | `langgraph graph state checkpoint` | (chi tiết KB-115) |
| KB-116 — ai-memory | `knowledges/skills/ai-memory/` | Bộ nhớ dài hạn xuyên agent (handoff typed, wiki markdown) | `ai-memory memory handoff mcp` | (chi tiết KB-116) |
| KB-117 — Automa | `knowledges/skills/automa/` | Extension tự động hóa trình duyệt bằng workflow block | `automa browser workflow extension` | (chi tiết KB-117) |
| KB-118 — Open WebUI | `knowledges/skills/open-webui/` | Nền tảng AI self-hosted, offline (Ollama / OpenAI-compatible) | `open-webui chat self-hosted ollama` | (chi tiết KB-118) |
| KB-119 — Vibe Kanban | `knowledges/vibe Kanban/` | Kanban điều phối coding agent (Rust + React, local/remote) — SUNSET | `kanban rust react relay coding-agents` | (chi tiết KB-119) |
| KB-120 — Testsigma | `knowledges/testsigma-dev/` | Test automation codeless GenAI — 5 agent (Generator/Runner/Analyzer/Healer/Optimizer) | `testsigma test-automation codeless self-healing agent` | (chi tiết KB-120) |
| KB-121 — OpenViking | `knowledges/OpenViking/` | Context database (filesystem ảo) cho AI agent | `openviking context-database viking rag` | (chi tiết KB-121) |
| KB-122 — Awesome Harness Engineering | `knowledges/awesome-harness-engineering/` | Danh mục mẫu hình harness cho AI agent | `harness-engineering evals memory mcp` | (chi tiết KB-122) |
| KB-123 — Browser Use | `knowledges/browser-use/` | Hạ tầng browser agent mã nguồn mở | `browser-use playwright llm agent` | (chi tiết KB-123) |
| KB-124 — Anthropic Cybersecurity Skills | `knowledges/skills/anthropic-cybersecurity-skills/` | 818 skill an ninh mạng theo 6 framework | `cybersecurity skills mitre nist` | (chi tiết KB-124) |
| KB-125 — Diagram Design | `knowledges/skills/diagram-design/` | Skill vẽ diagram HTML + SVG tự chứa | `diagram svg html skill` | (chi tiết KB-125) |
| KB-126 — Scientific Agent Skills | `knowledges/skills/scientific-agent-skills/` | 177 skill khoa học + 100+ CSDL | `science skills bioinformatics` | (chi tiết KB-126) |
| KB-127 — agentmemory | `knowledges/skills/agentmemory/` | Bộ nhớ bền vững cho coding agent (MCP) | `agentmemory memory mcp hooks` | (chi tiết KB-127) |
| KB-128 — mobile-agent-testers | `knowledges/mobile-agent-testers/` | 20 tester AI trên 20 điện thoại song song (GitHub Actions) | `mobile-testing ios android persona claude` | (chi tiết KB-128) |
| KB-129 — agent-skills | `knowledges/skills/agent-skills/` | Skill kỹ thuật production cho coding agent (Addy Osmani) | `agent-skills sdlc tdd review` | (chi tiết KB-129) |
| KB-130 — anthropics/skills | `knowledges/skills/anthropics-skills/` | Skill mẫu chính thức Anthropic (Agent Skills) | `anthropic skills docx pdf mcp-builder` | (chi tiết KB-130) |
| KB-131 — mattpocock/skills | `knowledges/skills/mattpocock-skills/` | Skill kỹ thuật nhỏ, ghép được | `mattpocock skills grilling tdd` | (chi tiết KB-131) |
| KB-132 — FreeHand | `knowledges/FreeHand/` | Agent harness tối giản, để model tự quyết | `freehand harness bash agent` | (chi tiết KB-132) |
| KB-133 — Open Suite | `knowledges/open-suite/` | Bộ kiểm thử bảo mật web (proxy + ZAP, AGPL-3.0) | `open-suite zap proxy security mcp` | (chi tiết KB-133) |
| KB-134 — agent-desktop | `knowledges/agent/agent-desktop/` | Computer use qua Accessibility Tree, không screenshot | `agent-desktop a11y computer-use cli` | (chi tiết KB-134) |
| KB-135 — playwright-cli | `knowledges/playwright-cli/` | CLI Playwright + SKILLS cho coding agent | `playwright-cli skills browser` | (chi tiết KB-135) |
| KB-136 — Agent Reach | `knowledges/agent-reach/` | CLI cho agent đọc/tìm trên nhiều nền tảng | `agent-reach cli youtube github` | (chi tiết KB-136) |
| freellmapi (chưa có KB) | `knowledges/skills/freellmapi/` | Router OpenAI-compatible tự host | `freellmapi openai-compatible router` | kho `knowledges/` |

---

## 3. Danh mục thuật ngữ & Quy ước (Glossary & Conventions)

> Nguồn: MASTER SPECIFICATION v2.0.0-DETAILED (trừ khi ghi chú). Mã trạng thái/giá trị là chuẩn định danh — khi triển khai phải giữ nguyên tên.

### 3.1. Trạng thái (States) & Giá trị chuẩn

| Nhóm | Giá trị | Ý nghĩa |
|---|---|---|
| **Binding** (`binding_status`) | `UNBOUND` | Mới sinh từ chat/tài liệu, chưa ánh xạ selector/script |
| | `BOUND` | Đã ánh xạ phần tử UI và sinh/gắn script |
| **Review** (`review_flag`) | `VERIFIED` | Khớp rõ yêu cầu/tài liệu |
| | `ASSUMPTION_NEEDS_REVIEW` | Có phần suy diễn từ chat/spec mơ hồ, QA phải xác nhận |
| **last_run_status** (test_cases) | `PENDING` → `PASSED` / `FAILED` / `HEALED` / `SKIPPED` | Kết quả chạy gần nhất của một case |
| **status** (execution_runs) | `RUNNING` / `PASSED` / `FAILED` / `HEALED` / `TIMEOUT` / `CANCELLED` | Trạng thái một lần chạy (run) |
| **Agent status** (WebSocket) | `IDLE`, `THINKING`, `CALLING_TOOL`, `HEALING`, `WAITING_APPROVAL` | Trạng thái realtime từng agent |
| **Session mode** (WebSocket) | `CHAT`, `SPEC`, `SYNC_BIND`, `RUN_SUITE` | Chế độ phiên (`session.started`) |
| **Intent mode** (Intent Router) | `CHAT_QUICK_CASE` / `DOC_INGEST_AND_GENERATE` / `SYNC_AND_AUTOMATE` / `EXECUTE_AND_HEAL` | 4 luồng tiếp nhận (§3) |
| **loop_tier** (healing_patches) | `RUN_LOOP_065` / `PERSIST_DIFF_085` | Ngưỡng self-healing: chạy-thử vs đề-xuất-diff |
| **approval_status** (healing_patches) | `PENDING_APPROVAL` / `APPLIED` / `REJECTED` | Trạng thái duyệt bản vá |

### 3.2. Enum dữ liệu (Enums)

| Trường | Giá trị hợp lệ |
|---|---|
| `test_type` (TestCase) | `functional`, `negative`, `boundary`, `security`, `integration`, `regression` |
| `priority` (TestCase) | `Critical`, `High`, `Medium`, `Low` |
| `source_type` (source_documents) | `chat`, `markdown`, `docx`, `pdf`, `xlsx`, `openapi`, `code`, `image` |
| `target_framework` (projects) | mặc định `playwright-python`; sinh POM hỗ trợ `playwright-python` / `playwright-ts` / `playwright-dotnet` |
| `runner_type` (execution_runs) | — (pytest / dotnet test / playwright test qua `run_tests`) |

### 3.3. Ngưỡng & Hằng số (Thresholds & Constants)

| Hằng số | Giá trị | Nơi áp dụng |
|---|---|---|
| Batch size Auto-Continuation | `15–25` test cases / lần gọi | Sinh test từ tài liệu lớn (§3 Bước 3) |
| Healing — RUN RECOVERY | `0.65 ≤ confidence < 0.85` | Thử lại trong phiên, đánh dấu `HEALED`, không ghi đè file |
| Healing — PERSIST DIFF | `confidence ≥ 0.85` | Sinh Unified Diff → `healing_patches` (`PENDING_APPROVAL`) |
| Healing — không tự sửa | `confidence < 0.65` | Giữ `FAILED`, xuất bằng chứng |
| A11y snapshot limit | `120–150` interactive elements / snapshot | Rút gọn DOM (§6.1) |
| JSON retry | tối đa `2` lần retry parse | Khi model trả JSON vỡ (§7.2) |
| UI hiệu năng | `500+` test cases vẫn mượt | Checklist vận hành (§12) |
| Viewport | `100vh`, không nested scroll | UI 3 cột (§8) |
| SQLite | `WAL`, `synchronous=NORMAL`, `foreign_keys=ON`, `busy_timeout=5000` | PRAGMA bắt buộc (§4.1) |
| FTS5 tokenizer | `unicode61 remove_diacritics 2` | Tokenizer bỏ dấu tiếng Việt (§4.1) |

### 3.4. Định danh & Tiền tố (Naming & IDs)

| Quy ước | Ví dụ | Ghi chú |
|---|---|---|
| `project_id` | `proj-web-portal` | ID dự án |
| `story_id` / `code` | `ST-AUTH-01` | Tiền tố `ST-` + miền |
| `scenario_id` / `code` | `SC-AUTH-01-02` | Tiền tố `SC-` |
| `case_id` / `code` | `TC-AUTH-005` | Tiền tố `TC-` |
| `run_id` | (id bảng `execution_runs`) | Định danh một lần chạy, gom bằng chứng |
| Mã tham chiếu A11y | `[e1]`, `[e2]`, … | Chỉ mục ngắn cho node trong Accessibility Tree rút gọn |
| Placeholder bí mật | `[REDACTED_API_KEY]`, `[REDACTED_JWT]`, `[REDACTED_PASSWORD]`, `[REDACTED_CONN_STR]`, `[REDACTED_PRIVATE_KEY]` | Đầu ra `SecretMasker` |
| source_ref | `docs/SRS_Checkout.md#3.2` (v1.0) | Trỏ đoạn nguồn; v2.0 dùng bảng `source_documents` + `source_doc_id` |
| sop_version | `"1.0"` | Trường version trong SOP Artifact JSON |

### 3.5. Schema dữ liệu (SQLite — 9 bảng)

`projects` · `source_documents` · `document_chunks` · `document_chunks_fts` (virtual FTS5) · `test_stories` · `test_scenarios` · `test_cases` · `execution_runs` · `healing_patches` + 4 index (`idx_cases_scenario`, `idx_cases_binding`, `idx_cases_run_status`, `idx_runs_project`). Chi tiết: KB-007.

Chunk FTS5 lưu kèm: `doc_id`, `section_path`, `content`, `token_estimate`, `fts5_rowid`.

### 3.6. File chuẩn của gói bằng chứng (Evidence Package)

Theo `run_id` + `case_id`: `screenshot.png` · `a11y_snapshot.json` · `runner_log.txt` (đã lọc + che) · `patch.diff` (nếu có).

### 3.7. Thành phần & tên file chuẩn (Components)

| Thành phần | Đường dẫn (monorepo §9) |
|---|---|
| `OrchestratorAgent` | `services/agent-orchestrator/app/agents/orchestrator.py` |
| `TestArchitectAgent` | `app/agents/test_architect.py` |
| `BrowserCoderAgent` | `app/agents/browser_coder.py` |
| `RunnerHealerAgent` | `app/agents/runner_healer.py` |
| `IntentRouter` / `Chunker` / parsers | `app/ingestion/{intent_router.py, chunker.py, parsers/}` |
| `SecretMasker` | `app/security/secret_masker.py` |
| SOP & HealingPatch models | `app/schemas/sop_models.py` (Pydantic v2) |
| SQLite + FTS5 | `app/storage/{db.py, repository.py}` |
| REST + WebSocket bridge | `app/api/server.py` |
| `qa-runner-mcp` / `qa-workspace-mcp` | `crates/qa-runner-mcp`, `crates/qa-workspace-mcp` (Rust) |
| `qa-core-py` (tùy chọn) | `crates/qa-core-py` (PyO3) |
| Desktop UI | `apps/desktop-ui/` (Tauri v2 + React/TS) + `src-tauri/src/{main.rs, supervisor.rs, commands.rs}` |

### 3.8. Công cụ MCP (v2.0 §10.2)

- **`@playwright/mcp`** — điều hướng, click/fill/select, screenshot, Accessibility Tree rút gọn.
- **`qa-runner-mcp`** — `run_tests` (`timeout_sec`, trả `exit_code` + kết quả từng case + đường dẫn bằng chứng); `collect_evidence`.
- **`qa-workspace-mcp`** — `list_files` / `read_file` (chặn path traversal ra ngoài workspace); `preview_diff` / `apply_patch` (kiểm checksum file trước khi ghi).

### 3.9. Chuẩn & Mô hình tham chiếu

- **ISO/IEEE 29119** — chuẩn sinh Story/Scenario/Case; mỗi TestCase phải có tối thiểu `case_id`, `title`, `objective`, `test_type`, `priority`, `preconditions`, `test_data`, `steps`, `postconditions`, `binding_status`, `review_flag`.
- **POM (Page Object Model)** — sinh mã test; locator ưu tiên `get_by_role` / `get_by_test_id` / `get_by_label` / `get_by_placeholder`.
- **Accessibility Tree rút gọn** — chỉ giữ `role`, `name`, `testId`, trạng thái (`disabled/checked/expanded/required`) + `[eN]`; loại bỏ `script`/`style`/`svg` rỗng/`aria-hidden`/kích thước 0×0.
- **SQLite WAL + FTS5** — lưu trữ và tìm kiếm toàn văn (tokenizer bỏ dấu).
- **AutoGen** — khung điều phối agent (lưu ý: đã ARCHIVED, xem KB-104).

---

## 4. Gaps / Cần làm rõ

### 4.1. Gaps của dự án (từ MASTER SPEC v2.0)
1. **Chưa có code triển khai:** toàn bộ monorepo §9 là đề xuất; workspace chỉ chứa tài liệu + kho tham khảo. Dự án ở giai đoạn đặc tả.
2. **Công thức `heal_confidence`** (confidence ∈ [0,1]) không được mô tả cách tính — chỉ có ngưỡng.
3. **`runner_type`** trong `execution_runs` không có enum liệt kê chính thức.
4. **Payload chi tiết** từng WebSocket event chưa có schema đầy đủ.
5. **Cấu hình phân tầng model** (model nào cho tác vụ nào) chưa xác định.
6. **Đường dẫn lưu bằng chứng** (`evidence_dir` ghi đâu trên đĩa) chưa quy định.
7. **~~Không nhất quán tên tài liệu gốc~~ — ĐÃ XỬ LÝ bởi Q-08 (M-001/F-001):** tên chuẩn là `docs/MASTER_SPECIFICATION.md` (đổi tên thực thi ở commit `b209f57d5`); tham chiếu trong tài liệu sản phẩm đã được quét và chỉ còn trỏ tên chuẩn này.
8. **Chưa có `AGENTS.md`** ở gốc workspace — nên chạy `/init` để ghi lại build/test/lint và quy ước thực tế.

### 4.2. Gaps của kho tham khảo (knowledges/)
9. **Không có chỉ mục chung** cho 37 repo (được lấp một phần bằng tài liệu này và KB-101..KB-136); mỗi dự án giữ LICENSE và hướng dẫn agent riêng. `freellmapi` chưa có module KB.
10. **Không có code nội bộ nào** tham chiếu/import các dự án tham khảo — mọi liên hệ là đề xuất đối chiếu.
11. `.codegraph/codegraph.db` (~1.9 GB + `-wal` ~613 MB) là artifact sinh tự động, không có tài liệu tái tạo.
12. Vài repo trạng thái đặc biệt: **AutoGen archived** (KB-104), **Vibe Kanban sunsetting** (KB-119), **Testsigma** là bản nguồn `-dev`, **FreeHand alpha không sandbox** (KB-132), **Open Suite AGPL-3.0** (KB-133).
