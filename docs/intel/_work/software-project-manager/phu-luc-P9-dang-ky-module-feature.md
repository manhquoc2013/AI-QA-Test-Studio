---
title: "Phụ lục P9 — Đăng ký module/feature cho 6 mục tiêu tối ưu"
date: 2026-12-22
scope: "AI-QA-Test-Studio — 4 module mới M-032..M-035 (9 feature F-108..F-116) + 14 feature lane-bearing mở rộng trên 13 module hiện có (F-105..F-107, F-117..F-127)"
triage: "docs/intel/_intake/TRI-1797929801218-4563.json (C3 full_pipeline; supersedes TRI-1797929455495-6a10)"
summary: "Bản đồ đăng ký P9 từ rà soát kiến trúc 2026-12-22; trạng thái thi hành; thứ tự dispatch theo phụ thuộc; cảnh báo lane-fit, schema v10 và thư viện xuất tài liệu."
---

# Phụ lục P9 — Đăng ký 6 mục tiêu tối ưu vào SDLC

Nguồn đề xuất: `reports/AI-QA-Test-Studio-6748236e4895/ra-soat-kien-truc-va-de-xuat-toi-uu-2026-12-22.md`.
Triage: `docs/intel/_intake/TRI-1797929801218-4563.json` (`change_type=scope_expansion`, `change_class=C3`, `handling=full_pipeline`, 44 edit-target files, `dev_footprint=backend`, supersedes `TRI-1797929455495-6a10`).

> Ghi chú quyền ghi: seat `software-project-manager` của phiên scaffold chỉ được ghi `docs/JOURNAL.md`, `docs/modules/**/issues/*.md`, `docs/intel/_work/software-project-manager/*.md` và thư mục scratch phiên. Vì vậy phụ lục này nằm ở `docs/intel/_work/software-project-manager/` thay vì thư mục reports; chưa cập nhật `docs/MODULE_PLAN.md` §1.5 (ngoài grant ghi).

## 0. Trạng thái thi hành (2026-12-22)

| Hạng mục | Trạng thái | Bằng chứng |
|---|---|---|
| Đăng ký 4 module mới | **XONG** | `ai-kit-scaffold target=module` trả `M-032..M-035` (`current-stage: engineering-business-analyst`); `ai-kit verify --module M-032..M-035` → 0 findings; `ai-kit query --preset modules-by-ids --ids M-032,M-033,M-034,M-035` → 4 dòng status `proposed` |
| Đăng ký 9 feature trong module mới | **XONG** | `ai-kit-scaffold target=feature` (không triage ⇒ plain spec-slice thuộc lane module) → `F-108..F-116`; `ai-kit query --preset module-features --module M-032` → F-108, F-109 `proposed` |
| Đăng ký 14 feature mở rộng trên 13 module hiện có | **XONG** | `ai-kit-scaffold target=feature` + triage ⇒ lane-bearing (`_state.md` riêng), `current-stage: engineering-business-analyst` → `F-105..F-107`, `F-117..F-127`; `ai-kit resolve --kind feature --id F-106` → `docs/modules/M-002-core-storage/_features/F-106-suite-storage-v9` |
| Chạy stage BA → released | **CHƯA BẮT ĐẦU** | Mọi claim key dừng ở `engineering-business-analyst`. Session scaffold bị engine ràng buộc `M-001`; `sdlc_claim M-032` bị từ chối: *"This session is bound to M-001; one orchestrator session drives ONE module, across its releases too. You cannot dispatch another orchestrator yourself; M-032 is a separate orchestrator dispatch the build lead owns"*. **Build lead phải dispatch riêng một orchestrator session cho mỗi claim key ở §1/§2.** |
| Thay đổi mã nguồn / test gate | **CHƯA CÓ** | Chưa sửa file mã nguồn nào; chưa chạy pytest/ruff/check_layers/cargo/node/tsc |
| Projection | Đã thấy bản ghi mới | Không cần rebuild cho bước đăng ký (query trả M-032..M-035 + F-108/F-109); rebuild theo quy ước sau khi trạng thái stage đổi |

