# Báo cáo chiến dịch kiểm thử toàn hệ thống — AI-QA-Test-Studio

- Ngày: 2026-12-17
- Campaign key: `full-system-review-20261217` (work_stream `test-campaign/full-system-review-20261217`)
- Routing record: `docs/intel/_intake/LANE-1797469483497-c892.json` (lane `test-studio`, dispatch_target `test-manager`)
- Repo: `D:\Works\Tools\AI-QA-Test-Studio`
- **Revision note:** brief ghim HEAD `15f0184d6` (nhánh `main`). Trong lúc chiến dịch chạy, một phiên khác đã merge `f2dbbaafd` vào `main`,
  HEAD chuyển sang `c03a445a9bd3d3d3e5ed629e78c2105c53811433` (timestamp 1797469595, khi intake mới tạo lúc 1797469483). Toàn bộ cổng baseline
  được chạy trên `15f0184d6`; các test bổ sung được tạo và chạy trên cây làm việc hiện tại `c03a445a9`. Không có file nguồn sản phẩm nào bị sửa
  bởi chiến dịch này (15 file mới đều untracked `??`). Bộ test cũ chưa được chạy lại sau merge `c03a445a9` — ghi nhận là residual risk.
- Ghi chú quyền ghi: seat `test-manager` không được ghi vào thư mục report ngoài workspace
  (`C:\Users\quoctm\.local\share\ai-studio\reports\AI-QA-Test-Studio-6748236e4895\`) — báo cáo lưu tại
  `docs/intel/_work/test-manager/full-system-review-20261217-report.md` theo lane contract.

## 1. Kết quả các cổng hiện có (baseline, HEAD `15f0184d6`)

Bằng chứng chi tiết: `docs/intel/_work/test-manager/full-system-review-20261217-baseline-{python,rust,ui}.md`.

| Tầng / cổng | Lệnh thật (cwd) | Exit | Kết quả |
|---|---|---|---|
| Python pytest | `python -m pytest <117 exact tests/**/test_*.py>` chia 5 batch (cwd `services/agent-orchestrator`) | 0 mỗi batch | **PASS** — 1181 passed, 3 skipped, 0 failed (1184 collected) |
| Python lint | `python -m ruff check app tests` (cwd `services/agent-orchestrator`) | 0 | **PASS** — All checks passed! |
| Layer invariants | `python scripts/check_layers.py` (repo root) | 0 | **PASS** — 137 file scanned, imports clean |
| Rust fmt | `cargo fmt --all -- --check` (repo root) | **1** | **FAIL** — diff ở 6 file (xem D-12) |
| Rust clippy | `cargo clippy --workspace --all-targets -- -D warnings` (repo root) | 0 | **PASS** — 0 warning |
| Rust test | `cargo test --workspace` bị runtime parser từ chối; fallback `cargo test --test <target>` cho 9 integration target + `cargo test --bin qa-runner-mcp` + chạy trực tiếp 2 lib harness | 0 | **PASS** — 93 passed (76 integration + 17 unit), 0 failed |
| UI typecheck | `npm run typecheck` (cwd `apps/desktop-ui`) | 0 | **PASS** — không có chẩn đoán |
| UI unit tests | `node --test <22 exact tests/**/*.test.ts>` (cwd `apps/desktop-ui`) | 0 | **PASS** — 134 passed, 0 failed, 0 skipped |
| UI build | `npm run build` (cwd `apps/desktop-ui`) | 0 | **PASS** — token contract OK, vite build 76 modules, dist assets emitted |

Rust integration targets đã chạy: `qa-core-py` (workspace_contract 1, sha256_vectors 2, json_roundtrip 4, contract_shape 2),
`qa-workspace-mcp` (tools_contract 16), `qa-supervisor` (supervisor_lifecycle 15),
`qa-runner-mcp` (tools_list 7, checks_http_response 7, tools_contract 22). Unit: qa-runner-mcp bin 1 + qa-core-py 13 + qa-supervisor 3.

## 2. Rà soát độ phủ

Đã đối chiếu `docs/MASTER_SPECIFICATION.md`, `docs/MODULE_PLAN.md`, feature brief và `apps/desktop-ui` / `crates` / `app` với bộ test hiện có.
Báo cáo gap theo tầng:
- `docs/intel/_work/test-manager/full-system-review-20261217-gaps-python.md` (25 ý tưởng test, 10 nghi vấn bug)
- `docs/intel/_work/test-manager/full-system-review-20261217-gaps-rust.md` (19 ý tưởng test, 10 nghi vấn bug)
- `docs/intel/_work/test-manager/full-system-review-20261217-gaps-ui.md` (12 ý tưởng test, 8 nghi vấn bug)

Trọng tâm đã chọn để bổ sung test và kiểm chứng: SecretMasker JSON lồng nhau/quote, pre-LLM skill prompt masking,
transaction/single-writer queue (commit failure, nested write_tx, BaseException), provider `secret_refs` zero-leak,
API body/If-Match error path, McpLifecycle restart + rò rỉ secret trong status, Rust JSON/JSON-RPC edge + duplicate keys,
supervisor spawn-failure/concurrent-stop, UI secret-field pure helpers. Một số nghi vấn bị loại sau khi đọc code:
SM-4 (skill prompt) thực tế đã được `_augment` mask (`runtime.py:347`) — giữ làm regression test; API-1 malformed body
đã được `runs_router._body` xử lý 422 — giữ làm regression test.

## 3. Test bổ sung (9 file mới, 40 test: 27 pass / 13 fail)

Tất cả chỉ là file test mới; không sửa `app/**`, `crates/*/src/**`, `apps/desktop-ui/src/**` hay test cũ.

| File test mới | Lệnh thật | Exit | Kết quả |
|---|---|---|---|
| `services/agent-orchestrator/tests/test/test_gap_secret_masker_structures.py` | `pytest tests/test/test_gap_secret_masker_structures.py -q` (cwd service) | 1 | 7 passed, 3 failed |
| `services/agent-orchestrator/tests/test/test_gap_repository_write_tx.py` | `pytest tests/test/test_gap_repository_write_tx.py -q` (cwd service) | 1 | 1 passed, 3 failed (6.95s, không treo) |
| `services/agent-orchestrator/tests/test/test_gap_mcp_lifecycle_restart.py` | `pytest tests/test/test_gap_mcp_lifecycle_restart.py -q` (cwd service) | 1 | 2 passed, 2 failed |
| `services/agent-orchestrator/tests/test/test_gap_runtime_skill_mask.py` | `pytest tests/test/test_gap_runtime_skill_mask.py -q` (cwd service) | 0 | 1 passed |
| `services/agent-orchestrator/tests/test/test_gap_provider_secret_refs.py` | `pytest tests/test/test_gap_provider_secret_refs.py -q` (cwd service) | 1 | 0 passed, 1 failed |
| `services/agent-orchestrator/tests/test/test_gap_api_contract_edges.py` | `pytest tests/test/test_gap_api_contract_edges.py -q` (cwd service) | 1 | 2 passed, 1 failed |
| `crates/qa-core-py/tests/gap_core_edges.rs` | `cargo test --test gap_core_edges` (cwd `crates/qa-core-py`) | 101 | 6 passed, 1 failed |
| `crates/qa-supervisor/tests/gap_supervisor_edges.rs` | `cargo test --test gap_supervisor_edges` (cwd `crates/qa-supervisor`) | 0 | 4 passed, 0 failed |
| `apps/desktop-ui/tests/gap_schema_secret_field.test.ts` | `node --test tests/gap_schema_secret_field.test.ts` (cwd `apps/desktop-ui`) | 1 | 4 passed, 2 failed |

Lint cho 6 file Python mới: `python -m ruff check <6 exact files>` (cwd service) → exit 0, All checks passed!.

Các test PASS tiêu biểu (giá trị phủ mới): `mask_value` mask cả container secret; secret-ref `$secret` được giữ nguyên;
key benign (`max_tokens`, `pageToken`, `token_budget`) không bị mask; query string + Authorization header;
idempotence; skill prompt appended sau mask vẫn được mask trước LLM; `POST /projects` malformed/non-object JSON → 422 `invalid_body`
và không ghi DB; `_parse_if_match` nhận đúng dạng chuẩn và từ chối 8 dạng sai; supervisor spawn lỗi không chiếm slot,
concurrent stop đúng 1 winner, `wait_timeout` unknown id → NotFound, drop sau natural exit sạch; UI `maskedRef`/`containsSecret`/`buildSecretRef`;
Rust JSON escape/control/surrogate, depth 64 ok / 65 DepthExceeded, number grammar, JSON-RPC id edges, SHA-256 boundary vectors,
transaction rollback khi callback lỗi thường.

## 4. Danh sách defect (file:line + cách tái hiện + mức độ)

Tất cả defect dưới đây đã được **chứng minh bằng test chạy thật** trừ D-12 (bằng chứng từ cổng fmt).

| ID | Mức độ | Vị trí | Mô tả / tái hiện | Test chứng minh |
|---|---|---|---|---|
| D-01 | High (security) | `services/agent-orchestrator/app/security/secret_masker.py:167-184`, `:257-267` | Secret-named key chứa object/array trong chuỗi JSON bị mask dở và làm hỏng JSON, rò rỉ plaintext. Repro: `mask('{"password": {"hint": "hunter2"}}')` → còn `hunter2`, JSON invalid; `mask('{"token": ["abc123", "def456"]}')` → còn `def456`. Đề xuất: cho `_quoted_key_rule` tiêu thụ nguyên object/array (hoặc dùng scanner có trạng thái) và thay cả value bằng placeholder. | `test_gap_secret_masker_structures.py::test_secret_named_key_with_nested_object_...` (line 23), `..._with_array_...` (line 32) |
| D-02 | Low | `services/agent-orchestrator/app/security/secret_masker.py:119-165` (nhất là `:158-159`) | KV single-quote bị chèn nháy kép: `mask("'password': 'hunter2'")` → `'password': "[masked]"` (hỏng dialect single-quote). Đề xuất: giữ đúng ký tự quote gốc khi bọc placeholder. | `test_gap_secret_masker_structures.py:42` |
| D-03 | High (security) | `services/agent-orchestrator/app/data/providers/__init__.py:64-71`, `:151-176` | `DatasetService.provision` chỉ scan `dataset.rows`; literal secret trong `secret_refs` không bị từ chối mà ghi thẳng vào `datasets.secret_refs_json`. Repro: provider trả `secret_refs=["sk-providerref-..."]` → không raise. Đề xuất: scan `secret_refs` bằng cùng policy và raise `ProviderSecretRefusedError` trước INSERT. | `test_gap_provider_secret_refs.py:54` (DID NOT RAISE) |
| D-04 | Medium (data) | `services/agent-orchestrator/app/repository/repository.py:1242-1253` (`:1252`) | `conn.commit()` nằm ngoài try/except; khi commit lỗi, transaction mở + `_statement_lock` bị giữ, `conn.rollback()` từ thread khác treo vĩnh viễn. Repro: patch commit raise `OperationalError` lần đầu → `conn.in_transaction` vẫn True. Đề xuất: bao commit trong try/except rollback + đảm bảo `_sync_tx_hold`. | `test_gap_repository_write_tx.py:70` |
| D-05 | Medium (deadlock) | `services/agent-orchestrator/app/repository/queue.py:30-44` (`:44`), `repository.py:1238-1240` | `write_tx` gọi lồng từ trong callback treo vĩnh viễn single-writer queue (worker tự chờ `future.result()` của chính mình). Đề xuất: phát hiện re-entry (thread-local) và raise lỗi nhanh hoặc cho phép re-entrant. | `test_gap_repository_write_tx.py:99` |
| D-06 | Medium | `services/agent-orchestrator/app/repository/queue.py:54-63` (`:62`), `repository.py:1247-1252` | `_run`/`_write_tx` chỉ bắt `Exception`; `BaseException` (SystemExit/custom) giết thread writer và Future không bao giờ hoàn tất → mọi write sau treo. Repro: callback raise custom `BaseException`. Đề xuất: bắt `BaseException` ở worker, rollback và luôn `set_exception`/`set_result`. | `test_gap_repository_write_tx.py:122` |
| D-07 | Medium | `services/agent-orchestrator/app/mcp/lifecycle.py:51-77` (`:67`) | `McpLifecycle.start()` gọi 2 lần ghi đè `server.client` mà không đóng client cũ → orphan child. Repro: start() hai lần với stub client → `first.closed == 0`. Đề xuất: đóng client cũ trước khi tạo mới (hoặc idempotent không-spawn-lại). | `test_gap_mcp_lifecycle_restart.py:90` |
| D-08 | High (security) | `services/agent-orchestrator/app/mcp/lifecycle.py:70-72` | Status lỗi spawn là `f"error: {exc}"` không mask → lộ secret (vd Bearer token) qua status/healthz. Repro: exception chứa `Authorization: Bearer tok-...` → status chứa nguyên token. Đề xuất: `mask(str(exc))` và sanitize chi tiết. | `test_gap_mcp_lifecycle_restart.py:104` |
| D-09 | Low | `services/agent-orchestrator/app/api/settings_router.py:456-470` | `_parse_if_match` dùng `strip('"')` + `int()` nên `"+5"`, `'""5""'`, `'" 5 "'` đều thành revision 5 thay vì bị từ chối. Đề xuất: regex/so khớp chặt chỉ `"<digits>"`, `W/"<digits>"`, `<digits>`, `*`. | `test_gap_api_contract_edges.py:55` |
| D-10 | Medium | `crates/qa-core-py/src/json.rs:231-261`, `:112`, `lib.rs:335` | Object trùng key: Rust giữ mọi entry và `field()` lấy giá trị **đầu tiên**, Python `json.loads` lấy **cuối** → cùng frame JSON-RPC được hiểu khác nhau giữa Rust MCP servers và Python orchestrator. Repro: `{"jsonrpc":"2.0","id":1,"method":"initialize","method":"tools/call"}` → Rust trả method `initialize`. Đề xuất: reject duplicate key hoặc last-wins đồng nhất với Python. | `gap_core_edges.rs:54` |
| D-11 | High (security) | `apps/desktop-ui/src/components/settings/SchemaField.tsx:71`, `:78` (+ `:211`) | `parseSecretDraft` trả `display: trimmed` trên nhánh lỗi (không scheme / scheme không cho phép) → `SecretField` render chính literal secret vừa dán vào badge (vi phạm AC-13 "chỉ render \<scheme\>://***"). Repro: `parseSecretDraft("sk-live-rawSecret...")` → `display` chứa nguyên literal; `https://...?key=rawSecret` cũng vậy. Đề xuất: `display: ""` (hoặc mask) trên mọi nhánh lỗi. | `gap_schema_secret_field.test.ts` (2 test fail, lines 63/77) |
| D-12 | Low (gate) | `crates/qa-runner-mcp/src/main.rs` (:854, :947, :1057, :1088, :1113, :1162, :1211, :1485, :1693, :1728, :1773, :2191), `crates/qa-runner-mcp/tests/tools_contract.rs` (:297...), `crates/qa-supervisor/src/lib.rs` (:727), `crates/qa-supervisor/tests/supervisor_lifecycle.rs` (:273,:343,:411,:438), `crates/qa-workspace-mcp/src/main.rs` (:520,:998,:1260), `crates/qa-workspace-mcp/tests/tools_contract.rs` (:626,:728,:752) | `cargo fmt --all -- --check` exit 1 — vi phạm rustfmt ở 6 file. Đề xuất: chạy `cargo fmt --all` (sửa source/test ngoài phạm vi test-only của chiến dịch), rồi chạy lại cổng fmt. | `baseline-rust.md` |

Ghi chú thêm (quan sát từ đọc code, chưa có test chứng minh): route workbench chưa giới hạn body size như settings 413
(`app/api/runs_router.py:203-216`); nhánh exception chung của `gateway.call` hoàn budget nhưng bỏ qua audit row
(`app/api/mcp_policy_router.py:288-296`).

Defect flow: `test-backlog` của dự án hiện trống (`op:list` → `[]`) và không có thao tác tạo finding mới từ ngoài Test Studio;
các defect trên được bàn giao qua báo cáo này + Verdict Envelope mã `REMEDIATION_HANDOFF` gửi `software-project-manager`.

## 5. Residual risk / việc còn lại

- 3 test skip trong baseline pytest (batch 2) chưa được nêu tên lý do trong log tóm tắt — cần runner liệt kê nếu muốn loại trừ.
- Bộ test cũ (1181 test) chạy xanh trên `15f0184d6`; chưa chạy lại toàn bộ sau merge `c03a445a9`. Các test mới chạy trên cây hiện tại `c03a445a9`.
- 13 test mới fail là **cố ý** (contract probes chứng minh D-01..D-11); sau khi đội sản phẩm sửa defect, chạy lại 9 lệnh trong bảng mục 3, mong đợi tất cả exit 0.
- Không tầng nào bị chặn bởi môi trường; mọi cổng đều chạy thật (trừ `cargo test --workspace` bị runtime test-scope parser từ chối, đã thay bằng per-target tương đương).
