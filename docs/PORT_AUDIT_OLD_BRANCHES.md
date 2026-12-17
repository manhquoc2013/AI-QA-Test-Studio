# Port audit — 7 nhánh session cũ so với `main`

Ngày: 2026-12-15. Phạm vi: 7 nhánh `ai-studio/session/ses_*/session` đã xoá ref trong đợt dọn (commit tip vẫn còn trong object DB),
đối chiếu theo từng commit tip với `main` (trước đợt port: `24b978e7c`; sau đợt port: `d70626866`).

Nguyên tắc: không `git merge` nguyên snapshot cũ gây xung đột/lùi code mới; chỉ port phần logic còn thiếu.
Commit `32c94f7b5` ("fix(review): port valid logic from old session branches into main", 2026-12-15 14:04) đã port trước một phần
logic của các nhánh này vào `main`.

## Bảng đối chiếu

| Nhánh (tip) | Khác biệt so với `main` tại thời điểm rà | Kết luận | Lý do |
|---|---|---|---|
| `ses_d8cc127e…` (`0a1103f2a`) | Thiếu feature write-only API key preview: `secret_hint`/`mask_key_preview` (first3…last3), badge preview + hint khoá đã lưu trên UI, CSS `.settings-secret-preview`/`.settings-provider-list__key`. Phần đóng review-gap (`RoleBindings`, `bindings.ts`, `model_bindings_router.py`, `factory.py` phần lớn) đã có trong main qua `32c94f7b5`. Nhánh cũ cũng nới lỏng `env://`/`keyring://` cho ô nhập khoá. | **Đã port** phần preview (`d70626866`). **Bỏ qua** phần nới lỏng `env://`/`keyring://` | Preview là logic còn thiếu; còn việc từ chối tham chiếu gõ tay là quyết định chủ ý của `main` tại `52a0a01ca` ("hide stored keys (no reveal)"), không được lùi |
| `ses_da26d2b1…` (`3d4cc723d`) | Thiếu 1 dòng `docs/JOURNAL.md` ngày 2026-12-10 ghi việc sửa pin `test_account_lease.py` ⇒ dùng `migrations.SCHEMA_VERSION`. Code kiểm chứng đã đúng trong `main`. | **Đã port** nguyên dòng vào `docs/JOURNAL.md` (`d70626866`) | Tài liệu lịch sử bị rơi, nội dung vẫn đúng |
| `ses_d8d6a6f8…` (`732c60341`) | `scripts/test-all.ps1` trùng blob với main; `sop_models.py` (`__test__ = False`) trùng; `test_architect.py` trên main mới hơn (có thêm MCP binding). Chỉ khác `AGENTS.md` vài dòng. | **Không port** | Logic đã có đủ ở bản mới hơn trong main |
| `ses_da0e8ef4…` (`45c5513c2` + `a0925ed43`) | Code (orchestrator/test_architect/browser_coder/runtime/tool_calling/mcp registry) đều có bản mới hơn trong main: `_charge_tool_round` (`runtime.py:500-563`), `mcp_binding` (`orchestrator.py:58-82`), `record_call` (`tool_calling.py:236`). Doc `05-fe-dev-w1-skills-section-remount.md` của `a0925ed43` đã byte-identical với main. | **Bỏ qua** | Bị thay thế bởi code mới hơn cùng chức năng |
| `ses_daa9d898…` (`effd08655`) | 13 commit line M-013 cũ (code 2026-12-10); mọi file code đều tồn tại trên main với bản mới hơn sau M-013/M-014; release docs cũ đã được thay bằng release record hiện hành. | **Bỏ qua** | Snapshot cũ, merge sẽ lùi code/tài liệu |
| `ses_dab92c94…` (`4a4885640`) | Nhánh chết M-008 (`M-008-campaign-verdict`): `test_campaign_verdict.py` dùng API cũ (`Verdict` enum, `CampaignService.finish`) không còn trong main; docs module M-008 là module chết theo `docs/MODULE_PLAN.md`; coverage verdict hiện có ở `tests/test/test_f053_verdict_rules.py` (28 tests). | **Bỏ qua** | Module chết + API đã bị thay thế |
| `ses_dd59cc8f…` (`43012ea16`) | Chỉ còn 2 file không có trong main: `docs/SDLC_WORKSPACE.md` (đã bị xoá chủ ý ở `8f6a7f5`) và `docs/adr/README.md` (bản cũ liệt kê 3 ADR; main hiện có 17 ADR). Các ADR thay đổi khác đều có bản mới hơn trong main. | **Bỏ qua** | Tài liệu cũ/lỗi thời |

## Chi tiết phần đã port (`d70626866`)

- `services/agent-orchestrator/app/models/providers.py`: `secret_hint` trong `RECORD_FIELDS` (loại khỏi `WRITABLE_FIELDS`), `mask_key_preview()` (`abc…xyz`, key < 10 ký tự → `•••`), `validate_provider(..., secret_hint=...)`, `mask_provider` giữ hint.
- `services/agent-orchestrator/app/api/model_providers_router.py`: `_secret_hint_for()` sinh hint từ keyring; `put_provider` truyền hint; `PUT /models/providers/{id}/secret` trả thêm `secret_hint`; `_listed_provider` backfill hint cho record cũ.
- `apps/desktop-ui/src/api/models.ts`: `ProviderRecord.secret_hint`, `ProviderSecretResult`, `storeProviderApiKey` trả object `{secret_ref, secret_hint}`.
- `apps/desktop-ui/src/components/settings/providers.ts`: `maskKeyPreview()`.
- `apps/desktop-ui/src/components/settings/SettingsDialog.tsx`: badge preview cạnh ô nhập khoá (write-only, không nút xem lại), hint khoá đã lưu, badge khoá trong danh sách provider.
- `apps/desktop-ui/src/styles/tokens.css`: `.settings-secret-preview`, `.settings-provider-list__key`.
- Tests: thêm `test_secret_hint_is_server_derived_and_never_writable`, `test_a_short_key_is_reduced_to_a_placeholder_in_its_hint`, test `maskKeyPreview`; cập nhật closed-shape keys và 2 assertion body H-09.
- `docs/JOURNAL.md`: thêm dòng lịch sử `2026-12-10 fix(M-012)` (da26) + entry port hôm nay.

## Kiểm chứng

| Gate | Kết quả |
|---|---|
| pytest tranche 1 (`run_call_00_oaes8d42EFrXkt5IEH0X7582`) | 227 passed, 1 skipped |
| pytest tranche 2 (`run_call_01_mSRuBnR7JXttqLhKE95U1351`) | 338 passed, 2 skipped |
| pytest tranche 3 (`run_call_02_0IUA5Qst1yTljHgSzuiY0371`) | 343 passed |
| pytest tranche 4 (`run_call_03_Jd3IjL4bDJYEUPDwwIM80188`) | 273 passed |
| UI `node --test` 21 file (`run_call_04_bZYNo1EVP7GEh6FIa9304928`) | 133 passed |
| `tsc --noEmit` / `vite build` / `check-tokens` | exit 0 / OK / OK |
| `ruff check` / `check_layers.py` | All checks passed / OK 137 file |

Rust/không đổi trong đợt port này. Giao diện preview mới được xác minh bằng typecheck/build/test tĩnh; chưa render trong browser thật.