## 1. Module mới (mỗi module = 1 orchestrator session, claim key `M-NNN`)

| Module | Slug | Risk | Phụ thuộc (module) | Feature (plain, thuộc lane module) | Phạm vi chính / edit-target |
|---|---|---|---|---|---|
| **M-032** | `test-suite-assertion` | **L** (queue có security design/review + evidence auditor) | M-002, M-011, M-020 | F-108 TestSuite Entity & Suite Runs; F-109 Reusable Assertion Library | Thực thể `TestSuite` + `suite_cases`, `POST /suites/{id}/run` → Campaign (mục 1); thư viện assertion: mở rộng `Assertion`/`AssertionKind` trong `app/schemas/test_artifact.py` (seam claim, class `Assertion` dòng 25), codegen `app/generator/{case,script,api_test,canonical}.py`, `app/browser/pom_codegen.py`; package mới `app/suites/` |
| **M-033** | `test-document-export` | M | M-011, M-013, M-015, M-020 | F-110 ISO 29119 Test Document Export; F-111 Video Evidence Report Embedding | Xuất Markdown/DOCX/PDF/XLSX chuẩn ISO 29119 từ `test_cases`/`test_scenarios`/last_run_status/evidence (mục 4); nhúng `<video>` vào HTML report (`app/evidence/report.py`, `campaign_report.py`), cờ `evidence.video.enabled` |
| **M-034** | `model-router` | M | M-004, M-016, M-028, M-029 | F-112 Role-Tier Model Router; F-113 Model Recommendation & Cost Scoring | Router theo tầng: `normalize_role` + `app/agents/complexity.py` + role catalog + usage/cost ledger (mục 5); engine chấm điểm `cost`/`error_rate`/`quality` → gợi ý đổi model |
| **M-035** | `self-learning` | M | M-011, M-013, M-030 | F-114 Coverage-Gap Case Synthesis; F-115 Misunderstanding Detection Evaluator; F-116 Recurrent Failure Optimizer | Đóng vòng `coverage MISSING` → sinh case bù; Evaluator (M-030) chấm bằng **model khác model sinh**; tối ưu lỗi lặp locator/logic/data (mục 6); package mới `app/learning/` |

## 2. Feature mở rộng trên module hiện có (lane-bearing, mỗi lane = 1 orchestrator session)

| Claim key | Feature | Mục tiêu | Risk | Phụ thuộc | Edit-target chính |
|---|---|---|---|---|---|
| `M-010/F-105` | Context-aware Crawler & Generated Test Suite (`context-aware-crawler`) | 2 | M | M-032 | `app/explorer/{crawler,element_model,api_capture,flow_graph,store}.py`: tự điền form, bắt `field_rule` (required/pattern/maxlength/options), ghi `edge`/`api_op`; đổ vào SiteModel → sinh bộ test |
| `M-002/F-106` | TestSuite Storage & Schema v10 (`suite-storage-v9`) | 1 | **L** | — | `app/storage/migrations.py` (**v9→v10**, xem §6.1), `app/storage/db.py`, repository + model `test_suites`, `suite_cases`; `app/schemas/sop_models.py` nếu cần |
| `M-011/F-107` | Coverage Oracle Constrained Generation (`coverage-oracle-generation`) | 3, 6 | M | M-032 | `app/generator/coverage.py`, `app/generator/scenario.py`: ràng buộc ≥1 happy + N negative + boundary + exception cho `flow_rule`; ≥2 case cho `field_rule`; 2xx + lỗi cho `api_op`; dùng `coverage.py` làm oracle; xuất `MISSING` cho M-035 |
| `M-004/F-117` | Dynamic Agent Planning (Orchestrator) (`dynamic-agent-planning`) | 3 | M | — | `app/agents/orchestrator.py`: plan động trước khi tạo `TaskStep` DAG; lưu plan vào project memory (M-023) |
| `M-013/F-118` | Video Evidence Capture (`video-evidence-capture`) | 4 | M | — | `app/evidence/store.py`, runner/campaign wiring: `record_video_dir`, lưu `.webm` theo `run_id/case_id`, manifest evidence (cờ `evidence.video.enabled`) |
| `M-013/F-119` | Recurrent Failure Self-Healing (`recurrent-failure-healing`) | 6 | M | — | self-healing/runner healer: phân loại lỗi lặp locator/logic/data; locator → healing hiện có; logic/data → đề xuất patch bước/dữ liệu (mở rộng `healing_patches`) |
| `M-016/F-120` | Tier Routing in LLM Factory (`tier-routing-factory`) | 5 | M | M-034 | `app/llm/factory.py`, `binding_resolver.py`, `adapter.py`: resolve model theo tầng qua router; giữ `FallbackClient`, SecretMasker, budget guard |
| `M-020/F-121` | Test Suite & Assertion Workbench UI (`suite-assertion-ui`) | 1 | M | M-032, F-106 | `apps/desktop-ui`: node "Bộ test" trong Test Explorer, kéo-thả case vào suite, nút Run Suite, badge assertion trong form ISO 29119, mục gợi ý model (mục 5). **Xem cảnh báo lane-fit §6.3** |
| `M-021/F-122` | Mobile E2E Context Scan & Suite (`mobile-e2e-scan`) | 2 | M | M-032 | `app/targets/{android,core,ios,mobile_evidence,web}.py`: scan app Android qua ADB/UIAutomator → SiteModel → sinh suite (nghiệm thu E2E); iOS F-076 vẫn hoãn (cần macOS runner) |
| `M-022/F-123` | Desktop Accessibility Scan & Suite (`desktop-e2e-scan`) | 2 | M | M-032 | `app/targets/desktop.py`: quét app native qua accessibility tree (≤150 node) → SiteModel → sinh suite |
| `M-025/F-124` | Vision-Assisted Target Scan (`vision-assisted-scan`) | 2 | M | F-122, F-123 | `app/vision/*` + hook target: vision fallback (grounding/budget/redact hiện có) cho luồng quét mobile/desktop |
| `M-028/F-125` | Role Catalog Tier & Complexity Inputs (`role-catalog-tier-inputs`) | 5 | M | — | `app/agents/catalog.py`, `profiles.py`, `prompts.py`: `normalize_role` → tầng, tín hiệu complexity cho router; giữ tương thích profile cũ |
| `M-029/F-126` | Usage & Cost Ledger by Routing Tier (`usage-tier-cost-ledger`) | 5 | M | — | `app/llm/usage.py`: gắn tier/role vào ledger; tổng hợp `cost_per_token`, `error_rate` theo (role, model) cho chấm điểm |
| `M-030/F-127` | Cross-Model Evaluator for Misunderstanding Detection (`evaluator-cross-model`) | 6 | M | — | `app/evaluation/*`: evaluator dùng model khác model sinh đối chiếu case ↔ intent/requirement (FTS5); verdict thấp → `ASSUMPTION_NEEDS_REVIEW` + đề xuất tái sinh |

Tổng: **18 claim key** (4 module + 14 feature lane) / 23 feature mới `F-105..F-127` (9 plain + 14 lane-bearing), phủ đủ 13 module mở rộng: M-002, M-004, M-010, M-011, M-013, M-016, M-020, M-021, M-022, M-025, M-028, M-029, M-030.

## 3. Thứ tự dispatch theo phụ thuộc

Mỗi dòng dưới đây là **một orchestrator session riêng** (engine: một session chỉ claim một module/feature-lane, kể cả sau release). Chạy song song các lane file-disjoint trong cùng đợt.

| Đợt | Claim key | Ghi chú |
|---|---|---|
| **0** (độc lập, mở ngay) | `M-002/F-106` (L) | Chủ sở hữu duy nhất `migrations.py`; land **v9→v10** trước mọi lane cần bảng suite |
| | `M-028/F-125` | Nguồn tín hiệu role/tier cho M-034 |
| | `M-029/F-126` | Nguồn tín hiệu cost/error_rate cho M-034/F-113 |
| | `M-004/F-117` | `orchestrator.py` tách biệt |
| | `M-013/F-118` | `evidence/store.py` — chặn M-033/F-111 |
| | `M-030/F-127` | `app/evaluation/*` — chặn M-035/F-115 |
| | `M-013/F-119` | Self-healing (độc lập) |
| **1** | `M-032` (L, F-108+F-109) | Cần `M-002/F-106` land trước; tạo `app/suites/` + mở rộng schema/generator |
| | `M-034` (F-112+F-113) | Cần `M-028/F-125`, `M-029/F-126` |
| **2** | `M-011/F-107` | Cần `M-032` (assertion library + generator đã land) |
| | `M-010/F-105` | Cần `M-032` (sinh bộ test) |
| | `M-020/F-121` | Cần `M-032` + `M-002/F-106` (xem §6.3) |
| | `M-021/F-122` | Cần `M-032` |
| | `M-022/F-123` | Cần `M-032` |
| | `M-016/F-120` | Cần `M-034` (router API) |
| | `M-033` (F-110+F-111) | Cần `M-013/F-118` |
| **3** | `M-025/F-124` | Cần `M-021/F-122` + `M-022/F-123` (cùng chạm `app/targets/*`) |
| | `M-035` (F-114+F-115+F-116) | Cần `M-011/F-107`, `M-013/F-119`, `M-030/F-127`, `M-034` (chọn model khác model sinh) |

## 4. Điểm va chạm file cần tuần tự hóa

| File / vùng | Lane sở hữu | Cảnh báo |
|---|---|---|
| `app/storage/migrations.py` | `M-002/F-106` | **Chỉ một lane** được chạm; mọi bảng P9 (tối thiểu `test_suites`, `suite_cases`) phải gom vào **một bước v9→v10** trước khi F-106 land — BA/design của M-032/M-033/M-034/M-035 phải chốt nhu cầu bảng trước đó |
| `app/generator/*` | `M-032` (case/script/api_test/canonical) vs `M-011/F-107` (coverage/scenario) | File rời nhau nhưng cùng package; M-011/F-107 sau M-032 |
| `app/evidence/*` | `M-013/F-118` (store/capture) vs `M-033` F-111 (report embedding) | M-033 sau F-118 |
| `app/llm/*` | `M-029/F-126` (usage.py) → `M-034` (router) → `M-016/F-120` (factory/binding/adapter) | Đúng thứ tự đợt 0 → 1 → 2 |
| `app/targets/*` | `M-021/F-122` (android/core/ios/mobile_evidence/web) vs `M-022/F-123` (desktop) | File rời nhau — có thể song song; `M-025/F-124` sau cả hai |
| `app/agents/*` | `M-004/F-117` (orchestrator), `M-028/F-125` (catalog/profiles/prompts), `M-013/F-119` (healing), `M-030/F-127` (evaluator) | File rời nhau; không có lane nào chạm chéo |
| `app/schemas/test_artifact.py` | `M-032` (F-109) | Seam claim của triage; chỉ M-032 chạm |

## 5. Cổng kiểm chứng mỗi lane (theo `AGENTS.md`)

- Python test: `python -m pytest <đúng file test> -q` (cwd `services/agent-orchestrator`; runner trực tiếp, file cụ thể, ≤32 file/lần).
- Python lint: `python -m ruff check app tests`.
- Bất biến tầng: `python scripts/check_layers.py`.
- UI (`M-020/F-121`): `npm run typecheck --prefix apps/desktop-ui`, `node --test <file>`, `npm run build` — cần `apps/desktop-ui/node_modules` (cần mạng `npm ci` nếu chưa có).
- Rust: `cargo test --workspace` (+ `cargo fmt --check`, `cargo clippy --workspace --all-targets -- -D warnings`) nếu chạm Rust — P9 dự kiến không chạm Rust.
- SDLC gate mỗi module: `ai-kit sdlc gate --module M-0xx --scope white_box`; `sdlc_stage_done` chạy preflight gate; release qua `sdlc_release status=done` của orchestrator giữ claim.
- Sau khi trạng thái đổi: rebuild projection theo quy ước workspace (`scripts/rebuild-projection.ps1`).
- Bắt buộc xuyên suốt: SecretMasker trước mọi lời gọi LLM (router, evaluator cross-model, sinh case bù); D-10 chỉ đọc `knowledges/` (testsigma, skyvern/browser-use, orca/dify, langgraph, awesome-harness-engineering — không copy mã); mặc định opt-in tắt cho mọi cờ mới; tương thích ngược khi không có settings P9.

## 6. Quyết định mở / cảnh báo cho build lead

1. **Migration là v9→v10, không phải v9.** Hiện `services/agent-orchestrator/app/storage/migrations.py:36` có `SCHEMA_VERSION = 9` (v8→v9 đã land bởi M-023/F-081). Feature `M-002/F-106` được mint với slug `suite-storage-v9` — **giữ slug**, nhưng BA/design phải ghi rõ phạm vi = **một bước `v9→v10`, `SCHEMA_VERSION=10`** và cập nhật các test pin version (≥8 file tham chiếu `SCHEMA_VERSION`).
2. **Thư viện xuất tài liệu chưa có trong `pyproject.toml`.** `python-docx` / `reportlab` / `weasyprint` / `openpyxl` đều không được khai báo trong `services/agent-orchestrator/pyproject.toml`. M-033/F-110 phải chọn: thêm dependency có pin (cần cài/mạng) hay tự sinh OOXML (DOCX/XLSX = ZIP+XML, làm được bằng stdlib) + PDF tối giản; quyết định này thuộc build lead/owner vì ảnh hưởng supply chain và gate.
3. **Lane-fit của `M-020/F-121`.** Triage có `dev_footprint=backend` (44 edit-target không có `apps/desktop-ui`), nên lane nhận `engineering-backend-developer-wave-1` — không có frontend wave. Nếu F-121 thực sự sửa UI React/TS, build lead cần bổ sung triage có edit-target UI hoặc refit lane (`ai-kit-state-recover op=refit_lane`) trước khi dispatch.
4. **Risk path:** chỉ `M-032` và `M-002/F-106` ở L (có security design/review + evidence auditor). `M-033..M-035` và các lane còn lại ở M — nếu designer phát hiện đường auth/secret/wide blast-radius, dùng `ai-kit-state-recover op=raise_risk`.
5. **M-025** nằm trong 13 module mở rộng nhưng không có trong 44 edit-target; phạm vi `F-124` là nối vision hiện có vào luồng quét (có thể chủ yếu là file mới trong `app/vision/` + hook nhỏ ở `app/targets/`). Designer xác nhận file ownership trước khi dev chạy.
6. **Triage `route: "direct"`** trong record là hệ quả của cơ chế cũ ("engine routes no work into a pipeline"); `handling` là `full_pipeline` và `ai-kit-scaffold` đã sinh stage queue đầy đủ. Không dùng direct-writer cho P9.
7. **Chưa commit:** mọi file scaffold mới/đã sửa nằm trong working tree (untracked/modified); shell của seat PM chỉ được chạy git read-only nên build lead cần commit bộ đăng ký P9.

## 7. Truy vết mục tiêu → đơn vị SDLC

| Mục tiêu (brief) | Đơn vị |
|---|---|
| 1. TestSuite + thư viện assertion | `M-032` (F-108, F-109) + `M-002/F-106` + `M-020/F-121` |
| 2. Tự quét Web/App/Mobile → bộ test | `M-010/F-105` + `M-021/F-122` + `M-022/F-123` + `M-025/F-124` |
| 3. Điều phối Agent + sinh test đầy đủ | `M-004/F-117` + `M-011/F-107` |
| 4. Báo cáo + evidence ảnh/video + xuất tài liệu | `M-033` (F-110, F-111) + `M-013/F-118` |
| 5. Provider/model + tự cấu hình/đề xuất | `M-034` (F-112, F-113) + `M-016/F-120` + `M-028/F-125` + `M-029/F-126` |
| 6. Harness tự học/tự tối ưu | `M-035` (F-114, F-115, F-116) + `M-011/F-107` + `M-013/F-119` + `M-030/F-127` |
